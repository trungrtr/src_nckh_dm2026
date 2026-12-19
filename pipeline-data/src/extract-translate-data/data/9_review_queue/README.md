# Review queue

Các trường cần người kiểm tra trước khi đi tiếp.

- `translation/`: bản dịch có lỗi, thiếu hoặc confidence thấp.
- `supplement/`: mục tiêu/CLO do `reference_copied` hoặc `llm_inferred`.

Mỗi item cần có `entity_id`, `ma_hoc_phan`, `source_file`, `field_name`,
`current_value`, `review_status`, `reviewer`, `reviewed_at` và `evidence`.
