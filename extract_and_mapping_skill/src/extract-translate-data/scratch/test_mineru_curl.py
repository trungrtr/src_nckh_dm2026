import os, subprocess
from dotenv import load_dotenv
from pathlib import Path
load_dotenv()
api_key = os.getenv('MINERU_API_KEY')
pdf_path = Path('data/raw/syllabus/IT6204_DCCT_Phan tich thiet ke he thong.pdf')
cmd = [
    'curl.exe', '-X', 'POST', 'https://mineru.net/api/v4/extract/task',
    '-H', f'Authorization: Bearer {api_key}',
    '-H', 'User-Agent: Mozilla/5.0',
    '-F', f'file=@{str(pdf_path)}',
    '-F', 'is_ocr=true',
    '-v'
]
subprocess.run(cmd)
