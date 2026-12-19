# Ghi chép kỹ thuật: Luồng gợi ý học phần theo mục tiêu nghề nghiệp

> **Mục đích:** mô tả luồng dữ liệu, xử lý, quyết định và đầu ra của hệ thống từ dữ liệu KG và hồ sơ sinh viên đến danh sách học phần gợi ý. Tài liệu tách rõ hiện trạng đã thấy trong mã nguồn với các yêu cầu/chuẩn cần giữ khi hoàn thiện.
>
> **Phạm vi:** Module COMPGCN dự đoán liên kết học phần–kỹ năng; KG hợp nhất; Recommendation Module tạo gợi ý theo người học, nghề mục tiêu và quan hệ giữa học phần. Đây là ghi chép kỹ thuật để phân tích và chốt yêu cầu, không thay thế kiểm thử hoặc xác nhận nghiệp vụ.

## 1. Mục tiêu hệ thống

Với một sinh viên `u`, chương trình đào tạo `p` và nghề mục tiêu `t`, hệ thống cần:

1. xác định những học phần thuộc chương trình mà sinh viên chưa hoàn thành;
2. ước lượng kỹ năng/kiến thức của nghề `t` mà sinh viên còn thiếu;
3. xếp hạng học phần có thể bù đắp khoảng thiếu đó;
4. bổ sung các học phần tiên quyết còn thiếu và sắp thứ tự hợp lệ;
5. giải thích đề xuất bằng bằng chứng có thể truy về KG;
6. lưu phiên bản dữ liệu, cấu hình và lần chạy để có thể tái lập kết quả.

**Nguyên tắc thiết kế:** quan hệ `học phần → kỹ năng → nghề` quyết định **giá trị nghề nghiệp**; quan hệ `học phần → học phần` quyết định **tính khả thi và thứ tự học**. Không gộp hai vai trò này thành một điểm duy nhất.

## 2. Bức tranh tổng thể

```mermaid
flowchart TD
    A["Dữ liệu chương trình, học phần, CLO, bài học, kỹ năng ESCO"] --> B["Chuẩn hóa ID, schema, chiều cạnh, provenance"]
    B --> C["KG quan sát"]
    C --> D["COMPGCN: huấn luyện link prediction"]
    D --> E["Cạnh học phần–kỹ năng dự đoán + confidence"]
    C --> F["KG hợp nhất có version"]
    E --> F
    F --> G["Snapshot đầu vào Recommendation"]
    H["Hồ sơ sinh viên"] --> I["Parse + kiểm tra checksum"]
    G --> J["Sinh ứng viên + lọc"]
    I --> J
    K["Nghề mục tiêu"] --> L["Tính nhu cầu kỹ năng"]
    G --> L
    I --> M["Tính kỹ năng đã có / còn thiếu"]
    L --> M
    J --> N["Chấm điểm phù hợp nghề"]
    M --> N
    N --> O["Đóng gói tiên quyết + rerank"]
    G --> O
    O --> P["Kết quả + evidence + warnings + manifest"]
    F --> P
```

### Tách rõ hai module

| Thành phần | Đầu vào | Công việc | Đầu ra |
|---|---|---|---|
| Module 1 — COMPGCN | KG huấn luyện, đặc trưng node, cạnh quan sát và split | Dự đoán các cạnh học phần–kỹ năng/kiến thức còn thiếu | Điểm dự đoán theo quan hệ và cặp node |
| Recommendation | KG snapshot có cạnh quan sát và tùy chọn cạnh dự đoán; hồ sơ sinh viên; nghề mục tiêu | Lọc, tính skill gap, chấm điểm, áp dụng ràng buộc tiên quyết | Danh sách môn/gói môn có thứ hạng và giải thích |

Recommendation không được xem cạnh dự đoán là sự thật đã xác nhận. Cạnh cần mang provenance và confidence; confidence phải được dùng trong điểm hoặc quyết định lọc.

