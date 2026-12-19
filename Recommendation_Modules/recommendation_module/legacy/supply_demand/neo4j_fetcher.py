import os
import csv
from neo4j import GraphDatabase
from dotenv import load_dotenv

# Load env
env_path = r"d:\NCKH_2026\src\pipeline-data\.env"
load_dotenv(dotenv_path=env_path)

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")

EXPORT_DIR = r"d:\NCKH_2026\src\final_kg_export_data"

def export_query_to_csv(driver, query, filename, headers):
    filepath = os.path.join(EXPORT_DIR, filename)
    print(f"Đang fetch dữ liệu cho {filename}...")
    try:
        with driver.session() as session:
            result = session.run(query)
            data = [record.values() for record in result]
            
        with open(filepath, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            writer.writerows(data)
        print(f" -> Thành công: {len(data)} rows.")
    except Exception as e:
        print(f" -> Lỗi khi fetch {filename}: {e}")

def fetch_all():
    print("Connecting to Neo4j...")
    try:
        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        driver.verify_connectivity()
    except Exception as e:
        print(f"Không thể kết nối đến Neo4j. Có thể database Aura đang bị TẠM DỪNG (Paused). Vui lòng Resume lại database trên Neo4j Aura console.\nLỗi chi tiết: {e}")
        return

    # 1. Course -> TEACHES -> Skill
    query_ts = "MATCH (c:Course)-[:TEACHES_SKILL]->(s:Skill) RETURN c.ma_hoc_phan, s.skill_uri"
    export_query_to_csv(driver, query_ts, "rel_TEACHES_SKILL.csv", ["source_id", "target_id"])

    # 2. Course -> SUPPORTS -> Skill
    query_ss = "MATCH (c:Course)-[:SUPPORTS_SKILL]->(s:Skill) RETURN c.ma_hoc_phan, s.skill_uri"
    export_query_to_csv(driver, query_ss, "rel_SUPPORTS_SKILL.csv", ["source_id", "target_id"])

    # 3. Course -> TEACHES -> Knowledge
    query_tk = "MATCH (c:Course)-[:TEACHES_KNOWLEDGE]->(k:Skill) RETURN c.ma_hoc_phan, k.skill_uri"
    export_query_to_csv(driver, query_tk, "rel_TEACHES_KNOWLEDGE.csv", ["source_id", "target_id"])

    # 4. Course -> SUPPORTS -> Knowledge
    query_sk = "MATCH (c:Course)-[:SUPPORTS_KNOWLEDGE]->(k:Skill) RETURN c.ma_hoc_phan, k.skill_uri"
    export_query_to_csv(driver, query_sk, "rel_SUPPORTS_KNOWLEDGE.csv", ["source_id", "target_id"])

    # 5. Occupation -> REQUIRES -> Skill/Knowledge
    # Neo4j uses REQUIRES_ESSENTIAL_SKILL and REQUIRES_OPTIONAL_SKILL
    query_req = """
    MATCH (o:Occupation)-[r]->(s:Skill)
    WHERE type(r) = 'REQUIRES_ESSENTIAL_SKILL' OR type(r) = 'REQUIRES_OPTIONAL_SKILL'
    RETURN o.occupation_uri as source_id, 
           s.skill_uri as target_id, 
           CASE WHEN type(r) = 'REQUIRES_ESSENTIAL_SKILL' THEN 'essential' ELSE 'optional' END as relationType, 
           s.skillType as skillType
    """
    export_query_to_csv(driver, query_req, "rel_REQUIRES_SKILL.csv", ["source_id", "target_id", "relationType", "skillType"])

    driver.close()
    print("Fetch hoàn tất!")

if __name__ == "__main__":
    fetch_all()
