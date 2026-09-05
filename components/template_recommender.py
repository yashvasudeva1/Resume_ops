from __future__ import annotations

import re
from typing import List

from .resume_profile import ResumeProfile
from .template_catalog import ResumeTemplate, list_templates


def _role_key(role: str) -> str:
    return re.sub(r"\s+", " ", role.strip().lower())


class TemplateRecommendation:
    def __init__(
        self,
        template: ResumeTemplate,
        score: int,
        reasons: List[str],
    ):
        self.template = template
        self.score = score
        self.reasons = reasons

    def to_dict(self) -> dict:
        return {
            "template_id": self.template.id,
            "template_name": self.template.name,
            "score": self.score,
            "reasons": self.reasons,
        }


def recommend_templates(
    profile: ResumeProfile,
    target_role: str | None = None,
) -> List[TemplateRecommendation]:
    role = _role_key(target_role or (profile.target_role_candidates[0] if profile.target_role_candidates else ""))

    recommendations = []

    for template in list_templates():
        score = 60
        reasons = []

        if template.ats_safe:
            score += 10
            reasons.append("ATS-safe single-column structure.")

        if role:
            if any(role == r.lower() for r in template.best_for):
                score += 20
                reasons.append(f"Designed around {target_role or role}.")
            elif any(role in r.lower() or r.lower() in role for r in template.best_for):
                score += 10
                reasons.append("Reasonable fit for the target role.")

        technical = bool(
            profile.technical_skills
            or profile.tools_and_technologies
        )
        research_heavy = bool(
            profile.projects
            and (
                profile.certifications
                or profile.achievements
            )
        )

        if template.id == "modern_technical" and technical:
            score += 15
            reasons.append("Strong fit for a technical profile.")
        elif template.id == "academic" and research_heavy:
            score += 15
            reasons.append("Useful when projects/achievements need more space.")
        elif template.id == "minimal":
            score += 5
            reasons.append("Good general-purpose fallback.")
        elif template.id == "classic":
            score += 5
            reasons.append("Good for conservative recruiting environments.")

        recommendations.append(
            TemplateRecommendation(
                template=template,
                score=min(score, 100),
                reasons=reasons,
            )
        )

    recommendations.sort(
        key=lambda item: item.score,
        reverse=True,
    )
    return recommendations
