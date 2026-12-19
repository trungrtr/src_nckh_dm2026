import requests
from pathlib import Path
import os
from dotenv import load_dotenv
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

load_dotenv()
api_key = os.getenv('MINERU_API_KEY')
pdf_path = Path('data/raw/syllabus/IT6204_DCCT_Phan tich thiet ke he thong.pdf')

url = "https://mineru.net/api/v4/extract/task"
headers = {
    "Authorization": f"Bearer {api_key}",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}

try:
    with open(pdf_path, 'rb') as f:
        files = {'files': f}
        data = {"is_ocr": True}
        print('Sending POST...')
        response = requests.post(url, headers=headers, files=files, data=data, verify=False)
        print('Status:', response.status_code)
        print('Response:', response.text)
except Exception as e:
    print('Error:', e)
