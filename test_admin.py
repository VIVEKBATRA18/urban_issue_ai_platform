import urllib.request
import json

data = json.dumps({
    'email': 'admin@urbanissues.com',
    'password': 'ChangeMe@123'
}).encode('utf-8')

req = urllib.request.Request(
    'http://127.0.0.1:8000/admin/login',
    data=data,
    headers={'Content-Type': 'application/json'}
)

try:
    resp = urllib.request.urlopen(req)
    print('Status: 200')
    print('Response:', resp.read().decode('utf-8'))
except urllib.error.HTTPError as e:
    print('Status:', e.code)
    print('Response:', e.read().decode('utf-8'))