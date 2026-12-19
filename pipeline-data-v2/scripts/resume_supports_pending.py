"""
================================================================================
RESUME SUPPORTS PIPELINE -- Chi chay lai cac hoc phan pending/interrupted
Run ID: 20261101T172537_4008793Z
================================================================================
Script doc supports_checkpoint.json va chi chay lai hoc phan co trang thai
'pending_resume' hoac 'interrupted'.

Ket qua ghi vao:
  data/export/pipeline_runs/20261101T172537_4008793Z/mapping_supports/

Chay tu thu muc pipeline-data-v2:
  python scripts/resume_supports_pending.py
  python scripts/resume_supports_pending.py --dry-run
  python scripts/resume_supports_pending.py --concurrency 3
  python scripts/resume_supports_pending.py --course SC6277 SC6268
================================================================================
"""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
PIPELINE_SRC = ROOT / "src" / "transform" / "esco-skill-mapping" / "src"
CONTRACT_DIR = ROOT / "src" / "contract" / "hoc_phan"
ESCO_ROOT = ROOT / "data" / "02_intermediate" / "esco_filtered" / "v1"

RUN_ID = "20261101T172537_4008793Z"
RUN_DIR = ROOT / "data" / "export" / "pipeline_runs" / RUN_ID
CHECKPOINT_FILE = RUN_DIR / "supports_checkpoint.json"
MANIFEST_FILE = RUN_DIR / "run_manifest.json"
OUTPUT_DIR = RUN_DIR / "mapping_supports"
LOG_FILE = RUN_DIR / "resume_supports.log"

SEP = "=" * 80


def _setup_logging():
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(str(LOG_FILE), encoding="utf-8"),
        ],
    )

logger = logging.getLogger("resume_supports")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=4), encoding="utf-8")


def get_pending_courses(checkpoint: dict) -> list[str]:
    return [
        c["course_code"]
        for c in checkpoint["courses"]
        if c["status"] in ("pending_resume", "interrupted")
    ]


def update_checkpoint(checkpoint: dict, course_code: str, status: str, reason: str) -> None:
    for c in checkpoint["courses"]:
        if c["course_code"] == course_code:
            c["status"] = status
            c["reason"] = reason
            c["updated_at_utc"] = datetime.now(timezone.utc).isoformat()
            break
    checkpoint["updated_at_utc"] = datetime.now(timezone.utc).isoformat()
    save_json(CHECKPOINT_FILE, checkpoint)


def update_manifest(updates: dict) -> None:
    manifest = load_json(MANIFEST_FILE) if MANIFEST_FILE.exists() else {}
    manifest.update(updates)
    save_json(MANIFEST_FILE, manifest)


