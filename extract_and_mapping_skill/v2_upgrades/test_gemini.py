import sys
sys.stdout.reconfigure(encoding="utf-8")
import asyncio
import os
import json
from dotenv import load_dotenv

env_file = r"d:\NCKH_2026\src\extract_and_mapping_skill\src\transform\esco-skill-mapping\.env"
load_dotenv(env_file)

sys.path.insert(0, r"d:\NCKH_2026\src\extract_and_mapping_skill\src\transform\esco-skill-mapping\src\teaches_skill_pipeline_B")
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
