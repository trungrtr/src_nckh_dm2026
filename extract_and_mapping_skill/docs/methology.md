## 3. Phương pháp nghiên cứu

### 3.1 Bài toán hình thức
Cho $C$ là tập hợp các học phần thuộc một chương trình đào tạo. Mỗi học phần $c \in C$ được mô tả bởi một tập các đơn vị bằng chứng văn bản (evidence units) $E(c)$, bao gồm các chuẩn đầu ra (CLOs), mục tiêu học phần và nội dung các bài học. Gọi $S$ là tập hợp các kỹ năng/kiến thức tiêu chuẩn từ hệ thống phân loại ESCO và $O$ là tập hợp các nghề nghiệp định trước. Mỗi nghề nghiệp $o \in O$ yêu cầu một tập các kỹ năng thiết yếu $Ess(o) \subseteq S$ và các kỹ năng tùy chọn $Opt(o) \subseteq S$.

Mục tiêu của bài toán là thiết lập tự động một tập các cạnh ánh xạ có trọng số $T \subseteq C \times S$, trong đó mỗi cạnh $(c, s) \in T$ đại diện cho việc học phần $c$ cung cấp kỹ năng $s$. Dựa trên tập $T$ này, hệ thống sẽ đo lường độ phủ (coverage) kỹ năng của chương trình đào tạo đối với một nghề $o$, được định nghĩa là tỷ lệ các kỹ năng thiết yếu được giảng dạy:

$$Cov(o) = \frac{|\{s \in Ess(o) : \exists c, (c,s) \in T, tier(c,s) \ge \tau\}|}{|Ess(o)|}$$

Trong đó, $tier(c,s)$ là mức độ tin cậy của ánh xạ được tính toán từ các bằng chứng trích xuất, và $\tau$ là ngưỡng tối thiểu để một ánh xạ được chấp nhận.

**Mục tiêu và phạm vi nghiên cứu:** Đầu ra nghiên cứu là một tập dữ liệu/đồ thị tri thức liên kết học phần của CTĐT Hệ thống thông tin tại IUH với một danh mục 30 nghề ICT và các kỹ năng ESCO được chọn cho nghiên cứu. LLM, bộ truy xuất và mô hình xếp hạng là các thành phần hỗ trợ đề xuất, chuẩn hóa và kiểm tra liên kết để xây dựng tập dữ liệu; nghiên cứu không huấn luyện một mô hình nghề nghiệp tổng quát, cũng không tuyên bố mô hình có thể ánh xạ chính xác mọi nghề hoặc mọi chương trình đào tạo. Đánh giá thủ công trên các học phần được chọn nhằm ước lượng chất lượng các liên kết trong phạm vi tập dữ liệu này; độ phủ nghề nghiệp là kết quả mô tả dựa trên danh mục ESCO đã chọn, không phải xác nhận độc lập về nhu cầu tuyển dụng hay năng lực thực tế của sinh viên.

### 3.2 Tổng quan Kiến trúc hệ thống (Kiến trúc phân rã - Decoupled Architecture)
Để giải quyết thách thức về sự bất đồng vựng (vocabulary mismatch) và kiểm soát rủi ro ảo giác (hallucination) của LLMs, hệ thống không sử dụng phương pháp ánh xạ đầu cuối (end-to-end mapping) nguyên khối. Thay vào đó, kiến trúc được thiết kế theo hướng **Phân rã (Decoupled)** thành 2 phân hệ (Phases) chạy hoàn toàn độc lập, giao tiếp với nhau qua Tầng Dữ liệu Trung gian (Intermediate Storage). Sự phân rã này giúp tiết kiệm tài nguyên tính toán (chỉ trích xuất một lần), hỗ trợ sự tham gia giám sát của con người (Human-in-the-loop), và dễ dàng mở rộng sang các hệ thống chuẩn kỹ năng khác ngoài ESCO (như O*NET, ACM).

1. **Phân hệ 1: Trích xuất Khái niệm Đề cương (Concept Extraction Pipeline):** Đọc tài liệu, trích xuất và gộp trùng các khái niệm chuyên môn.
2. **Tầng Dữ liệu Trung gian (Intermediate Storage):** Lưu trữ các khái niệm cốt lõi dạng JSON, cho phép con người kiểm duyệt trước khi đối sánh.
3. **Phân hệ 2: Ánh xạ Ngữ nghĩa ESCO (Semantic Mapping Pipeline):** Sử dụng các kỹ thuật truy xuất (Retrieval) và xếp hạng (Reranking) để đối sánh khái niệm với chuẩn ESCO.
4. **Tầng Đồ thị Tri thức & Quy tắc (Knowledge Graph & Cypher Rules):** Lưu trữ kết quả và chạy các truy vấn để phân tích khoảng trống kỹ năng.

