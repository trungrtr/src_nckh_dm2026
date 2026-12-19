"""S5 — Mô hình đầu ra JSON (Mục 5.8)."""
from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class OutputSchema:
    student_id: str
    career: str
    career_name: str
    method: str
    kg_version: str
    run_id: str
    recommendations: List[Dict[str, Any]] = field(default_factory=list)
    gap: Dict[str, float] = field(default_factory=dict)
    excluded: List[Dict[str, str]] = field(default_factory=list)
    program_gaps: List[str] = field(default_factory=list)
    data_warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "student_id": self.student_id,
            "career": self.career,
            "career_name": self.career_name,
            "method": self.method,
            "kg_version": self.kg_version,
            "run_id": self.run_id,
            "recommendations": self.recommendations,
            "gap": self.gap,
            "program_gaps": self.program_gaps,
            "data_warnings": self.data_warnings,
        }
