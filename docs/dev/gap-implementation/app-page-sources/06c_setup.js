  // ------------------------------------------------------------------ the set-up path (SPEC24 package 10)
  // Words, order and status marks are the report's set-up part, sent by band_plain; the page
  // draws every bar from the numbers of its own label (L17) and never computes a margin.
  // issue 99: the header is the same on every screen (the app's name, its subtitle and one
  // standing line true for both ways in; each result carries its own statement); the tab's
  // title says which way in is open
  var TITLE_WAY = {front: '', causes: 'Find causes - ', setup: 'Set-up check - '};
  function setTopbar(kind) {
    var k = kind || (S.view === 'front' ? 'front' : way());
    S.titleKind = TITLE_WAY[k] === undefined ? 'causes' : k;       // issue 95 (rank 2): 'faults' is titled as causes
    paintTitle();
  }
  // interface review package 3: "Done - ..." in the tab title until a finished run is opened
  function paintTitle() { document.title = (S.doneRun ? 'Done - ' : '') + TITLE_WAY[S.titleKind || 'front'] + M.engine.app.name; }
  // the status marks of the report (one mark per kind; the words beside it carry the meaning)
  var SC_MARK = {
    within: '<circle cx="6" cy="6" r="5"/><path d="M3.3 6.2l1.9 1.9 3.6-3.9" class="k"/>',
    close: '<path d="M6 1 11 10.6H1z"/>',
    outside: '<rect x="1" y="1" width="10" height="10" rx="1.5"/><path d="M3.6 3.6l4.8 4.8M8.4 3.6l-4.8 4.8" class="k"/>',
    depends: '<circle cx="6" cy="6" r="4.8" class="o"/><path d="M6 1.2a4.8 4.8 0 0 1 0 9.6z"/>',
    state: '<circle cx="6" cy="6" r="4.6" class="o"/><circle cx="6" cy="6" r="1.7"/>',
    not_assessed: '<circle cx="6" cy="6" r="4.6" class="o"/><path d="M3.4 6h5.2" class="k2"/>',
    no_comparison: '<circle cx="6" cy="6" r="4.6" class="o d"/>'};
  var SC_WMARK = {'w-end': '<path d="M1 6h7" class="k3"/><path d="M9 1.5v9" class="k3"/>',
    'w-free': '<path d="M1 6h8.5" class="k3"/><path d="M8 3l3 3-3 3" class="k3"/>',
    'w-gap': '<path d="M1 6h2.5M5 6h2M8.5 6h2.5" class="k3"/>',
    'w-none': '<circle cx="6" cy="6" r="4.6" class="o d"/>',
    'w-bracket': '<path d="M1 6h4" class="k3"/><path d="M6 6h5" class="k3 dd"/><path d="M5.5 2.5v7M11 2.5v7" class="k2"/>',
    'w-out': '<rect x="1" y="1" width="10" height="10" rx="1.5"/><path d="M3.6 3.6l4.8 4.8M8.4 3.6l-4.8 4.8" class="k"/>'};
  function scMark(kind, marks) { return '<svg class="mk" viewBox="0 0 12 12" width="12" height="12" aria-hidden="true">' + (marks || SC_MARK)[kind] + '</svg>'; }
  function chip(kind, words) { return '<span class="st k-' + esc(kind) + '">' + scMark(kind) + esc(words) + '</span>'; }
  function wchip(mark, words) { return '<span class="ws ' + esc(mark) + '">' + scMark(mark, SC_WMARK) + esc(words) + '</span>'; }

  // ------------------------------------------------------------------ inputs of the set-up path
  function setupMoved() {
    // questions of the new group that belong to another add-on group (the pinhole order): shown
    // in the new group on this path only
    return M.setup_addon_groups[0].questions.filter(function (id) { return Q[id] && Q[id].addon_group !== 'product_targets'; });
  }
  function setupLineHtml() {
    var st = (model().setup || {}).product_targets || {filled: false, summary: 'not filled in'};
    return '<span class="g-state ' + (st.filled ? 'filled' : 'empty') + '"><span aria-hidden="true">' + (st.filled ? '●' : '○') + '</span> ' + esc(st.summary) + '</span>';
  }
  function setupGroupArea() {
    var g = M.setup_addon_groups[0];
    var open = S.openMore && S.openMore.setup_targets;
    var qs = g.questions.map(function (id) { return Q[id]; }).filter(function (q) { return q && !q.show_rule && visible(q); });
    return '<details class="addons setup-targets" data-more="setup_targets"' + (open ? ' open' : '') + '><summary><span class="a-title">' + esc(g.title) +
      '</span> <span data-view="setupline">' + setupLineHtml() + '</span></summary><p class="help">' + gloss(g.help) + '</p>' +
      qsHtml(qs, setupSubheads(qs)) + '<div data-aftermill="1">' + afterMillQs() + '</div></details>';
  }
  function setupSubheads(qs) {
    var sub = {};
    (M.setup_addon_groups[0].subheadings || []).forEach(function (sh) {
      var first = qs.filter(function (q) { return sh.questions.indexOf(q.id) >= 0; })[0];
      if (first) { sub[first.id] = sh.title; }
    });
    return sub;
  }
  // issue 95 rank 9: what follows after the mill, asked only for the products it applies to; drawn
  // again when the temper changes (the product draws the whole step again)
  function afterMillQs() {
    var qs = M.setup_addon_groups[0].questions.map(function (id) { return Q[id]; }).filter(function (q) { return q && q.show_rule && visible(q); });
    return qs.length ? qsHtml(qs, setupSubheads(qs)) : '';
  }
  function refreshAfterMill() { var box = app.querySelector('[data-aftermill]'); if (box) { box.innerHTML = afterMillQs(); markErrors(); } }
  function tclassView() {
    var m = model().setup || {}, cs = m.thickness_classes || [], v = val('thickness_class');
    if (!m.product) { return '<p class="small soft">Choose the product under "What are you rolling?" first: the classes come from it.</p>'; }
    if (!cs.length) { return '<p class="small soft">The catalogue gives no thickness tolerance class with a number for this product; enter your own tolerance below if the order has one.</p>'; }
    var known = cs.some(function (c) { return c.name === v; });
    return '<select id="f-in-thickness_class" data-select="thickness_class" aria-describedby="f-h-thickness_class"><option value="null">Don\'t know: ' + (cs.some(function (c) { return c.standard_default; }) ? 'the standard\'s ordinary class' : 'the tightest class that applies') + '</option>' +
      cs.map(function (c) {
        // interface review B5: standard, class and tolerance only (where it was read stays in
        // the report and the result's source line)
        var lab = c.name + (c.plus_minus ? ' (' + c.plus_minus + (c.gauges ? ', ' + c.gauges : '') + ')' : '');
        return '<option value="' + esc(JSON.stringify(c.name)) + '"' + (c.name === v ? ' selected' : '') + '>' + esc(lab) + '</option>';
      }).join('') + (v && !known ? '<option value="' + esc(JSON.stringify(v)) + '" selected>' + esc(v) + ' (not a class of this product)</option>' : '') + '</select>';
  }
  function setupSideText(sd) {
    var parts = [], prod = sd.product, pname = '';
    if (prod) { M.products.forEach(function (gr) { gr.products.forEach(function (p) { if (p.id === prod) { pname = p.name; } }); }); }
    parts.push(pname ? 'Product: ' + pname + '.' : 'Product: not chosen yet (needed).');
    var r = model().route, n = r && r.rows ? r.rows.length : 0;
    if (isPropose()) { parts.push('Route: proposed by the tool' + (n ? '; your ' + n + ' pass' + (n > 1 ? 'es' : '') + ' set beside it' + routeCounts(r) : '') + '.'); }
    else { parts.push(n ? 'Route: ' + n + ' pass' + (n > 1 ? 'es' : '') + ' entered' + routeCounts(r) + '.' : 'Route: the pass under study alone.'); }
    if (r && r.extra_time) { parts.push(r.extra_time); }
    var g = sd.exit_gauge, sp = sd.exit_speed;
    parts.push('Pass under study: ' + (isNum(g) ? (g < 1000 ? sig(g, 3) + ' µm' : sig(g / 1000, 3) + ' mm') : 'gauge not set') + (isNum(sp) ? ' at ' + sig(sp, 3) + ' m/min' : '') + '.');
    var st = (model().setup || {}).product_targets;
    parts.push('What the product must meet: ' + (st ? st.summary : 'not filled in') + '.');
    var cr = (model().setup || {}).coil_run;
    if (cr) { parts.push('How a coil is run: ' + cr.summary + '.'); }
    // the phone hides the line beside the run button: what the run will include is said here too
    var rd = (model().setup || {}).along_coil_ready;
    if (rd) { parts.push(rd.replace(/^It includes/, 'The run includes')); }
    // SPEC27 package 7: a proposal of the passes, and what it adds to the run
    var rr = (model().setup || {}).recipe_ready;
    if (rr) { parts.push(rr.replace(/^It proposes/, 'The run proposes')); }
    parts.push((sd.starting_point || preset().label) + (sd.measured || sd.estimated ? ', ' + sd.measured + ' value' + (sd.measured === 1 ? '' : 's') + ' measured, ' + sd.estimated + ' estimated' : ', no values of your own yet') + (sd.own_mill ? ' (marked as your mill)' : '') + '.');
    return parts;
  }

  // SPEC26 A3 (d): the passes on a logged force and those with an estimated flow stress, counted
  // apart from the person's own values
  function routeCounts(r) {
    var p = [];
    if (r && r.logged_force) { p.push(r.logged_force + ' on a logged roll force'); }
    if (r && r.estimated) { p.push(r.estimated + ' with an estimated flow stress (not your mill\'s value)'); }
    return p.length ? ', ' + p.join(', ') : '';
  }

  // ------------------------------------------------------------------ the margin bar
  // the margin as a share of its limit: the middle line is the limit, to the right the room left,
  // to the left how far the value is past it, clipped at the whole limit ("‹" / "›" beyond);
  // two estimates: solid where both are, light where only one reaches
  var MB = {w: 200, h: 20, mid: 100, k: 88};
  function marginBar(row) {
    var b = row.bar;
    if (!b) { return '<span class="nobar small soft">' + (row.class_id === 'roll_kiss' ? 'no share of the limit: a bending setting' : ['no_comparison', 'not_assessed'].indexOf(row.kind) >= 0 ? 'not compared' : 'no share: in its own unit only') + '</span>'; }
    function X(f) { return MB.mid + f * MB.k; }
    var near = Math.abs(b.lo) < Math.abs(b.hi) ? b.lo : b.hi, far = near === b.lo ? b.hi : b.lo;
    var s = '<svg class="mbar2" viewBox="0 0 ' + MB.w + ' ' + MB.h + '" preserveAspectRatio="xMinYMid meet" role="img" aria-label="' + esc(row.tip) + '">';
    s += '<rect class="trk" x="' + (MB.mid - MB.k) + '" y="8" width="' + (2 * MB.k) + '" height="4"/>';
    if (b.lo < 0 && b.hi > 0) {
      // the limit lies between the estimates: one light bar across it
      s += '<rect class="seg2 k-' + row.kind + '" x="' + X(b.lo).toFixed(1) + '" y="4" width="' + (X(b.hi) - X(b.lo)).toFixed(1) + '" height="12" data-lo="' + b.lo + '" data-hi="' + b.hi + '"/>';
    } else {
      var a = Math.min(X(0), X(near)), w = Math.abs(X(near) - X(0));
      if (w < 3) { a = near < 0 ? X(0) - 3 : X(0); w = 3; }       // a margin at or near zero stays visible
      s += '<rect class="seg k-' + row.kind + '" x="' + a.toFixed(1) + '" y="4" width="' + w.toFixed(1) + '" height="12" data-lo="' + b.lo + '" data-hi="' + b.hi + '"/>';
      if (far !== near) { var a2 = Math.min(X(near), X(far)); s += '<rect class="seg2 k-' + row.kind + '" x="' + a2.toFixed(1) + '" y="4" width="' + Math.abs(X(far) - X(near)).toFixed(1) + '" height="12"/>'; }
    }
    if (b.beyond_lo) { s += '<text x="1" y="15" font-size="13" class="beyond">‹</text>'; }
    if (b.beyond_hi) { s += '<text x="' + (MB.w - 8) + '" y="15" font-size="13" class="beyond">›</text>'; }
    return s + '<path class="lim" d="M' + MB.mid + ' 0V' + MB.h + '"/></svg>';
  }

  // SPEC26 A5 (c): a row whose status differs between the two ends of the friction range shows
  // both ends as two short lines in place of one bar
  function endsHtml(r) {
    return '<div class="ends2">' + r.ends.map(function (e) { return '<p>' + chip(e.kind, '') + '<span>' + esc(e.text) + '</span></p>'; }).join('') + '</div>';
  }
  // SPEC30 package 11: a strip temperature read after the waits entered says so beside its value
  function waitsTag(r) {
    return r.with_waits ? ' <span class="tag wwait mark" tabindex="0" data-tip="' + esc(r.with_waits.tip) + '">after your waits</span>' : '';
  }
  // SPEC30 package 12: the thickness row of a strip off the barrel centre says why its estimate
  // with the rolls touching is missing (a short tag, the reason as its tooltip)
  function offCentreTag(r) {
    return r.off_centre ? ' <span class="tag wwait mark" tabindex="0" data-tip="' + esc(r.off_centre.tip) + '">' + esc(r.off_centre.words) + '</span>' : '';
  }
  // SPEC30 package 12: one line under the table, the one-sided part the rows do not hold (the
  // full-length roll model's facts of the pass; its tooltip the full sentence); in the whole-route
  // view the last checked pass's, named. For a symmetric entered header, one line that there is
  // none (no place named).
  function oneSidedHtml(v, p) {
    var o = v.one_sided;
    if (!o) { return ''; }
    var x = o, name = '';
    if (o.kind !== 'symmetric') {
      var id = p ? p.pass_id : (v.passes.filter(function (q) { return q.label === v.default_pass; })[0] || {}).pass_id;
      x = (o.passes || []).filter(function (q) { return q.pass_id === id; })[0];
      if (!x) { return ''; }
      name = p ? '' : x.short + ': ';
    }
    return '<p class="onesided small"><span class="mark oschip" tabindex="0" data-tip="' + esc(x.tip) + '" aria-label="' + esc(name + x.line + '. ' + x.tip) + '">' + esc(name + x.line) + '</span></p>';
  }
  // issue 88, family 3: a row is one line (what is checked, the bar, the value against the limit
  // with its origin, the status); the full words, both estimates and the source are in its fold
  function rowFullHtml(r) {
    var og = r.origin_words ? ' <span class="og og-' + esc(r.origin) + '" title="' + esc(r.source) + '">' + esc(r.origin_words) + '</span>' : '';
    return '<div class="rfull"><p>' + chip(r.kind, r.status_words) + ' <b>' + esc(r.name) + '</b></p><p>' +
      (r.value ? esc(r.value) + ' <span class="soft">' + (r.short && r.short.joint === 'beside' ? 'beside' : 'against') + '</span> ' : '<span class="soft">limit</span> ') + esc(r.limit) + og + '</p>' +
      (r.margin ? '<p>' + esc(r.margin) + '</p>' : '') + (r.condition ? '<p>' + esc(r.condition) + '</p>' : '') + '</div>';
  }
  function rowHtml(r) {
    // a result stored before revision 11 has no short line: its own words
    var s = r.short || {name: r.name, value: r.value, joint: r.value ? 'against' : 'limit', limit: r.limit, origin: r.origin_words, note: '', status: r.status_words, tag: '', units: ''};
    var ends = r.ends && r.ends.length, key = 'row:' + (r.pass_id || 'route') + ':' + r.id;
    var basis = [s.origin, s.note].filter(Boolean).join(', ');
    return '<li class="srow r-' + r.kind + (ends ? ' r-ends' : '') + '"' + m3dsRowMark(r) + '><div class="s1">' + chip(r.kind, s.status) + ' <span class="nm">' + esc(s.name) + '</span>' + (r.closest ? ' <span class="tag">closest on this pass</span>' : '') +
      (r.rests ? ' <span class="tag rests">rests on the flow stress</span>' : '') + (r.thin && r.thin.tag ? ' <span class="tag">' + esc(r.thin.tag) + '</span>' : '') + (s.tag ? ' <span class="tag">' + esc(s.tag) + '</span>' : '') + '</div>' +
      '<div class="s2 mark" tabindex="0" data-tip="' + esc(r.tip) + '">' + (ends ? '<span class="nobar small soft">both ends in details</span>' : marginBar(r)) + '</div>' +
      '<div class="s3">' + (s.value ? '<span class="vl">' + esc(s.value) + '</span>' + waitsTag(r) + offCentreTag(r) : '') + (s.joint ? ' <span class="soft">' + esc(s.joint) + '</span> <span class="lm">' + esc(s.limit) + '</span>' : '') +
      (basis ? ' <span class="og og-' + esc(r.origin) + '" title="' + esc(r.source) + '">(' + esc(basis) + ')</span>' : '') + '</div>' +
      '<details class="rdet" data-more="' + esc(key) + '"' + (S.openMore && S.openMore[key] ? ' open' : '') + '><summary>details<span class="sr">: ' + esc(r.name) + '</span></summary>' +
      rowFullHtml(r) + (ends ? endsHtml(r) : '') + (s.units ? '<p>' + esc(s.units) + '</p>' : '') +
      thinRowHtml(r.thin, r.pass_id) + noiseHtml(r.noise) +          // SPEC29 package 18 (06h_thin.js)
      r.details.map(function (d) { return '<p>' + esc(d) + '</p>'; }).join('') + '</details></li>';
  }
  // SPEC26 3.3: the friction of the pass in one short line, the line on what the logged force
  // holds, the full sentences behind details
  function frictionHtml(f) {
    if (!f) { return ''; }
    return '<div class="fric' + (f.range ? ' frange' : '') + '"><p class="fl1">' + esc(f.line) + '</p>' + (f.held ? '<p class="fl2">' + esc(f.held) + '</p>' : '') +
      (f.details.length ? '<details class="rdet"><summary>how this friction was found</summary>' + f.details.map(function (d) { return '<p>' + esc(d) + '</p>'; }).join('') + '</details>' : '') + '</div>';
  }
  function cannotSayHtml(list, label) {
    if (!list.length) { return ''; }
    return '<div class="cannot"><p class="small soft">' + esc(label) + '</p>' + list.map(function (c) {
      return '<details class="cs"><summary>' + chip(c.kind, '') + esc(c.text) + '</summary><ul class="small">' + c.items.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></details>';
    }).join('') + '</div>';
  }
  function countsHtml(cs) {
    return cs.filter(function (c) { return ['within', 'close', 'outside', 'depends'].indexOf(c.kind) >= 0; })
      .map(function (c) { return '<span class="cnt k-' + c.kind + '">' + scMark(c.kind) + c.count + '</span>'; }).join('');
  }
  // the counts of a pass in words, the same kinds as its marks (the counts' own short status
  // words: "7 within, 1 close, 3 outside")
  function countsWords(cs) {
    var parts = cs.filter(function (c) { return ['within', 'close', 'outside', 'depends'].indexOf(c.kind) >= 0 && c.count; })
      .map(function (c) { return c.count + ' ' + c.words; });
    return parts.length ? parts.join(', ') : 'no row within, close to or outside a limit';
  }
  function passCard(v) {
    // SPEC28 package 9 (A4): the card shows the passes one at a time (today's card), the whole
    // route (checks as rows, passes as columns), or both, as the person chose; its table
    // controls are those RESULT_CONTROLS lists for "limits" (06f_tables.js)
    var view = limitsView(v);
    TBL.limits = {draw: function () { return passCard(v); }, act: function (a, val, el) { return limitsAct(v, a, val, el); },
      copy: function (el) { limitsCopy(v, el); }, csv: function (el) { limitsCsv(v, el); }, say: function () { return limitsSay(v); }};
    var h = '<section class="card setup-card" id="setup-table" data-table="limits"><h2>' + (view === 'pass' ? 'How close each limit is, pass by pass' : 'How close each limit is') + '</h2>' +
      viewSwitch(v, view) + (v.rows_caveat ? '<p class="small soft rowscav">' + esc(v.rows_caveat) + '</p>' : '') + howTo(v.how_to_read, v.how_to_read_points, 'limits', 'How close each limit is') + flatLine(v.flat_rolls) + limitsTools(v, view) + limitsActive(v) + pinLine(v);
    if (view === 'pass') { h += passPart(v); }
    else if (view === 'route') { h += routePart(v, true) + oneSidedHtml(v, null); }
    else if (!narrowView()) { h += '<h3 class="vhead">The whole route</h3>' + routePart(v, false) + '<h3 class="vhead">Pass by pass</h3>' + passPart(v); }
    else { h += limitsTabs() + '<div id="vpanel" role="tabpanel" aria-labelledby="vtab-' + (S.limitsTab === 'pass' ? 'pass' : 'route') + '">' + (S.limitsTab === 'pass' ? passPart(v) : routePart(v, false) + oneSidedHtml(v, null)) + '</div>'; }
    return h + (v.computed_limits.length ? '<details class="more"><summary>Closest to a limit the tool computes itself (' + v.computed_limits.length + '): screening numbers, read apart</summary><p class="small">These limits are results of the tool\'s own models, not published or entered limits.</p><ul class="small">' +
        v.computed_limits.map(function (x) { return '<li>' + chip(x.kind, x.status_words) + ' <b>' + esc(x.short) + '</b>: ' + esc(x.text) + '</li>'; }).join('') + '</ul></details>' : '') +
      '<details class="more"><summary>How to read the two estimates, and how this check was made</summary><ul class="small">' +
      v.estimates.map(function (e) { return '<li>“' + esc(e.name) + '”: the roll model with ' + esc(e.what) + '.</li>'; }).join('') +
      '<li>' + esc(v.gauge_note) + '</li>' + v.notes.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + v.limitations.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></details></section>';
  }
  // the passes one at a time: the switcher and the selected pass's rows (today's card body)
  function passPart(v) {
    var sel = S.setupPass && v.passes.some(function (p) { return p.label === S.setupPass; }) ? S.setupPass : v.default_pass;
    var p = v.passes.filter(function (x) { return x.label === sel; })[0] || v.passes[v.passes.length - 1];
    if (!p) { return ''; }
    var pinOn = ctrlOn('limits', 'pin_pass');
    // the switcher: the route's passes in rolling order, each with the counts of its rows by kind
    // interface review package 5 (B1, E4): real tabs (the arrow keys, Home and End move between
    // them; the selected one is the tab stop), each named with its counts in the page's own
    // status words, which are its tooltip too ("7 within, 1 close, 3 outside")
    var tabs = '<div class="passtabs" role="tablist" aria-label="Checked passes">' + v.passes.map(function (x, i) {
      var on = x.label === p.label, cw = countsWords(x.counts), pin = pinOn && S.ix.pass && S.ix.pass === x.pass_id;
      return '<button type="button" role="tab" id="ptab-' + i + '" aria-controls="passpanel" tabindex="' + (on ? '0' : '-1') + '" aria-selected="' + (on ? 'true' : 'false') + '" data-pass="' + esc(x.label) + '" class="ptab' + (on ? ' on' : '') + (pin ? ' pinned' : '') + '"' +
        ' title="' + esc(x.short + ': ' + cw) + '" aria-label="' + esc(x.short + (x.is_case_pass ? ' (pass under study)' : '') + (pin ? ' (pinned)' : '') + ': ' + cw) + '">' +
        '<span class="pt">' + esc(x.short) + '</span>' +
        '<span class="pc" aria-hidden="true">' + countsHtml(x.counts) + '</span></button>';
    }).join('') + '</div>';
    var selIx = v.passes.indexOf(p);
    return tabs + '<div class="passbody" role="tabpanel" id="passpanel" aria-labelledby="ptab-' + selIx + '">' + passBodyHtml(v, p) + '</div>';
  }
  function passBodyHtml(v, p) {
    var body = '<h3 class="pname">' + esc(p.pass_name) + (p.is_case_pass ? ' <span class="tag">pass under study</span>' : '') + (p.is_last ? ' <span class="tag">last checked pass</span>' : '') + '</h3>';
    if (p.doubtful) { body += '<p class="banner">' + esc(p.doubtful) + '</p>'; }
    body += frictionHtml(p.friction);
    // issue 88: the row below carries the tag "closest on this pass"; its sentence is one click away
    body += p.closest ? '<details class="more small closestfull" data-more="closest"' + (S.openMore && S.openMore.closest ? ' open' : '') + '><summary>The closest check on this pass, in full</summary><p class="takeaway-line">' + chip(p.closest.kind, p.closest.words) + ' ' + esc(p.closest.text) + '</p></details>' : p.not_calculated ? '<p>Not calculated: ' + esc(p.not_checked) + '. Only the rows that need no roll-gap result are shown.</p>' :
      '<p>No row of this pass has a margin against an entered or published limit.</p>';
    body += '<div class="scalehead" aria-hidden="true"><span></span><span class="scl"><span>← past the limit</span><span>| limit</span><span>room left →</span></span><span></span><span></span></div>';
    // SPEC28 package 9: the rows after the filter and the sort of the table tools (the groups
    // stay unless the rows are sorted: then one list, closest margin first)
    if (limitsSorted()) {
      var all = []; p.groups.forEach(function (g) { all = all.concat(g.rows); });
      var rs = limitsRows(all);
      body += rs.length ? '<ul class="srows">' + rs.map(function (r) { return rowHtml(r); }).join('') + '</ul>' : '';
    } else {
      body += p.groups.map(function (g) { var rs = limitsRows(g.rows); return rs.length ? '<h4 class="grp">' + esc(g.title) + '</h4><ul class="srows">' + rs.map(function (r) { return rowHtml(r); }).join('') + '</ul>' : ''; }).join('');
    }
    if (limitsFiltered() && !p.groups.some(function (g) { return limitsRows(g.rows).length; })) { body += '<p class="small soft">No row of this pass is of the kind chosen.</p>'; }
    if (p.is_last && v.route_rows.length) {
      var rr = limitsRows(v.route_rows);
      if (rr.length) { body += '<h4 class="grp">The route and the final gauge</h4><ul class="srows">' + rr.map(function (r) { return rowHtml(r); }).join('') + '</ul>'; }
    }
    body += oneSidedHtml(v, p);              // SPEC30 package 12: the one-sided part of this pass
    body += thinApartHtml(p);                // SPEC29 package 18: a folded row's thin and noise lines
    body += cannotSayHtml(p.cannot_say, 'The tool cannot say more on this pass about:');
    if (p.is_last) { body += cannotSayHtml(v.route_cannot_say, 'For the route and the final gauge:'); }
    body += breakPassHtml(v, p);             // issue 95: the strip break indicators (06k_breaks.js)
    body += outputPassHtml(v, p);            // issue 95: output and drive energy (06l_output.js)
    body += afterMillPassHtml(v, p);         // issue 95: coating and final anneal (06m_aftermill.js)
    return body;
  }

  function setupTop(sum, run) {
    var v = sum.setup_view;
    var rt = v.route;
    // issue 88: at most 90 words: what was checked, the closest check of the last pass (said here
    // once), how many passes are within, close and outside, what this is and is not, and what
    // stands in for a trust level; every other text of the card is in its fold
    var h = '<div class="firstscreen"><section class="card setup-top headcard"><p class="eyebrow">Set-up check</p><h2>' + esc(v.scope_short ? v.product.name.split(' (')[0] : v.product.name) + '</h2>', more = '';
    if (v.scope_short && v.product.name.indexOf(' (') > 0) { more += '<p>' + esc(v.product.name) + '</p>'; }
    // the banners: the condition on the card, the full sentence in the fold; a card with a banner
    // keeps its budget by putting its counts there too
    var banner = v.scope_sentence || v.doubled_sentence;
    [[v.scope_short, v.scope_sentence], [v.doubled_short, v.doubled_sentence]].forEach(function (b) {
      if (!b[1]) { return; }
      h += '<p class="banner">' + esc(b[0] || b[1]) + '</p>';
      if (b[0] && b[0] !== b[1]) { more += '<p>' + esc(b[1]) + '</p>'; }
    });
    if (v.estimate_note) { more += '<div class="banner estbanner"><p>' + esc(v.estimate_note.text) + '</p>' + (v.estimate_note.thickness ? '<p>' + esc(v.estimate_note.thickness) + '</p>' : '') + '</div>'; }
    // interface review package 2 (finding 7, B3): one short sentence in bold, its conditions on
    // the line below; the full sentence stays in the report and in the table's row
    h += '<p class="headline-s text">' + chip(v.headline.kind, '') + esc(v.headline.short || v.headline.text) + '</p>';
    if (v.headline.short && (v.headline.conditions || v.default_pass)) { h += '<p class="cond hcond">' + esc((v.default_pass ? 'last checked pass' : '') + (v.default_pass && v.headline.conditions ? ', ' : '') + (v.headline.conditions || '')) + '</p>'; }
    if (v.closest_counts) {
      var counts = '<p class="also">' + esc(v.closest_counts) + '</p>';
      if (banner) { more += counts; } else { h += counts; }
    }
    h += '<p class="stmt">' + esc(v.statement) + '</p>';
    if (v.headline.route_note) { more += '<p>' + esc(v.headline.route_note) + '</p>'; }
    var routeText = 'Route: ' + esc(rt.shorts.join(' → ') || 'the pass under study') + (rt.case_pass ? ' (pass under study: ' + esc(rt.case_pass) + ')' : '') + '. Checked: ' + esc(rt.checked.join(', ')) + '.' +
      (rt.left_out.length ? ' Left out, not on this route: ' + esc(rt.left_out.join(', ')) + '.' : '') + (rt.doubled_words ? ' ' + esc(rt.doubled_words) : '') + ' The route: ' + esc(rt.rule) + '.';
    h += rt.line ? '<details class="route rtl small"><summary>' + esc(rt.line) + '</summary><p>' + routeText + '</p></details>' : '<p class="route small">' + routeText + '</p>';
    if (v.trust_line) { h += '<p class="trustline">' + esc(v.scope_short ? v.trust_short : v.trust_line) + ' <a class="noprint" href="#trust" data-jump="trust">Notes</a></p>'; }
    if (v.scope_short && v.trust_short !== v.trust_line) { more += '<p>' + esc(v.trust_line) + '</p>'; }
    if (sum.status_words && sum.status_words !== v.statement) { more += '<p>' + esc(sum.status_words) + '</p>'; }   // the report's sentence
    more += profileLine(sum, run);
    h += moreAbout(more) + '</section>';
    // the passes' marks, with one line on what they are; every row in the same form, the pass the headline names too
    h += '<section class="card passmarks"><h2>Closest entered or published limit, per checked pass</h2>' + (v.marks_line ? '<p class="small">' + esc(v.marks_line) + '</p>' : '') +
      '<ul class="sum">' + v.passes.map(function (p) {
      return '<li>' + (p.closest ? chip(p.closest.kind, p.closest.words) + '<button type="button" class="btn link" data-pass="' + esc(p.label) + '" data-goto-table="1">' + esc(p.short) + '</button> ' +
          esc(p.closest.name) + (p.closest.margin ? ': ' + esc(p.closest.margin) : '') :
        p.not_checked ? chip('no_comparison', p.not_calculated ? 'not calculated' : 'not checked') + esc(p.short) + ': ' + esc(p.not_checked) :
        chip('no_comparison', 'no margin') + esc(p.short) + ': no row has a margin against an entered or published limit') +
        (p.friction && !v.friction_line ? '<span class="fcompact">friction ' + esc(p.friction.compact) + '</span>' : '') + '</li>';
    }).join('') + '</ul>' + (v.friction_line ? '<p class="fcompact fcall">' + esc(v.friction_line) + '</p>' : '') +
      '<details class="marks small"><summary>What the marks mean</summary><p class="legend2">' + v.legend.map(function (l) { return chip(l.kind, l.words); }).join(' ') + '</p></details></section></div>';
    return h;
  }

  // ------------------------------------------------------------------ Part B
  function offerCard(sum, run) {
    var o = sum.sensitivity_offer;
    if (!o) { return ''; }
    // its run already exists (newest first): computed, or being computed; linked, not offered
    var done = (S.sensRuns || []).filter(function (r) { return r.status === 'done'; })[0];
    var going = (S.sensRuns || []).filter(function (r) { return r.status === 'queued' || r.status === 'running'; })[0];
    if (done || going) {
      return '<section class="card setup-card offer" id="setup-offer"><h2>What moves it, and how far each setting can go</h2>' +
        '<p class="takeaway-line">' + (done ? 'Computed: it is its own run, made from this one.' : 'Being computed now, as its own run made from this one.') + '</p>' +
        '<p><button type="button" class="btn primary" data-open-run="' + esc((done || going).id) + '">' + (done ? 'Open "What moves it"' : 'Show its progress') + '</button></p></section>';
    }
    if (o.short) {
      return '<section class="card setup-card offer" id="setup-offer"><h2>What moves it, and how far each setting can go</h2>' +
        '<p class="takeaway-line">Not computed yet. ' + esc(o.short) + '</p>' +
        '<p><button type="button" class="btn primary" data-sens="' + esc(run.id) + '">' + esc(o.button) + '</button> <span class="small soft">or leave it: the table above stands on its own.</span></p>' +
        '<details class="more"><summary>How it is computed</summary><p class="small">' + esc(o.text) + '</p></details></section>';
    }
    return '<section class="card setup-card offer" id="setup-offer"><h2>What moves it, and how far each setting can go</h2>' +
      '<p class="takeaway-line">Not computed yet: it is its own step, because it takes minutes.</p><p>' + esc(o.text) + '</p>' +
      '<p><button type="button" class="btn primary" data-sens="' + esc(run.id) + '">' + esc(o.button) + '</button> <span class="small soft">or leave it: the table above stands on its own.</span></p></section>';
  }
  function arrowSvg(a) {
    if (a === 'none') { return '<span class="arrow none" data-arrow="none" aria-hidden="true">–</span>'; }
    return '<svg class="arrow ' + a + '" data-arrow="' + a + '" viewBox="0 0 14 14" width="14" height="14" aria-hidden="true">' +
      (a === 'up' ? '<path d="M7 1.5 12.5 9H9v3.5H5V9H1.5z"/>' : '<path d="M7 12.5 1.5 5H5V1.5h4V5h3.5z"/>') + '</svg>';
  }
  function moveBar(x) {
    if (!isNum(x.change) || x.change === 0) { return ''; }
    var mid = 60, ln = (mid - 3) * x.share, a = x.change > 0 ? mid : mid - ln;
    return '<svg class="mvbar" viewBox="0 0 120 12" aria-hidden="true"><rect class="' + (x.change > 0 ? 'more' : 'less') + '" x="' + a.toFixed(1) + '" y="1" width="' + ln.toFixed(1) + '" height="10"/><path class="lim" d="M60 0V12"/></svg>';
  }
  var ENDS = {shown: false};
  function endsRef() {
    return '<p class="small soft endsref">' + 'Two ends of friction, each an assumption of the tool: see <a href="#friction-ends" data-jump="friction-ends">the box above</a>.</p>';
  }
  // issue 88, family 7: the fold of a statement or of a card's head
  function sensFold(key, title, about, lines) {
    if (!lines || !lines.length) { return ''; }
    key = 'sens_' + key;
    return '<details class="rdet sfold" data-more="' + esc(key) + '"' + (S.openMore && S.openMore[key] ? ' open' : '') + '><summary>' + esc(title) + '<span class="sr">: ' + esc(about) + '</span></summary>' +
      lines.map(function (t) { return '<p>' + esc(t) + '</p>'; }).join('') + '</details>';
  }
  function sensTags(ts) { return (ts || []).map(function (t) { return ' <span class="tag' + (t.indexOf('changes the ') === 0 ? ' chg' : '') + '">' + esc(t) + '</span>'; }).join(''); }
  function outsideItem(a) {
    if (!a.short) { return '<li>' + chip(a.kind, a.status_words) + ' <b>' + esc(a.name) + '</b>: ' + esc(a.how) + '</li>'; }
    return '<li>' + chip(a.kind, a.status_words) + ' <b>' + esc(a.name) + '</b>' + a.short.map(function (s) {
      return '<p class="sline"><span class="sfirst">' + esc(s.line) + '</span>' + sensTags(s.tags) + '</p>' + (s.first ? '<p class="cond">' + esc(s.first) + '</p>' : '');
    }).join('') + sensFold('out_' + a.name, 'details', a.name, a.fold) + '</li>';
  }
  function moveWords(m, x) {
    var s = x.short;
    if (!s) {
      return 'Raising <b>' + esc(x.setting) + '</b> by ' + esc(x.step) + (x.end_words ? ' (' + esc(x.end_words) + ')' : '') + ': <b class="dir-' + x.arrow + '">' + esc(x.words) + '</b>' + (x.amount ? ', ' + esc(x.amount) : '') +
        '<span class="cond">' + esc(x.note) + '</span>';
    }
    return '<span class="sfirst">Raising <b>' + esc(s.setting) + '</b> by ' + esc(s.step) + ': ' + esc(s.margin_name) + ', ' + (s.amount ? esc(s.amount) + ' ' : '') + '<b class="dir-' + x.arrow + '">' + esc(s.effect) + '</b>' + (s.side ? ', ' + esc(s.side) : '') + '.</span>' + sensTags(s.tags) +
      sensFold('mv_' + m.pass_id + '_' + m.id + '_' + x.id, 'details', s.line, x.fold);
  }
  function apartHtml(m) {
    if (!m.apart.length) { return ''; }
    return '<details class="apart"><summary>Settings that do not move it here</summary>' + (m.apart_lists ? m.apart_lists.map(function (g) {
      return '<p class="cond">' + esc(g.title) + '</p><ul class="small">' + g.items.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>';
    }).join('') : '<p class="cond">' + esc(m.apart.join('; ')) + '.</p>') + '</details>';
  }
  function frictionBox(st) {
    if (!st.friction_ends) { return ''; }
    if (ENDS.shown) { return endsRef(); }
    ENDS.shown = true;
    // issue 88, family 7: one line at the head of the card, all that is known of the ends in its fold
    if (st.friction_ends_short) {
      return '<div class="ends" id="friction-ends"><p><strong>' + esc(st.friction_ends_heading) + '</strong> ' + esc(st.friction_ends_short) + '</p>' +
        sensFold('ends', 'What is known of friction against speed', 'the friction ends', st.friction_ends_lines) + '</div>';
    }
    return '<div class="ends" id="friction-ends"><p><strong>' + esc(st.friction_ends_heading || 'Two ends, each an assumption of the tool.') + '</strong> ' + esc(st.friction_ends) + '</p></div>';
  }
  function movesCard(sv) {
    var h = '<section class="card setup-card" id="setup-moves"><h2>What moves the closest limits</h2>' + (sv.moves_caveat ? '<p class="small soft">' + esc(sv.moves_caveat) + '</p>' : '<p class="small soft">' + esc(sv.intro) + '</p>');
    sv.statements.forEach(function (st) {
      if (st.already_outside.length) {
        h += '<h3>On ' + esc(st.pass_name) + ', already outside at the operating point</h3><ul class="outlist">' + st.already_outside.map(outsideItem).join('') + '</ul>';
      }
      h += frictionBox(st);
    });
    h += howTo(sv.moves_how_to_read, sv.moves_how_to_read_points, 'moves', 'What moves the closest limits');
    // SPEC28 package 9 (T6): sort by the effect, keep one setting (06f_tables.js)
    var ms = movesState(sv), hidden = 0;
    TBL.moves = {draw: function () { ENDS.shown = true; return movesBlock(sv); }, act: function (a, val) {
      if (a === 'msort') { ms.st.sort = ms.st.sort === val ? null : val; } else if (a === 'setting') { ms.st.filter.setting = ms.st.filter.setting === val ? null : val; } else { return false; }
      tableRedraw('moves', '[data-tc="moves"][data-act="' + a + '"][data-v="' + val + '"]'); return true; },
      say: function () { var s2 = movesState(sv); return s2.pick ? 'Showing only ' + s2.names[s2.pick] + '.' : 'Every setting shown.'; }};
    h += '<div class="tblock" data-table="moves">' + movesTools(sv, ms);
    sv.moves.forEach(function (g) {
      var items = g.items.filter(function (m) { return !ms.pick || movesBy(m, ms).length; });
      hidden += g.items.length - items.length;
      if (!items.length) { return; }
      h += '<h3 class="grp">' + esc(g.title) + '</h3>';
      items.forEach(function (m) {
        h += '<div class="mv"><p class="mvh">' + chip(m.kind, m.status_words) + ' <b>' + esc(m.name) + '</b> on ' + esc(m.short) + (m.margin ? '<span class="cond">' + esc(m.margin) + '</span>' : '') + '</p><ul class="mvl">' +
          movesBy(m, ms).map(function (x) {
            return '<li><span class="mvg">' + arrowSvg(x.arrow) + moveBar(x) + '</span><div class="mvw">' + moveWords(m, x) + '</div></li>';
          }).join('') + (m.moved_by.length ? '' : '<li>No setting of the list moves it.</li>') + '</ul>' +
          apartHtml(m) + '</div>';
      });
    });
    if (hidden) { h += '<p class="small soft">' + hidden + ' margin' + (hidden > 1 ? 's are' : ' is') + ' not moved by ' + esc(ms.names[ms.pick]) + '.</p>'; }
    return h + '</div>' + (sv.moves_caveat ? sensFold('how', 'How this was computed', 'What moves the closest limits', [sv.intro]) : '') + '</section>';
  }
  // the block of the moves card that its controls redraw
  function movesBlock(sv) {
    var html = movesCard(sv), i = html.indexOf('<div class="tblock" data-table="moves">');
    var end = html.lastIndexOf('<details class="rdet sfold" data-more="sens_how"');
    return html.slice(i, end > i ? end : html.length - '</section>'.length);
  }
  var WB = {w: 240, h: 26, x0: 8, x1: 232};
  function windowBar(row) {
    var b = row.bar;
    if (!b) { return ''; }
    var pts = [b.low, b.high, b.value];
    row.directions.forEach(function (d) { if (d.segment) { var sg = d.dir === 'up' ? 1 : -1; pts.push(b.value + sg * d.segment.near, b.value + sg * d.segment.far); } });
    var lo = Math.min.apply(null, pts), hi = Math.max.apply(null, pts);
    if (!(hi > lo)) { return ''; }
    function X(t) { return WB.x0 + (WB.x1 - WB.x0) * (t - lo) / (hi - lo); }
    // package 5 (B4): the bar takes the block's full width (stretched across; its lines keep
    // their width)
    var s = '<svg class="wbar2" viewBox="0 0 ' + WB.w + ' ' + WB.h + '" preserveAspectRatio="none" role="img" aria-label="' + esc('range searched ' + b.low_words + ' to ' + b.high_words + ', now ' + b.value_words) + '">' +
      '<rect class="track" x="' + X(b.low).toFixed(1) + '" y="11" width="' + (X(b.high) - X(b.low)).toFixed(1) + '" height="4"/>';
    row.directions.forEach(function (d) {
      var g = d.segment; if (!g) { return; }
      var sg = d.dir === 'up' ? 1 : -1, a = X(b.value), e = X(b.value + sg * g.near);
      s += '<rect class="seg ' + g.kind + '" data-dir="' + d.dir + '" data-kind="' + g.kind + '" x="' + Math.min(a, e).toFixed(1) + '" y="8" width="' + Math.abs(e - a).toFixed(1) + '" height="10"/>';
      if (g.kind === 'bracket' && g.far > g.near) { var e2 = X(b.value + sg * g.far); s += '<rect class="seg bracket2" data-dir="' + d.dir + '" data-kind="bracket_unknown" x="' + Math.min(e, e2).toFixed(1) + '" y="8" width="' + Math.abs(e2 - e).toFixed(1) + '" height="10"/>'; }
      if (g.kind === 'end') { s += '<path class="stop" vector-effect="non-scaling-stroke" d="M' + e.toFixed(1) + ' 3V23"/>'; }
    });
    return s + '<path class="now" vector-effect="non-scaling-stroke" d="M' + X(b.value).toFixed(1) + ' 2V24"/></svg><span class="wscale small soft"><span>' + esc(b.low_words) + '</span><span>' + esc(b.high_words) + '</span></span>';
  }
  function windowRow(row, two) {
    var dirs = row.directions.slice().sort(function (a, b) { return a.dir === 'down' ? -1 : 1; });
    return '<div class="wrow">' + (two ? '<p class="endname">' + esc(row.end_words) + '</p>' + (row.end_note ? '<p class="small soft">' + esc(row.end_note) + '</p>' : '') : '') + '<div class="wfig">' + windowBar(row) + '</div><ul class="wdirs">' +
      dirs.map(function (d) {
        return '<li><span class="dir">' + (d.dir === 'up' ? '↑ up' : '↓ down') + '</span> ' + wchip(d.mark, d.status_words) + ' <span>' + esc(d.amount) + '</span>' +
          (d.ends_it && d.status !== 'NO_LINK_IN_MODEL' && d.status !== 'NO_MARGIN_USED_UP_IN_RANGE' ? '<span class="cond">ended by: ' + esc(d.ends_it) + '</span>' : '') +
          (d.only_no_effect ? '<span class="cond">the change is below what the model resolves</span>' : '') + '</li>';
      }).join('') + '</ul></div>';
  }
  function windowsCard(sv) {
    var short = !!sv.windows_caveat;       // issue 88, family 7: the caveats once, here
    var h = '<section class="card setup-card" id="setup-windows"><h2>How far each setting can go</h2>' + (short ? '<p class="small soft endsref">' + esc(sv.windows_caveat) + (ENDS.shown && sv.windows.some(function (p) { return p.settings.some(function (s) { return s.two_ends; }); }) ?
      ' ' + esc(sv.windows_ends) + ' <a href="#friction-ends" data-jump="friction-ends">the friction ends above</a>.' : '') + '</p>' : '') + howTo(sv.windows_how_to_read, sv.windows_how_to_read_points, 'windows', 'How far each setting can go');
    sv.windows.forEach(function (p) {
      if (p.already_outside.length) {
        h += '<p class="wout">' + wchip('w-out', 'others already outside') + ' On ' + esc(p.pass_name) + ', already outside at the operating point: ' + esc(p.already_outside.join('; ')) + (short ? '. The windows leave them out.</p>' : '. Every window below is among the other margins, ended only by a margin against an entered or published limit.</p>');
      }
      var st = sv.statements.filter(function (x) { return x.label === p.label; })[0];
      if (st && p.settings.some(function (s) { return s.two_ends; }) && !(short && ENDS.shown)) { h += frictionBox(st); }
      // SPEC28 package 9 (T5): sort by room, "ends inside the range", one friction end
      var w = windowsState(p);
      TBL.windows = {draw: function () { return windowsBlock(sv, p); }, say: function () { var w2 = windowsState(p); return w2.list.length + ' of ' + p.settings.length + ' settings shown.'; }};
      h += windowsBlock(sv, p, w);
    });
    h += '<details class="more"><summary>What the window marks mean</summary><ul class="small wlg">' + sv.window_legend.map(function (l) { return '<li>' + wchip(l.mark, l.words) + ' ' + esc(l.meaning) + '.</li>'; }).join('') + (short ? '<li>Every window is among the other margins, ended only by a margin against an entered or published limit.</li>' : '') + '</ul></details>';
    if (sv.speed_terms.length || sv.limitations.length) {
      h += '<details class="more"><summary>The speed term of the gauge budget, and the limits of this step</summary><ul class="small">' + sv.speed_terms.concat(sv.limitations).map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></details>';
    }
    return h + '</section>';
  }
  function windowsBlock(sv, p, w) {
    w = w || windowsState(p);
    var h = '<div class="tblock" data-table="windows">' + windowsTools(sv, p, w);
    h += '<div class="wsets">' + w.list.map(function (s) {
        if (s.not_available) { return '<div class="wset na"><p class="wsh"><b>' + esc(s.words.charAt(0).toUpperCase() + s.words.slice(1)) + '</b></p><p class="small soft">Not moved: ' + esc(s.not_available) + '.</p></div>'; }
        var rows = w.end && s.two_ends ? s.rows.filter(function (r) { return r.end === w.end; }) : s.rows;
        return '<div class="wset"><p class="wsh"><b>' + esc(s.words.charAt(0).toUpperCase() + s.words.slice(1)) + '</b>' + (s.qualifier ? ' <span class="soft small">(' + esc(s.qualifier) + ')</span>' : '') + (s.now ? ' <span class="now">now ' + esc(s.now) + '</span>' : '') + (s.tag ? sensTags([s.tag]) : '') + '</p>' +
          (s.two_ends && rows.length > 1 && !sv.windows_caveat ? '<p class="small soft">' + esc(s.ends_note || 'Two ends, one row each: the tool\'s two assumptions on friction (see the box above). Read them together.') + '</p>' : '') +
          rows.map(function (r) { return windowRow(r, s.two_ends); }).join('') + '<p class="small soft">Range searched: ' + esc(s.range_from) + '.</p></div>';
      }).join('') + '</div>';
    h += '<details class="more"><summary>The full sentence for each setting (' + p.sentences.length + ')</summary><ul class="small">' + (p.sentence_lines || p.sentences.map(function (t) { return [t]; })).map(function (ls) { return '<li>' + ls.map(function (t, i) { return i ? '<p>' + esc(t) + '</p>' : esc(t); }).join('') + '</li>'; }).join('') + '</ul></details>';
    return h + '</div>';
  }

  function renderSetupResult(st) {
    var sum = st.summary, run = st.run, v = sum.setup_view;
    ecDisposeAll();                       // SPEC28 package 10: no instance outlives its drawing
    S.summary = sum;
    S.resultGeometry = null;
    setTopbar('setup');
    resetGloss();
    ENDS.shown = false;
    var sv0 = sum.setup_sensitivity_view, av = sum.along_coil_view;
    var bar = [['setup-table', 'Table']];
    if (v.available && sv0 && sv0.available) { bar.push(['setup-moves', 'What moves it']); }
    else if (v.available && run.kind !== 'sensitivity' && sum.sensitivity_offer) { bar.push(['setup-offer', 'What moves it']); }
    if (v.available && av && av.available) { bar.push(['along-coil', 'Along the coil']); }
    var rv = sum.setup_recipe_view;
    if (v.available && rv && rv.available) { bar.splice(0, 0, ['recipe-passes', 'Proposed passes']); }
    // issue 88: chips to the computed blocks after the limits (06k_breaks.js, 06l_output.js)
    if (v.available && v.break_indicators) { bar.push(['break-indicators', 'Strip break indicators']); }
    if (v.available && v.output_energy) { bar.push(['output-energy', 'Output and drive energy']); }
    bar.push(['trust', 'Trust']);
    var h = '<div class="wrap setup-result result">' + (v.available ? resultBar(bar, run) : '');
    // SPEC28 5.2: the result is drawn part by part; a part that fails is a small card in its
    // place ("This part could not be drawn: …") and the rest is drawn as it is
    function part(title, fn) { var keep = h; try { fn(); } catch (err) { h = keep + partFailed(title, err); } }
    h += failedParts(sum);
    if (!v.available && v.part_failed) {        // issue 100: the table alone could not be drawn
      part('Along the coil', function () { h = h + alongCard(sum); });
    } else if (!v.available) {
      h += '<section class="card errorbox"><h2>The set-up check could not be shown</h2><p>' + esc(v.reason) + '</p></section>';
    } else {
      h += m3dPairOpen(sum);              // issue 97: the frame and the card only with the 3D view on
      part('Set-up check', function () { h += setupTop(sum, run); });
      part('On the mill', function () { h += m3dsCard(sum); });
      // SPEC27 package 7: the proposed passes above the per-pass tables (one part: drawn together)
      part(rv && rv.available ? 'The proposed passes, and how close each limit is' : 'How close each limit is', function () { h += recipeCard(sum) + passCard(v); });
      h += m3dPairClose(sum);
      // SPEC29 package 18: the doubled last pass, an estimate, under the per-pass tables
      if (v.doubled_part) { part(v.doubled_part.title, function () { h += doubledCard(v); }); }
      // SPEC30 package 11: the waits between the passes, only when they are entered (06j_waits.js)
      if (sum.between_passes_view && sum.between_passes_view.available) { part(sum.between_passes_view.title, function () { h += betweenCard(sum); }); }
      var sv = sum.setup_sensitivity_view;
      if (sv && sv.available) {
        part('What moves the closest limits', function () { h += movesCard(sv); });
        part('How far each setting can go', function () { h += windowsCard(sv); });
      }
      else if (run.kind === 'sensitivity' && sv && !sv.available) { h += '<section class="card"><h2>What moves it</h2><p>' + esc(sv.reason) + '</p></section>'; }
      else { part('What moves it, and how far each setting can go', function () { h += offerCard(sum, run); }); }
      part('Along the coil', function () {
        h += alongCard(sum);                    // SPEC25 package 9: after the existing cards
      });
    }
    part('How far to trust this', function () {
      h += '<section class="card" id="trust"><h2>How far to trust this</h2><p class="howto">How to read this: what the tool noticed about this case, and what it never does.</p>' +
        notesHtml(sum) + sprayBandsHtml(sum.spray_bands) + '<h3>Always true</h3><ul class="small">' + sum.limitations.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></section>';
    });
    part('Take it with you', function () {
      h += '<section class="card noprint"><h2>Take it with you</h2><div class="takeaway">' +
        (run.report_available !== false ? '<button type="button" class="btn" data-report="' + run.id + '">Open the full engineering report</button>' : '') +
        '<button type="button" class="btn" data-download="case.json">Download the case file</button><button type="button" class="btn" data-download="result.json">Download the result</button>' +
        '<button type="button" class="btn" data-print="' + run.id + '">Print a one-page summary</button>' +
        (run.base_run_id && !run.base_deleted ? '<button type="button" class="btn" data-open-run="' + esc(run.base_run_id) + '">Back to the table without it</button>' : '') +
        '<button type="button" class="btn" data-back-input="1">Change the answers</button>' + deleteButton(run) + '</div>' +
        (run.base_run_id && run.base_deleted ? '<p class="small soft">Made from a run that was deleted since.</p>' : '') + '<div id="delslot"></div></section>';
    });
    h += '</div>';
    app.innerHTML = h;
    barFade();
    chartStops();
    if (fitDrawings()) { renderSetupResult(st); return; }
    ecMount(app);
  }
