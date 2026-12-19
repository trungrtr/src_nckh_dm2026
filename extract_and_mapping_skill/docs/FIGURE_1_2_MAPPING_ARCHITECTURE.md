# Architecture for Figures 1 and 2

This note describes the current pre-label candidate-generation workflow for the
Information Systems curriculum (CTDT 7480104). It is intended as a drawing
specification for the paper figures, not as a claim that the generated candidates
are validated relations.

## Figure 1 — Overall workflow

### Suggested layout

Use a left-to-right flow. Show the two relation-specific candidate-generation
tracks as separate branches. They converge into a deduplicated, unlabeled
candidate dataset, which is then handed to human annotators.

```mermaid
flowchart LR
    A["Information Systems Curriculum<br/>CTDT 7480104"] --> B["Course Eligibility Filter<br/>Complete course contracts only"]
    B --> C["Course Syllabus Contracts<br/>Course data, objectives, CLOs, lessons"]
    C --> D["Evidence Preparation<br/>English for analysis;<br/>Vietnamese for cross-checking"]

    D --> T["TEACHES Candidate Generation"]
    D --> S["SUPPORTS Candidate Generation"]

    T --> M["Candidate Consolidation<br/>Deduplicate by ESCO URI;<br/>retain track provenance"]
    S --> M
    M --> U["Unlabeled Candidate Dataset<br/>ESCO metadata, evidence,<br/>candidate track, provenance"]
    U --> H["Human Annotation<br/>TEACHES / SUPPORTS / NONE / UNCERTAIN"]
```

### Figure components

1. **Information Systems Curriculum** — the target curriculum, code 7480104.
2. **Course Eligibility Filter** — selects courses with all four required
   contract files: `hoc_phan`, `muc_tieu`, `clo`, and `bai_hoc`.
3. **Course Syllabus Contracts** — structured course description, objectives,
   course learning outcomes (CLOs), and lesson content.
4. **Evidence Preparation** — creates evidence units for the TEACHES track and a
   course context for the SUPPORTS track. English content is preferred for
   analysis; Vietnamese may be used to cross-check meaning.
5. **TEACHES and SUPPORTS Candidate Generation** — distinct tracks with
   relation-specific extraction and retrieval.
6. **Candidate Consolidation** — merges candidate records by ESCO URI and retains
   whether each candidate came from the TEACHES track, the SUPPORTS track, or
   both.
7. **Unlabeled Candidate Dataset** — stores candidate information and evidence;
   `relation_label` remains empty at this stage.
8. **Human Annotation** — the subsequent labeling step. The allowed labels are
   `TEACHES`, `SUPPORTS`, `NONE`, and `UNCERTAIN`.

### Important interpretation

The two branches are separate in purpose, but the current runner processes them
sequentially for each course. The diagram's branching represents distinct
candidate-generation logic; it should not imply that the implementation executes
the tracks concurrently. The runner stops before automatic relation assignment.
Retrieval or ranking output is a candidate pool, not a gold label or a confirmed
relation.

### Suggested caption

> **Figure 1. Overview of relation-specific candidate generation and human
> annotation for the Information Systems curriculum.**

## Figure 2 — Detailed TEACHES and SUPPORTS tracks

### Suggested layout

Use two horizontal swimlanes, one for TEACHES and one for SUPPORTS. Place a shared
**ESCO Knowledge Base and Indexes** component between or beneath the lanes, with
retrieval connections from both tracks. Join the two candidate sets at the
consolidation block, followed by the unlabeled dataset and human annotation.

```mermaid
flowchart TB
    ESCO[("ESCO Knowledge Base and Indexes<br/>BM25 corpus · FAISS index · ESCOXLM-R candidate representations")]

    subgraph TEACHES["TEACHES candidate-generation track"]
        T0["Course Evidence Units<br/>Description · objectives · CLOs · lessons"]
        T1["TEACHES Concept Extraction<br/>Explicitly taught skills and knowledge;<br/>English concept labels"]
        T2["Hybrid ESCO Retrieval<br/>BM25 · FAISS dense retrieval · ESCOXLM-R"]
        T3["Reciprocal Rank Fusion<br/>RRF"]
        T4["Cross-Encoder Reranking"]
        T5["TEACHES Candidate Set<br/>Evidence IDs · retrieval provenance"]
        T0 --> T1 --> T2 --> T3 --> T4 --> T5
    end

    subgraph SUPPORTS["SUPPORTS candidate-generation track"]
        S0["Course Syllabus Context"]
        S1["Evidence-Grounded Support Concept Extraction<br/>Concept · exact evidence quote · support basis"]
        S2["Three-Channel ESCO Retrieval<br/>BM25 · FAISS dense retrieval · ESCOXLM-R"]
        S3["Reciprocal Rank Fusion<br/>RRF"]
        S4["Multi-Signal Candidate Ranking<br/>RRF score · ESCOXLM-R score · evidence similarity"]
        S5["SUPPORTS Candidate Set<br/>Concept origin · evidence · ranking provenance"]
        S0 --> S1 --> S2 --> S3 --> S4 --> S5
    end

    ESCO -. shared ESCO index .-> T2
    ESCO -. shared ESCO index .-> S2

    T5 --> M["Candidate Consolidation<br/>Merge by ESCO URI; retain TEACHES/SUPPORTS track"]
    S5 --> M
    M --> U["Pre-label Candidate Dataset<br/>Evidence · ESCO metadata · provenance;<br/>relation_label = empty"]
    U --> H["Human Annotation<br/>TEACHES / SUPPORTS / NONE / UNCERTAIN"]
```

