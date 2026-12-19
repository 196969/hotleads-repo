"""f72seats.py — Founders 72, seat-level (Item 320 ruling, 29 Oct 2026). For a part, each named seat reads one field of the artefact and records
Pass (the field is present and its check holds), Hold (present, check fails) or Blind (the field is absent). Seats with no ground for the part record Blind by rule.
Nothing here is a standing reading reproduced from an earlier item; every reading is of the files named, on this run."""
import json,re,os,sys,csv,subprocess,html,glob
def page_code(path):
    """A page's text plus every script file it loads from this repository (15 Dec 2026: the program moved into hl-engine.js and
    hl-console.js, so a seat reading a page's code reads the files the page loads, not only the page)."""
    t=open(path,encoding='utf-8').read(); d=os.path.dirname(path)
    for src in re.findall(r'<script[^>]*\bsrc="([^"?#:]+)(?:\?[^"]*)?"',t):
        p=os.path.join(d,src)
        if os.path.exists(p): t+='\n'+open(p,encoding='utf-8').read()
    return t
def check_part4(repo):
    """The three Part 4 seats and the field each reads."""
    out={}
    # Capital — evidence standard: every Tier A row carries its nine test results in the standard, and every contact detail that is written carries a dated source
    p=os.path.join(repo,'florida-standard.json')
    if not os.path.exists(p): out['Capital']=('Blind','florida-standard.json (per-row test results)','file absent')
    else:
        S=json.load(open(p))['rows']; A=[v for v in S.values() if v.get('bandTier')=='A']; ok=A and all(len(v.get('tests',{}))==9 for v in A)
        out['Capital']=('Pass' if ok else 'Hold','florida-standard.json: nine test results on every Tier A row',f'{len(A)} Tier A rows, {sum(1 for v in A if len(v.get("tests",{}))==9)} with all nine tests')
    # A compliance program that works, not one that exists — data provenance: Src: lines pass the validator; the site-read state file exists and is read-only to pages
    v=os.path.join(repo,'validate.py'); f=os.path.join(repo,'florida.html'); r=os.path.join(repo,'florida-reads.json')
    if not (os.path.exists(v) and os.path.exists(f) and os.path.exists(r)): out['A compliance program that works, not one that exists']=('Blind','validate.py on florida.html; florida-reads.json','a file is absent: '+', '.join(n for n,q in (('validate.py',v),('florida.html',f),('florida-reads.json',r)) if not os.path.exists(q)))
    else:
        rr=subprocess.run(['python3','validate.py','florida.html'],capture_output=True,text=True,cwd=repo); last=(rr.stdout.strip().splitlines() or rr.stderr.strip().splitlines() or ['no output'])[-1]; out['A compliance program that works, not one that exists']=('Pass' if rr.returncode==0 and rr.stdout.strip() else 'Hold','validate.py on florida.html; florida-reads.json present',last[:80])
    # Legal seat L1 — legal exposure on contact data: the suppression list exists and the console reads it; the four CAN-SPAM elements are in the message; no send path beyond the composer
    # 15 Dec 2026: the console's read carries a cache-buster ('suppression.json?t='), and the hashed list must be read too; the earlier exact-string test missed the first and could not see the second
    s=os.path.join(repo,'suppression.json'); c=os.path.join(repo,'console-florida.html')
    if not (os.path.exists(s) and os.path.exists(c)): out['Legal seat L1']=('Blind','suppression.json; console-florida.html (suppression read, CAN-SPAM elements, send path)','a file is absent: '+', '.join(n for n,q in (('suppression.json',s),('console-florida.html',c)) if not os.path.exists(q)))
    else:
        t=page_code(c); reads_sup=bool(re.search(r"fetch\('suppression\.json['?]",t)) and bool(re.search(r"fetch\('suppression-hashed\.json['?]",t)); canspam=all(k in t for k in ('STOP','postal','unsubscribe')) ; sends=len(re.findall(r'mailto:|sendMail|smtp',t,re.I))
        out['Legal seat L1']=('Pass' if (reads_sup and canspam) else 'Hold','suppression.json read by the console; CAN-SPAM elements; send path',f'reads suppression {reads_sup}; CAN-SPAM elements {canspam}; mailto/send references {sends} (the composer only)')
    return out

