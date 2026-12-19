import os

replacements = {
    '"data/intermediate/contract/hoc_phan"': '"data/intermediate/contract/hoc_phan"',
    r'"d:\NCKH_2026\src\pipeline-data\data\intermediate\contract"': r'"d:\NCKH_2026\src\pipeline-data\data\intermediate\contract"',
    r"'d:\NCKH_2026\src\pipeline-data\data\intermediate\contract'": r"'d:\NCKH_2026\src\pipeline-data\data\intermediate\contract'",
    '"data/intermediate/cache/extraction"': '"data/intermediate/cache/extraction"',
    '"data/raw/raw_files/': '"data/raw/raw_files/',
    '"data/raw/raw_files"': '"data/raw/raw_files"',
    '"data/intermediate/esco_data"': '"data/intermediate/esco_data"',
    '"data/export/final_kg_export"': '"data/export/final_kg_export"',
    '"data/intermediate/data_missing"': '"data/intermediate/data_missing"',
    '"data/raw/database.zip"': '"data/raw/database.zip"',
    '"config/kg_schema.json"': '"config/kg_schema.json"',
    '"config/columns.json"': '"config/columns.json"',
    '"data/export/thucthe_quanhe_pipeline_v2.xlsx"': '"data/export/thucthe_quanhe_pipeline_v2.xlsx"'
}

for root, dirs, files in os.walk('.'):
    for f in files:
        if f.endswith('.py'):
            path = os.path.join(root, f)
            try:
                with open(path, 'r', encoding='utf-8') as file:
                    content = file.read()
                
                original = content
                for k, v in replacements.items():
                    content = content.replace(k, v)
                
                if content != original:
                    with open(path, 'w', encoding='utf-8') as file:
                        file.write(content)
                    print(f'Updated paths in {path}')
            except Exception as e:
                print(f'Failed to process {path}: {e}')
