from __future__ import annotations

from pathlib import Path
import re
import flet as ft

from app.cv_parser import analyze_cv_for_role, extract_text_from_pdf, parse_cv_text
from app.interview_ai import (
    advance_session_turn,
    create_interview_session,
    evaluate_turn,
    generate_next_question,
)
from app.models import (
    ATSAnalysis,
    ContactInfo,
    CVProfile,
    CVTemplate,
    CV_TEMPLATE_LABELS,
    InterviewSession,
)
from app.pdf_ats_gen import generate_ats_pdf
from app.vcard_gen import generate_contact_qr
from ui.components import (
    keyword_chips,
    navigation_sidebar,
    primary_action_button,
    qr_preview_box,
    styled_text_field,
    warnings_box,
)
from ui.cv_editor import build_cv_editor_dialog, build_cv_intake_panel
from ui.cv_preview import build_cv_preview
from ui.export_view import build_export_view
from ui.interview_view import build_interview_view
from ui.profile_ats_view import build_profile_ats_view
from ui.translations import Translator


def _split_lines_or_commas(raw: str) -> list[str]:
    """Divide entradas de múltiples líneas o separadas por coma/punto y coma."""
    parts: list[str] = []
    for line in raw.splitlines():
        for chunk in re.split(r"[,;]+", line):
            cleaned = " ".join(chunk.strip().split())
            if cleaned:
                parts.append(cleaned)
    return parts


