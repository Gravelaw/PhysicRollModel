"""Strip break indicators per checked pass (issue 95 rank 5, packages B1 and B2; the item "break
indicators per pass" of issue 24): ``setup_check.break_indicators``.

Rules of thumb set beside numbers the engine already has; no break rate, no forecast, no limit.
The block stands apart from ``setup_check.passes[].rows`` and is formed after everything that
reads those rows, so nothing here can enter a tally (``status_counts``), a headline or "closest
limit" line (``weakest``), a flag, the sensitivity run or the recipe.

Per pass:

- **entry and exit tension as a share of the strip's strength**, placed in the bands of one
  published rule for steel and stainless on cluster mills [PG-SENDZ EX]: 20 % of the yield point
  is usual, 30 % "if conditions allow", 50 % "extreme ... the risk of strip breakage is high".
  The source prints the three points; reading them as bands, with 30 to 50 % called "high", is
  this tool's. Beside it, one foil plant's tensions, 0.2 to 0.4 of the tensile strength (worked
  out in phase4-literature.md 1.3 from PK-S16's settings and the standards' minima).
- **the edge**: the exit tension plus the deviation at the tighter strip edge that the row
  "Strip-edge tension" holds, over the same strength as the exit tension.
- **the worst of the speed ramp**: the set tension plus the tension error of
  ``along_coil.passes.<label>.reels`` that raises it most, over the strength of that side.
- **chatter**: a pointer to the existing row, no number.
- **the reduction since the edge was last trimmed**, only when that thickness is entered: a fact.

Which strength (uniaxial, as the rule is on the yield point; never 2/sqrt(3) of it). The strip
carries the entry tension before the roll gap and the exit tension after it. With a hardening law
that sets the flow stress (``hardening.use_computed_flow_stress``) the law's own values before
and after the pass are used (``process.flow_stress.passes[].entry_flow_stress_pa`` and
``exit_flow_stress_pa``, without the rate-temperature factor, which belongs to the roll gap).
Otherwise the engine has one value per pass, its mean flow stress: both tensions are compared
with it, and the row says which way that errs.

``setup_check.stock`` (optional; kept in the validated case only when a value is entered)::

    {"flatness_i_units": <0..10000>, "crown_fraction": <0..0.5>, "trim_per_side_m": <0..1>,
     "trim_thickness_m": <(0..0.1]>, "provenance": "<text>"}

shown against the stock requirements two foil producers print [PG-LIY15 EX; PG-WANG20 EX]. The
stock's thickness tolerance is ``setup_check.disturbances.stock_thickness_fraction``, already
asked for the gauge budget; only an entered value is shown, never the typical size.
"""
from . import band_process as bproc

STATUS = 'RULES_OF_THUMB_NOT_A_BREAK_FORECAST'
TITLE = 'Strip break indicators'
STATEMENT = 'Rules of thumb, not a break forecast: no limit, and not counted in the marks above.'
TIE_REL = 1e-9            # a value at the end of a band is in it (as setup_check.TIE_REL)
# (id, upper end of the band as a share of the strength, words)
BANDS = (('usual', 0.20, 'usual practice'),
         ('when_conditions_allow', 0.30, 'used when conditions allow'),
         ('high', 0.50, 'high'),
         ('extreme', None, 'extreme'))
BAND_IDS = tuple(b[0] for b in BANDS)
BAND_WORDS = {b[0]: b[2] for b in BANDS}
BAND_RANGES = {'usual': 'up to 20 %', 'when_conditions_allow': '20 to 30 %',
               'high': '30 to 50 %', 'extreme': 'above 50 %'}
EXTREME_WORDS = 'the published rule calls the break risk high'
FOIL_PLANT_SHARE = (0.2, 0.4)      # of the tensile strength [phase4-literature.md 1.3, derived]
ROW_IDS = ('entry_tension_share', 'exit_tension_share', 'edge_tension_share',
           'ramp_tension_share', 'chatter', 'trim_reduction')
ROW_NAMES = {'entry_tension_share': 'Entry tension, share of the strip\'s strength',
             'exit_tension_share': 'Exit tension, share of the strip\'s strength',
             'edge_tension_share': 'Tension at the strip edge, share of the strength',
             'ramp_tension_share': 'Highest tension in a speed change, share of the strength',
             'chatter': 'Chatter', 'trim_reduction': 'Reduction since the edge was trimmed'}
