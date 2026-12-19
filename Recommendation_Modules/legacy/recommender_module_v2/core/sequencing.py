import networkx as nx
from typing import List, Dict, Set, Tuple
from .models import (
    ConstraintEdge, EvidenceType, StudentProfile, 
    HocPhan, PlacementDecision, SemesterWithContext, PairingDecision, Tier
)
from .evidence import (
    generate_evidence, detect_pairings, generate_semester_theme
)

def detect_skill_dependencies(
    candidates: List[str],
    all_courses: Dict[str, HocPhan],
    kg_edges: Dict,
) -> List[ConstraintEdge]:
    """
    Nếu môn A TEACHES_SKILL skill X và môn B có CLO background yêu cầu skill X
    → A nên học trước B.
    """
    dep_edges = []
    skill_taught_by: Dict[str, List[str]] = {}
    skill_needed_by: Dict[str, List[str]] = {}

    for ma in candidates:
        course_kg = kg_edges.get(ma, {})
        if isinstance(course_kg, list):
            continue

        for skill, rel_type in course_kg.get("outgoing_skills", {}).items():
            if rel_type in ("TEACHES_SKILL", "SUPPORTS_SKILL"):
                skill_taught_by.setdefault(skill, []).append(ma)

        for skill, rel_type in course_kg.get("background_skills", {}).items():
            skill_needed_by.setdefault(skill, []).append(ma)

    for skill in skill_taught_by:
        if skill not in skill_needed_by:
            continue
        for teacher in skill_taught_by[skill]:
            for needer in skill_needed_by[skill]:
                if teacher == needer:
                    continue
                # Không thêm SKILL_DEP nếu target là Thực tập, Khóa luận, Đồ án để tránh bị đẩy lùi học kỳ quá xa
                if needer in ['IT6207', 'IT6208', 'SC6267']:
                    continue
                
                dep_edges.append(ConstraintEdge(
                    source=teacher,
                    target=needer,
                    evidence_type=EvidenceType.SKILL_DEP,
                    strength=0.80,
                    explanation_vi=(
                        f"'{all_courses[teacher].ten_hoc_phan}' dạy kỹ năng "
                        f"'{skill}' — đây là nền tảng cần có trước khi "
                        f"học '{all_courses[needer].ten_hoc_phan}'."
                    )
                ))

    return dep_edges

def resolve_cycles(G: nx.DiGraph, edges: List[ConstraintEdge]) -> nx.DiGraph:
    """Xóa các cạnh mềm nhất để phá vỡ chu trình trong đồ thị."""
    while True:
        try:
            cycle = nx.find_cycle(G)
            # Tìm cạnh có strength nhỏ nhất trong chu trình
            min_edge = None
            min_strength = 2.0
            
            # Map source/target to edges
            edge_map = {(e.source, e.target): e for e in edges}
            
            for edge in cycle:
                u, v = edge[0], edge[1]
                e = edge_map.get((u, v))
                # Không được xóa cạnh TIEN_QUYET
                if e and e.evidence_type != EvidenceType.TIEN_QUYET and e.strength < min_strength:
                    min_strength = e.strength
                    min_edge = (u, v)
                    
            if min_edge:
                G.remove_edge(*min_edge)
            else:
                # Nếu chu trình chỉ toàn TIEN_QUYET (lỗi CTDT), xóa đại 1 cạnh
                G.remove_edge(cycle[0][0], cycle[0][1])
                
        except nx.NetworkXNoCycle:
            break
            
    return G

