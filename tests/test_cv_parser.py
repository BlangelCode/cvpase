from pathlib import Path

from reportlab.pdfgen import canvas

from app.cv_parser import analyze_cv_for_role, extract_text_from_pdf, normalize_cv_text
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


def test_analyze_cv_for_role_identifies_matched_and_missing_keywords() -> None:
    profile = _sample_profile()
    analysis = analyze_cv_for_role(profile, target_role="Backend Python API SQL")

    assert analysis.target_role == "Backend Python API SQL"
    assert "python" in analysis.matched_keywords
    assert "sql" in analysis.matched_keywords
    assert "api" in analysis.missing_keywords
    assert len(analysis.recommendations) >= 1
    assert len(analysis.optimized_summary) <= 600