# EduPathKG — Tổng hợp sửa đổi, bổ sung và kiến trúc
## Module Embedding (CompGAT) và Module Recommendation

> Tài liệu tổng hợp các quyết định, sửa đổi và thiết kế đã thảo luận. Các mục đánh dấu **[Giả định]** cần xác nhận với schema và mã thật (xem Mục 11).
> Phần đánh giá `compgat.py` dựa trên đoạn `message()` đã xem, chưa xem `__init__`, `forward`, loss và decoder.

---

## 0. Tóm tắt điều hành

| Hạng mục | Nội dung chốt |
|---|---|
| Pipeline | KG ban đầu → **Module 1** (link prediction, mở rộng KG) → KG mở rộng → **Module 2** (embedding CompGAT) → **Recommendation** (GAP / cosine + rule) |
| Quan hệ giữa các module | Độc lập về kiến trúc, chỉ giao tiếp bằng **dữ liệu** (bảng cạnh có provenance, confidence, split) |
| Đầu ra gợi ý | Một danh sách xếp hạng các môn **chưa học** phù hợp nghề mục tiêu, **không chia theo kỳ**; môn có tiên quyết chưa đạt đi kèm môn tiên quyết trong cùng một gói |
| Điểm số | Chỉ đo mức phù hợp với nghề (`career_score`); tiên quyết là ràng buộc kéo theo, không trộn vào điểm |
| Hai thuật toán gợi ý | **GAP** (baseline, có và không có KG) và **cosine trên embedding KG** (đề xuất) |
| Việc phải sửa nhiều nhất | Encoder CompGAT (E1–E4), loss và dữ liệu huấn luyện Module 2 (E6–E7), công thức chấm điểm cosine (S1) |

**Thay đổi so với thiết kế cũ:** bỏ vòng lặp theo kỳ và knapsack theo tín chỉ. Nếu phiếu đăng ký hoặc paper đã ghi knapsack theo kỳ thì cần đồng bộ lại.

---

## 1. Nhật ký quyết định

| # | Quyết định | Hệ quả |
|---|---|---|
| D1 | Module 1 và Module 2 độc lập về kiến trúc | Embedding hai module ở hai không gian khác nhau, không trộn hay so sánh chéo |
| D2 | Tầng gợi ý dùng trực tiếp **KG đã mở rộng** | Hàng "KG gốc" không nằm trong thí nghiệm chính; chỉ thêm nếu muốn claim Module 1 giúp gợi ý |
| D3 | Đầu ra là danh sách rerank các môn chưa học, không theo kỳ | Bỏ knapsack theo kỳ |
| D4 | Rule tiên quyết: môn có tiên quyết thì kèm môn tiên quyết | Ràng buộc kéo theo, không loại môn |
| D5 | Điểm chỉ đo phù hợp nghề | Khả thi, độ khó, tín chỉ tách khỏi `score` |
| D6 | Lọc môn không liên quan trước khi chấm điểm | Môn tiên quyết được miễn lọc |
| D7 | Embedding tính offline, gắn version vào node | Suy luận chỉ đọc embedding, không chạy lại GNN |
| D8 | Không tuyên bố novelty cho CompGAT | Đóng góp nằm ở pipeline liên kết kỹ năng chống hallucination và KG học phần–kỹ năng–nghề |

---

## 2. Kiến trúc tổng thể

```
        ┌──────────────────────────────────────────────────────────────┐
        │ KG ban đầu (Neo4j): HocPhan, KyNang, NganhNghe, CTĐT, ...    │
        └───────────────┬──────────────────────────────────────────────┘
                        │ bảng cạnh (observed)
                        ▼
        ┌──────────────────────────────┐
        │ Module 1: Link Prediction    │  CompGCN–RotatE, ra cạnh dự đoán + confidence
        │ (mở rộng KG)                 │
        └───────────────┬──────────────┘
                        │ bảng cạnh (observed + predicted, có provenance/confidence)
                        ▼
        ┌──────────────────────────────┐
        │ KG đã mở rộng                │
        └───────────────┬──────────────┘
                        ▼
        ┌──────────────────────────────┐
        │ Module 2: Embedding (CompGAT)│  offline, ghi emb + kg_version + run_id vào node
        └───────────────┬──────────────┘
                        ▼
        ┌──────────────────────────────────────────────────────────────┐
        │ Recommendation: S0 parse → S1 Cypher → S2 ứng viên/lọc →     │
        │ S3 Scorer → S4 rerank → S5 bảng + payload giải thích         │
        └──────────────────────────────────────────────────────────────┘
                        ▼ (chỉ giải thích, không quyết định thứ hạng)
                  GraphRAG
```

### 2.1 Hợp đồng dữ liệu giữa các module

Bảng cạnh trao đổi giữa Module 1 và Module 2:

| Cột | Ý nghĩa |
|---|---|
| `head, relation, tail` | Triple |
| `provenance` | `observed` hoặc `predicted` |
| `confidence` | observed: confidence validate; predicted: xác suất của Module 1 |
| `split` | `train/val/test` dùng chung cho cả hai module |
| `kg_version`, `run_id` | Version KG và lần chạy sinh embedding |

Ba ràng buộc:
1. **Chia dữ liệu chung.** Cạnh held-out ở Module 1 không được xuất hiện trong đồ thị hay loss của Module 2.
2. **Cạnh dự đoán không được coi như cạnh quan sát.** Dùng `confidence` làm trọng số, không đặt bằng 1. Nếu không, Module 2 tự huấn luyện lại trên đầu ra của Module 1 (self-training) và khuếch đại sai số.
3. **Ngưỡng τ** của cạnh dự đoán là siêu tham số của cả chuỗi. Chọn trên dev, cố định rồi mới chạy test, báo cáo độ nhạy ở 2–3 giá trị (ví dụ 0.5/0.7/0.9).

