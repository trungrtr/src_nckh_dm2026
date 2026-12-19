import pandas as pd
from pathlib import Path
import sys

sys.stdout.reconfigure(encoding='utf-8')

ROOT = Path(r"d:\NCKH_2026\src\httt_specialized_mapping\data\benchmark")
df_orig = pd.read_csv(ROOT / "gold_dataset_original_10_courses.csv")
df_spec = pd.read_csv(ROOT / "gold_dataset_httt_specialized.csv")

print("=== 1. TẬP GỐC 10 HỌC PHẦN (233 MẪU) ===")
print("Số học phần:", df_orig['course_code'].nunique())
print("Danh sách học phần:", df_orig['course_code'].unique().tolist())
print("Phân bố consensus_type:")
print(df_orig['consensus_type'].value_counts())
print("\nPhân bố verdict (nhãn dương/âm):")
print(df_orig['verdict (1=co, 0=khong)'].value_counts())

print("\n=== 2. TẬP CHUYÊN NGÀNH HTTT ĐÃ LỌC (8 HỌC PHẦN, 197 MẪU) ===")
print("Số học phần:", df_spec['course_code'].nunique())
print("Danh sách học phần:", df_spec['course_code'].unique().tolist())
print("Phân bố consensus_type:")
print(df_spec['consensus_type'].value_counts())
print("\nPhân bố verdict (nhãn dương/âm):")
print(df_spec['verdict (1=co, 0=khong)'].value_counts())

