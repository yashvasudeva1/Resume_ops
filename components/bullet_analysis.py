from __future__ import annotations

import os
from typing import List, Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from .json_utils import RobustPydanticParser
from .resume_parser import ResumeTextExtractor
from .resume_section_parser import ResumeSectionSplitter

load_dotenv()


class BulletFeedback(BaseModel):
    bullet: str = ""
    score: int = Field(default=75, ge=0, le=100)
    diagnosis: str = "Solid bullet point."
    missing_evidence: List[str] = Field(default_factory=list)
    rewrite: Optional[str] = ""
    rewrite_cautions: List[str] = Field(default_factory=list)


class BulletAnalysisReport(BaseModel):
    bullets_reviewed: int = 0
    bullets: List[BulletFeedback] = Field(default_factory=list)
    top_patterns: List[str] = Field(default_factory=list)


class BulletAnalyzer:
    DEFAULT_MODEL = "deepseek/deepseek-chat"
    FALLBACK_MODEL = "meta-llama/llama-3.1-8b-instruct:free"

    SYSTEM_PROMPT = """
You are CareerDojo's bullet-level resume critic.

For each bullet:
- identify whether it describes an activity or an outcome
- flag vague language
- flag missing scale, scope, ownership or impact
- preserve truthful claims
- propose a rewrite only from evidence actually present
- use placeholders such as [X%], [N users], [N hours] when a metric is needed but not present
- NEVER invent numbers

Be brutally honest but useful.
"""

    HUMAN_TEMPLATE = """
RESUME BULLETS:

{bullets}

Review every bullet.
"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
        temperature: float = 0.1,
        max_tokens: int = 3000,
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
            "BULLET_MODEL",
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
        parser = RobustPydanticParser(pydantic_object=BulletAnalysisReport)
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
    ) -> BulletAnalysisReport:
        sections = ResumeSectionSplitter.split(resume_text)
        bullets = []
        action_sections = [
            "WORK EXPERIENCE",
            "KEY PROJECTS",
            "POSITIONS OF RESPONSIBILITY",
            "ACHIEVEMENTS",
            "PUBLICATIONS",
        ]
        for name, content in sections.items():
            if name in action_sections or name == "FULL_TEXT":
                bullets.extend(ResumeSectionSplitter.extract_bullets(content))

        # Fallback to other sections if none found in primary action sections
        if not bullets:
            for name, content in sections.items():
                if name not in ("HEADER_INFO", "EDUCATION", "TECHNICAL SKILLS"):
                    bullets.extend(ResumeSectionSplitter.extract_bullets(content))

        bullets = bullets[:15]

        if not bullets:
            raise ValueError(
                "No likely resume bullets were detected."
            )

        model = self.fallback_model if use_fallback else self.model_name

        try:
            return self._build_chain(model).invoke(
                {
                    "bullets": "\n".join(
                        f"{idx}. {bullet}"
                        for idx, bullet in enumerate(bullets, start=1)
                    )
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
                f"Bullet analysis failed with model '{model}': "
                f"{primary_error}"
            ) from primary_error

    def analyze_file(self, input_path: str) -> BulletAnalysisReport:
        return self.analyze(
            ResumeTextExtractor.from_file(input_path)
        )
