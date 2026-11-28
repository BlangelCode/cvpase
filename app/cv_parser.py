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


_SECTION_PATTERNS = {
    "summary": re.compile(
        r"^(?:resumen(?: profesional)?|perfil(?: profesional)?|sobre m[ií]|profile|summary)\s*:?\s*$",
        re.I,
    ),
    "skills": re.compile(
        r"^(?:habilidades|competencias|tecnolog[ií]as|conocimientos|skills|technologies)\s*:?\s*$",
        re.I,
    ),
    "experience": re.compile(
        r"^(?:experiencia(?: (?:laboral|profesional))?|proyectos(?: relevantes)?|experience|projects)\s*:?\s*$",
        re.I,
    ),
    "education": re.compile(
        r"^(?:educaci[oó]n|formaci[oó]n(?: acad[eé]mica)?|estudios|education)\s*:?\s*$",
        re.I,
    ),
}


def parse_cv_text(raw_text: str) -> dict[str, str | list[str]]:
    """Extrae campos básicos de currículum sin inventar datos."""
    text = " ".join((raw_text or "").replace("\r\n", "\n").split())
    if not text:
        return {}

    lines = [
        " ".join(line.split())
        for line in (raw_text or "").replace("\r\n", "\n").split("\n")
        if " ".join(line.split())
    ]

    result: dict[str, str | list[str]] = {}

    header_marker = re.compile(
        r"(?i)\b("
        r"resumen(?:\s+profesional)?|perfil(?:\s+profesional)?|sobre\s+mí|"
        r"profile|summary|"
        r"habilidades|competencias|tecnologías|conocimientos|skills|technologies|"
        r"experiencia(?:\s+(?:laboral|profesional))?|proyectos(?:\s+relevantes)?|experience|projects|"
        r"educación|formación(?:\s+académica)?|estudios|education"
        r")\b\s*:?"
    )
    marker_matches = list(header_marker.finditer(raw_text))
    inline_sections: dict[str, list[str]] = {}
    for position, match in enumerate(marker_matches):
        marker = match.group(1).lower()
        if re.search(r"resumen|perfil|sobre m[ií]|summary|profile", marker, re.I):
            section = "summary"
        elif re.search(r"habilidades|competencias|tecnolog|conocimientos|skills|technologies", marker, re.I):
            section = "skills"
        elif re.search(r"experiencia|proyectos|experience|projects", marker, re.I):
            section = "experience"
        else:
            section = "education"

        end = marker_matches[position + 1].start() if position + 1 < len(marker_matches) else len(raw_text)
        value = " ".join(raw_text[match.end():end].split())
        value = re.sub(r"^\s*[:\-|]+\s*", "", value)
        if value:
            inline_sections.setdefault(section, []).append(value)

    email_match = re.search(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", raw_text, re.I)
    if email_match:
        result["email"] = email_match.group(0)

    phone_match = re.search(
        r"(?:\+\d{1,3}[\s.-]*)?(?:\(?\d{2,4}\)?[\s.-]*)?\d{3}[\s.-]*\d{3}[\s.-]*\d{2,4}",
        raw_text,
    )
    if phone_match:
        result["phone"] = " ".join(phone_match.group(0).split())

    section_positions: list[tuple[int, str]] = []
    for index, line in enumerate(lines):
        for section, pattern in _SECTION_PATTERNS.items():
            if pattern.match(line.strip()):
                section_positions.append((index, section))
                break

    section_values: dict[str, list[str]] = {}
    for position, (start, section) in enumerate(section_positions):
        end = section_positions[position + 1][0] if position + 1 < len(section_positions) else len(lines)
        values = []
        for line in lines[start + 1 : end]:
            if re.search(r"@|\+?\d[\d\s().-]{7,}", line):
                continue
            if " ".join(line.split()):
                values.append(" ".join(line.split()))
        section_values[section] = values

    summary_values = inline_sections.get("summary") or section_values.get("summary", [])
    if summary_values:
        result["summary"] = " ".join(summary_values)

    skills_values = inline_sections.get("skills") or section_values.get("skills", [])
    if skills_values:
        skills: list[str] = []
        for value in skills_values:
            for item in re.split(r"[,;|•]+", value):
                cleaned = " ".join(item.strip(" \t-•").split())
                if cleaned and cleaned not in skills:
                    skills.append(cleaned)
        result["skills"] = skills

    experience_values = inline_sections.get("experience") or section_values.get("experience", [])
    if experience_values:
        experience: list[str] = []
        for value in experience_values:
            cleaned = " ".join(value.strip(" \t-•").split())
            if cleaned and cleaned not in experience:
                experience.append(cleaned)
        result["experience"] = experience

    education_values = inline_sections.get("education") or section_values.get("education", [])
    if education_values:
        education: list[str] = []
        for value in education_values:
            cleaned = " ".join(value.strip(" \t-•").split())
            if cleaned and cleaned not in education:
                education.append(cleaned)
        result["education"] = education

    first_line = lines[0].strip(" \t-|")
    if "|" in first_line:
        name_part, inline_role = (part.strip() for part in first_line.split("|", 1))
        if name_part:
            first_line = name_part
        if inline_role:
            inline_role = re.split(r"(?i)(?:[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}|RESUMEN\b|HABILIDADES\b|EXPERIENCIA\b|EDUCACIÓN\b)", inline_role, maxsplit=1)[0]
            if inline_role.strip():
                result["role_title"] = inline_role.strip(" \t-|")[:120]
    elif " - " in first_line:
        name_part, inline_role = (part.strip() for part in first_line.split(" - ", 1))
        if name_part:
            first_line = name_part
        if inline_role:
            result["role_title"] = inline_role[:120]

    first_line = re.sub(r"\([^)]*\)", "", first_line).strip(" \t-|")
    name_words = first_line.split()
    looks_like_name = (
        2 <= len(name_words) <= 5
        and not re.search(r"\b(curriculum|cv|résumé|resume|experiencia|educación|formación|habilidades|perfil|resumen|proyectos)\b", first_line, re.I)
        and (first_line.istitle() or first_line.upper() == first_line)
    )
    if first_line and len(first_line) <= 100 and looks_like_name:
        result["full_name"] = first_line

    if len(lines) > 1:
        role_candidate = lines[1].strip(" \t-|")
        if (
            role_candidate
            and len(role_candidate) <= 120
            and not re.search(r"@|\+?\d[\d\s().-]{7,}", role_candidate)
            and not any(pattern.match(role_candidate) for pattern in _SECTION_PATTERNS.values())
        ):
            result["role_title"] = role_candidate

    location_match = re.search(
        r"(?im)^(?:ciudad|ubicaci[oó]n|location|localidad)\s*[:\-]\s*(.+)$",
        raw_text,
    )
    if location_match:
        result["location"] = " ".join(location_match.group(1).split())

    return result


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