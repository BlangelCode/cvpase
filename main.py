from __future__ import annotations

import flet as ft

from ui.main_window import build_main_window


def main(page: ft.Page) -> None:
    """Punto de entrada de la aplicación de escritorio CVPase."""
    build_main_window(page)


if __name__ == "__main__":
    if hasattr(ft, "run"):
        ft.run(main)
    else:
        ft.app(target=main)