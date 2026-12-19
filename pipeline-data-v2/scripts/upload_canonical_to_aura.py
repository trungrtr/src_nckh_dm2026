r"""
UPLOAD CANONICAL KNOWLEDGE GRAPH TO NEW NEO4J AURA INSTANCE
================================================================================
Source: d:\NCKH_2026\src\pipeline-data-v2\data\export\final_kg_export_canonical
Target Neo4j Aura:
  URI:      neo4j+s://26e1b088.databases.neo4j.io
  DATABASE: 26e1b088
  USER:     26e1b088
================================================================================
"""

import sys, os, time
from pathlib import Path
import pandas as pd
from dotenv import load_dotenv
from neo4j import GraphDatabase

sys.stdout.reconfigure(encoding="utf-8")

CANONICAL_DIR = Path(r"d:\NCKH_2026\src\pipeline-data-v2\data\export\final_kg_export_canonical")
ENV_PATH = Path(r"d:\NCKH_2026\src\pipeline-data-v2\.env")

load_dotenv(dotenv_path=ENV_PATH)

NEO4J_URI = os.getenv("NEO4J_URI", "neo4j+s://c7690f8b.databases.neo4j.io")
NEO4J_USER = os.getenv("NEO4J_USERNAME", os.getenv("NEO4J_USER", "c7690f8b"))
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "gt7fE2RtAgRZiEB1jJAL1jr0l4qiWfgO1hqZ0l72Lcs")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "c7690f8b")

print("=" * 80)
print("UPLOAD CANONICAL KG TO NEW NEO4J AURA")
print(f"URI:      {NEO4J_URI}")
print(f"DATABASE: {NEO4J_DATABASE}")
print(f"USER:     {NEO4J_USER}")
print(f"SOURCE:   {CANONICAL_DIR}")
print("=" * 80)

driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

# ------------------------------------------------------------------------------
# 1. NODE SPECIFICATIONS (9 Node Types with dual English & Vietnamese labels)
# ------------------------------------------------------------------------------
NODE_CONFIGS = [
    {
        "labels": ["Course", "HocPhan"],
        "file": "Course.csv",
        "pk": "ma_hoc_phan"
    },
    {
        "labels": ["Skill", "KyNangESCO"],
        "file": "Skill.csv",
        "pk": "skill_uri"
    },
    {
        "labels": ["CLO"],
        "file": "CLO.csv",
        "pk": "clo_id"
    },
    {
        "labels": ["Lesson", "Bai"],
        "file": "Lesson.csv",
        "pk": "lesson_id"
    },
    {
        "labels": ["ConceptTag"],
        "file": "ConceptTag.csv",
        "pk": "normalized"
    },
    {
        "labels": ["CourseObjective", "MucTieuHocPhan"],
        "file": "CourseObjective.csv",
        "pk": "mucTieu_id"
    },
    {
        "labels": ["Program", "ChuongTrinhDaoTao"],
        "file": "Program.csv",
        "pk": "ma_ctdt"
    },
    {
        "labels": ["CourseGroup", "NhomHocPhan"],
        "file": "CourseGroup.csv",
        "pk": "group_id"
    },
    {
        "labels": ["Occupation", "NgheNghiepESCO"],
        "file": "Occupation.csv",
        "pk": "occupation_uri"
    },
]

