import json
import pandas as pd
from pathlib import Path
from collections import defaultdict

BASE = Path(r"d:\NCKH_2026\src\pipeline-data-v2")
EXPORT = BASE / "data" / "export" / "final_kg_export_canonical"
HP_DIR = BASE / "contract" / "hoc_phan"
CTDT_7480104 = BASE / "contract" / "ctdt" / "7480104" / "CTDT_7480104.json"
CTDT_7480201 = BASE / "contract" / "ctdt" / "7480201" / "CTDT_7480201.json"

print("=" * 90)
print("   KIỂM TRA TÍNH TOÀN VẸN TRÍCH XUẤT: CONTRACT -> OUTPUT GRAPH (pipeline-data-v2)")
print("=" * 90)

# 1. Load CTDTs
courses_7480104 = {}
if CTDT_7480104.exists():
    d = json.loads(CTDT_7480104.read_text(encoding="utf-8"))
    for c in d.get("courses", []):
        m = c.get("memberships", [{}])[0]
        courses_7480104[c["ma_hoc_phan"]] = m.get("ten_hoc_phan", "")

courses_7480201 = {}
if CTDT_7480201.exists():
    d = json.loads(CTDT_7480201.read_text(encoding="utf-8"))
    for c in d.get("courses", []):
        m = c.get("memberships", [{}])[0]
        courses_7480201[c["ma_hoc_phan"]] = m.get("ten_hoc_phan", "")

print(f"\n1. CHƯƠNG TRÌNH ĐÀO TẠO (CTDT GỐC):")
print(f"   - CTDT HTTT (7480104): {len(courses_7480104)} học phần")
print(f"   - CTDT CNTT (7480201): {len(courses_7480201)} học phần")
all_ctdt_courses = set(courses_7480104.keys()).union(set(courses_7480201.keys()))
print(f"   - Tổng học phần hợp nhất từ cả 2 CTDT: {len(all_ctdt_courses)}")

# 2. Load Contract hoc_phan folders
hp_folders = {d.name: d for d in HP_DIR.iterdir() if d.is_dir()}
print(f"\n2. THƯ MỤC ĐỀ CƯƠNG HỌC PHẦN (contract/hoc_phan):")
print(f"   - Số học phần có thư mục đề cương: {len(hp_folders)}")
missing_syllabus = all_ctdt_courses - set(hp_folders.keys())
print(f"   - Số học phần trong CTDT nhưng KHÔNG có thư mục đề cương: {len(missing_syllabus)}")

# Check input contract details per folder
contract_details = {}
for code, folder in hp_folders.items():
    hp_f = folder / f"{code}__hoc_phan.json"
    mt_f = folder / f"{code}__muc_tieu.json"
    clo_f = folder / f"{code}__clo.json"
    bai_f = folder / f"{code}__bai_hoc.json"
    
    desc_vi = ""
    desc_en = ""
    if hp_f.exists():
        try:
            hp_d = json.loads(hp_f.read_text(encoding="utf-8"))
            desc_vi = hp_d.get("mo_ta_tom_tat", "") or hp_d.get("mo_ta_hoc_phan", "") or ""
            desc_en = hp_d.get("mo_ta_tom_tat_en", "") or hp_d.get("mo_ta_hoc_phan_en", "") or ""
        except: pass
        
    def get_cnt(f):
        if not f.exists(): return 0
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            records = d.get("records", []) if isinstance(d, dict) else d
            return len(records)
        except: return 0
        
    contract_details[code] = {
        "desc_vi_len": len(desc_vi.strip()),
        "desc_en_len": len(desc_en.strip()),
        "n_mt": get_cnt(mt_f),
        "n_clo": get_cnt(clo_f),
        "n_bai": get_cnt(bai_f)
    }

# 3. Load Output Graph CSVs
print(f"\n3. DỮ LIỆU ĐẦU RA KNOWLEDGE GRAPH ({EXPORT.name}):")
df_course = pd.read_csv(EXPORT / "Course.csv") if (EXPORT / "Course.csv").exists() else pd.DataFrame()
df_hobj = pd.read_csv(EXPORT / "rel_HAS_OBJECTIVE.csv") if (EXPORT / "rel_HAS_OBJECTIVE.csv").exists() else pd.DataFrame()
df_hclo = pd.read_csv(EXPORT / "rel_HAS_CLO.csv") if (EXPORT / "rel_HAS_CLO.csv").exists() else pd.DataFrame()
df_hles = pd.read_csv(EXPORT / "rel_HAS_LESSON.csv") if (EXPORT / "rel_HAS_LESSON.csv").exists() else pd.DataFrame()
df_obj = pd.read_csv(EXPORT / "CourseObjective.csv") if (EXPORT / "CourseObjective.csv").exists() else pd.DataFrame()
df_clo = pd.read_csv(EXPORT / "CLO.csv") if (EXPORT / "CLO.csv").exists() else pd.DataFrame()
df_les = pd.read_csv(EXPORT / "Lesson.csv") if (EXPORT / "Lesson.csv").exists() else pd.DataFrame()

print(f"   - Course.csv          : {len(df_course)} dòng")
print(f"   - CourseObjective.csv : {len(df_obj)} dòng")
print(f"   - CLO.csv             : {len(df_clo)} dòng")
print(f"   - Lesson.csv          : {len(df_les)} dòng")
print(f"   - rel_HAS_OBJECTIVE   : {len(df_hobj)} quan hệ")
print(f"   - rel_HAS_CLO         : {len(df_hclo)} quan hệ")
print(f"   - rel_HAS_LESSON      : {len(df_hles)} quan hệ")

