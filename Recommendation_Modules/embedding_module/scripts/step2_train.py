import os
import json
import yaml
import torch
import torch.optim as optim
import random
import numpy as np
import sys
import torch.nn.functional as F

# Add parent directory to path to import model
sys.path.append('..')
from model.compgat import CompGATEncoder
from model.loss import EdgeWeightedInfoNCE, SemiHardTripletLoss

def load_config():
    with open("config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def set_seed(seed):
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    np.random.seed(seed)
    random.seed(seed)

def check_embedding_collapse(model, data, n_sample=128) -> float:
    """Healthy: 0.0-0.3 | Warning: 0.5-0.8 | Collapsed: >0.85"""
    model.eval()
    with torch.no_grad():
        all_emb = model(data.x_dict, data.edge_index_dict, data.edge_weight_dict)
        emb_list = [v for k, v in all_emb.items()]
        all_emb_tensor = torch.cat(emb_list, dim=0)
        n = all_emb_tensor.size(0)
        idx = torch.randperm(n)[:min(n, n_sample)]
        sample = F.normalize(all_emb_tensor[idx], dim=-1)
        sim = torch.mm(sample, sample.t())
        n_s = sim.size(0)
        avg_sim = (sim.sum() - sim.trace()) / (n_s * (n_s - 1))
    return avg_sim.item()



def main():
    config = load_config()
    set_seed(config['training']['seed'])
    
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"Using device: {device}")
    
    # 1. Load Graph
    graph_path = os.path.join(config['data']['processed_dir'], "extended_graph.pt")
    data = torch.load(graph_path, map_location=device, weights_only=False)
    print("Graph loaded successfully.")
    
    # 2. Load feature dimensions (từ step1 Multimodal Feature Extraction)
    feature_dims_path = os.path.join(config['data']['processed_dir'], "feature_dims.json")
    with open(feature_dims_path, "r") as f:
        node_feature_dims = json.load(f)
    print(f"Feature dimensions: {node_feature_dims}")
    
    # 3. Setup Model (Per-Type Projection)
    model_cfg = config['model']
    model = CompGATEncoder(
        node_feature_dims=node_feature_dims,
        hidden_dim=model_cfg['hidden_dim'],
        out_dim=model_cfg['out_dim'],
        num_relations=model_cfg['num_relations'],
        dropout=model_cfg['dropout'],
        attention_lambda=model_cfg['attention_lambda']
    ).to(device)
    
    print(f"Model parameters: {sum(p.numel() for p in model.parameters()):,}")
    
    # G2: Đổi optimizer và giảm Learning Rate
    optimizer = optim.AdamW(model.parameters(), 
                            lr=3e-4, 
                            weight_decay=1e-4)
    
    # G3: Thêm LR Scheduler
    from torch.optim.lr_scheduler import LinearLR, CosineAnnealingLR
    warmup_scheduler = LinearLR(optimizer, start_factor=0.1, end_factor=1.0, total_iters=10)
    cosine_scheduler = CosineAnnealingLR(optimizer, T_max=200, eta_min=1e-5)
    
    # Khởi tạo hàm loss (G4, G5)
    infonce_criterion = EdgeWeightedInfoNCE(temperature=0.15)
    triplet_criterion = SemiHardTripletLoss(margin=0.8)
    
    hp_kn_edge_types = [
        ("HocPhan", "TEACHES_SKILL", "KyNangESCO"),
        ("HocPhan", "TEACHES_KNOWLEDGE", "KyNangESCO"),
        ("HocPhan", "SUPPORTS_SKILL", "KyNangESCO"),
        ("HocPhan", "SUPPORTS_KNOWLEDGE", "KyNangESCO")
    ]
    
    kn_nn_edge_type = ("NgheNghiepESCO", "REQUIRES_SKILL", "KyNangESCO")
    
    best_loss = float('inf')
    patience_counter = 0
    epochs = config['training']['epochs']
    
    print("\nStarting training...")
    for epoch in range(epochs):
        model.train()
        optimizer.zero_grad()
        
        # Forward pass
        z_dict = model(data.x_dict, data.edge_index_dict, data.edge_weight_dict)
        
        loss_main = torch.tensor(0.0, device=device)
        # Compute main loss for HP -> KN
        for etype in hp_kn_edge_types:
            if etype in data.edge_index_dict:
                edges = data.edge_index_dict[etype]
                z_u = z_dict[etype[0]][edges[0]]
                z_v_pos = z_dict[etype[2]][edges[1]]
                ew = data.edge_weight_dict.get(etype) if hasattr(data, 'edge_weight_dict') else None
                loss_main += infonce_criterion(z_u, z_v_pos, edge_weights=ew)
                
        # Compute main loss for NN -> KN
        if kn_nn_edge_type in data.edge_index_dict:
            edges = data.edge_index_dict[kn_nn_edge_type]
            z_u = z_dict[kn_nn_edge_type[0]][edges[0]]
            z_v_pos = z_dict[kn_nn_edge_type[2]][edges[1]]
            ew = data.edge_weight_dict.get(kn_nn_edge_type) if hasattr(data, 'edge_weight_dict') else None
            loss_main += infonce_criterion(z_u, z_v_pos, edge_weights=ew)
            
        # Triplet loss
        loss_triplet = torch.tensor(0.0, device=device)
        if kn_nn_edge_type in data.edge_index_dict:
            edges = data.edge_index_dict[kn_nn_edge_type] # NN -> KN
            anchor = z_dict["KyNangESCO"][edges[1]]
            pos = z_dict["NgheNghiepESCO"][edges[0]]
            
            all_negatives = z_dict["NgheNghiepESCO"] # Truyền toàn bộ để lấy semi-hard
            ew = data.edge_weight_dict.get(kn_nn_edge_type) if hasattr(data, 'edge_weight_dict') else None
            loss_triplet = triplet_criterion(anchor, pos, all_negatives, edge_weights=ew)
            
        # G6: Điều chỉnh trọng số Loss tổng hợp 60/40
        w_infonce = 0.6
        w_triplet = 0.4
        total_loss = w_infonce * loss_main + w_triplet * loss_triplet
                     
        total_loss.backward()
        # G1: Gradient Clipping
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        
        # Schedulers
        if epoch < 10:
            warmup_scheduler.step()
        else:
            cosine_scheduler.step()
            
        # G7: Collapse Detection
        if (epoch + 1) % 10 == 0:
            collapse = check_embedding_collapse(model, data)
            if collapse > 0.85:
                print(f"Warning: Embedding collapse detected ({collapse:.4f}). Halving LR.")
                for pg in optimizer.param_groups:
                    pg['lr'] *= 0.5
        
        if (epoch + 1) % 10 == 0 or epoch == 0:
            print(f"Epoch {epoch+1:3d}/{epochs} | Total: {total_loss.item():.4f} | Main: {loss_main.item():.4f} | Triplet: {loss_triplet.item():.4f}")
            
        if total_loss.item() < best_loss:
            best_loss = total_loss.item()
            torch.save(model.state_dict(), os.path.join(config['data']['processed_dir'], "best_model.pt"))
            patience_counter = 0
        else:
            patience_counter += 1
            if patience_counter >= config['training']['patience']:
                print(f"Early stopping at epoch {epoch+1}")
                break
    
    print("\nTraining completed. Best model saved.")

if __name__ == "__main__":
    main()
