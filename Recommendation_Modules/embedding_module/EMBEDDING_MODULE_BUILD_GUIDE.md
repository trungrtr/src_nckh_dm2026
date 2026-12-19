# Hướng dẫn Build Module Embedding (CompGAT)
# Tính Career Relevance Score cho Học phần & Nghề nghiệp

---

## 0. Bối cảnh & Mục tiêu

### Vị trí trong hệ thống

Module này là **Phase 2 — Representation Learning**, nằm giữa hai module đã có:

```
[Link Prediction - CompGCN]          <-- đã build, thư mục riêng
          ↓
[Embedding Module - CompGAT]         <-- module này (build mới)
          ↓
[Recommendation - Knapsack]          <-- sẽ dùng output của module này
```

### Mục tiêu cụ thể

Huấn luyện một **CompGAT encoder** để embed toàn bộ node trong đồ thị (HocPhan, KyNangESCO, NgheNghiepESCO) vào cùng một không gian vector. Sau khi train:

- `embedding(HocPhan_X)` gần với `embedding(NgheNghiepESCO_Y)` → học phần X phù hợp với nghề Y
- Cosine similarity giữa hai vector này chính là **Career Relevance Score** đầu vào của Knapsack

### Tại sao không dùng lại CompGCN của link prediction

CompGCN (phase 1) được train **chỉ để link prediction** giữa `HocPhan` và `KyNangESCO` — nó không có node `NgheNghiepESCO` trong đồ thị huấn luyện. Không thể tái dùng trực tiếp embedding đó để so sánh HP vs NN.

---

## 1. Môi trường & Cấu trúc thư mục

### 1.1 Dùng chung venv của link_prediction

**KHÔNG tạo venv mới.** Kích hoạt venv của module link prediction:

```bash
# Linux / Mac
source ../link_prediction/.venv/bin/activate

# Windows
..\link_prediction\.venv\Scripts\activate
```

Nếu cần thêm package, cài vào đúng venv đó:

```bash
pip install umap-learn   # chỉ nếu cần visualize embedding (optional)
```

### 1.2 Cấu trúc thư mục module mới

```
embedding_module/
├── EMBEDDING_MODULE_BUILD_GUIDE.md       # file này
├── configs/
│   └── default_config.yaml               # toàn bộ hyperparameter
├── src/
│   ├── data/
│   │   ├── graph_loader.py               # load + mở rộng graph từ Neo4j
│   │   ├── feature_builder.py            # khởi tạo node features (SBERT)
│   │   └── negative_sampler.py           # curriculum negative sampling
│   ├── models/
│   │   ├── compgat_layer.py              # 1 lớp CompGAT (composition + attention)
│   │   └── compgat_encoder.py            # stack 2 lớp CompGAT → encoder hoàn chỉnh
│   ├── training/
│   │   ├── loss.py                       # GraphSAGE loss + Triplet loss
│   │   └── trainer.py                    # training loop, checkpoint, logging
│   └── evaluation/
│       └── proxy_eval.py                 # đánh giá bằng proxy metric (không có ground truth)
├── scripts/
│   ├── train.py                          # entry point huấn luyện
│   ├── export_embeddings.py              # xuất embedding ra file + Neo4j
│   └── visualize_embeddings.py           # t-SNE / UMAP sanity check (optional)
└── data/
    └── embeddings/                       # output: .npy files
        ├── hoc_phan_embeddings.npy
        ├── nghe_nghiep_embeddings.npy
        ├── ky_nang_embeddings.npy
        └── node_id_map.json              # map node_id → index trong .npy
```

### 1.3 Import code từ link_prediction

Tái dùng code có sẵn, **KHÔNG copy file**. Thêm path vào đầu các file cần dùng:

```python
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), "../../link_prediction"))

# Sau đó import bình thường
from src.features.node_init import build_sbert_features
from src.data.neo4j_connector import Neo4jConnector
```

Các file cụ thể nên tái dùng từ link_prediction:
- `src/features/node_init.py` → SBERT feature builder cho HocPhan và KyNangESCO
- `src/data/neo4j_connector.py` → kết nối Neo4j
- `configs/neo4j_config.yaml` → thông tin kết nối DB (đọc chung, không copy)

---

## 2. Đồ thị đầu vào (Extended Graph)

### 2.1 Node types cần load

