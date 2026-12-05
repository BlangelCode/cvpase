from __future__ import annotations

from pathlib import Path
import re

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.models import ATSAnalysis, CVProfile, Language

_STOPWORDS_ES_EN: set[str] = {
    "de", "la", "el", "en", "y", "a", "los", "las", "del", "un", "una", "unos",
    "unas", "por", "para", "con", "sin", "sobre", "entre", "hasta", "desde",
    "que", "como", "se", "su", "sus", "al", "lo", "o", "u", "e", "es", "son",
    "ser", "estar", "tener", "hacer", "mas", "más", "muy", "ya", "no", "si",
    "the", "and", "or", "for", "with", "from", "that", "this", "are", "is",
    "to", "in", "of", "on", "at", "as", "an", "be", "by", "it", "your", "you",
    "a", "the", "this", "that", "these", "those", "is", "are", "was", "were",
    "will", "would", "can", "could", "should", "do", "does", "did", "have",
    "has", "had", "our", "we", "they", "their", "them", "i", "me", "my",
}

_ROLE_KEYWORD_HINTS: dict[str, list[str]] = {
    "python": [
        "Python",
        "FastAPI",
        "Django",
        "Flask",
        "SQLite",
        "SQL",
        "Git",
        "API",
        "testing",
        "unit tests",
        "pruebas",
        "automatización",
        "automation",
    ],
    "backend": [
        "backend",
        "API",
        "REST",
        "GraphQL",
        "SQL",
        "database",
        "base de datos",
        "authentication",
        "autenticación",
        "security",
        "seguridad",
        "performance",
        "rendimiento",
        "scalability",
        "escalabilidad",
        "testing",
        "integration testing",
        "logging",
        "caching",
        "microservices",
        "deployment",
    ],
    "frontend": [
        "frontend",
        "JavaScript",
        "TypeScript",
        "React",
        "Vue",
        "HTML",
        "CSS",
        "responsive design",
        "diseño adaptable",
        "accessibility",
        "accesibilidad",
        "usability",
        "usabilidad",
        "state management",
        "componentes",
    ],
    "qa_testing": [
        "QA",
        "quality assurance",
        "testing",
        "test automation",
        "automatización de pruebas",
        "unit testing",
        "integration testing",
        "regression testing",
        "pruebas de regresión",
        "bug tracking",
        "defectos",
        "Selenium",
        "Playwright",
        "Pytest",
    ],
    "data_ai": [
        "data",
        "datos",
        "SQL",
        "Python",
        "data analysis",
        "análisis de datos",
        "statistics",
        "estadística",
        "data visualization",
        "visualización",
        "machine learning",
        "aprendizaje automático",
        "artificial intelligence",
        "inteligencia artificial",
        "ETL",
        "Power BI",
        "Tableau",
    ],
    "cybersecurity": [
        "cybersecurity",
        "ciberseguridad",
        "information security",
        "seguridad informática",
        "incident response",
        "respuesta a incidentes",
        "vulnerability",
        "vulnerabilidades",
        "penetration testing",
        "OWASP",
        "SIEM",
        "risk assessment",
        "gestión de riesgos",
        "encryption",
        "cifrado",
    ],
    "cloud_devops": [
        "cloud",
        "nube",
        "DevOps",
        "AWS",
        "Azure",
        "Google Cloud",
        "Docker",
        "Kubernetes",
        "CI/CD",
        "infrastructure as code",
        "Terraform",
        "monitoring",
        "observabilidad",
        "reliability",
        "disponibilidad",
    ],
    "design_ux_ui": [
        "UX",
        "UI",
        "user research",
        "investigación de usuarios",
        "prototyping",
        "prototipado",
        "wireframes",
        "usability testing",
        "pruebas de usabilidad",
        "Figma",
        "design systems",
        "sistemas de diseño",
        "accessibility",
        "accesibilidad",
    ],
    "product": [
        "product management",
        "gestión de producto",
        "product strategy",
        "estrategia de producto",
        "roadmap",
        "prioritization",
        "priorización",
        "user stories",
        "historias de usuario",
        "product metrics",
        "métricas de producto",
        "stakeholder management",
        "gestión de interesados",
        "discovery",
    ],
    "project_management": [
        "project management",
        "gestión de proyectos",
        "project planning",
        "planificación",
        "Agile",
        "Scrum",
        "Kanban",
        "risk management",
        "gestión de riesgos",
        "stakeholders",
        "project delivery",
        "entregables",
        "budget",
        "presupuesto",
    ],
    "support_it": [
        "technical support",
        "soporte técnico",
        "IT support",
        "help desk",
        "service desk",
        "troubleshooting",
        "diagnóstico",
        "ticketing",
        "incidents",
        "incidentes",
        "customer service",
        "atención al cliente",
        "documentation",
        "documentación",
    ],
    "sales": [
        "sales",
        "ventas",
        "lead generation",
        "prospección",
        "negotiation",
        "negociación",
        "customer relationship",
        "relación con clientes",
        "CRM",
        "pipeline",
        "quota",
        "revenue",
        "ingresos",
        "account management",
    ],
    "marketing": [
        "marketing",
        "digital marketing",
        "marketing digital",
        "content strategy",
        "estrategia de contenidos",
        "SEO",
        "SEM",
        "social media",
        "redes sociales",
        "campaign management",
        "gestión de campañas",
        "analytics",
        "conversion rate",
        "conversión",
    ],
    "finance": [
        "finance",
        "finanzas",
        "accounting",
        "contabilidad",
        "financial analysis",
        "análisis financiero",
        "budgeting",
        "presupuestos",
        "forecasting",
        "proyecciones",
        "reconciliation",
        "conciliación",
        "Excel",
        "compliance",
        "cumplimiento",
    ],
    "human_resources": [
        "human resources",
        "recursos humanos",
        "HR",
        "recruitment",
        "reclutamiento",
        "talent acquisition",
        "selección de talento",
        "onboarding",
        "employee relations",
        "relaciones laborales",
        "performance management",
        "gestión del desempeño",
        "payroll",
        "nómina",
    ],
    "administration": [
        "administration",
        "administración",
        "office management",
        "gestión de oficina",
        "record keeping",
        "gestión documental",
        "scheduling",
        "agenda",
        "invoicing",
        "facturación",
        "data entry",
        "registros",
        "coordination",
        "coordinación",
    ],
    "operations": [
        "operations",
        "operaciones",
        "process improvement",
        "mejora de procesos",
        "process optimization",
        "optimización",
        "supply chain",
        "cadena de suministro",
        "logistics",
        "logística",
        "KPI",
        "quality control",
        "control de calidad",
        "efficiency",
        "eficiencia",
    ],
}

