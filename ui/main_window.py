from __future__ import annotations

from pathlib import Path
import re
import flet as ft

from app.cv_parser import analyze_cv_for_role, normalize_cv_text
from app.interview_ai import (
    advance_session_turn,
    create_interview_session,
    evaluate_turn,
)
from app.models import ATSAnalysis, ContactInfo, CVProfile, InterviewSession
from app.pdf_ats_gen import generate_ats_pdf
from app.vcard_gen import generate_contact_qr
from ui.components import (
    keyword_chips,
    privacy_banner,
    qr_preview_box,
    section_card,
    warnings_box,
)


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
    page.title = "CVPase — Optimizador ATS, Entrevista y Tarjeta QR"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.scroll = ft.ScrollMode.AUTO
    page.padding = 20

    output_dir = Path("output")
    output_dir.mkdir(parents=True, exist_ok=True)

    current_analysis: ATSAnalysis | None = None
    current_session: InterviewSession | None = None
    active_warnings: list[str] = []
    last_qr_path: Path | None = None

    # --- Campos de Perfil y Contacto ---
    full_name_field = ft.TextField(label="Nombre completo *", value="Ángel López", expand=True)
    role_title_field = ft.TextField(
        label="Rol principal actual / objetivo *",
        value="Desarrollador Python",
        expand=True,
    )
    phone_field = ft.TextField(label="Teléfono *", value="+58 412-0000000", expand=True)
    email_field = ft.TextField(label="Correo electrónico *", value="angel.dev@example.com", expand=True)
    location_field = ft.TextField(
        label="Ciudad / Región (sin dirección exacta)",
        value="Guacara, Carabobo",
        expand=True,
    )
    target_role_field = ft.TextField(
        label="Puesto objetivo para análisis ATS y entrevista *",
        value="Backend Python Developer",
        expand=True,
    )
    summary_field = ft.TextField(
        label="Resumen profesional",
        multiline=True,
        min_lines=2,
        max_lines=4,
        value="Desarrollo soluciones en Python y SQLite con enfoque en automatización y claridad.",
    )
    skills_field = ft.TextField(
        label="Habilidades (separadas por coma o línea)",
        multiline=True,
        min_lines=2,
        max_lines=3,
        value="Python, SQLite3, Git, Flet",
    )
    experience_field = ft.TextField(
        label="Experiencia o proyectos relevantes (uno por línea o separado por ;)",
        multiline=True,
        min_lines=2,
        max_lines=4,
        value="Automatización de tareas y reportes en Python",
    )
    education_field = ft.TextField(
        label="Formación académica (uno por línea o separado por ;)",
        multiline=True,
        min_lines=2,
        max_lines=3,
        value="Bachillerato en Ciencias",
    )

    # --- Campos de Análisis ATS ---
    pdf_path_field = ft.TextField(
        label="Ruta de archivo PDF (opcional)",
        hint_text="Ej. C:/ruta/cv.pdf",
        expand=True,
    )
    cv_raw_text_field = ft.TextField(
        label="Texto del CV o descripción de vacante/experiencia (opcional)",
        multiline=True,
        min_lines=3,
        max_lines=6,
    )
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
    interview_mode_dropdown = ft.Dropdown(
        label="Modo de entrevista",
        value="local",
        width=220,
        options=[
            ft.dropdown.Option("local", "Local sin conexión (recomendado MVP)"),
            ft.dropdown.Option("ai", "IA (usa google-genai si está configurado)"),
        ],
    )
    question_text = ft.Text(
        "Inicia una sesión de entrevista para recibir tu primera pregunta.",
        size=14,
        weight=ft.FontWeight.W_600,
    )
    answer_field = ft.TextField(
        label="Tu respuesta",
        multiline=True,
        min_lines=3,
        max_lines=5,
        hint_text="Describe contexto, acciones que realizaste y resultados observables...",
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
        page.update()

    def build_profile_from_form() -> CVProfile | None:
        try:
            contact = ContactInfo(
                full_name=full_name_field.value or "",
                role_title=role_title_field.value or "",
                phone=phone_field.value or "",
                email=email_field.value or "",
                location=location_field.value or "",
            )
            return CVProfile(
                contact=contact,
                summary=summary_field.value or "",
                skills=_split_lines_or_commas(skills_field.value or ""),
                experience=_split_lines_or_commas(experience_field.value or ""),
                education=_split_lines_or_commas(education_field.value or ""),
                raw_text=cv_raw_text_field.value or "",
            )
        except Exception as exc:  # noqa: BLE001
            set_warnings([f"Revisa los campos del perfil: {exc}"])
            return None

    def on_analyze_ats(_: ft.Event[ft.Button]) -> None:
        nonlocal current_analysis
        profile = build_profile_from_form()
        if profile is None:
            return

        raw_pdf = (pdf_path_field.value or "").strip()
        pdf_arg = Path(raw_pdf) if raw_pdf else None
        extracted_text, parse_warnings = normalize_cv_text(
            raw_text=cv_raw_text_field.value or "",
            pdf_path=pdf_arg,
        )

        target_role = (target_role_field.value or "").strip() or profile.contact.role_title
        analysis = analyze_cv_for_role(
            profile=profile,
            target_role=target_role,
            cv_text=extracted_text,
        )
        current_analysis = analysis

        ats_results_container.controls = [
            ft.Text(
                f"Puesto evaluado: {analysis.target_role}",
                size=13,
                weight=ft.FontWeight.BOLD,
            ),
            keyword_chips(
                "Palabras clave presentes",
                analysis.matched_keywords,
                ft.Colors.GREEN_100,
                ft.Colors.GREEN_900,
            ),
            keyword_chips(
                "Palabras clave faltantes (revisa si aplican a tu experiencia real)",
                analysis.missing_keywords,
                ft.Colors.RED_100,
                ft.Colors.RED_900,
            ),
            ft.Column(
                spacing=4,
                controls=[
                    ft.Text("Recomendaciones", size=13, weight=ft.FontWeight.BOLD),
                    *[ft.Text(f"• {rec}", size=12) for rec in analysis.recommendations],
                ],
            ),
            ft.TextField(
                label="Borrador de resumen optimizado (editable)",
                value=analysis.optimized_summary,
                multiline=True,
                min_lines=2,
                max_lines=4,
            ),
        ]
        set_warnings(parse_warnings)

    def on_start_interview(_: ft.Event[ft.Button]) -> None:
        nonlocal current_session
        profile = build_profile_from_form()
        target_role = (target_role_field.value or "").strip() or (
            profile.contact.role_title if profile else "Rol profesional"
        )
        mode = interview_mode_dropdown.value or "local"
        session_warnings: list[str] = []

        session = create_interview_session(
            target_role=target_role,
            mode=mode,
            profile=profile,
        )
        current_session = session
        answer_field.value = ""
        feedback_text.value = "Responde la pregunta actual y pulsa 'Evaluar y siguiente turno'."
        question_text.value = session.turns[-1].question
        turn_counter_text.value = f"Turno: {len(session.turns)}"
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
        )
        feedback_text.value = current_session.turns[idx].feedback

        next_turn = advance_session_turn(
            session=current_session,
            current_turn_index=idx,
            answer=answer_field.value or "",
            profile=profile,
            warnings=turn_warnings,
        )
        answer_field.value = ""
        question_text.value = next_turn.question
        turn_counter_text.value = f"Turno: {len(current_session.turns)}"
        set_warnings(turn_warnings)

    def on_export_pdf(_: ft.Event[ft.Button]) -> None:
        profile = build_profile_from_form()
        if profile is None:
            return

        pdf_target = output_dir / "cv_ats.pdf"
        result = generate_ats_pdf(
            profile=profile,
            output_path=pdf_target,
            analysis=current_analysis,
        )
        export_status_text.value = f"PDF generado en: {result.pdf_path}"
        set_warnings(result.warnings)

    def on_export_qr(_: ft.Event[ft.Button]) -> None:
        nonlocal last_qr_path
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
        export_status_text.value = f"QR vCard 3.0 generado en: {last_qr_path}"
        set_warnings([])

    profile_card = section_card(
        "1. Perfil Profesional y Puesto Objetivo",
        "Datos base reutilizados en el análisis ATS, la entrevista y la exportación.",
        [
            ft.Row(spacing=10, controls=[full_name_field, role_title_field]),
            ft.Row(spacing=10, controls=[phone_field, email_field, location_field]),
            target_role_field,
            summary_field,
            skills_field,
            experience_field,
            education_field,
        ],
    )

    ats_card = section_card(
        "2. Diagnóstico ATS (PDF o Texto)",
        "Extrae texto de PDF con pypdf o evalúa texto pegado frente al puesto objetivo.",
        [
            pdf_path_field,
            cv_raw_text_field,
            ft.Button(
                "Analizar CV para el puesto",
                icon=ft.Icons.SEARCH_ROUNDED,
                on_click=on_analyze_ats,
            ),
            ats_results_container,
        ],
    )

    interview_card = section_card(
        "3. Simulador de Entrevista",
        "Practica por turnos con retroalimentación local sin conexión o gancho IA.",
        [
            ft.Row(
                spacing=12,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    interview_mode_dropdown,
                    ft.Button(
                        "Iniciar / Reiniciar entrevista",
                        icon=ft.Icons.PLAY_ARROW_ROUNDED,
                        on_click=on_start_interview,
                    ),
                    turn_counter_text,
                ],
            ),
            question_text,
            answer_field,
            ft.Button(
                "Evaluar y siguiente turno",
                icon=ft.Icons.SEND_ROUNDED,
                on_click=on_evaluate_and_next,
            ),
            feedback_text,
        ],
    )

    export_card = section_card(
        "4. Exportación PDF ATS y QR vCard 3.0",
        "Genera archivos listos para revisión y demostración en la carpeta output/.",
        [
            ft.Row(
                spacing=12,
                wrap=True,
                controls=[
                    ft.Button(
                        "Exportar PDF ATS",
                        icon=ft.Icons.PICTURE_AS_PDF_ROUNDED,
                        on_click=on_export_pdf,
                    ),
                    ft.Button(
                        "Exportar QR vCard (.png)",
                        icon=ft.Icons.QR_CODE_2_ROUNDED,
                        on_click=on_export_qr,
                    ),
                ],
            ),
            export_status_text,
            qr_preview_container,
        ],
    )

    page.add(
        ft.Column(
            spacing=14,
            controls=[
                ft.Text("CVPase", size=26, weight=ft.FontWeight.BOLD),
                ft.Text(
                    "Herramienta práctica para mejorar legibilidad ATS, practicar "
                    "entrevistas y exportar CV en PDF + tarjeta de contacto QR.",
                    size=13,
                    color=ft.Colors.GREY_700,
                ),
                privacy_banner(),
                warnings_container,
                profile_card,
                ats_card,
                interview_card,
                export_card,
            ],
        )
    )