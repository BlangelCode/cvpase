from __future__ import annotations

from typing import Callable

import flet as ft

from ui.components import section_card, secondary_action_button


def build_export_view(
    pdf_controls: list[ft.Control],
    template_options: ft.Control,
    preview_control: ft.Control,
    qr_controls: list[ft.Control],
    status_control: ft.Control,
    on_edit_cv: Callable[[ft.Event[ft.Button]], None],
) -> ft.Control:
    """Construye la vista de exportación PDF y tarjeta QR."""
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
                            ft.Text("PDF y QR", size=26, weight=ft.FontWeight.BOLD),
                            ft.Text(
                                "Prepara tu currículum y comparte tus datos de contacto.",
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
            status_control,
            ft.Row(
                expand=True,
                vertical_alignment=ft.CrossAxisAlignment.START,
                spacing=14,
                controls=[
                    ft.Container(
                        expand=True,
                        content=section_card(
                            "Vista previa del CV",
                            "Selecciona un diseño y revisa cómo quedará tu currículum.",
                            [
                                *pdf_controls,
                                template_options,
                                preview_control,
                            ],
                        ),
                    ),
                    ft.Container(
                        expand=True,
                        content=section_card(
                            "Código QR vCard",
                            "Comparte tus datos profesionales con un código QR.",
                            qr_controls,
                        ),
                    ),
                ],
            ),
        ],
    )
