"""Product targets and the gauge-tolerance budget of the set-up check (SPEC24 package 6).

Pure parts of the package (no result is read here; ``setup_check`` reads the results and builds
the rows): the validation of ``setup_check.targets`` and ``setup_check.disturbances``, the
product's tolerance and flatness classes from the catalogue's ``RejectLimit`` records (with the
gauge and width band each class names), the elasticities of one pass from its force derivatives,
the budget chain over the route, the mean over a weighed piece and the credit of an entered
gauge loop.

Budget (one gauge response of the roll gap, per pass ``k`` of the route, relative variations):
``e_x = (x/h) dh/dx`` from ``foil_gauge.gauge_sensitivities`` at the held setting of the gap
mode (``foil_gauge_control.gap_mode``; without it, position control with the stand's mill
modulus), contribution ``c_x = |e_x| d_x`` for each stated disturbance size ``d_x``; the entry
gauge of pass ``k`` varies as pass ``k-1`` leaves it (the first pass's entry is the stock), so
``c_hin = |e_hin| v_(k-1)``. Two combinations [D, SPEC24: analyst choice of the two
combinations]: ``sum = fsum(c)`` ("every disturbance at once in the worst direction"; the status
uses it, open point O7) and ``rss = sqrt(fsum(c^2))`` ("independent"), each carried along the
route in its own combination. The flow-stress (hardness) part is periodic (once per revolution of
the entry coil, the form of its source) and is carried apart from the rest, so that a weighed
piece and an entered gauge loop act on it alone: without either the two parts add up to the
rule above exactly. Carry rule (tested): the numbers of a pass depend only on the passes before
it; a route given with one pass more after it, or with its first pass left out and that pass's
exit variation entered as the carry-in, gives the same numbers exactly.

The budget is the gauge variation the model expects from the stated disturbances at a held
setting; it is not a prediction of the mill's gauge performance. Disturbance sizes are inputs;
two have a typical size in the tool's sources (``DISTURBANCE_DEFAULTS``), the rest read "not
assessed: needs your value" (open point O5)."""
import math
import re

from . import band_process as bproc
from . import band_products as bpr
from . import foil_gauge

# ============================================================================== disturbances
DISTURBANCE_KEYS = ('entry_thickness_fraction', 'flow_stress_fraction', 'friction_fraction',
                    'entry_tension_fraction', 'exit_tension_fraction', 'exit_speed_fraction',
                    'stock_thickness_fraction')
DISTURBANCE_MAX = 0.5
# the only typical sizes the repository's literature gives (SPEC24 section 0 item 11); a value
# offered with its source and read tag, never presented as the mill's
DISTURBANCE_DEFAULTS = {
    # cyclic hardness variation of 2 %, once per decoiler revolution [TM-LC18 VP] (the report
    # prints EX in C-iv and VP in C-iii: the weaker is used)
    'flow_stress_fraction': {'value': 0.02, 'sources': ('TM-LC18',), 'read_tag': 'VP',
                             'what': 'a cyclic hardness variation of 2 %, once per revolution '
                                     'of the entry coil, reported for aluminium alloys from '
                                     'uneven cooling', 'products': 'every'},
    # foil stock thickness +-5 % along the length [PK-S1 F]; foil products only (the source is
    # foil stock)
    'stock_thickness_fraction': {'value': 0.05, 'sources': ('PK-S1',), 'read_tag': 'F',
                                 'what': 'a foil stock thickness variation of 5 % along the '
                                         'length, reported by one foil producer for its stock',
                                 'products': 'foil'},
}
DISTURBANCE_WORDS = {
    'entry_thickness_fraction': 'the entry gauge of the pass under study',
    'flow_stress_fraction': 'the flow stress (hardness) of the strip',
    'friction_fraction': 'the friction in the roll gap',
    'entry_tension_fraction': 'the entry tension',
    'exit_tension_fraction': 'the exit tension',
    'exit_speed_fraction': 'the rolling speed (a speed change, as at the head and tail)',
    'stock_thickness_fraction': 'the stock gauge at the entry of the first pass',
}
DISTURBANCE_SHORT = {
    'entry_thickness_fraction': 'entry gauge', 'flow_stress_fraction': 'hardness',
    'friction_fraction': 'friction', 'entry_tension_fraction': 'entry tension',
    'exit_tension_fraction': 'exit tension', 'exit_speed_fraction': 'speed',
    'stock_thickness_fraction': 'stock gauge'}
