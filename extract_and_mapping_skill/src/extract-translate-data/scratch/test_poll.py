import os, requests
from dotenv import load_dotenv
load_dotenv()
api_key = os.getenv('MINERU_API_KEY')
task_id = 'eadc23de-00fe-4cb7-98e6-e06d45796748'
url = f'https://mineru.net/api/v4/extract/task/{task_id}'
headers = {'Authorization': f'Bearer {api_key}'}
print(requests.get(url, headers=headers, verify=False).text)