## 3. Thực thể và quan hệ liên quan

### 3.1. Các thực thể chính

| Thực thể | Vai trò trong luồng |
|---|---|
| Chương trình đào tạo | Xác định tập học phần được phép đề xuất |
| Học phần | Đối tượng được lọc, chấm điểm và đề xuất |
| Kỹ năng/kiến thức ESCO | Không gian chung nối nội dung học phần với yêu cầu nghề |
| Nghề nghiệp ESCO | Mục tiêu gợi ý; cung cấp tập kỹ năng thiết yếu/tùy chọn |
| Sinh viên | Cung cấp trạng thái hoàn thành, đang học, chưa học và chương trình |
| CLO, mục tiêu, bài học, ConceptTag | Bằng chứng chi tiết về nội dung môn; chỉ nên tham gia scoring nếu có mapping hợp lệ tới kỹ năng hoặc có đánh giá chứng minh lợi ích |

### 3.2. Quan hệ và cách dùng

| Quan hệ | Ý nghĩa vận hành | Tầng sử dụng |
|---|---|---|
| `HAS_COURSE` | Chương trình có học phần | Tạo tập ứng viên |
| `BELONGS_TO` | Học phần thuộc nhóm | Bộ lọc/quy tắc chương trình |
| `TEACHES_SKILL` | Học phần dạy kỹ năng | Skill supply, scoring |
| `TEACHES_KNOWLEDGE` | Học phần dạy kiến thức | Skill/knowledge supply, scoring |
| `SUPPORTS_SKILL` | Học phần hỗ trợ kỹ năng | Skill supply, scoring với prior thấp hơn |
| `SUPPORTS_KNOWLEDGE` | Học phần hỗ trợ kiến thức | Skill/knowledge supply, scoring với prior thấp hơn |
| `REQUIRES_ESSENTIAL`, `REQUIRES_OPTIONAL` hoặc `REQUIRES_SKILL` có level | Nghề yêu cầu kỹ năng | Career demand |
| `PREREQUISITE` / `TIEN_QUYET` | Môn đích cần học môn nền trước | Ràng buộc cứng/gói môn |
| `LEARN_BEFORE` / `HOC_TRUOC` | Quan hệ khuyến nghị thứ tự học | Ưu tiên mềm, sau khi xác nhận ngữ nghĩa và chiều |
| `COREQUISITE` / `SONG_HANH` | Hai môn học đồng thời hoặc có thể song hành | Ràng buộc riêng, không coi như tiên quyết |
| `EQUIVALENT` / `TUONG_DUONG` | Môn tương đương | Không đề xuất lặp môn tương đương đã học |
| `HAS_LESSON`, `HAS_CLO`, `HAS_OBJECTIVE`, `HAS_CONCEPT`, `EVIDENCE_FOR` | Cấu trúc và bằng chứng nội dung | Giải thích/feature; không tự động coi là nhãn đúng nếu chưa kiểm chứng |

**Quy ước quan hệ học phần–học phần cần thống nhất:** trong Recommendation hiện tại, `h -> k` ở `TIEN_QUYET` được hiểu là “h cần k”; `h -> k` ở `HOC_TRUOC` được hiểu là “nên học k trước h”. Mọi nguồn dữ liệu phải được chuyển đổi về cùng quy ước trước khi chạy.

## 4. Hợp đồng dữ liệu vào

### 4.1. Knowledge Graph snapshot

Snapshot tối thiểu cần có:

| Nhóm dữ liệu | Trường tối thiểu |
|---|---|
| Học phần | `ma_hoc_phan`, tên, mô tả nếu có, tín chỉ, kỳ gợi ý |
| Chương trình | `ma_ctdt`, tên |
| Thành viên chương trình | `source_id` = chương trình, `target_id` = học phần |
| Nhóm học phần | ID nhóm, mã chương trình, loại nhóm, tín chỉ yêu cầu; cạnh học phần–nhóm |
| Nghề | URI nghề, tên, mô tả |
| Kỹ năng | URI, nhãn, loại |
| Nghề–kỹ năng | nghề, kỹ năng, level (`essential`/`optional`) |
| Học phần–kỹ năng | học phần, kỹ năng, loại quan hệ, confidence, provenance, trạng thái dự đoán/quan sát |
| Học phần–học phần | mã môn nguồn, mã môn đích, loại quan hệ, source/provenance nếu có |