ROW_STATUSES = ('IN_A_PUBLISHED_BAND', 'NOT_ASSESSED', 'SEE_THE_ROW', 'STATED_FACT')
STRENGTH_BASES = ('FLOW_STRESS_BEFORE_THE_PASS', 'FLOW_STRESS_AFTER_THE_PASS',
                  'MEAN_FLOW_STRESS_OF_THE_PASS')

STOCK_KEYS = ('flatness_i_units', 'crown_fraction', 'trim_per_side_m', 'trim_thickness_m')
_STOCK_RANGE = {'flatness_i_units': (0.0, True, 1.0e4, 'a flatness from 0 to 10000 I-units'),
                'crown_fraction': (0.0, True, 0.5, 'a share of the thickness from 0 to 0.5'),
                'trim_per_side_m': (0.0, True, 1.0, 'a width from 0 to 1 m'),
                'trim_thickness_m': (0.0, False, 0.1, 'a thickness above 0, up to 0.1 m')}
# the producers' printed requirements [PG-LIY15 EX; PG-WANG20 EX]
STOCK_THICKNESS = 0.03
STOCK_THICKNESS_STRICT = 0.02
STOCK_FLATNESS_I = 15.0
STOCK_CROWN = 0.01
STOCK_STATUSES = ('WITHIN_THE_PRINTED_FIGURE', 'MORE_THAN_THE_PRINTED_FIGURE', 'STATED_FACT',
                  'NOT_ENTERED')
STOCK_NAMES = {'stock_thickness': 'Stock gauge variation', 'stock_flatness': 'Stock flatness',
               'stock_crown': 'Stock crown or wedge', 'edge_trim': 'Edge trim'}
NO_TRIM_THRESHOLD = 'no threshold is published'

RULE_SOURCES = ({'id': 'PG-SENDZ', 'use': 'the tension rule and its three figures (20, 30 and '
                 '50 % of the yield point); a manual for cluster mills on steel and stainless'},
                {'id': 'PK-S16', 'use': 'one foil plant\'s tensions on 1145 foil'},
                {'id': 'BF-S31', 'use': 'the lowest strength of hard foil those tensions are '
                 'set against'},
                {'id': 'BF-S2', 'use': 'the highest of the standards\' minimum strengths those '
                 'tensions are set against'})
STOCK_SOURCES = ({'id': 'PG-LIY15', 'use': 'a foil producer\'s printed stock requirements'},
                 {'id': 'PG-WANG20', 'use': 'a second statement of the stock requirements'})
RULE_NOTE = ('a rule from steel cluster mills; beside it one foil plant\'s settings, 0.2 to 0.4 '
             'of the tensile strength')
STOCK_NOTE = 'two producers\' statements, not a standard'
BASIS = (
    'Share = tension over the strip\'s strength (uniaxial flow stress). Entry tension: the flow '
    'stress before the pass; exit, edge and rewind tension: the flow stress after it; both only '
    'where a hardening law sets the flow stress. Without one, the mean flow stress of the pass '
    'stands for both.',
    'Bands: the source prints 20 % (usual), 30 % (when conditions allow) and 50 % (extreme) of '
    'the yield point; the ranges between them, and the word "high" for 30 to 50 %, are the '
    'tool\'s reading. A value at the end of a band is in it.',
    'Edge: the exit tension plus the deviation at the tighter edge (the mean over the last 25 mm '
    'of the strip), per level of the roll model.',
    'Speed change: the set tension plus the reel\'s tension error that raises it most while '
    'speeding up or slowing down; the tension from rolls the strip turns is not added.')
LIMITATIONS = (
    'The tension rule comes from steel and stainless on cluster mills; no such rule is published '
    'for foil.',
    'The strength of hard foil is the one entered, or from a hardening law that is not fitted to '
    'foil.',
    'No break rate against tension is published for aluminium, so no share says how often the '
    'strip will break; in the published studies of foil breaks the flaw was usually there before '
    'the pass.')
NOT_ENTERED_SENTENCE = ('Nothing is entered about the stock (thickness variation, flatness, crown, '
                        'edge trim), so it is not set beside the producers\' requirements.')


