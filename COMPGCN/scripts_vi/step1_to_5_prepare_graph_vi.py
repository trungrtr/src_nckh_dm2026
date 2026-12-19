"""
Bước 1 → 5 (Phiên bản 100% Tiếng Việt):
  1. Kiểm định toàn vẹn tham chiếu & khử trùng lặp (`01_validated`)
  2. Làm sạch, lọc 59 học phần chuyên ngành CNTT/HTTT, chuẩn hóa đặc trưng văn bản Tiếng Việt,
     mã hóa thuộc tính phân loại Tiếng Việt & chuẩn hóa số (`02_cleaned`)
  3. Trích xuất vector nhúng SBERT đa ngữ (`paraphrase-multilingual-MiniLM-L12-v2`) trên văn bản
     100% Tiếng Việt + One-Hot / Numeric features (`03_features`)
  4. Xây dựng đồ thị dị thể `HeteroData` với 100% nhãn thực thể & quan hệ Tiếng Việt
     (bao gồm cả cạnh nghịch đảo `NGUOC_*`) (`04_graph/do_thi_di_the_vi.pt`)
  5. Chia 5-Fold Cross-Validation theo giao thức Strict Leak-Free (`05_splits/fold_0..4.pt`)
     VÀ kiểm định đối xứng bit-for-bit với 5-Fold bản Tiếng Anh để bảo đảm so sánh công bằng tuyệt đối 1-1!
"""

import copy
import json
import os
import re
import sys
import unicodedata
from collections import defaultdict

import numpy as np
import pandas as pd
import torch
from sentence_transformers import SentenceTransformer
from sklearn.preprocessing import LabelEncoder, OneHotEncoder
from torch_geometric.data import HeteroData

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
COMPGCN_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
sys.path.insert(0, SCRIPT_DIR)
sys.path.insert(0, os.path.join(COMPGCN_DIR, "scripts"))

from schema_vi import (
    RELATION_VI_TO_EN,
    REV_PREFIX_VI,
    SRC_TYPE_VI,
    DST_TYPE_VI,
    TARGET_RELATIONS_VI,
)
from step5_data_split import keys_to_edges, plan_splits, plan_stats, verify_plan

DATASET_VI_DIR = os.path.join(COMPGCN_DIR, "dataset_vi")
PROCESSED_VI_DIR = os.path.join(COMPGCN_DIR, "data_processed_vi")
PROCESSED_EN_DIR = os.path.join(COMPGCN_DIR, "data_processed")


def normalize_text(text) -> str:
    if pd.isna(text):
        return ""
    text = str(text)
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def normalize_categorical(text) -> str:
    if pd.isna(text):
        return "khong_xac_dinh"
    text = unicodedata.normalize("NFC", str(text)).lower().strip()
    return text if text else "khong_xac_dinh"


