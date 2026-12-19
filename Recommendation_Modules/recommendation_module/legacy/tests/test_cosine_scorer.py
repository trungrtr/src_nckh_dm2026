import os
import json
import unittest

from recommendation_module.legacy.scoring.cosine_scorer import CosineScorer

class TestCosineScorer(unittest.TestCase):
    def setUp(self):
        self.scorer = CosineScorer()
        truth_path = os.path.join(os.path.dirname(__file__), "cosine_regression_truth.json")
        with open(truth_path, "r", encoding="utf-8") as f:
            self.ground_truth = json.load(f)

    def test_regression(self):
        for job_id, expected_scores in self.ground_truth.items():
            actual_scores = self.scorer.score_candidates(target_career_id=job_id)
            
            # Check length
            self.assertEqual(len(actual_scores), len(expected_scores), f"Mismatch in number of courses for {job_id}")
            
            # Check individual scores
            for course_id, expected_score in expected_scores.items():
                self.assertIn(course_id, actual_scores, f"Course {course_id} missing in actual scores for {job_id}")
                actual_score = actual_scores[course_id]
                # Compare floating point with small delta due to potential differences in float repr
                self.assertAlmostEqual(actual_score, expected_score, places=2, 
                                       msg=f"Score mismatch for job {job_id}, course {course_id}")

if __name__ == '__main__':
    unittest.main()
