from __future__ import annotations

import os
import re
from typing import Callable

from app.models import CVProfile, InterviewSession, InterviewTurn

_LOCAL_QUESTION_TEMPLATES: list[str] = [
    "Cuéntame sobre un proyecto o experiencia reciente relevante para el rol de {role} y cuál fue tu aporte directo.",
    "¿Qué herramientas o habilidades de tu perfil ({skills_hint}) aplicas con mayor frecuencia para resolver problemas en {role}?",
    "Describe una dificultad técnica o de trabajo en equipo que enfrentaste y cómo la abordaste paso a paso.",
    "Si hoy te asignan una tarea nueva relacionada con {role} con poco tiempo, ¿cómo priorizas y verificas tu trabajo?",
    "¿Qué aspecto de {role} te gustaría profundizar o mejorar a corto plazo y por qué?",
]

_ACTION_VERBS_ES: set[str] = {
    "diseñe", "diseñé", "implemente", "implementé", "desarrolle", "desarrollé",
    "construi", "construí", "mejore", "mejoré", "optimice", "optimicé",
    "organice", "organicé", "resolvi", "resolví", "automatice", "automaticé",
    "colabore", "colaboré", "lidere", "lideré", "analice", "analicé",
    "probé", "probe", "documente", "documenté",
}


def create_interview_session(
    target_role: str,
    mode: str = "local",
    profile: CVProfile | None = None,
    first_question: str | None = None,
) -> InterviewSession:
    """Crea una sesión de entrevista e inicializa el primer turno si aplica."""
    clean_role = " ".join(target_role.strip().split())
    normalized_mode = "ai" if mode == "ai" else "local"
    session = InterviewSession(
        target_role=clean_role,
        mode=normalized_mode,
        turns=[],
    )
    question = first_question or generate_next_question(session, profile=profile)
    session.turns.append(InterviewTurn(question=question, answer="", feedback=""))
    return session


def _skills_hint_from_profile(profile: CVProfile | None) -> str:
    """Obtiene una pista corta de habilidades reales del perfil sin inventar datos."""
    if not profile or not profile.skills:
        return "tus herramientas principales"
    top_skills = [s.strip() for s in profile.skills if s.strip()][:4]
    return ", ".join(top_skills) if top_skills else "tus herramientas principales"


def _local_next_question(session: InterviewSession, profile: CVProfile | None = None) -> str:
    """Genera la siguiente pregunta de entrevista de forma local y sin red."""
    role = session.target_role
    skills_hint = _skills_hint_from_profile(profile)
    answered_count = sum(1 for turn in session.turns if turn.answer.strip())
    template_idx = answered_count % len(_LOCAL_QUESTION_TEMPLATES)
    template = _LOCAL_QUESTION_TEMPLATES[template_idx]
    return template.format(role=role, skills_hint=skills_hint)


def _local_evaluate_answer(
    question: str,   #Ahora mismo no hace nada con la pregunta dada, arreglar esto antes de la demo
    answer: str,
    target_role: str,
    profile: CVProfile | None = None,
) -> str:
    """Evalúa una respuesta de forma constructiva y local sin requerir API externa."""
    clean_answer = " ".join(answer.strip().split())
    if not clean_answer:
        return (
            "No registraste respuesta en este turno. Intenta responder describiendo "
            "el contexto, la acción que tomaste y el resultado obtenido."
        )

    words = re.findall(r"\b\w+\b", clean_answer.lower())
    word_count = len(words)
    has_action = any(w in _ACTION_VERBS_ES for w in words)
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
        strengths.append("das suficiente contexto para entender la situación")
    else:
        improvements.append("amplía un poco más el contexto y el paso a paso")

    if has_action:
        strengths.append("usas verbos de acción claros sobre lo que hiciste")
    else:
        improvements.append("indica explícitamente qué acciones ejecutaste tú")

    if matched_skills:
        strengths.append(f"conectas con habilidades de tu perfil ({', '.join(matched_skills[:3])})")
    elif word_count >= 12:
        improvements.append(f"menciona herramientas o prácticas clave para {target_role}")

    if not has_numbers_or_metrics:
        improvements.append("si es posible, añade algún dato concreto o resultado observable")

    strength_msg = (
        f"Punto fuerte: {', '.join(strengths)}."
        if strengths
        else "Punto de partida: hay una base inicial sobre la cual construir."
    )
    if improvements:
        improve_msg = f"Sugerencia de mejora: {'; '.join(improvements)}."
    else:
        improve_msg = "Sugerencia de mejora: mantén ese nivel de concreción en tu cierre."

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
) -> str:
    """Genera la siguiente pregunta usando 'ai' (si está disponible) o 'local' como respaldo."""
    local_q = _local_next_question(session, profile=profile)
    if session.mode != "ai":
        return local_q

    prompt = (
        f"Genera una sola pregunta de entrevista breve y práctica en español para el rol "
        f"'{session.target_role}'."
    )
    ai_q = ai_generator(prompt) if ai_generator else _generate_with_genai_hook(prompt)
    if ai_q:
        return ai_q

    if warnings is not None:
        warnings.append(
            "Modo IA no disponible o sin clave configurada; se usó la pregunta local sin conexión."
        )
    return local_q


def evaluate_turn(
    session: InterviewSession,
    turn_index: int,
    answer: str,
    profile: CVProfile | None = None,
    warnings: list[str] | None = None,
    ai_evaluator: Callable[[str], str | None] | None = None,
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
    )

    if session.mode != "ai":
        turn.feedback = local_fb
        return turn

    prompt = (
        f"Rol objetivo: {session.target_role}\n"
        f"Pregunta: {turn.question}\n"
        f"Respuesta del candidato: {turn.answer}\n"
        "Da retroalimentación breve, constructiva y honesta en español (máximo 3 frases)."
    )
    ai_fb = ai_evaluator(prompt) if ai_evaluator else _generate_with_genai_hook(prompt)
    if ai_fb:
        turn.feedback = ai_fb
        return turn

    if warnings is not None:
        warnings.append(
            "Modo IA no disponible o sin clave configurada; se aplicó retroalimentación local."
        )
    turn.feedback = local_fb
    return turn


def advance_session_turn(
    session: InterviewSession,
    current_turn_index: int,
    answer: str,
    profile: CVProfile | None = None,
    warnings: list[str] | None = None,
) -> InterviewTurn:
    """Evalúa el turno actual y agrega el siguiente turno de pregunta a la sesión."""
    evaluate_turn(
        session=session,
        turn_index=current_turn_index,
        answer=answer,
        profile=profile,
        warnings=warnings,
    )
    next_q = generate_next_question(session=session, profile=profile, warnings=warnings)
    new_turn = InterviewTurn(question=next_q, answer="", feedback="")
    session.turns.append(new_turn)
    return new_turn