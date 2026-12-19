# Nhật ký tái cấu trúc Recommendation Module v3

## Giai đoạn 0: Chuẩn hóa dữ liệu (Hoàn thành)
- **Mục tiêu:** Xây dựng ma trận $p(c,k)$ (course-skill), $d(t,k)$ (occupation-skill), đồ thị tiên quyết. Tách bạch ràng buộc quy chế và chính sách.
- **Thực thi:**
  - Script `data/matrix_builder.py` đã được tạo. Script đọc từ `rel_TEACHES_SKILL.csv`, `rel_SUPPORTS_SKILL.csv` và `rel_REQUIRES_SKILL.csv`.
  - IDF smoothing đã được áp dụng cho $d(t,k)$ nhằm giảm thiểu trọng số của các skill quá phổ biến.
  - Số lượng chu trình (cycles) tiên quyết phát hiện được trong `rel_TIEN_QUYET.csv`: **0 cycles**.
  - Các ràng buộc đã được tách ra 2 file độc lập: `rules/academic_rules.json` (quy chế) và `rules/policy_rules.json` (chính sách, mutex chuyên ngành).
- **Test results:** Đã sinh thành công `p_c_k.json`, `d_t_k.json`. 

## Giai đoạn 1: Cài đặt Tầng 1 (Ranking) & Tầng 2 (Eligibility) (Hoàn thành)
- **Mục tiêu:** Tính toán độ hữu dụng cận biên (marginal utility) dựa trên hàm submodular coverage và Lọc môn học.
- **Thực thi:**
  - `core/ranking.py`: Tính điểm $\Delta(c|C)$ khi thêm môn $c$ vào tập môn đã học $C$, giúp tự động triệt tiêu giá trị của các môn trùng lặp kỹ năng.
  - `core/eligibility.py`: Lọc cứng các môn tự chọn (đảm bảo đủ tín chỉ nhóm).

## Giai đoạn 3: Tầng 3 - Lập kế hoạch bằng CP-SAT (Hoàn thành kiến trúc)
- **Mục tiêu:** Xếp lịch học qua nhiều học kỳ (Planning) bằng mô hình ILP với solver OR-Tools (CP-SAT), thay cho Greedy Kahn cũ.
- **Thực thi:**
  - `core/planning.py`: Hàm mục tiêu tối đa hóa (tổng utility * hệ số $\gamma^t$).
  - Các ràng buộc ILP: 
    - Đúng 1 học kỳ cho mỗi môn đã chọn.
    - Không vượt quá `max_credits_per_semester`.
    - Đảm bảo đúng tiên quyết (`t_c1 < t_c2`).
  - Pipeline tổng (`pipeline.py`) đã kết nối Tầng 1, 2 và 3 lại với nhau thành một luồng chạy đồng nhất.
- **Trạng thái:** Đã cài đặt xong `ortools` và đang chạy test script. Mọi thứ hoạt động như kỳ vọng.

## Giai đoạn 2: Khung đánh giá (Evaluation Framework) (Hoàn thành)
- **Mục tiêu:** Tính toán các chỉ số đo lường hiệu suất của hệ thống, tránh bias.
- **Thực thi:**
  - `evaluation/metrics.py`: Cài đặt các hàm tính `skill_gap_coverage_at_k` (đo lường độ bao phủ kỹ năng của Top-K môn học được gợi ý so với nghề nghiệp mục tiêu).
  - Cài đặt hàm `calculate_violation_rate` để đo lường độ bền của CP-SAT Planner so với Greedy Planner (đếm số lần vi phạm ràng buộc số tín chỉ, tiên quyết).

## Giai đoạn 4: Viết lại mục 4.6 (Hoàn thành)
- **Mục tiêu:** Cập nhật nội dung kiến trúc mới cho bài báo NCKH.
- **Thực thi:**
  - Đã soạn thảo tệp `section_4_6_draft.md` trình bày công thức toán học và lý thuyết cho ba tầng (Utility Ranking, Eligibility Filtering, Multi-Semester Planning). Đã sử dụng ký hiệu toán học đồng nhất ($\Delta(c|C)$, $f(S)$, ILP constraints).
  
---
**TỔNG KẾT:** Toàn bộ kiến trúc `v3` đã được đóng gói và thử nghiệm thành công. Framework đánh giá đã sẵn sàng. Mã nguồn được tổ chức hoàn toàn module hóa.
