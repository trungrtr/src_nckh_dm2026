import os
import csv
import shutil

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    raw_data_dir = os.path.join(base_dir, '..', 'raw_data')
    export_dir = os.path.join(base_dir, '..', 'export')
    predictions_file = os.path.join(base_dir, 'predicted_new_relations.csv')
    
    # 1. Create export folder
    if not os.path.exists(export_dir):
        os.makedirs(export_dir)
        print(f"Created directory: {export_dir}")
        
    # 2. Copy all files from raw_data to export to ensure data integrity
    print("Copying files from raw_data to export...")
    for filename in os.listdir(raw_data_dir):
        src_file = os.path.join(raw_data_dir, filename)
        dst_file = os.path.join(export_dir, filename)
        if os.path.isfile(src_file):
            shutil.copy2(src_file, dst_file)
            
    # 3. Read predicted relations
    print("Reading predicted_new_relations.csv...")
    if not os.path.exists(predictions_file):
        print(f"Error: {predictions_file} does not exist.")
        return
        
    predictions_by_type = {}
    with open(predictions_file, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            rel_type = row['Relation_Type']
            if rel_type not in predictions_by_type:
                predictions_by_type[rel_type] = []
            
            # The schema in raw_data is: source_id,target_id,type,retrieval_score,validation_confidence
            predictions_by_type[rel_type].append({
                'source_id': row['HocPhan_Ma'],
                'target_id': row['KyNang_URI'],
                'type': rel_type,
                'retrieval_score': '', # Leave blank or set to 1.0 depending on preference
                'validation_confidence': row['Score'] # Using model score
            })

    # 4. Append to the copied relation files in export
    print("Appending new relations to export folder...")
    for rel_type, new_rows in predictions_by_type.items():
        rel_file = os.path.join(export_dir, f'rel_{rel_type}.csv')
        
        # Load existing pairs to avoid duplication
        existing_pairs = set()
        fieldnames = ['source_id', 'target_id', 'type', 'retrieval_score', 'validation_confidence']
        
        if os.path.exists(rel_file):
            with open(rel_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                fieldnames = reader.fieldnames if reader.fieldnames else fieldnames
                for row in reader:
                    existing_pairs.add((row['source_id'], row['target_id']))
        else:
            print(f"Warning: Original file {rel_file} not found. A new one will be created.")
            
        added_count = 0
        with open(rel_file, 'a', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            if not os.path.exists(rel_file) or os.path.getsize(rel_file) == 0:
                writer.writeheader()
                
            for row in new_rows:
                if (row['source_id'], row['target_id']) not in existing_pairs:
                    writer.writerow(row)
                    added_count += 1
                    
        print(f"[{rel_type}] Appended {added_count} new relations to {os.path.basename(rel_file)}")
        
    print(f"\nSuccessfully created final dataset at: {export_dir}")

if __name__ == "__main__":
    main()
