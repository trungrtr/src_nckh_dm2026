import sys
import os
import json

# Add legacy to path so we can import the old scorer
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../../legacy')))

from recommender_module_v2.data.scorer import CareerScorer

def main():
    print("Init CareerScorer...")
    
    emb_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../embedding_module/data/embeddings'))
    raw_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../embedding_module/data/raw'))
    
    scorer = CareerScorer(emb_dir=emb_dir, raw_dir=raw_dir)
    
    # Take the first 2 occupations to generate ground truth
    test_jobs = list(scorer.nn_idx_to_id.values())[:2]
    
    ground_truth = {}
    for job_id in test_jobs:
        print(f"Generating scores for {job_id}...")
        scores = scorer.get_career_scores(job_id)
        ground_truth[job_id] = scores
        
    output_path = os.path.join(os.path.dirname(__file__), "cosine_regression_truth.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(ground_truth, f, ensure_ascii=False, indent=4)
        
    print(f"Saved ground truth regression data to: {output_path}")

if __name__ == "__main__":
    main()
