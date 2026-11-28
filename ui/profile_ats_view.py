from __future__ import annotations

from typing import Callable

import flet as ft

from ui.components import section_card, secondary_action_button


def build_profile_ats_view(
    target_role_control: ft.Control,
    analyze_button: ft.Control,
    results_control: ft.Control,
    on_edit_cv: Callable[[ft.Event[ft.Button]], None],
) -> ft.Control:
    """Construye la vista ATS con el puesto objetivo y sus resultados."""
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
                            ft.Text("Análisis ATS", size=26, weight=ft.FontWeight.BOLD),
                            ft.Text(
                                "Compara tu currículum con el puesto objetivo.",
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
                spacing=12,
                vertical_alignment=ft.CrossAxisAlignment.END,
                controls=[
                    ft.Column(
                        expand=True,
                        spacing=4,
                        controls=[
                            ft.Text("Puesto objetivo", size=13, weight=ft.FontWeight.W_500),
                            target_role_control,
                        ],
                    ),
                    analyze_button,
                ],
            ),
            section_card(
                "Resultados del análisis",
                "Coincidencias, recomendaciones y resumen optimizado.",
                [results_control],
            ),
        ],
    )
