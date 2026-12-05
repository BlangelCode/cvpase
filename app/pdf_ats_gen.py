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
    FrameBreak,
    HRFlowable,
    KeepTogether,
    NextPageTemplate,
    PageTemplate,
    Paragraph,
    Spacer,
)

from app.models import ATSAnalysis, CVProfile, CVTemplate, ExportResult, Language

_SECTION_TITLES_EN = {
    "Resumen Profesional": "Professional Summary",
    "Habilidades": "Skills",
    "Experiencia": "Experience",
    "Educación": "Education",
}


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


def _add_section_heading(
    story: list,
    title: str,
    heading_style: ParagraphStyle,
    language: Language,
) -> None:
    """Agrega encabezado lineal de sección compatible con lectura ATS."""
    story.append(Spacer(1, 10))
    localized_title = title if language == "es" else _SECTION_TITLES_EN.get(title, title)
    story.append(Paragraph(_escape_pdf(localized_title.upper()), heading_style))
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


def _generate_two_column_pdf(
    profile: CVProfile,
    target: Path,
    analysis: ATSAnalysis | None,
    compress: bool,
    template: CVTemplate,
    language: Language,
) -> ExportResult:
    warnings: list[str] = []
    is_sidebar = template is CVTemplate.MODERN_SIDEBAR
    margin = 0.55 * inch
    page_width, page_height = LETTER
    usable_width = page_width - 2 * margin
    gap = 0.22 * inch
    sidebar_width = usable_width * (0.33 if is_sidebar else 0.38)
    main_width = usable_width - sidebar_width - gap
    frame_height = page_height - 2 * margin
    sidebar_color = HexColor("#312E81") if is_sidebar else HexColor("#F1F5F9")
    sidebar_text = HexColor("#FFFFFF") if is_sidebar else HexColor("#0F172A")
    accent_color = HexColor("#C4B5FD") if is_sidebar else HexColor("#0F766E")
    main_text = HexColor("#0F172A")
    secondary_text = HexColor("#475569")

    styles = getSampleStyleSheet()
    name_style = ParagraphStyle(
        "ModernName",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=20 if is_sidebar else 18,
        leading=24,
        textColor=sidebar_text,
        spaceAfter=5,
    )
    role_style = ParagraphStyle(
        "ModernRole",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        textColor=accent_color,
        spaceAfter=14,
    )
    sidebar_heading = ParagraphStyle(
        "ModernSidebarHeading",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=12,
        textColor=accent_color,
        spaceBefore=10,
        spaceAfter=5,
    )
    sidebar_body = ParagraphStyle(
        "ModernSidebarBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=11,
        textColor=sidebar_text,
        spaceAfter=4,
    )
    main_heading = ParagraphStyle(
        "ModernMainHeading",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=14,
        textColor=accent_color,
        spaceBefore=9,
        spaceAfter=5,
    )
    main_body = ParagraphStyle(
        "ModernMainBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13,
        textColor=main_text,
        spaceAfter=5,
    )
    main_item = ParagraphStyle(
        "ModernMainItem",
        parent=main_body,
        leftIndent=10,
        firstLineIndent=-8,
        spaceAfter=5,
    )

    def draw_sidebar(canvas, _document) -> None:
        canvas.saveState()
        canvas.setFillColor(sidebar_color)
        canvas.rect(margin, margin, sidebar_width, frame_height, fill=1, stroke=0)
        canvas.restoreState()

    first_page = PageTemplate(
        id="ModernFirstPage",
        frames=[
            Frame(
                margin,
                margin,
                sidebar_width,
                frame_height,
                leftPadding=11,
                rightPadding=11,
                topPadding=13,
                bottomPadding=8,
                id="modern_sidebar",
            ),
            Frame(
                margin + sidebar_width + gap,
                margin,
                main_width,
                frame_height,
                leftPadding=0,
                rightPadding=0,
                topPadding=8,
                bottomPadding=0,
                id="modern_main",
            ),
        ],
        onPage=draw_sidebar,
    )
    continuation = PageTemplate(
        id="ModernContinuation",
        frames=[
            Frame(
                margin,
                margin,
                usable_width,
                frame_height,
                leftPadding=0,
                rightPadding=0,
                topPadding=0,
                bottomPadding=0,
                id="modern_continuation",
            )
        ],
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
        pageCompression=0 if compress else 0,
    )
    doc.addPageTemplates([first_page, continuation])

    contact = profile.contact
    sidebar_story: list = [
        Paragraph(_escape_pdf(contact.full_name), name_style),
        Paragraph(_escape_pdf(contact.role_title), role_style),
        Paragraph("CONTACT" if language == "en" else "CONTACTO", sidebar_heading),
    ]
    for detail in (contact.email, contact.phone, contact.location):
        if detail.strip():
            sidebar_story.append(Paragraph(_escape_pdf(detail), sidebar_body))

    if profile.skills:
        sidebar_story.append(
            Paragraph("SKILLS" if language == "en" else "HABILIDADES", sidebar_heading)
        )
        _append_string_items(sidebar_story, profile.skills, sidebar_body, "• ")
    if profile.education:
        sidebar_story.append(
            Paragraph("EDUCATION" if language == "en" else "FORMACIÓN", sidebar_heading)
        )
        _append_string_items(sidebar_story, profile.education, sidebar_body, "• ")

    summary_text = (
        analysis.optimized_summary.strip()
        if analysis and analysis.optimized_summary.strip()
        else profile.summary.strip()
    )
    main_story: list = []
    if analysis and analysis.target_role:
        main_story.extend(
            [
                Paragraph(
                    "TARGET ROLE" if language == "en" else "PUESTO OBJETIVO",
                    main_heading,
                ),
                Paragraph(_escape_pdf(analysis.target_role), main_body),
            ]
        )
    if summary_text:
        main_story.extend(
            [
                Paragraph(
                    "PROFESSIONAL SUMMARY" if language == "en" else "RESUMEN PROFESIONAL",
                    main_heading,
                ),
                Paragraph(_escape_pdf(summary_text), main_body),
            ]
        )
    else:
        warnings.append(
            "The profile has no professional summary."
            if language == "en"
            else "El perfil no incluye resumen profesional."
        )

    if profile.experience:
        main_story.append(
            Paragraph("EXPERIENCE" if language == "en" else "EXPERIENCIA", main_heading)
        )
        _append_string_items(main_story, profile.experience, main_item, "• ")
    if not (profile.skills or profile.experience or profile.education or summary_text):
        warnings.append(
            "The profile has no information to display."
            if language == "en"
            else "El perfil no incluye información para mostrar."
        )

    doc.build(
        [
            NextPageTemplate("ModernContinuation"),
            *sidebar_story,
            FrameBreak(),
            *main_story,
        ]
    )
    if not target.exists() or target.stat().st_size == 0:
        warnings.append(
            "The generated PDF file size could not be verified."
            if language == "en"
            else "No se pudo verificar el tamaño del archivo PDF generado."
        )
        return ExportResult(pdf_path=None, qr_path=None, warnings=warnings)
    return ExportResult(pdf_path=str(target), qr_path=None, warnings=warnings)