Khả năng thay ESCO bằng một taxonomy khác là hướng mở rộng kiến trúc, không phải phạm vi đã được đánh giá trong nghiên cứu này.

### 3.3 Lược đồ Đồ thị tri thức (Knowledge Graph Schema)
Lược đồ KG được chia thành ba tầng rõ rệt:
*   **Tầng Cấu trúc CTĐT:** Chứa các node biểu diễn chương trình học như `ChuongTrinhDaoTao`, `NhomHocPhan`, `HocPhan`, `MucTieuHocPhan`, `CLO`, và `Bai` (Bài học).
*   **Tầng Chuẩn ESCO:** Chứa các node tiêu chuẩn từ từ điển Châu Âu bao gồm `KyNangESCO` và `NgheNghiepESCO`, cùng với các cạnh `REQUIRES_ESSENTIAL` và `REQUIRES_OPTIONAL` thể hiện mối quan hệ ngành nghề và mức độ yêu cầu.
*   **Tầng Cầu nối (Bridging Layer):** Là cốt lõi của phương pháp, bao gồm các node `ConceptTag` do LLM trích xuất. Các node cấu trúc CTĐT liên kết với `ConceptTag` thông qua cạnh `EVIDENCE_FOR`. Từ `ConceptTag`, các cạnh `TEACHES_SKILL` hoặc `TEACHES_KNOWLEDGE` được hình thành để trỏ đến `KyNangESCO`.

**Tính truy vết (Provenance):** Mỗi cạnh `TEACHES_*` lưu trữ toàn bộ lịch sử suy luận: `retrieval_score`, `rerank_score`, `validation_confidence`, `evidence_sources` (số lượng CLO/Bài học ủng hộ), và `llm_reasoning`.

### 3.4 Phân hệ 1: Tiền xử lý và Trích xuất khái niệm (Concept Extraction)
Nhiệm vụ của phân hệ này là đọc hiểu đề cương và bóc tách ra các khái niệm cốt lõi mà không phụ thuộc vào ESCO.
* **Xây dựng Bằng chứng (Evidence Builder):** File JSON đề cương được phá vỡ thành các đơn vị bằng chứng (Evidence Units) độc lập như CLO hay Bài học. Mỗi đơn vị được đính kèm tiền tố chứa ngữ cảnh môn học.
* **Trích xuất Khái niệm có Ràng buộc (Constrained LLM Extraction):** Để khắc phục tính phi cấu trúc của LLM (Gemini 3.1 Flash Lite), hệ thống áp dụng kỹ thuật **Few-shot Prompting** kèm theo các Ràng buộc Hình thức. Cụ thể: cung cấp các ví dụ mẫu (positive & negative cases), cấm trích xuất các động từ nhận thức (như *understand*, *apply*), giới hạn độ dài cụm danh từ từ 2-6 từ, và bắt buộc trả về định dạng JSON nghiêm ngặt đi kèm `unit_id` để duy trì tính truy vết (provenance). 
* **Gộp trùng (Concept Deduplication):** Các khái niệm giống hệt nhau xuất hiện ở nhiều bài học/CLO trong cùng một môn sẽ được gộp lại thành một `ConceptTag` duy nhất, nhưng lưu giữ toàn bộ mảng bằng chứng gốc.
* **Lưu trữ Trung gian:** Kết quả được lưu xuống dạng file `[course_id]_extracted_concepts.json`. Tại bước này, chuyên gia (Domain Expert) có quyền can thiệp chỉnh sửa, thêm bớt từ khóa trước khi hệ thống chuyển sang Phân hệ 2.

### 3.5 Phân hệ 2: Truy xuất Lai và Xếp hạng Sâu (Hybrid Retrieval & Deep Reranking)
Phân hệ 2 nạp các file Khái niệm (Concepts) từ Tầng Trung gian và đối sánh với bộ từ điển ESCO (>14,000 kỹ năng).
* **Truy xuất Lai (Hybrid Retrieval):** Hệ thống song song sử dụng 3 kênh truy xuất: Truy xuất Từ khóa (Lexical BM25), Truy xuất Ngữ nghĩa Vector phổ quát (FAISS với `paraphrase-multilingual-mpnet-base-v2`), và Truy xuất Chuyên ngành (Domain-specific với mô hình `ESCOXLM-R`). Kết quả ba luồng được hòa trộn bằng thuật toán Reciprocal Rank Fusion (RRF) để lọc ra Top-K ứng viên xuất sắc nhất:
  $$score(k) = \sum_{r \in \{BM25, FAISS, ESCOXLMR\}} \frac{1}{RRF\_K + rank_r(k)}$$
