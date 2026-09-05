from __future__ import annotations

import re
from typing import Dict, Iterable, List

# CANONICAL TECHNOLOGY ALIASES

TECHNOLOGY_ALIASES: Dict[str, str] = {

    
    # Programming languages
    

    "python": "Python",
    "py": "Python",

    "c++": "C++",
    "cpp": "C++",

    "javascript": "JavaScript",
    "js": "JavaScript",

    "typescript": "TypeScript",
    "ts": "TypeScript",

    "java": "Java",

    "go": "Go",
    "golang": "Go",

    "rust": "Rust",

    
    # ML / DL
    

    "machine learning": "Machine Learning",
    "deep learning": "Deep Learning",

    "scikit-learn": "scikit-learn",
    "scikit learn": "scikit-learn",
    "sklearn": "scikit-learn",

    "tensorflow": "TensorFlow",
    "tensor flow": "TensorFlow",

    "pytorch": "PyTorch",
    "py torch": "PyTorch",

    "keras": "Keras",

    "xgboost": "XGBoost",

    "lightgbm": "LightGBM",
    "light gbm": "LightGBM",

    "catboost": "CatBoost",

    
    # ML concepts
    

    "neural networks": "Neural Networks",
    "artificial neural networks": "Artificial Neural Networks",
    "ann": "Artificial Neural Networks",

    "convolutional neural networks": "Convolutional Neural Networks",
    "cnn": "Convolutional Neural Networks",

    "recurrent neural networks": "Recurrent Neural Networks",
    "rnn": "Recurrent Neural Networks",

    "long short-term memory": "LSTM",
    "lstm": "LSTM",

    "transformers": "Transformers",

    "natural language processing": "NLP",
    "nlp": "NLP",

    "generative ai": "Generative AI",
    "genai": "Generative AI",

    "prompt engineering": "Prompt Engineering",

    "feature engineering": "Feature Engineering",

    "regression analysis": "Regression Analysis",

    "hypothesis testing": "Hypothesis Testing",

    "a/b testing": "A/B Testing",
    "ab testing": "A/B Testing",

    
    # APIs / frameworks
    

    "fastapi": "FastAPI",
    "fast api": "FastAPI",

    "flask": "Flask",

    "django": "Django",

    "react": "React",
    "reactjs": "React",

    "next.js": "Next.js",
    "nextjs": "Next.js",

    "node.js": "Node.js",
    "nodejs": "Node.js",

    "rest api": "REST API",
    "rest apis": "REST APIs",
    "restful api": "REST API",
    "restful apis": "REST APIs",

    "graphql": "GraphQL",

    "streamlit": "Streamlit",

    
    # Data
    

    "numpy": "NumPy",
    "num py": "NumPy",

    "pandas": "pandas",

    "postgresql": "PostgreSQL",
    "postgre sql": "PostgreSQL",
    "postgres": "PostgreSQL",

    "mysql": "MySQL",
    "my sql": "MySQL",

    "mongodb": "MongoDB",
    "mongo db": "MongoDB",

    "redis": "Redis",

    "sqlite": "SQLite",

    "apache spark": "Apache Spark",
    "spark": "Apache Spark",

    
    # DevOps / Cloud
    

    "docker": "Docker",

    "kubernetes": "Kubernetes",
    "k8s": "Kubernetes",

    "terraform": "Terraform",

    "aws": "AWS",
    "amazon web services": "AWS",

    "gcp": "GCP",
    "google cloud platform": "GCP",

    "azure": "Azure",
    "microsoft azure": "Azure",

    "ci/cd": "CI/CD",
    "cicd": "CI/CD",

    
    # Developer tools
    

    "git": "Git",

    "github": "GitHub",
    "git hub": "GitHub",

    "gitlab": "GitLab",
    "git lab": "GitLab",

    "jupyter": "Jupyter",
    "jupyter notebook": "Jupyter Notebook",

    "postman": "Postman",

    
    # MLOps
    

    "mlflow": "MLflow",

    "weights & biases": "Weights & Biases",
    "wandb": "Weights & Biases",

    
    # APIs / platforms
    

    "gemini api": "Gemini API",

    "openai api": "OpenAI API",

    "youtube data api": "YouTube Data API",
    "youtube api": "YouTube Data API",
    "you tube data api": "YouTube Data API",

    "chrome extension": "Chrome Extensions",
    "chrome extensions": "Chrome Extensions",

    
    # Visualization / BI
    

    "matplotlib": "Matplotlib",

    "seaborn": "Seaborn",

    "power bi": "Power BI",
    "powerbi": "Power BI",

    "tableau": "Tableau",

    
    # NLP
    

    "tf-idf": "TF-IDF",
    "tf idf": "TF-IDF",
    "tfidf": "TF-IDF",
}