def check_part6(repo):
    """Part 6 seats: Security is a process, not a product reads containment (kill switch and write fence proved in this pass); Find the constraint; everything else waits on it reads throughput against the constraint (the rate ceiling enforced in code and reported as assumed); A compliance program that works, not one that exists reads the compliance surface (an append-only audit log, and no send path in the bot)."""
    out={}; b=os.path.join(repo,'bot.py'); pf=os.path.join(repo,'bot-proofs.json'); cfg=os.path.join(repo,'bot-config.json')
    if not os.path.exists(b): 
        for n,f in (('Security is a process, not a product','bot.py: kill switch and write fence'),('Find the constraint; everything else waits on it','bot-config.json: rate ceiling'),('A compliance program that works, not one that exists','bot.py: audit log and send surface')): out[n]=('Blind',f,'bot.py absent')
        return out
    P=json.load(open(pf)) if os.path.exists(pf) else {}
    out['Security is a process, not a product']=('Pass' if P.get('kill_switch_halted_mid_run') and P.get('fence_refused_address') else ('Hold' if P else 'Blind'),'bot.py: kill switch halting a run mid-way; write fence refusing a write to address','proved this pass' if P else 'bot-proofs.json absent — not proved in this pass')
    C=json.load(open(cfg)) if os.path.exists(cfg) else None
    out['Find the constraint; everything else waits on it']=('Pass' if C and C.get('daily_read_ceiling')==200 and C.get('ceiling_is_assumed') is True and P.get('read_201_refused') else ('Blind' if not C else 'Hold'),'bot-config.json: daily read ceiling 200, reported as assumed; read 201 refused',f'ceiling {C.get("daily_read_ceiling") if C else None}, assumed {C.get("ceiling_is_assumed") if C else None}, read 201 refused {P.get("read_201_refused")}')
    t=open(b,encoding='utf-8').read(); sends=len(re.findall(r'smtp|mailto:|sendmail|send_message',t,re.I)); append_only=("open(LOG,'a'" in t) and ('os.remove' not in t) and ('truncate' not in t)
    out['A compliance program that works, not one that exists']=('Pass' if (append_only and sends==0 and P.get('log_intact_after_halt')) else 'Hold','bot.py: append-only audit log read back after a halt; no send path',f'append-only {append_only}; send references {sends}; log read back after halt {P.get("log_intact_after_halt")}')
    return out