---

## 3. Module 1: Course–Skill Link Prediction (mở rộng KG)

Vai trò: dự đoán cạnh học phần–kỹ năng còn thiếu, đưa vào KG kèm confidence.

| Nhóm | Mô hình | Vai trò |
|---|---|---|
| Baseline không đồ thị | SBERT cosine (MiniLM) | Trần của việc chỉ dùng văn bản |
| Baseline cấu trúc | Node2Vec, Matrix Factorization | Có đồ thị, không quan hệ/đặc trưng |
| So sánh | R-GCN, HeteroSAGE (thêm HGT nếu kịp) | GNN quan hệ thông dụng |
| Đề xuất | CompGCN–RotatE | Mô hình chính |
| Ablation | DistMult thay RotatE; bỏ edge weight; bỏ cổng quan hệ | Chứng minh từng thành phần |

Đánh giá (nội tại): MRR, Hits@1/3/10 dạng filtered, **báo cáo riêng từng quan hệ**; có split cold-start cho học phần mới.
Cạnh nghịch đảo của cạnh held-out cũng phải bị loại khỏi đồ thị lúc encode (tránh rò rỉ).

**Về tên gọi.** "Link prediction" mô tả bài toán huấn luyện của Module 1, đúng với tên module này. Module 2 không nên gọi là link prediction (xem Mục 4).

---

## 4. Module 2: Relation-Aware KG Embedding (CompGAT)

### 4.1 Mục đích

Học embedding cho học phần, kỹ năng và nghề trên KG đã mở rộng, để các node học thông tin của nhau và biểu diễn quan hệ **học phần ↔ nghề**. Đầu ra là embedding `z` của mọi node; tầng gợi ý chấm điểm bằng cosine trên `z`.

### 4.2 Sổ vấn đề tồn đọng của encoder hiện tại

| ID | Vấn đề | Mức | Sửa | Kiểm chứng |
|---|---|---|---|---|
| E1 | Softmax chuẩn hóa trên mọi cạnh đi vào node, trộn mọi quan hệ. Skill có 30 cạnh học phần và 2 cạnh nghề sẽ làm loãng tín hiệu nghề (vốn sạch nhất) | Cao | Bias logit theo quan hệ, hoặc softmax theo (node đích, nhóm quan hệ) kèm cổng nhóm học được | Ablation theo quan hệ |
| E2 | Static attention (GATv1): `a₁·h_i` giống nhau cho mọi cạnh vào node i nên thứ hạng hàng xóm chỉ phụ thuộc `msg` | Cao | Chuyển sang GATv2: `aᵀ·LeakyReLU(W[h_i‖msg])` | Entropy attention theo node |
| E3 | Softmax xóa confidence tuyệt đối và degree (tổng khối lượng vào luôn bằng 1) | Cao | Cổng khối lượng `σ(a·Σw+b)` ở đầu ra, hoặc nhân `w` vào message | Độ nhạy khi hạ confidence cạnh nhiễu |
| E4 | `attention_lambda` cộng thô `λ·w` vào logit; một λ chung cho hai nguồn weight khác thang (confidence LLM vs essential/optional của ESCO) | Trung bình | `alpha + λ_r·log(w.clamp_min(1e-6))`, λ riêng theo quan hệ; kiểm tra cạnh nghịch đảo thừa hưởng đúng weight | λ=0 vs λ>0 |
| E5 | Composition `x_j − r` là kiểu translation; cần khớp với decoder **của Module 2** | Trung bình | Chọn composition khớp decoder (sub với translation, mult/corr với decoder tích). Không liên quan RotatE của Module 1 | Ablation composition × decoder |
| E6 | Chưa tách ảnh hưởng 4+2 quan hệ trong loss và negative sampling | Cao | Loss chuẩn hóa theo quan hệ (`λ_r ∝ 1/\|E_r\|` hoặc uncertainty weighting); negative theo kiểu; lọc false negative qua cả 4 quan hệ | Hits@k/MRR theo quan hệ |
| E7 | Cạnh ESCO (sạch) và cạnh học phần–kỹ năng (nhiễu) đối xử như nhau; nếu dùng embedding nghề trực tiếp mà cạnh nghề–skill không nằm trong loss thì node nghề không nhận giám sát | Cao | Đưa **cả 6 quan hệ vào loss** với λ_r riêng; cạnh ESCO là triple huấn luyện; cạnh học phần–skill mang trọng số provenance×confidence; DropEdge trên cạnh LLM | Robustness khi xóa x% cạnh |
| S1 | Cosine trực tiếp bỏ qua quan hệ nếu decoder là xoay | Cao | **Rút lại cho Module 2.** Dùng decoder tương thích cosine, suy luận `cos(z_j, z_c)` (xem 4.4) | So sánh với cosine trên embedding thô |
| S2 | Anisotropy, hub bias, thang điểm GAP và cosine khác nhau | Trung bình | Center embedding; so sánh theo rank hoặc z-score theo nghề; báo cáo Spearman(score, degree) | Báo cáo bias |
| V1 | Dùng attention làm giải thích | Trung bình | Chỉ gọi là giải thích sau khi perturbation (xóa cạnh alpha cao, đo ΔĐiểm) | Test perturbation |
| V2 | Chưa biện minh cho attention so với CompGCN thuần | Cao | Ablation CompGCN vs CompGAT; nếu không hơn thì giữ bản đơn giản | Bảng ablation |

