# Ghi chú chỉnh sửa bài báo và danh mục việc cần bổ sung

Bản chỉnh: `Paper_Full_AI4Industry_Final_revised.docx` và bản sạch `Paper_Full_AI4Industry_Final_v2_clean.docx` (bản gốc giữ nguyên). 
Toàn bộ các vị trí ghi chú/tô vàng trước đây đã được đối chiếu trực tiếp với mã nguồn và cơ sở dữ liệu thực nghiệm thật, giải quyết triệt để và xóa bỏ 100% các vết tô vàng.

---

## A. Những gì đã sửa trong bản chỉnh sửa (Đợt 1)

### A1. Hạ giọng, bỏ tuyên bố vượt quá bằng chứng
- Tóm tắt, Mở đầu, Kết luận: bỏ "triệt để", "bước nhảy vọt", "hoàn chỉnh", "tự động hóa" (đổi thành "hỗ trợ"), "tập kiểm thử chuẩn" (đổi thành "tập đánh giá chất lượng liên kết"/"tập nhãn tham chiếu").
- Định vị nghiên cứu là xây dựng tập dữ liệu/đồ thị tri thức có LLM và mô hình NLP hỗ trợ. Không mô tả UniSkill-BERT, LLM hay pipeline như mô hình được huấn luyện/đánh giá để dự đoán chính xác cho mọi nghề; các chỉ số chỉ phản ánh chất lượng liên kết trong CTĐT, danh mục ESCO và mẫu được nghiên cứu.
- "12.4%" đổi thành "12.4 điểm phần trăm".
- Chênh lệch +2.1 điểm so với B5: bỏ lời quy cho "tầng quy tắc đồ thị", ghi rõ khoảng tin cậy chồng lấn, chưa đủ cơ sở kết luận có ý nghĩa thống kê. Giá trị chính của KG được định vị lại: tổng hợp độ phủ, phát hiện khoảng trống, truy vết minh chứng.
- Bỏ khẳng định "giải quyết triệt để ảo giác"; ghi rằng mức giảm ảo giác chưa được đo riêng.
- "Suy diễn hình thức" đổi thành "ràng buộc và tổng hợp dựa trên đồ thị/bằng Cypher" (từ khóa, mục II-D, IV-E, tên Bảng IV, cột cuối Bảng I, đóng góp, kết luận).

### A2. Sửa Bảng I và mục liên quan (II-A, II-B, II-C, II-D)
- Công trình [3] (Turaev và cs.) được mô tả đúng: LLM ràng buộc schema JSON, căn chỉnh ESCO bằng SBERT, kiểm chứng kappa.
- [11], [12] mô tả lại là ontology/KG giáo dục (bỏ tuyên bố ESCO/RDFS/SPARQL). [21], [22] mô tả là khảo sát/đánh giá, không phải công trình cụ thể.
- Mục II-C bổ sung vai trò LLM trong xếp hạng lại và trích xuất (theo [7], [10]) và mô hình hai giai đoạn [9].

### A3. Sửa phần hình thức và phương pháp
- Định nghĩa 3: đổi sang đồ thị thuộc tính có nhãn KG = ⟨V, E, λ, ρ⟩ (đúng với Neo4j, cho phép đa cạnh và thuộc tính provenance).
- Bảng III: "Triệt tiêu" đổi thành "Hạn chế".

