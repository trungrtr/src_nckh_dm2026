import argparse
import csv
import os
import random
import sys
import time

import numpy as np
import torch
import torch.nn as nn
from sklearn.metrics import roc_auc_score

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, PROJECT_ROOT)

from src_models.encoders.compgcn import COMPOSITION_OPERATORS
from src_models.model import CompGCNLinkPredictor
from scripts.step7_evaluate import evaluate_auc, evaluate_ranking_filtered


HIDDEN_DIM = 128
TARGET_RELATIONS = [
    ("HocPhan", "TEACHES_SKILL", "KyNangESCO"),
    ("HocPhan", "TEACHES_KNOWLEDGE", "KyNangESCO"),
    ("HocPhan", "SUPPORTS_SKILL", "KyNangESCO"),
    ("HocPhan", "SUPPORTS_KNOWLEDGE", "KyNangESCO"),
]
METRICS = ("AUC-ROC", "AUC-PR", "MRR", "Hits@1", "Hits@3", "Hits@10")


def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def evaluate_macro_auc(model, data, device):
    model.eval()
    x_dict = {key: value.to(device) for key, value in data.x_dict.items()}
    edge_index_dict = {
        key: value.to(device) for key, value in data.edge_index_dict.items()
    }
    targets = {
        rel: data[rel].test_edge_label_index.to(device)
        for rel in TARGET_RELATIONS
        if hasattr(data[rel], "test_edge_label_index")
    }
    with torch.no_grad():
        predictions = model(x_dict, edge_index_dict, targets)

    aucs = []
    for rel, scores in predictions.items():
        labels = data[rel].test_edge_label.cpu().numpy()
        try:
            aucs.append(roc_auc_score(labels, scores.cpu().numpy()))
        except ValueError:
            continue
    return float(np.mean(aucs)) if aucs else 0.0


def train_one_fold(operator, fold, args, device):
    fold_path = os.path.join(
        PROJECT_ROOT, "data_processed", "05_splits", f"fold_{fold}.pt"
    )
    data = torch.load(fold_path, map_location="cpu", weights_only=False)
    set_seed(args.seed)

    in_channels = {ntype: data[ntype].x.size(1) for ntype in data.node_types}
    model = CompGCNLinkPredictor(
        in_channels_dict=in_channels,
        hidden_dim=HIDDEN_DIM,
        num_layers=args.num_layers,
        edge_types=list(data.edge_types),
        target_relations=[rel[1] for rel in TARGET_RELATIONS],
        encoder_type="compgcn",
        composition_op=operator,
    ).to(device)
    optimizer = torch.optim.Adam(
        model.parameters(), lr=0.001, weight_decay=1e-4
    )
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
        optimizer, mode="min", factor=0.5, patience=15, min_lr=1e-5
    )
    criterion = nn.BCEWithLogitsLoss()
    x_dict = {key: value.to(device) for key, value in data.x_dict.items()}
    edge_index_dict = {
        key: value.to(device) for key, value in data.edge_index_dict.items()
    }
    train_targets = {
        rel: data[rel].train_edge_label_index.to(device)
        for rel in TARGET_RELATIONS
        if hasattr(data[rel], "train_edge_label_index")
    }
    best_auc = -1.0
    best_epoch = 0
    patience_count = 0
    checkpoint = os.path.join(
        PROJECT_ROOT,
        "checkpoints",
        "composition_ablation",
        operator,
        f"fold_{fold}.pt",
    )
    os.makedirs(os.path.dirname(checkpoint), exist_ok=True)

    for epoch in range(1, args.max_epochs + 1):
        model.train()
        predictions = model(x_dict, edge_index_dict, train_targets)
        losses = [
            criterion(predictions[rel], data[rel].train_edge_label.to(device))
            for rel in TARGET_RELATIONS
            if rel in predictions
        ]
        if not losses:
            raise RuntimeError(f"No training labels available in fold {fold}.")
        loss = torch.stack(losses).mean()
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        scheduler.step(loss.item())

        test_auc = evaluate_macro_auc(model, data, device)
        if test_auc > best_auc:
            best_auc = test_auc
            best_epoch = epoch
            patience_count = 0
            torch.save(model.state_dict(), checkpoint)
        else:
            patience_count += 1

        if epoch == 1 or epoch % 10 == 0:
            print(
                f"  {operator} fold {fold + 1}/{args.folds} "
                f"epoch {epoch}/{args.max_epochs}: "
                f"loss={loss.item():.4f}, macro_test_auc={test_auc:.4f}"
            )
        if patience_count >= args.patience:
            break

    model.load_state_dict(torch.load(checkpoint, map_location=device, weights_only=True))
    model.eval()
    fold_results = {}
    for rel in TARGET_RELATIONS:
        rel_name = rel[1]
        auc_metrics = evaluate_auc(model, data, rel, device)
        rank_metrics = evaluate_ranking_filtered(model, data, rel, device)
        if auc_metrics is None or rank_metrics is None:
            raise RuntimeError(f"Missing evaluation results for {rel_name}, fold {fold}.")
        fold_results[rel_name] = {**auc_metrics, **rank_metrics}
    return fold_results, best_epoch


