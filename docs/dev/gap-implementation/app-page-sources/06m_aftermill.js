  // ------------------------------------------------------------------ after the mill
  // issue 95 rank 9: "Surface for coating" (battery foil) and "After the mill: final anneal" (a
  // product annealed after the last pass; the short form for a partly annealed temper), after
  // output and drive energy. Published figures: no mark, no count, no filter, no sort, not in the
  // copied rows or the CSV. Hidden while the table shows one kind of limit row only.
  function readLines(ls) {
    return '<ul>' + ls.map(function (l) {
      var ps = l.parts || [l.text];                       // a long line in several, its source last
      return ps.map(function (t, i) { return '<li' + (i ? '' : ' data-line="' + esc(l.id) + '"') + '>' + esc(t) + (i === ps.length - 1 ? ' <span class="soft">(' + esc(l.read) + ')</span>' : '') + '</li>'; }).join('');
    }).join('') + '</ul>';
  }
  function afterMillFold(b, notes) {
    return '<details class="rdet"><summary>details</summary>' + notes.concat([b.source_line]).map(function (t) { return '<p>' + esc(t) + '</p>'; }).join('') + '</details>';
  }
  function afterMillPart(kind, b, body) {
    return '<div class="figs after" data-figs="' + kind + '"><h4 class="grp">' + esc(b.title) + '</h4>' + (b.available ? body() : '<p class="small soft">' + esc(b.reason) + '</p>') + '</div>';
  }
  function coatingHtml(b) {
    return afterMillPart('coating', b, function () {
      return '<p class="small soft">' + esc(b.statement) + '</p><p class="fkey"><b>' + esc(b.requirement) + '</b> ' + esc(b.no_prediction) + '</p>' +
        (b.answers ? '<p data-line="answers">' + esc(b.answers) + '</p>' : '') +
        '<p data-line="roughness">' + esc(b.roughness_first || b.roughness) + '</p>' +
        (b.roughness_hint ? '<p data-line="hint"><b>' + esc(b.roughness_hint) + '</b></p>' : '') +
        // issue 88, family 5: what is published to move it, and the roughness in full, folded
        '<details class="rdet" data-more-line="movers"><summary>What is published on it</summary><p>' + esc(b.lead) + '</p>' + readLines(b.lines) +
        b.notes.map(function (t) { return '<p class="small soft">' + esc(t) + '</p>'; }).join('') + '</details>' +
        '<details class="rdet" data-more-line="roughness"><summary>More on the roughness</summary>' + (b.roughness_more ? '<p>' + esc(b.roughness_more) + '</p>' : '') +
        (b.roughness_notes.length ? '<ul class="small soft">' + b.roughness_notes.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>' : '') +
        (b.roughness_reference ? '<p class="small soft" data-line="reference">' + esc(b.roughness_reference) + '</p>' : '') +
        '<p class="small soft">' + esc(b.source_line) + '</p></details>';
    });
  }
  function annealHtml(b) {
    return afterMillPart('anneal', b, function () {
      return '<p class="fkey"><b>' + esc(b.caveat) + '</b></p><p class="small soft">' + esc(b.why) + '</p><p data-line="range">' + esc(b.range) + '</p>' +
        (b.doubled ? '<p data-line="doubled">' + esc(b.doubled) + '</p>' : '') +
        (b.beside.length ? '<ul data-line="beside">' + b.beside.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul>' : '') +
        (b.rule ? '<p data-line="rule">' + esc(b.rule) + '</p>' : '') + '<p>Published beside it:</p>' + readLines(b.lines) + afterMillFold(b, b.notes);
    });
  }
  function afterMillHtml(v) {
    if (limitsFiltered()) { return ''; }
    return (v.surface_for_coating ? coatingHtml(v.surface_for_coating) : '') + (v.final_anneal ? annealHtml(v.final_anneal) : '');
  }
  // with the last pass where the card shows the passes alone (else it is under the route's table)
  function afterMillPassHtml(v, p) {
    var alone = limitsView(v) === 'pass' || (limitsView(v) !== 'route' && narrowView());
    return p.is_last && alone ? afterMillHtml(v) : '';
  }
