import sys, io, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from dotenv import dotenv_values
env = dotenv_values(".env")
os.environ.update(env)

from google import genai
from google.genai import types

key = env.get("GEMINI_API_KEY1", "")
print(f"Key prefix: {key[:20]}...")
client = genai.Client(api_key=key)

prompt = "Translate to English. Return JSON only, same keys: {\"ten_vi\": \"He thong thong tin\", \"ten_hoc_phan\": \"Cau truc du lieu\"}"
r = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=prompt,
    config=types.GenerateContentConfig(temperature=0.1, max_output_tokens=200)
)
print("Model OK:", r.text)
