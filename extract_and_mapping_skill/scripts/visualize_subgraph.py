"""
EXPORT NEO4J SUBGRAPH VISUALIZATIONS - METHOD 3 (PYTHON)
================================================================================
Generates publication-quality Knowledge Graph visualizations:
1. Figure 1 (PNG & SVG): Detailed Case Study Subgraph Trace for SC6241 (Software Testing)
   - 5-Tier Hierarchical Structure: Course -> CLOs/Lessons -> Concepts -> ESCO Skills -> Occupations
2. Figure 2 (PNG & SVG): Multi-Course Curriculum-to-Skill Network (5 Core IT Courses)
3. Interactive HTML (Pyvis): Dynamic exploreable graph with zoom, drag, and click-to-inspect
================================================================================
"""

import sys
sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from pyvis.network import Network

# Setup paths
BASE_DIR = Path(r"d:\NCKH_2026\src\extract_and_mapping_skill")
KG_DIR = Path(r"d:\NCKH_2026\src\final_kg_export_data")
OUT_DIR = BASE_DIR / "docs" / "reports" / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

print("--- 1. LOADING KNOWLEDGE GRAPH ARTIFACTS ---")
df_hp = pd.read_csv(KG_DIR / "HocPhan.csv")
df_hclo = pd.read_csv(KG_DIR / "rel_HAS_CLO.csv")
df_clo = pd.read_csv(KG_DIR / "CLO.csv")
df_hl = pd.read_csv(KG_DIR / "rel_HAS_LESSON.csv")
df_bai = pd.read_csv(KG_DIR / "Bai.csv")
df_hcon = pd.read_csv(KG_DIR / "rel_HAS_CONCEPT.csv")
df_concept = pd.read_csv(KG_DIR / "ConceptTag.csv")
df_ev = pd.read_csv(KG_DIR / "rel_EVIDENCE_FOR.csv")
df_ts = pd.read_csv(KG_DIR / "rel_TEACHES_SKILL.csv")
df_tk = pd.read_csv(KG_DIR / "rel_TEACHES_KNOWLEDGE.csv")
df_esco = pd.read_csv(KG_DIR / "KyNangESCO.csv")
df_req = pd.read_csv(KG_DIR / "rel_REQUIRES_ESSENTIAL.csv")
df_occ = pd.read_csv(KG_DIR / "NgheNghiepESCO.csv")

uri2label = dict(zip(df_esco["skill_uri"].astype(str), df_esco["preferred_label"].astype(str)))
occ2title = dict(zip(df_occ["occupation_uri"].astype(str), df_occ["preferred_label"].astype(str)))

# ==============================================================================
# FIGURE 1: CASE STUDY SUBGRAPH FOR SC6241 (KIỂM THỬ PHẦN MỀM)
# ==============================================================================
print("--- 2. BUILDING CASE STUDY SUBGRAPH (SC6241 - SOFTWARE TESTING) ---")
G = nx.DiGraph()

# Node styling palettes (Publication grade)
COLORS = {
    "Course": "#1A365D",       # Dark Navy
    "CLO": "#C05621",          # Amber Terracotta
    "Lesson": "#6B46C1",       # Royal Purple
    "Concept": "#2B6CB0",      # Classic Slate Blue
    "ESCO_Skill": "#9B2C2C",   # Crimson Deep Red
    "Occupation": "#276749",   # Forest Green
}

# 1. Course Node
course_id = "SC6241"
course_label = "SC6241:\nSoftware Testing\n(Kiểm thử phần mềm)"
G.add_node(course_id, label=course_label, layer=0, type="Course", color=COLORS["Course"])

# 2. CLO Nodes (Layer 1)
clos_data = [
    ("SC6241_CLO_L1", "CLO L1:\nTesting Processes\n& Methods", "CLO"),
    ("SC6241_CLO_L2", "CLO L2:\nTool Execution\n& Defect Reports", "CLO"),
    ("SC6241_CLO_L3", "CLO L3:\nPractical Quality\n& Team Evaluation", "CLO"),
]
for cid, clbl, ctype in clos_data:
    G.add_node(cid, label=clbl, layer=1, type="CLO", color=COLORS["CLO"])
    G.add_edge(course_id, cid, rel="HAS_CLO", color="#C05621")

