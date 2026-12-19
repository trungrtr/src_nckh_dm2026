import sys
sys.stdout.reconfigure(encoding="utf-8")
import asyncio
import os
import json
from dotenv import load_dotenv

from pathlib import Path
BASE_DIR = Path(__file__).resolve().parents[1]
env_file = BASE_DIR / ".env"
load_dotenv(env_file)

sys.path.insert(0, str(BASE_DIR / "src" / "transform" / "esco-skill-mapping" / "src" / "teaches_skill_pipeline_B"))
from utils.async_llm import AsyncGeminiClient

client = AsyncGeminiClient(model_name="gemini-2.0-flash", temperature=0.0)

async def test():
    prompt = """You are an ESCO curriculum mapping expert.
Given the course "Cơ sở dữ liệu" (Database Systems), list 5 key ESCO skills taught in this course.
Return ONLY a valid JSON object:
{"skills": ["skill 1", "skill 2", ...]}"""
    data = await client.generate_json_async(prompt)
    print("Gemini response:", json.dumps(data, indent=2))

asyncio.run(test())
