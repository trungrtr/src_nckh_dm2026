"""
Top-K Roadmap Generator (Strategy-based)
=========================================
Thay vì dùng 1 thuật toán Backtracking DFS (chậm & khó đa dạng hóa),
ta chạy 3 lần Greedy Scheduling với 3 chiến lược sort khác nhau:

  Route 1: "Chuyên sâu nghề nghiệp" — Ưu tiên Tier + IWSPS score cao nhất trước
  Route 2: "Đúng tiến độ CTĐT"      — Ưu tiên học kỳ gợi ý (hoc_ky_goi_y)
  Route 3: "Cân bằng tải"           — Rải đều tín chỉ giữa các kỳ, ưu tiên IWSPS
"""

import networkx as nx
import copy
from typing import List, Dict, Set, Tuple, Callable
from .models import (
    ConstraintEdge, StudentProfile, HocPhan,
    PlacementDecision, SemesterWithContext, Tier, NhomHocPhan
)
from .evidence import generate_evidence, detect_pairings, generate_semester_theme
from .sequencing import resolve_song_hanh_placement


# ═══════════════════════════════════════════════════════════════════
# Bước 0: Trích tập môn hợp lệ (dùng chung cho cả 3 route)
# ═══════════════════════════════════════════════════════════════════
def _select_courses(
    G: nx.DiGraph,
    all_courses: Dict[str, HocPhan],
    student: StudentProfile,
    ctdt: Dict[str, NhomHocPhan],
) -> Set[str]:
    """Chọn tất cả môn bắt buộc + tự chọn tốt nhất theo Tier/Score, trả về set mã."""
    selected = set(student.hoc_phan_da_hoc)
    group_tc = {k: 0.0 for k in ctdt}

    def _add(nhom_id, credits):
        c = nhom_id
        while c in ctdt:
            group_tc[c] += credits
            p = ctdt[c].parent_group_id
            c = p if p and p != c else None

    for ma in selected:
        if ma in all_courses:
            _add(all_courses[ma].ma_nhom, all_courses[ma].so_tin_chi)

    nodes = list(G.nodes())

    # 1. Bắt buộc
    for m in nodes:
        if all_courses[m].loai_hoc_phan == "bat_buoc" and m not in selected:
            _add(all_courses[m].ma_nhom, all_courses[m].so_tin_chi)
            selected.add(m)

    # 2. Kéo thêm tiên quyết bị thiếu của các môn cốt lõi
    changed = True
    while changed:
        changed = False
        for m in list(selected):
            if m in all_courses:
                for pre in all_courses[m].tien_quyet:
                    if pre not in selected and pre in all_courses:
                        selected.add(pre)
                        _add(all_courses[pre].ma_nhom, all_courses[pre].so_tin_chi)
                        changed = True

    # 3. Tự chọn (Knapsack tham lam)
    tu_chon = [m for m in nodes if all_courses[m].loai_hoc_phan == "tu_chon"]
    tier_p = {Tier.ANCHOR: 6, Tier.PILLAR: 5, Tier.SUPPORTER: 4,
              Tier.MANDATORY: 3, Tier.ELECTIVE: 2, Tier.GENERAL: 1}
    tu_chon.sort(
        key=lambda m: (tier_p.get(all_courses[m].tier, 0), all_courses[m].final_score),
        reverse=True,
    )
    for m in tu_chon:
        if m in selected:
            continue
        nhom = all_courses[m].ma_nhom
        if not nhom or nhom not in ctdt:
            continue
        will_exceed = False
        c = nhom
        while c in ctdt:
            # So sánh float cần cẩn thận sai số, dùng round(..., 2)
            if round(group_tc[c] + all_courses[m].so_tin_chi, 2) > round(ctdt[c].tin_chi_yeu_cau, 2):
                will_exceed = True
                break
            p = ctdt[c].parent_group_id
            c = p if p and p != c else None

        if will_exceed:
            continue

        # Ràng buộc Mutex: Chỉ chọn 1 hướng chuyên ngành/ngoại ngữ nếu chúng loại trừ nhau
        conflict = False
        pid = ctdt[nhom].parent_group_id
        if pid:
            # Nếu tổng tín chỉ yêu cầu của các nhóm con lớn hơn của nhóm cha, nghĩa là phải chọn 1 trong các nhóm con
            children = [sib for sib in ctdt if ctdt[sib].parent_group_id == pid]
            sum_req = sum(ctdt[sib].tin_chi_yeu_cau for sib in children)
            if round(sum_req, 2) > round(ctdt[pid].tin_chi_yeu_cau, 2):
                # Nếu nhóm này chưa được chọn khóa nào, nhưng đã có nhóm anh em (tự chọn) được chọn -> Xung đột
                if group_tc[nhom] == 0:
                    for sib in children:
                        if sib != nhom and ctdt[sib].loai_nhom == "TU_CHON" and group_tc[sib] > 0:
                            conflict = True
                            break
                            
        if conflict:
            continue
        _add(nhom, all_courses[m].so_tin_chi)
        selected.add(m)

    return selected


