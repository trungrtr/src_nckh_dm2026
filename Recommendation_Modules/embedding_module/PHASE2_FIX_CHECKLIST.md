# Phase 2 — Danh sách Điểm Cần Sửa & Bổ Sung
> **Scope:** `scoring_interface.py` · `step2_train.py` · `loss.py` · Neo4j ESCO data  
> **Mục tiêu:** Tăng độ chính xác của Scoring Interface làm value input cho Knapsack Phase 3

---

## Trạng thái tổng quan

| Nhóm | Vấn đề | File | Trạng thái |
|---|---|---|---|
| A | CSLS broken | `scoring_interface.py` | 🟡 Đang fix (A1+A2 done, A3 pending) |
| B | Score normalization sai | `scoring_interface.py` | ⬜ Chưa làm |
| C | ESCO mapping lỗi | Neo4j data | ⬜ Chưa làm |
| D | SBERT lexical bias | `scoring_interface.py` | ⬜ Chưa làm |
| E | Edge cases output | `scoring_interface.py` | ⬜ Chưa làm |
| F | Calibration | config/params | ⬜ Chờ A+B xong |
| G | GNN training broken | `step2_train.py` `loss.py` | 🟡 Đang fix (G1-G7 done) |
| C | ESCO mapping lỗi | Neo4j data | ⬜ Chưa làm |
| F | Calibration | config/params | ⬜ Chưa làm |

---

## Nhóm A — CSLS Broken (Critical)
> **Triệu chứng:** ~90% kết quả top-1 = đúng 75.00 → Embed Score ≈ 0 hoàn toàn; 25% GNN bị vô hiệu hóa.

### ✅ A1 — Giảm `csls_k` từ 5 → 2
- **File:** `scoring_interface.py`
- **Lý do:** Với chỉ 30 career nodes, k=5 chiếm 17% toàn bộ không gian → penalty phá hủy signal
- **Trạng thái:** ✅ Done

### ✅ A2 — Thay ReLU bằng Shift + MinMax Normalization
- **File:** `scoring_interface.py`
- **Lý do:** ReLU clip hàng loạt CSLS scores về 0 → embed component không contribute
- **Fix:**
```python
# BEFORE
embed_norm = np.maximum(0, raw_csls)

# AFTER
shifted = raw_csls - raw_csls.min()
embed_norm = shifted / (shifted.max() + 1e-8)
```
- **Trạng thái:** ✅ Done

### ✅ A3 — Retrain GNN (Xem Nhóm G)
- **File:** `step2_train.py`, `loss.py`
- **Lý do:** Sau A1+A2, Pencak Silat rank 2 cho Cloud Engineer — embedding hoàn toàn noise
- **Bằng chứng từ loss log:**
  - Loss spike từ 1.49 → 2.73 ở epoch 40 = gradient explosion
  - Triplet Loss flat 0.27 suốt 40 epoch = toàn easy negatives, gradient ≈ 0
  - Early stop ở epoch 46, model chưa học được cấu trúc phân loại
- **Trạng thái:** ⬜ Xem chi tiết Nhóm G

---

## Nhóm B — Score Normalization Sai (Critical với Knapsack)
> **Triệu chứng:** Rank-1 của mọi career luôn = 75.00 bất kể kết nối yếu hay mạnh. Knapsack không phân biệt được giá trị tuyệt đối.

### ⬜ B1 — Bỏ per-career MaxNorm, chuyển sang Global Normalization
- **File:** `scoring_interface.py`
- **Lý do:** Per-career MaxNorm khiến "Quản trị mạng → Cloud Engineer (weak)" = "CSDL → DB Admin (strong)" = 75.00. Knapsack nhận value sai.
- **Fix:**
```python
# BEFORE: normalize trên từng career riêng lẻ
norm_path = raw_path / raw_path.max()  # per-career

# AFTER: normalize trên toàn bộ matrix (course × career)
all_raw = path_matrix.values.flatten()
p95 = np.percentile(all_raw[all_raw > 0], 95)  # dùng 95th percentile thay vì max tuyệt đối
norm_path_matrix = np.clip(path_matrix / p95, 0, 1)
```

