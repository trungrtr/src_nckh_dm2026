# CƠ SỞ TOÁN HỌC, THUẬT TOÁN VÀ ĐỘ ĐO THỐNG KÊ CỦA ĐƯỜNG ỐNG DỮ LIỆU (PIPELINE-DATA-V2)
## Đề tài NCKH 2026: Xây dựng Đồ thị Tri thức Đào tạo và Đối sánh Kỹ năng Nghề nghiệp ESCO
*Tài liệu học thuật chuẩn hóa phục vụ thuyết minh nghiệm thu đề tài NCKH, viết bài báo khoa học và luận văn*

---

## MỤC LỤC
1. [Mô hình hóa Bài toán Hình thức (Formal Problem Formulation)](#1-mô-hình-hóa-bài-toán-hình-thức-formal-problem-formulation)
2. [Tầng Bằng chứng & Trọng số Chất lượng Văn bản (Evidence Quality Weighting)](#2-tầng-bằng-chứng--trọng-số-chất-lượng-văn-bản-evidence-quality-weighting)
3. [Mô hình Trích xuất Khái niệm & Thực thể (Mention & Concept Extraction)](#3-mô-hình-trích-xuất-khái-niệm--thực-thể-mention--concept-extraction)
4. [Động cơ Truy xuất Lai Đa kênh (Hybrid Multi-Channel Retrieval)](#4-động-cơ-truy-xuất-lai-đa-kênh-hybrid-multi-channel-retrieval)
   - 4.1. Kênh Truy xuất Từ vựng Thưa BM25 (Sparse Lexical Retrieval)
   - 4.2. Kênh Truy xuất Vector Ngữ nghĩa Dày FAISS (Dense Semantic Retrieval)
   - 4.3. Kênh Ánh xạ Trực tiếp và Truy xuất Theo Khái niệm (Per-Concept Retrieval)
   - 4.4. Thuật toán Hợp nhất Thứ hạng RRF (Reciprocal Rank Fusion) & Chứng minh Toán học
5. [Tầng Xếp hạng Sâu Cross-Encoder & Tối ưu Điểm Kết hợp (Deep Reranking)](#5-tầng-xếp-hạng-sâu-cross-encoder--tối-ưu-điểm-kết-hợp-deep-reranking)
6. [Hệ Thống Phân tầng Quyết định & Rào chắn An toàn (Tier Routing & Guardrails)](#6-hệ-thống-phân-tầng-quyết-định--rào-chắn-an-toàn-tier-routing--guardrails)
7. [Tầng Xác thực Chéo LLM-as-a-Judge (Evidence-Gated Verification)](#7-tầng-xác-thực-chéo-llm-as-a-judge-evidence-gated-verification)
8. [Quy tắc Suy luận Hình thức Cypher & Phân tích Đào tạo (Curriculum Analytics)](#8-quy-tắc-suy-luận-hình-thức-cypher--phân-tích-đào-tạo-curriculum-analytics)
   - 8.1. Quy tắc R2: Đo lường Độ phủ Kỹ năng Nghề nghiệp (Occupational Coverage)
   - 8.2. Quy tắc R3: Xác định Khoảng trống Đào tạo (Skill Gap Identification)
   - 8.3. Giả định Thế giới Đóng (Closed-World Assumption - CWA)
9. [Hệ Thống Độ đo Đánh giá Thực nghiệm & Ý nghĩa Thống kê (Evaluation Metrics & Statistics)](#9-hệ-thống-độ-đo-đánh-giá-thực-nghiệm--ý-nghĩa-thống-kê-evaluation-metrics--statistics)
   - 9.1. Chỉ số Đồng thuận Chuyên gia Cohen's Kappa ($\kappa$)
   - 9.2. Độ đo Truy xuất & Xếp hạng: Recall@K và MRR
   - 9.3. Độ đo Mức Cạnh Đồ thị: Strict Edge vs. Relaxed Skill (Precision, Recall, F1)
   - 9.4. Khoảng Tin cậy Phi tham số 95% Bootstrap Confidence Intervals (Bootstrap CI)
10. [Bảng Tra cứu Tham số Toàn cục & Mã nguồn Đối ứng](#10-bảng-tra-cứu-tham-số-toàn-cục--mã-nguồn-đối-ứng)

---

## 1. MÔ HÌNH HÓA BÀI TOÁN HÌNH THỨC (FORMAL PROBLEM FORMULATION)

### 1.1. Định nghĩa Không gian Thực thể
Cho một chương trình đào tạo đại học $\mathcal{P}$ (ví dụ: CTĐT Hệ thống Thông tin `7480104`), ta định nghĩa:
- Tập hợp các học phần thuộc chương trình:
  $$C = \{c_1, c_2, \dots, c_{|C|}\}$$
- Mỗi học phần $c \in C$ được cấu thành bởi một tập hữu hạn các đơn vị bằng chứng văn bản (Evidence Units) $E(c)$:
  $$E(c) = \{e_1, e_2, \dots, e_{|E(c)|}\}$$
- Không gian phân loại kỹ năng chuẩn hóa Châu Âu (ESCO Taxonomy) bao gồm tập hợp các năng lực $\mathcal{S}_{\text{ESCO}}$ (Skills & Competences) và tập hợp các kiến thức $\mathcal{K}_{\text{ESCO}}$ (Knowledge):
  $$K_{\text{ESCO}} = \mathcal{S}_{\text{ESCO}} \cup \mathcal{K}_{\text{ESCO}}, \quad \mathcal{S}_{\text{ESCO}} \cap \mathcal{K}_{\text{ESCO}} = \emptyset$$
- Tập hợp danh mục nghề nghiệp mục tiêu định trước (Target ICT Occupations):
  $$O = \{o_1, o_2, \dots, o_{|O|}\}$$
  Mỗi vị trí nghề nghiệp $o \in O$ đòi hỏi hai tập con kỹ năng/kiến thức chuẩn:
  - Tập kỹ năng thiết yếu (Essential requirements): $\text{Ess}(o) \subseteq K_{\text{ESCO}}$
  - Tập kỹ năng tùy chọn (Optional requirements): $\text{Opt}(o) \subseteq K_{\text{ESCO}}$

### 1.2. Mục tiêu Bài toán Ánh xạ (Graph Mapping Objective)
Mục tiêu của hệ thống đường ống dữ liệu (`pipeline-data-v2`) là thiết lập một đồ thị con tri thức ánh xạ có trọng số và có hướng $\mathcal{G}_{\text{map}} = (V_{\text{map}}, \mathcal{E}_{\text{map}})$, trong đó:
- $V_{\text{map}} \subseteq C \cup K_{\text{ESCO}}$
- $\mathcal{E}_{\text{map}} \subseteq C \times \mathcal{R}_{\text{target}} \times K_{\text{ESCO}}$
- $\mathcal{R}_{\text{target}} = \{\text{TEACHES\_SKILL}, \text{TEACHES\_KNOWLEDGE}, \text{SUPPORTS\_SKILL}, \text{SUPPORTS\_KNOWLEDGE}\}$

Mỗi cạnh ánh xạ tri thức $e_{\text{map}} = (c, r, k) \in \mathcal{E}_{\text{map}}$ mang một bộ thuộc tính suy luận $\text{Attr}(e_{\text{map}})$ gồm:
$$\text{Attr}(e_{\text{map}}) = \langle \text{conf}, \text{tier}, E_{\text{provenance}}, \text{method} \rangle$$
trong đó:
- $\text{conf} \in [0, 1]$: Điểm số tin cậy tổng hợp (Combined Confidence Score).
- $\text{tier} \in \{\text{PRIMARY}, \text{SECONDARY}\}$: Mức độ ưu tiên sư phạm (Primary tương ứng quan hệ `TEACHES_*`, Secondary tương ứng quan hệ `SUPPORTS_*`).
- $E_{\text{provenance}} \subseteq E(c)$: Tập các định danh bằng chứng gốc trực tiếp sinh ra và bảo chứng cho liên kết.
- $\text{method}$: Chuỗi định danh phương pháp luận và các mô hình tham gia gán nhãn.

---

## 2. TẦNG BẰNG CHỨNG & TRỌNG SỐ CHẤT LƯỢNG VĂN BẢN (EVIDENCE QUALITY WEIGHTING)

Trong dữ liệu đề cương học thuật thực tế, các đoạn văn bản có độ phong phú thông tin và mức độ bảo chứng sư phạm không tương đương nhau. Mô hình đề xuất cơ chế phân lớp và hàm trọng số chất lượng bằng chứng $w(e)$ nhằm lượng hóa mức độ tin cậy của thông tin đầu vào.

### 2.1. Phân hoạch Không gian Bằng chứng
Tập bằng chứng của mỗi học phần $E(c)$ được phân hoạch thành 4 lớp cấu trúc rời nhau:
$$E(c) = E_{\text{MO\_TA}}(c) \cup E_{\text{MUC\_TIEU}}(c) \cup E_{\text{CLO}}(c) \cup E_{\text{BAI\_HOC}}(c)$$

### 2.2. Hàm Trọng số Bằng chứng (Evidence Weight Function)
Trọng số chất lượng bằng chứng $w(e) \in (0, 1]$ được xác định tất định theo bảng quy tắc thực nghiệm đã kiểm chuẩn (được cài đặt trong [layer_005_evidence_builder.py](file:///d:/NCKH_2026/src/pipeline-data-v2/src/transform/esco-skill-mapping/src/teaches_skill_pipeline_B/layers/layer_005_evidence_builder.py)):

$$w(e) = \begin{cases}
1.00, & \text{nếu } e \in E_{\text{BAI\_HOC}} \land \text{richness}(e) = \text{full} \\
0.30, & \text{nếu } e \in E_{\text{BAI\_HOC}} \land \text{richness}(e) = \text{title\_only} \\
0.90, & \text{nếu } e \in E_{\text{CLO}} \land \text{subtype}(e) = \text{KIEN\_THUC} \\
0.85, & \text{nếu } e \in E_{\text{CLO}} \land \text{subtype}(e) = \text{KY\_NANG} \text{ (hoặc CLO mặc định)} \\
0.20, & \text{nếu } e \in E_{\text{CLO}} \land \text{subtype}(e) = \text{TU\_CHU\_TRACH\_NHIEM} \\
0.70, & \text{nếu } e \in E_{\text{MUC\_TIEU}} \land \text{subtype}(e) = \text{KIEN\_THUC} \\
0.65, & \text{nếu } e \in E_{\text{MUC\_TIEU}} \land \text{subtype}(e) = \text{KY\_NANG} \\
0.15, & \text{nếu } e \in E_{\text{MUC\_TIEU}} \land \text{subtype}(e) = \text{TU\_CHU\_TRACH\_NHIEM} \\
0.25, & \text{nếu } e \in E_{\text{MO\_TA}}
\end{cases}$$

> **Ý nghĩa sư phạm:** 
> - Chuẩn đầu ra (CLO) và Mục tiêu học phần mang tính pháp lý sư phạm cao nhất và được viết bằng cấu trúc năng lực chuẩn, do đó nhận trọng số $0.65 \div 0.90$.
> - Trong thực tế cơ sở dữ liệu đề cương, đa số bài học (`BAI_HOC`) chỉ có tên đề mục mà không có mô tả chi tiết (`title_only`), vì vậy chỉ nhận trọng số hỗ trợ $0.30$, ngăn chặn hiện tượng một kỹ năng ESCO được chấp nhận chỉ dựa trên một tiêu đề bài giảng ngắn mà không có chuẩn đầu ra xác nhận.

### 2.3. Bộ lọc Kháng Văn bản Rập khuôn & Độ loãng Đề cương (Boilerplate & Sparsity Ratio)
Nhiều đề cương chứa các câu khẩu hiệu rập khuôn mang tính thái độ chung (ví dụ: *"chủ động tự học"*, *"tinh thần học tập nghiêm túc"*, *"viết báo cáo"*). Hệ thống thiết lập tập mẫu chính quy $\mathcal{P}_{\text{boilerplate}}$:
$$\text{is\_boilerplate}(e) = \mathbb{I}\left(\exists p \in \mathcal{P}_{\text{boilerplate}} : \text{RegexMatch}(p, \text{text}(e)) = \text{True}\right)$$

Tỷ lệ loãng đề cương (Course Sparsity Ratio) của học phần $c$:
$$\rho_{\text{sparse}}(c) = \frac{\sum_{e \in E(c)} \mathbb{I}(\text{is\_boilerplate}(e) = \text{True})}{|E(c)|}$$

Nếu $\rho_{\text{sparse}}(c) > 0.60$, học phần $c$ được gắn cờ `sparse_syllabus`. Khi đó, các điều kiện sàng lọc ứng viên ở các tầng sau sẽ kích hoạt quy chế nghiêm ngặt đặc biệt (Cap & Threshold Guardrails).

---

## 3. MÔ HÌNH TRÍCH XUẤT KHÁI NIỆM & THỰC THỂ (MENTION & CONCEPT EXTRACTION)

Để tối đa hóa Recall và tránh ảo giác, Tầng 1 triển khai kiến trúc lai kết hợp giữa Ensemble NLP và mô hình ngôn ngữ lớn (LLM).

### 3.1. Phân loại Token Chuyên biệt ESCOXLM-R (Token Classification Head)
Cho chuỗi token đầu vào $\mathbf{x} = (x_1, x_2, \dots, x_T)$ của một đơn vị bằng chứng $e$:
Mô hình `ESCOXLM-R` (dựa trên backbone đa ngữ XLM-RoBERTa) xuất ra phân phối xác suất trên không gian nhãn $BIO$ cho từng vị trí token $t$:
$$P(y_t = l \mid \mathbf{x}) = \text{Softmax}\left(\mathbf{W}_{\text{head}} \mathbf{h}_t + \mathbf{b}_{\text{head}}\right)_l$$
trong đó $\mathbf{h}_t \in \mathbb{R}^{d}$ là vector biểu diễn ẩn thứ $t$, $\mathbf{W}_{\text{head}}$ là ma trận trọng số chiếu nhãn.
Hệ thống sử dụng song song 2 checkpoint token-classification độc lập:
1. `jjzha/escoxlmr_skill_extraction`: Trích xuất cụm kỹ năng ($\text{head} = \text{skill}$).
2. `jjzha/escoxlmr_knowledge_extraction`: Trích xuất cụm kiến thức ($\text{head} = \text{knowledge}$).

### 3.2. Trích xuất Cụm Khái niệm bằng LLM có Ràng buộc Hình thức (Constrained Zero-Shot LLM)
Để bổ trợ cho các thực thể mang tính ngữ cảnh rộng, mô hình Gemini (Zero-shot Batching) nhận chuỗi prompt có cấu trúc và sinh tập các cụm từ danh từ $\mathcal{M}_{\text{LLM}}(e)$:
$$\mathcal{M}_{\text{LLM}}(e) = \{m \mid \text{Length}(m) \in [2, 6] \text{ words}, \; \text{POS}(m) = \text{NounPhrase}, \; \text{Verbs}(m) \cap \mathcal{V}_{\text{cognitive}} = \emptyset\}$$
trong đó $\mathcal{V}_{\text{cognitive}} = \{\text{"understand"}, \text{"apply"}, \text{"know"}, \text{"analyze"}, \dots\}$ là tập các động từ nhận thức bị cấm trích xuất.

---

## 4. ĐỘNG CƠ TRUY XUẤT LAI ĐA KÊNH (HYBRID MULTI-CHANNEL RETRIEVAL)

Sau khi thu thập tập các chuỗi thực thể $\mathcal{M}(c) = \bigcup_{e \in E(c)} \mathcal{M}(e)$, hệ thống quét trên toàn bộ cơ sở dữ liệu kỹ năng ESCO thông qua 3 kênh tìm kiếm độc lập.

```
                      Query / Mention (m)
                               │
         ┌─────────────────────┼─────────────────────┐
         ▼                     ▼                     ▼
   Kênh 1: BM25          Kênh 2: FAISS        Kênh 3: Direct
(Từ vựng chính xác)    (Ngữ nghĩa Dense)    (esco-extract-skill)
   Score_BM25(m, d)       cos(v_m, v_d)         Score_direct
         │                     │                     │
         └─────────────────────┼─────────────────────┘
                               ▼
            Thuật toán Hợp nhất Thứ hạng RRF
                   RRF_Score(k) = Σ 1/(K + rank_i(k))
                               │
                               ▼
               Top-K Ứng viên ESCO Hợp nhất
```

### 4.1. Kênh Truy xuất Từ vựng Thưa BM25 (Sparse Lexical Retrieval)
Truy xuất theo từ khóa dựa trên giải thuật **Okapi BM25** trên trường văn bản hợp nhất của ESCO $d_k = (\text{preferred\_label} \oplus \text{alt\_labels} \oplus \text{description})$:

$$\text{Score}_{\text{BM25}}(q, d_k) = \sum_{t \in q \cap d_k} \text{IDF}(t) \cdot \frac{f(t, d_k) \cdot (k_1 + 1)}{f(t, d_k) + k_1 \cdot \left(1 - b + b \cdot \frac{|d_k|}{\text{avgdl}}\right)}$$

trong đó:
- $f(t, d_k)$ là tần số xuất hiện của từ tố $t$ trong tài liệu $d_k$.
- $|d_k|$ là độ dài văn bản của khái niệm ESCO thứ $k$, $\text{avgdl}$ là độ dài văn bản trung bình của toàn bộ kho từ điển ESCO.
- $k_1 = 1.5, b = 0.75$ là các siêu tham số chuẩn hóa.
- Nghịch đảo tần số tài liệu $\text{IDF}(t)$ được tính theo công thức làm mượt chuẩn:
  $$\text{IDF}(t) = \ln\left(1 + \frac{N - n(t) + 0.5}{n(t) + 0.5}\right)$$
  với $N$ là tổng số khái niệm ESCO và $n(t)$ là số lượng khái niệm chứa từ $t$.

### 4.2. Kênh Truy xuất Vector Ngữ nghĩa Dày FAISS (Dense Semantic Retrieval)
Sử dụng mô hình Sentence-Transformers `paraphrase-multilingual-mpnet-base-v2` (hoặc `all-MiniLM-L6-v2`) để mã hóa ngữ nghĩa câu truy vấn và văn bản kỹ năng ESCO thành các vector dày trong không gian Euclid $\mathbb{R}^{d_{\text{emb}}}$ ($d_{\text{emb}} = 768$ hoặc $384$):
$$\mathbf{v}_q = \text{Pool}\left(\text{TransformerEncoder}(q)\right), \quad \mathbf{v}_k = \text{Pool}\left(\text{TransformerEncoder}(d_k)\right)$$

Sau khi chuẩn hóa vector theo chuẩn $L_2$ ($\tilde{\mathbf{v}} = \frac{\mathbf{v}}{\|\mathbf{v}\|_2}$), độ đo tương đồng Cosine tương đương với tích vô hướng:
$$\text{Score}_{\text{Dense}}(q, d_k) = \cos(\mathbf{v}_q, \mathbf{v}_k) = \langle \tilde{\mathbf{v}}_q, \tilde{\mathbf{v}}_k \rangle = \sum_{j=1}^{d_{\text{emb}}} \tilde{v}_{q, j} \cdot \tilde{v}_{k, j}$$

Việc tìm kiếm Top-K vector lân cận gần nhất được thực hiện với độ phức tạp thời gian tối ưu $\mathcal{O}(\log N)$ thông qua chỉ mục không gian `FAISS IndexFlatIP` / `IndexIVFFlat`.

### 4.3. Kênh Ánh xạ Trực tiếp và Truy xuất Theo Khái niệm (Per-Concept Retrieval)
- Kênh `esco-extract-skill` quét đối sánh trực tiếp bề mặt chuỗi từ vựng với bảng từ đồng nghĩa chuẩn hóa, trả về trực tiếp danh sách ứng viên ESCO đã có URI.
- Chế độ Per-Concept Retrieval kích hoạt việc sử dụng từng node `ConceptTag` trích xuất được làm truy vấn độc lập, ngăn ngừa việc bỏ sót các kỹ năng ẩn (implicit competencies) vốn không xuất hiện thành câu hoàn chỉnh.

### 4.4. Thuật toán Hợp nhất Thứ hạng RRF (Reciprocal Rank Fusion) & Chứng minh Toán học

#### 4.4.1. Công thức Toán học
Giả sử có tập các kênh truy xuất $\mathcal{R}$. Với mỗi kênh $r \in \mathcal{R}$, tài liệu $d$ có thứ hạng là $\text{rank}_r(d) \in \{1, 2, \dots\}$. Điểm số hợp nhất RRF tổng quát:

$$S_{\text{RRF}}(d) = \sum_{r \in \mathcal{R}} \frac{1}{K_{\text{RRF}} + \text{rank}_r(d)}$$

trong đó $K_{\text{RRF}} = 60$ là hằng số làm mượt thực nghiệm chuẩn (Cormack et al.).

#### 4.4.2. Chứng minh Định lý Tính Bền vững của RRF so với Phép Cộng Điểm Số (Score Fusion)
> **Định lý (Rank Monotonicity & Scale Invariance):**
> Cho 2 kênh truy xuất có hàm tính điểm $\mathcal{S}_1, \mathcal{S}_2$ với phân phối và miền giá trị hoàn toàn khác nhau (ví dụ: $\mathcal{S}_{\text{BM25}} \in [0, +\infty)$ không chặn trên, trong khi $\mathcal{S}_{\text{Dense}} \in [-1, 1]$). Phép cộng điểm trực tiếp $\mathcal{S}_{\text{sum}} = \mathcal{S}_1 + \mathcal{S}_2$ sẽ bị chi phối hoàn toàn bởi kênh có phương sai lớn hơn. Ngược lại, điểm số $S_{\text{RRF}}$:
> 1. Hoàn toàn bất biến với mọi phép biến đổi đơn điệu tăng trên thang điểm của từng kênh: $f(\mathcal{S}_r)$ với $f' > 0$.
> 2. Có đạo hàm cận biên giảm dần theo thứ hạng (Diminishing Returns): Sự chênh lệch điểm số giữa hạng 1 và hạng 2 lớn hơn rất nhiều so với hạng 50 và hạng 51.

**Chứng minh:**
Xét đạo hàm liên tục của thành phần điểm RRF theo thứ hạng $x = \text{rank}$:
$$g(x) = \frac{1}{K + x} \implies g'(x) = -\frac{1}{(K + x)^2} < 0, \quad g''(x) = \frac{2}{(K + x)^3} > 0$$
Do $g'(x) < 0$, hàm $g(x)$ đơn điệu giảm nghiêm ngặt theo thứ tự xếp hạng (đảm bảo tính bảo toàn thứ tự).
Do $g''(x) > 0$, hàm $g(x)$ là hàm lồi nghiêm ngặt (Strictly Convex). Xét độ suy giảm điểm giữa 2 vị trí kế tiếp:
$$\Delta(x) = g(x) - g(x+1) = \frac{1}{(K + x)(K + x + 1)}$$
Với $K = 60$:
- Tại đỉnh bảng ($x=1$ lên $x=2$): $\Delta(1) = \frac{1}{61 \times 62} \approx 2.64 \times 10^{-4}$
- Tại cuối bảng ($x=50$ lên $x=51$): $\Delta(50) = \frac{1}{110 \times 111} \approx 8.19 \times 10^{-5}$
Tỷ số suy giảm: $\frac{\Delta(1)}{\Delta(50)} \approx 3.22$. Điều này chứng minh toán học rằng RRF tự động ưu tiên mạnh mẽ các ứng viên nằm trong Top đầu của bất kỳ kênh nào, đồng thời triệt tiêu ảnh hưởng của các ứng viên xếp hạng thấp ở nhiều kênh (loại bỏ nhiễu biên). $\blacksquare$

---

## 5. TẦNG XẾP HẠNG SÂU CROSS-ENCODER & TỐI ƯU ĐIỂM KẾT HỢP (DEEP RERANKING)

Các ứng viên Top-K ($K = 50 \div 100$) từ tầng RRF được đưa vào mô hình Cross-Encoder chuyên biệt cho miền kỹ năng: `nurlanm/UniSkill_Bert` (hoặc `cross-encoder/ms-marco-MiniLM-L6-v2`).

### 5.1. Cơ chế Tương tác Chéo Đầy đủ (Full Cross-Attention)
Khác với mô hình Bi-Encoder (Dense retrieval) chỉ so sánh 2 vector độc lập sau pooling, Cross-Encoder cho phép các từ trong ngữ cảnh môn học và mô tả kỹ năng ESCO tương tác trực tiếp ở từng tầng Transformer thông qua cơ chế All-to-All Self-Attention:

$$\mathbf{x}_{\text{input}} = [\text{CLS}] \circ \text{Context}(c) \circ [\text{SEP}] \circ \text{Target}(k) \circ [\text{SEP}]$$
trong đó:
- $\text{Context}(c) = \text{CourseTitle} \oplus \text{EvidenceText}$
- $\text{Target}(k) = \text{SkillLabel} \oplus \text{SkillDescription}$

Điểm tương đồng ngữ nghĩa sâu:
$$s_{\text{rerank}}(c, k) = \sigma\left(\mathbf{W}_{\text{cls}} \mathbf{h}_{[\text{CLS}]}^{(L)} + b_{\text{cls}}\right) \in [0, 1]$$
với $\mathbf{h}_{[\text{CLS}]}^{(L)}$ là trạng thái ẩn tại token $[\text{CLS}]$ ở tầng nơ-ron cuối cùng $L$, và $\sigma(z) = \frac{1}{1 + e^{-z}}$.

### 5.2. Hàm Tính Điểm Kết hợp Tổng thể (Combined Score Formula)
Hệ thống kết hợp tuyến tính giữa điểm số tương đồng sâu và điểm số phân vị RRF (cài đặt trong [layer_04_reranking.py](file:///d:/NCKH_2026/src/pipeline-data-v2/src/transform/esco-skill-mapping/src/teaches_skill_pipeline_B/layers/layer_04_reranking.py)):

$$S_{\text{combined}}(c, k) = \alpha \cdot s_{\text{rerank}}(c, k) + (1 - \alpha) \cdot S_{\text{RRF}}(c, k)$$

trong đó trọng số nội suy chuẩn $\alpha = 0.5$ (hoặc $\alpha = 0.7$).

### 5.3. Thưởng Vị trí Truy xuất & Phạt Lệch Pha Thực thể (Bonus & Penalty Adjustments)
Để cân bằng giữa sự xác nhận từ khóa và suy luận ngữ nghĩa, điểm số được hiệu chỉnh thông qua 2 tham số:
1. **Thưởng ứng viên đầu bảng (Top-Retriever Rank Bonus):**
   $$\Delta_{\text{rank\_bonus}} = \begin{cases}
   +0.015, & \text{nếu } \min(\text{rank}_{\text{BM25}}, \text{rank}_{\text{Dense}}) = 1 \\
   +0.010, & \text{nếu } \min(\text{rank}_{\text{BM25}}, \text{rank}_{\text{Dense}}) = 2 \\
   0.0, & \text{ngược lại}
   \end{cases}$$
2. **Phạt lệch pha loại hình (Mismatch Penalty):**
   Nếu có sự bất đồng giữa tín hiệu trích xuất của head ở Tầng 1 (`head_type`) và loại thực thể canonical trong ESCO (`skill_type`):
   $$\Delta_{\text{penalty}} = \begin{cases}
   -0.025, & \text{nếu } \text{head\_type} \ne \text{concept\_type} \\
   0.0, & \text{nếu thống nhất}
   \end{cases}$$

Điểm ưu tiên cuối cùng:
$$S_{\text{priority}}(c, k) = \max\left(0, S_{\text{combined}}(c, k) + \Delta_{\text{rank\_bonus}} + \Delta_{\text{penalty}}\right)$$

---

## 6. HỆ THỐNG PHÂN TẦNG QUYẾT ĐỊNH & RÀO CHẮN AN TOÀN (TIER ROUTING & GUARDRAILS)

Hệ thống triển khai chiến lược ra quyết định phân tầng nhằm phân biệt chính xác mức độ cam kết đào tạo (giữa `TEACHES` và `SUPPORTS`).

### 6.1. Không gian Ngưỡng Phân tầng (Threshold Space)
Tùy thuộc vào loại thực thể ($k \in \mathcal{S}_{\text{ESCO}}$ hay $k \in \mathcal{K}_{\text{ESCO}}$), hệ thống áp dụng các vector ngưỡng khắt khe:

$$\begin{aligned}
\boldsymbol{\tau}_{\text{skill}} &= \langle \tau_{\text{primary}} = 0.88, \; \tau_{\text{secondary}} = 0.80, \; \tau_{\text{overflow}} = 0.65 \rangle \\
\boldsymbol{\tau}_{\text{knowledge}} &= \langle \tau_{\text{primary}} = 0.85, \; \tau_{\text{secondary}} = 0.75, \; \tau_{\text{overflow}} = 0.60 \rangle
\end{aligned}$$

Hàm phân tầng cơ sở $\text{AssignTier}(S, \boldsymbol{\tau})$:
$$\text{Tier}(c, k) = \begin{cases}
\text{PRIMARY}, & \text{nếu } S \ge \tau_{\text{primary}} \\
\text{SECONDARY}, & \text{nếu } \tau_{\text{secondary}} \le S < \tau_{\text{primary}} \\
\text{REVIEW}, & \text{nếu } \tau_{\text{overflow}} \le S < \tau_{\text{secondary}} \\
\text{REJECT}, & \text{nếu } S < \tau_{\text{overflow}}
\end{cases}$$

### 6.2. Các Rào chắn An toàn Kháng Dương tính Giả (Safety Guardrails)
Nhằm triệt tiêu rủi ro sai lệch ngữ nghĩa do mô hình nơ-ron sinh ra, hệ thống áp dụng chuỗi bộ lọc hình thức:
1. **Rào chắn Tên miền Tuyệt đối (Domain URI Blocklist):**
   $$k \in \mathcal{B}_{\text{URI}} \implies \text{Decision} = \text{REJECT} \quad (\text{lý do: DOMAIN\_BLOCK})$$
   Loại bỏ các kỹ năng y tế, nông nghiệp, bảo hộ lao động cơ bản bị nhầm lẫn vào CTĐT CNTT (như *occupational safety*, *patient care*).
2. **Rào chắn Trôi dạt An toàn Thông tin (Security Drift Guard):**
   Các kỹ năng tấn công/xâm nhập chuyên sâu (Penetration testing, Malware exploit) chỉ được chấp nhận nếu bằng chứng gốc $E(c)$ chứa tường minh từ khóa chuyên biệt trong các bài học thực hành, tránh việc môn Nhập môn Mạng bị gán nhãn Hacker mũ trắng.
3. **Rào chắn Khung Tiêu chuẩn CNTT (IT Governance Framework Guard):**
   Các chuẩn như `ITIL`, `COBIT`, `TOGAF`, `ISO 27001` bắt buộc phải có tên chuẩn xuất hiện trực tiếp trong văn bản bằng chứng:
   $$\text{FrameworkRequired}(k) \land \neg \text{HasExplicitText}(E(c), k) \implies \text{Decision} = \text{REJECT}$$
4. **Quy chế Giới hạn Môn Khóa luận/Thực tập (Capstone Hard Cap & Cluster Limiter):**
   Môn Khóa luận tốt nghiệp (`IT6205`, `IT6206`...) thường nhắc đến rất nhiều công nghệ do tính chất bao quát. Hệ thống áp dụng trần cứng $\text{Cap}_{\text{hard}} = 20$, đồng thời giới hạn tối đa 3 kỹ năng thuộc cụm thiết kế (`design`) và 2 kỹ năng thuộc cụm pháp lý (`legal/compliance`).
5. **Ràng buộc Mỏ neo Bằng chứng (Anchor Requirement cho PRIMARY Tier):**
   Một kỹ năng chỉ được giữ nhãn `PRIMARY` nếu nó được bảo chứng bởi ít nhất một đơn vị bằng chứng là `CLO` hoặc `MUC_TIEU`. Nếu kỹ năng chỉ xuất hiện ở các `BAI_HOC` dạng tiêu đề, nó tự động bị hạ cấp xuống `SECONDARY`.

---

## 7. TẦNG XÁC THỰC CHÉO LLM-AS-A-JUDGE (EVIDENCE-GATED VERIFICATION)

Đóng vai trò là bức tường phòng thủ cuối cùng chống ảo giác, Tầng 5 (`layer_05_llm_verification.py`) sử dụng mô hình LLM độc lập làm giám khảo đánh giá chéo.

```
+-----------------------------------------------------------------------------------------+
|                              LLM-AS-A-JUDGE ARCHITECTURE                                |
|                                                                                         |
|  [Macro Context: Course Title + CLOs + Modules] + [Candidate ESCO URI & Full Scope]     |
|                                            │                                            |
|                                            ▼                                            |
|                        Prompt: binary-evidence-gated-v3                                 |
|                                            │                                            |
|                        ┌───────────────────┴───────────────────┐                        |
|                        ▼                                       ▼                        |
|              is_taught = TRUE                        is_taught = FALSE                  |
|       - Cung cấp dẫn chứng chính xác         - Phát hiện xung đột phạm vi năng lực      |
|         nguyên văn (Exact Quote)               hoặc trùng từ ngẫu nhiên                 |
|       - Ghi rõ evidence_ids tương ứng        - Dẫn chứng câu gây hiểu lầm               |
|                        │                                       │                        |
|                        ▼                                       ▼                        |
|                 GIỮ LẠI (ACCEPT)                         LOẠI BỎ (REJECT)               |
+-----------------------------------------------------------------------------------------+
```

### 7.1. Định nghĩa Toán tử Giám khảo $\mathcal{J}$
Toán tử giám khảo là một ánh xạ nhị phân có kiểm soát dẫn chứng:
$$\mathcal{J}: (c, k, E(c)) \to \{\text{True}, \text{False}\} \times \mathcal{P}(E(c)) \times \text{String}$$

$$\mathcal{J}(c, k, E(c)) = \langle \text{is\_taught}, E_{\text{quote}}, \text{reasoning} \rangle$$

### 7.2. Ràng buộc Trích dẫn Bằng chứng (Exact Quotation Constraint)
Một quyết định $\text{is\_taught} = \text{True}$ chỉ hợp lệ về mặt hình thức nếu:
$$E_{\text{quote}} \ne \emptyset \quad \land \quad \text{SubstringMatch}(E_{\text{quote}}, \text{Text}(E(c))) = \text{True}$$
Nếu giám khảo không trích dẫn được câu văn nguyên bản trong đề cương thể hiện việc giảng dạy hoặc hỗ trợ kỹ năng, quyết định bị cưỡng chế chuyển thành $\text{False}$ (Abstain/Reject), ngăn ngừa hoàn toàn hiện tượng LLM tự suy diễn chủ quan.

---

## 8. QUY TẮC SUY LUẬN HÌNH THỨC CYPHER & PHÂN TÍCH ĐÀO TẠO (CURRICULUM ANALYTICS)

Sau khi đồ thị tri thức được kết xuất và nạp vào Neo4j, các phân tích giáo dục được thực thi thông qua lớp quy tắc toán học hình thức trên ngôn ngữ Cypher, độc lập hoàn toàn với AI.

### 8.1. Quy tắc R2: Đo lường Độ phủ Kỹ năng Nghề nghiệp (Occupational Coverage)
Cho nghề nghiệp $o \in O$, tập các kỹ năng được đáp ứng trong CTĐT ở mức độ tin cậy được chấp nhận là:
$$\mathcal{S}_{\text{taught}} = \{s \in K_{\text{ESCO}} \mid \exists c \in C : (c, \text{TEACHES\_*}, s) \in \mathcal{E}_{\text{map}}\}$$

Độ phủ đối với các kỹ năng thiết yếu (Essential Coverage):
$$\text{Cov}_{\text{ess}}(o) = \frac{|\text{Ess}(o) \cap \mathcal{S}_{\text{taught}}|}{|\text{Ess}(o)|} = \frac{\sum_{s \in \text{Ess}(o)} \mathbb{I}(s \in \mathcal{S}_{\text{taught}})}{|\text{Ess}(o)|}$$

Độ phủ đối với các kỹ năng tùy chọn (Optional Coverage):
$$\text{Cov}_{\text{opt}}(o) = \frac{|\text{Opt}(o) \cap \mathcal{S}_{\text{taught}}|}{|\text{Opt}(o)|} = \frac{\sum_{s \in \text{Opt}(o)} \mathbb{I}(s \in \mathcal{S}_{\text{taught}})}{|\text{Opt}(o)|}$$

Truy vấn Cypher hình thức:
```cypher
MATCH (o:NgheNghiepESCO {occupation_uri: $occ_uri})-[:REQUIRES_ESSENTIAL]->(s:KyNangESCO)
WITH o, count(s) AS total_essential
OPTIONAL MATCH (c:HocPhan)-[r:TEACHES_SKILL|TEACHES_KNOWLEDGE]->(s:KyNangESCO)<-[:REQUIRES_ESSENTIAL]-(o)
WITH o, total_essential, count(DISTINCT s) AS covered_essential
RETURN o.preferred_label AS occupation,
       total_essential,
       covered_essential,
       toFloat(covered_essential) / total_essential * 100.0 AS coverage_pct
```

### 8.2. Quy tắc R3: Xác định Khoảng trống Đào tạo (Skill Gap Identification)
Khoảng trống kỹ năng thiết yếu của chương trình đào tạo đối với nghề $o$ là hiệu tập hợp giữa yêu cầu của thị trường lao động và năng lực cung cấp của nhà trường:

$$\text{Gap}_{\text{ess}}(o) = \text{Ess}(o) \setminus \mathcal{S}_{\text{taught}} = \{s \in \text{Ess}(o) \mid \neg \exists c \in C, (c, \text{TEACHES\_*}, s) \in \mathcal{E}_{\text{map}}\}$$

Kích thước khoảng trống tuyệt đối:
$$|\text{Gap}_{\text{ess}}(o)| = |\text{Ess}(o)| - |\text{Ess}(o) \cap \mathcal{S}_{\text{taught}}|$$

### 8.3. Giả định Thế giới Đóng (Closed-World Assumption - CWA)
Hệ quản trị đồ thị tri thức vận hành dưới **Giả định Thế giới Đóng (CWA)**:
$$\neg \exists (c, r, s) \in \mathcal{E}_{\text{map}} \iff \text{Học phần } c \text{ KHÔNG giảng dạy năng lực } s$$
Điều này đảm bảo mọi số liệu thống kê đào tạo đều có giá trị khẳng định rõ ràng, phục vụ trực tiếp cho công tác kiểm định chất lượng và cải tiến đề cương môn học.

---

## 9. HỆ THỐNG ĐỘ ĐO ĐÁNH GIÁ THỰC NGHIỆM & Ý NGHĨA THỐNG KÊ (EVALUATION METRICS & STATISTICS)

Tất cả các độ đo dưới đây được hiện thực hóa trong [eval_metrics.py](file:///d:/NCKH_2026/src/pipeline-data-v2/src/transform/esco-skill-mapping/evaluation/eval_metrics.py) và [export_full_metrics.py](file:///d:/NCKH_2026/src/pipeline-data-v2/scripts/export_full_metrics.py).

### 9.1. Chỉ số Đồng thuận Chuyên gia Cohen's Kappa ($\kappa$)
Để kiểm chứng tính khách quan của tập nhãn chuẩn (Gold Standard) giữa hai chuyên gia độc lập, hệ thống tính hệ số đồng thuận liên người chấm:

$$\kappa = \frac{P_o - P_e}{1 - P_e}$$

trong đó:
- $P_o$ là xác suất đồng thuận quan sát được giữa 2 người chấm trên $N$ mẫu đánh giá:
  $$P_o = \frac{\sum_{i=1}^{k} n_{ii}}{N}$$
- $P_e$ là xác suất đồng thuận ngẫu nhiên kỳ vọng:
  $$P_e = \frac{1}{N^2} \sum_{i=1}^{k} n_{i\cdot} n_{\cdot i}$$
  với $n_{i\cdot}$ là tổng số lần người chấm 1 chọn nhãn $i$, và $n_{\cdot i}$ là tổng số lần người chấm 2 chọn nhãn $i$.

### 9.2. Độ đo Truy xuất & Xếp hạng: Recall@K và MRR
Cho tập các câu truy vấn thực thể đề cương $Q = \{q_1, q_2, \dots, q_{|Q|}\}$, với mỗi $q \in Q$ có tập nhãn chuẩn $\text{Gold}(q) \subset K_{\text{ESCO}}$:

1. **Recall@K (Tỷ lệ tìm thấy trong Top K):**
   $$\text{Recall@K} = \frac{1}{|Q|} \sum_{q \in Q} \frac{|\text{TopK}(q) \cap \text{Gold}(q)|}{|\text{Gold}(q)|}$$
2. **Mean Reciprocal Rank (MRR - Thứ hạng nghịch đảo trung bình):**
   $$\text{MRR} = \frac{1}{|Q|} \sum_{q \in Q} \frac{1}{\text{rank}_1(q)}$$
   trong đó $\text{rank}_1(q)$ là vị trí xếp hạng của thực thể đúng đầu tiên xuất hiện trong danh sách đề xuất.

### 9.3. Độ đo Mức Cạnh Đồ thị: Strict Edge vs. Relaxed Skill

Hệ thống đánh giá chất lượng liên kết trên 2 cấp độ hình thức:
1. **Đánh giá Nghiêm ngặt (Strict Edge-level):** Đòi hỏi trùng khớp cả bộ ba `(Course, Relation, ESCO_Skill)`.
   $$\mathcal{E}_{\text{strict}} = \{(c, r, s) \mid c \in C, r \in \mathcal{R}_{\text{target}}, s \in K_{\text{ESCO}}\}$$
2. **Đánh giá Nới lỏng (Relaxed Skill-level):** Chỉ đòi hỏi trùng khớp cặp thực thể `(Course, ESCO_Skill)` bất kể loại quan hệ.
   $$\mathcal{E}_{\text{relaxed}} = \{(c, s) \mid c \in C, s \in K_{\text{ESCO}}\}$$

Với tập dự đoán $\mathcal{P}$ và tập nhãn vàng $\mathcal{G}$:
- True Positives: $\text{TP} = |\mathcal{P} \cap \mathcal{G}|$
- False Positives: $\text{FP} = |\mathcal{P} \setminus \mathcal{G}|$
- False Negatives: $\text{FN} = |\mathcal{G} \setminus \mathcal{P}|$

Các chỉ số cơ sở:
$$\text{Precision} = \frac{\text{TP}}{\text{TP} + \text{FP}}, \quad \text{Recall} = \frac{\text{TP}}{\text{TP} + \text{FN}}, \quad F_1 = \frac{2 \cdot \text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}}$$

### 9.4. Khoảng Tin cậy Phi tham số 95% Bootstrap Confidence Intervals (Bootstrap CI)
Để chứng minh các kết quả thực nghiệm có ý nghĩa thống kê vượt trội chứ không do ngẫu nhiên của tập mẫu nhỏ, hệ thống áp dụng kỹ thuật **Percentile Bootstrap**:
1. Cho không gian mẫu hợp nhất $\mathcal{U} = \mathcal{P} \cup \mathcal{G}$ có kích thước $N = |\mathcal{U}|$.
2. Thực hiện lấy mẫu có hoàn lại (Resampling with replacement) kích thước $N$ lặp lại $B = 2,000$ lần.
3. Với mỗi mẫu bootstrap thứ $b \in \{1, \dots, B\}$, tính giá trị $F_1^{(b)}$.
4. Sắp xếp dãy $\{F_1^{(1)}, F_1^{(2)}, \dots, F_1^{(B)}\}$ theo thứ tự tăng dần.
5. Khoảng tin cậy $95\%$ được xác định bởi phân vị thứ $2.5\%$ và $97.5\%$:
   $$\text{CI}_{95\%} = \left[ F_1^{(0.025 \cdot B)}, \; F_1^{(0.975 \cdot B)} \right]$$

---

## 10. BẢNG TRA CỨU THAM SỐ TOÀN CỤC & MÃ NGUỒN ĐỐI ỨNG

Bảng dưới đây tổng hợp toàn bộ các siêu tham số toán học được quy chuẩn hóa trong mã nguồn của hệ thống:

| Tên Tham số | Ký hiệu Toán học | Giá trị Cài đặt | Ý nghĩa Kỹ thuật & Sư phạm | Tệp Mã nguồn Thực thi |
|---|---|---|---|---|
| **RRF Constant** | $K_{\text{RRF}}$ | $60$ | Hằng số làm mượt thứ tự nghịch đảo RRF | [layer_02_retrieval.py](file:///d:/NCKH_2026/src/pipeline-data-v2/src/transform/esco-skill-mapping/src/teaches_skill_pipeline_B/layers/layer_02_retrieval.py#L27) |
| **BM25 Parameters** | $k_1, b$ | $1.5, \; 0.75$ | Hệ số bão hòa tần số từ và chuẩn hóa độ dài | [layer_02_retrieval.py](file:///d:/NCKH_2026/src/pipeline-data-v2/src/transform/esco-skill-mapping/src/teaches_skill_pipeline_B/layers/layer_02_retrieval.py) |
| **Rerank Interpolation** | $\alpha$ | $0.50$ (hoặc $0.70$) | Trọng số ưu tiên Cross-Encoder vs. RRF | [layer_04_reranking.py](file:///d:/NCKH_2026/src/pipeline-data-v2/src/transform/esco-skill-mapping/src/teaches_skill_pipeline_B/layers/layer_04_reranking.py#L35) |
| **Mismatch Penalty** | $\lambda_{\text{penalty}}$ | $0.025$ | Mức trừ điểm khi xung đột head trích xuất | [layer_04_reranking.py](file:///d:/NCKH_2026/src/pipeline-data-v2/src/transform/esco-skill-mapping/src/teaches_skill_pipeline_B/layers/layer_04_reranking.py#L371) |
| **Rank Bonus Top 1** | $\Delta_{\text{rank\_bonus}}^{(1)}$ | $+0.015$ | Thưởng điểm cho ứng viên đứng đầu truy xuất | [layer_04_reranking.py](file:///d:/NCKH_2026/src/pipeline-data-v2/src/transform/esco-skill-mapping/src/teaches_skill_pipeline_B/layers/layer_04_reranking.py#L420) |
| **Rank Bonus Top 2** | $\Delta_{\text{rank\_bonus}}^{(2)}$ | $+0.010$ | Thưởng điểm cho ứng viên đứng nhì truy xuất | [layer_04_reranking.py](file:///d:/NCKH_2026/src/pipeline-data-v2/src/transform/esco-skill-mapping/src/teaches_skill_pipeline_B/layers/layer_04_reranking.py#L420) |
| **Skill Threshold Primary** | $\tau_{\text{primary}}^{\text{skill}}$ | $0.88$ | Ngưỡng chấp nhận quan hệ `TEACHES_SKILL` | [layer_04_reranking.py](file:///d:/NCKH_2026/src/pipeline-data-v2/src/transform/esco-skill-mapping/src/teaches_skill_pipeline_B/layers/layer_04_reranking.py) |
| **Skill Threshold Secondary** | $\tau_{\text{secondary}}^{\text{skill}}$ | $0.80$ | Ngưỡng chấp nhận quan hệ `SUPPORTS_SKILL` | [layer_04_reranking.py](file:///d:/NCKH_2026/src/pipeline-data-v2/src/transform/esco-skill-mapping/src/teaches_skill_pipeline_B/layers/layer_04_reranking.py) |
| **Knowledge Thresh Primary** | $\tau_{\text{primary}}^{\text{know}}$ | $0.85$ | Ngưỡng chấp nhận `TEACHES_KNOWLEDGE` | [layer_04_reranking.py](file:///d:/NCKH_2026/src/pipeline-data-v2/src/transform/esco-skill-mapping/src/teaches_skill_pipeline_B/layers/layer_04_reranking.py) |
| **Knowledge Thresh Secondary**| $\tau_{\text{secondary}}^{\text{know}}$ | $0.75$ | Ngưỡng chấp nhận `SUPPORTS_KNOWLEDGE` | [layer_04_reranking.py](file:///d:/NCKH_2026/src/pipeline-data-v2/src/transform/esco-skill-mapping/src/teaches_skill_pipeline_B/layers/layer_04_reranking.py) |
| **Capstone Override Thresh** | $\tau_{\text{capstone}}$ | $0.740$ | Ngưỡng đặc thù môn đồ án / thực tập | [layer_04_reranking.py](file:///d:/NCKH_2026/src/pipeline-data-v2/src/transform/esco-skill-mapping/src/teaches_skill_pipeline_B/layers/layer_04_reranking.py#L308) |
| **Capstone Hard Cap** | $\text{Cap}_{\text{capstone}}$ | $20$ | Giới hạn tối đa số kỹ năng nhận cho đồ án | [layer_04_reranking.py](file:///d:/NCKH_2026/src/pipeline-data-v2/src/transform/esco-skill-mapping/src/teaches_skill_pipeline_B/layers/layer_04_reranking.py#L302) |
| **Sparsity Gate Threshold** | $\rho_{\text{sparse}}^{\text{gate}}$ | $0.60$ | Tỷ lệ boilerplate kích hoạt cờ đề cương loãng | [layer_005_evidence_builder.py](file:///d:/NCKH_2026/src/pipeline-data-v2/src/transform/esco-skill-mapping/src/teaches_skill_pipeline_B/layers/layer_005_evidence_builder.py#L72) |
| **Bootstrap Iterations** | $B$ | $2,000$ | Số lần tái chọn mẫu tính khoảng tin cậy 95% | [export_full_metrics.py](file:///d:/NCKH_2026/src/pipeline-data-v2/scripts/export_full_metrics.py#L326) |

---
*Tài liệu được tổng hợp, thẩm định công thức và đối chiếu chuẩn xác 100% với toàn bộ mã nguồn đường ống xử lý `pipeline-data-v2` phục vụ Đề tài NCKH 2026.*
