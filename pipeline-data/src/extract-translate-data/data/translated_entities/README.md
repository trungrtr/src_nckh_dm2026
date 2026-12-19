# Translated entities

Bản dịch được tạo từ từng thực thể trong `data/normalized_entities/`.

- `vi_en/`: bản ghi song ngữ, giữ cả nội dung tiếng Việt gốc.
- `en/`: nội dung tiếng Anh dùng cho các bước downstream.

Không dịch các mã: `ma_hoc_phan`, `entity_id`, mã CLO, mã PI, số liệu và khóa JSON.
Mỗi bản dịch cần giữ `source_hash`, `translation_model`, `translation_status`
va `translation_provenance`.
