'use strict';
/* The PhysicRoll page. Vanilla JavaScript, no external assets. Everything a person reads
   comes from the plain-language layer (physicroll.band_plain) through the API. */
(function () {
  var TOKEN = document.querySelector('meta[name="band-app-token"]').content;
  var M = null;                       // /api/meta
  var Q = {};                         // question id -> question
  var S = {
    view: 'front', step: 'see', presetId: 'foil_mill', caseFile: null, presetsExtra: [],
    wayIn: null,                      // SPEC24 package 10: 'causes' or 'setup' (front screen first)
    answers: {values: {}, origins: {}, own_mill: false, name: ''},
    touched: {}, suggested: {}, profile: 'quick', check: null, errors: {}, generalError: null,
    checkSeq: 0, run: null, runAnswers: null, summary: null, baseSummary: null,
    openCause: null, pending: {}, pendingOrigins: {}, openChecks: {}, whatif: null,
    compare: null, drawer: false, runs: [], poll: null, banner: null, productInfo: null,
    otherOpen: false,
    // what is drawn comes ONLY from the server's drawing model of the built case
    model: null, modelKey: null, modelStale: false, drawnKey: null,
    focusSel: null, editChain: null, busy: false,
    rev: 0, ctx: 0, nav: 0, appliedRev: -1, defaultsReq: 0, openReq: 0,
    // interface review package 3: runs going on (the mark on "Previous runs"), a finished run
    // whose result is not opened yet, and the browser history of the screens
    active: {}, doneRun: null, popping: false, restoring: false, bannerSpot: null
  };
  var app = document.getElementById('app');

  // ------------------------------------------------------------------ a script error (SPEC28 package 5)
  // 5.1: an error the page did not catch (window "error", "unhandledrejection", and the shared
  // .catch at the end of every request chain) shows one bar: "Part of this page failed to
  // draw…", and is sent to the app (POST /api/client-error: the error's own words and where it
  // happened, never an answer; at most 4 KiB). The app writes it to its log (desktop mode) or to
  // the window it was started from. A page in an error loop sends at most ERR_SENT_MAX reports,
  // each different message once; the app has a cap of its own.
  var ERR_SENT_MAX = 10, ERR_BYTES_MAX = 4096;
  var ERR = {sent: 0, seen: {}};
  function errText(x, n) { return String(x === null || x === undefined ? '' : x).slice(0, n); }
  function reportError(kind, err, where) {
    try {
      var e = err && typeof err === 'object' ? err : {message: err};
      var msg = errText(e.message || e.name || 'unknown error', 300);
      var key = kind + '|' + msg + '|' + (where && where.part || '');
      if (ERR.sent >= ERR_SENT_MAX || ERR.seen[key]) { return; }
      ERR.seen[key] = true; ERR.sent += 1;
      var b = {kind: kind, message: msg, view: S && S.view ? S.view : 'start'};
      if (where && where.part) { b.part = errText(where.part, 120); }
      if (where && where.source) { b.source = errText(String(where.source).replace(/^.*\//, ''), 80); }
      if (where && isFinite(where.line)) { b.line = Number(where.line); }
      if (where && isFinite(where.column)) { b.column = Number(where.column); }
      if (e.stack) { b.stack = errText(String(e.stack).split('\n').slice(0, 8).join('\n'), 1500); }
      var text = JSON.stringify(b);
      if (text.length > ERR_BYTES_MAX - 100) { delete b.stack; text = JSON.stringify(b); }
      fetch('/api/client-error', {method: 'POST', headers: {'X-Band-App-Token': TOKEN, 'Content-Type': 'application/json'}, body: text})
        .then(function (r) { return r.text(); }).then(function () { /* sent */ }, function () { /* the app does not answer: nothing more to do */ });
      if (window.console && console.error) { console.error('band app page: ' + kind + ': ' + msg); }
    } catch (ignore) { /* reporting never fails the page */ }
  }
  var ERR_BAR = '<p><span><strong>Part of this page failed to draw.</strong> Your answers and runs are safe. Reload the page.</span>' +
    '<button type="button" class="btn primary" data-reload="1">Reload the page</button></p>';
  function showErrBar() {
    var b = document.getElementById('errbar');
    if (!b) {
      b = document.createElement('div'); b.id = 'errbar'; b.className = 'errbar'; b.setAttribute('role', 'alert');
      document.body.insertBefore(b, app);
    }
    if (b.innerHTML !== ERR_BAR) { b.innerHTML = ERR_BAR; }
    errBarHeight();
  }
  // the result's own sticky bar stays below the error bar (both stay at the top)
  function errBarHeight() {
    var b = document.getElementById('errbar');
    if (b) { document.body.classList.add('has-errbar'); document.documentElement.style.setProperty('--errbar-h', b.offsetHeight + 'px'); }
  }
  window.addEventListener('resize', errBarHeight);
  // the shared end of every request chain (and the window's own error events)
  function pageFailed(err, where) { reportError(where && where.kind || 'error', err, where); showErrBar(); }
  window.addEventListener('error', function (e) {
    if (e.target && e.target !== window) { return; }          // a file that did not load, not a script error
    pageFailed(e.error || e.message, {kind: 'error', source: e.filename, line: e.lineno, column: e.colno});
  });
  window.addEventListener('unhandledrejection', function (e) { pageFailed(e.reason, {kind: 'rejection'}); });
  // 5.2: one part of a result (a card, an add-on card) that fails to draw is a small card in
  // its place; the rest of the result is drawn as it is
  function partFailed(title, err) {
    reportError('part', err, {part: title});
    return '<section class="card partfail" role="note"><p>This part could not be drawn: <strong>' + esc(title) + '</strong>. The full report has it.</p></section>';
  }
  // issue 100: the parts the app itself could not form (named in the summary; the rest is drawn)
  function failedParts(sum) {
    return (Array.isArray(sum.failed_parts) ? sum.failed_parts : []).map(function (t) {
      return '<section class="card partfail" role="note"><p>' + esc(t) + '</p></section>';
    }).join('');
  }
  function drawPart(title, fn) { try { return fn(); } catch (err) { return partFailed(title, err); } }

  // ------------------------------------------------------------------ helpers
  function esc(s) {
    return String(s === null || s === undefined ? '' : s).replace(/[&<>"']/g, function (c) {
      return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c];
    });
  }
  function isNum(x) { return typeof x === 'number' && isFinite(x); }
  function sig(x, n) {
    if (!isNum(x)) { return '–'; }
    if (x === 0) { return '0'; }
    var d = Math.max(0, (n || 3) - 1 - Math.floor(Math.log10(Math.abs(x))));
    var v = Number(x.toFixed(Math.min(d, 10)));
    return v.toLocaleString('en-GB', {maximumFractionDigits: Math.min(d, 10)});
  }
  function um(m) { return isNum(m) ? sig(m * 1e6, 3) + ' µm' : '–'; }
  // a small length (a tolerance, a band width) in mm without rounding it away: 0.05 mm, 13 mm
  function mmSmall(m) { if (!isNum(m)) { return '–'; } var x = m * 1000; return (Math.abs(x) >= 10 ? Math.round(x).toLocaleString('en-GB') : sig(x, 2)) + ' mm'; }
  function mmInt(m) { return isNum(m) ? Math.round(m * 1000).toLocaleString('en-GB') + ' mm' : '–'; }
  function gauge(m) {
    if (!isNum(m)) { return '–'; }
    return m < 1e-3 ? sig(m * 1e6, 3) + ' µm' : sig(m * 1e3, 3) + ' mm';
  }
  function mpm(ms) { return isNum(ms) ? sig(ms * 60, 3) + ' m/min' : '–'; }
  function degc(c) { return isNum(c) ? Math.round(c) + ' °C' : '–'; }
  function clone(o) { return JSON.parse(JSON.stringify(o)); }
  function same(a, b) { return JSON.stringify(a) === JSON.stringify(b); }
  function el(sel) { return app.querySelector(sel); }
  // issue 88, family 4: how to read a card, a table or a chart: one short text and, where it has
  // more to say, every point in the fold behind it. "key" keeps the fold open over a redraw,
  // "about" says to a screen reader what it reads. A summary stored before revision 12 has no
  // points: its one long text stands as it was.
  function howTo(text, points, key, about) {
    var p = '<p class="howto">' + esc(text) + '</p>';
    if (!points || !points.length) { return p; }
    key = 'how_' + key;
    return '<div class="howbox">' + p + ' <details class="howmore" data-more="' + esc(key) + '"' + (S.openMore && S.openMore[key] ? ' open' : '') + '><summary>How to read this<span class="sr">: ' + esc(about) + '</span></summary><ul class="small">' +
      points.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></details></div>';
  }

  // SPEC28 package 3: the summaries this page reads: schema name -> the highest revision it was
  // written for (band_plain.SCHEMA and SCHEMA_REVISION; tests/test_band_app_schema.py keeps them
  // equal). A summary stored without "schema_revision" is revision 1. Any other summary (another
  // name, a higher revision) is not drawn: its run opens with its report and files only.
  // Revision 2 (SPEC28 package 8) only adds keys, so revision 1 and unversioned summaries open
  // as before. Revision 3 (SPEC28 package 9) adds room_share and friction_ends (the controls that
  // need them are drawn only where a summary has them). Revision 4 (SPEC28 package 10) adds the
  // chart points of the tail tables (a row and its point mark each other only where it has them).
  var SUMMARY_READS = {'physicroll.band_plain.v1': 17};
  function summaryReadable(sum) {
    if (!sum || typeof sum !== 'object' || typeof sum.schema !== 'string' ||
        !Object.prototype.hasOwnProperty.call(SUMMARY_READS, sum.schema)) { return false; }
    var rev = sum.schema_revision === undefined ? 1 : sum.schema_revision;
    return typeof rev === 'number' && rev % 1 === 0 && rev >= 1 && rev <= SUMMARY_READS[sum.schema];
  }

  function api(method, path, body) {
    var opt = {method: method, headers: {'X-Band-App-Token': TOKEN}};
    if (body !== undefined) {
      opt.headers['Content-Type'] = 'application/json';
      opt.body = JSON.stringify(body);
    }
    // SPEC28 4.6 (O20): a time limit on every request; a request given up is "no answer"
    var ctl = window.AbortController ? new AbortController() : null, timer = null;
    if (ctl) { opt.signal = ctl.signal; timer = setTimeout(function () { ctl.abort(); }, limitFor(method, path)); }
    return fetch(path, opt).then(function (r) {
      return r.json().then(function (d) { return {status: r.status, data: d}; },
                          function () { if (ctl && ctl.signal.aborted) { throw new Error('time limit'); } return {status: r.status, data: {}}; });
    }).then(function (res) {
      if (timer) { clearTimeout(timer); }
      // SPEC28 4.2: the app was restarted (a new session token): the page reloads itself once
      if (res.status === 403 && res.data && res.data.error && res.data.error.code === 'token') { return tokenRefused(); }
      connBack();
      return res;
    }, function () {
      if (timer) { clearTimeout(timer); }
      connLost();
      return {status: 0, data: {error: {text: NO_ANSWER_TEXT}}};
    });
  }
  // ------------------------------------------------------------------ the connection (SPEC28 package 4)
  // time limits (O20): 60 s for the questions read at start, 15 s for each look at a run, 20 s
  // for everything else (checks, edits, starts, lists, files)
  var LIMIT_MS = {meta: 60000, poll: 15000, other: 20000};
  function limitFor(method, path) {
    if (path === '/api/meta') { return LIMIT_MS.meta; }
    if (method === 'GET' && /^\/api\/runs\/[0-9a-f]{32}$/.test(path)) { return LIMIT_MS.poll; }
    return LIMIT_MS.other;
  }
  var NO_ANSWER_TEXT = 'The app does not answer. This page tries again by itself.';
  // 4.1: while the app does not answer, a bar says so and the page asks again after 1, 2, 4 and
  // 8 s, then every 15 s, without end; what waited for it goes on when it answers
  var CONN = {down: false, restarted: false, tries: 0, timer: null, probing: false, then: {}};
  function retryDelay(n) { return [1000, 2000, 4000, 8000][n] || 15000; }
  function connLost() {
    if (S.stopped) { return; }                // SPEC28 7.2: the app was quit from this page
    if (!CONN.down) { CONN.down = true; CONN.tries = 0; paintConn(); paintMark(); }
    if (!CONN.timer && !CONN.probing) { CONN.timer = setTimeout(probe, retryDelay(CONN.tries)); }
  }
  function probe() {
    CONN.timer = null; CONN.probing = true; CONN.tries += 1;
    api('GET', '/api/runs?limit=1').then(function (r) { CONN.probing = false; if (r.status === 0) { connLost(); } }).catch(pageFailed);
  }
  function connBack() {
    if (!CONN.down) { return; }
    CONN.down = false; CONN.tries = 0;
    if (CONN.timer) { clearTimeout(CONN.timer); CONN.timer = null; }
    paintConn(); paintMark();
    var then = CONN.then; CONN.then = {};
    Object.keys(then).forEach(function (k) { then[k](); });
  }
  // what to do when the app answers again (one task per name: the last one asked for)
  function whenBack(name, fn) { CONN.then[name] = fn; }
  function paintConn() {
    var b = document.getElementById('connbar');
    if (!b) { return; }
    var html = CONN.restarted === 'reloading' ? '<p><span><strong>The app was restarted.</strong> Reloading this page…</span></p>' :
      CONN.restarted ? '<p><span><strong>The app was restarted.</strong> Reload this page to go on.</span><button type="button" class="btn primary" data-reload="1">Reload the page</button></p>' :
      CONN.down ? '<p><span><strong>The app does not answer.</strong> Trying again…</span><span class="small">If you closed the app, start it again. Your answers stay on this page.</span></p>' : '';
    if (b.innerHTML !== html) { b.innerHTML = html; }
    // a view that says it in its own line (a run being opened or waited for) shows no bar
    var own = document.getElementById('run-conn');
    b.hidden = !html || (!CONN.restarted && !!own && !own.hidden);
  }
  // 4.2: a refused session token means the app was restarted. The unsent answers are saved and,
  // after a moment that says so, the page reloads once (the drawer opens again if it was open); a
  // second refusal within 10 s of that reload asks the person to reload (no loop)
  // the mark of that reload is kept with the unsent answers (ssGet, ssSet: session storage,
  // this tab only; without it the page asks instead of reloading)
  function reloadMark() {
    var m = ssGet();
    return m && m.reloaded && isNum(m.reloaded.at) ? m.reloaded : null;
  }
  function tokenRefused() {
    if (!CONN.reloading && !S.stopped) {
      CONN.reloading = true;
      var last = reloadMark(), kept = false;
      if (!last || Date.now() - last.at > 10000) {
        if (persistTimer) { clearTimeout(persistTimer); }
        persistNow();
        var mark = {at: Date.now(), drawer: !!S.drawer}, saved = ssGet() || {};
        saved.reloaded = mark; ssSet(saved);
        var back = reloadMark(); kept = !!back && back.at === mark.at;
      }
      CONN.down = false; CONN.restarted = kept ? 'reloading' : true; paintConn(); paintMark();
      if (kept) { setTimeout(function () { window.location.reload(); }, 400); }
    }
    return new Promise(function () { /* the page reloads or asks to: this reply is not used */ });
  }
  // after a reload made by a refused token: the drawer opens again if it was open
  function afterReload() {
    var m = reloadMark();
    return m && Date.now() - m.at < 10000 ? m : null;
  }
  // 4.3: the id of one start, sent again unchanged when the start is retried
  function requestId() {
    var a = new Uint8Array(12), out = '';
    try { window.crypto.getRandomValues(a); } catch (err) { for (var j = 0; j < a.length; j++) { a[j] = Math.floor(Math.random() * 256); } }
    for (var i = 0; i < a.length; i++) { out += ('0' + a[i].toString(16)).slice(-2); }
    return out;
  }
  // a start (a run, a what-if, an update, a rerun, the second step): one id; sent again with the
  // same id while it gets no answer and the person stays where they pressed it (the app starts it
  // once); onWait(true) while it waits for the app, onWait(false) when it answers
  function startCall(path, b, nav, onWait) {
    b.request_id = requestId();
    var n = 0;
    return new Promise(function (resolve) {
      (function send() {
        api('POST', path, b).then(function (r) {
          if (r.status !== 0 || nav !== S.nav) { if (onWait && n) { onWait(false); } resolve(r); return; }
          if (onWait) { onWait(true); }
          setTimeout(send, retryDelay(n++));
        }).catch(pageFailed);
      })();
    });
  }
  // ------------------------------------------------------------------ unsent answers (package 3)
  // finding 10: the answers not yet run and the screen are kept in the browser's session storage
  // (this tab only, gone when it closes) and given back after a reload. Nothing else is stored;
  // every access may fail (storage off, private mode): the page then works the same without it.
  var STORE_KEY = 'physicroll-band-app-unsent-v1';
  function ssGet() {
    try { var t = window.sessionStorage.getItem(STORE_KEY); return t ? JSON.parse(t) : null; } catch (err) { return null; }
  }
  function ssSet(obj) { try { window.sessionStorage.setItem(STORE_KEY, JSON.stringify(obj)); } catch (err) { /* no storage */ } }
  function ssDel() { try { window.sessionStorage.removeItem(STORE_KEY); } catch (err) { /* no storage */ } }
  var persistTimer = null;
  // issue 100: a run was started from these answers: they are the run's now, no longer unsent
  function answersRan(rev) {
    if (rev !== S.rev) { return; }        // changed since the start: still unsent
    S.ranRev = rev;
    if (persistTimer) { clearTimeout(persistTimer); persistTimer = null; }
    ssDel();
  }
  function schedulePersist() {
    if (S.restoring || !M) { return; }
    if (persistTimer) { clearTimeout(persistTimer); }
    persistTimer = setTimeout(persistNow, 250);
  }
  function persistNow() {
    persistTimer = null;
    if (S.restoring || !M) { return; }
    var own = {}, origins = {};
    Object.keys(S.touched).forEach(function (k) {
      if (!Q[k]) { return; }
      own[k] = S.answers.values[k] === undefined ? null : S.answers.values[k];
      if (S.answers.origins[k]) { origins[k] = S.answers.origins[k]; }
    });
    var pid = S.presetId, ref = null;
    try { ref = preset().ref || null; } catch (err) { ref = null; }
    // pull request 12 review: the answers one answer sets (alloy_stated) are touched answers and
    // saved as such; which of them were set that way, and the flow-stress estimate's mark as it
    // is (true, false or not set: each draws differently), are kept with them
    var pfe = S.answers.pass_flow_stress_estimated;
    var before = ssGet();                 // SPEC28 4.2: the mark of a reload made by a restart stays
    // issue 100: answers unchanged since their run was started are not "not run yet"
    ssSet({v: 1, ran: S.ranRev === S.rev ? true : undefined, reloaded: before && before.reloaded ? before.reloaded : undefined, way: S.wayIn, step: S.step, preset: pid, preset_run: ref && ref.run ? ref.run : null, profile: S.profile,
      values: own, origins: origins, own_mill: !!S.answers.own_mill, name: S.answers.name || '',
      dependent: Object.keys(S.dependent || {}).filter(function (k) { return S.touched[k]; }),
      flow_estimated: pfe === true || pfe === false ? pfe : null,
      setup_view: S.setupView || null,          // SPEC28 package 9: a display choice, kept with the unsent answers
      view3d: V3.on ? true : undefined,         // issue 97: the 3D view, a display choice kept the same way
      view3d_shut: V3.on && V3.shut ? true : undefined});   // its picture folded away in steps 1 and 2
  }
  // a stored answer is put back only in a shape the question takes; the server then checks the
  // whole as it checks typing, and an answer it refuses is dropped, not applied
  function shapeOk(q, v) {
    if (v === null) { return true; }
    if (q.kind === 'number') { return isNum(v); }
    if (q.kind === 'yesno') { return typeof v === 'boolean'; }
    if (q.kind === 'choice') { return q.choices.some(function (c) { return same(c.value, v); }); }
    if (q.kind === 'text') { return typeof v === 'string' && v.length <= 2000; }
    if (q.kind === 'positions' || q.kind === 'numbers' || q.kind === 'nozzles') { return Array.isArray(v) && v.every(function (x) { return isNum(x) || (Array.isArray(x) && x.every(isNum)); }); }
    if (q.kind === 'list') { return Array.isArray(v) && v.every(function (r) { return r && typeof r === 'object' && !Array.isArray(r); }); }
    return false;
  }
  // (a promise of) {restored: n, dropped: [question words], lost_file: bool}, or null
  function restoreUnsent(saved) {
    if (!saved || saved.v !== 1 || typeof saved.values !== 'object' || !saved.values) { return Promise.resolve(null); }
    S.restoring = true;
    var info = {restored: 0, dropped: [], lost_file: false, ran: !!saved.ran};
    var start;
    if (saved.preset === 'case_file') { info.lost_file = true; start = Promise.resolve(false); }
    else if (saved.preset_run && /^[0-9a-f]{32}$/.test(String(saved.preset_run))) {
      start = api('GET', '/api/runs/' + saved.preset_run + '/reopen').then(function (r) {
        if (r.status !== 200) { return false; }
        var ro = r.data;
        if (ro.preset_info) { var inf = ro.preset_info; inf.id = 'run_' + saved.preset_run; inf.ref = ro.preset; S.presetsExtra.push(inf); setPreset(inf.id); }
        else if (M.presets.some(function (p) { return p.id === ro.preset; })) { setPreset(ro.preset); }
        else { return false; }
        return true;
      });
    } else if (M.presets.some(function (p) { return p.id === saved.preset; })) { setPreset(saved.preset); start = Promise.resolve(true); }
    else if (saved.preset === S.presetId) { start = Promise.resolve(true); }
    else { info.lost_preset = true; start = Promise.resolve(false); }   // never put on another mill
    return start.then(function (ok) {
      if (!ok) { S.restoring = false; return info.lost_file || info.lost_preset ? info : null; }
      var ids = [];
      Object.keys(saved.values).forEach(function (k) {
        var q = Q[k], v = saved.values[k];
        if (!q || !shapeOk(q, v)) { info.dropped.push(q ? qWord(q) : k); return; }
        S.answers.values[k] = v === null && q.origin_tracked ? clone(pv(k)) : v;
        var o = saved.origins && saved.origins[k];
        // a stored "preset" on a value other than the starting point's comes back "estimated"
        if (q.origin_tracked) { S.answers.origins[k] = originFor(k, ['measured', 'estimated', 'preset'].indexOf(o) >= 0 ? o : 'estimated'); }
        else if (o === 'product' && k === 'recipe_product_gauge') { S.answers.origins[k] = o; }
        if (o === 'gauge' && k === 'doubled') { S.answers.origins[k] = o; }
        S.touched[k] = true; ids.push(k);
      });
      S.dependent = {};
      (Array.isArray(saved.dependent) ? saved.dependent : []).forEach(function (k) { if (Q[k] && S.touched[k]) { S.dependent[k] = true; } });
      if (typeof saved.name === 'string') { S.answers.name = saved.name.slice(0, 200); }
      S.answers.own_mill = saved.own_mill === true;
      if (saved.flow_estimated === true || saved.flow_estimated === false) { S.answers.pass_flow_stress_estimated = saved.flow_estimated; }
      if (saved.profile === 'quick' || saved.profile === 'detailed') { S.profile = saved.profile; }
      if (['pass', 'route', 'both'].indexOf(saved.setup_view) >= 0) { S.setupView = saved.setup_view; }
      if (saved.way && M.ways_in.some(function (w) { return w.id === saved.way; })) { S.wayIn = saved.way; }
      touch();
      return dropRefused(ids, info, 0);
    }).then(function (res) { S.restoring = false; if (res && res.ran) { S.ranRev = S.rev; } S.banner = null; S.bannerBack = null; schedulePersist(); return res; },
      function () { S.restoring = false; return null; });
  }
  function dropRefused(ids, info, n) {
    // nothing restored to test (no answer of the person's in the store): no check is sent; the
    // screen the address opens checks its own inputs (a step), or needs none (a run)
    if (!ids.length) { info.restored = 0; return Promise.resolve(info); }
    // SPEC28 4.5: on the set-up path without a product the app refuses every check: the restored
    // answers are checked with the first check, when a product is chosen
    if (checkHeld()) { info.restored = ids.filter(function (k) { return !(S.dependent && S.dependent[k]); }).length; return Promise.resolve(info); }
    return api('POST', '/api/case/check', body()).then(function (r) {
      var q = r.status === 400 && r.data.error ? r.data.error.question : null;
      if (q && ids.indexOf(q) >= 0 && n < 40) {
        // the server does not accept this stored answer: dropped, back to the starting point's
        S.answers.values[q] = clone(pv(q));
        if (Q[q].origin_tracked) { S.answers.origins[q] = 'preset'; }
        delete S.touched[q]; ids.splice(ids.indexOf(q), 1); info.dropped.push(qWord(Q[q]));
        touch();
        return dropRefused(ids, info, n + 1);
      }
      info.restored = ids.filter(function (k) { return !(S.dependent && S.dependent[k]); }).length;   // answers the person gave
      return info;
    });
  }
  // a count of the answers the person gave that a change of starting point would replace: an
  // answer they touched that differs from the starting point's own value (a typical mill keeps
  // the answers of the first two steps)
  function givenCount(targetKind) {
    var p = preset(), n = 0;
    Object.keys(S.touched).forEach(function (k) {
      // an answer set by another answer (alloy_stated by the alloy) is not one more answer given
      if (!Q[k] || (S.dependent && S.dependent[k])) { return; }
      var a = S.answers.values[k], b = p.answers.values[k];
      // package 4: a value marked "measured" (its origin changed, the value not) is an answer too
      var oa = S.answers.origins[k] || 'preset', ob = (p.answers.origins || {})[k] || 'preset';
      if (same(a === undefined ? null : a, b === undefined ? null : b) && (!Q[k].origin_tracked || oa === ob)) { return; }
      if (targetKind === 'mill' && ['see', 'rolling'].indexOf(stepOf(k)) >= 0) { return; }
      n += 1;
    });
    return n;
  }

  // ------------------------------------------------------------------ history (package 3)
  // finding 10: one history entry for the front screen, each step and each result (by run id),
  // so Back and Forward move one screen; the address reopens that screen after a reload
  function stateUrl(st) {
    return st.screen === 'run' ? '?run=' + st.id : st.screen === 'step' ? '?way=' + st.way + '&step=' + st.step : location.pathname;
  }
  function histSet(st) {
    if (S.popping || !window.history || !history.pushState) { return; }
    var cur = history.state;
    try {
      if (S.histInit && cur && cur.screen === st.screen && cur.id === st.id && cur.way === st.way && cur.step === st.step) { return; }
      if (!S.histInit) { history.replaceState(st, '', stateUrl(st)); S.histInit = true; } else { history.pushState(st, '', stateUrl(st)); }
    } catch (err) { /* history not available */ }
  }
  function stateFromUrl() {
    var q = {};
    String(location.search || '').replace(/^\?/, '').split('&').forEach(function (kv) { var i = kv.indexOf('='); if (i > 0) { q[decodeURIComponent(kv.slice(0, i))] = decodeURIComponent(kv.slice(i + 1)); } });
    if (q.run && /^[0-9a-f]{32}$/.test(q.run)) { return {screen: 'run', id: q.run}; }
    if (q.way && q.step) { return {screen: 'step', way: q.way, step: q.step}; }
    return {screen: 'front'};
  }
  function goState(st) {
    S.popping = true;
    try {
      if (st && st.screen === 'run' && st.id) { openRun(st.id); }
      else if (st && st.screen === 'step' && M.ways_in.some(function (w) { return w.id === st.way; })) {
        if (S.wayIn !== st.way) { S.wayIn = st.way; touch(); scheduleCheck(); }
        goStep(stepIds().indexOf(st.step) >= 0 ? st.step : stepIds()[0]);
      } else { stopPoll(); renderFront(); }
    } finally { S.popping = false; }
  }
  window.addEventListener('popstate', function (e) { if (M) { S.drawer = false; renderDrawer(); goState(e.state || stateFromUrl()); } });

  // ------------------------------------------------------------------ a question first (package 3)
  // a real dialog that takes the focus and gives it back to the control used; Escape or
  // "Keep" answers no. Without dialog support the browser's own confirm is used.
  function askFirst(text, yes, no, back) {
    var ret = back || document.activeElement;
    return new Promise(function (resolve) {
      var dlg = document.createElement('dialog');
      if (!dlg.showModal) { resolve(window.confirm(text)); return; }
      dlg.className = 'ask'; dlg.setAttribute('role', 'alertdialog'); dlg.setAttribute('aria-labelledby', 'ask-t');
      dlg.innerHTML = '<p id="ask-t">' + esc(text) + '</p><div class="askbtns"><button type="button" class="btn" data-ask-no="1">' + esc(no) + '</button>' +
        '<button type="button" class="btn primary" data-ask-yes="1">' + esc(yes) + '</button></div>';
      document.body.appendChild(dlg);
      var done = false;
      function finish(v) {
        if (done) { return; } done = true;
        if (dlg.open) { dlg.close(); } dlg.remove();
        if (ret && ret.isConnected && ret.focus) { ret.focus({preventScroll: true}); }
        resolve(v);
      }
      dlg.querySelector('[data-ask-yes]').addEventListener('click', function () { finish(true); });
      dlg.querySelector('[data-ask-no]').addEventListener('click', function () { finish(false); });
      dlg.addEventListener('cancel', function (e) { e.preventDefault(); finish(false); });
      dlg.showModal();
      dlg.querySelector('[data-ask-no]').focus();
    });
  }
  function answersWord(n) { return n + ' answer' + (n === 1 ? '' : 's'); }

  function apiBlob(path) {
    // SPEC28 4.6: a file of a run has the time limit of the other requests
    var ctl = window.AbortController ? new AbortController() : null, timer = null, opt = {headers: {'X-Band-App-Token': TOKEN}};
    if (ctl) { opt.signal = ctl.signal; timer = setTimeout(function () { ctl.abort(); }, LIMIT_MS.other); }
    return fetch(path, opt).then(function (r) {
      if (!r.ok) { throw new Error('not available'); }
      return r.blob();
    }).then(function (b) { if (timer) { clearTimeout(timer); } return b; }, function (err) { if (timer) { clearTimeout(timer); } throw err; });
  }

  // ------------------------------------------------------------------ answers
  function preset() {
    // never fall back silently to another mill: an unknown id is an error the page shows
    var all = M.presets.concat(S.presetsExtra);
    for (var i = 0; i < all.length; i++) { if (all[i].id === S.presetId) { return all[i]; } }
    throw new Error('unknown starting point ' + S.presetId);
  }
  function pv(id) { var v = preset().answers.values[id]; return v === undefined ? null : v; }
  function val(id) { var v = S.answers.values[id]; return v === undefined ? null : v; }
  // a question with a condition (for example the Tome-form hardening values) shows only when
  // the answer it depends on has one of the listed values
  function visible(q) { return shown(q) && (!q.show_if || q.show_if.values.indexOf(val(q.show_if.question)) >= 0) && (!q.show_rule || showRule(q.show_rule)) && kindShow(q); }
  // issue 101: for one kind of fault a question can wait for another answer (null: not answered)
  function kindShow(q) { var s = q.kind_show && !isSetup() ? q.kind_show[faultKind()] : null; return !s || s.values.indexOf(val(s.question)) >= 0; }
  // issue 95 rank 9: battery foil only, or a product annealed after the last pass only, soft or
  // partly (the engine's own lists; a temper that is still the starting point's is no answer)
  function showRule(rule) {
    var R = M.setup_addon_groups[0].show_rules, p = val('product'), battery = R.battery.indexOf(p) >= 0;
    if (rule === 'battery_foil') { return battery; }
    if (battery) { return rule === 'battery_or_annealed'; }
    var t = S.answers.origins.temper === 'preset' ? '' : String(val('temper') || '').replace(/-/g, ' ').trim().replace(/\s+/g, ' ').toLowerCase();
    return t ? R.soft_tempers.indexOf(t) >= 0 || R.partial_tempers.indexOf(t) >= 0 || new RegExp(R.partial_pattern).test(t) :
      R.always_annealed.indexOf(p) >= 0 || R.always_partly_annealed.indexOf(p) >= 0;
  }
  function shown(q) {
    if (q.unknown !== 'preset') { return true; }
    var vals = preset().answers.values;
    if (Object.prototype.hasOwnProperty.call(vals, q.id)) { return true; }
    var key = q.key;
    for (var i = 0; i < M.sections.length; i++) {
      var sec = M.sections[i];
      if (key.indexOf(sec + '.') === 0) {
        var parent = sec.split('.').slice(0, -1).join('.');
        if (!parent) { return true; }
        for (var k in vals) {
          if (Q[k] && Q[k].key.indexOf(parent + '.') === 0) { return true; }
        }
      }
    }
    return false;
  }
  // pull request 12 review: origin "preset" means "the starting point's value" (the case then
  // takes that value whatever the field holds); on any other value it would make the run compute
  // with the typical value while the field shows another, so there it is "estimated"
  function originFor(id, o) {
    return o === 'preset' && Q[id] && Q[id].origin_tracked && !same(val(id), pv(id)) ? 'estimated' : o;
  }
  // the mill modulus of the whole stand and the housing stiffness say the same stand twice: giving
  // one sets the other back to the starting point's (the check says what follows from it)
  var TWIN = {stretch_modulus: 'mill_modulus', mill_modulus: 'stretch_modulus'};
  function onlyOne(id) {
    var t = TWIN[id];
    if (!t || !Q[t] || (S.answers.origins[t] || 'preset') === 'preset') { return; }
    S.answers.values[t] = clone(pv(t)); S.answers.origins[t] = 'preset'; S.touched[t] = true;
    if (S.provBack) { delete S.provBack[t]; }
    var inp = document.getElementById('f-in-' + t);
    if (inp) { inp.value = pv(t) === null ? '' : pv(t); }
    paintProv(t); paintTypical(t);
  }
  function setVal(id, v, opts) {
    var q = Q[id];
    opts = opts || {};
    S.touched[id] = true;
    if (S.dependent) { delete S.dependent[id]; }        // answered by the person now
    delete S.suggested[id];
    if (S.typicalFill && !opts.typical) { delete S.typicalFill[id]; }   // SPEC29 package 19: typed, the person's own
    // SPEC26 review: a flow stress typed on the pass question is the person's own (the
    // estimate's mark taken from a route row goes)
    if (id === 'flow_stress' && !opts.fromEstimate) {
      S.answers.pass_flow_stress_estimated = false;
      var pe = app.querySelector('#f-q-flow_stress .pestim'); if (pe) { pe.remove(); }
    }
    if (q.origin_tracked) {
      if (v === null || v === '' || (Array.isArray(v) && !v.length && pv(id) !== null)) {
        S.answers.values[id] = clone(pv(id));
        S.answers.origins[id] = 'preset';
      } else {
        S.answers.values[id] = v;
        var o = S.answers.origins[id];
        S.answers.origins[id] = opts.origin || (o && o !== 'preset' && o !== 'gauge' ? o : 'estimated');
        if (S.provBack) { delete S.provBack[id]; }       // an edit: "measured" undoes to "estimated"
        if (!opts.both) { onlyOne(id); }
      }
      // the "where this value comes from" control of the field follows at once (it was drawn
      // before the value changed; the side panel already counts the new origin)
      paintProv(id);
      paintTypical(id);
    } else {
      S.answers.values[id] = (v === '' ? null : v);
      if (S.answers.origins[id] === 'product') { delete S.answers.origins[id]; }   // typed: the person's own
    }
    if (id === 'alloy' || id === 'temper') {
      S.answers.values.alloy_stated = true;
      S.answers.origins.alloy_stated = 'estimated';
      // pull request 12 review: a touched answer (saved, restored and sent like any other); set by
      // the alloy or temper, so not counted as one more answer the person gave
      S.dependent = S.dependent || {};
      if (!S.touched.alloy_stated || S.dependent.alloy_stated) { S.dependent.alloy_stated = true; }
      S.touched.alloy_stated = true;
    }
    touch();
    scheduleCheck();
    m3dqSoon();                           // issue 97: the picture of steps 1 and 2, only with the 3D view on
  }
  function family() {
    var o = val('orientation');
    if (o === 'longitudinal') { return 'lengthwise'; }
    if (o) { return 'transverse'; }
    return null;
  }
  function isFoil() { var g = val('exit_gauge'); return isNum(g) && g < 100; }
  function obsVisible(q, askFirstOnly) {
    // issue 100: a question of another step the kind also asks here ("rolled doubled?" for holes)
    if (q.also_kinds && q.also_kinds.indexOf(faultKind()) >= 0) { return askFirstOnly === undefined && visible(q); }
    if (q.step !== 'see' || q.id === 'orientation' || q.id === 'fault_kind') { return false; }
    // issue 95 (rank 2): only the questions of the kind of fault chosen; another kind than
    // bands has no direction of the marks, only its own questions (and "Before it started")
    var fk = faultKind();
    if (q.fault_kinds && q.fault_kinds.indexOf(fk) < 0) { return false; }
    if (fk !== 'bands') { return askFirstOnly === undefined && visible(q); }
    if (askFirstOnly !== undefined && q.ask_first !== askFirstOnly) { return false; }
    var f = family();
    if (q.family === 'both') { return true; }
    if (q.family === 'foil') { return f !== 'transverse' && (isFoil() || f === null); }
    return f === null || q.family === f;
  }
  function askFirstUnknown() {
    var n = 0, total = 0;
    M.questions.forEach(function (q) {
      if (q.step === 'see' && q.ask_first && (q.id === 'orientation' || obsVisible(q, true))) {
        total += 1;
        var v = val(q.id);
        if (v === null || (Array.isArray(v) && !v.length)) { n += 1; }
      }
    });
    return {unknown: n, total: total};
  }
  // the drawing model: the last one the server computed from the built case (or the starting
  // point's own, before the first check); never computed here
  function model() { return S.model || preset().model; }
  function modelKey() { return S.model ? S.modelKey : preset().model_key; }
  // SPEC24 package 10: the way in ("What do you want to solve?") and its steps
  function way() { return S.wayIn || 'causes'; }
  function isSetup() { return S.wayIn === 'setup'; }
  // a question as the way in names it (finding 9: "the pass under study" on the set-up path)
  function qHelp(q) { var kw = kindWords(q); if (kw) { return kw.help; } var w = isSetup() && M.setup_words.helps ? M.setup_words.helps[q.id] : null; return w || q.help; }
  // issue 88, family 9: the rest of a help (why it matters, what the tool does without the value,
  // published figures), in the fold directly under the help it belongs to
  function qMore(q) {
    var kw = kindWords(q), w = M.setup_words;
    if (kw) { return kw.help_more || ''; }
    if (isSetup() && q.id === 'product') { return w.product_help_more || ''; }
    if (isSetup() && w.helps && w.helps[q.id]) { return (w.helps_more || {})[q.id] || ''; }
    return q.help_more || '';
  }
  // the help of a question as it is drawn: "text" and "more" are given where the form has its own
  function helpHtml(q, prefix, text, more) {
    var key = 'help_' + prefix + '_' + q.id;
    return '<div class="helpbox"><p class="help" id="' + prefix + '-h-' + q.id + '">' + esc(text) + '</p>' +
      (more ? ' <details class="qmore" data-more="' + esc(key) + '"' + (S.openMore && S.openMore[key] ? ' open' : '') + '><summary>More about this question<span class="sr">: ' + esc(qWord(q)) + '</span></summary><p>' + esc(more) + '</p></details>' : '') + '</div>';
  }
  function qWord(q) {
    if (q.id === 'route' && isPropose()) { return M.recipe_route_wording; }     // SPEC27 package 7
    var kw = kindWords(q); if (kw) { return kw.wording; }
    var w = isSetup() && M.setup_words.wordings ? M.setup_words.wordings[q.id] : null; return w || q.wording;
  }
  // issue 95 (rank 2): "What kind of fault is it?" (nothing chosen is bands); a reused question
  // of step 1 asked in the words of the kind chosen (one stored answer)
  function faultKind() { return isSetup() ? 'bands' : (val('fault_kind') || 'bands'); }
  function kindWords(q) { var k = faultKind(); return k !== 'bands' && q.kind_words && q.kind_words[k] ? q.kind_words[k] : null; }
  function kindUnknown() {
    var n = 0, total = 0;
    M.questions.forEach(function (q) {
      if (obsVisible(q) && q.group !== 'Before it started') { total += 1; var v = val(q.id); if (v === null || (Array.isArray(v) && !v.length)) { n += 1; } }
    });
    return {unknown: n, total: total};
  }
  function stepIds() { return isSetup() ? M.setup_steps.slice() : ['see', 'rolling', 'mill']; }
  // the step a question is shown on: on the set-up path "What the product must meet" sits at the
  // end of "What are you rolling?" (SPEC24 package 10 review)
  function stepOf(id) { return isSetup() && M.setup_addon_groups[0].questions.indexOf(id) >= 0 ? 'rolling' : Q[id].step; }
  function body() {
    var p = preset();
    S.answers.way_in = way();
    var b = {preset: p.ref || S.presetId, answers: S.answers};
    if (S.presetId === 'case_file') { b.case_file = S.caseFile; }
    return b;
  }

  // ------------------------------------------------------------------ replies and the inputs
  // THE RULE: a reply from the server may write into the page state (answers patch, model,
  // notices, errors, S.check, the starting point, the result view) only if it was computed from
  // the inputs the page holds when it arrives.
  //  - S.rev counts local changes of the inputs (every answer, its origin, the name, "my mill",
  //    the starting point, the opened case file): touch() advances it, synchronously, at the
  //    change. Every request records the revision it was built from; accept() drops a reply from
  //    an older revision whole and sends a fresh check. Applying the patch of an accepted reply
  //    is not a local change (it does not invalidate the reply carrying it), but it advances the
  //    revision so that other replies, computed without it, are dropped.
  //  - S.ctx counts starting points (typical mill, worked example, case file, reopened run, new
  //    screening). A nozzle edit whose reply comes back after another answer changed is not
  //    lost: its nozzle marks are applied to the current answers (the same as the edit first,
  //    then that change) and a check follows; after a change of starting point it is dropped.
  //  - S.nav counts navigation (a run opened, back to the answers, new screening): replies that
  //    change the view or the result state are dropped once the person has moved on.
  // Nothing here depends on the debounce timer or on timing.
  function touch() { S.rev += 1; schedulePersist(); }
  var checkTimer = null;
  function scheduleCheck() {
    if (checkTimer) { clearTimeout(checkTimer); }
    checkTimer = setTimeout(timedCheck, 450);
    updateSide();
  }
  // a check due while a run is shown is held, not sent: the answers in the page are then not the
  // run's (a result opened by its address starts from a blank form), and the result does not
  // use the check; going back to the answers sends it (holdCheck, resumeCheck)
  function timedCheck() {
    if (S.view === 'run') { checkTimer = null; S.checkHeld = true; return; }
    runCheck().catch(pageFailed);
  }
  function holdCheck() { if (checkTimer) { clearTimeout(checkTimer); checkTimer = null; S.checkHeld = true; } }
  function resumeCheck() { if (S.checkHeld) { S.checkHeld = false; scheduleCheck(); } }
  // the one gate for /api/case/check and /api/case/edit replies: true = apply it
  function accept(rev) { return rev === S.rev; }
  // SPEC28 4.5: on the set-up path the check waits until a product is chosen (the app would
  // refuse it for the product alone); the page shows the quiet "required" state it showed when
  // the refusal came back, and the first check goes when a product is chosen
  function checkHeld() { return isSetup() && !val('product'); }
  function runCheck() {
    if (checkTimer) { clearTimeout(checkTimer); checkTimer = null; }
    if (checkHeld()) {
      takeCheck({status: 400, data: {error: {text: M.setup_words.product_required, question: 'product', step: 'rolling'}}});
      return Promise.resolve();
    }
    var rev = S.rev;
    return api('POST', '/api/case/check', body()).then(function (r) {
      if (!accept(rev)) { return runCheck(); }          // older inputs: dropped whole, check again
      takeCheck(r);
      // SPEC28 4.1: no answer: checked again when the app answers
      if (r.status === 0) { whenBack('check', function () { if (S.view === 'input') { scheduleCheck(); } else { S.checkHeld = true; } }); }
    });
  }
  function checkNow() { updateSide(); return runCheck(); }
  // the page is settled when the last reply applied was computed from the current inputs
  function settle() {
    return (S.editChain || Promise.resolve()).then(function () {
      return S.appliedRev === S.rev && !checkTimer ? null : runCheck().then(settle);
    });
  }
  var NOZZLE_KEYS = ['nozzle_levels', 'blocked_nozzles', 'coverage_blocked_nozzles'];
  // one nozzle edit: the server applies the rule and answers with the new answers and model;
  // edits are sent one after another, each from the answers the previous one left
  function sendEdit(edit, focusSel, after) {
    if (checkTimer) { clearTimeout(checkTimer); checkTimer = null; }
    var ctx = S.ctx;
    S.editChain = (S.editChain || Promise.resolve()).then(function () {
      if (ctx !== S.ctx) { return null; }                 // starting point switched: dropped
      var rev = S.rev, b = body();
      b.edit = edit; S.busy = true; markBusy();
      return api('POST', '/api/case/edit', b).then(function (r) {
        S.busy = false; markBusy();
        if (ctx !== S.ctx) { return null; }               // starting point switched: dropped
        if (accept(rev)) {
          if (r.status === 200) { S.touched.nozzle_levels = true; S.focusSel = focusSel || null; }
          takeCheck(r);
          if (r.status === 200 && after) { after(); }
          return null;
        }
        // another answer changed while the edit was on its way: keep the edit (its nozzle
        // marks only), then check the current answers
        if (r.status === 200) {
          var p = r.data.answers_patch || {}, hit = false;
          NOZZLE_KEYS.forEach(function (k) { if (Object.prototype.hasOwnProperty.call(p, k)) { S.answers.values[k] = p[k]; hit = true; } });
          if (hit) { S.touched.nozzle_levels = true; touch(); }
        }
        return runCheck();
      });
    });
    S.editChain.catch(pageFailed);        // SPEC28 5.1: the chain's end (settle() waits on it too)
    return S.editChain;
  }
  function takeCheck(r) {
    S.errors = {}; S.generalError = null;
    // dependent answers the server reconciled (never silently): apply its patch, show notices.
    // A reset is held while a number is still being typed (an intermediate "5" of "53" mm must
    // not wipe the marks): the notice and the server's drawing show it, the answers keep the
    // marks, and leaving the field checks again (a run is refused while a reset is pending)
    var hold = !!S.typingField && ((r.data && r.data.reconciled) || []).some(function (n) { return n.kind === 'reset'; });
    S.heldReset = hold;
    var changed = hold ? applyReconciled({reconciled: r.data.reconciled}) : applyReconciled(r.data);
    if (changed) { touch(); }       // replies computed without this patch are now older
    S.appliedRev = S.rev;
    if (r.status === 200) {
      S.check = r.data; S.model = r.data.model; S.modelKey = r.data.model_key; S.modelStale = false;
    } else {
      S.check = null; S.modelStale = true;
      var e = (r.data && r.data.error) || {text: 'The inputs could not be checked.'};
      if (e.question) { S.errors[e.question] = e.text; } else { S.generalError = e.text; }
    }
    if (S.view === 'input') { if (changed) { render(); } else { refreshViews(); refreshNotices(); } }
    markErrors();
    updateSide();
  }
  function markBusy() {
    var n = app.querySelectorAll('[data-view="nozzles"]');
    for (var i = 0; i < n.length; i++) { n[i].classList.toggle('busy', S.busy); n[i].setAttribute('aria-busy', S.busy ? 'true' : 'false'); }
  }
  // redraw every part of the page that shows the drawing model whenever the model on screen
  // differs from the server's (the whole model, by its key), never on a hand-picked field
  function drawnState() { return modelKey() + (S.modelStale ? ':stale' : ''); }
  function refreshViews(force) {
    if (!force && S.drawnKey === drawnState()) { return; }
    // every view is redrawn; the focused field gets its focus back and keeps what the person is
    // still typing in it (sent when they leave the field)
    var act = document.activeElement, keep = null;
    if (act && act.id && app.contains(act) && act.closest('[data-view]')) {
      keep = {id: act.id, value: act.value, typing: act.tagName === 'INPUT' && act.type !== 'checkbox' && act.type !== 'radio'};
      try { keep.s = act.selectionStart; keep.e = act.selectionEnd; } catch (err) { keep.s = null; }
    }
    var nodes = app.querySelectorAll('[data-view]');
    for (var i = 0; i < nodes.length; i++) {
      var name = nodes[i].getAttribute('data-view');
      nodes[i].innerHTML = name.indexOf('addon:') === 0 ? addonStatusHtml(name.slice(6)) : name.indexOf('addonclear:') === 0 ? addonClearHtml(name.slice(11)) : name.indexOf('routepass:') === 0 ? routePassHtml(Number(name.slice(10))) : name === 'addoncount' ? addonCountHtml() : VIEWS[name]();
    }
    S.drawnKey = drawnState();
    ecSweep();                            // SPEC28 package 10: charts whose box was drawn again
    if (keep) {
      var n = document.getElementById(keep.id);
      if (n) {
        if (keep.typing && n.value !== keep.value) { n.value = keep.value; }
        n.focus({preventScroll: true});
        try { if (keep.s !== null && keep.s !== undefined) { n.setSelectionRange(keep.s, keep.e); } } catch (err) { /* number fields */ }
      }
    }
    restoreFocus();
    markBusy();
  }
  function restoreFocus() {
    if (!S.focusSel) { return; }
    var f = app.querySelector(S.focusSel); S.focusSel = null;
    if (f) { f.focus({preventScroll: true}); }
  }
  // notices of the last check, under their question (refreshed with every check)
  function noticeHtml(qid) {
    var n = S.notices && S.notices[qid];
    if (!n) { return ''; }
    return '<div class="notice ' + n.kind + '" role="status">' + esc(n.text) +
      (n.kind === 'reset' && S.heldReset ? ' (Not applied while you are still typing: it applies when you leave the field.)' : '') + '</div>';
  }
  function refreshNotices() {
    var slots = app.querySelectorAll('[data-notice]');
    for (var i = 0; i < slots.length; i++) { slots[i].innerHTML = noticeHtml(slots[i].getAttribute('data-notice')); }
  }
  function staleNote() {
    return staleShown() ? '<p class="stale-note" role="status">Not updated: an answer is not accepted (marked in red). This shows the last accepted inputs.</p>' : '';
  }
  function applyReconciled(data) {
    var notes = (data && data.reconciled) || [], patch = (data && data.answers_patch) || {};
    S.notices = {};
    notes.forEach(function (n) { S.notices[n.question] = {text: n.text, kind: n.kind}; });
    var changed = false;
    Object.keys(patch).forEach(function (q) {
      if (!Q[q]) { return; }
      if (!same(S.answers.values[q], patch[q])) { S.answers.values[q] = patch[q]; changed = true; }
      // SPEC27 package 7: the product gauge filled in from the product (or taken back)
      if (q === 'doubled') { S.answers.origins[q] = patch[q] === true ? 'gauge' : 'preset'; }
      if (q === 'recipe_product_gauge') { if (patch[q] === null) { delete S.answers.origins[q]; } else { S.answers.origins[q] = 'product'; } }
    });
    return changed;
  }
  // review round 2: the set-up path's one required answer (the product) left empty reads as a
  // required answer, not as a mistake, until the person first tries to run; after that attempt
  // it is marked in red as any other answer
  function quietErr(id) { return isSetup() && id === 'product' && !val('product') && !S.runTried; }
  function shownErr(id) { return quietErr(id) ? '' : (S.errors[id] || ''); }
  function shownErrIds() { return Object.keys(S.errors).filter(function (k) { return !quietErr(k); }); }
  // the drawing kept from before an answer that is not accepted: not said for a quiet one
  function staleShown() { return S.modelStale && (!!S.generalError || shownErrIds().length > 0 || !Object.keys(S.errors).length); }
  function markErrors() {
    var nodes = app.querySelectorAll('.q');
    for (var i = 0; i < nodes.length; i++) {
      var id = nodes[i].getAttribute('data-q');
      var bad = shownErr(id);
      nodes[i].classList.toggle('bad', !!bad);
      var slot = nodes[i].querySelector('.err');
      if (slot) { slot.textContent = bad || ''; }
    }
  }
