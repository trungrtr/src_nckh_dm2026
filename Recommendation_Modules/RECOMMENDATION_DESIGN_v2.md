# Thiết kế chi tiết Recommendation Module (v2): gợi ý học phần theo kỳ

> **Phạm vi:** thiết kế chi tiết cho phần gợi ý học phần theo từng kỳ, theo nghề mục tiêu, có ràng buộc số tín theo nhóm học phần. Module 1 (CompGCN link prediction) chỉ xuất hiện như nguồn cạnh.
>
> **Quan hệ với tài liệu cũ:** thay thế `RECOMMENDATION_MODULE.md` (v1). v2 bổ sung: (1) đánh giá tính phù hợp của skill gap, (2) khai thác quan hệ học phần thành *giá trị* chứ không chỉ *ràng buộc*, (3) tích hợp có kiểm chứng ý tưởng từ bài MDPI, (4) mô hình tiên quyết dạng biểu thức logic, (5) đặc tả thuật toán và công thức đầy đủ.
>
> **Quy ước trạng thái:** mục **[CHỐT]** là giả định cần xác nhận với dữ liệu hoặc quy chế thật. Mục 11 nêu rõ phần nào của bài tham khảo đã đọc và phần nào chưa.

---

## 1. Tóm tắt

Hệ thống chọn tập học phần `S_τ` cho kỳ `τ` của sinh viên `u`, nghề mục tiêu `t`, sao cho thỏa ràng buộc cứng (tiên quyết, song hành, kỳ mở môn, tổng tín kỳ, số tín từng nhóm) và tối đa hóa **giá trị nghề nghiệp** gồm hai phần:

1. **Gain tức thời:** mức thu hẹp khoảng thiếu kỹ năng của nghề `t` nhờ các môn chọn ở kỳ này.
2. **Giá trị mở khóa:** các môn chọn kỳ này mở đường cho môn có gain cao ở kỳ sau (khai thác quan hệ học phần).

### Thay đổi so với v1

| # | v1 | v2 | Lý do |
|---|---|---|---|
| 1 | Quan hệ học phần chỉ là ràng buộc (H2, H3, S3) | Thêm **giá trị mở khóa** `U_t(c)` vào mục tiêu | Chọn môn theo kỳ mà chỉ nhìn gain tức thời sẽ bỏ qua môn nền dẫn tới môn nghề nghiệp ở kỳ sau |
| 2 | Tiên quyết là tập AND phẳng | Tiên quyết là **biểu thức logic** (AND của các nhóm OR, kèm điều kiện tín chỉ/GPA) | Thực tế có "học A hoặc B", "tối thiểu N tín"; mô hình AND phẳng chặn nhầm môn |
| 3 | H8 chỉ dựa vào `suggested_semester` | Thêm **luật độ trễ (slack) theo chuỗi tiên quyết** | Môn trên đường dài nhất phải học sớm để tốt nghiệp đúng hạn |
| 4 | Không có tầng phân tích đồ thị chương trình | Thêm **A5: Curriculum analytics** (level, out-degree, betweenness, thành phần liên thông) | Cung cấp đặc trưng cho unlock, slack và báo cáo chương trình |
| 5 | Không có can thiệp của cố vấn | Thêm ràng buộc `pinned` / `banned` (H12) | Human-in-the-loop, kiểm chứng được |
| 6 | Giả định skill gap chưa liệt kê | Có **sổ giả định** (mục 3.4) | Phép đo skill gap chỉ có giá trị khi các giả định được nêu và kiểm tra |

---

## 2. Đánh giá tính phù hợp của các thành phần

### 2.1. Khoảng trống kỹ năng (skill gap) có phù hợp không

**Kết luận: phù hợp làm tín hiệu giá trị chính, với điều kiện.**

Lý do phù hợp:
- Đóng góp của bài là dự đoán liên kết học phần–kỹ năng để gợi ý theo nghề. Skill gap là cách dùng trực tiếp các cạnh đó. Baseline cosine không dùng cạnh KG nên không cô lập được đóng góp của link prediction.
- Noisy-OR cho giảm trùng lặp tự nhiên và là hàm đơn điệu submodular, nên xấp xỉ greedy có cơ sở và MILP tuyến tính hóa được (mục 7.4).
- Giải thích được: mỗi điểm số phân rã chính xác theo kỹ năng.

Điều kiện để phép đo có giá trị:

| Điều kiện | Rủi ro nếu không đáp ứng | Cách xử lý |
|---|---|---|
| Cạnh môn–kỹ năng đủ chính xác | Skill gap tính trên cạnh sai là chính xác một cách vô nghĩa | Gán nhãn mẫu cạnh (mục 10.2), calibration, chỉ dùng cạnh `p ≥ τ` |
| Kỹ năng chung chung (ví dụ "giao tiếp", "dùng CNTT") không chi phối | Môn có nhiều cạnh tới kỹ năng chung lên top (hub bias) | **Chẩn đoán trước** (mục 10.1); nếu có thì thêm trọng số `idf` |
| Đã học nghĩa là đã có kỹ năng (`ρ = 1`) | Sai lệch ước lượng vốn kỹ năng | Nêu trong sổ giả định; chạy độ nhạy theo `ρ` |
| Khớp theo ID kỹ năng đúng nghĩa | Bỏ sót quan hệ gần nghĩa (Python và lập trình script) | Ghi là hạn chế; khớp phân cấp ESCO chỉ là tùy chọn có ablation |
| Gain khác nhau giữa các phương pháp đủ lớn để đo | Mọi tinh chỉnh không đo được | Đo độ trùng top-K trước khi tinh chỉnh |

Giới hạn bản chất: skill gap đo **độ phủ**, không đo **độ khó, độ sâu hay thứ tự học**. Vì vậy cần bổ sung bằng quan hệ học phần (mục 2.2) và không nên trình bày như "lựa chọn tối ưu cho sinh viên".

### 2.2. Quan hệ giữa các học phần đã được khai thác đầy đủ chưa

**Kết luận: v1 mới dùng như ràng buộc, chưa dùng như giá trị. v2 bổ sung.**

