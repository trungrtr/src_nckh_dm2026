"""curriculum.py — A5: Curriculum Analytics (mục 6.2.1).

Phân tích DAG tiên quyết để tính các chỉ số cấu trúc:
  * height(c)    : chuỗi dài nhất từ c đến môn lá (không có hậu duệ)
  * depth(c)     : chuỗi dài nhất từ môn gốc đến c
  * out_degree(c): số môn phụ thuộc trực tiếp vào c (weighted)
  * betweenness  : centrality cầu nối (normalized)
  * n_descendants: số hậu duệ bắc cầu của c

Độ phức tạp height, depth: Θ(V+E) — dùng topological sort.

Bài tham khảo: Atalla et al. (2023), mục 11.1.
"""
from __future__ import annotations

from collections import defaultdict, deque
from typing import Dict, List, Optional, Set, Tuple


class CurriculumAnalytics:
    """Chỉ số đồ thị chương trình cho một chương trình đào tạo.

    Xây dựng DAG từ quan hệ tiên quyết: cạnh k → h nghĩa là k phải học trước h.
    (chiều ngược với lưu trong KGSnapshot.prereq: h → {k} nghĩa là h cần k)

    Attributes:
        height:      c → int
        depth:       c → int
        out_degree_w: c → float (có trọng số theo OR-group size)
        betweenness: c → float (normalized, [0,1])
        n_descendants: c → int
        topological_order: List[str] từ gốc đến lá
    """

    def __init__(
        self,
        prereq: Dict[str, Set[str]],          # h → {k}: h cần k
        mandatory_courses: Optional[Set[str]] = None,
    ) -> None:
        # Xây dựng DAG: k → h (k phải trước h)
        self._nodes: Set[str] = set()
        self._succ: Dict[str, List[str]] = defaultdict(list)  # k → [h]
        self._pred: Dict[str, List[str]] = defaultdict(list)  # h → [k]

        for h, ks in prereq.items():
            self._nodes.add(h)
            for k in ks:
                self._nodes.add(k)
                self._succ[k].append(h)  # k → h
                self._pred[h].append(k)

        self.mandatory: Set[str] = mandatory_courses or self._nodes.copy()

        # Topo sort (Kahn)
        self.topological_order: List[str] = self._topo()

        # Tính các chỉ số
        self.height: Dict[str, int] = {}        # số hop dài nhất về phía lá
        self.depth: Dict[str, int] = {}         # số hop dài nhất từ gốc
        self.out_degree_w: Dict[str, float] = {}
        self.betweenness: Dict[str, float] = {}
        self.n_descendants: Dict[str, int] = {}

        self._compute_height()
        self._compute_depth()
        self._compute_out_degree()
        self._compute_descendants()
        self._compute_betweenness()

    # ------------------------------------------------------------------
    # Topological sort (Kahn) trên DAG k → h
    # ------------------------------------------------------------------
    def _topo(self) -> List[str]:
        in_deg: Dict[str, int] = {n: 0 for n in self._nodes}
        for n in self._nodes:
            for m in self._succ.get(n, []):
                in_deg[m] = in_deg.get(m, 0) + 1
        q = deque(n for n in self._nodes if in_deg[n] == 0)
        order: List[str] = []
        while q:
            n = q.popleft()
            order.append(n)
            for m in self._succ.get(n, []):
                in_deg[m] -= 1
                if in_deg[m] == 0:
                    q.append(m)
        return order  # gốc → lá

    # ------------------------------------------------------------------
    # height: dài nhất từ c về phía lá (hậu duệ)
    # ------------------------------------------------------------------
    def _compute_height(self) -> None:
        """Xử lý ngược topological_order (từ lá → gốc)."""
        for c in reversed(self.topological_order):
            succs = self._succ.get(c, [])
            if not succs:
                self.height[c] = 0
            else:
                self.height[c] = 1 + max(self.height.get(s, 0) for s in succs)

    # ------------------------------------------------------------------
    # depth: dài nhất từ gốc → c
    # ------------------------------------------------------------------
    def _compute_depth(self) -> None:
        for c in self.topological_order:
            preds = self._pred.get(c, [])
            if not preds:
                self.depth[c] = 0
            else:
                self.depth[c] = 1 + max(self.depth.get(p, 0) for p in preds)

    # ------------------------------------------------------------------
    # out_degree có trọng số (số hậu duệ trực tiếp)
    # ------------------------------------------------------------------
    def _compute_out_degree(self) -> None:
        for c in self._nodes:
            self.out_degree_w[c] = float(len(self._succ.get(c, [])))

    # ------------------------------------------------------------------
    # n_descendants (BFS)
    # ------------------------------------------------------------------
    def _compute_descendants(self) -> None:
        for c in self._nodes:
            visited: Set[str] = set()
            q = deque(self._succ.get(c, []))
            while q:
                n = q.popleft()
                if n not in visited:
                    visited.add(n)
                    q.extend(self._succ.get(n, []))
            self.n_descendants[c] = len(visited)

    # ------------------------------------------------------------------
    # betweenness centrality (Brandes algorithm, normalized)
    # ------------------------------------------------------------------
    def _compute_betweenness(self) -> None:
        nodes = list(self._nodes)
        btw: Dict[str, float] = {n: 0.0 for n in nodes}

        # Brandes algorithm
        for s in nodes:
            stack: List[str] = []
            pred: Dict[str, List[str]] = {n: [] for n in nodes}
            sigma: Dict[str, float] = {n: 0.0 for n in nodes}
            sigma[s] = 1.0
            dist: Dict[str, int] = {n: -1 for n in nodes}
            dist[s] = 0
            q = deque([s])
            while q:
                v = q.popleft()
                stack.append(v)
                for w in self._succ.get(v, []) + self._pred.get(v, []):
                    if dist[w] < 0:
                        q.append(w)
                        dist[w] = dist[v] + 1
                    if dist[w] == dist[v] + 1:
                        sigma[w] += sigma[v]
                        pred[w].append(v)
            delta: Dict[str, float] = {n: 0.0 for n in nodes}
            while stack:
                w = stack.pop()
                for v in pred[w]:
                    if sigma[w] > 0:
                        delta[v] += (sigma[v] / sigma[w]) * (1.0 + delta[w])
                if w != s:
                    btw[w] += delta[w]

        n = len(nodes)
        norm = (n - 1) * (n - 2) if n > 2 else 1.0
        self.betweenness = {c: btw[c] / norm for c in nodes}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def slack(self, course_id: str, tau: int, t_end: int,
              mandatory_remaining: Set[str]) -> int:
        """Số kỳ dư nếu bắt đầu học course_id từ kỳ τ (luật độ trễ, mục 6.3.2).

        slack = terms_left - (1 + chain_after)
        chain_after = độ dài chuỗi dài nhất các môn bắt buộc còn lại nối tiếp sau course_id.
        """
        terms_left = t_end - tau + 1
        memo: Dict[str, int] = {}

        def _longest_mandatory_path(u: str) -> int:
            if u in memo:
                return memo[u]
            max_p = 0
            for v in self._succ.get(u, []):
                sub = _longest_mandatory_path(v)
                p = (1 + sub) if v in mandatory_remaining else sub
                if p > max_p:
                    max_p = p
            memo[u] = max_p
            return max_p

        chain_after = _longest_mandatory_path(course_id)
        return terms_left - (1 + chain_after)

    def report(self) -> List[dict]:
        """Bảng chỉ số theo môn (dùng cho mục 10.1)."""
        rows = []
        for c in sorted(self._nodes):
            rows.append({
                "course_id": c,
                "height": self.height.get(c, 0),
                "depth": self.depth.get(c, 0),
                "out_degree": self.out_degree_w.get(c, 0.0),
                "betweenness": round(self.betweenness.get(c, 0.0), 6),
                "n_descendants": self.n_descendants.get(c, 0),
            })
        return sorted(rows, key=lambda r: -r["out_degree"])
