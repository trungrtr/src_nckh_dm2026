import os
import sys
import glob
import json
import pandas as pd
import traceback

# Setup paths to import from recommender_module_v2
base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(base_dir)
sys.path.append(os.path.join(base_dir, "recommender_module_v2"))

from recommender_module_v2.data.parser import (
    load_nhom_hoc_phan_csv, 
    load_hoc_phan_csv,
    load_kg_relations_csv
)
from recommender_module_v2.api import recommend_v2
from recommender_module_v2.core.models import StudentProfile
from embedding_module.scripts.scoring_interface import CareerScorer

from utils.md_parser import parse_student_markdown
from utils.filter_utils import filter_out_unnecessary_courses

def build_dynamic_kg_relations(compgcn_raw, all_courses):
    kg = {}
    course_to_knowledge = {}
    
    try:
        df_k = pd.read_csv(os.path.join(compgcn_raw, "rel_TEACHES_KNOWLEDGE.csv"))
        df_s = pd.read_csv(os.path.join(compgcn_raw, "rel_TEACHES_SKILL.csv"))
        df = pd.concat([df_k, df_s])
    except Exception as e:
        print("Error reading KG:", e)
        return {}
        
    for _, row in df.iterrows():
        c_id = str(row['source_id'])
        k_id = str(row['target_id'])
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
                if all_courses[c_b].hoc_ky_goi_y < all_courses[c_a].hoc_ky_goi_y:
                    kg[c_a].append(c_b)
                    
    return kg

def load_occupations():
    occ_csv = os.path.join(base_dir, "embedding_module", "data", "raw", "NgheNghiepESCO.csv")
    df = pd.read_csv(occ_csv)
    # Take first 30 occupations as requested
    df = df.head(30)
    occupations = []
    for _, row in df.iterrows():
        occupations.append({
            "uri": str(row['occupation_uri']),
            "name": str(row['job_title_vi']).replace("/", "-").replace("?", "")
        })
    return occupations

def run_batch_tests():
    print("--- 1. LOADING BASE DATA & FILTERING ---")
    src_dir = os.path.dirname(base_dir) # NCKH_2026/src
    compgcn_raw = os.path.join(src_dir, "final_kg_export_data")
    embedding_raw = os.path.join(base_dir, "embedding_module", "data", "raw")
    ma_ctdts = {"HTTT": "7480104", "CNTT": "7480201"}
    ctdts = {}
    all_courses_dict = {}
    kg_relations_dict = {}
    
    for ctdt_name, ma_ctdt in ma_ctdts.items():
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
        
        all_courses = filter_out_unnecessary_courses(all_courses)
        
        kg_relations = build_dynamic_kg_relations(compgcn_raw, all_courses)
        hoc_truoc_rels = load_kg_relations_csv(os.path.join(compgcn_raw, "rel_HOC_TRUOC.csv"))
        kg_relations.update(hoc_truoc_rels)
        
        ctdts[ctdt_name] = ctdt
        all_courses_dict[ctdt_name] = all_courses
        kg_relations_dict[ctdt_name] = kg_relations

    print("--- 3. CACHING SCORE MATRICES FOR OCCUPATIONS ---")
    scorer = CareerScorer(
        emb_dir=os.path.join(base_dir, "embedding_module", "data", "embeddings"),
        raw_dir=os.path.join(base_dir, "embedding_module", "data", "raw"),
        csls_k=2
    )
    
    occupations = load_occupations()
    cached_scores = {}
    for occ in occupations:
        print(f"Caching scores for: {occ['name']}")
        cached_scores[occ['name']] = scorer.get_career_scores(occ['uri'])
        
    print("--- 4. RUNNING BATCH TEST ON STUDENT CASES ---")
    student_cases_dir = os.path.dirname(base_dir) # NCKH_2026/src
    student_cases_dir = os.path.join(student_cases_dir, "markdown_cases")
    
    md_files = glob.glob(os.path.join(student_cases_dir, "**", "*.md"), recursive=True)
    print(f"Found {len(md_files)} student cases.")
    
    results_dir = os.path.join(base_dir, "outputs")
    
    success_count = 0
    error_count = 0
    
    for md_path in md_files:
        student_base = parse_student_markdown(md_path)
        ctdt_name = os.path.basename(os.path.dirname(md_path))
        print(f"\nProcessing Student: {student_base.ma_sv} | CTDT: {ctdt_name} (Current Sem: {student_base.hoc_ky_hien_tai})")
        
        # Create output directory structure: ctdt -> ma_sv
        student_out_dir = os.path.join(results_dir, ctdt_name, student_base.ma_sv)
        os.makedirs(student_out_dir, exist_ok=True)
        
        for occ in occupations:
            occ_name = occ['name']
            # print(f"  -> Target: {occ_name}")
            
            student = StudentProfile(
                ma_sv=student_base.ma_sv,
                nghe_nghiep_muc_tieu=occ_name,
                hoc_phan_da_hoc=student_base.hoc_phan_da_hoc,
                tin_chi_da_tich_luy=0,
                hoc_ky_hien_tai=student_base.hoc_ky_hien_tai,
                tc_toi_da_moi_hk=22
            )
            
            score_matrix = cached_scores[occ_name]
            
            try:
                ctdt = ctdts.get(ctdt_name)
                if not ctdt:
                    print(f"Unknown CTĐT: {ctdt_name}")
                    continue
                
                ranked_roadmaps = recommend_v2(
                    student, ctdt, all_courses_dict[ctdt_name], 
                    kg_relations_dict[ctdt_name], score_matrix
                )
                
                # Export the top roadmap
                if ranked_roadmaps:
                    top_roadmap = ranked_roadmaps[0].roadmap
                    roadmap_dict = {
                        "ma_sv": student.ma_sv,
                        "nghe_nghiep": student.nghe_nghiep_muc_tieu,
                        "cas_score": ranked_roadmaps[0].cas_score,
                        "semesters": {}
                    }
                    
                    for sem_ctx in top_roadmap.lo_trinh:
                        sem_num = sem_ctx.hoc_ky
                        roadmap_dict["semesters"][sem_num] = [
                            {"ma_hoc_phan": p.ma_hoc_phan, "ten": p.ten_hoc_phan, "ly_do": p.primary_reason()}
                            for p in sem_ctx.placements
                        ]
                        
                    safe_occ_name = "".join(x for x in occ_name if x.isalnum() or x in " ._-")
                    out_file = os.path.join(student_out_dir, f"{safe_occ_name}.json")
                    
                    with open(out_file, "w", encoding="utf-8") as f:
                        json.dump(roadmap_dict, f, ensure_ascii=False, indent=2)
                        
                    success_count += 1
                else:
                    error_count += 1
                    print(f"  [!] No roadmap generated for {student.ma_sv} - {occ_name}")
                    
            except Exception as e:
                error_count += 1
                print(f"  [ERROR] {student.ma_sv} - {occ_name}: {e}")
                # traceback.print_exc()

    print(f"\n--- BATCH TEST COMPLETE ---")
    print(f"Success: {success_count}")
    print(f"Errors: {error_count}")
    print(f"Results saved to: {results_dir}")

if __name__ == "__main__":
    run_batch_tests()