Mỗi snapshot phải tạo được `kg_version` từ nội dung file hoặc manifest bất biến. Cần ghi nhận file thiếu, ID không nối được, quan hệ sai chiều, cạnh trùng và giá trị confidence không hợp lệ.

### 4.2. Cạnh dự đoán từ Module 1

Hợp đồng khuyến nghị cho từng cạnh:

```text
source_id, target_id, relation, prediction_score, confidence,
predicted, provenance, model_version, split
```

- `prediction_score`: điểm thô của decoder; không đồng nhất với xác suất.
- `confidence`: xác suất đã hiệu chỉnh, hoặc giá trị xác suất được tạo bằng quy trình được ghi rõ.
- `predicted`: cờ xác định cạnh suy luận, không phải cạnh quan sát.
- `provenance`: nguồn sinh cạnh; tối thiểu phân biệt observed/predicted.
- `model_version`, `split`: phục vụ truy vết và kiểm tra rò rỉ.
- Không đưa cạnh validation/test đã giữ lại vào graph encoder hoặc recommendation evaluation nếu mục tiêu là đo tổng quát hóa trên cạnh chưa thấy.

**Hiện trạng cần lưu ý:** `KGSnapshot.from_csv()` hiện nhận `prediction_score` hoặc `confidence` rồi áp sigmoid nếu cạnh có `predicted=true`; sau đó so với `predicted_edge_tau`. Vì vậy cần xác nhận rõ file xuất đang lưu **logit hay xác suất**. Nếu là xác suất mà vẫn sigmoid, confidence sẽ bị biến đổi sai.

### 4.3. Hồ sơ sinh viên

Hồ sơ Markdown được parse thành:

```text
student_id
program_id
current_semester
completed: course_id -> grade?
failed: course_id -> grade?
in_progress: set[course_id]
missing_required: set[course_id]
future: set[course_id]
data_warnings
```

Quy tắc nghiệp vụ:

- `completed`: đã đạt; tính vào kỹ năng đã tích lũy và thỏa tiên quyết.
- `in_progress`: được coi là thỏa tiên quyết tạm thời; hệ số đóng góp kỹ năng cấu hình bởi `rho_in_progress`.
- `failed`: chưa đạt; không đóng góp skill coverage và có thể cần gợi ý học lại.
- `missing_required`, `future`: trạng thái chương trình; không đồng nghĩa đã có kỹ năng.
- Điểm số không được diễn giải thành mastery nếu chưa có mô hình hiệu chỉnh được kiểm chứng.
- Parse phải xác thực số lượng trạng thái với checksum trong header; sai thì dừng, không tiếp tục tạo kết quả.

### 4.4. Nghề mục tiêu

- Dùng ID ổn định (ESCO URI hoặc mã nội bộ đã mapping).
- Phải tìm được nghề trong snapshot và tập kỹ năng yêu cầu.
- Mỗi kỹ năng yêu cầu có level; mặc định cấu hình hiện tại là essential = `1.0`, optional = `0.5`.
- Nghề không có skill demand hợp lệ là lỗi đầu vào/ca không chấm được; không âm thầm trả danh sách điểm 0.

## 5. Luồng xử lý Recommendation theo từng bước

### S0 — Parse và xác thực trạng thái sinh viên

1. Đọc hồ sơ.
2. Parse mã chương trình, kỳ, trạng thái môn.
3. Kiểm tra checksum và trạng thái không hợp lệ.
4. So mã học phần của hồ sơ với snapshot.
5. Đưa cảnh báo nối mã vào kết quả.

