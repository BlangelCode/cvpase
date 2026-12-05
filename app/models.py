from enum import Enum
from typing import Literal
from pydantic import BaseModel, Field, field_validator


Language = Literal["en", "es"]


class CVTemplate(str, Enum):
    ATS_CLASSIC = "ats_classic"
    ATS_COMPACT = "ats_compact"
    MODERN_SIDEBAR = "modern_sidebar"
    MODERN_MINIMAL = "modern_minimal"


CV_TEMPLATE_LABELS: dict[CVTemplate, str] = {
    CVTemplate.ATS_CLASSIC: "ATS clásico — una columna",
    CVTemplate.ATS_COMPACT: "ATS compacto — una columna",
    CVTemplate.MODERN_SIDEBAR: "Moderno lateral — dos columnas",
    CVTemplate.MODERN_MINIMAL: "Moderno minimalista — dos columnas",
}


def _clean_str(value: str) -> str:
    return " ".join(value.strip().split())


def _clean_list(items: list[str], max_items: int) -> list[str]:
    cleaned: list[str] = []
    seen: set[str] = set()
    for item in items:
        norm = _clean_str(item)
        key = norm.lower()
        if norm and key not in seen:
            seen.add(key)
            cleaned.append(norm)
        if len(cleaned) >= max_items:
            break
    return cleaned


class ContactInfo(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    role_title: str = Field(..., min_length=2, max_length=100)
    phone: str = Field(..., min_length=6, max_length=25)
    email: str = Field(default="", max_length=120)
    location: str = Field(default="", max_length=100)

    @field_validator("full_name", "role_title", "phone", "email", "location")
    @classmethod
    def sanitize_fields(cls, v: str) -> str:
        return _clean_str(v)


class CVProfile(BaseModel):
    contact: ContactInfo
    summary: str = Field(default="", max_length=600)
    skills: list[str] = Field(default_factory=list)
    experience: list[str] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    raw_text: str = Field(default="", max_length=15000)

    @field_validator("summary")
    @classmethod
    def sanitize_summary(cls, v: str) -> str:
        return _clean_str(v)

    @field_validator("skills")
    @classmethod
    def sanitize_skills(cls, v: list[str]) -> list[str]:
        return _clean_list(v, max_items=15)

    @field_validator("experience", "education")
    @classmethod
    def sanitize_entries(cls, v: list[str]) -> list[str]:
        return _clean_list(v, max_items=10)


class ATSAnalysis(BaseModel):
    target_role: str = Field(..., min_length=2, max_length=120)
    matched_keywords: list[str] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    optimized_summary: str = Field(default="", max_length=600)


class InterviewTurn(BaseModel):
    question: str
    answer: str = ""
    feedback: str = ""


class InterviewSession(BaseModel):
    target_role: str = Field(..., min_length=2, max_length=120)
    mode: Literal["ai", "local"] = "local"
    turns: list[InterviewTurn] = Field(default_factory=list)


class ExportResult(BaseModel):
    pdf_path: str | None = None
    qr_path: str | None = None
    warnings: list[str] = Field(default_factory=list)