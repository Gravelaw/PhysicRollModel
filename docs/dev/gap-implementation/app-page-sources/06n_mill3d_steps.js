  // ------------------------------------------------------------------ the 3D view: steps 1 and 2, holes and edge faults (issue 97, package 4)
  // Steps 1 "What do you see?" and 2 "What are you rolling?" have the model above the questions
  // (beside them from 1600 px), small and foldable, drawn from the answers as they stand: what was
  // seen on the exit strip (bands at their places, marks at their spacing, holes, edges), the width
  // and the coils to scale, the pass as small labels. The question with the focus or the pointer lights
  // its places (band_plain.MILL_STEP_QUESTION_PLACES). Nothing here is computed by a model, and the
  // panel says so. The result of a fault kind without a model (band_faults) has the card "On the mill"
  // too: its causes, their places and how the kind is drawn are the tables MILL_FAULT_CAUSE_PLACES
  // and MILL_FAULT_KINDS, so that a kind added there needs nothing here. Uses V3 and 06k_mill3d.js.
  function m3dqSlot(step) {
    if (!V3.on || !M.mill_places) { return ''; }
    var w = m3dWords();
    return '<div class="m3dcols m3dq-cols"><div class="m3d m3dq' + (V3.shut ? ' shut' : '') + '" data-m3d="' + step + '" data-m3d-state="loading" role="group" aria-label="The mill in 3D with what you entered">' +
      '<div class="m3dq-head"><h3>' + esc(w.card) + '</h3><div class="m3d-places" role="group" aria-label="Places on the mill"></div><button type="button" class="btn link" data-m3dq-fold="1" aria-expanded="' + (V3.shut ? 'false' : 'true') + '">' + esc(V3.shut ? w.open : w.hide) + '</button></div>' +
      '<div class="m3dq-body"><div class="m3d-grid">' + m3dStage(null) + '<div class="m3d-side" id="m3d-side">' + m3dqSide(step) + '</div></div>' + m3dHonest() + '</div></div><div class="m3dform">';
  }
  document.addEventListener('click', function (e) {
    var t = e.target.closest && e.target.closest('button[data-m3dq-fold]');
    if (!t || !V3.on) { return; }
    V3.shut = !V3.shut;
    t.textContent = V3.shut ? m3dWords().open : m3dWords().hide; t.setAttribute('aria-expanded', V3.shut ? 'false' : 'true');
    t.closest('.m3dq').classList.toggle('shut', V3.shut);
    schedulePersist(); m3dMount();
  });

  // ------------------------------------------------------------------ what was entered
  function m3dqGiven(q) { return !!q && (q.id === 'orientation' || obsVisible(q)); }       // asked for this kind of fault and of marks
  function m3dqVal(id) { return m3dqGiven(Q[id]) ? val(id) : null; }
  // the spacing entered: of several speeds the one nearest the speed of the pass, as the result takes it
  function m3dqPitch(list, speed) {
    var rows = (Array.isArray(list) ? list : []).filter(function (r) { return r && isNum(r.pitch_m) && r.pitch_m > 0; });
    rows = sortBy(rows, function (r) { return isNum(speed) && isNum(r.exit_speed_m_s) ? Math.abs(r.exit_speed_m_s - speed) : 0; }, false);
    return rows.length ? {pitch_m: rows[0].pitch_m / 1000, speed: rows[0].exit_speed_m_s, n: rows.length} : null;
  }
  function m3dqBandsMm() { var W = val('strip_width'), v = m3dqVal('band_positions'); return (Array.isArray(v) ? v : []).filter(function (x) { return isNum(x) && x >= 0 && (!isNum(W) || x <= W); }); }
  // how a fault kind is drawn: {draw, legend, note, edges, shape}, the kind's own way or, for an
  // answer that changes it altogether (a pattern on the coil end is no dark edge), that answer's
  function m3dqKind(k, get) {
    var f = M.mill_places.fault_kinds[k], a = f && f.answers && f.answers[1][get(f.answers[0])];
    return a ? {draw: a.draw, legend: a.legend, note: a.note, edges: null, shape: null} : f || null;
  }
  // what is drawn of a fault kind: {kind, pitch_m, sides, shape}; get: the answers it is read from
  function m3dqFault(k, get, pitch) {
    var f = m3dqKind(k, get);
    if (!f || f.draw === 'none') { return null; }
    return {kind: f.draw, pitch_m: f.draw === 'holes' && pitch ? pitch.pitch_m : null, sides: f.edges ? get(f.edges) || null : null,
      shape: f.shape ? f.shape[1][get(f.shape[0])] || null : null};
  }
  function m3dqWhat() {
    var fk = faultKind(), p = m3dqPitch(m3dqVal('pitch_observations'), val('exit_speed'));
    if (isSetup()) { return null; }
    if (fk !== 'bands') { return m3dqFault(fk, m3dqVal, p); }
    var o = val('orientation');
    if (!o || (o === 'longitudinal' && m3dqBandsMm().length)) { return null; }
    return {kind: {longitudinal: 'along', transverse: 'across'}[o] || o, pitch_m: o !== 'longitudinal' && p ? p.pitch_m : null, faces: o !== 'longitudinal' ? m3dqVal('faces') : null};
  }
  function m3dqReduction() { var a = val('entry_gauge'), b = val('exit_gauge'); return isNum(a) && isNum(b) && a > b && b > 0 ? (1 - b / a) * 100 : null; }
  // the pass as small labels: the unwind, the gap, the rewind
  function m3dqTags() {
    var T = window.THREE, d = V3.dims, a = val('entry_tension'), b = val('exit_tension'), v = val('exit_speed'), r = m3dqReduction(), out = [];
    var c = V3.circles, z = d.zo, u = c[0], w = c[c.length - 1];
    if (isNum(a)) { out.push({p: new T.Vector3(u.x, u.y + u.r, z), text: 'Entry ' + sig(a, 3) + ' MPa', dy: -26}); }
    if (r !== null) { out.push({p: new T.Vector3(0, 0.02, z + d.W / 2), text: sig(r, 3) + ' % thinner', dy: 40}); }
    if (isNum(b) || isNum(v)) { out.push({p: new T.Vector3(w.x, w.y + w.r, z), text: 'Exit ' + [isNum(b) ? sig(b, 3) + ' MPa' : '', isNum(v) ? sig(v, 3) + ' m/min' : ''].filter(Boolean).join(', '), dy: -30}); }
    return out;
  }

  // ------------------------------------------------------------------ the panel
  function m3dqNum(id) { var v = val(id); return isNum(v) ? esc(v.toLocaleString('en-GB', {maximumSignificantDigits: 5}) + (Q[id].unit_label ? ' ' + Q[id].unit_label : '')) : null; }
  var M3DQ_DIR = {longitudinal: 'stripes along the strip', transverse: 'marks across the strip', diagonal: 'marks at an angle', chevron: 'V-shaped marks', irregular: 'irregular marks'};
  function m3dqSideSee() {
    var fk = faultKind(), o = val('orientation'), p = m3dqPitch(m3dqVal('pitch_observations'), val('exit_speed')), rows = [], note = [], w = m3dqWhat(), holes = !!w && w.kind === 'holes';
    if (fk !== 'bands') { rows.push(['You see', esc(FAULT_SHORT[fk] || fk)]); }
    else if (o) { rows.push(['You see', esc(M3DQ_DIR[o] || o)]); }
    else { return '<p class="small">Pick the direction of the marks: they are drawn on the strip after the roll gap.</p>'; }
    if (m3dqGiven(Q.band_positions) && o === 'longitudinal') {
      var b = m3dqBandsMm();
      rows.push(['Places', b.length ? esc(b.map(function (x) { return Math.round(x).toLocaleString('en-GB'); }).join(', ')) + ' mm from the strip edge nearest nozzle 1' : 'not entered']);
      note.push(b.length ? 'The bands are drawn wider than to scale.' : 'The three stripes only show the direction.');
    }
    if (m3dqGiven(Q.pitch_observations) && (fk !== 'bands' || o !== 'longitudinal')) {
      rows.push(['Spacing', p ? esc(m3dvPitch(p.pitch_m)) + (isNum(p.speed) ? ' at ' + esc(sig(p.speed, 3)) + ' m/min' : '') : 'not entered']);
      if (w && w.kind !== 'irregular' && (fk === 'bands' || holes)) { note.push(p ? 'Drawn ' + m3dvMarksScale({pitch_m: p.pitch_m, shape: w.kind}) + '.' : holes ? 'The holes are drawn anywhere.' : 'The spacing drawn means nothing yet.'); }
    }
    if (m3dqGiven(Q.faces) && o !== 'longitudinal' && val('faces')) {
      rows.push(['Faces', val('faces') === 'both' ? 'both' : 'one']);
      if (val('faces') === 'one') { note.push('Drawn on the upper face: which one is not asked.'); }
    }
    if (w && w.kind === 'edges') {
      note.push('The dark edges are drawn wider than to scale.');
      rows.push(['Edges', w.sides === 'one' ? 'one' : w.sides === 'both' ? 'both' : 'not entered']);
      if (w.sides === 'one') { note.push('Drawn on the near edge: which one is not asked.'); }
    }
    var own = fk !== 'bands' && m3dqKind(fk, m3dqVal);
    if (own && own.note) { note.push(own.note); }
    return m3dvList(rows) + (note.length ? '<p class="small">' + esc(note.join(' ')) + '</p>' : '');
  }
  function m3dqSideRolling() {
    var prod = val('product'), name = '', a = m3dqNum('entry_gauge'), b = m3dqNum('exit_gauge'), al = [val('alloy'), val('temper')].filter(Boolean).join(' '), i = V3.root ? V3.info : {};
    var gauges = isNum(val('entry_gauge')) && isNum(val('exit_gauge')) ? (a === b ? a : a + ' to ' + b) : a || b;
    function coil(x) { return esc(x.size.replace(/^coil /, '')); }
    M.products.forEach(function (g) { g.products.forEach(function (p) { if (p.id === prod) { name = p.name; } }); });
    return m3dvList([['Product', prod ? esc(name || prod) : 'not chosen'], al ? [val('alloy') ? 'Alloy' : 'Temper', esc(al)] : null, ['Width', m3dqNum('strip_width') || 'not entered'],
      ['Thickness', gauges ? gauges + ', too thin to draw' : 'not entered'],
      i.unwind ? ['Unwind', coil(i.unwind)] : null, i.rewind ? ['Rewind', coil(i.rewind)] : null]);
  }
  function m3dqSide(step) { return m3dqSideSel(step) + '<p class="small soft" data-m3dq-said="1">' + esc(m3dWords().entered) + '</p>' + (step === 'see' ? m3dqSideSee() : m3dqSideRolling()); }

  // the place chosen, on top of the panel: with the links to its questions when it was chosen in the view
  function m3dqSideSel(step) {
    var p = V3.mode === step && V3.sel ? m3dPlace(V3.sel) : null, es = V3.entries;
    if (!p) { return ''; }
    return '<div class="m3dq-sel"><h3>' + esc(p.label) + '</h3>' + (V3.from === 'form' ? (p.help ? '<p class="small">' + esc(p.help) + '</p>' : '') :
      es.length ? '<p class="small"><strong>Its questions</strong> in this step:</p><ul class="m3d-go">' + es.map(function (e, i) { return '<li><button type="button" class="btn link" data-m3d-go="' + i + '">' + esc(e.title) + '</button></li>'; }).join('') + '</ul>' :
        '<p class="small soft">No question of this place is shown in this step.</p>') + '</div>';
  }

  // ------------------------------------------------------------------ the question lights its place
  function m3dqPlaces(node) {
    var id = node && node.getAttribute('data-q'), mp = M.mill_places, det;
    if (node && node.classList.contains('picks')) { id = 'orientation'; }
    if (!id || !Q[id]) { return {id: id || '', at: []}; }
    det = node.closest('details[data-group]');
    // a question of step 3 asked in step 2 (what the product must meet): its own place, or its group's
    var at = mp.step_questions[id] || [mp.target_questions[id] || mp.questions[id] || (det && mp.groups[det.getAttribute('data-group')]) || mp.off.id];
    return {id: id, at: at.filter(function (p) { return p !== mp.off.id; })};
  }
  // the same with "Not on the mill" as a place of its own, for what is under a node of the form: a
  // question, or the title of a fold (the place most of its questions have)
  function m3dqOf(q) { var x = m3dqPlaces(q); return !x.id ? null : {id: x.id, at: x.at.length ? x.at : [M.mill_places.off.id]}; }
  function m3dqAt1(n) {
    var q = m3dqAsk(n), sum = !q && n.closest('summary'), p;
    if (q) { return m3dqOf(q); }
    p = sum && m3dMost(sum.parentNode, function (x) { var o = m3dqOf(x); return o ? o.at[0] : M.mill_places.off.id; });
    return p ? {id: '', at: [p]} : null;
  }
  // the questions of a place in the form as drawn now, from the top
  function m3dqEntries(place) {
    var out = [], seen = {};
    app.querySelectorAll('.m3dform .q[data-q],.m3dform .picks').forEach(function (n) {
      var o = m3dqOf(n); if (!o || seen[o.id] || o.at.indexOf(place) < 0) { return; }
      seen[o.id] = true; out.push({node: n, first: n, title: qWord(Q[o.id]), n: 1, key: false});
    });
    return out;
  }
  // the tags: only the places this step asks about
  function m3dqTagsHtml() {
    var mp = M.mill_places, have = {};
    app.querySelectorAll('.m3dform .q[data-q],.m3dform .picks').forEach(function (n) { var o = m3dqOf(n); if (o) { o.at.forEach(function (p) { have[p] = true; }); } });
    return mp.places.concat([mp.off]).filter(function (p) { return have[p.id]; }).map(function (p) {
      var on = V3.sel === p.id;
      return '<button type="button" class="m3d-pl' + (on ? ' on' : '') + '" data-m3d-place="' + esc(p.id) + '" aria-pressed="' + (on ? 'true' : 'false') + '">' + esc(p.label) + '</button>';
    }).join('');
  }
  function m3dqPaint() {
    var s = V3.slot, side = s && s.querySelector('#m3d-side'), pl = s && s.querySelector('.m3d-places'), h = m3dqSide(V3.mode);
    if (side && side.innerHTML !== h) { side.innerHTML = h; }
    if (pl) { m3dPutTags(pl, m3dqTagsHtml()); }
  }
  function m3dqAsk(n) { var q = n && n.closest && n.closest('.m3dform .q[data-q],.m3dform .picks'); return q && app.contains(q) ? q : null; }
  // the question under the pointer, else the one with the focus, else the place chosen
  function m3dqNow() {
    var n = m3dqPlaces(V3.over && app.contains(V3.over) ? V3.over : m3dqAsk(document.activeElement));
    return n.id || !V3.sel ? n : {id: '', at: V3.sel === M.mill_places.off.id ? [] : [V3.sel].concat(V3.selAlso)};
  }
  function m3dqLive() { var s = V3.on && V3.slot; return s && (V3.mode === 'see' || V3.mode === 'rolling') && app.contains(s) && s.getAttribute('data-m3d-state') === 'ready' ? s : null; }
  function m3dqLight() {
    var s = m3dqLive(); if (!s) { return; }
    var n = m3dqNow(), was = s.getAttribute('data-m3dq-for'), at = n.at.join(' ');
    s.setAttribute('data-m3dq-for', n.id); s.setAttribute('data-m3dq-places', at);
    if ((was === n.id && n.id) || [V3.hi].concat(V3.also).filter(Boolean).join(' ') === at) { return; }
    V3.hi = n.at[0] || null; V3.also = n.at.slice(1); s.setAttribute('data-m3d-place', V3.hi || '');
    m3dColours(); m3dDraw();
  }
  // the last of the two counts: a question reached with Tab wins over a pointer that rests on another
  // (the browser sends a mouseover without a move when the page scrolls or is redrawn under it), until
  // the pointer is moved again: also when it is moved within the question it came to rest on, which
  // sends no mouseover at all
  // lit where the focus stops (m3dAsked, which also marks the tag), not at every field passed with Tab
  document.addEventListener('focusin', function () { V3.over = null; });
  var m3dqOutT = null;
  document.addEventListener('focusout', function () { if (m3dqLive()) { clearTimeout(m3dqOutT); m3dqOutT = setTimeout(m3dqLight, 170); } });
  document.addEventListener('mousemove', function (e) {
    if (!m3dqLive()) { return; }
    var q = m3dqAsk(e.target);
    if (q !== V3.over) { V3.over = q; m3dqLight(); }
  });
  function m3dqMounted(slot) {
    if (V3.from === 'view') { V3.entries = m3dqEntries(V3.sel); m3dMarkForm(); }
    var see = V3.mode === 'see', d = V3.dims, n = m3dqNow(), what = see ? m3dqWhat() : null;
    var bands = see && !isSetup() && faultKind() === 'bands' && val('orientation') === 'longitudinal' ? m3dqBandsMm() : [], bw = m3dqVal('band_width');
    m3dShow(slot, {place: n.at[0], also: n.at.slice(1), seen: what, tags: see ? [] : m3dqTags(),
      bands: bands.map(function (mm) { return {x_m: d.L / 2 + d.zo - d.W / 2 + mm / 1000, width_m: isNum(bw) ? bw / 1000 : null}; }),
      data: {'data-m3dq-for': n.id, 'data-m3dq-places': n.at.join(' '), 'data-m3dq-width': String(Math.round(d.W * 1000)), 'data-m3dq-coils': Math.round(d.Ru * 2000) + ' ' + Math.round(d.Rr * 2000)}});
    m3dqPaint();
  }
  // an answer changed (typed, chosen or placed on a drawing): the picture follows shortly after
  var m3dqWait = null;
  function m3dqSoon() {
    if (!V3.on || S.view !== 'input') { return; }
    clearTimeout(m3dqWait);
    m3dqWait = setTimeout(function () { if (m3dqLive()) { m3dMount(); } }, 250);
  }

  // ------------------------------------------------------------------ drawn on the exit strip
  // the point s metres after the gap on the exit strip, and the angle of the strip there
  function m3dqAt(P, len, s) {
    var j = 0; while (j < len.seg.length - 1 && s > len.seg[j]) { s -= len.seg[j]; j += 1; }
    var a = P[j], b = P[j + 1], f = Math.max(0, Math.min(1, s / len.seg[j]));
    return {x: a[0] + (b[0] - a[0]) * f, y: a[1] + (b[1] - a[1]) * f, t: Math.atan2(b[1] - a[1], b[0] - a[0])};
  }
  // n lines across the strip as one mesh: line(k, u) is the way from the gap at u (0 to 1) across the width
  function m3dqLines(n, cols, line, lift) {
    var T = window.THREE, d = V3.dims, P = V3.path.slice(V3.pathGap), len = m3dLengths(P), g = new T.PlaneGeometry(1, 1, cols - 1, 2 * n - 1), pos = g.attributes.position, idx = [], half = 0.008;
    for (var k = 0; k < n; k++) {
      for (var i = 0; i < cols; i++) {
        var u = i / (cols - 1), s = line(k, u), z = d.zo + (u - 0.5) * d.W * 0.96;
        [-half, half].forEach(function (e, r) { var q = m3dqAt(P, len, Math.max(0, Math.min(len.total, s + e))); pos.setXYZ((2 * k + r) * cols + i, q.x - Math.sin(q.t) * lift, q.y + Math.cos(q.t) * lift, z); });
        if (i) { var a = 2 * k * cols + i, b = a + cols; idx.push(a - 1, b - 1, a, b - 1, b, a); }
      }
    }
    g.setIndex(idx); pos.needsUpdate = true; g.computeVertexNormals(); g.computeBoundingSphere();
    return g;
  }
  // small round spots at [s, z] on the strip
  function m3dqSpots(at, r, mat) {
    var T = window.THREE, P = V3.path.slice(V3.pathGap), len = m3dLengths(P), im = new T.InstancedMesh(new T.CylinderGeometry(1, 1, 1, 14), mat, at.length), mx = new T.Matrix4(), q = new T.Quaternion(), e = new T.Euler();
    at.forEach(function (p, i) { var o = m3dqAt(P, len, p[0]); e.set(0, 0, o.t); q.setFromEuler(e); im.setMatrixAt(i, mx.compose(new T.Vector3(o.x - Math.sin(o.t) * 0.008, o.y + Math.cos(o.t) * 0.008, p[1]), q, new T.Vector3(r, 0.003, r))); });
    im.frustumCulled = false;
    return im;
  }
  // flat dark strokes on the strip: {s, z, len, wide, high, turn (from along the strip)}
  function m3dqStrokes(list, mat) {
    var T = window.THREE, P = V3.path.slice(V3.pathGap), len = m3dLengths(P), im = new T.InstancedMesh(new T.CylinderGeometry(1, 1, 1, 18), mat, list.length), mx = new T.Matrix4(), q = new T.Quaternion(), r = new T.Quaternion(), e = new T.Euler();
    list.forEach(function (p, i) {
      var o = m3dqAt(P, len, p.s); e.set(0, 0, o.t); q.setFromEuler(e); e.set(0, p.turn || 0, 0); q.multiply(r.setFromEuler(e));
      im.setMatrixAt(i, mx.compose(new T.Vector3(o.x - Math.sin(o.t) * 0.008, o.y + Math.cos(o.t) * 0.008, p.z), q, new T.Vector3(p.len / 2, p.high || 0.003, p.wide / 2)));
    });
    im.frustumCulled = false;
    return im;
  }
  function m3dqSeen(slot, w) {
    var key = w ? JSON.stringify(w) : '';
    if (V3.seenKey !== key) {
      if (V3.seen) { V3.root.remove(V3.seen); m3dFree(V3.seen); V3.mats = V3.mats.filter(function (x) { return !x.seen; }); }
      V3.seen = null; V3.seenKey = key; V3.seenAt = null;
      if (w) { m3dqDraw(w); }
    }
    Object.keys(slot.dataset).forEach(function (n) { if (/^m3dqS[A-Z]/.test(n)) { delete slot.dataset[n]; } });
    slot.setAttribute('data-m3dq-seen', w ? w.kind : '');
    if (V3.seenAt) { Object.keys(V3.seenAt).forEach(function (n) { slot.setAttribute('data-m3dq-s-' + n, String(V3.seenAt[n])); }); }
  }
  function m3dqDraw(w) {
    var T = window.THREE, d = V3.dims, P = V3.path.slice(V3.pathGap), len = m3dLengths(P).total, g = new T.Group(), lo = d.zo - d.W / 2, hi = d.zo + d.W / 2, R = V3.run;
    var m = new T.MeshStandardMaterial({color: m3dPal().band, roughness: 0.75, side: T.DoubleSide}), sc = w.pitch_m ? m3dvDrawnMarks({pitch_m: w.pitch_m}) : null, gap = sc ? sc.gap : 0.34, n = Math.max(1, Math.floor(len / gap)), at = {};
    V3.mats.push({mat: m, role: 'band', seen: true, place: null, keep: true});
    function put(o) { o.userData.place = 'strip'; g.add(o); }
    function along(z0, z1) {
      put(new T.Mesh(m3dRibbon(P, z0, z1, 0.008), m));
      var ring = new T.Mesh(new T.CylinderGeometry(1, 1, 1, 56, 1, true), m); ring.rotation.x = Math.PI / 2; ring.scale.set(d.Rr + 0.006, z1 - z0, d.Rr + 0.006); ring.position.set(R.xR, R.yR, (z0 + z1) / 2); put(ring);
    }
    // rings and patches round the coil after the mill, on its outside
    function coil(z0, z1, arcs) {
      for (var a = 0; a < (arcs || 1); a++) {
        var c = new T.Mesh(arcs ? new T.CylinderGeometry(1, 1, 1, 20, 1, true, a * 2 * Math.PI / arcs, Math.PI / arcs) : new T.CylinderGeometry(1, 1, 1, 56, 1, true), m);
        c.rotation.x = Math.PI / 2; c.scale.set(d.Rr + 0.006, z1 - z0, d.Rr + 0.006); c.position.set(R.xR, R.yR, (z0 + z1) / 2); c.userData.place = 'rewind'; g.add(c);
      }
    }
    if (w.kind === 'rings' && w.shape) {
      var q = 0.09 * d.W;
      if (w.shape === 'coil_whole') { coil(lo, hi, 5); at.lines = 5; }                 // broken up, so that the coil is still seen
      else if (w.shape === 'coil_lane') { coil(d.zo + 0.1 * d.W, d.zo + 0.1 * d.W + q); at.lines = 1; }
      else if (w.shape === 'coil_edges') { coil(lo, lo + q); coil(hi - q, hi); at.lines = 2; }
      else {
        var np = 22, im = new T.InstancedMesh(new T.CylinderGeometry(1, 1, 1, 14), m, np), mx = new T.Matrix4(), qt = new T.Quaternion(), up = new T.Vector3(0, 1, 0), v = new T.Vector3();
        for (var ip = 0; ip < np; ip++) {
          var ap = 2 * Math.PI * ((ip * 0.618034 + 0.1) % 1); v.set(Math.cos(ap), Math.sin(ap), 0); qt.setFromUnitVectors(up, v);
          im.setMatrixAt(ip, mx.compose(new T.Vector3(R.xR + v.x * (d.Rr + 0.004), R.yR + v.y * (d.Rr + 0.004), lo + d.W * (0.08 + 0.84 * ((ip * 0.754878 + 0.3) % 1))), qt, new T.Vector3(0.045, 0.006, 0.045)));
        }
        im.frustumCulled = false; im.userData.place = 'rewind'; g.add(im); at.lines = np;
      }
    }
    else if (w.kind === 'along') { [0.25, 0.5, 0.75].forEach(function (u) { var z = lo + u * d.W; along(z - 0.012 * d.W, z + 0.012 * d.W); }); at.lines = 3; }
    else if (w.kind === 'edges') {
      var e = Math.max(0.03, 0.08 * d.W);
      along(hi - e, hi); if (w.sides !== 'one') { along(lo, lo + e); }
      at.edges = w.sides === 'one' ? 1 : 2;
    } else if (w.kind === 'rings') {
      // three rings on each end face of the coil after the mill
      [-1, 1].forEach(function (s) { [0.3, 0.6, 0.9].forEach(function (f) {
        var tube = Math.max(0.008, 0.045 * (d.Rr - d.cr)), t = new T.Mesh(new T.TorusGeometry(d.cr + (d.Rr - d.cr) * f, tube, 8, 64), m);
        t.scale.z = 0.4; t.position.set(R.xR, R.yR, d.zo + s * (d.W / 2 + 0.006)); t.userData.place = 'rewind'; g.add(t);
      }); });
      at.lines = 3;
    } else if (w.kind === 'dots' && w.shape === 'along') {
      [0.2, 0.36, 0.55, 0.78].forEach(function (u) { var z = lo + u * d.W; along(z - 0.006 * d.W, z + 0.006 * d.W); }); at.lines = 4;
    } else if (w.shape === 'line') {
      along(d.zo + 0.17 * d.W, d.zo + 0.19 * d.W); at.lines = 1;       // wide enough to be one line in the small picture
    } else if (w.kind === 'scratches' || w.kind === 'folds') {
      // short strokes, few of them, spread over the strip; the same places every time
      var fold = w.kind === 'folds', many = fold ? 5 : 16, turn = w.shape === 'angled' ? 0.6 : w.shape === 'across' ? Math.PI / 2 : 0, size = w.shape === 'across' ? 0.7 * d.W : fold ? 0.34 : 0.13, parted = w.shape === 'split', list = [];
      for (var i = 0; i < many; i++) {
        list.push({s: len * (fold ? 0.12 + 0.68 * (i + 0.5) / many : 0.06 + 0.86 * ((i * 0.618034 + 0.2) % 1)), z: w.shape === 'across' ? d.zo : lo + d.W * (0.16 + 0.68 * ((i * 0.754878 + 0.3) % 1)), len: size * (fold ? 1 : 0.7 + 0.6 * ((i * 0.41) % 1)), wide: fold ? 0.024 : 0.011, high: fold ? 0.012 : 0.003, turn: turn});
      }
      // the foil parted along the fold: its two edges, a little apart
      if (parted) { list = [].concat.apply([], list.map(function (p) { return [-1, 1].map(function (e) { return Object.assign({}, p, {z: p.z + e * 0.022, wide: 0.012}); }); })); }
      put(m3dqStrokes(list, m)); at.lines = list.length;
    } else if (w.kind === 'holes' || w.kind === 'irregular' || w.kind === 'dots') {
      var spots = [], k;
      if (w.kind === 'holes' && sc) { for (k = 0; k < n; k++) { spots.push([(k + 0.5) * gap, d.zo]); } }
      else { for (k = 0; k < 46; k++) { spots.push([len * ((k * 0.618034 + 0.13) % 1), lo + d.W * (0.06 + 0.88 * ((k * 0.754878 + 0.3) % 1))]); } }
      put(m3dqSpots(spots, w.kind === 'holes' ? 0.022 : 0.03, m)); at.lines = spots.length;
    } else {
      var skew = 0.4 * d.W, f = {across: function () { return 0; }, diagonal: function (u) { return (u - 0.5) * 2 * skew; }, chevron: function (u) { return skew * (0.5 - Math.abs(2 * u - 1)); }}[w.kind] || function () { return 0; };
      [0.008].concat(w.faces === 'both' ? [-0.008] : []).forEach(function (lift) { put(new T.Mesh(m3dqLines(n, w.kind === 'across' ? 2 : 17, function (k, u) { return (k + 0.5) * gap + f(u); }, lift), m)); });
      at.lines = n; at.faces = w.faces === 'both' ? 2 : 1;
    }
    if (w.shape) { at.shape = w.shape; }
    if (sc) { at.pitch = w.pitch_m; at.gap = gap; at.every = sc.every; }
    V3.seenAt = at; V3.seen = g; V3.root.add(g);
  }

  // ------------------------------------------------------------------ the result of holes, edge faults and the kinds after them
  function m3dfResult(sum) { return !!sum && !!sum.fault_kind && !!sum.fault_view; }
  function m3dfLive() { return V3.on && M.mill_places; }
  function m3dfName(r) {
    if (!m3dfLive()) { return '<strong>' + esc(r.name) + '</strong>'; }
    return '<button type="button" class="btn link m3df-pick" data-m3df="' + esc(r.id) + '" aria-pressed="' + (V3.fault === r.id ? 'true' : 'false') + '" title="Show its place on the mill"><strong>' + esc(r.name) + '</strong></button>';
  }
  // the cause shown: the one selected, else the one that fits best; none when the answers single out none
  // while the spacing is drawn, its own cause
  function m3dfCause(sum) { var mk = m3dvOn(sum) === 'marks' ? m3dvData(sum, 'marks').cause : null, id = mk || V3.fault || sum.fault_view.best_id; return sum.fault_view.rows.filter(function (r) { return r.id === id; })[0] || null; }
  function m3dfPlace(sum, c) {
    var mk = m3dvIds(sum).indexOf('marks') >= 0 ? m3dvData(sum, 'marks') : null;
    return mk && mk.available && mk.cause === c.id ? mk.place : M.mill_places.fault_causes[c.id];       // the roll whose turn the spacing fits, else the table
  }
  function m3dfCard(sum) {
    var rid = String(S.run && S.run.id), k = m3dqKind(sum.fault_kind, m3dfGet), w = m3dWords(), bar = m3dvBar(sum);
    if (V3.mode !== 'result' || V3.runId !== rid) { V3.runId = rid; V3.fault = null; m3dvForget(); bar = m3dvBar(sum); }
    return '<section class="card noprint m3dcard" id="onmill"><h2>' + esc(w.card) + '</h2>' +
      '<p class="howto">How to read this: orange is the part where the selected cause sits' + (k && k.draw !== 'none' ? ', dark is the fault' : '') + '. Select a cause in the shortlist to move it.</p>' + (m3dvIds(sum).indexOf('values') >= 0 ? m3dvalHow() : '') +
      '<div class="m3d m3df" data-m3d="result" data-m3d-state="loading" role="group" aria-label="The mill in 3D with the selected cause">' + m3dLegend(k && k.draw !== 'none' ? k.legend : false) +
      '<div class="m3d-grid">' + (bar ? '<div class="m3ds-bar" data-m3dv-part="bar">' + bar + '</div>' : '') + m3dStage(true) + '<div class="m3d-side" id="m3d-side">' + m3dfSide(sum) + '</div></div>' + m3dHonest(w.motion) + '</div></section>';
  }
  function m3dfSide(sum) {
    var c = m3dfCause(sum), h = m3dvPanel(sum), s = m3dfSeen(sum);
    var own = m3dqKind(sum.fault_kind, m3dfGet), drawn = own && own.note ? '<p class="small">' + esc(own.note) + '</p>' : '';
    if (!c) { return h + '<p>Your answers do not single out one cause. Select one in the shortlist to see its place.</p>' + drawn; }
    var id = m3dfPlace(sum, c), p = id && m3dPlace(id);
    h += '<p class="small soft m3d-for">' + (V3.fault === c.id || c.id !== sum.fault_view.best_id ? 'Selected cause' : 'Best-fitting cause') + '</p><h3>' + esc(c.name) + '</h3><p>' + esc(c.standing_words) + '</p>' +
      '<p>Where on the mill: <strong>' + esc(p ? p.label : 'not placed') + '</strong>.' + (id === M.mill_places.off.id ? ' It comes from a place that is not drawn here.' : '') + '</p>';
    if (s && s.kind === 'edges') { h += '<p class="small">' + (s.sides === 'one' ? 'One edge is drawn dark: which one is not asked.' : s.sides ? 'Both edges are drawn dark.' : 'Both edges are drawn dark: you did not say which.') + ' Wider than to scale.' + '</p>'; }
    if (s && s.kind === 'holes') { h += '<p class="small">' + (s.pitch_m ? 'Holes drawn at the spacing you entered, in the middle of the strip.' : 'The holes are drawn anywhere on the strip.') + '</p>'; }
    return h + drawn + '<p class="small soft">' + esc(m3dWords().published) + '</p>';
  }
  function m3dfGet(id) { return (S.runAnswers && S.runAnswers.values || {})[id]; }
  function m3dfSeen(sum) {
    return m3dqFault(sum.fault_kind, m3dfGet, m3dqPitch(m3dfGet('pitch_observations'), m3dfGet('exit_speed')));
  }
  function m3dfShow(sum) {
    var c = m3dfCause(sum), id = c ? m3dfPlace(sum, c) : null, on = id && id !== M.mill_places.off.id;
    m3dfRows();
    return {place: on ? id : null, name: on ? c.name : '', seen: m3dfSeen(sum), data: {'data-m3d-cause': c ? c.id : '', 'data-m3df-at': id || ''}};
  }
  function m3dfRows() {
    var c = m3dfCause(S.summary);
    app.querySelectorAll('[data-m3df]').forEach(function (b) {
      var on = !!c && b.getAttribute('data-m3df') === c.id;
      b.setAttribute('aria-pressed', on ? 'true' : 'false'); b.closest('li').classList.toggle('m3df-here', on);
    });
  }
  document.addEventListener('click', function (e) {
    var t = V3.on && e.target.closest && e.target.closest('button[data-m3df]');
    if (!t || !m3dfResult(S.summary)) { return; }
    V3.fault = t.getAttribute('data-m3df');
    if (V3.show) { V3.show = ''; V3.val = ''; }           // the overlay has a part of its own: the cause selected is shown instead
    m3dfRows();
    if (!V3.r || !V3.root || V3.mode !== 'result' || !V3.slot) { return; }
    var bar = V3.slot.querySelector('[data-m3dv-part="bar"]'), side = V3.slot.querySelector('#m3d-side'), c = m3dfCause(S.summary), p = m3dPlace(m3dfPlace(S.summary, c));
    if (bar) { bar.innerHTML = m3dvBar(S.summary); }
    side.innerHTML = m3dfSide(S.summary); side.scrollTop = 0;
    m3dShow(V3.slot, m3dShowCause(S.summary)); m3dColours(); m3dDraw(); m3dPin();
    announce(c.name + ': ' + (p ? p.label : 'not placed') + '.');
  });
