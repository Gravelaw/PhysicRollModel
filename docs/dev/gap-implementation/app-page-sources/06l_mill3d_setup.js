  // ------------------------------------------------------------------ the 3D view: a set-up result (issue 97, package 2)
  // The card "On the mill" of "Check a set-up": every part has the colour of the closest limit
  // among its rows on the pass chosen (band_plain.MILL_ROW_PLACES says which rows are a part's,
  // MILL_ROW_KINDS which kind is the worst), in the colours and with the marks of the table. The
  // pass chosen in the card is the pass of "Pass by pass" and the other way round; a part lists
  // its rows, each leading to the row in the table, and a row chosen there lights its part. With
  // "Along the coil" in the result its coil is played: a slider, the two coils at their sizes,
  // everything turning in step with the strip, and a marker on the chart of speed against time.
  // Every number shown is one of the result (between the ends of a phase: the straight line of the
  // chart, and the coil radius that the strip length gives). Uses V3 and the drawing of 06k_mill3d.js.
  var M3DS_PLAY_S = 25, M3DS_MIN = 0.1, M3DS_RUN = 2, M3DS_RMAX = 1.6;  // seconds for a coil; the least share of a phase; metres of the drawing a second at the top speed; the largest radius drawn
  function m3dsResult(sum) { return !!sum && sum.way_in === 'setup' && !!sum.setup_view && !!sum.setup_view.available && (sum.setup_view.passes || []).length > 0; }
  function m3dsLive() { return V3.on && V3.mode === 'setup' && V3.slot && app.contains(V3.slot) ? V3.slot : null; }
  function m3dsMark(kind) { return kind ? scMark(kind) : ''; }
  function m3dsRowMark(r) { return V3.on ? ' data-m3ds-row="' + esc(r.id || r.class_id) + '"' : ''; }
  // the pass shown: the one of "Pass by pass"
  function m3dsPass() {
    var v = S.summary.setup_view;
    function by(label) { return v.passes.filter(function (p) { return p.label === label; })[0]; }
    return by(S.setupPass) || by(v.default_pass) || v.passes[v.passes.length - 1];
  }

  // its name on a button: its own code where the table shows one, else its number in the route
  function m3dsName(p) { return p.pass_id && p.short.indexOf(p.pass_id) === 0 ? p.pass_id : String(S.summary.setup_view.passes.map(function (x) { return x.label; }).indexOf(p.label) + 1); }

  // ------------------------------------------------------------------ the rows of a part, the status of a part
  // all rows of a pass: those with a margin as the table shows them, then those the tool cannot
  // say more about (from the whole route; an older summary has none)
  function m3dsRows(p) {
    var v = S.summary.setup_view, out = [], seen = {}, rm = v.route_matrix;
    function put(r) { var id = r.id || r.class_id; if (!seen[id]) { seen[id] = true; out.push({id: id, name: r.name, kind: r.kind, value: r.value, limit: r.limit, margin: r.margin, text: r.text || ''}); } }
    p.groups.forEach(function (g) { g.rows.forEach(put); });
    if (p.is_last) { (v.route_rows || []).forEach(put); }
    if (rm && rm.rows) {
      var k = rm.columns.map(function (c) { return c.pass_id; }).indexOf(p.pass_id);
      rm.rows.forEach(function (r, i) { var c = k >= 0 && rm.cells[i][k]; if (c && !seen[r.id]) { put({id: r.id, name: r.name, kind: c.kind, text: c.text}); } });
    }
    return out;
  }
  function m3dsPlaces(id) { return M.mill_places.rows[id] || [M.mill_places.off.id]; }
  function m3dsRank(kind) { var ks = M.mill_places.row_kinds.map(function (k) { return k.id; }), i = ks.indexOf(kind); return i < 0 ? ks.length : i; }
  // {place: its rows, the worst first}
  function m3dsParts(p) {
    var by = {};
    m3dsRows(p).forEach(function (r) { m3dsPlaces(r.id).forEach(function (pl) { (by[pl] = by[pl] || []).push(r); }); });
    Object.keys(by).forEach(function (pl) { by[pl] = sortBy(by[pl], function (r) { return m3dsRank(r.kind); }, false); });
    return by;
  }
  // a part takes the kind of its worst row; one whose rows all say nothing is not in the answer
  function m3dsStatus(parts) {
    var out = {};
    Object.keys(parts).forEach(function (pl) { var k = parts[pl][0].kind; if (pl !== M.mill_places.off.id && m3dsRank(k) < M.mill_places.row_kinds.length) { out[pl] = k; } });
    return out;
  }
  function m3dsShow() {
    var parts = m3dsParts(m3dsPass()), st = m3dsStatus(parts), subs = {};
    Object.keys(parts).forEach(function (pl) { subs[pl] = KIND_SHORT[st[pl] || 'not_assessed'] + (st[pl] ? ': ' + parts[pl][0].name : ''); });
    return {place: V3.sel && V3.sel !== M.mill_places.off.id ? V3.sel : null, status: st, subs: subs, data: {'data-m3ds-pass': m3dsPass().label,
      'data-m3ds-status': Object.keys(st).sort().map(function (pl) { return pl + ':' + st[pl]; }).join(' '), 'data-m3ds-by': V3.by}};
  }

  // ------------------------------------------------------------------ the coil along its time
  function m3dsRuns() { var a = S.summary.along_coil_view; return a && a.available && !a.failed ? a.passes || [] : []; }
  function m3dsRun() { return m3dsRuns().filter(function (x) { return x.coils; })[0] || null; }
  function m3dsRunOf(label) { return m3dsRuns().filter(function (x) { return x.label === label && x.coils; })[0] || null; }
  // the scale of the slider: each phase has at least a small share, so that the short start and
  // end can be followed; the rest is shared by time. [{ph, u0, u1}], u from 0 to 1
  function m3dsTrack(coils) {
    var ph = coils.phases.filter(function (x) { return x.t1 > x.t0; }), total = 0, left = 1, big = 0;
    ph.forEach(function (x) { total += x.t1 - x.t0; });
    ph.forEach(function (x) { if ((x.t1 - x.t0) / total < M3DS_MIN) { left -= M3DS_MIN; } else { big += x.t1 - x.t0; } });
    var u = 0;
    return ph.map(function (x) {
      var s = (x.t1 - x.t0) / total < M3DS_MIN ? M3DS_MIN : left * (x.t1 - x.t0) / big, o = {ph: x, u0: u, u1: u + s}; u += s; return o;
    });
  }
  // the coil at u: the phase, the time, the exit speed and both radii
  function m3dsAt(coils, u) {
    var tr = m3dsTrack(coils), k = tr.filter(function (x) { return u > x.u1 + 1e-9; }).length, s = tr[Math.min(k, tr.length - 1)], p = s.ph;
    var f = Math.max(0, Math.min(1, (u - s.u0) / (s.u1 - s.u0))), sum = p.v0 + p.v1, len = sum > 0 ? (2 * p.v0 * f + (p.v1 - p.v0) * f * f) / sum : f;
    function rad(a, b) { return Math.sqrt(a * a + (b * b - a * a) * len); }
    return {id: p.id, name: p.name, t: p.t0 + f * (p.t1 - p.t0), v: p.v0 + f * (p.v1 - p.v0), unwind: rad(p.unwind0, p.unwind1), rewind: rad(p.rewind0, p.rewind1)};
  }
  function m3dsU(coils, t) {
    var tr = m3dsTrack(coils), k = tr.filter(function (x) { return t > x.ph.t1; }).length, s = tr[Math.min(k, tr.length - 1)];
    return s.u0 + (s.u1 - s.u0) * Math.max(0, Math.min(1, (t - s.ph.t0) / (s.ph.t1 - s.ph.t0)));
  }
  function m3dsTop(coils) { return Math.max.apply(null, coils.phases.map(function (x) { return Math.max(x.v0, x.v1); })) || 1; }
  // before it is first played the coil stands half way: both coils can be seen
  function m3dsPb() { if (!V3.pb) { V3.pb = {u: 0.5, first: true}; } return V3.pb; }
  function m3dsNow() { var r = m3dsRunOf(m3dsPass().label); return r ? m3dsAt(r.coils, m3dsPb().u) : null; }
  // the model is laid out for the largest coils of the run
  function m3dsDims(d, sum) {
    var r = m3dsRun(); d.coilK = 1;
    if (!r) { return; }
    var c = r.coils, Ru = Math.max.apply(null, c.phases.map(function (x) { return Math.max(x.unwind0, x.unwind1); })), Rr = Math.max.apply(null, c.phases.map(function (x) { return Math.max(x.rewind0, x.rewind1); }));
    d.coilK = Math.min(1, M3DS_RMAX / Math.max(Ru, Rr));
    d.Ru = Ru * d.coilK; d.Rr = Rr * d.coilK; d.cu = (c.unwind_core_m || Ru / 3) * d.coilK; d.cr = (c.rewind_core_m || Rr / 3) * d.coilK;
  }

  // ------------------------------------------------------------------ the words of the card
  function m3dsCard(sum) {
    if (!V3.on || !M.mill_places || !m3dsResult(sum)) { return ''; }
    // another result (or the first one): nothing selected, the coil at rest
    var rid = String(S.run && S.run.id);
    if (V3.mode !== 'setup' || V3.runId !== rid) { V3.runId = rid; V3.sel = null; V3.hover = null; V3.side = 'pass'; V3.pb = null; V3.playing = false; m3dvForget(); }
    return '<section class="card noprint m3dcard" id="onmill"><h2>On the mill</h2>' +
      '<p class="howto">How to read this: each part has the colour of its closest limit on the pass chosen. Select a part to see its rows.</p>' + m3dvalHow() +
      '<div class="m3d m3ds" data-m3d="setup" data-m3d-state="loading" role="group" aria-label="The mill in 3D with the limits of one pass"><div data-m3ds-part="legend">' + m3dsLegend() + '</div>' +
      '<div class="m3d-grid"><div class="m3ds-bar" data-m3ds-part="bar">' + m3dsBar() + '</div>' + m3dStage(false) + '<div class="m3ds-play" data-m3ds-part="play">' + m3dsPlayRow() + '</div>' +
      '<div class="m3d-side" id="m3d-side" data-m3ds-part="side">' + m3dsSide() + '</div></div>' + m3dHonest(m3dWords().limits) + '</div></section>';
  }
  function m3dsBar() {
    var sel = m3dsPass(), w = m3dWords();
    return '<div class="m3ds-set" role="group" aria-label="Pass shown on the mill"><span class="lab2">Pass</span>' + S.summary.setup_view.passes.map(function (p) {
      var st = m3dsStatus(m3dsParts(p)), worst = Object.keys(st).map(function (k) { return st[k]; }).sort(function (a, b) { return m3dsRank(a) - m3dsRank(b); })[0], on = p.label === sel.label;
      return '<button type="button" class="m3d-pl' + (on ? ' cur' : '') + '" data-m3ds-pass="' + esc(p.label) + '" aria-pressed="' + (on ? 'true' : 'false') + '" title="' + esc(p.short + (worst ? ': worst part ' + KIND_SHORT[worst] : '')) + '">' +
        (worst ? '<span class="k-' + worst + ' m3ds-dot">' + scMark(worst) + '</span>' : '') + esc(m3dsName(p)) + '</button>';
    }).join('') + m3dvalRouteButton() + '</div><div class="m3ds-set m3ds-cols" role="group" aria-label="Colours of the parts"><span class="lab2">Colours</span>' + [['limit', w.by_limit], ['part', w.by_part]].map(function (x) {
      return '<button type="button" class="m3d-pl' + (V3.by === x[0] ? ' cur' : '') + '" data-m3ds-by="' + x[0] + '" aria-pressed="' + (V3.by === x[0] ? 'true' : 'false') + '">' + esc(x[1]) + '</button>';
    }).join('') + '</div>' + m3dvBar(S.summary);
  }
  function m3dsLegend() {
    if (V3.by === 'part') { return m3dLegend(false); }
    var w = m3dWords(), mp = M.mill_places;
    function item(token, id, label) { return '<li data-kind="' + id + '"><span class="m3d-sw' + (id === 'depends' ? ' m3d-striped' : '') + '" style="background-color:var(' + token + ')" aria-hidden="true"></span>' + (id === 'selected' || id === mp.neutral.id ? '' : scMark(id)) + esc(label) + '</li>'; }
    return '<details class="m3d-legend" data-m3d-legend="1"' + (V3.legend ? ' open' : '') + '><summary>' + esc(w.legend) + '</summary><ul>' +
      mp.row_kinds.map(function (k) { return item(k.token, k.id, k.label); }).join('') + item(mp.neutral.token, mp.neutral.id, mp.neutral.label) + item('--orange', 'selected', w.legend_selected) + '</ul></details>';
  }
  function m3dsSide() {
    if (V3.side === 'coil' && m3dsNow()) { return m3dsSideCoil(); }
    var p = m3dsPass(), parts = m3dsParts(p);
    return V3.side === 'part' && V3.sel ? m3dsSidePart(p, parts[V3.sel] || []) : m3dvPanel(S.summary) + (m3dvOn(S.summary) === 'values' ? '' : m3dsSidePass(p, parts));
  }
  // the pass: its parts, the worst first; those that say nothing in one line
  function m3dsSidePass(p, parts) {
    var st = m3dsStatus(parts), on = sortBy(Object.keys(st), function (pl) { return m3dsRank(st[pl]); }, false), off = M.mill_places.off;
    function btn(pl, label) { return '<button type="button" class="btn link" data-m3d-place="' + esc(pl) + '">' + esc(label) + '</button>'; }
    var none = Object.keys(parts).filter(function (pl) { return !st[pl] && pl !== off.id; });
    return '<h3>' + esc(p.pass_name) + '</h3><ul class="m3ds-rows">' + on.map(function (pl) {
      return '<li data-m3ds-part-of="' + pl + '" data-kind="' + st[pl] + '">' + chip(st[pl], KIND_SHORT[st[pl]]) + btn(pl, m3dPlace(pl).label) + '<span class="small soft">' + esc(parts[pl][0].name) + '</span></li>';
    }).join('') + '</ul>' + (none.length ? '<p class="small">Not assessed: ' + none.map(function (pl) { return btn(pl, m3dPlace(pl).label); }).join(', ') + '.</p>' : '') +
      (parts[off.id] ? '<p class="small">' + btn(off.id, off.label) + ': ' + parts[off.id].length + ' row' + (parts[off.id].length === 1 ? '' : 's') + '.</p>' : '');
  }
  function m3dsBack() { return '<p class="m3ds-back"><button type="button" class="btn link" data-m3ds-act="back">← All parts of this pass</button></p>'; }
  function m3dsSidePart(p, rows) {
    return m3dsBack() + '<h3>' + esc(m3dPlace(V3.sel).label) + '</h3><p class="small soft">' + esc(p.pass_name) + '</p>' + (rows.length ? '<ul class="m3ds-rows">' + rows.map(function (r) {
      return '<li data-m3ds-of="' + esc(r.id) + '" data-kind="' + esc(r.kind) + '">' + chip(r.kind, KIND_SHORT[r.kind] || r.kind) + '<button type="button" class="btn link" data-m3ds-go="' + esc(r.id) + '">' + esc(r.name) + '</button>' +
        '<span class="small">' + (r.value ? '<b>' + esc(r.value) + '</b> against ' + esc(r.limit) + (r.margin ? '; ' + esc(r.margin) : '') : esc(r.text || r.limit || '')) + '</span></li>';
    }).join('') + '</ul>' : '<p class="small">No row of the check is about this part.</p>');
  }
  function m3dsClock(t) { return t < 100 ? Math.round(t) + ' s' : sig(t / 60, 3) + ' min'; }
  function m3dsDia(r) { return (2 * r).toFixed(2) + ' m'; }
  function m3dsReads(n, end) {
    return [['Time', (n.t < 100 ? m3dsClock(n.t) : m3dsClock(n.t).replace(' min', '')) + ' of ' + m3dsClock(end)], ['Strip speed', sig(n.v, 2) + ' m/s (' + sig(n.v * 60, 2) + ' m/min)'],
      ['Unwind coil', m3dsDia(n.unwind) + ' across'], ['Rewind coil', m3dsDia(n.rewind) + ' across']];
  }
  function m3dsEnd(run) { var ph = run.coils.phases; return ph[ph.length - 1].t1; }
  function m3dsSideCoil() {
    var run = m3dsRunOf(m3dsPass().label), n = m3dsNow(), end = m3dsEnd(run), by = M.mill_places.along_phases;
    var lines = run.lines.filter(function (l) { return !by[l.id] || by[l.id].indexOf(n.id) >= 0; });
    return m3dsBack() + '<h3>' + esc(cap(n.name)) + '</h3><dl class="m3ds-dl">' + m3dsReads(n, end).map(function (x) { return '<dt>' + x[0] + '</dt><dd>' + x[1] + '</dd>'; }).join('') + '</dl>' +
      '<p class="small soft">' + esc(m3dWords().compressed) + '</p><ul class="m3ds-rows">' + lines.map(function (l) { return '<li data-m3ds-line-of="' + esc(l.id) + '" data-kind="' + esc(l.kind) + '">' + chip(l.kind, l.words) + '<button type="button" class="btn link" data-m3ds-line="' + esc(l.id) + '">' + esc(l.title) + '</button></li>'; }).join('') + '</ul>';
  }
  function m3dsSay(n) { return cap(n.name) + ', ' + m3dsClock(n.t); }
  function m3dsPlayRow() {
    var runs = m3dsRuns(), run = m3dsRun(), p = m3dsPass();
    if (!run) { return runs.some(function (x) { return x.coils === undefined; }) ? '<p class="small soft">' + esc(m3dWords().no_coils) + '</p>' : ''; }
    if (!m3dsRunOf(p.label)) {
      return '<p class="small">Along the coil was run for ' + esc(run.short) + ', not for this pass. <button type="button" class="btn link" data-m3ds-pass="' + esc(run.label) + '">Show ' + esc(run.short) + '</button></p>';
    }
    var c = m3dsRunOf(p.label).coils, top = m3dsTop(c), n = m3dsNow(), tr = m3dsTrack(c);
    var pts = tr.map(function (s) { return [[s.u0, s.ph.v0], [s.u1, s.ph.v1]].map(function (a) { return (a[0] * 1000).toFixed(1) + ' ' + (22 - 19 * a[1] / top).toFixed(1); }).join('L'); }).join('L');
    return '<button type="button" class="btn" data-m3d-act="play" aria-pressed="' + (V3.playing ? 'false' : 'true') + '">' + (V3.playing ? 'Pause' : 'Play') + '</button><div class="m3ds-track"><svg viewBox="0 0 1000 24" preserveAspectRatio="none" aria-hidden="true"><path class="a" d="M0 24L' + pts + 'L1000 24z"/><path class="l" d="M' + pts + '"/></svg>' +
      '<input type="range" min="0" max="1000" step="5" id="m3ds-time" data-m3ds-time="1" aria-label="Time along the coil" aria-valuetext="' + esc(m3dsSay(n)) + '" value="' + Math.round(m3dsPb().u * 1000) + '"></div><output class="m3ds-out" for="m3ds-time">' + esc(m3dsSay(n)) + '</output>';
  }

  // ------------------------------------------------------------------ drawing the state
  // a piece of the card, drawn again only when its key (else its words) changed
  function m3dsPut(part, html, key) {
    var el = V3.slot && V3.slot.querySelector('[data-m3ds-part="' + part + '"]');
    key = key || html;
    if (!el || el.m3dsKey === key) { return; }
    var act = document.activeElement, sel = null;
    if (act && el.contains(act)) { ['data-m3ds-pass', 'data-m3ds-by', 'data-m3dv', 'data-m3d-place', 'data-m3ds-line', 'data-m3ds-go', 'data-m3ds-act', 'data-m3dval', 'data-m3dval-route'].forEach(function (a) { if (!sel && act.hasAttribute(a)) { sel = '[' + a + '="' + act.getAttribute(a).replace(/["\\]/g, '\\$&') + '"]'; } }); }
    el.innerHTML = html; el.m3dsKey = key;
    var f = sel && (el.querySelector(sel) || el.querySelector('button'));
    if (f) { f.focus({preventScroll: true}); }
  }
  // the row of the slider stays while its pass does (it may be under the pointer); m3dsTime sets it
  function m3dsPlayKey() { return 'pass ' + m3dsPass().label; }
  // the panel; the coil's: only its numbers change within a phase, so that a link can be clicked
  function m3dsPutSide() {
    var n = V3.side === 'coil' ? m3dsNow() : null;
    m3dsPut('side', m3dsSide(), n ? 'coil ' + n.id : null);
    if (n) {
      var dd = V3.slot.querySelectorAll('.m3ds-dl dd');
      m3dsReads(n, m3dsEnd(m3dsRunOf(m3dsPass().label))).forEach(function (x, i) { if (dd[i].textContent !== x[1]) { dd[i].textContent = x[1]; } });
    }
  }
  // everything the card says, after the pass, the selection or the colours changed
  function m3dsPaint() {
    var slot = m3dsLive();
    if (!slot) { return; }
    m3dShow(slot, m3dsShow());
    m3dsPut('bar', m3dsBar()); m3dsPut('legend', m3dsLegend()); m3dsPut('play', m3dsPlayRow(), m3dsPlayKey()); m3dsPutSide();
    m3dsHere(); m3dsTime(); m3dPlayButton(); m3dColours(); m3dDraw(); m3dPin();
  }
  // the rows of the selected part marked in the table
  function m3dsHere() {
    var sel = V3.sel;
    app.querySelectorAll('#setup-table [data-m3ds-row]').forEach(function (n) { n.classList.toggle('m3ds-here', !!sel && m3dsPlaces(n.getAttribute('data-m3ds-row')).indexOf(sel) >= 0); });
  }
  // the coil at the time of the slider: the model, the slider, the panel, the marker on the chart
  function m3dsTime() {
    var slot = V3.slot, n = m3dsNow(), d = V3.dims, k = d.coilK || 1;
    if (n) { m3dCoils(n.unwind * k, n.rewind * k); } else { m3dCoils(d.Ru, d.Rr); }
    [['phase', n && n.id], ['time', n && n.t.toFixed(1)], ['speed', n && n.v.toFixed(3)], ['unwind', n && n.unwind.toFixed(4)], ['rewind', n && n.rewind.toFixed(4)]].forEach(function (x) {
      if (n) { slot.setAttribute('data-m3ds-' + x[0], x[1]); } else { slot.removeAttribute('data-m3ds-' + x[0]); }
    });
    var s = slot.querySelector('#m3ds-time'), o = slot.querySelector('.m3ds-out');
    if (n && s) {
      var w = m3dsSay(n);
      s.value = String(Math.round(m3dsPb().u * 1000)); s.setAttribute('aria-valuetext', w);
      if (o.textContent !== w) { o.textContent = w; }
    }
    Object.keys(EC.reg).forEach(function (id) { m3dsMarker(EC.reg[id]); });
  }
  function m3dsMounted(slot) {
    slot.querySelector('[data-m3ds-part="play"]').m3dsKey = m3dsPlayKey();      // as the card just drew it
    m3dShow(slot, m3dsShow());
    m3dsHere(); m3dsTime();
  }
  // the table was drawn again: its pass may be another one
  function m3dsTable() {
    if (!m3dsLive()) { return; }
    if (V3.slot.getAttribute('data-m3ds-pass') !== m3dsPass().label) { m3dsOther(); }
    m3dsPaint();
  }
  function m3dsOther() { V3.playing = false; m3dStop(); if (V3.side === 'coil') { V3.side = V3.sel ? 'part' : 'pass'; } }
  function m3dsToPass(label) {
    if (label === m3dsPass().label) { return; }
    m3dsOther(); pickPassTab(label);
    tableRedraw('limits', null);             // draws "Pass by pass" and, through m3dsTable, the card
    m3dsPaint();
  }

  // ------------------------------------------------------------------ playing, seeking
  function m3dsPlay(on) {
    var b = m3dsPb();
    if (!m3dsNow()) { return; }
    if (on && (b.first || b.u >= 1)) { b.u = 0; }
    b.first = false; V3.playing = on;
    if (on) { V3.side = 'coil'; V3.sel = null; }
    m3dsPaint();
    if (on) { m3dLoop(); } else { m3dStop(); }
  }
  // one step of the playing: how far everything moves now, in metres of the drawing a second
  function m3dsStep(dt) {
    var run = m3dsRunOf(m3dsPass().label), b = m3dsPb();
    if (!run) { V3.playing = false; return 0; }
    b.u = Math.min(1, b.u + dt / M3DS_PLAY_S);
    if (b.u >= 1) { V3.playing = false; m3dPlayButton(); }
    m3dsTime();
    // the words follow ten times a second: enough to be read
    var now = performance.now();
    if (V3.side === 'coil' && (!V3.playing || now - (b.said || 0) > 100)) { b.said = now; m3dsPutSide(); }
    return M3DS_RUN * m3dsAt(run.coils, b.u).v / m3dsTop(run.coils);
  }
  function m3dsSeek(u) {
    var b = m3dsPb(), was = V3.sel;
    b.u = Math.max(0, Math.min(1, u)); b.first = false; V3.side = 'coil'; V3.sel = null;
    if (was) { m3dsPaint(); return; }
    m3dsTime(); m3dsPutSide(); m3dDraw();
  }
  document.addEventListener('input', function (e) { if (e.target.getAttribute && e.target.getAttribute('data-m3ds-time') && m3dsLive()) { m3dsSeek(Number(e.target.value) / 1000); } });

  // ------------------------------------------------------------------ the marker on the chart of speed against time
  // the pass of "Along the coil" whose time chart this is, when its coil can be played
  function m3dsChartRun(r) {
    if (!V3.on || !S.summary || !m3dsResult(S.summary)) { return null; }
    var hit = /^along-(\d+)-timeline$/.exec(r.id), run = hit && m3dsRuns()[Number(hit[1])];
    return run && run.coils ? run : null;
  }
  // called at every drawing of a chart (06g_echarts.js), so after a zoom and a resize; while a
  // zoomed chart is dragged the line follows; a click on the chart moves the slider
  function m3dsChart(r) {
    if (!m3dsChartRun(r)) { return; }
    if (r.m3ds) { m3dsMarker(r); return; }
    r.m3ds = true;
    m3dsMarker(r);
    r.inst.getZr().on('mousemove', function () { if (S.ix.zoom[r.id]) { m3dsMarker(r); } });
    r.inst.getZr().on('click', function (e) {
      var run = m3dsChartRun(r), at = [e.offsetX, e.offsetY];
      if (!run || !m3dsLive() || !r.inst.containPixel({gridIndex: 0}, at)) { return; }
      m3dsToPass(run.label);
      m3dsSeek(m3dsU(run.coils, r.inst.convertFromPixel({xAxisIndex: 0}, at[0])));
    });
  }
  function m3dsMarker(r) {
    if (!r.m3ds) { return; }
    var run = m3dsChartRun(r), ln = r.el.querySelector('.m3ds-now'), n = run && run.label === m3dsPass().label ? m3dsNow() : null, g = r.model.grid0;
    var x = n ? r.inst.convertToPixel({xAxisIndex: 0}, n.t) : NaN, y0 = g.top, y1 = r.h - g.bottom;
    if (!isNum(x) || !r.inst.containPixel({gridIndex: 0}, [x, (y0 + y1) / 2])) { if (ln) { ln.hidden = true; } return; }
    if (!ln) { ln = document.createElement('div'); ln.className = 'm3ds-now noprint'; ln.setAttribute('aria-hidden', 'true'); r.el.appendChild(ln); }
    ln.hidden = false; ln.style.left = x.toFixed(1) + 'px'; ln.style.top = y0 + 'px'; ln.style.height = (y1 - y0) + 'px';
    ln.setAttribute('data-t', n.t.toFixed(1));
  }

  // ------------------------------------------------------------------ choosing a part, a row
  function m3dsSelect(place, toggle) {
    V3.sel = toggle && V3.sel === place && V3.side === 'part' ? null : place;
    V3.side = V3.sel ? 'part' : 'pass';
    m3dsPaint();
    if (V3.sel) { var n = (m3dsParts(m3dsPass())[V3.sel] || []).length; announce(m3dPlace(V3.sel).label + ': ' + n + ' row' + (n === 1 ? '' : 's') + ' of the check.'); }
  }
  // from the panel to the row in the table (a filter of the table that hides it is taken off)
  function m3dsGo(id) {
    var q = '"' + id.replace(/["\\]/g, '\\$&') + '"';
    function find() { return app.querySelector('#setup-table [data-m3ds-row=' + q + ']') || app.querySelector('#setup-table tr[data-row=' + q + ']'); }
    var el = find();
    if (!el) { tst('limits').filter = {}; tableRedraw('limits', null); el = find(); }
    if (!el) { announce('This row is not in the table as shown.'); return; }
    var f = el.querySelector('td[data-col="' + String(m3dsPass().pass_id).replace(/["\\]/g, '\\$&') + '"] .mark') || el.querySelector('.mark') || el.querySelector('summary');
    m3dsReveal(el, f);
  }
  function m3dsReveal(el, f) {
    el.scrollIntoView({block: 'center'});
    el.classList.remove('flash'); void el.offsetWidth; el.classList.add('flash');
    if (f) { f.focus({preventScroll: true}); }
  }
  document.addEventListener('click', function (e) {
    var t = e.target.closest && e.target.closest('[data-m3ds-pass],button[data-m3ds-by],[data-m3ds-go],[data-m3ds-line],[data-m3ds-act]');
    if (!t || t === V3.slot || !m3dsLive()) { return; }
    if (t.hasAttribute('data-m3ds-pass')) { m3dsToPass(t.getAttribute('data-m3ds-pass')); }
    else if (t.hasAttribute('data-m3ds-by')) { V3.by = t.getAttribute('data-m3ds-by'); m3dsPaint(); }
    else if (t.hasAttribute('data-m3ds-go')) { m3dsGo(t.getAttribute('data-m3ds-go')); }
    else if (t.hasAttribute('data-m3ds-line')) {
      var li = app.querySelector('#along-coil [data-line="' + t.getAttribute('data-m3ds-line') + '"]');
      if (li) { li.querySelector('details').open = true; m3dsReveal(li, li.querySelector('summary')); }
    }
    else { V3.sel = null; V3.side = 'pass'; m3dsPaint(); }
  });
  // a row of the table clicked, or reached with the keyboard, lights its part
  ['click', 'focusin'].forEach(function (type) {
    document.addEventListener(type, function (e) {
      var t = e.target.closest && m3dsLive() && e.target.closest('#setup-table [data-m3ds-row],#setup-table tr[data-row]');
      if (!t) { return; }
      var pls = m3dsPlaces(t.getAttribute('data-m3ds-row') || t.getAttribute('data-row'));
      if (V3.side === 'part' && pls.indexOf(V3.sel) >= 0) { return; }
      m3dsSelect(pls[0], false);
    });
  });
