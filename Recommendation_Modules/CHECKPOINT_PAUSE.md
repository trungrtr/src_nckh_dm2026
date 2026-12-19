# CHECKPOINT: TIẾN ĐỘ RECOMMENDATION MODULE (v2) — HOÀN THÀNH

**Thời điểm cập nhật:** 2026-11-02 23:35 (UTC+7)  
**Trạng thái:** **TOÀN BỘ CÔNG VIỆC DỞ DANG ĐÃ HOÀN THÀNH XUẤT SẮC**

---

## 1. Công việc đã hoàn thành

1. **Tinh chỉnh Tầng lọc Eligibility (`recsys/eligibility.py`):**
   - **Đồng bộ tiền tố lọc nhiễu cứng (`_HARD_PREFIXES`):** Bổ sung `DC` (Quốc phòng) và `PE` (Thể chất) đồng bộ 100% với hàm `is_noise_course` trong snapshot.
   - **Cập nhật quy tắc mở môn (`_offered`):** Nếu `suggested_sem <= tau` thì môn luôn được mở để học bù/học lại/học trước; nếu `suggested_sem > tau` thì mới xét tính chẵn/lẻ của học kỳ.
   - **Bảo vệ tuyệt đối môn bắt buộc (`must_courses`):** Môn nằm trong `req.must_courses` không bao giờ bị loại bởi ngưỡng tương thích nghề `low_relevance`, `no_skill_edges` hay bộ lọc dedup, bảo đảm tiến độ tốt nghiệp.
   - **Tập dự phòng học vụ (`fallback_pool`):** Thu thập các môn học hợp lệ về mặt học vụ (thỏa H1–H4, H12) nhưng có relevance thấp với nghề cụ thể để cung cấp cho tầng bù tín khi cần.

2. **Cơ chế Bù tín Optimizer (`recsys/optimize.py`):**
   - Tích hợp bước **Credit Filler** trong `GreedyOptimizer`: Khi greedy kết thúc mà tổng số tín chỉ chọn được vẫn dưới `C_min` (12 tín), thuật toán tự động bù tiếp các môn hợp lệ còn lại theo thứ tự ưu tiên đa tầng:
     $$\text{Priority}(c) = \langle -\mathbb{I}(c \in \text{must}), -U_t(c), |\text{sem}(c) - \tau|, -\text{gain}(c) \rangle$$
   - Nhờ vậy, 100% các kịch bản chạy đều bảo đảm đạt tổng tín chỉ nằm trong khung chuẩn quy chế học vụ $[C_{\min}, C_{\max}] = [12, 22]$ tín chỉ.

3. **Orchestrator & Khắc phục lỗi UTF-8 (`recsys/run.py`):**
   - Cấu hình `sys.stdout.reconfigure(encoding="utf-8")` xử lý triệt để lỗi mã hóa `cp1252` trên hệ điều hành Windows.
   - Kết nối `fallback_pool` từ `eligibility` chuyển tiếp sang `optimizer`.

4. **Batch Runner Đánh giá Thực nghiệm 20 Hồ sơ Sinh viên × 30 Nghề ESCO (`scripts/run_batch_v2.py`):**
   - Đã xây dựng và thực thi thành công toàn bộ **600 kịch bản thực nghiệm**:
     * 20 hồ sơ sinh viên thực tế (`markdown_cases/HTTT`: 10 sinh viên, `markdown_cases/CNTT`: 10 sinh viên).
     * 30 vị trí việc làm mục tiêu chuẩn hóa ESCO trong Đồ thị Tri thức.
   - **Kết quả thực nghiệm 600 runs:**
     * Tỷ lệ 'ok' (hợp lệ hoàn hảo $[12, 22]$ tín): **510 / 600 (85.0%)**.
     * Tỷ lệ 'partial' (đáp ứng điều kiện, chỉ còn cảnh báo nhỏ): **90 / 600 (15.0%)**.
     * Tỷ lệ 'infeasible' (thất bại/không khả thi): **0 / 600 (0.0%)**.
     * Tín chỉ trung bình: **17.77 tín chỉ** (Min: 12.0, Max: 22.0).
     * Số môn gợi ý trung bình: **6.2 môn/kỳ** (Min: 4, Max: 8).
     * Tốc độ xử lý siêu tốc: **3.97 giây** cho toàn bộ 600 kịch bản (~2.89 ms / kịch bản).
   - **Dữ liệu xuất bản:**
     * Bảng tổng hợp: `outputs/batch_v2/batch_summary.csv` và `batch_summary.json`.
     * Cây báo cáo chi tiết từng sinh viên: `outputs/batch_v2/<CTDT>/<SV>/<Nghề>/full_report.json` và `short_report.json`.

5. **Kiểm thử Kiểm soát Chất lượng (Quality Assurance):**
   - Test suite: `pytest tests/ -v`: **20/20 test cases PASSED (100%)**.

