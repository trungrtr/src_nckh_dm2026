"""snapshot.py — A4: KG Snapshot adapter cho pipeline-data-v2.

Đọc CSV từ `final_kg_export_canonical/` và xây dựng cấu trúc nội bộ.

Quy ước chiều cạnh (từ canonical CSV):
  rel_PREREQUISITE.csv: source_id → target_id
      nghĩa là source_id CẦN target_id (đã học target trước)
  rel_LEARN_BEFORE.csv: source_id → target_id
      nghĩa là nên học target_id trước source_id

Cạnh kỹ năng dự đoán (predicted=true trong Neo4j export):
  - prediction_score là logit → sigmoid → p
  - Hiệu chỉnh prior correction theo mục 7.1:
      logit(p_true) = logit(p_model) + log(π_true/(1-π_true)) - log(π_train/(1-π_train))
  - Chỉ dùng cạnh có p ≥ tau_edge (mục 7.1, edge.tau_edge)

Bộ lọc nhiễu kỹ năng (mục "ko lưu ý tập các học lọc nhiễu"):
  - Lọc các kỹ năng chung chung (hub skills) dùng IDF trên occupation-skill để giảm
    thiên vị; trọng số IDF được gán vào w_t(s) khi use_idf=True.
"""
from __future__ import annotations

import csv
import hashlib
import math
import os
from collections import defaultdict
from typing import Dict, Iterable, List, Optional, Set, Tuple

from .contracts import (
    CourseInfo, GroupInfo, GroupType, PrereqClause, PrereqLeaf,
    LeafKind, SkillEdge, Provenance,
)

# ---------------------------------------------------------------------------
# Relation types Course → Skill (thứ tự ưu tiên depth, mục 7.1)
# ---------------------------------------------------------------------------
CS_REL_TYPES = (
    "TEACHES_SKILL",
    "TEACHES_KNOWLEDGE",
    "SUPPORTS_SKILL",
    "SUPPORTS_KNOWLEDGE",
)

# Canonical data directory (pipeline-data-v2)
_CANONICAL_DIR = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__),
        "..", "..", "pipeline-data-v2",
        "data", "export", "final_kg_export_canonical",
    )
)


# ---------------------------------------------------------------------------
# Lọc nhiễu học phần (GDTC, GDQP, Ngoại ngữ, Triết học đại cương)
# ---------------------------------------------------------------------------
def is_noise_course(course_id: str, course_name_vi: str = "") -> bool:
    """Loại bỏ môn GDTC, GDQP, Ngoại ngữ, Triết học đại cương/nghệ thuật."""
    if course_id.startswith(("DC", "LP", "PE", "FL", "SL")):
        return True
    name_lower = (course_name_vi or "").lower()
    blacklist_keywords = [
        "tiếng anh", "tiếng nhật", "tiếng trung", "tiếng pháp", "ngôn ngữ",
        "giáo dục thể chất", "bóng đá", "bóng chuyền", "bóng rổ", "tennis",
        "bơi lội", "cầu lông", "võ", "pencak silat", "taekwondo", "đá cầu",
        "quốc phòng", "an ninh", "quân sự", "đường lối",
        "âm nhạc", "mĩ thuật", "mỹ thuật", "nghệ thuật", "thẩm mỹ",
        "triết học", "mác-lênin", "tư tưởng hồ chí minh", "lịch sử đảng"
    ]
    return any(kw in name_lower for kw in blacklist_keywords)