# 3. Lesson Nodes (Layer 1)
lessons_data = [
    ("SC6241_BAI_2", "Lesson 2:\nStandard Test Process\n& Documentation", "Lesson"),
    ("SC6241_BAI_3", "Lesson 3:\nBlack-box Test\nDesign Techniques", "Lesson"),
    ("SC6241_BAI_4", "Lesson 4:\nWhite-box Testing\n& Unit Test", "Lesson"),
    ("SC6241_BAI_6", "Lesson 6:\nAutomated Testing\nwith Selenium/JUnit", "Lesson"),
]
for lid, llbl, ltype in lessons_data:
    G.add_node(lid, label=llbl, layer=1, type="Lesson", color=COLORS["Lesson"])
    G.add_edge(course_id, lid, rel="HAS_LESSON", color="#6B46C1")

# 4. Technical Concepts (Layer 2)
concepts_data = [
    ("c_unit_test", "unit testing", "Concept"),
    ("c_blackbox", "black-box testing", "Concept"),
    ("c_auto_test", "automated testing", "Concept"),
    ("c_selenium", "selenium tool", "Concept"),
    ("c_test_doc", "test documentation", "Concept"),
    ("c_test_levels", "software testing levels", "Concept"),
]
for cid, clbl, ctype in concepts_data:
    G.add_node(cid, label=f"Concept:\n'{clbl}'", layer=2, type="Concept", color=COLORS["Concept"])

# Link Lessons / CLOs to Concepts
G.add_edge("SC6241_CLO_L1", "c_test_levels", rel="HAS_CONCEPT", color="#CBD5E0")
G.add_edge("SC6241_CLO_L2", "c_auto_test", rel="HAS_CONCEPT", color="#CBD5E0")
G.add_edge("SC6241_BAI_2", "c_test_doc", rel="HAS_CONCEPT", color="#CBD5E0")
G.add_edge("SC6241_BAI_3", "c_blackbox", rel="HAS_CONCEPT", color="#CBD5E0")
G.add_edge("SC6241_BAI_4", "c_unit_test", rel="HAS_CONCEPT", color="#CBD5E0")
G.add_edge("SC6241_BAI_6", "c_selenium", rel="HAS_CONCEPT", color="#CBD5E0")

# 5. Canonical ESCO Competencies (Layer 3)
esco_data = [
    ("esco_unit", "perform software\nunit testing", "ESCO_Skill"),
    ("esco_auto", "develop automated\nsoftware tests", "ESCO_Skill"),
    ("esco_doc", "provide software\ntesting documentation", "ESCO_Skill"),
    ("esco_system", "manage system\ntesting", "ESCO_Skill"),
    ("esco_levels", "levels of software\ntesting (Knowledge)", "ESCO_Skill"),
]
for eid, elbl, etype in esco_data:
    G.add_node(eid, label=f"ESCO Competency:\n{elbl}", layer=3, type="ESCO_Skill", color=COLORS["ESCO_Skill"])

# Evidence Links (Concept -> ESCO Skill)
G.add_edge("c_unit_test", "esco_unit", rel="EVIDENCE_FOR", color="#E53E3E")
G.add_edge("c_auto_test", "esco_auto", rel="EVIDENCE_FOR", color="#E53E3E")
G.add_edge("c_selenium", "esco_auto", rel="EVIDENCE_FOR", color="#E53E3E")
G.add_edge("c_test_doc", "esco_doc", rel="EVIDENCE_FOR", color="#E53E3E")
G.add_edge("c_blackbox", "esco_system", rel="EVIDENCE_FOR", color="#E53E3E")
G.add_edge("c_test_levels", "esco_levels", rel="EVIDENCE_FOR", color="#E53E3E")

# Direct Canonical Mapping Edges (Course -> ESCO Skill)
for eid, _, _ in esco_data:
    G.add_edge(course_id, eid, rel="TEACHES", color="#E2E8F0", style="dashed")