* **Xếp hạng Sâu (Cross-Encoder Reranking):** Top-K ứng viên được đưa qua mô hình mạng nơ-ron `nurlanm/UniSkill_Bert` (đã được tinh chỉnh chuyên biệt cho miền kỹ năng) để chấm điểm tương đồng ngữ cảnh trực tiếp. Điểm số ưu tiên tổng hợp được tính bằng phép nội suy tuyến tính: 
  $$ S_{combined} = \alpha \cdot S_{rerank} + (1 - \alpha) \cdot S_{rrf} $$
  Trong đó hệ số $\alpha = 0.7$ nghiêng trọng số về mô hình Xếp hạng Sâu.
* **Ngưỡng Phân tầng (Tiered Thresholding):** Hệ thống tự động phân loại ứng viên theo các ngưỡng động: `PRIMARY`, `SECONDARY`, `OPTIONAL` và `OVERFLOW`. Các ứng viên đạt chuẩn (từ `SECONDARY` trở lên) được gán cờ **ACCEPT**. Nhóm "vùng xám" (`OPTIONAL`) không bị loại bỏ hoàn toàn mà được gán cờ **REVIEW** để chuyển giao cho chuyên gia con người thẩm định.

### 3.6 Phân hệ 2: Xác thực Chéo và Định hình Đồ thị (LLM-Verification & Post-processing)
* **Xác thực Chéo (LLM-as-a-Judge):** Đóng vai trò như một màng lọc chống False Positive (Ảo giác), xác thực lại toàn bộ các ứng viên lọt top (đã được gán nhãn **ACCEPT**). Để tránh thiên kiến tự xác nhận (Self-confirmation bias), hệ thống sử dụng một mô hình LLM giám khảo độc lập (ví dụ `gemini-2.5-pro` thay vì `gemini-3.1-flash` của bộ trích xuất). Giám khảo sẽ đọc kỹ định nghĩa chi tiết của ESCO và lập luận xem ứng viên có thực sự khớp không, trả về quyết định kèm `confidence` và `llm_reasoning`.
* **Định hình Cạnh Tất định (Deterministic Edge Assignment):** Để loại bỏ rủi ro ảo giác của AI trong việc phân loại cạnh, hệ thống dựa hoàn toàn vào siêu dữ liệu nguyên gốc của ESCO (`skill_type`) để gán lặp lại thành 4 loại quan hệ một cách tất định: `TEACHES_SKILL`, `TEACHES_KNOWLEDGE`, `SUPPORTS_SKILL`, hoặc `SUPPORTS_KNOWLEDGE`. Sau đó, dữ liệu được kết xuất thành CSV để nạp vào Neo4j.

### 3.7 Lớp quy tắc hình thức đồ thị (Cypher Rule Layer)
Để thay thế cho các cơ chế suy diễn logic mô tả (Description Logic) phức tạp, chúng tôi đề xuất một lớp quy tắc sử dụng ngôn ngữ truy vấn Cypher trực tiếp trên hệ thống Neo4j. Các quy tắc cốt lõi bao gồm:
* **R1 (Phân tầng):** Phân loại cạnh thành các mức độ tin cậy (tier) như HIGHTIER, MIDTIER, LOWTIER dựa trên điểm tổng hợp và số lượng bằng chứng (ví dụ: một kỹ năng được nhắc đến ở cả CLO lẫn nhiều bài học sẽ ở tier cao nhất).
* **R2 (Độ phủ):** Truy vấn để tính toán độ phủ $Cov(o)$ cho từng nghề nghiệp dựa trên các kỹ năng được đáp ứng ở mức độ tin cậy cho phép.
* **R3 (Khoảng trống):** Xác định các kỹ năng thiết yếu (essential) chưa được bất kỳ môn học nào trong chương trình đảm nhận.
* **R4 (Tính nhất quán):** Kiểm soát logic, ví dụ đảm bảo các khái niệm thuộc nhóm `support` không thể đóng vai trò cấu thành một kỹ năng chuyên sâu ở các mức Tier cao.

Do hệ quản trị đồ thị tuân theo giả định thế giới đóng (Closed-World Assumption), hệ thống quy ước "không tồn tại cạnh" đồng nghĩa với "kỹ năng/kiến thức đó không được giảng dạy". Lớp quy tắc này tách bạch logic đánh giá khỏi AI, đảm bảo tính minh bạch và độ tin cậy tuyệt đối của các phép đo lường giáo dục.
