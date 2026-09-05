from __future__ import annotations

import os
from pathlib import Path
from typing import Any, List, Optional
from dotenv import load_dotenv
from pydantic import BaseModel, Field, model_validator
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from .json_utils import RobustPydanticParser
from .resume_parser import ResumeTextExtractor
from .resume_section_parser import ResumeSectionSplitter

load_dotenv()


class SectionFeedback(BaseModel):
    section_name: str = ""
    present: bool = True
    quality_score: int = Field(default=80, ge=0, le=100)
    strengths: List[str] = Field(default_factory=list)
    weaknesses: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def normalize_fields(cls, data: Any) -> Any:
        if isinstance(data, dict):
            if "section" in data and not data.get("section_name"):
                data["section_name"] = str(data["section"])
            if "score" in data and "quality_score" not in data:
                data["quality_score"] = data["score"]
        return data


class SectionWiseReport(BaseModel):
    detected_sections: List[str] = Field(default_factory=list)
    missing_recommended_sections: List[str] = Field(default_factory=list)
    section_feedback: List[SectionFeedback] = Field(default_factory=list)
    overall_notes: str = "Section audit completed."


class SectionWiseAnalyzer:
    DEFAULT_MODEL = "deepseek/deepseek-chat"
    FALLBACK_MODEL = "meta-llama/llama-3.1-8b-instruct:free"

    SYSTEM_PROMPT = """
You are CareerDojo's senior resume reviewer.

Audit every detected resume section independently.

Look for:
- concrete evidence
- measurable impact
- strong verbs
- redundancy
- vague filler
- inappropriate seniority claims
- poor ordering
- missing context
- sections that do not help the candidate

Only criticize what the resume actually contains.
Do not invent achievements.

A recommendation such as "add a metric" is useful only when it makes sense
for the underlying experience. Do not encourage fabricated numbers.
"""

    HUMAN_TEMPLATE = """
DETECTED SECTIONS:

{sections}

FULL RESUME:

{full_text}

Produce a section-wise audit.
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
            "SECTION_MODEL_NAME",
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
        parser = RobustPydanticParser(pydantic_object=SectionWiseReport)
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
        use_fallback: bool = False,
    ) -> SectionWiseReport:
        sections = ResumeSectionSplitter.split(resume_text)

        sections_preview = "\n\n".join(
            f"[{name}]\n{content[:2500]}"
            for name, content in sections.items()
        )

        model = self.fallback_model if use_fallback else self.model_name

        try:
            return self._build_chain(model).invoke(
                {
                    "sections": sections_preview,
                    "full_text": resume_text,
                }
            )
        except Exception as primary_error:
            if not use_fallback:
                try:
                    return self.analyze(
                        resume_text,
                        use_fallback=True,
                    )
                except Exception:
                    pass
            raise RuntimeError(
                f"Section-wise analysis failed with model '{model}': "
                f"{primary_error}"
            ) from primary_error

    def analyze_file(self, input_path: str) -> SectionWiseReport:
        return self.analyze(
            ResumeTextExtractor.from_file(input_path)
        )