### ⬜ B2 — Thêm Log-Scaling trước Normalize
- **File:** `scoring_interface.py`
- **Lý do:** Path Score chỉ có ~5 mức rời rạc (bội số của 1/7) do ESCO weights nguyên → granularity thấp
- **Fix:**
```python
# Thêm log1p transform trước normalization
log_path = np.log1p(raw_path_matrix)
norm_path = log_path / (np.log1p(p95) + 1e-8)
```

### ✅ B3 — Đổi `max()` → Weighted Sum với Diminishing Returns
- **File:** `scoring_interface.py`
- **Lý do:** `max()` bỏ qua breadth của kết nối. Môn phủ 5 kỹ năng Essential nên khác với môn chỉ có 1 kỹ năng Essential.
- **Fix:**
```python
# BEFORE
path_score = max(path_weights)  # chỉ lấy path tốt nhất

# AFTER
decay = 0.8
sorted_weights = sorted(path_weights, reverse=True)
path_score = sum(w * (decay ** i) for i, w in enumerate(sorted_weights))
```

---

## Nhóm C — ESCO Mapping Lỗi (High)
> **Triệu chứng:** Một số môn học có path score cao nhưng sai về nghiệp vụ → edge sai trong Neo4j.

### ⬜ C1 — PHP → Kỹ sư dữ liệu (rank 3, 48.21)
- **Vấn đề:** PHP không thuộc core skill của Data Engineer
- **Debug query:**
```cypher
MATCH path = (hp:HocPhan {ten: "Lập trình web phía máy chủ bằng ngôn ngữ PHP"})
  -[:TEACHES_SKILL|SUPPORTS_SKILL]->(ky:KyNangESCO)
  <-[:REQUIRES_SKILL]-(nn:NgheNghiepESCO {ten: "Kỹ sư dữ liệu"})
RETURN ky.preferredLabel, ky.skillType,
       relationships(path)[1].relationType as esco_link
```
- **Fix:** Đổi `relationType` của skill liên quan từ `Essential` → `Optional` hoặc remove edge

### ⬜ C2 — Kiểm thử phần mềm → An toàn/Bảo mật hệ thống (rank 1, 75.00)
- **Vấn đề:** Testing ≠ Security. Testing đang ngang hàng với Mã hóa an toàn cho vai trò Security
- **Debug query:**
```cypher
MATCH (hp:HocPhan {ten: "Kiểm thử phần mềm"})
  -[:TEACHES_SKILL]->(ky:KyNangESCO)
  <-[:REQUIRES_SKILL]-(nn:NgheNghiepESCO {ten: "Chuyên viên An toàn / Bảo mật hệ thống"})
RETURN ky.preferredLabel, ky.skillType, relationships[1].relationType
```
- **Fix:** `vulnerability assessment` liên quan Testing→Security: hạ xuống `Optional`

### ⬜ C3 — Vật lý đại cương → Nhà phân tích dữ liệu (rank 5, 36.84)
- **Vấn đề:** Không có quan hệ thực sự, likely link qua `mathematics` với weight sai
- **Fix:** Tìm skill bridge và xóa hoặc hạ weight về Optional

### ⬜ C4 — Soft-skill courses xuất hiện quá nhiều career
- **Vấn đề:** "Giao tiếp trong môi trường làm việc" lọt top-5 của Helpdesk, Security, Operations... Không có giá trị phân biệt cho Knapsack
- **Fix:** Thêm penalty factor trong scoring cho `skillType = "transversal_skill"`
```python
TRANSVERSAL_PENALTY = 0.5  # nhân thêm vào path weight nếu skill là transversal
if skill_type == "transversal_skill":
    weight *= TRANSVERSAL_PENALTY
```

---

## Nhóm D — SBERT Lexical Bias (High)
> **Triệu chứng:** Embed Score tạo false positive cao bất thường do trùng từ khóa bề mặt, không phải semantic thật.

