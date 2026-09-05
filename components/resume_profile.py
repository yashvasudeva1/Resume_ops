from __future__ import annotations

import json
import os
import re
from datetime import date, datetime
from typing import Dict, List, Optional

from dotenv import load_dotenv
from .json_utils import RobustPydanticParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

from .resume_normalizer import (
    canonicalize_technology_list,
    classify_link,
    extract_candidate_email,
)
from .resume_parser import ResumeTextExtractor
from .resume_section_parser import ResumeSectionSplitter

load_dotenv()

# DATA MODELS

class EducationItem(BaseModel):
    institution: str = ""
    degree: Optional[str] = None
    field: Optional[str] = None
    start_year: Optional[int] = None
    end_year: Optional[int] = None

class ExperienceItem(BaseModel):
    company: str = ""
    title: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None

    bullets: List[str] = Field(
        default_factory=list
    )

    technologies: List[str] = Field(
        default_factory=list
    )

    experience_type: str = Field(
        default="professional",
        description=(
            "professional, internship, freelance, "
            "research, volunteer, leadership, "
            "community, unknown"
        ),
    )

class ProjectItem(BaseModel):
    name: str = ""
    title: Optional[str] = None

    description: Optional[str] = None

    bullets: List[str] = Field(
        default_factory=list
    )

    technologies: List[str] = Field(
        default_factory=list
    )

class ExperienceSummary(BaseModel):
    total_relevant_months: int = 0

    professional_months: int = 0

    internship_months: int = 0

    research_months: int = 0

    years_of_experience: float = 0.0

    seniority: str = "unknown"

    is_student: bool = False

class ResumeLinks(BaseModel):
    linkedin: Optional[str] = None

    github: Optional[str] = None

    gitlab: Optional[str] = None

    portfolio: Optional[str] = None

    other: List[str] = Field(
        default_factory=list
    )

class ResumeProfile(BaseModel):

    name: Optional[str] = None

    email: Optional[str] = None

    headline: Optional[str] = None

    links: ResumeLinks = Field(
        default_factory=ResumeLinks
    )

    experience_summary: ExperienceSummary = Field(
        default_factory=ExperienceSummary
    )

    target_role_candidates: List[str] = Field(
        default_factory=list
    )

    domains: List[str] = Field(
        default_factory=list
    )

    programming_languages: List[str] = Field(
        default_factory=list
    )

    machine_learning: List[str] = Field(
        default_factory=list
    )

    frameworks_and_libraries: List[str] = Field(
        default_factory=list
    )

    databases: List[str] = Field(
        default_factory=list
    )

    cloud_and_devops: List[str] = Field(
        default_factory=list
    )

    developer_tools: List[str] = Field(
        default_factory=list
    )

    platforms_and_apis: List[str] = Field(
        default_factory=list
    )

    analytics_and_bi: List[str] = Field(
        default_factory=list
    )

    soft_skills: List[str] = Field(
        default_factory=list
    )

    education: List[EducationItem] = Field(
        default_factory=list
    )

    experience: List[ExperienceItem] = Field(
        default_factory=list
    )

    projects: List[ProjectItem] = Field(
        default_factory=list
    )

    certifications: List[str] = Field(
        default_factory=list
    )

    achievements: List[str] = Field(
        default_factory=list
    )

    @property
    def technical_skills(self) -> List[str]:
        return (
            self.programming_languages
            + self.machine_learning
            + self.frameworks_and_libraries
            + self.databases
            + self.cloud_and_devops
            + self.developer_tools
            + self.platforms_and_apis
            + self.analytics_and_bi
        )

    @property
    def tools_and_technologies(self) -> List[str]:
        return self.developer_tools + self.platforms_and_apis + self.cloud_and_devops

# PROFILE EXTRACTOR