# 6. Target Occupations (Layer 4)
occ_data = [
    ("occ_tester", "Software / System\nTester", "Occupation"),
    ("occ_qa", "ICT Quality Assurance\nSpecialist", "Occupation"),
]
for oid, olbl, otype in occ_data:
    G.add_node(oid, label=f"Occupation:\n{olbl}", layer=4, type="Occupation", color=COLORS["Occupation"])

G.add_edge("occ_tester", "esco_unit", rel="REQUIRES_ESSENTIAL", color="#276749")
G.add_edge("occ_tester", "esco_auto", rel="REQUIRES_ESSENTIAL", color="#276749")
G.add_edge("occ_tester", "esco_doc", rel="REQUIRES_ESSENTIAL", color="#276749")
G.add_edge("occ_tester", "esco_system", rel="REQUIRES_ESSENTIAL", color="#276749")
G.add_edge("occ_qa", "esco_doc", rel="REQUIRES_ESSENTIAL", color="#276749")
G.add_edge("occ_qa", "esco_levels", rel="REQUIRES_ESSENTIAL", color="#276749")

# ==============================================================================
# RENDER FIGURE 1 (MATPLOTLIB & NETWORKX)
# ==============================================================================
fig, ax = plt.subplots(figsize=(19, 11), dpi=300)
fig.patch.set_facecolor('#FCFCFC')
ax.set_facecolor('#FCFCFC')

# Compute custom hierarchical coordinates
# Layers: 0 (Course: X=0), 1 (CLO/Lesson: X=2.5), 2 (Concepts: X=5.5), 3 (ESCO: X=9.0), 4 (Occ: X=12.2)
pos = {
    course_id: (0.0, 5.0),
    
    # Layer 1: CLOs & Lessons
    "SC6241_CLO_L1": (2.7, 8.5),
    "SC6241_CLO_L2": (2.7, 7.0),
    "SC6241_CLO_L3": (2.7, 5.5),
    "SC6241_BAI_2":  (2.7, 4.0),
    "SC6241_BAI_3":  (2.7, 2.5),
    "SC6241_BAI_4":  (2.7, 1.0),
    "SC6241_BAI_6":  (2.7, -0.5),
    
    # Layer 2: Concepts
    "c_test_levels": (5.8, 8.0),
    "c_auto_test":   (5.8, 6.5),
    "c_selenium":    (5.8, 5.0),
    "c_test_doc":    (5.8, 3.5),
    "c_blackbox":    (5.8, 2.0),
    "c_unit_test":   (5.8, 0.5),
    
    # Layer 3: ESCO Skills
    "esco_levels": (9.2, 7.8),
    "esco_auto":   (9.2, 5.8),
    "esco_doc":    (9.2, 3.8),
    "esco_system": (9.2, 1.8),
    "esco_unit":   (9.2, -0.2),
    
    # Layer 4: Occupations
    "occ_qa":     (12.5, 6.5),
    "occ_tester": (12.5, 2.5),
}

# Draw Layer Divider Columns (soft background bands)
layer_bands = [
    (-0.8, 0.8, "Level 0:\nCourse Entity", "#F7FAFC"),
    (1.7, 3.7, "Level 1:\nCurriculum Structure\n(CLOs & Lessons)", "#EDF2F7"),
    (4.8, 6.8, "Level 2:\nExtracted Technical\nConcepts", "#F7FAFC"),
    (8.2, 10.2, "Level 3:\nStandardized ESCO\nCompetencies", "#EDF2F7"),
    (11.5, 13.5, "Level 4:\nMarket Target\nOccupations", "#F7FAFC"),
]

for x1, x2, banner, bg_color in layer_bands:
    ax.axvspan(x1, x2, color=bg_color, alpha=0.5, zorder=0)
    ax.text((x1 + x2)/2, 9.8, banner, ha="center", va="center", fontsize=11, fontweight="bold", color="#4A5568",
            bbox=dict(boxstyle="square,pad=0.4", fc="white", ec="#CBD5E0", alpha=0.9))