**Điều kiện dừng:** thiếu mã chương trình, header không hợp lệ, checksum lệch, trạng thái không nhận diện được.

### S1 — Nạp snapshot KG

1. Nạp CSV hoặc nguồn dữ liệu đã export.
2. Chuẩn hóa ID và tên quan hệ vào schema Recommendation.
3. Nạp chương trình, học phần, nhóm, cạnh kỹ năng, yêu cầu nghề và quan hệ học phần–học phần.
4. Nạp cạnh dự đoán nếu được bật; lọc theo ngưỡng đã cấu hình.
5. Tính `kg_version`; chạy kiểm tra integrity.

**Lưu ý hiện trạng:** code mặc định đọc snapshot trong `Recommendation_Modules/internal_neo4j_data`; không tự động đọc thư mục `pipeline-data-v2/data/export/final_kg_export_canonical`.

### S2 — Sinh tập ứng viên và lọc

Tập ban đầu:

```text
pool = courses(program_id)
       − completed
       − in_progress
       − equivalent_to_taken
```

Sau đó:

1. Loại cứng môn thuộc nhóm/tiền tố không được làm mục tiêu.
2. Tính mức liên quan sơ bộ `rel(course, career)` theo phần kỹ năng nghề được môn hỗ trợ.
3. Áp dụng chế độ lọc:
   - `rule_only`: chỉ áp dụng luật;
   - `rule+kg`: áp dụng luật và ngưỡng relevance.
4. Ghi lý do loại từng môn.
5. Môn không có cạnh skill được ghi `unscored`; không tự kết luận là không liên quan.
6. Môn tiên quyết có thể được đưa vào sau với role `prerequisite`, kể cả khi không nằm trong candidate target.

Bộ lọc phải ưu tiên recall ở giai đoạn retrieval; ngưỡng cần được chọn trên dev, không tối ưu trực tiếp trên test.

### S3 — Tính nhu cầu nghề và khoảng thiếu kỹ năng

Gọi:

- `w_t(s)`: trọng số kỹ năng `s` với nghề `t`;
- `a(c,s)`: mức cung kỹ năng `s` từ môn `c`;
- `C_u`: các môn người học đã đạt và đang học.

Hiện thực GAP dùng:

```text
a(c,s) = max_r [edge_type_weight(r) × confidence(c,r,s)]
K_u(s) = 1 − Π_{c ∈ C_u} (1 − rho_c × a(c,s))
remaining_t,u(s) = w_t(s) × (1 − K_u(s))
gain(c | u,t) = Σ_s remaining_t,u(s) × a(c,s) / Σ_s w_t(s)
```

Trong đó `rho_c = 1` cho môn đã đạt và cấu hình `rho_in_progress` cho môn đang học. Môn rớt không được tính là đã có kỹ năng.

Thiết lập hiện tại trong `recommend_config.json`:

| Quan hệ học phần–kỹ năng | Trọng số |
|---|---:|
| `TEACHES_SKILL` | 1.0 |
| `TEACHES_KNOWLEDGE` | 0.8 |
| `SUPPORTS_SKILL` | 0.6 |
| `SUPPORTS_KNOWLEDGE` | 0.4 |

Các trọng số này là **prior cấu hình**, chưa phải trọng số đã được học/kiểm chứng chuyên gia. Phải xem là siêu tham số và đánh giá độ nhạy.

### S4 — Chấm điểm ứng viên

Các scorer hiện có:

| Method | Điểm cơ sở | Mục đích |
|---|---|---|
| `gap` | Skill gap còn lại mà môn có thể bù | Baseline KG không học; nhạy với trạng thái sinh viên |
| `sbert` | Cosine văn bản môn–nghề | Baseline ngữ nghĩa không dùng cấu trúc KG |
| `embed_cosine` | Cosine embedding học phần–nghề từ Module 2 | Đánh giá biểu diễn học được; cần embedding/version hợp lệ |

