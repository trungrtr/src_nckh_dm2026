"""
Bước 1: Sao lưu snapshot Neo4j trước khi migration
Lưu toàn bộ REQUIRES_SKILL (source_id, target_id, importance_type) ra CSV.
"""
import os, sys, csv
from dotenv import load_dotenv
from pathlib import Path
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8")
load_dotenv(Path(r"d:\NCKH_2026\src\extract_and_mapping_skill\.env"))
from neo4j import GraphDatabase

URI  = os.getenv("NEO4J_URI")
USER = os.getenv("NEO4J_USERNAME") or os.getenv("NEO4J_USER")
PWD  = os.getenv("NEO4J_PASSWORD")

BACKUP_DIR = Path(r"d:\NCKH_2026\src\extract_and_mapping_skill\scripts\scratch_dir\backup_before_migration")
BACKUP_DIR.mkdir(parents=True, exist_ok=True)
TS = datetime.now().strftime("%Y%m%d_%H%M%S")

driver = GraphDatabase.driver(URI, auth=(USER, PWD))

with driver.session() as s:
    print("=== BACKUP: REQUIRES_SKILL relationships ===")

    # 1. Backup all REQUIRES_SKILL
    rows = s.run(
        "MATCH (o:NgheNghiepESCO)-[r:REQUIRES_SKILL]->(k:KyNangESCO) "
        "RETURN o.occupation_uri AS src, k.skill_uri AS tgt, r.importance_type AS importance_type"
    ).data()
    out_csv = BACKUP_DIR / f"backup_REQUIRES_SKILL_{TS}.csv"
    with open(out_csv, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["src", "tgt", "importance_type"])
        w.writeheader()
        w.writerows(rows)
    print(f"  Backed up {len(rows)} REQUIRES_SKILL → {out_csv}")

    # 2. Backup counts per importance_type
    counts = s.run(
        "MATCH ()-[r:REQUIRES_SKILL]->() RETURN r.importance_type AS v, count(r) AS cnt ORDER BY v"
    ).data()
    print("  Counts by importance_type:")
    for c in counts:
        print(f"    {c['v']}: {c['cnt']}")

    # 3. Snapshot all relationship type counts
    all_rels = s.run(
        "CALL db.relationshipTypes() YIELD relationshipType "
        "RETURN relationshipType ORDER BY relationshipType"
    ).data()
    snap_csv = BACKUP_DIR / f"backup_rel_counts_{TS}.csv"
    with open(snap_csv, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["relationship_type", "count"])
        for r in all_rels:
            rt = r["relationshipType"]
            cnt = s.run(f"MATCH ()-[r:{rt}]->() RETURN count(r) as c").single()["c"]
            w.writerow([rt, cnt])
            print(f"    {rt}: {cnt}")
    print(f"  Rel count snapshot → {snap_csv}")

    total_n = s.run("MATCH (n) RETURN count(n) as c").single()["c"]
    total_e = s.run("MATCH ()-[r]->() RETURN count(r) as c").single()["c"]
    print(f"\n  Nodes: {total_n}  |  Edges: {total_e}")

driver.close()
print(f"\nBackup DONE. Files in: {BACKUP_DIR}")