| Node type | Nguồn | Thuộc tính dùng để init feature |
|---|---|---|
| `HocPhan` | Neo4j | `ma_hoc_phan`, `ten_en`, `mo_ta_tom_tat_en`, `loai_hoc_phan` |
| `KyNangESCO` | Neo4j | `preferred_label`, `description`, `skill_type`, `uniskill_domain` |
| `NgheNghiepESCO` | Neo4j | `preferred_label`, `description`, `isco_group` |
| `CLO` | Neo4j | `description_en` |
| `MucTieuHocPhan` | Neo4j | `description_en`, `loai_muc_tieu` |

> **Khác với CompGCN phase 1:** node `NgheNghiepESCO` là node mới, bắt buộc phải thêm vào đây.

### 2.2 Edge types & trọng số

Mỗi loại cạnh có ý nghĩa trọng số khác nhau — **không normalize chung**:

| Edge type | Nguồn | Trọng số gốc | Cách dùng trong Attention |
|---|---|---|---|
| `TEACHES_SKILL` | M4 output | `validation_confidence` (0.0–1.0) | dùng trực tiếp làm prior |
| `TEACHES_KNOWLEDGE` | M4 output | `validation_confidence` (0.0–1.0) | dùng trực tiếp làm prior |
| `SUPPORTS_SKILL` | M5 output | `validation_confidence` (0.0–1.0) | nhân hệ số `0.6` trước khi dùng |
| `SUPPORTS_KNOWLEDGE` | M5 output | `validation_confidence` (0.0–1.0) | nhân hệ số `0.6` trước khi dùng |
| `REQUIRES_SKILL` | ESCO data | `essential` (0.0 hoặc 1.0) | dùng trực tiếp làm prior |
| `HAS_CLO` | CTDT data | không có | gán cố định `w = 1.0` |
| `HAS_OBJECTIVE` | CTDT data | không có | gán cố định `w = 1.0` |

> **Lý do SUPPORTS nhân 0.6:** SUPPORTS_SKILL thể hiện quan hệ yếu hơn TEACHES_SKILL về bản chất. Hệ số 0.6 là giá trị khởi đầu — có thể tune sau.

### 2.3 Thêm inverse edges

Với mỗi edge `(u → v, relation_type r)`, tạo thêm `(v → u, relation_type r_inverse)`. Đây là yêu cầu bắt buộc của CompGCN/CompGAT để message passing hai chiều hoạt động đúng.

```python
# Ví dụ
("HocPhan", "TEACHES_SKILL", "KyNangESCO")
("KyNangESCO", "TEACHES_SKILL_INV", "HocPhan")  # inverse
```

Tổng số relation types sau khi thêm inverse = 14 (7 loại × 2 chiều).

---

## 3. Khởi tạo Node Features

### 3.1 HocPhan và KyNangESCO

Tái dùng hoàn toàn `node_init.py` từ link_prediction. SBERT model đang dùng: `all-MiniLM-L6-v2` (output dim = 384).

Text template cho từng node type:
- **HocPhan:** `"{ten_en}. {mo_ta_tom_tat_en}"`
- **KyNangESCO:** `"{preferred_label}. {description}"` (nếu `description` rỗng thì chỉ dùng `preferred_label`)

### 3.2 NgheNghiepESCO (node mới)

Build feature tương tự, cùng SBERT model:
- **NgheNghiepESCO:** `"{preferred_label}. {description}"`

> Phải dùng **cùng một SBERT model instance** để encode tất cả node types → đảm bảo cùng không gian vector ban đầu trước khi đưa vào GNN.

### 3.3 CLO và MucTieuHocPhan

```python
# CLO
text = description_en  # field có sẵn

# MucTieuHocPhan — thêm prefix để phân biệt loại
prefix_map = {
    "KIEN_THUC": "Knowledge objective: ",
    "KY_NANG":   "Skill objective: ",
    "TU_CHU":    "Autonomy objective: "
}
text = prefix_map.get(loai_muc_tieu, "") + description_en
```

---

## 4. Kiến trúc CompGAT

### 4.1 Một lớp CompGAT (`compgat_layer.py`)

Đây là phần core, implement theo thứ tự sau:

**Bước 1 — Composition:** Với mỗi cạnh `(u, r, v)`, tính message từ neighbor `u`:

```
φ(h_u, r) = h_u - r_embed   # SubtractionOp
msg_u = W_shared · φ(h_u, r)
```

`W_shared` là ma trận trọng số **dùng chung** cho tất cả relation types — đây là điểm khác biệt cốt lõi so với R-GCN.

**Bước 2 — Attention score:** Tính raw attention score kết hợp learned + prior:

```
e_ij = LeakyReLU( a^T · [W·h_i || msg_u] ) + λ · w_edge
```

