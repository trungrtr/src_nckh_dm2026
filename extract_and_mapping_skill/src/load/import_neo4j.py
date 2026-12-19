import os
import csv
from pathlib import Path
from dotenv import load_dotenv
from neo4j import GraphDatabase

# Load biến môi trường từ file .env
env_path = Path(r"d:\NCKH_2026\src\pipeline-data\.env")
load_dotenv(dotenv_path=env_path)

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")

EXPORT_DIR = Path(r"d:\NCKH_2026\src\pipeline-data\data\export\final_kg_export")

# Cấu hình PK cho từng Node
NODE_CONFIG = {
    "Program": "ma_ctdt",
    "CourseGroup": "group_id",
    "Course": "ma_hoc_phan",
    "CourseObjective": "mucTieu_id",
    "CLO": "clo_id",
    "Lesson": "lesson_id",
    "Occupation": "occupation_uri",
    "Skill": "skill_uri",
    "ConceptTag": "normalized"
}

# Các trường cần convert thành Mảng (Array)
ARRAY_FIELDS = {"alternative_labels", "hidden_labels", "in_scheme", "pi_so", "muc_do"}

def process_row(row):
    """Xử lý các giá trị rỗng và tách chuỗi thành mảng nếu cần."""
    processed = {}
    for k, v in row.items():
        if not v or v.strip() == "":
            continue
        if k in ARRAY_FIELDS:
            processed[k] = [x.strip() for x in v.split(';') if x.strip()]
        else:
            processed[k] = v.strip()
    return processed

def create_constraints(tx):
    print("Creating Constraints...")
    for label, pk in NODE_CONFIG.items():
        query = f"CREATE CONSTRAINT IF NOT EXISTS FOR (n:{label}) REQUIRE n.{pk} IS UNIQUE"
        tx.run(query)

def load_nodes(tx, label, pk_field, data):
    query = f"""
    UNWIND $batch AS row
    MERGE (n:{label} {{{pk_field}: row.{pk_field}}})
    SET n += row
    """
    tx.run(query, batch=data)

def main():
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    
    with driver.session() as session:
        session.execute_write(create_constraints)
        
        # 1. LOAD NODES
        for label, pk in NODE_CONFIG.items():
            csv_path = EXPORT_DIR / f"{label}.csv"
            if not csv_path.exists(): continue
                
            print(f"Đang nạp Node: {label}...")
            batch = []
            with open(csv_path, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    batch.append(process_row(row))
                    
            chunk_size = 2000
            for i in range(0, len(batch), chunk_size):
                session.execute_write(load_nodes, label, pk, batch[i:i+chunk_size])
            print(f"-> Đã nạp {len(batch)} nodes {label}.")

        # 2. LOAD RELATIONSHIPS
        for rel_file in EXPORT_DIR.glob("rel_*.csv"):
            rel_type = rel_file.stem.replace("rel_", "")
            print(f"Đang chuẩn bị nạp Relation: {rel_type}...")
            
            batch = []
            with open(rel_file, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    source_id = row.pop('source_id', None)
                    target_id = row.pop('target_id', None)
                    row.pop('type', None)
                    
                    if not source_id or not target_id: continue
                    
                    cleaned_props = process_row(row)
                    
                    # Split REQUIRES_SKILL by relationType → two distinct rel types
                    actual_rel_type = rel_type
                    if rel_type == "REQUIRES_SKILL" and "relationType" in cleaned_props:
                        if cleaned_props["relationType"] == "essential":
                            actual_rel_type = "REQUIRES_ESSENTIAL"
                        elif cleaned_props["relationType"] == "optional":
                            actual_rel_type = "REQUIRES_OPTIONAL"
                        # Remove relationType prop — the rel type itself now carries the information
                        cleaned_props.pop("relationType", None)
                            
                    batch.append({
                        "source_id": source_id,
                        "target_id": target_id,
                        "rel_type": actual_rel_type,
                        "properties": cleaned_props
                    })
            
            batches_by_type = {}
            for b in batch:
                t = b["rel_type"]
                if t not in batches_by_type: batches_by_type[t] = []
                batches_by_type[t].append(b)
                
            for t, sub_batch in batches_by_type.items():
                source_label, target_label = "Node", "Node"
                if t == "BELONGS_TO": source_label, target_label = "Course", "Program"
                elif t == "HAS_COURSE": source_label, target_label = "CourseGroup", "Course"
                elif t == "HAS_CLO": source_label, target_label = "Course", "CLO"
                elif t == "HAS_OBJECTIVE": source_label, target_label = "Course", "CourseObjective"
                elif t == "HAS_LESSON": source_label, target_label = "Course", "Lesson"
                elif t in ["PREREQUISITE", "LEARN_BEFORE"]: source_label, target_label = "Course", "Course"
                elif "REQUIRES" in t: source_label, target_label = "Occupation", "Skill"
                elif "TEACHES" in t or "SUPPORTS" in t: source_label, target_label = "Course", "Skill"
                elif t == "HAS_CONCEPT": target_label = "ConceptTag"
                elif t == "EVIDENCE_FOR": source_label, target_label = "ConceptTag", "Skill"
                
                source_pk = NODE_CONFIG.get(source_label, "id") if source_label != "Node" else "id"
                target_pk = NODE_CONFIG.get(target_label, "id") if target_label != "Node" else "id"
                
                query = f"""
                UNWIND $batch AS row
                MATCH (s:{source_label}) WHERE s.{source_pk} = row.source_id 
                MATCH (t:{target_label}) WHERE t.{target_pk} = row.target_id
                MERGE (s)-[r:{t}]->(t)
                SET r += row.properties
                """
                
                if source_label == "Node" or target_label == "Node":
                     query = f"""
                     UNWIND $batch AS row
                     MATCH (s) WHERE any(k in keys(s) WHERE s[k] = row.source_id)
                     MATCH (t) WHERE any(k in keys(t) WHERE t[k] = row.target_id)
                     MERGE (s)-[r:{t}]->(t)
                     SET r += row.properties
                     """
                
                chunk_size = 2000
                for i in range(0, len(sub_batch), chunk_size):
                    session.execute_write(lambda tx, q, d: tx.run(q, batch=d), query, sub_batch[i:i+chunk_size])
                print(f"-> Đã nạp {len(sub_batch)} relations {t}.")
                
    driver.close()
    print("HOÀN THÀNH ĐƯA LÊN KNOWLEDGE GRAPH!")

if __name__ == "__main__":
    main()