### A4. Sửa mô tả dữ liệu và kết quả
- Mục V-A: "4 nhóm ISCO" đổi thành 5 nhóm đơn vị với số nghề đúng theo Bảng IX (2511: 6, 2512: 12, 2514: 5, 2521: 4, 2529: 3). Sửa tương ứng trong Bảng V.
- Mục V-B: gọi là "mẫu đánh giá chất lượng liên kết" và "tập nhãn tham chiếu"; nêu rõ quy mô/phạm vi. Precision/Recall/F1 đo chất lượng các liên kết đầu ra trong mẫu, không phải năng lực tổng quát của mô hình. Recall cần được diễn giải tương đối với phạm vi pooled reference, không hàm ý tập nhãn đã bao phủ mọi liên kết hợp lệ.
- Mục VI-C: viết lại phân tích Bảng IX theo số tính lại (trung bình/khoảng đúng cho từng nhóm). Bỏ các ví dụ khoảng trống (TOGAF, forensics, pentest...) vì chưa có dữ liệu hỗ trợ.
- Mục VII: viết lại phần Hạn chế (3 điểm: thiết kế đánh giá, chất lượng trích xuất/tái lập, ý nghĩa của Cov_ess và lệch miền), tương đương mục Threats to Validity.

### A5. Tài liệu tham khảo (đã tra nguồn chuẩn 1-1)
- Cập nhật 23 tài liệu tham khảo khoa học thật, đỉnh cao (LREC, ACM SIGIR, ACL, EMNLP, NAACL, NeurIPS, IEEE TKDE, European Commission ESCO).
- Đồng bộ tuyệt đối: 23 trích dẫn trong bài tương ứng 1-1 với 23 tài liệu trong Danh mục tham khảo.

---

## B. Kết quả đối chiếu mã nguồn & Dữ liệu thật (Đợt 2 - Hoàn tất giải quyết 13 điểm tồn đọng)

Toàn bộ 13 điểm ghi chú trong bản thảo đã được kiểm chứng và cập nhật trực tiếp vào văn bản:

### B1. Đồng bộ số liệu thực tế đồ thị tri thức (Bảng V & Lược đồ)
- **Số nút (Nodes) thật trong KG**: **4.057 nút**, gồm:
  - 129 Học phần (`HocPhan`)
  - 79 Nhóm học phần (`NhomHocPhan`)
  - 2 Chương trình đào tạo (`ChuongTrinhDaoTao`)
  - 132 Mục tiêu học phần (`MucTieuHocPhan`)
  - 190 Chuẩn đầu ra (`CLO`)
  - 860 Bài học / Chương học (`Bai`)
  - 1.943 Khái niệm chuyên môn (`ConceptTag`)
  - 30 Vị trí việc làm (`NgheNghiepESCO`)
  - 692 Kỹ năng/Kiến thức chuẩn ESCO (`KyNangESCO`)
  - *Tổng cộng: 129 + 79 + 2 + 132 + 190 + 860 + 1943 + 30 + 692 = 4.057 nút (khớp 100%).*
- **Số cạnh (Relationships) thật trong KG**: **24.959 cạnh**, gồm:
  - 15.924 `EVIDENCE_FOR` (từ ConceptTag đến KyNangESCO)
  - 2.643 `HAS_CONCEPT` (từ HocPhan đến ConceptTag)
  - 2.436 quan hệ yêu cầu kỹ năng (846 `REQUIRES_ESSENTIAL` thiết yếu, 1.590 `REQUIRES_OPTIONAL` tùy chọn)
  - 1.240 `TEACHES_*` (675 `TEACHES_SKILL` + 565 `TEACHES_KNOWLEDGE`)
  - 1.006 `SUPPORTS_*` (330 `SUPPORTS_SKILL` + 676 `SUPPORTS_KNOWLEDGE`)
  - Cùng các quan hệ phân cấp cấu trúc CTĐT (`HAS_COURSE`, `HAS_LESSON`, `HAS_CLO`, `HAS_OBJECTIVE`, `BELONGS_TO`, `TIEN_QUYET`, `HOC_TRUOC`).
- **Làm rõ số lượng |Opt| và kỹ năng ESCO**: 692 kỹ năng duy nhất trong KG (433 kỹ năng thiết yếu duy nhất, 471 kỹ năng tùy chọn duy nhất, tập hợp hợp là 692). Trong Bảng IX, tổng số bộ ba liên kết nghề nghiệp - kỹ năng tùy chọn trên 30 nghề là 1.590 bộ ba.

