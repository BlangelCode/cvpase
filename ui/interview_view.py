from __future__ import annotations

from typing import Callable

import flet as ft

from ui.components import section_card, secondary_action_button


def build_interview_view(
    practice_controls: list[ft.Control],
    feedback_controls: list[ft.Control],
    on_edit_cv: Callable[[ft.Event[ft.Button]], None],
) -> ft.Control:
    """Construye la vista de entrevista en práctica y retroalimentación."""
    return ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=18,
        controls=[
            ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Column(
                        expand=True,
                        spacing=4,
                        controls=[
                            ft.Text(
                                "Simulador de entrevista",
                                size=26,
                                weight=ft.FontWeight.BOLD,
                            ),
                            ft.Text(
                                "Practica respuestas para el puesto objetivo.",
                                size=13,
                                color=ft.Colors.GREY_700,
                            ),
                        ],
                    ),
                    secondary_action_button(
                        "Añadir/editar CV",
                        ft.Icons.EDIT_OUTLINED,
                        on_edit_cv,
                    ),
                ],
            ),
            ft.Row(
                expand=True,
                spacing=14,
                vertical_alignment=ft.CrossAxisAlignment.START,
                controls=[
                    ft.Container(
                        expand=True,
                        content=section_card(
                            "Práctica de entrevista",
                            "Responde la pregunta actual y evalúa tu respuesta.",
                            practice_controls,
                        ),
                    ),
                    ft.Container(
                        expand=True,
                        content=section_card(
                            "Retroalimentación del turno",
                            "Revisa los comentarios antes de continuar.",
                            feedback_controls,
                        ),
                    ),
                ],
            ),
        ],
    )