# ---------------------------------------------------------------------
# GIAI ĐOẠN 1: VALIDATE
# ---------------------------------------------------------------------
def run_step1_validate_vi():
    print("\n============================================================")
    print("GIAI ĐOẠN 1 (VI): KIỂM ĐỊNH TOÀN VẸN DỮ LIỆU TIẾNG VIỆT")
    print("============================================================")
    out_dir = os.path.join(PROCESSED_VI_DIR, "01_validated")
    os.makedirs(out_dir, exist_ok=True)

    node_files = {
        "HocPhan.csv": "ma_hoc_phan",
        "ChuanDauRa.csv": "ma_chuan_dau_ra",
        "MucTieuHocPhan.csv": "ma_dinh_danh_muc_tieu",
        "BaiHoc.csv": "ma_bai_hoc",
        "TheKhaiNiem.csv": "ma_khai_niem",
        "KyNangESCO.csv": "ma_uri_ky_nang",
    }

    edge_files = {
        "qh_CO_CHUAN_DAU_RA.csv": ("HocPhan.csv", "ChuanDauRa.csv"),
        "qh_CO_MUC_TIEU.csv": ("HocPhan.csv", "MucTieuHocPhan.csv"),
        "qh_CO_BAI_HOC.csv": ("HocPhan.csv", "BaiHoc.csv"),
        "qh_CO_KHAI_NIEM.csv": ("HocPhan.csv", "TheKhaiNiem.csv"),
        "qh_MINH_CHUNG_CHO.csv": ("TheKhaiNiem.csv", "KyNangESCO.csv"),
        "qh_DAY_KY_NANG.csv": ("HocPhan.csv", "KyNangESCO.csv"),
        "qh_DAY_KIEN_THUC.csv": ("HocPhan.csv", "KyNangESCO.csv"),
        "qh_BO_TRO_KY_NANG.csv": ("HocPhan.csv", "KyNangESCO.csv"),
        "qh_BO_TRO_KIEN_THUC.csv": ("HocPhan.csv", "KyNangESCO.csv"),
    }

    valid_ids = {}
    for fname, pk in node_files.items():
        df = pd.read_csv(os.path.join(DATASET_VI_DIR, fname))
        df = df.dropna(subset=[pk]).drop_duplicates(subset=[pk], keep="first").reset_index(drop=True)
        valid_ids[fname] = set(df[pk].astype(str))
        df.to_csv(os.path.join(out_dir, fname), index=False, encoding="utf-8")
        print(f"  [Thực thể] {fname:22s}: {len(df):5d} nút hợp lệ (PK={pk})")

    for fname, (src_f, dst_f) in edge_files.items():
        df = pd.read_csv(os.path.join(DATASET_VI_DIR, fname))
        init_n = len(df)
        mask = df["id_nguon"].astype(str).isin(valid_ids[src_f]) & df["id_dich"].astype(str).isin(valid_ids[dst_f])
        df = df[mask].drop_duplicates(subset=["id_nguon", "id_dich", "loai_quan_he"], keep="first").reset_index(drop=True)
        df.to_csv(os.path.join(out_dir, fname), index=False, encoding="utf-8")
        print(f"  [Quan hệ ] {fname:24s}: {len(df):5d} cạnh hợp lệ (ban đầu={init_n})")


