# HỒ SƠ ĐÁNH GIÁ HỌC THUẬT: LUỒNG TRÍCH XUẤT VÀ ÁNH XẠ ĐỀ CƯƠNG ĐÀO TẠO VÀO ĐỒ THỊ TRI THỨC KỸ NĂNG ESCO
## ACADEMIC EVALUATION DOSSIER: CURRICULUM-TO-ESCO KNOWLEDGE GRAPH PIPELINE
*Tài liệu chuẩn hóa dành cho AI Reviewer / Chuyên gia đánh giá độc lập (Peer Review for NCKH 2026)*

---

> ### 📋 HƯỚNG DẪN DÀNH CHO AI REVIEWER (REVIEWER INSTRUCTIONS)
> Tài liệu này trình bày toàn bộ phương pháp luận, thông số kỹ thuật, cấu trúc Đồ thị Tri thức (KG) và kết quả thực nghiệm của nghiên cứu: **"Xây dựng Đồ thị Tri thức kết nối Chương trình Đào tạo Đại học với Thị trường Lao động thông qua Chuẩn Kỹ năng ESCO"**.
> 
> **Phạm vi nghiên cứu (Scope):** Duy nhất **01 Chương trình Đào tạo trình độ Đại học ngành Hệ thống thông tin (Information Systems - Mã ngành: `7480104`)**.
> 
> **Yêu cầu đối với AI Reviewer:**
> 1. Đánh giá tính chặt chẽ về mặt khoa học của kiến trúc đường ống lai đa tầng (Hybrid Retrieval + RRF + Cross-Encoder + LLM Judge + Ontological Disambiguation).
> 2. Đánh giá phương pháp luận giải quyết **Pooling Bias** bằng quy trình **Depth-$k$ Multi-system Pooling ($k=10$)** và thẩm định mù (Blind Review).
> 3. Thẩm định chất lượng các liên kết trong tập dữ liệu đầu ra, trong phạm vi đánh giá 5 học phần và 30 nghề ESCO đã chọn; không diễn giải là năng lực tổng quát của mô hình trên mọi nghề. Ở lần chạy ngày 23/10/2026, pooled-reference evaluation cho **Precision relaxed 71.08%**, **Recall tương đối 47.20%**, **F1 relaxed 56.73%**; strict edge-level **F1 51.92%**. Khoảng tin cậy cho lần chạy này chưa được tính.
> 4. Chỉ ra các điểm mạnh, hạn chế còn tồn tại và đề xuất hướng tối ưu để hoàn thiện bài báo khoa học.

---

## 1. TỔNG QUAN HỆ THỐNG & ĐẶT VẤN ĐỀ (EXECUTIVE SUMMARY & PROBLEM STATEMENT)

### 1.1. Bối cảnh & Thách thức
Nghiên cứu xây dựng một tập dữ liệu/đồ thị tri thức liên kết bằng chứng trong đề cương học phần với danh mục nghề và kỹ năng ESCO đã chọn cho CTĐT Hệ thống thông tin tại IUH. LLM, truy xuất và xếp hạng là các thành phần hỗ trợ đề xuất và rà soát liên kết; mục tiêu không phải huấn luyện hay tuyên bố một mô hình dự đoán cho mọi nghề. Đánh giá tập trung vào chất lượng các liên kết được tạo trong phạm vi dữ liệu đã xác định.

### 1.2. Đóng góp chính của nghiên cứu (Key Contributions)
1. **Kiến trúc phân tầng chuyên sâu (Layered Architecture):** Kết hợp Cổng Mật độ Miền Zero-shot (Layer 00), trích xuất thực thể bằng LLM (`gemini-3.5-flash-lite`), truy xuất lai (Hybrid Dense-Sparse Retrieval: FAISS MPNet + BM25), hợp nhất thứ hạng **Reciprocal Rank Fusion (RRF $K=60$)**, tái xếp hạng với Cross-Encoder chuyên biệt nghề nghiệp (`UniSkill_Bert`), kiểm định chéo bởi **LLM-as-a-Judge** và Tầng Khử Mâu thuẫn Bản thể học ESCO.
2. **Đồ thị Tri thức Đào tạo đa tầng (Curriculum Knowledge Graph):** Tích hợp toàn diện cấu trúc học vụ (CTĐT $\rightarrow$ Nhóm môn $\rightarrow$ Môn học $\rightarrow$ CLO/Mục tiêu/Bài học) liên kết với mạng lưới kỹ năng nghề nghiệp ESCO (3,158 Nodes và 20,808 Triples trong phạm vi HTTT).
3. **Quy trình tạo tập nhãn tham chiếu:** Pooling nhiều nguồn ứng viên và thẩm định mù giúp giảm phụ thuộc vào đầu ra của riêng một pipeline. Tập tham chiếu và đánh giá vẫn hữu hạn trong phạm vi 5 học phần; chỉ số phản ánh chất lượng liên kết trong mẫu này, không chứng minh khả năng tổng quát sang mọi nghề hoặc CTĐT.