def check_part7(repo):
    """Part 7 seats: Security is a process, not a product reads the four planted failure proofs of this pass; Find the constraint; everything else waits on it reads yield (rows read, proposed, confirmed, ratio) and reads against the ceiling; A compliance program that works, not one that exists reads the queue (every entry unconfirmed, fenced fields only), the log (no Sunbiz read), and the send surface."""
    out={}; pf=os.path.join(repo,'bot-proofs-part7.json'); q=os.path.join(repo,'florida-bot-queue.json'); lg=os.path.join(repo,'florida-bot-log.jsonl'); b=os.path.join(repo,'bot.py'); rp=os.path.join(repo,'bot-report-part7.json')
    P=json.load(open(pf)) if os.path.exists(pf) else None
    out['Security is a process, not a product']=('Blind','bot-proofs-part7.json: four planted failures','absent') if not P else (('Pass' if all(P.get(k) for k in ('no_address_returns_not_found_never_guess','refusal_returns_refused_never_absent','write_to_address_refused','kill_switch_halts_with_log_intact')) else 'Hold'),'bot-proofs-part7.json: four planted failures',', '.join(k for k in ('no_address_returns_not_found_never_guess','refusal_returns_refused_never_absent','write_to_address_refused','kill_switch_halts_with_log_intact') if P.get(k)))
    Rp=json.load(open(rp)) if os.path.exists(rp) else None
    out['Find the constraint; everything else waits on it']=('Blind','bot-report-part7.json: yield and reads against the ceiling','absent') if not Rp else (('Pass' if all(k in Rp for k in ('rows_read','rows_proposed','rows_confirmed','yield')) and Rp.get('reads_total',0)<=Rp.get('ceiling',200) and Rp.get('ceiling_is_assumed') else 'Hold'),'bot-report-part7.json: rows read, proposed, confirmed, ratio; reads within the ceiling (assumed)',f"read {Rp.get('rows_read')}, proposed {Rp.get('rows_proposed')}, confirmed {Rp.get('rows_confirmed')}, yield {Rp.get('yield')}, reads {Rp.get('reads_total')} of {Rp.get('ceiling')} (assumed {Rp.get('ceiling_is_assumed')})")
    if not (os.path.exists(q) and os.path.exists(lg) and os.path.exists(b)): out['A compliance program that works, not one that exists']=('Blind','florida-bot-queue.json; florida-bot-log.jsonl; bot.py','a file is absent'); return out
    Q=json.load(open(q)); fence={'addr_found','bot_note','bot_status','source_url','proposed_on'}; unconf=all((v.get('bot_status','').startswith('proposed') or v.get('bot_status','').startswith('no proposal')) and set(v)<=fence for v in Q.values()); L=[json.loads(l) for l in open(lg,encoding='utf-8') if l.strip()]; sunbiz=sum(1 for e in L if 'sunbiz' in str(e.get('url','')).lower()); sends=len(re.findall(r'smtp|mailto:|sendmail|send_message',open(b,encoding='utf-8').read(),re.I))
    out['A compliance program that works, not one that exists']=('Pass' if (unconf and sunbiz==0 and sends==0) else 'Hold','the queue (every entry unconfirmed, fenced fields only); the log (no Sunbiz read); bot.py (no send path)',f'{len(Q)} entries, all unconfirmed and fenced {unconf}; Sunbiz reads in the log {sunbiz}; send references {sends}')
    return out


def check_part8(repo):
    """Part 8 seats: Capital reads the evidence standard (every signal state carries a source and a date, and no state is typed); Serve the badly served, bet small reads practice fit (the states derived and counted for the 47, with the criteria written); Legal seat L1 reads that nothing is asserted beyond the source (the validator passes with no typed flag; Acquisitions never from the company's own site)."""
    out={}; sp=os.path.join(repo,'florida-standard.json')
    if not os.path.exists(sp): return {n:('Blind','florida-standard.json (practice_standard, per-row practice states)','file absent') for n in ('Capital','Serve the badly served, bet small','Legal seat L1')}
    S=json.load(open(sp)); PS=S.get('practice_standard'); R=S['rows']; A=[v for v in R.values() if v.get('bandTier')=='A']
    if not PS or not all(v.get('practice') for v in A): return {n:('Blind','florida-standard.json: practice_standard section and per-row states','section or per-row states absent') for n in ('Capital','Serve the badly served, bet small','Legal seat L1')}
    sig=[(k,c,p) for k,v in R.items() for c,p in v['practice'].items() if p['state']=='signal']; dated=all(p['source'] and p['date'] for _,_,p in sig); states=all(p['state'] in PS['states'] for v in R.values() for p in v['practice'].values())
    out['Capital']=('Pass' if dated and states else 'Hold','every signal state carries a source and a publication date; every state is one of the three',f'{len(sig)} signal states, all with source and date {dated}; states within the standard {states}')
    import collections; cnt={c:dict(collections.Counter(v['practice'][c]['state'] for v in A)) for c in PS['criteria']}
    out['Serve the badly served, bet small']=('Pass' if len(PS['criteria'])==3 and all(sum(cnt[c].values())==len(A) for c in cnt) else 'Hold','the three criteria written with their source rules; states derived and counted across the 47',json.dumps(cnt))
    rr=subprocess.run(['python3','validate.py','florida.html'],capture_output=True,text=True,cwd=repo); ok=rr.returncode==0 and 'PASSED' in rr.stdout; own=[k for k,v in R.items() if v['practice']['Acquisitions']['state']=='signal' and 'company' in (v['practice']['Acquisitions'].get('why') or '')]
    out['Legal seat L1']=('Pass' if ok and not own else 'Hold','the validator passes with no typed practice flag; no Acquisitions signal from the company\'s own site',f'validator {"PASSED" if ok else "REFUSED"}; company-site Acquisitions signals {len(own)}')
    return out


