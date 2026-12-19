import os
import pandas as pd
import torch
from sentence_transformers import SentenceTransformer
from sklearn.preprocessing import OneHotEncoder, LabelEncoder

def main():
    input_dir = "../data_processed/02_cleaned"
    output_dir = "../data_processed/03_features"
    os.makedirs(output_dir, exist_ok=True)
    
    print("Loading Sentence Transformer model...")
    # Use a multilingual lightweight model
    model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
    
    # Configuration based on stage 2 cleaning
    nodes_config = {
        "HocPhan": {
            "cat_cols": ["loai_hoc_phan"],
            "num_cols": ["so_tin_chi_tong", "hoc_ky_goi_y", "is_missing_desc", "is_missing_so_tin_chi_tong", "is_missing_hoc_ky_goi_y"]
        },
        "CLO": {
            "cat_cols": ["muc_do", "pi_so"],
            "num_cols": ["is_missing_desc"]
        },
        "MucTieuHocPhan": {
            "cat_cols": ["loai_muc_tieu"],
            "num_cols": ["is_missing_desc"]
        },
        "Bai": {
            "cat_cols": [],
            "num_cols": ["so_thu_tu", "is_missing_desc", "is_missing_so_thu_tu"]
        },
        "ConceptTag": {
            "cat_cols": ["loai"],
            "num_cols": ["is_missing_desc"]
        },
        "KyNangESCO": {
            "cat_cols": ["concept_type", "skill_type", "reuse_level", "status", "uniskill_domain"],
            "num_cols": ["is_missing_desc"]
        }
    }
    
    print("\n--- Starting Feature Engineering ---")
    
    for node_name, config in nodes_config.items():
        file_path = os.path.join(input_dir, f"{node_name}.csv")
        if not os.path.exists(file_path):
            print(f"Skipping {node_name} (file not found)")
            continue
            
        print(f"\nProcessing {node_name}...")
        df = pd.read_csv(file_path)
        
        # Ensure it is sorted by node_index just in case
        if "node_index" in df.columns:
            df = df.sort_values("node_index").reset_index(drop=True)
            
        feature_tensors = []
        
        # 1. Text Embedding
        if "text_feature" in df.columns:
            texts = df["text_feature"].fillna("").astype(str).tolist()
            print(f"  Encoding {len(texts)} text features...")
            text_emb = model.encode(texts, convert_to_tensor=True, show_progress_bar=True)
            feature_tensors.append(text_emb.cpu())
            
        # 2. Categorical & Numeric Features
        emb_indices = {}
        
        cat_tensors = []
        for col in config["cat_cols"]:
            if col in df.columns:
                unique_count = df[col].nunique()
                values = df[[col]].fillna("unknown").astype(str).values
                
                if unique_count >= 10:
                    # Treat as Embedding Index (Label Encoding)
                    le = LabelEncoder()
                    encoded_idx = le.fit_transform(values.ravel())
                    emb_indices[col] = torch.tensor(encoded_idx, dtype=torch.long)
                    print(f"  LabelEncoded '{col}' (>= 10 unique classes)")
                else:
                    # Treat as One-Hot Encoding
                    ohe = OneHotEncoder(sparse_output=False, handle_unknown='ignore')
                    encoded_onehot = ohe.fit_transform(values)
                    cat_tensors.append(torch.tensor(encoded_onehot, dtype=torch.float32))
                    print(f"  One-hot encoded '{col}' (< 10 unique classes)")
                    
        if cat_tensors:
            cat_features = torch.cat(cat_tensors, dim=1)
            feature_tensors.append(cat_features)
            
        # Numeric Features
        num_cols = [c for c in config["num_cols"] if c in df.columns]
        if num_cols:
            num_data = df[num_cols].fillna(0.0).astype(float).values
            num_features = torch.tensor(num_data, dtype=torch.float32)
            feature_tensors.append(num_features)
            print(f"  Added {len(num_cols)} numeric/flag features")
            
        # 3. Concatenate all continuous features to form 'x'
        if feature_tensors:
            x = torch.cat(feature_tensors, dim=1)
        else:
            x = torch.empty((len(df), 0), dtype=torch.float32)
            
        print(f"  Final 'x' shape: {x.shape}")
        
        # 4. Save to dictionary
        output_data = {
            "x": x
        }
        if emb_indices:
            output_data["emb_indices"] = emb_indices
            
        out_path = os.path.join(output_dir, f"{node_name}_features.pt")
        torch.save(output_data, out_path)
        print(f"  Saved to {out_path}")
        
    print("\nFeature Engineering completed successfully.")

if __name__ == "__main__":
    main()
