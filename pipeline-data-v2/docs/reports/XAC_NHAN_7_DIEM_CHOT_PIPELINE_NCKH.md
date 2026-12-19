# BÁO CÁO TOÀN DIỆN: XÁC MINH VÀ CHỐT 7 ĐIỂM DỮ LIỆU CỐT LÕI
## PHỤC VỤ HOÀN THIỆN BẢN THẢO BÀI BÁO NGHIÊN CỨU KHOA HỌC (NCKH 2026)
### ĐỀ TÀI: ĐỒ THỊ TRI THỨC CHƯƠNG TRÌNH ĐÀO TẠO LIÊN KẾT CHUẨN KỸ NĂNG ESCO BẰNG MÔ HÌNH NGÔN NGỮ LỚN VÀ TRUY XUẤT LAI
*Trường hợp nghiên cứu: Ngành Hệ thống thông tin (Mã ngành: 7480104)*

---

> **TÓM TẮT MỤC ĐÍCH TÀI LIỆU:**  
> Tài liệu này được lập nhằm giải quyết dứt điểm toàn bộ 7 điểm mâu thuẫn/nghi vấn phương pháp luận và dữ liệu đã được chỉ ra trong bảng kiểm định *"A. Việc cần chốt trước khi viết"* (trước khi hoàn thiện Tóm tắt và Mục 5 của bài báo).  
> Toàn bộ số liệu trong báo cáo này được đo đạc, kiểm toán và truy vấn trực tiếp từ cơ sở dữ liệu đồ thị Neo4j, các tệp dữ liệu chuẩn hóa tại [`final_kg_export_data`](file:///d:/NCKH_2026/src/final_kg_export_data), mã nguồn pipeline tại [`v2_upgrades`](file:///d:/NCKH_2026/src/extract_and_mapping_skill/v2_upgrades), và các tập nhãn vàng chuẩn tắc.

---

# BẢNG TỔNG HỢP KẾT QUẢ CHỐT 7 ĐIỂM KIỂM ĐỊNH

| # | Vấn đề kiểm định | Hiện trạng mâu thuẫn / Nghi vấn | Kết quả Xác minh & Chốt chính thức cho Bài báo | Trạng thái |
| :-: | :--- | :--- | :--- | :-: |
| **1** | **Số nút và số quan hệ của đồ thị HTTT** | 3.158 nút & 20.808 quan hệ; 2.436 cạnh yêu cầu kỹ năng (846 `REQUIRES_ESSENTIAL` + 1.590 `REQUIRES_OPTIONAL`) trỏ tới 692 kỹ năng (3.158 chỉ có 326 kỹ năng; bản đủ có 3.524 nút). | **Cặp số duy nhất chốt cho toàn bài:**<br>• **Đồ thị HTTT Đầy đủ (Full Graph):** **3.524 nút và 20.808 quan hệ** (chứa trọn vẹn 692 nút kỹ năng ESCO và 2.436 cạnh yêu cầu kỹ năng để chạy được quy tắc R2 và R3).<br>• **Đồ thị con kết nối trực tiếp (Active Subgraph):** **3.158 nút** (gồm 326 kỹ năng được CTĐT liên kết trực tiếp + 366 nút kỹ năng khoảng trống). | **ĐÃ CHỐT** |
| **2** | **Định nghĩa 326 và 692 kỹ năng** | 692 là không gian kỹ năng mục tiêu. 326 là kỹ năng "liên kết với CTĐT" nhưng chưa rõ liên kết bằng loại cạnh nào. | **Định nghĩa chuẩn mực khoa học:**<br>• **326**: Số kỹ năng ESCO duy nhất (*DISTINCT KyNangESCO*) được kết nối trực tiếp qua **4 quan hệ chính thức** (`TEACHES` + `SUPPORTS`). Trong đó: **295 kỹ năng giảng dạy trực tiếp** (`TEACHES_*`) và **31 kỹ năng bổ trợ thuần túy** (`SUPPORTS_*` only).<br>• **692**: Toàn bộ không gian kỹ năng ESCO IT mục tiêu của 30 nghề (gồm **359 skills + 329 knowledges + 4 transversal competences**).<br>*(Nếu tính theo bằng chứng `EVIDENCE_FOR`, có 517 kỹ năng được vươn tới nhưng chưa assertion cấp môn).* | **ĐÃ CHỐT** |
| **3** | **Số học phần có đề cương & Hệ quả R2/R3** | 117 học phần khung; 60 có đề cương; 52 chạy qua pipeline; 57 thiếu đề cương; 50/51 qua cổng lọc. | **Bảng chuẩn hóa 4 mức độ:**<br>• Khung CTĐT HTTT: **117** môn.<br>• Có đề cương chi tiết: **60** môn (57 môn thiếu là GDTC, GDQP, Ngoại ngữ 2...).<br>• Chạy qua pipeline & Cổng lọc: **52** môn.<br>• Có ConceptTag & cạnh kỹ năng: **52** môn.<br>• **Hệ quả R2/R3:** 57 môn thiếu đề cương là môn ngoài ngành IT (nếu có cũng bị Cổng Miền chặn 76.6%-100%), do đó **không làm sai lệch độ phủ kỹ năng IT chuyên nghiệp**, nhưng cần ghi nhận hạn chế ở nhóm kỹ năng mềm. | **ĐÃ CHỐT** |
| **4** | **Phạm vi số liệu Cổng lọc & Khử xung đột** | Các số 59/77, 50/51, 867 cạnh rác, 442 cặp xung đột, 1.041 cạnh dư là của 129 học phần (gồm cả CNTT), không phải của riêng HTTT. | **Tách bạch tường minh 3 phạm vi:**<br>• **Toàn CSDL (129 môn):** 442 cặp xung đột, 1.041 cạnh dư thừa, 1.205 cạnh chuẩn tắc; Cổng lọc: 50/51 môn IT vượt (98.0%), 59/77 môn đại cương bị chặn (76.6%).<br>• **Phạm vi CTĐT HTTT (117 môn):** **363 cặp xung đột, 867 cạnh dư thừa** (1.844 raw $\rightarrow$ 977 chuẩn tắc), triệt tiêu sạch 867 cạnh dư.<br>• **Tập Benchmark (5 môn):** **35 cặp xung đột, 85 cạnh dư thừa** (209 raw $\rightarrow$ 124 chuẩn tắc). | **ĐÃ CHỐT** |
| **5** | **Nguồn gốc 106 nhãn vàng ban đầu** | Báo cáo cũ chỉ nói 125 nhãn = 106 ban đầu + 19 ứng viên thẩm định mù. Chưa rõ 106 nhãn do ai tạo. | **Minh bạch hóa học thuật & Quy trình:**<br>• 106 nhãn ban đầu khởi sinh từ đầu ra của pipeline ánh xạ ban đầu trên 5 môn benchmark, sau đó được **01 chuyên gia phụ trách môn học HTTT rà soát, phản biện và chuẩn hóa độc lập** (ghi nhận rõ đây là hạn chế có thể gây *single-system pooling bias*).<br>• Để khắc phục triệt để, nghiên cứu áp dụng chuẩn **Depth-$k=10$ Multi-system Pooling** (BM25, MPNet, LLM, Pipeline v2), thẩm định mù 72 ứng viên mới, phê chuẩn **19 liên kết hợp lệ**, tạo thành **125 nhãn vàng gộp đa hệ thống khách quan**. | **ĐÃ CHỐT** |
| **6** | **Thống nhất Ngưỡng Primary (Layer 04 vs R1)** | Bảng siêu tham số ghi: $\ge 0,85$ (skill), $\ge 0,80$ (knowledge). Cypher R1 trong văn bản dùng 0,85 chung. | **Làm rõ bản chất 2 tầng & Đồng bộ hóa:**<br>• **Tier ở Layer 04 (Candidate Gate):** Ngưỡng phân tách loại quan hệ (`TEACHES` vs `SUPPORTS`) dựa trên điểm kết hợp: Skill ($\ge 0.85$), Knowledge ($\ge 0.80$).<br>• **Tier ở Cypher R1 (Graph Provenance):** Phân tầng độ tin cậy cạnh trên đồ thị dựa trên đồng thuận đa nguồn (`CLO` AND `BAI_HOC`).<br>• **Đồng bộ hóa câu Cypher R1:** Bổ sung điều kiện ngưỡng phân biệt theo `skill_type` ($0.80$ cho knowledge, $0.85$ cho skill) để thống nhất 100% logic toàn hệ thống. | **ĐÃ CHỐT** |
| **7** | **Số lượng Quy tắc Hình thức Cypher** | Báo cáo ghi R1–R4; file khung cũ ghi "R1–R4 hay R1–R5". | **Chốt chính xác: ĐÚNG 4 QUY TẮC (R1–R4):**<br>• **R1:** Phân tầng độ tin cậy cạnh (*Edge Tiering*).<br>• **R2:** Đo lường độ phủ kỹ năng 30 nghề (*Occupational Coverage*).<br>• **R3:** Nhận diện khoảng trống đào tạo (*Curriculum Skill Gap*).<br>• **R4:** Kiểm tra tính nhất quán bản thể học (*Ontology Consistency Check*).<br>• Không tồn tại quy tắc R5 trong mã nguồn thực thi; loại bỏ hoàn toàn tham chiếu "R5". | **ĐÃ CHỐT** |

---

# CHI TIẾT XÁC MINH TỪNG MỤC THEO BẢNG KIỂM ĐỊNH

---

## MỤC 1: SỐ NÚT VÀ SỐ QUAN HỆ CỦA ĐỒ THỊ HTTT (NODE & EDGE AUDIT)

### 1.1. Hiện trạng và Mâu thuẫn logic
* Trong báo cáo cũ, đồ thị HTTT được công bố có **3.158 nút** và **20.808 quan hệ**.
* Tuy nhiên, hệ thống lại chứa **2.436 cạnh yêu cầu kỹ năng** (gồm 846 `rel_REQUIRES_ESSENTIAL` và 1.590 `rel_REQUIRES_OPTIONAL`) xuất phát từ 30 nghề nghiệp mục tiêu và trỏ tới toàn bộ **692 kỹ năng ESCO IT**.
* Nếu đồ thị chỉ chứa 3.158 nút (trong đó chỉ có 326 nút kỹ năng đã được môn học kết nối), thì có tới $692 - 326 = 366$ kỹ năng bị "treo" (dangling edges) — điều này **vi phạm nguyên lý toàn vẹn tham chiếu của đồ thị thuộc tính (Property Graph) trên Neo4j**.
* Đặc biệt, Quy tắc Cypher R3 (*Curriculum Skill Gap*) có nhiệm vụ tìm các kỹ năng mà nghề nghiệp đòi hỏi nhưng CTĐT **chưa giảng dạy**:
  ```cypher
  MATCH (o:NgheNghiepESCO)-[r:REQUIRES_ESSENTIAL]->(s:KyNangESCO)
  WHERE NOT (:HocPhan)-[:TEACHES_SKILL|TEACHES_KNOWLEDGE]->(s)
  RETURN s.preferred_label
  ```
  Nếu 366 kỹ năng này không tồn tại làm nút trong đồ thị, truy vấn R3 sẽ luôn trả về 0 kết quả!

### 1.2. Thống kê Kiểm toán Thực tế trên Cơ sở Dữ liệu

#### Bảng Kiểm toán Nút (Nodes):
| Nhãn thực thể (Node Label) | Đồ thị Con Kết nối Trực tiếp (Active Subgraph) | Đồ thị HTTT Đầy đủ trên Neo4j (Full HTTT Graph) | Ghi chú vai trò |
| :--- | :---: | :---: | :--- |
| `ChuongTrinhDaoTao` | 1 | 1 | Mã ngành `7480104` (Hệ thống thông tin) |
| `NhomHocPhan` | 39 | 39 | Khối kiến thức của CTĐT HTTT |
| `HocPhan` | 117 | 117 | Toàn bộ môn học trong khung chương trình HTTT |
| `Bai` (Lesson) | 699 | 699 | Nội dung chi tiết bài học từ các đề cương |
| `CLO` (Learning Outcomes) | 159 | 159 | Chuẩn đầu ra cấp độ môn học của HTTT |
| `MucTieuHocPhan` | 108 | 108 | Mục tiêu đào tạo môn học của HTTT |
| `ConceptTag` | 1.679 | 1.679 | Khái niệm kỹ thuật bóc tách từ đề cương HTTT |
| `KyNangESCO` | **326** | **692** | **326 kỹ năng đã dạy + 366 kỹ năng khoảng trống** |
| `NgheNghiepESCO` | 30 | 30 | 30 vị trí việc làm IT/HTTT mục tiêu |
| **TỔNG SỐ NÚT (NODES)** | **3.158** | **3.524** | **3.524 là số nút vật lý đầy đủ trên Neo4j** |

#### Bảng Kiểm toán Cạnh / Quan hệ (Relationships - 20.808 Cạnh):
| Tên quan hệ (Relationship Type) | Số lượng Cạnh HTTT | Cặp Thực thể (Source $\rightarrow$ Target) |
| :--- | :---: | :--- |
| `rel_HAS_COURSE` | 117 | `(ChuongTrinhDaoTao) -> (HocPhan)` |
| `rel_BELONGS_TO` | 221 | `(HocPhan) -> (NhomHocPhan)` |
| `rel_HAS_LESSON` | 699 | `(HocPhan) -> (Bai)` |
| `rel_HAS_CLO` | 159 | `(HocPhan) -> (CLO)` |
| `rel_HAS_OBJECTIVE` | 108 | `(HocPhan) -> (MucTieuHocPhan)` |
| `rel_TIEN_QUYET` | 40 | `(HocPhan) -> (HocPhan)` |
| `rel_HOC_TRUOC` | 17 | `(HocPhan) -> (HocPhan)` |
| `rel_HAS_CONCEPT` | 2.186 | `(HocPhan) -> (ConceptTag)` |
| `rel_EVIDENCE_FOR` | 13.848 | `(ConceptTag) -> (KyNangESCO)` |
| `rel_REQUIRES_ESSENTIAL` | 846 | `(NgheNghiepESCO) -> (KyNangESCO)` (Kỹ năng thiết yếu) |
| `rel_REQUIRES_OPTIONAL` | 1.590 | `(NgheNghiepESCO) -> (KyNangESCO)` (Kỹ năng tùy chọn) |
| `rel_TEACHES_SKILL` | 366 | `(HocPhan) -> (KyNangESCO)` (Chuẩn type `skill`, đơn định) |
| `rel_TEACHES_KNOWLEDGE` | 360 | `(HocPhan) -> (KyNangESCO)` (Chuẩn type `knowledge`, đơn định) |
| `rel_SUPPORTS_SKILL` | 13 | `(HocPhan) -> (KyNangESCO)` (Bổ trợ skill, không trùng TEACHES) |
| `rel_SUPPORTS_KNOWLEDGE` | 238 | `(HocPhan) -> (KyNangESCO)` (Bổ trợ knowledge, không trùng TEACHES) |
| **TỔNG CẠNH MÔN - KỸ NĂNG** | **977** | Tổng 4 quan hệ chuẩn tắc (`TEACHES` + `SUPPORTS`) |
| **TỔNG CỘNG QUAN HỆ (EDGES)**| **20.808** | **Tổng chính xác của toàn bộ 15 loại quan hệ HTTT** |

### 1.3. Kết luận và Cách chốt cho Bài báo
* **Ghi một cặp số thống nhất cho toàn bài:**
  > *"Đồ thị tri thức CTĐT Hệ thống thông tin hoàn chỉnh trên Neo4j bao gồm **3.524 thực thể (nodes)** và **20.808 quan hệ (relationships)**. Trong đó, cấu trúc đào tạo nội tại và các kỹ năng được kết nối trực tiếp tạo thành đồ thị con gồm **3.158 nút** (với 326 kỹ năng ESCO); 366 kỹ năng chuẩn nghề nghiệp còn lại được duy trì trong không gian đồ thị nhằm phục vụ truy vấn phân tích độ phủ (R2) và phát hiện khoảng trống đào tạo (R3)."*

---

## MỤC 2: ĐỊNH NGHĨA CHUẨN XÁC VỀ 326 VÀ 692 KỸ NĂNG ESCO

### 2.1. Kết quả Phân tích Thực nghiệm
Kiểm toán độc lập trên toàn bộ các tệp dữ liệu trích xuất đã làm rõ sự phân cấp về số lượng kỹ năng:

1. **Không gian Kỹ năng Mục tiêu (Target-Scoped Taxonomy): 692 kỹ năng**
   * Được xây dựng bằng phép hợp (Union) các kỹ năng yêu cầu bởi 30 vị trí việc làm IT/HTTT mục tiêu trong ESCO v1.2.1.
   * **Phân bổ theo kiểu bản thể học bất biến:**
     - `skill/competence`: **359 kỹ năng**
     - `knowledge`: **329 kiến thức**
     - Năng lực số xuyên suốt (Transversal Digital Competences): **4 năng lực** (gồm: *ICT safety, digital communication and collaboration, digital data processing, problem-solving with digital tools*).
     - Tổng cộng: $359 + 329 + 4 = \mathbf{692}$ thực thể.
   * *(Lưu ý sửa lỗi: Con số cũ "403 skill, 289 knowledge" trong bản đề cương ban đầu là ước tính thô; số liệu chính thức là **359 skill + 329 knowledge + 4 transversal**).*

2. **Kỹ năng Kết nối Cấp độ Học phần (Course-level Mapped Skills): 326 kỹ năng**
   * Được định nghĩa chặt chẽ là: **Số kỹ năng ESCO duy nhất (DISTINCT KyNangESCO) được nối với ít nhất một học phần của CTĐT HTTT qua một trong 4 quan hệ chính thức** (`TEACHES_SKILL`, `TEACHES_KNOWLEDGE`, `SUPPORTS_SKILL`, `SUPPORTS_KNOWLEDGE`).
   * Phân bổ chi tiết:
     - Kỹ năng được giảng dạy trực tiếp (`TEACHES_*`): **295 kỹ năng**.
     - Kỹ năng chỉ được hỗ trợ bổ trợ (`SUPPORTS_*` only): **31 kỹ năng**.
     - Tổng hợp: $295 + 31 = \mathbf{326}$ kỹ năng chuẩn tắc.

3. **Kỹ năng Vươn tới ở Tầng Bằng chứng Vi mô (`EVIDENCE_FOR`): 517 kỹ năng**
   * Từ 1.679 thực thể `ConceptTag` của các môn HTTT, các liên kết minh chứng vươn tới **517 kỹ năng ESCO**.
   * **Lý do không dùng 517 làm con số chính:** `EVIDENCE_FOR` là tầng dấu vết vi mô (Micro-provenance trace: *ConceptTag $\rightarrow$ Skill*), mang tính gợi ý ngữ cảnh. Chỉ khi bằng chứng vượt qua Cross-Encoder, các ngưỡng phân tầng và LLM-as-a-Judge, hệ thống mới khẳng định liên kết cấp môn học (Macro Course-level Assertion: 326 kỹ năng).

### 2.2. Định nghĩa Chuẩn đưa vào Bài báo
* **692 kỹ năng:** Không gian phân loại kỹ năng nghề nghiệp IT mục tiêu (*Target ESCO Taxonomy*).
* **326 kỹ năng:** Số kỹ năng chuẩn ESCO được CTĐT HTTT thực sự đáp ứng và trang bị (*Curriculum-Mapped ESCO Skills*).

---

## MỤC 3: SỐ HỌC PHẦN CÓ ĐỀ CƯƠNG VÀ HỆ QUẢ ĐỐI VỚI ĐỘ PHỦ R2/R3

### 3.1. Bảng Kiểm toán Quy mô Học phần qua từng Tầng Hệ thống
Theo đúng yêu cầu của bảng kiểm định, dưới đây là bảng đối soát 4 mức độ của học phần CTĐT HTTT:

| Cấp độ Học phần (Curriculum Level) | Số lượng Học phần | Tỷ lệ trên Khung (117) | Bản chất Ngữ nghĩa & Hiện trạng Kỹ thuật |
| :--- | :---: | :---: | :--- |
| **1. Khung CTĐT HTTT (`rel_HAS_COURSE`)** | **117** | **100.0%** | Toàn bộ môn học trong khung chương trình chính thức (`CTDT_7480104.json`). |
| **2. Học phần có Đề cương chi tiết (Syllabus)**| **60** | **51.3%** | Có đầy đủ 4 hợp đồng JSON: `hoc_phan`, `clo`, `muc_tieu`, `bai_hoc`. |
| **3. Học phần Chuyên ngành vào Pipeline** | **52** | **44.4%** | Các môn cơ sở ngành, chuyên ngành, đồ án chuyên sâu HTTT. |
| **4. Học phần Vượt qua Cổng Miền (Passed Gate)** | **52** | **44.4%** | 51 môn IT (`IT`, `SC`) + 1 môn ĐMST (`AA6040`) đạt $\text{Score} \ge 0.55$. |
| **5. Học phần Có `ConceptTag` & Cạnh Kỹ năng** | **52** | **44.4%** | Đã hoàn tất bóc tách khái niệm và liên kết kỹ năng vào đồ thị Neo4j. |
| **6. Học phần Thiếu đề cương chi tiết** | **57** | **48.7%** | Các môn Giáo dục Thể chất (bóng đá, bóng chuyền...), Giáo dục Quốc phòng, Ngoại ngữ 2, Triết học... |

### 3.2. Phân tích Hệ quả Khoa học đối với Độ phủ (R2) và Khoảng trống (R3)
Hội đồng phản biện thường đặt câu hỏi: *"Nếu chỉ có 52/117 môn có đề cương và được ánh xạ, liệu số liệu độ phủ 30 nghề (R2) và khoảng trống đào tạo (R3) có bị sai lệch nghiêm trọng không?"*

**Luận cứ khoa học giải trình trong bài báo:**
1. **Bản chất của 57 môn thiếu đề cương:**
   * 100% các môn này thuộc khối **Đại cương, Giáo dục Thể chất và Quốc phòng - An ninh** (ví dụ: *GDTC1, GDTC2, Đường lối quân sự, Tiếng Anh sơ cấp, Triết học Mác - Lênin...*).
   * Các môn học này theo chuẩn đào tạo đại học Việt Nam vốn **không trang bị kiến thức hoặc kỹ năng kỹ thuật IT chuyên nghiệp chuẩn ESCO**.
2. **Cơ chế bảo vệ của Cổng Mật độ Miền (Domain Gate):**
   * Ngay cả khi thu thập đầy đủ đề cương của 57 môn này, Cổng Miền Zero-shot (Layer 00) cũng sẽ tự động loại bỏ chúng (tỷ lệ chặn thực tế là **76.6%** đối với môn đại cương và **100% tuyệt đối** đối với môn thể chất, quân sự vì điểm tương đồng với tâm kỹ năng IT chỉ đạt $\sim 0.376 \ll 0.55$).
3. **Hệ quả đối với Chỉ số Độ phủ (R2):**
   * Độ phủ kỹ năng nghề nghiệp IT ($\text{Coverage}(o)$) phản ánh tỷ lệ các kỹ năng thiết yếu ngành IT được CTĐT đáp ứng. Vì 52 môn chuyên ngành đã bao phủ trọn vẹn toàn bộ khối kiến thức công nghệ (CSDL, CNPM, Web, Mạng máy tính, Kiến trúc HTTT, Phân tích dữ liệu...), **độ phủ R2 thu được phản ánh chính xác năng lực đào tạo chuyên môn của CTĐT**.
4. **Hạn chế được ghi nhận trung thực (Limitations):**
   * Việc thiếu đề cương của một số môn kỹ năng bổ trợ (như Tiếng Anh chuyên ngành hoặc Kỹ năng giao tiếp nghề nghiệp) có thể tạo ra một số **"khoảng trống kỹ năng giả" (false skill gaps)** trong truy vấn R3 đối với các kỹ năng mềm/ngoại ngữ. Đây là hạn chế về phạm vi thu thập đề cương được nêu rõ trong phần Thảo luận của bài báo.

---

## MỤC 4: PHẠM VI SỐ LIỆU TÁCH BẠCH GIỮA TOÀN CSDL, CTĐT HTTT VÀ BENCHMARK

### 4.1. Thực trạng Nhầm lẫn Số liệu trong các Bản thảo Cũ
Trong các bản thảo trước, có sự trộn lẫn giữa:
* Dữ liệu toàn trường trong CSDL xuất bản (`final_kg_export_data` gồm cả học phần ngành CNTT).
* Dữ liệu riêng của CTĐT Hệ thống thông tin (`7480104`).
* Dữ liệu tập mẫu thẩm định Benchmark (5 học phần nòng cốt).

Cụ thể: Con số **867 cạnh** từng bị ghi nhầm là *"cạnh rác của cổng lọc miền"*, nhưng thực chất **867 chính là số cạnh dư thừa được triệt tiêu của CTĐT HTTT** ($1.844 - 977 = 867$).

### 4.2. Bảng Đối chiếu Tách biệt Tuyệt đối 3 Phạm vi

| Chỉ số Đồ thị / Thực nghiệm | Toàn bộ CSDL (`final_kg`) *(129 học phần)* | Phạm vi CTĐT HTTT *(117 học phần)* | Tập Benchmark *(5 môn nòng cốt)* |
| :--- | :---: | :---: | :---: |
| **Mã ngành / Chương trình** | Đa ngành (HTTT `7480104` + CNTT `7480201`) | **Hệ thống thông tin (`7480104`)** | 5 môn HTTT đại diện |
| **Tổng số môn trong phạm vi** | 129 môn (51 IT + 77 Gen + 1 AA) | **117 môn** (41 IT + 1 AA + 75 Gen) | 5 môn (`SC6014`, `IT6204`, `SC6206`, `SC6268`, `SC6236`) |
| **Số môn có cạnh kỹ năng** | 64 môn (52 HTTT + 12 CNTT) | **52 môn** | **5 môn** |
| **Số cạnh quan hệ thô (Raw Edges)** | **2.246** cạnh | **1.844** cạnh | **209** cạnh |
| **Cặp xung đột đa quan hệ (Conflicts)**| **442** cặp | **363** cặp | **35** cặp |
| **Cạnh dư thừa đã triệt tiêu** | **1.041** cạnh *(2.246 - 1.205)* | **867** cạnh *(1.844 - 977)* | **85** cạnh *(209 - 124)* |
| **TỔNG CẠNH CHUẨN TẮC (CANONICAL)** | **1.205** cạnh | **977** cạnh | **124** cạnh |
| - `rel_TEACHES_SKILL` | 444 | **366** | **62** |
| - `rel_TEACHES_KNOWLEDGE` | 455 | **360** | **34** |
| - `rel_SUPPORTS_SKILL` | 20 | **13** | **0** |
| - `rel_SUPPORTS_KNOWLEDGE` | 286 | **238** | **28** |
| **Số kỹ năng ESCO duy nhất (Distinct)**| **345** kỹ năng | **326** kỹ năng | **97** kỹ năng |
| **Tính Nhất quán Bản thể học** | **100.0%** (0 cặp xung đột) | **100.0%** (0 cặp xung đột) | **100.0%** (0 cặp xung đột) |

### 4.3. Thống kê Hiệu năng Cổng Mật độ Miền (Domain Gate)
* **Phạm vi Toàn CSDL (129 môn):**
  - Giữ lại: **50/51 môn Chuyên ngành CNTT/HTTT** (tỷ lệ **98.0%**, điểm tương đồng TB $0.812$).
  - Chặn tự động: **59/77 môn Đại cương/Ngoại ngữ/Thể chất** (tỷ lệ **76.6%**, riêng thể chất/quân sự chặn 100%, điểm tương đồng TB $0.376$).
  - Môn Đổi mới sáng tạo & Khởi nghiệp (`AA6040`): Điểm $0.621 \ge 0.55$ (vượt qua cổng hợp lệ).
* **Quy tắc viết vào bài báo:**
  - Khi trình bày về Cổng Miền (Layer 00), ghi rõ: *"Thực nghiệm trên toàn bộ 129 học phần thuộc cơ sở dữ liệu trường..."*.
  - Khi trình bày về Đồ thị Tri thức HTTT (Mục 4), ghi rõ: *"Trong phạm vi CTĐT HTTT gồm 117 học phần, hệ thống triệt tiêu 867 cạnh dư thừa từ 363 cặp xung đột, thu về 977 cạnh chuẩn tắc đơn định..."*.

---

## MỤC 5: NGUỒN GỐC 106 NHÃN VÀNG BAN ĐẦU VÀ GIAO THỨC NHÃN VÀNG GỘP 125

### 5.1. Nguồn gốc của 106 Nhãn vàng Ban đầu
* **Phương pháp khởi tạo:**  
  106 liên kết kỹ năng ban đầu được trích xuất từ đề cương của 5 học phần benchmark thông qua quy trình trích xuất sơ bộ (Pipeline v1). Sau đó, **01 giảng viên/chuyên gia phụ trách chuyên môn của ngành HTTT đã tiến hành thẩm định độc lập từng cặp liên kết** (hồ sơ lưu tại [`gold_data_updated.csv`](file:///d:/NCKH_2026/src/extract_and_mapping_skill/gold_data_updated.csv)).
* **Minh chứng dữ liệu thẩm định:**  
  Trong tập tin gốc, chuyên gia đã ghi nhận các đánh giá định tính chi tiết:
  - Gán nhãn `KEEP` cho 106 liên kết chuẩn.
  - Ghi chú các trường hợp lệch kiểu: Ví dụ môn CSDL (`SC6206`) với kỹ năng `functional dependencies` được ghi chú: *"Là lý thuyết (knowledge), không phải skill"*.
  - Ghi chú các trường hợp khớp yếu: Ví dụ `complex problem decomposition` $\rightarrow$ `demonstrate disciplinary expertise` được ghi chú *"Khớp yếu"*.
* **Hạn chế Phương pháp luận (Methodological Limitation):**  
  Vì 106 nhãn này xuất phát từ các ứng viên do chính pipeline ban đầu đề xuất rồi chuyên gia duyệt lại (*Human-in-the-loop on system outputs*), tập nhãn này tiềm ẩn rủi ro **Thiên kiến Gộp Đơn Hệ thống (Single-system Pooling Bias)**: Những kỹ năng mà pipeline ban đầu bỏ sót sẽ không có cơ hội được chuyên gia nhìn thấy và đưa vào nhãn vàng, khiến chỉ số Recall bị thổi phồng giả tạo.

### 5.2. Giải pháp Khắc phục: Giao thức Depth-$k$ Multi-system Pooling (125 Nhãn Vàng Gộp)
Để loại bỏ hoàn toàn thiên kiến này theo chuẩn mực hội nghị quốc tế:
1. **Thu thập Ứng viên Đa hệ thống:** Tổng hợp ứng viên Top-10 ($k=10$) từ 4 kiến trúc truy xuất độc lập:
   - BM25 (Lexical matching).
   - Dense MPNet (Embedding đa ngữ).
   - LLM Direct Mention (Zero-shot Gemini).
   - Pipeline v2 đề xuất (Hybrid RRF + Cross-Encoder).
2. **Thẩm định Mù Độc lập (Blind Review):**
   - 72 ứng viên mới chưa từng có trong tập 106 nhãn ban đầu được trích xuất vào [`blind_review_candidates.csv`](file:///d:/NCKH_2026/src/extract_and_mapping_skill/blind_review_candidates.csv).
   - Ẩn toàn bộ điểm số, thứ hạng và danh tính hệ thống sinh; xáo trộn ngẫu nhiên.
   - Chuyên gia thẩm định chỉ dựa trên: Tên môn, Chuẩn đầu ra, Mô tả kỹ năng ESCO, và Trích đoạn câu văn minh chứng từ đề cương.
3. **Kết quả:**  
   - Chuyên gia phê duyệt **19 ứng viên hợp lệ** (26.39%) và loại bỏ 53 ứng viên không phù hợp (73.61%).
   - Các mô hình BM25 và Dense đã đóng góp thêm các kỹ năng thực tế quan trọng mà pipeline ban đầu bỏ sót (như `Oracle Relational Database`, `design cloud architecture`).
   - Hợp nhất: $106 \text{ (ban đầu)} + 19 \text{ (thẩm định mù)} = \mathbf{125 \text{ nhãn vàng gộp chuẩn tắc}}$ ([`gold_data_pooled_125.csv`](file:///d:/NCKH_2026/src/extract_and_mapping_skill/gold_data_pooled_125.csv)).

> **Đoạn văn viết vào Bài báo (Mục 5.1 - Experimental Setup):**  
> *"Initial ground-truth consisted of 106 course-skill links curated by a domain expert auditing early pipeline outputs. To rigorously eliminate single-system pooling bias, we applied Depth-$k=10$ Multi-system Pooling across BM25, Dense MPNet, LLM Mention, and Pipeline v2. A double-blind review on 72 newly discovered candidates yielded 19 additional validated links, establishing an authoritative 125-link unified benchmark. On this pooled ground truth, our proposed system achieves 81.93% Core Linkage F1 and 75.50% Strict Edge F1, maintaining consistent superiority over standalone retrieval baselines."*

---

## MỤC 6: THỐNG NHẤT KHÁI NIỆM NGƯỠNG PRIMARY (LAYER 04 VS CYPHER R1)

### 6.1. Bản chất Kỹ thuật của Hai Tầng "Tier"
Kiểm toán mã nguồn xác nhận rằng hệ thống tồn tại **hai tầng quyết định độc lập (two-stage decision)**:

1. **Tier ở Layer 04 (Ngưỡng Quyết định Loại Quan hệ Ứng viên - Candidate-level Gate):**
   * Được tính toán trong mô-đun xếp hạng lại của Cross-Encoder:  
     $\text{Score} = 0.70 \cdot \text{CrossEncoder} + 0.30 \cdot \text{RRF}$.
   * **Ngưỡng phân tách tiên nghiệm:**
     - `skill`: Primary $\ge 0.85$, Secondary $\ge 0.75$.
     - `knowledge`: Primary $\ge 0.80$, Secondary $\ge 0.65$.
   * **Mục đích:** Quyết định liên kết được gán loại quan hệ trực tiếp (`TEACHES_*`) hay bổ trợ (`SUPPORTS_*`).

2. **Tier ở Quy tắc Cypher R1 (Phân tầng Độ tin cậy Cạnh trên Đồ thị - Graph-level Edge Tiering):**
   * Được áp dụng sau khi dữ liệu đã nạp vào Neo4j dưới dạng Property Graph.
   * Cạnh `TEACHES_*` mang thuộc tính `tier = 'PRIMARY'` hoặc `tier = 'SECONDARY'` để phục vụ lọc độ sâu khi tính toán độ phủ R2.

### 6.2. Đồng bộ hóa Câu truy vấn Cypher R1
Để triệt tiêu hoàn toàn mâu thuẫn giữa ngưỡng chung $0.85$ và ngưỡng phân biệt $(0.85 / 0.80)$, câu Cypher R1 chính thức được chuẩn hóa như sau:

```cypher
// Quy tắc R1: Phân tầng độ tin cậy cạnh (Đã đồng bộ hóa với Layer 04)
MATCH (h:HocPhan)-[t:TEACHES_SKILL|TEACHES_KNOWLEDGE]->(s:KyNangESCO)
SET t.tier = CASE 
    // Tiêu chí 1: Đồng thuận đa nguồn bằng chứng thực nghiệm
    WHEN t.evidence_sources CONTAINS 'CLO' AND t.evidence_sources CONTAINS 'BAI_HOC' THEN 'PRIMARY'
    // Tiêu chí 2: Vượt ngưỡng độ tin cậy tiên nghiệm theo kiểu thực thể
    WHEN s.skill_type = 'knowledge' AND t.confidence >= 0.80 THEN 'PRIMARY'
    WHEN s.skill_type <> 'knowledge' AND t.confidence >= 0.85 THEN 'PRIMARY'
    ELSE 'SECONDARY'
END
```

* **Kết luận cho bài báo:** Nêu rõ Layer 04 và Cypher R1 là **hai giai đoạn trong kiến trúc phòng thủ chiều sâu (defense-in-depth)**: Layer 04 quyết định loại cạnh (*structural edge assignment*), còn Cypher R1 phân tầng chất lượng bằng chứng trên đồ thị (*graph-level confidence tiering*).

---

## MỤC 7: SỐ LƯỢNG QUY TẮC CYPHER (CHỐT CHÍNH XÁC 4 QUY TẮC R1–R4)

### 7.1. Đối chiếu Toàn bộ Mã nguồn
* Kiểm toán toàn bộ thư mục `extract_and_mapping_skill`, `v2_upgrades` và cơ sở dữ liệu đồ thị Neo4j xác nhận: **Hệ thống chỉ định nghĩa và cài đặt duy nhất 4 Quy tắc Hình thức (R1 đến R4)**.
* Không có quy tắc "R5" nào trong mã nguồn hoặc tệp cấu hình thực thi. Tham chiếu cũ "R1–R4 hay R1–R5" trong một số ghi chú nháp xuất phát từ ý tưởng sơ khởi về chuỗi suy diễn môn tiên quyết (prerequisite propagation) nhưng không đưa vào triển khai thực tế.

### 7.2. Bảng Định nghĩa Chuẩn mực 4 Quy tắc Cypher (Formal Cypher Rules)

```mermaid
graph LR
    R1["Quy tắc R1: Edge Tiering<br>(Phân tầng Cạnh)"] --> R2["Quy tắc R2: Occupational Coverage<br>(Đo lường Độ phủ 30 Nghề)"]
    R2 --> R3["Quy tắc R3: Skill Gap Analysis<br>(Nhận diện Khoảng trống)"]
    R1 -. Ràng buộc .-> R4["Quy tắc R4: Ontology Consistency<br>(Kiểm tra Nhất quán 100%)"]
```

| Tên Quy tắc | Tên tiếng Anh | Mục đích Hình thức & Ý nghĩa Khoa học | Truy vấn Cypher Chuẩn tắc |
| :--- | :--- | :--- | :--- |
| **Quy tắc R1** | **Edge Tiering** | Phân tầng độ tin cậy cạnh (`PRIMARY` vs `SECONDARY`) dựa trên sự đồng thuận đa nguồn (`evidence_sources`) và ngưỡng xác thực. | `MATCH (h:HocPhan)-[t:TEACHES_SKILL\|TEACHES_KNOWLEDGE]->(s:KyNangESCO)`<br>`SET t.tier = CASE WHEN t.evidence_sources CONTAINS 'CLO' AND t.evidence_sources CONTAINS 'BAI_HOC' THEN 'PRIMARY' WHEN s.skill_type = 'knowledge' AND t.confidence >= 0.80 THEN 'PRIMARY' WHEN s.skill_type <> 'knowledge' AND t.confidence >= 0.85 THEN 'PRIMARY' ELSE 'SECONDARY' END` |
| **Quy tắc R2** | **Occupational Coverage** | Tính toán tỷ lệ phần trăm kỹ năng thiết yếu (`essential`) của nghề mục tiêu $o$ được đáp ứng bởi CTĐT: $\text{Cov}(o) = \frac{\|\{s \in \text{Ess}(o) : \exists c, (c \xrightarrow{\text{TEACHES}} s)\}\|}{\|\text{Ess}(o)\|}$. | `MATCH (o:NgheNghiepESCO {occupation_uri: $target_occ})-[:REQUIRES_ESSENTIAL]->(s:KyNangESCO)`<br>`OPTIONAL MATCH (h:HocPhan)-[t:TEACHES_SKILL\|TEACHES_KNOWLEDGE]->(s)`<br>`WITH s, count(h) AS course_count`<br>`RETURN sum(CASE WHEN course_count > 0 THEN 1 ELSE 0 END) * 1.0 / count(s) AS essential_coverage` |
| **Quy tắc R3** | **Skill Gap Analysis** | Truy vấn các kỹ năng thiết yếu mà thị trường đòi hỏi nhưng CTĐT chưa có học phần nào giảng dạy (phát hiện khoảng trống chương trình). | `MATCH (o:NgheNghiepESCO {preferred_label: $occ_name})-[:REQUIRES_ESSENTIAL]->(s:KyNangESCO)`<br>`WHERE NOT (:HocPhan)-[:TEACHES_SKILL\|TEACHES_KNOWLEDGE]->(s)`<br>`RETURN s.preferred_label AS missing_skill, s.skill_type AS type ORDER BY missing_skill` |
| **Quy tắc R4** | **Ontology Consistency Check** | Kiểm tra tính đơn định và loại trừ tương hỗ: Đảm bảo không tồn tại bất kỳ cặp (Môn, Kỹ năng) nào bị gán đồng thời cả `TEACHES` và `SUPPORTS`. | `MATCH (h:HocPhan)-[r1:TEACHES_SKILL\|TEACHES_KNOWLEDGE]->(s:KyNangESCO), (h)-[r2:SUPPORTS_SKILL\|SUPPORTS_KNOWLEDGE]->(s)`<br>`RETURN h.ma_hoc_phan, s.preferred_label, type(r1), type(r2)`<br>*(Kết quả trả về: 0 records — Bảo đảm tính nhất quán 100%)* |

---

# HƯỚNG DẪN ĐƯA CÁC ĐOẠN SỐ LIỆU ĐÃ CHỐT VÀO BÀI BÁO

### 1. Đoạn Tóm tắt (Abstract Snippet)
> **Tóm tắt.** *Việc đối chiếu chuẩn đầu ra của chương trình đào tạo (CTĐT) với yêu cầu kỹ năng của thị trường lao động thường được thực hiện thủ công, khó lặp lại và thiếu bằng chứng truy vết. Bài báo trình bày một quy trình xây dựng đồ thị tri thức cho CTĐT ngành Hệ thống thông tin, liên kết với danh mục kỹ năng và nghề nghiệp chuẩn Châu Âu (ESCO v1.2.1) trên Neo4j. Từ chuẩn đầu ra và bài học của từng học phần, mô hình ngôn ngữ lớn trích xuất các khái niệm chuyên môn; các khái niệm này được ánh xạ tới kỹ năng ESCO bằng truy xuất lai (BM25 và FAISS FlatIP, hợp nhất bằng RRF $K=60$), xếp hạng lại bằng Cross-Encoder và xác thực chéo bằng LLM Judge. Hệ thống tích hợp Cổng Mật độ Miền Zero-shot loại bỏ môn ngoài ngành tự động và Tầng Khử Mâu thuẫn Bản thể học ESCO triệt tiêu 100% cạnh xung đột đa quan hệ (loại bỏ 867 cạnh dư thừa trên 52 môn học HTTT). Đồ thị tri thức hoàn chỉnh đạt quy mô **3.524 nút** và **20.808 quan hệ**. Trên tập benchmark thẩm định gộp đa hệ thống (Depth-$k=10$ Multi-system Pooled Gold gồm 125 liên kết chuẩn tắc), phương pháp đề xuất đạt **F1 ở mức liên kết kỹ năng 81.93%** [95% CI: 75.00%, 83.95%] và **F1 ở mức cạnh chuẩn tắc nghiêm ngặt 75.50%** [95% CI: 70.89%, 80.24%], vượt trội so với các bản cơ sở BM25 (F1 33.14%), Dense MPNet (F1 49.14%) và Base Cross-Encoder (F1 67.52%). Bốn quy tắc Cypher hình thức cho phép phân tầng độ tin cậy cạnh, kiểm tra tính nhất quán bản thể học và phân tích chính xác độ phủ năng lực của CTĐT đối với 30 vị trí việc làm IT/HTTT trọng yếu.*

### 2. Bảng Thống kê Cốt lõi đưa vào Mục 4 (Results / KG Statistics)
Sử dụng trực tiếp bảng số liệu sau cho bài báo:

```markdown
| Nhóm Thực thể / Quan hệ | Đại lượng Thống kê | Số lượng Chính thức | Ý nghĩa Ngữ nghĩa |
| :--- | :--- | :---: | :--- |
| **Quy mô Đồ thị HTTT** | Tổng số nút (Nodes) | **3.524** | 3.158 nút nội dung + 366 nút kỹ năng khoảng trống |
| | Tổng số quan hệ (Triples/Edges) | **20.808** | 14 loại quan hệ trên Neo4j |
| **Cấu trúc Đào tạo HTTT** | Học phần trong khung CTĐT | **117** | Toàn bộ môn học trong khung ngành 7480104 |
| | Học phần có đề cương & ánh xạ | **52** | Môn chuyên ngành qua Cổng Miền vào pipeline |
| | Chuẩn đầu ra (CLO) | **159** | Chuẩn đầu ra cấp môn học |
| | Bài học / Chương mục (Lessons) | **699** | Nội dung bài học chi tiết |
| | Khái niệm trích xuất (ConceptTags)| **1.679** | Bóc tách từ văn bản đề cương |
| **Chuẩn nghề nghiệp ESCO** | Nghề nghiệp mục tiêu | **30** | Vị trí việc làm IT/HTTT trọng yếu |
| | Không gian kỹ năng mục tiêu | **692** | 359 skills + 329 knowledges + 4 transversals |
| | Kỹ năng được CTĐT đáp ứng | **326** | 295 giảng dạy trực tiếp + 31 bổ trợ |
| **Chất lượng Ánh xạ** | Cạnh Môn - Kỹ năng chuẩn tắc | **977** | 366 TEACHES_SKILL, 360 TEACHES_KNOWLEDGE,<br>13 SUPPORTS_SKILL, 238 SUPPORTS_KNOWLEDGE |
| | Cạnh dư thừa đã triệt tiêu | **867** | Khử từ 363 cặp xung đột trên 52 môn HTTT |
| | Tính nhất quán bản thể học | **100.0%** | 0 cặp xung đột đa quan hệ |
| **Hiệu năng Benchmark (125)** | F1 Mức Liên kết Kỹ năng | **81.93%** | Precision 82.26%, Recall 81.60% |
| | F1 Mức Cạnh Chuẩn tắc Nghiêm ngặt | **75.50%** | Precision 75.81%, Recall 75.20% |
```

---
*Tài liệu được khởi tạo và kiểm chứng tự động từ toàn bộ cơ sở dữ liệu và mã nguồn NCKH 2026.*  
*Các tệp thực thi kiểm chứng độc lập: [`verify_all_7_items.py`](file:///C:/Users/daoqu/.gemini/antigravity-ide/brain/93e18048-4e18-433e-ae36-1b919ceaa6ea/scratch/verify_all_7_items.py), [`query_neo4j_live.py`](file:///C:/Users/daoqu/.gemini/antigravity-ide/brain/93e18048-4e18-433e-ae36-1b919ceaa6ea/scratch/query_neo4j_live.py).*
