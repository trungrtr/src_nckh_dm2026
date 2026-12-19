# NCKH 2026 — Data Pipeline
## Xây dựng đồ thị tri thức học phần – kỹ năng nghề nghiệp

Đây là phần **tạo dữ liệu** (data pipeline), mục tiêu duy nhất: từ PDF đề cương
scan + CTDT structured, sinh ra bộ CSV node/edge sạch để nạp vào Neo4j KG.
Không phải sản phẩm phục vụ người dùng cuối — mọi thiết kế ưu tiên
**có thể audit / truy vết**, không ưu tiên performance hay UI.

Đọc `AGENT.md` trước khi code bất kỳ module nào — file đó chứa toàn bộ
nguyên tắc bắt buộc (flag OCR, chống LLM bịa skill, xử lý supports-skill...)
đã được thống nhất và không được tự ý đổi khi triển khai.

## Chạy nhanh

```bash
pip install -r requirements.txt
cp .env.example .env   # điền GEMINI_API_KEY, NEO4J_URI...
# đặt esco_data/skills_en.csv, occupations_en.csv, skill_occupation_relations.csv

python scripts/run.py --flow ctdt          # Luồng B trước (tạo node HocPhan)
python scripts/run.py --flow syllabus      # Luồng A (enrich bằng skill edges)
# review thủ công processed/skill_matches/ (xem AGENT.md phần M5)
python scripts/run.py --module m6          # nạp KG
```

## Cấu trúc

```
nckh_pipeline/
├── AGENT.md              # nguyên tắc bắt buộc — đọc trước khi code
├── config.yaml            # threshold, model, path — không hardcode trong code
├── data/                  # raw → interim (xóa được) → processed (đầu vào KG)
├── esco_data/              # ESCO reference, tĩnh
├── pipeline/               # 6 module + prompts + cypher
├── shared/                 # llm_client, file_io, logger dùng chung
└── scripts/run.py          # entrypoint duy nhất
```
