  // ------------------------------------------------------------------ a data sheet for the shopfloor (SPEC28 package 7b)
  // Two quiet links on the first step of each way in: "Get a data sheet" (a small dialog: the
  // groups to include and the form; POST /api/sheet/make answers with the file) and "Fill in from
  // a data sheet" (the file is read here and sent in base64 to POST /api/sheet/read, which
  // answers with the review). Nothing is applied before "Apply"; the accepted values then become
  // answers with their origin mark and the normal check runs. Every word and status comes from
  // the app (physicroll.band_sheet); the page counts only the answers it would replace.
  var SHEET_MAX_BYTES = 700 * 1024;
  var SHEET_TOO_LARGE = 'A data sheet is normally far smaller: check that you chose the right file.';
  var SHEET_FORMS = [['xlsx', 'Excel workbook (.xlsx)', 'to fill in on a computer or a phone'],
    ['json', 'JSON file (.json)', 'for scripts and SCADA exports'],
    ['html', 'A page to print (.html)', 'to fill in on paper; it is not read back']];
  function sheetLine() {
    return '<p class="sheetline noprint"><span class="small soft">Collecting the values away from the computer?</span> <span class="sl-links">' +
      '<button type="button" class="btn link" data-sheet-get="1">Get a data sheet</button><span class="soft sl-dot" aria-hidden="true">·</span>' +
      '<button type="button" class="btn link" data-sheet-fill="1">Fill in from a data sheet</button></span>' +
      '<input type="file" id="sheetfile" class="hidden" accept=".xlsx,.xlsm,.json,application/json,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,application/vnd.ms-excel.sheet.macroEnabled.12" tabindex="-1" aria-hidden="true"></p>';
  }
  // the groups the dialog offers (band_sheet.group_choices): on the set-up path its three folds
  // of "Your mill" and "Your recipe values" first, then the add-on groups
  function sheetGroups() {
    var out = [], st = model().setup || {}, ad = model().addons || {};
    if (isSetup()) {
      (M.setup_mill_folds || []).forEach(function (g) { out.push({id: g.id, title: g.title, filled: !!(st[g.id] || {}).filled}); });
      (M.recipe_folds || []).forEach(function (g) { if (g.id === 'recipe_values') { out.push({id: g.id, title: g.title, filled: !!(st[g.id] || {}).filled}); } });
    }
    M.addon_groups.forEach(function (g) { out.push({id: g.id, title: g.title, filled: !!(ad[g.id] || {}).filled}); });
    return out;
  }
  function productName(pid) {
    var n = null;
    M.products.forEach(function (gr) { gr.products.forEach(function (p) { if (p.id === pid) { n = p.name; } }); });
    return n;
  }
  // a dialog of the page's pattern: takes the focus, gives it back to the control used; Escape
  // closes it
  function sheetDialog(html, back, label) {
    var dlg = document.createElement('dialog');
    dlg.className = 'ask sheetdlg'; dlg.setAttribute('aria-labelledby', label);
    dlg.innerHTML = html;
    document.body.appendChild(dlg);
    dlg.closeIt = function () {
      if (dlg.open) { dlg.close(); } dlg.remove();
      if (back && back.isConnected && back.focus) { back.focus({preventScroll: true}); }
    };
    dlg.addEventListener('cancel', function (e) { e.preventDefault(); dlg.closeIt(); });
    if (dlg.showModal) { dlg.showModal(); } else { dlg.setAttribute('open', ''); }
    return dlg;
  }
  function forLine() {
    var w = M.ways_in.filter(function (x) { return x.id === way(); })[0], pid = val('product');
    return '<p class="small">For: <strong>' + esc(w ? w.title : '') + '</strong> · starting point: <strong>' + esc(preset().label) +
      '</strong> · product: <strong>' + esc(pid ? productName(pid) || pid : 'not chosen') + '</strong></p>';
  }
  function openSheetGet(btn) {
    var gs = sheetGroups();
    var h = '<h2 id="sg-t">Get a data sheet</h2>' + forLine() +
      '<p class="small soft">It lists every value the app asks for these choices, with its meaning, unit and default. For other choices, change the form first.</p>' +
      '<fieldset class="sg-forms"><legend>Form</legend>' + SHEET_FORMS.map(function (f, i) {
        return '<label class="chk"><input type="radio" name="sg-form" value="' + f[0] + '"' + (i === 0 ? ' checked' : '') + '> ' + esc(f[1]) + ' <span class="small soft">' + esc(f[2]) + '</span></label>';
      }).join('') + '</fieldset>' +
      '<fieldset class="sg-groups"><legend>Add-on groups to include <button type="button" class="btn link" data-sg-all="1">Tick all</button></legend>' +
      '<p class="small soft">The questions of each step are always in. Ticked: the groups that already hold values.</p><ul>' +
      gs.map(function (g) { return '<li><label class="chk"><input type="checkbox" value="' + esc(g.id) + '"' + (g.filled ? ' checked' : '') + '> ' + esc(g.title) + '</label></li>'; }).join('') + '</ul></fieldset>' +
      '<p class="err" role="alert" id="sg-err"></p>' +
      '<div class="askbtns"><button type="button" class="btn" data-sg-no="1">Cancel</button><button type="button" class="btn primary" data-sg-yes="1">Download</button></div>';
    var dlg = sheetDialog(h, btn, 'sg-t');
    dlg.addEventListener('click', function (e) {
      var t = e.target.closest('button'); if (!t) { return; }
      if (t.dataset.sgNo) { dlg.closeIt(); }
      else if (t.dataset.sgAll) { dlg.querySelectorAll('.sg-groups input').forEach(function (c) { c.checked = true; }); }
      else if (t.dataset.sgYes) { sheetDownload(dlg, t); }
    });
    dlg.querySelector('[data-sg-yes]').focus({preventScroll: true}); dlg.scrollTop = 0;
  }
  function sheetDownload(dlg, btn) {
    var groups = Array.prototype.slice.call(dlg.querySelectorAll('.sg-groups input:checked')).map(function (c) { return c.value; });
    var f = dlg.querySelector('input[name="sg-form"]:checked'), form = f ? f.value : 'xlsx';
    var b = body(); b.groups = groups; b.form = form;
    var err = dlg.querySelector('#sg-err');
    btn.disabled = true; btn.textContent = 'Making the sheet…'; err.textContent = '';
    postFile('/api/sheet/make', b).then(function (res) {
      btn.disabled = false; btn.textContent = 'Download';
      if (!res.blob) { err.textContent = res.text; return; }
      var a = document.createElement('a'); a.href = URL.createObjectURL(res.blob);
      a.download = 'data-sheet-' + way() + '.' + form;
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () { URL.revokeObjectURL(a.href); }, 60000);
      dlg.closeIt(); announce('The data sheet was made: ' + a.download);
    }).catch(pageFailed);
  }
  // a POST whose answer is a file: {blob} or {text} (the app's refusal in its words)
  function postFile(path, b) {
    var ctl = window.AbortController ? new AbortController() : null, timer = null;
    var opt = {method: 'POST', headers: {'X-Band-App-Token': TOKEN, 'Content-Type': 'application/json'}, body: JSON.stringify(b)};
    if (ctl) { opt.signal = ctl.signal; timer = setTimeout(function () { ctl.abort(); }, LIMIT_MS.other); }
    return fetch(path, opt).then(function (r) {
      if (r.ok) { return r.blob().then(function (x) { if (timer) { clearTimeout(timer); } connBack(); return {blob: x}; }); }
      return r.json().then(function (d) {
        if (timer) { clearTimeout(timer); }
        if (r.status === 403 && d && d.error && d.error.code === 'token') { return tokenRefused(); }
        return {text: (d.error || {}).text || 'The data sheet could not be made. Try again.'};
      }, function () { if (timer) { clearTimeout(timer); } return {text: 'The data sheet could not be made. Try again.'}; });
    }, function () { if (timer) { clearTimeout(timer); } connLost(); return {text: NO_ANSWER_TEXT}; });
  }
  function pickSheetFile() { var f = document.getElementById('sheetfile'); if (f) { f.click(); } }
  function readSheetFile(file) {
    if (!file) { return; }
    if (file.size > SHEET_MAX_BYTES) { alertBox(SHEET_TOO_LARGE); return; }
    var reader = new FileReader();
    reader.onload = function () {
      var bytes = new Uint8Array(reader.result), bin = '';
      for (var i = 0; i < bytes.length; i += 8192) { bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 8192)); }
      var b = body(); b.file = window.btoa(bin);
      var req = ++S.openReq, rev = S.rev;
      api('POST', '/api/sheet/read', b).then(function (r) {
        if (req !== S.openReq) { return; }                 // a later file was chosen
        if (r.status !== 200) { alertBox((r.data.error || {}).text || 'The data sheet could not be read. Choose the file again.'); return; }
        if (rev !== S.rev) { alertBox('The answers changed while the data sheet was being read. Choose the file again.'); return; }
        sheetReview(r.data);
      }).catch(pageFailed);
    };
    reader.readAsArrayBuffer(file);
  }
  // the answers the person gave that "Apply" would change (the page's own count, as askFirst's)
  function sheetReplaces(acc) {
    var n = 0;
    acc.forEach(function (a) {
      var k = a.id;
      if (!Q[k] || !S.touched[k] || (S.dependent && S.dependent[k])) { return; }
      var cur = val(k);
      if (same(cur, pv(k)) && (!Q[k].origin_tracked || (S.answers.origins[k] || 'preset') === 'preset')) { return; }
      if (same(cur, a.value) && (!Q[k].origin_tracked || S.answers.origins[k] === (a.origin || 'estimated'))) { return; }
      n += 1;
    });
    return n;
  }
  function sheetItems(list, accepted) {
    return '<ul>' + list.map(function (x) {
      return '<li><span class="sq">' + esc(x.question) + '</span> <span class="sv">' + esc(x.value_text || '(empty)') + '</span>' +
        (accepted ? (x.origin ? ' <span class="badge sm-' + esc(x.origin) + '">' + esc(x.origin) + '</span>' : '') :
          '<br><span class="small"><span class="sst">' + esc(x.status_words) + ':</span> ' + esc(x.reason) + '</span>') + '</li>';
    }).join('') + '</ul>';
  }
  function sheetReview(rv) {
    var c = rv.counts, sh = rv.sheet, n = sheetReplaces(rv.accepted);
    var can = rv.accepted.length > 0 || !!rv.case_name;
    var h = '<h2 id="sr-t">What the data sheet holds</h2>' +
      '<p class="small soft">Made by ' + esc(sh.tool_version || 'an earlier version') + (sh.made ? ' on ' + esc(sh.made) : '') + (sh.preset ? ' for ' + esc(sh.preset) : '') + (sh.product && sh.product !== 'not chosen' ? ', ' + esc(sh.product) : '') + '.</p>' +
      (rv.note ? '<p class="small soft sd-note" role="note">' + esc(rv.note) + '</p>' : '') +
      (rv.made_for ? '<p class="sd-warn" role="note">' + esc(rv.made_for) + ' The values are read for the current one; switch first if you want the other.</p>' : '') +
      '<p class="sd-counts"><strong>' + c.read + ' value' + (c.read === 1 ? '' : 's') + ' read, ' + c.look + ' need' + (c.look === 1 ? 's' : '') + ' a look, ' + c.unused + ' not used.</strong> <span class="small soft">' + c.empty + ' left empty.</span></p>' +
      (n ? '<p class="sd-replace">This replaces ' + answersWord(n) + ' you gave.</p>' : '') +
      (rv.case_name ? '<p class="small">Name of this case: <strong>' + esc(rv.case_name) + '</strong></p>' : '') +
      (rv.look.length ? '<details class="sd-list sd-look" open><summary>Need a look, not applied (' + rv.look.length + ')</summary>' + sheetItems(rv.look) + '</details>' : '') +
      (rv.unused.length ? '<details class="sd-list sd-unused"' + (rv.unused.length <= 6 ? ' open' : '') + '><summary>Not used (' + rv.unused.length + ')</summary>' + sheetItems(rv.unused) + '</details>' : '') +
      (rv.accepted.length ? '<details class="sd-list sd-acc"><summary>Will be filled in (' + rv.accepted.length + ')</summary>' + sheetItems(rv.accepted, true) + '</details>' : '<p class="small">Nothing to fill in.</p>') +
      '<div class="askbtns"><button type="button" class="btn" data-sd-no="1">' + (can ? 'Cancel' : 'Close') + '</button>' +
      (can ? '<button type="button" class="btn primary" data-sd-yes="1">Apply</button>' : '') + '</div>';
    var dlg = sheetDialog(h, document.querySelector('[data-sheet-fill]'), 'sr-t'), rev = S.rev;
    dlg.addEventListener('click', function (e) {
      var t = e.target.closest('button'); if (!t) { return; }
      if (t.dataset.sdNo) { dlg.closeIt(); }
      else if (t.dataset.sdYes) {
        dlg.closeIt();
        if (rev !== S.rev) { alertBox('The answers changed while the review was open. Choose the file again.'); return; }
        applySheet(rv);
      }
    });
    (dlg.querySelector('[data-sd-yes]') || dlg.querySelector('[data-sd-no]')).focus({preventScroll: true}); dlg.scrollTop = 0;
  }
  function applySheet(rv) {
    var ids = rv.accepted.map(function (a) { return a.id; });
    rv.accepted.forEach(function (a) {
      if (!Q[a.id]) { return; }
      setVal(a.id, a.value, Q[a.id].origin_tracked ? {origin: a.origin || 'estimated', both: ids.indexOf(TWIN[a.id]) >= 0} : {});
    });
    if (rv.case_name) { S.answers.name = rv.case_name; }
    touch();
    S.sheetNote = {applied: rv.accepted.length, look: rv.look.filter(function (x) { return x.goto; }), lookAll: rv.look.length};
    render();
    var nt = document.getElementById('sheetnote'); if (nt) { nt.focus({preventScroll: true}); nt.scrollIntoView({block: 'nearest'}); }
    checkNow().catch(pageFailed);
  }
  // after "Apply": what was filled in, and each value that needs a look with "Go to the question"
  function sheetNoteHtml() {
    var n = S.sheetNote;
    if (!n) { return ''; }
    return '<div class="sheetnote" id="sheetnote" tabindex="-1" role="status"><p><strong>Filled in ' + n.applied + ' value' + (n.applied === 1 ? '' : 's') + ' from the data sheet.</strong>' +
      (n.lookAll ? ' ' + n.lookAll + ' need' + (n.lookAll === 1 ? 's' : '') + ' a look and ' + (n.lookAll === 1 ? 'was' : 'were') + ' not applied' + (n.look.length ? ':' : '.') : ' Their marks say where each comes from.') + '</p>' +
      (n.look.length ? '<ul>' + n.look.map(function (x) {
        return '<li><span class="sq">' + esc(x.question) + '</span> <button type="button" class="btn link" data-goto="' + esc(x.goto) + '">Go to the question</button><br><span class="small">' + esc(x.reason) + '</span></li>';
      }).join('') + '</ul>' : '') + '<button type="button" class="btn link sn-close" data-sheet-note-close="1">Close this note</button></div>';
  }
