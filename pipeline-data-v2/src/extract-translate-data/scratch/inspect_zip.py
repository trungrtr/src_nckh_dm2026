"""Kiểm tra cấu trúc ZIP MinerU trả về."""
import requests, zipfile, io, os
from dotenv import load_dotenv
load_dotenv()

zip_url = "https://cdn-mineru.openxlab.org.cn/pdf/2026-09-03/eadc23de-00fe-4cb7-98e6-e06d45796748.zip"
resp = requests.get(zip_url, verify=False)
print(f"ZIP size: {len(resp.content)} bytes")

with zipfile.ZipFile(io.BytesIO(resp.content)) as z:
    for info in z.infolist():
        print(f"  {info.filename}  ({info.file_size} bytes)")
    
    md_files = [f for f in z.namelist() if f.endswith('.md')]
    if md_files:
        content = z.read(md_files[0]).decode('utf-8')
        print(f"\n--- First 500 chars of {md_files[0]} ---")
        print(content[:500])
    else:
        print("No .md files found!")
