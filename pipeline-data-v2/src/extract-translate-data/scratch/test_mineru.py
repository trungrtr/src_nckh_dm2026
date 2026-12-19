import requests
import urllib3
urllib3.disable_warnings()
try:
    resp = requests.get('https://mineru.net', timeout=5, verify=False)
    print('GET https://mineru.net:', resp.status_code)
except Exception as e:
    print('Error GET https://mineru.net:', e)

try:
    resp = requests.get('https://api.mineru.net/api/v4/extract/task', timeout=5, verify=False)
    print('GET https://api.mineru.net:', resp.status_code)
except Exception as e:
    print('Error GET api.mineru.net:', e)
