  // ------------------------------------------------------------------ strip break indicators
  // issue 95 rank 5: rules of thumb per checked pass, after the limits and apart from them: a
  // mark of their own (one to four bars in plain ink, never a colour or shape of the limit
  // marks), no count, no filter, no sort, not in the copied rows or the CSV. Hidden while the
  // table shows one kind of limit row only.
  function breakOf(v) { return v.break_indicators && !limitsFiltered() ? v.break_indicators : null; }
  function levelMark(n) {
    var s = '<svg class="lvl" viewBox="0 0 16 12" width="20" height="15" aria-hidden="true">';
    for (var i = 0; i < 4; i++) { s += '<rect class="' + (i < n ? 'on' : 'off') + '" x="' + (i * 4 + 0.5) + '" y="' + (8.5 - i * 2.5) + '" width="3" height="' + (3 + i * 2.5) + '"/>'; }
    return s + '</svg>';
  }
  function breakTip(r) { return [r.sentence].concat(r.details).join(' '); }
  function breakCell(r) {
    return (r.level ? levelMark(r.level) + '<b>' + esc(r.text) + '</b>' : '<span class="' + (r.status === 'STATED_FACT' ? '' : 'soft') + '">' + esc(r.text) + '</span>');
  }
  function breakRowOf(p, id) { return p.rows.filter(function (r) { return r.id === id; })[0] || null; }
  function breakTableRows(v, cols) {
    var b = breakOf(v), n = cols.length + 1;
    if (!b) { return ''; }
    var h = '<tr class="gh bh"><th colspan="' + n + '" scope="colgroup" id="break-indicators">' + esc(b.title) + '</th></tr>';
    if (!b.available) { return h + '<tr><td colspan="' + n + '" class="small soft">' + esc(b.reason) + '</td></tr>'; }
    h += '<tr class="bnote"><td colspan="' + n + '" class="small soft">' + esc(b.statement) + '</td></tr>';
    return h + b.checks.map(function (c) {
      return '<tr class="brow" data-brow="' + esc(c.id) + '"><th scope="row" class="c0">' + esc(c.name) + '</th>' + cols.map(function (col) {
        var p = b.passes.filter(function (x) { return x.pass_id === col.pass_id; })[0], r = p && breakRowOf(p, c.id);
        if (!r) { return '<td></td>'; }
        var pin = ctrlOn('limits', 'pin_pass') && S.ix.pass === col.pass_id;
        return '<td class="' + (pin ? 'pinned' : '') + '"><span class="bcell mark" tabindex="0" data-tip="' + esc(p.short + ': ' + breakTip(r)) + '" aria-label="' + esc(p.short + ': ' + breakTip(r)) + '">' + breakCell(r) + '</span></td>';
      }).join('') + '</tr>';
    }).join('');
  }
  // under the rows: what the bars mean, the stock, where the rules come from
  function breakFootHtml(v) {
    var b = breakOf(v);
    if (!b || !b.available) { return ''; }
    var s = b.stock;
    return '<div class="bfoot small"><p class="bbands"><span>Share of the strip\'s flow stress:</span>' + b.bands.map(function (x) { return '<span>' + levelMark(x.level) + ' ' + esc(x.text) + '</span>'; }).join('') + '</p>' +
      '<p class="soft">' + esc(b.source_line) + '</p>' +
      (s.entered ? '<p class="bstock"><b>The stock</b></p><ul>' + s.rows.map(function (r) { return '<li data-stock="' + esc(r.id) + '">' + esc(r.sentence) + '</li>'; }).join('') +
        (s.missing.length ? '<li class="soft">Not assessed, not entered: ' + esc(s.missing.map(function (t) { return t.charAt(0).toLowerCase() + t.slice(1); }).join(', ')) + '.</li>' : '') + '</ul><p class="soft">' + esc(s.source_line) + '</p>'
        : '<p class="soft">' + esc(s.sentence) + '</p>') + '</div>';
  }
  function breakList(rows) {
    return '<ul class="blist">' + rows.map(function (r) {
      return '<li data-brow="' + esc(r.id) + '"><span class="bmk">' + (r.level ? levelMark(r.level) : '') + '</span><div><p>' + esc(r.short || r.sentence) + '</p>' +
        (r.details.length || r.short ? '<details class="rdet"><summary>details</summary>' + (r.short ? r.sentence_lines : []).concat(r.details).map(function (d) { return '<p>' + esc(d) + '</p>'; }).join('') + '</details>' : '') + '</div></li>';
    }).join('') + '</ul>';
  }
  function breakHead(b, anchor) { return '<h4 class="grp"' + (anchor ? ' id="break-indicators"' : '') + '>' + esc(b.title) + '</h4><p class="small soft">' + esc(b.available ? b.statement : b.reason) + '</p>'; }
  // the pass on show; the bars' meaning and the stock are under the whole-route table where the
  // card shows that table too
  function breakPassHtml(v, p) {
    var b = breakOf(v);
    if (!b) { return ''; }
    var mine = b.available ? b.passes.filter(function (x) { return x.pass_id === p.pass_id; })[0] : null;
    if (b.available && !mine) { return ''; }
    var alone = limitsView(v) === 'pass' || (limitsView(v) !== 'route' && narrowView());
    return '<div class="breaks">' + breakHead(b, alone) + (mine ? breakList(mine.rows) + (alone ? breakFootHtml(v) : '') : '') + '</div>';
  }
  // a phone: one block per row, the passes beside each other
  function breakBlocks(v) {
    var b = breakOf(v);
    if (!b) { return ''; }
    if (!b.available) { return '<div class="breaks">' + breakHead(b, true) + '</div>'; }
    return '<div class="breaks">' + breakHead(b, true) + '<ul class="bblocks">' + b.checks.map(function (c) {
      return '<li data-brow="' + esc(c.id) + '"><p class="cbn">' + esc(c.name) + '</p><div class="bcells">' + b.passes.map(function (p) {
        var r = breakRowOf(p, c.id);
        return r ? '<span class="bcell mark" tabindex="0" data-tip="' + esc(p.short + ': ' + breakTip(r)) + '" aria-label="' + esc(p.short + ': ' + breakTip(r)) + '"><span class="soft">' + esc(p.short) + '</span> ' + breakCell(r) + '</span>' : '';
      }).join('') + '</div></li>';
    }).join('') + '</ul>' + breakFootHtml(v) + '</div>';
  }