# the per-pass contributions of the budget: disturbance key -> elasticity key
OWN_TERMS = (('flow_stress_fraction', 'flow_stress'), ('friction_fraction', 'friction'),
             ('entry_tension_fraction', 'entry_tension'),
             ('exit_tension_fraction', 'exit_tension'), ('exit_speed_fraction', 'exit_speed'))
PERIODIC_KEYS = ('flow_stress_fraction',)
DISTURBANCE_STATUSES = ('STATED_BY_YOU', 'TYPICAL_SIZE_FROM_THE_LITERATURE',
                        'NOT_ASSESSED_NEEDS_YOUR_VALUE', 'CARRIED_FROM_THE_PASS_BEFORE')

# ============================================================================== targets
TARGET_KEYS = ('thickness_tolerance', 'thickness_class', 'flatness_limit', 'pinhole_standard',
               'pinhole_grade', 'weighed_piece_length_m', 'confirmed', 'provenance')
TOLERANCE_KEYS = ('kind', 'plus_minus', 'judged_by', 'piece_area_m2', 'provenance')
TOLERANCE_KINDS = ('relative', 'absolute')
# how a thickness tolerance may be judged (the catalogue's words that make sense for a gauge)
THICKNESS_JUDGED_BY = ('local', 'absolute_local', 'by_weight', 'average', 'absolute_average',
                       'not_stated')
FLATNESS_KEYS = ('value_i_units', 'measured_as', 'provenance')
MEASURED_AS = ('in_mill', 'on_line_under_tension', 'off_line_unlevelled', 'off_line_levelled')
PIECE_LENGTH_MAX_M = 1.0e4
RELATIVE_MAX = 0.5
ABSOLUTE_MAX_M = 1.0e-3
ORIGINS = ('catalogue', 'catalogue_confirmed', 'entered')
ENTERED_TAG = 'entered by the user, not verified'


def _text(where, v):
    if not isinstance(v, str) or not v.strip():
        raise ValueError(f'{where} must be a non-empty text')
    return v


def _keys(where, d, allowed):
    if not isinstance(d, dict):
        raise ValueError(f'{where} must be an object or null')
    extra = sorted(set(d) - set(allowed))
    if extra:
        raise ValueError(f'{where} has unknown keys {extra}; allowed: {list(allowed)}')


def validate_disturbances(v):
    """``setup_check.disturbances``: null or an object whose keys are null or in (0, 0.5]
    (a zero size is refused: say nothing instead, L1); ``provenance`` optional text."""
    if v is None:
        return None
    w = 'setup_check.disturbances'
    _keys(w, v, DISTURBANCE_KEYS + ('provenance',))
    out = {}
    for k in DISTURBANCE_KEYS:
        x = v.get(k)
        if x is not None:
            if not bproc._is_num(x) or not 0 < x <= DISTURBANCE_MAX:
                raise ValueError(f'{w}.{k} must be null or a share in (0, {DISTURBANCE_MAX}] '
                                 '(0.02 is 2 %); leave it null rather than 0')
            x = float(x)
        out[k] = x
    out['provenance'] = (None if v.get('provenance') is None
                         else _text(f'{w}.provenance', v['provenance']))
    return out


