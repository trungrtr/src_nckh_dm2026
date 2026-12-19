# Bản Đồ Các Bảng và Thuộc Tính (Knowledge Graph Schema)

Dưới đây là danh sách các bảng (Nodes) và các quan hệ (Relationships) cùng với các thuộc tính tương ứng được trích xuất từ dữ liệu export.

## 1. Các Bảng (Nodes)

### HocPhan
- `ma_hoc_phan`
- `ten_vi`
- `ten_en`
- `so_tin_chi_tong`
- `mo_ta_tom_tat_vi`
- `mo_ta_tom_tat_en`
- `hoc_ky_goi_y`
- `loai_hoc_phan`

### CLO
- `clo_id`
- `ma_cdr_goc`
- `noi_dung_vi`
- `noi_dung_en`
- `pi_so`
- `muc_do`

### MucTieuHocPhan
- `mucTieu_id`
- `loai_muc_tieu`
- `ma_muc_tieu`
- `noi_dung_vi`
- `noi_dung_en`

### Bai
- `lesson_id`
- `so_thu_tu`
- `ten_bai_vi`
- `ten_bai_en`
- `noi_dung_tom_tat_vi`
- `noi_dung_tom_tat_en`

### ConceptTag
- `normalized`
- `text`
- `loai`

### KyNangESCO
- `skill_uri`
- `concept_type`
- `skill_type`
- `reuse_level`
- `preferred_label`
- `alternative_labels`
- `hidden_labels`
- `status`
- `modified_date`
- `in_scheme`
- `description`
- `uniskill_domain`
- `domain_reason`

### NgheNghiepESCO
- `occupation_uri`
- `concept_type`
- `isco_group`
- `preferred_label`
- `job_title_vi`
- `alternative_labels`
- `hidden_labels`
- `status`
- `modified_date`
- `regulated_profession_note`
- `in_scheme`
- `description`
- `code`
- `nace_code`


## 2. Các Quan Hệ (Relationships)

### rel_HAS_CLO
- `source_id`
- `target_id`
- `type`

### rel_HAS_OBJECTIVE
- `source_id`
- `target_id`
- `type`

### rel_HAS_LESSON
- `source_id`
- `target_id`
- `type`

### rel_HAS_CONCEPT
- `source_id`
- `target_id`
- `type`
- `role`

### rel_EVIDENCE_FOR
- `source_id`
- `target_id`
- `type`
- `confidence`
- `pipeline_source`

### rel_TEACHES_SKILL
- `source_id`
- `target_id`
- `type`
- `retrieval_score`
- `validation_confidence`

### rel_TEACHES_KNOWLEDGE
- `source_id`
- `target_id`
- `type`
- `retrieval_score`
- `validation_confidence`

### rel_SUPPORTS_SKILL
- `source_id`
- `target_id`
- `type`
- `retrieval_score`
- `validation_confidence`

### rel_SUPPORTS_KNOWLEDGE
- `source_id`
- `target_id`
- `type`
- `retrieval_score`
- `validation_confidence`

### rel_REQUIRES_SKILL
- `source_id`
- `target_id`
- `type`
- `relationType`
- `skillType`