# ---------------------------------------------------------------------
# GIAI ĐOẠN 2: CLEAN & LỌC 59 HỌC PHẦN CHUYÊN NGÀNH
# ---------------------------------------------------------------------
def run_step2_clean_vi():
    print("\n============================================================")
    print("GIAI ĐOẠN 2 (VI): LÀM SẠCH & CHUẨN HÓA VĂN BẢN TIẾNG VIỆT")
    print("============================================================")
    in_dir = os.path.join(PROCESSED_VI_DIR, "01_validated")
    out_dir = os.path.join(PROCESSED_VI_DIR, "02_cleaned")
    map_dir = os.path.join(out_dir, "mappings")
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(map_dir, exist_ok=True)

    nodes_config = {
        "HocPhan.csv": {
            "entity": "HocPhan",
            "id_col": "ma_hoc_phan",
            "text_cols": ["mo_ta_tom_tat", "ten_hoc_phan"],
            "cat_cols": ["loai_hoc_phan"],
            "num_cols": ["so_tin_chi_tong", "hoc_ky_goi_y"],
            "drop_cols": [],
        },
        "ChuanDauRa.csv": {
            "entity": "ChuanDauRa",
            "id_col": "ma_chuan_dau_ra",
            "text_cols": ["noi_dung"],
            "cat_cols": ["muc_do_nang_luc", "chi_so_pi"],
            "num_cols": [],
            "drop_cols": [],
        },
        "MucTieuHocPhan.csv": {
            "entity": "MucTieuHocPhan",
            "id_col": "ma_dinh_danh_muc_tieu",
            "text_cols": ["noi_dung"],
            "cat_cols": ["loai_muc_tieu"],
            "num_cols": [],
            "drop_cols": [],
        },
        "BaiHoc.csv": {
            "entity": "BaiHoc",
            "id_col": "ma_bai_hoc",
            "text_cols": ["noi_dung_tom_tat", "ten_bai_hoc"],
            "cat_cols": [],
            "num_cols": ["so_thu_tu"],
            "drop_cols": [],
        },
        "TheKhaiNiem.csv": {
            "entity": "TheKhaiNiem",
            "id_col": "ma_khai_niem",
            "text_cols": ["ten_khai_niem"],
            "cat_cols": ["loai_khai_niem"],
            "num_cols": [],
            "drop_cols": [],
        },
        "KyNangESCO.csv": {
            "entity": "KyNangESCO",
            "id_col": "ma_uri_ky_nang",
            "text_cols": [],
            "cat_cols": ["loai_khai_niem_esco", "phan_loai_ky_nang", "muc_do_tai_su_dung", "trang_thai", "mien_ung_dung"],
            "num_cols": [],
            "drop_cols": ["ngay_cap_nhat", "thuoc_he_thong", "ly_do_thuoc_mien"],
        },
    }

    exclude_patterns = [
        r"thể dục", r"thể chất", r"bơi", r"aerobic", r"pencak", r"đá cầu", r"bóng ném",
        r"bóng đá", r"bóng chuyền", r"bóng bàn", r"bóng rổ", r"cầu lông", r"cầu mây",
        r"tennis", r"futsal", r"pickleball", r"karate", r"võ", r"khiêu vũ", r"yoga",
        r"taekwondo", r"chạy", r"điền kinh",
        r"tiếng anh", r"tiếng pháp", r"tiếng nhật", r"tiếng trung", r"tiếng hàn",
        r"tiếng đức", r"tiếng nga", r"ngoại ngữ",
        r"âm nhạc", r"nghệ thuật", r"mỹ thuật", r"hội họa", r"điêu khắc",
        r"quốc phòng", r"quân sự", r"chiến đấu bộ binh", r"chiến thuật bộ binh", r"qp&an",
        r"triết học", r"pháp luật", r"chủ nghĩa xã hội", r"lịch sử đảng",
        r"tư tưởng hồ chí minh", r"kinh tế chính trị",
        r"đồ án", r"đồ an", r"khóa luận", r"khoá luận", r"tốt nghiệp",
    ]
    exclude_prefixes = ("PE", "FL", "SL", "DC", "LP")

    def is_excluded_course_vi(row) -> bool:
        ma = str(row.get("ma_hoc_phan", "")).strip().upper()
        ten = normalize_text(str(row.get("ten_hoc_phan", ""))).lower()
        for pfx in exclude_prefixes:
            if ma.startswith(pfx):
                return True
        for pat in exclude_patterns:
            if re.search(pat, ten):
                return True
        return False

    df_hp_raw = pd.read_csv(os.path.join(in_dir, "HocPhan.csv"))
    kept_hp = df_hp_raw[~df_hp_raw.apply(is_excluded_course_vi, axis=1)]
    valid_course_ids = set(kept_hp["ma_hoc_phan"].astype(str))

    df_hl = pd.read_csv(os.path.join(in_dir, "qh_CO_BAI_HOC.csv"))
    valid_lesson_ids = set(df_hl[df_hl["id_nguon"].astype(str).isin(valid_course_ids)]["id_dich"].astype(str))

    df_hc = pd.read_csv(os.path.join(in_dir, "qh_CO_CHUAN_DAU_RA.csv"))
    valid_clo_ids = set(df_hc[df_hc["id_nguon"].astype(str).isin(valid_course_ids)]["id_dich"].astype(str))

    df_ho = pd.read_csv(os.path.join(in_dir, "qh_CO_MUC_TIEU.csv"))
    valid_obj_ids = set(df_ho[df_ho["id_nguon"].astype(str).isin(valid_course_ids)]["id_dich"].astype(str))

    global_id_mappings = {}

    for fname, cfg in nodes_config.items():
        df = pd.read_csv(os.path.join(in_dir, fname))
        id_col = cfg["id_col"]

        if fname == "HocPhan.csv":
            df = df[df[id_col].astype(str).isin(valid_course_ids)].reset_index(drop=True)
        elif fname == "BaiHoc.csv":
            df = df[df[id_col].astype(str).isin(valid_lesson_ids)].reset_index(drop=True)
        elif fname == "ChuanDauRa.csv":
            df = df[df[id_col].astype(str).isin(valid_clo_ids)].reset_index(drop=True)
        elif fname == "MucTieuHocPhan.csv":
            df = df[df[id_col].astype(str).isin(valid_obj_ids)].reset_index(drop=True)

        for col in cfg["drop_cols"]:
            if col in df.columns:
                df = df.drop(columns=[col])

        if fname == "KyNangESCO.csv":
            def concat_esco_vi(row):
                parts = []
                for c in ["ten_ky_nang", "mo_ta", "ten_thay_the", "ten_an"]:
                    if c in row and not pd.isna(row[c]) and str(row[c]).strip():
                        parts.append(str(row[c]).strip())
                return " ".join(parts)

            df["dac_trung_van_ban"] = df.apply(concat_esco_vi, axis=1).apply(normalize_text)
            df["thieu_mo_ta"] = (df["dac_trung_van_ban"] == "").astype(int)
        else:
            main_col = cfg["text_cols"][0]
            fallbacks = cfg["text_cols"][1:]

            def get_vi_text(row):
                for c in [main_col] + fallbacks:
                    if c in row and not pd.isna(row[c]) and str(row[c]).strip() != "":
                        return str(row[c])
                return ""

            df["dac_trung_van_ban"] = df.apply(get_vi_text, axis=1).apply(normalize_text)
            df["thieu_mo_ta"] = (df[main_col].isna() | (df[main_col].astype(str).str.strip() == "")).astype(int)

        for col in cfg["cat_cols"]:
            if col in df.columns:
                df[col] = df[col].apply(normalize_categorical)

        for col in cfg["num_cols"]:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
                med = df[col].median()
                df[f"thieu_{col}"] = df[col].isna().astype(int)
                df[col] = df[col].fillna(med)
                mn, mx = df[col].min(), df[col].max()
                df[col] = (df[col] - mn) / (mx - mn) if mx > mn else 0.0

        # Sắp xếp theo id_col y hệt bản Tiếng Anh để bảo toàn thứ tự chỉ số 0..N-1 tuyệt đối
        df = df.sort_values(id_col).reset_index(drop=True)
        mapping = {str(orig_id): idx for idx, orig_id in enumerate(df[id_col])}
        with open(os.path.join(map_dir, f"{cfg['entity']}_mapping.json"), "w", encoding="utf-8") as f:
            json.dump(mapping, f, ensure_ascii=False, indent=2)
        global_id_mappings.update(mapping)
        df["chi_so_nut"] = df[id_col].astype(str).map(mapping)

        df.to_csv(os.path.join(out_dir, fname), index=False, encoding="utf-8")
        sample_txt = df["dac_trung_van_ban"].iloc[0][:85] if len(df) > 0 else ""
        print(f"  [Làm sạch] {fname:22s}: {len(df):4d} nút | Mẫu văn bản VI: {sample_txt}...")

    # Kiểm định ánh xạ chỉ số nút khớp 100% với bản Tiếng Anh
    en_to_vi_map_files = {
        "HocPhan_mapping.json": "HocPhan_mapping.json",
        "CLO_mapping.json": "ChuanDauRa_mapping.json",
        "MucTieuHocPhan_mapping.json": "MucTieuHocPhan_mapping.json",
        "Bai_mapping.json": "BaiHoc_mapping.json",
        "ConceptTag_mapping.json": "TheKhaiNiem_mapping.json",
        "KyNangESCO_mapping.json": "KyNangESCO_mapping.json",
    }
    en_map_dir = os.path.join(PROCESSED_EN_DIR, "02_cleaned", "mappings")
    for en_mf, vi_mf in en_to_vi_map_files.items():
        with open(os.path.join(en_map_dir, en_mf), "r", encoding="utf-8") as f:
            m_en = json.load(f)
        with open(os.path.join(map_dir, vi_mf), "r", encoding="utf-8") as f:
            m_vi = json.load(f)
        assert m_en == m_vi, f"Lệch ánh xạ chỉ số nút giữa {en_mf} ({len(m_en)}) và {vi_mf} ({len(m_vi)})!"
    print("  [XÁC NHẬN] Toàn bộ 6 bảng ánh xạ chỉ số nút (3.784 nút) khớp 100% với bản Tiếng Anh!")

    # Xử lý các tệp quan hệ (loại bỏ cột rò rỉ điểm số y hệt step2_clean.py)
    edge_drop_cols = ["diem_truy_xuat", "do_tin_cay_xac_thuc", "du_doan", "diem_du_doan"]
    edge_cat_cols = ["vai_tro", "do_tin_cay", "nguon_quy_trinh"]

    for fname in sorted(os.listdir(in_dir)):
        if not fname.startswith("qh_") or not fname.endswith(".csv"):
            continue
        df = pd.read_csv(os.path.join(in_dir, fname))
        for col in edge_drop_cols:
            if col in df.columns:
                df = df.drop(columns=[col])
        for col in edge_cat_cols:
            if col in df.columns:
                df[col] = df[col].apply(normalize_categorical)

        df["chi_so_nguon"] = df["id_nguon"].astype(str).map(global_id_mappings)
        df["chi_so_dich"] = df["id_dich"].astype(str).map(global_id_mappings)
        missing = df["chi_so_nguon"].isna() | df["chi_so_dich"].isna()
        if missing.any():
            df = df[~missing].copy()
        df["chi_so_nguon"] = df["chi_so_nguon"].astype(int)
        df["chi_so_dich"] = df["chi_so_dich"].astype(int)
        df.to_csv(os.path.join(out_dir, fname), index=False, encoding="utf-8")
        print(f"  [Quan hệ ] {fname:24s}: {len(df):4d} cạnh sau lọc chuyên ngành")


