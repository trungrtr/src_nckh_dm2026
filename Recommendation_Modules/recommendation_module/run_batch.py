"""Chạy batch trên các hồ sơ sinh viên và lưu kết quả theo từng lần chạy."""
import argparse
import copy
import hashlib
import json
import logging
import os
import platform
import re
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

from .pipeline import Pipeline

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def _json_hash(value: dict) -> str:
    serialized = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _implementation_hash(module_dir: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(module_dir.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        digest.update(path.relative_to(module_dir).as_posix().encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--method", type=str, default="gap", choices=["gap", "embed_cosine", "sbert"])
    parser.add_argument(
        "--version",
        type=str,
        default=None,
        help="Nhãn phiên bản thuật toán để phân nhóm kết quả (mặc định dùng --method).",
    )
    parser.add_argument(
        "--run-id",
        type=str,
        default=None,
        help="ID lần chạy; mặc định tự tạo ID duy nhất theo thời gian.",
    )
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--out_dir", type=str, default="outputs")
    parser.add_argument("--cases_dir", type=str, default=None)
    args = parser.parse_args()

    module_dir = Path(__file__).resolve().parent
    base_dir = module_dir.parent
    configs_dir = module_dir / "configs"
    with (configs_dir / "recommend_config.json").open("r", encoding="utf-8") as f:
        config = json.load(f)
    with (configs_dir / "filter_config.json").open("r", encoding="utf-8") as f:
        filter_config = json.load(f)

    pipeline = Pipeline(config, filter_config)

    cases_dir = Path(args.cases_dir).resolve() if args.cases_dir else (base_dir.parent / "markdown_cases")
    case_paths = sorted(cases_dir.rglob("*.md"))
    if args.limit is not None:
        if args.limit < 1:
            parser.error("--limit must be greater than zero")
        case_paths = case_paths[:args.limit]
    if not case_paths:
        raise FileNotFoundError(f"No Markdown test cases found in {cases_dir}")

    version = args.version or args.method
    if version in {".", ".."} or not re.fullmatch(r"[A-Za-z0-9._-]+", version):
        parser.error("--version may contain only letters, numbers, '.', '_' and '-'")
    run_id = args.run_id or datetime.now().strftime("%Y%m%dT%H%M%S_%f") + "_" + uuid.uuid4().hex[:8]
    if run_id in {".", ".."} or not re.fullmatch(r"[A-Za-z0-9._-]+", run_id):
        parser.error("--run-id may contain only letters, numbers, '.', '_' and '-'")

    output_root = Path(args.out_dir)
    if not output_root.is_absolute():
        output_root = base_dir / output_root
    run_dir = output_root.resolve() / version / run_id
    try:
        run_dir.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        parser.error(f"Run output already exists; choose another --run-id: {run_dir}")

    careers = sorted(
        cid for cid in pipeline.snap.careers
        if not cid.endswith(("TCKHXH1", "TCKHXH2", "TCKHTN"))
    )
    if not careers:
        raise ValueError("No eligible careers found in the KG snapshot")
    predicted_edges = sum(
        1 for edges in pipeline.snap.course_skills.values()
        for edge in edges if edge.provenance == "predicted"
    )
    manifest_path = run_dir / "run_manifest.json"
    started_at = datetime.now(timezone.utc).isoformat()
    manifest = {
        "status": "running",
        "run_id": run_id,
        "version": version,
        "method": args.method,
        "started_at": started_at,
        "finished_at": None,
        "cases_dir": str(cases_dir),
        "output_dir": str(run_dir),
        "case_count": len(case_paths),
        "career_count": len(careers),
        "expected_recommendation_runs": len(case_paths) * len(careers),
        "completed_recommendation_runs": 0,
        "failed_recommendation_runs": 0,
        "failures": [],
        "kg_version": pipeline.snap.kg_version,
        "predicted_edge_count": predicted_edges,
        "python_version": sys.version,
        "platform": platform.platform(),
        "config_sha256": _json_hash(config),
        "filter_config_sha256": _json_hash(filter_config),
        "implementation_sha256": _implementation_hash(module_dir),
        "config": config,
        "filter_config": filter_config,
    }
    _write_json(manifest_path, manifest)

    logger.info("Starting run %s (version=%s, method=%s)", run_id, version, args.method)
    logger.info("Using %s test cases, %s careers, %s predicted KG edges", len(case_paths), len(careers), predicted_edges)

    for md_path_obj in case_paths:
        md_path = str(md_path_obj)
        student_id = md_path_obj.stem
        ctdt = md_path_obj.parent.name
        logger.info("Processing %s/%s", ctdt, student_id)

        for career_id in careers:
            try:
                output = pipeline.run(md_path, career_id, method=args.method)
                career_name = re.sub(r'[<>:"/\\|?*]', "_", output.career_name).strip(" .")
                if not career_name:
                    career_name = career_id

                career_dir = run_dir / ctdt / student_id / career_name
                out_dict = output.to_dict()
                out_dict["batch_run_id"] = run_id
                out_dict["algorithm_version"] = version
                out_dict["batch_method"] = args.method

                _write_json(career_dir / "full_report.json", out_dict)
                short_dict = copy.deepcopy(out_dict)
                for rec in short_dict.get("recommendations", []):
                    rec.pop("evidence", None)
                _write_json(career_dir / "short_report.json", short_dict)
                manifest["completed_recommendation_runs"] += 1
                logger.info(f"Success: {student_id} -> {career_name}")
            except Exception as e:
                manifest["failed_recommendation_runs"] += 1
                failure = {
                    "student_id": student_id,
                    "case_path": md_path,
                    "career_id": career_id,
                    "error": f"{type(e).__name__}: {e}",
                }
                manifest["failures"].append(failure)
                logger.exception("Failed %s for %s", student_id, career_id)

    manifest["finished_at"] = datetime.now(timezone.utc).isoformat()
    manifest["status"] = "completed" if not manifest["failures"] else "completed_with_errors"
    _write_json(manifest_path, manifest)
    logger.info(
        "Run finished: %s succeeded, %s failed. Results: %s",
        manifest["completed_recommendation_runs"],
        manifest["failed_recommendation_runs"],
        run_dir,
    )

if __name__ == "__main__":
    main()
