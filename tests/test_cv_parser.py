from pathlib import Path

from reportlab.pdfgen import canvas

from app.cv_parser import (
    analyze_cv_for_role,
    detect_role_categories,
    extract_text_from_pdf,
    normalize_cv_text,
    parse_cv_text,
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
        summary="Desarrollo aplicaciones en Python y SQLite3 con enfoque práctico.",
        skills=["Python", "SQLite3", "Git"],
        experience=["Automatización de procesos con scripts en Python"],
        education=["Bachillerato en Ciencias"],
    )


def test_extract_text_from_pdf_reads_selectable_text(tmp_path: Path) -> None:
    pdf_file = tmp_path / "sample_cv.pdf"
    c = canvas.Canvas(str(pdf_file))
    c.drawString(72, 720, "Angel Lopez - Python and SQLite Developer")
    c.save()

    text, warnings = extract_text_from_pdf(pdf_file)

    assert warnings == []
    assert "Python" in text
    assert "SQLite" in text


def test_extract_text_from_blank_pdf_returns_warning(tmp_path: Path) -> None:
    blank_pdf = tmp_path / "scanned_like.pdf"
    c = canvas.Canvas(str(blank_pdf))
    c.showPage()
    c.save()

    text, warnings = extract_text_from_pdf(blank_pdf)

    assert text == ""
    assert len(warnings) == 1


def test_normalize_cv_text_uses_manual_text_fallback() -> None:
    text, warnings = normalize_cv_text("  Experiencia en   soporte técnico y SQL  ", None)

    assert warnings == []
    assert text == "Experiencia en soporte técnico y SQL"


def test_parse_cv_text_extracts_contact_and_sections() -> None:
    parsed = parse_cv_text(
        """
        Ana Pérez
        Desarrolladora Python
        ana.perez@example.com
        +58 412-1234567

        Resumen profesional
        Desarrollo APIs seguras con Python y SQL.

        Habilidades
        Python, SQL, Git

        Experiencia
        Desarrollo de automatizaciones con resultados medibles.

        Educación
        Ingeniería Informática
        """
    )

    assert parsed["full_name"] == "Ana Pérez"
    assert parsed["role_title"] == "Desarrolladora Python"
    assert parsed["email"] == "ana.perez@example.com"
    assert parsed["phone"] == "+58 412-1234567"
    assert parsed["skills"] == ["Python", "SQL", "Git"]
    assert parsed["experience"] == ["Desarrollo de automatizaciones con resultados medibles."]
    assert parsed["education"] == ["Ingeniería Informática"]


def test_parse_cv_text_handles_inline_pdf_sections() -> None:
    parsed = parse_cv_text(
        "Ana Pérez | Python Developer "
        "ana.perez@example.com +58 412-1234567 "
        "RESUMEN Desarrollo APIs seguras con Python y SQL "
        "HABILIDADES Python, SQL, Git "
        "EXPERIENCIA Automatización de reportes "
        "EDUCACIÓN Ingeniería Informática"
    )

    assert parsed["full_name"] == "Ana Pérez"
    assert parsed["role_title"] == "Python Developer"
    assert parsed["summary"] == "Desarrollo APIs seguras con Python y SQL"
    assert parsed["skills"] == ["Python", "SQL", "Git"]
    assert parsed["experience"] == ["Automatización de reportes"]
    assert parsed["education"] == ["Ingeniería Informática"]


def test_parse_cv_text_recognizes_english_section_headers() -> None:
    parsed = parse_cv_text(
        """
        Jordan Smith
        Data Analyst
        jordan.smith@example.com

        Professional Summary
        Data analyst experienced in building clear business reports.

        Technical Skills
        SQL, Python, Tableau

        Work Experience
        Automated weekly reporting and reduced preparation time.

        Education
        BSc in Statistics
        """
    )

    assert parsed["full_name"] == "Jordan Smith"
    assert parsed["role_title"] == "Data Analyst"
    assert parsed["summary"] == "Data analyst experienced in building clear business reports."
    assert parsed["skills"] == ["SQL", "Python", "Tableau"]
    assert parsed["experience"] == ["Automated weekly reporting and reduced preparation time."]
    assert parsed["education"] == ["BSc in Statistics"]


def test_detect_role_categories_supports_english_role_titles() -> None:
    assert detect_role_categories("Senior Backend Python Developer") == [
        "backend",
        "python",
    ]
    assert detect_role_categories("Data Scientist") == ["data_ai"]
    assert detect_role_categories("HR Manager") == ["human_resources"]


def test_analyze_cv_for_role_identifies_matched_and_missing_keywords() -> None:
    profile = _sample_profile()
    analysis = analyze_cv_for_role(profile, target_role="Backend Python API SQL")

    assert analysis.target_role == "Backend Python API SQL"
    assert "python" in analysis.matched_keywords
    assert "sql" in analysis.matched_keywords
    assert "api" in analysis.missing_keywords
    assert len(analysis.recommendations) >= 1
    assert len(analysis.optimized_summary) <= 600