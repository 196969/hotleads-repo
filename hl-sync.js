/* HOT Leads · shared stages (Item 613, 15 Dec 2026). Loaded by the engine's cloud section. It asks dash-api whether accounts are on.
   Until a member of the firm signs in (emailed link, Supabase Auth), it shows one small button and changes nothing: the stages stay in
   this browser exactly as before. Once signed in, the stages set on this page are written to Dash Growth (kind hlrow, migration
   024_hotleads.sql) and the stages set on any other device are read back; row-level security decides who may read or write, and a
   stale write is refused by the database. No address, note or prospect detail leaves the page: only the company, its stage and the
   page it sits on. Nothing is sent. */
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
        firm = g.company; watch();
        return pull().then(function (n) { badge('Stages: shared · ' + s.user.email, n ? n + ' stage(s) read from other devices; reload to see them' : 'In step with the firm record'); });
      });
    });
  }).catch(function () { /* backend unreachable: the page works in this browser as before */ });
})();
