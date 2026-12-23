  // ------------------------------------------------------------------ the recipe (SPEC27 package 7)
  // Inputs: on the set-up path, "Where the passes come from" (use my passes / propose passes for
  // me) above the route, with the stock and product gauges, the transfer gauges and the fold "How
  // the tool chooses"; in "Your mill", the fold "Your recipe values". Result: the card "The
  // proposed passes" and the fold "The recipe, state by state" of "Along the coil". Words, kinds
  // and every number come from band_plain (recipe_view, recipe_states_view); each chart point is a
  // value of a result row (L17), nothing is computed here.
  SC_MARK.no_model = '<circle cx="6" cy="6" r="4.6" class="o d"/><path d="M3.4 8.6 8.6 3.4" class="k2"/>';
  function isPropose() { return isSetup() && val('recipe_mode') === 'propose'; }
  function recipeFold(id) { return (M.recipe_folds || []).filter(function (g) { return g.id === id; })[0]; }
  function recipeFoldLine(id) {
    var st = (model().setup || {})[id] || {filled: false, summary: 'not filled in'};
    return '<span class="g-state ' + (st.filled ? 'filled' : 'empty') + '"><span aria-hidden="true">' + (st.filled ? '●' : '○') + '</span> ' + esc(st.summary) + '</span>';
  }
  ['recipe_choose', 'recipe_values'].forEach(function (id) { VIEWS['fold_' + id] = function () { return recipeFoldLine(id); }; });
  function recipeFoldHtml(id) {
    var g = recipeFold(id);
    if (!g) { return ''; }
    var open = S.openMore && S.openMore['fold_' + g.id];
    var qs = g.questions.map(function (k) { return Q[k]; }).filter(function (q) { return q && visible(q); });
    if (!qs.length) { return ''; }
    var sub = {};
    (g.subheadings || []).forEach(function (sh) {
      var first = qs.filter(function (q) { return sh.questions.indexOf(q.id) >= 0; })[0];
      if (first) { sub[first.id] = sh.title; }
    });
    return '<details class="addons setup-targets setup-fold" data-more="fold_' + g.id + '" id="fold-' + g.id + '"' + (open ? ' open' : '') + '><summary><span class="a-title">' + esc(g.title) +
      '</span> <span data-view="fold_' + g.id + '">' + recipeFoldLine(g.id) + '</span></summary><p class="help">' + gloss(g.help) + '</p>' +
      qsHtml(qs, sub) + '</details>';
  }
  // the product gauge: "from the product" while the value is the one filled in from the catalogue
  VIEWS.recipegauge = function () {
    var g = (model().setup || {}).recipe_gauge;
    var fl = (model().setup || {}).recipe_floor;    // SPEC29 package 18: a gauge covered with a mark
    // shown only beside the gauge it was made for, and not while the field shows a refusal
    var here = fl && fl.answer === val('recipe_product_gauge') && !shownErr('recipe_product_gauge');
    var mark = here && fl.mark ? '<p class="small floormark"><span class="badge est">covered with a mark</span> ' + esc(fl.mark) + '</p>' :
      here && fl.note ? '<p class="small soft floormark">' + esc(fl.note) + '</p>' : '';
    if (S.answers.origins.recipe_product_gauge === 'product' && isNum(val('recipe_product_gauge'))) {
      return '<p class="small"><span class="badge fromprod">from the product</span> Type your order\'s gauge to replace it.</p>' + mark;
    }
    return mark + (g && g.gauge_m === null && g.words && !isNum(val('recipe_product_gauge')) ? '<p class="small soft">' + esc(g.words) + '</p>' : '');
  };
  // the choice above the route: "Use my passes" is today's way (a "Don't know" there is it too)
  function recipeChoiceHtml() {
    var q = Q.recipe_mode;
    if (!q) { return ''; }
    var h = '<div class="q recipe-choice" id="f-q-recipe_mode" data-q="recipe_mode"><p class="w" id="f-l-recipe_mode">' + esc(qWord(q)) + '</p>' +
      '<p class="help" id="f-h-recipe_mode">' + esc(qHelp(q)) + '</p>' + chipGroup(q, FORM, q.choices, val('recipe_mode') || 'mine', null) +
      '<div class="err" role="alert">' + esc(shownErr('recipe_mode')) + '</div></div>';
    if (!isPropose()) { return h; }
    h += '<div class="recipe-in">';
    ['recipe_stock', 'recipe_product_gauge', 'recipe_transfer'].forEach(function (id) {
      if (!Q[id] || !visible(Q[id])) { return; }
      h += renderQ(Q[id]);
      if (id === 'recipe_product_gauge') { h += '<div data-view="recipegauge">' + VIEWS.recipegauge() + '</div>'; }
    });
    return h + recipeFoldHtml('recipe_choose') + '</div>';
  }
  function recipeReadyLine() { var t = ((model().setup || {}).recipe_ready_short || {})[S.profile] || ''; return t ? ' ' + t : ''; }

  // ------------------------------------------------------------------ the card "The proposed passes"
  function rcLog(v) { return Math.log(v) / Math.LN10; }
  function rcTicks(lo, hi) {
    var out = [];
    for (var e = Math.floor(rcLog(lo)) - 1; e <= Math.ceil(rcLog(hi)); e++) {
      [1, 2, 5].forEach(function (k) { var t = k * Math.pow(10, e); if (t >= lo * 0.999 && t <= hi * 1.001) { out.push(t); } });
    }
    return out;
  }
  function rcList(items) { return items && items.length ? '<ul class="small">' + items.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>' : ''; }
  function rcFold(title, inner, id) {
    if (!inner) { return ''; }
    var open = S.openMore && S.openMore[id];
    return '<details class="more rcdet" data-more="' + id + '"' + (open ? ' open' : '') + '><summary>' + esc(title) + '</summary>' + inner + '</details>';
  }
  function recipeCard(sum) {
    var v = sum.setup_recipe_view;
    if (!v || !v.available) { return ''; }
    var h = '<section class="card setup-card recipe" id="recipe-passes"><h2>' + esc(v.title) + '</h2>';
    if (!v.proposed) {
      return h + '<p>' + esc(v.sentence) + '</p>' + needsHtml(v.needs) + rcList(v.sentences) + '</section>';
    }
    h += '<p class="stmt">' + esc(v.statement) + '</p>';
    if (v.doubled) { h += '<p class="banner">' + esc(v.doubled) + '</p>'; }
    h += '<p class="rcsent">' + esc(v.sentence) + '</p>';
    // SPEC28 package 10: the ECharts adapter draws it from its description (today's drawing for
    // a summary stored before package 8)
    var binds = '<ol class="rcbinds small">' + (v.chart.proposal || []).filter(function (q) { return q.pass > 0; }).map(function (q) { return '<li><b>' + esc(q.name || '') + '</b>: ' + esc(q.label || '') + '</li>'; }).join('') + '</ol>';
    h += howTo(v.how_to_read) + (v.chart.chart_id && v.chart.series ? ecRecipe(v.chart, binds) : ecNoChart());
    h += rcList(v.more);
    h += recipeDoubledHtml(v.doubled_row);            // SPEC29 package 18 (06h_thin.js)
    h += rcFold('Why the doubled last pass is not proposed', rcList(v.doubled_lines), 'rc_doubled');
    var d = v.details || {};
    h += rcFold('The fewest passes under each set of limits', rcList(v.more_fold) + acTable(d.tiers), 'rc_tiers');
    h += rcFold('What binds, pass by pass', rcList(v.bound_lines) + (d.binds ? bindsBlock(d.binds) : ''), 'rc_binds');     // SPEC28 package 9 (T7)
    h += rcFold('The speed window of each pass, one row per friction end', acTable(d.windows), 'rc_windows');
    h += rcFold('Friction levels', d.friction ? '<p class="small">' + esc(d.friction) + '</p>' : '', 'rc_friction');
    h += rcFold('Your passes beside the proposal', rcList(v.comparison), 'rc_cmp');
    h += rcFold('How the proposal was checked', rcList(v.check), 'rc_check');
    h += rcFold('Pinholes at the product gauge', pinholesHtml(v.pinholes), 'rc_pinholes');
    return h + '</section>';
  }

  // ------------------------------------------------------------------ "The recipe, state by state"
  function rcCellTip(c) {
    return [c.tip].concat((c.plant || []).map(function (q) { return q.tip; })).filter(Boolean).join(' ');
  }
  function rcPlant(c) {
    return (c.plant || []).map(function (q) { return '<span class="rcpl">' + chip(q.kind, q.text) + '<span class="sr"> (' + esc(q.words) + ')</span></span>'; }).join('');
  }
  // a matrix cell: the first value (the other friction ends and points behind the tooltip); with
  // the friction-end switch (SPEC28 package 9, T3) the line of that end in place of "+N"
  function rcMatCell(c, col, sw) {
    var pin = sw && sw.pin === col ? ' rc-pin' : '';
    if (!c || c.kind === 'blank') { return '<td class="rc-blank' + pin + '" data-col="' + col + '"></td>'; }
    if (c.kind === 'na') { return '<td class="rc-na' + pin + '" data-col="' + col + '"><span class="sr">not applicable</span><span aria-hidden="true">·</span></td>'; }
    var tip = rcCellTip(c), pick = sw ? rcLinesFor(c, sw.end, sw.shorts) : null;
    var ls = pick || [c.lines[0] || {end: '', text: ''}], more = pick ? 0 : c.lines.length - 1;
    return '<td class="rc-' + esc(c.kind) + pin + '" data-col="' + col + '">' + (tip ? '<span class="mark rcv" tabindex="0" data-tip="' + esc(tip) + '">' : '<span class="rcv">') +
      (ls.length ? ls.map(function (first) { return (first.end ? '<span class="rcend">' + esc(first.end) + ':</span> ' : '') + esc(first.text); }).join('; ') : '<span class="soft">no line for this end</span>') + (more > 0 ? ' <span class="rcmore">+' + more + '</span>' : '') + '</span>' + rcPlant(c) + '</td>';
  }
  // a block cell (the phone): every line of the cell, with its friction end or point
  function rcBlockCell(c) {
    var tip = rcCellTip(c);
    return (tip ? '<span class="mark rcv" tabindex="0" data-tip="' + esc(tip) + '">' : '<span class="rcv">') + c.lines.map(function (l) {
      return '<span class="rcl">' + (l.end ? '<span class="rcend">' + esc(l.end) + ':</span> ' : '') + esc(l.text) + '</span>';
    }).join('') + '</span>' + rcPlant(c);
  }
  function recipeStatesFold(sum) {
    var v = sum.along_coil_view && sum.along_coil_view.recipe_states;
    if (!v || !v.available) { return ''; }
    var open = S.openMore && S.openMore.rc_states;
    var h = '<details class="more rcstates" id="recipe-states" data-more="rc_states"' + (open ? ' open' : '') + '><summary>' + esc(v.title) + ': ' + esc(v.pass_name) + '</summary>';
    // the friction ends its values are named by, a point of the fold (issue 88, family 4)
    var pts = v.how_to_read_points;
    h += howTo(v.how_to_read, pts && pts.concat(v.ends_key || []), 'rc_states', v.title);
    h += '<p class="legend2">' + v.counts.map(function (c) { return chip(c.kind, c.words); }).join(' ') + '</p>';
    if (v.ends_key && !pts) { h += '<p class="small soft">' + esc(v.ends_key) + '</p>'; }
    if (v.waits_line) { h += '<p class="small soft">' + esc(v.waits_line) + '</p>'; }   // SPEC30 package 11
    h += rcStatesBlock(v);
    if (v.comparison && v.comparison.length) { h += '<p class="acbt">Your recipe values beside the tool\'s</p>' + rcList(v.comparison); }
    h += '<details class="actd"><summary>Every value, state by state</summary>' + v.lists.map(function (b) {
      return '<p class="acbt">' + esc(b.words) + '</p><ul class="small rcall">' + b.items.map(function (it) {
        return '<li>' + chip(it.kind, '') + '<b>' + esc(it.name) + '</b>: ' + esc(it.lines.map(function (l) { return (l.end ? l.end + ': ' : '') + l.text; }).join('; ')) + rcPlant(it) + '</li>';
      }).join('') + '</ul>';
    }).join('') + '</details>';
    return h + '<p class="small soft">' + esc(v.statement) + '</p></details>';
  }
  // SPEC28 package 9 (T3): the matrix and the phone's blocks with the table controls: rows kept
  // where mine differs, outside the window or no model; one friction end in place of "+1"; a
  // state pinned (its column marked, "Copy" copies it); a fixed header (06f_tables.js)
  function rcStatesBlock(v) {
    var sw = rcState(v), key = sw.key, pinOn = ctrlOn(key, 'pin_state');
    TBL[key] = {draw: function () { return rcStatesBlock(v); }, copy: function (el) { rcCopy(v, el); },
      say: function () { var s2 = rcState(v); return s2.rows.length + ' of ' + v.rows.length + ' rows shown.'; }};
    var h = '<div class="tblock" data-table="' + key + '">' + rcTools(v, sw);
    if (sw.pin) { var pc = v.columns.filter(function (c) { return c.id === sw.pin; })[0]; h += '<p class="pinline noprint"><span class="tag pin">pinned</span> <b>' + esc(pc.words) + '</b> <button type="button" class="btn link" data-tc="' + key + '" data-act="unpinstate" data-v="">Unpin</button></p>'; }
    // the wide screen: rows are the quantities, columns the states
    h += '<div class="rcmat"><table class="rctab"><caption class="sr">' + esc(v.title + ', ' + v.pass_name) + '</caption><thead><tr><th scope="col">Setting or value</th>' +
      v.columns.map(function (c) {
        var on = sw.pin === c.id;
        return '<th scope="col"' + (on ? ' class="rc-pin"' : '') + (c.short !== c.words ? ' title="' + esc(c.words) + '"' : '') + '>' + (pinOn ? '<button type="button" class="thpin" data-tc="' + key + '" data-act="pinstate" data-v="' + esc(c.id) + '" data-words="' + esc(c.words) + '" aria-pressed="' + (on ? 'true' : 'false') + '" aria-label="' + esc((on ? 'Unpin ' : 'Pin ') + c.words) + '">' + esc(c.short) + '</button>' : esc(c.short)) + '</th>';
      }).join('') + '</tr></thead><tbody>';
    sw.rows.forEach(function (r) {
      h += '<tr data-row="' + esc(r.id) + '"><th scope="row">' + esc(r.name) + (r.note ? '<span class="rcnote">' + esc(r.note) + '</span>' : '') + '</th>';
      if (r.every_state) {
        h += '<td class="rc-' + esc(r.every_state.kind) + ' rc-all" colspan="' + v.columns.length + '" data-col="every">' + '<span class="mark rcv" tabindex="0" data-tip="' + esc(rcCellTip(r.every_state)) + '">' +
          esc(r.every_state.lines.map(function (l) { return l.text; }).join('; ')) + ', every state</span>' + rcPlant(r.every_state) + '</td>';
      } else {
        h += v.columns.map(function (c) { return rcMatCell(r.cells[c.id], c.id, sw); }).join('');
      }
      h += '</tr>';
    });
    if (!sw.rows.length) { h += '<tr><td colspan="' + (v.columns.length + 1) + '" class="small soft">No row of the kind chosen.</td></tr>'; }
    h += '</tbody></table></div>';
    // the phone: one block per state, stacked; the same cells
    var keep = {}; sw.rows.forEach(function (r) { keep[r.id] = 1; });
    h += '<div class="rcblocks">' + v.blocks.map(function (b) {
      var on = sw.pin === b.id, items = b.items.filter(function (it) { return keep[it.id]; });
      return '<section class="rcblock' + (on ? ' rc-pin' : '') + '" data-col="' + esc(b.id) + '"><h4>' + (pinOn ? '<button type="button" class="thpin" data-tc="' + key + '" data-act="pinstate" data-v="' + esc(b.id) + '" data-words="' + esc(b.words) + '" aria-pressed="' + (on ? 'true' : 'false') + '">' + esc(b.words) + (on ? ' <span class="tag pin">pinned</span>' : '') + '</button>' : esc(b.words)) + '</h4>' + (items.length ? '<dl>' + items.map(function (it) {
        var pick = rcLinesFor(it.cell, sw.end, sw.shorts);
        return '<div class="rcitem rc-' + esc(it.cell.kind) + '" data-row="' + esc(it.id) + '"><dt>' + esc(it.name) + '</dt><dd>' + (pick ? rcBlockCell({lines: pick, tip: it.cell.tip, plant: it.cell.plant}) : rcBlockCell(it.cell)) + '</dd></div>';
      }).join('') + '</dl>' : '<p class="small soft">' + (b.items.length ? 'No row of the kind chosen in this state.' : 'No value in this state.') + '</p>') + '</section>';
    }).join('') + '</div>';
    return h + '</div>';
  }