---

## 2. PHẠM VI DỮ LIỆU & KIỂM SOÁT TÍNH ĐỘC LẬP (DATASET & SCOPE CONTROL)

### 2.1. Định danh Chương trình Đào tạo
- **Tên chương trình:** Hệ thống thông tin (Information Systems)
- **Mã ngành đào tạo:** `7480104`
- **Bậc đào tạo:** Đại học chính quy (Bachelor of Science)
- **Phiên bản:** `v1`

### 2.2. Kiểm soát Học phần & Đề cương chi tiết (Curriculum Audit)
- **Tổng số môn học trong khung chương trình HTTT:** **117 học phần** (chia thành **39 nhóm học phần**).
- **Số môn học có đề cương chi tiết trong dữ liệu hợp đồng:** **60 học phần** (đầy đủ 4 hợp đồng JSON: `hoc_phan`, `clo`, `muc_tieu`, `bai_hoc`).
- **Số môn chuyên ngành HTTT chạy qua luồng trích xuất:** **51 học phần** (đã qua Cổng Mật độ Miền Zero-shot Layer 00).
- **Số môn thiếu đề cương chi tiết:** **57 học phần** (chủ yếu là môn tự chọn Thể dục thể thao và Ngoại ngữ 2).
- **Tổng số môn trong toàn CSDL:** **129 học phần** (51 CNTT/HTTT + 77 Đại cương/Ngoại ngữ + 1 ĐMST `AA6040`).

### 2.3. Không gian Thị trường Lao động Mục tiêu (Target ESCO Taxonomy)
- **Nghề nghiệp mục tiêu:** **30 vị trí việc làm IT/HTTT tiêu biểu** (Data Analyst, Business Analyst, Database Administrator, Enterprise Architect, Systems Analyst, Software Engineer, Web Developer,...).
- **Tổng số kỹ năng chuẩn ESCO được sử dụng:** **692 kỹ năng** (gồm 403 `skill/competence` và 289 `knowledge`).
- **Ràng buộc nghề nghiệp yêu cầu kỹ năng:** **2,436 quan hệ** (846 thiết yếu `rel_REQUIRES_ESSENTIAL` + 1,590 tùy chọn `rel_REQUIRES_OPTIONAL`).

---

## 3. CẤU TRÚC ĐỒ THỊ TRI THỨC PHẠM VI CTĐT HTTT (KNOWLEDGE GRAPH TOPOLOGY)

### 3.1. Thống kê Thực thể (Nodes) — Tổng cộng: 3,158 Nodes
* `ChuongTrinhDaoTao`: 1 | `NhomHocPhan`: 39 | `HocPhan`: 117 | `Bai`: 699 | `CLO`: 159 | `MucTieuHocPhan`: 108 | `ConceptTag`: 1,679 | `KyNangESCO`: 326 | `NgheNghiepESCO`: 30.

### 3.2. Thống kê Quan hệ (Edges / Triples) — Tổng cộng: 20,808 Triples
* `rel_HAS_COURSE`: 117 | `rel_BELONGS_TO`: 221 | `rel_HAS_LESSON`: 699 | `rel_HAS_CLO`: 159 | `rel_HAS_OBJECTIVE`: 108 | `rel_TIEN_QUYET`: 40 | `rel_HOC_TRUOC`: 17 | `rel_HAS_CONCEPT`: 2,186 | `rel_EVIDENCE_FOR`: 13,848 | `rel_REQUIRES_ESSENTIAL`: 846 | `rel_REQUIRES_OPTIONAL`: 1,590 | `rel_TEACHES_SKILL`: 366 | `rel_TEACHES_KNOWLEDGE`: 360 | `rel_SUPPORTS_SKILL`: 13 | `rel_SUPPORTS_KNOWLEDGE`: 238.
* **Tổng liên kết Môn – Kỹ năng ESCO chuẩn tắc (`TEACHES` + `SUPPORTS`): 977 quan hệ** (100% không mâu thuẫn).

