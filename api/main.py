"""
ResumeDojo - FastAPI Backend
Wraps all Python intelligence components as REST endpoints.
Run: uvicorn api.main:app --reload --port 8000
"""

from __future__ import annotations

import hashlib
import os
import sys
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

# Bootstrap path & env
load_dotenv(Path(__file__).parent.parent / ".env")
ROOT = Path(__file__).parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Component imports
from components.bullet_analysis import BulletAnalyzer
from components.composite_scoring import ResumeScoreAnalyzer
from components.job_match import JobMatchAnalyzer
from components.job_suggester import JobSuggester
from components.pipeline import CareerDojoPipeline, ResumeBundle
from components.resume_parser import ResumeTextExtractor
from components.resume_profile import ResumeProfileExtractor
from components.role_match import RoleMatchAnalyzer
from components.role_profiles import available_roles
from components.sectionwise_analysis import SectionWiseAnalyzer
from components.template_catalog import list_templates
from components.template_recommender import recommend_templates

# App setup
app = FastAPI(
    title="ResumeDojo API",
    description="Resume intelligence toolkit - AI-powered analysis and feedback.",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory resume cache
CACHE_MAXSIZE = int(os.getenv("RESUME_CACHE_SIZE", "5"))

# We use a plain dict rather than @lru_cache because we need arbitrary keys
# (SHA-256 strings) and manual eviction (FIFO when full).
_bundle_cache: dict[str, ResumeBundle] = {}
_text_cache:   dict[str, str]          = {}


def _file_hash(data: bytes) -> str:
    """SHA-256 hex digest of raw file bytes - used as cache key."""
    return hashlib.sha256(data).hexdigest()


def _evict_if_full(cache: dict) -> None:
    """Remove oldest entry when cache exceeds CACHE_MAXSIZE."""
    while len(cache) >= CACHE_MAXSIZE:
        oldest = next(iter(cache))
        cache.pop(oldest)


def _get_or_parse(file_bytes: bytes, filename: str) -> tuple[str, ResumeBundle]:
    """
    Return (resume_text, ResumeBundle) from cache, or parse + cache them.

    First call for a given PDF does:
        1. Write to a temp file
        2. Docling PDF → markdown text
        3. Build ResumeProfile (LLM call)
        4. Store both in cache
    Subsequent calls skip all of that.
    """
    key = _file_hash(file_bytes)

    if key in _bundle_cache:
        return _text_cache[key], _bundle_cache[key]

    # Not in cache - parse it
    suffix = Path(filename).suffix or ".pdf"
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    tmp_path = Path(tmp.name)
    try:
        tmp.write(file_bytes)
        tmp.flush()
        tmp.close()

        pipeline = CareerDojoPipeline()
        bundle   = pipeline.load_resume(str(tmp_path))
        text     = bundle.text

    finally:
        _safe_unlink(tmp_path)

    # Store in cache (evict oldest entry if needed)
    _evict_if_full(_bundle_cache)
    _evict_if_full(_text_cache)
    _bundle_cache[key] = bundle
    _text_cache[key]   = text

    return text, bundle


def _safe_unlink(path: Path) -> None:
    """Delete temp file, silently ignoring Windows file-lock errors."""
    try:
        path.unlink(missing_ok=True)
    except PermissionError:
        pass  # PyMuPDF/Docling may still hold a handle; OS will clean up


def _read_upload(upload: UploadFile) -> tuple[bytes, str]:
    """Read upload into memory and return (bytes, filename)."""
    return upload.file.read(), upload.filename or "resume.pdf"


# Health

@app.get("/")
def health():
    return {
        "status": "ok",
        "service": "ResumeDojo API",
        "cached_resumes": len(_bundle_cache),
    }


@app.delete("/api/cache")
def clear_cache():
    """Manually flush the resume cache."""
    _bundle_cache.clear()
    _text_cache.clear()
    return {"status": "cache cleared"}


# Score

@app.post("/api/score")
async def score_resume(resume: UploadFile = File(...)):
    """Generic ATS score + top fixes. Uses cached parse if available."""
    try:
        file_bytes, filename = _read_upload(resume)
        text, bundle = _get_or_parse(file_bytes, filename)
        pipeline = CareerDojoPipeline()
        report = pipeline.score(bundle)
        return report.model_dump()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# Profile

@app.post("/api/profile")
async def extract_profile(resume: UploadFile = File(...)):
    """Extract structured resume profile. Uses cached parse if available."""
    try:
        file_bytes, filename = _read_upload(resume)
        text, bundle = _get_or_parse(file_bytes, filename)
        return bundle.profile.model_dump()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# Section-wise

@app.post("/api/sectionwise")
async def sectionwise_audit(resume: UploadFile = File(...)):
    """Section-by-section resume audit. Uses cached text."""
    try:
        file_bytes, filename = _read_upload(resume)
        text, bundle = _get_or_parse(file_bytes, filename)
        analyzer = SectionWiseAnalyzer()
        report = analyzer.analyze(text)
        return report.model_dump()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# Bullets

@app.post("/api/bullets")
async def critique_bullets(resume: UploadFile = File(...)):
    """Critique resume bullets - score, diagnosis, rewrite. Uses cached text."""
    try:
        file_bytes, filename = _read_upload(resume)
        text, bundle = _get_or_parse(file_bytes, filename)
        analyzer = BulletAnalyzer()
        report = analyzer.analyze(text)
        return report.model_dump()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# Suggest Jobs

@app.post("/api/suggest-jobs")
async def suggest_jobs(resume: UploadFile = File(...)):
    """Suggest job roles based on resume. Uses cached bundle."""
    try:
        file_bytes, filename = _read_upload(resume)
        text, bundle = _get_or_parse(file_bytes, filename)
        pipeline = CareerDojoPipeline()
        report = pipeline.suggest_jobs(bundle)
        return report.model_dump()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# Role Score

@app.post("/api/role-score")
async def role_score(
    resume: UploadFile = File(...),
    role: str = Form(...),
):
    """Score resume against a specific role profile. Uses cached bundle."""
    try:
        file_bytes, filename = _read_upload(resume)
        text, bundle = _get_or_parse(file_bytes, filename)
        pipeline = CareerDojoPipeline()
        report = pipeline.score_role(bundle, role)
        return report.model_dump()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# JD Score

@app.post("/api/jd-score")
async def jd_score(
    resume: UploadFile = File(...),
    job_description: str = Form(...),
):
    """Score resume against a specific job description. Uses cached bundle."""
    try:
        file_bytes, filename = _read_upload(resume)
        text, bundle = _get_or_parse(file_bytes, filename)
        pipeline = CareerDojoPipeline()
        report = pipeline.score_jd(bundle, job_description)
        return report.model_dump()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# Templates

@app.get("/api/templates")
def get_templates():
    """List all available LaTeX resume templates."""
    try:
        from dataclasses import asdict
        templates = list_templates()
        return {"templates": [asdict(t) if hasattr(t, "__dataclass_fields__") else t.model_dump() for t in templates]}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/templates/recommend")
async def recommend_resume_templates(
    resume: UploadFile = File(...),
    role: str = Form(default=""),
):
    """Recommend templates based on resume profile. Uses cached bundle."""
    try:
        from dataclasses import asdict
        file_bytes, filename = _read_upload(resume)
        text, bundle = _get_or_parse(file_bytes, filename)
        recs = recommend_templates(bundle.profile, target_role=role or None)
        return {
            "recommendations": [
                {
                    "template": asdict(r.template) if hasattr(r.template, "__dataclass_fields__") else r.template.model_dump(),
                    "score": r.score,
                    "reasons": r.reasons,
                }
                for r in recs
            ]
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# Roles

@app.get("/api/roles")
def get_roles():
    """List all supported role profiles."""
    try:
        return {"roles": available_roles()}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
