# Chạy R-GCN với Test_Data (học phần / ESCO)

Mặc định của `run-train.ps1` đã đổi sang `data/Test_Data` và
`settings/gcn_test_data.exp`. Toàn bộ dữ liệu cũ đã được xóa khỏi `data/`.
Thư mục này chỉ chứa dữ liệu gốc từ ZIP tại `data/Test_Data/final_kg_export/`.
Khi chạy, CSV được chuyển đổi tự động vào `.runtime/datasets/Test_Data/`.
Các lệnh dưới đây chạy từ thư mục `RelationPrediction`.

## Chạy

```powershell
# Đọc CSV trong data/Test_Data, tự chuyển đổi rồi chạy 100 bước và đánh giá.
powershell -NoProfile -ExecutionPolicy Bypass -File .\run-train.ps1

# Nhận trực tiếp ZIP: chuyển đổi rồi huấn luyện.
powershell -NoProfile -ExecutionPolicy Bypass -File .\run-train.ps1 -Dataset 'D:\NCKH_2026\Test_Data.zip'

# Chỉ chuyển dữ liệu, không huấn luyện (cũng nhận thư mục chứa CSV).
.\.runtime\python\python.exe code/prepare_data.py --source data/Test_Data --output .runtime/datasets/Test_Data

# Chạy thử 3 bước và đánh giá, lưu ở thư mục riêng.
powershell -NoProfile -ExecutionPolicy Bypass -File .\run-train.ps1 -Settings settings/gcn_test_data_smoke.exp

```

Lượt chạy lặp lại cùng cấu hình sẽ ghi đè các checkpoint/metrics cùng tên.
Đổi `ExperimentName` nếu cần giữ nhiều thí nghiệm. Khi nạp một ZIP khác,
dùng `-PreparedDataset .runtime/datasets/TenKhac` để lưu dữ liệu chuyển đổi riêng.

## Dữ liệu được xử lý thế nào?

- Nhận 6 bảng: `HocPhan`, `Bai`, `CLO`, `MucTieuHocPhan`, `ConceptTag`,
  `KyNangESCO`, cùng 9 bảng `rel_*.csv` có trong ZIP này.
- Đọc UTF-8/BOM, dấu phẩy và xuống dòng trong trường CSV bằng bộ đọc CSV.
  Không thực thi nội dung tài liệu trong ZIP; không giải nén đường dẫn ZIP.
- Mã nút gồm loại và ID đã mã hóa URL: `Bai:BM6001_L1` và `CLO:BM6001_L1`
  là hai thực thể khác nhau. `entities.json` lưu ID gốc và thuộc tính để tra cứu.
- Một ID lặp trong cùng bảng là một nút; giữ tất cả bản ghi thuộc tính trong
  `records`. Dữ liệu CLO hiện có 190 dòng nhưng 187 ID phân biệt.
- Liên kết trùng `(head, relation, tail)` được gộp, các thuộc tính của từng dòng
  nguồn vẫn có trong `relations_metadata.jsonl`.
- Quan hệ có loại đầu/cuối rõ ràng được kiểm tra theo schema. Với quan hệ đa
  loại như `EVIDENCE_FOR`, ID phải xác định được duy nhất một loại nút. ID thiếu,
  mơ hồ, bảng chưa hỗ trợ hoặc sai loại quan hệ gây lỗi rõ ràng, không tự đoán.
- Không tạo cạnh từ mô tả hay cột điểm số. Văn bản, confidence, retrieval score,
  role và pipeline_source chỉ là metadata; chưa được dùng làm đặc trưng/trọng số.

## Chia tập và giới hạn đánh giá

Chia ngẫu nhiên với seed 42, mục tiêu 80% train / 10% valid / 10% test.
Giữ mọi quan hệ giữa cùng một cặp thực thể (cả hai chiều) trong cùng một tập,
tránh để hai quan hệ TEACHES/SUPPORTS của cùng cặp rơi vào hai tập khác nhau.
Mọi thực thể có cạnh và mọi loại quan hệ đều xuất hiện trong train.
Các nút chỉ có một cạnh vì vậy giữ cạnh đó trong train; tỷ lệ thực tế có thể
lệch mục tiêu đối với bộ dữ liệu khác.

