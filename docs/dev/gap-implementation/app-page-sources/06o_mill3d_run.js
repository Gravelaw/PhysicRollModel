  // ------------------------------------------------------------------ the 3D view: the mill running while a run computes (issue 97)
  // With the switch on, the waiting view shows the steps of the run beside today's words (its names,
  // and which one the engine says it is in: st.stage) and, below them, the mill with the strip
  // running and the parts of that step lit (band_plain.MILL_STAGES). Nothing is guessed: no pass, no
  // share done, no value. The picture comes only when a run takes long enough to look at it, so that a
  // short run does not flash. With the switch off nothing of this is drawn.
  var M3DW_AFTER_S = 2.5, M3DW_SHORT_S = 4.5;
  V3.wait = null;                              // {st: the last answer about the run shown, id, answers: its answers, asked}
  function m3dwOn(st) { return !!(V3.on && M.mill_places && st && st.stage && st.stage.list.length); }
  function m3dwClass(st) { return m3dwOn(st) ? ' m3dw' : ''; }
  function m3dwOpen(st) { return m3dwOn(st) ? '<div class="m3dw-cols"><div class="m3dw-main">' : ''; }
  function m3dwClose(st) {
    if (!m3dwOn(st)) { return ''; }
    return '</div><div class="m3dw-side"><h3 id="m3dw-h">' + esc(m3dWords().steps) + '</h3><ol class="m3dw-steps" aria-labelledby="m3dw-h">' + st.stage.list.map(function (s) {
      return '<li data-stage="' + esc(s.id) + '"><span class="m3dw-dot" aria-hidden="true"></span><span>' + esc(s.name) + '<span class="sr" data-said></span></span></li>';
    }).join('') + '</ol><div class="m3dw-at"></div></div></div>';
  }
  function m3dwStage(st) { return st.stage.index === null ? null : st.stage.list[st.stage.index]; }
  function m3dwPlaces(s) { var x = s && M.mill_places.stages[s.id]; return x ? x.places.filter(function (p) { return p !== M.mill_places.off.id; }) : []; }
  // the wait before the picture: 2.5 s; a run whose like took less than 4.5 s is let finish first
  function m3dwDue(st) {
    var full = st.estimate && isNum(st.estimate.full_s) ? st.estimate.full_s : null, el_ = isNum(st.run.elapsed_s) ? st.run.elapsed_s : 0;
    return st.run.status === 'running' && el_ >= (full !== null && full < M3DW_SHORT_S ? full + 2 : M3DW_AFTER_S);
  }
  // each answer about the run: the step it is in, and the picture once it is worth it
  function m3dwTick(st) {
    var id = st.run.id, w = V3.wait;
    if (!w || w.id !== id) { w = V3.wait = {id: id, asked: false, answers: null, said: null}; }
    w.st = st;
    var box = app.querySelector('.m3dw-steps');
    if (!m3dwOn(st) || !box) { return; }
    var now = st.stage.index;
    box.querySelectorAll('li').forEach(function (li, i) {
      var k = now === null || i > now ? '' : i === now ? 'now' : 'done';
      if ((li.getAttribute('data-k') || '') === k) { return; }
      li.setAttribute('data-k', k);
      if (k === 'now') { li.setAttribute('aria-current', 'step'); } else { li.removeAttribute('aria-current'); }
      li.querySelector('[data-said]').textContent = k === 'done' ? ' (done)' : k === 'now' ? ' (now)' : '';
    });
    if (now !== null && w.said !== now) {
      if (w.said !== null) { announce('Step ' + (now + 1) + ' of ' + st.stage.list.length + ': ' + st.stage.list[now].name + '.'); }
      w.said = now;
    }
    if (app.querySelector('.m3dw-at .m3d')) { m3dwShow(); return; }
    if (!m3dwDue(st) || w.asked) { return; }
    // drawn from the answers of this run, not from those of the form or of the last result
    w.asked = true;
    api('GET', '/api/runs/' + id + '/answers.json').then(function (r) {
      w.asked = false;
      if (r.status === 0) { return; }            // not reached: asked again with the next answer
      if (r.status === 200) { w.answers = r.data.answers; }
      var at = app.querySelector('.m3dw-at');
      if (!at || at.firstChild || V3.wait !== w || !m3dwOn(w.st) || !m3dwStage(w.st)) { return; }
      at.innerHTML = '<div class="m3d" data-m3d="run" data-m3d-state="loading" role="group" aria-label="The mill in 3D while the run computes">' + m3dStage(true) +
        '<p class="m3dw-line"></p><p class="small soft m3dw-note"></p>' + m3dHonest(m3dWords().motion) + '</div>';
      m3dwWords(); m3dMount();
    }).catch(pageFailed);
  }
  function m3dwWords() {
    var s = m3dwStage(V3.wait.st), line = app.querySelector('.m3dw-line'), note = app.querySelector('.m3dw-note'), w = m3dWords();
    if (!s || !line) { return; }
    var names = m3dwPlaces(s).map(function (p) { var l = m3dPlace(p).label; return l.charAt(0).toLowerCase() + l.slice(1); }).join(', ');
    var a = M.mill_places.stages[s.id].line, b = w.no_result + ' ' + (names ? w.stage_lit.replace('{places}', names) : w.stage_unlit);
    if (line.textContent !== a) { line.textContent = a; }
    if (note.textContent !== b) { note.textContent = b; }
  }
  // what the model shows: the parts of the step, nothing else
  function m3dwData() {
    var s = m3dwStage(V3.wait.st), at = m3dwPlaces(s);
    return {place: at[0], also: at.slice(1), data: {'data-m3dw-stage': s ? s.id : '', 'data-m3dw-places': at.join(' ')}};
  }
  function m3dwShow() {
    m3dwWords();
    var s = m3dwStage(V3.wait.st);
    if (!s || !V3.slot || V3.mode !== 'run' || !app.contains(V3.slot) || V3.slot.getAttribute('data-m3dw-stage') === s.id) { return; }
    m3dShow(V3.slot, m3dwData()); m3dColours(); m3dDraw();
  }
  // the switch turned on or off while a run is waited for
  function m3dwRedraw() { if (V3.wait && document.getElementById('elapsed')) { renderRunning(V3.wait.st); } }
