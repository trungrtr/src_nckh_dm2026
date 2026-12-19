import pandas as pd
from pathlib import Path

occupations_path = Path(__file__).resolve().parents[2] / "data" / "intermediate" / "esco_data" / "occupations.csv"
df = pd.read_csv(occupations_path, dtype=str)

search_terms = [
    'f2b15a0e-e65a-438a-affb-29b9d50b77d1', 'software developer',
    '1330.7', 'ICT project manager',
    '3512.4', 'ICT technician', 'information systems technician',
    'IT auditor',
    'user experience analyst',
    '812c217d-32b7-4f6a-9faf-993d3577ac7f', 'knowledge engineer',
    '92bb3d8c-8a9f-4cd7-80ec-247bbf173004', 'computer hardware engineer'
]

results = []
for term in search_terms:
    mask = (
        df['conceptUri'].str.contains(term, case=False, na=False) |
        df['preferredLabel'].str.contains(term, case=False, na=False) |
        df['altLabels'].str.contains(term, case=False, na=False) |
        df['code'].str.contains(term, case=False, na=False)
    )
    matches = df[mask]
    for _, row in matches.iterrows():
        results.append({
            'term': term,
            'code': row['code'],
            'preferredLabel': row['preferredLabel'],
            'conceptUri': row['conceptUri']
        })

seen = set()
for r in results:
    key = (r['term'], r['code'], r['preferredLabel'], r['conceptUri'])
    if key not in seen:
        print(f"Searched: '{r['term']}' -> Found: code={r['code']}, label='{r['preferredLabel']}', uri={r['conceptUri']}")
        seen.add(key)