# ------------------------------------------------------------------------------
# 2. RELATIONSHIP SPECIFICATIONS (16 Relationship Types)
# ------------------------------------------------------------------------------
REL_CONFIGS = [
    {
        "rel": "BELONGS_TO",
        "file": "rel_BELONGS_TO.csv",
        "src_label": "Course",
        "src_pk": "ma_hoc_phan",
        "tgt_label": "CourseGroup",
        "tgt_pk": "group_id"
    },
    {
        "rel": "HAS_COURSE",
        "file": "rel_HAS_COURSE.csv",
        "src_label": "Program",
        "src_pk": "ma_ctdt",
        "tgt_label": "Course",
        "tgt_pk": "ma_hoc_phan"
    },
    {
        "rel": "HAS_LESSON",
        "file": "rel_HAS_LESSON.csv",
        "src_label": "Course",
        "src_pk": "ma_hoc_phan",
        "tgt_label": "Lesson",
        "tgt_pk": "lesson_id"
    },
    {
        "rel": "HAS_CLO",
        "file": "rel_HAS_CLO.csv",
        "src_label": "Course",
        "src_pk": "ma_hoc_phan",
        "tgt_label": "CLO",
        "tgt_pk": "clo_id"
    },
    {
        "rel": "HAS_OBJECTIVE",
        "file": "rel_HAS_OBJECTIVE.csv",
        "src_label": "Course",
        "src_pk": "ma_hoc_phan",
        "tgt_label": "CourseObjective",
        "tgt_pk": "mucTieu_id"
    },
    {
        "rel": "HAS_CONCEPT",
        "file": "rel_HAS_CONCEPT.csv",
        "src_label": "Course",
        "src_pk": "ma_hoc_phan",
        "tgt_label": "ConceptTag",
        "tgt_pk": "normalized"
    },
    {
        "rel": "EVIDENCE_FOR",
        "file": "rel_EVIDENCE_FOR.csv",
        "src_label": "ConceptTag",
        "src_pk": "normalized",
        "tgt_label": "Skill",
        "tgt_pk": "skill_uri"
    },
    {
        "rel": "REQUIRES_ESSENTIAL",
        "file": "rel_REQUIRES_ESSENTIAL.csv",
        "src_label": "Occupation",
        "src_pk": "occupation_uri",
        "tgt_label": "Skill",
        "tgt_pk": "skill_uri"
    },
    {
        "rel": "REQUIRES_OPTIONAL",
        "file": "rel_REQUIRES_OPTIONAL.csv",
        "src_label": "Occupation",
        "src_pk": "occupation_uri",
        "tgt_label": "Skill",
        "tgt_pk": "skill_uri"
    },
    {
        "rel": "SUPPORTS_CLO",
        "file": "rel_SUPPORTS_CLO.csv",
        "src_label": "Lesson",
        "src_pk": "lesson_id",
        "tgt_label": "CLO",
        "tgt_pk": "clo_id"
    },
    {
        "rel": "SUPPORTS_KNOWLEDGE",
        "file": "rel_SUPPORTS_KNOWLEDGE.csv",
        "src_label": "Course",
        "src_pk": "ma_hoc_phan",
        "tgt_label": "Skill",
        "tgt_pk": "skill_uri"
    },
    {
        "rel": "SUPPORTS_SKILL",
        "file": "rel_SUPPORTS_SKILL.csv",
        "src_label": "Course",
        "src_pk": "ma_hoc_phan",
        "tgt_label": "Skill",
        "tgt_pk": "skill_uri"
    },
    {
        "rel": "TEACHES_KNOWLEDGE",
        "file": "rel_TEACHES_KNOWLEDGE.csv",
        "src_label": "Course",
        "src_pk": "ma_hoc_phan",
        "tgt_label": "Skill",
        "tgt_pk": "skill_uri"
    },
    {
        "rel": "TEACHES_SKILL",
        "file": "rel_TEACHES_SKILL.csv",
        "src_label": "Course",
        "src_pk": "ma_hoc_phan",
        "tgt_label": "Skill",
        "tgt_pk": "skill_uri"
    },
    {
        "rel": "PREREQUISITE",
        "file": "rel_PREREQUISITE.csv",
        "src_label": "Course",
        "src_pk": "ma_hoc_phan",
        "tgt_label": "Course",
        "tgt_pk": "ma_hoc_phan",
        "also_create": "TIEN_QUYET"
    },
    {
        "rel": "LEARN_BEFORE",
        "file": "rel_LEARN_BEFORE.csv",
        "src_label": "Course",
        "src_pk": "ma_hoc_phan",
        "tgt_label": "Course",
        "tgt_pk": "ma_hoc_phan",
        "also_create": "HOC_TRUOC"
    },
]

ARRAY_FIELDS = {"alternative_labels", "hidden_labels", "in_scheme", "pi_so", "muc_do"}