def validate_targets(v, product_id):
    """``setup_check.targets`` for the product of the check: null, or an object of
    ``TARGET_KEYS`` (every key normalised; ``confirmed`` false by default)."""
    if v is None:
        return None
    w = 'setup_check.targets'
    _keys(w, v, TARGET_KEYS)
    out = {k: None for k in TARGET_KEYS}
    out['confirmed'] = bproc.boolean(f'{w}.confirmed', v.get('confirmed', False))
    if v.get('provenance') is not None:
        out['provenance'] = _text(f'{w}.provenance', v['provenance'])
    tt = v.get('thickness_tolerance')
    if tt is not None:
        out['thickness_tolerance'] = _tolerance(f'{w}.thickness_tolerance', tt)
    tc = v.get('thickness_class')
    if tc is not None:
        if tt is not None:
            raise ValueError(f'{w}.thickness_class must be null when thickness_tolerance is '
                             'entered (give one of the two)')
        _text(f'{w}.thickness_class', tc)
        names = [c['name'] for c in thickness_classes(product_id)]
        if not select_classes(names, tc):
            raise ValueError(f'{w}.thickness_class must name a tolerance class of the product '
                             f'(words of one of: {names or ["none: no number published"]})')
        out['thickness_class'] = tc
    fl = v.get('flatness_limit')
    if fl is not None:
        ww = f'{w}.flatness_limit'
        _keys(ww, fl, FLATNESS_KEYS)
        for k in FLATNESS_KEYS:
            if k not in fl:
                raise ValueError(f'{ww}.{k} must be given')
        val = bproc.num(f'{ww}.value_i_units', fl['value_i_units'], positive=True, hi=1.0e4)
        if fl['measured_as'] not in MEASURED_AS:
            raise ValueError(f'{ww}.measured_as must be one of {list(MEASURED_AS)}')
        out['flatness_limit'] = {'value_i_units': val, 'measured_as': fl['measured_as'],
                                 'provenance': _text(f'{ww}.provenance', fl['provenance'])}
    ps, pg = v.get('pinhole_standard'), v.get('pinhole_grade')
    if ps is not None and ps not in bpr.PINHOLE_STANDARDS:
        raise ValueError(f'{w}.pinhole_standard must be one of {list(bpr.PINHOLE_STANDARDS)} '
                         'or null')
    if pg is not None and pg not in bpr.PINHOLE_GRADES:
        raise ValueError(f'{w}.pinhole_grade must be one of {list(bpr.PINHOLE_GRADES)} or null')
    out['pinhole_standard'], out['pinhole_grade'] = ps, pg
    pl = v.get('weighed_piece_length_m')
    if pl is not None:
        # L1: a zero length would make the mean over the piece undefined (0/0)
        out['weighed_piece_length_m'] = bproc.num(f'{w}.weighed_piece_length_m', pl,
                                                  positive=True, hi=PIECE_LENGTH_MAX_M)
    return out


def _tolerance(where, tt):
    _keys(where, tt, TOLERANCE_KEYS)
    for k in ('kind', 'plus_minus', 'judged_by', 'provenance'):
        if k not in tt:
            raise ValueError(f'{where}.{k} must be given')
    if tt['kind'] not in TOLERANCE_KINDS:
        raise ValueError(f'{where}.kind must be one of {list(TOLERANCE_KINDS)}')
    hi = RELATIVE_MAX if tt['kind'] == 'relative' else ABSOLUTE_MAX_M
    pm = bproc.num(f'{where}.plus_minus', tt['plus_minus'], positive=True, hi=hi)
    if tt['judged_by'] not in THICKNESS_JUDGED_BY:
        raise ValueError(f'{where}.judged_by must be one of {list(THICKNESS_JUDGED_BY)}')
    area = tt.get('piece_area_m2')
    if area is not None:
        area = bproc.num(f'{where}.piece_area_m2', area, positive=True, hi=1.0)
    return {'kind': tt['kind'], 'plus_minus': pm, 'judged_by': tt['judged_by'],
            'piece_area_m2': area, 'provenance': _text(f'{where}.provenance', tt['provenance'])}


# ============================================================================== classes
_INCH_M = 0.0254          # unit conversion (exact by definition)
_UNIT_M = {'µm': 1e-6, 'um': 1e-6, 'mm': 1e-3, 'in': _INCH_M}
_N = r'(\d+(?:\.\d+)?)'
_U = r'\s*(µm|um|mm|in)\b'
# width expressions are read (and removed) first, so that "450 to 900 mm wide" is not a gauge
_WIDTH = ((re.compile(r'width up to ' + _N + r'\s*mm'), 'upto'),
          (re.compile(r'(?<!to )up to ' + _N + r'\s*mm wide'), 'upto'),
          (re.compile(_N + r'\s+to\s+' + _N + r'\s*mm wide'), 'span'),
          (re.compile(r'(?:above|over) ' + _N + r'\s*mm wide'), 'above'))
_GAUGE = ((re.compile(r'(?:above|over)\s+' + _N + r'\s+to\s+' + _N + _U), 'above_to'),
          (re.compile(_N + r'\s+to\s+' + _N + _U), 'span'),
          (re.compile(_N + _U + r'\s+and below'), 'upto'),
          (re.compile(r'(?:above|over)\s+' + _N + _U), 'above'))