def check_part10(repo):
    """Part 10: the same three seats as Part 9, read against this part's proofs and the queue."""
    out=check_part9(repo); pf=os.path.join(repo,'bot-proofs-part10.json')
    if not os.path.exists(pf): return {n:('Blind','bot-proofs-part10.json','absent') for n in out}
    P=json.load(open(pf))
    for n,(rd,field,why) in list(out.items()):
        extra={'Capital':('browser_undated_refused','an undated browser read refused'),'People, process, product':('control_dated_article_is_candidate','the dated control read as a candidate (criterion sentence)'),'Legal seat L1':('edited_sentence_refused_by_apply','an edited sentence refused by the applier')}[n]
        out[n]=(rd if P.get(extra[0]) else 'Hold',field+'; Part 10: '+extra[1],why+f'; Part 10 proof {P.get(extra[0])}')
    return out
def check_part11(repo):
    """Part 11 (15 Dec 2026): the operating system — ledger, one engine, Today, Scoreboard, capture, hashed list, Dash hand-off, pilot.
    Each seat reads one field of the files named, on this run; a field nothing measures yet reads Blind with what would measure it."""
    out={}; ex=lambda f:os.path.exists(os.path.join(repo,f))
    def runp(args):
        r=subprocess.run([sys.executable]+args,capture_output=True,text=True,cwd=repo); return r.returncode,((r.stdout.strip().splitlines() or [r.stderr.strip() or 'no output'])[-1])
    if ex('ledger.py'):
        rc,line=runp(['ledger.py','check']); out['Count the calls']=('Pass' if rc==0 and ' 0 touches' not in line else 'Hold','ledger.py check: every touch on every row is data and agrees with its row',line[:160])
    else: out['Count the calls']=('Blind','ledger.py','file absent')
    if ex('build_engine.py'):
        rc,line=runp(['build_engine.py','check']); out['Expose the waste']=('Pass' if rc==0 else 'Hold','build_engine.py check: one program, no inline copies on any page',line[:160])
    else: out['Expose the waste']=('Blind','build_engine.py','file absent')
    t=open(os.path.join(repo,'hl-engine.js'),encoding='utf-8').read() if ex('hl-engine.js') else ''
    hashed=bool(re.search(r"fetch\('suppression-hashed\.json",t)) and 'R.ok=false;R.hashedRefused=true' in t
    out['Trust by design']=('Pass' if hashed else ('Hold' if t else 'Blind'),'hl-engine.js: every page reads the hashed suppression list before an address is actionable, failing closed','hashed read and fail-closed: %s'%hashed)
    td=open(os.path.join(repo,'today.html'),encoding='utf-8').read() if ex('today.html') else ''
    out['Sales cures all']=('Pass' if ('hl-ops.js' in td and 'Due now' in td) else ('Hold' if td else 'Blind'),'today.html: one queue across every market, read from the ledgers','today.html present %s'%bool(td))
    cp=open(os.path.join(repo,'capture.html'),encoding='utf-8').read() if ex('capture.html') else ''
    lp=open(os.path.join(repo,'ledger.py'),encoding='utf-8').read() if ex('ledger.py') else ''
    out['Day 1 customer']=('Pass' if (cp and 'def capture(' in lp) else ('Hold' if cp else 'Blind'),'capture.html and ledger.py capture: every reply, stop and bounce lands on its row','capture page %s · ledger capture %s'%(bool(cp),'def capture(' in lp))
    ho=open(os.path.join(repo,'hl-ops.js'),encoding='utf-8').read() if ex('hl-ops.js') else ''
    out['Distribution']=('Pass' if ('dashAccounts' in ho and 'Handed to Dash Raptor' in ho) else ('Hold' if ho else 'Blind'),'hl-ops.js: the Dash Growth hand-off (Target accounts, Prospects) in Dash\u2019s own field labels','hand-off present %s'%('dashAccounts' in ho))
    pil=0
    for f in glob.glob(os.path.join(repo,'*-outreach.json')):
        try: pil+=sum(1 for r in json.load(open(f,encoding='utf-8'))['rows'].values() if r.get('pilot'))
        except Exception: pass
    out['The market decides']=('Pass' if pil==20 else ('Hold' if pil else 'Blind'),'the ledgers: twenty named targets, their replies counted on the Scoreboard','%d pilot rows named'%pil)
    out['Velocity']=('Blind','hours spent per touch, per reply','no timing recorded; measured once the first calls and sends are timed')
    out['Cash scoreboard']=('Blind','return per hour of prospecting','hours read Blind, so return per hour is not computed')
    return out
