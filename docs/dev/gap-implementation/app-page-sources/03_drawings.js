  // ------------------------------------------------------------------ the strip drawing
  // One drawing for input (place bands, mark nozzles) and for the result (what fits where).
  var W = 1000, ML = 14, MR = 14;
  // drawings are laid out at about their on-screen width, so 12 px text stays 12 px
  // package 5: a drawing (an input drawing, a chart of a result card) is drawn again at the width
  // it is shown at when it is shown narrower than drawn (the column beside the side panel, a
  // fold, a card inside a card), so its text is its size on the screen
  function drawW(key) { var f = key && S.dwFix && S.dwFix[key]; return f || drawW0(); }
  function fitDrawings() {
    var again = false;
    app.querySelectorAll('svg[data-dwkey]').forEach(function (sv) {
      var k = sv.getAttribute('data-dwkey'), want = Number(sv.getAttribute('data-dw')), got = Math.round(sv.getBoundingClientRect().width);
      if (got > 200 && (want - got) / want > 0.01) { S.dwFix = S.dwFix || {}; if (S.dwFix[k] !== got) { S.dwFix[k] = got; again = true; } }
    });
    return again;
  }
  function dwAttr(key, w) { return key ? ' data-dwkey="' + key + '" data-dw="' + Math.round(w) + '"' : ''; }
  function drawW0() { return window.innerWidth < 860 ? Math.max(300, window.innerWidth - 70) :  Math.round(Math.max(320, Math.min(1112, (app.clientWidth || window.innerWidth) - (window.innerWidth < 860 ? 70 : 120)))); }
  var KIND_STYLE = {   // dash pattern + letter: never colour alone
    steady_stripes: {dash: '', letter: 'S', colour: 'var(--orange)'},
    blocked_or_low_level_nozzles: {dash: '6 3', letter: 'N', colour: 'var(--blue)'},
    event_nozzles: {dash: '2 3', letter: 'V', colour: 'var(--blue)'},
    event_stripe_peaks: {dash: '8 3 2 3', letter: 'E', colour: 'var(--orange)'},
    incoming_ridges: {dash: '10 4', letter: 'R', colour: 'var(--soft)'},
    two_tone: {dash: '1 2', letter: 'T', colour: 'var(--soft)'}
  };

  var LETTER_ROWS = 4, LETTER_STEP = 15;   // at most four candidate letters stacked over one place

  function drawStrip(o) {
    W = o.compact ? Math.max(320, Math.round(drawW() / 2 - 30)) : drawW(o.id);
    var barrel = o.barrel || (o.edge * 2 + o.width) || 1.5;
    var sx = (W - ML - MR) / barrel;
    function X(m) { return ML + m * sx; }
    var res = o.result, hasTh = res && res.thermal_profile;
    // the caption under the top label says what the view is (wrapped to the drawing width)
    // SPEC29 package 19: the spacing label reads the blocks of the header ("18 at 26 mm, 22 at
    // 35 mm"), first in the caption, wrapped with it to the drawing width
    var cap = wrapWords((o.spacing ? 'Nozzle ' + o.spacing + '. ' : '') + captionOf(o.rows), Math.max(30, Math.floor((W - ML - MR) / 6.6)));
    // SPEC30 package 12: a header fed from one end gets an arrow at the fed nozzle(s) and short
    // words ("fed here; far end −6.8 %") in a line of its own above the nozzles
    var fd = o.feed || null;
    var off = 15 * cap.length + (fd ? 18 : 0), narrow = W < 600;
    // nozzle row, then the work roll (the fans end on it), then the strip under it
    // candidate letters (result) stack in up to LETTER_ROWS rows over close marks; lay them out
    // first, so the strip moves down by the rows actually used and no letter sits on the roll bar
    // package 5 (A9): rows 15 units apart so stacked letters never touch; on a phone at most two
    // fixed rows; a letter already shown at the same place is not repeated (its box keeps its
    // dash pattern, its tooltip says the letter, the legend explains it); a letter with no free
    // row at its place is left out the same way, never drawn over another
    var letters = [], rowsUsed = 0, maxRows = narrow ? 2 : LETTER_ROWS;
    if (res && res.predicted) {
      res.predicted.forEach(function (p) {
        var lt = (KIND_STYLE[p.kind] || {letter: '?'}).letter;
        p.positions_m.forEach(function (x) {
          var lx = X(x), row = 0;
          if (letters.some(function (q) { return !q.skip && q.l === lt && Math.abs(q.x - lx) < 11; })) { letters.push({x: lx, r: 0, l: lt, skip: true}); return; }
          var taken = function (rw) { return letters.some(function (q) { return !q.skip && q.r === rw && Math.abs(q.x - lx) < 11; }); };
          while (row < maxRows - 1 && taken(row)) { row += 1; }
          // every row taken at this place: the letter is left out rather than drawn over another
          if (taken(row)) { letters.push({x: lx, r: 0, l: lt, skip: true}); return; }
          letters.push({x: lx, r: row, l: lt});
          rowsUsed = Math.max(rowsUsed, row + 1);
        });
      });
    }
    var yN = 38 + off, yRoll = (hasTh ? 146 : 92) + off, RH = 14;
    var yTop = yRoll + RH + 20 + LETTER_STEP * Math.max(0, rowsUsed - 1), yBot = yTop + 84, yRul = yBot + 8, H = yRul + 44 + (narrow ? 16 : 0);
    var s = '<svg viewBox="0 0 ' + W + ' ' + H + '" role="group" aria-label="' + esc(o.label) + '"' +
      (o.id ? ' id="' + o.id + '"' + dwAttr(o.id, W) : '') + ' data-barrel="' + barrel + '" data-edge="' + o.edge +
      '" data-width="' + o.width + '" data-ml="' + ML + '" data-sx="' + sx + '">';
    s += '<defs><pattern id="half" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="4" fill="var(--card)"/>' +
      '<path d="M0 4L4 0" stroke="var(--ink)" stroke-width="1.4"/></pattern>' +
      '<pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">' +
      '<rect width="2" height="6" fill="var(--soft)"/></pattern></defs>';
    // top label and caption, then the work roll as one thin bar of barrel length
    s += '<text x="' + X(0) + '" y="13" font-size="12" class="softtext">Coolant nozzles, numbered from nozzle 1</text>';
    cap.forEach(function (line, k) {
      s += '<text x="' + X(0) + '" y="' + (28 + 15 * k) + '" font-size="12" class="softtext drawcap">' + esc(line) + '</text>';
    });
    s += '<rect class="workroll" x="' + X(0) + '" y="' + yRoll + '" width="' + (barrel * sx) + '" height="' + RH + '" rx="3"/>';
    s += '<text x="' + (X(0) + 6) + '" y="' + (yRoll + 11) + '" font-size="12" class="softtext" style="pointer-events:none">work roll, barrel ' + mmInt(barrel) + '</text>';
    var noz = o.nozzles || [];
    // interface review E1: an input drawing is ONE tab stop (a roving tab stop over its nozzles
    // and bands, in their order across the strip); arrow keys move inside, Escape leaves
    var inter = !!o.interactive, rvItems = [];
    if (inter) {
      noz.forEach(function (n) { rvItems.push({k: 'n' + n.index, x: n.pos}); });
      (o.bands || []).forEach(function (b, i) { rvItems.push({k: 'b' + i, x: b.x}); });
      if (fd) { rvItems.push({k: 'f', x: fd.at_m[0]}); }
      rvItems.sort(function (a, b) { return a.x - b.x; });
    }
    var rvOn = inter && rvItems.length ? (S.rv && S.rv[o.id] && rvItems.some(function (it) { return it.k === S.rv[o.id]; }) ? S.rv[o.id] : rvItems[0].k) : null;
    function rvAttr(k, x) { return ' tabindex="' + (k === rvOn ? '0' : '-1') + '" data-rvk="' + k + '" data-x="' + x.toFixed(1) + '"'; }
    var pitch = noz.length > 1 ? (noz[1].pos - noz[0].pos) * sx : 30;
    var r = Math.max(4, Math.min(10, pitch * 0.32));
    // the spray valves of the flatness control (the engine's grouping), as brackets
    (o.valves || []).forEach(function (v) {
      var xa = X(v.start_m) - r, xb = X(v.end_m) + r, yv = yN - r - 5;
      s += '<path class="valve-bracket" d="M' + xa + ' ' + (yv + 3) + 'L' + xa + ' ' + yv + 'L' + xb + ' ' + yv + 'L' + xb + ' ' + (yv + 3) + '"/>';
    });
    noz.forEach(function (n) {
      var st = n.level <= 0 ? 'blocked' : n.level >= 1 ? 'healthy' : 'weak';
      if (n.level > 0) {
        s += '<path class="spray' + (st === 'weak' ? ' weak' : '') + '" d="M' + X(n.pos) + ' ' + (yN + r) + 'L' +
          (X(n.pos) - pitch * 0.62) + ' ' + yRoll + 'L' + (X(n.pos) + pitch * 0.62) + ' ' + yRoll + 'Z"/>';
      }
    });
    noz.forEach(function (n) {
      var st = n.level === null || n.level === undefined ? 'healthy' : n.level <= 0 ? 'blocked' : n.level >= 1 ? 'healthy' : 'weak';
      var words = 'Nozzle ' + n.number + ': ' + (n.unknown ? 'not checked (the model uses full flow)' : st === 'healthy' ? 'healthy' : st === 'weak' ? 'weak (flow ' + sig(n.level, 2) + ')' : 'blocked') +
        ', at ' + mmInt(n.pos - o.edge) + ' from the strip edge' + (n.events ? '; ' + n.events : '');
      var focus = o.interactive === 'nozzles' ? rvAttr('n' + n.index, X(n.pos)) + ' role="button" data-noz="' + n.index + '"' : inter ? rvAttr('n' + n.index, X(n.pos)) : ' tabindex="0"';
      s += '<g class="noz ' + st + (o.interactive === 'nozzles' ? '' : ' mark') + (inter ? ' rv' : '') + '"' + focus + ' aria-label="' + esc(words) + '" data-tip="' + esc(words) + '">' +
        '<circle cx="' + X(n.pos) + '" cy="' + yN + '" r="' + r + '"/>' +
        (st === 'blocked' ? '<path d="M' + (X(n.pos) - r * .6) + ' ' + (yN - r * .6) + 'L' + (X(n.pos) + r * .6) + ' ' + (yN + r * .6) +
          'M' + (X(n.pos) + r * .6) + ' ' + (yN - r * .6) + 'L' + (X(n.pos) - r * .6) + ' ' + (yN + r * .6) + '" stroke="var(--card)" stroke-width="2"/>' : '') +
        (n.events ? '<circle class="valve" cx="' + X(n.pos) + '" cy="' + yN + '" r="' + (r + 3) + '"/>' : '') +
        '</g>';
      if (noz.length <= 40 && (n.number === 1 || n.number % 5 === 0)) {
        s += '<text x="' + X(n.pos) + '" y="' + (yN + r + 15) + '" font-size="13" font-weight="600" text-anchor="middle">' + n.number + '</text>';
      }
    });
    if (fd) {
      var ya = yN - r - 3, xf = X(fd.at_m[0]), tw = fd.words.length * 6.6, right = xf + 8 + tw <= W - 4;
      fd.at_m.forEach(function (x) {
        var xa = X(x);
        s += '<path class="feedarrow" aria-hidden="true" d="M' + xa + ' ' + (ya - 15) + 'V' + ya + 'M' + (xa - 4) + ' ' + (ya - 5) + 'L' + xa + ' ' + ya + 'L' + (xa + 4) + ' ' + (ya - 5) + '"/>';
      });
      // the box first: a focused mark rings its first child (app.css), so the words stay plain
      var bx = right ? xf + 4 : xf - 12 - tw;
      s += '<g class="feedmark mark' + (inter ? ' rv' : '') + '"' + (inter ? rvAttr('f', xf) : ' tabindex="0"') + ' aria-label="' + esc(fd.tip) + '" data-tip="' + esc(fd.tip) + '">' +
        '<rect class="feedbox" x="' + bx.toFixed(1) + '" y="' + (ya - 21) + '" width="' + (tw + 8).toFixed(1) + '" height="17" rx="3"/>' +
        '<text x="' + (right ? xf + 8 : xf - 8) + '" y="' + (ya - 8) + '" font-size="12"' + (right ? '' : ' text-anchor="end"') + '>' + esc(fd.words) + '</text></g>';
    }
    // shapemeter zones (from the server's model): dashed boundaries just above the strip
    if (o.zones && o.zones.length) {
      var yZ = yTop - 7;
      s += '<g class="zones" aria-hidden="true"><line x1="' + X(o.zones[0].start_m) + '" x2="' + X(o.zones[o.zones.length - 1].end_m) + '" y1="' + yZ + '" y2="' + yZ + '"/>';
      o.zones.forEach(function (z, k) {
        s += '<line x1="' + X(z.start_m) + '" x2="' + X(z.start_m) + '" y1="' + (yZ - 6) + '" y2="' + (yTop + 6) + '"/>';
        if (k === o.zones.length - 1) { s += '<line x1="' + X(z.end_m) + '" x2="' + X(z.end_m) + '" y1="' + (yZ - 6) + '" y2="' + (yTop + 6) + '"/>'; }
      });
      s += '</g>';
    }
    // thermal profile of the roll (result only)
    if (hasTh) {
      var z = res.thermal_profile.z_m, d = res.thermal_profile.local_deviation_m;
      var mx = 0;
      d.forEach(function (v) { mx = Math.max(mx, Math.abs(v)); });
      var y0 = yRoll - 14, k = mx > 0 ? 44 / mx : 0, pts = [];
      z.forEach(function (zz, i) { pts.push(X(zz).toFixed(1) + ',' + (y0 - d[i] * k).toFixed(1)); });
      s += '<line x1="' + X(0) + '" x2="' + X(barrel) + '" y1="' + y0 + '" y2="' + y0 + '" class="tick" stroke-dasharray="2 3"/>';
      s += '<polyline class="thermal" points="' + pts.join(' ') + '"/>';
      var ip = 0;
      d.forEach(function (v, i) { if (v > d[ip]) { ip = i; } });
      var tip = 'Roll grows most here (hot stripe): ' + um(d[ip]) + ' at ' + mmInt(z[ip] - o.edge) + ' from the strip edge';
      s += '<g class="mark" tabindex="0" aria-label="' + esc(tip) + '" data-tip="' + esc(tip) + '"><circle cx="' + X(z[ip]) + '" cy="' + (y0 - d[ip] * k) + '" r="5" fill="var(--orange)"/></g>';
      s += '<text x="' + (X(barrel) - 4) + '" y="' + (y0 - 30) + '" font-size="12" text-anchor="end">roll growth (line)</text>';
    }
    // strip
    s += '<rect class="strip" data-strip="1" x="' + X(o.edge) + '" y="' + yTop + '" width="' + (o.width * sx) + '" height="' + (yBot - yTop) + '"/>';
    // predicted positions (result)
    if (res && res.predicted) {
      var tol = res.tolerance_m || 0.01, li = 0;
      res.predicted.forEach(function (p) {
        var st = KIND_STYLE[p.kind] || {dash: '3 3', letter: '?', colour: 'var(--soft)'};
        p.positions_m.forEach(function (x) {
          var words = p.label + ' at ' + mmInt(x - o.edge) + ' from the strip edge (marked ' + st.letter + ')';
          // letters stacked when marks are close, so none hides another (laid out above)
          var lx = letters[li].x, row = letters[li].r, skip = letters[li].skip;
          li += 1;
          s += '<g class="mark" tabindex="0" aria-label="' + esc(words) + '" data-tip="' + esc(words) + '">' +
            '<rect class="pred" x="' + (X(x - tol)) + '" y="' + (yTop + 4) + '" width="' + Math.max(4, 2 * tol * sx) + '" height="' + (yBot - yTop - 8) +
            '" stroke="' + st.colour + '" stroke-dasharray="' + st.dash + '"/>' +
            (skip ? '' : '<text x="' + lx + '" y="' + (yTop - 4 - LETTER_STEP * row) + '" font-size="12" font-weight="700" text-anchor="middle" class="predletter">' + st.letter + '</text>') + '</g>';
        });
      });
    }
    // observed bands
    var bands = o.bands || [];
    bands.forEach(function (b, i) {
      var w = Math.max(5, (b.w || 0.008) * sx);
      var words = 'Band ' + (i + 1) + ' (what you saw) at ' + mmInt(b.x - o.edge) + ' from the strip edge';
      var inter = o.interactive === 'bands', rv = !!o.interactive;
      if (inter) { words += '. Enter: move it with the arrow keys'; }
      s += '<rect class="band' + (inter ? ' rv' : rv ? ' mark rv' : ' mark') + (inter && S.bandMove === i ? ' moving' : '') + '"' + (rv ? rvAttr('b' + i, X(b.x)) : ' tabindex="0"') + (inter ? ' role="slider" aria-valuemin="0" aria-valuemax="' +
        Math.round(o.width * 1000) + '" aria-valuenow="' + Math.round((b.x - o.edge) * 1000) + '" data-band="' + i + '"' : '') +
        ' aria-label="' + esc(words) + '" data-tip="' + esc(words) + '" x="' + (X(b.x) - w / 2) + '" y="' + (yTop + 2) +
        '" width="' + w + '" height="' + (yBot - yTop - 4) + '"/>';
    });
    // matches (result)
    if (res && res.matches) {
      var drawn = {};
      res.matches.forEach(function (m) {
        m.links.forEach(function (l) {
          if (!l.matched || l.predicted_m === null) { return; }
          var key = l.observed_m.toFixed(4);
          if (drawn[key]) { return; }
          drawn[key] = 1;
          var words = 'Your band at ' + mmInt(l.observed_m - o.edge) + ' lies within ' + mmSmall(res.tolerance_m) +
            ' of: ' + m.label.toLowerCase() + ' at ' + mmInt(l.predicted_m - o.edge);
          s += '<g class="mark" tabindex="0" aria-label="' + esc(words) + '" data-tip="' + esc(words) + '">' +
            '<rect class="tol" x="' + X(l.observed_m - res.tolerance_m) + '" y="' + (yBot + 1) + '" width="' + (2 * res.tolerance_m * sx) + '" height="7"/>' +
            '<line class="link" x1="' + X(l.observed_m) + '" x2="' + X(l.predicted_m) + '" y1="' + (yBot + 4) + '" y2="' + (yTop + 6) + '"/></g>';
        });
      });
    }
    // the band numbers last, each in a round badge on top of the band, the candidate boxes and
    // the match lines, so none of them hides a number
    bands.forEach(function (b, i) {
      var yb = yBot - 13;
      s += '<g class="bandnum" aria-hidden="true" style="pointer-events:none"><circle cx="' + X(b.x) + '" cy="' + yb + '" r="8"/>' +
        '<text x="' + X(b.x) + '" y="' + (yb + 4) + '" font-size="12" font-weight="700" text-anchor="middle">' + (i + 1) + '</text></g>';
    });
    // ruler in mm from the strip edge on the header-start side
    var widthMm = o.width * 1000, pxPerMm = o.width * sx / widthMm;
    var step = [50, 100, 200, 250, 500].filter(function (st) { return st * pxPerMm >= 28; })[0] || 500;
    s += '<line class="tick" x1="' + X(o.edge) + '" x2="' + X(o.edge + o.width) + '" y1="' + yRul + '" y2="' + yRul + '"/>';
    for (var t = 0; t <= widthMm + 0.1; t += step) {
      var xx = X(o.edge + t / 1000);
      s += '<line class="tick" x1="' + xx + '" x2="' + xx + '" y1="' + yRul + '" y2="' + (yRul + 6) + '"/>';
      if (t % (step * 2) === 0 || step * pxPerMm >= 55) {
        s += '<text x="' + xx + '" y="' + (yRul + 19) + '" font-size="12" text-anchor="middle" class="softtext">' + t + '</text>';
      }
    }
    s += '<text x="' + X(o.edge) + '" y="' + (yRul + 36) + '" font-size="12" class="softtext">' + (W < 600 ? 'mm from the strip edge nearest nozzle 1' : 'mm across the strip, from the strip edge nearest nozzle 1') + '</text>';
    // the rolling direction: the strip (and every lengthwise band) runs up the page
    var yA = narrow ? yRul + 52 : yRul + 36, xA = narrow ? X(o.edge) + 5 : X(o.edge + o.width) - 5;
    s += '<g class="rolldir" aria-hidden="true"><path d="M' + xA + ' ' + (yA + 2) + 'V' + (yA - 11) + 'M' + (xA - 4) + ' ' + (yA - 7) + 'L' + xA + ' ' + (yA - 12) + 'L' + (xA + 4) + ' ' + (yA - 7) + '"/>' +
      '<text x="' + (narrow ? xA + 9 : xA - 9) + '" y="' + yA + '" font-size="12"' + (narrow ? '' : ' text-anchor="end"') + '>rolling direction</text></g>';
    return s + '</svg>';
  }

  function captionOf(rows) {
    return 'Seen from above: the coolant nozzles ' + (rows > 1 ? 'of the spray bar\'s ' + rows + ' rows are drawn in one line' : 'sit in one row') +
      ' along the work roll, across the strip width, and spray the roll; the strip runs up the page, under the roll.';
  }
  function wrapWords(text, max) {
    var out = [], line = '';
    text.split(' ').forEach(function (w) {
      if (line && (line + ' ' + w).length > max) { out.push(line); line = w; } else { line = line ? line + ' ' + w : w; }
    });
    if (line) { out.push(line); }
    return out;
  }

  function legend(items) {
    return '<ul class="legend">' + items.map(function (it) {
      return '<li><svg viewBox="0 0 30 16" aria-hidden="true">' + it.icon + '</svg>' + esc(it.text) + '</li>';
    }).join('') + '</ul>';
  }
  var LEG_BAND = {icon: '<rect x="11" y="1" width="8" height="14" fill="var(--ink)"/>', text: 'Band you saw (solid)'};
  function legKind(k, label) {
    var st = KIND_STYLE[k] || {dash: '3 3', letter: '?', colour: 'var(--soft)'};
    return {icon: '<rect x="2" y="2" width="26" height="12" fill="none" stroke="' + st.colour + '" stroke-width="2" stroke-dasharray="' + st.dash + '"/>' +
      '<text x="15" y="12.5" font-size="12" font-weight="700" text-anchor="middle">' + st.letter + '</text>', text: st.letter + ': ' + label};
  }

  // nozzles and bands exactly as the server's drawing model has them (effective levels)
  function nozzlesOf(m) {
    var h = m.header;
    if (!h) { return []; }
    return h.nozzles.map(function (n) {
      var ev = n.valve_events.map(function (k) { var e = m.valve_events[k]; return 'valve event: flow ' + sig(e.level, 2) + ' for ' + sig(e.duration_s, 3) + ' s from ' + sig(e.start_s, 3) + ' s'; });
      return {pos: n.position_m, index: n.index, number: n.number, level: n.level, unknown: !h.levels_known, events: ev.join('; ')};
    });
  }
  function bandsOf(m, withWidth) {
    var bw = m.bands.band_width_m;
    return m.bands.positions_m.map(function (x) { return {x: x, w: withWidth && isNum(bw) ? bw : null}; });
  }
  function rowCount(m) { return m.spray_rows && m.spray_rows.rows ? m.spray_rows.rows.length : 1; }
  function stripArgs(m) { return {barrel: m.strip.barrel_length_m, edge: m.strip.edge_m, width: m.strip.width_m}; }
  function zonesOf(m) { return m.shapemeter ? m.shapemeter.zones : null; }
  // the shapemeter zones in words, beside the drawing (the drawing's zone lines are not focusable)
  function zonesNote(m) {
    var sm = m.shapemeter;
    if (!sm) { return ''; }
    var edge = m.strip.edge_m, z = sm.zones;
    var counts = {}; z.forEach(function (x) { var n = x.nozzle_numbers.length; counts[n] = (counts[n] || 0) + 1; });
    var per = Object.keys(counts).sort().map(function (n) { return counts[n] + ' zone' + (counts[n] > 1 ? 's' : '') + ' with ' + n + ' nozzle' + (n === '1' ? '' : 's'); }).join(', ');
    return '<p class="small">Shapemeter: ' + sm.zone_count + ' zones (dashed lines just above the strip) from ' + mmInt(z[0].start_m - edge) + ' to ' + mmInt(z[z.length - 1].end_m - edge) +
      ' from the strip edge; ' + per + '.' + (sm.uncovered_strip_width_m > 0.0005 ? ' The zones do not cover ' + mmInt(sm.uncovered_strip_width_m) + ' of the strip.' : '') + '</p>' +
      '<details class="more"><summary>The zones as a list</summary><ul class="small">' + z.map(function (x) {
        return '<li>Zone ' + (x.index + 1) + ': ' + mmInt(x.start_m - edge) + ' to ' + mmInt(x.end_m - edge) + ' from the strip edge' + (x.nozzle_numbers.length ? ', nozzle ' + x.nozzle_numbers.join(', ') : ', no nozzle') + '</li>';
      }).join('') + '</ul></details>';
  }

  function bandsInput(q, ctx) { return '<div data-view="bands">' + VIEWS.bands() + '</div>'; }
  function bandsView() {
    var m = model();
    var pos = m.bands.from_edge_mm;
    var a = stripArgs(m);
    var svg = drawStrip({id: 'strip-input', label: 'Top view of the strip. Click or tap on the strip to add a band; drag a band to move it. With the keyboard the drawing is one stop: the arrow keys go from mark to mark, Enter on a band moves it with the arrow keys, Delete removes it, Escape leaves the drawing.',
      barrel: a.barrel, edge: a.edge, width: a.width,
      nozzles: nozzlesOf(m), bands: bandsOf(m, true), interactive: 'bands', zones: zonesOf(m), rows: rowCount(m)});
    var list = '<ol class="poslist" aria-label="Band positions">' + pos.map(function (mm, i) {
      return '<li><label for="bp-' + i + '">Band ' + (i + 1) + '</label><input type="number" step="1" id="bp-' + i + '" data-bandpos="' + i +
        '" value="' + esc(mm) + '"><span class="unit">mm</span><button type="button" class="btn" data-band-del="' + i +
        '" aria-label="Delete band ' + (i + 1) + '">Delete</button></li>';
    }).join('') + '</ol>';
    return staleNote() + '<div class="drawing' + (staleShown() ? ' stale' : '') + '"><div>' + svg + legend([LEG_BAND, {icon: '<circle cx="15" cy="8" r="6" fill="var(--card)" stroke="var(--ink)"/>', text: 'Coolant nozzle (for orientation)'}]) +
      '</div><div class="side">' + (pos.length ? list : '<p class="empty">No bands placed yet. Click on the strip, or add one here.</p>') +
      '<div class="numrow"><label class="sr" for="bp-new">New band position in mm</label><input type="number" step="1" id="bp-new" placeholder="mm from edge" aria-describedby="bp-err">' +
      '<button type="button" class="btn" data-band-add="1">Add band</button></div><p class="err" id="bp-err" role="alert">' + esc(S.bandErr || '') + '</p>' +
      '<p class="small soft">Strip ' + mmInt(m.strip.width_m) + ' wide. ' + (pos.length ? '<button type="button" class="btn link" data-band-clear="1">Clear all ("Don\'t know")</button>' : '') + '</p></div></div>';
  }

  function nozzleInput(q, ctx) { return '<div data-view="nozzles">' + VIEWS.nozzles() + '</div>'; }
  function nozzlesView() {
    var m = model(), h = m.header;
    if (!h) {
      return '<p class="empty">This starting point has no spray header model, so nozzles cannot be marked here.</p>';
    }
    var a = stripArgs(m);
    var svg = drawStrip({id: 'strip-nozzles', label: 'Spray header over the strip. Click a nozzle to cycle healthy, weak and blocked. With the keyboard the drawing is one stop: the arrow keys go from nozzle to nozzle, Enter or Space changes one, Escape leaves the drawing.',
      barrel: a.barrel, edge: a.edge, width: a.width,
      nozzles: nozzlesOf(m), bands: bandsOf(m, false), interactive: 'nozzles', zones: zonesOf(m),
      valves: m.control_zones ? m.control_zones.valves : null, rows: rowCount(m), spacing: h.spacing_words || '', feed: h.feed || null});
    var known = h.levels_known, lst = '';
    if (known) {
      lst = '<details class="more"' + (S.nozListOpen ? ' open' : '') + ' data-nozlist="1"><summary>Nozzle list (flow level of each nozzle, 1 = full, 0 = blocked)</summary><div class="nozlist">' +
        h.nozzles.map(function (n) {
          return '<label for="nz-' + n.index + '">Nozzle ' + n.number + '<input type="number" min="0" max="1" step="0.05" id="nz-' + n.index + '" data-nozlevel="' + n.index + '" value="' + esc(n.level) + '"></label>';
        }).join('') + '</div></details>';
    }
    var ev = m.valve_events.length ? '<p class="small">Valve events (dotted ring on the drawing): ' + esc(m.valve_events.map(function (e) {
      return 'nozzle' + (e.numbers.length > 1 ? 's ' : ' ') + e.numbers.join(', ') + ' at flow ' + sig(e.level, 2) + ' for ' + sig(e.duration_s, 3) + ' s';
    }).join('; ')) + '.</p>' : '';
    return staleNote() + '<div class="' + (staleShown() ? 'stale' : '') + '">' + svg + legend([{icon: '<circle cx="15" cy="8" r="6" fill="var(--card)" stroke="var(--ink)" stroke-width="1.5"/>', text: 'Healthy'},
      {icon: '<circle cx="15" cy="8" r="6" fill="url(#half)" stroke="var(--ink)" stroke-width="1.5"/>', text: 'Weak (flow ' + M.weak_nozzle_level + ')'},
      {icon: '<circle cx="15" cy="8" r="6" fill="var(--ink)" stroke="var(--ink)"/>', text: 'Blocked'}].concat(isSetup() ? [] : [LEG_BAND]).concat(m.valve_events.length ? [{icon: '<circle cx="15" cy="8" r="6" fill="none" stroke="var(--blue)" stroke-width="1.5" stroke-dasharray="2 2"/>', text: 'Valve event'}] : [])) +
      '<p class="small" aria-live="polite" data-nozstatus="1">' + (known ? (h.weak + ' weak, ' + h.blocked + ' blocked of ' + h.nozzles.length +
      ' nozzles. <button type="button" class="btn link" data-noz-reset="1">Set back to "Don\'t know"</button>') :
      'Nozzle state: "Don\'t know" (nobody has checked; the model uses full flow). Click a nozzle to mark it; the others then count as healthy.') + '</p>' +
      (known ? '' : '<button type="button" class="btn" data-noz-init="1">All nozzles checked and healthy</button>') + ev + zonesNote(m) + lst + '</div>';
  }

  // "Blocked nozzles (by number)": a view of the level-0 nozzles of the drawing that edits them
  function blockedView() {
    var m = model(), h = m.header;
    if (!h) { return '<p class="empty">This starting point has no spray header model.</p>'; }
    var nums = h.levels_known ? h.nozzles.filter(function (n) { return n.level <= 0; }).map(function (n) { return n.number; }) : [];
    return '<div class="numrow"><input type="text" class="wide" id="f-in-blocked_nozzles" data-nozedit="blocked" value="' + esc(nums.join(', ')) +
      '" placeholder="' + (h.levels_known ? 'none' : "Don't know") + '" aria-describedby="f-h-blocked_nozzles"><span class="small soft">separate with commas</span></div>';
  }
  // the coverage check's blocked nozzles: the drawing's marks when it is the same header
  function coverageView() {
    var m = model(), c = m.coverage;
    if (!c) { return '<p class="empty">This starting point has no simple coverage check.</p>'; }
    if (c.same_header) {
      return '<p class="small">Same spray header as the drawing above, so the coverage check uses its marks (weak and blocked count as not spraying). Now: ' +
        (c.blocked_numbers.length ? 'nozzle' + (c.blocked_numbers.length > 1 ? 's ' : ' ') + esc(c.blocked_numbers.join(', ')) : 'none') + '.</p>';
    }
    return null;
  }
  // why the coverage check has its own numbers when its header is not the one drawn
  function coverageNote() {
    var m = model(), c = m.coverage;
    if (!c || c.same_header) { return ''; }
    return '<p class="small">' + (m.header ? 'The simple coverage check in this case uses its own header' : 'This starting point has no spray header model; the simple coverage check uses a header') +
      ' of ' + c.count + ' nozzles (barrel ' + mmInt(c.barrel_length_m) + ', pitch ' + mmSmall(c.pitch_m) + ')' + (m.header ? ', not the header drawn above, so its blocked nozzles are entered here.' : '. Its blocked nozzles are entered here.') +
      ' Now: ' + (c.blocked_numbers.length ? esc(c.blocked_numbers.join(', ')) : 'none') + '.</p>';
  }
  // the route row's control (SPEC24 package 10 review): a mark on the pass the model takes as
  // the pass (from the drawing model of the built case), a short button on every other row
  function routePassHtml(i) {
    var r = model().route, row = r && r.rows ? r.rows[i] : null;
    if (row && row.is_pass) { return '<span class="ispass"><span aria-hidden="true">✓ </span>' + (isSetup() ? 'pass under study' : 'the pass') + '</span>'; }
    return '<button type="button" class="btn link nowrap" data-route-use="' + i + '">' + (isSetup() ? 'Study this pass' : 'Use as the pass') + '</button>';
  }
  function routeView() {
    var r = model().route;
    if (!r.rows.length) { return '<p class="small soft">' + (isSetup() ? 'No passes entered: the route is the pass under study alone.' : 'No other passes entered.') + '</p>'; }
    var hits = r.rows.filter(function (x) { return x.is_pass; }).map(function (x) { return '"' + (x.label || 'unnamed') + '"'; });
    var who = isSetup() ? 'The pass under study' : 'The pass where the bands show';
    return '<p class="small" role="status">' + (hits.length ? who + ' is the same as route pass ' + esc(hits.join(', ')) + '.' :
      isSetup() ? 'The pass under study is not one of the route passes: the route is checked pass by pass, each pass as its own case.' :
      'The pass where the bands show is not one of the route passes: the tool treats it as one more pass.') +
      (r.computed_replaces ? ' The run replaces flow stress or friction with computed values and compares the passes again.' : '') + '</p>' +
      (r.extra_time ? '<p class="small banner" role="status">' + esc(r.extra_time) + '</p>' : '');
  }
  // the rows of the spray bar (SPEC23 package 11), each from the engine's own row layout: one
  // line of nozzles per row on the barrel scale of the header drawing
  function rowsView() {
    var m = model(), sr = m.spray_rows;
    if (!sr || !sr.rows.length) { return ''; }
    var a = stripArgs(m), w = drawW('rows'), barrel = a.barrel || 1.5, sx = (w - ML - MR) / barrel;
    function X(z) { return ML + z * sx; }
    // review of SPEC29 packages 18 and 19: each row's words wrap to the drawing width (the
    // phone cut them), and the drawing is tall enough for the label of the strip
    var maxc = Math.max(30, Math.floor((w - ML - MR) / 6.6)), LINE = 14;
    var rows = sr.rows.map(function (r) {
      var words = 'Row ' + r.number + ': ' + r.role_words + ', ' + sig(r.flow_share * 100, 3) + ' % of the flow, ' +
        (r.stays_on ? 'stays on when its zone closes' : r.zone_controlled ? 'switched by the flatness zones' : 'not switched by the zones') +
        (isNum(r.coolant_temperature_k) ? ', coolant ' + sig(r.coolant_temperature_k - 273.15, 3) + ' °C' : '') + '; ' + r.positions_m.length + ' nozzles';
      return {r: r, lines: wrapWords(words, maxc)};
    });
    var ys = [], yy = 22;
    rows.forEach(function (x) { ys.push(yy); yy += 20 + LINE * x.lines.length; });
    var yb = yy - 2, H = yb + 34;
    var s = '<svg viewBox="0 0 ' + w + ' ' + H + '"' + dwAttr('rows', w) + ' role="group" aria-label="The rows of the spray bar, one line of nozzles per row">';
    s += '<rect class="roll" x="' + X(0) + '" y="6" width="' + (barrel * sx) + '" height="' + (yb - 10) + '"/>';
    rows.forEach(function (x, k) {
      var r = x.r, y = ys[k];
      r.positions_m.forEach(function (z, i) {
        var t = 'Row ' + r.number + ', nozzle ' + (i + 1) + ': ' + mmInt(z - a.edge) + ' from the strip edge';
        s += '<circle class="rownoz' + (r.stays_on ? ' on' : '') + '" cx="' + X(z).toFixed(1) + '" cy="' + y + '" r="3.5" tabindex="0" data-tip="' + esc(t) + '" aria-label="' + esc(t) + '"/>';
      });
      x.lines.forEach(function (ln, n) {
        s += '<text x="' + X(0) + '" y="' + (y + 18 + LINE * n) + '" font-size="12" class="dlab">' + esc(ln) + '</text>';
      });
    });
    s += '<rect x="' + X(a.edge) + '" y="' + yb + '" width="' + (a.width * sx) + '" height="8" fill="var(--strip)"/>';
    s += '<text x="' + X(a.edge) + '" y="' + (yb + 24) + '" font-size="12" class="softtext">the strip</text></svg>';
    return '<div class="fig">' + s + '</div><p class="small soft">Drawn from the rows as the run will lay them out (filled: a row that stays on when its zone closes).</p>';
  }

  // the roll outline of the roll model (SPEC23 package 11): the barrels, the backup-roll bearing
  // centres and the work-roll bending cylinders about the mill centre, as the run reads them
  function rollOutlineView() {
    var o = model().roll_outline;
    if (!o) { return ''; }
    var w = Math.min(760, drawW('rolloutline')), span = Math.max(o.bearing_centres_m, o.bending_centres_m, o.work_barrel_m, o.backup_barrel_m) * 1.08;
    var sx = (w - 20) / span, cx = w / 2;
    function X(dx) { return cx + dx * sx; }
    var yb = 34, hb = 34, yw = yb + hb + 6, hw = 18, ys = yw + hw + 4, H = ys + 58;
    var s = '<svg viewBox="0 0 ' + w + ' ' + H + '"' + dwAttr('rolloutline', w) + ' role="group" aria-label="Roll outline of the roll model: barrels, bearing centres and bending cylinders">';
    s += '<rect class="roll" x="' + X(-o.backup_barrel_m / 2) + '" y="' + yb + '" width="' + (o.backup_barrel_m * sx) + '" height="' + hb + '"/>';
    s += '<rect class="roll" x="' + X(-o.work_barrel_m / 2) + '" y="' + yw + '" width="' + (o.work_barrel_m * sx) + '" height="' + hw + '"/>';
    s += '<text x="' + X(0) + '" y="' + (yb + hb / 2 + 4) + '" font-size="12" text-anchor="middle" class="softtext">backup roll, barrel ' + mmInt(o.backup_barrel_m) + '</text>';
    s += '<text x="' + X(0) + '" y="' + (yw + hw / 2 + 4) + '" font-size="12" text-anchor="middle" class="softtext">work roll, barrel ' + mmInt(o.work_barrel_m) + '</text>';
    [-1, 1].forEach(function (sd) {
      var xb = X(sd * o.bearing_centres_m / 2), xj = X(sd * o.bending_centres_m / 2);
      var tb = 'Backup-roll bearing centre: ' + mmInt(o.bearing_centres_m / 2) + ' from the mill centre (' + mmInt(o.bearing_centres_m) + ' apart)';
      var tj = 'Work-roll bending cylinder: ' + mmInt(o.bending_centres_m / 2) + ' from the mill centre (' + mmInt(o.bending_centres_m) + ' apart); it pushes back on the ' + (o.bending_reaction === 'backup_chock' ? 'backup-roll chocks' : 'housing');
      s += '<g class="mark" tabindex="0" data-tip="' + esc(tb) + '" aria-label="' + esc(tb) + '"><path class="bearing" d="M' + xb + ' ' + (yb + hb / 2 - 9) + 'L' + (xb + 8) + ' ' + (yb + hb / 2 + 7) + 'L' + (xb - 8) + ' ' + (yb + hb / 2 + 7) + 'Z"/></g>';
      s += '<g class="mark" tabindex="0" data-tip="' + esc(tj) + '" aria-label="' + esc(tj) + '"><path class="bender" d="M' + xj + ' ' + (yw + hw / 2 - 7) + 'L' + xj + ' ' + (yw + hw / 2 + 7) + 'M' + (xj - 5) + ' ' + (yw + hw / 2) + 'L' + (xj + 5) + ' ' + (yw + hw / 2) + '"/></g>';
    });
    s += '<text x="' + X(0) + '" y="' + (yb - 10) + '" font-size="12" text-anchor="middle">bearing centres ' + mmInt(o.bearing_centres_m) + ' apart (triangles)</text>';
    s += '<line class="tick" x1="' + X(-o.bending_centres_m / 2) + '" x2="' + X(o.bending_centres_m / 2) + '" y1="' + (ys + 18) + '" y2="' + (ys + 18) + '"/>';
    s += '<text x="' + X(0) + '" y="' + (ys + 34) + '" font-size="12" text-anchor="middle">bending cylinders ' + mmInt(o.bending_centres_m) + ' apart (crosses)</text>';
    s += '<text x="' + X(0) + '" y="' + (ys + 50) + '" font-size="12" text-anchor="middle" class="softtext">bending in use ' + sig(o.bending_n_per_chock / 1e3, 3) + ' kN per chock</text></svg>';
    return '<div class="fig">' + s + '</div>';
  }

  var VIEWS = {bands: bandsView, nozzles: nozzlesView, blocked: blockedView, route: routeView,
    coverage: function () { return coverageView() || ''; }, covnote: coverageNote,
    rows: rowsView, rolloutline: rollOutlineView, tclass: tclassView, setupline: setupLineHtml,
    routeest: routeEstimateHtml, passfric: passFricHtml, passest: passEstHtml,
    standmod: function () { return standLineHtml('modulus_line'); }, standhouse: function () { return standLineHtml('housing_line'); }};

  // ------------------------------------------------------------------ tooltips
  var tipEl = null;
  function showTip(target) {
    var t = target.getAttribute('data-tip');
    if (!t) { return; }
    if (!tipEl) { tipEl = document.createElement('div'); tipEl.className = 'tip'; tipEl.setAttribute('role', 'tooltip'); document.body.appendChild(tipEl); }
    tipEl.textContent = t;
    var r = target.getBoundingClientRect();
    tipEl.style.display = 'block';
    var x = Math.min(window.innerWidth - tipEl.offsetWidth - 8, Math.max(8, r.left + r.width / 2 - tipEl.offsetWidth / 2));
    var y = r.top - tipEl.offsetHeight - 8;
    // a mark of an add-on chart: the tip goes under the chart, clear of the card's takeaway and
    // of the labels drawn on the chart (above it only when there is no room below)
    var fig = target.closest && target.closest('.addon .fig svg');
    if (fig) {
      var fr = fig.getBoundingClientRect();
      y = fr.bottom + 6;
      if (y + tipEl.offsetHeight > window.innerHeight - 8) { y = Math.max(8, fr.top - tipEl.offsetHeight - 6); }
    } else if (y < 8) { y = r.bottom + 8; }
    tipEl.style.left = x + 'px'; tipEl.style.top = y + 'px';
  }
  function hideTip() { if (tipEl) { tipEl.style.display = 'none'; } }
