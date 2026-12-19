import os
from dotenv import load_dotenv
from neo4j import GraphDatabase

from pathlib import Path
load_dotenv(Path(__file__).resolve().parents[2] / ".env")
uri = os.getenv("NEO4J_URI")
user = os.getenv("NEO4J_USERNAME") or os.getenv("NEO4J_USER")
pwd = os.getenv("NEO4J_PASSWORD")

driver = GraphDatabase.driver(uri, auth=(user, pwd))
with driver.session() as s:
    r2 = s.run("""
        MATCH (o:NgheNghiepESCO {preferred_label: 'data analyst'})-[:REQUIRES_ESSENTIAL]->(s:KyNangESCO)
        OPTIONAL MATCH (h:HocPhan)-[:TEACHES_SKILL|TEACHES_KNOWLEDGE]->(s)
        WITH s, count(h) AS course_count
        RETURN sum(CASE WHEN course_count > 0 THEN 1 ELSE 0 END) * 1.0 / count(s) AS coverage, count(s) as total_essential
    """).single()
    print("R2 Coverage Data Analyst:", f"{r2['coverage']*100:.2f}%", f"({int(r2['coverage']*r2['total_essential'])}/{r2['total_essential']})")

    r3 = s.run("""
        MATCH (o:NgheNghiepESCO {preferred_label: 'data analyst'})-[:REQUIRES_ESSENTIAL]->(s:KyNangESCO)
        WHERE NOT (:HocPhan)-[:TEACHES_SKILL|TEACHES_KNOWLEDGE]->(s)
        RETURN count(s) as gap_count
    """).single()
    print("R3 Gap Count Data Analyst:", r3["gap_count"])
