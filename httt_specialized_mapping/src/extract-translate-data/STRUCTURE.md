# 📂 Cấu trúc thư mục: extract-translate-data

> Pipeline trích xuất dữ liệu đề cương + CTDT → chuẩn hoá → dịch → **export data contract**
>
> M4/M5/M6 (ESCO linking, labeling, KG loader) đã chuyển sang repo `esco-skill-mapping`

---

## Tree View

```
extract-translate-data/
│
├── .env                                    # Biến môi trường (GEMINI_API_KEY...)
├── config.yaml                             # Cấu hình toàn cục — threshold, model, paths
├── requirements.txt                        # Python dependencies
├── README.md                               # Hướng dẫn chạy nhanh
├── thucthe_quanhe_pipeline.xlsx            # Bảng thực thể - quan hệ pipeline (tham khảo)
├── schema_llm_trich_xuat_ctdt (1) (2).json # Schema cho LLM trích xuất CTDT
├── schema_llm_trich_xuat_de_cuong (4).json # Schema cho LLM trích xuất đề cương
│
│
│ ═══════════════════════════════════════════
│  PIPELINE — M2 (extract) + M3 (normalize/translate/export)
│ ═══════════════════════════════════════════
│
├── pipeline/
│   ├── __init__.py
│   ├── schemas.py                          # Pydantic models (CHỈ extract/translate):
│   │                                       #   Luồng A: OcrQuality, SyllabusL1/L2, BaiHoc, Clo, MucTieu...
│   │                                       #   Luồng B: CtdtSchema, HocPhanCtdt, NhomHocPhan...
│   ├── orchestrator.py                     # Điều phối 2 luồng:
│   │                                       #   flow_syllabus(): M2→M3→export
│   │                                       #   flow_ctdt():     M2→M3→export
│   │
│   ├── m2/                                 # ══ M2: Extraction ══
│   │   ├── __init__.py
│   │   ├── m2a_syllabus_extraction.py      #   Luồng A: trích xuất đề cương từ markdown
│   │   ├── m2b_ctdt_extraction.py          #   Luồng B: trích xuất CTDT từ markdown
│   │   └── m2c_mhtml_extract.py            #   Bổ sung: trích xuất từ file MHTML
│   │
│   ├── m3/                                 # ══ M3: Normalize + Translate + Export ══
│   │   ├── __init__.py
│   │   ├── normalize.py                    #   Chuẩn hoá dữ liệu đề cương
│   │   ├── normalize_ctdt.py               #   Chuẩn hoá dữ liệu CTDT
│   │   ├── translate.py                    #   Dịch entity đề cương VI→EN
│   │   ├── translate_ctdt.py               #   Dịch entity CTDT VI→EN
│   │   ├── assemble.py                     #   Gộp nhiều L1 → canonical L2
│   │   └── export_for_skill_mapping.py     #   ★ MỚI — ghi data contract cho esco-skill-mapping
│   │
│   └── prompts/
│       ├── extract.txt                     #   Prompt trích xuất đề cương (M2)
│       └── translate.txt                   #   Prompt dịch (M3)
│
│
│ ═══════════════════════════════════════════
│  SHARED — utilities dùng chung
│ ═══════════════════════════════════════════
│
├── shared/
│   ├── __init__.py
│   ├── llm_client.py                       # Wrapper gọi Gemini API
│   ├── file_io.py                          # Đọc/ghi JSON, JSONL, CSV
│   └── logger.py                           # Structured logger → JSONL
│
│
│ ═══════════════════════════════════════════
│  SCRIPTS — entry points
│ ═══════════════════════════════════════════
│
├── scripts/
│   ├── run.py                              # ★ Entrypoint: --flow ctdt|syllabus|all
│   │                                       #   --module m2|m3 (chỉ 2 module)
│   └── check_setup.py                      # Kiểm tra env, dependencies
│
│
│ ═══════════════════════════════════════════
│  DATA — dữ liệu TRUNG GIAN nội bộ
│ ═══════════════════════════════════════════
│
├── data/
│   ├── 2_extracted_json/                   # ── Output M2 ──
│   │   ├── ctdt/
│   │   ├── hoc_phan/
│   │   └── hoc_phan_bo_sung/
│   │
│   ├── interim/                            # ── Dữ liệu trung gian (xoá được) ──
│   │
│   ├── normalized_entities/                # ── Output M3-normalize ──
│   │   ├── ctdt/
│   │   ├── hoc_phan/
│   │   └── hoc_phan_bo_sung/
│   │
│   ├── translated_entities/                # ── Output M3-translate ──
│   │   ├── en/
│   │   └── vi_en/
│   │
│   └── 8_canonical/                        # ── Output M3-assemble ──
│       ├── syllabus/
│       └── mhtml/
│
├── logs/                                   # Structured JSONL logs
├── scratch/                                # Scripts thử nghiệm
│
└── docs/
    ├── AGENT.md                            # ★ Nguyên tắc bắt buộc
    ├── CODING_STYLE.md
    ├── PIPELINE_BUILD_GUIDE.md
    ├── BUILD_TASKS_ANTIGRAVITY.md
    ├── BUILD_TASKS_UPDATED.md
    └── ENTITY_TRANSLATION_PIPELINE_DESIGN.md
```

---

## Data Flow (sau khi tách)

```
../../raw (Input)
        │
extract-translate-data                      esco-skill-mapping
═══════════════════════                     ══════════════════
        │
   ┌────▼────┐
   │ M2: Extract │
   └────┬────┘
        │
   ┌────▼────┐
   │ M3: Normalize │
   │    Translate   │
   │    Assemble    │
   │    Export ★    │──────▶  ../../contract/
   └─────────┘                     (DATA CONTRACT)
                                        │
                                   ┌────▼────┐
                                   │ Ingestion │  (load_course_entities.py)
                                   └────┬────┘
                                        │
                                   ┌────▼────┐
                                   │ M4: TEACHES_SKILL │
                                   └────┬────┘
                                        │
                                   ┌────▼────┐
                                   │ M5: SUPPORTS_SKILL │
                                   └────┬────┘
                                        │
                                   ⚠️ Human Review (../../review_queue/)
                                        │
                                   ┌────▼────┐
                                   │ M6: KG Loader │ → Neo4j (và xuất ../../final_kg_export/)
                                   └─────────┘
```
