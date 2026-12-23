  // ------------------------------------------------------------------ pictograms (one per cause)
  // Simple labelled sketches of the mechanism in each cause's description; no added physics.
  var STRK = ' fill="none" stroke="var(--ink)" stroke-width="2"';
  function T(x, y, s, a) { return '<text class="lbl" x="' + x + '" y="' + y + '" font-size="9"' + (a ? ' text-anchor="' + a + '"' : '') + '>' + s + '</text>'; }
  function strip(y) { return '<rect x="6" y="' + y + '" width="108" height="14" fill="var(--strip)" stroke="var(--strip-edge)"/>'; }
  // a top view of the strip runs up the page, as in the strip drawing: this arrow stands beside it
  var UP = '<path d="M64 60V8m-4 6l4-6 4 6" fill="none" stroke="var(--ink)" stroke-width="1.5"/>' + T(70, 30, 'rolling') + T(70, 41, 'direction');
  function roll(cx, cy, r) { return '<circle cx="' + cx + '" cy="' + cy + '" r="' + r + '" fill="var(--panel)" stroke="var(--ink)" stroke-width="2"/>'; }
  var PICTOS = {
    nozzle: '<rect x="8" y="6" width="104" height="6" fill="var(--soft)"/>' +
      [20, 46, 72, 98].map(function (x, i) {
        return i === 2 ? '<circle cx="' + x + '" cy="16" r="5" fill="var(--ink)"/><path d="M' + (x - 3) + ' 13l6 6m0-6l-6 6" stroke="var(--card)" stroke-width="1.5"/>'
          : '<circle cx="' + x + '" cy="16" r="5" fill="var(--card)" stroke="var(--ink)"/><path d="M' + x + ' 21l-10 22h20z" fill="var(--blue)" opacity=".3"/>';
      }).join('') + '<rect x="6" y="44" width="108" height="16" rx="3" fill="var(--panel)" stroke="var(--ink)"/>' +
      '<path d="M60 44q12-9 24 0" fill="var(--orange)" stroke="var(--orange)"/>' + strip(62) + T(72, 36, 'blocked', 'middle') + T(110, 75, 'loose band', 'end'),
    zone_valve: '<rect x="8" y="6" width="104" height="6" fill="var(--soft)"/><path d="M62 4l12 10v-10l-12 10z" fill="var(--ink)"/>' +
      '<rect x="6" y="40" width="108" height="16" rx="3" fill="var(--panel)" stroke="var(--ink)"/><path d="M56 40q12-8 24 0" fill="var(--orange)" stroke="var(--orange)"/>' +
      '<circle cx="24" cy="26" r="9"' + STRK + '/><path d="M24 26v-6m0 6h5"' + STRK + '/>' + strip(60) + T(80, 28, 'valve off') + T(110, 74, 'comes and goes', 'end'),
    roll_band: '<ellipse cx="60" cy="30" rx="50" ry="16" fill="var(--panel)" stroke="var(--ink)" stroke-width="2"/>' +
      '<rect x="64" y="14" width="10" height="32" fill="url(#hatch)" stroke="var(--ink)"/>' + strip(54) + '<rect x="64" y="54" width="10" height="14" fill="var(--ink)" opacity=".5"/>' +
      T(78, 12, 'worn band') + T(110, 78, 'same place', 'end'),
    grinder: '<ellipse cx="54" cy="30" rx="46" ry="16" fill="var(--panel)" stroke="var(--ink)" stroke-width="2"/>' +
      [20, 30, 40, 50, 60, 70, 80].map(function (x) { return '<path d="M' + x + ' 16l8 28" stroke="var(--soft)"/>'; }).join('') +
      '<circle cx="106" cy="28" r="10"' + STRK + '/>' + strip(56) + T(106, 50, 'grinder', 'middle') + T(8, 78, 'fine spiral lines'),
    coil_ridge: '<circle cx="44" cy="38" r="30"' + STRK + '/><circle cx="44" cy="38" r="20"' + STRK + '/><circle cx="44" cy="38" r="9"' + STRK + '/>' +
      '<path d="M44 8q6-5 0-10M44 18q6-5 0-10" stroke="var(--orange)" stroke-width="3" fill="none"/>' + T(80, 20, 'ridge builds') + T(80, 32, 'up wrap on') + T(80, 44, 'wrap'),
    troughs: roll(14, 40, 10) + roll(106, 40, 10) + '<path d="M14 30h92M14 50h92" stroke="var(--strip-edge)"/>' +
      '<path d="M24 36q10 4 20 0t20 0t20 0t18 0M24 44q10 4 20 0t20 0t20 0t18 0" fill="none" stroke="var(--ink)"/>' + T(60, 70, 'troughs in the free span', 'middle'),
    profile: '<path d="M8 50q10-14 20 0t20 0h40q10 14 20 0t4 0" fill="none" stroke="var(--ink)" stroke-width="2"/>' +
      '<rect x="8" y="56" width="104" height="10" fill="var(--strip)" stroke="var(--strip-edge)"/>' + T(60, 24, 'edge waves', 'middle') + T(60, 78, 'across the width', 'middle'),
    oil_film: roll(60, 20, 16) + '<path d="M10 40h100" stroke="var(--strip-edge)" stroke-width="6"/>' +
      '<path d="M44 37q8-5 16 0" stroke="var(--blue)" stroke-width="3" fill="none"/>' +
      '<rect x="70" y="44" width="12" height="20" fill="var(--soft)" opacity=".45"/>' + strip(60) + T(8, 56, 'thin film') + T(110, 78, 'milky streak', 'end'),
    drips: '<rect x="20" y="6" width="80" height="8" fill="var(--soft)"/>' +
      [40, 62, 84].map(function (x) { return '<path d="M' + x + ' 18q-5 9 0 12q5-3 0-12z" fill="var(--blue)"/>'; }).join('') +
      strip(48) + '<ellipse cx="62" cy="55" rx="10" ry="4" fill="var(--soft)" opacity=".6"/>' + T(60, 76, 'stain after annealing', 'middle'),
    tension_lines: '<rect x="8" y="4" width="48" height="58" fill="var(--strip)" stroke="var(--strip-edge)"/>' +
      [14, 20, 26, 32, 38, 44, 50].map(function (x) { return '<path d="M' + x + ' 4v58" stroke="var(--ink)" stroke-width=".8"/>'; }).join('') +
      UP + T(8, 74, 'low tension: fine lines'),
    chatter: roll(40, 18, 12) + roll(40, 52, 12) + '<path d="M58 14q4 4 0 8M64 10q6 8 0 16M58 48q4 4 0 8M64 44q6 8 0 16" fill="none" stroke="var(--orange)" stroke-width="2"/>' +
      '<path d="M4 35h112" stroke="var(--strip-edge)" stroke-width="5"/>' + [76, 86, 96, 106].map(function (x) { return '<path d="M' + x + ' 31v8" stroke="var(--ink)" stroke-width="2"/>'; }).join('') +
      T(72, 76, 'gap opens and closes'),
    stack_resonance: roll(30, 12, 9) + roll(30, 30, 6) + roll(30, 44, 6) + roll(30, 62, 9) +
      '<path d="M44 26v-6m0 0l-3 4m3-4l3 4M44 40v-6m0 0l-3 4m3-4l3 4" stroke="var(--orange)" stroke-width="2" fill="none"/>' +
      '<path d="M52 37h64" stroke="var(--strip-edge)" stroke-width="4"/>' + T(58, 20, 'work rolls move') + T(58, 30, 'together (600-1200 Hz)'),
    work_roll_mark: roll(30, 26, 18) + '<circle cx="30" cy="44" r="3" fill="var(--orange)"/>' + '<path d="M4 50h112" stroke="var(--strip-edge)" stroke-width="5"/>' +
      [30, 72, 114].map(function (x) { return '<path d="M' + x + ' 46v8" stroke="var(--ink)" stroke-width="2.5"/>'; }).join('') +
      '<path d="M30 62h42m-4-3l4 3-4 3" stroke="var(--ink)" fill="none"/>' + T(34, 76, 'once per work-roll turn'),
    backup_roll_mark: roll(32, 20, 17) + roll(32, 45, 8) + '<circle cx="32" cy="3" r="3" fill="var(--orange)"/>' +
      '<path d="M4 56h112" stroke="var(--strip-edge)" stroke-width="5"/>' + [40, 100].map(function (x) { return '<path d="M' + x + ' 52v8" stroke="var(--ink)" stroke-width="2.5"/>'; }).join('') +
      T(56, 22, 'mark on backup roll') + T(60, 74, 'once per backup-roll turn', 'middle'),
    bearing_gear: '<circle cx="34" cy="36" r="20"' + STRK + '/>' +
      [0, 30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330].map(function (a) {
        var r = a * Math.PI / 180; return '<path d="M' + (34 + 20 * Math.cos(r)).toFixed(1) + ' ' + (36 + 20 * Math.sin(r)).toFixed(1) + 'L' + (34 + 26 * Math.cos(r)).toFixed(1) + ' ' + (36 + 26 * Math.sin(r)).toFixed(1) + '" stroke="var(--ink)" stroke-width="3"/>';
      }).join('') + '<circle cx="34" cy="36" r="6" fill="var(--ink)"/>' + T(66, 30, 'fixed multiple') + T(66, 42, 'of roll turns'),
    drive_twist: '<rect x="6" y="28" width="24" height="20" fill="var(--panel)" stroke="var(--ink)" stroke-width="2"/>' + roll(102, 38, 12) +
      '<path d="M30 38h60" stroke="var(--ink)" stroke-width="4"/><path d="M50 26q8 12 0 24M62 26q8 12 0 24" fill="none" stroke="var(--orange)" stroke-width="2"/>' +
      T(18, 22, 'motor', 'middle') + T(60, 66, 'shaft twists 5-30 Hz', 'middle'),
    coil_mark: '<circle cx="34" cy="38" r="28"' + STRK + '/><circle cx="34" cy="38" r="8"' + STRK + '/><path d="M34 10v8" stroke="var(--orange)" stroke-width="4"/>' +
      '<path d="M62 38h54" stroke="var(--strip-edge)" stroke-width="5"/>' + [70, 110].map(function (x) { return '<path d="M' + x + ' 34v8" stroke="var(--ink)" stroke-width="2.5"/>'; }).join('') +
      T(90, 26, 'once per coil turn', 'middle'),
    yield_bend: roll(60, 46, 16) + '<path d="M6 22q40 0 54 8q14 8 54-8" fill="none" stroke="var(--strip-edge)" stroke-width="6"/>' +
      '<path d="M44 20l3 8M52 22l3 8M66 22l3 8" stroke="var(--ink)"/>' + T(60, 76, 'yields unevenly when bent', 'middle'),
    herringbone: '<rect x="8" y="4" width="48" height="58" fill="var(--strip)" stroke="var(--strip-edge)"/>' +
      [18, 31, 44, 57].map(function (y) { return '<path d="M12 ' + y + 'l20-9 20 9" fill="none" stroke="var(--ink)" stroke-width="2"/>'; }).join('') +
      UP + T(8, 74, 'V-shaped marks'),
    skid: roll(40, 24, 16) + '<path d="M4 44h112" stroke="var(--strip-edge)" stroke-width="6"/>' +
      '<path d="M60 24h22m-5-4l5 4-5 4M60 52h12m-4-3l4 3-4 3" stroke="var(--orange)" stroke-width="2" fill="none"/>' +
      '<path d="M84 40l6 8M92 40l3 8" stroke="var(--ink)"/>' + T(86, 22, 'roll slides') + T(60, 74, 'skid marks', 'middle')
  };
  function picto(key, big) {
    return '<svg viewBox="0 0 120 80" class="' + (big ? 'big' : 'mini') + '" role="img" aria-label="' + esc(big ? 'Sketch of this cause' : '') + '"' +
      (big ? '' : ' aria-hidden="true"') + '><defs><pattern id="hatch-' + key + '" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">' +
      '<rect width="2" height="5" fill="var(--soft)"/></pattern></defs>' + (PICTOS[key] || '').replace(/url\(#hatch\)/g, 'url(#hatch-' + key + ')') +
      '</svg>';
  }

  // ------------------------------------------------------------------ along the strip
  function alongSvg(av, names) {
    var L = av.strip_length_m || 1, w = drawW(), sx = (w - 40) / L, H = 150;
    var rg = av.predicted_range;            // issue 100: a range instead of one spacing
    function X(m) { return 20 + m * sx; }
    var s = '<svg viewBox="0 0 ' + w + ' ' + H + '" role="group" aria-label="Marks along a length of strip: what you measured against the spacing of the best-fitting candidate' + (rg ? '. ' + esc(rg.text_alternative) : '') + '">';
    s += '<rect class="strip" x="20" y="20" width="' + (w - 40) + '" height="44"/><rect class="strip" x="20" y="82" width="' + (w - 40) + '" height="44"/>';
    s += '<text x="20" y="14" font-size="13" font-weight="700">What you measured' + (isNum(av.observed_pitch_m) ? ': spacing ' + sig(av.observed_pitch_m * 1000, 3) + ' mm' +
      (isNum(av.observed_at_exit_speed_m_s) ? ' at ' + mpm(av.observed_at_exit_speed_m_s) : '') : ': no spacing entered') + '</text>';
    if (isNum(av.observed_pitch_m) && av.observed_pitch_m > 0) {
      for (var x = 0; x <= L + 1e-9 && x / av.observed_pitch_m < 400; x += av.observed_pitch_m) {
        s += '<line x1="' + X(x) + '" x2="' + X(x) + '" y1="22" y2="62" stroke="var(--ink)" stroke-width="2.5"/>';
      }
    }
    var nm = av.hypothesis_name || 'no candidate with a spacing';
    s += '<text x="20" y="77" font-size="13" font-weight="700">' + esc(nm) + (isNum(av.predicted_pitch_m) ? ': spacing ' + sig(av.predicted_pitch_m * 1000, 3) + ' mm (model)' : rg ? ': spacing ' + esc(rg.range_words) + ' (model)' : '') + '</text>';
    if (rg) {
      s += '<line x1="' + X(0) + '" x2="' + X(0) + '" y1="84" y2="124" stroke="var(--orange)" stroke-width="2.5" stroke-dasharray="5 3"/>';
      rg.bands_m.forEach(function (b) {
        s += '<rect class="sliprange" x="' + X(b[0]) + '" y="84" width="' + (X(Math.min(b[1], L)) - X(b[0])) + '" height="40" fill="var(--orange)" fill-opacity=".3" stroke="var(--orange)" stroke-width="1.5"/>';
      });
    }
    if (isNum(av.predicted_pitch_m) && av.predicted_pitch_m > 0) {
      for (var y = 0; y <= L + 1e-9 && y / av.predicted_pitch_m < 400; y += av.predicted_pitch_m) {
        s += '<line x1="' + X(y) + '" x2="' + X(y) + '" y1="84" y2="124" stroke="var(--orange)" stroke-width="2.5" stroke-dasharray="5 3"/>';
      }
    }
    var step = L <= 1 ? 0.1 : L <= 5 ? 0.5 : 1;
    for (var t = 0; t <= L + 1e-9; t += step) {
      s += '<line class="tick" x1="' + X(t) + '" x2="' + X(t) + '" y1="128" y2="134"/><text x="' + X(t) + '" y="146" font-size="12" text-anchor="middle" class="softtext">' + sig(t, 3) + ' m</text>';
    }
    return s + '</svg>';
  }

  // a gauge for an axis label: always µm, so that one axis never mixes mm and µm
  function um(m) { return isNum(m) ? sig(m * 1e6, 3) : '–'; }

