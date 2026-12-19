/* HOT Leads · shared stages (Item 613, 15 Dec 2026). Loaded by the engine's cloud section. It asks dash-api whether accounts are on.
   Until a member of the firm signs in (emailed link, Supabase Auth), it shows one small button and changes nothing: the stages stay in
   this browser exactly as before. Once signed in, the stages set on this page are written to Dash Growth (kind hlrow, migration
   024_hotleads.sql) and the stages set on any other device are read back; row-level security decides who may read or write, and a
   stale write is refused by the database. Stage sharing carries only the company, its stage and the page it sits on. The one exception
   is the hand-off: on a row at Proposal or Won, a signed-in member can press "Hand to Dash Raptor" twice (press, then confirm), and only
   then does that row's company, city, state, decision maker, phone and email go to the firm's own Dash Growth record (hl_handoff), which
   the growth_to_crm link turns into a Dash Raptor company and contact. Nothing is sent to anyone.
   Item 617: while signed in, the minutes a touch took are recorded (composer open to send; a call from dial to return). */
(function () {
  var API = 'https://dash-api-steel.vercel.app', SB = 'https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.39.3/dist/umd/supabase.js';
  var slug = (location.pathname.split('/').pop() || '').replace('.html', ''); if (!/^[a-z0-9-]+$/.test(slug)) return;
  var PAGE = slug + '.html', KEY = 'dr-pipe-' + slug, client = null, firm = null, btn = null, busy = false;
  function ls(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } }
  function store() { try { return JSON.parse(ls(KEY) || '{}') || {}; } catch (e) { return {}; } }
  function load(src) { return new Promise(function (ok, no) { var s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = no; document.head.appendChild(s); }); }
  function badge(text, title, onclick) {
    if (!btn) { btn = document.createElement('button'); btn.type = 'button'; btn.id = 'hlCloud';
      btn.style.cssText = 'position:fixed;left:12px;bottom:12px;z-index:8600;padding:5px 11px;border-radius:999px;border:1px solid #2c3049;background:#16223c;color:#c3c6d4;font:12px system-ui;cursor:pointer';
      document.body.appendChild(btn); }
    btn.textContent = text; btn.title = title || ''; btn.onclick = onclick || null;
  }
  function signIn() {
    var em = prompt('Firm email for the sign-in link (stages shared across devices):'); if (!em) return;
    client.auth.signInWithOtp({ email: em.trim(), options: { emailRedirectTo: location.origin + location.pathname } })
      .then(function (r) { badge(r.error ? 'Sign-in link not sent' : 'Check your email for the link', r.error ? r.error.message : ''); });
  }
  function pull() {
    return client.from('dash_items').select('data,version,updated_at,updated_by').eq('company', firm).eq('product', 'growth').eq('kind', 'hlrow')
      .eq('data->>page', PAGE).then(function (r) {
        if (r.error) return 0; var s = store(), n = 0;
        (r.data || []).forEach(function (row) { var d = row.data || {}, co = d.key, loc = s[co] || {};
          var serverAt = String(d.stage_at || row.updated_at || ''), localAt = String(loc.cloudAt || '');
          if (co && d.stage && serverAt > localAt && loc.stage !== d.stage) { loc.stage = d.stage; loc.cloudAt = serverAt; loc.cloudBy = row.updated_by; s[co] = loc; n++; }
          else if (co) { loc.cloudAt = loc.cloudAt || serverAt; s[co] = loc; } });
        busy = true; ls(KEY, JSON.stringify(s)); busy = false; return n;
      });
  }
  function push(company, stage) {
    return client.rpc('hl_stage_put', { c: firm, pg: PAGE, k: company, company_name: company, stage: stage }).then(function (r) {
      if (r.error) { badge('Stages: a write was refused', r.error.message); return; }
      var s = store(); if (s[company]) { s[company].cloudAt = String(r.data && r.data.at || new Date().toISOString()); busy = true; ls(KEY, JSON.stringify(s)); busy = false; }
    });
  }
  function watch() {   // every stage the page writes to this browser goes to the firm's record too
    var before = store(), set = Storage.prototype.setItem;
    Storage.prototype.setItem = function (k, v) {
      set.apply(this, arguments);
      if (k !== KEY || busy || !firm) return;
      var now = {}; try { now = JSON.parse(v) || {}; } catch (e) { return; }
      Object.keys(now).forEach(function (co) { var a = now[co] && now[co].stage, b = before[co] && before[co].stage; if (a && a !== b) push(co, a); });
      before = now;
    };
  }
  function cell(row, name) {   // a row's cell under the named column header
    var table = row.closest('table'), hr = table && table.querySelector('thead tr'); if (!hr) return '';
    var i = -1; Array.prototype.forEach.call(hr.children, function (c, k) { if (c.textContent.replace(/\s+/g, ' ').trim() === name) i = k; });
    var c = i >= 0 ? row.children[i] : null; return c ? c.textContent.replace(/\s+/g, ' ').trim() : '';
  }
  function clean(v) { return v && !/^(—|-|not published|none)$/i.test(v) ? v : null; }
  function handoffs() {   // "Hand to Dash Raptor" on rows at Proposal or Won: two presses, then hl_handoff
    var css = document.createElement('style');
    css.textContent = '.hl-ho{display:block;margin-top:4px;background:transparent;border:1px solid #5ec97a;color:#5ec97a;border-radius:6px;padding:2px 6px;font:11px system-ui;cursor:pointer}.hl-ho[disabled]{opacity:.6;cursor:default}';
    document.head.appendChild(css);
    var stName = slug.replace(/-.*$/, '').replace(/^./, function (c) { return c.toUpperCase(); });
    Array.prototype.forEach.call(document.querySelectorAll('#tb tr'), function (r) {
      var strong = r.querySelector('td:nth-child(2) strong'), sel = r.querySelector('select.dr-st'); if (!strong || !sel) return;
      var co = strong.textContent.trim(), b = document.createElement('button'), armed = false; b.type = 'button'; b.className = 'hl-ho';
      function show() { var s = store()[co] || {}, done = /^Handed to Dash (Raptor|CRM)$/.test(s.stage || '') || /^Handed to Dash (Raptor|CRM)$/.test(sel.value || '');   // a row handed before the rename (19 Dec 2026) still reads as handed
        b.style.display = (done || sel.value === 'Proposal' || sel.value === 'Won') ? 'block' : 'none';
        b.textContent = done ? 'In Dash Raptor' : 'Hand to Dash Raptor'; b.disabled = done; armed = false; }
      b.onclick = function () {
        if (!armed) { armed = true; b.textContent = 'Confirm: send ' + co + ' to Dash Raptor'; setTimeout(function () { if (armed) show(); }, 6000); return; }
        armed = false; b.disabled = true; b.textContent = 'Handing off…';
        var dm = clean(cell(r, 'Decision maker')), em = clean(cell(r, 'Email')), ph = clean(cell(r, 'Phone'));
        client.rpc('hl_handoff', { c: firm, pg: PAGE, k: co, d: { company: co, city: clean(cell(r, 'City')), state: stName,
          dm: dm, email: em && /@/.test(em) ? em : null, phone: ph, consent: 'business contact, HOT Leads' } }).then(function (res) {
          if (res.error) { b.disabled = false; b.textContent = 'Hand-off refused'; b.title = res.error.message; return; }
          var s = store(); s[co] = Object.assign(s[co] || {}, { stage: 'Handed to Dash Raptor', cloudAt: new Date().toISOString() });
          busy = true; ls(KEY, JSON.stringify(s)); busy = false; show();
        });
      };
      sel.addEventListener('change', show); sel.parentNode.appendChild(b); show();
    });
  }
  function track() {   // Item 614 · open tracking: one token per outgoing email, made by hl_touch_log while a member is signed in
    // HLTrack.mint([{k: company, n: week 1-6, to: address}]) answers [{k, n, token, img}]. Only an md5 of the address is stored.
    window.HLTrack = {
      page: PAGE,
      img: function (t) { return '<img src="' + API + '/api/o/' + t + '.gif" width="1" height="1" alt="" style="display:block;width:1px;height:1px;border:0">'; },
      mint: function (list) {
        return Promise.all((list || []).map(function (x) {
          return client.rpc('hl_touch_log', { c: firm, pg: x.pg || PAGE, k: String(x.k), n: Number(x.n), channel: 'email', address: x.to || null })
            .then(function (r) { return r.error ? { k: x.k, n: x.n, error: r.error.message } : { k: x.k, n: x.n, token: r.data, img: window.HLTrack.img(r.data) }; });
        }));
      },
      // Item 616 · HLTrack.arm([{pg, k, n, at}]): marks touches sent at the time read from Sent Items. Opens count only after this
      // (dash-api 026), so the sender's own views of a draft never count.
      arm: function (list) {
        return Promise.all((list || []).map(function (x) {
          return client.rpc('hl_arm', { c: firm, pg: x.pg || PAGE, k: String(x.k), n: Number(x.n), at: x.at || new Date().toISOString() })
            .then(function (r) { return { pg: x.pg || PAGE, k: x.k, n: x.n, armed: r.error ? null : r.data, error: r.error ? r.error.message : null }; });
        }));
      }
    };
  }
  function timing() {   // Item 617 · minutes per touch, so Velocity and return per hour stop reading Blind (dash-api 027 hl_touch_time)
    // Composer: from the moment the email composer opens on a row to the press of an Outlook or Copy button.
    // Call: from pressing a row's phone number to coming back to this page; the call is logged as touch 5 (the cadence's call).
    // A time whose touch is not yet in the firm record is kept in this browser and tried again on later visits (14 days).
    var TK = 'dr-time-' + slug;
    function pend() { try { return JSON.parse(ls(TK) || '[]') || []; } catch (e) { return []; } }
    function keep(list) { ls(TK, JSON.stringify(list.filter(function (x) { return Date.now() - x.at < 14 * 864e5; }).slice(-500))); }
    function keyOf(row) { var c = row && row.querySelector('td'); return c ? c.textContent.replace(/\s+/g, ' ').trim() : ''; }
    function rowFor(co) { var hit = null; Array.prototype.forEach.call(document.querySelectorAll('#tb tr'), function (r) { var st = r.querySelector('td:nth-child(2) strong'); if (!hit && st && st.textContent.trim() === co) hit = r; }); return hit; }
    function flush() {
      var list = pend(); if (!list.length) return;
      Promise.all(list.map(function (x) {
        var go = x.call ? client.rpc('hl_touch_log', { c: firm, pg: PAGE, k: x.k, n: 5, channel: 'call' }).then(function (r) { if (r.error) throw r.error; x.call = false; }) : Promise.resolve();
        return go.then(function () { return client.rpc('hl_touch_time', { c: firm, pg: PAGE, k: x.k, n: null, secs: x.secs }); })
          .then(function (r) { return r.error || r.data !== true ? x : null; }, function () { return x; });
      })).then(function (left) { keep(left.filter(Boolean)); });
    }
    function record(k, secs, call) { if (!k || !(secs >= 1)) return; var list = pend(); list.push({ k: k, secs: Math.min(Math.round(secs), 4 * 3600), call: !!call, at: Date.now() }); keep(list); flush(); }
    new MutationObserver(function (ms) {
      ms.forEach(function (m) { Array.prototype.forEach.call(m.addedNodes, function (n) {
        if (!n.classList || !n.classList.contains('dr-ov')) return;
        var h = n.querySelector('h3'), co = h ? h.textContent.replace(/^Email\s+/, '').trim() : '', k = keyOf(rowFor(co)), t0 = Date.now(), done = false;
        n.addEventListener('click', function (e) { var id = e.target && e.target.id; if (done || ['drGR', 'drOW', 'drR', 'drG'].indexOf(id) < 0 || e.defaultPrevented) return; done = true; record(k, (Date.now() - t0) / 1000, false); });
      }); });
    }).observe(document.body, { childList: true });
    var dial = null;
    document.addEventListener('click', function (e) { var a = e.target && e.target.closest && e.target.closest('#tb a[href^="tel:"]'); if (a) dial = { k: keyOf(a.closest('tr')), t0: Date.now() }; }, true);
    document.addEventListener('visibilitychange', function () {
      if (document.visibilityState !== 'visible' || !dial) return; var d = dial; dial = null; var secs = (Date.now() - d.t0) / 1000;
      if (secs >= 10) record(d.k, secs, true);   // under ten seconds the call did not happen
    });
    flush();
  }
  function owners() {   // Item 618 · each row can carry the firm member who works it (dash-api 028 hl_row_owner); shown under the stage
    var css = document.createElement('style'); css.textContent = '.hl-ow{display:block;margin-top:3px;background:transparent;border:0;color:#9397ab;font:11px system-ui;cursor:pointer;padding:0;text-align:left}.hl-ow:hover{color:#c3c6d4;text-decoration:underline}';
    document.head.appendChild(css);
    client.from('dash_items').select('data').eq('company', firm).eq('product', 'growth').eq('kind', 'hlrow').eq('data->>page', PAGE).then(function (r) {
      var own = {}; (r.data || []).forEach(function (x) { var d = x.data || {}; if (d.owner) own[d.key] = d.owner; });
      Array.prototype.forEach.call(document.querySelectorAll('#tb tr'), function (tr) {
        var strong = tr.querySelector('td:nth-child(2) strong'), sel = tr.querySelector('select.dr-st'); if (!strong || !sel) return;
        var co = strong.textContent.trim(), b = document.createElement('button'); b.type = 'button'; b.className = 'hl-ow';
        function show() { b.textContent = own[co] ? 'Owner: ' + own[co] : 'Set owner'; }
        b.onclick = function () {
          var em = prompt('Who works ' + co + '? Their firm email (leave empty to clear):', own[co] || ''); if (em === null) return;
          client.rpc('hl_row_owner', { c: firm, pg: PAGE, k: co, company_name: co, owner_email: em.trim() || null }).then(function (res) {
            if (res.error) { b.textContent = 'Owner not saved'; b.title = res.error.message; return; } own[co] = em.trim().toLowerCase() || undefined; show(); });
        };
        sel.parentNode.appendChild(b); show();
      });
    });
  }
  function rich() {   // Item 618 · composer emails carry the open image and tracked links (Chair, 15 Dec 2026: composer freeze lifted for tracking only)
    // When the composer opens on a row, one token is made for that row's next touch (read from the page's ledger) and kept for this visit,
    // so Copy rich and Open in Outlook (rich) put the image and the tracked links into the email. Opens and clicks count only once the
    // touch is marked sent from Sent Items. Only DashRite's own addresses are tracked; any other link is left as written.
    var TOK = {}, NEXT = {};
    fetch(slug + '-outreach.json').then(function (r) { return r.json(); }).then(function (L) { Object.keys((L && L.rows) || {}).forEach(function (k) { var nt = L.rows[k].nextTouch; NEXT[k] = nt && nt.n ? nt.n : null; }); }).catch(function () {});
    function keyOf(co) { var hit = ''; Array.prototype.forEach.call(document.querySelectorAll('#tb tr'), function (r) { var st = r.querySelector('td:nth-child(2) strong'); if (!hit && st && st.textContent.trim() === co) { var c = r.querySelector('td'); hit = c ? c.textContent.replace(/\s+/g, ' ').trim() : ''; } }); return hit; }
    function ours(u) { try { var x = new URL(u); var h = x.hostname.toLowerCase(); return x.protocol === 'https:' && (h === 'dashriteadvisory.com' || /\.dashriteadvisory\.com$/.test(h) || h === '196969.github.io'); } catch (e) { return false; } }
    window.HLRich = {
      img: function (co) { var t = TOK[co]; return t && t.token ? window.HLTrack.img(t.token) : ''; },
      link: function (co, u) { var t = TOK[co]; return t && t.token && ours(u) ? API + '/api/c/' + t.token + '?u=' + encodeURIComponent(u) : ''; }
    };
    new MutationObserver(function (ms) {
      ms.forEach(function (m) { Array.prototype.forEach.call(m.addedNodes, function (n) {
        if (!n.classList || !n.classList.contains('dr-ov')) return;
        var h = n.querySelector('h3'), co = h ? h.textContent.replace(/^Email\s+/, '').trim() : '', k = keyOf(co);
        if (!co || !k || TOK[co]) return;
        var to = n.querySelector('#drTo'); TOK[co] = { pending: true };
        window.HLTrack.mint([{ k: k, n: NEXT[k] || 1, to: to ? to.value.trim() : null }]).then(function (r) { TOK[co] = (r && r[0] && r[0].token) ? r[0] : null; }, function () { TOK[co] = null; });
      }); });
    }).observe(document.body, { childList: true });
  }
  fetch(API + '/api/public-config').then(function (r) { return r.json(); }).then(function (cfg) {
    if (!cfg || !cfg.accounts || !cfg.accounts.enabled) return;
    return load(SB).then(function () {
      client = window.supabase.createClient(cfg.accounts.supabaseUrl, cfg.accounts.supabaseAnonKey, { auth: { persistSession: true, detectSessionInUrl: true, storageKey: 'dash-hl-auth' } });
      return client.auth.getSession();
    }).then(function (r) {
      var s = r && r.data && r.data.session; if (!s) { badge('Stages: this browser only', 'Sign in to share stages across devices', signIn); return; }
      return client.rpc('dash_my_products').then(function (p) {
        var g = (p.data || []).filter(function (x) { return x.product === 'growth'; })[0];
        if (!g) { badge('Stages: no Dash Growth on this account', s.user.email); return; }
        firm = g.company; watch(); handoffs(); track(); timing(); rich(); owners();
        return pull().then(function (n) { badge('Stages: shared · ' + s.user.email, n ? n + ' stage(s) read from other devices; reload to see them' : 'In step with the firm record'); });
      });
    });
  }).catch(function () { /* backend unreachable: the page works in this browser as before */ });
})();
