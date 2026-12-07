/* Prototype: interactive results (SPEC28 package 6). No framework, no build step.
   Every number shown comes from the view-model in data/*.js (made by make_data.py from the
   committed demo results); the page sorts, filters, reads out and exports, and computes no
   physical quantity. Screen D uses invented example runs. */
(function () {
  'use strict';
  var DS = window.PROTO_SETUP, DA = window.PROTO_ALONG, DR = window.PROTO_RECIPE, DN = window.PROTO_RUNS;
  // measured sizes of the vendored files (bytes; gzip measured with gzip -9)
  var VENDOR = {uplot: {file: 'uPlot.iife.min.js', bytes: 51081, gz: 22009, css: 1857, version: '1.6.32', licence: 'MIT'},
    echarts: {file: 'echarts.common.min.js', bytes: 715020, gz: 239503, version: '6.1.0', licence: 'Apache-2.0'}};
  window.PROTO_TEST = {copies: [], downloads: []};      // read by the browser checks only

  // ------------------------------------------------------------------ small helpers (the app's)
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
  function ticks(lo, hi, n) {
    var step = Math.pow(10, Math.floor(Math.log10((hi - lo) / n)));
    [1, 2, 2.5, 5, 10].some(function (k) { if ((hi - lo) / (step * k) <= n) { step *= k; return true; } return false; });
    var out = []; for (var t = Math.ceil(lo / step) * step; t <= hi + 1e-12; t += step) { out.push(Number(t.toFixed(10))); }
    return out;
  }
  function $(id) { return document.getElementById(id); }
  function tok(name) { return getComputedStyle(document.documentElement).getPropertyValue(name).trim(); }
  function rgba(hex, a) {
    var h = hex.replace('#', ''); if (h.length === 3) { h = h.split('').map(function (c) { return c + c; }).join(''); }
    return 'rgba(' + parseInt(h.slice(0, 2), 16) + ',' + parseInt(h.slice(2, 4), 16) + ',' + parseInt(h.slice(4, 6), 16) + ',' + a + ')';
  }
  function announce(t) { var a = $('announce'); a.textContent = ''; setTimeout(function () { a.textContent = t; }, 30); }
  function say(id, t) { var el = $(id); if (el) { el.textContent = t; } }
  function narrow() { return window.matchMedia('(max-width: 760px)').matches; }
  function wrapLines(text, maxW, px) {
    var n = Math.max(8, Math.floor(maxW / ((px || 12) * 0.54))), out = [], cur = '';
    String(text).split(' ').forEach(function (w) { if (cur && (cur + ' ' + w).length > n) { out.push(cur); cur = w; } else { cur = cur ? cur + ' ' + w : w; } });
    if (cur) { out.push(cur); }
    return out;
  }
  // downloads: a blob link (works from a file); CSV is UTF-8 with a byte-order mark, comma separated
  function download(name, data, mime) {
    var blob = data instanceof Blob ? data : new Blob([data], {type: mime || 'text/plain'});
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 2000);
    window.PROTO_TEST.downloads.push({name: name, text: typeof data === 'string' ? data : null});
  }
  function csvCell(v) { v = v === null || v === undefined ? '' : String(v); return /[",\r\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; }
  function csvText(rows) { return '﻿' + rows.map(function (r) { return r.map(csvCell).join(','); }).join('\r\n') + '\r\n'; }
  function siCell(x) { return isNum(x) ? String(x) : ''; }
  // copy: the clipboard, called inside the click; if refused, the text is shown selected in a box
  // under the control (anchor) so it can be copied by hand
  function copyText(text, done, anchor) {
    window.PROTO_TEST.copies.push(text);
    function fallback() {
      if (anchor) { exportPanel(anchor, {text: text, note: 'The browser did not allow copying here: the text is selected below, copy it with Ctrl+C (or long-press).'}); }
      done(false);
    }
    try { navigator.clipboard.writeText(text).then(function () { done(true); }, fallback); } catch (e) { fallback(); }
  }
  // the export panel under a control: the file's content shown in place, with Copy; or the picture
  var EXP_NOTE = 'In the installed app this saves a file; here you can copy it.';
  function exportPanel(anchor, o) {
    var host = anchor.closest('.ctrls, .expo') || anchor, next = host.nextElementSibling;
    if (next && next.classList.contains('expanel')) { next.remove(); }
    var el = document.createElement('div'); el.className = 'expanel'; el.setAttribute('role', 'region'); el.setAttribute('aria-label', o.title || 'Export');
    var h = '<p>' + esc(o.note || EXP_NOTE) + '</p>';
    if (o.img) { h += '<img src="' + o.img + '" alt="' + esc(o.alt || 'The chart as a picture') + '"><p class="small soft" style="margin-top:.3rem">Right-click or long-press the picture to save it.</p>'; }
    else { h += '<label class="sr" for="' + (o.id || 'exp') + '-ta">' + esc(o.title || 'Export') + '</label><textarea readonly id="' + (o.id || 'exp') + '-ta" spellcheck="false">' + esc(o.text) + '</textarea>'; }
    h += '<div class="row">' + (o.img ? '' : '<button type="button" class="btn" data-expcopy>Copy</button>') + '<button type="button" class="btn" data-expclose>Close</button><span class="small soft" aria-live="polite" data-expmsg></span></div>';
    el.innerHTML = h;
    host.parentNode.insertBefore(el, host.nextSibling);
    var ta = el.querySelector('textarea');
    if (ta && o.select) { ta.focus(); ta.select(); }
    if (!o.img && o.note && o.note !== EXP_NOTE && ta) { ta.focus(); ta.select(); }
    return el;
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('[data-expcopy], [data-expclose]'); if (!b) { return; }
    var pnl = b.closest('.expanel'), ta = pnl.querySelector('textarea'), msg = pnl.querySelector('[data-expmsg]');
    if (b.hasAttribute('data-expclose')) { var prev = pnl.previousElementSibling; pnl.remove(); var f = prev && prev.querySelector('button'); if (f) { f.focus(); } return; }
    window.PROTO_TEST.copies.push(ta.value);
    function sel() { ta.focus(); ta.select(); msg.textContent = 'Copying was not allowed: the text is selected, copy it with Ctrl+C (or long-press).'; }
    try { navigator.clipboard.writeText(ta.value).then(function () { msg.textContent = 'Copied.'; }, sel); } catch (err) { sel(); }
  });

  // ------------------------------------------------------------------ status marks (the app's)
  var SC_MARK = {
    within: '<circle cx="6" cy="6" r="5"/><path d="M3.3 6.2l1.9 1.9 3.6-3.9" class="k"/>',
    close: '<path d="M6 1 11 10.6H1z"/>',
    outside: '<rect x="1" y="1" width="10" height="10" rx="1.5"/><path d="M3.6 3.6l4.8 4.8M8.4 3.6l-4.8 4.8" class="k"/>',
    depends: '<circle cx="6" cy="6" r="4.8" class="o"/><path d="M6 1.2a4.8 4.8 0 0 1 0 9.6z"/>',
    not_assessed: '<circle cx="6" cy="6" r="4.6" class="o"/><path d="M3.4 6h5.2" class="k2"/>',
    no_comparison: '<circle cx="6" cy="6" r="4.6" class="o d"/>',
    no_model: '<circle cx="6" cy="6" r="4.6" class="o d"/><path d="M3.4 8.6 8.6 3.4" class="k2"/>',
    computed: '<path d="M6 1.3 10.7 6 6 10.7 1.3 6z" class="o"/>',
    absent: '<path d="M3 6h6" class="k2"/>'};
  function scMark(kind) { return '<svg class="mk" viewBox="0 0 12 12" width="12" height="12" aria-hidden="true">' + (SC_MARK[kind] || SC_MARK.not_assessed) + '</svg>'; }
  function chip(kind, words) { return '<span class="st k-' + esc(kind) + '">' + scMark(kind) + esc(words) + '</span>'; }

  // ------------------------------------------------------------------ tooltip (hover, tap, focus)
  var TIP = $('tip'), tipAt = null;
  function showTip(el) {
    var t = el.getAttribute('data-tip'); if (!t) { return; }
    tipAt = el;
    TIP.textContent = t; TIP.hidden = false;
    var r = el.getBoundingClientRect(), w = TIP.offsetWidth, h = TIP.offsetHeight;
    var x = Math.min(Math.max(8, r.left + r.width / 2 - w / 2), window.innerWidth - w - 8);
    var y = r.top - h - 8; if (y < 8) { y = r.bottom + 8; }
    TIP.style.left = x + 'px'; TIP.style.top = y + 'px';
  }
  function hideTip() { TIP.hidden = true; }
  document.addEventListener('mouseover', function (e) { var el = e.target.closest && e.target.closest('[data-tip]'); if (el) { showTip(el); } else if (!(tipAt && tipAt === document.activeElement)) { hideTip(); } });
  document.addEventListener('focusin', function (e) { var el = e.target.closest && e.target.closest('[data-tip]'); if (el) { showTip(el); } else { hideTip(); } });
  document.addEventListener('focusout', hideTip);
  // a scroll moves the tooltip with a focused mark (focus can scroll it into view), else hides it
  document.addEventListener('scroll', function () { if (tipAt && tipAt === document.activeElement && document.contains(tipAt)) { showTip(tipAt); } else { hideTip(); } }, true);
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') { hideTip(); } });

  // ------------------------------------------------------------------ theme
  var themeHooks = [];
  function isDark() {
    var t = document.documentElement.getAttribute('data-theme');
    return t ? t === 'dark' : window.matchMedia('(prefers-color-scheme: dark)').matches;
  }
  function paintThemeBtn() { var b = $('theme'), d = isDark(); b.setAttribute('aria-pressed', d ? 'true' : 'false'); b.textContent = d ? 'Dark theme: on' : 'Dark theme: off'; }
  function themeChanged() { paintThemeBtn(); themeHooks.forEach(function (f) { f(); }); window.PROTO_TEST.themeRedraws = (window.PROTO_TEST.themeRedraws || 0) + 1; }
  $('theme').addEventListener('click', function () { document.documentElement.setAttribute('data-theme', isDark() ? 'light' : 'dark'); });
  // the root's data-theme may be set by the page's switch or by a viewer around the page
  new MutationObserver(themeChanged).observe(document.documentElement, {attributes: true, attributeFilter: ['data-theme']});
  window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', function () { if (!document.documentElement.getAttribute('data-theme')) { themeChanged(); } });
  paintThemeBtn();

  // ------------------------------------------------------------------ screens (tabs, and #name)
  var SCREENS = ['setup', 'along', 'recipe', 'runs'], shown = {};
  function showScreen(id, focus) {
    if (SCREENS.indexOf(id) < 0) { id = 'setup'; }
    SCREENS.forEach(function (s) {
      var on = s === id, t = $('tab-' + s);
      $('scr-' + s).hidden = !on; t.setAttribute('aria-selected', on ? 'true' : 'false'); t.tabIndex = on ? 0 : -1;
    });
    if (focus) { $('tab-' + id).focus(); }
    if (location.hash !== '#' + id) { history.replaceState(null, '', '#' + id); }
    if (id === 'along') { if (!shown.along) { shown.along = true; renderAlong(); } else { layoutAlong(); } }
    if (id === 'setup') { renderSetup(); }
  }
  document.querySelector('.jumps').addEventListener('click', function (e) { var b = e.target.closest('[data-screen]'); if (b) { showScreen(b.getAttribute('data-screen')); } });
  document.querySelector('.jumps').addEventListener('keydown', function (e) {
    var i = SCREENS.indexOf(document.activeElement.getAttribute('data-screen'));
    if (i < 0) { return; }
    var j = e.key === 'ArrowRight' ? i + 1 : e.key === 'ArrowLeft' ? i - 1 : e.key === 'Home' ? 0 : e.key === 'End' ? SCREENS.length - 1 : null;
    if (j === null) { return; }
    e.preventDefault(); showScreen(SCREENS[(j + SCREENS.length) % SCREENS.length], true);
  });
  window.addEventListener('hashchange', function () { showScreen(location.hash.slice(1)); });

  // ================================================================== A. the set-up result
  var SA = {ci: 0, view: 'tabs', sort: 'app', filter: {}, pass: null, tab: null, open: {}, mark: null, focus: null};
  var MB = {w: 200, h: 20, mid: 100, k: 88};
  function marginBar(row, label) {
    var b = row.bar;
    if (!b) { return ''; }
    function X(f) { return MB.mid + f * MB.k; }
    var near = Math.abs(b.lo) < Math.abs(b.hi) ? b.lo : b.hi, far = near === b.lo ? b.hi : b.lo;
    var s = '<svg class="mbar2" viewBox="0 0 ' + MB.w + ' ' + MB.h + '" preserveAspectRatio="xMinYMid meet" ' + (label ? 'role="img" aria-label="' + esc(label) + '"' : 'aria-hidden="true"') + '>';
    s += '<rect class="trk" x="' + (MB.mid - MB.k) + '" y="8" width="' + (2 * MB.k) + '" height="4"/>';
    if (b.lo < 0 && b.hi > 0) {
      s += '<rect class="seg2 k-' + row.kind + '" x="' + X(b.lo).toFixed(1) + '" y="4" width="' + (X(b.hi) - X(b.lo)).toFixed(1) + '" height="12"/>';
    } else {
      var a = Math.min(X(0), X(near)), w = Math.abs(X(near) - X(0));
      if (w < 3) { a = near < 0 ? X(0) - 3 : X(0); w = 3; }
      s += '<rect class="seg k-' + row.kind + '" x="' + a.toFixed(1) + '" y="4" width="' + w.toFixed(1) + '" height="12"/>';
      if (far !== near) { var a2 = Math.min(X(near), X(far)); s += '<rect class="seg2 k-' + row.kind + '" x="' + a2.toFixed(1) + '" y="4" width="' + Math.abs(X(far) - X(near)).toFixed(1) + '" height="12"/>'; }
    }
    if (b.beyond_lo) { s += '<text x="1" y="15" font-size="13" class="beyond">‹</text>'; }
    if (b.beyond_hi) { s += '<text x="' + (MB.w - 8) + '" y="15" font-size="13" class="beyond">›</text>'; }
    return s + '<path class="lim" d="M' + MB.mid + ' 0V' + MB.h + '"/></svg>';
  }
  function kase() { return DS.cases[SA.ci]; }
  function passOf(id) { return kase().passes.filter(function (p) { return p.id === id; })[0]; }
  function rowOf(p, ref) { return ref ? p.groups[ref[0]].rows[ref[1]] : null; }
  // one line of a row, as today ("value against limit (origin)", the margin, the condition)
  function lineHtml(r) {
    var og = r.origin_words ? ' <span class="og">' + esc(r.origin_words) + '</span>' : '';
    if (r.ends && r.ends.length) {
      return '<div class="ends2">' + r.ends.map(function (e) { return '<p>' + chip(e.kind, '') + esc(e.text) + '</p>'; }).join('') + '</div><p class="s3"><span class="soft">limit</span> <span class="lm">' + esc(r.limit) + '</span>' + og + '</p>';
    }
    return '<p class="s3">' + (r.value ? '<span class="vl">' + esc(r.value) + '</span> <span class="soft">against</span> ' : '<span class="soft">limit</span> ') + '<span class="lm">' + esc(r.limit) + '</span>' + og +
      (r.margin ? '<span class="mg">' + esc(r.margin) + '</span>' : '') + (r.condition ? '<span class="cond">' + esc(r.condition) + '</span>' : '') + '</p>';
  }
  // today's per-pass tabs (unchanged look)
  function countsHtml(cs) {
    return cs.filter(function (c) { return ['within', 'close', 'outside', 'depends'].indexOf(c.kind) >= 0; })
      .map(function (c) { return '<span class="cnt k-' + c.kind + '">' + scMark(c.kind) + c.count + '</span>'; }).join('');
  }
  function countsWords(cs) {
    var parts = cs.filter(function (c) { return ['within', 'close', 'outside', 'depends'].indexOf(c.kind) >= 0 && c.count; }).map(function (c) { return c.count + ' ' + c.words; });
    return parts.length ? parts.join(', ') : 'no row within, close to or outside a limit';
  }
  function tabsView(k) {
    var sel = SA.pass || SA.tab || k.default_pass, p = passOf(sel) || k.passes[k.passes.length - 1];
    var h = '<div class="passtabs" role="tablist" aria-label="Checked passes">' + k.passes.map(function (x) {
      var on = x.id === p.id, cw = countsWords(x.counts);
      return '<button type="button" role="tab" class="ptab' + (on ? ' on' : '') + '" data-ptab="' + esc(x.id) + '" aria-selected="' + on + '" tabindex="' + (on ? 0 : -1) + '" title="' + esc(x.col_title + ': ' + cw) + '" aria-label="' + esc(x.col_title + ', ' + x.col_sub + ': ' + cw) + '"><span class="pt">' + esc(x.col_title) + '</span><span class="pc" aria-hidden="true">' + countsHtml(x.counts) + '</span></button>';
    }).join('') + '</div>';
    h += '<div role="tabpanel"><h3>' + esc(p.pass_name) + (p.is_case_pass ? ' <span class="tag">pass under study</span>' : '') + (p.is_last ? ' <span class="tag">last checked pass</span>' : '') + '</h3>';
    if (p.friction && p.friction.line) { h += '<p class="fric">' + esc(p.friction.line) + '</p>'; }
    if (p.closest) { h += '<p class="takeaway">' + chip(p.closest.kind, p.closest.words) + ' ' + esc(p.closest.text) + '</p>'; }
    h += '<div class="scalehead" aria-hidden="true"><span></span><span class="scl"><span>← past the limit</span><span>| limit</span><span>room left →</span></span><span></span></div>';
    var groups = p.groups.slice();
    if (p.is_last && k.route_rows.length) { groups.push({title: 'The route and the final gauge', rows: k.route_rows}); }
    h += groups.map(function (g) {
      return '<h4 class="grp">' + esc(g.title) + '</h4><ul class="srows">' + g.rows.map(function (r) {
        return '<li class="srow"><div class="s1">' + chip(r.kind, r.status_words) + '<span class="nm">' + esc(r.name) + (r.closest ? ' <span class="tag">closest on this pass</span>' : '') + '</span></div>' +
          '<div class="s2" data-tip="' + esc(r.tip) + '" tabindex="0">' + (r.ends && r.ends.length ? '<span class="nobar">two friction ends, see the right</span>' : r.bar ? marginBar(r, r.tip) : '<span class="nobar">' + (r.class_id === 'roll_kiss' ? 'no share of the limit: a bending setting' : 'no share: in its own unit only') + '</span>') + '</div>' +
          '<div>' + lineHtml(r) + '</div><details class="rdet"><summary>details</summary>' + r.details.map(function (d) { return '<p>' + esc(d) + '</p>'; }).join('') + '</details></li>';
      }).join('') + '</ul>';
    }).join('');
    return h + '</div>';
  }

  // ------------------------------------------------------------------ the route view
  var KIND_RANK = {outside: 0, depends: 1, close: 2, within: 3, not_assessed: 4, no_comparison: 5, absent: 6};
  function matrix(k) {
    // the route matrix of the view-model, with the route rows (the route and the final gauge)
    // as one more group whose cell sits on the last pass
    var rows = k.route_matrix.rows.map(function (r, i) { return {id: r.id, name: r.name, group: r.group, gtitle: r.group_title, order: i, cells: k.route_matrix.cells[r.id], route: null}; });
    var last = k.passes[k.passes.length - 1].id;
    k.route_rows.forEach(function (rr, j) {
      var cells = {}; k.passes.forEach(function (p) { cells[p.id] = {kind: 'absent', status_words: 'a check of the whole route, shown on the last pass', text: '', ref: null}; });
      var n = rr.num || {};
      cells[last] = {kind: rr.kind, status_words: rr.status_words, share_lo: n.share_lo, share_hi: n.share_hi, text: rr.margin, route: rr};
      rows.push({id: rr.class_id, name: rr.name, group: 'route', gtitle: 'The route and the final gauge', order: 1000 + j, cells: cells, route: rr});
    });
    return rows;
  }
  function cellRow(k, row, pid) { var c = row.cells[pid]; if (!c) { return null; } return c.route || rowOf(passOf(pid), c.ref); }
  function sortKey(row, k) {
    var ids = SA.pass ? [SA.pass] : k.passes.map(function (p) { return p.id; }), best = Infinity;
    ids.forEach(function (pid) {
      var c = row.cells[pid]; if (!c) { return; }
      var v = isNum(c.share_lo) ? c.share_lo : c.kind === 'outside' ? -1e9 : c.kind === 'depends' ? 0 : Infinity;
      if (v < best) { best = v; }
    });
    return best;
  }
  function rowMatches(row, k) {
    var on = Object.keys(SA.filter).filter(function (x) { return SA.filter[x]; });
    if (!on.length) { return true; }
    return k.passes.some(function (p) { var c = row.cells[p.id]; return c && on.indexOf(c.kind) >= 0; });
  }
  function visibleRows(k) {
    var rows = matrix(k).filter(function (r) { return rowMatches(r, k); });
    if (SA.sort === 'worst') { rows.sort(function (a, b) { var d = sortKey(a, k) - sortKey(b, k); return isNaN(d) || d === 0 ? a.order - b.order : d; }); }
    return rows;
  }
  function kindCounts(k) {
    var n = {}; matrix(k).forEach(function (r) { var seen = {}; k.passes.forEach(function (p) { var c = r.cells[p.id]; if (c && !seen[c.kind]) { seen[c.kind] = 1; n[c.kind] = (n[c.kind] || 0) + 1; } }); });
    return n;
  }
  function cellLabel(p, c, r) {
    return p.col_title + ', ' + p.col_sub + ': ' + (c.kind === 'absent' ? 'not checked on this pass' : (r && r.tip) || c.status_words);
  }
  function cellInner(c, r) {
    if (c.kind === 'absent') { return '<span class="nw" aria-hidden="true">–</span>'; }
    if (r && r.ends && r.ends.length) { return '<span class="mkw k-depends" style="background:none;border:0">' + scMark('depends') + '</span>' + r.ends.map(function (e) { return '<span class="mkw k-' + e.kind + '" style="background:none;border:0">' + scMark(e.kind) + '</span>'; }).join('') + '<span class="nw">two ends</span>'; }
    var mk = '<span class="mkw k-' + c.kind + '" style="background:none;border:0">' + scMark(c.kind) + '</span>';
    if (r && r.bar) { return mk + marginBar(r); }
    var w = c.kind === 'not_assessed' ? 'not assessed' : c.kind === 'no_comparison' ? 'no comparison' : 'no share';
    return mk + '<span class="nw">' + w + '</span>';
  }
  function stepChart(k, W) {
    var c = k.chart; if (!c || !c.main || !c.main.length) { return ''; }
    var lines = [{pts: c.main, name: c.main_name, col: 'var(--more)', dash: '', sh: 'circle', main: true}];
    if (c.other && c.other.length > 1) { lines.push({pts: c.other, name: c.other_name, col: 'var(--less)', dash: '6 3', sh: 'square'}); }
    var all = []; lines.forEach(function (l) { l.pts.forEach(function (q) { all.push(q.gauge_m * 1e6); }); });
    var n = Math.max.apply(null, lines.map(function (l) { return l.pts[l.pts.length - 1].pass; }));
    var lo = Math.min.apply(null, all) / 1.25, hi = Math.max.apply(null, all) * 1.25, lg = function (v) { return Math.log(v) / Math.LN10; };
    var L = 46, top = 26, H = 150, R = 12, pw = W - L - R;
    var X = function (v) { return L + pw * (v + 0.3) / (n + 0.8); }, Y = function (v) { return top + H - H * (lg(v) - lg(lo)) / (lg(hi) - lg(lo)); };
    var yt = []; for (var e = Math.floor(lg(lo)) - 1; e <= Math.ceil(lg(hi)); e++) { [1, 2, 5].forEach(function (m) { var t = m * Math.pow(10, e); if (t >= lo && t <= hi) { yt.push(t); } }); }
    var s = '<text class="acat" x="2" y="12">' + esc(c.y_label) + '</text>';
    var pin = SA.pass ? c.main.filter(function (q) { return q.pass_id === SA.pass; })[0] : null;
    if (pin) { var bx = X(pin.pass - 0.42); s += '<rect class="pinband" x="' + bx.toFixed(1) + '" y="' + top + '" width="' + (X(pin.pass + 0.42) - bx).toFixed(1) + '" height="' + H + '"/>'; }
    s += '<rect class="acfr" x="' + L + '" y="' + top + '" width="' + pw + '" height="' + H + '"/>';
    yt.forEach(function (v) { var y = Y(v); s += '<line class="acgl" x1="' + L + '" x2="' + (L + pw) + '" y1="' + y.toFixed(1) + '" y2="' + y.toFixed(1) + '"/><text class="actk" x="' + (L - 5) + '" y="' + (y + 4).toFixed(1) + '" text-anchor="end">' + sig(v, 3) + '</text>'; });
    var tickLab = {0: 'stock'}; k.passes.forEach(function (p, i) { tickLab[i + 1] = p.tick; });
    for (var i = 0; i <= n; i++) { s += '<text class="actk" x="' + X(i).toFixed(1) + '" y="' + (top + H + 16) + '" text-anchor="middle">' + esc(tickLab[i] !== undefined ? tickLab[i] : String(i)) + '</text>'; }
    s += '<text class="acat" x="' + (L + pw / 2).toFixed(1) + '" y="' + (top + H + 32) + '" text-anchor="middle">' + esc(c.x_label) + '</text>';
    lines.slice().reverse().forEach(function (l) {
      var pts = [], last = l.pts[0];
      l.pts.forEach(function (q, j) { if (j) { pts.push([X(q.pass), Y(last.gauge_m * 1e6)]); } pts.push([X(q.pass), Y(q.gauge_m * 1e6)]); last = q; });
      pts.push([X(last.pass + 0.4), Y(last.gauge_m * 1e6)]);
      s += '<polyline fill="none" stroke="' + l.col + '" stroke-width="2.2"' + (l.dash ? ' stroke-dasharray="' + l.dash + '"' : '') + ' points="' + pts.map(function (q) { return q[0].toFixed(1) + ',' + q[1].toFixed(1); }).join(' ') + '"/>';
      l.pts.forEach(function (q) {
        var x = X(q.pass), y = Y(q.gauge_m * 1e6), canPin = l.main && q.pass_id;
        var a = ' class="acpt"' + (canPin ? ' tabindex="0" role="button" data-steppin="' + esc(q.pass_id) + '" aria-label="' + esc((SA.pass === q.pass_id ? 'Unpin ' : 'Pin ') + (passOf(q.pass_id) || {}).col_title + ': ' + q.tip) + '"' : '') + ' data-tip="' + esc(q.tip) + '"';
        s += l.sh === 'square' ? '<rect' + a + ' x="' + (x - 3.6).toFixed(1) + '" y="' + (y - 3.6).toFixed(1) + '" width="7.2" height="7.2" fill="' + l.col + '"/>' : '<circle' + a + ' cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="4.2" fill="' + l.col + '"/>';
      });
    });
    if (pin) {
      var px = X(pin.pass), py = Y(pin.gauge_m * 1e6);
      s += '<circle class="pinring" cx="' + px.toFixed(1) + '" cy="' + py.toFixed(1) + '" r="8"/><text class="pinlab" x="' + px.toFixed(1) + '" y="' + (top - 6) + '" text-anchor="middle">pinned</text>';
    }
    var key = '<ul class="ackey">' + lines.map(function (l) { return '<li><svg viewBox="0 0 26 10" width="26" height="10" aria-hidden="true"><line x1="1" y1="5" x2="25" y2="5" stroke="' + l.col + '" stroke-width="2"' + (l.dash ? ' stroke-dasharray="' + l.dash + '"' : '') + '/></svg>' + esc(l.name) + '</li>'; }).join('') + '</ul>';
    return '<svg class="acs" viewBox="0 0 ' + W + ' ' + (top + H + 40) + '" role="group" aria-label="' + esc(c.y_label + ' against pass: ' + lines.map(function (l) { return l.name; }).join('; ')) + '">' + s + '</svg>' + key +
      '<p class="note">Click a pass on the chart, or press Enter on it, to pin it.</p>';
  }
  function routeTable(k, rows) {
    var ps = k.passes, on = Object.keys(SA.filter).filter(function (x) { return SA.filter[x]; });
    var h = '<div class="tscroll"><table class="rtab" id="rtab"><caption class="sr">How close each limit is: checks as rows, passes as columns</caption><thead><tr><th class="c0" scope="col">Check</th>' + ps.map(function (p) {
      var pin = SA.pass === p.id;
      return '<th scope="col" class="ph' + (pin ? ' pinned' : '') + '" data-pass="' + esc(p.id) + '"><span class="pt">' + esc(p.col_title) + (pin ? ' <span class="tag pin">pinned</span>' : '') + '</span><span class="ps">' + esc(p.col_sub) + '</span>' +
        '<button type="button" class="btn pinb" data-pin="' + esc(p.id) + '" aria-pressed="' + pin + '" aria-label="' + esc((pin ? 'Unpin ' : 'Pin ') + p.col_title) + '">' + (pin ? 'Unpin' : 'Pin') + '</button></th>';
    }).join('') + '</tr></thead><tbody>';
    var lastG = null, ri = 0;
    rows.forEach(function (row) {
      if (SA.sort === 'app' && row.group !== lastG) { lastG = row.group; h += '<tr class="gh"><th colspan="' + (ps.length + 1) + '" scope="colgroup">' + esc(row.gtitle) + '</th></tr>'; }
      var open = !!SA.open[row.id];
      h += '<tr data-row="' + esc(row.id) + '"' + (open ? ' class="open"' : '') + '><th class="c0" scope="row"><button type="button" class="rowbtn" data-open="' + esc(row.id) + '" aria-expanded="' + open + '"><span class="tw" aria-hidden="true">' + (open ? '▾' : '▸') + '</span><span>' + esc(row.name) + '</span></button></th>';
      ps.forEach(function (p, ci) {
        var c = row.cells[p.id] || {kind: 'absent'}, r = cellRow(k, row, p.id), dim = on.length && on.indexOf(c.kind) < 0;
        h += '<td class="' + (SA.pass === p.id ? 'pinned' : '') + (dim ? ' dim' : '') + '"><span class="rcell" tabindex="-1" role="img" data-r="' + ri + '" data-c="' + ci + '" data-row="' + esc(row.id) + '" data-pass="' + esc(p.id) + '" aria-label="' + esc(cellLabel(p, c, r)) + '"' + (r ? ' data-tip="' + esc(r.tip) + '"' : ' data-tip="' + esc(c.status_words || 'not checked on this pass') + '"') + '>' + cellInner(c, r) + '</span></td>';
      });
      h += '</tr>';
      if (open) { h += '<tr class="det"><td colspan="' + (ps.length + 1) + '"><div class="detgrid">' + ps.map(function (p) { return passReasons(k, row, p); }).join('') + '</div></td></tr>'; }
      ri += 1;
    });
    return h + '</tbody></table></div><p class="small soft">In the table: the arrow keys move between cells, Enter opens a check\'s reasons, Space pins the pass.</p>';
  }
  function passReasons(k, row, p) {
    var c = row.cells[p.id] || {kind: 'absent'}, r = cellRow(k, row, p.id), pin = SA.pass === p.id;
    var h = '<div class="detp' + (pin ? ' pinned' : '') + '"><h5>' + esc(p.pass_name) + (pin ? ' <span class="tag pin">pinned</span>' : '') + '</h5>';
    if (!r) { return h + '<p>' + chip(c.kind === 'absent' ? 'not_assessed' : c.kind, c.kind === 'absent' ? 'not checked on this pass' : c.status_words) + '</p></div>'; }
    return h + '<p>' + chip(r.kind, r.status_words) + '</p>' + lineHtml(r) + r.details.map(function (d) { return '<p class="soft">' + esc(d) + '</p>'; }).join('') + '</div>';
  }
  function routeBlocks(k, rows) {
    var ps = k.passes, on = Object.keys(SA.filter).filter(function (x) { return SA.filter[x]; });
    return '<ul class="cblocks">' + rows.map(function (row) {
      var openP = SA.mark && SA.mark.row === row.id ? SA.mark.pass : null;
      return '<li class="cblock" data-row="' + esc(row.id) + '"><h4>' + esc(row.name) + '</h4><div class="cmarks" role="group" aria-label="' + esc(row.name + ', pass by pass') + '">' + ps.map(function (p) {
        var c = row.cells[p.id] || {kind: 'absent'}, r = cellRow(k, row, p.id), dim = on.length && on.indexOf(c.kind) < 0;
        return '<button type="button" class="cmark k-' + esc(c.kind) + (SA.pass === p.id ? ' pinned' : '') + (dim ? ' dim' : '') + '" data-mark="' + esc(row.id + '|' + p.id) + '" aria-expanded="' + (openP === p.id) + '" aria-label="' + esc(cellLabel(p, c, r)) + '"><span class="mkw">' + scMark(c.kind) + '</span><span class="pl">' + esc(p.tick) + '</span></button>';
      }).join('') + '</div>' + (openP ? '<div class="cdet">' + passReasons(k, row, passOf(openP)) + '</div>' : '') + '</li>';
    }).join('') + '</ul>';
  }
  function routeView(k) {
    var rows = visibleRows(k), n = kindCounts(k), total = matrix(k).length;
    var cw = $('setup-root').clientWidth || 600, W = Math.max(260, narrow() ? cw - 26 : Math.floor((cw - 34 - 16) / 2));
    var legendWords = {}; k.legend.forEach(function (l) { legendWords[l.kind] = l.words; });
    var chips = '<button type="button" class="fchip" data-filter="" aria-pressed="' + !Object.keys(SA.filter).some(function (x) { return SA.filter[x]; }) + '">All <span class="n">' + total + '</span></button>' +
      ['outside', 'close', 'within', 'depends'].filter(function (kd) { return n[kd]; }).map(function (kd) {
        var w = {outside: 'outside', close: 'close', within: 'within', depends: 'depends'}[kd];
        return '<button type="button" class="fchip" data-filter="' + kd + '" aria-pressed="' + !!SA.filter[kd] + '" title="' + esc(legendWords[kd] || '') + '">' + scMark(kd) + w + ' <span class="n">' + n[kd] + '</span></button>';
      }).join('');
    var pinned = SA.pass ? passOf(SA.pass) : null;
    var h = '<div class="routetop"><figure class="stepfig" style="margin:0" id="stepfig">' + stepChart(k, Math.round(W)) + '</figure><div>' +
      '<div class="ctrls"><span class="lab" id="a-ord">Order</span><div class="seg" role="group" aria-labelledby="a-ord"><button type="button" data-sort="app" aria-pressed="' + (SA.sort === 'app') + '">As the app lists them</button><button type="button" data-sort="worst" aria-pressed="' + (SA.sort === 'worst') + '">Worst margin first</button></div></div>' +
      '<div class="ctrls"><span class="lab" id="a-st">Status</span><div class="grpc" role="group" aria-labelledby="a-st">' + chips + '</div></div>' +
      '<div class="ctrls"><span class="lab">Pinned pass</span>' + (pinned ? '<b>' + esc(pinned.col_title + ', ' + pinned.col_sub) + '</b><button type="button" class="btn" data-pin="">Unpin</button>' : '<span class="small soft">none: pin one in the table head or the chart</span>') + '</div>' +
      '<div class="ctrls"><button type="button" class="btn" id="a-copy">Copy the table</button><button type="button" class="btn" id="a-csv">Download CSV</button></div>' +
      '<p class="live" id="a-live" aria-live="polite">' + esc(liveA(k, rows, total)) + '</p></div></div>';
    return h + (narrow() ? routeBlocks(k, rows) : routeTable(k, rows));
  }
  function liveA(k, rows, total) {
    var p = SA.pass ? passOf(SA.pass) : null;
    return 'Showing ' + rows.length + ' of ' + total + ' checks, ' + (SA.sort === 'worst' ? 'worst margin first' + (p ? ' on ' + p.col_title : ' over the route') : 'in the app\'s order') + '.';
  }
  function renderSetup() {
    var root = $('setup-root'), k = kase();
    if (!root) { return; }
    var h = '<div class="ctrls"><span class="lab" id="a-case">Result</span><div class="seg" role="group" aria-labelledby="a-case">' + DS.cases.map(function (c, i) {
      return '<button type="button" data-case="' + i + '" aria-pressed="' + (i === SA.ci) + '">' + esc(c.title) + '</button>';
    }).join('') + '</div></div>';
    h += '<section class="card" id="setup-table"><h2>How close each limit is, pass by pass</h2><p class="stmt">' + esc(k.statement) + '</p>' +
      '<p class="small"><b>' + esc(k.product) + '</b>: ' + esc(k.route_line) + '.</p><p class="howto">' + esc(k.how_to_read) + '</p>' +
      '<div class="ctrls"><span class="lab" id="a-view">Open as</span><div class="seg" role="group" aria-labelledby="a-view"><button type="button" data-view="tabs" aria-pressed="' + (SA.view === 'tabs') + '">One pass at a time (today)</button><button type="button" data-view="route" aria-pressed="' + (SA.view === 'route') + '">Route view: all passes</button></div></div>';
    h += '<div id="a-body">' + (SA.view === 'tabs' ? tabsView(k) : routeView(k)) + '</div>';
    h += '<p class="legend2">' + k.legend.map(function (l) { return chip(l.kind, l.words); }).join(' ') + '</p></section>';
    root.innerHTML = h;
    if (SA.focus) { var f = root.querySelector(SA.focus); if (f) { f.focus(); } SA.focus = null; }
    rovingInit();
  }
  function rovingInit() {
    var cells = document.querySelectorAll('#rtab .rcell');
    if (!cells.length) { return; }
    var cur = document.querySelector('#rtab .rcell[tabindex="0"]');
    if (!cur) { cells[0].tabIndex = 0; }
  }
  function focusCell(r, c) {
    var el = document.querySelector('#rtab .rcell[data-r="' + r + '"][data-c="' + c + '"]');
    if (!el) { return false; }
    document.querySelectorAll('#rtab .rcell[tabindex="0"]').forEach(function (x) { x.tabIndex = -1; });
    el.tabIndex = 0; el.focus(); return true;
  }
  function setPin(id, focusSel) {
    SA.pass = id || null; if (id) { SA.tab = id; }
    SA.focus = focusSel || null; renderSetup();
    var p = id ? passOf(id) : null;
    announce(p ? p.col_title + ' pinned' : 'No pass pinned');
  }
  $('setup-root').addEventListener('click', function (e) {
    var t = e.target.closest('button, [data-steppin]'); if (!t) { return; }
    var k = kase();
    if (t.hasAttribute('data-case')) { SA.ci = +t.getAttribute('data-case'); SA.pass = null; SA.tab = null; SA.open = {}; SA.mark = null; SA.filter = {}; renderSetup(); return; }
    if (t.hasAttribute('data-view')) { SA.view = t.getAttribute('data-view'); SA.focus = '[data-view="' + SA.view + '"]'; renderSetup(); return; }
    if (t.hasAttribute('data-ptab')) { SA.tab = t.getAttribute('data-ptab'); if (SA.pass) { SA.pass = SA.tab; } SA.focus = '[data-ptab="' + SA.tab + '"]'; renderSetup(); return; }
    if (t.hasAttribute('data-sort')) { SA.sort = t.getAttribute('data-sort'); SA.focus = '[data-sort="' + SA.sort + '"]'; renderSetup(); return; }
    if (t.hasAttribute('data-filter')) {
      var f = t.getAttribute('data-filter');
      if (!f) { SA.filter = {}; } else { SA.filter[f] = !SA.filter[f]; }
      SA.focus = '[data-filter="' + f + '"]'; renderSetup(); return;
    }
    if (t.hasAttribute('data-pin')) { var id = t.getAttribute('data-pin'); setPin(id && SA.pass !== id ? id : null, id ? '[data-pin="' + id + '"]' : '[data-view="route"]'); return; }
    if (t.hasAttribute('data-steppin')) { var sid = t.getAttribute('data-steppin'); setPin(SA.pass === sid ? null : sid, '[data-steppin="' + sid + '"]'); return; }
    if (t.hasAttribute('data-open')) { var rid = t.getAttribute('data-open'); SA.open[rid] = !SA.open[rid]; SA.focus = '[data-open="' + rid + '"]'; renderSetup(); return; }
    if (t.hasAttribute('data-mark')) {
      var m = t.getAttribute('data-mark').split('|');
      SA.mark = SA.mark && SA.mark.row === m[0] && SA.mark.pass === m[1] ? null : {row: m[0], pass: m[1]};
      SA.focus = '[data-mark="' + m.join('|') + '"]'; renderSetup(); return;
    }
    if (t.id === 'a-copy') { copySetup(k); return; }
    if (t.id === 'a-csv') { csvSetup(k); return; }
  });
  $('setup-root').addEventListener('keydown', function (e) {
    var t = e.target;
    if (t.hasAttribute && t.hasAttribute('data-steppin') && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); t.click(); return; }
    if (e.key === 'Escape' && SA.pass && SA.view === 'route') { setPin(null, '[data-view="route"]'); return; }
    if (t.hasAttribute && t.hasAttribute('data-ptab')) {
      var tabs = Array.prototype.slice.call(document.querySelectorAll('[data-ptab]')), i = tabs.indexOf(t);
      var j = e.key === 'ArrowRight' ? i + 1 : e.key === 'ArrowLeft' ? i - 1 : e.key === 'Home' ? 0 : e.key === 'End' ? tabs.length - 1 : null;
      if (j !== null) { e.preventDefault(); tabs[(j + tabs.length) % tabs.length].click(); }
      return;
    }
    if (!t.classList || !t.classList.contains('rcell')) { return; }
    var r = +t.getAttribute('data-r'), c = +t.getAttribute('data-c');
    var mv = {ArrowRight: [0, 1], ArrowLeft: [0, -1], ArrowDown: [1, 0], ArrowUp: [-1, 0]}[e.key];
    if (mv) { e.preventDefault(); focusCell(r + mv[0], c + mv[1]); return; }
    if (e.key === 'Enter') { e.preventDefault(); var rid = t.getAttribute('data-row'); SA.open[rid] = !SA.open[rid]; SA.focus = '.rcell[data-r="' + r + '"][data-c="' + c + '"]'; renderSetup(); fixRoving(r, c); return; }
    if (e.key === ' ') { e.preventDefault(); var pid = t.getAttribute('data-pass'); setPin(SA.pass === pid ? null : pid, '.rcell[data-r="' + r + '"][data-c="' + c + '"]'); fixRoving(r, c); }
  });
  function fixRoving(r, c) { document.querySelectorAll('#rtab .rcell[tabindex="0"]').forEach(function (x) { x.tabIndex = -1; }); var el = document.querySelector('#rtab .rcell[data-r="' + r + '"][data-c="' + c + '"]'); if (el) { el.tabIndex = 0; el.focus(); } }
  function copySetup(k) {
    var rows = visibleRows(k), ps = k.passes;
    var lines = [['Check'].concat(ps.map(function (p) { return p.col_title + ' (' + p.col_sub + ')'; })).join('\t')];
    rows.forEach(function (row) {
      lines.push([row.name].concat(ps.map(function (p) {
        var c = row.cells[p.id] || {kind: 'absent'}, r = cellRow(k, row, p.id);
        if (c.kind === 'absent') { return ''; }
        return (r ? r.status_words : c.status_words) + (r && r.margin ? ': ' + r.margin : r && r.ends && r.ends.length ? ': ' + r.ends.map(function (e) { return e.text; }).join('; ') : '');
      })).join('\t'));
    });
    copyText(lines.join('\n') + '\n', function (ok) { say('a-live', ok ? 'Copied ' + rows.length + ' checks as a table (tab separated).' : 'Copying was not allowed: the table is shown below.'); }, $('a-copy'));
  }
  function csvSetup(k) {
    var rows = visibleRows(k), out = [['pass', 'pass_gauge', 'check', 'group', 'status', 'value_text', 'value_si_low', 'value_si_high', 'value_unit', 'limit_text', 'limit_si_low', 'limit_si_high', 'limit_unit', 'margin_text', 'margin_si_low', 'margin_si_high', 'margin_unit', 'margin_share_low', 'margin_share_high']];
    rows.forEach(function (row) {
      k.passes.forEach(function (p) {
        var c = row.cells[p.id]; if (!c || c.kind === 'absent') { return; }
        var r = cellRow(k, row, p.id), n = (r && r.num) || {};
        out.push([p.col_title, p.col_sub, row.name, row.gtitle, r ? r.status_words : c.status_words, r ? r.value : '', siCell(n.value_lo), siCell(n.value_hi), n.unit || '', r ? r.limit : '', siCell(n.limit_lo), siCell(n.limit_hi), n.limit_unit || '',
          r ? (r.margin || (r.ends || []).map(function (e) { return e.text; }).join('; ')) : '', siCell(n.margin_lo), siCell(n.margin_hi), n.margin_unit || '', siCell(n.share_lo), siCell(n.share_hi)]);
      });
    });
    var txt = csvText(out);
    download('how-close-each-limit.csv', txt, 'text/csv;charset=utf-8');
    exportPanel($('a-csv'), {id: 'a-exp', title: 'how-close-each-limit.csv', text: txt.replace(/^\ufeff/, '')});
    say('a-live', 'how-close-each-limit.csv: ' + (out.length - 1) + ' lines, one per check and pass shown.');
  }

  // ================================================================== B. along the coil
  var SB = {t0: 0, t1: 1, cur: null, hidden: {}, charts: {}, libs: {}, sync: false, drawMs: {}};
  var EST_COL = ['var(--more)', 'var(--less)'], EST_SH = ['circle', 'square'], END_DASH = {friction_held: '', placeholder_law: '7 4'};
  function tl() { return DA.timeline; }
  function formedEnds() { return DA.crown.ends.filter(function (e) { return e.formed; }); }
  function phaseAt(t) { var p = tl().phases.filter(function (ph) { return t >= ph.start && t <= ph.end; }); return p.length ? p[p.length - 1].name : ''; }
  function tipTime(tip) { var m = /^([^:,]*?)(?:[:,])/.exec(tip || ''); return m ? m[1] : ''; }
  function tipValue(tip, strip) { var i = (tip || '').lastIndexOf(': '); var v = i >= 0 ? tip.slice(i + 2) : tip; return strip && v.indexOf(strip) === 0 ? v.slice(strip.length) : v; }
  // every series of screen B, with its points; each knows how to word a value (from its tip)
  function seriesList() {
    var out = [{id: 'speed', group: 'speed', label: 'exit speed', col: 'var(--more)', dash: '', pts: tl().points, strip: ''}];
    formedEnds().forEach(function (e) {
      e.levels.forEach(function (lv, i) { out.push({id: e.end + ':' + lv.id, group: 'bend', end: e.end, est: lv.id, label: lv.name, endWords: e.end_words, col: EST_COL[i % 2], sh: EST_SH[i % 2], dash: END_DASH[e.end] || '', pts: lv.points.filter(function (q) { return q.v !== null; }), unit: 'N per chock'}); });
      out.push({id: e.end + ':crown', group: 'crown', end: e.end, label: 'roll crown', endWords: e.end_words, col: 'var(--free)', dash: END_DASH[e.end] || '', pts: e.crown_points, line: e.crown_line, strip: 'roll crown ', unit: 'm'});
    });
    return out;
  }
  function seriesOn(s) {
    if (s.group === 'speed') { return true; }
    if (SB.hidden['end:' + s.end]) { return false; }
    if (s.group === 'bend') { return !SB.hidden['est:' + s.est]; }
    return !SB.hidden.crown;
  }
  function snapTimes() {
    var ts = [];
    seriesList().forEach(function (s) { if (!seriesOn(s)) { return; } s.pts.forEach(function (q) { if (q.t >= SB.t0 - 1e-9 && q.t <= SB.t1 + 1e-9 && ts.indexOf(q.t) < 0) { ts.push(q.t); } }); });
    return ts.sort(function (a, b) { return a - b; });
  }
  function nearestT(t) { var ts = snapTimes(), best = null; ts.forEach(function (x) { if (best === null || Math.abs(x - t) < Math.abs(best - t)) { best = x; } }); return best; }
  function nearestPt(pts, t) { var best = null; pts.forEach(function (q) { if (best === null || Math.abs(q.t - t) < Math.abs(best.t - t)) { best = q; } }); return best; }
  function timeWords(t) {
    var w = ''; seriesList().forEach(function (s) { if (w) { return; } var q = s.pts.filter(function (x) { return x.t === t; })[0]; if (q) { w = tipTime(q.tip); } });
    return w || sig(t, 3) + ' s';
  }
  // phase marks: names where a phase is wide enough, else one name for a run of phases (today's rule)
  function phaseLayout(phases, t0, t1, X, l, w) {
    var bounds = [], runs = [], cur = [];
    phases.forEach(function (ph) {
      var a = Math.max(ph.start, t0), b = Math.min(ph.end, t1);
      if (b <= a) { return; }
      if (ph.start > t0) { bounds.push(X(ph.start)); }
      var wide = X(b) - X(a) >= 6.4 * ph.name.length + 8;
      if (wide) { if (cur.length) { runs.push(cur); cur = []; } runs.push([{a: a, b: b, n: ph.name}]); } else { cur.push({a: a, b: b, n: ph.name}); }
    });
    if (cur.length) { runs.push(cur); }
    var placed = [], labels = [];
    runs.forEach(function (g, i) {
      // "start" and "end" name a crowded run of phases only when the whole coil is shown
      var whole = t0 <= 0 && t1 >= tl().total_s - 1e-6;
      var n = g.length === 1 ? g[0].n : (whole && i === 0 && g[0].a <= t0 ? 'start' : whole && i === runs.length - 1 && g[g.length - 1].b >= t1 ? 'end' : g[0].n + ' to ' + g[g.length - 1].n);
      var wd = 6.4 * n.length, cx = (X(g[0].a) + X(g[g.length - 1].b)) / 2, lo = Math.min(Math.max(cx - wd / 2, l), l + w - wd), row = 0;
      while (placed.some(function (q) { return q.r === row && lo < q.b + 6 && lo + wd > q.a - 6; })) { row += 1; }
      placed.push({a: lo, b: lo + wd, r: row}); labels.push({x: lo, row: row, text: n});
    });
    return {bounds: bounds, labels: labels};
  }
  function frame(p, xt, yt, xl, yl, ylY) {
    var s = '<rect class="acfr" x="' + p.l + '" y="' + p.t + '" width="' + p.w + '" height="' + p.h + '"/>';
    yt.forEach(function (v) { var y = p.y(v); s += '<line class="acgl" x1="' + p.l + '" x2="' + (p.l + p.w) + '" y1="' + y.toFixed(1) + '" y2="' + y.toFixed(1) + '"/><text class="actk" x="' + (p.l - 5) + '" y="' + (y + 4).toFixed(1) + '" text-anchor="end">' + esc(sig(v, 3)) + '</text>'; });
    xt.forEach(function (v) { var x = p.x(v); s += '<line class="acax" x1="' + x.toFixed(1) + '" x2="' + x.toFixed(1) + '" y1="' + (p.t + p.h) + '" y2="' + (p.t + p.h + 4) + '"/><text class="actk" x="' + x.toFixed(1) + '" y="' + (p.t + p.h + 16) + '" text-anchor="middle">' + esc(sig(v, 4)) + '</text>'; });
    if (yl) { s += '<text class="acat" x="2" y="' + ylY + '">' + esc(yl) + '</text>'; }
    if (xl) { s += '<text class="acat" x="' + (p.l + p.w / 2).toFixed(1) + '" y="' + (p.t + p.h + 32) + '" text-anchor="middle">' + esc(xl) + '</text>'; }
    return s;
  }
  function plot(x0, x1, y0, y1, l, t, w, h) {
    return {l: l, t: t, w: w, h: h, x0: x0, x1: x1, x: function (v) { return l + w * (v - x0) / ((x1 - x0) || 1); }, y: function (v) { return t + h - h * (v - y0) / ((y1 - y0) || 1); }, inv: function (px) { return x0 + (px - l) * (x1 - x0) / (w || 1); }};
  }
  function clipSeg(pts, t0, t1, p, f) {
    // straight lines between points, cut at the window (the speed is a straight line between them)
    var seg = [];
    pts.forEach(function (q, i) {
      if (i === 0) { return; }
      var a = pts[i - 1]; if (q.t < t0 || a.t > t1) { return; }
      [Math.max(a.t, t0), Math.min(q.t, t1)].forEach(function (t) { var v = q.t === a.t ? q.v : a.v + (q.v - a.v) * (t - a.t) / (q.t - a.t); seg.push([p.x(t), p.y(f(v))]); });
    });
    return seg;
  }
  function poly(pts, col, dash, wd) {
    if (pts.length < 2) { return ''; }
    return '<polyline fill="none" stroke="' + col + '" stroke-width="' + (wd || 2) + '"' + (dash ? ' stroke-dasharray="' + dash + '"' : '') + ' points="' + pts.map(function (q) { return q[0].toFixed(1) + ',' + q[1].toFixed(1); }).join(' ') + '"/>';
  }
  function dot(x, y, col, tip, sh, focusable, t) {
    var a = ' class="acpt" data-tip="' + esc(tip) + '" data-t="' + t + '"' + (focusable ? ' tabindex="0" aria-label="' + esc(tip) + '"' : '');
    if (sh === 'square') { return '<rect' + a + ' x="' + (x - 3.4).toFixed(1) + '" y="' + (y - 3.4).toFixed(1) + '" width="6.8" height="6.8" fill="' + col + '"/>'; }
    return '<circle' + a + ' cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="3.6" fill="' + col + '"/>';
  }
  // the speed timeline, by hand (today's speedPanel, any time window, with the interaction layer)
  function drawSpeed(W, Hp, focusable) {
    var c = tl(), t0 = SB.t0, t1 = SB.t1;
    var vmax = Math.max.apply(null, c.points.map(function (q) { return q.v; })) * 1.12 || 1;
    var L = 44, top = 48, H = Hp || 150, p = plot(t0, t1, 0, vmax, L, top, W - L - 14, H);
    var s = frame(p, ticks(t0, t1, W < 420 ? 3 : 5), ticks(0, vmax, 3), 'time from the start of threading, s', 'exit speed, m/s', 12);
    var ph = phaseLayout(c.phases, t0, t1, p.x, p.l, p.w);
    ph.bounds.forEach(function (x) { s += '<line class="acpb" x1="' + x.toFixed(1) + '" x2="' + x.toFixed(1) + '" y1="' + p.t + '" y2="' + (p.t + p.h) + '"/>'; });
    ph.labels.forEach(function (lb) { s += '<text class="acph" x="' + lb.x.toFixed(1) + '" y="' + (28 + 13 * lb.row) + '">' + esc(lb.text) + '</text>'; });
    s += poly(clipSeg(c.points, t0, t1, p, function (v) { return v; }), 'var(--more)', '', 2.2);
    c.points.forEach(function (q) { if (q.t >= t0 && q.t <= t1) { s += dot(p.x(q.t), p.y(q.v), 'var(--more)', q.tip, 'circle', focusable, q.t); } });
    return {svg: '<svg class="acs" viewBox="0 0 ' + W + ' ' + (top + H + 40) + '" role="group" aria-label="Exit speed against time">' + s + '<g class="ov"></g></svg>', p: p, bottom: top + H, top: top,
      y: {speed: function (v) { return p.y(v); }}};
  }
  function drawCrown(W) {
    var t0 = SB.t0, t1 = SB.t1, ends = formedEnds(), whole = t0 <= 0 && t1 >= tl().total_s;
    var L = 52, top = 48, H = 170, Hc = 70, gap = 36;
    var bend = seriesList().filter(function (s) { return s.group === 'bend' && seriesOn(s); });
    var vals = []; bend.forEach(function (s) { s.pts.forEach(function (q) { if (q.t >= t0 && q.t <= t1) { vals.push(q.v / 1e3); } }); });
    var lo, hi;
    if (whole || !vals.length) { lo = ends.length ? ends[0].span_kn[0] : 0; hi = ends.length ? ends[0].span_kn[1] : 1; }
    else { lo = Math.min.apply(null, vals); hi = Math.max.apply(null, vals); if (!(hi > lo)) { lo -= 1; hi += 1; } var pad = (hi - lo) * 0.15; lo -= pad; hi += pad; }
    var p = plot(t0, t1, lo, hi, L, top, W - L - 14, H);
    var s = frame(p, [], ticks(lo, hi, 4), null, 'bending for a flat strip, kN per chock', 12);
    var ph = phaseLayout(tl().phases, t0, t1, p.x, p.l, p.w);
    ph.bounds.forEach(function (x) { s += '<line class="acpb" x1="' + x.toFixed(1) + '" x2="' + x.toFixed(1) + '" y1="' + p.t + '" y2="' + (p.t + p.h) + '"/>'; });
    ph.labels.forEach(function (lb) { s += '<text class="acph" x="' + lb.x.toFixed(1) + '" y="' + (28 + 13 * lb.row) + '">' + esc(lb.text) + '</text>'; });
    ends.forEach(function (e) { (e.range_drawn || []).forEach(function (r) { if (r.kn >= lo && r.kn <= hi) { var y = p.y(r.kn); s += '<line class="acrg" x1="' + p.l + '" x2="' + (p.l + p.w) + '" y1="' + y.toFixed(1) + '" y2="' + y.toFixed(1) + '"/><text class="acrgt" x="' + (p.l + p.w - 4) + '" y="' + (y + (r.which === 'upper' ? 14 : -5)).toFixed(1) + '" text-anchor="end">' + esc(r.which + ' end of the bender range, ' + sig(r.kn, 3) + ' kN') + '</text>'; } }); });
    var ys = {};
    bend.forEach(function (sr) {
      s += poly(clipSeg(sr.pts, t0, t1, p, function (v) { return v / 1e3; }), sr.col, sr.dash, 2);
      sr.pts.forEach(function (q) { if (q.t >= t0 && q.t <= t1) { s += dot(p.x(q.t), p.y(q.v / 1e3), sr.col, q.tip, sr.sh, false, q.t); } });
      ys[sr.id] = function (v) { return p.y(v / 1e3); };
    });
    // the crown on its own small panel
    var cr = seriesList().filter(function (x) { return x.group === 'crown' && seriesOn(x); });
    var cv = [0]; cr.forEach(function (x) { x.line.forEach(function (q) { if (q.t >= t0 && q.t <= t1) { cv.push(q.v * 1e6); } }); });
    var chi = Math.max.apply(null, cv) * 1.15 || 1, cp = plot(t0, t1, Math.min.apply(null, cv), chi, L, top + H + gap, W - L - 14, Hc);
    ph.bounds.forEach(function (x) { s += '<line class="acpb" x1="' + x.toFixed(1) + '" x2="' + x.toFixed(1) + '" y1="' + cp.t + '" y2="' + (cp.t + cp.h) + '"/>'; });
    s += frame(cp, ticks(t0, t1, W < 420 ? 3 : 5), ticks(0, chi, 2), 'time from the start of threading, s', 'roll crown, µm', cp.t - 8);
    cr.forEach(function (x) {
      s += poly(clipSeg(x.line, t0, t1, cp, function (v) { return v * 1e6; }), 'var(--free)', x.dash, 1.6);
      x.pts.forEach(function (q) { if (q.t >= t0 && q.t <= t1) { s += dot(cp.x(q.t), cp.y(q.v * 1e6), 'var(--free)', q.tip, 'circle', false, q.t); } });
      ys[x.id] = function (v) { return cp.y(v * 1e6); };
    });
    return {svg: '<svg class="acs" viewBox="0 0 ' + W + ' ' + (cp.t + cp.h + 40) + '" role="group" aria-label="Bending for a flat strip and roll crown against time">' + s + '<g class="ov"></g></svg>', p: p, top: top, bottom: cp.t + cp.h, y: ys};
  }
  var HAND = {
    speed: {box: 'b-speed', draw: function (W) { return drawSpeed(W, W < 500 ? 130 : 150, true); }, ids: ['speed']},
    crown: {box: 'b-crown', draw: drawCrown},
    speed3: {box: 'b-hand3', draw: function (W) { return drawSpeed(W, 150, true); }, ids: ['speed'], small: true}
  };
  function drawHand(id) {
    var h = HAND[id], box = $(h.box); if (!box) { return; }
    var W = Math.max(260, Math.round(box.clientWidth || 600)), t = performance.now(), r = h.draw(W);
    box.innerHTML = r.svg; h.r = r; h.W = W;
    if (id === 'speed3') { SB.drawMs.hand = performance.now() - t; }
    drawCursor(id);
  }
  function drawCursor(id) {
    var h = HAND[id], box = $(h.box); if (!box || !h.r) { return; }
    var ov = box.querySelector('.ov'); if (!ov) { return; }
    var s = '';
    if (h.brush) { var a = Math.min(h.brush[0], h.brush[1]), b = Math.max(h.brush[0], h.brush[1]); s += '<rect class="brush" x="' + a.toFixed(1) + '" y="' + h.r.top + '" width="' + (b - a).toFixed(1) + '" height="' + (h.r.bottom - h.r.top) + '"/>'; }
    if (SB.cur !== null && SB.cur >= SB.t0 && SB.cur <= SB.t1) {
      var x = h.r.p.x(SB.cur);
      s += '<line class="cur" x1="' + x.toFixed(1) + '" x2="' + x.toFixed(1) + '" y1="' + h.r.top + '" y2="' + h.r.bottom + '"/>';
      seriesList().forEach(function (sr) {
        if (!seriesOn(sr) || !h.r.y[sr.id]) { return; }
        var q = sr.pts.filter(function (z) { return z.t === SB.cur; })[0];
        if (q) { s += '<circle class="curdot" cx="' + x.toFixed(1) + '" cy="' + h.r.y[sr.id](q.v).toFixed(1) + '" r="5" fill="' + sr.col + '"/>'; }
      });
    }
    ov.innerHTML = s;
  }
  function readoutHtml() {
    var h = '<h4>Read-out</h4>';
    if (SB.cur === null) { return h + '<p class="empty">Point at a chart, tap it, or focus it and use the arrow keys.</p><p class="hint">Left and right arrows: the next time with a value. Home and End: the first and last. Escape: clear.</p>'; }
    var t = SB.cur, ph = phaseAt(t);
    h += '<p style="margin:0"><span class="rt">At ' + esc(timeWords(t)) + '</span>' + (ph ? '<span class="soft">, ' + esc(ph) + '</span>' : '') + '</p><dl>';
    var lastHead = '';
    seriesList().forEach(function (sr) {
      if (!seriesOn(sr)) { return; }
      var q = nearestPt(sr.pts, t); if (!q) { return; }
      var head = sr.group === 'speed' ? '' : (sr.group === 'bend' ? 'Bending for a flat strip, ' : 'Roll crown, ') + sr.endWords;
      if (head && head !== lastHead) { h += '<dt style="grid-column:1/-1;margin-top:.3rem;font-weight:700">' + esc(head) + '</dt>'; lastHead = head; }
      var sw = '<svg class="sw" viewBox="0 0 26 10" aria-hidden="true"><line x1="1" y1="5" x2="25" y2="5" stroke="' + sr.col + '" stroke-width="2.4"' + (sr.dash ? ' stroke-dasharray="' + sr.dash + '"' : '') + '/></svg>';
      var name = sr.group === 'speed' ? 'Exit speed' : sr.group === 'bend' ? sr.label : '';
      h += '<dt>' + sw + '</dt><dd>' + (name ? esc(name) + ': ' : '') + '<b>' + esc(tipValue(q.tip, sr.strip)) + '</b>' + (q.t !== t ? ' <span class="at">(at ' + esc(tipTime(q.tip)) + ')</span>' : '') + '</dd>';
    });
    return h + '</dl>';
  }
  function libLine(src) {
    // one line under each of the three timelines: the speed at the read-out time
    if (SB.cur === null) { return '<span class="soft">No read-out yet.</span>'; }
    var q = nearestPt(tl().points, SB.cur);
    return 'At ' + esc(timeWords(SB.cur)) + ': <b>' + esc(tipValue(q.tip)) + '</b>' + (q.t !== SB.cur ? ' <span class="soft">(at ' + esc(tipTime(q.tip)) + ')</span>' : '');
  }
  function setCursor(t, from) {
    SB.cur = t === null ? null : nearestT(t);
    Object.keys(HAND).forEach(drawCursor);
    var ro = $('b-ro'); if (ro) { ro.innerHTML = readoutHtml(); }
    ['hand', 'uplot', 'echarts'].forEach(function (k) { var el = $('tro-' + k); if (el) { el.innerHTML = libLine(k); } });
    if (from !== 'uplot') { syncUplotCursor(); }
    if (from !== 'echarts') { syncEchartsCursor(); }
  }
  function setZoom(t0, t1, from) {
    var T = tl().total_s;
    t0 = Math.max(0, t0); t1 = Math.min(T, t1);
    if (!(t1 - t0 > 0.5)) { return; }
    SB.t0 = t0; SB.t1 = t1;
    if (SB.cur !== null && (SB.cur < t0 || SB.cur > t1)) { SB.cur = null; }
    Object.keys(HAND).forEach(drawHand);
    if (from !== 'uplot') { zoomUplot(); }
    if (from !== 'echarts') { zoomEcharts(); }
    setCursor(SB.cur, 'zoom');
    paintZoomButtons();
    var named = zoomWindows().filter(function (z) { return Math.abs(z.w[0] - t0) < 1e-6 && Math.abs(z.w[1] - t1) < 1e-6; })[0];
    say('b-live', named ? (named.id === 'whole' ? 'Showing the whole coil, ' + tl().total_words + '.' : 'Showing ' + named.label.replace(/^The run$/, 'the run at speed').replace(/^(\w)/, function (m) { return m.toLowerCase(); }) + ', of ' + tl().total_words + '.') : 'Showing ' + sig(t0, 3) + ' to ' + sig(t1, 3) + ' s of ' + tl().total_words + '.');
  }
  function zoomWindows() {
    var c = tl(), run = c.phases.filter(function (p) { return p.name === 'run at speed'; })[0];
    return [{id: 'threading', label: 'Threading (' + c.window_words[0] + ')', w: c.windows[0]},
      {id: 'run', label: 'The run', w: run ? [run.start, run.end] : [0, c.total_s]},
      {id: 'tail', label: 'Tail (' + c.window_words[1] + ')', w: c.windows[1]},
      {id: 'whole', label: 'Whole coil', w: [0, c.total_s]}];
  }
  function paintZoomButtons() {
    zoomWindows().forEach(function (z) { var b = document.querySelector('[data-zoom="' + z.id + '"]'); if (b) { b.setAttribute('aria-pressed', Math.abs(z.w[0] - SB.t0) < 1e-6 && Math.abs(z.w[1] - SB.t1) < 1e-6 ? 'true' : 'false'); } });
  }
  function legendHtml() {
    var ends = DA.crown.ends, f = formedEnds()[0], h = '';
    if (f) {
      f.levels.forEach(function (lv, i) {
        var on = !SB.hidden['est:' + lv.id];
        h += '<button type="button" class="legbtn" data-ser="est:' + esc(lv.id) + '" aria-pressed="' + on + '"><svg class="sw" viewBox="0 0 26 10" aria-hidden="true"><line x1="1" y1="5" x2="25" y2="5" stroke="' + EST_COL[i % 2] + '" stroke-width="2.4"/></svg>' + esc(lv.name) + '</button>';
      });
    }
    ends.forEach(function (e) {
      var sw = '<svg class="sw" viewBox="0 0 26 10" aria-hidden="true"><line x1="1" y1="5" x2="25" y2="5" stroke="var(--ink)" stroke-width="2"' + (END_DASH[e.end] ? ' stroke-dasharray="' + END_DASH[e.end] + '"' : '') + '/></svg>';
      if (!e.formed) { h += '<button type="button" class="legbtn" disabled title="' + esc('Not drawn: ' + e.reason) + '">' + sw + esc(e.end_words) + ': not drawn</button>'; return; }
      h += '<button type="button" class="legbtn" data-ser="end:' + esc(e.end) + '" aria-pressed="' + !SB.hidden['end:' + e.end] + '">' + sw + esc(e.end_words) + '</button>';
    });
    h += '<button type="button" class="legbtn" data-ser="crown" aria-pressed="' + !SB.hidden.crown + '"><svg class="sw" viewBox="0 0 26 10" aria-hidden="true"><line x1="1" y1="5" x2="25" y2="5" stroke="var(--free)" stroke-width="2"/></svg>roll crown</button>';
    return h;
  }
  function factsHtml(kind) {
    var F = {
      hand: [['Library', 'none'], ['Own code', '<span data-own="hand"></span> (not minified; the read-out, zoom and export layer serves every chart)'], ['Keyboard', 'yes: each point is a Tab stop, and the arrow keys move the read-out'], ['Theme', 'follows light and dark at once (drawn with the page\'s colours)'], ['Print', 'as drawn, sharp at any size (vector)'], ['Drawn in', '<span data-ms="hand"></span>']],
      uplot: [['Library', 'uPlot ' + VENDOR.uplot.version + ', ' + VENDOR.uplot.licence + ': ' + VENDOR.uplot.bytes.toLocaleString('en-GB') + ' bytes minified (' + VENDOR.uplot.gz.toLocaleString('en-GB') + ' gzip), style ' + VENDOR.uplot.css.toLocaleString('en-GB') + ' bytes'], ['Own code', '<span data-own="uplot"></span> (not minified)'], ['Keyboard', 'no stop per point (drawn on a canvas); the arrow keys move its cursor, added here through its interface'], ['Theme', 'colours are read from the page\'s colours; redrawn when the theme changes'], ['Print', 'a picture of the screen (canvas), blurred when enlarged; text not searchable'], ['Drawn in', '<span data-ms="uplot"></span>']],
      echarts: [['Library', 'ECharts ' + VENDOR.echarts.version + ' (common build), ' + VENDOR.echarts.licence + ': ' + VENDOR.echarts.bytes.toLocaleString('en-GB') + ' bytes minified (' + VENDOR.echarts.gz.toLocaleString('en-GB') + ' gzip)'], ['Own code', '<span data-own="echarts"></span> (not minified)'], ['Keyboard', 'no stop per point; the arrow keys move its pointer, added here through its interface; it writes a text description for screen readers'], ['Theme', 'colours are read from the page\'s colours; redrawn when the theme changes'], ['Print', 'vector (drawn as SVG here), but its slider and labels print too'], ['Drawn in', '<span data-ms="echarts"></span>']]};
    return '<dl class="facts">' + F[kind].map(function (f) { return '<dt>' + esc(f[0]) + '</dt><dd>' + f[1] + '</dd>'; }).join('') + '</dl>';
  }
  function renderAlong() {
    var c = tl();
    SB.t0 = 0; SB.t1 = c.total_s;
    var nf = DA.crown.ends.filter(function (e) { return !e.formed; });
    var h = '<section class="card" id="along-card"><h2>Along the coil</h2><p class="stmt">' + esc(DA.statement) + '</p><p class="small soft">' + esc(DA.pass_name) + '. ' + esc(DA.ramp_sentence) + '</p>' +
      '<div class="ctrls"><span class="lab" id="b-zl">Zoom in time</span><div class="seg" role="group" aria-labelledby="b-zl">' + zoomWindows().map(function (z) { return '<button type="button" data-zoom="' + z.id + '" aria-pressed="false">' + esc(z.label) + '</button>'; }).join('') + '</div>' +
      '<button type="button" class="btn" id="b-reset">Reset</button></div><p class="live" id="b-live" aria-live="polite"></p>' +
      '<div class="acgrid"><div style="min-width:0">' +
      '<h3 class="acch">' + esc(DA.chart_titles.timeline) + '</h3><div class="chartbox" id="b-speed" tabindex="0" data-hand="speed" aria-label="Exit speed against time. Arrow keys move the read-out; drag across to zoom."></div>' +
      '<div class="expo"><span class="lab">Export this chart</span><button type="button" class="btn" data-exp="speed:svg">SVG</button><button type="button" class="btn" data-exp="speed:png">PNG</button><button type="button" class="btn" data-exp="speed:csv">Data as CSV</button></div>' +
      '<h3 class="acch">' + esc(DA.chart_titles.crown) + '</h3><div class="legbtns" id="b-leg" role="group" aria-label="Lines on and off">' + legendHtml() + '</div>' +
      '<div class="chartbox" id="b-crown" tabindex="0" data-hand="crown" aria-label="Bending for a flat strip and roll crown against time. Arrow keys move the read-out; drag across to zoom."></div>' +
      nf.map(function (e) { return '<p class="acnot"><b>' + esc(e.end_words.charAt(0).toUpperCase() + e.end_words.slice(1)) + '</b>: not drawn, ' + esc(e.reason) + '.</p>'; }).join('') +
      formedEnds().map(function (e) { return (e.range_stated || []).map(function (t) { return '<p class="small soft">' + esc(t) + '</p>'; }).join(''); }).join('') +
      '<div class="expo"><span class="lab">Export this chart</span><button type="button" class="btn" data-exp="crown:svg">SVG</button><button type="button" class="btn" data-exp="crown:png">PNG</button><button type="button" class="btn" data-exp="crown:csv">Data as CSV</button></div>' +
      '</div><aside class="readout" id="b-ro" aria-label="Read-out"></aside></div>' +
      '<div class="ends"><b>' + esc(DA.ends_heading) + '</b> ' + esc(DA.ends_note) + '</div></section>';
    h += '<section class="card" id="three"><h2>The speed timeline, drawn three ways</h2><p class="howto">The same points, axes and labels, from the same data. All three follow the zoom buttons above and share the read-out time: move in one and the others follow.</p><div class="three">' +
      '<div class="tpanel"><h4>1. By hand (SVG), with the interaction layer</h4><div class="chartbox lib" id="b-hand3" tabindex="0" data-hand="speed3" aria-label="Exit speed against time, drawn by hand. Arrow keys move the read-out."></div><p class="tro" id="tro-hand"></p>' + factsHtml('hand') + '</div>' +
      '<div class="tpanel"><h4>2. uPlot</h4><div class="lib" id="b-uplot" tabindex="0" aria-label="Exit speed against time, drawn with uPlot. Arrow keys move the cursor; drag across to zoom."></div><p class="tro" id="tro-uplot"></p>' + factsHtml('uplot') + '</div>' +
      '<div class="tpanel"><h4>3. ECharts</h4><div class="lib" id="b-echarts" tabindex="0" aria-label="Exit speed against time, drawn with ECharts. Arrow keys move the pointer; use the slider below it, or Ctrl and the mouse wheel, to zoom."></div><p class="tro" id="tro-echarts"></p>' + factsHtml('echarts') + '</div>' +
      '</div></section>';
    $('along-root').innerHTML = h;
    Object.keys(HAND).forEach(drawHand);
    makeUplot(); makeEcharts();
    setCursor(null, 'init'); paintZoomButtons();
    say('b-live', 'Showing the whole coil, ' + tl().total_words + '.');
    fillOwnCode();
    bindHand();
  }
  function layoutAlong() {
    Object.keys(HAND).forEach(drawHand);
    if (SB.libs.u) { var el = $('b-uplot'); SB.libs.u.setSize({width: el.clientWidth, height: el.clientHeight}); }
    if (SB.libs.e) { SB.libs.e.resize(); placeEchartsPhases(); }
  }
  function fillOwnCode() {
    var sz = function (fs) { return (fs.reduce(function (a, f) { return a + f.toString().length; }, 0) / 1024).toFixed(1) + ' KB'; };
    var own = {hand: sz([drawSpeed, frame, plot, clipSeg, poly, dot, phaseLayout, drawHand, drawCursor, bindHand, setCursor, setZoom, exportChart]),
      uplot: sz([makeUplot, uplotPhases, syncUplotCursor, zoomUplot, phaseLayout]), echarts: sz([makeEcharts, placeEchartsPhases, syncEchartsCursor, zoomEcharts, phaseLayout])};
    document.querySelectorAll('[data-own]').forEach(function (el) { el.textContent = own[el.getAttribute('data-own')]; });
    paintMs();
  }
  function paintMs() { document.querySelectorAll('[data-ms]').forEach(function (el) { var v = SB.drawMs[el.getAttribute('data-ms')]; el.textContent = isNum(v) ? (v < 1 ? 'under 1 ms' : Math.round(v) + ' ms') + ' on this computer' : '–'; }); }
  // the interaction layer on the hand charts: pointer, touch, drag to zoom, keys
  function bindHand() {
    document.querySelectorAll('[data-hand]').forEach(function (box) {
      var id = box.getAttribute('data-hand'), drag = null;
      function tAt(e) { var h = HAND[id], svg = box.querySelector('svg'), r = svg.getBoundingClientRect(); return h.r.p.inv((e.clientX - r.left) * h.W / r.width); }
      function pxAt(e) { var h = HAND[id], r = box.querySelector('svg').getBoundingClientRect(); return Math.max(h.r.p.l, Math.min(h.r.p.l + h.r.p.w, (e.clientX - r.left) * h.W / r.width)); }
      box.addEventListener('pointerdown', function (e) {
        if (e.pointerType === 'mouse' && e.button !== 0) { return; }
        drag = {x0: pxAt(e), cx: e.clientX, moved: false, type: e.pointerType};
        if (e.pointerType !== 'mouse') { setCursor(tAt(e), 'hand'); }
      });
      box.addEventListener('pointermove', function (e) {
        if (drag && drag.type === 'mouse' && (e.buttons & 1)) {
          if (Math.abs(e.clientX - drag.cx) > 6) { drag.moved = true; if (!box.hasPointerCapture(e.pointerId)) { box.setPointerCapture(e.pointerId); } HAND[id].brush = [drag.x0, pxAt(e)]; drawCursor(id); }
          return;
        }
        if (!drag || drag.type !== 'mouse') { setCursor(tAt(e), 'hand'); }
      });
      box.addEventListener('pointerup', function (e) {
        if (!drag) { return; }
        var h = HAND[id];
        if (drag.moved && h.brush) { var a = h.r.p.inv(Math.min(h.brush[0], h.brush[1])), b = h.r.p.inv(Math.max(h.brush[0], h.brush[1])); h.brush = null; drag = null; setZoom(a, b, 'hand'); return; }
        h.brush = null; drag = null; setCursor(tAt(e), 'hand');
      });
      box.addEventListener('pointercancel', function () { drag = null; HAND[id].brush = null; drawCursor(id); });
      box.addEventListener('focusin', function (e) { var t = e.target.getAttribute && e.target.getAttribute('data-t'); if (t !== null && t !== undefined && e.target !== box) { setCursor(+t, 'hand'); } });
      box.addEventListener('keydown', function (e) { keyMove(e, 'hand'); });
    });
  }
  function keyMove(e, from) {
    var ts = snapTimes(); if (!ts.length) { return; }
    var i = SB.cur === null ? -1 : ts.indexOf(SB.cur), j = null;
    if (e.key === 'ArrowRight') { j = i < 0 ? 0 : Math.min(ts.length - 1, i + 1); }
    else if (e.key === 'ArrowLeft') { j = i < 0 ? ts.length - 1 : Math.max(0, i - 1); }
    else if (e.key === 'Home') { j = 0; } else if (e.key === 'End') { j = ts.length - 1; }
    else if (e.key === 'Escape') { setCursor(null, from); return; }
    if (j === null) { return; }
    e.preventDefault(); setCursor(ts[j], from);
    var q = nearestPt(tl().points, ts[j]);
    announce('At ' + timeWords(ts[j]) + ', exit speed ' + tipValue(q.tip) + (q.t !== ts[j] ? ' at ' + tipTime(q.tip) : ''));
  }
  $('along-root').addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) { return; }
    if (b.hasAttribute('data-zoom')) { var z = zoomWindows().filter(function (x) { return x.id === b.getAttribute('data-zoom'); })[0]; setZoom(z.w[0], z.w[1], 'button'); return; }
    if (b.id === 'b-reset') { SB.hidden = {}; $('b-leg').innerHTML = legendHtml(); setZoom(0, tl().total_s, 'button'); setCursor(null, 'reset'); say('b-live', 'Reset: the whole coil, every line on, no read-out.'); return; }
    if (b.hasAttribute('data-ser')) {
      var k = b.getAttribute('data-ser'); SB.hidden[k] = !SB.hidden[k];
      $('b-leg').innerHTML = legendHtml(); var nb = document.querySelector('[data-ser="' + k + '"]'); if (nb) { nb.focus(); }
      drawHand('crown'); if (SB.cur !== null) { setCursor(SB.cur, 'legend'); } else { $('b-ro').innerHTML = readoutHtml(); }
      say('b-live', b.textContent.replace(': not drawn', '') + (SB.hidden[k] ? ': off.' : ': on.')); return;
    }
    if (b.hasAttribute('data-exp')) { var p = b.getAttribute('data-exp').split(':'); exportChart(p[0], p[1]); }
  });
  // export: the chart as SVG (its colours written in) and PNG, its data as CSV (the window shown)
  function standaloneSvg(id) {
    var box = $(HAND[id].box), src = box.querySelector('svg'), cl = src.cloneNode(true), all = src.querySelectorAll('*'), cAll = cl.querySelectorAll('*');
    var props = ['fill', 'stroke', 'stroke-width', 'stroke-dasharray', 'stroke-opacity', 'fill-opacity', 'opacity', 'font-size', 'font-weight', 'font-family'];
    for (var i = 0; i < all.length; i++) { var cs = getComputedStyle(all[i]); props.forEach(function (p) { var v = cs.getPropertyValue(p); if (v) { cAll[i].setAttribute(p, v); } }); cAll[i].removeAttribute('class'); cAll[i].removeAttribute('tabindex'); cAll[i].removeAttribute('data-tip'); }
    var vb = src.viewBox.baseVal;
    cl.setAttribute('xmlns', 'http://www.w3.org/2000/svg'); cl.setAttribute('width', vb.width); cl.setAttribute('height', vb.height); cl.removeAttribute('class');
    var bg = document.createElementNS('http://www.w3.org/2000/svg', 'rect'); bg.setAttribute('width', '100%'); bg.setAttribute('height', '100%'); bg.setAttribute('fill', tok('--card'));
    cl.insertBefore(bg, cl.firstChild);
    return {text: new XMLSerializer().serializeToString(cl), w: vb.width, h: vb.height};
  }
  function chartCsv(id) {
    var rows = [['chart', 'series', 'friction_end', 'time_s', 'value', 'unit']];
    seriesList().forEach(function (sr) {
      if (!seriesOn(sr)) { return; }
      if (id === 'speed' && sr.group !== 'speed') { return; }
      if (id === 'crown' && sr.group === 'speed') { return; }
      var chart = id === 'speed' ? DA.chart_titles.timeline : DA.chart_titles.crown;
      var name = sr.group === 'speed' ? 'exit speed' : sr.group === 'bend' ? 'bending for a flat strip, ' + sr.label : 'roll crown';
      sr.pts.forEach(function (q) { if (q.t >= SB.t0 && q.t <= SB.t1) { rows.push([chart, name, sr.endWords || '', siCell(q.t), siCell(q.v), sr.group === 'speed' ? 'm/s' : sr.unit]); } });
    });
    return rows;
  }
  function exportChart(id, kind) {
    var base = id === 'speed' ? 'speed-against-time' : 'bending-and-crown-against-time';
    var btn = document.querySelector('[data-exp="' + id + ':' + kind + '"]');
    if (kind === 'csv') { var rows = chartCsv(id), txt = csvText(rows); download(base + '.csv', txt, 'text/csv;charset=utf-8'); exportPanel(btn, {id: 'exp-' + id, title: base + '.csv', text: txt.replace(/^\ufeff/, '')}); say('b-live', base + '.csv: ' + (rows.length - 1) + ' points of the window shown.'); return; }
    var s = standaloneSvg(id);
    if (kind === 'svg') { download(base + '.svg', s.text, 'image/svg+xml'); exportPanel(btn, {id: 'exp-' + id, title: base + '.svg', text: s.text}); say('b-live', base + '.svg: the chart as a drawing.'); return; }
    var img = new Image();
    img.onload = function () {
      var cv = document.createElement('canvas'); cv.width = s.w * 2; cv.height = s.h * 2;
      var ctx = cv.getContext('2d'); ctx.scale(2, 2); ctx.drawImage(img, 0, 0);
      exportPanel(btn, {id: 'exp-' + id, title: base + '.png', img: cv.toDataURL('image/png'), alt: (id === 'speed' ? DA.chart_titles.timeline : DA.chart_titles.crown) + ', as a picture'});
      cv.toBlob(function (b) { download(base + '.png', b, 'image/png'); }, 'image/png');
      say('b-live', base + '.png: ' + cv.width + ' × ' + cv.height + ' pixels.');
    };
    img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(s.text);
  }
  // ---------------------------------------------------------------- uPlot (canvas)
  function uplotPhases(u) {
    var c = tl(), ctx = u.ctx, dpr = window.devicePixelRatio || 1, l = u.bbox.left / dpr, w = u.bbox.width / dpr;
    var lay = phaseLayout(c.phases, u.scales.x.min, u.scales.x.max, function (t) { return u.valToPos(t, 'x'); }, 0, w);
    ctx.save(); ctx.strokeStyle = tok('--soft'); ctx.globalAlpha = 0.7; ctx.setLineDash([3 * dpr, 3 * dpr]); ctx.lineWidth = dpr;
    lay.bounds.forEach(function (x) { var X = Math.round((l + x) * dpr) + 0.5; ctx.beginPath(); ctx.moveTo(X, u.bbox.top); ctx.lineTo(X, u.bbox.top + u.bbox.height); ctx.stroke(); });
    ctx.globalAlpha = 1; ctx.setLineDash([]); ctx.fillStyle = tok('--soft'); ctx.font = (12 * dpr) + 'px system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif'; ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left';
    lay.labels.forEach(function (lb) { ctx.fillText(lb.text, (l + lb.x) * dpr, (30 + 13 * lb.row) * dpr); });
    ctx.fillStyle = tok('--ink'); ctx.fillText('exit speed, m/s', 2 * dpr, 12 * dpr);
    ctx.restore();
  }
  function makeUplot() {
    var el = $('b-uplot'); if (!el || !window.uPlot) { return; }
    if (SB.libs.u) { SB.libs.u.destroy(); }
    var c = tl(), xs = c.points.map(function (q) { return q.t; }), ys = c.points.map(function (q) { return q.v; });
    var vmax = Math.max.apply(null, ys) * 1.12, col = tok('--more'), soft = tok('--soft'), line = tok('--line'), ink = tok('--ink');
    var font = '12px system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif', t = performance.now();
    var u = new window.uPlot({
      width: el.clientWidth, height: el.clientHeight, padding: [44, 14, 0, 0], legend: {show: false},
      scales: {x: {time: false, range: function (uu, mn, mx) { return [mn, mx]; }}, y: {range: [0, vmax]}},
      axes: [{stroke: soft, font: font, labelFont: font, size: 28, labelGap: 0, grid: {show: false}, ticks: {stroke: soft, size: 4}, splits: function (uu) { return ticks(uu.scales.x.min, uu.scales.x.max, el.clientWidth < 420 ? 3 : 5); }, label: 'time from the start of threading, s', labelSize: 22, values: function (uu, v) { return v.map(function (x) { return sig(x, 4); }); }},
        {stroke: soft, font: font, grid: {stroke: rgba(line, 0.6), width: 1}, ticks: {show: false}, size: 40, splits: function () { return ticks(0, vmax, 3); }, values: function (uu, v) { return v.map(function (x) { return sig(x, 3); }); }}],
      series: [{}, {label: 'exit speed', stroke: col, width: 2.2, points: {show: true, size: 7, fill: col, stroke: col}}],
      cursor: {y: false, drag: {x: true, y: false, setScale: true}, points: {size: 10, fill: col, stroke: tok('--card'), width: 1.5}},
      hooks: {
        draw: [uplotPhases],
        setCursor: [function (uu) { if (SB.sync) { return; } var i = uu.cursor.idx; if (i !== null && i !== undefined && uu.cursor.left >= 0 && !(SB.cur !== null && nearestPt(c.points, SB.cur).t === xs[i])) { SB.sync = true; setCursor(xs[i], 'uplot'); SB.sync = false; } }],
        setScale: [function (uu, key) { if (key !== 'x' || SB.sync) { return; } var a = uu.scales.x.min, b = uu.scales.x.max; if (Math.abs(a - SB.t0) > 1e-6 || Math.abs(b - SB.t1) > 1e-6) { SB.sync = true; setZoom(a, b, 'uplot'); SB.sync = false; } }]}
    }, [xs, ys], el);
    SB.sync = true; u.setScale('x', {min: SB.t0, max: SB.t1}); SB.sync = false;
    SB.libs.u = u; SB.drawMs.uplot = performance.now() - t; paintMs();
    u.over.style.cursor = 'crosshair';
    var lines = u.root.querySelectorAll('.u-cursor-x'); lines.forEach(function (x) { x.style.borderColor = ink; });
    if (!el._keys) { el._keys = true; el.addEventListener('keydown', function (e) { keyMove(e, 'uplot-key'); }); }
  }
  function zoomUplot() { var u = SB.libs.u; if (!u) { return; } SB.sync = true; u.setScale('x', {min: SB.t0, max: SB.t1}); SB.sync = false; }
  function syncUplotCursor() {
    var u = SB.libs.u; if (!u) { return; }
    SB.sync = true;
    if (SB.cur === null) { u.setCursor({left: -10, top: -10}); }
    else { var q = nearestPt(tl().points, SB.cur); u.setCursor({left: u.valToPos(SB.cur, 'x'), top: u.valToPos(q.v, 'y')}); }
    SB.sync = false;
  }
  // ---------------------------------------------------------------- ECharts (SVG renderer)
  function makeEcharts() {
    var el = $('b-echarts'); if (!el || !window.echarts) { return; }
    if (SB.libs.e) { SB.libs.e.dispose(); }
    var c = tl(), t = performance.now(), col = tok('--more'), soft = tok('--soft'), line = tok('--line'), ink = tok('--ink'), card = tok('--card');
    var vmax = Math.max.apply(null, c.points.map(function (q) { return q.v; })) * 1.12;
    var ch = window.echarts.init(el, null, {renderer: 'svg'});
    ch.setOption({
      animation: false,
      aria: {enabled: true, label: {description: 'Exit speed against time, drawn with ECharts. The arrow keys move the pointer. Points: ' + c.points.map(function (q) { return q.tip; }).join('; ') + '.'}},
      textStyle: {fontFamily: 'system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif', fontSize: 12, color: ink},
      grid: {left: 44, right: 14, top: 48, bottom: 76},
      xAxis: {type: 'value', min: 0, max: c.total_s, name: 'time from the start of threading, s', nameLocation: 'middle', nameGap: 26, nameTextStyle: {color: ink, fontSize: 12},
        axisLine: {lineStyle: {color: soft}}, axisTick: {lineStyle: {color: soft}}, axisLabel: {color: soft, showMinLabel: true, showMaxLabel: false, formatter: function (v) { return sig(v, 4); }}, splitNumber: el.clientWidth < 420 ? 3 : 4, splitLine: {show: false}},
      yAxis: {type: 'value', min: 0, max: vmax, interval: ticks(0, vmax, 3)[1], axisLine: {show: false}, axisTick: {show: false}, axisLabel: {color: soft, showMaxLabel: false, formatter: function (v) { return sig(v, 3); }}, splitLine: {lineStyle: {color: line, opacity: 0.6}}},
      tooltip: {trigger: 'axis', showContent: false, axisPointer: {type: 'line', snap: true, lineStyle: {color: ink, width: 1.2, type: 'solid'}}},
      dataZoom: [{type: 'inside', xAxisIndex: 0, filterMode: 'none', zoomOnMouseWheel: 'ctrl', moveOnMouseWheel: false, moveOnMouseMove: false},
        {type: 'slider', xAxisIndex: 0, filterMode: 'none', height: 16, bottom: 6, borderColor: line, backgroundColor: 'transparent', fillerColor: rgba(tok('--blue'), 0.14),
          handleStyle: {color: card, borderColor: soft}, moveHandleStyle: {color: soft}, textStyle: {color: soft}, dataBackground: {lineStyle: {color: soft}, areaStyle: {color: line}},
          labelFormatter: function (v) { return sig(v, 3) + ' s'; }}],
      series: [{type: 'line', name: 'exit speed', data: c.points.map(function (q) { return [q.t, q.v]; }), symbol: 'circle', symbolSize: 7, showAllSymbol: true,
        lineStyle: {width: 2.2, color: col}, itemStyle: {color: col}, emphasis: {disabled: true},
        markLine: {silent: true, symbol: ['none', 'none'], label: {show: false}, lineStyle: {color: soft, type: [3, 3], width: 1, opacity: 0.7}, data: c.phases.filter(function (p) { return p.start > 0; }).map(function (p) { return {xAxis: p.start}; })}}]
    });
    SB.libs.e = ch;
    ch.on('updateAxisPointer', function (ev) {
      if (SB.sync) { return; }
      var ax = ev.axesInfo && ev.axesInfo[0]; if (!ax) { return; }
      var tt = nearestPt(c.points, ax.value).t;
      if (SB.cur !== null && nearestPt(c.points, SB.cur).t === tt) { return; }
      SB.sync = true; setCursor(tt, 'echarts'); SB.sync = false;
    });
    ch.on('datazoom', function () {
      if (SB.sync) { return; }
      var o = ch.getOption().dataZoom[0], a = o.startValue, b = o.endValue;
      if (isNum(a) && isNum(b)) { SB.sync = true; setZoom(a, b, 'echarts'); SB.sync = false; }
      placeEchartsPhases();
    });
    zoomEcharts(); placeEchartsPhases();
    SB.drawMs.echarts = performance.now() - t; paintMs();
    if (!el._keys) { el._keys = true; el.addEventListener('keydown', function (e) { keyMove(e, 'echarts-key'); }); }
  }
  function placeEchartsPhases() {
    var ch = SB.libs.e; if (!ch) { return; }
    var c = tl(), X = function (tt) { return ch.convertToPixel({xAxisIndex: 0}, tt); }, l = 44, w = ch.getWidth() - 44 - 14;
    var lay = phaseLayout(c.phases, SB.t0, SB.t1, X, l, w), soft = tok('--soft'), ink = tok('--ink');
    var g = lay.labels.map(function (lb) { return {type: 'text', x: lb.x, y: 16 + 13 * lb.row, style: {text: lb.text, fill: soft, font: '12px system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif'}, silent: true}; });
    g.push({type: 'text', x: 2, y: 2, style: {text: 'exit speed, m/s', fill: ink, font: '12px system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif'}, silent: true});
    ch.setOption({graphic: g}, {replaceMerge: ['graphic']});
  }
  function zoomEcharts() {
    var ch = SB.libs.e; if (!ch) { return; }
    SB.sync = true; ch.dispatchAction({type: 'dataZoom', startValue: SB.t0, endValue: SB.t1}); SB.sync = false; placeEchartsPhases();
  }
  function syncEchartsCursor() {
    var ch = SB.libs.e; if (!ch) { return; }
    SB.sync = true;
    if (SB.cur === null) { ch.dispatchAction({type: 'hideTip'}); ch.dispatchAction({type: 'updateAxisPointer', currTrigger: 'leave'}); }
    else { var q = nearestPt(tl().points, SB.cur), px = ch.convertToPixel({seriesIndex: 0}, [SB.cur, q.v]); ch.dispatchAction({type: 'showTip', x: px[0], y: px[1]}); }
    SB.sync = false;
  }
  themeHooks.push(function () { if (shown.along) { makeUplot(); makeEcharts(); syncUplotCursor(); syncEchartsCursor(); } });

  // ================================================================== C. the recipe, state by state
  var SC = {filter: 'all', end: DR.ends.length ? DR.ends[0].short : '', pin: null, cell: null};
  var C_FILTERS = [{id: 'all', label: 'All rows'}, {id: 'differs', label: 'Mine differs'}, {id: 'outside', label: 'Outside the window'}, {id: 'no_model', label: 'No model'}];
  function rowCells(r) { return r.every_state ? [r.every_state] : DR.columns.map(function (c) { return r.cells[c.id]; }); }
  function rowShown(r, f) { f = f || SC.filter; if (f === 'all') { return true; } return rowCells(r).some(function (c) { return c && c[f]; }); }
  function cols() { var cs = DR.columns.slice(); if (SC.pin) { var p = cs.filter(function (c) { return c.id === SC.pin; })[0]; cs = [p].concat(cs.filter(function (c) { return c.id !== SC.pin; })); } return cs; }
  var ENDS = DR.ends.map(function (e) { return e.short; });
  function endOf(l) {
    // a line's friction end ("held", "placeholder law"), alone or after a point ("start, held")
    for (var i = 0; i < ENDS.length; i++) {
      var e = ENDS[i];
      if (l.end === e) { return {end: e, pt: ''}; }
      if (l.end.length > e.length + 2 && l.end.slice(-e.length - 2) === ', ' + e) { return {end: e, pt: l.end.slice(0, -e.length - 2)}; }
    }
    return null;
  }
  function endLines(c) {
    // the lines of a cell at the chosen friction end, in place of today's "+1"
    var lines = c.lines || [];
    if (!lines.some(endOf)) { return {lines: lines, perEnd: false}; }
    var keep = [];
    lines.forEach(function (l) { var o = endOf(l); if (!o) { keep.push(l); } else if (o.end === SC.end) { keep.push({end: o.pt, text: l.text}); } });
    if (!keep.length) { keep = [{end: '', text: 'no value at this end'}]; }
    return {lines: keep, perEnd: true};
  }
  function cellText(c) { var el = endLines(c); return el.lines.map(function (l) { return (l.end ? l.end + ': ' : '') + l.text; }).join('; '); }
  function cellHtml(c) {
    var el = endLines(c);
    return el.lines.map(function (l) { return '<span class="rcl">' + (l.end ? '<span class="rcend">' + esc(l.end) + ':</span> ' : '') + esc(l.text) + '</span>'; }).join('') +
      (el.perEnd ? '<span class="rcend">' + esc(SC.end) + '</span>' : '') +
      (c.plant || []).map(function (q) { return '<span class="rcpl">' + chip(q.kind, q.text) + '<span class="sr"> (' + esc(q.words) + ')</span></span>'; }).join('');
  }
  function cellNote(r, col) {
    var c = r.every_state || r.cells[col.id];
    return '<h4>' + esc(r.name) + ', ' + esc(r.every_state ? 'every state' : col.words) + '</h4>' + (c.tip ? '<p>' + esc(c.tip) + '</p>' : '<p class="soft">No sentence for this cell.</p>') +
      (c.plant || []).map(function (q) { return '<p>' + chip(q.kind, q.text) + esc(q.tip) + '</p>'; }).join('');
  }
  function renderRecipe() {
    var cs = cols(), rows = DR.rows.filter(function (r) { return rowShown(r); });
    var n = {}; C_FILTERS.forEach(function (f) { n[f.id] = DR.rows.filter(function (r) { return rowShown(r, f.id); }).length; });
    var endW = DR.ends.filter(function (e) { return e.short === SC.end; })[0];
    var h = '<section class="card" id="recipe-card"><h2>' + esc(DR.title) + ': ' + esc(DR.pass_name) + '</h2><p class="stmt">' + esc(DR.statement) + '</p>' +
      '<p class="legend2">' + DR.counts.map(function (c) { return chip(c.kind, c.words); }).join(' ') + '</p>' +
      '<div class="ctrls"><span class="lab" id="c-fl">Rows</span><div class="seg" role="group" aria-labelledby="c-fl">' + C_FILTERS.map(function (f) { return '<button type="button" data-cfilter="' + f.id + '" aria-pressed="' + (SC.filter === f.id) + '">' + esc(f.label) + ' <span class="soft">' + n[f.id] + '</span></button>'; }).join('') + '</div></div>' +
      '<div class="ctrls"><span class="lab" id="c-el">Friction end</span><div class="seg" role="group" aria-labelledby="c-el">' + DR.ends.map(function (e) { return '<button type="button" data-cend="' + esc(e.short) + '" aria-pressed="' + (SC.end === e.short) + '" title="' + esc(e.words) + '">' + esc(e.short) + '</button>'; }).join('') + '</div>' +
      '<button type="button" class="btn" id="c-copy">Copy for the recipe sheet</button>' + (SC.pin ? '<button type="button" class="btn" data-cpin="">Unpin ' + esc(DR.columns.filter(function (c) { return c.id === SC.pin; })[0].short) + '</button>' : '') + '</div>' +
      '<p class="small soft">Where a value rests on friction, the table shows the end chosen: “' + esc(SC.end) + '”: ' + esc(endW ? endW.words : '') + '. Each end is one of the tool\'s assumptions, not a bound.</p>' +
      '<p class="live" id="c-live" aria-live="polite">Showing ' + rows.length + ' of ' + DR.rows.length + ' rows' + (SC.pin ? ', ' + DR.columns.filter(function (c) { return c.id === SC.pin; })[0].words + ' pinned first' : '') + '.</p>';
    // the wide screen: rows are the settings, columns the states; fixed header and first column
    h += '<div class="tscroll rcwrap" tabindex="0" aria-label="The recipe table; scrolls both ways"><table class="rctab"><caption class="sr">' + esc(DR.title) + '</caption><thead><tr><th class="c0" scope="col">Setting or value</th>' + cs.map(function (c) {
      var pin = SC.pin === c.id;
      return '<th scope="col"' + (pin ? ' class="pincol"' : '') + ' title="' + esc(c.words) + '"><span class="sh">' + esc(c.short) + (pin ? ' <span class="tag pin">pinned</span>' : '') + '</span><button type="button" class="btn pinb" data-cpin="' + esc(c.id) + '" aria-pressed="' + pin + '" aria-label="' + esc((pin ? 'Unpin ' : 'Pin ') + c.words) + '">' + (pin ? 'Unpin' : 'Pin') + '</button></th>';
    }).join('') + '</tr></thead><tbody>';
    rows.forEach(function (r) {
      h += '<tr><th class="c0" scope="row">' + esc(r.name) + (r.note ? '<span class="rcnote">' + esc(r.note) + '</span>' : '') + '</th>';
      if (r.every_state) {
        var key = r.id + '|every';
        h += '<td class="rc-' + esc(r.every_state.kind) + '" colspan="' + cs.length + '"><button type="button" class="cellbtn" data-cell="' + key + '" aria-expanded="' + (SC.cell === key) + '">' + chip(r.every_state.kind, '') + esc(cellText(r.every_state)) + ', every state</button></td>';
      } else {
        cs.forEach(function (c) {
          var cell = r.cells[c.id], pin = SC.pin === c.id ? ' pincol' : '';
          if (!cell || cell.kind === 'blank') { h += '<td class="rc-blank' + pin + '"></td>'; return; }
          if (cell.kind === 'na') { h += '<td class="rc-na' + pin + '"><span class="sr">not applicable</span><span aria-hidden="true">·</span></td>'; return; }
          var key2 = r.id + '|' + c.id;
          h += '<td class="rc-' + esc(cell.kind) + pin + '"><button type="button" class="cellbtn" data-cell="' + key2 + '" aria-expanded="' + (SC.cell === key2) + '" aria-label="' + esc(r.name + ', ' + c.words + ': ' + cellText(cell)) + '">' + (cell.kind !== 'computed' ? chip(cell.kind, '') : '') + cellHtml(cell) + '</button></td>';
        });
      }
      h += '</tr>';
    });
    h += '</tbody></table></div>';
    var note = '';
    if (SC.cell && !SC.cellMobile) { var kk = SC.cell.split('|'), rr = DR.rows.filter(function (x) { return x.id === kk[0]; })[0], cc = DR.columns.filter(function (x) { return x.id === kk[1]; })[0] || {words: 'every state'}; if (rr) { note = cellNote(rr, cc); } }
    h += '<div class="cellnote rcnoteW" id="c-note"' + (note ? '' : ' hidden') + '>' + note + '</div>';
    // the phone: today's stacked blocks per state, the same filters (a pinned state first)
    h += '<div class="rcblocks">' + cs.map(function (c) {
      var items = rows.filter(function (r) { var cell = r.every_state || r.cells[c.id]; return cell && cell.kind !== 'na' && cell.kind !== 'blank'; });
      var pin = SC.pin === c.id;
      return '<section class="rcblock' + (pin ? ' pinned' : '') + '"><div class="bh"><h4>' + esc(c.words) + (pin ? ' <span class="tag pin">pinned</span>' : '') + '</h4><button type="button" class="btn pinb" data-cpin="' + esc(c.id) + '" aria-pressed="' + pin + '" aria-label="' + esc((pin ? 'Unpin ' : 'Pin ') + c.words) + '">' + (pin ? 'Unpin' : 'Pin') + '</button></div>' +
        (items.length ? '<dl>' + items.map(function (r) {
          var cell = r.every_state || r.cells[c.id], key = r.id + '|' + (r.every_state ? 'every' : c.id), open = SC.cell === key && SC.cellMobile === c.id;
          return '<div class="rcitem"><dt>' + esc(r.name) + '</dt><dd><button type="button" class="cellbtn" data-cell="' + key + '" data-mcol="' + esc(c.id) + '" aria-expanded="' + !!open + '">' + (cell.kind !== 'computed' ? chip(cell.kind, '') : '') + cellHtml(cell) + '</button>' + (open ? '<div class="cellnote">' + cellNote(r, c) + '</div>' : '') + '</dd></div>';
        }).join('') + '</dl>' : '<p class="small soft">No row in this state for this filter.</p>') + '</section>';
    }).join('') + '</div>';
    if (DR.comparison && DR.comparison.length) { h += '<details class="small" style="margin-top:.6rem"><summary>Your recipe values beside the tool\'s</summary><ul>' + DR.comparison.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></details>'; }
    $('recipe-root').innerHTML = h + '</section>';
    if (SC.focus) { var f = document.querySelector(SC.focus); if (f) { f.focus(); } SC.focus = null; }
  }
  $('recipe-root').addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) { return; }
    if (b.hasAttribute('data-cfilter')) { SC.filter = b.getAttribute('data-cfilter'); SC.focus = '[data-cfilter="' + SC.filter + '"]'; renderRecipe(); return; }
    if (b.hasAttribute('data-cend')) { SC.end = b.getAttribute('data-cend'); SC.focus = '[data-cend="' + SC.end + '"]'; renderRecipe(); announce('Friction end: ' + SC.end); return; }
    if (b.hasAttribute('data-cpin')) { var id = b.getAttribute('data-cpin'); SC.pin = id && SC.pin !== id ? id : null; SC.focus = SC.pin ? (narrow() ? '.rcblocks ' : '.rctab ') + '[data-cpin="' + SC.pin + '"]' : '#c-copy'; renderRecipe(); announce(SC.pin ? 'State pinned' : 'No state pinned'); return; }
    if (b.hasAttribute('data-cell')) {
      var k = b.getAttribute('data-cell'), m = b.getAttribute('data-mcol');
      if (m) { var same = SC.cell === k && SC.cellMobile === m; SC.cell = same ? null : k; SC.cellMobile = same ? null : m; SC.focus = '.rcblocks [data-cell="' + k + '"][data-mcol="' + m + '"]'; }
      else { SC.cell = SC.cell === k && !SC.cellMobile ? null : k; SC.cellMobile = null; SC.focus = '.rctab [data-cell="' + k + '"]'; }
      renderRecipe(); return;
    }
    if (b.id === 'c-copy') { copyRecipe(); }
  });
  $('recipe-root').addEventListener('keydown', function (e) { if (e.key === 'Escape' && SC.cell) { var k = SC.cell; SC.cell = null; SC.focus = '[data-cell="' + k + '"]'; renderRecipe(); } });
  function copyRecipe() {
    var cs = cols(), rows = DR.rows.filter(function (r) { return rowShown(r); });
    var lines = [DR.title + ': ' + DR.pass_name + ' (friction end: ' + SC.end + ')', ['Setting or value'].concat(cs.map(function (c) { return c.words; })).join('\t')];
    rows.forEach(function (r) {
      if (r.every_state) { lines.push([r.name, cellText(r.every_state) + ', every state'].join('\t')); return; }
      lines.push([r.name].concat(cs.map(function (c) { var cell = r.cells[c.id]; return !cell || cell.kind === 'blank' ? '' : cell.kind === 'na' ? 'not applicable' : cellText(cell); })).join('\t'));
    });
    copyText(lines.join('\n') + '\n', function (ok) { say('c-live', ok ? 'Copied ' + rows.length + ' rows for the recipe sheet (tab separated, values with units, friction end ' + SC.end + ').' : 'Copying was not allowed: the rows are shown below.'); }, $('c-copy'));
  }

  // ================================================================== D. previous runs (examples)
  var SD = {q: '', way: 'all', status: 'all', sel: [], cmp: false};
  var WAY = {setup: 'Check a set-up', causes: 'Find the cause'}, STATUS = {done: 'finished', running: 'running', stopped: 'stopped'};
  function runsShown() {
    var q = SD.q.trim().toLowerCase();
    return DN.runs.filter(function (r) {
      return (SD.way === 'all' || r.way === SD.way) && (SD.status === 'all' || r.status === SD.status) &&
        (!q || [r.name, r.product, r.gauge].join(' ').toLowerCase().indexOf(q) >= 0);
    });
  }
  function renderRuns(keepFocus) {
    var rs = runsShown();
    var h = '<section class="card"><h2>Previous runs</h2><p class="example">Example runs, invented for this prototype: not results of the tool.</p>' +
      '<div class="ctrls"><label class="lab" for="d-q">Search</label><input type="search" class="search" id="d-q" placeholder="Name, product or gauge" value="' + esc(SD.q) + '"></div>' +
      '<div class="ctrls"><span class="lab" id="d-wl">Way in</span><div class="seg" role="group" aria-labelledby="d-wl">' + [['all', 'All'], ['setup', WAY.setup], ['causes', WAY.causes]].map(function (w) { return '<button type="button" data-dway="' + w[0] + '" aria-pressed="' + (SD.way === w[0]) + '">' + esc(w[1]) + '</button>'; }).join('') + '</div>' +
      '<span class="lab" id="d-sl">Status</span><div class="seg" role="group" aria-labelledby="d-sl">' + [['all', 'All'], ['done', 'finished'], ['running', 'running'], ['stopped', 'stopped']].map(function (w) { return '<button type="button" data-dst="' + w[0] + '" aria-pressed="' + (SD.status === w[0]) + '">' + esc(w[1]) + '</button>'; }).join('') + '</div></div>' +
      '<div class="ctrls"><button type="button" class="btn" id="d-cmp"' + (SD.sel.length === 2 ? '' : ' disabled') + '>Compare the two ticked</button><span class="small soft" id="d-live">' + (SD.sel.length === 2 ? 'Two runs ticked.' : 'Tick two finished runs to compare them.') + ' ' + rs.length + ' of ' + DN.runs.length + ' runs shown.</span></div>' +
      '<div class="tscroll" style="border:0"><table class="runs"><thead><tr><th>Compare</th><th>Run</th><th>Way in</th><th>Status</th><th>When</th><th>First line</th></tr></thead><tbody>' + rs.map(function (r) {
        var can = !!DN.compare[r.id], on = SD.sel.indexOf(r.id) >= 0;
        return '<tr><td><label class="pick"><input type="checkbox" data-dsel="' + r.id + '"' + (on ? ' checked' : '') + (can ? '' : ' disabled') + '><span class="sr">Compare ' + esc(r.name) + '</span>' + (can ? '' : '<span class="small soft">' + (r.status === 'running' ? 'still running' : 'did not finish') + '</span>') + '</label></td>' +
          '<td><b>' + esc(r.name) + '</b><br><span class="small soft">' + esc(r.product + ', ' + r.gauge) + '</span></td><td>' + esc(WAY[r.way]) + '</td><td>' + esc(STATUS[r.status]) + '</td><td class="num">' + esc(r.when) + '</td><td class="small">' + esc(r.summary.headline) + '</td></tr>';
      }).join('') + (rs.length ? '' : '<tr><td colspan="6" class="soft">No run matches.</td></tr>') + '</tbody></table></div>';
    if (SD.cmp && SD.sel.length === 2) {
      var a = DN.runs.filter(function (r) { return r.id === SD.sel[0]; })[0], b = DN.runs.filter(function (r) { return r.id === SD.sel[1]; })[0];
      var A = DN.compare[a.id], B = DN.compare[b.id], keys = Object.keys(A); Object.keys(B).forEach(function (k) { if (keys.indexOf(k) < 0) { keys.push(k); } });
      var nd = keys.filter(function (k) { return (A[k] || '–') !== (B[k] || '–'); }).length;
      h += '<h3 style="margin-top:1rem" id="d-cmph" tabindex="-1">Side by side: ' + nd + ' difference' + (nd === 1 ? '' : 's') + ' marked</h3><div class="tscroll" style="border:0"><table class="cmpt"><thead><tr><th></th><th>' + esc(a.name) + '</th><th>' + esc(b.name) + '</th></tr></thead><tbody>' +
        keys.map(function (k) { var d = (A[k] || '–') !== (B[k] || '–'); return '<tr' + (d ? ' class="diff"' : '') + '><th scope="row">' + esc(k) + '</th><td>' + esc(A[k] || '–') + '</td><td>' + esc(B[k] || '–') + '</td></tr>'; }).join('') + '</tbody></table></div>';
    }
    $('runs-root').innerHTML = h + '</section>';
    if (keepFocus) { var f = document.querySelector(keepFocus); if (f) { f.focus(); if (f.id === 'd-q') { f.setSelectionRange(f.value.length, f.value.length); } } }
  }
  $('runs-root').addEventListener('input', function (e) { if (e.target.id === 'd-q') { SD.q = e.target.value; renderRuns('#d-q'); } });
  $('runs-root').addEventListener('change', function (e) {
    var id = e.target.getAttribute('data-dsel'); if (!id) { return; }
    if (e.target.checked) { SD.sel.push(id); if (SD.sel.length > 2) { SD.sel.shift(); } } else { SD.sel = SD.sel.filter(function (x) { return x !== id; }); }
    SD.cmp = false; renderRuns('[data-dsel="' + id + '"]');
  });
  $('runs-root').addEventListener('click', function (e) {
    var b = e.target.closest('button'); if (!b) { return; }
    if (b.hasAttribute('data-dway')) { SD.way = b.getAttribute('data-dway'); renderRuns('[data-dway="' + SD.way + '"]'); }
    if (b.hasAttribute('data-dst')) { SD.status = b.getAttribute('data-dst'); renderRuns('[data-dst="' + SD.status + '"]'); }
    if (b.id === 'd-cmp') { SD.cmp = true; renderRuns('#d-cmph'); }
  });

  // ------------------------------------------------------------------ start
  var lastNarrow = narrow(), rz = null;
  window.addEventListener('resize', function () {
    clearTimeout(rz);
    rz = setTimeout(function () {
      if (!$('scr-setup').hidden && (narrow() !== lastNarrow || SA.view === 'route')) { renderSetup(); }
      if (narrow() !== lastNarrow) { renderRecipe(); }
      lastNarrow = narrow();
      if (shown.along && !$('scr-along').hidden) { layoutAlong(); }
    }, 150);
  });
  renderRecipe(); renderRuns();
  showScreen(location.hash.slice(1) || 'setup');
}());
