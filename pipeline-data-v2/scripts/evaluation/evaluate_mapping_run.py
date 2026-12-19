"""Evaluate one raw mapping export against the expert-reviewed 10-course set."""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_BENCHMARK_DIR = (
    ROOT
    / "data"
    / "03_processed"
    / "strict_review_runs"
    / "20261024_204657_036300"
)
RELATION_FILES = (
    "rel_TEACHES_SKILL.csv",
    "rel_TEACHES_KNOWLEDGE.csv",
    "rel_SUPPORTS_SKILL.csv",
    "rel_SUPPORTS_KNOWLEDGE.csv",
)
VERDICT_COLUMN = "verdict (1=co, 0=khong)"
TARGET_PRECISION = 0.85
TARGET_DRIFT = 0.05


def _normalize(value: str) -> str:
    return " ".join(value.strip().casefold().split())


def _course_code(value: str) -> str:
    value = value.strip()
    return value[:-3] if value.endswith("_BS") else value


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def _benchmark_items(benchmark_dir: Path) -> list[dict[str, Any]]:
    candidates_path = benchmark_dir / "review_candidates.csv"
    gold_path = benchmark_dir / "gold_dataset_final.csv"
    candidates = _read_csv(candidates_path)
    gold = _read_csv(gold_path)

    candidate_by_label: dict[tuple[str, str], dict[str, str]] = {}
    for candidate in candidates:
        key = (
            _course_code(candidate["course_code"]),
            _normalize(candidate["preferred_label"]),
        )
        if key in candidate_by_label:
            raise ValueError(f"Duplicate reviewed candidate key: {key}")
        candidate_by_label[key] = candidate

    items = []
    seen_gold: set[tuple[str, str, str]] = set()
    for row in gold:
        key = (
            _course_code(row["course_code"]),
            _normalize(row["esco_label"]),
        )
        candidate = candidate_by_label.get(key)
        if candidate is None:
            raise ValueError(
                f"Gold item has no matching reviewed candidate by course and ESCO label: {key}"
            )
        relation = row["relation"].strip()
        if relation != candidate["relation_type"].strip():
            raise ValueError(
                f"Relation mismatch for {key}: gold={relation}, "
                f"candidate={candidate['relation_type'].strip()}"
            )
        edge = (
            key[0],
            candidate["esco_uri"].strip(),
            relation,
        )
        if edge in seen_gold:
            raise ValueError(f"Duplicate gold edge: {edge}")
        seen_gold.add(edge)
        verdict = int(row[VERDICT_COLUMN])
        if verdict not in (0, 1):
            raise ValueError(f"Invalid gold verdict for {edge}: {verdict}")
        items.append({"edge": edge, "positive": verdict == 1})

    if not items:
        raise ValueError("The benchmark contains no labeled candidates.")
    if len(candidate_by_label) != len(gold):
        raise ValueError(
            "review_candidates.csv and gold_dataset_final.csv do not contain "
            "the same number of uniquely matched candidates."
        )
    return items


def _read_prediction_edges(
    prediction_dir: Path,
    min_confidence: float | None = None,
) -> set[tuple[str, str, str]]:
    edges: set[tuple[str, str, str]] = set()
    for filename in RELATION_FILES:
        path = prediction_dir / filename
        if not path.is_file():
            raise FileNotFoundError(f"Missing raw relation export: {path}")
        for row in _read_csv(path):
            confidence = row.get("validation_confidence", "").strip()
            if confidence == "Gold_Expert_Approved":
                raise ValueError(
                    f"{path.name} contains expert-curated gold mappings; "
                    "evaluate an uncurated raw export instead."
                )
            if min_confidence is not None:
                try:
                    score = float(confidence)
                except ValueError:
                    continue
                if score < min_confidence:
                    continue
            edge = (
                _course_code(row["source_id"]),
                row["target_id"].strip(),
                row["type"].strip(),
            )
            if edge[0] and edge[1] and edge[2]:
                edges.add(edge)
    return edges


