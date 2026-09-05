from __future__ import annotations

import json
import re
from typing import Any, Generic, List, Optional, Type, TypeVar, Union, get_args, get_origin

from langchain_core.exceptions import OutputParserException
from langchain_core.output_parsers import BaseOutputParser
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


def clean_llm_json_text(text: str) -> str:
    """
    Strips <think> tags, markdown code blocks, and cleans common JSON syntax issues.
    """
    if not isinstance(text, str):
        text = str(text)

    # 1. Remove <think>...</think> reasoning blocks
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)

    # 2. Extract content from markdown ```json ... ``` or ``` ... ```
    code_block_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    if code_block_match:
        text = code_block_match.group(1).strip()

    # 3. Find the outermost JSON object or array
    json_match = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", text)
    if json_match:
        text = json_match.group(1).strip()

    # 4. Remove trailing commas before closing braces/brackets
    text = re.sub(r",\s*(\}|\])", r"\1", text)

    return text.strip()


def parse_robust_json(text: str) -> Any:
    """
    Parses JSON with automatic cleaning and repair for minor truncations and syntax errors.
    """
    cleaned = clean_llm_json_text(text)
    try:
        return json.loads(cleaned)
    except Exception:
        pass

    # Use json_repair for resilient parsing of unescaped quotes, missing commas, truncated brackets
    try:
        import json_repair

        return json_repair.loads(cleaned)
    except Exception:
        pass

    # Fallback bracket closure repair
    repaired = cleaned
    open_braces = repaired.count("{") - repaired.count("}")
    open_brackets = repaired.count("[") - repaired.count("]")

    repaired = re.sub(r",\s*\"[^\"]*\"?\s*:\s*\"?[^\"]*$", "", repaired)
    repaired = re.sub(r",\s*$", "", repaired)
    repaired += "]" * max(0, open_brackets)
    repaired += "}" * max(0, open_braces)

    try:
        return json.loads(repaired)
    except Exception:
        try:
            import json_repair

            return json_repair.loads(repaired)
        except Exception:
            raise OutputParserException(f"Failed to parse valid JSON from text: {cleaned[:200]}...")


COMMON_ALIASES = {
    "name": ["title", "project_name", "role_name", "item_name", "institution"],
    "section_name": ["section", "name", "title"],
    "target_role": ["role", "job_title", "target", "role_name"],
    "quality_score": ["score", "section_score", "rating"],
    "overall_ats_score": ["ats_score", "score", "overall_score", "total_score"],
    "role_fit_score": ["fit_score", "score", "match_score"],
    "overall_match_score": ["match_score", "score", "fit_score", "overall_score"],
    "fit_score": ["role_fit_score", "score", "match_score"],
    "bullets_reviewed": ["total_bullets", "bullet_count", "bullets_count"],
    "bullet": ["text", "original", "content", "raw_bullet", "bullet_text"],
    "diagnosis": ["feedback", "critique", "notes", "activity_or_outcome"],
    "missing_evidence": ["missing", "missing_metrics", "gaps"],
    "missing_keywords": ["critical_keywords_missing", "keywords_missing", "missing_core_skills"],
    "parsing_risks": ["risks", "formatting_issues", "red_flags"],
    "top_fixes": ["fixes", "top_changes", "recommendations", "quick_fixes", "high_impact_changes"],
}


def _is_pydantic_subclass(tp: Any) -> bool:
    try:
        return isinstance(tp, type) and issubclass(tp, BaseModel)
    except TypeError:
        return False


def _build_model_example(model_cls: Type[BaseModel]) -> dict:
    from pydantic_core import PydanticUndefined

    example = {}
    for name, field in model_cls.model_fields.items():
        default = field.default
        if (
            default is not None
            and default is not PydanticUndefined
            and type(default).__name__ != "PydanticUndefinedType"
        ):
            try:
                json.dumps(default)
                example[name] = default
                continue
            except Exception:
                pass

        annotation = field.annotation
        origin = get_origin(annotation)
        args = get_args(annotation)

        if origin is Union:
            non_none = [a for a in args if a is not type(None)]
            if len(non_none) == 1:
                annotation = non_none[0]
                origin = get_origin(annotation)
                args = get_args(annotation)

        if _is_pydantic_subclass(annotation):
            example[name] = _build_model_example(annotation)
        elif origin in (list, List) or annotation in (list, List):
            item_type = args[0] if args else Any
            if _is_pydantic_subclass(item_type):
                example[name] = [_build_model_example(item_type)]
            elif item_type is int:
                example[name] = [1, 2]
            else:
                example[name] = ["string"]
        elif annotation is int:
            example[name] = 85
        elif annotation is float:
            example[name] = 85.0
        elif annotation is bool:
            example[name] = True
        elif annotation is str:
            example[name] = "string"
        else:
            example[name] = "string"
    return example


