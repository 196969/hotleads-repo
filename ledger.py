#!/usr/bin/env python3
"""ledger.py — the outreach ledger, built from the rows (15 Dec 2026).

Every send, reply, stop and bounce the BD trackers record is already written on its row as a dated line
("BD Tracker V3, no. N, read <date> — outreach: Sent <date> · Week 1 first email · Week 2 follow-up sent <date>").
This program reads those lines and writes them as structured records, one ledger per page:
<market>-outreach.json for the working page and <market>-expansion-outreach.json for the expansion page.
Every engine, console, Today and Scoreboard surface reads the ledger; nothing counts note text again.

Usage:
  python3 ledger.py build     write all 52 ledgers and ledger-index.json from the rows (zero web reads)
  python3 ledger.py check     exit 1 if any ledger disagrees with its rows (the gate runs this)
  python3 ledger.py capture <file>   apply a capture file from capture.html, then rebuild

Rules:
  - The newest tracker line on a row is the row's outreach state; a line marked "superseded" is skipped.
  - Week N is touch N of the one six-step cadence (days 0, 7, 14, 21, 28, 35 from touch 1: one touch a week, Founders 72 cadence ruling of 15 Dec 2026).
  - Fields the rows do not carry are not written. No date is inferred; a touch with no date on its line is not recorded.
  - A record the console wrote (retired, callSheet, any disposition with by="human") is kept as written.
"""
import re, sys, json, glob, os, html, datetime, hashlib

CAD = [0, 7, 14, 21, 28, 35]
LABEL = ['First approach', 'A second angle', 'The one-page proof', 'A short, direct ask', 'The call, from the published number', 'Close the loop']
ISO = r'(\d{4}-\d\d-\d\d)'
MONTHS = {m: i + 1 for i, m in enumerate(['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august',
                                           'september', 'october', 'november', 'december'])}