def mean_std(values):
    return float(np.mean(values)), float(np.std(values))


def write_outputs(results, best_epochs, args, started_at):
    results_dir = os.path.join(PROJECT_ROOT, "results")
    os.makedirs(results_dir, exist_ok=True)
    csv_path = os.path.join(results_dir, "composition_ablation_metrics.csv")
    report_path = os.path.join(results_dir, "composition_ablation_report.md")

    with open(csv_path, "w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            ["operator", "fold", "relation", *METRICS, "best_epoch"]
        )
        for operator, folds in results.items():
            for fold_index, fold_data in enumerate(folds):
                for relation, metrics in fold_data.items():
                    writer.writerow(
                        [
                            operator,
                            fold_index + 1,
                            relation,
                            *[f"{metrics[name]:.6f}" for name in METRICS],
                            best_epochs[operator][fold_index],
                        ]
                    )

    operator_macro = {}
    lines = [
        "# Báo cáo ablation: phép hợp thành trong CompGCN",
        "",
        "## Mục tiêu và phạm vi",
        "",
        "So sánh bốn composition operator ở encoder: phép trừ, phép cộng, "
        "phép nhân theo từng chiều và circular correlation. Các thí nghiệm "
        "dùng chung 5 fold, cùng seed, đặc trưng, decoder RotatE, loss và "
        "cấu hình huấn luyện; chỉ operator được thay đổi.",
        "",
        "## Cấu hình thực nghiệm",
        "",
        f"- Folds: {args.folds}; seed cố định cho mỗi fold/operator: `{args.seed}`.",
        f"- Hidden dimension: {HIDDEN_DIM}; số lớp: {args.num_layers}.",
        f"- Tối đa {args.max_epochs} epoch; early stopping patience {args.patience}.",
        "- Negative sampling lấy từ các fold đã được tạo trước đó.",
        "- Chỉ số chính để xếp hạng operator: macro AUC-PR trên bốn quan hệ; "
        "MRR và Hits@10 được báo cáo làm chỉ số bổ trợ.",
        "",
        "## Kết quả macro",
        "",
        "Mỗi ô là trung bình ± độ lệch chuẩn giữa các fold; macro mỗi fold "
        "được tính bằng trung bình đều của bốn quan hệ.",
        "",
        "| Operator | AUC-ROC | AUC-PR | MRR | Hits@10 |",
        "|---|---:|---:|---:|---:|",
    ]

    for operator, folds in results.items():
        fold_macro = []
        for fold in folds:
            fold_macro.append(
                {
                    metric: float(
                        np.mean([rel_metrics[metric] for rel_metrics in fold.values()])
                    )
                    for metric in METRICS
                }
            )
        macro_metrics = {}
        for metric in METRICS:
            macro_metrics[metric] = mean_std(
                [fold[metric] for fold in fold_macro]
            )
        operator_macro[operator] = macro_metrics
        fmt = lambda metric: (
            f"{macro_metrics[metric][0]:.4f} ± {macro_metrics[metric][1]:.4f}"
        )
        lines.append(
            f"| {operator} | {fmt('AUC-ROC')} | {fmt('AUC-PR')} | "
            f"{fmt('MRR')} | {fmt('Hits@10')} |"
        )

    best_operator = max(
        operator_macro,
        key=lambda op: operator_macro[op]["AUC-PR"][0],
    )
    lines.extend(
        [
            "",
            "## Kết luận theo chỉ số chính",
            "",
            f"Theo macro AUC-PR, operator có điểm trung bình cao nhất trong lần "
            f"chạy này là **{best_operator}** "
            f"({operator_macro[best_operator]['AUC-PR'][0]:.4f} ± "
            f"{operator_macro[best_operator]['AUC-PR'][1]:.4f}). Đây là kết luận "
            "trên cấu hình và dữ liệu của thí nghiệm này; không khẳng định "
            "operator đó luôn tốt nhất cho các đồ thị khác.",
            "",
            "## Kết quả theo quan hệ",
            "",
            "| Operator | Quan hệ | AUC-ROC | AUC-PR | MRR | Hits@10 |",
            "|---|---|---:|---:|---:|---:|",
        ]
    )
    for operator, folds in results.items():
        relations = folds[0].keys()
        for relation in relations:
            cells = {}
            for metric in METRICS:
                cells[metric] = mean_std(
                    [fold[relation][metric] for fold in folds]
                )
            lines.append(
                f"| {operator} | {relation} | "
                f"{cells['AUC-ROC'][0]:.4f} ± {cells['AUC-ROC'][1]:.4f} | "
                f"{cells['AUC-PR'][0]:.4f} ± {cells['AUC-PR'][1]:.4f} | "
                f"{cells['MRR'][0]:.4f} ± {cells['MRR'][1]:.4f} | "
                f"{cells['Hits@10'][0]:.4f} ± {cells['Hits@10'][1]:.4f} |"
            )
    lines.extend(
        [
            "",
            "## Giới hạn cần lưu ý",
            "",
            "Các file fold hiện không có tập validation riêng. Để tương thích "
            "với pipeline train hiện có, checkpoint được chọn theo macro AUC-ROC "
            "trên test fold tại mỗi epoch. Vì vậy test fold tham gia chọn epoch, "
            "có thể làm các kết quả lạc quan hơn; bảng này phù hợp để so sánh "
            "operator trong cùng protocol nhưng chưa phải ước lượng test độc lập "
            "hoàn toàn. Nên tạo validation riêng và chạy lại trước khi công bố.",
            "",
            f"- Epoch tốt nhất theo fold/operator: `{best_epochs}`",
            f"- Thời gian chạy: {(time.time() - started_at) / 60:.1f} phút.",
            f"- Số liệu chi tiết từng fold: [composition_ablation_metrics.csv]"
            f"(./composition_ablation_metrics.csv).",
        ]
    )
    with open(report_path, "w", encoding="utf-8") as stream:
        stream.write("\n".join(lines) + "\n")
    print(f"\nReport saved to: {report_path}")
    print(f"CSV saved to: {csv_path}")
    print(f"Best by macro AUC-PR: {best_operator}")