Thứ tự sửa: E1 → E2 → E3 → E6 → E7 → S1 → E4 → E5 → các mục còn lại.

### 4.3 Mã minh họa cho E1–E4

```python
# E1(a): bias logit theo quan hệ (rẻ nhất)
self.rel_bias = nn.Embedding(num_rel, 1)
alpha = alpha + self.rel_bias(edge_type).squeeze(-1)

# E1(b): softmax theo (node đích, nhóm quan hệ) rồi cổng theo nhóm
group_idx = index * num_groups + rel_group[edge_type]
alpha = softmax(alpha, group_idx, num_nodes=N * num_groups)
out_msg = msg * alpha.view(-1, 1) * self.g[rel_group[edge_type]].view(-1, 1)   # g học được

# E2: GATv2, phi tuyến đặt TRƯỚC vector a
self.W_att = nn.Linear(2 * out, out, bias=False)
alpha = (F.leaky_relu(self.W_att(torch.cat([h_i, msg], -1)), 0.2) * self.att).sum(-1)

# E4: log-prior thay vì cộng thô, λ theo quan hệ
alpha = alpha + self.lam[edge_type] * torch.log(edge_weight.clamp_min(1e-6))

# E3: giữ khối lượng tuyệt đối bằng cổng ở đầu ra node
# (tránh vừa dùng log-prior vừa nhân w sau softmax: sẽ tính trọng số hai lần)
mass = scatter_add(edge_weight, index, dim=0, dim_size=N)
h_out = h_agg * torch.sigmoid(self.a_mass * mass + self.b_mass).unsqueeze(-1)
```

Lưu ý: chọn **một** trong hai cách cho trọng số cạnh (log-prior cho thứ bậc tương đối trong softmax, cộng cổng khối lượng cho độ lớn tuyệt đối), đừng nhân `w` thêm một lần nữa sau softmax.

### 4.4 Mục tiêu huấn luyện đề xuất

Nguyên tắc: **hình học lúc huấn luyện phải khớp hình học lúc suy luận.** Suy luận dùng cosine thì loss phải làm cosine có nghĩa.

```
L = Σ_r λ_r · L_KGE^r  +  μ · L_align
L_KGE^r : khôi phục triple của MỌI quan hệ (4 + 2 và quan hệ học phần–học phần),
          decoder tương thích cosine (DistMult hoặc dot trên vector chuẩn hóa),
          weight triple = confidence (observed = 1, predicted = confidence của Module 1)
L_align : InfoNCE giữa học phần và nghề nối qua skill,
          độ mạnh cặp = Σ_s a_j(s)·w_c(s), hard negative lấy từ các nghề cùng cụm
Suy luận: v_j = cos(z_j, z_c)         # z lấy trực tiếp từ encoder
```

| Lựa chọn | Nội dung | Rủi ro |
|---|---|---|
| A | Chỉ `L_KGE` trên KG mở rộng | Gần như lặp Module 1, khó biện minh có hai module; hình học chưa chắc hợp cosine |
| B | Chỉ `L_align` | Mục tiêu dựng từ đúng các cạnh GAP dùng nên chỉ thắng nhờ làm mượt |
| **C (khuyên dùng)** | `L_KGE` + `L_align` có trọng số | Thêm một siêu tham số μ |

**Cảnh báo trung thực.** `L_align` dựng từ chính các cạnh GAP dùng, nên embedding khó hơn GAP trên đúng tín hiệu đó. Giá trị chỉ có thể đến từ: làm mượt qua nhiều bước, độ tương đồng mềm giữa skill (cây ESCO), và quan hệ học phần–học phần mà GAP exact bỏ qua. Cần ablation tách từng thành phần này.

### 4.5 Xử lý 4+2 quan hệ có ảnh hưởng khác nhau

Tách hai khái niệm:
1. **Khác về ngữ nghĩa** (mỗi quan hệ biến đổi thông tin khác nhau) → tham số theo quan hệ, model học được từ cấu trúc.
2. **Khác về mức đóng góp vào điểm cuối** (dạy > bổ trợ, essential > optional) → không học được từ cấu trúc thuần, vì cạnh tồn tại không nói cạnh quan trọng đến đâu. Cần prior (edge attribute) hoặc tín hiệu giám sát.

Các cơ chế:
- Relation embedding `z_r` và composition của CompGCN; basis decomposition với ít base (dữ liệu nhỏ, `W_r` đầy đủ sẽ overfit).
- Trọng số cạnh: `w_uv = validation_confidence × prior_loại_cạnh` (essential > optional, dạy > bổ trợ mã hóa thành hệ số cố định); cổng học được chỉ học phần dư.
- Loss và negative sampling tách theo quan hệ (E6).
- Với **GAP**, tầng chấm điểm học trọng số riêng, rất ít tham số, tách khỏi embedding:
  ```
  a_j(s) = Σ_{r ∈ 4 quan hệ HP–KN}  β_r · conf_r(j,s)
  w_c(s) = Σ_{r ∈ 2 quan hệ NN–KN}  γ_r · 1[(c,r,s) ∈ ESCO]
  ```
  Học `β, γ` hai giai đoạn: huấn luyện embedding trước, rồi fit `β, γ` bằng pairwise ranking loss trên nhãn giảng viên nhỏ hoặc tune trên dev careers. Giữ cố định một tập career không đụng tới khi tune.

Kiến trúc cho 4+2:

| Phương án | Nội dung | Ưu | Nhược |
|---|---|---|---|
| **A (khuyên dùng)** | Cơ chế ở trên, huấn luyện hai giai đoạn | Ít tham số, ổn định, diễn giải được | Kém linh hoạt hơn B |
| B | Mỗi quan hệ một view riêng, gộp bằng semantic attention (kiểu HAN) | Biểu đạt mạnh | 4+2 view với dữ liệu nhỏ dễ overfit |
| C | End-to-end, gradient từ loss xếp hạng nghề chảy ngược vào encoder | Tối ưu trực tiếp mục tiêu cuối | Cần nhiều nhãn, dễ rò rỉ và overfit |

Kiểm chứng đã học được sự khác biệt: ablation bỏ từng quan hệ (ΔnDCG, ΔMRR); MRR/Hits@k theo quan hệ; thứ tự `g_r, β_r` phải khớp prior (nếu học ngược prior thường là dấu hiệu nhiễu ở dữ liệu trích xuất); khoảng cách giữa các `z_r`.

Hai bẫy:
- Hai quan hệ quá tương quan (dạy và bổ trợ cùng chỉ vào một cụm skill) thì model coi như một, `β` không xác định được → gộp thành một quan hệ cộng thuộc tính mức độ.
- Học `β, γ` trên tập gold nhỏ mà không có held-out sẽ khớp nhiễu của nhãn.

### 4.6 Kiểm tra thêm trong mã (chưa thấy)

- `W` có tách theo hướng (in/out/self-loop) như CompGCN gốc không; quan hệ nghịch đảo có embedding riêng không.
- Multi-head (4–8 head), attention dropout, DropEdge.
- Residual và LayerNorm giữa các tầng; số tầng ≤ 3 để tránh over-smoothing.
- Feature khởi tạo node: ID embedding hay text embedding. Nếu là ID embedding thì học phần mới (cold-start) không có biểu diễn.
- Đồ thị dùng để encode chỉ gồm cạnh train, kể cả cạnh nghịch đảo.

---

## 5. Module Recommendation

### 5.1 Nguyên tắc

- **Kiến trúc phễu:** sinh ứng viên (recall cao) → chấm điểm → rerank có ràng buộc.
- Mọi phương pháp (SBERT, GAP, embedding) dùng chung ứng viên và tầng rerank, chỉ khác `Scorer`.
- Snapshot KG có version; embedding gắn `kg_version` và `run_id`.

### 5.2 Pipeline

```
S0 Parse và kiểm tra trạng thái sinh viên
S1 Truy vấn Neo4j → snapshot (CTĐT, quan hệ HP–HP, cạnh kỹ năng, yêu cầu nghề, embedding)
S2 Sinh ứng viên: trừ đã học/đang học/tương đương → lọc môn không liên quan (chừa môn tiên quyết)
S3 Scorer: cosine embedding (đề xuất) hoặc baseline
S4 Rerank: gói tiên quyết + MMR
S5 Xuất bảng + payload giải thích
```

Thứ tự khác với bản đầu: truy vấn Neo4j trước, lọc sau, vì "không liên quan" cần thông tin KG (nhóm môn, cạnh kỹ năng, tiên quyết).

### 5.3 S0 — Trạng thái sinh viên

```python
class StudentState:
    program_id: str                    # 7480104
    completed: dict[str, float | None] # mã HP → điểm (chỉ lưu; MVP không dùng để xếp hạng)
    in_progress: set[str]
    missing_required: set[str]         # "Chưa học, còn thiếu"
    data_warnings: list[str]
```

- Kiểm tra checksum bằng header file: ví dụ HTTT_TEST_04 phải parse ra 14 đã đạt / 3 đang học / 4 còn thiếu / 0 thuộc kỳ sau; lệch thì dừng.
- File chỉ hiển thị môn đến học kỳ hiện tại nên **không dùng file để suy ra tập ứng viên**. Tập ứng viên lấy từ KG: `môn của CTĐT − đã học − đang học − tương đương`.
- **Môn đang học:** coi là đã thỏa tiên quyết tạm thời (mở khóa môn sau) và tính vào phần dư thừa; môn phụ thuộc nó mang cờ `depends_on_in_progress`.
- **Điểm số:** chỉ lưu. Điểm chưa phản ánh đáng tin mức nắm kỹ năng và chưa có cơ sở hiệu chỉnh quy đổi điểm → mastery. Có thể thử như ablation sau.
- **Cảnh báo dữ liệu** (ví dụ nhóm `7480104_III` thiếu liên kết 15 tín chỉ) phải đi vào `data_warnings` và xuất hiện trong đầu ra. Nhóm này nhiều khả năng chứa các môn tự chọn chuyên ngành, đúng loại môn ảnh hưởng nhất tới nghề.
- Các môn ngoại ngữ và quốc phòng bị bỏ qua trong bản demo, không phải được miễn.

### 5.4 S1 — Truy vấn Neo4j (mẫu, **[Giả định]** về tên nhãn, thuộc tính và chiều cạnh)