BAND_TIE = 1e-9           # [D, SPEC24: analyst choice] a gauge at a band edge is inside (L11)


def bands(note):
    """(gauge band, width band) a class note names, each ``{'low_m', 'high_m',
    'low_open'}`` or None (not stated: the class applies at every gauge or width)."""
    text = (note or '').lower()
    width = None
    for rx, kind in _WIDTH:
        m = rx.search(text)
        if m:
            a = [float(x) * 1e-3 for x in m.groups()]
            if kind == 'upto':
                width = {'low_m': 0.0, 'high_m': a[0], 'low_open': False}
            elif kind == 'span':
                width = {'low_m': a[0], 'high_m': a[-1], 'low_open': True}
            else:
                width = {'low_m': a[0], 'high_m': None, 'low_open': True}
            text = text[:m.start()] + ' ' + text[m.end():]
            break
    found = []
    for rx, kind in _GAUGE:
        m = rx.search(text)
        if m:
            found.append((m.start(), kind, m.groups()))
    gauge = None
    if found:
        _, kind, g = min(found)
        k = _UNIT_M[g[-1]]
        nums = [float(x) * k for x in g[:-1]]
        if kind in ('above_to', 'span'):
            gauge = {'low_m': nums[0], 'high_m': nums[1], 'low_open': kind == 'above_to'}
        elif kind == 'upto':
            gauge = {'low_m': 0.0, 'high_m': nums[0], 'low_open': False}
        else:
            gauge = {'low_m': nums[0], 'high_m': None, 'low_open': True}
    return gauge, width


def in_band(x, band):
    """Whether ``x`` lies in a band (None: no band, always); edges within ``BAND_TIE``."""
    if band is None:
        return True
    lo, hi = band['low_m'], band['high_m']
    if band['low_open'] and lo > 0 and x <= lo * (1 + BAND_TIE):
        return False
    if x < lo * (1 - BAND_TIE):
        return False
    return hi is None or x <= hi * (1 + BAND_TIE)


def _words(text):
    return re.sub(r'[\s_\-]+', ' ', (text or '').lower()).strip()


def select_classes(names, wanted):
    """Indices of the class names that contain every word of ``wanted`` (case, hyphens and
    underscores ignored): ``'ultra_high'`` picks "ultra-high precision"."""
    w = _words(wanted)
    return [i for i, n in enumerate(names) if w and w in _words(n)]


# SPEC29 A12 fix 8: the class a standard supplies when the order names none. Clause 5.2.1 of
# GB/T 33143-2022 (read in a text copy of the standard, not in the official print): the ordinary
# grade is supplied unless a higher grade is noted in the order.
STANDARD_DEFAULT_CLASS = {
    'battery_collector_foil': 'ordinary precision',
    'battery_carbon_coated_base_foil': 'ordinary precision'}
DEFAULT_CLASS_WORDS = ('the class the standard supplies unless the order names a tighter one '
                       '(GB/T 33143-2022 clause 5.2.1, read in a text copy)')


def default_class(product_id, names):
    """Index of the class the product's standard supplies when the order names none, or None
    where no standard of the catalogue says so."""
    want = STANDARD_DEFAULT_CLASS.get(product_id)
    hits = select_classes(names, want) if want else []
    return hits[0] if hits else None


def _class_judged_by(note, record_judged_by):
    """How one class is judged: a lot or coil average; a local reading; else the record's
    word (``not_stated`` is treated as local and the row says so, SPEC24 A4)."""
    low = (note or '').lower()
    if 'lot average' in low or 'coil average' in low:
        return 'average', 'the class note'
    if re.search(r'\blocal\b', low):
        return 'local', 'the class note'
    jb = record_judged_by
    if jb == 'absolute_local':
        return 'local', 'the record'
    if jb == 'absolute_average':
        return 'average', 'the record'
    return jb, 'the record'


def _tag(rng, rec):
    return rng.effective_read_status() or rec.effective_read_status() or ''


