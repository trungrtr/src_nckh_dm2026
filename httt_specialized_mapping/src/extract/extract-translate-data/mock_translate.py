
import json
from pathlib import Path
norm_root = Path("data/normalized_entities/hoc_phan")
out_root = Path("data/translated_entities/vi_en/hoc_phan")
en_root = Path("data/translated_entities/en/hoc_phan")

for src_path in norm_root.rglob("*SC6209*.json"):
    entity = json.loads(src_path.read_text(encoding="utf-8"))
    
    vi_en = entity.copy()
    vi_en["translation_status"] = "mocked"
    data = entity.get("data", {})
    vi_en["data_vi"] = data
    vi_en["data_en"] = data  # just duplicate it
    
    en_only = entity.copy()
    en_only["data"] = data
    
    rel_path = src_path.relative_to(norm_root)
    vi_en_out = out_root / rel_path
    en_out = en_root / rel_path
    
    vi_en_out.parent.mkdir(parents=True, exist_ok=True)
    en_out.parent.mkdir(parents=True, exist_ok=True)
    
    vi_en_out.write_text(json.dumps(vi_en, ensure_ascii=False, indent=2), encoding="utf-8")
    en_out.write_text(json.dumps(en_only, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Mock translated {src_path.name}")

