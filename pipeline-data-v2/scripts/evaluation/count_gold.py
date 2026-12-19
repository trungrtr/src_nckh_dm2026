import sys
import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')

from pathlib import Path
df = pd.read_csv(Path(__file__).resolve().parents[2] / 'data' / 'benchmark' / 'gold_data_local.csv')

total = len(df)
tp_strict = 0
tp_relaxed = 0

for idx, row in df.iterrows():
    verdict = str(row['verdict']).strip().lower()
    suggestion = str(row['suggestion']).strip().lower()
    
    # Relaxed: Miễn là không kêu "bỏ" thì tính là đúng (chấp nhận sai nhãn)
    if 'bỏ' in suggestion or 'bỏ' in verdict:
        pass # False positive
    else:
        tp_relaxed += 1
        
    # Strict: Phải là KEEP hoàn toàn, không đổi nhãn, không khớp yếu
    if verdict == 'keep' and suggestion == 'nan':
        tp_strict += 1

print(f"Total: {total}")
print(f"TP (Bỏ qua sai nhãn/khớp yếu): {tp_relaxed}")
print(f"TP (Đúng tuyệt đối): {tp_strict}")
