"""Pipeline orchestrator (S0 -> S5)."""
import os
import json
from typing import Optional

from .state import parse_student_markdown
from .kg_client import KGSnapshot
from .candidates import CandidateGenerator
from .scorers import SCORERS, GapScorer
from .rerank import rerank
from .schema import OutputSchema


class Pipeline:
    def __init__(self, config: dict, filter_config: dict, kg_dir: Optional[str] = None):
        self.config = config
        self.filter_config = filter_config
        self.snap = KGSnapshot.from_csv(
            kg_dir=kg_dir if kg_dir else os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "internal_neo4j_data")),
            predicted_tau=float(config.get("predicted_edge_tau", 0.7)),
            use_predicted=bool(config.get("use_predicted_edges", True))
        )
        self.cand_gen = CandidateGenerator(self.snap, config, filter_config)
        self._scorers = {}

    def _get_scorer(self, method: str):
        if method not in self._scorers:
            cls = SCORERS.get(method)
            if not cls:
                raise ValueError(f"Unknown scorer method: {method}")
            self._scorers[method] = cls(self.snap, self.config)
        return self._scorers[method]

    def run(self, student_md_path: str, career_id: str, method: str = "gap") -> OutputSchema:
        # S0: State
        state = parse_student_markdown(student_md_path, validate=True)

        # Cảnh báo rủi ro (Rủi ro Mục 10)
        uncovered = self.snap.check_student_coverage(state.taken | state.missing_required)
        if uncovered:
            state.data_warnings.append(f"Mã HP không có trong KG: {', '.join(uncovered)}")
        for w in self.snap.warnings:
            if w not in state.data_warnings:
                state.data_warnings.append(w)

        # S2: Candidates
        cands = self.cand_gen.generate(state, career_id)

        # S3: Score
        scorer = self._get_scorer(method)
        for w in scorer.warnings:
            if w not in state.data_warnings:
                state.data_warnings.append(w)

        base_scores = scorer.score(state, career_id, cands.targets)
        utility_fn = scorer.utility(state, career_id, base_scores)

        # S4: Rerank
        items, notes = rerank(
            self.snap, state, cands, base_scores, utility_fn, self.config,
            requires_positive_gain=scorer.requires_positive_gain
        )
        for note in notes:
            state.data_warnings.append(note)

        # S5: Explain & Output
        # Tính gap.before và gap.after
        gap_scorer = self._get_scorer("gap")
        if isinstance(gap_scorer, GapScorer):
            gap_before = gap_scorer.gap_value(state, career_id)
            # Chỉ lấy các môn target trong bundle để tính gap lấp được
            targets = [it.course_id for it in items if it.role == "target"]
            gap_after = gap_scorer.gap_value(state, career_id, targets)
        else:
            gap_before = gap_after = 0.0

        run_id = getattr(scorer, "run_id", "")

        recs = []
        for it in items:
            d = {
                "rank": len(recs) + 1,
                "bundle": it.bundle,
                "role": it.role,
                "course_id": it.course_id,
                "course_name": self.snap.course_name(it.course_id),
                "score": base_scores.get(it.course_id, 0.0),
                "gain": it.utility,  # marginal utility (MMR hoặc GAP)
                "unmet_prerequisites": it.unmet_prerequisites,
                "required_for": it.required_for,
                "corequisite": it.corequisite,
                "flags": it.flags,
            }
            if isinstance(gap_scorer, GapScorer):
                # Evidence luôn lấy từ GapScorer bất kể method xếp hạng là gì
                d["evidence"] = gap_scorer.evidence(state, career_id, it.course_id)
            else:
                d["evidence"] = []
            recs.append(d)

        return OutputSchema(
            student_id=state.student_id,
            career=career_id,
            career_name=self.snap.career_name(career_id),
            method=method,
            kg_version=self.snap.kg_version,
            run_id=run_id,
            recommendations=recs,
            gap={"before": round(gap_before, 4), "after_top_k": round(gap_after, 4)},
            excluded=cands.excluded,
            program_gaps=state.program_gaps,
            data_warnings=state.data_warnings
        )
