import json
import pandas as pd
from pathlib import Path

BASE = Path(r"d:\NCKH_2026\src\pipeline-data-v2")
EXPORT = BASE / "data" / "export" / "final_kg_export_canonical"
SRC_HP = BASE / "src" / "contract" / "hoc_phan"
OLD_HP = BASE / "contract" / "hoc_phan"

df_c = pd.read_csv(EXPORT / "Course.csv")
df_hobj = pd.read_csv(EXPORT / "rel_HAS_OBJECTIVE.csv")
df_hclo = pd.read_csv(EXPORT / "rel_HAS_CLO.csv")
df_hles = pd.read_csv(EXPORT / "rel_HAS_LESSON.csv")

ts = pd.read_csv(EXPORT / "rel_TEACHES_SKILL.csv")
tk = pd.read_csv(EXPORT / "rel_TEACHES_KNOWLEDGE.csv")
ss = pd.read_csv(EXPORT / "rel_SUPPORTS_SKILL.csv")
sk = pd.read_csv(EXPORT / "rel_SUPPORTS_KNOWLEDGE.csv")
hc = pd.read_csv(EXPORT / "rel_HAS_CONCEPT.csv")

out_obj = df_hobj.groupby("source_id")["target_id"].count().to_dict()
out_clo = df_hclo.groupby("source_id")["target_id"].count().to_dict()
out_les = df_hles.groupby("source_id")["target_id"].count().to_dict()

mapped_courses = set(ts["source_id"]).union(set(tk["source_id"])).union(set(ss["source_id"])).union(set(sk["source_id"])).union(set(hc["source_id"]))

print("=" * 95)
print("KIỂM TRA TỪNG BƯỚC: TRÍCH XUẤT VÀ GÁN NHÃN KỸ NĂNG (GĐ1 CONTRACT -> GĐ3 MAPPING)")
print("=" * 95)
print(f"Tổng số môn trong Course.csv: {len(df_c)}")
print(f"Tổng số môn tham gia ánh xạ kỹ năng (mapped): {len(mapped_courses)}")

records = []
for folder in sorted(SRC_HP.iterdir()):
    if not folder.is_dir(): continue
    hp_name = folder.name
    cid = hp_name[:-3] if hp_name.endswith("_BS") else hp_name
    
    def get_cnt(f):
        if not f.exists(): return 0
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            recs = d.get("records", []) if isinstance(d, dict) else d
            return len(recs)
        except: return 0
        
    src_mt = get_cnt(folder / f"{hp_name}__muc_tieu.json")
    src_clo = get_cnt(folder / f"{hp_name}__clo.json")
    src_bai = get_cnt(folder / f"{hp_name}__bai_hoc.json")
    
    # old counts
    old_folder = OLD_HP / hp_name if (OLD_HP / hp_name).is_dir() else (OLD_HP / cid if (OLD_HP / cid).is_dir() else None)
    old_mt = get_cnt(old_folder / f"{old_folder.name}__muc_tieu.json") if old_folder else 0
    old_clo = get_cnt(old_folder / f"{old_folder.name}__clo.json") if old_folder else 0
    old_bai = get_cnt(old_folder / f"{old_folder.name}__bai_hoc.json") if old_folder else 0
    
    n_out_mt = out_obj.get(cid, 0)
    n_out_clo = out_clo.get(cid, 0)
    n_out_bai = out_les.get(cid, 0)
    
    is_mapped = cid in mapped_courses
    
    # count mapping edges
    c_ts = len(ts[ts["source_id"] == cid])
    c_tk = len(tk[tk["source_id"] == cid])
    c_ss = len(ss[ss["source_id"] == cid])
    c_sk = len(sk[sk["source_id"] == cid])
    c_hc = len(hc[hc["source_id"] == cid])
    
    records.append({
        "cid": cid,
        "hp_name": hp_name,
        "old_mt": old_mt,
        "old_clo": old_clo,
        "src_mt": src_mt,
        "src_clo": src_clo,
        "src_bai": src_bai,
        "out_mt": n_out_mt,
        "out_clo": n_out_clo,
        "out_bai": n_out_bai,
        "is_mapped": is_mapped,
        "n_mapping_edges": c_ts + c_tk + c_ss + c_sk,
        "n_concepts": c_hc
    })

df_comp = pd.DataFrame(records)

print("\n1. CÁC HỌC PHẦN TỪNG BỊ KHUYẾT TRONG BẢN CONTRACT CŨ VÀ ĐÃ ĐƯỢC BỔ SUNG / KHẮC PHỤC:")
fixed = df_comp[(df_comp["old_clo"] == 0) | (df_comp["old_mt"] == 0)]
for _, r in fixed.iterrows():
    print(f"  * {r['cid']:<10}: Bản Cũ(MT={r['old_mt']}, CLO={r['old_clo']}) -> Bản Chuẩn src/(MT={r['src_mt']}, CLO={r['src_clo']}) -> Graph Đầu ra(MT={r['out_mt']}, CLO={r['out_clo']}, Bài={r['out_bai']}) | Mapped={r['is_mapped']} ({r['n_mapping_edges']} cạnh ESCO, {r['n_concepts']} Concepts)")

print("\n2. KIỂM TRA QUÁ TRÌNH GÁN NHÃN KỸ NĂNG (GĐ3 MAPPING):")
# Check how many courses have syllabus but are NOT mapped
not_mapped = df_comp[~df_comp["is_mapped"]]
print(f"  - Số môn có đề cương nhưng KHÔNG tham gia gán nhãn kỹ năng: {len(not_mapped)} môn")
for _, r in not_mapped.iterrows():
    print(f"    • {r['cid']:<10} ({r['hp_name']}): MT={r['out_mt']}, CLO={r['out_clo']}, Bài={r['out_bai']}")

print(f"\n  - Số môn có đề cương ĐÃ tham gia gán nhãn kỹ năng: {len(df_comp[df_comp['is_mapped']])} môn")
mapped_with_issues = df_comp[df_comp["is_mapped"] & ((df_comp["out_mt"] == 0) | (df_comp["out_clo"] == 0))]
print(f"  - Trong các môn đã gán nhãn, có môn nào bị thiếu CLO hoặc Mục tiêu hay không: {len(mapped_with_issues)} môn")
for _, r in mapped_with_issues.iterrows():
    print(f"    • {r['cid']:<10}: MT={r['out_mt']}, CLO={r['out_clo']}, Bài={r['out_bai']} | Cạnh ESCO={r['n_mapping_edges']}, Concepts={r['n_concepts']}")