`score` biểu diễn mức phù hợp cơ sở; `gain` trong kết quả là utility biên ở giai đoạn rerank. Không so sánh trị tuyệt đối của các scorer khác nhau nếu chưa hiệu chỉnh thang điểm; ưu tiên so sánh thứ hạng và metric ngoại tại.

### S5 — Rerank và áp dụng quan hệ học phần

1. Tính bao đóng bắc cầu `TIEN_QUYET` chưa thỏa cho mỗi mục tiêu.
2. Kiểm tra độ sâu tối đa cấu hình.
3. Tạo bundle gồm môn mục tiêu và các tiên quyết chưa đạt.
4. Nếu bundle không vừa giới hạn `K`, bỏ qua bundle đó và thử lựa chọn khác.
5. Sắp xếp tiên quyết trước môn mục tiêu.
6. Dùng `bundle_beta` để cân bằng điểm mục tiêu với điểm các môn bị kéo theo.
7. `HOC_TRUOC` được xử lý như quan hệ mềm, có penalty nếu môn khuyến nghị trước chưa được thỏa.
8. Loại trùng tương đương; gắn cờ phụ thuộc môn đang học, retake, chain bị cắt, corequisite.
9. Với GAP, chỉ đưa target có marginal gain dương.

**Chuẩn quan trọng:** môn tiên quyết là điều kiện lộ trình, không được trình bày như bằng chứng trực tiếp rằng nó phù hợp nghề. Trong output cần phân biệt role `target` và `prerequisite`.

### S6 — Giải thích và tạo kết quả

Mỗi mục nên có:

- `rank`, `bundle`, `role`, `course_id`, `course_name`;
- `score`, `gain`;
- `unmet_prerequisites`, `required_for`, `corequisite`, `flags`;
- `evidence`: các kỹ năng đóng góp, nhãn kỹ năng, quan hệ, confidence/provenance, level của nghề;
- cảnh báo dữ liệu, môn bị loại, gap trước/sau, ID snapshot và run.

Không tạo lý do ngôn ngữ tự nhiên không có bằng chứng nền. Mỗi giải thích cần truy ngược được ít nhất:

```text
Học phần --[TEACHES/SUPPORTS + confidence]--> Kỹ năng
Kỹ năng --[REQUIRES_ESSENTIAL/OPTIONAL]--> Nghề
```

### S7 — Lưu batch và khả năng tái lập

Mỗi lần chạy batch cần lưu:

- `run_id`, `algorithm_version`, method;
- `kg_version`;
- hash cấu hình và filter config;
- hash mã nguồn;
- phiên bản môi trường;
- số ca thành công/thất bại và lỗi chi tiết;
- full report có evidence và short report rút gọn.

Không ghi đè cùng `version/run_id`. Lỗi từng ca phải được ghi vào manifest, không biến thành kết quả thành công giả.

## 6. Hợp đồng đầu ra

### 6.1. Cấu trúc cấp cao

```json
{
  "student_id": "student_...",
  "career": "occupation-uri",
  "career_name": "Tên nghề",
  "method": "gap",
  "kg_version": "kg-...",
  "run_id": "",
  "recommendations": [],
  "gap": {
    "before": 0.0,
    "after_top_k": 0.0
  },
  "excluded": [],
  "program_gaps": [],
  "data_warnings": []
}
```

### 6.2. Cấu trúc một recommendation

```json
{
  "rank": 1,
  "bundle": 1,
  "role": "target",
  "course_id": "IT6204",
  "course_name": "Tên học phần",
  "score": 0.0,
  "gain": 0.0,
  "unmet_prerequisites": [],
  "required_for": [],
  "corequisite": [],
  "flags": [],
  "evidence": []
}
```

### 6.3. Bất biến đầu ra

