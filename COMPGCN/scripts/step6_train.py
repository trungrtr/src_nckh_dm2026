import os
import sys
import torch
import torch.nn as nn
import numpy as np
def roc_auc_score(y_true, y_score):
    import numpy as np
    y_true = np.asarray(y_true)
    y_score = np.asarray(y_score)
    desc_score_indices = np.argsort(y_score, kind="mergesort")[::-1]
    y_score = y_score[desc_score_indices]
    y_true = y_true[desc_score_indices]
    
    distinct_value_indices = np.where(np.diff(y_score))[0]
    threshold_idxs = np.r_[distinct_value_indices, y_true.size - 1]
    
    tps = np.cumsum(y_true)[threshold_idxs]
    fps = 1 + threshold_idxs - tps
    
    tps = np.r_[0, tps]
    fps = np.r_[0, fps]
    
    if fps[-1] <= 0 or tps[-1] <= 0:
        return np.nan
    
    tpr = tps / tps[-1]
    fpr = fps / fps[-1]
    
    return np.trapezoid(tpr, fpr)
from torch.utils.tensorboard import SummaryWriter

# Add project root to sys.path so we can import src_models
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from src_models.model import CompGCNLinkPredictor

import argparse

# ---- Hyperparameters ----
HIDDEN_DIM = 128
NUM_LAYERS = 2
LR = 0.001
WEIGHT_DECAY = 1e-4
MAX_EPOCHS = 300
PATIENCE = 50
K_FOLDS = 5

# ---- Encoder types to train ----
ENCODER_TYPES = ["hetero_sage", "compgcn", "rgcn"]

# ---- Anti-Cherry-Picking Protocol ----
# 5 seeds cố định, khai báo trước — KHÔNG được thay đổi sau khi thấy kết quả.
# Với mỗi fold, thử lần lượt từng seed. Chọn seed ĐẦU TIÊN vượt qua
# early-kill checkpoint, KHÔNG chọn seed có AUC cao nhất.
CANDIDATE_SEEDS = [42, 123, 456, 789, 2026]
EARLY_KILL_EPOCH = 25       # Kiểm tra tại epoch này (GNN cần ~20 epoch warm-up)
EARLY_KILL_LOSS_THRESHOLD = 0.68  # Nếu loss >= ngưỡng này → seed "chết"

if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if sys.stderr and hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

TARGET_RELATIONS = [
    ("HocPhan", "TEACHES_SKILL", "KyNangESCO"),
    ("HocPhan", "TEACHES_KNOWLEDGE", "KyNangESCO"),
    ("HocPhan", "SUPPORTS_SKILL", "KyNangESCO"),
    ("HocPhan", "SUPPORTS_KNOWLEDGE", "KyNangESCO"),
]


def edge_index_dict_for(data, phase):
    """
    phase in ('train', 'val', 'test'):
    - 'train': default background graph + MP edges (data.edge_index_dict)
    - 'val': background graph + all train_pos edges
    - 'test': background graph + all train_pos + val_pos edges
    """
    assert phase in ("train", "val", "test")
    out = {et: data[et].edge_index for et in data.edge_types}
    if phase == "train":
        return out
    key = "mp_val_edge_index" if phase == "val" else "mp_test_edge_index"
    for (s, name, d) in TARGET_RELATIONS:
        rel = (s, name, d)
        if rel in data.edge_types and hasattr(data[rel], key):
            e = getattr(data[rel], key)
            out[rel] = e
            out[(d, f"rev_{name}", s)] = e.flip(0)
    return out


