from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List


PROJECT_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_DIR = PROJECT_ROOT / "templates" / "latex"


@dataclass(frozen=True)
class ResumeTemplate:
    id: str
    name: str
    filename: str
    audience: str
    strengths: List[str]
    ats_safe: bool
    density: str
    best_for: List[str]


TEMPLATES: Dict[str, ResumeTemplate] = {
    "modern_technical": ResumeTemplate(
        id="modern_technical",
        name="Modern Technical",
        filename="modern_technical.tex",
        audience="Software, data and engineering candidates",
        strengths=["dense experience", "technical skills", "projects", "clean hierarchy"],
        ats_safe=True,
        density="high",
        best_for=["software engineer", "backend engineer", "machine learning engineer", "devops engineer"],
    ),
    "minimal": ResumeTemplate(
        id="minimal",
        name="Minimal",
        filename="minimal.tex",
        audience="General professional use",
        strengths=["simple typography", "easy scanning", "clean layout"],
        ats_safe=True,
        density="medium",
        best_for=["software engineer", "frontend engineer", "business analyst", "product manager"],
    ),
    "classic": ResumeTemplate(
        id="classic",
        name="Classic",
        filename="classic.tex",
        audience="Conservative or enterprise applications",
        strengths=["traditional hierarchy", "conservative styling", "clear sections"],
        ats_safe=True,
        density="medium",
        best_for=["business analyst", "product manager", "software engineer", "cybersecurity analyst"],
    ),
    "academic": ResumeTemplate(
        id="academic",
        name="Academic / Research",
        filename="academic.tex",
        audience="Research-heavy candidates",
        strengths=["publications", "projects", "research", "education"],
        ats_safe=True,
        density="high",
        best_for=["data scientist", "machine learning engineer", "software engineer"],
    ),
}


def list_templates() -> List[ResumeTemplate]:
    return list(TEMPLATES.values())


def get_template(template_id: str) -> ResumeTemplate:
    if template_id not in TEMPLATES:
        raise KeyError(
            f"Unknown template '{template_id}'. "
            f"Available: {', '.join(TEMPLATES)}"
        )
    return TEMPLATES[template_id]


def template_path(template_id: str) -> Path:
    template = get_template(template_id)
    path = TEMPLATE_DIR / template.filename
    if not path.exists():
        raise FileNotFoundError(f"Template file not found: {path}")
    return path