class ResumeProfileExtractor:

    DEFAULT_MODEL = "deepseek/deepseek-v3.2"

    FALLBACK_MODEL = (
        "meta-llama/llama-3.1-8b-instruct:free"
    )

    SYSTEM_PROMPT = """
You are CareerDojo's resume intelligence extraction engine.

Your task is to convert the resume into a structured factual profile.

THIS IS AN EXTRACTION TASK.

Do not rewrite the resume.
Do not give resume advice.
Do not invent facts.
Do not invent metrics.
Do not embellish experience.
Do not infer unsupported technologies.

============================================================
CORE RULES
============================================================

1. The resume is the source of truth.

2. Preserve factual information from the resume.

3. If information is not present, use null or an empty list.

4. Never fabricate:
   - skills
   - technologies
   - metrics
   - employers
   - job titles
   - dates
   - achievements
   - responsibilities

5. Normalize common technology names.

Examples:

Fast API -> FastAPI
Tensor Flow -> TensorFlow
Py Torch -> PyTorch
Git Hub -> GitHub
Num Py -> NumPy
Postgre SQL -> PostgreSQL
My SQL -> MySQL
Light GBM -> LightGBM
Scikit Learn -> scikit-learn
You Tube -> YouTube

6. Preserve distinctions between:
   - programming languages
   - ML techniques
   - frameworks/libraries
   - databases
   - DevOps/cloud
   - developer tools
   - APIs/platforms
   - analytics/BI

7. A technology should only appear if there is evidence in the
   supplied resume.

8. Do not infer AWS from Docker.
9. Do not infer Kubernetes from Docker.
10. Do not infer PyTorch from Deep Learning.
11. Do not infer FastAPI from REST APIs.

============================================================
CATEGORY GUIDANCE
============================================================

programming_languages:
Python, C++, Java, JavaScript, TypeScript, SQL, etc.

machine_learning:
Machine Learning, Deep Learning, NLP, CNN, RNN, LSTM,
Transformers, Regression, Classification, Feature Engineering,
A/B Testing, Hypothesis Testing, Model Evaluation, etc.

frameworks_and_libraries:
PyTorch, TensorFlow, scikit-learn, Keras, XGBoost,
LightGBM, FastAPI, Flask, Streamlit, pandas, NumPy,
Matplotlib, Seaborn, MLflow, etc.

databases:
PostgreSQL, MySQL, MongoDB, Redis, SQLite, etc.

cloud_and_devops:
AWS, GCP, Azure, Docker, Kubernetes, Terraform,
CI/CD, Linux infrastructure, etc.

developer_tools:
Git, GitHub, GitLab, Jupyter Notebook, Postman, etc.

platforms_and_apis:
Gemini API, OpenAI API, YouTube Data API, REST APIs,
Chrome Extensions, etc.

analytics_and_bi:
Power BI, Tableau, Excel, etc.

soft_skills:
Only include skills explicitly supported by the resume.

============================================================
EXPERIENCE
============================================================

Extract actual positions from the resume.

Possible experience_type values:

professional
internship
freelance
research
volunteer
leadership
community
unknown

Do not classify a role as professional simply because it sounds impressive.

============================================================
TARGET ROLES
============================================================

Target roles should be inferred from actual resume evidence.

For example, a resume containing:
- Python
- PyTorch
- ML projects
- model deployment
- FastAPI

could reasonably support:
- Machine Learning Engineer
- ML Engineer
- AI Engineer

Do not suggest unrelated roles without evidence.

============================================================
SENIORITY
============================================================

Use conservative labels.

Examples:

student
entry-level
junior
mid-level
senior
unknown

Do not infer seniority from a fancy title alone.

============================================================
IMPORTANT
============================================================

Return ONLY the structured schema requested by the system.

Do not add explanations outside the schema.
"""

    HUMAN_TEMPLATE = """
RESUME:

{resume}

============================================================
DETECTED SECTIONS
============================================================

{sections}

============================================================
DETERMINISTIC CONTACT DATA
============================================================

{contact_data}

============================================================
DETERMINISTIC PDF LINKS
============================================================

{pdf_links}

Extract the structured resume profile.
"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
        temperature: float = 0.0,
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
            raise ValueError(
                "No LLM API key set. "
                "Add GROQ_API_KEY or OPENROUTER_API_KEY to your .env file."
            )

        self.model_name = (
            model_name
            or os.getenv(
                "PROFILE_MODEL",
                self.DEFAULT_MODEL,
            )
        )

        self.fallback_model = (
            os.getenv(
                "PROFILE_FALLBACK_MODEL",
                self.FALLBACK_MODEL,
            )
        )

        self.temperature = temperature
        self.max_tokens = max_tokens
        self.base_url = (
            base_url
            or os.getenv(
                "LLM_BASE_URL",
                "https://api.groq.com/openai/v1" if os.getenv("GROQ_API_KEY") else "https://openrouter.ai/api/v1",
            )
        )

        # MODEL
    
    def _build_chain(
        self,
        model_name: str,
    ):

        llm = ChatOpenAI(
            model=model_name,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            api_key=self.api_key,
            base_url=self.base_url,
        )

        parser = RobustPydanticParser(
            pydantic_object=ResumeProfile
        )

        prompt = (
            ChatPromptTemplate
            .from_messages(
                [
                    (
                        "system",
                        self.SYSTEM_PROMPT
                        + "\n\n{format_instructions}",
                    ),
                    (
                        "human",
                        self.HUMAN_TEMPLATE,
                    ),
                ]
            )
        ).partial(
            format_instructions=parser.get_format_instructions()
        )

        return prompt | llm | parser

        # CONTACT DATA
    
    @staticmethod
    def _build_contact_data(
        resume_text: str,
    ) -> Dict[str, Optional[str]]:

        return {
            "email": extract_candidate_email(
                resume_text
            )
        }

        # PDF LINK DATA
    
    @staticmethod
    def _extract_link_data(
        links: List[dict],
    ) -> Dict[str, object]:

        result = {
            "linkedin": None,
            "github": None,
            "gitlab": None,
            "portfolio": None,
            "other": [],
        }

        for item in links:

            uri = item.get(
                "uri"
            )

            if not uri:
                continue

            uri = uri.strip()

            if not uri:
                continue

            category = classify_link(
                uri
            )

            if category == "linkedin":

                result["linkedin"] = uri

            elif category == "github":

                result["github"] = uri

            elif category == "gitlab":

                result["gitlab"] = uri

            elif category == "portfolio":

                result["portfolio"] = uri

            elif category == "other":

                if uri not in result["other"]:
                    result["other"].append(
                        uri
                    )

        return result

        # PROFILE NORMALIZATION
    
    @staticmethod
    def _normalize_profile(
        profile: ResumeProfile,
    ) -> ResumeProfile:

        profile.programming_languages = (
            canonicalize_technology_list(
                profile.programming_languages
            )
        )

        profile.machine_learning = (
            canonicalize_technology_list(
                profile.machine_learning
            )
        )

        profile.frameworks_and_libraries = (
            canonicalize_technology_list(
                profile.frameworks_and_libraries
            )
        )

        profile.databases = (
            canonicalize_technology_list(
                profile.databases
            )
        )

        profile.cloud_and_devops = (
            canonicalize_technology_list(
                profile.cloud_and_devops
            )
        )

        profile.developer_tools = (
            canonicalize_technology_list(
                profile.developer_tools
            )
        )

        profile.platforms_and_apis = (
            canonicalize_technology_list(
                profile.platforms_and_apis
            )
        )

        profile.analytics_and_bi = (
            canonicalize_technology_list(
                profile.analytics_and_bi
            )
        )

        for project in profile.projects:

            project.technologies = (
                canonicalize_technology_list(
                    project.technologies
                )
            )

        for experience in profile.experience:

            experience.technologies = (
                canonicalize_technology_list(
                    experience.technologies
                )
            )

        return profile

        # DATE PARSING
    
    @staticmethod
    def _parse_month_year(
        value: str,
    ) -> Optional[tuple[int, int]]:

        if not value:
            return None

        value = value.strip()

        # Example:
        # Jun 2026
        match = re.search(
            r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
            r"\s+"
            r"(20\d{2})",
            value,
            re.IGNORECASE,
        )

        if match:

            month = datetime.strptime(
                match.group(1),
                "%b",
            ).month

            year = int(
                match.group(2)
            )

            return year, month

        # Example:
        # 2026
        year_match = re.search(
            r"(20\d{2})",
            value,
        )

        if year_match:

            return (
                int(year_match.group(1)),
                1,
            )

        return None

    @classmethod
    def _months_between(
        cls,
        start_date: Optional[str],
        end_date: Optional[str],
    ) -> int:

        if not start_date:
            return 0

        start = cls._parse_month_year(
            start_date
        )

        if not start:
            return 0

        start_year, start_month = start

        # Ongoing role.
        if not end_date or (
            end_date.casefold()
            in {
                "present",
                "current",
                "now",
            }
        ):

            today = date.today()

            end_year = today.year
            end_month = today.month

        else:

            end = cls._parse_month_year(
                end_date
            )

            if not end:
                return 0

            end_year, end_month = end

        months = (
            (end_year - start_year) * 12
            + (end_month - start_month)
            + 1
        )

        return max(
            months,
            0,
        )

        # EXPERIENCE SUMMARY
    
    @classmethod
    def _build_experience_summary(
        cls,
        profile: ResumeProfile,
    ) -> ExperienceSummary:

        professional_months = 0

        internship_months = 0

        research_months = 0

        for experience in profile.experience:

            months = cls._months_between(
                experience.start_date,
                experience.end_date,
            )

            experience_type = (
                experience.experience_type
                .strip()
                .casefold()
            )

            if experience_type == "internship":

                internship_months += months

            elif experience_type == "research":

                research_months += months

            elif experience_type == "professional":

                professional_months += months

        total_relevant_months = (
            professional_months
            + internship_months
            + research_months
        )

        years = round(
            total_relevant_months / 12,
            2,
        )

        return ExperienceSummary(
            total_relevant_months=(
                total_relevant_months
            ),
            professional_months=(
                professional_months
            ),
            internship_months=(
                internship_months
            ),
            research_months=(
                research_months
            ),
            years_of_experience=years,
            seniority=(
                profile
                .experience_summary
                .seniority
            ),
            is_student=(
                profile
                .experience_summary
                .is_student
            ),
        )

        # MAIN ANALYZE METHOD
    
    def analyze(
        self,
        resume_text: str,
        pdf_path: Optional[str] = None,
        use_fallback: bool = False,
    ) -> ResumeProfile:

        if not resume_text.strip():

            raise ValueError(
                "Resume text cannot be empty."
            )

        sections = (
            ResumeSectionSplitter.split(
                resume_text
            )
        )

        sections_preview = "\n\n".join(
            f"[{name}]\n{content[:3500]}"
            for name, content
            in sections.items()
        )

        contact_data = (
            self._build_contact_data(
                resume_text
            )
        )

        pdf_links = []

        if pdf_path:

            try:

                pdf_links = (
                    ResumeTextExtractor
                    .extract_pdf_links(
                        pdf_path
                    )
                )

            except Exception:

                # Link extraction should never
                # break profile extraction.
                pdf_links = []

        contact_data_json = (
            json.dumps(
                contact_data,
                indent=2,
                ensure_ascii=False,
            )
        )

        pdf_links_json = (
            json.dumps(
                self._extract_link_data(
                    pdf_links
                ),
                indent=2,
                ensure_ascii=False,
            )
        )

        model = (
            self.fallback_model
            if use_fallback
            else self.model_name
        )

        try:

            chain = self._build_chain(
                model
            )

            profile = chain.invoke(
                {
                    "resume": resume_text,
                    "sections": sections_preview,
                    "contact_data": contact_data_json,
                    "pdf_links": pdf_links_json,
                }
            )

                        # Deterministic information overrides LLM guesses
            
            if contact_data.get(
                "email"
            ):

                profile.email = (
                    contact_data["email"]
                )

            deterministic_links = (
                self._extract_link_data(
                    pdf_links
                )
            )

            if deterministic_links[
                "linkedin"
            ]:

                profile.links.linkedin = (
                    deterministic_links[
                        "linkedin"
                    ]
                )

            if deterministic_links[
                "github"
            ]:

                profile.links.github = (
                    deterministic_links[
                        "github"
                    ]
                )

            if deterministic_links[
                "gitlab"
            ]:

                profile.links.gitlab = (
                    deterministic_links[
                        "gitlab"
                    ]
                )

            if deterministic_links[
                "portfolio"
            ]:

                profile.links.portfolio = (
                    deterministic_links[
                        "portfolio"
                    ]
                )

            profile.links.other = list(
                dict.fromkeys(
                    profile.links.other
                    + deterministic_links[
                        "other"
                    ]
                )
            )

                        # Canonicalize technology names
            
            profile = (
                self._normalize_profile(
                    profile
                )
            )

                        # Recalculate experience
            
            profile.experience_summary = (
                self._build_experience_summary(
                    profile
                )
            )

            return profile

        except Exception as primary_error:

            if not use_fallback:

                try:

                    return self.analyze(
                        resume_text,
                        pdf_path=pdf_path,
                        use_fallback=True,
                    )

                except Exception:
                    pass

            raise RuntimeError(
                "Resume profile extraction failed "
                f"with model '{model}': "
                f"{primary_error}"
            ) from primary_error

        # FILE-BASED ANALYZE
    
    def analyze_file(
        self,
        input_path: str,
    ) -> ResumeProfile:

        path = os.path.abspath(
            input_path
        )

        resume_text = (
            ResumeTextExtractor.from_file(
                path
            )
        )

        pdf_path = None

        if path.lower().endswith(
            ".pdf"
        ):
            pdf_path = path

        return self.analyze(
            resume_text=resume_text,
            pdf_path=pdf_path,
        )

# SERIALIZATION HELPER

def profile_to_dict(
    profile: ResumeProfile,
) -> dict:

    return profile.model_dump()