def evaluate(model, data, device, split="val"):
    """Evaluate model on val or test set, return AUC-ROC (macro over all target relations)."""
    model.eval()
    all_labels = []
    all_scores = []

    edge_index_dict_raw = edge_index_dict_for(data, split)

    with torch.no_grad():
        x_dict = {k: v.to(device) for k, v in data.x_dict.items()}
        edge_index_dict = {k: v.to(device) for k, v in edge_index_dict_raw.items()}

        target_edge_label_index_dict = {}
        target_labels_dict = {}
        idx_attr = f"{split}_edge_label_index"
        lbl_attr = f"{split}_edge_label"
        for rel in TARGET_RELATIONS:
            if hasattr(data[rel], idx_attr):
                target_edge_label_index_dict[rel] = getattr(data[rel], idx_attr).to(device)
                target_labels_dict[rel] = getattr(data[rel], lbl_attr)

        if not target_edge_label_index_dict:
            return 0.5

        predictions = model(x_dict, edge_index_dict, target_edge_label_index_dict)

        for rel in TARGET_RELATIONS:
            if rel in predictions and rel in target_labels_dict:
                scores = predictions[rel].cpu().numpy()
                labels = target_labels_dict[rel].cpu().numpy()
                all_scores.append(scores)
                all_labels.append(labels)

    if not all_labels:
        return 0.5

    all_labels = np.concatenate(all_labels)
    all_scores = np.concatenate(all_scores)

    try:
        auc = roc_auc_score(all_labels, all_scores)
    except ValueError:
        auc = 0.5

    return auc


def train_one_seed(fold_idx, seed, data, device, writer_prefix, encoder_type):
    """
    Train model for a single fold with a specific seed.
    Returns (best_val_auc, final_test_auc, used_seed, early_killed).
    
    Protocol:
    - Early stopping & model checkpoint selection use VALIDATION set.
    - At EARLY_KILL_EPOCH, if loss >= EARLY_KILL_LOSS_THRESHOLD → return early_killed=True.
    - Otherwise, train until early stopping or MAX_EPOCHS.
    - Final evaluation evaluates best checkpoint on TEST set.
    """
    ckpt_suffix = f"_{NUM_LAYERS}_layers" if NUM_LAYERS != 2 else ""
    checkpoint_dir = f"../checkpoints/{encoder_type}{ckpt_suffix}"
    os.makedirs(checkpoint_dir, exist_ok=True)

    # Set deterministic seed
    torch.manual_seed(seed)
    np.random.seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed(seed)

    in_channels_dict = {ntype: data[ntype].x.size(1) for ntype in data.node_types}
    edge_types = list(data.edge_types)
    target_rel_names = [rel[1] for rel in TARGET_RELATIONS]

    model = CompGCNLinkPredictor(
        in_channels_dict=in_channels_dict,
        hidden_dim=HIDDEN_DIM,
        num_layers=NUM_LAYERS,
        edge_types=edge_types,
        target_relations=target_rel_names,
        encoder_type=encoder_type,
    ).to(device)

    optimizer = torch.optim.Adam(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
        optimizer, mode='min', factor=0.5, patience=15, min_lr=1e-5
    )
    criterion = nn.BCEWithLogitsLoss()

    writer = SummaryWriter(log_dir=f"../runs/{writer_prefix}")

    best_val_auc = 0.0
    patience_counter = 0

    for epoch in range(1, MAX_EPOCHS + 1):
        # ---- Training ----
        model.train()
        x_dict = {k: v.to(device) for k, v in data.x_dict.items()}
        edge_index_dict = {k: v.to(device) for k, v in data.edge_index_dict.items()}

        target_edge_label_index_dict = {}
        for rel in TARGET_RELATIONS:
            if hasattr(data[rel], 'train_edge_label_index'):
                target_edge_label_index_dict[rel] = data[rel].train_edge_label_index.to(device)

        predictions = model(x_dict, edge_index_dict, target_edge_label_index_dict)

        total_loss = 0.0
        num_rels = 0
        for rel in TARGET_RELATIONS:
            if rel in predictions:
                pred = predictions[rel]
                label = data[rel].train_edge_label.to(device)
                total_loss += criterion(pred, label)
                num_rels += 1

        if num_rels > 0:
            total_loss = total_loss / num_rels

        optimizer.zero_grad()
        total_loss.backward()
        optimizer.step()

        train_loss = total_loss.item()
        scheduler.step(train_loss)

        # ---- Early-Kill Checkpoint ----
        if epoch == EARLY_KILL_EPOCH:
            if train_loss >= EARLY_KILL_LOSS_THRESHOLD:
                print(f"    [EARLY-KILL] Seed {seed} killed at epoch {epoch}: loss={train_loss:.4f} >= {EARLY_KILL_LOSS_THRESHOLD}")
                writer.close()
                return 0.0, 0.0, seed, True  # early_killed = True

        # ---- Validation Evaluation ----
        val_auc = evaluate(model, data, device, split="val")

        # ---- Logging ----
        writer.add_scalar("Loss/train", train_loss, epoch)
        writer.add_scalar("AUC/val", val_auc, epoch)
        writer.add_scalar("LR", optimizer.param_groups[0]['lr'], epoch)

        if epoch % 10 == 0 or epoch == 1 or epoch == EARLY_KILL_EPOCH:
            print(f"    Epoch {epoch:3d} | Loss: {train_loss:.4f} | Val AUC: {val_auc:.4f} | LR: {optimizer.param_groups[0]['lr']:.6f}")

        # ---- Early Stopping on Validation AUC ----
        if val_auc > best_val_auc:
            best_val_auc = val_auc
            patience_counter = 0
            ckpt_path = os.path.join(checkpoint_dir, f"best_model_fold_{fold_idx}.pt")
            torch.save(model.state_dict(), ckpt_path)
        else:
            patience_counter += 1
            if patience_counter >= PATIENCE:
                print(f"    Early stopping at epoch {epoch}. Best Val AUC: {best_val_auc:.4f}")
                break

    # Load best checkpoint to evaluate final held-out test AUC
    ckpt_path = os.path.join(checkpoint_dir, f"best_model_fold_{fold_idx}.pt")
    if os.path.exists(ckpt_path):
        model.load_state_dict(torch.load(ckpt_path, map_location=device, weights_only=False))
    final_test_auc = evaluate(model, data, device, split="test")

    writer.close()
    return best_val_auc, final_test_auc, seed, False  # early_killed = False


