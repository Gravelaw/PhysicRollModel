  // ------------------------------------------------------------------ interactive tables (SPEC28 package 9)
  // One small hand-written helper for the tables of the results (A3: no table library). A table
  // draws a control only when band_plain.RESULT_CONTROLS (meta.result_controls) lists that table
  // for the control (A5): a control the owner finds noise is dropped by deleting its row there.
  // Sorting, filters, copy and CSV read the typed values of the summary (package 8), never its
  // words; every number shown or exported is the summary's own (R4: nothing is computed or
  // converted here). With no control used, every table reads as before. State per table in
  // S.tables[key]: kept over a redraw, a resize and the opening of another run.
  S.tables = {};
  S.ix = {pass: null};                    // the pinned pass (package 10 marks it in its charts)
  var TBL = {};                           // key -> {draw: html of the block, body, copy, csv}
  function ctrlOn(table, id) {
    var list = (M && M.result_controls) || [];
    for (var i = 0; i < list.length; i++) { if (list[i].id === id) { return (list[i].tables || []).indexOf(table) >= 0; } }
    return false;
  }
  function tst(key) {
    var t = S.tables[key];
    if (!t) { t = S.tables[key] = {sort: null, filter: {}, q: '', hide: {}, end: null, pin: null, open: false, cell: null, picked: [], comparing: false}; }
    return t;
  }
  // the filter values in force: those chosen that this table offers now (a value chosen on
  // another run that this one does not have is not applied)
  function activeOf(st, offered) { return offered.filter(function (k) { return st.filter[k]; }); }
  function narrowView() { return !!(window.matchMedia && window.matchMedia('(max-width: 860px)').matches); }
  function tchip(key, act, v, on, label, extra) {
    return '<button type="button" class="tchip' + (on ? ' on' : '') + '" data-tc="' + esc(key) + '" data-act="' + act + '" data-v="' + esc(v) + '" aria-pressed="' + (on ? 'true' : 'false') + '"' + (extra || '') + '>' + label + '</button>';
  }
  function tbtn(key, act, label, extra) {
    return '<button type="button" class="btn small tbtn" data-tc="' + esc(key) + '" data-act="' + act + '" data-v=""' + (extra || '') + '>' + label + '</button>';
  }
  function tgroup(label, inner) {
    return inner ? '<div class="tgrp" role="group" aria-label="' + esc(label) + '"><span class="tlab" aria-hidden="true">' + esc(label) + '</span>' + inner + '</div>' : '';
  }
  // the quiet fold "Table tools" above a table; closed by default, its state kept
  function toolsHtml(key, groups) {
    var parts = groups.filter(Boolean);
    if (!parts.length) { return ''; }
    var st = tst(key);
    return '<details class="ttools noprint" data-tfold="' + esc(key) + '"' + (st.open ? ' open' : '') + '><summary>Table tools</summary><div class="tbar">' + parts.join('') + '</div></details>';
  }
  // the line that says what a control changed (only while one is in force), with "Show all"
  function activeLine(key, bits) {
    var b = bits.filter(Boolean);
    if (!b.length) { return ''; }
    return '<p class="tactive noprint">' + esc(b.join('; ')) + '. <button type="button" class="btn link" data-tc="' + esc(key) + '" data-act="clear" data-v="">Show all, in the app\'s order</button></p>';
  }
  function shownWords(n, total, noun) { return n === total ? '' : 'Showing ' + n + ' of ' + total + ' ' + noun; }
  function sortTh(key, v, label, st, natural, cls) {
    // a sort button in a column head; aria-sort says the order in force
    var on = st.sort === v;
    return '<th scope="col"' + (cls ? ' class="' + cls + '"' : '') + ' aria-sort="' + (on ? natural : 'none') + '"><button type="button" class="thsort" data-tc="' + esc(key) + '" data-act="sort" data-v="' + esc(v) + '" aria-pressed="' + (on ? 'true' : 'false') + '">' + esc(label) +
      '<span class="sarr" aria-hidden="true">' + (on ? (natural === 'ascending' ? ' ▲' : ' ▼') : ' ↕') + '</span></button></th>';
  }
  // a stable sort by a number (rows without one keep their order, after the others)
  function sortBy(list, num, desc) {
    return list.map(function (x, i) { return {x: x, i: i, v: num(x)}; }).sort(function (a, b) {
      var av = isNum(a.v), bv = isNum(b.v);
      if (av && bv && a.v !== b.v) { return desc ? b.v - a.v : a.v - b.v; }
      if (av !== bv) { return av ? -1 : 1; }
      return a.i - b.i;
    }).map(function (o) { return o.x; });
  }
  function textHit(q, parts) {
    var t = String(q || '').trim().toLowerCase();
    if (!t) { return true; }
    var all = parts.join(' ').toLowerCase();
    return t.split(/\s+/).every(function (w) { return all.indexOf(w) >= 0; });
  }

  // ------------------------------------------------------------------ copy and CSV
  // "Copy" uses the clipboard where the browser offers it; where it does not (or refuses), the
  // text is shown selected in a box under the tools, to copy with Ctrl+C
  function copyText(text, el, what) {
    function done() { announce('Copied ' + what + '.'); markDone(el, 'Copied'); }
    function fallback() { copyBox(text, el, what); }
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) { navigator.clipboard.writeText(text).then(done, fallback); return; }
    } catch (err) { /* no clipboard here */ }
    fallback();
  }
  function copyBox(text, el, what) {
    var host = el && el.closest('[data-table]'), old = host && host.querySelector('.copybox');
    if (old) { old.remove(); }
    var box = document.createElement('div');
    box.className = 'copybox noprint'; box.setAttribute('role', 'group'); box.setAttribute('aria-label', 'Text to copy: ' + what);
    box.innerHTML = '<p class="small">The clipboard is not available here. The text is selected below: press Ctrl+C (on a Mac ⌘C) to copy it.</p><textarea readonly rows="6"></textarea><p><button type="button" class="btn small" data-copy-close="1">Close</button></p>';
    box.querySelector('textarea').value = text;
    var tools = host && host.querySelector('.ttools');
    if (tools && tools.parentNode) { tools.parentNode.insertBefore(box, tools.nextSibling); } else if (el && el.parentNode) { el.parentNode.appendChild(box); } else { return; }
    var ta = box.querySelector('textarea');
    ta.focus({preventScroll: true}); ta.select();
    var ok = false;
    try { ok = document.execCommand && document.execCommand('copy'); } catch (err) { ok = false; }
    if (ok) { box.querySelector('p').textContent = 'Copied with the browser\'s own copy. The text is below as well.'; }
    announce(ok ? 'Copied ' + what + '.' : 'The text is selected: press Ctrl+C to copy it.');
  }
  document.addEventListener('click', function (e) {
    var c = e.target.closest && e.target.closest('[data-copy-close]');
    if (!c) { return; }
    var box = c.closest('.copybox'), host = box.closest('[data-table]');
    box.remove();
    var b = host && host.querySelector('[data-act="copy"]'); if (b) { b.focus({preventScroll: true}); }
  });
  function markDone(el, word) {
    if (!el) { return; }
    el.setAttribute('data-done', word);
    setTimeout(function () { if (el.isConnected) { el.removeAttribute('data-done'); } }, 2500);
  }
  // CSV (O21): UTF-8 with a byte-order mark (Excel opens it as UTF-8), comma separated, "." as the
  // decimal point, a header row with the units; numbers stay numbers; a text cell that starts
  // with =, +, -, @ (or a tab or a carriage return) gets a leading ' so no spreadsheet takes it
  // for a formula
  function csvCell(x) {
    if (x === null || x === undefined) { return ''; }
    if (typeof x === 'number') { return isFinite(x) ? String(x) : ''; }
    var s = String(x);
    if (/^[=+\-@\t\r]/.test(s)) { s = "'" + s; }
    if (/[",\r\n]/.test(s)) { s = '"' + s.replace(/"/g, '""') + '"'; }
    return s;
  }
  function csvText(head, rows) {
    return '\ufeff' + [head].concat(rows).map(function (r) { return r.map(csvCell).join(','); }).join('\r\n') + '\r\n';
  }
  function saveText(name, text, type) {
    var a = document.createElement('a'), url = URL.createObjectURL(new Blob([text], {type: type}));
    a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
  }
  function fileStem(what) {
    var n = (S.run && S.run.name) || 'band';
    return (n + '-' + what).replace(/[^A-Za-z0-9_.-]+/g, '-').replace(/-+/g, '-').slice(0, 120);
  }
  function csvSave(key, what, head, rows, el) {
    saveText(fileStem(what) + '.csv', csvText(head, rows), 'text/csv;charset=utf-8');
    announce('Downloaded ' + rows.length + ' rows as a CSV file.');
    markDone(el, 'Saved');
  }

  // ------------------------------------------------------------------ actions and redraws
  // a table is one block [data-table=key]; a control redraws that block only (the rest of the
  // page and the focus stay; the focus goes back to the same control)
  function tableRedraw(key, back) {
    var el = document.querySelector('[data-table="' + key + '"]'), t = TBL[key];
    if (!el || !t) { return; }
    // a tools fold opened just before (its toggle event not yet handled) is not drawn closed
    // again (found with SPEC30 package 10); a state already set is kept as it is
    el.querySelectorAll('[data-tfold]').forEach(function (d) { var s0 = tst(d.getAttribute('data-tfold')); if (d.open && !s0.open) { s0.open = true; } });
    var y = window.scrollY;
    var wrap = document.createElement('div'); wrap.innerHTML = t.draw();
    var fresh = wrap.firstElementChild;
    if (!fresh) { return; }
    el.parentNode.replaceChild(fresh, el);
    if (fresh.closest('.result')) { chartStops(fresh); }
    if (t.after) { t.after(fresh); }
    var f = back ? fresh.querySelector(back) : null;
    if (!f && back) { f = fresh.querySelector('.ttools > summary'); }
    if (f) { f.focus({preventScroll: true}); }
    window.scrollTo(0, y);
    if (key === 'limits') { m3dsTable(); }        // issue 97: the model follows the pass chosen
  }
  function backSel(el) {
    if (!el) { return null; }
    var a = el.getAttribute('data-act'), v = el.getAttribute('data-v'), k = el.getAttribute('data-tc');
    if (el.hasAttribute('data-tsearch')) { return '[data-tsearch="' + k + '"]'; }
    return '[data-tc="' + k + '"][data-act="' + a + '"][data-v="' + String(v === null ? '' : v).replace(/["\\]/g, '\\$&') + '"]';
  }
  function tableAct(key, act, v, el) {
    var st = tst(key), t = TBL[key];
    if (act === 'copy') { if (t && t.copy) { t.copy(el); } return; }
    if (act === 'csv') { if (t && t.csv) { t.csv(el); } return; }
    if (t && t.act && t.act(act, v, el) === true) { return; }       // a table's own action
    if (act === 'sort') { st.sort = st.sort === v ? null : v; }
    else if (act === 'filter') { if (v === '') { st.filter = {}; } else { st.filter[v] = !st.filter[v]; } }
    else if (act === 'end') { st.end = v || null; }
    else if (act === 'col') { st.hide[v] = !st.hide[v]; }
    else if (act === 'pinstate') { st.pin = st.pin === v ? null : v; announce(st.pin ? 'State pinned: ' + (el.getAttribute('data-words') || v) + '.' : 'No state pinned.'); }
    else if (act === 'unpinstate') { st.pin = null; announce('No state pinned.'); }
    else if (act === 'clear') { st.sort = null; st.filter = {}; st.q = ''; st.end = null; st.hide = {}; announce('All rows shown, in the app\'s order.'); }
    else { return; }
    tableRedraw(key, act === 'clear' ? '.ttools > summary' : backSel(el));
    if (act !== 'clear' && t && t.say) { announce(t.say()); }
  }
  document.addEventListener('click', function (e) {
    var t = e.target.closest && e.target.closest('[data-tc]');
    if (!t || t.tagName === 'INPUT') { return; }
    e.preventDefault();
    tableAct(t.getAttribute('data-tc'), t.getAttribute('data-act'), t.getAttribute('data-v'), t);
  });
  document.addEventListener('toggle', function (e) {
    var d = e.target;
    if (d.getAttribute && d.getAttribute('data-tfold')) { tst(d.getAttribute('data-tfold')).open = d.open; }
  }, true);
  // a search box redraws the rows only (the box keeps the focus and what is typed)
  document.addEventListener('input', function (e) {
    var t = e.target;
    if (!t.getAttribute || !t.getAttribute('data-tsearch')) { return; }
    var key = t.getAttribute('data-tsearch'), st = tst(key), tb = TBL[key];
    st.q = t.value;
    var body = document.querySelector('[data-tbody="' + key + '"]');
    if (body && tb && tb.body) { body.innerHTML = tb.body(); if (tb.say) { announceSoon(tb.say()); } }
  });
  var sayT = null;
  function announceSoon(text) { clearTimeout(sayT); sayT = setTimeout(function () { announce(text); }, 600); }
  // the checkbox of a run to compare (T8) is a real checkbox
  document.addEventListener('change', function (e) {
    var t = e.target;
    if (!t.getAttribute || !t.getAttribute('data-tpick')) { return; }
    var key = t.getAttribute('data-tpick'), st = tst(key), id = t.value;
    st.picked = st.picked.filter(function (x) { return x !== id; });
    if (t.checked) { st.picked.push(id); }
    if (st.picked.length > 2) { st.picked = st.picked.slice(-2); }
    tableRedraw(key, '[data-tpick="' + key + '"][value="' + id + '"]');
    announce(st.picked.length === 2 ? 'Two runs selected: press "Compare the two".' : st.picked.length + ' of 2 runs selected.');
  });

  // ------------------------------------------------------------------ the set-up view, asked with the answers
  // "Show the set-up result" (A4): in the run bar of the set-up path, beside the quick or
  // detailed choice, on both set-up steps; a display choice (meta.display_questions), sent as
  // display.setup_view beside the answers and never in them; kept with the unsent answers and
  // the default of the next run
  function setupViewQ() { return ((M && M.display_questions) || []).filter(function (x) { return x.id === 'setup_view'; })[0] || null; }
  function setupViewNow() {
    var q = setupViewQ(), ok = q ? q.choices.map(function (c) { return c.value; }) : [];
    return ok.indexOf(S.setupView) >= 0 ? S.setupView : q ? q.default : 'both';
  }
  function setupViewPick() {
    var q = setupViewQ();
    if (!q || !isSetup()) { return ''; }
    var cur = setupViewNow();
    return '<span class="vpick"><label for="f-setup-view"><span class="nx-long">' + esc(q.wording) + '</span><span class="nx-short">Show</span></label>' +
      '<select id="f-setup-view" data-setup-pref="1" title="' + esc(q.help) + '">' + q.choices.map(function (c) {
        return '<option value="' + esc(c.value) + '"' + (c.value === cur ? ' selected' : '') + '>' + esc(c.label) + '</option>';
      }).join('') + '</select></span>';
  }
  document.addEventListener('change', function (e) {
    var t = e.target;
    if (!t.getAttribute || !t.getAttribute('data-setup-pref')) { return; }
    S.setupView = t.value; schedulePersist();
  });

  // ------------------------------------------------------------------ T1: how close each limit is
  // The set-up result pass by pass, as the whole route, or both (A4): the view chosen with the
  // answers (the run's view_pref), changeable at the top of the card (route_view), remembered
  // for the run. A run stored without it opens as "both" (O26).
  function displayChoices() {
    var q = ((M && M.display_questions) || []).filter(function (x) { return x.id === 'setup_view'; })[0];
    return q ? q.choices : [];
  }
  function limitsView(v) {
    if (!v.route_matrix || !v.route_matrix.rows || !displayChoices().length) { return 'pass'; }   // an older summary: today's card
    var p = S.run && S.run.view_pref;
    return ['pass', 'route', 'both'].indexOf(p) >= 0 ? p : 'both';
  }
  function viewSwitch(v, view) {
    if (!ctrlOn('limits', 'route_view') || !v.route_matrix || !v.route_matrix.rows) { return ''; }
    var cs = displayChoices();
    if (!cs.length) { return ''; }
    return '<div class="vswitch noprint" role="radiogroup" aria-label="Show the set-up result"><span class="vlab" aria-hidden="true">Show</span><span class="seg vseg">' + cs.map(function (c) {
      return '<label><input type="radio" name="setup-view" data-setup-view="' + esc(c.value) + '"' + (view === c.value ? ' checked' : '') + '>' + esc(c.short || c.label) + '</label>';
    }).join('') + '</span></div>';
  }
  document.addEventListener('change', function (e) {
    var t = e.target;
    if (!t.getAttribute || !t.getAttribute('data-setup-view') || !t.checked || !S.run) { return; }
    var v = t.getAttribute('data-setup-view'), run = S.run;
    run.view_pref = v;
    tableRedraw('limits', 'input[data-setup-view="' + v + '"]');
    announce('Shown: ' + (displayChoices().filter(function (c) { return c.value === v; })[0] || {label: v}).label + '.');
    // remembered for the run (no engine run); a refusal leaves the page as it is
    api('POST', '/api/runs/' + run.id + '/view', {setup_view: v}).then(function () { /* kept */ }).catch(pageFailed);
  });
  function passOfId(v, id) { return v.passes.filter(function (p) { return p.pass_id === id; })[0] || null; }
  function passIdOf(v, label) { var p = v.passes.filter(function (x) { return x.label === label; })[0]; return p ? p.pass_id : null; }
  // a pass's rows as the pass table shows them (margin rows), by check id
  function rowsByPass(v) {
    var out = {};
    v.passes.forEach(function (p) { var m = out[p.pass_id] = {}; p.groups.forEach(function (g) { g.rows.forEach(function (r) { m[r.id || r.class_id] = r; }); }); });
    return out;
  }
  function rowShare(r) {
    var n = r.num || {};
    if (isNum(n.share_lo) && isNum(n.share_hi)) { return Math.min(n.share_lo, n.share_hi); }
    return isNum(n.share_lo) ? n.share_lo : isNum(n.share_hi) ? n.share_hi : null;
  }
  var LIMIT_KINDS = ['outside', 'close', 'depends', 'within', 'state'];
  var KIND_SHORT = {outside: 'outside', close: 'close', depends: 'depends', within: 'within', state: 'not judged', not_assessed: 'not assessed', no_comparison: 'no comparison'};
  function limitsKinds(v) {
    var n = {};
    v.passes.forEach(function (p) { p.groups.forEach(function (g) { g.rows.forEach(function (r) { n[r.kind] = (n[r.kind] || 0) + 1; }); }); });
    return n;
  }
  function limitsTools(v, view) {
    var key = 'limits', st = tst(key), n = limitsKinds(v), kinds = LIMIT_KINDS.filter(function (k) { return n[k]; });
    var g = [];
    if (ctrlOn(key, 'sort')) { g.push(tgroup('Order', tchip(key, 'sort', 'share', st.sort === 'share', 'Closest margin first'))); }
    if (ctrlOn(key, 'filter_status') && kinds.length > 1) {
      g.push(tgroup('Show only', kinds.map(function (k) { return tchip(key, 'filter', k, !!st.filter[k], scMark(k) + esc(KIND_SHORT[k]) + ' <span class="n">' + n[k] + '</span>', ' title="' + esc((v.legend.filter(function (l) { return l.kind === k; })[0] || {}).words || '') + '"'); }).join('')));
    }
    var out = [];
    if (ctrlOn(key, 'copy')) { out.push(tbtn(key, 'copy', 'Copy')); }
    if (ctrlOn(key, 'csv')) { out.push(tbtn(key, 'csv', 'Download CSV')); }
    if (out.length) { g.push(tgroup('Take the rows', out.join(''))); }
    return toolsHtml(key, g);
  }
  function limitsActive(v) {
    var st = tst('limits'), n = limitsKinds(v), act = activeOf(st, LIMIT_KINDS.filter(function (k) { return n[k]; }));
    var bits = [];
    if (act.length && ctrlOn('limits', 'filter_status')) { bits.push('Showing only rows ' + act.map(function (k) { return KIND_SHORT[k]; }).join(' or ')); }
    if (st.sort === 'share' && ctrlOn('limits', 'sort')) { bits.push('closest margin first'); }
    return activeLine('limits', bits);
  }
  function pinLine(v) {
    if (!ctrlOn('limits', 'pin_pass') || !S.ix.pass) { return ''; }
    var p = passOfId(v, S.ix.pass);
    if (!p) { return ''; }
    return '<p class="pinline noprint"><span class="tag pin">pinned</span> <b>' + esc(p.pass_name) + '</b> <button type="button" class="btn link" data-tc="limits" data-act="unpin" data-v="">Unpin</button></p>';
  }
  // the rows of one pass after the filter and the sort (the pass table keeps its groups unless
  // sorted: then one list, closest margin first)
  function limitsRows(rows) {
    var st = tst('limits'), kinds = LIMIT_KINDS.filter(function (k) { return rows.some(function (r) { return r.kind === k; }); });
    var act = ctrlOn('limits', 'filter_status') ? LIMIT_KINDS.filter(function (k) { return st.filter[k]; }) : [];
    var out = act.length ? rows.filter(function (r) { return act.indexOf(r.kind) >= 0; }) : rows.slice();
    if (st.sort === 'share' && ctrlOn('limits', 'sort')) { out = sortBy(out, rowShare); }
    return out;
  }
  function limitsSorted() { return tst('limits').sort === 'share' && ctrlOn('limits', 'sort'); }
  function limitsFiltered() { var st = tst('limits'); return ctrlOn('limits', 'filter_status') && LIMIT_KINDS.some(function (k) { return st.filter[k]; }); }

  // the whole route: checks as rows, passes as columns (route_matrix, package 8); each cell the
  // status mark and the margin bar of that pass's row (its words and tooltip are the row's)
  function routeRows(v) {
    var rm = v.route_matrix, by = rowsByPass(v), titles = {};
    v.passes.forEach(function (p) { p.groups.forEach(function (g) { titles[g.id] = g.title; }); });
    return rm.rows.map(function (r, i) {
      var cells = rm.columns.map(function (c, j) {
        var cell = (rm.cells[i] || [])[j] || null, row = cell && cell.class_id ? (by[c.pass_id] || {})[cell.class_id] || null : null;
        return {pass_id: c.pass_id, cell: cell, row: row};
      });
      return {id: r.id, name: r.name, group: r.group, gtitle: titles[r.group] || 'Other', cells: cells, order: i};
    });
  }
  function routeKey(r) {
    // the closest margin of a check over the route (on the pinned pass when one is pinned)
    var best = null;
    r.cells.forEach(function (c) {
      if (!c.cell || (S.ix.pass && ctrlOn('limits', 'pin_pass') && c.pass_id !== S.ix.pass)) { return; }
      var x = c.cell, s = isNum(x.share_lo) && isNum(x.share_hi) ? Math.min(x.share_lo, x.share_hi) : isNum(x.share_lo) ? x.share_lo : isNum(x.share_hi) ? x.share_hi : null;
      if (s === null && x.kind === 'outside') { s = -1e9; }
      if (s !== null && (best === null || s < best)) { best = s; }
    });
    return best;
  }
  function routeShown(v) {
    var st = tst('limits'), rows = routeRows(v);
    var act = ctrlOn('limits', 'filter_status') ? LIMIT_KINDS.filter(function (k) { return st.filter[k]; }) : [];
    if (act.length) { rows = rows.filter(function (r) { return r.cells.some(function (c) { return c.cell && act.indexOf(c.cell.kind) >= 0; }); }); }
    if (limitsSorted()) { rows = sortBy(rows, routeKey); }
    return rows;
  }
  function cellWords(c) {
    if (!c.cell) { return 'not checked on this pass'; }
    return c.row ? c.row.tip : (c.cell.text || KIND_SHORT[c.cell.kind] || '');
  }
  function cellInner(c) {
    if (!c.cell) { return '<span class="nw" aria-hidden="true">–</span>'; }
    var k = c.cell.kind, mk = '<span class="cmk k-' + esc(k) + '">' + scMark(k) + '</span>';
    if (c.row && c.row.ends && c.row.ends.length) { return mk + '<span class="nw">two ends</span>'; }
    if (c.row && c.row.bar) { return mk + marginBar(c.row); }
    return mk + '<span class="nw">' + esc(k === 'state' && c.row && c.row.short ? c.row.short.status : KIND_SHORT[k] || '') + '</span>';
  }
  function passHeadWords(p) {
    var n = String(p.pass_name || ''), pre = p.short + ', ';
    return n.indexOf(pre) === 0 ? n.slice(pre.length) : n === p.short ? '' : n;
  }
  function routeTable(v, rows) {
    var key = 'limits', st = tst(key), pinOn = ctrlOn(key, 'pin_pass');
    var cols = v.route_matrix.columns.map(function (c) { return passOfId(v, c.pass_id) || {pass_id: c.pass_id, short: c.pass_id, pass_name: c.pass_id, counts: []}; });
    var h = '<div class="rmatw"><table class="rmat"><caption class="sr">How close each limit is: the checks as rows, the passes as columns</caption><thead><tr>' +
      (ctrlOn(key, 'sort') ? sortTh(key, 'share', 'Check', st, 'ascending', 'c0') : '<th scope="col" class="c0">Check</th>');
    cols.forEach(function (p) {
      var pin = pinOn && S.ix.pass === p.pass_id;
      h += '<th scope="col" class="ph' + (pin ? ' pinned' : '') + '"><button type="button" class="phead" data-tc="' + key + '" data-act="' + (pinOn ? 'pin' : 'selpass') + '" data-v="' + esc(p.pass_id) + '"' + (pinOn ? ' aria-pressed="' + (pin ? 'true' : 'false') + '"' : '') +
        ' aria-label="' + esc((pinOn ? (pin ? 'Unpin ' : 'Pin ') : 'Open ') + p.pass_name + ': ' + countsWords(p.counts || [])) + '"><span class="pt">' + esc(p.short) + (pin ? ' <span class="tag pin">pinned</span>' : '') + '</span><span class="pg">' + esc(passHeadWords(p)) + '</span>' +
        '<span class="pc" aria-hidden="true">' + countsHtml(p.counts || []) + '</span></button></th>';
    });
    h += '</tr></thead><tbody>';
    var lastG = null;
    rows.forEach(function (r) {
      if (!limitsSorted() && r.group !== lastG) { lastG = r.group; h += '<tr class="gh"><th colspan="' + (cols.length + 1) + '" scope="colgroup">' + esc(r.gtitle) + '</th></tr>'; }
      h += '<tr data-row="' + esc(r.id) + '"><th scope="row" class="c0">' + esc(r.name) + '</th>' + r.cells.map(function (c) {
        var p = passOfId(v, c.pass_id), pin = pinOn && S.ix.pass === c.pass_id;
        return '<td class="' + (pin ? 'pinned' : '') + '" data-col="' + esc(c.pass_id) + '"><span class="rcell mark" tabindex="0" data-tip="' + esc((p ? p.short + ': ' : '') + cellWords(c)) + '" aria-label="' + esc((p ? p.pass_name + ': ' : '') + cellWords(c)) + '">' + cellInner(c) + '</span></td>';
      }).join('') + '</tr>';
    });
    if (!rows.length) { h += '<tr><td colspan="' + (cols.length + 1) + '" class="small soft">No check is of the kind chosen.</td></tr>'; }
    // issue 95: the strip break indicators, a group of their own at the end (06k_breaks.js)
    return h + breakTableRows(v, cols) + '</tbody></table></div>' + breakFootHtml(v) + outputRouteHtml(v) + afterMillHtml(v);
  }
  // the phone: one block per check, the passes as a row of marks that open their cell
  function routeBlocks(v, rows) {
    var key = 'limits', st = tst(key), pinOn = ctrlOn(key, 'pin_pass');
    if (!rows.length) { return '<p class="small soft">No check is of the kind chosen.</p>'; }
    return '<ul class="cblocks">' + rows.map(function (r) {
      var open = st.cell && st.cell.split('|')[0] === r.id ? st.cell.split('|')[1] : null;
      var oc = open ? r.cells.filter(function (c) { return c.pass_id === open; })[0] : null;
      return '<li class="cblock" data-row="' + esc(r.id) + '"><p class="cbn">' + esc(r.name) + '</p><div class="cmarks" role="group" aria-label="' + esc(r.name + ', pass by pass') + '">' + r.cells.map(function (c) {
        var p = passOfId(v, c.pass_id), k = c.cell ? c.cell.kind : 'none', pin = pinOn && S.ix.pass === c.pass_id;
        return '<button type="button" class="cmark' + (pin ? ' pinned' : '') + '" data-tc="' + key + '" data-act="cell" data-v="' + esc(r.id + '|' + c.pass_id) + '" aria-expanded="' + (open === c.pass_id ? 'true' : 'false') + '" aria-label="' + esc((p ? p.pass_name : c.pass_id) + ': ' + cellWords(c)) + '">' +
          (c.cell ? '<span class="cmk k-' + esc(k) + '">' + scMark(k) + '</span>' : '<span class="cmk none" aria-hidden="true">–</span>') + '<span class="pl">' + esc(p ? p.short : c.pass_id) + '</span></button>';
      }).join('') + '</div>' + (oc ? '<div class="cdet">' + (oc.row ? '<ul class="srows">' + rowHtml(oc.row) + '</ul>' : '<p class="small">' + chip(oc.cell ? oc.cell.kind : 'not_assessed', '') + esc(cellWords(oc)) + '</p>') + '</div>' : '') + '</li>';
    }).join('') + '</ul>' + breakBlocks(v) + outputRouteHtml(v) + afterMillHtml(v);
  }
  function routePart(v, routeOnly) {
    var rows = routeShown(v), st = tst('limits');
    var h = narrowView() ? routeBlocks(v, rows) : routeTable(v, rows);
    if (!routeOnly) { return h; }
    // the whole route only: a click on a column head opens that pass's rows under the matrix
    var sel = st.open ? v.passes.filter(function (p) { return p.label === st.open; })[0] : null;
    if (sel) {
      h += '<details class="more routepass" open data-routepass="1"><summary>' + esc(sel.pass_name) + ': its rows</summary>' + passBodyHtml(v, sel) + '</details>';
    } else if (!narrowView()) { h += '<p class="small soft noprint">Select a pass at the head of a column to see its rows here.</p>'; }
    if (v.route_rows.length) {
      var rr = limitsRows(v.route_rows);
      h += '<h4 class="grp">The route and the final gauge</h4>' + (rr.length ? '<ul class="srows">' + rr.map(function (r) { return rowHtml(r); }).join('') + '</ul>' : '<p class="small soft">No row of this kind.</p>');
    }
    return h;
  }
  // T1 copy: the rows shown, pass by pass, in words; CSV: the same rows with their numbers
  function limitsAllRows(v) {
    var out = [];
    v.passes.forEach(function (p) {
      var rs = []; p.groups.forEach(function (g) { rs = rs.concat(g.rows); });
      limitsRows(rs).forEach(function (r) { out.push({pass: p.short, r: r}); });
    });
    limitsRows(v.route_rows).forEach(function (r) { out.push({pass: 'route', r: r}); });
    return out;
  }
  function limitsCopy(v, el) {
    var lines = [], last = null;
    limitsAllRows(v).forEach(function (x) {
      if (x.pass !== last) { last = x.pass; lines.push(x.pass === 'route' ? 'The route and the final gauge' : (passOfId(v, x.r.pass_id) || {pass_name: x.pass}).pass_name); }
      var r = x.r;
      lines.push('- ' + r.name + ': ' + r.status_words + (r.value ? '; ' + r.value + ' against ' + r.limit : r.limit ? '; limit ' + r.limit : '') + (r.margin ? '; ' + r.margin : ''));
    });
    copyText(lines.join('\n') + '\n', el, 'the rows of the table');
  }
  var LIMITS_CSV_HEAD = ['Pass', 'Check', 'Status', 'Value', 'Value (SI)', 'Value, second estimate (SI)', 'Value unit (SI)',
    'Limit', 'Limit (SI)', 'Limit, upper (SI)', 'Limit unit (SI)', 'Margin', 'Margin (SI)', 'Margin, second estimate (SI)', 'Margin unit (SI)',
    'Share of the limit, low (fraction)', 'Share of the limit, high (fraction)'];
  function pairOf(n, one, two) {
    var r = n[two];
    return Array.isArray(r) && r.length === 2 ? [r[0], r[1]] : [isNum(n[one]) ? n[one] : null, null];
  }
  function limitsCsv(v, el) {
    var rows = limitsAllRows(v).map(function (x) {
      var r = x.r, n = r.num || {}, val = pairOf(n, 'value', 'value_range'), lim = pairOf(n, 'limit', 'limit_range'), mg = pairOf(n, 'margin', 'margin_range');
      return [x.pass === 'route' ? 'route' : r.pass_id || x.pass, r.name, r.status_words, r.value || '', val[0], val[1], n.unit || '',
        r.limit || '', lim[0], lim[1], n.limit_unit || '', r.margin || '', mg[0], mg[1], n.margin_unit || '',
        isNum(n.share_lo) ? n.share_lo : null, isNum(n.share_hi) ? n.share_hi : null];
    });
    csvSave('limits', 'set-up-limits', LIMITS_CSV_HEAD, rows, el);
  }
  function limitsSay(v) {
    var st = tst('limits'), n = limitsAllRows(v).length;
    return n + ' rows shown' + (limitsSorted() ? ', closest margin first' : '') + '.' + (S.ix.pass && ctrlOn('limits', 'pin_pass') ? ' Pinned: ' + ((passOfId(v, S.ix.pass) || {}).pass_name || S.ix.pass) + '.' : '');
  }
  // a pass tab chosen (a click or the arrow keys, or a pass named above the card): its tab
  // opens, and the pass is pinned (its column of the whole route is marked)
  function pickPassTab(label) {
    S.setupPass = label;
    var v = S.summary && S.summary.setup_view;
    if (!v || !v.passes || !ctrlOn('limits', 'pin_pass')) { return; }
    var id = passIdOf(v, label);
    if (id && S.ix.pass !== id) { S.ix.pass = id; announce('Pass ' + ((passOfId(v, id) || {}).short || id) + ' pinned.'); ixPassChanged(); }
  }
  // the pinned pass: set by a column head of the whole route or by a pass tab; the tab of that
  // pass opens; announced; "Unpin" or Escape clears it
  function pinPass(v, id, toggle) {
    var p = passOfId(v, id);
    if (!p) { return; }
    S.setupPass = p.label;
    if (ctrlOn('limits', 'pin_pass')) {
      S.ix.pass = toggle && S.ix.pass === id ? null : id;
      announce(S.ix.pass ? 'Pass ' + p.short + ' pinned.' : 'No pass pinned.');
      ixPassChanged();
    }
  }
  function limitsAct(v, act, val, el) {
    var st = tst('limits');
    if (act === 'pin' || act === 'selpass') {
      pinPass(v, val, act === 'pin');
      var p = passOfId(v, val); if (p) { st.open = p.label; }
      tableRedraw('limits', backSel(el)); return true;
    }
    if (act === 'unpin') { S.ix.pass = null; announce('No pass pinned.'); tableRedraw('limits', '.ttools > summary, .vswitch input:checked'); ixPassChanged(); return true; }
    if (act === 'cell') { st.cell = st.cell === val ? null : val; tableRedraw('limits', backSel(el)); return true; }
    if (act === 'ltab') { S.limitsTab = val; tableRedraw('limits', '[data-act="ltab"][data-v="' + val + '"]'); return true; }
    return false;
  }
  // Escape on the card (not inside a chart's points) unpins the pass
  document.addEventListener('keydown', function (e) {
    var t = e.target;
    if (e.key !== 'Escape' || !S.ix.pass || !t.closest || !t.closest('[data-table="limits"]') || (t.classList && t.classList.contains('cg-i'))) { return; }
    var v = S.summary && S.summary.setup_view;
    if (!v) { return; }
    S.ix.pass = null; announce('No pass pinned.');
    tableRedraw('limits', backSel(t.closest('[data-tc]')) || '.ttools > summary');
    ixPassChanged();
    e.preventDefault(); e.stopPropagation();
  }, true);
  // the two tabs of "Both" on a phone: the whole route first, then pass by pass
  function limitsTabs() {
    var cur = S.limitsTab === 'pass' ? 'pass' : 'route';
    return '<div class="vtabs" role="tablist" aria-label="How close each limit is">' + [['route', 'The whole route'], ['pass', 'Pass by pass']].map(function (x, i) {
      var on = x[0] === cur;
      return '<button type="button" role="tab" class="vtab' + (on ? ' on' : '') + '" id="vtab-' + x[0] + '" aria-controls="vpanel" aria-selected="' + (on ? 'true' : 'false') + '" tabindex="' + (on ? '0' : '-1') + '" data-tc="limits" data-act="ltab" data-v="' + x[0] + '">' + esc(x[1]) + '</button>';
    }).join('') + '</div>';
  }
  document.addEventListener('keydown', function (e) {
    var t = e.target;
    if (!(t.classList && t.classList.contains('vtab'))) { return; }
    if (['ArrowRight', 'ArrowLeft', 'Home', 'End'].indexOf(e.key) < 0) { return; }
    e.preventDefault();
    var next = t.getAttribute('data-v') === 'route' ? 'pass' : 'route';
    if (e.key === 'Home') { next = 'route'; } else if (e.key === 'End') { next = 'pass'; }
    S.limitsTab = next; tableRedraw('limits', '[data-act="ltab"][data-v="' + next + '"]');
  });

  // ------------------------------------------------------------------ T2: can the mill do these passes?
  // the limits grid (hand-drawn, O25) with its table controls: passes sorted by their worst
  // share, "outside only", the limits (columns) on and off, CSV
  function gridKey() { return 'limits_grid'; }
  function gridView(c) {
    var key = gridKey(), st = tst(key);
    var cols = c.columns.map(function (col, j) { return {col: col, j: j}; }).filter(function (x) { return !(ctrlOn(key, 'columns') && st.hide[x.col.id]); });
    var rows = c.rows.slice();
    if (ctrlOn(key, 'filter_status') && st.filter.outside) { rows = rows.filter(function (r) { return r.cells.some(function (x) { return x['class'] === 'outside'; }); }); }
    if (ctrlOn(key, 'sort') && st.sort === 'worst') { rows = sortBy(rows, function (r) { return r.worst_share; }); }
    var spec = {};
    Object.keys(c).forEach(function (k) { spec[k] = c[k]; });
    spec.columns = cols.map(function (x) { return x.col; });
    spec.rows = rows.map(function (r) { var o = {}; Object.keys(r).forEach(function (k) { o[k] = r[k]; }); o.cells = cols.map(function (x) { return r.cells[x.j]; }); return o; });
    return spec;
  }
  function gridBlock(c) {
    var key = gridKey(), st = tst(key), g = [];
    var typed = c.rows.some(function (r) { return r.worst_share !== undefined; });
    if (typed && ctrlOn(key, 'sort')) { g.push(tgroup('Order', tchip(key, 'sort', 'worst', st.sort === 'worst', 'Worst margin first'))); }
    var nOut = c.rows.filter(function (r) { return r.cells.some(function (x) { return x['class'] === 'outside'; }); }).length;
    if (ctrlOn(key, 'filter_status') && nOut && nOut < c.rows.length) { g.push(tgroup('Show only', tchip(key, 'filter', 'outside', !!st.filter.outside, scMark('outside') + 'passes with a value outside <span class="n">' + nOut + '</span>'))); }
    if (ctrlOn(key, 'columns') && c.columns.length > 1) {
      g.push(tgroup('Limits shown', c.columns.map(function (col) {
        return '<label class="tcheck"><input type="checkbox" data-tc="' + key + '" data-act="col" data-v="' + esc(col.id) + '"' + (st.hide[col.id] ? '' : ' checked') + '>' + esc(col.short) + '</label>';
      }).join('')));
    }
    if (typed && ctrlOn(key, 'csv')) { g.push(tgroup('Take the rows', tbtn(key, 'csv', 'Download CSV'))); }
    var spec = gridView(c), bits = [];
    if (ctrlOn(key, 'filter_status') && st.filter.outside && nOut < c.rows.length) { bits.push(shownWords(spec.rows.length, c.rows.length, 'passes') || 'Passes with a value outside'); }
    if (ctrlOn(key, 'sort') && st.sort === 'worst' && typed) { bits.push('worst margin first'); }
    var hidden = c.columns.length - spec.columns.length;
    if (hidden && ctrlOn(key, 'columns')) { bits.push(hidden + ' limit' + (hidden > 1 ? 's' : '') + ' hidden'); }
    var ck = CUR_KEY;                     // the card's width key (the grid is drawn at its width)
    TBL[key] = {draw: function () { var keep = CUR_KEY; CUR_KEY = ck; try { return gridBlock(c); } finally { CUR_KEY = keep; } }, csv: function (el) { gridCsv(c, el); },
      say: function () { var sp = gridView(c); return sp.rows.length + ' passes and ' + sp.columns.length + ' limits shown.'; }};
    return '<div class="tblock" data-table="' + key + '">' + toolsHtml(key, g) + activeLine(key, bits) +
      (spec.columns.length && spec.rows.length ? chartSvg(spec) : '<p class="small soft">No pass or limit left to show.</p>') + '</div>';
  }
  document.addEventListener('change', function (e) {
    var t = e.target;
    if (t.tagName !== 'INPUT' || t.type !== 'checkbox' || !t.getAttribute('data-tc')) { return; }
    tableAct(t.getAttribute('data-tc'), t.getAttribute('data-act'), t.getAttribute('data-v'), t);
  });
  var GRID_WORDS = {within: 'within', close: 'close', outside: 'outside', not_checked: 'not checked', none: 'not formed'};
  function gridCsv(c, el) {
    var spec = gridView(c), head = ['Pass', 'Worst share of the limits (fraction)'];
    spec.columns.forEach(function (col) { head.push(col.label + ': status', col.label + ': share of the limit (fraction)'); });
    var rows = spec.rows.map(function (r) {
      var line = [r.pass_id || r.label, isNum(r.worst_share) ? r.worst_share : null];
      r.cells.forEach(function (x) { line.push(GRID_WORDS[x['class']] || x['class'], isNum(x.share) ? x.share : null); });
      return line;
    });
    csvSave(gridKey(), 'mill-limits', head, rows, el);
  }

  // ------------------------------------------------------------------ T4: the tables of "Along the coil"
  // filter by friction end (the rows carry it), a fixed header, CSV of the rows shown; each row
  // names its point for the charts (data-point, package 10)
  function acTableBlock(t) {
    var base = 'along_tables', key = base + ':' + t.id, st = tst(key);
    ecRegisterRows(t);                    // package 10: its rows and its chart's points mark each other
    var typed = Array.isArray(t.items) && t.items.length === t.rows.length && Array.isArray(t.columns);
    var ends = [];
    if (typed) { t.items.forEach(function (it) { if (it.end && ends.indexOf(it.end) < 0) { ends.push(it.end); } }); }
    var endCol = typed ? t.columns.map(function (c) { return c.id; }).indexOf('end') : -1;
    var words = {};
    if (typed && endCol >= 0) { t.items.forEach(function (it, i) { if (it.end) { words[it.end] = t.rows[i][endCol]; } }); }
    var useEnd = ctrlOn(base, 'end_switch') && ends.length > 1 && ends.indexOf(st.end) >= 0 ? st.end : null;
    var idx = t.rows.map(function (r, i) { return i; }).filter(function (i) { return !useEnd || t.items[i].end === useEnd; });
    var g = [];
    if (ctrlOn(base, 'end_switch') && ends.length > 1) {
      g.push(tgroup('Friction end', tchip(key, 'end', '', !useEnd, 'Both') + ends.map(function (e) { return tchip(key, 'end', e, useEnd === e, esc(words[e] || e)); }).join('')));
    }
    if (typed && ctrlOn(base, 'csv')) { g.push(tgroup('Take the rows', tbtn(key, 'csv', 'Download CSV'))); }
    TBL[key] = {draw: function () { return acTableBlock(t); }, csv: function (el) { acCsv(t, idx, el); },
      say: function () { return idx.length + ' of ' + t.rows.length + ' rows shown.'; }};
    var html = '<div class="actabw"><table class="actab"><thead><tr>' + t.head.map(function (x) { return '<th scope="col">' + esc(x) + '</th>'; }).join('') + '</tr></thead><tbody>' +
      idx.map(function (i) {
        var r = t.rows[i], it = typed ? t.items[i] : null;
        return '<tr' + (it ? ' data-point="' + esc(t.id + ':' + it.id) + '"' : '') + '>' + r.map(function (c, j) { return '<td data-label="' + esc(t.head[j]) + '">' + esc(c) + '</td>'; }).join('') + '</tr>';
      }).join('') + '</tbody></table></div>';
    if (!g.length) { return html; }
    return '<div class="tblock" data-table="' + esc(key) + '">' + toolsHtml(key, g) + activeLine(key, [useEnd ? 'Showing the rows of one friction end: ' + (words[useEnd] || useEnd) : '']) + html + '</div>';
  }
  function acCsv(t, idx, el) {
    var head = [];
    t.columns.forEach(function (c, j) { head.push(t.head[j]); if (c.unit) { head.push(t.head[j] + ' (SI)', t.head[j] + ': unit (SI)'); } });
    var rows = idx.map(function (i) {
      var line = [];
      t.columns.forEach(function (c, j) {
        var cell = t.items[i].cells[j];
        line.push(t.rows[i][j]);
        if (c.unit) { line.push(cell && isNum(cell.value) ? cell.value : null, cell ? cell.unit : ''); }
      });
      return line;
    });
    csvSave('along_tables:' + t.id, t.id, head, rows, el);
  }
  // SPEC30 package 11: the same CSV for a typed table of another key (T12)
  function acCsvAs(t, idx, el, key) {
    var head = [];
    t.columns.forEach(function (c, j) { head.push(t.head[j]); if (c.unit) { head.push(t.head[j] + ' (SI)', t.head[j] + ': unit (SI)'); } });
    csvSave(key, t.id, head, idx.map(function (i) {
      var line = [];
      t.columns.forEach(function (c, j) { var cell = t.items[i].cells[j]; line.push(t.rows[i][j]); if (c.unit) { line.push(cell && isNum(cell.value) ? cell.value : null, cell ? cell.unit : ''); } });
      return line;
    }), el);
  }

  // ------------------------------------------------------------------ T7: the proposed passes, what binds
  function bindsBlock(t) {
    var key = 'proposed_passes', st = tst(key);
    var typed = Array.isArray(t.items) && t.items.length === t.rows.length;
    if (!typed || !(ctrlOn(key, 'sort') || ctrlOn(key, 'csv'))) { return acTable(t); }
    var idx = t.rows.map(function (r, i) { return i; });
    if (ctrlOn(key, 'sort') && st.sort === 'gauge') { idx = sortBy(idx, function (i) { return t.items[i].exit_thickness_m; }); }
    if (ctrlOn(key, 'sort') && st.sort === 'reduction') { idx = sortBy(idx, function (i) { return t.items[i].reduction; }, true); }
    var natural = {gauge: 'ascending', reduction: 'descending'}, sortCol = {1: 'gauge', 2: 'reduction'};
    var g = [];
    // on a phone the column heads are hidden (one block per row): the same sort as chips
    if (ctrlOn(key, 'sort')) { g.push('<div class="tnarrow">' + tgroup('Order', tchip(key, 'sort', 'gauge', st.sort === 'gauge', 'Thinnest exit gauge first') + tchip(key, 'sort', 'reduction', st.sort === 'reduction', 'Largest reduction first')) + '</div>'); }
    if (ctrlOn(key, 'csv')) { g.push(tgroup('Take the rows', tbtn(key, 'csv', 'Download CSV'))); }
    TBL[key] = {draw: function () { return bindsBlock(t); }, csv: function (el) { bindsCsv(t, idx, el); },
      say: function () { return st.sort === 'gauge' ? 'Thinnest exit gauge first.' : st.sort === 'reduction' ? 'Largest reduction first.' : 'In the order of the passes.'; }};
    var head = t.head.map(function (x, j) { return ctrlOn(key, 'sort') && sortCol[j] ? sortTh(key, sortCol[j], x, st, natural[sortCol[j]]) : '<th scope="col">' + esc(x) + '</th>'; }).join('');
    return '<div class="tblock" data-table="' + key + '">' + toolsHtml(key, g) + activeLine(key, [st.sort === 'gauge' ? 'Thinnest exit gauge first' : st.sort === 'reduction' ? 'Largest reduction first' : '']) +
      '<div class="actabw"><table class="actab"><thead><tr>' + head + '</tr></thead><tbody>' + idx.map(function (i) {
        return '<tr data-point="' + esc((t.id || 'binds') + ':' + t.items[i].id) + '" data-pass-id="' + esc(t.items[i].pass_id || '') + '"' + (S.ix.pass && S.ix.pass === t.items[i].pass_id ? ' class="pinned"' : '') + '>' + t.rows[i].map(function (c, j) { return '<td data-label="' + esc(t.head[j]) + '">' + esc(c) + '</td>'; }).join('') + '</tr>';
      }).join('') + '</tbody></table></div></div>';
  }
  function bindsCsv(t, idx, el) {
    var head = t.head.concat(['Pass id', 'Entry gauge (m)', 'Exit gauge (m)', 'Reduction (fraction)', 'Largest reduction allowed (fraction)']);
    var rows = idx.map(function (i) {
      var it = t.items[i];
      return t.rows[i].concat([it.pass_id || '', isNum(it.entry_thickness_m) ? it.entry_thickness_m : null, isNum(it.exit_thickness_m) ? it.exit_thickness_m : null,
        isNum(it.reduction) ? it.reduction : null, isNum(it.reduction_limit) ? it.reduction_limit : null]);
    });
    csvSave('proposed_passes', 'proposed-passes', head, rows, el);
  }

  // ------------------------------------------------------------------ T3: the recipe, state by state
  function rcFrictionShorts(v) { return (v.friction_ends || []).map(function (e) { return e.end; }); }
  // a cell as the switch shows it: the first line (today, with "+N"), or the line of one friction end
  function rcLinesFor(c, end, shorts) {
    if (!end || !c.lines || c.lines.length < 2) { return null; }
    var hits = c.lines.filter(function (l) { return l.end === end; });
    var others = c.lines.filter(function (l) { return shorts.indexOf(l.end) >= 0; });
    return others.length ? hits : null;
  }
  function rcDiffers(c) {
    if (!c || !isNum(c.plant_value) || !c.values || !c.values.length) { return false; }
    return !c.values.some(function (x) { return isNum(x.value) ? x.value === c.plant_value : Array.isArray(x.range) && x.range[0] <= c.plant_value && c.plant_value <= x.range[1]; });
  }
  function rcOutside(c) { return !!c && (c.plant || []).some(function (q) { return q.kind === 'outside'; }); }
  var RC_FILTERS = [['differs', 'Mine differs'], ['outside', 'Outside the window'], ['no_model', 'No model']];
  function rcCellsOf(v, r) { return r.every_state ? [r.every_state] : v.columns.map(function (c) { return r.cells[c.id]; }).filter(Boolean); }
  function rcRowHit(v, r, f) {
    return rcCellsOf(v, r).some(function (c) { return f === 'differs' ? rcDiffers(c) : f === 'outside' ? rcOutside(c) : c.kind === 'no_model'; });
  }
  function rcState(v) {
    var key = 'recipe_states', st = tst(key), counts = {};
    RC_FILTERS.forEach(function (f) { counts[f[0]] = v.rows.filter(function (r) { return rcRowHit(v, r, f[0]); }).length; });
    var offered = RC_FILTERS.map(function (f) { return f[0]; }).filter(function (k) { return counts[k]; });
    var act = ctrlOn(key, 'filter_status') ? activeOf(st, offered) : [];
    var rows = act.length ? v.rows.filter(function (r) { return act.some(function (f) { return rcRowHit(v, r, f); }); }) : v.rows;
    var shorts = rcFrictionShorts(v), end = ctrlOn(key, 'end_switch') && shorts.indexOf(st.end) >= 0 ? st.end : null;
    var pin = ctrlOn(key, 'pin_state') && v.columns.some(function (c) { return c.id === st.pin; }) ? st.pin : null;
    return {key: key, st: st, counts: counts, offered: offered, act: act, rows: rows, end: end, shorts: shorts, pin: pin};
  }
  function rcTools(v, s) {
    var key = s.key, g = [];
    if (ctrlOn(key, 'filter_status') && s.offered.length) {
      g.push(tgroup('Show only rows where', RC_FILTERS.filter(function (f) { return s.counts[f[0]]; }).map(function (f) { return tchip(key, 'filter', f[0], !!s.st.filter[f[0]], esc(f[1]) + ' <span class="n">' + s.counts[f[0]] + '</span>'); }).join('')));
    }
    if (ctrlOn(key, 'end_switch') && s.shorts.length > 1) {
      g.push(tgroup('Friction end', tchip(key, 'end', '', !s.end, 'The first, with the others in the tooltip') + (v.friction_ends || []).map(function (e) { return tchip(key, 'end', e.end, s.end === e.end, esc(e.words), ' title="' + esc(e.words) + '"'); }).join('')));
    }
    if (ctrlOn(key, 'pin_state')) { g.push('<p class="small soft tnote">Pin a state: select its name.</p>'); }
    if (ctrlOn(key, 'copy')) { g.push(tgroup('Take the values', tbtn(key, 'copy', s.pin ? 'Copy the pinned state' : 'Copy for the recipe sheet'))); }
    var bits = [];
    if (s.act.length) { bits.push('Showing ' + s.rows.length + ' of ' + v.rows.length + ' rows (' + s.act.map(function (f) { return RC_FILTERS.filter(function (x) { return x[0] === f; })[0][1].toLowerCase(); }).join(' or ') + ')'); }
    if (s.end) { bits.push('values of the friction end "' + s.end + '"'); }
    return toolsHtml(key, g) + activeLine(key, bits);
  }
  function rcCopy(v, el) {
    var s = rcState(v), cols = s.pin ? v.columns.filter(function (c) { return c.id === s.pin; }) : v.columns;
    var lines = [v.title + ': ' + v.pass_name, ['Setting or value'].concat(cols.map(function (c) { return c.words; })).join('\t')];
    s.rows.forEach(function (r) {
      lines.push([r.name].concat(cols.map(function (c) {
        var cell = r.every_state || r.cells[c.id];
        if (!cell || cell.kind === 'blank' || cell.kind === 'na') { return ''; }
        var ls = rcLinesFor(cell, s.end, s.shorts) || cell.lines;
        return ls.map(function (l) { return (l.end ? l.end + ': ' : '') + l.text; }).join('; ');
      })).join('\t'));
    });
    copyText(lines.join('\n') + '\n', el, s.pin ? 'the pinned state' : 'the recipe, state by state');
  }

  // ------------------------------------------------------------------ T5, T6: what moves it, how far each setting can go
  function windowsState(p) {
    var key = 'windows', st = tst(key);
    var ends = [];
    p.settings.forEach(function (s) { (s.rows || []).forEach(function (r) { if (r.end && ends.indexOf(r.end) < 0) { ends.push(r.end); } }); });
    var inside = function (s) { return (s.rows || []).some(function (r) { return r.directions.some(function (d) { return d.num && (d.num.kind === 'end' || d.num.kind === 'bracket'); }); }); };
    var nIn = p.settings.filter(inside).length;
    var typedRoom = p.settings.some(function (s) { return s.num && isNum(s.num.room_share); });
    var list = p.settings.slice();
    if (ctrlOn(key, 'filter_status') && st.filter.inside && nIn) { list = list.filter(inside); }
    if (ctrlOn(key, 'sort') && st.sort === 'room' && typedRoom) { list = sortBy(list, function (s) { return s.num ? s.num.room_share : null; }); }
    var end = ctrlOn(key, 'end_switch') && ends.length > 1 && ends.indexOf(st.end) >= 0 ? st.end : null;
    return {key: key, st: st, ends: ends, nIn: nIn, typedRoom: typedRoom, list: list, end: end};
  }
  function windowsTools(sv, p, w) {
    var key = w.key, st = w.st, g = [];
    if (ctrlOn(key, 'sort') && w.typedRoom) { g.push(tgroup('Order', tchip(key, 'sort', 'room', st.sort === 'room', 'Least room first'))); }
    if (ctrlOn(key, 'filter_status') && w.nIn && w.nIn < p.settings.length) { g.push(tgroup('Show only', tchip(key, 'filter', 'inside', !!st.filter.inside, 'settings whose window ends inside the range <span class="n">' + w.nIn + '</span>'))); }
    if (ctrlOn(key, 'end_switch') && w.ends.length > 1) {
      g.push(tgroup('Friction end', tchip(key, 'end', '', !w.end, 'Both') + w.ends.map(function (e) { return tchip(key, 'end', e, w.end === e, esc((sv.end_words || {})[e] || e)); }).join('')));
    }
    var bits = [];
    if (ctrlOn(key, 'filter_status') && st.filter.inside && w.nIn && w.nIn < p.settings.length) { bits.push('Showing ' + w.list.length + ' of ' + p.settings.length + ' settings (a window that ends inside the range)'); }
    if (ctrlOn(key, 'sort') && st.sort === 'room' && w.typedRoom) { bits.push('least room first'); }
    if (w.end) { bits.push('one friction end: ' + ((sv.end_words || {})[w.end] || w.end)); }
    return toolsHtml(key, g) + activeLine(key, bits);
  }
  function movesState(sv) {
    var key = 'moves', st = tst(key), sets = [], names = {};
    sv.moves.forEach(function (g) { g.items.forEach(function (m) { m.moved_by.forEach(function (x) { var id = x.id || x.setting; if (sets.indexOf(id) < 0) { sets.push(id); names[id] = x.setting; } }); }); });
    var pick = ctrlOn(key, 'filter_status') && sets.indexOf(st.filter.setting) >= 0 ? st.filter.setting : null;
    var typed = sv.moves.some(function (g) { return g.items.some(function (m) { return m.moved_by.some(function (x) { return x.num && isNum(x.num.change); }); }); });
    var order = ctrlOn(key, 'sort') && typed && (st.sort === 'more' || st.sort === 'less') ? st.sort : null;
    return {key: key, st: st, sets: sets, names: names, pick: pick, order: order, typed: typed};
  }
  function movesBy(m, s) {
    var list = m.moved_by;
    if (s.pick) { list = list.filter(function (x) { return (x.id || x.setting) === s.pick; }); }
    if (s.order) { list = sortBy(list, function (x) { return x.num ? x.num.change : null; }, s.order === 'more'); }
    return list;
  }
  function movesTools(sv, s) {
    var key = s.key, g = [];
    if (ctrlOn(key, 'sort') && s.typed) {
      g.push(tgroup('Order', tchip(key, 'msort', 'more', s.order === 'more', 'Most room gained first') + tchip(key, 'msort', 'less', s.order === 'less', 'Most room lost first')));
    }
    if (ctrlOn(key, 'filter_status') && s.sets.length > 1) {
      g.push(tgroup('Setting', s.sets.map(function (id) { return tchip(key, 'setting', id, s.pick === id, esc(s.names[id])); }).join('')));
    }
    var bits = [];
    if (s.pick) { bits.push('Showing only ' + s.names[s.pick]); }
    if (s.order) { bits.push(s.order === 'more' ? 'most room gained first' : 'most room lost first'); }
    return toolsHtml(key, g) + activeLine(key, bits);
  }

  // ------------------------------------------------------------------ T9, T10, T11: the cause-finding result
  var STAND_ORDER = ['CONSISTENT_LEADING', 'CONSISTENT', 'WEAKENED', 'NOT_ASSESSABLE', 'CONTRADICTED'];
  function shortlistState(sum, ids) {
    var key = 'shortlist', st = tst(key), by = {};
    sum.causes.forEach(function (c) { by[c.id] = c; });
    var list = ids.filter(function (id) { return by[id]; });
    var stands = STAND_ORDER.filter(function (s) { return list.some(function (id) { return by[id].standing === s; }); });
    var act = ctrlOn(key, 'filter_status') ? activeOf(st, stands) : [];
    if (act.length) { list = list.filter(function (id) { return act.indexOf(by[id].standing) >= 0; }); }
    var typed = list.some(function (id) { return by[id].sort; });
    var srt = ctrlOn(key, 'sort') && typed ? st.sort : null;
    if (srt === 'score') { list = sortBy(list, function (id) { return (by[id].sort || {}).score; }, true); }
    if (srt === 'standing') { list = sortBy(list, function (id) { return (by[id].sort || {}).standing; }); }
    if (srt === 'open') { list = sortBy(list, function (id) { return (by[id].sort || {}).open_questions; }, true); }
    return {key: key, st: st, by: by, ids: list, all: ids.filter(function (id) { return by[id]; }), stands: stands, act: act, srt: srt, typed: typed};
  }
  var SORT_WORDS = {score: 'highest score first', standing: 'best standing first', open: 'most open questions first'};
  function shortlistTools(sum, s) {
    var key = s.key, g = [];
    if (ctrlOn(key, 'sort') && s.typed) {
      g.push(tgroup('Order', [['score', 'Score'], ['standing', 'Standing'], ['open', 'Open questions']].map(function (x) { return tchip(key, 'sort', x[0], s.srt === x[0], x[1]); }).join('')));
    }
    if (ctrlOn(key, 'filter_status') && s.stands.length > 1) {
      g.push(tgroup('Show only', s.stands.map(function (x) {
        var n = s.all.filter(function (id) { return s.by[id].standing === x; }).length;
        return tchip(key, 'filter', x, !!s.st.filter[x], '<span aria-hidden="true">' + SICON[x] + '</span> ' + esc(standingWordsOf(x)) + ' <span class="n">' + n + '</span>');
      }).join('')));
    }
    if (ctrlOn(key, 'copy')) { g.push(tgroup('Take the list', tbtn(key, 'copy', 'Copy as text'))); }
    var bits = [];
    if (s.act.length) { bits.push(shownWords(s.ids.length, s.all.length, 'causes') || 'Showing ' + s.act.map(standingWordsOf).join(' or ')); }
    if (s.srt) { bits.push(SORT_WORDS[s.srt]); }
    return toolsHtml(key, g) + activeLine(key, bits);
  }
  function shortlistCopy(sum, s, el) {
    var lines = ['The shortlist: ' + sum.case_name, 'A shortlist from a screening model that has not been compared with plant data, not a finding.'];
    s.ids.forEach(function (id, i) { var c = s.by[id]; lines.push((i + 1) + '. ' + c.name + (c.also_called ? ' (also called: ' + c.also_called + ')' : '') + ': ' + c.standing_words + ', score ' + c.score + (c.tie_break_words && s.srt !== 'open' ? '. ' + c.tie_break_words : '')); });
    copyText(lines.join('\n') + '\n', el, 'the shortlist');
  }
  function notesState(sum) {
    var key = 'notes', st = tst(key), ns = sum.notes_screen;
    var all = ns ? ns.shown.concat(ns.folded) : [];
    var typed = all.some(function (f) { return f.asks_for_input !== undefined; });
    var ask = ctrlOn(key, 'filter_status') && typed && st.filter.asks;
    var q = ctrlOn(key, 'search') ? st.q : '';
    var on = !!(ask || String(q || '').trim());
    var hits = all.filter(function (f) { return (!ask || f.asks_for_input) && textHit(q, [f.text, f.what_to_do || ''].concat(f.items || [])); });
    return {key: key, st: st, all: all, typed: typed, ask: ask, q: q, on: on, hits: hits, nAsk: all.filter(function (f) { return f.asks_for_input; }).length};
  }
  function notesTools(sum, s) {
    var key = s.key, g = [];
    if (!sum.notes_screen || !s.all.length) { return ''; }
    if (ctrlOn(key, 'search')) { g.push('<div class="tgrp tsearch"><label class="tlab" for="ts-' + key + '">Search the notes</label><input type="search" id="ts-' + key + '" data-tsearch="' + key + '" value="' + esc(s.st.q) + '" autocomplete="off"></div>'); }
    if (ctrlOn(key, 'filter_status') && s.typed && s.nAsk) { g.push(tgroup('Show only', tchip(key, 'filter', 'asks', !!s.st.filter.asks, 'Asks for something <span class="n">' + s.nAsk + '</span>'))); }
    return toolsHtml(key, g);
  }
  function checksState(sum, list) {
    var key = 'next_checks', st = tst(key);
    var nOpen = list.filter(function (x) { return !x.c.answered; }).length, nDone = list.length - nOpen;
    var on = ctrlOn(key, 'filter_status') && nOpen && nDone ? (st.filter.open ? 'open' : st.filter.answered ? 'answered' : null) : null;
    return {key: key, st: st, nOpen: nOpen, nDone: nDone, on: on, list: on ? list.filter(function (x) { return on === 'open' ? !x.c.answered : x.c.answered; }) : list};
  }
  function checksTools(s) {
    var key = s.key;
    if (!ctrlOn(key, 'filter_status') || !s.nOpen || !s.nDone) { return ''; }
    return toolsHtml(key, [tgroup('Show only', tchip(key, 'cfilter', 'open', s.on === 'open', 'Still open <span class="n">' + s.nOpen + '</span>') + tchip(key, 'cfilter', 'answered', s.on === 'answered', 'Answered <span class="n">' + s.nDone + '</span>'))]) +
      activeLine(key, [s.on ? 'Showing the ' + (s.on === 'open' ? 'checks still open' : 'checks answered') : '']);
  }

  // ------------------------------------------------------------------ T8: previous runs
  function runsState() {
    var key = 'runs', st = tst(key);
    var ways = [], stats = [];
    S.runs.forEach(function (r) { var w = r.way_in || 'causes'; if (ways.indexOf(w) < 0) { ways.push(w); } if (stats.indexOf(r.status) < 0) { stats.push(r.status); } });
    var fw = ctrlOn(key, 'filter_status') && ways.indexOf(st.filter.way) >= 0 ? st.filter.way : null;
    var fs = ctrlOn(key, 'filter_status') && stats.indexOf(st.filter.status) >= 0 ? st.filter.status : null;
    var q = ctrlOn(key, 'search') ? st.q : '';
    var list = S.runs.filter(function (r) {
      return (!fw || (r.way_in || 'causes') === fw) && (!fs || r.status === fs) &&
        textHit(q, [r.name || '', r.name_change || '', r.product ? productName(r.product) : '', r.product || '', isNum(r.exit_thickness_m) ? gauge(r.exit_thickness_m) : '']);
    });
    var cmp = ctrlOn(key, 'compare_two');
    // issue 95 (rank 2): a run of another kind of fault has no band shortlist to compare
    var pickable = function (r) { return r.status === 'done' && (r.way_in || 'causes') === 'causes' && !r.fault_kind; };
    st.picked = st.picked.filter(function (id) { return S.runs.some(function (r) { return r.id === id && pickable(r); }); });
    return {key: key, st: st, ways: ways, stats: stats, fw: fw, fs: fs, q: q, list: list, cmp: cmp, pickable: pickable,
      on: !!(fw || fs || String(q || '').trim())};
  }
  var WAY_WORDS = {causes: 'Cause finding', setup: 'Set-up check'};
  var STATUS_RUN_WORDS = {queued: 'waiting', running: 'running', done: 'done', failed: 'failed', cancelled: 'cancelled', interrupted: 'interrupted'};
  function runsTools(s) {
    var key = s.key, g = [];
    if (!S.runs.length) { return ''; }
    if (ctrlOn(key, 'search')) { g.push('<div class="tgrp tsearch"><label class="tlab" for="ts-runs">Search name, product or gauge</label><input type="search" id="ts-runs" data-tsearch="runs" value="' + esc(s.st.q) + '" autocomplete="off"></div>'); }
    if (ctrlOn(key, 'filter_status') && s.ways.length > 1) { g.push(tgroup('Way in', tchip(key, 'way', '', !s.fw, 'All') + s.ways.map(function (w) { return tchip(key, 'way', w, s.fw === w, esc(WAY_WORDS[w] || w)); }).join(''))); }
    if (ctrlOn(key, 'filter_status') && s.stats.length > 1) { g.push(tgroup('Status', tchip(key, 'rstatus', '', !s.fs, 'All') + s.stats.map(function (x) { return tchip(key, 'rstatus', x, s.fs === x, esc(STATUS_RUN_WORDS[x] || x)); }).join(''))); }
    if (s.cmp && S.runs.filter(s.pickable).length > 1) { g.push(tgroup('Compare', tchip(key, 'comparing', '1', !!s.st.comparing, 'Compare two runs'))); }
    return toolsHtml(key, g);
  }
  function runsBodyTop(s) {
    var bits = [];
    if (s.on) { bits.push('Showing ' + s.list.length + ' of ' + S.runs.length + ' runs'); }
    var h = activeLine(s.key, bits);
    if (s.cmp && s.st.comparing) {
      var two = s.st.picked.length === 2;
      h += '<p class="cmpbar">' + (two ? 'Two runs selected.' : 'Select two finished runs that look for a cause (' + s.st.picked.length + ' of 2).') +
        ' <button type="button" class="btn small primary" data-tc="runs" data-act="compare" data-v=""' + (two ? '' : ' disabled') + '>Compare the two</button></p>';
    }
    return h;
  }
  // the comparison of two runs: the app's own words (band_plain.compare_summaries), in a dialog
  function runsCompare(s, el) {
    if (s.st.picked.length !== 2) { return; }
    var ids = s.st.picked.slice();
    el.disabled = true;
    api('POST', '/api/compare', {runs: ids}).then(function (r) {
      el.disabled = false;
      if (r.status !== 200) { alertBox((r.data.error || {}).text || 'The two runs could not be compared.'); return; }
      showCompare(r.data, el);
    }).catch(pageFailed);
  }
  function runById(id) { return S.runs.filter(function (r) { return r.id === id; })[0] || {name: id}; }
  function showCompare(d, back) {
    var dlg = document.createElement('dialog'), c = d.comparison, a = runById(d.runs[0]), b = runById(d.runs[1]);
    dlg.className = 'ask cmpdlg'; dlg.setAttribute('aria-labelledby', 'cmp-h');
    dlg.innerHTML = '<h2 id="cmp-h">Two runs compared</h2><p class="small">From <b>' + esc(a.name) + '</b> (' + esc(whenWords(a.created)) + ') to <b>' + esc(b.name) + '</b> (' + esc(whenWords(b.created)) + ').</p>' +
      (d.version_note ? '<p class="banner">' + esc(d.version_note) + '</p>' : '') +
      (c.line ? '<p><strong>' + esc(c.line) + '</strong></p>' : '') +
      (c.changes.length ? '<ul class="small">' + c.changes.map(function (x) {
        return '<li><strong>' + esc(x.name) + '</strong>: ' + (x.standing_before !== x.standing_after ? esc(standingWordsOf(x.standing_before)) + ', now <strong>' + esc(standingWordsOf(x.standing_after)) + '</strong>, ' : esc(standingWordsOf(x.standing_after)) + ', ') +
          'score from ' + esc(x.score_before) + ' to ' + esc(x.score_after) + ', place from ' + esc(x.rank_before) + ' to ' + esc(x.rank_after) + '</li>';
      }).join('') + '</ul>' : '<p>No cause changed its standing, place or score.</p>') +
      (c.trust ? '<p>' + esc(c.trust.replace(/\bLOW\b/g, 'low').replace(/\bMODERATE\b/g, 'moderate').replace(/\bFAIR\b/g, 'fair')) + '</p>' : '') +
      '<p class="small soft">This compares two screening results; it is not a finding. The two runs may differ in more than one answer.</p>' +
      '<div class="askbtns"><button type="button" class="btn" data-open-run="' + esc(d.runs[0]) + '">Open the older</button><button type="button" class="btn" data-open-run="' + esc(d.runs[1]) + '">Open the newer</button><button type="button" class="btn primary" data-cmp-close="1">Close</button></div>';
    document.body.appendChild(dlg);
    function close() { if (dlg.open) { dlg.close(); } dlg.remove(); if (back && back.isConnected) { back.focus({preventScroll: true}); } }
    dlg.addEventListener('cancel', function (e) { e.preventDefault(); e.stopPropagation(); close(); });
    dlg.addEventListener('keydown', function (e) { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); close(); } });
    dlg.addEventListener('click', function (e) { if (e.target.closest('[data-cmp-close]')) { close(); } else if (e.target.closest('[data-open-run]')) { if (dlg.open) { dlg.close(); } dlg.remove(); } });
    if (dlg.showModal) { dlg.showModal(); } else { dlg.setAttribute('open', ''); }
    var f = dlg.querySelector('[data-cmp-close]'); if (f) { f.focus(); }
    announce('Two runs compared.');
  }
