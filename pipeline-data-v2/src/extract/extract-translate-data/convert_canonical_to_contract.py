
import json
from pathlib import Path

source_dir = Path("data/8_canonical/syllabus")
base_target_dir = Path("../../contract/hoc_phan")

for source in source_dir.glob("COURSE_*.json"):
    course_name = source.stem.replace("COURSE_", "")
    data = json.loads(source.read_text(encoding="utf-8"))

    target_dir = base_target_dir / course_name
    target_dir.mkdir(parents=True, exist_ok=True)

    # 1. hoc_phan
    hp = data.get("hoc_phan", {})
    (target_dir / f"{course_name}__hoc_phan.json").write_text(json.dumps(hp, ensure_ascii=False, indent=2), encoding="utf-8")

    # 2. muc_tieu
    mt = data.get("muc_tieu_hoc_phan", [])
    (target_dir / f"{course_name}__muc_tieu.json").write_text(json.dumps({"records": mt}, ensure_ascii=False, indent=2), encoding="utf-8")

    # 3. clo
    clo = data.get("clo", [])
    (target_dir / f"{course_name}__clo.json").write_text(json.dumps({"records": clo}, ensure_ascii=False, indent=2), encoding="utf-8")

    # 4. bai_hoc
    bh = data.get("bai_hoc", [])
    (target_dir / f"{course_name}__bai_hoc.json").write_text(json.dumps({"records": bh}, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Generated contract files for {course_name}!")

