# Hướng dẫn Fix Kiến trúc Recommender Module v2.0

> **Căn cứ:** Phân tích file `roadmap_output_v2_real.json` (Data Engineer, SV001)  
> **Tổng số bug:** 4 Critical + 4 High  
> **Thứ tự fix:** Theo dependency — fix model trước, rồi logic, rồi export

---

## TỔNG QUAN VẤN ĐỀ

```
Triệu chứng quan sát được từ JSON output:
├── [BUG-1] Core Anchors sai — Cơ sở dữ liệu (kỳ 3) được gọi là "cốt lõi"
│           trong khi Học máy, Phân tích DL lớn KHÔNG có mặt trong lộ trình
├── [BUG-2] Kỳ 2 có 25 TC, vi phạm trần 22 TC
├── [BUG-3] pillar_coverage = 0.0 dù có 14 môn PILLAR trong lộ trình
├── [BUG-4] core_earliness = 100.0 bất thường (perfect score sai)
├── [BUG-5] Chỉ sinh 1 lộ trình thay vì Top-K = 3
├── [BUG-6] so_tin_chi không có trong JSON output — không thể debug TC
├── [BUG-7] tier, iwsps_score, final_score, is_core_anchor không có trong JSON
└── [BUG-8] Đại số tuyến tính, Giải tích bị gán GENERAL thay vì PILLAR
```

---

## BUG-1 🔴 Core Anchors chọn sai môn

### Triệu chứng
```
Nghề: Data Engineer
Core Anchors trong output:
  ✅ Cơ sở dữ liệu           (kỳ 3) — CSDL cơ bản, không phải tinh hoa
  ✅ Hệ quản trị CSDL         (kỳ 4) — vẫn còn cơ bản
  ✅ Cấu trúc DL & giải thuật (kỳ 4)
  ✅ Phân tích & TK hệ thống  (kỳ 5)

KHÔNG xuất hiện:
  ❌ Học máy
  ❌ Phân tích dữ liệu lớn
  ❌ Khai phá dữ liệu
  ❌ Kho dữ liệu
```

### Nguyên nhân gốc rễ cần kiểm tra

Mở file `anchor_extractor.py`, kiểm tra 3 điểm sau:

**Điểm 1 — Score matrix có đúng job_uri không?**
```python
# Kiểm tra: score_matrix được lấy theo job nào?
# In ra top 10 môn score cao nhất để verify

scores = scorer.get_career_scores(job_uri)
top10 = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:10]
print("Top 10 IWSPS cho", job_uri)
for ma, score in top10:
    print(f"  {ma}: {score:.1f}")

# Kỳ vọng: Học máy, PTDL, TTNT phải nằm trong top 10
# Nếu không → vấn đề ở embedding_module, không phải anchor_extractor
```

**Điểm 2 — Filter `is_general_course()` có đang loại nhầm không?**
```python
# Kiểm tra hàm is_general_course
def is_general_course(course) -> bool:
    # BUG TIỀM ẨN: Nếu check theo nhom_hoc_phan string
    # mà Học máy bị xếp nhầm nhóm → bị loại oan
    pass

# Thêm debug log:
for course in courses:
    if is_general_course(course):
        print(f"[GENERAL] {course.ma_hoc_phan} | {course.ten_hoc_phan}")
# Kiểm tra xem Học máy có bị in ra không
```

**Điểm 3 — MIN_ANCHOR_SCORE có quá cao không?**
```python
# Nếu Học máy có IWSPS = 58 mà MIN_ANCHOR_SCORE = 65
# → Học máy không vào được Core Anchors

# Fix: Hạ ngưỡng hoặc dùng Top-N thuần túy (không có ngưỡng tối thiểu)
CORE_ANCHOR_COUNT = 6
MIN_ANCHOR_SCORE  = 65.0   # ← Thử hạ xuống 50.0 hoặc bỏ hẳn

# Đề xuất: Dùng top-N đơn giản, không dùng ngưỡng
core_anchors = sorted(
    [c for c in courses if not is_general_course(c)],
    key=lambda c: score_matrix.get(c.ma_hoc_phan, 0),
    reverse=True
)[:CORE_ANCHOR_COUNT]
```