---

## 4. THIẾT KẾ & KẾT QUẢ ĐÁNH GIÁ TẬP DỮ LIỆU (DATASET OUTPUT EVALUATION)

### 4.1. Mẫu đánh giá chất lượng liên kết
Mẫu đánh giá gồm **5 học phần nòng cốt được chọn trong CTĐT HTTT**, không nhằm đại diện thống kê cho mọi nghề hay chương trình:
`SC6014` *(CSDL)*, `IT6204` *(CNPM)*, `SC6206` *(HQT CSDL)*, `SC6268` *(Phát triển ứng dụng Web)*, `SC6236` *(Kiến trúc doanh nghiệp & HTTT)*.

### 4.2. Tập nhãn tham chiếu và kiểm soát pooling
Nghiên cứu gộp ứng viên từ BM25, Dense MPNet, LLM Mention và pipeline để tạo tập liên kết tham chiếu. Việc pooling nhiều nguồn và đánh giá mù giúp giảm phụ thuộc vào hệ thống sinh ứng viên, nhưng không loại bỏ hoàn toàn thiên lệch pooling hoặc bảo đảm tìm thấy mọi liên kết hợp lệ. Tập 125 liên kết là phạm vi tham chiếu được thẩm định cho 5 học phần, không phải danh mục đầy đủ kỹ năng cho mọi học phần/nghề.

### 4.3. Kết quả Pipeline v2 (phân tích lịch sử)
Các bảng dưới đây giữ lại kết quả của lần phân tích Pipeline v2 trước đó để tham khảo trong so sánh cấu hình; **không phải kết quả của lần chạy mới nhất** và không nên dùng thay cho kết quả đánh giá đầu ra hiện tại.

#### So sánh cấu hình trên mẫu tham chiếu

| Hệ thống Thử nghiệm (System) | Số cặp Dự đoán | True Positives (TP) | False Positives (FP) | False Negatives (FN) | Precision | Recall | F1-Score | 95% Bootstrap CI |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **BM25-only *(Top 10 mỗi môn)*** | 50 | 29 | 21 | 96 | 58.00% | 23.20% | **33.14%** | [25.24%, 39.66%] |
| **Dense-only *(MPNet Top 10 mỗi môn)*** | 50 | 43 | 7 | 82 | 86.00% | 34.40% | **49.14%** | [40.00%, 54.87%] |
| **LLM-only *(Direct Mention Top 10)*** | 50 | 42 | 8 | 83 | 84.00% | 33.60% | **48.00%** | [37.84%, 52.46%] |
| **Base Pipeline *(Cross-Encoder thô, No-Judge)*** | 186 | 105 | 81 | 20 | 56.45% | 84.00% | **67.52%** | [60.73%, 70.35%] |
| **Hệ thống Đề xuất *(Pipeline v2)*** | **124** | **102** | **22** | **23** | **82.26%** | **81.60%** | **81.93%** | **[75.00%, 83.95%]** |
| **Mức độ Vượt trội so với Base Pipeline** | *-62 cặp* | *-3* | *-59 cặp* | *+3* | **+25.81 pp** | *-2.40 pp* | **+14.41 pp** | — |
| **Mức độ Vượt trội so với Dense-only** | *+74 cặp* | *+59* | *+15* | *-59* | *-3.74 pp* | **+47.20 pp** | **+32.79 pp** | — |

### 4.4. Đánh giá Mức độ Cạnh Nghiêm ngặt (Strict Canonical Edge-Level Evaluation)

| Hệ thống Thử nghiệm | Số cạnh Dự đoán | TP [Strict] | FP [Strict] | FN [Strict] | Precision [Strict] | Recall [Strict] | F1-Score [Strict] | 95% Bootstrap CI [Strict] |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **BM25-only** | 50 | 28 | 22 | 97 | 56.00% | 22.40% | **32.00%** | [24.56%, 38.60%] |
| **Dense-only (MPNet)** | 50 | 39 | 11 | 86 | 78.00% | 31.20% | **44.57%** | [37.25%, 51.33%] |
| **LLM-only (Direct Mention)** | 50 | 37 | 13 | 88 | 74.00% | 29.60% | **42.29%** | [34.69%, 48.70%] |
| **Base Pipeline (No-Judge)** | 186 | 97 | 89 | 28 | 52.15% | 77.60% | **62.38%** | [57.30%, 66.98%] |
| **Hệ thống Đề xuất (Pipeline v2)** | **124** | **94** | **30** | **31** | **75.81%** | **75.20%** | **75.50%** | **[70.89%, 80.24%]** |

