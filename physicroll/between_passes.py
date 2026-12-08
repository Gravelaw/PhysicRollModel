"""SPEC30 package 6: wait times between passes. The next pass of the route enters at the
temperature the tool's own coil cooling gives after the wait entered before it.

Input ``setup_check.between_passes`` (optional; null or absent = today, and the validated case
keeps it only when entered, R3)::

    {"wait_before_s": {"<route label>": <seconds>, ...},   # [0, 1e7]; 0 = straight on
     "provenance": "<text>"}

The chain is built from the main result's heating rows (``process.heating.schedule``, made at the
entered strip entry temperature): ``T_in(n) = T_a + theta_mean(prev, wait) (T_out(prev) - T_a)``,
``T_out(n) = T_in(n) + rise(n)``. ``theta`` is the coil cooling of
``band_width.coil_temperature_section`` (``band_width.coil_cooling_fractions``) for the coil wound
at the exit of the pass before, at that pass's exit gauge, with the case's coil radii and width.
The rise of a pass does not read its entry temperature when the strip heat share is entered
(``bite_tribology.pass_heating``), so every strip temperature of the pass shifts by
``offset = T_in(n) - entered entry``; no pass is solved again (open point O6). With the computed
heat share or the rate-temperature flow stress (both read the entry temperature) the block says
the chain is approximate. The first pass, and every pass with no wait, enters at the entered
``tribology.strip_entry_temperature_k``.

The coil cooling is a time-stepping of plain arithmetic (``wound_roll.coil_cooling``: no
iteration to a tolerance), so its fractions reproduce to the last digit and are stored as
computed.
"""
import math

from . import band_process as bproc
from . import band_products as bpr

KEYS = ('wait_before_s', 'provenance')
MAX_WAIT_S = 1e7                 # the input range of the brief (about 116 days)
WHERE = 'setup_check.between_passes'
STATUSES = ('COMPUTED', 'NOT_COMPUTED_NEEDS_INPUT', 'NOT_APPLIED_TO_THE_PROPOSAL', 'FAILED')
# the chain is exact with the heat share entered; otherwise this word (the brief's flag name,
# carried as data: no new flag is written into a result)
EXACT = 'EXACT'
APPROXIMATE = 'ENTRY_TEMPERATURE_CHAIN_APPROXIMATE'
ENTRY_VALUE = 'mean'     # [D, SPEC30: analyst choice] the coil mean is the entry (O4, part 4)
STATEMENT = ('A screening estimate, not compared with a mill: the coil cooling is the tool\'s '
             'own estimate and is not validated.')
BASIS = (
    'The coil cooling is the tool\'s own unvalidated estimate '
    '(UNVALIDATED_COIL_COOLING_ESTIMATE).',
    'Entry of a pass after a wait: T_in = T_a + theta (T_out of the pass before - T_a), with '
    'theta the share of the coil\'s excess over the surroundings left after the wait (the coil '
    'mean is used; the hottest point and the outer surface are shown beside).',
    'Exit of a pass: its entry plus its own strip temperature rise, from the main result\'s '
    'heating rows (made at the entered entry temperature).',
    'The coil cooling is the coil section\'s own model: the coil wound at the exit of the pass '
    'before, at that pass\'s exit gauge, on the case\'s coil radii and width (the same coil for '
    'every pass), with your coil cooling inputs.',
    'The first pass, and every pass with no wait, enters at the strip entry temperature you '
    'entered.',
)
REFERENCE_10H = ('Published practice: at least 10 h of natural cooling before the final pass '
                 '[PT-T1 EX].')
PROPOSAL_WORDS = ('The proposal takes every pass at the entered entry temperature; the waits '
                  'apply to your route.')
APPROXIMATE_WORDS = ('Approximate: the rise of each pass is taken at the entered entry '
                     'temperature (the computed heat share or the rate-temperature flow stress '
                     'reads the entry temperature).')
EXACT_WORDS = ('Exact for the model: with the heat share entered, the rise of a pass does not '
               'depend on its entry temperature.')
NEEDS = {
    'coil_thermal': ('width_model.coil_thermal', 'the coil cooling inputs: the surface '
                     'coefficient, the surroundings, the strip conductivity and the gap between '
                     'the laps'),
    'coil': ('width_model.coil', 'the coil radii'),
    'gap': ('width_model.coil_thermal.interlayer_gap_m', 'the gap between the laps'),
    'heating': ('process.heating', 'the strip temperatures of the passes (they need the oil '
                'inputs, tribology)'),
}
# the published limits on the final checked pass, battery collector foil only (the
# battery_coil_limits_apply rule of thermal_check): (key, limit, quantity, temperature used)
LIMITS = (('entering_final_pass', bpr.COIL_IN_FINAL_LIMIT, 'coil entering the final pass, mean',
           'entry_temperature_k'),
          ('entering_final_pass_hottest', bpr.COIL_IN_FINAL_LIMIT,
           'coil entering the final pass, hottest point', 'entry_temperature_hottest_k'),
          ('leaving_final_pass', bpr.COIL_OUT_FINAL_LIMIT, 'strip leaving the final pass',
           'exit_temperature_k'),
          ('elongation_decay_above', bpr.COIL_OUT_FINAL_LIMIT_LOOSE,
           'strip leaving the final pass, against the elongation statement',
           'exit_temperature_k'))