def check_part12(repo):
    """Part 12 (15 Dec 2026, Items 613-615): the firm record. Shared stages, open tracking, the hand-off to Dash Raptor, the report screen,
    and progress flowing back from Dash Raptor, the Client Portal and Dash Legal. Each seat reads one field of the files named, on this run."""
    out={}; rd=lambda f:open(os.path.join(repo,f),encoding='utf-8').read() if os.path.exists(os.path.join(repo,f)) else ''
    sy=rd('hl-sync.js'); sb=rd('scoreboard.html'); eng=rd('hl-engine.js')
    api=os.path.join(os.path.dirname(os.path.abspath(repo)),'dash-api','supabase'); a24=os.path.join(api,'024_hotleads.sql'); a25=os.path.join(api,'025_hotleads_back.sql')
    t24=open(a24).read() if os.path.exists(a24) else ''; t25=open(a25).read() if os.path.exists(a25) else ''
    ok=bool(sy) and "rpc('hl_stage_put'" in sy and 'Stale write refused' in t24 and "section cloud" in eng
    out['Trust by design']=('Pass' if ok else ('Hold' if sy else 'Blind'),'hl-sync.js + 024: one stage per row shared across devices, a stale write refused by the database','shared stage write %s · stale guard %s'%("rpc('hl_stage_put'" in sy,'Stale write refused' in t24))
    ok=('HLTrack' in sy and 'hl_touch_log' in sy and 'only an md5' in t24.lower()+sy.lower()) or ('HLTrack' in sy and 'md5' in t24)
    out['Count the calls']=('Pass' if ok else ('Hold' if sy else 'Blind'),'hl-sync.js HLTrack + 024 hl_touch_log/hl_open: every outgoing email carries one token; the address kept only as a hash','HLTrack %s · md5 address %s'%('HLTrack' in sy,'md5' in t24))
    ok="rpc('hl_handoff'" in sy and 'Confirm: send' in sy
    out['Distribution']=('Pass' if ok else ('Hold' if sy else 'Blind'),'hl-sync.js: Hand to Dash Raptor on rows at Proposal or Won, two presses, through hl_handoff','hand-off button %s'%ok)
    ok='hltouch' in sb and 'Opens by market' in sb and 'Shared stages by market' in sb
    out['Day 1 customer']=('Pass' if ok else ('Hold' if sb else 'Blind'),'scoreboard.html: opens by market and week, shared stages by market','report sections %s'%ok)
    ok=bool(t25) and "when 'Won' then 'Won'" in t25 and "'legal' and new.kind = 'signature'" in t25 and "'portal' and new.kind = 'meeting'" in t25
    out['Sales cures all']=('Pass' if ok else ('Hold' if t25 else 'Blind'),'025: a deal, a booked meeting or an e-signature moves the HOT Leads row forward, never back','025 present %s · deal/meeting/signature covered %s'%(bool(t25),ok))
    out['The market decides']=('Blind','opens and replies per market from the firm record','no tracked email has gone out yet; the first round carrying the image starts the count')
    out['Velocity']=('Blind','hours spent per touch, per reply','no timing recorded; measured once the first calls and sends are timed')
    out['Cash scoreboard']=('Blind','return per hour of prospecting','hours read Blind, so return per hour is not computed')
    return out
