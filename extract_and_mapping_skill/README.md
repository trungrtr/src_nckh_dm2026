# 📂 Cấu trúc dự án: Extract and Mapping Skill (NCKH 2026)

Hệ thống trích xuất tri thức từ Đề cương chi tiết học phần và Ánh xạ Kỹ năng ESCO xây dựng Đồ thị Tri thức Neo4j (CTĐT Hệ thống thông tin - 7480104).

---

## 🗂️ Sơ đồ cấu trúc thư mục (Clean Architecture)

```
extract_and_mapping_skill/
│
├── .env                              # Cấu hình biến môi trường, API keys, kết nối Neo4j
├── .gitignore                         # Quy tắc loại trừ Git
├── README.md                          # Tài liệu hướng dẫn cấu trúc dự án
│
├── config/                            # Cấu hình lược đồ KG và danh mục cột
│   ├── kg_schema.json
│   ├── columns.json
│   └── neo4j.json
│
├── data/                              # Dữ liệu phục vụ đánh giá và trung gian
│   ├── benchmark/                     # ── Dữ liệu nhãn vàng và thẩm định Benchmark ──
│   │   ├── gold_data_local.csv        # Nhãn vàng ban đầu
│   │   ├── gold_data_updated.csv      # Nhãn vàng sau thẩm định hậu kiểm
│   │   ├── gold_data_pooled_125.csv   # Tập 125 nhãn vàng gộp đa hệ thống (Depth-k Pooling)
│   │   ├── blind_review_candidates.csv# 72 ứng viên thẩm định mù
│   │   └── review_fp_187.csv          # Bảng rà soát hậu kiểm 187 FP ban đầu
│   └── 03_processed/                  # Dữ liệu trung gian xử lý của pipeline
│
├── docs/                              # Toàn bộ tài liệu kỹ thuật & báo cáo khoa học
│   ├── reports/                       # ── Báo cáo NCKH & Tài liệu đối soát số liệu ──
│   │   ├── BAO_CAO_TOAN_DIEN_PIPELINE_V2_NCKH.md # Báo cáo toàn diện Pipeline v2
│   │   ├── XAC_NHAN_7_DIEM_CHOT_PIPELINE_NCKH.md # Báo cáo chốt 7 điểm cốt lõi NCKH
│   │   ├── bao_cao_so_lieu_ctdt_httt.md          # Số liệu trích xuất CTĐT HTTT
│   │   ├── AI_REVIEW_EVALUATION_REPORT_HTTT.md   # Báo cáo đánh giá AI Review
│   │   ├── BAO_CAO_KIEN_TRUC_VA_CONG_NGHE.md     # Báo cáo kiến trúc công nghệ
│   │   └── temp_huongdan.txt
│   ├── bao_ai4industry/               # Bản thảo bài báo & tài liệu hội nghị
│   └── ...                            # Các tài liệu kiến trúc, lược đồ KG
│
├── scripts/                           # Các script tiện ích và thực thi hệ thống
│   ├── evaluation/                    # ── Script thực nghiệm, đánh giá & ablation ──
│   │   ├── apply_review_and_eval.py   # Cập nhật nhãn thẩm định & tính chỉ số
│   │   ├── count_gold.py              # Thống kê phân bổ nhãn vàng
│   │   ├── eval_run_v3.py             # Script đánh giá nhanh độ lớp cạnh
│   │   ├── ablation_full.py           # Nghiên cứu triệt tiêu thành phần (Full Pipeline)
│   │   └── ablation_no_llm_judge.py   # Nghiên cứu triệt tiêu không dùng LLM Judge
│   ├── import_httt_kg_to_neo4j.py     # Script nạp đồ thị CTĐT HTTT lên Neo4j Aura
│   └── run_benchmarks_e2e.py          # Chạy benchmark end-to-end cho 5 môn
│
├── src/                               # Mã nguồn chính của luồng trích xuất và ánh xạ
│   ├── contract/                      # Hợp đồng dữ liệu JSON (hoc_phan, clo, muc_tieu, bai_hoc)
│   ├── extract/                       # Tiền xử lý & OCR từ PDF/MHTML
│   ├── extract-translate-data/        # Pipeline bóc tách & dịch thuật dữ liệu
│   ├── transform/                     # Pipeline ánh xạ kỹ năng ESCO (teaches_skill_pipeline_B)
│   └── load/                          # Ingestion vào Neo4j
│
└── v2_upgrades/                       # Các mô-đun nâng cấp của Pipeline v2 (NCKH 2026)
    ├── pillar4_domain_gate.py         # Trụ cột 4: Cổng mật độ miền Zero-shot
    ├── pillar1_esco_hierarchy.py      # Trụ cột 1: Khử mâu thuẫn bản thể học ESCO
    ├── build_pooled_candidates.py     # Xây dựng ứng viên Depth-k Multi-system Pooling
    ├── evaluate_pooled_benchmark.py   # Đánh giá 4 hệ thống + Bootstrap 95% CI trên 125 nhãn vàng
    └── compare_v1_vs_v2.py            # So sánh đối đầu Pipeline v1 vs Pipeline v2
```

---

## 🚀 Hướng dẫn chạy nhanh

1. **Đánh giá Benchmark gộp (Depth-k Pooling Benchmark):**
   ```bash
   python v2_upgrades/evaluate_pooled_benchmark.py
   ```

2. **So sánh Pipeline v1 vs Pipeline v2:**
   ```bash
   python v2_upgrades/compare_v1_vs_v2.py
   ```

3. **Cập nhật thẩm định hậu kiểm:**
   ```bash
   python scripts/evaluation/apply_review_and_eval.py
   ```

4. **Đồng bộ hóa toàn bộ Đồ thị Tri thức lên Neo4j Aura:**
   ```bash
   python scripts/import_httt_kg_to_neo4j.py
   ```

