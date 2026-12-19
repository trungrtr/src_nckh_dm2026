"""
Định nghĩa toàn bộ Schema, Thực thể, Quan hệ, Thuộc tính và Giá trị Phân loại
phiên bản Tiếng Việt chuẩn cho hệ thống Đồ thị Tri thức & CompGCN (NCKH 2026).
"""

# 1. Ánh xạ Tên Thực thể (Entity / Node Labels) & Tệp CSV
ENTITY_EN_TO_VI = {
    "HocPhan": "HocPhan",
    "CLO": "ChuanDauRa",
    "MucTieuHocPhan": "MucTieuHocPhan",
    "Bai": "BaiHoc",
    "ConceptTag": "TheKhaiNiem",
    "KyNangESCO": "KyNangESCO",
    # Thực thể mở rộng trong KG đầy đủ
    "ChuongTrinhDaoTao": "ChuongTrinhDaoTao",
    "NhomHocPhan": "NhomHocPhan",
    "NgheNghiepESCO": "NgheNghiepESCO",
}

ENTITY_CSV_EN_TO_VI = {
    "HocPhan.csv": "HocPhan.csv",
    "CLO.csv": "ChuanDauRa.csv",
    "MucTieuHocPhan.csv": "MucTieuHocPhan.csv",
    "Bai.csv": "BaiHoc.csv",
    "ConceptTag.csv": "TheKhaiNiem.csv",
    "KyNangESCO.csv": "KyNangESCO.csv",
    "ChuongTrinhDaoTao.csv": "ChuongTrinhDaoTao.csv",
    "NhomHocPhan.csv": "NhomHocPhan.csv",
    "NgheNghiepESCO.csv": "NgheNghiepESCO.csv",
}

# 2. Ánh xạ Tên Quan hệ (Relation Types) & Tệp CSV
RELATION_EN_TO_VI = {
    # 4 quan hệ mục tiêu dự đoán liên kết
    "TEACHES_SKILL": "DAY_KY_NANG",
    "TEACHES_KNOWLEDGE": "DAY_KIEN_THUC",
    "SUPPORTS_SKILL": "BO_TRO_KY_NANG",
    "SUPPORTS_KNOWLEDGE": "BO_TRO_KIEN_THUC",
    # 5 quan hệ cấu trúc & minh chứng trong GNN
    "HAS_CLO": "CO_CHUAN_DAU_RA",
    "HAS_OBJECTIVE": "CO_MUC_TIEU",
    "HAS_LESSON": "CO_BAI_HOC",
    "HAS_CONCEPT": "CO_KHAI_NIEM",
    "EVIDENCE_FOR": "MINH_CHUNG_CHO",
    # 3 quan hệ mở rộng trong KG đầy đủ
    "BELONGS_TO": "THUOC_NHOM",
    "HAS_COURSE": "CO_HOC_PHAN",
    "REQUIRES_SKILL": "YEU_CAU_KY_NANG",
}

RELATION_VI_TO_EN = {v: k for k, v in RELATION_EN_TO_VI.items()}

RELATION_CSV_EN_TO_VI = {
    f"rel_{en}.csv": f"qh_{vi}.csv"
    for en, vi in RELATION_EN_TO_VI.items()
}

# Tiền tố cạnh nghịch đảo khi lan truyền hai chiều trên đồ thị tiếng Việt
REV_PREFIX_VI = "NGUOC_"

# 4 quan hệ mục tiêu theo bộ ba (Thực thể nguồn, Quan hệ, Thực thể đích)
SRC_TYPE_VI = "HocPhan"
DST_TYPE_VI = "KyNangESCO"
TARGET_RELATIONS_VI = [
    (SRC_TYPE_VI, "DAY_KY_NANG", DST_TYPE_VI),
    (SRC_TYPE_VI, "DAY_KIEN_THUC", DST_TYPE_VI),
    (SRC_TYPE_VI, "BO_TRO_KY_NANG", DST_TYPE_VI),
    (SRC_TYPE_VI, "BO_TRO_KIEN_THUC", DST_TYPE_VI),
]

STRUCTURAL_RELATIONS_VI = [
    ("HocPhan", "CO_CHUAN_DAU_RA", "ChuanDauRa", "qh_CO_CHUAN_DAU_RA.csv"),
    ("HocPhan", "CO_MUC_TIEU", "MucTieuHocPhan", "qh_CO_MUC_TIEU.csv"),
    ("HocPhan", "CO_BAI_HOC", "BaiHoc", "qh_CO_BAI_HOC.csv"),
    ("HocPhan", "CO_KHAI_NIEM", "TheKhaiNiem", "qh_CO_KHAI_NIEM.csv"),
    ("TheKhaiNiem", "MINH_CHUNG_CHO", "KyNangESCO", "qh_MINH_CHUNG_CHO.csv"),
]