# ═══════════════════════════════════════════════════════════════════
# 3 Chiến lược sort khác nhau
# ═══════════════════════════════════════════════════════════════════
TIER_PRIORITY = {
    Tier.ANCHOR: 6, Tier.PILLAR: 5, Tier.SUPPORTER: 4,
    Tier.MANDATORY: 3, Tier.ELECTIVE: 2, Tier.GENERAL: 1,
}


def _strategy_career_first(available: List[str], all_courses: Dict[str, HocPhan], sem: int, cp_depth: Dict[str, int], max_sem: int):
    """
    Route 1: Chuyên sâu nghề nghiệp (Re-architected)
    - Foundation First: Ưu tiên môn nền tảng/bổ trợ (Pillar, Supporter) trước các môn Core (Anchor).
    - Respect curriculum order: Kết hợp hoc_ky_goi_y để đảm bảo kiến thức học đúng trình tự nền tảng.
    """
    tier_weight = {
        Tier.PILLAR: 6,      # Bệ đỡ bắt buộc lên ưu tiên cao nhất
        Tier.SUPPORTER: 5,   # Kỹ năng nền tảng lên thứ 2
        Tier.ANCHOR: 4,      # Môn Core hạ xuống thứ 3 để học sau khi có nền tảng
        Tier.MANDATORY: 3,
        Tier.ELECTIVE: 2,
        Tier.GENERAL: 1,
    }
    
    def sort_key(m):
        c = all_courses.get(m)
        if not c: return (0, 0, 0, 0)
        
        tier_score = tier_weight.get(c.tier, 0)
        
        is_qs = (c.ma_hoc_phan.startswith("DC")
                 or "quân sự" in c.ten_hoc_phan.lower()
                 or "quốc phòng" in c.ten_hoc_phan.lower()
                 or "chiến thuật" in c.ten_hoc_phan.lower())
                 
        if is_qs:
            tier_score += 10 # Ép các môn quân sự lên đầu để được xếp trọn vẹn trong cùng 1 kỳ (không bị tách)
            
        # Môn bắt buộc chuyên ngành (MANDATORY) cần được ưu tiên xếp đúng kỳ để không bị dồn ứ.
        # Nâng tier_score của nó lên để có thể cạnh tranh sòng phẳng với các môn Pillar/Supporter/Anchor.
        elif c.tier == Tier.MANDATORY:
            tier_score += 1.5
            
        # Tính độ trễ của critical path (longest path tới đích)
        slack = (max_sem - sem + 1) - cp_depth.get(c.ma_hoc_phan, 1)
        is_critical = (slack <= 0)
        if is_critical:
            tier_score += 100 # Tuyệt đối ưu tiên các môn Critical Path để không bị trễ tốt nghiệp
            
        # future_penalty: Trừ điểm rất nặng nếu học kỳ gợi ý > current_sem (ngăn không cho môn tương lai bị kéo về sớm)
        future_penalty = -max(0, c.hoc_ky_goi_y - sem)
        
        # overdue_bonus: Thưởng điểm nếu môn bị trễ hạn (hoc_ky_goi_y < sem) để môn sớm được học
        overdue_bonus = max(0, sem - c.hoc_ky_goi_y)
        
        # Môn Đại cương (GENERAL) có tier_score thấp, dễ bị đẩy dồn về kỳ 8. 
        # Ta cộng thẳng overdue_bonus vào tier_score để tạo "cơ chế ép buộc", giúp Đại cương chen ngang được môn Core nếu nó bị trễ quá lâu.
        tier_score += overdue_bonus * 1.5
        
        return (future_penalty, tier_score, c.final_score)
        
    available.sort(key=sort_key, reverse=True)


