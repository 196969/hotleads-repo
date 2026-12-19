#!/usr/bin/env python3
"""Item 639 (19 Dec 2026): publish the private HOT Leads files into the firm's store (Supabase hl_vault) through dash-api.

Runs only in the private repository's GitHub Action. It asks GitHub for an OIDC token (audience dash-api-hl-vault); dash-api checks
GitHub's signature, the repository and the branch before anything is written, so no key is handed to anyone. Only changed files are
sent (by SHA-256), in batches under the server's size limit; files the repository no longer has are removed from the store.
Prints its measurements; exits 1 if any call fails.
"""
import os, sys, json, hashlib, base64, urllib.request
from vault_rules import kind, files

API = os.environ.get('DASH_API', 'https://dash-api-steel.vercel.app') + '/api/hooks?vault='
LIMIT = 3_200_000


def oidc():
    url, tok = os.environ.get('ACTIONS_ID_TOKEN_REQUEST_URL'), os.environ.get('ACTIONS_ID_TOKEN_REQUEST_TOKEN')
    if not url or not tok: sys.exit('no OIDC token: run inside the GitHub Action with permissions id-token: write')
    req = urllib.request.Request(url + '&audience=dash-api-hl-vault', headers={'Authorization': 'Bearer ' + tok})
    return json.load(urllib.request.urlopen(req))['value']


def call(op, payload, token):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(API + op, data=data, method='POST', headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'})
    try: return json.load(urllib.request.urlopen(req, timeout=60))
    except urllib.error.HTTPError as e: sys.exit('vault %s refused: %s %s' % (op, e.code, e.read()[:300]))


def main():
    token = oidc()
    want = {}
    for f in files():
        k = kind(f)
        if k not in ('vault', 'vault-binary'): continue
        raw = open(f, 'rb').read()
        want[f] = (raw, k == 'vault-binary')
    have = {r['path']: r['sha'] for r in call('list', {}, token).get('files', [])}
    send = [f for f, (raw, _) in want.items() if have.get(f) != hashlib.sha256(raw).hexdigest()]
    batch, size, put, sent_bytes = [], 0, 0, 0
    commit = os.environ.get('GITHUB_SHA', '')
    def flush():
        nonlocal batch, size, put, sent_bytes
        if not batch: return
        r = call('put', {'files': batch, 'commit': commit}, token); put += r.get('put', 0); sent_bytes += r.get('bytes', 0); batch, size = [], 0
    for f in send:
        raw, binary = want[f]
        body = base64.b64encode(raw).decode() if binary else raw.decode('utf-8')
        n = len(body) + 200
        if size + n > LIMIT: flush()
        batch.append({'path': f, 'body': body, 'enc': 'base64' if binary else 'utf8'}); size += n
    flush()
    gone = call('prune', {'keep': sorted(want)}, token).get('removed', []) if len(want) >= 10 else []
    print('vault · files kept %d · changed and sent %d · written %d (%d bytes) · removed %s' % (len(want), len(send), put, sent_bytes, gone))
    if put != len(send): sys.exit('vault · written %d of %d' % (put, len(send)))


if __name__ == '__main__':
    main()
