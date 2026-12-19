# ⚠️ DO NOT RUN — Reference Only

Thư mục này chứa bản sao nguyên vẹn của repo R-GCN (TensorFlow 1.x) để **tham chiếu công thức và kiến trúc**.

## Không dùng để chạy trực tiếp trong pipeline này

- Code gốc yêu cầu **TensorFlow 1.x** — KHÔNG được cài vào venv/env của COMPGCN.
- Dependencies liệt kê trong `requirements-windows.txt` là cho repo gốc, **KHÔNG** áp dụng ở đây.

## Bản implement tương đương

Xem **[src_models/encoders/rgcn.py](../../src_models/encoders/rgcn.py)** cho bản R-GCN reimplemented bằng **PyTorch + PyG (`RGCNConv`)**, tương thích hoàn toàn với pipeline COMPGCN hiện tại.

## Tài liệu tham chiếu chính

- `architecture_report.md` — Phân tích chi tiết kiến trúc R-GCN gốc
- `code/encoders/message_gcns/gcn_basis.py` — Implement basis decomposition gốc (TF1.x)
