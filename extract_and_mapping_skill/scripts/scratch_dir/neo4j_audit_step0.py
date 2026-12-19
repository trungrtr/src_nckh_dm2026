"""
Bước 0 Khảo sát: Kiểm tra trạng thái Neo4j hiện tại
"""
import os
import sys
from dotenv import load_dotenv
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")

load_dotenv(Path(r"d:\NCKH_2026\src\extract_and_mapping_skill\.env"))
from neo4j import GraphDatabase

URI  = os.getenv("NEO4J_URI")
USER = os.getenv("NEO4J_USERNAME") or os.getenv("NEO4J_USER")
PWD  = os.getenv("NEO4J_PASSWORD")
print(f"URI : {URI}")
print(f"User: {USER}")

driver = GraphDatabase.driver(URI, auth=(USER, PWD))
with driver.session() as s:
    print("\n=== 1. ALL RELATIONSHIP TYPES ===")
    rows = s.run("CALL db.relationshipTypes() YIELD relationshipType RETURN relationshipType ORDER BY relationshipType").data()
    for r in rows:
        cnt = s.run(f"MATCH ()-[r:{r['relationshipType']}]->() RETURN count(r) as c").single()["c"]
        print(f"  {r['relationshipType']:30s}: {cnt:>6}")

    print("\n=== 2. REQUIRES_SKILL importance_type breakdown ===")
    rows2 = s.run("MATCH ()-[r:REQUIRES_SKILL]->() RETURN r.importance_type AS v, count(r) AS cnt ORDER BY v").data()
    for r in rows2:
        print(f"  importance_type={r['v']!r:20}: {r['cnt']:>6}")

    print("\n=== 3. Check for already-split types ===")
    for t in ["REQUIRES_ESSENTIAL", "REQUIRES_OPTIONAL", "REQUIRES_ESSENTIAL_SKILL", "REQUIRES_OPTIONAL_SKILL"]:
        try:
            cnt = s.run(f"MATCH ()-[r:{t}]->() RETURN count(r) as c").single()["c"]
            print(f"  {t:30s}: {cnt:>6}")
        except Exception as e:
            print(f"  {t:30s}: ERROR {e}")

    print("\n=== 4. TOTAL GRAPH SUMMARY ===")
    n = s.run("MATCH (n) RETURN count(n) as c").single()["c"]
    e = s.run("MATCH ()-[r]->() RETURN count(r) as c").single()["c"]
    print(f"  Total nodes       : {n:>6}")
    print(f"  Total edges       : {e:>6}")

    print("\n=== 5. APOC availability ===")
    try:
        a = s.run("CALL apoc.help('refactor') YIELD name RETURN count(*) as c").single()["c"]
        print(f"  APOC available: YES ({a} procedures)")
    except Exception:
        print("  APOC available: NO")

driver.close()
print("\nDONE.")
