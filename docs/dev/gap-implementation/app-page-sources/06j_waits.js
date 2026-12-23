  // ------------------------------------------------------------------ between the passes (SPEC30 package 11)
  // The part "Between the passes" of the set-up result (only with waits entered): one sentence,
  // the step chart of the coil temperature along the route (the ECharts adapter, from the chart
  // description band_plain.between_passes_chart made), one how-to-read line, then the table of
  // passes (T12, its controls from RESULT_CONTROLS) and how it is computed, each under a fold.
  // Every word and number comes from band_plain.between_passes_view.
  function betweenCard(sum) {
    var v = sum.between_passes_view;
    if (!v || !v.available) { return ''; }
    var h = '<section class="card setup-card between" id="between-passes"><h2>' + esc(v.title) + '</h2>' +
      '<p class="takeaway-line">' + esc(v.sentence) + '</p>' + (v.basis ? '<p class="small soft cbasis">' + esc(v.basis) + '</p>' : '') + needsHtml(v.needs);
    if (v.chart) {
      // the how-to-read line right under the chart (before its tools and its list)
      h += '<div class="fig ecwide">' + ecBox(v.chart, {fam: 'between_passes', shape: 'between', refKey: true, label: v.chart.description,
        extra: '<p class="howto">' + esc(v.how_to_read) + '</p>'}) + '</div>';
    }
    if (v.table) { h += rcFold('The passes, one by one', bpTableBlock(v.table), 'bp_table'); }
    if (v.how && v.how.length) { h += rcFold('How it is computed', '<ul class="small">' + v.how.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>', 'bp_how'); }
    return h + '</section>';
  }
  // T12: the passes, with "Show only" (after a wait / as you entered) and CSV where
  // RESULT_CONTROLS lists the table
  function bpTableBlock(t) {
    var key = 'between_passes', st = tst(key);
    var kinds = (t.kinds || []).map(function (k) { return k.id; });
    var on = activeOf(st, kinds);
    var idx = t.rows.map(function (r, i) { return i; }).filter(function (i) { return !on.length || on.indexOf(t.items[i].kind) >= 0; });
    var g = [];
    if (ctrlOn(key, 'filter_status') && kinds.length > 1) {
      g.push(tgroup('Show only', t.kinds.map(function (k) {
        var n = t.items.filter(function (it) { return it.kind === k.id; }).length;
        return tchip(key, 'filter', k.id, !!st.filter[k.id], esc(k.words) + ' <span class="n">' + n + '</span>');
      }).join('')));
    }
    if (ctrlOn(key, 'csv')) { g.push(tgroup('Take the rows', tbtn(key, 'csv', 'Download CSV'))); }
    TBL[key] = {draw: function () { return bpTableBlock(t); }, csv: function (el) { acCsvAs(t, idx, el, key); },
      say: function () { return idx.length + ' of ' + t.rows.length + ' passes shown.'; }};
    var words = (t.kinds || []).filter(function (k) { return on.indexOf(k.id) >= 0; }).map(function (k) { return k.words.toLowerCase(); });
    return '<div class="tblock" data-table="' + key + '">' + toolsHtml(key, g) + activeLine(key, [on.length ? 'Showing the passes that enter ' + words.join(' or ') : '']) +
      '<div class="actabw"><table class="actab bptab"><thead><tr>' + t.head.map(function (x) { return '<th scope="col">' + esc(x) + '</th>'; }).join('') + '</tr></thead><tbody>' +
      idx.map(function (i) {
        return '<tr data-pass-id="' + esc(t.items[i].pass_id || '') + '">' + t.rows[i].map(function (c, j) { return '<td data-label="' + esc(t.head[j]) + '">' + esc(c) + '</td>'; }).join('') + '</tr>';
      }).join('') + '</tbody></table></div></div>';
  }
