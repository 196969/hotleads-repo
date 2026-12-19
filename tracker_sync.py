"""tracker_sync.py — Item 619 (15 Dec 2026): one record for HOT Leads and the BD trackers, step one — the drift between them,
measured by one command instead of by hand each evening.

  python3 tracker_sync.py "<path to a BD Tracker V3 .xlsx>" "<State name>"      # e.g. "Tennessee"
  python3 tracker_sync.py ... --json out.json                                     # the full list, for the write-back

It reads the tracker's Leads and Contacts sheets (columns found by their header names, never by position) and the state's working
and expansion pages, matches each tracker company to its HOT Leads row (by the tracker number on the row's dated tracker line, then
by the Leads Source line "HOT Leads <page> row <n>", then by exact company name), and reports, per state:
  - addresses on the page that the tracker does not hold
  - addresses on the tracker that the page does not hold (free mail stays tracker-only, and a suppressed address is withdrawn from the page, by rule; neither is counted)
  - tracker companies with no HOT Leads row
Read only: nothing is written to either side. The write-back stays a reviewed step, so a bad match is never copied into both places."""
import sys, re, json, html, glob, os, collections
import openpyxl, hashlib

FREE = ('gmail.com', 'aol.com', 'yahoo.com', 'hotmail.com', 'outlook.com', 'icloud.com')
EMAIL = re.compile(r"[A-Za-z0-9._%+'-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def norm(x):
    return re.sub(r'[^a-z0-9]', '', html.unescape(str(x or '')).lower().replace('&', 'and'))


def slug(state):
    return re.sub(r'[^a-z0-9]+', '-', state.lower()).strip('-')


def pages(state, root='.'):
    rows = []
    for p in sorted(glob.glob(os.path.join(root, slug(state) + '.html')) + glob.glob(os.path.join(root, slug(state) + '-expansion.html')) + glob.glob(os.path.join(root, slug(state) + '-archive.html'))):
        s = open(p, encoding='utf-8').read(); page = os.path.basename(p)
        i = s.find('<tbody id="tb"'); j = s.find('</tbody>', i)
        hd = [re.sub('<[^>]+>', '', h).strip() for h in re.findall(r'<th[^>]*>(.*?)</th>', s[s.rfind('<table', 0, i):i], re.S)]
        ei = hd.index('Email') if 'Email' in hd else None
        for tr in re.findall(r'<tr(?:\s[^>]*)?>.*?</tr>', s[i:j], re.S):
            tds = re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S)
            if len(tds) < 3:
                continue
            co = re.search(r'<strong>(.*?)</strong>', tds[1], re.S)
            m = EMAIL.search(re.sub('<[^>]+>', ' ', tds[ei])) if ei is not None and ei < len(tds) else None
            rows.append({'page': page, 'key': re.sub('<[^>]+>', '', tds[0]).strip(), 'co': html.unescape(re.sub('<[^>]+>', '', co.group(1) if co else tds[1])).strip(),
                         'email': m.group(0).lower() if m else '', 'body': tr})
    return rows


def col(ws, *names):
    hdr = [str(c.value or '').strip() for c in ws[1]]
    for n in names:
        if n in hdr:
            return hdr.index(n)
    return None


def suppressed(root='.'):
    try:
        E = json.load(open(os.path.join(root, 'suppression-hashed.json'))).get('entries', [])
    except Exception:
        return set()
    return {e.get('sha256') for e in E if e.get('sha256')}


