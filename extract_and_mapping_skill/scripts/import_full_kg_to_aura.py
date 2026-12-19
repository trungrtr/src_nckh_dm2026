"""
IMPORT FULL KNOWLEDGE GRAPH TO NEO4J AURA (9 NODES & 15 RELATIONSHIPS)
================================================================================
Imports all verified Knowledge Graph nodes and relationships from CSV data to
the official Neo4j Aura Cloud instance for NCKH 2026.
================================================================================
"""

import sys, os, time
sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path
import pandas as pd
from dotenv import load_dotenv
from neo4j import GraphDatabase

BASE_DIR = Path(r"d:\NCKH_2026\src\extract_and_mapping_skill")
KG_DIR = Path(r"d:\NCKH_2026\src\final_kg_export_data")
ENV_PATH = BASE_DIR / ".env"

load_dotenv(dotenv_path=ENV_PATH)

NEO4J_URI = os.getenv("NEO4J_URI", "neo4j+s://532c6b7b.databases.neo4j.io")
NEO4J_USER = os.getenv("NEO4J_USERNAME", "532c6b7b")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "GXsSYUxHCVAIuX0e1qzudtJLzQHJfFlf0egpxzBC_-E")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "532c6b7b")

print("=" * 80)
print(f"IMPORT KNOWLEDGE GRAPH TO NEO4J AURA")
print(f"URI:      {NEO4J_URI}")
print(f"DATABASE: {NEO4J_DATABASE}")
print(f"USER:     {NEO4J_USER}")
print("=" * 80)

driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

# ------------------------------------------------------------------------------
# 1. NODE CONFIGURATION (9 Node Types)
# ------------------------------------------------------------------------------
NODE_CONFIGS = [
    {
        "label": "ChuongTrinhDaoTao",
        "file": "ChuongTrinhDaoTao.csv",
        "pk": "ma_ctdt"
    },
    {
        "label": "NhomHocPhan",
        "file": "NhomHocPhan.csv",
        "pk": "group_id"
    },
    {
        "label": "HocPhan",
        "file": "HocPhan.csv",
        "pk": "ma_hoc_phan"
    },
    {
        "label": "Bai",
        "file": "Bai.csv",
        "pk": "lesson_id"
    },
    {
        "label": "CLO",
        "file": "CLO.csv",
        "pk": "clo_id"
    },
    {
        "label": "MucTieuHocPhan",
        "file": "MucTieuHocPhan.csv",
        "pk": "mucTieu_id"
    },
    {
        "label": "ConceptTag",
        "file": "ConceptTag.csv",
        "pk": "normalized"
    },
    {
        "label": "KyNangESCO",
        "file": "KyNangESCO.csv",
        "pk": "skill_uri"
    },
    {
        "label": "NgheNghiepESCO",
        "file": "NgheNghiepESCO.csv",
        "pk": "occupation_uri"
    },
]

