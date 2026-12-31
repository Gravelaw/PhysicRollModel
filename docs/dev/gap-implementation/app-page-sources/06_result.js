  // ------------------------------------------------------------------ running view
  // interface review package 3 (finding 4): the expected time from the app's own records of
  // earlier runs (sent by the server), a bar of the time gone against it that never fills before
  // the run ends, what a quick run leaves out behind one fold; the steps
  // of the run only with the 3D view on (06o_mill3d_run.js)
  // what a run that comes from another is: the same inputs run again ('rerun'), the answers
  // updated from "What to check next" ('update'), a what-if tried beside a result ('what_if') or
  // the second step of a set-up check ('sensitivity'); '' for a run of its own. The server says
  // so (change_kind); a run stored before that is read from its changes and name.
  function changeKind(run) {
    if (run.kind === 'sensitivity') { return 'sensitivity'; }
    if (run.change_kind) { return run.change_kind; }
    var ch = run.changes || [];
    if (ch.length === 1 && / of the same inputs$/.test(ch[0])) { return 'rerun'; }
    if (/ \(updated\)$/.test(run.name || '')) { return 'update'; }
    return ch.length ? 'what_if' : '';
  }
  // the waiting view's line: "Detailed run of the same inputs.", "Quick run of your updated
  // answers (…).", "Quick run of a what-if (…)."
  function runKindLine(run, prof) {
    var k = changeKind(run), ch = esc((run.changes || []).join(', '));
    if (k === 'rerun') { return esc(prof.label) + ' run of the same inputs.'; }
    if (k === 'update') { return esc(prof.label) + ' run of your updated answers' + (ch ? ' (' + ch + ')' : '') + '.'; }
    if (k === 'what_if') { return esc(prof.label) + ' run of a what-if (' + ch + ').'; }
    return esc(prof.label) + ' run.';
  }
  function renderRunning(st) {
    var run = st.run;
    var prof = M.profiles[run.profile] || {label: run.profile, left_out: []};
    var queued = run.status === 'queued';
    var setup = run.way_in === 'setup', sens = run.kind === 'sensitivity';
    var title = queued ? 'Waiting to start' : sens ? 'Computing what moves it' : setup ? 'Checking the set-up' : 'Running the screening';
    var what = sens ? '' : setup ? 'Each pass is worked out on its own, up to four at a time.' : '';
    app.innerHTML = '<div class="wrap"><section class="card running' + m3dwClass(st) + '">' + m3dwOpen(st) + '<div class="runhead"><div class="spinner" aria-hidden="true"></div><div>' +
      '<h2 id="run-title">' + title + '</h2><p class="soft">' + (sens ? esc(prof.label) + ' run.' : runKindLine(run, prof)) +
      '<span id="run-queue">' + (queued && st.queue_position ? ' Place in the queue: ' + st.queue_position + '.' : '') + '</span></p></div></div>' +
      '<p class="elapsed num" id="elapsed">0 s</p><p class="connline" id="run-conn" role="status" hidden></p>' +
      '<div class="waitbar" id="waitbar" hidden><div class="wb-fill" id="wb-fill"></div></div>' +
      '<p class="wb-text" id="wb-text"></p><p class="sr" id="wb-live" aria-live="polite"></p>' +
      (!setup ? leftOutLine(run, prof, setup) : '') +
      (what ? '<p class="small soft">' + what + '</p>' : '') +
      (sens && run.estimate && run.estimate.text ? '<details class="lofold small"><summary>How it is computed</summary><p>' + esc(run.estimate.text) + '</p></details>' : '') +
      '<p class="small soft">You can leave this page: "Previous runs" shows when it is done.</p>' +
      '<div class="takeaway">' + (queued ? '<button type="button" class="btn" data-cancel="' + run.id + '">Cancel this run</button>' : '') +
      (sens && run.base_run_id && !run.base_deleted ? '<button type="button" class="btn" data-open-run="' + esc(run.base_run_id) + '">Back to the table</button>' : '') +
      '<button type="button" class="btn" data-back-input="1">Back to the answers</button></div>' + m3dwClose(st) + '</section></div>';
    updateRunning(st);
  }
  // each poll: the seconds, the bar and its line; the bar holds short of full past the estimate
  function updateRunning(st) {
    var run = st.run, est = st.estimate || {}, el_ = isNum(run.elapsed_s) ? run.elapsed_s : 0;
    var e = document.getElementById('elapsed'); if (!e) { return; }
    var rs = runSeconds(run.id);                       // the same clock as the mark (package 3 fix)
    e.textContent = (rs === null ? Math.round(el_) : rs) + ' s';
    var bar = document.getElementById('waitbar'), fill = document.getElementById('wb-fill'), tx = document.getElementById('wb-text');
    var q = document.getElementById('run-queue'), queued = run.status === 'queued';
    if (q) { q.textContent = queued && st.queue_position ? ' Place in the queue: ' + st.queue_position + '.' : ''; }
    var full = isNum(est.full_s) && est.full_s > 0 ? est.full_s : null;
    var late = !!full && !queued && el_ > full;
    bar.hidden = !full;
    if (full) {
      var f = queued ? 0 : Math.min(el_ / full, 1) * 0.94;     // never full while it runs
      fill.style.width = (f * 100).toFixed(1) + '%';
      bar.classList.toggle('late', late);
    }
    var text = (est.text || '') + (late && est.late ? ' ' + est.late + ' Keep waiting, or go back to the answers.' : '');
    if (tx.textContent !== text) { tx.textContent = text; }
    var live = document.getElementById('wb-live'), say = queued ? 'Waiting to start.' : late ? (est.late || '') : 'Running.';
    if (live && live.getAttribute('data-say') !== say) { live.setAttribute('data-say', say); live.textContent = say; }
    var t = document.getElementById('run-title');
    if (t && !queued && t.textContent === 'Waiting to start') { t.textContent = run.kind === 'sensitivity' ? 'Computing what moves it' : run.way_in === 'setup' ? 'Checking the set-up' : 'Running the screening'; }
    m3dwTick(st);                         // issue 97: the steps and the mill running, only with the 3D view on
  }

  // the count of what a quick run leaves out: the run's own list when the server sent it (the
  // same rule the run applies, so the result shows the same count), else "up to" the profile's
  function leftOutLine(run, prof, setup) {
    var own = Array.isArray(run.left_out), all = (prof.left_out || []).filter(function (x) { return setup || x.indexOf('sensitivity run of the set-up check') < 0; });
    var list = own ? run.left_out : all, n = list.length;
    if (!n) { return ''; }
    return '<details class="lofold small"><summary>A quick run leaves out ' + (own ? n + (n === 1 ? ' part of this case: what it is' : ' parts of this case: what they are') : 'up to ' + n + ' parts: what they are') + '</summary><ul>' +
      list.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></details>';
  }

  // SPEC28 7.8, 7.9: in the installed program an error text that names the log has the button
  // that opens the log folder (the app opens it; the page sends only the word "logs")
  function logButton(text) {
    return M.desktop && /"Open the log folder"/.test(text || '') ? '<button type="button" class="btn" data-open-folder="logs">Open the log folder</button> ' : '';
  }
  function renderFailed(st) {
    var run = st.run, e = run.error || {text: 'The run did not finish. Run the same inputs again.'};
    var q = e.question && Q[e.question];
    var title = run.status === 'cancelled' ? 'This run was cancelled' : run.status === 'interrupted' ? 'This run was interrupted' : run.way_in === 'setup' ? 'The set-up could not be checked' : 'The screening could not be run';
    var calm = run.status === 'cancelled' || run.status === 'interrupted';
    app.innerHTML = '<div class="wrap"><section class="card ' + (calm ? 'banner' : 'errorbox') + '" role="' + (calm ? 'status' : 'alert') + '"><h2>' + title + '</h2><p>' + esc(e.text || '') + '</p>' +
      (q ? '<p>The answer to look at: <strong>' + esc(qWord(q)) + '</strong>.</p><button type="button" class="btn primary" data-goto="' + q.id + '">Go to this question</button> ' : '') +
      logButton(e.text) + '<button type="button" class="btn" data-back-input="1">Back to the answers</button> ' +
      '<button type="button" class="btn" data-rerun="' + run.id + '" data-profile="' + run.profile + '">Run the same inputs again</button></section></div>';
  }

  // ------------------------------------------------------------------ result view
  var SCLASS = {CONSISTENT_LEADING: 's-best', CONSISTENT: 's-fits', WEAKENED: 's-weak', NOT_ASSESSABLE: 's-none', CONTRADICTED: 's-no'};
  var SICON = {CONSISTENT_LEADING: '★', CONSISTENT: '✓', WEAKENED: '▽', NOT_ASSESSABLE: '?', CONTRADICTED: '✕'};

  function standWords(c) {
    return '<span class="stand ' + SCLASS[c.standing] + '"><span aria-hidden="true">' + SICON[c.standing] + '</span>' + esc(c.standing_words) + '</span>';
  }

  function barsHtml(sum, ids, opts) {
    opts = opts || {};
    var by = {}, old = {};
    sum.causes.forEach(function (c) { by[c.id] = c; });
    if (opts.old) { opts.old.causes.forEach(function (c) { old[c.id] = c; }); }
    var scores = [0, 1];
    ids.forEach(function (id) { if (by[id]) { scores.push(by[id].score); } if (old[id]) { scores.push(old[id].score); } });
    var lo = Math.min.apply(null, scores), hi = Math.max.apply(null, scores);
    var span = hi - lo, z = (0 - lo) / span * 100;
    function pos(sc) { var a = (Math.min(sc, 0) - lo) / span * 100, b = (Math.max(sc, 0) - lo) / span * 100; return {left: a, width: Math.max(b - a, 0.6)}; }
    var h = '<div class="axis" aria-hidden="true"><span></span><span></span><span class="ax"><span>' + (lo < 0 ? '← does not fit (' + lo + ')' : '0') + '</span><span>fits (' + hi + ') →</span></span><span>score</span></div>';
    h += '<div class="bars" role="list">';
    ids.forEach(function (id) {
      var c = by[id];
      if (!c) { return; }
      var start = opts.old && old[id] ? pos(old[id].score) : pos(c.score);
      var end = pos(c.score);
      var oldMark = opts.old && old[id] && old[id].score !== c.score ? '<span class="old" style="left:' + pos(old[id].score).left + '%;width:' + pos(old[id].score).width + '%" title="before"></span>' : '';
      var label = c.name + ': ' + c.standing_words + ', score ' + c.score + (opts.old && old[id] && old[id].score !== c.score ? ' (before ' + old[id].score + ')' : '');
      var prHide = (c.standing === 'CONTRADICTED' || c.standing === 'NOT_ASSESSABLE') ? ' class="pr-hide"' : '';
      h += '<div role="listitem"' + prHide + '><button type="button" class="bar' + (opts.old && old[id] && (old[id].score !== c.score || old[id].standing !== c.standing) ? ' changed' : '') + '" data-cause="' + id + '" aria-expanded="' + (S.openCause === id && !opts.compact ? 'true' : 'false') + '" aria-label="' + esc(label) + '"' + (opts.compact ? ' tabindex="-1"' : '') + '>' +
        '<span class="pic">' + picto(c.pictogram) + '</span><span class="nm"><b>' + esc(c.name) + '</b>' + standWords(c) + '</span>' +
        '<span class="track"><span class="zero" style="left:' + z + '%"></span>' + oldMark +
        '<span class="fill ' + SCLASS[c.standing] + '" data-left="' + end.left + '" data-width="' + end.width + '" style="left:' + start.left + '%;width:' + start.width + '%"></span></span>' +
        '<span class="score num">' + c.score + (opts.old && old[id] && old[id].score !== c.score ? '<br><span class="small soft">was ' + old[id].score + '</span>' : '') + '</span></button>';
      // issue 100: why it is listed before a cause with the same score; not in another order
      if (c.tie_break_words && !opts.compact && !opts.reordered) { h += '<p class="small soft tiebreak">' + esc(c.tie_break_words) + '</p>'; }
      if (!opts.compact) { h += alsoCalled(c); }
      if (S.openCause === id && !opts.compact) { h += causeDetail(c); }
      h += '</div>';
    });
    return h + '</div>';
  }

  // interface review A7: the first three lines open, the rest under one fold; a partial answer
  // counted as a match says why (why_words, from the plain layer)
  function evidList(items, empty, more) {
    if (!items.length) { return '<p class="empty">' + esc(empty) + '</p>'; }
    function li(e) {
      var good = e.verdict === 'SUPPORTS';
      return '<li><span class="vw ' + (good ? 'ok' : 'no') + '"><span aria-hidden="true">' + (good ? '✓' : '✕') + '</span> ' + esc(e.verdict_words) +
        '</span> <span class="w">(' + esc(e.weight_words) + ')</span>: <span class="lab">' + esc(e.label) + '</span>' +
        '<ul class="evsub small">' + (e.seen_words ? '<li>' + esc(e.seen_words) + '</li>' : '') + (e.model_words ? '<li>' + esc(e.model_words) + '</li>' : '') +
        '<li>' + esc(e.expects_words) + '</li>' + (e.why_words ? '<li class="why">' + esc(e.why_words) + '</li>' : '') +
        (e.per_roll_words ? '<li class="roll">' + esc(e.per_roll_words) + '</li>' : '') + '</ul></li>';   // SPEC30 package 10
    }
    var rest = items.slice(3);
    return '<ul class="evid">' + items.slice(0, 3).map(li).join('') + '</ul>' +
      (rest.length ? '<details class="more evmore"><summary>' + rest.length + ' more ' + esc(more) + '</summary><ul class="evid">' + rest.map(li).join('') + '</ul></details>' : '');
  }

  function causeDetail(c) {
    var nl = c.not_looked_at.length ? '<ul class="evid">' + c.not_looked_at.map(function (x) {
      var qs = x.questions.filter(function (q) { return Q[q]; });
      return '<li>' + esc(x.label.charAt(0).toUpperCase() + x.label.slice(1)) + (qs.length ? ' <button type="button" class="btn link" data-answer="' + esc(qs.join(',')) + '">Answer this</button>' : '') +
        (S.openChecks['nl-' + c.id + '-' + qs.join(',')] ? inlineQs(qs) : '') + '</li>';
    }).join('') + '</ul>' : '<p class="empty">Everything this cause looks at has an answer.</p>';
    return '<div class="detail" id="detail-' + c.id + '"><div class="top"><div>' + picto(c.pictogram, true) + '</div><div><h3>' + esc(c.name) + '</h3>' +
      '<p>' + esc(c.description) + '</p><p>' + standWords(c) + ' <span class="num small">score ' + c.score + ', place ' + c.rank + ' of 20</span></p></div></div>' +
      '<div class="cols"><div><h4>What fits</h4>' + evidList(c.fits_because, 'Nothing entered speaks for it yet.', c.fits_because.length - 3 === 1 ? 'line that fits' : 'lines that fit') + '</div>' +
      '<div><h4>What speaks against it</h4>' + evidList(c.speaks_against, 'Nothing entered speaks against it.', c.speaks_against.length - 3 === 1 ? 'line that speaks against it' : 'lines that speak against it') + '</div></div>' +
      // SPEC30 package 10: a roll fact the mark rule's evidence line does not carry, one plain line
      (c.roll_lines && c.roll_lines.length ? c.roll_lines.map(function (t) { return '<p class="small rollfact">' + esc(t) + '</p>'; }).join('') : '') +
      '<h4>Not looked at yet</h4>' + nl + '<h4>How to check on the floor</h4><p>' + esc(c.short_check || c.how_to_check) + '</p>' +
      (c.short_check ? checkFold('cc-' + c.id, [c.how_to_check], c.short_check) : '') +
      (c.candidate_pitch ? '<h4>A candidate spacing (not evidence)</h4><p>' + esc(c.candidate_pitch.text) + '</p><ul class="small">' + c.candidate_pitch.rows.map(function (r) { return '<li>' + esc(r.text) + '</li>'; }).join('') + '</ul>' : '') + '</div>';
  }

  // inline answers for the check-and-update loop (edits pending changes of the shown run)
  var PEND = {get: function (id) {
    if (Object.prototype.hasOwnProperty.call(S.pending, id)) { return S.pending[id]; }
    var v = S.runAnswers ? S.runAnswers.values[id] : null; return v === undefined ? null : v;
  }, prefix: 'p', origin: false};
  // interface review package 2 (finding 3): "Update the result" and "Discard" sit directly under
  // the answer they belong to, inside the opened block
  function inlineQs(ids) {
    var drawn = ids.filter(function (id) { return Q[id].kind !== 'positions' && Q[id].kind !== 'nozzles'; });
    return '<div class="inline-q">' + ids.map(function (id) {
      return Q[id].kind === 'positions' || Q[id].kind === 'nozzles' ? '<p class="small">Change this one in the answers (it needs the drawing): <button type="button" class="btn link" data-goto="' + id + '">open the question</button></p>' : renderQ(Q[id], PEND);
    }).join('') + (drawn.length ? pendingBar() : '') + '</div>';
  }
  function pendingBar() {
    var ids = Object.keys(S.pending);
    if (!ids.length) { return '<div class="pending idle noprint" role="status"><span class="small soft">Choose an answer above, then update the result.</span></div>'; }
    return '<div class="pending noprint" role="status"><span>Changed: ' + esc(ids.map(function (i) { return qWord(Q[i]) + ' → ' + fmtVal(Q[i], S.pending[i]); }).join('; ')) +
      '</span><span class="pbtns"><button type="button" class="btn primary" data-update="1">Update the result</button><button type="button" class="btn" data-discard="1">Discard</button></span></div>';
  }

  // the rule of the trust level: a line per sentence that names a level (issue 88, family 10)
  function ruleHtml(rule) {
    var xs = rule.replace(/\. (?=(?:LOW|MODERATE|Never) )/g, '.\n').split('\n');
    return '<p class="small soft">' + esc(xs[0]) + '</p>' + (xs.length > 1 ? '<ul class="small soft">' + xs.slice(1).map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>' : '');
  }
  function trustBox(t, where, fixedLow) {
    var words = {LOW: 'Low', MODERATE: 'Moderate', FAIR: 'Fair'};
    return '<div class="trustwrap ' + where + '"><div class="trust" aria-label="Trust level"><strong>Trust level: ' + words[t.level] + '</strong>' +
      '<div class="meter" role="img" aria-label="Trust level ' + words[t.level] + ', step ' + t.step + ' of 3">' +
      t.levels.map(function (l) { return '<span class="' + (l === t.level ? 'on' : '') + '">' + words[l] + '</span>'; }).join('') + '</div>' +
      (fixedLow ? '<p class="small">' + esc(fixedLow) + '</p>' : t.level === 'LOW' ? '<p class="small">Low is the normal level until your own mill values and more observations are entered.</p>' : '') +
      '<details' + (S.trustOpen !== false ? ' open' : '') + ' data-trust="1"><summary>Why not higher?</summary><ul class="small">' +
      (t.reasons.length ? t.reasons.map(function (r) {
        var m = /^(.*?): (.{80,})$/.exec(r.text);
        return m ? '<li>' + esc(m[1]) + '. <details class="inline"><summary>Which ones</summary>' + esc(m[2]) + '</details></li>' : '<li>' + esc(r.text) + '</li>';
      }).join('') : '<li>No cap applies; the level is never higher than fair because nothing has been compared with plant data.</li>') +
      '</ul><details class="noprint"><summary class="small">The rule</summary>' + ruleHtml(t.rule) + '</details></details></div>' +
      '<p class="small soft noprint">The full list of what this tool assumes and cannot decide is in the list of limitations in the tool\'s documentation.</p></div>';
  }

  // issue 88: the first screen. The headline card holds what was screened, the result, one
  // statement of what it is and is not, and the trust level in one line; every other text of the
  // card is in its fold. The first checks stand beside or under it, each with its cause and that
  // cause's standing; the full list is the card "What to check next"
  function moreAbout(html) {
    return '<details class="more hmore noprint" data-more="about"' + (S.openMore && S.openMore.about ? ' open' : '') + '><summary>More about this result</summary>' + html + '</details>';
  }
  function trustLine(t) {
    var w = {LOW: 'Low', MODERATE: 'Moderate', FAIR: 'Fair'}[t.level];
    return '<p class="trustline"><strong>Trust level: ' + w + '.</strong> ' + (t.short ? esc(t.short) + ' ' : '') + '<a class="noprint" href="#trust" data-jump="trust">Why, and the rule</a></p>';
  }
  function shortHead(sum) {
    var hl = sum.headline;
    return (hl.screened ? '<p class="screened">' + esc(hl.screened) + '</p>' : '') + '<p class="text">' + esc(hl.lead || hl.text) + '</p>' +
      (hl.also ? '<p class="also">' + esc(hl.also) + '</p>' : '') + (hl.limits || []).map(function (t) { return '<p class="also hlimit">' + esc(t) + '</p>'; }).join('') +
      '<p class="statusline"><span aria-hidden="true">ⓘ</span><span>' + esc(hl.statement || sum.status_words) + '</span></p>' + trustLine(sum.trust);
  }
  // issue 88, family 6: the one list behind "Check first" (its first five) and "What to check
  // next" (all of it): the open checks by the standing of their cause, the checks of the changes
  // named, then the answered ones. A rule-based summary and one stored before revision 14 have no
  // such list: it is put together from the headline's checks and the full texts
  function checkRows(sum) {
    if (sum.check_rows) { return sum.check_rows; }
    var held = {};
    function row(c) {
      var line = isNum(c.index) ? sum.next_checks[c.index] : null, full = line ? line.text : c.text;
      if (line) { held[c.index] = true; }
      return Object.assign({}, c, {questions: line ? line.questions : [], full: full && full !== c.short ? [full] : []});
    }
    var head = (sum.headline.checks || []).map(row);
    var hist = sum.next_checks.filter(function (c) { return c.first; }).map(function (c) { return Object.assign({}, c.first, {questions: [], full: [c.text]}); });
    var rest = sum.next_checks.filter(function (c, i) { return !c.first && !held[i]; }).map(function (c) { return {short: c.text, cause: '', questions: c.questions, answered: c.answered, full: []}; });
    function which(xs, done) { return xs.filter(function (c) { return !!c.answered === done; }); }
    return which(head, false).concat(hist, which(rest, false), which(head, true), which(rest, true));
  }
  function checkCause(c) {
    return c.cause ? '<span class="fcc">' + esc(c.cause) + (c.standing_words ? ' <b class="fcs s-' + esc(FIRST_CLASS[c.standing] || 'none') + '">' + esc(c.standing_words) + '</b>' : '') +
      (c.answered ? ' ' + DONE_TAG : '') + '</span>' : c.answered ? DONE_TAG : '';
  }
  var DONE_TAG = '<span class="tag done"><span aria-hidden="true">✓</span> answered</span>';
  // the long text a short check stands for: how it is done, what the result means, what else to look at
  function checkFold(key, full, short) {
    return full.length ? '<details class="rowmore notesfold" data-more="' + esc(key) + '"' + (S.openMore && S.openMore[key] ? ' open' : '') + '><summary>Check in full<span class="sr">: ' + esc(short) + '</span></summary><div class="rowbody">' +
      full.map(function (t) { return '<p>' + esc(t) + '</p>'; }).join('') + '</div></details>' : '';
  }
  function firstChecks(sum) {
    var all = checkRows(sum), cs = all.filter(function (c) { return c.cause; }).slice(0, 5);
    if (!cs.length) { return ''; }
    return '<section class="card firstchecks noprint" aria-labelledby="firstchecks-h"><h2 id="firstchecks-h">Check first</h2>' + (sum.headline.checks_note ? '<p class="small fcnote">' + esc(sum.headline.checks_note) + '</p>' : '') + '<ol>' + cs.map(function (c) {
      return '<li><span class="fct">' + esc(c.short) + '</span> ' + checkCause(c) + '</li>';
    }).join('') + '</ol><p class="fcall"><a href="#checknext" data-jump="checknext">All checks (' + all.length + ')</a></p></section>';
  }
  var FIRST_CLASS = {CONSISTENT_LEADING: 'best', CONSISTENT: 'fits', WEAKENED: 'weak', CONTRADICTED: 'no', fits: 'best', open: 'none'};

  function profileLine(sum, run) {
    var p = sum.profile || {id: run.profile, label: run.profile, left_out: []};
    return '<div class="profile"><span><strong>' + esc(p.label) + ' run</strong>' + (isNum(run.elapsed_s) ? ' (' + Math.round(run.elapsed_s) + ' s)' : '') + '.</span>' +
      (p.left_out && p.left_out.length ? '<details><summary>What the quick run left out (' + p.left_out.length + ')</summary><ul class="small">' +
        p.left_out.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></details>' +
        '<button type="button" class="btn noprint" data-rerun="' + run.id + '" data-profile="detailed">Run in detail</button>' : '<span>The case as entered, nothing left out.</span>') + '</div>';
  }

  function changeBox(sum) {
    var cmp = sum.compared_with_base;
    if (!cmp) { return ''; }
    var main = cmp.changes.filter(function (c) { return c.standing_before !== c.standing_after || c.score_before !== c.score_after; });
    var moved = cmp.changes.length - main.length;
    var line = cmp.line ? '<p class="cline"><strong>' + esc(cmp.line) + '</strong> <span class="small soft">(' + esc((S.run.changes || []).join(', ')) + ')</span></p>' :
      '<strong>What changed since the earlier result</strong> (' + esc((S.run.changes || []).join(', ')) + ')';
    return '<div class="change" role="status" id="changeline">' + line + (cmp.version_note ? '<p class="banner">' + esc(cmp.version_note) + '</p>' : '') + (cmp.line ? '<details class="cmore"><summary>Cause by cause</summary>' : '') +
      (main.length ? '<ul>' + main.map(function (c) {
        return '<li><strong>' + esc(c.name) + '</strong>: ' + (c.standing_before !== c.standing_after ? esc(standingWordsOf(c.standing_before)) + ' → <strong>' + esc(standingWordsOf(c.standing_after)) + '</strong>, ' : esc(standingWordsOf(c.standing_after)) + ', ') +
          'score ' + c.score_before + ' → ' + c.score_after + ', place ' + c.rank_before + ' → ' + c.rank_after + '</li>';
      }).join('') + '</ul>' : '<p>No cause changed its standing or score.</p>') +
      (moved ? '<p class="small">' + moved + ' other cause' + (moved > 1 ? 's' : '') + ' moved place only because of the change above.</p>' : '') +
      (cmp.trust ? '<p>' + esc(cmp.trust.replace(/\bLOW\b/g, 'low').replace(/\bMODERATE\b/g, 'moderate').replace(/\bFAIR\b/g, 'fair')) + '</p>' : '') +
      (cmp.line ? '</details>' : '') + (S.run && S.run.base_deleted ? '<p class="small soft">Made from a run that was deleted since.</p></div>' :   // SPEC28 4.7
      '<button type="button" class="btn noprint" data-open-run="' + cmp.base_run_id + '">Back to the earlier result</button> <span class="small soft">In the bars, the thin grey line is the earlier score.</span></div>');
  }
  function standingWordsOf(s) { return M.standing_words[s] || s; }

  function stripResult(sum, compact) {
    var sv = sum.strip_view;
    if (!sv.available) { return '<p class="empty">No across-the-width picture: this case has no spray header or width model.</p>'; }
    var bw = sv.band_width_m;
    var svg = drawStrip({label: 'Across the width: bands you saw, positions the model predicts, nozzles and the roll growth', barrel: sv.barrel_length_m,
      edge: sv.strip_start_m, width: sv.strip_end_m - sv.strip_start_m,
      nozzles: (sv.nozzles || []).map(function (n) { return {pos: n.position_m, index: n.index, number: n.number, level: n.level}; }),
      bands: sv.observed_positions_m.map(function (x) { return {x: x, w: bw}; }), result: sv, compact: compact, rows: sv.spray_row_count || 1});
    if (compact) { return svg; }
    var items = [LEG_BAND];
    sv.predicted.forEach(function (p) { if (p.positions_m.length) { items.push(legKind(p.kind, p.label)); } });
    if (sv.nozzles) {
      items.push({icon: '<circle cx="15" cy="8" r="6" fill="url(#half)" stroke="var(--ink)"/>', text: 'Weak nozzle (half filled); blocked: filled with a cross'});
    }
    if (sv.thermal_profile) { items.push({icon: '<path d="M2 12q8 0 13-8q5 8 13 8" fill="none" stroke="var(--orange)" stroke-width="2"/>', text: 'Roll growth across the barrel (bumps are hot stripes)'}); }
    if (sv.matches.some(function (m) { return m.links.some(function (l) { return l.matched; }); })) {
      items.push({icon: '<line x1="4" y1="14" x2="26" y2="2" stroke="var(--green)" stroke-width="2" stroke-dasharray="3 2"/>', text: 'Your band matches a predicted position (within ' + mmSmall(sv.tolerance_m) + ')'});
    }
    var listRows = sv.observed_positions_m.map(function (x, i) {
      var hits = [];
      sv.matches.forEach(function (m) { m.links.forEach(function (l) { if (l.matched && Math.abs(l.observed_m - x) < 1e-9) { hits.push(m.label.toLowerCase() + ' at ' + mmInt(l.predicted_m - sv.strip_start_m)); } }); });
      return '<li>Band ' + (i + 1) + ' at ' + mmInt(x - sv.strip_start_m) + ': ' + (hits.length ? 'matches ' + esc(hits.join('; ')) : 'no predicted position within ' + mmSmall(sv.tolerance_m)) + '</li>';
    }).join('');
    return '<div class="fig">' + svg + '</div>' + legend(items) + '<details><summary>The same as a list</summary><ul class="small">' + (listRows || '<li>No band positions entered.</li>') + '</ul></details>';
  }

  // the printed page: the flatness roll chart beside the strip picture (the page has room there)
  function shapemeterPrint(sum) {
    var v = sum.shapemeter_view;
    if (!v || !v.available) { return ''; }
    // SPEC28 package 10: the flatness roll card's chart, drawn by the adapter for the printed page
    var card = (sum.addon_cards || []).filter(function (x) { return x.chart && x.chart.type === 'zones'; })[0];
    if (!card || !card.chart_description) { return ''; }
    return '<div class="printonly smprint"><p class="smprint-h"><strong>What your flatness roll would show</strong> (bars: zone readings; line: modelled flatness; dashed: band level)</p>' +
      ecPrintChart(card) + '<p class="smprint-w">' + esc(v.caveat) + '</p></div>';
  }
  // the printed page: the flatness-control card in a compact form (takeaway, valve map, the
  // fixed sentence); its card on the screen is folded under its heading
  function loopPrint(sum) {
    var c = (sum.addon_cards || []).filter(function (x) { return x.id === 'loop' && x.chart; })[0];
    if (!c) { return ''; }
    return '<div class="printonly lpprint"><p class="smprint-h"><strong>' + esc(c.title) + '</strong>: ' + esc(c.takeaway) + '</p>' +
      ecPrintChart(c) + '<p class="smprint-w">' + esc(c.caveat || '') + '</p></div>';
  }
  // the printed page: the cards of the mill's data sheet, the roll drawings and the product
  // rules (SPEC23 package 11) in a compact form: title and takeaway, the chart, the caveat
  function phase3aPrint(sum) {
    var cs = (sum.addon_cards || []).filter(function (x) { return ['milllimits', 'rollstack', 'recipe'].indexOf(x.id) >= 0; });
    if (!cs.length) { return ''; }
    return '<section class="card printonly p3print">' + cs.map(function (c) {
      return '<div class="lpprint"><p class="smprint-h"><strong>' + esc(c.title) + '</strong>: ' + esc(c.takeaway) + '</p>' +
        (c.chart ? (ecCardMoved(c.chart) ? ecPrintChart(c) : chartSvg(c.chart)) : '') + meaningBlock(c) + '<p class="smprint-w">' + esc(c.caveat || '') + '</p></div>';
    }).join('') + '</section>';
  }
  // interface review package 2 (finding 3, A8) and issue 88: every check in one list, in the order
  // of checkRows; five to read, the rest in a fold
  function nextChecks(sum) {
    var all = checkRows(sum).map(function (c, i) { return {c: c, key: 'nc-' + i, qs: c.questions.filter(function (q) { return Q[q]; })}; });
    if (!all.length) { return '<p class="empty">No further checks listed.</p>'; }
    // SPEC28 package 9 (T11): keep the checks still open, or those answered (06f_tables.js)
    var cs = checksState(sum, all);
    TBL.next_checks = {draw: function () { return '<div class="tblock" data-table="next_checks">' + nextChecks(sum) + '</div>'; },
      act: function (a, v) { if (a !== 'cfilter') { return false; } cs.st.filter = cs.st.filter[v] ? {} : (v === 'open' ? {open: true} : {answered: true}); tableRedraw('next_checks', '[data-tc="next_checks"][data-act="cfilter"][data-v="' + v + '"]'); return true; },
      say: function () { return checksState(sum, all).list.length + ' of ' + all.length + ' checks shown.'; }};
    function li(x, k) {
      var open = S.openChecks[x.key];
      return '<li id="' + x.key + '" class="' + (k >= 3 ? 'pr-hide' : '') + (x.c.answered ? ' answered' : '') + '"><div class="row"><div><span class="fct">' + esc(x.c.short) + '</span> ' + checkCause(x.c) + checkFold(x.key + '-full', x.c.full, x.c.short) + '</div>' +
        (x.qs.length ? '<button type="button" class="btn noprint" data-check="' + x.key + '" data-qs="' + esc(x.qs.join(',')) + '" aria-expanded="' + (open ? 'true' : 'false') + '">' + (open ? 'Close' : x.c.answered ? 'Change the answer' : 'I have checked this') + '</button>' :
          '<span class="small soft noprint">No question in the form: note what you find.</span>') + '</div>' +
        (open ? inlineQs(x.qs) : '') + '</li>';
    }
    var rows = cs.list.map(li), more = rows.length - 5;
    return checksTools(cs) + '<ul class="checklist">' + rows.slice(0, 5).join('') + '</ul>' +
      (more > 0 ? '<details class="more noprint" data-jumpopen="1" data-more="checks"' + (S.openMore && S.openMore.checks ? ' open' : '') + '><summary>' + more + ' more check' + (more > 1 ? 's' : '') + '</summary><ul class="checklist">' + rows.slice(5).join('') + '</ul></details>' : '') +
      (rows.length > 3 ? '<p class="printonly small">… and ' + (rows.length - 3) + ' more (see the app).</p>' : '');
  }

  // issue 95: "What changed before it started": one short row per change ticked or history
  // question answered yes (the published defects, the one check that separates it, how many
  // sources and the row's note; the source ids are in the report); nothing when nothing was named
  function historyCard(v) {
    if (!v || !v.rows || !v.rows.length) { return ''; }
    return '<section class="card" id="history"><h2>' + esc(v.title) + '</h2><p class="howto">' + esc(v.lead) + '</p><ul class="histrows">' +
      v.rows.map(function (r) {
        // no source ids on the page (the report names them): how many sources, and the row's note
        var n = r.sources.length;
        var src = 'From ' + n + ' published source' + (n === 1 ? '' : 's') + ', named in the report';
        return '<li data-hist="' + esc(r.id) + '"><p class="hname"><strong>' + esc(r.label) + '</strong></p>' +
          '<p><span class="hlab">Published:</span> ' + esc(r.defects) + '</p>' +
          '<p><span class="hlab">Check:</span> ' + esc(r.check) + '</p>' +
          '<p class="small soft hsrc">' + esc(src) + (r.note ? ': ' + esc(r.note.charAt(0).toLowerCase() + r.note.slice(1)) : '.') + '</p></li>';
      }).join('') + '</ul></section>';
  }

  function whatIfCard() {
    var a = S.runAnswers ? S.runAnswers.values : {};
    var w = S.whatif || {};
    function stepper(id, label, unit, stepv, v) {
      return '<div><label class="w" for="wi-' + id + '">' + esc(label) + '</label><div class="stepper"><button type="button" data-wstep="' + id + '" data-d="' + (-stepv) + '" aria-label="Less">−</button>' +
        '<input type="number" step="any" id="wi-' + id + '" data-wi="' + id + '" value="' + (isNum(v) ? esc(v) : '') + '"><button type="button" data-wstep="' + id + '" data-d="' + stepv + '" aria-label="More">+</button>' +
        '<span class="unit">' + unit + '</span></div></div>';
    }
    var g = S.resultGeometry;
    var nn = g && g.nozzles ? g.nozzles.length : 0;
    var h = '<p class="howto">Change one or two values of this run. The result is what the model says would change, not what will happen on the mill.</p><div class="whatif">' +
      stepper('exit_gauge', 'Exit gauge (must stay below ' + sig(a.entry_gauge, 4) + ' µm)', 'µm', isNum(a.exit_gauge) ? Math.max(0.5, Math.round(a.exit_gauge * 0.05 * 10) / 10) : 1, 'exit_gauge' in w ? w.exit_gauge : a.exit_gauge) +
      stepper('exit_speed', 'Exit speed', 'm/min', 30, 'exit_speed' in w ? w.exit_speed : a.exit_speed) +
      stepper('exit_tension', 'Exit tension (stress, 0 or more)', 'MPa', 2, 'exit_tension' in w ? w.exit_tension : a.exit_tension);
    if (nn) {
      h += '<div><label class="w" for="wi-noz">One nozzle</label><div class="numrow"><select id="wi-noz" data-wi="noz"><option value="">none</option>' +
        g.nozzles.map(function (n) { return '<option value="' + n.index + '"' + (String(w.noz) === String(n.index) ? ' selected' : '') + '>Nozzle ' + n.number + ' (' + mmInt(n.position_m - g.strip_start_m) + ')</option>'; }).join('') +
        '</select><select id="wi-nozstate" data-wi="nozstate"><option value="weak"' + (w.nozstate === 'weak' ? ' selected' : '') + '>weak</option><option value="blocked"' + (w.nozstate === 'blocked' ? ' selected' : '') + '>blocked</option></select></div></div>';
    }
    h += '</div><p><button type="button" class="btn primary" data-trywhatif="1">Try it</button> <span class="err" role="alert">' + esc(S.whatifError || '') + '</span></p>';
    if (S.compare) { h += compareHtml(S.compare); }
    return h;
  }

  function compareHtml(cmp) {
    function col(title, sum) {
      return '<div><h3>' + esc(title) + '</h3><p class="small">' + esc(sum.headline.text) + '</p>' + barsHtml(sum, sum.shortlist_ids.slice(0, 6), {compact: true}) +
        (sum.strip_view.available && sum.family.observed !== 'transverse' ? '<div class="fig">' + stripResult(sum, true) + '</div>' : '') + gaugeTable(sum) + '</div>';
    }
    return '<div class="change"><strong>What the model says would change</strong> (' + esc(cmp.changes.join(', ')) + '). Not what will happen.' +
      '<p>' + esc(cmp.diff) + '</p><div class="compare">' + col('This run', cmp.before) + col('What-if', cmp.after) + '</div>' +
      '<button type="button" class="btn" data-open-run="' + cmp.afterId + '">Open the what-if result</button></div>';
  }
  function notesHtml(sum) {
    // issue 88, family 10: a note for several reasons lists them
    function li(f) {
      return '<li>' + esc(f.text) + (f.items ? '<ul class="small">' + f.items.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>' : f.what_to_do ? '<br>' : '') +
        (f.what_to_do ? '<span class="small soft">What to do: ' + esc(f.what_to_do) + '</span>' : '') + '</li>';
    }
    // under the heading "No action needed", a bare "No action." is not said again
    function quiet(f) { return li(/^No action( needed)?\.$/.test(f.what_to_do) ? {text: f.text} : f); }
    var ns = sum.notes_screen;
    if (!ns) { return '<ul class="flags">' + sum.flags_plain.map(li).join('') + '</ul>'; }      // a run stored before
    // SPEC28 package 9 (T10): a search over the notes and "asks for something" (06f_tables.js);
    // while one is in force, the notes that match in one list
    var nst = notesState(sum);
    TBL.notes = {draw: function () { return notesHtml(sum); }, body: function () { return notesBody(); },
      say: function () { var n2 = notesState(sum); return n2.on ? n2.hits.length + ' of ' + n2.all.length + ' notes shown.' : 'Every note shown.'; }};
    function notesBody() {
      var n2 = notesState(sum);
      if (!n2.on) { return notesPlain(); }
      return activeLine('notes', [(n2.ask ? 'Notes that ask for something' : 'Notes') + (String(n2.q || '').trim() ? ' with "' + String(n2.q).trim() + '"' : '') + ': ' + n2.hits.length + ' of ' + n2.all.length]) +
        (n2.hits.length ? '<ul class="flags">' + n2.hits.map(li).join('') + '</ul>' : '<p class="small soft">No note matches.</p>');
    }
    return '<div class="tblock" data-table="notes">' + notesTools(sum, nst) + '<div data-tbody="notes">' + notesBody() + '</div></div>';
    function notesPlain() {
    return (ns.shown.length ? '<ul class="flags">' + ns.shown.map(li).join('') + '</ul>' : '') +
      (ns.folded.length ? '<details class="more notesfold" data-notes="1"' + (S.notesOpen ? ' open' : '') + '><summary>' + esc(ns.fold_line) + '</summary>' +
        (ns.folded_action ? [['Ask for something', ns.folded_action], ['No action needed', ns.folded_quiet]].filter(function (g) { return g[1].length; }).map(function (g) {
          return '<h4 class="nfh">' + g[0] + ' (' + g[1].length + ')</h4><ul class="flags">' + g[1].map(g[1] === ns.folded_quiet ? quiet : li).join('') + '</ul>';
        }).join('') : '<ul class="flags">' + ns.folded.map(li).join('') + '</ul>') + '</details>' : '');
    }
  }
  // interface review package 2 (finding 1): the result's own sticky bar: back to the answers, a
  // chip per card that is on this result, the report
  function resultBar(items, run) {
    return '<nav class="resbar noprint" aria-label="This result"><button type="button" class="btn rb-back" data-back-input="1">Change the answers</button>' +
      '<div class="rb-chips">' + items.map(function (it) { return '<a class="rb-chip" href="#' + it[0] + '" data-jump="' + it[0] + '">' + esc(it[1]) + '</a>'; }).join('') + '</div>' +
      (run.report_available !== false ? '<button type="button" class="btn rb-rep" data-report="' + run.id + '">Report</button>' : '') + '</nav>';
  }
  // review round 2: the chip strip fades at its right edge while more chips follow (a phone)
  function barFade() {
    var c = app.querySelector('.rb-chips');
    if (c) { c.classList.toggle('more', c.scrollWidth - c.clientWidth - c.scrollLeft > 2); }
  }
  function gaugeTable(sum) {
    var gv = sum.gauge_view;
    if (!gv.available) { return ''; }
    var p = gv.passes.filter(function (x) { return Math.abs(x.exit_thickness_m - sum.pass.exit_thickness_m) < 1e-12; })[0] || gv.passes[gv.passes.length - 1];
    return '<table class="small"><caption class="soft">Pass ' + esc(p.label) + '</caption>' + gv.quantities.map(function (q) {
      var v = p.values[q.key], f = q.unit === 'um' ? 1e6 : 1e-6;
      return '<tr><td>' + esc(q.label) + '</td><td class="num">' + (isNum(v) ? sig(v * f, 3) + ' ' + esc(q.unit_label) : '–') + '</td></tr>';
    }).join('') + '</table>';
  }

  // issue 95 (rank 2): the result of any other kind than bands: published rules. The same
  // pattern as the band result, kept simple: the headline with the trust level, the shortlist as
  // rows (no score bars), what changed before it started, what to check next, the limitations;
  // no source ids (the report names them)
  var FAULT_STANDING_CLASS = {fits: 'k-within', open: 'k-close', does_not_fit: 'k-outside'};
  // issue 101: the plant's and the catalogues' other names of a cause, so that a search finds it;
  // the words that name the fault itself stand once above the list (also_called_line)
  function alsoCalled(c) { return c.also_called ? '<p class="small soft alsoc">Also called: ' + esc(c.also_called) + '.</p>' : ''; }
  // issue 88: a row shows short lines only (its answers, the short check, the first computed line,
  // and what is our reading and not published); the full texts are in the row's own fold, whose
  // state is kept by its key when the page is drawn again
  function faultFold(r) {
    function line(lab, t) { return t ? '<p><span class="hlab">' + lab + '</span> ' + t + '</p>' : ''; }
    function all(lab, first, xs) { return first.more ? line(lab, esc(xs.join('; ')) + '.') : ''; }
    var key = 'row-' + r.id, n = r.sources_count;
    return '<details class="rowmore" data-more="' + esc(key) + '"' + (S.openMore && S.openMore[key] ? ' open' : '') + '><summary>More about this cause<span class="sr">: ' + esc(r.name) + '</span> · ' + n + ' source' + (n === 1 ? '' : 's') + '</summary><div class="rowbody">' +
      all('All that speaks for it:', r.speaks_for_first, r.speaks_for) + all('All that speaks against it:', r.speaks_against_first, r.speaks_against) +
      line('Check in full:', esc(r.check)) +
      line('Computed in full:', r.computed_lines.length ? esc(r.computed_lines.join(' ')) + (r.computed_note ? ' <span class="small soft">' + esc(r.computed_note) + '</span>' : '') : '') +
      line('How it happens:', esc(r.mechanism)) +
      line('Sources (' + n + ') and how sure this is:', esc(r.sources_line) + (r.note ? ': ' + esc(r.note.charAt(0).toLowerCase() + r.note.slice(1)) : '.') + ' ' + esc(r.read_line) + '.') + '</div></details>';
  }
  function faultRow(r) {
    function line(lab, f) { return f.items.length ? '<p><span class="hlab">' + lab + '</span> ' + esc(f.items.join('; ')) + (f.more ? '; + ' + f.more + ' more' : '') + '.</p>' : ''; }
    return '<li data-fault="' + esc(r.id) + '" data-standing="' + esc(r.standing) + '"><p class="hname">' + m3dfName(r) + ' <span class="tag fstand ' + (FAULT_STANDING_CLASS[r.standing] || '') + '">' + esc(r.standing_words) + '</span>' + (r.basis_words ? ' <span class="basis" data-basis="' + esc(r.basis) + '">' + esc(r.basis_words) + '</span>' : '') + '</p><div class="fwhy">' + line('Speaks for it:', r.speaks_for_first) + line('Speaks against it:', r.speaks_against_first) +
      alsoCalled(r) + '</div><div class="fdo"><p><span class="hlab">Check:</span> ' + esc(r.short_check) + '</p>' +
      (r.computed_short ? '<p class="fcomp"><span class="hlab">Computed:</span> ' + esc(r.computed_short).replace(/ %/g, '\u00a0%') + '</p>' : '') + '</div>' + faultFold(r) + '</li>';
  }
  // the general lines of the kind: three to read, the rest in a fold
  function alwaysTrue(xs) {
    function ul(a) { return '<ul class="small">' + a.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul>'; }
    var rest = xs.slice(3);
    return ul(xs.slice(0, 3)) + (rest.length ? '<details class="rowmore" data-more="always"' + (S.openMore && S.openMore.always ? ' open' : '') + '><summary>' + rest.length + ' more, always true</summary>' + ul(rest) + '</details>' : '');
  }
  // the marks of the picture "Where across the width", one per line (the fold of its "how to read")
  var WHERE_POINTS = ['The strip is seen from above, with the spray header over it.', 'Solid bars are the bands you saw.', 'Outlined boxes with a letter are where the model puts a candidate.',
    'The line above shows where the roll grows.', 'Hover, tap or tab to a mark for its position.'];
  // issue 88, family 5: where the numbers of a computed block come from, one line
  function basisLine(v) { return v && v.basis ? '<p class="small soft cbasis">' + esc(v.basis) + '</p>' : ''; }
  function directionHtml(gv) {
    if (!gv.direction_short) { return gv.direction_text ? '<p>' + esc(gv.direction_text) + '</p>' : ''; }
    return '<details class="more"><summary>The direction in numbers</summary><ul class="small">' + gv.direction_more.map(function (t) { return '<li>' + esc(t) + '</li>'; }).join('') + '</ul></details>';
  }
  function renderFaultResult(st) {
    var sum = st.summary, run = st.run, fv = sum.fault_view;
    var low = 'For this kind of fault the level stays Low: the causes come from published rules.';
    setTopbar('faults');
    S.summary = sum; S.resultGeometry = null;
    var bar = [['shortlist', 'Shortlist']];
    if (sum.history_view) { bar.push(['history', 'Before it started']); }
    bar.push(['checknext', 'Check next'], ['trust', 'Trust']);
    var h = '<div class="wrap result faultres">' + resultBar(bar, run) + '<p class="printonly"><strong>' + esc(M.engine.app.name) + ', ' + esc(sum.fault_kind_words) + ': causes from published rules</strong> — ' + esc(sum.case_name) + '</p>';
    function part(title, fn) { var keep = h; try { fn(); } catch (err) { h = keep + partFailed(title, err); } }
    h += failedParts(sum) + m3dPairOpen(sum) + '<div class="firstscreen">';      // issue 97: the frame and the card only with the 3D view on
    part('The headline', function () {
      h += '<section class="card headcard"><div class="headline"><div>' + shortHead(sum) +
        moreAbout('<p>You described: ' + esc(sum.fault_kind_words) + '.</p><p>' + esc(fv.statement) + '</p>') + '</div></div></section>';
    });
    part('Check first', function () { h += firstChecks(sum); });
    h += '</div>';
    part('On the mill', function () { h += m3dCard(sum); });
    part('The shortlist', function () {
      h += '<section class="card" id="shortlist"><h2>The shortlist</h2>' + (fv.also_called_line ? '<p class="small soft alsoc">' + esc(fv.also_called_line) + '</p>' : '') +
        '<p class="howto">Causes published for ' + esc(FAULT_SHORT[sum.fault_kind] || sum.fault_kind_words) + '. Fits: an answer for it, none against. Open: no answer yet. Does not fit: one against.</p>' +
        (fv.computed_line ? '<p class="small soft cbasis">' + esc(fv.computed_line) + '</p>' : '') + (fv.route ? '<p class="small">' + esc(fv.route.text) + '</p>' : '') + '<ul class="histrows faultrows">' + fv.rows.map(faultRow).join('') + '</ul></section>';
    });
    h += m3dPairClose(sum);
    part('The trust level', function () { h += '<section class="card trust-phone noprint" aria-label="Trust level">' + trustBox(sum.trust, '', low) + '</section>'; });
    part('What changed before it started', function () { h += historyCard(sum.history_view); });
    part('What to check next', function () {
      h += '<section class="card" id="checknext"><h2>What to check next</h2><p class="howto">How to read this: the check that separates each cause that fits or is still open.</p><p class="small soft standstill">Check a roll, nozzle, wiper or coil by hand only with the mill stopped, locked out and secured.</p>' +
        (sum.next_checks.length ? '<details class="more notesfold" data-jumpopen="1" data-more="checks"' + (S.openMore && S.openMore.checks ? ' open' : '') + '><summary>All checks (' + sum.next_checks.length + '), in full</summary><ol class="fchecks">' + sum.next_checks.map(function (c) { return '<li>' + esc(c.text) + '</li>'; }).join('') + '</ol></details>' : '<p class="empty">No further checks listed.</p>') + '</section>';
    });
    part('How far to trust this', function () {
      h += '<section class="card" id="trust"><h2>How far to trust this</h2><p class="howto">How to read this: what the tool did here and what it never does.</p>' +
        '<div class="trustcols"><div>' + trustBox(sum.trust, 'trust-top', low) + '</div><div><h3>Always true</h3>' + alwaysTrue(sum.limitations) + '</div></div></section>';
    });
    part('Take it with you', function () {
      h += '<section class="card noprint"><h2>Take it with you</h2><div class="takeaway"><button type="button" class="btn" data-report="' + run.id + '">Open the full report</button>' +
        '<button type="button" class="btn" data-download="case.json">Download the case file</button><button type="button" class="btn" data-download="result.json">Download the result</button>' +
        '<button type="button" class="btn" data-print="' + run.id + '">Print a one-page summary</button><button type="button" class="btn" data-back-input="1">Change the answers</button>' + deleteButton(run) + '</div><div id="delslot"></div></section>';
    });
    h += '</div>';
    app.innerHTML = h;
    barFade();
  }

  function renderResult(st) {
    var sum = st.summary, run = st.run;
    ecDisposeAll();                       // SPEC28 package 10: no instance outlives its drawing
    if (sum.way_in === 'setup') { renderSetupResult(st); return; }
    if (sum.fault_kind) { renderFaultResult(st); return; }      // issue 95 (rank 2)
    setTopbar('causes');
    S.summary = sum;
    S.resultGeometry = sum.strip_view.available ? {nozzles: sum.strip_view.nozzles, strip_start_m: sum.strip_view.strip_start_m} : null;
    var fam = sum.family.observed;
    var shortIds = sum.shortlist_ids, otherIds = sum.other_family_ids;
    var note = '<p class="screening-note">A shortlist from a screening model that has not been compared with plant data, not a finding.</p>';
    var transverse = fam === 'transverse' || (!sum.strip_view.available && sum.along_view.available);
    var bar = [['shortlist', 'Shortlist'], ['where', transverse ? 'Along the strip' : 'Where'], ['checknext', 'Check next']];
    var asp = addonSplit(sum);
    if (asp.added.length) { bar.push(['sec-' + asp.added[0].group, 'What you added']); }
    else if (asp.start.length) { bar.push(['sec-' + asp.start[0].group, 'From the starting point']); }
    bar.push(['trust', 'Trust']);
    var hl = sum.headline.rest ? '<p class="hrest">' + esc(sum.headline.rest) + '</p>' : '';
    var h = '<div class="wrap result">' + resultBar(bar, run) + '<p class="printonly"><strong>' + esc(M.engine.app.name) + ' summary</strong> — ' + esc(sum.case_name) + '</p>';
    // SPEC28 5.2: the result is drawn part by part; a part that fails is a small card in its
    // place ("This part could not be drawn: …") and the rest is drawn as it is
    function part(title, fn) { var keep = h; try { fn(); } catch (err) { h = keep + partFailed(title, err); } }
    h += failedParts(sum) + m3dPairOpen(sum) + '<div class="firstscreen">';      // issue 97: a frame only with the 3D view on
    part('The headline', function () {
      h += '<section class="card headcard"><div class="headline"><div>' + shortHead(sum) + '<p class="printonly small">' + esc((sum.profile || {}).label || run.profile || '') + ' run.</p>' +
        moreAbout(hl + '<p>' + esc(sum.family.text) + '</p><p>' + esc(sum.status_words) + '</p>' + note + profileLine(sum, run) + addonIndex(sum)) + '</div></div></section>';
    });
    part('Check first', function () { h += firstChecks(sum); });
    h += '</div>';
    part('On the mill', function () { h += m3dCard(sum); });     // issue 97: only with the 3D view on
    part('What could not be assessed', function () {
      var missing = sum.not_assessable.filter(function (x) { return x.kind === 'not_assessable' || x.kind === 'failed'; });
      if (sum.roll_gap_failed && missing.length) {
        h += '<section class="card" id="not-assessed-top"><h2>What could not be assessed</h2><p class="howto">The roll-gap model could not compute the pass where the bands show. These parts are missing; the shortlist below rests on the rest.</p>' +
          '<ul>' + missing.map(function (x) { return '<li><strong>' + esc(x.what) + '</strong>: ' + esc(x.why) + '</li>'; }).join('') + '</ul></section>';
      }
    });
    part('The shortlist', function () {
      h += '<section class="card" id="shortlist"><h2>The shortlist</h2>' + changeBox(sum) + '<p class="howto">Each bar is one possible cause. Bars to the right fit what you entered; bars left of zero do not. Select one for the details.</p>' +
        shortlistBlock(sum, shortIds) +
        (otherIds.length ? '<details class="more"' + (S.otherOpen ? ' open' : '') + ' data-other="1"><summary>Causes of the other kind, and why they do not fit</summary>' + barsHtml(sum, otherIds, {old: S.baseSummary}) + '</details>' : '') +
        '</section>';
    });
    h += m3dPairClose(sum);
    // on a phone the trust panel follows the shortlist (it sits beside the headline on a wide screen)
    part('The trust level', function () { h += '<section class="card trust-phone noprint" aria-label="Trust level">' + trustBox(sum.trust, '') + '</section>'; });
    if (transverse) {
      part('Along the strip', function () {
        h += '<section class="card" id="where"><h2>Along the strip</h2><p class="howto">' + (sum.along_view.predicted_range ? 'Top: the mark spacing you measured. Bottom: where the best-fitting candidate puts its marks. It fits where yours fall in or near the shaded bands.' : 'How to read this: the top strip shows the mark spacing you measured, the bottom one the spacing of the best-fitting candidate with a spacing.') + '</p>' +
          (sum.along_view.available ? '<div class="fig">' + alongSvg(sum.along_view) + '</div>' + (sum.along_view.predicted_range ? '<p class="small slipcap">' + esc(sum.along_view.predicted_range.caption) + '</p>' : '') : '<p class="empty">No spacing measured yet: measure the mark spacing at two speeds to see this picture.</p>') + '</section>';
      });
    } else {
      part('Where across the width', function () {
        h += '<section class="card stripcard" id="where"><h2>Where across the width</h2>' + howTo('The strip seen from above. Solid bars: the bands you saw. Outlined boxes with a letter: where the model puts a candidate.', WHERE_POINTS, 'where', 'Where across the width') +
          shapemeterPrint(sum) + stripResult(sum) + loopPrint(sum) + '</section>';
      });
    }
    part('What changed before it started', function () { h += historyCard(sum.history_view); });
    part('What to check next', function () { h += '<section class="card" id="checknext"><h2>What to check next</h2><p class="howto">How to read this: measurements that would narrow the shortlist. Open one you have done, answer it, and update the result.</p><p class="small soft standstill">Check a roll, nozzle, wiper or coil by hand only with the mill stopped, locked out and secured.</p><div class="tblock" data-table="next_checks">' + nextChecks(sum) + '</div></section>'; });
    resetGloss();
    part('The add-on cards', function () { h += addonCards(sum); });
    part('The printed cards', function () { h += phase3aPrint(sum); });
    part('What if', function () { h += '<section class="card noprint"><h2>What if</h2>' + whatIfCard() + '</section>'; });
    part('Thinner or thicker', function () {
      if (sum.gauge_view.available && sum.gauge_view.passes.length < 2) {
        h += '<section class="card noprint"><h2>Thinner or thicker</h2><p class="empty">Only one pass is known. Add the other passes of the route in step 2 ("The route") to see how the result changes from thick to thin.</p></section>';
      } else if (sum.gauge_view.available) {
        // issue 88, family 5: the conclusion and where it comes from, then the chart; the
        // sentence with its numbers folded under it
        h += '<section class="card noprint" id="gauge-direction"><h2>Thinner or thicker</h2>' + (sum.gauge_view.direction_short ? '<p class="takeaway-line">' + esc(sum.gauge_view.direction_short) + '</p>' : '') + basisLine(sum.gauge_view) + '<p class="howto">One small chart per quantity, passes from thickest (left) to thinnest (right). Hatched passes are left out: not credible, or no roll-gap result.</p>' +
          ecGauge((sum.pass_view_charts || {}).gauge) + directionHtml(sum.gauge_view) + '</section>';
      }
    });
    part('Temperature', function () {
      if (sum.temperature_view.available) {
        h += '<section class="card noprint"><h2>Temperature</h2><p class="howto">How to read this: modelled strip temperature leaving each pass' + ((sum.temperature_view.limit_lines || []).length ? ', against its exit temperature limit' : '') + '.</p>' +
          basisLine(sum.temperature_view) + '<div class="fig" style="max-width:760px">' + ecTemperature((sum.pass_view_charts || {}).temperature) + '</div><p class="small">' + esc(sum.temperature_view.caveat) + '</p></section>';
      }
    });
    part('How far to trust this', function () {
      h += '<section class="card" id="trust"><h2>How far to trust this</h2><p class="howto">How to read this: what the tool noticed about this case, what it could not assess, and what it never does.</p>' +
        trustBox(sum.trust, 'trust-top') + '<div class="noprint"><h3>Notes on this case</h3>' + notesHtml(sum) + sprayBandsHtml(sum.spray_bands) +
        '<h3 class="noprint">Could not be assessed</h3><ul class="small noprint">' + (sum.not_assessable.length ? sum.not_assessable.map(function (x) { return '<li>' + esc(x.what) + ': ' + esc(x.why) + '</li>'; }).join('') : '<li>Everything was assessed.</li>') + '</ul>' +
        '</div><h3>Always true</h3><ul class="small">' + sum.limitations.map(function (x) { return '<li>' + esc(x) + '</li>'; }).join('') + '</ul></section>';
    });
    part('Take it with you', function () {
      h += '<section class="card noprint"><h2>Take it with you</h2><div class="takeaway"><button type="button" class="btn" data-report="' + run.id + '">Open the full engineering report</button>' +
        '<button type="button" class="btn" data-download="case.json">Download the case file</button><button type="button" class="btn" data-download="result.json">Download the result</button>' +
        '<button type="button" class="btn" data-print="' + run.id + '">Print a one-page summary</button><button type="button" class="btn" data-back-input="1">Change the answers</button>' + deleteButton(run) + '</div><div id="delslot"></div></section>';
    });
    h += '</div>';
    app.innerHTML = h;
    barFade();
    animateBars();
    chartStops();
    if (fitDrawings()) { renderResult(st); return; }
    ecMount(app);
  }

  // SPEC28 package 9 (T9): the shortlist sorted by score, standing or open questions, kept to
  // one standing, copied as text (06f_tables.js); the bars, their animation and the details stay
  function shortlistBlock(sum, shortIds) {
    var sl = shortlistState(sum, shortIds);
    TBL.shortlist = {draw: function () { var x = shortlistBlock(sum, shortIds); return x; }, after: function () { animateBars(); },
      copy: function (el) { shortlistCopy(sum, shortlistState(sum, shortIds), el); },
      say: function () { var s2 = shortlistState(sum, shortIds); return s2.ids.length + ' causes shown' + (s2.srt ? ', ' + SORT_WORDS[s2.srt] : '') + '.'; }};
    return '<div class="tblock" data-table="shortlist">' + shortlistTools(sum, sl) + (sl.ids.length ? barsHtml(sum, sl.ids, {old: S.baseSummary, reordered: sl.srt === 'open'}) : '<p class="small soft">No cause of the standing chosen.</p>') + '</div>';
  }

  function animateBars() {
    var fills = app.querySelectorAll('.fill[data-left]');
    var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    function go() { for (var i = 0; i < fills.length; i++) { fills[i].style.left = fills[i].getAttribute('data-left') + '%'; fills[i].style.width = fills[i].getAttribute('data-width') + '%'; } }
    if (reduce) { go(); } else { requestAnimationFrame(function () { requestAnimationFrame(go); }); }
  }

  // SPEC28 4.7: "Delete this run" under "Take it with you" (asked first, in the slot below it)
  function deleteButton(run) {
    return '<button type="button" class="btn" data-del-ask="' + run.id + '">Delete this run</button>';
  }
  // ------------------------------------------------------------------ previous runs drawer
  // SPEC28 5.3: a modal dialog (showModal) named by its heading: the page behind it cannot be
  // reached; Tab and Shift-Tab stay inside it; Escape and "Close" give the focus back to the
  // "Previous runs" button (closeDrawer, in 07_events.js). On a phone it fills the screen.
  // issue 88 (family 11): a run in one line of at most 18 words: which way in, when, and its result
  // in a few words (the cause that fits best, or the closest limit), or its state while it has none
  function runLine(r, when, words) {
    var lead = (r.leaders || []).map(function (x) { return x.name; });
    var way = r.way_in === 'setup' ? (r.kind === 'sensitivity' ? 'Set-up check, what moves it' : 'Set-up check') :
      r.fault_kind ? 'Cause of ' + (FAULT_SHORT[r.fault_kind] || 'a fault') : 'Cause of bands';     // issue 95 (rank 2)
    // a set-up run of an earlier version keeps its long sentence for the result page
    var said = r.way_in === 'setup' && r.headline && r.headline.split(' ').length <= 12 ? r.headline : '';
    var got = r.status !== 'done' ? words[r.status] || 'not known' :
      lead.length ? 'fits best: ' + lead[0].replace(/ \(.*\)$/, '') + (lead.length > 1 ? ' and ' + (lead.length - 1) + ' more' : '') :
      said ? said.charAt(0).toLowerCase() + said.slice(1) : r.way_in === 'setup' ? 'done' : 'no single best fit';
    return way + ' · ' + when + ' · ' + got;
  }
  // what the line has no room for, under the pointer (the result page says all of it)
  function runMore(r) {
    var p = (M.profiles[r.profile] || {}).label;
    return [p ? p + ' run' : '', isNum(r.exit_thickness_m) ? gauge(r.exit_thickness_m) : '', r.product ? productName(r.product) : '',
      r.trust ? 'trust ' + r.trust.toLowerCase() : ''].filter(function (x) { return x; }).join(' · ');
  }
  function renderDrawer() {
    var d = document.getElementById('drawer');
    if (!S.drawer) {
      if (d) { if (d.open && d.close) { d.close(); } d.remove(); }
      S.delAsk = null; S.delDone = null; return;
    }
    var opening = !d;
    if (!d) {
      d = document.createElement('dialog'); d.id = 'drawer'; d.className = 'drawer'; d.setAttribute('aria-labelledby', 'drawer-h');
      d.addEventListener('cancel', function (e) { e.preventDefault(); closeDrawer(); });     // Escape
      d.addEventListener('close', function () { if (S.drawer && this.isConnected) { closeDrawer(); } });   // closed by the browser itself
      d.addEventListener('keydown', drawerTab);
      document.body.appendChild(d);
    }
    // SPEC28 4.7: a redraw keeps the focus on the same control (or on the line after a delete)
    var act = document.activeElement, keep = null;
    if (act && d.contains(act)) {
      keep = act.id ? '#' + act.id : act.dataset.delAsk ? '[data-del-ask="' + act.dataset.delAsk + '"]' : act.dataset.openRun ? '[data-open-run="' + act.dataset.openRun + '"]' :
        act.dataset.delKeep ? '[data-del-keep]' : act.dataset.delYes ? '[data-del-yes]' : act.dataset.tc ? backSel(act) : act.dataset.tpick ? '[data-tpick="runs"][value="' + act.value + '"]' : null;
    }
    // SPEC28 package 9 (T8): search, filters by way in and status, two runs compared; the tree
    // of runs made from runs is kept among the runs shown (a run whose parent is not shown
    // stands at the top)
    var rs, kids, roots;
    function prep() {
      rs = runsState(); kids = {}; roots = [];
      var ids = {}; rs.list.forEach(function (r) { ids[r.id] = 1; });
      rs.list.forEach(function (r) { if (r.base_run_id && ids[r.base_run_id]) { (kids[r.base_run_id] = kids[r.base_run_id] || []).push(r); } else { roots.push(r); } });
    }
    prep();
    var stW = {queued: 'waiting', running: 'running', done: 'done', failed: 'failed', cancelled: 'cancelled', interrupted: 'interrupted'};
    function item(r) {
      var when = whenWords(r.created);
      // SPEC28 4.7: a run that has finished (done, failed, cancelled, interrupted) has a delete
      // button beside it; a run that waits or runs has none
      var going = r.status === 'queued' || r.status === 'running';
      var pick = rs.cmp && rs.st.comparing && rs.pickable(r), on = rs.st.picked.indexOf(r.id) >= 0;
      return '<div class="runrow' + (pick ? ' picking' : '') + '">' + (pick ? '<label class="rpick"><input type="checkbox" data-tpick="runs" value="' + r.id + '"' + (on ? ' checked' : '') + (!on && rs.st.picked.length >= 2 ? ' disabled' : '') + '><span class="sr">Compare the run ' + esc(r.name) + '</span></label>' : '') + '<button type="button" class="runitem" data-open-run="' + r.id + '" title="' + esc(runMore(r)) + '"><strong>' + esc(r.name) + (r.name_change ? ' (' + esc(r.name_change) + ')' : '') + '</strong><br><span class="small">' + esc(runLine(r, when, stW)) +
        drawerChange(r) + (r.base_deleted ? '<br>Made from a deleted run' : '') + '</span></button>' +
        (going ? '' : '<button type="button" class="btn rundel" data-del-ask="' + r.id + '" aria-label="Delete the run ' + esc(r.name) + '">Delete</button>') + '</div>' + delAskHtml(r.id);
    }
    // what the run is beside the one it comes from, in its own words (the second step of a
    // set-up check is named by kindW above)
    function drawerChange(r) {
      var k = changeKind(r), ch = esc((r.changes || []).join(', '));
      return k === 'rerun' ? '<br>The same inputs, run again' : k === 'update' ? '<br>Updated: ' + ch : k === 'what_if' ? '<br>What-if: ' + ch : '';
    }
    function tree(list) {
      return '<ul class="runs">' + list.map(function (r) { return '<li>' + item(r) + (kids[r.id] ? tree(kids[r.id]) : '') + '</li>'; }).join('') + '</ul>';
    }
    // SPEC28 4.2: a list that could not be read is never shown as "No runs yet"; 4.7 (O10): the
    // newest 100 runs, with the total
    var more = isNum(S.runsTotal) && S.runsTotal > S.runs.length;
    // SPEC28 7.8: in the installed program, two small buttons open its runs and log folders
    var folders = M.desktop ? '<p class="folders"><button type="button" class="btn small" data-open-folder="runs">Open the runs folder</button><button type="button" class="btn small" data-open-folder="logs">Open the log folder</button></p>' : '';
    d.innerHTML = '<div class="numrow" style="justify-content:space-between"><h2 id="drawer-h">Previous runs</h2><button type="button" class="btn" data-drawer="0">Close</button></div>' + folders +
      (S.delDone ? '<p class="deldone" id="deldone" role="status" tabindex="-1">' + esc(S.delDone) + '</p>' : '') +
      (S.runsBad ? '<div class="runsbad" role="alert"><p>The run list could not be read.</p><button type="button" class="btn" data-runs-retry="1">Try again</button></div>' :
        (more ? '<p class="small soft runcount">' + S.runs.length + ' of ' + S.runsTotal + ' runs shown; the others are in the runs folder.</p>' : '') +
        (S.runs.length ? runsBlock() : '<p class="empty">No runs yet. Answer the three steps and press "Run the screening".</p>'));
    function runsBody() {
      return runsBodyTop(rs) + (rs.list.length ? tree(roots) : '<p class="empty">No run matches.</p>');
    }
    function runsBlock() { return '<div class="tblock" data-table="runs">' + runsTools(rs) + '<div data-tbody="runs">' + runsBody() + '</div></div>'; }
    TBL.runs = {draw: function () { prep(); return runsBlock(); }, body: function () { prep(); return runsBody(); },
      act: function (a, v, el) {
        var st = rs.st;
        if (a === 'way') { st.filter.way = v || null; } else if (a === 'rstatus') { st.filter.status = v || null; }
        else if (a === 'comparing') { st.comparing = !st.comparing; st.picked = []; announce(st.comparing ? 'Select two runs that look for a cause.' : 'Comparing closed.'); }
        else if (a === 'compare') { runsCompare(runsState(), el); return true; }
        else if (a === 'clear') { st.filter = {}; st.q = ''; }
        else { return false; }
        var sel = a === 'clear' ? '#ts-runs, .ttools > summary' : backSel(el);
        renderDrawer();
        var f = document.querySelector('#drawer ' + sel.split(', ').join(', #drawer ')); if (f) { f.focus({preventScroll: true}); }
        return true;
      },
      say: function () { var r2 = runsState(); return r2.list.length + ' of ' + S.runs.length + ' runs shown.'; }};
    if (opening) {
      if (d.showModal) { d.showModal(); } else { d.setAttribute('open', ''); d.setAttribute('role', 'dialog'); d.setAttribute('aria-modal', 'true'); }
      // the first run (or, with none, the first button) takes the focus
      var first = d.querySelector('[data-open-run]') || d.querySelector('button');
      if (first) { first.focus({preventScroll: true}); }
      return;
    }
    var back = keep && d.querySelector(keep); if (back) { back.focus({preventScroll: true}); }
    // the focus never falls out of the dialog when a redraw removed the control it was on
    else if (keep && !d.contains(document.activeElement)) { var c0 = d.querySelector('[data-open-run]') || d.querySelector('button'); if (c0) { c0.focus({preventScroll: true}); } }
  }
  // Tab and Shift-Tab go round inside the dialog (the browser would leave it after the last)
  function drawerTab(e) {
    if (e.key !== 'Tab') { return; }
    var d = document.getElementById('drawer');
    // SPEC28 package 9: the search box, the run checkboxes and the tools fold are stops too
    var all = Array.prototype.slice.call(d.querySelectorAll('button:not([disabled]),a[href],input:not([disabled]),summary,[tabindex="0"]')).filter(function (x) { return x.getClientRects().length; });
    if (!all.length) { return; }
    var a = document.activeElement, i = all.indexOf(a);
    if (e.shiftKey && (i <= 0)) { all[all.length - 1].focus(); e.preventDefault(); }
    else if (!e.shiftKey && (i < 0 || i === all.length - 1)) { all[0].focus(); e.preventDefault(); }
  }
  // interface review A10: the time a run was started in local time ("today 08:05")
  function whenWords(iso) {
    var d = iso ? new Date(iso) : null;
    if (!d || isNaN(d.getTime())) { return ''; }
    function two(n) { return (n < 10 ? '0' : '') + n; }
    var hm = two(d.getHours()) + ':' + two(d.getMinutes()), now = new Date();
    var day = function (x) { return new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime(); };
    var diff = Math.round((day(now) - day(d)) / 86400000);
    if (diff === 0) { return 'today ' + hm; }
    if (diff === 1) { return 'yesterday ' + hm; }
    var mon = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][d.getMonth()];
    return d.getDate() + ' ' + mon + (d.getFullYear() !== now.getFullYear() ? ' ' + d.getFullYear() : '') + ' ' + hm;
  }
  function productName(id) {
    var n = id; M.products.forEach(function (g) { g.products.forEach(function (p) { if (p.id === id) { n = p.name; } }); }); return n;
  }
