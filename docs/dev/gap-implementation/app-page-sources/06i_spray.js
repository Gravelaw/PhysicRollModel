  // ------------------------------------------------------------------ typical spray headers (SPEC29 package 19)
  // One link in "Spray header": "Fill in a typical header for a foil mill / a four-high cold
  // mill". It fills only the spray answers band_plain gives for that class (meta.typical_headers,
  // from spray_rows.typical_header) and marks each filled field "typical (literature), not your
  // mill's" until the person changes it. Not a question; outside the counts.
  S.typicalFill = {};
  function typicalHeaderLink() {
    var th = M.typical_headers || [];
    if (!th.length) { return ''; }
    return '<div id="typical-header"><p class="small typlink">Fill in a typical header for ' + th.map(function (t, i) {
      return (i ? ' / ' : '') + '<button type="button" class="btn link" data-typical-header="' + esc(t.id) + '" title="' + esc(t.label + '. ' + t.note) + '">' + esc(t.words) + '</button>';
    }).join('') + ' <span class="soft">(typical values from the literature, not your mill\'s; only the spray answers)</span></p>' +
      (S.typicalInfo ? '<p class="small typinfo" role="status">' + esc(S.typicalInfo) + '</p>' : '') + '</div>';
  }
  function typicalFillLine(q, ctx) {
    var f = ctx && ctx.prefix === 'f' && S.typicalFill ? S.typicalFill[q.id] : null;
    if (!f) { return ''; }
    return '<div class="typical"><span class="badge suggest">' + esc(f.origin) + '</span> ' + esc(f.where ? 'Value ' + f.where + ', from a typical header for ' + f.words + '.' : 'From a typical header for ' + f.words + '.') + '</div>';
  }
  function fillTypicalHeader(id) {
    var t = (M.typical_headers || []).filter(function (x) { return x.id === id; })[0];
    if (!t) { return; }
    var n = 0;
    Object.keys(t.values).forEach(function (k) {
      if (!Q[k]) { return; }
      setVal(k, clone(t.values[k]), Q[k].origin_tracked ? {origin: 'estimated', typical: true} : {typical: true});
      S.typicalFill[k] = {origin: t.origin_words, words: t.words, where: (t.where || {})[k] || ''};
      n += 1;
    });
    S.typicalInfo = 'Filled in ' + n + ' spray answers from a typical header for ' + t.words + ' (' + t.label + '). ' + t.note;
    touch(); scheduleCheck(); render();
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('[data-typical-header]');
    if (b) { e.preventDefault(); fillTypicalHeader(b.dataset.typicalHeader); }
  });
