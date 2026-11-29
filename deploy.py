"""Deploy to Vercel as https://ambienthours.vercel.app (no CLI or Node needed).

  python deploy.py

Uploads site/* as the static site (public/) and vercel/middleware.js, the passcode gate.
Token: the VERCEL_TOKEN environment variable, or the file ~/.vercel-token
(create one at https://vercel.com/account/tokens). Never commit the token.
To set or change the sign-in code, also pass PARTY_CODE=1234 (stored on Vercel, not in the repo).
"""
import base64, json, os, sys, time, urllib.request, urllib.error

PROJECT = 'ambienthours'
ROOT = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(ROOT, 'site')
API = 'https://api.vercel.com'

def token():
    t = os.environ.get('VERCEL_TOKEN')
    if not t:
        p = os.path.expanduser('~/.vercel-token')
        if os.path.exists(p):
            t = open(p, encoding='utf8').read().strip()
    if not t:
        sys.exit('No token: set VERCEL_TOKEN or put it in ~/.vercel-token')
    return t

def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={'Authorization': 'Bearer ' + TOKEN, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e:
        sys.exit(f'{method} {path} -> {e.code}: {e.read().decode(errors="replace")}')

def b64(path):
    return base64.b64encode(open(path, 'rb').read()).decode()

TOKEN = token()

code = os.environ.get('PARTY_CODE', '').strip()
if code:
    if not (code.isdigit() and len(code) == 4):
        sys.exit('PARTY_CODE must be 4 digits')
    call('POST', f'/v10/projects/{PROJECT}/env?upsert=true',
         {'key': 'PARTY_CODE', 'value': code, 'type': 'encrypted', 'target': ['production', 'preview']})
    print('sign-in code set on Vercel')

files = [{'file': 'middleware.js', 'encoding': 'base64', 'data': b64(os.path.join(ROOT, 'vercel', 'middleware.js'))}]
for name in sorted(os.listdir(DOCS)):
    path = os.path.join(DOCS, name)
    if os.path.isfile(path) and not name.startswith('.'):
        files.append({'file': 'public/' + name, 'encoding': 'base64', 'data': b64(path)})

d = call('POST', '/v13/deployments?skipAutoDetectionConfirmation=1', {
    'name': PROJECT, 'target': 'production', 'files': files,
    'projectSettings': {'framework': None, 'buildCommand': None, 'installCommand': None, 'outputDirectory': 'public'}})
print('uploaded', len(files), 'files; deployment', d['id'])

for _ in range(90):
    d = call('GET', f'/v13/deployments/{d["id"]}')
    if d.get('readyState') in ('READY', 'ERROR', 'CANCELED'):
        break
    time.sleep(2)
print('state', d.get('readyState'), d.get('errorMessage') or '')
print('aliases', d.get('alias'))