def _strategy_ctdt_order(available: List[str], all_courses: Dict[str, HocPhan], sem: int, cp_depth: Dict[str, int], max_sem: int):
    """Route 2: Đúng tiến độ CTĐT — theo hoc_ky_goi_y."""
    def ctdt_sort_key(m):
        slack = (max_sem - sem + 1) - cp_depth.get(m, 1)
        is_critical = (slack <= 0)
        return (
            0 if is_critical else 1, # Critical lên đầu
            all_courses[m].hoc_ky_goi_y,
            -all_courses[m].final_score,
        )
    available.sort(key=ctdt_sort_key)


def _strategy_balanced(available: List[str], all_courses: Dict[str, HocPhan], sem: int, cp_depth: Dict[str, int], max_sem: int):
    """Route 3: Cân bằng — Dàn đều chuyên ngành + đại cương."""
    # Lọc critical courses lên đầu
    criticals = [m for m in available if ((max_sem - sem + 1) - cp_depth.get(m, 1)) <= 0]
    non_criticals = [m for m in available if m not in criticals]
    
    # Chia 2 nhóm cho non_criticals: chuyên ngành vs đại cương/thể chất/ngoại ngữ
    # BS (Giải tích, XSTK...) giờ được coi là chuyên ngành vì có embed support score
    chuyennganh = [m for m in non_criticals if not m.startswith(("PE", "FL", "DC", "LP"))]
    daicuong    = [m for m in non_criticals if m.startswith(("PE", "FL", "DC", "LP"))]
    
    criticals.sort(key=lambda m: all_courses[m].iwsps_score, reverse=True)
    chuyennganh.sort(key=lambda m: all_courses[m].iwsps_score, reverse=True)
    daicuong.sort(key=lambda m: all_courses[m].hoc_ky_goi_y)
    
    # Interleave: 1 chuyên ngành, 1 đại cương, ...
    result = list(criticals)
    ci, di = 0, 0
    while ci < len(chuyennganh) or di < len(daicuong):
        if ci < len(chuyennganh):
            result.append(chuyennganh[ci]); ci += 1
        if di < len(daicuong):
            result.append(daicuong[di]); di += 1
    
    available.clear()
    available.extend(result)


STRATEGIES = [
    ("Chuyên sâu nghề nghiệp",   _strategy_career_first),
    ("Đúng tiến độ CTĐT",         _strategy_ctdt_order),
    ("Cân bằng tải",              _strategy_balanced),
]