```cypher
// Q1: học phần của CTĐT, nhóm, quan hệ HP–HP (quy ước: h cần k)
MATCH (p:ChuongTrinhDaoTao {ma_ctdt:$ma_ctdt})-[:CO_HOC_PHAN]->(h:HocPhan)
OPTIONAL MATCH (h)-[:THUOC_NHOM]->(g:NhomHocPhan)
OPTIONAL MATCH (h)-[r:TIEN_QUYET|HOC_TRUOC|SONG_HANH|TUONG_DUONG]->(k:HocPhan)
RETURN h.ma_hp, h.ten, h.tin_chi, g.ma_nhom, collect({t:type(r), to:k.ma_hp}) AS rels

// Q2: cạnh học phần–kỹ năng (observed và predicted)
MATCH (h:HocPhan)-[e]->(s:KyNang)
WHERE h.ma_hp IN $pool AND type(e) IN $cs_rel_types
RETURN h.ma_hp, s.uri, type(e) AS rel,
       coalesce(e.validation_confidence, e.confidence) AS conf,
       coalesce(e.provenance,'observed') AS provenance

// Q3: yêu cầu của nghề
MATCH (n:NganhNghe {id:$career_id})-[q:REQUIRES_SKILL]->(s:KyNang)
RETURN s.uri, q.relation_type AS level          // essential | optional
```

Embedding của học phần, kỹ năng và nghề đọc từ thuộc tính node (`emb`, `emb_run`, `kg_version`). Ở quy mô ~129 học phần, tính cosine bằng NumPy là đủ, chưa cần vector index của Neo4j.

Hai chế độ chạy: Cypher trực tiếp cho ứng dụng; snapshot xuất có version (JSON/Parquet) cho đánh giá offline để kết quả lặp lại được.

### 5.5 S2 — Sinh ứng viên và lọc nhiễu

```
pool    = môn CTĐT − đã học − đang học − (môn TUONG_DUONG với môn đã học)
rel(j)  = Σ_s w_c(s)·a_j(s) / Σ_s w_c(s)       # a_j: cạnh có trọng số confidence
keep(j) = rel(j) ≥ ε   hoặc   j ∈ tiên quyết bắc cầu của một môn đã keep
```

- Hai lớp: **quy tắc** (nhóm đại cương, chính trị, thể chất, quốc phòng, ngoại ngữ là ứng viên bị loại) và **bằng chứng từ KG** (`rel(j)`). Lớp quy tắc chỉ là prior: môn đại cương có `rel(j) ≥ ε` (ví dụ kỹ năng giao tiếp mà nghề liệt kê) vẫn được giữ.
- **Môn tiên quyết được miễn lọc.** Lọc cứng theo nhóm có thể loại môn toán nền vốn là tiên quyết cho môn chuyên ngành; môn đó vẫn có thể xuất hiện với vai trò `prerequisite`.
- **ε tối ưu cho recall**, không phải precision (đây là tầng retrieval). Chọn trên dev sao cho giữ ≥ 95% môn có nhãn liên quan của giảng viên; báo cáo `Recall@pool` và số môn bị loại mỗi sinh viên.
- Môn bị loại ghi vào `excluded` kèm lý do (`completed`, `equivalent`, `low_relevance`).
- **Công bằng so sánh:** bộ lọc tính một lần cho mỗi (sinh viên, nghề) và dùng chung mọi phương pháp, vì nó là hạ tầng pipeline chứ không phải đối tượng so sánh. Vì `rel(j)` dùng thông tin KG nên có thể cho baseline không-KG (SBERT) một lợi thế gián tiếp; do đó báo cáo thêm một cấu hình chỉ dùng lớp quy tắc cho mọi hệ.

### 5.6 S3 — Scorer

```python
class Scorer(Protocol):
    def score(self, snap: KGSnapshot, state: StudentState, career: str) -> dict[str, float]: ...
```

Ba hiện thực dùng chung giao diện:

| Scorer | Công thức | Ghi chú |
|---|---|---|
| `SBERTScorer` (không KG) | cosine giữa embedding văn bản học phần và mô tả nghề | Baseline không KG |
| `GapScorer` (KG, không học) | xem dưới | Baseline chính |
| `EmbedScorer` (đề xuất) | `v_j = cos(z_j, z_c)` | `z` từ Module 2, đã center; cạnh dự đoán vào qua `edge_weight` |

**GAP với trạng thái sinh viên** (`C̃` = đã học ∪ đang học, đang học tính với hệ số ρ ∈ [0,1], mặc định 1):
```
w_c(s)  : trọng số kỹ năng s của nghề c (essential = 1, optional = 0.5), chuẩn hóa      [Giả định]
a_j(s)  : trọng số s của học phần j = trọng số loại cạnh × confidence (cạnh dự đoán nhân confidence Module 1)
K_C(s)  = 1 − Π_{j ∈ C̃} (1 − ρ_j · a_j(s))        # noisy-OR: kỹ năng s đã phủ bao nhiêu
r_c(s)  = w_c(s) · (1 − K_C(s))                    # nhu cầu nghề còn lại
gain(j|C) = Σ_s r_c(s)·a_j(s) / Σ_s w_c(s)         # phần gap lấp thêm
```
- GAP-soft: thay `a_j(s)` bằng `max_t sim(s,t)·a_j(t)` với `sim` = Wu-Palmer trên cây ESCO, `sim ≥ θ`. Chọn θ trên dev. Nên weight theo độ sâu hoặc information content, không coi mọi cạnh IS-A như nhau.
- Bổ sung `GAP-Rel(j,c) = Σ_{s∈S_c} a_j(s) / Σ_s a_j(s)` hoặc harmonic mean để chặn thiên vị môn dạy nhiều kỹ năng.

**Điểm GAP và cosine khác thang, chỉ so sánh bằng rank** hoặc z-score theo nghề.

### 5.7 S4 — Rerank có ràng buộc

