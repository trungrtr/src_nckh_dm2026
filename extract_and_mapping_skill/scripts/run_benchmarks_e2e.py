import sys
from pathlib import Path
import logging
from datetime import datetime
from collections import Counter

sys.stdout.reconfigure(encoding='utf-8')
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")

# Add teachingskill pipeline src
pipeline_src = Path(r"d:\NCKH_2026\src\extract_and_mapping_skill\src\transform\esco-skill-mapping\src")
if str(pipeline_src) not in sys.path:
    sys.path.insert(0, str(pipeline_src))

from dotenv import load_dotenv
load_dotenv(Path(r"d:\NCKH_2026\src\extract_and_mapping_skill\.env"))

from teaches_skill_pipeline_B.configs.pipeline_config import PipelineConfig
from teaches_skill_pipeline_B.pipeline import TeachesSkillPipeline

def run_benchmarks():
    config = PipelineConfig()
    
    # Input contract directory
    config.contract_dir = r"d:\NCKH_2026\src\extract_and_mapping_skill\src\contract"
    
    # Output directories
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    out_dir = Path(r"d:\NCKH_2026\src\extract_and_mapping_skill\data\03_processed\benchmark_runs") / run_id
    config.output.output_dir = str(out_dir)
    
    # Pre-built indexes
    config.retrieval.faiss_index_path = r"d:\NCKH_2026\src\pipeline-data\data\02_intermediate\esco_filtered\v1\faiss\esco_full.index"
    config.retrieval.faiss_metadata_path = r"d:\NCKH_2026\src\pipeline-data\data\02_intermediate\esco_filtered\v1\faiss\esco_metadata.json"
    config.retrieval.bm25_index_path = r"d:\NCKH_2026\src\pipeline-data\data\02_intermediate\esco_filtered\v1\bm25\bm25_corpus.pkl"
    
    # [v3.1] Tăng K retrieval
    config.retrieval.top_k = 100
    config.retrieval.top_k_per_channel = 150  # fusion pool lớn hơn
    config.retrieval.per_concept_retrieval = True  # bật per-concept retrieval
    
    # [v3.1] Tăng rerank top-K
    config.rerank.rerank_top_k = 100
    
    pipeline = TeachesSkillPipeline(config)
    
    benchmark_courses = ["SC6014", "IT6204", "SC6206", "SC6268", "SC6236"]
    
    print("=" * 65)
    print("      RUNNING FIVE-COURSE DEVELOPMENT CHECK v3.1")
    print("      [K=100 per-channel | Per-Concept Retrieval ON | Rerank@100]")
    print("      Results are exploratory; this benchmark has already been inspected.")
    print(f"      Run ID: {run_id}")
    print("=" * 65)
    
    total_records = {}
    for code in benchmark_courses:
        print(f"\n>>> Running Course: {code}")
        recs = pipeline.run_course(code)
        total_records[code] = len(recs)
        print(f">>> Course {code} FINISHED: {len(recs)} records")
        
    print("\n" + "=" * 65)
    print("BENCHMARK EXECUTION SUMMARY:")
    for code, count in total_records.items():
        print(f"  - {code}: {count} records")
    print("=" * 65)

    # Evaluate against gold benchmark
    import json
    import pandas as pd
    bench_gold_path = Path(r"d:\NCKH_2026\src\extract_and_mapping_skill\data\benchmark\gold_data_pooled_125.csv")
    if not bench_gold_path.exists():
        raise FileNotFoundError(f"Fixed pooled benchmark is missing: {bench_gold_path}")
    df_g = pd.read_csv(bench_gold_path)
    gold_s = {
        (str(course).strip(), str(relation).strip(), str(label).strip())
        for course, relation, label in zip(df_g['course_code'], df_g['relation'], df_g['esco_label'])
    }
    gold_r = {(course, label) for course, _, label in gold_s}

    pred_accepted_strict = set()
    pred_accepted_relaxed = set()
    judge_candidates_relaxed = set()
    decision_counts = Counter()

    for c in benchmark_courses:
        p = out_dir / c / '_summary.json'
        if not p.exists():
            raise FileNotFoundError(f"Pipeline did not produce a fresh summary for {c}: {p}")
        data = json.loads(p.read_text(encoding='utf-8'))
        for it in data.get('skills', []):
            lbl = str(it['preferred_label']).strip()
            rel = 'TEACHES_SKILL' if it.get('tier', 'PRIMARY') == 'PRIMARY' else 'SUPPORTS_SKILL'
            judge_candidates_relaxed.add((c, lbl))
            decision_counts[it.get('decision_status', 'UNKNOWN')] += 1
            if it.get('decision_status') == 'ACCEPT':
                pred_accepted_strict.add((c, rel, lbl))
                pred_accepted_relaxed.add((c, lbl))
        for it in data.get('knowledges', []):
            lbl = str(it['preferred_label']).strip()
            rel = 'TEACHES_KNOWLEDGE' if it.get('tier', 'PRIMARY') == 'PRIMARY' else 'SUPPORTS_KNOWLEDGE'
            judge_candidates_relaxed.add((c, lbl))
            decision_counts[it.get('decision_status', 'UNKNOWN')] += 1
            if it.get('decision_status') == 'ACCEPT':
                pred_accepted_strict.add((c, rel, lbl))
                pred_accepted_relaxed.add((c, lbl))

    tp_r = len(pred_accepted_relaxed & gold_r)
    fp_r = len(pred_accepted_relaxed - gold_r)
    fn_r = len(gold_r - pred_accepted_relaxed)
    P_r = tp_r / (tp_r + fp_r) if tp_r + fp_r else 0
    R_r = tp_r / (tp_r + fn_r) if tp_r + fn_r else 0
    F1_r = 2 * P_r * R_r / (P_r + R_r) if P_r + R_r else 0

    tp_s = len(pred_accepted_strict & gold_s)
    fp_s = len(pred_accepted_strict - gold_s)
    fn_s = len(gold_s - pred_accepted_strict)
    P_s = tp_s / (tp_s + fp_s) if tp_s + fp_s else 0
    R_s = tp_s / (tp_s + fn_s) if tp_s + fn_s else 0
    F1_s = 2 * P_s * R_s / (P_s + R_s) if P_s + R_s else 0

    tp_candidates = len(judge_candidates_relaxed & gold_r)
    candidate_coverage = tp_candidates / len(gold_r) if gold_r else 0

    print("\n" + "=" * 65)
    print("          FIXED POOLED GOLD DEVELOPMENT CHECK (v3.1)")
    print("          Post-hoc gold is excluded from benchmark scoring")
    print("=" * 65)
    print(f"Run output: {out_dir}")
    print(
        "Candidates reaching LLM Judge: "
        f"TP={tp_candidates}/{len(gold_r)} ({candidate_coverage*100:.2f}% coverage)"
    )
    print(f"LLM decisions: {dict(decision_counts)}")
    print(f"RELAXED (Skill): P={P_r*100:.2f}% | R={R_r*100:.2f}% | F1={F1_r*100:.2f}% (TP={tp_r}, FP={fp_r}, FN={fn_r})")
    print(f"STRICT (Edge):   P={P_s*100:.2f}% | R={R_s*100:.2f}% | F1={F1_s*100:.2f}% (TP={tp_s}, FP={fp_s}, FN={fn_s})")
    print("-" * 65)
    for c in benchmark_courses:
        cg = {s for (course, s) in gold_r if course == c}
        cp = {s for (course, s) in pred_accepted_relaxed if course == c}
        tp = len(cp & cg); fp = len(cp - cg); fn = len(cg - cp)
        p = tp / len(cp) if cp else 0; r = tp / len(cg) if cg else 0
        f1 = 2*p*r/(p+r) if p+r else 0
        print(f"  {c}: Gold={len(cg):2d} | Pred={len(cp):2d} | TP={tp:2d} FP={fp:2d} FN={fn:2d} | P={p*100:5.1f}% R={r*100:5.1f}% F1={f1*100:5.1f}%")
    print("=" * 65)


if __name__ == "__main__":
    run_benchmarks()
