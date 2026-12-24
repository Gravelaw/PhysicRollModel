  // ------------------------------------------------------------------ the 3D view: what the model computed, drawn on the mill (issue 97, package 3)
  // The control "Show" of the card "On the mill": one overlay at a time, or none. Each draws numbers
  // the result holds (summary.strip_view.mill3d of a cause result, mill3d of a pass of a set-up check;
  // band_plain._mill3d_view and _mill3d_pass) on the part they belong to, with its scale in the key on
  // the picture and in the panel; where the result has none the button says why instead. A cause
  // result: the roll's temperature along the barrel under the sprays (heat), the flatness across the
  // width on the exit strip (flat), the spacing of the marks along the strip (marks). A set-up
  // result: the flatness of the pass as waves (flat), the roll stack shaking (chatter).
  var M3DV_VIEWS = {exit: {az: 0.5, el: 0.42, parts: ['gap', 'gauge', 'shapemeter', 'exit_rolls']},
    rolls: {az: -1.0, el: 0.3, parts: ['work_rolls']}};       // views only an overlay goes to
  var M3DV_GO = {heat: 'rolls', flat: 'exit', marks: 'whole', chatter: 'stand'};
  var M3DV_HIGH = 0.15, M3DV_WAVE = 0.24, M3DV_HZ = 1.5, M3DV_SHAKE = 0.07;  // metres of the drawing: the highest place, the length of a wave; the slowed shake a second, its opening
  function m3dvIds(sum) { return sum.fault_kind ? ((sum.fault_view || {}).mill_values ? ['values'] : []).concat(Object.keys((sum.fault_view || {}).mill3d || {})) : m3dsResult(sum) ? ['values', 'flat', 'chatter'] : ['values', 'heat', 'flat', 'marks']; }
  function m3dvName(sum, id) { return m3dWords()[id === 'flat' && m3dsResult(sum) ? 'waves' : id]; }
  function m3dvData(sum, id) {
    if (id === 'values') { return (m3dsResult(sum) ? m3dsPass() : (sum.fault_kind ? sum.fault_view : sum.strip_view) || {}).mill_values || {available: false, reason: m3dWords().show_old}; }
    var d = m3dsResult(sum) ? m3dsPass().mill3d : ((sum.fault_kind ? sum.fault_view : sum.strip_view) || {}).mill3d;
    return d && d[id] || {available: false, reason: m3dWords().show_old};
  }
  // the overlay drawn now: the one asked for, where this result (this pass) has its numbers
  function m3dvOn(sum) { return V3.show && m3dvIds(sum).indexOf(V3.show) >= 0 && m3dvData(sum, V3.show).available ? V3.show : ''; }
  function m3dvForget() { V3.show = ''; V3.why = ''; V3.val = ''; m3dvalStop(); }

  // ------------------------------------------------------------------ the control and the panel
  function m3dvBar(sum) {
    if (!m3dvIds(sum).length) { return ''; }
    var on = m3dvOn(sum);
    function b(id, label, d) {
      return '<button type="button" class="m3d-pl' + (on === id ? ' cur' : '') + '" data-m3dv="' + id + '" aria-pressed="' + (on === id ? 'true' : 'false') + '"' +
        (d.available ? '' : ' aria-disabled="true" title="' + esc(d.reason) + '"') + '>' + esc(label) + '</button>';
    }
    return '<div class="m3ds-set" role="group" aria-label="What the model computed, drawn on the mill"><span class="lab2">' + esc(m3dWords().show) + '</span>' + b('', m3dWords().show_none, {available: true}) +
      m3dvIds(sum).map(function (id) { return b(id, m3dvName(sum, id), m3dvData(sum, id)); }).join('') + '</div>' + m3dvalLegend(sum);
  }
  function m3dvList(rows) { return '<dl class="m3ds-dl">' + rows.filter(Boolean).map(function (x) { return '<dt>' + x[0] + '</dt><dd>' + x[1] + '</dd>'; }).join('') + '</dl>'; }
  // the words of what is drawn, or why it is not
  function m3dvPanel(sum) {
    var on = m3dvOn(sum), id = on || (V3.why && m3dvIds(sum).indexOf(V3.why) >= 0 && !m3dvData(sum, V3.why).available ? V3.why : ''), h;
    if (!id) { return ''; }
    if (!on) {
      var d = m3dvData(sum, id), cp = d.case_pass_only && S.summary.setup_view.passes.filter(function (p) { return p.is_case_pass; })[0];
      h = '<p>' + esc(d.reason) + (cp ? ' <button type="button" class="btn link" data-m3ds-pass="' + esc(cp.label) + '">Show ' + esc(cp.short) + '</button>' : '') + '</p>';
    } else { h = M3DV_WORDS[m3dsResult(sum) && id === 'flat' ? 'waves' : id](sum, m3dvData(sum, id)) + '<p class="small soft">' + esc(m3dWords().show_model) + '</p>'; }
    return '<div class="m3dv-panel" data-m3dv-panel="' + id + '"><h3>' + esc(m3dvName(sum, id)) + '</h3>' + h + '</div>';
  }
  function m3dvSigned(x) { return (x > 0 ? '+' : x < 0 ? '−' : '') + sig(Math.abs(x), 3); }
  function m3dvTop(ys) { var k = 0; ys.forEach(function (y, i) { if (y > ys[k]) { k = i; } }); return k; }
  function m3dvEdge(sum, z) { return mmInt(z - sum.strip_view.strip_start_m); }
  // the rise of the roll's surface that the colour shows: over the same roll with every nozzle
  // working, or (no stripe) over the coolant
  function m3dvRise(d) {
    var ref = d.against === 'healthy' ? d.healthy_surface_temperature_k : d.surface_temperature_k.map(function () { return d.coolant_temperature_k; });
    return d.surface_temperature_k.map(function (t, i) { return t - ref[i]; });
  }
  function m3dvWeak(sum) { return (sum.strip_view.nozzles || []).filter(function (n) { return n.state !== 'healthy'; }); }
  // the height of the drawing for 10 I-units (metres), a round number
  function m3dvPer10(most) {
    var x = M3DV_HIGH * 1000 / (most / 10), p = Math.pow(10, Math.floor(Math.log10(x))), k = [5, 4, 3, 2, 1].filter(function (v) { return v * p <= x * (1 + 1e-9); })[0];
    return k * p / 1000;
  }
  function m3dvScaleWords(per10, kind) {
    var n = 10, mm = per10 * 1000;
    while (mm < 5) { n *= 10; mm *= 10; }
    return n + ' I-units drawn ' + sig(mm, 3) + ' mm ' + kind;
  }
  // the estimate drawn on a set-up pass: the one with the larger shape; both sides of the strip
  function m3dvWaves(d) {
    var es = d.estimates.map(function (e) {
      var pts = e.x_m.map(function (x, i) { return [x, e.i_units[i]]; });
      if (e.half) { pts = pts.slice().reverse().map(function (p) { return [-p[0], p[1]]; }).concat(pts); }
      return {name: e.name, out: e.edge_outside_model, x: pts.map(function (p) { return p[0]; }), i: pts.map(function (p) { return p[1]; }), most: Math.max.apply(null, e.i_units), least: Math.min.apply(null, e.i_units)};
    });
    es.sort(function (a, b) { return b.most - a.most; });
    var e = es[0], k = m3dvTop(e.i), mid = (e.x[0] + e.x[e.x.length - 1]) / 2, half = (e.x[e.x.length - 1] - e.x[0]) / 2, at = Math.abs(e.x[k] - mid) / half, n = e.i.length;
    var both = Math.min(e.i[0], e.i[n - 1]) > 0;
    return {est: es, name: at > 0.8 ? (both ? 'Loose edges' : 'One loose edge') : at < 0.35 ? 'Loose centre' : 'Loose between the edge and the centre', per10: m3dvPer10(e.most)};
  }
  function m3dvDrawnMarks(d) {
    var P = V3.path ? V3.path.slice(V3.pathGap) : null, len = P ? m3dLengths(P).total : 2.5;
    if (d.pitch_m * 2.5 > len) { return {every: 1, gap: len / 2.5, scale: d.pitch_m / (len / 2.5)}; }
    var n = Math.max(1, Math.ceil(0.09 / d.pitch_m - 1e-9)); return {every: n, gap: n * d.pitch_m, scale: 1};
  }
  function m3dvNth(n) { return n + (n % 10 === 1 && n % 100 !== 11 ? 'st' : n % 10 === 2 && n % 100 !== 12 ? 'nd' : n % 10 === 3 && n % 100 !== 13 ? 'rd' : 'th'); }
  function m3dvMarksScale(d) {
    var w = m3dvDrawnMarks(d);
    return w.scale > 1 ? 'not to scale: drawn ' + sig(w.scale, 2) + ' times too close' : 'to scale along the strip' + (w.every > 1 ? ', every ' + m3dvNth(w.every) + ' ' + (d.shape === 'holes' ? 'hole' : 'mark') + ' drawn' : '');
  }
  function m3dvPitch(m) { return m < 1 ? sig(m * 1000, 3) + ' mm' : sig(m, 3) + ' m'; }
  function m3dvHz(d) {
    var f = d.frequencies_hz; if (!f.length) { return null; }
    var a = sig(Math.min.apply(null, f), 3), b = sig(Math.max.apply(null, f), 3);
    return {text: (a === b ? a : a + ' to ' + b) + ' Hz', slower: String(Math.max(1, Math.round(Math.max.apply(null, f) / M3DV_HZ / 10)) * 10)};
  }
  var M3DV_WORDS = {
    heat: function (sum, d) {
      var r = m3dvRise(d), k = m3dvTop(r), weak = m3dvWeak(sum), dev = sum.strip_view.thermal_profile.local_deviation_m, g = Math.max.apply(null, dev), hl = d.against === 'healthy';
      return '<p>The colour on the work rolls is how much hotter their surface is than ' + (hl ? 'with every nozzle working' : 'the coolant') + '.</p>' + m3dvList([
        ['Scale', 'colour, 0 to ' + sig(r[k], 3) + ' K'], ['Hottest at', m3dvEdge(sum, d.z_m[k]) + ' from the strip edge nearest nozzle 1'], hl && g > 0 ? ['Roll radius there', '+' + sig(g * 1e6, 3) + ' µm'] : null,
        isNum(d.max_rise_k) && hl ? ['Over the coolant', 'at most ' + sig(d.max_rise_k, 3) + ' K'] : null,
        weak.length ? ['Weak nozzles', weak.map(function (n) { return n.number + ' at ' + Math.round(n.level * 100) + ' %'; }).join(', ')] : null]);
    },
    flat: function (sum, d) {
      var a = m3dvTop(d.i_units), least = Math.min.apply(null, d.i_units), b = d.i_units.indexOf(least), most = Math.max.apply(null, d.i_units.map(Math.abs));
      return '<p>The exit strip is drawn higher where the model has it loose, lower where it has it tight.' + (V3.bandAt && V3.bandAt.length ? ' Two dark lines enclose each band you saw.' : '') + '</p>' + m3dvList([
        ['Scale', m3dvScaleWords(m3dvPer10(most), 'high')], ['Loosest', m3dvSigned(d.i_units[a]) + ' I-units at ' + m3dvEdge(sum, d.z_m[a])],
        ['Tightest', m3dvSigned(least) + ' I-units at ' + m3dvEdge(sum, d.z_m[b])]]) + '<p class="small">Places are from the strip edge nearest nozzle 1.</p>';
    },
    marks: function (sum, d) {
      return '<p>' + (d.shape === 'holes' ? 'Holes' : d.shape === 'none' ? 'Lines' : 'Marks') + ' repeat along the exit strip' + (d.range_words ? ', drawn at the spacing you entered. It fits only in part: ' : ' at the spacing that fits ') + '<strong>' + esc(d.cause_name) + '</strong>' + (d.source_plain ? ': <span data-m3dv-plain="1">' + esc(d.source_plain) + '</span>' : '') + '.</p>' +
        (d.source ? '<p class="small soft" data-m3dv-engine="1">' + esc(m3dWords().engine_name) + ': ' + esc(d.source) + '</p>' : '') + (d.shape === 'holes' ? '<p class="small">Drawn in the middle of the strip: their place across the width is not asked.</p>' : d.shape === 'none' ? '<p class="small">Each line stands for one repeat; the fault itself is not drawn.</p>' : '') + m3dvList([
        ['Scale', m3dvMarksScale(d)], d.range_words ? ['Model range', '<span data-m3dv-range="1">' + esc(d.range_words) + '</span>'] : ['Model spacing', m3dvPitch(d.pitch_m)], ['You entered', m3dvPitch(d.observed_pitch_m) + (isNum(d.observed_at_exit_speed_m_s) ? ' at ' + sig(d.observed_at_exit_speed_m_s, 3) + ' m/s' : '')],
        d.marks_per_turn ? ['Marks per turn', sig(d.marks_per_turn, 3)] : null]) + (d.range_words ? '<p class="small">The range goes from no slip to the model\'s slip, which is not reliable at this thickness.</p>' : '');
    },
    waves: function (sum, d) {
      var w = m3dvWaves(d), e = w.est[0], o = w.est[1], r = d.row_i_units;
      return '<p><strong data-m3dv-name="1">' + w.name + '</strong> on this pass: the exit strip is drawn with waves where the model has it loose.</p>' + m3dvList([
        ['Scale', m3dvScaleWords(w.per10, 'high')], ['Loosest', m3dvSigned(e.most) + ' I-units'], ['Tightest', m3dvSigned(e.least) + ' I-units']]) +
        (o ? '<p class="small">Drawn: the estimate ' + esc(e.name) + '. The other, ' + esc(o.name) + ', has ' + m3dvSigned(o.most) + ' at its loosest.</p>' : '') + '<p class="small">' + esc(m3dWords().waves_scale) + (r ? ' The row Flatness of the check (' + sig(r[0], 3) + ' to ' + sig(r[1], 3) + ' I-units) leaves out the outermost strip.' : '') +
        (e.out ? ' At the edge the strip would be slack there, which the roll model cannot describe: read it as very loose.' : '') + '</p>';
    },
    chatter: function (sum, d) {
      var hz = m3dvHz(d), still = m3dReduce();
      return '<p>' + (d.kind === 'outside' || m3dvAbove(d) ? 'This pass runs faster than the speed at which chatter starts in the model.' : d.kind === 'close' || d.kind === 'state' ? 'This pass runs close to the speed at which chatter starts in the model.' : 'Whether this pass runs faster than the speed at which chatter starts depends on the estimate.') +
        (still ? ' The stand is outlined; it does not move, as your computer asks for less motion.' : ' The upper and the lower rolls are drawn moving apart and together.') + '</p>' + m3dvList([
        ['Speed', esc(d.value)], ['Chatter limit', esc(d.limit)], d.margin ? ['Margin', esc(d.margin)] : null, hz ? ['Frequency', hz.text] : null,
        hz && !still ? ['Drawn', 'about ' + hz.slower + ' times slower'] : null]) + '<p class="small">' + esc(m3dWords().chatter_scale) + '</p>';
    }
  };

  // ------------------------------------------------------------------ colours and shapes
  // chatter as the row states it ("above it by ..."), where the row is not judged
  function m3dvAbove(d) { return d.kind === 'state' && /^above/.test(d.margin || ''); }
  // the colour of a value: loose (or hot) one way, tight the other, the strip's own colour at 0
  function m3dvInk(most) {
    var T = window.THREE, mid = new T.Color(m3dTok('--m3-mid')), up = new T.Color(m3dTok('--m3-loose')), down = new T.Color(m3dTok('--m3-tight'));
    return function (v) { var u = Math.max(-1, Math.min(1, v / most)); return mid.clone().lerp(u < 0 ? down : up, Math.pow(Math.abs(u), 0.8)); };
  }
  function m3dvAt(xs, ys) {
    return function (x) {
      var n = xs.length, k = 0; if (x <= xs[0]) { return ys[0]; } if (x >= xs[n - 1]) { return ys[n - 1]; }
      while (xs[k + 1] < x) { k += 1; }
      return ys[k] + (ys[k + 1] - ys[k]) * (x - xs[k]) / (xs[k + 1] - xs[k]);
    };
  }
  function m3dvPaint3(g, cols) {
    var pos = g.attributes.position, a = new Float32Array(cols.length * 3);
    cols.forEach(function (c, i) { a[3 * i] = c.r; a[3 * i + 1] = c.g; a[3 * i + 2] = c.b; });
    g.setAttribute('color', new pos.constructor(a, 3));
    return g;
  }
  // the exit strip from the gap to the exit roll as a sheet lifted by high(z, s, S) metres (s: the
  // way from the gap, S: to the exit roll), one point every step along it
  function m3dvSheet(zs, step, high, ink) {
    var T = window.THREE, P = V3.path.slice(V3.pathGap, V3.pathExit + 1), L = m3dLengths(P), n = Math.max(2, Math.round(L.total / step) + 1), m = zs.length;
    var g = new T.PlaneGeometry(1, 1, n - 1, m - 1), pos = g.attributes.position, cols = [];
    for (var i = 0; i < n; i++) {
      var s = L.total * i / (n - 1), j = 0, r = s; while (j < L.seg.length - 1 && r > L.seg[j]) { r -= L.seg[j]; j += 1; }
      var a = P[j], b = P[j + 1], f = Math.min(1, r / L.seg[j]), nx = -(b[1] - a[1]) / L.seg[j], ny = (b[0] - a[0]) / L.seg[j];
      for (var k = 0; k < m; k++) {
        var h = V3.stripT + high(zs[k], s, L.total);
        pos.setXYZ(k * n + i, a[0] + (b[0] - a[0]) * f + nx * h, a[1] + (b[1] - a[1]) * f + ny * h, zs[k]);
        if (ink) { cols[k * n + i] = ink(zs[k]); }
      }
    }
    pos.needsUpdate = true; g.computeVertexNormals(); g.computeBoundingSphere();
    return ink ? m3dvPaint3(g, cols) : g;
  }
  function m3dvEase(x) { var u = Math.max(0, Math.min(1, x)); return u * u * (3 - 2 * u); }
  function m3dvEnds(s, S) { return m3dvEase(s / 0.3) * m3dvEase((S - s) / 0.25); }       // flat at the gap and at the exit roll
  function m3dvAcross(zs) {
    var d = V3.dims, a = d.zo - d.W / 2, out = []; for (var i = 0; i <= 64; i++) { out.push(a + d.W * i / 64); }
    return out.concat((zs || []).filter(function (z) { return z > a && z < a + d.W; })).sort(function (x, y) { return x - y; });
  }
  function m3dvMesh(ov, g, m, place) { var o = new window.THREE.Mesh(g, m); if (place) { o.userData.place = place; } else { o.userData.noPick = true; } ov.group.add(o); return o; }
  // the exit strip is cut where the sheet replaces it
  function m3dvCut(on) {
    var cut = on ? V3.pathExit - V3.pathGap : 0, d = V3.dims, s = V3.strips[1];
    if (V3.stripCut === cut) { return; }
    V3.stripCut = cut; s.geometry.dispose();
    s.geometry = m3dRibbon(V3.path.slice(V3.pathGap + cut), d.zo - d.W / 2, d.zo + d.W / 2, V3.stripT);
  }
  function m3dvKeyBar(ink, lo, hi, a, b) {
    var st = []; for (var i = 0; i <= 12; i++) { st.push('#' + ink(lo + (hi - lo) * i / 12).getHexString()); }
    return '<span class="m3dv-bar" style="background:linear-gradient(90deg,' + st.join(',') + ')"></span><span class="m3dv-ends"><span>' + a + '</span><span>' + b + '</span></span>';
  }
  var M3DV_BUILD = {
    heat: function (ov, sum, d) {
      var T = window.THREE, r = m3dvRise(d), most = Math.max.apply(null, r), ink = m3dvInk(most), at = m3dvAt(d.z_m, r), D = V3.dims, N = 72, R = 56;
      var g = new T.CylinderGeometry(1, 1, 1, R, N, true), pos = g.attributes.position, cols = [];
      for (var i = 0; i < pos.count; i++) { cols.push(ink(at((pos.getY(i) + 0.5) * D.L))); }        // the axis of a roll points along +z
      m3dvPaint3(g, cols);
      var m = new T.MeshBasicMaterial({vertexColors: true});
      V3.parts.work_rolls.slice(0, 2).forEach(function (o) { var s = m3dvMesh(ov, g, m, 'work_rolls'); s.rotation.x = Math.PI / 2; s.scale.set(D.rw * 1.012, D.L * 0.998, D.rw * 1.012); s.position.copy(o.position); });
      var k = m3dvTop(r), top = V3.parts.work_rolls[0].position;
      m3dvWeak(sum).slice(0, 4).forEach(function (n) { ov.tags.push({p: new T.Vector3(V3.anchors.sprays.x, V3.anchors.sprays.y, n.position_m - D.L / 2), text: 'Nozzle ' + n.number + ': ' + Math.round(n.level * 100) + ' %', dy: -34}); });
      if (d.against === 'healthy') { ov.tags.push({p: new T.Vector3(-D.rw * 0.5, top.y + D.rw * 0.88, d.z_m[k] - D.L / 2), text: '+' + sig(most, 3) + ' K', dy: -34}); }
      // the backup rolls would hide the work rolls: drawn see-through while this is shown
      V3.mats.forEach(function (x) { if (x.place === 'backup_rolls') { ov.faded.push(x.mat); x.mat.transparent = true; x.mat.opacity = 0.16; x.mat.depthWrite = false; x.mat.needsUpdate = true; } });
      ov.data = {max: most, at: d.z_m[k]};
      ov.key = m3dvKeyBar(ink, 0, most, '0', sig(most, 3) + ' K') + '<span>hotter than ' + (d.against === 'healthy' ? 'with every nozzle working' : 'the coolant') + '</span>';
    },
    flat: function (ov, sum, d) {
      var T = window.THREE, most = Math.max.apply(null, d.i_units.map(Math.abs)), hi = Math.max.apply(null, d.i_units), lo = Math.min.apply(null, d.i_units), per = m3dvPer10(most) / 10, ink = m3dvInk(most), at = m3dvAt(d.z_m, d.i_units), L = V3.dims.L;
      function high(z, s, S) { return per * at(z + L / 2) * m3dvEnds(s, S); }
      m3dvCut(true);
      m3dvMesh(ov, m3dvSheet(m3dvAcross([d.z_m[m3dvTop(d.i_units)] - L / 2]), 0.09, high, function (z) { return ink(at(z + L / 2)); }), new T.MeshStandardMaterial({vertexColors: true, roughness: 0.9, side: T.DoubleSide}), 'strip');
      var dark = new T.MeshBasicMaterial({color: m3dPal().band, side: T.DoubleSide});
      V3.bandAt.forEach(function (b) { [-1, 1].forEach(function (s) { var z = b.z + s * b.w / 2; m3dvMesh(ov, m3dvSheet([z - 0.006, z + 0.006], 0.09, function (q, u, S) { return high(z, u, S) + 0.006; }), dark, 'strip'); }); });
      ov.sheet = true; ov.data = {max: hi, min: lo, at: d.z_m[m3dvTop(d.i_units)], per10: per * 10};
      ov.key = m3dvKeyBar(ink, Math.min(lo, 0), Math.max(hi, 0), lo < 0 ? 'tight ' + m3dvSigned(lo) : '0', 'loose ' + m3dvSigned(hi)) + '<span>' + m3dvScaleWords(per * 10, 'high') + '</span>';
    },
    waves: function (ov, sum, d) {
      var T = window.THREE, w = m3dvWaves(d), e = w.est[0], per = w.per10 / 10, most = Math.max(e.most, -e.least), ink = m3dvInk(most), D = V3.dims, off = e.x[0] + e.x[e.x.length - 1] === 0 ? D.zo : 0, at = m3dvAt(e.x, e.i);
      var S1 = 0; V3.path.slice(V3.pathGap, V3.pathExit + 1).forEach(function (p, i, P) { if (i && p[0] <= D.xS) { S1 += Math.hypot(p[0] - P[i - 1][0], p[1] - P[i - 1][1]); } });
      // waves where the strip is loose, as high from top to bottom as the scale says; none on the flatness roll
      function high(z, s, S) { return per * Math.max(0, at(z - off)) * (0.5 + 0.5 * Math.sin(2 * Math.PI * s / M3DV_WAVE)) * m3dvEnds(s, S) * m3dvEase((Math.abs(s - S1) - 0.05) / 0.12); }
      m3dvCut(true);
      m3dvMesh(ov, m3dvSheet(m3dvAcross(), 0.03, high, function (z) { return ink(at(z - off)); }), new T.MeshStandardMaterial({vertexColors: true, roughness: 0.75, side: T.DoubleSide}), 'strip');
      ov.sheet = true; ov.data = {max: e.most, min: e.least, per10: w.per10, name: w.name};
      ov.key = '<b>' + w.name + '</b>' + m3dvKeyBar(ink, Math.min(e.least, 0), e.most, e.least < 0 ? 'tight ' + m3dvSigned(e.least) : '0', 'loose ' + m3dvSigned(e.most)) + '<span>' + m3dvScaleWords(w.per10, 'high') + '</span>';
    },
    marks: function (ov, sum, d) {
      var T = window.THREE, D = V3.dims, w = m3dvDrawnMarks(d), P = V3.path.slice(V3.pathGap), len = m3dLengths(P), n = Math.max(1, Math.floor(len.total / w.gap)), ink = m3dPal().band;
      var mesh = new T.InstancedMesh(new T.BoxGeometry(1, 1, 1), new T.MeshBasicMaterial({color: ink}), n);
      mesh.userData.place = 'strip'; mesh.frustumCulled = false; ov.group.add(mesh);
      ov.dot = d.shape === 'holes' || d.shape === 'scratches' || d.shape === 'dots';
      ov.marks = {dot: ov.dot, mesh: mesh, n: n, gap: w.gap, P: P, len: len, t: 0};
      // a roll's own marks: that many round it, turning with it
      var k = d.marks_per_turn, rolls = d.place === 'work_rolls' || d.place === 'backup_rolls' ? V3.parts[d.place].slice(0, 2) : [];
      if (rolls.length && k === Math.round(k) && k <= 240) {
        var R = d.place === 'work_rolls' ? [D.rw, D.rw] : [D.rb, D.rb2], len2 = d.place === 'work_rolls' ? D.L : D.Lb;
        rolls.forEach(function (o, j) {
          var im = new T.InstancedMesh(mesh.geometry, mesh.material, k), mx = new T.Matrix4(), q = new T.Quaternion(), e = new T.Euler();
          for (var i = 0; i < k; i++) { var a = 2 * Math.PI * i / k; e.set(0, 0, a); q.setFromEuler(e); mx.compose(new T.Vector3(R[j] * Math.cos(a), R[j] * Math.sin(a), 0), q, new T.Vector3(0.008, Math.min(ov.dot ? 0.05 : 0.014, 2 * Math.PI * R[j] / k / 3), ov.dot ? 0.05 : len2 * 0.99)); im.setMatrixAt(i, mx); }
          im.userData.place = d.place; o.add(im); ov.extra.push(im);
        });
        ov.data = {round: k};
      }
      ov.place = d.place; ov.name = d.cause_name;
      ov.data = Object.assign(ov.data || {}, {pitch: d.pitch_m, gap: w.gap, every: w.every, place: d.place}, d.range_words ? {range: d.range_words} : {});
      ov.key = '<b>' + m3dvPitch(d.pitch_m) + ' between ' + (d.shape === 'holes' ? 'holes' : d.shape === 'none' ? 'lines' : 'marks') + (d.range_words ? ', as you entered' : '') + '</b><span>' + (d.range_words ? 'the model gives ' + esc(d.range_words) + '; ' : '') + m3dvMarksScale(d) + '</span>';
      m3dvMarks(ov.marks, 0);
    },
    chatter: function (ov, sum, d) {
      var T = window.THREE, hz = m3dvHz(d), still = m3dReduce();
      if (still) {
        var b = {x0: 1e9, x1: -1e9, y0: 1e9, y1: -1e9, z0: 1e9, z1: -1e9}, m = new T.MeshBasicMaterial({color: m3dPal().status[d.kind]}), t = 0.045;
        V3.corners.stand.forEach(function (cs) { cs.forEach(function (c) { ['x', 'y', 'z'].forEach(function (a) { b[a + 0] = Math.min(b[a + 0], c[a] - 0.04); b[a + 1] = Math.max(b[a + 1], c[a] + 0.04); }); }); });
        var im = new T.InstancedMesh(new T.BoxGeometry(1, 1, 1), m, 12), mx = new T.Matrix4(), q = new T.Quaternion(), i = 0, X = [b.x0, b.x1], Y = [b.y0, b.y1], Z = [b.z0, b.z1];
        function put(x, y, z, sx, sy, sz) { im.setMatrixAt(i, mx.compose(new T.Vector3(x, y, z), q, new T.Vector3(sx + t, sy + t, sz + t))); i += 1; }
        Y.forEach(function (y) { Z.forEach(function (z) { put((b.x0 + b.x1) / 2, y, z, b.x1 - b.x0, 0, 0); }); X.forEach(function (x) { put(x, y, (b.z0 + b.z1) / 2, 0, 0, b.z1 - b.z0); }); });
        X.forEach(function (x) { Z.forEach(function (z) { put(x, (b.y0 + b.y1) / 2, z, 0, b.y1 - b.y0, 0); }); });
        im.userData.noPick = true; ov.group.add(im);
      } else { ov.shake = V3.halves.map(function (h) { return {obj: h.obj, y: h.obj.position.y, s: h.s}; }); }
      ov.data = {hz: d.frequencies_hz.join(' '), drawnhz: still ? 0 : M3DV_HZ, still: still ? 'yes' : 'no'};
      ov.key = '<b>' + esc(d.kind === 'state' ? (m3dvAbove(d) ? 'Above' : 'Close to') + ' the model\'s onset speed' : cap(M.mill_places.row_kinds.filter(function (k) { return k.id === d.kind; })[0].label)) + '</b><span>' + esc(d.value) + ', limit ' + esc(d.limit) + '</span><span>' + (still ? 'the stand is outlined' : 'drawn ' + (hz ? 'about ' + hz.slower + ' times slower' : 'slowed down') + ' and much larger') + '</span>';
    }
  };

  // ------------------------------------------------------------------ on the model
  // called whenever what the model shows is set (m3dShow): the overlay asked for is built when it,
  // the pass or the model changed, the one before it taken off
  function m3dvApply(slot) {
    var sum = m3dInput(V3.mode) ? null : S.summary, on = sum && V3.root ? m3dvOn(sum) : '', kind = on === 'flat' && V3.mode === 'setup' ? 'waves' : on;
    var key = on ? [kind, S.run && S.run.id, V3.mode === 'setup' ? m3dsPass().label : '', V3.key, V3.bandKey, m3dReduce(), m3dTok('--m3-loose'), on === 'values' ? V3.val + (V3.val === 'coil_pressure' ? V3.coils.rewind.R.toFixed(3) : '') : ''].join('|') : '';
    if (V3.ovKey !== key) {
      m3dvOff();
      if (on) {
        var ov = {id: on, kind: kind, group: new window.THREE.Group(), tags: [], extra: [], faded: [], key: '', data: null};
        V3.ov = ov; V3.root.add(ov.group);
        M3DV_BUILD[kind](ov, sum, m3dvData(sum, on));
      }
      V3.ovKey = key;
    }
    var o = V3.ov, k = slot.querySelector('.m3d-key');
    if (o && o.place) { V3.hi = o.place; V3.name = o.name; }
    if (o && o.vals && V3.mode !== 'setup') { V3.hi = null; V3.name = ''; V3.nozHi = {}; }      // orange is the value selected
    if (o && o.kind === 'heat') { m3dvWeak(sum).forEach(function (n) { V3.nozHi[n.index] = true; }); }
    if (V3.bands) { V3.bands.children.forEach(function (b) { if (b.userData.flat) { b.visible = !(o && o.sheet); } }); }
    if (V3.seen) { V3.seen.visible = !(o && o.marks); }
    V3.ticks.mesh.visible = !V3.seen && !(o && (o.sheet || o.marks));
    Object.keys(slot.dataset).forEach(function (n) { if (/^m3dv/.test(n)) { delete slot.dataset[n]; } });
    slot.setAttribute('data-m3dv-on', on);
    if (o) { Object.keys(o.data).forEach(function (n) { slot.setAttribute('data-m3dv-' + n, String(o.data[n])); }); slot.setAttribute('data-m3dv-shake', o.shake ? 'yes' : 'no'); }
    if (k) { k.hidden = !o || !o.key; if (o && o.key && k.m3dvKey !== o.key) { k.m3dvKey = o.key; k.innerHTML = '<span class="m3dv-t">' + esc(m3dvName(sum, on)) + '</span>' + o.key; } }
    m3dvLoop();
  }
  function m3dvOff() {
    var o = V3.ov; V3.ov = null; V3.ovKey = '';
    if (!o) { return; }
    if (o.shake) { o.shake.forEach(function (h) { h.obj.position.y = h.y; }); }
    o.faded.forEach(function (m) { m.transparent = false; m.opacity = 1; m.depthWrite = true; m.needsUpdate = true; });
    o.extra.forEach(function (x) { x.parent.remove(x); x.dispose(); });
    V3.root.remove(o.group); m3dFree(o.group);
    if (o.sheet) { m3dvCut(false); }
  }
  // the marks carried on with the strip
  function m3dvMarks(k, adv) {
    var T = window.THREE, mx = new T.Matrix4(), q = new T.Quaternion(), e = new T.Euler(), size = k.dot ? new T.Vector3(0.05, 0.005, 0.05) : new T.Vector3(0.016, 0.005, V3.dims.W * 0.96), p = new T.Vector3();
    k.t = (k.t + adv) % k.gap;
    for (var i = 0; i < k.n; i++) {
      var s = i * k.gap + k.t, j = 0; while (j < k.len.seg.length - 1 && s > k.len.seg[j]) { s -= k.len.seg[j]; j += 1; }
      var a = k.P[j], b = k.P[j + 1], f = Math.min(1, s / k.len.seg[j]), t = Math.atan2(b[1] - a[1], b[0] - a[0]);
      e.set(0, 0, t); q.setFromEuler(e);
      p.set(a[0] + (b[0] - a[0]) * f - Math.sin(t) * 0.008, a[1] + (b[1] - a[1]) * f + Math.cos(t) * 0.008, V3.dims.zo);
      mx.compose(p, q, size); k.mesh.setMatrixAt(i, mx);
    }
    k.mesh.instanceMatrix.needsUpdate = true;
  }
  function m3dvMove(adv) { if (V3.ov && V3.ov.marks) { m3dvMarks(V3.ov.marks, adv); } }
  // the shake of the roll stack: its own slow clock, apart from the coil played; never under
  // reduced motion, nor out of sight
  function m3dvLoop() {
    if (V3.shakeRaf || !V3.ov || !V3.ov.shake) { return; }
    var step = function (now) {
      V3.shakeRaf = 0;
      var o = V3.ov;
      if (!o || !o.shake || !V3.r || !V3.canvas.parentNode || !V3.visible || document.hidden) { return; }
      var a = M3DV_SHAKE * (0.5 - 0.5 * Math.cos(2 * Math.PI * M3DV_HZ * now / 1000));
      o.shake.forEach(function (h) { h.obj.position.y = h.y + h.s * a; });
      if (V3.slot) { V3.slot.setAttribute('data-m3dv-open', a.toFixed(4)); }
      if (!V3.move) { m3dDraw(); }
      V3.shakeRaf = requestAnimationFrame(step);
    };
    V3.shakeRaf = requestAnimationFrame(step);
  }
  document.addEventListener('visibilitychange', function () { if (V3.on && !document.hidden) { m3dvLoop(); } });
  // the labels of an overlay: [{x, y, text, r}] in the picture
  function m3dvTags() {
    return (V3.ov ? V3.ov.tags : V3.tags).map(function (t) { var q = m3dProj(t.p); return {x: q.x, y: q.y, z: q.z, text: t.text, dy: t.dy}; })
      .filter(function (q) { return q.z < 1 && q.x > 0 && q.x < V3.sizeW && q.y > 0 && q.y < V3.sizeH; });
  }

  // ------------------------------------------------------------------ choosing
  // the card of a cause result, after what is drawn changed (the button with the focus keeps it)
  function m3dvCausePaint(sum) {
    var side = V3.slot.querySelector('#m3d-side'), act = document.activeElement, val = act && side.contains(act) && act.getAttribute('data-m3dval');
    V3.slot.querySelector('[data-m3dv-part="bar"]').innerHTML = m3dvBar(sum); side.innerHTML = m3dSideResult(sum);
    m3dShow(V3.slot, m3dShowCause(sum)); m3dColours(); m3dDraw(); m3dPin();
    var b = val && side.querySelector('[data-m3dval="' + val + '"]'); if (b) { b.focus({preventScroll: true}); }
  }
  function m3dvPick(id) {
    var sum = S.summary, d = id ? m3dvData(sum, id) : {available: true}, was = m3dvOn(sum);
    m3dvalStop(); if (id !== V3.show) { V3.val = ''; }
    // a result by published rules has a few values only and none is drawn by itself: the first is selected
    if (id === 'values' && sum.fault_kind && d.available && V3.show !== id) { V3.val = d.values[0].id; }
    if (d.available) { V3.show = id; V3.why = ''; } else { V3.why = V3.why === id ? '' : id; }
    if (V3.mode === 'setup') { if (!V3.playing) { V3.side = 'pass'; V3.sel = null; } m3dsPaint(); }
    else {
      m3dvCausePaint(sum); V3.slot.querySelector('#m3d-side').scrollTop = 0;
    }
    var b = V3.slot.querySelector('[data-m3dv="' + id + '"]'), on = m3dvOn(sum);
    if (b) { b.focus({preventScroll: true}); }
    // the view that shows it best, unless the person has turned the model
    if (on !== was && !V3.touched) { m3dView(on === 'values' && V3.val ? m3dvalView(V3.val) : on ? M3DV_GO[on] : 'whole', true); m3dDraw(); }
    announce(d.available ? (id ? m3dvName(sum, id) + ' drawn on the mill.' : 'Nothing drawn on the mill.') : d.reason);
  }
  document.addEventListener('click', function (e) {
    var t = e.target.closest && e.target.closest('button[data-m3dv]');
    if (t && V3.on && V3.r && V3.slot && V3.slot.contains(t)) { m3dvPick(t.getAttribute('data-m3dv')); }
  });