def validate_stock(v):
    """``setup_check.stock``: null (or no value given) gives None; else the values and their
    provenance. Raises ValueError."""
    w = 'setup_check.stock'
    if v is None:
        return None
    if not isinstance(v, dict):
        raise ValueError(f'{w} must be an object or null')
    extra = sorted(set(v) - set(STOCK_KEYS) - {'provenance'})
    if extra:
        raise ValueError(f'{w} has unknown keys {extra}; allowed: '
                         f'{list(STOCK_KEYS) + ["provenance"]}')
    out = {}
    for k in STOCK_KEYS:
        x = v.get(k)
        if x is not None:
            lo, closed, hi, words = _STOCK_RANGE[k]
            if not bproc._is_num(x) or not (lo <= x if closed else lo < x) or x > hi:
                raise ValueError(f'{w}.{k} must be null or {words}')
        out[k] = x
    if all(x is None for x in out.values()):
        return None
    p = v.get('provenance')
    if not isinstance(p, str) or not p.strip():
        raise ValueError(f'{w}.provenance must be given (a non-empty text)')
    out['provenance'] = p
    return out


def band_of(share):
    """The band id of a share of the strength (a share at the end of a band is in it)."""
    for bid, hi, _ in BANDS:
        if hi is None or share <= hi * (1.0 + TIE_REL):
            return bid


def _num(x):
    return bproc._is_num(x)


def _share_words(lo, hi):
    from .setup_check import _g
    a, b = _g(100 * lo), _g(100 * hi)
    return f'{a} %' if a == b else f'{a} to {b} %'


def _band_text(lo, hi):
    """'usual practice (up to 20 %)', or both bands where two estimates fall in two."""
    out = f'{BAND_WORDS[lo]} ({BAND_RANGES[lo]})'
    if hi != lo:
        out += f' to {BAND_WORDS[hi]} ({BAND_RANGES[hi]})'
    return out + (f'; {EXTREME_WORDS}' if hi == 'extreme' else '')


def strengths(ctx, p, friction_source=None):
    """``{'entry': {...}, 'exit': {...}}`` of a checked pass: the strength each tension is
    compared with, its basis and its words (see the module's docstring)."""
    from . import setup_check as sc
    case = ctx.case
    fs = sc._get(ctx.result, 'process', 'flow_stress')
    law = bool((case.get('hardening') or {}).get('use_computed_flow_stress'))
    row = sc._by_label(fs.get('passes'), p) if law and sc._usable(fs) else None
    a, b = (row or {}).get('entry_flow_stress_pa'), (row or {}).get('exit_flow_stress_pa')
    if _num(a) and _num(b) and a > 0 and b > 0:
        tail = 'the flow stress {} from the hardening law, not fitted to foil'
        return {'entry': {'value_pa': a, 'basis': STRENGTH_BASES[0],
                          'words': f'{sc.q(a, "Pa")}, ' + tail.format('before the pass')},
                'exit': {'value_pa': b, 'basis': STRENGTH_BASES[1],
                         'words': f'{sc.q(b, "Pa")}, ' + tail.format('after the pass')}}
    y = p['src'].get('mean_flow_stress_pa')
    if not _num(y) or y <= 0:
        return {'entry': None, 'exit': None}
    est = (friction_source or {}).get('flow_stress_source') == 'estimated'
    head = f'{sc.q(y, "Pa")}, the flow stress used for this pass (its mean over the pass)'
    e = {'value_pa': y, 'basis': STRENGTH_BASES[2]}
    if est:
        w = head + ('; an estimated figure, the finished strip\'s strength, so on an earlier '
                    'pass the share reads low')
        return {'entry': dict(e, words=w), 'exit': dict(e, words=w)}
    return {'entry': dict(e, words=head + '; the strip usually enters softer than this, so '
                                          'the share reads low'),
            'exit': dict(e, words=head + '; the strip usually leaves harder than this, so '
                                         'the share reads high')}


def _row(rid, status, **kw):
    return dict({'id': rid, 'name': ROW_NAMES[rid], 'status': status, 'share': None,
                 'share_range': None, 'band': None, 'band_range': None, 'sentence': '',
                 'reason': '', 'details': []}, **kw)