# 3. Ánh xạ Giá trị Thuộc tính Phân loại (Song ánh 1-1 sang Tiếng Việt)
LOAI_HOC_PHAN_MAP = {
    "COMPULSORY": "bat_buoc",
    "ELECTIVE": "tu_chon",
    "compulsory": "bat_buoc",
    "elective": "tu_chon",
}

LOAI_MUC_TIEU_MAP = {
    "SKILL": "ky_nang",
    "KNOWLEDGE": "kien_thuc",
    "AUTONOMY_AND_RESPONSIBILITY": "tu_chu_va_trach_nhiem",
    "SKILL_AND_ATTITUDE": "ky_nang_va_thai_do",
}

LOAI_KHAI_NIEM_TAG_MAP = {
    "direct_extraction": "trich_xuat_truc_tiep",
    "foundational": "nen_tang",
    "cognitive": "nhan_thuc",
    "methodological": "phuong_phap_luan",
}

ESCO_CONCEPT_TYPE_MAP = {
    "KnowledgeSkillCompetence": "kien_thuc_ky_nang_nang_luc",
    "Occupation": "nghe_nghiep",
}

ESCO_SKILL_TYPE_MAP = {
    "skill/competence": "ky_nang_nang_luc",
    "knowledge": "kien_thuc",
}

ESCO_REUSE_LEVEL_MAP = {
    "sector-specific": "dac_thu_nganh",
    "cross-sector": "lien_nganh",
    "occupation-specific": "dac_thu_nghe_nghiep",
    "transversal": "xuyen_nganh",
}

ESCO_STATUS_MAP = {
    "released": "da_phat_hanh",
}

ESCO_DOMAIN_MAP = {
    "in_domain": "trong_mien_cntt",
    "out_of_domain": "ngoai_mien_cntt",
}

VAI_TRO_KHAI_NIEM_MAP = {
    "teach": "giang_day",
    "support": "bo_tro",
    "support;teach": "bo_tro_va_giang_day",
    "teach;support": "giang_day_va_bo_tro",
}

NGUON_QUY_TRINH_MAP = {
    "teaches_B": "luong_giang_day_b",
    "supports_M5": "luong_bo_tro_m5",
    "supports_M5;teaches_B": "luong_bo_tro_m5_va_giang_day_b",
    "teaches_B;supports_M5": "luong_giang_day_b_va_bo_tro_m5",
}

MUC_DO_THIET_YEU_MAP = {
    "essential": "thiet_yeu",
    "optional": "tuy_chon",
}

# Song ánh 1-1 cho mức độ chuẩn đầu ra (I=Giới thiệu, T=Giảng dạy, U=Sử dụng, v.v.)
MUC_DO_CDR_MAP = {
    "UNKNOWN": "khong_xac_dinh",
    "unknown": "khong_xac_dinh",
    "": "khong_xac_dinh",
    "T": "giang_day",
    "U": "su_dung",
    "I": "gioi_thieu",
    "TU": "giang_day_su_dung",
    "T, U": "giang_day_phay_su_dung",
    "T,U": "giang_day_gop_su_dung",
    "T/U": "giang_day_hoac_su_dung",
    "IT": "gioi_thieu_giang_day",
    "I, T": "gioi_thieu_phay_giang_day",
    "I,T": "gioi_thieu_gop_giang_day",
    "IU": "gioi_thieu_su_dung",
    "ITU": "gioi_thieu_giang_day_su_dung",
    "I/T/U": "gioi_thieu_hoac_giang_day_hoac_su_dung",
    "S": "ho_tro",
    "V": "van_dung",
    "A": "ap_dung",
    "N": "nhan_biet",
    "C": "cap_cao",
    "H": "hieu",
}


def localize_pi_so(val) -> str:
    """Việt hóa nhãn PI sang định dạng tiếng Việt nhất quán, bảo toàn song ánh 1-1."""
    if val is None:
        return "khong_xac_dinh"
    s = str(val).strip()
    if not s or s.upper() == "UNKNOWN" or s.lower() == "nan":
        return "khong_xac_dinh"
    return s.replace("PI", "chi_so_thuc_hien")
