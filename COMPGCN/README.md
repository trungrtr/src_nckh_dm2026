# COMPGCN: Dự đoán liên kết trên đồ thị tri thức giáo dục

README này hướng dẫn kiến trúc, cài đặt/vận hành và chạy pipeline trên Windows PowerShell. Thư mục gốc dự án là:

```text
D:\NCKH_2026\src\COMPGCN
```

## 1. Mục tiêu

Dự án dự đoán các liên kết còn thiếu giữa học phần (`HocPhan`) và kỹ năng/kiến thức ESCO (`KyNangESCO`) trên đồ thị tri thức không đồng nhất. Bốn quan hệ được đánh giá:

- `TEACHES_SKILL`
- `TEACHES_KNOWLEDGE`
- `SUPPORTS_SKILL`
- `SUPPORTS_KNOWLEDGE`

Mô hình đề xuất kết hợp đặc trưng node, encoder CompGCN và decoder RotatE. Các baseline có thể chạy để so sánh là SBERT Zero-Shot, HeteroSAGE và R-GCN.

## 2. Kiến trúc

### 2.1. Dữ liệu đầu vào và đặc trưng

Đồ thị được tạo từ dữ liệu học phần, CLO, mục tiêu học phần, bài học, concept tag và kỹ năng ESCO. Các vector đặc trưng node được chuẩn bị ở các bước validate, clean và feature engineering. Đặc trưng văn bản dùng embedding đa ngôn ngữ SBERT; đặc trưng theo từng loại node được chiếu về cùng `hidden_dim=128` trước khi truyền qua GNN.

### 2.2. Encoder CompGCN

`CompGCNEncoder` trong `src_models/encoders/compgcn.py` thực hiện:

1. Chiếu đặc trưng đầu vào của từng loại node về 128 chiều.
2. Học embedding cho từng edge type, bao gồm cả quan hệ đảo chiều được tạo khi dựng đồ thị.
3. Truyền thông tin qua 2 lớp CompGCN theo cấu hình mặc định.
4. Kết hợp embedding ban đầu với embedding sau message passing bằng initial residual có hệ số `alpha` học được.

Phép hợp thành quan hệ trong code là phép trừ:

```text
message(u, r) = h_u - e_r
```

#### Vì sao dùng phép trừ?

Ở đây, `h_u` là vector biểu diễn node nguồn, còn `e_r` là vector biểu diễn quan hệ. Phép trừ tạo một message đã được “dịch chuyển” theo quan hệ: cùng một node nguồn có thể gửi message khác nhau qua các quan hệ khác nhau. Ví dụ, nếu một học phần có cả quan hệ `TEACHES_SKILL` và `SUPPORTS_SKILL`, hai relation embedding khác nhau làm thay đổi message trước khi tổng hợp.

Phép trừ được chọn trong triển khai này như một composition operator đơn giản, ít tốn tham số và tương thích với embedding cùng chiều. Tuy nhiên, phép cộng cũng có thể mã hóa quan hệ bằng vector offset; phép nhân theo từng chiều và circular correlation là các lựa chọn khác, với đặc tính biểu diễn và hành vi gradient khác nhau. Không có cơ sở để kết luận phép trừ luôn tốt hơn các lựa chọn đó chỉ từ kiến trúc.

Đây cũng là phép hợp thành ở **encoder**, không phải phép tính của RotatE ở **decoder**. RotatE dùng phép nhân phức `h * r` để mô hình hóa quan hệ như phép quay; hai thao tác có vai trò khác nhau trong pipeline.

Vì vậy, cách diễn đạt chính xác là: dự án dùng phép trừ như một lựa chọn thiết kế của CompGCN đang triển khai, chứ không phải vì phép trừ là lựa chọn duy nhất hoặc đã được chứng minh tối ưu. Muốn khẳng định nó phù hợp hơn phép cộng, phép nhân hay circular correlation với dữ liệu này, cần chạy ablation: giữ nguyên dữ liệu chia fold, seed, decoder và cấu hình huấn luyện, chỉ thay composition operator rồi so sánh trung bình và độ lệch chuẩn các metric.

Các message dùng chung phép biến đổi tuyến tính và được tổng hợp trung bình theo node đích. Lớp cũng có nhánh self-loop; dropout mặc định là `0.3`. Đây là mô tả theo phần triển khai hiện tại, không phải công thức CompGCN tổng quát cho mọi biến thể.

Để so sánh lựa chọn composition operator một cách có kiểm soát, encoder hỗ trợ `subtraction`, `addition`, `multiplication` và `circular_correlation`. Mặc định vẫn là `subtraction` để tương thích với mô hình/checkpoint cũ.

### 2.3. Decoder RotatE

`RotatEDecoder` trong `src_models/decoders/rotate.py` chia embedding nguồn/đích thành phần thực và phần ảo. Nửa đầu embedding quan hệ được dùng làm góc quay; sau đó tính:

```text
score(h, r, t) = gamma - ||h * r - t||_1
```

`gamma` khởi tạo bằng `9.0`. Điểm cao hơn biểu thị bộ ba phù hợp hơn theo mô hình. Với encoder CompGCN, embedding quan hệ cho decoder được lấy từ embedding quan hệ đã học trong encoder.