| Quan hệ | v1 | v2 |
|---|---|---|
| `PREREQUISITE` | Ràng buộc cứng H2 (AND phẳng) | H2 theo biểu thức logic + giá trị mở khóa + chỉ báo cấu trúc (A5) |
| `COREQUISITE` | Ràng buộc cứng H3 | Phân biệt **cứng** (phải học cùng kỳ, ví dụ lý thuyết và thực hành) và **mềm** (nên học cùng) |
| `EQUIVALENT` | Lọc ở H1 | Giữ nguyên; thêm kiểm tra không gợi ý hai môn tương đương trong cùng kỳ |
| `LEARN_BEFORE` | Phạt mềm S3 | Giữ nguyên |
| Cấu trúc chuỗi tiên quyết | Không dùng | Level, height, độ trễ cho luật H8, và `U_t(c)` |
| Điều kiện tín chỉ/GPA | Không có | Nút điều kiện trong biểu thức tiên quyết |

Khoảng trống cụ thể của v1:
1. **Môn bị chặn có gain cao** chỉ được liệt kê ở danh sách `blocked`, trong khi môn tiên quyết của nó không được hưởng giá trị gì.
2. **Môn trên đường dài nhất** của chương trình không có cơ chế ưu tiên, nên có thể làm tốt nghiệp trễ.
3. **Tiên quyết OR** (học A hoặc B) bị xử lý như AND.

### 2.3. Tham khảo từ hai bài báo

| Nguồn | Trạng thái | Chi tiết ở |
|---|---|---|
| Atalla et al., *Mathematics* 11(5):1098 (2023) | Đã đọc toàn văn | Mục 11.1 |
| Bài Scientific Reports `s41598-026-51429-7` | **Chưa truy cập được** (trang chuyển hướng đăng nhập; tìm kiếm không trả về đúng bài) | Mục 11.2 |

v1 chưa trích dẫn ý tưởng nào từ hai bài. v2 tích hợp các ý tưởng đã kiểm chứng từ bài MDPI ở mục 6 và ghi nguồn. Bài Nature chưa được tích hợp, không có nội dung nào được suy đoán.

---

## 3. Phát biểu bài toán

### 3.1. Đầu vào và đầu ra

- **Đầu vào:** sinh viên `u`, chương trình `p`, nghề mục tiêu `t`, kỳ cần gợi ý `τ`, kỳ cuối `T_end`, cấu hình `θ`.
- **Đầu ra:** `S_τ` (tập môn), `status`, evidence, trạng thái nhóm, danh sách thay thế, danh sách bị chặn.

### 3.2. Ký hiệu

| Ký hiệu | Ý nghĩa |
|---|---|
| `C` | tập học phần của chương trình; `cr(c)` số tín |
| `D_u`, `I_u`, `F_u` | môn đã đạt, đang học, đã rớt của `u` |
| `M_u` | môn bắt buộc còn lại (chưa đạt, chưa đang học) |
| `G` | tập nhóm học phần; `R_g` số tín yêu cầu; `E_g`, `E_g^ip` số tín đã đạt, đang học trong nhóm |
| `rem_g = max(0, R_g − E_g − E_g^ip)` | số tín còn phải tích lũy của nhóm |
| `Φ_c` | biểu thức tiên quyết của môn `c` (mục 4.3) |
| `S` | tập kỹ năng ESCO; `w_t(s)` trọng số kỹ năng `s` với nghề `t` |
| `a(c,s)` | mức cung kỹ năng `s` từ môn `c` (mục 7.1) |
| `K_u^+(s)` | vốn kỹ năng dự phóng (mục 7.2) |
| `U_t(c)` | giá trị mở khóa của môn `c` (mục 7.3) |

### 3.3. Hàm mục tiêu (tóm tắt)

$$\max_{x}\ \underbrace{\text{Gain}(x)}_{\text{mức thu hẹp gap}}+\beta\sum_c U_t(c)\,x_c-\lambda_1\text{Pace}(x)-\lambda_2\text{SoftOrder}(x)-\lambda_3\text{Load}(x)$$

với ràng buộc cứng H1–H12 (mục 5).

### 3.4. Sổ giả định (phải nêu trong bài)

| ID | Giả định | Kiểm tra |
|---|---|---|
| A1 | Môn đã đạt cung cấp kỹ năng ở mức `ρ = 1`, bất kể điểm | Độ nhạy theo `ρ`; không diễn giải điểm thành mức thành thạo |
| A2 | Xác suất cạnh đã hiệu chỉnh trên dev | Biểu đồ reliability trên mẫu nhãn |
| A3 | Trọng số essential/optional của ESCO phản ánh tầm quan trọng của kỹ năng | Độ nhạy; ESCO là tham chiếu chuẩn tắc, không phải thị trường địa phương |
| A4 | Các cạnh cung kỹ năng độc lập (noisy-OR) | Ghi là xấp xỉ; so với max trong ablation |
| A5 | Roll-forward giả định đạt hết và kỳ mở môn tương lai theo quy tắc | Gắn nhãn `projected` |
| A6 | Bảng mở môn chính xác | **[CHỐT]** |

---

## 4. Mô hình dữ liệu

### 4.1. Bảng chính

| Bảng | Trường |
|---|---|
| `course` | `course_id`, `name`, `credits`, `suggested_semester`, `offering_rule` |
| `program` | `program_id`, `total_credits`, `T_end` |
| `group` | `group_id`, `program_id`, `group_type` ∈ {mandatory, elective, free}, `required_credits`, `parent_group_id?`, `track_id?` |
| `course_group` | `course_id`, `group_id` (từ `BELONGS_TO`) |
| `occupation_skill` | `occupation_id`, `skill_id`, `level` ∈ {essential, optional} |
| `course_skill` | `course_id`, `skill_id`, `relation`, `p` (xác suất hiệu chỉnh), `provenance`, `predicted`, `model_version`, `split` |
| `prereq_clause` | xem 4.3 |
| `course_rel` | `src`, `dst`, `rel` ∈ {COREQ_HARD, COREQ_SOFT, EQUIVALENT, LEARN_BEFORE}, `source` |

### 4.2. Quy ước chiều quan hệ

- Trong **hợp đồng dữ liệu**: `h → k` ở `PREREQUISITE` nghĩa là "h cần k".
- Trong **đồ thị phân tích** (A5): cạnh `k → h` nghĩa là "k phải hoàn thành trước h". Đây là chiều của CPN trong bài MDPI, nên các chỉ số (out-degree, betweenness, level) có cùng ý nghĩa với tài liệu gốc.
- Adapter đảo chiều **một lần duy nhất**, có test.

### 4.3. Biểu thức tiên quyết

Mỗi môn `c` có `Φ_c` là **AND của các nhóm OR** (dạng chuẩn hội):

