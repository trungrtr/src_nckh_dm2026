import pandas as pd
from pathlib import Path

def translate_attributes():
    export_dir = Path(__file__).resolve().parents[2] / "data" / "export" / "final_kg_export"
    
    # 1. Học Phần
    hocphan_path = export_dir / "HocPhan.csv"
    if hocphan_path.exists():
        df = pd.read_csv(hocphan_path)
        rename_hp = {
            'ma_hoc_phan': 'course_id',
            'ten_vi': 'name_vi',
            'ten_en': 'name_en',
            'so_tin_chi_tong': 'total_credits',
            'mo_ta_tom_tat_vi': 'description_vi',
            'mo_ta_tom_tat_en': 'description_en',
            'hoc_ky_goi_y': 'recommended_semester',
            'loai_hoc_phan': 'course_type'
        }
        df.rename(columns=rename_hp, inplace=True)
        df.to_csv(hocphan_path, index=False)
        print("Updated HocPhan.csv")

    # 2. CLO
    clo_path = export_dir / "CLO.csv"
    if clo_path.exists():
        df = pd.read_csv(clo_path)
        rename_clo = {
            'ma_cdr_goc': 'original_clo_code',
            'noi_dung_vi': 'content_vi',
            'noi_dung_en': 'content_en',
            'pi_so': 'pi_indicators',
            'muc_do': 'bloom_level'
        }
        df.rename(columns=rename_clo, inplace=True)
        df.to_csv(clo_path, index=False)
        print("Updated CLO.csv")

    # 3. MucTieuHocPhan
    muctieu_path = export_dir / "MucTieuHocPhan.csv"
    if muctieu_path.exists():
        df = pd.read_csv(muctieu_path)
        rename_mt = {
            'mucTieu_id': 'objective_id',
            'loai_muc_tieu': 'objective_type',
            'ma_muc_tieu': 'objective_code',
            'noi_dung_vi': 'content_vi',
            'noi_dung_en': 'content_en'
        }
        df.rename(columns=rename_mt, inplace=True)
        df.to_csv(muctieu_path, index=False)
        print("Updated MucTieuHocPhan.csv")

if __name__ == "__main__":
    translate_attributes()