> *Diễn giải:* Chỉ số relaxed bỏ qua sai khác `TEACHES`/`SUPPORTS`; strict edge-level tính cả loại quan hệ. Đây là hai phép đo chất lượng liên kết khác nhau, không nên chọn một chỉ số chỉ vì nó cao hơn.

### 4.5. Lần chạy hiện tại ngày 23/10/2026
Đánh giá được tính lại từ đầu ra mới của pipeline trên 5 học phần và cùng pooled reference 125 liên kết. Đây là **đánh giá chất lượng đầu ra tập dữ liệu trong phạm vi mẫu**, không phải kiểm định khả năng tổng quát của mô hình. Recall được hiểu là recall tương đối so với pooled reference; pooling hữu hạn có thể bỏ sót liên kết hợp lệ chưa được đưa vào tập tham chiếu. Khoảng tin cậy chưa được tính cho lần chạy này.

| Phép đánh giá | Dự đoán | TP | FP | FN | Precision | Recall tương đối | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Relaxed (course–ESCO label) | 83 | 59 | 24 | 66 | 71.08% | 47.20% | 56.73% |
| Strict (course–relation–ESCO label) | 83 | 54 | 29 | 71 | 65.06% | 43.20% | 51.92% |

| Học phần | Gold tham chiếu | Dự đoán relaxed | TP | FP | FN | Precision | Recall tương đối | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| SC6014 | 23 | 17 | 9 | 8 | 14 | 52.9% | 39.1% | 45.0% |
| IT6204 | 33 | 15 | 12 | 3 | 21 | 80.0% | 36.4% | 50.0% |
| SC6206 | 21 | 14 | 11 | 3 | 10 | 78.6% | 52.4% | 62.9% |
| SC6268 | 30 | 21 | 16 | 5 | 14 | 76.2% | 53.3% | 62.7% |
| SC6236 | 18 | 16 | 11 | 5 | 7 | 68.8% | 61.1% | 64.7% |

Coverage trước LLM Judge là 77/125 (61.60%); đây là giới hạn trên của Recall tương đối với pooled reference trong lần chạy này. Kết quả 56.73% relaxed F1 thấp hơn số Pipeline v2 lịch sử ở trên; khác phiên bản/đầu ra nên không kết luận hiệu quả tăng hoặc giảm nếu chưa đối chiếu cấu hình và dữ liệu cùng điều kiện.

### 4.6. Lần chạy strict mapping trên 10 học phần để chuyên gia đánh giá
Ngày 23/10/2026, toàn bộ pipeline được chạy lại từ bước trích xuất trên 10 học phần ngoài mẫu benchmark 5 học phần ở Mục 4.5. Lần chạy này dùng profile ngưỡng nghiêm ngặt, cache trích xuất riêng cho lượt chạy và LLM Judge đối chiếu từng ứng viên chỉ với evidence được gắn trực tiếp cho ứng viên đó. Đây là **tập đầu ra chờ thẩm định chuyên gia**, không phải kết quả đo Precision/Recall/F1: chưa có nhãn đánh giá độc lập và không dùng gold benchmark để chọn ngưỡng.

Ngưỡng cố định trước khi chạy: kỹ năng PRIMARY/SECONDARY/OPTIONAL/overflow lần lượt 0.92/0.88/0.84/0.80; kiến thức là 0.94/0.90/0.86/0.82. Hard cap tối đa là 8 liên kết mỗi loại cho học phần cơ sở, 10 cho học phần lõi và 12 cho học phần chuyên sâu. LLM Judge yêu cầu quyết định theo đúng ngữ nghĩa skill/knowledge, trích dẫn nguyên văn kèm mã evidence, không suy luận từ điểm retrieval, và không chấp nhận mô tả học phần chung hoặc tiêu đề bài học làm chứng cứ duy nhất. Bằng chứng thiếu, mơ hồ, thiếu trích dẫn hợp lệ hoặc không khớp ứng viên được chuyển sang `REVIEW`, không tự động chấp nhận. Cả 10 bộ hợp đồng có `source_hash` nhất quán giữa 4 tệp; tuy nhiên, mỗi học phần vẫn có cảnh báo thiếu một phần nội dung CLO và tiêu đề bài học tiếng Anh, có thể làm giảm độ phủ chứng cứ và cần được nêu như giới hạn dữ liệu đầu vào.

