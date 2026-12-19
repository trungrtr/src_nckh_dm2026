def is_necessary_course(ten_hoc_phan: str, ma_nhom: str) -> bool:
    """Trả về False nếu là môn thuộc các nhóm ngôn ngữ, thể chất, nghệ thuật, quốc phòng"""
    name_lower = ten_hoc_phan.lower()
    
    # Danh sách từ khóa nhận diện các khối môn cần loại bỏ
    blacklist_keywords = [
        "tiếng anh", "tiếng nhật", "tiếng trung", "tiếng pháp", "ngôn ngữ",  # Ngoại ngữ
        "giáo dục thể chất", "bóng đá", "bóng chuyền", "bóng rổ", "tennis", 
        "bơi lội", "cầu lông", "võ", "pencak silat", "taekwondo", "đá cầu", # Thể chất
        "quốc phòng", "an ninh", "quân sự", "đường lối",                      # QP-AN
        "âm nhạc", "mĩ thuật", "mỹ thuật", "nghệ thuật", "thẩm mỹ",           # Nghệ thuật
        "triết học", "mác-lênin", "tư tưởng hồ chí minh", "lịch sử đảng"      # Triết học đại cương
    ]
    
    for kw in blacklist_keywords:
        if kw in name_lower:
            return False
            
    # Lọc bằng mã nhóm nếu Khung CTĐT có quy định (Ví dụ TCNNNK là Tự chọn Ngoại Ngữ)
    blacklist_group_ids = ["_TCNN", "GDTC", "GDQP", "TCNNNK"]
    if any(grp in ma_nhom for grp in blacklist_group_ids):
        return False
        
    return True

def filter_out_unnecessary_courses(all_courses: dict):
    """Xóa các môn không cần thiết ra khỏi hệ thống đề xuất"""
    filtered_courses = {}
    for ma_hp, course in all_courses.items():
        # Loại bỏ môn Đại cương chung (Quân sự) và Lý luận chính trị (Mác Lênin...)
        if ma_hp.startswith("DC") or ma_hp.startswith("LP"):
            continue
            
        if is_necessary_course(course.ten_hoc_phan, course.ma_nhom):
            filtered_courses[ma_hp] = course
    return filtered_courses
