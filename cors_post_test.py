import json
import urllib.request
import urllib.error

data = json.dumps({'email': 'test@example.com', 'password': 'bad'}).encode()
req = urllib.request.Request(
    'http://127.0.0.1:8000/auth/login',
    data=data,
    method='POST',
    headers={'Origin': 'http://localhost:3000', 'Content-Type': 'application/json'},
)
try:
    with urllib.request.urlopen(req) as res:
        print('status', res.status)
        print(dict(res.getheaders()))
        print(res.read().decode())
except urllib.error.HTTPError as e:
    print('error', e.code)
    print(dict(e.headers))
    print(e.read().decode())