### 2.4. Huấn luyện và đánh giá

- Chia 5 fold; mỗi fold lưu thành `fold_0.pt` đến `fold_4.pt`.
- Negative sampling hiện được cấu hình tỷ lệ 1:3 cho train và 1:5 cho test.
- Cấu hình train mặc định: 128 chiều, 2 lớp, Adam learning rate `0.001`, weight decay `1e-4`, tối đa 300 epoch và patience 50.
- Seed ứng viên được khai báo trong `scripts/step6_train.py`: `[42, 123, 456, 789, 2026]`. Quy trình dùng seed đầu tiên vượt kiểm tra early-kill tại epoch 25 (loss phải dưới `0.68`).
- Chỉ số đánh giá gồm AUC-ROC, AUC-PR, MRR và Hits@1/3/10.

**Lưu ý khi dùng kết quả cho báo cáo khoa học:** code train hiện theo dõi AUC trên test fold để lưu checkpoint tốt nhất và early stopping. Vì vậy, test fold đang tham gia vào lựa chọn checkpoint; kết quả có thể lạc quan hơn một đánh giá độc lập hoàn toàn. Muốn ước lượng tổng quát hóa không thiên lệch, nên dành validation riêng để chọn checkpoint và chỉ đánh giá test một lần sau cùng.

## 3. Môi trường

Dự án hiện có virtual environment tại `venv`. Mở PowerShell terminal trong VS Code (`Terminal > New Terminal`) rồi chạy:

```powershell
Set-Location "D:\NCKH_2026\src\COMPGCN\scripts"
.\..\venv\Scripts\Activate.ps1
python --version
```

Khi môi trường được kích hoạt, PowerShell thường hiển thị tiền tố `(venv)` ở đầu prompt. Có thể xác nhận Python đang dùng bằng:

```powershell
python -c "import sys; print(sys.executable)"
```

Nếu PowerShell chặn chạy file activate, chỉ mở quyền cho terminal hiện tại rồi kích hoạt lại:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\..\venv\Scripts\Activate.ps1
```

Không cần quyền Administrator cho lệnh trên. Khi hoàn tất, có thể thoát virtual environment bằng:

```powershell
deactivate
```

> **Quan trọng:** các script trong `scripts` sử dụng đường dẫn tương đối như `../dataset` và `../data_processed`. Vì vậy hãy chạy chúng khi thư mục làm việc hiện tại là `D:\NCKH_2026\src\COMPGCN\scripts`, như các lệnh bên dưới.

## 4. Chạy full pipeline chỉ với CompGCN

Block sau chuẩn bị dữ liệu từ `dataset`, dựng graph, chia fold, train CompGCN, đánh giá và chạy case study. Mỗi bước dừng ngay nếu có lỗi:

```powershell
$ErrorActionPreference = "Stop"
Set-Location "D:\NCKH_2026\src\COMPGCN\scripts"

# Chỉ cần chạy dòng này nếu PowerShell báo execution policy chặn Activate.ps1
# Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\..\venv\Scripts\Activate.ps1

python .\step1_validate.py ..\dataset
if ($LASTEXITCODE -ne 0) { throw "step1_validate.py thất bại" }

python .\step2_clean.py
if ($LASTEXITCODE -ne 0) { throw "step2_clean.py thất bại" }

python .\step3_feature_eng.py
if ($LASTEXITCODE -ne 0) { throw "step3_feature_eng.py thất bại" }

python .\step4_build_graph.py
if ($LASTEXITCODE -ne 0) { throw "step4_build_graph.py thất bại" }

python .\step5_data_split.py
if ($LASTEXITCODE -ne 0) { throw "step5_data_split.py thất bại" }

python .\step6_train.py --encoder_types compgcn
if ($LASTEXITCODE -ne 0) { throw "step6_train.py thất bại" }

python .\step7_evaluate.py --encoder_types compgcn
if ($LASTEXITCODE -ne 0) { throw "step7_evaluate.py thất bại" }

python .\step8_case_study.py
if ($LASTEXITCODE -ne 0) { throw "step8_case_study.py thất bại" }

