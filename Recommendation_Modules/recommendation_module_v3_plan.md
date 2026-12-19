# Kế hoạch tái cấu trúc Recommendation Module (v2 → v3)

Dự án: EduPathKG (trước đây là EduPathRAG) – gợi ý môn học theo mục tiêu nghề nghiệp dựa trên Knowledge Graph course–skill.

---

## 1. Chẩn đoán v2: các điểm reviewer sẽ tấn công

Về mặt kỹ thuật v2 chạy được. Về mặt học thuật, nó là **một chuỗi heuristic chưa được định nghĩa bài toán, chưa có tối ưu, chưa có đánh giá**.

| Thành phần v2 | Điểm yếu | Hướng sửa |
|---|---|---|
| Cosine(course emb, career emb) + Tier ANCHOR/PILLAR/SUPPORTER/... | Embedding course↔nghề bỏ qua cấu trúc skill của KG, vốn là điểm mạnh nhất của bài. Ngưỡng Tier và trọng số `final_score` tự đặt, không có căn cứ. | Đưa điểm số đi qua skill (mục 2.1). |
| "Knapsack" cho môn tự chọn | Thực chất là greedy theo điểm, không phải knapsack giải đúng, không có đảm bảo tối ưu. | Công thức hóa thành ILP, giải chính xác (mục 2.3). |
| Mutex khóa chuyên ngành | Chưa rõ đây là quy định của CTĐT hay quyết định của hệ thống. Lẫn hai loại này là lỗi thiết kế. | Tách ràng buộc quy chế và ràng buộc chính sách. |
| `resolve_cycles` bẻ vòng lặp | Vòng lặp tiên quyết gần như chắc chắn là lỗi trích xuất KG. Bẻ âm thầm là che lỗi. | Báo cáo như một chỉ số chất lượng KG. |
| Xếp lịch greedy Kahn, xen kẽ cốt lõi/đại cương, load balancing hậu xử lý | Toàn quy tắc thủ công, không giải thích được vì sao tối ưu, không đo được. | Thay bằng CP-SAT, giữ greedy làm baseline (mục 2.3). |
| Output "lý do" dạng template | Không kiểm chứng được. | Giải thích sinh ra từ cấu trúc đồ thị (mục 2.4). |
| Không có evaluation | Điểm chí mạng. | Giao thức đánh giá riêng (mục 3). |

**Vấn đề gốc:** v2 trộn ba bài toán khác nhau nên không thể quy kết cải thiện đến từ đâu: (a) ước lượng mức liên quan, (b) chọn tập môn dưới ràng buộc, (c) xếp thứ tự theo kỳ. Mô hình mới tách rõ ba tầng này.

---

## 2. Mô hình đề xuất: ba tầng tách bạch

### 2.1 Tầng 1 – Gap-aware utility (đóng góp học thuật chính)

- **Cung kỹ năng của môn:** `p(c,k)` là độ tin cậy môn `c` dạy hoặc hỗ trợ skill `k`. Lấy từ cạnh gốc (`p = 1` nếu có nhãn xác thực) và cạnh do CompGCN dự đoán (`p` = xác suất đã hiệu chỉnh). Trọng số theo loại quan hệ: TEACHES > SUPPORTS.
- **Cầu của nghề:** `d(t,k)` lấy từ quan hệ occupation–skill của ESCO (essential > optional), nhân trọng số IDF để các skill chung chung (ví dụ teamwork) không lấn át. Cách này xử lý hub-node ở tầng ranking, nối tiếp lập luận chọn RotatE.
- **Trạng thái kỹ năng của sinh viên:** `s(C,k) = 1 − Π_{c∈C} (1 − p(c,k))` (noisy-OR trên các môn đã **đạt**). Môn rớt đóng góp 0.
- **Hàm coverage:**

  `f(S) = Σ_k d(t,k) · [1 − Π_{c∈S} (1 − p(c,k))]`

