"""
Bước 2: Migration Neo4j — REQUIRES_SKILL → REQUIRES_ESSENTIAL / REQUIRES_OPTIONAL
Idempotent: chạy lại không tạo trùng.
Có phần rollback.

Quy trình:
  1. Tạo REQUIRES_ESSENTIAL từ các REQUIRES_SKILL có importance_type='essential'
  2. Tạo REQUIRES_OPTIONAL từ các REQUIRES_SKILL có importance_type='optional'
  3. Kiểm tra: REQUIRES_ESSENTIAL + REQUIRES_OPTIONAL = 2436
  4. Xóa REQUIRES_SKILL cũ
  5. Xóa prop importance_type trên quan hệ mới
  6. Báo cáo kết quả

Rollback:
  Nếu cần hoàn tác, chạy phần rollback() ở cuối file.
"""
import os, sys
from dotenv import load_dotenv
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
load_dotenv(Path(r"d:\NCKH_2026\src\extract_and_mapping_skill\.env"))
from neo4j import GraphDatabase

URI  = os.getenv("NEO4J_URI")
USER = os.getenv("NEO4J_USERNAME") or os.getenv("NEO4J_USER")
PWD  = os.getenv("NEO4J_PASSWORD")

EXPECTED_TOTAL   = 2436
EXPECTED_ESSENTIAL = 846
EXPECTED_OPTIONAL  = 1590

driver = GraphDatabase.driver(URI, auth=(USER, PWD))

def count_rel(s, rel_type):
    return s.run(f"MATCH ()-[r:{rel_type}]->() RETURN count(r) as c").single()["c"]

