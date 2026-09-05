from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import pymupdf as fitz
from dotenv import load_dotenv

# Docling - high-quality PDF layout parser (replaces raw fitz text extraction)
try:
    from docling.document_converter import DocumentConverter as _DoclingConverter
    _DOCLING_AVAILABLE = True
except ImportError:
    _DOCLING_AVAILABLE = False

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent

PARSED_RESUMES_DIR = Path(
    os.getenv(
        "PARSED_RESUMES_DIR",
        str(PROJECT_ROOT / "parsed_resumes"),
    )
)

KNOWN_HEADER_ALIASES = {
    # Summary & Profile
    "SUMMARY": "SUMMARY",
    "PROFESSIONAL SUMMARY": "SUMMARY",
    "EXECUTIVE SUMMARY": "SUMMARY",
    "CAREER SUMMARY": "SUMMARY",
    "PROFILE": "SUMMARY",
    "PERSONAL PROFILE": "SUMMARY",
    "ABOUT ME": "SUMMARY",
    "OBJECTIVE": "SUMMARY",
    "CAREER OBJECTIVE": "SUMMARY",
    "STATEMENT": "SUMMARY",

    # Work Experience
    "WORK EXPERIENCE": "WORK EXPERIENCE",
    "EXPERIENCE": "WORK EXPERIENCE",
    "PROFESSIONAL EXPERIENCE": "WORK EXPERIENCE",
    "WORK HISTORY": "WORK EXPERIENCE",
    "EMPLOYMENT HISTORY": "WORK EXPERIENCE",
    "EMPLOYMENT": "WORK EXPERIENCE",
    "CAREER HISTORY": "WORK EXPERIENCE",
    "PROFESSIONAL BACKGROUND": "WORK EXPERIENCE",
    "RELEVANT EXPERIENCE": "WORK EXPERIENCE",
    "INDUSTRY EXPERIENCE": "WORK EXPERIENCE",
    "INTERNSHIP EXPERIENCE": "WORK EXPERIENCE",
    "INTERNSHIPS": "WORK EXPERIENCE",

    # Technical Skills
    "TECHNICAL SKILLS": "TECHNICAL SKILLS",
    "SKILLS": "TECHNICAL SKILLS",
    "CORE SKILLS": "TECHNICAL SKILLS",
    "SKILLS & EXPERTISE": "TECHNICAL SKILLS",
    "SKILLS & ABILITIES": "TECHNICAL SKILLS",
    "SKILLS AND TOOLS": "TECHNICAL SKILLS",
    "TECHNICAL PROFICIENCIES": "TECHNICAL SKILLS",
    "TECHNICAL COMPETENCIES": "TECHNICAL SKILLS",
    "AREAS OF EXPERTISE": "TECHNICAL SKILLS",
    "TOOLS & TECHNOLOGIES": "TECHNICAL SKILLS",
    "TECHNOLOGIES": "TECHNICAL SKILLS",
    "PROGRAMMING SKILLS": "TECHNICAL SKILLS",
    "HARD SKILLS": "TECHNICAL SKILLS",
    "KEY SKILLS": "TECHNICAL SKILLS",
    "TECHNICAL STACK": "TECHNICAL SKILLS",

    # Projects
    "KEY PROJECTS": "KEY PROJECTS",
    "PROJECTS": "KEY PROJECTS",
    "ACADEMIC PROJECTS": "KEY PROJECTS",
    "PERSONAL PROJECTS": "KEY PROJECTS",
    "TECHNICAL PROJECTS": "KEY PROJECTS",
    "SELECTED PROJECTS": "KEY PROJECTS",
    "OPEN SOURCE PROJECTS": "KEY PROJECTS",
    "NOTABLE PROJECTS": "KEY PROJECTS",
    "PROJECT WORK": "KEY PROJECTS",

    # Education
    "EDUCATION": "EDUCATION",
    "ACADEMIC BACKGROUND": "EDUCATION",
    "ACADEMIC QUALIFICATIONS": "EDUCATION",
    "EDUCATIONAL QUALIFICATIONS": "EDUCATION",
    "EDUCATIONAL BACKGROUND": "EDUCATION",
    "QUALIFICATIONS": "EDUCATION",
    "ACADEMICS": "EDUCATION",
    "UNIVERSITY EDUCATION": "EDUCATION",
    "DEGREES": "EDUCATION",

    # Certifications
    "CERTIFICATIONS": "CERTIFICATIONS",
    "CERTIFICATES": "CERTIFICATIONS",
    "LICENSES & CERTIFICATIONS": "CERTIFICATIONS",
    "CERTIFICATIONS & LICENSES": "CERTIFICATIONS",
    "PROFESSIONAL CERTIFICATIONS": "CERTIFICATIONS",
    "COURSES & CERTIFICATIONS": "CERTIFICATIONS",
    "TRAINING & CERTIFICATIONS": "CERTIFICATIONS",

    # Achievements & Awards
    "ACHIEVEMENTS": "ACHIEVEMENTS",
    "HONORS & AWARDS": "ACHIEVEMENTS",
    "AWARDS & HONORS": "ACHIEVEMENTS",
    "AWARDS & ACHIEVEMENTS": "ACHIEVEMENTS",
    "HONORS AND AWARDS": "ACHIEVEMENTS",
    "AWARDS": "ACHIEVEMENTS",
    "HONORS": "ACHIEVEMENTS",
    "ACCOMPLISHMENTS": "ACHIEVEMENTS",
    "NOTABLE ACHIEVEMENTS": "ACHIEVEMENTS",
    "RECOGNITION": "ACHIEVEMENTS",

    # Leadership & Positions of Responsibility
    "POSITIONS OF RESPONSIBILITY": "POSITIONS OF RESPONSIBILITY",
    "LEADERSHIP": "POSITIONS OF RESPONSIBILITY",
    "LEADERSHIP EXPERIENCE": "POSITIONS OF RESPONSIBILITY",
    "LEADERSHIP & INVOLVEMENT": "POSITIONS OF RESPONSIBILITY",
    "RESPONSIBILITIES": "POSITIONS OF RESPONSIBILITY",
    "LEADERSHIP & ACTIVITIES": "POSITIONS OF RESPONSIBILITY",
    "MANAGEMENT EXPERIENCE": "POSITIONS OF RESPONSIBILITY",

    # Extracurricular & Volunteering
    "EXTRACURRICULAR": "EXTRACURRICULAR",
    "EXTRACURRICULAR ACTIVITIES": "EXTRACURRICULAR",
    "EXTRA-CURRICULAR ACTIVITIES": "EXTRACURRICULAR",
    "VOLUNTEER EXPERIENCE": "EXTRACURRICULAR",
    "VOLUNTEERING": "EXTRACURRICULAR",
    "VOLUNTEER WORK": "EXTRACURRICULAR",
    "COMMUNITY INVOLVEMENT": "EXTRACURRICULAR",
    "ACTIVITIES": "EXTRACURRICULAR",
    "INTERESTS": "EXTRACURRICULAR",
    "CO-CURRICULAR ACTIVITIES": "EXTRACURRICULAR",

    # Publications & Research
    "PUBLICATIONS": "PUBLICATIONS",
    "RESEARCH & PUBLICATIONS": "PUBLICATIONS",
    "RESEARCH EXPERIENCE": "PUBLICATIONS",
    "PAPERS": "PUBLICATIONS",
}


