"""eligibility.py — B3: Lọc pool và áp dụng ràng buộc cứng H1–H4, H12.

Tầng này quyết định:
  * eligible: tập môn thỏa mọi ràng buộc cứng → đưa vào optimizer
  * blocked:  tập môn không thể học kỳ τ kèm lý do chi tiết

Ràng buộc cứng kiểm tra:
  H1 — Pool: thuộc CTĐT, chưa đạt, chưa đang học, không tương đương môn đã học
  H2 — Tiên quyết: Φ_c thỏa (ANF)
  H3 — Song hành cứng: môn song hành phải đã học hoặc cùng được chọn
       → tầng này chỉ ghi nhận; ràng buộc trong optimizer
  H4 — Mở môn: offered(c, τ) — dùng suggested_semester làm proxy
  H12 — Cố vấn: banned → x_c = 0; pinned không bị chặn

Bộ lọc nhiễu (yêu cầu thiết kế: "ko lưu ý tập các học lọc nhiễu giống"):
  Loại môn có kỹ năng quá giống nhau (cosine similarity > threshold) để không phân tán
  kết quả và tránh gợi ý các môn trùng lặp về nội dung.
"""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Set, Tuple

from .contracts import StudentState, RequirementState
from .snapshot import KGSnapshot


# ---------------------------------------------------------------------------
# Kết quả B3
# ---------------------------------------------------------------------------
class EligibilityResult:
    def __init__(self) -> None:
        self.eligible: Set[str] = set()
        self.fallback_pool: Set[str] = set()  # Các môn thỏa H1-H4 nhưng bị loại bởi low_relevance/no_skill/dedup
        self.blocked: List[dict] = []  # [{course_id, reasons, missing_prereq}]
        self.excluded: List[dict] = []  # [{course_id, reason}]
        self.hard_excluded: Set[str] = set()


# ---------------------------------------------------------------------------
# Bộ lọc nhiễu kỹ năng tương đồng
# ---------------------------------------------------------------------------
class SkillDeduplicationFilter:
    """Lọc các môn có profile kỹ năng quá giống nhau.

    Giữ môn có gain cao nhất trong mỗi cụm tương đồng.
    Ngưỡng cosine similarity `sim_threshold` (mặc định 0.90).
    """

    def __init__(
        self,
        a: Dict[str, Dict[str, float]],
        sim_threshold: float = 0.90,
    ) -> None:
        self.a = a
        self.threshold = sim_threshold

    def filter(self, courses: Set[str], gain_scores: Dict[str, float]) -> Tuple[Set[str], List[str]]:
        """Trả về (kept, dedup_notes).

        Thuật toán: sắp xếp theo gain giảm dần, loại môn có cosine similarity
        với một môn đã giữ vượt ngưỡng.
        """
        ranked = sorted(courses, key=lambda c: -gain_scores.get(c, 0.0))
        kept: List[str] = []
        dedup_notes: List[str] = []
        for c in ranked:
            too_similar = False
            for k in kept:
                if self._cosine(c, k) >= self.threshold:
                    dedup_notes.append(
                        f"[Dedup] {c} bị lọc vì skill-similarity={self._cosine(c, k):.2f} "
                        f"với {k} (đã chọn, gain cao hơn)"
                    )
                    too_similar = True
                    break
            if not too_similar:
                kept.append(c)
        return set(kept), dedup_notes

    def _cosine(self, a: str, b: str) -> float:
        va = self.a.get(a, {})
        vb = self.a.get(b, {})
        if not va or not vb:
            return 0.0
        common = set(va) & set(vb)
        if not common:
            return 0.0
        dot = sum(va[s] * vb[s] for s in common)
        na = math.sqrt(sum(v * v for v in va.values()))
        nb = math.sqrt(sum(v * v for v in vb.values()))
        return dot / (na * nb) if na * nb > 0 else 0.0


