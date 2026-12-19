import json
import pandas as pd
from pathlib import Path
from collections import Counter, defaultdict

ROOT = Path(r"d:\NCKH_2026\src\httt_specialized_mapping")
EXPORT = ROOT / "data" / "export" / "final_kg_export"
TEACHES_DIR = ROOT / "data" / "03_processed" / "data_teaches_B"
SUPPORTS_DIR = ROOT / "data" / "03_processed" / "data_support_skill"

print("=" * 80)
print("              KIỂM TRA TOÀN DIỆN SỐ LIỆU VỀ CONCEPT TAG                         ")
print("=" * 80)

# 1. ConceptTag.csv
df_ct = pd.read_csv(EXPORT / "ConceptTag.csv")
print("\n1. NÚT ConceptTag (ConceptTag.csv):")
print(f"   - Tổng số nút ConceptTag duy nhất: {len(df_ct):,}")
print(f"   - Các cột thuộc tính             : {df_ct.columns.tolist()}")
print(f"   - Kiểm tra trùng lặp khóa chính  : {df_ct['normalized'].duplicated().sum()} (0 là không trùng)")
if "loai" in df_ct.columns:
    print(f"   - Phân loại (loai)               : {df_ct['loai'].value_counts().to_dict()}")

# 2. rel_HAS_CONCEPT.csv
df_hc = pd.read_csv(EXPORT / "rel_HAS_CONCEPT.csv")
print("\n2. QUAN HỆ HAS_CONCEPT (Học phần -> ConceptTag):")
print(f"   - Tổng số quan hệ HAS_CONCEPT    : {len(df_hc):,}")
print(f"   - Số học phần có quan hệ         : {df_hc['source_id'].nunique()} / 14 môn")
print(f"   - Số ConceptTag được liên kết    : {df_hc['target_id'].nunique()} / {len(df_ct)}")
print(f"   - Chi tiết số lượng ConceptTag theo từng môn học:")
counts = df_hc["source_id"].value_counts()
for c, cnt in counts.items():
    print(f"     * {c:<10}: {cnt:>3} khái niệm")

# 3. rel_EVIDENCE_FOR.csv
df_ef = pd.read_csv(EXPORT / "rel_EVIDENCE_FOR.csv")
print("\n3. QUAN HỆ EVIDENCE_FOR (ConceptTag -> Kỹ năng/Kiến thức ESCO):")
print(f"   - Tổng số quan hệ EVIDENCE_FOR   : {len(df_ef):,}")
print(f"   - Số ConceptTag tham gia làm chứng: {df_ef['source_id'].nunique()} / {len(df_ct)}")
print(f"   - Số Kỹ năng ESCO được minh chứng: {df_ef['target_id'].nunique()}")
all_valid = df_ef['source_id'].isin(df_ct['normalized']).all()
print(f"   - Kiểm tra tính hợp lệ đỉnh nguồn (thuộc ConceptTag.csv): {all_valid}")

# 4. Kiểm tra nguồn gốc trích xuất từ _concept_tags.json trong data_teaches_B
print("\n4. ĐỐI SOÁT TỪ DỮ LIỆU GỐC TRÍCH XUẤT (_concept_tags.json):")
raw_tags_total = 0
raw_evidence_total = 0
all_raw_tags = set()
for c_dir in sorted(TEACHES_DIR.iterdir()):
    if not c_dir.is_dir() or c_dir.name.startswith("_"):
        continue
    ct_file = c_dir / "_concept_tags.json"
    if ct_file.exists():
        data = json.loads(ct_file.read_text(encoding="utf-8"))
        tags = data.get("concept_tags", [])
        raw_tags_total += len(tags)
        for t in tags:
            norm = t.get("normalized")
            if norm:
                all_raw_tags.add(norm)
            ev_list = t.get("mapped_skills", t.get("evidence_for", []))
            raw_evidence_total += len(ev_list)

print(f"   - Tổng lượt trích xuất khái niệm (gồm lặp qua các môn): {raw_tags_total}")
print(f"   - Tổng số khái niệm chuẩn hóa duy nhất (set union)   : {len(all_raw_tags)}")
print(f"   - Khớp hoàn toàn với ConceptTag.csv                   : {len(all_raw_tags) == len(df_ct)}")

