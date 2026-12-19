"""S1 — KG snapshot (Mục 5.4).

Hai chế độ:
  * `KGSnapshot.from_csv(dir)`  : đọc bản export có version (mặc định, kết quả lặp lại được).
  * `KGSnapshot.from_neo4j(...)`: truy vấn trực tiếp Neo4j (dùng cho ứng dụng).

Quy ước chiều cạnh (đã kiểm tra trên dữ liệu export):
  (h)-[:TIEN_QUYET]->(k)  nghĩa là  h CẦN k  (ví dụ BS6042 Xác suất thống kê -> BS6038 Giải tích)
  (h)-[:HOC_TRUOC]->(k)   nghĩa là  nên học k trước h
"""
from __future__ import annotations

import csv
import hashlib
import os
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Set, Tuple

CS_REL_TYPES = ("TEACHES_SKILL", "TEACHES_KNOWLEDGE", "SUPPORTS_SKILL", "SUPPORTS_KNOWLEDGE")
DEFAULT_KG_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "internal_neo4j_data"))


@dataclass
class SkillEdge:
    skill: str
    rel: str
    confidence: float = 1.0
    provenance: str = "observed"  # observed | predicted


@dataclass
class KGSnapshot:
    courses: Dict[str, dict] = field(default_factory=dict)
    groups: Dict[str, dict] = field(default_factory=dict)
    course_groups: Dict[str, List[str]] = field(default_factory=lambda: defaultdict(list))
    program_courses: Dict[str, Set[str]] = field(default_factory=lambda: defaultdict(set))
    programs: Dict[str, str] = field(default_factory=dict)
    prereq: Dict[str, Set[str]] = field(default_factory=lambda: defaultdict(set))      # h -> {k} h cần k
    hoc_truoc: Dict[str, Set[str]] = field(default_factory=lambda: defaultdict(set))   # h -> {k} nên học k trước
    coreq: Dict[str, Set[str]] = field(default_factory=lambda: defaultdict(set))       # SONG_HANH (đối xứng)
    equivalent: Dict[str, Set[str]] = field(default_factory=lambda: defaultdict(set))  # TUONG_DUONG (đối xứng)
    course_skills: Dict[str, List[SkillEdge]] = field(default_factory=lambda: defaultdict(list))
    career_skills: Dict[str, Dict[str, dict]] = field(default_factory=lambda: defaultdict(dict))
    careers: Dict[str, dict] = field(default_factory=dict)
    skills: Dict[str, dict] = field(default_factory=dict)
    kg_version: str = ""
    source: str = ""
    warnings: List[str] = field(default_factory=list)

    # ------------------------------------------------------------------ loaders
    @classmethod
    def from_csv(cls, kg_dir: str = DEFAULT_KG_DIR, predicted_tau: float = 0.7,
                 use_predicted: bool = True) -> "KGSnapshot":
        snap = cls(source=f"csv:{kg_dir}")
        used_files: List[str] = []

        def rows(name: str) -> Iterable[dict]:
            path = os.path.join(kg_dir, name)
            if not os.path.exists(path):
                return []
            used_files.append(path)
            with open(path, "r", encoding="utf-8-sig", newline="") as f:
                return list(csv.DictReader(f))

        for r in rows("ChuongTrinhDaoTao.csv"):
            snap.programs[r["ma_ctdt"]] = r.get("ten_ctdt", "")
        for r in rows("HocPhan.csv"):
            snap.courses[r["ma_hoc_phan"]] = {
                "ma_hoc_phan": r["ma_hoc_phan"],
                "ten": r.get("ten_vi", ""),
                "ten_en": r.get("ten_en", ""),
                "mo_ta": r.get("mo_ta_tom_tat_vi", "") or r.get("mo_ta_tom_tat_en", ""),
                "tin_chi": _to_float(r.get("so_tin_chi_tong")),
                "hoc_ky_goi_y": _to_int(r.get("hoc_ky_goi_y")),
                "loai": (r.get("loai_hoc_phan") or "").lower(),
            }
        for r in rows("NhomHocPhan.csv"):
            snap.groups[r["group_id"]] = {
                "ten": r.get("ten_nhom_vi", ""),
                "loai": r.get("loai_nhom", ""),
                "tin_chi_yeu_cau": _to_float(r.get("tin_chi_yeu_cau")),
                "parent": r.get("parent_group_id", ""),
                "ma_ctdt": r.get("ma_ctdt", ""),
            }
        for r in rows("rel_BELONGS_TO.csv"):
            snap.course_groups[r["source_id"]].append(r["target_id"])
        for r in rows("rel_HAS_COURSE.csv"):
            snap.program_courses[r["source_id"]].add(r["target_id"])
        for r in rows("rel_TIEN_QUYET.csv"):
            snap.prereq[r["source_id"]].add(r["target_id"])
        for r in rows("rel_HOC_TRUOC.csv"):
            snap.hoc_truoc[r["source_id"]].add(r["target_id"])
        for r in rows("rel_SONG_HANH.csv"):
            snap.coreq[r["source_id"]].add(r["target_id"])
            snap.coreq[r["target_id"]].add(r["source_id"])
        for r in rows("rel_TUONG_DUONG.csv"):
            snap.equivalent[r["source_id"]].add(r["target_id"])
            snap.equivalent[r["target_id"]].add(r["source_id"])

        for rel in CS_REL_TYPES:
            for r in rows(f"rel_{rel}.csv"):
                is_predicted = str(r.get("predicted", "")).strip().lower() == "true"
                
                if is_predicted:
                    if not use_predicted:
                        continue
                    # The score from Neo4j is a logit, we apply sigmoid
                    raw_score = _to_float(r.get("prediction_score") or r.get("confidence"), 0.0)
                    import math
                    try:
                        prob = 1 / (1 + math.exp(-raw_score))
                    except OverflowError:
                        prob = 0.0 if raw_score < 0 else 1.0
                    
                    if prob >= predicted_tau:
                        snap.course_skills[r["source_id"]].append(
                            SkillEdge(r["target_id"], rel, prob, "predicted")
                        )
                else:
                    conf = _to_float(r.get("validation_confidence") or r.get("confidence"), 1.0)
                    snap.course_skills[r["source_id"]].append(
                        SkillEdge(r["target_id"], rel, conf, r.get("provenance") or "observed")
                    )

        for r in rows("rel_REQUIRES_SKILL.csv"):
            snap.career_skills[r["source_id"]][r["target_id"]] = {
                "level": (r.get("relationType") or "essential").lower(),
                "skill_type": (r.get("skillType") or "").lower(),
            }
        for r in rows("NgheNghiepESCO.csv"):
            snap.careers[r["occupation_uri"]] = {
                "name_vi": r.get("job_title_vi") or r.get("preferred_label", ""),
                "name_en": r.get("preferred_label", ""),
                "description": r.get("description", ""),
            }
        for r in rows("KyNangESCO.csv"):
            snap.skills[r["skill_uri"]] = {"label": r.get("preferred_label", ""),
                                           "skill_type": r.get("skill_type", "")}

        snap.kg_version = _hash_files(used_files)
        snap._check()
        return snap

    @classmethod
    def from_neo4j(cls, uri: str, user: str, password: str, **kw) -> "KGSnapshot":  # pragma: no cover
        """Chế độ ứng dụng: export Neo4j -> CSV tạm rồi dùng `from_csv` để có cùng logic và version.

        Dùng lại script `legacy/supply_demand/neo4j_fetcher.py` (cập nhật EXPORT_DIR) hoặc
        các truy vấn Q1–Q3 trong Mục 5.4 của tài liệu kiến trúc.
        """
        raise NotImplementedError(
            "Chạy neo4j_fetcher để cập nhật final_kg_export_data rồi gọi KGSnapshot.from_csv()."
        )

    # ------------------------------------------------------------------ helpers
    def _check(self) -> None:
        for name, rel in (("SONG_HANH", self.coreq), ("TUONG_DUONG", self.equivalent)):
            if not rel:
                self.warnings.append(f"KG không có quan hệ {name}; bỏ qua quy tắc tương ứng.")
        if not any(e.provenance == "predicted" for es in self.course_skills.values() for e in es):
            self.warnings.append("KG không có cạnh dự đoán (rel_PREDICTED_SKILL) từ Module 1.")
            
        groups_with_courses = {g_id for groups in self.course_groups.values() for g_id in groups}
        for g_id, g in self.groups.items():
            if g.get("tin_chi_yeu_cau", 0) > 0 and g_id not in groups_with_courses:
                self.warnings.append(f"Nhóm {g_id}: thiếu liên kết cho {g['tin_chi_yeu_cau']} tín chỉ")

    def career_name(self, career: str) -> str:
        return self.careers.get(career, {}).get("name_vi") or career.rsplit("/", 1)[-1]

    def course_name(self, code: str) -> str:
        return self.courses.get(code, {}).get("ten", "")

    def prereq_closure(self, course: str, satisfied: Set[str], max_depth: int = 2
                       ) -> Tuple[List[Tuple[str, int]], bool]:
        """Bao đóng bắc cầu TIEN_QUYET chưa thỏa của `course`.

        Returns:
            ([(mã, độ sâu)], truncated) — truncated=True nếu chuỗi sâu hơn `max_depth`.
        """
        out: Dict[str, int] = {}
        truncated = False
        frontier = [(course, 0)]
        while frontier:
            node, d = frontier.pop()
            for p in self.prereq.get(node, ()):
                if p in satisfied:
                    continue
                if d + 1 > max_depth:
                    truncated = True
                    continue
                if p not in out or out[p] < d + 1:
                    out[p] = d + 1
                    frontier.append((p, d + 1))
        return sorted(out.items(), key=lambda x: (-x[1], x[0])), truncated

    def all_prereq_ancestors(self, course: str) -> Set[str]:
        """Mọi môn tiên quyết bắc cầu (không giới hạn độ sâu, không trừ đã học)."""
        seen: Set[str] = set()
        stack = [course]
        while stack:
            for p in self.prereq.get(stack.pop(), ()):
                if p not in seen:
                    seen.add(p)
                    stack.append(p)
        return seen

    # ------------------------------------------------------------------ weights
    def course_skill_weights(self, edge_type_weights: Dict[str, float]) -> Dict[str, Dict[str, float]]:
        """a_j(s) = max_r  β_r · conf_r(j, s)."""
        a: Dict[str, Dict[str, float]] = defaultdict(dict)
        for c, edges in self.course_skills.items():
            for e in edges:
                w = edge_type_weights.get(e.rel, 0.0) * e.confidence
                if w > a[c].get(e.skill, 0.0):
                    a[c][e.skill] = w
        return dict(a)

    def career_skill_weights(self, career: str, level_weights: Dict[str, float],
                             use_idf: bool = False, use_skill_type_factor: bool = False) -> Dict[str, float]:
        """w_c(s): essential = 1, optional = 0.5 (tùy chọn nhân IDF / hệ số skill-type làm ablation)."""
        req = self.career_skills.get(career, {})
        idf = self._skill_idf() if use_idf else {}
        out = {}
        for s, info in req.items():
            w = level_weights.get(info["level"], 0.5)
            if use_skill_type_factor and info["skill_type"] and info["skill_type"] != "skill/competence":
                w *= 0.7
            if use_idf:
                w *= idf.get(s, 1.0)
            out[s] = w
        return out

    def _skill_idf(self) -> Dict[str, float]:
        if not hasattr(self, "_idf_cache"):
            import math
            df: Dict[str, int] = defaultdict(int)
            for req in self.career_skills.values():
                for s in req:
                    df[s] += 1
            n = len(self.career_skills)
            self._idf_cache = {s: math.log((n + 1) / (d + 1)) + 1 for s, d in df.items()}
        return self._idf_cache

    def check_student_coverage(self, codes: Iterable[str]) -> List[str]:
        """Mã HP của sinh viên không nối được vào KG (Rủi ro Mục 10)."""
        return sorted(c for c in codes if c not in self.courses)


def _to_float(v, default: float = 0.0) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _to_int(v) -> Optional[int]:
    try:
        return int(float(v))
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