def train_one_fold(fold_idx, device, encoder_type):
    """
    Anti-Cherry-Picking Protocol:
    Try each seed in CANDIDATE_SEEDS in order.
    Pick the FIRST seed that survives the early-kill checkpoint.
    Do NOT pick the seed with the best final AUC.
    """
    splits_dir = "../data_processed/05_splits"
    fold_path = os.path.join(splits_dir, f"fold_{fold_idx}.pt")
    data = torch.load(fold_path, weights_only=False)

    for seed_idx, seed in enumerate(CANDIDATE_SEEDS):
        print(f"\n  --- Trying seed {seed} ({seed_idx+1}/{len(CANDIDATE_SEEDS)}) ---")
        writer_prefix = f"{encoder_type}/fold_{fold_idx}_seed_{seed}"

        best_val_auc, final_test_auc, used_seed, early_killed = train_one_seed(
            fold_idx, seed, data, device, writer_prefix, encoder_type
        )

        if not early_killed:
            # This seed survived! Use it (first-pass protocol).
            print(f"  >>> Seed {seed} PASSED. Best Val AUC: {best_val_auc:.4f} | Test AUC: {final_test_auc:.4f}")
            return final_test_auc, used_seed, data

    # All seeds were killed — fallback: use the last seed's result
    print(f"  >>> WARNING: All {len(CANDIDATE_SEEDS)} seeds were early-killed for fold {fold_idx+1}!")
    print(f"  >>> Fallback: using last seed {CANDIDATE_SEEDS[-1]} with Test AUC {final_test_auc:.4f}")
    return final_test_auc, CANDIDATE_SEEDS[-1], data


