import os
import sys
import csv
from neo4j import GraphDatabase
from dotenv import load_dotenv

def main():
    # Load credentials
    env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
    if not os.path.exists(env_path):
        env_path = r"d:\NCKH_2026\src\pipeline-data-v2\.env"
    load_dotenv(dotenv_path=env_path)
    
    NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    NEO4J_USER = os.getenv("NEO4J_USERNAME") or os.getenv("NEO4J_USER", "neo4j")
    NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")
    NEO4J_DATABASE = os.getenv("NEO4J_DATABASE")
    
    csv_file = r"d:\NCKH_2026\src\COMPGCN\scripts\predicted_new_relations.csv"
    if not os.path.exists(csv_file):
        print(f"Không tìm thấy file: {csv_file}")
        return

    # Read data and group by Relation_Type
    print("Reading predicted relations from CSV...")
    grouped_data = {}
    with open(csv_file, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            rel_type = row['Relation_Type']
            if rel_type not in grouped_data:
                grouped_data[rel_type] = []
            
            grouped_data[rel_type].append({
                'source_id': row['HocPhan_Ma'],
                'target_id': row['KyNang_URI'],
                'score': float(row['Score'])
            })

    print(f"Connecting to Neo4j at {NEO4J_URI}...")
    import time
    driver = None
    for attempt in range(1, 6):
        try:
            driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
            driver.verify_connectivity()
            print("Connected successfully!")
            break
        except Exception as e:
            print(f"Attempt {attempt}/5 failed: {e}. Retrying in 4s...")
            time.sleep(4)
            if attempt == 5:
                print("Could not connect to Neo4j Aura.")
                return
        
    def upload_batch(tx, rel_type, batch_data):
        query = f"""
        UNWIND $batch AS row
        MATCH (c:Course {{ma_hoc_phan: row.source_id}})
        MATCH (s:Skill {{skill_uri: row.target_id}})
        MERGE (c)-[r:{rel_type}]->(s)
        SET r.predicted = true, r.prediction_score = row.score
        """
        tx.run(query, batch=batch_data)

    session_kwargs = {"database": NEO4J_DATABASE} if NEO4J_DATABASE else {}
    with driver.session(**session_kwargs) as session:
        print("Cleaning previous predicted relations on Neo4j...")
        session.run("MATCH ()-[r {predicted: true}]->() DELETE r")
        print("Done cleaning. Uploading new predictions...")
        for rel_type, data in grouped_data.items():
            print(f"Uploading {len(data)} relations of type [{rel_type}]...")
            session.execute_write(upload_batch, rel_type, data)
            print(f" -> Thành công!")

    driver.close()
    print("\nUpload thanh cong tat ca cac quan he du doan len Neo4j Aura!")

if __name__ == "__main__":
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    main()