def main(argv: list[str] | None = None) -> int:
    _setup_logging()

    parser = argparse.ArgumentParser(description="Resume SUPPORTS pipeline for pending/interrupted courses")
    parser.add_argument("--dry-run", action="store_true", help="Only list courses, do not run")
    parser.add_argument("--concurrency", type=int, default=1, help="Number of parallel courses (default: 1)")
    parser.add_argument("--course", nargs="*", help="Only run these specific course codes")
    args = parser.parse_args(argv)

    print(SEP)
    print("  RESUME SUPPORTS PIPELINE")
    print(f"  Run ID : {RUN_ID}")
    print(f"  Output : {OUTPUT_DIR}")
    print(SEP)

    if not CHECKPOINT_FILE.exists():
        logger.error("Checkpoint file not found: %s", CHECKPOINT_FILE)
        return 1

    checkpoint = load_json(CHECKPOINT_FILE)
    pending = get_pending_courses(checkpoint)

    if args.course:
        pending = [c for c in pending if c in args.course]

    print(f"\n  Tong hoc phan pending/interrupted can chay lai: {len(pending)}")
    for i, code in enumerate(pending, 1):
        entry = next((c for c in checkpoint["courses"] if c["course_code"] == code), {})
        print(f"    {i:2d}. {code:20s}  [{entry.get('status','?'):25s}] {entry.get('reason', '')}")

    if not pending:
        print("\n  Khong co hoc phan nao can chay lai. Pipeline da hoan chinh!")
        return 0

    if args.dry_run:
        print("\n  [DRY-RUN] Khong thuc thi. Bo --dry-run de chay that su.")
        return 0

    print(f"\n  Concurrency: {args.concurrency}")
    print(SEP)

    # Setup pipeline
    if str(PIPELINE_SRC) not in sys.path:
        sys.path.insert(0, str(PIPELINE_SRC))
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))

    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")

    from supports_skill_pipeline.configs.pipeline_config import PipelineConfig
    from supports_skill_pipeline.pipeline import SupportsSkillPipeline

    required_index_files = (
        ESCO_ROOT / "faiss" / "esco_full.index",
        ESCO_ROOT / "faiss" / "esco_metadata.json",
        ESCO_ROOT / "bm25" / "bm25_corpus.pkl",
    )
    missing = [str(p) for p in required_index_files if not p.is_file()]
    if missing:
        logger.error("ESCO index files missing: %s", missing)
        return 1

    config = PipelineConfig()
    config.contract_dir = str(CONTRACT_DIR)
    config.output.output_dir = str(OUTPUT_DIR)
    config.output.review_dir = str(OUTPUT_DIR / "_review")
    config.output.write_cypher = True
    config.retrieval.faiss_index_path = str(required_index_files[0])
    config.retrieval.faiss_metadata_path = str(required_index_files[1])
    config.retrieval.bm25_index_path = str(required_index_files[2])
    config.llm.prompt_template_path = str(
        PIPELINE_SRC / "supports_skill_pipeline" / "prompts" / "support_concept_extraction.txt"
    )
    config.max_concurrency = args.concurrency

    pipeline = SupportsSkillPipeline(config)

    update_manifest({
        "supports_resume2_started_at_utc": datetime.now(timezone.utc).isoformat(),
        "supports_resume2_pending_courses": len(pending),
        "status": "supports_resume2_running",
    })

    start_time = time.time()
    success_count = 0
    fail_count = 0
    failed_courses: list[str] = []

    async def run_all_pending() -> None:
        nonlocal success_count, fail_count
        sem = asyncio.Semaphore(args.concurrency)

        async def run_one(code: str) -> None:
            nonlocal success_count, fail_count
            async with sem:
                logger.info("[RESUME] START: %s", code)
                try:
                    await pipeline.run_course(code, CONTRACT_DIR)
                    summary_path = OUTPUT_DIR / code / "_summary.json"
                    if summary_path.exists():
                        update_checkpoint(checkpoint, code, "exported", "resume2_success_with_summary")
                        logger.info("[RESUME] DONE: %s -- exported", code)
                    else:
                        update_checkpoint(checkpoint, code, "completed_no_mapping", "resume2_success_no_summary")
                        logger.info("[RESUME] DONE: %s -- no mapping", code)
                    success_count += 1
                except Exception as exc:
                    err_msg = f"resume2_error: {type(exc).__name__}: {exc}"
                    update_checkpoint(checkpoint, code, "failed", err_msg)
                    logger.error("[RESUME] FAILED: %s -- %s", code, exc, exc_info=True)
                    failed_courses.append(code)
                    fail_count += 1

        tasks = [run_one(code) for code in pending]
        await asyncio.gather(*tasks)

    asyncio.run(run_all_pending())

    elapsed = time.time() - start_time
    print("\n" + SEP)
    print(f"  RESUME SUPPORTS HOAN TAT trong {elapsed:.1f}s")
    print(f"  Thanh cong : {success_count} hoc phan")
    print(f"  That bai   : {fail_count} hoc phan")
    if failed_courses:
        print(f"  Hoc phan loi: {', '.join(failed_courses)}")
    print(SEP)

    final_status = "supports_resume2_completed" if fail_count == 0 else "supports_resume2_partial"
    update_manifest({
        "supports_resume2_completed_at_utc": datetime.now(timezone.utc).isoformat(),
        "supports_resume2_success": success_count,
        "supports_resume2_failed": fail_count,
        "supports_resume2_failed_courses": failed_courses,
        "status": final_status,
    })

    return 0 if fail_count == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