def thickness_classes(product_id):
    """The product's thickness tolerance classes: one per ``Range`` of its thickness records,
    with its kind (relative, absolute, areal weight), how it is judged, its gauge and width
    bands, the piece the standard weighs (the record's area, taken as a square piece) and its
    sources and read tag."""
    out = []
    for rec in bpr.REJECT_LIMITS.get(product_id, ()):
        if rec.reject_class != 'thickness':
            continue
        for rng in rec.limits:
            kind = {'fraction': 'relative', 'm': 'absolute', 'kg/m^2': 'areal'}.get(rng.unit,
                                                                                   'other')
            lows = [abs(x) for x in (rng.low, rng.high) if x is not None]
            jb, jb_from = _class_judged_by(rng.note, rec.judged_by)
            gauge, width = bands(rng.note)
            out.append({'name': rng.note or rec.name, 'record': rec.name,
                        'limit_text': rec.limit_text, 'kind': kind, 'unit': rng.unit,
                        'plus_minus': min(lows), 'judged_by': jb, 'judged_by_from': jb_from,
                        'record_judged_by': rec.judged_by, 'gauge_band': gauge,
                        'width_band': width,
                        'piece_area_m2': rec.piece_area_m2, 'measured_as': rec.measured_as,
                        'sources': list(rng.sources), 'read_tag': _tag(rng, rec),
                        'origin': 'catalogue'})
    return out


def entered_thickness_class(tt):
    """The one class of an entered ``thickness_tolerance``."""
    jb = {'absolute_local': 'local', 'absolute_average': 'average'}.get(tt['judged_by'],
                                                                         tt['judged_by'])
    return {'name': 'the tolerance you entered', 'record': 'entered', 'limit_text':
            'entered', 'kind': tt['kind'], 'unit': 'fraction' if tt['kind'] == 'relative'
            else 'm', 'plus_minus': tt['plus_minus'], 'judged_by': jb,
            'judged_by_from': 'your entry', 'record_judged_by': tt['judged_by'],
            'gauge_band': None, 'width_band': None, 'piece_area_m2': tt['piece_area_m2'],
            'measured_as': '', 'sources': [], 'read_tag': ENTERED_TAG, 'origin': 'entered',
            'provenance': tt['provenance']}


def flatness_condition(note, measured_as):
    """Where a flatness class is measured: ``MEASURED_AS`` or ``'not_stated'``."""
    low = (note or '').lower()
    if 'without levelling' in low or 'unlevelled' in low:
        return 'off_line_unlevelled'
    if 'levelling' in low or 'levelled' in low:
        return 'off_line_levelled'
    if 'on-line' in low or 'under strip tension' in low:
        return 'on_line_under_tension'
    if 'in the mill' in low:
        return 'in_mill'
    m = (measured_as or '').lower()
    if 'in the mill' in m and 'i-unit' not in low:
        return 'in_mill'
    return 'not_stated'


def flatness_classes(product_id):
    """The product's flatness classes: one per ``Range`` of its flatness records, with the unit
    (I-units, a wave height, waves per metre, a height-to-length ratio), the condition it is
    measured under and its sources and read tag."""
    out = []
    for rec in bpr.REJECT_LIMITS.get(product_id, ()):
        if rec.reject_class != 'flatness':
            continue
        for rng in rec.limits:
            cond = flatness_condition(rng.note, rec.measured_as)
            if rng.unit == 'I_units' and cond == 'not_stated' and 'in the mill' in (
                    rec.measured_as or '').lower():
                cond = 'in_mill'
            out.append({'name': rng.note or rec.name, 'record': rec.name,
                        'limit_text': rec.limit_text, 'unit': rng.unit,
                        'low': rng.low, 'high': rng.high, 'condition': cond,
                        'measured_as': rec.measured_as, 'sources': list(rng.sources),
                        'read_tag': _tag(rng, rec), 'origin': 'catalogue'})
    return out


def entered_flatness_class(fl):
    return {'name': 'the flatness limit you entered', 'record': 'entered',
            'limit_text': 'entered', 'unit': 'I_units', 'low': None,
            'high': fl['value_i_units'], 'condition': fl['measured_as'],
            'measured_as': fl['measured_as'], 'sources': [], 'read_tag': ENTERED_TAG,
            'origin': 'entered', 'provenance': fl['provenance']}


# ============================================================================== elasticities
ELASTICITY_KEYS = ('entry_thickness', 'flow_stress', 'friction', 'entry_tension',
                   'exit_tension', 'exit_speed')


