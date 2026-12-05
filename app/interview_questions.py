from __future__ import annotations

from app.cv_parser import detect_role_categories
from app.models import Language

_GENERIC_QUESTIONS: dict[Language, list[str]] = {
    "en": [
        "Tell me about a recent project relevant to {role} and the contribution you made.",
        "Which skills from your profile ({skills_hint}) do you rely on most in {role}, and why?",
        "Describe a challenging situation at work and the steps you took to address it.",
        "How do you prioritize and verify a new task when the deadline is tight?",
        "What would you like to improve or learn next in your career as a {role} professional?",
    ],
    "es": [
        "Cuéntame sobre un proyecto reciente relacionado con {role} y cuál fue tu aporte.",
        "¿Qué habilidades de tu perfil ({skills_hint}) utilizas más en {role} y por qué?",
        "Describe una situación laboral difícil y los pasos que seguiste para resolverla.",
        "¿Cómo priorizas y verificas una tarea nueva cuando el plazo es ajustado?",
        "¿Qué te gustaría mejorar o aprender próximamente en tu carrera como profesional de {role}?",
    ],
}

_ROLE_QUESTION_TEMPLATES: dict[str, dict[Language, list[str]]] = {
    "python": {
        "en": [
            "Describe a Python project where you chose the libraries or architecture and explain the trade-offs.",
            "How do you test and troubleshoot a Python service when an unexpected failure occurs?",
        ],
        "es": [
            "Describe un proyecto en Python en el que elegiste las bibliotecas o la arquitectura y explica las decisiones.",
            "¿Cómo pruebas y diagnosticas un servicio en Python cuando ocurre un fallo inesperado?",
        ],
    },
    "backend": {
        "en": [
            "How would you design a reliable API endpoint that validates input and protects sensitive data?",
            "Tell me about a backend performance or database issue you investigated and how you measured the result.",
        ],
        "es": [
            "¿Cómo diseñarías un endpoint de API confiable que valide los datos y proteja la información sensible?",
            "Cuéntame sobre un problema de rendimiento o base de datos que investigaste y cómo mediste el resultado.",
        ],
    },
    "frontend": {
        "en": [
            "How do you make a web interface responsive and accessible across different devices?",
            "Describe a frontend performance or state-management problem you solved.",
        ],
        "es": [
            "¿Cómo haces que una interfaz web sea adaptable y accesible en distintos dispositivos?",
            "Describe un problema de rendimiento o manejo de estado en frontend que hayas resuelto.",
        ],
    },
    "qa_testing": {
        "en": [
            "How do you decide which test cases to prioritize when time is limited?",
            "Describe a difficult bug you reproduced, documented, and helped prevent from recurring.",
        ],
        "es": [
            "¿Cómo decides qué casos de prueba priorizar cuando tienes poco tiempo?",
            "Describe un error difícil que reprodujiste, documentaste y ayudaste a evitar que se repitiera.",
        ],
    },
    "data_ai": {
        "en": [
            "How do you validate the quality of a dataset before using it for analysis or a model?",
            "Describe how you turned a data finding into a clear recommendation for a stakeholder.",
        ],
        "es": [
            "¿Cómo validas la calidad de un conjunto de datos antes de analizarlo o entrenar un modelo?",
            "Describe cómo convertiste un hallazgo de datos en una recomendación clara para un stakeholder.",
        ],
    },
    "cybersecurity": {
        "en": [
            "Walk me through how you would triage a suspected security incident and communicate its impact.",
            "How do you prioritize vulnerabilities when resources are limited?",
        ],
        "es": [
            "Explica cómo analizarías inicialmente un posible incidente de seguridad y comunicarías su impacto.",
            "¿Cómo priorizas vulnerabilidades cuando los recursos son limitados?",
        ],
    },
    "cloud_devops": {
        "en": [
            "How do you make a deployment safer and recover quickly if it causes a production issue?",
            "Describe how you have used monitoring or automation to improve service reliability.",
        ],
        "es": [
            "¿Cómo haces que un despliegue sea más seguro y cómo recuperas el servicio si causa un problema?",
            "Describe cómo usaste monitoreo o automatización para mejorar la confiabilidad de un servicio.",
        ],
    },
    "design_ux_ui": {
        "en": [
            "How do you use user research or usability testing to shape a design decision?",
            "Describe a design iteration that improved accessibility or task completion.",
        ],
        "es": [
            "¿Cómo utilizas la investigación de usuarios o pruebas de usabilidad para tomar decisiones de diseño?",
            "Describe una iteración de diseño que mejoró la accesibilidad o la finalización de una tarea.",
        ],
    },
    "product": {
        "en": [
            "How do you prioritize a product roadmap when customer needs and business goals compete?",
            "What product metric would you use to assess a new feature, and why?",
        ],
        "es": [
            "¿Cómo priorizas una hoja de ruta cuando compiten las necesidades de clientes y los objetivos del negocio?",
            "¿Qué métrica usarías para evaluar una nueva función del producto y por qué?",
        ],
    },
    "project_management": {
        "en": [
            "How do you bring a project back on track when a key dependency is delayed?",
            "Describe how you communicate scope, risks, and progress to different stakeholders.",
        ],
        "es": [
            "¿Cómo encauzas un proyecto cuando se retrasa una dependencia importante?",
            "Describe cómo comunicas alcance, riesgos y avances a distintos stakeholders.",
        ],
    },
    "support_it": {
        "en": [
            "How do you troubleshoot an issue when the user's description is incomplete?",
            "How do you prioritize several support tickets while keeping users informed?",
        ],
        "es": [
            "¿Cómo diagnosticas un problema cuando la descripción del usuario está incompleta?",
            "¿Cómo priorizas varios tickets de soporte y mantienes informados a los usuarios?",
        ],
    },
    "sales": {
        "en": [
            "How do you uncover a prospect's needs and connect them to a suitable solution?",
            "Describe how you handle an objection and decide on the next step in a sales opportunity.",
        ],
        "es": [
            "¿Cómo identificas las necesidades de un prospecto y las conectas con una solución adecuada?",
            "Describe cómo respondes a una objeción y defines el siguiente paso de una oportunidad de venta.",
        ],
    },
    "marketing": {
        "en": [
            "How do you choose the audience, channel, and success metrics for a campaign?",
            "Describe a campaign you optimized using performance data.",
        ],
        "es": [
            "¿Cómo eliges la audiencia, el canal y las métricas de éxito de una campaña?",
            "Describe una campaña que optimizaste usando datos de rendimiento.",
        ],
    },
    "finance": {
        "en": [
            "How do you investigate a variance between a forecast and actual financial results?",
            "Describe a control or reconciliation process you improved to increase accuracy.",
        ],
        "es": [
            "¿Cómo investigas una diferencia entre una proyección y los resultados financieros reales?",
            "Describe un control o proceso de conciliación que mejoraste para aumentar la precisión.",
        ],
    },
    "human_resources": {
        "en": [
            "How do you create a fair and consistent candidate experience during recruitment?",
            "Describe how you handled a sensitive employee concern while protecting confidentiality.",
        ],
        "es": [
            "¿Cómo aseguras una experiencia justa y coherente para los candidatos durante la selección?",
            "Describe cómo atendiste una situación delicada de un empleado protegiendo la confidencialidad.",
        ],
    },
    "administration": {
        "en": [
            "How do you organize competing administrative requests and keep records accurate?",
            "Describe a scheduling, documentation, or invoicing process you made more efficient.",
        ],
        "es": [
            "¿Cómo organizas solicitudes administrativas simultáneas y mantienes registros precisos?",
            "Describe un proceso de agenda, documentación o facturación que hiciste más eficiente.",
        ],
    },
    "operations": {
        "en": [
            "How do you identify the cause of an operational bottleneck and measure an improvement?",
            "Describe how you maintained quality and continuity during a process change.",
        ],
        "es": [
            "¿Cómo identificas la causa de un cuello de botella operativo y mides una mejora?",
            "Describe cómo mantuviste la calidad y continuidad durante un cambio de proceso.",
        ],
    },
}


def select_local_question(
    target_role: str,
    answered_count: int,
    skills_hint: str,
    language: Language,
) -> str:
    """Elige una pregunta especializada y alterna con preguntas generales."""
    role_questions: list[str] = []
    for category in detect_role_categories(target_role):
        role_questions.extend(
            _ROLE_QUESTION_TEMPLATES.get(category, {}).get(language, [])
        )
    templates = role_questions + _GENERIC_QUESTIONS[language]
    template = templates[answered_count % len(templates)]
    return template.format(role=target_role, skills_hint=skills_hint)
