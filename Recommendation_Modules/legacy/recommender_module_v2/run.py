import os
import sys

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(base_dir)
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from data.parser import (
    load_nhom_hoc_phan_csv, 
    load_hoc_phan_csv,
    load_kg_relations_csv
)
from core.models import StudentProfile
from api import recommend_v2, export_ranked_roadmaps_to_json

def build_dynamic_kg_relations(compgcn_raw, all_courses):
    import pandas as pd
    kg = {}
    course_to_knowledge = {}
    
    try:
        df_k = pd.read_csv(os.path.join(compgcn_raw, "rel_TEACHES_KNOWLEDGE.csv"))
        df_s = pd.read_csv(os.path.join(compgcn_raw, "rel_TEACHES_SKILL.csv"))
        df = pd.concat([df_k, df_s])
    except Exception as e:
        print("Lỗi đọc KG:", e)
        return {}
        
    for _, row in df.iterrows():
        c_id = row['source_id']
        k_id = row['target_id']
        if c_id not in course_to_knowledge:
            course_to_knowledge[c_id] = set()
        course_to_knowledge[c_id].add(k_id)
        
    for c_a in all_courses.keys():
        if c_a not in course_to_knowledge: continue
        kg[c_a] = []
        for c_b in all_courses.keys():
            if c_a == c_b or c_b not in course_to_knowledge: 
                continue
                
            shared = course_to_knowledge[c_a].intersection(course_to_knowledge[c_b])
            if shared:
                # B là bệ đỡ cho A nếu B được thiết kế học sớm hơn A
                if all_courses[c_b].hoc_ky_goi_y < all_courses[c_a].hoc_ky_goi_y:
                    kg[c_a].append(c_b)
                    
    return kg

def run_v2_real():
    print("V2: Đang load dữ liệu và Score Matrix (IWSPS)...")
    compgcn_raw = os.path.join(base_dir, "pipeline-data", "final_kg_export")
    embedding_raw = os.path.join(base_dir, "embedding_module", "data", "raw")
    
    ma_ctdt = "7480104"
    ctdt = load_nhom_hoc_phan_csv(os.path.join(compgcn_raw, "NhomHocPhan.csv"), ma_ctdt_filter=ma_ctdt)
    valid_groups = set(ctdt.keys())
    
    all_courses = load_hoc_phan_csv(
        compgcn_filepath=os.path.join(compgcn_raw, "HocPhan.csv"), 
        embedding_filepath=os.path.join(embedding_raw, "HocPhan.csv"), 
        belongs_to_path=os.path.join(compgcn_raw, "rel_BELONGS_TO.csv"),
        tien_quyet_path=os.path.join(compgcn_raw, "rel_TIEN_QUYET.csv"),
        valid_groups=valid_groups
    )
    all_courses = {k: v for k, v in all_courses.items() if v.ma_nhom in valid_groups}

    try:
        from embedding_module.scripts.scoring_interface import CareerScorer
        scorer = CareerScorer(
            emb_dir=os.path.join(base_dir, "embedding_module", "data", "embeddings"),
            raw_dir=os.path.join(base_dir, "embedding_module", "data", "raw"),
            csls_k=2
        )
        de_uri = "http://data.europa.eu/esco/occupation/custom-5a70f8a656464cdc3325d3b280646733"
        score_matrix = scorer.get_career_scores(de_uri)
    except Exception:
        import random
        score_matrix = {ma: round(random.uniform(20.0, 95.0), 2) for ma in all_courses.keys()}
        
    print("V2: Đang trích xuất Soft Dependencies từ Knowledge Graph thực tế...")
    kg_relations = build_dynamic_kg_relations(compgcn_raw, all_courses)
    hoc_truoc_rels = load_kg_relations_csv(os.path.join(compgcn_raw, "rel_HOC_TRUOC.csv"))
    kg_relations.update(hoc_truoc_rels)
    
    student = StudentProfile("SV001", "AI Engineer", [], 0, 1, 22)
    
    print("Đang chạy V2 Recommendation (Backward Chaining)...")
    ranked_roadmaps = recommend_v2(student, ctdt, all_courses, kg_relations, score_matrix)
    
    # Tạo thư mục đầu ra
    output_dir = os.path.join(os.path.dirname(__file__), "roadmap_output")
    os.makedirs(output_dir, exist_ok=True)
    
    # Xuất từng lộ trình ra 1 file riêng
    import json
    for rr in ranked_roadmaps:
        r = rr.roadmap
        roadmap_dict = {
            "rank": rr.rank,
            "cas_score": rr.cas_score,
            "label": rr.label,
            "score_detail": rr.score_detail,
            "ma_sv": r.ma_sv,
            "nghe_nghiep_muc_tieu": r.nghe_nghiep_muc_tieu,
            "tong_tin_chi_goi_y": r.tong_tin_chi_goi_y,
            "tong_tin_chi_yeu_cau": r.tong_tin_chi_yeu_cau,
            "lo_trinh": []
        }
        for plan in r.lo_trinh:
            sem_data = {
                "hoc_ky": plan.hoc_ky,
                "tong_tin_chi_ky_nay": plan.tong_tin_chi,
                "chu_de_hoc_ky": plan.semester_theme,
                "mon_hoc": []
            }
            for p in plan.placements:
                course_data = {
                    "ma_hoc_phan": p.ma_hoc_phan,
                    "ten_hoc_phan": p.ten_hoc_phan,
                    "ly_do": p.primary_reason(),
                    "so_tin_chi": all_courses[p.ma_hoc_phan].so_tin_chi if p.ma_hoc_phan in all_courses else 0,
                    "tier": all_courses[p.ma_hoc_phan].tier.value if p.ma_hoc_phan in all_courses and hasattr(all_courses[p.ma_hoc_phan].tier, "value") else "unknown",
                    "is_core_anchor": all_courses[p.ma_hoc_phan].is_core_anchor if p.ma_hoc_phan in all_courses else False,
                    "iwsps_score": round(all_courses[p.ma_hoc_phan].iwsps_score, 2) if p.ma_hoc_phan in all_courses else 0.0,
                    "final_score": round(all_courses[p.ma_hoc_phan].final_score, 2) if p.ma_hoc_phan in all_courses else 0.0,
                }
                sem_data["mon_hoc"].append(course_data)
            roadmap_dict["lo_trinh"].append(sem_data)
        
        filename = f"roadmap_{rr.rank}_{rr.label.replace(' ', '_').lower()}.json"
        filepath = os.path.join(output_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(roadmap_dict, f, ensure_ascii=False, indent=4)
        print(f"  ✅ Rank {rr.rank} [{rr.label}] CAS={rr.cas_score:.3f} → {filepath}")
    
    print(f"\nV2: Đã xuất {len(ranked_roadmaps)} lộ trình vào thư mục: {output_dir}")

if __name__ == '__main__':
    run_v2_real()