C_TO_K = 273.15


# ============================================================================== validation
def validate(v, route_labels):
    """The validated block; ``route_labels``: the labels of the route in order. A label must be
    a pass of the route and not its first; a wait is seconds in [0, 1e7]."""
    if not isinstance(v, dict):
        raise ValueError(f'{WHERE} must be an object or null')
    extra = sorted(set(v) - set(KEYS))
    if extra:
        raise ValueError(f'{WHERE} has unknown keys {extra}; allowed: {list(KEYS)}')
    prov = v.get('provenance')
    if not isinstance(prov, str) or not prov.strip():
        raise ValueError(f'{WHERE}.provenance must be given (a non-empty text)')
    waits = v.get('wait_before_s')
    if not isinstance(waits, dict) or not waits:
        raise ValueError(f'{WHERE}.wait_before_s must be an object of route labels and seconds '
                         '(at least one pass)')
    labels = list(route_labels)
    for lab, s in waits.items():
        if lab not in labels:
            raise ValueError(f'{WHERE}.wait_before_s must name passes of the route: {lab!r} is '
                             'not in the route')
        if lab == labels[0]:
            raise ValueError(f'{WHERE}.wait_before_s cannot name the first pass of the route '
                             f'({lab!r}): it enters at tribology.strip_entry_temperature_k')
        if (isinstance(s, bool) or not isinstance(s, (int, float)) or not math.isfinite(s)
                or not 0 <= s <= MAX_WAIT_S):
            raise ValueError(f'{WHERE}.wait_before_s[{lab!r}] must be seconds from 0 to '
                             f'{MAX_WAIT_S:g} (0: straight on)')
    return {'wait_before_s': {lab: float(waits[lab]) for lab in labels if lab in waits},
            'provenance': prov}


# ============================================================================== words
def _g(x):
    from . import setup_check as sc
    return sc._g(x)


def temperature_words(k):
    """A temperature as the set-up table shows it (°C, three significant figures)."""
    return f'{_g(k - C_TO_K)} °C'


def wait_words(s):
    if s == 0:
        return 'with no wait'
    if s >= 3600:
        return f'after {_g(s / 3600)} h'
    if s >= 60:
        return f'after {_g(s / 60)} min'
    return f'after {_g(s)} s'


def short_name(p):
    """The pass code of a route pass ('F2') when its label has one, else its plain name."""
    from . import setup_check as sc
    code = (p['label'] or '').split(' ')[0]
    return code if sc._PASS_CODE.match(code) else sc.route_pass_name(p)


# ============================================================================== the chain
def _missing(case):
    w = case.get('width_model') or {}
    out = []
    if w.get('coil_thermal') is None:
        out.append('coil_thermal')
    elif w['coil_thermal'].get('interlayer_gap_m') is None:
        out.append('gap')
    if w.get('coil') is None:
        out.append('coil')
    return out


def _needs(keys):
    return [{'key': NEEDS[k][0], 'name': NEEDS[k][1]} for k in keys]


def exactness(case):
    trib = case.get('tribology') or {}
    rt = (case.get('hardening') or {}).get('rate_temperature') or {}
    return (APPROXIMATE if trib.get('use_computed_heat_partition')
            or rt.get('use_rate_temperature') else EXACT)


def _coil_inputs(case):
    w = case['width_model']
    ct, coil = w['coil_thermal'], w['coil']
    return {'surface_htc_w_m2k': ct['surface_htc_w_m2k'],
            'ambient_temperature_k': ct['ambient_temperature_k'],
            'strip_conductivity_w_mk': ct['strip_conductivity_w_mk'],
            'interlayer_gap_m': ct['interlayer_gap_m'], 'gap_medium': ct['gap_medium'],
            'inner_radius_m': coil['inner_radius_m'], 'outer_radius_m': coil['outer_radius_m'],
            'width_m': case['pass']['width_m'],
            'source': 'entered: width_model.coil_thermal (' + ct['provenance'] + ') and '
                      'width_model.coil; the width of the pass under study'}


