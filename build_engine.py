#!/usr/bin/env python3
"""build_engine.py — one engine for every HOT Leads page (15 Dec 2026).

Before this build, each of the 52 working and expansion pages carried its own copy of the same 17 script blocks (about
138 KB), and each of the 26 consoles carried its own copy of five more, so one fix was 78 edits proved identical by count.
Now the program lives in two files at the repository root:

  hl-engine.js   the market-page engine: the 17 blocks, in their original order, each in its own section, plus the
                 sections added on 15 Dec 2026 (the ledger read). The single source of the program.
  hl-console.js  the console engine: the console's own two sections, then the email, pipeline and email-control
                 sections copied byte for byte from hl-engine.js by this program (never edited by hand); the
                 hashed-list section, also copied, runs first.

Each section runs inside its own try/catch, so one section's fault cannot stop the next — the same isolation the separate
script elements gave. The market is read from the page address, as every block already did.

Usage:
  python3 build_engine.py console   regenerate hl-console.js from hl-engine.js (run after any edit to a shared section)
  python3 build_engine.py check     exit 1 if any page carries an inline engine, lacks its engine tag, or hl-console.js
                                    disagrees with hl-engine.js (the gate runs this)
"""
import re, sys, os, glob

ENGINE = 'hl-engine.js'
CONSOLE = 'hl-console.js'
FIRST = ['hashed-list']                            # shared sections that run before the console's own
SHARED = FIRST + ['dr-email', 'dr-370', 'dr-374']  # sections the console runs too, copied from the engine
TAG_ENGINE = re.compile(r'<script src="hl-engine\.js\?v=[\w.-]+"></script>')
TAG_CONSOLE = re.compile(r'<script src="hl-console\.js\?v=[\w.-]+"></script>')
SEC = re.compile(r'/\*@@ section (\S+) @@\*/\n(.*?)\n/\*@@ end \1 @@\*/', re.S)


def markets():
    return sorted({os.path.basename(p)[:-len('-expansion.html')] for p in glob.glob('*-expansion.html')})


def sections(path):
    return [(m.group(1), m.group(0)) for m in SEC.finditer(open(path, encoding='utf-8').read())]


def wrap(name, body):
    return ('/*@@ section %s @@*/\ntry{\n%s\n}catch(__e){try{console.error("HOT Leads engine, section %s:",__e)}catch(_){}}\n/*@@ end %s @@*/'
            % (name, body, name, name))


def console_text():
    eng = dict(sections(ENGINE))
    own = [s for n, s in sections(CONSOLE) if n not in SHARED]
    head = open(CONSOLE, encoding='utf-8').read().split('/*@@ section ', 1)[0]
    return head + '\n'.join([eng[n] for n in FIRST] + own + [eng[n] for n in SHARED if n not in FIRST]) + '\n'


def check():
    bad = []
    for m in markets():
        for f in (m + '.html', m + '-expansion.html'):
            t = open(f, encoding='utf-8').read()
            inline = [s for s in re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', t, re.S) if s.strip()]
            if len(TAG_ENGINE.findall(t)) != 1: bad.append((f, 'engine tag count %d' % len(TAG_ENGINE.findall(t))))
            if inline: bad.append((f, '%d inline script block(s)' % len(inline)))
        c = 'console-' + m + '.html'
        t = open(c, encoding='utf-8').read()
        inline = [s for s in re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', t, re.S) if s.strip()]
        if len(TAG_CONSOLE.findall(t)) != 1: bad.append((c, 'console tag count %d' % len(TAG_CONSOLE.findall(t))))
        if inline: bad.append((c, '%d inline script block(s)' % len(inline)))
    if open(CONSOLE, encoding='utf-8').read() != console_text():
        bad.append((CONSOLE, 'shared sections disagree with hl-engine.js — run: python3 build_engine.py console'))
    n = len(markets())
    print('engine · %d market and expansion pages on hl-engine.js · %d consoles on hl-console.js · %d section(s) in the engine · %d fault(s)'
          % (2 * n, n, len(sections(ENGINE)), len(bad)) + (' · %s' % bad[:6] if bad else ''))
    return not bad


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'console':
        txt = console_text(); open(CONSOLE, 'w', encoding='utf-8').write(txt); print('hl-console.js regenerated from hl-engine.js')
    elif cmd == 'check':
        sys.exit(0 if check() else 1)
    else:
        print(__doc__); sys.exit(2)
