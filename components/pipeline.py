from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .resume_parser import ResumeTextExtractor
from .resume_profile import ResumeProfile, ResumeProfileExtractor
from .composite_scoring import ATSReport, ResumeScoreAnalyzer
from .sectionwise_analysis import SectionWiseReport, SectionWiseAnalyzer
from .job_match import JobMatchReport, JobMatchAnalyzer
from .role_match import RoleMatchReport, RoleMatchAnalyzer
from .job_suggester import JobSuggestionReport, JobSuggester


@dataclass
class ResumeBundle:
    text: str
    profile: ResumeProfile


class CareerDojoPipeline:
    """Loads a resume once, builds its profile once, then reuses it."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
        self.profile_extractor = ResumeProfileExtractor(api_key=api_key)
        self.score_analyzer = ResumeScoreAnalyzer(api_key=api_key)
        self.section_analyzer = SectionWiseAnalyzer(api_key=api_key)
        self.job_suggester = JobSuggester(api_key=api_key)
        self.job_matcher = JobMatchAnalyzer(api_key=api_key)
        self.role_matcher = RoleMatchAnalyzer(api_key=api_key)

    def load_resume(self, input_path: str) -> ResumeBundle:
        text = ResumeTextExtractor.from_file(input_path)
        profile = self.profile_extractor.analyze(text)
        return ResumeBundle(text=text, profile=profile)

    def score(self, bundle: ResumeBundle) -> ATSReport:
        return self.score_analyzer.analyze(
            bundle.text,
            profile=bundle.profile,
        )

    def sectionwise(self, bundle: ResumeBundle) -> SectionWiseReport:
        return self.section_analyzer.analyze(bundle.text)

    def suggest_jobs(self, bundle: ResumeBundle) -> JobSuggestionReport:
        return self.job_suggester.analyze(
            bundle.text,
            profile=bundle.profile,
        )

    def score_role(
        self,
        bundle: ResumeBundle,
        role: str,
    ) -> RoleMatchReport:
        return self.role_matcher.analyze(
            bundle.text,
            role,
            profile=bundle.profile,
        )

    def score_jd(
        self,
        bundle: ResumeBundle,
        job_description: str,
    ) -> JobMatchReport:
        return self.job_matcher.analyze(
            bundle.text,
            job_description,
            profile=bundle.profile,
        )
