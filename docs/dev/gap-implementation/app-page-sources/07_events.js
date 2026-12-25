  // ------------------------------------------------------------------ render and navigation
  function render() {
    var active = document.activeElement && document.activeElement.id;
    var y = window.scrollY;
    if (S.view === 'front') { renderFront(); return; }
    if (S.view === 'input') { renderInput(); S.drawnKey = drawnState(); }
    renderDrawer(); positionNote();
    if (active) { var a = document.getElementById(active); if (a) { a.focus({preventScroll: true}); } }
    restoreFocus();
    markBusy();
    window.scrollTo(0, y);
  }
  function goStep(step, qid) {
    S.view = 'input'; S.step = step;
    stopPoll(); resumeCheck();
    renderInput(); renderDrawer(); S.drawnKey = drawnState();
    histSet({screen: 'step', way: way(), step: S.step}); schedulePersist(); positionNote();
    if (qid) {
      var node = document.getElementById('f-q-' + qid);
      if (node) {
        for (var det = node.closest('details'); det; det = det.parentElement && det.parentElement.closest('details')) { det.open = true; }
        node.scrollIntoView({block: 'center'}); node.classList.add('flash');
        var inp = node.querySelector('input,select,button'); if (inp) { inp.focus({preventScroll: true}); }
      }
    } else { window.scrollTo(0, 0); }
  }

  // leaving the current view: replies that would change the view or the result are dropped
  function stopPoll() { S.nav += 1; if (S.poll) { clearTimeout(S.poll); S.poll = null; } if (CONN.down) { setTimeout(paintConn, 0); } }
  function openRun(id, opts) {
    stopPoll(); S.starting = false;
    S.drawer = false; renderDrawer();
    S.openChecks = {}; S.pending = {}; S.compare = opts && opts.keepCompare ? S.compare : null; S.whatif = null; S.openCause = null; S.notesOpen = false;
    S.view = 'run'; holdCheck();
    histSet({screen: 'run', id: id}); positionNote();
    poll(id, true);
  }
  function poll(id, first, tries) {
    var nav = S.nav;
    api('GET', '/api/runs/' + id).then(function (r) {
      if (nav !== S.nav) { return; }                      // another run or view opened since
      // SPEC28 4.1: no answer (the app stopped, or the time limit passed): the view stays, says
      // so and asks again (1, 2, 4, 8, then every 15 s, and at once when the app answers)
      if (r.status === 0) {
        pollTrouble(id);
        var again = function () { if (nav === S.nav && S.poll) { clearTimeout(S.poll); S.poll = null; poll(id, first, (tries || 0) + 1); } };
        S.poll = setTimeout(again, retryDelay(tries || 0));
        whenBack('poll', again);
        return;
      }
      // SPEC28 4.7: a run that is not in the runs folder (deleted here or in another window)
      if (r.status === 404) { S.poll = null; renderGone(false); return; }
      if (r.status !== 200) { var et = (r.data.error || {}).text || 'This run cannot be opened.'; app.innerHTML = '<div class="wrap"><div class="card errorbox" role="alert"><p>' + esc(et) + '</p>' + logButton(et) + '<button type="button" class="btn" data-back-input="1">Back to the answers</button></div></div>'; return; }
      var st = r.data, run = st.run;
      pollTrouble(null);
      S.run = run;
      watchUpdate(run);
      if (run.status === 'queued' || run.status === 'running') {
        if (first || !document.getElementById('elapsed')) { renderRunning(st); }
        else { updateRunning(st); }
        S.poll = setTimeout(function () { poll(id, false); }, 700);
        return;
      }
      S.poll = null;
      var fromWaiting = !!document.getElementById('elapsed');
      if (S.doneRun && S.doneRun.id === run.id && !document.hidden) { clearDone(); }
      if (run.status === 'done' && run.summary_error) { renderSummaryError(st); return; }
      // SPEC28 package 3: a summary this page cannot read is not drawn (its report and files are)
      if (run.status === 'done' && !summaryReadable(st.summary)) { renderUnreadable(st); return; }
      if (run.status !== 'done') {
        api('GET', '/api/runs/' + id + '/answers.json').then(function (a) { if (nav !== S.nav) { return; } S.runAnswers = a.status === 200 ? a.data.answers : null; renderFailed(st); }).catch(pageFailed);
        return;
      }
      Promise.all([api('GET', '/api/runs/' + id + '/answers.json'),
        run.base_run_id && !run.base_deleted ? api('GET', '/api/runs/' + run.base_run_id) : Promise.resolve(null)]).then(function (res) {
        if (nav !== S.nav) { return; }
        S.runAnswers = res[0].status === 200 ? res[0].data.answers : null;
        S.baseSummary = res[1] && res[1].status === 200 && summaryReadable(res[1].data.summary) ? res[1].data.summary : null;
        S.sensRuns = st.sensitivity_runs || [];
        if (st.summary && st.summary.way_in === 'setup' && S.wayIn !== 'setup') { S.wayIn = 'setup'; }
        renderResult(st);
        // after "Update the result" the result opens at the shortlist, its change line on top
        if (S.afterUpdate === run.id && document.getElementById('shortlist')) { S.afterUpdate = null; window.scrollTo(0, 0); jumpTo('shortlist'); }
        // package 3 (finding 4): a finished second step opens at "What moves the closest limits"
        else if ((first || fromWaiting) && run.kind === 'sensitivity' && document.getElementById('setup-moves')) { window.scrollTo(0, 0); jumpTo('setup-moves'); }
        else if (first || fromWaiting) { window.scrollTo(0, 0); var hd = app.querySelector('.headline .text, .setup-top h2'); if (hd) { hd.setAttribute('tabindex', '-1'); hd.focus({preventScroll: true}); } }
      }).catch(pageFailed);
    }).catch(pageFailed);
  }
  // SPEC28 4.1: the line of the waiting view while the app does not answer (null: answered). A
  // run opened while the app does not answer gets a waiting card of its own
  function pollTrouble(id) {
    var line = document.getElementById('run-conn');
    if (id === null) { if (line && !line.hidden) { line.hidden = true; line.textContent = ''; paintConn(); } return; }
    if (!line && !document.getElementById('elapsed')) {
      app.innerHTML = '<div class="wrap"><section class="card running"><div class="runhead"><div class="spinner" aria-hidden="true"></div><div>' +
        '<h2 id="run-title">Opening the run</h2></div></div><p class="connline" id="run-conn" role="status" hidden></p>' +
        '<div class="takeaway"><button type="button" class="btn" data-back-input="1">Back to the answers</button></div></section></div>';
      line = document.getElementById('run-conn');
    }
    if (line && line.hidden) { line.hidden = false; line.innerHTML = '<strong>' + CONN_LINE + '</strong> <span class="small">' + CONN_HINT + '</span>'; }
    paintConn();                                  // the line says it here: the bar is not shown
  }
  var CONN_LINE = 'The app does not answer. Trying again…', CONN_HINT = 'If you closed the app, start it again.';
  // SPEC28 4.7: the run shown is no longer in the runs folder: deleted here (true) or elsewhere
  function renderGone(here) {
    stopPoll(); S.run = null; S.summary = null; S.compare = null;
    app.innerHTML = '<div class="wrap"><section class="card banner" role="status"><h2 tabindex="-1" id="gone-h">' + (here ? 'The run was deleted' : 'This run is no longer here') + '</h2>' +
      '<p>' + (here ? 'Its folder was removed from this computer.' : 'It was deleted, perhaps in another window.') + '</p>' +
      '<div class="takeaway"><button type="button" class="btn primary" data-new="1">New screening</button><button type="button" class="btn" data-drawer="1">Previous runs</button></div></section></div>';
    var h = document.getElementById('gone-h'); if (h && here && !S.drawer) { h.focus({preventScroll: true}); }
  }
  // an action on the run shown was refused with 404: if the run itself is gone, say so;
  // otherwise the action's own message
  function goneOr(id, otherwise) {
    api('GET', '/api/runs/' + id).then(function (s) { if (s.status === 404) { renderGone(false); } else { otherwise(); } }).catch(pageFailed);
  }
  // a chip of the result bar: the card's heading lands below the bar (its scroll margin) and
  // takes the focus
  function jumpTo(id) {
    var sec = document.getElementById(id);
    // issue 88: the computed blocks are not drawn while the table shows one kind of row only
    if (!sec && (id === 'break-indicators' || id === 'output-energy')) { sec = document.getElementById('setup-table'); announce('Show every kind of row in the table to see this part.'); }
    if (!sec) { return; }
    var fold = sec.querySelector('details[data-jumpopen]');
    // issue 88: the full list of checks; kept open when the result is drawn again (a resize)
    if (fold) { fold.open = true; if (fold.dataset.more) { S.openMore = S.openMore || {}; S.openMore[fold.dataset.more] = true; } }
    sec.scrollIntoView({block: 'start'});
    focusHead(headOf(sec));
  }
  function headOf(sec) { return sec.matches('h2, summary') ? sec : sec.querySelector('h2, :scope > summary') || sec; }
  function focusHead(hd) {
    if (hd.tagName !== 'SUMMARY' && !hd.hasAttribute('tabindex')) { hd.setAttribute('tabindex', '-1'); }
    hd.focus({preventScroll: true});
  }
  // what has the focus and no id of its own: the heading a chip jumped to, or the title of a fold
  // whose state is kept. Returns how to find it again once the result is drawn anew
  function focusPlace() {
    var a = document.activeElement;
    if (!a || a === document.body || a.id || !app.contains(a)) { return null; }
    var fold = a.tagName === 'SUMMARY' && a.parentNode.dataset.more, sec = a.closest('[id]');
    if (fold) { return function () { return app.querySelector('details[data-more="' + fold + '"] > summary'); }; }
    if (sec && sec !== app && headOf(sec) === a) { var id = sec.id; return function () { var s = document.getElementById(id); return s && headOf(s); }; }
    return null;
  }
  function rerenderResult() {
    var y = window.scrollY, active = document.activeElement && document.activeElement.id;
    var key = document.activeElement && document.activeElement.getAttribute && document.activeElement.getAttribute('data-cause');
    var place = focusPlace(), at = place && document.activeElement.getBoundingClientRect().top;
    renderResult({run: S.run, summary: S.summary});
    if (active && document.getElementById(active)) { document.getElementById(active).focus({preventScroll: true}); }
    else if (key) { var b = app.querySelector('[data-cause="' + key + '"]'); if (b) { b.focus({preventScroll: true}); } }
    window.scrollTo(0, y);
    // issue 88: a redraw (250 ms after a resize) must not take the focus from the heading a chip has
    // just jumped to, nor move it on the screen
    var hd = place && place();
    if (hd) { focusHead(hd); window.scrollBy(0, hd.getBoundingClientRect().top - at); }
  }

  // SPEC28 4.3: one click starts one run: the button is off from the click (before the inputs
  // settle) until the start is refused; the start carries an id the app starts once
  function runButton(on) { S.starting = !on; var btn = document.getElementById('runbtn'); if (btn) { btn.disabled = !on; } }
  function runMsg(text) { var m = document.getElementById('runmsg'); if (m) { m.textContent = text || ''; m.classList.toggle('err', !!text); } }
  function startRun() {
    if (S.starting) { return; }
    runButton(false);
    // first let pending edits and checks settle, so the run starts from what is drawn
    settle().then(startRunNow).catch(pageFailed);
  }
  function startRunNow() {
    S.runTried = true;       // from now on an empty product is marked as any other answer
    if (S.generalError || Object.keys(S.errors).length) {
      runButton(true);
      var first = Object.keys(S.errors)[0];
      if (first && Q[first]) { goStep(stepOf(first), first); }
      markErrors(); updateSide();
      return;
    }
    var b = body(), rev = S.rev, nav = S.nav; b.profile = S.profile;
    if (isSetup() && setupViewQ()) { b.display = {setup_view: setupViewNow()}; }     // SPEC28 package 9: beside the answers, never in them
    runButton(false);
    startCall('/api/runs', b, nav, function (waiting) { runMsg(waiting ? CONN_LINE : ''); }).then(function (r) {
      // the run is what was pressed; it is opened unless the person went elsewhere meanwhile
      if (r.status === 202) { answersRan(rev); if (nav === S.nav) { openRun(r.data.id); } else { runButton(true); } return; }
      runButton(true);
      if (r.status === 0) { return; }                    // the person went elsewhere meanwhile
      if (!accept(rev)) { runCheck().catch(pageFailed); return; }          // refused for inputs no longer held
      var e = r.data.error || {text: 'The run could not be started.'};
      var patched = applyReconciled(r.data);
      if (patched) { touch(); }
      if (patched || (r.data.reconciled || []).length) {
        // a run is never started from answers the person has not seen: show the redrawn header
        S.check = null; runCheck().catch(pageFailed);
        goStep(Q[e.question] ? stepOf(e.question) : S.step, e.question);
        return;
      }
      if (e.question) { S.errors[e.question] = e.text; goStep(Q[e.question] ? stepOf(e.question) : S.step, e.question); markErrors(); }
      else { S.generalError = e.text; updateSide(); }
    }).catch(pageFailed);
  }

  function setPreset(id, info) {
    var keepSteps = ['see', 'rolling'];
    S.bannerBack = null; S.bannerSpot = null; S.sheetNote = null;
    touch(); S.ctx += 1;
    S.presetId = id;
    var p = preset();
    var keepVals = {}, keepOr = {};
    if (p.kind === 'mill') {
      // pull request 12 review: an answer left at the old mill's typical value ("preset") takes
      // the new mill's typical value; only the person's own values are kept
      Object.keys(S.touched).forEach(function (k) { if (Q[k] && keepSteps.indexOf(stepOf(k)) >= 0 && !(Q[k].origin_tracked && (S.answers.origins[k] || 'preset') === 'preset')) { keepVals[k] = S.answers.values[k]; keepOr[k] = S.answers.origins[k]; } });
    }
    S.answers.values = clone(p.answers.values);
    S.answers.origins = clone(p.answers.origins);
    S.answers.own_mill = !!p.answers.own_mill;
    if (p.kind !== 'mill') { S.touched = {}; S.answers.name = p.kind === 'example' ? p.label : (p.answers.name || ''); } else {
      Object.keys(keepVals).forEach(function (k) { S.answers.values[k] = keepVals[k]; if (keepOr[k]) { S.answers.origins[k] = keepOr[k]; } });
      var t = {}; Object.keys(keepVals).forEach(function (k) { t[k] = true; }); S.touched = t;
    }
    var dep = {}; Object.keys(S.dependent || {}).forEach(function (k) { if (S.touched[k]) { dep[k] = true; } }); S.dependent = dep;
    if (S.provBack) { S.provBack = {}; }
    S.suggested = {}; S.check = null; S.errors = {}; S.generalError = null; S.productInfo = null; S.runTried = false;
    S.model = null; S.modelKey = null; S.modelStale = false; S.notices = {};
    S.banner = p.kind === 'example' && p.way_in === 'setup' ? 'Loaded "' + p.label + '". Its mill values are synthetic, not your mill.' :
      p.kind === 'example' ? 'Loaded "' + p.label + '". Its observations were generated by the model, not seen on a plant.' :
      p.kind === 'file' ? 'Opened the case file. Its values are shown as your answers.' : null;
    // a starting point that asks for the sensitivity run: never run unannounced (both ways)
    if (p.sensitivity_asked) {
      S.banner = (S.banner ? S.banner + ' ' : '') + (isSetup() ? 'It asks for the sensitivity run ("what moves it"): it is not run with the table; the result offers it as its own step.' :
        'It asks for the sensitivity run of a set-up check ("what moves it"): it is not run here; it is offered on the set-up path ("Check a set-up"), on the result.');
    }
    // SPEC25 package 9: a starting point that asks for "Along the coil" (decision: run with the table)
    if (p.along_coil_asked && p.kind !== 'example') {
      S.banner = (S.banner ? S.banner + ' ' : '') + (isSetup() ? 'It asks for "Along the coil": that is computed with the table and shown on the result (see the line beside the run button).' :
        'It asks for "Along the coil" of a set-up check: it is not computed here; it is offered on the set-up path ("Check a set-up").');
    }
    scheduleCheck();
  }

  function cycleNozzle(i) {
    // the server applies the rule; the drawing shows the state it then reports
    sendEdit({op: 'cycle', index: i}, '[data-noz="' + i + '"]', function () {
      var h = model().header, n = h && h.nozzles[i];
      if (n) { announce('Nozzle ' + n.number + ': ' + n.state); }
    });
  }
  var live = null;
  function announce(t) {
    if (!live) { live = document.createElement('div'); live.className = 'sr'; live.setAttribute('aria-live', 'polite'); document.body.appendChild(live); }
    live.textContent = t;
  }

  // a typed band position outside the strip is refused at the field with a plain message (it
  // was moved to the edge without a word); clicks, drags and arrow keys stay on the strip
  function bandInRange(mm, node) {
    var wmm = Math.round(model().strip.width_m * 1000);
    var bad = !(mm >= 0 && mm <= wmm);
    S.bandErr = bad ? mm.toLocaleString('en-GB') + ' mm is not on the strip: it is ' + wmm.toLocaleString('en-GB') +
      ' mm wide. Enter a position from 0 to ' + wmm.toLocaleString('en-GB') + ' mm from the strip edge.' : null;
    var box = document.getElementById('bp-err');
    if (box) { box.textContent = S.bandErr || ''; }
    if (node) { node.setAttribute('aria-invalid', bad ? 'true' : 'false'); }
    return !bad;
  }
  function setBands(list, focusIndex) {
    var wmm = Math.round(model().strip.width_m * 1000);
    list = list.map(function (x) { return Math.max(0, Math.min(wmm, Math.round(x))); });
    setVal('band_positions', list.length ? list : null);
    // drawn when the server's model of the new case arrives (redrawn on any difference)
    S.focusSel = focusIndex !== undefined ? '[data-band="' + focusIndex + '"]' : null;
    checkNow().catch(pageFailed);
  }
  // edits compose on the stored answer (what was typed); what is drawn is the model
  function bandsList() { var v = val('band_positions'); return Array.isArray(v) ? v.slice() : []; }
  function svgMm(svg, evt) {
    var pt = svg.createSVGPoint(); pt.x = evt.clientX; pt.y = evt.clientY;
    var p = pt.matrixTransform(svg.getScreenCTM().inverse());
    var ml = Number(svg.getAttribute('data-ml')), sx = Number(svg.getAttribute('data-sx')), edge = Number(svg.getAttribute('data-edge'));
    return ((p.x - ml) / sx - edge) * 1000;
  }

  // pending changes (check-and-update loop) or form answers
  function ctxOf(node) { return node.closest('.inline-q') ? 'p' : 'f'; }
  function store(id, v, node) {
    if (ctxOf(node) === 'p') { S.pending[id] = v; rerenderResult(); return; }
    setVal(id, v);
  }

  // ------------------------------------------------------------------ events
  document.addEventListener('click', function (e) {
    var t = e.target.closest('[data-way],[data-way-kind],[data-front],[data-pass],[data-sens],[data-step],[data-run],[data-cause],[data-answer],[data-check],[data-update],[data-discard],[data-open-run],[data-rerun],[data-cancel],[data-back-input],[data-goto],[data-report],[data-download],[data-print],[data-drawer],[data-trywhatif],[data-wstep],[data-list-add],[data-list-del],[data-route-use],[data-band-add],[data-band-del],[data-band-clear],[data-noz],[data-noz-reset],[data-noz-init],[data-defaults],[data-new],[data-mark],[data-clear-group],[data-open-section],[data-est-row],[data-est-all],[data-jump],[data-example],[data-prov],[data-prov-reset],[data-reload],[data-runs-retry],[data-del-ask],[data-del-keep],[data-del-yes],[data-quit],[data-open-folder],[data-sheet-get],[data-sheet-fill],[data-sheet-note-close]');
    if (!t) { var m = e.target.closest('.mark'); if (m) { showTip(m); } return; }
    var d = t.dataset;
    if (d.way) { chooseWay(d.way); }
    else if (d.wayKind) { chooseKind(d.wayKind); }
    else if (d.front) { stopPoll(); renderFront(); }
    else if (d.pass) {
      pickPassTab(d.pass); rerenderResult();
      if (d.gotoTable) { var tb = document.getElementById('setup-table'); if (tb) { tb.scrollIntoView({block: 'start'}); } }
      var tab = app.querySelector('.ptab[data-pass="' + d.pass.replace(/"/g, '\\"') + '"]'); if (tab && !d.gotoTable) { tab.focus({preventScroll: true}); }
    }
    else if (d.sens) {
      var navS = S.nav; t.disabled = true;
      startCall('/api/runs/' + d.sens + '/sensitivity', {}, navS).then(function (r) { if (navS !== S.nav) { return; } if (r.status === 202) { openRun(r.data.id); } else if (r.status === 404) { goneOr(d.sens, function () { t.disabled = false; alertBox((r.data.error || {}).text); }); } else { t.disabled = false; alertBox((r.data.error || {}).text); } }).catch(pageFailed);
    }
    else if (d.step) { goStep(d.step); }
    else if (d.run) { startRun(); }
    else if (d.cause) { S.openCause = S.openCause === d.cause ? null : d.cause; rerenderResult(); var dd = document.getElementById('detail-' + d.cause); if (dd) { dd.scrollIntoView({block: 'nearest'}); } }
    else if (d.answer) { var k = 'nl-' + S.openCause + '-' + d.answer; S.openChecks[k] = !S.openChecks[k]; rerenderResult(); }
    else if (d.check) { S.openChecks[d.check] = !S.openChecks[d.check]; rerenderResult(); }
    else if (d.update) {
      var navU = S.nav, upId = S.run.id; t.disabled = true;
      startCall('/api/runs/' + upId + '/variant', {changes: S.pending, profile: S.run.profile, kind: 'update', label: String(S.run.stored_name || S.run.name || '').replace(/ \((updated|what-if)\)$/, '') + ' (updated)'}, navU).then(function (r) {
        if (navU !== S.nav) { return; }
        t.disabled = false;
        if (r.status === 202) { S.afterUpdate = r.data.id; openRun(r.data.id); } else if (r.status === 404) { goneOr(upId, function () { alertBox((r.data.error || {}).text || 'The update could not be started.'); }); } else { alertBox((r.data.error || {}).text || 'The update could not be started.'); }
      }).catch(pageFailed);
    }
    else if (d.discard) { S.pending = {}; S.openChecks = {}; rerenderResult(); }
    else if (d.openRun) { openRun(d.openRun); }
    else if (d.rerun) { var navR = S.nav; t.disabled = true; startCall('/api/runs/' + d.rerun + '/rerun', {profile: d.profile || 'detailed'}, navR).then(function (r) { if (navR !== S.nav) { return; } t.disabled = false; if (r.status === 202) { openRun(r.data.id); } else if (r.status === 404) { goneOr(d.rerun, function () { alertBox((r.data.error || {}).text); }); } else { alertBox((r.data.error || {}).text); } }).catch(pageFailed); }
    else if (d.cancel) { var navC = S.nav; api('POST', '/api/runs/' + d.cancel + '/cancel', {}).then(function () { if (navC === S.nav) { stopPoll(); poll(d.cancel, true); } }).catch(pageFailed); }
    else if (d.backInput) { if (S.run && S.view !== 'input') { reopenRun(S.run.id, null); } else { goStep(S.step); } }
    else if (d.sheetGet) { openSheetGet(t); }                 // SPEC28 package 7b
    else if (d.sheetFill) { pickSheetFile(); }
    else if (d.sheetNoteClose) { S.sheetNote = null; var sn = document.getElementById('sheetnote'); if (sn) { sn.remove(); } var sl = app.querySelector('[data-sheet-fill]'); if (sl) { sl.focus({preventScroll: true}); } }
    else if (d.goto) { if (S.view !== 'input' && S.run) { reopenRun(S.run.id, d.goto); } else { goStep(stepOf(d.goto), d.goto); } }
    else if (d.report) { apiBlob('/api/runs/' + d.report + '/report.html').then(function (b) { window.open(URL.createObjectURL(new Blob([b], {type: 'text/html'})), '_blank', 'noopener'); }, function () { goneOr(d.report, function () { alertBox('The report is not available.'); }); }).catch(pageFailed); }
    else if (d.download) {
      var dlRun = S.run;
      apiBlob('/api/runs/' + dlRun.id + '/' + d.download).then(function (b) {
        var a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = (dlRun.name || 'band').replace(/[^A-Za-z0-9_.-]+/g, '-') + '.' + d.download;
        document.body.appendChild(a); a.click(); a.remove();
      }, function () { goneOr(dlRun.id, function () { /* the file is not there: nothing to save */ }); }).catch(pageFailed);
    }
    else if (d.print) { printOnePage(d.print); }
    else if (d.drawer !== undefined) {
      if (d.drawer === '1') { S.drawer = true; refreshRuns(); } else { closeDrawer(); }
    }
    else if (d.trywhatif) { tryWhatIf(); }
    else if (d.quit) { quitApp(t); }
    else if (d.openFolder) { openFolder(d.openFolder, t); }
    else if (d.wstep) {
      var inp = document.getElementById('wi-' + d.wstep); var v = Number(inp.value) + Number(d.d);
      inp.value = Math.round(v * 1000) / 1000; S.whatif = S.whatif || {}; S.whatif[d.wstep] = Number(inp.value);
    }
    else if (d.listAdd) {
      var q = Q[d.listAdd], cur = (ctxOf(t) === 'p' ? PEND : FORM).get(q.id);
      var rows = Array.isArray(cur) ? clone(cur) : [], row = {};
      q.fields.forEach(function (f) { row[f.name] = f.kind === 'choice' && !f.optional ? f.choices[0].value : f.kind === 'numbers' ? [] : null; });
      rows.push(row); store(q.id, rows, t); if (ctxOf(t) === 'f') { render(); }
    }
    else if (d.listDel) {
      var q2 = Q[d.listDel], rows2 = clone((ctxOf(t) === 'p' ? PEND : FORM).get(q2.id) || []);
      rows2.splice(Number(d.row), 1); store(q2.id, rows2.length ? rows2 : null, t); if (ctxOf(t) === 'f') { render(); }
    }
    else if (d.routeUse) {
      var r0 = (val('route') || [])[Number(d.routeUse)];
      if (r0) {
        [['entry_gauge', 'entry_thickness_m'], ['exit_gauge', 'exit_thickness_m'], ['flow_stress', 'mean_flow_stress_pa'], ['friction', 'friction_coefficient'],
          ['entry_tension', 'entry_tension_pa'], ['exit_tension', 'exit_tension_pa'], ['exit_speed', 'exit_speed_m_s']].forEach(function (p) {
          // an estimated flow stress stays estimated on the pass (never the person's own value)
          if (isNum(r0[p[1]])) { setVal(p[0], r0[p[1]], p[0] === 'flow_stress' && r0.mean_flow_stress_estimated ? {origin: 'estimated', fromEstimate: true} : undefined); }
        });
        if (r0.mean_flow_stress_estimated && isNum(r0.mean_flow_stress_pa)) { S.answers.pass_flow_stress_estimated = true; }
        // SPEC26 3.2: a pass on a logged force with no friction: the friction is left at the
        // typical value, so the pass takes the row's force and its friction is backed out of it
        if (isNum(r0.measured_roll_force_n) && !isNum(r0.friction_coefficient)) {
          S.answers.values.friction = clone(pv('friction')); S.answers.origins.friction = 'preset'; S.touched.friction = true; touch();
        }
        render(); checkNow().catch(pageFailed);
      }
    }
    else if (d.estRow !== undefined || d.estAll) {
      // SPEC26 A3 (d): the estimated figure, recorded as estimated, on one row or on every row
      // without a flow stress
      var est = routeEstimate(), rs = clone(val('route') || []);
      if (est) {
        rs.forEach(function (row, i) {
          if ((d.estAll && !isNum(row.mean_flow_stress_pa)) || String(i) === d.estRow) { row.mean_flow_stress_pa = est.value_mpa; row.mean_flow_stress_estimated = true; }
        });
        setVal('route', rs); render(); checkNow().catch(pageFailed);
      }
    }
    else if (d.bandAdd) { var nb = document.getElementById('bp-new'), nv = Number(nb.value); if (nb.value !== '' && isFinite(nv) && bandInRange(nv, nb)) { nb.value = ''; setBands(bandsList().concat([nv]), bandsList().length); } }
    else if (d.bandDel !== undefined) { var bl = bandsList().slice(); bl.splice(Number(d.bandDel), 1); setBands(bl); }
    else if (d.bandClear) { setBands([]); }
    else if (d.noz !== undefined && !t.closest('svg').dataset.dragging) { cycleNozzle(Number(d.noz)); }
    else if (d.nozReset) { sendEdit({op: 'clear'}); }
    else if (d.nozInit) { sendEdit({op: 'all_healthy'}); }
    else if (d.defaults) { productDefaults(); }
    else if (d.clearGroup) { clearGroup(d.clearGroup); }
    else if (d.openSection) {
      e.preventDefault();
      var sec = document.getElementById('sec-' + d.openSection);
      if (sec) { sec.open = true; sec.scrollIntoView({block: 'start'}); sec.querySelector('summary').focus({preventScroll: true}); }
    }
    else if (d.new) { newScreening(t); }
    else if (d.example) { loadExample(d.example, t); }
    else if (d.prov) { toggleProv(d.prov); }
    else if (d.provReset) { resetProv(d.provReset); }
    else if (d.jump) { e.preventDefault(); jumpTo(d.jump); }
    else if (d.reload) { window.location.reload(); }
    else if (d.runsRetry) { refreshRuns(); }
    else if (d.delAsk) { askDelete(d.delAsk, t); }
    else if (d.delKeep) { keepRun(); }
    else if (d.delYes) { deleteRun(d.delYes, t); }
  });

  // package 4 (finding 6): the origin control. One press marks the value "measured"; the next
  // press gives back what it was ("typical" when the value is the starting point's, else
  // "estimated"); "Use the typical value" sets the value and its origin back
  function toggleProv(id) {
    if (!Q[id]) { return; }
    var o = provOf(id), n;
    S.provBack = S.provBack || {};
    if (o === 'measured') { n = S.provBack[id] && S.provBack[id] !== 'measured' ? S.provBack[id] : (same(val(id), pv(id)) ? 'preset' : 'estimated'); }
    else { S.provBack[id] = o; n = 'measured'; }
    // pull request 12 review: never "typical" on a value that is not the typical one
    n = originFor(id, n);
    S.answers.origins[id] = n; S.touched[id] = true;
    if (n !== 'preset') { onlyOne(id); }
    touch(); paintProv(id); scheduleCheck();
    announce('Where this value comes from: ' + PROV_WORD[n]);
  }
  function resetProv(id) {
    if (!Q[id]) { return; }
    if (id === 'flow_stress') { delete S.answers.pass_flow_stress_estimated; }
    S.answers.values[id] = clone(pv(id)); S.answers.origins[id] = 'preset'; S.touched[id] = true;
    if (S.provBack) { delete S.provBack[id]; }
    touch(); scheduleCheck();
    S.focusSel = '[data-prov="' + id + '"]'; render();
    announce(qWord(Q[id]) + ': back to the typical value');
  }
  // issue 88: the one-page summary is the first page of the run's report, printed alone; what the
  // browser's own print command prints stays the whole page. A report without that page (made by
  // an earlier version, or not made) prints the page as it is.
  function printOnePage(id) {
    apiBlob('/api/runs/' + id + '/report.html').then(function (b) { return b.text(); }).catch(function () { return ''; }).then(function (t) {
      var doc = new DOMParser().parseFromString(t, 'text/html'), page = doc.querySelector('.repfront'), css = doc.getElementById('front-css');
      onePageGone();
      if (page && css) {
        var box = document.createElement('div');
        box.id = 'onepage'; box.className = 'onepage';
        [css, doc.querySelector('h1'), page].forEach(function (n) { box.appendChild(document.importNode(n, true)); });
        document.body.appendChild(box); document.body.classList.add('print-one');
      }
      window.print();
    }).catch(pageFailed);
  }
  function onePageGone() { var x = document.getElementById('onepage'); if (x) { x.remove(); } document.body.classList.remove('print-one'); }
  function alertBox(t) { announce(t || ''); window.alert(t || 'Something went wrong.'); }

  function reopenRun(runId, gotoQ) {
    // "Change the answers": the server gives the run's own starting point (a named one, or the
    // run's stored case) and answers that rebuild exactly that run's case
    var nav = S.nav, rev = S.rev;
    api('GET', '/api/runs/' + runId + '/reopen').then(function (r) {
      if (nav !== S.nav || rev !== S.rev) { return; }      // the person moved on meanwhile
      if (r.status === 404) { goneOr(runId, function () { alertBox((r.data.error || {}).text || 'This run cannot be reopened.'); }); return; }
      if (r.status !== 200) { alertBox((r.data.error || {}).text || 'This run cannot be reopened.'); return; }
      touch(); S.ctx += 1;
      var ro = r.data, a = ro.answers || {};
      S.presetsExtra = S.presetsExtra.filter(function (p) { return p.kind !== 'run'; });
      if (ro.preset_info) {
        var info = ro.preset_info; info.id = 'run_' + runId; info.ref = ro.preset;
        S.presetsExtra.push(info); S.presetId = info.id;
      } else { S.presetId = ro.preset; }
      S.answers = clone({values: a.values || {}, origins: a.origins || {}, own_mill: !!a.own_mill, name: a.name || ''});
      // SPEC24 package 10: a run reopens on its own way in (an older run: the cause-finding path)
      S.wayIn = ro.way_in || a.way_in || 'causes';
      S.touched = {}; Object.keys(S.answers.values).forEach(function (k) { S.touched[k] = true; });
      S.dependent = {}; S.provBack = {};
      // a question asked since that run (the mill modulus of the whole stand): the run used the
      // starting point's value, or what the housing stiffness of the run gives (said under it)
      if (S.answers.values.stretch_modulus === undefined) { S.answers.values.stretch_modulus = clone(pv('stretch_modulus')); S.answers.origins.stretch_modulus = 'preset'; }
      // pull request 12 review: a stored "preset" on a value other than the starting point's
      // (possible in runs made before this fix) shows the value that run computed with
      Object.keys(S.answers.values).forEach(function (k) {
        if (Q[k] && Q[k].origin_tracked && (S.answers.origins[k] || 'preset') === 'preset' && !same(val(k), pv(k))) { S.answers.values[k] = clone(pv(k)); }
      });
      S.suggested = {}; S.check = null; S.errors = {}; S.generalError = null;
      S.model = null; S.modelKey = null; S.modelStale = false; S.notices = {};
      if (ro.profile) { S.profile = ro.profile; }
      if (ro.display && ['pass', 'route', 'both'].indexOf(ro.display.setup_view) >= 0) { S.setupView = ro.display.setup_view; }   // SPEC28 package 9
      S.banner = 'These are the answers of the run "' + (ro.name || a.name || '') + '". Change what you need and run again.';
      S.bannerBack = {id: runId, text: S.banner};      // finding 10: the notice leads back to that result (or run)
      scheduleCheck();
      S.ranRev = S.rev;                 // issue 100: a run's own answers are not "not run yet"
      if (gotoQ) { goStep(stepOf(gotoQ), gotoQ); } else { goStep(stepIds()[0]); }
    }).catch(pageFailed);
  }

  function renderSummaryError(st) {
    var run = st.run;
    app.innerHTML = '<div class="wrap"><section class="card banner" role="status"><h2>The screening ran, but the visual summary could not be built</h2>' +
      '<p>' + esc(run.summary_error) + '</p><p class="screening-note">A screening result from a model that has not been compared with plant data, not a finding.</p>' +
      '<div class="takeaway">' + (run.report_available !== false ? '<button type="button" class="btn primary" data-report="' + run.id + '">Open the full engineering report</button>' : '') +
      '<button type="button" class="btn" data-download="result.json">Download the result</button><button type="button" class="btn" data-download="case.json">Download the case file</button>' +
      logButton(run.summary_error) + '<button type="button" class="btn" data-back-input="1">Change the answers</button></div></section></div>';
  }

  // SPEC28 package 3 (L-APP-21): a stored run whose summary was made by another version of the
  // app (another schema name, or a revision above SUMMARY_READS): no result view, the report and
  // the files only
  function renderUnreadable(st) {
    var run = st.run;
    S.summary = null;
    app.innerHTML = '<div class="wrap"><section class="card banner" role="status"><h2>This result cannot be shown on this page</h2>' +
      '<p>This run was made by another version of the app. Its report and files are below.</p><p class="screening-note">A screening result from a model that has not been compared with plant data, not a finding.</p>' +
      '<div class="takeaway">' + (run.report_available !== false ? '<button type="button" class="btn primary" data-report="' + run.id + '">Open the full engineering report</button>' : '') +
      '<button type="button" class="btn" data-download="result.json">Download the result</button><button type="button" class="btn" data-download="case.json">Download the case file</button></div></section></div>';
  }

  // issue 95: a tick of a question with several answers; the answer is the ticked values in the
  // listed order, null when nothing is ticked; "Nothing I know of" stands alone (ticking it
  // clears the others, ticking another clears it)
  var TICK_ALONE = 'nothing_known';
  function tickChanged(t, d) {
    var box = t.closest('fieldset');
    if (t.checked) {
      box.querySelectorAll('input[data-tick]').forEach(function (b) {
        if (b !== t && (d.v === TICK_ALONE || b.getAttribute('data-v') === TICK_ALONE)) { b.checked = false; }
      });
    }
    var v = Array.prototype.filter.call(box.querySelectorAll('input[data-tick]'), function (b) { return b.checked; }).map(function (b) { return b.getAttribute('data-v'); });
    store(d.tick, v.length ? v : null, t);
    if (ctxOf(t) === 'f') { S.focusSel = 'input[data-tick="' + d.tick + '"][data-v="' + d.v + '"]'; render(); }
  }

  document.addEventListener('change', function (e) {
    var t = e.target, d = t.dataset;
    if (d.tick) { tickChanged(t, d); }
    else if (d.chip) {
      var v = JSON.parse(d.v); if (d.chip === 'orientation' && ctxOf(t) === 'f') { S.touched.orientation = true; } store(d.chip, v, t);
      // the step is drawn again: focus goes back to the choice just made, not to the page start
      if (ctxOf(t) === 'f') { if (t.name) { S.focusSel = 'input[name="' + t.name + '"][data-v="' + (window.CSS && CSS.escape ? CSS.escape(d.v) : d.v) + '"]'; } render(); }
    }
    else if (d.select) {
      if (d.select === 'product' && Object.keys(S.suggested).length) {
        S.productInfo = 'You chose another product. The typical values filled in before were for the previous product: fill them in again for this one, or keep and check them.';
      }
      store(d.select, JSON.parse(t.value), t); if (ctxOf(t) === 'f') { render(); }
    }
    else if (d.presetSelect) {
      var pv_ = t.value; t.value = S.presetId;       // shown as chosen once it is applied
      if (pv_ === '__file') { var cf = document.getElementById('casefile'); if (cf) { cf.click(); } }
      else { pickPreset(pv_, t); }
    }
    else if (d.profile) { S.profile = d.profile; updateSide(); }
    else if (d.text === 'temper' && ctxOf(t) === 'f') { refreshAfterMill(); }      // issue 95 rank 9
    else if (t.id === 'ownmill') { S.answers.own_mill = t.checked; touch(); scheduleCheck(); }
    else if (t.id === 'casename') { S.answers.name = t.value; touch(); scheduleCheck(); }
    else if (t.id === 'casefile') { openCaseFile(t.files[0]); t.value = ''; }
    else if (t.id === 'sheetfile') { readSheetFile(t.files[0]); t.value = ''; }
    else if (d.num && ctxOf(t) === 'f') { S.typingField = null; if (S.heldReset) { checkNow().catch(pageFailed); } }   // drawings follow the model
    else if (d.bandpos !== undefined) { checkNow().catch(pageFailed); }
    // SPEC30 package 11: a roll's construction shows or hides its wall (a tube only)
    else if (d.list === 'idle_rolls' && d.field === 'form' && ctxOf(t) === 'f') { S.focusSel = '[data-list="idle_rolls"][data-row="' + d.row + '"][data-field="form"]'; render(); }
    else if (d.nozlevel !== undefined) {
      var x = Number(t.value);
      if (t.value !== '' && isFinite(x)) { sendEdit({op: 'set_level', index: Number(d.nozlevel), level: x}, '#nz-' + d.nozlevel); }
      else { refreshViews(true); }
    }
    else if (d.nozedit === 'blocked') {
      var pn = parseNums(t.value);
      if (pn === undefined) { S.errors.blocked_nozzles = 'Type whole nozzle numbers separated by commas, for example 4, 12.'; markErrors(); updateSide(); }
      else { sendEdit({op: 'set_blocked', numbers: pn || []}, '#f-in-blocked_nozzles'); }
    }
    else if (d.wi) { S.whatif = S.whatif || {}; S.whatif[d.wi] = t.tagName === 'SELECT' ? t.value : Number(t.value); }
    else if (t.closest('[data-more]')) { /* details toggle handled below */ }
  });
  document.addEventListener('toggle', function (e) {
    var t = e.target;
    if (t.dataset && t.dataset.more) { S.openMore = S.openMore || {}; S.openMore[t.dataset.more] = t.open; }
    if (t.dataset && t.dataset.other) { S.otherOpen = t.open; }
    if (t.dataset && t.dataset.acline) { S.acOpen = S.acOpen || {}; S.acOpen[t.dataset.acline] = t.open; }
    if (t.dataset && t.dataset.trust) { S.trustOpen = t.open; }
    if (t.dataset && t.dataset.notes) { S.notesOpen = t.open; }
    if (t.dataset && t.dataset.nozlist) { S.nozListOpen = t.open; }
    if (t.dataset && t.dataset.group) { S.openGroups = S.openGroups || {}; S.openGroups[t.dataset.group] = t.open; }
    if (t.dataset && t.dataset.section) { S.openSections = S.openSections || {}; S.openSections[t.dataset.section] = t.open; }
    // a drawing in a fold just opened is drawn at the width it is shown at (package 5)
    if (t.open && t.querySelector && t.querySelector('svg[data-dwkey]') && fitDrawings()) {
      if (S.view === 'input') { refreshViews(true); } else if (app.querySelector('.result') && S.summary) { rerenderResult(); }
    }
  }, true);
  document.addEventListener('input', function (e) {
    var t = e.target, d = t.dataset;
    if (t.id === 'prod-filter') { S.prodFilter = t.value; var pos = t.selectionStart; render(); var f = document.getElementById('prod-filter'); f.focus(); f.setSelectionRange(pos, pos); return; }
    if (d.num) { if (ctxOf(t) === 'f') { S.typingField = d.num; } storeQuiet(d.num, t.value === '' ? null : Number(t.value), t); }
    else if (d.text) { storeQuiet(d.text, t.value.trim() === '' ? null : t.value, t); }
    else if (d.nums) { var p = parseNums(t.value); if (p !== undefined) { storeQuiet(d.nums, p, t); } }
    else if (d.list) {
      var q = Q[d.list], cur = clone((ctxOf(t) === 'p' ? PEND : FORM).get(q.id) || []), row = cur[Number(d.row)];
      var fk = d.fkind, v = t.tagName === 'SELECT' ? (t.value === '' ? null : t.value) : fk === 'numbers' ? (parseNums(t.value) || []) : fk === 'text' ? t.value : (t.value === '' ? null : Number(t.value));
      row[d.field] = v;
      // SPEC26: a value the person types is their own (the estimate's mark goes); a force they
      // type is a new reading (the keys of an older one go with it)
      if (q.id === 'route' && d.field === 'mean_flow_stress_pa' && row.mean_flow_stress_estimated) {
        delete row.mean_flow_stress_estimated; var b = t.parentNode.querySelector('.badge.est'); if (b) { b.remove(); }
      }
      if (q.id === 'route' && d.field === 'mean_flow_stress_pa' && ctxOf(t) === 'f') {
        // the estimate action follows the field: offered while it is empty
        var ea = t.parentNode.querySelector('.estact'), es = routeEstimate();
        if (v === null && !ea && es) { t.insertAdjacentHTML('afterend', '<button type="button" class="btn link estact" data-est-row="' + d.row + '">' + esc(es.action) + '</button>'); }
        if (v !== null && ea) { ea.remove(); }
      }
      if (q.id === 'route' && d.field === 'measured_roll_force_n') { ['measured_provenance', 'measured_forward_slip_fraction', 'measured_torque_per_work_roll_n_m'].forEach(function (k) { delete row[k]; }); }
      storeQuiet(q.id, cur, t);
    }
    else if (d.wait !== undefined) {          // SPEC30 package 11: a wait before a route pass
      var wr = waitRows();
      wr.forEach(function (r) { if (r.pass === d.wait) { r.wait_before_s = t.value === '' ? null : Number(t.value); } });
      storeQuiet('bp_waits', wr.some(function (r) { return isNum(r.wait_before_s); }) ? wr : null, t);
    }
    else if (d.bandpos !== undefined) { var bl = bandsList(); if (t.value !== '' && bandInRange(Number(t.value), t)) { bl[Number(d.bandpos)] = Number(t.value); setVal('band_positions', bl); } }
  });
  function storeQuiet(id, v, node) {
    if (ctxOf(node) === 'p') { S.pending[id] = v; var pb = app.querySelectorAll('.pending'); if (!pb.length) { rerenderResult(); } else { var html = pendingBar(); for (var i = 0; i < pb.length; i++) { pb[i].outerHTML = html; } } return; }
    setVal(id, v);
  }

  // keyboard on drawing marks
  // interface review E1: inside an input drawing the arrow keys go from mark to mark (in their
  // order across the strip), Home and End to the first and last; Enter on a band starts moving
  // it (arrow keys move it, Enter or Escape ends); Escape leaves the drawing
  function rvMove(t, how) {
    var svg = t.closest('svg'), items = Array.prototype.slice.call(svg.querySelectorAll('.rv'));
    items.sort(function (a, b) { return Number(a.getAttribute('data-x')) - Number(b.getAttribute('data-x')); });
    var k = items.indexOf(t), n = how === 'home' ? 0 : how === 'end' ? items.length - 1 : Math.max(0, Math.min(items.length - 1, k + how));
    rvFocus(items[n]);
  }
  function rvFocus(el) {
    var svg = el.closest('svg');
    svg.querySelectorAll('.rv').forEach(function (x) { x.setAttribute('tabindex', x === el ? '0' : '-1'); });
    S.rv = S.rv || {}; S.rv[svg.id] = el.getAttribute('data-rvk');
    el.focus({preventScroll: true});
  }
  function leaveDrawing(svg) {
    S.bandMove = null; hideTip();
    var all = Array.prototype.slice.call(app.querySelectorAll('a[href],button:not([disabled]),input:not([disabled]):not(.hidden),select,textarea,summary,[tabindex="0"]'));
    var next = all.filter(function (x) { return !svg.contains(x) && x.getClientRects().length && (svg.compareDocumentPosition(x) & Node.DOCUMENT_POSITION_FOLLOWING); })[0];
    if (next) { next.focus(); }
  }
  document.addEventListener('focusin', function (e) {
    var t = e.target;
    if (!(t.classList && t.classList.contains('rv'))) { S.bandMove = null; }
    if (t.classList && t.classList.contains('rv')) { var svg = t.closest('svg'); S.rv = S.rv || {}; S.rv[svg.id] = t.getAttribute('data-rvk'); svg.querySelectorAll('.rv').forEach(function (x) { x.setAttribute('tabindex', x === t ? '0' : '-1'); }); }
  });
  document.addEventListener('keydown', function (e) {
    var t = e.target;
    var isRv = t.classList && t.classList.contains('rv');
    if (isRv && t.dataset.band !== undefined && S.bandMove === Number(t.dataset.band)) {
      var i = Number(t.dataset.band), bl = bandsList().slice(), step = e.shiftKey ? 10 : 1;
      if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') { bl[i] -= step; setBands(bl, i); e.preventDefault(); }
      else if (e.key === 'ArrowRight' || e.key === 'ArrowUp') { bl[i] += step; setBands(bl, i); e.preventDefault(); }
      else if (e.key === 'Enter' || e.key === ' ' || e.key === 'Escape') { S.bandMove = null; t.classList.remove('moving'); announce('Band ' + (i + 1) + ' placed'); e.preventDefault(); }
      else if (e.key === 'Delete' || e.key === 'Backspace') { S.bandMove = null; bl.splice(i, 1); setBands(bl); e.preventDefault(); }
      return;
    }
    if (isRv) {
      if (e.key === 'ArrowRight' || e.key === 'ArrowDown') { rvMove(t, 1); e.preventDefault(); return; }
      if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') { rvMove(t, -1); e.preventDefault(); return; }
      if (e.key === 'Home' || e.key === 'End') { rvMove(t, e.key === 'Home' ? 'home' : 'end'); e.preventDefault(); return; }
      if (e.key === 'Escape') { leaveDrawing(t.closest('svg')); e.preventDefault(); return; }
      if (t.dataset.band !== undefined) {
        var j = Number(t.dataset.band);
        if (e.key === 'Enter' || e.key === ' ') { S.bandMove = j; t.classList.add('moving'); announce('Moving band ' + (j + 1) + ': the arrow keys move it by 1 mm, with Shift by 10 mm; Enter or Escape places it.'); e.preventDefault(); return; }
        if (e.key === 'Delete' || e.key === 'Backspace') { var bl2 = bandsList().slice(); bl2.splice(j, 1); setBands(bl2); e.preventDefault(); return; }
      }
    }
    if (t.dataset && t.dataset.noz !== undefined && (e.key === 'Enter' || e.key === ' ')) {
      cycleNozzle(Number(t.dataset.noz)); e.preventDefault();
    } else if (t.id === 'bp-new' && e.key === 'Enter') {
      var nv = Number(t.value); if (t.value !== '' && isFinite(nv) && bandInRange(nv, t)) { t.value = ''; setBands(bandsList().concat([nv])); S.focusSel = '#bp-new'; }
      e.preventDefault();
    } else if (e.key === 'Escape' && S.delAsk && t.closest && t.closest('.delask')) {
      keepRun(); e.preventDefault();                     // SPEC28 4.7: Escape keeps the run
    } else if (e.key === 'Escape') {
      hideTip();
      // closing "Previous runs" puts focus back on the button that opened it
      if (S.drawer) { closeDrawer(); e.preventDefault(); }
    }
  });
  // interface review package 5 (E2, C2): each chart of a result is ONE tab stop; inside it the
  // arrow keys go from point to point (Home and End to the first and last), Escape leaves it.
  // The margin bars of one pass of the set-up table are one stop the same way. A tap on a
  // chart that misses a point picks the nearest point within reach (its value shows).
  function cgItems(g) { return Array.prototype.slice.call(g.querySelectorAll('.cg-i')); }
  function chartStops(root) {
    root = root || app;
    var groups = Array.prototype.slice.call(root.querySelectorAll('.result svg')).filter(function (s) { return !s.parentElement.closest('svg') && !s.querySelector('.rv'); });
    // SPEC28 package 9: the cells of the whole route are one stop too (the arrow keys move)
    groups = groups.concat(Array.prototype.slice.call(root.querySelectorAll('.result .passbody, .result .rmat')));
    groups.forEach(function (g) {
      var it = Array.prototype.slice.call(g.querySelectorAll(g.tagName.toLowerCase() === 'svg' ? '[data-tip][tabindex]' : g.classList.contains('rmat') ? '.rcell[data-tip]' : '.s2.mark[data-tip]'));
      if (!it.length) { return; }
      g.setAttribute('data-cg', it.length);
      it.forEach(function (x, i) { x.classList.add('cg-i'); x.setAttribute('tabindex', i ? '-1' : '0'); });
      // the stop says how to move inside it (screen readers read it with the first point)
      var first = it[0];
      if (it.length > 1 && !first.getAttribute('data-cg-said')) {
        first.setAttribute('data-cg-said', '1');
        first.setAttribute('aria-label', (first.getAttribute('aria-label') || first.getAttribute('data-tip') || '') + ' (point 1 of ' + it.length + '; the arrow keys go to the others)');
      }
    });
    hitAreas(root);
  }
  // SPEC28 5.5: on a phone or a touch screen every focusable mark of a result's charts has a tap
  // area of at least TAP_MIN px each way: an invisible rectangle in its group (the drawing does
  // not change; a tap on it picks the nearest point, as a tap beside a point does). A mark drawn
  // as one shape is put in a group first (the group takes its tab stop, tip and name). Marks in
  // a closed fold get theirs when the fold opens.
  var TAP_MIN = 34, TAP_MQ = '(max-width: 600px), (pointer: coarse)';
  function tapWide() { return !!(window.matchMedia && window.matchMedia(TAP_MQ).matches); }
  var MOVE_ATTR = /^(tabindex|role|aria-.*|data-.*)$/;
  function hitAreas(root) {
    if (!tapWide()) { return; }
    var marks = Array.prototype.slice.call((root || app).querySelectorAll('svg [tabindex]'))
      .filter(function (m) { return m.closest('.result') && !m.closest('[data-hit]') && m.tagName.toLowerCase() !== 'svg' && !m.classList.contains('rv'); });
    marks.forEach(function (m) {
      var box, ctm;
      try { box = m.getBBox(); ctm = m.getScreenCTM(); } catch (err) { return; }
      if (!ctm || (!box.width && !box.height)) { return; }          // not drawn (a closed fold)
      var sx = Math.abs(ctm.a) || 1, sy = Math.abs(ctm.d) || 1;
      if (box.width * sx >= TAP_MIN && box.height * sy >= TAP_MIN) { return; }
      var g = m;
      if (m.tagName.toLowerCase() !== 'g') {
        g = document.createElementNS(m.namespaceURI, 'g');
        Array.prototype.slice.call(m.attributes).forEach(function (at) {
          if (MOVE_ATTR.test(at.name)) { g.setAttribute(at.name, at.value); m.removeAttribute(at.name); }
        });
        ['mark', 'cg-i'].forEach(function (c) { if (m.classList.contains(c)) { g.classList.add(c); m.classList.remove(c); } });
        m.parentNode.insertBefore(g, m); g.appendChild(m);
      }
      var w = Math.max(box.width, TAP_MIN / sx), h = Math.max(box.height, TAP_MIN / sy);
      var hit = document.createElementNS(m.namespaceURI, 'rect');
      hit.setAttribute('class', 'hit'); hit.setAttribute('fill', 'transparent'); hit.setAttribute('stroke', 'none');
      hit.setAttribute('x', (box.x + box.width / 2 - w / 2).toFixed(1)); hit.setAttribute('y', (box.y + box.height / 2 - h / 2).toFixed(1));
      hit.setAttribute('width', w.toFixed(1)); hit.setAttribute('height', h.toFixed(1));
      g.appendChild(hit); g.setAttribute('data-hit', '1');
    });
  }
  document.addEventListener('toggle', function (e) { if (e.target.open && e.target.closest && e.target.closest('.result')) { hitAreas(e.target); } }, true);
  function cgMove(t, how) {
    var g = t.closest('[data-cg]'), items = cgItems(g);
    var k = items.indexOf(t), n = how === 'home' ? 0 : how === 'end' ? items.length - 1 : Math.max(0, Math.min(items.length - 1, k + how));
    items.forEach(function (x) { x.setAttribute('tabindex', x === items[n] ? '0' : '-1'); });
    items[n].focus({preventScroll: true});
    var r = items[n].getBoundingClientRect();
    if (r.top < 60 || r.bottom > window.innerHeight - 10) { items[n].scrollIntoView({block: 'nearest'}); }
  }
  document.addEventListener('keydown', function (e) {
    var t = e.target;
    if (!(t.classList && t.classList.contains('cg-i'))) { return; }
    if (e.key === 'ArrowRight' || e.key === 'ArrowDown') { cgMove(t, 1); e.preventDefault(); }
    else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') { cgMove(t, -1); e.preventDefault(); }
    else if (e.key === 'Home' || e.key === 'End') { cgMove(t, e.key === 'Home' ? 'home' : 'end'); e.preventDefault(); }
    else if (e.key === 'Escape') { var g = t.closest('[data-cg]'); leaveDrawing(g); e.preventDefault(); e.stopPropagation(); }
  });
  // E4: the pass buttons are tabs: the arrow keys (Home, End) select the next pass and keep
  // the focus on its tab
  document.addEventListener('keydown', function (e) {
    var t = e.target;
    if (!(t.classList && t.classList.contains('ptab'))) { return; }
    var tabs = Array.prototype.slice.call(t.parentNode.querySelectorAll('.ptab')), k = tabs.indexOf(t), n = -1;
    if (e.key === 'ArrowRight' || e.key === 'ArrowDown') { n = (k + 1) % tabs.length; }
    else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') { n = (k - 1 + tabs.length) % tabs.length; }
    else if (e.key === 'Home') { n = 0; } else if (e.key === 'End') { n = tabs.length - 1; }
    if (n < 0) { return; }
    e.preventDefault();
    var pass = tabs[n].getAttribute('data-pass');
    pickPassTab(pass); rerenderResult();
    var nt = app.querySelector('.ptab[data-pass="' + pass.replace(/"/g, '\\"') + '"]'); if (nt) { nt.focus({preventScroll: true}); }
  });
  // the stop of a chart is the point last visited in it
  document.addEventListener('focusin', function (e) {
    var t = e.target;
    if (t.classList && t.classList.contains('cg-i')) { cgItems(t.closest('[data-cg]')).forEach(function (x) { x.setAttribute('tabindex', x === t ? '0' : '-1'); }); }
  });
  document.addEventListener('pointerdown', function (e) {
    var svg = e.target.closest && e.target.closest('svg[data-cg]');
    if (!svg || (e.target.closest('.cg-i') && !e.target.classList.contains('hit'))) { return; }   // a tap on a tap area (5.5): the nearest point
    var best = null, bd = 30;
    cgItems(svg).forEach(function (x) {
      var r = x.getBoundingClientRect(), dx = e.clientX - (r.left + r.width / 2), dy = e.clientY - (r.top + r.height / 2);
      var d = Math.sqrt(dx * dx + dy * dy); if (d < bd) { bd = d; best = x; }
    });
    if (best) { e.preventDefault(); best.focus({preventScroll: true}); showTip(best); }
  });
  document.addEventListener('focusin', function (e) { if (e.target.getAttribute && e.target.getAttribute('data-tip')) { showTip(e.target); } });
  document.addEventListener('focusout', hideTip);
  // a tooltip never stays behind at an old place: it follows its focused mark, or goes
  window.addEventListener('scroll', function () {
    var a = document.activeElement;
    if (a && a.getAttribute && a.getAttribute('data-tip')) { showTip(a); } else { hideTip(); }
  }, {passive: true});
  document.addEventListener('pointerover', function (e) { var m = e.target.closest && e.target.closest('[data-tip]'); if (m && e.pointerType === 'mouse') { showTip(m); } });
  document.addEventListener('pointerout', function (e) { if (e.target.closest && e.target.closest('[data-tip]')) { hideTip(); } });

  // pointer: place and drag bands on the input strip
  var drag = null;
  document.addEventListener('pointerdown', function (e) {
    var svg = e.target.closest && e.target.closest('#strip-input');
    if (!svg) { return; }
    var band = e.target.closest('[data-band]');
    if (band) {
      drag = {i: Number(band.dataset.band), svg: svg, moved: false};
      band.classList.add('drag');
      svg.setPointerCapture(e.pointerId); e.preventDefault();
    } else if (e.target.closest('[data-strip]')) {
      setBands(bandsList().concat([svgMm(svg, e)]), bandsList().length);
      announce('Band added at ' + Math.round(svgMm(svg, e)) + ' mm');
    }
  });
  document.addEventListener('pointermove', function (e) {
    if (!drag) { return; }
    var mm = svgMm(drag.svg, e), wmm = Number(drag.svg.dataset.width) * 1000;
    mm = Math.max(0, Math.min(wmm, Math.round(mm)));
    var r = drag.svg.querySelector('[data-band="' + drag.i + '"]');
    var sx = Number(drag.svg.dataset.sx), ml = Number(drag.svg.dataset.ml), edge = Number(drag.svg.dataset.edge);
    var w = Number(r.getAttribute('width'));
    r.setAttribute('x', ml + (edge + mm / 1000) * sx - w / 2);
    drag.mm = mm; drag.moved = true;
  });
  document.addEventListener('pointerup', function () {
    if (!drag) { return; }
    var d = drag; drag = null;
    if (d.moved) { var bl = bandsList().slice(); bl[d.i] = d.mm; setBands(bl, d.i); }
  });

  // ------------------------------------------------------------------ actions
  function openCaseFile(file) {
    if (!file) { return; }
    if (file.size > 900 * 1024) { alertBox('This file is too large for a case file.'); return; }
    var reader = new FileReader();
    reader.onload = function () {
      var c;
      try { c = JSON.parse(reader.result); } catch (err) { alertBox('This file is not a JSON case file. Choose a band case file (.json).'); return; }
      var req = ++S.openReq, rev = S.rev;
      api('POST', '/api/case/open', {case_file: c}).then(function (r) {
        if (req !== S.openReq) { return; }                // a later file was chosen
        if (rev !== S.rev) { S.banner = 'The case file was not opened: the answers changed while it was being checked. Open it again if you still want it.'; if (S.view === 'input') { render(); } return; }
        if (r.status !== 200) { alertBox((r.data.error || {}).text || 'The case file could not be opened. Choose a file this app saved.'); return; }
        var n = givenCount('file');
        (n ? askFirst('This replaces ' + answersWord(n) + ' you gave.', 'Replace them', 'Keep my answers', document.getElementById('f-preset')) : Promise.resolve(true)).then(function (ok) {
          if (!ok || rev !== S.rev) { return; }
          S.caseFile = c;
          var info = r.data.preset; info.id = 'case_file';
          S.presetsExtra = S.presetsExtra.filter(function (p) { return p.id !== 'case_file'; }).concat([info]);
          setPreset('case_file'); S.bannerSpot = S.view === 'input' && S.step === 'mill' ? 'mill' : null; render(); showLoaded();
        }).catch(pageFailed);
      }).catch(pageFailed);
    };
    reader.readAsText(file);
  }

  function productDefaults() {
    var pid = val('product'); if (!pid) { return; }
    var b = {product: pid};
    if (isNum(val('exit_gauge')) && S.touched.exit_gauge) { b.exit_thickness_m = val('exit_gauge') / 1e6; }
    if (isNum(val('entry_gauge')) && S.touched.entry_gauge) { b.entry_thickness_m = val('entry_gauge') / 1e6; }
    S.productInfo = 'Looking up typical values…'; render();
    var req = ++S.defaultsReq, rev = S.rev;
    api('POST', '/api/product-defaults', b).then(function (r) {
      if (req !== S.defaultsReq) { return; }             // a later lookup was asked for
      if (rev !== S.rev) { S.productInfo = 'The answers changed while the typical values were looked up, so they were not filled in. Press the button again.'; if (S.view === 'input') { render(); } return; }
      if (r.status !== 200) { S.productInfo = esc((r.data.error || {}).text || 'No typical values found.'); render(); return; }
      var v = r.data.values;
      Object.keys(v).forEach(function (k) {
        if (!Q[k] || v[k] === null) { return; }
        if (k === 'product') { return; }
        if (k === 'flow_stress') { S.answers.pass_flow_stress_estimated = false; }
        S.answers.values[k] = v[k];
        if (Q[k].origin_tracked) { S.answers.origins[k] = 'estimated'; }
        S.suggested[k] = true; S.touched[k] = true;
      });
      delete S.suggested.alloy_stated;
      touch();
      var kind = r.data.mill_kind, cur = preset();
      S.productInfo = 'Filled in ' + esc(r.data.label) + '. They are marked "suggested — confirm" until you change or confirm them.' +
        (cur.kind === 'mill' && cur.id !== kind + '_mill' ? ' This product is usually rolled on a ' + kind + ' mill: you may want the typical ' + kind + ' mill in step 3.' : '');
      scheduleCheck(); render();
    }).catch(pageFailed);
  }

  function tryWhatIf() {
    var a = S.runAnswers ? S.runAnswers.values : {}, w = S.whatif || {}, ch = {};
    ['exit_gauge', 'exit_speed', 'exit_tension'].forEach(function (k) {
      var inp = document.getElementById('wi-' + k); var v = inp && inp.value !== '' ? Number(inp.value) : null;
      if (isNum(v) && v !== a[k]) { ch[k] = v; }
    });
    S.whatifError = null;
    if (isNum(ch.exit_gauge) && (ch.exit_gauge <= 0 || ch.exit_gauge >= a.entry_gauge)) { S.whatifError = 'The exit gauge must stay above 0 and below the entry gauge (' + sig(a.entry_gauge, 4) + ' µm).'; }
    if (isNum(ch.exit_tension) && ch.exit_tension < 0) { S.whatifError = 'The exit tension must be 0 or more.'; }
    if (isNum(ch.exit_speed) && (ch.exit_speed <= 0 || ch.exit_speed > 12000)) { S.whatifError = 'The speed must be above 0 and at most 12000 m/min.'; }
    var nozSel = document.getElementById('wi-noz');
    if (nozSel && nozSel.value !== '') {
      var g = S.resultGeometry, lv = g.nozzles.map(function (n) { return n.level; });
      lv[Number(nozSel.value)] = document.getElementById('wi-nozstate').value === 'blocked' ? 0 : M.weak_nozzle_level;
      ch.nozzle_levels = lv;
    }
    if (!Object.keys(ch).length && !S.whatifError) { S.whatifError = 'Change at least one value first.'; }
    if (S.whatifError) { rerenderResult(); return; }
    var words = Object.keys(ch).map(function (k) {
      return k === 'nozzle_levels' ? 'nozzle ' + (Number(nozSel.value) + 1) + ' ' + document.getElementById('wi-nozstate').value :
        qWord(Q[k]) + ' ' + fmtVal(Q[k], a[k]) + ' → ' + fmtVal(Q[k], ch[k]);
    });
    var before = S.summary, baseRun = S.run, nav = S.nav;
    startCall('/api/runs/' + S.run.id + '/variant', {changes: ch, profile: S.run.profile, kind: 'what_if', label: (S.run.stored_name || S.run.name || '') + ' (what-if)'}, nav).then(function (r) {
      if (nav !== S.nav) { return; }                     // another run or view opened since
      if (r.status === 404) { goneOr(baseRun.id, function () { S.whatifError = (r.data.error || {}).text; rerenderResult(); }); return; }
      if (r.status !== 202) { S.whatifError = (r.data.error || {}).text; rerenderResult(); return; }
      var id = r.data.id;
      S.inlineRun = id;
      var sec = app.querySelector('[data-trywhatif]'); if (sec) { sec.disabled = true; sec.textContent = 'Running the what-if…'; }
      (function wait() {
        api('GET', '/api/runs/' + id).then(function (s) {
          if (nav !== S.nav) { if (S.inlineRun === id) { S.inlineRun = null; } return; }   // the what-if stays in "Previous runs"
          if (s.status === 0) { if (sec) { sec.textContent = CONN_LINE; } setTimeout(wait, 2000); return; }   // SPEC28 4.1
          if (s.status !== 200) { if (S.inlineRun === id) { S.inlineRun = null; } S.whatifError = (s.data.error || {}).text || 'The what-if did not finish.'; rerenderResult(); return; }
          watchUpdate(s.data.run, true);
          var st = s.data.run.status;
          if (st === 'queued' || st === 'running') { setTimeout(wait, 700); if (sec) { sec.textContent = 'Running the what-if… ' + Math.round(s.data.run.elapsed_s || 0) + ' s'; } return; }
          if (S.inlineRun === id) { S.inlineRun = null; }
          if (st !== 'done') { S.whatifError = (s.data.run.error || {}).text || 'The what-if did not finish.'; rerenderResult(); return; }
          var after = s.data.summary;
          S.compare = {before: before, after: after, afterId: id, changes: words, diff: after.compared_with_base ? after.compared_with_base.text : ''};
          rerenderResult(); var c = app.querySelector('.compare'); if (c) { c.scrollIntoView({block: 'start'}); }
        }).catch(pageFailed);
      })();
    }).catch(pageFailed);
  }

  // SPEC28 4.2, 4.7: the list of "Previous runs" (the newest 100 and the total); a list that
  // could not be read says so with a retry, never "No runs yet"
  function refreshRuns(keepFocus) {
    api('GET', '/api/runs').then(function (r) {
      if (r.status === 200) { S.runs = r.data.runs; S.runsTotal = isNum(r.data.total) ? r.data.total : r.data.runs.length; S.runsBad = false; }
      else {
        S.runsBad = true;
        if (r.status === 0) { whenBack('runs', function () { if (S.drawer) { refreshRuns(true); } }); }
      }
      var wasOpen = !!document.getElementById('drawer');
      renderDrawer();          // SPEC28 5.3: opening it focuses the first run (renderDrawer)
      if (S.drawer && wasOpen && !keepFocus) { var c = document.querySelector('#drawer [data-open-run]') || document.querySelector('#drawer button'); if (c) { c.focus(); } }
    }).catch(pageFailed);
  }
  // SPEC28 5.3: Escape and "Close": the dialog closes and the focus goes back to "Previous runs"
  function closeDrawer() {
    if (!S.drawer && !document.getElementById('drawer')) { return; }
    S.drawer = false; renderDrawer();
    var ob = document.querySelector('[data-drawer="1"]'); if (ob) { ob.focus({preventScroll: true}); }
  }
  // SPEC28 4.7 (O11): delete one run, after a question on the page itself, no undo; never a run
  // that waits or runs (the app refuses it as well). Asked in "Previous runs" (S.delAsk.where
  // 'drawer') or under "Take it with you" on its result ('result')
  function runName(id) {
    var r = S.runs.filter(function (x) { return x.id === id; })[0] || (S.run && S.run.id === id ? S.run : null);
    return r ? r.name || '' : '';
  }
  function delAskHtml(id) {
    var a = S.delAsk;
    if (!a || a.id !== id) { return ''; }
    return '<div class="delask" role="group" aria-labelledby="delq-' + id + '"><p id="delq-' + id + '">Delete the run "' + esc(a.name) + '"? Its folder is removed from this computer. This cannot be undone.</p>' +
      (a.error ? '<p class="err" role="alert">' + esc(a.error) + '</p>' : '') +
      '<div class="askbtns"><button type="button" class="btn" data-del-keep="1">Keep it</button>' +
      '<button type="button" class="btn danger" data-del-yes="' + id + '"' + (a.busy ? ' disabled' : '') + '>' + (a.busy ? 'Deleting…' : 'Delete the run') + '</button></div></div>';
  }
  function paintDelAsk() {
    if (!S.delAsk) { return; }
    if (S.delAsk.where === 'drawer') { renderDrawer(); }
    else { var slot = document.getElementById('delslot'); if (slot) { slot.innerHTML = delAskHtml(S.delAsk.id); } }
  }
  function askDelete(id, btn) {
    S.delAsk = {id: id, name: runName(id), where: btn.closest('#drawer') ? 'drawer' : 'result', error: null, busy: false};
    S.delDone = null;
    if (S.delAsk.where === 'drawer') { renderDrawer(); } else {
      var slot = document.getElementById('delslot'); if (slot) { slot.innerHTML = delAskHtml(id); }
    }
    var k = document.querySelector('.delask [data-del-keep]'); if (k) { k.focus({preventScroll: true}); k.closest('.delask').scrollIntoView({block: 'nearest'}); }
  }
  function keepRun() {
    var a = S.delAsk; if (!a) { return; }
    S.delAsk = null;
    if (a.where === 'drawer') { renderDrawer(); } else { var slot = document.getElementById('delslot'); if (slot) { slot.innerHTML = ''; } }
    var b = document.querySelector('[data-del-ask="' + a.id + '"]'); if (b) { b.focus({preventScroll: true}); }
  }
  function deleteRun(id, btn) {
    var a = S.delAsk;
    if (!a || a.id !== id || a.busy) { return; }
    a.busy = true; a.error = null; paintDelAsk();
    api('POST', '/api/runs/' + id + '/delete', {}).then(function (r) {
      if (S.delAsk !== a) { return; }
      a.busy = false;
      if (r.status !== 200 && r.status !== 404) {
        a.error = r.status === 0 ? 'The app does not answer; the run was not deleted. Try again when it answers.' : (r.data.error || {}).text || 'The run could not be deleted. Try again.';
        paintDelAsk();
        var y = document.querySelector('.delask [data-del-yes]'); if (y) { y.focus({preventScroll: true}); }
        return;
      }
      // deleted now (200), or already (404: deleted in another window)
      S.delAsk = null;
      S.delDone = (r.status === 200 ? 'Deleted the run "' : 'The run "') + a.name + (r.status === 200 ? '".' : '" was already deleted.');
      S.runs = S.runs.filter(function (x) { return x.id !== id; });
      if (isNum(S.runsTotal) && S.runsTotal > 0) { S.runsTotal -= 1; }
      if (S.active[id]) { delete S.active[id]; paintMark(); }
      if (S.doneRun && S.doneRun.id === id) { clearDone(); }
      var shown = S.view === 'run' && S.run && S.run.id === id;
      if (a.where === 'result' || shown) { renderGone(true); }
      if (S.drawer) {
        renderDrawer(); refreshRuns(true);
        var dn = document.getElementById('deldone'); if (dn) { dn.focus({preventScroll: true}); dn.scrollIntoView({block: 'nearest'}); }
      }
    }).catch(pageFailed);
  }
  // package 3 (finding 5): a starting point or worked example replaces answers only after asking
  // when the person gave any ("This replaces 3 answers you gave"); no question when none is lost
  function pickPreset(id, sel) {
    var tgt = M.presets.concat(S.presetsExtra).filter(function (x) { return x.id === id; })[0];
    if (!tgt || id === S.presetId) { return; }
    var n = givenCount(tgt.kind);
    (n ? askFirst('This replaces ' + answersWord(n) + ' you gave.', 'Replace them', 'Keep my answers', sel) : Promise.resolve(true)).then(function (ok) {
      if (!ok) { return; }
      setPreset(id); S.bannerSpot = S.view === 'input' && S.step === 'mill' ? 'mill' : null; render(); showLoaded();
      var s2 = document.getElementById('f-preset'); if (s2) { s2.focus({preventScroll: true}); }
    }).catch(pageFailed);
  }
  // the "Loaded ..." notice where the person is looking: under the select, brought into view
  // when it is off the screen (finding 5, bug 11)
  function showLoaded() {
    var bn = S.banner && (document.getElementById('loaded-here') || app.querySelector('.banner[role=status]'));
    if (!bn) { return; }
    var rb = document.querySelector('.runbar'), r = bn.getBoundingClientRect();
    if (r.top < 0 || r.bottom > window.innerHeight - (rb ? rb.offsetHeight : 0)) { bn.scrollIntoView({block: 'start'}); }
  }
  // a link under the front cards: the example on its own way in, at its first step, ready to run
  function loadExample(id, btn) {
    var p = M.presets.filter(function (x) { return x.id === id; })[0];
    if (!p) { return; }
    var n = givenCount('example');
    (n ? askFirst('This replaces ' + answersWord(n) + ' you gave.', 'Replace them', 'Keep my answers', btn) : Promise.resolve(true)).then(function (ok) {
      if (!ok) { return; }
      S.wayIn = p.way_in || 'causes'; touch();
      setPreset(id);
      goStep(stepIds()[0]);
      var bn = app.querySelector('.banner[role=status]');
      if (bn) { bn.setAttribute('tabindex', '-1'); bn.focus({preventScroll: true}); }
    }).catch(pageFailed);
  }
  function newScreening(btn) {
    // finding 10: asked first when answers would be lost
    var n = givenCount('example');
    if (n) {
      askFirst('Start a new screening? This clears ' + answersWord(n) + ' you gave.', 'Clear them', 'Keep my answers', btn).then(function (ok) { if (ok) { newScreeningNow(); } }).catch(pageFailed);
      return;
    }
    newScreeningNow();
  }
  function newScreeningNow() {
    S.bannerBack = null;
    S.answers = {values: {}, origins: {}, own_mill: false, name: ''}; S.touched = {}; S.presetId = 'foil_mill';
    setPreset('foil_mill'); S.banner = null; S.runAnswers = null; S.runTried = false; S.step = 'see'; S.wayIn = null; S.setupPass = null;
    stopPoll(); renderFront(); ssDel(); schedulePersist();
  }
  // SPEC24 package 10: a card of the front screen opens the first step of its way in; the answers
  // given so far are kept ("Change what you want to solve" never loses them)
  function chooseWay(id) {
    var w = M.ways_in.filter(function (x) { return x.id === id; })[0];
    if (!w) { return; }
    var changed = S.wayIn !== id;
    S.wayIn = id; S.view = 'input';
    if (changed) { touch(); scheduleCheck(); }
    goStep(changed || stepIds().indexOf(S.step) < 0 ? w.first_step : S.step);
  }
  // issue 99: a kind of fault on the front page is the answer of step 1's kind question, given as
  // its own choice there gives it (bands is "nothing chosen"), and opens that step
  function chooseKind(kind) {
    var v = kind === 'bands' ? null : kind;
    if (!same(val('fault_kind') || null, v)) { setVal('fault_kind', v); }
    S.step = 'see';
    chooseWay('causes');
  }

  document.addEventListener('scroll', function (e) { if (e.target.classList && e.target.classList.contains('rb-chips')) { barFade(); } }, true);
  // SPEC28 5.4: the skip link (the first element of the page) puts the focus on the content; the
  // address stays as it is (a "#app" in it would be one more history entry)
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a.skip');
    if (!a) { return; }
    e.preventDefault(); app.focus();
  });
  window.addEventListener('beforeprint', function () { app.querySelectorAll('details.notesfold:not([open]),.srow .rdet:not([open])').forEach(function (d) { d.open = true; d.setAttribute('data-print-opened', '1'); }); });
  window.addEventListener('afterprint', function () { app.querySelectorAll('details[data-print-opened]').forEach(function (d) { d.open = false; d.removeAttribute('data-print-opened'); }); });
  window.addEventListener('afterprint', onePageGone);
  var lastW = window.innerWidth;
  window.addEventListener('resize', function () {
    if (Math.abs(window.innerWidth - lastW) < 40) { return; }
    lastW = window.innerWidth;
    clearTimeout(S.resizeT);
    S.resizeT = setTimeout(function () { S.dwFix = null; if (S.view === 'input' || S.view === 'front') { render(); } else if (S.summary && S.run && S.run.status === 'done') { rerenderResult(); } }, 250);
  });

  // ------------------------------------------------------------------ the installed program (SPEC28 package 7)
  // 7.2: "Quit the app" (desktop mode only). With a run waiting or running it asks first; then
  // POST /api/quit and the page says the app has stopped. A reply that never comes is taken as
  // stopped too (the app may have gone before it answered).
  var QUIT_ASK = 'A run is going. Quitting stops it; it will be listed as interrupted.';
  function quitApp(btn) {
    if (S.stopped || S.quitting) { return; }
    S.quitting = true;
    api('GET', '/api/runs').then(function (r) {
      var going = Object.keys(S.active).length > 0 || (r.status === 200 && (r.data.runs || []).some(function (m) { return m.status === 'queued' || m.status === 'running'; }));
      return going ? askFirst(QUIT_ASK, 'Quit the app', 'Keep it running', btn) : true;
    }).then(function (ok) {
      if (!ok) { S.quitting = false; return null; }
      return api('POST', '/api/quit', {}).then(function (r) {
        S.quitting = false;
        if (r.status === 200 || r.status === 0) { renderStopped(r.status === 200 ? r.data.unfinished_runs : 0); }
        else { alertBox((r.data.error || {}).text || 'The app could not be stopped.'); }
      });
    }).catch(function (err) { S.quitting = false; pageFailed(err); });
  }
  function renderStopped(unfinished) {
    S.stopped = true;
    stopPoll(); holdCheck();
    if (watchT) { clearInterval(watchT); watchT = null; }
    if (ALIVE.timer) { clearInterval(ALIVE.timer); ALIVE.timer = null; }
    if (CONN.timer) { clearTimeout(CONN.timer); CONN.timer = null; }
    CONN.down = false; CONN.then = {};
    S.drawer = false; renderDrawer(); hideNote();
    ['connbar', 'errbar'].forEach(function (id) { var n = document.getElementById(id); if (n) { n.remove(); } });
    document.querySelectorAll('.topbar button, .topbar .runmark').forEach(function (n) { n.remove(); });
    document.title = 'The app has stopped';
    app.innerHTML = '<div class="wrap"><section class="card stopped" role="status"><h2 tabindex="-1" id="stopped-h">The app has stopped.</h2>' +
      '<p>You can close this window.</p>' + (unfinished > 0 ? '<p class="small soft">The run that was going is listed as interrupted when you start the app again.</p>' : '') + '</section></div>';
    var h = document.getElementById('stopped-h'); if (h) { h.focus({preventScroll: true}); }
    window.scrollTo(0, 0);
  }
  // 7.8: "Open the runs folder", "Open the log folder": the app opens its own folder
  function openFolder(which, btn) {
    if (which !== 'runs' && which !== 'logs') { return; }
    btn.disabled = true;
    api('POST', '/api/open-folder', {which: which}).then(function (r) {
      btn.disabled = false;
      if (r.status === 200) { announce(which === 'runs' ? 'The runs folder was opened.' : 'The log folder was opened.'); }
      else { alertBox((r.data.error || {}).text || 'The folder could not be opened.'); }
    }).catch(pageFailed);
  }
  // 7.3: while this page is open it tells the app every 30 s (the app stops by itself after 15
  // minutes without a page and without a run)
  var ALIVE = {ms: 30000, timer: null};
  function startAlive() {
    if (ALIVE.timer) { return; }
    ALIVE.timer = setInterval(function () { if (!S.stopped && !CONN.restarted) { api('POST', '/api/alive', {}).catch(pageFailed); } }, ALIVE.ms);
  }
  // 7.7: the version at the foot of every screen
  function versionLine() {
    var pkg = (M.engine || {}).package || '', d = M.desktop;
    if (!d) { return pkg === 'source checkout' ? 'physicroll, source checkout' : 'physicroll ' + pkg; }
    var b = d.build || {}, bits = [];
    if (b.commit && b.commit !== 'unknown') { bits.push('build ' + String(b.commit).slice(0, 7)); }
    if (b.build_date) { bits.push(String(b.build_date).slice(0, 10)); }
    return M.engine.app.name + ' ' + (d.version || pkg) + (bits.length ? ' (' + bits.join(', ') + ')' : '');
  }

  // ------------------------------------------------------------------ start
  function topbar() {
    var bar = document.createElement('header');
    bar.className = 'topbar';
    bar.innerHTML = '<div class="brand"><h1>' + esc(M.engine.app.name) + '</h1><small>' + esc(M.engine.app.subtitle) + '</small></div>' +
      '<p class="appline">' + esc(M.engine.app.line) + '</p>' +
      '<button type="button" class="btn" data-new="1">New screening</button><button type="button" class="btn prevbtn" data-drawer="1">Previous runs<span class="runmark" hidden></span></button>' +
      (M.desktop ? '<button type="button" class="btn quitbtn" data-quit="1">Quit the app</button>' : '') +
      '<span class="sr" id="runmark-live" aria-live="polite"></span>';
    document.body.insertBefore(bar, app);
    m3dToggle(bar);                     // issue 97: the toggle "3D view" (06k_mill3d.js); it looks for itself in the page
    var foot = document.createElement('footer');
    foot.className = 'appfoot'; foot.textContent = versionLine();
    document.body.insertBefore(foot, app.nextSibling);
    if (M.desktop) { startAlive(); }
    // SPEC28 4.1, 4.2: the connection bar (hidden while the app answers)
    var conn = document.createElement('div');
    conn.id = 'connbar'; conn.className = 'connbar'; conn.setAttribute('role', 'status'); conn.hidden = true;
    document.body.insertBefore(conn, app);
    paintConn();
    var note = document.createElement('div');
    note.id = 'donenote'; note.className = 'donenote'; note.setAttribute('role', 'status'); note.setAttribute('aria-live', 'polite');
    note.addEventListener('click', function (e) { if (e.target.closest('[data-note-close]')) { hideNote(); var b = document.querySelector('[data-drawer="1"]'); if (b) { b.focus({preventScroll: true}); } } });
    document.body.appendChild(note);
  }

  // ------------------------------------------------------------------ runs going on (package 3)
  // finding 4: while any run is going, a small "running, 45 s" mark on "Previous runs" on every
  // screen; when it ends where the person is not looking, the mark says "done", the tab title
  // starts with "Done - " and a notice offers "Open the result", all until the result is opened.
  // Each is announced politely; nothing takes the focus.
  var watchT = null;
  function watchUpdate(run, silent) {
    if (!run || !run.id) { return; }
    var was = S.active[run.id], going = run.status === 'queued' || run.status === 'running';
    if (going) {
      S.active[run.id] = {id: run.id, name: run.name || '', status: run.status, elapsed: isNum(run.elapsed_s) ? run.elapsed_s : 0, at: Date.now()};
      if (!was) { say('A run is going: "' + (run.name || '') + '".'); }
      if (!watchT) { watchT = setInterval(watchTick, 1000); }
    } else if (was) {
      delete S.active[run.id];
      if (!silent) { finished(run); }
      // package 3 fix: "Back to the run" becomes "Back to the result" once it is done
      app.querySelectorAll('.backres[data-open-run="' + run.id + '"]').forEach(function (b) { b.textContent = 'Back to the result'; });
    }
    paintMark();
  }
  // package 3 fix: the waiting view's counter and the mark read one clock with one rounding
  function runSeconds(id) {
    var a = S.active[id];
    return a ? Math.round(a.status === 'running' ? a.elapsed + (Date.now() - a.at) / 1000 : 0) : null;
  }
  function watchTick() {
    var ids = Object.keys(S.active);
    if (!ids.length) { clearInterval(watchT); watchT = null; paintMark(); return; }
    ids.forEach(function (id) {
      var a = S.active[id];
      // the waiting view (and a what-if waiting on its result) ask for this run themselves
      if ((S.view === 'run' && S.run && S.run.id === id && S.poll) || S.inlineRun === id || a.busy || CONN.down) { return; }
      a.busy = true;
      api('GET', '/api/runs/' + id).then(function (r) {
        if (S.active[id]) { S.active[id].busy = false; }
        if (r.status === 200) { watchUpdate(r.data.run); } else if (r.status === 404) { delete S.active[id]; paintMark(); }
      }).catch(pageFailed);
    });
    paintMark();
  }
  function finished(run) {
    var viewing = S.view === 'run' && S.run && S.run.id === run.id;
    if (viewing && !document.hidden) { return; }           // the result opens in front of the person
    S.doneRun = {id: run.id, name: run.name || '', ok: run.status === 'done'};
    paintTitle(); paintMark();
    if (!viewing) { showNote(); } else { say('The run "' + S.doneRun.name + '" is done.'); }
  }
  function clearDone() { S.doneRun = null; paintTitle(); paintMark(); hideNote(); }
  function say(t) { var l = document.getElementById('runmark-live'); if (l) { l.textContent = t; } }
  function paintMark() {
    var m = document.querySelector('.topbar .runmark');
    if (!m) { return; }
    var list = Object.keys(S.active).map(function (k) { return S.active[k]; });
    var run = list.filter(function (a) { return a.status === 'running'; })[0], txt = '', cls = '';
    if (list.length && (CONN.down || CONN.restarted)) { txt = 'not answering'; cls = 'off'; }      // SPEC28 4.1
    else if (run) { txt = 'running, ' + runSeconds(run.id) + ' s'; cls = 'on'; }
    else if (list.length) { txt = 'waiting'; cls = 'on'; }
    else if (S.doneRun) { txt = S.doneRun.ok ? 'done' : 'stopped'; cls = 'done'; }
    if (m.textContent !== txt) { m.textContent = txt; }
    m.className = 'runmark ' + cls; m.hidden = !txt;
    var e = document.getElementById('elapsed');
    if (e && S.view === 'run' && S.run && S.active[S.run.id] && !CONN.down) { var sec = runSeconds(S.run.id) + ' s'; if (e.textContent !== sec) { e.textContent = sec; } }
  }
  function showNote() {
    var n = document.getElementById('donenote'), d = S.doneRun;
    if (!n || !d) { return; }
    n.innerHTML = '<p><span>' + (d.ok ? 'The run "' + esc(d.name) + '" is done.' : 'The run "' + esc(d.name) + '" did not finish.') + '</span>' +
      '<span class="nbtns"><button type="button" class="btn primary" data-open-run="' + esc(d.id) + '">' + (d.ok ? 'Open the result' : 'Open it') + '</button>' +
      '<button type="button" class="btn" data-note-close="1">Close</button></span></p>';
    n.classList.add('on'); positionNote();
  }
  function hideNote() { var n = document.getElementById('donenote'); if (n) { n.classList.remove('on'); n.innerHTML = ''; } }
  // the notice sits above the run bar of the steps, never over it
  function positionNote() {
    var n = document.getElementById('donenote'); if (!n) { return; }
    var rb = document.querySelector('.runbar');
    n.style.bottom = ((rb ? rb.offsetHeight : 0) + 12) + 'px';
  }
  document.addEventListener('visibilitychange', function () {
    if (!document.hidden && S.doneRun && S.view === 'run' && S.run && S.run.id === S.doneRun.id && S.run.status !== 'queued' && S.run.status !== 'running') { clearDone(); }
  });
  // runs already going when the page opens (another tab, or before a reload)
  function watchInit() {
    api('GET', '/api/runs').then(function (r) {
      if (r.status === 0) { whenBack('watch', watchInit); }
      if (r.status !== 200) { return; }
      (r.data.runs || []).forEach(function (m) { if (m.status === 'queued' || m.status === 'running') { watchUpdate(m); } });
    }).catch(pageFailed);
  }
  // finding 10: after a reload the screen of the address, with the answers not yet run
  function restoreWords(info) {
    var t = [];
    if (info.restored) { t.push(info.ran ? 'Restored the answers of the run you started last.' : 'Restored ' + answersWord(info.restored) + ' you had not run yet.'); }
    if (info.dropped.length) { t.push('Left out, no longer accepted by this version of the app: ' + info.dropped.join(', ') + '.'); }
    if (info.lost_file) { t.push('The case file you had opened is not kept over a reload: open it again under "Start from".'); }
    if (info.lost_preset) { t.push('The starting point you had is no longer offered, so your answers were not put back.'); }
    return t.join(' ') || null;
  }
  function startFromStore() {
    var st = stateFromUrl(), saved = ssGet();
    // issue 100: the app's own address after a run is a fresh start
    if (st.screen === 'front' && saved && saved.ran) { ssDel(); saved = null; }
    if (st.screen === 'front' && !saved) { return false; }
    restoreUnsent(saved).then(function (info) {
      if (info) { S.banner = restoreWords(info); }
      if (st.screen === 'run') { openRun(st.id); }
      else if (st.screen === 'step' && M.ways_in.some(function (w) { return w.id === st.way; })) {
        if (S.wayIn !== st.way) { S.wayIn = st.way; touch(); }
        scheduleCheck(); goStep(stepIds().indexOf(st.step) >= 0 ? st.step : stepIds()[0]);
      } else { renderFront(); }
    }).catch(pageFailed);
    return true;
  }
  // SPEC28 4.1: the questions read at start; while the app does not answer, the page says so
  // and starts when it answers
  function onMeta(fn) {
    return api('GET', '/api/meta').then(function (r) {
      if (r.status === 0) {
        app.innerHTML = '<div class="wrap"><section class="card running" role="status"><div class="runhead"><div class="spinner" aria-hidden="true"></div><div><h2>Starting</h2><p class="connline"><strong>' + CONN_LINE + '</strong></p></div></div></section></div>';
        whenBack('start', function () { onMeta(fn); });
        return;
      }
      fn(r);
    }).catch(pageFailed);
  }
  onMeta(function (r) {
    if (r.status !== 200) { app.innerHTML = '<div class="wrap"><div class="card errorbox" role="alert"><p>' + esc((r.data.error || {}).text || 'The app could not start.') + '</p></div></div>'; return; }
    M = r.data;
    M.questions.forEach(function (q) { Q[q.id] = q; });
    (M.recipe_questions || []).forEach(function (q) { Q[q.id] = q; });   // SPEC27 package 7: set-up path only
    topbar();
    setPreset('foil_mill');
    S.banner = null;
    watchInit();
    var back = afterReload();                    // SPEC28 4.2: reopened after a restart of the app
    if (back && back.drawer) { S.drawer = true; refreshRuns(); }
    if (startFromStore()) { return; }
    renderFront();
  });
})();