class ResumeTextExtractor:
    """
    Shared PDF/raw-text extraction layer.

    Important design rule:
    Do NOT aggressively modify words during parsing.

    Parsing should preserve information.
    Canonicalization belongs in a later normalization layer.
    """

    @staticmethod
    def from_pdf(
        pdf_path: str,
        save: bool = True,
        output_dir: Path = PARSED_RESUMES_DIR,
    ) -> str:
        path = Path(pdf_path)

        if not path.exists():
            raise FileNotFoundError(
                f"Resume PDF not found: {path}"
            )

        if path.suffix.lower() != ".pdf":
            raise ValueError(
                f"Expected a PDF file, got: {path.suffix}"
            )

        # Primary: Docling (layout-aware, OCR-capable)
        if _DOCLING_AVAILABLE:
            try:
                converter = _DoclingConverter()
                result = converter.convert(str(path))
                # Export as markdown - preserves headings, lists, tables cleanly
                raw_text = result.document.export_to_markdown()
            except Exception:
                # Fall through to pymupdf on any Docling failure
                raw_text = None
        else:
            raw_text = None

        # Fallback: pymupdf (basic text layer extraction)
        if not raw_text:
            doc = fitz.open(str(path))
            try:
                page_text = []
                for page in doc:
                    page_text.append(page.get_text("text"))
                raw_text = "\n".join(page_text)
            finally:
                doc.close()

        cleaned = ResumeTextExtractor.clean(raw_text)

        if save:
            ResumeTextExtractor.save_parsed_text(
                cleaned,
                source_path=str(path),
                output_dir=output_dir,
            )

        return cleaned

    @staticmethod
    def extract_pdf_links(
        pdf_path: str,
    ) -> List[Dict[str, Any]]:
        """
        Extract actual hyperlink targets from a PDF.

        Returns entries such as:
        {
            "uri": "https://github.com/example",
            "page": 1,
            "rect": [...]
        }
        """

        path = Path(pdf_path)

        if not path.exists():
            raise FileNotFoundError(
                f"Resume PDF not found: {path}"
            )

        doc = fitz.open(str(path))

        links: List[Dict[str, Any]] = []
        seen = set()

        try:
            for page_number, page in enumerate(doc, start=1):

                for link in page.get_links():

                    uri = link.get("uri")

                    if not uri:
                        continue

                    uri = uri.strip()

                    if not uri:
                        continue

                    key = (
                        uri,
                        page_number,
                    )

                    if key in seen:
                        continue

                    seen.add(key)

                    rect = link.get("from")

                    links.append(
                        {
                            "uri": uri,
                            "page": page_number,
                            "rect": (
                                list(rect)
                                if rect is not None
                                else None
                            ),
                        }
                    )

        finally:
            doc.close()

        return links

    @staticmethod
    def extract_pdf_metadata(
        pdf_path: str,
    ) -> Dict[str, Any]:
        """
        Extract deterministic metadata useful for later analysis.
        """

        path = Path(pdf_path)

        if not path.exists():
            raise FileNotFoundError(
                f"Resume PDF not found: {path}"
            )

        doc = fitz.open(str(path))

        try:
            return {
                "page_count": len(doc),
                "metadata": doc.metadata,
            }

        finally:
            doc.close()

    @staticmethod
    def from_raw_text(
        raw_text: str,
        save: bool = False,
        source_name: str = "raw_input",
        output_dir: Path = PARSED_RESUMES_DIR,
    ) -> str:

        if not isinstance(raw_text, str):
            raise TypeError(
                "raw_text must be a string."
            )

        cleaned = ResumeTextExtractor.clean(
            raw_text
        )

        if save:
            ResumeTextExtractor.save_parsed_text(
                cleaned,
                source_path=source_name,
                output_dir=output_dir,
            )

        return cleaned

    @staticmethod
    def from_file(
        input_path: str,
        save_parsed: bool = True,
    ) -> str:

        path = Path(input_path)

        if not path.exists():
            raise FileNotFoundError(
                f"Input file not found: {path}"
            )

        if path.suffix.lower() == ".pdf":

            return ResumeTextExtractor.from_pdf(
                str(path),
                save=save_parsed,
            )

        if path.suffix.lower() in {
            ".txt",
            ".text",
            ".md",
        }:

            return ResumeTextExtractor.from_raw_text(
                path.read_text(
                    encoding="utf-8"
                ),
                save=save_parsed,
                source_name=str(path),
            )

        raise ValueError(
            f"Unsupported resume format: {path.suffix}. "
            f"Use .pdf or .txt."
        )

    @staticmethod
    def clean(text: str) -> str:

        replacements = {
            "\u2018": "'",
            "\u2019": "'",
            "\u201c": '"',
            "\u201d": '"',
            "\u2013": "-",
            "\u2014": "-",
            "\u2022": "-",
            "\u00b7": "-",
            "\u25aa": "-",
            "\u2023": "-",
            "\u00a0": " ",
        }

        for old, new in replacements.items():
            text = text.replace(
                old,
                new,
            )

        # Remove control characters and private-use Unicode font icon glyphs.
        text = re.sub(
            r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ue000-\uf8ff\ufffd]",
            " ",
            text,
        )

        # Sanitize common isolated single-char font glyphs before contact info
        text = re.sub(r"(?i)\b[Hh#§ï]\s*(\+?\d[\d\s\-]{8,}\d)", r"Phone: \1", text)
        text = re.sub(r"(?i)[#§ï]\s*([a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)", r"Email: \1", text)
        text = re.sub(r"(?i)[§ï]\s*(yashvasudeva|github\.com|linkedin\.com)", r"\1", text)

        # Normalize section headers only.
        normalized_lines = []

        for line in text.splitlines():
            stripped = line.strip()

            # Clean markdown symbols (#, *, _, :) and extra punctuation when checking for a header
            clean_header_candidate = re.sub(r"^[#*\-_> ]+|[:*\-_ ]+$", "", stripped).strip()
            header_key = re.sub(
                r"[^A-Z0-9 &/+-]",
                "",
                clean_header_candidate.upper(),
            ).strip()

            canonical = KNOWN_HEADER_ALIASES.get(header_key)

            # A header line is short (<= 6 words, <= 50 chars)
            if canonical and len(clean_header_candidate.split()) <= 6 and len(clean_header_candidate) <= 50:
                normalized_lines.append(canonical)
            else:
                normalized_lines.append(stripped)

        text = "\n".join(normalized_lines)

        # IMPORTANT:
        # We intentionally DO NOT perform:
        #
        # re.sub(r'([a-z])([A-Z])', ...)
        #
        # because that corrupts names like:
        # FastAPI
        # TensorFlow
        # PyTorch
        # PostgreSQL
        # YouTube
        # GitHub
        # LightGBM

        # Fix only obvious whitespace problems.
        text = re.sub(
            r"[ \t]+",
            " ",
            text,
        )

        text = re.sub(
            r" *\n *",
            "\n",
            text,
        )

        text = re.sub(
            r"\n{3,}",
            "\n\n",
            text,
        )

        return text.strip()

    @staticmethod
    def save_parsed_text(
        cleaned_text: str,
        source_path: str,
        output_dir: Path = PARSED_RESUMES_DIR,
    ) -> Path:

        output_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        stem = re.sub(
            r"[^a-zA-Z0-9_-]",
            "_",
            Path(source_path).stem,
        )

        content_hash = hashlib.sha1(
            cleaned_text.encode(
                "utf-8"
            )
        ).hexdigest()[:10]

        timestamp = datetime.now(
            timezone.utc
        ).strftime(
            "%Y%m%dT%H%M%SZ"
        )

        text_path = (
            output_dir
            / f"{stem}_{timestamp}_{content_hash}.txt"
        )

        meta_path = (
            output_dir
            / f"{stem}_{timestamp}_{content_hash}.meta.json"
        )

        text_path.write_text(
            cleaned_text,
            encoding="utf-8",
        )

        metadata = {
            "source_path": str(source_path),
            "parsed_at_utc": timestamp,
            "content_hash": content_hash,
            "char_count": len(cleaned_text),
            "text_file": text_path.name,
        }

        meta_path.write_text(
            json.dumps(
                metadata,
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        return text_path