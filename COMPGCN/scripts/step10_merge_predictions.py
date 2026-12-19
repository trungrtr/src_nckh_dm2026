import os
import csv
import json

def load_mappings(hp_map_path, skill_map_path):
    with open(hp_map_path, 'r', encoding='utf-8') as f:
        hp_map = json.load(f)
    with open(skill_map_path, 'r', encoding='utf-8') as f:
        skill_map = json.load(f)
    return hp_map, skill_map

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    cleaned_data_dir = os.path.join(base_dir, '..', 'data_processed', '02_cleaned')
    predictions_file = os.path.join(base_dir, 'predicted_new_relations.csv')
    
    hp_map_path = os.path.join(cleaned_data_dir, 'mappings', 'HocPhan_mapping.json')
    skill_map_path = os.path.join(cleaned_data_dir, 'mappings', 'KyNangESCO_mapping.json')
    
    print("Loading mappings...")
    hp_map, skill_map = load_mappings(hp_map_path, skill_map_path)
    
    # Read predictions
    predictions_by_type = {}
    print("Reading predicted_new_relations.csv...")
    if not os.path.exists(predictions_file):
        print(f"Error: {predictions_file} does not exist.")
        return

    with open(predictions_file, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            rel_type = row['Relation_Type']
            if rel_type not in predictions_by_type:
                predictions_by_type[rel_type] = []
            
            predictions_by_type[rel_type].append({
                'source_id': row['HocPhan_Ma'],
                'target_id': row['KyNang_URI'],
                'type': rel_type,
                'source_index': hp_map[row['HocPhan_Ma']],
                'target_index': skill_map[row['KyNang_URI']]
            })

    # Append to respective original files
    for rel_type, new_rows in predictions_by_type.items():
        rel_file = os.path.join(cleaned_data_dir, f'rel_{rel_type}.csv')
        
        # Load existing pairs to avoid duplication
        existing_pairs = set()
        if os.path.exists(rel_file):
            with open(rel_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    existing_pairs.add((row['source_id'], row['target_id']))
        else:
            print(f"Warning: Original file {rel_file} not found. A new one will be created.")
            
        added_count = 0
        with open(rel_file, 'a', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=['source_id', 'target_id', 'type', 'source_index', 'target_index'])
            if not os.path.exists(rel_file) or os.path.getsize(rel_file) == 0:
                writer.writeheader()
                
            for row in new_rows:
                if (row['source_id'], row['target_id']) not in existing_pairs:
                    writer.writerow(row)
                    added_count += 1
                    
        print(f"[{rel_type}] Appended {added_count} new relations to rel_{rel_type}.csv")

if __name__ == "__main__":
    main()