def _missing(rid, reason):
    return _row(rid, 'NOT_ASSESSED', reason=reason, sentence=f'{ROW_NAMES[rid]}: not assessed: '
                                                             f'{reason}.')


def _banded(rid, shares, what, strength, details):
    """A row placed in the bands. ``shares``: one per estimate; the highest is the row's."""
    lo, hi = min(shares), max(shares)
    a, b = band_of(lo), band_of(hi)
    return _row(rid, 'IN_A_PUBLISHED_BAND', share=hi, share_range=[lo, hi] if lo != hi else None,
                band=b, band_range=[a, b] if a != b else None,
                sentence=f'{what}, {_share_words(lo, hi)} of the strip\'s strength: '
                         f'{_band_text(a, b)}.',
                details=[f'Compared with {strength["words"]}.'] + list(details),
                strength_pa=strength['value_pa'], strength_basis=strength['basis'])


NO_STRENGTH = 'the pass has no flow stress'


def _tension(rid, side, src, st):
    from .setup_check import q
    t = src.get(f'{side}_tension_pa')
    if not _num(t):
        return _missing(rid, f'the {side} tension is not entered')
    if st is None:
        return _missing(rid, NO_STRENGTH)
    r = _banded(rid, [t / st['value_pa']], f'{side.capitalize()} tension {q(t, "Pa")}', st, ())
    r['tension_pa'] = t
    return r


def _edge(p, row, st):
    from . import setup_check as sc
    rid = 'edge_tension_share'
    if row is None:
        return _missing(rid, 'the tool has no strip-edge tension for this pass')
    if row.get('value') is None or row.get('status') in ('NOT_ASSESSABLE', 'CASE_PASS_ONLY'):
        if row.get('status') == 'CASE_PASS_ONLY':
            return _missing(rid, 'the strip-edge tension is computed for the pass under study '
                                 'only')
        # the plain reason is in the row's sentence (its ``reason`` may be the engine's own)
        why = row.get('sentence', '').partition('not assessable: ')[2]
        why = why.partition(sc.DOUBTFUL_SUFFIX)[0].rstrip('. ')
        return _missing(rid, why or 'no strip-edge tension was computed')
    t = p['src'].get('exit_tension_pa')
    if not _num(t):
        return _missing(rid, 'the exit tension is not entered')
    if st is None:
        return _missing(rid, NO_STRENGTH)
    # the tighter edge of each level of the roll model; over a friction range, of both ends
    by = {}
    for e in row.get('estimates') or []:
        k = e['name'].rsplit(',', 1)[0]
        by[k] = max(by.get(k, e['value']), e['value'])
    devs = list(by.values()) or [row['value']]
    for e in (row.get('friction_range') or {}).get('ends') or []:
        v = (e.get('row') or {}).get('value')
        if _num(v):
            devs.append(v)
    lo, hi = t + min(devs), t + max(devs)
    a, b = sc.q(lo, 'Pa'), sc.q(hi, 'Pa')
    det = [f'The exit tension of {sc.q(t, "Pa")} with what the roll model adds or takes away at '
           'the tighter edge (the mean over the last 25 mm); see the row '
           f'"{row["plain_name"]}".']
    if isinstance(row.get('camber_basis'), dict):
        det.append(row['camber_basis']['sentence'][:1].upper()
                   + row['camber_basis']['sentence'][1:] + '.')
    if row.get('doubtful'):
        det.append('Doubtful: the roll-gap model is outside its range on this pass.')
    r = _banded(rid, [lo / st['value_pa'], hi / st['value_pa']],
                f'Tension at the tighter strip edge {a if a == b else a + " to " + b}', st, det)
    r['tension_pa'] = hi
    r['tension_range_pa'] = [lo, hi] if lo != hi else None
    return r


NO_COIL_RUN = 'it needs "Along the coil" for this pass'


