import pandas as pd
import sys
sys.stdout.reconfigure(encoding='utf-8')

df = pd.read_csv('review_fp_187.csv', encoding='utf-8-sig')

print("Total rows:", len(df))

# Check unique values in verdict
print("Unique verdict values:", df['verdict'].dropna().unique().tolist())

# Check unique values in ai_suggestion
print("Unique ai_suggestion values:", df['ai_suggestion'].dropna().unique().tolist())

# Check how user edited:
# Did user edit ai_suggestion or verdict or both?
edits_in_ai = []
for idx, r in df.iterrows():
    s = str(r['ai_suggestion']).strip()
    v = str(r['verdict']).strip()
    # Check if ai_suggestion has user changes like '0', '1', '0 (Nên duyệt đúng)' etc.
    if s in ['0', '1'] or s.startswith('0') or s != r.get('ai_suggestion'):
        edits_in_ai.append((r['id'], v, s, r['course_code'], r['relation'], r['esco_label']))

print(f"\nFound {len(edits_in_ai)} rows with changes in ai_suggestion / verdict:")
for item in edits_in_ai[:30]:
    print(f"ID {item[0]}: verdict='{item[1]}' | ai_suggestion='{item[2]}' | {item[3]} | {item[4]} | {item[5]}")
