  // ------------------------------------------------------------------ along the coil (SPEC25 package 9)
  // Inputs: three folds of "Your mill" on the set-up path only (outside the add-on group list).
  // Result: the card "Along the coil". Words, kinds and every number come from band_plain
  // (along_coil_view); each chart point is a value of a result row (L17), nothing is computed.
  SC_MARK.computed = '<path d="M6 1.3 10.7 6 6 10.7 1.3 6z" class="o"/>';
  function foldLineHtml(id) {
    var st = (model().setup || {})[id] || {filled: false, summary: 'not filled in'};
    return '<span class="g-state ' + (st.filled ? 'filled' : 'empty') + '"><span aria-hidden="true">' + (st.filled ? '●' : '○') + '</span> ' + esc(st.summary) + '</span>';
  }
  ['coil_run', 'reel_drives', 'speed_law'].forEach(function (id) { VIEWS['fold_' + id] = function () { return foldLineHtml(id); }; });
  function passesChoice(q) {
    // a case file may name its passes as a list: shown as one more choice, kept as it is
    var v = val(q.id);
    if (!Array.isArray(v)) { return null; }
    var name = 'f-' + q.id;
    return '<fieldset class="chips"><legend class="sr">' + esc(qWord(q)) + '</legend>' + q.choices.map(function (c, i) {
      return '<label class="chip"><input type="radio" name="' + name + '" id="' + name + '-' + i + '" data-chip="' + q.id + '" data-v="' + esc(JSON.stringify(c.value)) + '">' + esc(c.label) + '</label>';
    }).join('') + '<label class="chip"><input type="radio" name="' + name + '" id="' + name + '-l" data-chip="' + q.id + '" data-v="' + esc(JSON.stringify(v)) + '" checked>The passes the case file names: ' + esc(v.join(', ')) + '</label></fieldset>';
  }
  function setupMillFolds() {
    return (M.setup_mill_folds || []).map(function (g) {
      var open = S.openMore && S.openMore['fold_' + g.id];
      var qs = g.questions.map(function (id) { return Q[id]; }).filter(function (q) { return q && visible(q); });
      var sub = {};
      (g.subheadings || []).forEach(function (sh) {
        var first = qs.filter(function (q) { return sh.questions.indexOf(q.id) >= 0; })[0];
        if (first) { sub[first.id] = sh.title; }
      });
      return '<details class="addons setup-targets setup-fold" data-more="fold_' + g.id + '" id="fold-' + g.id + '"' + (open ? ' open' : '') + '><summary><span class="a-title">' + esc(g.title) +
        '</span> <span data-view="fold_' + g.id + '">' + foldLineHtml(g.id) + '</span></summary><p class="help">' + gloss(g.help) + '</p>' +
        qsHtml(qs, sub) + '</details>';
    }).join('');
  }
  // the run bar's line: one short sentence for the kind of run chosen (the side panel keeps the
  // whole sentence with its caveat)
  function alongReadyLine() { var t = ((model().setup || {}).along_coil_ready_short || {})[S.profile] || ''; return t ? ' ' + t : ''; }

  // ------------------------------------------------------------------ the card's charts
  var AC_COL = ['var(--more)', 'var(--less)'], AC_DASH = ['', '6 3'];
  // package 5 (C3): on a wide screen the charts take the card's width (up to 1000 units) and
  // name their lines at the right end (the key under them stays); on a phone the key alone
  function acW() { return Math.min(1000, drawW('along')); }
  function acR(W) { return W >= 600 ? 178 : 22; }
  // labels at the right ends of lines: [{text, y, col}] pushed apart, kept inside top..bottom
  function acEndLabels(labs, x, top, bottom, maxW) {
    labs.forEach(function (lb) { lb.ls = wrapLines(lb.text, maxW, 12); });
    labs.sort(function (a, b) { return a.y - b.y; });
    var prev = top + 4;
    labs.forEach(function (lb) { lb.y = Math.max(lb.y + 4, prev); prev = lb.y + lb.ls.length * 14 + 4; });
    for (var j = labs.length - 1; j >= 0; j--) {
      var lim = j === labs.length - 1 ? bottom - (labs[j].ls.length - 1) * 14 : labs[j + 1].y - labs[j].ls.length * 14 - 4;
      if (labs[j].y > lim) { labs[j].y = lim; }
    }
    return labs.map(function (lb) {
      return '<text class="aclab" x="' + x + '" y="' + lb.y.toFixed(1) + '" style="fill:' + lb.col + '">' + lb.ls.map(function (t, i) { return '<tspan x="' + x + '" dy="' + (i ? 14 : 0) + '">' + esc(t) + '</tspan>'; }).join('') + '</text>';
    }).join('');
  }
  // C2: where the points of the bending chart crowd (closer than 16 units on its time axis) at
  // the start and at the end, the span is drawn again, magnified, with its own time axis
  function crowdWindows(times, t1, plotW) {
    var ts = times.slice().sort(function (a, b) { return a - b; }), n = ts.length, k = function (d) { return d * plotW / (t1 || 1); }, out = [];
    if (n < 3) { return out; }
    var a = 0; while (a + 1 < n && k(ts[a + 1] - ts[a]) < 16) { a += 1; }
    var b = n - 1; while (b - 1 > a && k(ts[b] - ts[b - 1]) < 16) { b -= 1; }
    if (a > 0) { out.push([ts[0], ts[a] + Math.max(0.08 * (ts[a] - ts[0]), 1e-6), 'start']); }
    if (b < n - 1) { out.push([ts[b] - Math.max(0.08 * (ts[n - 1] - ts[b]), 1e-6), ts[n - 1], 'end']); }
    return out;
  }
  function acFrame(p, xt, yt, xl, yl, xfmt, ylY) {
    var s = '<rect class="acfr" x="' + p.l + '" y="' + p.t + '" width="' + p.w + '" height="' + p.h + '"/>';
    yt.forEach(function (v) { var y = p.y(v); s += '<line class="acgl" x1="' + p.l + '" x2="' + (p.l + p.w) + '" y1="' + y.toFixed(1) + '" y2="' + y.toFixed(1) + '"/><text class="actk" x="' + (p.l - 5) + '" y="' + (y + 4).toFixed(1) + '" text-anchor="end">' + esc(sig(v, 3)) + '</text>'; });
    xt.forEach(function (v) { var x = p.x(v); s += '<line class="acax" x1="' + x.toFixed(1) + '" x2="' + x.toFixed(1) + '" y1="' + (p.t + p.h) + '" y2="' + (p.t + p.h + 4) + '"/><text class="actk" x="' + x.toFixed(1) + '" y="' + (p.t + p.h + 16) + '" text-anchor="middle">' + esc(xfmt ? xfmt(v) : sig(v, 3)) + '</text>'; });
    if (yl) { s += '<text class="acat" x="4" y="' + (ylY || p.t - 8) + '">' + esc(yl) + '</text>'; }
    if (xl) { s += '<text class="acat" x="' + (p.l + p.w / 2).toFixed(1) + '" y="' + (p.t + p.h + 32) + '" text-anchor="middle">' + esc(xl) + '</text>'; }
    return s;
  }
  function acPlot(x0, x1, y0, y1, l, t, w, h) {
    return {l: l, t: t, w: w, h: h, x: function (v) { return l + w * (v - x0) / ((x1 - x0) || 1); }, y: function (v) { return t + h - h * (v - y0) / ((y1 - y0) || 1); }};
  }
  function acLine(pts, col, dash, cls, wd) {
    if (pts.length < 2) { return ''; }
    return '<polyline fill="none" stroke="' + col + '" stroke-width="' + (wd || 2) + '"' + (dash ? ' stroke-dasharray="' + dash + '"' : '') + (cls ? ' class="' + cls + '"' : '') + ' points="' + pts.map(function (q) { return q[0].toFixed(1) + ',' + q[1].toFixed(1); }).join(' ') + '"/>';
  }
  function acDot(x, y, col, tip, data, shape) {
    var a = ' class="acpt mark" tabindex="0" data-tip="' + esc(tip) + '"' + Object.keys(data).map(function (k) { return ' data-' + k + '="' + esc(String(data[k])) + '"'; }).join('');
    if (shape === 'square') { return '<rect' + a + ' x="' + (x - 3.4).toFixed(1) + '" y="' + (y - 3.4).toFixed(1) + '" width="6.8" height="6.8" fill="' + col + '"/>'; }
    return '<circle' + a + ' cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="3.6" fill="' + col + '"/>';
  }
  function acKey(items) {
    return '<ul class="ackey">' + items.map(function (k) {
      var mk = k.shape === 'square' ? '<rect x="10" y="2" width="6" height="6" fill="' + k.col + '"/>' : k.shape === 'circle' ? '<circle cx="13" cy="5" r="3" fill="' + k.col + '"/>' : '';
      return '<li><svg viewBox="0 0 26 10" width="26" height="10" aria-hidden="true"><line x1="1" y1="5" x2="25" y2="5" stroke="' + k.col + '" stroke-width="2"' + (k.dash ? ' stroke-dasharray="' + k.dash + '"' : '') + '/>' + mk + '</svg>' + esc(k.label) + '</li>';
    }).join('') + '</ul>';
  }
  function acPhaseMarks(p, phases, t0, t1, yText, group) {
    // dashed phase boundaries; a name where its phase is wide enough, else one name for a run
    var s = '', runs = [], cur = [];
    phases.forEach(function (ph) {
      var a = Math.max(ph.start, t0), b = Math.min(ph.end, t1);
      if (b <= a) { return; }
      if (ph.start > t0) { var x = p.x(ph.start); s += '<line class="acpb" x1="' + x.toFixed(1) + '" x2="' + x.toFixed(1) + '" y1="' + p.t + '" y2="' + (p.t + p.h) + '"/>'; }
      var wide = !group || p.x(b) - p.x(a) >= 6.4 * ph.name.length + 8;
      if (wide) { if (cur.length) { runs.push(cur); cur = []; } runs.push([{a: a, b: b, n: ph.name}]); } else { cur.push({a: a, b: b, n: ph.name}); }
    });
    if (cur.length) { runs.push(cur); }
    var placed = [];
    runs.forEach(function (g, i) {
      var n = g.length === 1 ? g[0].n : (i === 0 && g[0].a <= t0 ? 'start' : i === runs.length - 1 && g[g.length - 1].b >= t1 ? 'end' : g[0].n + ' to ' + g[g.length - 1].n);
      var wd = 6.4 * n.length, cx = (p.x(g[0].a) + p.x(g[g.length - 1].b)) / 2, lo = Math.min(Math.max(cx - wd / 2, p.l), p.l + p.w - wd), row = 0;
      while (placed.some(function (q) { return q.r === row && lo < q.b + 6 && lo + wd > q.a - 6; })) { row += 1; }
      placed.push({a: lo, b: lo + wd, r: row});
      s += '<text class="acph" x="' + lo.toFixed(1) + '" y="' + (yText + 13 * row) + '">' + esc(n) + '</text>';
    });
    return s;
  }
  function speedPanel(c, t0, t1, W, title, cls, mag) {
    var vmax = Math.max.apply(null, c.points.map(function (q) { return q.v; })) * 1.12 || 1;
    var L = 44, top = 74, H = 110, p = acPlot(t0, t1, 0, vmax, L, top, W - L - 22, H);
    var s = '<text class="acttl" x="4" y="15">' + esc(title) + '</text>';
    (mag || []).forEach(function (m) { s += '<rect class="acmag" x="' + p.x(m[0]).toFixed(1) + '" y="' + p.t + '" width="' + Math.max(3, p.x(m[1]) - p.x(m[0])).toFixed(1) + '" height="' + p.h + '"/>'; });
    s += acFrame(p, ticks(t0, t1, W < 420 ? 3 : 5), ticks(0, vmax, 3), 'time from the start of threading, s', 'exit speed, m/s', function (v) { return sig(v, 4); }, 33);
    s += acPhaseMarks(p, c.phases, t0, t1, 52, !!mag);
    var seg = [];
    c.points.forEach(function (q, i) {
      if (i === 0) { return; }
      var a = c.points[i - 1];
      if (q.t < t0 || a.t > t1) { return; }
      [Math.max(a.t, t0), Math.min(q.t, t1)].forEach(function (t) { var v = q.t === a.t ? q.v : a.v + (q.v - a.v) * (t - a.t) / (q.t - a.t); seg.push([p.x(t), p.y(v)]); });
    });
    s += acLine(seg, 'var(--ac-line)', '', '', 2.2);
    c.points.forEach(function (q) { if (q.t >= t0 && q.t <= t1) { s += acDot(p.x(q.t), p.y(q.v), 'var(--ac-line)', q.tip, {t: q.t, v: q.v, s: cls}); } });
    return '<svg class="acs" viewBox="0 0 ' + W + ' ' + (top + H + 40) + '" role="group" aria-label="' + esc(title) + '">' + s + '</svg>';
  }
  function timelineChart(c) {
    if (!c) { return ''; }
    var W = acW(), whole = speedPanel(c, 0, c.total_s, W, 'The whole coil: ' + c.total_words, 'whole', c.windows || []);
    if (!c.windows) { return '<div class="acfig" data-chart="timeline">' + whole + '</div>'; }
    var w2 = W < 600 ? W : Math.floor((W - 16) / 2);
    return '<div class="acfig" data-chart="timeline">' + whole + '<p class="small soft">The shaded strips are drawn again below, magnified, each with its own time axis: ' + esc(c.window_words.join(' and ')) + '.</p><div class="acpair">' +
      speedPanel(c, c.windows[0][0], c.windows[0][1], w2, 'Start, magnified: ' + c.window_words[0], 'start') +
      speedPanel(c, c.windows[1][0], c.windows[1][1], w2, 'End, magnified: ' + c.window_words[1], 'end') + '</div></div>';
  }
  function crownChart(e) {
    if (!e.formed) { return '<p class="acnot"><b>' + esc(cap(e.end_words)) + '</b>: not formed, not drawn: ' + esc(e.reason) + '.</p>'; }
    var W = acW(), R = acR(W), L = 50, top = 74, H = 160, t1 = e.t_end || 1;
    var p = acPlot(0, t1, e.span_kn[0], e.span_kn[1], L, top, W - L - R, H);
    var times = []; e.levels.forEach(function (lv) { lv.points.forEach(function (q) { if (q.v !== null && times.indexOf(q.t) < 0) { times.push(q.t); } }); });
    var wins = crowdWindows(times, t1, p.w);
    var s = '<text class="acttl" x="4" y="15">' + esc(cap(e.end_words)) + '</text>';
    wins.forEach(function (m) { s += '<rect class="acmag" x="' + p.x(m[0]).toFixed(1) + '" y="' + p.t + '" width="' + Math.max(3, p.x(m[1]) - p.x(m[0])).toFixed(1) + '" height="' + p.h + '"/>'; });
    s += acFrame(p, [], ticks(e.span_kn[0], e.span_kn[1], 4), null, 'bending for a flat strip, kN per chock', null, 33);
    s += acPhaseMarks(p, e.phases, 0, t1, 52, true);
    e.range_drawn.forEach(function (r) {
      var y = p.y(r.kn);
      s += '<line class="acrg" x1="' + p.l + '" x2="' + (p.l + p.w) + '" y1="' + y.toFixed(1) + '" y2="' + y.toFixed(1) + '"/><text class="acrgt" x="' + (p.l + p.w - 4) + '" y="' + (y + (r.which === 'upper' ? 14 : -5)).toFixed(1) + '" text-anchor="end">' + esc(r.which + ' end of the bender range, ' + sig(r.kn, 3) + ' kN') + '</text>';
    });
    var key = [], labs = [];
    e.levels.forEach(function (lv, i) {
      var col = AC_COL[i % 2], sh = i % 2 ? 'square' : 'circle', run = [], runs = [];
      lv.points.forEach(function (q) { if (q.v === null) { runs.push(run); run = []; return; } run.push(q); });
      runs.push(run);
      runs.forEach(function (r) {
        s += acLine(r.map(function (q) { return [p.x(q.t), p.y(q.v / 1e3)]; }), col, AC_DASH[i % 2]);
        r.forEach(function (q) { s += acDot(p.x(q.t), p.y(q.v / 1e3), col, q.tip, {t: q.t, v: q.v, s: lv.id}, sh); });
      });
      var last = lv.points.filter(function (q) { return q.v !== null; }).pop();
      if (last) { labs.push({text: lv.name, y: p.y(last.v / 1e3), col: col}); }
      key.push({label: 'bending for a flat strip, ' + lv.name, col: col, dash: AC_DASH[i % 2], shape: sh});
    });
    if (R > 100) { s += acEndLabels(labs, p.l + p.w + 8, p.t, p.t + p.h, R - 14); }
    // the crown on its own small panel
    var cv = e.crown_line.map(function (q) { return q.v * 1e6; }), chi = Math.max.apply(null, cv.concat([0])) * 1.1 || 1;
    var cp = acPlot(0, t1, Math.min.apply(null, cv.concat([0])), chi, L, top + H + 26, W - L - R, 64);
    e.phases.forEach(function (ph) { if (ph.start > 0) { var x = cp.x(ph.start); s += '<line class="acpb" x1="' + x.toFixed(1) + '" x2="' + x.toFixed(1) + '" y1="' + cp.t + '" y2="' + (cp.t + cp.h) + '"/>'; } });
    s += acFrame(cp, ticks(0, t1, W < 420 ? 3 : 5), ticks(0, chi, 2), 'time from the start of threading, s', 'roll crown, µm', function (v) { return sig(v, 4); }, cp.t - 7);
    s += acLine(e.crown_line.map(function (q) { return [cp.x(q.t), cp.y(q.v * 1e6)]; }), 'var(--free)', '', 'accrl', 1.6);
    e.crown_points.forEach(function (q) { s += acDot(cp.x(q.t), cp.y(q.v * 1e6), 'var(--free)', q.tip, {t: q.t, v: q.v, s: 'crown'}); });
    if (R > 100) { var lc = e.crown_line[e.crown_line.length - 1]; if (lc) { s += acEndLabels([{text: 'roll crown', y: cp.y(lc.v * 1e6), col: 'var(--free)'}], cp.l + cp.w + 8, cp.t, cp.t + cp.h, R - 14); } }
    key.push({label: 'roll crown (line: every recorded time; points: the times of the table)', col: 'var(--free)', shape: 'circle'});
    if (e.range_drawn.length) { key.push({label: 'the bender range you entered, where it is in sight', col: 'var(--ink)', dash: '8 3'}); }
    var mag = '';
    if (wins.length) {
      var w2 = W < 600 ? W : Math.floor((W - 16) / 2);
      mag = '<p class="small soft">The shaded strips, where the points lie close together, are drawn again below, magnified, each with its own time axis.</p><div class="acpair">' +
        wins.map(function (m) { return crownMag(e, m, w2); }).join('') + '</div>';
    }
    return '<div class="acfig" data-chart="crown" data-end="' + esc(e.end) + '"><svg class="acs" viewBox="0 0 ' + W + ' ' + (cp.t + cp.h + 40) + '" role="group" aria-label="' + esc('bending for a flat strip and roll crown against time, ' + e.end_words) + '">' + s + '</svg>' + mag + acKey(key) +
      (e.range_stated.length ? '<p class="small soft">' + esc(e.range_stated.join(' ')) + '</p>' : '') + '</div>';
  }
  // one magnified span of the bending chart: both estimates, the same points, their own time axis
  function crownMag(e, m, W) {
    var t0 = m[0], t1 = m[1], L = 50, top = 40, H = 120;
    var vals = [];
    e.levels.forEach(function (lv) { lv.points.forEach(function (q) { if (q.v !== null && q.t >= t0 && q.t <= t1) { vals.push(q.v / 1e3); } }); });
    var lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals);
    if (!(hi > lo)) { lo -= 1; hi += 1; }
    var pad = (hi - lo) * 0.12, p = acPlot(t0, t1, lo - pad, hi + pad, L, top, W - L - 22, H);
    var title = (m[2] === 'start' ? 'Start, magnified: ' : 'End, magnified: ') + sig(t0, 4) + ' to ' + sig(t1, 4) + ' s';
    var s = '<text class="acttl" x="4" y="15">' + esc(title) + '</text>';
    s += acFrame(p, ticks(t0, t1, W < 420 ? 3 : 4), ticks(lo - pad, hi + pad, 3), 'time from the start of threading, s', 'kN per chock', function (v) { return sig(v, 4); }, 31);
    e.levels.forEach(function (lv, i) {
      var col = AC_COL[i % 2], sh = i % 2 ? 'square' : 'circle', seg = [];
      lv.points.forEach(function (q) { if (q.v !== null && q.t >= t0 && q.t <= t1) { seg.push(q); } });
      s += acLine(seg.map(function (q) { return [p.x(q.t), p.y(q.v / 1e3)]; }), col, AC_DASH[i % 2]);
      seg.forEach(function (q) { s += acDot(p.x(q.t), p.y(q.v / 1e3), col, q.tip, {t: q.t, v: q.v, s: lv.id, w: m[2]}, sh); });
    });
    return '<svg class="acs" viewBox="0 0 ' + W + ' ' + (top + H + 40) + '" role="group" aria-label="' + esc('bending for a flat strip, ' + title + ', ' + e.end_words) + '">' + s + '</svg>';
  }
  function tailChart(e) {
    if (!e.formed) { return '<p class="acnot"><b>' + esc(cap(e.end_words)) + '</b>: not drawn, ' + esc(e.reason) + '.</p>'; }
    var vals = [0];
    e.responses.forEach(function (r) { r.points.concat(r.linear).forEach(function (q) { vals.push(100 * q.v); }); });
    if (e.tolerance_fraction) { vals.push(100 * e.tolerance_fraction); }
    var hi = Math.max.apply(null, vals) * 1.12 || 1, lo = Math.min.apply(null, vals);
    var W = acW(), R = acR(W), L = 46, top = 46, H = 160, p = acPlot(0, 100, lo, hi, L, top, W - L - R, H);
    var s = '<text class="acttl" x="4" y="15">' + esc(cap(e.end_words)) + '</text>';
    s += acFrame(p, [0, 25, 50, 75, 100], ticks(lo, hi, 4), 'entry tension, % of its run value', 'exit gauge change, % (thicker above 0)', null, 33);
    if (e.tolerance_fraction) {
      var y = p.y(100 * e.tolerance_fraction);
      s += '<line class="actol" x1="' + p.l + '" x2="' + (p.l + p.w) + '" y1="' + y.toFixed(1) + '" y2="' + y.toFixed(1) + '"/><text class="actolt" x="' + (p.l + p.w - 4) + '" y="' + (y - 5).toFixed(1) + '" text-anchor="end">' + esc(e.tolerance_words) + '</text>';
    }
    var key = [], labs = [];
    e.responses.forEach(function (r, i) {
      var col = AC_COL[i % 2], sh = i % 2 ? 'square' : 'circle';
      s += acLine(r.points.map(function (q) { return [p.x(100 * q.f), p.y(100 * q.v)]; }), col);
      s += acLine(r.linear.map(function (q) { return [p.x(100 * q.f), p.y(100 * q.v)]; }), col, '2 3', 'aclin', 1.3);
      r.points.forEach(function (q) { s += acDot(p.x(100 * q.f), p.y(100 * q.v), col, q.tip, {f: q.f, v: q.v, s: r.id}, sh); });
      var last = r.points.reduce(function (a, q) { return !a || q.f > a.f ? q : a; }, null);
      if (last) { labs.push({text: r.name, y: p.y(100 * last.v), col: col}); }
      key.push({label: 're-solved, ' + r.name, col: col, shape: sh});
    });
    if (R > 100) { s += acEndLabels(labs, p.l + p.w + 8, p.t, p.t + p.h, R - 14); }
    if (e.responses.some(function (r) { return r.linear.length; })) { key.push({label: 'dotted: the gauge budget\'s linear estimate, in the colour of its response', col: 'var(--soft)', dash: '2 3'}); }
    if (e.tolerance_fraction) { key.push({label: 'the product\'s thickness tolerance', col: 'var(--out)', dash: '8 3'}); }
    return '<div class="acfig" data-chart="tail" data-end="' + esc(e.end) + '"><svg class="acs" viewBox="0 0 ' + W + ' ' + (top + H + 40) + '" role="group" aria-label="' + esc('tail: exit gauge change against the entry tension, ' + e.end_words) + '">' + s + '</svg>' + acKey(key) + '</div>';
  }
  function cap(t) { return t ? t.charAt(0).toUpperCase() + t.slice(1) : ''; }

  // ------------------------------------------------------------------ the card
  function acTable(t) {
    if (!t || !t.rows.length) { return ''; }
    return '<div class="actabw"><table class="actab"><thead><tr>' + t.head.map(function (x) { return '<th scope="col">' + esc(x) + '</th>'; }).join('') + '</tr></thead><tbody>' +
      t.rows.map(function (r) { return '<tr>' + r.map(function (c, i) { return '<td data-label="' + esc(t.head[i]) + '">' + esc(c) + '</td>'; }).join('') + '</tr>'; }).join('') + '</tbody></table></div>';
  }
  function needsHtml(needs) {
    if (!needs || !needs.length) { return ''; }
    return '<ul class="acneeds">' + needs.map(function (n) {
      return '<li>Needs: “' + esc(n.wording) + '” <button type="button" class="btn link" data-goto="' + esc(n.question) + '">Go to this question</button></li>';
    }).join('') + '</ul>';
  }
  function acBlock(b) {
    return '<div class="acblk">' + (b.title ? '<p class="acbt">' + esc(b.title) + '</p>' : '') + needsHtml(b.needs) +
      (b.sentences && b.sentences.length ? '<ul class="small">' + b.sentences.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>' : '') +
      (b.table && b.table.rows.length ? '<details class="actd"><summary>The table, row by row (' + b.table.rows.length + ' rows)</summary>' + acTableBlock(b.table) + '</details>' : '') + '</div>';   // SPEC28 package 9 (T4)
  }
  function acLineHtml(l, pass) {
    var open = S.acOpen && S.acOpen[pass + ':' + l.id];
    // interface review package 2 (C1): the closed row says one fact; the whole sentence opens
    // with the row
    return '<li class="acrow r-' + l.kind + '" data-line="' + esc(l.id) + '"><details class="acdet" data-acline="' + esc(pass + ':' + l.id) + '"' + (open ? ' open' : '') + '><summary><span class="acs1">' + chip(l.kind, l.words) + '<b>' + esc(l.title) + '</b></span>' +
      '<span class="act' + (l.fact ? ' fact' : '') + '">' + esc(l.fact || l.text) + '</span></summary><div class="acbody">' + (l.fact ? '<p class="aclong">' + esc(l.text) + '</p>' : '') + needsHtml(l.needs) +
      (l.sentences.length ? '<ul class="small">' + l.sentences.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>' : '') +
      l.blocks.map(acBlock).join('') + '</div></details></li>';
  }
  function alongCard(sum) {
    var v = sum.along_coil_view;
    if (!v || !v.available) { return ''; }
    var h = '<section class="card setup-card along" id="along-coil"><h2>Along the coil</h2><p class="stmt">' + esc(v.statement) + '</p>';
    if (v.failed) { return h + '<p class="banner">' + esc(v.reason) + '</p>' + oosHtml(v) + '</section>'; }
    h += recipeStatesFold(sum);              // SPEC27 package 7: the card's first fold
    h += '<p class="small soft">' + esc(v.ramp_sentence) + '</p>';
    var many = v.passes.length > 1;
    v.passes.forEach(function (p) {
      if (many) { h += '<h3 class="pname">' + esc(p.pass_name) + '</h3>'; } else { h += '<p class="small lab2">' + esc(p.pass_name) + '</p>'; }
      h += '<ul class="acl">' + p.lines.map(function (l) { return acLineHtml(l, p.label); }).join('') + '</ul>';
    });
    h += '<p class="legend2">' + v.legend.map(function (l) { return chip(l.kind, l.words); }).join(' ') + '</p>';
    if (v.ends_note && ENDS.shown) {
      // the box is on the page already (finding 7): one line here, this card's own note folded
      h += endsRef() + '<details class="more"><summary>Friction against speed, on this card</summary><p class="small">' + esc(v.ends_note) + '</p>' + (v.entered_law ? '<p class="small">' + esc(v.entered_law) + '</p>' : '') + '</details>';
    } else if (v.ends_note) {
      ENDS.shown = true;
      h += '<div class="ends" id="friction-ends"><p><strong>' + esc(v.ends_heading || '') + '</strong> ' + esc(v.ends_note) + '</p>' + (v.entered_law ? '<p>' + esc(v.entered_law) + '</p>' : '') + '</div>';
    }
    // SPEC28 package 10: the charts are drawn by the ECharts adapter (06g_echarts.js) from their
    // descriptions; the time charts of one pass share a read-out (group); a chart not formed keeps
    // its sentence. Summaries stored before package 8 carry no description: today's drawing.
    v.passes.forEach(function (p, pi) {
      var c = p.charts, pre = many ? p.short + ': ' : '', grp = 'along-' + pi;
      var described = function (e) { return !!(e && e.chart_id && e.series); };
      if (c.timeline) {
        h += '<h3 class="acch">' + esc(pre + v.chart_titles.timeline) + '</h3><p class="howto">How to read this: ' + esc(v.how_to_read.timeline) + '</p>' +
          (described(c.timeline) ? ecAlong(c.timeline, 'timeline', grp, function () { return timelineChart(c.timeline); }) : timelineChart(c.timeline));
      }
      if (c.crown.length) {
        h += '<h3 class="acch">' + esc(pre + v.chart_titles.crown) + '</h3><p class="howto">How to read this: ' + esc(v.how_to_read.crown) + '</p>' + c.crown.map(function (e) {
          if (!e.formed || !described(e)) { return crownChart(e); }
          return '<div class="acfig" data-chart="crown" data-end="' + esc(e.end) + '"><p class="acbt">' + esc(cap(e.end_words)) + '</p>' + ecAlong(e, 'crown', grp, function () { return crownChart(e); }) +
            (e.range_stated.length ? '<p class="small soft">' + esc(e.range_stated.join(' ')) + '</p>' : '') + '</div>';
        }).join('');
      }
      if (c.tail.length) {
        h += '<h3 class="acch">' + esc(pre + v.chart_titles.tail) + '</h3><p class="howto">How to read this: ' + esc(v.how_to_read.tail) + '</p>' + c.tail.map(function (e) {
          if (!e.formed || !described(e)) { return tailChart(e); }
          return '<div class="acfig" data-chart="tail" data-end="' + esc(e.end) + '"><p class="acbt">' + esc(cap(e.end_words)) + '</p>' + ecAlong(e, 'tail', null, function () { return tailChart(e); }) + '</div>';
        }).join('');
      }
    });
    h += '<details class="more"><summary>The values the coil run used, and the limits of this part</summary><ul class="small">' + v.inputs.concat(v.film ? [v.film] : []).concat(v.limitations).map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></details>';
    return h + oosHtml(v) + '</section>';
  }
  function oosHtml(v) {
    return '<div class="oos" id="along-oos"><p class="lab2">Not covered along the coil:</p><ul class="small">' + v.out_of_scope.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></div>';
  }