# ---------------------------------------------------------------------
# GIAI ĐOẠN 3: TRÍCH XUẤT ĐẶC TRƯNG TRÊN DỮ LIỆU TIẾNG VIỆT
# ---------------------------------------------------------------------
def run_step3_feature_eng_vi():
    print("\n============================================================")
    print("GIAI ĐOẠN 3 (VI): TRÍCH XUẤT ĐẶC TRƯNG SBERT & THUỘC TÍNH TIẾNG VIỆT")
    print("============================================================")
    in_dir = os.path.join(PROCESSED_VI_DIR, "02_cleaned")
    out_dir = os.path.join(PROCESSED_VI_DIR, "03_features")
    os.makedirs(out_dir, exist_ok=True)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"  Đang tải SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2') trên {device}...")
    model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2", device=device)

    nodes_config = {
        "HocPhan": {
            "cat_cols": ["loai_hoc_phan"],
            "num_cols": ["so_tin_chi_tong", "hoc_ky_goi_y", "thieu_mo_ta", "thieu_so_tin_chi_tong", "thieu_hoc_ky_goi_y"],
        },
        "ChuanDauRa": {
            "cat_cols": ["muc_do_nang_luc", "chi_so_pi"],
            "num_cols": ["thieu_mo_ta"],
        },
        "MucTieuHocPhan": {
            "cat_cols": ["loai_muc_tieu"],
            "num_cols": ["thieu_mo_ta"],
        },
        "BaiHoc": {
            "cat_cols": [],
            "num_cols": ["so_thu_tu", "thieu_mo_ta", "thieu_so_thu_tu"],
        },
        "TheKhaiNiem": {
            "cat_cols": ["loai_khai_niem"],
            "num_cols": ["thieu_mo_ta"],
        },
        "KyNangESCO": {
            "cat_cols": ["loai_khai_niem_esco", "phan_loai_ky_nang", "muc_do_tai_su_dung", "trang_thai", "mien_ung_dung"],
            "num_cols": ["thieu_mo_ta"],
        },
    }

    for entity_name, cfg in nodes_config.items():
        df = pd.read_csv(os.path.join(in_dir, f"{entity_name}.csv"))
        df = df.sort_values("chi_so_nut").reset_index(drop=True)

        feature_tensors = []
        texts = df["dac_trung_van_ban"].fillna("").astype(str).tolist()
        assert all(len(t.strip()) > 0 for t in texts), f"Phát hiện văn bản rỗng ở thực thể {entity_name}!"
        text_emb = model.encode(texts, convert_to_tensor=True, show_progress_bar=False, batch_size=64)
        feature_tensors.append(text_emb.cpu().to(torch.float32))

        emb_indices = {}
        cat_tensors = []
        for col in cfg["cat_cols"]:
            if col in df.columns:
                uniq_n = df[col].nunique()
                vals = df[[col]].fillna("khong_xac_dinh").astype(str).values
                if uniq_n >= 10:
                    le = LabelEncoder()
                    emb_indices[col] = torch.tensor(le.fit_transform(vals.ravel()), dtype=torch.long)
                else:
                    ohe = OneHotEncoder(sparse_output=False, handle_unknown="ignore")
                    cat_tensors.append(torch.tensor(ohe.fit_transform(vals), dtype=torch.float32))

        if cat_tensors:
            feature_tensors.append(torch.cat(cat_tensors, dim=1))

        num_cols = [c for c in cfg["num_cols"] if c in df.columns]
        if num_cols:
            num_vals = df[num_cols].fillna(0.0).astype(float).values
            feature_tensors.append(torch.tensor(num_vals, dtype=torch.float32))

        x = torch.cat(feature_tensors, dim=1)
        out_obj = {"x": x}
        if emb_indices:
            out_obj["emb_indices"] = emb_indices
        torch.save(out_obj, os.path.join(out_dir, f"{entity_name}_features.pt"))
        print(f"  [Đặc trưng] {entity_name:16s}: shape={tuple(x.shape)}")