# ------------------------------------------------------------------------------
# 2. RELATIONSHIP CONFIGURATION (15 Relationship Types)
# ------------------------------------------------------------------------------
REL_CONFIGS = [
    {
        "rel": "HAS_COURSE",
        "file": "rel_HAS_COURSE.csv",
        "src_label": "ChuongTrinhDaoTao",
        "src_pk": "ma_ctdt",
        "tgt_label": "HocPhan",
        "tgt_pk": "ma_hoc_phan"
    },
    {
        "rel": "BELONGS_TO",
        "file": "rel_BELONGS_TO.csv",
        "src_label": "HocPhan",
        "src_pk": "ma_hoc_phan",
        "tgt_label": "NhomHocPhan",
        "tgt_pk": "group_id"
    },
    {
        "rel": "HAS_LESSON",
        "file": "rel_HAS_LESSON.csv",
        "src_label": "HocPhan",
        "src_pk": "ma_hoc_phan",
        "tgt_label": "Bai",
        "tgt_pk": "lesson_id"
    },
    {
        "rel": "HAS_CLO",
        "file": "rel_HAS_CLO.csv",
        "src_label": "HocPhan",
        "src_pk": "ma_hoc_phan",
        "tgt_label": "CLO",
        "tgt_pk": "clo_id"
    },
    {
        "rel": "HAS_OBJECTIVE",
        "file": "rel_HAS_OBJECTIVE.csv",
        "src_label": "HocPhan",
        "src_pk": "ma_hoc_phan",
        "tgt_label": "MucTieuHocPhan",
        "tgt_pk": "mucTieu_id"
    },
    {
        "rel": "TIEN_QUYET",
        "file": "rel_TIEN_QUYET.csv",
        "src_label": "HocPhan",
        "src_pk": "ma_hoc_phan",
        "tgt_label": "HocPhan",
        "tgt_pk": "ma_hoc_phan"
    },
    {
        "rel": "HOC_TRUOC",
        "file": "rel_HOC_TRUOC.csv",
        "src_label": "HocPhan",
        "src_pk": "ma_hoc_phan",
        "tgt_label": "HocPhan",
        "tgt_pk": "ma_hoc_phan"
    },
    {
        "rel": "HAS_CONCEPT",
        "file": "rel_HAS_CONCEPT.csv",
        "src_label": "HocPhan",
        "src_pk": "ma_hoc_phan",
        "tgt_label": "ConceptTag",
        "tgt_pk": "normalized"
    },
    {
        "rel": "EVIDENCE_FOR",
        "file": "rel_EVIDENCE_FOR.csv",
        "src_label": "ConceptTag",
        "src_pk": "normalized",
        "tgt_label": "KyNangESCO",
        "tgt_pk": "skill_uri"
    },
    {
        "rel": "REQUIRES_ESSENTIAL",
        "file": "rel_REQUIRES_ESSENTIAL.csv",
        "src_label": "NgheNghiepESCO",
        "src_pk": "occupation_uri",
        "tgt_label": "KyNangESCO",
        "tgt_pk": "skill_uri"
    },
    {
        "rel": "REQUIRES_OPTIONAL",
        "file": "rel_REQUIRES_OPTIONAL.csv",
        "src_label": "NgheNghiepESCO",
        "src_pk": "occupation_uri",
        "tgt_label": "KyNangESCO",
        "tgt_pk": "skill_uri"
    },
    {
        "rel": "TEACHES_SKILL",
        "file": "rel_TEACHES_SKILL.csv",
        "src_label": "HocPhan",
        "src_pk": "ma_hoc_phan",
        "tgt_label": "KyNangESCO",
        "tgt_pk": "skill_uri"
    },
    {
        "rel": "TEACHES_KNOWLEDGE",
        "file": "rel_TEACHES_KNOWLEDGE.csv",
        "src_label": "HocPhan",
        "src_pk": "ma_hoc_phan",
        "tgt_label": "KyNangESCO",
        "tgt_pk": "skill_uri"
    },
    {
        "rel": "SUPPORTS_SKILL",
        "file": "rel_SUPPORTS_SKILL.csv",
        "src_label": "HocPhan",
        "src_pk": "ma_hoc_phan",
        "tgt_label": "KyNangESCO",
        "tgt_pk": "skill_uri"
    },
    {
        "rel": "SUPPORTS_KNOWLEDGE",
        "file": "rel_SUPPORTS_KNOWLEDGE.csv",
        "src_label": "HocPhan",
        "src_pk": "ma_hoc_phan",
        "tgt_label": "KyNangESCO",
        "tgt_pk": "skill_uri"
    },
]

ARRAY_FIELDS = {"alternative_labels", "hidden_labels", "in_scheme", "pi_so", "muc_do"}

def clean_row_data(row):
    """Clean NaN and convert array strings."""
    cleaned = {}
    for k, v in row.items():
        if pd.isna(v) or v is None:
            continue
        v_str = str(v).strip()
        if not v_str:
            continue
        if k in ARRAY_FIELDS and ";" in v_str:
            cleaned[k] = [x.strip() for x in v_str.split(";") if x.strip()]
        else:
            # Check if float is an integer
            if isinstance(v, float) and v.is_integer():
                cleaned[k] = int(v)
            else:
                cleaned[k] = v
    return cleaned

def create_constraints():
    print("\n--- STEP 1: CREATING CONSTRAINTS & INDEXES ---")
    with driver.session(database=NEO4J_DATABASE) as session:
        for cfg in NODE_CONFIGS:
            label = cfg["label"]
            pk = cfg["pk"]
            constraint_name = f"constraint_{label}_{pk}"
            query = f"""
            CREATE CONSTRAINT {constraint_name} IF NOT EXISTS
            FOR (n:{label}) REQUIRE n.{pk} IS UNIQUE
            """
            session.run(query)
            print(f"  ✓ Constraint created on (:{label} {{{pk}}})")