# ---------------------------------------------------------------------------
# KGSnapshot
# ---------------------------------------------------------------------------
class KGSnapshot:
    """Snapshot bất biến của Knowledge Graph (mục A4).

    Attributes:
        courses:       course_id → CourseInfo
        groups:        group_id  → GroupInfo
        program_groups: program_id → {group_id}
        career_skills: occupation_uri → {skill_uri → {"level": str}}
        careers:       occupation_uri → {"name_vi": str, "name_en": str}
        skills:        skill_uri → {"label": str, "skill_type": str}
        prereq:        h → {k}   (h cần k phải hoàn thành trước)
        learn_before:  h → {k}   (nên học k trước h, mềm)
        coreq_hard:    h ↔ k    (song hành cứng)
        coreq_soft:    h ↔ k    (song hành mềm)
        equivalent:    h ↔ k    (tương đương; đối xứng)
        kg_version:    SHA-256 12 ký tự đầu
    """

    def __init__(self) -> None:
        self.courses: Dict[str, CourseInfo] = {}
        self.groups: Dict[str, GroupInfo] = {}
        self.program_groups: Dict[str, Set[str]] = defaultdict(set)
        self.program_courses: Dict[str, Set[str]] = defaultdict(set)
        self.career_skills: Dict[str, Dict[str, dict]] = defaultdict(dict)
        self.careers: Dict[str, dict] = {}
        self.skills: Dict[str, dict] = {}
        self.prereq: Dict[str, Set[str]] = defaultdict(set)  # h → {k}: h cần k
        self.learn_before: Dict[str, Set[str]] = defaultdict(set)  # h → {k}: học k trước h
        self.coreq_hard: Dict[str, Set[str]] = defaultdict(set)
        self.coreq_soft: Dict[str, Set[str]] = defaultdict(set)
        self.equivalent: Dict[str, Set[str]] = defaultdict(set)
        self.kg_version: str = ""
        self.source_dir: str = ""
        self.warnings: List[str] = []

    # ------------------------------------------------------------------
    # Factory
    # ------------------------------------------------------------------
    @classmethod
    def from_csv(
        cls,
        kg_dir: str = _CANONICAL_DIR,
        tau_edge: float = 0.5,
        use_predicted: bool = True,
        pi_true: float = 0.1,
        pi_train: float = 0.5,
        filter_noise: bool = True,
    ) -> "KGSnapshot":
        """Đọc canonical CSV, xây dựng snapshot với prior correction.

        Args:
            kg_dir: thư mục chứa canonical CSV (pipeline-data-v2 export).
            tau_edge: ngưỡng xác suất sau hiệu chỉnh để giữ cạnh dự đoán.
            use_predicted: có dùng cạnh predicted từ CompGCN không.
            pi_true: tỷ lệ cạnh thật trong thực tế (prior correction, mục 7.1).
            pi_train: tỷ lệ positive trong tập huấn luyện (negative sampling).
            filter_noise: loại bỏ môn GDTC, GDQP, Ngoại ngữ, Triết học đại cương khỏi ứng viên.
        """
        snap = cls()
        snap.source_dir = kg_dir
        used_files: List[str] = []

        def rows(name: str) -> List[dict]:
            path = os.path.join(kg_dir, name)
            if not os.path.exists(path):
                return []
            used_files.append(path)
            with open(path, "r", encoding="utf-8-sig", newline="") as f:
                return list(csv.DictReader(f))

        # -- Programs & Groups ------------------------------------------
        for r in rows("Program.csv"):
            pid = r.get("ma_ctdt", "")
            snap.program_groups[pid]  # ensure key

        for r in rows("CourseGroup.csv"):
            gid = r["group_id"]
            gt_raw = (r.get("loai_nhom") or "COMPULSORY").upper()
            try:
                gt = GroupType(gt_raw)
            except ValueError:
                gt = GroupType.COMPULSORY
            g = GroupInfo(
                group_id=gid,
                name=r.get("ten_nhom_vi") or r.get("ten_nhom_en", ""),
                group_type=gt,
                required_credits=_f(r.get("tin_chi_yeu_cau")),
                parent_group_id=r.get("parent_group_id") or None,
                program_id=r.get("ma_ctdt", ""),
            )
            snap.groups[gid] = g
            snap.program_groups[g.program_id].add(gid)

        # -- Courses -------------------------------------------------------
        for r in rows("Course.csv"):
            cid = r["ma_hoc_phan"]
            name_vi = r.get("ten_vi", "")
            noise = is_noise_course(cid, name_vi)
            snap.courses[cid] = CourseInfo(
                course_id=cid,
                name_vi=name_vi,
                name_en=r.get("ten_en", ""),
                credits=_f(r.get("so_tin_chi_tong")),
                suggested_semester=_i(r.get("hoc_ky_goi_y")),
                course_type=(r.get("loai_hoc_phan") or "COMPULSORY").upper(),
                is_noise=noise,
            )

        # -- BELONGS_TO: Course → Group -----------------------------------
        for r in rows("rel_BELONGS_TO.csv"):
            cid, gid = r["source_id"], r["target_id"]
            if gid in snap.groups:
                snap.groups[gid].members.add(cid)
                pid = snap.groups[gid].program_id
                if pid:
                    snap.program_courses[pid].add(cid)

        # -- HAS_COURSE: Program → Course ---------------------------------
        for r in rows("rel_HAS_COURSE.csv"):
            pid, cid = r["source_id"], r["target_id"]
            snap.program_courses[pid].add(cid)

        # Propagate members up group hierarchy
        changed = True
        while changed:
            changed = False
            for gid, g in snap.groups.items():
                if g.parent_group_id and g.parent_group_id in snap.groups:
                    parent = snap.groups[g.parent_group_id]
                    before_len = len(parent.members)
                    parent.members.update(g.members)
                    if len(parent.members) > before_len:
                        changed = True

        # Filter noise from program_courses if enabled
        if filter_noise:
            for pid in snap.program_courses:
                snap.program_courses[pid] = {
                    cid for cid in snap.program_courses[pid]
                    if not snap.courses.get(cid, CourseInfo(cid)).is_noise
                }

        # -- Prerequisite relations (ANF, mục 4.3) ------------------------
        # rel_PREREQUISITE.csv: source_id → target_id (source cần target)
        # Mỗi hàng = một lá COURSE trong clause riêng (AND phẳng từ canonical)
        # Gom các target cùng source thành một clause_id=1 (AND của OR đơn)
        _prereq_raw: Dict[str, List[str]] = defaultdict(list)
        for r in rows("rel_PREREQUISITE.csv"):
            h, k = r["source_id"], r["target_id"]
            snap.prereq[h].add(k)
            _prereq_raw[h].append(k)

        for h, ks in _prereq_raw.items():
            if h in snap.courses:
                # Tạo biểu thức AND phẳng (mỗi k là clause độc lập với 1 lá)
                clauses = []
                for idx, k in enumerate(ks, start=1):
                    clauses.append(PrereqClause(
                        clause_id=idx,
                        leaves=[PrereqLeaf(kind=LeafKind.COURSE, ref=k)]
                    ))
                snap.courses[h].prereq_clauses = clauses

        # -- LEARN_BEFORE: source_id → target_id (học target trước source) -
        for r in rows("rel_LEARN_BEFORE.csv"):
            h, k = r["source_id"], r["target_id"]
            snap.learn_before[h].add(k)

        # -- Careers & Skills ---------------------------------------------
        for r in rows("Occupation.csv"):
            uri = r["occupation_uri"]
            snap.careers[uri] = {
                "name_vi": r.get("job_title_vi") or r.get("preferred_label", ""),
                "name_en": r.get("preferred_label", ""),
                "description": r.get("description", ""),
            }

        for r in rows("Skill.csv"):
            uri = r["skill_uri"]
            snap.skills[uri] = {
                "label": r.get("preferred_label", ""),
                "skill_type": r.get("skill_type", ""),
            }

        # career → skill requirements
        for rel_file, level_name in [
            ("rel_REQUIRES_ESSENTIAL.csv", "essential"),
            ("rel_REQUIRES_OPTIONAL.csv", "optional"),
        ]:
            for r in rows(rel_file):
                occ, skill = r["source_id"], r["target_id"]
                snap.career_skills[occ][skill] = {
                    "level": level_name,
                    "skill_type": snap.skills.get(skill, {}).get("skill_type", ""),
                }

        # -- Course → Skill edges (observed + predicted) ------------------
        _prior_logit_diff = (
            math.log(pi_true / (1 - pi_true)) - math.log(pi_train / (1 - pi_train))
            if (0 < pi_true < 1 and 0 < pi_train < 1) else 0.0
        )

        for rel in CS_REL_TYPES:
            for r in rows(f"rel_{rel}.csv"):
                cid = r["source_id"]
                skill = r["target_id"]
                if cid not in snap.courses:
                    continue
                is_predicted = str(r.get("predicted", "")).strip().lower() == "true"

                if is_predicted:
                    if not use_predicted:
                        continue
                    raw = _f(r.get("prediction_score") or r.get("confidence"), 0.0)
                    # prior-correction logit
                    corr_logit = raw + _prior_logit_diff
                    try:
                        p = 1.0 / (1.0 + math.exp(-corr_logit))
                    except OverflowError:
                        p = 0.0 if corr_logit < 0 else 1.0
                    if p < tau_edge:
                        continue
                    edge = SkillEdge(skill_uri=skill, rel=rel, p=min(p, 1.0),
                                     provenance=Provenance.predicted)
                else:
                    # Observed: validation_confidence là ước lượng độ chính xác
                    conf = _f(r.get("validation_confidence") or r.get("confidence"), 1.0)
                    conf = min(max(conf, 0.0), 1.0)
                    prov_str = (r.get("provenance") or "extracted").lower()
                    try:
                        prov = Provenance(prov_str)
                    except ValueError:
                        prov = Provenance.extracted
                    edge = SkillEdge(skill_uri=skill, rel=rel, p=conf, provenance=prov)

                snap.courses[cid].skill_edges.append(edge)

        # -- Integrity check (B0) -----------------------------------------
        snap._integrity_check()

        # -- KG version (SHA-256) -----------------------------------------
        snap.kg_version = _hash_files(used_files)
        return snap

    # ------------------------------------------------------------------
    # Integrity (B0)
    # ------------------------------------------------------------------
    def _integrity_check(self) -> None:
        """B0: kiểm tra cơ bản; thêm warnings thay vì raise để linh hoạt."""
        # Chu trình tiên quyết
        try:
            _topo_sort(self.prereq)
        except ValueError as e:
            self.warnings.append(f"[B0-H11] Chu trình tiên quyết: {e}")

        # Môn không thuộc nhóm nào
        all_in_groups: Set[str] = set()
        for g in self.groups.values():
            all_in_groups |= g.members
        for cid in self.courses:
            if cid not in all_in_groups:
                self.warnings.append(f"[B0] Môn {cid} không thuộc nhóm nào")

        # Không có cạnh kỹ năng predicted
        has_pred = any(
            e.provenance == Provenance.predicted
            for c in self.courses.values()
            for e in c.skill_edges
        )
        if not has_pred:
            self.warnings.append("[B0] Không có cạnh kỹ năng dự đoán (CompGCN). "
                                  "Kiểm tra predicted_tau hoặc use_predicted.")

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def course_name(self, course_id: str) -> str:
        c = self.courses.get(course_id)
        return c.name_vi if c else course_id

    def career_name(self, occ_uri: str) -> str:
        return self.careers.get(occ_uri, {}).get("name_vi") or occ_uri.rsplit("/", 1)[-1]

    def prereq_satisfied(
        self,
        course_id: str,
        done: Set[str],
        in_progress: Set[str],
        earned_credits: float = 0.0,
        gpa: float = 0.0,
        count_ip: bool = True,
    ) -> Tuple[bool, List[str]]:
        """Đánh giá biểu thức tiên quyết ANF (mục 4.3).

        Returns:
            (ok, missing_leaves): ok=True nếu thỏa; missing_leaves là danh sách
            mô tả các lá chưa thỏa (để báo cáo).
        """
        c = self.courses.get(course_id)
        if c is None or not c.prereq_clauses:
            return True, []
        have = done | (in_progress if count_ip else set())
        missing: List[str] = []
        for clause in c.prereq_clauses:
            # Clause thỏa khi ≥ 1 lá thỏa
            satisfied_any = False
            clause_miss: List[str] = []
            for leaf in clause.leaves:
                if leaf.kind == LeafKind.COURSE:
                    if leaf.ref in have:
                        satisfied_any = True
                        break
                    clause_miss.append(f"COURSE:{leaf.ref}")
                elif leaf.kind == LeafKind.CREDITS:
                    if earned_credits >= leaf.value:
                        satisfied_any = True
                        break
                    clause_miss.append(f"CREDITS≥{leaf.value}(có={earned_credits:.0f})")
                elif leaf.kind == LeafKind.GPA:
                    if gpa >= leaf.value:
                        satisfied_any = True
                        break
                    clause_miss.append(f"GPA≥{leaf.value}(có={gpa:.2f})")
            if not satisfied_any:
                missing.extend(clause_miss)
        return len(missing) == 0, missing

    def all_prereq_ancestors(self, course_id: str) -> Set[str]:
        """Mọi tiên quyết bắc cầu (không giới hạn độ sâu)."""
        seen: Set[str] = set()
        stack = [course_id]
        while stack:
            for k in self.prereq.get(stack.pop(), ()):
                if k not in seen:
                    seen.add(k)
                    stack.append(k)
        return seen

    def topological_order(self) -> List[str]:
        """Thứ tự topo của DAG tiên quyết (từ gốc đến lá)."""
        return _topo_sort(self.prereq, nodes=list(self.courses))

    # ------------------------------------------------------------------
    # Skill weight matrices (mục 7.1)
    # ------------------------------------------------------------------
    def course_skill_supply(
        self, edge_type_weights: Dict[str, float]
    ) -> Dict[str, Dict[str, float]]:
        """a(c, s) = max_r  d_r · p_r(c, s).

        Returns dict: course_id → {skill_uri → float ∈ [0,1]}.
        """
        result: Dict[str, Dict[str, float]] = defaultdict(dict)
        for cid, c in self.courses.items():
            for e in c.skill_edges:
                d = edge_type_weights.get(e.rel, 0.0)
                val = d * e.p
                if val > result[cid].get(e.skill_uri, 0.0):
                    result[cid][e.skill_uri] = val
        return dict(result)

    def career_skill_demand(
        self,
        occ_uri: str,
        level_weights: Dict[str, float],
        use_idf: bool = False,
    ) -> Dict[str, float]:
        """w_t(s): trọng số kỹ năng nghề.

        Nếu use_idf=True, nhân thêm IDF để giảm thiên vị hub skill (mục 10.1).
        """
        req = self.career_skills.get(occ_uri, {})
        idf_map = self._skill_idf() if use_idf else {}
        out: Dict[str, float] = {}
        for s, info in req.items():
            w = level_weights.get(info["level"], 0.5)
            if use_idf and s in idf_map:
                w *= idf_map[s]
            out[s] = w
        return out

    def _skill_idf(self) -> Dict[str, float]:
        """IDF cho kỹ năng dựa trên số nghề yêu cầu kỹ năng đó."""
        if not hasattr(self, "_idf_cache"):
            df: Dict[str, int] = defaultdict(int)
            for req in self.career_skills.values():
                for s in req:
                    df[s] += 1
            n = max(len(self.career_skills), 1)
            self._idf_cache = {s: math.log((n + 1) / (d + 1)) + 1 for s, d in df.items()}
        return self._idf_cache  # type: ignore[return-value]


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
def _f(v, default: float = 0.0) -> float:
    try:
        return float(v)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default


