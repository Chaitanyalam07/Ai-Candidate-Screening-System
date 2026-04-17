import json
import urllib.request
import urllib.error

for endpoint in ['/auth/signup', '/auth/login']:
    url = f'http://127.0.0.1:8000{endpoint}'
    payload = {'name':'Live Test User', 'email':'live-test@example.com', 'password':'password123', 'role':'candidate'} if endpoint.endswith('/signup') else {'email':'live-test@example.com','password':'password123'}
    data = json.dumps(payload).encode('utf-8')
    headers = {'Origin':'http://localhost:3000','Content-Type':'application/json'}
    req = urllib.request.Request(url, data=data, method='POST', headers=headers)
    try:
        with urllib.request.urlopen(req) as res:
            print(endpoint, res.status)
            print(dict(res.getheaders()))
            print(res.read().decode())
    except urllib.error.HTTPError as e:
        print(endpoint, 'HTTPError', e.code)
        print(dict(e.headers))
        print(e.read().decode())
    except Exception as exc:
        print(endpoint, 'ERROR', exc)
