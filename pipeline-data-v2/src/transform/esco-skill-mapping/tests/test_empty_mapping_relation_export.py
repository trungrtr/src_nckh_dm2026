import sys
from pathlib import Path

import pandas as pd

REPOSITORY_ROOT = Path(__file__).parents[4]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from scripts import run_pipeline_2_ctdt


def test_empty_mapping_relation_exports_keep_required_csv_headers(tmp_path):
    output_path = tmp_path / "rel_TEACHES_SKILL.csv"

    run_pipeline_2_ctdt.write_mapping_relationship_csv(output_path, [])

    frame = pd.read_csv(output_path, dtype=str, keep_default_na=False)
    assert frame.empty
    assert list(frame.columns) == run_pipeline_2_ctdt.MAPPING_RELATION_COLUMNS


def test_normalization_repairs_legacy_headerless_mapping_csv(tmp_path, monkeypatch):
    output_path = tmp_path / "rel_TEACHES_SKILL.csv"
    output_path.write_text("\r\n", encoding="utf-8")
    monkeypatch.setattr(run_pipeline_2_ctdt, "EXPORT_DIR", tmp_path)

    run_pipeline_2_ctdt.stage3b_normalize_relationships()

    frame = pd.read_csv(output_path, dtype=str, keep_default_na=False)
    assert frame.empty
    assert list(frame.columns) == run_pipeline_2_ctdt.MAPPING_RELATION_COLUMNS
