# ResumeDojo

ResumeDojo is an AI-powered resume intelligence platform and analysis engine. It evaluates resumes with zero fluff, extracts structured factual profiles, identifies ATS and formatting vulnerabilities, critiques bullet points, and matches candidates against target roles and job descriptions.

---

## Core Architecture

```
Resume (PDF)
  │
  ├── Docling / PyMuPDF (Layout-Aware Extraction)
  │
  └── ResumeProfileExtractor (Structured Factual Normalization)
        │
        ├── ATS Composite Scoring Engine
        ├── Bullet-Level Analyzer & Rewriter
        ├── Section-by-Section Audit
        ├── Role Match Evaluator (12+ Canonical Roles)
        ├── Job Description Matcher
        ├── Career & Role Suggester
        └── LaTeX Template Recommender
```

---

## Features

1. **Composite ATS Scorer**: Calibrated ATS score with grounded, actionable top fixes.
2. **Structured Resume Profile**: Deterministic extraction of candidate skills, experience timeline, metrics, and education.
3. **Bullet-Level Critic**: Analyzes bullet points for outcome vs. activity orientation, vague language, and missing impact, generating evidence-based rewrites.
4. **Section-Wise Audit**: Audits every section independently for clarity, relevance, and ordering.
5. **Role Fit Scorer**: Evaluates candidate experience against 12+ pre-configured engineering and tech role profiles.
6. **Job Description Matcher**: Scores candidate fit directly against custom job descriptions with gap analysis.
7. **Job Suggester**: Recommends top matching job directions backed by demonstrated experience.
8. **LaTeX Template Catalog & Recommender**: Selects and recommends ATS-friendly LaTeX resume templates tailored to candidate backgrounds.

---

## Tech Stack

- **Backend**: Python 3.10+, FastAPI, Pydantic v2, LangChain, Docling, PyMuPDF, Groq LPU / OpenAI / OpenRouter
- **Frontend**: Next.js 14 (App Router), TypeScript, CSS Modules
- **Resilience**: `json-repair` and custom schema coercion parsers for guaranteed structured outputs

---

## Installation & Setup

### 1. Prerequisites

- Python 3.10 or higher
- Node.js 18 or higher

### 2. Backend Setup

```bash
# Create and activate a virtual environment
python -m venv .venv

# On Windows:
.venv\Scripts\activate

# On macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
copy .env.example .env   # Windows
# or
cp .env.example .env     # macOS/Linux
```

Update `.env` with your LLM provider credentials (e.g. `GROQ_API_KEY`).

### 3. Run Backend API

```bash
uvicorn api.main:app --reload --port 8000
```

The API will be available at `http://localhost:8000`. Interactive API documentation is available at `http://localhost:8000/docs`.

### 4. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

The web application will be accessible at `http://localhost:3000`.

---

## CLI Usage

You can also run all analysis modules directly from the command line:

```bash
# ATS Composite Score
python main.py score --resume resumes/sample.pdf

# Structured Profile Extraction
python main.py profile --resume resumes/sample.pdf

# Section-Wise Audit
python main.py sectionwise --resume resumes/sample.pdf

# Bullet Point Analysis
python main.py bullets --resume resumes/sample.pdf

# Role Match Analysis
python main.py role-score --resume resumes/sample.pdf --role "Machine Learning Engineer"

# Job Description Match
python main.py jd-score --resume resumes/sample.pdf --job job_description.txt

# Job Suggestions
python main.py suggest-jobs --resume resumes/sample.pdf

# List Supported Roles
python main.py roles

# List and Recommend Templates
python main.py templates list
python main.py templates recommend --resume resumes/sample.pdf --role "Backend Engineer"
```

---

## License

MIT License. See `LICENSE` for details.