```
Pre(j) = bao đóng bắc cầu TIEN_QUYET chưa đạt (môn đang học coi là thỏa tạm)
g(b)   = λ·v_b − (1−λ)·max_{k ∈ đã học ∪ đang học ∪ đã chọn} cos(z_b, z_k)      # MMR

lặp đến khi đủ K:
    B_j   = {j} ∪ (Pre(j) − đã chọn)
    eff_j = ( g(j) + β·Σ_{b ∈ B_j∖{j}} g(b) ) / ( 1 + β·|B_j∖{j}| )
    chọn j* = argmax eff_j; thêm B_j* theo thứ tự topo (tiên quyết trước)
```

- `β` (mặc định 0.5, chọn trên dev, báo cáo β=0 và β=1 như ablation): khi `Pre(j) = ∅` thì `eff_j = g(j)` với mọi β, nên môn không có tiên quyết không bị ảnh hưởng; β nhỏ ngăn môn mục tiêu tốt bị thua chỉ vì phải kéo theo tiên quyết điểm thấp.
- `λ` mặc định 0.7, chọn trên dev. Với GAP, dư thừa đã nằm sẵn trong `gain` qua gap còn lại; với cosine dùng MMR. Ghi rõ hai cơ chế này khác nhau khi so sánh, và ablation bật/tắt MMR.
- `K` đếm cả môn tiên quyết; độ sâu chuỗi tiên quyết ≤ 2. Gói không còn chỗ trong `K` thì bỏ qua và thử gói tốt kế tiếp.
- Có thể dùng ILP làm kiểm tra tối ưu offline: biến `x_j`, ràng buộc `x_j ≤ x_p` cho mỗi cạnh tiên quyết, tối đa hóa phủ kỹ năng (với 129 biến giải được ngay).

**Quy tắc theo loại quan hệ** (**[Giả định]** `HOC_TRUOC` là khuyến nghị học trước):

| Quan hệ | Xử lý |
|---|---|
| `TIEN_QUYET` | Cứng: bắt buộc kèm, đặt trước môn đích |
| `HOC_TRUOC` | Mềm: ưu tiên đặt trước, trừ nhẹ điểm nếu vi phạm |
| `SONG_HANH` | Được học cùng lúc: gắn trường `corequisite`, không ép thứ tự |
| `TUONG_DUONG` | Gom nhóm, tránh gợi ý cả hai; nếu đã học một môn thì coi như xong |

**Trường hợp không có tiên quyết.** Thuật toán suy biến đúng: gói chỉ có một dòng, môn cạnh tranh bằng điểm phù hợp cộng phần trừ dư thừa. Cần rà soát dữ liệu: liệt kê môn không có `TIEN_QUYET` và `HOC_TRUOC` nhưng nằm ở học kỳ muộn trong CTĐT, vì crawler có thể bỏ sót.

### 5.8 S5 — Đầu ra

Bảng rerank:

| Hạng | Gói | Mã HP | Học phần | Vai trò | Điểm phù hợp | Cần học trước | Kỹ năng mới (top 3) | Cờ |
|---:|---:|---|---|---|---:|---|---|---|
| 1 | 1 | `<mã>` | `<tên>` | Tiên quyết | 0.31 | — | … | — |
| 2 | 1 | `<mã>` | `<tên>` | Mục tiêu | 0.58 | `<mã>` | … (observed/predicted) | `depends_on_in_progress` |

Payload JSON (đầu vào cho GraphRAG):
```json
{
  "career": "<career_id>", "method": "embed | gap | sbert",
  "kg_version": "<...>", "run_id": "<...>",
  "recommendations": [
    {"rank": 2, "bundle": 1, "role": "target", "course_id": "<mã>",
     "score": 0.58, "gain": 0.12,
     "unmet_prerequisites": ["<mã>"], "required_for": [],
     "corequisite": [], "flags": ["depends_on_in_progress"],
     "evidence": [{"skill": "<uri>", "contrib": 0.05, "edge": "predicted", "confidence": 0.82}]}
  ],
  "gap": {"before": 0.64, "after_top_k": 0.38},
  "excluded": [{"course_id": "<mã>", "reason": "completed|equivalent|low_relevance"}],
  "program_gaps": ["<mã môn bắt buộc còn thiếu, chỉ thông tin>"],
  "data_warnings": ["Nhóm 7480104_III: thiếu liên kết cho 15 tín chỉ"]
}
```

- `score` nằm trong [0,1], chỉ đo phù hợp nghề. Môn tiên quyết (`role: prerequisite`) có thể điểm thấp; `required_for` cho biết vì sao nó vẫn đứng ở top.
- Nếu còn ít hơn `K` môn có `gain > 0` thì trả về ít hơn `K` kèm ghi chú, không đệm môn không liên quan.
- **Không có** trong đầu ra: học kỳ, tín chỉ, độ khó (CLO), điểm khả thi. Nếu sau này thêm khả thi, đó là trường tách biệt, không được trộn vào `score`.
- GraphRAG chỉ giải thích, không đổi thứ hạng. Attention weight chỉ được dùng làm evidence sau khi qua test perturbation (V1).

### 5.9 Cấu trúc mã

```
recommender/
  state.py        # StudentState, parser, validators
  kg_client.py    # Neo4j → KGSnapshot
  candidates.py   # pool, lọc, tương đương, tiên quyết bắc cầu
  scorers/        # base.py, sbert.py, gap.py, embed_cosine.py
  rerank.py       # gói tiên quyết + MMR
  explain.py      # payload evidence cho GraphRAG
  schema.py       # mô hình đầu ra
  eval/           # simulate_students.py, metrics.py
```

---

## 6. Baseline và mô hình so sánh cho tầng gợi ý