_ROLE_CATEGORY_ALIASES: dict[str, tuple[str, ...]] = {
    "backend": (
        "backend", "back-end", "back end", "server-side", "server side",
        "api developer", "desarrollador backend", "desarrollador de backend",
        "ingeniero backend", "ingeniero de backend",
    ),
    "frontend": (
        "frontend", "front-end", "front end", "client-side", "client side",
        "desarrollador frontend", "desarrollador de frontend",
        "ingeniero frontend", "web developer", "desarrollador web",
    ),
    "python": (
        "python developer", "python engineer", "python programmer",
        "desarrollador python", "programador python", "python",
    ),
    "qa_testing": (
        "qa", "quality assurance", "software tester", "test engineer",
        "testing", "quality engineer", "pruebas", "control de calidad",
        "aseguramiento de calidad",
    ),
    "data_ai": (
        "data analyst", "data scientist", "data engineer", "data",
        "analytics", "machine learning", "ai engineer", "artificial intelligence",
        "analista de datos", "científico de datos", "ingeniero de datos",
        "datos", "ciencia de datos", "inteligencia artificial",
        "aprendizaje automático",
    ),
    "cybersecurity": (
        "cybersecurity", "cyber security", "information security",
        "security analyst", "security engineer", "penetration tester",
        "ciberseguridad", "seguridad informática", "analista de seguridad",
    ),
    "cloud_devops": (
        "devops", "cloud engineer", "cloud architect", "site reliability",
        "sre", "platform engineer", "cloud", "aws engineer", "azure engineer",
        "ingeniero cloud", "arquitecto cloud", "nube", "fiabilidad del sitio",
    ),
    "design_ux_ui": (
        "ux designer", "ui designer", "ux/ui", "product designer", "ux",
        "ui", "user experience", "user interface", "diseñador ux",
        "diseñador ui", "diseñador de producto", "diseño de experiencia",
    ),
    "product": (
        "product manager", "product owner", "product management",
        "gerente de producto", "gestor de producto", "product",
    ),
    "project_management": (
        "project manager", "project management", "program manager",
        "scrum master", "gerente de proyectos", "gestor de proyectos",
        "director de proyectos", "gestión de proyectos",
    ),
    "support_it": (
        "technical support", "it support", "help desk", "service desk",
        "support specialist", "customer support", "soporte técnico",
        "soporte it", "mesa de ayuda", "servicio de soporte",
    ),
    "sales": (
        "sales representative", "sales manager", "account executive",
        "business development", "sales", "representante de ventas",
        "gerente de ventas", "ejecutivo de cuentas", "desarrollo de negocios",
        "ventas",
    ),
    "marketing": (
        "marketing manager", "digital marketer", "content marketer",
        "marketing specialist", "marketing", "mercadólogo",
        "especialista en marketing", "marketing digital",
    ),
    "finance": (
        "financial analyst", "accountant", "finance manager", "controller",
        "finance", "analista financiero", "contador", "contable",
        "gerente financiero", "finanzas", "contabilidad",
    ),
    "human_resources": (
        "human resources", "hr", "hr manager", "hr specialist", "recruiter",
        "talent acquisition", "people operations", "people ops", "recruitment",
        "recursos humanos",
        "gerente de rrhh", "reclutador", "selección de personal",
    ),
    "administration": (
        "administrative assistant", "administrative manager",
        "office administrator", "administration", "asistente administrativo",
        "administrador", "administración",
    ),
    "operations": (
        "operations manager", "operations analyst", "operations",
        "supply chain", "logistics manager", "gerente de operaciones",
        "analista de operaciones", "operaciones", "logística",
    ),
}


