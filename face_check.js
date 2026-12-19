// face_check.js (19 Dec 2026) — checks 1 to 8 of the Chair's market page brief, on every working and expansion page.
// Usage: node face_check.js http://localhost:8624/   (prints one line per page and a total; exit 1 on any fault)
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const base = process.argv[2] || 'http://localhost:8624/';
const ONLY = process.env.ONLY ? process.env.ONLY.split(',') : null;
const markets0 = [...new Set(fs.readdirSync(__dirname).filter(f => /-expansion\.html$/.test(f)).map(f => f.replace(/-expansion\.html$/, '')))].sort();
const markets = ONLY ? markets0.filter(m => ONLY.includes(m)) : markets0;
const METHOD = [/Registry access class/i, /Access class \(step zero/i, /Practice reads from a dated/i, /Suppression list: read/i, /Operator panel/i, /Retirements recorded/i, /Filter self-census/i, /measured 20\d\d-/i, /Item 371/i, /Stated alternative/i, /Do not read dialable/i, /This week → email me/i, /this browser/i, /Stages: /i, /This week → my inbox/i, /Hashed list \(stops/i, /saved in this browser only/i, /VERIFICATION PASS/i, /Pre-Check & Verification/i, /working list · \d+ rows/i, /The day’s queue/i];
function staticRows(f) { const t = fs.readFileSync(path.join(__dirname, f), 'utf8'); const i = t.indexOf('<tbody id="tb">'); return (t.slice(i, t.indexOf('</tbody>', i)).match(/<tr[\s>][\s\S]*?<\/tr>/g) || []).filter(x => !/colspan/.test(x)).length; }
(async () => {
  const br = await chromium.launch(); let bad = 0; const lines = [];
  for (const m of markets) for (const f of [m + '.html', m + '-expansion.html']) {
    const F = [];
    const ctx = await br.newContext({ viewport: { width: 1440, height: 900 } });
    await ctx.route(/dash-api|jsdelivr/, r => r.abort());
    await ctx.addInitScript(() => { window.__clip = []; const w = (t) => { window.__clip.push(t); return Promise.resolve(); }; try { Object.defineProperty(navigator, 'clipboard', { value: { writeText: w, write: (items) => { window.__clip.push('[rich]'); return Promise.resolve(); } }, configurable: true }); } catch (e) {} });
    const p = await ctx.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message));
    await p.goto(base + f); await p.waitForTimeout(3000);
    const r = await p.evaluate((METHOD) => {
      const out = {}; const vis = document.body.innerText;
      out.method = METHOD.map(String).filter(s => new RegExp(s.slice(1, s.lastIndexOf('/')), s.slice(s.lastIndexOf('/') + 1)).test(vis));
      out.face = !!window.__hlFace; out.rows = [].filter.call(document.querySelectorAll('#tb tr'), t => !t.querySelector('td[colspan]')).length; out.blockShown = [].filter.call(document.querySelectorAll('#tb tr'), t => t.querySelector('td[colspan]') && t.offsetParent !== null).length;
      out.refresh = !!document.querySelector('#hlRef button') && /^Updated /.test((document.getElementById('hlUpd') || {}).textContent || '');
      out.strip = (document.getElementById('hlStrip') || {}).innerText || '';
      out.font = getComputedStyle(document.body).fontSize;
      const first = document.querySelector('#tb tr'); out.firstTop = first ? Math.round(first.getBoundingClientRect().top) : 9999;
      out.headerH = Math.round(document.querySelector('header').getBoundingClientRect().height);
      const sums = [].slice.call(document.querySelectorAll('#tb td.flags .hl-sum')); out.sums = sums.length;
      out.longSum = sums.filter(s => s.textContent.trim().split(/\s+/).length > 30).length;
      out.more = document.querySelectorAll('#tb td.flags .hl-more').length;
      const b = document.querySelector('#tb td.flags .hl-more'); if (b) { b.click(); const d = b.parentNode.querySelector('.hl-full'); out.fullOrder = d ? [].map.call(d.querySelectorAll('dt'), x => x.textContent).join('|') : ''; b.click(); }
      out.stray = [].slice.call(document.body.children).filter(c => c.offsetParent !== null && !/^(HEADER|TABLE|SCRIPT|STYLE)$/.test(c.tagName) && c.id !== 'hlPanes' && c.id !== 'hlCloud' && getComputedStyle(c).position !== 'fixed' && c.innerText.trim()).map(c => c.tagName + '#' + c.id + ' ' + c.innerText.slice(0, 50));
      return out;
    }, METHOD.map(String));
    if (r.blockShown) F.push(r.blockShown + ' block note row(s) on screen');
    if (r.method.length) F.push('method text visible: ' + r.method.join(', '));
    if (!r.face) F.push('the face section did not run');
    const sr = staticRows(f); if (r.rows !== sr) F.push('rows ' + r.rows + ' on screen vs ' + sr + ' in the file');
    if (!r.refresh) F.push('no Refresh or Updated');
    if (!/Prospects/.test(r.strip) || !/Verified/.test(r.strip) || !/Call-ready/.test(r.strip)) F.push('number strip incomplete: ' + r.strip);
    if (r.font !== '15px') F.push('body text ' + r.font);
    if (r.firstTop > 700) F.push('first prospect starts at ' + r.firstTop + 'px');
    if (r.sums !== r.rows || r.more !== r.rows) F.push('notes: ' + r.sums + ' summaries, ' + r.more + ' See more, ' + r.rows + ' rows');
    if (r.longSum) F.push(r.longSum + ' summaries over 30 words');
    if (r.rows && !/^Role and company\|Why they matter/.test(r.fullOrder || '')) F.push('full note order: ' + r.fullOrder);
    if (r.stray.length) F.push('stray blocks: ' + r.stray.join(' ; '));
    // tabs: every tab opens its view
    for (const k of ['today', 'follow', 'results', 'tools', 'help', 'prospects']) {
      const ok = await p.evaluate((k) => { const b = document.querySelector('#hlTabs button[data-k="' + k + '"]'); if (!b) return 'no tab'; b.click(); if (k === 'prospects') return document.querySelector('#tb').closest('table').style.display === '' ? '' : 'table hidden'; const pane = [].slice.call(document.querySelectorAll('#hlPanes .hl-pane')).filter(x => x.style.display !== 'none')[0]; return pane && pane.innerText.trim().length > 20 ? '' : 'empty pane'; }, k);
      if (ok) F.push('tab ' + k + ': ' + ok);
    }
    // program bar links answer
    const links = await p.evaluate(() => [].map.call(document.querySelectorAll('#hl-program-bar a'), a => a.getAttribute('href')));
    for (const h of links) { const s = await p.evaluate(async (h) => { try { const r = await fetch(h, { method: 'GET', cache: 'no-store' }); return r.status; } catch (e) { return 0; } }, h); if (s !== 200) F.push('program bar link ' + h + ' answers ' + s); }
    // copy: never a withheld address
    const cp = await p.evaluate(async () => { await (window.__drHashP || Promise.resolve()); await new Promise(r => setTimeout(r, 300)); let held = [].slice.call(document.querySelectorAll('#tb tr')).filter(tr => tr.dataset.suppressed); if (!held.length) { const t = [].slice.call(document.querySelectorAll('#tb tr')).filter(tr => /@/.test(tr.innerText)).slice(-1); t.forEach(tr => { tr.dataset.suppressed = 'test: marked by the check'; }); held = t; } const res = { held: held.length, leaked: 0, okCopied: 0 }; for (const tr of held.slice(0, 5)) { window.__clip = []; const b = [].filter.call(tr.querySelectorAll('.hl-cp'), x => x.textContent === 'Copy email' || x.textContent === 'Copy message'); b.forEach(x => x.click()); await new Promise(r => setTimeout(r, 120)); if (window.__clip.length) res.leaked++; } const free = [].slice.call(document.querySelectorAll('#tb tr')).filter(tr => !tr.dataset.suppressed && /@/.test(tr.innerText))[0]; if (free) { window.__clip = []; const b = [].filter.call(free.querySelectorAll('.hl-cp'), x => x.textContent === 'Copy email')[0]; if (b) { b.click(); await new Promise(r => setTimeout(r, 150)); res.okCopied = window.__clip.length; } } return res; });
    if (cp.leaked) F.push(cp.leaked + ' withheld row(s) copied');
    // Refresh keeps the search
    await p.fill('#q', 'co'); await p.dispatchEvent('#q', 'input');
    await Promise.all([p.waitForNavigation({ timeout: 15000 }).catch(() => null), p.click('#hlRef button')]); await p.waitForTimeout(2500);
    const kept = await p.evaluate(() => [document.getElementById('q') && document.getElementById('q').value, /[?&]r=/.test(location.search)]);
    if (kept[0] !== 'co' || !kept[1]) F.push('Refresh did not keep the search (' + kept.join(',') + ')');
    if (errs.length) F.push('page errors: ' + errs.slice(0, 2).join(' | '));
    await ctx.close();
    if (F.length) bad++;
    lines.push((F.length ? 'FAIL ' : 'pass ') + f + ' · rows ' + r.rows + ' · held ' + cp.held + ' · copied ok ' + cp.okCopied + (F.length ? ' · ' + F.join(' · ') : ''));
    console.log(lines[lines.length - 1]);
  }
  await br.close();
  console.log('TOTAL ' + lines.length + ' pages · ' + bad + ' failing');
  process.exit(bad ? 1 : 0);
})();