def _ramp(label, along, st):
    from . import setup_check as sc
    from . import reel_budget as rb
    rid = 'ramp_tension_share'
    ent = ((along or {}).get('passes') or {}).get(label) if sc._usable(along) else None
    if ent is None:
        return _missing(rid, NO_COIL_RUN)
    reels = (ent.get('reels') or {}).get('reels') or {}
    best = {}                                        # estimate -> (share, tension, side, phase)
    seen = []
    for side in rb.SIDES:
        reel, s = reels.get(rb.REEL[side]) or {}, st[side]
        if reel.get('status') != 'COMPUTED' or s is None or not reel.get('set_tension_n'):
            continue
        seen.append(side)
        for pt in reel.get('points') or []:
            err = pt.get('tension_error') or {}
            for k in rb.TENSION_ESTIMATES:
                x = err.get(k) or {}
                f = x.get('share_of_set_tension')
                if f is None:
                    f = x.get('share_magnitude_of_set_tension')
                if f is None:
                    continue
                t = s['tension_pa'] * (1.0 + max(f, 0.0))
                cand = (t / s['value_pa'], t, side, pt['phase'], x.get('status'))
                if k not in best or cand[0] > best[k][0]:
                    best[k] = cand
    if not best:
        return _missing(rid, 'the tension error of the reels is not computed for this pass (it '
                             'needs the gear ratio and the motor inertia of a reel drive)')
    det = []
    for k in rb.TENSION_ESTIMATES:
        if k in best:
            f, t, side, phase, status = best[k]
            det.append(f'{rb.ESTIMATE_WORDS[k][:1].upper()}{rb.ESTIMATE_WORDS[k][1:]}: '
                       f'{sc.q(t, "Pa")} at the {rb.REEL[side]} reel {rb.PHASE_WORDS[phase]}, '
                       f'{sc.q(f, "fraction")}'
                       + (', with the ±3 % one foil-mill listing states, not your mill\'s figure'
                          if status == 'ONE_LISTING_STATED_BAND' else '') + '.')
    if len(seen) == 1:
        det.append(f'Only the {rb.REEL[seen[0]]} reel is computed.')
    top = max(best.values(), key=lambda c: c[0])
    r = _banded(rid, [c[0] for c in best.values()], 'Highest tension while speeding up or slowing '
                'down', st[top[2]], det)
    r['tension_pa'] = top[1]
    r['estimates'] = {k: {'share': c[0], 'tension_pa': c[1], 'reel': rb.REEL[c[2]],
                          'phase': c[3], 'error_status': c[4]} for k, c in best.items()}
    return r


def _trim(p, stock):
    from .setup_check import q
    rid, t = 'trim_reduction', (stock or {}).get('trim_thickness_m')
    h0, h1 = p['src']['entry_thickness_m'], p['src']['exit_thickness_m']
    if h1 > t * (1.0 + TIE_REL):
        return _row(rid, 'STATED_FACT', sentence=f'The strip leaves this pass thicker than '
                    f'{q(t, "m")}, where its edge was last trimmed.', text='trimmed later')
    if h0 > t * (1.0 + TIE_REL):
        # a trim between the pass's own two gauges is not a trim between passes
        return _missing(rid, f'the edge trim at {q(t, "m")} lies between the two gauges of this '
                             'pass, so it is not clear whether the pass comes after it')
    red = max(1.0 - h1 / t, 0.0)
    return _row(rid, 'STATED_FACT', share=red, sentence=f'{q(red, "fraction")} from '
                f'{q(t, "m")}, where the edge was last trimmed, to {q(h1, "m")}; '
                f'{NO_TRIM_THRESHOLD}.', text=q(red, 'fraction'))


