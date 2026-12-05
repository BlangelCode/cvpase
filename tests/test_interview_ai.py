from app.interview_ai import (
    advance_session_turn,
    create_interview_session,
    evaluate_turn,
)
from app.models import ContactInfo, CVProfile


def _sample_profile() -> CVProfile:
    return CVProfile(
        contact=ContactInfo(
            full_name="Ángel López",
            role_title="Desarrollador Python",
            phone="+58 412-0000000",
            email="angel.dev@example.com",
            location="Guacara, Carabobo",
        ),
        summary="Desarrollo herramientas en Python y SQLite.",
        skills=["Python", "SQLite3", "Git"],
        experience=["Automatización de procesos con Python"],
        education=["Bachillerato en Ciencias"],
    )


def test_local_interview_flow_evaluates_and_advances() -> None:
    profile = _sample_profile()
    session = create_interview_session(
        target_role="Backend Python Developer",
        mode="local",
        profile=profile,
    )

    assert len(session.turns) == 1
    assert session.turns[0].question.strip() != ""

    next_turn = advance_session_turn(
        session=session,
        current_turn_index=0,
        answer=(
            "Desarrollé un script en Python y SQLite3 para automatizar reportes diarios "
            "y reduje el tiempo manual de 2 horas a 10 minutos."
        ),
        profile=profile,
    )

    assert len(session.turns) == 2
    assert session.turns[0].feedback != ""
    assert next_turn.question.strip() != ""


def test_ai_mode_falls_back_to_local_when_no_key(monkeypatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    warnings: list[str] = []

    session = create_interview_session(
        target_role="Soporte Técnico",
        mode="ai",
    )
    evaluate_turn(
        session=session,
        turn_index=0,
        answer="Organicé los tickets y documenté los pasos de solución.",
        warnings=warnings,
    )

    assert session.turns[0].feedback != ""
    assert len(warnings) >= 1


def test_local_questions_follow_role_and_language() -> None:
    backend_session = create_interview_session(
        target_role="Backend Developer",
        language="en",
    )
    marketing_session = create_interview_session(
        target_role="Marketing Manager",
        language="es",
    )
    unknown_role_session = create_interview_session(
        target_role="Museum Curator",
        language="en",
    )

    assert "API endpoint" in backend_session.turns[0].question
    assert "audiencia" in marketing_session.turns[0].question
    assert "API endpoint" not in unknown_role_session.turns[0].question


def test_local_feedback_matches_selected_language() -> None:
    session = create_interview_session(
        target_role="Software Tester",
        language="en",
    )

    turn = evaluate_turn(
        session=session,
        turn_index=0,
        answer="I tested the feature and documented the issue clearly for the team.",
        language="en",
    )

    assert turn.feedback.startswith("Strength:")
    assert "Suggestion:" in turn.feedback