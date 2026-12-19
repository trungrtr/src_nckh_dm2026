import csv
import sys
from pathlib import Path

import pytest

REPOSITORY_ROOT = Path(__file__).parents[4]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from scripts.evaluation.evaluate_mapping_run import (
    _benchmark_items,
    _edge_drift,
    _metrics,
    _read_prediction_edges,
)


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def test_benchmark_join_uses_course_label_not_file_row_order(tmp_path):
    write_csv(
        tmp_path / "review_candidates.csv",
        [
            {
                "course_code": "C101",
                "preferred_label": "concept one",
                "esco_uri": "uri:one",
                "relation_type": "TEACHES_SKILL",
            },
            {
                "course_code": "C101",
                "preferred_label": "concept two",
                "esco_uri": "uri:two",
                "relation_type": "SUPPORTS_KNOWLEDGE",
            },
        ],
    )
    write_csv(
        tmp_path / "gold_dataset_final.csv",
        [
            {
                "course_code": "C101",
                "esco_label": "CONCEPT TWO",
                "relation": "SUPPORTS_KNOWLEDGE",
                "verdict (1=co, 0=khong)": "0",
            },
            {
                "course_code": "C101",
                "esco_label": "concept one",
                "relation": "TEACHES_SKILL",
                "verdict (1=co, 0=khong)": "1",
            },
        ],
    )

    items = _benchmark_items(tmp_path)

    assert [(item["edge"][1], item["positive"]) for item in items] == [
        ("uri:two", False),
        ("uri:one", True),
    ]


def test_metrics_use_strict_course_uri_relation_edges():
    items = [
        {"edge": ("C1", "u1", "TEACHES_SKILL"), "positive": True},
        {"edge": ("C1", "u2", "SUPPORTS_SKILL"), "positive": False},
    ]

    metrics = _metrics(
        items,
        {("C1", "u1", "TEACHES_SKILL"), ("C1", "u2", "TEACHES_SKILL")},
    )

    assert metrics["tp"] == 1
    assert metrics["fp"] == 0
    assert metrics["fn"] == 0
    assert metrics["precision"] == 1.0


def test_uncurated_evaluator_rejects_gold_injected_exports(tmp_path):
    for relation_file in (
        "rel_TEACHES_SKILL.csv",
        "rel_TEACHES_KNOWLEDGE.csv",
        "rel_SUPPORTS_SKILL.csv",
        "rel_SUPPORTS_KNOWLEDGE.csv",
    ):
        rows = [{
            "source_id": "C1",
            "target_id": "u1",
            "type": relation_file.removeprefix("rel_").removesuffix(".csv"),
            "validation_confidence": "Gold_Expert_Approved"
            if relation_file == "rel_TEACHES_SKILL.csv"
            else "0.9",
        }]
        write_csv(tmp_path / relation_file, rows)

    with pytest.raises(ValueError, match="expert-curated gold mappings"):
        _read_prediction_edges(tmp_path)


def test_run_drift_is_symmetric_difference_over_union():
    drift = _edge_drift(
        {("C1", "u1", "TEACHES_SKILL"), ("C1", "u2", "TEACHES_SKILL")},
        {("C1", "u1", "TEACHES_SKILL"), ("C1", "u3", "TEACHES_SKILL")},
    )

    assert drift["differing_edges"] == 2
    assert drift["symmetric_difference_over_union"] == pytest.approx(2 / 3)