def detect_role_categories(target_role: str) -> list[str]:
    """Detecta todas las categorías de rol presentes en el texto del puesto."""
    normalized_role = " ".join(target_role.casefold().split())
    matched: list[str] = []
    for category, aliases in _ROLE_CATEGORY_ALIASES.items():
        if any(
            re.search(
                rf"(?<!\w){re.escape(alias.casefold())}(?!\w)",
                normalized_role,
            )
            for alias in aliases
        ):
            matched.append(category)
    return matched


def extract_text_from_pdf(
    pdf_path: Path | str,
    language: Language = "en",
) -> tuple[str, list[str]]:
    """Extrae texto seleccionable de un PDF usando pypdf y devuelve (texto, warnings)."""
    path = Path(pdf_path)
    warnings: list[str] = []

    if not path.exists() or not path.is_file():
        warnings.append(
            f"PDF file not found: {path}"
            if language == "en"
            else f"No se encontró el archivo PDF: {path}"
        )
        return "", warnings

    if path.suffix.lower() != ".pdf":
        warnings.append(
            "The selected file does not have a .pdf extension."
            if language == "en"
            else "El archivo seleccionado no tiene extensión .pdf."
        )
        return "", warnings

    try:
        reader = PdfReader(str(path))
    except (PdfReadError, OSError, ValueError) as exc:
        warnings.append(
            f"The PDF could not be read safely ({exc})."
            if language == "en"
            else f"No se pudo leer el PDF de forma segura ({exc})."
        )
        return "", warnings

    if getattr(reader, "is_encrypted", False):
        warnings.append(
            "The PDF is password-protected and cannot be read."
            if language == "en"
            else "El PDF está protegido con contraseña y no se puede leer."
        )
        return "", warnings

    pages_text: list[str] = []
    for index, page in enumerate(reader.pages, start=1):
        try:
            page_content = page.extract_text() or ""
        except Exception as exc:  # noqa: BLE001
            warnings.append(
                f"Text extraction failed on page {index}: {exc}"
                if language == "en"
                else f"Error al extraer texto en la página {index}: {exc}"
            )
            page_content = ""
        cleaned_page = " ".join(page_content.split())
        if cleaned_page:
            pages_text.append(cleaned_page)

    full_text = "\n".join(pages_text).strip()
    if not full_text:
        warnings.append(
            (
                "The PDF has no selectable text (it may be a scanned document). "
                "Paste the resume text or upload a text-based PDF."
            )
            if language == "en"
            else (
                "El PDF no contiene texto seleccionable (posible documento escaneado). "
                "Usa el campo de texto pegado o carga un PDF con texto."
            )
        )
        return "", warnings

    return full_text, warnings


def normalize_cv_text(
    raw_text: str | None,
    pdf_path: Path | str | None = None,
    language: Language = "en",
) -> tuple[str, list[str]]:
    """Obtiene texto limpio desde un PDF (si se indica) o desde texto ingresado manualmente."""
    warnings: list[str] = []
    extracted_pdf = ""

    if pdf_path is not None:
        extracted_pdf, pdf_warnings = extract_text_from_pdf(
            pdf_path,
            language=language,
        )
        warnings.extend(pdf_warnings)
    
    manual_text = " ".join((raw_text or "").split())

    if extracted_pdf and manual_text:
        combined = f"{extracted_pdf}\n{manual_text}".strip()
        return combined, warnings
    if extracted_pdf:
        return extracted_pdf, warnings
    if manual_text:
        return manual_text, warnings

    warnings.append(
        "No text or readable PDF content was provided."
        if language == "en"
        else "No se proporcionó texto ni un PDF con contenido legible."
    )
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
    for category in detect_role_categories(role_clean):
        for hint in _ROLE_KEYWORD_HINTS[category]:
            normalized_hint = hint.casefold()
            if normalized_hint not in seen:
                seen.add(normalized_hint)
                keywords.append(normalized_hint)

    return keywords[:30]