```text
Φ_c = ⋀_{j} ( ⋁_{l ∈ clause_j} leaf_l )
leaf ∈ { COURSE(k),  CREDITS(n),  GPA(x) }
```

Bảng `prereq_clause(course_id, clause_id, leaf_kind, ref, value)`:

| `course_id` | `clause_id` | `leaf_kind` | `ref` | `value` |
|---|---|---|---|---|
| IT300 | 1 | COURSE | IT101 | |
| IT300 | 1 | COURSE | IT102 | |
| IT300 | 2 | COURSE | IT201 | |
| IT499 | 1 | CREDITS | | 100 |
| IT499 | 2 | GPA | | 2.0 |

Nghĩa: IT300 cần (IT101 **hoặc** IT102) **và** IT201. IT499 cần ≥ 100 tín **và** GPA ≥ 2.0.

Đánh giá:

```python
def satisfied(phi, done, in_progress, earned_credits, gpa, count_ip=True):
    have = done | (in_progress if count_ip else set())
    def leaf_ok(l):
        if l.kind == "COURSE":  return l.ref in have
        if l.kind == "CREDITS": return earned_credits >= l.value
        if l.kind == "GPA":     return gpa >= l.value
    return all(any(leaf_ok(l) for l in clause) for clause in phi)
```

Trọng số cạnh cho đồ thị phân tích (A5): mỗi cạnh trong nhóm OR gồm `m` lá chia đều `1/m`; mỗi nhóm là một ràng buộc độc lập. Trọng số **không** thay thế biểu thức logic khi kiểm tra điều kiện học.

---

## 5. Danh mục ràng buộc

### 5.1. Ràng buộc cứng

| ID | Ràng buộc | Quy tắc |
|---|---|---|
| H1 | Pool | Môn thuộc CTĐT, chưa đạt, chưa đang học, không tương đương môn đã học/đang học; hai môn tương đương không cùng được chọn |
| H2 | Tiên quyết | `satisfied(Φ_c, …)` đúng. Môn rớt không tính. Môn đang học tính nhưng gắn cờ `depends_on_in_progress` |
| H3 | Song hành cứng | `x_c ≤ x_k + 1[k đã đạt]`. Song hành mềm chỉ phạt (S3) |
| H4 | Mở môn | `offered(c, τ)`. Thiếu dữ liệu: cờ `unknown_offering` |
| H5 | Tổng tín kỳ | `C_min ≤ Σ cr(c)·x_c ≤ C_max` |
| H6 | Trần tín nhóm | `Σ_{c∈g} cr(c)·x_c ≤ rem_g` (nhóm tự chọn, `allow_surplus = false`) |
| H7 | Sàn tín nhóm | `Σ_{c∈g} cr(c)·x_c ≥ lb_g(τ)` |
| H8 | Môn bắt buộc phải học | `c ∈ MUST_τ` (luật độ trễ, mục 6.3) |
| H9 | Track loại trừ | Tối đa một track; đã có tín ở track nào thì giữ track đó |
| H10 | Môn nhiều nhóm | Biến gán `y_{c,g}`, `Σ_g y_{c,g} = x_c` |
| H11 | Lỗi dữ liệu | Chu trình tiên quyết, `R_g` > tín khả dụng, môn không thuộc nhóm nào: dừng |
| **H12** | Can thiệp cố vấn | `pinned`: `x_c = 1`; `banned`: `x_c = 0`. Mâu thuẫn với H1–H10 thì báo `advisor_conflict`, không âm thầm bỏ |

### 5.2. Thành phần mềm

| ID | Thành phần | Dạng |
|---|---|---|
| S1 | Gain | mục 7.3 |
| S2 | Giá trị mở khóa | `β · Σ U_t(c)·x_c` |
| S3 | Thứ tự mềm | phạt khi `LEARN_BEFORE` hoặc song hành mềm chưa thỏa |
| S4 | Pace | `Σ_g (d_g⁺ + d_g⁻)` với `q_g = rem_g / (T_end − τ + 1)` |
| S5 | Tải kỳ | phạt khi sát `C_max` |

---

## 6. Pipeline

### 6.1. Sơ đồ

```mermaid
flowchart TD
    subgraph A["Tầng A: OFFLINE"]
        A1["A1 Chuẩn hóa dữ liệu"] --> A2["A2 CompGCN: cạnh môn-kỹ năng dự đoán"]
        A2 --> A3["A3 Hiệu chỉnh xác suất"]
        A1 --> A5["A5 Curriculum analytics: level, degree, betweenness"]
        A3 --> A4["A4 Snapshot + kg_version + integrity"]
        A5 --> A4
    end
    subgraph B["Tầng B: ONLINE theo (u, t, τ)"]
        B0["B0 Kiểm tra snapshot và cấu hình"] --> B1["B1 Student State"]
        B1 --> B2["B2 Requirement Resolver: rem_g, lb_g, MUST_τ"]
        B2 --> B3["B3 Eligibility: H1-H4, H12"]
        B3 --> B4["B4 Nhu cầu nghề, nền dự phóng K+"]
        B4 --> B4b["B4b Giá trị mở khóa U_t"]
        B4b --> B5["B5 Term Optimizer: MILP / greedy"]
        B5 --> B6["B6 Post-check bất biến, Explainer"]
        B6 --> B7["B7 Output + manifest"]
        B7 -.-> B8["B8 Roll-forward tùy chọn"]
    end
    A4 --> B0
```

### 6.2. Tầng A

| Stage | Việc làm | Đầu ra |
|---|---|---|
| A1 | Chuẩn hóa ID, chiều cạnh, bảng nhóm, bảng mở môn; chuyển tiên quyết thành `prereq_clause` | Bảng chuẩn |
| A2 | Huấn luyện CompGCN, dự đoán cạnh học phần–kỹ năng | Score thô |
| A3 | Hiệu chỉnh trên dev, có sửa lệch prior; chọn `τ_edge` trên dev | Cạnh có `p` |
| A5 | Phân tích đồ thị tiên quyết (mục 6.2.1) | Bảng chỉ số theo môn |
| A4 | Hợp nhất, kiểm integrity, tính `kg_version` | Snapshot bất biến |

#### 6.2.1. A5: Curriculum analytics (từ bài MDPI)

Dựng DAG tiên quyết `G` (cạnh `k → h` nghĩa là k trước h, trọng số theo 4.3) rồi tính:

```python
assert nx.is_directed_acyclic_graph(G)           # H11
order = list(nx.topological_sort(G))

height = {}                                      # chuỗi dài nhất từ c về môn lá
for c in reversed(order):
    succ = list(G.successors(c))
    height[c] = 0 if not succ else 1 + max(height[s] for s in succ)

depth = {}                                       # chuỗi dài nhất từ môn gốc đến c
for c in order:
    pred = list(G.predecessors(c))
    depth[c] = 0 if not pred else 1 + max(depth[p] for p in pred)

out_w   = {c: sum(G[c][s]["w"] for s in G.successors(c)) for c in G}   # out-degree có trọng số
btw     = nx.betweenness_centrality(G, normalized=True)                # cầu nối giữa các mảng
n_desc  = {c: len(nx.descendants(G, c)) for c in G}
comps   = list(nx.weakly_connected_components(G))                      # các khối kiến thức độc lập
```

Độ phức tạp `height`, `depth`: Θ(V+E), khớp với thuật toán sinh level trong bài gốc. Các chỉ số này không dùng trực tiếp làm điểm; chúng cấp đặc trưng cho luật độ trễ H8, giá trị mở khóa `U_t`, và báo cáo cấu trúc chương trình.

### 6.3. Tầng B

| Stage | Đầu vào | Việc làm | Đầu ra |
|---|---|---|---|
| **B0** | Snapshot, cấu hình | Mỗi môn thuộc ≥ 1 nhóm; `R_g` ≤ tín khả dụng; không chu trình; `C_min ≤ C_max`; `p ∈ [0,1]` | Dừng nếu lỗi |
| **B1** | Hồ sơ | Parse, kiểm checksum, nối mã môn; tính `E_g`, `E_g^ip`, tổng tín, GPA | `StudentState` |
| **B2** | State, KG | `rem_g`, `ub_g`, `lb_g`; `MUST_τ` theo luật độ trễ; trạng thái track | `RequirementState` |
| **B3** | State, KG | H1–H4, H12; môn bị chặn giữ lại kèm mã lý do và lá tiên quyết còn thiếu | `eligible`, `blocked` |
| **B4** | Nghề, KG | `w_t(s)`, `a(c,s)`, `K_u^+` | Ma trận môn × kỹ năng |
| **B4b** | `blocked`, `eligible`, đồ thị | Tính `U_t(c)` (mục 7.3) | Vector `U` |
| **B5** | Tất cả trên | Giải bài toán (mục 7.4) | `S_τ` |
| **B6** | `S_τ` | Kiểm bất biến; gain chính xác; evidence; thay thế | Kết quả đã kiểm |
| **B7** | Kết quả | JSON + manifest | File |
| **B8** (tùy chọn) | `S_τ` | Cập nhật state, lặp `τ+1…T_end` | Lộ trình `projected` |

#### 6.3.1. B2: sàn/trần tín nhóm

```python
for g in groups(p):
    rem[g] = max(0, R[g] - E[g] - E_ip[g])
    avail_future[g] = sum(cr[c] for c in members(g)
                          if c not in done|ip and still_takeable_after(c, tau))
    future_cap[g]   = min(avail_future[g], (T_end - tau) * C_max)
    ub[g] = rem[g] if g.type != "mandatory" and not allow_surplus else INF
    lb[g] = max(0, rem[g] - future_cap[g])
    if lb[g] > min(ub[g], C_max):            # không thể thỏa ngay từ kỳ này
        warn("group_lb_unreachable", g)
```

`future_cap` là điều kiện cần (loại ca chắc chắn bế tắc), chưa bảo đảm khả thi toàn cục.

#### 6.3.2. B2: luật độ trễ cho môn bắt buộc (H8)

Dựa trên chỉ số `height` của A5 nhưng tính **trong tập môn bắt buộc còn lại**:

```python
terms_left = T_end - tau + 1
MUST = set()
for c in mandatory_remaining:
    chain_after = height_remaining(c)          # số môn bắt buộc còn lại nối tiếp sau c
    slack = terms_left - (1 + chain_after)     # số kỳ dư nếu bắt đầu c từ kỳ τ
    if c in eligible_now and (slack <= 0 or suggested_semester[c] <= tau):
        MUST.add(c)
    if slack < 0:
        warn("graduation_delay_unavoidable", c)
```

Khi `Σ cr(MUST) > C_max`: ưu tiên theo `slack` tăng dần, rồi theo mức trễ so với `suggested_semester`; môn bị hoãn gắn `overdue_deferred`.

Hạn chế: luật slack bỏ qua ràng buộc mở môn theo kỳ chẵn/lẻ ở các kỳ sau, nên là điều kiện cần.

---

## 7. Mô hình chấm điểm và tối ưu

### 7.1. Cung kỹ năng

$$a(c,s)=\max_{r}\ d_r\cdot p_r(c,s)$$

`p_r` là xác suất đã hiệu chỉnh theo nguồn: verified = 1, extracted = độ chính xác ước lượng từ mẫu nhãn, predicted = xác suất sau hiệu chỉnh. `d_r` là độ sâu theo quan hệ (`TEACHES_SKILL` 1.0, `TEACHES_KNOWLEDGE` 0.8, `SUPPORTS_SKILL` 0.6, `SUPPORTS_KNOWLEDGE` 0.4), là prior cần độ nhạy.

Hiệu chỉnh xác suất cạnh dự đoán (sửa lệch prior do negative sampling):

$$\operatorname{logit} p_{\text{true}}=\operatorname{logit} p_{\text{model}}+\log\frac{\pi_{\text{true}}}{1-\pi_{\text{true}}}-\log\frac{\pi_{\text{train}}}{1-\pi_{\text{train}}}$$

### 7.2. Nền dự phóng

$$K_u^{+}(s)=1-\prod_{c\in C_u^{+}}\bigl(1-\rho_c\,a(c,s)\bigr),\qquad C_u^{+}=D_u\cup I_u\cup M_u$$

`ρ = 1` (đã đạt), `ρ_ip` (đang học), `ρ_plan` (bắt buộc còn lại). Môn rớt không đóng góp.

### 7.3. Gain và giá trị mở khóa

**Gain** của tập chọn `S`:

$$\text{Gain}(S)=\sum_s w_t(s)\bigl(K_u^{S}(s)-K_u^{+}(s)\bigr),\qquad 1-K_u^{S}(s)=\bigl(1-K_u^{+}(s)\bigr)\prod_{c\in S}\bigl(1-a(c,s)\bigr)$$

Với môn đơn lẻ: `gain(c) = Σ_s w_t(s)·(1 − K⁺(s))·a(c,s)`.