ID_FIELDS = {
    "ma_ctdt", "group_id", "parent_group_id", "ma_hoc_phan", "clo_id", 
    "lesson_id", "normalized", "mucTieu_id", "skill_uri", "occupation_uri",
    "source_id", "target_id", "ma_cdr_goc", "ma_muc_tieu"
}

def clean_row_data(row):
    """Clean NaN and convert semicolon delimited strings to arrays. Keep IDs as strings."""
    cleaned = {}
    for k, v in row.items():
        if pd.isna(v) or v is None:
            continue
        v_str = str(v).strip()
        if not v_str:
            continue
        if k in ID_FIELDS:
            cleaned[k] = v_str
        elif k in ARRAY_FIELDS and ";" in v_str:
            cleaned[k] = [x.strip() for x in v_str.split(";") if x.strip()]
        else:
            if isinstance(v, float) and v.is_integer():
                cleaned[k] = int(v)
            else:
                cleaned[k] = v
    return cleaned

def clear_database():
    print("\n--- STEP 0: CLEARING EXISTING GRAPH ON NEO4J AURA ---")
    with driver.session(database=NEO4J_DATABASE) as session:
        session.run("MATCH (n) DETACH DELETE n")
        print("  ✓ Cleared all existing nodes and relationships.")

def create_constraints():
    print("\n--- STEP 1: CREATING CONSTRAINTS & INDEXES ---")
    with driver.session(database=NEO4J_DATABASE) as session:
        for cfg in NODE_CONFIGS:
            pk = cfg["pk"]
            for label in cfg["labels"]:
                constraint_name = f"constraint_{label}_{pk}"
                query = f"""
                CREATE CONSTRAINT {constraint_name} IF NOT EXISTS
                FOR (n:{label}) REQUIRE n.{pk} IS UNIQUE
                """
                session.run(query)
                print(f"  ✓ Constraint created on (:{label} {{{pk}}})")

def import_nodes():
    print("\n--- STEP 2: IMPORTING 9 NODE TYPES (DUAL LABELED) ---")
    BATCH_SIZE = 500
    with driver.session(database=NEO4J_DATABASE) as session:
        for cfg in NODE_CONFIGS:
            labels_str = ":" + ":".join(cfg["labels"])
            primary_label = cfg["labels"][0]
            file_path = CANONICAL_DIR / cfg["file"]
            pk = cfg["pk"]
            
            df = pd.read_csv(file_path)
            total = len(df)
            print(f"\nImporting ({labels_str}) from {cfg['file']} (Total: {total})...")
            
            records = [clean_row_data(row) for _, row in df.iterrows()]
            
            cypher = f"""
            UNWIND $batch AS row
            MERGE (n:{primary_label} {{{pk}: row.{pk}}})
            SET n{labels_str}, n += row
            """
            
            for i in range(0, total, BATCH_SIZE):
                batch = records[i:i + BATCH_SIZE]
                session.run(cypher, batch=batch)
                print(f"  -> Imported {min(i + BATCH_SIZE, total)}/{total} nodes")
            print(f"  ✅ Completed {labels_str}: {total} nodes.")

def import_relationships():
    print("\n--- STEP 3: IMPORTING RELATIONSHIPS ---")
    BATCH_SIZE = 500
    with driver.session(database=NEO4J_DATABASE) as session:
        for cfg in REL_CONFIGS:
            rel = cfg["rel"]
            file_path = CANONICAL_DIR / cfg["file"]
            src_label = cfg["src_label"]
            src_pk = cfg["src_pk"]
            tgt_label = cfg["tgt_label"]
            tgt_pk = cfg["tgt_pk"]
            also_create = cfg.get("also_create")
            
            df = pd.read_csv(file_path)
            total = len(df)
            print(f"\nImporting [:{rel}] from {cfg['file']} (Total: {total})...")
            
            records = []
            for _, row in df.iterrows():
                row_dict = clean_row_data(row)
                s_id = str(row_dict.pop("source_id", "")).strip()
                t_id = str(row_dict.pop("target_id", "")).strip()
                row_dict.pop("type", None)
                if s_id and t_id:
                    records.append({
                        "source_id": s_id,
                        "target_id": t_id,
                        "props": row_dict
                    })
            
            cypher = f"""
            UNWIND $batch AS row
            MATCH (s:{src_label} {{{src_pk}: row.source_id}})
            MATCH (t:{tgt_label} {{{tgt_pk}: row.target_id}})
            MERGE (s)-[r:{rel}]->(t)
            SET r += row.props
            """
            
            for i in range(0, len(records), BATCH_SIZE):
                batch = records[i:i + BATCH_SIZE]
                session.run(cypher, batch=batch)
                print(f"  -> Imported {min(i + BATCH_SIZE, total)}/{total} relationships")
            print(f"  ✅ Completed {rel}: {total} relationships.")
            
            if also_create:
                print(f"  Creating alias relationship [:{also_create}]...")
                alias_cypher = f"""
                MATCH (s:{src_label})-[r:{rel}]->(t:{tgt_label})
                MERGE (s)-[r2:{also_create}]->(t)
                SET r2 += properties(r)
                """
                session.run(alias_cypher)
                print(f"  ✅ Created alias [:{also_create}].")

