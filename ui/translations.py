from __future__ import annotations

from typing import Any

import flet as ft

from app.models import Language


_TRANSLATION_PAIRS: tuple[tuple[str, str], ...] = (
    ("CVPase — Optimizador ATS, Entrevista y Tarjeta QR", "CVPase — ATS Optimizer, Interview Practice & QR Card"),
    ("Nombre completo *", "Full name *"),
    ("Rol principal actual / objetivo *", "Current / target role *"),
    ("Teléfono *", "Phone *"),
    ("Correo electrónico *", "Email *"),
    ("Ciudad / Región (sin dirección exacta)", "City / Region (no exact address)"),
    ("Puesto objetivo para análisis ATS y entrevista *", "Target role for ATS analysis and interview *"),
    ("Resumen profesional", "Professional summary"),
    ("Habilidades (separadas por coma o línea)", "Skills (comma- or line-separated)"),
    ("Experiencia o proyectos relevantes (uno por línea o separado por ;)", "Relevant experience or projects (one per line or separated by ;)"),
    ("Formación académica (uno por línea o separado por ;)", "Education (one per line or separated by ;)"),
    ("Texto del currículum", "Resume text"),
    ("Pega aquí el texto de tu currículum...", "Paste your resume text here..."),
    ("Ningún PDF seleccionado", "No PDF selected"),
    ("Ejecuta 'Analizar CV para el puesto' para ver coincidencias, faltantes, recomendaciones y resumen optimizado.", "Select Analyze CV for the role to see matches, gaps, recommendations, and an optimized summary."),
    ("Inicia una sesión de entrevista para recibir tu primera pregunta.", "Start an interview session to get your first question."),
    ("Tu respuesta", "Your answer"),
    ("Describe contexto, acciones que realizaste y resultados observables...", "Describe the context, actions you took, and measurable results..."),
    ("Aquí aparecerá la retroalimentación de tu respuesta.", "Your answer feedback will appear here."),
    ("Archivos de salida en carpeta: output/", "Output files are saved in: output/"),
    ("Compatibilidad ATS", "ATS compatibility"),
    ("Palabras clave presentes", "Matched keywords"),
    ("Palabras clave faltantes", "Missing keywords"),
    ("Recomendaciones", "Recommendations"),
    ("Resumen optimizado", "Optimized summary"),
    ("Borrador editable", "Editable draft"),
    ("Rol profesional", "Professional role"),
    ("Responde la pregunta actual y pulsa 'Evaluar y siguiente turno'.", "Answer the current question, then select Evaluate and continue."),
    ("Primero inicia una sesión de entrevista.", "Start an interview session first."),
    ("PDF y QR", "PDF & QR"),
    ("Prepara tu currículum y comparte tus datos de contacto.", "Prepare your resume and share your contact details."),
    ("Añadir/editar CV", "Add / edit resume"),
    ("Vista previa del CV", "Resume preview"),
    ("Selecciona un diseño y revisa cómo quedará tu currículum.", "Choose a design and preview your resume."),
    ("Código QR vCard", "vCard QR code"),
    ("Comparte tus datos profesionales con un código QR.", "Share your professional contact details with a QR code."),
    ("Simulador de entrevista", "Interview practice"),
    ("Practica respuestas para el puesto objetivo.", "Practice answers for your target role."),
    ("Práctica de entrevista", "Interview practice"),
    ("Simulador de entrevista", "Interview simulator"),
    ("Responde la pregunta actual y evalúa tu respuesta.", "Answer the current question and review your response."),
    ("Retroalimentación del turno", "Turn feedback"),
    ("Revisa los comentarios antes de continuar.", "Review the feedback before continuing."),
    ("Análisis ATS", "ATS analysis"),
    ("Compara tu currículum con el puesto objetivo.", "Compare your resume with the target role."),
    ("Puesto objetivo", "Target role"),
    ("Resultados del análisis", "Analysis results"),
    ("Coincidencias, recomendaciones y resumen optimizado.", "Matches, recommendations, and optimized summary."),
    ("Perfil y ATS", "Profile & ATS"),
    ("Entrevista", "Interview"),
    ("Exportar PDF y QR", "Export PDF & QR"),
    ("ASISTENTE PROFESIONAL", "CAREER ASSISTANT"),
    ("HERRAMIENTAS", "TOOLS"),
    ("Tus datos se procesan localmente.", "Your data is processed locally."),
    ("Privacidad y enfoque ODS 8 (Trabajo decente)", "Privacy and SDG 8 (Decent Work)"),
    ("Usa solo información profesional básica (nombre, rol, contacto, habilidades, experiencia y formación). No ingreses documentos de identidad, cuentas bancarias ni direcciones exactas.", "Use only basic professional information (name, role, contact details, skills, experience, and education). Do not enter identity documents, bank account details, or exact addresses."),
    ("Sin elementos en esta categoría.", "No items in this category."),
    ("Avisos del proceso", "Process notices"),
    ("Aún no se ha generado un código QR en esta sesión.", "No QR code has been generated in this session yet."),
    ("QR vCard 3.0 exportado", "vCard 3.0 QR exported"),
    ("Nota: el QR guarda la vCard 3.0; la vista rápida de algunos teléfonos puede mostrar solo nombre y teléfono al escanear.", "Note: the QR contains a vCard 3.0. Some phones may show only the name and phone number in their scan preview."),
    ("Haz clic para seleccionar un PDF", "Select a PDF"),
    ("PEGAR TEXTO DEL CV", "PASTE RESUME TEXT"),
    ("CARGAR CV PDF", "UPLOAD RESUME PDF"),
    ("Añadir o editar currículum", "Add or edit resume"),
    ("Datos del perfil", "Profile details"),
    ("Los cambios guardados se comparten con ATS, entrevista y exportación.", "Saved changes are shared with ATS, interview practice, and export."),
    ("Cancelar", "Cancel"),
    ("Guardar cambios", "Save changes"),
    ("Prepara tu currículum y comparte tus datos de contacto.", "Prepare your resume and share your contact details."),
    ("Selecciona un diseño y revisa cómo quedará tu currículum.", "Choose a design and preview your resume."),
    ("Completa los datos del perfil para ver la vista previa.", "Complete your profile to see the preview."),
    ("Contacto", "Contact"),
    ("Habilidades", "Skills"),
    ("Formación", "Education"),
    ("Experiencia", "Experience"),
    ("Selecciona tu currículum en PDF", "Select your resume PDF"),
    ("No se pudo acceder al PDF seleccionado. Pega el texto del CV manualmente.", "The selected PDF could not be accessed. Paste the resume text manually."),
    ("El editor de currículum no está inicializado.", "The resume editor has not been initialized."),
    ("Analizar", "Analyze"),
    ("Local", "Local"),
    ("Iniciar / Reiniciar entrevista", "Start / restart interview"),
    ("Evaluar y siguiente turno", "Evaluate and continue"),
    ("Exportar PDF", "Export PDF"),
    ("Exportar QR vCard (.png)", "Export vCard QR (.png)"),
    ("ATS clásico — una columna", "Classic ATS — one column"),
    ("ATS compacto — una columna", "Compact ATS — one column"),
    ("Moderno lateral — dos columnas", "Modern sidebar — two columns"),
    ("Moderno minimalista — dos columnas", "Modern minimal — two columns"),
    ("PDF generado en:", "PDF generated at:"),
    ("PDF ({template}) generado en: {path}", "PDF ({template}) generated at: {path}"),
    ("QR vCard 3.0 generado en:", "vCard 3.0 QR generated at:"),
    ("Archivo:", "File:"),
    ("Turno:", "Turn:"),
    ("Puesto objetivo:", "Target role:"),
    ("PDF seleccionado:", "Selected PDF:"),
    ("El archivo seleccionado no tiene extensión .pdf.", "The selected file does not have a .pdf extension."),
    ("El PDF está protegido con contraseña y no se puede leer.", "The PDF is password-protected and cannot be read."),
    ("El PDF no contiene texto seleccionable (posible documento escaneado). Usa el campo de texto pegado o carga un PDF con texto.", "The PDF has no selectable text (it may be a scanned document). Paste the resume text or upload a text-based PDF."),
    ("No se proporcionó texto ni un PDF con contenido legible.", "No text or readable PDF content was provided."),
    ("No se pudo acceder al PDF seleccionado. Pega el texto del CV manualmente.", "The selected PDF could not be accessed. Paste the resume text manually."),
    ("IA", "AI"),
    ("Revisa los campos del perfil:", "Please review the profile fields:"),
    ("No se encontró el archivo PDF:", "PDF file not found:"),
    ("No se pudo leer el PDF de forma segura (", "The PDF could not be read safely ("),
    ("Error al extraer texto en la página", "Text extraction failed on page"),
    ("Modo IA no disponible o sin clave configurada; se usó la pregunta local sin conexión.", "AI mode is unavailable or no API key is configured; an offline question was used."),
    ("Modo IA no disponible o sin clave configurada; se aplicó retroalimentación local.", "AI mode is unavailable or no API key is configured; local feedback was used."),
)