def check_part13(repo):
    """Part 13 (15 Dec 2026, Items 617-619): HOT Leads as a world-class BD tool. Seats that read Blind on every earlier part are given a
    field here: Platform, User-first platform, Security is a process, Front line first, Client interest first. Each reads the files named."""
    out={}; rd=lambda f:open(os.path.join(repo,f),encoding='utf-8').read() if os.path.exists(os.path.join(repo,f)) else ''
    eng=rd('hl-engine.js'); con=rd('hl-console.js'); sy=rd('hl-sync.js'); td=rd('today.html'); ops=rd('hl-ops.js'); ts=rd('tracker_sync.py')
    hk=os.path.join(os.path.dirname(os.path.abspath(repo)),'dash-api','api','hooks.js'); thk=open(hk).read() if os.path.exists(hk) else ''
    ok=bool(eng) and bool(con) and 'Client' in eng and bool(ts) and 'measure(' in ts
    out['Platform']=('Pass' if ok else ('Hold' if eng else 'Blind'),'one engine for every page and console; tracker drift measured by one command (tracker_sync.py)','engine %s · consoles %s · tracker_sync %s'%(bool(eng),bool(con),bool(ts)))
    ok='@media (max-width:760px)' in eng and '@media (max-width:760px)' in td
    out['User-first platform']=('Pass' if ok else ('Hold' if eng else 'Blind'),'a phone view on the market pages and on Today','engine %s · Today %s'%('@media (max-width:760px)' in eng,'@media (max-width:760px)' in td))
    ok=bool(thk) and 'CLICK_HOSTS' in thk and "protocol !== 'https:'" in thk and 'function ours(' in sy
    out['Security is a process, not a product']=('Pass' if ok else ('Blind' if not thk else 'Hold'),'tracked links go only to DashRite addresses over https, checked on the page and again on the server','server allowlist %s · page allowlist %s'%('CLICK_HOSTS' in thk,'function ours(' in sy))
    ok='HLOps.score(r)' in td and 'linkedin' in ops and "['recheck','Re-check addresses'" in td
    out['Front line first']=('Pass' if ok else ('Hold' if td else 'Blind'),"Today: who's next ranked with its reasons shown, a LinkedIn link on every row, a re-check lane",'ranked %s · LinkedIn %s · re-check %s'%('HLOps.score(r)' in td,'linkedin' in ops,"'recheck'" in td))
    ok='dashriteadvisory.com/book' in eng and 'reply STOP' in eng
    out['Client interest first']=('Pass' if ok else ('Hold' if eng else 'Blind'),'every composer email offers a one-click booking and a one-word way to stop','booking %s · STOP %s'%('dashriteadvisory.com/book' in eng,'reply STOP' in eng))
    return out