**Giá trị mở khóa** của môn `c` (khai thác quan hệ học phần):

$$U_t(c)=\gamma\cdot\sum_{y\in \text{Top}_m\ \mathcal{Y}(c)}\text{gain}\bigl(y\mid K_u^{+}\cup\{c\}\bigr)$$

với `𝒴(c)` là các môn `y` thỏa đồng thời:
1. `y` là hậu duệ trực tiếp của `c` trong đồ thị tiên quyết;
2. `y` chưa học, thuộc CTĐT, mở ở kỳ `τ+1`;
3. sau khi thêm `c` thì `Φ_y` được thỏa (các lá khác đã thỏa).

`Top_m` giữ `m` môn có gain lớn nhất (mặc định `m = 3`) để tránh hub tạo giá trị lớn nhân tạo. `γ ∈ (0,1)` là hệ số chiết khấu một kỳ.

```python
def unlock_value(c, state, K_plus):
    K_c = update_K(K_plus, c)                       # như thể đã học c
    cands = []
    for y in G.successors(c):                       # hậu duệ trực tiếp
        if y in pool and offered(y, tau + 1) \
           and satisfied(Phi[y], done | ip | {c}, ...):
            cands.append(gain(y, K_c))
    return gamma * sum(sorted(cands, reverse=True)[:m])
```

Xấp xỉ có chủ đích: `U_t(c)` tính độc lập từng môn, không xét việc chọn cùng lúc nhiều môn mở khóa cho nhau. Ghi là xấp xỉ khi viết bài. Ablation `β = 0` cô lập đóng góp của thành phần này.

### 7.4. Công thức hóa MILP

**Biến:** `x_c ∈ {0,1}` (môn eligible); `y_{c,g} ∈ {0,1}` (khi cần H10); `r_s ≥ 0`; `d_g⁺, d_g⁻ ≥ 0`; `o ≥ 0` (quá tải).

**Tuyến tính hóa gain.** Đặt `ℓ_s = ln(1 − K⁺_s) + Σ_c x_c·ln(1 − a(c,s))` (kẹp `a ≤ 1 − ε`). `ℓ_s` tuyến tính theo `x`. Khi đó

$$\text{Gain}=\sum_s w_s(1-K^+_s)-\sum_s w_s\,e^{\ell_s}$$

Hạng tử `w_s·e^{ℓ_s}` lồi theo `ℓ_s`; thay bằng `r_s` với các tiếp tuyến tại điểm gãy `ℓ⁰`:

```text
r_s ≥ w_s · exp(ℓ⁰) · (1 + ℓ_s − ℓ⁰)     với mọi điểm gãy ℓ⁰ ∈ Λ
```

**Mục tiêu:**

```text
max  Σ_s w_s(1−K⁺_s) − Σ_s r_s + β Σ_c U_c x_c
     − λ1 Σ_g (d_g⁺ + d_g⁻) − λ2 · SoftOrder(x) − λ3 · o
```

**Ràng buộc:**

```text
H5   C_min ≤ Σ_c cr(c) x_c ≤ C_max + o        (o phạt, hoặc cứng nếu strict)
H6   Σ_{c∈g} cr(c) y_{c,g} ≤ ub_g
H7   Σ_{c∈g} cr(c) y_{c,g} ≥ lb_g
H3   x_c ≤ x_k              với mọi cặp song hành cứng (c,k) chưa thỏa
H1   x_c + x_c' ≤ 1         với mọi cặp tương đương (c,c')
H8   x_c = 1                với c ∈ MUST
H12  x_c = 1 (pinned), x_c = 0 (banned)
H9   Σ_{c∈track j} x_c ≤ M · z_j,  Σ_j z_j ≤ 1       (nếu có track)
Pace Σ_{c∈g} cr(c) y_{c,g} − q_g = d_g⁺ − d_g⁻
```

H2 và H4 đã được áp dụng ở B3 (loại môn khỏi tập biến). Sau khi giải, gain được **tính lại chính xác** bằng công thức noisy-OR để báo cáo; sai số của tuyến tính hóa được kiểm soát bằng số điểm gãy `|Λ|` (mặc định 8 điểm).

**Tham số bộ giải:** giới hạn thời gian 10 giây, MIP gap 1e-4, `seed` cố định. Quá thời gian thì trả nghiệm tốt nhất kèm cờ `solver_timeout`.

### 7.5. Greedy ràng buộc (fallback và baseline)

```python
def greedy(eligible, must, K, cfg):
    S = set(must); K = update_K_all(K, S)
    while True:
        best, best_v = None, 0.0
        for c in eligible - S:
            if not feasible_add(S, c):           # H1,H3,H5,H6,H9,H12
                continue
            v = gain(c, K) + cfg.beta * U[c] - soft_penalty(S, c)
            if v > best_v:
                best, best_v = c, v
        if best is None: break
        S.add(best); K = update_K(K, best)
    S = repair_lower_bounds(S)                   # H7: thêm môn để đủ lb_g nếu còn khả thi
    return S
```

Báo cáo khoảng cách giá trị mục tiêu giữa greedy và MILP trong thực nghiệm.

### 7.6. Ví dụ minh họa (số liệu giả định)

Nghề `t` cần `s1` (w = 1.0) và `s2` (w = 0.5). Nền `K⁺(s1) = 0.2`, `K⁺(s2) = 0`. Môn `A` có `a(A,s1) = 0.6`, `a(A,s2) = 0.3`; môn `B` có `a(B,s1) = 0.6`; môn `Y` là hậu duệ của `A` với `a(Y,s2) = 0.8`.

| Đại lượng | Tính | Kết quả |
|---|---|---|
| `gain(A)` | `1.0·0.8·0.6 + 0.5·1.0·0.3` | **0.63** |
| `gain(B)` | `1.0·0.8·0.6` | 0.48 |
| `K(s1)` sau chọn `A` | `1 − 0.8·0.4` | 0.68 |
| `gain(B ∣ A)` | `1.0·0.32·0.6` | **0.192** (giảm trùng lặp) |
| `gain(Y ∣ K⁺∪A)` | `K(s2) = 0.3`; `0.5·0.7·0.8` | 0.28 |
| `U(A)`, `γ = 0.5`, một môn mở khóa | `0.5·0.28` | 0.14 |

Chọn `A` đầu tiên có giá trị `0.63 + β·0.14`; môn `B` sau đó chỉ còn 0.192. Nếu `Y` là môn nghề nghiệp bị chặn bởi `A`, `U(A)` làm `A` được ưu tiên đúng như mong đợi.

