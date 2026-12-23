  // ------------------------------------------------------------------ glossary: first use per screen
  // Technical terms carry a plain-word tooltip the first time they appear on a screen; the
  // terms and meanings are band_plain.GLOSSARY (one source), sent with /api/meta.
  var glossUsed = {};
  function resetGloss() { glossUsed = {}; }
  function gloss(text) {
    var out = esc(text);
    if (!M || !M.glossary) { return out; }
    Object.keys(M.glossary).sort(function (a, b) { return b.length - a.length; }).forEach(function (term) {
      if (glossUsed[term]) { return; }
      var re = new RegExp('(^|[^\\w-])(' + term.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + 's?)(?![\\w-])', 'i');
      var m = re.exec(out);
      if (!m || /<[^>]*$/.test(out.slice(0, m.index + m[1].length))) { return; }
      glossUsed[term] = true;
      var at = m.index + m[1].length, word = m[2];
      var tip = esc(term + ': ' + M.glossary[term]);
      out = out.slice(0, at) + '<span class="term mark" tabindex="0" data-tip="' + tip + '" aria-label="' + esc(word) + ' (' + esc(M.glossary[term]) + ')">' + word + '</span>' + out.slice(at + word.length);
    });
    return out;
  }

  // ------------------------------------------------------------------ chart helpers
  // Every chart is drawn from its spec (band_plain): each series ("mark") has one shape, fill,
  // colour and line style, used for the chart AND its legend by the same function; reference
  // lines and ranges are neutral; the axes carry their titles with units; the legend lists only
  // the marks that are not labelled on the chart. Focusable marks give the exact value (hover,
  // keyboard focus, tap); "The same as a list" is the text alternative.
  var COL = {blue: 'var(--blue)', orange: 'var(--orange)', purple: 'var(--purple)', neutral: 'var(--soft)'};
  var DASH = {solid: '', dashed: '7 4', dotted: '2 3'};
  // the flatness roll chart of the printed page has no card spec: the same marks as the card
  var ZONE_MARKS = {zone_shows: {id: 'zone_shows', label: 'zone that would show', shape: 'bar', fill: 'solid', colour: 'blue', line: 'solid'},
    zone_not: {id: 'zone_not', label: 'zone that would probably not show', shape: 'bar', fill: 'open', colour: 'blue', line: 'solid'},
    profile: {id: 'profile', label: 'modelled flatness', shape: 'line', fill: 'solid', colour: 'orange', line: 'solid'}};
  function markG(inner, tip) {
    return '<g class="mark" tabindex="0" aria-label="' + esc(tip) + '" data-tip="' + esc(tip) + '">' + inner + '</g>';
  }
  function markOf(c, id) {
    var m = ((c && c.marks) || []).filter(function (x) { return x.id === id; })[0];
    return m || ZONE_MARKS[id] || {id: id, label: id, shape: 'circle', fill: 'solid', colour: 'blue', line: 'solid'};
  }
  function paint(m) {
    var col = COL[m.colour] || COL.blue;
    if (m.shape === 'line') { return ' fill="none" stroke="' + col + '" stroke-width="2.4"' + (DASH[m.line] ? ' stroke-dasharray="' + DASH[m.line] + '"' : ''); }
    if (m.fill === 'open') { return ' fill="var(--card)" stroke="' + col + '" stroke-width="2"'; }
    return ' fill="' + col + '"' + (m.shape === 'bar' ? '' : ' stroke="var(--card)" stroke-width="1.5"');
  }
  // one mark at (x, y): the chart and the legend both draw it with this
  function glyph(m, x, y) {
    var tag = ' class="glyph" data-mark="' + esc(m.id) + '"' + paint(m), r = 5;
    if (m.shape === 'diamond') { r = 6; return '<path' + tag + ' d="M' + x + ' ' + (y - r) + 'L' + (x + r) + ' ' + y + 'L' + x + ' ' + (y + r) + 'L' + (x - r) + ' ' + y + 'Z"/>'; }
    if (m.shape === 'square') { return '<rect' + tag + ' x="' + (x - r) + '" y="' + (y - r) + '" width="' + 2 * r + '" height="' + 2 * r + '"/>'; }
    if (m.shape === 'line') { return '<line' + tag + ' x1="' + (x - 11) + '" x2="' + (x + 11) + '" y1="' + y + '" y2="' + y + '"/>'; }
    if (m.shape === 'bar') { return '<rect' + tag + ' x="' + (x - 8) + '" y="' + (y - 5) + '" width="16" height="10"/>'; }
    return '<circle' + tag + ' cx="' + x + '" cy="' + y + '" r="' + r + '"/>';
  }
  function barRect(m, x, y, w, h) { return '<rect class="glyph" data-mark="' + esc(m.id) + '"' + paint(m) + ' x="' + x + '" y="' + y + '" width="' + Math.max(1, w) + '" height="' + Math.max(1, h) + '"/>'; }
  // the legend: the marks the spec lists, each drawn by glyph(), wrapped to the width
  function chartLegend(c, w, y0) {
    var ids = (c && c.legend) || [];
    if (!ids.length) { return {s: '', h: 0}; }
    var x = 4, y = y0 + 9, s = '<g class="legend" role="list" aria-label="Legend">';
    ids.forEach(function (id) {
      var m = markOf(c, id), tw = 30 + String(m.label).length * 6.5;
      if (x > 4 && x + tw > w) { x = 4; y += 20; }
      s += '<g class="legend-item" role="listitem" data-mark="' + esc(id) + '">' + glyph(m, x + 11, y) + '<text x="' + (x + 27) + '" y="' + (y + 4) + '" font-size="12">' + esc(m.label) + '</text></g>';
      x += tw + 14;
    });
    return {s: s + '</g>', h: y - y0 + 18};
  }
  function axisWords(a) { return a ? a.title + (a.unit ? ', ' + a.unit : a.dimensionless ? ' (no unit)' : '') : ''; }
  // the x title under the ticks, wrapped; returns {s, h}
  function xTitle(c, y, w) {
    var t = axisWords(c && c.x_axis);
    if (!t) { return {s: '', h: 0}; }
    return {s: wrapText(4, y, t, w - 8, 'class="axis-title" data-axis="x"'), h: wrapLines(t, w - 8).length * 14.4};
  }
  function refLine(x1, y1, x2, y2, id) { return '<line class="ref" data-ref="' + esc(id) + '" x1="' + x1 + '" x2="' + x2 + '" y1="' + y1 + '" y2="' + y2 + '"/>'; }
  function svgOpen(w, h, label) { return '<svg viewBox="0 0 ' + w + ' ' + Math.ceil(h) + '"' + dwAttr(CUR_KEY, w) + ' role="group" aria-label="' + esc(label) + '">'; }
  function ticks(lo, hi, n) {
    var step = Math.pow(10, Math.floor(Math.log10((hi - lo) / n)));
    [1, 2, 2.5, 5, 10].some(function (k) { if ((hi - lo) / (step * k) <= n) { step *= k; return true; } return false; });
    var out = []; for (var t = Math.ceil(lo / step) * step; t <= hi + 1e-12; t += step) { out.push(Number(t.toFixed(10))); }
    return out;
  }
  var CUR_KEY = null;                          // the card a chart is drawn for (its width key)
  function chartWidth() { return drawW(CUR_KEY); }
  // words in a chart, broken into lines that fit maxW (about 6.4 px a character at 12 px)
  function wrapLines(text, maxW, px) {
    var n = Math.max(8, Math.floor(maxW / ((px || 12) * 0.54))), out = [], cur = '';
    String(text).split(' ').forEach(function (word) {
      if (cur && (cur + ' ' + word).length > n) { out.push(cur); cur = word; } else { cur = cur ? cur + ' ' + word : word; }
    });
    if (cur) { out.push(cur); }
    return out;
  }
  function wrapText(x, y, text, maxW, attrs, px) {
    var ls = wrapLines(text, maxW, px);
    return '<text x="' + x + '" y="' + y + '" font-size="' + (px || 12) + '" ' + (attrs || '') + '>' + ls.map(function (t, i) { return '<tspan x="' + x + '" dy="' + (i ? 1.2 * (px || 12) : 0) + '">' + esc(t) + '</tspan>'; }).join('') + '</text>';
  }
  // row labels of a chart with one row per pass or record: up to two lines, right-aligned
  // (a "(…)" note goes on its own line; each row is as tall as its label needs)
  function rowLabels(rows, lw, base) {
    var tops = [], hs = [], y = 0;
    var ls = rows.map(function (r) {
      var t = String(r.label || ''), k = t.indexOf(' (');
      var l = k > 0 && t.length * 6.5 > lw - 10 ? [t.slice(0, k)].concat(wrapLines(t.slice(k + 1), lw - 10, 12)) : wrapLines(t, lw - 10, 12);
      return l.slice(0, 4);
    });
    ls.forEach(function (l) { var h = Math.max(base || 24, 10 + 14 * l.length); tops.push(y); hs.push(h); y += h; });
    return {lines: ls, tops: tops, hs: hs, total: y};
  }
  function rowLabel(lines, x, yMid, soft) {
    var y = yMid + 4 - (lines.length - 1) * 7;
    return '<text x="' + x + '" y="' + y + '" font-size="12" text-anchor="end"' + (soft ? ' class="softtext"' : '') + '>' + lines.map(function (t, i) { return '<tspan x="' + x + '" dy="' + (i ? 14 : 0) + '">' + esc(t) + '</tspan>'; }).join('') + '</text>';
  }




  // friction from each measured quantity, with the range its measuring error allows








  // the mill's data sheet (SPEC23 package 11): one row per pass, one column per limit; each cell
  // a bar of the room left to the limit (right of the cell's middle line) or how far the pass
  // goes past it (left), a share of the limit capped at 100 %; a dash: not checked
  function limitsGrid(c) {
    var w = Math.min(860, chartWidth()), lw = Math.round(Math.min(200, Math.max(96, w * 0.27)));
    var n = c.columns.length, cw = (w - lw - 6) / Math.max(1, n);
    var rl = rowLabels(c.rows, lw, 30);
    // package 5: column heads at 12 px; where a word of a head does not fit its column (a
    // phone), the heads are numbers and the key under the chart names them (direct labels
    // otherwise)
    var px = 12, narrow = c.columns.some(function (col) { return col.short.split(' ').some(function (wd) { return wd.length * px * 0.56 > cw - 2; }); });
    var hdr = c.columns.map(function (col, j) { return narrow ? [String(j + 1)] : wrapLines(col.short, cw - 2, px); });
    var hh = 8 + 14 * Math.max.apply(null, hdr.map(function (l) { return l.length; }).concat([1]));
    var lg = chartLegend(c, w, 0), top = lg.h + 12 + hh, yb = top + rl.total;
    var s = lg.s, mk = {};
    ['within', 'close', 'outside'].forEach(function (k) { mk[k] = markOf(c, k); });
    c.columns.forEach(function (col, j) {
      var xm = lw + j * cw + cw / 2;
      s += '<text x="' + xm + '" y="' + (lg.h + 20) + '" font-size="' + px + '" text-anchor="middle" class="colhead"' + (narrow ? ' font-weight="700"' : '') + '>' + hdr[j].map(function (t, i) { return '<tspan x="' + xm + '" dy="' + (i ? 14 : 0) + '">' + esc(t) + '</tspan>'; }).join('') + '</text>';
      // the column's limit line, broken behind the dash of a cell with no value (package 6 fix:
      // never "-|-"); a column where every row has a value keeps one continuous line
      var y0 = top - 4;
      c.rows.forEach(function (r, i) {
        var cell = r.cells[j];
        if (!cell || (cell['class'] !== 'none' && cell['class'] !== 'not_checked')) { return; }
        var yc = top + rl.tops[i] + rl.hs[i] / 2;
        if (yc - 9 > y0) { s += '<line class="tick" x1="' + xm + '" x2="' + xm + '" y1="' + y0 + '" y2="' + (yc - 9) + '"/>'; }
        y0 = yc + 9;
      });
      if (yb > y0) { s += '<line class="tick" x1="' + xm + '" x2="' + xm + '" y1="' + y0 + '" y2="' + yb + '"/>'; }
      if (!narrow || j === 0) { s += '<text x="' + xm + '" y="' + (yb + 14) + '" font-size="12" text-anchor="' + (narrow ? 'start' : 'middle') + '" class="softtext">' + (narrow ? 'middle line: the limit' : 'limit') + '</text>'; }
    });
    c.rows.forEach(function (r, i) {
      var y = top + rl.tops[i] + rl.hs[i] / 2;
      if (i % 2) { s += '<rect class="rowband" x="' + lw + '" y="' + (top + rl.tops[i]) + '" width="' + (w - lw - 6) + '" height="' + rl.hs[i] + '"/>'; }
      s += rowLabel(rl.lines[i], lw - 8, y);
      r.cells.forEach(function (cell, j) {
        var xm = lw + j * cw + cw / 2, half = cw / 2 - 5;
        // a value not formed for this pass (the screw load outside the pass where the bands
        // show) is not checked either: the dash the note under the chart promises, with the
        // reason in its tooltip
        if (cell['class'] === 'not_checked' || cell['class'] === 'none') {
          s += markG(refLine(xm - 7, y, xm + 7, y, 'not_checked'), cell.tip);
          return;
        }
        var m = mk[cell['class']], f = isNum(cell.fraction) ? Math.max(-1, Math.min(1, cell.fraction)) : 0.5;
        var len = Math.max(3, Math.abs(f) * half), bx = f >= 0 ? xm : xm - len;
        var inner = barRect({id: m.id, shape: 'bar', fill: m.shape === 'diamond' ? 'solid' : m.fill, colour: m.colour}, bx, y - 6, len, 12);
        if (cell['class'] === 'close') { inner += glyph(m, xm + len, y); }
        if (isNum(cell.fraction) && cell.fraction < -1) { inner += '<text x="' + (xm - half - 2) + '" y="' + (y + 4) + '" font-size="12" text-anchor="end" class="softtext" aria-hidden="true">‹</text>'; }
        s += markG(inner, cell.tip);
      });
    });
    var xt = xTitle(c, yb + 32, w), kh = 0;
    if (narrow) {
      // the key of the numbered columns, one per line under the chart
      var ky = yb + 32 + xt.h + 6;
      c.columns.forEach(function (col, j) {
        s += wrapText(4, ky + kh, (j + 1) + ': ' + col.short, w - 8, 'class="colkey"');
        kh += wrapLines((j + 1) + ': ' + col.short, w - 8).length * 14.4;
      });
      kh += 6;
    }
    return svgOpen(w, yb + 22 + xt.h + kh, 'Every pass against the mill data sheet: room to each limit') + s + xt.s + '</svg>';
  }


  // SPEC28 package 10: every chart with axes is drawn by the ECharts adapter (06g_echarts.js); the
  // limits grid stays hand-drawn (a table of margin marks, O25)
  function chartSvg(c) {
    if (!c) { return ''; }
    if (c.type === 'limits_grid') { return limitsGrid(c); }
    return '';
  }

  // SPEC30 package 10: a result made with flat rolls says so once: one line, its tooltip a short
  // explanation (the set-up table's notes and the roll-model card)
  function flatLine(f) {
    if (!f) { return ''; }
    return '<p class="flatline small"><span class="mark flatchip" tabindex="0" data-tip="' + esc(f.tip) + '" aria-label="' + esc(f.line + '. ' + f.tip) + '">' + esc(f.line) + '</span></p>';
  }

  // ------------------------------------------------------------------ the one add-on card pattern
  function addonCard(card, fromStart) {
    var h = '<section class="card addon noprint" id="' + card.id + '"><h2>' + esc(card.title) + '</h2>';
    h += '<p class="takeaway-line">' + gloss(card.takeaway) + '</p>' + (card.basis ? '<p class="small soft cbasis">' + esc(card.basis) + '</p>' : '') + flatLine(card.flat_rolls);
    if (card.left_out) {
      return h + (S.run ? '<button type="button" class="btn" data-rerun="' + S.run.id + '" data-profile="detailed">Run in detail</button>' : '') + '</section>';
    }
    // SPEC28 package 9 (T2): the limits grid with its table controls (06f_tables.js)
    // SPEC28 package 10: the card types moved to ECharts are drawn from the card's chart
    // description (06g_echarts.js); the others keep their drawing until their step
    var moved = !!card.chart && ecCardMoved(card.chart) && !!card.chart_description;
    if (card.chart) { CUR_KEY = 'card-' + card.id; h += '<div class="fig' + (moved ? ' ecwide' : '') + '">' + (card.chart.type === 'limits_grid' ? gridBlock(card.chart) : moved ? ecCard(card) : ecNoChart()) + '</div>'; CUR_KEY = null; }
    if (card.lines && card.lines.length) {
      // SPEC26 package 3: per pass the friction used and where it came from, one short line each
      h += '<ul class="flines">' + card.lines.map(function (l) { return '<li><b>' + esc(l.label) + '</b>: ' + esc(l.line) + '</li>'; }).join('') + '</ul>';
    }
    h += '<p class="howto">' + gloss(card.how_to_read) + '</p>' + meaningBlock(card);
    if (card.caveat) { h += '<p class="warnline">' + gloss(card.caveat) + '</p>'; }
    // one fold: the details, then the chart as a list (its text alternative)
    h += '<details class="more"' + (moved ? ' data-ec-cardlist="' + esc(card.id) + '"' + (ecLib() ? '' : ' open') : '') + '><summary>' + (card.details.length ? 'Details, and the chart as a list' : 'The chart as a list') + '</summary>' +
      (card.details.length ? '<ul class="small">' + card.details.map(function (d) { return '<li>' + gloss(d) + '</li>'; }).join('') + '</ul>' : '') +
      (card.details.length ? '<p class="small"><strong>The chart as a list</strong></p>' : '') + '<ul class="small">' + card.text_alternative.map(function (d) { return '<li>' + esc(d) + '</li>'; }).join('') + '</ul></details>';
    return h + '<p class="small soft">' + (card.source_words ? esc(card.source_words) : fromStart ? 'From the starting point: "' + esc(card.group_title) + '" in step 3 is not filled in.' : 'From "' + esc(card.group_title) + '" in step 3.') + '</p></section>';
  }
  // the short "what this means for the mill" block of the roll-model card (at most four lines)
  function meaningBlock(card) {
    if (!card.meaning || !card.meaning.length) { return ''; }
    return '<div class="meaning"><p class="meaning-h">What this means for the mill</p><ul>' + card.meaning.map(function (m) { return '<li>' + esc(m) + '</li>'; }).join('') + '</ul></div>';
  }
  function addonCards(sum) {
    var cards = sum.addon_cards || [], by = {};
    cards.forEach(function (c) { by[c.id] = c; });
    // a group the person did not fill in, whose cards show because the starting point carries
    // the data, comes after what they added and says where it comes from
    var h = addonSplit(sum).added.concat(addonSplit(sum).start).map(function (sec) {
      var open = S.openSections && S.openSections[sec.group], start = sec.in_use === false;
      // SPEC28 5.2: each card is drawn on its own; one that fails is a small card in its place,
      // and the closed heading says so
      var failed = 0, cardsHtml = sec.cards.map(function (id) {
        var c = by[id];
        try { return addonCard(c, start); } catch (err) { CUR_KEY = null; failed += 1; return partFailed(c && c.title ? c.title : id, err); }
      }).join('');
      return '<details class="addon-section card noprint' + (start ? ' from-start' : '') + '" id="sec-' + sec.group + '" data-section="' + sec.group + '"' + (open ? ' open' : '') + '><summary><span class="s-title">' + esc(sec.title) + '</span> <span class="small soft">' +
        sec.cards.length + (sec.cards.length === 1 ? ' card' : ' cards') + (start ? ' · from the starting point' : '') + '</span>' +
        (failed ? '<span class="s-fail">' + (failed === 1 ? 'One card' : failed + ' cards') + ' could not be drawn</span>' : '') + '<span class="s-line">' + esc(sec.summary) + '</span></summary>' +
        cardsHtml + '</details>';
    }).join('');
    // interface review package 2 (A8): what more can be added, as one closed fold
    var mg = sum.addon_more && sum.addon_more.groups;
    if (mg && mg.length) {
      h += '<details class="more quietline noprint" data-more-add="1"><summary>More you can add (' + mg.length + ')</summary><p class="small">Each adds its card to the result when you fill it in under "Add what else you have" in step 3.</p><ul class="small">' +
        mg.map(function (g) { return '<li><b>' + esc(g.title) + '</b>' + (g.in_use ? ' (further choices)' : '') + ': ' + esc(g.what.join('; ')) + '</li>'; }).join('') + '</ul></details>';
    } else if (sum.addon_more && sum.addon_more.text) { h += '<p class="small soft quietline noprint">' + esc(sum.addon_more.text) + '</p>'; }
    return h;
  }

  // the headings of the add-on cards: those of the groups the person filled in, and those shown
  // only because the starting point carries the data (``in_use`` false; a summary stored before
  // the key existed counts every heading as added)
  function addonSplit(sum) {
    var secs = sum.addon_sections || [];
    return {added: secs.filter(function (s) { return s.in_use !== false; }), start: secs.filter(function (s) { return s.in_use === false; })};
  }
  // the index near the top: one link per heading (nothing when there is no heading), under
  // "From what you added" and, apart from it, "From the starting point"
  function addonIndex(sum) {
    var sp = addonSplit(sum);
    function links(secs) {
      return secs.map(function (sec) { return '<a href="#sec-' + sec.group + '" data-open-section="' + sec.group + '">' + esc(sec.title) + '</a>'; }).join('<span class="sep" aria-hidden="true"> · </span>');
    }
    if (!sp.added.length && !sp.start.length) { return ''; }
    return '<nav class="addon-index noprint" aria-label="The add-on cards">' +
      (sp.added.length ? '<p class="ai-row"><span class="small">From what you added:</span> ' + links(sp.added) + '</p>' : '') +
      (sp.start.length ? '<p class="ai-row"><span class="small">From the starting point:</span> ' + links(sp.start) + '</p>' : '') + '</nav>';
  }

  // ------------------------------------------------------------------ the add-on area of step 3
  function addonStatusHtml(gid) {
    var st = (model().addons || {})[gid] || {filled: false, summary: 'not filled in'};
    return '<span class="g-state ' + (st.filled ? 'filled' : 'empty') + '">' + (st.filled ? '<span aria-hidden="true">●</span> ' : '<span aria-hidden="true">○</span> ') + esc(st.summary) + '</span>';
  }
  function addonClearHtml(gid) {
    var st = (model().addons || {})[gid] || {}, g = M.addon_groups.filter(function (x) { return x.id === gid; })[0];
    return st.filled && g ? '<button type="button" class="btn link g-clear" data-clear-group="' + gid + '" aria-label="Clear ' + esc(g.title) + '">Clear</button>' : '';
  }
  function addonCountHtml() {
    var a = model().addons || {}, n = Object.keys(a).filter(function (k) { return a[k].filled; }).length;
    return n ? n + ' of ' + M.addon_groups.length + ' in use' : 'none in use';
  }
  function addonArea() {
    resetGloss();
    var open = S.openMore && S.openMore.addons;
    var h = '<details class="addons" data-more="addons"' + (open ? ' open' : '') + '><summary><span class="a-title">Add what else you have (optional)</span> <span class="small soft" data-view="addoncount">' + addonCountHtml() + '</span></summary>' +
      '<p class="howto">A flatness roll, a gauge, a scan, pass records, oil data, or a model choice: each adds what it would show to the result. None of them changes the shortlist unless a model choice says so.</p><ul class="groups">';
    M.addon_groups.forEach(function (g) {
      var moved = isSetup() ? setupMoved() : [];
      var qs = g.questions.map(function (id) { return Q[id]; }).filter(function (q) { return q && shown(q) && visible(q) && moved.indexOf(q.id) < 0; });
      // plain sub-headings of a long group: a divider before the first shown question of each part
      var sub = {};
      (g.subheadings || []).forEach(function (sh) {
        var first = qs.filter(function (q) { return sh.questions.indexOf(q.id) >= 0; })[0];
        if (first) { sub[first.id] = sh.title; }
      });
      var gopen = S.openGroups && S.openGroups[g.id];
      h += '<li class="addon-group"><details data-group="' + g.id + '"' + (gopen ? ' open' : '') + '><summary><span class="g-title">' + esc(g.title) + '</span><span data-view="addon:' + g.id + '">' + addonStatusHtml(g.id) + '</span></summary>' +
        '<p class="help">' + gloss(g.help) + '</p>' + (g.id === 'roll_drawings' ? '<div data-view="rolloutline">' + VIEWS.rolloutline() + '</div>' : '') + qs.map(function (q) { return (sub[q.id] ? '<p class="subhead" data-subhead="' + esc(sub[q.id]) + '">' + esc(sub[q.id]) + '</p>' : '') + renderQ(q); }).join('') +
        '</details><span data-view="addonclear:' + g.id + '">' + addonClearHtml(g.id) + '</span></li>';
    });
    return h + '</ul></details>';
  }
  function clearGroup(gid) {
    var g = M.addon_groups.filter(function (x) { return x.id === gid; })[0];
    if (!g) { return; }
    g.questions.forEach(function (id) {
      var q = Q[id]; if (!q) { return; }
      if (q.origin_tracked) { S.answers.values[id] = clone(pv(id)); S.answers.origins[id] = 'preset'; }
      else { S.answers.values[id] = null; }
      S.touched[id] = true;
    });
    touch(); render(); checkNow().catch(pageFailed);
    announce(g.title + ': cleared');
  }
