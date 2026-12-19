import requests
url = 'https://mineru.net/api/v4/extract/task'
headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
try:
    resp = requests.post(url, headers=headers, timeout=5)
    print('POST:', resp.status_code, resp.text)
except Exception as e:
    print('Error:', e)
