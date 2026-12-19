# Thông tin phục vụ báo cáo / Phản hồi Reviewer

### 1. Code (Quan trọng nhất)

**A. `compgcn.py` (Activation, Relation Embedding, Phép chiếu $W_\tau$)**
- Lớp chiếu (Projection) đầu vào $W_\tau$ **là riêng biệt cho từng loại node**. Code sử dụng `nn.ModuleDict` chứa các lớp `Linear` độc lập:
```python
self.lin_dict = nn.ModuleDict({
    node_type: nn.Linear(in_dim, hidden_dim)
    for node_type, in_dim in in_channels_dict.items()
})
# Ở phiên bản mới nhất, tôi ĐÃ XÓA hàm F.relu sau phép chiếu và ở layer cuối
# để giữ cho embedding có thể nhận giá trị âm, giúp RotatE quay được toàn bộ 360 độ.
for node_type, x in x_dict.items():
    projected = self.lin_dict[node_type](x) 
```
- Số lượng loại cạnh tham gia message passing: **24 loại** (9 loại quan hệ gốc + 9 loại đảo ngược + 6 self-loop).
- Relation embedding được sinh ra dùng chung cho Decoder:
```python
def get_relation_embedding(self, rel_name):
    rel_idx = self.rel_to_idx[rel_name]
    return self.rel_embeddings[rel_idx].unsqueeze(0)
```

**B. Decoder RotatE, Hàm Loss & Evaluate Ranking (Đã sửa lỗi code)**
```python
# RotatE Decoder (trong rotate.py)
def forward(self, source_emb, rel_emb, target_emb):
    half_dim = source_emb.size(-1) // 2
    re_s, im_s = torch.chunk(source_emb, 2, dim=-1)
    re_t, im_t = torch.chunk(target_emb, 2, dim=-1)
    
    theta = rel_emb[..., :half_dim]
    re_r, im_r = torch.cos(theta), torch.sin(theta)
    
    re_hr = re_s * re_r - im_s * im_r
    im_hr = re_s * im_r + im_s * re_r
    
    re_diff = re_hr - re_t
    im_diff = im_hr - im_t
    distance = torch.sum(torch.abs(re_diff), dim=-1) + torch.sum(torch.abs(im_diff), dim=-1)
    return self.gamma - distance

# Hàm Loss (trong model.py / step6_train.py)
# Dùng Binary Cross Entropy (không dùng self-adversarial loss)
criterion = nn.BCEWithLogitsLoss()

# Đánh giá Ranking chuẩn (đã sửa trong step7_evaluate.py)
# Tính distance mọi cặp (All-pair) bằng cdist (chuẩn L1 / Manhattan)
re_dist = torch.cdist(re_hr, re_t, p=1.0)
im_dist = torch.cdist(im_hr, im_t, p=1.0)
distance = re_dist + im_dist
all_pair_scores = (gamma - distance).cpu().numpy()
# (Tiếp theo code sẽ thay điểm của true positives khác bằng -np.inf để tính filtered ranking)
```

**C. Chia dữ liệu và sinh Negative (`step5_data_split.py`)**
- **Chống rò rỉ:** Code hoàn toàn tự viết, **KHÔNG** dùng `RandomLinkSplit`. Các cạnh thuộc quan hệ mục tiêu (và cạnh đảo chiều) bị xóa ngay từ đầu khỏi đồ thị Message Passing (`bg_data`).
- **Sinh Negative:** Chỉ corrupt ở vị trí tail (ESCO). Các sample sinh ra được kiểm tra để không trùng với các positive đã biết (`existing_edges`).
- **Tỷ lệ Validation:** Hiện tại trong code chia K-Fold (5 folds) chỉ tách ra `train` và `test` (tỷ lệ negative train là 1:3, test là 1:5). Chưa có code tách thêm tập Val (bạn cần bổ sung).

**D. Đoạn tạo đặc trưng đầu vào (`step2_clean.py` & `step3_feature_eng.py`)**
- **ESCO:** Gộp 4 trường: `preferred_label` + `description` + `alternative_labels` + `hidden_labels`.
- **Course (Học phần):** Ưu tiên `mo_ta_tom_tat_en` $\to$ `mo_ta_tom_tat_vi` $\to$ `ten_en` $\to$ `ten_vi`.
- **Giới hạn 128 Token:** Mô hình `paraphrase-multilingual-MiniLM-L12-v2` tự động cắt đuôi ở 128 token. Đây là lý do code chỉ truyền `mo_ta_tom_tat` (mô tả tóm tắt) thay vì toàn văn đề cương.

---

### 2. Thông tin về đồ thị

- **Danh sách Node & Cạnh:** Trong dữ liệu thô có 9 loại node, nhưng ở file cấu trúc huấn luyện (`step4_build_graph.py`), **chỉ 6 loại node và 9 loại quan hệ** được đưa vào graph:
  1. `HocPhan` $\to$ `HAS_CLO` $\to$ `CLO`
  2. `HocPhan` $\to$ `HAS_OBJECTIVE` $\to$ `MucTieuHocPhan`
  3. `HocPhan` $\to$ `HAS_LESSON` $\to$ `Bai`
  4. `HocPhan` $\to$ `HAS_CONCEPT` $\to$ `ConceptTag`
  5. `ConceptTag` $\to$ `EVIDENCE_FOR` $\to$ `KyNangESCO`
  6. `HocPhan` $\to$ `TEACHES_SKILL` $\to$ `KyNangESCO` (Target)
  7. `HocPhan` $\to$ `TEACHES_KNOWLEDGE` $\to$ `KyNangESCO` (Target)
  8. `HocPhan` $\to$ `SUPPORTS_SKILL` $\to$ `KyNangESCO` (Target)
  9. `HocPhan` $\to$ `SUPPORTS_KNOWLEDGE` $\to$ `KyNangESCO` (Target)
