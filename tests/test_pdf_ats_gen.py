from pathlib import Path
import re

from pypdf import PdfReader

from app.models import ATSAnalysis, ContactInfo, CVProfile, CVTemplate
from app.pdf_ats_gen import generate_ats_pdf


def _build_profile_with_special_chars() -> CVProfile:
    return CVProfile(
        contact=ContactInfo(
            full_name="Ángel López",
            role_title="Backend & Automation Developer",
            phone="+58 412-0000000",
            email="angel.dev@example.com",
            location="Guacara, Carabobo",
        ),
        summary="Desarrollo de servicios en Python & SQLite3 con enfoque <limpio> y rápido.",
        skills=["Python & SQL", "FastAPI", "Git"],
        experience=[
            "Automatización de flujos -> Reducción de tiempos operativos (2025-2026)"
        ],
        education=["Bachillerato en Ciencias — Unidad Educativa Local"],
    )


def test_generate_ats_pdf_creates_file_and_escapes_special_chars(tmp_path: Path) -> None:
    output_pdf = tmp_path / "cv_ats.pdf"
    profile = _build_profile_with_special_chars()

    result = generate_ats_pdf(profile, output_pdf, compress=True)

    assert result.pdf_path == str(output_pdf)
    assert result.qr_path is None
    assert result.warnings == []
    assert output_pdf.exists()
    assert output_pdf.stat().st_size > 1000

    raw_bytes = output_pdf.read_bytes()
    assert raw_bytes.startswith(b"%PDF-")
    assert b"BT" in raw_bytes and b"ET" in raw_bytes

    extracted_text = b" ".join(re.findall(rb"\(([^()]*)\)", raw_bytes))
    assert b"Python" in extracted_text
    assert b"FastAPI" in extracted_text


def test_generate_ats_pdf_applies_optimized_summary_and_warns_when_empty(
    tmp_path: Path,
) -> None:
    empty_summary_profile = CVProfile(
        contact=ContactInfo(
            full_name="Ángel López",
            role_title="Desarrollador Python",
            phone="+58 412-0000000",
            email="angel.dev@example.com",
            location="Guacara, Carabobo",
        ),
        summary="",
        skills=["Python"],
        experience=[],
        education=[],
    )
    analysis = ATSAnalysis(
        target_role="Python Developer",
        matched_keywords=["Python"],
        missing_keywords=["Docker"],
        recommendations=["Añadir experiencia práctica"],
        optimized_summary="Enfoque en Python, SQL & pruebas automatizadas.",
    )

    pdf_with_opt = tmp_path / "cv_optimizado.pdf"
    res_opt = generate_ats_pdf(empty_summary_profile, pdf_with_opt, analysis=analysis)

    assert res_opt.pdf_path == str(pdf_with_opt)
    assert res_opt.warnings == []
    assert pdf_with_opt.exists()
    assert pdf_with_opt.stat().st_size > 1000

    pdf_without_summary = tmp_path / "cv_sin_resumen.pdf"
    res_no_summary = generate_ats_pdf(empty_summary_profile, pdf_without_summary)

    assert res_no_summary.pdf_path == str(pdf_without_summary)
    assert len(res_no_summary.warnings) == 1


def test_generate_all_templates_produce_readable_pdfs(tmp_path: Path) -> None:
    profile = _build_profile_with_special_chars()

    for language in ("en", "es"):
        for template in CVTemplate:
            output_path = tmp_path / f"{language}_{template.value}.pdf"
            result = generate_ats_pdf(
                profile,
                output_path,
                template=template,
                language=language,
            )

            assert result.pdf_path == str(output_path)
            assert result.warnings == []
            assert output_path.read_bytes().startswith(b"%PDF-")
            extracted_text = "\n".join(
                page.extract_text() or "" for page in PdfReader(output_path).pages
            )
            assert "Ángel López" in extracted_text
            assert "FastAPI" in extracted_text
            assert "Automatización de flujos" in extracted_text
            expected_heading = (
                "PROFESSIONAL SUMMARY"
                if language == "en"
                else "RESUMEN PROFESIONAL"
            )
            assert expected_heading in extracted_text