def migrate(s):
    # -----------------------------------------------------------------------
    # GUARD: nếu REQUIRES_SKILL đã bị xóa hết → idempotent, không làm gì
    # -----------------------------------------------------------------------
    existing_rs = count_rel(s, "REQUIRES_SKILL")
    print(f"\n[GUARD] REQUIRES_SKILL hiện có: {existing_rs}")
    if existing_rs == 0:
        re = count_rel(s, "REQUIRES_ESSENTIAL")
        ro = count_rel(s, "REQUIRES_OPTIONAL")
        print(f"  REQUIRES_SKILL=0, REQUIRES_ESSENTIAL={re}, REQUIRES_OPTIONAL={ro}")
        if re + ro == EXPECTED_TOTAL:
            print("  ✓ Migration đã hoàn thành trước đó. Không làm gì thêm.")
            return True
        else:
            print(f"  ✗ Trạng thái bất thường: tổng {re+ro} != {EXPECTED_TOTAL}. Kiểm tra thủ công!")
            return False

    # -----------------------------------------------------------------------
    # STEP A: Kiểm tra giá trị nào khác essential/optional (nếu có → dừng)
    # -----------------------------------------------------------------------
    print("\n[A] Kiểm tra giá trị importance_type trong REQUIRES_SKILL...")
    anomaly = s.run(
        "MATCH ()-[r:REQUIRES_SKILL]->() "
        "WHERE r.importance_type IS NULL OR (r.importance_type <> 'essential' AND r.importance_type <> 'optional') "
        "RETURN r.importance_type AS v, count(r) AS cnt"
    ).data()
    if any(row["cnt"] > 0 for row in anomaly):
        print("  ✗ PHÁT HIỆN GIÁ TRỊ BẤT THƯỜNG:")
        for row in anomaly:
            print(f"    importance_type={row['v']!r}: {row['cnt']}")
        print("  DỪNG MIGRATION. Vui lòng xử lý thủ công.")
        return False
    print("  ✓ Chỉ có 'essential' và 'optional'. Tiếp tục...")

    # -----------------------------------------------------------------------
    # STEP B: Tạo REQUIRES_ESSENTIAL (MERGE để idempotent)
    # -----------------------------------------------------------------------
    print("\n[B] Tạo REQUIRES_ESSENTIAL (essential)...")
    s.run("""
        MATCH (o:NgheNghiepESCO)-[r:REQUIRES_SKILL]->(k:KyNangESCO)
        WHERE r.importance_type = 'essential'
        MERGE (o)-[:REQUIRES_ESSENTIAL]->(k)
    """)
    re_count = count_rel(s, "REQUIRES_ESSENTIAL")
    print(f"  REQUIRES_ESSENTIAL tạo được: {re_count} (kỳ vọng {EXPECTED_ESSENTIAL})")

    # -----------------------------------------------------------------------
    # STEP C: Tạo REQUIRES_OPTIONAL (MERGE để idempotent)
    # -----------------------------------------------------------------------
    print("\n[C] Tạo REQUIRES_OPTIONAL (optional)...")
    s.run("""
        MATCH (o:NgheNghiepESCO)-[r:REQUIRES_SKILL]->(k:KyNangESCO)
        WHERE r.importance_type = 'optional'
        MERGE (o)-[:REQUIRES_OPTIONAL]->(k)
    """)
    ro_count = count_rel(s, "REQUIRES_OPTIONAL")
    print(f"  REQUIRES_OPTIONAL tạo được: {ro_count} (kỳ vọng {EXPECTED_OPTIONAL})")

    # -----------------------------------------------------------------------
    # STEP D: Xác nhận tổng trước khi xóa
    # -----------------------------------------------------------------------
    print(f"\n[D] Xác nhận: {re_count} + {ro_count} = {re_count + ro_count} (kỳ vọng {EXPECTED_TOTAL})")
    if re_count != EXPECTED_ESSENTIAL:
        print(f"  ✗ REQUIRES_ESSENTIAL={re_count} != {EXPECTED_ESSENTIAL}. DỪNG.")
        return False
    if ro_count != EXPECTED_OPTIONAL:
        print(f"  ✗ REQUIRES_OPTIONAL={ro_count} != {EXPECTED_OPTIONAL}. DỪNG.")
        return False
    if re_count + ro_count != EXPECTED_TOTAL:
        print(f"  ✗ Tổng {re_count+ro_count} != {EXPECTED_TOTAL}. DỪNG.")
        return False
    print("  ✓ Tổng khớp. Tiến hành xóa REQUIRES_SKILL cũ...")

    # -----------------------------------------------------------------------
    # STEP E: Xóa REQUIRES_SKILL cũ (theo batch để tránh timeout)
    # -----------------------------------------------------------------------
    print("\n[E] Xóa REQUIRES_SKILL (theo batch 500)...")
    deleted = 0
    while True:
        result = s.run(
            "MATCH ()-[r:REQUIRES_SKILL]->() "
            "WITH r LIMIT 500 "
            "DELETE r "
            "RETURN count(r) as deleted"
        ).single()
        batch_del = result["deleted"] if result else 0
        deleted += batch_del
        if batch_del == 0:
            break
    remaining = count_rel(s, "REQUIRES_SKILL")
    print(f"  Đã xóa {deleted} REQUIRES_SKILL. Còn lại: {remaining}")
    if remaining != 0:
        print(f"  ✗ Vẫn còn {remaining} REQUIRES_SKILL. Kiểm tra lại!")
        return False
    print("  ✓ REQUIRES_SKILL đã bị xóa hoàn toàn.")

    # -----------------------------------------------------------------------
    # STEP F: Xóa prop importance_type trên quan hệ mới (avoid 2 sources of truth)
    # -----------------------------------------------------------------------
    # Note: REQUIRES_ESSENTIAL/OPTIONAL không có importance_type (tạo bằng MERGE không copy props)
    # nhưng ta verify và report
    print("\n[F] Kiểm tra props trên quan hệ mới...")
    re_with_prop = s.run(
        "MATCH ()-[r:REQUIRES_ESSENTIAL]->() WHERE r.importance_type IS NOT NULL RETURN count(r) as c"
    ).single()["c"]
    ro_with_prop = s.run(
        "MATCH ()-[r:REQUIRES_OPTIONAL]->() WHERE r.importance_type IS NOT NULL RETURN count(r) as c"
    ).single()["c"]
    print(f"  REQUIRES_ESSENTIAL với importance_type != NULL: {re_with_prop}")
    print(f"  REQUIRES_OPTIONAL  với importance_type != NULL: {ro_with_prop}")
    if re_with_prop > 0:
        s.run("MATCH ()-[r:REQUIRES_ESSENTIAL]->() REMOVE r.importance_type")
        print(f"  ✓ Đã xóa importance_type khỏi {re_with_prop} REQUIRES_ESSENTIAL")
    if ro_with_prop > 0:
        s.run("MATCH ()-[r:REQUIRES_OPTIONAL]->() REMOVE r.importance_type")
        print(f"  ✓ Đã xóa importance_type khỏi {ro_with_prop} REQUIRES_OPTIONAL")

    # -----------------------------------------------------------------------
    # STEP G: Báo cáo cuối
    # -----------------------------------------------------------------------
    print("\n[G] === KẾT QUẢ SAU MIGRATION ===")
    total_n = s.run("MATCH (n) RETURN count(n) as c").single()["c"]
    total_e = s.run("MATCH ()-[r]->() RETURN count(r) as c").single()["c"]
    all_rels = s.run(
        "CALL db.relationshipTypes() YIELD relationshipType "
        "RETURN relationshipType ORDER BY relationshipType"
    ).data()
    for row in all_rels:
        rt = row["relationshipType"]
        cnt = count_rel(s, rt)
        print(f"  {rt:30s}: {cnt:>6}")
    print(f"\n  TỔNG nodes  : {total_n}")
    print(f"  TỔNG edges  : {total_e}")
    print(f"\n  REQUIRES_ESSENTIAL : {count_rel(s, 'REQUIRES_ESSENTIAL')}")
    print(f"  REQUIRES_OPTIONAL  : {count_rel(s, 'REQUIRES_OPTIONAL')}")
    print(f"  REQUIRES_SKILL     : {count_rel(s, 'REQUIRES_SKILL')} (phải = 0)")
    return True


