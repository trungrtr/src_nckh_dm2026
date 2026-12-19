"""run_batch_v2.py — Batch Runner cho Recommendation Module v2.

Chạy trên 20 hồ sơ sinh viên (markdown_cases/HTTT và markdown_cases/CNTT)
kết hợp với 30 nghề mục tiêu ESCO trong Đồ thị Tri thức.

Xuất kết quả chi tiết từng case và file tổng hợp batch_summary.csv.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional

# Ensure UTF-8 output on Windows
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Setup path to import recsys
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

import pandas as pd
from recsys.run import RecommendationPipeline
from recsys.state import load_student_state


def sanitize_filename(name: str) -> str:
    """Loại bỏ ký tự không hợp lệ trong tên thư mục Windows."""
    return re.sub(r'[\\/*?:"<>|]', "_", name).strip()


def run_batch(
    cases_dir: str,
    output_dir: str,
    config_path: Optional[str] = None,
    method: Optional[str] = None,
    override_term: Optional[int] = None,
    max_careers: Optional[int] = None,
) -> None:
    t_start = time.time()
    print("=" * 80)
    print("RECOMMENDATION MODULE V2 — BATCH EVALUATION RUNNER")
    print("=" * 80)

    # 1. Khởi tạo pipeline
    print("\n[1/4] Khởi tạo Recommendation Pipeline v2...")
    pipe = RecommendationPipeline.from_config(config_path) if config_path else RecommendationPipeline.from_config()
    if method:
        pipe.cfg.setdefault("solver", {})["method"] = method

    snap = pipe.snap
    careers = snap.careers
    career_list = list(careers.items())
    if max_careers:
        career_list = career_list[:max_careers]

    print(f"  ✓ Đã nạp KG version: {snap.kg_version}")
    print(f"  ✓ Số môn học trong KG: {len(snap.courses)}")
    print(f"  ✓ Số nghề mục tiêu ESCO: {len(career_list)} / {len(careers)}")

    # 2. Tìm danh sách hồ sơ sinh viên
    print("\n[2/4] Quét hồ sơ sinh viên (Markdown Cases)...")
    cases_path = Path(cases_dir)
    md_files = sorted(list(cases_path.glob("**/*.md")))
    print(f"  ✓ Tìm thấy {len(md_files)} file hồ sơ sinh viên tại: {cases_path}")

    # 3. Chuẩn bị thư mục xuất kết quả
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    summary_records: List[dict] = []
    total_runs = len(md_files) * len(career_list)
    print(f"\n[3/4] Bắt đầu thực thi {total_runs} kịch bản gợi ý ({len(md_files)} sinh viên × {len(career_list)} nghề)...")

    count = 0
    status_counts = {"ok": 0, "partial": 0, "infeasible": 0}

    for f_idx, md_file in enumerate(md_files, 1):
        ctdt_name = md_file.parent.name
        st_state = load_student_state(str(md_file), validate=True)
        sid = st_state.student_id

        # Xác định kỳ gợi ý
        if override_term is not None:
            target_term = override_term
        elif st_state.in_progress:
            # Sinh viên đang có môn học ở kỳ hiện tại -> gợi ý cho kỳ kế tiếp
            target_term = min(st_state.current_semester + 1, 8)
        else:
            target_term = st_state.current_semester

        print(f"\n[{f_idx}/{len(md_files)}] Sinh viên: {sid} ({ctdt_name}) | Kỳ dự phóng: {target_term} | Đã đạt: {len(st_state.completed)} môn | Đang học: {len(st_state.in_progress)} môn")

        for c_uri, c_info in career_list:
            count += 1
            c_name_vi = c_info.get("name_vi", "N/A")
            c_name_en = c_info.get("name_en", "N/A")
            safe_cname = sanitize_filename(c_name_vi)

            t0 = time.time()
            out = pipe.run(str(md_file), career_uri=c_uri, term=target_term)
            elapsed_ms = (time.time() - t0) * 1000.0

            status_counts[out.status] = status_counts.get(out.status, 0) + 1

            # Lưu full_report.json và short_report.json
            student_career_dir = out_path / ctdt_name / sid / safe_cname
            student_career_dir.mkdir(parents=True, exist_ok=True)

            # Full report
            full_report_path = student_career_dir / "full_report.json"
            with open(full_report_path, "w", encoding="utf-8") as f:
                f.write(pipe.to_json(out, indent=2))

            # Short report gọn hơn
            short_report = {
                "student_id": sid,
                "ctdt": ctdt_name,
                "target_term": target_term,
                "career_uri": c_uri,
                "career_name_vi": c_name_vi,
                "career_name_en": c_name_en,
                "status": out.status,
                "total_credits": out.credits.get("total", 0.0),
                "num_courses": len(out.plan),
                "recommended_courses": [
                    {
                        "course_id": item.course_id,
                        "course_name": snap.courses[item.course_id].name_vi if item.course_id in snap.courses else "",
                        "credits": item.credits,
                        "role": item.role,
                        "gain": round(item.gain, 4),
                        "unlock": round(item.unlock, 4),
                    }
                    for item in out.plan
                ],
                "gap_before": out.gap.get("before", 0.0),
                "gap_after": out.gap.get("after", 0.0),
                "infeasible_reasons": out.infeasible_reasons,
                "warnings": out.warnings,
            }
            short_report_path = student_career_dir / "short_report.json"
            with open(short_report_path, "w", encoding="utf-8") as f:
                json.dump(short_report, f, ensure_ascii=False, indent=2)

            # Record for summary CSV
            summary_records.append({
                "student_id": sid,
                "ctdt": ctdt_name,
                "target_term": target_term,
                "career_name_vi": c_name_vi,
                "career_name_en": c_name_en,
                "career_uri": c_uri,
                "status": out.status,
                "total_credits": out.credits.get("total", 0.0),
                "num_courses": len(out.plan),
                "course_codes": ";".join(item.course_id for item in out.plan),
                "gap_before": out.gap.get("before", 0.0),
                "gap_after": out.gap.get("after", 0.0),
                "gap_reduction": round(out.gap.get("before", 0.0) - out.gap.get("after", 0.0), 4),
                "elapsed_ms": round(elapsed_ms, 2),
                "infeasible_count": len(out.infeasible_reasons),
            })

        print(f"  -> Hoàn thành 30 nghề cho sinh viên {sid}. Tiến độ chung: {count}/{total_runs} ({(count/total_runs)*100:.1f}%)")

    # 4. Xuất file tổng hợp batch_summary.csv & JSON
    print("\n[4/4] Xuất báo cáo tổng hợp batch_summary...")
    df_summary = pd.DataFrame(summary_records)
    summary_csv_path = out_path / "batch_summary.csv"
    df_summary.to_csv(summary_csv_path, index=False, encoding="utf-8-sig")

    summary_json_path = out_path / "batch_summary.json"
    with open(summary_json_path, "w", encoding="utf-8") as f:
        json.dump(summary_records, f, ensure_ascii=False, indent=2)

    total_time = time.time() - t_start

    print("\n" + "=" * 80)
    print("HOÀN THÀNH TOÀN BỘ BATCH RUN")
    print("=" * 80)
    print(f"• Tổng số kịch bản đã thực thi: {count} runs")
    print(f"• Tỷ lệ trạng thái:")
    print(f"    - 'ok' (hợp lệ hoàn hảo [12, 22] tín): {status_counts.get('ok', 0)} ({status_counts.get('ok', 0)/count*100:.1f}%)")
    print(f"    - 'partial' (thiếu một phần điều kiện): {status_counts.get('partial', 0)} ({status_counts.get('partial', 0)/count*100:.1f}%)")
    print(f"    - 'infeasible' (không khả thi):         {status_counts.get('infeasible', 0)} ({status_counts.get('infeasible', 0)/count*100:.1f}%)")
    print(f"• Thời gian chạy tổng cộng: {total_time:.2f}s (Trung bình: {(total_time/count)*1000.0:.2f} ms/run)")
    print(f"• Báo cáo tổng hợp đã lưu tại:")
    print(f"    - CSV:  {summary_csv_path}")
    print(f"    - JSON: {summary_json_path}")
    print(f"    - Các thư mục chi tiết tại: {out_path}")
    print("=" * 80)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Chạy batch gợi ý học phần v2 trên 20 hồ sơ sinh viên và 30 nghề ESCO")
    parser.add_argument("--cases-dir", default=str(Path("d:/NCKH_2026/src/markdown_cases")), help="Thư mục chứa 20 hồ sơ markdown sinh viên")
    parser.add_argument("--out-dir", default=str(BASE_DIR / "outputs" / "batch_v2"), help="Thư mục xuất kết quả")
    parser.add_argument("--config", default=str(BASE_DIR / "configs" / "default.yaml"), help="File config default.yaml")
    parser.add_argument("--method", choices=["greedy", "milp"], help="Solver method override")
    parser.add_argument("--term", type=int, help="Cố định học kỳ gợi ý (mặc định: tự động tính kỳ kế tiếp)")
    parser.add_argument("--max-careers", type=int, help="Giới hạn số nghề để test nhanh (mặc định: tất cả 30 nghề)")
    args = parser.parse_args()

    run_batch(
        cases_dir=args.cases_dir,
        output_dir=args.out_dir,
        config_path=args.config,
        method=args.method,
        override_term=args.term,
        max_careers=args.max_careers,
    )
