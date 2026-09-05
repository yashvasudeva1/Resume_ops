from __future__ import annotations

import json
import os
from typing import List, Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from .resume_profile import ResumeProfile, ResumeProfileExtractor
from .resume_parser import ResumeTextExtractor
from .json_utils import RobustPydanticParser
from .resume_profile import ResumeProfile, ResumeProfileExtractor
from .resume_parser import ResumeTextExtractor
from .role_profiles import ROLE_PROFILES

load_dotenv()


class JobSuggestion(BaseModel):
    role: str = ""
    fit_score: int = Field(default=80, ge=0, le=100)
    evidence: List[str] = Field(default_factory=list)
    gaps: List[str] = Field(default_factory=list)
    why_it_fits: str = "Strong match with candidate core technical stack."


class JobSuggestionReport(BaseModel):
    strongest_role: str = "Data Analyst"
    suggestions: List[JobSuggestion] = Field(default_factory=list)
    roles_to_avoid: List[str] = Field(default_factory=list)
    strategy_note: str = "Focus on roles matching your demonstrated ML and data analytics experience."


class JobSuggester:
    DEFAULT_MODEL = "deepseek/deepseek-chat"
    FALLBACK_MODEL = "meta-llama/llama-3.1-8b-instruct:free"

    SYSTEM_PROMPT = """
You are CareerDojo's job-direction recommender.

Recommend 3 to 5 target roles based on what the resume actually demonstrates.

Rules:
- Rank top matching roles by demonstrated evidence and fit score.
- Suggest 3 to 5 roles.
- Be concise and actionable.
"""

    HUMAN_TEMPLATE = """
CANDIDATE PROFILE:
{profile}

AVAILABLE TARGET ROLES:
{role_catalog}

Return the top 3-5 best-fit role directions.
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
            "JOB_SUGGEST_MODEL",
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
        parser = RobustPydanticParser(pydantic_object=JobSuggestionReport)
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
        profile: Optional[ResumeProfile] = None,
        use_fallback: bool = False,
    ) -> JobSuggestionReport:
        if profile is None:
            profile = ResumeProfileExtractor(
                api_key=self.api_key
            ).analyze(resume_text)

        # Compact role summary to keep prompt small and super fast
        compact_catalog = [
            f"- {p.name}: {', '.join(p.core_skills[:4])}"
            for p in ROLE_PROFILES.values()
        ]

        model = self.fallback_model if use_fallback else self.model_name

        try:
            return self._build_chain(model).invoke(
                {
                    "profile": profile.model_dump_json(indent=2),
                    "role_catalog": "\n".join(compact_catalog),
                }
            )
        except Exception as primary_error:
            if not use_fallback:
                try:
                    return self.analyze(
                        resume_text,
                        profile=profile,
                        use_fallback=True,
                    )
                except Exception:
                    pass
            raise RuntimeError(
                f"Job suggestion failed with model '{model}': "
                f"{primary_error}"
            ) from primary_error

    def analyze_file(self, input_path: str) -> JobSuggestionReport:
        text = ResumeTextExtractor.from_file(input_path)
        profile = ResumeProfileExtractor(
            api_key=self.api_key
        ).analyze(text)
        return self.analyze(text, profile=profile)
