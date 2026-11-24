from __future__ import annotations

from pathlib import Path
import flet as ft


def privacy_banner() -> ft.Container:
    """Muestra un aviso visible de privacidad y alcance local del MVP."""
    return ft.Container(
        bgcolor=ft.Colors.BLUE_50,
        border=ft.Border.all(1, ft.Colors.BLUE_200),
        border_radius=10,
        padding=12,
        content=ft.Row(
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[
                ft.Icon(ft.Icons.SHIELD_OUTLINED, color=ft.Colors.BLUE_700, size=20),
                ft.Column(
                    spacing=2,
                    expand=True,
                    controls=[
                        ft.Text(
                            "Privacidad y enfoque ODS 8 (Trabajo decente)",
                            weight=ft.FontWeight.BOLD,
                            size=13,
                            color=ft.Colors.BLUE_900,
                        ),
                        ft.Text(
                            "Usa solo información profesional básica (nombre, rol, contacto, "
                            "habilidades, experiencia y formación). No ingreses documentos de "
                            "identidad, cuentas bancarias ni direcciones exactas.",
                            size=12,
                            color=ft.Colors.BLUE_900,
                        ),
                    ],
                ),
            ],
        ),
    )


def section_card(
    title: str,
    subtitle: str,
    body_controls: list[ft.Control],
) -> ft.Card:
    """Envuelve un bloque funcional en una tarjeta estructurada."""
    return ft.Card(
        elevation=1,
        content=ft.Container(
            padding=16,
            border_radius=12,
            content=ft.Column(
                spacing=12,
                controls=[
                    ft.Column(
                        spacing=2,
                        controls=[
                            ft.Text(title, size=17, weight=ft.FontWeight.BOLD),
                            ft.Text(subtitle, size=12, color=ft.Colors.GREY_700),
                        ],
                    ),
                    ft.Divider(height=1),
                    *body_controls,
                ],
            ),
        ),
    )


def keyword_chips(
    title: str,
    items: list[str],
    bg_color: str,
    text_color: str,
) -> ft.Column:
    """Renderiza etiquetas limpias para palabras clave coincidentes o faltantes."""
    if not items:
        chip_controls: list[ft.Control] = [
            ft.Text("Sin elementos en esta categoría.", size=12, italic=True, color=ft.Colors.GREY_600)
        ]
    else:
        chip_controls = [
            ft.Container(
                bgcolor=bg_color,
                padding=ft.Padding.symmetric(horizontal=10, vertical=5),
                border_radius=20,
                content=ft.Text(item, size=12, weight=ft.FontWeight.W_500, color=text_color),
            )
            for item in items
        ]

    return ft.Column(
        spacing=6,
        controls=[
            ft.Text(f"{title} ({len(items)})", size=13, weight=ft.FontWeight.BOLD),
            ft.Row(wrap=True, spacing=6, run_spacing=6, controls=chip_controls),
        ],
    )


def warnings_box(warnings: list[str]) -> ft.Control:
    """Muestra advertencias no bloqueantes devueltas por los módulos de app/."""
    if not warnings:
        return ft.Container(visible=False)

    return ft.Container(
        bgcolor=ft.Colors.AMBER_50,
        border=ft.Border.all(1, ft.Colors.AMBER_300),
        border_radius=10,
        padding=12,
        content=ft.Column(
            spacing=4,
            controls=[
                ft.Row(
                    spacing=6,
                    controls=[
                        ft.Icon(ft.Icons.WARNING_AMBER_ROUNDED, color=ft.Colors.AMBER_800, size=18),
                        ft.Text(
                            "Avisos del proceso",
                            size=13,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.AMBER_900,
                        ),
                    ],
                ),
                *[
                    ft.Text(f"• {w}", size=12, color=ft.Colors.AMBER_900)
                    for w in warnings
                ],
            ],
        ),
    )


def qr_preview_box(qr_path: Path | None) -> ft.Control:
    """Muestra la ruta y la imagen PNG del QR generado si existe."""
    if qr_path is None or not qr_path.exists():
        return ft.Text(
            "Aún no se ha generado un código QR en esta sesión.",
            size=12,
            color=ft.Colors.GREY_600,
        )

    return ft.Row(
        spacing=14,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Container(
                bgcolor=ft.Colors.WHITE,
                border=ft.Border.all(1, ft.Colors.GREY_300),
                border_radius=8,
                padding=8,
                content=ft.Image(
                    src=str(qr_path),
                    width=130,
                    height=130,
                    fit=ft.BoxFit.CONTAIN,
                ),
            ),
            ft.Column(
                spacing=4,
                expand=True,
                controls=[
                    ft.Text("QR vCard 3.0 exportado", size=13, weight=ft.FontWeight.BOLD),
                    ft.Text(f"Archivo: {qr_path}", size=12, selectable=True),
                    ft.Text(
                        "Nota: el QR guarda la vCard 3.0; la vista rápida de algunos "
                        "teléfonos puede mostrar solo nombre y teléfono al escanear.",
                        size=11,
                        color=ft.Colors.GREY_700,
                    ),
                ],
            ),
        ],
    )