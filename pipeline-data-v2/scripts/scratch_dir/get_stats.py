import pandas as pd
from pathlib import Path

def get_stats():
    export_dir = Path(__file__).resolve().parents[2] / "data" / "export" / "final_kg_export"
    
    # 1. & 2. Course stats
    df_course = pd.read_csv(export_dir / "Course.csv")
    total_courses = len(df_course)
    
    df_belongs = pd.read_csv(export_dir / "rel_BELONGS_TO.csv")
    # 'target_id' is program ID. Let's group by program to see how many courses each has.
    # We might need to check if courses are shared.
    shared_courses = df_belongs['source_id'].value_counts()
    num_shared = len(shared_courses[shared_courses > 1])
    
    print(f"Tổng số học phần distinct: {total_courses}")
    print(f"Số học phần dùng chung (thuộc >1 chương trình): {num_shared}")
    
    cntt_courses = df_belongs[df_belongs['target_id'].str.contains('7480201', na=False, case=False)]
    httt_courses = df_belongs[df_belongs['target_id'].str.contains('7480104', na=False, case=False)]
    print(f"Số liên kết môn thuộc CNTT (dự kiến): {len(cntt_courses)}")
    print(f"Số liên kết môn thuộc HTTT (dự kiến): {len(httt_courses)}")

    # 3. Nodes stats
    print(f"Số CLO: {len(pd.read_csv(export_dir / 'CLO.csv'))}")
    print(f"Số Lesson: {len(pd.read_csv(export_dir / 'Lesson.csv'))}")
    
    df_skill = pd.read_csv(export_dir / "Skill.csv")
    print(f"Số Skill/Knowledge ESCO: {len(df_skill)}")
    print(df_skill['skill_type'].value_counts())
    
    # 4. Triples stats
    relations = [
        "rel_HAS_COURSE.csv", "rel_BELONGS_TO.csv", "rel_HAS_CLO.csv",
        "rel_HAS_OBJECTIVE.csv", "rel_HAS_LESSON.csv", "rel_LEARN_BEFORE.csv",
        "rel_PREREQUISITE.csv", "rel_REQUIRES_SKILL.csv", "rel_TEACHES_SKILL.csv",
        "rel_TEACHES_KNOWLEDGE.csv", "rel_SUPPORTS_SKILL.csv", "rel_SUPPORTS_KNOWLEDGE.csv",
        "rel_HAS_CONCEPT.csv", "rel_EVIDENCE_FOR.csv"
    ]
    print("\n--- Số Triple từng Relation ---")
    for r in relations:
        p = export_dir / r
        if p.exists():
            print(f"{r}: {len(pd.read_csv(p))}")
        else:
            print(f"{r}: NOT FOUND")

    # 8. Example for an occupation
    print("\n--- Ví dụ Occupation -> Skill -> Course ---")
    df_occ = pd.read_csv(export_dir / "Occupation.csv")
    df_req = pd.read_csv(export_dir / "rel_REQUIRES_SKILL.csv")
    df_teach = pd.read_csv(export_dir / "rel_TEACHES_SKILL.csv")
    
    # Lấy thử 1 nghề (VD: Software Developer)
    # occ = df_occ[df_occ['preferred_label'].str.contains('software', case=False, na=False)].iloc[0]
    occ = df_occ.iloc[0] # Lấy đại 1 nghề đầu tiên
    print(f"Nghề nghiệp: {occ['preferred_label']} ({occ['occupation_uri']})")
    
    # Kỹ năng yêu cầu
    req_skills = df_req[df_req['source_id'] == occ['occupation_uri']]['target_id'].tolist()
    print(f"Yêu cầu {len(req_skills)} kỹ năng.")
    
    if len(req_skills) > 0:
        sample_skill = req_skills[0]
        skill_name = df_skill[df_skill['skill_uri'] == sample_skill]['preferred_label'].values[0]
        print(f"Kỹ năng ví dụ: {skill_name}")
        
        # Course dạy kỹ năng này
        courses_teaching = df_teach[df_teach['target_id'] == sample_skill].sort_values('retrieval_score', ascending=False)
        for _, row in courses_teaching.head(5).iterrows():
            course_name = df_course[df_course['course_id'] == row['source_id']]['name_vi'].values[0]
            print(f" - {row['source_id']} ({course_name}): Score {row['retrieval_score']}")

if __name__ == "__main__":
    get_stats()