def elasticities(forces, mill_modulus_n_m, kiss_n_m, src, friction_slope_per_m_s=None,
                 rate_sensitivity=None):
    """Relative gauge elasticities ``e_x = (x/h) dh/dx`` of one pass at a held setting
    (``foil_gauge.gauge_sensitivities`` with the pass's force derivatives ``forces``, N per
    unit input over the whole width; frame: the uniform exit gauge of a one-dimensional bite).
    ``src``: the pass (gauges, flow stress, friction, tensions, speed). The speed elasticity is
    None without a friction-against-speed slope (no tribology). A zero tension has no relative
    variation: its elasticity is 0 (stated by the caller)."""
    g = foil_gauge.gauge_sensitivities(forces, mill_modulus_n_m, kiss_n_m)
    h0, h1 = src['entry_thickness_m'], src['exit_thickness_m']
    u = src['exit_speed_m_s']
    e = {'entry_thickness': g['dh_dentry_thickness'] * h0 / h1,
         'flow_stress': g['dh_dflow_stress_m_per_pa'] * src['mean_flow_stress_pa'] / h1,
         'friction': g['dh_dfriction_m'] * src['friction_coefficient'] / h1,
         'entry_tension': g['dh_dentry_tension_m_per_pa'] * src['entry_tension_pa'] / h1,
         'exit_tension': g['dh_dexit_tension_m_per_pa'] * src['exit_tension_pa'] / h1,
         'exit_speed': None}
    if friction_slope_per_m_s is not None:
        sp = foil_gauge.speed_sensitivity(g['dh_dfriction_m'], friction_slope_per_m_s,
                                          g['dh_dflow_stress_m_per_pa'],
                                          src['mean_flow_stress_pa'], rate_sensitivity, u)
        e['exit_speed'] = sp['dh_du_m_per_m_s'] * u / h1
    return e, g


# ============================================================================== budget chain
def stock_carry(stock_fraction):
    """The carry into the first pass: the stock variation (not periodic: its period is not
    known), or nothing."""
    d = stock_fraction or 0.0
    return {'periodic_sum': 0.0, 'periodic_rss': 0.0, 'other_sum': d, 'other_rss': d}


def pass_budget(e, sizes, carry_in, loop_factor=1.0):
    """One pass of the chain. ``e``: elasticities (``ELASTICITY_KEYS``; None = not computed);
    ``sizes``: disturbance sizes by key (None = not stated); ``carry_in``: the variation the
    pass before leaves (``periodic_*`` and ``other_*``, sums and root-sum-squares, as shares of
    the entry gauge); ``loop_factor``: |S| of an entered gauge loop at the periodic
    disturbance's frequency (1: no loop credited), or a callable that takes the periodic sum
    before the loop and returns ``(factor, what was decided)``. Returns the contributions, the
    exit variation in the same form and the totals (``sum``, ``rss``)."""
    a = abs(e['entry_thickness'])
    per_own, other_own, terms, missing = [], [], [], []
    carried = a * (carry_in['periodic_sum'] + carry_in['other_sum'])
    terms.append({'key': 'entry_thickness', 'contribution': carried, 'periodic': None,
                  'elasticity': e['entry_thickness'], 'size': None})
    for dkey, ekey in OWN_TERMS:
        d = sizes.get(dkey)
        if d is None:
            continue
        if e.get(ekey) is None:
            missing.append(dkey)
            continue
        c = abs(e[ekey]) * d
        (per_own if dkey in PERIODIC_KEYS else other_own).append(c)
        terms.append({'key': ekey, 'contribution': c, 'periodic': dkey in PERIODIC_KEYS,
                      'elasticity': e[ekey], 'size': d})
    p_sum_open = math.fsum([a * carry_in['periodic_sum']] + per_own)
    p_rss_open = math.sqrt(math.fsum([(a * carry_in['periodic_rss']) ** 2]
                                     + [c * c for c in per_own]))
    loop = None
    if callable(loop_factor):
        loop_factor, loop = loop_factor(p_sum_open)
    out = {'periodic_sum': loop_factor * p_sum_open, 'periodic_rss': loop_factor * p_rss_open,
           'other_sum': math.fsum([a * carry_in['other_sum']] + other_own),
           'other_rss': math.sqrt(math.fsum([(a * carry_in['other_rss']) ** 2]
                                            + [c * c for c in other_own]))}
    return {'terms': terms, 'missing': missing, 'carried_in': carried,
            'periodic_sum_before_loop': p_sum_open, 'periodic_rss_before_loop': p_rss_open,
            'loop_factor': loop_factor, 'loop': loop, 'exit': out, **totals(out)}