def _stock_block(sc_):
    from .setup_check import q
    s = sc_.get('stock') or {}
    h = (sc_.get('disturbances') or {}).get('stock_thickness_fraction')
    if h is None and not s:
        return {'status': 'NOT_ENTERED', 'rows': [], 'sentence': NOT_ENTERED_SENTENCE,
                'sources': [], 'note': STOCK_NOTE}

    def row(rid, status, value, value_words, printed, sentence):
        return {'id': rid, 'name': STOCK_NAMES[rid], 'status': status, 'value': value,
                'value_words': value_words, 'printed': printed, 'sentence': sentence}

    def rule(rid, v, words, limit, printed, extra=None):
        if v is None:
            return row(rid, 'NOT_ENTERED', None, '', printed,
                       f'{STOCK_NAMES[rid]}: not assessed: not entered.')
        ok = v <= limit * (1.0 + TIE_REL)
        said = extra or (f'within the producers\' {printed}' if ok else
                         f'more than the producers\' {printed}')
        return row(rid, STOCK_STATUSES[0 if ok else 1], v, words, printed,
                   f'{STOCK_NAMES[rid]} {words}: {said}.')

    strict = None
    if h is not None and h <= STOCK_THICKNESS * (1.0 + TIE_REL):
        strict = ('within the producers\' strict ±2 %'
                  if h <= STOCK_THICKNESS_STRICT * (1.0 + TIE_REL) else
                  'within the producers\' ±3 %, more than their strict ±2 %')
    i, c = s.get('flatness_i_units'), s.get('crown_fraction')
    rows = [rule('stock_thickness', h, f'±{q(h, "fraction")}' if h is not None else '',
                 STOCK_THICKNESS, '±3 % (strict: ±2 %)', strict),
            rule('stock_flatness', i, q(i, 'I-units'), STOCK_FLATNESS_I, '15 I-units'),
            rule('stock_crown', c, f'{q(c, "fraction")} of the thickness', STOCK_CROWN,
                 '1 % of the thickness')]
    w, t = s.get('trim_per_side_m'), s.get('trim_thickness_m')
    if w is None and t is None:
        rows.append(row('edge_trim', 'NOT_ENTERED', None, '', NO_TRIM_THRESHOLD,
                        'Edge trim: not assessed: not entered.'))
    else:
        bits = ([f'{q(w, "m")} per side'] if w is not None else []) + (
            [f'last trimmed at {q(t, "m")}'] if t is not None else [])
        words = ', '.join(bits)
        rows.append(row('edge_trim', 'STATED_FACT', w, words, NO_TRIM_THRESHOLD,
                        f'Edge trim: {words}; {NO_TRIM_THRESHOLD}'
                        + ('.' if t is not None else '; enter the thickness at the last trim to '
                                                     'see the reduction since then.')))
    return {'status': 'ENTERED', 'rows': rows, 'sentence': 'The stock as you entered it, beside '
            'the stock requirements foil producers print.', 'sources': [dict(x) for x in
                                                                       STOCK_SOURCES],
            'note': STOCK_NOTE}


def section(ctx, sc_, out_passes, along_coil):
    """The block (see the module's docstring). ``ctx``: the table's context; ``sc_``: the
    validated ``setup_check``; ``out_passes``: the finished passes of the table with their rows
    (read, never changed); ``along_coil``: the finished along-coil block."""
    from . import setup_check as sc
    stock = sc_.get('stock')
    passes = []
    for op, p in zip(out_passes, ctx.checked):
        rows = {r['class_id']: r for r in op['rows']}
        src, st = p['src'], strengths(ctx, p, op.get('friction_source'))
        edge = rows.get('edge_tension')
        chatter = rows.get('chatter_marks')
        own = {s: (None if st[s] is None else
                   dict(st[s], tension_pa=src.get(f'{s}_tension_pa') or 0.0)) for s in st}
        out = [_tension('entry_tension_share', 'entry', src, st['entry']),
               _tension('exit_tension_share', 'exit', src, st['exit']),
               _edge(p, edge, st['exit']),
               _ramp(p['label'], along_coil, own)]
        if chatter is not None:
            name = chatter['plain_name']
            out.append(_row('chatter', 'SEE_THE_ROW', class_id='chatter_marks',
                            sentence=f'See the row "{name}".'))
        if (stock or {}).get('trim_thickness_m') is not None:
            out.append(_trim(p, stock))
        passes.append({'label': p['label'], 'pass_name': sc.route_pass_name(p),
                       'strength': st, 'rows': out})
    return {'status': STATUS, 'not_supplied': False, 'title': TITLE, 'statement': STATEMENT,
            'counted_in_the_table': False,
            'bands': [{'id': b, 'up_to': hi, 'range': BAND_RANGES[b], 'words': w}
                      for b, hi, w in BANDS],
            'foil_plant_share_of_tensile_strength': list(FOIL_PLANT_SHARE),
            'passes': passes, 'stock': _stock_block(sc_),
            'sources': [dict(x) for x in RULE_SOURCES], 'note': RULE_NOTE,
            'basis': list(BASIS), 'limitations': list(LIMITATIONS)}