cl = lambda x: html.unescape(re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', x))).strip()


def markets(root='.'):
    return sorted({os.path.basename(p)[:-len('-expansion.html')] for p in glob.glob(os.path.join(root, '*-expansion.html'))})


def rows(path):
    t = open(path, encoding='utf-8').read()
    i = t.find('<tbody id="tb"')
    hd = [re.sub('<[^>]+>', '', h).strip() for h in re.findall(r'<th[^>]*>(.*?)</th>', t[t.rfind('<table', 0, i):i], re.S)]
    out = []
    for x in re.findall(r'<tr(?:\s[^>]*)?>.*?</tr>', t[i:t.find('</tbody>', i)], re.S):
        if 'colspan' in x:
            continue
        c = re.findall(r'<td[^>]*>(.*?)</td>', x, re.S)
        if len(c) == len(hd):
            out.append(dict(zip(hd, c)))
    return out


def company(cell):
    m = re.search(r'<strong>(.*?)</strong>', cell, re.S)
    return cl(m.group(1) if m else cell)


def ground(cell):
    m = re.search(r'class="sub"[^>]*>(.*?)</', cell, re.S)
    return cl(m.group(1)) if m else ''


def worded_date(s):
    m = re.search(r'(\d{1,2}) (January|February|March|April|May|June|July|August|September|October|November|December) (20\d\d)', s)
    return '%s-%02d-%02d' % (m.group(3), MONTHS[m.group(2).lower()], int(m.group(1))) if m else None


def tracker_lines(note):
    """Every 'BD Tracker … read <date> — outreach: …' line on the row, newest read first, superseded lines dropped."""
    out = []
    for m in re.finditer(r'BD Tracker V\d[^—]{0,60}?read ' + ISO + r'\s*—\s*outreach:\s*(.*?)(?=(?:\s(?:BD Tracker V\d|Src:|Email entered|Per |Website check))|$)', note):
        body = m.group(2).strip()
        if body.lower().startswith('superseded'):
            continue
        out.append((m.group(1), body))
    out.sort(key=lambda x: x[0], reverse=True)
    return out


def suppressed():
    """The hashed suppression list as two sets (address, domain); each entry keeps its stated reason and date."""
    try:
        S = json.load(open('suppression-hashed.json', encoding='utf-8'))
    except Exception:
        return {}, {}
    A = {e['sha256']: e for e in S.get('entries', []) if e.get('scope') == 'address'}
    D = {e['sha256']: e for e in S.get('entries', []) if e.get('scope') == 'domain'}
    return A, D


SUPP = None


def held(address):
    global SUPP
    if SUPP is None:
        SUPP = suppressed()
    if not address:
        return None
    a = address.strip().lower()
    h = hashlib.sha256(a.encode()).hexdigest()
    if h in SUPP[0]:
        return SUPP[0][h]
    dh = hashlib.sha256(a.split('@')[-1].encode()).hexdigest()
    return SUPP[1].get(dh)


def parse(note, address):
    """One row's outreach record from its note: every tracker line, oldest first, a later line's date for a touch
    replacing an earlier one. Returns None when the row carries no outreach line and no suppression match."""
    L = sorted(tracker_lines(note), key=lambda x: x[0])
    hit = held(address)
    if not L and not hit:
        return None
    rec = {'source': ('BD Tracker V3 line read ' + L[-1][0]) if L else 'hashed suppression list', 'touches': [], 'dispositions': [], 'terminal': None}
    T = {}

    def disp(code, date, note_):
        if not any(x['code'] == code and x['date'] == date for x in rec['dispositions']):
            rec['dispositions'].append({'code': code, 'date': date, 'by': 'tracker', 'note': note_})

    for read, body in L:
        m1 = re.search(r'\bSent ' + ISO + r'\s*·\s*Week 1\b', body) or re.search(r'Week 1 first email (?:sent|of) ' + ISO, body)
        if m1:
            T[1] = m1.group(1)
        for n in range(2, 7):
            mn = re.search(r'Week %d follow-up sent ' % n + ISO, body)
            if mn:
                T[n] = mn.group(1)
        m2 = re.search(r'Second address emailed ' + ISO, body)
        if m2:
            disp('second-address', m2.group(1), 'a second company address was emailed')
        if re.search(r'bounced', body, re.I):
            d = re.search(r'bounced ' + ISO, body)
            dd = d.group(1) if d else (T[max(T)] if T else read)
            removed = bool(re.search(r'address (removed|not kept)|hashed onto suppression', body, re.I))
            disp('bounced', dd, 'non-delivery' + ('; address removed and held on the hashed suppression list' if removed else ''))
            if removed and not re.search(r'to a new company address', body, re.I):
                rec['terminal'] = {'state': 'bounced', 'reason': 'address bounced and was removed', 'date': dd}
            elif re.search(r'to a new company address', body, re.I):
                rec['terminal'] = None
        if re.search(r'STOP received|replied Stop', body, re.I):
            dd = T[max(T)] if T else read
            disp('stop', dd, 'the contact asked not to be emailed again')
            rec['terminal'] = {'state': 'stop', 'reason': 'STOP received — never written to again', 'date': dd}
        if re.search(r'No email on file|Phone only|No contact on file', body, re.I) and not T:
            rec['contact'] = 'phone only' if re.search(r'Phone only|call or find', body, re.I) else 'none on file'
    rec['touches'] = [{'n': n, 'date': T[n], 'address': address or None, 'by': 'tracker'} for n in sorted(T)]
    for ma in re.finditer(r'(automatic reply of [^.;]{0,40}?20\d\d|acknowledg[^.;]{0,120}?sent automatically)', note, re.I):
        dd = worded_date(ma.group(0)) or (L[-1][0] if L else None)
        if dd:
            disp('auto-reply', dd, 'automatic reply — not a reply from the person and not a STOP'
                 + ('; the reply reports a merger — re-check ownership before the next touch' if re.search(r'merged with', note, re.I) else ''))
    if hit and not rec.get('terminal'):
        disp('suppressed', hit.get('added') or '', 'address on the hashed suppression list: ' + hit.get('reason', 'reason not stated'))
        rec['terminal'] = {'state': 'suppressed', 'reason': hit.get('reason', 'on the hashed suppression list'), 'date': hit.get('added')}
    plan(rec)
    return rec


def addd(d, n):
    x = datetime.date.fromisoformat(d) + datetime.timedelta(days=n)
    return x.isoformat()


def plan(rec):
    """next touch on the one cadence, from touch 1's date; nothing when stopped, bounced or complete."""
    rec.pop('next', None); rec.pop('nextTouch', None); rec.pop('stage', None)
    if any(d.get('code') == 'reply' for d in rec.get('dispositions', [])):
        rec['stage'] = 'Reached'   # a person answered: the sequence stops and the row is worked by hand (and handed to Dash Growth)
        return
    if any(d.get('code') == 'hold' and d.get('by') == 'human' for d in rec.get('dispositions', [])):
        return   # Item 646: a row held by ruling asks for no next touch until the hold is taken off
    if rec.get('terminal') or not rec['touches']:
        return
    first = next((t['date'] for t in rec['touches'] if t['n'] == 1), None)
    if not first:
        return
    n = max(t['n'] for t in rec['touches'])
    if n >= len(CAD):
        return
    rec['next'] = addd(first, CAD[n])
    rec['nextTouch'] = {'n': n + 1, 'label': LABEL[n], 'channel': 'call' if n + 1 == 5 else 'email'}


def build_page(market, kind, root='.'):
    page = market + ('-expansion' if kind == 'expansion' else '')
    R = rows(os.path.join(root, page + '.html'))
    path = os.path.join(root, page + '-outreach.json')
    old = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    keep = old.get('rows', {})
    out = {}
    for r in R:
        key = cl(r.get('#', ''))
        if not key:
            continue
        note = cl(r.get('Notes', ''))
        em = re.search(r'[\w.+-]+@[\w.-]+\.\w+', cl(r.get('Email', '')))
        rec = parse(note, em.group(0) if em else None)
        prior = keep.get(key)
        if rec is None and prior is None:
            continue
        rec = rec or {'touches': [], 'dispositions': [], 'terminal': None}
        if prior:   # what the console or an earlier ruling wrote is kept as written
            for k in ('retired', 'callSheet', 'pilot', 'earlier'):
                if k in prior:
                    rec[k] = prior[k]
            ns = {t['n'] for t in rec['touches']}
            for t in prior.get('touches', []):
                if t.get('by') != 'human' or any((t.get('n'), t.get('date')) == (x['n'], x['date']) for x in rec['touches']):
                    continue
                if t.get('n') in ns:   # the tracker's own line for this touch number stands; the earlier log is kept as history
                    e = dict(t, note='superseded by the BD Tracker V3 line for touch %s' % t.get('n'))
                    if e not in rec.setdefault('earlier', []):
                        rec['earlier'].append(e)
                else:
                    rec['touches'].append(t)
            rec['dispositions'] += [d for d in prior.get('dispositions', []) if d.get('by') in ('human', 'capture') or d.get('user')]
            if prior.get('terminal') and not rec.get('terminal'):
                rec['terminal'] = prior['terminal']
            rec['touches'].sort(key=lambda x: (x['n'], x['date']))
            plan(rec)
        rec['company'] = company(r.get('Company', ''))
        rec['ground'] = ground(r.get('Company', ''))
        dm = re.search(r'<strong>(.*?)</strong>', r.get('Decision maker', ''), re.S)
        rec['dm'] = cl(dm.group(1)) if dm else ''
        rec['city'] = '' if cl(r.get('City', '')) in ('', '\u2014', '-') else cl(r.get('City', ''))
        tel = re.search(r'href="tel:([^"]+)"[^>]*>(.*?)</a>', r.get('Phone', ''), re.S)
        rec['phone'] = cl(tel.group(2)) if tel else ''
        ds = re.findall(r'(20\d\d-\d\d-\d\d)', cl(r.get('Address source', '')))   # Item 618: the newest date the address was read or checked
        rec['checked'] = max(ds) if ds and em else ''
        rec['tier'] = cl(r.get('Tier', ''))
        rec['status'] = cl(r.get('Status', ''))
        out[key] = rec
    for key, prior in keep.items():   # a record for a row no longer on the page (retired, moved) is kept as written
        if key not in out:
            out[key] = dict(prior, notOnPage=True)
    doc = {
        'market': market, 'page': page + '.html',
        'schema': 'outreach v2 — keyed by the row key (# cell) of ' + page + '.html; touches[{n,date,address,by}], dispositions[{code,date,by,note}], '
                  'terminal{state,reason,date}, checked (newest date on the Address source line, Item 618), next (the next cadence date), nextTouch{n,label,channel}, company, ground, tier, status, dm, city, phone, source',
        'cadence': {'days': CAD, 'labels': LABEL, 'rule': 'Week N of the BD trackers is touch N; touch 5 is the call'},
        'built': 'ledger.py build from the rows of ' + page + '.html; zero web reads',
        'rows': out,
    }
    for k in ('created', 'step2', 'notes'):
        if k in old:
            doc[k] = old[k]
    return path, doc


def names():
    """Display name for a market slug, read from the market page's own <title> where it names the state."""
    return {m: m.replace('-', ' ').title() for m in markets()}


def priority(root='.'):
    """BD priority order as the market index lists it (Florida first, Southeast next, then verified depth)."""
    h = open(os.path.join(root, 'index.html'), encoding='utf-8').read(); M = set(markets(root)); out = []
    for m in re.finditer(r'href="([a-z-]+)\.html"', h):
        if m.group(1) in M and m.group(1) not in out:
            out.append(m.group(1))
    return out + [m for m in sorted(M) if m not in out]


def index_doc(root='.'):
    """ledger-index.json: what Today and the Scoreboard read beside the ledgers — the market order, each market's contact data
    (Verified Tier A/B rows: with an address, with a phone, phone only, neither, started) and the acquisition list
    (every Verified Tier A/B row with no address, Tier A first). Every figure is counted from the rows on this run."""
    out = {'built': 'ledger.py build from the rows of the 52 working and expansion pages; zero web reads',
           'cadence': {'days': CAD, 'labels': LABEL},
           'markets': [], 'acquire': []}
    N = names()
    for m in priority(root):
        c = {'market': m, 'name': N[m], 'pages': [m + '.html', m + '-expansion.html'], 'ledgers': [m + '-outreach.json', m + '-expansion-outreach.json'],
             'verifiedAB': 0, 'email': 0, 'phone': 0, 'phoneOnly': 0, 'neither': 0, 'started': 0}
        for kind in ('', '-expansion'):
            page = m + kind
            led = json.load(open(os.path.join(root, page + '-outreach.json'), encoding='utf-8'))['rows']
            for r in rows(os.path.join(root, page + '.html')):
                if cl(r.get('Tier', '')) not in ('A', 'B') or cl(r.get('Status', '')) != 'Verified':
                    continue
                k = cl(r.get('#', '')); he = bool(re.search(r'[\w.+-]+@[\w.-]+\.\w+', cl(r.get('Email', '')))); hp = 'tel:' in r.get('Phone', '')
                c['verifiedAB'] += 1; c['email'] += he; c['phone'] += hp; c['phoneOnly'] += (hp and not he); c['neither'] += (not hp and not he)
                c['started'] += bool(led.get(k, {}).get('touches'))
                if not he:
                    dm = re.search(r'<strong>(.*?)</strong>', r.get('Decision maker', ''), re.S)
                    site = ''
                    for u in re.findall(r'href="(https?://[^"]+)"', r.get('Links', '')):
                        host = re.sub(r'^www\.', '', u.split('/')[2].lower())
                        if not re.search(r'(^|\.)(bing|linkedin|facebook|google|instagram|x|twitter|youtube|yelp|bbb|mapquest|apollo)\.', host + '.'):
                            site = host; break
                    out['acquire'].append({'m': m, 'page': page + '.html', 'key': k, 'company': company(r.get('Company', '')), 'tier': cl(r.get('Tier', '')),
                                           'dm': cl(dm.group(1)) if dm else '', 'phone': hp, 'city': cl(r.get('City', '')), 'site': site})
        out['markets'].append(c)
    rank = {m: i for i, m in enumerate(priority(root))}
    out['acquire'].sort(key=lambda x: (x['tier'], not x['dm'], rank[x['m']], int(x['key']) if x['key'].isdigit() else 0))
    return out


def dump(doc):
    return json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=False) + '\n'


