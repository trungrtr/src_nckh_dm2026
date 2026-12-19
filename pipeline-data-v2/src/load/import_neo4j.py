import os
import sys
import csv
from pathlib import Path
from dotenv import load_dotenv
from neo4j import GraphDatabase

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Load biến môi trường từ file .env
env_path = Path(r"d:\NCKH_2026\src\pipeline-data-v2\.env")
load_dotenv(dotenv_path=env_path)

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", os.getenv("NEO4J_USERNAME", "neo4j"))
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")

EXPORT_DIR = Path(r"d:\NCKH_2026\src\pipeline-data-v2\data\export\final_kg_export_canonical")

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

# Cấu hình Source Label và Target Label cho từng Relationship type
RELATION_MAP = {
    "BELONGS_TO": ("Course", "Program"),
    "HAS_COURSE": ("CourseGroup", "Course"),
    "HAS_CLO": ("Course", "CLO"),
    "HAS_OBJECTIVE": ("Course", "CourseObjective"),
    "HAS_LESSON": ("Course", "Lesson"),
    "PREREQUISITE": ("Course", "Course"),
    "LEARN_BEFORE": ("Course", "Course"),
    "REQUIRES_ESSENTIAL": ("Occupation", "Skill"),
    "REQUIRES_OPTIONAL": ("Occupation", "Skill"),
    "TEACHES_SKILL": ("Course", "Skill"),
    "TEACHES_KNOWLEDGE": ("Course", "Skill"),
    "SUPPORTS_SKILL": ("Course", "Skill"),
    "SUPPORTS_KNOWLEDGE": ("Course", "Skill"),
    "HAS_CONCEPT": ("Course", "ConceptTag"),
    "EVIDENCE_FOR": ("ConceptTag", "Skill")
}

# Các trường cần convert thành Mảng (Array)
ARRAY_FIELDS = {"alternative_labels", "hidden_labels", "in_scheme", "pi_so", "muc_do"}

def process_row(row):
    """Xử lý các giá trị rỗng và tách chuỗi thành mảng nếu cần."""
    processed = {}
    for k, v in row.items():
        if v is None:
            continue
        v_str = str(v).strip()
        if v_str == "":
            continue
        if k in ARRAY_FIELDS:
            processed[k] = [x.strip() for x in v_str.split(';') if x.strip()]
        else:
            processed[k] = v_str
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

def get_driver():
    # Thử kết nối với NEO4J_USER được cấu hình, nếu fail thử tiếp với 'neo4j'
    candidates = [NEO4J_USER]
    if "neo4j" not in candidates:
        candidates.append("neo4j")
        
    last_err = None
    for user in candidates:
        try:
            print(f"Connecting to Neo4j at {NEO4J_URI} as user '{user}'...")
            drv = GraphDatabase.driver(NEO4J_URI, auth=(user, NEO4J_PASSWORD))
            with drv.session() as s:
                s.run("RETURN 1").single()
            print(f"Authentication successful with user '{user}'!")
            return drv
        except Exception as e:
            last_err = e
            print(f"Failed with user '{user}': {e}")
    raise last_err

def main():
    driver = get_driver()
    
    # Check if database parameter works, else fallback to default session
    try:
        with driver.session(database=NEO4J_DATABASE) as test_s:
            test_s.run("RETURN 1").single()
        session_kwargs = {"database": NEO4J_DATABASE}
    except Exception:
        print(f"Database '{NEO4J_DATABASE}' not accessible directly, using default database.")
        session_kwargs = {}
    
    with driver.session(**session_kwargs) as session:
        session.execute_write(create_constraints)
        
        # 1. LOAD NODES
        for label, pk in NODE_CONFIG.items():
            csv_path = EXPORT_DIR / f"{label}.csv"
            if not csv_path.exists():
                print(f"Skipping {label}.csv (not found)")
                continue
                
            print(f"Loading Node: {label}...")
            batch = []
            with open(csv_path, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    batch.append(process_row(row))
                    
            chunk_size = 1000
            for i in range(0, len(batch), chunk_size):
                session.execute_write(load_nodes, label, pk, batch[i:i+chunk_size])
            print(f"-> Loaded {len(batch)} nodes [{label}].")

        # 2. LOAD RELATIONSHIPS
        rel_files = sorted(list(EXPORT_DIR.glob("rel_*.csv")))
        for rel_file in rel_files:
            rel_type = rel_file.stem.replace("rel_", "")
            if rel_type == "REQUIRES_SKILL":
                print(f"Skipping {rel_file.name} (already split into REQUIRES_ESSENTIAL and REQUIRES_OPTIONAL).")
                continue
                
            print(f"Loading Relation: {rel_type}...")
            
            batch = []
            with open(rel_file, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    source_id = row.pop('source_id', None)
                    target_id = row.pop('target_id', None)
                    row.pop('type', None)
                    
                    if not source_id or not target_id:
                        continue
                    
                    cleaned_props = process_row(row)
                    batch.append({
                        "source_id": str(source_id).strip(),
                        "target_id": str(target_id).strip(),
                        "properties": cleaned_props
                    })
            
            if not batch:
                continue

            # Tra cứu nhãn node nguồn và đích
            if rel_type in RELATION_MAP:
                source_label, target_label = RELATION_MAP[rel_type]
                source_pk = NODE_CONFIG[source_label]
                target_pk = NODE_CONFIG[target_label]
                
                query = f"""
                UNWIND $batch AS row
                MATCH (s:{source_label} {{{source_pk}: row.source_id}})
                MATCH (t:{target_label} {{{target_pk}: row.target_id}})
                MERGE (s)-[r:{rel_type}]->(t)
                SET r += row.properties
                """
            else:
                print(f"Warning: {rel_type} not in RELATION_MAP, using generic query.")
                query = f"""
                UNWIND $batch AS row
                MATCH (s) WHERE any(k in keys(s) WHERE s[k] = row.source_id)
                MATCH (t) WHERE any(k in keys(t) WHERE t[k] = row.target_id)
                MERGE (s)-[r:{rel_type}]->(t)
                SET r += row.properties
                """
            
            chunk_size = 1000
            for i in range(0, len(batch), chunk_size):
                session.execute_write(lambda tx, q, d: tx.run(q, batch=d), query, batch[i:i+chunk_size])
            print(f"-> Loaded {len(batch)} relations [{rel_type}].")
                
    driver.close()
    print("SUCCESS: KNOWLEDGE GRAPH FULLY LOADED INTO NEO4J AURA!")

if __name__ == "__main__":
    main()