- Không đề xuất môn đã đạt hoặc đang học như target/prerequisite chưa đạt.
- Mọi tiên quyết chưa thỏa của target phải được xử lý theo chính sách rõ ràng: đưa vào bundle hoặc báo không khả thi.
- Thứ tự trong bundle phải là tiên quyết trước môn đích.
- `K` đếm toàn bộ môn trong output, bao gồm cả prerequisite.
- Môn không đủ dữ liệu không bị loại im lặng; cần `unscored`/warning.
- Output phải mang `kg_version` và method; batch report phải mang `run_id`.
- Evidence không được chứa cạnh validation/test bị giữ lại trong đánh giá.

## 7. Chuẩn dữ liệu, chất lượng và an toàn khoa học

### 7.1. Chuẩn hóa schema

Các bộ dữ liệu hiện không đồng nhất tên quan hệ:

| KG export canonical | Tên được Recommendation loader đọc |
|---|---|
| `PREREQUISITE` | `TIEN_QUYET` |
| `LEARN_BEFORE` | `HOC_TRUOC` |
| `HAS_COURSE` | `HAS_COURSE` |
| `BELONGS_TO` | `BELONGS_TO` |
| `REQUIRES_ESSENTIAL` / `REQUIRES_OPTIONAL` | `REQUIRES_SKILL` với trường level trong loader |

Cần viết/định nghĩa mapping adapter một lần, có test chiều cạnh; không đổi tên thủ công ở nhiều nơi. Không giả định hai quan hệ tương ứng hoàn toàn cho tới khi xác nhận semantics, chiều cạnh và loại dữ liệu.

### 7.2. Provenance và confidence

- Cạnh quan sát, cạnh do LLM/trích xuất, cạnh đã xác thực và cạnh dự đoán phải phân biệt.
- Không mặc định confidence = 1 nếu không có cơ sở.
- Kiểm tra giá trị confidence nằm trong `[0,1]`; lỗi phải báo rõ.
- Cạnh dự đoán phải qua calibration/threshold chọn trên dev.
- Ghi nguồn, phiên bản model/pipeline và thời điểm tạo nếu dữ liệu hỗ trợ.

### 7.3. Chống leakage

- Chia cạnh theo fold/split trước khi tạo graph encoder và feature phụ thuộc cạnh.
- Cạnh held-out và cạnh đảo chiều tương ứng không được lọt vào graph huấn luyện.
- Không đánh giá hệ thống trên nhãn được tạo trực tiếp từ đúng các cạnh đã dùng để tính điểm.
- Nếu dùng predicted edge từ Module 1, phải báo cáo cả biến thể chỉ dùng observed edges và phân tích độ nhạy theo threshold.

### 7.4. Cold-start và độ phủ

- Báo riêng kết quả cho học phần có/không có cạnh kỹ năng.
- Báo coverage của mã học phần hồ sơ sinh viên nối được vào KG.
- Không dùng ID embedding làm giải pháp duy nhất nếu yêu cầu hỗ trợ học phần mới.
- Với bài học: snapshot được kiểm tra có 1.567 Lesson, đều có tiêu đề, nhưng không có mô tả tóm tắt; `HAS_LESSON` nối 69 học phần. Trong snapshot đã kiểm tra, Lesson không xuất hiện làm đầu/cuối trong các file `HAS_CONCEPT` và `EVIDENCE_FOR`. Vì vậy Lesson chưa phải tín hiệu đủ để scoring đến khi được nối bằng evidence có kiểm chứng.

## 8. Đánh giá bắt buộc

### 8.1. Chất lượng xếp hạng

- Thu nhãn relevance độc lập từ giảng viên, ví dụ graded relevance `0–3`.
- Dùng pooling các kết quả từ nhiều baseline để giảm thiên lệch chỉ chấm kết quả của một phương pháp.
- Người chấm dựa trên syllabus/đề cương gốc, không nhìn score hay cạnh do mô hình tạo.
- Metric đề xuất: nDCG@K, MAP, Precision/Recall@K; báo macro theo nghề và khoảng tin cậy/kiểm định phù hợp.