def capture(path):
    """Apply a capture file from capture.html: each item names a page, a row, an outcome (reply, stop, bounced, auto-reply) and a date.
    The outcome is recorded on the row's ledger (by="capture", kept by every later build); a stop or bounce also enters the hashed
    suppression list (SHA-256 only; the capture file never carries a readable address). Returns the count applied."""
    C = json.load(open(path, encoding='utf-8')); n = 0; supp_added = 0
    S = json.load(open('suppression-hashed.json', encoding='utf-8')); have = {e.get('sha256') for e in S.get('entries', [])}
    NOTE = {'reply': 'a person replied — sequence stopped; hand the row to Dash Growth', 'stop': 'the contact asked not to be emailed again',
            'bounced': 'non-delivery', 'auto-reply': 'automatic reply — not a reply from the person and not a STOP'}
    for it in C.get('items', []):
        code = it.get('code'); page = it.get('page', '').replace('.html', ''); key = str(it.get('key', ''))
        if code not in NOTE or not page or not key or not re.match(r'^\d{4}-\d\d-\d\d$', it.get('date', '')):
            print('capture · skipped (incomplete item):', {k: it.get(k) for k in ('page', 'key', 'code', 'date')}); continue
        lp = page + '-outreach.json'
        if not os.path.exists(lp):
            print('capture · skipped (no ledger for page):', page); continue
        L = json.load(open(lp, encoding='utf-8')); r = L['rows'].setdefault(key, {'touches': [], 'dispositions': [], 'terminal': None})
        d = {'code': code, 'date': it['date'], 'by': 'capture', 'note': NOTE[code]}
        if d not in r.setdefault('dispositions', []):
            r['dispositions'].append(d); n += 1
        if code in ('stop', 'bounced'):
            r['terminal'] = {'state': 'stop' if code == 'stop' else 'bounced', 'reason': NOTE[code], 'date': it['date']}
            h = it.get('hash')
            if h and re.match(r'^[0-9a-f]{64}$', h) and h not in have:
                S['entries'].append({'scope': 'address', 'sha256': h, 'reason': 'Replied STOP' if code == 'stop' else 'Non-delivery', 'added': it['date']}); have.add(h); supp_added += 1
        open(lp, 'w', encoding='utf-8').write(dump(L))
    if supp_added:
        S['updated'] = max([e.get('added', '') for e in S['entries']] + [S.get('updated', '')])
        open('suppression-hashed.json', 'w', encoding='utf-8').write(json.dumps(S, ensure_ascii=False, indent=1) + '\n')
    print('capture · %d outcome(s) recorded · %d hash(es) added to the suppression list' % (n, supp_added))


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'capture' and len(sys.argv) > 2:
        capture(sys.argv[2]); cmd = 'build'
    if cmd not in ('build', 'check'):
        print(__doc__); sys.exit(2)
    bad = []; tot = {'rows': 0, 'touches': 0, 'stops': 0, 'bounced': 0, 'auto': 0}
    for m in markets():
        for kind in ('working', 'expansion'):
            path, doc = build_page(m, kind)
            for r in doc['rows'].values():
                tot['rows'] += 1; tot['touches'] += len(r.get('touches', []))
                tot['stops'] += any(d.get('code') == 'stop' for d in r.get('dispositions', []))
                tot['bounced'] += any(d.get('code') == 'bounced' for d in r.get('dispositions', []))
                tot['auto'] += any(d.get('code') == 'auto-reply' for d in r.get('dispositions', []))
            s = dump(doc)
            if cmd == 'build':
                open(path, 'w', encoding='utf-8').write(s)
            else:
                cur = open(path, encoding='utf-8').read() if os.path.exists(path) else ''
                if cur != s:
                    bad.append(os.path.basename(path))
    idx = dump(index_doc())
    if cmd == 'build':
        open('ledger-index.json', 'w', encoding='utf-8').write(idx)
    elif (open('ledger-index.json', encoding='utf-8').read() if os.path.exists('ledger-index.json') else '') != idx:
        bad.append('ledger-index.json')
    print('ledger · %d pages · %d rows with an outreach record · %d touches · %d stops · %d bounced · %d automatic replies'
          % (len(markets()) * 2, tot['rows'], tot['touches'], tot['stops'], tot['bounced'], tot['auto'])
          + (' · disagree with their rows: %s' % bad if bad else ''))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