Trong đó:
- `a` là vector attention tham số (học được)
- `||` là concatenation
- `w_edge` là trọng số cạnh đã scale theo bảng ở mục 2.2
- `λ = 0.3` (giá trị khởi đầu, có thể tune)

**Bước 3 — Normalize và aggregate:**

```
α_ij = softmax over all neighbors j of i: e_ij
h'_i = σ( Σ_j α_ij · msg_j )
```

**Bước 4 — Residual connection với h0:**

```python
# Trong forward(), luôn giữ lại h0 từ lớp đầu tiên
h_out = h_layer + 0.5 * h0   # giống CompGCN gốc
```

### 4.2 Stack 2 lớp (`compgat_encoder.py`)

```python
class CompGATEncoder(nn.Module):
    def __init__(self, in_dim, hidden_dim, out_dim, num_relations, dropout=0.2):
        # Layer 1: in_dim → hidden_dim
        # Layer 2: hidden_dim → out_dim
        # out_dim = 64 (xem config)

    def forward(self, x_dict, edge_index_dict, edge_weight_dict):
        h0 = {ntype: self.proj(x) for ntype, x in x_dict.items()}  # project to hidden_dim
        h1 = self.layer1(h0, edge_index_dict, edge_weight_dict)
        h1 = F.elu(h1)
        h1 = F.dropout(h1, p=self.dropout, training=self.training)
        h2 = self.layer2(h1, edge_index_dict, edge_weight_dict, h0=h0)
        return h2  # dict: {node_type: tensor [N, 64]}
```

> **Không dùng 3 lớp** — graph HP→KN→NN chỉ dài 2 hops, thêm lớp thứ 3 gây over-smoothing.

### 4.3 Hyperparameters (ghi vào `configs/default_config.yaml`)

```yaml
model:
  encoder_type: compgat
  in_dim: 384           # SBERT output dim
  hidden_dim: 128
  out_dim: 64           # embedding dim cuối cùng
  num_layers: 2
  dropout: 0.2
  attention_lambda: 0.3 # λ cho attention prior từ edge weight
  supports_scale: 0.6   # hệ số giảm trọng số SUPPORTS so với TEACHES

training:
  epochs: 200
  lr: 0.001
  weight_decay: 1e-4    # L2 regularization
  batch_size: null       # full-batch (graph nhỏ, ~1100 edges)
  main_loss_weight: 1.0
  triplet_loss_weight: 0.3
  triplet_margin: 0.5
  neg_samples_per_pos: 5
  curriculum_warmup_epochs: 30  # epoch chuyển từ random → hard negatives
  patience: 20          # early stopping
  seed: 42

export:
  output_dir: data/embeddings/
  neo4j_property_name: compgat_embedding  # tên property ghi lên Neo4j node
```

---

## 5. Hàm Loss

### 5.1 Main loss — GraphSAGE unsupervised link prediction

Áp dụng cho 2 loại cạnh chính:
- `HocPhan –[TEACHES/SUPPORTS]→ KyNangESCO`
- `KyNangESCO –[REQUIRES_SKILL]→ NgheNghiepESCO`

```python
def unsupervised_loss(z_u, z_v_pos, z_v_neg):
    """
    z_u:     embedding của node nguồn    [B, d]
    z_v_pos: embedding của node đích thật [B, d]
    z_v_neg: embedding của negative nodes [B, K, d]
    """
    pos_score = F.cosine_similarity(z_u, z_v_pos)                   # [B]
    neg_score = F.cosine_similarity(
        z_u.unsqueeze(1).expand_as(z_v_neg), z_v_neg
    ).mean(dim=1)                                                     # [B]
    loss = -torch.log(torch.sigmoid(pos_score - neg_score)).mean()
    return loss
```

### 5.2 Auxiliary loss — Triplet loss cho alignment HP–NN

Mục đích: kéo embedding HocPhan gần NgheNghiepESCO phù hợp, **không cần nhãn HP–NN trực tiếp**. Dùng KyNangESCO làm cầu nối:

```
Triplet: (KyNang_anchor, NgheNghiep_positive, NgheNghiep_negative)
- KyNang_anchor: một KyNangESCO bất kỳ
- NgheNghiep_positive: NN có cạnh REQUIRES_SKILL đến KyNang đó
- NgheNghiep_negative: NN KHÔNG có cạnh REQUIRES_SKILL đến KyNang đó
```

```python
def triplet_loss(z_anchor, z_pos, z_neg, margin=0.5):
    d_pos = 1 - F.cosine_similarity(z_anchor, z_pos)  # cosine distance
    d_neg = 1 - F.cosine_similarity(z_anchor, z_neg)
    loss = F.relu(d_pos - d_neg + margin).mean()
    return loss
```

