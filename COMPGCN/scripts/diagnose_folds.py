import torch
import numpy as np

target_rels = [
    ("HocPhan", "TEACHES_SKILL", "KyNangESCO"),
    ("HocPhan", "TEACHES_KNOWLEDGE", "KyNangESCO"),
    ("HocPhan", "SUPPORTS_SKILL", "KyNangESCO"),
    ("HocPhan", "SUPPORTS_KNOWLEDGE", "KyNangESCO"),
]

for fold_idx in [0, 4, 2]:  # Bad folds (1,5) + Good fold (3) for comparison
    data = torch.load(f"../data_processed/05_splits/fold_{fold_idx}.pt", weights_only=False)
    label = "BAD" if fold_idx in [0, 4] else "GOOD"
    sep = "=" * 60
    print(f"\n{sep}")
    print(f"FOLD {fold_idx+1} (fold_{fold_idx}.pt) - {label}")
    print(sep)

    # 1. Message Passing Edges
    print("\n--- Message Passing Edges ---")
    for etype in data.edge_types:
        ne = data[etype].edge_index.size(1)
        print(f"  {etype}: {ne} edges")

    # 2. Degree distribution
    for ntype in ["HocPhan", "KyNangESCO"]:
        num_nodes = data[ntype].x.size(0)
        degree = torch.zeros(num_nodes, dtype=torch.long)
        for etype in data.edge_types:
            src_type, rel, dst_type = etype
            ei = data[etype].edge_index
            if src_type == ntype:
                for idx in ei[0].tolist():
                    degree[idx] += 1
            if dst_type == ntype:
                for idx in ei[1].tolist():
                    degree[idx] += 1
        isolated = (degree == 0).sum().item()
        print(f"\n--- {ntype} Degree Distribution ---")
        print(f"  Total: {num_nodes}, Isolated(deg=0): {isolated}")
        print(f"  Min: {degree.min().item()}, Max: {degree.max().item()}, Mean: {degree.float().mean().item():.2f}, Median: {degree.float().median().item():.1f}")
        # Histogram buckets
        for threshold in [0, 1, 5, 10, 50]:
            count = (degree <= threshold).sum().item()
            print(f"  Nodes with degree <= {threshold}: {count}")

    # 3. Target edge stats
    print("\n--- Target Edges (Train/Test) ---")
    for rel in target_rels:
        if rel in data.edge_types:
            train_pos = (data[rel].train_edge_label == 1).sum().item() if hasattr(data[rel], "train_edge_label") else 0
            test_pos = (data[rel].test_edge_label == 1).sum().item() if hasattr(data[rel], "test_edge_label") else 0
            mp_edges = data[rel].edge_index.size(1)
            print(f"  {rel[1]}: MP_edges={mp_edges}, Train+={train_pos}, Test+={test_pos}")
