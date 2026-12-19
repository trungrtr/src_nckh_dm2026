"""Step 2 — extract evidence-grounded concepts for SUPPORTS retrieval."""

from __future__ import annotations

import json
import hashlib
import logging
from pathlib import Path
from typing import Any

from ..configs.pipeline_config import LLMConfig

logger = logging.getLogger(__name__)

# Default prompt template path (relative to package)
_PACKAGE_DIR = Path(__file__).parent.parent
_DEFAULT_PROMPT_PATH = _PACKAGE_DIR / "prompts" / "support_concept_extraction.txt"


def _load_prompt_template(template_path: str | Path | None = None) -> str:
    """Load prompt template từ file."""
    path = Path(template_path) if template_path else _DEFAULT_PROMPT_PATH

    # Thử relative path từ package dir
    if not path.is_absolute():
        path = _PACKAGE_DIR / path

    if not path.exists():
        raise FileNotFoundError(f"Prompt template not found: {path}")

    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def _call_llm(prompt: str, config: LLMConfig) -> str:
    """Gọi LLM API để trích xuất support concepts.

    Hiện hỗ trợ Google Gemini API.
    """
    try:
        import google.generativeai as genai
    except ImportError:
        raise ImportError(
            "google-generativeai package is required. "
            "Install with: pip install google-generativeai"
        )

    import os
    import time
    import random
    from google.api_core import exceptions

    keys = []
    for i in range(1, 8):
        k = os.getenv(f"GEMINI_API_KEY{i}")
        if k: keys.append(k)
        
    if not keys and os.getenv("GOOGLE_API_KEY"):
        keys.append(os.getenv("GOOGLE_API_KEY"))
        
    if not keys:
        raise ValueError("No API keys found!")

    for attempt in range(7):
        key = random.choice(keys)
        genai.configure(api_key=key)
        model = genai.GenerativeModel(config.model)

        try:
            response = model.generate_content(
                prompt,
                generation_config=genai.GenerationConfig(
                    temperature=config.temperature,
                    response_mime_type="application/json",
                ),
            )
            return response.text
        except exceptions.ResourceExhausted:
            if attempt < 6:
                import logging
                logging.getLogger(__name__).warning(f"Rate limit hit. Retrying (attempt {attempt+1}/6)...")
                time.sleep(1)
                continue
            raise
        except Exception as e:
            if attempt < 6:
                time.sleep(1)
                continue
            raise
    return ""


_SUPPORT_BASES = {"FOUNDATION", "PREREQUISITE", "COMPLEMENTARY"}


def _parse_and_validate_records(
    raw_response: str,
    max_concepts: int,
    course_context: str,
) -> list[dict[str, str]]:
    """Parse support concepts and require exact, source-grounded evidence."""
    try:
        data = json.loads(raw_response)
    except json.JSONDecodeError:
        import re
        json_match = re.search(
            r"```(?:json)?\s*(.*?)\s*```",
            raw_response,
            re.DOTALL | re.IGNORECASE,
        )
        if json_match:
            data = json.loads(json_match.group(1))
        else:
            raise ValueError(f"LLM response is not valid JSON: {raw_response[:200]}")

    if not isinstance(data, dict):
        raise ValueError(f"Expected dict, got {type(data)}")

    concepts = data.get("support_concepts", [])
    if not isinstance(concepts, list):
        raise ValueError(f"'support_concepts' must be a list, got {type(concepts)}")

    cleaned: list[dict[str, str]] = []
    seen: set[str] = set()
    for item in concepts:
        if not isinstance(item, dict):
            raise ValueError("Each support concept must be an object with evidence")
        concept = item.get("concept")
        quote = item.get("evidence_quote")
        basis = item.get("support_basis")
        if not isinstance(concept, str) or not concept.strip():
            raise ValueError("Each support concept must contain a non-empty concept")
        if not isinstance(quote, str) or not quote.strip():
            raise ValueError(f"Support concept {concept!r} must contain evidence_quote")
        if quote not in course_context:
            logger.warning(
                "Skipping support concept %r: evidence_quote is not an exact "
                "substring of the course context",
                concept,
            )
            continue
        if not isinstance(basis, str) or basis.upper() not in _SUPPORT_BASES:
            raise ValueError(
                f"Support concept {concept!r} has invalid support_basis: {basis!r}"
            )
        normalized = concept.strip()
        if normalized.casefold() in seen:
            continue
        cleaned.append({
            "concept": normalized,
            "evidence_quote": quote,
            "support_basis": basis.upper(),
        })
        seen.add(normalized.casefold())

    if len(cleaned) > max_concepts:
        logger.warning(
            "LLM returned %d concepts, truncating to %d",
            len(cleaned), max_concepts,
        )
        cleaned = cleaned[:max_concepts]

    return cleaned


from ..utils.async_llm import AsyncGeminiClient

async def extract_support_concept_records(
    course_context: str,
    config: LLMConfig | None = None,
) -> list[dict[str, str]]:
    """Extract support concepts with exact evidence for review and provenance."""
    if config is None:
        config = LLMConfig()

    template = _load_prompt_template(config.prompt_template_path)
    prompt = template.replace("{course_context}", course_context)
    cache_path: Path | None = None
    if config.cache_dir:
        cache_payload = "\0".join((
            config.model,
            str(config.temperature),
            str(config.max_concepts),
            template,
            course_context,
        ))
        cache_key = hashlib.sha256(cache_payload.encode("utf-8")).hexdigest()
        cache_path = Path(config.cache_dir) / f"support_concepts_{cache_key}.json"

        if cache_path.is_file():
            try:
                cached_records = json.loads(cache_path.read_text(encoding="utf-8"))
                records = _parse_and_validate_records(
                    json.dumps({"support_concepts": cached_records}),
                    config.max_concepts,
                    course_context,
                )
                logger.info("Loaded %d support concepts from cache", len(records))
                return records
            except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
                logger.warning("Ignoring invalid support-concept cache %s: %s", cache_path, exc)

    logger.info("Calling LLM (%s) for support concept extraction...", config.model)

    try:
        client = AsyncGeminiClient(model_name=config.model, temperature=config.temperature)
        data = await client.generate_json_async(prompt)
        raw_response = json.dumps(data) if isinstance(data, dict) else str(data)
        
        records = _parse_and_validate_records(
            raw_response,
            config.max_concepts,
            course_context,
        )
        logger.info(
            "Extracted %d evidence-grounded support concepts: %s",
            len(records),
            [record["concept"] for record in records],
        )
        if cache_path is not None:
            try:
                cache_path.parent.mkdir(parents=True, exist_ok=True)
                cache_path.write_text(
                    json.dumps(records, ensure_ascii=False),
                    encoding="utf-8",
                )
            except OSError as exc:
                logger.warning("Could not write support-concept cache %s: %s", cache_path, exc)
        return records

    except Exception as e:
        logger.error("LLM extraction failed: %s", e)
        raise


async def extract_support_concepts(
    course_context: str,
    config: LLMConfig | None = None,
) -> list[str]:
    """Extract retrieval query strings from the validated support records."""
    records = await extract_support_concept_records(course_context, config)
    return [record["concept"] for record in records]