# ═══════════════════════════════════════════════════════════════════
# Greedy Scheduling (chạy 1 lần cho 1 strategy)
# ═══════════════════════════════════════════════════════════════════
def _greedy_schedule(
    G: nx.DiGraph,
    all_courses: Dict[str, HocPhan],
    score_matrix: Dict[str, float],
    student: StudentProfile,
    kg_relations: Dict,
    tc_per_sem: int,
    sort_fn: Callable,
    strategy_label: str = "",
) -> List[PlacementDecision]:
    """
    Greedy bin-packing dựa trên Topological layers (Kahn's algorithm).
    Mỗi iteration:
      1) Lấy tất cả node có in_degree == 0
      2) Sort theo strategy
      3) Greedy fill vào học kỳ hiện tại (respect tc_per_sem + ràng buộc PE/FL/QS)
      4) Các môn không fit → để lại cho kỳ sau
    """
    G = G.copy()
    decisions: List[PlacementDecision] = []
    current_sem = student.hoc_ky_hien_tai

    max_sem = max((c.hoc_ky_goi_y for c in all_courses.values()), default=8)

    while len(G.nodes) > 0:
        # Tính Critical Path Depth MỖI KỲ (cập nhật sau khi xóa node)
        # cp_depth[n] = số học kỳ tối thiểu cần để hoàn thành nhánh từ n đến cuối
        cp_depth = {n: 1 for n in G.nodes()}
        for n in reversed(list(nx.topological_sort(G))):
            successors = list(G.successors(n))
            if successors:
                cp_depth[n] = 1 + max(cp_depth[succ] for succ in successors)
        available = [n for n in G.nodes if G.in_degree(n) == 0]
        if not available:
            # Cycle (should not happen after resolve_cycles, but safety net)
            available = list(G.nodes)

        sort_fn(available, all_courses, current_sem, cp_depth, max_sem)

        placed_this_sem = []
        tc_normal_used = 0
        tc_qs_used = 0
        sem_anchor_count = 0
        pe_count = 0
        fl_count = 0

        for ma in available:
            course = all_courses[ma]
            is_pe = ma.startswith("PE") or "thể chất" in course.ten_hoc_phan.lower()
            is_fl = ma.startswith("FL") or "tiếng" in course.ten_hoc_phan.lower()
            is_qs = (ma.startswith("DC")
                     or "quân sự" in course.ten_hoc_phan.lower()
                     or "quốc phòng" in course.ten_hoc_phan.lower()
                     or "chiến thuật" in course.ten_hoc_phan.lower())
            is_triet = ("triết" in course.ten_hoc_phan.lower() 
                        or "đảng" in course.ten_hoc_phan.lower() 
                        or "mác" in course.ten_hoc_phan.lower())
                     
            is_anchor = (course.tier == Tier.ANCHOR)
            
            # Luật cứng: Không xếp môn Core (Anchor) vào kỳ 1 và kỳ 2
            if is_anchor and current_sem < 3:
                continue
                
            # Luật mềm: Giới hạn tối đa 5 môn Core mỗi kỳ để tránh quá tải nhưng không chặn critical path
            if is_anchor and sem_anchor_count >= 5:
                continue

            is_critical = ((max_sem - current_sem + 1) - cp_depth.get(ma, 1)) <= 0

            if is_qs:
                pass # Môn quân sự được xếp riêng, không tính vào tín chỉ bình thường
            else:
                # Nếu kỳ này có học quân sự, giới hạn tín chỉ bình thường là 20. Nếu không thì dùng tc_per_sem (mặc định 22)
                limit = 20.0 if tc_qs_used > 0 else float(tc_per_sem)
                # Nếu môn đang ở trạng thái Critical, bắt buộc phải xếp (vượt tín chỉ cũng chịu)
                if not is_critical and tc_normal_used + course.so_tin_chi > limit:
                    continue

            if (is_qs or is_pe or is_fl or is_triet) and current_sem < course.hoc_ky_goi_y:
                continue
                
            # Các môn cốt lõi cuối khóa (Đồ án, Thực tập) phải học đúng học kỳ gợi ý (hoặc trễ hơn)
            is_capstone = "đồ án" in course.ten_hoc_phan.lower() or "thực tập" in course.ten_hoc_phan.lower()
            if is_capstone and current_sem < course.hoc_ky_goi_y:
                continue
                
            # Các môn bình thường khác không được học vượt quá 1 kỳ để cân bằng tải
            if not is_critical and current_sem < course.hoc_ky_goi_y - 1:
                continue
                
            # Giới hạn tiếng anh và thể chất: mỗi kỳ tối đa 1 môn
            if is_pe and pe_count >= 1:
                continue
            if is_fl and fl_count >= 1:
                continue

            placed_this_sem.append(ma)
            if is_qs:
                tc_qs_used += course.so_tin_chi
            else:
                tc_normal_used += course.so_tin_chi
            if is_anchor:
                sem_anchor_count += 1
            if is_pe:
                pe_count += 1
            if is_fl:
                fl_count += 1

        # Nếu không xếp được môn nào (deadlock) → ép lấy 1 môn đầu
        if not placed_this_sem and available:
            placed_this_sem = [available[0]]

        for ma in placed_this_sem:
            course = all_courses[ma]
            evidence = generate_evidence(ma, course, current_sem, score_matrix, kg_relations)
            decisions.append(PlacementDecision(
                ma_hoc_phan=ma,
                ten_hoc_phan=course.ten_hoc_phan,
                assigned_semester=current_sem,
                career_score=course.final_score,
                evidence=evidence,
            ))

        G.remove_nodes_from(placed_this_sem)
        
        # ══ HARD CAP: Không bao giờ tràn quá max_sem ══════════════
        # Nếu đã đến kỳ cuối (max_sem) mà vẫn còn môn → ép tất cả vào kỳ cuối
        if current_sem >= max_sem and len(G.nodes) > 0:
            remaining = list(nx.topological_sort(G))
            for ma in remaining:
                course = all_courses[ma]
                evidence = generate_evidence(ma, course, max_sem, score_matrix, kg_relations)
                decisions.append(PlacementDecision(
                    ma_hoc_phan=ma,
                    ten_hoc_phan=course.ten_hoc_phan,
                    assigned_semester=max_sem,
                    career_score=course.final_score,
                    evidence=evidence,
                ))
            G.remove_nodes_from(remaining)
        
        current_sem += 1

    # ── Post-processing: Cân bằng tải giữa các học kỳ ────────────
    decisions = _rebalance_load(decisions, all_courses, tc_per_sem, max_sem)
    
    return decisions


