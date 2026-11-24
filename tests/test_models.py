import pytest
from pydantic import ValidationError

from app.models import (
    ATSAnalysis,
    ContactInfo,
    CVProfile,
    ExportResult,
    InterviewSession,
    InterviewTurn,
    _clean_list,
    _clean_str,
)


def test_clean_str_normalizes_whitespace():
    assert _clean_str("  Ana   Pérez \n\t  ") == "Ana Pérez"


def test_clean_list_deduplicates_case_insensitive_and_limits():
    raw = [" Python ", "python", "", "  ", "SQL", "sql", "Git"]
    assert _clean_list(raw, max_items=2) == ["Python", "SQL"]


def test_contact_info_cleans_fields_and_enforces_required():
    contact = ContactInfo(
        full_name="  Carlos   Mendoza ",
        role_title=" Técnico   Electricista ",
        phone=" +58 412-000-0000 ",
        email=" carlos@ejemplo.com ",
        location=" Valencia ",
    )
    assert contact.full_name == "Carlos Mendoza"
    assert contact.role_title == "Técnico Electricista"
    assert contact.phone == "+58 412-000-0000"

    with pytest.raises(ValidationError):
        ContactInfo(full_name="A", role_title="Soporte", phone="123456")


def test_cv_profile_enforces_caps_and_defaults():
    contact = ContactInfo(
        full_name="María López",
        role_title="Asistente Administrativo",
        phone="04141234567",
    )
    skills = [f"Skill {i}" for i in range(20)]
    experience = [f"Experiencia {i}" for i in range(15)]

    profile = CVProfile(
        contact=contact,
        summary="  Atención al cliente   y organización. ",
        skills=skills,
        experience=experience,
    )

    assert profile.summary == "Atención al cliente y organización."
    assert len(profile.skills) == 15
    assert len(profile.experience) == 10
    assert profile.education == []
    assert profile.raw_text == ""


def test_ats_interview_and_export_models():
    analysis = ATSAnalysis(
        target_role="Soporte TI",
        matched_keywords=["soporte"],
        missing_keywords=["redes"],
    )
    session = InterviewSession(
        target_role="Soporte TI",
        turns=[InterviewTurn(question="¿Cómo diagnosticas una falla de red?")],
    )
    export = ExportResult(pdf_path="output/cv.pdf", warnings=["Sin correo"])

    assert analysis.target_role == "Soporte TI"
    assert session.mode == "local"
    assert session.turns[0].answer == ""
    assert export.qr_path is None