- **Utility của môn:** `Δ(c | C) = f(C ∪ {c}) − f(C)`, tức mức đóng góp cận biên vào việc lấp skill gap.

`f` là **monotone submodular**, nên greedy theo `Δ` có đảm bảo xấp xỉ `(1 − 1/e)`. Đồng thời `Δ` tự giảm khi skill đã được phủ, nên tự tránh dư thừa. Đây là cơ sở lý thuyết cho hàm điểm, thay cho Tier thủ công.

Tier có thể giữ để hiển thị nhưng định nghĩa lại từ dữ liệu: ANCHOR là môn phủ skill essential mà ít môn khác phủ được (độ "critical").

### 2.2 Tầng 2 – Eligibility (symbolic, giữ tinh thần v2)

Lọc theo thành viên CTĐT, tiên quyết/học trước, nhóm tự chọn đã đủ tín chỉ → tập `E(C)`.

Với bài toán cốt lõi của paper, đầu ra là **top-K trong `E(C)` xếp theo `Δ(c | C)`**.

### 2.3 Tầng 3 – Lập kế hoạch nhiều kỳ (module mở rộng)

Công thức hóa thành ILP, giải bằng OR-Tools CP-SAT:

- **Biến:** `x(c,τ) ∈ {0,1}` – môn `c` học ở kỳ `τ`.
- **Mục tiêu:** tối đa hóa `Σ_τ γ^τ · (coverage tăng thêm ở kỳ τ)`. Hệ số `γ < 1` đẩy môn quan trọng lên sớm, thay cho luật "xen kẽ" thủ công.
- **Ràng buộc cứng:**
  - tiên quyết: `τ(prereq) < τ(c)`
  - tín chỉ mỗi kỳ nằm trong `[min, max]`
  - đủ tín chỉ từng nhóm
  - cửa sổ `hoc_ky_goi_y`
  - tốt nghiệp đúng hạn
- **Mutex chuyên ngành:** nếu quy chế bắt buộc chọn một hướng thì là ràng buộc cứng với biến chỉ báo; nếu chỉ là ý muốn của hệ thống thì là ràng buộc mềm với hệ số phạt.
- **Quy mô** 108 môn × 8 kỳ rất nhỏ, giải chính xác trong vài giây.

Greedy Kahn của v2 trở thành **baseline**; đo optimality gap so với ILP.

### 2.4 Giải thích theo cấu trúc

Mỗi gợi ý kèm:

- các skill gap mà môn đó lấp được và đóng góp `Δ` của từng skill;
- đường dẫn KG: `course → skill → occupation`, kèm độ tin cậy cạnh.

Cách này kiểm chứng được, không cần LLM sinh lý do, và giữ nguyên quyết định bỏ GraphRAG.

---

## 3. Giao thức đánh giá

### 3.1 Tránh vòng tròn (circularity)

Nếu recommend bằng đồ thị đã dự đoán rồi đo coverage trên chính đồ thị đó thì kết quả vô nghĩa. Giải pháp:

- Dùng **cạnh gốc + cạnh dự đoán** để recommend.
- Đo coverage trên **tập cạnh đã người xác thực** (held-out theo fold).

Cách này còn trả lời câu hỏi chắc chắn bị hỏi: *AUC của link prediction tăng thì chất lượng gợi ý có tăng không?*

### 3.2 Dữ liệu

- Hồ sơ sinh viên mô phỏng: cắt lộ trình chuẩn ở kỳ `k`, rồi nhiễu loạn (rớt môn, bỏ tự chọn).
- 8–10 occupation ESCO thuộc IT/IS.
- Nói rõ trong paper đây là dữ liệu mô phỏng. Nếu có bảng điểm thật (ẩn danh) thì ưu tiên dùng.

### 3.3 Baseline