def _rebalance_load(
    decisions: List[PlacementDecision],
    all_courses: Dict[str, HocPhan],
    tc_per_sem: int,
    max_sem: int,
) -> List[PlacementDecision]:
    """
    Post-processing: Cân bằng tải giữa các học kỳ.
    
    Khi hard cap ép tất cả remaining courses vào kỳ cuối, kỳ cuối có thể
    bị quá tải (VD: HK8=23 tín) trong khi kỳ trước đó rất nhẹ (HK7=6 tín).
    
    Thuật toán:
      1. Duyệt từ kỳ cuối ngược lên
      2. Nếu kỳ đó quá tải (> tc_per_sem), tìm môn có thể kéo về kỳ trước
      3. Điều kiện kéo: tất cả prerequisite của môn đó đã hoàn thành ở kỳ trước đó
      4. Ưu tiên kéo môn có final_score thấp (ít quan trọng cho vị trí hiện tại)
    """
    # Group decisions by semester
    by_sem: Dict[int, List[PlacementDecision]] = {}
    for d in decisions:
        by_sem.setdefault(d.assigned_semester, []).append(d)
    
    def sem_tc(sem):
        return sum(all_courses[d.ma_hoc_phan].so_tin_chi for d in by_sem.get(sem, []))
    
    def earliest_for(d) -> int:
        """Kỳ sớm nhất có thể xếp môn này (sau tất cả prerequisite)."""
        course = all_courses[d.ma_hoc_phan]
        earliest = 1
        for prereq_ma in course.tien_quyet:
            for other in decisions:
                if other.ma_hoc_phan == prereq_ma:
                    earliest = max(earliest, other.assigned_semester + 1)
                    break
        # Giáo dục thể chất/ngoại ngữ/quân sự: tôn trọng hoc_ky_goi_y
        if d.ma_hoc_phan.startswith(("PE", "FL", "DC", "LP")):
            earliest = max(earliest, course.hoc_ky_goi_y)
        # Core Anchor: không xếp trước kỳ 3
        if course.is_core_anchor:
            earliest = max(earliest, 3)
        return earliest

    # Lặp từ kỳ cuối ngược lên, kéo môn từ kỳ quá tải về kỳ trước
    max_iterations = 50  # Safety net
    iteration = 0
    changed = True
    while changed and iteration < max_iterations:
        changed = False
        iteration += 1
        for sem in range(max_sem, 0, -1):
            if sem not in by_sem or sem_tc(sem) <= tc_per_sem:
                continue
            
            # Kỳ này quá tải → tìm môn kéo về sớm hơn
            candidates = sorted(
                by_sem[sem],
                key=lambda d: all_courses[d.ma_hoc_phan].final_score
            )
            
            for d in candidates:
                if sem_tc(sem) <= tc_per_sem:
                    break  # Đã đủ cân bằng
                
                e = earliest_for(d)
                if e >= sem:
                    continue  # Không thể kéo về sớm hơn
                
                course = all_courses[d.ma_hoc_phan]
                
                # Tìm kỳ target gần nhất (ngay trước sem) có đủ chỗ
                for target in range(sem - 1, e - 1, -1):
                    if sem_tc(target) + course.so_tin_chi <= tc_per_sem:
                        # Di chuyển!
                        d.assigned_semester = target
                        by_sem[sem].remove(d)
                        by_sem.setdefault(target, []).append(d)
                        changed = True
                        break
                
                if changed:
                    break  # Restart vòng lặp từ kỳ cuối
    
    return decisions


