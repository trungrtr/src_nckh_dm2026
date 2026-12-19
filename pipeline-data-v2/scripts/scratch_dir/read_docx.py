import zipfile, re, sys
from pathlib import Path
z = zipfile.ZipFile(Path(__file__).resolve().parents[2] / "docs" / "huongdanvietbaoAI4industry.docx")
x = z.read("word/document.xml").decode("utf8")
x = re.sub(r"</w:p>", "\n", x)
x = re.sub(r"<[^>]+>", "", x)
sys.stdout.reconfigure(encoding="utf-8")
print(x)
