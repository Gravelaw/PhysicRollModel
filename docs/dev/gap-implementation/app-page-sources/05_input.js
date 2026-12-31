  // ------------------------------------------------------------------ front screen
  // SPEC24 package 10: "What do you want to solve?", one card per way in (band_plain.WAYS_IN)
  // issue 99: "Find causes" shows the kinds of fault of step 1's kind question, each a button that
  // starts there with that kind chosen; "Check a set-up" what a check covers (band_plain.SETUP_COVERS)
  var WAY_ART = {
    causes: '<svg viewBox="0 0 160 80" aria-hidden="true"><rect x="6" y="4" width="98" height="72" fill="var(--strip)" stroke="var(--strip-edge)"/>' +
      '<rect x="26" y="4" width="6" height="72" fill="var(--ink)"/><rect x="62" y="4" width="5" height="72" fill="var(--ink)" opacity=".7"/>' +
      '<circle cx="126" cy="34" r="16" fill="none" stroke="var(--ink)" stroke-width="3"/><path d="M137 46l14 14" stroke="var(--ink)" stroke-width="5" stroke-linecap="round"/></svg>',
    setup: '<svg viewBox="0 0 160 80" aria-hidden="true">' + [0, 1, 2, 3].map(function (i) {
      var x = 8 + i * 38, w = 30 - i * 5;
      return '<rect x="' + x + '" y="' + (22 + i * 3) + '" width="' + w + '" height="' + (36 - i * 6) + '" rx="2" fill="var(--strip)" stroke="var(--strip-edge)"/>' +
        '<rect x="' + (x + 2) + '" y="66" width="' + (w - 4) + '" height="6" fill="var(--line)"/><rect x="' + (x + 2) + '" y="66" width="' + Math.round((w - 4) * [0.8, 0.55, 0.65, 0.3][i]) + '" height="6" fill="var(--ink)"/>';
    }).join('') + '<path d="M38 40h8M76 41h8M114 42h8" stroke="var(--ink)" stroke-width="2"/></svg>'
  };
  function renderFront() {
    S.view = 'front';
    setTopbar();
    var keep = S.wayIn ? '<p class="small soft">Your answers are kept: choose a card to go on.</p>' : '';
    app.innerHTML = '<div class="wrap front"><p class="front-lead">' + esc(M.engine.app.sentence) + '</p><h2 class="front-q">What do you want to solve?</h2>' + keep + '<div class="ways">' +
      M.ways_in.map(function (w) {
        var on = S.wayIn === w.id;
        return '<section class="way" data-way-card="' + esc(w.id) + '" aria-labelledby="way-t-' + esc(w.id) + '"' + (on ? ' aria-current="true"' : '') + '><div class="wayhead"><div><h3 class="t" id="way-t-' + esc(w.id) + '">' + esc(w.title) + '</h3>' +
          '<p class="s">' + esc(w.sentence) + '</p></div>' + (WAY_ART[w.id] || '') + '</div>' + (w.kinds_question ? frontKinds(Q[w.kinds_question], on) : '') +
          (w.covers.length ? '<p class="wayh" id="way-c-' + esc(w.id) + '">What it covers</p><ul class="waycovers" aria-labelledby="way-c-' + esc(w.id) + '">' + w.covers.map(function (c) { return '<li>' + esc(c) + '</li>'; }).join('') + '</ul>' : '') +
          '<p class="waygo"><button type="button" class="btn primary" data-way="' + esc(w.id) + '" aria-describedby="way-t-' + esc(w.id) + '">' + esc(w.button) + '</button>' +
          (w.kinds_question ? '<span class="small soft">Not sure of the kind? Start here and choose it in step 1.</span>' : '') + '</p></section>';
      }).join('') + '</div>' + frontExamples() + '</div>';
    renderDrawer();
    histSet({screen: 'front'}); schedulePersist();
    // the question takes the focus when the person came from another screen; on a fresh page the
    // focus stays at the page's start, so the first Tab reaches the skip link (SPEC28 5.4)
    var q = app.querySelector('.front-q'), here = document.activeElement && document.activeElement !== document.body;
    if (q) { q.setAttribute('tabindex', '-1'); if (here) { q.focus({preventScroll: true}); } }
    window.scrollTo(0, 0);
  }
  // the groups, order and words of the kind question itself; what stands in brackets goes on a
  // second, quieter line of the button
  // issue 101: the plant's own words for a kind ("line mark", "off-gauge") join that hint
  function kindHint(q, v) {
    var lab = q.choices.filter(function (c) { return c.value === v; })[0].label, cut = lab.indexOf(' ('), also = (q.choice_also || {})[v];
    var hint = [cut < 0 ? '' : lab.slice(cut + 2, -1), also || ''].filter(Boolean).join(', ');
    return {name: cut < 0 ? lab : lab.slice(0, cut), hint: hint ? '(' + hint + ')' : ''};
  }
  function frontKinds(q, on) {
    var k = val(q.id) || 'bands', given = on && S.touched[q.id];
    return '<div class="waykinds">' + q.choice_groups.map(function (g, i) {
      return '<h4 class="wayh" id="way-g-' + i + '">' + esc(g.title) + '</h4><div class="wayrow" role="group" aria-labelledby="way-g-' + i + '">' + g.values.map(function (v) {
        var w = kindHint(q, v);
        return '<button type="button" class="btn waykind" data-way-kind="' + esc(v) + '"' + (given && v === k ? ' aria-current="true"' : '') + '><span><span class="wk">' + esc(w.name) + '</span>' +
          (w.hint ? ' <span class="wkh">' + esc(w.hint) + '</span>' : '') + '</span></button>';
      }).join('') + '</div>';
    }).join('') + '</div>';
  }
  // interface review package 3 (finding 5): one line of links under the two cards, each opening
  // a worked example on its own way in (no third card)
  function frontExamples() {
    var ex = M.front_examples || [];
    if (!ex.length) { return ''; }
    // package 6 fix: each link carries its own separator (a "·" before it, drawn by the style
    // sheet); the separator of a link that starts a line falls in the clipped margin of the list,
    // so no line starts or ends with a dot however the line wraps
    return '<p class="front-ex"><span class="soft exlead">' + esc(M.front_examples_lead) + '</span> <span class="exlist"><span class="exrow">' + ex.map(function (x) {
      return '<span class="exitem"><button type="button" class="btn link exlink" data-example="' + esc(x.id) + '">' + esc(x.words) + '</button></span>';
    }).join('') + '</span></span></p>';
  }
  // the presets a way in offers: the typical mills on both, the worked examples of its own way,
  // and whatever starting point is chosen now (never dropped silently)
  function presetsOfWay() {
    return M.presets.concat(S.presetsExtra).filter(function (x) {
      return !x.way_in || x.way_in === way() || x.id === S.presetId;
    });
  }

  // ------------------------------------------------------------------ input view
  var STEP_SHORT = {see: 'See', rolling: 'Rolling', mill: 'Mill'};
  var FAULT_SHORT = {holes: 'holes', edge: 'edge faults', coil: 'a badly wound coil',      // issue 95 (ranks 2, 6 and 8)
    thickness: 'thickness that varies', scratch: 'scratches or rub marks', spots: 'spots, dirt or stains', wrinkle: 'wrinkles or creases',
    matt_side: 'the matt side of doubled foil', after_anneal: 'faults after annealing',
    stuck_laps: 'laps that stick before annealing'};
  // The strip seen from above runs up the page, as in the strip drawing below the cards: the same
  // "rolling direction" arrow (up) stands beside the strip in both direction cards, so the two
  // pictures differ only in the marks: lengthwise bars parallel to it, transverse lines across it.
  var PICK_DIR = '<g class="rolldir"><path d="M86 72V10M81 16l5-6 5 6"/>' +
    '<text x="91" y="38" font-size="14">rolling</text><text x="91" y="54" font-size="14">direction</text></g>';
  var PICK_STRIP = '<rect x="6" y="4" width="68" height="72" fill="var(--strip)" stroke="var(--strip-edge)"/>';
  var PICK_ART = {
    longitudinal: '<svg viewBox="0 0 160 80" aria-hidden="true">' + PICK_STRIP +
      '<rect x="18" y="4" width="6" height="72" fill="var(--ink)"/><rect x="42" y="4" width="6" height="72" fill="var(--ink)"/>' +
      '<rect x="58" y="4" width="4" height="72" fill="var(--ink)" opacity=".7"/>' + PICK_DIR + '</svg>',
    transverse: '<svg viewBox="0 0 160 80" aria-hidden="true">' + PICK_STRIP +
      [10, 22, 34, 46, 58, 70].map(function (y) { return '<rect x="6" y="' + (y - 1.5) + '" width="68" height="3" fill="var(--ink)"/>'; }).join('') +
      PICK_DIR + '</svg>',
    unsure: '<svg viewBox="0 0 160 80" aria-hidden="true"><rect x="6" y="10" width="148" height="60" fill="var(--strip)" stroke="var(--strip-edge)"/>' +
      '<text x="80" y="52" font-size="34" text-anchor="middle" class="softtext">?</text></svg>'
  };

  function pickCard(value, title, text, art) {
    var cur = val('orientation');
    var checked = value === 'unsure' ? (cur === null && S.touched.orientation) : cur === value;
    return '<label class="pick"><input type="radio" name="f-orientation" data-chip="orientation" data-v="' +
      esc(JSON.stringify(value === 'unsure' ? null : value)) + '"' + (checked ? ' checked' : '') + '>' + art +
      '<span class="t">' + esc(title) + '</span><span class="small soft">' + esc(text) + '</span></label>';
  }

  function groupBy(list) {
    var out = [], idx = {};
    list.forEach(function (q) {
      if (!(q.group in idx)) { idx[q.group] = out.length; out.push({group: q.group, qs: []}); }
      out[idx[q.group]].qs.push(q);
    });
    return out;
  }

  // issue 95 (ranks 2, 6 and 8): "What kind of fault is it?", ten answers under three small headings at
  // the top of step 1, one question (nothing chosen is bands, the band questions as before)
  function kindLine() {
    var q = Q.fault_kind, k = faultKind();
    return '<div class="q kindq" data-q="fault_kind" id="f-q-fault_kind"><span class="w" id="f-w-fault_kind">' + esc(q.wording) + '</span>' +
      '<fieldset class="chips"><legend class="sr">' + esc(q.wording) + '</legend>' + q.choice_groups.map(function (g) {
        return '<div class="kindgroup"><p class="kindhead" id="f-kg-' + esc(g.values[0]) + '">' + esc(g.title) + '</p><div class="kindrow" role="group" aria-labelledby="f-kg-' + esc(g.values[0]) + '">' + g.values.map(function (v) {                       // in the group's own order
        var c = q.choices.filter(function (x) { return x.value === v; })[0], i = q.choices.indexOf(c);
        var also = (q.choice_also || {})[c.value];                 // issue 101: the plant's words, on hover
        return '<label class="chip"' + (also ? ' title="' + esc(also.charAt(0).toUpperCase() + also.slice(1)) + '"' : '') + '><input type="radio" name="f-fault_kind" id="f-fault_kind-' + i + '" data-chip="fault_kind" data-v="' + esc(JSON.stringify(c.value === 'bands' ? null : c.value)) + '"' +
          (c.value === k ? ' checked' : '') + '>' + esc(c.label) + '</label>';
        }).join('') + '</div></div>';
      }).join('') + '</fieldset><div class="err" role="alert"></div></div>';
  }
  // issue 101: an answer that belongs to another kind's questions: one sentence and the way there
  function kindRoute(k, q) {
    var r = (Q.fault_kind.kind_routes || {})[k];
    if (!r || !r.when.some(function (w) { return w.question === q.id && val(q.id) === w.value; })) { return ''; }
    return '<p class="banner kindroute">' + esc(r.text) + ' <button type="button" class="btn" data-way-kind="' + esc(r.to) + '">' + esc(r.button) + '</button></p>';
  }
  // the questions of another kind of fault than bands, then "Before it started"
  function stepSeeKind(k) {
    var qs = M.questions.filter(function (q) { return obsVisible(q); });
    var own = qs.filter(function (q) { return q.group !== 'Before it started'; }), hist = qs.filter(function (q) { return q.group === 'Before it started'; });
    own.sort(function (a, b) { return (a.fault_order || {})[k] - (b.fault_order || {})[k]; });      // the kind's own order
    var h = '<h3>Questions about ' + esc(FAULT_SHORT[k] || k) + '</h3><p class="howto">A few questions; the result lists the published causes they fit.</p>' + own.map(function (q) { return renderQ(q) + kindRoute(k, q); }).join('');
    if (hist.length) {
      h += '<details class="more" data-more="see"' + (S.openMore && S.openMore.see ? ' open' : '') + '><summary>Before it started (' + hist.length + ' more observations)</summary>' +
        hist.map(function (q) { return renderQ(q); }).join('') + '</details>';
    }
    return h;
  }

  function stepSee() {
    var o = val('orientation');
    var fk = faultKind();
    var h = '<h2>1. What do you see?</h2><p class="howto">' + (fk === 'bands' ? 'Start with the direction of the marks. ' : '') + 'Answer what you know; ' +
      '"Don\'t know" is always fine and never counts against a cause.</p>';
    return h + m3dqSlot('see') + stepSeeQs(o, fk) + m3dMillEnd();      // issue 97: the slot and its end only with the 3D view on
  }
  function stepSeeQs(o, fk) {
    var h = sheetLine();                  // SPEC28 package 7b: the first step of the way in
    h += kindLine();
    if (fk !== 'bands') { return h + stepSeeKind(fk); }
    h += '<div class="picks" role="radiogroup" aria-label="Which way do the marks run?">' +
      pickCard('longitudinal', 'Stripes along the strip', 'Lengthwise bands at fixed places across the width', PICK_ART.longitudinal) +
      pickCard('transverse', 'Marks across the strip', 'Lines across the width, repeating along the strip', PICK_ART.transverse) +
      pickCard('unsure', 'Not sure', 'You will see the questions for both kinds', PICK_ART.unsure) + '</div>';
    var others = Q.orientation.choices.filter(function (c) { return ['diagonal', 'chevron', 'irregular'].indexOf(c.value) >= 0; });
    h += '<div class="q" data-q="orientation" id="f-q-orientation"><span class="w">Other shapes of mark across the strip</span>' +
      chipGroup(Q.orientation, FORM, others, ['diagonal', 'chevron', 'irregular'].indexOf(o) >= 0 ? o : '__', null) +
      '<div class="err" role="alert"></div></div>';
    var f = family();
    if (f === null && !S.touched.orientation) {
      h += '<p class="banner">Pick one of the pictures above to see the few questions that matter most for that kind of mark.</p>';
      return h;
    }
    var first = M.questions.filter(function (q) { return obsVisible(q, true); });
    h += '<h3>Ask first</h3><p class="howto">These observations separate the causes best' + (f ? ' for ' + (f === 'lengthwise' ? 'stripes along the strip' : 'marks across the strip') : '') + '.</p>';
    h += first.map(function (q) { return renderQ(q); }).join('');
    var rest = M.questions.filter(function (q) { return obsVisible(q, false); });
    if (rest.length) {
      // issue 95: a group of its own ("Before it started", at the end) under its sub-heading
      var grp = 'More details';
      h += '<details class="more" data-more="see"' + (S.openMore && S.openMore.see ? ' open' : '') + '><summary>More details (' + rest.length + ' more observations)</summary>' +
        rest.map(function (q) {
          var head = q.group !== grp && q.group !== 'More details' ? '<p class="subhead">' + esc(q.group) + '</p>' : '';
          grp = q.group;
          return head + renderQ(q);
        }).join('') + '</details>';
    }
    return h;
  }

  function productBlock() {
    var q = Q.product, v = val('product');
    var help = isSetup() ? M.setup_words.product_help : q.help;
    var need = isSetup() && !v ? '<span class="need' + (quietErr('product') ? ' quiet' : '') + '">needed</span>' : '';
    var h = '<div class="q" data-q="product" id="f-q-product"><label class="w" for="prod-filter">' + esc(qWord(q)) + need + '</label>' +
      helpHtml(q, 'f', help, qMore(q)) + '<div class="notice-slot" data-notice="product">' + noticeHtml('product') + '</div><div class="numrow"><input type="search" id="prod-filter" class="prodsearch" placeholder="Search products, for example battery" value="' +
      esc(S.prodFilter || '') + '" aria-controls="f-in-product"></div><div class="numrow" style="margin-top:.4rem"><select id="f-in-product" data-select="product"><option value="null">Not chosen</option>';
    var filt = (S.prodFilter || '').toLowerCase();
    M.products.forEach(function (g) {
      var items = g.products.filter(function (p) { return !filt || (p.name + ' ' + g.label).toLowerCase().indexOf(filt) >= 0 || p.id === v; });
      if (!items.length) { return; }
      h += '<optgroup label="' + esc(g.label) + '">' + items.map(function (p) {
        return '<option value="' + esc(JSON.stringify(p.id)) + '"' + (p.id === v ? ' selected' : '') + '>' + esc(p.name) + '</option>';
      }).join('') + '</optgroup>';
    });
    h += '</select><button type="button" class="btn" data-defaults="1"' + (v ? '' : ' disabled') + '>Fill in typical values for this product</button></div>';
    if (S.productInfo) { h += '<div class="banner small" role="status">' + S.productInfo + '</div>'; }
    return h + '<div class="err" role="alert">' + esc(shownErr('product')) + '</div></div>';
  }

  // the last pass, one sheet or a double pass: asked beside the gauges, for every product. The
  // words, the kind the checks take and the gauges come from band_plain.last_pass_model
  function lastPassDrawing(m) {
    var two = m.kind === 'doubled', c = 'class="lp-roll"';
    var strip = two ? '<path class="lp-a" d="M8 51.5H112"/><path class="lp-b" d="M8 56.5H112"/>' : '<path class="lp-a" d="M8 54H112"/>';
    return '<svg class="lpsvg" viewBox="0 0 120 108" width="120" height="108" aria-hidden="true"><circle cx="60" cy="25" r="' + (two ? 23.5 : 26) + '" ' + c + '/><circle cx="60" cy="83" r="' + (two ? 23.5 : 26) + '" ' + c + '/>' + strip + '</svg>';
  }
  VIEWS.lastpass = function () {
    var m = model().last_pass;
    if (!m) { return ''; }
    var auto = S.answers.origins.doubled === 'gauge';
    return staleNote() + '<div class="lastpass ' + esc(m.state) + '">' + (m.kind === 'not_known' ? '' : lastPassDrawing(m)) + '<div><p class="lpline"><b>' + esc(m.line) + '</b>' + (auto ? ' <span class="badge fromprod">from the gauge</span>' : '') + '</p>' +
      (m.note ? '<p class="small">' + esc(m.note) + '</p>' : '') +
      (['estimated', 'measured'].indexOf(S.answers.origins.doubled) >= 0 ? '<p class="small"><button type="button" class="btn link" data-prov-reset="doubled">Take back my choice</button></p>' : '') + '</div></div>';
  };
  // the chips show the kind the checks take where the person has not answered (the product's)
  function paintLastPass() {
    var m = model().last_pass, v = val('doubled');
    if (!m || v === true || v === false) { return; }
    app.querySelectorAll('.lastpass-q [data-chip="doubled"]').forEach(function (n) {
      n.checked = m.kind === (n.getAttribute('data-v') === 'true' ? 'doubled' : 'single_sheet');
    });
  }
  function lastPassHtml() {
    var q = Q.doubled;
    if (!q || !visible(q)) { return ''; }
    return '<h3>' + esc(M.last_pass.title) + '</h3><div class="q lastpass-q" id="f-q-doubled" data-q="doubled"><p class="w" id="f-l-doubled">' + esc(qWord(q)) + '</p>' +
      helpHtml(q, 'f', qHelp(q), qMore(q)) + chipGroup(q, FORM, M.last_pass.choices, val('doubled'), null) +
      '<div class="notice-slot" data-notice="doubled">' + noticeHtml('doubled') + '</div><div data-view="lastpass">' + VIEWS.lastpass() + '</div>' +
      '<div class="err" role="alert">' + esc(shownErr('doubled')) + '</div></div>';
  }

  function stepRolling() {
    var n = stepIds().indexOf('rolling') + 1;
    var h = '<h2>' + n + '. What are you rolling?</h2>';
    var passQs = qsHtml(['entry_gauge', 'exit_gauge', 'strip_width', 'exit_speed'].filter(function (id) { return shown(Q[id]); }).map(function (id) { return Q[id]; }));
    if (isSetup()) {
      // SPEC24 package 10: the route (the passes in rolling order) and the product, required;
      // finding 9: the one required answer first, so that a phone does not hide it below the route
      h += '<p class="howto">The product, the passes of the route that make it and the pass the tool computes in full. Values you do not change stay at the starting point\'s typical values.</p>' + m3dqSlot('rolling');
      h += sheetLine();                   // SPEC28 package 7b: the first step of the way in
      h += productBlock();
      // SPEC27 package 7: where the passes come from, above the route ("Propose passes for me")
      h += '<h3>The route</h3>' + recipeChoiceHtml() + renderQ(Q.route, SETUP_FORM) + '<div data-view="route">' + routeView() + '</div>' + lastPassHtml();
      h += '<h3>' + esc(M.setup_words.pass_heading) + '</h3><p class="howto">' + esc(M.setup_words.pass_howto) + '</p>' + passQs;
      h += '<h3>Alloy and temper</h3>' + ['alloy', 'temper'].map(function (id) { return renderQ(Q[id]); }).join('');
      h += setupGroupArea();
    } else {
      h += '<p class="howto">The product and the pass where the bands show. Values you do not change stay at the starting point\'s typical values.</p>' + m3dqSlot('rolling');
      h += productBlock();
      h += '<h3>The pass where the bands show</h3>' + passQs + lastPassHtml();
      h += '<h3>Alloy and temper</h3>' + ['alloy', 'temper'].map(function (id) { return renderQ(Q[id]); }).join('');
      h += '<h3>The route</h3>' + renderQ(Q.route) + '<div data-view="route">' + routeView() + '</div>';
    }
    var rest = M.questions.filter(function (q) {
      return q.step === 'rolling' && !q.ask_first && !q.addon_group && ['product', 'alloy', 'temper', 'route', 'doubled'].indexOf(q.id) < 0 && visible(q);
    });
    h += moreGroups('rolling', rest);       // package 4: each sub-group its own fold
    return h + m3dMillEnd();
  }

  function stepMill() {
    var p = preset();
    var h = '<h2>' + (stepIds().indexOf('mill') + 1) + '. Your mill</h2><p class="howto">Replace the values that matter most with your own and say where each comes from.</p>';
    h += m3dMillSlot();                   // issue 97: the mill in 3D, only with the 3D view on
    // interface review package 3 (finding 5): the starting point is one line with a select; the
    // worked examples and "Open a case file" stay in it
    h += '<div class="startline"><label for="f-preset" class="w">Start from:</label> ' + presetSelect() +
      '<input type="file" id="casefile" class="hidden" accept=".json,application/json" tabindex="-1" aria-hidden="true"></div>';
    if (S.banner && S.bannerSpot === 'mill') { h += '<p class="banner" role="status" id="loaded-here">' + esc(S.banner) + '</p>'; }
    if (!M.worked_examples_available) { h += '<p class="small soft">Worked examples are not available in this installation (they come with the source folder).</p>'; }
    if (p.generated_by_model && !(S.banner && S.bannerSpot === 'mill')) { h += '<p class="banner">Worked example: its observations were generated by the model, not seen on a plant.</p>'; }
    if (p.kind === 'run') { h += '<p class="banner" role="status"><strong>Starting point: ' + esc(p.label) + '.</strong> Values you do not change stay as they were in that run.</p>'; }
    h += '<div class="q" data-q="own_mill"><label class="chip"><input type="checkbox" id="ownmill"' + (S.answers.own_mill ? ' checked' : '') +
      '> These are my mill\'s real values</label><p class="help">Tick this only when the mill values below are your mill\'s. Without it the trust level stays low.</p></div>';
    h += '<h3>The key mill values</h3>';
    h += qsHtml(M.questions.filter(function (q) { return q.step === 'mill' && q.ask_first && q.kind !== 'nozzles' && shown(q); }));
    // finding 9: a set-up check has no bands; the spray header stays reachable, folded closed
    if (isSetup()) {
      h += '<details class="more" data-more="spray"' + (S.openMore && S.openMore.spray ? ' open' : '') + '><summary>Spray header</summary>' + typicalHeaderLink() + renderQ(Q.nozzle_levels) + '</details>';
    } else {
      h += '<h3>Spray header</h3>' + typicalHeaderLink() + renderQ(Q.nozzle_levels);
    }
    var rest = M.questions.filter(function (q) { return q.step === 'mill' && !q.ask_first && !q.addon_group && visible(q); });
    h += moreGroups('mill', rest);          // package 4: each sub-group its own fold
    if (isSetup()) { h += setupMillFolds(); }       // SPEC25 package 9: own folds, set-up path only
    if (isSetup()) { h += recipeFoldHtml('recipe_values'); }   // SPEC27 package 7: "Your recipe values"
    h += addonArea();
    h += '<div class="q"><label class="w" for="casename">Name for this case</label><input type="text" class="wide" id="casename" value="' + esc(S.answers.name || '') +
      '" placeholder="for example coil 4711, stand 2" style="padding:.4rem;border:1px solid var(--line);border-radius:5px;width:min(26rem,100%)"></div>';
    h += m3dMillEnd();
    return h;
  }

  function presetSelect() {
    var groups = [['mill', 'Typical mills'], ['example', 'Worked examples'], ['run', 'Earlier run'], ['file', 'Case file']];
    var list = presetsOfWay();
    function name(x) { return x.label.charAt(0).toUpperCase() + x.label.slice(1); }
    return '<select id="f-preset" data-preset-select="1">' + groups.map(function (g) {
      var items = list.filter(function (x) { return x.kind === g[0]; });
      return items.length ? '<optgroup label="' + g[1] + '">' + items.map(function (x) {
        return '<option value="' + esc(x.id) + '"' + (x.id === S.presetId ? ' selected' : '') + '>' + esc(name(x)) + '</option>';
      }).join('') + '</optgroup>' : '';
    }).join('') + '<option value="__file">Open a case file…</option></select>';
  }
  // the side panel states what the tool has, from the built case (the drawing model)
  function sideText() {
    var sd = model().side, parts = [];
    if (isSetup()) { return setupSideText(sd); }
    var o = sd.orientation, f = o === 'longitudinal' ? 'lengthwise' : o ? 'transverse' : null;
    var fk = faultKind();
    if (fk !== 'bands') {                 // issue 95 (rank 2)
      var kl = Q.fault_kind.choices.filter(function (c) { return c.value === fk; })[0];
      parts.push((kl ? kl.label : fk) + '.');
    } else if (f === 'lengthwise') {
      var n = sd.band_count, c = sd.continuity;
      var cw = {continuous: 'always there', intermittent: 'come and go', both: 'some always there, some come and go'}[c];
      parts.push('Lengthwise bands' + (n ? ' at ' + n + ' position' + (n > 1 ? 's' : '') : '') + (cw ? ', ' + cw : '') + '.');
    } else if (f === 'transverse') {
      var po = val('pitch_observations');
      parts.push((o === 'transverse' ? 'Marks across the strip' : 'Marks: ' + o) + (Array.isArray(po) && po.length ? ', spacing measured at ' + po.length + ' speed' + (po.length > 1 ? 's' : '') : '') + '.');
    } else {
      parts.push('Direction of the marks: not given yet.');
    }
    var g = sd.exit_gauge, sp = sd.exit_speed, prod = sd.product;
    var pname = '';
    if (prod) { M.products.forEach(function (gr) { gr.products.forEach(function (p) { if (p.id === prod) { pname = sentenceName(p.name); } }); }); }
    parts.push((isNum(g) ? (g < 1000 ? sig(g, 3) + ' µm' : sig(g / 1000, 3) + ' mm') + ' ' : '') + (pname || 'strip') + (isNum(sp) ? ' at ' + sig(sp, 3) + ' m/min' : '') + '.');
    var rt = model().route;
    if (rt && (rt.logged_force || rt.estimated)) { parts.push('Route: ' + rt.rows.length + ' pass' + (rt.rows.length > 1 ? 'es' : '') + routeCounts(rt) + '.'); }
    if (rt && rt.extra_time) { parts.push(rt.extra_time); }
    var oc = {measured: sd.measured, estimated: sd.estimated};
    parts.push((sd.starting_point || preset().label) + (oc.measured || oc.estimated ? ', ' + oc.measured + ' value' + (oc.measured === 1 ? '' : 's') + ' measured, ' + oc.estimated + ' estimated' : ', no values of your own yet') +
      (sd.own_mill ? ' (marked as your mill)' : '') + '.');
    return parts;
  }

  function sentenceName(name) {
    // a product name inside a sentence: an ordinary first word in lower case, a name such as
    // "Li-ion" or an abbreviation such as "HVAC" as written
    return name.replace(/^([A-Z])([a-z]+)(?=[\s,]|$)/, function (m, a, b) { return a.toLowerCase() + b; });
  }

  function updateSide() {
    var box = document.getElementById('side');
    if (!box) { return; }
    var a = askFirstUnknown(), fk = faultKind();
    if (fk !== 'bands') { a = kindUnknown(); }      // issue 95 (rank 2): the kind's own questions
    var askLine = !isSetup() && fk !== 'bands' ? '<p><strong class="num">' + a.unknown + '</strong> of ' + a.total + ' questions about ' + esc(FAULT_SHORT[fk] || fk) + ' still unknown.</p>' : isSetup() ? '<p>' + (val('product') ? 'Product chosen: the limits come from it.' : '<strong class="need' + (quietErr('product') ? ' quiet' : '') + '">Choose the product</strong> under "What are you rolling?": the limits come from it.') + '</p>' :
      '<p><strong class="num">' + a.unknown + '</strong> of ' + a.total + ' "ask first" questions still unknown.</p>';
    var st = S.generalError ? '<p class="err" role="alert">' + esc(S.generalError) + '</p>' :
      shownErrIds().length ? '<p class="err" role="alert">One answer needs a look: ' + esc(shownErrIds().map(function (k) { return Q[k] ? qWord(Q[k]) : k; }).join(', ')) + '</p>' :
      // issue 100: an unanswered question the check needs is named here, not "no problems"
      isSetup() && S.check && S.notices && S.notices.doubled ? '<p class="small"><button type="button" class="btn link errlink" data-goto="doubled">' + esc(S.notices.doubled.text) + '</button></p>' :
      S.check ? '<p class="small">No problems found.</p>' :
      // the check waits for the product: said above ("Choose the product"), nothing is running
      checkHeld() ? '' : '<p class="small soft">Checking the inputs…</p>';
    // interface review A2: the summary is from before the answer that is not accepted
    box.innerHTML = '<h2>What the tool has so far</h2>' + (staleShown() ? '<p class="small soft">' + (shownErrIds().length ? 'Before the answer marked in red:' : 'Before the problem shown below:') + '</p>' : '') + '<ul>' + sideText().concat((model().last_pass || {}).side || []).map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>' +
      askLine + st;
    var rb = document.getElementById('runmsg');
    if (rb) {
      var bad = S.generalError || shownErrIds().length, firstBad = shownErrIds().filter(function (k) { return Q[k]; })[0];
      rb.className = 'msg' + (bad ? ' err' : '');
      // interface review D2: the message leads to the answer marked in red
      if (bad && firstBad) { rb.innerHTML = '<button type="button" class="btn link errlink" data-goto="' + esc(firstBad) + '">Fix the answer marked in red</button> before running.'; }
      else rb.textContent = bad ? 'Fix the answer marked in red before running.' : isSetup() ? (val('product') ? 'Ready.' + alongReadyLine() + recipeReadyLine() : 'Choose the product to check the set-up.') :
        (a.unknown ? a.unknown + (fk !== 'bands' ? ' questions' : ' "ask first" questions') + ' unknown: you can run now and add them later.' : 'Ready to run.');
    }
    markStepErrors(); paintGroupStates(); paintLastPass();
  }
  // interface review D2: a step with an answer marked in red carries a red mark on its button
  function markStepErrors() {
    var bad = {};
    shownErrIds().forEach(function (k) { if (Q[k]) { bad[stepOf(k)] = true; } });
    app.querySelectorAll('.progress li[data-stepid]').forEach(function (li) {
      var on = !!bad[li.getAttribute('data-stepid')];
      li.classList.toggle('bad', on);
      var m = li.querySelector('.stepbad'); if (m) { m.hidden = !on; }
    });
  }

  function renderInput() {
    var ids = stepIds();
    if (ids.indexOf(S.step) < 0) { S.step = ids[0]; }
    var i = ids.indexOf(S.step);
    var steps = ids.map(function (id) { return M.steps.filter(function (s) { return s.id === id; })[0]; });
    setTopbar();
    var prog = '<ol class="progress">' + steps.map(function (s, k) {
      return '<li data-stepid="' + s.id + '" class="' + (k < i ? 'done' : k === i ? 'current' : '') + '"><button type="button" data-step="' + s.id + '"' +
        (k === i ? ' aria-current="step"' : '') + '><span class="n">' + (k + 1) + '.</span><span class="lab">' + esc(s.label) + '</span><span class="short" aria-hidden="true">' + STEP_SHORT[s.id] + '</span>' +
        '<span class="stepbad" hidden><span aria-hidden="true">!</span><span class="sr"> (an answer here is marked in red)</span></span></button></li>';
    }).join('') + '</ol>';
    S.provSaid = false; S.grpQs = {};
    var stepHtml = S.step === 'see' ? stepSee() : S.step === 'rolling' ? stepRolling() : stepMill();
    var nav = '<div class="numrow noprint" style="justify-content:space-between;margin-top:1rem">' +
      (i > 0 ? '<button type="button" class="btn" data-step="' + ids[i - 1] + '">Back: ' + esc(steps[i - 1].label) + '</button>' : '<span></span>') +
      (i < ids.length - 1 ? '<button type="button" class="btn" data-step="' + ids[i + 1] + '">Next: ' + esc(steps[i + 1].label) + '</button>' : '') + '</div>';
    // finding 10: the notice of a reopened run leads back to its result without running again
    var ban = S.banner && !(S.bannerSpot === 'mill' && S.step === 'mill') ? '<p class="banner" role="status">' + esc(S.banner) +
      // package 3 fix: while that run is still going the button leads back to the run
      (S.bannerBack && S.bannerBack.text === S.banner ? ' <button type="button" class="btn backres" data-open-run="' + esc(S.bannerBack.id) + '"' + (S.active[S.bannerBack.id] ? '>Back to the run</button>' : '>Back to the result</button>') : '') + '</p>' : '';
    var wayName = M.ways_in.filter(function (w) { return w.id === way(); })[0];
    var front = '<p class="wayline noprint"><span class="small soft">' + esc(wayName ? wayName.title : '') + '</span> <button type="button" class="btn link" data-front="1">Change what you want to solve</button></p>';
    app.innerHTML = '<div class="wrap">' + front + prog + ban + '<div class="inputgrid"><section class="card" aria-label="' + esc(steps[i].label) + '">' + sheetNoteHtml() + stepHtml + nav +
      '</section><aside class="sidepanel"><div class="card" id="side" aria-live="polite"></div>' +
      '<p class="screening-note">' + (isSetup() ? esc(M.setup_words.side_note) : faultKind() !== 'bands' ? 'The result will be a list from published rules, not a model and not a finding.' : 'The result will be a shortlist from a screening model that has not been compared with plant data.') + '</p></aside></div></div>' +
      '<div class="runbar"><div class="seg" role="radiogroup" aria-label="Kind of run">' +
      ['quick', 'detailed'].map(function (p) {
        return '<label title="' + esc(M.profiles[p].description) + '"><input type="radio" name="profile" data-profile="' + p + '"' + (S.profile === p ? ' checked' : '') + '>' + esc(M.profiles[p].label) + '</label>';
      }).join('') + '</div>' + setupViewPick() +
      // interface review A11: until the last step "Next: ..." is the main action; running stays
      // available as the second button
      (i < ids.length - 1 ? '<button type="button" class="btn primary nextbtn" data-step="' + ids[i + 1] + '"><span class="nx-long">Next: ' + esc(steps[i + 1].label) + '</span><span class="nx-short">Next: ' + STEP_SHORT[ids[i + 1]] + '</span></button>' : '') +
      '<button type="button" class="btn' + (i < ids.length - 1 ? '' : ' primary') + '" id="runbtn" data-run="1"' + (S.starting ? ' disabled' : '') + '>' + (i < ids.length - 1 ? '<span class="nx-long">' : '') + (isSetup() ? esc(M.setup_words.run_label) : 'Run the screening') + (i < ids.length - 1 ? '</span><span class="nx-short">Run</span>' : '') + '</button><span id="runmsg" class="msg" aria-live="polite"></span></div>';
    updateSide();
    if (fitDrawings()) { refreshViews(true); }
  }
