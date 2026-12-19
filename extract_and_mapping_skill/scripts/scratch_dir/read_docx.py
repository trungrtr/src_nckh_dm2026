import zipfile, re, sys
z = zipfile.ZipFile(r"d:\NCKH_2026\src\extract_and_mapping_skill\docs\huongdanvietbaoAI4industry.docx")
x = z.read("word/document.xml").decode("utf8")
x = re.sub(r"</w:p>", "\n", x)
x = re.sub(r"<[^>]+>", "", x)
sys.stdout.reconfigure(encoding="utf-8")
print(x)
