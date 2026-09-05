from __future__ import annotations

import json
import os
from typing import List, Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from .json_utils import RobustPydanticParser
from .resume_profile import ResumeProfile, ResumeProfileExtractor
from .resume_parser import ResumeTextExtractor

load_dotenv()


class Requirement(BaseModel):
    name: str = ""
    category: str = "technical_skill"
    importance: str = "must_have"


class RequirementMatch(BaseModel):
    requirement: str = ""
    status: str = Field(
        default="demonstrated",
        description="demonstrated, partially_demonstrated, missing, irrelevant",
    )
    evidence: str = ""
    reasoning: str = ""


class JobMatchReport(BaseModel):
    target_role: str = ""
    company: Optional[str] = None
    overall_match_score: int = Field(default=75, ge=0, le=100)
    interview_probability: str = "Medium"
    brutal_verdict: str = "Candidate has relevant skills for the position."

    requirements: List[Requirement] = Field(default_factory=list)
    requirement_matches: List[RequirementMatch] = Field(default_factory=list)

    strongest_matches: List[str] = Field(default_factory=list)
    missing_requirements: List[str] = Field(default_factory=list)
    weakly_supported_requirements: List[str] = Field(default_factory=list)

    keyword_gaps: List[str] = Field(default_factory=list)
    evidence_gaps: List[str] = Field(default_factory=list)
    top_changes: List[str] = Field(default_factory=list)



class JobMatchAnalyzer:
    DEFAULT_MODEL = "deepseek/deepseek-chat"
    FALLBACK_MODEL = "meta-llama/llama-3.1-8b-instruct:free"

    SYSTEM_PROMPT = """
You are CareerDojo's job-description match engine and senior recruiter.

Compare the actual resume to the supplied job description.

Rules:
1. Extract meaningful requirements, not every word.
2. Match evidence, not just keywords.
3. Never assume adjacent technologies.
4. Distinguish missing evidence from actual missing experience.
5. Do not recommend fabricated skills or metrics.
6. Penalize keyword stuffing.
7. The score should reflect demonstrated fit.
8. The 'SYSTEM METADATA' is internal reference data. Do not criticize JSON formatting.
9. Be direct enough that a candidate can act on the result.
"""

    HUMAN_TEMPLATE = """
### JOB DESCRIPTION:
{job_description}

### CANDIDATE RESUME TEXT:
{resume}

### SYSTEM METADATA (FOR REFERENCE ONLY - NOT CANDIDATE CONTENT):
{profile}

Return a detailed, evidence-based match report.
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
            "JOB_MATCH_MODEL",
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
        parser = RobustPydanticParser(pydantic_object=JobMatchReport)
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
        job_description: str,
        profile: Optional[ResumeProfile] = None,
        use_fallback: bool = False,
    ) -> JobMatchReport:
        if profile is None:
            profile = ResumeProfileExtractor(
                api_key=self.api_key
            ).analyze(resume_text)

        model = self.fallback_model if use_fallback else self.model_name

        try:
            return self._build_chain(model).invoke(
                {
                    "job_description": job_description,
                    "resume": resume_text,
                    "profile": profile.model_dump_json(indent=2),
                }
            )
        except Exception as primary_error:
            if not use_fallback:
                try:
                    return self.analyze(
                        resume_text,
                        job_description,
                        profile=profile,
                        use_fallback=True,
                    )
                except Exception:
                    pass
            raise RuntimeError(
                f"Job-description match failed with model '{model}': "
                f"{primary_error}"
            ) from primary_error

    def analyze_files(
        self,
        resume_path: str,
        job_description_path: str,
    ) -> JobMatchReport:
        resume_text = ResumeTextExtractor.from_file(resume_path)
        job_text = __import__("pathlib").Path(
            job_description_path
        ).read_text(encoding="utf-8")
        profile = ResumeProfileExtractor(
            api_key=self.api_key
        ).analyze(resume_text)
        return self.analyze(
            resume_text,
            job_text,
            profile=profile,
        )
