  // ------------------------------------------------------------------ charts on ECharts (SPEC28 package 10)
  // One adapter and one interaction layer for every chart with axes. The view-model's chart
  // descriptions (package 8: chart_id, axes, series with their points and tips, references) are
  // the contract: ecOption turns one description into an ECharts option; nothing here computes a
  // physical quantity or rewords a tip (R4). The vendored library (/vendor/echarts.min.js, loaded
  // before app.js) is used only through this file. A chart is one Tab stop: the arrow keys go
  // from point to point and the read-out beside it says what the tooltip says. Series on and off,
  // the pinned pass, zoom in time and export are the layer's own buttons, each drawn only where
  // band_plain.RESULT_CONTROLS lists it for the chart's family (A5).
  S.ix.hidden = {};                       // chart id -> {series id: true} (kept over redraws)
  S.ix.zoom = {};                         // chart id -> {from, to} in the x axis' unit, or none
  var EC = {box: {}, reg: {}, io: null, rows: {}, dark: null};
  // the page's font (no quotes: the exported SVG carries it in an attribute)
  var EC_FONT = 'system-ui,-apple-system,Segoe UI,Roboto,Helvetica Neue,Arial,sans-serif';
  var EC_TOKEN = {blue: '--blue', orange: '--orange', purple: '--purple', neutral: '--soft', ink: '--ink', soft: '--soft',
    more: '--more', less: '--less', free: '--free', 'ac-line': '--ac-line', out: '--out', red: '--red'};
  var EC_MISSING = 'Charts could not be drawn: the chart library is missing. Reinstall the app.';
  var EC_KEYS = 'The arrow keys go from point to point, Up and Down from line to line; Escape leaves.';
  // the card types drawn here (the others keep their drawing until their step of package 10)
  var EC_CARD_TYPES = ['bars', 'pass_levels', 'records', 'route_friction', 'cycle', 'shares', 'loads', 'zones', 'width_lines', 'width_band',
    'step_response', 'valve_map', 'range'];
  var EC_WIDTH_TYPES = ['zones', 'width_lines', 'width_band'];
  function ecLib() { return window.echarts && typeof window.echarts.init === 'function' ? window.echarts : null; }
  function ecCardMoved(c) { return !!c && EC_CARD_TYPES.indexOf(c.type) >= 0; }
  // a chart control is drawn only where its row of RESULT_CONTROLS names the chart's family
  function ecCtl(fam, id) {
    var list = (M && M.result_controls) || [];
    for (var i = 0; i < list.length; i++) { if (list[i].id === id) { return (list[i].charts || []).indexOf(fam) >= 0; } }
    return false;
  }
  // a result stored before package 8 carries no chart descriptions: its charts are in the report
  function ecNoChart() { return '<p class="small soft ecnochart">This chart is not drawn for a result stored by an earlier version of the app; the full report has it.</p>'; }

  // ------------------------------------------------------------------ colours, from the page's own variables
  function ecVar(n) { return getComputedStyle(document.documentElement).getPropertyValue(n).trim(); }
  function ecTheme() {
    var T = {ink: ecVar('--ink'), soft: ecVar('--soft'), line: ecVar('--line'), card: ecVar('--card'), paper: ecVar('--paper'), strip: ecVar('--strip'),
      panel: ecVar('--panel'), pinBg: ecVar('--cl-bg'), pin: ecVar('--cl'), focus: ecVar('--focus'), tok: {}};
    Object.keys(EC_TOKEN).forEach(function (k) { T.tok[k] = ecVar(EC_TOKEN[k]) || T.ink; });
    return T;
  }
  function ecCol(T, token) { return T.tok[token] || T.tok.blue; }
  function ecDash(d) { return d === 'dashed' ? [7, 4] : d === 'dotted' ? [2, 3] : 'solid'; }
  function ecSym(shape) { return shape === 'square' ? 'rect' : shape === 'diamond' ? 'diamond' : 'circle'; }
  function ecPath(o, p) { (p || []).forEach(function (k) { o = o === null || o === undefined ? undefined : o[k]; }); return o; }
  // the points of a series: its own, or the chart's list it names (points_from)
  function ecPts(box, ser) { return ser.points || ecPath(box.desc, ser.points_from) || []; }
  // the dense line of a series as [x, y] pairs (no marks of its own), or null
  function ecDense(box, ser) {
    if (Array.isArray(ser.line)) { return ser.line; }
    var lf = ser.line_from;
    if (!lf) { return null; }
    if (lf.points) { return (ecPath(box.desc, lf.points) || []).map(function (q) { return [q.x, q.y]; }); }
    var root = box.o.src || box.desc, xs = ecPath(root, lf.x) || [], ys = ecPath(root, lf.y) || [];
    return xs.map(function (x, i) { return [x, ys[i]]; });
  }
  // an axis title with its unit, as today's charts write it (a title that names its unit already
  // keeps its words)
  function ecAxisWords(a) {
    if (!a) { return ''; }
    var u = a.unit_label || a.unit || '', t = a.title || '';
    var named = u && new RegExp('(^|[\\s,(])' + u.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '([\\s,;)]|$)').test(t);
    return t + (u && !named ? ', ' + u : !u && a.dimensionless ? ' (no unit)' : '');
  }
  function ecPassCode(pid) { return pid && /^[A-Z]{1,4}\d{1,2}$/.test(pid) ? pid : ''; }
  function ecTextAlt(box) {
    var d = box.desc, ta = d.text_alternative || {}, out = [];
    if (ta.from_points) { d.series.forEach(function (s) { ecPts(box, s).forEach(function (q) { if (q.tip) { out.push(q.tip); } }); }); }
    // the phases of a time chart, each in its own words (a name the drawing has no room for is
    // still here)
    var phases = d.x_kind === 'time' ? (d.phases || []).filter(function (ph) { return ph.tip; }).map(function (ph) { return ph.tip; }) : [];
    return {lead: ta.lead || '', items: out.concat(ta.lines || []).concat(phases)};
  }

  // ------------------------------------------------------------------ the box a render writes
  // o: {fam (RESULT_CHARTS id), src (the card's chart, for line_from paths), list (false: the
  // card has its own "chart as a list"), group (charts that share a read-out), extra (html under
  // the chart), pass (a chart with passes: it marks the pinned pass)}
  function ecHeight(box, w) {
    var d = box.desc, narrow = w < 600, k = box.o.shape;
    if (k === 'multiples') { var cols = w >= 900 ? 4 : w >= 520 ? 2 : 1; return Math.ceil(d.length / cols) * 250; }
    if (k === 'rows') { return ecRowsOf(box).length * (narrow ? 44 : 36) + ecRowsTop(box) + 32 + 16 * ecTitleLines(box.desc.x_axis, w).length; }
    return ({timeline: narrow ? 250 : 262, crown: narrow ? 390 : 400, tail: narrow ? 290 : 300, recipe: narrow ? 300 : 340,
      temperature: narrow ? 290 : 300, between: narrow ? 280 : 300, loads: 170, cycle: narrow ? 280 : 290, width: narrow ? 250 : 270, step: narrow ? 280 : 290,
      valves: ecValvesHeight(box, w)})[k] || 300;
  }
  // an axis title as lines that fit the chart box (a number and its unit never apart)
  function ecTitleLines(a, w) {
    var t = ecAxisWords(a).replace(/(\d) (?=[^\s\d])/g, '$1\u00a0');
    return t ? wrapLines(t, Math.max(120, w - 24), 12) : [];
  }
  // the room above the rows of a row chart: for the name of a shaded range above it
  function ecRowsTop(box) { return (box.desc.references || []).some(function (r) { return (isNum(r.from) || isNum(r.value)) && (r.label || ''); }) ? 26 : 12; }
  function ecKeyNotes(box) {
    var ds = box.o.shape === 'multiples' ? box.desc : [box.desc], seen = {}, out = [];
    ds.forEach(function (d) { (d.key_notes || []).forEach(function (k) { if (!seen[k.id]) { seen[k.id] = true; out.push(k); } }); });
    // the band between two lines (width band): its words as a key line, the band as its swatch
    ds.forEach(function (d) { (d.references || []).forEach(function (r) { if (r.between && r.tip) { out.push({id: r.id, words: r.tip, mark: {shape: 'band'}}); } }); });
    if (!out.length) { return ''; }
    return '<ul class="eckey eknotes">' + out.map(function (k) {
      var g = k.mark && k.mark.shape === 'band' ? '<svg viewBox="0 0 14 14" width="14" height="14" aria-hidden="true"><rect x=".5" y="3.5" width="13" height="7" fill="var(--panel)" stroke="var(--soft)"/></svg>' : k.mark && k.mark.shape === 'hatch' ? '<svg viewBox="0 0 14 14" width="14" height="14" aria-hidden="true"><rect x=".5" y=".5" width="13" height="13" fill="var(--card)" stroke="var(--soft)"/><path d="M0 14 14 0M-4 10 10-4M4 18 18 4" stroke="var(--soft)" stroke-width="1.6"/></svg>' : ecKeyGlyph(k.mark || {shape: 'line'});
      return '<li>' + g + esc(k.words) + '</li>';
    }).join('') + '</ul>';
  }
  function ecW0() { return Math.max(280, Math.min(1112, drawW0())); }
  function ecBox(desc, o) {
    var id = o.id || desc.chart_id, box = {id: id, desc: desc, o: o};
    EC.box[id] = box;
    var lib = ecLib();
    var list = o.list === false ? '' : ecListFold(box, !lib);
    if (!lib) { return '<figure class="ecfig ecnone" data-ecfig="' + esc(id) + '">' + (o.extra || '') + list + '</figure>'; }
    var h = ecHeight(box, ecW0()), fam = o.fam;
    var bar = ecSeriesBar(box) + ecZoomBar(box) + (o.pass && ecCtl(fam, 'pin_pass') ? '<p class="ecpin" data-ec-pin="' + esc(id) + '">' + ecPinLine(box) + '</p>' : '');
    // print: paper cannot zoom, so a time chart with presets prints the whole coil and each
    // preset window as charts of their own, each with its heading (as today's three panels)
    var pre = o.fixedZoom || desc.x_kind !== 'time' ? [] : ecPresets(box), print = '';
    if (pre.length) {
      print = '<div class="ecprint printonly">' + pre.map(function (p) {
        var pid = id + '~' + p.id;
        EC.box[pid] = {id: pid, desc: desc, o: dictWith(o, {id: pid, fixedZoom: {from: p.from, to: p.to}, group: null, printOnly: true})};
        return '<p class="acbt">' + esc(p.label) + '</p><div class="ecchart" data-chart-id="' + esc(pid) + '" role="img" aria-label="' + esc((o.label || desc.description || '') + ' ' + p.label) + '" style="height:' + h + 'px"></div>';
      }).join('') + '</div>';
    }
    var label = o.label || desc.description || '';
    var saves = [['export_png', 'png', 'Picture (PNG)'], ['export_svg', 'svg', 'Drawing (SVG)'], ['export_csv', 'csv', 'Points (CSV)']].filter(function (x) { return ecCtl(fam, x[0]); });
    return '<figure class="ecfig' + (o.shape === 'width' ? ' ecw' : '') + '" data-ecfig="' + esc(id) + '">' + (bar ? '<div class="ecbar noprint">' + bar + '</div>' : '') +
      (pre.length ? '<p class="acbt printonly">' + esc('The whole coil' + (desc.total_words ? ': ' + desc.total_words : '')) + '</p>' : '') +
      '<div class="ecchart" data-chart-id="' + esc(id) + '" tabindex="0" role="img" aria-label="' + esc(label) + '" aria-describedby="eck-' + esc(id) + '" style="height:' + h + 'px"></div>' +
      '<span class="sr" id="eck-' + esc(id) + '">' + EC_KEYS + '</span>' +
      ecKeyNotes(box) + (ecCtl(fam, 'readout') ? '<p class="ecread noprint" id="ecr-' + esc(id) + '" aria-live="polite"></p>' : '') + (o.extra || '') + print +
      (saves.length ? '<details class="ectools noprint"><summary>Save this chart</summary><div class="ecsaves">' + saves.map(function (x) {
        return '<button type="button" class="btn small" data-ec="save" data-ec-id="' + esc(id) + '" data-ec-v="' + x[1] + '">' + x[2] + '</button>';
      }).join('') + '</div></details>' : '') + list + '</figure>';
  }
  function ecListFold(box, open) {
    var ta = ecTextAlt(box);
    return '<details class="more eclist"' + (open ? ' open' : '') + ' data-eclist="' + esc(box.id) + '"><summary>The chart as a list</summary>' +
      (ta.lead ? '<p class="small">' + esc(ta.lead) + '</p>' : '') + '<ul class="small">' + ta.items.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></details>';
  }
  // the key of a chart: the layer's buttons (series on and off) or, where that control is not
  // listed, the same marks as a plain key
  function ecKeyGlyph(m, T) {
    var col = 'var(' + (EC_TOKEN[m.colour] || '--blue') + ')', dash = m.dash === 'dashed' ? ' stroke-dasharray="6 3"' : m.dash === 'dotted' ? ' stroke-dasharray="2 3"' : '';
    var open = m.fill === 'open', fill = open ? 'var(--card)' : col;
    var mk = m.shape === 'square' ? '<rect x="9" y="1" width="8" height="8" fill="' + fill + '" stroke="' + col + '"/>' : m.shape === 'diamond' ? '<path d="M13 0 18 5 13 10 8 5Z" fill="' + fill + '" stroke="' + col + '"/>' :
      m.shape === 'bar' ? '<rect x="6" y="1" width="14" height="8" fill="' + fill + '" stroke="' + col + '"/>' : m.shape === 'line' ? '' : '<circle cx="13" cy="5" r="4" fill="' + fill + '" stroke="' + col + '"/>';
    var line = m.shape === 'bar' || m.noline ? '' : '<line x1="1" y1="5" x2="25" y2="5" stroke="' + col + '" stroke-width="2"' + dash + '/>';
    return '<svg viewBox="0 0 26 10" width="26" height="10" aria-hidden="true">' + line + mk + '</svg>';
  }
  function ecKeyItems(box) {
    var d = box.desc;
    if (box.o.shape === 'multiples' || box.o.shape === 'timeline') { return []; }
    // a series that goes on and off with another (a linear estimate with its response) has no
    // button of its own
    return d.series.filter(function (s) { return !s.toggle_with && (ecPts(box, s).length || ecDense(box, s)); }).map(function (s) {
      var m = s.mark || {};
      return {id: s.id, label: s.label, mark: dictWith(m, {noline: m.shape !== 'line' && (box.o.shape === 'rows' || box.o.shape === 'loads' || !!s.bars)})};
    });
  }
  function dictWith(a, b) { var o = {}; Object.keys(a).forEach(function (k) { o[k] = a[k]; }); Object.keys(b).forEach(function (k) { o[k] = b[k]; }); return o; }
  function ecSeriesBar(box) {
    var items = ecKeyItems(box), refs = box.o.refKey ? (box.desc.references || []).filter(function (r) { return r.label && isNum(r.value); }) : [];
    var refKey = refs.map(function (r) { return '<li>' + ecKeyGlyph({shape: 'line', dash: r.dash || 'dashed', colour: r.colour || 'neutral'}) + esc(r.values && r.values.length > 1 && r.tip ? r.tip : r.label) + '</li>'; }).join('');
    if (items.length < 2) { return refKey ? '<ul class="eckey">' + refKey + '</ul>' : ''; }
    var hid = S.ix.hidden[box.id] || {};
    if (!ecCtl(box.o.fam, 'series_toggle')) {
      return '<ul class="eckey">' + items.map(function (k) { return '<li>' + ecKeyGlyph(k.mark) + esc(k.label) + '</li>'; }).join('') + refKey + '</ul>';
    }
    return '<div class="ecsers" role="group" aria-label="Lines shown">' + items.map(function (k) {
      var on = !hid[k.id];
      return '<button type="button" class="ecser' + (on ? '' : ' off') + '" data-ec="ser" data-ec-id="' + esc(box.id) + '" data-ec-v="' + esc(k.id) + '" aria-pressed="' + (on ? 'true' : 'false') + '">' + ecKeyGlyph(k.mark) + esc(k.label) + '</button>';
    }).join('') + '</div>' + (refKey ? '<ul class="eckey">' + refKey + '</ul>' : '');
  }
  // zoom in time: the buttons, and the presets of the description (today's magnified start and
  // end); a chart of crown and bending finds its crowded start and end as today's chart did
  function ecPresets(box) {
    return box.desc.zoom_presets || [];
  }
  function ecZoomBar(box) {
    if (box.desc.x_kind !== 'time' || !ecCtl(box.o.fam, 'zoom')) { return ''; }
    var z = S.ix.zoom[box.id], b = function (v, label, on, title) {
      return '<button type="button" class="ecz' + (on ? ' on' : '') + '" data-ec="zoom" data-ec-id="' + esc(box.id) + '" data-ec-v="' + esc(v) + '" aria-pressed="' + (on ? 'true' : 'false') + '"' + (title ? ' title="' + esc(title) + '"' : '') + '>' + esc(label) + '</button>';
    };
    var pre = ecPresets(box).map(function (p) { return b('preset:' + p.id, p.id === 'start' ? 'Start' : p.id === 'end' ? 'End' : p.label, !!z && z.preset === p.id, p.label); }).join('');
    return '<div class="eczoom" role="group" aria-label="Zoom in time">' + b('in', 'Zoom in', false) + b('out', 'Zoom out', false) + b('all', box.o.whole || 'Whole coil', !z) + pre + '</div>' +
      (box.desc.zoom_hint ? '<p class="small soft ezhint">' + esc(box.desc.zoom_hint) + '</p>' : '');
  }
  function ecPinLine(box) {
    var pid = S.ix.pass;
    if (!pid || !ecHasPass(box, pid)) { return ''; }
    return 'Pinned: <b>' + esc(ecPassName(box, pid)) + '</b> <button type="button" class="btn link" data-ec="unpin" data-ec-id="' + esc(box.id) + '">Unpin</button>';
  }
  function ecHasPass(box, pid) {
    var d = box.o.shape === 'multiples' ? box.desc[0] : box.desc;
    return !!d && d.series.some(function (s) { return ecPts(box, s).some(function (q) { return q.pass_id === pid; }); }) ||
      !!(d && d.x_axis && Array.isArray(d.x_axis.categories) && d.x_axis.categories.some(function (c) { return c.pass_id === pid; }));
  }
  function ecPassName(box, pid) {
    var v = S.summary && S.summary.setup_view, p = v && v.passes ? passOfId(v, pid) : null;
    if (p) { return p.pass_name || p.short || pid; }
    var d = box.o.shape === 'multiples' ? box.desc[0] : box.desc, cat = d && d.x_axis && Array.isArray(d.x_axis.categories) ? d.x_axis.categories.filter(function (c) { return c.pass_id === pid; })[0] : null;
    return cat ? (ecPassCode(pid) ? pid + ', ' : '') + cat.label + ' µm' : pid;
  }

  // ------------------------------------------------------------------ the option
  // ctx: {T (colours), w (px), h (px)}; returns {option, sers: the points a person can reach,
  // per drawn series: [{sid, label, eIdx, items: [{x, y, tip, pid, di}]}]}
  function ecRowsOf(box) {
    var rows = [], d = box.desc;
    d.series.forEach(function (s) { ecPts(box, s).forEach(function (q) { if (typeof q.y === 'string' && rows.indexOf(q.y) < 0) { rows.push(q.y); } }); });
    ((box.o.src || {}).rows || []).forEach(function (r) { if (r.label && rows.indexOf(r.label) < 0) { rows.push(r.label); } });
    return rows;
  }
  function ecAxisBase(T, narrow) {
    return {axisLine: {lineStyle: {color: T.soft}}, axisTick: {lineStyle: {color: T.soft}}, axisLabel: {color: T.soft, fontSize: 12, hideOverlap: true, formatter: ecTick},
      splitLine: {lineStyle: {color: T.line, opacity: 0.7}}, nameTextStyle: {color: T.ink, fontSize: 12}, splitNumber: narrow ? 3 : 5};
  }
  // the numbers of an axis: three significant figures, as today's charts write them
  function ecTick(v) { return sig(v, 3); }
  function ecTip(T) {
    return {trigger: 'item', confine: true, enterable: false, transitionDuration: 0, backgroundColor: T.card, borderColor: T.soft, borderWidth: 1,
      padding: [6, 9], textStyle: {color: T.ink, fontSize: 13, fontFamily: EC_FONT}, extraCssText: 'max-width:320px;white-space:normal;box-shadow:0 2px 6px rgba(0,0,0,.18);border-radius:6px'};
  }
  function ecOption(box, ctx) {
    if (box.o.shape === 'multiples') { return ecMultiples(box, ctx); }
    if (box.o.shape === 'loads') { return ecLoads(box, ctx); }
    if (box.o.shape === 'valves') { return ecValves(box, ctx); }
    var d = box.desc, T = ctx.T, W = ctx.w, H = ctx.h, narrow = W < 600, shape = box.o.shape, hid = S.ix.hidden[box.id] || {};
    var xa = d.x_axis || {}, ya = d.y_axis || d.y_axis_desc || null;
    var xCat = Array.isArray(xa.categories), yCat = !!(ya && ya.categories === true), rows = yCat ? ecRowsOf(box) : [];
    var ends = !narrow && d.series.some(function (s) { return s.end_label && !hid[s.id]; });
    var y2 = d.y2_axis || null, two = shape === 'crown' && !!y2;   // crown: a small panel below
    var y2R = y2 && !two;
    var grid = {left: yCat ? 8 : 58, right: ends ? (y2R ? 196 : 150) : y2R ? 54 : 22, top: shape === 'timeline' || shape === 'crown' ? 62 : yCat ? ecRowsTop(box) : 40, bottom: 56, containLabel: yCat};
    var CROWN_H = 64, CROWN_GAP = 34;
    if (two) { grid.bottom += CROWN_H + CROWN_GAP; }
    // a width chart: its plot is the barrel at the strip drawing's own pixels (both strip edges at
    // the same x as on the drawing above), its y numbers inside the plot
    var wid = shape === 'width';
    if (wid) {
      var sg = ctx.strip || {left: Math.round(W * ML / 1000), right: Math.round(W * MR / 1000)};
      // (a plot cannot start left of its box: where the barrel's end lies outside the box, the
      // plot starts at the box's edge and its axis at the mm the drawing has there)
      grid.left = Math.max(0, sg.left); grid.right = Math.max(0, sg.right); grid.top = 40;
      if (ctx.strip) { box.o.xmin = (grid.left - sg.a) / sg.b; box.o.xmax = (W - grid.right - sg.a) / sg.b; }
    }
    if (shape === 'step' && ends) { grid.right = 150; }
    if (shape === 'step' && (d.references || []).length) { grid.top = 58; }
    var plotW = Math.max(60, W - grid.left - grid.right - (yCat ? Math.min(200, W * 0.4) : 0)), plotH = Math.max(40, H - grid.top - grid.bottom);
    var src0 = box.o.src || {};
    var cats = xCat ? xa.categories.map(function (c) { var code = ecPassCode(c.pass_id); return (code ? code + '\n' : '') + c.label; }) : null;
    var catIdx = function (q) { if (!xCat) { return q.x; } for (var i = 0; i < xa.categories.length; i++) { if (xa.categories[i].pass_id === (q.pass_id || q.x)) { return i; } } return null; };
    var mag = !!xa.magnitude, clip = !!xa.clip;
    var xv = function (q) { var x = xCat ? catIdx(q) : q.x; if (mag && isNum(x)) { x = Math.abs(x); } if (clip && isNum(x)) { x = Math.max(xa.min, Math.min(xa.max, x)); } return x; };
    var yv = function (q) { return yCat ? q.y : isNum(q.y) ? q.y : null; };
    var series = [], sers = [], frame = {type: 'line', id: 'ecframe', data: [], silent: false, symbol: 'none', z: 1, markLine: {symbol: 'none', silent: false, data: []}, markArea: {silent: false, data: []}};
    series.push(frame);
    // the y range (value axes): the description's where it has one, else the drawn values
    var ys = [];
    var ylo = ya && isNum(ya.min) ? ya.min : null, yhi = ya && isNum(ya.max) ? ya.max : null;
    var xlo = isNum(xa.min) ? xa.min : null, xhi = isNum(xa.max) ? xa.max : null;
    var endLabs = [], wlNames = [];
    // the proposed passes: room below the last gauge for its step's words
    if (shape === 'recipe' && isNum(ylo)) { ylo = ylo / 1.5; }
    var logPy = function (v) { return grid.top + plotH * (1 - (Math.log(v) - Math.log(ylo)) / ((Math.log(yhi) - Math.log(ylo)) || 1)); };
    d.series.forEach(function (s, k) {
      var pts = ecPts(box, s), dense = ecDense(box, s), m = s.mark || {}, col = ecCol(T, m.colour), open = m.fill === 'open';
      pts.forEach(function (q) { if (isNum(q.y)) { ys.push(q.y); } });
      (dense || []).forEach(function (p) { if (isNum(p[1])) { ys.push(p[1]); } });
      if (hid[s.id] || (s.toggle_with && hid[s.toggle_with])) { return; }
      var yIdx = s.y_axis === 'y2' && y2 ? 1 : 0, items = [];
      var data = pts.map(function (q, i) {
        var it = {x: q.x, y: q.y, tip: q.tip || '', pid: q.pass_id || null, di: i};
        if (q.tip && (yCat ? typeof q.y === 'string' : shape === 'loads' || isNum(q.y) || s.bars === 'spans')) { items.push(it); }
        return {value: [xv(q), yv(q)], tip: q.tip || '', pid: q.pass_id || null};
      });
      // marks of today's size: 8 px on the lines, 11 px where a mark stands alone (row charts)
      var sym = {symbol: ecSym(m.shape), symbolSize: shape === 'rows' ? 11 : 8, itemStyle: {color: open ? T.card : col, borderColor: open ? col : T.card, borderWidth: open ? 2 : 1}};
      var base = {id: 's:' + s.id, name: s.label, xAxisIndex: 0, yAxisIndex: yIdx, z: 3, emphasis: {scale: 1.6, focus: 'none'}};
      var ser = null, extra = [];
      if (s.bars === 'spans') {
        // the zones of a flatness roll: a bar from 0 to its reading across the zone's width; a
        // zone that does not cover the strip, a thin outline at 0 (the fifth value says so)
        ser = dictWith(base, {type: 'custom', encode: {x: [0, 2], y: 1}, data: pts.map(function (q, i) {
          return {value: [q.x, isNum(q.y) ? q.y : 0, q.x2, i, isNum(q.y) ? 0 : 1], tip: q.tip || '', pid: null};
        }), renderItem: ecZoneItem(col, open, T)});
      } else if (s.bars === 'from_axis') {
        // a bar's value above it; above the limit line where that line runs there (today's
        // chart puts it inside the bar's top; a label inside a bar is drawn under the bars here)
        var lim = !yCat ? (d.references || []).filter(function (r) { return isNum(r.value); })[0] : null;
        if (lim && isNum(ya.max)) {
          var py = function (v) { return H - 56 - (H - 56 - 40) * (v - (ya.min || 0)) / ((ya.max - (ya.min || 0)) || 1); };
          data.forEach(function (o) { var v = o.value[1]; if (isNum(v) && Math.abs(py(v) - 9 - py(lim.value)) < 16) { o.label = {offset: [0, Math.min(0, py(lim.value) - py(v) - 4)]}; } });
        }
        ser = dictWith(base, {type: 'bar', data: data, barGap: '-100%', barMaxWidth: yCat ? 18 : 60, barCategoryGap: '30%', itemStyle: {color: col},
          label: {show: true, position: yCat ? 'right' : 'top', color: T.ink, fontSize: 12, formatter: function (p) { return ecBarLabel(p.value, ya, xa, yCat, narrow); }}});
      } else if (pts.some(function (q) { return isNum(q.x2); })) {
        // a span per row (the ends a flow stress allows, the roll-contact range, a possible range)
        var off = shape === 'rows' && s.id === 'contact' ? 6 : s.id === 'ends' ? -5 : 0;
        var spanKind = s.id === 'contact' ? 'bar' : s.id === 'range' ? (open ? 'rangeopen' : 'range') : 'line';
        // (the fifth value: the span's offset from its row's middle, in pixels)
        ser = dictWith(base, {type: 'custom', data: pts.map(function (q, i) { return {value: [q.x, q.y, q.x2, i, off], tip: q.tip || '', pid: q.pass_id || null}; }), encode: {x: [0, 2], y: 1},
          renderItem: ecSpanItem(col, spanKind, off, T), z: s.id === 'range' ? 2 : 3});
      } else if (dense) {
        // a line drawn through many values (no marks of its own) and its marked points on it
        ser = dictWith(base, {type: 'line', data: dense.map(function (p) { return [p[0], p[1]]; }), symbol: 'none', silent: true, z: 2,
          lineStyle: {color: col, width: 2, type: ecDash(m.dash)}, connectNulls: false, step: s.step ? 'end' : false});
        if (pts.length) {
          var dots = dictWith(dictWith(base, {id: 's:' + s.id + ':pts', type: 'scatter', data: data}), sym);
          if (src0.type === 'width_lines') {
            // the line's name beside its marked point (today's chart names its lines there)
            // (placed once the y range is known: clear of every line and of the other names)
            wlNames.push({dots: dots, q: pts[0], text: s.label, col: col});
          }
          if (src0.type === 'width_band') {
            dots.data = data.map(function (o, i) { var f = pts[i].fill; return dictWith(o, {itemStyle: {color: f === 'open' ? T.card : col, borderColor: col, borderWidth: 2}}); });
          }
          extra.push(dots);
          if (s.end_label && ends) { endLabs.push({ser: ser, text: typeof s.end_label === 'string' ? s.end_label : s.label, col: col, y: dense.length ? dense[dense.length - 1][1] : null, yIdx: yIdx}); }
        } else if (s.end_label && ends) { endLabs.push({ser: ser, text: typeof s.end_label === 'string' ? s.end_label : s.label, col: col, y: dense.length ? dense[dense.length - 1][1] : null, yIdx: yIdx}); }
      } else if (yCat || shape === 'loads' || box.desc.kind === 'card') {
        var offs = s.id === 'used' && shape === 'rows' && ((box.o.src || {}).rows || []).some(function (r) { return r.contact; }) ? -5 : 0;
        if (pts.some(function (q) { return isNum(q.x_lo); })) {
          // the measuring-error ranges of the records, on the same offsets as their marks
          extra.push(dictWith(base, {id: 's:' + s.id + ':err', type: 'custom', silent: true, z: 2, data: pts.map(function (q, i) { return {value: [q.x_lo, q.y, q.x_hi, i]}; }).filter(function (o) { return isNum(o.value[0]); }),
            encode: {x: [0, 2], y: 1}, renderItem: ecSpanItem(col, 'thin', ecRecOff(box, s.id))}));
        }
        ser = dictWith(dictWith(base, {type: 'scatter', data: data.map(function (o, i) { var q = pts[i], r = ecRecOff(box, s.id, q); if (r || offs) { o.symbolOffset = [0, r + offs]; } if (shape === 'loads') { o.value = [o.value[0], 0]; } return o; })}), sym);
      } else {
        // a line through its points (the time charts, the tail, the proposed passes, the pass views)
        ser = dictWith(dictWith(base, {type: 'line', data: data, connectNulls: false, step: s.step ? 'end' : false, lineStyle: {color: col, width: 2.2, type: ecDash(m.dash)}}), sym);
        var lastq = pts.filter(function (q) { return isNum(q.y); }).pop();
        if (shape === 'recipe' && m.dash && m.dash !== 'solid') {
          // a band of the card's colour under a dashed line: a grid line never shows through its
          // gaps (it read as a second, pale line where a step lies on a grid line)
          extra.push({type: 'line', id: 'aux:halo:' + s.id, silent: true, symbol: 'none', z: 2, step: s.step ? 'end' : false, tooltip: {show: false},
            data: data.map(function (o) { return o.value; }), lineStyle: {color: T.card, width: 5, type: 'solid'}});
        }
        if (shape === 'recipe' && lastq) {
          // the line runs on a little past its last step, as today's chart draws it (no point there)
          var run = {type: 'line', id: 'aux:' + s.id, silent: true, symbol: 'none', z: 2, data: [[lastq.x, lastq.y], [lastq.x + 0.45, lastq.y]], lineStyle: {color: col, width: 2.2, type: ecDash(m.dash)}, tooltip: {show: false}};
          extra.push(run);
          if (s.end_label && ends) { endLabs.push({ser: run, text: typeof s.end_label === 'string' ? s.end_label : s.label, col: col, y: lastq.y, yIdx: yIdx, past: (box.o.xmax !== undefined ? 0 : (xhi - lastq.x - 0.45)) }); }
        } else if (s.end_label && ends) { endLabs.push({ser: ser, text: typeof s.end_label === 'string' ? s.end_label : s.label, col: col, y: lastq ? lastq.y : null, yIdx: yIdx}); }
        if (shape === 'recipe' && s.id === 'proposal' && box.o.stepLabels) {
          // the words broken into lines here (never by ECharts), so the height the layer places is
          // the height drawn: one line where it fits before the next step, else lines that fit
          var stepLines = function (t) { return t.length * 6.1 <= box.o.stepLabels ? [t] : wrapLines(t, box.o.stepLabels, 11); };
          ser.label = {show: true, position: 'right', distance: 6, offset: [0, 14], color: T.soft, fontSize: 11, align: 'left', lineHeight: 13,
            formatter: function (p) { var q = pts[p.dataIndex]; return q && q.x > 0 && q.step_label ? stepLines(q.step_label).join('\n') : ''; }};
          // each step's words below its step, or above it where "your passes" runs below; never
          // across a line or the axis
          var plant = (d.series.filter(function (x) { return x.id !== s.id; })[0] || {}).points || [];
          data.forEach(function (o, i) {
            var q = pts[i];
            if (!q || !(q.x > 0) || !q.step_label || !isNum(q.y)) { return; }
            var hh = stepLines(q.step_label).length * 13, y0 = logPy(q.y);
            var other = plant.filter(function (r) { return isNum(r.y) && r.x <= q.x; }).pop(), oy = other ? logPy(other.y) : null;
            var hits = function (a, b) { return oy !== null && oy >= a - 4 && oy <= b + 4; };
            var below = [y0 + 6, y0 + 6 + hh], above = [y0 - 6 - hh, y0 - 6];
            var up = (hits(below[0], below[1]) || below[1] > grid.top + plotH - 2) && !hits(above[0], above[1]) && above[0] > grid.top;
            o.label = {offset: [0, up ? -(6 + hh / 2) : 6 + hh / 2]};
          });
        }
      }
      ser.__sid = s.id;
      series.push(ser);
      var eIdx = series.length - 1;
      extra.forEach(function (e) { series.push(e); if (e.type === 'scatter' && String(e.id).indexOf(':pts') > 0) { eIdx = series.length - 1; } });
      sers.push({sid: s.id, label: s.label, eIdx: eIdx, items: items, pass: items.some(function (it) { return it.pid; })});
    });
    if (yCat) { ylo = null; yhi = null; }
    if (!yCat && ylo === null && ys.length) {
      var lo = Math.min.apply(null, ys.concat([0])), hi = Math.max.apply(null, ys.concat([0]));
      (d.references || []).forEach(function (r) { if (isNum(r.value)) { lo = Math.min(lo, r.value); hi = Math.max(hi, r.value); } });
      ylo = lo; yhi = hi > lo ? hi + (hi - lo) * 0.12 : lo + 1;
      if (shape === 'cycle' || src0.type === 'width_band') {   // its own range, 8 % room each way (today's)
        lo = Math.min.apply(null, ys); hi = Math.max.apply(null, ys);
        var pad = ((hi - lo) || 2) * 0.08; ylo = lo - pad; yhi = hi + pad;
      }
    }
    // the axes
    var A = ecAxisBase(T, narrow);
    var xAxis = dictWith(A, {type: xCat ? 'category' : xa.log ? 'log' : 'value', name: ecAxisWords(xa), nameLocation: 'middle', nameGap: xCat ? 44 : 30,
      min: xCat ? null : (box.o.xmin !== undefined ? box.o.xmin : xlo), max: xCat ? null : (box.o.xmax !== undefined ? box.o.xmax : xhi),
      axisPointer: {show: !!box.o.group, type: 'line', triggerTooltip: false, label: {show: false}, lineStyle: {color: T.soft, type: [4, 3]}}});
    // the x title: on a row chart across the whole chart box (centred on the box, not on the
    // plot beside the row names); a number and its unit never on two lines
    if (yCat) {
      var lw = Math.min(narrow ? 120 : 200, W * 0.4), tl = ecTitleLines(xa, W);
      xAxis.name = tl.join('\n'); xAxis.nameGap = 26; grid.bottom = 32 + 16 * tl.length;
      xAxis.nameTextStyle = dictWith(A.nameTextStyle, {lineHeight: 16, verticalAlign: 'top', padding: [0, Math.max(0, lw - 14), 0, 0]});
    } else if (xAxis.name && xAxis.name.length * 6.6 > plotW + 20) {
      var xl = ecTitleLines(xa, plotW + 44); xAxis.name = xl.join('\n'); xAxis.nameGap += 7 * (xl.length - 1); grid.bottom += 22 * (xl.length - 1); xAxis.nameTextStyle = dictWith(A.nameTextStyle, {lineHeight: 15});
    }
    if (!xCat && isNum(xAxis.max) && !(xAxis.max % 10 === 0)) { xAxis.axisLabel = dictWith(xAxis.axisLabel || A.axisLabel, {showMaxLabel: false}); }
    if (xCat) { xAxis.data = cats; xAxis.axisLabel = dictWith(A.axisLabel, {interval: 0, lineHeight: 15, formatter: null, hideOverlap: false}); xAxis.splitLine = {show: false}; }
    if (shape === 'recipe') { xAxis.minInterval = 1; xAxis.interval = 1; xAxis.axisLabel = dictWith(A.axisLabel, {formatter: function (v) { return v % 1 === 0 ? String(v) : ''; }}); xAxis.splitLine = {show: false}; }
    if (shape === 'cycle') { xAxis.interval = 90; }
    if (xa.log && !xCat) { xAxis.axisLabel = dictWith(A.axisLabel, {formatter: function (v) { return sig(v, 1); }}); xAxis.min = null; xAxis.max = null; }
    if (shape === 'tail') { xAxis.interval = 25; }
    if (mag || xa.log) { xAxis.logBase = 10; }
    // SPEC30 package 11: an axis whose description names its ticks (the passes of "Between the
    // passes"): a label at each, no other number
    if (Array.isArray(xa.ticks) && !xCat) {
      var tv = xa.ticks.map(function (k) { return k.value; });
      xAxis.axisLabel = dictWith(A.axisLabel, {customValues: tv, hideOverlap: false, showMinLabel: true, showMaxLabel: true,
        formatter: function (v) { var k = xa.ticks.filter(function (x) { return x.value === v; })[0]; return k ? k.label : ''; }});
      xAxis.axisTick = {customValues: tv, lineStyle: {color: T.soft}}; xAxis.splitLine = {show: false};
    }
    if (wlNames.length) { ecPlaceNames(wlNames, d, box, {left: grid.left, top: grid.top, w: plotW, h: Math.max(40, H - grid.top - grid.bottom),
      x0: box.o.xmin !== undefined ? box.o.xmin : xlo, x1: box.o.xmax !== undefined ? box.o.xmax : xhi, y0: ylo, y1: yhi}); }
    var yName = ya ? ecAxisWords(ya) : '';
    var yAxis = [dictWith(A, {type: yCat ? 'category' : ya && ya.log ? 'log' : 'value', name: yCat ? '' : yName, nameLocation: 'end', nameGap: d.phases && d.phases.length || shape === 'step' && (d.references || []).length ? 32 : 12,
      nameTextStyle: {color: T.ink, fontSize: 12, align: 'left', padding: [0, 0, 0, -50]}, min: yCat ? null : ylo, max: yCat ? null : yhi, scale: false})];
    if (yCat) {
      yAxis[0].data = rows; yAxis[0].inverse = true; yAxis[0].axisTick = {show: false};
      yAxis[0].axisLabel = dictWith(A.axisLabel, {formatter: null, color: T.ink, width: Math.min(narrow ? 120 : 200, W * 0.4), overflow: 'break', lineHeight: 14, hideOverlap: false, interval: 0});
      yAxis[0].splitLine = {show: true, lineStyle: {color: T.line, opacity: 0.4}};
    }
    if (ya && ya.log && isNum(ylo) && isNum(yhi)) {
      yAxis[0].logBase = 10; yAxis[0].axisLabel = {show: false}; yAxis[0].splitLine = {show: false}; yAxis[0].axisTick = {show: false};
      series.push({type: 'line', id: 'aux:ticks', data: [], silent: true, symbol: 'none', z: 1, tooltip: {show: false}, markLine: {symbol: 'none', silent: true, data: rcTicks(ylo, yhi).map(function (t) {
        return {yAxis: t, lineStyle: {color: T.line, type: 'solid', width: 1, opacity: 0.8}, label: {show: true, position: 'start', formatter: String(t), color: T.soft, fontSize: 12, distance: 6}};
      })}});
    }
    if (!yCat) { yAxis[0].axisLabel = dictWith(yAxis[0].axisLabel, {showMaxLabel: false, showMinLabel: shape === 'cycle' ? false : null}); }
    if (wid) {
      // (the numbers drawn over the plot's marks on the card's colour, so a band, a bar or a
      // limit line never covers a digit)
      yAxis[0].axisLabel = dictWith(yAxis[0].axisLabel, {inside: true, verticalAlign: 'bottom', padding: [0, 2, 1, 2], backgroundColor: T.card, showMinLabel: false}); yAxis[0].axisTick = {show: false}; yAxis[0].splitNumber = 4; yAxis[0].z = 6;
      if (grid.left < 6) { yAxis[0].nameTextStyle.padding = [0, 0, 0, 2]; }   // the barrel starts at or left of the box
      var sw = (xa.strip || [0, 0])[1];
      xAxis.splitLine = {show: false};
      // the strip drawing's ruler at this size: the same step and the same numbers (03_drawings)
      var ppm = ctx.strip ? ctx.strip.ppm : plotW / ((sw || 1)), step = [50, 100, 200, 250, 500].filter(function (st) { return st * ppm >= 28; })[0] || 500, tks = [], tls = [];
      for (var tt = 0; tt <= sw + 0.1; tt += step) { tks.push(tt); if (tt % (step * 2) === 0 || step * ppm >= 55) { tls.push(tt); } }
      xAxis.axisLabel = dictWith(A.axisLabel, {customValues: tls, hideOverlap: false, showMinLabel: true, showMaxLabel: true, formatter: function (v) { return String(Math.round(v)); }});
      xAxis.axisTick = {customValues: tks, lineStyle: {color: T.soft}};
      // the strip, shaded across the plot (as on the hand-drawn chart); not where a shaded band
      // between two lines is the chart's own fill (it would vanish into the strip's shade)
      if (!(d.references || []).some(function (r) { return r.between; })) series.push({type: 'line', id: 'aux:strip', data: [], silent: true, symbol: 'none', z: 0, tooltip: {show: false},
        markArea: {silent: true, data: [[{xAxis: 0, itemStyle: {color: T.strip, opacity: 0.45}}, {xAxis: sw}]]}});
    }
    if (yCat && narrow && !xa.log) { xAxis.splitNumber = 2; }   // a phone: fewer numbers that never meet
    if (shape === 'loads') { yAxis = [{type: 'value', show: false, min: -1, max: 1}]; }
    if (y2R) {
      yAxis.push(dictWith(A, {type: 'value', name: ecAxisWords(y2), nameLocation: 'end', position: 'right', min: y2.min, max: y2.max, splitLine: {show: false}, axisLabel: dictWith(A.axisLabel, {showMaxLabel: false}),
        nameGap: d.phases && d.phases.length ? 32 : 12, nameTextStyle: {color: T.ink, fontSize: 12, align: 'right', padding: [0, -46, 0, 0]}}));
    }
    // the y title sits above the plot at its left; its x lies under the axis labels
    if (!yCat && yAxis[0].name && !(wid && grid.left < 6)) { yAxis[0].nameTextStyle.padding = [0, 0, 0, -(grid.left - 6)]; }
    // references: limit lines and bands, with their own tips
    // (a step response's references are times: lines across the time axis)
    var yNum = !yCat && shape !== 'loads' && shape !== 'step';
    (d.references || []).forEach(function (r) {
      var col = r.colour ? ecCol(T, r.colour) : T.soft, ls = {color: col, type: r.dash === 'solid' ? 'solid' : r.dash === 'dotted' ? [2, 3] : [7, 4], width: 1.6};
      var lab = r.label || '';
      if (isNum(r.value) && (r.values || [r.value]).length) {
        (r.values || [r.value]).forEach(function (v, j) {
          var it = yNum ? {yAxis: v} : {xAxis: v};
          it.tip = r.tip || lab; it.lineStyle = ls;
          // a limit line's name on the side of the line away from the top of the plot (where the
          // names of the phases are)
          var upper = yNum && isNum(ylo) && isNum(yhi) && (v - ylo) / ((yhi - ylo) || 1) > 0.5;
          // a line across a row chart: its name above the plot at the line (the rows run from the
          // top, so that is the line's start), never in the row of the axis numbers
          var words = r.values && r.values.length > 1 && r.tip ? r.tip : lab;
          it.label = {show: !!lab && j === 0 && !box.o.refKey, formatter: words, color: col, fontSize: 12, fontWeight: 600, position: yNum ? (upper ? 'insideEndBottom' : 'insideEndTop') : yCat ? 'start' : 'end', distance: 4};
          frame.markLine.data.push(it);
        });
      } else if (isNum(r.from) && isNum(r.to)) {
        var a = yNum ? {yAxis: r.from} : {xAxis: r.from}, b = yNum ? {yAxis: r.to} : {xAxis: r.to};
        a.tip = r.tip || lab; a.itemStyle = {color: T.panel, opacity: 0.85}; a.label = {show: !!lab, formatter: lab, color: T.soft, fontSize: 12, position: 'top', distance: 6};
        frame.markArea.data.push([a, b]);
      }
    });
    if (wid) { frame.markLine.silent = true; }   // a width chart names its limit lines in its key; the bars take the pointer
    // the phases of the coil (time charts): a dashed line where each begins, its name above
    // (their own series, silent: a phase line never takes a point's tooltip)
    if (d.phases && d.phases.length && d.x_kind === 'time') {
      var ph = {type: 'line', id: 'aux:phases', data: [], silent: true, symbol: 'none', z: 1, tooltip: {show: false}, markLine: {symbol: 'none', silent: true, data: []}, markArea: {silent: true, data: []}};
      ecPhaseMarks(box, ph, T, plotW, ctx.zoom);
      series.push(ph);
    }
    // the hatched passes of a pass view, with the reason in their tooltip
    // the pinned pass: a band on its category or its step
    if (box.o.pass && ecCtl(box.o.fam, 'pin_pass') && S.ix.pass && ecHasPass(box, S.ix.pass)) {
      if (xCat || yCat) { series.push(ecPinSeries(box, T, xCat ? 'x' : 'y', xCat ? catIdx({pass_id: S.ix.pass}) : ecPinRow(box, rows))); }
      else {
        var px = null; d.series.forEach(function (s) { ecPts(box, s).forEach(function (q) { if (q.pass_id === S.ix.pass && px === null) { px = q.x; } }); });
        if (px !== null) { frame.markArea.data.push([{xAxis: px - 0.42, itemStyle: {color: T.pinBg, borderColor: T.pin, borderWidth: 1}, tip: 'Pinned: ' + ecPassName(box, S.ix.pass), label: {show: true, formatter: 'pinned', color: T.ink, fontSize: 11, position: 'insideTop'}}, {xAxis: px + 0.42}]); }
      }
    }
    // labels at the right ends of lines, pushed apart so that none overlaps another
    // pass levels: a thin line joins the two levels of each pass (today's chart); a pass that is
    // not credible says so in its row's name
    var src = box.o.src || {};
    if (src.type === 'width_band') {
      (d.references || []).forEach(function (r) {
        if (!r.between || r.between.some(function (id) { return hid[id]; })) { return; }
        var ls = r.between.map(function (id) { var x = d.series.filter(function (q) { return q.id === id; })[0]; return x ? ecDense(box, x) || [] : []; });
        if (!ls[0].length || !ls[1].length) { return; }
        var poly = ls[0].concat(ls[1].slice().reverse());
        series.push({type: 'custom', id: 'aux:band', z: 1, data: [{value: [poly[0][0], poly[0][1]], tip: r.tip || ''}], encode: {x: 0, y: 1},
          renderItem: function (params, api) { return {type: 'polygon', shape: {points: poly.map(function (q) { return api.coord(q); })}, style: {fill: T.panel, opacity: 0.85}}; }});
      });
    }
    if (src.type === 'pass_levels' && !hid['with'] && !hid['without']) {   // no bar to a hidden end
      series.push({type: 'custom', id: 'aux:join', silent: true, z: 2, tooltip: {show: false}, encode: {x: [0, 2], y: 1}, renderItem: ecSpanItem(T.soft, 'plain', 0),
        data: (src.rows || []).filter(function (r) { return isNum(r.with_feedback) && isNum(r.compliance_only); }).map(function (r) { return [Math.abs(r.with_feedback), r.label, Math.abs(r.compliance_only)]; })});
    }
    if (src.type === 'pass_levels') {
      yAxis[0].axisLabel.formatter = function (lab) {
        var row = (src.rows || []).filter(function (r) { return r.label === lab; })[0];
        if (!row || row.credible !== false) { return lab; }
        return /\)$/.test(lab) ? lab.slice(0, -1) + ', not credible)' : lab + ' (not credible)';
      };
    }
    var zoom = ctx.zoom;
    // zoomed in: the axis ends are not round numbers, so they are not labelled
    if (zoom && !xCat) { xAxis.axisLabel = dictWith(xAxis.axisLabel || A.axisLabel, {showMinLabel: false, showMaxLabel: false}); }
    var grids = [grid];
    if (two) {
      // the roll crown in a small panel below the bending, one time axis for both (today's chart)
      var g1 = dictWith(grid, {top: H - 56 - CROWN_H, bottom: 56});
      grids = [grid, g1];
      var x0 = dictWith(xAxis, {gridIndex: 0, name: '', axisLabel: {show: false}, axisTick: {show: false}});
      xAxis = [x0, dictWith(xAxis, {gridIndex: 1})];
      yAxis[1] = dictWith(A, {type: 'value', gridIndex: 1, name: ecAxisWords(y2), nameLocation: 'end', nameGap: 8, min: y2.min, max: y2.max, splitNumber: 2,
        axisLabel: dictWith(A.axisLabel, {showMaxLabel: false}), nameTextStyle: {color: T.ink, fontSize: 12, align: 'left', padding: [0, 0, 0, -(grid.left - 6)]}});
      series.forEach(function (x) { if (x.yAxisIndex === 1) { x.xAxisIndex = 1; } });
      var ph0 = series.filter(function (x) { return x.id === 'aux:phases'; })[0];
      if (ph0) { series.push({type: 'line', id: 'aux:phases1', xAxisIndex: 1, yAxisIndex: 1, data: [], silent: true, symbol: 'none', z: 1, tooltip: {show: false}, markLine: {symbol: 'none', silent: true, data: ph0.markLine.data.slice()}}); }
    }
    if (endLabs.length) {
      endLabs.forEach(function (lb) { var g = two && lb.yIdx ? grids[1] : grid; lb.gt = g.top; lb.gh = two && lb.yIdx ? CROWN_H : plotH; });
      ecEndLabels(endLabs, yAxis, y2R ? 48 : 8, plotW / (((isNum(xhi) ? xhi : 1) - (isNum(xlo) ? xlo : 0)) || 1));
    }
    var opt = {animation: false, backgroundColor: 'transparent', textStyle: {fontFamily: EC_FONT, fontSize: 12, color: T.ink},
      aria: {enabled: true, label: {description: box.o.label || d.description || ''}},
      grid: two ? grids : grid, xAxis: xAxis, yAxis: yAxis, series: series, tooltip: dictWith(ecTip(T), {formatter: function (p) { return ecTipHtml(box, p); }})};
    if (two) { opt.axisPointer = {link: [{xAxisIndex: 'all'}]}; xAxis.forEach(function (a) { a.axisPointer = dictWith(a.axisPointer || {}, {show: true}); }); }
    if (d.x_kind === 'time') {
      // the window in time: an inside dataZoom that ECharts itself does not move (an enabled one
      // takes the mouse wheel from the page in this version, even with wheel zoom off); the
      // buttons, the presets and a drag on desktop (ecPan) set it
      opt.dataZoom = [{type: 'inside', xAxisIndex: two ? [0, 1] : 0, filterMode: 'none', disabled: true, zoomOnMouseWheel: false, moveOnMouseWheel: false, moveOnMouseMove: false,
        startValue: zoom ? zoom.from : xlo, endValue: zoom ? zoom.to : xhi}];
      if (zoom) { yAxis[0].min = null; yAxis[0].max = null; yAxis[0].scale = true; if (yAxis[1]) { yAxis[1].min = null; yAxis[1].max = null; yAxis[1].scale = true; } }
    }
    return {option: opt, sers: sers, plotW: plotW, grid0: grid};
  }
  function ecBarLabel(v, ya, xa, yCat, narrow) {
    var x = yCat ? v[0] : v[1], a = yCat ? xa : ya;
    if (!isNum(x)) { return ''; }
    if (a && a.unit === '°C') { return narrow ? String(Math.round(x)) : Math.round(x) + ' °C'; }
    return sig(x, a && a.unit === '%' ? 2 : 3) + (a && a.unit ? (a.unit === '%' ? ' %' : ' ' + a.unit) : '');
  }
  // the records: the marks of one row a little apart, as today's chart draws them
  function ecRecOff(box, sid, q) {
    var c = box.o.src;
    if (!c || c.type !== 'records') { return 0; }
    var row = q ? (c.rows || []).filter(function (r) { return r.label === q.y; })[0] : null;
    if (!row) { return 0; }
    var n = row.points.length, k = 0;
    row.points.forEach(function (p, i) { if (p.kind === sid) { k = i; } });
    return (k - (n - 1) / 2) * 10;
  }
  // a zone of a flatness roll: a bar from 0 to the reading across the zone (an outline at 0 where
  // the zone does not cover the strip)
  function ecZoneItem(col, open, T) {
    return function (params, api) {
      var a = api.coord([api.value(0), 0]), b = api.coord([api.value(2), api.value(1)]), none = api.value(4) === 1;
      var x = a[0] + 1, w = Math.max(1, b[0] - a[0] - 2);
      if (none) { return {type: 'rect', shape: {x: x, y: a[1] - 2, width: w, height: 4}, style: {fill: 'none', stroke: T.soft, lineWidth: 1}}; }
      var y = Math.min(a[1], b[1]), h = Math.max(1, Math.abs(a[1] - b[1]));
      return {type: 'rect', shape: {x: x, y: y, width: w, height: h}, style: open ? {fill: T.card, stroke: col, lineWidth: 2} : {fill: col}};
    };
  }
  // the names of the lines of a width chart beside their marked points: the first place around
  // the point (right or left, above or below, near or a little farther) that no line crosses and
  // no other name takes; pixels from the plot box and the axis ranges
  function ecPlaceNames(names, d, box, g) {
    if (!names.every(function (n) { return n.q && isNum(n.q.x) && isNum(n.q.y); }) || !isNum(g.x0) || !isNum(g.x1) || !isNum(g.y0) || !isNum(g.y1)) { return; }
    var px = function (x) { return g.left + g.w * (x - g.x0) / ((g.x1 - g.x0) || 1); }, py = function (y) { return g.top + g.h * (1 - (y - g.y0) / ((g.y1 - g.y0) || 1)); };
    var lines = d.series.map(function (s) { return (ecDense(box, s) || ecPts(box, s).map(function (q) { return [q.x, q.y]; })).filter(function (p) { return isNum(p[0]) && isNum(p[1]); }).map(function (p) { return [px(p[0]), py(p[1])]; }); });
    var segHits = function (r, a, b) {   // a segment against a box: sampled every 2 px
      var n = Math.max(1, Math.ceil(Math.max(Math.abs(b[0] - a[0]), Math.abs(b[1] - a[1])) / 2));
      for (var i = 0; i <= n; i++) { var x = a[0] + (b[0] - a[0]) * i / n, y = a[1] + (b[1] - a[1]) * i / n; if (x >= r[0] && x <= r[2] && y >= r[1] && y <= r[3]) { return true; } }
      return false;
    };
    var taken = [];
    names.forEach(function (n) {
      var P = [px(n.q.x), py(n.q.y)], tw = n.text.length * 6.6 + 4, th = 15, best = null;
      var cand = [];
      [8, 20, 36, 60].forEach(function (dx) { [-6, 6, -20, 20, -36, 36].forEach(function (dy) { cand.push([dx, dy], [-dx, dy]); }); });
      cand.forEach(function (o) {
        var L = o[0] > 0 ? P[0] + o[0] : P[0] + o[0] - tw, Tp = o[1] < 0 ? P[1] + o[1] - th : P[1] + o[1], r = [L, Tp, L + tw, Tp + th];
        if (r[0] < g.left + 2 || r[2] > g.left + g.w - 2 || r[1] < g.top + 2 || r[3] > g.top + g.h - 2) { return; }
        var hits = 0, rr = [r[0] - 3, r[1] - 3, r[2] + 3, r[3] + 3];
        lines.forEach(function (l) { for (var i = 1; i < l.length; i++) { if (segHits(rr, l[i - 1], l[i])) { hits++; break; } } });
        // (nor beside another line's marked point, where it would read as that line's name)
        var dist = function (X) { var dx = Math.max(r[0] - X[0], 0, X[0] - r[2]), dy = Math.max(r[1] - X[1], 0, X[1] - r[3]); return Math.sqrt(dx * dx + dy * dy); };
        names.forEach(function (m) { if (m !== n && dist([px(m.q.x), py(m.q.y)]) < dist(P) + 10) { hits++; } });
        taken.forEach(function (t) { if (r[0] < t[2] + 4 && r[2] > t[0] - 4 && r[1] < t[3] + 2 && r[3] > t[1] - 2) { hits += 2; } });
        if (!best || hits < best.hits) { best = {hits: hits, r: r}; }   // (the nearest clear place: the candidates go outward)
      });
      if (!best) { return; }
      taken.push(best.r);
      // a label's position: from the top left of the mark's own box (8 px)
      n.dots.data = n.dots.data.map(function (o, i) {
        return i ? o : dictWith(o, {label: {show: true, position: [best.r[0] - (P[0] - 4), best.r[1] - (P[1] - 4)], align: 'left', verticalAlign: 'top', color: n.col, fontSize: 12, fontWeight: 600, formatter: '{n|' + n.text + '}', rich: {n: {color: n.col, fontSize: 12, fontWeight: 600}}}});
      });
    });
  }
  function ecSpanItem(col, kind, off, T) {
    return function (params, api) {
      var a = api.coord([api.value(0), api.value(1)]), b = api.coord([api.value(2), api.value(1)]), y = a[1] + (off || 0);
      if (kind === 'range' || kind === 'rangeopen') {     // a possible range: a bar 14 px high
        return {type: 'rect', shape: {x: a[0], y: y - 7, width: Math.max(1, b[0] - a[0]), height: 14}, style: kind === 'rangeopen' ? {fill: (T || {}).card || '#fff', stroke: col, lineWidth: 2} : {fill: col, opacity: 0.85}};
      }
      // a span a pointer can reach: a clear band of 10 px around it takes the pointer
      var hit = {type: 'rect', shape: {x: a[0] - 4, y: y - 5, width: Math.max(8, b[0] - a[0] + 8), height: 10}, style: {fill: 'rgba(0,0,0,0)'}};
      if (kind === 'bar') { return {type: 'group', children: [hit, {type: 'rect', shape: {x: a[0], y: y - 4, width: Math.max(1, b[0] - a[0]), height: 8}, style: {fill: 'none', stroke: col, lineWidth: 2}}]}; }
      if (kind === 'plain') { return {type: 'line', shape: {x1: a[0], y1: y, x2: b[0], y2: y}, style: {stroke: col, lineWidth: 1}}; }
      var w = kind === 'thin' ? 1.4 : 2;
      return {type: 'group', children: [kind === 'thin' ? {type: 'group', children: []} : hit, {type: 'line', shape: {x1: a[0], y1: y, x2: b[0], y2: y}, style: {stroke: col, lineWidth: w}},
        {type: 'line', shape: {x1: a[0], y1: y - 4, x2: a[0], y2: y + 4}, style: {stroke: col, lineWidth: w}},
        {type: 'line', shape: {x1: b[0], y1: y - 4, x2: b[0], y2: y + 4}, style: {stroke: col, lineWidth: w}}]};
    };
  }
  function ecPinRow(box, rows) {
    var row = null;
    box.desc.series.forEach(function (s) { ecPts(box, s).forEach(function (q) { if (q.pass_id === S.ix.pass && row === null) { row = q.y; } }); });
    return rows.indexOf(row);
  }
  function ecPinSeries(box, T, dim, idx) {
    return {type: 'custom', id: 'ecpin', silent: true, z: 0, data: [[idx]], encode: dim === 'x' ? {x: 0} : {y: 0},
      renderItem: function (params, api) {
        var c = params.coordSys, at = dim === 'x' ? api.coord([idx, 0]) : api.coord([0, idx]), size = api.size(dim === 'x' ? [1, 0] : [0, 1]);
        var band = (dim === 'x' ? size[0] : size[1]) * 0.86;
        var shape = dim === 'x' ? {x: at[0] - band / 2, y: c.y, width: band, height: c.height} : {x: c.x, y: at[1] - band / 2, width: c.width, height: band};
        return {type: 'rect', shape: shape, style: {fill: T.pinBg, stroke: T.pin, lineWidth: 1}};
      }};
  }
  function ecPhaseMarks(box, frame, T, plotW, zoom) {
    // a dashed line where each phase begins; each phase's name above it where the name fits in
    // the phase's own width at this window, else no name (never a name standing for others):
    // every phase is in the read-out and the "chart as a list" in its own words
    var d = box.desc, t0 = zoom ? zoom.from : 0, t1 = zoom ? zoom.to : (d.x_axis.max || d.total_s || d.t_end || 1);
    var k = plotW / ((t1 - t0) || 1);
    d.phases.forEach(function (ph) {
      if (ph.start > 0) { frame.markLine.data.push({xAxis: ph.start, lineStyle: {color: T.soft, type: [3, 3], width: 1, opacity: 0.8}, label: {show: false}, tip: 'Start of the phase: ' + ph.name}); }
      var a = Math.max(ph.start, t0), b = Math.min(ph.end, t1);
      if (b <= a || (b - a) * k < 6.4 * ph.name.length + 8) { return; }
      frame.markArea.data.push([{xAxis: a, tip: ph.tip || ph.name, itemStyle: {color: 'transparent'}, label: {show: true, formatter: ph.name, position: 'top', color: T.soft, fontSize: 12, distance: 4}}, {xAxis: b}]);
    });
  }
  // end labels: today's rule (push apart, keep inside the plot), as an offset of each label
  function ecEndLabels(labs, yAxis, dist, kx) {
    [0, 1].forEach(function (g) { var some = labs.filter(function (lb) { return (lb.yIdx || 0) === g; }); if (some.length) { ecEndLabelsIn(some, yAxis, some[0].gt, some[0].gh, dist, kx); } });
  }
  function ecEndLabelsIn(labs, yAxis, gtop, plotH, dist, kx) {
    var grid = {top: gtop};
    var yPix = function (lb) {
      var ax = yAxis[lb.yIdx] || yAxis[0], lo = ax.min, hi = ax.max, v = lb.y;
      if (!isNum(v) || !isNum(lo) || !isNum(hi) || hi === lo) { return grid.top + plotH / 2; }
      if (ax.type === 'log') { lo = Math.log(lo); hi = Math.log(hi); v = Math.log(v); }
      return grid.top + plotH * (1 - (v - lo) / (hi - lo));
    };
    labs.forEach(function (lb) { lb.ls = wrapLines(lb.text, 136, 12).slice(0, 3); lb.hh = lb.ls.length * 14; lb.y0 = yPix(lb); lb.yy = lb.y0 - (lb.hh - 14) / 2; });
    labs.sort(function (a, b) { return a.y0 - b.y0; });
    var prev = grid.top - 8;
    labs.forEach(function (lb) { lb.yy = Math.max(lb.yy, prev); prev = lb.yy + lb.hh + 4; });
    for (var j = labs.length - 1; j >= 0; j--) { var lim = j === labs.length - 1 ? grid.top + plotH + 8 - labs[j].hh : labs[j + 1].yy - labs[j].hh - 4; if (labs[j].yy > lim) { labs[j].yy = lim; } }
    labs.forEach(function (lb) {
      lb.ser.endLabel = {show: true, formatter: lb.ls.join('\n'), color: lb.col, fontSize: 12, fontWeight: 600, lineHeight: 14, distance: dist + (lb.past ? Math.round(lb.past * kx) : 0), align: 'left',
        offset: [0, Math.round(lb.yy + (lb.hh - 14) / 2 - lb.y0)]};
    });
  }
  // the published foil case on one line (card type "loads", today's layout): the two models'
  // points with their names in their colours above the line, the published figure and the
  // range of the equations below it, each name clear of the others and inside the chart box
  function ecLoads(box, ctx) {
    var d = box.desc, T = ctx.T, W = ctx.w, H = ctx.h, xa = d.x_axis || {}, hid = S.ix.hidden[box.id] || {};
    var lo = Math.floor(xa.min / 10) * 10, hi = Math.ceil(xa.max / 10) * 10, L = 16, R = 16, plotW = W - L - R;
    var px = function (v) { return (v - lo) / ((hi - lo) || 1) * plotW; };
    var labs = [], series = [], sers = [];
    (d.references || []).forEach(function (r) {
      if (isNum(r.value)) { labs.push({x: r.value, text: r.label || '', side: 1, col: T.ink, bold: true, centre: true, ref: r}); }
      else if (isNum(r.from) && isNum(r.to)) { labs.push({x: r.from, x2: r.to, text: (r.label || '') + ': ' + Math.round(r.from) + ' to ' + Math.round(r.to), side: 1, col: T.soft, ref: r}); }
    });
    d.series.forEach(function (s) {
      if (hid[s.id]) { return; }
      var q = ecPts(box, s)[0];
      if (q && isNum(q.x)) { labs.push({x: q.x, text: s.label + ' ' + Math.round(q.x), side: -1, col: ecCol(T, (s.mark || {}).colour), bold: true}); }
    });
    // each name: its span in pixels, then the first row of its side where it meets no other
    var rows = {'-1': [], '1': []};
    labs.forEach(function (lb) {
      var w = lb.text.length * 6.7 + 4, at = px(lb.x), a;
      if (lb.centre) { a = at - w / 2; } else if (lb.x2 !== undefined) { a = at + w > plotW ? px(lb.x2) - w : at; } else { a = at < plotW * 0.6 ? at - 6 : at + 6 - w; }
      a = Math.max(0, Math.min(plotW - w, a));
      var row = 0;
      while (rows[lb.side].some(function (q) { return q.r === row && a < q.b + 8 && a + w > q.a - 8; })) { row += 1; }
      rows[lb.side].push({a: a, b: a + w, r: row});
      lb.a = a; lb.row = row;
    });
    var up = Math.max.apply(null, [0].concat(rows['-1'].map(function (q) { return q.r + 1; }))), down = Math.max.apply(null, [0].concat(rows['1'].map(function (q) { return q.r + 1; })));
    var band = 24, top = 18 + 17 * up, axisOff = 12 + 17 * down;
    var grid = {left: L, right: R, top: top, height: band};
    var k = 2 / band;                                       // pixels to the hidden y axis (-1 .. 1)
    var frame = {type: 'line', id: 'ecframe', data: [], symbol: 'none', z: 1, markLine: {symbol: 'none', data: []}, markArea: {data: []}};
    // the number line itself: silent (it never takes a point's tooltip)
    series.push({type: 'line', id: 'aux:line', data: [], symbol: 'none', z: 1, silent: true, tooltip: {show: false},
      markLine: {symbol: 'none', silent: true, data: [{yAxis: 0, lineStyle: {color: T.soft, type: 'solid', width: 1}, label: {show: false}}]}});
    series.push(frame);
    labs.forEach(function (lb) {
      if (!lb.ref) { return; }
      if (lb.x2 === undefined) { frame.markLine.data.push({xAxis: lb.x, tip: lb.ref.tip || lb.text, lineStyle: {color: lb.ref.colour ? ecCol(T, lb.ref.colour) : T.ink, type: [7, 4], width: 1.6}, label: {show: false}}); }
      else { frame.markArea.data.push([{xAxis: lb.x, tip: lb.ref.tip || lb.text, itemStyle: {color: T.panel, opacity: 0.9}, label: {show: false}}, {xAxis: lb.x2}]); }
    });
    d.series.forEach(function (s) {
      if (hid[s.id]) { return; }
      var m = s.mark || {}, col = ecCol(T, m.colour), open = m.fill === 'open', items = [];
      var data = ecPts(box, s).map(function (q, i) { if (q.tip) { items.push({x: q.x, y: 0, tip: q.tip, pid: null, di: i}); } return {value: [q.x, 0], tip: q.tip || '', pid: null}; });
      series.push({type: 'scatter', id: 's:' + s.id, name: s.label, z: 3, data: data, symbol: ecSym(m.shape), symbolSize: 11, emphasis: {scale: 1.4},
        itemStyle: {color: open ? T.card : col, borderColor: open ? col : T.card, borderWidth: open ? 2 : 1}});
      sers.push({sid: s.id, label: s.label, eIdx: series.length - 1, items: items, pass: false});
    });
    // the names, each its own silent label series (a series' own label colour and alignment)
    labs.forEach(function (lb, i) {
      var ypx = lb.side < 0 ? -(band / 2 + 10 + 17 * lb.row) : band / 2 + 12 + 17 * lb.row;
      var x = lo + (lb.a / plotW) * (hi - lo);
      series.push({type: 'scatter', id: 'aux:name' + i, silent: true, clip: false, z: 4, symbolSize: 0, tooltip: {show: false}, data: [[x, -ypx * k]],
        label: {show: true, position: 'inside', align: 'left', verticalAlign: 'middle', formatter: '{n|' + lb.text + '}', rich: {n: {color: lb.col, fontSize: 12, fontWeight: lb.bold ? 600 : 400}}}});
    });
    var A = ecAxisBase(T, W < 600);
    var opt = {animation: false, backgroundColor: 'transparent', textStyle: {fontFamily: EC_FONT, fontSize: 12, color: T.ink},
      aria: {enabled: true, label: {description: box.o.label || d.description || ''}}, grid: grid,
      xAxis: dictWith(A, {type: 'value', min: lo, max: hi, offset: axisOff, axisLine: {show: false}, axisTick: {show: false}, splitLine: {show: false}, name: ecAxisWords(xa), nameLocation: 'middle', nameGap: 28}),
      yAxis: {type: 'value', show: false, min: -1, max: 1}, series: series,
      tooltip: dictWith(ecTip(T), {formatter: function (p) { return ecTipHtml(box, p); }})};
    void H;
    return {option: opt, sers: sers, plotW: plotW, grid0: grid};
  }
  // the valve map of a flatness loop: one row per valve, one rectangle per span of constant level
  // (shade by level, a line where the level changes, "no authority" written on a blocked valve's
  // row), and under it, on the same time axis, the largest zone error as a line
  function ecValvesRows(box) { return (((box.o.src || {}).levels || [])[0] || []).length; }
  function ecValvesRowH(n) { return Math.max(5, Math.min(14, Math.floor(190 / Math.max(1, n)))); }
  function ecValvesHeight(box) { var n = ecValvesRows(box); return 44 + n * ecValvesRowH(n) + 44 + 70 + 56; }
  function ecValves(box, ctx) {
    var d = box.desc, c = box.o.src || {}, T = ctx.T, W = ctx.w, narrow = W < 600, hid = S.ix.hidden[box.id] || {}, zoom = ctx.zoom;
    var n = ecValvesRows(box), rowH = ecValvesRowH(n), mapH = n * rowH, errH = 70, t1 = d.x_axis.max || 1;
    var dead = c.no_authority || [], every = narrow ? Math.max(1, Math.ceil(n / 7)) : rowH >= 13 ? 1 : 2;
    var g0 = {left: 40, right: 14, top: 44, height: mapH}, g1 = {left: 40, right: 14, top: 44 + mapH + 44, height: errH};
    var A = ecAxisBase(T, narrow), series = [], sers = [];
    var lev = d.series.filter(function (x) { return x.id === 'level'; })[0], er = d.series.filter(function (x) { return x.id === 'error'; })[0];
    if (lev && !hid.level) {
      var col = ecCol(T, (lev.mark || {}).colour), items = [];
      var data = ecPts(box, lev).map(function (q, i) { items.push({x: q.x, y: q.y, tip: q.tip, pid: null, di: i}); return {value: [q.x, q.y, q.x2, q.value, i], tip: q.tip || ''}; });
      series.push({type: 'custom', id: 's:level', name: lev.label, xAxisIndex: 0, yAxisIndex: 0, clip: true, z: 2, encode: {x: [0, 2], y: 1}, data: data,
        renderItem: function (params, api) {
          var a = api.coord([api.value(0), api.value(1)]), b = api.coord([api.value(2), api.value(1)]), hh = api.size([0, 1])[1], y = a[1] - hh / 2;
          var lv = api.value(3), z = api.value(1), w = Math.max(1, b[0] - a[0]), kids = [
            {type: 'rect', shape: {x: a[0], y: y, width: w, height: hh - 1}, style: {fill: col, opacity: 0.1 + 0.9 * Math.pow(lv, 2.2)}},
            {type: 'rect', shape: {x: a[0], y: y, width: w, height: hh - 1}, style: {fill: 'none', stroke: T.line, lineWidth: 0.6}}];
          if (api.value(2) < t1 - 1e-9) { kids.push({type: 'line', shape: {x1: b[0], y1: y, x2: b[0], y2: y + hh - 1}, style: {stroke: T.ink, lineWidth: 1}}); }
          if (dead[z - 1] && api.value(0) <= 0 && hh >= 9) { kids.push({type: 'text', style: {x: a[0] + 4, y: y + hh / 2, text: 'no authority (blocked)', fill: T.ink, font: '12px ' + EC_FONT, verticalAlign: 'middle'}}); }
          return {type: 'group', children: kids};
        }});
      sers.push({sid: 'level', label: lev.label, eIdx: series.length - 1, items: items, pass: false});
    }
    var emax = 1;
    if (er && !hid.error) {
      var ecol = ecCol(T, (er.mark || {}).colour), dense = ecDense(box, er) || [], eitems = [];
      dense.forEach(function (q) { if (isNum(q[1])) { emax = Math.max(emax, q[1]); } });
      series.push({type: 'line', id: 's:error', name: er.label, xAxisIndex: 1, yAxisIndex: 1, silent: true, symbol: 'none', z: 2, data: dense, lineStyle: {color: ecol, width: 2}});
      series.push({type: 'scatter', id: 's:error:pts', name: er.label, xAxisIndex: 1, yAxisIndex: 1, z: 3, symbolSize: 9, itemStyle: {color: ecol, borderColor: T.card, borderWidth: 1},
        data: ecPts(box, er).map(function (q, i) { eitems.push({x: q.x, y: q.y, tip: q.tip, pid: null, di: i}); return {value: [q.x, q.y], tip: q.tip || ''}; })});
      sers.push({sid: 'error', label: er.label, eIdx: series.length - 1, items: eitems, pass: false});
    }
    var xb = {type: 'value', min: 0, max: t1, splitLine: {show: false}};
    var x0 = dictWith(A, dictWith(xb, {gridIndex: 0, axisLabel: {show: false}, axisTick: {show: false}}));
    var x1 = dictWith(A, dictWith(xb, {gridIndex: 1, name: ecAxisWords(d.x_axis), nameLocation: 'middle', nameGap: 30}));
    if (zoom) { x1.axisLabel = dictWith(A.axisLabel, {showMinLabel: false, showMaxLabel: false}); }
    var y0 = dictWith(A, {type: 'value', gridIndex: 0, min: 0.5, max: n + 0.5, inverse: true, interval: 1, splitLine: {show: false}, axisTick: {show: false},
      name: ecAxisWords(d.y_axis) + ' (control zone), 1 at the top', nameLocation: 'start', nameGap: 12,
      nameTextStyle: {color: T.ink, fontSize: 12, align: 'left', padding: [0, 0, 0, -34]},
      axisLabel: dictWith(A.axisLabel, {hideOverlap: false, customValues: Array.apply(null, Array(n)).map(function (x, i) { return i + 1; }).filter(function (v) { return (v - 1) % every === 0; }), formatter: function (v) { return String(v); }})});
    var y1 = dictWith(A, {type: 'value', gridIndex: 1, min: 0, max: emax, splitNumber: 2, name: er ? er.label : '', nameLocation: 'end', nameGap: 10,
      nameTextStyle: {color: T.ink, fontSize: 12, align: 'left', padding: [0, 0, 0, -34]}, axisLabel: dictWith(A.axisLabel, {formatter: function (v) { return sig(v, 2); }})});
    var opt = {animation: false, backgroundColor: 'transparent', textStyle: {fontFamily: EC_FONT, fontSize: 12, color: T.ink},
      aria: {enabled: true, label: {description: box.o.label || d.description || ''}}, grid: [g0, g1], xAxis: [x0, x1], yAxis: [y0, y1], series: series,
      axisPointer: {link: [{xAxisIndex: 'all'}]}, tooltip: dictWith(ecTip(T), {formatter: function (p) { return ecTipHtml(box, p); }}),
      dataZoom: [{type: 'inside', xAxisIndex: [0, 1], filterMode: 'none', disabled: true, zoomOnMouseWheel: false, moveOnMouseWheel: false, moveOnMouseMove: false,
        startValue: zoom ? zoom.from : 0, endValue: zoom ? zoom.to : t1}]};
    return {option: opt, sers: sers, plotW: W - 54, grid0: g0};
  }
  // "Thinner or thicker": one small chart per quantity, in one instance
  function ecMultiples(box, ctx) {
    var list = box.desc, T = ctx.T, W = ctx.w, cols = W >= 900 ? 4 : W >= 520 ? 2 : 1, cw = W / cols, ch = 250;
    var opt = {animation: false, backgroundColor: 'transparent', textStyle: {fontFamily: EC_FONT, fontSize: 12, color: T.ink},
      aria: {enabled: true, label: {description: box.o.label}}, title: [], grid: [], xAxis: [], yAxis: [], series: [],
      tooltip: dictWith(ecTip(T), {formatter: function (p) { return ecTipHtml(box, p); }})};
    var sers = [], A = ecAxisBase(T, true);
    list.forEach(function (d, g) {
      var c = g % cols, r = Math.floor(g / cols), left = c * cw, top = r * ch;
      var cats = d.x_axis.categories, catIdx = function (pid) { for (var i = 0; i < cats.length; i++) { if (cats[i].pass_id === pid) { return i; } } return null; };
      opt.title.push({text: d.y_axis.title + ' (' + d.y_axis.unit_label + ')', left: left + 6, top: top + 2, textStyle: {color: T.ink, fontSize: 13, fontWeight: 600, width: cw - 18, overflow: 'break', lineHeight: 16}});
      opt.grid.push({left: left + 52, width: cw - 52 - 16, top: top + 52, height: ch - 52 - 70});
      opt.xAxis.push(dictWith(A, {type: 'category', gridIndex: g, data: cats.map(function (c) { var code = ecPassCode(c.pass_id); return (code ? code + '\n' : '') + c.label; }),
        name: d.x_axis.title, nameLocation: 'middle', nameGap: 44, axisLabel: dictWith(A.axisLabel, {interval: 0, lineHeight: 15, fontSize: cats.length > 6 && cw < 300 ? 11 : 12, formatter: null, hideOverlap: false}), splitLine: {show: false}}));
      opt.yAxis.push(dictWith(A, {type: 'value', gridIndex: g, min: d.y_axis.min, max: d.y_axis.max, splitNumber: 3, axisLabel: dictWith(A.axisLabel, {formatter: function (v) { return sig(v, 3); }})}));
      var s = d.series[0], pts = s.points, items = [];
      // hatched passes: a hatched band at the pass, its reason in the tooltip and the list
      var hatched = d.hatched || [], lines = (d.text_alternative || {}).lines || [];
      if (hatched.length) {
        [d.y_axis.max, d.y_axis.min].forEach(function (v, j) {
          if (!isNum(v) || (j === 1 && v >= 0)) { return; }
          opt.series.push({type: 'bar', xAxisIndex: g, yAxisIndex: g, barWidth: 24, z: 1, barGap: '-100%', data: hatched.map(function (h, i) { return {value: [catIdx(h.pass_id), v], tip: lines[i] || h.words}; }),
            itemStyle: {color: T.card, opacity: 0.85, decal: {symbol: 'rect', symbolSize: 1, dashArrayX: [1, 0], dashArrayY: [2, 4], rotation: -Math.PI / 4, color: T.soft}}});
        });
      }
      if (box.o.pass && ecCtl(box.o.fam, 'pin_pass') && S.ix.pass && catIdx(S.ix.pass) !== null) { var ps = ecPinSeries(box, T, 'x', catIdx(S.ix.pass)); ps.id = 'ecpin:' + g; ps.xAxisIndex = g; ps.yAxisIndex = g; opt.series.push(ps); }
      opt.series.push({type: 'line', id: 'q:' + d.chart_id, name: s.label, xAxisIndex: g, yAxisIndex: g, z: 3, data: pts.map(function (q, i) {
        items.push({x: q.x, y: q.y, tip: q.tip, pid: q.pass_id, di: i});
        return {value: [catIdx(q.pass_id), q.y], tip: q.tip, pid: q.pass_id};
      }), symbol: 'circle', symbolSize: 9, lineStyle: {color: ecCol(T, 'blue'), width: 2}, itemStyle: {color: ecCol(T, 'blue'), borderColor: T.card, borderWidth: 1}, emphasis: {scale: 1.5}});
      sers.push({sid: d.chart_id, label: d.y_axis.title, eIdx: opt.series.length - 1, items: items, pass: true});
    });
    return {option: opt, sers: sers, plotW: cw};
  }
  // the tooltip: the point's own words (the description's tip); where other lines of the chart
  // lie within a few pixels at the same x, their words too, so that none is hidden
  function ecTipHtml(box, p) {
    var tip = p.data && p.data.tip;
    if (p.componentType === 'markLine' || p.componentType === 'markArea') { return esc((p.data && p.data.tip) || ''); }
    if (!tip) { return ''; }
    var r = EC.reg[box.id], out = [tip];
    if (r && r.model && p.data && p.data.value && isNum(p.data.value[0])) { ecNear(r, p.seriesIndex, p.dataIndex, 10).forEach(function (t) { out.push(t); }); }
    return out.map(esc).join('<br>');
  }
  // the words of the other shown series at the x of point (eIdx, di); within px pixels in y (or
  // at any y when px is null)
  function ecNear(r, eIdx, di, px) {
    var m = r.model, me = null, out = [];
    m.sers.forEach(function (s) { if (s.eIdx === eIdx) { s.items.forEach(function (it) { if (it.di === di) { me = it; } }); } });
    if (!me || !isNum(me.x)) { return out; }
    var at = null;
    try { at = r.inst.convertToPixel({seriesIndex: eIdx}, [me.x, me.y]); } catch (err) { at = null; }
    m.sers.forEach(function (s) {
      if (s.eIdx === eIdx) { return; }
      s.items.forEach(function (it) {
        if (it.x !== me.x || !it.tip) { return; }
        if (px !== null && at) {
          var b = null; try { b = r.inst.convertToPixel({seriesIndex: s.eIdx}, [it.x, it.y]); } catch (err) { b = null; }
          if (!b || Math.abs(b[1] - at[1]) > px) { return; }
        }
        out.push(it.tip);
      });
    });
    return out;
  }

  // ------------------------------------------------------------------ drawing, lazily, and the registry
  function ecSel(id) { return '.ecchart[data-chart-id="' + String(id).replace(/["\\]/g, '\\$&') + '"]'; }
  function ecMount(root) {
    root = root || app;
    if (!ecLib()) { ecMissingLine(root); return; }
    var els = root.querySelectorAll('.ecchart[data-chart-id]');
    if (!els.length) { return; }
    if (!EC.io && window.IntersectionObserver) {
      EC.io = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) { if (en.isIntersecting) { EC.io.unobserve(en.target); ecDraw(en.target.getAttribute('data-chart-id')); } });
      }, {rootMargin: '400px 0px'});
    }
    for (var i = 0; i < els.length; i++) {
      var id = els[i].getAttribute('data-chart-id');
      if (EC.reg[id]) { continue; }
      if (EC.io) { EC.io.observe(els[i]); } else { ecDraw(id); }
    }
  }
  function ecMissingLine(root) {
    var res = (root.closest && root.closest('.result')) || root.querySelector('.result');
    if (!res || res.querySelector('.ecmissing') || !res.querySelector('.ecnone, [data-ec-cardlist]')) { return; }
    var p = document.createElement('p'); p.className = 'ecmissing'; p.setAttribute('role', 'note'); p.textContent = EC_MISSING;
    var bar = res.querySelector('.resbar');
    if (bar && bar.parentNode === res) { res.insertBefore(p, bar.nextSibling); } else { res.insertBefore(p, res.firstChild); }
  }
  function ecCtx(r) {
    return {T: ecTheme(), w: r.w, h: r.h, zoom: r.box.o.fixedZoom || S.ix.zoom[r.id] || null, strip: r.box.o.shape === 'width' && !r.box.o.printOnly ? ecStripGeom(r.el, r.w) : null};   // a print-only chart sits beside the drawing, not under it
  }
  // the hand-drawn strip drawing of the result: where its barrel starts and ends, in pixels from
  // the left and the right of a chart box (null where there is no drawing, or it does not fit)
  function ecStripSvg(el) { return ((el && el.closest('.result')) || app).querySelector('svg[data-barrel]'); }
  function ecStripGeom(el, w) {
    var sv = ecStripSvg(el);
    if (!sv || !el.getClientRects().length) { return null; }
    var rs = sv.getBoundingClientRect(), re = el.getBoundingClientRect(), vb = sv.viewBox && sv.viewBox.baseVal;
    if (!rs.width || !re.width || !vb || !vb.width) { return null; }
    var k = rs.width / vb.width, ml = Number(sv.getAttribute('data-ml')), sx = Number(sv.getAttribute('data-sx')), barrel = Number(sv.getAttribute('data-barrel'));
    var left = rs.left + ml * k - re.left, right = re.right - (rs.left + (ml + barrel * sx) * k);
    // the drawing's own map of mm from the strip edge to pixels of this box: px = a + b * mm
    var edge = Number(sv.getAttribute('data-edge')), b = sx * k / 1000, a = rs.left - re.left + (ml + edge * sx) * k;
    // (a chart narrower than the drawing, a card inside a card: the barrel's ends may lie outside
    // the chart box; the strip's edges are what must meet)
    if (w - left - right < 120) { return null; }
    return {left: left, right: right, a: a, b: b, ppm: sx / 1000};   // ppm: the drawing's own units per mm (its ruler's step)
  }
  function ecDraw(id, force) {
    var box = EC.box[id], el = document.querySelector(ecSel(id)), lib = ecLib();
    if (!box || !el || !lib || (EC.reg[id] && !force)) { return EC.reg[id] || null; }
    try {
      var w = el.clientWidth || Math.max(280, (el.closest('.card') || app).clientWidth - 34) || ecW0();
      var h = ecHeight(box, w);
      el.style.height = h + 'px';
      var inst = lib.init(el, null, el.clientWidth ? {renderer: 'svg'} : {renderer: 'svg', width: w, height: h});
      var r = EC.reg[id] = {id: id, box: box, el: el, inst: inst, w: w, h: h, cur: null, sized: !!el.clientWidth};
      ecSet(r);
      ecEvents(r);
      el.setAttribute('data-ec', 'drawn');
      return r;
    } catch (err) {
      ecFailed(id, el, err);
      return null;
    }
  }
  function ecSet(r) {
    r.model = ecOption(r.box, ecCtx(r));
    r.inst.setOption(r.model.option, true);
    m3dsChart(r);                          // issue 97: the time marker of a coil played on the model
  }
  // a chart that throws while it is drawn shows its list (package 5's part guard)
  function ecFailed(id, el, err) {
    reportError('part', err, {part: 'chart ' + id});
    var reg = EC.reg[id]; if (reg) { try { reg.inst.dispose(); } catch (e2) { /* gone */ } delete EC.reg[id]; }
    var fig = el.closest('.ecfig') || el.parentNode, note = document.createElement('p');
    note.className = 'small soft ecfail'; note.textContent = 'This chart could not be drawn; here it is as a list.';
    el.parentNode.replaceChild(note, el);
    var list = fig.querySelector('.eclist') || (fig.closest('.card') && fig.closest('.card').querySelector('[data-ec-cardlist]'));
    if (list) { list.open = true; }
    fig.querySelectorAll('.ecbar, .ectools, .ecread').forEach(function (x) { x.remove(); });
  }
  function ecDisposeAll() {
    Object.keys(EC.reg).forEach(function (id) { try { EC.reg[id].inst.dispose(); } catch (err) { /* gone */ } });
    EC.reg = {}; EC.box = {}; EC.rows = {};
    if (EC.io) { EC.io.disconnect(); }
  }
  // instances whose box left the page (a part of the page drawn again) are let go
  function ecSweep() {
    Object.keys(EC.reg).forEach(function (id) { var r = EC.reg[id]; if (!document.contains(r.el)) { try { r.inst.dispose(); } catch (err) { /* gone */ } delete EC.reg[id]; } });
  }
  function ecResizeAll() {
    Object.keys(EC.reg).forEach(function (id) {
      var r = EC.reg[id], w = r.el.clientWidth;
      if (!w || (w === r.w && r.sized)) { return; }
      r.w = w; r.h = ecHeight(r.box, w); r.el.style.height = r.h + 'px'; r.sized = true;
      r.inst.resize({width: w, height: r.h}); ecSet(r);
    });
  }
  window.addEventListener('resize', function () { clearTimeout(EC.rt); EC.rt = setTimeout(ecResizeAll, 120); });
  // a fold that opens: its charts take their real width
  document.addEventListener('toggle', function (e) { if (e.target.open && e.target.querySelector && e.target.querySelector('.ecchart')) { ecResizeAll(); ecMount(e.target); } }, true);
  // the other colour scheme: every chart gets the other colours
  if (window.matchMedia) {
    var ecMq = window.matchMedia('(prefers-color-scheme: dark)');
    var ecRetheme = function () { Object.keys(EC.reg).forEach(function (id) { ecSet(EC.reg[id]); }); };
    if (ecMq.addEventListener) { ecMq.addEventListener('change', ecRetheme); } else if (ecMq.addListener) { ecMq.addListener(ecRetheme); }
  }

  // ------------------------------------------------------------------ pointer, read-out and the shared read-out
  function ecEvents(r) {
    r.inst.on('mouseover', function (p) {
      if (p.componentType !== 'series' || !p.data || !p.data.tip) { return; }
      var it = ecItemOf(r, p.seriesIndex, p.dataIndex);
      if (it) { ecLinkRows(r, it.s, it.it, true); ecGroupPointer(r, it.it.x); }
    });
    r.inst.on('mouseout', function () { ecLinkRows(r, null, null, false); ecGroupPointer(r, null); });
    r.inst.on('click', function (p) {
      if (p.componentType !== 'series' || !p.data || !p.data.pid || !r.box.o.pass) { return; }
      ecPinFromChart(p.data.pid);
    });
    if (r.box.desc.x_kind === 'time') { ecPan(r); }
    if (r.box.o.shape === 'width') {
      // pointing anywhere over a width chart: a line at that width on the strip drawing and the
      // pointer line on the other width charts
      var zr = r.inst.getZr();
      zr.on('mousemove', function (e) {
        var at = [e.offsetX, e.offsetY];
        if (!r.inst.containPixel({gridIndex: 0}, at)) { ecStripLine(null); return; }
        var v = r.inst.convertFromPixel({xAxisIndex: 0}, at[0]);
        ecStripLine(v); ecGroupPointer(r, v);
      });
      zr.on('globalout', function () { ecStripLine(null); ecGroupPointer(r, null); });
    }
  }
  // a vertical line on the hand-drawn strip drawing at mm from the strip edge (null: none)
  function ecStripLine(mm) {
    var sv = ecStripSvg(app);
    if (!sv) { return; }
    var old = sv.querySelector('line.ecwline'); if (old) { old.remove(); }
    if (mm === null || !isNum(mm)) { return; }
    var x = Number(sv.getAttribute('data-ml')) + (Number(sv.getAttribute('data-edge')) + mm / 1000) * Number(sv.getAttribute('data-sx'));
    var ln = document.createElementNS(sv.namespaceURI, 'line');
    ln.setAttribute('class', 'ecwline'); ln.setAttribute('x1', x.toFixed(1)); ln.setAttribute('x2', x.toFixed(1));
    ln.setAttribute('y1', '0'); ln.setAttribute('y2', String(sv.viewBox.baseVal.height)); ln.setAttribute('data-mm', String(mm));
    sv.appendChild(ln);
  }
  // pointing at the strip drawing of a result: the pointer line at that width on every width chart
  document.addEventListener('pointermove', function (e) {
    var sv = e.target.closest && e.target.closest('.result svg[data-barrel]');
    if (!sv || !Object.keys(EC.reg).some(function (id) { return EC.reg[id].box.o.group === 'width'; })) { return; }
    var rc = sv.getBoundingClientRect(), vb = sv.viewBox.baseVal, xv = (e.clientX - rc.left) / rc.width * vb.width;
    var mm = ((xv - Number(sv.getAttribute('data-ml'))) / Number(sv.getAttribute('data-sx')) - Number(sv.getAttribute('data-edge'))) * 1000;
    Object.keys(EC.reg).forEach(function (id) { var o = EC.reg[id]; if (o.box.o.group === 'width') { ecPointerAt(o, mm); } });
  });
  document.addEventListener('pointerout', function (e) {
    var sv = e.target.closest && e.target.closest('.result svg[data-barrel]');
    if (sv && !(e.relatedTarget && sv.contains(e.relatedTarget))) { Object.keys(EC.reg).forEach(function (id) { var o = EC.reg[id]; if (o.box.o.group === 'width') { ecPointerAt(o, null); } }); }
  });
  // a drag on desktop moves the window in time (when zoomed in); a touch scrolls the page
  function ecPan(r) {
    var zr = r.inst.getZr(), drag = null;
    zr.on('mousedown', function (e) {
      var z = S.ix.zoom[r.id], ev = e.event || {};
      if (!z || ev.pointerType === 'touch' || (ev.button !== undefined && ev.button !== 0)) { return; }
      drag = {x: e.offsetX, z: {from: z.from, to: z.to}};
    });
    zr.on('mousemove', function (e) {
      if (!drag) { return; }
      var d = r.box.desc, lo = d.x_axis.min || 0, hi = d.x_axis.max, span = drag.z.to - drag.z.from;
      var dt = -(e.offsetX - drag.x) * span / (r.model.plotW || 1), a = Math.max(lo, Math.min(hi - span, drag.z.from + dt));
      S.ix.zoom[r.id] = {from: a, to: a + span};
      r.inst.setOption({dataZoom: [{startValue: a, endValue: a + span}]});
    });
    var stop = function () { if (drag) { drag = null; ecSet(r); ecZoomPressed(r); } };
    zr.on('mouseup', stop); zr.on('globalout', stop);
  }
  function ecItemOf(r, eIdx, di) {
    var out = null;
    r.model.sers.forEach(function (s) { if (s.eIdx === eIdx) { s.items.forEach(function (it, k) { if (it.di === di) { out = {s: s, it: it, k: k}; } }); } });
    return out;
  }
  // the charts of one group (the time charts of a pass of "Along the coil") show a vertical line
  // at the same time when one is pointed at (linked by the axis value, never by point number)
  function ecGroupPointer(r, x) {
    var g = r.box.o.group;
    if (!g) { return; }
    Object.keys(EC.reg).forEach(function (id) {
      var o = EC.reg[id];
      if (o === r || o.box.o.group !== g) { return; }
      ecPointerAt(o, x);
    });
    if (g === 'width') { ecStripLine(x); }
  }
  function ecPointerAt(o, x) {
    if (x === null) { o.inst.dispatchAction({type: 'updateAxisPointer', currTrigger: 'leave'}); return; }
    try {
      var gp = o.inst.convertToPixel({xAxisIndex: 0}, x), gr = o.model.grid0;
      o.inst.dispatchAction({type: 'updateAxisPointer', currTrigger: 'mousemove', x: gp, y: gr.top + 4});
    } catch (err) { /* not drawn yet */ }
  }
  function ecReadout(r, s, it) {
    var out = document.getElementById('ecr-' + r.id);
    var words = [it.tip].concat(ecNear(r, s.eIdx, it.di, null));
    if (r.box.desc.x_kind === 'time' && isNum(it.x)) {
      (r.box.desc.phases || []).forEach(function (ph) { if (ph.start <= it.x && it.x <= ph.end) { words.push('phase: ' + ph.name); } });
    }
    if (out) { out.textContent = words.join(' · '); } else { announce(words.join('. ')); }
  }
  function ecShow(r, sIdx, k) {
    var s = r.model.sers[sIdx], it = s && s.items[k];
    if (!it) { return; }
    if (r.cur) { r.inst.dispatchAction({type: 'downplay', seriesIndex: r.model.sers[r.cur.s] ? r.model.sers[r.cur.s].eIdx : s.eIdx}); }
    r.cur = {s: sIdx, k: k};
    r.inst.dispatchAction({type: 'highlight', seriesIndex: s.eIdx, dataIndex: it.di});
    r.inst.dispatchAction({type: 'showTip', seriesIndex: s.eIdx, dataIndex: it.di});
    ecReadout(r, s, it);
    ecLinkRows(r, s, it, true);
    ecGroupPointer(r, it.x);
  }
  function ecLeave(r) {
    if (!r.cur) { return false; }
    var s = r.model.sers[r.cur.s];
    if (s) { r.inst.dispatchAction({type: 'downplay', seriesIndex: s.eIdx}); }
    r.inst.dispatchAction({type: 'hideTip'});
    r.cur = null;
    var out = document.getElementById('ecr-' + r.id); if (out) { out.textContent = ''; }
    ecLinkRows(r, null, null, false); ecGroupPointer(r, null);
    return true;
  }
  document.addEventListener('keydown', function (e) {
    var el = e.target;
    if (!(el.classList && el.classList.contains('ecchart'))) { return; }
    var r = EC.reg[el.getAttribute('data-chart-id')] || ecDraw(el.getAttribute('data-chart-id'));
    if (!r || !r.model) { return; }
    var sers = r.model.sers.filter(function (s) { return s.items.length; }), key = e.key;
    if (!sers.length) { return; }
    var cur = r.cur && r.model.sers[r.cur.s] && r.model.sers[r.cur.s].items.length ? r.cur : null;
    var si = cur ? r.model.sers.indexOf(r.model.sers[cur.s]) : r.model.sers.indexOf(sers[0]), k = cur ? cur.k : -1;
    var list = r.model.sers[si].items;
    if (key === 'ArrowRight' || key === 'ArrowLeft') { k = cur ? Math.max(0, Math.min(list.length - 1, k + (key === 'ArrowRight' ? 1 : -1))) : 0; }
    else if (key === 'Home') { k = 0; } else if (key === 'End') { k = list.length - 1; }
    else if (key === 'ArrowUp' || key === 'ArrowDown') {
      var order = sers.map(function (s) { return r.model.sers.indexOf(s); }), at = order.indexOf(si), nx = order[Math.max(0, Math.min(order.length - 1, at + (key === 'ArrowDown' ? 1 : -1)))];
      var x = cur ? list[k].x : null, best = 0, bd = Infinity;
      r.model.sers[nx].items.forEach(function (it, j) { var dd = x === null || !isNum(x) || !isNum(it.x) ? j : Math.abs(it.x - x); if (dd < bd) { bd = dd; best = j; } });
      si = nx; k = best;
    } else if ((key === 'Enter' || key === ' ') && cur && r.box.o.pass) {
      var pid = list[k].pid; if (pid) { ecPinFromChart(pid); } e.preventDefault(); return;
    } else if (key === 'Escape') {
      if (ecLeave(r)) { e.preventDefault(); e.stopPropagation(); return; }
      if (S.ix.pass && r.box.o.pass) { ecUnpin(); e.preventDefault(); e.stopPropagation(); }
      return;
    } else { return; }
    e.preventDefault();
    ecShow(r, si, k);
  });
  document.addEventListener('focusout', function (e) {
    var el = e.target;
    if (el.classList && el.classList.contains('ecchart')) { var r = EC.reg[el.getAttribute('data-chart-id')]; if (r) { r.inst.dispatchAction({type: 'hideTip'}); } }
  });

  // ------------------------------------------------------------------ the layer's buttons
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('[data-ec]');
    if (!b) { return; }
    var act = b.getAttribute('data-ec'), id = b.getAttribute('data-ec-id'), v = b.getAttribute('data-ec-v'), r = EC.reg[id] || ecDraw(id);
    e.preventDefault();
    if (act === 'ser') {
      var h = S.ix.hidden[id] = S.ix.hidden[id] || {};
      h[v] = !h[v];
      b.setAttribute('aria-pressed', h[v] ? 'false' : 'true'); b.classList.toggle('off', !!h[v]);
      if (r) { ecLeave(r); ecSet(r); }
      announce((b.textContent || v) + (h[v] ? ': hidden.' : ': shown.'));
    } else if (act === 'zoom' && r) {
      ecZoom(r, v);
    } else if (act === 'unpin') {
      ecUnpin();
    } else if (act === 'save' && r) {
      if (v === 'png') { ecPng(r, b); } else if (v === 'svg') { ecSaveBlob(fileStem(id) + '.svg', new Blob([r.inst.renderToSVGString()], {type: 'image/svg+xml'})); markDone(b, 'Saved'); announce('Saved the chart as a drawing (SVG).'); }
      else { ecCsv(r, b); }
    }
  });
  function ecZoom(r, v) {
    var d = r.box.desc, lo = d.x_axis.min || 0, hi = d.x_axis.max, z = S.ix.zoom[r.id] || {from: lo, to: hi}, span = z.to - z.from, mid = (z.from + z.to) / 2;
    if (v === 'all') { z = null; }
    else if (v === 'in') { z = {from: mid - span / 4, to: mid + span / 4}; }
    else if (v === 'out') { z = {from: Math.max(lo, mid - span), to: Math.min(hi, mid + span)}; if (z.from <= lo && z.to >= hi) { z = null; } }
    else if (v.indexOf('preset:') === 0) { var p = ecPresets(r.box).filter(function (x) { return x.id === v.slice(7); })[0]; if (p) { z = {from: p.from, to: p.to, preset: p.id}; } }
    S.ix.zoom[r.id] = z;
    ecLeave(r); ecSet(r); ecZoomPressed(r);
    announce(z ? 'Shown: ' + sig(z.from, 4) + ' to ' + sig(z.to, 4) + ' s.' : 'Shown: the whole coil.');
  }
  function ecZoomPressed(r) {
    var z = S.ix.zoom[r.id], fig = r.el.closest('.ecfig');
    if (!fig) { return; }
    fig.querySelectorAll('.ecz').forEach(function (b) {
      var v = b.getAttribute('data-ec-v'), on = v === 'all' ? !z : v.indexOf('preset:') === 0 ? !!z && z.preset === v.slice(7) : false;
      if (v === 'all' || v.indexOf('preset:') === 0) { b.setAttribute('aria-pressed', on ? 'true' : 'false'); b.classList.toggle('on', on); }
    });
  }
  // export: the drawing as it is (SVG), a picture at twice its size on the theme's background
  // (PNG), or the description's points (CSV, the rules of package 9)
  function ecSaveBlob(name, blob) {
    var a = document.createElement('a'), url = URL.createObjectURL(blob);
    a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
  }
  function ecPng(r, btn) {
    var svg = r.inst.renderToSVGString(), img = new Image(), T = ecTheme();
    img.onload = function () {
      var c = document.createElement('canvas'); c.width = r.w * 2; c.height = r.h * 2;
      var g = c.getContext('2d'); g.fillStyle = T.card || '#fff'; g.fillRect(0, 0, c.width, c.height); g.drawImage(img, 0, 0, c.width, c.height);
      c.toBlob(function (b) { if (b) { ecSaveBlob(fileStem(r.id) + '.png', b); markDone(btn, 'Saved'); announce('Saved the chart as a picture (PNG).'); } }, 'image/png');
    };
    img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
  }
  function ecCsv(r, btn) {
    var box = r.box, descs = box.o.shape === 'multiples' ? box.desc : [box.desc], rows = [];
    var d0 = descs[0], xw = ecAxisWords(d0.x_axis) || 'x', yw = box.o.shape === 'multiples' ? 'Value' : ecAxisWords(d0.y_axis || d0.y_axis_desc) || 'y';
    descs.forEach(function (d) {
      var b2 = {desc: d, o: box.o};
      d.series.forEach(function (s) {
        ecPts(b2, s).forEach(function (q) {
          rows.push([box.o.shape === 'multiples' ? ecAxisWords(d.y_axis) : s.label, q.x, q.y, q.pass_id || '', q.tip || '']);
        });
      });
    });
    csvSave('chart:' + r.id, r.id, ['Line', xw, yw, 'Pass id', 'Tooltip'], rows, btn);
  }

  // ------------------------------------------------------------------ the pinned pass, across charts and tables
  function ecPinFromChart(pid) {
    var v = S.summary && S.summary.setup_view, inT1 = v && v.passes && ctrlOn('limits', 'pin_pass') && passOfId(v, pid);
    if (inT1) { pinPass(v, pid, true); tableRedraw('limits', null); } else { S.ix.pass = S.ix.pass === pid ? null : pid; announce(S.ix.pass ? 'Pass ' + pid + ' pinned.' : 'No pass pinned.'); }
    ixPassChanged();
  }
  function ecUnpin() {
    if (!S.ix.pass) { return; }
    S.ix.pass = null; announce('No pass pinned.');
    if (document.querySelector('[data-table="limits"]')) { tableRedraw('limits', null); }
    ixPassChanged();
  }
  // every chart with passes marks the pinned pass, the proposed passes' rows (T7) mark theirs
  function ixPassChanged() {
    Object.keys(EC.reg).forEach(function (id) { var r = EC.reg[id]; if (r.box.o.pass) { ecLeave(r); ecSet(r); } });
    document.querySelectorAll('[data-ec-pin]').forEach(function (p) { var b = EC.box[p.getAttribute('data-ec-pin')]; if (b) { p.innerHTML = ecPinLine(b); } });
    document.querySelectorAll('tr[data-pass-id]').forEach(function (tr) { tr.classList.toggle('pinned', !!S.ix.pass && tr.getAttribute('data-pass-id') === S.ix.pass); });
  }

  // ------------------------------------------------------------------ table rows and chart points mark each other (T4, T7)
  function ecRegisterRows(t) { if (t && t.id && t.chart_points) { EC.rows[t.id] = {cp: t.chart_points, ids: (t.items || []).map(function (it) { return it.id; })}; } }
  // the chart points a row is: [{r, s (series of the model), it}]
  function ecPointsOfRow(tr) {
    var dp = tr.getAttribute('data-point') || '', cut = dp.indexOf(':'), tid = dp.slice(0, cut), iid = dp.slice(cut + 1), out = [];
    var pid = tr.getAttribute('data-pass-id');
    if (pid) {
      Object.keys(EC.reg).forEach(function (id) { var r = EC.reg[id]; if (r.box.o.shape !== 'recipe') { return; } r.model.sers.forEach(function (s) { s.items.forEach(function (it) { if (it.pid === pid && s.sid === 'proposal') { out.push({r: r, s: s, it: it}); } }); }); });
      return out;
    }
    var reg = EC.rows[tid];
    if (!reg) { return out; }
    var cp = reg.cp;
    if (cp.chart_id) {
      var r = EC.reg[cp.chart_id];
      if (r) { r.model.sers.forEach(function (s) { if (s.sid === cp.series) { s.items.forEach(function (it) { if (it.di === Number(iid)) { out.push({r: r, s: s, it: it}); } }); } }); }
    } else if (cp.chart_ids) {
      var i = reg.ids.indexOf(iid), end = iid.split(':')[0], r2 = EC.reg[cp.chart_ids[end]], x = cp.x[i];
      if (r2 && isNum(x)) { r2.model.sers.forEach(function (s) { s.items.forEach(function (it) { if (it.x === x) { out.push({r: r2, s: s, it: it}); } }); }); }
    }
    return out;
  }
  function ecRowsOfPoint(r, s, it) {
    var out = [];
    if (r.box.o.shape === 'recipe' && it.pid) { return Array.prototype.slice.call(document.querySelectorAll('tr[data-pass-id="' + it.pid.replace(/["\\]/g, '') + '"]')); }
    Object.keys(EC.rows).forEach(function (tid) {
      var reg = EC.rows[tid], cp = reg.cp;
      if (cp.chart_id === r.id && cp.series === s.sid) { out.push('tr[data-point="' + tid + ':' + it.di + '"]'); }
      if (cp.chart_ids) { reg.ids.forEach(function (iid, i) { if (cp.chart_ids[iid.split(':')[0]] === r.id && cp.x[i] === it.x) { out.push('tr[data-point="' + tid + ':' + iid + '"]'); } }); }
    });
    return out.length ? Array.prototype.slice.call(document.querySelectorAll(out.join(','))) : [];
  }
  function ecLinkRows(r, s, it, on) {
    document.querySelectorAll('tr.ecmark').forEach(function (tr) { tr.classList.remove('ecmark'); });
    if (on && s && it) { ecRowsOfPoint(r, s, it).forEach(function (tr) { tr.classList.add('ecmark'); }); }
  }
  function ecRowMark(tr, on) {
    ecPointsOfRow(tr).forEach(function (p, j) {
      if (on) {
        p.r.inst.dispatchAction({type: 'highlight', seriesIndex: p.s.eIdx, dataIndex: p.it.di});
        if (!j) { p.r.inst.dispatchAction({type: 'showTip', seriesIndex: p.s.eIdx, dataIndex: p.it.di}); }
      } else {
        p.r.inst.dispatchAction({type: 'downplay', seriesIndex: p.s.eIdx, dataIndex: p.it.di});
        p.r.inst.dispatchAction({type: 'hideTip'});
      }
    });
    tr.classList.toggle('ecmark', !!on && ecPointsOfRow(tr).length > 0);
  }
  ['pointerover', 'focusin'].forEach(function (ev) {
    document.addEventListener(ev, function (e) { var tr = e.target.closest && e.target.closest('tr[data-point]'); if (tr) { ecRowMark(tr, true); } });
  });
  ['pointerout', 'focusout'].forEach(function (ev) {
    document.addEventListener(ev, function (e) { var tr = e.target.closest && e.target.closest('tr[data-point]'); if (tr && !(e.relatedTarget && tr.contains(e.relatedTarget))) { ecRowMark(tr, false); } });
  });

  // ------------------------------------------------------------------ print: every chart drawn, as vectors, without the layer's controls
  window.addEventListener('beforeprint', function () {
    Object.keys(EC.box).forEach(function (id) { if (!EC.reg[id]) { ecDraw(id); } });
    Object.keys(EC.reg).forEach(function (id) {
      var r = EC.reg[id], svg = r.el.querySelector('svg');
      r.inst.dispatchAction({type: 'hideTip'});
      if (svg && !svg.getAttribute('viewBox')) { svg.setAttribute('viewBox', '0 0 ' + svg.getAttribute('width') + ' ' + svg.getAttribute('height')); svg.setAttribute('data-ec-print', '1'); }
    });
  });
  window.addEventListener('afterprint', function () {
    document.querySelectorAll('svg[data-ec-print]').forEach(function (s) { s.removeAttribute('viewBox'); s.removeAttribute('data-ec-print'); });
  });

  // ------------------------------------------------------------------ the families
  // "Along the coil": the speed timeline (zoom presets: today's magnified start and end), the
  // crown and bending chart per friction end (the roll crown on a second axis), the tail chart
  function ecAlong(desc, shape, group) {
    var o = {fam: 'along_coil', shape: shape, group: group, whole: 'Whole coil', refKey: shape === 'crown' && ecW0() < 600};
    if (shape === 'timeline') { o.label = desc.description; }
    return ecBox(desc, o);
  }
  function ecRecipe(desc, binds) {
    var w = ecW0(), n = Math.max.apply(null, desc.series.map(function (s) { return ecPts({desc: desc}, s).length; })) || 1;
    var step = (w - 58 - 150) / (n + 0.6);
    var o = {fam: 'recipe', shape: 'recipe', pass: true, xmin: 0, stepLabels: step >= 118 && w >= 600 ? Math.floor(step - 14) : 0, extra: step >= 118 && w >= 600 ? '' : binds};
    return ecBox(desc, o);
  }
  function ecGauge(list) {
    if (!list || !list.length) { return ecNoChart(); }
    var readings = '<ul class="small soft ecreadings">' + list.map(function (d) { return '<li><b>' + esc(d.y_axis.title) + '</b>: ' + esc(d.description.split('. ').slice(1).join('. ')) + '</li>'; }).join('') + '</ul>';
    var lead = list.map(function (d) { return d.description; }).join(' ');
    var desc = list.slice();
    desc.chart_id = 'gauge'; desc.series = [];
    return (ecBox(desc, {id: 'gauge', fam: 'pass_views', shape: 'multiples', pass: true, label: lead, list: false, extra: readings + ecMultiList(list)}));
  }
  function ecMultiList(list) {
    return '<details class="more eclist"' + (ecLib() ? '' : ' open') + ' data-eclist="gauge"><summary>The charts as a list</summary>' + list.map(function (d) {
      var ta = d.text_alternative || {};
      return '<p class="small"><b>' + esc(ta.lead || d.y_axis.title) + '</b></p><ul class="small">' + d.series[0].points.map(function (q) { return '<li>' + esc(q.tip) + '</li>'; }).join('') + (ta.lines || []).map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>';
    }).join('') + '</details>';
  }
  function ecTemperature(desc) {
    if (!desc) { return ecNoChart(); }
    return ecBox(desc, {fam: 'pass_views', shape: 'temperature', pass: true, refKey: true});
  }
  // a card chart (types EC_CARD_TYPES): the card keeps its own "chart as a list"
  function ecCard(card) {
    var d = card.chart_description, c = card.chart;
    if (!d || !ecCardMoved(c)) { return ecNoChart(); }
    var shape = ecCardShape(c);
    var pass = d.series.some(function (s) { return ecPts({desc: d, o: {}}, s).some(function (q) { return q.pass_id; }); });
    // a width chart names its limit lines in the key (the barrel's end is where its bars run)
    return (ecBox(d, {fam: 'cards', shape: shape, src: c, list: false, pass: pass, label: d.description, group: shape === 'width' ? 'width' : null, whole: 'Whole time', refKey: shape === 'width'}));
  }
  function ecCardShape(c) {
    return c.type === 'loads' ? 'loads' : c.type === 'cycle' ? 'cycle' : EC_WIDTH_TYPES.indexOf(c.type) >= 0 ? 'width' : c.type === 'step_response' ? 'step' : c.type === 'valve_map' ? 'valves' : 'rows';
  }
  // a card's chart on the printed page only (the print blocks of the result): drawn when the
  // page is printed, without controls
  function ecPrintChart(card) {
    var d = card && card.chart_description, c = card && card.chart;
    if (!d || !ecCardMoved(c) || !ecLib()) { return ''; }
    var id = d.chart_id + '~print', box = {id: id, desc: d, o: {id: id, fam: 'cards', shape: ecCardShape(c), src: c, list: false, label: d.description, printOnly: true, refKey: ecCardShape(c) === 'width'}};   // the print heading names the dashed lines
    EC.box[id] = box;
    // paper has no series buttons: the same marks as a plain key, where there is more than one line
    var items = ecKeyItems(box), key = items.length > 1 ? '<ul class="eckey">' + items.map(function (k) { return '<li>' + ecKeyGlyph(k.mark) + esc(k.label) + '</li>'; }).join('') + '</ul>' : '';
    return key + '<div class="ecchart" data-chart-id="' + esc(id) + '" role="img" aria-label="' + esc(d.description || '') + '" style="height:' + ecHeight(box, ecW0()) + 'px"></div>';
  }