### Fix cần làm

```python
# anchor_extractor.py — Thêm debug + fix logic

def extract_core_anchors(courses, score_matrix, job_uri, config):
    
    # THÊM: Log toàn bộ score để debug
    all_scored = [
        (c, score_matrix.get(c.ma_hoc_phan, 0.0))
        for c in courses
        if not is_general_course(c)
    ]
    all_scored.sort(key=lambda x: x[1], reverse=True)
    
    print(f"\n[DEBUG anchor_extractor] Top 15 IWSPS cho {job_uri}:")
    for course, score in all_scored[:15]:
        print(f"  {score:5.1f} | {course.ma_hoc_phan} | {course.ten_hoc_phan}")
    
    # FIX: Dùng Top-N, không dùng ngưỡng MIN_ANCHOR_SCORE
    core_anchors = [c for c, _ in all_scored[:config.CORE_ANCHOR_COUNT]]
    
    for c in core_anchors:
        c.is_core_anchor = True
        c.tier = Tier.ANCHOR
    
    print(f"\n[DEBUG] Core Anchors đã chọn:")
    for c in core_anchors:
        print(f"  {c.ten_hoc_phan} (IWSPS={score_matrix.get(c.ma_hoc_phan,0):.1f}, kỳ gợi ý={c.hoc_ky_goi_y})")
    
    return core_anchors
```

### Verify sau fix
```
Kỳ vọng sau khi fix BUG-1:
  Core Anchors phải gồm các môn kỳ 5-7 có score cao nhất
  Chúng phải có mặt trong lộ trình đầu ra
  ly_do của chúng phải có nhãn "Đây là môn cốt lõi..."
```

---

## BUG-2 🔴 Kỳ 2 vượt trần tín chỉ (25 TC > 22 TC)

### Triệu chứng
```
Kỳ 2 (25 TC):
  PE6031  Cầu mây 1
  LP6010  Triết học Mác-Lênin
  FL6560  Tiếng Trung cơ bản 1
  BS6019  Nhập môn nghiên cứu khoa học
  BS6038  Giải tích
  DC6005  Công tác quốc phòng và an ninh   ← 4 môn DC
  DC6006  Quân sự chung
  DC6007  Kỹ thuật chiến đấu bộ binh
  BS6001  Đại số tuyến tính
  DC6004  Đường lối QP&AN                  ← DC dồn cụm đúng
                                               nhưng làm vỡ trần TC
```

### Nguyên nhân
Các môn DC (Quốc phòng) được đúng logic "dồn cụm vào 1 kỳ" nhưng **không kiểm tra tổng TC trước khi dồn**. Khi dồn 4 môn DC (~8-10 TC) vào kỳ đã có nhiều môn khác → vượt trần.

### Fix trong `sequencing.py`

```python
# sequencing.py — Hàm assign_semesters hoặc bin_packing

def assign_dc_courses(dc_courses, semesters, max_credits):
    """Dồn cục DC vào 1 kỳ — nhưng phải kiểm tra TC trước"""
    
    dc_total_credits = sum(c.so_tin_chi for c in dc_courses)
    
    # Tìm kỳ có đủ chỗ cho toàn bộ DC
    for sem_id in range(1, 9):
        current_credits = sum(c.so_tin_chi for c in semesters[sem_id])
        available = max_credits - current_credits
        
        if available >= dc_total_credits:
            semesters[sem_id].extend(dc_courses)
            return sem_id
    
    # Nếu không có kỳ nào đủ chỗ → tách DC ra 2 kỳ liên tiếp
    # (fallback — ghi log warning)
    print(f"[WARNING] Không thể dồn {dc_total_credits} TC DC vào 1 kỳ. Tách 2 kỳ.")
    _split_dc_into_two_sems(dc_courses, semesters, max_credits)
```

### Fix trong `validator.py`

