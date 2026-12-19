import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.metrics import cohen_kappa_score
import sys

# Đảm bảo hiển thị UTF-8 trên console Windows
sys.stdout.reconfigure(encoding='utf-8')

def main():
    run_dir = Path(__file__).resolve().parents[2] / "data" / "03_processed" / "strict_review_runs" / "20261024_204657_036300"
    file_exp1 = run_dir / "review_dataset_expert_1.csv"
    file_exp2 = run_dir / "review_dataset_expert_2.csv"

    if not file_exp1.exists() or not file_exp2.exists():
        print("[!] Không tìm thấy một trong hai file đánh giá của chuyên gia.")
        return

    df1 = pd.read_csv(file_exp1, encoding="utf-8-sig")
    df2 = pd.read_csv(file_exp2, encoding="utf-8-sig")

    col_v = "verdict (1=co, 0=khong)"
    if col_v not in df1.columns or col_v not in df2.columns:
        print(f"[!] Không tìm thấy cột '{col_v}' trong file CSV.")
        return

    # Lấy các hàng đã được cả 2 chuyên gia chấm
    valid_mask = df1[col_v].notna() & df2[col_v].notna()
    sub1 = df1.loc[valid_mask]
    sub2 = df2.loc[valid_mask]

    n_total = len(df1)
    n_evaluated = len(sub1)

    print("=" * 65)
    print("      ĐO LƯỜNG ĐỘ ĐỒNG THUẬN GIỮA 2 CHUYÊN GIA (COHEN'S KAPPA)")
    print("=" * 65)
    print(f"Tổng số mẫu cần đánh giá : {n_total}")
    print(f"Số mẫu cả 2 đã đánh giá : {n_evaluated} / {n_total}")

    if n_evaluated == 0:
        print("\n[i] Hai chuyên gia chưa điền cột verdict. Hãy gửi file cho 2 chuyên gia điền trước khi chạy script này.")
        return

    y1 = sub1[col_v].astype(int).values
    y2 = sub2[col_v].astype(int).values

    # Tính độ đồng thuận trực tiếp (Observed Agreement)
    acc = np.mean(y1 == y2) * 100
    kappa = cohen_kappa_score(y1, y2)

    def interpret_kappa(k):
        if k < 0: return "Poor (Bất đồng thuận)"
        if k <= 0.20: return "Slight (Rất thấp)"
        if k <= 0.40: return "Fair (Tạm được)"
        if k <= 0.60: return "Moderate (Trung bình/Khá)"
        if k <= 0.80: return "Substantial (Đồng thuận cao)"
        return "Almost Perfect (Gần như tuyệt đối)"

    print(f"Tỷ lệ đồng thuận thô (Raw Agreement) : {acc:.2f}%")
    print(f"Hệ số Cohen's Kappa                  : {kappa:.4f}")
    print(f"Mức độ đánh giá                      : {interpret_kappa(kappa)}")

    # Thống kê bất đồng
    disagreements = sub1.loc[y1 != y2].copy()
    disagreements["verdict_exp1"] = sub1.loc[y1 != y2, col_v]
    disagreements["verdict_exp2"] = sub2.loc[y1 != y2, col_v]

    print(f"\nSố lượng mẫu bất đồng (Disagreements): {len(disagreements)}")
    if len(disagreements) > 0:
        conflict_file = run_dir / "expert_disagreements.csv"
        # Bảo toàn thông tin hội chẩn nếu đã có sẵn
        if conflict_file.exists():
            try:
                old_dis = pd.read_csv(conflict_file, encoding="utf-8-sig")
                if "final_verdict" in old_dis.columns and "strict_audit_notes" in old_dis.columns:
                    disagreements = pd.merge(
                        disagreements[["id", "course_code", "relation", "esco_label", "verdict_exp1", "verdict_exp2"]],
                        old_dis[["id", "final_verdict", "strict_audit_notes"]],
                        on="id",
                        how="left"
                    )
            except Exception:
                pass
        cols_to_save = [c for c in ["id", "course_code", "relation", "esco_label", "verdict_exp1", "verdict_exp2", "final_verdict", "strict_audit_notes"] if c in disagreements.columns]
        disagreements[cols_to_save].to_csv(conflict_file, index=False, encoding="utf-8-sig")
        print(f"-> Đã lưu danh sách các mẫu bất đồng ra: {conflict_file.name}")

    print("\n" + "=" * 65)
    print("      ĐỘ ĐỒNG THUẬN CHI TIẾT THEO TỪNG HỌC PHẦN")
    print("=" * 65)
    courses = sub1["course_code"].unique()
    rows = []
    for c in courses:
        mask = (sub1["course_code"] == c).values
        cy1 = y1[mask]
        cy2 = y2[mask]
        c_acc = np.mean(cy1 == cy2) * 100
        try:
            c_k = cohen_kappa_score(cy1, cy2)
        except Exception:
            c_k = np.nan
        rows.append({
            "Mã HP": c,
            "Số mẫu": len(cy1),
            "Đồng thuận": f"{np.sum(cy1 == cy2)}/{len(cy1)}",
            "Agreement (%)": f"{c_acc:.1f}%",
            "Cohen's Kappa": f"{c_k:.4f}" if not np.isnan(c_k) else "N/A",
            "Mức độ": interpret_kappa(c_k) if not np.isnan(c_k) else "N/A"
        })
    print(pd.DataFrame(rows).to_string(index=False))

if __name__ == "__main__":
    main()

