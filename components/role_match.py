from __future__ import annotations

import os
import json
from typing import List, Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from .json_utils import RobustPydanticParser
from .resume_profile import ResumeProfile, ResumeProfileExtractor
from .resume_parser import ResumeTextExtractor
from .role_profiles import get_role_profile

load_dotenv()


class RoleRequirementMatch(BaseModel):
    requirement: str = ""
    category: str = "core_skill"
    status: str = Field(
        default="demonstrated",
        description="demonstrated, partially_demonstrated, missing",
    )
    evidence: str = ""
    reasoning: str = ""


class RoleMatchReport(BaseModel):
    target_role: str = ""
    role_fit_score: int = Field(default=75, ge=0, le=100)
    interview_probability: str = "Medium"
    brutal_verdict: str = "Solid alignment with key requirements."

    strongest_matches: List[str] = Field(default_factory=list)
    missing_core_skills: List[str] = Field(default_factory=list)
    weakly_supported_skills: List[str] = Field(default_factory=list)
    transferable_signals: List[str] = Field(default_factory=list)

    requirement_matches: List[RoleRequirementMatch] = Field(default_factory=list)
    top_changes: List[str] = Field(default_factory=list)



class RoleMatchAnalyzer:
    DEFAULT_MODEL = "deepseek/deepseek-chat"
    FALLBACK_MODEL = "meta-llama/llama-3.1-8b-instruct:free"

    SYSTEM_PROMPT = """
You are CareerDojo's brutally honest role-fit evaluator.

Compare a candidate's actual resume evidence to a canonical role profile.

Rules:
- Demonstrated evidence matters more than keyword presence.
- Do not assume adjacent skills.
- Missing skills may be real gaps or merely evidence gaps; distinguish them.
- Do not tell the candidate to lie or keyword-stuff.
- Do not inflate the fit score because the candidate has impressive unrelated experience.
- The 'SYSTEM METADATA' is internal system extraction. Do not penalize or mention JSON formatting.
- Base your critique purely on the candidate's actual resume text.
"""

    HUMAN_TEMPLATE = """
### TARGET ROLE PROFILE:
{role_profile}

### CANDIDATE RESUME TEXT:
{resume}

### SYSTEM METADATA (FOR REFERENCE ONLY - NOT CANDIDATE CONTENT):
{profile}
"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
        temperature: float = 0.1,
        max_tokens: int = 2500,
        base_url: Optional[str] = None,
    ):
        self.api_key = (
            api_key
            or os.getenv("LLM_API_KEY")
            or os.getenv("GROQ_API_KEY")
            or os.getenv("OPENROUTER_API_KEY")
        )
        if not self.api_key:
            raise ValueError("No LLM API key set. Add GROQ_API_KEY or OPENROUTER_API_KEY.")
        self.model_name = model_name or os.getenv(
            "ROLE_MODEL",
            self.DEFAULT_MODEL,
        )
        self.fallback_model = self.FALLBACK_MODEL
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.base_url = (
            base_url
            or os.getenv(
                "LLM_BASE_URL",
                "https://api.groq.com/openai/v1" if os.getenv("GROQ_API_KEY") else "https://openrouter.ai/api/v1",
            )
        )

    def _build_chain(self, model_name: str):
        llm = ChatOpenAI(
            model=model_name,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            api_key=self.api_key,
            base_url=self.base_url,
        )
        parser = RobustPydanticParser(pydantic_object=RoleMatchReport)
        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", self.SYSTEM_PROMPT + "\n\n{format_instructions}"),
                ("human", self.HUMAN_TEMPLATE),
            ]
        ).partial(format_instructions=parser.get_format_instructions())
        return prompt | llm | parser

    def analyze(
        self,
        resume_text: str,
        role: str,
        profile: Optional[ResumeProfile] = None,
        use_fallback: bool = False,
    ) -> RoleMatchReport:
        if profile is None:
            profile = ResumeProfileExtractor(
                api_key=self.api_key
            ).analyze(resume_text)

        role_profile = get_role_profile(role)
        model = self.fallback_model if use_fallback else self.model_name

        try:
            return self._build_chain(model).invoke(
                {
                    "role_profile": json.dumps(
                        role_profile.__dict__,
                        indent=2,
                    ),
                    "profile": profile.model_dump_json(indent=2),
                    "resume": resume_text,
                }
            )
        except Exception as primary_error:
            if not use_fallback:
                try:
                    return self.analyze(
                        resume_text,
                        role,
                        profile=profile,
                        use_fallback=True,
                    )
                except Exception:
                    pass
            raise RuntimeError(
                f"Role match failed for '{role}' with model '{model}': "
                f"{primary_error}"
            ) from primary_error

    def analyze_file(self, input_path: str, role: str) -> RoleMatchReport:
        text = ResumeTextExtractor.from_file(input_path)
        profile = ResumeProfileExtractor(
            api_key=self.api_key
        ).analyze(text)
        return self.analyze(text, role, profile=profile)