Mọi hệ chạy trên **KG đã mở rộng**, mỗi hệ chạy hai lần (bật và tắt rule tiên quyết).

| Hệ | Nội dung | Vai trò |
|---|---|---|
| R0 | Thứ tự mặc định của chương trình đào tạo | Baseline thực tế |
| R1 | SBERT cosine, text vs text | **Không KG** |
| R2 | Wu-Palmer trên cây ESCO (kiểu OPCR), tùy chọn | KG symbolic, không học |
| R3 | GAP trên KG mở rộng (exact, rồi soft) | KG, không học embedding; **baseline chính** |
| R5 | Cosine trên embedding Module 2 | KG có học; **đề xuất** |

- R1 so với R3 và R5 trả lời câu hỏi gốc: có KG và không có KG khác nhau thế nào.
- R3 so với R5 trả lời: học embedding có đáng không so với dùng cây phân cấp và cạnh sẵn có.
- (Tùy chọn) chạy thêm R3 trên KG gốc để claim Module 1 giúp gợi ý. Nếu bỏ qua, giá trị của Module 1 chỉ được hỗ trợ bằng metric nội tại của nó.

**Ablation Module 2:** CompGCN vs CompGAT; E1–E4 bật/tắt; loss A/B/C; cổng quan hệ; edge weight; ngưỡng τ; bỏ quan hệ học phần–học phần; bỏ cây skill ESCO; composition × decoder.

---

## 7. Giao thức đánh giá

### 7.1 Vấn đề cốt lõi: không có ground truth

Dựng nhãn bằng **pooling kiểu TREC**: với mỗi nghề, gộp top-20 của mọi hệ, giảng viên chấm relevance 0–3 theo syllabus gốc (không xem cạnh KG, tránh rò rỉ nhãn). Metric chính phải dựa trên nhãn này, vì các chỉ số tự tham chiếu (ví dụ độ đóng gap) có tính vòng tròn với GAP.

### 7.2 Dữ liệu sinh viên

Chưa có dữ liệu sinh viên thật. Dùng sinh viên mô phỏng từ các học kỳ của CTĐT (cuối kỳ 2, 3, 4, 5) nhân với ~30 nghề, theo các kịch bản (ví dụ `hoc_cham`, đúng tiến độ). Báo cáo độ ổn định xếp hạng giữa các kịch bản.

### 7.3 Chỉ số

| Nhóm | Chỉ số |
|---|---|
| Chất lượng xếp hạng (chính) | nDCG@5/10, MAP, P@k, Hit@k, macro-average theo nghề; Kendall τ |
| Ý nghĩa thống kê | Paired bootstrap hoặc Wilcoxon trên nghề, kèm CI (chỉ ~30 nghề) |
| Retrieval (tầng ứng viên) | `Recall@pool`, số môn bị loại mỗi sinh viên |
| Khác biệt giữa hệ | Kendall τ, Jaccard top-k giữa các hệ |
| Phân biệt (sanity) | AUC giữa môn chuyên ngành và đại cương/GDQP |
| Độ thưa / bao phủ | % cặp điểm 0, catalog coverage, số nghề có ≥ k môn điểm > 0 |
| Bias | Spearman(score, số kỹ năng của học phần), Spearman(score, degree), Gini tần suất xuất hiện trong top-k |
| Dư thừa và đa dạng | Intra-list diversity, skill-coverage@K |
| Ràng buộc | Tỷ lệ vi phạm tiên quyết (phải bằng 0 khi bật rule), báo cáo **riêng trên tập con có ít nhất một gói chứa tiên quyết** cùng tỷ lệ sinh viên rơi vào tập con đó |
| Độ bền | Xóa x% cạnh rồi đo Kendall τ của top-K; độ nhạy với τ |
| Giải thích | Likert nhỏ cho giảng viên (hợp lý, tin cậy, dễ hiểu của evidence path); test perturbation cho attention |
| Chất lượng Module 1 | MRR, Hits@k filtered theo quan hệ; cold-start inductive |

### 7.4 Bẫy cần tránh

- **Leakage:** nhãn sinh từ chính cạnh KG; hoặc cạnh held-out lọt vào đồ thị encode của bất kỳ module nào.
- **So sánh không công bằng:** cùng skill universe ESCO, cùng cách biểu diễn nghề, cùng chuẩn hóa, cùng bộ lọc.
- **Anisotropy:** center embedding hoặc dùng rank.
- **Tuning trên test:** λ, β, θ, ε, τ chỉ chọn trên dev careers.

---

## 8. Bài học từ bài báo OPCR (Ibrahim et al.)

**Nên lấy**
1. Tương đồng ontology theo phân cấp IS-A làm baseline "KG nhưng không học" (R2), cải tiến bằng trọng số theo độ sâu hoặc information content.
2. Ý tưởng so khớp theo tầng, nhưng lấy trọng số từ nguồn có cơ sở (essential/optional của ESCO, mức I/T/U trong CLO) thay vì khảo sát.
3. Giao thức người dùng: xếp hạng chuyên gia so với xếp hạng hệ thống; bảng Likert các chiều accuracy, familiarity, novelty, diversity, trust, và câu hỏi "hệ thống giải thích vì sao gợi ý".
4. Cảnh báo diversity: ontology matching kéo các item cùng cụm lên top; cosine trên embedding có nguy cơ tương tự, nên cần MMR hoặc gap còn lại.
5. Định vị related work: OPCR nối course → job trực tiếp bằng một cạnh `LeadTo`, không có tầng trung gian; KG của bạn đi course → skill → occupation nên có evidence path giải thích được.
6. Lập luận ontology item giải cold-start cho item mới, hỗ trợ phần inductive evaluation.
7. Quy trình "Ontology Development 101": dùng competency questions làm bộ test cho KG.