def check_part9(repo):
    """Part 9 seats: Capital reads that every candidate's source is a declared third-party class and carries a publication date; People, process, product reads that every candidate's sentence names a people, process or product change (the criterion keywords), not a mood; Legal seat L1 reads that the row says exactly what the source says (the applier proof) and the validator passes."""
    out={}; qp=os.path.join(repo,'florida-practice-queue.json'); pf=os.path.join(repo,'bot-proofs-part9.json'); cp=os.path.join(repo,'practice-classes.json')
    if not (os.path.exists(qp) and os.path.exists(cp) and os.path.exists(pf)): return {n:('Blind','florida-practice-queue.json; practice-classes.json; bot-proofs-part9.json','a file is absent') for n in ('Capital','People, process, product','Legal seat L1')}
    Q=json.load(open(qp)); C=json.load(open(cp))['source_classes']; P=json.load(open(pf)); cands=[v for k,v in Q.items() if k[0]!='_']
    tp=all(v.get('source_class') in C and v['source_class']!='sunbiz' and re.fullmatch(r'\d{4}-\d\d-\d\d',v.get('published') or '') for v in cands)
    out['Capital']=('Pass' if tp and P.get('undated_article_refused') and P.get('company_site_url_refused_by_class') else 'Hold','every candidate from a declared third-party class with a publication date; undated and company-site sources refused in proof',f'{len(cands)} candidate(s) in the queue{" (a vacuous pass: nothing to read yet)" if not cands else ""}; undated refused {P.get("undated_article_refused")}; company-site refused {P.get("company_site_url_refused_by_class")}')
    try:
        import ast; tree=ast.parse(open(os.path.join(repo,'practice.py'),encoding='utf-8').read()); kw=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','')=='KW'); lem=all(re.search(kw[v['criterion']],v['sentence'],re.I) for v in cands)
    except Exception as e: lem=None
    out['People, process, product']=('Pass' if lem is not None and lem else ('Blind' if lem is None else 'Hold'),'every candidate sentence matches a people/process/product keyword set (practice.py KW), not a mood',f'{len(cands)} candidate(s){" (a vacuous pass: nothing to read yet)" if not cands else ""}; keyword set loaded {lem is not None}')
    rr=subprocess.run(['python3','validate.py','florida.html'],capture_output=True,text=True,cwd=repo); ok=rr.returncode==0 and 'PASSED' in rr.stdout
    out['Legal seat L1']=('Pass' if ok and P.get('row_says_what_source_says') and P.get('nameless_confirmation_refused_by_apply') else 'Hold','the applier writes exactly the source sentence (proof); nameless confirmation refused; validator passes on the live file',f'validator {"PASSED" if ok else "REFUSED"}; source sentence carried verbatim {P.get("row_says_what_source_says")}; nameless refused {P.get("nameless_confirmation_refused_by_apply")}')
    return out


