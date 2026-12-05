from __future__ import annotations

import os
import re
from typing import Callable

from app.interview_questions import select_local_question
from app.models import CVProfile, InterviewSession, InterviewTurn, Language

_ACTION_VERBS_ES: set[str] = {
    "diseñe", "diseñé", "implemente", "implementé", "desarrolle", "desarrollé",
    "construi", "construí", "mejore", "mejoré", "optimice", "optimicé",
    "organice", "organicé", "resolvi", "resolví", "automatice", "automaticé",
    "colabore", "colaboré", "lidere", "lideré", "analice", "analicé",
    "probé", "probe", "documente", "documenté",
}
_ACTION_VERBS_EN: set[str] = {
    "designed", "implemented", "developed", "built", "improved", "optimized",
    "organized", "solved", "automated", "collaborated", "led", "analyzed",
    "tested", "documented", "managed", "delivered", "created", "coordinated",
    "launched", "reduced", "increased", "supported",
}


def create_interview_session(
    target_role: str,
    mode: str = "local",
    profile: CVProfile | None = None,
    first_question: str | None = None,
    language: Language = "en",
) -> InterviewSession:
    """Crea una sesión de entrevista e inicializa el primer turno si aplica."""
    clean_role = " ".join(target_role.strip().split())
    normalized_mode = "ai" if mode == "ai" else "local"
    session = InterviewSession(
        target_role=clean_role,
        mode=normalized_mode,
        turns=[],
    )
    question = first_question or generate_next_question(
        session,
        profile=profile,
        language=language,
    )
    session.turns.append(InterviewTurn(question=question, answer="", feedback=""))
    return session


def _skills_hint_from_profile(
    profile: CVProfile | None,
    language: Language,
) -> str:
    """Obtiene una pista corta de habilidades reales del perfil sin inventar datos."""
    if not profile or not profile.skills:
        return "your main tools" if language == "en" else "tus herramientas principales"
    top_skills = [s.strip() for s in profile.skills if s.strip()][:4]
    fallback = "your main tools" if language == "en" else "tus herramientas principales"
    return ", ".join(top_skills) if top_skills else fallback


def _local_next_question(
    session: InterviewSession,
    profile: CVProfile | None = None,
    language: Language = "en",
) -> str:
    """Genera la siguiente pregunta de entrevista de forma local y sin red."""
    skills_hint = _skills_hint_from_profile(profile, language)
    answered_count = sum(1 for turn in session.turns if turn.answer.strip())
    return select_local_question(
        target_role=session.target_role,
        answered_count=answered_count,
        skills_hint=skills_hint,
        language=language,
    )


def _local_evaluate_answer(
    question: str,   #Ahora mismo no hace nada con la pregunta dada, arreglar esto antes de la demo
    answer: str,
    target_role: str,
    profile: CVProfile | None = None,
    language: Language = "en",
) -> str:
    """Evalúa una respuesta de forma constructiva y local sin requerir API externa."""
    clean_answer = " ".join(answer.strip().split())
    if not clean_answer:
        return (
            "You did not enter an answer for this turn. Try describing the context, "
            "the action you took, and the outcome."
            if language == "en"
            else "No registraste respuesta en este turno. Intenta responder describiendo "
            "el contexto, la acción que tomaste y el resultado obtenido."
        )

    words = re.findall(r"\b\w+\b", clean_answer.lower())
    word_count = len(words)
    has_action = any(w in (_ACTION_VERBS_ES | _ACTION_VERBS_EN) for w in words)
    has_numbers_or_metrics = bool(re.search(r"\b\d+\b", clean_answer))

    matched_skills: list[str] = []
    if profile and profile.skills:
        lower_ans = clean_answer.lower()
        for skill in profile.skills:
            s_clean = skill.strip()
            if s_clean and s_clean.lower() in lower_ans:
                matched_skills.append(s_clean)

    strengths: list[str] = []
    improvements: list[str] = []

    if word_count >= 25:
        strengths.append(
            "you provide enough context to understand the situation"
            if language == "en"
            else "das suficiente contexto para entender la situación"
        )
    else:
        improvements.append(
            "add a little more context and describe your steps"
            if language == "en"
            else "amplía un poco más el contexto y el paso a paso"
        )

    if has_action:
        strengths.append(
            "you use clear action verbs to explain what you did"
            if language == "en"
            else "usas verbos de acción claros sobre lo que hiciste"
        )
    else:
        improvements.append(
            "state explicitly which actions you personally took"
            if language == "en"
            else "indica explícitamente qué acciones ejecutaste tú"
        )

    if matched_skills:
        skills = ", ".join(matched_skills[:3])
        strengths.append(
            f"you connect your answer to profile skills ({skills})"
            if language == "en"
            else f"conectas con habilidades de tu perfil ({skills})"
        )
    elif word_count >= 12:
        improvements.append(
            f"mention tools or practices that are important for {target_role}"
            if language == "en"
            else f"menciona herramientas o prácticas clave para {target_role}"
        )

    if not has_numbers_or_metrics:
        improvements.append(
            "add a concrete figure or observable outcome if possible"
            if language == "en"
            else "si es posible, añade algún dato concreto o resultado observable"
        )

    strength_msg = (
        f"Strength: {', '.join(strengths)}."
        if strengths
        else "Starting point: you have a foundation to build on."
    )
    if improvements:
        improve_msg = f"Suggestion: {'; '.join(improvements)}."
    else:
        improve_msg = "Suggestion: maintain this level of specificity in your conclusion."
    if language == "es":
        strength_msg = (
            f"Punto fuerte: {', '.join(strengths)}."
            if strengths
            else "Punto de partida: hay una base inicial sobre la cual construir."
        )
        improve_msg = (
            f"Sugerencia de mejora: {'; '.join(improvements)}."
            if improvements
            else "Sugerencia de mejora: mantén ese nivel de concreción en tu cierre."
        )

    return f"{strength_msg} {improve_msg}".strip()