def build_constraint_dag(
    candidates: List[str],
    all_courses: Dict[str, HocPhan],
    completed: List[str],
    kg_relations: Dict,
    score_matrix: Dict[str, float],
) -> Tuple[nx.DiGraph, List[ConstraintEdge]]:
    
    G = nx.DiGraph()
    G.add_nodes_from(candidates)
    edges: List[ConstraintEdge] = []
    candidate_set = set(candidates)
    completed_set = set(completed)

    for ma in candidates:
        course = all_courses[ma]

        # ── L1: TIEN_QUYET (cứng) ──────────────────────────────
        for prereq in course.tien_quyet:
            if prereq in candidate_set or prereq in completed_set:
                e = ConstraintEdge(
                    source=prereq, target=ma,
                    evidence_type=EvidenceType.TIEN_QUYET,
                    strength=1.0,
                    explanation_vi=(
                        f"'{all_courses[ma].ten_hoc_phan}' yêu cầu tiên quyết "
                        f"là '{all_courses.get(prereq, HocPhan(prereq, prereq, 0, 0, '', '', [], [])).ten_hoc_phan}' — "
                        f"bắt buộc phải hoàn thành trước."
                    )
                )
                edges.append(e)
                if prereq in candidate_set:
                    G.add_edge(prereq, ma, **vars(e))

        # ── L3: HOC_TRUOC (mềm, từ KG) ─────────────────────────
        for k, rel in kg_relations.items():
            if isinstance(k, tuple) and len(k) == 2:
                a, b = k
                if rel == "HOC_TRUOC" and a in candidate_set and b in candidate_set:
                    if b in ['IT6207', 'IT6208', 'SC6267']:
                        continue
                    e = ConstraintEdge(
                        source=a, target=b,
                        evidence_type=EvidenceType.HOC_TRUOC,
                        strength=0.75,
                        explanation_vi=(
                            f"'{all_courses[a].ten_hoc_phan}' cung cấp nền tảng kiến thức "
                            f"giúp tiếp thu '{all_courses[b].ten_hoc_phan}' hiệu quả hơn."
                        )
                    )
                    edges.append(e)
                    G.add_edge(a, b, **vars(e))

    # ── L4: SKILL_DEP — phát hiện từ KG ───────────────────────
    skill_dep_edges = detect_skill_dependencies(candidates, all_courses, kg_relations)
    for e in skill_dep_edges:
        edges.append(e)
        if e.source in candidate_set and e.target in candidate_set:
            G.add_edge(e.source, e.target, **vars(e))

    # Kiểm tra cycle (nếu có → loại cạnh mềm nhỏ nhất để phá cycle)
    G = resolve_cycles(G, edges)

    return G, edges

def resolve_song_hanh_placement(
    decisions: List[PlacementDecision],
    all_courses: Dict[str, HocPhan],
    assigned: Dict[str, int],
    score_matrix: Dict[str, float],
) -> List[PlacementDecision]:
    """
    Ensure co-requisites (song hành) are placed in the same semester.
    If course A is in sem 4 and requires B, B is also placed in sem 4 (or both moved to max of their sems).
    """
    decision_map = {d.ma_hoc_phan: d for d in decisions}
    
    # We will iterate and update assigned semesters to be the max of the pair
    changed = True
    while changed:
        changed = False
        for d in decisions:
            course = all_courses[d.ma_hoc_phan]
            for sh in course.song_hanh:
                if sh in decision_map:
                    sh_d = decision_map[sh]
                    if d.assigned_semester != sh_d.assigned_semester:
                        new_sem = max(d.assigned_semester, sh_d.assigned_semester)
                        if d.assigned_semester != new_sem:
                            d.assigned_semester = new_sem
                            changed = True
                        if sh_d.assigned_semester != new_sem:
                            sh_d.assigned_semester = new_sem
                            changed = True
    return decisions

