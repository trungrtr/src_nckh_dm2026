"""
Pillar 1: Hierarchy-Aware ESCO Taxonomy Disambiguator
======================================================

Giải quyết vấn đề: Cùng 1 kỹ năng ESCO bị gán nhiều loại quan hệ
  SC6014 -> decision support systems: TEACHES_KNOWLEDGE + SUPPORTS_KNOWLEDGE + SUPPORTS_SKILL
  (3 cạnh rác từ 1 thực thể)

Nguyên lý:
  ESCO là một DAG (broaderTransitive / narrowerTransitive).
  Khi 1 cặp (Hoc_Phan, KyNang_ESCO) xuất hiện trên nhiều loại quan hệ:
    1. Chọn quan hệ có confidence cao nhất -> TEACHES (Primary)
    2. Nếu có các kỹ năng "cha" (broader) của kỹ năng đó cũng được gán:
       -> Xóa bỏ node cha, giữ node lá (Specificity-first principle)
    3. Một cặp (môn học, kỹ năng) chỉ giữ ĐÚNG 1 quan hệ duy nhất.

Không cần thêm rule nào khác.
"""
import pandas as pd
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)

# Thứ tự ưu tiên quan hệ (cao -> thấp)
RELATION_PRIORITY = {
    "TEACHES_SKILL": 4,
    "TEACHES_KNOWLEDGE": 3,
    "SUPPORTS_SKILL": 2,
    "SUPPORTS_KNOWLEDGE": 1,
}


class EscoHierarchyDisambiguator:
    """
    Post-processing layer áp dụng sau khi pipeline sinh ra các cạnh.

    Hai quy tắc chính:
    A. Mutual Exclusivity: 1 cặp (course, skill_uri) -> chỉ 1 quan hệ tốt nhất
    B. Specificity-First: Nếu cả kỹ năng cha lẫn kỹ năng con được gán:
       -> Xóa bỏ kỹ năng cha (quá chung chung), giữ kỹ năng con (cụ thể hơn)
    """

    def __init__(self, esco_csv_path: str = None):
        if esco_csv_path is None:
            from pathlib import Path
            base_dir = Path(__file__).resolve().parent.parent
            esco_csv_path = base_dir / "data" / "export" / "final_kg_export_canonical" / "Skill.csv"
            if not esco_csv_path.exists():
                esco_csv_path = base_dir / "data" / "02_intermediate" / "esco_data" / "skills.csv"
        self._esco_csv = str(esco_csv_path)
        self._skill_type_map: dict[str, str] = {}   # uri -> skill_type
        self._loaded = False
        self._broader_map: dict[str, set] = {}

    def _load(self):
        if self._loaded:
            return
        df = pd.read_csv(self._esco_csv)
        uri_col = "skill_uri" if "skill_uri" in df.columns else "conceptUri"
        type_col = "skill_type" if "skill_type" in df.columns else "skillType"
        for _, row in df.iterrows():
            self._skill_type_map[row[uri_col]] = row.get(type_col, "skill/competence")
        self._loaded = True
        logger.info("EscoHierarchyDisambiguator loaded %d skills", len(self._skill_type_map))


    def disambiguate(self, edges: list[dict], specificity_pruning: bool = False) -> list[dict]:
        """
        Input: list of dicts with keys: source_id (or course_code), relation, target_id (or skill_uri), esco_label, confidence
        Output: deduplicated list with ontological consistency enforced.

        Ontological Rules:
          1. Type Consistency:
             If ESCO concept is 'knowledge' -> relation must be _KNOWLEDGE (TEACHES_KNOWLEDGE or SUPPORTS_KNOWLEDGE)
             If ESCO concept is 'skill/competence' -> relation must be _SKILL (TEACHES_SKILL or SUPPORTS_SKILL)
          2. Mutual Exclusivity:
             A course cannot simultaneously TEACH and SUPPORT the same skill.
             TEACHES takes precedence over SUPPORTS.
        """
        self._load()

        best = {}
        for edge in edges:
            cc = edge.get("source_id") or edge.get("course_code")
            uri = edge.get("target_id") or edge.get("skill_uri")
            rel = edge.get("relation", "")
            conf = edge.get("confidence", 0.75)
            label = edge.get("esco_label", "")

            # Look up ESCO type
            stype = self._skill_type_map.get(uri, "skill/competence")
            
            # Determine canonical tier and relation
            tier = "TEACHES" if "TEACHES" in rel else "SUPPORTS"
            if stype == "knowledge":
                canonical_rel = f"{tier}_KNOWLEDGE"
            else:
                canonical_rel = f"{tier}_SKILL"

            key = (cc, uri)
            priority = 2 if tier == "TEACHES" else 1

            if key not in best or priority > best[key]["_priority"] or (
                priority == best[key]["_priority"] and conf > best[key].get("confidence", 0)
            ):
                updated_edge = dict(edge)
                updated_edge["relation"] = canonical_rel
                updated_edge["_priority"] = priority
                updated_edge["_esco_type"] = stype
                best[key] = updated_edge

        deduped = list(best.values())

        if specificity_pruning:
            deduped = self._apply_specificity_pruning(deduped)

        # Clean up internal fields
        for e in deduped:
            e.pop("_priority", None)
            e.pop("_esco_type", None)

        removed = len(edges) - len(deduped)
        logger.info(
            "Disambiguate: %d edges in -> %d edges out (removed %d redundant)",
            len(edges), len(deduped), removed,
        )
        return deduped

    def _apply_specificity_pruning(self, edges: list[dict]) -> list[dict]:
        """
        Heuristic: If label A is fully contained in label B (A subsumes B),
        and both edges are for the same course, remove A (the more general one).

        Example: "database" (parent) + "relational database design" (child)
        -> Remove "database", keep "relational database design"
        """
        # Group labels per course
        course_labels: dict[str, dict] = defaultdict(dict)
        for e in edges:
            cc = e["course_code"]
            course_labels[cc][e["skill_uri"]] = e["esco_label"].lower().strip()

        # Find URIs to prune
        to_prune: set[tuple] = set()
        for cc, uri_label_map in course_labels.items():
            uris = list(uri_label_map.keys())
            labels = list(uri_label_map.values())
            for i, (uri_i, lbl_i) in enumerate(zip(uris, labels)):
                for j, (uri_j, lbl_j) in enumerate(zip(uris, labels)):
                    if i == j:
                        continue
                    # If lbl_i is strictly a substring of lbl_j -> lbl_i is more general
                    if lbl_i in lbl_j and lbl_i != lbl_j:
                        to_prune.add((cc, uri_i))

        pruned = [
            e for e in edges
            if (e["course_code"], e["skill_uri"]) not in to_prune
        ]
        pruned_count = len(edges) - len(pruned)
        if pruned_count > 0:
            logger.info("Specificity pruning removed %d parent-level skills", pruned_count)
        return pruned


def apply_hierarchy_disambiguation(edges: list[dict]) -> list[dict]:
    """Convenience function for the comparison pipeline."""
    d = EscoHierarchyDisambiguator()
    return d.disambiguate(edges)