# ---------------------------------------------------------------------
# GIAI ĐOẠN 4: DỰNG ĐỒ THỊ DỊ THỂ TIẾNG VIỆT (HETERODATA)
# ---------------------------------------------------------------------
def run_step4_build_graph_vi() -> str:
    print("\n============================================================")
    print("GIAI ĐOẠN 4 (VI): XÂY DỰNG ĐỒ THỊ DỊ THỂ 100% TIẾNG VIỆT")
    print("============================================================")
    feat_dir = os.path.join(PROCESSED_VI_DIR, "03_features")
    clean_dir = os.path.join(PROCESSED_VI_DIR, "02_cleaned")
    map_dir = os.path.join(clean_dir, "mappings")
    out_dir = os.path.join(PROCESSED_VI_DIR, "04_graph")
    os.makedirs(out_dir, exist_ok=True)

    data = HeteroData()
    node_types = ["HocPhan", "ChuanDauRa", "MucTieuHocPhan", "BaiHoc", "TheKhaiNiem", "KyNangESCO"]

    id_mappings = {}
    for ntype in node_types:
        nd = torch.load(os.path.join(feat_dir, f"{ntype}_features.pt"), weights_only=False)
        data[ntype].x = nd["x"]
        with open(os.path.join(map_dir, f"{ntype}_mapping.json"), "r", encoding="utf-8") as f:
            id_mappings[ntype] = json.load(f)

    edge_specs = [
        ("qh_CO_CHUAN_DAU_RA.csv", ("HocPhan", "CO_CHUAN_DAU_RA", "ChuanDauRa")),
        ("qh_CO_MUC_TIEU.csv", ("HocPhan", "CO_MUC_TIEU", "MucTieuHocPhan")),
        ("qh_CO_BAI_HOC.csv", ("HocPhan", "CO_BAI_HOC", "BaiHoc")),
        ("qh_CO_KHAI_NIEM.csv", ("HocPhan", "CO_KHAI_NIEM", "TheKhaiNiem")),
        ("qh_MINH_CHUNG_CHO.csv", ("TheKhaiNiem", "MINH_CHUNG_CHO", "KyNangESCO")),
        ("qh_DAY_KY_NANG.csv", ("HocPhan", "DAY_KY_NANG", "KyNangESCO")),
        ("qh_DAY_KIEN_THUC.csv", ("HocPhan", "DAY_KIEN_THUC", "KyNangESCO")),
        ("qh_BO_TRO_KY_NANG.csv", ("HocPhan", "BO_TRO_KY_NANG", "KyNangESCO")),
        ("qh_BO_TRO_KIEN_THUC.csv", ("HocPhan", "BO_TRO_KIEN_THUC", "KyNangESCO")),
    ]

    edge_encoders = {}
    forward_triplets = []

    for fname, triplet in edge_specs:
        df = pd.read_csv(os.path.join(clean_dir, fname))
        src_type, rel_name, dst_type = triplet
        s_idx = df["id_nguon"].astype(str).map(id_mappings[src_type])
        d_idx = df["id_dich"].astype(str).map(id_mappings[dst_type])
        valid = ~(s_idx.isna() | d_idx.isna())
        df = df[valid].copy()
        edge_index = torch.stack([
            torch.tensor(s_idx[valid].values.astype(int), dtype=torch.long),
            torch.tensor(d_idx[valid].values.astype(int), dtype=torch.long),
        ], dim=0)
        data[triplet].edge_index = edge_index

        edge_attr_cols = [c for c in ["vai_tro", "do_tin_cay", "nguon_quy_trinh"] if c in df.columns]
        if edge_attr_cols:
            attr_tensors = []
            for col in edge_attr_cols:
                vals = df[col].fillna("khong_xac_dinh").astype(str).values
                if col not in edge_encoders:
                    edge_encoders[col] = LabelEncoder()
                    edge_encoders[col].fit(vals)
                enc = edge_encoders[col].transform(vals)
                attr_tensors.append(torch.tensor(enc, dtype=torch.long).unsqueeze(1))
            data[triplet].edge_attr = torch.cat(attr_tensors, dim=1)

        forward_triplets.append(triplet)
        print(f"  [Cạnh xuôi ] {triplet}: {edge_index.size(1)} cạnh")

    # Sinh 9 quan hệ nghịch đảo với tên Tiếng Việt chuẩn `NGUOC_<TEN_QUAN_HE>`
    for src_type, rel_name, dst_type in forward_triplets:
        rev_triplet = (dst_type, f"{REV_PREFIX_VI}{rel_name}", src_type)
        data[rev_triplet].edge_index = data[(src_type, rel_name, dst_type)].edge_index.flip(0).contiguous()
        if hasattr(data[(src_type, rel_name, dst_type)], "edge_attr"):
            data[rev_triplet].edge_attr = data[(src_type, rel_name, dst_type)].edge_attr.clone()
        print(f"  [Cạnh ngược] {rev_triplet}: {data[rev_triplet].edge_index.size(1)} cạnh")

    out_path = os.path.join(out_dir, "do_thi_di_the_vi.pt")
    torch.save(data, out_path)
    print(f"  -> Tổng số nút: {data.num_nodes} | Tổng số cạnh (2 chiều): {data.num_edges}")
    return out_path


