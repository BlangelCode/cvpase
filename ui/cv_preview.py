from __future__ import annotations

import flet as ft

from app.models import ATSAnalysis, CVProfile, CVTemplate


def _section(title: str, items: list[str], color: str, compact: bool) -> ft.Column:
    controls: list[ft.Control] = [
        ft.Text(
            title.upper(),
            size=9 if compact else 10,
            weight=ft.FontWeight.BOLD,
            color=color,
        ),
        ft.Divider(height=5, thickness=1, color=ft.Colors.GREY_300),
    ]
    controls.extend(
        ft.Text(
            item,
            size=9 if compact else 10,
            color=ft.Colors.GREY_800,
            selectable=True,
        )
        for item in items
        if item.strip()
    )
    return ft.Column(spacing=5, controls=controls)


def _contact_items(profile: CVProfile) -> list[str]:
    contact = profile.contact
    return [
        value
        for value in (contact.email, contact.phone, contact.location)
        if value.strip()
    ]


def build_cv_preview(
    profile: CVProfile | None,
    template: CVTemplate,
    analysis: ATSAnalysis | None = None,
) -> ft.Control:
    """Renderiza una vista previa del perfil usando la plantilla elegida."""
    if profile is None:
        return ft.Container(
            padding=20,
            bgcolor=ft.Colors.WHITE,
            border=ft.Border.all(1, ft.Colors.GREY_200),
            border_radius=8,
            content=ft.Text(
                "Completa los datos del perfil para ver la vista previa.",
                size=12,
                color=ft.Colors.GREY_600,
            ),
        )

    compact = template is CVTemplate.ATS_COMPACT
    modern = template in (CVTemplate.MODERN_SIDEBAR, CVTemplate.MODERN_MINIMAL)
    dark_sidebar = template is CVTemplate.MODERN_SIDEBAR
    accent = (
        ft.Colors.PURPLE_700
        if dark_sidebar
        else ft.Colors.TEAL_800
        if modern
        else ft.Colors.GREY_900
    )
    summary = (
        analysis.optimized_summary.strip()
        if analysis and analysis.optimized_summary.strip()
        else profile.summary.strip()
    )

    if modern:
        sidebar_color = ft.Colors.INDIGO_900 if dark_sidebar else ft.Colors.GREY_100
        sidebar_text = ft.Colors.WHITE if dark_sidebar else ft.Colors.GREY_900
        sidebar_accent = ft.Colors.INDIGO_100 if dark_sidebar else ft.Colors.TEAL_800
        sidebar_controls: list[ft.Control] = [
            ft.Text(
                profile.contact.full_name,
                size=16,
                weight=ft.FontWeight.BOLD,
                color=sidebar_text,
            ),
            ft.Text(
                profile.contact.role_title,
                size=10,
                color=sidebar_accent,
            ),
            _section("Contacto", _contact_items(profile), sidebar_accent, True),
        ]
        if profile.skills:
            sidebar_controls.append(
                _section("Habilidades", profile.skills, sidebar_accent, True)
            )
        if profile.education:
            sidebar_controls.append(
                _section("Formación", profile.education, sidebar_accent, True)
            )

        main_controls: list[ft.Control] = []
        if analysis and analysis.target_role:
            main_controls.append(
                ft.Text(
                    f"Puesto objetivo: {analysis.target_role}",
                    size=9,
                    color=ft.Colors.GREY_600,
                )
            )
        if summary:
            main_controls.append(_section("Resumen profesional", [summary], accent, False))
        if profile.experience:
            main_controls.append(
                _section("Experiencia", profile.experience, accent, False)
            )
        return ft.Container(
            width=440,
            bgcolor=ft.Colors.WHITE,
            border=ft.Border.all(1, ft.Colors.GREY_300),
            border_radius=6,
            padding=12 if dark_sidebar else 16,
            content=ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.START,
                spacing=12,
                controls=[
                    ft.Container(
                        width=142 if dark_sidebar else 150,
                        bgcolor=sidebar_color,
                        border_radius=4,
                        padding=12,
                        content=ft.Column(spacing=9, controls=sidebar_controls),
                    ),
                    ft.Container(
                        expand=True,
                        padding=ft.Padding.only(top=4, right=2),
                        content=ft.Column(spacing=12, controls=main_controls),
                    ),
                ],
            ),
        )

    contact_line = " | ".join(
        value
        for value in (
            profile.contact.role_title,
            profile.contact.location,
            profile.contact.phone,
            profile.contact.email,
        )
        if value.strip()
    )
    controls: list[ft.Control] = [
        ft.Text(
            profile.contact.full_name,
            size=17 if compact else 20,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.GREY_900,
        ),
        ft.Text(contact_line, size=8 if compact else 9, color=ft.Colors.GREY_700),
    ]
    if analysis and analysis.target_role:
        controls.append(
            ft.Text(
                f"Puesto objetivo: {analysis.target_role}",
                size=8 if compact else 9,
                color=ft.Colors.GREY_700,
            )
        )
    if summary:
        controls.append(_section("Resumen profesional", [summary], accent, compact))
    if profile.skills:
        controls.append(_section("Habilidades", profile.skills, accent, compact))
    if profile.experience:
        controls.append(_section("Experiencia", profile.experience, accent, compact))
    if profile.education:
        controls.append(_section("Formación", profile.education, accent, compact))

    return ft.Container(
        width=440,
        bgcolor=ft.Colors.WHITE,
        border=ft.Border.all(1, ft.Colors.GREY_300),
        border_radius=6,
        padding=18 if compact else 24,
        content=ft.Column(spacing=10 if compact else 13, controls=controls),
    )
