import urllib.request
import urllib.error
import json

for method, endpoint, payload in [
    ('OPTIONS', '/auth/signup', None),
    ('OPTIONS', '/auth/login', None),
    ('POST', '/auth/signup', {'name': 'Test User', 'email': 'live-test@example.com', 'password': 'password123', 'role': 'candidate'}),
    ('POST', '/auth/login', {'email': 'live-test@example.com', 'password': 'password123'}),
]:
    url = 'http://127.0.0.1:8000' + endpoint
    headers = {'Origin': 'http://localhost:3000'}
    data = None
    if method == 'POST':
        headers['Content-Type'] = 'application/json'
        data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req) as res:
            print(method, endpoint, res.status)
            print(dict(res.getheaders()))
            print(res.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        print(method, endpoint, 'HTTPError', e.code)
        print(dict(e.headers))
        print(e.read().decode('utf-8'))
    except Exception as exc:
        print(method, endpoint, 'ERROR', exc)
