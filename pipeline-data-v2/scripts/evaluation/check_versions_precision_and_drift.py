import sys
from pathlib import Path
import pandas as pd

V2_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(V2_ROOT / "scripts" / "evaluation"))
sys.path.insert(0, str(V2_ROOT / "src" / "extract" / "extract-entities"))
sys.path.insert(0, str(V2_ROOT / "v2_upgrades"))

import evaluate_mapping_run as emr
import extractors.gd3_mapping as gm
from pillar1_esco_hierarchy import EscoHierarchyDisambiguator

EXP_DIR = V2_ROOT / "data" / "export"
BENCH_10_DIR = V2_ROOT / "data" / "03_processed" / "strict_review_runs" / "20261024_204657_036300"
SKILL_CSV = EXP_DIR / "final_kg_export_canonical" / "Skill.csv"

RELS = ["TEACHES_SKILL", "TEACHES_KNOWLEDGE", "SUPPORTS_SKILL", "SUPPORTS_KNOWLEDGE"]

STORED_VERSIONS = [
    ("v0_legacy_httt", EXP_DIR / "final_kg_export_legacy_httt"),
    ("v1_final_kg_export", EXP_DIR / "final_kg_export"),
    ("v2_canonical_backup_old", EXP_DIR / "final_kg_export_canonical_backup_old"),
    ("v3_normalized", EXP_DIR / "final_kg_export_normalized"),
    ("v4_rerun_20261101_1540", EXP_DIR / "final_kg_export_rerun_20261101_1540"),
    ("v5_1545_kg_export", EXP_DIR / "complete_pipeline_rerun_20261101_1545" / "kg_export"),
    ("v6_1545_kg_export_final", EXP_DIR / "complete_pipeline_rerun_20261101_1545" / "kg_export_final"),
    ("v7_1545_kg_export_final2", EXP_DIR / "complete_pipeline_rerun_20261101_1545" / "kg_export_final2"),
    ("v8_run_20261101T142336_raw", EXP_DIR / "pipeline_runs" / "20261101T142336_492185Z" / "kg_export_raw"),
    ("v9_run_20261101T172537_raw", EXP_DIR / "pipeline_runs" / "20261101T172537_4008793Z" / "kg_export_raw"),
    ("v10_final_kg_export_canonical", EXP_DIR / "final_kg_export_canonical"),
]

RAW_SOURCES = [
    (
        "raw_sep16_uncurated",
        V2_ROOT / "data" / "03_processed" / "data_teaches_B",
        V2_ROOT / "data" / "03_processed" / "data_support_skill",
    ),
    (
        "raw_nov1_1545_uncurated",
        EXP_DIR / "complete_pipeline_rerun_20261101_1545" / "mapping_teaches",
        EXP_DIR / "complete_pipeline_rerun_20261101_1545" / "mapping_supports_final2",
    ),
    (
        "live_v10_rerun_uncurated",
        EXP_DIR / "pipeline_runs" / "20261101T172537_4008793Z" / "mapping_teaches",
        EXP_DIR / "pipeline_runs" / "20261101T172537_4008793Z" / "mapping_supports",
    ),
]


def load_stored_edges(export_dir: Path):
    edges = set()
    gold_injected = False
    if not export_dir.exists():
        return edges, gold_injected
    for rel in RELS:
        path = export_dir / f"rel_{rel}.csv"
        if not path.exists() or not path.read_bytes().strip():
            continue
        try:
            df = pd.read_csv(path, dtype=str, keep_default_na=False)
        except pd.errors.EmptyDataError:
            continue
        if "validation_confidence" in df.columns and (df["validation_confidence"] == "Gold_Expert_Approved").any():
            gold_injected = True
        for _, row in df.iterrows():
            src = emr._course_code(str(row["source_id"]))
            tgt = str(row["target_id"]).strip()
            tp_col = str(row["type"]).strip() if "type" in df.columns else rel
            if src and tgt:
                edges.add((src, tgt, tp_col or rel))
    return edges, gold_injected


