from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Optional

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent

PARSED_RESUMES_DIR = Path(
    __import__("os").getenv("PARSED_RESUMES_DIR", str(PROJECT_ROOT / "parsed_resumes"))
)
REPORTS_DIR = Path(
    __import__("os").getenv("REPORTS_DIR", str(PROJECT_ROOT / "reports"))
)


def slugify(value: str) -> str:
    value = value.strip()
    value = re.sub(r"[^a-zA-Z0-9]+", "_", value)
    return value.strip("_").lower() or "output"


def read_text_file(path: str | Path) -> str:
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    return file_path.read_text(encoding="utf-8")


def write_json(data: Any, output_path: str | Path) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return path


def load_json(path: str | Path) -> Any:
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"JSON file not found: {file_path}")
    return json.loads(file_path.read_text(encoding="utf-8"))


def resolve_output_path(
    output_path: Optional[str],
    default_dir: Path,
    source_name: str,
    suffix: str,
) -> Path:
    if output_path:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    default_dir.mkdir(parents=True, exist_ok=True)
    base = slugify(Path(source_name).stem)
    return default_dir / f"{base}_{suffix}.json"
