  // ------------------------------------------------------------------ question widgets
  // ctx: {get(id), prefix} lets the same widgets edit the form answers or pending changes
  var FORM = {get: val, prefix: 'f', origin: true};
  // the route on the set-up path: the same question with the set-up path's help (SPEC24 p. 10)
  var SETUP_FORM = {get: val, prefix: 'f', origin: true, help: {route: function () { return M.setup_words.route_help; }},
    wording: {route: function () { return isPropose() ? M.recipe_route_wording : M.setup_words.route_wording; }}};

  function unitText(q) { return q.unit_label ? '<span class="unit">' + esc(q.unit_label) + '</span>' : ''; }
  function fmtVal(q, v) {
    if (v === null || v === undefined) { return 'not set'; }
    if (q.kind === 'yesno') { return v ? 'yes' : 'no'; }
    if (q.kind === 'ticks' && Array.isArray(v)) {
      return q.choices.filter(function (c) { return v.indexOf(c.value) >= 0; }).map(function (c) { return c.label; }).join('; ');
    }
    if (q.kind === 'choice') {
      for (var i = 0; i < q.choices.length; i++) { if (q.choices[i].value === v) { return q.choices[i].label; } }
    }
    if (Array.isArray(v)) { return v.length + ' entr' + (v.length === 1 ? 'y' : 'ies'); }
    if (typeof v === 'number') { return sig(v, 4) + (q.unit_label ? ' ' + q.unit_label : ''); }
    return String(v);
  }

  // interface review package 4 (finding 6): where a value comes from is one small control at
  // the right of the unit, in place of three radios. It reads "typical" while the value is the
  // starting point's, "estimated" once it is edited; one press marks it "measured", the next
  // press takes that back. The stored origins are the same three ('preset', 'estimated',
  // 'measured'); "Use the typical value" (on the typical-value line) sets a value back.
  var PROV_WORD = {preset: 'typical', estimated: 'estimated', measured: 'measured'};
  function provOf(id) { var o = S.answers.origins[id]; return PROV_WORD[o] ? o : 'preset'; }
  function provLabel(o) { return 'Where this value comes from: ' + PROV_WORD[o] + (o === 'measured' ? '. Press to take back "measured".' : '. Press to mark it as measured.'); }
  function provHtml(q, ctx) {
    if (!q.origin_tracked || !ctx.origin) { return ''; }
    var o = provOf(q.id);
    return '<button type="button" class="prov p-' + o + '" data-prov="' + q.id + '" aria-label="' + esc(provLabel(o)) + '" title="' + esc(provLabel(o)) + '">' + PROV_WORD[o] + '</button>';
  }
  // the control follows a typed value at once (package 1, bug 1: never a stale state)
  function paintProv(id) {
    var o = provOf(id);
    app.querySelectorAll('[data-prov="' + id + '"]').forEach(function (b) {
      b.className = 'prov p-' + o; b.textContent = PROV_WORD[o];
      b.setAttribute('aria-label', provLabel(o)); b.setAttribute('title', provLabel(o));
    });
  }
  // package 5: the "Typical value: ... · Use the typical value" line follows a typed value at
  // once (it appears as soon as the value differs from the typical one, and goes when it is
  // the same again), without drawing the step again
  function paintTypical(id) {
    var q = Q[id];
    app.querySelectorAll('[data-tyslot="' + id + '"]').forEach(function (n) {
      var h = typicalLine(q, FORM); if (n.innerHTML !== h) { n.innerHTML = h; }
    });
  }
  // one line per step says what the control is, before the first one
  function provHelp(q, ctx) {
    ctx = ctx || FORM;
    if (!q.origin_tracked || !ctx.origin || ctx.prefix !== 'f' || S.provSaid) { return ''; }
    S.provSaid = true;
    return '<p class="provhelp small soft">The small mark at the right of a value says where it comes from: "typical" until you change the value, then "estimated". Press it to mark a value as measured; press again to take that back.</p>';
  }
  // finding 6: fields that pair naturally sit two across on a wide screen (entry beside exit,
  // unwind beside rewind, the smallest beside the largest); one across on a phone
  var PAIRS = {ml_max_entry_gauge: 'ml_min_exit_gauge', valve_min_on: 'valve_min_off'};
  function partnerOf(id) {
    if (PAIRS[id]) { return PAIRS[id]; }
    var m = /(^|_)entry(_|$)/.exec(id);
    return m ? id.slice(0, m.index) + m[1] + 'exit' + m[2] + id.slice(m.index + m[0].length) : null;
  }
  // the questions of a list rendered, pairs side by side; sub = {question id: sub-heading}
  function qsHtml(qs, sub, ctx) {
    sub = sub || {};
    var ids = qs.map(function (q) { return q.id; }), used = {}, h = '', heads = null;
    qs.forEach(function (q) {
      if (used[q.id]) { return; }
      var pid = partnerOf(q.id), k = pid ? ids.indexOf(pid) : -1, p = k >= 0 ? qs[k] : null;
      if (p && !used[p.id] && q.kind === 'number' && p.kind === 'number') {
        used[q.id] = used[p.id] = true;
        if (sub[q.id] && sub[p.id]) { heads = [sub[q.id], sub[p.id]]; h += '<div class="qpair qhead"><p class="subhead">' + esc(sub[q.id]) + '</p><p class="subhead">' + esc(sub[p.id]) + '</p></div>'; }
        else if (sub[q.id]) { heads = null; h += '<p class="subhead">' + esc(sub[q.id]) + '</p>'; }
        // package 5: under the column heads ("Unwind reel", "Rewind reel") a label does not
        // repeat its head on a wide screen; the full label stays its accessible name and shows
        // on a phone, where the heads are not shown
        h += (provHelp(q, ctx) || provHelp(p, ctx)) + '<div class="qpair">' + renderQ(q, ctx, heads && heads[0]) + renderQ(p, ctx, heads && heads[1]) + '</div>';
        return;
      }
      used[q.id] = true;
      if (sub[q.id]) { heads = null; }
      h += (sub[q.id] ? '<p class="subhead">' + esc(sub[q.id]) + '</p>' : '') + renderQ(q, ctx);
    });
    return h;
  }
  // "More details": one closed fold per sub-group, its line saying its state
  function changedQ(q) {
    var v = val(q.id);
    if (q.unknown === 'preset') { return !same(v, pv(q.id)); }
    return !(v === null || v === undefined || (Array.isArray(v) && !v.length));
  }
  function groupStateHtml(ids) {
    var qs = ids.map(function (id) { return Q[id]; }).filter(Boolean), n = qs.length;
    var c = qs.filter(changedQ).length, typ = qs.every(function (q) { return q.unknown === 'preset'; });
    var t = c ? c + ' of ' + n + ' changed' : n + ' value' + (n === 1 ? '' : 's') + (typ ? (n === 1 ? ', typical' : ', all typical') : ', none given');
    return '<span class="g-state ' + (c ? 'filled' : 'empty') + '"><span aria-hidden="true">' + (c ? '●' : '○') + '</span> ' + t + '</span>';
  }
  function moreGroups(key, rest) {
    S.grpQs = S.grpQs || {};
    return '<h3 class="morehead">More details <span class="small soft">(' + rest.length + ' more values)</span></h3>' + groupBy(rest).map(function (g) {
      var k = key + ':' + g.group, open = S.openMore && S.openMore[k];
      S.grpQs[k] = g.qs.map(function (q) { return q.id; });
      return '<details class="addons setup-fold moregrp" data-more="' + esc(k) + '"' + (open ? ' open' : '') + '><summary><span class="a-title">' + esc(g.group === 'More details' ? 'Other values' : g.group) +
        '</span> <span data-grpstate="' + esc(k) + '">' + groupStateHtml(S.grpQs[k]) + '</span></summary>' + qsHtml(g.qs) + '</details>';
    }).join('');
  }
  function paintGroupStates() {
    app.querySelectorAll('[data-grpstate]').forEach(function (n) {
      var ids = (S.grpQs || {})[n.getAttribute('data-grpstate')];
      if (ids) { var h = groupStateHtml(ids); if (n.innerHTML !== h) { n.innerHTML = h; } }
    });
  }

  // SPEC26 3.2: the pass's friction is backed out of its route pass's logged force
  function passFricHtml() {
    var t = (model().route || {}).pass_friction_from_row;
    return t ? '<div class="typical"><span class="badge fromforce">from the logged force</span> ' + esc(t) + '</div>' : '';
  }
  // which of the two stiffnesses of the stand the check used where the person gave the other
  function standLineHtml(k) {
    var t = (model().stand || {})[k];
    return t ? '<div class="typical">' + esc(t) + '</div>' : '';
  }
  function typicalLine(q, ctx) {
    var tf = typicalFillLine(q, ctx);              // SPEC29 package 19: filled from a typical header
    if (!q.origin_tracked || !ctx.origin) { return tf; }
    // the friction of the pass: a view of the drawing model, redrawn with every check
    var pf = q.id === 'friction' && ctx.prefix === 'f' ? '<div data-view="passfric">' + passFricHtml() + '</div>' : '';
    if (pf && (model().route || {}).pass_friction_from_row) { return pf; }
    var p = pv(q.id), out = '';
    var pe = q.id === 'flow_stress' && ctx.prefix === 'f' ? '<div data-view="passest">' + passEstHtml() + '</div>' : '';
    if (pe && passEstHtml()) { return pe; }
    if (p !== null && !same(p, ctx.get(q.id))) {
      // review of SPEC29 package 19: beside a value from a typical header the starting point's
      // value is named so that the two cannot be mistaken for one another
      var th = !!tf;
      out = (th ? 'The app\'s own default: ' : 'Typical value: ') + esc(fmtVal(q, p)) + '. ' + (ctx.prefix === 'f' ? '<button type="button" class="btn link provreset" data-prov-reset="' + q.id + '">' + (th ? 'Use it instead' : 'Use the typical value') + '</button> ' : '');
    }
    if (S.suggested[q.id] || ((q.id === 'alloy' || q.id === 'temper') && S.answers.values.alloy_stated === false)) {
      out += '<span class="badge suggest">suggested — confirm</span> ' +
        'Typical value from the literature for this product and gauge. Change it or mark it to confirm it.';
    }
    var st = ctx.prefix !== 'f' ? '' : q.id === 'stretch_modulus' ? '<div data-view="standmod">' + standLineHtml('modulus_line') + '</div>' :
      q.id === 'mill_modulus' ? '<div data-view="standhouse">' + standLineHtml('housing_line') + '</div>' : '';
    return (out ? '<div class="typical">' + out + '</div>' : '') + pf + pe + tf + st;
  }
  // SPEC26 review: the pass's flow stress is the route's estimated figure (taken by "Study this
  // pass", or the pass is its estimated route row in the built case), marked as on the route row
  function passEstHtml() {
    var f = S.answers.pass_flow_stress_estimated;
    var on = f === true || (f !== false && (model().route || {}).pass_estimated);
    return on ? '<div class="typical pestim"><span class="badge est">estimated</span> ' + esc(M.pass_estimate_words) + '</div>' : '';
  }

  function chipGroup(q, ctx, choices, current, unknownLabel) {
    var name = ctx.prefix + '-' + q.id;
    var h = '<fieldset class="chips"><legend class="sr">' + esc(qWord(q)) + '</legend>';
    choices.forEach(function (c, i) {
      h += '<label class="chip"><input type="radio" name="' + name + '" id="' + name + '-' + i +
        '" data-chip="' + q.id + '" data-v="' + esc(JSON.stringify(c.value)) + '"' +
        (same(current, c.value) ? ' checked' : '') + '>' + esc(c.label) + '</label>';
    });
    if (unknownLabel) {
      h += '<label class="chip unknown"><input type="radio" name="' + name + '" id="' + name +
        '-u" data-chip="' + q.id + '" data-v="null"' + (current === null ? ' checked' : '') + '>' +
        esc(unknownLabel) + '</label>';
    }
    return h + '</fieldset>';
  }

  // issue 95: a question where several answers may be ticked (one checkbox each; nothing
  // ticked is "Don't know"); "Nothing I know of" stands alone (07_events.js)
  function tickGroup(q, ctx, current) {
    var name = ctx.prefix + '-' + q.id, cur = Array.isArray(current) ? current : [];
    return '<fieldset class="chips ticks"><legend class="sr">' + esc(qWord(q)) + '</legend>' + q.choices.map(function (c, i) {
      return '<label class="chip"><input type="checkbox" name="' + name + '" id="' + name + '-' + i + '" data-tick="' + q.id + '" data-v="' + esc(c.value) + '"' +
        (cur.indexOf(c.value) >= 0 ? ' checked' : '') + '>' + esc(c.label) + '</label>';
    }).join('') + '</fieldset><p class="small soft tickhint">Tick all that apply. Nothing ticked counts as "Don\'t know".</p>';
  }

  function widget(q, ctx) {
    var v = ctx.get(q.id), id = ctx.prefix + '-in-' + q.id;
    var unk = q.unknown === 'preset' ? null : "Don't know / not checked";
    // nozzle marks: views of the drawing model (one stored answer, see apply_nozzle_edit)
    if (q.id === 'blocked_nozzles' && ctx.prefix === 'f') { return '<div data-view="blocked">' + blockedView() + '</div>'; }
    if (q.id === 'thickness_class' && ctx.prefix === 'f') { return '<div data-view="tclass">' + VIEWS.tclass() + '</div>'; }
    if (q.id === 'coverage_blocked_nozzles' && ctx.prefix === 'f' && coverageView() !== null) { return '<div data-view="coverage">' + coverageView() + '</div>'; }
    var note = q.id === 'coverage_blocked_nozzles' && ctx.prefix === 'f' ? '<div data-view="covnote">' + coverageNote() + '</div>' : '';
    if (q.kind === 'yesno') {
      return chipGroup(q, ctx, [{value: true, label: 'Yes'}, {value: false, label: 'No'}], v, unk);
    }
    if (q.kind === 'ticks') { return tickGroup(q, ctx, v); }
    if (q.id === 'ac_passes' && Array.isArray(v) && ctx.prefix === 'f') { return passesChoice(q); }
    if (q.kind === 'choice') {
      if (q.choices.length <= 6 && q.unknown !== 'preset') {
        return chipGroup(q, ctx, q.choices, v, unk);
      }
      var h = '<select id="' + id + '" data-select="' + q.id + '">';
      if (q.unknown !== 'preset' || v === null) { h += '<option value="null">' + (q.id === 'product' ? 'Not chosen' : "Don't know") + '</option>'; }
      q.choices.forEach(function (c) {
        h += '<option value="' + esc(JSON.stringify(c.value)) + '"' + (same(c.value, v) ? ' selected' : '') + '>' + esc(c.label) + '</option>';
      });
      return h + '</select>';
    }
    if (q.kind === 'number') {
      return '<div class="numrow"><input type="number" step="any" inputmode="decimal" id="' + id +
        '" data-num="' + q.id + '" value="' + (isNum(v) ? esc(v) : '') + '" placeholder="' +
        (q.unknown === 'preset' ? 'typical value' : "Don't know") + '" aria-describedby="' + ctx.prefix +
        '-h-' + q.id + '">' + unitText(q) + provHtml(q, ctx) + '</div>';
    }
    if (q.kind === 'text') {
      return '<div class="numrow"><input type="text" class="wide" id="' + id + '" data-text="' + q.id +
        '" value="' + esc(v === null ? '' : v) + '" aria-describedby="' + ctx.prefix + '-h-' + q.id + '"></div>';
    }
    if (q.kind === 'numbers') {
      return note + '<div class="numrow"><input type="text" class="wide" id="' + id + '" data-nums="' + q.id +
        '" value="' + esc(Array.isArray(v) ? v.join(', ') : '') + '" placeholder="' +
        (q.unknown === 'preset' ? 'none' : "Don't know") + '" aria-describedby="' + ctx.prefix + '-h-' + q.id +
        '">' + unitText(q) + '<span class="small soft">separate with commas</span></div>';
    }
    if (q.id === 'bp_waits' && ctx.prefix === 'f') { return '<div data-view="bpwaits">' + VIEWS.bpwaits() + '</div>'; }   // SPEC30 package 11
    if (q.kind === 'list') { return listEditor(q, ctx) + (q.id === 'spray_rows' && ctx.prefix === 'f' ? '<div data-view="rows">' + VIEWS.rows() + '</div>' : ''); }
    if (q.kind === 'positions') { return bandsInput(q, ctx); }
    if (q.kind === 'nozzles') { return nozzleInput(q, ctx); }
    return '';
  }

  // SPEC26 package 3: a field's hint (band_plain) as its label's tooltip (the first sentence) and,
  // for the route, all of them in one fold under the table
  function firstSentence(t) { var m = /^(.*?[.;:])(\s|$)/.exec(t || ''); return m ? m[1].replace(/[;:]$/, '.') : (t || ''); }
  // issue 95 (rank 8): a column of a list in the words of the kind of fault chosen
  function qFields(q) {
    var kw = kindWords(q), own = kw && kw.fields;
    return !own ? q.fields : q.fields.map(function (f) { return own[f.name] ? Object.assign({}, f, {label: own[f.name]}) : f; });
  }
  function fieldLabel(f) {
    var lab = esc(f.label) + (f.unit_label ? ' (' + esc(f.unit_label) + ')' : '');
    return f.hint ? '<span class="mark flabt" tabindex="0" data-tip="' + esc(firstSentence(f.hint)) + '" title="' + esc(firstSentence(f.hint)) + '">' + lab + '</span>' : lab;
  }
  function listEditor(q, ctx) {
    var rows = Array.isArray(ctx.get(q.id)) ? ctx.get(q.id) : [];
    var route = q.id === 'route' && ctx.prefix === 'f', est = route ? routeEstimate() : null;
    // interface review A3: an empty list is only "Add ..." and its one-line hint
    var add = '<button type="button" class="btn" data-list-add="' + q.id + '">Add ' + (q.id === 'route' ? 'a pass' : q.id === 'pitch_observations' ? 'a measurement' : 'an entry') + '</button>';
    if (!rows.length) { return add + ' <span class="small soft">Nothing entered: counts as "Don\'t know".</span>'; }
    // A5: on a wide screen the route's pass name has a line of its own above the row's numbers
    // SPEC29 package 19: the rows of the spray header (nine fields with the blocks) as one block
    // per row on every width, so no column hides at the side
    var h = '<div class="scrollbox"><table class="listedit' + (route ? ' routeedit' : '') + (q.id === 'spray_rows' || q.id === 'idle_rolls' ? ' rowsedit' : '') + '"' + (route ? ' style="--nf:' + (q.fields.length - 1) + '"' : '') + '><thead><tr>';
    var fields = qFields(q);
    fields.forEach(function (f) { h += '<th scope="col">' + fieldLabel(f) + '</th>'; });
    if (q.id === 'route') { h += '<th scope="col">' + (isSetup() ? 'Under study' : 'Bands show') + '</th>'; }
    h += '<th scope="col"><span class="sr">Remove</span></th></tr></thead><tbody>';
    rows.forEach(function (row, i) {
      h += '<tr>';
      fields.forEach(function (f, k) {
        var v = row[f.name], a = ' data-list="' + q.id + '" data-row="' + i + '" data-field="' + f.name + '"';
        // the field's label for the phone layout (one block per entry, labelled fields)
        var tdo = f.hint ? '<td class="' + (k === 0 && f.kind === 'text' ? 'lname' : 'lf') + '"><span class="flab">' + fieldLabel(f) + '</span>' :
          '<td class="' + (k === 0 && f.kind === 'text' ? 'lname' : 'lf') + '" data-label="' + esc(f.label + (f.unit_label ? ' (' + f.unit_label + ')' : '')) + '">';
        var lab = ' aria-label="' + esc(f.label + ', entry ' + (i + 1)) + '"';
        if (q.id === 'idle_rolls' && f.name === 'wall_m' && row.form !== 'tube') {
          // SPEC30 package 11: the wall is asked for a tube only
          h += tdo + '<span class="soft nowall">tube only</span></td>';
        } else if (f.kind === 'choice') {
          // an optional choice starts at "Don't know" (SPEC30 package 11: the construction)
          h += tdo + '<select' + a + lab + '>' + (f.optional ? '<option value=""' + (v === null || v === undefined ? ' selected' : '') + '>Don\'t know</option>' : '') + f.choices.map(function (c) {
            return '<option value="' + esc(c.value) + '"' + (c.value === v ? ' selected' : '') + '>' + esc(c.label) + '</option>';
          }).join('') + '</select></td>';
        } else if (f.kind === 'numbers') {
          h += tdo + '<input type="text"' + a + lab + ' data-fkind="numbers" value="' + esc(Array.isArray(v) ? v.join(', ') : '') + '"></td>';
        } else if (f.kind === 'text') {
          h += tdo + '<input type="text"' + a + lab + ' data-fkind="text" value="' + esc(v === null || v === undefined ? '' : v) + '"></td>';
        } else if (route && f.name === 'mean_flow_stress_pa') {
          // the estimate action (SPEC26 A3 (d)): offered on a row without a flow stress when a
          // product is chosen; a value it filled shows "estimated" until the person types one
          h += tdo + '<input type="number" step="any"' + a + lab + ' data-fkind="number" value="' + (isNum(v) ? esc(v) : '') + '">' +
            (row.mean_flow_stress_estimated && isNum(v) ? '<span class="badge est">estimated</span>' : '') +
            (!isNum(v) && est ? '<button type="button" class="btn link estact" data-est-row="' + i + '">' + esc(est.action) + '</button>' : '') + '</td>';
        } else {
          h += tdo + '<input type="number" step="any"' + a + lab + ' data-fkind="number" value="' + (isNum(v) ? esc(v) : '') + '"></td>';
        }
      });
      if (q.id === 'route') {
        h += '<td class="lact"><span data-view="routepass:' + i + '">' + routePassHtml(i) + '</span></td>';
      }
      h += '<td class="ldel"><button type="button" class="btn" data-list-del="' + q.id + '" data-row="' + i + '" aria-label="Remove entry ' + (i + 1) + '" title="Remove"><span aria-hidden="true">✕</span><span class="rmw" aria-hidden="true"> Remove</span></button></td></tr>';
    });
    h += '</tbody></table></div>' + add;
    if (route) { h += '<div data-view="routeest">' + routeEstimateHtml() + '</div>' + routeHints(q); }
    return h;
  }
  // under the route: the estimated figure with its origin and what it costs, and the action for
  // every pass without a flow stress; without a product, why it is not offered
  // the figure of the product chosen now (sent once with the page, band_plain.route_estimate)
  function routeEstimate() { var pid = val('product'); return pid && M.route_estimates ? M.route_estimates[pid] || null : null; }
  function routeEstimateHtml() {
    var r = {estimate: routeEstimate(), estimate_no_product: M.route_estimate_no_product}, rows = Array.isArray(val('route')) ? val('route') : [];
    var empty = rows.filter(function (x) { return !isNum(x.mean_flow_stress_pa); }).length;
    var marked = rows.filter(function (x) { return x.mean_flow_stress_estimated && isNum(x.mean_flow_stress_pa); }).length;
    if (!rows.length || (!empty && !marked)) { return ''; }
    if (!r.estimate) { return '<p class="small soft estnote">' + esc(r.estimate_no_product) + '</p>'; }
    return '<div class="estbox"><p class="small"><strong>' + esc(r.estimate.words) + '</strong> ' + esc(r.estimate.cost) + '</p>' +
      (empty ? '<p><button type="button" class="btn" data-est-all="1">' + esc(r.estimate.all_action) + ' (' + empty + ')</button></p>' : '') +
      '<details class="small"><summary>Where the figure comes from</summary><p>' + esc(r.estimate.basis) + '</p></details></div>';
  }
  function routeHints(q) {
    return '<details class="more colhints" data-more="routehints"' + (S.openMore && S.openMore.routehints ? ' open' : '') + '><summary>What each column means</summary><dl>' +
      q.fields.filter(function (f) { return f.hint; }).map(function (f) {
        return '<dt>' + esc(f.label) + (f.unit_label ? ' (' + esc(f.unit_label) + ')' : '') + '</dt><dd>' + esc(f.hint) + '</dd>';
      }).join('') + '</dl><p class="small soft">No hint fills in a value.</p></details>';
  }

  function renderQ(q, ctx, head) {
    ctx = ctx || FORM;
    var word = ctx.wording && ctx.wording[q.id] ? ctx.wording[q.id]() : qWord(q), wh = esc(word);
    var hb = head ? head.replace(/\s*\([^)]*\)\s*$/, '') : '';           // "Unwind reel (entry strip)" -> "Unwind reel"
    if (hb && word.indexOf(hb + ': ') === 0) { wh = '<span class="qpre">' + esc(hb + ': ') + '</span><span class="qrest">' + esc(word.slice(hb.length + 2)) + '</span>'; }
    return provHelp(q, ctx) + '<div class="q" id="' + ctx.prefix + '-q-' + q.id + '" data-q="' + q.id + '">' +
      '<label class="w" for="' + ctx.prefix + '-in-' + q.id + '">' + wh + '</label>' +
      (ctx.help && ctx.help[q.id] ? helpHtml(q, ctx.prefix, ctx.help[q.id](), '') : helpHtml(q, ctx.prefix, qHelp(q), qMore(q))) +
      (ctx.prefix === 'f' ? '<div class="notice-slot" data-notice="' + q.id + '">' + noticeHtml(q.id) + '</div>' : '') +
      (q.kind === 'list' && Array.isArray(ctx.get(q.id)) && ctx.get(q.id).length && provHtml(q, ctx) ? '<div class="provrow">' + provHtml(q, ctx) + '</div>' : '') +
      widget(q, ctx) + (q.kind === 'number' || q.kind === 'list' || !provHtml(q, ctx) ? '' : '<div class="provrow">' + provHtml(q, ctx) + '</div>') + (ctx.prefix === 'f' ? '<div class="tyslot" data-tyslot="' + q.id + '">' + typicalLine(q, ctx) + '</div>' : typicalLine(q, ctx)) +
      (q.id === 'ac_coil_mass' && ctx.prefix === 'f' ? '<div data-view="packshare">' + VIEWS.packshare() + '</div>' : '') +   // SPEC30 package 11
      '<div class="err" role="alert">' + esc(shownErr(q.id)) + '</div></div>';
  }

  function parseNums(text) {
    var t = String(text).trim();
    if (!t) { return null; }
    var parts = t.split(/[,;\s]+/).filter(Boolean).map(Number);
    return parts.every(isFinite) ? parts : undefined;
  }
