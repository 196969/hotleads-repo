/* HOT Leads operations library (hl-ops.js) — read by today.html, scoreboard.html and the Dash hand-off. The Dash Starts Now!
   One read of the whole program: ledger-index.json (market order, contact data, the acquisition list) and the 52 outreach
   ledgers (<page>-outreach.json, built from the BD tracker lines on the rows by ledger.py), merged with the touches and
   stages logged in this browser on the market pages (localStorage dr-pipe-<page>, keyed by company). The merge is the one the
   market pages use: the later touch wins; a stop, bounce or suppression parks the row; a stage set in this browser stands.
   Nothing here writes to the repository. Figures are counted from what was read on this load, never typed. */
(function (g) {
  'use strict';
  var CAD = [0, 7, 14, 21, 28, 35];
  var LABEL = ['First approach', 'A second angle', 'The one-page proof', 'A short, direct ask', 'The call, from the published number', 'Close the loop'];
  var STOP = ['Reached', 'Meeting', 'Proposal', 'Won', 'Client', 'Lost', 'Parked'];
  function today() { var d = new Date(); return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10); }
  function addD(d, n) { var x = new Date(d + 'T12:00:00Z'); if (isNaN(x)) return ''; x.setUTCDate(x.getUTCDate() + n); return x.toISOString().slice(0, 10); }
  function days(a, b) { return Math.round((new Date(b + 'T12:00:00Z') - new Date(a + 'T12:00:00Z')) / 864e5); }
  function getJSON(u) { return fetch(u + (u.indexOf('?') < 0 ? '?t=' : '&t=') + Date.now(), { cache: 'no-store' }).then(function (r) { if (!r.ok) throw new Error(u + ' HTTP ' + r.status); return r.json(); }); }
  function local(page) { try { var v = JSON.parse(localStorage.getItem('dr-pipe-' + page) || '{}'); return v && typeof v === 'object' ? v : {}; } catch (e) { return {}; } }

  /* one row, merged: ledger record + this browser's log for the same company on the same page */
  function merge(rec, loc) {
    var ts = (rec.touches || []).filter(function (t) { return t && t.date && t.n; });
    var first = null, seq = 0, last = null;
    ts.forEach(function (t) { if (t.n === 1 && (!first || t.date < first)) first = t.date; if (t.n > seq) { seq = t.n; last = t.date; } });
    var m = { first: first, seq: seq, last: last, stage: '', why: '', note: '', localSeq: 0 };
    if (rec.terminal) { m.stage = 'Parked'; m.why = rec.terminal.state + (rec.terminal.reason ? ': ' + rec.terminal.reason : ''); }
    else if (seq) m.stage = 'Attempted';
    if (rec.stage && !rec.terminal) m.stage = rec.stage;   /* a captured reply: Reached */
    if (loc) {
      var ls = (loc.seq && loc.seq < 99) ? loc.seq : 0; m.localSeq = ls;
      var lf = loc.first || loc.touched || '';
      if (lf && (!m.first || lf < m.first)) m.first = lf;
      if (ls > m.seq) { m.seq = ls; m.last = loc.last || m.last; }
      if (loc.stage && loc.stage !== 'New' && !(rec.terminal && STOP.indexOf(loc.stage) < 0)) m.stage = loc.stage;
      if (loc.note) m.note = loc.note;
    }
    return m;
  }
  function plan(m) {
    if (STOP.indexOf(m.stage) > -1) return { stopped: m.stage };
    if (!m.first) return null;
    var n = m.seq || 1; if (n >= CAD.length) return { complete: true };
    return { n: n + 1, label: LABEL[n], channel: n + 1 === 5 ? 'call' : 'email', due: addD(m.first, CAD[n]) };
  }

  function load() {
    return getJSON('ledger-index.json').then(function (IX) {
      var pages = [];
      IX.markets.forEach(function (c) { c.pages.forEach(function (p, i) { pages.push({ market: c.market, name: c.name, page: p.replace(/\.html$/, ''), ledger: c.ledgers[i] }); }); });
      return Promise.all(pages.map(function (P) {
        return getJSON(P.ledger).then(function (L) { P.ok = true; P.L = L; return P; }).catch(function (e) { P.ok = false; P.err = String(e.message || e); return P; });
      })).then(function (PS) {
        var T = today(), rows = [], unread = PS.filter(function (p) { return !p.ok; });
        PS.forEach(function (P) {
          if (!P.ok) return;
          var loc = local(P.page);
          Object.keys(P.L.rows).forEach(function (k) {
            var r = P.L.rows[k]; if (!r || r.notOnPage) return;
            var m = merge(r, loc[r.company]); var p = plan(m);
            var auto = (r.dispositions || []).filter(function (d) { return d.code === 'auto-reply' || d.code === 'second-address'; });
            rows.push({ market: P.market, name: P.name, page: P.page, key: k, rec: r, m: m, p: p,
              company: r.company, tier: r.tier, status: r.status, dm: r.dm || '', city: r.city || '', phone: r.phone || '', ground: r.ground || '',
              address: ((r.touches || []).filter(function (t) { return t.address; }).slice(-1)[0] || {}).address || '',
              due: p && p.due ? p.due : '', late: p && p.due && p.due < T ? days(p.due, T) : 0, auto: auto, pilot: r.pilot || null });
          });
        });
        return { IX: IX, rows: rows, pages: PS, unread: unread, today: T };
      });
    });
  }

  function csv(rows, cols) {
    function q(v) { v = v == null ? '' : String(v); return /[",\n\r]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; }
    return '﻿' + [cols.map(function (c) { return q(c[0]); }).join(',')].concat(rows.map(function (r) { return cols.map(function (c) { return q(c[1](r)); }).join(','); })).join('\r\n') + '\r\n';
  }
  function download(name, text) {
    var b = new Blob([text], { type: 'text/csv;charset=utf-8' }), a = document.createElement('a');
    a.href = URL.createObjectURL(b); a.download = name; document.body.appendChild(a); a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 500);
  }
  function rowLink(r) { return r.page + '.html#row-' + encodeURIComponent(r.key); }

  /* Dash hand-off: the two Dash Growth imports, column labels exactly as Dash's own fields (Target accounts; Prospects).
     Dash maps every column by its label (or key); a column Dash does not know is ignored, so nothing here can write a field
     Dash did not define. A stage reached on the market page decides the Target account status. */
  var STATE = { 'florida': 'FL', 'georgia': 'GA', 'south-carolina': 'SC', 'north-carolina': 'NC', 'tennessee': 'TN', 'virginia': 'VA', 'wisconsin': 'WI', 'iowa': 'IA', 'illinois': 'IL', 'new-jersey': 'NJ', 'indiana': 'IN',
    'kentucky': 'KY', 'utah': 'UT', 'missouri': 'MO', 'minnesota': 'MN', 'oregon': 'OR', 'new-york': 'NY', 'michigan': 'MI', 'california': 'CA', 'ohio': 'OH', 'washington': 'WA', 'las-vegas': 'NV', 'colorado': 'CO', 'arizona': 'AZ', 'pennsylvania': 'PA', 'texas': 'TX' };
  function dashStatus(r) {
    var s = r.m.stage; if (s === 'Proposal' || s === 'Won' || s === 'Client') return 'Handed to Dash CRM'; if (s === 'Meeting') return 'Meeting'; if (s === 'Lost' || s === 'Parked') return 'Not now';
    if (r.m.seq) return 'Contacted'; return 'Target';
  }
  function dashIntent(r) { var s = r.m.stage; if (s === 'Meeting' || s === 'Proposal' || s === 'Won') return 'Asked for a call'; if (s === 'Reached') return 'Replied'; return 'None'; }
  function dashAccounts(rows) {
    return csv(rows, [['Company', function (r) { return r.company; }], ['Industry', function (r) { return r.ground; }], ['City', function (r) { return r.city; }],
      ['State', function (r) { return STATE[r.market] || r.name; }], ['Fit', function (r) { return r.tier === 'A' ? 'A, best fit' : r.tier === 'B' ? 'B, good fit' : 'C, maybe'; }],
      ['Source', function () { return 'HOT Leads'; }], ['Status', dashStatus]]);
  }
  function dashProspects(rows) {
    return csv(rows, [['Name', function (r) { return r.dm || ('Owner of ' + r.company); }], ['Title', function () { return ''; }], ['Work email', function (r) { return r.address; }],
      ['Phone', function (r) { return r.phone; }], ['Strongest signal', dashIntent],
      ['Note', function (r) {
        var t = (r.rec.touches || []).map(function (x) { return 'touch ' + x.n + ' ' + x.date; }).join('; ');
        return r.company + ' (' + r.name + ', HOT Leads ' + r.page + ' #' + r.key + ')' + (t ? ' · ' + t : '') + (r.m.stage ? ' · stage ' + r.m.stage : '') + (r.m.why ? ' · ' + r.m.why : '') + (r.m.note ? ' · ' + r.m.note : '');
      }]]);
  }

  g.HLOps = { CAD: CAD, LABEL: LABEL, STOP: STOP, today: today, addD: addD, days: days, load: load, merge: merge, plan: plan, csv: csv, download: download,
    rowLink: rowLink, dashAccounts: dashAccounts, dashProspects: dashProspects, dashStatus: dashStatus, STATE: STATE };
})(window);