### ⬜ D1 — Thêm Surface Overlap Penalty
- **File:** `scoring_interface.py`
- **Các trường hợp bị ảnh hưởng:**
  - "Nhập môn **nghiên cứu khoa học**" → "Nhà **khoa học** dữ liệu": embed_norm = 0.756 → final 93.90
  - "**Phân tích** và thiết kế hệ thống" → "Kỹ sư AI/ML": embed_norm = 0.625 → final 90.62
- **Fix:**
```python
NOISE_WORDS = {"nhập môn", "đại cương", "cơ sở", "ứng dụng", "nguyên lý"}

def surface_overlap_penalty(course_name: str, career_name: str) -> float:
    """Trả về penalty [0.5, 1.0] — 1.0 = không bị penalty"""
    course_tokens = set(course_name.lower().split()) - NOISE_WORDS
    career_tokens = set(career_name.lower().split()) - NOISE_WORDS
    overlap = len(course_tokens & career_tokens) / (len(career_tokens) + 1e-8)
    # Penalty nếu overlap cao nhưng course không phải chuyên ngành
    if overlap > 0.4 and "nhập môn" in course_name.lower():
        return 0.5
    return 1.0

# Apply vào embed score
embed_score *= surface_overlap_penalty(course_name, career_name)
```

### ✅ D2 — Thêm Cross-Encoder Re-ranking cho Top-5
- **File:** `scoring_interface.py`
- **Lý do:** Bi-encoder (SBERT) dễ bị lexical bias; cross-encoder đọc cả ngữ cảnh hai chiều
- **Fix:**
```python
from sentence_transformers import CrossEncoder

cross_encoder = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")

def rerank_top_candidates(career_desc: str, top_candidates: list[tuple]) -> list[tuple]:
    pairs = [(career_desc, course_name) for course_name, _ in top_candidates]
    ce_scores = cross_encoder.predict(pairs)
    # Blend: 60% IWSPS score gốc + 40% cross-encoder
    reranked = [
        (course, 0.6 * score + 0.4 * float(ce))
        for (course, score), ce in zip(top_candidates, ce_scores)
    ]
    return sorted(reranked, key=lambda x: -x[1])
```
- **Lưu ý:** Chỉ chạy cho top-10 ứng viên trước khi lấy top-5 → cost thấp

---

## Nhóm E — Edge Cases & Output (Medium)

### ⬜ E1 — Filter hoặc xử lý kết quả score = 0.00
- **File:** `scoring_interface.py`
- **Vấn đề:** Cloud Engineer rank 2–5 đều 0.00/100 → Knapsack nhận value=0 → không allocate credit
- **Fix:**
```python
MIN_DISPLAY_THRESHOLD = 5.0

def get_top_k_scores(scores: dict, k: int = 5) -> list[tuple]:
    filtered = [(c, s) for c, s in scores.items() if s >= MIN_DISPLAY_THRESHOLD]
    top_k = sorted(filtered, key=lambda x: -x[1])[:k]
    
    # Nếu không đủ k kết quả: gắn warning thay vì im lặng
    if len(top_k) < k:
        print(f"[WARNING] Career có coverage thấp: chỉ {len(top_k)}/{k} môn đạt ngưỡng điểm")
    return top_k
```

### ⬜ E2 — Thêm Career Coverage Metric vào output
- **File:** `scoring_interface.py` + output format
- **Mục đích:** Cho Phase 3 biết career nào đang thiếu dữ liệu curriculum (như Cloud Engineer)
- **Bổ sung vào output:**
```python
coverage_score = len([s for s in all_scores.values() if s > 0]) / len(all_scores)
# Ví dụ output:
# "Kỹ sư Cloud": coverage = 3/108 = 2.8%  ← báo hiệu curriculum gap
```

---

## Nhóm F — Calibration (sau khi A+B+G xong)

