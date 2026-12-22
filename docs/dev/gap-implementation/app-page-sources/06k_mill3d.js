  // ------------------------------------------------------------------ the 3D view (issue 97)
  // A prototype. The toggle "3D view" in the top bar is off by default; its state is kept with
  // the unsent answers in this tab's session store (as the set-up view is). With it on, step 3
  // "Your mill" opens with a schematic mill drawn from the answers: each part is a place (the
  // table band_plain.MILL_PLACES, sent as meta.mill_places) that leads to its questions in the
  // form below; a band cause result gets the card "On the mill" after the headline, with the
  // place of the selected cause highlighted and the bands drawn on the strip. With it off the
  // page is exactly as without it: no slot, no canvas, no request. three.js
  // (/vendor/three.min.js) is loaded only when the toggle is turned on. The model is a drawing,
  // never a computation: sizes come from the answers where given, typical proportions where not.
  var V3 = {on: false, gl: null, lib: null, r: null, canvas: null, scene: null, cam: null, root: null,
    parts: {}, anchors: {}, info: {}, spin: [], ticks: null, path: null, key: null, mode: null,
    az: -0.42, el: 0.34, dist: 10, home: null, target: null, sel: null, hover: null, hi: null,
    noz: [], nozHi: {}, playing: false, raf: 0, last: 0, t: 0, slot: null, visible: true,
    mats: [], entries: [], drag: null, ro: null, io: null, dark: null, failed: false};
  function m3dWords() { return (M && M.mill_places && M.mill_places.words) || {}; }
  function m3dPlace(id) {
    var mp = M.mill_places;
    if (id === mp.off.id) { return mp.off; }
    return mp.places.filter(function (p) { return p.id === id; })[0] || null;
  }
  function m3dReduce() { return !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); }
  // WebGL is asked for once, only when the toggle is turned on
  function m3dGl() {
    if (V3.gl === null) {
      try {
        var c = document.createElement('canvas'), g = window.WebGLRenderingContext ? (c.getContext('webgl2') || c.getContext('webgl')) : null;
        V3.gl = !!g;
        var lose = g && g.getExtension('WEBGL_lose_context'); if (lose) { lose.loseContext(); }
      } catch (err) { V3.gl = false; }
    }
    return V3.gl;
  }
  function m3dLoad() {
    if (window.THREE) { return Promise.resolve(window.THREE); }
    if (!V3.lib) {
      V3.lib = new Promise(function (resolve, reject) {
        var s = document.createElement('script');
        s.src = '/vendor/three.min.js';
        s.onload = function () { if (window.THREE) { resolve(window.THREE); } else { reject(new Error('the 3D library did not load')); } };
        s.onerror = function () { V3.lib = null; reject(new Error('the 3D library did not load')); };
        document.head.appendChild(s);
      });
    }
    return V3.lib;
  }

  // ------------------------------------------------------------------ the toggle
  function m3dToggle(bar) {
    var saved = ssGet();
    var w = m3dWords();
    var lab = document.createElement('label');
    lab.className = 't3d noprint';
    lab.innerHTML = '<input type="checkbox" id="t3d" role="switch" data-t3d="1"> <span>' + esc(w.toggle || '3D view') + '</span>';
    var no = document.createElement('span');
    no.className = 't3d-no small soft noprint'; no.id = 't3d-no'; no.hidden = true;
    bar.insertBefore(lab, bar.querySelector('[data-new]'));
    bar.insertBefore(no, bar.querySelector('[data-new]'));
    if (saved && saved.view3d === true) {
      if (m3dGl()) { V3.on = true; lab.querySelector('input').checked = true; } else { m3dNoGl(); }
    }
  }
  function m3dNoGl() {
    var i = document.getElementById('t3d'), no = document.getElementById('t3d-no');
    V3.on = false;
    if (i) { i.checked = false; i.disabled = true; }
    if (no) { no.textContent = m3dWords().unavailable || '3D is not available on this computer.'; no.hidden = false; }
  }
  document.addEventListener('change', function (e) {
    var t = e.target;
    if (!t.getAttribute || !t.getAttribute('data-t3d')) { return; }
    if (t.checked && !m3dGl()) { m3dNoGl(); announce(m3dWords().unavailable || ''); return; }
    V3.on = t.checked;
    if (!V3.on) { m3dOff(); }
    if (persistTimer) { clearTimeout(persistTimer); }
    persistNow();                           // kept at once: a reload right after keeps it
    m3dRedraw();
  });
  // the current view drawn again, with or without the 3D parts
  function m3dRedraw() {
    if (S.view === 'input') { render(); }
    else if (S.view === 'run' && S.run && S.summary && app.querySelector('.result') && m3dBandResult(S.summary)) { rerenderResult(); }
  }
  function m3dBandResult(sum) { return !!sum && sum.way_in !== 'setup' && !sum.fault_kind; }
  // off: the renderer and its drawing context are given back; nothing of the 3D view stays
  function m3dOff() {
    m3dStop();
    if (V3.r) { try { V3.r.dispose(); V3.r.forceContextLoss(); } catch (err) { /* already gone */ } }
    if (V3.canvas && V3.canvas.parentNode) { V3.canvas.parentNode.removeChild(V3.canvas); }
    if (V3.ro) { V3.ro.disconnect(); } if (V3.io) { V3.io.disconnect(); }
    V3.r = null; V3.canvas = null; V3.scene = null; V3.root = null; V3.key = null; V3.mode = null; V3.mats = [];
    V3.sel = null; V3.hover = null; V3.slot = null;
    app.querySelectorAll('.m3d-here').forEach(function (n) { n.classList.remove('m3d-here'); });
  }

  // ------------------------------------------------------------------ the slots in the views
  function m3dTools(result) {
    return '<div class="m3d-tools">' +
      (result ? '<button type="button" class="btn" data-m3d-act="play" aria-pressed="false">Pause</button>' : '') +
      '<button type="button" class="btn" data-m3d-act="in" aria-label="Zoom in">+</button><button type="button" class="btn" data-m3d-act="out" aria-label="Zoom out">−</button>' +
      '<button type="button" class="btn" data-m3d-act="reset">Reset view</button></div>';
  }
  function m3dStage(result) {
    return '<div class="m3d-stage"><div class="m3d-view"></div><div class="m3d-labels" aria-hidden="true"></div>' +
      '<p class="m3d-msg" role="status">Loading the 3D view…</p>' + m3dTools(result) + '</div>';
  }
  function m3dHonest(more) {
    var w = m3dWords();
    return '<p class="m3d-honest"><span aria-hidden="true">ⓘ</span> ' + esc(w.honest || '') + (more ? ' ' + esc(more) : '') + '</p>';
  }
  // step 3: the model at the top of the step, its places below it
  function m3dMillSlot() {
    if (!V3.on || !M.mill_places) { return ''; }
    return '<div class="m3d" data-m3d="mill" data-m3d-state="loading" role="group" aria-label="The mill in 3D: its parts lead to their questions">' +
      '<div class="m3d-grid">' + m3dStage(false) + '<div class="m3d-side" id="m3d-side">' + m3dSideMill() + '</div></div>' +
      '<div class="m3d-places" role="group" aria-label="Places on the mill">' + m3dPlaceButtons() + '</div>' + m3dHonest() + '</div>';
  }
  function m3dPlaceButtons() {
    var mp = M.mill_places;
    return mp.places.concat([mp.off]).map(function (p) {
      var n = p.id === mp.off.id ? 0 : m3dTypical(p.id);
      return '<button type="button" class="m3d-pl' + (V3.sel === p.id ? ' on' : '') + '" data-m3d-place="' + esc(p.id) + '" aria-pressed="' + (V3.sel === p.id ? 'true' : 'false') + '">' +
        esc(p.label) + (n ? '<span class="m3d-mark" title="' + n + ' key value' + (n === 1 ? ' is' : 's are') + ' still typical"><span aria-hidden="true">!</span><span class="sr"> (' + n + ' key value' + (n === 1 ? '' : 's') + ' still typical)</span></span>' : '') + '</button>';
    }).join('');
  }
  // a key ("ask first") question of step 3 at this place, still at the typical value or unknown
  function m3dTypical(place) {
    var mp = M.mill_places, n = 0;
    M.questions.forEach(function (q) {
      if (q.step !== 'mill' || !q.ask_first || mp.questions[q.id] !== place || !document.getElementById('f-q-' + q.id)) { return; }
      var v = val(q.id);
      if (v === null || (Array.isArray(v) && !v.length) || (q.origin_tracked && (S.answers.origins[q.id] || 'preset') === 'preset')) { n += 1; }
    });
    return n;
  }
  function m3dFoldTitle(det) {
    var t = det.querySelector(':scope > summary .a-title') || det.querySelector(':scope > summary .g-title') || det.querySelector(':scope > summary');
    return t ? t.textContent.trim() : '';
  }
  // the question groups of a place in the form as drawn now: a fold of "More details" or an
  // add-on group (its title), or a key question outside any fold (its wording)
  function m3dEntries(place) {
    var mp = M.mill_places, out = [], seen = {};
    M.questions.forEach(function (q) {
      if (q.step !== 'mill' || mp.questions[q.id] !== place) { return; }
      var node = document.getElementById('f-q-' + q.id);
      if (!node || !app.contains(node)) { return; }
      var det = node.closest('details'), key = det ? 'd:' + (det.getAttribute('data-more') || det.getAttribute('data-group') || '') : 'q:' + q.id;
      if (!seen[key]) { seen[key] = {node: det || node, first: node, title: det ? m3dFoldTitle(det) : qWord(q), n: 0, key: q.ask_first && !det}; out.push(seen[key]); }
      seen[key].n += 1;
    });
    function group(gid, also) {
      var det = app.querySelector('details[data-group="' + gid + '"]') || app.querySelector('details[data-more="fold_' + gid + '"]');
      if (det) { out.push({node: det, first: det, title: m3dFoldTitle(det), n: 0, also: also}); }
    }
    Object.keys(mp.groups).forEach(function (gid) { if (mp.groups[gid] === place) { group(gid, false); } });
    (mp.also[place] || []).forEach(function (gid) { group(gid, true); });
    return out;
  }
  function m3dSideMill() {
    if (!V3.sel) {
      return '<h3>Your mill in 3D</h3><p class="small">Select a part on the model, or a place below it, to see its questions. Drag to turn the model; use the wheel or + and − to zoom.</p>' +
        '<p class="small soft">A <span class="m3d-mark" aria-hidden="true">!</span> marks a place with key values still at the typical ones.</p>';
    }
    var p = m3dPlace(V3.sel), es = V3.entries, n = V3.sel === M.mill_places.off.id ? 0 : m3dTypical(V3.sel);
    var info = V3.info[V3.sel];
    return '<h3>' + esc(p.label) + '</h3>' + (p.help ? '<p class="small">' + esc(p.help) + '</p>' : '') +
      (info && info.size ? '<p class="small soft">Drawn: ' + esc(info.size) + '</p>' : '') +
      (n ? '<p class="small m3d-warn"><span class="m3d-mark" aria-hidden="true">!</span> ' + n + ' key value' + (n === 1 ? ' is' : 's are') + ' still the typical ' + (n === 1 ? 'one' : 'ones') + '.</p>' : '') +
      (es.length ? '<p class="small"><strong>Its questions</strong> (opened in the form below):</p><ul class="m3d-go">' + es.map(function (e, i) {
        return '<li><button type="button" class="btn link" data-m3d-go="' + i + '">' + esc(e.title) + '</button>' + (e.key ? ' <span class="small soft">key value</span>' : e.also ? ' <span class="small soft">also asked here</span>' : e.n > 1 ? ' <span class="small soft">' + e.n + ' values</span>' : '') + '</li>';
      }).join('') + '</ul>' : '<p class="small soft">No question of this place is shown on this way in.</p>');
  }
  // the result: the card "On the mill" after the headline (a band cause result only)
  function m3dCard(sum) {
    if (!V3.on || !M.mill_places || !m3dBandResult(sum)) { return ''; }
    return '<section class="card noprint m3dcard" id="onmill"><h2>On the mill</h2>' +
      '<p class="howto">How to read this: the part of the mill where the selected cause sits is highlighted' + (sum.strip_view && sum.strip_view.available && sum.strip_view.observed_positions_m.length ? ', and the bands you saw are drawn on the strip' : '') + '. Select another cause in the shortlist to move the highlight.</p>' +
      '<div class="m3d" data-m3d="result" data-m3d-state="loading" role="group" aria-label="The mill in 3D with the selected cause">' +
      '<div class="m3d-grid">' + m3dStage(true) + '<div class="m3d-side" id="m3d-side">' + m3dSideResult(sum) + '</div></div>' + m3dHonest(m3dWords().motion) + '</div></section>';
  }
  function m3dCause(sum) {
    var id = S.openCause && sum.causes.some(function (c) { return c.id === S.openCause; }) ? S.openCause : sum.shortlist_ids[0];
    return sum.causes.filter(function (c) { return c.id === id; })[0] || null;
  }
  function m3dSideResult(sum) {
    var c = m3dCause(sum);
    if (!c) { return '<p class="small soft">No cause to show.</p>'; }
    var place = m3dPlace(M.mill_places.causes[c.id]), sv = sum.strip_view, h = '';
    h += '<p class="small soft m3d-for">' + (c.id === sum.shortlist_ids[0] && c.id !== S.openCause ? 'Best-fitting cause' : 'Selected cause') + '</p>';
    h += '<h3>' + esc(c.name) + '</h3><p>' + standWords(c) + '</p>';
    h += '<p>Where on the mill: <strong>' + esc(place ? place.label : 'not placed') + '</strong>.</p>';
    var nz = m3dNozzlesOf(sum, c);
    if (nz.length) { h += '<p class="small">Nozzle' + (nz.length > 1 ? 's ' : ' ') + esc(nz.map(function (n) { return n.number; }).join(', ')) + ' marked: weak or blocked in your answers' + (m3dPredictedNoz(sum).length ? ', or where the model puts the stripe' : '') + '.</p>'; }
    if (sv && sv.available && sv.observed_positions_m.length) {
      h += '<p class="small">The ' + (sv.observed_positions_m.length === 1 ? 'band you saw is' : sv.observed_positions_m.length + ' bands you saw are') + ' drawn on the strip at ' +
        esc(sv.observed_positions_m.map(function (x) { return mmInt(x - sv.strip_start_m); }).join(', ')) + ' from the strip edge.</p>';
    }
    return h;
  }
  // the nozzles a nozzle cause points at: weak or blocked ones of the result, and the nozzle
  // nearest each position where the model puts a weak-nozzle stripe
  function m3dPredictedNoz(sum) {
    var sv = sum.strip_view, out = [];
    if (!sv || !sv.available || !sv.nozzles) { return out; }
    (sv.predicted || []).forEach(function (p) {
      if (p.kind !== 'blocked_or_low_level_nozzles') { return; }
      p.positions_m.forEach(function (x) {
        var best = null;
        sv.nozzles.forEach(function (n) { if (!best || Math.abs(n.position_m - x) < Math.abs(best.position_m - x)) { best = n; } });
        if (best) { out.push(best); }
      });
    });
    return out;
  }
  function m3dNozzlesOf(sum, c) {
    var sv = sum.strip_view;
    if (!c || M.mill_places.cause_nozzles.indexOf(c.id) < 0 || !sv || !sv.available || !sv.nozzles) { return []; }
    var by = {};
    sv.nozzles.forEach(function (n) { if (n.state && n.state !== 'healthy') { by[n.index] = n; } });
    m3dPredictedNoz(sum).forEach(function (n) { by[n.index] = n; });
    return Object.keys(by).map(function (k) { return by[k]; }).sort(function (a, b) { return a.index - b.index; });
  }

  // ------------------------------------------------------------------ sizes from the answers
  // In metres. Each size is the answer where one is given (marked given) and a typical
  // proportion where not; a size outside what a drawing can show is clamped and said so.
  function m3dDims(get, sv) {
    var info = {};
    function num(id) { var v = get(id); return isNum(v) && v > 0 ? v : null; }
    function first(id) { var v = get(id); return Array.isArray(v) && isNum(v[0]) && v[0] > 0 ? v[0] : null; }
    function mm(v) { return v === null ? null : v / 1000; }
    function clamp(x, a, b) { return Math.min(b, Math.max(a, x)); }
    var L = sv && sv.available && isNum(sv.barrel_length_m) ? sv.barrel_length_m : mm(num('barrel_length'));
    var W = mm(num('strip_width')), gL = L !== null, gW = W !== null;
    if (L === null && W === null) { W = 1.2; L = 1.5; } else if (L === null) { L = W * 1.25; } else if (W === null) { W = L * 0.8; }
    L = clamp(L, 0.2, 6); W = clamp(W, 0.05, L);
    var rw = mm(num('wr_diameter')), gwr = rw !== null; rw = gwr ? clamp(rw / 2, 0.02, 1) : clamp(L * 0.09, 0.05, 0.4);
    var rb = mm(num('bur_diameter')) || mm(num('rs_backup_diameter')), gbr = rb !== null; rb = gbr ? clamp(rb / 2, rw, 2) : rw * 2.6;
    var rb2 = mm(num('bur_diameter_other')); rb2 = rb2 !== null ? clamp(rb2 / 2, rw, 2) : rb;
    var Lb = mm(num('rs_backup_barrel')); Lb = Lb !== null ? clamp(Lb, 0.2, 6) : L;
    // the spray header: nozzle count from the nozzle list, else barrel / spacing
    var lev = get('nozzle_levels'), pitch = mm(num('nozzle_pitch')), n = Array.isArray(lev) && lev.length ? lev.length : 0;
    var gp = pitch !== null;
    if (!n) { n = Math.round(L / (pitch || 0.05)); }
    n = clamp(n, 1, 400);
    if (!pitch) { pitch = L / n; }
    var noz = [];
    if (sv && sv.available && sv.nozzles && sv.nozzles.length) {
      sv.nozzles.slice(0, 400).forEach(function (x) { noz.push({z: x.position_m - L / 2, number: x.number, index: x.index, level: x.level}); });
    } else {
      for (var i = 0; i < n; i++) { noz.push({z: (i - (n - 1) / 2) * pitch, number: i + 1, index: i, level: Array.isArray(lev) && isNum(lev[i]) ? lev[i] : 1}); }
    }
    // coils: the entry (unwind) coil and the exit (rewind) coil, their cores
    var Ru = mm(num('entry_coil_diameter')) || mm(num('reel_coil_radius')), gRu = Ru !== null; Ru = gRu ? clamp(Ru / 2, 0.1, 1.6) : 0.6;
    var Rr = mm(num('exit_coil_diameter')), gRr = Rr !== null;
    if (Rr !== null) { Rr = Rr / 2; } else if (num('coil_outer') !== null) { Rr = mm(num('coil_outer')); gRr = true; }
    Rr = gRr ? clamp(Rr, 0.1, 1.6) : 0.45;
    var cu = mm(num('ac_entry_core')) || mm(num('reel_core_radius')); cu = cu !== null ? clamp(cu / 2, 0.03, Ru * 0.95) : (num('coil_inner') !== null ? clamp(mm(num('coil_inner')), 0.03, Ru * 0.95) : Math.min(0.25, Ru * 0.5));
    var cr = mm(num('ac_exit_core')); cr = cr !== null ? clamp(cr / 2, 0.03, Rr * 0.95) : (num('coil_inner') !== null ? clamp(mm(num('coil_inner')), 0.03, Rr * 0.95) : Math.min(0.25, Rr * 0.5));
    // rolls outside the stand
    var re = mm(num('entry_roller_radius')), gre = re !== null; re = gre ? clamp(re / 2, 0.03, 0.6) : 0.12;
    var rd = mm(first('deflector_diameters')) || mm(num('deflector_radius')) || mm(num('exit_roller_radius')), grd = rd !== null; rd = grd ? clamp(rd / 2, 0.03, 0.6) : 0.12;
    var ri = mm(num('ironing_roll_diameter')), gri = ri !== null; ri = gri ? clamp(ri / 2, 0.03, 0.5) : 0.1;
    // the free spans are drawn between 1.2 and 2.4 m so that the stand stays readable
    var Se = mm(num('entry_span')), Sx = mm(num('exit_span'));
    var gSe = Se !== null, gSx = Sx !== null;
    var Se2 = clamp(gSe ? Se : 2, 1.2, 2.4), Sx2 = clamp(gSx ? Sx : 2.2, 1.6, 2.6);
    var xG = num('gauge_distance'), xS = num('shapemeter_distance');
    var gxG = xG !== null, gxS = xS !== null;
    xG = clamp(gxG ? xG : Sx2 * 0.3, 0.45, Sx2 - 0.9);
    xS = clamp(gxS ? xS : Sx2 * 0.62, xG + 0.45, Sx2 - 0.4);
    var zc = num('shapemeter_zone_width'), zn = num('shapemeter_zone_count');
    var gpos = num('gauge_position');
    function said(v, given, unit) { return v + (given ? '' : ' (typical size)'); }
    function mmw(m) { return Math.round(m * 1000).toLocaleString('en-GB') + ' mm'; }
    function mw(m) { return sig(m, 2) + ' m'; }
    info.work_rolls = {size: said(mmw(rw * 2) + ' across, barrel ' + mmw(L), gwr && gL)};
    info.backup_rolls = {size: said(mmw(rb * 2) + ' across' + (rb2 !== rb ? ' (the other ' + mmw(rb2 * 2) + ')' : ''), gbr)};
    info.sprays = {size: noz.length + ' nozzle' + (noz.length === 1 ? '' : 's') + (gp || (Array.isArray(lev) && lev.length) ? ', ' + mmw(pitch) + ' apart' : ' (typical spacing)')};
    info.unwind = {size: said('coil ' + mmw(Ru * 2) + ' across', gRu)};
    info.rewind = {size: said('coil ' + mmw(Rr * 2) + ' across', gRr)};
    info.entry_rolls = {size: said('roll ' + mmw(re * 2) + ' across', gre) + '; free length ' + (gSe ? mw(Se) + (Se2 !== Se ? ', drawn as ' + mw(Se2) : '') : 'typical')};
    info.exit_rolls = {size: said('roll ' + mmw(rd * 2) + ' across', grd) + '; free length ' + (gSx ? mw(Sx) + (Sx2 !== Sx ? ', drawn as ' + mw(Sx2) : '') : 'typical')};
    info.ironing = {size: said('roll ' + mmw(ri * 2) + ' across', gri)};
    info.strip = {size: said(mmw(W) + ' wide', gW) + '; its thickness is not to scale'};
    info.gauge = {size: gxG ? mw(xG) + ' after the gap' : 'typical place'};
    info.shapemeter = {size: gxS ? mw(xS) + ' after the gap' : 'typical place'};
    info.stand = {size: 'schematic'}; info.gap = {size: 'schematic'}; info.drive = {size: 'schematic'}; info.oil = {size: 'schematic'};
    return {L: L, Lb: Lb, W: W, rw: rw, rb: rb, rb2: rb2, noz: noz, Ru: Ru, Rr: Rr, cu: cu, cr: cr, re: re, rd: rd, ri: ri,
      Se: Se2, Sx: Sx2, xG: xG, xS: xS, zc: zc ? zc / 1000 : null, zn: zn, gpos: gpos !== null ? gpos / 1000 : null, info: info};
  }

  // ------------------------------------------------------------------ colours (the app's own)
  function m3dTok(name) { return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || '#888888'; }
  function m3dPal() {
    var dark = !!(window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches);
    return {dark: dark, bg: m3dTok('--card'), floor: m3dTok('--panel'), edge: m3dTok('--soft'),
      steel: m3dTok('--bar-old'), backup: dark ? m3dTok('--soft') : m3dTok('--bar-old'), frame: m3dTok('--line'),
      alu: dark ? m3dTok('--strip-edge') : m3dTok('--strip'), core: m3dTok('--soft'), spray: m3dTok('--blue'),
      oil: m3dTok('--amber'), inst: m3dTok('--green'), flat: m3dTok('--purple'), drive: m3dTok('--soft'),
      cyl: m3dTok('--strip-edge'), hi: m3dTok('--orange'), band: m3dTok('--red'), mark: m3dTok('--ink')};
  }

  // ------------------------------------------------------------------ the scene
  function m3dCreate() {
    var T = window.THREE;
    var r = new T.WebGLRenderer({antialias: true, alpha: false, preserveDrawingBuffer: true});
    r.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    r.outputColorSpace = T.SRGBColorSpace;
    V3.r = r; V3.canvas = r.domElement;
    V3.canvas.className = 'm3d-canvas';
    V3.canvas.setAttribute('tabindex', '0');
    V3.canvas.setAttribute('role', 'img');
    V3.canvas.setAttribute('aria-label', 'The mill in 3D. Drag or use the arrow keys to turn it, the wheel or + and − to zoom, 0 to reset.');
    V3.scene = new T.Scene();
    V3.cam = new T.PerspectiveCamera(32, 2, 0.05, 200);
    V3.scene.add(new T.HemisphereLight(0xffffff, 0x8a8f94, 1.6));
    var key = new T.DirectionalLight(0xffffff, 1.5); key.position.set(-4, 8, 6); V3.scene.add(key);
    var fill = new T.DirectionalLight(0xffffff, 0.5); fill.position.set(5, 3, -4); V3.scene.add(fill);
    V3.ray = new T.Raycaster();
    m3dEvents(V3.canvas);
    if (window.ResizeObserver) { V3.ro = new ResizeObserver(function () { m3dResize(); m3dDraw(); }); }
    if (window.IntersectionObserver) { V3.io = new IntersectionObserver(function (es) { V3.visible = es[0].isIntersecting; if (V3.visible && V3.playing) { m3dLoop(); } }); }
    if (window.matchMedia) {
      var mq = window.matchMedia('(prefers-color-scheme: dark)');
      var redo = function () { if (V3.r) { m3dColours(); m3dDraw(); } };
      if (mq.addEventListener) { mq.addEventListener('change', redo); } else if (mq.addListener) { mq.addListener(redo); }
    }
  }
  function m3dBuild(d) {
    var T = window.THREE, pal = m3dPal();
    if (V3.root) { V3.scene.remove(V3.root); V3.root.traverse(function (o) { if (o.geometry) { o.geometry.dispose(); } if (o.material) { o.material.dispose(); } }); }
    var root = new T.Group();
    V3.root = root; V3.parts = {}; V3.anchors = {}; V3.mats = []; V3.spin = []; V3.info = d.info; V3.nozMeshes = [];
    function mat(role, place, opts) {
      opts = opts || {};
      var m = new T.MeshStandardMaterial({color: pal[role], roughness: opts.rough === undefined ? 0.55 : opts.rough, metalness: opts.metal || 0.15,
        transparent: !!opts.opacity, opacity: opts.opacity || 1, side: opts.side || 0, depthWrite: !opts.opacity});
      V3.mats.push({mat: m, role: role, place: place, keep: !!opts.keep, fixed: !!opts.opacity});
      return m;
    }
    function add(obj, place, parent) {
      (parent || root).add(obj);
      if (place) { obj.userData.place = place; (V3.parts[place] = V3.parts[place] || []).push(obj); }
      return obj;
    }
    function cylZ(r, len, m, seg) { var g = new T.CylinderGeometry(r, r, len, seg || 48); g.rotateX(Math.PI / 2); return new T.Mesh(g, m); }
    function cylX(r, len, m, seg) { var g = new T.CylinderGeometry(r, r, len, seg || 16); g.rotateZ(Math.PI / 2); return new T.Mesh(g, m); }
    function cylY(r, len, m, seg) { return new T.Mesh(new T.CylinderGeometry(r, r, len, seg || 32), m); }
    function box(w, h, dz, m) { return new T.Mesh(new T.BoxGeometry(w, h, dz), m); }
    function edges(mesh) {
      var e = new T.LineSegments(new T.EdgesGeometry(mesh.geometry, 30), new T.LineBasicMaterial({color: pal.edge, transparent: true, opacity: 0.45}));
      e.userData.noPick = true; e.userData.edge = true; mesh.add(e); return mesh;
    }
    function at(o, x, y, z) { o.position.set(x, y, z); return o; }
    // a roll: barrel, necks and a stripe that shows it turning (w: its angular speed sign)
    function roll(r, len, role, place, x, y, w, neck) {
      var g = new T.Group(), m = mat(role, place, {metal: 0.35, rough: 0.4});
      g.add(cylZ(r, len, m));
      if (neck) { g.add(at(cylZ(r * 0.55, len + 2 * neck, m, 32), 0, 0, 0)); }
      var st = box(Math.max(r * 0.12, 0.008), Math.max(r * 0.05, 0.004), len * 0.999, mat('core', place, {keep: false}));
      at(st, 0, r * 0.985, 0); g.add(st);
      at(g, x, y, 0); add(g, place);
      V3.spin.push({obj: g, w: w / r});
      return g;
    }
    var L = d.L, W = d.W, rw = d.rw, rb = d.rb, rb2 = d.rb2, t = 0.006;
    // the stand: work and backup rolls between two housing windows
    var yWt = rw + t / 2, yWb = -rw - t / 2, yBt = yWt + rw + rb, yBb = yWb - rw - rb2;
    var zw = L / 2 + 0.3, nk = 0.3, zP = -(L / 2 + 1.25);
    roll(rw, L, 'steel', 'work_rolls', 0, yWt, 1, nk);
    roll(rw, L, 'steel', 'work_rolls', 0, yWb, -1, nk);
    roll(rb, d.Lb, 'backup', 'backup_rolls', 0, yBt, -1, zw - d.Lb / 2);
    roll(rb2, d.Lb, 'backup', 'backup_rolls', 0, yBb, 1, zw - d.Lb / 2);
    var hx = Math.max(rb, rb2) + 0.14, yTop = yBt + rb + 0.25 * rb + 0.55, yBot = yBb - rb2 - 0.35, post = 0.18;
    // the housing window on the operator side (towards the viewer) is drawn see-through
    var fm = mat('frame', 'stand', {rough: 0.7}), fg = mat('frame', 'stand', {rough: 0.7, opacity: 0.22});
    [-zw, zw].forEach(function (z) {
      var hm = z > 0 ? fg : fm;
      [-1, 1].forEach(function (s) { add(edges(at(box(post, yTop - yBot, 0.34, hm), s * (hx + post / 2), (yTop + yBot) / 2, z)), 'stand'); });
      add(edges(at(box(2 * hx + 2 * post, 0.3, 0.34, hm), 0, yTop + 0.15, z)), 'stand');
      add(edges(at(box(2 * hx + 2 * post, 0.3, 0.34, hm), 0, yBot - 0.15, z)), 'stand');
      // chocks: the boxes that carry the roll necks
      add(edges(at(box(1.5 * rb, 1.5 * rb, 0.28, fm), 0, yBt, z)), 'stand');
      add(edges(at(box(1.5 * rb2, 1.5 * rb2, 0.28, fm), 0, yBb, z)), 'stand');
      add(edges(at(box(1.7 * rw, 1.6 * rw, 0.26, fm), 0, yWt, z)), 'stand');
      add(edges(at(box(1.7 * rw, 1.6 * rw, 0.26, fm), 0, yWb, z)), 'stand');
      // the gap cylinders between the top beam and the top backup chock
      var c0 = yBt + 0.75 * rb, c1 = yTop, cm = mat('cyl', 'gap', {metal: 0.4, rough: 0.35});
      add(at(cylY(Math.min(0.2, 0.5 * rb), c1 - c0, cm), 0, (c0 + c1) / 2, z), 'gap');
    });
    // the roll gap itself: a thin line where the strip enters the bite
    add(at(box(0.03, 0.014, W + 0.04, mat('cyl', 'gap', {metal: 0.4})), -Math.sqrt(rw * 0.004), 0, 0), 'gap');
    V3.anchors.stand = new T.Vector3(hx + post, yTop + 0.3, zw);
    V3.anchors.gap = new T.Vector3(0, yTop + 0.1, zw);
    V3.anchors.work_rolls = new T.Vector3(0, yWt, L / 2);
    V3.anchors.backup_rolls = new T.Vector3(0, yBt + rb * 0.7, d.Lb / 2);
    // the spray headers on the entry side, one per work roll, with their nozzles and fans
    var hxp = -(rw + 0.17), sm = mat('spray', 'sprays', {metal: 0.3});
    var nzm = new T.MeshStandardMaterial({color: 0xffffff, roughness: 0.5, metalness: 0.2});
    V3.mats.push({mat: nzm, role: 'spray', place: 'sprays', inst: true});
    V3.noz = d.noz;
    [[yWt + 0.03, 1], [yWb - 0.03, -1]].forEach(function (hy) {
      add(at(cylZ(0.032, L + 0.16, sm, 20), hxp, hy[0], 0), 'sprays');
      var im = new T.InstancedMesh(new T.CylinderGeometry(0.011, 0.016, 0.05, 10).rotateZ(Math.PI / 2), nzm, d.noz.length);
      var mx = new T.Matrix4();
      d.noz.forEach(function (n, i) { mx.makeTranslation(hxp + 0.05, hy[0], n.z); im.setMatrixAt(i, mx); im.setColorAt(i, new T.Color(pal.spray)); });
      add(im, 'sprays'); V3.nozMeshes.push(im);
      // the fan: a thin sheet from the nozzles to the roll
      var x0 = hxp + 0.08, x1 = -rw * 0.92;
      var fan = box(x1 - x0, 0.004, L * 0.98, mat('spray', 'sprays', {opacity: 0.22}));
      fan.userData.noPick = true;
      add(at(fan, (x0 + x1) / 2, hy[0] - hy[1] * 0.012, 0), 'sprays');
    });
    V3.anchors.sprays = new T.Vector3(hxp, yWt + 0.06, L / 2 + 0.05);
    // the rolling oil: a tank under the entry side, a pipe up to the headers
    var yF = Math.min(yBot - 0.3, -d.Ru - 0.5, -d.Rr - 0.5), om = mat('oil', 'oil', {rough: 0.6});
    var tx = -d.Se * 0.5, tz = -(L / 2 + 0.75);
    add(edges(at(box(0.9, 0.6, 0.7, om), tx, yF + 0.3, tz)), 'oil');
    add(at(cylX(0.03, Math.abs(hxp - tx), om), (hxp + tx) / 2, yF + 0.45, tz), 'oil');
    add(at(cylY(0.03, yWt + 0.03 - (yF + 0.45), om), hxp, (yWt + 0.03 + yF + 0.45) / 2, tz), 'oil');
    add(at(cylZ(0.03, Math.abs(tz) - L / 2 - 0.08, om, 12), hxp, yWt + 0.03, (tz - L / 2 - 0.08) / 2), 'oil');
    V3.anchors.oil = new T.Vector3(tx, yF + 0.6, tz);
    // the strip path: unwind coil, entry roll, the gap, gauge, flatness roll, exit roll, rewind coil
    var xU = -d.Se - 0.75 - d.Ru, yU = 0.25 - d.Ru, xR = d.Sx + 0.75 + d.Rr, yR = 0.25 - d.Rr;
    var rs = 0.155, lift = 0.035;
    var P = [[xU, yU + d.Ru], [-d.Se, 0], [0, 0], [d.xS, lift], [d.Sx, 0], [xR, yR + d.Rr]];
    var stm = mat('alu', 'strip', {metal: 0.5, rough: 0.35});
    for (var i = 0; i < P.length - 1; i++) {
      var a = P[i], b = P[i + 1], len = Math.hypot(b[0] - a[0], b[1] - a[1]);
      var sg = box(len, t, W, stm);
      at(sg, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0); sg.rotation.z = Math.atan2(b[1] - a[1], b[0] - a[0]);
      add(sg, 'strip');
    }
    V3.path = P;
    V3.anchors.strip = new T.Vector3(d.Sx * 0.82, 0.02, W / 2);
    // coils on their reels (mandrel, a pedestal on the drive side)
    function coil(R, c, x, y, place, w) {
      var g = new T.Group(), cm = mat('alu', place, {metal: 0.45, rough: 0.4});
      g.add(cylZ(R, W, cm, 64));
      var ring = mat('core', place);
      g.add(cylZ(c, W + 0.12, ring, 32));
      var mk = box(R - c, Math.max(0.012, R * 0.03), 0.006, mat('mark', place));
      at(mk, (R + c) / 2, 0, W / 2 + 0.003); g.add(mk);
      at(g, x, y, 0); add(g, place);
      V3.spin.push({obj: g, w: w / R});
      var pm = mat('frame', place, {rough: 0.7});
      add(at(cylZ(c * 0.6, 0.5, pm, 24), x, y, -(W / 2 + 0.3)), place);
      add(edges(at(box(0.36, y - yF, 0.36, pm), x, (y + yF) / 2, -(W / 2 + 0.62))), place);
      return g;
    }
    coil(d.Ru, d.cu, xU, yU, 'unwind', -1);
    coil(d.Rr, d.cr, xR, yR, 'rewind', -1);
    V3.anchors.unwind = new T.Vector3(xU, yU + d.Ru + 0.1, W / 2);
    V3.anchors.rewind = new T.Vector3(xR, yR + d.Rr + 0.1, W / 2);
    // the ironing roll pressed on the rewind coil
    var ia = 0.9, ixr = xR + (d.Rr + d.ri) * Math.sin(ia), iyr = yR + (d.Rr + d.ri) * Math.cos(ia);
    roll(d.ri, W + 0.1, 'steel', 'ironing', ixr, iyr, 1, 0.08);
    V3.anchors.ironing = new T.Vector3(ixr, iyr + d.ri, W / 2);
    // entry and exit rolls; the flatness roll; the thickness gauge
    roll(d.re, W + 0.3, 'steel', 'entry_rolls', -d.Se, -d.re - t / 2, -1, 0.1);
    roll(d.rd, W + 0.3, 'steel', 'exit_rolls', d.Sx, -d.rd - t / 2, -1, 0.1);
    V3.anchors.entry_rolls = new T.Vector3(-d.Se, 0.05, W / 2 + 0.15);
    V3.anchors.exit_rolls = new T.Vector3(d.Sx, 0.05, W / 2 + 0.15);
    var fr = roll(rs, W + 0.25, 'flat', 'shapemeter', d.xS, lift - rs - t / 2, -1, 0.1);
    if (d.zc && d.zc > 0.004) {
      var zm = mat('mark', 'shapemeter'), nzz = Math.min(120, Math.floor((W + 0.2) / d.zc));
      for (var k = 1; k < nzz; k++) { var rg = new T.Mesh(new T.TorusGeometry(rs + 0.001, 0.0025, 4, 40), zm); rg.position.z = -((nzz * d.zc) / 2) + k * d.zc; fr.add(rg); }
    }
    V3.anchors.shapemeter = new T.Vector3(d.xS, lift + 0.02, -W / 2 - 0.1);
    var gm = mat('inst', 'gauge', {rough: 0.6}), gz0 = -(W / 2 + 0.28), gzh = d.gpos !== null ? Math.min(W / 2, Math.max(-W / 2, d.gpos - W / 2)) : 0;
    add(edges(at(box(0.16, 0.9, 0.16, gm), d.xG, 0, gz0)), 'gauge');
    add(edges(at(box(0.14, 0.1, gzh - gz0 + 0.1, gm), d.xG, 0.3, (gz0 + gzh) / 2 + 0.05)), 'gauge');
    add(edges(at(box(0.14, 0.1, gzh - gz0 + 0.1, gm), d.xG, -0.3, (gz0 + gzh) / 2 + 0.05)), 'gauge');
    add(edges(at(box(0.18, 0.16, 0.18, gm), d.xG, 0.2, gzh)), 'gauge');
    add(edges(at(box(0.18, 0.16, 0.18, gm), d.xG, -0.2, gzh)), 'gauge');
    V3.anchors.gauge = new T.Vector3(d.xG, 0.48, gzh);
    // the main drive on the drive side: spindles, the pinion box, the motor
    var dm = mat('drive', 'drive', {metal: 0.3}), z1 = -(zw + 0.15);
    [yWt, yWb].forEach(function (y, j) {
      var sp = cylZ(Math.max(0.035, rw * 0.35), Math.abs(zP + 0.35 - z1), dm, 20);
      var g = new T.Group(); g.add(sp);
      var st2 = box(0.01, 0.01, Math.abs(zP + 0.35 - z1), mat('mark', 'drive')); at(st2, 0, Math.max(0.035, rw * 0.35), 0); g.add(st2);
      at(g, 0, y, (z1 + zP + 0.35) / 2); add(g, 'drive'); V3.spin.push({obj: g, w: (j ? -1 : 1) / rw});
    });
    var bh = Math.max(0.9, 2 * rw + 0.5);
    add(edges(at(box(0.9, bh, 0.7, dm), 0, 0, zP)), 'drive');
    add(at(cylZ(0.07, 0.4, dm, 16), 0, 0, zP - 0.55), 'drive');
    add(at(cylZ(0.42, 0.8, dm, 40), 0, 0, zP - 1.15), 'drive');
    add(edges(at(box(0.7, yF < -0.42 ? -0.42 - yF : 0.05, 0.8, dm), 0, (yF - 0.42) / 2, zP - 1.15)), 'drive');
    V3.anchors.drive = new T.Vector3(0, 0.45, zP - 1.15);
    // the floor (not a place)
    var fx0 = xU - d.Ru - 0.4, fx1 = ixr + d.ri + 0.4, fz0 = zP - 2.1, fz1 = W / 2 + 0.9;
    var fl = new T.Mesh(new T.BoxGeometry(fx1 - fx0, 0.04, fz1 - fz0), new T.MeshStandardMaterial({color: pal.floor, roughness: 1}));
    fl.position.set((fx0 + fx1) / 2, yF - 0.02, (fz0 + fz1) / 2); fl.userData.noPick = true; fl.userData.floor = true;
    V3.mats.push({mat: fl.material, role: 'floor', place: null, keep: true});
    root.add(fl);
    // the strip moving: small dots near both edges, carried along the path
    var tm = mat('mark', null, {keep: true}), total = 0, seg = [];
    for (var s2 = 0; s2 < P.length - 1; s2++) { var l2 = Math.hypot(P[s2 + 1][0] - P[s2][0], P[s2 + 1][1] - P[s2][1]); seg.push(l2); total += l2; }
    var nt = Math.floor(total / 0.35);
    var tk = new T.InstancedMesh(new T.BoxGeometry(0.05, 0.004, 0.02), tm, nt * 2);
    tk.userData.noPick = true; tk.userData.floor = true; root.add(tk);
    V3.ticks = {mesh: tk, n: nt, total: total, seg: seg, z: W / 2 - 0.03};
    V3.scene.add(root);
    // the home view: the whole line, from the operator side and the entry
    var bb = new T.Box3(), pts = [];
    root.updateMatrixWorld(true);
    root.children.forEach(function (o) {
      if (o.userData.floor) { return; }
      var b = new T.Box3().setFromObject(o); bb.union(b); pts = pts.concat(m3dCorners(b));
    });
    V3.home = {box: bb, pts: pts, dist: 10};
    m3dTicks(0);
    m3dColours();
  }
  // the bands of a result on the strip after the gap and on the rewind coil
  function m3dBands(sum, d) {
    var T = window.THREE, sv = sum.strip_view;
    if (V3.bands) { V3.root.remove(V3.bands); V3.bands.traverse(function (o) { if (o.geometry) { o.geometry.dispose(); } }); V3.bands = null; }
    if (!sv || !sv.available || !sv.observed_positions_m.length) { return 0; }
    var g = new T.Group(), m = new T.MeshStandardMaterial({color: m3dPal().band, roughness: 0.6});
    V3.mats.push({mat: m, role: 'band', place: 'strip', keep: true});
    var bw = Math.max(isNum(sv.band_width_m) ? sv.band_width_m : 0.02, 0.02), P = V3.path;
    sv.observed_positions_m.forEach(function (x) {
      var z = x - d.L / 2;
      for (var i = 2; i < P.length - 1; i++) {
        var a = P[i], b = P[i + 1], len = Math.hypot(b[0] - a[0], b[1] - a[1]);
        var s = new T.Mesh(new T.BoxGeometry(len, 0.002, bw), m);
        s.position.set((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 0.004, z); s.rotation.z = Math.atan2(b[1] - a[1], b[0] - a[0]);
        s.userData.place = 'strip'; g.add(s);
      }
      var ring = new T.Mesh(new T.CylinderGeometry(d.Rr + 0.004, d.Rr + 0.004, bw, 64, 1, true).rotateX(Math.PI / 2), m);
      var rw = V3.spin.filter(function (x2) { return x2.obj.userData.place === 'rewind'; })[0];
      ring.position.set(rw.obj.position.x, rw.obj.position.y, z); ring.userData.place = 'strip'; g.add(ring);
    });
    V3.bands = g; V3.root.add(g);
    return sv.observed_positions_m.length;
  }
  function m3dTicks(dt) {
    var tk = V3.ticks; if (!tk) { return; }
    var T = window.THREE, mx = new T.Matrix4(), q = new T.Quaternion(), e = new T.Euler(), one = new T.Vector3(1, 1, 1), p = new T.Vector3(), P = V3.path;
    V3.t = (V3.t + dt * 0.5) % tk.total;
    for (var i = 0; i < tk.n; i++) {
      var s = (i * tk.total / tk.n + V3.t) % tk.total, j = 0;
      while (j < tk.seg.length - 1 && s > tk.seg[j]) { s -= tk.seg[j]; j += 1; }
      var a = P[j], b = P[j + 1], f = Math.min(1, s / tk.seg[j]), ang = Math.atan2(b[1] - a[1], b[0] - a[0]);
      e.set(0, 0, ang); q.setFromEuler(e);
      [tk.z, -tk.z].forEach(function (z, k) {
        p.set(a[0] + (b[0] - a[0]) * f - Math.sin(ang) * 0.005, a[1] + (b[1] - a[1]) * f + Math.cos(ang) * 0.005, z);
        mx.compose(p, q, one); tk.mesh.setMatrixAt(i * 2 + k, mx);
      });
    }
    tk.mesh.instanceMatrix.needsUpdate = true;
  }
  // the colours of every part: the highlighted place lit in orange, the others faded towards the
  // background while something is highlighted, the hovered place lightly lit
  function m3dColours() {
    if (!V3.root) { return; }
    var T = window.THREE, pal = m3dPal(), bg = new T.Color(pal.bg), hi = V3.hi, hov = V3.hover;
    V3.r.setClearColor(bg, 1);
    V3.mats.forEach(function (x) {
      var c = new T.Color(pal[x.role]);
      if (x.inst) { x.mat.color.set(0xffffff); }
      else {
        if (hi && !x.keep && x.place !== hi) { c.lerp(bg, 0.6); }
        if (hi && x.place === hi && x.role !== 'band') { c.lerp(new T.Color(pal.hi), 0.7); }
        x.mat.color.copy(c);
      }
      x.mat.emissive = x.mat.emissive || new T.Color(0);
      if (x.place && x.place === hi) { x.mat.emissive.set(pal.hi); x.mat.emissiveIntensity = x.inst ? 0.1 : 0.35; }
      else if (x.place && x.place === hov) { x.mat.emissive.set(pal.hi); x.mat.emissiveIntensity = 0.25; }
      else { x.mat.emissive.set(0x000000); }
    });
    (V3.nozMeshes || []).forEach(function (im) {
      V3.noz.forEach(function (n, i) {
        var c = new T.Color(V3.nozHi[n.index] ? pal.band : pal.spray);
        if (hi && hi !== 'sprays' && !V3.nozHi[n.index]) { c.lerp(bg, 0.6); }
        im.setColorAt(i, c);
      });
      if (im.instanceColor) { im.instanceColor.needsUpdate = true; }
    });
    V3.root.traverse(function (o) { if (o.userData.edge) { o.material.color.set(pal.edge); o.material.opacity = hi ? 0.18 : 0.45; } });
  }
  function m3dCamera() {
    var c = V3.cam, tg = V3.target, ce = Math.cos(V3.el);
    c.position.set(tg.x + V3.dist * Math.sin(V3.az) * ce, tg.y + V3.dist * Math.sin(V3.el), tg.z + V3.dist * Math.cos(V3.az) * ce);
    c.lookAt(tg);
    c.updateMatrixWorld();
  }
  function m3dCorners(box) {
    var T = window.THREE, cs = [];
    [box.min.x, box.max.x].forEach(function (x) { [box.min.y, box.max.y].forEach(function (y) { [box.min.z, box.max.z].forEach(function (z) { cs.push(new T.Vector3(x, y, z)); }); }); });
    return cs;
  }
  // the distance at which points fill the view (all inside the given share of it)
  function m3dFit(cs, share) {
    var T = window.THREE, lo = 0.3, hi = 200, v = new T.Vector3();
    for (var i = 0; i < 28; i++) {
      V3.dist = (lo + hi) / 2; m3dCamera();
      var ok = cs.every(function (c) { v.copy(c).project(V3.cam); return v.z < 1 && Math.abs(v.x) <= share && Math.abs(v.y) <= share; });
      if (ok) { hi = V3.dist; } else { lo = V3.dist; }
    }
    return hi;
  }
  var M3D_AZ = -0.62, M3D_EL = 0.4;
  function m3dHome() {
    var T = window.THREE, bb = V3.home.box;
    V3.az = M3D_AZ; V3.el = M3D_EL; V3.touched = false;
    V3.target = bb.getCenter(new T.Vector3());
    V3.home.dist = V3.dist = m3dFit(V3.home.pts, 0.94);
    if (V3.mode === 'result' && V3.hi && V3.parts[V3.hi]) { m3dFocus(V3.hi); }
  }
  // the view brought nearer to a place, the rest of the line still around it
  function m3dFocus(place) {
    var T = window.THREE, pb = new T.Box3();
    V3.parts[place].forEach(function (o) { pb.expandByObject(o); });
    var c = pb.getCenter(new T.Vector3()), whole = V3.home.box.getCenter(new T.Vector3());
    V3.target = whole.lerp(c, 0.65);
    var fd = m3dFit(m3dCorners(pb), 0.3);
    V3.dist = Math.max(V3.home.dist * 0.45, Math.min(V3.home.dist * 0.85, fd));
  }
  function m3dResize() {
    if (!V3.r || !V3.canvas || !V3.canvas.parentNode) { return; }
    var box = V3.canvas.parentNode.getBoundingClientRect(), w = Math.max(50, Math.round(box.width)), h = Math.max(50, Math.round(box.height));
    if (V3.sizeW === w && V3.sizeH === h) { return; }
    V3.sizeW = w; V3.sizeH = h;
    V3.r.setSize(w, h, false);
    V3.canvas.style.width = '100%'; V3.canvas.style.height = '100%';
    V3.cam.aspect = w / h; V3.cam.updateProjectionMatrix();
    if (V3.root && V3.home && !V3.touched) { m3dHome(); }
  }
  function m3dDraw() {
    if (!V3.r || !V3.root || !V3.canvas.parentNode) { return; }
    m3dCamera();
    V3.r.render(V3.scene, V3.cam);
    m3dLabels();
  }
  // the labels: the hovered or focused place, and the selected (or highlighted) place, written
  // over the model; the "!" marks of step 3 at their places
  function m3dLabels() {
    var lay = V3.slot && V3.slot.querySelector('.m3d-labels');
    if (!lay) { return; }
    var w = V3.sizeW, h = V3.sizeH, html = '', shown = {};
    function put(place, cls, text) {
      var a = V3.anchors[place]; if (!a || shown[place + cls]) { return; }
      shown[place + cls] = true;
      var v = a.clone().project(V3.cam);
      if (v.z > 1 || v.x < -1.05 || v.x > 1.05 || v.y < -1.05 || v.y > 1.05) { return; }
      var x = (v.x + 1) / 2 * w, y = (1 - v.y) / 2 * h;
      html += '<span class="' + cls + (x > w * 0.85 ? ' left' : '') + '" style="left:' + Math.round(x) + 'px;top:' + Math.round(y) + 'px">' + text + '</span>';
    }
    if (V3.mode === 'mill') {
      M.mill_places.places.forEach(function (p) { if (m3dTypical(p.id)) { put(p.id, 'm3d-pin', '!'); } });
    }
    [V3.hi, V3.hover].forEach(function (pl) {
      if (!pl || !m3dPlace(pl)) { return; }
      var p = m3dPlace(pl);
      put(pl, 'm3d-lab' + (pl === V3.hi ? ' on' : ''), esc(p.label) + (pl === V3.hi && V3.mode === 'result' && V3.causeName ? '<small>' + esc(V3.causeName) + '</small>' : ''));
    });
    if (lay.innerHTML !== html) {
      lay.innerHTML = html;
      // a label that would leave the picture on the right is written to the left of its place
      lay.querySelectorAll('.m3d-lab:not(.left)').forEach(function (n) { if (n.offsetLeft + 10 + n.offsetWidth > w - 4) { n.classList.add('left'); } });
    }
  }
  // the animation of a result (rolls, coils and strip moving); none under reduced motion
  function m3dLoop() {
    if (V3.raf || !V3.playing) { return; }
    V3.last = performance.now();
    var step = function (now) {
      V3.raf = 0;
      if (!V3.playing || !V3.r || !V3.canvas.parentNode || !V3.visible || document.hidden) { return; }
      var dt = Math.min(0.05, (now - V3.last) / 1000); V3.last = now;
      V3.spin.forEach(function (s) { s.obj.rotation.z += s.w * dt * 0.5; });
      m3dTicks(dt);
      m3dDraw();
      V3.raf = requestAnimationFrame(step);
    };
    V3.raf = requestAnimationFrame(step);
  }
  function m3dStop() { if (V3.raf) { cancelAnimationFrame(V3.raf); V3.raf = 0; } }
  function m3dPlayButton() {
    var b = V3.slot && V3.slot.querySelector('[data-m3d-act="play"]');
    if (b) { b.textContent = V3.playing ? 'Pause' : 'Play'; b.setAttribute('aria-pressed', V3.playing ? 'false' : 'true'); }
    if (V3.slot) { V3.slot.setAttribute('data-m3d-playing', V3.playing ? 'yes' : 'no'); }
  }

  // ------------------------------------------------------------------ mounting into a view
  // after every drawing of the page (the observer below): the one canvas goes into the slot the
  // view has, the model is built again only when the sizes it is drawn from changed
  function m3dMount() {
    if (!V3.on) { return; }
    var slot = app.querySelector('.m3d[data-m3d]');
    if (!slot) { m3dStop(); V3.slot = null; return; }
    if (V3.failed) { m3dFailed(slot); return; }
    if (!window.THREE) {
      m3dLoad().then(function () { m3dMount(); }, function (err) { V3.failed = true; reportError('part', err, {part: 'The 3D view'}); m3dFailed(app.querySelector('.m3d[data-m3d]')); });
      return;
    }
    try { m3dMountNow(slot); } catch (err) { V3.failed = true; reportError('part', err, {part: 'The 3D view'}); m3dFailed(slot); }
  }
  function m3dFailed(slot) {
    if (!slot) { return; }
    slot.setAttribute('data-m3d-state', 'failed');
    var m = slot.querySelector('.m3d-msg'); if (m) { m.textContent = 'The 3D view could not be drawn here. The rest of the page is as without it.'; m.hidden = false; }
  }
  function m3dMountNow(slot) {
    if (!V3.r) { m3dCreate(); }
    var view = slot.querySelector('.m3d-view'), mode = slot.getAttribute('data-m3d');
    V3.slot = slot;
    if (V3.canvas.parentNode !== view) { view.appendChild(V3.canvas); V3.sizeW = 0; }
    if (V3.ro) { V3.ro.disconnect(); V3.ro.observe(view); }
    if (V3.io) { V3.io.disconnect(); V3.io.observe(view); }
    var sum = mode === 'result' ? S.summary : null;
    var get = mode === 'result' ? function (id) { var v = S.runAnswers && S.runAnswers.values ? S.runAnswers.values[id] : null; return v === undefined ? null : v; } : val;
    var d = m3dDims(get, sum ? sum.strip_view : null);
    var key = mode + '|' + JSON.stringify(d) + (sum ? '|' + (S.run && S.run.id) : '');
    var fresh = key !== V3.key;
    if (fresh) { m3dBuild(d); V3.key = key; V3.dims = d; V3.bands = null; }
    var newMode = mode !== V3.mode;
    if (newMode) { V3.sel = null; V3.hover = null; }
    V3.mode = mode;
    m3dResize();
    V3.nozHi = {};
    if (mode === 'result') {
      var c = m3dCause(sum);
      V3.hi = c ? M.mill_places.causes[c.id] : null;
      V3.causeName = c ? c.name : '';
      m3dNozzlesOf(sum, c).forEach(function (n) { V3.nozHi[n.index] = true; });
      var nb = fresh || !V3.bands ? m3dBands(sum, V3.dims) : sum.strip_view.observed_positions_m.length;
      slot.setAttribute('data-m3d-cause', c ? c.id : '');
      slot.setAttribute('data-m3d-bands', String(V3.bands ? nb : 0));
      slot.setAttribute('data-m3d-nozzles', Object.keys(V3.nozHi).map(function (k) { return V3.noz.filter(function (n) { return String(n.index) === k; })[0]; }).filter(Boolean).map(function (n) { return n.number; }).join(','));
      if (V3.playState === undefined) { V3.playState = !m3dReduce(); }
      V3.playing = V3.playState;
    } else {
      V3.hi = V3.sel;
      V3.playing = false;
      V3.entries = V3.sel ? m3dEntries(V3.sel) : [];
      m3dMarkForm(); m3dPaintSide();          // the marks need the form drawn: painted now
    }
    // a new model, a new view or a new cause: the view starts from home (near the cause)
    if (fresh || newMode || (mode === 'result' && V3.homeFor !== V3.hi)) { V3.homeFor = V3.hi; m3dHome(); }
    slot.setAttribute('data-m3d-place', V3.hi || '');
    slot.setAttribute('data-m3d-state', 'ready');
    var msg = slot.querySelector('.m3d-msg'); if (msg) { msg.hidden = true; }
    m3dPlayButton();
    m3dResize(); m3dColours(); m3dDraw();
    if (V3.playing) { m3dLoop(); } else { m3dStop(); }
  }
  if (window.MutationObserver) {
    new MutationObserver(function () { if (V3.on) { m3dMount(); } }).observe(app, {childList: true});
  }
  // step 3: a changed answer may change a size or a mark (drawn again when it did)
  var m3dSoon = null;
  document.addEventListener('change', function (e) {
    if (!V3.on || S.view !== 'input' || !e.target.closest || !e.target.closest('#app')) { return; }
    clearTimeout(m3dSoon);
    m3dSoon = setTimeout(function () {
      if (!app.querySelector('.m3d[data-m3d="mill"]')) { return; }
      m3dMount(); m3dPaintSide();
    }, 350);
  });
  function m3dPaintSide() {
    var side = app.querySelector('.m3d[data-m3d="mill"] #m3d-side'), pl = app.querySelector('.m3d[data-m3d="mill"] .m3d-places');
    if (side) { var h = m3dSideMill(); if (side.innerHTML !== h) { side.innerHTML = h; } }
    if (pl) { var h2 = m3dPlaceButtons(); if (pl.innerHTML !== h2) { pl.innerHTML = h2; } }
    m3dLabels();
  }

  // ------------------------------------------------------------------ choosing a place (step 3)
  function m3dMarkForm() {
    app.querySelectorAll('.m3d-here').forEach(function (n) { n.classList.remove('m3d-here'); });
    V3.entries.forEach(function (e) { e.node.classList.add('m3d-here'); });
  }
  function m3dOpen(node) {
    var d = node;
    while (d) { if (d.tagName === 'DETAILS' && !d.open) { d.open = true; } d = d.parentElement ? d.parentElement.closest('details') : null; }
  }
  function m3dSelect(place, toggle) {
    if (V3.mode !== 'mill') { V3.hover = place; m3dColours(); m3dDraw(); return; }
    V3.sel = toggle && V3.sel === place ? null : place;
    V3.hi = V3.sel;
    V3.entries = V3.sel ? m3dEntries(V3.sel) : [];
    V3.entries.forEach(function (e) { m3dOpen(e.node); });
    m3dMarkForm();
    if (V3.slot) { V3.slot.setAttribute('data-m3d-place', V3.sel || ''); }
    var keep = document.activeElement && document.activeElement.getAttribute && document.activeElement.getAttribute('data-m3d-place');
    m3dPaintSide();
    if (keep) { var b = app.querySelector('[data-m3d-place="' + keep + '"]'); if (b) { b.focus({preventScroll: true}); } }
    m3dColours(); m3dDraw();
    if (V3.sel) {
      var p = m3dPlace(V3.sel), n = V3.entries.length;
      announce(p.label + ': ' + (n ? n + ' group' + (n === 1 ? '' : 's') + ' of questions opened below.' : 'no questions shown on this way in.'));
    }
  }
  function m3dGo(i) {
    var e = V3.entries[i];
    if (!e) { return; }
    m3dOpen(e.first);
    var target = e.first;
    target.scrollIntoView({block: 'center'});
    target.classList.remove('flash'); void target.offsetWidth; target.classList.add('flash');
    var f = target.tagName === 'DETAILS' ? target.querySelector('summary') : target.querySelector('input,select,button');
    if (f) { f.focus({preventScroll: true}); }
  }
  document.addEventListener('click', function (e) {
    var t = e.target.closest && e.target.closest('button[data-m3d-place],button[data-m3d-go],button[data-m3d-act]');
    if (!t || !V3.on) { return; }
    if (t.hasAttribute('data-m3d-place')) { m3dSelect(t.getAttribute('data-m3d-place'), true); return; }
    if (t.hasAttribute('data-m3d-go')) { m3dGo(Number(t.getAttribute('data-m3d-go'))); return; }
    var a = t.getAttribute('data-m3d-act');
    if (!V3.r) { return; }
    V3.touched = a === 'in' || a === 'out' || V3.touched;
    if (a === 'in') { V3.dist = Math.max(V3.home.dist * 0.2, V3.dist * 0.8); }
    else if (a === 'out') { V3.dist = Math.min(V3.home.dist * 2.5, V3.dist * 1.25); }
    else if (a === 'reset') { m3dHome(); }
    else if (a === 'play') { V3.playState = V3.playing = !V3.playing; m3dPlayButton(); if (V3.playing) { m3dLoop(); } else { m3dStop(); } }
    m3dDraw();
  });
  // hovering or focusing a place button lights that place on the model
  function m3dHover(place) { if (V3.hover === place) { return; } V3.hover = place; m3dColours(); m3dDraw(); }
  document.addEventListener('mouseover', function (e) { var t = V3.on && e.target.closest && e.target.closest('button[data-m3d-place]'); if (t) { m3dHover(t.getAttribute('data-m3d-place')); } });
  document.addEventListener('mouseout', function (e) { var t = V3.on && e.target.closest && e.target.closest('button[data-m3d-place]'); if (t) { m3dHover(null); } });
  document.addEventListener('focusin', function (e) { var t = V3.on && e.target.closest && e.target.closest('button[data-m3d-place]'); if (t) { m3dHover(t.getAttribute('data-m3d-place')); } });
  document.addEventListener('focusout', function (e) { var t = V3.on && e.target.closest && e.target.closest('button[data-m3d-place]'); if (t) { m3dHover(null); } });

  // ------------------------------------------------------------------ turning, zooming, picking
  function m3dPick(ev) {
    var T = window.THREE, rc = V3.canvas.getBoundingClientRect();
    var p = new T.Vector2((ev.clientX - rc.left) / rc.width * 2 - 1, -((ev.clientY - rc.top) / rc.height) * 2 + 1);
    V3.ray.setFromCamera(p, V3.cam);
    var hits = V3.ray.intersectObject(V3.root, true);
    for (var i = 0; i < hits.length; i++) {
      var o = hits[i].object;
      if (o.userData.noPick) { continue; }
      while (o && !o.userData.place) { o = o.parent; }
      if (o) { return o.userData.place; }
    }
    return null;
  }
  function m3dEvents(cv) {
    cv.addEventListener('pointerdown', function (e) {
      V3.drag = {x: e.clientX, y: e.clientY, moved: false};
      try { cv.setPointerCapture(e.pointerId); } catch (err) { /* not captured */ }
    });
    cv.addEventListener('pointermove', function (e) {
      if (!V3.root) { return; }
      if (V3.drag) {
        var dx = e.clientX - V3.drag.x, dy = e.clientY - V3.drag.y;
        if (!V3.drag.moved && Math.abs(dx) + Math.abs(dy) < 4) { return; }
        V3.drag.moved = true; V3.drag.x = e.clientX; V3.drag.y = e.clientY;
        V3.az -= dx * 0.008; V3.el = Math.max(-0.15, Math.min(1.45, V3.el + dy * 0.006)); V3.touched = true;
        m3dDraw();
        return;
      }
      var p = m3dPick(e);
      cv.style.cursor = p ? 'pointer' : 'grab';
      m3dHover(p);
    });
    cv.addEventListener('pointerup', function (e) {
      var d = V3.drag; V3.drag = null;
      if (d && !d.moved) { var p = m3dPick(e); if (p) { m3dSelect(p, true); } }
    });
    cv.addEventListener('pointerleave', function () { if (!V3.drag) { m3dHover(null); } });
    cv.addEventListener('wheel', function (e) {
      e.preventDefault(); V3.touched = true;
      V3.dist = Math.max(V3.home.dist * 0.2, Math.min(V3.home.dist * 2.5, V3.dist * (e.deltaY > 0 ? 1.12 : 0.89)));
      m3dDraw();
    }, {passive: false});
    cv.addEventListener('keydown', function (e) {
      var k = e.key, done = true;
      if (k === 'ArrowLeft') { V3.az += 0.12; } else if (k === 'ArrowRight') { V3.az -= 0.12; }
      else if (k === 'ArrowUp') { V3.el = Math.min(1.45, V3.el + 0.08); } else if (k === 'ArrowDown') { V3.el = Math.max(-0.15, V3.el - 0.08); }
      else if (k === '+' || k === '=') { V3.dist = Math.max(V3.home.dist * 0.2, V3.dist * 0.85); } else if (k === '-' || k === '_') { V3.dist = Math.min(V3.home.dist * 2.5, V3.dist * 1.18); }
      else if (k === '0' || k === 'Home') { m3dHome(); } else { done = false; }
      if (done) { e.preventDefault(); e.stopPropagation(); V3.touched = k !== '0' && k !== 'Home'; m3dDraw(); }
    });
  }