def generate_ats_pdf(
    profile: CVProfile,
    output_path: Path | str,
    analysis: ATSAnalysis | None = None,
    compress: bool = False,
    template: CVTemplate = CVTemplate.ATS_CLASSIC,
    language: Language = "en",
) -> ExportResult:
    """Genera un PDF seleccionable con la plantilla de currículum indicada."""
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    if template in (CVTemplate.MODERN_SIDEBAR, CVTemplate.MODERN_MINIMAL):
        return _generate_two_column_pdf(
            profile=profile,
            target=target,
            analysis=analysis,
            compress=compress,
            template=template,
            language=language,
        )

    warnings: list[str] = []
    is_compact = template is CVTemplate.ATS_COMPACT

    styles = getSampleStyleSheet()
    primary_dark = HexColor("#0F172A")
    secondary_text = HexColor("#334155")

    name_style = ParagraphStyle(
        "ATSName",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=15 if is_compact else 16,
        leading=18 if is_compact else 20,
        textColor=primary_dark,
        alignment=TA_LEFT,
        spaceAfter=4,
    )
    meta_style = ParagraphStyle(
        "ATSMeta",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9 if is_compact else 9.5,
        leading=12 if is_compact else 13,
        textColor=secondary_text,
        alignment=TA_LEFT,
        spaceAfter=4,
    )
    heading_style = ParagraphStyle(
        "ATSHeading",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=10 if is_compact else 11,
        leading=12 if is_compact else 14,
        textColor=primary_dark,
        alignment=TA_LEFT,
    )
    body_style = ParagraphStyle(
        "ATSBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5 if is_compact else 10,
        leading=12 if is_compact else 14,
        textColor=primary_dark,
        alignment=TA_LEFT,
        spaceAfter=4,
    )
    item_style = ParagraphStyle(
        "ATSItem",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9 if is_compact else 9.8,
        leading=11 if is_compact else 13.5,
        textColor=primary_dark,
        leftIndent=10,
        firstLineIndent=-8,
        alignment=TA_LEFT,
        spaceAfter=3,
    )

    margin = (0.45 if is_compact else 0.65) * inch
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
        target_role_label = (
            "Target role:" if language == "en" else "Puesto objetivo:"
        )
        story.append(
            Paragraph(
                f"<b>{target_role_label}</b> {_escape_pdf(analysis.target_role)}",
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
        _add_section_heading(story, "Resumen Profesional", heading_style, language)
        story.append(Paragraph(_escape_pdf(summary_text), body_style))
    else:
        warnings.append(
            "The profile has no professional summary."
            if language == "en"
            else "El perfil no incluye resumen profesional."
        )

    # Habilidades
    if profile.skills:
        _add_section_heading(story, "Habilidades", heading_style, language)
        clean_skills = [
            _escape_pdf(skill) for skill in profile.skills if skill.strip()
        ]
        if clean_skills:
            story.append(Paragraph(" · ".join(clean_skills), body_style))

    # Experiencia
    if profile.experience:
        _add_section_heading(story, "Experiencia", heading_style, language)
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
        _add_section_heading(story, "Educación", heading_style, language)
        _append_string_items(story, profile.education, item_style, bullet_prefix="• ")

    doc.build(story)

    if not target.exists() or target.stat().st_size == 0:
        warnings.append(
            "The generated PDF file size could not be verified."
            if language == "en"
            else "No se pudo verificar el tamaño del archivo PDF generado."
        )
        return ExportResult(pdf_path=None, qr_path=None, warnings=warnings)

    return ExportResult(pdf_path=str(target), qr_path=None, warnings=warnings)