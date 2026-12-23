  // ------------------------------------------------------------------ the 3D view: the computed values where they act (issue 97)
  // "Computed values" of "Show": the values the result holds for the pass shown (summary mill_values;
  // band_plain._mill_values), each drawn at its place by the table band_plain.MILL_VALUES (sent as
  // meta.mill_places.values: glyph, direction, unit, what to look for) and listed in the panel. The
  // length of an arrow compares values of one kind within this result (the passes of the route); the
  // longest of each kind is named above the picture. Directions are the table's; a value below zero
  // turns its arrow round. Force, tensions, speeds and slip are drawn at once, the others when they are
  // selected. Nothing is worked out here but the lengths of the arrows.
  M3DV_GO.values = 'values';
  M3DV_VIEWS.values = {az: -0.17, el: 0.24, parts: ['work_rolls', 'backup_rolls', 'stand'], hold: true};
  M3DV_VIEWS.coil = {az: 0.35, el: 0.16, parts: ['rewind']};
  var M3DVAL_GO = {coil_pressure: 'coil', drive_power: 'whole'}, M3DVAL_LONG = {tension: 1.0, speed: 0.95}, M3DVAL_STEP = 2600;
  // the table has one row more for each value beside the published causes (fault_values): a plate at its part
  function m3dvalRow(id) { return M.mill_places.values.concat(M.mill_places.fault_values).filter(function (v) { return v.id === id; })[0]; }
  function m3dvalOf(d, id) { return d.values.filter(function (v) { return v.id === id; })[0] || null; }
  function m3dvalText(id, x) { var q = m3dvalRow(id); return (x * q.per + q.add < 0 ? '−' : '') + sig(Math.abs(x * q.per + q.add), q.digits) + ' ' + q.unit; }
  function m3dvalWords(v) { return m3dvalText(v.id, v.value) + (isNum(v.stress_pa) ? ' (' + m3dvSigned(v.stress_pa / 1e6).replace('+', '') + ' MPa)' : ''); }
  // the view that shows a value: its own, else by the part it belongs to
  function m3dvalView(id) { return M3DVAL_GO[id] || (S.summary.fault_kind && {rewind: 'coil', gauge: 'exit'}[m3dvalRow(id).place]) || 'values'; }
  function m3dvalHow() { return '<p class="howto m3dval-how">' + esc(m3dWords().values_how) + '</p>'; }
  // the longest arrow of each kind: {kind: {most, id, pass}}, over every pass of this result
  function m3dvalScale(sum) {
    var out = {}, of = m3dsResult(sum) ? sum.setup_view.passes.map(function (p) { return {name: m3dsName(p), d: p.mill_values}; }) : [{name: '', d: ((sum.fault_kind ? sum.fault_view : sum.strip_view) || {}).mill_values}];
    of.forEach(function (p) {
      ((p.d || {}).values || []).forEach(function (v) {
        var k = m3dvalRow(v.id).kind, x = Math.abs(v.value);
        if (k && x > 0 && (!out[k] || x > out[k].most)) { out[k] = {most: x, id: v.id, pass: p.name}; }
      });
    });
    return out;
  }
  function m3dvalDrawn(d, id) { var q = m3dvalRow(id); return !!m3dvalOf(d, id) && (q.shown || V3.val === id); }
  // above the picture: what the length of an arrow means
  function m3dvalLegend(sum) {
    if (m3dvOn(sum) !== 'values') { return ''; }
    var d = m3dvData(sum, 'values'), sc = m3dvalScale(sum), w = m3dWords();
    if (sum.fault_kind && !(V3.val && m3dvalRow(V3.val).kind)) { return ''; }       // no arrow is drawn
    return '<p class="m3dval-scale"><b>' + esc(w.values_scale) + ':</b> ' + M.mill_places.value_kinds.filter(function (k) { return sc[k.id] && d.values.some(function (v) { return m3dvalRow(v.id).kind === k.id && m3dvalDrawn(d, v.id); }); }).map(function (k) {
      var s = sc[k.id];
      return '<span data-m3dval-kind="' + k.id + '"><i style="background:var(' + k.token + ')" aria-hidden="true"></i>' + esc(k.label) + ', longest = ' + (s.pass ? esc(s.pass) + ', ' : '') + esc(m3dvalText(s.id, s.most)) + '</span>';
    }).join('; ') + '. ' + esc(w.values_scale_note) + '</p>';
  }
  // the panel: the hints, the values (the way in for the keyboard), what is missing
  M3DV_WORDS.values = function (sum, d) {
    var w = m3dWords(), by = {};
    d.missing.forEach(function (x) { (by[x.reason] = by[x.reason] || []).push(m3dvalRow(x.id).name); });
    var tok = {}; M.mill_places.value_kinds.forEach(function (k) { tok[k.id] = k.token; });
    return (d.hints.length ? '<ul class="m3dval-hints">' + d.hints.map(function (h) {
      return '<li data-m3dval-hint="' + esc(h.id) + '"><b>' + esc(h.text) + '</b><details class="small"><summary>' + esc(w.values_why) + '</summary>' + esc(h.why) + ' ' + esc(w.values_hint) + '</details></li>';
    }).join('') + '</ul>' : '') + '<ul class="m3dval-list" aria-label="' + esc(w.values) + '">' + d.values.map(function (v) {
      var q = m3dvalRow(v.id), on = V3.val === v.id, warn = d.hints.some(function (h) { return h.quantity === v.id; });
      return '<li' + (on ? ' class="on"' : '') + '><button type="button" data-m3dval="' + v.id + '" aria-pressed="' + (on ? 'true' : 'false') + '"><i style="background:var(' + (tok[q.kind] || (v.id === 'forward_slip' ? tok.speed : '--m3-v-other')) + ')" aria-hidden="true"></i><span>' + esc(q.name) + (warn ? ' <span class="m3d-mark" aria-hidden="true">!</span><span class="sr"> (see the hint)</span>' : '') + '</span><b>' + esc(m3dvalWords(v)) + '</b></button>' +
        (on ? '<div class="small m3dval-more"><p><strong>' + esc(w.values_look) + ':</strong> ' + esc(q.look) + '</p>' + (v.unreliable ? '<p>' + esc(w.values_slip) + '</p>' : '') + [v.derived, v.note].map(function (t) { return t ? '<p>' + esc(t) + '</p>' : ''; }).join('') +
          (v.points ? '<p>' + v.points.map(function (p) { return esc(v.points[0] === p ? cap(p.at) : p.at) + ' ' + esc(m3dvalText(v.id, p.pressure_pa)); }).join(', ') + '.</p>' : '') + (isNum(v.entry_thickness_m) && isNum(v.exit_thickness_m) ? '<p>From ' + esc(gauge(v.entry_thickness_m)) + ' to ' + esc(gauge(v.exit_thickness_m)) + '.</p>' : '') + '<p class="soft">Drawn: ' + esc(q.direction) + '</p></div>' : '') + '</li>';
    }).join('') + '</ul>' + (d.missing.length ? '<p class="small" data-m3dval-missing="1"><strong>' + esc(w.values_missing) + ':</strong> ' + Object.keys(by).map(function (r) { return esc(by[r].map(function (n, i) { return i ? n.charAt(0).toLowerCase() + n.slice(1) : n; }).join(', ')) + ' (' + esc(r) + ')'; }).join('; ') + '.</p>' : '') +
      '<p class="small">' + esc(w.values_note) + '</p>';
  };

  // ------------------------------------------------------------------ the glyphs
  function m3dvalMat(ov, token, faint) {
    var T = window.THREE, k = token + (faint ? '|f' : '');
    if (!ov.ink[k]) {
      var c = new T.Color(m3dTok(token));
      ov.ink[k] = new T.MeshStandardMaterial({color: c, emissive: c, emissiveIntensity: 0.35, roughness: 0.8, metalness: 0, side: T.DoubleSide, transparent: !!faint, opacity: faint ? 0.5 : 1});
    }
    return ov.ink[k];
  }
  // a piece of a ring about the z axis, from the x axis on (the library is served without a torus)
  function m3dvalArc(R, r, angle) {
    var g = new window.THREE.PlaneGeometry(1, 1, 40, 8), pos = g.attributes.position;
    for (var j = 0; j <= 8; j++) { for (var i = 0; i <= 40; i++) {
      var a = angle * i / 40, b = 2 * Math.PI * j / 8, q = R + r * Math.cos(b); pos.setXYZ(j * 41 + i, q * Math.cos(a), q * Math.sin(a), r * Math.sin(b));
    } }
    pos.needsUpdate = true; g.computeVertexNormals(); g.computeBoundingSphere();
    return g;
  }
  M3DV_BUILD.values = function (ov, sum, d) {
    var T = window.THREE, D = V3.dims, sc = m3dvalScale(sum), tok = {}, arrows = 0, turned = [], drawn = [];
    M.mill_places.value_kinds.forEach(function (k) { tok[k.id] = k.token; });
    ov.ink = {}; ov.pale = true; ov.vals = []; ov.boxes = [];
    var gC = new T.CylinderGeometry(1, 1, 1, 14), gH = new T.CylinderGeometry(0, 1, 1, 20), gB = new T.BoxGeometry(1, 1, 1), none = new T.MeshBasicMaterial({visible: false}), up = new T.Vector3(0, 1, 0);
    var zw = D.L / 2 + 0.3, hx = Math.max(D.rb, D.rb2) + 0.1, post = 0.18, yW = D.rw + 0.003, yB = yW + D.rw + D.rb, yTop = yB + D.rb + 0.42, yBot = -(yW + D.rw + 2 * D.rb2) - 0.3;
    var zF = zw + 0.22, x0 = hx + post + 0.08, zS = D.zo + D.W / 2 + 0.1, zT = D.zo + D.W * 0.25;
    var longF = 0.85 * yTop;
    function vec(x, y, z) { return new T.Vector3(x, y, z); }
    function ink(id, token) { return m3dvalMat(ov, V3.val === id ? '--orange' : token, (m3dvalOf(d, id) || {}).unreliable); }
    function put(g, m, id, pos, scale, dir) {
      var o = new T.Mesh(g, m); o.position.copy(pos); o.scale.copy(scale); if (dir) { o.quaternion.setFromUnitVectors(up, dir); }
      o.userData.val = id; ov.group.add(o); return o;
    }
    function box(id, m, x, y, z, w, h, t) { put(gB, m, id, vec(x, y, z), vec(w, h, t)); }
    // an arrow from a point: its length is the value's, whatever the head needs
    function arrow(id, m, from, dir, len, thick) {
      var k = Math.min(1, len / 0.22) * (thick || 1), h = Math.min(0.15 * (thick || 1), len * 0.55), end = from.clone().addScaledVector(dir, len), mid = from.clone().addScaledVector(dir, len / 2);
      if (len < 1e-4) { return end; }
      put(gC, m, id, from.clone().addScaledVector(dir, (len - h) / 2), vec(0.02 * k, len - h, 0.02 * k), dir);
      put(gH, m, id, from.clone().addScaledVector(dir, len - h / 2), vec(0.056 * k, h, 0.056 * k), dir);
      put(gC, none, id, mid, vec(0.075, len + 0.06, 0.075), dir);
      ov.boxes.push({id: id, pts: [from, end]}); arrows += 1;
      return end;
    }
    function tag(id, p, text, full) { ov.vals.push({id: id, p: p, short: text, text: full || m3dvalRow(id).short + ' ' + text, sel: V3.val === id, faint: !!(m3dvalOf(d, id) || {}).unreliable}); }
    // the length of a value: a share of the longest of its kind
    function len(id, most) { var v = m3dvalOf(d, id), s = sc[m3dvalRow(id).kind]; return s ? Math.abs(v.value) / s.most * most : 0; }
    function sign(id) { if (m3dvalOf(d, id).value < 0) { turned.push(id); return -1; } return 1; }
    function on(id) { var y = m3dvalDrawn(d, id); if (y) { drawn.push(id); } return y; }
    function val(id) { return m3dvalText(id, m3dvalOf(d, id).value); }
    if (on('roll_force')) {
      var mf = ink('roll_force', tok.force), lf = len('roll_force', longF), sf = sign('roll_force'), tip = null;
      [1, -1].forEach(function (s) { var a = sf > 0 ? 0.03 : 0.03 + lf, e = arrow('roll_force', mf, vec(0, s * a, zF), vec(0, s * sf, 0), lf, 1.35); if (s > 0) { tip = vec(0, Math.max(e.y, a) * 0.8, zF); } });
      tag('roll_force', tip, val('roll_force'));
      if (V3.val === 'roll_force') {       // on through the backup rolls into the housing
        var t = 0.014, yu = yTop + 0.12, yd = yBot - 0.12, xp = hx + post / 2, za = zw + 0.17;
        [[0, (lf + yu) / 2, t, Math.max(0, yu - lf)], [0, (yd - lf) / 2, t, Math.max(0, -yd - lf)], [0, yu, 2 * xp, t], [0, yd, 2 * xp, t], [-xp, (yu + yd) / 2, t, yu - yd], [xp, (yu + yd) / 2, t, yu - yd]].forEach(function (b) { box('roll_force', mf, b[0], b[1], za, b[2], b[3], t); });
      }
    }
    [['tension_entry', -1], ['tension_exit', 1]].forEach(function (x) {
      if (!on(x[0])) { return; }
      var l = len(x[0], M3DVAL_LONG.tension), s = sign(x[0]), a = x[1] * (s > 0 ? x0 : x0 + l), v = m3dvalOf(d, x[0]);
      arrow(x[0], ink(x[0], tok.tension), vec(a, 0.1, zT), vec(x[1] * s, 0, 0), l, 1.2);
      tag(x[0], vec(x[1] * (x0 + l * 0.6), 0.1, zT), val(x[0]), m3dvalRow(x[0]).short + ' ' + m3dvalWords(v));
    });
    // below the strip line: the strip in, the roll surface (the lower roll's) and the strip out. The last two start at one line, so that the
    // farther one is the faster one
    var ends = {};
    [['speed_entry', -0.03], ['speed_roll', -0.23], ['speed_exit', -0.03]].forEach(function (x) {
      if (!on(x[0])) { return; }
      var l = len(x[0], M3DVAL_LONG.speed), s = sign(x[0]), a = x[0] === 'speed_entry' ? -x0 - (s > 0 ? l : 0) : x0 + (s > 0 ? 0 : l), e = arrow(x[0], ink(x[0], tok.speed), vec(a, x[1], zS), vec(s, 0, 0), l);
      ends[x[0]] = e.x; tag(x[0], vec((a + e.x) / 2, x[1], zS), val(x[0]));
    });
    if (on('forward_slip')) {
      var yS = -0.13, ms = ink('forward_slip', tok.speed), ra = ends.speed_roll, rb = ends.speed_exit, ps = vec(isNum(rb) ? rb : x0, yS, zS), sl = m3dvalOf(d, 'forward_slip');
      if (isNum(ra) && isNum(rb)) {
        [ra, rb].forEach(function (x) { box('forward_slip', ms, x, yS, zS, 0.008, 0.26, 0.02); });
        sign('forward_slip');
        // the way the strip runs ahead of the roll: from the roll's tip to the strip's
        // (the two lines are at the tips; a short way is drawn with an arrow that can still be seen)
        var way = rb < ra ? -1 : 1, ls = Math.max(0.2, Math.abs(rb - ra));
        arrow('forward_slip', ms, vec((ra + rb) / 2 - way * ls / 2, yS, zS), vec(way, 0, 0), ls, 0.85);
        ps = vec((ra + rb) / 2, yS, zS);
      }
      tag('forward_slip', ps, val('forward_slip'), m3dvalRow('forward_slip').short + ' ' + val('forward_slip') + (sl.unreliable ? ', not reliable' : ''));
    }
    if (on('roll_torque')) {
      var mt = ink('roll_torque', tok.torque), at = len('roll_torque', 1.2 * Math.PI), st = sign('roll_torque'), rr = Math.max(0.3, D.rw * 1.15), zq = zF + 0.08;
      [1, -1].forEach(function (s) {
        // on the outer side of each roll; seen from the operator side the upper roll turns to the left, the lower one to the right
        var w = s * st, c = vec(0, s * yW, zq), a0 = s * (st > 0 ? -0.1 : 1.1) * Math.PI, arc = m3dvalArc(rr, 0.024, at), o = put(arc, mt, 'roll_torque', c, vec(1, 1, 1)), ae = a0 + w * at;
        o.rotation.z = w > 0 ? a0 : a0 - at;
        put(gH, mt, 'roll_torque', vec(c.x + rr * Math.cos(ae), c.y + rr * Math.sin(ae), zq), vec(0.07, 0.16, 0.07), vec(-w * Math.sin(ae), w * Math.cos(ae), 0));
        arrows += 1;
        put(gC, none, 'roll_torque', c, vec(rr + 0.05, 0.08, rr + 0.05), vec(0, 0, 1));
        ov.boxes.push({id: 'roll_torque', pts: [vec(-rr, s * 0.05, zq), vec(rr, c.y + s * rr, zq)]});
      });
      tag('roll_torque', vec(rr, yW, zq), val('roll_torque'));
    }
    if (on('contact_length')) {
      var mc = ink('contact_length', '--m3-v-other');
      box('contact_length', mc, -0.25, 0, zF + 0.1, 0.5, 0.03, 0.03); [-0.5, 0].forEach(function (x) { box('contact_length', mc, x, 0, zF + 0.1, 0.03, 0.22, 0.03); });
      ov.boxes.push({id: 'contact_length', pts: [vec(-0.5, -0.11, zF), vec(0.02, 0.11, zF)]});
      tag('contact_length', vec(-0.5, 0.1, zF + 0.1), val('contact_length'), 'Contact length ' + val('contact_length') + ', drawn larger');
    }
    if (on('reduction')) {
      var mr = ink('reduction', '--m3-v-other'), vr = m3dvalOf(d, 'reduction'), h1 = 0.5;
      box('reduction', mr, -0.36, 0, zF + 0.1, 0.09, h1, 0.03); box('reduction', mr, 0.36, 0, zF + 0.1, 0.09, h1 * Math.max(0, 1 - vr.value), 0.03);
      ov.boxes.push({id: 'reduction', pts: [vec(-0.41, -h1 / 2, zF), vec(0.41, h1 / 2, zF)]});
      tag('reduction', vec(-0.36, h1 / 2, zF + 0.1), val('reduction'), 'Reduction ' + val('reduction') + (isNum(vr.exit_thickness_m) ? ', ' + gauge(vr.entry_thickness_m) + ' to ' + gauge(vr.exit_thickness_m) : ''));
    }
    [['drive_power', V3.anchors.drive], ['temperature_strip', vec(x0 + 0.35, 0.03, D.zo + D.W * 0.4)], ['temperature_roll', vec(0, yW + D.rw * 0.5, D.L / 2)]].forEach(function (x) { if (on(x[0])) { tag(x[0], x[1].clone(), val(x[0])); } });
    if (on('coil_pressure')) {
      var C = V3.coils.rewind, vc = m3dvalOf(d, 'coil_pressure'), mp = ink('coil_pressure', tok.pressure), zc = D.zo + D.W / 2 + 0.04, room = (C.R - C.c) * 0.42;
      vc.points.forEach(function (p, k) {
        var r = C.c + (C.R - C.c) * {core: 0, middle: 0.5, outside: 1}[p.at], l = Math.max(0, p.pressure_pa) / vc.value * room;
        [0.5, 1.17, 1.83].forEach(function (f, j) {
          var u = vec(Math.cos(f * Math.PI + k * 0.35), Math.sin(f * Math.PI + k * 0.35), 0);
          if (l > 0) { arrow('coil_pressure', mp, vec(C.x + u.x * (r + l), C.y + u.y * (r + l), zc), u.clone().negate(), l, 0.8); }
          if (!j) { tag('coil_pressure', vec(C.x + u.x * r, C.y + u.y * r, zc), m3dvalText('coil_pressure', p.pressure_pa), cap(p.at) + ' ' + m3dvalText('coil_pressure', p.pressure_pa)); }
        });
      });
    }
    M.mill_places.fault_values.forEach(function (q) { if (on(q.id)) { tag(q.id, V3.anchors[q.place].clone(), val(q.id)); } });
    if (on('stand_vibration')) {
      var mv = ink('stand_vibration', '--m3-v-other'), xv = hx + post + 0.14;
      [1, -1].forEach(function (s) { arrow('stand_vibration', mv, vec(xv, yB, zw), vec(0, s, 0), 0.34, 1.1); });
      tag('stand_vibration', vec(xv, yB + 0.1, zw), val('stand_vibration'));
    }
    // the view holds the arrows at their longest, so that it stays when the pass changes
    ov.hold = [vec(-x0 - M3DVAL_LONG.tension, 0.2, zS), vec(x0 + M3DVAL_LONG.tension, 0.2, zS), vec(-x0 - M3DVAL_LONG.tension, -0.1, zT), vec(x0 + M3DVAL_LONG.tension, -0.1, zT)];
    ov.data = {drawn: drawn.join(' '), arrows: arrows, turned: turned.join(' '), sel: V3.val && drawn.indexOf(V3.val) >= 0 ? V3.val : '', hints: d.hints.map(function (h) { return h.id; }).join(' ')};
  };
  // the plates: beside their arrows, never on one another nor on the buttons, kept off the arrows and
  // the roll gap where there is room. The selected one is set first and always whole; another that
  // finds no room is shortened to its value, then left to the list
  function m3dvalPlates(taken, lead) {
    var ov = V3.ov, w = V3.sizeW, h = V3.sizeH, out = '', T = window.THREE, soft = ov.boxes.map(function (b) {
      var a = m3dProj(b.pts[0]), c = m3dProj(b.pts[1]); return {id: b.id, x0: Math.min(a.x, c.x) - 5, x1: Math.max(a.x, c.x) + 5, y0: Math.min(a.y, c.y) - 5, y1: Math.max(a.y, c.y) + 5};
    }), g = m3dProj(new T.Vector3(0, 0, V3.dims.L / 2)), gap = {x0: g.x - 24, x1: g.x + 24, y0: g.y - 16, y1: g.y + 16};
    ov.vals.slice().sort(function (a, b) { return (b.sel ? 1 : 0) - (a.sel ? 1 : 0); }).forEach(function (v) {
      var q = m3dProj(v.p), best = null;
      if (!(q.z < 1 && q.x > 0 && q.x < w && q.y > 0 && q.y < h)) { return; }
      [v.text, v.short].forEach(function (text, k) {
        if (best) { return; }
        var tw = 20 + 6.9 * text.length;
        for (var r = 26; r <= 170; r += 18) {
          for (var j = 0; j < 12; j++) {
            var a = j * Math.PI / 6, cx = q.x + Math.cos(a) * (r + tw / 2 * Math.abs(Math.cos(a))), cy = q.y + Math.sin(a) * r, b = {x0: cx - tw / 2, y0: cy - 10, x1: cx + tw / 2, y1: cy + 10}, c = r + (Math.sin(a) > 0.1 ? 6 : 0);
            if (b.x0 < 4 || b.y0 < 4 || b.x1 > w - 4 || b.y1 > h - 4 || taken.some(function (o) { return m3dOver(b, o, 3) > 0; })) { continue; }
            soft.forEach(function (o) { c += m3dOver(b, o, 0) > 0 ? (o.id === v.id ? 80 : 30) + m3dOver(b, o, 0) * 0.12 : 0; }); c += m3dOver(b, gap, 0) * 0.3;
            if (!best || c < best.c) { best = {c: c, r: b, text: text, w: tw}; }
          }
        }
        if (best && !k && !v.sel && best.r && best.c > 190) { best = null; }
      });
      if (!best) { return; }
      taken.push(best.r); lead(q.x, q.y, best.r, v.sel ? 'on' : 'b');
      out += '<span class="m3dval-tag' + (v.sel ? ' on' : '') + (v.faint ? ' faint' : '') + '" data-m3dval-tag="' + v.id + '" style="left:' + best.r.x0.toFixed(1) + 'px;top:' + best.r.y0.toFixed(1) + 'px;width:' + best.w.toFixed(1) + 'px">' + esc(best.text) + '</span>';
    });
    return out;
  }

  // ------------------------------------------------------------------ choosing a value
  function m3dvalPick(id) {
    var sum = S.summary, d = m3dvData(sum, 'values'), v = m3dvalOf(d, id);
    if (m3dvOn(sum) !== 'values' || !v) { return; }
    m3dvalStop();
    V3.val = V3.val === id ? '' : id;
    if (V3.mode === 'setup') { V3.side = 'pass'; V3.sel = null; m3dsPaint(); } else { m3dvCausePaint(sum); }
    if (!V3.touched) { var go = V3.val ? m3dvalView(V3.val) : sum.fault_kind ? 'whole' : 'values'; if (V3.view !== go) { m3dView(go, true); m3dDraw(); } }
    var side = V3.slot.querySelector('#m3d-side'), li = V3.val && side.querySelector('.m3dval-list li.on');
    if (li) { var a = li.getBoundingClientRect(), b = side.getBoundingClientRect(); if (a.top < b.top || a.bottom > b.bottom) { side.scrollTop += a.top - b.top - 8; } }
    announce(V3.val ? m3dvalRow(id).name + ': ' + m3dvalWords(v) + '.' : 'Nothing selected.');
  }
  document.addEventListener('click', function (e) {
    var t = e.target.closest && V3.on && V3.slot && e.target.closest('[data-m3dval],[data-m3dval-tag],[data-m3dval-route]');
    if (!t || !V3.slot.contains(t)) { return; }
    if (t.hasAttribute('data-m3dval-route')) { m3dvalRoute(); return; }
    m3dvalPick(t.getAttribute('data-m3dval') || t.getAttribute('data-m3dval-tag'));
  });

  // ------------------------------------------------------------------ the passes one after the other
  // a button beside the passes while the values are shown; under reduced motion it goes one pass on
  function m3dvalRouteButton() {
    var w = m3dWords(), go = V3.route && !m3dReduce();
    return m3dvOn(S.summary) === 'values' && S.summary.setup_view.passes.length > 1 ? '<button type="button" class="m3d-pl" data-m3dval-route="1">' + esc(m3dReduce() ? w.route_next : go ? w.route_stop : w.route_play) + '</button>' : '';
  }
  function m3dvalStop() { if (V3.route) { clearTimeout(V3.route); V3.route = 0; if (V3.slot) { V3.slot.setAttribute('data-m3d-route', 'no'); } } }
  function m3dvalNext(first) {
    var ps = S.summary.setup_view.passes, i = ps.map(function (p) { return p.label; }).indexOf(m3dsPass().label), n = first ? 0 : (i + 1) % ps.length;
    m3dsToPass(ps[n].label);
    return n;
  }
  function m3dvalSay() { var p = m3dsPass(), v = p.mill_values && m3dvalOf(p.mill_values, V3.val || 'roll_force'); announce('Pass ' + m3dsName(p) + (v ? ': ' + m3dvalRow(v.id).name + ' ' + m3dvalWords(v) : '') + '.'); }
  function m3dvalRoute() {
    if (V3.route) { m3dvalStop(); m3dsPaint(); return; }
    if (m3dReduce()) { m3dvalNext(false); m3dvalSay(); return; }
    var step = function () {
      if (!m3dsLive() || m3dvOn(S.summary) !== 'values' || document.hidden) { m3dvalStop(); return; }
      if (m3dvalNext(false) < S.summary.setup_view.passes.length - 1) { V3.route = setTimeout(step, M3DVAL_STEP); return; }
      m3dvalStop(); m3dsPaint(); m3dvalSay();
    };
    V3.route = setTimeout(step, M3DVAL_STEP); V3.slot.setAttribute('data-m3d-route', 'yes');
    m3dvalNext(true); m3dsPaint(); announce('The passes are shown one after the other.');
  }
  // anything the person does ends it
  ['pointerdown', 'keydown'].forEach(function (n) {
    document.addEventListener(n, function (e) { if (V3.route && !(e.target.closest && e.target.closest('[data-m3dval-route]'))) { m3dvalStop(); if (m3dsLive()) { m3dsPut('bar', m3dsBar()); } } }, true);
  });