def load_raw_uncurated_edges(teaches_dir: Path, supports_dir: Path, disamb: EscoHierarchyDisambiguator):
    gm.M4_DIR = teaches_dir
    gm.M5_DIR = supports_dir
    ext = gm.GD3MappingExtractor(min_confidence=0.0)
    ext.run()
    rels = ext.extract_relationships()
    raw_edges = []
    for rel_type in RELS:
        for r in rels[rel_type]:
            conf_raw = r.properties.get("validation_confidence", "")
            try:
                conf = float(conf_raw)
            except (TypeError, ValueError):
                conf = 0.5
            raw_edges.append(
                {
                    "source_id": emr._course_code(str(r.source_id)),
                    "target_id": str(r.target_id).strip(),
                    "relation": rel_type,
                    "confidence": conf,
                }
            )
    canonical = disamb.disambiguate(raw_edges, specificity_pruning=False)
    return {(e["source_id"], e["target_id"], e["relation"]) for e in canonical}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    items = emr._benchmark_items(BENCH_10_DIR)
    bench_pool = {item["edge"] for item in items}
    bench_courses = {c for (c, _, _) in bench_pool}
    disamb = EscoHierarchyDisambiguator(esco_csv_path=str(SKILL_CSV))

    df_skill = pd.read_csv(SKILL_CSV, dtype=str, keep_default_na=False)
    uri2lbl = dict(zip(df_skill["skill_uri"].str.strip(), df_skill["preferred_label"].str.strip()))

    loaded = {}
    meta = {}
    for name, path in STORED_VERSIONS:
        edges, gold_inj = load_stored_edges(path)
        loaded[name] = edges
        meta[name] = "GOLD-INJECTED (nhiem bug stage3c)" if gold_inj else "RAW/UNCURATED"
    for name, tdir, sdir in RAW_SOURCES:
        loaded[name] = load_raw_uncurated_edges(tdir, sdir, disamb)
        meta[name] = "LIVE-RAW (GD3 + Pillar1, khong stage3c)"

    order = [n for n, _ in STORED_VERSIONS] + [n for n, _, _ in RAW_SOURCES]

    print("=" * 134)
    print("1. PRECISION / RECALL / F1 CHỈ TRÊN TẬP BENCHMARK 10 HỌC PHẦN CHUẨN (233 CẶP, 134 GOLD POS, 99 GOLD NEG)")
    print("=" * 134)
    for name in order:
        edges = loaded[name]
        edges_10c = {e for e in edges if e[0] in bench_courses}
        m = emr._metrics(items, edges)
        lo, hi = m["precision_wilson_95"]
        in_pool = len(edges & bench_pool)
        print(
            f"{name:<31} | All10C={len(edges_10c):>3} InPool={in_pool:>3} | "
            f"TP={m['tp']:>2} FP={m['fp']:>2} FN={m['fn']:>3} TN={m['tn']:>2} | "
            f"P={m['precision']*100:6.2f}% [{lo*100:4.1f}-{hi*100:4.1f}%] | "
            f"R={m['recall']*100:5.2f}% | F1={m['f1']*100:5.2f}% | Acc={m['accuracy']*100:5.2f}% | {meta[name]}"
        )

    print("\n" + "=" * 134)
    print("2. CHI TIẾT TỪNG HỌC PHẦN & TỪNG QUAN HỆ TRÊN BENCHMARK 10 HỌC PHẦN (v1 vs raw_nov1_1545 vs v10_canonical)")
    print("=" * 134)
    by_course = {}
    for it in items:
        by_course.setdefault(it["edge"][0], []).append(it)
    for c in sorted(by_course):
        c_items = by_course[c]
        m1 = emr._metrics(c_items, loaded["v1_final_kg_export"])
        mn = emr._metrics(c_items, loaded["raw_nov1_1545_uncurated"])
        m10 = emr._metrics(c_items, loaded["v10_final_kg_export_canonical"])
        print(
            f"  {c} (pool={len(c_items):>2}, gold+={m10['gold_positive']:>2}) | "
            f"v1: TP={m1['tp']:>2} FP={m1['fp']:>2} FN={m1['fn']:>2} P={m1['precision']*100:5.1f}% | "
            f"nov1_raw: TP={mn['tp']:>2} FP={mn['fp']:>2} FN={mn['fn']:>2} P={mn['precision']*100:5.1f}% | "
            f"v10: TP={m10['tp']:>2} FP={m10['fp']:>2} FN={m10['fn']:>2} P={m10['precision']*100:5.1f}%"
        )
    print("-" * 134)
    for rel in RELS:
        sub_items = [it for it in items if it["edge"][2] == rel]
        m1 = emr._metrics(sub_items, loaded["v1_final_kg_export"])
        mn = emr._metrics(sub_items, loaded["raw_nov1_1545_uncurated"])
        m10 = emr._metrics(sub_items, loaded["v10_final_kg_export_canonical"])
        print(
            f"  {rel:<18} (pool={len(sub_items):>2}, gold+={m10['gold_positive']:>2}) | "
            f"v1: {m1['tp']:>2}/{m1['tp']+m1['fp']:>2} P={m1['precision']*100:5.1f}% | "
            f"nov1_raw: {mn['tp']:>2}/{mn['tp']+mn['fp']:>2} P={mn['precision']*100:5.1f}% | "
            f"v10: {m10['tp']:>2}/{m10['tp']+m10['fp']:>2} P={m10['precision']*100:5.1f}%"
        )

    gold_map = {it["edge"]: it["positive"] for it in items}
    fps_v10 = [e for e in sorted(loaded["v10_final_kg_export_canonical"] & bench_pool) if gold_map[e] == 0]
    print(f"\n  Danh sách {len(fps_v10)} False Positives của v10 trên 233 cặp:")
    for c, u, rel in fps_v10:
        print(f"    - {c} | {rel:<18} | {uri2lbl.get(u, u)}")

    print("\n" + "=" * 134)
    print("3. ĐỘ NHẠY NGƯỠNG MIN_CONFIDENCE TRÊN v10 (CHỈ TRÊN BENCHMARK 10 HỌC PHẦN / 233 CẶP)")
    print("=" * 134)
    v10_dir = EXP_DIR / "final_kg_export_canonical"
    for thr in [0.0, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95]:
        preds_thr = emr._read_prediction_edges(v10_dir, min_confidence=thr if thr > 0 else None)
        edges_10c = {e for e in preds_thr if e[0] in bench_courses}
        m = emr._metrics(items, preds_thr)
        lo, hi = m["precision_wilson_95"]
        print(
            f"min_conf={thr:.2f} | All10C={len(edges_10c):>3} | "
            f"TP={m['tp']:>2} FP={m['fp']:>2} FN={m['fn']:>3} TN={m['tn']:>2} | "
            f"P={m['precision']*100:6.2f}% [{lo*100:4.1f}-{hi*100:4.1f}%] | "
            f"R={m['recall']*100:5.2f}% | F1={m['f1']*100:5.2f}%"
        )

    print("\n" + "=" * 134)
    print("4. ĐỘ LỆCH (DRIFT = SYMMETRIC_DIFFERENCE / UNION) CHỈ TÍNH TRÊN 10 HỌC PHẦN BENCHMARK SO VỚI v10")
    print("=" * 134)
    v10 = loaded["v10_final_kg_export_canonical"]
    v10_10c = {e for e in v10 if e[0] in bench_courses}
    v10_pool = v10 & bench_pool
    for name in order:
        other = loaded[name]
        other_10c = {e for e in other if e[0] in bench_courses}
        other_pool = other & bench_pool
        dr_10c = emr._edge_drift(v10_10c, other_10c)
        dr_pool = emr._edge_drift(v10_pool, other_pool)
        print(
            f"v10 vs {name:<31} | "
            f"All10C: {len(v10_10c):>3} vs {len(other_10c):>3} (chung={len(v10_10c & other_10c):>3}, khac={dr_10c['differing_edges']:>3}, Drift={dr_10c['symmetric_difference_over_union']*100:6.2f}%) | "
            f"Pool233: {len(v10_pool):>3} vs {len(other_pool):>3} (chung={len(v10_pool & other_pool):>3}, khac={dr_pool['differing_edges']:>3}, Drift={dr_pool['symmetric_difference_over_union']*100:6.2f}%)"
        )

    print("\n" + "=" * 134)
    print("5. ĐỘ LỆCH TIẾN HÓA LIỀN KỀ TRÊN 10 HỌC PHẦN BENCHMARK (CHỈ CÁC BẢN RAW/UNCURATED SẠCH)")
    print("=" * 134)
    evo_pairs = [
        ("v0_legacy_httt", "v1_final_kg_export"),
        ("v1_final_kg_export", "raw_sep16_uncurated"),
        ("v1_final_kg_export", "raw_nov1_1545_uncurated"),
        ("raw_sep16_uncurated", "raw_nov1_1545_uncurated"),
        ("raw_nov1_1545_uncurated", "v10_final_kg_export_canonical"),
        ("v9_run_20261101T172537_raw", "v10_final_kg_export_canonical"),
        ("v10_final_kg_export_canonical", "live_v10_rerun_uncurated"),
    ]
    for a, b in evo_pairs:
        ea_10c = {e for e in loaded[a] if e[0] in bench_courses}
        eb_10c = {e for e in loaded[b] if e[0] in bench_courses}
        ea_pool = loaded[a] & bench_pool
        eb_pool = loaded[b] & bench_pool
        dr_10c = emr._edge_drift(eb_10c, ea_10c)
        dr_pool = emr._edge_drift(eb_pool, ea_pool)
        print(
            f"{a:<31} -> {b:<31} | "
            f"All10C: {len(ea_10c):>3}->{len(eb_10c):>3} (chung={len(ea_10c & eb_10c):>3}, khac={dr_10c['differing_edges']:>3}, Drift={dr_10c['symmetric_difference_over_union']*100:6.2f}%) | "
            f"Pool233: {len(ea_pool):>3}->{len(eb_pool):>3} (Drift={dr_pool['symmetric_difference_over_union']*100:6.2f}%)"
        )


if __name__ == "__main__":
    main()
