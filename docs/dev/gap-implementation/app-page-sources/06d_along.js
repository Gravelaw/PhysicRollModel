  // ------------------------------------------------------------------ along the coil (SPEC25 package 9)
  // Inputs: three folds of "Your mill" on the set-up path only (outside the add-on group list).
  // Result: the card "Along the coil". Words, kinds and every number come from band_plain
  // (along_coil_view); each chart point is a value of a result row (L17), nothing is computed.
  SC_MARK.computed = '<path d="M6 1.3 10.7 6 6 10.7 1.3 6z" class="o"/>';
  function foldLineHtml(id) {
    var st = (model().setup || {})[id] || {filled: false, summary: 'not filled in'};
    return '<span class="g-state ' + (st.filled ? 'filled' : 'empty') + '"><span aria-hidden="true">' + (st.filled ? '●' : '○') + '</span> ' + esc(st.summary) + '</span>';
  }
  ['coil_run', 'between_passes', 'reel_drives', 'speed_law'].forEach(function (id) { VIEWS['fold_' + id] = function () { return foldLineHtml(id); }; });
  // SPEC30 package 11: the waits between the passes, one row per route pass after the first
  // (band_plain's bp_route, from the built case); a row keeps its wait while its pass stays in
  // the route. The answer is null while no row has a wait.
  function waitRows() {
    var route = (model().setup || {}).bp_route || [], cur = Array.isArray(val('bp_waits')) ? val('bp_waits') : [];
    return route.map(function (r) {
      var old = cur.filter(function (x) { return x && x.pass === r.label; })[0];
      return {pass: r.label, wait_before_s: old && isNum(old.wait_before_s) ? old.wait_before_s : null};
    });
  }
  VIEWS.bpwaits = function () {
    var q = Q.bp_waits, route = (model().setup || {}).bp_route || [];
    if (!q) { return ''; }
    if (!route.length) { return '<p class="small soft">The route has one pass: there is no wait to enter.</p>'; }
    var f = q.fields[1], rows = waitRows();
    return '<div class="scrollbox"><table class="listedit waitsedit"><thead><tr><th scope="col">' + esc(q.fields[0].label) + '</th><th scope="col">' + esc(f.label) + ' (' + esc(f.unit_label) + ')</th></tr></thead><tbody>' +
      rows.map(function (r, i) {
        var name = route[i].name;
        return '<tr><td class="lname wpass">' + esc(name) + '</td><td class="lf" data-label="' + esc(f.label + ' (' + f.unit_label + ')') + '"><input type="number" step="any" min="0" id="f-wait-' + i + '" data-wait="' + esc(r.pass) + '" aria-label="' + esc(f.label + ', ' + name) + '" value="' + (isNum(r.wait_before_s) ? esc(r.wait_before_s) : '') + '" placeholder="none"></td></tr>';
      }).join('') + '</tbody></table></div>';
  };
  // the coil weight's packing share, made by the check reply; shown only beside the weight it was
  // made for, and not while the field shows a refusal
  VIEWS.packshare = function () {
    var ps = (model().setup || {}).packing_share;
    return ps && ps.answer === val('ac_coil_mass') && !shownErr('ac_coil_mass') ? '<p class="small packshare">' + esc(ps.words) + '</p>' : '';
  };
  function passesChoice(q) {
    // a case file may name its passes as a list: shown as one more choice, kept as it is
    var v = val(q.id);
    if (!Array.isArray(v)) { return null; }
    var name = 'f-' + q.id;
    return '<fieldset class="chips"><legend class="sr">' + esc(qWord(q)) + '</legend>' + q.choices.map(function (c, i) {
      return '<label class="chip"><input type="radio" name="' + name + '" id="' + name + '-' + i + '" data-chip="' + q.id + '" data-v="' + esc(JSON.stringify(c.value)) + '">' + esc(c.label) + '</label>';
    }).join('') + '<label class="chip"><input type="radio" name="' + name + '" id="' + name + '-l" data-chip="' + q.id + '" data-v="' + esc(JSON.stringify(v)) + '" checked>The passes the case file names: ' + esc(v.join(', ')) + '</label></fieldset>';
  }
  function setupMillFolds() {
    return (M.setup_mill_folds || []).map(function (g) {
      var open = S.openMore && S.openMore['fold_' + g.id];
      var qs = g.questions.map(function (id) { return Q[id]; }).filter(function (q) { return q && visible(q); });
      var sub = {};
      (g.subheadings || []).forEach(function (sh) {
        var first = qs.filter(function (q) { return sh.questions.indexOf(q.id) >= 0; })[0];
        if (first) { sub[first.id] = sh.title; }
      });
      return '<details class="addons setup-targets setup-fold" data-more="fold_' + g.id + '" id="fold-' + g.id + '"' + (open ? ' open' : '') + '><summary><span class="a-title">' + esc(g.title) +
        '</span> <span data-view="fold_' + g.id + '">' + foldLineHtml(g.id) + '</span></summary><p class="help">' + gloss(g.help) + '</p>' +
        qsHtml(qs, sub) + '</details>';
    }).join('');
  }
  // the run bar's line: one short sentence for the kind of run chosen (the side panel keeps the
  // whole sentence with its caveat)
  function alongReadyLine() { var t = ((model().setup || {}).along_coil_ready_short || {})[S.profile] || ''; return t ? ' ' + t : ''; }

  // ------------------------------------------------------------------ the card's charts
  function cap(t) { return t ? t.charAt(0).toUpperCase() + t.slice(1) : ''; }

  // ------------------------------------------------------------------ the card
  function acTable(t) {
    if (!t || !t.rows.length) { return ''; }
    return '<div class="actabw"><table class="actab"><thead><tr>' + t.head.map(function (x) { return '<th scope="col">' + esc(x) + '</th>'; }).join('') + '</tr></thead><tbody>' +
      t.rows.map(function (r) { return '<tr>' + r.map(function (c, i) { return '<td data-label="' + esc(t.head[i]) + '">' + esc(c) + '</td>'; }).join('') + '</tr>'; }).join('') + '</tbody></table></div>';
  }
  function needsHtml(needs) {
    if (!needs || !needs.length) { return ''; }
    return '<ul class="acneeds">' + needs.map(function (n) {
      return '<li>Needs: “' + esc(n.wording) + '” <button type="button" class="btn link" data-goto="' + esc(n.question) + '">Go to this question</button></li>';
    }).join('') + '</ul>';
  }
  function acBlock(b) {
    return '<div class="acblk">' + (b.title ? '<p class="acbt">' + esc(b.title) + '</p>' : '') + needsHtml(b.needs) +
      (b.sentences && b.sentences.length ? '<ul class="small">' + b.sentences.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>' : '') +
      (b.table && b.table.rows.length ? '<details class="actd"><summary>The table, row by row (' + b.table.rows.length + ' rows)</summary>' + acTableBlock(b.table) + '</details>' : '') + '</div>';   // SPEC28 package 9 (T4)
  }
  function acLineHtml(l, pass) {
    var open = S.acOpen && S.acOpen[pass + ':' + l.id];
    // interface review package 2 (C1): the closed row says one fact; the whole sentence opens
    // with the row
    return '<li class="acrow r-' + l.kind + '" data-line="' + esc(l.id) + '"><details class="acdet" data-acline="' + esc(pass + ':' + l.id) + '"' + (open ? ' open' : '') + '><summary><span class="acs1">' + chip(l.kind, l.words) + '<b>' + esc(l.title) + '</b></span>' +
      '<span class="act' + (l.fact ? ' fact' : '') + '">' + esc(l.fact || l.text) + '</span></summary><div class="acbody">' + (l.fact ? (l.text_lines || [l.text]).map(function (t) { return '<p class="aclong">' + esc(t) + '</p>'; }).join('') : '') + needsHtml(l.needs) +
      (l.sentences.length ? '<ul class="small">' + l.sentences.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>' : '') +
      l.blocks.map(acBlock).join('') + '</div></details></li>';
  }
  function endsLines(v) { return (v.ends_lines && v.ends_lines.length ? v.ends_lines : [v.ends_note]).map(function (t) { return '<p class="small">' + esc(t) + '</p>'; }).join(''); }
  function alongCard(sum) {
    var v = sum.along_coil_view;
    if (!v || !v.available) { return ''; }
    var h = '<section class="card setup-card along" id="along-coil"><h2>Along the coil</h2><p class="stmt">' + esc(v.statement) + '</p>';
    if (v.failed) { return h + '<p class="banner">' + esc(v.reason) + '</p>' + oosHtml(v) + '</section>'; }
    h += recipeStatesFold(sum);              // SPEC27 package 7: the card's first fold
    h += '<p class="small soft">' + esc(v.ramp_sentence) + '</p>';
    var many = v.passes.length > 1;
    v.passes.forEach(function (p) {
      if (many) { h += '<h3 class="pname">' + esc(p.pass_name) + '</h3>'; } else { h += '<p class="small lab2">' + esc(p.pass_name) + '</p>'; }
      h += '<ul class="acl">' + p.lines.map(function (l) { return acLineHtml(l, p.label); }).join('') + '</ul>';
    });
    h += offGaugeHtml(v);                    // issue 95: the strip outside the tolerance (06l_output.js)
    h += '<p class="legend2">' + v.legend.map(function (l) { return chip(l.kind, l.words); }).join(' ') + '</p>';
    if (v.ends_note && ENDS.shown) {
      // the box is on the page already (finding 7): one line here, this card's own note folded
      h += endsRef() + '<details class="more"><summary>Friction against speed, on this card</summary>' + endsLines(v) + (v.entered_law ? '<p class="small">' + esc(v.entered_law) + '</p>' : '') + '</details>';
    } else if (v.ends_note) {
      ENDS.shown = true;
      h += '<div class="ends" id="friction-ends"><p><strong>' + esc(v.ends_heading || '') + '</strong> ' + esc(v.ends_short || v.ends_note) + '</p>' + (v.ends_short ? '<details class="rdet"><summary>What is known of friction against speed</summary>' + endsLines(v) + '</details>' : '') + (v.entered_law ? '<p>' + esc(v.entered_law) + '</p>' : '') + '</div>';
    }
    // SPEC28 package 10: the charts are drawn by the ECharts adapter (06g_echarts.js) from their
    // descriptions; the time charts of one pass share a read-out (group); a chart not formed keeps
    // its sentence. Summaries stored before package 8 carry no description: today's drawing.
    v.passes.forEach(function (p, pi) {
      var c = p.charts, pre = many ? p.short + ': ' : '', grp = 'along-' + pi;
      var described = function (e) { return !!(e && e.chart_id && e.series); };
      if (c.timeline) {
        h += '<h3 class="acch">' + esc(pre + v.chart_titles.timeline) + '</h3>' + howTo(v.how_to_read.timeline, (v.how_to_read_points || {}).timeline, 'timeline' + pi, pre + v.chart_titles.timeline) +
          (described(c.timeline) ? ecAlong(c.timeline, 'timeline', grp) : ecNoChart());
      }
      if (c.crown.length) {
        h += '<h3 class="acch">' + esc(pre + v.chart_titles.crown) + '</h3>' + howTo(v.how_to_read.crown, (v.how_to_read_points || {}).crown, 'crown' + pi, pre + v.chart_titles.crown) + c.crown.map(function (e) {
          if (!e.formed) { return '<p class="acnot"><b>' + esc(cap(e.end_words)) + '</b>: not formed, not drawn: ' + esc(e.reason) + '.</p>'; }
          if (!described(e)) { return ecNoChart(); }
          return '<div class="acfig" data-chart="crown" data-end="' + esc(e.end) + '"><p class="acbt">' + esc(cap(e.end_words)) + '</p>' + ecAlong(e, 'crown', grp) +
            (e.range_stated.length ? '<p class="small soft">' + esc(e.range_stated.join(' ')) + '</p>' : '') + '</div>';
        }).join('');
      }
      if (c.tail.length) {
        h += '<h3 class="acch">' + esc(pre + v.chart_titles.tail) + '</h3>' + howTo(v.how_to_read.tail, (v.how_to_read_points || {}).tail, 'tail' + pi, pre + v.chart_titles.tail) + c.tail.map(function (e) {
          if (!e.formed) { return '<p class="acnot"><b>' + esc(cap(e.end_words)) + '</b>: not drawn, ' + esc(e.reason) + '.</p>'; }
          if (!described(e)) { return ecNoChart(); }
          return '<div class="acfig" data-chart="tail" data-end="' + esc(e.end) + '"><p class="acbt">' + esc(cap(e.end_words)) + '</p>' + ecAlong(e, 'tail', null) + '</div>';
        }).join('');
      }
    });
    h += '<details class="more"><summary>The values the coil run used, and the limits of this part</summary><ul class="small">' + v.inputs.concat(v.film ? [v.film] : []).concat(v.limitations).map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></details>';
    return h + oosHtml(v) + '</section>';
  }
  function oosHtml(v) {
    return '<div class="oos" id="along-oos"><p class="lab2">Not covered along the coil:</p><ul class="small">' + v.out_of_scope.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></div>';
  }