def coerce_value_to_field_type(val: Any, field_info: Any) -> Any:
    annotation = field_info.annotation
    origin = get_origin(annotation)
    args = get_args(annotation)

    # Handle Union / Optional (e.g. Optional[str] -> Union[str, NoneType])
    if origin is Union:
        non_none_args = [a for a in args if a is not type(None)]
        if len(non_none_args) == 1:
            annotation = non_none_args[0]
            origin = get_origin(annotation)
            args = get_args(annotation)

    # Case 1: List type (List[T])
    if origin in (list, List) or annotation in (list, List):
        item_type = args[0] if args else Any
        if val is None or val == "":
            return []
        if isinstance(val, str):
            # Split comma, semicolon, newline, bullet points
            items = [x.strip() for x in re.split(r"[,;\n•]+", val) if x.strip()]
            val = items
        elif not isinstance(val, list):
            val = [val]

        # Coerce each element in the list
        if _is_pydantic_subclass(item_type):
            return [coerce_to_model(x, item_type) for x in val if isinstance(x, (dict, list, str))]
        elif item_type is str:
            return [str(x).strip() for x in val if x is not None and str(x).strip()]
        elif item_type is int:
            result = []
            for x in val:
                try:
                    result.append(int(round(float(x))))
                except (ValueError, TypeError):
                    pass
            return result
        return val

    # Case 2: Nested Pydantic Model
    if _is_pydantic_subclass(annotation):
        if not isinstance(val, dict):
            val = {}
        return coerce_to_model(val, annotation)

    # Case 3: Integer
    if annotation is int:
        if val is None or val == "":
            if (
                field_info.default is not None
                and type(field_info.default).__name__ != "PydanticUndefinedType"
            ):
                return field_info.default
            return 0
        if isinstance(val, float):
            # If a score is between 0 and 1, convert to 0-100
            if 0.0 < val <= 1.0:
                return int(round(val * 100))
            return int(round(val))
        if isinstance(val, str):
            num_match = re.search(r"[-+]?\d+", val)
            if num_match:
                return int(num_match.group(0))
            return 0
        try:
            return int(val)
        except (ValueError, TypeError):
            return 0

    # Case 4: Float
    if annotation is float:
        if val is None or val == "":
            return 0.0
        if isinstance(val, str):
            num_match = re.search(r"[-+]?\d*\.?\d+", val)
            if num_match:
                return float(num_match.group(0))
            return 0.0
        try:
            return float(val)
        except (ValueError, TypeError):
            return 0.0

    # Case 5: Boolean
    if annotation is bool:
        if isinstance(val, str):
            return val.lower() in ("true", "1", "yes", "t", "y")
        return bool(val)

    # Case 6: String
    if annotation is str:
        if val is None:
            return ""
        if isinstance(val, list):
            return ", ".join(str(x) for x in val)
        if isinstance(val, dict):
            return json.dumps(val)
        return str(val).strip()

    return val


def coerce_to_model(data: Any, model_cls: Type[BaseModel]) -> BaseModel:
    if isinstance(data, list):
        if data and isinstance(data[0], dict):
            data = data[0]
        else:
            data = {}
    elif not isinstance(data, dict):
        data = {}

    # Unwrap if wrapped in schema definition or standard result containers
    if "properties" in data and isinstance(data["properties"], dict) and len(data["properties"]) > 0:
        data = data["properties"]

    for wrapper_key in [
        "result",
        "data",
        "report",
        "response",
        model_cls.__name__,
        "RoleMatchReport",
        "ATSReport",
        "BulletAnalysisReport",
        "SectionWiseReport",
        "JobMatchReport",
        "JobSuggestionReport",
        "ResumeProfile",
    ]:
        if wrapper_key in data and isinstance(data[wrapper_key], dict):
            data = data[wrapper_key]
            break

    coerced_dict = {}

    for fname, field_info in model_cls.model_fields.items():
        # Look for the exact key, or check common aliases
        val = None
        if fname in data:
            val = data[fname]
        else:
            # Check aliases
            aliases = COMMON_ALIASES.get(fname, [])
            for alias in aliases:
                if alias in data and data[alias] is not None:
                    val = data[alias]
                    break

        coerced_val = coerce_value_to_field_type(val, field_info)
        coerced_dict[fname] = coerced_val

    return model_cls.model_validate(coerced_dict)


class RobustPydanticParser(BaseOutputParser[T], Generic[T]):
    """
    Resilient Pydantic output parser that handles <think> tags, markdown blocks,
    and partial JSON outputs gracefully.
    """
    pydantic_object: Type[T]

    def __init__(self, pydantic_object: Type[T], **kwargs):
        super().__init__(pydantic_object=pydantic_object, **kwargs)

    @property
    def _type(self) -> str:
        return "robust_pydantic_parser"

    def get_format_instructions(self) -> str:
        example = _build_model_example(self.pydantic_object)
        return (
            "You MUST respond ONLY with a valid JSON object matching this structure:\n"
            f"```json\n{json.dumps(example, indent=2)}\n```\n"
            "Do NOT wrap the JSON in 'properties' or schema definitions. Output plain JSON only."
        )

    def parse(self, text: str) -> T:
        try:
            raw_data = parse_robust_json(text)
            return coerce_to_model(raw_data, self.pydantic_object)
        except Exception as exc:
            raise OutputParserException(
                f"Failed to parse {self.pydantic_object.__name__} from text: {exc}"
            ) from exc