```python
# validator.py — Thêm check TC từng kỳ

def validate_semester_credits(roadmap, max_credits_per_sem=22):
    errors = []
    for sem_id, courses in roadmap.semesters.items():
        total = sum(c.so_tin_chi for c in courses)
        if total > max_credits_per_sem:
            errors.append(ValidationError(
                code="EXCEED_CREDIT_LIMIT",
                message=f"Kỳ {sem_id} có {total} TC, vượt trần {max_credits_per_sem} TC",
                semester=sem_id,
                actual=total,
                limit=max_credits_per_sem
            ))
    return errors

# Gọi check này TRƯỚC khi return roadmap từ sequencing
```

---

## BUG-3 🔴 pillar_coverage = 0.0

### Triệu chứng
```python
score_detail = {
    'pillar_coverage': 0.0,   # ← Sai — có 14 môn PILLAR trong lộ trình
    'core_earliness': 100.0,
    'avg_final_score': 69.19
}
```

### Nguyên nhân — 2 khả năng

**Khả năng A:** `tier` field không được set đúng trong `backward_chainer.py`
```python
# Kiểm tra trong backward_chainer.py
# Sau khi tính boost, tier có được gán không?

for course in enriched_courses:
    if course.prereq_boost > 0:
        course.tier = Tier.PILLAR   # ← Dòng này có tồn tại không?
    elif course.skill_boost > 0:
        course.tier = Tier.SUPPORTER
```

**Khả năng B:** `ranker.py` đang count sai
```python
# ranker.py — Công thức PillarCoverage hiện tại

def calc_pillar_coverage(roadmap, eligible_courses):
    # BUG: Nếu dùng course.tier == Tier.PILLAR
    # mà tier chưa được set → count = 0

    pillar_in_roadmap = [
        c for c in roadmap.courses
        if c.tier == Tier.PILLAR    # ← Tier có thực sự được set không?
    ]
    pillar_eligible = [
        c for c in eligible_courses
        if c.tier == Tier.PILLAR
    ]
    
    if not pillar_eligible:
        return 0.0  # ← Đây là vấn đề nếu eligible_courses chưa có tier
    
    return len(pillar_in_roadmap) / len(pillar_eligible)
```

### Fix

```python
# backward_chainer.py — Đảm bảo tier được gán SAU KHI tính boost

def enrich_courses(courses, core_anchors, prereq_dag, skill_graph, config):
    
    # Bước 1: Reset tất cả về ELECTIVE
    for c in courses:
        c.prereq_boost = 0.0
        c.skill_boost  = 0.0
        c.tier = Tier.ELECTIVE
    
    # Bước 2: Gán ANCHOR
    anchor_ids = {c.ma_hoc_phan for c in core_anchors}
    for c in courses:
        if c.ma_hoc_phan in anchor_ids:
            c.tier = Tier.ANCHOR
            c.is_core_anchor = True
    
    # Bước 3: Lan truyền ngược prereq boost
    for anchor in core_anchors:
        _propagate_prereq_boost(anchor, courses, prereq_dag, 
                                depth=0, max_depth=config.MAX_BACKWARD_DEPTH,
                                decay=config.DECAY_FACTOR)
    
    # Bước 4: Gán tier dựa trên boost
    for c in courses:
        if c.tier == Tier.ANCHOR:
            continue  # Không đổi ANCHOR
        if c.prereq_boost > 0:
            c.tier = Tier.PILLAR       # ← PHẢI CÓ DÒNG NÀY
        elif c.skill_boost > 0:
            c.tier = Tier.SUPPORTER
        elif is_general_course(c):
            c.tier = Tier.GENERAL
    
    # Bước 5: Tính final_score
    for c in courses:
        c.final_score = (
            c.iwsps_score + c.prereq_boost + c.skill_boost
        )
    
    # THÊM: Debug log để verify
    tier_count = {}
    for c in courses:
        tier_count[c.tier.value] = tier_count.get(c.tier.value, 0) + 1
    print(f"[DEBUG backward_chainer] Tier distribution: {tier_count}")
    
    return courses
```