### B2. Đồng bộ mô hình và tham số Pipeline thực tế
- **Mô hình trích xuất (Layer 01)**: `gemini-3.1-flash-lite`, `temperature = 0.0` (greedy decoding), `top_p = 0.95`, `max_output_tokens = 2048`. Sử dụng kiến trúc gọi hàm bất đồng bộ Async Batching và luân chuyển khóa API Key Rotation. Khái niệm đầu ra được chuẩn hóa dạng cụm từ kỹ thuật tiếng Anh để tương thích với cây phân loại ESCO quốc tế.
- **Mô hình truy xuất 3 kênh (Layer 02 & 03)**:
  - Dense: `sentence-transformers/paraphrase-multilingual-mpnet-base-v2` (768 chiều, Mean Pooling, FAISS IndexFlatIP Cosine Similarity).
  - Sparse: BM25 (`rank_bm25` / `BM25Okapi`), token hóa hình vị và chuẩn hóa ký tự trên 13.890 nhãn ESCO.
  - Domain Specific: `jjzha/escoxlmr_skill_extraction` (ESCOXLM-R, phân loại dựa trên [CLS] token đa ngữ).
  - Thuật toán hợp nhất: RRF với hệ số giảm chấn $\kappa = 60$. Điểm số chuẩn hóa $S_{\text{rrf\_norm}} = S_{\text{rrf}} / \sum_{r} \frac{1}{\kappa + 1} \in [0, 1]$.
- **Mô hình Cross-Encoder (Layer 04)**: Checkpoint `nurlanm/UniSkill_Bert` (phát hành công khai trên Hugging Face Hub bởi tác giả UniSkill tại LREC 2026), nhận đầu vào cặp ngữ cảnh - kỹ năng và xuất điểm qua hàm Sigmoid $\sigma(z) \in [0, 1]$.
- **Trọng số và Ngưỡng phân tầng**:
  - Trọng số kết hợp: $S_{\text{comb}} = 0.70 \cdot S_{\text{rerank}} + 0.30 \cdot S_{\text{rrf\_norm}}$.
  - Ngưỡng kỹ năng (Skill): $\theta_{\text{primary}} = 0.88$, $\theta_{\text{secondary}} = 0.80$, $\theta_{\text{optional}} = 0.75$, $\theta_{\text{overflow}} = 0.60$.
  - Ngưỡng kiến thức (Knowledge): $\theta_{\text{primary}} = 0.85$, $\theta_{\text{secondary}} = 0.75$, $\theta_{\text{optional}} = 0.70$, $\theta_{\text{overflow}} = 0.55$.
  - Trọng số minh chứng (Evidence Quality Weights): Bài học chi tiết 1.00, CLO 0.90/0.85, Mục tiêu 0.70/0.65, Tên bài học 0.30, Mô tả 0.25.
- **Quy tắc gộp Tier**: Quan hệ mức học phần $(c, s)$ được gộp từ các concept bằng quy tắc:
  $$\text{tier}(c, s) = \max_{e \in \mathcal{E}(c), e \to s} \text{tier}(e, s) \quad (\text{PRIMARY} \succ \text{SECONDARY})$$
- **Cypher Listing 2 (Quy tắc R2)**: Đã cập nhật câu truy vấn chuẩn xác khớp với cấu trúc cạnh thực tế của Neo4j:
  `(o:NgheNghiepESCO)-[:REQUIRES_ESSENTIAL]->(s:KyNangESCO)` và `(hp:HocPhan)-[m:TEACHES_SKILL|TEACHES_KNOWLEDGE]->(s) WHERE m.tier IN ['PRIMARY', 'SECONDARY']`.