def import_nodes():
    print("\n--- STEP 2: IMPORTING 9 NODE TYPES ---")
    BATCH_SIZE = 500
    with driver.session(database=NEO4J_DATABASE) as session:
        for cfg in NODE_CONFIGS:
            label = cfg["label"]
            file_path = KG_DIR / cfg["file"]
            pk = cfg["pk"]
            
            df = pd.read_csv(file_path)
            total = len(df)
            print(f"\nImporting (:{label}) from {cfg['file']} (Total: {total})...")
            
            # Prepare records
            records = [clean_row_data(row) for _, row in df.iterrows()]
            
            cypher = f"""
            UNWIND $batch AS row
            MERGE (n:{label} {{{pk}: row.{pk}}})
            SET n += row
            """
            
            for i in range(0, total, BATCH_SIZE):
                batch = records[i:i + BATCH_SIZE]
                session.run(cypher, batch=batch)
                print(f"  -> Imported {min(i + BATCH_SIZE, total)}/{total} nodes")
            print(f"  ✅ Completed {label}: {total} nodes.")

def import_relationships():
    print("\n--- STEP 3: IMPORTING 15 RELATIONSHIP TYPES ---")
    BATCH_SIZE = 500
    with driver.session(database=NEO4J_DATABASE) as session:
        for cfg in REL_CONFIGS:
            rel = cfg["rel"]
            file_path = KG_DIR / cfg["file"]
            src_label = cfg["src_label"]
            src_pk = cfg["src_pk"]
            tgt_label = cfg["tgt_label"]
            tgt_pk = cfg["tgt_pk"]
            
            df = pd.read_csv(file_path)
            total = len(df)
            print(f"\nImporting [:{rel}] from {cfg['file']} (Total: {total})...")
            
            # Prepare records
            records = []
            for _, row in df.iterrows():
                row_dict = clean_row_data(row)
                s_id = str(row_dict.pop("source_id", "")).strip()
                t_id = str(row_dict.pop("target_id", "")).strip()
                # remove redundant 'type' column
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

def verify_import():
    print("\n" + "=" * 80)
    print("--- STEP 4: VERIFYING IMPORT ON NEO4J AURA ---")
    print("=" * 80)
    with driver.session(database=NEO4J_DATABASE) as session:
        # Check Node Counts
        print("\n[NODE COUNTS PER LABEL]")
        node_res = session.run("""
        CALL db.labels() YIELD label
        CALL apoc.cypher.run('MATCH (n:`' + label + '`) RETURN count(n) as cnt', {}) YIELD value
        RETURN label, value.cnt as count
        ORDER BY label
        """)
        # Fallback query if apoc not enabled
        try:
            for rec in node_res:
                print(f"  - {rec['label']:20s}: {rec['count']:6d} nodes")
        except Exception:
            for cfg in NODE_CONFIGS:
                lbl = cfg["label"]
                cnt = session.run(f"MATCH (n:{lbl}) RETURN count(n) as cnt").single()["cnt"]
                print(f"  - {lbl:20s}: {cnt:6d} nodes")
                
        # Check Total Nodes
        total_nodes = session.run("MATCH (n) RETURN count(n) as total").single()["total"]
        print(f"\n  ==> TOTAL GRAPH NODES: {total_nodes:,} nodes")
        
        # Check Relationship Counts
        print("\n[RELATIONSHIP COUNTS PER TYPE]")
        for cfg in REL_CONFIGS:
            rel = cfg["rel"]
            cnt = session.run(f"MATCH ()-[r:{rel}]->() RETURN count(r) as cnt").single()["cnt"]
            print(f"  - [:{rel:22s}]: {cnt:6d} relationships")
            
        total_rels = session.run("MATCH ()-[r]->() RETURN count(r) as total").single()["total"]
        print(f"\n  ==> TOTAL GRAPH RELATIONSHIPS: {total_rels:,} relationships")

        # Test Case Study Query
        print("\n[TEST CASE STUDY QUERY ON AURA]")
        test_res = session.run("""
        MATCH (h:HocPhan {ma_hoc_phan: 'SC6241'})-[r:TEACHES_SKILL]->(s:KyNangESCO)
        OPTIONAL MATCH (occ:NgheNghiepESCO)-[req:REQUIRES_ESSENTIAL]->(s)
        RETURN h.ten_vi as course, count(distinct s) as skills_taught, count(distinct occ) as occupations_linked
        """)
        rec = test_res.single()
        print(f"  - Môn '{rec['course']}' (SC6241): {rec['skills_taught']} kỹ năng ESCO, liên kết {rec['occupations_linked']} vị trí việc làm.")

def main():
    t0 = time.time()
    create_constraints()
    import_nodes()
    import_relationships()
    verify_import()
    driver.close()
    elapsed = time.time() - t0
    print(f"\n🎉 ALL DATA PUSHED TO NEO4J AURA SUCCESSFULLY IN {elapsed:.1f} SECONDS!")

if __name__ == "__main__":
    main()