# ═══════════════════════════════════════════════════════════════════
# Entry-point: sinh Top-K roadmaps
# ═══════════════════════════════════════════════════════════════════
def generate_top_k_roadmaps(
    G_full: nx.DiGraph,
    all_courses: Dict[str, HocPhan],
    score_matrix: Dict[str, float],
    student: StudentProfile,
    constraint_edges: List[ConstraintEdge],
    kg_relations: Dict,
    ctdt: Dict[str, NhomHocPhan],
    tc_per_sem: int = 22,
    k: int = 3,
) -> List[Tuple[List[SemesterWithContext], str]]:

    # Bước 0: Chọn tập môn hợp lệ → subgraph
    selected = _select_courses(G_full, all_courses, student, ctdt)
    valid_nodes = selected.intersection(G_full.nodes())
    G_base = G_full.subgraph(valid_nodes).copy()

    final_roadmaps: List[Tuple[List[SemesterWithContext], str]] = []
    seen_fingerprints: Set[str] = set()

    for idx, (label, sort_fn) in enumerate(STRATEGIES[:k]):
        decisions = _greedy_schedule(
            G_base, all_courses, score_matrix,
            student, kg_relations, tc_per_sem, sort_fn,
            strategy_label=label,
        )

        # Resolve song hành
        assigned = {d.ma_hoc_phan: d.assigned_semester for d in decisions}
        decisions = resolve_song_hanh_placement(decisions, all_courses, assigned, score_matrix)

        # Fingerprint để loại bỏ trùng lặp
        fp = "|".join(
            f"{d.ma_hoc_phan}@{d.assigned_semester}"
            for d in sorted(decisions, key=lambda x: x.ma_hoc_phan)
        )
        if fp in seen_fingerprints:
            continue
        seen_fingerprints.add(fp)

        # Đóng gói SemesterWithContext
        sem_groups: Dict[int, List[PlacementDecision]] = {}
        for d in decisions:
            sem_groups.setdefault(d.assigned_semester, []).append(d)

        semester_plans = []
        for hk in sorted(sem_groups):
            placements = sem_groups[hk]
            semester_courses = [p.ma_hoc_phan for p in placements]
            pairings = detect_pairings(semester_courses, all_courses, kg_relations, score_matrix)
            theme = generate_semester_theme(placements, score_matrix, all_courses)
            tong_tc = sum(all_courses[p.ma_hoc_phan].so_tin_chi for p in placements)

            semester_plans.append(SemesterWithContext(
                hoc_ky=hk,
                placements=placements,
                pairings=pairings,
                semester_theme=theme,
                tong_tin_chi=tong_tc,
            ))

        final_roadmaps.append((semester_plans, label))

    return final_roadmaps