# Group output by course
out_obj_by_c = df_hobj.groupby("source_id")["target_id"].count().to_dict()
out_clo_by_c = df_hclo.groupby("source_id")["target_id"].count().to_dict()
out_les_by_c = df_hles.groupby("source_id")["target_id"].count().to_dict()

# 4. Compare Input Contract vs Output Graph
print("\n" + "=" * 90)
print("4. SO SÁNH ĐỐI CHIẾU INPUT CONTRACT VS OUTPUT GRAPH CHO TỪNG HỌC PHẦN:")
print("=" * 90)

mismatches = []
zero_in_output = []

for _, row in df_course.iterrows():
    c_code = str(row["ma_hoc_phan"]).strip()
    name_vi = str(row.get("ten_vi", ""))
    desc_vi = str(row.get("mo_ta_tom_tat_vi", "")).strip()
    
    # Contract values (handle _BS if needed)
    in_info = contract_details.get(c_code, contract_details.get(f"{c_code}_BS", None))
    
    out_mt = out_obj_by_c.get(c_code, 0)
    out_clo = out_clo_by_c.get(c_code, 0)
    out_les = out_les_by_c.get(c_code, 0)
    has_desc = bool(desc_vi and desc_vi != "nan")
    
    has_zero = (out_mt == 0 or out_clo == 0 or out_les == 0 or not has_desc)
    if has_zero:
        zero_in_output.append({
            "code": c_code,
            "name": name_vi,
            "has_desc": has_desc,
            "out_mt": out_mt,
            "out_clo": out_clo,
            "out_les": out_les,
            "in_contract": bool(in_info),
            "in_mt": in_info["n_mt"] if in_info else 0,
            "in_clo": in_info["n_clo"] if in_info else 0,
            "in_bai": in_info["n_bai"] if in_info else 0,
        })
        
    if in_info:
        # Check if contract had items but output lost them
        diff_mt = in_info["n_mt"] - out_mt
        diff_clo = in_info["n_clo"] - out_clo
        diff_bai = in_info["n_bai"] - out_les
        if diff_mt != 0 or diff_clo != 0 or diff_bai != 0:
            mismatches.append({
                "code": c_code,
                "diff_mt": (in_info["n_mt"], out_mt),
                "diff_clo": (in_info["n_clo"], out_clo),
                "diff_bai": (in_info["n_bai"], out_les)
            })

print(f"\n[A] CÁC HỌC PHẦN BỊ THIẾU DỮ LIỆU Ở ĐẦU RA (0 BÀI HỌC, 0 MỤC TIÊU, 0 CLO, HOẶC THIẾU MÔ TẢ):")
print(f"Tổng số học phần bị thiếu ít nhất 1 thành phần ở đầu ra: {len(zero_in_output)} / {len(df_course)}")

df_zero = pd.DataFrame(zero_in_output)
print(f"\nPhân loại lỗi ở đầu ra:")
print(f" - Thiếu mô tả (mo_ta_tom_tat_vi rỗng): {(~df_zero['has_desc']).sum()} môn")
print(f" - Thiếu mục tiêu (out_mt == 0)       : {(df_zero['out_mt'] == 0).sum()} môn")
print(f" - Thiếu chuẩn đầu ra (out_clo == 0)   : {(df_zero['out_clo'] == 0).sum()} môn")
print(f" - Thiếu bài học (out_les == 0)       : {(df_zero['out_les'] == 0).sum()} môn")

print("\n[B] NGUYÊN NHÂN CỤ THỂ:")
# Split into: 
# Group 1: Due to missing in raw contract
missing_in_raw = df_zero[~df_zero["in_contract"]]
print(f" 1. Không có đề cương chi tiết trong hợp đồng (môn đại cương, giáo dục thể chất, quốc phòng,...): {len(missing_in_raw)} môn")

# Group 2: Present in contract but contract itself was empty
empty_in_contract = df_zero[df_zero["in_contract"]]
print(f" 2. Có đề cương trong hợp đồng nhưng bản thân file JSON đề cương gốc đã bị khuyết/rỗng: {len(empty_in_contract)} môn")
for _, r in empty_in_contract.iterrows():
    issues = []
    if not r["has_desc"]: issues.append("Thiếu mô tả")
    if r["out_mt"] == 0: issues.append(f"Mục tiêu: in={r['in_mt']}, out={r['out_mt']}")
    if r["out_clo"] == 0: issues.append(f"CLO: in={r['in_clo']}, out={r['out_clo']}")
    if r["out_les"] == 0: issues.append(f"Bài học: in={r['in_bai']}, out={r['out_les']}")
    print(f"    * {r['code']:<10} ({r['name']:<40}): {', '.join(issues)}")

print(f"\n[C] KIỂM TRA MẤT MÁT DỮ LIỆU DO TRÍCH XUẤT (EXTRACTION LOSS / PARSER BUG):")
print(f"Số môn có sự chênh lệch giữa Input Contract và Output Graph: {len(mismatches)}")
for m in mismatches:
    print(f"    * {m['code']:<10}: Mục tiêu (In={m['diff_mt'][0]}, Out={m['diff_mt'][1]}), CLO (In={m['diff_clo'][0]}, Out={m['diff_clo'][1]}), Bài học (In={m['diff_bai'][0]}, Out={m['diff_bai'][1]})")

