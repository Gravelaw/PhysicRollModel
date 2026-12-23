  // ------------------------------------------------------------------ output and drive energy
  // issue 95 rank 7: computed figures after the strip break indicators, and the strip outside
  // the thickness tolerance in "Along the coil". No mark, no count, no filter, no sort, not in
  // the copied rows or the CSV. Hidden while the table shows one kind of limit row only.
  function outputOf(v) { return v.output_energy && !limitsFiltered() ? v.output_energy : null; }
  function figTable(head, rows) {
    return '<div class="actabw"><table class="actab figtab"><thead><tr>' + head.map(function (t, i) { return '<th scope="col"' + (i ? ' class="fg"' : '') + '>' + esc(t) + '</th>'; }).join('') + '</tr></thead><tbody>' +
      rows.map(function (r) {
        return '<tr' + (r.route ? ' class="rt"' : '') + ' data-fig="' + esc(r.route ? 'route' : r.pass_id || r.id) + '">' + r.cells.map(function (c, i) {
          return i ? '<td class="fg" data-label="' + esc(head[i]) + '">' + esc(c) + '</td>' : '<th scope="row">' + esc(c) + '</th>';
        }).join('') + '</tr>';
      }).join('') + '</tbody></table></div>';
  }
  function figNotes(notes, source) {      // issue 88, family 5: under a fold
    return '<details class="rdet"><summary>details</summary><ul class="small soft">' + notes.concat(source ? [source] : []).map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></details>';
  }
  function outputHtml(b, rows, notes, anchor) {
    return '<div class="figs" data-figs="output"><h4 class="grp"' + (anchor ? ' id="output-energy"' : '') + '>' + esc(b.title) + '</h4>' +
      (b.available ? '<p class="small soft">' + esc(b.statement) + '</p><p class="fkey"><b>' + esc(b.drives_only) + '</b></p>' + figTable(b.head, rows) + (notes ? figNotes(b.notes, b.source_line) : '')
        : '<p class="small soft">' + esc(b.reason) + '</p>') + '</div>';
  }
  function outputRouteHtml(v) {
    var b = outputOf(v);
    return b ? outputHtml(b, b.rows, true, true) : '';
  }
  // the pass on show; the notes are under the whole-route table where the card shows that too
  function outputPassHtml(v, p) {
    var b = outputOf(v);
    if (!b) { return ''; }
    var alone = limitsView(v) === 'pass' || (limitsView(v) !== 'route' && narrowView());
    if (!b.available) { return alone ? outputHtml(b, [], false, true) : ''; }
    var mine = b.rows.filter(function (r) { return r.pass_id === p.pass_id; });
    return mine.length ? outputHtml(b, mine, alone, alone) : '';
  }
  // in "Along the coil": the strip outside the tolerance at head and tail
  function offGaugeHtml(v) {
    var b = v.off_gauge;
    if (!b) { return ''; }
    return '<div class="figs" data-figs="off-gauge"><h3 class="acch">' + esc(b.title) + '</h3>' + (!b.available ? '<p class="small soft">' + esc(b.reason) + '</p>' :
      '<p class="fkey">' + esc(b.statement) + '</p>' + b.passes.map(function (p) {
        return '<p' + (p.assessed ? ' class="small"' : '') + '>' + esc(p.short || p.text) + '</p>' + (p.short ? '<details class="rdet"><summary>details</summary><p>' + esc(p.text) + '</p></details>' : '') + (p.assessed ? figTable(p.head, p.rows) : '');
      }).join('') + (b.notes.length ? figNotes(b.notes, b.source_line) : '')) + '</div>';
  }