_ENGLISH_BY_SOURCE = {source: translated for source, translated in _TRANSLATION_PAIRS}
_SPANISH_BY_TRANSLATION = {translated: source for source, translated in _TRANSLATION_PAIRS}
_PREFIX_PAIRS = (
    ("Palabras clave presentes", "Matched keywords"),
    ("Palabras clave faltantes", "Missing keywords"),
    ("Turno:", "Turn:"),
    ("Puesto objetivo:", "Target role:"),
    ("Archivo:", "File:"),
    ("PDF seleccionado:", "Selected PDF:"),
    ("No se encontró el archivo PDF:", "PDF file not found:"),
    ("No se pudo leer el PDF de forma segura (", "The PDF could not be read safely ("),
    ("Error al extraer texto en la página", "Text extraction failed on page"),
    ("Revisa los campos del perfil:", "Please review the profile fields:"),
)

_TRANSLATABLE_ATTRIBUTES: dict[type, tuple[str, ...]] = {
    ft.Text: ("value",),
    ft.Button: ("content",),
    ft.TextField: ("label", "hint_text", "helper_text"),
    ft.Switch: ("label",),
    ft.Radio: ("label",),
    ft.Checkbox: ("label",),
}


class Translator:
    """Traduce cadenas de interfaz registradas y conserva su idioma de origen."""

    def __init__(self, language: Language = "en") -> None:
        self.language = language
        self._bindings: dict[tuple[int, str], tuple[Any, str, str]] = {}

    def toggle(self) -> None:
        self.language = "es" if self.language == "en" else "en"

    def translate(self, text: str) -> str:
        if self.language == "en":
            translated = _ENGLISH_BY_SOURCE.get(text)
            if translated is not None:
                return translated
        else:
            source = _SPANISH_BY_TRANSLATION.get(text)
            if source is not None:
                return source

        for spanish_prefix, english_prefix in _PREFIX_PAIRS:
            source_prefix, target_prefix = (
                (spanish_prefix, english_prefix)
                if self.language == "en"
                else (english_prefix, spanish_prefix)
            )
            if text.startswith(source_prefix):
                return target_prefix + text[len(source_prefix) :]
        if text.startswith("• "):
            return "• " + self.translate(text[2:])
        return text

    def apply(self, root: Any) -> None:
        """Actualiza cadenas traducibles dentro de un control o árbol de controles."""
        visited: set[int] = set()

        def visit(item: Any) -> None:
            if item is None or isinstance(item, (str, bytes, int, float, bool)):
                return
            if isinstance(item, (list, tuple)):
                for child in item:
                    visit(child)
                return

            item_id = id(item)
            if item_id in visited:
                return
            visited.add(item_id)

            if getattr(item, "data", None) != "language-toggle":
                for control_type, attributes in _TRANSLATABLE_ATTRIBUTES.items():
                    if isinstance(item, control_type):
                        for attribute in attributes:
                            current = getattr(item, attribute, None)
                            if not isinstance(current, str):
                                continue
                            binding_key = (item_id, attribute)
                            binding = self._bindings.get(binding_key)
                            if binding is None or current != binding[2]:
                                source = current
                            else:
                                source = binding[1]
                            rendered = self.translate(source)
                            setattr(item, attribute, rendered)
                            self._bindings[binding_key] = (item, source, rendered)
                        break

            for attribute in ("controls", "actions", "content", "title", "subtitle"):
                visit(getattr(item, attribute, None))

        visit(root)