### Verify sau fix
```
Kỳ vọng:
  tier_count = {
      'anchor':    6,    # Core Anchors
      'pillar':   ~15,   # Prereq bắt buộc
      'supporter': ~5,   # Skill-based
      'general':  ~25,   # Đại cương
      'elective':  ~5,   # Tự chọn thuần
  }
  pillar_coverage trong score_detail > 0.0
```

---

## BUG-4 🔴 core_earliness = 100.0 (bất thường)

### Triệu chứng
```
core_earliness = 100.0 — perfect score
Nhưng Core Anchors đang ở kỳ 3, 4, 5 — không phải kỳ cuối
```

### Nguyên nhân
Công thức `core_earliness` trong `ranker.py` đang tính ngược — càng học sớm điểm càng cao (thưởng cho Core Anchor ở kỳ thấp). Nhưng triết lý v2 là Core Anchor phải ở **kỳ cao** (kỳ 5–7).

```python
# ranker.py — Công thức HIỆN TẠI (sai triết lý)
core_earliness = sum(1 / anchor.assigned_semester for anchor in core_anchors)
# 1/kỳ3 = 0.33, 1/kỳ4 = 0.25 → Kỳ thấp cho điểm cao hơn ← SAI

# Tại sao core_earliness = 100:
# Có thể assigned_semester = 0 hoặc None → 1/0 = inf → normalize = 100
```

### Fix trong `ranker.py`

```python
# ranker.py — Sửa công thức core_earliness

def calc_core_earliness(roadmap, core_anchors, total_semesters=8):
    """
    Đo mức độ Core Anchors nằm ĐÚNG thời điểm theo hoc_ky_goi_y.
    Score cao = Core Anchor được assign đúng kỳ gợi ý (sai lệch ít).
    """
    if not core_anchors:
        return 0.0
    
    scores = []
    for anchor in core_anchors:
        assigned = anchor.assigned_semester
        suggested = anchor.hoc_ky_goi_y
        
        # Kiểm tra None/0 trước khi tính
        if assigned is None or assigned == 0:
            print(f"[WARNING] {anchor.ten_hoc_phan} chưa được assign kỳ")
            scores.append(0.0)
            continue
        
        # Độ lệch so với kỳ gợi ý (càng nhỏ càng tốt)
        deviation = abs(assigned - suggested)
        # Normalize: 0 lệch = 1.0, lệch max = 0.0
        score = 1.0 - (deviation / total_semesters)
        scores.append(max(0.0, score))
    
    return (sum(scores) / len(scores)) * 100  # Về thang 0-100
```

---

## BUG-5 🟠 Chỉ sinh 1 lộ trình thay vì Top-3

### Triệu chứng
```python
Array length: 1   # Kỳ vọng: 3
```

### Kiểm tra trong `sequencing.py`

```python
# Tìm hàm backtracking, kiểm tra xem có thực sự collect nhiều roadmap không

def backtrack_select(variable_pool, groups, constraints, collected, max_roadmaps):
    
    # KIỂM TRA: Biến collected có được dùng đúng không?
    if len(collected) >= max_roadmaps:
        return   # ← Early stop — có dòng này không?
    
    # KIỂM TRA: Có thực sự yield nhiều kết quả không?
    # hay chỉ return kết quả đầu tiên tìm được?
```

### Fix

```python
# sequencing.py — Đảm bảo backtracking collect đủ K roadmaps

def generate_roadmaps(fixed_set, variable_pool, groups, constraints, max_roadmaps=3):
    collected_roadmaps = []
    
    def backtrack(remaining_groups, current_selection):
        # Dừng sớm khi đủ
        if len(collected_roadmaps) >= max_roadmaps:
            return
        
        # Base case: đã chọn xong tất cả nhóm
        if not remaining_groups:
            candidate = fixed_set + current_selection
            roadmap = try_schedule(candidate, constraints)
            if roadmap is not None:
                collected_roadmaps.append(roadmap)
            return
        
        # Recursive: thử từng môn trong nhóm hiện tại
        group = remaining_groups[0]
        rest_groups = remaining_groups[1:]
        
        # Sort theo final_score để ưu tiên tổ hợp tốt trước
        candidates = sorted(
            variable_pool_for_group(group, variable_pool),
            key=lambda c: c.final_score,
            reverse=True
        )
        
        for course in candidates:
            if len(collected_roadmaps) >= max_roadmaps:
                return
            if not violates_constraint(course, current_selection, constraints):
                backtrack(rest_groups, current_selection + [course])
    
    backtrack(list(groups), [])
    
    print(f"[DEBUG] Sinh được {len(collected_roadmaps)}/{max_roadmaps} lộ trình")
    return collected_roadmaps
```