def totals(v, averaging=1.0, added=0.0):
    """``sum`` and ``rss`` of an exit variation; ``averaging`` scales the periodic part (the
    mean over a weighed piece), ``added`` is a deterministic offset added to both (the edge
    drop of a local reading)."""
    return {'sum': math.fsum([averaging * v['periodic_sum'], v['other_sum'], added]),
            'rss': math.sqrt(math.fsum([(averaging * v['periodic_rss']) ** 2,
                                        v['other_rss'] ** 2])) + added}


def chain(steps, sizes, carry_in):
    """The budget along a route, the one helper that carries a variation from pass to pass.
    ``steps``: in rolling order, each ``{'e': elasticities or None, 'loop': factor or callable,
    'carry_in': None or a carry that replaces the one from the pass before}`` (an entered entry
    gauge variation of the pass under study). A pass without elasticities stops the chain: it
    and every later pass read None (never another pass's number) until a pass whose carry is
    stated. Each pass's numbers depend only on the passes before it."""
    out, carry = [], carry_in
    for st in steps:
        if st.get('carry_in') is not None:
            carry = st['carry_in']
        if st.get('e') is None or carry is None:
            out.append(None)
            carry = None
            continue
        b = pass_budget(st['e'], sizes, carry, st.get('loop', 1.0))
        out.append(b)
        carry = b['exit']
    return out


# ============================================================================== averaging, loop
def wavelength_m(entry_coil_diameter_m, stock_gauge_m, exit_gauge_m):
    """Wavelength at a pass exit of a disturbance once per revolution of the entry coil:
    ``pi D H_stock / h`` [derived in SPEC24: the coil circumference stretched by the reduction
    since the stock]."""
    return math.pi * entry_coil_diameter_m * stock_gauge_m / exit_gauge_m


def averaging_factor(piece_length_m, wavelength):
    """The share of a sinusoid's amplitude its mean over a window of length ``L`` keeps:
    ``|sin(pi L/lambda) / (pi L/lambda)|`` [derived in SPEC24: mean of a sinusoid over a
    window]. ``L > 0`` and ``lambda > 0`` (validated: the argument is never zero, L1)."""
    if not piece_length_m > 0 or not wavelength > 0:
        raise ValueError('the piece length and the wavelength must be > 0')
    x = math.pi * piece_length_m / wavelength
    return abs(math.sin(x) / x)


LOOP_STATUSES = ('NO_GAUGE_LOOP_ENTERED', 'CREDITED', 'NOT_CREDITED_LOOP_NOT_STABLE',
                 'NOT_CREDITED_TRIM_SATURATES', 'NOT_CREDITED_NO_TENSION_LEVER',
                 'NOT_CREDITED_PERIOD_NOT_KNOWN', 'NOT_CREDITED_NOTHING_PERIODIC')


def gauge_loop(fgc, thickness_gauge, exit_speed_m_s, frequency_hz):
    """The entered foil gauge loop (``foil_gauge_control``) at one pass's exit speed: its
    stability and ``|S|`` at the disturbance frequency (``foil_gauge.Loop``, the module's own
    loop; the same loop for every pass, at that pass's speed)."""
    spot = 0.0 if thickness_gauge is None else thickness_gauge['spot_length_m']
    tau = (thickness_gauge['time_constant_s'] if fgc['gauge_time_constant_s'] is None
           else fgc['gauge_time_constant_s'])
    loop = foil_gauge.Loop(fgc['gauge_distance_m'], exit_speed_m_s, tau,
                           fgc['tension_loop_bandwidth_hz'], fgc['integral_crossover_rad_s'],
                           fgc['smith_predictor'], spot)
    lp = foil_gauge.analyse_loop(loop)
    row = foil_gauge.sensitivity_row(loop, 'once per revolution of the entry coil',
                                     frequency_hz)
    return {'stable': lp['stable'], 'stability_status': lp['stability_status'],
            'magnitude': row['magnitude'], 'amplifies': row['amplifies'],
            'frequency_hz': frequency_hz, 'crossover_rad_s': lp['crossover_rad_s']}