# Draw Edges
for u, v, data in G.edges(data=True):
    p1 = pos[u]
    p2 = pos[v]
    rel = data.get("rel", "")
    edge_color = data.get("color", "#A0AEC0")
    style = data.get("style", "solid")
    
    if style == "dashed":
        # Draw curved subtle background connection for direct TEACHES relation
        ax.annotate("", xy=p2, xycoords='data', xytext=p1, textcoords='data',
                    arrowprops=dict(arrowstyle="-|>", color="#CBD5E0", lw=1.2, linestyle="dashed",
                                    shrinkA=18, shrinkB=18, connectionstyle="arc3,rad=-0.15"), zorder=1)
    else:
        # Standard foreground causal flow
        ax.annotate("", xy=p2, xycoords='data', xytext=p1, textcoords='data',
                    arrowprops=dict(arrowstyle="-|>", color=edge_color, lw=1.6, shrinkA=16, shrinkB=16,
                                    connectionstyle="arc3,rad=0.03"), zorder=2)

# Draw Nodes
for node, (x, y) in pos.items():
    ndata = G.nodes[node]
    label = ndata.get("label", node)
    color = ndata.get("color", "#3182CE")
    ntype = ndata.get("type", "Default")
    
    # Determine box size and style based on node type
    if ntype == "Course":
        fontsize = 10
        pad = 0.6
        ec = "#0D233A"
    elif ntype == "Occupation":
        fontsize = 9.5
        pad = 0.5
        ec = "#1C4532"
    elif ntype == "ESCO_Skill":
        fontsize = 9
        pad = 0.45
        ec = "#742A2A"
    else:
        fontsize = 8.5
        pad = 0.35
        ec = "#2D3748"
        
    ax.text(x, y, label, ha="center", va="center", fontsize=fontsize, fontweight="semibold", color="white",
            bbox=dict(boxstyle="round,pad=" + str(pad), fc=color, ec=ec, lw=1.5, alpha=0.95), zorder=3)

# Add Legend
legend_elements = [
    mpatches.Patch(facecolor=COLORS["Course"], edgecolor="#0D233A", label="Học phần (Course)"),
    mpatches.Patch(facecolor=COLORS["CLO"], edgecolor="#7B341E", label="Chuẩn đầu ra (CLO)"),
    mpatches.Patch(facecolor=COLORS["Lesson"], edgecolor="#44337A", label="Bài học (Lesson)"),
    mpatches.Patch(facecolor=COLORS["Concept"], edgecolor="#2A4365", label="Khái niệm trích xuất (ConceptTag)"),
    mpatches.Patch(facecolor=COLORS["ESCO_Skill"], edgecolor="#742A2A", label="Kỹ năng/Kiến thức ESCO"),
    mpatches.Patch(facecolor=COLORS["Occupation"], edgecolor="#1C4532", label="Nghề nghiệp mục tiêu (Occupation)"),
]
ax.legend(handles=legend_elements, loc="lower left", fontsize=10, frameon=True, facecolor="white", edgecolor="#CBD5E0", title="Node Types in Graph Architecture")

# Title and bounds
plt.title("Multi-Layer Curriculum-to-ESCO Knowledge Graph: Detailed Traceability Subgraph\n(Case Study: Course SC6241 - Software Testing / Kiểm thử phần mềm)",
          fontsize=14, fontweight="bold", pad=25, color="#1A202C")
ax.set_xlim(-1.2, 14.0)
ax.set_ylim(-1.5, 10.8)
ax.axis("off")

plt.tight_layout()
fig_png = OUT_DIR / "case_study_subgraph_sc6241.png"
fig_svg = OUT_DIR / "case_study_subgraph_sc6241.svg"
plt.savefig(fig_png, dpi=300, bbox_inches="tight")
plt.savefig(fig_svg, format="svg", bbox_inches="tight")
plt.close()
print(f"✅ Generated Figure 1 PNG: {fig_png}")
print(f"✅ Generated Figure 1 SVG: {fig_svg}")


# ==============================================================================
# FIGURE 2: MULTI-COURSE CURRICULUM-TO-SKILL NETWORK (CORE IT MAJORS)
# ==============================================================================
print("--- 3. BUILDING MULTI-COURSE SKILL NETWORK (5 CORE COURSES) ---")
fig, ax = plt.subplots(figsize=(16, 10), dpi=300)
fig.patch.set_facecolor('#FCFCFC')
ax.set_facecolor('#FCFCFC')

G_multi = nx.DiGraph()

