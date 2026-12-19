# Recommendation Module

Module tạo gợi ý học phần theo trạng thái sinh viên, chương trình đào tạo, Knowledge Graph và phương pháp chấm điểm được chọn.

## Kiến trúc
- `state.py`: Đọc trạng thái sinh viên từ Markdown.
- `kg_client.py`: Nạp snapshot Knowledge Graph từ CSV.
- `candidates.py`: Lọc học phần ứng viên theo chương trình và quy tắc.
- `scorers/`: Các phương pháp chấm `gap`, `embed_cosine`, `sbert`.
- `rerank.py`: Xếp hạng, đóng gói học phần cùng tiên quyết và tạo kết quả.
- `pipeline.py`: Điều phối luồng xử lý từ trạng thái đến báo cáo.

## Chạy batch và lưu kết quả theo phiên bản

Mỗi lần chạy có thư mục riêng, không ghi đè kết quả trước đó:

```powershell
Set-Location D:\NCKH_2026\src\Recommendation_Modules
python -m recommendation_module.run_batch --method embed_cosine --version embed-cosine-v1
```

Mặc định, hồ sơ test được đọc từ `..\markdown_cases`, và kết quả có dạng:

```text
outputs/
  embed-cosine-v1/
    <run-id>/
      run_manifest.json
      <chuong-trinh>/<sinh-vien>/<nghe-nghiep>/
        full_report.json
        short_report.json
```

`--version` là nhãn phiên bản/biến thể do người chạy đặt; mặc định lấy giá trị `--method`.
`--run-id` cho phép đặt ID riêng, nếu bỏ trống thì ID được tạo tự động. Mỗi báo cáo
ghi `batch_run_id`, `algorithm_version` và `batch_method`. Manifest lưu cấu hình,
hash cấu hình và mã nguồn, phiên bản snapshot KG, số lượng thành công/thất bại,
thông tin môi trường và chi tiết lỗi để đối chiếu các lần chạy.

Ví dụ chỉ chạy hồ sơ đầu tiên:

```powershell
python -m recommendation_module.run_batch --method embed_cosine --version embed-cosine-v1 --limit 1
```

Để so sánh các biến thể, dùng nhãn khác nhau, ví dụ `--version gap-v1` và
`--version embed-cosine-v1`. Không dùng lại cùng `--version` và `--run-id`; runner
sẽ từ chối nếu thư mục lần chạy đã tồn tại.