def _metrics(items: list[dict[str, Any]], predictions: set[tuple[str, str, str]]) -> dict[str, Any]:
    tp = sum(item["positive"] and item["edge"] in predictions for item in items)
    fp = sum(not item["positive"] and item["edge"] in predictions for item in items)
    fn = sum(item["positive"] and item["edge"] not in predictions for item in items)
    tn = sum(not item["positive"] and item["edge"] not in predictions for item in items)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    accuracy = (tp + tn) / len(items)

    # Wilson interval makes the uncertainty visible for small benchmark samples.
    z = 1.959963984540054
    denominator = 1 + z * z / (tp + fp) if tp + fp else 1
    center = (
        precision + z * z / (2 * (tp + fp))
    ) / denominator if tp + fp else 0.0
    half_width = (
        z
        * math.sqrt(
            precision * (1 - precision) / (tp + fp)
            + z * z / (4 * (tp + fp) ** 2)
        )
        / denominator
    ) if tp + fp else 0.0
    return {
        "labeled_candidates": len(items),
        "gold_positive": sum(item["positive"] for item in items),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "predicted_labeled_edges": tp + fp,
        "precision": precision,
        "precision_wilson_95": [max(0.0, center - half_width), min(1.0, center + half_width)],
        "recall": recall,
        "f1": f1,
        "accuracy": accuracy,
    }


def _edge_drift(
    current: set[tuple[str, str, str]],
    baseline: set[tuple[str, str, str]],
) -> dict[str, Any]:
    union = current | baseline
    differing = current ^ baseline
    return {
        "current_edges": len(current),
        "baseline_edges": len(baseline),
        "differing_edges": len(differing),
        "symmetric_difference_over_union": len(differing) / len(union) if union else 0.0,
    }


def evaluate_run(
    prediction_dir: Path,
    benchmark_dir: Path,
    min_confidence: float | None = None,
    compare_to: Path | None = None,
) -> dict[str, Any]:
    items = _benchmark_items(benchmark_dir)
    predictions = _read_prediction_edges(prediction_dir, min_confidence)
    benchmark_edges = {item["edge"] for item in items}
    metrics = _metrics(items, predictions)
    metrics["predictions_outside_labeled_pool"] = len(predictions - benchmark_edges)
    metrics["automatic_acceptance_threshold"] = min_confidence
    report: dict[str, Any] = {
        "run_id": prediction_dir.parent.name,
        "prediction_dir": str(prediction_dir.resolve()),
        "benchmark_dir": str(benchmark_dir.resolve()),
        "metrics": metrics,
        "per_course": {},
    }
    for course in sorted({item["edge"][0] for item in items}):
        course_items = [item for item in items if item["edge"][0] == course]
        report["per_course"][course] = _metrics(course_items, predictions)

    if compare_to is not None:
        baseline = _read_prediction_edges(compare_to, min_confidence)
        overall = _edge_drift(predictions, baseline)
        courses = sorted(
            {edge[0] for edge in predictions | baseline}
            | {item["edge"][0] for item in items}
        )
        overall["per_course"] = {
            course: _edge_drift(
                {edge for edge in predictions if edge[0] == course},
                {edge for edge in baseline if edge[0] == course},
            )
            for course in courses
        }
        report["run_to_run_drift"] = overall

    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prediction-dir", type=Path, required=True)
    parser.add_argument("--benchmark-dir", type=Path, default=DEFAULT_BENCHMARK_DIR)
    parser.add_argument("--min-confidence", type=float)
    parser.add_argument("--compare-to", type=Path)
    parser.add_argument("--precision-target", type=float, default=TARGET_PRECISION)
    parser.add_argument("--drift-target", type=float, default=TARGET_DRIFT)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args(argv)
    if not 0 < args.precision_target <= 1:
        parser.error("--precision-target must be in (0, 1].")
    if not 0 <= args.drift_target <= 1:
        parser.error("--drift-target must be in [0, 1].")

    report = evaluate_run(
        args.prediction_dir,
        args.benchmark_dir,
        args.min_confidence,
        args.compare_to,
    )
    report["precision_target"] = args.precision_target
    report["drift_target"] = args.drift_target
    report["precision_gate_passed"] = (
        report["metrics"]["precision"] > args.precision_target
    )
    if "run_to_run_drift" in report:
        report["drift_gate_passed"] = (
            report["run_to_run_drift"]["symmetric_difference_over_union"]
            <= args.drift_target
            and all(
                metrics["symmetric_difference_over_union"] <= args.drift_target
                for metrics in report["run_to_run_drift"]["per_course"].values()
            )
        )

    print(json.dumps(report, ensure_ascii=False, indent=2))
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(
            json.dumps(report, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    if not report["precision_gate_passed"]:
        return 1
    if report.get("drift_gate_passed") is False:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