# ---------------------------------------------------------------------
# GIAI ĐOẠN 5: CHIA 5-FOLD & KIỂM ĐỊNH KHỚP TUYỆT ĐỐI VỚI BẢN TIẾNG ANH
# ---------------------------------------------------------------------
def run_step5_data_split_vi(graph_path: str):
    print("\n============================================================")
    print("GIAI ĐOẠN 5 (VI): CHIA 5-FOLD STRICT LEAK-FREE & ĐỐI CHIẾU PARITY")
    print("============================================================")
    out_dir = os.path.join(PROCESSED_VI_DIR, "05_splits")
    os.makedirs(out_dir, exist_ok=True)

    data = torch.load(graph_path, weights_only=False)
    k_folds = 5
    seed = 42
    sup_ratio = 0.3
    neg_train = 3
    neg_eval = 5
    neg_mode = "typed"

    rels = [r for r in TARGET_RELATIONS_VI if r in data.edge_types and data[r].edge_index.size(1) > 0]
    n_src, n_dst = data[SRC_TYPE_VI].num_nodes, data[DST_TYPE_VI].num_nodes

    bg = copy.deepcopy(data)
    for s, n, d in TARGET_RELATIONS_VI:
        for et in [(s, n, d), (d, f"{REV_PREFIX_VI}{n}", s)]:
            if et in bg.edge_types:
                del bg[et]

    rel_edges = {r[1]: data[r].edge_index.cpu().numpy().astype(np.int64) for r in rels}
    plans = plan_splits(
        rel_edges,
        n_src,
        n_dst,
        k_folds=k_folds,
        seed=seed,
        sup_ratio=sup_ratio,
        neg_train=neg_train,
        neg_eval=neg_eval,
        neg_mode=neg_mode,
    )

    to_tensor = lambda a: torch.from_numpy(np.ascontiguousarray(a)).long()
    all_stats = []

    en_splits_dir = os.path.join(PROCESSED_EN_DIR, "05_splits")

    for plan in plans:
        fold = plan["fold"]
        verify_plan(plan, n_dst, sup_ratio=sup_ratio)
        fd = copy.deepcopy(bg)

        for s, n, d in rels:
            rel = (s, n, d)
            rev = (d, f"{REV_PREFIX_VI}{n}", s)
            p = plan["rels"][n]

            fd[rel].edge_index = to_tensor(p["mp_pos"])
            fd[rev].edge_index = to_tensor(p["mp_pos"]).flip(0)

            st = fd[rel]
            st.train_pos_edge_index = to_tensor(p["train_pos"])
            st.train_sup_edge_index = to_tensor(p["sup_pos"])
            st.val_pos_edge_index = to_tensor(p["val_pos"])
            st.test_pos_edge_index = to_tensor(p["test_pos"])
            st.mp_val_edge_index = to_tensor(p["train_pos"])
            st.mp_test_edge_index = torch.cat([to_tensor(p["train_pos"]), to_tensor(p["val_pos"])], dim=1)

            def make_labels(pos, neg):
                idx = torch.cat([to_tensor(pos), to_tensor(neg)], dim=1)
                lab = torch.cat([torch.ones(pos.shape[1]), torch.zeros(neg.shape[1])])
                return idx, lab

            st.train_edge_label_index, st.train_edge_label = make_labels(p["sup_pos"], p["train_neg"])
            st.val_edge_label_index, st.val_edge_label = make_labels(p["val_pos"], p["val_neg"])
            st.test_edge_label_index, st.test_edge_label = make_labels(p["test_pos"], p["test_neg"])

        fd.known_pairs = to_tensor(keys_to_edges(plan["known_keys"], n_dst))
        stats = plan_stats(plan, n_src, n_dst)
        fd.split_info = {
            "seed": seed,
            "sup_ratio": sup_ratio,
            "neg_mode": neg_mode,
            "neg_train": neg_train,
            "neg_eval": neg_eval,
            "language": "vi",
        }
        all_stats.append(stats)

        # Kiểm định đối xứng 100% tập cạnh dương/âm train/val/test với Fold tương ứng của Tiếng Anh
        en_fold = torch.load(os.path.join(en_splits_dir, f"fold_{fold}.pt"), weights_only=False)
        assert torch.equal(fd.known_pairs, en_fold.known_pairs), f"Fold {fold}: known_pairs không khớp!"
        for s_vi, rel_vi, d_vi in rels:
            rel_en = RELATION_VI_TO_EN[rel_vi]
            trip_vi = (s_vi, rel_vi, d_vi)
            trip_en = ("HocPhan", rel_en, "KyNangESCO")
            for attr in [
                "edge_index",
                "mp_val_edge_index",
                "mp_test_edge_index",
                "train_edge_label_index",
                "train_edge_label",
                "val_edge_label_index",
                "val_edge_label",
                "test_edge_label_index",
                "test_edge_label",
            ]:
                t_vi = getattr(fd[trip_vi], attr)
                t_en = getattr(en_fold[trip_en], attr)
                assert torch.equal(t_vi, t_en), f"Fold {fold} - {rel_vi} - {attr} không khớp với bản Tiếng Anh!"

        out_fold_path = os.path.join(out_dir, f"fold_{fold}.pt")
        torch.save(fd, out_fold_path)
        print(f"  [Fold {fold + 1}/5] Đã lưu {out_fold_path} — Khớp 100.0% cặp cạnh Train/Val/Test với bản Tiếng Anh!")

    with open(os.path.join(out_dir, "split_stats_vi.json"), "w", encoding="utf-8") as f:
        json.dump({"folds": all_stats}, f, ensure_ascii=False, indent=2)
    print("\n=== HOÀN TẤT BƯỚC 1 → 5 CHO DỮ LIỆU FULL TIẾNG VIỆT! ===")


def main():
    run_step1_validate_vi()
    run_step2_clean_vi()
    run_step3_feature_eng_vi()
    graph_path = run_step4_build_graph_vi()
    run_step5_data_split_vi(graph_path)


if __name__ == "__main__":
    main()
