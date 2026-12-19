# Pipeline Data V2 — Curriculum Knowledge Graph

The pipeline extracts curriculum entities and ESCO mappings for both programs:

- Information Systems (`7480104`)
- Information Technology (`7480201`)

Graph node labels and relationship types are English. Vietnamese source properties
are retained alongside English fields where available; the export does not invent
translations when source text is missing.

## Input and output

- Primary curriculum and course contracts: `contract/`
- Fallback source for records/relationships absent from the primary contracts:
  `src/contract/` (missing objective/CLO IDs, course-order relationships, and
  lesson titles only when Vietnamese text matches exactly)
- ESCO source tables: `data/intermediate/esco_data/`
- TEACHES and SUPPORTS mappings: `data/03_processed/`
- Canonical export: `data/export/final_kg_export_canonical/`
- Existing export: `data/export/final_kg_export/` (not overwritten by the default run)

## Run and validate the mapping pipeline

From the project directory:

```bash
python scripts/run_full_pipeline_2_ctdt.py
```

Each invocation uses a unique UTC run ID and writes TEACHES, SUPPORTS, and raw
KG outputs under `data/export/pipeline_runs/<run-id>/`. Existing run folders are
never overwritten. The raw KG export excludes expert-gold curation and applies
a default confidence cutoff of `0.95`; the benchmark report enforces pooled
precision greater than `85%` on the reviewed 10-course set.

```bash
python scripts/run_full_pipeline_2_ctdt.py --run-id experiment-01
```

For later runs, compare against the previous raw export to enforce the maximum
`5%` symmetric-difference drift limit:

```bash
python scripts/run_full_pipeline_2_ctdt.py `
  --compare-to data/export/pipeline_runs/<previous-run-id>/kg_export_raw
```

The report measures precision only over the reviewed benchmark pool, not every
mapping in the curriculum. It also records accepted edge counts and confidence
intervals; passing the precision gate is not evidence of high coverage.

The KG-only runner remains available for an already-generated mapping set:

```bash
python scripts/run_pipeline_2_ctdt.py --run-id kg-only-01
```

Both runners stop before loading data into Neo4j.

## Validated export

The current canonical export contains 9 node types (4,634 nodes) and 15
relationship types (22,481 edges). It includes 117 courses in Information
Systems and 116 in Information Technology (129 unique courses total), 125
course objectives, 252 CLOs, and 1,567 lessons. Node primary keys are unique
and all exported relationships pass referential-integrity checks.

Occupation-skill requirements are represented only by the two distinct types
`REQUIRES_ESSENTIAL` (846) and `REQUIRES_OPTIONAL` (1,590). The aggregate
`REQUIRES_SKILL` edge is not exported, as it duplicates those two relationships.

Duplicate `EVIDENCE_FOR` edges are consolidated by concept-skill pair, keeping
the highest confidence and combining provenance values. Duplicate `HAS_CONCEPT`
edges are consolidated while retaining their roles. Repeated CLO codes within
a course are reduced to one node so `clo_id` remains unique.

This canonical export uses English filenames and intentionally has no aggregate
`REQUIRES_SKILL` file. Consumers that still expect legacy Vietnamese filenames
or the aggregate relationship need an adapter; this run does not replace those
older exports or load data into Neo4j.

No `SUPPORTS_CLO` relationship file is emitted because neither contract version
contains lesson-to-CLO (`dap_ung_cdr`) mappings.

## Known source-data gaps

- `CourseGroup.ten_nhom_en` is empty for 79 groups: the selected contract only
  provides group identifiers, not translated display names.
- `Lesson.ten_bai_en` is empty for 36 of 1,567 lessons after using exact
  Vietnamese-title matches for safe fallback translations.
- `Lesson.noi_dung_tom_tat_en` is empty for all 1,567 lessons; the corresponding
  Vietnamese lesson-summary fields are also empty.
- `Course.mo_ta_tom_tat_en` is empty for 67 of 129 courses. Older descriptions
  were not substituted where the Vietnamese text had changed.

These are source-content gaps rather than missing graph connections. Obtain or
approve source text/translations before relying on those description fields.
