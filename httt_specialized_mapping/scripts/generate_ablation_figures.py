"""Generate publication-grade Ablation Study figures from real pipeline outputs.

Produces 3 high-DPI (300 DPI) figures matching scientific paper layout:
1. fig1_kg_topology_ablation.png (2x2 Network Graph Topology across 14 II.4 courses):
   (a) CE >= th Unfiltered (w/o Guardrails, Hard Caps & LLM Judge)
   (b) L4 Capped + Guardrails (w/o LLM Judge)
   (c) M4 Full (L4 + L5 LLM Judge)
   (d) Full Canonical KG (M4 + M5 SUPPORTS)
2. fig2_retrieval_channel_ablation.png (Grouped Bar Chart: Recall@K at K=5,10,25,50)
3. fig3_component_ablation_bars.png (Grouped Bar Chart: Precision, Recall, F1, Accuracy on N=78)
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import networkx as nx
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "data" / "export" / "ablation_results"
OUT_DIR.mkdir(parents=True, exist_ok=True)
METRICS_PATH = OUT_DIR / "ablation_metrics.json"


def build_course_skill_graphs() -> dict[str, dict]:
    """Extract real bipartite edge sets and reject flags across all 14 II.4 courses."""
    stages = ROOT / "data" / "03_processed" / "data_teaches_B" / "_stages"
    stage_dirs = sorted([p for p in stages.iterdir() if p.is_dir()])
    courses_14 = sorted([p.name.replace("_BS", "") for p in stage_dirs])

    ce_edges: list[tuple[str, str, str]] = []  # (course, uri, status_tag)
    l4_edges: list[tuple[str, str, str]] = []
    m4_edges: list[tuple[str, str, str]] = []

    drift_uris: set[tuple[str, str]] = set()
    l5_accepted: set[tuple[str, str]] = set()

    for pdir in stage_dirs:
        c = pdir.name.replace("_BS", "")
        l4d = json.loads((pdir / "layer_04_reranking_decisions.json").read_text(encoding="utf-8"))["data"]
        l5d = json.loads((pdir / "layer_05_llm_verification.json").read_text(encoding="utf-8"))["data"]["verified_candidates"]
        for x in l5d:
            if x.get("decision") == "ACCEPT":
                l5_accepted.add((c, x["candidate"]["skill_uri"]))
                m4_edges.append((c, x["candidate"]["skill_uri"], "accepted"))

        for x in l4d["rejected_or_review"]:
            if x.get("reject_reason") in ("SECURITY_DRIFT", "FRAMEWORK_WITHOUT_EXPLICIT_TEACHING", "DOMAIN_BLOCK"):
                drift_uris.add((c, x["candidate"]["skill_uri"]))

        for x in l4d["accepted_for_verification"]:
            u = x["candidate"]["skill_uri"]
            tag = "accepted" if (c, u) in l5_accepted else "pruned_l5"
            l4_edges.append((c, u, tag))

        for x in l4d["accepted_for_verification"] + l4d["rejected_or_review"]:
            cand = x["candidate"]
            sr = cand.get("score_rerank")
            th = 0.82 if cand.get("concept_type", "skill") == "skill" else 0.75
            if sr is not None and sr >= th:
                u = cand["skill_uri"]
                if (c, u) in drift_uris:
                    tag = "drift"
                elif (c, u) in l5_accepted:
                    tag = "accepted"
                else:
                    tag = "filtered"
                ce_edges.append((c, u, tag))

    exp = ROOT / "data" / "export" / "final_kg_export"
    kg_edges: list[tuple[str, str, str]] = []
    for fn, tag in [
        ("rel_TEACHES_SKILL.csv", "teaches"),
        ("rel_TEACHES_KNOWLEDGE.csv", "teaches"),
        ("rel_SUPPORTS_SKILL.csv", "supports"),
        ("rel_SUPPORTS_KNOWLEDGE.csv", "supports"),
    ]:
        df_r = pd.read_csv(exp / fn, encoding="utf-8-sig")
        for _, r in df_r.iterrows():
            kg_edges.append((str(r["source_id"]).replace("_BS", ""), r["target_id"], tag))

    return {
        "courses": courses_14,
        "ce_unfiltered": ce_edges,
        "l4_wo_judge": l4_edges,
        "m4_full": m4_edges,
        "kg_canonical": kg_edges,
    }


def plot_fig1_topology(graphs: dict[str, dict]) -> Path:
    """Plot 2x2 graph topology comparison styled like Figure 3 in scientific paper."""
    plt.rcParams["font.family"] = "DejaVu Sans"
    fig, axes = plt.subplots(2, 2, figsize=(13.0, 10.6), dpi=300)
    fig.patch.set_facecolor("white")

    # Compute deterministic global node coordinates on union of all nodes so hubs stay fixed across panels
    g_union = nx.Graph()
    courses = graphs["courses"]
    for c in courses:
        g_union.add_node(c, kind="course")
    for key in ["ce_unfiltered", "l4_wo_judge", "m4_full", "kg_canonical"]:
        for c, u, _ in graphs[key]:
            g_union.add_node(u, kind="skill")
            g_union.add_edge(c, u)

    # Fix 14 course hubs on a well-spaced ring, run spring layout around them
    pos_init = {}
    angles = np.linspace(0, 2 * np.pi, len(courses), endpoint=False)
    for c, ang in zip(courses, angles):
        pos_init[c] = (0.72 * np.cos(ang), 0.72 * np.sin(ang))
    rng = np.random.default_rng(42)
    for node in g_union.nodes():
        if node not in pos_init:
            pos_init[node] = rng.uniform(-1.0, 1.0, size=2)

    pos = nx.spring_layout(g_union, pos=pos_init, fixed=courses, k=0.33, iterations=140, seed=42)

    panels = [
        (
            axes[0, 0],
            graphs["ce_unfiltered"],
            "(a) w/o Guardrails, Caps & LLM Judge (CE >= th)",
            "Unfiltered threshold graph",
            {"accepted": "#2563EB", "filtered": "#94A3B8", "drift": "#DC2626"},
            {"accepted": 0.45, "filtered": 0.25, "drift": 0.80},
            "#B91C1C",
        ),
        (
            axes[0, 1],
            graphs["l4_wo_judge"],
            "(b) w/o LLM Judge (Layer 04 Capped + Guardrails)",
            "Pre-verification graph",
            {"accepted": "#2563EB", "pruned_l5": "#EA580C"},
            {"accepted": 0.50, "pruned_l5": 0.55},
            "#C2410C",
        ),
        (
            axes[1, 0],
            graphs["m4_full"],
            "(c) M4 Verified Only (L4 + L5 LLM Judge)",
            "TEACHES/SUPPORTS core",
            {"accepted": "#1D4ED8"},
            {"accepted": 0.65},
            "#1E40AF",
        ),
        (
            axes[1, 1],
            graphs["kg_canonical"],
            "(d) Full Proposed Pipeline (Canonical KG M4 + M5)",
            "Final Knowledge Graph",
            {"teaches": "#1E3A8A", "supports": "#0D9488"},
            {"teaches": 0.72, "supports": 0.72},
            "#0F766E",
        ),
    ]

    for ax, edge_list, title_txt, _sub, edge_colors, edge_alphas, accent_col in panels:
        ax.set_facecolor("#EFF3F8")
        g = nx.Graph()
        for c in courses:
            g.add_node(c, kind="course")
        skill_tags: dict[str, set[str]] = {}
        for c, u, tag in edge_list:
            g.add_node(u, kind="skill")
            g.add_edge(c, u, tag=tag)
            skill_tags.setdefault(u, set()).add(tag)

        # Draw edges grouped by tag so highlighted ones appear clearly on top
        for tag, col in edge_colors.items():
            sub_e = [(u, v) for u, v, d in g.edges(data=True) if d.get("tag") == tag]
            if sub_e:
                nx.draw_networkx_edges(
                    g, pos, edgelist=sub_e, ax=ax,
                    edge_color=col, alpha=edge_alphas.get(tag, 0.5),
                    width=1.4 if tag in ("drift", "pruned_l5", "teaches", "supports") else 0.75,
                )

        # Draw skill nodes
        skill_nodes = [n for n in g.nodes() if n not in courses]
        node_cols = []
        node_sizes = []
        for sn in skill_nodes:
            tags = skill_tags.get(sn, set())
            if "drift" in tags:
                node_cols.append("#DC2626")
                node_sizes.append(36)
            elif "accepted" in tags or "teaches" in tags:
                node_cols.append("#1D4ED8")
                node_sizes.append(24)
            elif "supports" in tags:
                node_cols.append("#0D9488")
                node_sizes.append(26)
            elif "pruned_l5" in tags:
                node_cols.append("#F97316")
                node_sizes.append(24)
            else:
                node_cols.append("#94A3B8")
                node_sizes.append(16)
        if skill_nodes:
            nx.draw_networkx_nodes(
                g, pos, nodelist=skill_nodes, ax=ax,
                node_color=node_cols, node_size=node_sizes, alpha=0.90, linewidths=0.3, edgecolors="white"
            )

        # Draw 14 Course hub nodes on top
        nx.draw_networkx_nodes(
            g, pos, nodelist=courses, ax=ax,
            node_color="#0F172A", node_size=125, node_shape="o", linewidths=0.9, edgecolors="white"
        )
        # Subtle numeric course IDs on hubs
        for c in courses:
            x, y = pos[c]
            ax.text(x, y, c.replace("SC", ""), fontsize=5.3, color="white", fontweight="bold", ha="center", va="center", zorder=6)

        n_esco = len(skill_nodes)
        n_edges = len(edge_list)
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_edgecolor("#CBD5E1")
            spine.set_linewidth(0.9)

        # Stats caption directly below panel matching screenshot style
        ax.text(
            0.5, -0.055,
            f"#Course: 14;   #ESCO: {n_esco};   #Relationship: {n_edges}",
            transform=ax.transAxes, ha="center", va="top", fontsize=10.5, fontweight="bold", color=accent_col
        )
        ax.text(
            0.5, -0.115,
            title_txt,
            transform=ax.transAxes, ha="center", va="top", fontsize=10.0, fontweight="bold", color="#1E293B"
        )

    # Global legend at top
    legend_handles = [
        mpatches.Patch(color="#0F172A", label="14 Specialized Courses (Block II.4)"),
        mpatches.Patch(color="#1D4ED8", label="Verified TEACHES / Accepted ESCO Concept"),
        mpatches.Patch(color="#0D9488", label="Verified SUPPORTS Concept (M5)"),
        mpatches.Patch(color="#F97316", label="Pruned by Layer 05 LLM Judge (FP Control)"),
        mpatches.Patch(color="#DC2626", label="Blocked Security / Framework Drift"),
        mpatches.Patch(color="#94A3B8", label="Overflow / Below Threshold / Capped"),
    ]
    fig.legend(
        handles=legend_handles, loc="upper center", ncol=3, frameon=True,
        facecolor="white", edgecolor="#CBD5E1", fontsize=9.2, bbox_to_anchor=(0.5, 0.99)
    )
    plt.subplots_adjust(top=0.89, bottom=0.10, left=0.03, right=0.97, hspace=0.28, wspace=0.08)

    out_path = OUT_DIR / "fig1_kg_topology_ablation.png"
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return out_path


def plot_fig2_retrieval_bars(metrics: dict) -> Path:
    """Plot grouped bar chart comparing Retrieval channels at K=5, 10, 25, 50 (like Figure 4)."""
    ret = metrics["retrieval_channel_ablation_gold78"]
    ks = [5, 10, 25, 50]
    channels = [
        ("ESCOXLMR_only", "ESCOXLM-R only", "#94A3B8", "retrieval_rrf"),
        ("BM25_only", "BM25 only", "#64748B", "retrieval_rrf"),
        ("Dense_MPNet_only", "Dense (MPNet) only", "#0D9488", "retrieval_rrf"),
        ("BM25_plus_Dense", "BM25 + Dense (2-Ch RRF)", "#1B365D", "retrieval_rrf"),
        ("Hybrid_3Ch_RRF", "Hybrid 3-Ch RRF (L02-03)", "#D97706", "retrieval_rrf"),
    ]

    fig, ax = plt.subplots(figsize=(11.5, 5.4), dpi=300)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    x = np.arange(len(ks))
    n_bars = len(channels)
    width = 0.155
    offsets = (np.arange(n_bars) - (n_bars - 1) / 2.0) * width

    for idx, (key, label, color, subkey) in enumerate(channels):
        vals = [ret[key][subkey][f"Recall@{k}"] for k in ks]
        bars = ax.bar(x + offsets[idx], vals, width=width, label=label, color=color, edgecolor="white", linewidth=0.6, zorder=3)
        for bar, val in zip(bars, vals):
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                val + 0.015,
                f"{val:.4f}",
                ha="center", va="bottom", fontsize=7.6, fontweight="bold", color="#1E293B", rotation=90 if val > 0 else 0
            )

    ax.set_xticks(x)
    ax.set_xticklabels([f"Top-K = {k}" for k in ks], fontsize=11.0, fontweight="bold", color="#1E293B")
    ax.set_ylabel("Recall@K (Gold Positives, N = 46)", fontsize=11.0, fontweight="bold", color="#1E293B")
    ax.set_ylim(0.0, 1.12)
    ax.yaxis.grid(True, linestyle="--", alpha=0.55, color="#CBD5E1", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#94A3B8")
    ax.spines["bottom"].set_color("#94A3B8")
    ax.legend(loc="upper left", ncol=3, frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=9.3)

    out_path = OUT_DIR / "fig2_retrieval_channel_ablation.png"
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return out_path


def plot_fig3_component_bars(metrics: dict) -> Path:
    """Plot grouped bar chart comparing End-to-End Component Ablations on Gold78 (P, R, F1, Acc)."""
    stage = metrics["pipeline_stage_ablation_gold78_14courses"]
    models = [
        ("RRF_Top15", "RRF Top-15\n(No CE/Cap/Judge)"),
        ("wo_RRF_Weight", "w/o RRF Weight\n(CE 1.0, Pre-Judge)"),
        ("wo_Hard_Caps", "w/o Hard Caps\n(Pre-Judge)"),
        ("wo_LLM_Judge_L4_Full", "w/o LLM Judge\n(Layer 04 Full)"),
        ("Full_Pipeline_M4_L5", "Full Pipeline\n(Proposed M4+L5)"),
    ]
    metric_keys = [
        ("Precision", "Precision", "#1B365D"),
        ("Recall", "Recall", "#0D9488"),
        ("F1", "F1-Score", "#D97706"),
        ("Accuracy", "Accuracy", "#475569"),
    ]

    fig, ax = plt.subplots(figsize=(11.5, 5.4), dpi=300)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    x = np.arange(len(models))
    width = 0.185
    offsets = (np.arange(len(metric_keys)) - (len(metric_keys) - 1) / 2.0) * width

    for idx, (mkey, mlabel, col) in enumerate(metric_keys):
        vals = [stage[mk]["metrics"][mkey] / 100.0 for mk, _ in models]
        bars = ax.bar(x + offsets[idx], vals, width=width, label=mlabel, color=col, edgecolor="white", linewidth=0.6, zorder=3)
        for bar, val in zip(bars, vals):
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                val + 0.014,
                f"{val:.4f}",
                ha="center", va="bottom", fontsize=7.8, fontweight="bold", color="#1E293B", rotation=90
            )

    ax.set_xticks(x)
    ax.set_xticklabels([lbl for _, lbl in models], fontsize=9.8, fontweight="bold", color="#1E293B")
    ax.set_ylabel("Score (II.4 Benchmark, N = 78)", fontsize=11.0, fontweight="bold", color="#1E293B")
    ax.set_ylim(0.0, 1.14)
    ax.yaxis.grid(True, linestyle="--", alpha=0.55, color="#CBD5E1", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#94A3B8")
    ax.spines["bottom"].set_color("#94A3B8")
    ax.legend(loc="upper left", ncol=4, frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=9.5)

    out_path = OUT_DIR / "fig3_component_ablation_bars.png"
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return out_path


def main() -> None:
    if not METRICS_PATH.exists():
        raise FileNotFoundError(f"Run run_ablation_study.py first; missing {METRICS_PATH}")
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    graphs = build_course_skill_graphs()
    p1 = plot_fig1_topology(graphs)
    p2 = plot_fig2_retrieval_bars(metrics)
    p3 = plot_fig3_component_bars(metrics)
    print("Generated figures:")
    for p in (p1, p2, p3):
        print(f"  {p} ({p.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