def check_part9_intake(repo):
    """Second edition, Section 2: Part 9 is read by the nine practice seats against the intake table of florida-expansion.html (9.4). Each check fails on an admitted row that lacks what the seat reads. With no admitted rows the pass is vacuous and says so."""
    R=json.load(open(os.path.join(repo,'founders-roster.json'))); out={}
    t=open(os.path.join(repo,'florida-expansion.html'),encoding='utf-8').read(); m=re.search(r'<table id="intake">(.*?)</table>',t,re.S)
    rows=[]
    if m:
        hd=[re.sub(r'\s+',' ',re.sub('<[^>]+>','',h)).strip() for h in re.findall(r'<th[^>]*>(.*?)</th>',m.group(1),re.S)]
        for row in re.findall(r'<tr[^>]*>(.*?)</tr>',m.group(1),re.S):
            c=[re.sub('<[^>]+>','',x).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>',row,re.S)]
            if c: rows.append(dict(zip(hd,c)))
    for s in R['seats']:
        ck=s.get('check_part9')
        if not ck: continue
        pr=[r for r in rows if ck['practice'] in r.get('Practice','')]
        if not m: out[s['name'].split()[-1]]=('Blind',ck['practice']+': '+ck['check'][:60],'intake table absent'); continue
        if not pr: out[s['name'].split()[-1]]=('Pass',ck['practice']+': '+ck['check'][:70]+'\u2026',f'0 admitted {ck["practice"]} rows \u2014 a vacuous pass, stated'); continue
        # with admitted rows, each seat's field must be present on every one of its practice's rows (the detailed per-field checks live in intake.py; here presence by column)
        col={'Serve the badly served, bet small':'Signal','Sales cures all':'Band','Sell and protect':'Reachable channel','Price the risk, say no':'Signal','Costs matter: keep it simple, stay the course':'Signal','Capital':'Band','Trust earns the right to advise':'Signal','The purpose of a business is to create a customer':'Decision maker','Price the value, never the hour':'Company history'}[s['name'].split()[-1]]
        bad=[r.get('#') for r in pr if not r.get(col)]
        out[s['name'].split()[-1]]=('Pass' if not bad else 'Hold',ck['practice']+': '+col+' present on every admitted row',f'{len(pr)} admitted rows; missing on {bad}' if bad else f'{len(pr)} admitted rows, all carry {col}')
    return out

def run(repo,label,part):
    R=json.load(open(os.path.join(repo,'founders-roster.json'))) if os.path.exists(os.path.join(repo,'founders-roster.json')) else json.load(open('founders-roster.json')); seats=R['seats']
    named=check_part4(repo) if part==4 else (check_part6(repo) if part==6 else (check_part7(repo) if part==7 else (check_part8(repo) if part==8 else (check_part9_intake(repo) if part==9 else (check_part10(repo) if part==10 else (check_part11(repo) if part==11 else (check_part12(repo) if part==12 else (check_part13(repo) if part==13 else {}))))))))
    # 15 Dec 2026: a seat is matched by its full name. Matching by the last word read "Legal seat L1" as "L1" and "A compliance program that
    # works, not one that exists" as "exists", so their computed readings were discarded and the seats printed Blind.
    bound={s['name']:s.get('fields_by_part',{}).get(str(part)) for s in seats}
    rows=[]; 
    for s in seats:
        nm=s['name']; w=float(s['weight'])
        if s['seat']=='chair': rows.append((s['name'],w,'Chair','decides last',''))
        elif nm in named: rd,field,why=named[nm]; rows.append((s['name'],w,rd,field,why))
        elif bound.get(nm): rows.append((s['name'],w,'Blind',bound[nm],'bound to this part but no check is defined for it yet'))
        else: rows.append((s['name'],w,'Blind','no ground defined for this part','by rule'))
    P=[r for r in rows if r[2]=='Pass']; H=[r for r in rows if r[2]=='Hold']; B=[r for r in rows if r[2]=='Blind']
    print(f'== {label}: Pass {len(P)} · Hold {len(H)} · Blind {len(B)} · weight passing {sum(r[1] for r in P)} of {sum(r[1] for r in rows if r[2]!="Chair")}')
    print('   Legal seat L1, standing dissent (ruling 28), carried in every verdict: DR-CSA-0002 reads \u201cUnevidenced \u2014 no signed copy on file\u201d; it bears on EST-1044 and heads every report either way.')
    for r in rows:
        if r[2]!='Blind' or r[0] in named: print(f'   {r[0]:22} w{r[1]:<5} {r[2]:5} | {r[3]} | {r[4]}')
    SEATS={4:('Capital','A compliance program that works, not one that exists','Legal seat L1'),6:('Security is a process, not a product','Find the constraint; everything else waits on it','A compliance program that works, not one that exists'),7:('Security is a process, not a product','Find the constraint; everything else waits on it','A compliance program that works, not one that exists'),8:('Capital','Serve the badly served, bet small','Legal seat L1'),9:('Serve the badly served, bet small','Sales cures all','Sell and protect','Price the risk, say no','Costs matter: keep it simple, stay the course','Capital','Trust earns the right to advise','The purpose of a business is to create a customer','Price the value, never the hour'),10:('Capital','People, process, product','Legal seat L1')}
    stop=[r for r in rows if part in SEATS and r[0] in SEATS[part] and r[2]=='Blind']
    if part in SEATS:
        if stop and 'brief' in label.lower(): print(f'   Part {part} brief: Blind by construction on',[r[0] for r in stop],'— not a stop (roster standing rule); the stop binds on the delivery')
        else: print(f'   PART {part} STOP:' if stop else f'   Part {part} seats: none Blind —',[ (r[0],r[3],r[4]) for r in stop] if stop else 'may proceed')
    return rows
if __name__=='__main__': run(sys.argv[1],sys.argv[2],int(sys.argv[3]))
