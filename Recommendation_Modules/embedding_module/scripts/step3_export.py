import os
import json
import yaml
import torch
import numpy as np
import sys

sys.path.append('..')
from model.compgat import CompGATEncoder

def load_config():
    with open("config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def main():
    config = load_config()
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    
    # 1. Load Graph
    graph_path = os.path.join(config['data']['processed_dir'], "extended_graph.pt")
    data = torch.load(graph_path, map_location=device, weights_only=False)
    
    # 2. Load feature dimensions (từ step1 Multimodal Feature Extraction)
    feature_dims_path = os.path.join(config['data']['processed_dir'], "feature_dims.json")
    with open(feature_dims_path, "r") as f:
        node_feature_dims = json.load(f)
    
    # 3. Setup Model and Load Checkpoint
    model_cfg = config['model']
    model = CompGATEncoder(
        node_feature_dims=node_feature_dims,
        hidden_dim=model_cfg['hidden_dim'],
        out_dim=model_cfg['out_dim'],
        num_relations=model_cfg['num_relations'],
        dropout=model_cfg['dropout'],
        attention_lambda=model_cfg['attention_lambda']
    ).to(device)
    
    model_path = os.path.join(config['data']['processed_dir'], "best_model.pt")
    if not os.path.exists(model_path):
        print(f"ERROR: Model checkpoint not found at {model_path}. Please run step2_train.py first.")
        return
        
    model.load_state_dict(torch.load(model_path, map_location=device))
    model.eval()
    
    # 4. Forward Pass
    print("Computing embeddings...")
    with torch.no_grad():
        z_dict = model(data.x_dict, data.edge_index_dict, data.edge_weight_dict)
        
    # 5. Save to .npy
    embeddings_dir = config['data']['embeddings_dir']
    os.makedirs(embeddings_dir, exist_ok=True)
    
    for ntype in ["HocPhan", "KyNangESCO", "NgheNghiepESCO"]:
        if ntype in z_dict:
            emb = z_dict[ntype].cpu().numpy()
            save_path = os.path.join(embeddings_dir, f"{ntype.lower()}_embeddings.npy")
            np.save(save_path, emb)
            print(f"Saved {ntype} embeddings: {emb.shape} to {save_path}")
            
    print("Export completed.")

if __name__ == "__main__":
    main()