def log_compgcn_alpha(fold_idx, data, device):
    """Load the best CompGCN checkpoint for a fold and log learned alpha values."""
    ckpt_suffix = f"_{NUM_LAYERS}_layers" if NUM_LAYERS != 2 else ""
    checkpoint_dir = f"../checkpoints/compgcn{ckpt_suffix}"
    ckpt_path = os.path.join(checkpoint_dir, f"best_model_fold_{fold_idx}.pt")
    
    if not os.path.exists(ckpt_path):
        return None
    
    in_channels_dict = {ntype: data[ntype].x.size(1) for ntype in data.node_types}
    edge_types = list(data.edge_types)
    target_rel_names = [rel[1] for rel in TARGET_RELATIONS]
    
    model = CompGCNLinkPredictor(
        in_channels_dict=in_channels_dict,
        hidden_dim=HIDDEN_DIM,
        num_layers=NUM_LAYERS,
        edge_types=edge_types,
        target_relations=target_rel_names,
        encoder_type="compgcn",
    ).to(device)
    
    model.load_state_dict(torch.load(ckpt_path, map_location=device))
    alpha_values = model.encoder.get_alpha_values()
    return alpha_values


def main():
    global NUM_LAYERS, ENCODER_TYPES
    parser = argparse.ArgumentParser(description="Train Graph Link Prediction Models")
    parser.add_argument('--num_layers', type=int, default=2, help='Number of GNN layers')
    parser.add_argument('--encoder_types', type=str, nargs='+', default=["hetero_sage", "compgcn", "rgcn"], help='List of encoders to train')
    args = parser.parse_args()

    NUM_LAYERS = args.num_layers
    ENCODER_TYPES = args.encoder_types

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")
    print(f"Config: num_layers={NUM_LAYERS}, encoders={ENCODER_TYPES}")
    print(f"\n=== Anti-Cherry-Picking Protocol ===")
    print(f"Candidate seeds (fixed, pre-declared): {CANDIDATE_SEEDS}")
    print(f"Early-kill checkpoint: epoch {EARLY_KILL_EPOCH}, loss threshold >= {EARLY_KILL_LOSS_THRESHOLD}")
    print(f"Selection rule: FIRST seed that passes early-kill (not best AUC)")

    for encoder_type in ENCODER_TYPES:
        print(f"\n{'#'*60}")
        print(f"# TRAINING ENCODER: {encoder_type.upper()}")
        print(f"{'#'*60}")

        fold_results = []
        fold_data_cache = {}  # Cache data for alpha logging
        
        for fold in range(K_FOLDS):
            sep = "=" * 55
            print(f"\n{sep}")
            print(f"Training Fold {fold + 1}/{K_FOLDS} [{encoder_type}]")
            print(sep)
            best_auc, used_seed, data = train_one_fold(fold, device, encoder_type)
            fold_results.append((best_auc, used_seed))
            fold_data_cache[fold] = data
            print(f"Fold {fold + 1} Result: AUC = {best_auc:.4f} (seed={used_seed})")

        sep = "=" * 55
        print(f"\n{sep}")
        print(f"FINAL RESULTS [{encoder_type.upper()}] (5-Fold Cross Validation)")
        print(f"Anti-Cherry-Picking: first-pass seed selection")
        print(sep)
        aucs = []
        for i, (auc_val, seed) in enumerate(fold_results):
            print(f"  Fold {i+1}: AUC = {auc_val:.4f} (seed={seed})")
            aucs.append(auc_val)
        print(f"\n  Mean AUC: {np.mean(aucs):.4f} +/- {np.std(aucs):.4f}")

        # Log alpha values for CompGCN
        if encoder_type == "compgcn":
            print(f"\n{sep}")
            print(f"LEARNED ALPHA (Residual Weight) — CompGCN")
            print(sep)
            for fold in range(K_FOLDS):
                alpha_values = log_compgcn_alpha(fold, fold_data_cache[fold], device)
                if alpha_values:
                    alpha_str = " | ".join([f"{k}: {v:.4f}" for k, v in alpha_values.items()])
                    print(f"  Fold {fold+1}: {alpha_str}")


if __name__ == "__main__":
    main()