# BASIC NORMALIZATION

def normalize_whitespace(
    value: str,
) -> str:
    """
    Collapse repeated whitespace.
    """

    return re.sub(
        r"\s+",
        " ",
        value.strip(),
    )

# TECHNOLOGY CANONICALIZATION

def canonicalize_technology(
    value: str,
) -> str:
    """
    Convert common variants to canonical names.

    Examples:

        Fast API -> FastAPI
        Py Torch -> PyTorch
        Tensor Flow -> TensorFlow
        Git Hub -> GitHub
        Num Py -> NumPy
    """

    value = normalize_whitespace(
        value
    )

    if not value:
        return value

    lookup_key = value.casefold()

    if lookup_key in TECHNOLOGY_ALIASES:
        return TECHNOLOGY_ALIASES[
            lookup_key
        ]

    return value

def deduplicate_preserve_order(
    values: Iterable[str],
) -> List[str]:
    """
    Remove duplicates while preserving
    their original order.
    """

    output: List[str] = []
    seen = set()

    for value in values:

        normalized = normalize_whitespace(
            value
        )

        if not normalized:
            continue

        key = normalized.casefold()

        if key in seen:
            continue

        seen.add(key)

        output.append(
            normalized
        )

    return output

def canonicalize_technology_list(
    values: Iterable[str],
) -> List[str]:
    """
    Canonicalize and deduplicate a list
    of technologies.
    """

    canonicalized = []

    for value in values:

        canonical = (
            canonicalize_technology(
                value
            )
        )

        if canonical:
            canonicalized.append(
                canonical
            )

    return deduplicate_preserve_order(
        canonicalized
    )

# EMAIL

def extract_candidate_email(
    text: str,
) -> str | None:
    """
    Deterministically extract an email address.
    """

    match = re.search(
        r"\b[A-Z0-9._%+-]+"
        r"@[A-Z0-9.-]+\.[A-Z]{2,}\b",
        text,
        re.IGNORECASE,
    )

    if not match:
        return None

    return match.group(0)

# LINK HELPERS

def clean_visible_link_text(
    value: str,
) -> str:
    """
    Clean text displayed next to a hyperlink.

    This is intentionally conservative.
    """

    value = normalize_whitespace(
        value
    )

    # Remove trailing PDF artifact numbers.
    value = re.sub(
        r"\s+\d+$",
        "",
        value,
    )

    return value.strip()

def canonicalize_link(
    uri: str,
) -> str:

    uri = normalize_whitespace(
        uri
    )

    if not uri:
        return uri

    if uri.startswith(
        "www."
    ):
        return (
            "https://"
            + uri
        )

    return uri

def classify_link(
    uri: str,
) -> str:
    """
    Determine the type of a hyperlink.
    """

    value = uri.casefold()

    if "linkedin.com" in value:
        return "linkedin"

    if "github.com" in value:
        return "github"

    if "gitlab.com" in value:
        return "gitlab"

    if "mailto:" in value:
        return "email"

    if (
        "portfolio" in value
        or "personal" in value
    ):
        return "portfolio"

    return "other"