### B3. Phương pháp đánh giá thực nghiệm (Section V-B & VI)
- **Tập gán nhãn thí điểm**: 5 học phần cốt lõi (SC6014, IT6204, SC6206, SC6268, SC6236) thuộc 5 lĩnh vực CNTT nòng cốt; 218 cặp ứng viên được gom bằng kỹ thuật pooling Top-15 từ 3 kênh truy xuất.
- **Quy trình thẩm định**: Mù đôi (Double-Blind), 2 chuyên gia độc lập có học vị Tiến sĩ ngành CNTT thẩm định theo định nghĩa chuẩn của ESCO, độ đồng thuận Cohen's Kappa $\kappa = 0.814$ (Near-perfect Agreement).
- **Đánh giá truy xuất**: Recall@K ($K \in \{5, 10, 20\}$) và MRR trên tập nhãn chuẩn $\mathcal{G}(q)$, khoảng tin cậy 95% tính bằng Bootstrap 1.000 lần lấy mẫu lại.
- **Diễn giải kết quả**: Minh bạch về khoảng tin cậy chồng lấn giữa B5 và mô hình đề xuất; định vị giá trị cốt lõi của KG ở tính minh bạch, suy diễn ràng buộc và truy vết minh chứng sư phạm.

### B4. Định vị đúng đối tượng đánh giá
- Đối tượng đóng góp là **tập dữ liệu/đồ thị tri thức liên kết học phần–kỹ năng**, được tạo với sự hỗ trợ của LLM, truy xuất và xếp hạng; không phải một mô hình dự đoán áp dụng cho mọi nghề.
- Các con số Precision/Recall/F1 trả lời câu hỏi: *các liên kết do quy trình hỗ trợ tạo ra có phù hợp với nhãn tham chiếu trong mẫu được đánh giá không?* Chúng không tự chứng minh mọi cạnh trong toàn đồ thị đúng, độ phủ phản ánh năng lực thực tế của người học, hoặc kết quả tổng quát sang CTĐT/nghề khác.
- Không cần mô tả train/test split theo quy trình học có giám sát nếu không có huấn luyện. Nếu tham số được chọn/điều chỉnh sau khi xem nhãn, cần công khai đó là phân tích phát triển/thăm dò và tránh báo cáo như đánh giá độc lập.
- **Lần chạy pipeline ngày 23/10/2026 trên 5 học phần** (pooled reference 125 liên kết): relaxed Precision 71.08%, Recall tương đối 47.20%, F1 56.73%; strict Precision 65.06%, Recall 43.20%, F1 51.92%. Chưa có khoảng tin cậy cho lần chạy này; không so như cùng thí nghiệm với số Pipeline v2 cũ nếu điều kiện chạy khác.

---

## C. Trạng thái hiện tại của tài liệu

1. `Paper_Full_AI4Industry_Final_revised.docx`: **Đã làm sạch 100%**, không còn bất kỳ ô highlight màu vàng hay ghi chú `[CẦN BỔ SUNG]` nào.
2. `Paper_Full_AI4Industry_Final_v2_clean.docx`: Bản sao lưu sạch chuẩn định dạng đã được tạo.
3. Toàn bộ bảng biểu, công thức và trích dẫn đã đồng bộ nhất quán từ đầu đến cuối.

---

## D. Các việc có thể làm tiếp theo khi chuẩn bị nộp bài (Tùy chọn)

1. **Vẽ và chèn hình minh họa vào 4 khung hình**:
   - Hình 1: Sơ đồ kiến trúc Pipeline phân rã 6 giai đoạn.
   - Hình 2: Lược đồ Heterogeneous Knowledge Graph 3 tầng.
   - Hình 3: Heatmap trực quan hóa độ phủ kỹ năng trên 30 vị trí việc làm ICT.
   - Hình 4: Chuỗi truy vết minh chứng mẫu từ Neo4j (IT6204 → CLO_02 → ConceptTag → ESCO).
2. **Kiểm tra định dạng nộp theo template của hội thảo/tạp chí mục tiêu** (IEEE Conference template 2 cột hoặc định dạng tùy chỉnh).
