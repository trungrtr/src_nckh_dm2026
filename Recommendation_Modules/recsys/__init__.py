"""__init__.py — recsys package (Recommendation Module v2).

Thiết kế theo RECOMMENDATION_DESIGN_v2.md.
KG từ pipeline-data-v2/data/export/final_kg_export_canonical/.
"""
from .snapshot import KGSnapshot
from .contracts import (
    StudentState, RecommendationOutput, PlanItem,
    SkillEdge, CourseInfo, GroupInfo, Provenance,
)
from .run import RecommendationPipeline

__all__ = [
    "KGSnapshot",
    "StudentState",
    "RecommendationOutput",
    "PlanItem",
    "SkillEdge",
    "CourseInfo",
    "GroupInfo",
    "Provenance",
    "RecommendationPipeline",
]