# ===================================================== gauge measurement noise (SPEC29 package 15)
# The thickness gauge's own noise beside the gauge budget: the budget is the strip's variation,
# the noise is the reading's, so the noise is NEVER added to the budget's sum or root-sum-square.
# Entered (``measurement.thickness_gauge.noise_m``, two sigma) or, without an input, one foil-mill
# gauge supplier's stated figure as a reference row (SPEC29 O17) [TF-IMS VP; TF Part 3.7, LG Part
# 3.5]: "statistical noise 0.1 % at 10 ms, not better than ±0.10 µm (2 sigma)".
GAUGE_NOISE_REFERENCE_M = 0.10e-6
GAUGE_NOISE_REFERENCE_SOURCE = ('TF-IMS VP: a foil-mill X-ray gauge supplier\'s page, '
                                'statistical noise 0.1 % at 10 ms, "not better than ±0.10 µm" '
                                '(two sigma); another states a repeatability of ±0.05 % of the '
                                'thickness or ±0.1 µm [LG-GAU VP]')
GAUGE_NOISE_REFERENCE_WORDS = 'a vendor\'s stated figure, not your gauge\'s'
NOISE_BASIS = ('SPEC29 package 15: the gauge\'s noise against the tolerance band of the last '
               'checked pass; not added to the budget (the budget is the strip\'s variation, the '
               'noise is the reading\'s)')
NOISE_DOUBLED = ('The last pass is doubled: there the gauge reads the two sheets together, so the '
                 'tolerance per sheet is judged by weight (weighing is the referee method for '
                 'the average thickness) [LG Part 3.5; TF-GB3198 EX].')


def measurement_noise(gauge, exit_thickness_m, band_fraction=None, doubled=False):
    """The ``measurement_noise`` record of the thickness row of the last checked pass (SPEC29
    package 15): the gauge's noise (entered ``noise_m`` of ``gauge``, the validated
    ``measurement.thickness_gauge`` or None, else the vendor reference), as a share of the gauge
    and, where a tolerance band (a share of the gauge, plus or minus) is compared, as a share of
    that band. ``doubled``: the last pass of the route is doubled (the reading is of the pack).
    Reference only: no status, no flag, nothing added to the budget."""
    entered = (gauge or {}).get('noise_m')
    noise = entered if entered is not None else GAUGE_NOISE_REFERENCE_M
    origin = 'entered' if entered is not None else 'vendor_reference'
    h = exit_thickness_m
    out = {'noise_m': noise, 'origin': origin, 'two_sigma': True,
           'source': ('entered (measurement.thickness_gauge.noise_m), under the gauge\'s '
                      'provenance' if entered is not None else GAUGE_NOISE_REFERENCE_SOURCE),
           'exit_thickness_m': h, 'noise_fraction_of_gauge': noise / h,
           'band_fraction': band_fraction, 'band_m': None, 'share_of_band': None,
           'added_to_budget': False, 'doubled_last_pass': bool(doubled), 'basis': NOISE_BASIS}
    um = lambda x: f'{x * 1e6:.3g} µm'
    who = ('Your gauge\'s noise' if entered is not None else
           'A foil-mill gauge\'s noise (' + GAUGE_NOISE_REFERENCE_WORDS + ')')
    s = (f'{who}, ±{um(noise)} at two sigma, is {noise / h * 100:.2g} % of {um(h)}')
    if band_fraction:
        band = band_fraction * h
        share = noise / band
        out.update(band_m=band, share_of_band=share)
        s += (f'; against the tolerance band of ±{band_fraction * 100:.3g} % of the gauge '
              f'(±{um(band)}) the gauge\'s noise uses {share * 100:.0f} % of the band')
    else:
        s += '; no tolerance band is compared on this pass, so no share of a band is given'
    s += ('. It is the reading\'s noise, not the strip\'s variation, and is not added to the '
          'gauge budget.')
    if entered is None:
        s += ' [TF-IMS VP]'
    if doubled:
        s += ' ' + NOISE_DOUBLED
    out['sentence'] = s
    return out
