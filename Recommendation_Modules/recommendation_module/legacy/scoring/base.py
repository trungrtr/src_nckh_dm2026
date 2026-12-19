from abc import ABC, abstractmethod
from typing import Dict, List, Any

class BaseScorer(ABC):
    """
    Interface chung cho tất cả các thuật toán gợi ý (Baseline & Đề xuất).
    Đảm bảo đầu ra có định dạng chuẩn để dễ dàng so sánh và đánh giá.
    """
    
    @abstractmethod
    def score_candidates(
        self, 
        target_career_id: str, 
        state_C: List[str] = None, 
        state_M: List[str] = None,
        **kwargs
    ) -> Dict[str, float]:
        """
        Tính điểm cho tất cả các môn học ứng viên.
        
        Args:
            target_career_id (str): Mã nghề nghiệp đích (ví dụ từ ESCO).
            state_C (List[str]): Danh sách mã môn học đã hoàn thành.
            state_M (List[str]): Danh sách mã môn học bắt buộc còn lại.
            **kwargs: Các tham số bổ sung tùy thuật toán.
            
        Returns:
            Dict[str, float]: Dictionary map mã môn học (str) sang điểm số (float).
        """
        pass
