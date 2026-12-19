# Báo cáo Kiến trúc Tổng thể Hệ thống Recommender System (End-to-End)

Hệ thống Gợi ý Lộ trình Học tập (Learning Path Recommender System) là một tổ hợp các module phức tạp, lai ghép giữa AI, Đồ thị Tri thức (Knowledge Graph) và Thuật toán Tối ưu hóa (Optimization Algorithms). Hệ thống được chia thành 3 giai đoạn (Phases) chạy liên tiếp nối tiếp nhau.

---

## GIAI ĐOẠN 1: XÂY DỰNG ĐỒ THỊ TRI THỨC (Knowledge Graph)
*Thư mục phụ trách: `pipeline-data`*

Nhiệm vụ của giai đoạn này là số hóa và kết nối 2 thế giới: **Chương trình đào tạo (Đại học)** và **Chuẩn nghề nghiệp (ESCO - Châu Âu)**.

1. **Chuẩn hóa Dữ liệu (ETL Pipeline):**
   - Dữ liệu Chương trình đào tạo (CTĐT - 7480104) gồm Môn học, Nhóm môn học, số tín chỉ, môn tiên quyết, môn song hành được làm sạch và chuẩn hóa.
   - Dữ liệu Nghề nghiệp (ESCO) được tải về, lọc ra 30 nghề thuộc khối ngành CNTT (Data Engineer, AI Engineer, Web Developer...) cùng các kỹ năng (Skills) Thiết yếu (Essential) và Bổ trợ (Optional) tương ứng.
2. **Khai phá Kỹ năng bằng AI (Skill Extraction):**
   - Sử dụng Mô hình ngôn ngữ (LLM) để đọc đề cương chi tiết (Syllabus) của từng môn học (ví dụ: Vật lý đại cương) và tự động map chúng với các "Node kỹ năng" trên từ điển ESCO (ví dụ: *use data processing techniques*).
3. **Đóng gói Graph:**
   - Toàn bộ Môn học, Nghề nghiệp, Kỹ năng được lưu dưới dạng các Node và Cạnh (Relations: `TEACHES_SKILL`, `REQUIRES_SKILL`) xuất ra các file CSV để chuẩn bị đưa vào Graph Database hoặc huấn luyện mạng Neural.

---

## GIAI ĐOẠN 2: CHẤM ĐIỂM AI VỚI KIẾN TRÚC IWSPS (Embedding Module)
*Thư mục phụ trách: `embedding_module`*

Đây là "bộ脑 AI" của hệ thống, chịu trách nhiệm trả lời câu hỏi: *Môn học A có mức độ phù hợp bao nhiêu điểm (0-100) đối với Nghề nghiệp B?*

Hệ thống sử dụng thuật toán **IWSPS (Importance-Weighted Semantic Path Scoring)** do chúng ta thiết kế riêng, pha trộn giữa Đồ thị và Vector Ngữ nghĩa theo tỉ lệ (75% - 25%):

1. **Path Score (Trọng số đường đi trên Graph - 75%):**
   - Tìm tất cả các đường đi từ Môn học -> Kỹ năng -> Nghề nghiệp.
   - Trọng số được tính nhân dồn: Nếu môn học dạy kỹ năng trực tiếp (`TEACHES_SKILL` = 1.0), và kỹ năng đó là bắt buộc cho nghề (`Essential` = 1.0), đường đi đó đạt điểm tối đa. 
   - Tổng điểm các đường đi được Normalize (chuẩn hóa logarit) để tránh việc một số môn quá phình to.
2. **Embed Score (Điểm tương đồng Vector - 25%):**
   - Sử dụng Sentence-BERT để biến văn bản mô tả môn học và mô tả nghề nghiệp thành các Vector đa chiều.
   - Tính Cosine Similarity giữa 2 Vector. Tuy nhiên, để chống hiện tượng "Hubness" (các môn đại cương như Thể dục, Triết thường dính tới mọi nghề vì từ ngữ chung chung), hệ thống dùng cơ chế **CSLS (Cross-Domain Similarity Local Scaling) với K=2** để phạt (penalty) và làm chìm các môn nhiễu này xuống.
3. **Contract API:** 
   - Đóng gói toàn bộ module thành class `CareerScorer`. Recommender Module chỉ cần gọi `scorer.get_career_scores(job_uri)` là sẽ lấy được ma trận điểm của toàn bộ môn học.