CORE_COURSES = {
    "SC6014": "Database Fundamentals\n(Cơ sở dữ liệu)",
    "SC6206": "Database Management\nSystems (HQT CSDL)",
    "IT6204": "Software Engineering\n(Công nghệ phần mềm)",
    "SC6241": "Software Testing\n(Kiểm thử phần mềm)",
    "SC6268": "Web Application\nDevelopment (PT Web)",
}

# Positions for multi-course network: Courses on Left (X=1), Skills in Middle (X=5), Jobs on Right (X=9)
course_ys = [8.0, 6.2, 4.4, 2.6, 0.8]
pos_multi = {}

for idx, (cid, cname) in enumerate(CORE_COURSES.items()):
    G_multi.add_node(cid, label=f"[{cid}]\n{cname}", type="Course", color=COLORS["Course"])
    pos_multi[cid] = (1.2, course_ys[idx])

# Curated Representative Skills shared across these courses
CORE_SKILLS = [
    ("s_sql", "relational database design & SQL", "#9B2C2C"),
    ("s_db_admin", "maintain database systems", "#9B2C2C"),
    ("s_uml", "software design methodology (UML)", "#9B2C2C"),
    ("s_unit_test", "perform software unit testing", "#9B2C2C"),
    ("s_test_auto", "develop automated software tests", "#9B2C2C"),
    ("s_web_api", "web programming & RESTful APIs", "#9B2C2C"),
    ("s_frontend", "user interface development", "#9B2C2C"),
]
skill_ys = [8.5, 7.2, 5.7, 4.3, 2.9, 1.5, 0.1]
for idx, (sid, slbl, scolor) in enumerate(CORE_SKILLS):
    G_multi.add_node(sid, label=f"ESCO Skill:\n{slbl}", type="Skill", color=scolor)
    pos_multi[sid] = (5.5, skill_ys[idx])

# Mappings (Courses -> Skills)
course_skill_edges = [
    ("SC6014", "s_sql"),
    ("SC6206", "s_sql"),
    ("SC6206", "s_db_admin"),
    ("IT6204", "s_uml"),
    ("IT6204", "s_unit_test"),
    ("SC6241", "s_unit_test"),
    ("SC6241", "s_test_auto"),
    ("SC6268", "s_web_api"),
    ("SC6268", "s_frontend"),
    ("SC6268", "s_sql"),
]
for src, tgt in course_skill_edges:
    G_multi.add_edge(src, tgt, rel="TEACHES")

# Target Occupations (Right side)
JOBS = [
    ("job_dba", "Database Administrator\n& Data Engineer", "#276749"),
    ("job_dev", "Full-Stack Software\nDeveloper", "#276749"),
    ("job_tester", "Quality Assurance &\nSoftware Tester", "#276749"),
]
job_ys = [7.8, 4.3, 1.2]
for idx, (jid, jlbl, jcolor) in enumerate(JOBS):
    G_multi.add_node(jid, label=f"Target Profession:\n{jlbl}", type="Job", color=jcolor)
    pos_multi[jid] = (9.8, job_ys[idx])

# Skill -> Job Requirements
skill_job_edges = [
    ("job_dba", "s_sql"),
    ("job_dba", "s_db_admin"),
    ("job_dev", "s_sql"),
    ("job_dev", "s_uml"),
    ("job_dev", "s_web_api"),
    ("job_dev", "s_frontend"),
    ("job_dev", "s_unit_test"),
    ("job_tester", "s_unit_test"),
    ("job_tester", "s_test_auto"),
]
for jid, sid in skill_job_edges:
    G_multi.add_edge(jid, sid, rel="REQUIRES")

# Draw Multi-Course Network
for u, v in G_multi.edges():
    p1 = pos_multi[u]
    p2 = pos_multi[v]
    if "job" in u:
        # Job to Skill
        ax.annotate("", xy=p2, xycoords='data', xytext=p1, textcoords='data',
                    arrowprops=dict(arrowstyle="-|>", color="#2F855A", lw=1.5, shrinkA=18, shrinkB=18, connectionstyle="arc3,rad=0.03"))
    else:
        # Course to Skill
        ax.annotate("", xy=p2, xycoords='data', xytext=p1, textcoords='data',
                    arrowprops=dict(arrowstyle="-|>", color="#3182CE", lw=1.5, shrinkA=18, shrinkB=18, connectionstyle="arc3,rad=-0.02"))

