"""run.py — B7: Orchestrator chính. Chạy pipeline A→B, xuất JSON + manifest.

Sử dụng:
    from recsys.run import RecommendationPipeline

    pipe = RecommendationPipeline.from_config("configs/default.yaml")
    output = pipe.run(student_source, career_uri, term=5)
    print(output.to_json())

Hoặc dòng lệnh:
    python -m recsys.run --student student.json --career <URI> --term 5
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
import os
import sys
import time
import uuid
from typing import Optional, Set

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import yaml  # type: ignore[import]

from .contracts import RecommendationOutput, StudentState
from .curriculum import CurriculumAnalytics
from .demand import DemandComputer
from .eligibility import EligibilityFilter
from .explain import post_check_and_explain
from .optimize import GreedyOptimizer, MILPOptimizer, TermPlan
from .requirements import RequirementResolver, _mandatory_remaining
from .snapshot import KGSnapshot
from .state import load_student_state
from .unlock import UnlockComputer

_DEFAULT_CONFIG = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "configs", "default.yaml")
)
_CANONICAL_DIR = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__),
        "..", "..", "pipeline-data-v2",
        "data", "export", "final_kg_export_canonical",
    )
)


class RecommendationPipeline:
    """Orchestrator B0→B7."""

    def __init__(self, snap: KGSnapshot, cfg: dict) -> None:
        self.snap = snap
        self.cfg = cfg
        # Build supply matrix once (expensive)
        self._a = snap.course_skill_supply(cfg["skill"]["d_r"])
        # Build curriculum analytics once (offline, per snap)
        self._cur = CurriculumAnalytics(snap.prereq)

    @classmethod
    def from_config(cls, config_path: str = _DEFAULT_CONFIG) -> "RecommendationPipeline":
        with open(config_path, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f)

        kg_dir = cfg.get("kg_dir") or _CANONICAL_DIR
        snap = KGSnapshot.from_csv(
            kg_dir=kg_dir,
            tau_edge=float(cfg.get("edge", {}).get("tau_edge", 0.5)),
            use_predicted=bool(cfg.get("edge", {}).get("use_predicted", True)),
            pi_true=float(cfg.get("edge", {}).get("pi_true", 0.1)),
            pi_train=float(cfg.get("edge", {}).get("pi_train", 0.5)),
        )
        return cls(snap, cfg)

    # ------------------------------------------------------------------
    def run(
        self,
        student_source: "str | dict",
        career_uri: str,
        term: Optional[int] = None,
    ) -> RecommendationOutput:
        """Chạy pipeline đầy đủ B1→B7.

        Args:
            student_source: đường dẫn JSON hoặc dict.
            career_uri:     URI nghề mục tiêu ESCO.
            term:           kỳ τ (override current_semester trong student).

        Returns:
            RecommendationOutput (JSON-serializable qua .to_dict()).
        """
        run_id = str(uuid.uuid4())[:8]
        t0 = time.time()
        snap = self.snap
        cfg = self.cfg
        term_cfg = cfg.get("term", {})
        skill_cfg = cfg.get("skill", {})
        unlock_cfg = cfg.get("unlock", {})
        obj_cfg = cfg.get("objective", {})
        solver_cfg = cfg.get("solver", {})

        # Merge configs for downstream modules
        flat_cfg = {
            "C_min": float(term_cfg.get("C_min", 12)),
            "C_max": float(term_cfg.get("C_max", 22)),
            "T_end": int(term_cfg.get("T_end", 8)),
            "allow_surplus": bool(term_cfg.get("allow_surplus", False)),
            "rho": skill_cfg.get("rho", {"done": 1.0, "in_progress": 0.7, "planned": 0.8}),
            "level_weights": skill_cfg.get("level_weight", {"essential": 1.0, "optional": 0.5}),
            "idf": bool(skill_cfg.get("idf", False)),
            "d_r": skill_cfg.get("d_r", {
                "TEACHES_SKILL": 1.0, "TEACHES_KNOWLEDGE": 0.8,
                "SUPPORTS_SKILL": 0.6, "SUPPORTS_KNOWLEDGE": 0.4,
            }),
            "epsilon": float(cfg.get("eligibility", {}).get("epsilon", 0.01)),
            "soft_epsilon": float(cfg.get("eligibility", {}).get("soft_epsilon", 0.04)),
            "use_skill_dedup": bool(cfg.get("eligibility", {}).get("use_skill_dedup", True)),
            "skill_sim_threshold": float(cfg.get("eligibility", {}).get("skill_sim_threshold", 0.90)),
            "beta": float(unlock_cfg.get("beta", 0.5)),
            "gamma": float(unlock_cfg.get("gamma", 0.5)),
            "top_m": int(unlock_cfg.get("top_m", 3)),
            "lambda_pace": float(obj_cfg.get("lambda_pace", 0.1)),
            "lambda_soft_order": float(obj_cfg.get("lambda_soft_order", 0.1)),
            "lambda_load": float(obj_cfg.get("lambda_load", 0.05)),
            "soft_order_penalty": float(obj_cfg.get("soft_order_penalty", 0.05)),
            "gain_tolerance": float(cfg.get("gain_tolerance", 1e-4)),
            **solver_cfg,
        }

        # B1: StudentState
        state = load_student_state(student_source, validate=True)
        if term is not None:
            state.current_semester = term
        tau = state.current_semester

        warnings: list[str] = list(state.data_warnings)
        for w in snap.warnings:
            if w not in warnings:
                warnings.append(w)

        # Kiểm tra career
        if career_uri not in snap.careers:
            warnings.append(f"[B0] career_uri không có trong KG: {career_uri}")

        # B2: Requirements
        resolver = RequirementResolver(snap, self._cur, flat_cfg)
        req = resolver.resolve(state)
        warnings.extend(req.warnings)

        # B4: Demand & supply
        demand = DemandComputer(snap, self._a, flat_cfg)
        w_t = demand.career_weights(career_uri)

        # Nền dự phóng K+
        mandatory_rem = _mandatory_remaining(snap, state)
        k_plus = demand.projected_base(state, mandatory_rem)

        # B3: Eligibility
        eligibility_filter = EligibilityFilter(snap, flat_cfg, self._a)
        elig_result = eligibility_filter.run(state, req, career_uri, w_t)

        eligible = elig_result.eligible
        blocked_set: Set[str] = {b["course_id"] for b in elig_result.blocked}

        # B4b: Unlock
        unlock_comp = UnlockComputer(snap, demand, flat_cfg)
        unlock = unlock_comp.compute_all(
            eligible, blocked_set, state, career_uri, w_t, k_plus, tau
        )

        # B5: Optimize
        method = solver_cfg.get("method", "greedy")
        if method == "milp":
            optimizer = MILPOptimizer(snap, demand, flat_cfg)
        else:
            optimizer = GreedyOptimizer(snap, demand, flat_cfg)  # type: ignore[assignment]

        plan: TermPlan = optimizer.optimize(
            eligible=eligible,
            must=req.must_courses,
            blocked_courses=blocked_set,
            req=req,
            state=state,
            career_uri=career_uri,
            w_t=w_t,
            k_plus=k_plus,
            unlock=unlock,
            fallback_pool=elig_result.fallback_pool,
        )
        warnings.extend(plan.notes)

        # B6: Post-check & Explain
        plan_items, group_status, violations = post_check_and_explain(
            plan=plan,
            snap=snap,
            state=state,
            req=req,
            demand=demand,
            career_uri=career_uri,
            w_t=w_t,
            k_plus=k_plus,
            unlock=unlock,
            cfg=flat_cfg,
        )

        # Gap before / after
        gap_before = demand.gap_coverage(state, career_uri)
        gap_after = demand.gap_coverage(state, career_uri,
                                         extra=[it.course_id for it in plan_items])

        # Status
        if plan.infeasible or (plan.infeasible_reasons and not plan.chosen):
            status = "infeasible"
        elif plan.infeasible_reasons or violations:
            status = "partial"
        else:
            status = "ok"

        # Advisor conflicts
        advisor_conflicts: list[str] = []
        for c in state.pinned:
            if c not in plan.chosen and c in snap.program_courses.get(state.program_id, set()):
                advisor_conflicts.append(f"pinned {c} không thể thêm vào kế hoạch")
        for c in state.banned:
            if c in plan.chosen:
                advisor_conflicts.append(f"banned {c} xuất hiện trong kế hoạch (vi phạm I11)")

        output = RecommendationOutput(
            student_id=state.student_id,
            career=career_uri,
            term=tau,
            kg_version=snap.kg_version,
            run_id=run_id,
            method=plan.method_used,
            status=status,
            plan=plan_items,
            credits={
                "total": round(plan.total_credits, 1),
                "min": flat_cfg["C_min"],
                "max": flat_cfg["C_max"],
            },
            group_status=group_status,
            blocked=elig_result.blocked,
            excluded=elig_result.excluded,
            gap={"before": round(gap_before, 4), "after": round(gap_after, 4)},
            warnings=warnings,
            infeasible_reasons=plan.infeasible_reasons + violations,
            advisor_conflicts=advisor_conflicts,
        )
        return output

    # ------------------------------------------------------------------
    def to_dict(self, output: RecommendationOutput) -> dict:
        """Chuyển output thành dict JSON-serializable."""
        return dataclasses.asdict(output)

    def to_json(self, output: RecommendationOutput, indent: int = 2) -> str:
        return json.dumps(self.to_dict(output), ensure_ascii=False, indent=indent,
                          default=str)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def _cli() -> None:
    import argparse
    parser = argparse.ArgumentParser(
        description="Recsys v2 — gợi ý học phần theo kỳ"
    )
    parser.add_argument("--student", required=True, help="Đường dẫn file JSON sinh viên")
    parser.add_argument("--career", required=True, help="URI nghề mục tiêu ESCO")
    parser.add_argument("--term", type=int, help="Kỳ τ (override)")
    parser.add_argument("--config", default=_DEFAULT_CONFIG, help="File cấu hình YAML")
    parser.add_argument("--out", help="File JSON đầu ra (mặc định: stdout)")
    parser.add_argument("--method", choices=["greedy", "milp"], help="Override solver method")
    args = parser.parse_args()

    pipe = RecommendationPipeline.from_config(args.config)
    if args.method:
        pipe.cfg.setdefault("solver", {})["method"] = args.method

    output = pipe.run(args.student, args.career, term=args.term)
    result_json = pipe.to_json(output)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(result_json)
        print(f"[run.py] Đã lưu → {args.out}")
    else:
        print(result_json)

    # Tóm tắt nhanh
    print(f"\n[run.py] status={output.status}  "
          f"môn={len(output.plan)}  "
          f"tín={output.credits.get('total', 0)}  "
          f"gain={output.gap.get('before', 0):.3f}→{output.gap.get('after', 0):.3f}  "
          f"method={output.method}  kg={output.kg_version}")
    if output.infeasible_reasons:
        for r in output.infeasible_reasons[:5]:
            print(f"  ⚠ {r}")


if __name__ == "__main__":
    _cli()