_SECTION_PATTERNS = {
    "summary": re.compile(
        r"^(?:resumen(?: profesional)?|perfil(?: profesional)?|sobre m[ií]|profile|summary|"
        r"professional summary|professional profile|about me|objective)\s*:?\s*$",
        re.I,
    ),
    "skills": re.compile(
        r"^(?:habilidades|competencias|tecnolog[ií]as|conocimientos|skills|technologies|"
        r"technical skills|core competencies|key skills|tools)\s*:?\s*$",
        re.I,
    ),
    "experience": re.compile(
        r"^(?:experiencia(?: (?:laboral|profesional))?|proyectos(?: relevantes)?|"
        r"experience|work experience|professional experience|employment history|"
        r"projects|relevant projects)\s*:?\s*$",
        re.I,
    ),
    "education": re.compile(
        r"^(?:educaci[oó]n|formaci[oó]n(?: acad[eé]mica)?|estudios|education|"
        r"academic background|education and training|certifications)\s*:?\s*$",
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
        r"profile|summary|professional\s+summary|professional\s+profile|about\s+me|objective|"
        r"habilidades|competencias|tecnologías|conocimientos|skills|technologies|"
        r"technical\s+skills|core\s+competencies|key\s+skills|tools|"
        r"experiencia(?:\s+(?:laboral|profesional))?|proyectos(?:\s+relevantes)?|"
        r"experience|work\s+experience|professional\s+experience|employment\s+history|"
        r"projects|relevant\s+projects|"
        r"educación|formación(?:\s+académica)?|estudios|education|"
        r"academic\s+background|education\s+and\s+training|certifications"
        r")\b\s*:?"
    )
    marker_matches = list(header_marker.finditer(raw_text))
    inline_sections: dict[str, list[str]] = {}
    for position, match in enumerate(marker_matches):
        marker = match.group(1).lower()
        if re.search(
            r"resumen|perfil|sobre m[ií]|summary|profile|objective|about me",
            marker,
            re.I,
        ):
            section = "summary"
        elif re.search(
            r"habilidades|competencias|tecnolog|conocimientos|skills|technologies|"
            r"technical skills|core competencies|key skills|tools",
            marker,
            re.I,
        ):
            section = "skills"
        elif re.search(
            r"experiencia|proyectos|experience|projects|employment history",
            marker,
            re.I,
        ):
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
            inline_role = re.split(
                r"(?i)(?:[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}|"
                r"RESUMEN\b|HABILIDADES\b|EXPERIENCIA\b|EDUCACIÓN\b|"
                r"SUMMARY\b|SKILLS\b|WORK EXPERIENCE\b|EXPERIENCE\b|"
                r"EDUCATION\b|PROJECTS\b)",
                inline_role,
                maxsplit=1,
            )[0]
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
        and not re.search(
            r"\b(curriculum|cv|résumé|resume|experiencia|educación|formación|"
            r"habilidades|perfil|resumen|proyectos|experience|education|skills|"
            r"profile|summary|projects|work)\b",
            first_line,
            re.I,
        )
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
    language: Language = "en",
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
            (
                f"If you have real experience with ({top_missing}), add it explicitly "
                "to your achievements or skills."
            )
            if language == "en"
            else (
                f"Si cuentas con experiencia real en ({top_missing}), incorpórala "
                "de forma explícita en tus logros o habilidades."
            )
        )
    if not profile.summary.strip() and not cv_text.strip():
        recommendations.append(
            "Add a brief professional summary with your main role, tools, and verifiable achievements."
            if language == "en"
            else "Añade un resumen profesional breve indicando tu rol principal, herramientas y logros verificables."
        )
    if len(profile.experience) == 0 and not cv_text.strip():
        recommendations.append(
            "Include personal projects, internships, volunteer work, or previous jobs with concrete results."
            if language == "en"
            else "Incluye proyectos propios, prácticas, voluntariados o trabajos previos con resultados concretos."
        )
    if not recommendations:
        recommendations.append(
            "Keep a clear single-column structure and align your recent achievements with the role's responsibilities."
            if language == "en"
            else "Mantén una estructura clara de una sola columna y alinea tus logros más recientes con las tareas del puesto."
        )

    base_summary = profile.summary.strip() or (
        (
            f"Profile focused on {clean_role}, building on experience as "
            f"{profile.contact.role_title}."
        )
        if language == "en"
        else f"Perfil orientado a {clean_role} con base en {profile.contact.role_title}."
    )
    skills_preview = ", ".join(profile.skills[:6])
    if skills_preview:
        candidate_summary = (
            f"{base_summary} Key skills: {skills_preview}."
            if language == "en"
            else f"{base_summary} Habilidades clave: {skills_preview}."
        )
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