### 8.2. Chất lượng lộ trình

- Tỷ lệ vi phạm tiên quyết khi bật rule: **0**.
- Báo riêng số ca có ít nhất một prerequisite chưa thỏa.
- Đếm bundle size, số môn bị kéo theo, độ sâu chuỗi và trường hợp không thể đáp ứng K.
- Báo lỗi chu trình tiên quyết như lỗi KG; không tự bẻ chu trình để tạo lịch hợp lệ giả.

### 8.3. Baseline và ablation

Tối thiểu:

1. SBERT course–career (không KG);
2. GAP trên cạnh observed;
3. GAP trên KG mở rộng (observed + predicted);
4. embedding cosine;
5. từng hệ bật/tắt prerequisite rerank;
6. ablation bỏ quan hệ học phần–học phần;
7. ablation bỏ từng loại quan hệ course–skill;
8. độ nhạy confidence/threshold và edge provenance.

So sánh trên cùng tập ứng viên và cùng điều kiện đánh giá khi mục tiêu là đo scorer. Nếu bộ lọc có dùng KG thì phải công bố vì baseline không-KG có thể được hưởng lợi gián tiếp.

## 9. Hiện trạng mã nguồn và khoảng cách cần xử lý

| Hạng mục | Hiện trạng quan sát được | Việc cần xác nhận/hoàn thiện |
|---|---|---|
| Orchestration | `Pipeline.run()` thực hiện parse → coverage warnings → candidates → scorer → rerank → output | Bổ sung kiểm định đầu vào KG và lỗi snapshot rõ ràng |
| Snapshot | Mặc định đọc `Recommendation_Modules/internal_neo4j_data` | Chốt nguồn canonical và quy trình đồng bộ/export |
| Quan hệ HP–HP | Loader đọc `rel_TIEN_QUYET.csv`, `rel_HOC_TRUOC.csv`, `rel_SONG_HANH.csv`, `rel_TUONG_DUONG.csv` | Adapter từ tên canonical `PREREQUISITE`/`LEARN_BEFORE`; test chiều và mapping |
| Cạnh dự đoán | Loader đọc cờ `predicted`; sigmoid `prediction_score` hoặc `confidence`; lọc theo tau | Chốt trường nào là logit hay xác suất, tránh sigmoid hai lần |
| Scorer GAP | Có noisy-OR, edge-type weights, career level weights và marginal utility | Các trọng số mặc định cần xem là prior; đánh giá/ablation |
| Scorer SBERT | Có fallback TF-IDF nếu không load được SentenceTransformer | Manifest phải nêu backend thực tế để không nhầm kết quả SBERT với fallback |
| Embedding scorer | Có kiểm tra metadata version; strict mode cấu hình được | Trong nghiên cứu cần strict version và ghi model/run/version |
| Output | Pipeline dựng trường `excluded` trong schema | `OutputSchema.to_dict()` hiện không serialize trường `excluded`; cần sửa trước khi xem JSON là hợp đồng đầu ra đầy đủ |
| Lesson | Có title và HAS_LESSON; không có summary trong snapshot kiểm tra | Chưa dùng Lesson để chấm điểm cho tới khi nối lesson–concept/skill/evidence |
| Tính lặp lại | Batch lưu kg/config/code hashes và run manifest | Kiểm tra từng lỗi batch và bảo đảm output không bị ghi đè |

Các đường dẫn mã tham chiếu:

- [pipeline.py](./recommendation_module/pipeline.py)
- [state.py](./recommendation_module/state.py)
- [kg_client.py](./recommendation_module/kg_client.py)
- [candidates.py](./recommendation_module/candidates.py)
- [scorers/gap.py](./recommendation_module/scorers/gap.py)
- [scorers/sbert.py](./recommendation_module/scorers/sbert.py)
- [scorers/embed_cosine.py](./recommendation_module/scorers/embed_cosine.py)
- [rerank.py](./recommendation_module/rerank.py)
- [schema.py](./recommendation_module/schema.py)
- [run_batch.py](./recommendation_module/run_batch.py)
- [COMPGCN model.py](../COMPGCN/src_models/model.py)