def verify_import():
    print("\n" + "=" * 80)
    print("--- STEP 4: VERIFYING IMPORT ON NEW NEO4J AURA ---")
    print("=" * 80)
    with driver.session(database=NEO4J_DATABASE) as session:
        print("\n[NODE COUNTS PER LABEL]")
        for cfg in NODE_CONFIGS:
            for lbl in cfg["labels"]:
                cnt = session.run(f"MATCH (n:{lbl}) RETURN count(n) as cnt").single()["cnt"]
                print(f"  - (:{lbl:22s}): {cnt:6d} nodes")
                
        total_nodes = session.run("MATCH (n) RETURN count(n) as total").single()["total"]
        print(f"\n  ==> TOTAL GRAPH UNIQUE NODES: {total_nodes:,} nodes")
        
        print("\n[RELATIONSHIP COUNTS PER TYPE]")
        for cfg in REL_CONFIGS:
            rel = cfg["rel"]
            cnt = session.run(f"MATCH ()-[r:{rel}]->() RETURN count(r) as cnt").single()["cnt"]
            print(f"  - [:{rel:22s}]: {cnt:6d} relationships")
            if cfg.get("also_create"):
                alias = cfg["also_create"]
                cnt_a = session.run(f"MATCH ()-[r:{alias}]->() RETURN count(r) as cnt").single()["cnt"]
                print(f"  - [:{alias:22s}]: {cnt_a:6d} relationships (alias)")
            
        total_rels = session.run("MATCH ()-[r]->() RETURN count(r) as total").single()["total"]
        print(f"\n  ==> TOTAL GRAPH RELATIONSHIPS: {total_rels:,} relationships")

        # Test Case Study Query
        print("\n[TEST CASE STUDY QUERY ON NEW AURA]")
        test_res = session.run("""
        MATCH (h:Course {ma_hoc_phan: 'SC6241'})-[r:TEACHES_SKILL]->(s:Skill)
        OPTIONAL MATCH (occ:Occupation)-[req:REQUIRES_ESSENTIAL]->(s)
        RETURN h.ten_vi as course, count(distinct s) as skills_taught, count(distinct occ) as occupations_linked
        """)
        rec = test_res.single()
        if rec:
            print(f"  - Course '{rec['course']}' (SC6241): {rec['skills_taught']} skills, linked to {rec['occupations_linked']} occupations.")
            
        test_compgcn_view = session.run("""
        MATCH (c:Course)-[r:HAS_OBJECTIVE]->(o:CourseObjective)
        RETURN count(distinct c) as courses_with_obj, count(r) as total_obj_edges
        """).single()
        print(f"  - Course Objectives: {test_compgcn_view['courses_with_obj']} courses with {test_compgcn_view['total_obj_edges']} objective edges.")

def main():
    t0 = time.time()
    clear_database()
    create_constraints()
    import_nodes()
    import_relationships()
    verify_import()
    driver.close()
    elapsed = time.time() - t0
    print(f"\n🎉 ALL CANONICAL DATA PUSHED TO NEW NEO4J AURA SUCCESSFULLY IN {elapsed:.1f} SECONDS!")

if __name__ == "__main__":
    main()