# ---------------------------------------------------------------------------
# Hard exclusion rules (không bao giờ là môn mục tiêu)
# ---------------------------------------------------------------------------
_HARD_PREFIXES = ("FL", "SL", "LP", "AA", "DC", "PE")  # ngoại ngữ, giáo dục thể chất, chính trị, khởi nghiệp, quân sự
_SOFT_PREFIXES = ("BM",)                    # kinh tế/quản lý — giảm ngưỡng kỳ vọng


def _rule_class(course_id: str, group_ids: List[str]) -> str:
    """'hard' | 'soft' | '' theo prefix và nhóm."""
    for p in _HARD_PREFIXES:
        if course_id.startswith(p):
            return "hard"
    for gid in group_ids:
        if any(tag in gid for tag in ("TCKHXH", "TCKHTN", "TCGDTC", "TCNN")):
            return "hard"
    for p in _SOFT_PREFIXES:
        if course_id.startswith(p):
            return "soft"
    return ""


# ---------------------------------------------------------------------------
# Main B3
# ---------------------------------------------------------------------------
class EligibilityFilter:
    """B3: Kiểm tra H1–H4, H12 và lọc nhiễu."""

    def __init__(
        self,
        snap: KGSnapshot,
        cfg: dict,
        a: Optional[Dict[str, Dict[str, float]]] = None,  # supply matrix từ B4
    ) -> None:
        self.snap = snap
        self.cfg = cfg
        self.a = a or {}
        self.epsilon: float = float(cfg.get("epsilon", 0.01))
        self.soft_epsilon: float = float(cfg.get("soft_epsilon", 0.04))
        self.use_dedup: bool = bool(cfg.get("use_skill_dedup", True))
        self.sim_threshold: float = float(cfg.get("skill_sim_threshold", 0.90))
        self._dedup = SkillDeduplicationFilter(self.a, self.sim_threshold)

    def run(
        self,
        state: StudentState,
        req: RequirementState,
        career_uri: str,
        w_t: Dict[str, float],
    ) -> EligibilityResult:
        """Chạy toàn bộ B3.

        Args:
            state:      StudentState (B1)
            req:        RequirementState (B2)
            career_uri: URI nghề mục tiêu
            w_t:        trọng số kỹ năng nghề (dùng để tính relevance cho soft filter)

        Returns:
            EligibilityResult với .eligible và .blocked
        """
        result = EligibilityResult()
        snap = self.snap
        done = state.done
        ip = state.in_progress
        tau = state.current_semester

        # Pool ban đầu: môn thuộc chương trình
        program_courses = snap.program_courses.get(state.program_id, set())

        # Môn tương đương đã học/đang học
        equiv_taken: Set[str] = set()
        for c in state.taken:
            equiv_taken |= snap.equivalent.get(c, set())

        # Duyệt từng môn
        for c in sorted(program_courses):
            reasons: List[str] = []
            miss_prereq: List[str] = []

            # H1a: đã đạt
            if c in done:
                result.excluded.append({"course_id": c, "reason": "completed"})
                continue
            # H1b: đang học
            if c in ip:
                result.excluded.append({"course_id": c, "reason": "in_progress"})
                continue
            # H1c: tương đương môn đã học
            if c in equiv_taken:
                result.excluded.append({"course_id": c, "reason": "equivalent"})
                continue
            # H12: banned
            if c in state.banned:
                reasons.append("banned_by_advisor")

            # Hard rule exclusion (không bao giờ là mục tiêu)
            g_ids = [gid for gid in snap.groups if c in snap.groups[gid].members]
            rule = _rule_class(c, g_ids)
            if rule == "hard":
                result.hard_excluded.add(c)
                result.excluded.append({"course_id": c, "reason": "rule_hard"})
                continue

            # H4: mở môn (dùng suggested_semester làm proxy)
            ci = snap.courses.get(c)
            if ci and ci.suggested_semester:
                # Môn chỉ mở ở kỳ chẵn/lẻ (proxy đơn giản: mod 2)
                if not _offered(ci.suggested_semester, tau):
                    reasons.append(f"not_offered_this_term(suggested={ci.suggested_semester})")

            # H2: Tiên quyết ANF
            ok, missing = snap.prereq_satisfied(c, done, ip, state.earned_credits, state.gpa)
            if not ok:
                reasons.append("prereq_not_satisfied")
                miss_prereq.extend(missing)

            if reasons:
                result.blocked.append({
                    "course_id": c,
                    "reasons": reasons,
                    "missing_prereq": miss_prereq,
                    "flags": ["depends_on_in_progress"] if _has_ip_prereq(snap, c, ip) else [],
                })
            else:
                # Soft rule: thêm nhưng với ngưỡng cao hơn
                result.eligible.add(c)

        # Lọc nhiễu: môn không có cạnh kỹ năng liên quan (no_skill_edges)
        must_courses = req.must_courses if req else set()
        for c in list(result.eligible):
            if c in must_courses:
                # Môn bắt buộc phải học theo luật độ trễ không được phép bị loại bởi relevance
                continue
            if not self.a.get(c):
                result.eligible.discard(c)
                result.fallback_pool.add(c)
                result.excluded.append({"course_id": c, "reason": "no_skill_edges"})
                continue
            # Relevance filter: loại môn có relevance quá thấp
            rel = _relevance(c, self.a, w_t)
            rule = _rule_class(c, [
                gid for gid in snap.groups if c in snap.groups[gid].members
            ])
            threshold = self.soft_epsilon if rule == "soft" else self.epsilon
            if rel < threshold:
                result.eligible.discard(c)
                result.fallback_pool.add(c)
                result.excluded.append({"course_id": c, "reason": "low_relevance",
                                         "relevance": round(rel, 4)})

        # Skill deduplication filter (tránh phân tán kết quả)
        if self.use_dedup and len(result.eligible) > 1:
            # Tính gain đơn giản để seed dedup
            seed_gains = {c: _relevance(c, self.a, w_t) for c in result.eligible}
            # Ưu tiên tuyệt đối cho môn bắt buộc (không bị dedup loại bỏ)
            for c in must_courses:
                if c in seed_gains:
                    seed_gains[c] = 999.0
            kept, notes = self._dedup.filter(result.eligible, seed_gains)
            kept |= (result.eligible & must_courses)
            removed = result.eligible - kept
            for c in removed:
                result.fallback_pool.add(c)
                result.excluded.append({"course_id": c, "reason": "skill_dedup"})
            result.eligible = kept

        return result


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _offered(suggested_sem: Optional[int], tau: int) -> bool:
    """Môn được mở ở kỳ τ.

    Proxy:
    - Nếu suggested_sem <= tau: môn đã qua kỳ gợi ý hoặc đúng kỳ, luôn mở để học bù/học lại.
    - Nếu suggested_sem > tau: môn kỳ lẻ mở ở kỳ lẻ, kỳ chẵn mở ở kỳ chẵn.
    - Nếu suggested_semester chưa xác định rõ (None) → mặc định True.
    """
    if suggested_sem is None:
        return True
    if suggested_sem <= tau:
        return True
    return (suggested_sem % 2) == (tau % 2)


def _has_ip_prereq(snap: KGSnapshot, c: str, ip: Set[str]) -> bool:
    """True nếu bao đóng tiên quyết của c chứa môn đang học."""
    return bool(snap.all_prereq_ancestors(c) & ip)


def _relevance(c: str, a: Dict[str, Dict[str, float]], w_t: Dict[str, float]) -> float:
    """rel(c) = Σ_s w_t(s)·a(c,s) / Σ_s w_t(s)."""
    tot = sum(w_t.values())
    if tot <= 0:
        return 0.0
    a_c = a.get(c, {})
    return sum(w_t.get(s, 0.0) * v for s, v in a_c.items()) / tot
