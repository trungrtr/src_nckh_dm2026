"""Replay the decision layer over the latest ten-course candidate snapshot."""

from __future__ import annotations

import argparse
import csv
import json
import logging
import re
import sys
from collections import Counter, defaultdict
from dataclasses import fields
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
PIPELINE_SRC = ROOT / "src" / "transform" / "esco-skill-mapping" / "src"
SOURCE_RUN = (
    ROOT
    / "data"
    / "03_processed"
    / "strict_review_runs"
    / "20261025_001110_025951"
)
BENCHMARK_DIR = (
    ROOT
    / "data"
    / "03_processed"
    / "strict_review_runs"
    / "20261024_204657_036300"
)
OUTPUT_ROOT = (
    ROOT
    / "data"
    / "03_processed"
    / "binary_decision_runs"
)
RELATION_FILES = {
    "TEACHES_SKILL": "rel_TEACHES_SKILL.csv",
    "TEACHES_KNOWLEDGE": "rel_TEACHES_KNOWLEDGE.csv",
    "SUPPORTS_SKILL": "rel_SUPPORTS_SKILL.csv",
    "SUPPORTS_KNOWLEDGE": "rel_SUPPORTS_KNOWLEDGE.csv",
}
DECISION_FIELDS = (
    "course_code",
    "course_title",
    "course_type",
    "relation_type",
    "esco_uri",
    "preferred_label",
    "mapping_result",
    "confidence",
    "evidence_ids",
    "evidence_quote",
    "reason",
)

logger = logging.getLogger(__name__)


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def _write_json(path: Path, value: Any) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _course_code(value: str) -> str:
    return value[:-3] if value.endswith("_BS") else value


def _normalized_label(value: str) -> str:
    return " ".join(value.strip().casefold().split())


def _relation_type(concept_type: str, tier: str) -> str:
    relation_prefix = "TEACHES" if tier == "PRIMARY" else "SUPPORTS"
    relation_suffix = "KNOWLEDGE" if concept_type == "knowledge" else "SKILL"
    return f"{relation_prefix}_{relation_suffix}"


def _edge(course: str, uri: str, relation: str) -> tuple[str, str, str]:
    return (_course_code(course), uri.strip(), relation.strip())


def _load_snapshot(source_run: Path) -> tuple[
    list[dict[str, str]],
    dict[str, list[Any]],
    dict[str, list[Any]],
    dict[str, str],
    dict[str, str],
]:
    from teaches_skill_pipeline_B.layers.layer_04_reranking import TieredCandidate
    from teaches_skill_pipeline_B.models.schemas import EvidenceUnit, FusedCandidate

    candidate_rows = _read_csv(source_run / "review_candidates.csv")
    if not candidate_rows:
        raise ValueError(f"No candidate rows found in {source_run}")

    rows_by_course: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in candidate_rows:
        rows_by_course[row["course_code"]].append(row)

    verify_by_course: dict[str, list[TieredCandidate]] = {}
    evidence_by_course: dict[str, list[EvidenceUnit]] = {}
    titles: dict[str, str] = {}
    course_types: dict[str, str] = {}
    for course_code, rows in rows_by_course.items():
        if len({row["course_title"] for row in rows}) != 1:
            raise ValueError(f"Inconsistent course titles for {course_code}")
        if len({row["course_type"] for row in rows}) != 1:
            raise ValueError(f"Inconsistent course types for {course_code}")
        stage_dir = source_run / "pipeline_outputs" / "_stages" / course_code
        decision_path = stage_dir / "layer_04_reranking_decisions.json"
        evidence_path = stage_dir / "layer_005_evidence_builder.json"
        if not decision_path.is_file() or not evidence_path.is_file():
            raise FileNotFoundError(
                f"Missing layer-04/evidence snapshot for course {course_code}"
            )

        decision_stage = json.loads(decision_path.read_text(encoding="utf-8"))
        evidence_stage = json.loads(evidence_path.read_text(encoding="utf-8"))
        raw_candidates = decision_stage["data"]["accepted_for_verification"]
        allowed_candidate_fields = {item.name for item in fields(FusedCandidate)}
        course_candidates = []
        for item in raw_candidates:
            candidate_data = item["candidate"]
            candidate = FusedCandidate(
                **{
                    key: value
                    for key, value in candidate_data.items()
                    if key in allowed_candidate_fields
                }
            )
            course_candidates.append(
                TieredCandidate(
                    candidate=candidate,
                    tier=item["tier"],
                    confidence_level=item["confidence_level"],
                    decision=item["decision"],
                    reject_reason=item.get("reject_reason"),
                    over_soft_cap=item.get("over_soft_cap", False),
                    llm_reasoning=item.get("llm_reasoning"),
                )
            )

        evidence_by_course[course_code] = [
            EvidenceUnit(**item) for item in evidence_stage["data"]
        ]
        verify_by_course[course_code] = course_candidates
        titles[course_code] = rows[0]["course_title"]
        course_types[course_code] = rows[0]["course_type"]

        expected = {
            _edge(row["course_code"], row["esco_uri"], row["relation_type"])
            for row in rows
        }
        actual = {
            _edge(
                course_code,
                candidate.candidate.skill_uri,
                _relation_type(candidate.candidate.concept_type, candidate.tier),
            )
            for candidate in course_candidates
        }
        if len(expected) != len(rows):
            raise ValueError(f"Duplicate candidate edges for {course_code}")
        if expected != actual:
            raise ValueError(
                f"Latest run candidates do not match its layer-04 snapshot for "
                f"{course_code}: CSV={len(expected)}, snapshot={len(actual)}"
            )

    return (
        candidate_rows,
        verify_by_course,
        evidence_by_course,
        titles,
        course_types,
    )