Ví dụ nhóm: nhóm tự chọn `R_g = 6`, mọi môn 3 tín, chưa tích lũy tín nào, còn 3 kỳ (`τ = 6`, `T_end = 8`, `C_max = 22`): `rem_g = 6`, `ub_g = 6` nên tối đa 2 môn; `FutureCap_g` lớn hơn 6 nên `lb_g = 0`. Ở kỳ `τ = 8`, `FutureCap_g = 0` nên `lb_g = 6`: bắt buộc chọn đủ 6 tín từ nhóm, hoặc báo `group_lb_unreachable`.

---

## 8. Giải thích và đầu ra

### 8.1. Evidence

```text
Học phần --[TEACHES/SUPPORTS, p, provenance]--> Kỹ năng --[REQUIRES_ESSENTIAL/OPTIONAL]--> Nghề
```

Phân rã chính xác theo kỹ năng: `đóng góp(c,s) = w_t(s)·(1 − K(s))·a(c,s)`. Môn được chọn vì `U_t` phải nêu rõ: "mở khóa môn `y`, đóng góp thêm `U`". Không tạo lý do ngôn ngữ tự nhiên không có cạnh hỗ trợ.

### 8.2. Hợp đồng JSON

```json
{
  "student_id": "", "career": "", "term": 5,
  "kg_version": "", "run_id": "", "method": "milp",
  "status": "ok | partial | infeasible",
  "plan": [{
    "course_id": "", "credits": 3, "group_id": "",
    "role": "mandatory_due | mandatory_critical | elective | pinned",
    "gain": 0.0, "unlock": 0.0, "slack": null,
    "flags": [], "evidence": []
  }],
  "credits": {"total": 0, "min": 0, "max": 0},
  "group_status": [{"group_id": "", "required": 0, "earned": 0, "in_progress": 0,
                    "planned": 0, "remaining_after": 0, "lb": 0, "ub": 0}],
  "alternatives": [], "blocked": [{"course_id": "", "reasons": [], "missing_prereq": []}],
  "excluded": [], "gap": {"before": 0.0, "after": 0.0},
  "warnings": [], "infeasible_reasons": [], "advisor_conflicts": []
}
```

### 8.3. Bất biến nghiệm thu

| ID | Bất biến |
|---|---|
| I1 | Không gợi ý môn đã đạt, đang học hoặc tương đương |
| I2 | Mọi biểu thức tiên quyết `Φ_c` được thỏa, hoặc môn bị gắn cờ |
| I3 | Tổng tín trong `[C_min, C_max]`, hoặc `status ≠ ok` |
| I4 | `planned_g ≤ ub_g` cho mọi nhóm |
| I5 | `planned_g ≥ lb_g`, hoặc có `infeasible_reasons` |
| I6 | Môn trong `MUST_τ` có mặt, hoặc có lý do `overdue_deferred` |
| I7 | Môn thuộc nhiều nhóm chỉ tính tín một lần |
| I8 | Cùng snapshot, cấu hình, mã, `seed` thì cùng kết quả |
| I9 | Evidence truy được về cạnh `Học phần → Kỹ năng → Nghề` |
| I10 | Chỉ dùng xác suất đã hiệu chỉnh cho cạnh dự đoán |
| I11 | `pinned` có mặt và `banned` vắng mặt, hoặc có `advisor_conflicts` |
| I12 | Gain báo cáo trùng với tính lại chính xác (sai số tuyệt đối ≤ ngưỡng) |

Vi phạm bất biến là lỗi chương trình, không phải cảnh báo.

---

## 9. Công nghệ, cấu trúc mã và cấu hình

| Lớp | Lựa chọn |
|---|---|
| GNN | PyTorch + PyTorch Geometric (CompGCN) |
| Embedding văn bản | `sentence-transformers` MiniLM đa ngữ; ghi backend thực tế vào manifest |
| Hiệu chỉnh | scikit-learn (`IsotonicRegression`) |
| Dữ liệu | CSV/Parquet là nguồn chuẩn; Neo4j chỉ để truy vấn evidence |
| Hợp đồng | Pydantic |
| Đồ thị | NetworkX (DAG, topological sort, betweenness, descendants, thành phần liên thông) |
| Bộ giải | `scipy.optimize.milp` (HiGHS) hoặc OR-Tools CP-SAT; greedy tự viết |
| Tái lập | SHA-256 cho KG, cấu hình, mã; `run_id` |
| Kiểm thử | pytest với chương trình mini tổng hợp |

```text
recsys/
  contracts/        # Pydantic: Edge, Group, PrereqClause, StudentState, Output
  snapshot/         # adapter quan hệ, integrity, kg_version
  curriculum/       # A5: dag.py, indicators.py
  state.py          # B1
  requirements.py   # B2: rem/ub/lb, MUST (slack)
  eligibility.py    # B3: satisfied(Φ), offering
  demand.py         # B4: w_t, a(c,s), K⁺
  unlock.py         # B4b
  optimize/         # B5: milp.py, greedy.py
  explain.py        # B6
  run.py            # B7 + manifest
  rollforward.py    # B8
  eval/             # diagnostics, metrics, labeling
configs/
tests/
```

```yaml
# configs/default.yaml (ví dụ; giá trị là prior, cần độ nhạy)
term:
  C_min: 12          # [CHỐT] theo quy chế
  C_max: 22          # [CHỐT] theo quy chế
  allow_surplus: false
skill:
  d_r: {TEACHES_SKILL: 1.0, TEACHES_KNOWLEDGE: 0.8, SUPPORTS_SKILL: 0.6, SUPPORTS_KNOWLEDGE: 0.4}
  rho: {done: 1.0, in_progress: 0.7, planned: 0.8}
  level_weight: {essential: 1.0, optional: 0.5}
  idf: false         # bật nếu chẩn đoán cho thấy hub bias
edge:
  tau_edge: 0.5      # chọn trên dev
unlock:
  beta: 0.5
  gamma: 0.5
  top_m: 3
objective:
  lambda_pace: 0.1
  lambda_soft_order: 0.1
  lambda_load: 0.05
solver:
  method: milp
  time_limit_s: 10
  mip_gap: 1.0e-4
  tangent_points: 8
  seed: 0
```

---

## 10. Đánh giá

### 10.1. Chẩn đoán trước khi tinh chỉnh

Chạy trước mọi cải tiến scorer:

- số môn tự chọn thực sự còn lựa chọn ở mỗi (sinh viên, kỳ);
- độ trùng top-K giữa SBERT, GAP-observed, GAP-observed+predicted;
- **hub bias:** tỉ lệ gain đến từ kỹ năng xuất hiện ở nhiều nghề; so sánh trước và sau `idf`;
- số cạnh dự đoán mới mỗi môn sau ngưỡng `τ_edge` và tỉ lệ cạnh làm đổi thứ hạng;
- **báo cáo cấu trúc chương trình** (mô phỏng bảng phân tích CPN của bài MDPI): đường dài nhất, các môn hub (out-degree cao), betweenness cao, số thành phần liên thông;
- tỉ lệ ca `blocked`, `partial`, `infeasible` theo mã lý do.

Nếu độ trùng top-K rất cao, các tinh chỉnh scorer sẽ không đo được; cần xem lại thiết kế thực nghiệm trước.

### 10.2. Chất lượng cạnh

Gán nhãn nhị phân "đề cương môn có dạy kỹ năng này không" trên mẫu phân tầng theo (observed, extracted, predicted) × bin confidence; người chấm xem đề cương, không thấy điểm mô hình. Kết quả dùng cho calibration, độ tin cậy cạnh observed, và gap tính trên cạnh đã xác thực.

### 10.3. Chất lượng gợi ý

- Nhãn chuyên gia (graded 0–3) trên **tập bất đồng** giữa các scorer; nDCG@K, Precision@K, báo macro theo nghề cùng khoảng tin cậy.
- Protocol held-out edge: chia cạnh quan sát thành `E_train` / `E_test`, huấn luyện Module 1 trên `E_train`, gợi ý từ KG này, đo mức giảm gap trên `E_train ∪ E_test`. Đây là đo gián tiếp vì cùng quy trình gán nhãn với KG.

### 10.4. Chất lượng ràng buộc và lộ trình

| Metric | Ý nghĩa |
|---|---|
| Vi phạm I1–I12 | Phải bằng 0 |
| Tỉ lệ `partial`, `infeasible` | Theo mã lý do |
| Số tín dư/thiếu theo nhóm so với `rem_g` | Độ khớp chuẩn tín |
| **Khả năng tốt nghiệp đúng hạn** | Tỉ lệ sinh viên mô phỏng mà kế hoạch (B8) vẫn cho phép tốt nghiệp trong `T_end` |
| Khoảng cách greedy so với MILP | Chất lượng xấp xỉ |
| Tiên quyết bị chặn nhầm | Số môn bị chặn khi dùng AND phẳng nhưng đáp ứng biểu thức đúng |

### 10.5. Baseline và ablation (cùng tập ứng viên và cùng ràng buộc)

| Mã | Cấu hình |
|---|---|
| BL1 | SBERT cosine môn–nghề |
| BL2 | GAP, chỉ cạnh observed |
| BL3 | Cosine embedding Module 2 (nếu có phiên bản hợp lệ) |
| **Chính** | GAP observed + predicted đã hiệu chỉnh, nền dự phóng, unlock, MILP |
| AB1 | `β = 0` (bỏ unlock) |
| AB2 | Bỏ luật slack (chỉ `suggested_semester`) |
| AB3 | Tiên quyết AND phẳng thay vì biểu thức |
| AB4 | Bỏ nền dự phóng |
| AB5 | Bỏ giảm trùng lặp |
| AB6 | Bỏ ràng buộc nhóm (H6, H7) |
| AB7 | `idf` bật/tắt |
| AB8 | MILP so với greedy |
| AB9 | Độ nhạy theo `τ_edge`, `d_r`, `ρ`, `β`, `γ` |

Khi bộ lọc dùng KG, phải công bố vì baseline không dùng KG có thể hưởng lợi gián tiếp.

### 10.6. Giới hạn phải nêu trong bài

- Không có chuẩn vàng cho "môn tốt nhất"; nhãn chuyên gia chỉ là xấp xỉ có sai số.
- Hệ thống không chứng minh gợi ý giúp sinh viên đạt nghề; chỉ đo mức khớp với hồ sơ kỹ năng ESCO.
- `ρ = 1` và trọng số ESCO là giả định chuẩn tắc.
- `U_t` là xấp xỉ độc lập từng môn; điều kiện `future_cap` và luật slack chỉ là điều kiện cần.
- Chưa có mô hình hiệu năng học tập (điểm) vì chưa có dữ liệu điểm đủ lớn (mục 11.1).

---

## 11. Tham khảo và phần đã/chưa tích hợp

### 11.1. Atalla et al. (2023), đã đọc toàn văn

**Trích dẫn:** S. Atalla, M. Daradkeh, A. Gawanmeh, H. Khalil, W. Mansoor, S. Miniaoui, Y. Himeur, "An Intelligent Recommendation System for Automating Academic Advising Based on Curriculum Analysis and Performance Modeling," *Mathematics*, 11(5):1098, 2023. doi:10.3390/math11051098.

**Nội dung bài:** hệ gợi ý cho cố vấn học tập, lập kế hoạch nhiều kỳ dựa trên phân tích mạng tiên quyết (CPN) và mô hình dự đoán điểm; thực nghiệm trên dữ liệu ngành BSCIS-ISS, University of Dubai.

| Ý tưởng trong bài | Dùng trong thiết kế | Vị trí |
|---|---|---|
| CPN là DAG có trọng số trên các môn; cạnh `i → j` nghĩa là `i` phải xong trước `j` | Đồ thị phân tích A5 dùng cùng chiều | 4.2, 6.2.1 |
| Chỉ số topo: out-degree (môn then chốt, "hub"), betweenness (cầu nối), thành phần liên thông (khối kiến thức độc lập), deferment factor | Tính ở A5; cấp đặc trưng cho slack, `U_t`, báo cáo | 6.2.1, 10.1 |
| Level sinh bằng khoảng cách đường dài nhất đến môn lá, độ phức tạp Θ(V+E) | `height`, `depth` | 6.2.1, 6.3.2 |
| Phân biệt song hành cứng (phải học cùng, ví dụ lý thuyết và thực hành) và mềm (khuyến nghị) | H3 và S3 | 5 |
| Tiên quyết có phương án OR ("ENGL 100 hoặc ENGL 101") và điều kiện tín chỉ/GPA | Biểu thức tiên quyết `Φ_c` | 4.3 |
| Nút "nhóm môn tự chọn, chọn một" trong mạng | Tiền lệ cho nút nhóm; thiết kế này tổng quát hóa theo số tín | 5, 6.3.1 |
| Human-in-the-loop và gợi ý có giải thích | `pinned`/`banned` (H12), evidence | 5, 8 |
| Mô hình dự đoán điểm (BBN trên CPN, random forest, v.v.) | **Chưa dùng** | 10.6 |