**Không nên lấy**
- CF/OKNN và hàm chấm 50/30/10/10: không có lịch sử rating, và trọng số chỉnh tay.
- Học phí, địa điểm, xếp hạng trường, NSS: chỉ có nghĩa khi chọn chương trình giữa các trường.
- Cách đánh giá của họ: người dùng chỉ chấm item đã hiển thị (exposure bias), Spearman trên 5 item độ phân giải thấp, metric "recovery" không chuẩn, không có kiểm định thống kê.
- Ontology của họ là taxonomy thuộc tính (title, subject, location), không có tầng kỹ năng, nên không so sánh được về độ sâu với KG của bạn.

---

## 9. Kế hoạch kiểm thử

Dùng `student_04_sem03_hoc_cham.md` làm fixture. Kiểm thử chấp nhận:
1. Không môn nào trong 17 môn đã học/đang học xuất hiện trong đầu ra.
2. Mọi môn có tiên quyết chưa đạt đều đứng sau tiên quyết của nó trong cùng gói.
3. Môn chính trị, thể chất, quốc phòng, ngoại ngữ không xuất hiện với vai trò mục tiêu.
4. Cảnh báo `7480104_III` có mặt trong đầu ra.
5. Parser trả đúng 14/3/4/0, nếu không thì dừng.
6. Môn không có tiên quyết cho gói một dòng và `Cần học trước = —`.
7. Cùng `kg_version` và `run_id` cho kết quả lặp lại.
8. Embedding có `kg_version` khác snapshot thì pipeline từ chối chạy.

---

## 10. Rủi ro và kiểm tra dữ liệu

| Rủi ro | Tác động | Giảm thiểu |
|---|---|---|
| Nhóm `7480104_III` thiếu liên kết 15 tín chỉ | Thiếu môn tự chọn chuyên ngành trong ứng viên | Kiểm tra liên kết `CO_HOC_PHAN` và `THUOC_NHOM`; nếu chỉ thiếu nhóm thì truy vấn ứng viên qua `CO_HOC_PHAN`; luôn đưa cảnh báo vào đầu ra |
| Khóa nối `ma_hp` ↔ `crawl_course_key` không khớp | Môn của sinh viên không nối được vào KG | Bảng ánh xạ kèm kiểm tra phủ 100% mã trong CTĐT |
| Embedding lỗi thời so với KG | Cosine trên embedding không khớp KG | Gắn `kg_version`, từ chối chạy khi lệch |
| Học phần không có cạnh kỹ năng nào | Không chấm được | Đưa vào nhóm `unscored`, không loại âm thầm |
| Lỗi lan từ Module 1 | Cạnh dự đoán sai đi vào xếp hạng | Trọng số theo confidence, quét τ, báo cáo độ nhạy |
| Tiên quyết bị crawler bỏ sót | Gợi ý môn sinh viên chưa đủ nền | Rà soát môn không tiên quyết ở kỳ muộn |
| Hub bias | Môn nhiều cạnh được điểm cao | Báo cáo Spearman(score, degree); xem xét chuẩn hóa |
| Cặp quan hệ quá tương quan | `β` không xác định | Gộp quan hệ, thêm thuộc tính mức độ |

---

## 11. Giả định cần xác nhận

1. Tên và ngữ nghĩa của 4 quan hệ học phần–kỹ năng và 2 quan hệ nghề–kỹ năng (giả định: essential/optional của ESCO phía nghề).
2. Chiều cạnh `TIEN_QUYET`, `HOC_TRUOC`, `SONG_HANH`, `TUONG_DUONG` trong Neo4j.
3. Loss và decoder hiện tại của Module 2; đồ thị đầu vào là KG mở rộng (đã xác nhận) và có gồm quan hệ học phần–học phần hay không.
4. Cách Module 1 xuất cạnh dự đoán (cột confidence, ngưỡng hiện dùng).
5. Mapping `ma_hp` ↔ `crawl_course_key` và nguyên nhân thiếu liên kết nhóm `7480104_III`.
6. Hệ số cho essential/optional và loại cạnh (dạy/bổ trợ) dùng làm prior.

---

## 12. Danh sách việc theo thứ tự ưu tiên

1. Chốt các giả định ở Mục 11.
2. Sửa encoder: E1 → E2 → E3 → E6 → E7 → S1 → E4 → E5; mỗi bước đo bằng ablation theo quan hệ.
3. Chuẩn hóa hợp đồng dữ liệu giữa hai module (provenance, confidence, split chung, version).
4. Xây `state.py`, `kg_client.py`, `candidates.py`, và `GapScorer` trước (baseline, không phụ thuộc huấn luyện), rồi `SBERTScorer`, rồi `EmbedScorer`.
5. Xây `rerank.py` với gói tiên quyết và MMR; chạy bộ kiểm thử Mục 9.
6. Thu nhãn pooling từ giảng viên (graded 0–3), chốt tập career dev/test.
7. Chạy thang R0–R5, ablation, báo cáo với CI.
8. Đồng bộ lại phiếu đăng ký và paper: bỏ knapsack theo kỳ; Module 2 không gọi là link prediction; không claim novelty cho CompGAT; nếu giữ "career-oriented recommendation" trong tiêu đề thì phải có đánh giá ngoại tại bằng nhãn giảng viên, nếu không thì đặt phần gợi ý theo nghề là ứng dụng minh họa kèm case study.