def _validate_benchmark(
    candidate_rows: list[dict[str, str]],
    benchmark_dir: Path,
) -> None:
    from evaluate_mapping_run import _benchmark_items

    benchmark_items = _benchmark_items(benchmark_dir)
    benchmark_edges = {item["edge"] for item in benchmark_items}
    candidate_edges = {
        _edge(row["course_code"], row["esco_uri"], row["relation_type"])
        for row in candidate_rows
    }
    if len(candidate_edges) != len(candidate_rows):
        raise ValueError("Latest candidate snapshot contains duplicate mapping edges.")
    if candidate_edges != benchmark_edges:
        missing = benchmark_edges - candidate_edges
        extra = candidate_edges - benchmark_edges
        raise ValueError(
            "The latest candidate snapshot does not match the labeled 10-course "
            f"pool (missing={len(missing)}, extra={len(extra)})."
        )


def _write_relation_exports(
    output_dir: Path,
    edges: list[dict[str, str]],
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    for relation, filename in RELATION_FILES.items():
        path = output_dir / filename
        with path.open("w", newline="", encoding="utf-8-sig") as stream:
            writer = csv.DictWriter(
                stream,
                fieldnames=("source_id", "target_id", "type", "validation_confidence"),
            )
            writer.writeheader()
            writer.writerows(
                {
                    "source_id": row["course_code"],
                    "target_id": row["esco_uri"],
                    "type": relation,
                    "validation_confidence": row["confidence"],
                }
                for row in edges
                if row["relation_type"] == relation
            )


def _write_decisions(
    run_dir: Path,
    resolved: list[dict[str, str]],
    abstained: list[dict[str, str]],
) -> None:
    with (run_dir / "mapping_decisions.csv").open(
        "w", newline="", encoding="utf-8-sig"
    ) as stream:
        writer = csv.DictWriter(stream, fieldnames=DECISION_FIELDS)
        writer.writeheader()
        writer.writerows(resolved)
    _write_json(
        run_dir / "abstention_audit.json",
        {
            "disposition": "ABSTAINED",
            "candidate_count": len(abstained),
            "candidates": abstained,
        },
    )


def _find_previous_equivalent_run(
    output_root: Path,
    current_run_id: str,
    source_run: Path,
    benchmark_dir: Path,
    prompt_version: str,
) -> Path | None:
    candidates: list[tuple[str, Path]] = []
    for run_dir in output_root.iterdir():
        if not run_dir.is_dir() or run_dir.name == current_run_id:
            continue
        manifest_path = run_dir / "run_manifest.json"
        if not manifest_path.is_file():
            continue
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("Cannot read prior run manifest %s: %s", manifest_path, exc)
            continue
        if (
            manifest.get("status") == "completed"
            and manifest.get("decision_prompt_version") == prompt_version
            and manifest.get("decision_model") == "gemini-3.1-flash-lite"
            and manifest.get("temperature") == 0.0
            and manifest.get("source_run") == str(source_run.resolve())
            and manifest.get("benchmark_dir") == str(benchmark_dir.resolve())
            and (run_dir / "mapping_export_raw").is_dir()
        ):
            candidates.append((manifest.get("completed_at_utc", ""), run_dir))
    return max(candidates, default=("", None), key=lambda item: item[0])[1]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-run", type=Path, default=SOURCE_RUN)
    parser.add_argument("--benchmark-dir", type=Path, default=BENCHMARK_DIR)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument(
        "--run-id",
        default=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ"),
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", args.run_id):
        parser.error("--run-id must be 1-64 safe filename characters.")
    if not args.source_run.is_dir():
        raise FileNotFoundError(f"Source mapping run does not exist: {args.source_run}")
    if not args.benchmark_dir.is_dir():
        raise FileNotFoundError(f"Benchmark directory does not exist: {args.benchmark_dir}")

    if str(PIPELINE_SRC) not in sys.path:
        sys.path.insert(0, str(PIPELINE_SRC))
    if str(ROOT / "scripts" / "evaluation") not in sys.path:
        sys.path.insert(0, str(ROOT / "scripts" / "evaluation"))

    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)

    from evaluate_mapping_run import evaluate_run
    from teaches_skill_pipeline_B.layers.layer_05_llm_verification import (
        LLMVerificationLayer,
        VERIFICATION_PROMPT_VERSION,
    )

    (
        candidate_rows,
        verify_by_course,
        evidence_by_course,
        titles,
        course_types,
    ) = _load_snapshot(args.source_run)
    _validate_benchmark(candidate_rows, args.benchmark_dir)

    course_codes = sorted(verify_by_course)
    candidate_count = len(candidate_rows)
    if len(course_codes) != 10:
        raise ValueError(f"Expected 10 benchmark courses, found {len(course_codes)}")

    if args.dry_run:
        print(
            json.dumps(
                {
                    "source_run": args.source_run.name,
                    "benchmark_courses": len(course_codes),
                    "candidate_count": candidate_count,
                    "decision_candidates": sum(
                        len(candidates) for candidates in verify_by_course.values()
                    ),
                    "prompt_version": VERIFICATION_PROMPT_VERSION,
                    "benchmark_pool_matches": True,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    output_root = args.output_root.resolve()
    run_dir = output_root / args.run_id
    if run_dir.exists():
        raise FileExistsError(f"Run directory already exists: {run_dir}")
    run_dir.mkdir(parents=True, exist_ok=False)

    manifest_path = run_dir / "run_manifest.json"
    manifest: dict[str, Any] = {
        "run_id": args.run_id,
        "status": "running",
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_run": str(args.source_run.resolve()),
        "benchmark_dir": str(args.benchmark_dir.resolve()),
        "candidate_count": candidate_count,
        "course_codes": course_codes,
        "decision_prompt_version": VERIFICATION_PROMPT_VERSION,
        "decision_model": "gemini-3.1-flash-lite",
        "temperature": 0.0,
        "benchmark_labels_sent_to_model": False,
    }
    _write_json(manifest_path, manifest)

    try:
        config = type(
            "DecisionConfig",
            (),
            {"judge_model": "gemini-3.1-flash-lite", "judge_temperature": 0.0},
        )()
        verifier = LLMVerificationLayer(config)
        verified_by_course: dict[str, list[Any]] = {}
        for course_code in course_codes:
            verified_by_course[course_code] = verifier.run(
                verify_by_course[course_code],
                titles[course_code],
                evidence_by_course[course_code],
                course_type=course_types[course_code],
            )

        source_by_edge = {
            _edge(row["course_code"], row["esco_uri"], row["relation_type"]): row
            for row in candidate_rows
        }
        resolved: list[dict[str, str]] = []
        abstained: list[dict[str, str]] = []
        for course_code in course_codes:
            for candidate in verified_by_course[course_code]:
                relation = _relation_type(
                    candidate.candidate.concept_type,
                    candidate.tier,
                )
                key = _edge(
                    course_code,
                    candidate.candidate.skill_uri,
                    relation,
                )
                source = source_by_edge[key]
                if candidate.decision not in {"ACCEPT", "REJECT"}:
                    raise ValueError(
                        f"Unexpected pipeline decision: {candidate.decision!r}"
                    )
                resolved.append(
                    {
                        "course_code": course_code,
                        "course_title": source["course_title"],
                        "course_type": source["course_type"],
                        "relation_type": relation,
                        "esco_uri": candidate.candidate.skill_uri,
                        "preferred_label": candidate.candidate.skill_label,
                        "mapping_result": "1" if candidate.decision == "ACCEPT" else "0",
                        "confidence": str(candidate.candidate.combined_score),
                        "evidence_ids": json.dumps(
                            candidate.llm_evidence_ids,
                            ensure_ascii=False,
                        ),
                        "evidence_quote": candidate.llm_evidence_quote or "",
                        "reason": candidate.llm_reasoning or candidate.reject_reason or "",
                    }
                )

        resolved_edges = {
            _edge(row["course_code"], row["esco_uri"], row["relation_type"])
            for row in resolved
        }
        abstained_edges = {
            _edge(row["course_code"], row["esco_uri"], row["relation_type"])
            for row in abstained
        }
        if (
            len(resolved_edges) != len(resolved)
            or len(abstained_edges) != len(abstained)
            or resolved_edges & abstained_edges
            or resolved_edges | abstained_edges != set(source_by_edge)
        ):
            raise ValueError("Decision replay did not resolve every input candidate exactly once.")

        _write_decisions(run_dir, resolved, abstained)
        predicted_edges = [
            row for row in resolved if row["mapping_result"] == "1"
        ]
        current_export = run_dir / "mapping_export_raw"
        _write_relation_exports(current_export, predicted_edges)

        baseline_rows = [
            row for row in candidate_rows if row["decision_status"] == "ACCEPT"
        ]
        baseline_export = run_dir / "latest_baseline_export"
        _write_relation_exports(baseline_export, baseline_rows)

        baseline_report = evaluate_run(baseline_export, args.benchmark_dir)
        report = evaluate_run(
            current_export,
            args.benchmark_dir,
            compare_to=baseline_export,
        )
        source_change = report.pop("run_to_run_drift")
        previous_run = _find_previous_equivalent_run(
            output_root,
            args.run_id,
            args.source_run,
            args.benchmark_dir,
            VERIFICATION_PROMPT_VERSION,
        )
        stability = None
        if previous_run is not None:
            stability = evaluate_run(
                current_export,
                args.benchmark_dir,
                compare_to=previous_run / "mapping_export_raw",
            )["run_to_run_drift"]
            report["run_to_run_drift"] = stability

        stability_passed = None
        if stability is not None:
            stability_passed = (
                stability["symmetric_difference_over_union"] <= 0.05
                and all(
                    course_metrics["symmetric_difference_over_union"] <= 0.05
                    for course_metrics in stability["per_course"].values()
                )
            )
        metrics = report["metrics"]
        report.update(
            {
                "prompt_version": VERIFICATION_PROMPT_VERSION,
                "source_run": str(args.source_run.resolve()),
                "baseline_precision": baseline_report["metrics"]["precision"],
                "decision_counts": dict(
                    Counter(row["mapping_result"] for row in resolved)
                ),
                "resolved_candidates": len(resolved),
                "abstained_candidates": len(abstained),
                "decision_coverage": len(resolved) / candidate_count,
                "precision_target": 0.85,
                "stability_target": 0.05,
                "change_vs_source_run": source_change,
                "same_prompt_reference_run": (
                    previous_run.name if previous_run is not None else None
                ),
                "stability_gate_passed": stability_passed,
                "precision_gate_passed": metrics["precision"] > 0.85,
            }
        )
        _write_json(run_dir / "run_report.json", report)
        manifest.update(
            {
                "status": "completed",
                "completed_at_utc": datetime.now(timezone.utc).isoformat(),
                "resolved_candidates": len(resolved),
                "abstained_candidates": len(abstained),
                "predicted_positive_edges": len(predicted_edges),
                "precision": metrics["precision"],
                "precision_gate_passed": report["precision_gate_passed"],
                "same_prompt_reference_run": report["same_prompt_reference_run"],
                "run_to_run_drift": (
                    stability["symmetric_difference_over_union"]
                    if stability is not None
                    else None
                ),
                "stability_gate_passed": stability_passed,
            }
        )
        _write_json(manifest_path, manifest)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        manifest.update(
            {
                "status": "failed",
                "failed_at_utc": datetime.now(timezone.utc).isoformat(),
                "error": f"{type(exc).__name__}: {exc}",
            }
        )
        _write_json(manifest_path, manifest)
        raise


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    raise SystemExit(main())