---

## BUG-6 🟠 so_tin_chi không có trong JSON output

### Triệu chứng
```python
# Fields của môn học trong JSON:
['ma_hoc_phan', 'ten_hoc_phan', 'ly_do']
# Thiếu: so_tin_chi → không thể verify TC từng kỳ từ phía client
```

### Fix trong `api.py` / `export_roadmap_to_json()`

```python
# api.py — Hàm export môn học

def export_mon_hoc(course) -> dict:
    return {
        "ma_hoc_phan"  : course.ma_hoc_phan,
        "ten_hoc_phan" : course.ten_hoc_phan,
        "so_tin_chi"   : course.so_tin_chi,    # ← THÊM
        "ly_do"        : course.ly_do,
        
        # Optional debug fields — bật khi cần kiểm tra
        # "tier"         : course.tier.value,
        # "iwsps_score"  : round(course.iwsps_score, 1),
        # "final_score"  : round(course.final_score, 1),
        # "is_core_anchor": course.is_core_anchor,
    }
```

---

## BUG-7 🟠 tier, score không xuất hiện trong JSON

### Vấn đề
Toàn bộ dữ liệu `tier`, `iwsps_score`, `final_score`, `is_core_anchor`, `boost_path` không có trong JSON — mất đi giá trị XAI.

### Fix trong `api.py`

```python
# api.py — Thêm export_mode

def export_roadmap_to_json(ranked_roadmaps, export_mode="full"):
    """
    export_mode:
        "minimal" — chỉ ma_hoc_phan, ten_hoc_phan, so_tin_chi, ly_do
        "full"    — bao gồm tier, score, boost_path (cho debug/XAI)
        "student" — friendly format cho sinh viên (ẩn score, giữ ly_do đẹp)
    """
    result = []
    for ranked in ranked_roadmaps:
        roadmap_data = {
            "rank"         : ranked.rank,
            "cas_score"    : round(ranked.cas_score, 1),
            "label"        : ranked.label,
            "score_detail" : ranked.score_detail,
            "roadmap": {
                "ma_sv"                : ranked.roadmap.ma_sv,
                "nghe_nghiep_muc_tieu" : ranked.roadmap.nghe_nghiep_muc_tieu,
                "lo_trinh": [
                    {
                        "hoc_ky"              : sem_id,
                        "tong_tin_chi_ky_nay" : sum(c.so_tin_chi for c in courses),
                        "chu_de_hoc_ky"       : _infer_semester_theme(courses),
                        "mon_hoc": [
                            _export_course(c, export_mode)
                            for c in courses
                        ]
                    }
                    for sem_id, courses in ranked.roadmap.semesters.items()
                ]
            }
        }
        result.append(roadmap_data)
    return result


def _export_course(course, mode="full") -> dict:
    base = {
        "ma_hoc_phan"   : course.ma_hoc_phan,
        "ten_hoc_phan"  : course.ten_hoc_phan,
        "so_tin_chi"    : course.so_tin_chi,
        "ly_do"         : course.ly_do,
    }
    if mode == "full":
        base.update({
            "tier"          : course.tier.value if course.tier else "unknown",
            "iwsps_score"   : round(course.iwsps_score, 1),
            "final_score"   : round(course.final_score, 1),
            "prereq_boost"  : round(course.prereq_boost, 1),
            "skill_boost"   : round(course.skill_boost, 1),
            "is_core_anchor": course.is_core_anchor,
            "boost_path"    : course.boost_path,
        })
    return base
```

