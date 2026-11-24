from __future__ import annotations

from pathlib import Path
from typing import Iterable
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    HRFlowable,
    KeepTogether,
    PageTemplate,
    Paragraph,
    Spacer,
)

from app.models import ATSAnalysis, CVProfile, ExportResult


def _escape_pdf(value: str) -> str:
    """Escapa caracteres especiales para el parser XML de ReportLab."""
    return escape(value)


def _format_contact_line(profile: CVProfile) -> str:
    """Construye la línea de contacto sin datos sensibles."""
    contact = profile.contact
    parts: list[str] = []
    if contact.role_title:
        parts.append(_escape_pdf(contact.role_title))
    if contact.location:
        parts.append(_escape_pdf(contact.location))
    if contact.phone:
        parts.append(_escape_pdf(contact.phone))
    if contact.email:
        parts.append(_escape_pdf(contact.email))
    return " | ".join(parts)


def _add_section_heading(story: list, title: str, heading_style: ParagraphStyle) -> None:
    """Agrega encabezado lineal de sección compatible con lectura ATS."""
    story.append(Spacer(1, 10))
    story.append(Paragraph(_escape_pdf(title.upper()), heading_style))
    story.append(Spacer(1, 2))
    story.append(
        HRFlowable(
            width="100%",
            thickness=0.8,
            color=HexColor("#334155"),
            spaceBefore=1,
            spaceAfter=6,
        )
    )


def _append_string_items(
    story: list,
    items: Iterable[str],
    style: ParagraphStyle,
    bullet_prefix: str = "",
) -> None:
    """Agrega elementos de texto en orden lineal estricto."""
    for raw_item in items:
        text = _escape_pdf(raw_item)
        if text:
            content = f"{escape(bullet_prefix)}{text}" if bullet_prefix else text
            story.append(Paragraph(content, style))


def generate_ats_pdf(
    profile: CVProfile,
    output_path: Path | str,
    analysis: ATSAnalysis | None = None,
    compress: bool = False
) -> ExportResult:
    """Genera un PDF de una sola columna con texto seleccionable para filtros ATS."""
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    warnings: list[str] = []

    styles = getSampleStyleSheet()
    primary_dark = HexColor("#0F172A")
    secondary_text = HexColor("#334155")

    name_style = ParagraphStyle(
        "ATSName",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=16,
        leading=20,
        textColor=primary_dark,
        alignment=TA_LEFT,
        spaceAfter=4,
    )
    meta_style = ParagraphStyle(
        "ATSMeta",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13,
        textColor=secondary_text,
        alignment=TA_LEFT,
        spaceAfter=4,
    )
    heading_style = ParagraphStyle(
        "ATSHeading",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=14,
        textColor=primary_dark,
        alignment=TA_LEFT,
    )
    body_style = ParagraphStyle(
        "ATSBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        textColor=primary_dark,
        alignment=TA_LEFT,
        spaceAfter=4,
    )
    item_style = ParagraphStyle(
        "ATSItem",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.8,
        leading=13.5,
        textColor=primary_dark,
        leftIndent=10,
        firstLineIndent=-8,
        alignment=TA_LEFT,
        spaceAfter=3,
    )

    margin = 0.65 * inch
    page_width, page_height = LETTER
    frame = Frame(
        margin,
        margin,
        page_width - 2 * margin,
        page_height - 2 * margin,
        leftPadding=0,
        rightPadding=0,
        topPadding=0,
        bottomPadding=0,
        id="single_column_ats",
    )

    doc = BaseDocTemplate(
        str(target),
        pagesize=LETTER,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin,
        bottomMargin=margin,
        title=f"CV - {profile.contact.full_name}",
        author=profile.contact.full_name,
        pageCompression=0 if compress else 0
    )
    doc.addPageTemplates([PageTemplate(id="ATSPage", frames=[frame])])

    story: list = []

    # Encabezado
    story.append(Paragraph(_escape_pdf(profile.contact.full_name), name_style))
    contact_line = _format_contact_line(profile)
    if contact_line:
        story.append(Paragraph(contact_line, meta_style))

    if analysis and analysis.target_role:
        story.append(
            Paragraph(
                f"<b>Puesto objetivo:</b> {_escape_pdf(analysis.target_role)}",
                meta_style,
            )
        )

    # Resumen profesional (prioriza resumen optimizado si existe)
    summary_text = (
        analysis.optimized_summary.strip()
        if (analysis and analysis.optimized_summary.strip())
        else profile.summary.strip()
    )
    if summary_text:
        _add_section_heading(story, "Resumen Profesional", heading_style)
        story.append(Paragraph(_escape_pdf(summary_text), body_style))
    else:
        warnings.append("El perfil no incluye resumen profesional.")

    # Habilidades
    if profile.skills:
        _add_section_heading(story, "Habilidades", heading_style)
        clean_skills = [
            _escape_pdf(skill) for skill in profile.skills if skill.strip()
        ]
        if clean_skills:
            story.append(Paragraph(" · ".join(clean_skills), body_style))

    # Experiencia
    if profile.experience:
        _add_section_heading(story, "Experiencia", heading_style)
        for exp in profile.experience:
            cleaned_exp = _escape_pdf(exp)
            if cleaned_exp:
                story.append(
                    KeepTogether(
                        [
                            Paragraph(f"• {cleaned_exp}", item_style),
                            Spacer(1, 2),
                        ]
                    )
                )

    # Educación
    if profile.education:
        _add_section_heading(story, "Educación", heading_style)
        _append_string_items(story, profile.education, item_style, bullet_prefix="• ")

    doc.build(story)

    if not target.exists() or target.stat().st_size == 0:
        warnings.append("No se pudo verificar el tamaño del archivo PDF generado.")
        return ExportResult(pdf_path=None, qr_path=None, warnings=warnings)

    return ExportResult(pdf_path=str(target), qr_path=None, warnings=warnings)