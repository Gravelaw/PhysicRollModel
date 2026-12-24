  // ------------------------------------------------------------------ the 3D view (issue 97)
  // The toggle "3D view" in the top bar is off by default; its state is kept with
  // the unsent answers in this tab's session store (as the set-up view is). With it on, step 3
  // "Your mill" opens with a schematic mill drawn from the answers: each part is a place (the
  // table band_plain.MILL_PLACES, sent as meta.mill_places) that leads to its questions in the
  // form below; a band cause result gets the card "On the mill" after the headline, with the
  // place of the selected cause highlighted and the bands drawn on the strip; the card and the
  // shortlist share one frame (m3dPairOpen), in which the card stays in view while the shortlist
  // is read. What the model shows is data (m3dShow: a place, a name, bands, nozzles), so that
  // another result can drive it. With it off the
  // page is exactly as without it: no slot, no canvas, no request. three.js
  // (/vendor/three.min.js) is loaded only when the toggle is turned on. The model is a drawing,
  // never a computation: sizes come from the answers where given, typical proportions where not.
  var V3 = {on: false, gl: null, lib: null, r: null, canvas: null, scene: null, cam: null, root: null,
    parts: {}, anchors: {}, corners: null, info: {}, spin: [], ticks: null, path: null, key: null, mode: null,
    selAlso: [], from: null, going: false, also: [], seen: null, seenKey: '', tags: [], shut: false, over: null, fault: null, builds: 0, made: 0, az: 0, el: 0, dist: 10, home: null, target: null, view: null, move: null, sel: null, hover: null, hi: null, name: '',
    noz: [], nozHi: {}, status: null, by: 'limit', subs: {}, coils: {}, strips: [], pb: null, side: 'pass', playing: false, raf: 0, last: 0, t: 0, slot: null, visible: true,
    ov: null, ovKey: '', show: '', why: '', val: '', route: 0, halves: [], shakeRaf: 0, mats: [], entries: [], drag: null, ro: null, io: null, mq: null, legend: true, pin: '', failed: false};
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
    V3.shut = !!saved && saved.view3d_shut === true;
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
    else if (document.getElementById('elapsed')) { m3dwRedraw(); }
    else if (S.view === 'run' && S.run && S.summary && app.querySelector('.result') && m3dHas(S.summary)) { rerenderResult(); }
  }
  function m3dBandResult(sum) { return !!sum && sum.way_in !== 'setup' && !sum.fault_kind; }
  function m3dHas(sum) { return m3dBandResult(sum) || m3dfResult(sum) || m3dsResult(sum); }     // a result with the card "On the mill"
  function m3dInput(mode) { return mode === 'mill' || mode === 'see' || mode === 'rolling'; }     // a step: the model is drawn from the answers as they stand
  // off: the renderer and its drawing context are given back; nothing of the 3D view stays
  function m3dOff() {
    m3dStop();
    if (V3.r) { try { V3.r.dispose(); V3.r.forceContextLoss(); } catch (err) { /* already gone */ } }
    if (V3.canvas && V3.canvas.parentNode) { V3.canvas.parentNode.removeChild(V3.canvas); }
    if (V3.ro) { V3.ro.disconnect(); } if (V3.io) { V3.io.disconnect(); }
    V3.r = null; V3.canvas = null; V3.scene = null; V3.root = null; V3.key = null; V3.mode = null; V3.mats = [];
    V3.sel = null; V3.from = null; V3.selAlso = []; V3.entries = []; V3.hover = null; V3.slot = null; V3.target = null; V3.view = null; V3.move = null; V3.touched = false; V3.bands = null; V3.corners = null; V3.labAt = null;
    V3.status = null; V3.subs = {}; V3.coils = {}; V3.strips = []; V3.pb = null; V3.side = 'pass'; V3.playing = false;
    V3.ov = null; V3.ovKey = ''; V3.halves = []; V3.seen = null; V3.seenKey = ''; V3.tags = []; V3.also = []; V3.over = null; m3dvForget();
    app.querySelectorAll('.m3d-here').forEach(function (n) { n.classList.remove('m3d-here'); });
  }

  // ------------------------------------------------------------------ the slots in the views
  function m3dTools(result) {
    return '<div class="m3d-tools" role="group" aria-label="The view of the model">' +
      '<span class="m3d-tset">' + (result ? '<button type="button" class="btn" data-m3d-act="play" aria-pressed="false">Pause</button>' : '') +
      '<button type="button" class="btn" data-m3d-act="in" aria-label="Zoom in">+</button><button type="button" class="btn" data-m3d-act="out" aria-label="Zoom out">−</button></span>' +
      Object.keys(M3D_VIEWS).map(function (k) { return '<button type="button" class="btn" data-m3d-view-go="' + k + '" aria-pressed="false">' + M3D_VIEWS[k].label + '</button>'; }).join('') +
      '<button type="button" class="btn" data-m3d-act="reset">Reset view</button></div>';
  }
  function m3dStage(result) {
    return '<div class="m3d-stage"><div class="m3d-view"></div><div class="m3d-labels" aria-hidden="true"></div>' + (result === null ? '' : '<div class="m3d-key" hidden></div>') +
      '<p class="m3d-msg" role="status">Loading the 3D view…</p>' + m3dTools(result) + '</div>';
  }
  function m3dHonest(more) {
    var w = m3dWords();
    return '<p class="m3d-honest"><span aria-hidden="true">ⓘ</span> ' + esc(w.honest || '') + (more ? ' ' + esc(more) : '') + '</p>';
  }
  // the colours of the parts (a fold, open at first)
  function m3dLegend(bands) {
    var w = m3dWords();
    function item(token, label, id) { return '<li data-kind="' + id + '"><span class="m3d-sw" style="background:var(' + token + ')" aria-hidden="true"></span>' + esc(label) + '</li>'; }
    return '<details class="m3d-legend" data-m3d-legend="1"' + (V3.legend ? ' open' : '') + '><summary>' + esc(w.legend || '') + '</summary><ul>' +
      M.mill_places.kinds.map(function (k) { return item(k.token, k.label, k.id); }).join('') + item('--orange', w.legend_selected || '', 'selected') +
      (bands ? item('--m3-band', bands === true ? w.legend_band || '' : bands, bands === true ? 'band' : 'seen') : '') + '</ul></details>';
  }
  document.addEventListener('toggle', function (e) {
    if (e.target.getAttribute && e.target.getAttribute('data-m3d-legend')) { V3.legend = e.target.open; m3dPin(); if (V3.slot) { m3dStick(); } }
  }, true);
  // step 3: the model at the top of the step, its places below it; on a wide window beside the
  // questions (the frame .m3dcols, closed by m3dMillEnd after the last question)
  function m3dMillSlot() {
    if (!V3.on || !M.mill_places) { return ''; }
    return '<div class="m3dcols"><div class="m3d" data-m3d="mill" data-m3d-state="loading" role="group" aria-label="The mill in 3D: its parts lead to their questions">' +
      '<div class="m3d-grid">' + m3dStage(null) + '<div class="m3d-side" id="m3d-side">' + m3dSideMill() + '</div></div>' +
      '<div class="m3d-places" role="group" aria-label="Places on the mill">' + m3dPlaceButtons() + '</div>' + m3dHonest() + m3dLegend(false) + '</div><div class="m3dform">';
  }
  function m3dMillEnd() { return V3.on && M.mill_places ? '</div></div>' : ''; }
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
      return '<h3>Your mill in 3D</h3><p class="small">Select a part on the model, or a place in the list, to see its questions. Drag to turn the model, + and − to zoom.</p>' +
        '<p class="small soft">A <span class="m3d-mark" aria-hidden="true">!</span> marks a place with key values still at the typical ones.</p>';
    }
    var p = m3dPlace(V3.sel), es = V3.entries, n = V3.sel === M.mill_places.off.id ? 0 : m3dTypical(V3.sel);
    var info = V3.info[V3.sel];
    return '<h3>' + esc(p.label) + '</h3>' + (p.help ? '<p class="small">' + esc(p.help) + '</p>' : '') +
      (info && info.size ? '<p class="small soft">Drawn: ' + esc(info.size) + '</p>' : '') +
      (n ? '<p class="small m3d-warn"><span class="m3d-mark" aria-hidden="true">!</span> ' + n + ' key value' + (n === 1 ? ' is' : 's are') + ' still the typical ' + (n === 1 ? 'one' : 'ones') + '.</p>' : '') +
      (es.length ? '<p class="small"><strong>Its questions</strong>' + (V3.from === 'form' ? ':' : ' (opened in the form):') + '</p><ul class="m3d-go">' + es.map(function (e, i) {
        return '<li><button type="button" class="btn link" data-m3d-go="' + i + '">' + esc(e.title) + '</button>' + (e.key ? ' <span class="small soft">key value</span>' : e.also ? ' <span class="small soft">also asked here</span>' : e.n > 1 ? ' <span class="small soft">' + e.n + ' values</span>' : '') + '</li>';
      }).join('') + '</ul>' : '<p class="small soft">No question of this place is shown on this way in.</p>');
  }
  // the result: the card "On the mill" after the headline (a band cause result only)
  function m3dCard(sum) {
    if (!V3.on || !M.mill_places || !m3dHas(sum) || m3dsResult(sum)) { return ''; }
    if (sum.fault_kind) { return m3dfCard(sum); }
    var bands = m3dBandsOf(sum).length > 0, rid = String(S.run && S.run.id);
    if (V3.mode !== 'result' || V3.runId !== rid) { V3.runId = rid; m3dvForget(); }      // another result: nothing drawn yet
    return '<section class="card noprint m3dcard" id="onmill"><h2>On the mill</h2>' +
      '<p class="howto">Orange is the part where the selected cause sits' + (bands ? ', dark stripes are the bands you saw' : '') + '. Select another cause in the shortlist to move it.</p>' + m3dvalHow() +
      '<div class="m3d" data-m3d="result" data-m3d-state="loading" role="group" aria-label="The mill in 3D with the selected cause">' + m3dLegend(bands) +
      '<div class="m3d-grid"><div class="m3ds-bar" data-m3dv-part="bar">' + m3dvBar(sum) + '</div>' + m3dStage(true) + '<div class="m3d-side" id="m3d-side">' + m3dSideResult(sum) + '</div></div>' + m3dHonest(m3dWords().motion) + '</div></section>';
  }
  // the frame of the headline, the card and the shortlist: the card stays in view as long as the
  // shortlist is on the screen, and no longer (above it, or beside it on a wide window)
  function m3dPairOpen(sum) { return V3.on && M.mill_places && m3dHas(sum) ? '<div class="m3dpair"' + (V3.pin ? ' style="' + V3.pin + '"' : '') + '>' : ''; }
  function m3dPairClose(sum) { return m3dPairOpen(sum) ? '</div>' : ''; }
  // what is above the picture in the card scrolls away under the result bar; the shortlist then
  // starts below the part of the card that stays (both measured, as the words wrap)
  function m3dPin() {
    var card = app.querySelector('.m3dpair > .m3dcard'), pair = card && card.parentNode, bar = app.querySelector('.resbar');
    if (!card) { return; }
    var head = card.querySelector('.m3d-grid').getBoundingClientRect().top - card.getBoundingClientRect().top, top = bar ? bar.offsetHeight : 0;
    head = Math.max(0, Math.round(head) - 8);
    // kept for the next drawing of the page, which scrolls to an opened cause before this runs again
    V3.pin = '--m3bar:' + top + 'px;--m3head:' + head + 'px;--m3pin:' + (top + card.offsetHeight - head) + 'px';
    if (pair.getAttribute('style') !== V3.pin) { pair.setAttribute('style', V3.pin); }
  }
  function m3dCause(sum) {
    var id = S.openCause && sum.causes.some(function (c) { return c.id === S.openCause; }) ? S.openCause : sum.shortlist_ids[0];
    return sum.causes.filter(function (c) { return c.id === id; })[0] || null;
  }
  function m3dSideResult(sum) {
    if (sum.fault_kind) { return m3dfSide(sum); }
    var c = m3dCause(sum);
    if (!c) { return '<p class="small soft">No cause to show.</p>'; }
    var place = m3dPlace(M.mill_places.causes[c.id]), sv = sum.strip_view, h = m3dvPanel(sum);
    h += '<p class="small soft m3d-for">' + (c.id === sum.shortlist_ids[0] && c.id !== S.openCause ? 'Best-fitting cause' : 'Selected cause') + '</p>';
    h += '<h3>' + esc(c.name) + '</h3><p>' + standWords(c) + '</p>';
    h += '<p>Where on the mill: <strong>' + esc(place ? place.label : 'not placed') + '</strong>.</p>';
    var nz = m3dNozzlesOf(sum, c);
    if (nz.length) { h += '<p class="small">Nozzle' + (nz.length > 1 ? 's ' : ' ') + esc(nz.map(function (n) { return n.number; }).join(', ')) + ' drawn dark: weak or blocked' + (m3dPredictedNoz(sum).length ? ', or where the model puts the stripe' : '') + '.</p>'; }
    if (sv && sv.available && sv.observed_positions_m.length) {
      h += '<p class="small">Band' + (sv.observed_positions_m.length === 1 ? '' : 's') + ' you saw: ' +
        esc(sv.observed_positions_m.map(function (x) { return mmInt(x - sv.strip_start_m); }).join(', ')) + ' from the strip edge nearest nozzle 1. Drawn wider than to scale.</p>';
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
  function m3dBandsOf(sum) {
    var sv = sum.strip_view;
    return sv && sv.available ? sv.observed_positions_m.map(function (x) { return {x_m: x, width_m: isNum(sv.band_width_m) ? sv.band_width_m : null}; }) : [];
  }
  // what the model shows, as data: {place: the highlighted part, name: the words under its label,
  // nozzles: the nozzles drawn dark, bands: [{x_m on the barrel, width_m}], data: attributes of
  // the panel, also: more places lit with the first, seen: what is drawn on the exit strip besides
  // bands and tags: its small labels (06n_mill3d_steps.js), status: {place: kind of status} (a set-up result: 06l_mill3d_setup.js), subs: {place:
  // the words under its label}}. A cause result makes it here; step 3 shows only the selected place
  function m3dShowCause(sum) {
    if (sum.fault_kind) { return m3dfShow(sum); }
    var c = m3dCause(sum);
    return {place: c ? M.mill_places.causes[c.id] : null, name: c ? c.name : '', nozzles: m3dNozzlesOf(sum, c), bands: m3dBandsOf(sum), data: {'data-m3d-cause': c ? c.id : ''}};
  }
  function m3dShow(slot, show) {
    V3.hi = show.place || null; V3.name = show.name || ''; V3.also = show.also || []; V3.tags = show.tags || [];
    V3.status = show.status || null; V3.subs = show.subs || {};
    V3.nozHi = {};
    (show.nozzles || []).forEach(function (n) { V3.nozHi[n.index] = true; });
    m3dBands(show.bands || []); m3dqSeen(slot, show.seen || null);
    Object.keys(show.data || {}).forEach(function (k) { slot.setAttribute(k, show.data[k]); });
    m3dvApply(slot);
    slot.setAttribute('data-m3d-place', V3.hi || '');
    slot.setAttribute('data-m3d-bands', String(V3.bands ? V3.bandAt.length : 0));
    slot.setAttribute('data-m3d-nozzles', (show.nozzles || []).map(function (n) { return n.number; }).join(','));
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
    // the strip's place on the barrel: the middle unless the answers or the result say otherwise
    var zo = sv && sv.available && isNum(sv.strip_start_m) && isNum(sv.strip_end_m) ? (sv.strip_start_m + sv.strip_end_m - L) / 2 : num('strip_centre') !== null && gL ? mm(num('strip_centre')) - L / 2 : 0;
    zo = clamp(zo, -(L - W) / 2, (L - W) / 2);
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
    // the rolls the strip turns between a reel and the gap (the list "Rolls the strip turns"):
    // in the order of the list, the first nearest the stand; at most six a side are drawn
    var idle = {entry: [], exit: []}, idleN = {entry: 0, exit: 0};
    (Array.isArray(get('idle_rolls')) ? get('idle_rolls') : []).forEach(function (r) {
      if (!r || !idle[r.side] || !isNum(r.diameter_m) || r.diameter_m <= 0) { return; }
      idleN[r.side] += 1;
      if (idle[r.side].length < 6) { idle[r.side].push({r: clamp(r.diameter_m / 2000, 0.03, 0.6), mm: r.diameter_m, name: r.name || ''}); }
    });
    function idleWords(s) {
      var n = idleN[s], k = idle[s].length;
      return n ? '; ' + n + ' more roll' + (n === 1 ? '' : 's') + ' the strip turns: ' + idle[s].map(function (o) { return (o.name ? o.name + ' ' : '') + mmw(o.r * 2); }).join(', ') + (n > k ? ' (' + k + ' drawn)' : '') : '';
    }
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
    info.entry_rolls = {size: said('roll ' + mmw(re * 2) + ' across', gre) + '; free length ' + (gSe ? mw(Se) + (Se2 !== Se ? ', drawn as ' + mw(Se2) : '') : 'typical') + idleWords('entry')};
    info.exit_rolls = {size: said('roll ' + mmw(rd * 2) + ' across', grd) + '; free length ' + (gSx ? mw(Sx) + (Sx2 !== Sx ? ', drawn as ' + mw(Sx2) : '') : 'typical') + idleWords('exit')};
    info.ironing = {size: said('roll ' + mmw(ri * 2) + ' across', gri)};
    info.strip = {size: said(mmw(W) + ' wide', gW) + '; its thickness is not to scale'};
    info.gauge = {size: gxG ? mw(xG) + ' after the gap' : 'typical place'};
    info.shapemeter = {size: gxS ? mw(xS) + ' after the gap' : 'typical place'};
    info.stand = {size: 'schematic'}; info.gap = {size: 'schematic'}; info.drive = {size: 'schematic'}; info.oil = {size: 'schematic'};
    return {L: L, Lb: Lb, W: W, zo: zo, pitch: pitch, idle: idle, rw: rw, rb: rb, rb2: rb2, noz: noz, Ru: Ru, Rr: Rr, cu: cu, cr: cr, re: re, rd: rd, ri: ri,
      Se: Se2, Sx: Sx2, xG: xG, xS: xS, zc: zc ? zc / 1000 : null, zn: zn, gpos: gpos !== null ? gpos / 1000 : null, info: info};
  }

  // ------------------------------------------------------------------ colours
  // each kind of part has one colour (band_plain.MILL_PART_KINDS: its name in the legend and its
  // CSS token, light and dark) and one finish; orange is only ever the selected place
  function m3dTok(name) { return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || '#888888'; }
  function m3dPal() {
    var pal = {bg: m3dTok('--m3-bg'), floor: m3dTok('--m3-floor'), edge: m3dTok('--m3-edge'), core: m3dTok('--m3-core'),
      tick: m3dTok('--m3-core'), hi: m3dTok('--orange'), band: m3dTok('--m3-band'), neutral: m3dTok(M.mill_places.neutral.token), status: {}};
    M.mill_places.row_kinds.forEach(function (k) { pal.status[k.id] = m3dTok(k.token); });
    M.mill_places.kinds.forEach(function (k) { pal[k.id] = m3dTok(k.token); });
    return pal;
  }
  // stripes across the screen on a material (its uniform "stripe"): a status that has the colour of
  // another one is told apart by them, on the part as in the legend
  function m3dStripes(sh) {
    sh.uniforms.m3Stripe = this.userData.stripe; sh.uniforms.m3To = this.userData.stripeTo;
    sh.fragmentShader = 'uniform float m3Stripe;\nuniform vec3 m3To;\n' + sh.fragmentShader.replace('#include <opaque_fragment>',
      'if (m3Stripe > 0.5 && mod(gl_FragCoord.x + gl_FragCoord.y, 14.0) < 6.0) { outgoingLight = mix(outgoingLight, m3To, 0.8); }\n#include <opaque_fragment>');
  }
  var M3D_FINISH = {strip: [0.28, 0.3], work: [0.3, 0.3], backup: [0.25, 0.42], guide: [0.25, 0.38], frame: [0, 0.8],
    spray: [0.1, 0.5], measure: [0.05, 0.55], drive: [0.05, 0.65]};       // metalness, roughness

  // ------------------------------------------------------------------ the line of the strip
  // The strip runs over the top of each roll it meets: straight between two rolls (their upper
  // common tangent), round the roll between its two tangent points. circles: {x, y, r}, in the
  // running direction; r = 0 is a point (the roll gap). Returns the points, the gap's index and on how
  // many of the rolls between the coils the strip lies
  function m3dPath(circles) {
    var pts = [], gap = 0, ang = [], lies = 0, at = [], i;
    for (i = 0; i < circles.length - 1; i++) {
      var a = circles[i], b = circles[i + 1], dx = b.x - a.x, dy = b.y - a.y, D = Math.hypot(dx, dy);
      ang.push(Math.atan2(dy, dx) + Math.acos(Math.max(-1, Math.min(1, (a.r - b.r) / D))));
    }
    function put(c, t) { pts.push([c.x + c.r * Math.cos(t), c.y + c.r * Math.sin(t)]); }
    circles.forEach(function (c, k) {
      at.push(pts.length);
      if (k === 0) { put(c, ang[0]); return; }
      if (k === circles.length - 1) { put(c, ang[k - 1]); return; }
      if (!c.r) { gap = pts.length; pts.push([c.x, c.y]); return; }
      var t0 = ang[k - 1], t1 = ang[k], n = Math.max(1, Math.ceil((t0 - t1) / 0.12));
      if (t1 >= t0) { put(c, (t0 + t1) / 2); return; }
      lies += 1;
      for (var j = 0; j <= n; j++) { put(c, t0 + (t1 - t0) * j / n); }
    });
    return {pts: pts, gap: gap, lies: lies, at: at};       // at: the first point on each circle
  }
  // a ribbon along points of that line: from z0 to z1 across the width, lifted off the strip
  function m3dRibbon(P, z0, z1, lift) {
    var T = window.THREE, n = P.length, g = new T.PlaneGeometry(1, 1, n - 1, 1), pos = g.attributes.position;
    for (var i = 0; i < n; i++) {
      var a = P[Math.max(0, i - 1)], b = P[Math.min(n - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
      var x = P[i][0] - (b[1] - a[1]) / l * lift, y = P[i][1] + (b[0] - a[0]) / l * lift;
      pos.setXYZ(i, x, y, z0); pos.setXYZ(n + i, x, y, z1);
    }
    pos.needsUpdate = true; g.computeVertexNormals(); g.computeBoundingSphere();
    return g;
  }

  // ------------------------------------------------------------------ the scene
  function m3dCreate() {
    var T = window.THREE;
    var r = new T.WebGLRenderer({antialias: true, alpha: false, preserveDrawingBuffer: true});
    r.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    r.outputColorSpace = T.SRGBColorSpace;
    r.shadowMap.enabled = true; r.shadowMap.autoUpdate = false;     // drawn once per model: the parts only turn on the spot
    V3.r = r; V3.canvas = r.domElement; V3.made += 1;
    V3.canvas.className = 'm3d-canvas';
    V3.canvas.setAttribute('tabindex', '0');
    V3.canvas.setAttribute('role', 'img');
    V3.canvas.setAttribute('aria-label', 'The mill in 3D. Drag or use the arrow keys to turn it, + and − to zoom, 0 to reset.');
    V3.scene = new T.Scene();
    V3.cam = new T.PerspectiveCamera(30, 2, 0.1, 200);
    // one key light from above the operator side, a gentle light from all round
    V3.scene.add(new T.HemisphereLight(0xffffff, 0xa3adb2, 1.6));
    V3.key1 = new T.DirectionalLight(0xffffff, 2.3); V3.key1.castShadow = true;
    V3.key1.shadow.mapSize.set(2048, 2048); V3.key1.shadow.radius = 5; V3.key1.shadow.intensity = 0.45;
    V3.scene.add(V3.key1); V3.scene.add(V3.key1.target);
    V3.ray = new T.Raycaster();
    m3dEvents(V3.canvas);
    if (window.ResizeObserver) { V3.ro = new ResizeObserver(function () { m3dResize(); m3dDraw(); m3dPin(); m3dStick(); }); }
    if (window.IntersectionObserver) { V3.io = new IntersectionObserver(function (es) { V3.visible = es[es.length - 1].isIntersecting; if (V3.visible && V3.playing) { m3dLoop(); } }); }
    if (window.matchMedia && !V3.mq) {
      V3.mq = window.matchMedia('(prefers-color-scheme: dark)');
      var redo = function () { if (V3.r) { if (V3.slot && V3.root) { m3dvApply(V3.slot); } m3dColours(); m3dDraw(); } };
      if (V3.mq.addEventListener) { V3.mq.addEventListener('change', redo); } else if (V3.mq.addListener) { V3.mq.addListener(redo); }
    }
  }
  // what one model holds is given back: its geometries are shared, so each is freed once
  function m3dFree(root) {
    var seen = [];
    root.traverse(function (o) {
      [o.geometry, o.material].forEach(function (x) { if (x && seen.indexOf(x) < 0) { seen.push(x); x.dispose(); } });
      if (o.isInstancedMesh) { o.dispose(); }
    });
  }
  function m3dBuild(d) {
    var T = window.THREE, pal = m3dPal(), kinds = M.mill_places.place_kinds;
    if (V3.root) { V3.scene.remove(V3.root); m3dFree(V3.root); }
    var root = new T.Group(), cache = {}; V3.coils = {}; V3.seen = null; V3.seenKey = ''; V3.builds += 1;
    V3.root = root; V3.parts = {}; V3.anchors = {}; V3.mats = []; V3.spin = []; V3.info = d.info; V3.nozMeshes = []; V3.bands = null; V3.ov = null; V3.ovKey = ''; V3.halves = []; V3.stripCut = 0;
    // one box and one cylinder for the whole model, scaled; one material per kind and place
    var gBox = new T.BoxGeometry(1, 1, 1), gCyl = new T.CylinderGeometry(1, 1, 1, 56), gBoxE = new T.EdgesGeometry(gBox, 30), gCylE = new T.EdgesGeometry(gCyl, 30);
    var line = new T.LineBasicMaterial({color: pal.edge, transparent: true, opacity: 0.4});
    V3.line = line;
    function mat(role, place, opts) {
      opts = opts || {};
      var key = role + '|' + place + '|' + (opts.opacity || 1) + '|' + (opts.side || 0) + '|' + (opts.entry ? 1 : 0);
      if (cache[key]) { return cache[key]; }
      var f = M3D_FINISH[role] || [0, 0.8];
      var m = new T.MeshStandardMaterial({color: pal[role], roughness: f[1], metalness: f[0], transparent: !!opts.opacity,
        opacity: opts.opacity || 1, side: opts.side || 0, depthWrite: !opts.opacity});
      m.userData.stripe = {value: 0}; m.userData.stripeTo = {value: new T.Color(pal.bg)}; m.onBeforeCompile = m3dStripes;
      V3.mats.push({mat: m, role: role, place: place, keep: !!opts.keep, entry: !!opts.entry});
      cache[key] = m;
      return m;
    }
    function add(obj, place, parent) {
      (parent || root).add(obj);
      if (place) { obj.userData.place = place; (V3.parts[place] = V3.parts[place] || []).push(obj); }
      return obj;
    }
    function mesh(g, m) { var o = new T.Mesh(g, m); o.castShadow = !m.transparent; return o; }
    function outline(o, g) { var e = new T.LineSegments(g, line); e.userData.noPick = true; o.add(e); return o; }
    function cylZ(r, len, m, out) { var o = mesh(gCyl, m); o.rotation.x = Math.PI / 2; o.scale.set(r, len, r); return out ? outline(o, gCylE) : o; }
    function cylX(r, len, m) { var o = mesh(gCyl, m); o.rotation.z = Math.PI / 2; o.scale.set(r, len, r); return o; }
    function cylY(r, len, m, out) { var o = mesh(gCyl, m); o.scale.set(r, len, r); return out ? outline(o, gCylE) : o; }
    function box(w, h, dz, m) { var o = mesh(gBox, m); o.scale.set(w, h, dz); return outline(o, gBoxE); }
    function bar(w, h, dz, m) { var o = mesh(gBox, m); o.scale.set(w, h, dz); o.castShadow = false; return o; }
    function at(o, x, y, z) { o.position.set(x, y, z); return o; }
    // a roll: barrel, necks and a line along it that shows it turning (w: the way it turns)
    function roll(r, len, place, x, y, w, neck, z) {
      var g = new T.Group(), m = mat(kinds[place], place);
      g.add(cylZ(r, len, m, true));
      if (neck) { g.add(cylZ(r * 0.5, len + 2 * neck, m)); }
      g.add(at(bar(Math.max(r * 0.09, 0.006), Math.max(r * 0.04, 0.004), len * 0.999, mat('core', place)), 0, r * 0.99, 0));
      at(g, x, y, z || 0); add(g, place);
      V3.spin.push({obj: g, w: w / r});
      return g;
    }
    var L = d.L, W = d.W, zo = d.zo, rw = d.rw, rb = d.rb, rb2 = d.rb2, t = 0.006;
    // the stand: work and backup rolls between two housing windows
    var yWt = rw + t / 2, yWb = -rw - t / 2, yBt = yWt + rw + rb, yBb = yWb - rw - rb2;
    var zw = L / 2 + 0.3, nk = 0.3, zP = -(L / 2 + 1.25);
    // the upper and the lower half of the stack (what shakes when chatter is shown)
    function half(o, s) { V3.halves.push({obj: o, s: s}); return o; }
    half(roll(rw, L, 'work_rolls', 0, yWt, 1, nk), 1);
    half(roll(rw, L, 'work_rolls', 0, yWb, -1, nk), -1);
    half(roll(rb, d.Lb, 'backup_rolls', 0, yBt, -1, zw - d.Lb / 2), 1);
    half(roll(rb2, d.Lb, 'backup_rolls', 0, yBb, 1, zw - d.Lb / 2), -1);
    var hx = Math.max(rb, rb2) + 0.1, yTop = yBt + rb + 0.42, yBot = yBb - rb2 - 0.3, post = 0.18, dz = 0.3;
    // the housing window on the operator side (towards the viewer) is drawn see-through
    [-zw, zw].forEach(function (z) {
      var see = z > 0, hm = mat('frame', 'stand', see ? {opacity: 0.13} : null), cm = mat('frame', 'stand', see ? {opacity: 0.16} : null);
      [-1, 1].forEach(function (s) { add(at(box(post, yTop - yBot, dz, hm), s * (hx + post / 2), (yTop + yBot) / 2, z), 'stand'); });
      add(at(box(2 * hx + 2 * post, 0.24, dz, hm), 0, yTop + 0.12, z), 'stand');
      add(at(box(2 * hx + 2 * post, 0.24, dz, hm), 0, yBot - 0.12, z), 'stand');
      // chocks: the boxes that carry the roll necks
      half(add(at(box(1.35 * rb, 1.35 * rb, 0.22, cm), 0, yBt, z), 'stand'), 1);
      half(add(at(box(1.35 * rb2, 1.35 * rb2, 0.22, cm), 0, yBb, z), 'stand'), -1);
      half(add(at(box(1.7 * rw, 1.6 * rw, 0.2, cm), 0, yWt, z), 'stand'), 1);
      half(add(at(box(1.7 * rw, 1.6 * rw, 0.2, cm), 0, yWb, z), 'stand'), -1);
      // the gap cylinders between the top beam and the top backup chock
      var c0 = yBt + 0.675 * rb, c1 = yTop;
      add(at(cylY(Math.min(0.16, 0.45 * rb), c1 - c0, mat(kinds.gap, 'gap'), true), 0, (c0 + c1) / 2, z), 'gap');
    });
    // the roll gap itself: a thin line where the strip enters the bite
    add(at(bar(0.03, 0.014, W + 0.04, mat(kinds.gap, 'gap')), -Math.sqrt(rw * 0.004), 0, zo), 'gap');
    V3.anchors.stand = new T.Vector3(hx + post, yTop + 0.12, zw);
    V3.anchors.gap = new T.Vector3(0, (yBt + 0.675 * rb + yTop) / 2, zw);
    V3.anchors.work_rolls = new T.Vector3(0, yWt, zw + 0.1);
    V3.anchors.backup_rolls = new T.Vector3(0, yBt + rb * 0.7, d.Lb * 0.35);
    // the spray headers on the entry side, one per work roll, with their nozzles; the spray of a
    // nozzle is as wide as its share of the header, narrower for a weak one, none for a blocked one
    var hr = 0.045, hxp = -(rw + 0.24), nr = Math.min(0.022, d.pitch * 0.32);
    var nzm = new T.MeshStandardMaterial({color: 0xffffff, roughness: 0.5, metalness: 0.1});
    V3.mats.push({mat: nzm, role: 'spray', place: 'sprays', inst: true});
    V3.noz = d.noz;
    var gNoz = new T.CylinderGeometry(nr * 0.7, nr, 0.07, 10).rotateZ(Math.PI / 2);
    var x0 = hxp + 0.1, x1 = -rw * 0.93, gFan = new T.CylinderGeometry(1, 0.12, 1, 4, 1, true).rotateY(Math.PI / 4).rotateZ(-Math.PI / 2);
    [yWt + 0.03, yWb - 0.03].forEach(function (hy) {
      add(at(cylZ(hr, L + 0.16, mat('spray', 'sprays'), true), hxp, hy, 0), 'sprays');
      var im = new T.InstancedMesh(gNoz, nzm, d.noz.length), fan = new T.InstancedMesh(gFan, mat('spray', 'sprays', {opacity: 0.3, side: T.DoubleSide}), d.noz.length);
      var mx = new T.Matrix4(), q = new T.Quaternion();
      d.noz.forEach(function (n, i) {
        im.setColorAt(i, new T.Color(pal.spray));
        var lv = isNum(n.level) ? Math.max(0, Math.min(1, n.level)) : 1, on = lv > 0 ? 1 : 0;
        mx.compose(new T.Vector3((x0 + x1) / 2, hy, n.z), q, new T.Vector3(on * Math.abs(x1 - x0) + 1e-6, on * 0.02 + 1e-6, on * d.pitch * 0.7 * (0.35 + 0.65 * lv) + 1e-6));
        fan.setMatrixAt(i, mx);
      });
      fan.userData.noPick = true; im.castShadow = false; im.userData.at = [hxp + 0.06, hy];
      add(im, 'sprays'); add(fan, 'sprays'); V3.nozMeshes.push(im);
    });
    V3.anchors.sprays = new T.Vector3(hxp, yWt + 0.05, L / 2 + 0.06);
    // the rolls outside the stand and the coils; the rolls the strip turns stand between the
    // entry (or exit) roll and the coil, falling away gently so that the strip lies on each
    var rs = 0.155, lift = 0.035, idleG = 0.24;
    function side(list, x, r, R, s, fall) {
      var out = [], px = x, pr = r;
      list.forEach(function (o) { px += s * (pr + idleG + o.r); pr = o.r; out.push({x: px, r: o.r, name: o.name}); });
      var xc = px + s * (pr + (list.length ? 0.4 : 0.6) + R), S = Math.abs(xc - x);
      var drop = Math.max(0.26, 1.6 * fall * S);      // steeper than the strip arrives, then steeper still
      out.forEach(function (o) { var u = Math.abs(o.x - x) / S; o.y = -fall * S * u - (drop - fall * S) * u * u - o.r; });
      return {rolls: out, coil: {x: xc, y: -drop - R, r: R}};
    }
    var en = side(d.idle.entry, -d.Se, d.re, d.Ru, -1, 0), ex = side(d.idle.exit, d.Sx, d.rd, d.Rr, 1, 1.15 * lift / (d.Sx - d.xS));
    var xU = en.coil.x, yU = en.coil.y, xR = ex.coil.x, yR = ex.coil.y;
    var run = [en.coil].concat(en.rolls.slice().reverse(), [{x: -d.Se, y: -d.re, r: d.re}, {x: 0, y: 0, r: 0},
      {x: d.xS, y: lift - rs, r: rs}, {x: d.Sx, y: -d.rd, r: d.rd}], ex.rolls, [ex.coil]);
    var path = m3dPath(run), P = path.pts;
    V3.path = P; V3.pathGap = path.gap; V3.pathExit = path.at[en.rolls.length + 4]; V3.run = {xR: xR, yR: yR, lies: path.lies + ' of ' + run.filter(function (c, k) { return c.r && k > 0 && k < run.length - 1; }).length};
    var yF = Math.min(yBot - 0.24, yU - d.Ru - 0.15, yR - d.Rr - 0.15);
    // two pieces, before and after the gap: a set-up result colours the exit one
    V3.circles = run; V3.stripT = t / 2;
    V3.strips = [mat('strip', 'strip', {side: T.DoubleSide, entry: true}), mat('strip', 'strip', {side: T.DoubleSide})].map(function (m, k) {
      return add(mesh(m3dRibbon(k ? P.slice(path.gap) : P.slice(0, path.gap + 1), zo - W / 2, zo + W / 2, t / 2), m), 'strip');
    });
    V3.anchors.strip = new T.Vector3(d.xG + 0.2, 0.02, zo + W * 0.42);
    // coils on their reels (the core, the mandrel and a pedestal on the drive side)
    function coil(R, c, x, y, place) {
      var g = new T.Group(), m = mat('strip', place);
      var body = cylZ(R, W, m, true), rings = [], line1 = null;
      g.add(body);
      g.add(cylZ(c, W + 0.05, mat('core', place), true));
      // the wraps: thin rings on the end faces
      for (var k = 1; k < 5; k++) { var ring = new T.LineSegments(gCylE, line); ring.rotation.x = Math.PI / 2; ring.scale.set(c + (R - c) * k / 5, W + 0.004, c + (R - c) * k / 5); ring.userData.noPick = true; g.add(ring); rings.push(ring); }
      line1 = at(bar(R - c, Math.max(0.014, R * 0.03), W + 0.008, mat('core', place)), (R + c) / 2, 0, 0);
      g.add(line1);
      at(g, x, y, zo); add(g, place);
      var turn = {obj: g, w: -1 / R}; V3.spin.push(turn);
      V3.coils[place] = {R: R, c: c, x: x, y: y, body: body, rings: rings, line: line1, turn: turn, W: W};
      var fm = mat('frame', place);
      add(at(cylZ(c * 0.6, 0.5, fm), x, y, zo - (W / 2 + 0.25)), place);
      add(at(box(0.4, y + c - yF, 0.36, fm), x, (y + c + yF) / 2, zo - (W / 2 + 0.55)), place);
      return g;
    }
    coil(d.Ru, d.cu, xU, yU, 'unwind');
    coil(d.Rr, d.cr, xR, yR, 'rewind');
    V3.anchors.unwind = new T.Vector3(xU - d.Ru * 0.5, yU + d.Ru * 0.5, zo + W / 2);
    V3.anchors.rewind = new T.Vector3(xR + d.Rr * 0.5, yR + d.Rr * 0.5, zo + W / 2);
    // the ironing roll pressed on the rewind coil
    var ia = 1.0, ixr = xR + (d.Rr + d.ri) * Math.sin(ia), iyr = yR + (d.Rr + d.ri) * Math.cos(ia);
    V3.iron = roll(d.ri, W + 0.1, 'ironing', ixr, iyr, 1, 0.08, zo);
    V3.anchors.ironing = new T.Vector3(ixr, iyr, zo + W / 2 + 0.1);
    // entry and exit rolls, the rolls the strip turns, the flatness roll, the thickness gauge
    roll(d.re, W + 0.3, 'entry_rolls', -d.Se, -d.re, -1, 0.1, zo);
    roll(d.rd, W + 0.3, 'exit_rolls', d.Sx, -d.rd, -1, 0.1, zo);
    en.rolls.forEach(function (o) { roll(o.r, W + 0.3, 'entry_rolls', o.x, o.y, -1, 0.1, zo).userData.idle = true; });
    ex.rolls.forEach(function (o) { roll(o.r, W + 0.3, 'exit_rolls', o.x, o.y, -1, 0.1, zo).userData.idle = true; });
    V3.anchors.entry_rolls = new T.Vector3(-d.Se, -d.re, zo + W / 2 + 0.24);
    V3.anchors.exit_rolls = new T.Vector3(d.Sx, -d.rd, zo + W / 2 + 0.24);
    var fr = roll(rs, W + 0.25, 'shapemeter', d.xS, lift - rs, -1, 0.1, zo);
    if (d.zc && d.zc > 0.004) {
      var nzz = Math.min(80, Math.floor((W + 0.2) / d.zc));
      for (var k = 1; k < nzz; k++) { var rg = new T.LineSegments(gCylE, line); rg.rotation.x = Math.PI / 2; rg.scale.set(rs + 0.002, 0.004, rs + 0.002); rg.userData.noPick = true; rg.position.z = -((nzz * d.zc) / 2) + k * d.zc; fr.add(rg); }
    }
    V3.anchors.shapemeter = new T.Vector3(d.xS, lift - rs, zo + W / 2 + 0.2);
    var gm = mat(kinds.gauge, 'gauge'), gz0 = zo - (W / 2 + 0.3), gzh = zo + (d.gpos !== null ? Math.min(W / 2, Math.max(-W / 2, d.gpos - W / 2)) : 0);
    add(at(box(0.16, 0.36 - yF, 0.16, gm), d.xG, (0.36 + yF) / 2, gz0), 'gauge');
    [1, -1].forEach(function (s) {
      add(at(box(0.12, 0.09, gzh - gz0 + 0.1, gm), d.xG, s * 0.3, (gz0 + gzh) / 2 + 0.05), 'gauge');
      add(at(box(0.18, 0.15, 0.18, gm), d.xG, s * 0.2, gzh), 'gauge');
    });
    V3.anchors.gauge = new T.Vector3(d.xG, 0.33, gzh);
    // the main drive on the drive side: spindles, the pinion box, the motor
    var z1 = -(zw + 0.15), dm = mat(kinds.drive, 'drive');
    [yWt, yWb].forEach(function (y, j) {
      var len = Math.abs(zP + 0.35 - z1), sr = Math.max(0.035, rw * 0.35), g = new T.Group();
      g.add(cylZ(sr, len, dm)); g.add(at(bar(0.012, 0.01, len, mat('core', 'drive')), 0, sr, 0));
      at(g, 0, y, (z1 + zP + 0.35) / 2); add(g, 'drive'); V3.spin.push({obj: g, w: (j ? -1 : 1) / rw});
    });
    add(at(box(0.8, Math.max(0.8, 2 * rw + 0.5), 0.6, dm), 0, 0, zP), 'drive');
    add(cylZ(0.07, 0.5, dm), 'drive').position.set(0, 0, zP - 0.5);
    add(at(cylZ(0.38, 0.8, dm, true), 0, 0, zP - 1.05), 'drive');
    [zP, zP - 1.05].forEach(function (z) { add(at(box(0.6, Math.max(0.05, -0.36 - yF), 0.6, dm), 0, (yF - 0.36) / 2, z), 'drive'); });
    V3.anchors.drive = new T.Vector3(0, 0.38, zP - 1.05);
    // the rolling oil: a tank under the entry side, a pipe up to the headers
    var om = mat(kinds.oil, 'oil'), tx = -Math.max(d.Se * 0.5, 0.95), tz = -(L / 2 + 0.85), y1 = yWt + 0.03;
    add(at(cylZ(0.3, 0.9, om, true), tx, yF + 0.42, tz), 'oil');
    add(at(cylX(0.035, hxp - tx, om), (hxp + tx) / 2, yF + 0.42, tz), 'oil');
    add(at(cylY(0.035, y1 - (yF + 0.42), om), hxp, (y1 + yF + 0.42) / 2, tz), 'oil');
    add(at(cylZ(0.035, Math.abs(tz) - L / 2 - 0.08, om), hxp, y1, (tz - L / 2 - 0.08) / 2), 'oil');
    V3.anchors.oil = new T.Vector3(tx, yF + 0.72, tz + 0.2);
    // the floor (not a place), with the shadow of the line on it
    var fx0 = xU - d.Ru - 0.5, fx1 = ixr + d.ri + 0.5, fz0 = zP - 1.8, fz1 = Math.max(zw, zo + W / 2) + 0.7;
    var fl = new T.Mesh(gBox, new T.MeshStandardMaterial({color: pal.floor, roughness: 1}));
    fl.scale.set(fx1 - fx0, 0.004, fz1 - fz0);
    fl.position.set((fx0 + fx1) / 2, yF - 0.02, (fz0 + fz1) / 2); fl.receiveShadow = true;
    fl.userData.noPick = true; fl.userData.floor = true;
    V3.mats.push({mat: fl.material, role: 'floor', place: null, keep: true});
    root.add(fl);
    // the light and its shadow cover the floor
    var kl = V3.key1, hs = Math.hypot(fx1 - fx0, fz1 - fz0) / 2 + 0.5, sc = kl.shadow.camera;
    kl.target.position.set((fx0 + fx1) / 2, yF, (fz0 + fz1) / 2);
    kl.position.set((fx0 + fx1) / 2 - 3, yF + 11, (fz0 + fz1) / 2 + 5);
    sc.left = -hs; sc.right = hs; sc.top = hs; sc.bottom = -hs; sc.near = 1; sc.far = 30; sc.updateProjectionMatrix();
    // the strip moving: small dashes near both edges, carried along the path
    var len = m3dLengths(P), nt = Math.floor(len.total / 0.4), tk = new T.InstancedMesh(gBox, mat('tick', null, {keep: true}), nt * 2);
    tk.userData.noPick = true; tk.userData.floor = true; root.add(tk);
    V3.ticks = {mesh: tk, n: nt, total: len.total, seg: len.seg, z: W / 2 - 0.025, zo: zo};
    V3.scene.add(root);
    // the corners of every part: what a view must hold, and what a label must keep clear of
    V3.corners = {}; V3.home = {pts: [], dist: 10};
    root.updateMatrixWorld(true);
    Object.keys(V3.parts).forEach(function (pl) {
      V3.corners[pl] = V3.parts[pl].map(function (o) { return m3dCorners(new T.Box3().setFromObject(o)); });
    });
    V3.corners.strip = P.slice(1).map(function (b, i) {
      return [P[i], b].reduce(function (a, p) { return a.concat([new T.Vector3(p[0], p[1], zo - W / 2), new T.Vector3(p[0], p[1], zo + W / 2)]); }, []);
    });
    Object.keys(V3.corners).forEach(function (pl) { V3.corners[pl].forEach(function (c) { V3.home.pts = V3.home.pts.concat(c); }); });
    m3dTicks(0);
    V3.r.shadowMap.needsUpdate = true;
  }
  function m3dLengths(P) {
    var total = 0, seg = [];
    for (var i = 0; i < P.length - 1; i++) { var l = Math.hypot(P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1]); seg.push(l); total += l; }
    return {total: total, seg: seg};
  }
  // the coils at other radii (metres; "Along the coil" played on a set-up result): the reels stay,
  // the wraps, the strip line and the roll pressed on the rewind coil follow
  function m3dCoils(Ru, Rr) {
    var d = V3.dims, moved = false, w = V3.coils;
    [['unwind', Ru], ['rewind', Rr]].forEach(function (x) {
      var o = w[x[0]], R = Math.max(x[1], o.c + 0.0005);
      if (Math.abs(o.R - R) < 1e-5) { return; }
      moved = true; o.R = R; o.turn.w = -1 / R;
      o.body.scale.set(R, o.W, R);
      o.rings.forEach(function (g, k) { var r = o.c + (R - o.c) * (k + 1) / 5; g.scale.set(r, o.W + 0.004, r); });
      o.line.scale.x = R - o.c; o.line.position.x = (R + o.c) / 2;
      V3.anchors[x[0]].set(o.x + (x[0] === 'unwind' ? -1 : 1) * R * 0.5, o.y + R * 0.5, d.zo + d.W / 2);
    });
    if (!moved) { return; }
    V3.circles[0].r = w.unwind.R; V3.circles[V3.circles.length - 1].r = w.rewind.R;
    var ia = 1.0, x = w.rewind.x + (w.rewind.R + d.ri) * Math.sin(ia), y = w.rewind.y + (w.rewind.R + d.ri) * Math.cos(ia);
    V3.iron.position.x = x; V3.iron.position.y = y; V3.anchors.ironing.x = x; V3.anchors.ironing.y = y;
    var path = m3dPath(V3.circles), P = path.pts, len = m3dLengths(P);
    V3.path = P; V3.pathGap = path.gap; V3.pathExit = path.at[V3.circles.length - 2 - d.idle.exit.length];
    V3.strips.forEach(function (s, k) { s.geometry.dispose(); s.geometry = m3dRibbon(k ? P.slice(path.gap + V3.stripCut) : P.slice(0, path.gap + 1), d.zo - d.W / 2, d.zo + d.W / 2, V3.stripT); });
    V3.ticks.total = len.total; V3.ticks.seg = len.seg; m3dTicks(0);
    // the shadow is drawn again only after a change that can be seen
    if (Math.abs((V3.shadeAt || 0) - w.unwind.R) > 0.02) { V3.shadeAt = w.unwind.R; V3.r.shadowMap.needsUpdate = true; }
  }
  // the bands on the strip after the gap and as rings on the rewind coil, at their places across
  // the width (metres on the barrel, as the result gives them)
  function m3dBands(bands) {
    var T = window.THREE, d = V3.dims, key = JSON.stringify(bands);
    if (V3.bands && V3.bandKey === key) { return; }
    if (V3.bands) { V3.root.remove(V3.bands); m3dFree(V3.bands); V3.mats = V3.mats.filter(function (x) { return x.role !== 'band' || x.seen; }); }
    V3.bands = null; V3.bandKey = key; V3.bandAt = [];
    if (!bands.length) { return; }
    var g = new T.Group(), m = new T.MeshStandardMaterial({color: m3dPal().band, roughness: 0.75, side: T.DoubleSide});
    V3.mats.push({mat: m, role: 'band', place: null, keep: true});
    // wide enough to be seen from the first view, never wider than the room between two bands
    var xs = bands.map(function (b) { return b.x_m; }).sort(function (a, b) { return a - b; }), near = 9;
    for (var i = 1; i < xs.length; i++) { if (xs[i] - xs[i - 1] > 1e-6) { near = Math.min(near, xs[i] - xs[i - 1]); } }
    var P = V3.path.slice(V3.pathGap), R = V3.run, ringG = new T.CylinderGeometry(1, 1, 1, 56, 1, true);
    bands.forEach(function (b) {
      var bw = Math.min(Math.max(b.width_m || 0, 0.075 * d.W), near * 0.6), z = b.x_m - d.L / 2;
      var s = new T.Mesh(m3dRibbon(P, z - bw / 2, z + bw / 2, 0.008), m); s.userData.place = 'strip'; s.userData.flat = true; g.add(s);
      var ring = new T.Mesh(ringG, m); ring.rotation.x = Math.PI / 2; ring.scale.set(d.Rr + 0.006, bw, d.Rr + 0.006);
      ring.position.set(R.xR, R.yR, z); ring.userData.place = 'strip'; g.add(ring);
      V3.bandAt.push({z: z, w: bw, mm: Math.round((z - (d.zo - d.W / 2)) * 1000)});
    });
    V3.bands = g; V3.root.add(g);
  }
  // the dashes moved on by adv metres of the drawing
  function m3dTicks(adv) {
    var tk = V3.ticks; if (!tk) { return; }
    var T = window.THREE, mx = new T.Matrix4(), q = new T.Quaternion(), e = new T.Euler(), size = new T.Vector3(0.05, 0.003, 0.014), p = new T.Vector3(), P = V3.path;
    V3.t = (V3.t + adv) % tk.total;
    m3dvMove(adv);
    for (var i = 0; i < tk.n; i++) {
      var s = (i * tk.total / tk.n + V3.t) % tk.total, j = 0;
      while (j < tk.seg.length - 1 && s > tk.seg[j]) { s -= tk.seg[j]; j += 1; }
      var a = P[j], b = P[j + 1], f = Math.min(1, s / tk.seg[j]), ang = Math.atan2(b[1] - a[1], b[0] - a[0]);
      e.set(0, 0, ang); q.setFromEuler(e);
      [tk.z, -tk.z].forEach(function (z, k) {
        p.set(a[0] + (b[0] - a[0]) * f - Math.sin(ang) * 0.007, a[1] + (b[1] - a[1]) * f + Math.cos(ang) * 0.007, tk.zo + z);
        mx.compose(p, q, size); tk.mesh.setMatrixAt(i * 2 + k, mx);
      });
    }
    tk.mesh.instanceMatrix.needsUpdate = true;
  }
  // the colours of every part: the selected place in orange, the others a little faded towards
  // the background while something is selected (not where the colour is a status), the part under the pointer a little brighter
  function m3dColours() {
    if (!V3.root) { return; }
    // a set-up result "by limit": the main piece of a part has the colour of its status, all the
    // rest is neutral; else each kind of part has its own colour
    var lim = V3.status && V3.by === 'limit' && !(V3.ov && V3.ov.pale);
    function said(x) { return !x.keep && !x.entry && x.place && x.role === M.mill_places.place_kinds[x.place] ? pal.status[V3.status[x.place]] : null; }
    function own(x) { return !lim || x.keep || x.role === 'core' ? pal[x.role] : said(x) || pal.neutral; }
    var T = window.THREE, pal = m3dPal(), mx = new T.Matrix4(), bg = new T.Color(pal.bg), hi = V3.hi, hov = V3.hover, striped = [], pale = V3.ov && V3.ov.pale;
    V3.r.setClearColor(bg, 1);
    V3.mats.forEach(function (x) {
      var c = new T.Color(own(x)), on = x.place && (x.place === hi || (hi && V3.also.indexOf(x.place) >= 0));
      if (x.inst) { c.set(0xffffff); }
      else if (on) { c.lerp(new T.Color(pal.hi), x.role === 'core' ? 0.5 : 0.9); }
      else if (hi && !x.keep && !lim) { c.lerp(bg, x.role === 'strip' ? 0.05 : 0.14); }
      // under the arrows of the computed values the parts are pale
      if (pale && !on && !x.inst && x.role !== 'floor') { c.lerp(bg, x.role === 'strip' ? 0.1 : 0.5); }
      x.mat.color.copy(c);
      if (x.mat.userData.stripe) {            // "depends on the estimate": striped, as in the legend
        x.mat.userData.stripe.value = lim && !on && !x.inst && !x.keep && x.role !== 'core' && said(x) && V3.status[x.place] === 'depends' ? 1 : 0;
        x.mat.userData.stripeTo.value.set(m3dTok('--card'));
        if (x.mat.userData.stripe.value && striped.indexOf(x.place) < 0) { striped.push(x.place); }
      }
      if (x.place && x.place === hov && !on) { x.mat.emissive.copy(x.inst ? new T.Color(own(x)) : c); x.mat.emissiveIntensity = 0.35; }
      else if (on && !x.inst) { x.mat.emissive.set(pal.hi); x.mat.emissiveIntensity = 0.18; }
      // a status keeps its colour in the shade: it must be read at a glance
      else if (lim && !x.inst && said(x)) { x.mat.emissive.copy(c); x.mat.emissiveIntensity = 0.6 * (1 - Math.max(c.r, c.g, c.b)); }
      else { x.mat.emissive.set(0x000000); }
    });
    if (lim && V3.slot) { V3.slot.setAttribute('data-m3ds-striped', striped.sort().join(' ')); }
    (V3.nozMeshes || []).forEach(function (im) {
      V3.noz.forEach(function (n, i) {
        var c = new T.Color(V3.nozHi[n.index] ? pal.band : hi === 'sprays' ? pal.hi : own({role: 'spray', place: 'sprays'}));
        if (hi && hi !== 'sprays' && !V3.nozHi[n.index] && !lim) { c.lerp(bg, 0.14); }
        im.setColorAt(i, c);
        // a marked nozzle is drawn larger, so that it is seen from the first view
        var k = V3.nozHi[n.index] ? 2.2 : 1;
        im.setMatrixAt(i, mx.makeScale(k, k, k).setPosition(im.userData.at[0], im.userData.at[1], n.z));
      });
      im.instanceMatrix.needsUpdate = true;
      if (im.instanceColor) { im.instanceColor.needsUpdate = true; }
    });
    V3.line.color.set(pal.edge); V3.line.opacity = hi ? 0.28 : 0.4;
  }

  // ------------------------------------------------------------------ the camera
  // three fixed views; each is a direction and the parts it must hold, fitted to the room the
  // canvas has above its buttons
  var M3D_VIEWS = {whole: {label: 'Whole line', az: -0.42, el: 0.46}, stand: {label: 'The stand', az: -0.62, el: 0.24,
    parts: ['work_rolls', 'backup_rolls', 'stand', 'gap', 'sprays']}, above: {label: 'From above', az: 0, el: 1.5}};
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
  // the nearest camera looking from (az, el) that keeps every point inside the free room
  // (margins in pixels: left, right, top, bottom): {target, dist}
  function m3dFit(pts, az, el, mg) {
    var T = window.THREE, w = V3.sizeW, h = V3.sizeH, ty = Math.tan(V3.cam.fov * Math.PI / 360), tx = ty * w / h;
    var ce = Math.cos(el), se = Math.sin(el), sa = Math.sin(az), ca = Math.cos(az);
    var out = new T.Vector3(sa * ce, se, ca * ce), right = new T.Vector3(ca, 0, -sa), up = new T.Vector3(-se * sa, ce, -se * ca);
    var q = pts.map(function (p) { return [p.dot(right), p.dot(up), p.dot(out)]; });
    var x0 = (2 * mg[0] / w - 1) * tx, x1 = (1 - 2 * mg[1] / w) * tx, y0 = (2 * mg[3] / h - 1) * ty, y1 = (1 - 2 * mg[2] / h) * ty;
    var td = (Math.min.apply(null, q.map(function (p) { return p[2]; })) + Math.max.apply(null, q.map(function (p) { return p[2]; }))) / 2;
    function room(D) {
      var a0 = -1e9, a1 = 1e9, b0 = -1e9, b1 = 1e9, ok = true;
      q.forEach(function (p) {
        var z = D - (p[2] - td); if (z < 0.2) { ok = false; return; }
        a0 = Math.max(a0, p[0] - x1 * z); a1 = Math.min(a1, p[0] - x0 * z); b0 = Math.max(b0, p[1] - y1 * z); b1 = Math.min(b1, p[1] - y0 * z);
      });
      return {ok: ok && a0 <= a1 && b0 <= b1, a: (a0 + a1) / 2, b: (b0 + b1) / 2};
    }
    var lo = 0.3, hi = 200;
    for (var i = 0; i < 36; i++) { var m = (lo + hi) / 2; if (room(m).ok) { hi = m; } else { lo = m; } }
    var r = room(hi);
    return {dist: hi, target: new T.Vector3().addScaledVector(right, r.a).addScaledVector(up, r.b).addScaledVector(out, td)};
  }
  // a fixed view: at once, or with a short move (never under reduced motion)
  function m3dView(id, move) {
    // the buttons stand in a column at the right of a low, wide picture, else in a row under the parts
    var v = M3D_VIEWS[id] || M3DV_VIEWS[id], pts = V3.home.pts, tb = V3.slot && V3.slot.querySelector('.m3d-tools'), col = tb && tb.offsetWidth < 160;
    if (v.parts) { pts = []; v.parts.forEach(function (pl) { V3.corners[pl].forEach(function (c) { pts = pts.concat(c); }); }); }
    if (v.hold && V3.ov && V3.ov.hold) { pts = pts.concat(V3.ov.hold); }
    var lab = V3.bandAt && V3.bandAt.length && V3.bands ? 1 : 0;       // room for the band labels, and above an overlay
    // clear of the key of an overlay: beside it in a low, wide picture, else below it
    var kb = V3.ov && V3.slot && V3.slot.querySelector('.m3d-key'), low = V3.sizeW > 2.2 * V3.sizeH;
    var f = m3dFit(pts, v.az, v.el, [kb && low ? kb.offsetLeft + kb.offsetWidth + 8 : 14, 14 + (col ? tb.offsetWidth : 0) + (id === 'above' && lab ? 72 : 0), kb && !low ? kb.offsetTop + kb.offsetHeight + 8 : 12, tb && !col ? tb.offsetHeight + 14 : 10]);
    if (id === 'whole') { V3.home.dist = f.dist; }
    V3.touched = false; V3.view = id;
    if (V3.slot) { V3.slot.setAttribute('data-m3d-view', id); }
    m3dViewButtons();
    m3dMove(move && !m3dReduce() && !document.hidden && V3.target ? {az: v.az, el: v.el, dist: f.dist, target: f.target} : null);
    if (!V3.move) { V3.az = v.az; V3.el = v.el; V3.dist = f.dist; V3.target = f.target; }
  }
  function m3dMove(to) {
    V3.move = to ? {to: to, from: {az: V3.az, el: V3.el, dist: V3.dist, target: V3.target.clone()}, t0: performance.now()} : null;
    if (V3.slot) { V3.slot.setAttribute('data-m3d-moving', to ? 'yes' : 'no'); }
    if (!to) { return; }
    var a = V3.move.from.az; while (a - to.az > Math.PI) { a -= 2 * Math.PI; } while (to.az - a > Math.PI) { a += 2 * Math.PI; } V3.move.from.az = a;
    var mine = V3.move, step = function (now) {
      if (V3.move !== mine || !V3.r) { return; }
      var u = Math.min(1, Math.max(0, (now - mine.t0) / 420)), e = u * u * (3 - 2 * u), f = mine.from;
      V3.az = f.az + (to.az - f.az) * e; V3.el = f.el + (to.el - f.el) * e; V3.dist = f.dist + (to.dist - f.dist) * e;
      V3.target = f.target.clone().lerp(to.target, e);
      if (u >= 1) { V3.move = null; if (V3.slot) { V3.slot.setAttribute('data-m3d-moving', 'no'); } } else { requestAnimationFrame(step); }
      m3dDraw();
    };
    requestAnimationFrame(step);
  }
  // the person turned or zoomed the model: none of the fixed views any more
  function m3dFreeView() {
    V3.touched = true; V3.view = 'free'; m3dMove(null);
    if (V3.slot) { V3.slot.setAttribute('data-m3d-view', 'free'); }
    m3dViewButtons();
  }
  function m3dViewButtons() {
    if (V3.slot) { V3.slot.querySelectorAll('[data-m3d-view-go]').forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-m3d-view-go') === V3.view ? 'true' : 'false'); }); }
  }
  function m3dZoom(f) { m3dFreeView(); V3.dist = Math.max(V3.home.dist * 0.15, Math.min(V3.home.dist * 2.5, V3.dist * f)); }
  function m3dHome(move) { m3dView('whole', move); }
  function m3dResize() {
    if (!V3.r || !V3.canvas || !V3.canvas.parentNode) { return; }
    var box = V3.canvas.parentNode.getBoundingClientRect(), w = Math.max(50, Math.round(box.width)), h = Math.max(50, Math.round(box.height));
    if (V3.sizeW === w && V3.sizeH === h) { return; }
    V3.sizeW = w; V3.sizeH = h;
    V3.r.setSize(w, h, false);
    V3.canvas.style.width = '100%'; V3.canvas.style.height = '100%';
    V3.cam.aspect = w / h; V3.cam.updateProjectionMatrix();
    if (V3.root && V3.home && V3.target && !V3.touched) { m3dView(V3.view || 'whole', false); }
  }
  function m3dDraw() {
    if (!V3.r || !V3.root || !V3.target || !V3.canvas.parentNode) { return; }
    m3dCamera();
    V3.r.render(V3.scene, V3.cam);
    m3dLabels();
    // what one drawing costs, for the tests (the shadow is drawn once, with the model)
    var i = V3.r.info.render, cost = i.triangles + ' ' + i.calls;
    if (V3.slot && cost !== V3.cost) { V3.cost = cost; V3.slot.setAttribute('data-m3d-cost', cost); }
  }

  // ------------------------------------------------------------------ the labels
  // One label at a time: the part under the pointer, else the selected place. It is written
  // outside the part, inside the picture, clear of the buttons and the band labels and, where it
  // can be, of the other parts; a thin line leads to the part. Each band on the strip has its
  // distance from the strip edge. Laid out again only when the view or the content changed
  function m3dProj(p) { var v = p.clone().project(V3.cam); return {x: (v.x + 1) / 2 * V3.sizeW, y: (1 - v.y) / 2 * V3.sizeH, z: v.z}; }
  function m3dRects(place) {
    return (V3.corners[place] || []).map(function (cs) {
      var r = {x0: 1e9, y0: 1e9, x1: -1e9, y1: -1e9};
      cs.forEach(function (c) { var q = m3dProj(c); r.x0 = Math.min(r.x0, q.x); r.x1 = Math.max(r.x1, q.x); r.y0 = Math.min(r.y0, q.y); r.y1 = Math.max(r.y1, q.y); });
      return r;
    });
  }
  function m3dOver(a, b, pad) {
    var w = Math.min(a.x1, b.x1 + pad) - Math.max(a.x0, b.x0 - pad), h = Math.min(a.y1, b.y1 + pad) - Math.max(a.y0, b.y0 - pad);
    return w > 0 && h > 0 ? w * h : 0;
  }
  function m3dLabels() {
    var lay = V3.slot && V3.slot.querySelector('.m3d-labels');
    if (!lay || !V3.corners || !V3.target) { return; }
    var w = V3.sizeW, h = V3.sizeH, pl = V3.hover && m3dPlace(V3.hover) ? V3.hover : V3.hi;
    var pins = V3.mode === 'mill' ? M.mill_places.places.filter(function (p) { return m3dTypical(p.id); }).map(function (p) { return p.id; }) : [];
    // a set-up result: the parts that are not within their limits carry the mark of their status
    var stat = V3.status && V3.by === 'limit' && !(V3.ov && V3.ov.pale) ? Object.keys(V3.status).filter(function (p) { return V3.status[p] && ['within', 'state'].indexOf(V3.status[p]) < 0 && V3.anchors[p]; }) : [];
    var key = [w, h, pl, V3.hi, V3.mode, V3.name, pins.join(), stat.map(function (p) { return p + V3.status[p]; }).join(), V3.coils.unwind ? Math.round(V3.coils.unwind.R * 50) + '/' + Math.round(V3.coils.rewind.R * 50) : '', V3.bandKey, V3.ovKey, V3.tags.map(function (t) { return t.text; }).join(), V3.az.toFixed(4), V3.el.toFixed(4), V3.dist.toFixed(3), V3.target.x.toFixed(3), V3.target.y.toFixed(3), V3.target.z.toFixed(3)].join('|');
    if (lay.getAttribute('data-key') === key) { return; }
    lay.setAttribute('data-key', key);
    var html = '', lines = '', taken = [], tools = V3.slot.querySelector('.m3d-tools');
    if (tools) { taken.push({x0: tools.offsetLeft - 4, y0: tools.offsetTop - 4, x1: tools.offsetLeft + tools.offsetWidth + 4, y1: tools.offsetTop + tools.offsetHeight + 4}); }
    var kb = V3.ov && V3.slot.querySelector('.m3d-key');
    if (kb) { taken.push({x0: 0, y0: 0, x1: kb.offsetLeft + kb.offsetWidth + 4, y1: kb.offsetTop + kb.offsetHeight + 4}); }
    function lead(x, y, r, cls) {
      var tx = Math.max(r.x0, Math.min(r.x1, x)), ty = Math.max(r.y0, Math.min(r.y1, y));
      lines += '<line class="' + cls + '" x1="' + tx.toFixed(1) + '" y1="' + ty.toFixed(1) + '" x2="' + x.toFixed(1) + '" y2="' + y.toFixed(1) + '"/><circle class="' + cls + '" cx="' + x.toFixed(1) + '" cy="' + y.toFixed(1) + '" r="2.5"/>';
    }
    // the bands: in a row above the strip after the gap, or beside the coil when seen from above
    var bs = V3.bands && !(V3.ov && (V3.ov.kind === 'heat' || V3.ov.vals)) ? V3.bandAt.slice(0, 12) : [], d = V3.dims, T = window.THREE;
    if (bs.length) {
      var flat = V3.el > 1.1, st = flat ? {x: V3.run.xR, y: V3.run.yR + d.Rr} : {x: d.Sx, y: 0.01};
      var ed = [-d.W / 2, d.W / 2].map(function (z) { return m3dProj(new T.Vector3(st.x, st.y, d.zo + z)); });
      V3.slot.setAttribute('data-m3d-strip-edges', ed.map(function (q) { return q.x.toFixed(1) + ',' + q.y.toFixed(1); }).join(' '));
      var pts = bs.map(function (b) { var q = m3dProj(new T.Vector3(st.x, st.y, b.z)); return {b: b, x: q.x, y: q.y, z: q.z}; });
      pts = pts.filter(function (q) { return q.z < 1 && q.x > 0 && q.x < w && q.y > 0 && q.y < h; });
      var lh = 20, lw = function (q) { return 12 + 7.4 * (q.b.mm.toLocaleString('en-GB') + ' mm').length; }, last = -1e9;
      if (flat) {
        var cx = Math.max.apply(null, m3dRects('ironing').concat(m3dRects('rewind')).map(function (r) { return r.x1; }));
        pts.sort(function (a, b) { return a.y - b.y; }).forEach(function (q) { var y = Math.max(q.y, last + lh + 3); last = y; var x = Math.min(cx + 12, w - lw(q) - 4); q.r = {x0: x, y0: y - lh / 2, x1: x + lw(q), y1: y + lh / 2}; });
      } else {
        var top = Math.min.apply(null, m3dRects('rewind').slice(0, 1).concat(m3dRects('gauge').slice(0, 1)).map(function (r) { return r.y0; }).concat(ed.map(function (q) { return q.y; })));
        var yl = Math.max(4 + lh, top - 14);
        pts.sort(function (a, b) { return a.x - b.x; }).forEach(function (q) { var x = Math.max(q.x - lw(q) / 2, last + 5); last = x + lw(q); q.r = {x0: x, y0: yl - lh, x1: x + lw(q), y1: yl}; });
        var over = last - (w - 4); if (over > 0) { pts.forEach(function (q) { q.r.x0 -= over; q.r.x1 -= over; }); }
      }
      pts.forEach(function (q) {
        lead(q.x, q.y, q.r, 'b'); taken.push(q.r);
        html += '<span class="m3d-band" data-mm="' + q.b.mm + '" data-x="' + q.x.toFixed(1) + '" data-y="' + q.y.toFixed(1) + '" style="left:' + q.r.x0.toFixed(1) + 'px;top:' + q.r.y0.toFixed(1) + 'px;width:' + lw(q).toFixed(1) + 'px">' + esc(q.b.mm.toLocaleString('en-GB')) + ' mm</span>';
      });
    }
    if (V3.ov && V3.ov.vals) { html += m3dvalPlates(taken, lead); }
    m3dvTags().forEach(function (q) {
      var tw = 14 + 7.2 * q.text.length, r = {x0: Math.max(4, Math.min(w - tw - 4, q.x - tw / 2)), y0: Math.max(4, Math.min(h - 24, q.y + q.dy - 10))};
      r.x1 = r.x0 + tw; r.y1 = r.y0 + 20;
      for (var n = 0; n < 8 && taken.some(function (o) { return m3dOver(r, o, 2) > 0; }); n++) { r.y0 += q.dy < 0 ? -22 : 22; r.y1 = r.y0 + 20; if (r.y0 < 4) { r.y0 = 4; r.y1 = 24; r.x0 += tw / 2; r.x1 += tw / 2; } }
      lead(q.x, q.y, r, 'b'); taken.push(r);
      html += '<span class="m3d-band m3dv-tag" style="left:' + r.x0.toFixed(1) + 'px;top:' + r.y0.toFixed(1) + 'px;width:' + tw.toFixed(1) + 'px">' + esc(q.text) + '</span>';
    });
    pins.forEach(function (p) {
      var q = V3.anchors[p] && m3dProj(V3.anchors[p]);
      if (p !== V3.hi && q && q.z < 1 && q.x > 0 && q.x < w && q.y > 0 && q.y < h) { html += '<span class="m3d-pin" style="left:' + Math.round(q.x) + 'px;top:' + Math.round(q.y) + 'px">!</span>'; }
    });
    stat.forEach(function (p) {
      var q = m3dProj(V3.anchors[p]);
      if (p !== pl && q.z < 1 && q.x > 0 && q.x < w && q.y > 0 && q.y < h) {
        html += '<span class="m3d-stat" data-for="' + p + '" data-kind="' + V3.status[p] + '" style="left:' + Math.round(q.x) + 'px;top:' + Math.round(q.y) + 'px">' + m3dsMark(V3.status[p]) + '</span>';
      }
    });
    var P = pl && m3dPlace(pl), a = P && V3.anchors[pl] && m3dProj(V3.anchors[pl]);
    if (a && a.z < 1 && a.x > 0 && a.x < w && a.y > 0 && a.y < h) {
      html += '<span class="m3d-lab' + (pl === V3.hi ? ' on' : '') + '" data-for="' + pl + '">' + esc(P.label) + (pl === V3.hi && V3.name ? '<small>' + esc(V3.name) + '</small>' : V3.subs[pl] ? '<small>' + m3dsMark(V3.status[pl]) + ' ' + esc(V3.subs[pl]) + '</small>' : '') + '</span>';
    }
    lay.innerHTML = '<svg width="' + w + '" height="' + h + '" aria-hidden="true">' + lines + '</svg>' + html;
    var lab = lay.querySelector('.m3d-lab');
    if (!lab) { return; }
    var bw = lab.offsetWidth, bh = lab.offsetHeight, own = m3dRects(pl), rest = [], best = null, was = V3.labAt && V3.labAt.pl === pl ? V3.labAt : null;
    Object.keys(V3.corners).forEach(function (k) { if (k !== pl) { rest = rest.concat(m3dRects(k)); } });
    for (var y = 6; y <= h - bh - 6; y += 14) {
      for (var x = 6; x <= w - bw - 6; x += 18) {
        var r = {x0: x, y0: y, x1: x + bw, y1: y + bh}, c = 0;
        own.forEach(function (o) { c += m3dOver(r, o, 8) > 0 ? 4000 + m3dOver(r, o, 8) : 0; });
        taken.forEach(function (o) { c += m3dOver(r, o, 4) > 0 ? 9000 : 0; });
        rest.forEach(function (o) { c += Math.min(140, m3dOver(r, o, 0) * 0.04); });
        c += Math.hypot(Math.max(x - a.x, 0, a.x - x - bw), Math.max(y - a.y, 0, a.y - y - bh));
        if (was) { c += Math.min(40, 0.2 * Math.hypot(was.x - x, was.y - y)); }
        if (!best || c < best.c) { best = {c: c, x: x, y: y, r: r}; }
      }
    }
    if (!best) { lab.remove(); return; }
    V3.labAt = {pl: pl, x: best.x, y: best.y};
    lab.style.left = best.x + 'px'; lab.style.top = best.y + 'px';
    lines = ''; lead(a.x, a.y, best.r, pl === V3.hi ? 'on' : '');
    lay.querySelector('svg').insertAdjacentHTML('beforeend', lines);
    lab.setAttribute('data-part', own.map(function (o) { return [o.x0, o.y0, o.x1, o.y1].map(Math.round).join(','); }).join(' '));
  }
  // the animation of a result (rolls, coils and strip moving); none under reduced motion
  function m3dLoop() {
    if (V3.raf || !V3.playing) { return; }
    V3.last = performance.now();
    var step = function (now) {
      V3.raf = 0;
      if (!V3.playing || !V3.r || !V3.canvas.parentNode || (!V3.visible && V3.mode !== 'setup') || document.hidden) { return; }
      var real = Math.max(0, now - V3.last) / 1000, dt = Math.min(0.05, real); V3.last = now;
      // metres of the drawing a second: gentle and even for a cause, in step with the strip of a
      // coil played (which goes on out of view: its chart may be what is looked at)
      var v = V3.mode === 'setup' ? m3dsStep(Math.min(0.5, real)) : 0.5;
      V3.spin.forEach(function (s) { s.obj.rotation.z += s.w * dt * v; });
      m3dTicks(dt * v);
      if (!V3.move && V3.visible) { m3dDraw(); }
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
    // folded away (steps 1 and 2 above the questions): nothing is built or drawn until it is opened
    if (!view.getClientRects().length) { slot.setAttribute('data-m3d-state', 'shut'); m3dStop(); return; }
    if (V3.canvas.parentNode !== view) { view.appendChild(V3.canvas); V3.sizeW = 0; }
    if (V3.ro) { V3.ro.disconnect(); V3.ro.observe(view); if (slot.closest('.m3dcard')) { V3.ro.observe(slot.closest('.m3dcard')); } }
    if (V3.io) { V3.io.disconnect(); V3.io.observe(view); }
    var ask = m3dInput(mode), wait = mode === 'run', sum = ask || wait ? null : S.summary, own = wait ? V3.wait && V3.wait.answers : S.runAnswers;
    var get = !ask ? function (id) { var v = own && own.values ? own.values[id] : null; return v === undefined ? null : v; } : val;
    var d = m3dDims(get, sum ? sum.strip_view : null);
    if (mode === 'setup') { m3dsDims(d, sum); }
    var key = (ask ? 'ask' : mode) + '|' + JSON.stringify(d) + (sum ? '|' + (S.run && S.run.id) : '');
    var fresh = key !== V3.key;
    if (fresh) { V3.dims = d; m3dBuild(d); V3.key = key; }
    var newMode = mode !== V3.mode, kept = ask && m3dInput(V3.mode) && V3.touched;      // a model the person turned stays turned from step to step
    if (newMode) { V3.sel = null; V3.from = null; V3.selAlso = []; V3.entries = []; V3.hover = null; }
    V3.mode = mode;
    slot.setAttribute('data-m3d-idle', ['entry', 'exit'].map(function (s) { return s + ':' + d.idle[s].map(function (o) { return Math.round(o.mm); }).join('+'); }).join(' '));
    slot.setAttribute('data-m3d-lies', V3.run.lies);
    m3dResize();
    if (mode === 'result' || wait) {
      if (wait) { m3dShow(slot, m3dwData()); } else { m3dShow(slot, m3dShowCause(sum)); }
      if (V3.playState === undefined) { V3.playState = !m3dReduce(); }
      V3.playing = V3.playState;
    } else if (mode === 'setup') {
      m3dsMounted(slot);
    } else if (mode !== 'mill') {
      V3.playing = false; m3dqMounted(slot);
    } else {
      m3dShow(slot, {place: V3.sel});
      V3.playing = false;
      V3.entries = V3.sel ? m3dEntries(V3.sel) : [];
      m3dMarkForm(); m3dPaintSide();          // the marks need the form drawn: painted now
    }
    // a new model or another page starts from the whole line; a view the person chose or turned
    // stays when only the selection changes
    if (!V3.target || ((fresh || newMode) && !kept)) { m3dHome(); }
    slot.setAttribute('data-m3d-builds', V3.builds); slot.setAttribute('data-m3d-scenes', V3.made);
    slot.setAttribute('data-m3d-view', V3.view); slot.setAttribute('data-m3d-moving', V3.move ? 'yes' : 'no');
    m3dViewButtons(); V3.cost = null;
    slot.setAttribute('data-m3d-state', 'ready');
    var msg = slot.querySelector('.m3d-msg'); if (msg) { msg.hidden = true; }
    m3dPlayButton();
    m3dPin(); m3dStick(); m3dResize(); m3dColours(); m3dDraw();
    if (V3.playing) { m3dLoop(); } else { m3dStop(); }
  }
  if (window.MutationObserver) {
    new MutationObserver(function () { if (V3.on) { m3dMount(); } }).observe(app, {childList: true});
  }
  document.addEventListener('visibilitychange', function () { if (V3.on && V3.slot && !document.hidden && V3.playing) { m3dLoop(); } });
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
    if (pl) { m3dPutTags(pl, m3dPlaceButtons()); }
    m3dLabels();
  }

  // the tags drawn again; the one with the focus keeps it
  function m3dPutTags(box, h) {
    if (box.innerHTML === h) { return; }
    var f = document.activeElement, keep = f && box.contains(f) ? f.getAttribute('data-m3d-place') : null;
    box.innerHTML = h;
    var b = keep && box.querySelector('[data-m3d-place="' + keep + '"]'); if (b) { b.focus({preventScroll: true}); }
  }

  // ------------------------------------------------------------------ choosing a place (steps 1 to 3)
  // From the view (a tag, or the part in the picture): the place's questions are opened and marked, and
  // the form goes to the first of them; the focus stays on the tag. From the form (the question with the
  // focus): the place is lit, its tag marked and the panel shows it; the form is left alone.
  function m3dMarkForm() {
    app.querySelectorAll('.m3d-here').forEach(function (n) { n.classList.remove('m3d-here'); });
    V3.entries.forEach(function (e) { e.node.classList.add('m3d-here'); });
  }
  function m3dOpen(node) {
    var d = node;
    while (d) { if (d.tagName === 'DETAILS' && !d.open) { d.open = true; } d = d.parentElement ? d.parentElement.closest('details') : null; }
  }
  function m3dSelect(place, toggle) {
    if (/^val:/.test(place)) { m3dvalPick(place.slice(4)); return; }
    if (V3.mode === 'setup') { m3dsSelect(place, toggle); return; }
    if (!m3dInput(V3.mode)) { V3.hover = place; m3dColours(); m3dDraw(); return; }
    // the same tag again clears it; a place lit by a question is chosen, not cleared
    m3dSet(toggle && V3.sel === place && V3.from === 'view' ? null : place, 'view', []);
  }
  function m3dSet(place, from, also) {
    var mill = V3.mode === 'mill', view = from === 'view';
    clearTimeout(m3dAskT);
    V3.sel = place; V3.selAlso = also || []; V3.from = place ? from : null;
    V3.entries = !place ? [] : mill ? m3dEntries(place) : view ? m3dqEntries(place) : [];
    if (view) { V3.over = null; V3.entries.forEach(function (e) { m3dOpen(e.node); }); }
    m3dMarkForm();
    if (mill) {
      V3.hi = V3.sel;
      if (V3.slot) { V3.slot.setAttribute('data-m3d-place', V3.sel || ''); }
      m3dPaintSide(); m3dColours(); m3dDraw();
    } else { m3dqPaint(); m3dqLight(); }
    var side = V3.slot && V3.slot.querySelector('#m3d-side'); if (side) { side.scrollTop = 0; }
    if (!place) { V3.bring = null; return; }
    var p = m3dPlace(place), n = V3.entries.length;
    if (!view) { announceSoon('On the mill: ' + p.label + '.'); return; }
    var went = n > 0 && m3dBring(V3.entries[0].first);
    announce(p.label + ': ' + (!n ? 'no questions shown on this way in.' : (mill ? n + ' group' + (n === 1 ? '' : 's') + ' of questions opened in the form.' : n + ' question' + (n === 1 ? '' : 's') + ' in the form.') +
      (went ? ' The form is at: ' + V3.entries[0].title + m3dFirstWord(V3.entries[0]) : '')));
  }
  // a question inside a group is named after it
  function m3dFirstWord(e) { var id = e.first !== e.node && e.first.getAttribute('data-q'); return id && Q[id] ? ', ' + qWord(Q[id]) : ''; }
  // the room of the form beside or below the view, between the view and the run bar; null where the view
  // does not stay in sight while the page scrolls (a low or narrow window): the form is then not moved,
  // and the links of the panel lead to the questions
  function m3dRoom() {
    var s = V3.slot, form = s && s.parentNode.querySelector('.m3dform'), bar = app.querySelector('.runbar');
    if (!form || getComputedStyle(s).position !== 'sticky') { return null; }
    var a = s.getBoundingClientRect(), beside = a.left >= form.getBoundingClientRect().right - 1;
    var top = beside ? 0 : s.offsetHeight - m3dAway(), bottom = window.innerHeight - (bar ? bar.offsetHeight : 0);
    return bottom - top > 150 ? {top: top, bottom: bottom} : null;
  }
  function m3dFar(node, room) {
    var r = node.getBoundingClientRect(), free = room.bottom - room.top;
    return r.top - room.top - Math.max(12, Math.min(free * 0.25, (free - r.height) / 2));
  }
  // the form goes to a question: smoothly, or at once under reduced motion; what is in sight stays
  function m3dBring(node) {
    var room = m3dRoom(); if (!room) { return false; }
    var r = node.getBoundingClientRect(), mine = V3.bring = {node: node};
    if (r.top < room.top + 4 || r.bottom > room.bottom - 4) {
      window.scrollBy({top: m3dFar(node, room), behavior: m3dReduce() ? 'auto' : 'smooth'});
      // what opens or is drawn on the way can move what follows: once the page has come to rest the
      // place is put right, unless the person scrolled, typed or clicked meanwhile
      var at = null, left = 25;
      var rest = function () {
        var now = V3.bring === mine && app.contains(node) && m3dRoom(); if (!now) { return; }
        var y = window.scrollY; left -= 1;
        if (y !== at && left > 0) { at = y; setTimeout(rest, 100); return; }
        var off = m3dFar(node, now); if (Math.abs(off) > 2) { window.scrollBy({top: off, behavior: 'auto'}); }
      };
      setTimeout(rest, 500);
    }
    m3dFlash(node);
    return true;
  }
  ['wheel', 'touchmove', 'keydown', 'pointerdown'].forEach(function (n) { document.addEventListener(n, function () { V3.bring = null; }, {capture: true, passive: true}); });
  function m3dFlash(node) {
    node.classList.remove('flash'); void node.offsetWidth; node.classList.add('flash');
    setTimeout(function () { node.classList.remove('flash'); }, 1700);
  }
  // where the view stays above the form (step 3: without its part colours, which scroll away): the
  // height it takes there; a question reached with Tab is scrolled clear of it
  function m3dAway() { var lg = V3.mode === 'mill' && V3.slot.querySelector('.m3d-legend'); return lg ? Math.round(lg.getBoundingClientRect().height) + 4 : 0; }
  function m3dStick() {
    var s = V3.slot, c = s && s.parentNode;
    if (!c || !c.classList.contains('m3dcols')) { return; }
    var up = m3dAway(), h = (s.offsetHeight - up + 10) + 'px';
    if (c.style.getPropertyValue('--m3stick') !== h) { c.style.setProperty('--m3stick', h); }
    if (c.style.getPropertyValue('--m3top') !== up + 'px') { c.style.setProperty('--m3top', up + 'px'); }
  }
  function m3dGo(i) {
    var e = V3.entries[i];
    if (!e) { return; }
    m3dOpen(e.first);
    var target = e.first;
    target.scrollIntoView({block: 'center'});
    m3dFlash(target);
    var f = target.tagName === 'DETAILS' ? target.querySelector('summary') : target.querySelector('input,select,button');
    // the place chosen stays chosen: its list is being gone through
    if (f) { V3.going = true; f.focus({preventScroll: true}); V3.going = false; }
  }

  // ------------------------------------------------------------------ the question with the focus shows its part
  // the place of a question of step 3: its own, or its group's
  function m3dPlaceOfQ(q) {
    var mp = M.mill_places, id = q.getAttribute('data-q'), det;
    if (mp.questions[id]) { return mp.questions[id]; }
    for (det = q.closest('details'); det; det = det.parentElement.closest('details')) {
      var g = det.getAttribute('data-group') || (det.getAttribute('data-more') || '').replace(/^fold_/, '');
      if (mp.groups[g]) { return mp.groups[g]; }
    }
    return mp.off.id;
  }
  // the place of what has the focus: a question, a control of a group, or the title of a fold (the
  // place most of its questions have; none for a fold of folds). null: nothing to show
  function m3dPlaceAt(n) {
    var mp = M.mill_places, q = n.closest('.q'), det = n.closest('details'), g;
    if (q) { return q.hasAttribute('data-q') ? m3dPlaceOfQ(q) : mp.off.id; }
    if (!det) { return null; }
    g = mp.groups[det.getAttribute('data-group') || (det.getAttribute('data-more') || '').replace(/^fold_/, '')];
    return g || (det.querySelector('details[data-group]') ? null : m3dMost(det, m3dPlaceOfQ));
  }
  function m3dMost(det, of) {
    var by = {}, best = null;
    det.querySelectorAll('.q[data-q]').forEach(function (q) { var p = of(q); by[p] = (by[p] || 0) + 1; if (!best || by[p] > by[best]) { best = p; } });
    return best;
  }
  var m3dAskT = null;
  function m3dAsked(e) {
    var n = e.target, live = V3.on && V3.slot && m3dInput(V3.mode) && !V3.going && n.closest;
    if (!live || !n.closest('.m3dform') || !app.contains(n)) { return; }
    var mode = V3.mode, got = mode === 'mill' ? {at: [m3dPlaceAt(n)]} : m3dqAt1(n), at = got && got.at;
    if (!at || !at[0]) { return; }
    clearTimeout(m3dAskT);
    // a group also asked under the place chosen: going through its list does not change the place
    if (V3.sel && (at.indexOf(V3.sel) >= 0 || V3.entries.some(function (x) { return x.also && x.node.contains(n); }))) {
      if (mode !== 'mill') { m3dAskT = setTimeout(m3dqLight, 160); }
      return;
    }
    // tabbing through the form quickly changes the picture once, where it stops
    m3dAskT = setTimeout(function () { if (V3.on && V3.mode === mode && V3.slot && app.contains(V3.slot)) { m3dSet(at[0], 'form', at.slice(1)); } }, 160);
  }
  document.addEventListener('focusin', m3dAsked, true);
  document.addEventListener('click', m3dAsked, true);
  document.addEventListener('click', function (e) {
    var t = e.target.closest && e.target.closest('button[data-m3d-place],button[data-m3d-go],button[data-m3d-act],button[data-m3d-view-go]');
    if (!t || !V3.on) { return; }
    if (t.hasAttribute('data-m3d-place')) { m3dSelect(t.getAttribute('data-m3d-place'), true); return; }
    if (t.hasAttribute('data-m3d-go')) { m3dGo(Number(t.getAttribute('data-m3d-go'))); return; }
    var a = t.getAttribute('data-m3d-act');
    if (!V3.r) { return; }
    if (t.hasAttribute('data-m3d-view-go')) { m3dView(t.getAttribute('data-m3d-view-go'), true); }
    else if (a === 'in') { m3dZoom(0.8); }
    else if (a === 'out') { m3dZoom(1.25); }
    else if (a === 'reset') { m3dHome(true); }
    else if (a === 'play' && V3.mode === 'setup') { m3dsPlay(!V3.playing); }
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
      if (o.userData.val) { return 'val:' + o.userData.val; }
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
        m3dFreeView(); V3.az -= dx * 0.008; V3.el = Math.max(-0.1, Math.min(1.5, V3.el + dy * 0.006));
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
    // the wheel zooms only once the model was clicked (it has the focus): a page scrolled with the
    // pointer over the model goes on scrolling
    cv.addEventListener('wheel', function (e) {
      if (document.activeElement !== cv && !e.ctrlKey) { return; }
      e.preventDefault(); m3dZoom(e.deltaY > 0 ? 1.12 : 0.89); m3dDraw();
    }, {passive: false});
    cv.addEventListener('keydown', function (e) {
      var k = e.key, done = true;
      function turn(az, el) { m3dFreeView(); V3.az += az; V3.el = Math.max(-0.1, Math.min(1.5, V3.el + el)); }
      if (k === 'ArrowLeft') { turn(0.12, 0); } else if (k === 'ArrowRight') { turn(-0.12, 0); }
      else if (k === 'ArrowUp') { turn(0, 0.08); } else if (k === 'ArrowDown') { turn(0, -0.08); }
      else if (k === '+' || k === '=') { m3dZoom(0.85); } else if (k === '-' || k === '_') { m3dZoom(1.18); }
      else if (k === '0' || k === 'Home') { m3dHome(true); } else { done = false; }
      if (done) { e.preventDefault(); e.stopPropagation(); m3dDraw(); }
    });
  }