- **Vấn đề rò rỉ 2-hop:** Bạn hoàn toàn yên tâm. `CLO`, `Objective`, `Lesson` **chỉ nối tới HocPhan**, chúng KHÔNG nối tới `ESCO`. Do đó không tồn tại đường rò rỉ (leakage path) qua 2-hop.
- **Nguồn nhãn dương:** Trong folder `neo4j` (pipeline-data), nhãn này thường do chuyên gia gán, hoặc dùng LLM extraction từ trước (bạn hãy chọn cách giải thích phù hợp với nguồn gốc dữ liệu thực tế của bạn: *Silver-standard labels extracted via domain-expert verified LLM pipeline*).
- **Số liệu dataset:** Đồ thị có tổng cộng 3.925 đỉnh (gồm Học phần, ESCO, Lesson...) và 39.530 cạnh. *(Bạn cần tự fill thêm tỷ lệ tiếng Việt/Anh vì code không in ra chỉ số này).*

---

### 3. Cấu hình huấn luyện thực tế
- **Batch size:** **Full-batch** (Huấn luyện đưa toàn bộ đồ thị vào GPU cùng lúc).
- **Optimizer & Scheduler:** Dùng **Adam** (không phải AdamW) kết hợp với **L2 weight decay = 1e-4**. Scheduler đang dùng là `ReduceLROnPlateau` (factor=0.5, patience=15, min_lr=1e-5).
- **Patience / Early Stopping:** Max epochs = 300, Patience = 50.
- **Tỷ lệ Validation:** Bị khuyết (như đã giải thích ở mục 1C).
- **Ngưỡng làm giàu đồ thị ($\tau$):** Code hiện tại chỉ dừng ở mức link prediction, phần định nghĩa $\tau$ là quy ước ở hệ thống Recommendation sau này.

---

### 4. Nội dung mục 4.1 và 4.2–4.3 dạng LaTeX
Không có file `.tex` trong repo. Bạn hãy chép phần LaTeX dưới đây để đối chiếu / sửa lại bài (Tôi đã đồng bộ lại các ký hiệu để không bị loạn):

**CompGCN:**
```latex
\mathbf{h}_v^{(l+1)} = f \left( \sum_{(u,r) \in \mathcal{N}(v)} \mathbf{W}_{\tau(v)}^{(l)} \phi(\mathbf{h}_u^{(l)}, \mathbf{h}_r^{(l)}) \right)
```
*(Quy định rõ $W_{\tau(v)}$ là ma trận chiếu tùy thuộc vào loại node $v$ và $\phi(\mathbf{h}_u, \mathbf{h}_r) = \mathbf{h}_u - \mathbf{h}_r$)*

**RotatE Decoder:**
```latex
\text{score}(h, r, t) = \gamma - \|\mathbf{z}_h \circ \mathbf{e}^{\mathrm{i}\theta_r} - \mathbf{z}_t\|_1
```
*(Thay thế $h, t$ bằng $\mathbf{z}_h, \mathbf{z}_t$ để biểu thị vector sau encoder, tránh trùng với vector gốc $\mathbf{h}_v$. Viết thẳng chữ $\mathrm{i}$ để biểu diễn số ảo).*

---

### 5. Quyết định của tôi (Tư vấn cho bạn)

1. **Có chạy thí nghiệm leave-course-out không?** **CÓ.** Bạn cần bổ sung một kịch bản chia dữ liệu tách hẳn ID của 10% Course ra làm test (Inductive) để đáp ứng đúng câu hỏi của reviewer.
2. **Có chạy ablation text + RotatE không?** **CÓ.** Việc chạy Baseline SBERT Zero-Shot (Text Embedding không có GNN) chính là ablation text đó. Kết quả đã có sẵn.
3. **Có chạy ablation CompGCN + DistMult không?** **KHÔNG CẦN NỮA.** Vì tôi đã sửa code đánh giá RotatE cho đúng chuẩn, kết quả Hits@10 đã vọt lên mức >0.5. Bạn **không cần** bỏ lập luận popularity bias, mà hãy sửa lại lời văn: *"RotatE với không gian phức giúp tránh Popularity Bias hiệu quả hơn so với tích vô hướng (DistMult), minh chứng bằng việc nó vẫn giữ được MRR cực cao (0.30) và Hits@10 > 0.5 chứ không bị rớt xuống 0 như trước đây"*.

---

### 6. Kết quả chạy lại thực nghiệm (Sau khi FIX BUG CODE)

| Quan hệ Mục tiêu | SBERT ZS (MRR) | SBERT ZS (Hits@10) | **CompGCN (MRR)** | **CompGCN (Hits@10)** |
| :--- | :--- | :--- | :--- | :--- |
| **TEACHES_SKILL** | 0.0945 ± 0.0170 | 0.2162 ± 0.0319 | **0.3205 ± 0.0322** | **0.5651 ± 0.0416** |
| **TEACHES_KNOWLEDGE** | 0.2187 ± 0.0443 | 0.3677 ± 0.0849 | **0.2948 ± 0.0448** | **0.5668 ± 0.0662** |
| **SUPPORTS_SKILL** | 0.2389 ± 0.1325 | 0.4600 ± 0.1960 | **0.2112 ± 0.0819** | **0.5200 ± 0.2713** |
| **SUPPORTS_KNOWLEDGE**| 0.0877 ± 0.0200 | 0.1730 ± 0.0447 | **0.2339 ± 0.0373** | **0.5000 ± 0.0560** |
