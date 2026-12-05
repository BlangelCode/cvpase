from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

import flet as ft


def navigation_sidebar(
    on_change: Callable[[int], None],
    language_control: ft.Control,
) -> ft.Container:
    """Crea una barra lateral fija con selección visible para cada vista."""
    navigation_items: list[ft.Container] = []
    navigation_styles: list[tuple[ft.Icon, ft.Text]] = []
    destinations = [
        ("Perfil y ATS", ft.Icons.PERSON_OUTLINE),
        ("Entrevista", ft.Icons.QUESTION_ANSWER_OUTLINED),
        ("Exportar PDF y QR", ft.Icons.FILE_DOWNLOAD_OUTLINED),
    ]

    def select_item(selected_index: int) -> None:
        for index, item in enumerate(navigation_items):
            selected = index == selected_index
            item.bgcolor = ft.Colors.PURPLE_50 if selected else ft.Colors.TRANSPARENT
            icon, label = navigation_styles[index]
            icon.color = ft.Colors.PURPLE_700 if selected else ft.Colors.GREY_600
            label.color = ft.Colors.PURPLE_800 if selected else ft.Colors.GREY_700
            label.weight = ft.FontWeight.BOLD if selected else ft.FontWeight.W_500
        on_change(selected_index)

    for index, (label, icon) in enumerate(destinations):
        icon_control = ft.Icon(
            icon,
            color=ft.Colors.PURPLE_700 if index == 0 else ft.Colors.GREY_600,
            size=20,
        )
        label_control = ft.Text(
            label,
            size=14,
            weight=ft.FontWeight.BOLD if index == 0 else ft.FontWeight.W_500,
            color=ft.Colors.PURPLE_800 if index == 0 else ft.Colors.GREY_700,
        )
        navigation_styles.append((icon_control, label_control))
        navigation_items.append(
            ft.Container(
                data=index,
                height=48,
                border_radius=10,
                bgcolor=ft.Colors.PURPLE_50 if index == 0 else ft.Colors.TRANSPARENT,
                padding=ft.Padding.symmetric(horizontal=12, vertical=10),
                ink=True,
                ink_color=ft.Colors.PURPLE_100,
                content=ft.Row(
                    spacing=12,
                    controls=[icon_control, label_control],
                ),
                on_click=lambda _event, item_index=index: select_item(item_index),
            )
        )

    return ft.Container(
        width=248,
        padding=ft.Padding.symmetric(horizontal=16, vertical=22),
        bgcolor=ft.Colors.WHITE,
        content=ft.Column(
            expand=True,
            spacing=12,
            controls=[
                ft.Column(
                    spacing=2,
                    controls=[
                        ft.Row(
                            spacing=8,
                            controls=[
                                ft.Icon(
                                    ft.Icons.WORK_OUTLINE,
                                    color=ft.Colors.PURPLE_700,
                                    size=26,
                                ),
                                ft.Text("CVPase", size=21, weight=ft.FontWeight.BOLD),
                                ft.Container(expand=True),
                                language_control,
                            ],
                        ),
                        ft.Text(
                            "ASISTENTE PROFESIONAL",
                            size=10,
                            color=ft.Colors.GREY_600,
                            weight=ft.FontWeight.BOLD,
                        ),
                    ],
                ),
                ft.Divider(height=20, color=ft.Colors.GREY_200),
                ft.Text(
                    "HERRAMIENTAS",
                    size=11,
                    color=ft.Colors.GREY_600,
                    weight=ft.FontWeight.BOLD,
                ),
                *navigation_items,
                ft.Container(expand=True),
                ft.Container(
                    bgcolor=ft.Colors.GREY_50,
                    border_radius=10,
                    padding=12,
                    content=ft.Row(
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.START,
                        controls=[
                            ft.Icon(
                                ft.Icons.SHIELD_OUTLINED,
                                color=ft.Colors.PURPLE_700,
                                size=18,
                            ),
                            ft.Text(
                                "Tus datos se procesan localmente.",
                                size=11,
                                color=ft.Colors.GREY_700,
                                expand=True,
                            ),
                        ],
                    ),
                ),
            ],
        ),
    )


def styled_text_field(**kwargs: Any) -> ft.TextField:
    """Crea campos con relleno y foco coordinados con el estilo de la interfaz."""
    return ft.TextField(
        filled=True,
        fill_color=ft.Colors.WHITE,
        border={
            ft.ControlState.DEFAULT: ft.OutlineInputBorder(
                border_radius=8,
                side=ft.BorderSide(color=ft.Colors.GREY_300, width=1),
            ),
            ft.ControlState.FOCUSED: ft.OutlineInputBorder(
                border_radius=8,
                side=ft.BorderSide(color=ft.Colors.PURPLE_700, width=2),
            ),
        },
        content_padding=12,
        **kwargs,
    )


def primary_action_button(
    text: str,
    icon: ft.IconData,
    on_click: Callable[[ft.Event[ft.Button]], None],
) -> ft.Button:
    """Crea un botón principal consistente con los colores de la aplicación."""
    return ft.Button(
        text,
        icon=icon,
        bgcolor=ft.Colors.PURPLE_700,
        color=ft.Colors.WHITE,
        elevation=0,
        height=44,
        on_click=on_click,
    )


def secondary_action_button(
    text: str,
    icon: ft.IconData,
    on_click: Callable[[ft.Event[ft.Button]], None],
) -> ft.Button:
    """Crea un botón secundario para acceder a la edición del CV."""
    return ft.Button(
        text,
        icon=icon,
        bgcolor=ft.Colors.PURPLE_50,
        color=ft.Colors.PURPLE_800,
        elevation=0,
        height=40,
        on_click=on_click,
    )


def privacy_banner() -> ft.Container:
    """Muestra un aviso visible de privacidad y alcance local del MVP."""
    return ft.Container(
        bgcolor=ft.Colors.PURPLE_50,
        border=ft.Border.all(1, ft.Colors.PURPLE_200),
        border_radius=10,
        padding=12,
        content=ft.Row(
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[
                ft.Icon(ft.Icons.SHIELD_OUTLINED, color=ft.Colors.PURPLE_700, size=20),
                ft.Column(
                    spacing=2,
                    expand=True,
                    controls=[
                        ft.Text(
                            "Privacidad y enfoque ODS 8 (Trabajo decente)",
                            weight=ft.FontWeight.BOLD,
                            size=13,
                            color=ft.Colors.PURPLE_900,
                        ),
                        ft.Text(
                            "Usa solo información profesional básica (nombre, rol, contacto, "
                            "habilidades, experiencia y formación). No ingreses documentos de "
                            "identidad, cuentas bancarias ni direcciones exactas.",
                            size=12,
                            color=ft.Colors.PURPLE_900,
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
        elevation=0,
        bgcolor=ft.Colors.WHITE,
        content=ft.Container(
            padding=16,
            border_radius=12,
            border=ft.Border.all(1, ft.Colors.GREY_200),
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