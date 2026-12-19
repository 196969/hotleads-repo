#!/usr/bin/env python3
"""Item 639 (19 Dec 2026): build the public HOT Leads site from the private working copy.

Usage: python3 make_public.py <public-repo-folder>
Every file kept behind the sign-in becomes a stand-in: a page becomes a small page that loads hl-gate.js (sign in, then the real page
from the firm's store); a data file becomes a short note; a report is left out. Everything public (the program, the marketing pages,
images, the hashed suppression list, the method documents) is copied as it is. Files in the public folder that the private copy no
longer has are removed, so the public site never keeps an old copy. The .git folder and the private repository's workflows are
never touched or copied.
"""
import os, sys, re, shutil, html
from vault_rules import kind, files

STUB = ('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta name="robots" content="noindex,nofollow"><title>{title}</title></head>\n'
        '<body style="margin:0;background:#0d1526;color:#e9e9ed"><div id="hlGate"></div><script src="hl-gate.js?v=639"></script></body></html>\n')
NOTE = '{"note":"Kept behind DashRite Advisory\'s sign-in. Open HOT Leads and sign in to read it."}\n'
KEEP_IN_PUBLIC = {'.git', 'CNAME', '.nojekyll'}


def title(path):
    m = re.search(r'<title>(.*?)</title>', open(path, encoding='utf-8', errors='replace').read(4000), re.S)
    return html.escape(html.unescape(m.group(1).strip()) if m else 'DashRite HOT Leads', quote=False)


def main(dest):
    if not os.path.isdir(os.path.join(dest, '.git')): sys.exit('not a repository folder: ' + dest)
    made = {'stand-in page': 0, 'stand-in data': 0, 'copied': 0, 'left out': 0}
    want = set()
    for f in files():
        k = kind(f)
        if k == 'skip': continue
        if k == 'vault-binary': made['left out'] += 1; continue
        want.add(f); out = os.path.join(dest, f)
        if k == 'public': shutil.copyfile(f, out); made['copied'] += 1
        elif f.endswith('.html'): open(out, 'w', encoding='utf-8').write(STUB.format(title=title(f))); made['stand-in page'] += 1
        else: open(out, 'w', encoding='utf-8').write(NOTE if f.endswith('.json') else 'Kept behind DashRite Advisory\'s sign-in.\n'); made['stand-in data'] += 1
    removed = []
    for f in os.listdir(dest):
        p = os.path.join(dest, f)
        if f in KEEP_IN_PUBLIC or f in want: continue
        if os.path.isdir(p):
            if f == '.github': shutil.rmtree(p); removed.append(f + '/')
            continue
        os.remove(p); removed.append(f)
    print('public · ' + ' · '.join('%s %d' % kv for kv in made.items()) + ' · removed %d %s' % (len(removed), removed[:12]))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else sys.exit(__doc__))