def assign_semesters(
    G: nx.DiGraph,
    all_courses: Dict[str, HocPhan],
    score_matrix: Dict[str, float],
    student: StudentProfile,
    constraint_edges: List[ConstraintEdge],
    kg_relations: Dict,
    ctdt: Dict[str, 'NhomHocPhan'],
    tc_per_sem: int = 22,
) -> List[SemesterWithContext]:
    
    decisions: List[PlacementDecision] = []

    # ── Bước 0: Lọc môn tự chọn xuất sắc nhất ──────────────────
    selected_courses = set(student.hoc_phan_da_hoc)
    group_tc = {k: 0.0 for k in ctdt.keys()}

    def _add_credits(nhom_id, credits):
        curr = nhom_id
        while curr in ctdt:
            group_tc[curr] += credits
            parent = ctdt[curr].parent_group_id
            if parent and parent != curr:
                curr = parent
            else:
                break

    for ma in selected_courses:
        if ma in all_courses:
            _add_credits(all_courses[ma].ma_nhom, all_courses[ma].so_tin_chi)

    nodes_to_process = list(G.nodes())
    # 1. Chọn tất cả môn BẮT BUỘC
    bat_buoc = [m for m in nodes_to_process if all_courses[m].loai_hoc_phan == "bat_buoc"]
    for m in bat_buoc:
        _add_credits(all_courses[m].ma_nhom, all_courses[m].so_tin_chi)
        selected_courses.add(m)

    # 2. Chọn các môn TỰ CHỌN theo điểm giảm dần (Knapsack tham lam)
    tu_chon = [m for m in nodes_to_process if all_courses[m].loai_hoc_phan == "tu_chon"]
    
    def tc_sort_key(m):
        tier_priority = {
            Tier.ANCHOR: 6,
            Tier.PILLAR: 5,
            Tier.SUPPORTER: 4,
            Tier.MANDATORY: 3,
            Tier.ELECTIVE: 2,
            Tier.GENERAL: 1
        }
        tier = all_courses[m].tier if m in all_courses else Tier.ELECTIVE
        return (tier_priority.get(tier, 0), all_courses[m].final_score if m in all_courses else 0.0)
        
    tu_chon.sort(key=tc_sort_key, reverse=True)
    
    for m in tu_chon:
        nhom_id = all_courses[m].ma_nhom
        if not nhom_id or nhom_id not in ctdt:
            continue
            
        # Kiểm tra xem nhóm chứa môn này HOẶC nhóm cha của nó đã ĐỦ tín chỉ yêu cầu chưa
        is_full = False
        curr = nhom_id
        while curr in ctdt:
            if group_tc[curr] >= ctdt[curr].tin_chi_yeu_cau:
                is_full = True
                break
            parent = ctdt[curr].parent_group_id
            if parent and parent != curr:
                curr = parent
            else:
                break
                
        # Ràng buộc "Chỉ chọn 1 loại ngoại ngữ": 
        # Nếu môn thuộc nhóm ngoại ngữ, không được chọn nếu đã có điểm ở nhóm ngoại ngữ khác cùng cấp.
        is_conflict = False
        if "TCNNNK" in nhom_id:
            parent_id = ctdt[nhom_id].parent_group_id
            if parent_id:
                for sib in ctdt:
                    if ctdt[sib].parent_group_id == parent_id and "TCNNNK" in sib:
                        if sib != nhom_id and group_tc[sib] > 0:
                            is_conflict = True
                            break
                            
        if is_conflict:
            continue
                
        if not is_full:
            _add_credits(nhom_id, all_courses[m].so_tin_chi)
            selected_courses.add(m)

    # Đảm bảo không sót môn tiên quyết
    changed = True
    while changed:
        changed = False
        for m in list(selected_courses):
            if m in all_courses:
                for pre in all_courses[m].tien_quyet:
                    if pre not in selected_courses and pre in all_courses:
                        selected_courses.add(pre)
                        _add_credits(all_courses[pre].ma_nhom, all_courses[pre].so_tin_chi)
                        changed = True

    # Thu gọn đồ thị chỉ chứa các môn đã chọn
    valid_nodes = selected_courses.intersection(G.nodes())
    G = G.subgraph(valid_nodes).copy()

    # ── Bước 1: Topological sort ────────────────────────────────
    try:
        topo_order = list(nx.topological_sort(G))
    except nx.NetworkXUnfeasible:
        # Fallback to recommended semester
        topo_order = sorted(
            G.nodes(),
            key=lambda m: all_courses[m].hoc_ky_goi_y
        )

    # ── Bước 2: Tính "earliest possible semester" cho mỗi môn ───
    earliest: Dict[str, int] = {}
    for ma in topo_order:
        prereq_sems = [
            earliest.get(pre, student.hoc_ky_hien_tai - 1)
            for pre in all_courses[ma].tien_quyet
        ]
        base = max(prereq_sems, default=student.hoc_ky_hien_tai - 1) + 1
        suggested = all_courses[ma].hoc_ky_goi_y
        earliest[ma] = max(base, suggested - 1, student.hoc_ky_hien_tai)

    # ── Bước 3: Sort trong cùng earliest HK theo tier + score ───
    def sort_key(ma):
        tier_priority = {
            Tier.ANCHOR: 6,
            Tier.PILLAR: 5,
            Tier.SUPPORTER: 4,
            Tier.MANDATORY: 3,
            Tier.ELECTIVE: 2,
            Tier.GENERAL: 1
        }
        tier = all_courses[ma].tier if ma in all_courses else Tier.ELECTIVE
        return (earliest[ma], -tier_priority.get(tier, 0), -all_courses[ma].final_score if ma in all_courses else 0.0)

    topo_order.sort(key=sort_key)

    # ── Bước 4: Bin-packing vào học kỳ ─────────────────────────
    sem_tc_used: Dict[int, int] = {}
    assigned: Dict[str, int] = {}
    sem_pe_count: Dict[int, int] = {}
    sem_fl_count: Dict[int, int] = {}
    qs_target_sem = None
    
    for ma in topo_order:
        course = all_courses[ma]
        
        # Nhận diện các môn học đặc thù
        is_pe = ma.startswith("PE") or "thể chất" in course.ten_hoc_phan.lower()
        is_fl = ma.startswith("FL") or "tiếng" in course.ten_hoc_phan.lower()
        is_qs = ma.startswith("DC") or "quân sự" in course.ten_hoc_phan.lower() or "quốc phòng" in course.ten_hoc_phan.lower() or "chiến thuật" in course.ten_hoc_phan.lower()
        
        # Tính earliest dựa trên học kỳ ĐÃ XẾP của môn tiên quyết
        prereq_sems = [
            assigned.get(pre, student.hoc_ky_hien_tai - 1)
            for pre in course.tien_quyet
        ]
        base = max(prereq_sems, default=student.hoc_ky_hien_tai - 1) + 1
        suggested = course.hoc_ky_goi_y
        target_sem = max(base, suggested - 1, student.hoc_ky_hien_tai)

        if is_qs:
            if qs_target_sem is None:
                while (sem_tc_used.get(target_sem, 0) + course.so_tin_chi) > tc_per_sem:
                    target_sem += 1
                qs_target_sem = target_sem
            else:
                target_sem = max(target_sem, qs_target_sem)
        else:
            while True:
                if (sem_tc_used.get(target_sem, 0) + course.so_tin_chi) > tc_per_sem:
                    target_sem += 1
                    continue
                if is_pe and sem_pe_count.get(target_sem, 0) >= 1:
                    target_sem += 1
                    continue
                if is_fl and sem_fl_count.get(target_sem, 0) >= 1:
                    target_sem += 1
                    continue
                break

        sem_tc_used[target_sem] = sem_tc_used.get(target_sem, 0) + course.so_tin_chi
        assigned[ma] = target_sem
        if is_pe: sem_pe_count[target_sem] = sem_pe_count.get(target_sem, 0) + 1
        if is_fl: sem_fl_count[target_sem] = sem_fl_count.get(target_sem, 0) + 1
        
        
        evidence = generate_evidence(
            ma, course, target_sem, score_matrix, kg_relations
        )

        decisions.append(PlacementDecision(
            ma_hoc_phan=ma,
            ten_hoc_phan=course.ten_hoc_phan,
            assigned_semester=target_sem,
            career_score=all_courses[ma].final_score if ma in all_courses else 0.0,
            evidence=evidence,
        ))

    # ── Bước 5: Resolve song hành (kéo về cùng HK) ─────────────
    decisions = resolve_song_hanh_placement(decisions, all_courses, assigned, score_matrix)

    # ── Bước 6: Đóng gói SemesterWithContext ───────────────────
    sem_groups: Dict[int, List[PlacementDecision]] = {}
    for d in decisions:
        sem_groups.setdefault(d.assigned_semester, []).append(d)

    semester_plans = []
    for hk in sorted(sem_groups.keys()):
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
            tong_tin_chi=tong_tc
        ))

    return semester_plans