def rollback(s):
    """
    Rollback: tạo lại REQUIRES_SKILL từ backup trong Neo4j
    (dùng nếu migration thất bại sau khi đã xóa REQUIRES_SKILL)
    Cách tốt nhất: chạy lại import_httt_kg_to_neo4j.py từ đầu.
    Hoặc restore từ file backup CSV:
      scripts/scratch_dir/backup_before_migration/backup_REQUIRES_SKILL_*.csv
    """
    import csv, glob
    backup_dir = Path(r"d:\NCKH_2026\src\extract_and_mapping_skill\scripts\scratch_dir\backup_before_migration")
    backups = sorted(backup_dir.glob("backup_REQUIRES_SKILL_*.csv"))
    if not backups:
        print("Không tìm thấy file backup!")
        return
    latest = backups[-1]
    print(f"Rollback từ: {latest}")
    rows = []
    with open(latest, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            rows.append(row)

    # Xóa các quan hệ mới (nếu đã tạo)
    for t in ["REQUIRES_ESSENTIAL", "REQUIRES_OPTIONAL"]:
        cnt = count_rel(s, t)
        if cnt > 0:
            s.run(f"MATCH ()-[r:{t}]->() DELETE r")
            print(f"  Đã xóa {cnt} {t}")

    # Tạo lại REQUIRES_SKILL từ backup
    batch = [{"src": r["src"], "tgt": r["tgt"], "imp": r["importance_type"]} for r in rows]
    for i in range(0, len(batch), 500):
        s.run("""
            UNWIND $batch AS row
            MATCH (o:NgheNghiepESCO {occupation_uri: row.src})
            MATCH (k:KyNangESCO {skill_uri: row.tgt})
            MERGE (o)-[:REQUIRES_SKILL {importance_type: row.imp}]->(k)
        """, batch=batch[i:i+500])
    cnt = count_rel(s, "REQUIRES_SKILL")
    print(f"  ROLLBACK: Tạo lại {cnt} REQUIRES_SKILL.")


if __name__ == "__main__":
    import sys
    mode = sys.argv[1] if len(sys.argv) > 1 else "migrate"
    with driver.session() as s:
        if mode == "rollback":
            print("=== CHẾ ĐỘ ROLLBACK ===")
            rollback(s)
        else:
            print("=== BẮT ĐẦU MIGRATION: REQUIRES_SKILL → REQUIRES_ESSENTIAL / REQUIRES_OPTIONAL ===")
            ok = migrate(s)
            if ok:
                print("\n✓ MIGRATION THÀNH CÔNG!")
            else:
                print("\n✗ MIGRATION THẤT BẠI. Kiểm tra log trên.")
    driver.close()
