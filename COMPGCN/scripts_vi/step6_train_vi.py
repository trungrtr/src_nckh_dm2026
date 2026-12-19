"""
Bước 6 (Phiên bản 100% Tiếng Việt):
Huấn luyện các mô hình dự đoán liên kết (CompGCN, R-GCN, HeteroSAGE) trên bộ dữ liệu
đồ thị 100% Tiếng Việt (`data_processed_vi/05_splits`) với CÙNG siêu tham số,
CÙNG kiến trúc và CÙNG giao thức Anti-Cherry-Picking (`CANDIDATE_SEEDS = [42, 123, 456, 789, 2026]`)
như bản Tiếng Anh gốc. Toàn bộ checkpoints lưu tách biệt tại `checkpoints_vi/`.
"""

import argparse
import json
import os
import random
import sys
import numpy as np
import torch
import torch.nn as nn
from sklearn.metrics import roc_auc_score

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
COMPGCN_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))
sys.path.insert(0, SCRIPT_DIR)
sys.path.insert(0, COMPGCN_DIR)

from schema_vi import REV_PREFIX_VI, TARGET_RELATIONS_VI
from src_models.model import CompGCNLinkPredictor

# Cấu hình y hệt step6_train.py bản Tiếng Anh
CANDIDATE_SEEDS = [42, 123, 456, 789, 2026]
EARLY_KILL_EPOCH = 30
EARLY_KILL_LOSS_THRESHOLD = 0.65

HIDDEN_DIM = 128
NUM_LAYERS = 2
LR = 0.001
WEIGHT_DECAY = 1e-4
MAX_EPOCHS = 300
PATIENCE = 50
K_FOLDS = 5

SPLITS_VI_DIR = os.path.join(COMPGCN_DIR, "data_processed_vi", "05_splits")
CKPTS_VI_ROOT = os.path.join(COMPGCN_DIR, "checkpoints_vi")
RESULTS_VI_DIR = os.path.join(COMPGCN_DIR, "results_vi")


def set_seed(seed: int):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)


def edge_index_dict_for_vi(data, phase: str):
    """Xây dựng edge_index_dict truyền tin theo giai đoạn (train/val/test) với tiền tố NGUOC_*."""
    assert phase in ("train", "val", "test")
    out = {et: data[et].edge_index for et in data.edge_types}
    if phase == "train":
        return out
    key = "mp_val_edge_index" if phase == "val" else "mp_test_edge_index"
    for s, name, d in TARGET_RELATIONS_VI:
        rel = (s, name, d)
        if rel in data.edge_types and key in data[rel]:
            e = data[rel][key]
            out[rel] = e
            out[(d, f"{REV_PREFIX_VI}{name}", s)] = e.flip(0)
    return out


def evaluate_macro_auc(model, data, device, split="val") -> float:
    model.eval()
    label_idx_attr = f"{split}_edge_label_index"
    label_attr = f"{split}_edge_label"
    with torch.no_grad():
        x_dict = {k: v.to(device) for k, v in data.x_dict.items()}
        edge_index_dict = {k: v.to(device) for k, v in edge_index_dict_for_vi(data, split).items()}

        target_edge_label_index_dict = {}
        for rel in TARGET_RELATIONS_VI:
            if rel in data.edge_types and hasattr(data[rel], label_idx_attr):
                target_edge_label_index_dict[rel] = getattr(data[rel], label_idx_attr).to(device)

        predictions = model(x_dict, edge_index_dict, target_edge_label_index_dict)
        aucs = []
        for rel, pred in predictions.items():
            labels = getattr(data[rel], label_attr).cpu().numpy()
            scores = torch.sigmoid(pred).cpu().numpy()
            if len(set(labels)) > 1:
                try:
                    aucs.append(roc_auc_score(labels, scores))
                except ValueError:
                    pass
        return float(np.mean(aucs)) if aucs else 0.0