### ⬜ F1 — Re-tune trọng số từ 75/25 sau khi CSLS hoạt động đúng
- **File:** `scoring_interface.py`
- **Quy trình:**
  1. Chạy evaluate_all_jobs.py sau khi fix A+G
  2. Đo correlation giữa path_score và embed_score cho 30 careers
  3. Nếu embed vẫn noisy hơn path → thử 85/15
  4. Nếu embed tốt và complementary → thử 70/30

### ⬜ F2 — Calibrate ESCO Weights thêm 1 tier
- **File:** `scoring_interface.py`
- **Hiện tại:** Essential Skill=1.0 | Optional Skill=0.5 | Knowledge=0.7
- **Bổ sung:** `Essential Knowledge` nên = 0.85 (đang bằng Optional Skill là không hợp lý)
```python
ESCO_WEIGHTS = {
    ("essential", "skill/competence"): 1.0,
    ("essential", "knowledge"):        0.85,  # THÊM MỚI
    ("optional",  "skill/competence"): 0.5,
    ("optional",  "knowledge"):        0.35,  # điều chỉnh từ 0.7×0.5
}
```

---

## Nhóm G — GNN Training Broken (Critical)
> **Triệu chứng:** Loss spike 1.49→2.73 ở epoch 40; Triplet Loss flat 0.27 suốt 40 epoch; Early stop epoch 46. Pencak Silat rank 2 cho Cloud Engineer.

### ✅ G1 — Thêm Gradient Clipping (fix spike)
- **File:** `step2_train.py`
- **Thêm TRƯỚC `optimizer.step()`:**
```python
torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
optimizer.step()
```

### ✅ G2 — Đổi optimizer và giảm Learning Rate
- **File:** `step2_train.py`
```python
# BEFORE
optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)

# AFTER
optimizer = torch.optim.AdamW(
    model.parameters(),
    lr=3e-4,          # giảm từ 1e-3 → 3e-4
    weight_decay=1e-4 # L2 regularization chống collapse
)
```

### ✅ G3 — Thêm LR Scheduler (thoát saddle point ở epoch 30)
- **File:** `step2_train.py`
```python
WARMUP_EPOCHS = 10

warmup_scheduler = torch.optim.lr_scheduler.LinearLR(
    optimizer, start_factor=0.1, end_factor=1.0, total_iters=WARMUP_EPOCHS
)
cosine_scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
    optimizer, T_max=200, eta_min=1e-5
)

# Trong training loop:
if epoch <= WARMUP_EPOCHS:
    warmup_scheduler.step()
else:
    cosine_scheduler.step()
```

### ✅ G4 — Thay Random Negative Sampling → Semi-Hard Negative Mining
- **File:** `loss.py`
- **Lý do:** Random sampling tạo toàn easy negatives → Triplet Loss flat → model không học được
```python
class SemiHardTripletLoss(nn.Module):
    def __init__(self, margin: float = 0.8):  # tăng margin từ 0.5 → 0.8
        super().__init__()
        self.margin = margin

    def forward(self, anchor, positive, all_negatives, edge_weights=None):
        d_ap = F.pairwise_distance(anchor, positive, p=2)
        d_an_all = torch.cdist(anchor, all_negatives, p=2)

        # Vùng semi-hard: d(a,p) < d(a,n) < d(a,p) + margin
        lower = d_ap.unsqueeze(1)
        upper = (d_ap + self.margin).unsqueeze(1)
        semi_hard_mask = (d_an_all > lower) & (d_an_all < upper)

        losses = []
        for i in range(anchor.size(0)):
            if semi_hard_mask[i].any():
                d_an = d_an_all[i][semi_hard_mask[i]].min()
            else:
                d_an = d_an_all[i].min()  # fallback: hardest negative
            w = edge_weights[i] if edge_weights is not None else 1.0
            losses.append(w * F.relu(d_ap[i] - d_an + self.margin))

        return torch.stack(losses).mean()
```