def _generate_with_genai_hook(
    prompt: str,
    api_key: str | None = None,
    model: str = "gemini-2.5-flash",
) -> str | None:
    """Gancho preparado para google-genai; devuelve None si no hay SDK o clave configurada."""
    resolved_key = (api_key or os.getenv("GEMINI_API_KEY") or "").strip()
    if not resolved_key:
        return None
    try:
        from google import genai  # type: ignore[import-not-found]

        client = genai.Client(api_key=resolved_key)
        response = client.models.generate_content(
            model=model,
            contents=prompt,
        )
        text = getattr(response, "text", None)
        return text.strip() if isinstance(text, str) and text.strip() else None
    except Exception:  # noqa: BLE001
        return None


def generate_next_question(
    session: InterviewSession,
    profile: CVProfile | None = None,
    warnings: list[str] | None = None,
    ai_generator: Callable[[str], str | None] | None = None,
    language: Language = "en",
) -> str:
    """Genera la siguiente pregunta usando 'ai' (si está disponible) o 'local' como respaldo."""
    local_q = _local_next_question(
        session,
        profile=profile,
        language=language,
    )
    if session.mode != "ai":
        return local_q

    prompt = (
        f"Generate one concise, practical interview question in English for the role "
        f"'{session.target_role}'."
        if language == "en"
        else f"Genera una sola pregunta de entrevista breve y práctica en español para el rol "
        f"'{session.target_role}'."
    )
    ai_q = ai_generator(prompt) if ai_generator else _generate_with_genai_hook(prompt)
    if ai_q:
        return ai_q

    if warnings is not None:
        warnings.append(
            "AI mode is unavailable or no API key is configured; an offline question was used."
            if language == "en"
            else "Modo IA no disponible o sin clave configurada; se usó la pregunta local sin conexión."
        )
    return local_q


def evaluate_turn(
    session: InterviewSession,
    turn_index: int,
    answer: str,
    profile: CVProfile | None = None,
    warnings: list[str] | None = None,
    ai_evaluator: Callable[[str], str | None] | None = None,
    language: Language = "en",
) -> InterviewTurn:
    """Registra la respuesta en el turno indicado y genera retroalimentación."""
    if turn_index < 0 or turn_index >= len(session.turns):
        raise IndexError(f"Índice de turno fuera de rango: {turn_index}")

    turn = session.turns[turn_index]
    turn.answer = answer.strip()

    local_fb = _local_evaluate_answer(
        question=turn.question,
        answer=turn.answer,
        target_role=session.target_role,
        profile=profile,
        language=language,
    )

    if session.mode != "ai":
        turn.feedback = local_fb
        return turn

    prompt = (
        f"Target role: {session.target_role}\n"
        f"Question: {turn.question}\n"
        f"Candidate's answer: {turn.answer}\n"
        "Give brief, constructive, and honest feedback in English (maximum 3 sentences)."
        if language == "en"
        else (
            f"Rol objetivo: {session.target_role}\n"
            f"Pregunta: {turn.question}\n"
            f"Respuesta del candidato: {turn.answer}\n"
            "Da retroalimentación breve, constructiva y honesta en español (máximo 3 frases)."
        )
    )
    ai_fb = ai_evaluator(prompt) if ai_evaluator else _generate_with_genai_hook(prompt)
    if ai_fb:
        turn.feedback = ai_fb
        return turn

    if warnings is not None:
        warnings.append(
            "AI mode is unavailable or no API key is configured; local feedback was used."
            if language == "en"
            else "Modo IA no disponible o sin clave configurada; se aplicó retroalimentación local."
        )
    turn.feedback = local_fb
    return turn


def advance_session_turn(
    session: InterviewSession,
    current_turn_index: int,
    answer: str,
    profile: CVProfile | None = None,
    warnings: list[str] | None = None,
    language: Language = "en",
) -> InterviewTurn:
    """Evalúa el turno actual y agrega el siguiente turno de pregunta a la sesión."""
    evaluate_turn(
        session=session,
        turn_index=current_turn_index,
        answer=answer,
        profile=profile,
        warnings=warnings,
        language=language,
    )
    next_q = generate_next_question(
        session=session,
        profile=profile,
        warnings=warnings,
        language=language,
    )
    new_turn = InterviewTurn(question=next_q, answer="", feedback="")
    session.turns.append(new_turn)
    return new_turn