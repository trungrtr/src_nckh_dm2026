import json

json_file = r'd:\NCKH_2026\src\Recommendation_Modules\outputs\HTTT\student_08_sem04_binh_thuong\Kỹ sư dữ liệu.json'
with open(json_file, 'r', encoding='utf-8') as f:
    data = json.load(f)

for sem, courses in data['semesters'].items():
    print(f'SEM {sem}:')
    for c in courses:
        print(f"  - {c['ma_hoc_phan']}")