---

## BUG-8 🟠 Đại số TT và Giải tích bị gán GENERAL

### Triệu chứng
```
Kỳ 2:
  [GENERAL] BS6038 | Giải tích
  [GENERAL] BS6001 | Đại số tuyến tính
```

Hai môn này **phải là PILLAR** vì là tiên quyết của Học máy, PTDL. Nhưng đang bị gán GENERAL.

### Nguyên nhân
`is_general_course()` đang check theo prefix mã môn (`BS` = Basic Science?) hoặc theo nhóm môn học, bất kể môn đó có `prereq_boost > 0` không.

### Fix — Ưu tiên tier PILLAR hơn GENERAL

```python
# backward_chainer.py — Thứ tự ưu tiên tier

def assign_tier(course) -> Tier:
    if course.is_core_anchor:
        return Tier.ANCHOR
    
    # PILLAR được ưu tiên hơn GENERAL
    # Dù là môn đại cương, nếu có prereq_boost → vẫn là PILLAR
    if course.prereq_boost > 0:
        return Tier.PILLAR
    
    if course.skill_boost > 0:
        return Tier.SUPPORTER
    
    # Chỉ gán GENERAL khi KHÔNG có boost nào
    if is_general_course(course):
        return Tier.GENERAL
    
    if course.loai_mon == "BAT_BUOC":
        return Tier.MANDATORY
    
    return Tier.ELECTIVE
```

---

## THỨ TỰ FIX THEO DEPENDENCY

```
Bước 1 ── models.py
          Đảm bảo các fields: so_tin_chi, tier, iwsps_score,
          final_score, prereq_boost, skill_boost, is_core_anchor,
          boost_path, assigned_semester đều có trong HocPhan
          ↓
Bước 2 ── backward_chainer.py     [BUG-3, BUG-8]
          Fix thứ tự ưu tiên tier (PILLAR > GENERAL)
          Đảm bảo tier được gán sau khi tính boost
          Thêm debug log tier_count
          ↓
Bước 3 ── anchor_extractor.py     [BUG-1]
          Thêm debug log top-15 IWSPS
          Bỏ MIN_ANCHOR_SCORE, dùng Top-N thuần
          Verify Core Anchors đúng nghề
          ↓
Bước 4 ── sequencing.py           [BUG-2, BUG-5]
          Fix DC bin-packing kiểm tra TC trước khi dồn
          Fix backtracking collect đủ K roadmaps
          ↓
Bước 5 ── ranker.py               [BUG-4]
          Sửa công thức core_earliness
          Dùng deviation từ hoc_ky_goi_y, không dùng 1/kỳ
          ↓
Bước 6 ── validator.py            [BUG-2]
          Thêm check TC từng kỳ ≤ max_credits_per_sem
          ↓
Bước 7 ── api.py                  [BUG-6, BUG-7]
          Thêm so_tin_chi vào export
          Thêm export_mode "full" với tier, score, boost_path
```

---

## CHECKLIST VERIFY SAU KHI FIX

Chạy lại với cùng input (SV001, Data Engineer) và kiểm tra:

```
□ Core Anchors phải gồm môn kỳ 5-7 (Học máy, PTDL, ...)
□ Không kỳ nào vượt 22 TC
□ pillar_coverage > 0 trong score_detail
□ core_earliness ≠ 100.0 (phải phản ánh độ lệch thực)
□ Array length = 3 (hoặc K roadmaps)
□ Mỗi môn có so_tin_chi trong JSON
□ Đại số TT và Giải tích có tier = "pillar"
□ Tổng tín chỉ mỗi kỳ = sum(so_tin_chi) của các môn trong kỳ đó
□ Core Anchors nằm trong lộ trình với nhãn "Đây là môn cốt lõi..."
```

---

*File này được tạo từ phân tích `roadmap_output_v2_real.json`. Phiên bản: Fix Guide v1.0 — Sep 2026*