### TEACHES track

1. **Course Evidence Units** — evidence built from the course description,
   objectives, CLOs, and lesson content.
2. **TEACHES Concept Extraction** — extracts concrete concepts directly stated
   as course content, objectives, outcomes, or lesson topics.
3. **Hybrid ESCO Retrieval** — searches the ESCO pool through BM25, dense FAISS,
   and ESCOXLM-R retrieval channels.
4. **Reciprocal Rank Fusion (RRF)** — combines ranked retrieval results.
5. **Cross-Encoder Reranking** — reranks the fused candidates using course and
   candidate text.
6. **TEACHES Candidate Set** — carries candidate metadata, evidence IDs, and
   retrieval provenance. In the pre-label runner, processing stops here before
   the TEACHES Judge/verification and downstream relation assignment.

### SUPPORTS track

1. **Course Syllabus Context** — a context assembled from available course
   description, objectives, and CLO content.
2. **Evidence-Grounded Support Concept Extraction** — proposes indirect
   foundation, prerequisite, or complementary concepts, with an exact source
   quote and support basis for each proposed concept.
3. **Three-Channel ESCO Retrieval** — searches through BM25, dense FAISS, and
   ESCOXLM-R channels.
4. **Reciprocal Rank Fusion (RRF)** — combines the three channel rankings.
5. **Multi-Signal Candidate Ranking** — uses fused ranking, ESCOXLM-R score, and
   evidence-similarity score.
6. **SUPPORTS Candidate Set** — carries concept origins, evidence, and ranking
   provenance. In the pre-label runner, processing stops before the SUPPORTS
   verifier and relation assignment.

### Shared resources and output

- **ESCO Knowledge Base and Indexes** — the shared reference resource used by
  retrieval. Draw separate retrieval arrows from it to each track.
- **Candidate Consolidation** — deduplicates on ESCO URI. If a URI is returned
  by both tracks, the record retains both track identifiers (for example,
  `SUPPORTS;TEACHES`); this is provenance, not a confirmed dual relation.
- **Pre-label Candidate Dataset** — contains the ESCO URI, label and description,
  evidence, originating concepts, candidate track, and provenance. The relation
  label is deliberately left blank for annotation.
- **Human Annotation** — shown as the next stage, not as a component executed by
  the candidate-generation runner.

### Suggested caption

> **Figure 2. Detailed TEACHES and SUPPORTS candidate-generation tracks,
> including evidence extraction, ESCO retrieval, ranking, and pre-label
> candidate consolidation.**

## Drawing conventions

- Use solid arrows for the candidate/data flow.
- Use separate outlined containers for the TEACHES and SUPPORTS tracks.
- Show the ESCO resource as shared infrastructure, not as a course-specific
  processing stage.
- Mark the boundary after candidate consolidation as **“Pre-label stage — no
  automatic relation assignment.”**
- Use English labels inside the figures for consistency with the intended paper
  figures.
- Do not label retrieved or ranked outputs as “verified relations” or “gold
  labels.”

## Implementation reference

The current pre-label runner is
[`scripts/run_httt_prelabel_candidates.py`](../scripts/run_httt_prelabel_candidates.py).
The TEACHES track uses the extraction, retrieval/fusion, and reranking
components under
[`teaches_skill_pipeline_B`](../src/transform/esco-skill-mapping/src/teaches_skill_pipeline_B/).
The SUPPORTS track uses the extraction, retrieval, fusion, and ranking
components under
[`supports_skill_pipeline`](../src/transform/esco-skill-mapping/src/supports_skill_pipeline/).
