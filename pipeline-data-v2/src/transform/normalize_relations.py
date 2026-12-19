import os
import csv
from pathlib import Path

def normalize_relations(export_dir: str):
    export_path = Path(export_dir)
    
    mapping = {
        'rel_HOC_TRUOC.csv': ('rel_LEARN_BEFORE.csv', 'HOC_TRUOC', 'LEARN_BEFORE'),
        'rel_TIEN_QUYET.csv': ('rel_PREREQUISITE.csv', 'TIEN_QUYET', 'PREREQUISITE')
    }
    
    for old_file, (new_file, old_type, new_type) in mapping.items():
        old_filepath = export_path / old_file
        new_filepath = export_path / new_file
        
        if old_filepath.exists():
            print(f"Processing {old_file}...")
            
            with open(old_filepath, mode='r', encoding='utf-8') as infile:
                reader = csv.DictReader(infile)
                fieldnames = reader.fieldnames
                rows = []
                for row in reader:
                    if 'type' in row and row['type'] == old_type:
                        row['type'] = new_type
                    rows.append(row)
            
            with open(new_filepath, mode='w', encoding='utf-8', newline='') as outfile:
                writer = csv.DictWriter(outfile, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(rows)
                
            print(f"Created {new_file} successfully.")
            os.remove(old_filepath)
            print(f"Deleted {old_file}.")
        else:
            print(f"Not found {old_file}, might be normalized already.")

if __name__ == "__main__":
    base_dir = Path(__file__).resolve().parent.parent.parent
    export_dir = base_dir / "data" / "export" / "final_kg_export_canonical"
    normalize_relations(str(export_dir))