def cooling_fraction(case, h, wait_s):
    """theta of the coil wound at gauge ``h`` after ``wait_s``: mean, hottest point (the core
    side at mid width while the coil cools), coldest point and outer surface at mid width, as
    fractions of the excess over the surroundings (1 at winding)."""
    from . import band_width as bw
    gap = case['width_model']['coil_thermal']['interlayer_gap_m']
    cf = bw.coil_cooling_fractions(case, h, [wait_s], gap)
    r = cf['cooling']['rows'][0]
    return {'mean': r['mean'], 'hottest': r['hottest'], 'coldest': r['coldest'],
            'outer_surface_mid_width': r['outer_surface_mid_width'],
            'k_radial_w_mk': cf['k_radial_w_mk'], 'k_axial_w_mk': cf['k_axial_w_mk'],
            'k_gap_basis': cf['k_gap_basis']}


def _heating_rows(result):
    heat = ((result.get('process') or {}).get('heating') or {}) if isinstance(
        result.get('process'), dict) else {}
    rows = heat.get('schedule') if isinstance(heat, dict) else None
    return {r['label']: r for r in rows or [] if isinstance(r, dict) and 'label' in r}


def _rise(row):
    """(rise in K, None) or (None, reason) of one heating row."""
    if row is None:
        return None, 'no heating row for this pass'
    if row.get('rejected'):
        return None, f'its heating was not computed: {row["rejected"]}'
    if row.get('strip_temperature_rise_k') is None or row.get('entry_temperature_k') is None:
        return None, 'no strip temperature rise for this pass'
    return row['strip_temperature_rise_k'], None


def chain(case, result, route_passes, last_label=None, proposal=False):
    """The block ``setup_check.between_passes`` (formed only when the input is entered).
    ``route_passes``: the route (``setup_check.route``) in rolling order; ``last_label``: the
    final checked pass (the published limits); ``proposal``: True when the table checks the
    recipe's proposal (the waits apply to the route you entered, O12)."""
    bp = case['setup_check']['between_passes']
    waits = bp['wait_before_s']
    out = {'status': 'COMPUTED', 'not_supplied': False, 'statement': STATEMENT,
           'provenance': bp['provenance'], 'wait_before_s': dict(waits),
           'entry_value': ENTRY_VALUE}
    trib = case.get('tribology') or {}
    entered = trib.get('strip_entry_temperature_k')
    if proposal:
        out.update(status='NOT_APPLIED_TO_THE_PROPOSAL', sentences=[PROPOSAL_WORDS],
                   passes=[], basis=list(BASIS))
        return out
    miss = _missing(case)
    heat = _heating_rows(result)
    if entered is None or not heat:
        miss.append('heating')
    if miss:
        needs = _needs(miss)
        out.update(status='NOT_COMPUTED_NEEDS_INPUT', missing=needs, passes=[],
                   basis=list(BASIS),
                   sentences=['The waits between the passes are not used: they need '
                              + '; '.join(f'{n["name"]} ({n["key"]})' for n in needs)
                              + '. Every pass enters at the strip temperature you entered.'])
        return out
    ta = case['width_model']['coil_thermal']['ambient_temperature_k']
    ex = exactness(case)
    rows, sentences = [], []
    prev, prev_out, stopped = None, None, None
    for i, p in enumerate(route_passes):
        lab = p['label']
        wait = waits.get(lab)
        rise, why = _rise(heat.get(lab))
        e = {'label': lab, 'pass_name': short_name(p), 'wait_s': wait,
             'entered_entry_k': entered, 'source': 'entered', 'reason': None,
             'entry_temperature_k': entered, 'entry_temperature_hottest_k': entered,
             'entry_temperature_outer_surface_k': entered, 'offset_k': 0.0,
             'exit_temperature_k': None, 'fraction_left': None}
        if i == 0:
            e['reason'] = 'the first pass of the route: the entered entry temperature'
        elif stopped is not None:
            e['reason'] = stopped
        elif wait is None:
            e['reason'] = 'no wait entered: the entered entry temperature'
        else:
            theta = cooling_fraction(case, prev['src']['exit_thickness_m'], wait)
            d = prev_out - ta
            hot = theta['hottest'] if d >= 0 else theta['coldest']
            t_in = ta + theta['mean'] * d
            e.update(source='chain', entry_temperature_k=t_in,
                     entry_temperature_hottest_k=max(ta + theta['hottest'] * d,
                                                     ta + theta['coldest'] * d),
                     entry_temperature_outer_surface_k=ta + theta['outer_surface_mid_width'] * d,
                     offset_k=t_in - entered,
                     fraction_left={'mean': theta['mean'], 'hottest': hot},
                     coil_of=prev['label'],
                     coil_gauge_m=prev['src']['exit_thickness_m'],
                     reason=f'the coil of {short_name(prev)} cooled {wait_words(wait)}')
        if rise is not None:
            e['exit_temperature_k'] = e['entry_temperature_k'] + rise
            e['strip_temperature_rise_k'] = rise
        elif stopped is None:
            # the chain stops here: later passes enter at the entered value, with the reason
            stopped = (f'the chain stopped at {short_name(p)} ({why}): the entered entry '
                       'temperature')
            e['exit_reason'] = why
        if e['source'] == 'chain':
            s = (f'{e["pass_name"]} enters at {temperature_words(e["entry_temperature_k"])} '
                 f'{wait_words(wait)} (hottest point '
                 f'{temperature_words(e["entry_temperature_hottest_k"])})')
            s += (f' and leaves at {temperature_words(e["exit_temperature_k"])}.'
                  if e['exit_temperature_k'] is not None else '; its exit is not computed.')
            e['sentence'] = s
            sentences.append(s)
        rows.append(e)
        prev, prev_out = p, e['exit_temperature_k']
    out['passes'] = rows
    out['exactness'] = ex
    out['exactness_sentence'] = APPROXIMATE_WORDS if ex == APPROXIMATE else EXACT_WORDS
    out['coil_inputs'] = _coil_inputs(case)
    out['basis'] = list(BASIS)
    tc = result.get('thermal_check') if isinstance(result.get('thermal_check'), dict) else {}
    last = next((e for e in rows if e['label'] == last_label), None)
    limits = []
    if tc.get('battery_coil_limits_apply') and last is not None:
        limits = _limits(last)
        sentences += [x['sentence'] for x in limits if x.get('sentence')]
        sentences.append(REFERENCE_10H)
        out['reference'] = REFERENCE_10H
    out['limits'] = limits
    if not any(e['source'] == 'chain' for e in rows):
        sentences.append('No pass enters after a wait: every pass enters at the strip '
                         'temperature you entered.')
    if ex == APPROXIMATE:
        sentences.append(APPROXIMATE_WORDS)
    sentences.append(STATEMENT)
    out['sentences'] = sentences
    return out