### 5.3 Tổng loss

```python
total_loss = (config.main_loss_weight  * main_loss
            + config.triplet_loss_weight * aux_triplet_loss)
```

---

## 6. Negative Sampling

### 6.1 Curriculum sampling (quan trọng với sparse graph)

```python
def sample_negatives(pos_edge, all_nodes, epoch, config):
    if epoch < config.curriculum_warmup_epochs:
        # Random negatives — epoch đầu
        return random_negatives(pos_edge, all_nodes)
    else:
        # Hard negatives — cùng domain nhưng sai kỹ năng
        return hard_negatives(pos_edge, all_nodes)
```

### 6.2 Hard negative strategy

Với một cạnh `(HP_i, TEACHES_SKILL, KN_j)`:
- **Hard negative KN:** chọn các KyNangESCO có `uniskill_domain` giống với `KN_j` nhưng không có cạnh thực với `HP_i`
- **Hard negative NN:** chọn NgheNghiepESCO có `isco_group` gần với NN positive nhưng không có `REQUIRES_SKILL` đến `KN_j`

---

## 7. Training Loop (`trainer.py`)

```python
def train(config):
    # 1. Load graph
    data = load_extended_graph(config)          # HeteroData với NgheNghiepESCO

    # 2. Init features
    x_dict = build_all_features(data, config)   # SBERT cho tất cả node types

    # 3. Init model
    model = CompGATEncoder(...)
    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=config.lr,
        weight_decay=config.weight_decay
    )

    best_val_loss = float('inf')
    patience_counter = 0

    for epoch in range(config.epochs):
        model.train()
        optimizer.zero_grad()

        # Forward pass — full batch
        z_dict = model(x_dict, data.edge_index_dict, data.edge_weight_dict)

        # Tính loss
        loss_main    = compute_main_loss(z_dict, data, config, epoch)
        loss_triplet = compute_triplet_loss(z_dict, data, config)
        loss = (config.main_loss_weight  * loss_main
              + config.triplet_loss_weight * loss_triplet)

        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        optimizer.step()

        # Logging mỗi 10 epoch
        if epoch % 10 == 0:
            print(f"Epoch {epoch:4d} | loss={loss:.4f} | main={loss_main:.4f} | triplet={loss_triplet:.4f}")

        # Early stopping theo proxy metric
        val_score = proxy_eval(z_dict, data)
        if val_score < best_val_loss:
            best_val_loss = val_score
            save_checkpoint(model, config, epoch)
            patience_counter = 0
        else:
            patience_counter += 1
            if patience_counter >= config.patience:
                print(f"Early stopping tại epoch {epoch}")
                break

    # Load best checkpoint
    model = load_checkpoint(config)
    return model, z_dict
```

---

## 8. Đánh giá (Proxy Metric — không có ground truth)

Vì không có nhãn "HP X phù hợp với NN Y", dùng 2 proxy metric:

### 8.1 Skill-mediated rank correlation

Với mỗi cặp `(HP_i, NN_j)`:
1. **Embedding score** = `cosine_sim(z_HP_i, z_NN_j)`
2. **Rule-based score** = tỉ lệ kỹ năng HP_i covers trong `REQUIRES_SKILL` của NN_j (union-based coverage hiện tại)
3. Tính Spearman correlation giữa 2 cột score trên toàn bộ cặp HP–NN

Kỳ vọng: correlation > 0.5 nghĩa là embedding nắm bắt được signal tương đương rule-based, và có thêm khả năng generalize hơn.

### 8.2 Embedding space sanity check

```python
# visualize_embeddings.py
from umap import UMAP

reducer = UMAP(n_components=2, random_state=42)
z_all = np.vstack([z_hoc_phan, z_ky_nang, z_nghe_nghiep])
labels = ["HP"] * len(z_hoc_phan) + ["KN"] * len(z_ky_nang) + ["NN"] * len(z_nghe_nghiep)
coords = reducer.fit_transform(z_all)
# Plot và check: HP cùng loại_hoc_phan cluster gần nhau, cluster HP gần NN liên quan
```

---

## 9. Export Embeddings (`export_embeddings.py`)

### 9.1 Lưu ra file

```python
import numpy as np, json

np.save("data/embeddings/hoc_phan_embeddings.npy", z_hoc_phan)
np.save("data/embeddings/nghe_nghiep_embeddings.npy", z_nghe_nghiep)
np.save("data/embeddings/ky_nang_embeddings.npy", z_ky_nang)

# Map node_id → index trong array
with open("data/embeddings/node_id_map.json", "w") as f:
    json.dump(node_id_map, f, ensure_ascii=False, indent=2)
```

