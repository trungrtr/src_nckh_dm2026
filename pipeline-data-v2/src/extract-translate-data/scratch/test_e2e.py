"""Test nhanh 1 file PDF qua MinerU API end-to-end."""
import os, sys, io, time, zipfile, threading, urllib.parse, requests, urllib3
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, HTTPServer
from pyngrok import ngrok
from dotenv import load_dotenv

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
load_dotenv()

API_KEY = os.getenv("MINERU_API_KEY")
RAW_DIR = Path("data/raw/syllabus").resolve()
PORT = 8081

# 1. File server
class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=str(RAW_DIR), **k)
    def log_message(self, *_): pass

httpd = HTTPServer(("", PORT), H)
threading.Thread(target=httpd.serve_forever, daemon=True).start()
print(f"[1] Server on :{PORT}")

# 2. ngrok
pub = ngrok.connect(PORT, "http").public_url
print(f"[2] Tunnel: {pub}")

# 3. Pick first non-EN pdf
pdf = next(f for f in sorted(RAW_DIR.glob("*.pdf")) if "_EN_" not in f.name)
pdf_url = f"{pub}/{urllib.parse.quote(pdf.name)}"
print(f"[3] File: {pdf.name}")
print(f"    URL:  {pdf_url}")

# 4. Submit
headers = {"Content-Type": "application/json", "Authorization": f"Bearer {API_KEY}"}
r = requests.post("https://mineru.net/api/v4/extract/task",
                   headers=headers, json={"url": pdf_url, "is_ocr": True}, verify=False, timeout=30)
body = r.json()
print(f"[4] Submit: code={body.get('code')}, task_id={body.get('data',{}).get('task_id')}")
task_id = body["data"]["task_id"]

# 5. Poll
for i in range(1, 61):
    time.sleep(10)
    pr = requests.get(f"https://mineru.net/api/v4/extract/task/{task_id}",
                      headers=headers, verify=False, timeout=30).json()
    state = pr.get("data", {}).get("state", "?")
    print(f"[5] Poll {i}: state={state}")
    if state == "done":
        zip_url = pr["data"]["full_zip_url"]
        print(f"    ZIP: {zip_url}")
        break
    if state in ("failed", "error"):
        print(f"    FAILED: {pr}")
        break
else:
    print("    TIMEOUT")
    ngrok.kill(); httpd.shutdown(); sys.exit(1)

# 6. Download & extract
zr = requests.get(zip_url, verify=False, timeout=120)
with zipfile.ZipFile(io.BytesIO(zr.content)) as zf:
    print(f"[6] ZIP contents: {zf.namelist()}")
    if "full.md" in zf.namelist():
        md = zf.read("full.md").decode("utf-8")
        out = Path("data/interim/md") / f"{pdf.stem}.raw.md"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(md, encoding="utf-8")
        print(f"[7] SAVED: {out} ({len(md)} chars)")
        print(f"\n--- Preview (first 300 chars) ---")
        # safe print for Windows console
        safe = md[:300].encode("utf-8", errors="replace").decode("utf-8")
        sys.stdout.buffer.write(safe.encode("utf-8"))
        print()

ngrok.kill()
httpd.shutdown()
print("\n=== TEST PASSED ===")