**Lưu ý khi trích dẫn, các điểm cần thận trọng:**

1. **Trọng số cạnh không phân biệt AND và OR.** Bài nói các tiên quyết cùng bắt buộc chia đều trọng số (ví dụ 0.5 mỗi cạnh), và nhóm tiên quyết thay thế cũng có tổng bằng 1. Vì vậy trọng số chỉ dùng như đóng góp chuẩn hóa khi tính chỉ số đồ thị, **không** thay thế biểu thức logic khi kiểm tra điều kiện học. (Mô tả trước đó của mình về trọng số AND bằng 1 chưa chính xác.)
2. **Deferment factor** chỉ được mô tả ở mức chỉ báo việc rớt một môn có làm kéo dài thời gian tốt nghiệp hay không; công thức chi tiết nằm ở các tài liệu bài trích dẫn, chưa đọc. Thiết kế này dùng luật slack tự định nghĩa (6.3.2) thay vì sao chép chỉ số đó.
3. **Mục tiêu khác nhau:** bài tối ưu tốt nghiệp đúng hạn và dự đoán điểm; không có khái niệm kỹ năng hay nghề nghiệp. Phần skill gap là đóng góp riêng của đề tài, không kế thừa từ bài này.
4. **Hạn chế của bài tự nêu:** mẫu 200 trên 500 sinh viên, một chương trình duy nhất, điểm thiếu trong giai đoạn COVID, phân bố điểm mất cân bằng (5066 mẫu đạt so với 922 mẫu rớt, nên accuracy dễ gây hiểu lầm). Do đó chưa nên lấy các con số độ chính xác dự đoán điểm làm căn cứ cho thiết kế.
5. Bài có ghi chú nguồn bị ẩn ("Reference: withheld") ở phần định nghĩa nhãn điểm; chưa thể đối chiếu cách chia nhãn.

### 11.2. Bài Scientific Reports `s41598-026-51429-7`, chưa tích hợp

Đường dẫn `https://www.nature.com/articles/s41598-026-51429-7` không truy cập được (trang chuyển hướng sang màn hình đăng nhập), và tìm kiếm theo mã bài không trả về đúng bài. Vì vậy **chưa có ý tưởng nào từ bài này được đưa vào thiết kế**, và chưa thể mô tả hay trích dẫn nội dung của bài.

Cần bổ sung: tiêu đề, tóm tắt, phần phương pháp (hoặc file PDF). Khi có, cần đối chiếu theo các câu hỏi: bài giải bài toán gợi ý hay dự đoán liên kết; có dùng KG hay ràng buộc chương trình không; có đánh giá nào áp dụng được cho phần 10; có điểm nào mâu thuẫn với các giả định ở mục 3.4.

---

## 12. Rủi ro và quyết định cần chốt

### 12.1. Rủi ro

| Rủi ro | Tác động | Giảm thiểu |
|---|---|---|
| Cạnh môn–kỹ năng nhiễu | Mọi gain sai | Nhãn mẫu (10.2), calibration, ngưỡng `τ_edge` |
| Top-K giữa các phương pháp gần như trùng | Không có kết quả để so sánh | Chẩn đoán 10.1 trước khi tinh chỉnh |
| `U_t` thổi phồng giá trị môn hub | Gợi ý lệch về môn nền | `top_m`, `γ`, ablation AB1 |
| Dữ liệu nhóm hoặc kỳ mở môn thiếu | H4, H6, H7, H10 không đúng | Cờ `unknown_*`, không loại im lặng |
| Biểu thức tiên quyết trích xuất sai | Chặn nhầm hoặc cho phép nhầm | Kiểm tay mẫu, test trên chương trình mini |
| MILP chậm | Trễ phản hồi | Giới hạn thời gian, fallback greedy |

### 12.2. Cần chốt

- [ ] Node nhóm: các giá trị `group_type`; `required_credits` là tối thiểu hay đúng bằng; có nhóm lồng nhau không.
- [ ] Môn thuộc nhiều nhóm và quy tắc tính tín (H10).
- [ ] Bảng mở môn; `suggested_semester` là kỳ khuyến nghị hay kỳ mở thực tế.
- [ ] `C_min`, `C_max` theo quy chế; ngoại lệ (cảnh báo học vụ, kỳ hè).
- [ ] Nguồn dữ liệu tiên quyết: có phân biệt AND/OR, điều kiện tín chỉ/GPA không; song hành cứng/mềm.
- [ ] Chính sách môn rớt và học lại.
- [ ] Môn đang học có thỏa tiên quyết cho kỳ kế tiếp không (mặc định: có, gắn cờ).
- [ ] Trường `confidence` của Module 1 là logit, xác suất thô hay đã hiệu chỉnh.
- [ ] Giao thức nhãn độc lập: ai chấm, bao nhiêu mẫu, đồng thuận.
- [ ] Nội dung bài Scientific Reports (mục 11.2).

---

## 13. Kế hoạch triển khai

| Giai đoạn | Việc làm | Tiêu chí hoàn thành |
|---|---|---|
| 1. Hợp đồng và dữ liệu | `contracts`, adapter quan hệ, `prereq_clause`, B0, chương trình mini để test, sửa các lỗi P0 trong `TECHNICAL_FLOW.md` (sigmoid kép, `excluded`, backend SBERT) | Test chiều cạnh và sigmoid đạt; snapshot sinh được `kg_version` |
| 2. Ràng buộc | A5, B1–B3 (H1–H4, H12), B2 (H6–H8) với test | I1–I7, I11 đạt trên chương trình mini và dữ liệu thật |
| 3. Chẩn đoán | Mục 10.1 với BL1, BL2 | Có số liệu để quyết định tinh chỉnh |
| 4. Scorer và tối ưu | B4, B4b, greedy rồi MILP | I8, I12 đạt; khoảng cách greedy–MILP được báo cáo |
| 5. Calibration và nhãn | Mục 10.2, chạy lại với cạnh đã hiệu chỉnh | Biểu đồ reliability; `τ_edge` chốt trên dev |
| 6. Đánh giá đầy đủ | 10.3 đến 10.5; B8 và `idf` chỉ làm khi chẩn đoán cho thấy cần | Bảng kết quả, ablation, phần giới hạn |
