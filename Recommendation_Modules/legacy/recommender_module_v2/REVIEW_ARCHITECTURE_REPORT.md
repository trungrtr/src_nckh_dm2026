# Review: Các Điểm Cần Sửa — ARCHITECTURE_REPORT.md
> Recommender Module V2 | NCKH 2026
> Reviewed: 2026-09-27

---

## 🔴 Bắt Buộc (Phải sửa trước khi nộp)

### 1. IWSPS Score Matrix thiếu nguồn gốc

**Vấn đề:** Report mô tả IWSPS là *"bảng ma trận điểm độc lập được truyền vào"* mà không giải thích nó đến từ đâu. Reviewer sẽ hỏi ngay.

**Cần sửa:** Bổ sung đoạn giải thích rõ flow tạo ra IWSPS:

```
KG (Neo4j)
  → GNN offline training (R-GCN / HGT)
  → HocPhan embeddings + NgheNghiep embeddings
  → cosine similarity(HocPhan, NgheNghiep)
  → normalize → IWSPS Score Matrix
  → truyền vào Recommender Module làm Input
```

Nếu ma trận được sinh từ GNN embedding (như kiến trúc NCKH đã định), **bắt buộc phải kết nối hai tầng này** trong report, dù chỉ bằng 1 đoạn ngắn ở Section 2.2 (Input Sources).

---

### 2. CAS Score chưa có định nghĩa

**Vấn đề:** Section 4 (Post-processing) nhắc đến CAS (Curriculum Alignment Score) để rank 3 lộ trình nhưng không có công thức — metric này vô nghĩa nếu không định nghĩa.

**Cần sửa:** Bổ sung công thức (dùng công thức thực tế đang implement), ví dụ:

```
CAS = w1 * Σ(IWSPS của các môn trong lộ trình)
    + w2 * (số môn đúng học kỳ gợi ý / tổng số môn)
    + w3 * (tỷ lệ môn ANCHOR + PILLAR xuất hiện ở kỳ sớm)
```

Thêm vào cuối Section 4 (Giai đoạn 4), hoặc tạo một subsection riêng **4.1 Công thức CAS**.

---

## 🟡 Quan Trọng (Nên sửa để tránh bị hỏi)

### 3. Priority ANCHOR thấp nhất — thiếu giải thích

**Vấn đề:** Thứ tự ưu tiên `PILLAR > SUPPORTER > MANDATORY > ANCHOR` counterintuitive với tên gọi. Đọc lần đầu ai cũng sẽ thắc mắc tại sao môn "cốt lõi" lại bị xếp sau cùng.

**Cần sửa:** Thêm 1-2 câu giải thích ngay sau đoạn mô tả Sort ở Giai đoạn 3:

> *"ANCHOR có priority score thấp trong sắp xếp vì đây thường là các môn chuyên ngành cuối khoá — tự bản thân chúng có in_degree cao (nhiều prereq). Việc schedule greedy sẽ tự nhiên đẩy chúng về các kỳ sau khi toàn bộ PILLAR/SUPPORTER đã được giải phóng. Ép ANCHOR lên sớm sẽ vi phạm prereq chain."*

---

### 4. Greedy vs. Knapsack — cần clarify

**Vấn đề:** Có xung đột tiềm ẩn: NCKH notes ghi *"Knapsack (not greedy) for credit-constrained course selection"*, trong khi report gọi Stage 3 là **"Greedy Topological Sequencer"** với hàm `_greedy_schedule`.

**Cần sửa:**
- Nếu Knapsack chỉ dùng ở Stage 1 (chọn môn tự chọn) và Stage 3 thật sự là greedy bin-packing → **viết rõ điều này** và acknowledge limitation:
  > *"Greedy bin-packing đảm bảo tính hợp lệ trong O(n log n) nhưng không đảm bảo tối ưu toàn cục. Known limitation: một lựa chọn tham lam ở kỳ k có thể gây kẹt tín chỉ ở kỳ k+1. Cải thiện trong tương lai: thay bằng Genetic Algorithm."*
- Nếu Stage 3 thật ra cũng dùng Knapsack → sửa lại tên hàm/section cho đúng.

---

## 🟢 Nên Có (Tăng chất lượng report)

### 5. Objective function của 2 chiến lược còn lại chưa được mô tả

**Vấn đề:** Report liệt kê 3 chiến lược (Chuyên sâu nghề nghiệp / Đúng tiến độ CTĐT / Cân bằng tải) nhưng chỉ describe hàm Sort của chiến lược đầu tiên.

**Cần thêm** vào Giai đoạn 3, ngay sau đoạn mô tả chiến lược 1:

| Chiến lược | Objective function |
|---|---|
| Chuyên sâu nghề nghiệp | `PILLAR > SUPPORTER > MANDATORY > ANCHOR` + `overdue_bonus` + `future_penalty` |
| Đúng tiến độ CTĐT | *(điền công thức thực tế)* |
| Cân bằng tải | *(điền công thức thực tế — ví dụ: minimize variance tín chỉ giữa các kỳ)* |

---

### 6. Integration point với GraphRAG chưa được đề cập

**Vấn đề:** Evidence Generation ở Stage 4 sinh ra chuỗi truy ngược (vd: *Toán → Machine Learning*) — nhưng report không đề cập đây là input cho GraphRAG module để sinh giải thích ngôn ngữ tự nhiên cho user.

**Cần thêm** 1 câu ở cuối Giai đoạn 4:

> *"Chuỗi evidence này được truyền sang GraphRAG module (xem báo cáo riêng) để sinh giải thích ngôn ngữ tự nhiên, kết hợp với ranked pathway, KG traversal path và hồ sơ sinh viên làm context."*

---

## Tóm Tắt Checklist

| # | Mục | Mức độ | Trạng thái |
|---|---|---|---|
| 1 | Giải thích nguồn gốc IWSPS từ GNN output | 🔴 Bắt buộc | ☐ |
| 2 | Định nghĩa công thức CAS | 🔴 Bắt buộc | ☐ |
| 3 | Giải thích ANCHOR có priority thấp nhất | 🟡 Quan trọng | ☐ |
| 4 | Clarify Greedy vs. Knapsack + acknowledge limitation | 🟡 Quan trọng | ☐ |
| 5 | Mô tả objective function của 2 chiến lược còn lại | 🟢 Nên có | ☐ |
| 6 | Thêm integration point với GraphRAG module | 🟢 Nên có | ☐ |

---

> **Phần không cần sửa:** Section 2.1 (cấu trúc module), Section 4 (Hard Constraints — đặc biệt logic gom cụm Quốc phòng và rải đều Thể chất/Ngoại ngữ), Section 5 (Data-driven scalability). Giữ nguyên.
