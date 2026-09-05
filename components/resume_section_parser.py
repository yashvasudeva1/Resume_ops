from __future__ import annotations

import re
from typing import Dict, List, Optional


KNOWN_SECTION_HEADERS = [
    "SUMMARY",
    "WORK EXPERIENCE",
    "POSITIONS OF RESPONSIBILITY",
    "TECHNICAL SKILLS",
    "KEY PROJECTS",
    "ACHIEVEMENTS",
    "EDUCATION",
    "CERTIFICATIONS",
    "EXTRACURRICULAR",
    "PUBLICATIONS",
]


class ResumeSectionSplitter:
    """Deterministic section splitter used by scoring, profile extraction and audits."""

    @staticmethod
    def split(
        text: str,
        headers: Optional[List[str]] = None,
    ) -> Dict[str, str]:
        from .resume_parser import KNOWN_HEADER_ALIASES

        all_aliases = list(KNOWN_HEADER_ALIASES.keys())
        if headers:
            all_aliases.extend(h.upper() for h in headers)

        # Sort longer aliases first to avoid partial prefix matching
        all_aliases = sorted(set(all_aliases), key=len, reverse=True)

        # Regex matching optional markdown prefixes (##), optional formatting (**), header text, optional colons/formatting
        pattern = (
            r"(?mi)^[#*_\->\s]*\b("
            + "|".join(re.escape(h) for h in all_aliases)
            + r")\b[:*_\-\s]*$"
        )
        matches = list(re.finditer(pattern, text))

        if not matches:
            return {"FULL_TEXT": text.strip()}

        sections: Dict[str, str] = {}

        preamble = text[: matches[0].start()].strip()
        if preamble:
            sections["HEADER_INFO"] = preamble

        for index, match in enumerate(matches):
            raw_header = match.group(1).upper().strip()
            # Canonicalize section name
            clean_header_key = re.sub(r"[^A-Z0-9 &/+-]", "", raw_header).strip()
            section_name = KNOWN_HEADER_ALIASES.get(clean_header_key, raw_header)

            start = match.end()
            end = (
                matches[index + 1].start()
                if index + 1 < len(matches)
                else len(text)
            )
            content = text[start:end].strip()
            if content:
                if section_name in sections:
                    sections[section_name] += "\n\n" + content
                else:
                    sections[section_name] = content

        return sections

    @staticmethod
    def extract_bullets(text: str) -> List[str]:
        bullets = []
        for raw_line in text.splitlines():
            line = raw_line.strip()
            line = re.sub(r"^[-*•▪‣◦]\s*", "", line)
            if len(line.split()) >= 4 and (
                raw_line.strip().startswith(("-", "*", "•", "▪", "‣", "◦"))
                or len(line) >= 40
            ):
                bullets.append(line)

        # Deduplicate while preserving order.
        seen = set()
        result = []
        for bullet in bullets:
            key = bullet.lower()
            if key not in seen:
                seen.add(key)
                result.append(bullet)
        return result
