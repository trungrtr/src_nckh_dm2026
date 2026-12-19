"""Run TEACHES, SUPPORTS, and raw KG export under one unique run ID."""

from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
PIPELINE_SRC = ROOT / "src" / "transform" / "esco-skill-mapping" / "src"
CONTRACT_ROOT = ROOT / "src" / "contract"
OUTPUT_ROOT = ROOT / "data" / "export" / "pipeline_runs"
ESCO_ROOT = (
    ROOT / "data" / "02_intermediate" / "esco_filtered" / "v1"
)
logger = logging.getLogger(__name__)
BENCHMARK_DIR = (
    ROOT
    / "data"
    / "03_processed"
    / "strict_review_runs"
    / "20261024_204657_036300"
)


def _write_manifest(path: Path, manifest: dict) -> None:
    path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--run-id",
        default=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ"),
        help="Unique ID shared by all outputs of this run.",
    )
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument(
        "--compare-to",
        type=Path,
        help="Previous successful raw KG export for the five-percent drift gate.",
    )
    parser.add_argument(
        "--min-confidence",
        type=float,
        default=0.95,
        help="Minimum score for automatic mapping edges in the KG.",
    )
    parser.add_argument(
        "--benchmark-dir",
        type=Path,
        default=BENCHMARK_DIR,
    )
    parser.add_argument("--supports-concurrency", type=int, default=1)
    args = parser.parse_args(argv)

    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", args.run_id):
        parser.error("--run-id must be 1-64 safe filename characters.")
    if not 0.0 <= args.min_confidence <= 1.0:
        parser.error("--min-confidence must be between 0 and 1.")
    if args.supports_concurrency < 1:
        parser.error("--supports-concurrency must be at least 1.")

    output_root = args.output_root
    if not output_root.is_absolute():
        output_root = ROOT / output_root
    output_root = output_root.resolve()
    run_dir = output_root / args.run_id
    if run_dir.exists():
        raise FileExistsError(
            f"Run directory already exists: {run_dir}. Use a new --run-id; "
            "existing run outputs are never overwritten."
        )

    prior_successful_runs = (
        [
            path
            for path in output_root.iterdir()
            if path.is_dir()
            and (path / "run_manifest.json").is_file()
            and json.loads(
                (path / "run_manifest.json").read_text(encoding="utf-8")
            ).get("status")
            == "completed"
            and (path / "kg_export_raw").is_dir()
        ]
        if output_root.is_dir()
        else []
    )
    if prior_successful_runs and args.compare_to is None:
        parser.error(
            "A previous successful run exists; pass --compare-to <previous kg_export_raw> "
            "to enforce the run-to-run drift limit."
        )
    if args.compare_to is not None and not args.compare_to.is_dir():
        parser.error(f"--compare-to directory does not exist: {args.compare_to}")

    required_index_files = (
        ESCO_ROOT / "faiss" / "esco_full.index",
        ESCO_ROOT / "faiss" / "esco_metadata.json",
        ESCO_ROOT / "bm25" / "bm25_corpus.pkl",
    )
    missing_indexes = [str(path) for path in required_index_files if not path.is_file()]
    if missing_indexes:
        raise FileNotFoundError(
            "Required ESCO retrieval indexes are missing: " + ", ".join(missing_indexes)
        )
    if not CONTRACT_ROOT.is_dir():
        raise FileNotFoundError(f"Contract root does not exist: {CONTRACT_ROOT}")

    run_dir.mkdir(parents=True, exist_ok=False)
    teaches_dir = run_dir / "mapping_teaches"
    supports_dir = run_dir / "mapping_supports"
    cache_dir = run_dir / "_cache"
    manifest_path = run_dir / "run_manifest.json"
    manifest = {
        "run_id": args.run_id,
        "status": "running",
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "contract_dir": str(CONTRACT_ROOT),
        "esco_index_root": str(ESCO_ROOT),
        "teaches_output_dir": str(teaches_dir),
        "supports_output_dir": str(supports_dir),
        "kg_output_dir": str(run_dir / "kg_export_raw"),
        "cache_dir": str(cache_dir),
        "min_confidence": args.min_confidence,
        "precision_target": 0.85,
        "drift_target": 0.05,
        "comparison_run": str(args.compare_to.resolve()) if args.compare_to else None,
        "supports_concurrency": args.supports_concurrency,
        "gold_curation_included": False,
    }
    _write_manifest(manifest_path, manifest)

    try:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        )
        logging.getLogger("httpx").setLevel(logging.WARNING)
        logging.getLogger("httpcore").setLevel(logging.WARNING)
        if str(PIPELINE_SRC) not in sys.path:
            sys.path.insert(0, str(PIPELINE_SRC))
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        load_dotenv(ROOT / ".env")

        from supports_skill_pipeline.configs.pipeline_config import (
            PipelineConfig as SupportsConfig,
        )
        from supports_skill_pipeline.pipeline import SupportsSkillPipeline
        from teaches_skill_pipeline_B.configs.pipeline_config import (
            PipelineConfig as TeachesConfig,
        )
        from teaches_skill_pipeline_B.layers.layer_05_llm_verification import (
            VERIFICATION_PROMPT_VERSION,
        )
        from teaches_skill_pipeline_B.pipeline import TeachesSkillPipeline

        from scripts import run_pipeline_2_ctdt

        teaches_config = TeachesConfig.from_yaml(
            PIPELINE_SRC
            / "teaches_skill_pipeline_B"
            / "configs"
            / "default_config.yaml"
        )
        teaches_config.contract_dir = str(CONTRACT_ROOT)
        teaches_config.output.output_dir = str(teaches_dir)
        teaches_config.extraction.cache_dir = str(cache_dir / "teaches_extraction")
        teaches_config.retrieval.faiss_index_path = str(required_index_files[0])
        teaches_config.retrieval.faiss_metadata_path = str(required_index_files[1])
        teaches_config.retrieval.bm25_index_path = str(required_index_files[2])

        supports_config = SupportsConfig()
        supports_config.contract_dir = str(CONTRACT_ROOT)
        supports_config.output.output_dir = str(supports_dir)
        supports_config.output.review_dir = str(supports_dir / "_review")
        supports_config.output.write_cypher = False
        supports_config.llm.cache_dir = str(cache_dir / "supports_extraction")
        supports_config.llm.prompt_template_path = str(
            PIPELINE_SRC
            / "supports_skill_pipeline"
            / "prompts"
            / "support_concept_extraction.txt"
        )
        supports_config.retrieval.faiss_index_path = str(required_index_files[0])
        supports_config.retrieval.faiss_metadata_path = str(required_index_files[1])
        supports_config.retrieval.bm25_index_path = str(required_index_files[2])
        supports_config.max_concurrency = args.supports_concurrency

        manifest["model_config"] = {
            "teaches_model": teaches_config.extraction.llm_model,
            "teaches_temperature": teaches_config.extraction.llm_temperature,
            "decision_prompt_version": VERIFICATION_PROMPT_VERSION,
            "reranker_model": teaches_config.rerank.model,
            "supports_model": supports_config.llm.model,
            "supports_temperature": supports_config.llm.temperature,
            "supports_max_concurrency": supports_config.max_concurrency,
        }
        _write_manifest(manifest_path, manifest)

        logger.info("Starting TEACHES mapping for run %s", args.run_id)
        teaches_results = TeachesSkillPipeline(teaches_config).run_all(
            contract_dir=CONTRACT_ROOT
        )
        manifest["teaches_courses_processed"] = len(teaches_results)
        manifest["teaches_records_returned"] = sum(
            len(records) for records in teaches_results.values()
        )
        _write_manifest(manifest_path, manifest)

        logger.info("Starting SUPPORTS mapping for run %s", args.run_id)
        SupportsSkillPipeline(supports_config).run_all(
            contract_dir=CONTRACT_ROOT / "hoc_phan"
        )
        manifest["supports_courses_discovered"] = sum(
            1
            for path in (CONTRACT_ROOT / "hoc_phan").iterdir()
            if path.is_dir() and not path.name.startswith("_")
        )
        manifest["supports_courses_with_summaries"] = sum(
            1 for _ in supports_dir.glob("*/_summary.json")
        )
        _write_manifest(manifest_path, manifest)

        pipeline_args = [
            "--run-id",
            args.run_id,
            "--output-root",
            str(output_root),
            "--teaches-dir",
            str(teaches_dir),
            "--supports-dir",
            str(supports_dir),
            "--min-confidence",
            str(args.min_confidence),
            "--benchmark-dir",
            str(args.benchmark_dir),
            "--resume-run",
        ]
        if args.compare_to is not None:
            pipeline_args.extend(["--compare-to", str(args.compare_to.resolve())])
        run_pipeline_2_ctdt.main(pipeline_args)

        manifest["status"] = "completed"
        manifest["completed_at_utc"] = datetime.now(timezone.utc).isoformat()
        _write_manifest(manifest_path, manifest)
        print(f"Run ID: {args.run_id}")
        print(f"Run folder: {run_dir}")
        return 0
    except Exception as exc:
        manifest["status"] = "failed"
        manifest["error"] = f"{type(exc).__name__}: {exc}"
        manifest["failed_at_utc"] = datetime.now(timezone.utc).isoformat()
        _write_manifest(manifest_path, manifest)
        raise


if __name__ == "__main__":
    raise SystemExit(main())