### ✅ G5 — Thay/Bổ sung InfoNCE Loss với temperature đúng
- **File:** `loss.py`
- **Lý do:** Temperature 0.07 (SimCLR default) quá nhỏ cho graph ~4000 nodes → collapse
```python
class EdgeWeightedInfoNCE(nn.Module):
    def __init__(self, temperature: float = 0.15):  # 0.07 → 0.15
        super().__init__()
        self.temperature = temperature

    def forward(self, course_emb, skill_emb, edge_weights):
        course_norm = F.normalize(course_emb, dim=-1)
        skill_norm  = F.normalize(skill_emb,  dim=-1)
        logits = torch.mm(course_norm, skill_norm.t()) / self.temperature
        labels = torch.arange(course_emb.size(0), device=course_emb.device)
        ce_loss = F.cross_entropy(logits, labels, reduction='none')
        return (ce_loss * edge_weights).mean()
```

### ✅ G6 — Điều chỉnh trọng số Loss tổng hợp
- **File:** `loss.py`
```python
# BEFORE (implicit): Triplet đóng góp quá ít
# AFTER
w_infonce = 0.6
w_triplet = 0.4  # tăng explicit weight để Triplet có signal
total_loss = w_infonce * loss_infonce + w_triplet * loss_triplet
```

### ✅ G7 — Thêm Embedding Collapse Detection vào training loop
- **File:** `step2_train.py`
- **Mục đích:** Phát hiện collapse sớm thay vì đợi Early Stopping
```python
def check_embedding_collapse(model, data, n_sample=128) -> float:
    """
    Healthy: 0.0–0.3 | Warning: 0.5–0.8 | Collapsed: >0.85
    """
    model.eval()
    with torch.no_grad():
        all_emb = model.encode(data)
        idx = torch.randperm(all_emb.size(0))[:n_sample]
        sample = F.normalize(all_emb[idx], dim=-1)
        sim = torch.mm(sample, sample.t())
        n = sim.size(0)
        avg_sim = (sim.sum() - sim.trace()) / (n * (n - 1))
    return avg_sim.item()

# Trong training loop, mỗi 10 epoch:
if epoch % 10 == 0:
    collapse = check_embedding_collapse(model, data)
    if collapse > 0.85:
        for pg in optimizer.param_groups:
            pg['lr'] *= 0.5  # giảm LR ngay lập tức
```

---

## Thứ tự thực hiện

```
Sprint 1 — Fix ngay, không cần retrain (1–2 giờ)
├── E1: Filter zero-score output
├── B1: Global normalization thay per-career
├── B2: Log-scaling
└── D1: Surface overlap penalty

Sprint 2 — Retrain GNN (core fix)
├── G1: Gradient clipping
├── G2: AdamW + lr=3e-4
├── G3: Warmup + CosineAnnealing scheduler
├── G4: Semi-Hard Triplet Loss
├── G5: InfoNCE temperature=0.15
├── G6: Loss weight 60/40
└── G7: Collapse detection monitor

Sprint 3 — Sau khi GNN retrain xong
├── A3: Verify embed quality (Pencak Silat không còn rank cao)
├── B3: Weighted sum thay max()
├── C1–C4: ESCO mapping fixes (manual Neo4j)
└── F1–F2: Weight calibration 75/25 + ESCO weight tiers

Sprint 4 — Polish
├── D2: Cross-encoder re-ranking
└── E2: Coverage metric output
```

---

## Expected output sau khi hoàn thành

```
# Kỳ vọng cho Kỹ sư Cloud (hiện tại bị broken nhất):
1. Quản trị hệ thống mạng     ~75–85/100  ✓ path score mạnh
2. Mạng máy tính               ~40–55/100  ✓ liên quan
3. Lập trình Hệ thống nhúng   ~25–35/100  ✓ IoT/Edge có liên quan
4. Bảo mật hệ thống            ~20–30/100  ✓ cloud security
5. ...
❌ Pencak Silat không xuất hiện
❌ Kinh tế học không xuất hiện
```

---

*Cập nhật lần cuối sau các buổi làm việc ngày 26/09/2026*  
*Project: NCKH 2026 — Knowledge Graph + GraphRAG Course Recommender*