def train_one_seed(fold_idx: int, seed: int, data, device, encoder_type: str):
    set_seed(seed)
    in_channels_dict = {ntype: data[ntype].x.size(1) for ntype in data.node_types}
    edge_types = list(data.edge_types)
    target_rel_names = [rel[1] for rel in TARGET_RELATIONS_VI]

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
        optimizer, mode="min", factor=0.5, patience=15, min_lr=1e-5
    )
    criterion = nn.BCEWithLogitsLoss()

    x_dict = {k: v.to(device) for k, v in data.x_dict.items()}
    edge_index_dict = {k: v.to(device) for k, v in edge_index_dict_for_vi(data, "train").items()}

    train_edge_label_index_dict = {}
    for rel in TARGET_RELATIONS_VI:
        if rel in data.edge_types and hasattr(data[rel], "train_edge_label_index"):
            train_edge_label_index_dict[rel] = data[rel].train_edge_label_index.to(device)

    best_val_auc = 0.0
    patience_counter = 0
    ckpt_suffix = f"_{NUM_LAYERS}_layers" if NUM_LAYERS != 2 else ""
    checkpoint_dir = os.path.join(CKPTS_VI_ROOT, f"{encoder_type}{ckpt_suffix}")
    os.makedirs(checkpoint_dir, exist_ok=True)
    ckpt_path = os.path.join(checkpoint_dir, f"best_model_fold_{fold_idx}.pt")

    best_epoch = 0
    for epoch in range(1, MAX_EPOCHS + 1):
        model.train()
        predictions = model(x_dict, edge_index_dict, train_edge_label_index_dict)

        total_loss = 0.0
        num_rels = 0
        for rel in TARGET_RELATIONS_VI:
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

        if epoch == EARLY_KILL_EPOCH and train_loss >= EARLY_KILL_LOSS_THRESHOLD:
            print(f"    [EARLY-KILL] Seed {seed} bị loại ở epoch {epoch}: loss={train_loss:.4f} >= {EARLY_KILL_LOSS_THRESHOLD}")
            return 0.0, 0.0, seed, True, epoch

        val_auc = evaluate_macro_auc(model, data, device, split="val")
        if epoch % 25 == 0 or epoch == 1 or epoch == EARLY_KILL_EPOCH:
            print(f"    Epoch {epoch:3d} | Train Loss: {train_loss:.4f} | Val AUC: {val_auc:.4f}")

        if val_auc > best_val_auc:
            best_val_auc = val_auc
            best_epoch = epoch
            patience_counter = 0
            torch.save(model.state_dict(), ckpt_path)
        else:
            patience_counter += 1
            if patience_counter >= PATIENCE:
                print(f"    Dừng sớm ở epoch {epoch} (Best Epoch={best_epoch}, Best Val AUC={best_val_auc:.4f})")
                break

    if os.path.exists(ckpt_path):
        model.load_state_dict(torch.load(ckpt_path, map_location=device, weights_only=False))
    final_test_auc = evaluate_macro_auc(model, data, device, split="test")
    return best_val_auc, final_test_auc, seed, False, best_epoch


def train_one_fold(fold_idx: int, device, encoder_type: str):
    data = torch.load(os.path.join(SPLITS_VI_DIR, f"fold_{fold_idx}.pt"), weights_only=False)
    for seed_idx, seed in enumerate(CANDIDATE_SEEDS):
        print(f"  --- Thử seed {seed} ({seed_idx + 1}/{len(CANDIDATE_SEEDS)}) ---")
        best_val_auc, final_test_auc, used_seed, early_killed, best_epoch = train_one_seed(
            fold_idx, seed, data, device, encoder_type
        )
        if not early_killed:
            print(f"  >>> Seed {seed} HỢP LỆ | Best Val AUC: {best_val_auc:.4f} | Test Macro AUC: {final_test_auc:.4f}")
            return {
                "fold": fold_idx,
                "seed": used_seed,
                "best_epoch": best_epoch,
                "best_val_auc": best_val_auc,
                "test_macro_auc": final_test_auc,
            }
    return {
        "fold": fold_idx,
        "seed": CANDIDATE_SEEDS[-1],
        "best_epoch": best_epoch,
        "best_val_auc": best_val_auc,
        "test_macro_auc": final_test_auc,
    }


def main():
    global NUM_LAYERS
    parser = argparse.ArgumentParser(description="Huấn luyện mô hình GNN trên dữ liệu 100% Tiếng Việt")
    parser.add_argument("--num_layers", type=int, default=2)
    parser.add_argument("--encoder_types", type=str, nargs="+", default=["hetero_sage", "compgcn", "rgcn"])
    args = parser.parse_args()
    NUM_LAYERS = args.num_layers

    os.makedirs(RESULTS_VI_DIR, exist_ok=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Thiết bị huấn luyện: {device} | Encoders: {args.encoder_types}")

    training_log = {}
    for encoder_type in args.encoder_types:
        print(f"\n{'#' * 65}")
        print(f"# HUẤN LUYỆN MÔ HÌNH TIẾNG VIỆT: {encoder_type.upper()}")
        print(f"{'#' * 65}")
        fold_records = []
        for fold in range(K_FOLDS):
            print(f"\n=== Fold {fold + 1}/{K_FOLDS} [{encoder_type}] ===")
            rec = train_one_fold(fold, device, encoder_type)
            fold_records.append(rec)
        aucs = [r["test_macro_auc"] for r in fold_records]
        print(f"\n==> KẾT QUẢ 5-FOLD [{encoder_type.upper()}] (VI): Test Macro AUC = {np.mean(aucs):.4f} ± {np.std(aucs):.4f}")
        training_log[encoder_type] = fold_records

    with open(os.path.join(RESULTS_VI_DIR, "training_log_vi.json"), "w", encoding="utf-8") as f:
        json.dump(training_log, f, ensure_ascii=False, indent=2)
    print("\n=== HOÀN TẤT HUẤN LUYỆN TOÀN BỘ CÁC MÔ HÌNH TRÊN DỮ LIỆU TIẾNG VIỆT! ===")


if __name__ == "__main__":
    main()