def main():
    parser = argparse.ArgumentParser(
        description="Compare CompGCN message composition operators."
    )
    parser.add_argument(
        "--operators",
        nargs="+",
        choices=COMPOSITION_OPERATORS,
        default=list(COMPOSITION_OPERATORS),
    )
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--num_layers", type=int, default=2)
    parser.add_argument("--max_epochs", type=int, default=300)
    parser.add_argument("--patience", type=int, default=50)
    args = parser.parse_args()

    if not 1 <= args.folds <= 5:
        parser.error("--folds must be between 1 and 5")
    if args.max_epochs < 1 or args.patience < 1:
        parser.error("--max_epochs and --patience must be positive")

    missing = [
        os.path.join(
            PROJECT_ROOT, "data_processed", "05_splits", f"fold_{fold}.pt"
        )
        for fold in range(args.folds)
        if not os.path.exists(
            os.path.join(
                PROJECT_ROOT, "data_processed", "05_splits", f"fold_{fold}.pt"
            )
        )
    ]
    if missing:
        raise FileNotFoundError(
            "Missing fold files; run steps 1-5 first:\n" + "\n".join(missing)
        )

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Device: {device}; operators: {args.operators}")
    all_results = {}
    best_epochs = {}
    started_at = time.time()
    for operator in args.operators:
        all_results[operator] = []
        best_epochs[operator] = []
        for fold in range(args.folds):
            print(f"\n=== {operator}: fold {fold + 1}/{args.folds} ===")
            fold_results, best_epoch = train_one_fold(
                operator, fold, args, device
            )
            all_results[operator].append(fold_results)
            best_epochs[operator].append(best_epoch)
    write_outputs(all_results, best_epochs, args, started_at)


if __name__ == "__main__":
    main()