| Mã | Baseline |
|---|---|
| B1 | Lộ trình chuẩn của CTĐT |
| B2 | Môn có độ phổ biến cao nhất |
| B3 | SBERT cosine course↔occupation |
| B4 | KG chỉ cạnh gốc |
| B5 | v2 hiện tại |
| B6 | Mô hình mới với từng backbone (HeteroSAGE, R-GCN, CompGCN) |

### 3.4 Metric

**Tầng 1 (ranking):**
- Skill-gap coverage@K trên cạnh xác thực
- nDCG so với nhãn chuyên gia (2–3 giảng viên, báo Cohen's κ)
- Hits@K cho curriculum fit
- Hub-bias: Gini của tần suất môn được gợi ý, catalog coverage

**Tầng 3 (planning):**
- Coverage lúc tốt nghiệp
- AUC của đường coverage theo kỳ
- Tỷ lệ vi phạm ràng buộc (phải bằng 0)
- Độ lệch tải giữa các kỳ
- Optimality gap so với greedy v2

### 3.5 Ablation và độ bền

- Bỏ cạnh dự đoán
- Bỏ IDF
- Thay `Δ` cận biên bằng tổng điểm tĩnh
- Bỏ eligibility filter
- Mutex cứng vs mềm vs không mutex
- Đường cong độ bền: xóa hoặc chèn nhiễu x% cạnh dự đoán, xem chất lượng gợi ý suy giảm ra sao

### 3.6 Thống kê

Paired bootstrap hoặc Wilcoxon trên các cặp (sinh viên, nghề); báo khoảng tin cậy và effect size; lặp nhiều seed.

---

## 4. Các giai đoạn thực hiện

| Giai đoạn | Việc làm | Tiêu chí hoàn thành |
|---|---|---|
| 0 | Chuẩn hóa dữ liệu: ma trận `p(c,k)`, `d(t,k)`, đồ thị tiên quyết, quy chế nhóm tự chọn và mutex. Thống kê số vòng lặp tiên quyết phát hiện được. | Ràng buộc quy chế và ràng buộc chính sách nằm ở hai file riêng. |
| 1 | Cài Tầng 1 + 2 và baseline B1–B5. | Bảng kết quả tầng 1 chạy lại được bằng một lệnh. |
| 2 | Ablation, đường cong độ bền, kiểm định thống kê, nhãn chuyên gia. | Đủ bảng cho mục Implementation. |
| 3 | Tầng 3 bằng CP-SAT, so với greedy v2. | Optimality gap và violation rate có số liệu. |
| 4 | Viết lại mục 4.6 (formulation, utility, eligibility, planning); đưa Tầng 3 vào Implementation hoặc Discussion tùy kết quả. | Notation nhất quán với 4.3–4.5. |

---

## 5. Quyết định về phạm vi paper

- **Phương án khuyến nghị:** claim chính là Tầng 1 + 2 (ranking có gap-aware utility); Tầng 3 trình bày như mở rộng có đánh giá nhỏ. Rủi ro thấp, mọi claim đều có bằng chứng.
- **Phương án đầy đủ:** claim cả lộ trình. Chỉ nên chọn nếu hoàn thành đủ giai đoạn 3, nhất là so sánh với greedy và phân tích độ bền. Nếu không, reviewer sẽ hỏi bằng chứng cho phần lộ trình.

## 6. Rủi ro

- Cạnh dự đoán có thể ít cải thiện coverage trên 108 môn. Đây vẫn là kết quả hợp lệ, nên báo cáo thẳng: nó chỉ ra khi nào link prediction thật sự có ích cho gợi ý.
- Dữ liệu sinh viên mô phỏng bị hạn chế về tính đại diện; cần nêu rõ trong mục Threats to Validity (một trường, một CTĐT, ESCO tiếng Anh so với đề cương tiếng Việt).
- ESCO occupation–skill có thể thiên về bối cảnh châu Âu; cần ghi nhận khi diễn giải.