for node, (x, y) in pos_multi.items():
    ndata = G_multi.nodes[node]
    label = ndata.get("label", node)
    color = ndata.get("color", "#3182CE")
    ntype = ndata.get("type")
    
    pad = 0.5 if ntype in ["Course", "Job"] else 0.4
    fs = 9.5 if ntype in ["Course", "Job"] else 9.0
    ax.text(x, y, label, ha="center", va="center", fontsize=fs, fontweight="semibold", color="white",
            bbox=dict(boxstyle="round,pad=" + str(pad), fc=color, ec="#2D3748", lw=1.5, alpha=0.95), zorder=3)

# Column Labels
ax.text(1.2, 9.4, "CURRICULUM MODULES\n(Core IT Courses)", ha="center", va="center", fontsize=11, fontweight="bold", color="#1A365D",
        bbox=dict(boxstyle="square,pad=0.4", fc="white", ec="#CBD5E0"))
ax.text(5.5, 9.4, "CANONICAL ESCO COMPETENCIES\n(Cross-Disciplinary Skills)", ha="center", va="center", fontsize=11, fontweight="bold", color="#9B2C2C",
        bbox=dict(boxstyle="square,pad=0.4", fc="white", ec="#CBD5E0"))
ax.text(9.8, 9.4, "TARGET PROFESSIONS\n(Market Alignment)", ha="center", va="center", fontsize=11, fontweight="bold", color="#276749",
        bbox=dict(boxstyle="square,pad=0.4", fc="white", ec="#CBD5E0"))

plt.title("Cross-Course Knowledge Graph: Alignment from Core Computing Curriculum to ESCO Occupations",
          fontsize=14, fontweight="bold", pad=25, color="#1A202C")
ax.set_xlim(-0.2, 11.2)
ax.set_ylim(-0.8, 10.2)
ax.axis("off")

plt.tight_layout()
fig2_png = OUT_DIR / "httt_core_courses_skill_network.png"
fig2_svg = OUT_DIR / "httt_core_courses_skill_network.svg"
plt.savefig(fig2_png, dpi=300, bbox_inches="tight")
plt.savefig(fig2_svg, format="svg", bbox_inches="tight")
plt.close()
print(f"✅ Generated Figure 2 PNG: {fig2_png}")
print(f"✅ Generated Figure 2 SVG: {fig2_svg}")


# ==============================================================================
# 3. INTERACTIVE HTML GRAPH (PYVIS)
# ==============================================================================
print("--- 4. BUILDING INTERACTIVE DYNAMIC HTML GRAPH (PYVIS) ---")
net = Network(height="800px", width="100%", directed=True, bgcolor="#1A202C", font_color="white")
net.barnes_hut(gravity=-3000, central_gravity=0.3, spring_length=120, spring_strength=0.05, damping=0.09)

# Add all nodes to pyvis network
for node, (x, y) in pos.items():
    ndata = G.nodes[node]
    label = ndata.get("label", node).replace("\n", " ")
    color = ndata.get("color", "#3182CE")
    ntype = ndata.get("type", "Node")
    
    size = 35 if ntype == "Course" else (28 if ntype == "Occupation" else (24 if ntype == "ESCO_Skill" else 18))
    title = f"<b>Type:</b> {ntype}<br><b>ID:</b> {node}<br><b>Label:</b> {label}"
    net.add_node(node, label=label, color=color, size=size, title=title, group=ntype)

# Add all edges
for u, v, data in G.edges(data=True):
    rel = data.get("rel", "")
    color = data.get("color", "#A0AEC0")
    dashed = data.get("style") == "dashed"
    net.add_edge(u, v, label=rel, color=color, dashes=dashed, arrows="to")

html_path = OUT_DIR / "interactive_graph_sc6241.html"
net.save_graph(str(html_path))
print(f"✅ Generated Interactive HTML: {html_path}")

print("\n--- ALL VISUALIZATIONS GENERATED SUCCESSFULLY! ---")
