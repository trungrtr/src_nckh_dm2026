import sys
import os
sys.path.append(r'd:\NCKH_2026\src\Recommendation_Modules')

from recommender_module_v3.pipeline import RecommendationPipelineV3

def run_test():
    data_dir = r'd:\NCKH_2026\src\Recommendation_Modules\recommender_module_v3\data\processed'
    rules_dir = r'd:\NCKH_2026\src\Recommendation_Modules\recommender_module_v3\rules'
    
    pipeline = RecommendationPipelineV3(data_dir, rules_dir)
    
    # Mock data
    target_occupation = "http://data.europa.eu/esco/occupation/custom-102"
    current_courses = {"IT6001", "IT6002"}
    course_group_map = {
        "IT6003": "7480201_II_2",
        "IT6004": "7480201_II_2",
        "IT6205": "7480201_III",
        "IT6206": "7480201_III"
    }
    course_credits_map = {
        "IT6003": 3,
        "IT6004": 3,
        "IT6205": 2,
        "IT6206": 3
    }
    prerequisite_edges = [
        ("IT6003", "IT6004"), # IT6003 tiên quyết cho IT6004
        ("IT6004", "IT6205")
    ]
    current_sem = 4
    
    print("Khởi chạy test Pipeline v3...")
    schedule = pipeline.recommend(
        target_occupation,
        current_courses,
        course_group_map,
        course_credits_map,
        prerequisite_edges,
        current_sem
    )

if __name__ == "__main__":
    run_test()
