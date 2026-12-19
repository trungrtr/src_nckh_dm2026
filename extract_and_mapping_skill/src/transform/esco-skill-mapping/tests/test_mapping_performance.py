import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

PIPELINE_SRC = Path(__file__).parents[1] / "src"
sys.path.insert(0, str(PIPELINE_SRC))

from supports_skill_pipeline.configs.pipeline_config import LLMConfig
from supports_skill_pipeline.models.candidate import FusedCandidate
from supports_skill_pipeline.s2_concept_extraction import extractor as support_extractor
from supports_skill_pipeline.s3_retrieval import bm25_retriever
from supports_skill_pipeline.s5_ranking import multi_signal
from teaches_skill_pipeline_B.layers.layer_04_reranking import CrossEncoderReranker
from teaches_skill_pipeline_B.layers.layer_01_extraction import LLMExtractor


class FakeSupportClient:
    calls = 0

    def __init__(self, model_name, temperature):
        pass

    async def generate_json_async(self, prompt):
        type(self).calls += 1
        return {
            "support_concepts": [{
                "concept": "statistical methods",
                "evidence_quote": "Apply statistical methods in practice.",
                "support_basis": "FOUNDATION",
            }]
        }


def test_teaches_cache_key_changes_when_source_text_changes(tmp_path):
    extractor = LLMExtractor.__new__(LLMExtractor)
    extractor._cache_dir = tmp_path
    extractor._prompt_version = "v3_teaches_only_english_labels"
    extractor._model = "test-model"
    extractor._temperature = 0.0

    first_key = extractor._cache_key("COURSE_CLO_1", "Original source text.")
    updated_key = extractor._cache_key("COURSE_CLO_1", "Updated source text.")

    assert first_key != updated_key


def test_support_extraction_cache_avoids_repeat_llm_calls(tmp_path, monkeypatch):
    FakeSupportClient.calls = 0
    monkeypatch.setattr(support_extractor, "AsyncGeminiClient", FakeSupportClient)
    config = LLMConfig(cache_dir=str(tmp_path))
    context = "CLO: Apply statistical methods in practice."

    first = asyncio.run(
        support_extractor.extract_support_concept_records(context, config)
    )
    second = asyncio.run(
        support_extractor.extract_support_concept_records(context, config)
    )

    assert first == second
    assert FakeSupportClient.calls == 1


def test_bm25_index_is_loaded_once_until_source_files_change(tmp_path, monkeypatch):
    bm25_retriever._BM25_CACHE.clear()
    index_path = tmp_path / "bm25.pkl"
    metadata_path = tmp_path / "metadata.json"
    metadata_path.write_text("[]", encoding="utf-8")
    builds = []
    sentinel = object()

    monkeypatch.setattr(
        bm25_retriever,
        "_load_esco_metadata",
        lambda _: [],
    )
    monkeypatch.setattr(
        bm25_retriever,
        "_build_bm25_corpus",
        lambda _: (builds.append(True) or sentinel, []),
    )

    first = bm25_retriever._load_or_build_bm25(index_path, metadata_path)
    second = bm25_retriever._load_or_build_bm25(index_path, metadata_path)

    assert first is second
    assert len(builds) == 1


def test_reranker_batches_inference():
    torch = pytest.importorskip("torch")

    class FakeTokenizer:
        def __init__(self):
            self.calls = 0

        def __call__(self, texts_a, texts_b, **kwargs):
            self.calls += 1
            count = len(texts_a) if isinstance(texts_a, list) else 1
            return {"input_ids": torch.ones((count, 1), dtype=torch.long)}

    class FakeModel:
        def __call__(self, input_ids):
            batch_size = input_ids.shape[0]
            return SimpleNamespace(
                logits=torch.tensor([[0.0, float(index)] for index in range(batch_size)])
            )

    reranker = CrossEncoderReranker.__new__(CrossEncoderReranker)
    reranker._tokenizer = FakeTokenizer()
    reranker._model = FakeModel()

    scores = reranker._score_batch(
        [("course", f"candidate {index}") for index in range(5)],
        batch_size=2,
    )

    assert len(scores) == 5
    assert reranker._tokenizer.calls == 3
    assert all(0.0 <= score <= 1.0 for score in scores)


def test_support_ranking_encodes_concepts_once_per_course(monkeypatch):
    class FakeEncoder:
        def __init__(self):
            self.calls = []

        def encode(self, texts, **kwargs):
            self.calls.append(list(texts))
            return np.array([
                [1.0, 0.0] if "statistics" in text else [0.0, 1.0]
                for text in texts
            ])

    encoder = FakeEncoder()
    monkeypatch.setattr(multi_signal, "_get_sentence_transformer", lambda _: encoder)
    candidates = [
        FusedCandidate(
            skill_uri=f"https://esco.test/{index}",
            skill_label=f"Skill {index}",
            skill_description="Description",
            skill_type="skill",
            rrf_score=1.0 - index * 0.1,
            concept_origins=["statistics"],
        )
        for index in range(3)
    ]

    result = multi_signal.rank_candidates(
        candidates,
        ["statistics"],
        "Statistics support evidence.",
    )

    assert len(result) == 3
    assert len(encoder.calls) == 2
    assert encoder.calls[1] == ["statistics"]
