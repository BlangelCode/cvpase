import asyncio
from types import SimpleNamespace

import flet as ft

from app.models import CVTemplate
import ui.main_window as main_window
from ui.main_window import build_main_window


class FakePage:
    def __init__(self) -> None:
        self.controls: list[ft.Control] = []
        self.services = []
        self.active_dialog = None
        self.update_count = 0

    def add(self, *controls: ft.Control) -> None:
        self.controls.extend(controls)

    def show_dialog(self, dialog: ft.AlertDialog) -> None:
        self.active_dialog = dialog

    def pop_dialog(self) -> None:
        self.active_dialog = None

    def update(self) -> None:
        self.update_count += 1


def _walk_controls(root: ft.Control):
    pending = [root]
    while pending:
        control = pending.pop()
        yield control
        pending.extend(getattr(control, "controls", []))
        pending.extend(getattr(control, "actions", []))
        content = getattr(control, "content", None)
        if content is not None:
            pending.append(content)


def test_shared_cv_editor_and_intake_are_available_across_views(monkeypatch):
    export_calls = []

    class FakeFilePicker:
        async def pick_files(self, **kwargs):
            return [SimpleNamespace(name="resume.pdf", path="resume.pdf")]

    monkeypatch.setattr(main_window.ft, "FilePicker", FakeFilePicker)
    monkeypatch.setattr(
        main_window,
        "extract_text_from_pdf",
        lambda path, language="en": ("Experiencia profesional con FastAPI", []),
    )

    def fake_generate_ats_pdf(**kwargs):
        export_calls.append(kwargs)
        return SimpleNamespace(pdf_path=str(kwargs["output_path"]), warnings=[])

    monkeypatch.setattr(main_window, "generate_ats_pdf", fake_generate_ats_pdf)
    page = FakePage()
    build_main_window(page)

    assert page.title == "CVPase — ATS Optimizer, Interview Practice & QR Card"
    shell = page.controls[0]
    sidebar = shell.controls[0]
    language_button = next(
        control
        for control in _walk_controls(sidebar)
        if isinstance(control, ft.Button)
        and getattr(control, "data", None) == "language-toggle"
    )
    language_button.on_click(SimpleNamespace(control=language_button))
    assert page.title == "CVPase — Optimizador ATS, Entrevista y Tarjeta QR"
    language_button.on_click(SimpleNamespace(control=language_button))
    assert page.title == "CVPase — ATS Optimizer, Interview Practice & QR Card"

    view_container = next(
        control
        for control in _walk_controls(shell)
        if getattr(control, "data", None) == "current-view"
    )
    sidebar_items = {
        control.data: control
        for control in _walk_controls(sidebar)
        if isinstance(control, ft.Container) and isinstance(control.data, int)
    }
    assert sidebar.width == 248
    assert shell.controls[2].expand is True
    assert set(sidebar_items) == {0, 1, 2}

    profile_view = view_container.content
    shared_fields = {
        control.label: control
        for control in _walk_controls(page.controls[0])
        if isinstance(control, ft.TextField)
    }
    for label in (
        "Target role for ATS analysis and interview *",
        "Resume text",
    ):
        assert shared_fields[label].expand is True

    expected_titles = ["ATS analysis", "Interview simulator", "PDF & QR"]
    visited_views = []
    for index, expected_title in enumerate(expected_titles):
        sidebar_items[index].on_click(SimpleNamespace(control=sidebar_items[index]))
        visited_views.append(view_container.content)
        actual_title = view_container.content.controls[0].controls[0].controls[0].value
        assert actual_title == expected_title
        assert sidebar_items[index].bgcolor == ft.Colors.PURPLE_50

    template_group = next(
        control
        for control in _walk_controls(visited_views[2])
        if isinstance(control, ft.RadioGroup)
    )
    template_labels = {
        control.label
        for control in _walk_controls(template_group)
        if isinstance(control, ft.Radio)
    }
    assert template_labels == {
        "Classic ATS — one column",
        "Compact ATS — one column",
        "Modern sidebar — two columns",
        "Modern minimal — two columns",
    }
    pdf_card_body = visited_views[2].controls[2].controls[0].content.content.content
    pdf_card_controls = pdf_card_body.controls
    export_button_index = next(
        index
        for index, control in enumerate(pdf_card_controls)
        if isinstance(control, ft.Button) and control.content == "Export PDF"
    )
    template_group_index = pdf_card_controls.index(template_group)
    assert template_group_index == export_button_index + 1

    template_group.value = "modern_sidebar"
    template_group.on_change(SimpleNamespace(control=template_group))
    preview_container = next(
        control
        for control in _walk_controls(visited_views[2])
        if getattr(control, "data", None) == "cv-preview"
    )
    assert preview_container.content.content.controls[0].bgcolor == ft.Colors.INDIGO_900
    export_button = pdf_card_controls[export_button_index]
    export_button.on_click(SimpleNamespace(control=export_button))
    assert export_calls[-1]["template"] is CVTemplate.MODERN_SIDEBAR
    assert export_calls[-1]["output_path"].name == "cv_modern_sidebar.pdf"

    action_buttons = [
        control
        for view in visited_views
        for control in _walk_controls(view)
        if isinstance(control, ft.Button)
    ]
    edit_buttons = [
        button for button in action_buttons if button.content == "Add / edit resume"
    ]
    primary_buttons = [
        button for button in action_buttons if button.content != "Add / edit resume"
    ]
    assert len(edit_buttons) == 3
    assert len(primary_buttons) == 5
    assert all(button.height == 40 for button in edit_buttons)
    assert all(
        button.bgcolor == ft.Colors.PURPLE_700
        and button.color == ft.Colors.WHITE
        and button.height == 44
        for button in primary_buttons
    )

    edit_buttons[0].on_click(SimpleNamespace(control=edit_buttons[0]))
    assert page.active_dialog is not None
    dialog_fields = {
        control.label: control
        for control in _walk_controls(page.active_dialog)
        if isinstance(control, ft.TextField)
    }
    full_name_field = dialog_fields["Full name *"]
    full_name_field.value = "Ada Lovelace"
    save_button = next(
        button
        for button in _walk_controls(page.active_dialog)
        if isinstance(button, ft.Button) and button.content == "Save changes"
    )
    save_button.on_click(SimpleNamespace(control=save_button))
    assert page.active_dialog is None
    assert full_name_field.value == "Ada Lovelace"
    assert any(
        isinstance(control, ft.Text) and control.value == "Ada Lovelace"
        for control in _walk_controls(preview_container)
    )

    edit_buttons[1].on_click(SimpleNamespace(control=edit_buttons[1]))
    assert page.active_dialog is not None
    dialog_fields = {
        control.label: control
        for control in _walk_controls(page.active_dialog)
        if isinstance(control, ft.TextField)
    }
    assert dialog_fields["Full name *"].value == "Ada Lovelace"
    dialog_fields["Full name *"].value = "Discarded change"
    cancel_button = next(
        button
        for button in _walk_controls(page.active_dialog)
        if isinstance(button, ft.Button) and button.content == "Cancel"
    )
    cancel_button.on_click(SimpleNamespace(control=cancel_button))
    assert page.active_dialog is None
    assert full_name_field.value == "Ada Lovelace"

    resume_field = shared_fields["Resume text"]
    upload_box = next(
        control
        for control in _walk_controls(page.controls[0])
        if isinstance(control, ft.Container) and control.height == 100
    )
    asyncio.run(upload_box.on_click(SimpleNamespace(control=upload_box)))
    assert resume_field.value == "Experiencia profesional con FastAPI"

    resume_field.value = (
        "Ángel Mendoza | Python Developer\n"
        "blangel.code@gmail.com +58 412-3417507\n"
        "RESUMEN Desarrollador apasionado por Python y automatización.\n"
        "HABILIDADES Python, SQLite, Git\n"
        "EXPERIENCIA Desarrollo de aplicaciones y automatizaciones.\n"
        "EDUCACIÓN Ingeniería Informática"
    )
    resume_field.on_change(SimpleNamespace(control=resume_field))
    assert full_name_field.value == "Ángel Mendoza"
    assert dialog_fields["Current / target role *"].value == "Python Developer"
    assert dialog_fields["Email *"].value == "blangel.code@gmail.com"
    assert dialog_fields["Phone *"].value == "+58 412-3417507"
    assert "Desarrollador apasionado" in dialog_fields["Professional summary"].value
    assert dialog_fields["Skills (comma- or line-separated)"].value == "Python\nSQLite\nGit"
    assert "Desarrollo de aplicaciones" in dialog_fields["Relevant experience or projects (one per line or separated by ;)"].value

    shared_fields["Target role for ATS analysis and interview *"].value = "FastAPI"
    sidebar_items[0].on_click(SimpleNamespace(control=sidebar_items[0]))
    analyze_button = next(
        button
        for button in _walk_controls(view_container.content)
        if isinstance(button, ft.Button) and button.content == "Analyze"
    )
    analyze_button.on_click(SimpleNamespace(control=analyze_button))
    assert any(
        isinstance(control, ft.Text) and control.value.lower() == "fastapi"
        for control in _walk_controls(page.controls[0])
    )

    assert view_container.content is profile_view
    assert full_name_field.value == "Ángel Mendoza"
    assert "Ángel Mendoza" in resume_field.value
