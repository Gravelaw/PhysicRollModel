  // ------------------------------------------------------------------ thin gauges (SPEC29 package 18)
  // The set-up result's thin-gauge lines (the model row: the floor and roll-gap line, the force
  // records, the fold "At two friction values"), the gauge-noise line of the thickness row, the
  // part "The doubled pass, estimated as one strip of twice the gauge", the recipe's doubled
  // row and pinhole lines, and the spray coefficient's reference bands. Every word and number
  // comes from band_plain (R4): nothing is scaled, rounded or compared here.
  function thinPairHtml(pr, key) {
    if (!pr) { return ''; }
    var open = S.openMore && S.openMore[key];
    var head = ['Friction', 'Roll force', 'Model', 'Mark'];
    var rows = pr.rows.map(function (r) {
      return '<tr class="' + (r.is_case ? 'tcase' : '') + '"><td data-label="' + esc(head[0]) + '"><span class="mark" tabindex="0" data-tip="' + esc(r.tip) + '">' + esc(r.friction) + '</span> <span class="small soft">' + esc(r.role_words) + '</span></td>' +
        '<td data-label="' + esc(head[1]) + '">' + esc(r.force) + '</td><td data-label="' + esc(head[2]) + '">' + esc(r.model || r.reason) + '</td>' +
        '<td data-label="' + esc(head[3]) + '">' + chip(r.kind, r.mark) + '</td></tr>';
    }).join('');
    return '<details class="tpair" data-more="' + esc(key) + '"' + (open ? ' open' : '') + '><summary>' + esc(pr.title) + '</summary>' +
      '<p class="small">' + esc(pr.lead) + '</p>' +
      '<div class="actabw"><table class="actab tpairtab"><thead><tr>' + head.map(function (x) { return '<th scope="col">' + esc(x) + '</th>'; }).join('') + '</tr></thead><tbody>' + rows + '</tbody></table></div>' +
      (pr.conclusion ? '<p class="tconc">' + esc(pr.conclusion) + '</p>' : '') +
      (pr.not_used ? '<p class="small">' + chip('not_assessed', 'not used') + ' ' + esc(pr.not_used.charAt(0).toUpperCase() + pr.not_used.slice(1)) + '.</p>' : '') +
      (pr.stone ? '<p class="small soft">' + esc(pr.stone.text) + '</p>' : '') + '</details>';
  }
  // the lines of the model row: one short line (floor, roll-gap source, not used), the force
  // records line, and the friction fold of a thin pass
  function thinRowHtml(t, pid) {
    if (!t || !(t.line || t.records || t.pair)) { return ''; }
    return '<div class="thin">' + (t.line ? '<p class="tl1">' + esc(t.line) + '</p>' : '') +
      (t.records ? '<p class="tl2">' + esc(t.records.text) + '</p>' : '') + thinPairHtml(t.pair, 'tpair:' + (pid || '')) + '</div>';
  }
  function noiseHtml(n) { return n ? '<p class="noise small">' + esc(n.text) + '</p>' : ''; }
  // a pass whose model row or thickness row is folded into "cannot say": its lines on the pass
  function thinApartHtml(p) {
    var h = '';
    if (p.thin_apart) { h += '<h4 class="grp">Roll-gap model and gauge floor</h4>' + thinRowHtml(p.thin_apart, p.pass_id); }
    if (p.noise_apart) { h += '<h4 class="grp">The gauge</h4>' + noiseHtml(p.noise_apart); }
    return h;
  }

  // ------------------------------------------------------------------ the doubled pass, an estimate
  function doubledCard(v) {
    var d = v.doubled_part;
    if (!d) { return ''; }
    var h = '<section class="card setup-card doubled" id="setup-doubled"><h2>' + esc(d.title) + '</h2>';
    if (d.failed) { return h + '<p>' + esc(d.lead) + '</p></section>'; }
    h += '<p class="dgauges"><b>' + esc(d.short) + '</b> ' + esc(d.gauges) + '</p>';
    h += '<p class="banner">' + esc(d.lead.replace(/an estimate\.$/, '')) + '<span class="mark" tabindex="0" data-tip="' + esc(d.tip) + '">an estimate</span>.</p>';
    if (d.table) { h += acTable(d.table); }
    if (d.line) { h += '<p class="tl1">' + esc(d.line) + '</p>'; }
    if (d.friction_range) { h += '<p class="small">' + esc(d.friction_range) + '</p>'; }
    // a result stored before the double pass was computed on its own has no checks
    var c = d.checks;
    if (c) {
      h += '<h3 class="grp">' + esc(c.title) + '</h3>';
      if (c.reason) { h += '<p class="small">' + esc(c.reason) + '</p>'; }
      if (c.closest) { h += '<p class="tl1">' + esc(c.closest) + '</p>'; }
      if (c.rows.length) { h += '<ul class="srows">' + c.rows.map(function (r) { return rowHtml(r); }).join('') + '</ul>'; }
      h += cannotSayHtml(c.cannot_say, 'The tool cannot say more on the double pass about:');
      if (c.notes.length) { h += '<details class="more"><summary>How these checks read the two sheets</summary><ul class="small">' + c.notes.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></details>'; }
    }
    // issue 88, family 5: at most two lines above the table; the floor and the records under it
    if (d.floor || d.records) { h += '<details class="more"><summary>Gauge floor and force records</summary>' + (d.floor ? '<p class="small">' + esc(d.floor) + '</p>' : '') + (d.records ? (d.records.lines || [d.records.text]).map(function (x) { return '<p class="small">' + esc(x) + '</p>'; }).join('') : '') + '</details>'; }
    if (d.rules.length) {
      var out = d.rules.some(function (r) { return r.kind === 'outside'; });
      var open = (S.openMore && S.openMore.drules) || (out && !(S.openMore && S.openMore.drules === false));
      h += '<details class="more drules" data-more="drules"' + (open ? ' open' : '') + '><summary>' + esc(d.rules_line || 'Published practice of the doubled pass') + '</summary>' +
        '<p class="small soft">Rules that mark and never block; not counted.</p><ul class="drl">' + d.rules.map(function (r) {
          return '<li>' + chip(r.kind, r.status_words) + ' <b>' + esc(r.name) + '</b>' + (r.parts || [r.text]).map(function (t) { return '<span class="cond">' + esc(t) + '</span>'; }).join('') + (r.needs ? '<span class="cond needin">' + esc(r.needs) + '</span>' : '') + '</li>';
        }).join('') + '</ul>' + (d.rules_where ? '<p class="small soft">' + esc(d.rules_where) + '</p>' : '') + '</details>';
    }
    if (d.sheet.length) { h += '<details class="more"><summary>Per sheet, without a roll gap (' + d.sheet.length + ')</summary><ul class="small">' + d.sheet.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></details>'; }
    var more = d.not_built.map(function (t) { return 'Not built here: ' + t + '.'; }).concat(d.flags, d.details);
    if (more.length) { h += '<details class="more"><summary>What the estimate leaves out, in full</summary><ul class="small">' + more.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></details>'; }
    return h + '</section>';
  }

  // ------------------------------------------------------------------ the recipe: doubled row, pinholes
  function recipeDoubledHtml(r) {
    if (!r) { return ''; }
    return '<div class="rcdoubled"><p class="acbt">' + esc(r.title) + '</p><p><span class="mark" tabindex="0" data-tip="' + esc(r.tip) + '">' + esc(r.line) + '</span></p>' +
      (r.before ? '<p class="small">' + esc(r.before) + '</p>' : '') + '</div>';
  }
  function pinholesHtml(ph) {
    if (!ph) { return ''; }
    var h = ph.lines.length ? '<ul class="small">' + ph.lines.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>' : '';
    if (ph.context) {
      h += '<div class="ctxblk"><p class="small"><b>' + esc(ph.context.title) + '</b></p><ul class="small soft">' + ph.context.items.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></div>';
    }
    return h;
  }

  // ------------------------------------------------------------------ the spray coefficient's reference bands
  function sprayBandsHtml(sb) {
    if (!sb) { return ''; }
    var open = S.openMore && S.openMore.sbands;
    return '<details class="more sbands" data-more="sbands"' + (open ? ' open' : '') + '><summary>' + esc(sb.title) + '</summary>' +
      '<p class="small">' + esc(sb.basis) + '</p><ul class="sbl">' + sb.bands.map(function (b) {
        return '<li>' + chip(b.kind, b.position) + ' <b>' + esc(b.range) + '</b> <span class="soft">' + esc(b.basis) + '</span><span class="cond">' + esc(b.text) + '</span></li>';
      }).join('') + '</ul>' + (sb.note ? '<p class="small soft">' + esc(sb.note) + '</p>' : '') + '</details>';
  }