def _limits(last):
    """The published battery-foil limits on the final checked pass (the one rule,
    ``band_products.exceeds_published_maximum``, in °C)."""
    out = []
    for key, lim, quantity, field in LIMITS:
        v = last.get(field)
        row = {'limit': key, 'quantity': quantity, 'label': last['label'],
               'limit_k': lim.high + C_TO_K, 'source': list(lim.sources),
               'source_words': lim.note,
               'value_k': v}
        if v is None:
            row.update(verdict='NOT_COMPUTED', room_k=None, sentence=None)
        else:
            above = bpr.exceeds_published_maximum(v - C_TO_K, lim.high)
            row.update(verdict='ABOVE' if above else 'WITHIN', room_k=row['limit_k'] - v)
        out.append(row)
    by = {r['limit']: r for r in out}
    name = last['pass_name']
    ent, hot, lv, l90 = (by['entering_final_pass'], by['entering_final_pass_hottest'],
                         by['leaving_final_pass'], by['elongation_decay_above'])
    # the limit words come from the limit records, so the sentences follow the records
    ent['sentence'] = (f'{name} enters at {temperature_words(ent["value_k"])} (hottest point '
                       f'{temperature_words(hot["value_k"])}) against the published '
                       f'{temperature_words(ent["limit_k"])} entering the final pass: '
                       f'{_verdict(ent, hot)}.')
    if lv['value_k'] is not None:
        lv['sentence'] = (f'{name} leaves at {temperature_words(lv["value_k"])} against the '
                          f'published {temperature_words(lv["limit_k"])} leaving the final pass: '
                          f'{_verdict(lv)}'
                          + (f'; above {temperature_words(l90["limit_k"])}, where elongation '
                             'decays.' if l90['verdict'] == 'ABOVE' else '.'))
    return out


def _verdict(*rows):
    vs = [r['verdict'] for r in rows]
    if all(v == 'WITHIN' for v in vs):
        return 'within'
    if all(v == 'ABOVE' for v in vs):
        return 'above'
    return 'within for the mean, above at the hottest point'


def block(case, result, route_passes, last_label=None, proposal=False):
    """``chain`` inside its own guard (L6): an error is the block's FAILED status; every pass
    then enters at the entered value, as today."""
    try:
        return chain(case, result, route_passes, last_label, proposal)
    except bproc.SECTION_ERRORS as exc:
        return dict(bproc.failed(WHERE, exc), passes=[], sentences=[])


def offsets(blk):
    """``{label: offset_k}`` of the passes that enter after a wait (the chain's source)."""
    if not isinstance(blk, dict) or blk.get('status') != 'COMPUTED':
        return {}
    return {e['label']: e['offset_k'] for e in blk.get('passes') or []
            if e.get('source') == 'chain'}