def _i(v) -> Optional[int]:
    try:
        return int(float(v))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


def _hash_files(paths: List[str]) -> str:
    h = hashlib.sha256()
    for p in sorted(paths):
        h.update(os.path.basename(p).encode())
        with open(p, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
    return "kg-" + h.hexdigest()[:12]


def _topo_sort(
    prereq: Dict[str, Set[str]],
    nodes: Optional[List[str]] = None,
) -> List[str]:
    """Kahn's algorithm; raise ValueError nếu có chu trình."""
    all_nodes: Set[str] = set()
    if nodes:
        all_nodes.update(nodes)
    for h, ks in prereq.items():
        all_nodes.add(h)
        all_nodes.update(ks)
    in_deg: Dict[str, int] = {n: 0 for n in all_nodes}
    # cạnh topo: k → h (k phải trước h)
    adj: Dict[str, List[str]] = defaultdict(list)
    for h, ks in prereq.items():
        for k in ks:
            adj[k].append(h)
            in_deg[h] = in_deg.get(h, 0) + 1
            # Đảm bảo k có entry
            in_deg.setdefault(k, 0)
    queue = [n for n, d in in_deg.items() if d == 0]
    order: List[str] = []
    while queue:
        n = queue.pop()
        order.append(n)
        for m in adj[n]:
            in_deg[m] -= 1
            if in_deg[m] == 0:
                queue.append(m)
    if len(order) != len(all_nodes):
        cycle_nodes = [n for n in all_nodes if n not in set(order)]
        raise ValueError(f"Chu trình tiên quyết: {cycle_nodes[:5]}")
    return order
