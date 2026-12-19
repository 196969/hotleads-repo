/* HOT Leads · the sign-in stand-in (Item 639, 19 Dec 2026; the Chair's ruling of 12:38 PM ET: market data behind the firm's sign-in).
   Every page and data file of HOT Leads is kept in the firm's own store (Supabase table hl_vault), readable only by an active
   owner, admin, manager or member of DashRite Advisory LLC. The public site holds only this stand-in. It signs the reader in with
   the firm's Dash account (the same sign-in as Dash Publishing on this address, so a reader already signed in there goes straight
   through), reads the page from the store and shows it exactly as it was; the page's own requests for its data files are answered
   from the store too. A reader who is not on the firm's list sees nothing but this sign-in. Nothing is sent to anyone. */
(function () {
  'use strict';
  var API = 'https://dash-api-steel.vercel.app', SB = 'https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.39.3/dist/umd/supabase.js';
  var file = (location.pathname.split('/').pop() || 'index.html'); if (!/\./.test(file)) file = 'index.html';
  var DIR = location.pathname.replace(/[^/]*$/, '');
  var box = document.getElementById('hlGate') || document.body.appendChild(document.createElement('div'));
  var css = document.createElement('style');
  css.textContent = '#hlGate{max-width:420px;margin:12vh auto;padding:28px 30px;background:#121a2d;border:1px solid #2c3049;border-radius:12px;font:15px/1.5 Poppins,-apple-system,Segoe UI,Roboto,sans-serif;color:#e9e9ed}' +
    '#hlGate h1{font-size:20px;margin:0 0 4px;color:#ff5a6e}#hlGate p{color:#c3c6d4;margin:6px 0 14px}#hlGate label{display:block;font-size:13px;color:#9397ab;margin:10px 0 4px}' +
    '#hlGate input{width:100%;box-sizing:border-box;background:#0d1526;border:1px solid #2c3049;color:#e9e9ed;border-radius:6px;padding:9px 11px;font:15px inherit}' +
    '#hlGate button{background:#18599A;border:1px solid #2f6fb3;color:#fff;border-radius:6px;padding:9px 16px;font:600 14px inherit;cursor:pointer;margin-top:14px}' +
    '#hlGate .lk{background:none;border:0;color:#6fb4ff;padding:0;margin:12px 14px 0 0;font:13px inherit}#hlGate .err{color:#ff8a98;font-size:13px;margin-top:10px}#hlGate .mut{color:#9397ab;font-size:12px}';
  document.head.appendChild(css);
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function show(h) { box.innerHTML = '<h1>DashRite HOT Leads</h1>' + h; }
  function load(src) { return new Promise(function (ok, no) { var s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = function () { no(new Error('could not load ' + src)); }; document.head.appendChild(s); }); }
  function err(m) { var e = box.querySelector('.err'); if (e) e.textContent = m; }
  show('<p>Opening\u2026</p>');
  var client = null, RECOVER = /type=recovery/.test(location.hash + location.search);

  function signIn(note) {
    show('<p>Sign in with your DashRite email and password.</p>' + (note ? '<p class="err">' + esc(note) + '</p>' : '') +
      '<form id="hlIn"><label for="hlE">Email</label><input id="hlE" type="email" autocomplete="username" required>' +
      '<label for="hlP">Password</label><input id="hlP" type="password" autocomplete="current-password" required>' +
      '<button type="submit">Sign in</button><div class="err"></div></form><button type="button" class="lk" id="hlF">Forgot password?</button>' +
      '<p class="mut">Only people on DashRite Advisory\u2019s list can open HOT Leads.</p>');
    document.getElementById('hlIn').onsubmit = function (e) { e.preventDefault(); err('');
      client.auth.signInWithPassword({ email: document.getElementById('hlE').value.trim(), password: document.getElementById('hlP').value })
        .then(function (r) { if (r.error) return err(/invalid/i.test(r.error.message) ? 'That email and password did not match.' : r.error.message); open(); }); };
    document.getElementById('hlF').onclick = function () { var em = document.getElementById('hlE').value.trim(); if (!em) return err('Type your email first, then press Forgot password?');
      client.auth.resetPasswordForEmail(em, { redirectTo: location.origin + location.pathname }).then(function (r) { err(r.error ? r.error.message : 'If that email is on the list, a reset link is on its way.'); }); };
  }
  function newPassword() {
    show('<p>Choose a new password (at least 10 characters).</p><form id="hlNp"><label for="hlN1">New password</label><input id="hlN1" type="password" autocomplete="new-password" minlength="10" required>' +
      '<label for="hlN2">Type it again</label><input id="hlN2" type="password" autocomplete="new-password" minlength="10" required><button type="submit">Save my password</button><div class="err"></div></form>');
    document.getElementById('hlNp').onsubmit = function (e) { e.preventDefault(); var a = document.getElementById('hlN1').value, b = document.getElementById('hlN2').value;
      if (a.length < 10) return err('At least 10 characters.'); if (a !== b) return err('The two do not match.');
      client.auth.updateUser({ password: a }).then(function (r) { if (r.error) return err(r.error.message); RECOVER = false; history.replaceState(null, '', location.pathname); open(); }); };
  }
  function clearAuth() { try { Object.keys(localStorage).forEach(function (k) { if (/^sb-[a-z0-9]+-auth-token/.test(k)) localStorage.removeItem(k); }); } catch (e) {} }

  var LIST = {}, BODY = {};
  function body(p) {
    if (BODY[p]) return BODY[p];
    BODY[p] = client.from('hl_vault').select('body,enc').eq('path', p).maybeSingle().then(function (r) {
      if (r.error || !r.data) return null; return r.data.enc === 'base64' ? Uint8Array.from(atob(r.data.body), function (c) { return c.charCodeAt(0); }) : r.data.body; });
    return BODY[p];
  }
  function type(p) { var x = (p.split('.').pop() || '').toLowerCase(); return { html: 'text/html; charset=utf-8', json: 'application/json', jsonl: 'application/x-ndjson', csv: 'text/csv; charset=utf-8', txt: 'text/plain; charset=utf-8', md: 'text/markdown; charset=utf-8' }[x] || 'application/octet-stream'; }
  function wrapFetch() {
    if (window.__hlVaultFetch) return; var orig = window.fetch.bind(window); window.__hlVaultFetch = orig;
    window.fetch = function (input, init) {
      try {
        var u = new URL(typeof input === 'string' ? input : input.url, location.href);
        if (u.origin === location.origin && u.pathname.indexOf(DIR) === 0) { var p = u.pathname.slice(DIR.length) || 'index.html';
          if (LIST[p]) return body(p).then(function (b) { return b == null ? orig(input, init) : new Response(b, { status: 200, headers: { 'Content-Type': type(p) } }); }); }
      } catch (e) {}
      return orig(input, init);
    };
  }
  function open() {
    if (RECOVER) return newPassword();
    return client.auth.getUser().then(function (u) {
      if (!u || !u.data || !u.data.user) { clearAuth(); return signIn(u && u.error && /session|jwt/i.test(u.error.message || '') ? 'Your sign-in ended, for example after a password change. Sign in again.' : ''); }
      return client.rpc('hl_vault_me').then(function (m) {
        if (m.error) return show('<p class="err">The firm\u2019s store did not answer: ' + esc(m.error.message) + '</p><button type="button" onclick="location.reload()">Try again</button>');
        if (!m.data || !m.data.reader) return show('<p>This account, ' + esc(u.data.user.email) + ', is not on DashRite Advisory\u2019s list for HOT Leads.</p><p class="mut">The Chair adds people in Dash CRM.</p><button type="button" id="hlOut">Sign out</button>'), document.getElementById('hlOut').onclick = function () { client.auth.signOut({ scope: 'local' }).finally(function () { clearAuth(); location.reload(); }); };
        return client.from('hl_vault').select('path').then(function (l) {
          (l.data || []).forEach(function (r) { LIST[r.path] = 1; });
          if (!LIST[file]) return show('<p>' + esc(file) + ' is not in the firm\u2019s store.</p><p class="mut"><a href="index.html" style="color:#6fb4ff">Market index</a></p>');
          return body(file).then(function (b) {
            if (b == null || typeof b !== 'string') return show('<p class="err">This page could not be read from the store.</p>');
            wrapFetch(); window.__hlVault = { client: client, files: Object.keys(LIST).length, page: file };
            document.open(); document.write(b); document.close();
          });
        });
      });
    }).catch(function (e) { show('<p class="err">' + esc(e.message || e) + '</p><button type="button" onclick="location.reload()">Try again</button>'); });
  }
  fetch(API + '/api/public-config', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (cfg) {
    if (!cfg || !cfg.accounts || !cfg.accounts.enabled) throw new Error('Sign-in is not available right now.');
    return load(SB).then(function () {
      client = window.supabase.createClient(cfg.accounts.supabaseUrl, cfg.accounts.supabaseAnonKey, { auth: { persistSession: true, detectSessionInUrl: true } });
      if (client.auth.onAuthStateChange) client.auth.onAuthStateChange(function (ev) { if (ev === 'PASSWORD_RECOVERY') { RECOVER = true; newPassword(); } });
      return client.auth.getSession().then(function (r) { if (!r || !r.data || !r.data.session) return signIn(''); return open(); });
    });
  }).catch(function (e) { show('<p class="err">' + esc(e.message || e) + '</p><button type="button" onclick="location.reload()">Try again</button>'); });
})();