| Học phần | Gợi ý xuất ra | ACCEPT | REVIEW | REJECT |
|---|---:|---:|---:|---:|
| SC6013 | 20 | 11 | 8 | 1 |
| SC6205 | 16 | 0 | 16 | 0 |
| SC6210 | 18 | 3 | 15 | 0 |
| SC6214 | 14 | 0 | 11 | 3 |
| SC6219 | 21 | 0 | 20 | 1 |
| SC6229 | 20 | 1 | 19 | 0 |
| SC6232 | 24 | 1 | 23 | 0 |
| SC6234 | 24 | 2 | 22 | 0 |
| SC6237 | 24 | 7 | 17 | 0 |
| SC6241 | 20 | 6 | 14 | 0 |
| **Tổng** | **201** | **31** | **165** | **5** |

Số liệu trên mô tả trạng thái sàng lọc tự động, **không phải độ chính xác**. `ACCEPT` chỉ là gợi ý đạt quy tắc tự động; `REVIEW` cần người đánh giá quyết định; `REJECT` là ứng viên bị Judge bác bỏ. Không diễn giải tỷ lệ ACCEPT thành Precision nếu chưa có chuyên gia gán nhãn mù. Mẫu đầy đủ `review_candidates.csv` có 201 dòng evidence, URI ESCO, trạng thái và lý do Judge. Để review nhanh theo bố cục của `review_fp_187.csv`, file `review_dataset.csv` giữ 11 cột quen thuộc: `id`, `verdict`, `course_code`, `course_name`, `relation`, `esco_label`, `matched_concepts`, `esco_description`, `confidence`, `ai_suggestion`, `user_notes`. Các ô `verdict` và `user_notes` để trống cho chuyên gia; `ai_suggestion` là gợi ý máy, không phải nhãn chuẩn. Mỗi dòng CSV tương ứng một liên kết; dùng kèm file đầy đủ nếu cần xem toàn văn evidence.

Tệp chạy và cấu hình tái lập nằm tại `data/03_processed/strict_review_runs/20261023_230238_535789/`: `review_dataset.csv` (bố cục review gọn), `review_candidates.csv` (evidence đầy đủ), `course_manifest.json`, `effective_config.json` và thư mục `pipeline_outputs/` chứa JSON chi tiết theo học phần.

---

## 5. BỘ CÂU HỎI & TIÊU CHÍ ĐÁNH GIÁ DÀNH CHO AI REVIEWER

> **PROMPT GỬI CHO AI REVIEWER:**
> 
> *"Bạn là một chuyên gia phản biện khoa học (Senior Peer Reviewer) của hội nghị quốc tế chuyên ngành NLP và Knowledge Graphs. Hãy đọc kỹ tập hồ sơ học thuật trên và đưa ra bản nhận xét khoa học theo các tiêu chí sau:*
> 1. *Tính hợp lý và khoa học của kiến trúc đường ống phân tầng (Zero-shot Domain Gate + Hybrid Retrieval + RRF + Cross-Encoder + LLM Judge + Ontological Disambiguation).*
> 2. *Độ tin cậy của phương pháp luận giải quyết Pooling Bias bằng Depth-$k=10$ Multi-system Pooling và thẩm định mù.*
> 3. *Đánh giá độ tin cậy của việc tạo tập dữ liệu từ pipeline hỗ trợ bằng LLM và truy xuất: Precision/Recall tương đối trên mẫu 5 học phần, các giới hạn của pooled reference, và việc không suy rộng kết quả thành năng lực của một mô hình cho mọi nghề.*
> 4. *Đóng góp và ý nghĩa thực tiễn của Đồ thị Tri thức Đào tạo ngành Hệ thống thông tin (3,158 Nodes, 20,808 Triples).*
> 5. *Chỉ ra ít nhất 3 điểm mạnh nổi bật và 2 điểm hạn chế cần cải thiện trước khi nộp bài báo khoa học."*
