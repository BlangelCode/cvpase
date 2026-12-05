from __future__ import annotations

from typing import Any, Callable

import flet as ft

from ui.components import (
    primary_action_button,
    privacy_banner,
    section_card,
    secondary_action_button,
)


def build_cv_intake_panel(
    on_upload: Callable[[ft.Event[ft.Container]], Any],
    file_status: ft.Text,
    resume_text_field: ft.TextField,
) -> ft.Container:
    """Muestra el selector de PDF y el campo de texto compartido por las vistas."""
    return ft.Container(
        bgcolor=ft.Colors.WHITE,
        border=ft.Border.all(4, ft.Colors.GREY_200),
        border_radius=12,
        padding=14,
        content=ft.Row(
            expand=True,
            spacing=16,
            vertical_alignment=ft.CrossAxisAlignment.START,
            controls=[
                ft.Column(
                    expand=True,
                    spacing=15,
                    controls=[
                        ft.Text(
                            "CARGAR CV PDF",
                            size=12,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.GREY_800,
                        ),
                        ft.Container(
                            height=100,
                            border=ft.Border.all(1, ft.Colors.GREY_300),
                            border_radius=8,
                            bgcolor=ft.Colors.GREY_50,
                            ink=True,
                            on_click=on_upload,
                            content=ft.Column(
                                alignment=ft.MainAxisAlignment.CENTER,
                                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                spacing=5,
                                width=300,
                                controls=[
                                    ft.Icon(
                                        ft.Icons.UPLOAD_FILE_ROUNDED,
                                        size=25,
                                        color=ft.Colors.PURPLE_700,
                                    ),
                                    ft.Text(
                                        "Haz clic para seleccionar un PDF",
                                        size=13,
                                        color=ft.Colors.GREY_800,
                                    ),
                                    file_status,
                                ],
                            ),
                        ),
                    ],
                ),
                ft.Column(
                    expand=True,
                    spacing=8,
                    controls=[
                        ft.Text(
                            "PEGAR TEXTO DEL CV",
                            size=12,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.GREY_800,
                        ),
                        resume_text_field,
                    ],
                ),
            ],
        ),
    )


def build_cv_editor_dialog(
    profile_controls: list[ft.Control],
    on_save: Callable[[ft.Event[ft.Button]], None],
    on_cancel: Callable[[ft.Event[ft.Button]], None],
) -> ft.AlertDialog:
    """Crea el diálogo único para editar los datos del perfil compartido."""
    return ft.AlertDialog(
        modal=True,
        title=ft.Text("Añadir o editar currículum", weight=ft.FontWeight.BOLD),
        content=ft.Container(
            width=760,
            height=540,
            content=ft.Column(
                expand=True,
                scroll=ft.ScrollMode.AUTO,
                spacing=14,
                controls=[
                    privacy_banner(),
                    section_card(
                        "Datos del perfil",
                        "Los cambios guardados se comparten con ATS, entrevista y exportación.",
                        profile_controls,
                    ),
                ],
            ),
        ),
        actions=[
            secondary_action_button(
                "Cancelar",
                ft.Icons.CLOSE_ROUNDED,
                on_cancel,
            ),
            primary_action_button(
                "Guardar cambios",
                ft.Icons.SAVE_OUTLINED,
                on_save,
            ),
        ],
        actions_alignment=ft.MainAxisAlignment.END,
        bgcolor=ft.Colors.WHITE,
        scrollable=True,
    )
