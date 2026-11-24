from __future__ import annotations

from pathlib import Path
import re

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.models import ATSAnalysis, CVProfile

_STOPWORDS_ES_EN: set[str] = {
    "de", "la", "el", "en", "y", "a", "los", "las", "del", "un", "una", "unos",
    "unas", "por", "para", "con", "sin", "sobre", "entre", "hasta", "desde",
    "que", "como", "se", "su", "sus", "al", "lo", "o", "u", "e", "es", "son",
    "ser", "estar", "tener", "hacer", "mas", "más", "muy", "ya", "no", "si",
    "the", "and", "or", "for", "with", "from", "that", "this", "are", "is",
    "to", "in", "of", "on", "at", "as", "an", "be", "by", "it", "your", "you",
}

_ROLE_KEYWORD_HINTS: dict[str, list[str]] = {
    "python": ["python", "fastapi", "sqlite", "sql", "git", "pruebas", "api"],
    "backend": ["api", "sql", "base de datos", "backend", "git", "seguridad", "rendimiento"],
    "frontend": ["interfaz", "ui", "ux", "accesibilidad", "componentes", "usabilidad"],
    "datos": ["sql", "datos", "analisis", "análisis", "reportes", "limpieza", "metricas"],
    "soporte": ["soporte", "diagnostico", "diagnóstico", "documentacion", "documentación", "resolucion"],
    "ventas": ["atencion", "atención", "negociacion", "negociación", "clientes", "seguimiento", "resultados"],
    "administracion": ["organizacion", "organización", "control", "registros", "facturacion", "reportes"],
}


def extract_text_from_pdf(pdf_path: Path | str) -> tuple[str, list[str]]:
    """Extrae texto seleccionable de un PDF usando pypdf y devuelve (texto, warnings)."""
    path = Path(pdf_path)
    warnings: list[str] = []

    if not path.exists() or not path.is_file():
        warnings.append(f"No se encontró el archivo PDF: {path}")
        return "", warnings

    if path.suffix.lower() != ".pdf":
        warnings.append("El archivo seleccionado no tiene extensión .pdf.")
        return "", warnings

    try:
        reader = PdfReader(str(path))
    except (PdfReadError, OSError, ValueError) as exc:
        warnings.append(f"No se pudo leer el PDF de forma segura ({exc}).")
        return "", warnings

    if getattr(reader, "is_encrypted", False):
        warnings.append("El PDF está protegido con contraseña y no se puede leer.")
        return "", warnings

    pages_text: list[str] = []
    for index, page in enumerate(reader.pages, start=1):
        try:
            page_content = page.extract_text() or ""
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"Error al extraer texto en la página {index}: {exc}")
            page_content = ""
        cleaned_page = " ".join(page_content.split())
        if cleaned_page:
            pages_text.append(cleaned_page)

    full_text = "\n".join(pages_text).strip()
    if not full_text:
        warnings.append(
            "El PDF no contiene texto seleccionable (posible documento escaneado). "
            "Usa el campo de texto pegado o carga un PDF con texto."
        )
        return "", warnings

    return full_text, warnings


def normalize_cv_text(raw_text: str | None, pdf_path: Path | str | None = None) -> tuple[str, list[str]]:
    """Obtiene texto limpio desde un PDF (si se indica) o desde texto ingresado manualmente."""
    warnings: list[str] = []
    extracted_pdf = ""

    if pdf_path is not None:
        extracted_pdf, pdf_warnings = extract_text_from_pdf(pdf_path)
        warnings.extend(pdf_warnings)
    
    manual_text = " ".join((raw_text or "").split())

    if extracted_pdf and manual_text:
        combined = f"{extracted_pdf}\n{manual_text}".strip()
        return combined, warnings
    if extracted_pdf:
        return extracted_pdf, warnings
    if manual_text:
        return manual_text, warnings

    warnings.append("No se proporcionó texto ni un PDF con contenido legible.")
    return "", warnings


def _tokenize_terms(text: str) -> list[str]:
    """Extrae palabras clave relevantes en minúsculas sin stopwords."""
    tokens = re.findall(r"[a-zA-Z0-9áéíóúüñ+#.-]{2,}", text.lower())
    result: list[str] = []
    seen: set[str] = set()
    for token in tokens:
        clean_tok = token.strip(".-")
        if len(clean_tok) < 2 or clean_tok in _STOPWORDS_ES_EN:
            continue
        if clean_tok not in seen:
            seen.add(clean_tok)
            result.append(clean_tok)
    return result


def _build_target_keywords(target_role: str) -> list[str]:
    """Construye lista priorizada de palabras clave para el puesto objetivo."""
    role_clean = " ".join(target_role.strip().split())
    keywords: list[str] = []
    seen: set[str] = set()

    for token in _tokenize_terms(role_clean):
        if token not in seen:
            seen.add(token)
            keywords.append(token)
        for hint_key, hints in _ROLE_KEYWORD_HINTS.items():
            if hint_key in token:
                for hint in hints:
                    if hint not in seen:
                        seen.add(hint)
                        keywords.append(hint)

    return keywords[:20]


def _collect_profile_corpus(profile: CVProfile, extra_text: str = "") -> str:
    """Reúne en un solo texto normalizado los campos reales de CVProfile + texto adicional."""
    parts: list[str] = [
        profile.contact.full_name,
        profile.contact.role_title,
        profile.contact.location,
        profile.summary,
        " ".join(profile.skills),
        " ".join(profile.experience),
        " ".join(profile.education),
        profile.raw_text,
        extra_text,
    ]
    return " ".join(" ".join(p.split()) for p in parts if p).lower()


def analyze_cv_for_role(
    profile: CVProfile,
    target_role: str,
    cv_text: str = "",
) -> ATSAnalysis:
    """Compara el perfil y texto del CV contra target_role sin inventar experiencia."""
    clean_role = " ".join(target_role.strip().split()) or profile.contact.role_title
    target_keywords = _build_target_keywords(clean_role)
    corpus = _collect_profile_corpus(profile, extra_text=cv_text)

    matched: list[str] = []
    missing: list[str] = []

    for kw in target_keywords:
        if kw in corpus:
            matched.append(kw)
        else:
            missing.append(kw)

    recommendations: list[str] = []
    if missing:
        top_missing = ", ".join(missing[:5])
        recommendations.append(
            f"Si cuentas con experiencia real en ({top_missing}), incorpórala de forma explícita en tus logros o habilidades."
        )
    if not profile.summary.strip() and not cv_text.strip():
        recommendations.append(
            "Añade un resumen profesional breve indicando tu rol principal, herramientas y logros verificables."
        )
    if len(profile.experience) == 0 and not cv_text.strip():
        recommendations.append(
            "Incluye proyectos propios, prácticas, voluntariados o trabajos previos con resultados concretos."
        )
    if not recommendations:
        recommendations.append(
            "Mantén una estructura clara de una sola columna y alinea tus logros más recientes con las tareas del puesto."
        )

    base_summary = profile.summary.strip() or (
        f"Perfil orientado a {clean_role} con base en {profile.contact.role_title}."
    )
    skills_preview = ", ".join(profile.skills[:6])
    if skills_preview:
        candidate_summary = f"{base_summary} Habilidades clave: {skills_preview}."
    else:
        candidate_summary = base_summary

    optimized_summary = " ".join(candidate_summary.split())[:600]

    return ATSAnalysis(
        target_role=clean_role,
        matched_keywords=matched,
        missing_keywords=missing,
        recommendations=recommendations,
        optimized_summary=optimized_summary,
    )