## 10. Các quyết định cần chốt trước khi coi luồng là chuẩn

- [ ] Một thư mục/export snapshot chính thức; có version và quy trình cập nhật.
- [ ] Mapping canonical relation → recommendation relation, bao gồm chiều cạnh.
- [ ] Chính xác nghĩa của `PREREQUISITE` và `LEARN_BEFORE`; xử lý các cặp trùng loại quan hệ.
- [ ] Trường confidence của Module 1 là logit, xác suất thô hay xác suất đã calibration.
- [ ] Cạnh observed nào đã xác thực; ý nghĩa confidence của từng nguồn.
- [ ] Chính sách môn rớt, môn đang học, học lại và môn tương đương.
- [ ] Chính sách khi chuỗi tiên quyết vượt độ sâu, có chu trình hoặc bundle vượt K.
- [ ] Chốt nhãn độc lập và giao thức đánh giá theo nghề/sinh viên.
- [ ] Quyết định có dùng Lesson/CLO/ConceptTag trong scoring hay chỉ dùng giải thích.
- [ ] Sửa hợp đồng JSON để `excluded`, warnings và metadata cần thiết thực sự được xuất.

## 11. Tiêu chí nghiệm thu tối thiểu

Luồng được xem là sẵn sàng cho đánh giá khi:

1. Snapshot kiểm tra được node/edge count, mapping ID, chiều cạnh và `kg_version`.
2. Hồ sơ lỗi checksum bị dừng với lỗi có thể hiểu; không tạo recommendation.
3. Môn hoàn thành/đang học không xuất hiện như môn cần học.
4. Prerequisite chưa đạt được đưa vào trước môn đích hoặc có trạng thái không khả thi rõ ràng.
5. Mỗi recommendation có role, score/gain và thông tin bundle nhất quán.
6. Các cạnh predicted có provenance/confidence; ngưỡng và phép chuyển score được kiểm thử.
7. Evidence truy được từ course qua skill tới career; không tạo lời giải thích không có cạnh hỗ trợ.
8. JSON xuất đủ trường theo schema đã công bố, bao gồm excluded và warnings.
9. Batch lưu manifest với hash/version và kết quả có thể tái lập trên cùng snapshot, config, code.
10. Chất lượng được đánh giá trên nhãn độc lập; metric lộ trình và metric xếp hạng được báo cáo riêng.

## 12. Tóm tắt luồng chuẩn

```text
Nguồn dữ liệu
  → chuẩn hóa schema/ID/chiều/provenance
  → KG observed
  → Module 1 dự đoán course–skill (đánh giá tách biệt, xuất confidence)
  → hợp nhất thành KG snapshot có version
  → parse và validate sinh viên
  → lấy môn thuộc CTĐT chưa hoàn thành
  → lọc theo quy tắc và relevance
  → tính career demand và student skill gap
  → scorer xếp hạng target courses
  → thêm prerequisite, kiểm tra thứ tự và giới hạn K
  → tạo evidence, excluded, warnings, gap summary
  → JSON/batch manifest có version, hash, run ID
  → đánh giá ranking bằng nhãn chuyên gia và đánh giá pathway bằng constraint
```

**Kết luận kỹ thuật:** phần quyết định chất lượng hệ thống không chỉ là encoder GNN. Cần giữ đúng hợp đồng dữ liệu, xác thực quan hệ học phần, tránh leakage, đo skill gap theo trạng thái từng sinh viên, bảo đảm prerequisite khả thi và đánh giá bằng nhãn độc lập. Nếu một trong các khâu đó không đạt, điểm embedding hoặc link prediction cao chưa đủ để kết luận gợi ý tốt.