def measure(xlsx, state, root='.'):
    H = pages(state, root); SUP = suppressed(root)
    h256 = lambda x: hashlib.sha256(x.encode()).hexdigest()
    if not H:
        raise SystemExit('No HOT Leads page for ' + state)
    bytrk = collections.defaultdict(list); bypos = {}; byname = collections.defaultdict(list)
    for h in H:
        for no in set(re.findall(re.escape(state) + r' BD Tracker V3, no\. (\w+),', h['body'])):
            bytrk[no].append(h)
        bypos[(h['page'], h['key'])] = h; byname[norm(h['co'])].append(h)
    wb = openpyxl.load_workbook(xlsx, read_only=True, data_only=True)
    L, C = wb['Leads'], wb['Contacts']
    ln, lc, ls = col(L, '#'), col(L, 'Company'), col(L, 'Source')
    cn, ce = col(C, 'CO_NO'), col(C, 'EMAIL')
    if None in (ln, lc, cn, ce):
        raise SystemExit('Tracker columns not found by name (Leads #, Company; Contacts CO_NO, EMAIL)')
    T = collections.defaultdict(set)
    for r in C.iter_rows(min_row=2, values_only=True):
        if r[cn] and r[ce] and '@' in str(r[ce]):
            T[str(r[cn])].add(str(r[ce]).strip().lower())
    out = collections.defaultdict(list); n = 0; retired = []; match = {}
    for r in L.iter_rows(min_row=2, values_only=True):
        no, co = r[ln], r[lc]
        if not no or not co:
            continue
        no = str(no); n += 1
        hs = [h for h in bytrk.get(no, [])]
        if not hs and ls is not None:
            m = re.match(r'HOT Leads (\S+\.html)(?: \(intake\))? row (\w+)', str(r[ls] or ''))
            h = bypos.get((m.group(1), m.group(2))) if m else None
            if h and norm(h['co'])[:6] == norm(co)[:6]:
                hs = [h]
        if not hs:
            hs = byname.get(norm(co), [])
        if not hs:
            out['tracker company with no HOT Leads row'].append({'no': no, 'company': co}); continue
        live = [h for h in hs if not h['page'].endswith('-archive.html')]
        if not live:
            retired.append({'no': no, 'company': co, 'page': hs[0]['page'], 'row': hs[0]['key']}); continue
        h = live[0]; te = T.get(no, set())
        match[no] = h
        if h['email'] and h['email'] not in te:
            out['page address the tracker does not hold'].append({'no': no, 'company': co, 'page': h['page'], 'row': h['key'], 'email': h['email'], 'tracker': sorted(te)})
        # free mail stays tracker-only by rule; a bounced or stopped address (on the hashed suppression list) is withdrawn from the page by rule
        biz = sorted(e for e in te if e.split('@')[-1] not in FREE and h256(e) not in SUP and h256(e.split('@')[-1]) not in SUP)
        if not h['email'] and biz:
            out['tracker address the page does not hold'].append({'no': no, 'company': co, 'page': h['page'], 'row': h['key'], 'tracker': biz})
    measure.retired, measure.match, measure.wb = retired, match, wb
    return n, dict(out)


def touches(xlsx, state, root='.'):
    """Sent touches (SENT_ET1..SENT_ET6 dates) on the tracker against the ledger's touches on the matched row (19 Dec 2026)."""
    measure(xlsx, state, root); match, wb = measure.match, measure.wb
    C = wb['Contacts']; hdr = [str(c.value or '').strip() for c in next(C.iter_rows(max_row=1))]
    ix = {h: i for i, h in enumerate(hdr)}
    T = collections.defaultdict(set)
    for r in C.iter_rows(min_row=2, values_only=True):
        no = str(r[ix['CO_NO']] or '')
        for k in range(1, 7):
            d = r[ix['SENT_ET%d' % k]] if 'SENT_ET%d' % k in ix else None
            if hasattr(d, 'strftime'):
                T[no].add((k, d.strftime('%Y-%m-%d')))
    L = {}
    for no, h in match.items():
        f = os.path.join(root, h['page'][:-5] + '-outreach.json')
        if f not in L:
            L[f] = dict(json.load(open(f))['rows']) if os.path.exists(f) else {}
        rec = L[f].get(h['key']) or {}
        H = {(x['n'], x['date']) for x in rec.get('touches', []) if x.get('date')}
        tw = collections.defaultdict(set)
        for k, d in T.get(no, set()):
            tw[k].add(d)
        hw = {k: d for k, d in H}
        # one record per company: a week is in step when the page's date is one of the dates the company's contacts were sent that week
        miss = sorted((k, min(ds)) for k, ds in tw.items() if hw.get(k) not in ds)
        extra = sorted((k, d) for k, d in H if d not in tw.get(k, set()))
        if miss or extra:
            yield {'no': no, 'company': h['co'], 'page': h['page'], 'row': h['key'], 'tracker_only': miss, 'page_only': extra}


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    if len(a) < 2:
        raise SystemExit(__doc__)
    if '--touches' in sys.argv:
        D = list(touches(a[0], a[1]))
        print(f'{a[1]}: touches ' + (f'differ on {len(D)} rows' if D else 'in step'))
        if '--json' in sys.argv:
            json.dump(D, open(sys.argv[sys.argv.index('--json') + 1], 'w'), indent=1)
        raise SystemExit(0)
    n, out = measure(a[0], a[1])
    if measure.retired:
        print(f'{a[1]}: {len(measure.retired)} tracker companies are retired on HOT Leads (archive) — in step by rule: ' + ', '.join(x['company'] for x in measure.retired))
    print(f'{a[1]}: {n} tracker companies read · ' + ' · '.join(f'{k}: {len(v)}' for k, v in out.items()) if out else f'{a[1]}: {n} tracker companies read · in step')
    if '--json' in sys.argv:
        p = sys.argv[sys.argv.index('--json') + 1]; json.dump(out, open(p, 'w'), indent=1)