---

## GIAI ĐOẠN 3: TỐI ƯU HÓA VÀ LẬP LỊCH (Recommender Module)
*Thư mục phụ trách: `recommender_module`*

Nhận bảng điểm AI từ Giai đoạn 2, module này đóng vai trò như một chuyên gia tư vấn giáo dục, lắp ráp các môn học thành Lộ trình 8 học kỳ thực tế.

### Bước 3.1: Lọc hợp lệ (Filters)
- Sử dụng thuật toán đồ thị có hướng (DAG) để tìm ra các môn học **Hợp lệ (Eligible)** ở thời điểm hiện tại (đã qua môn tiên quyết, chưa từng học).

### Bước 3.2: Bài toán cái túi (Greedy Knapsack Selection)
- Các môn Bắt buộc (BAT_BUOC) luôn được nhặt trước.
- Với nhóm môn Tự chọn (TU_CHON), hệ thống sắp xếp các môn theo Điểm AI từ cao xuống thấp và "nhặt" dần cho đến khi **vừa đủ số tín chỉ yêu cầu** của Nhóm môn đó (Tree-based Constraint). Các môn dư thừa lập tức bị loại.
- **Xung đột nhánh (Mutual Exclusivity):** Tự động phát hiện và khóa cứng các nhánh xung đột. Ví dụ sinh viên chỉ được chọn 1 trong 4 track Ngoại ngữ (Anh, Pháp, Đức, Trung), khi đã chọn Tiếng Trung 1, hệ thống cấm nhặt Tiếng Pháp.

### Bước 3.3: Lập lịch Thông minh (Semantic Bin-packing & Topological Sort)
Thay vì nhét ngẫu nhiên môn học vào các kỳ, hệ thống mô phỏng y hệt phòng đào tạo:
- **Xử lý Tiên quyết (Topological Sort):** Lập cây DAG tiên quyết. Nếu môn A là tiên quyết của B, môn B bắt buộc phải nằm ở học kỳ (Semester) lớn hơn môn A ít nhất 1 đơn vị `max(prereq_sems) + 1`.
- **Ghim môn Song hành:** Các môn yêu cầu học cùng lúc được hệ thống tự động ghim (Pin) lại vào chung 1 học kỳ.
- **Phân bổ tải trọng (Load Balancing):**
  - Môn Giáo dục Thể chất và Ngoại ngữ: Khống chế Rải đều mỗi học kỳ đúng 1 môn (để sinh viên không bị quá tải).
  - Môn Giáo dục Quốc phòng: Khống chế Dồn cục toàn bộ vào 1 học kỳ duy nhất (Vì sinh viên phải đi học tập trung 1 tháng).
  - Trần tín chỉ: Đảm bảo không học kỳ nào vượt quá mức chịu đựng (VD: 22 tín/kỳ).

### Bước 3.4: Trí tuệ nhân tạo giải thích được (Explainable AI - XAI)
- Sau khi có lộ trình, hệ thống duyệt qua từng môn học để tạo ra chuỗi giải thích (`ly_do`) thân thiện cho sinh viên.
- Môn học được chia thành các Tier (Nền tảng, Trung gian, Chuyên sâu) dựa vào ngưỡng điểm Career Score và logic để giải thích tại sao sinh viên cần học môn này cho nghề nghiệp tương lai.
- Các môn đại cương/thể chất được tự động ẩn điểm AI và gán nhãn: *"Môn học khối kiến thức chung/đại cương bắt buộc theo chuẩn CTĐT"*.

---

## KẾT LUẬN
Toàn bộ hệ thống là một đường ống **Hybrid (Lai ghép) hoàn hảo**: 
- Nếu chỉ có AI (Embedding), chúng ta sẽ có một mớ môn học lộn xộn không thể đăng ký vì vi phạm tiên quyết.
- Nếu chỉ có Rule-based (Knapsack), lộ trình sinh ra sẽ cứng nhắc và không cá nhân hóa theo từng nghề nghiệp.
- Việc kết hợp Knowledge Graph + Vector Embedding + Topological Sort + Knapsack Constraint giúp tạo ra một Lộ trình vừa **xuất sắc về mặt chuyên môn** (AI) vừa **chuẩn chỉnh 100% về mặt pháp lý/quy chế đào tạo đại học** (Rules).
