"""Test M2A extraction trên 1 file."""
import sys, os, json
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()

sys.path.append(str(Path(__file__).parent.parent))
from pipeline.m2a_syllabus_extraction import extract_single

md_path = Path("data/interim/md/IT6168_DCCT_Lap trinh an toan.raw.md")
result = extract_single(md_path, "gemini-3.6-flash")

if result:
    print(json.dumps(result, ensure_ascii=False, indent=2))
else:
    print("FAILED - no result")