Write-Host "Full pipeline hoàn tất."
```

Các bước 1–5 ghi đè/tạo lại dữ liệu xử lý và các fold trong `data_processed`. Nếu chỉ cần huấn luyện lại trên các fold đã có, không chạy lại các bước chuẩn bị dữ liệu.

## 5. Chỉ train CompGCN

Điều kiện: đã có các file `data_processed\05_splits\fold_0.pt` đến `fold_4.pt`.

```powershell
Set-Location "D:\NCKH_2026\src\COMPGCN\scripts"
.\..\venv\Scripts\Activate.ps1
python .\step6_train.py --encoder_types compgcn
```

Có thể chỉ định số lớp encoder, ví dụ 3 lớp:

```powershell
python .\step6_train.py --encoder_types compgcn --num_layers 3
```

Checkpoint mặc định được lưu trong `checkpoints\compgcn\best_model_fold_0.pt` đến `best_model_fold_4.pt`. Với số lớp khác 2, thư mục checkpoint có hậu tố số lớp, ví dụ `checkpoints\compgcn_3_layers`.

## 6. Chạy đánh giá và xem kết quả

Đánh giá CompGCN cần các fold và checkpoint tương ứng đã tồn tại:

```powershell
Set-Location "D:\NCKH_2026\src\COMPGCN\scripts"
.\..\venv\Scripts\Activate.ps1
python .\step7_evaluate.py --encoder_types compgcn
```

Kết quả được in ra terminal và ghi vào `evaluate_output.txt` ở thư mục gốc dự án. Lệnh xem 200 dòng cuối:

```powershell
Get-Content ..\evaluate_output.txt -Tail 200
```

Muốn train/evaluate cả ba encoder để so sánh:

```powershell
python .\step6_train.py --encoder_types hetero_sage compgcn rgcn
python .\step7_evaluate.py --encoder_types hetero_sage compgcn rgcn
```

## 7. So sánh các phép hợp thành (ablation)

Sau khi đã tạo dữ liệu 5-fold ở bước 5, chạy block sau để train và đánh giá lần lượt bốn operator trên cùng các fold và cùng seed:

```powershell
Set-Location "D:\NCKH_2026\src\COMPGCN\scripts"
py -3.11 .\step6b_composition_ablation.py
```

Trong môi trường đã kiểm tra trên máy này, `venv` riêng của project chưa có PyTorch/PyG; Python 3.11 hệ thống có các thư viện này và nhận CUDA. Vì vậy lệnh ablation dùng `py -3.11`, không activate `venv`. Nếu môi trường Python 3.11 của bạn khác, hãy cài dependencies cần thiết vào môi trường đó trước. Mặc định thí nghiệm dùng 5 fold, seed `42`, 2 lớp, tối đa 300 epoch và patience 50. Kết quả sinh ra tại:

- `results\composition_ablation_report.md`: bảng so sánh và kết luận theo macro AUC-PR.
- `results\composition_ablation_metrics.csv`: số liệu từng fold và từng quan hệ.
- `checkpoints\composition_ablation\<operator>\`: checkpoint riêng cho từng operator/fold, không ghi đè checkpoint CompGCN đang dùng.

Để chạy kiểm tra nhanh trên một fold và một epoch (không dùng kết quả này để kết luận operator tốt nhất):

```powershell
py -3.11 .\step6b_composition_ablation.py --folds 1 --max_epochs 1 --patience 1
```

**Lưu ý về tính công bằng:** script giữ nguyên decoder RotatE, cấu hình, seed và các fold; chỉ thay composition operator. Do dữ liệu fold hiện chưa có validation riêng, script dùng test macro AUC-ROC để chọn epoch tốt nhất, tương tự quy trình train hiện tại. Báo cáo sẽ ghi rõ hạn chế này; kết quả phù hợp để so sánh thăm dò trong cùng protocol, chưa thay thế đánh giá test độc lập.

## 8. Tệp và thư mục đầu ra chính

| Đường dẫn tương đối từ thư mục gốc | Nội dung |
|---|---|
| `data_processed\01_validated` | Dữ liệu sau kiểm tra |
| `data_processed\02_cleaned` | Dữ liệu đã làm sạch và mapping |
| `data_processed\03_features` | Đặc trưng node |
| `data_processed\04_graph\hetero_graph.pt` | Đồ thị không đồng nhất |
| `data_processed\05_splits\fold_*.pt` | Dữ liệu 5 fold |
| `checkpoints\compgcn` | Checkpoint CompGCN theo fold |
| `runs\compgcn` | TensorBoard logs |
| `evaluate_output.txt` | Báo cáo đánh giá gần nhất |

## 9. Khắc phục sự cố thường gặp

- **Không tìm thấy dataset hoặc output path:** kiểm tra terminal đang ở thư mục `scripts`; chạy `Get-Location`.
- **Không tìm thấy module Python:** xác nhận đã activate đúng môi trường bằng `python -c "import sys; print(sys.executable)"`.
- **Không tìm thấy fold khi train/evaluate:** chạy lần lượt bước dựng graph và chia dữ liệu (step 4 và step 5), hoặc full pipeline.
- **Không tìm thấy checkpoint khi evaluate:** train đúng encoder và cùng `--num_layers` trước đó. Số lớp phải khớp giữa train và evaluate.
- **Chạy chậm:** train chạy tối đa 300 epoch cho mỗi fold và có thể dùng CUDA nếu PyTorch trong môi trường nhận diện GPU. Log đầu chương trình hiển thị thiết bị đang dùng.

## 10. Tài liệu liên quan

- [architecture.md](./architecture.md): mô tả phương pháp và kiến trúc hiện có.
- [COMPGCN_Detailed_Report.md](./COMPGCN_Detailed_Report.md): báo cáo chi tiết.
- [COMPGCN_Evaluation_Section.md](./COMPGCN_Evaluation_Section.md): phần đánh giá thực nghiệm.
- [scripts/step6_train.py](./scripts/step6_train.py): quy trình huấn luyện.
- [scripts/step7_evaluate.py](./scripts/step7_evaluate.py): quy trình đánh giá.