### 9.2 Ghi lên Neo4j (optional, cho production)

```python
# Ghi embedding trực tiếp lên Node property
query = """
MATCH (n:HocPhan {ma_hoc_phan: $ma_hoc_phan})
SET n.compgat_embedding = $embedding
"""
for ma_hp, emb in zip(ma_hoc_phan_list, z_hoc_phan):
    session.run(query, ma_hoc_phan=ma_hp, embedding=emb.tolist())
```

---

## 10. Output cho Recommendation Module

Module Recommendation (Knapsack) sẽ gọi:

```python
import numpy as np, json

# Load
z_hp  = np.load("data/embeddings/hoc_phan_embeddings.npy")       # [N_hp, 64]
z_nn  = np.load("data/embeddings/nghe_nghiep_embeddings.npy")     # [N_nn, 64]
id_map = json.load(open("data/embeddings/node_id_map.json"))

# Tính Career Relevance Score cho một NN target
def get_relevance_scores(target_nn_id: str) -> dict:
    nn_idx = id_map["NgheNghiepESCO"][target_nn_id]
    z_target = z_nn[nn_idx]                                       # [64]

    scores = {}
    for hp_id, hp_idx in id_map["HocPhan"].items():
        z_hp_i = z_hp[hp_idx]                                    # [64]
        cosine = np.dot(z_hp_i, z_target) / (
            np.linalg.norm(z_hp_i) * np.linalg.norm(z_target) + 1e-8
        )
        # Normalize về [0, 1]
        scores[hp_id] = float((cosine + 1) / 2)

    return scores  # {ma_hoc_phan: score}
```

Score này được đưa vào Knapsack kết hợp với constraint môn tiên quyết và giới hạn tín chỉ.

---

## 11. Thứ tự build (checklist cho agent)

Thực hiện **đúng thứ tự** sau, xác nhận từng bước trước khi chuyển tiếp:

- [ ] **Bước 1** — Tạo cấu trúc thư mục theo mục 1.2
- [ ] **Bước 2** — Verify import từ `link_prediction` hoạt động (test load `neo4j_connector` và `node_init`)
- [ ] **Bước 3** — Implement `graph_loader.py`: load graph cũ + thêm `NgheNghiepESCO` node + `REQUIRES_SKILL` edge + inverse edges → in ra số lượng node/edge của từng type để verify
- [ ] **Bước 4** — Implement `feature_builder.py`: encode tất cả node types bằng SBERT → verify shape `[N, 384]` cho mỗi type
- [ ] **Bước 5** — Implement `compgat_layer.py`: composition op + attention + aggregate → test forward pass với dummy data, verify output shape
- [ ] **Bước 6** — Implement `compgat_encoder.py`: stack 2 lớp + residual → verify full forward pass
- [ ] **Bước 7** — Implement `loss.py`: main loss + triplet loss → verify loss không phải NaN sau epoch đầu
- [ ] **Bước 8** — Implement `negative_sampler.py`: random + hard negatives
- [ ] **Bước 9** — Implement `trainer.py`: full training loop với early stopping → train thử 10 epoch, kiểm tra loss giảm
- [ ] **Bước 10** — Implement `proxy_eval.py`: tính Spearman correlation với rule-based scores
- [ ] **Bước 11** — Train đủ → export embeddings ra `.npy` + `node_id_map.json`
- [ ] **Bước 12** — Chạy `visualize_embeddings.py`, kiểm tra cluster hợp lý (optional nhưng khuyên dùng)

---

## 12. Những điều KHÔNG làm

- **KHÔNG** tạo venv mới — dùng venv của `link_prediction`
- **KHÔNG** copy file từ `link_prediction` — import trực tiếp
- **KHÔNG** dùng `L=3` lớp GNN — graph chỉ dài 2 hops (HP→KN→NN)
- **KHÔNG** normalize chung trọng số TEACHES và SUPPORTS trước khi đưa vào attention — scale riêng từng loại
- **KHÔNG** dùng embedding dim > 64 — sparse graph (~1100 edges) không đủ signal cho không gian lớn hơn
- **KHÔNG** dùng R-GCN thay CompGAT — R-GCN học ma trận riêng per-relation type, 10 relation types × graph nhỏ = overfit ngay
- **KHÔNG** bỏ triplet loss — nếu chỉ dùng main loss, embedding HP và NN học không gian riêng biệt, cosine similarity HP–NN không có nghĩa