Bộ ZIP hiện tại có:

| Thành phần | Số lượng |
|---|---:|
| Thực thể | 3.943 |
| Thực thể có cạnh | 3.717 |
| Thực thể không có cạnh | 226 |
| Loại quan hệ | 9 |
| Dòng quan hệ đầu vào | 20.719 |
| Liên kết phân biệt | 19.863 |
| Train | 15.891 |
| Valid | 1.986 |
| Test | 1.986 |

`HAS_LESSON`, `HAS_CLO`, `HAS_OBJECTIVE` nằm hoàn toàn trong train vì các nút
đích chỉ có một cạnh. MRR/Hits của valid/test không đánh giá ba loại quan hệ này.
`EVIDENCE_FOR` chiếm phần lớn liên kết nên chi phối chỉ số tổng hợp.
Đây là đánh giá điền cạnh thiếu giữa các thực thể đã biết, không phải đánh giá
môn học/kỹ năng hoàn toàn mới. Xếp hạng dùng mọi thực thể làm ứng viên, chưa lọc
theo loại nút. Các nút không có cạnh được giữ trong từ điển nhưng không có ngữ
cảnh đồ thị. Dữ liệu chứa liên kết sinh từ pipeline AI; đánh giá đo khả năng
khôi phục các liên kết đó, không thay cho xác nhận chuyên môn.

## Cấu hình và kết quả

Mô hình vẫn là R-GCN 2 lớp với bộ giải mã DistMult. Cấu hình mới dùng chiều 50,
10 khối, graph batch 512 cạnh, 5 mẫu âm/mẫu dương, 2 luồng CPU và tối đa 100
bước. Batch đánh giá 64 truy vấn giúp hạn chế RAM. 100 bước là lượt kiểm tra
pipeline, chưa phải kết quả đã tối ưu cho bài toán chuyên môn.

- `data/Test_Data/final_kg_export/`: các file CSV và tài liệu gốc từ ZIP.
- `.runtime/datasets/Test_Data/import_report.json`: thống kê, chính sách chia tập, SHA256.
- `.runtime/datasets/Test_Data/{train,valid,test}.txt`: các bộ ba dùng cho mô hình.
- `.runtime/datasets/Test_Data/{entities,relations}.dict`: từ điển ánh xạ số nguyên.
- `.runtime/datasets/Test_Data/entities.json`: loại, ID gốc và các thuộc tính từng nút.
- `.runtime/datasets/Test_Data/relations_metadata.jsonl`: các thuộc tính quan hệ gốc.
- `models/TestData/model-*.{index,meta,data-00000-of-00001}`: checkpoint.
- `models/TestData/model.metrics.json`: MRR, H@1, H@3, H@10 dạng Raw/Filtered
  của toàn bộ valid và test, đường dẫn checkpoint được đánh giá.
- `logs/test_data_replaced.out.log`, `logs/test_data_replaced.err.log`: log của lượt kiểm tra sau khi thay dữ liệu.
  Lệnh PowerShell thông thường in log ra terminal, không tự ghi hai file này.

Chỉ validation được dùng khi dừng sớm; test chạy sau huấn luyện. Metrics cuối
lượt ứng với trọng số cuối, không tự chọn lại checkpoint tốt nhất. Đồ thị
truyền thông tin chỉ gồm cạnh train; valid/test chỉ dùng để đánh giá và lọc
những đáp án đúng đã biết trong phép đo Filtered. Chưa có giao diện hoặc file
xuất top-k gợi ý học phần/kỹ năng.

## Kiểm tra bộ chuyển đổi

```powershell
.\.runtime\python\python.exe -m unittest discover -s code/tests -v
```

Kiểm tra tách ID trùng giữa các loại nút, giữ metadata Unicode, gộp cạnh trùng,
không trùng cặp giữa các tập, độ phủ train, tính tái lập ZIP/thư mục, báo lỗi
đầu mút không hợp lệ và bảo vệ dữ liệu không do bộ chuyển đổi tạo ra.