def build_main_window(page: ft.Page) -> None:
    """Construye la ventana principal de CVPase y conecta el flujo completo."""
    translator = Translator(language="en")
    page.title = translator.translate(
        "CVPase — Optimizador ATS, Entrevista y Tarjeta QR"
    )
    page.theme_mode = ft.ThemeMode.LIGHT
    page.scroll = None
    page.padding = 0
    page.bgcolor = ft.Colors.GREY_50

    output_dir = Path("output")
    output_dir.mkdir(parents=True, exist_ok=True)

    current_analysis: ATSAnalysis | None = None
    current_session: InterviewSession | None = None
    current_profile: CVProfile | None = None
    active_warnings: list[str] = []
    last_qr_path: Path | None = None
    last_export_kind = "initial"
    last_export_path: str | None = None
    last_pdf_template = CVTemplate.ATS_CLASSIC
    profile_editor_snapshot: list[str] = []
    profile_editor_dialog: ft.AlertDialog | None = None

    # --- Campos de Perfil y Contacto ---
    full_name_field = styled_text_field(label="Nombre completo *", value="Name Lastname", expand=True)
    role_title_field = styled_text_field(
        label="Rol principal actual / objetivo *",
        value="Developer",
        expand=True,
    )
    phone_field = styled_text_field(label="Teléfono *", value="+00 0000000000", expand=True)
    email_field = styled_text_field(
        label="Correo electrónico *",
        value="mail@example.com",
        expand=True,
    )
    location_field = styled_text_field(
        label="Ciudad / Región (sin dirección exacta)",
        expand=True,
    )
    target_role_field = styled_text_field(
        label="Puesto objetivo para análisis ATS y entrevista *",
        expand=True,
    )
    summary_field = styled_text_field(
        label="Resumen profesional",
        multiline=True,
        min_lines=2,
        max_lines=4,
        expand=True,
    )
    skills_field = styled_text_field(
        label="Habilidades (separadas por coma o línea)",
        multiline=True,
        min_lines=2,
        max_lines=3,
        expand=True,
    )
    experience_field = styled_text_field(
        label="Experiencia o proyectos relevantes (uno por línea o separado por ;)",
        multiline=True,
        min_lines=2,
        max_lines=4,
        expand=True,
    )
    education_field = styled_text_field(
        label="Formación académica (uno por línea o separado por ;)",
        multiline=True,
        min_lines=2,
        max_lines=3,
        expand=True,
    )

    # --- Entrada compartida del currículum ---
    cv_raw_text_field = styled_text_field(
        label="Texto del currículum",
        hint_text="Pega aquí el texto de tu currículum...",
        multiline=True,
        min_lines=2,
        max_lines=3,
        expand=True,
        width=600,
    )
    cv_file_status = ft.Text(
        "Ningún PDF seleccionado",
        size=11,
        color=ft.Colors.GREY_600,
        max_lines=1,
        overflow=ft.TextOverflow.ELLIPSIS,
    )
    file_picker = ft.FilePicker()
    page.services.append(file_picker)

    profile_editor_fields = [
        full_name_field,
        role_title_field,
        phone_field,
        email_field,
        location_field,
        summary_field,
        skills_field,
        experience_field,
        education_field,
    ]
    ats_results_container = ft.Column(
        spacing=10,
        controls=[
            ft.Text(
                "Ejecuta 'Analizar CV para el puesto' para ver coincidencias, "
                "faltantes, recomendaciones y resumen optimizado.",
                size=12,
                color=ft.Colors.GREY_600,
            )
        ],
    )

    # --- Controles de Entrevista ---
    interview_ai_switch = ft.Switch(label="IA", value=False)
    question_text = ft.Text(
        "Inicia una sesión de entrevista para recibir tu primera pregunta.",
        size=14,
        weight=ft.FontWeight.W_600,
    )
    answer_field = styled_text_field(
        label="Tu respuesta",
        multiline=True,
        min_lines=3,
        max_lines=5,
        hint_text="Describe contexto, acciones que realizaste y resultados observables...",
        expand=True,
    )
    feedback_text = ft.Text(
        "Aquí aparecerá la retroalimentación de tu respuesta.",
        size=13,
        color=ft.Colors.GREY_800,
    )
    turn_counter_text = ft.Text("Turno: 0", size=12, color=ft.Colors.GREY_700)

    # --- Controles de Exportación ---
    export_status_text = ft.Text(
        "Archivos de salida en carpeta: output/",
        size=12,
        color=ft.Colors.GREY_700,
    )
    qr_preview_container = ft.Column(
        spacing=8,
        controls=[qr_preview_box(None)],
    )
    warnings_container = ft.Column(spacing=8, controls=[])

    def set_warnings(new_warnings: list[str]) -> None:
        nonlocal active_warnings
        active_warnings = list(new_warnings)
        warnings_container.controls = [warnings_box(active_warnings)]
        translator.apply(warnings_container)
        page.update()

    def update_export_status() -> None:
        if last_export_kind == "pdf":
            template_label = translator.translate(CV_TEMPLATE_LABELS[last_pdf_template])
            prefix = translator.translate("PDF generado en:")
            export_status_text.value = f"{prefix} {last_export_path} — {template_label}"
        elif last_export_kind == "qr":
            prefix = translator.translate("QR vCard 3.0 generado en:")
            export_status_text.value = f"{prefix} {last_export_path}"
        else:
            export_status_text.value = translator.translate(
                "Archivos de salida en carpeta: output/"
            )
        translator.apply(export_status_text)

    def apply_parsed_cv_text(raw_text: str) -> None:
        parsed = parse_cv_text(raw_text)
        if not parsed:
            return

        field_mapping = {
            "full_name": full_name_field,
            "role_title": role_title_field,
            "phone": phone_field,
            "email": email_field,
            "location": location_field,
            "summary": summary_field,
            "skills": skills_field,
            "experience": experience_field,
            "education": education_field,
        }
        for field in field_mapping.values():
            field.value = ""
        target_role_field.value = ""
        for key, field in field_mapping.items():
            value = parsed.get(key)
            if isinstance(value, list):
                field.value = "\n".join(value)
            elif isinstance(value, str) and value.strip():
                field.value = value.strip()

        role_title = parsed.get("role_title")
        if isinstance(role_title, str) and role_title.strip():
            target_role_field.value = role_title.strip()

        refresh_cv_preview()

    def on_cv_text_change(_: ft.Event[ft.TextField]) -> None:
        apply_parsed_cv_text(cv_raw_text_field.value or "")

    cv_raw_text_field.on_change = on_cv_text_change

    def build_profile_from_form() -> CVProfile | None:
        nonlocal current_profile
        try:
            contact = ContactInfo(
                full_name=full_name_field.value or "",
                role_title=role_title_field.value or "",
                phone=phone_field.value or "",
                email=email_field.value or "",
                location=location_field.value or "",
            )
            current_profile = CVProfile(
                contact=contact,
                summary=summary_field.value or "",
                skills=_split_lines_or_commas(skills_field.value or ""),
                experience=_split_lines_or_commas(experience_field.value or ""),
                education=_split_lines_or_commas(education_field.value or ""),
                raw_text=cv_raw_text_field.value or "",
            )
            return current_profile
        except Exception as exc:  # noqa: BLE001
            prefix = translator.translate("Revisa los campos del perfil:")
            set_warnings([f"{prefix} {exc}"])
            return None

    current_profile = build_profile_from_form()
    selected_template = CVTemplate.ATS_CLASSIC
    cv_preview_container = ft.Container(data="cv-preview")

    def build_preview_profile() -> CVProfile | None:
        if current_profile is None:
            return None
        contact = current_profile.contact.model_copy(
            update={
                "full_name": full_name_field.value or "",
                "role_title": role_title_field.value or "",
                "phone": phone_field.value or "",
                "email": email_field.value or "",
                "location": location_field.value or "",
            }
        )
        return current_profile.model_copy(
            update={
                "contact": contact,
                "summary": summary_field.value or "",
                "skills": _split_lines_or_commas(skills_field.value or ""),
                "experience": _split_lines_or_commas(experience_field.value or ""),
                "education": _split_lines_or_commas(education_field.value or ""),
                "raw_text": cv_raw_text_field.value or "",
            }
        )

    def refresh_cv_preview() -> None:
        cv_preview_container.content = build_cv_preview(
            profile=build_preview_profile(),
            template=selected_template,
            analysis=current_analysis,
        )
        translator.apply(cv_preview_container)
        page.update()

    def on_profile_draft_change(_: ft.Event[ft.TextField]) -> None:
        refresh_cv_preview()

    for editor_field in profile_editor_fields:
        editor_field.on_change = on_profile_draft_change
    refresh_cv_preview()

    def render_ats_analysis(analysis: ATSAnalysis) -> None:
        keyword_count = len(analysis.matched_keywords) + len(analysis.missing_keywords)
        score = round(len(analysis.matched_keywords) / keyword_count * 100) if keyword_count else 0

        ats_results_container.controls = [
            ft.Row(
                expand=True,
                spacing=18,
                vertical_alignment=ft.CrossAxisAlignment.START,
                controls=[
                    ft.Column(
                        expand=True,
                        spacing=12,
                        controls=[
                            ft.Row(
                                spacing=12,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    ft.ProgressRing(
                                        value=score / 100,
                                        width=48,
                                        height=48,
                                        stroke_width=6,
                                        color=ft.Colors.GREEN_700,
                                    ),
                                    ft.Column(
                                        spacing=2,
                                        controls=[
                                            ft.Text("Compatibilidad ATS", size=12),
                                            ft.Text(
                                                f"{score}%",
                                                size=19,
                                                weight=ft.FontWeight.BOLD,
                                            ),
                                        ],
                                    ),
                                ],
                            ),
                            keyword_chips(
                                "Palabras clave presentes",
                                analysis.matched_keywords,
                                ft.Colors.GREEN_100,
                                ft.Colors.GREEN_900,
                            ),
                            keyword_chips(
                                "Palabras clave faltantes",
                                analysis.missing_keywords,
                                ft.Colors.RED_100,
                                ft.Colors.RED_900,
                            ),
                        ],
                    ),
                    ft.Column(
                        expand=True,
                        spacing=8,
                        controls=[
                            ft.Text(
                                "Recomendaciones",
                                size=13,
                                weight=ft.FontWeight.BOLD,
                            ),
                            *[
                                ft.Text(f"• {rec}", size=12)
                                for rec in analysis.recommendations
                            ],
                        ],
                    ),
                    ft.Column(
                        expand=True,
                        spacing=8,
                        controls=[
                            ft.Text(
                                "Resumen optimizado",
                                size=13,
                                weight=ft.FontWeight.BOLD,
                            ),
                            styled_text_field(
                                label="Borrador editable",
                                value=analysis.optimized_summary,
                                multiline=True,
                                min_lines=3,
                                max_lines=5,
                                expand=True,
                            ),
                        ],
                    ),
                ],
            ),
        ]
        translator.apply(ats_results_container)
        refresh_cv_preview()

    def on_analyze_ats(_: ft.Event[ft.Button]) -> None:
        nonlocal current_analysis
        profile = build_profile_from_form()
        if profile is None:
            return

        target_role = (target_role_field.value or "").strip() or profile.contact.role_title
        current_analysis = analyze_cv_for_role(
            profile=profile,
            target_role=target_role,
            language=translator.language,
        )
        render_ats_analysis(current_analysis)
        set_warnings([])

    def on_start_interview(_: ft.Event[ft.Button]) -> None:
        nonlocal current_session
        profile = build_profile_from_form()
        target_role = (role_title_field.value or "").strip() or (
            profile.contact.role_title if profile else "Rol profesional"
        )
        mode = "ai" if interview_ai_switch.value else "local"
        session_warnings: list[str] = []

        session = create_interview_session(
            target_role=target_role,
            mode=mode,
            profile=profile,
            language=translator.language,
        )
        current_session = session
        answer_field.value = ""
        feedback_text.value = translator.translate(
            "Responde la pregunta actual y pulsa 'Evaluar y siguiente turno'."
        )
        question_text.value = session.turns[-1].question
        turn_label = "Turn" if translator.language == "en" else "Turno"
        turn_counter_text.value = f"{turn_label}: {len(session.turns)}"
        translator.apply(question_text)
        translator.apply(feedback_text)
        translator.apply(turn_counter_text)
        set_warnings(session_warnings)

    def on_evaluate_and_next(_: ft.Event[ft.Button]) -> None:
        nonlocal current_session
        if current_session is None or not current_session.turns:
            set_warnings(["Primero inicia una sesión de entrevista."])
            return

        profile = build_profile_from_form()
        idx = len(current_session.turns) - 1
        turn_warnings: list[str] = []

        evaluate_turn(
            session=current_session,
            turn_index=idx,
            answer=answer_field.value or "",
            profile=profile,
            warnings=turn_warnings,
            language=translator.language,
        )
        feedback_text.value = current_session.turns[idx].feedback

        next_turn = advance_session_turn(
            session=current_session,
            current_turn_index=idx,
            answer=answer_field.value or "",
            profile=profile,
            warnings=turn_warnings,
            language=translator.language,
        )
        answer_field.value = ""
        question_text.value = next_turn.question
        turn_label = "Turn" if translator.language == "en" else "Turno"
        turn_counter_text.value = f"{turn_label}: {len(current_session.turns)}"
        translator.apply(question_text)
        translator.apply(feedback_text)
        translator.apply(turn_counter_text)
        set_warnings(turn_warnings)

    def on_export_pdf(_: ft.Event[ft.Button]) -> None:
        nonlocal last_export_kind, last_export_path, last_pdf_template
        profile = build_profile_from_form()
        if profile is None:
            return

        pdf_target = output_dir / "cv_ats.pdf"
        if selected_template is not CVTemplate.ATS_CLASSIC:
            pdf_target = output_dir / f"cv_{selected_template.value}.pdf"
        result = generate_ats_pdf(
            profile=profile,
            output_path=pdf_target,
            analysis=current_analysis,
            template=selected_template,
            language=translator.language,
        )
        last_export_kind = "pdf"
        last_export_path = result.pdf_path
        last_pdf_template = selected_template
        update_export_status()
        set_warnings(result.warnings)

    def on_export_qr(_: ft.Event[ft.Button]) -> None:
        nonlocal last_qr_path, last_export_kind, last_export_path
        profile = build_profile_from_form()
        if profile is None:
            return

        qr_target = output_dir / "contacto_vcard.png"
        note_source = (
            current_analysis.optimized_summary
            if current_analysis and current_analysis.optimized_summary
            else profile.summary
        )
        saved_path = generate_contact_qr(
            contact=profile.contact,
            output_path=qr_target,
            note=note_source,
            max_note_len=160,
        )
        last_qr_path = Path(saved_path)
        qr_preview_container.controls = [qr_preview_box(last_qr_path)]
        translator.apply(qr_preview_container)
        last_export_kind = "qr"
        last_export_path = str(last_qr_path)
        update_export_status()
        set_warnings([])

    async def on_pick_pdf(_: ft.Event[ft.Container]) -> None:
        selected_files = await file_picker.pick_files(
            dialog_title=translator.translate("Selecciona tu currículum en PDF"),
            file_type=ft.FilePickerFileType.CUSTOM,
            allowed_extensions=["pdf"],
            allow_multiple=False,
        )
        if not selected_files:
            return

        selected_file = selected_files[0]
        cv_file_status.value = (
            f"{translator.translate('PDF seleccionado:')} {selected_file.name}"
        )
        translator.apply(cv_file_status)
        if not selected_file.path:
            set_warnings(
                [
                    translator.translate(
                        "No se pudo acceder al PDF seleccionado. Pega el texto del CV manualmente."
                    )
                ]
            )
            return

        extracted_text, parse_warnings = extract_text_from_pdf(
            selected_file.path,
            language=translator.language,
        )
        if extracted_text:
            cv_raw_text_field.value = extracted_text
            apply_parsed_cv_text(extracted_text)
        set_warnings(parse_warnings)

    def on_open_cv_editor(_: ft.Event[ft.Button]) -> None:
        nonlocal profile_editor_snapshot
        if profile_editor_dialog is None:
            raise RuntimeError(
                translator.translate("El editor de currículum no está inicializado.")
            )
        profile_editor_snapshot = [field.value or "" for field in profile_editor_fields]
        page.show_dialog(profile_editor_dialog)

    def on_save_cv_editor(_: ft.Event[ft.Button]) -> None:
        if build_profile_from_form() is None:
            return
        page.pop_dialog()
        refresh_cv_preview()
        set_warnings([])

    def on_cancel_cv_editor(_: ft.Event[ft.Button]) -> None:
        for field, value in zip(
            profile_editor_fields,
            profile_editor_snapshot,
            strict=True,
        ):
            field.value = value
        page.pop_dialog()
        refresh_cv_preview()

    profile_editor_dialog = build_cv_editor_dialog(
        profile_controls=[
            ft.Row(spacing=10, controls=[full_name_field, role_title_field]),
            ft.Row(spacing=10, controls=[phone_field, email_field, location_field]),
            summary_field,
            skills_field,
            experience_field,
            education_field,
        ],
        on_save=on_save_cv_editor,
        on_cancel=on_cancel_cv_editor,
    )
    cv_intake_panel = build_cv_intake_panel(
        on_upload=on_pick_pdf,
        file_status=cv_file_status,
        resume_text_field=cv_raw_text_field,
    )

    profile_view = build_profile_ats_view(
        target_role_control=target_role_field,
        analyze_button=primary_action_button(
            "Analizar",
            ft.Icons.SEARCH_ROUNDED,
            on_analyze_ats,
        ),
        results_control=ats_results_container,
        on_edit_cv=on_open_cv_editor,
    )

    interview_view = build_interview_view(
        practice_controls=[
            ft.Row(
                spacing=12,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text("Local", size=13),
                    interview_ai_switch,
                    primary_action_button(
                        "Iniciar / Reiniciar entrevista",
                        ft.Icons.PLAY_ARROW_ROUNDED,
                        on_start_interview,
                    ),
                ],
            ),
            question_text,
            answer_field,
            primary_action_button(
                "Evaluar y siguiente turno",
                ft.Icons.SEND_ROUNDED,
                on_evaluate_and_next,
            ),
        ],
        feedback_controls=[
            turn_counter_text,
            feedback_text,
        ],
        on_edit_cv=on_open_cv_editor,
    )

    def on_template_change(event: ft.Event[ft.RadioGroup]) -> None:
        nonlocal selected_template
        selected_template = CVTemplate(event.control.value)
        refresh_cv_preview()

    template_options = ft.RadioGroup(
        value=selected_template.value,
        on_change=on_template_change,
        content=ft.Column(
            spacing=2,
            controls=[
                ft.Radio(value=template.value, label=label)
                for template, label in CV_TEMPLATE_LABELS.items()
            ],
        ),
    )

    export_view = build_export_view(
        pdf_controls=[
            primary_action_button(
                "Exportar PDF",
                ft.Icons.PICTURE_AS_PDF_ROUNDED,
                on_export_pdf,
            ),
        ],
        template_options=template_options,
        preview_control=cv_preview_container,
        qr_controls=[
            ft.Column(
                spacing=12,
                controls=[
                    primary_action_button(
                        "Exportar QR vCard (.png)",
                        ft.Icons.QR_CODE_2_ROUNDED,
                        on_export_qr,
                    ),
                    qr_preview_container,
                ],
            ),
        ],
        status_control=export_status_text,
        on_edit_cv=on_open_cv_editor,
    )

    views = [profile_view, interview_view, export_view]
    current_view = ft.Container(
        expand=True,
        data="current-view",
        content=views[0],
    )

    def on_navigation_change(selected_index: int) -> None:
        if not 0 <= selected_index < len(views):
            return
        translator.apply(views[selected_index])
        current_view.content = views[selected_index]
        translator.apply(views)
        translator.apply(page.controls)
        translator.apply(profile_editor_dialog)
        page.update()

    def on_language_toggle(_: ft.Event[ft.Button]) -> None:
        nonlocal current_analysis
        translator.toggle()
        page.title = translator.translate(
            "CVPase — Optimizador ATS, Entrevista y Tarjeta QR"
        )
        language_button.content = "Spanish" if translator.language == "en" else "English"

        if current_analysis is not None:
            profile = build_preview_profile()
            if profile is not None:
                target_role = (
                    (target_role_field.value or "").strip()
                    or profile.contact.role_title
                )
                if len(target_role) >= 2:
                    current_analysis = analyze_cv_for_role(
                        profile=profile,
                        target_role=target_role,
                        language=translator.language,
                    )
                    render_ats_analysis(current_analysis)

        if current_session and current_session.turns:
            profile = build_preview_profile()
            question_warnings: list[str] = []
            pending_turn = current_session.turns[-1]
            pending_turn.question = generate_next_question(
                session=current_session,
                profile=profile,
                warnings=question_warnings,
                language=translator.language,
            )
            question_text.value = pending_turn.question
            previous_index = len(current_session.turns) - 2
            if previous_index >= 0 and current_session.turns[previous_index].answer:
                evaluate_turn(
                    session=current_session,
                    turn_index=previous_index,
                    answer=current_session.turns[previous_index].answer,
                    profile=profile,
                    warnings=question_warnings,
                    language=translator.language,
                )
                feedback_text.value = current_session.turns[previous_index].feedback
            else:
                feedback_text.value = translator.translate(
                    "Aquí aparecerá la retroalimentación de tu respuesta."
                )
            turn_label = "Turn" if translator.language == "en" else "Turno"
            turn_counter_text.value = f"{turn_label}: {len(current_session.turns)}"
            translator.apply(question_text)
            translator.apply(feedback_text)
            translator.apply(turn_counter_text)
            if question_warnings:
                set_warnings(question_warnings)

        update_export_status()
        translator.apply(page.controls)
        translator.apply(profile_editor_dialog)
        page.update()

    language_button = ft.Button(
        "Spanish",
        height=36,
        bgcolor=ft.Colors.PURPLE_50,
        color=ft.Colors.PURPLE_800,
        on_click=on_language_toggle,
        data="language-toggle",
    )
    sidebar = navigation_sidebar(on_navigation_change, language_button)
    main_panel = ft.Container(
        expand=True,
        padding=ft.Padding.symmetric(horizontal=28, vertical=24),
        bgcolor=ft.Colors.GREY_50,
        content=ft.Column(
            expand=True,
            spacing=12,
            controls=[
                cv_intake_panel,
                warnings_container,
                current_view,
            ],
        ),
    )
    page.add(
        ft.Row(
            expand=True,
            spacing=0,
            vertical_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                sidebar,
                ft.VerticalDivider(width=1, color=ft.Colors.GREY_200),
                main_panel,
            ],
        )
    )
    translator.apply(page.controls)
    translator.apply(profile_editor_dialog)