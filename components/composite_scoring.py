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
from .resume_profile import ResumeProfile, ResumeProfileExtractor

load_dotenv()


class SectionScore(BaseModel):
    section: str = ""
    score: int = Field(default=80, ge=0, le=100)
    reasoning: str = "Section evaluated based on content and structure."


class ATSReport(BaseModel):
    overall_ats_score: int = Field(default=80, ge=0, le=100)
    section_scores: List[SectionScore] = Field(default_factory=list)
    missing_keywords: List[str] = Field(default_factory=list)
    parsing_risks: List[str] = Field(default_factory=list)
    top_fixes: List[str] = Field(default_factory=list)
    summary: str = "Resume evaluation completed."


class ResumeScoreAnalyzer:
    DEFAULT_MODEL = "deepseek/deepseek-chat"
    FALLBACK_MODEL = "meta-llama/llama-3.1-8b-instruct:free"

    SYSTEM_PROMPT = """
You are CareerDojo's expert resume scoring and ATS evaluation engine.

Your job is to provide an accurate, grounded, and non-hallucinatory assessment of the candidate's resume.

EVALUATION PRINCIPLES:
1. QUANTIFIED METRICS (High Value):
   - Check the text carefully for numbers, percentages, scale, datasets, user counts, accuracy/precision/recall metrics, or ROI.
   - If bullets are already heavily quantified (e.g. "10,000 consumers", "97.2% recall", "350,000+ records", "156 months"), ACKNOWLEDGE THIS AS A MAJOR STRENGTH.
   - DO NOT give generic "quantify your outcomes" advice if the candidate already includes specific numbers.

2. EDUCATION & GPA RECOGNITION:
   - Recognize standard degree names, university names, graduation year ranges (e.g. "2024 - 2028"), and standard GPA/CGPA scores (e.g. "8.8/10", "3.9/4.0", "85%").
   - A line containing degree, institution, GPA, and graduation years is COMPLETE.
   - NEVER tell a candidate to remove their GPA rating. NEVER ask for graduation details if year ranges are present.

3. CONTACT & LAYOUT INTEGRITY:
   - If email, phone number, LinkedIn, and GitHub are present near the top, mark contact info as complete.
   - Font icon extractions (glyphs/symbols before emails or phone numbers from PDF fonts) are parser artifacts; do NOT penalize the candidate or claim contact info is malformed.
   - The candidate uploaded a clean resume. NEVER claim the resume contains "raw JSON", "HTML", "formatting tags", or "schema code".

4. ACCURATE SCORING CALIBRATION:
   - High-impact resumes with strong technical skills, real-world internships, hackathon wins/leadership, and deep metrics should score in the 85-95+ range.
   - Provide only 3-5 genuinely useful, actionable fixes (e.g. adding specific missing industry tools like AWS/Snowflake, expanding project descriptions, or clarifying dates).
   - Never contradict yourself between the summary and top fixes.
"""

    HUMAN_TEMPLATE = """
### CANDIDATE RESUME TEXT:
{resume}

### SYSTEM-EXTRACTED METADATA (FOR REFERENCE ONLY - NOT CANDIDATE CONTENT):
{profile}

Evaluate the candidate's resume quality and ATS score based on the CANDIDATE RESUME TEXT above.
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
            "ATS_MODEL_NAME",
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
        parser = RobustPydanticParser(pydantic_object=ATSReport)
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
    ) -> ATSReport:
        if not resume_text.strip():
            raise ValueError("Resume text cannot be empty.")

        if profile is None:
            profile = ResumeProfileExtractor(
                api_key=self.api_key
            ).analyze(resume_text)

        model = self.fallback_model if use_fallback else self.model_name

        try:
            return self._build_chain(model).invoke(
                {
                    "resume": resume_text,
                    "profile": profile.model_dump_json(indent=2),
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
                f"Generic resume scoring failed with model '{model}': "
                f"{primary_error}"
            ) from primary_error

    def analyze_file(self, input_path: str) -> ATSReport:
        text = ResumeTextExtractor.from_file(input_path)
        profile = ResumeProfileExtractor(
            api_key=self.api_key
        ).analyze(text)
        return self.analyze(text, profile=profile)
