"""Set-up check (SPEC24 package 4): the reject table per pass, filled from what exists.

For a product, a route and a mill, per checked pass, every reject class of the product's register
(``reject_register.register``) as one row: the value the engine already computes, the limit and
where it comes from, the margin and a status from the register's vocabulary
(``reject_register.ROW_STATUSES``). Classes the tool has no model for, classes set before or
after rolling and classes of a doubled last pass are rows too, with their own status, never left
out. No new physics: every value is read from a result section ``diagnose`` has already
computed (one exception, stated: the critical ridge height of the coil for the pass under study,
from ``strip_shape.coil_ridge_buildup`` with the same arguments the gauge trend uses, because the
gauge trend is not computed on the set-up path).

No verdict. Nothing sums rows into "pass" or "fail"; the smallest margin may be named, never as a
verdict on the pass. Where the engine has two estimates (the two tension-feedback levels of the
roll model; the critical chatter speed with and without the roll-gap damping heuristic; the roll
force of the roll-gap model and the screw load of the roll model) both are in the row and the
status says when they disagree.

Margin (SPEC24 R.5): for a maximum ``limit - value``, for a minimum ``value - limit``, for a
two-sided window the smaller of the two; ``margin_fraction = margin / |limit|`` (the limit end
that gives the smaller margin), and a zero limit gives no fraction
(``margin_fraction_status: 'LIMIT_IS_ZERO'``, L1). A value AT a limit is within it: a relative
tie tolerance of 1e-9 (``TIE_REL``), a published temperature maximum through
``band_products.exceeds_published_maximum``. Temperatures are kept in kelvin (R2); their margin
fraction is over the limit in kelvin.

Which passes: the route (``route_labels`` or, when null, the chain rule of SPEC24 R.5: schedule
rows from the first, each starting at the previous row's exit gauge, relative 1e-9; an empty
schedule gives the case pass alone), less a doubled last pass (decision 2). Per pass the classes
the engine computes for every pass; the classes it computes for the pass under study only (the
roll stack, the shape, the troughs, the coil) carry the case pass's value on that pass, and on
every other checked pass the value of that pass's own sub-state (SPEC24 package 5,
``per_pass_states``: the pass as the pass under study of its own sub-case on the lean set-up
path; a failed state gives not-assessable rows, never another pass's number), or
``CASE_PASS_ONLY`` with ``per_pass: 'case_pass_only'``. The coil ridge height, the coil build
and the trough threshold come from the pass's own state, never from the gauge trend (not
computed on the set-up path, SPEC24 A5), so the section is the same on both paths.

Product targets and the missing comparisons (SPEC24 package 6): the product's tolerance and
flatness classes from the catalogue (confirmed or overridden under ``setup_check.targets``); per
checked pass the gauge-tolerance budget (``setup_check.gauge_tolerance``: each pass's gauge
elasticities from its own force derivatives times the stated disturbance sizes, carried from
pass to pass, with the gap open and with the work rolls touching outside the strip) and the
flatness of the roll model (``setup_check.flatness``); on the last checked pass both against
the product's limits, on earlier passes the value only. The arithmetic is in
``physicroll/setup_targets.py``.

Errors (L6): ``section`` is called inside its own guard in ``diagnose`` (an error makes the
section ``FAILED`` and the rest of the result stands); an error inside one row makes that row
``NOT_ASSESSABLE`` with the error as its reason."""
import copy
import json
import math
import multiprocessing
import os
import re
import warnings
from concurrent.futures import ProcessPoolExecutor

from . import band_process as bproc
from . import band_roll_stack as brs
from . import band_products as bpr
from . import band_signatures as bsig
from . import band_width as bw
from . import between_passes
from . import doubled_pack
from . import exit_temperature
from . import recipe_rules
from . import reject_register as rr
from . import run_stage
from . import setup_targets as stg
from . import strip_shape as ss
from . import thin_gauge
from .foil_bite import LARGE_SLIP_FLAG, large_slip

STATUS = 'SET_UP_CHECK_SCREENING_NOT_A_VERDICT'
SECTION = 'setup_check'
KEYS = ('product', 'route_labels', 'targets', 'disturbances', 'per_pass', 'per_pass_workers',
        'sensitivity', 'along_coil', 'provenance', 'recipe', 'doubled_inputs',
        'between_passes',       # SPEC30 package 6 (kept only when entered, R3)
        'stock',                # issue 95 rank 5 (kept only when a value is entered)
        'handling',             # issue 95 rank 7 (kept only when a value is entered)
        'after_mill',           # issue 95 rank 9 (kept only when a value is entered)
        'measured_strength')    # issue 88 (kept only when a value is entered)
# SPEC24 package 5: 'all' (default), 'case_pass_only' or a list of route labels (the passes
# whose own sub-state is computed; the others read CASE_PASS_ONLY)
PER_PASS = ('all', 'case_pass_only')
MAX_WORKERS = 8
DEFAULT_WORKERS = 4       # [D, SPEC24: analyst choice] min(4, cpu count): the brief's pool size
MAX_ROUTE_PASSES = 12
CHAIN_REL_TOL = 1e-9      # as foil_gauge._pass_chain (formed without a division, L1)
TIE_REL = 1e-9            # [D, SPEC24: analyst choice] a value at a limit is within it (L11)
CASE_PASS_LABEL = 'case pass'
SCOPE_WORDS = ('SINGLE_STAND_SCREEN',) + bpr.SCOPE_STATUSES
MODEL_RANGE = ('INSIDE_MODEL_RANGE', 'OUTSIDE_MODEL_RANGE_RESULT_DOUBTFUL')
MARGIN_STATUSES = ('WITHIN_LIMIT', 'OUTSIDE_LIMIT', 'WITHIN_FOR_EVERY_ESTIMATE',
                   'OUTSIDE_FOR_EVERY_ESTIMATE', 'DEPENDS_ON_THE_ESTIMATE',
                   # SPEC26 package 2 review: a row whose status differs between the two ends
                   # of the friction a logged force allows (ordered as a row that depends on
                   # an estimate: by its smaller room; never named "outside")
                   'DEPENDS_ON_THE_FRICTION_RANGE')
OUTSIDE_STATUSES = ('OUTSIDE_LIMIT', 'OUTSIDE_FOR_EVERY_ESTIMATE')
NO_CRITICAL_SPEED = 'NO_CRITICAL_SPEED_IN_SCAN'
FOIL_MODELS = ('experimental_mattress', 'reduced_half_space')    # a sweep row's bite_model
SPEED_SCAN_M_S = (0.05, 60.0)     # the chatter scan of band_diagnosis (SPEED_SCAN_M_S)

CHECKED_FLAG = 'SET_UP_CHECKED'
OUTSIDE_FLAG = 'SET_UP_OUTSIDE_A_LIMIT'
DEPENDS_FLAG = 'SET_UP_DEPENDS_ON_UNKNOWN_ESTIMATE'
DOUBTFUL_FLAG = 'PASS_OUTSIDE_MODEL_RANGE_DOUBTFUL'
SCOPE_FLAG = 'PRODUCT_USUALLY_ROLLED_OUTSIDE_THE_TOOL_RANGE'
DOUBLED_FLAG = 'LAST_PASS_DOUBLED_NOT_CHECKED'
ALONG_COIL_FLAG = 'ALONG_COIL_CHECKED'       # SPEC25 package 2 (coil_course.FLAG)
TOP_FLAGS = (CHECKED_FLAG, OUTSIDE_FLAG, DEPENDS_FLAG, DOUBTFUL_FLAG, SCOPE_FLAG, DOUBLED_FLAG,
             ALONG_COIL_FLAG)

DOUBTFUL_SUFFIX = ' (the roll-gap model is outside its range on this pass)'
NOT_A_VERDICT = ('A margin from a screening model against a literature or entered limit, not a '
                 'verdict: nothing here says whether a product is rejected.')
BASIS = (
    'Rows from results the engine already computes (no new physics); the classes and their '
    'treatments from the reject register of the product.',
    'Margin: maximum limit - value, minimum value - limit, window the smaller of the two; the '
    'fraction is the margin over the limit (none for a zero limit). A value at a limit is within '
    'it (relative tie 1e-9 [D, SPEC24: analyst choice]; a published temperature maximum by the '
    'one rule of the catalogue). A temperature has no ratio scale: its margin is in kelvin only, '
    'with no fraction, and the temperature closest to its limit is named apart by that margin.',
    'Where the limit comes from (limit_origin): entered (the mill data sheet, the flash point), '
    'published (a standard, a catalogue limit, a published screen band; the herringbone band, our '
    'reading of one laboratory series, is counted here), computed (a result of '
    'the tool\'s own models: critical chatter speed, kiss onset, trough threshold, critical '
    'ridge height) or set by the tool (the skidding threshold). The smallest margin is named '
    'only among entered and published limits; rows against a computed or tool-set limit are '
    'listed apart as the closest to a limit the tool computes itself.',
    'Chatter rows read the engine\'s own reliability: an onset frequency above the span-wave '
    'limit (the case pass\'s reliability statement, or the per-pass rows by the same rule) '
    'makes the row not assessable; a scan unstable already at its lowest speed is outside.',
    'Two estimates are shown together: within for each, outside for each, or depending on the '
    'estimate when the limit lies between them.',
    'Mill-limit rows copy the margins of the mill-limit check; where a class has several checks '
    '(power against the speed curve and the roll power, the reel tension minimum and maximum, '
    'roll and strip speed) the row shows the check with the smallest margin fraction.',
    'Chatter: the operating exit speed against the critical exit speed with and without the '
    'roll-gap damping heuristic; a scan stable up to 60 m/s counts as within for that estimate, '
    'a scan unstable already at 0.05 m/s as outside (each scan carries its status).',
    'Herringbone: the pass reduction against the 0.40 / 0.45 bands, our reading of one laboratory '
    'series, applied by the tool to Al-Mg alloys with 2 % Mg or more; skidding: the forward slip against the 0.005 analyst '
    'threshold of the screen.',
    'Compared only where the limit applies: the herringbone band for an Al-Mg alloy with '
    '2 % Mg or more (5xxx series; the tool\'s own scope); the minimum tensile strength with a tensile strength '
    'entered (else the flow stress of the pass is shown beside it, not compared); skidding where '
    'the foil roll-gap model does not mark its forward slip as too large (above 0.15 at '
    '100 µm exit gauge and thicker, rising to 0.25 at 23 µm and thinner, the slip a producer '
    'plans with).',
    'The pass under study carries the roll stack, shape, trough and coil values; the other '
    'passes read "computed for the pass under study only" for those classes. The coil ridge '
    'height is computed for the pass under study only, with the coil sizes entered for the case '
    '(the same call as the gauge trend).',
    'A pass whose roll-gap model gave no result, or whose foil-model force lies outside the '
    'range reported for battery-foil passes, is marked doubtful; its rows stay.',
)
LIMITATIONS = (
    'The table compares model values with literature or entered limits; neither is a plant '
    'measurement.',
    'Classes set before or after rolling, and classes without a model, are listed with that '
    'status; the tool says nothing either way about them.',
    'The doubled pass is not checked; a product whose last pass is doubled is checked up to the '
    'pass before it.',
    'The gauge budget is the gauge variation the model expects from the stated disturbances '
    'at a held setting, linear about the operating point; it is not a prediction of the '
    'mill\'s gauge performance. Only two disturbance sizes have a typical value in the '
    'tool\'s sources (hardness 2 %, foil stock 5 %); the others are yours to enter.',
    'Flatness is the low-order shape of the roll model at the bending in use plus the steady '
    'heat stripes, in the mill under tension; a limit given as a wave height, a sag or after '
    'levelling is not compared (no sourced conversion from I-units).',
)
FLATNESS_BASIS = (
    'Per roll-model level, the largest in-mill I-units of the low-order shape at the bending in '
    'use (the order-0 to order-2 fit on the zones or slices) plus the largest I-units of the '
    'steady heat stripes with tension feedback: the sum of the two peaks, an upper bound on the '
    'peak of their sum (the two are computed on different grids).',
    'Compared with a product limit in I-units on the last checked pass when it is measured in '
    'the mill, on-line under tension, off-line without levelling or without a stated '
    'condition (each said in the row); a limit after tension levelling, a wave height, a sag '
    'or a count of waves is not compared [open point O6: no conversion is built].',
)


# ============================================================================== validation
def _text(key, v):
    if not isinstance(v, str) or not v.strip():
        raise ValueError(f'setup_check.{key} must be a non-empty text')
    return v


def validate(section, case):
    """Strict keys; defaults applied. ``case`` is the validated case so far (material and
    schedule). Messages read "setup_check.<key> must be ..."."""
    if not isinstance(section, dict):
        raise ValueError('setup_check must be an object or null')
    extra = sorted(set(section) - set(KEYS))
    if extra:
        raise ValueError(f'setup_check has unknown keys {extra}; allowed: {list(KEYS)}')
    if 'provenance' not in section:
        raise ValueError('setup_check.provenance must be given (a non-empty text)')
    out = {'provenance': _text('provenance', section['provenance'])}
    prod = section.get('product')
    if prod is not None:
        if not isinstance(prod, str):
            raise ValueError('setup_check.product must be a catalogue product id or null')
        try:
            bpr.product(prod)
        except ValueError as exc:
            raise ValueError(f'setup_check.product must be a catalogue product id: {exc}') \
                from exc
    elif case['material'].get('product') is None:
        raise ValueError('setup_check needs a product: set material.product or '
                         'setup_check.product')
    out['product'] = prod
    out['route_labels'] = _route_labels(section.get('route_labels'), case.get('schedule') or [])
    # SPEC24 package 6: the product targets and the disturbance sizes of the gauge budget
    out['targets'] = stg.validate_targets(section.get('targets'),
                                          prod or case['material'].get('product'))
    out['disturbances'] = stg.validate_disturbances(section.get('disturbances'))
    # SPEC24 package 7: Part B (null = not run)
    from . import setup_sensitivity
    out['sensitivity'] = setup_sensitivity.validate(
        section.get('sensitivity'), _route_label_list(out['route_labels'],
                                                      case.get('schedule') or []))
    # SPEC25 package 2: along the coil (null = the block is not supplied)
    from . import coil_course
    out['along_coil'] = coil_course.validate(
        section.get('along_coil'), _route_label_list(out['route_labels'],
                                                     case.get('schedule') or []))
    out['per_pass'] = _per_pass(section.get('per_pass', 'all'), out['route_labels'],
                                case.get('schedule') or [])
    w = section.get('per_pass_workers')
    if w is not None and (isinstance(w, bool) or not isinstance(w, int)
                          or not 1 <= w <= MAX_WORKERS):
        raise ValueError(f'setup_check.per_pass_workers must be null or a whole number from 1 '
                         f'to {MAX_WORKERS} (the processes that compute the passes)')
    out['per_pass_workers'] = w
    # SPEC27 package 2: the recipe, kept in the validated case only when entered (R5)
    if section.get('recipe') is not None:
        from . import recipe_search
        out['recipe'] = recipe_search.validate(section['recipe'], case)
    # SPEC29 package 14: the inputs of the doubled-pass rules, kept only when entered (R3)
    if section.get('doubled_inputs') is not None:
        out['doubled_inputs'] = thin_gauge.validate_doubled_inputs(section['doubled_inputs'])
    # SPEC30 package 6: the waits between the passes, kept only when entered (R3)
    if section.get('between_passes') is not None:
        out['between_passes'] = between_passes.validate(
            section['between_passes'], _route_label_list(out['route_labels'],
                                                         case.get('schedule') or []))
    # issue 95 rank 5: the stock and its edge trim, kept only when a value is entered (R3)
    if section.get('stock') is not None:
        from . import break_indicators
        stock = break_indicators.validate_stock(section['stock'])
        if stock is not None:
            out['stock'] = stock
    # issue 95 rank 7: the handling time between coils, kept only when a value is entered (R3)
    if section.get('handling') is not None:
        from . import output_energy
        handling = output_energy.validate_handling(section['handling'])
        if handling is not None:
            out['handling'] = handling
    # issue 95 rank 9: corona, storage and the final anneal, kept only when a value is entered (R3)
    if section.get('after_mill') is not None:
        from . import after_mill
        after = after_mill.validate_inputs(section['after_mill'])
        if after is not None:
            out['after_mill'] = after
    # issue 88: the tensile strength of the rolled strip, kept only when entered (R3)
    if section.get('measured_strength') is not None:
        strength = _measured_strength(section['measured_strength'])
        if strength is not None:
            out['measured_strength'] = strength
    return out


def _measured_strength(v):
    w = 'setup_check.measured_strength'
    if not isinstance(v, dict):
        raise ValueError(f'{w} must be an object or null')
    extra = sorted(set(v) - {'tensile_strength_pa', 'provenance'})
    if extra:
        raise ValueError(f'{w} has unknown keys {extra}; allowed: '
                         "['tensile_strength_pa', 'provenance']")
    rm = v.get('tensile_strength_pa')
    if rm is None:
        return None
    if not bproc._is_num(rm) or not 0 < rm <= bpr.MAX_FLOW_STRESS_PA:
        raise ValueError(f'{w}.tensile_strength_pa must be null or a strength above 0, up to '
                         f'{bpr.MAX_FLOW_STRESS_PA:g} Pa')
    return {'tensile_strength_pa': float(rm),
            'provenance': _text('measured_strength.provenance', v.get('provenance'))}


def _route_label_list(route_labels, schedule):
    """The labels of the route (SPEC24 R.5) from the validated route labels and schedule."""
    if route_labels is not None:
        return list(route_labels)
    if not schedule:
        return [CASE_PASS_LABEL]
    labels = [schedule[0]['label']]
    for prev, r in zip(schedule, schedule[1:]):
        if not _same_gauge(r['entry_thickness_m'], prev['exit_thickness_m']):
            break
        labels.append(r['label'])
    return labels


def _per_pass(pp, route_labels, schedule):
    if isinstance(pp, str) and pp in PER_PASS:
        return pp
    if not isinstance(pp, list) or not pp or not all(isinstance(x, str) for x in pp):
        raise ValueError(f'setup_check.per_pass must be one of {list(PER_PASS)} or a list of '
                         'labels of the route (the passes computed on their own)')
    if len(set(pp)) != len(pp):
        raise ValueError('setup_check.per_pass must name each pass once (a label is repeated)')
    labels = _route_label_list(route_labels, schedule)
    for x in pp:
        if x not in labels:
            raise ValueError(f'setup_check.per_pass must name passes of the route: {x!r} is not '
                             'in the route')
    return list(pp)


def _same_gauge(a, b):
    return abs(a - b) <= CHAIN_REL_TOL * max(abs(a), abs(b))


def _route_labels(labels, schedule):
    if labels is None:
        return None
    if (not isinstance(labels, list) or not 1 <= len(labels) <= MAX_ROUTE_PASSES
            or not all(isinstance(x, str) for x in labels)):
        raise ValueError(f'setup_check.route_labels must be null or a list of 1 to '
                         f'{MAX_ROUTE_PASSES} schedule labels')
    if len(set(labels)) != len(labels):
        raise ValueError('setup_check.route_labels must be distinct (a label is repeated)')
    rows = {r['label']: r for r in schedule}
    for x in labels:
        if x not in rows:
            raise ValueError(f'setup_check.route_labels must name schedule rows: {x!r} is not '
                             'a schedule label')
    for a, b in zip(labels, labels[1:]):
        if not _same_gauge(rows[b]['entry_thickness_m'], rows[a]['exit_thickness_m']):
            raise ValueError(f'setup_check.route_labels must chain: {b!r} does not start at '
                             f'the exit gauge of {a!r}')
    return list(labels)


# ============================================================================== route
def route(case, sc):
    """The route (SPEC24 R.5): list of pass dicts (label, row_index, src, is_case_pass) and the
    labels left out, with the rule used. ``row_index`` 0 is the case pass alone (empty
    schedule), i >= 1 the schedule row i-1 (the convention of the mill-limit and thermal
    checks)."""
    sched = case.get('schedule') or []
    if not sched:
        return ([{'label': CASE_PASS_LABEL, 'row_index': 0, 'src': case['pass'],
                  'is_case_pass': True}], [], 'no schedule: the route is the pass under study '
                                                 'alone')
    idx = {r['label']: i for i, r in enumerate(sched)}
    if sc['route_labels'] is not None:
        labels, rule = sc['route_labels'], 'the route as entered (setup_check.route_labels)'
    else:
        labels = [sched[0]['label']]
        for r in sched[1:]:
            if not _same_gauge(r['entry_thickness_m'], sched[idx[labels[-1]]]['exit_thickness_m']):
                break
            labels.append(r['label'])
        rule = ('schedule rows in order from the first, each starting at the exit gauge of the '
                'one before (relative 1e-9); the route ends at the first row that does not')
    passes = [{'label': x, 'row_index': idx[x] + 1, 'src': sched[idx[x]],
               'is_case_pass': bw.is_case_pass(case, sched[idx[x]])} for x in labels]
    left = [r['label'] for r in sched if r['label'] not in labels]
    return passes, left, rule


# ============================================================================== numbers
def _g(x):
    """Three significant figures at any size, never an exponent (L11, L17): as many decimals
    as the size of the value needs, trailing zeros and a bare point removed; exact zero is
    '0' and a minus zero never appears (SPEC25 package 1 review: the earlier form printed
    '0.' or '-0.' below 1e-6 and dropped digits below 1e-4)."""
    if x == 0:
        return '0'
    d = 2 - math.floor(math.log10(abs(x)))
    if d <= 0:
        s = f'{round(x, d):.0f}'
    else:
        s = f'{x:.{d}f}'
        if '.' in s:
            s = s.rstrip('0').rstrip('.')
    return '0' if s in ('-0', '0') else s


def q(value, unit):
    """A value with its unit in plant words (3 significant digits)."""
    if value is None:
        return 'no value'
    v = value
    if unit == 'N':
        return f'{_g(v / 1e6)} MN' if abs(v) >= 1e6 else f'{_g(v / 1e3)} kN'
    if unit == 'N per chock':
        return f'{_g(v / 1e3)} kN per chock'
    if unit == 'N m':
        return f'{_g(v / 1e3)} kN m' if abs(v) >= 1e3 else f'{_g(v)} N m'
    if unit == 'W':
        return f'{_g(v / 1e3)} kW'
    if unit == 'K':
        return f'{_g(v - 273.15)} °C'
    if unit == 'K difference':
        return f'{_g(v)} K'
    if unit == 'm':
        return f'{_g(v * 1e3)} mm' if abs(v) >= 1e-3 else f'{_g(v * 1e6)} µm'
    if unit == 'Pa':
        return f'{_g(v / 1e6)} MPa' if abs(v) >= 1e5 else f'{_g(v / 1e3)} kPa'
    if unit == 'N/m':
        return f'{_g(v / 1e6)} kN/mm'
    if unit == 'fraction':
        return f'{_g(100 * v)} %'
    if unit == 'points':
        return f'{_g(100 * v)} percentage points'
    if unit == 'm/s':
        return f'{_g(v)} m/s'
    if unit == '1/m^2':
        return f'{_g(v)} per m²'
    if unit == 'wraps':                  # the unit code of an input; the turns of a coil are laps
        return f'{_g(v)} laps'
    return f'{_g(v)} {unit}'


def _diff_unit(unit):
    return {'K': 'K difference', 'fraction': 'points'}.get(unit, unit)


def _pct(f):
    return f'{_g(100 * f)} %'


def margin_of(value, limit, kind):
    """(margin, fraction, fraction_status, reference end) for one value against one limit:
    ``kind`` 'maximum', 'minimum' or 'window' (``limit`` a (low, high) pair)."""
    if kind == 'maximum':
        m, ref = limit - value, limit
    elif kind == 'minimum':
        m, ref = value - limit, limit
    elif kind == 'window':
        lo, hi = limit
        a, b = value - lo, hi - value
        m, ref = (a, lo) if a <= b else (b, hi)
    else:
        raise ValueError(f'limit kind {kind!r} must be maximum, minimum or window')
    if ref == 0:
        return m, None, 'LIMIT_IS_ZERO', ref
    return m, m / abs(ref), 'COMPUTED', ref


def is_within(margin, ref, temperature_max=None):
    """A value at the limit is within it (relative ``TIE_REL``); a published temperature
    maximum (value, limit) uses the catalogue's one rule."""
    if temperature_max is not None:
        return not bpr.exceeds_published_maximum(*temperature_max)
    return margin >= -TIE_REL * abs(ref)


def judge(estimates, kind):
    """Status and ranges for one or more estimates. Each estimate: dict with ``name``, ``value``
    and ``limit`` (and optionally ``within`` already decided, ``margin`` None for an estimate
    without a number). Returns a dict of the row fields."""
    out = []
    for e in estimates:
        e = dict(e)
        if 'within' not in e:
            m, f, fs, ref = margin_of(e['value'], e['limit'], kind)
            tmax = ((e['value'], e['limit']) if e.get('published_temperature_max') else None)
            e.update(margin=m, margin_fraction=f, margin_fraction_status=fs,
                     within=is_within(m, ref, tmax))
        out.append(e)
    flags = [e['within'] for e in out]
    if len(out) == 1:
        status = 'WITHIN_LIMIT' if flags[0] else 'OUTSIDE_LIMIT'
    elif all(flags):
        status = 'WITHIN_FOR_EVERY_ESTIMATE'
    elif not any(flags):
        status = 'OUTSIDE_FOR_EVERY_ESTIMATE'
    else:
        status = 'DEPENDS_ON_THE_ESTIMATE'
    ms = [e['margin'] for e in out if e.get('margin') is not None]
    fs = [e['margin_fraction'] for e in out if e.get('margin_fraction') is not None]
    res = {'status': status, 'estimates': out if len(out) > 1 else None,
           'margin': min(ms) if ms else None,
           'margin_fraction': min(fs) if fs else None,
           'margin_range': [min(ms), max(ms)] if len(ms) > 1 else None,
           'margin_fraction_range': [min(fs), max(fs)] if len(fs) > 1 else None}
    zero = [e for e in out if e.get('margin_fraction_status') == 'LIMIT_IS_ZERO']
    res['margin_fraction_status'] = ('LIMIT_IS_ZERO' if zero and not fs else
                                     'COMPUTED' if fs else 'NO_MARGIN')
    return res


# ============================================================================== look-ups
def _get(d, *keys):
    for k in keys:
        if not isinstance(d, dict):
            return None
        d = d.get(k)
    return d


def _usable(sec):
    """A result section that ran (not absent, not supplied, failed or not computed)."""
    return (isinstance(sec, dict) and not sec.get('not_supplied')
            and sec.get('status') not in ('FAILED', 'NOT_SUPPLIED'))


def _by_label(items, p):
    """The entry of a per-pass list for a route pass: by label; for the pass under study also
    the case-pass entry (label 'case pass' or row index 0)."""
    items = [x for x in items or [] if isinstance(x, dict)]
    if p['label'] == CASE_PASS_LABEL and p.get('row_index') and any(
            'row_index' in x for x in items):
        # a route row labelled 'case pass' is not the pass under study's entry: by row index
        return next((x for x in items if x.get('row_index') == p['row_index']), None)
    for x in items:
        if x.get('label') == p['label']:
            return x
    if p['is_case_pass']:
        for x in items:
            if x.get('label') == CASE_PASS_LABEL or x.get('row_index') == 0:
                return x
    return None


# the catalogue's read status -> the tag printed beside a source (R4; never upgraded)
READ_TAGS = {'full_text': 'FT', 'excerpt': 'EX', 'abstract_or_snippet': 'AB',
             'vendor_or_trade_page': 'VP', 'memory_unverified': 'from memory',
             'computed': 'computed'}


def _source(standard, sources=(), tag='', note=''):
    return {'standard': standard, 'sources': list(sources),
            'read_tag': READ_TAGS.get(tag, tag), 'note': note}


def _rec_source(recs):
    """Limit source of a register row's catalogue records (first record carries the text)."""
    if not recs:
        return _source('no published limit', (), '', '')
    srcs = []
    for r in recs:
        for s in r['sources']:
            if s not in srcs:
                srcs.append(s)
    return _source(recs[0]['limit_text'], srcs, recs[0]['read_status'] or '',
                   recs[0]['note'])


# ============================================================================== rows
def _blank(reg, scope, label):
    return {'class_id': reg['id'], 'name': reg['name'], 'plain_name': reg['plain_name'],
            'group': reg['group'], 'treatment': reg['treatment'], 'scope': scope,
            'label': label, 'pass_name': '', 'value': None, 'value_unit': '',
            'estimates': None, 'limit_origin': limit_origin(reg),
            'limit': None, 'limit_kind': 'none', 'limit_unit': '',
            'limit_source': _rec_source(reg['limits']), 'margin': None,
            'judged_by': reg['limits'][0]['judged_by'] if reg['limits'] else 'not_stated',
            'margin_fraction': None, 'margin_fraction_status': 'NO_MARGIN',
            'margin_range': None, 'margin_fraction_range': None, 'status': None,
            'sentence': '', 'reason': '', 'arises_in': list(reg['arises_in']),
            'engine_path': list(reg['engine_paths'])}


def _not_assessable(row, reason, engine_reason=''):
    row.update(status='NOT_ASSESSABLE', reason=engine_reason or reason, _why=reason)
    return row


class _Ctx:
    """What every filler reads: the effective case, the result, the pass under study."""

    def __init__(self, case, result, passes):
        self.case, self.result, self.passes = case, result, passes
        self.case_label = next((p['label'] for p in passes if p['is_case_pass']), None)
        self.case_name = next((pass_name(p['label'], p['src']) for p in passes
                               if p['is_case_pass']), None)
        self.sub = False          # True for the context of a pass's own sub-state (package 5)
        self.states = {}
        self.unconverged = []
        self.not_carried = {}
        self.per_pass = 'all'
        self.case_scope = 'case_pass_only'
        # SPEC30 package 6: {label: K} added to every strip temperature of a pass that enters
        # after a wait (setup_check.between_passes); empty without waits
        self.temperature_offset_k = {}


# ---- mill limits
_MILL_QUANTITIES = {
    'mill_force': ('separating_force_n', 'screw_load_from_roll_stack_n'),
    'mill_torque': ('torque_per_work_roll_nm',),
    'mill_power': ('motor_power_w', 'roll_mechanical_power_w'),
    'mill_speed': ('roll_surface_speed_m_s', 'exit_speed_m_s'),
    'reel_tension_entry': ('entry_reel_tension_n',),
    'reel_tension_exit': ('exit_reel_tension_n',),
}
_UNIT_OF = {'N': 'N', 'N*m': 'N m', 'Nm': 'N m', 'W': 'W', 'm/s': 'm/s'}
_MILL_STATUS = {'WITHIN_DECLARED_LIMIT': 'WITHIN_LIMIT',
                'OUTSIDE_DECLARED_LIMIT': 'OUTSIDE_LIMIT',
                'BELOW_DECLARED_MINIMUM': 'OUTSIDE_LIMIT',
                'NOT_EVALUATED_LIMIT_NOT_ENTERED': 'LIMIT_NOT_ENTERED'}
_ESTIMATE_NAMES = {'separating_force_n': 'roll force of the roll-gap model',
                   'screw_load_from_roll_stack_n': 'screw load of the roll model'}


def _unit(u):
    return _UNIT_OF.get(u, u)


def thin_not_used(ctx, p):
    """SPEC29 package 11 (ruling B): the reason when this pass's roll gap is a not-credible
    thin fallback (``foil_regime.thin_fallback_not_used`` of the result read), else None."""
    items = _get(ctx.result, 'foil_regime', 'thin_fallback_not_used') or []
    labels = {p['label']} | ({'case pass'} if p.get('is_case_pass') else set())
    return next((x['reason'] for x in items if isinstance(x, dict) and x.get('label') in labels),
                None)


_ROLL_GAP_MILL_IDS = ('mill_force', 'mill_torque', 'mill_power')


def _fill_mill(ctx, row, p):
    why = thin_not_used(ctx, p) if row['class_id'] in _ROLL_GAP_MILL_IDS else None
    if why:          # SPEC29 package 11 (ruling B): shown, not used
        return _not_assessable(row, 'the roll-gap model gave no usable result for this pass',
                               why)
    ml = ctx.result.get('mill_limits')
    if not _usable(ml):
        row.update(status='LIMIT_NOT_ENTERED', _why='no mill data sheet entered')
        return row
    entry = _by_label(ml.get('passes'), p)
    if entry is None:
        return _not_assessable(row, 'the mill-limit check has no row for this pass')
    quantities = _MILL_QUANTITIES[row['class_id']]
    checks = [c for c in entry.get('checks') or [] if c.get('quantity') in quantities]
    if not checks:
        return _not_assessable(row, 'the mill-limit check has no value for this pass')
    evaluated = [c for c in checks if c.get('status') in ('WITHIN_DECLARED_LIMIT',
                                                          'OUTSIDE_DECLARED_LIMIT',
                                                          'BELOW_DECLARED_MINIMUM')
                 and c.get('value') is not None and c.get('margin') is not None]
    row['checks'] = [{k: c.get(k) for k in ('quantity', 'check', 'value', 'limit', 'unit',
                                            'margin', 'margin_fraction', 'status')}
                     for c in checks]
    if row['class_id'] == 'mill_force' and len(evaluated) == 2:
        est = [{'name': _ESTIMATE_NAMES[c['quantity']], 'value': c['value'],
                'limit': c['limit'], 'margin': c['margin'],
                'margin_fraction': c['margin_fraction'],
                'margin_fraction_status': 'COMPUTED' if c['margin_fraction'] is not None
                else 'LIMIT_IS_ZERO',
                'within': _MILL_STATUS[c['status']] == 'WITHIN_LIMIT'} for c in evaluated]
        row.update(judge(est, 'maximum'))
        row.update(value=min(e['value'] for e in est), value_unit='N', limit=est[0]['limit'],
                   limit_kind='maximum', limit_unit='N',
                   value_range=[min(e['value'] for e in est), max(e['value'] for e in est)])
    elif evaluated:
        c = min(evaluated, key=lambda c: (c['margin_fraction'] if c['margin_fraction']
                                          is not None else math.inf))
        row.update(value=c['value'], value_unit=_unit(c['unit']), limit=c['limit'],
                   limit_kind='minimum' if c['check'] == 'minimum' else 'maximum',
                   limit_unit=_unit(c['unit']), margin=c['margin'],
                   margin_fraction=c['margin_fraction'],
                   margin_fraction_status=('COMPUTED' if c['margin_fraction'] is not None
                                           else 'LIMIT_IS_ZERO'),
                   status=_MILL_STATUS[c['status']], quantity=c['quantity'])
    else:
        c = next((c for c in checks if c.get('value') is not None), checks[0])
        st = _MILL_STATUS.get(c.get('status'))
        row.update(value=c.get('value'), value_unit=_unit(c.get('unit') or ''),
                   quantity=c.get('quantity'))
        if st == 'LIMIT_NOT_ENTERED':
            row.update(status=st, _why='the mill data sheet entered has no value for it')
        else:
            _not_assessable(row, 'the mill-limit check could not evaluate it',
                            c.get('reason') or '')
    row['limit_source'] = _source('the mill limits entered (mill data sheet)', (), 'entered',
                                  ml.get('provenance') or '')
    return row


_OTHER_PRODUCT = ('the tool looked up this limit for the product entered under What are you '
                  'rolling, not for the product of this check')


# ---- chatter
def _fill_chatter(ctx, row, p):
    why = thin_not_used(ctx, p)
    if why:          # SPEC29 package 11 (ruling B): shown, not used
        return _not_assessable(row, 'the roll-gap model gave no usable result for this pass, '
                                    'so there is no critical speed', why)
    u = p['src']['exit_speed_m_s']
    est = []
    if p['row_index'] == 0:
        ch = ctx.result.get('chatter')
        if not _usable(ch) or 'with_bite_damping' not in ch:
            return _not_assessable(row, 'the chatter screen did not run for this pass')
        pairs = [('estimate with the roll-gap damping heuristic', ch['with_bite_damping']),
                 ('estimate without the roll-gap damping heuristic', ch['without_bite_damping'])]
        for name, d in pairs:
            est.append((name, d.get('critical_exit_speed_m_s'), d.get('critical_status')))
        reliability = ch.get('reliability')
        outside_scan = ch.get('operating_speed_outside_scanned_range')
        limit_hz = ch.get('span_wave_limit_hz')
    else:
        sw = _by_label(_get(ctx.result, 'schedule_sweep', 'rows'), p)
        if sw is None:
            return _not_assessable(row, 'the per-pass chatter scan has no row for this pass')
        if 'rejected' in sw:
            return _not_assessable(row, 'the roll-gap model gave no result for this pass, so '
                                        'there is no critical speed', sw['rejected'])
        est.append(('estimate with the roll-gap damping heuristic', sw.get('critical_exit_speed_m_s'),
                    sw.get('critical_status')))
        est.append(('estimate without the roll-gap damping heuristic',
                    sw.get('critical_exit_speed_without_bite_damping_m_s'),
                    sw.get('critical_status_without_bite_damping')))
        limit_hz = bproc.span_wave_limit_hz(ctx.case)
        reliability = sw.get('chatter_reliability') or bproc.chatter_reliability(
            (sw.get('onset_frequency_hz'), sw.get('onset_frequency_without_bite_damping_hz')),
            limit_hz)
        outside_scan = sw.get('operating_speed_outside_scanned_range')
        if sw.get('extended_domain_note'):
            row['engine_note'] = ('the roll bite of this pass is from the extended foil model, '
                                  'so its critical speeds are open-gap screening numbers')
    row['chatter_reliability'] = reliability
    if reliability == bproc.CHATTER_NOT_RELIABLE:
        return _not_assessable(
            row, 'the chatter onset lies above ' + q(limit_hz, 'Hz') + ', the highest frequency '
            'at which the tool\'s span model holds for these spans, so its critical speed does '
            'not hold here', reliability)
    if outside_scan:
        return _not_assessable(row, 'the operating speed lies outside the speeds the chatter '
                                    'screen scans', str(outside_scan))
    estimates = []
    for name, crit, cst in est:
        if cst == 'UNSTABLE_AT_LOWEST_SCANNED_SPEED':
            estimates.append({'name': name, 'value': None, 'limit': None, 'margin': None,
                              'margin_fraction': None, 'within': False,
                              'value_status': 'UNSTABLE_AT_LOWEST_SCANNED_SPEED'})
        elif crit is None and cst in ('STABLE_OVER_SCANNED_RANGE', None):
            estimates.append({'name': name, 'value': None, 'limit': None, 'margin': None,
                              'margin_fraction': None, 'within': True,
                              'value_status': NO_CRITICAL_SPEED})
        else:
            m, f, fs, ref = margin_of(u, crit, 'maximum')
            estimates.append({'name': name, 'value': crit, 'limit': crit, 'margin': m,
                              'margin_fraction': f, 'margin_fraction_status': fs,
                              'within': is_within(m, ref), 'value_status': 'CRITICAL_SPEED'})
    row.update(judge(estimates, 'maximum'))
    crits = [e['value'] for e in estimates if e['value'] is not None]
    row.update(value=u, value_unit='m/s', limit_kind='maximum', limit_unit='m/s',
               limit=min(crits) if crits else None,
               limit_range=[min(crits), max(crits)] if len(crits) > 1 else None,
               estimates_are='limit',
               estimates_of='the critical exit speed with and without the roll-gap damping '
                            'heuristic',
               limit_source=_source('the critical exit speed of the chatter model', (),
                                    'computed', 'a linear stability screen of the stand, '
                                                'not validated on a mill'))
    return row


# ---- herringbone and skidding
def _reduction(p):
    h0, h1 = p['src']['entry_thickness_m'], p['src']['exit_thickness_m']
    if not h0 > 0:
        raise ValueError('the entry gauge of the pass is zero')
    return (h0 - h1) / h0


# the band is the tool's reading, not a published limit. Its rows keep the stored origin code
# 'published' (they count in the smallest margin and in the windows of a recipe value as before);
# every place that shows the origin says HERRINGBONE_BASIS instead
HERRINGBONE_BASIS = 'our reading of one laboratory series'
HERRINGBONE_NOTE = (
    'Szucs et al. 2020, 5754-O at sheet gauge; a patent (US 5,508,119, Alcoa) gives about 45 % as '
    'usual for alloys other than 1100; the tool applies the band only to Al-Mg alloys with 2 % Mg or '
    'more')
HERRINGBONE_NAME = "Herringbone (pass reduction against the tool's band)"


def herringbone_scope(material):
    """(applies, why not) of the herringbone band for the case's alloy
    (``band_signatures.hard_al_mg``: 'yes', 'no' or 'not_known'), one rule for the row of the
    set-up table and for the pass search."""
    applies = bsig.hard_al_mg(material.get('alloy'), material.get('magnesium_wt_pct'))
    name = str(material.get('alloy') or '').strip()
    return applies, {
        'yes': '', 'no': f'{name} is not one',
        'not_known': f'the tool does not know whether {name or "the alloy"} is one (enter its '
                     'magnesium content)'}[applies]


def _fill_herringbone(ctx, row, p):
    r = _reduction(p)
    lim = bsig.HERRINGBONE_ELEVATED_REDUCTION
    applies, why = herringbone_scope(ctx.case['material'])
    risk = None
    if applies == 'yes':
        row.update(judge([{'name': 'reduction', 'value': r, 'limit': lim}], 'maximum'))
        risk = ('HIGH' if r >= bsig.HERRINGBONE_HIGH_REDUCTION else 'ELEVATED' if r >= lim
                else 'LOW')
    else:
        row.update(status='NO_COMPARISON_OTHER_ALLOY', _why=why)
    row.update(value=r, value_unit='fraction', limit=lim, limit_kind='maximum',
               limit_unit='fraction', risk_level=risk,
               limit_band=[lim, bsig.HERRINGBONE_HIGH_REDUCTION],
               plain_name=HERRINGBONE_NAME, limit_source=_source(
                   f'the onset band of 0.40 to 0.45 reduction, {HERRINGBONE_BASIS}', (), 'FT',
                   HERRINGBONE_NOTE))
    return row


def _fill_skidding(ctx, row, p):
    if p['row_index'] == 0 or p['is_case_pass']:
        f = _get(ctx.result, 'screens', 'forward_slip', 'forward_slip_fraction')
        too_large = LARGE_SLIP_FLAG in (_get(ctx.result, 'bite', 'flags') or ())
    else:
        sw = _by_label(_get(ctx.result, 'schedule_sweep', 'rows'), p) or {}
        if 'rejected' in sw:
            return _not_assessable(row, 'the roll-gap model gave no result for this pass, so '
                                        'there is no forward slip', sw['rejected'])
        f = sw.get('forward_slip_fraction')
        too_large = (sw.get('bite_model') in FOIL_MODELS and f is not None
                     and f > large_slip(p['src']['exit_thickness_m']))
    if f is None:
        return _not_assessable(row, 'no forward slip was computed for this pass')
    lim = bsig.MARGINAL_FORWARD_SLIP
    if too_large:
        # the page's trust note says not to use this slip: shown, not compared
        row.update(status='FORWARD_SLIP_NOT_USED')
    else:
        row.update(judge([{'name': 'forward slip', 'value': f, 'limit': lim}], 'minimum'))
    row.update(value=f, value_unit='fraction', limit=lim, limit_kind='minimum',
               limit_unit='fraction',
               limit_source=_source('the forward-slip threshold of the screen', (), 'D',
                                    'an analyst threshold, not verified; at zero forward slip '
                                    'the roll skids (kinematic limit)'))
    return row


# ---- temperatures
def _fill_softening(ctx, row, p):
    why = thin_not_used(ctx, p)
    if why:          # SPEC29 package 11 (ruling B): shown, not used
        return _not_assessable(row, 'no strip exit temperature was computed for this pass',
                               why)
    tc = ctx.result.get('thermal_check')
    if not _usable(tc):
        return _not_assessable(row, 'the process temperature check did not run')
    t = _by_label(tc.get('strip_exit_temperatures'), p)
    if t is None or t.get('value') is None:
        return _not_assessable(row, 'no strip exit temperature was computed for this pass',
                               (t or {}).get('note') or '')
    v = _with_waits(ctx, row, p, t['value'] + 273.15)
    high, origin = exit_temperature.row_limit(t)      # SPEC29 A14: published or entered
    if tc.get('product_id') not in (None, ctx.product_id) and high is not None:
        row.update(value=v, value_unit='K')
        return _not_assessable(row, _OTHER_PRODUCT)
    row.update(value=v, value_unit='K', quantity='strip exit temperature',
               engine_note='the strip exit temperature of the pass is an indicator of the coil '
                           'temperature, not the coil temperature')
    if high is None:
        row.update(status='NO_PUBLISHED_LIMIT')
    else:
        lim = high + 273.15
        row.update(judge([{'name': 'strip exit temperature', 'value': v, 'limit': lim,
                           'published_temperature_max': True}], 'maximum'))
        row.update(limit=lim, limit_kind='maximum', limit_unit='K',
                   limit_source=_source(t.get('basis') or 'published coil limit',
                                        t.get('sources') or (), t.get('read_status') or '',
                                        t.get('note') or ''))
        if origin == exit_temperature.ENTERED:
            row['limit_origin'] = 'entered'
    ct, sub = None, None
    if p['is_case_pass']:
        ct = _get(ctx.result, 'width', 'coil_temperature')
    elif (ctx.states.get(p['label']) or {}).get('status') == 'COMPUTED':
        # SPEC24 package 5: the coil cooling of this pass's own sub-state (L15: never the case
        # pass's), with the coil sizes entered for the case
        ct, sub = _get(ctx.states[p['label']]['_state'], 'width', 'coil_temperature'), SUB_PATH
    if ct is not None:
        if _usable(ct) and ct.get('winding_temperature_k') is not None:
            row['coil_temperature'] = {
                'winding_temperature_k': ct['winding_temperature_k'],
                'limit_rows': [{k: x.get(k) for k in ('limit', 'limit_k', 'at_winding',
                                                      'time_to_fall_below_status',
                                                      'time_to_fall_below_s')}
                               for x in ct.get('limit_rows') or []]}
            if sub:
                row['coil_temperature']['computed_from'] = sub
    return row


def _with_waits(ctx, row, p, v):
    """SPEC30 package 6: a strip temperature of pass ``p`` with the waits entered: the value
    at the entered entry temperature plus the pass's offset (``between_passes``; the rise of a
    pass does not read its entry temperature). The row keeps the value without the waits
    (added keys, only for a pass that enters after a wait)."""
    off = ctx.temperature_offset_k.get(p['label'])
    if off is None:
        return v
    row['value_at_entered_entry_k'] = v
    row['entry_temperature_offset_k'] = off
    return v + off


# council review of 2026-12-29 (finding 9). That a mist of an oil ignites below its flash point:
# Gant et al. (Health and Safety Executive and Cardiff University), Hazards 26 (2016), paper 38.
FIRE_NOTE = ('Oil spray and mist can ignite below the flash point: this row is not a fire '
             'clearance')
# Somentor 29 [PT-T9] and grades 80 and 110, open cup [PT-T10]: docs/thin-gauge-products.md
FLASH_POINT_PUBLISHED = ('data sheets of three foil-rolling oils give 74 to 110 °C; take the value '
                         'from the data sheet of your oil')


def _fill_fire(ctx, row, p):
    why = thin_not_used(ctx, p)
    if why:          # SPEC29 package 11 (ruling B): shown, not used
        return _not_assessable(row, 'no strip exit temperature was computed for this pass',
                               why)
    tc = ctx.result.get('thermal_check')
    fl = (tc or {}).get('fire_limits') if isinstance(tc, dict) else None
    if not isinstance(fl, dict) or fl.get('not_supplied'):
        t = _by_label((tc or {}).get('strip_exit_temperatures') if isinstance(tc, dict)
                      else None, p)
        if t is not None and t.get('value') is not None:
            row.update(value=_with_waits(ctx, row, p, t['value'] + 273.15), value_unit='K')
        row.update(status='LIMIT_NOT_ENTERED', _why='no oil flash point entered '
                   f'({FLASH_POINT_PUBLISHED})')
        row['limit_source'] = _source('the oil flash point entered', (), 'entered', '')
        return row
    fr = next((x for x in fl.get('rows') or [] if x.get('item') == 'strip_exit_temperature'
               and _by_label([x], p) is not None), None)
    if fr is None:
        return _not_assessable(row, 'no strip exit temperature was compared for this pass')
    v = _with_waits(ctx, row, p, fr['value_k'])
    m, f, fs, _ = margin_of(v, fr['limit_k'], 'maximum')
    # the verdict of thermal_check.fire_limits (a value at the flash point counts as reached),
    # recomputed only for a pass that enters after a wait
    below = (fr['verdict'] == 'BELOW_LIMIT' if p['label'] not in ctx.temperature_offset_k
             else v < fr['limit_k'])
    row.update(value=v, value_unit='K', limit=fr['limit_k'], limit_kind='maximum',
               limit_unit='K', margin=m, margin_fraction=f, margin_fraction_status=fs,
               status='WITHIN_LIMIT' if below else 'OUTSIDE_LIMIT',
               limit_source=_source('the oil flash point entered', (), 'entered',
                                    'a value at the flash point counts as reached. '
                                    + FIRE_NOTE))
    return row


# ---- model range
NO_ROLL_GAP_RESULT = 'the roll-gap model gave no result for this pass'


def model_range(ctx, p):
    """INSIDE_MODEL_RANGE or OUTSIDE_MODEL_RANGE_RESULT_DOUBTFUL with plain reasons and the
    engine's own text."""
    reasons, engine = [], []
    if p['row_index'] == 0:
        if ctx.result.get('bite') is None:
            reasons.append(NO_ROLL_GAP_RESULT)
            engine.append(ctx.result.get('bite_fallback_reason') or ctx.result.get(
                'bite_error') or '')
        mark = _get(ctx.result, 'case_bite_credibility', 'mark')
    else:
        sw = _by_label(_get(ctx.result, 'schedule_sweep', 'rows'), p)
        if sw is None or 'rejected' in sw:
            reasons.append(NO_ROLL_GAP_RESULT)
            engine.append((sw or {}).get('rejected') or 'no row in the per-pass scan')
        ebd = _by_label(_get(ctx.result, 'foil_regime', 'extended_bite_domain', 'passes'), p)
        mark = (ebd or {}).get('bite_credibility') or (sw or {}).get('bite_credibility')
    if mark == 'FORCE_OUTSIDE_REPORTED_RANGE':
        reasons.append('the foil-model roll force lies outside the 0.9 to 2.3 kN/mm reported '
                       'for battery-foil passes')
    return {'status': MODEL_RANGE[1] if reasons else MODEL_RANGE[0], 'reasons': reasons,
            'engine_reasons': [e for e in engine if e],
            'bite_credibility': mark}


def not_calculated(p):
    """True when the roll-gap model gave no result for a checked pass (its ``model_range``): only
    rows that need no roll gap, such as the speed, are then compared."""
    return NO_ROLL_GAP_RESULT in ((p.get('model_range') or {}).get('reasons') or ())


def _fill_model_domain(ctx, row, p):
    mr = ctx.model_ranges[p['label']]
    if mr['status'] == MODEL_RANGE[0]:
        row.update(status='WITHIN_LIMIT', _why='the roll-gap model gave a result inside its '
                   'range' + (' (its force lies inside the range reported for battery-foil '
                              'passes; the foil model is not validated there)'
                              if mr['bite_credibility'] else ''))
    elif NO_ROLL_GAP_RESULT in mr['reasons']:
        _not_assessable(row, NO_ROLL_GAP_RESULT,
                        '; '.join(mr['engine_reasons']))
    else:
        row.update(status='OUTSIDE_LIMIT', _why='; '.join(mr['reasons']))
    row['limit_source'] = _source('the range of the roll-gap models', (), 'V',
                                  '0.9 to 2.3 kN/mm reported for battery-foil passes [V S3, '
                                  'S4] for foil-model bites below 20 µm')
    # SPEC29 package 2 (added key): the gauge floor of this pass (thin_gauge.FLOORS); the
    # row's status and reason are unchanged
    row['gauge_floor'] = pass_floor(ctx, p)
    # SPEC29 package 3 (added key): the published force records beside the credibility mark,
    # as the engine wrote them for this pass (only where the pass carries a mark); reference
    # only, the row's status and reason are unchanged
    if mr['bite_credibility']:
        fr = pass_force_records(ctx, p)
        if fr is not None:
            row['force_records'] = fr
    # SPEC29 package 11 (added key, a pass with a strip exit below 12 µm only): the pass at the
    # friction pair of its temper and at its own friction, as the engine wrote it; reference
    # only, the row's status and reason are unchanged and no other row reads it (O3)
    tp = pass_thin_friction_pair(ctx, p)
    if tp is not None:
        row['thin_pass_friction_pair'] = tp
    return row


def pass_thin_friction_pair(ctx, p):
    """The engine's ``foil_regime.thin_pass_friction_pair`` entry of a checked pass (by label;
    the pass under study also as 'case pass'); None where the engine wrote none."""
    blocks = _get(ctx.result, 'foil_regime', 'thin_pass_friction_pair', 'passes')
    tp = _by_label(blocks, p)
    if tp is None and p['row_index'] == 0:
        tp = next((x for x in blocks or [] if isinstance(x, dict)
                   and x.get('is_case_pass')), None)
    return copy.deepcopy(tp) if isinstance(tp, dict) else None


def pass_force_records(ctx, p):
    """The engine's ``force_records`` of a checked pass (``thin_gauge.force_records_view``):
    the case pass from ``case_bite_credibility``, a schedule pass from its extended-domain
    entry or its per-pass row; None where the engine wrote none."""
    if p['row_index'] == 0:
        fr = _get(ctx.result, 'case_bite_credibility', 'force_records')
    else:
        ebd = _by_label(_get(ctx.result, 'foil_regime', 'extended_bite_domain', 'passes'), p)
        sw = _by_label(_get(ctx.result, 'schedule_sweep', 'rows'), p)
        fr = (ebd or {}).get('force_records') or (sw or {}).get('force_records')
    return copy.deepcopy(fr) if isinstance(fr, dict) else None


def pass_floor(ctx, p):
    """The floor record of a checked pass (``thin_gauge.record``): the last checked pass
    takes the kind of last pass (``reject_register.last_pass_doubled``); every other pass, and
    every pass of a route whose doubled last pass is not checked, is a single sheet."""
    word = getattr(ctx, 'doubled', None)
    if word == 'yes':
        kind, src = 'single_sheet', 'a pass before the doubled last pass'
    elif _is_last(ctx, p):
        kind = thin_gauge.kind_from_word(word)
        src = getattr(ctx, 'doubled_from', None) or 'not entered'
    else:
        kind, src = 'single_sheet', 'not the last pass of the route'
    return thin_gauge.record(p['src']['exit_thickness_m'], kind, src, p['label'])


# ---- the pass under study: roll stack, shape, troughs, coil
def _levels(ctx):
    """(roll-stack section, its pointwise and kernel levels). A level whose base state did not
    converge is left out (L15: never read); ``ctx.unconverged`` keeps its reason."""
    rs = _get(ctx.result, 'width', 'roll_stack')
    ctx.unconverged = []
    if not _usable(rs) or not isinstance(rs.get('levels'), dict):
        return rs, None
    lv = {}
    for k in ('pointwise', 'kernel'):
        v = rs['levels'].get(k)
        if not isinstance(v, dict):
            continue
        if v.get('status') == 'BASE_NOT_CONVERGED':
            ctx.unconverged.append(v.get('reason') or 'BASE_NOT_CONVERGED')
            continue
        lv[k] = v
    return rs, lv or None


_LEVEL_NAMES = {'pointwise': 'pointwise level of the roll model',
                'kernel': 'kernel level of the roll model'}
# issue 65: with the strip off the barrel centre the roll stack solves only its full-length model
# (level status FULL_LENGTH_ONLY, band_roll_stack.OFF_CENTRE_REASON); the rows read from the
# symmetric half model are not computed. The table does not read the full-length state.
OFF_CENTRE_LEVEL = 'FULL_LENGTH_ONLY'
OFF_CENTRE_ROW_REASON = ('the strip does not run on the barrel centre, so the symmetric roll '
                         'model is not solved and this row is not computed; the full-length roll '
                         'model\'s result is shown in its own card')


def _off_centre(lv):
    """True when every level read is the full-length model only (a strip off the centre)."""
    return bool(lv) and all(isinstance(v, dict) and v.get('status') == OFF_CENTRE_LEVEL
                            for v in lv.values())
_LEVELS_OF = 'the two tension-feedback levels of the roll model (pointwise and kernel)'
# SPEC30 package 8: the thickness row of an off-centre strip says why it lost the estimate with
# the rolls touching and the roll model's edge drop (the sixth row class of issue 65)
OFF_CENTRE_THICKNESS_REASON = (
    'the gauge response with the work rolls touching and the roll model\'s edge drop are not '
    'computed: the strip does not run on the barrel centre, so the symmetric roll model is not '
    'solved')
# SPEC30 package 8: the rows that read the half roll model carry the one-sided facts of the
# full-length model beside them (added key ``one_sided``, only where that model applies)
# issue 95: the rows a flatness target with loose edges bears on. What each compares stays as it
# is; its sentence says that the loose edges are meant
TARGET_NOTE_TAILS = {
    'flatness': 'what this row compares stays as it is',
    'edge_tension': 'loose edges carry less tension than the middle',
    'profile_flatness_mismatch': 'what this row compares stays as it is'}


def _target_note(ctx, row):
    n = bw.loose_edge_target_of(ctx.case)
    cid = row['class_id']
    if n is None or cid not in TARGET_NOTE_TAILS or row['status'] == 'CASE_PASS_ONLY':
        return
    row['target_note'] = (f'Your flatness target is loose on purpose ({bw.loose_edge_words(n)}); '
                          f'{TARGET_NOTE_TAILS[cid]}.')


ONE_SIDED_IDS = ('bending_range', 'roll_kiss', 'flatness', 'edge_tension', 'profile')
FULL_LENGTH_REASON_WORDS = {
    'tilt': 'a tilt is entered', 'wedge': 'an entry wedge is entered',
    'off_centre': 'the strip runs off the barrel centre',
    'one_sided_header': 'the spray header cools one side more'}
FULL_LENGTH_STATEMENT = ('A screening estimate of the roll model, not compared with a mill; no '
                         'bending or kiss search is made on the full-length model.')


def _full_length_facts(lv):
    """Per level of a roll-stack section (``levels``) where the full-length model applies: the
    tilt for a level strip (m, status), the kiss force near and far side, the edge I-units near
    and far, the exit wedge, and why the model applies. Values are read from
    ``levels.<level>.full_length`` (no new solve). {} where the half model applies."""
    out = {}
    for k in ('pointwise', 'kernel'):
        v = (lv or {}).get(k)
        if not isinstance(v, dict) or not brs.full_length_applies(v):
            continue
        fl = v['full_length']
        st = fl.get('state') if isinstance(fl.get('state'), dict) else {}
        tl = fl.get('tilt_for_level_strip') if isinstance(fl.get('tilt_for_level_strip'),
                                                          dict) else {}
        out[k] = {'status': fl.get('status'),
                  'tilt_for_level_strip_m': tl.get('screw_position_difference_m'),
                  'tilt_for_level_strip_status': tl.get('status'),
                  'kiss_force_near_side_n': st.get('kiss_force_near_side_n'),
                  'kiss_force_far_side_n': st.get('kiss_force_far_side_n'),
                  'edge_i_units_near': st.get('edge_slice_i_units_near'),
                  'edge_i_units_far': st.get('edge_slice_i_units_far'),
                  'exit_wedge_m': st.get('exit_wedge_m'),
                  'reasons': list((fl.get('inputs') or {}).get('reason_full_length') or [])}
    return out


def _full_length_sentence(facts):
    """One sentence of the one-sided facts, from the pointwise level (else the kernel one)."""
    k = 'pointwise' if 'pointwise' in facts else 'kernel'
    f = facts[k]
    t, kn, kf = (f['tilt_for_level_strip_m'], f['kiss_force_near_side_n'],
                 f['kiss_force_far_side_n'])
    s = 'The one-sided part is not in this row: the full-length roll model '
    if t is not None and f['tilt_for_level_strip_status'] == 'FOUND':
        s += f'needs {q(abs(t), "m")} of tilt for a level strip ({k} level)'
    else:
        s += f'finds no tilt for a level strip ({k} level)'
    if kn is None or kf is None:
        return s + '.'
    if kn <= 0 and kf <= 0:
        return s + ', and the rolls do not touch outside the strip.'
    return (s + f', and the rolls touch with {q(kn, "N")} on the near side and {q(kf, "N")} on '
            'the far side.')


def _one_sided(ctx, row, p):
    """SPEC30 package 8 (added key ``one_sided``, only where the full-length model applies):
    the facts and one sentence beside a row that reads the half roll model; the row's value,
    status and margin are not touched."""
    state, _ = _state_of(ctx, p)
    rs = _get(state, 'width', 'roll_stack') if state is not None else None
    if not _usable(rs) or not isinstance(rs.get('levels'), dict):
        return row
    facts = _full_length_facts(rs['levels'])
    if facts:
        row['one_sided'] = {'levels': facts, 'sentence': _full_length_sentence(facts),
                            'statement': FULL_LENGTH_STATEMENT}
    return row


def full_length_block(ctx, out_passes):
    """``setup_check.full_length`` (SPEC30 package 8, only when the full-length model applies
    on a checked pass): per pass the facts, why the model applies and one sentence, for one
    short table."""
    rows = []
    for p in ctx.checked:
        state, _ = _state_of(ctx, p)
        rs = _get(state, 'width', 'roll_stack') if state is not None else None
        if not _usable(rs) or not isinstance(rs.get('levels'), dict):
            continue
        facts = _full_length_facts(rs['levels'])
        if not facts:
            continue
        reasons = next(iter(facts.values()))['reasons']
        rows.append({'label': p['label'], 'pass_name': route_pass_name(p),
                     'reasons': reasons,
                     'reason_words': [FULL_LENGTH_REASON_WORDS.get(r, r) for r in reasons],
                     'levels': facts, 'sentence': _full_length_sentence(facts)})
    if not rows:
        return None
    return {'status': 'COMPUTED', 'passes': rows, 'statement': FULL_LENGTH_STATEMENT,
            'basis': ('The full-length roll model\'s own state (levels.<level>.full_length of '
                      'each pass\'s roll stack): the tilt for a level strip, the kiss force on '
                      'each side, the edge I-units on each side and the exit wedge. The rows of '
                      'the table read the half model; these facts stand beside them.')}


def _flat_rolls(ctx, row):
    """SPEC30 package 2: ``camber_basis`` on a row whose value came from the roll stack, only
    when no ground camber is entered (information: no number, status or margin reads it)."""
    rsi = (ctx.case.get('width_model') or {}).get('roll_stack')
    cb = brs.camber_basis(rsi) if isinstance(rsi, dict) else None
    if cb is not None:
        row['camber_basis'] = cb
    return row


def _case_only_reason(ctx, key, missing, enter):
    """The reason of a row that lacks an input the tool takes for the pass under study only:
    on that pass, what is missing and what to enter; on another pass (package 5), that the
    input is not carried there and how to get the comparison (check that pass as the pass under
    study)."""
    if not ctx.sub:
        return f'{missing}; {enter}'
    if key in ctx.not_carried:
        return (f'{ctx.not_carried[key]}: entered for the pass under study only, not carried to '
                'this pass; to compare here, check this pass as the pass under study and enter '
                'it there')
    return (f'{missing}; the tool takes this input for the pass under study only, so to compare '
            'here, check this pass as the pass under study and enter it there')


def _no_stack(row, ctx=None):
    if ctx is not None and getattr(ctx, 'unconverged', None):
        return _not_assessable(row, 'the roll stack did not converge for this pass, so it has no '
                                    'value here', '; '.join(ctx.unconverged))
    return _not_assessable(row, 'the roll stack is not entered or did not run')


def _fill_profile(ctx, row, p):
    rs, lv = _levels(ctx)
    if lv is None:
        return _no_stack(row, ctx)
    est = [{'name': f'{_LEVEL_NAMES[k]}, crown 25 mm from the edge',
            'value': _get(v, 'base', 'crown_25_mm_m')} for k, v in lv.items()]
    est = [e for e in est if e['value'] is not None]
    if not est:
        return _not_assessable(row, OFF_CENTRE_ROW_REASON if _off_centre(lv) else
                               'the roll stack gave no profile for this pass')
    row.update(value=min(e['value'] for e in est), value_unit='m', status='NO_PUBLISHED_LIMIT',
               estimates=est if len(est) > 1 else None, estimates_of=_LEVELS_OF,
               value_range=[min(e['value'] for e in est), max(e['value'] for e in est)],
               edge_drop_m={k: _get(v, 'base', 'edge_drop_m') for k, v in lv.items()})
    return _flat_rolls(ctx, row)


def _bending_range(ctx):
    rng = (ctx.case.get('mill_limits') or {}).get('bending_force_range_n_per_chock')
    return list(rng) if rng is not None else None


BEYOND_BENDING = ('BEYOND_MAXIMUM_BENDING', 'BEYOND_MINIMUM_BENDING')
OUTSIDE_AMOUNT_NOT_KNOWN = 'OUTSIDE_AMOUNT_NOT_KNOWN'


def _fill_bending(ctx, row, p):
    """Bending for a flat strip against the entered bending range, per roll-model level. A
    level whose search ends beyond the data sheet's range (the range the roll model searches
    when one is entered) is outside the limit with the amount not known: no margin number,
    never an invented one (SPEC24 package 7 review). Beyond the roll model's own search range
    (no data sheet) it is no limit of the mill: that level has no value
    (``estimates_without_value``)."""
    rs, lv = _levels(ctx)
    if lv is None:
        return _no_stack(row, ctx)
    rng = _bending_range(ctx)
    est, beyond, missing = [], [], []
    for k, v in lv.items():
        b = v.get('bending_for_flat_low_order') or {}
        if b.get('status') == 'FOUND':
            est.append({'name': _LEVEL_NAMES[k], 'value': b['bending_n_per_chock']})
        elif (rng is not None and b.get('status') in BEYOND_BENDING
              and b.get('range_source') == 'mill_limits'):
            beyond.append({'name': _LEVEL_NAMES[k], 'value': None, 'limit': rng,
                           'margin': None, 'margin_fraction': None, 'within': False,
                           'value_status': OUTSIDE_AMOUNT_NOT_KNOWN,
                           'search_status': b['status'], 'words': _bending_missing_words(b),
                           'short': _bending_beyond_short(b)})
        else:
            missing.append({'name': _LEVEL_NAMES[k], 'status': b.get('status'),
                            'words': (OFF_CENTRE_ROW_REASON
                                      if v.get('status') == OFF_CENTRE_LEVEL
                                      else _bending_missing_words(b))})
    if missing:
        # SPEC24 package 7: which estimate has no value and why (a state of Part B reads it)
        row['estimates_without_value'] = missing
    if beyond:
        # SPEC24 package 7: the estimates outside the bending range by an amount not known
        row['outside_amount_not_known'] = [{k: e[k] for k in ('name', 'search_status', 'words',
                                                              'short')} for e in beyond]
    if not est and not beyond:
        return _not_assessable(row, '; '.join(dict.fromkeys(m['words'] for m in missing))
                               or 'the bending that gives a flat strip was not found')
    if missing and len(est) + len(beyond) == 1:
        row['single_estimate'] = (est or beyond)[0]['name']
    _flat_rolls(ctx, row)
    vals = [e['value'] for e in est]
    row.update(value=min(vals) if vals else None, value_unit='N per chock',
               value_range=[min(vals), max(vals)] if vals else None,
               estimates_of=_LEVELS_OF, quantity='bending for a flat strip (order 2)')
    if rng is None:
        row.update(status='LIMIT_NOT_ENTERED', estimates=est if len(est) > 1 else None,
                   _why='no bending range entered in the mill data sheet')
        return row
    allest = [dict(e, limit=rng) for e in est] + beyond
    row.update(judge(allest, 'window'))
    if len(allest) == 1 and beyond:
        row['estimates'] = beyond          # one estimate, outside by an amount not known
    row.update(limit=rng, limit_kind='window', limit_unit='N per chock',
               limit_source=_source('the bending range entered (mill data sheet)', (),
                                    'entered', ''))
    if beyond:
        row['margin_outside_amount_not_known'] = True
        if not est:
            row['_why'] = '; '.join(dict.fromkeys(e['words'] for e in beyond))
    return row


def _bending_beyond_short(b):
    hi = b['status'] == 'BEYOND_MAXIMUM_BENDING'
    rng = b['range_n_per_chock']
    return (f'{"above" if hi else "below"} {q(rng[1] if hi else rng[0], "N per chock")} (the '
            f'{"top" if hi else "bottom"} of the mill\'s bending range) by an amount not known')


def _bending_missing_words(b):
    """Plain words for a bending-for-flat search that gave no value at one level."""
    st, rng = b.get('status'), b.get('range_n_per_chock')
    if st in BEYOND_BENDING and rng:
        hi = st == 'BEYOND_MAXIMUM_BENDING'
        lim = q(rng[1] if hi else rng[0], 'N per chock')
        if b.get('range_source') == 'mill_limits':
            return (f'the bending needed for a flat strip lies {"above" if hi else "below"} '
                    f'{lim}, the {"top" if hi else "bottom"} of the mill\'s bending range; by '
                    'how much is not known')
        return (f'the bending needed for a flat strip lies {"above" if hi else "below"} {lim}, '
                f'the {"top" if hi else "bottom"} of the range the roll model searches, so it '
                'has no number')
    if st == 'NOT_CONVERGED':
        return ('the roll stack did not converge in the search for the bending that gives a '
                'flat strip')
    return 'no bending in the range the roll model searches gives a flat strip'


def _fill_kiss(ctx, row, p):
    rs, lv = _levels(ctx)
    if lv is None:
        return _no_stack(row, ctx)
    used = rs.get('bending_in_use_n_per_chock')
    est = []
    for k, v in lv.items():
        on = _get(v, 'kiss_onset', 'bending') or {}
        kiss = _get(v, 'base', 'kiss_force_n')
        if on.get('status') == 'FOUND' and on.get('rolls_touch') == 'below' and used is not None:
            est.append({'name': _LEVEL_NAMES[k], 'value': used, 'limit': on['value'],
                        'kiss_force_n': kiss})
        elif kiss is not None:
            est.append({'name': _LEVEL_NAMES[k], 'value': used, 'limit': None, 'margin': None,
                        'margin_fraction': None, 'within': kiss == 0, 'kiss_force_n': kiss})
    if not est:
        return _not_assessable(row, OFF_CENTRE_ROW_REASON if _off_centre(lv) else
                               'the roll stack gave no roll-contact state for this pass')
    _flat_rolls(ctx, row)
    row.update(judge(est, 'minimum'))
    lims = [e['limit'] for e in est if e.get('limit') is not None]
    row.update(value=used, value_unit='N per chock', limit_kind='minimum',
               limit_unit='N per chock', limit=max(lims) if lims else None,
               limit_range=[min(lims), max(lims)] if len(lims) > 1 else None,
               estimates_of=_LEVELS_OF, quantity='bending in use', estimates_are='limit',
               kiss_force_n={e['name']: e['kiss_force_n'] for e in est},
               limit_source=_source('the bending at which the work rolls touch outside the '
                                    'strip (roll model)', (), 'computed', ''))
    return row


def _fill_edge(ctx, row, p):
    rs, lv = _levels(ctx)
    if lv is None:
        return _no_stack(row, ctx)
    est, slack, tight, lim = [], [], [], None
    for k, v in lv.items():
        et = v.get('edge_tension') or {}
        if et.get('status') != 'COMPUTED':
            continue
        lim = et.get('edge_tension_limit_pa')
        for side, e in sorted((et.get('edges') or {}).items()):
            if e.get('status') == 'EDGE_SLACK_OUTSIDE_LINEAR_MODEL':
                slack.append(f'{_LEVEL_NAMES[k]}, {side} edge')
            elif e.get('status') == 'EDGE_TIGHT_OUTSIDE_LINEAR_MODEL':
                tight.append(f'{_LEVEL_NAMES[k]}, {side} edge')
            elif e.get('tension_deviation_pa') is not None:
                est.append({'name': f'{_LEVEL_NAMES[k]}, {side} edge',
                            'value': e['tension_deviation_pa']})
    # A6 (c): where the engine marks an edge outside its linear strip law (slack, or so tight it
    # would yield) the row is not assessable; no number of the other estimate stands for it
    if tight:
        return _not_assessable(row, 'the roll model puts so much tension on the strip edge that '
                                    'the edge would yield (its tension would reach the flow '
                                    'stress of the pass), which the linear roll model cannot '
                                    'describe, so no edge tension is given for this pass')
    if slack:
        return _not_assessable(row, 'the strip edge would be slack (it would carry no tension), '
                                    'which the linear roll model cannot describe')
    if not est:
        return _not_assessable(row, OFF_CENTRE_ROW_REASON if _off_centre(lv) else
                               'no edge tension was computed')
    _flat_rolls(ctx, row)
    row.update(value=max(e['value'] for e in est), value_unit='Pa',
               value_range=[min(e['value'] for e in est), max(e['value'] for e in est)],
               estimates_of=_LEVELS_OF, quantity='tension at the strip edge above the body')
    if lim is None:
        row.update(status='LIMIT_NOT_ENTERED', estimates=est if len(est) > 1 else None,
                   _why='no edge tension limit entered')
        return row
    row.update(judge([dict(e, limit=lim) for e in est], 'maximum'))
    row.update(limit=lim, limit_kind='maximum', limit_unit='Pa',
               limit_source=_source('the edge tension limit entered', (), 'entered', ''))
    return row


def _fill_stripes(ctx, row, p):
    st = _get(ctx.result, 'width', 'shape', 'steady')
    if not _usable(st):
        return _not_assessable(row, 'the steady roll temperature and shape did not run')
    wf = _get(st, 'levels', 'with_feedback') or {}
    if wf.get('peak_abs_i_units') is None:
        return _not_assessable(row, 'no steady stripe flatness was computed')
    row.update(value=wf['peak_abs_i_units'], value_unit='I-units', status='NO_PUBLISHED_LIMIT',
               quantity='largest steady flatness deviation with tension feedback',
               state_in_mill=wf.get('status'), state_after_release=wf.get('released_status'),
               stripe_height_m=st.get('peak_radius_deviation_m'))
    return row


def _fill_troughs(ctx, row, p):
    tr = _get(ctx.result, 'width', 'troughs')
    if not _usable(tr):
        return _not_assessable(row, 'the trough check of the spans did not run')
    est, crit = [], []
    for span in ('entry_span', 'exit_span'):
        s = tr.get(span) or {}
        c = s.get('trough_critical_lateral_stress_pa')
        if c is None:
            continue
        crit.append((span.replace('_', ' '), c))
        lat = s.get('lateral_compressive_stress_pa')
        if lat is not None:
            est.append({'name': span.replace('_', ' '), 'value': abs(lat), 'limit': abs(c)})
    if not crit:
        return _not_assessable(row, 'no trough threshold was computed for the spans')
    row.update(threshold_pa={n: c for n, c in crit}, value_unit='Pa', limit_unit='Pa',
               limit_kind='maximum', limit=min(abs(c) for _, c in crit),
               limit_source=_source('the sideways compression at which troughs form in a free '
                                    'span (isolated-span formula)', (), 'computed',
                                    'conservative for wide foil [SS-S55 EX]'))
    if not est:
        return _not_assessable(row, _case_only_reason(
            ctx, 'width_model.lateral_compressive_stress_pa', 'the sideways compressive stress '
                 'in the spans is not entered, so only the threshold at which troughs form is '
                 'shown', 'enter that stress to compare'))
    row.update(judge(est, 'maximum'))
    row.update(value=max(e['value'] for e in est))
    return row


def _fill_mismatch(ctx, row, p):
    cr = _get(ctx.result, 'width', 'shape', 'crown')
    if not _usable(cr):
        return _not_assessable(row, 'the crown check did not run')
    est = []
    for k, v in sorted((_get(cr, 'heredity_with_roll_stack', 'levels') or {}).items()):
        cl = (v or {}).get('classification')
        if isinstance(cl, dict) and cl.get('relative_crown_change_i_units') is not None:
            est.append({'name': _LEVEL_NAMES.get(k, k),
                        'value': cl['relative_crown_change_i_units']})
    cl = cr.get('classification')
    if not est and isinstance(cl, dict) and cl.get('relative_crown_change_i_units') is not None:
        est.append({'name': 'entered gap crown', 'value': cl['relative_crown_change_i_units']})
    win = cr.get('shohet_townsend_window') or {}
    if not est:
        return _not_assessable(row, _case_only_reason(
            ctx, 'width_model.entry_crown_m', 'the change of relative crown needs the crown of '
                 'the incoming strip and the crown transfer factor (heredity)',
            'enter both to compare'))
    lim = [win['lower_bound_i_units'], win['upper_bound_i_units']]
    row.update(judge([dict(e, limit=lim) for e in est], 'window'))
    row.update(value=min(e['value'] for e in est), value_unit='I-units', limit=lim,
               limit_kind='window', limit_unit='I-units', estimates_of=_LEVELS_OF,
               limit_source=_source('the Shohet-Townsend window of relative crown change', (),
                                    'CIT', ''))
    return row


def _fill_coil_marks(ctx, row, p):
    reels = _get(ctx.result, 'foil_gauge_control', 'reels')
    if not _usable(reels):
        return _not_assessable(row, 'the reel data of the foil gauge control are not entered')
    est = [{'name': f'{side} reel', 'value': reels[side]['gauge_ripple_closed_loop_fraction']}
           for side in ('entry', 'exit') if isinstance(reels.get(side), dict)
           and reels[side].get('gauge_ripple_closed_loop_fraction') is not None]
    if not est:
        return _not_assessable(row, 'no gauge ripple from the reels was computed')
    row.update(value=max(e['value'] for e in est), value_unit='fraction',
               status='NO_PUBLISHED_LIMIT', quantity='gauge ripple once per coil revolution, '
                                                    'as a share of the gauge',
               per_reel=est)
    return row


def _engine_speed_values(state, p):
    """The engine's own speed-change numbers of a pass's state, kept beside the off-gauge row
    for reference (they are not its value): the stand's gauge control at its speed change and
    the foil gauge control per 1 m/s."""
    h1 = p['src']['exit_thickness_m']
    est = []
    sh = _get(state, 'gauge_control', 'speed_change_gauge_shift')
    if isinstance(sh, dict) and sh.get('exit_thickness_change_m') is not None and h1 > 0:
        est.append({'name': ('thickness gauge control at the stand, speed change from '
                             f'{q(sh.get("from_exit_speed_m_s"), "m/s")} to '
                             f'{q(sh.get("to_exit_speed_m_s"), "m/s")}'),
                    'value_fraction': sh['exit_thickness_change_m'] / h1})
    sp = _get(state, 'foil_gauge_control', 'speed')
    if isinstance(sp, dict) and sp.get('percent_per_m_s') is not None:
        est.append({'name': 'foil gauge control by speed and tension, per 1 m/s of speed',
                    'value_fraction': sp['percent_per_m_s'] / 100.0})
    return est


def critical_ridge_height(case):
    """The coil's critical ridge height for the pass under study (``strip_shape.
    coil_ridge_buildup`` with no ridge, the same arguments as the gauge trend of
    ``band_width``); None without ``width_model.coil``."""
    coil = (case.get('width_model') or {}).get('coil')
    if coil is None:
        return None
    cb = ss.coil_ridge_buildup(0.0, case['pass']['exit_thickness_m'], coil['inner_radius_m'],
                               coil['outer_radius_m'], case['material']['yield_stress_pa'],
                               coil['winding_tension_pa'], case['material']['youngs_modulus_pa'],
                               coil['compaction_factor'] or ss.DEFAULT_COMPACTION_FACTOR)
    return cb['critical_ridge_height_at_outer_radius_m']


def _fill_coil_ridge(ctx, row, p):
    crit = critical_ridge_height(ctx.case)
    if crit is None:
        return _not_assessable(row, 'no coil sizes are entered')
    row.update(limit=crit, limit_kind='maximum', limit_unit='m',
               limit_source=_source('the ridge height the coil turns into a raised band '
                                    '(winding model, '
                                    + ('this pass)' if ctx.sub else 'pass under study)'),
                                    (), 'computed',
                                    'the coil sizes entered for the case'
                                    + (', the same for every pass' if ctx.sub else '')
                                    + ('; the product\'s own limit (' +
                                       row['limit_source']['standard'] + ') is a coil '
                                       'quantity the tool does not compute'
                                       if row['class_id'] == 'coil_build' else '')))
    ridges = [r for r in _get(ctx.result, 'width', 'shape', 'ridges') or []
              if isinstance(r, dict) and isinstance(r.get('coil'), dict)
              and r['coil'].get('ridge_height_m') is not None]
    if not ridges:
        return _not_assessable(row, _case_only_reason(
            ctx, 'width_model.incoming_ridges', 'no ridge of the incoming strip is entered, so '
                                                'only the critical ridge height is shown',
            'enter the ridges of the incoming strip to compare'))
    est = [{'name': f'ridge at {q(r["position_m"], "m")}', 'value': r['coil']['ridge_height_m'],
            'limit': crit} for r in ridges]
    row.update(judge(est, 'maximum'))
    row.update(value=max(e['value'] for e in est), value_unit='m')
    return row


# ============================================================================== package 6
# SPEC24 package 6: product targets, the gauge-tolerance budget per checked pass and flatness
# against the product's limit. The arithmetic is ``setup_targets`` (pure); here the results are
# read (each pass from its own state, L15) and the rows are formed.
GAUGE_ESTIMATES = ('gap_open', 'rolls_touch', 'rolls_touch_other')
# open point O8: the open-gap and kiss-spring responses are the two estimates of the status;
# the roll model's other level is printed beside
STATUS_ESTIMATES = ('gap_open', 'rolls_touch')
STACK_LEVEL_OF = {'rolls_touch': 'pointwise', 'rolls_touch_other': 'kernel'}
# [computed, SPEC24 package 6] the linear elasticities of F2 and F1 of the demo route against
# the research's re-solved ones (P4R 3.4, steps of 2 % and 5 %): largest difference 1.0e-4 at
# 2 % and 1.0e-3 at 5 % (friction); an elasticity below this prints "no effect" (L17)
ELASTICITY_ACCURACY = 1e-3
GAP_MODE_WORDS = {'position': 'a held screw position',
                  'constant_force': 'a held roll force',
                  'supplied_modulus': 'the mill modulus you entered'}
CLASS_STATUSES = ('COMPARED', 'NOT_SELECTED', 'TIGHTER_CLASS_NOT_ORDERED', 'NOT_AT_THIS_GAUGE',
                  'NOT_AT_THIS_WIDTH', 'LOT_OR_COIL_AVERAGE_NOT_COMPARED', 'AREAL_WEIGHT_NOT_COMPARED',
                  'OTHER_UNIT_NOT_COMPARED', 'CONDITION_NOT_COMPARED')
CLASS_STATUS_WORDS = {
    'NOT_SELECTED': 'not the class you picked',
    'TIGHTER_CLASS_NOT_ORDERED': ('shown beside the limit, not used as the limit: it applies '
                                  'when the order names it'),
    'NOT_AT_THIS_GAUGE': 'for another gauge',
    'NOT_AT_THIS_WIDTH': 'for another strip width',
    'LOT_OR_COIL_AVERAGE_NOT_COMPARED': ('an average over a lot or a coil, set by the mean gauge '
                                         'the mill holds, not by the variation the budget '
                                         'gives'),
    'AREAL_WEIGHT_NOT_COMPARED': ('an areal weight; the tool has no strip density for the '
                                  'product to turn it into a gauge'),
    'OTHER_UNIT_NOT_COMPARED': 'in another unit than the tool computes',
    'CONDITION_NOT_COMPARED': 'measured under another condition than the tool computes'}
BUDGET_WHAT = ('A gauge variation the model expects from these at {held}, not a prediction of '
               'the mill\'s gauge performance.')


def _is_last(ctx, p):
    """Whether ``p`` is the last checked pass of the route (by label: a pass of a re-solved
    state of package 7 is a copy of the route's pass)."""
    last = getattr(ctx, 'last_label', None)
    if last is None:
        last = ctx.checked[-1]['label'] if ctx.checked else None
    return p['label'] == last


def _state_of(ctx, p):
    """The result a pass's values come from: the main result for the pass under study, its own
    sub-state otherwise (None with the reason when there is none). A context of re-solved states
    (package 7, ``local_states``) reads each pass's own state."""
    local = getattr(ctx, 'local_states', None)
    if local is not None:
        return local[p['label']], ''
    if p['is_case_pass']:
        return ctx.result, ''
    e = ctx.states.get(p['label']) or {'status': 'NOT_SELECTED'}
    if e['status'] == 'COMPUTED':
        return e['_state'], ''
    if e['status'] == 'FAILED':
        return None, 'the computation of this pass on its own did not finish'
    return None, 'NOT_SELECTED'


def _engine_reason(ctx, p):
    """The engine's own reason of a pass whose own state failed ('' otherwise)."""
    e = ctx.states.get(p['label']) or {}
    return e.get('reason') or '' if e.get('status') == 'FAILED' else ''


def _forces_of(ctx, p, state):
    if getattr(ctx, 'local_states', None) is not None:
        f = (state or {}).get('setup_gauge_forces')
    elif p['is_case_pass']:
        f = ctx.gauge_forces() if callable(ctx.gauge_forces) else None
    else:
        f = (state or {}).get('setup_gauge_forces')
    if not isinstance(f, dict):
        return None, 'the gauge sensitivities of this pass were not computed'
    if f.get('status') != 'COMPUTED':
        return None, ('the gauge sensitivities of this pass could not be formed'
                      + _backed_out_clause(_rf_row(getattr(ctx, 'route_friction', None) or {},
                                                   p))
                      + ' (' + str(f.get('reason') or f.get('status')) + ')')
    return f, ''


def _backed_out_clause(rf):
    """SPEC26 package 3 review: the clause a reason gains when the gauge sensitivities of a pass
    whose friction was backed out of a logged force cannot be formed: the friction it was formed
    at, "with an estimated flow stress" where the flow stress came from the estimate action, and,
    only where the back-out's own scan shows it, that the friction lies beyond the frictions the
    roll-gap model accepted on that scan for this pass (below the lowest or above the highest
    accepted scan friction: at the edge of what the model accepts). Nothing else is inferred;
    '' for a friction not backed out of a force."""
    if not isinstance(rf, dict) or rf.get('friction_source') != 'backed_out_of_logged_force':
        return ''
    mu = rf.get('friction_used')
    if not isinstance(mu, (int, float)):
        return ''
    est = (' ' + bproc.ESTIMATE_WORDS) if rf.get('flow_stress_source') == 'estimated' else ''
    out = f' at the friction backed out of your logged roll force{est}, {_g(mu)}'
    acc = ((rf.get('back_out') or {}).get('reach') or {}).get('accepted_friction_on_scan')
    model = {'hitchcock': 'the sheet roll-gap model',
             'experimental_mattress': 'the experimental foil roll-gap model',
             'reduced_half_space': 'the reduced half-space foil roll-gap model'}.get(
                 rf.get('model'), 'the roll-gap model')
    if isinstance(acc, (list, tuple)) and len(acc) == 2 and all(
            isinstance(x, (int, float)) for x in acc):
        if mu < acc[0]:
            out += (f', which lies below the lowest friction {model} accepted on the scan of '
                    f'this pass ({_g(acc[0])}): at the lower edge of what it accepts')
        elif mu > acc[1]:
            out += (f', which lies above the highest friction {model} accepted on the scan of '
                    f'this pass ({_g(acc[1])}): at the upper edge of what it accepts')
    return out


def _stack_levels(state):
    """{level: converged level dict} of a state's roll stack (L15: a level whose base did not
    converge is left out, with its reason), or (None, reason)."""
    rs = _get(state, 'width', 'roll_stack')
    if not _usable(rs) or not isinstance(rs.get('levels'), dict):
        return None, {}, 'the roll stack is not entered or did not run for this pass'
    lv, bad = {}, {}
    for k in ('pointwise', 'kernel'):
        v = rs['levels'].get(k)
        if not isinstance(v, dict):
            bad[k] = 'not available'
        elif v.get('status') == 'BASE_NOT_CONVERGED':
            bad[k] = 'the roll stack did not converge at this level'
        else:
            lv[k] = v
    return lv, bad, ''


def _kiss_of(level):
    ks = (level or {}).get('kiss_stiffness')
    if not isinstance(ks, dict):
        return None, 'no kiss stiffness at this level'
    st = ks.get('status')
    if st == 'OPEN_GAP':
        return 0.0, ''
    k = ks.get('kiss_stiffness_mean_gauge_n_m')
    if st in ('COMPUTED', 'KISS_SET_CHANGED_WITHIN_STEP') and k is not None and k >= 0:
        return k, ''
    return None, 'no kiss stiffness from the roll stack at this level'


def _modulus(fgc, forces):
    mode = fgc['gap_mode'] if fgc else 'position'
    if mode == 'constant_force':
        return mode, 0.0
    if mode == 'supplied_modulus':
        return mode, fgc['effective_mill_modulus_n_m']
    return mode, forces['stand_mill_modulus_n_m']


def _is_foil(product_id):
    return any(r.matrix == 'foil' for r in bpr.REJECT_LIMITS.get(product_id, ()))


def disturbance_rows(sc, product_id):
    """(sizes by key, one row per disturbance with its status and sentence): the size you
    stated, else a typical size from the literature where the tool's sources give one (with
    its source and read tag), else "not assessed: needs your value" (open point O5)."""
    d = sc.get('disturbances') or {}
    foil = _is_foil(product_id)
    sizes, rows = {}, []
    for k in stg.DISTURBANCE_KEYS:
        v, words = d.get(k), stg.DISTURBANCE_WORDS[k]
        dflt = stg.DISTURBANCE_DEFAULTS.get(k)
        row = {'key': k, 'what': words, 'value_fraction': None, 'sources': [], 'read_tag': ''}
        if v is not None:
            row.update(status='STATED_BY_YOU', value_fraction=v, read_tag=stg.ENTERED_TAG,
                       sentence=f'{_cap(words)}: {q(v, "fraction")}, entered by you, not '
                                'verified.')
        elif k == 'entry_thickness_fraction':
            row.update(status='CARRIED_FROM_THE_PASS_BEFORE',
                       sentence=f'{_cap(words)}: as the passes before it leave it (the first '
                                'pass starts from the stock); enter a measured value to use '
                                'it instead.')
        elif dflt and (dflt['products'] == 'every' or foil):
            v = dflt['value']
            row.update(status='TYPICAL_SIZE_FROM_THE_LITERATURE', value_fraction=v,
                       sources=list(dflt['sources']), read_tag=dflt['read_tag'],
                       sentence=(f'{_cap(words)}: {q(v, "fraction")}, a typical size from the '
                                 f'literature ({dflt["what"]}; {", ".join(dflt["sources"])}, '
                                 f'read as {dflt["read_tag"]}), not a value of your mill.'))
        else:
            why = ('the typical size in the tool\'s sources is for foil stock'
                   if dflt else 'no typical size is published in the tool\'s sources')
            row.update(status='NOT_ASSESSED_NEEDS_YOUR_VALUE',
                       sentence=f'{_cap(words)}: not assessed: needs your value ({why}).')
        sizes[k] = v if k != 'entry_thickness_fraction' else None
        rows.append(row)
    return sizes, rows


def _cap(t):
    return t[:1].upper() + t[1:]


def _loop_decider(ctx, p, g_abs, lam):
    """The credit of the entered gauge loop at one pass for one gauge response (a callable for
    ``setup_targets.pass_budget``): |S| of the loop at the frequency of the once-per-revolution
    disturbance, when the loop is stable there and the tension trim it needs stays inside its
    limit; else no credit (factor 1) with the reason."""
    fgc = ctx.case.get('foil_gauge_control')
    src = p['src']

    def decide(p_sum_open):
        if fgc is None:
            return 1.0, {'status': 'NO_GAUGE_LOOP_ENTERED'}
        if not p_sum_open > 0:
            return 1.0, {'status': 'NOT_CREDITED_NOTHING_PERIODIC'}
        if lam is None:
            return 1.0, {'status': 'NOT_CREDITED_PERIOD_NOT_KNOWN'}
        key = p['label']
        if key not in ctx.loops:
            ctx.loops[key] = stg.gauge_loop(fgc, (ctx.case.get('measurement') or {}).get(
                'thickness_gauge'), src['exit_speed_m_s'], src['exit_speed_m_s'] / lam)
        lp = ctx.loops[key]
        info = {'frequency_hz': lp['frequency_hz'], 'magnitude': lp['magnitude'],
                'stability_status': lp['stability_status']}
        if lp['stable'] is not True:
            return 1.0, dict(info, status='NOT_CREDITED_LOOP_NOT_STABLE')
        g_se = g_abs['dh_dentry_tension_m_per_pa']
        if g_se == 0:
            return 1.0, dict(info, status='NOT_CREDITED_NO_TENSION_LEVER')
        limit = fgc['tension_trim_limit_fraction'] * src['entry_tension_pa']
        trim = p_sum_open * src['exit_thickness_m'] / abs(g_se)
        info.update(trim_needed_pa=trim, trim_limit_pa=limit)
        if not trim <= limit:
            return 1.0, dict(info, status='NOT_CREDITED_TRIM_SATURATES')
        return lp['magnitude'], dict(info, status='CREDITED')
    return decide


def gauge_block(ctx, sc, stock=None, carry0=None):
    """``setup_check.gauge_tolerance``: per checked pass the elasticities of each gauge response
    (gap open; work rolls touching outside the strip, each level of the roll model), the budget
    chain over the route and what it rests on. The rows read it. ``stock`` and ``carry0``
    (package 7, a part of the route re-solved on its own): the stock gauge of the whole route
    and, per gauge response, the variation carried into the first pass of ``ctx.checked``
    (default: the stock variation)."""
    case = ctx.case
    fgc = case.get('foil_gauge_control')
    sizes, drows = disturbance_rows(sc, ctx.product_id)
    entry_override = (sc.get('disturbances') or {}).get('entry_thickness_fraction')
    d_coil = (case.get('kinematics') or {}).get('entry_coil_diameter_m')
    if stock is None:
        stock = ctx.checked[0]['src']['entry_thickness_m'] if ctx.checked else None
    entered_k = fgc['kiss_stiffness_n_m'] if fgc else None
    steps = {e: [] for e in GAUGE_ESTIMATES}
    info = []
    for p in ctx.checked:
        src = p['src']
        state, why = _state_of(ctx, p)
        lam = (stg.wavelength_m(d_coil, stock, src['exit_thickness_m'])
               if d_coil and stock else None)
        ent = {'label': p['label'], 'pass_name': pass_name(p['label'], src, p['is_case_pass']),
               'is_case_pass': p['is_case_pass'], 'wavelength_m': lam,
               'frequency_hz': None if lam is None else src['exit_speed_m_s'] / lam,
               'elasticities': {}, 'kiss_stiffness_n_m': {}, 'reasons': {}}
        forces, fwhy = (None, why) if state is None else _forces_of(ctx, p, state)
        ent['status'] = ('NOT_SELECTED' if why == 'NOT_SELECTED' else
                         'COMPUTED' if forces else 'NOT_ASSESSABLE')
        ent['reason'] = '' if forces or why == 'NOT_SELECTED' else fwhy
        kiss = {}
        if forces:
            mode, modulus = _modulus(fgc, forces)
            ent.update(gap_mode=mode, mill_modulus_n_m=modulus,
                       bite_model=forces.get('bite_model'),
                       friction_slope_per_m_s=forces.get('friction_slope_per_m_s'))
            lv, bad, swhy = _stack_levels(state)
            kiss['gap_open'] = (entered_k if entered_k is not None else 0.0, '')
            for est, level in STACK_LEVEL_OF.items():
                if lv is None:
                    kiss[est] = (None, swhy)
                elif level in bad:
                    kiss[est] = (None, bad[level])
                else:
                    kiss[est] = _kiss_of(lv[level])
            ent['edge_drop_m'] = {k: _get(v, 'base', 'edge_drop_m')
                                  for k, v in (lv or {}).items()}
            if _off_centre(lv):           # SPEC30 package 8 (added key, off centre only)
                ent['off_centre'] = True
                for est in ('rolls_touch', 'rolls_touch_other'):
                    kiss[est] = (None, OFF_CENTRE_THICKNESS_REASON)
        override = (stg.stock_carry(entry_override) if p['is_case_pass'] and entry_override
                    else None)
        for est in GAUGE_ESTIMATES:
            e = None
            if forces:
                k, kwhy = kiss[est]
                ent['kiss_stiffness_n_m'][est] = k
                if k is None:
                    ent['reasons'][est] = kwhy
                else:
                    try:
                        e, g = stg.elasticities(forces['forces'], modulus, k, src,
                                                forces.get('friction_slope_per_m_s'),
                                                forces.get('rate_sensitivity'))
                    except bproc.SECTION_ERRORS as exc:
                        ent['reasons'][est] = ('no static gauge solution for this response ('
                                               + str(exc) + ')')
                        e = None
            ent['elasticities'][est] = e
            steps[est].append({'e': e, 'loop': (_loop_decider(ctx, p, g, lam) if e else 1.0),
                               'carry_in': override})
        info.append(ent)
    stock_carry = stg.stock_carry(sizes['stock_thickness_fraction'])
    for est in GAUGE_ESTIMATES:
        c0 = stock_carry if carry0 is None else carry0.get(est)
        for ent, b in zip(info, stg.chain(steps[est], sizes, c0)):
            ent.setdefault('budgets', {})[est] = b
            for t in (b or {}).get('terms') or []:
                t['words'] = term_words(t)
    out = {'status': 'COMPUTED', 'not_supplied': False,
           'gap_mode': (fgc['gap_mode'] if fgc else 'position'),
           'gap_mode_source': ('foil_gauge_control.gap_mode' if fgc else
                               'no foil gauge control entered: position control with the '
                               'stand\'s mill modulus'),
           'gauge_loop': ('the foil gauge control entered (its loop at each pass\'s speed)'
                          if fgc else 'none entered: no gauge control is credited'),
           'disturbances': drows, 'entry_coil_diameter_m': d_coil, 'stock_gauge_m': stock,
           'passes': info, 'sizes': sizes,
           'carry_rule': ('the entry gauge of each pass varies as the pass before leaves it '
                          '(its worst-case sum for the sum, its root-sum-square for the '
                          'root-sum-square); the first pass starts from the stock; an entered '
                          'entry-gauge variation replaces the carried one on the pass under '
                          'study'),
           'held': GAP_MODE_WORDS[fgc['gap_mode'] if fgc else 'position'],
           'what_it_is': ('The gauge variation the model expects from the stated disturbances '
                          'at ' + GAP_MODE_WORDS[fgc['gap_mode'] if fgc else 'position']
                          + ', not a prediction of the mill\'s gauge performance.'),
           'basis': list(GAUGE_BASIS)}
    return out


TERM_WORDS = {'entry_thickness': 'entry-gauge variation carried in',
              'flow_stress': 'hardness', 'friction': 'friction', 'entry_tension': 'entry tension',
              'exit_tension': 'exit tension', 'exit_speed': 'speed'}
NO_EFFECT = 'no effect at this point (below what the model resolves)'


def term_words(t):
    """One contribution of the budget in words (L17: an elasticity below the measured
    accuracy of the elasticities prints "no effect", never a rounding-level number)."""
    what = TERM_WORDS[t['key']]
    if abs(t['elasticity']) < ELASTICITY_ACCURACY:
        return f'{what}: {NO_EFFECT}'
    return f'{what}: {q(t["contribution"], "fraction")} of the gauge'


GAUGE_BASIS = (
    'Elasticities e = (x/h) dh/dx of each pass from its own roll-gap force derivatives at the '
    'held setting of the gap mode (foil gauge sensitivities; without a foil gauge control '
    'entered, position control with the stand\'s mill modulus); the gap open, and with the '
    'kiss stiffness of the roll model at each of its two levels where the work rolls touch '
    'outside the strip. Linear about the operating point (within 0.1 % of re-solved states for '
    '2 to 5 % steps, P4R 3.4).',
    'Contribution of each disturbance |e| times its size; worst-case sum (the status) and '
    'root-sum-square (beside) [D, SPEC24: analyst choice of the two combinations]; the entry '
    'gauge of each pass as the pass before leaves it [derived in SPEC24: the pass chain].',
    'The hardness variation is once per revolution of the entry coil, wavelength pi D H/h at '
    'each pass exit [derived in SPEC24]; by weight, its mean over the weighed piece keeps '
    '|sin(pi L/lambda)/(pi L/lambda)| of it [derived in SPEC24: mean of a sinusoid over a '
    'window]; without the piece size it counts at full size. An entered gauge loop multiplies '
    'it by |S| at its frequency when the loop is stable there and its tension trim stays '
    'inside the limit; nothing else is credited to a loop.',
    'A local limit (and a class whose standard does not say how it is judged) is compared with '
    'the budget plus the edge drop of the roll model over the gauge [D, SPEC24: a local reading '
    'may fall anywhere across the width].',
)


# ---- the classes of the product at the last checked pass
def _thickness_classes(ctx):
    t = ctx.sc.get('targets') or {}
    if t.get('thickness_tolerance'):
        c = stg.entered_thickness_class(t['thickness_tolerance'])
        c['selected'] = True
        return [c]
    classes = stg.thickness_classes(ctx.product_id)
    sel = (stg.select_classes([c['name'] for c in classes], t['thickness_class'])
           if t.get('thickness_class') else None)
    for i, c in enumerate(classes):
        c['origin'] = 'catalogue_confirmed' if t.get('confirmed') else 'catalogue'
        c['selected'] = sel is None or i in sel
    if sel is None:
        # SPEC29 A12 fix 8: no class entered and the standard names the one it supplies then
        d = stg.default_class(ctx.product_id, [c['name'] for c in classes])
        if d is not None:
            for i, c in enumerate(classes):
                c['standard_default'] = i == d
    return classes


def _class_status(c, h, width):
    if not c['selected']:
        return 'NOT_SELECTED'
    if c['kind'] == 'areal':
        return 'AREAL_WEIGHT_NOT_COMPARED'
    if c['kind'] not in ('relative', 'absolute'):
        return 'OTHER_UNIT_NOT_COMPARED'
    if not stg.in_band(h, c['gauge_band']):
        return 'NOT_AT_THIS_GAUGE'
    if not stg.in_band(width, c['width_band']):
        return 'NOT_AT_THIS_WIDTH'
    if c['judged_by'] == 'average':
        return 'LOT_OR_COIL_AVERAGE_NOT_COMPARED'
    if c.get('standard_default') is False:
        return 'TIGHTER_CLASS_NOT_ORDERED'
    return 'COMPARED'


def _piece(ctx, c):
    """(piece length along the strip, where it comes from) or (None, why)."""
    t = ctx.sc.get('targets') or {}
    if t.get('weighed_piece_length_m'):
        return t['weighed_piece_length_m'], 'the weighed piece length you entered'
    if c.get('piece_area_m2'):
        # [D, SPEC24: analyst choice] the piece of the standard is taken as square (the
        # records that give an area describe a 100 x 100 mm piece)
        return math.sqrt(c['piece_area_m2']), 'the side of the standard\'s weighed piece'
    return None, 'the weighed piece size is not stated'


def _class_values(ctx, c, ent, budgets):
    """Per estimate the variation a class is judged with: the mean over the weighed piece for a
    class judged by weight, the budget plus the edge drop for a local one."""
    how = {'judged_by': c['judged_by'], 'averaging_factor': 1.0, 'piece_length_m': None,
           'edge_drop_fraction': 0.0}
    added, avg = 0.0, 1.0
    h = ent['_src']['exit_thickness_m']
    if c['judged_by'] == 'by_weight':
        L, where = _piece(ctx, c)
        how.update(piece_length_m=L, piece_from=where)
        if L is not None and ent['wavelength_m'] is not None:
            avg = stg.averaging_factor(L, ent['wavelength_m'])
            how['averaging_factor'] = avg
        else:
            how['averaging_note'] = ('counted at full size (an upper bound): '
                                     + (where if L is None else 'the entry coil diameter is '
                                        'not entered, so the wavelength is not known'))
    else:
        eds = [abs(v) for v in (ent.get('edge_drop_m') or {}).values() if v is not None]
        if eds:
            added = max(eds) / h
            how['edge_drop_fraction'] = added
        else:
            how['edge_note'] = (OFF_CENTRE_THICKNESS_REASON if ent.get('off_centre') else
                                'no edge drop of the roll model for this pass, so none is added')
    vals = {}
    for est, b in budgets.items():
        if b is not None:
            vals[est] = stg.totals(b['exit'], avg, added)
    return vals, how


def _limit_fraction(c, h):
    # L7: an absolute class (m) over the exit gauge of the pass (m) gives a share of the gauge
    return c['plus_minus'] if c['kind'] == 'relative' else c['plus_minus'] / h


def _estimate_names(ctx):
    return {'gap_open': ('with the kiss stiffness you entered'
                         if (ctx.case.get('foil_gauge_control') or {}).get('kiss_stiffness_n_m')
                         is not None else 'with the gap open'),
            'rolls_touch': 'with the work rolls touching outside the strip',
            'rolls_touch_other': 'by the roll model\'s other estimate of the touching rolls'}


def _status_estimates(ctx, vals, lim, key='sum'):
    """The estimates the status uses: the two gauge responses; one when they are the same
    number (the rolls touch nowhere up to this pass) or the second is not available."""
    names = _estimate_names(ctx)
    est = [{'name': names[e], 'value': vals[e][key], 'rss': vals[e].get('rss'), 'limit': lim,
            'estimate': e} for e in STATUS_ESTIMATES if e in vals]
    if len(est) == 2 and est[0]['value'] == est[1]['value']:
        est = est[:1]
        est[0]['same_for_both'] = True
    return est


def _choose(ctx, classes, ent, budgets, value_of=None, estimates_of=None):
    """Judge every class that applies; the row takes the one with the smallest margin
    fraction (ties: catalogue order). A tighter class the order does not name is judged too, for
    the words beside the limit, and never sets the row (SPEC29 A12 fix 8). ``estimates_of(vals, limit)``: the estimates the status
    uses (default ``_status_estimates``)."""
    h, width = ent['_src']['exit_thickness_m'], ctx.case['pass']['width_m']
    best = None
    for i, c in enumerate(classes):
        c['status'] = _class_status(c, h, width)
        c['limit_fraction'] = _limit_fraction(c, h) if c['kind'] in ('relative',
                                                                     'absolute') else None
        if c['status'] not in ('COMPARED', 'TIGHTER_CLASS_NOT_ORDERED'):
            continue
        vals, how = value_of(c) if value_of else _class_values(ctx, c, ent, budgets)
        c['how'] = how
        est = (estimates_of(vals, c['limit_fraction']) if estimates_of
               else _status_estimates(ctx, vals, c['limit_fraction']))
        if not est:
            continue
        j = judge(est, 'maximum')
        c['judged'] = {'status': j['status'], 'margin_fraction': j['margin_fraction'],
                       'values': {e['estimate']: e['value'] for e in est}}
        if c['status'] != 'COMPARED':
            continue
        key = (j['margin_fraction'] if j['margin_fraction'] is not None else math.inf, i)
        if best is None or key < best[0]:
            best = (key, c, est, j, vals)
    return best


def _class_words(c):
    tag = READ_TAGS.get(c['read_tag'], c['read_tag'])
    return _plain_std(c['name']) + ('' if c['origin'] == 'entered' else
                                    f' ({", ".join(c["sources"])}, read as {tag})')


_TIGHTER_VERDICT = {'WITHIN_LIMIT': 'within', 'WITHIN_FOR_EVERY_ESTIMATE': 'within for each '
                    'estimate', 'OUTSIDE_LIMIT': 'outside', 'OUTSIDE_FOR_EVERY_ESTIMATE':
                    'outside for each estimate', 'DEPENDS_ON_THE_ESTIMATE':
                    'depends on the estimate'}


def _tighter_words(classes):
    """The classes of the product an order can name, beside the one the standard supplies
    without that (SPEC29 A12 fix 8): each with its limit and how this pass compares."""
    out = [f'{q(c["limit_fraction"], "fraction")} ({_plain_std(c["name"])}): '
           + _TIGHTER_VERDICT.get(c['judged']['status'], c['judged']['status'])
           for c in sorted((c for c in classes if c['status'] == 'TIGHTER_CLASS_NOT_ORDERED'
                            and c.get('judged')), key=lambda c: -c['limit_fraction'])]
    if not out:
        return ''
    return (' If the order names a tighter class, compare with that one: ' + '; '.join(out)
            + '. Pick the class of the order to have the tool judge against it.')


def _applied_words(classes, c, applying):
    """Why this class sets the limit."""
    if c.get('standard_default'):
        return ', ' + stg.DEFAULT_CLASS_WORDS
    return (f', the tightest of the {len(applying)} classes that apply here'
            if len(applying) > 1 else '')


def _not_compared_words(classes):
    out = []
    for c in classes:
        if c['status'] in ('COMPARED', 'NOT_SELECTED', 'TIGHTER_CLASS_NOT_ORDERED'):
            continue
        out.append(f'{q(c["plus_minus"], "fraction" if c["kind"] == "relative" else "m")} '
                   if c['kind'] in ('relative', 'absolute') else '')
        out[-1] += f'{_plain_std(c["name"])}: {CLASS_STATUS_WORDS[c["status"]]}'
    return out


def _budget_tail(ctx, ent, budget):
    """The sentences every gauge row ends with: what the disturbances are, what is missing,
    what the number is (and is not) and whether a gauge loop is credited."""
    g = ctx.gauge
    short = stg.DISTURBANCE_SHORT
    have = [r for r in g['disturbances'] if r['status'] in ('STATED_BY_YOU',
                                                            'TYPICAL_SIZE_FROM_THE_LITERATURE')]
    need = [r for r in g['disturbances'] if r['status'] == 'NOT_ASSESSED_NEEDS_YOUR_VALUE']
    s = ' Disturbances counted: ' + '; '.join(
        f'{short[r["key"]]} {q(r["value_fraction"], "fraction")} ('
        + ('entered by you' if r['status'] == 'STATED_BY_YOU' else
           f'a typical size from the literature, {", ".join(r["sources"])}, read as '
           f'{r["read_tag"]}') + ')' for r in have) + '.'
    if need:
        s += (' Not counted, as no typical size is published (enter yours): '
              + ', '.join(short[r['key']] for r in need) + '.')
    if budget and budget.get('missing'):
        s += (' Not counted on this pass, as the tool has no elasticity for it: '
              + ', '.join(short[k] for k in budget['missing']) + ' (it needs the oil and '
              'friction inputs).')
    if any(t['key'] == 'exit_speed' for t in (budget or {}).get('terms') or []):
        # SPEC24 package 8: the sum keeps the budget's own speed term (said here)
        s += (' The speed term of this sum is the budget\'s own estimate (the mean slope of '
              f'{law_words(ctx.case)} between {_g(_SLOPE_A)} and {_g(_SLOPE_B)} m/s); '
              'the speed-change row gives it from re-solved states at each friction end where '
              'the sensitivity run covers the pass.')
    s += ' ' + BUDGET_WHAT.format(held=g['held'])
    loop = (budget or {}).get('loop') or {}
    st = loop.get('status')
    if st in (None, 'NO_GAUGE_LOOP_ENTERED'):
        s += ' No gauge control is credited: no gauge loop is entered.'
    elif st == 'CREDITED':
        s += (f' The gauge loop you entered is credited for the once-per-revolution part only: '
              f'at {q(loop["frequency_hz"], "Hz")} it leaves '
              f'{_pct(loop["magnitude"])} of it on this pass.')
    elif st == 'NOT_CREDITED_TRIM_SATURATES':
        s += (' The gauge loop you entered is not credited on this pass: its tension trim would '
              f'need {q(loop["trim_needed_pa"], "Pa")}, above its limit of '
              f'{q(loop["trim_limit_pa"], "Pa")}.')
    else:
        s += ' The gauge loop you entered is not credited on this pass: ' + {
            'NOT_CREDITED_LOOP_NOT_STABLE': 'it is not stable at this pass\'s speed',
            'NOT_CREDITED_NO_TENSION_LEVER': 'the gauge does not respond to entry tension here',
            'NOT_CREDITED_PERIOD_NOT_KNOWN': ('the entry coil diameter is not entered, so the '
                                              'frequency of the disturbance is not known'),
            'NOT_CREDITED_NOTHING_PERIODIC': 'nothing periodic is left for it to act on',
        }[st] + '.'
    return s


def _own_scope(ctx, row, p):
    """Where a package 6 row's values come from, and its scope as package 5 words it: on the
    pass under study the table has the class on every checked pass when each has its own
    state."""
    row['computed_from'] = 'main_result' if p['is_case_pass'] else SUB_PATH
    row['scope'] = ctx.case_scope if p['is_case_pass'] else 'this_pass'


def _fill_thickness(ctx, row, p):
    """Thickness against the tolerance (SPEC24 package 6): the budget of this pass; on the last
    checked pass against the product's tolerance classes, on earlier passes the value only."""
    ent = ctx.gauge_by_label[p['label']]
    if ent['status'] == 'NOT_SELECTED':
        row.update(status='CASE_PASS_ONLY', scope='case_pass_only', case_label=ctx.case_label,
                   case_name=ctx.case_name, not_selected=isinstance(ctx.per_pass, list))
        return row
    _own_scope(ctx, row, p)
    budgets = {e: b for e, b in ent['budgets'].items() if b is not None}
    if ent['status'] != 'COMPUTED' or not budgets:
        why = ent['reason'] or ('the pass before it has no gauge budget, so the entry-gauge '
                                'variation it leaves is not known; compute every pass, or enter '
                                'the entry-gauge variation of the pass under study')
        return _not_assessable(row, why, _engine_reason(ctx, p))
    names = _estimate_names(ctx)
    raw = {e: {'sum': b['sum'], 'rss': b['rss']} for e, b in budgets.items()}
    est = _status_estimates(ctx, raw, None)
    row.update(value=max(e['value'] for e in est), value_unit='fraction',
               value_rss=max(e['rss'] for e in est),
               value_range=[min(e['value'] for e in est), max(e['value'] for e in est)],
               estimates=[{'name': e['name'], 'value': e['value'], 'rss': e['rss']}
                          for e in est] if len(est) > 1 else None,
               estimates_of='the gauge response with the gap open and with the work rolls '
                            'touching outside the strip',
               quantity='gauge variation as a share of the gauge (worst-case sum)',
               budget_reasons=dict(ent['reasons']))
    if any(e in budgets for e in ('rolls_touch', 'rolls_touch_other')):
        _flat_rolls(ctx, row)          # SPEC30 package 2: the estimate with the rolls touching
    off = OFF_CENTRE_THICKNESS_REASON if ent.get('off_centre') else None
    if off:
        row['rolls_touching_reason'] = off         # SPEC30 package 8 (added key)
    what = _gauge_value_words(ctx, est, raw, off)
    last = _is_last(ctx, p)
    tail = _budget_tail(ctx, ent, budgets.get('gap_open') or next(iter(budgets.values())))
    if not last:
        row.update(status='NO_PUBLISHED_LIMIT',
                   _own=(f'{row["plain_name"]} on {row["pass_name"]}: {what}; the product\'s '
                         'tolerance applies to the finished strip, so no limit is compared on '
                         'this pass.' + tail))
        return row
    if ctx.doubled == 'yes':
        return _not_assessable(row, 'the product\'s tolerance applies to the foil after the '
                                    'doubled last pass, which is shown apart as an estimate')
    classes = _thickness_classes(ctx)
    ent['_src'] = p['src']
    best = _choose(ctx, classes, ent, budgets)
    ctx.gauge['classes'] = [_class_out(c) for c in classes]
    if best is None:
        if not classes:
            row.update(status='NO_PUBLISHED_LIMIT',
                       _own=(f'{row["plain_name"]} on {row["pass_name"]}: {what}; no published '
                             'tolerance was found for this product.' + tail))
            return row
        nc = _not_compared_words(classes)
        st = ('LIMIT_IN_ANOTHER_UNIT_NOT_COMPARED'
              if any(c['status'] in ('LOT_OR_COIL_AVERAGE_NOT_COMPARED',
                                     'AREAL_WEIGHT_NOT_COMPARED', 'OTHER_UNIT_NOT_COMPARED')
                     for c in classes) else 'NO_PUBLISHED_LIMIT')
        row.update(status=st, _own=(
            f'{row["plain_name"]} on {row["pass_name"]}: {what}; no tolerance class of the '
            f'product can be compared at {q(p["src"]["exit_thickness_m"], "m")}: '
            + '; '.join(nc) + '.' + tail))
        return row
    _, c, est, j, vals = best
    row.update(j)
    row.update(value=max(e['value'] for e in est), value_range=[min(e['value'] for e in est),
                                                                 max(e['value'] for e in est)],
               value_rss=max(e['rss'] for e in est),
               estimates=[{'name': e['name'], 'value': e['value'], 'rss': e['rss']}
                          for e in est] if len(est) > 1 else None,
               limit=c['limit_fraction'], limit_kind='maximum', limit_unit='fraction',
               tolerance_class=c['name'], judged_how=c['how'],
               limit_source=_source(c['name'], c['sources'], c['read_tag'], c['limit_text']))
    if c['origin'] == 'entered':
        row['limit_origin'] = 'entered'
    applying = [x for x in classes if x['status'] == 'COMPARED']
    what_c = _gauge_value_words(ctx, est, vals, off)
    lim = (f'at most {q(c["limit_fraction"], "fraction")}'
           + ('' if c['kind'] == 'relative' else
              f' ({q(c["plus_minus"], "m")} on {q(p["src"]["exit_thickness_m"], "m")})'))
    if c['origin'] == 'entered':
        src = 'entered by you'
    else:
        src = f'published: {_class_words(c)}' + _applied_words(classes, c, applying) + (
            ', which you marked as your target' if c['origin'] == 'catalogue_confirmed' else '')
    verdict = (_ESTIMATE_VERDICT[j['status']] if j['status'] in _ESTIMATE_VERDICT
               else ('Within the limit.' if j['status'] == 'WITHIN_LIMIT'
                     else 'Outside the limit.'))
    row['_core'] = (f'{row["plain_name"]} on {row["pass_name"]}: {what_c}; limit {lim}, {src}. '
                    f'{verdict}' + _room(row) + _tighter_words(classes) + _judged_words(c))
    row['_own'] = row['_core'] + tail
    return row


def _measurement_noise(ctx, row, p):
    """``measurement_noise`` of the thickness row of the last checked pass (SPEC29 package
    15): the entered or the vendor's noise against the compared tolerance band; the row's
    status, value and sentence are unchanged and nothing is added to the budget."""
    band = row.get('limit') if row.get('limit_unit') == 'fraction' else None
    gauge = (ctx.case.get('measurement') or {}).get('thickness_gauge')
    return stg.measurement_noise(gauge, p['src']['exit_thickness_m'], band,
                                 doubled=ctx.doubled == 'yes')


def _gauge_value_words(ctx, est, vals, other_why=None):
    names = _estimate_names(ctx)
    if len(est) == 1:
        e = est[0]
        # SPEC30 package 8: with an off-centre strip the words say why the other is missing
        why = 'the other response is not available' if other_why is None else other_why
        both = (' (the work rolls do not touch outside the strip on this pass or before it, so '
                'both gauge responses are the same)' if e.get('same_for_both') else
                ' (' + names[e['estimate']] + '; ' + why + ')'
                if len([x for x in STATUS_ESTIMATES if x in vals]) < 2 else '')
        s = (f'{q(e["value"], "fraction")} of the gauge if every stated disturbance acts at once '
             f'in the worst direction ({q(e["rss"], "fraction")} if they are independent){both}')
    else:
        s = (f'{q(est[0]["value"], "fraction")} of the gauge {est[0]["name"]} and '
             + ' and '.join(f'{q(e["value"], "fraction")} {e["name"]}' for e in est[1:])
             + ', if every stated disturbance acts at once in the worst direction ('
             + ' and '.join(q(e['rss'], 'fraction') for e in est)
             + ' if they are independent)')
    other = vals.get('rolls_touch_other')
    if other is not None and 'rolls_touch' in vals and other['sum'] != vals['rolls_touch']['sum']:
        s += f'; {q(other["sum"], "fraction")} {names["rolls_touch_other"]}'
    return s


def _judged_words(c):
    how = c.get('how') or {}
    jb = c['judged_by']
    if jb == 'by_weight':
        if how.get('averaging_note'):
            return (' Judged by weight; the hardness part is ' + how['averaging_note'] + '.')
        return (f' Judged by weight over a piece of {q(how["piece_length_m"], "m")} ('
                f'{how["piece_from"]}): the mean keeps {_pct(how["averaging_factor"])} of the '
                'once-per-revolution part.')
    lead = (' The standard does not say how thickness is judged, so it is read as a local '
            'limit' if c['record_judged_by'] == 'not_stated' else ' Judged as a local reading')
    if how.get('edge_note'):
        return lead + '; ' + how['edge_note'] + '.'
    return (lead + f': the edge drop of the roll model, {q(how["edge_drop_fraction"], "fraction")}'
            ' of the gauge, is added.')


def _class_out(c):
    out = {k: c.get(k) for k in ('name', 'record', 'kind', 'unit', 'plus_minus', 'judged_by',
                                 'judged_by_from', 'record_judged_by', 'gauge_band',
                                 'width_band', 'sources', 'read_tag', 'origin', 'status',
                                 'limit_fraction', 'how', 'judged', 'condition', 'high',
                                 'standard_default')
           if k in c}
    out['status_words'] = CLASS_STATUS_WORDS.get(c.get('status'), 'compared')
    return out


def _fill_off_gauge(ctx, row, p):
    """Thickness change at a speed change (SPEC24 package 6): the speed term of the budget, the
    gauge change of this pass for the speed change you state, against the product's tolerance
    on the last checked pass. No typical size of a speed change is published: without your
    value it is not assessed."""
    ent = ctx.gauge_by_label[p['label']]
    state, _ = _state_of(ctx, p)
    if state is not None:
        row['engine_values'] = _engine_speed_values(state, p)
    if ent['status'] == 'NOT_SELECTED':
        row.update(status='CASE_PASS_ONLY', scope='case_pass_only', case_label=ctx.case_label,
                   case_name=ctx.case_name, not_selected=isinstance(ctx.per_pass, list))
        return row
    _own_scope(ctx, row, p)
    d = ctx.gauge['sizes'].get('exit_speed_fraction')
    if ent['status'] != 'COMPUTED':
        return _not_assessable(row, ent['reason'] or 'no gauge sensitivities for this pass',
                               _engine_reason(ctx, p))
    rs = (getattr(ctx, 'speed_resolved', None) or {}).get(p['label'])
    own = ent.get('friction_slope_per_m_s') is not None
    row['speed_term_source'] = ('resolved_states' if rs is not None else
                                'budget_own_estimate' if own else 'none')
    if d is None:
        then = (' Once it is entered, the speed term comes from the re-solved states of the '
                'sensitivity run at each friction end.' if rs is not None else
                ' Once it is entered, ' + _lc_first(own_speed_term(ctx.case)) if own else '')
        row.update(status='NOT_ASSESSED_NEEDS_YOUR_VALUE', _own=(
            f'{row["plain_name"]} on {row["pass_name"]}: not assessed: needs your value: the '
            'size of the speed change at the head and tail of the coil, as a share of the '
            'running speed (no typical size is published in the tool\'s sources).' + then))
        return row
    if rs is not None:
        return _fill_off_gauge_resolved(ctx, row, p, ent, rs, d)
    vals = {}
    for e, el in ent['elasticities'].items():
        if el is not None and el.get('exit_speed') is not None:
            v = abs(el['exit_speed']) * d
            vals[e] = {'sum': v, 'rss': v}
    if not vals:
        return _not_assessable(row, 'the speed term needs the oil and friction inputs, which '
                                    'give the friction against speed')
    est = _status_estimates(ctx, vals, None)
    row.update(value=max(e['value'] for e in est), value_unit='fraction',
               value_range=[min(e['value'] for e in est), max(e['value'] for e in est)],
               estimates=[{'name': e['name'], 'value': e['value']} for e in est]
               if len(est) > 1 else None,
               estimates_of='the gauge response with the gap open and with the work rolls '
                            'touching outside the strip',
               quantity='gauge change at the stated speed change, as a share of the gauge')
    what = (' and '.join(f'{q(e["value"], "fraction")} {e["name"]}' for e in est)
            if len(est) > 1 else q(est[0]['value'], 'fraction'))
    what = (f'{what} of the gauge for a speed change of {q(d, "fraction")} (entered by you), '
            'at a held setting')
    law = (' ' + own_speed_term(ctx.case) + SPEED_LAW_WORDS
           if ent.get('friction_slope_per_m_s') is not None else '')
    if not _is_last(ctx, p):
        row.update(status='NO_PUBLISHED_LIMIT', _own=(
            f'{row["plain_name"]} on {row["pass_name"]}: {what}; the product\'s tolerance '
            'applies to the finished strip, so no limit is compared on this pass.' + law))
        return row
    if ctx.doubled == 'yes':
        return _not_assessable(row, 'the product\'s tolerance applies to the foil after the '
                                    'doubled last pass, which is shown apart as an estimate')
    classes = _thickness_classes(ctx)
    ent['_src'] = p['src']

    def value_of(c):
        return vals, {'judged_by': c['judged_by'], 'note': 'a change of the whole strip: no '
                      'averaging and no edge drop'}
    best = _choose(ctx, classes, ent, {}, value_of)
    if best is None:
        row.update(status='NO_PUBLISHED_LIMIT', _own=(
            f'{row["plain_name"]} on {row["pass_name"]}: {what}; no tolerance class of the '
            'product can be compared here.' + law))
        return row
    _, c, est, j, _ = best
    row.update(j)
    row.update(limit=c['limit_fraction'], limit_kind='maximum', limit_unit='fraction',
               tolerance_class=c['name'],
               limit_source=_source(c['name'], c['sources'], c['read_tag'], c['limit_text']))
    if c['origin'] == 'entered':
        row['limit_origin'] = 'entered'
    src = ('entered by you' if c['origin'] == 'entered' else f'published: {_class_words(c)}'
           + (', ' + stg.DEFAULT_CLASS_WORDS if c.get('standard_default') else ''))
    verdict = (_ESTIMATE_VERDICT[j['status']] if j['status'] in _ESTIMATE_VERDICT
               else ('Within the limit.' if j['status'] == 'WITHIN_LIMIT'
                     else 'Outside the limit.'))
    row['_core'] = (f'{row["plain_name"]} on {row["pass_name"]}: {what}; limit at most '
                    f'{q(c["limit_fraction"], "fraction")}, {src}. {verdict}' + _room(row)
                    + _tighter_words(classes))
    row['_own'] = row['_core'] + law
    return row


# SPEC24 package 8: what the speed term of the budget rests on, said in the row
_SLOPE_A, _SLOPE_B = bproc.SLOPE_REFERENCE_SPEEDS_M_S
def law_words(case):
    """The friction law whose mean slope the budget's own speed term reads."""
    return ('the load-sharing law you entered' if bproc.is_load_sharing(case.get('tribology'))
            else 'the tool\'s unfitted placeholder law')


def own_speed_term(case):
    return ('Its speed term is the budget\'s own estimate: the mean slope of '
            f'{law_words(case)} of friction against speed between {_g(_SLOPE_A)} and '
            f'{_g(_SLOPE_B)} m/s times the roll force\'s friction derivative, not re-solved '
            'states (run the sensitivity with the exit speed for re-solved states at each '
            'friction end).')
SPEED_LAW_WORDS = (' Published measurements on steel show another shape of friction against '
                   'speed, and the tool\'s sources hold no such measurement for aluminium '
                   'in kerosene.')
RESOLVED_SPEED_TERM = (
    ' The speed term comes from re-solved states of the sensitivity run at each friction end; '
    'the ends are two model assumptions, not bounds of what the mill does, and a mill can lie '
    'outside both.')
END_STATUS_WORDS = {
    'NO_LINK_IN_MODEL': ('the model has no link from the speed to the roll gap at this end, so '
                         'it gives no speed term (a gap of the model; it says nothing about the '
                         'mill)'),
    'NO_EFFECT_AT_THIS_POINT': NO_EFFECT,
    # SPEC25 package 1: the end of a law you entered where it gives no state
    'OUTSIDE_LAW_RANGE': 'no speed term: the law you entered is not used at the speeds of the '
                         'step',
    'BITE_REFUSED': 'no speed term: the law you entered gives a friction the roll gap refuses '
                    'within the step',
}


def _lc_first(t):
    return t[:1].lower() + t[1:]


def _fill_off_gauge_resolved(ctx, row, p, ent, rs, d):
    """The speed-change row from re-solved states (SPEC24 package 8): each friction end that
    gives a speed term is an estimate of its own with each gauge response; an end without a
    term (no link at that end, no effect, a state that did not finish) gives no number and is
    named in the row. No end is a bound of the mill (A2)."""
    names = _estimate_names(ctx)
    valued, unvalued = [], []
    for end, e in rs['ends'].items():
        if e['status'] in ('LINEAR', 'NONLINEAR') and e['elasticities']:
            got = [(est, abs(e['elasticities'][est]) * d) for est in STATUS_ESTIMATES
                   if est in e['elasticities']]
            if len(got) == 2 and got[0][1] == got[1][1]:
                got = got[:1]
            for est, v in got:
                valued.append({'name': f'{names[est]}, with {e["words"]}', 'value': v,
                               'rss': v, 'estimate': f'{est}|{end}', 'end': end})
        else:
            unvalued.append(f'with {e["words"]}, ' + END_STATUS_WORDS.get(
                e['status'], 'not established (a re-solved state did not finish or changed '
                             'within the step)'))
    row['speed_term'] = {'source': 'resolved_states',
                         'ends': {k: {x: v[x] for x in ('status', 'dforce_du_n_per_m_s',
                                                        'elasticities') if x in v}
                                  for k, v in rs['ends'].items()},
                         'budget_own_elasticities': rs.get('budget_own_elasticities')}
    if not valued:
        return _not_assessable(row, 'the re-solved states give no speed term at any friction '
                                    'end: ' + '; '.join(unvalued))
    row.update(value=max(e['value'] for e in valued), value_unit='fraction',
               value_range=[min(e['value'] for e in valued), max(e['value'] for e in valued)],
               estimates=[{'name': e['name'], 'value': e['value']} for e in valued]
               if len(valued) > 1 else None,
               estimates_of='the gauge response with the gap open and with the work rolls '
                            'touching outside the strip, at each friction end that gives a '
                            'speed term',
               quantity='gauge change at the stated speed change, as a share of the gauge')
    what = ' and '.join(f'{q(e["value"], "fraction")} {e["name"]}' for e in valued)
    what = (f'{what} of the gauge for a speed change of {q(d, "fraction")} (entered by you), '
            'at a held setting')
    tail = ((' ' + _cap('; '.join(unvalued)) + '.') if unvalued else '') + RESOLVED_SPEED_TERM \
        + SPEED_LAW_WORDS
    if not _is_last(ctx, p):
        row.update(status='NO_PUBLISHED_LIMIT', _own=(
            f'{row["plain_name"]} on {row["pass_name"]}: {what}; the product\'s tolerance '
            'applies to the finished strip, so no limit is compared on this pass.' + tail))
        return row
    if ctx.doubled == 'yes':
        return _not_assessable(row, 'the product\'s tolerance applies to the foil after the '
                                    'doubled last pass, which is shown apart as an estimate')
    classes = _thickness_classes(ctx)
    ent['_src'] = p['src']

    def value_of(c):
        return valued, {'judged_by': c['judged_by'], 'note': 'a change of the whole strip: no '
                        'averaging and no edge drop'}
    best = _choose(ctx, classes, ent, {}, value_of,
                   estimates_of=lambda vals, lim: [dict(x, limit=lim) for x in vals])
    if best is None:
        row.update(status='NO_PUBLISHED_LIMIT', _own=(
            f'{row["plain_name"]} on {row["pass_name"]}: {what}; no tolerance class of the '
            'product can be compared here.' + tail))
        return row
    _, c, est, j, _ = best
    row.update(j)
    row.update(limit=c['limit_fraction'], limit_kind='maximum', limit_unit='fraction',
               tolerance_class=c['name'],
               limit_source=_source(c['name'], c['sources'], c['read_tag'], c['limit_text']))
    if c['origin'] == 'entered':
        row['limit_origin'] = 'entered'
    src = ('entered by you' if c['origin'] == 'entered' else f'published: {_class_words(c)}'
           + (', ' + stg.DEFAULT_CLASS_WORDS if c.get('standard_default') else ''))
    verdict = (_ESTIMATE_VERDICT[j['status']] if j['status'] in _ESTIMATE_VERDICT
               else ('Within the limit.' if j['status'] == 'WITHIN_LIMIT'
                     else 'Outside the limit.'))
    row['_core'] = (f'{row["plain_name"]} on {row["pass_name"]}: {what}; limit at most '
                    f'{q(c["limit_fraction"], "fraction")}, {src}. {verdict}' + _room(row)
                    + _tighter_words(classes))
    row['_own'] = row['_core'] + tail
    return row


# ---- flatness
FLAT_UNIT_WORDS = {'m': 'a wave height of {v}', '1/m': '{v} waves per metre',
                   'fraction': 'a height-to-length ratio of {v}'}
CONDITION_WORDS = {
    'in_mill': 'measured in the mill, as the tool computes it',
    'on_line_under_tension': ('read on-line under the line\'s strip tension, which the source '
                              'does not state; the tool\'s value is under this pass\'s exit '
                              'tension of {tension}'),
    'off_line_unlevelled': ('read off-line without levelling: after release the strip may '
                            'relax; the tool\'s value is the one under tension'),
    'not_stated': ('how it is measured is not stated; the tool\'s value is the one in the mill '
                   'under tension'),
}
FLATNESS_WHAT = ('the low-order shape of the roll model at the bending in use plus the steady '
                 'heat stripes; not the whole flatness of the strip')


def _flatness_values(ctx, p):
    """(per roll-model level: the low-order peak plus the stripe peak, and the parts), or
    (None, why)."""
    state, why = _state_of(ctx, p)
    if state is None:
        return None, why
    lv, bad, swhy = _stack_levels(state)
    if lv is None:
        return None, swhy
    st = _get(state, 'width', 'shape', 'steady')
    stripes = None
    if _usable(st):
        stripes = _get(st, 'levels', 'with_feedback', 'peak_abs_i_units')
    out = {}
    for k, v in lv.items():
        lo = _get(v, 'base', 'low_order', 'peak_abs_i_units')
        if lo is None:
            continue
        bf = v.get('bending_for_flat_low_order') or {}
        out[k] = {'low_order_peak_i_units': lo, 'stripe_peak_i_units': stripes,
                  'value_i_units': lo + (stripes or 0.0),
                  'bending_for_flat_n_per_chock': (bf.get('bending_n_per_chock')
                                                   if bf.get('status') == 'FOUND' else None)}
    if not out:
        return None, ((OFF_CENTRE_ROW_REASON if _off_centre(lv) else
                       'the roll stack gave no low-order profile for this pass')
                      + ('; ' + '; '.join(bad.values()) if bad else ''))
    return out, ('' if stripes is not None else 'the steady heat stripes were not computed, so '
                 'only the low-order shape is counted')


def _flat_class_status(c):
    if c['unit'] != 'I_units':
        return 'OTHER_UNIT_NOT_COMPARED'
    if c['condition'] == 'off_line_levelled':
        return 'CONDITION_NOT_COMPARED'
    return 'COMPARED'


def _flatness_classes(ctx):
    t = ctx.sc.get('targets') or {}
    if t.get('flatness_limit'):
        return [stg.entered_flatness_class(t['flatness_limit'])]
    cl = stg.flatness_classes(ctx.product_id)
    for c in cl:
        c['origin'] = 'catalogue_confirmed' if t.get('confirmed') else 'catalogue'
    return cl


def _flat_limit_words(c):
    if c['unit'] == 'I_units':
        return f'{_g(c["high"])} I-units'
    lo, hi = c['low'], c['high']
    if c['unit'] == 'm':
        v = (f'{q(lo, "m")} to {q(hi, "m")}' if lo is not None and lo != hi else q(hi, 'm'))
    elif c['unit'] == 'fraction':
        v = q(hi, 'fraction')
    else:
        v = f'{_g(lo)} to {_g(hi)}' if lo is not None and lo != hi else _g(hi)
    return FLAT_UNIT_WORDS.get(c['unit'], '{v} ' + c['unit']).format(v=v)


def _fill_flatness(ctx, row, p):
    """Flatness (SPEC24 package 6): per roll-model level the largest in-mill flatness of the
    low-order shape at the bending in use plus the steady heat stripes; on the last checked
    pass against the product's limits in I-units where the condition fits, else "limit in
    another unit or condition: not compared" (open point O6: no conversion is built)."""
    if not p['is_case_pass'] and (ctx.states.get(p['label']) or {}).get(
            'status') == 'NOT_SELECTED':
        row.update(status='CASE_PASS_ONLY', scope='case_pass_only', case_label=ctx.case_label,
                   case_name=ctx.case_name, not_selected=isinstance(ctx.per_pass, list))
        return row
    _own_scope(ctx, row, p)
    vals, note = _flatness_values(ctx, p)
    fl = {'label': p['label'], 'pass_name': pass_name(p['label'], p['src'], p['is_case_pass']),
          'levels': vals,
          'note': note, 'what': FLATNESS_WHAT}
    ctx.flat_passes.append(fl)
    if vals is None:
        return _not_assessable(row, note, _engine_reason(ctx, p))
    _flat_rolls(ctx, row)
    words = _level_words(ctx, p)
    est = [{'name': words[k], 'value': v['value_i_units'], 'level': k}
           for k, v in vals.items()]
    one = vals[next(iter(vals))]
    parts = (f'{FLATNESS_WHAT}: low-order shape '
             + ' and '.join(f'{_g(v["low_order_peak_i_units"])}' for v in vals.values())
             + ' I-units, stripes '
             + (f'{_g(one["stripe_peak_i_units"])} I-units' if one['stripe_peak_i_units']
                is not None else 'not computed') + ')')
    row.update(value=max(e['value'] for e in est), value_unit='I-units',
               value_range=[min(e['value'] for e in est), max(e['value'] for e in est)],
               estimates=([{'name': e['name'], 'value': e['value']} for e in est]
                          if len(est) > 1 else None),
               estimates_of=_LEVELS_OF, quantity=FLATNESS_WHAT, flatness_parts=vals)
    val_words = (' and '.join(f'{_g(e["value"])} I-units {e["name"]}' for e in est)
                 if len(est) > 1 else f'{_g(est[0]["value"])} I-units')
    head = f'{row["plain_name"]} on {row["pass_name"]}: {val_words} ({parts}'
    bend = [v['bending_for_flat_n_per_chock'] for v in vals.values()
            if v['bending_for_flat_n_per_chock'] is not None]
    tail = ((f' The bending that would take out the order-2 shape is '
             f'{q(min(bend), "N per chock")}' + (f' to {q(max(bend), "N per chock")}'
                                                 if max(bend) != min(bend) else '')
             + ' (shown beside, not used).') if bend else '') + (f' Note: {note}.' if note
                                                                  else '')
    if not _is_last(ctx, p):
        row.update(status='NO_PUBLISHED_LIMIT', _own=(
            head + '; the product\'s limit applies to the finished strip, so no limit is '
            'compared on this pass.' + tail))
        return row
    if ctx.doubled == 'yes':
        return _not_assessable(row, 'the product\'s limit applies to the foil after the doubled '
                                    'last pass, which is shown apart as an estimate')
    classes = _flatness_classes(ctx)
    best = None
    for i, c in enumerate(classes):
        c['status'] = _flat_class_status(c)
        if c['status'] != 'COMPARED':
            continue
        j = judge([dict(e, limit=c['high']) for e in est], 'maximum')
        c['judged'] = {'status': j['status'], 'margin_fraction': j['margin_fraction']}
        key = (j['margin_fraction'] if j['margin_fraction'] is not None else math.inf, i)
        if best is None or key < best[0]:
            best = (key, c, j)
    ctx.flat_classes = [_class_out(c) for c in classes]
    if best is None:
        if not classes:
            row.update(status='NO_PUBLISHED_LIMIT', _own=(
                head + '; no published flatness limit was found for this product.' + tail))
            return row
        c = classes[0]
        if c['status'] == 'CONDITION_NOT_COMPARED':
            why = (f'The limit is {_flat_limit_words(c)} ({_plain_std(c["name"])}); levelling '
                   'is not modelled and the tool\'s value is the one in the mill under tension, '
                   'so the two are not compared.')
        else:
            why = (f'The limit is {_flat_limit_words(c)} ({_plain_std(c["name"])}'
                   + (f', {_plain_std(c["measured_as"])}' if c.get('measured_as') else '')
                   + '); the tool computes flatness in I-units and has no sourced conversion, '
                   'so the two are not compared.')
        more = len(classes) - 1
        row.update(status='LIMIT_IN_ANOTHER_UNIT_NOT_COMPARED', _own=(
            head + '. ' + why + (' The other limit of the product is in another unit or '
                                 'condition too.' if more == 1 else
                                 f' The other {more} limits of the product are in another unit '
                                 'or condition too.' if more else '') + tail))
        return row
    _, c, j = best
    row.update(j)
    row.update(value=max(e['value'] for e in est), limit=c['high'], limit_kind='maximum',
               limit_unit='I-units', flatness_class=c['name'], condition=c['condition'],
               limit_source=_source(c['name'], c['sources'], c['read_tag'], c['limit_text']))
    if c['origin'] == 'entered':
        row['limit_origin'] = 'entered'
    src = ('entered by you' if c['origin'] == 'entered' else f'published: {_class_words(c)}')
    cond = CONDITION_WORDS[c['condition']].format(
        tension=q(p['src']['exit_tension_pa'], 'Pa'))
    verdict = (_ESTIMATE_VERDICT[j['status']] if j['status'] in _ESTIMATE_VERDICT
               else ('Within the limit.' if j['status'] == 'WITHIN_LIMIT'
                     else 'Outside the limit.'))
    stat = (' The tool compares its steady peak, not a statistic of readings.'
            if '%' in c['name'] else '')
    row['_core'] = (head + f'; limit at most {_g(c["high"])} I-units, {src}; {cond}. {verdict}'
                    + _room(row) + stat)
    row['_own'] = row['_core'] + tail
    return row


def _level_words(ctx, p):
    """Plain names of the two roll-model levels for this pass (SPEC24 A7: what each means)."""
    from .band_plain import _level_plain
    state, _ = _state_of(ctx, p)
    rs = _get(state, 'width', 'roll_stack') if state is not None else None
    try:
        lp = _level_plain(rs if isinstance(rs, dict) else {})
        return {k: lp[k][1] for k in lp}
    except Exception:                       # noqa: BLE001 (wording only)
        return {'pointwise': 'by the first estimate of the roll model',
                'kernel': 'by the second estimate of the roll model'}


def targets_used(ctx):
    """``setup_check.targets_used``: every target the table compares with, where it comes from
    (``catalogue``, ``catalogue_confirmed``, ``entered``) and its source and tag."""
    out = []
    for c in ctx.gauge.get('classes') or [_class_out(c) for c in _thickness_classes(ctx)]:
        out.append({'class': 'thickness', 'name': c['name'],
                    'value': c['plus_minus'], 'unit': c['unit'],
                    'judged_by': c['judged_by'], 'origin': c['origin'],
                    'sources': c['sources'], 'read_tag': c['read_tag'],
                    'status': c.get('status'),
                    **({'standard_default': c['standard_default']} if 'standard_default' in c
                       else {})})
    for c in ctx.flat_classes or [_class_out(c) for c in _flatness_classes(ctx)]:
        out.append({'class': 'flatness', 'name': c['name'], 'value': c.get('high'),
                    'unit': c['unit'], 'judged_by': c.get('condition'),
                    'origin': c['origin'], 'sources': c['sources'],
                    'read_tag': c['read_tag'], 'status': c.get('status')})
    t = ctx.sc.get('targets') or {}
    if t.get('pinhole_standard'):
        out.append({'class': 'pinholes', 'name': t['pinhole_standard'],
                    'value': t.get('pinhole_grade'), 'unit': 'grade', 'judged_by':
                    'count_per_area', 'origin': 'entered', 'sources': [],
                    'read_tag': stg.ENTERED_TAG, 'status': None})
    return out

_CASE_FILLERS = {
    'profile': _fill_profile, 'bending_range': _fill_bending, 'roll_kiss': _fill_kiss,
    'edge_tension': _fill_edge, 'heat_stripes': _fill_stripes, 'troughs_creases': _fill_troughs,
    'profile_flatness_mismatch': _fill_mismatch, 'coil_locked_gauge_marks': _fill_coil_marks,
    'off_gauge_speed_change': _fill_off_gauge, 'coil_ridges': _fill_coil_ridge,
    'coil_build': _fill_coil_ridge}
_EVERY_FILLERS = {
    'mill_force': _fill_mill, 'mill_torque': _fill_mill, 'mill_power': _fill_mill,
    'mill_speed': _fill_mill, 'reel_tension_entry': _fill_mill, 'reel_tension_exit': _fill_mill,
    'chatter_marks': _fill_chatter, 'herringbone': _fill_herringbone,
    'skidding': _fill_skidding, 'softening_in_coil': _fill_softening, 'fire': _fill_fire,
    'model_domain': _fill_model_domain}
# classes the engine computes for the pass under study only on every path of this section
CASE_ONLY_IDS = tuple(_CASE_FILLERS)
# package 6: classes read from the gauge budget (each pass from its own state)
GAUGE_BUDGET_IDS = rr.GAUGE_BUDGET_IDS


# ---- route rows
def _fill_pinholes(ctx, row, checked, reg):
    if not checked:
        return _not_assessable(row, 'no pass is checked')
    h = checked[-1]['src']['exit_thickness_m']
    srcs = {s for r in reg['limits'] for s in r['sources']}
    tg = ctx.sc.get('targets') or {}
    if tg.get('pinhole_standard'):                     # package 6: the standard you entered
        tables = [t for t in bpr.PINHOLE_LIMITS if t['standard'] == tg['pinhole_standard']]
    else:
        # SPEC29 A12 fix 9: the tables of the product's own limits and those the recipe rule
        # maps the product to (collector foil: GB/T 33143, T/ZZB 2638 and T/ZZB 1203)
        mapped = (recipe_rules.BATTERY_STANDARDS
                  if ctx.product_id in bpr.THERMAL_COLLECTOR_PRODUCTS else ())
        tables = [t for t in bpr.PINHOLE_LIMITS
                  if t['source'] in srcs or t['standard'] in mapped]
    looked = []
    for t in tables:
        band, rows = recipe_rules.pinhole_lookup(t, h, tg.get('pinhole_grade'))
        for x in rows:
            looked.append({'standard': x['standard'], 'grade': x['grade'],
                           'status': x['status'], 'band': x['band'],
                           'limit_per_m2': x['limit_per_m2'], 'source': x['source'],
                           'read_tag': x['read_tag']})
    found = [x for x in looked if x['status'] == recipe_rules.LIMIT_FOUND]
    row.update(status='LIMIT_ONLY_NO_MODEL', value_unit='', limit_unit='1/m^2',
               final_gauge_m=h, final_gauge_label=checked[-1]['label'], tables=looked,
               limit=min(x['limit_per_m2'] for x in found) if found else None,
               limit_kind='maximum' if found else 'none')
    if found:
        x = min(found, key=lambda x: x['limit_per_m2'])
        row['limit_source'] = _source(x['standard'], (x['source'],), x['read_tag'],
                                      reg['limits'][0]['limit_text'] if reg['limits'] else '')
        row['limits_words'] = _pinhole_words(looked)
    return row


def _pinhole_words(looked):
    """Every limit of the looked-up tables at this gauge, one part per standard, with a grade
    that was not read said so."""
    grade = {'ultra_high': 'ultra-high grade', 'high': 'high grade',
             'ordinary': 'ordinary grade'}
    parts = {}
    for x in looked:
        g = grade.get(x['grade'])
        if x['status'] == recipe_rules.LIMIT_FOUND:
            w = f'{x["limit_per_m2"]:g} per m²' + (f' ({g})' if g else '')
        elif x['status'] == recipe_rules.NOT_CAPTURED:
            w = f'a number the source as read does not show ({g or "one limit"})'
        else:
            continue
        parts.setdefault((x['standard'], x['read_tag']), []).append(w)
    return '; '.join(f'{std}, read as {READ_TAGS.get(tag, tag)}: ' + ', '.join(ws)
                     for (std, tag), ws in parts.items())


def _route_reductions(checked):
    first, last = checked[0]['src'], checked[-1]['src']
    if not first['entry_thickness_m'] > 0:
        raise ValueError('the entry gauge of the route is zero')
    total = 1 - last['exit_thickness_m'] / first['entry_thickness_m']
    per = [_reduction(p) for p in checked]
    return total, per


def _fill_route_window(ctx, row, checked, reg):
    if not checked:
        return _not_assessable(row, 'no pass is checked')
    total, per = _route_reductions(checked)
    cid = row['class_id']
    if cid in ('earing', 'corrosion_rate'):
        row.update(value=total, quantity='total cold reduction of the checked route')
    elif cid in ('cube_texture', 'sag'):
        row.update(value=per[-1], quantity='reduction of the last checked pass')
    else:
        row.update(value=per[0], quantity='reduction of the first pass'
                   + (' and of the second' if len(per) > 1 else ''),
                   value_second=per[1] if len(per) > 1 else None)
    row.update(value_unit='fraction', status='INFORMATION_ONLY')
    return row


def _min_strength_words(band_label):
    """The standard of the minimum tensile strength and its gauge band: ">15–20 µm" is said
    "above 15 up to 20 µm"."""
    band = re.sub(r'^> ?([\d.]+)[–-]([\d.]+)', r'above \1 up to \2', band_label or '')
    return 'minimum tensile strength, GB/T 33143 Table 9' + (f', {band}' if band else '')


def _fill_strength(ctx, row, checked, reg):
    if not checked:
        return _not_assessable(row, 'no pass is checked')
    ms = ctx.result.get('material_selection')
    if not _usable(ms) or not isinstance(ms.get('comparison'), dict):
        return _not_assessable(row, 'the material comparison did not run (it needs a product)')
    if ms.get('product_id') not in (None, ctx.product_id):
        return _not_assessable(row, _OTHER_PRODUCT)
    p = checked[-1]
    e = _by_label(ms['comparison'].get('passes'), p)
    if e is None or e.get('mean_flow_stress_pa') is None:
        return _not_assessable(row, 'the material comparison has no row for the last checked '
                                    'pass')
    rm = (ctx.sc.get('measured_strength') or {}).get('tensile_strength_pa')
    v = e['mean_flow_stress_pa'] if rm is None else rm
    row.update(value=v, value_unit='Pa', label=p['label'],
               pass_name=pass_name(p['label'], p['src'], p['is_case_pass']),
               quantity=('entered mean flow stress of the last checked pass' if rm is None else
                         'entered tensile strength'),
               engine_note=('the flow stress is not a tensile strength' if rm is None else
                            'a check of the entered value, not a computed strength'))
    if e.get('standard_min_pa') is None:
        row.update(status='NO_PUBLISHED_LIMIT')
        return row
    if rm is None:
        row.update(status='NO_COMPARISON_NEEDS_TENSILE_STRENGTH')
    else:
        row.update(judge([{'name': 'entered tensile strength', 'value': v,
                           'limit': e['standard_min_pa']}], 'minimum'))
    row.update(limit=e['standard_min_pa'], limit_kind='minimum', limit_unit='Pa',
               limit_source=_source(_min_strength_words(e.get('band_label')),
                                    e.get('sources') or (), '', ''))
    return row


# ============================================================================== every pass
# SPEC24 package 5: every checked pass that is not the pass under study is computed as the pass
# under study of its own sub-case on the lean set-up path; its case-pass-only rows read that
# sub-state and nothing else (L15).
SUB_PATH = 'setup_lean'
SUB_STATUSES = ('CASE_PASS', 'COMPUTED', 'FAILED', 'NOT_SELECTED')
# the pass's own values (the schedule row); width and work-roll radius stay the case pass's
SUB_PASS_KEYS = bw.CASE_PASS_KEYS + ('exit_speed_m_s',)
# inputs that describe the pass under study only (entered or measured for it): not carried to
# another pass's sub-state, which computes or lacks them on its own (SPEC9 9.1: the engine
# uses the shape inputs for the case pass only, as the gauge trend does)
CASE_PASS_ONLY_INPUTS = (
    ('width_model', 'shape_inputs', None, 'the shape inputs'),
    ('width_model', 'bite_heat_per_width_w_m', None, 'the bite heat'),
    ('width_model', 'strip_temperature', None, 'the measured strip temperature'),
    ('width_model', 'lateral_compressive_stress_pa', None, 'the sideways stress in the spans'),
    ('width_model', 'gap_crown_m', None, 'the loaded gap crown'),
    ('width_model', 'entry_crown_m', None, 'the incoming crown'),
    ('width_model', 'incoming_ridges', [], 'the ridges of the incoming strip'),
    ('model_options', 'bite_response_override', None, 'the roll-gap response'),
)
SUB_STATE_FROM_THE_PASS = (
    'entry and exit gauge', 'mean flow stress', 'friction coefficient', 'entry and exit tension',
    'exit speed')
SUB_STATE_FROM_THE_CASE = (
    'strip width and work-roll radius', 'the roll stack as drawn (rolls, cambers, bending in '
    'use)', 'the spray header, its nozzle levels and the roll thermal inputs',
    'the coil sizes and the coil cooling inputs (the same coil for every pass)',
    'the oil, the surface finish and the strip entry temperature',
    'the material (alloy, yield stress, modulus) and the hardening law',
    'the stand, spans, gauge control, foil gauge control and the mill limits')
SUB_STATE_SENTENCE = (
    'Each pass other than the pass under study is computed as the pass under study of its own '
    'case: its gauges, flow stress, friction, tensions and speed are its own; the strip width, '
    'roll radius, roll stack and cambers, spray header, oil, coil sizes and mill are the case\'s, '
    'the same for every pass; inputs entered for the pass under study alone (shape inputs, '
    'incoming crown and ridges, a measured strip temperature, an entered bite heat or sideways '
    'stress) are not carried to the other passes.')
# SPEC30 package 6: in the output only with waits entered (setup_check.between_passes)
SUB_STATE_ENTRY_WITH_WAITS = (
    'the strip entry temperature: the entered value for the first pass and passes with no wait, '
    'else the chained value (Between the passes)')
SUB_STATE_WAITS_SENTENCE = (
    'With the waits you entered, a pass after a wait enters at the coil temperature of Between '
    'the passes: its strip temperatures in the table are shifted by that difference.')
# what the case-pass rows read from a state (pruned: long lists are dropped)
SUB_READ_PATHS = (('bite',), ('width', 'status'), ('width', 'failures'),
                  ('width', 'roll_stack'), ('width', 'thermal_steady'),
                  ('width', 'shape', 'steady'), ('width', 'shape', 'crown'),
                  ('width', 'shape', 'ridges'), ('width', 'troughs'),
                  ('width', 'coil_temperature'), ('foil_gauge_control',),
                  ('gauge_control', 'speed_change_gauge_shift'),
                  ('setup_gauge_forces',),      # package 6: the pass's force derivatives
                  # SPEC25 package 3: the level, flow stress and heat share the speed states'
                  # friction ends are anchored at (setup_sensitivity.law_context)
                  ('process', 'friction', 'operating'), ('process', 'flow_stress', 'passes'),
                  ('process', 'heating', 'operating'))
SUB_LIST_MAX = 24


def workers_to_use(sc, jobs):
    """Processes for the sub-states: ``per_pass_workers`` or min(4, cpu count), never more than
    the jobs. The number never changes a result (``tests/test_setup_check_passes.py``)."""
    w = sc.get('per_pass_workers')
    if w is None:
        w = min(DEFAULT_WORKERS, os.cpu_count() or 1)
    return max(1, min(w, jobs))


def sub_case(case, p):
    """The sub-case of route pass ``p`` (SPEC24 package 5): ``case`` with the pass replaced by
    the row's own values (``SUB_PASS_KEYS``; width and roll radius of the case pass), an empty
    schedule and no set-up check; inputs of ``CASE_PASS_ONLY_INPUTS`` are reset for a pass that
    is not the pass under study. Everything else is the case's, unchanged."""
    sub = copy.deepcopy(case)
    sub['pass'] = dict(sub['pass'], **{k: p['src'][k] for k in SUB_PASS_KEYS})
    # SPEC26 package 2: the friction of the effective case is the one used (entered, backed
    # out of a logged force, or from the friction law); the logged force of the pass under
    # study does not describe this pass, and the back-out is not repeated in a sub-state
    for k in bproc.LOGGED_FORCE_KEYS:
        sub['pass'].pop(k, None)
    sub['schedule'] = []
    sub['setup_check'] = None
    if not p['is_case_pass']:
        for sec, key, absent, _ in CASE_PASS_ONLY_INPUTS:
            if isinstance(sub.get(sec), dict) and key in sub[sec]:
                sub[sec][key] = copy.deepcopy(absent)
    return sub


def _not_carried(case):
    """The case-pass-only inputs this case enters (they are not carried to other passes)."""
    out = []
    for sec, key, absent, words in CASE_PASS_ONLY_INPUTS:
        v = (case.get(sec) or {}).get(key) if isinstance(case.get(sec), dict) else None
        if v not in (None, absent):
            out.append({'input': f'{sec}.{key}', 'what': words})
    return out


def _prune(x):
    if isinstance(x, dict):
        return {k: _prune(v) for k, v in x.items()
                if not (isinstance(v, list) and len(v) > SUB_LIST_MAX)}
    if isinstance(x, list):
        return [_prune(v) for v in x]
    return x


def slim(result):
    """The parts of a sub-state the case-pass rows read (``SUB_READ_PATHS``), long lists
    dropped; the rest of the sub-state is not kept."""
    return reduce_state(result, SUB_READ_PATHS)


def reduce_state(result, paths):
    """The parts of ``result`` named in ``paths``, long lists dropped."""
    out = {}
    for path in paths:
        src, dst = result, out
        for k in path[:-1]:
            src = src.get(k) if isinstance(src, dict) else None
            dst = dst.setdefault(k, {})
        if isinstance(src, dict) and path[-1] in src:
            dst[path[-1]] = _prune(src[path[-1]])
    return out


def sub_state(sub):
    """One sub-state: ``diagnose(sub, path='setup', lean=True, setup_forces=True)`` (package
    6: with the pass's force derivatives for the gauge budget) reduced by ``slim``. A state
    that raises is ``FAILED`` with the error (L6); module level so a spawned process can run it."""
    from . import band_diagnosis as bd      # here: band_diagnosis imports this module
    try:
        r = bd.diagnose(sub, path='setup', lean=True, setup_forces=True)
    except Exception as exc:                # noqa: BLE001 (L6: one pass fails alone)
        return {'status': 'FAILED', 'reason': bproc.failed('per-pass state', exc)['error']}
    return {'status': 'COMPUTED', 'state': slim(json.loads(bd.result_json(r)))}


def run_sub_states(subs, workers):
    """The sub-states in route order: in this process for one worker, else in a process pool
    of the spawn context (Linux, macOS and Windows alike). A pool that cannot start (a
    platform or a caller that does not allow child processes) falls back to this process;
    each state is the same arithmetic either way, so the results are identical. As for every
    spawn pool, a script that calls ``diagnose`` must guard its top level with
    ``if __name__ == '__main__':`` (the command line and the app do), or set
    ``setup_check.per_pass_workers`` to 1."""
    return run_jobs(sub_state, subs, workers)


def _state_job(job):
    """One job of the pool: ``('sub', sub)`` a route pass, ``('pack', sub)`` the doubled pass."""
    kind, sub = job
    return doubled_pack.pack_state(sub) if kind == 'pack' else sub_state(sub)


def run_jobs(fn, items, workers):
    """``[fn(x) for x in items]``, in a spawn pool of ``workers`` processes when there is more
    than one worker and one item (``fn`` at module level); the same arithmetic either way. The
    pool of the sub-states (``run_sub_states``) and of the roll crown along the coil (SPEC25
    package 6)."""
    if workers <= 1 or len(items) <= 1 or multiprocessing.parent_process() is not None:
        # one worker, one item, or already inside a child process (no pool of pools)
        return [fn(x) for x in items]
    try:
        ctx = multiprocessing.get_context('spawn')
        with ProcessPoolExecutor(max_workers=min(workers, len(items)), mp_context=ctx) as ex:
            return list(ex.map(fn, items))
    except Exception as exc:                # noqa: BLE001 (no pool: the same jobs here)
        # SPEC28 O7: say so (as band_survey._parallel_rows does); the result is the same
        warnings.warn(f'setup_check.run_jobs: process pool failed ({exc!r}); the jobs ran in '
                      'this process', RuntimeWarning, stacklevel=2)
        return [fn(x) for x in items]


def _values(state, sub):
    """The values a sub-state gives the table (stored in ``per_pass_engine``)."""
    rs = _get(state, 'width', 'roll_stack')
    levels = {}
    if _usable(rs) and isinstance(rs.get('levels'), dict):
        for k, v in rs['levels'].items():
            if k not in _LEVEL_NAMES or not isinstance(v, dict):
                continue
            b = v.get('base') or {}
            bf = v.get('bending_for_flat_low_order') or {}
            on = _get(v, 'kiss_onset', 'bending') or {}
            levels[k] = {'status': v.get('status'), 'kiss_force_n': b.get('kiss_force_n'),
                         # SPEC25 package 6 (C5, added key): the level's feedback stiffness,
                         # which the roll stack along the coil is solved with
                         'feedback_stiffness_per_width_pa':
                             v.get('feedback_stiffness_per_width_pa'),
                         'crown_25_mm_m': b.get('crown_25_mm_m'),
                         'edge_drop_m': b.get('edge_drop_m'),
                         'bending_for_flat_status': bf.get('status'),
                         'bending_for_flat_n_per_chock': bf.get('bending_n_per_chock'),
                         'kiss_onset_by_bending_status': on.get('status'),
                         'kiss_onset_by_bending_n_per_chock': on.get('value'),
                         'edge_tension_status': (v.get('edge_tension') or {}).get('status')}
    ct = _get(state, 'width', 'coil_temperature')
    tr = _get(state, 'width', 'troughs')
    wf = _get(state, 'width', 'shape', 'steady', 'levels', 'with_feedback') or {}
    return {'separating_force_n': _get(state, 'bite', 'separating_force_n'),
            'roll_stack_levels': levels,
            'thermal_crown_m': _get(state, 'width', 'thermal_steady', 'thermal_crown_m'),
            'steady_stripe_peak_i_units': wf.get('peak_abs_i_units'),
            'coil_winding_temperature_k': (ct.get('winding_temperature_k')
                                           if _usable(ct) else None),
            'trough_critical_lateral_stress_pa': {
                span: (tr.get(span) or {}).get('trough_critical_lateral_stress_pa')
                for span in ('entry_span', 'exit_span')} if _usable(tr) else None,
            'critical_ridge_height_m': critical_ridge_height(sub)}


def per_pass_states(case, checked, sc, pack=None):
    """``{label: entry}`` for every checked pass: the pass under study reads the main result
    (``CASE_PASS``); with ``per_pass`` 'all' or a list, every other selected pass gets its
    sub-state (``COMPUTED`` or ``FAILED``); unselected passes are ``NOT_SELECTED``. Each entry
    keeps the sub-case and the reduced state for the rows (removed before the result is
    returned). ``pack``: the job of a doubled last pass (``doubled_pack``); its ``state`` is
    computed in the same pool and filled in, and it is in no entry."""
    pp = sc['per_pass']
    sel = [p for p in checked if not p['is_case_pass']
           and (pp == 'all' or (isinstance(pp, list) and p['label'] in pp))]
    subs = [sub_case(case, p) for p in sel]
    if pack is not None and not pack['why_not']:
        jobs = [('sub', x) for x in subs] + [('pack', pack['sub'])]
        *states, pack['state'] = run_jobs(_state_job, jobs, workers_to_use(sc, len(jobs)))
    else:
        states = run_sub_states(subs, workers_to_use(sc, len(subs))) if subs else []
    out = {}
    for p in checked:
        if p['is_case_pass']:
            out[p['label']] = {'label': p['label'], 'status': 'CASE_PASS',
                               'path': 'the main result', 'reason': ''}
        else:
            out[p['label']] = {'label': p['label'], 'status': 'NOT_SELECTED', 'path': None,
                               'reason': 'not selected in setup_check.per_pass'
                               if isinstance(pp, list) else
                               'setup_check.per_pass is case_pass_only'}
    for p, sub, st in zip(sel, subs, states):
        e = out[p['label']]
        e.update(status=st['status'], path=SUB_PATH, reason=st.get('reason', ''))
        if st['status'] == 'COMPUTED':
            e['values'] = _values(st['state'], sub)
            e['_state'], e['_sub'] = st['state'], sub
    return out


# ===================================================== friction source per pass (SPEC26 package 2)
FRICTION_SOURCE_KEYS = ('friction_used', 'source', 'words')
# a force other than the strip's on the screws within four floating-point spacings of the
# screw load is rounding, not roll contact: the screw load and the strip force are summed in
# another order; measured on the forces demo: one spacing on S1 (1.2e-10 N at 852 kN, no roll
# contact, no bending), exactly zero on S2 and S3
OTHER_FORCE_ROUNDING_SPACINGS = 4.0     # [D, SPEC26: analyst choice] (see above)


def route_friction_rows(result, case=None):
    """``{row_index: row}`` of ``process.route_friction`` (empty without a logged force), by
    pass identity, never by label: 0 is the record of the pass under study, i >= 1 the schedule
    row i-1 (the ``row_index`` of ``route``). A schedule row may legally be labelled 'case pass'
    (``CASE_PASS_LABEL``), so a label cannot tell it from the record of the pass under study.
    The engine forms the rows in the order of ``band_process._logged_sources`` (the pass under
    study, then each schedule row with a logged force, in order); they are matched to the
    case's rows in that order. ``case``: the effective case (default: the result's
    ``effective_inputs``, else its ``inputs``). Where the rows do not match the case (a result
    from elsewhere), by label, with only the first row taken as the record of the pass under
    study, and only when it is marked as the pass."""
    rf = _get(result, 'process', 'route_friction')
    if not isinstance(rf, dict) or not isinstance(rf.get('rows'), list):
        return {}
    rows = [r for r in rf['rows'] if isinstance(r, dict)]
    if case is None:
        case = result.get('effective_inputs') or result.get('inputs') or {}
    sched = [s for s in case.get('schedule') or [] if isinstance(s, dict)]
    srcs = [(0, CASE_PASS_LABEL, case.get('pass') or {})] + [
        (i + 1, s.get('label'), s) for i, s in enumerate(sched)]
    logged = [(i, lab) for i, lab, s in srcs if s.get('measured_roll_force_n') is not None]
    if len(logged) == len(rows) and all(lab == r.get('label')
                                        for (_, lab), r in zip(logged, rows)):
        return {i: r for (i, _), r in zip(logged, rows)}
    index = {}
    for i, s in enumerate(sched):
        index.setdefault(s.get('label'), i + 1)
    out = {}
    for k, r in enumerate(rows):
        if k == 0 and r.get('label') == CASE_PASS_LABEL and r.get('is_case_pass'):
            out[0] = r
        elif r.get('label') in index:
            out.setdefault(index[r['label']], r)
    return out


def _rf_row(rows, p):
    """The ``process.route_friction`` row of checked pass ``p`` (``route_friction_rows``):
    its own row by ``row_index``, and for the pass under study the record of the pass under
    study when its route row has none."""
    row = rows.get(p.get('row_index'))
    if row is None and p['is_case_pass']:
        row = rows.get(0)
    return row


def roll_contact(state, reason, upper_friction, force_n, lower_back_out):
    """SPEC26 2.2: the roll contact of a pass whose friction was backed out of ``force_n``,
    read from the pass's own state (``state``: the main result or its sub-state; None with
    ``reason`` when there is none). Per converged level (L15: a level that did not converge is
    not read) the force on the screws other than the strip's, ``other_force_n = screw_load_n -
    strip_force_n``. Above zero at any level: ``ROLLS_TOUCH_FORCE_INCLUDES_ROLL_CONTACT`` with
    the upper end (the friction used) and the lower end ``lower_back_out(force_n - largest
    other force)`` (a back-out record on the same model); at or below zero, or within
    ``OTHER_FORCE_ROUNDING_SPACINGS`` floating-point spacings of the screw load, at every level:
    ``ROLL_CONTACT_NOT_IN_FORCE``; no level read: ``ROLL_CONTACT_NOT_ESTABLISHED``; no roll
    stack: ``NOT_COMPUTED_FOR_THIS_PASS``. Stated, not refined (O4)."""
    if state is None:
        return {'status': 'NOT_COMPUTED_FOR_THIS_PASS',
                'reason': ('this pass was not computed on its own' if reason == 'NOT_SELECTED'
                           else reason or 'no state of this pass'),
                'sentence': bproc.ROLL_CONTACT_SENTENCE}
    lv, bad, why = _stack_levels(state)
    if lv is None:
        return {'status': 'NOT_COMPUTED_FOR_THIS_PASS', 'reason': why,
                'sentence': bproc.ROLL_CONTACT_SENTENCE}
    levels, bad = {}, dict(bad)
    for k, v in lv.items():
        b = v.get('base') or {}
        p, s = b.get('screw_load_n'), b.get('strip_force_n')
        if not (isinstance(p, (int, float)) and isinstance(s, (int, float))):
            bad[k] = 'no screw load or strip force at this level'
            continue
        other = p - s
        levels[k] = {'screw_load_n': p, 'strip_force_n': s, 'kiss_force_n': b.get('kiss_force_n'),
                     'other_force_n': other,
                     'other_force_is_rounding': (abs(other) <= OTHER_FORCE_ROUNDING_SPACINGS
                                                 * math.ulp(abs(p)))}
    out = {'levels': levels, 'levels_not_read': bad, 'basis': bproc.ROLL_CONTACT_BASIS}
    if not levels:
        return dict(out, status='ROLL_CONTACT_NOT_ESTABLISHED',
                    reason='; '.join(f'{_LEVEL_NAMES.get(k, k)}: {v}'
                                     for k, v in sorted(bad.items()))
                    or 'the roll stack gave no level for this pass')
    level = max(sorted(levels), key=lambda k: levels[k]['other_force_n'])
    other = levels[level]['other_force_n']
    if all(v['other_force_n'] <= 0 or v['other_force_is_rounding'] for v in levels.values()):
        return dict(out, status='ROLL_CONTACT_NOT_IN_FORCE', other_force_n=other)
    touch = any((v['kiss_force_n'] or 0) > 0 for v in levels.values())
    lo_force = force_n - other
    if lo_force > 0:
        bo = lower_back_out(lo_force)
        bo = {k: bo.get(k) for k in ('status', 'value', 'solves', 'reach', 'residual_ln',
                                     'bracket', 'model', 'reason') if k in bo}
    else:
        bo = {'status': 'BELOW_MODEL_REACH', 'value': None, 'solves': 0,
              'reach': {'force_at_edge_n': None, 'edge_friction': None,
                        'edge_reason': 'the other force is the whole logged force'}}
    return dict(out, status='ROLLS_TOUCH_FORCE_INCLUDES_ROLL_CONTACT',
                cause='roll_contact' if touch else 'bending_on_the_screws',
                upper_friction=upper_friction, upper_force_n=force_n,
                lower_friction=bo['value'] if bo['status'] == 'FOUND' else None,
                lower_force_n=lo_force, lower_back_out=bo, other_force_n=other,
                other_force_level=level, refined=False)


def _held_words(rf, rests):
    """Decision 1 of package 2: once per pass whose friction was backed out, what the logged
    force holds and which rows rest on the split between flow stress and friction (from
    ``band_process.FORCE_HELD_RESULTS``)."""
    fs = q(rf['flow_stress_used_pa'], 'Pa')
    # the held results that use the roll gap at all (the others use neither friction nor
    # flow stress: their measured move is exactly zero)
    held = [v['plain'][:1].lower() + v['plain'][1:] for v in bproc.FORCE_HELD_RESULTS.values()
            if v['held'] is True and v.get('flow_stress_10pct')]
    which = {'estimated': f'{bproc.ESTIMATE_WORDS} of {fs}',
             'hardening_law': f'with the flow stress your hardening law gives, {fs}'}.get(
                 rf['flow_stress_source'], f'with your flow stress of {fs}')
    return (f'On this pass your logged roll force holds only the {held[0]}; the '
            f'{len(rests)} rows marked "rests on the flow stress" rest on the split between '
            f'flow stress and friction: the friction was backed out {which}, and a different '
            'flow stress moves them although the force is the same.')


def friction_source(ctx, p, rows):
    """``setup_check.passes[].friction_source`` (SPEC26 2.1): the friction used on checked pass
    ``p``, where it came from (``band_process.FRICTION_SOURCES``) and its words; for a backed-out
    friction its roll contact (2.2) from the pass's own state, the rows of the pass that rest on
    the flow stress and the line that says so. ``rows``: the pass's table rows."""
    rf = _rf_row(ctx.route_friction, p)
    if rf is None:
        used = p['src']['friction_coefficient']
        closure = bool((ctx.case.get('tribology') or {}).get('use_computed_friction'))
        return {'friction_used': used,
                'source': 'computed_closure' if closure else 'entered',
                'words': (f'Friction {_g(used)} from the tool\'s friction law, as the case asks '
                          '(the law is not fitted).' if closure else
                          f'Friction {_g(used)} as you entered it.')}
    row = copy.deepcopy(rf)
    out = {'friction_used': rf['friction_used'], 'source': rf['friction_source'],
           'logged_roll_force_n': rf['measured']['measured_roll_force_n'],
           'model': rf['model'], 'flow_stress_used_pa': rf['flow_stress_used_pa'],
           'flow_stress_source': rf['flow_stress_source']}
    if rf['friction_source'] == 'backed_out_of_logged_force':
        state, reason = _state_of(ctx, p)
        model = rf['back_out'].get('state_model')
        row['roll_contact'] = roll_contact(
            state, reason, rf['friction_used'], out['logged_roll_force_n'],
            lambda f: ctx.back_out(p['src'], f, model))
        out['roll_contact'] = row['roll_contact']
        tab = bproc.FORCE_HELD_RESULTS
        ids = [r['class_id'] for r in rows]
        out['rests_on_flow_stress'] = [c for c in ids if (tab.get(c) or {}).get('held') is False]
        out['held_by_logged_force'] = [c for c in ids if (tab.get(c) or {}).get('held') is True]
        out['held_words'] = _held_words(rf, out['rests_on_flow_stress'])
    out['words'] = bproc.route_friction_words(row)
    fs_rows = getattr(ctx, 'fs_rows', None)
    if fs_rows is not None:
        fs_rows[p['label']] = row
    return out


# ------------------------------------------- rows over the friction range (SPEC26 package 2 review)
# Where the work rolls touch, the logged force allows a range of friction (``roll_contact``); a
# row's status is stated only where it holds over that range: the pass is computed once more at
# the lower end (a lean sub-state, through the pool) and every row of its table is formed at
# both ends.
RANGE_STATUS = 'DEPENDS_ON_THE_FRICTION_RANGE'
FRICTION_RANGE_STATUSES = ('SAME_STATUS_AT_BOTH_ENDS', 'STATUS_DIFFERS_BETWEEN_THE_ENDS',
                           'NOT_ESTABLISHED_OVER_THE_FRICTION_RANGE',
                           'DOES_NOT_DEPEND_ON_FRICTION')
_SIDE = {'WITHIN_LIMIT': 'within', 'WITHIN_FOR_EVERY_ESTIMATE': 'within',
         'OUTSIDE_LIMIT': 'outside', 'OUTSIDE_FOR_EVERY_ESTIMATE': 'outside',
         'DEPENDS_ON_THE_ESTIMATE': 'depends'}
RANGE_END_WORDS = {'WITHIN_LIMIT': 'within the limit',
                    'WITHIN_FOR_EVERY_ESTIMATE': 'within the limit for both estimates',
                    'OUTSIDE_LIMIT': 'outside the limit',
                    'OUTSIDE_FOR_EVERY_ESTIMATE': 'outside the limit for both estimates',
                    'DEPENDS_ON_THE_ESTIMATE': 'within the limit for one estimate and outside '
                                               'for the other'}
# statuses that do not come from a comparison in the pass's state: kept as they are when the
# lower end is not established
_STATELESS = ('NO_MODEL', 'SET_BEFORE_OR_AFTER_ROLLING', 'ARISES_IN_DOUBLED_PASS_NOT_MODELLED',
              'LIMIT_ONLY_NO_MODEL', 'CASE_PASS_ONLY', 'NOT_ASSESSABLE',
              'NOT_ASSESSED_NEEDS_YOUR_VALUE', 'LIMIT_IN_ANOTHER_UNIT_NOT_COMPARED',
              'LIMIT_NOT_ENTERED')
_END_KEYS = ('status', 'value', 'value_unit', 'value_range', 'limit', 'limit_unit', 'limit_kind',
             'limit_range', 'margin', 'margin_range', 'margin_fraction', 'margin_fraction_range',
             'margin_fraction_status', 'margin_outside_amount_not_known', 'estimates', 'reason',
             'sentence', 'class_id')


def lower_end_states(subs, workers):
    """The lower-end states (one lean sub-state per touching pass), as Part B solves and reduces
    its states (``setup_sensitivity.state``: every path a row of the table reads, the mill
    limits included), through the spawn pool; module level so that a test can replace it."""
    from . import setup_sensitivity as ssens   # here: setup_sensitivity imports this module
    return ssens.run_states([{'sub': s} for s in subs], workers)


def _span(a, b, unit):
    qa, qb = q(a, unit), q(b, unit)
    if qa == qb:
        return qa
    na, ua = (qa.split(' ', 1) + [''])[:2]
    ub = (qb.split(' ', 1) + [''])[1]
    return f'{na} to {qb}' if ua == ub else f'{qa} to {qb}'


def _end_numbers(row, kind):
    r = row.get(f'{kind}_range')
    if r:
        return [x for x in r[:2] if isinstance(x, (int, float))]
    v = row.get(kind)
    return [v] if isinstance(v, (int, float)) else []


def _status_sentence(row):
    return _lc_first(rr.STATUS_SENTENCES.get(row['status'], '').rstrip('.'))


def _end_words(row):
    """One end of the range in a few words: 'within the limit, 97 kN per chock of room'."""
    w = RANGE_END_WORDS.get(row['status']) or _status_sentence(row)
    room = _room(row).strip().rstrip('.')
    if room.startswith('Outside the limit by ') and row['status'] in RANGE_END_WORDS:
        room = room[len('Outside the limit '):]
    elif room.startswith('Room to the limit: '):
        room = room[len('Room to the limit: '):]
        amount, _, share = room.partition(', ')
        room = f'{amount} of room' + (f' ({share})' if share else '')
    else:
        room = _lc_first(room)
    return f'{w}, {room}' if room else w


def _with_doubt(row, s):
    return s[:-1] + DOUBTFUL_SUFFIX + '.' if row.get('doubtful') else s


def _value_words(fr, low, up, lo, hi):
    """The value over the range in a short form: '303 to 345 kN per chock over the friction
    range'; with a number at one end only, that end's number and friction."""
    unit = up.get('value_unit') or low.get('value_unit')
    a, b = _end_numbers(low, 'value'), _end_numbers(up, 'value')
    if not unit or not (a or b):
        return
    if a and b:
        fr['value_words'] = f'{_span(min(a + b), max(a + b), unit)} over the friction range'
    else:
        xs, mu = (a, lo) if a else (b, hi)
        fr['value_words'] = f'{_span(min(xs), max(xs), unit)} at {_g(mu)}'


def _union(out, low, up):
    """Margins over both ends: the smallest room is the row's margin and fraction, the two ends
    its range (so the headline orders the row by its smaller room)."""
    for kind in ('margin', 'margin_fraction'):
        xs = _end_numbers(low, kind) + _end_numbers(up, kind)
        if xs:
            out[kind] = min(xs)
            out[f'{kind}_range'] = [min(xs), max(xs)] if min(xs) != max(xs) else None


def merge_friction_ends(up, low, lo, hi, reason=None):
    """One row of a pass whose friction range comes from the roll contact, from the row at the
    upper end ``up`` (the pass's table as computed) and at the lower end ``low`` (None, with
    ``reason``, when the lower end is not established). The same kind of status at both ends
    (within, outside, or depends on the estimate): the row keeps its status and carries its
    values and margins at both ends, its margin the smaller room. Two different kinds:
    ``DEPENDS_ON_THE_FRICTION_RANGE`` with both ends in words (never "outside" or "within" on
    account of one end; ordered as a row that depends on an estimate: by its smaller room).
    Anything else, or no lower end: not established over the friction range, with the reason
    (never the upper end's status alone); a row that does not depend on friction (the measured
    table: its value moves by exactly zero) keeps its status, and so does a row whose status
    does not come from a comparison in the state. The roll model's two levels stay inside each
    end (``estimates`` of the end rows)."""
    out = copy.deepcopy(up)
    ends = [{'end': 'lower', 'friction': lo,
             'row': None if low is None else {k: low.get(k) for k in _END_KEYS}},
            {'end': 'upper', 'friction': hi, 'row': {k: up.get(k) for k in _END_KEYS}}]
    fr = {'lower_friction': lo, 'upper_friction': hi, 'ends': ends}
    out['friction_range'] = fr
    su = up['status']
    held = bproc.FORCE_HELD_RESULTS.get(up['class_id']) or {}
    if held.get('held') is True and held.get('flow_stress_10pct') == 0:
        fr['status'] = 'DOES_NOT_DEPEND_ON_FRICTION'
        return out
    pn = up.get('pass_name') or ''
    on = f' on {pn}' if pn else ''
    name = up['plain_name']
    # no lower end (``lo`` None: ``roll_contact`` found none; or its state failed): the row
    # reads not established with the reason, and no range is formed from a missing number
    if low is None or reason is not None or lo is None:
        reason = reason or 'no lower end of the friction range was found'
        if su in _STATELESS:
            fr.update(status='NOT_ESTABLISHED_OVER_THE_FRICTION_RANGE', kept=True,
                      reason=reason)
            return out
        why = f'not established over the friction range your force allows: {reason}'
    else:
        rng = f'range your logged force allows ({_g(lo)} to {_g(hi)})'
        sl = low['status']
        side_u, side_l = _SIDE.get(su), _SIDE.get(sl)
        if su == sl or (side_u is not None and side_u == side_l):
            fr['status'] = 'SAME_STATUS_AT_BOTH_ENDS'
            if su not in _SIDE:
                if su == 'FORWARD_SLIP_NOT_USED':           # shown at both ends, not compared
                    _value_words(fr, low, up, lo, hi)
                return out
            _union(out, low, up)
            _value_words(fr, low, up, lo, hi)
            fr['margin_words'] = f'at {_g(lo)}: {_end_words(low)}; at {_g(hi)}: {_end_words(up)}'
            out['sentence'] = _with_doubt(out, (
                f'{name}{on}: {RANGE_END_WORDS[su]} at both ends of the friction {rng}: at '
                f'{_g(lo)}, {_end_words(low)}; at {_g(hi)}, {_end_words(up)}.'))
            out.pop('sentence_short', None)
            return out
        if side_u is not None and side_l is not None:
            fr['status'] = 'STATUS_DIFFERS_BETWEEN_THE_ENDS'
            _union(out, low, up)
            out['status'] = RANGE_STATUS
            _value_words(fr, low, up, lo, hi)
            out['margin_outside_amount_not_known'] = bool(
                low.get('margin_outside_amount_not_known')
                or up.get('margin_outside_amount_not_known'))
            fr['margin_words'] = f'at {_g(lo)}: {_end_words(low)}; at {_g(hi)}: {_end_words(up)}'
            out['sentence'] = _with_doubt(out, (
                f'{name}{on}: depends on the friction within the {rng}: at {_g(lo)}, '
                f'{_end_words(low)}; at {_g(hi)}, {_end_words(up)}.'))
            out.pop('sentence_short', None)
            return out
        why = (f'not established over the friction range your force allows: at {_g(lo)} '
               f'{_status_sentence(low)}; at {_g(hi)} {_status_sentence(up)}')
    fr['status'] = 'NOT_ESTABLISHED_OVER_THE_FRICTION_RANGE'
    fr['reason'] = why
    out.update(status='NOT_ASSESSABLE', reason=why)
    out['sentence'] = _with_doubt(out, f'{name}{on}: {why}.')
    out.pop('sentence_short', None)
    return out


def _one_end_parts(ctx, p, along_coil, sensitivity):
    """What reads this pass at one friction only (the upper end) and is not repeated at the
    lower end, in plain words."""
    parts = []
    if p['is_case_pass']:
        parts.append('the route rows')
    if isinstance(along_coil, dict) and p['label'] in (along_coil.get('passes') or {}):
        parts.append('the along-coil parts')
    sp = sensitivity.get('passes') if isinstance(sensitivity, dict) else None
    if isinstance(sp, list) and any(isinstance(x, dict) and x.get('label') == p['label']
                                    for x in sp):
        parts.append('the sensitivity run')
    if p['label'] != ctx.last_label:
        parts.append('the gauge variation this pass carries into the later passes')
    if p['is_case_pass']:
        parts.append('the sections of the result outside the set-up check')
    return parts


def friction_range_rows(ctx, out_passes, sc, along_coil=None, sensitivity=None):
    """Every checked pass whose friction range comes from the roll contact: one more lean state
    at the lower end (through the pool), every row formed at both ends
    (``merge_friction_ends``; the lower end's rows by the fillers of the table, with the pass
    as the pass under study of its own state, as Part B forms them), the pass's headline
    again, and the roll contact's record and words updated."""
    todo = []
    for op, p in zip(out_passes, ctx.checked):
        rc = (op.get('friction_source') or {}).get('roll_contact') or {}
        if rc.get('status') == 'ROLLS_TOUCH_FORCE_INCLUDES_ROLL_CONTACT':
            todo.append((op, p, rc))
    if not todo:
        return
    jobs = [(op, p, rc) for op, p, rc in todo if rc.get('lower_friction') is not None]
    subs = []
    for _, p, rc in jobs:
        sub = sub_case(ctx.case, p)
        sub['pass']['friction_coefficient'] = rc['lower_friction']
        subs.append(sub)
    states = lower_end_states(subs, workers_to_use(sc, len(subs))) if subs else []
    got = {p['label']: (sub, st) for (_, p, _), sub, st in zip(jobs, subs, states)}
    for op, p, rc in todo:
        lo, hi = rc['lower_friction'], rc['upper_friction']
        sub, st = got.get(p['label'], (None, None))
        reason = None
        if st is None:
            reason = 'no lower end of the friction range was found'
        elif st['status'] != 'COMPUTED':
            reason = (f'the pass could not be computed at friction {_g(lo)} '
                      f'({st.get("reason") or "no reason given"})')
        else:
            upper, _ = _state_of(ctx, p)
            up_lv = _stack_levels(upper)[0] or {}
            lo_lv = _stack_levels(st['state'])[0] or {}
            lost = [k for k in up_lv if k not in lo_lv]
            if lost:
                reason = (f'the roll stack did not converge at friction {_g(lo)} at the '
                          + ' and the '.join(_LEVEL_NAMES.get(k, k) for k in sorted(lost)))
        lower = {}
        if reason is None:
            src = dict(p['src'], friction_coefficient=lo)
            lower = rows_from_states(ctx, [(p, sub, st['state'], src)])[0][p['label']]
        op['rows'] = [merge_friction_ends(r, lower.get(r['class_id']), lo, hi,
                                          reason if reason is not None or r['class_id'] in lower
                                          else 'the row was not formed at the lower end')
                      for r in op['rows']]
        op['weakest'] = _weakest(op['rows'])
        counts = {}
        for r in op['rows']:
            k = r['friction_range']['status']
            counts[k] = counts.get(k, 0) + 1
        rc.update(rows_at_both_ends=reason is None,
                  lower_state={'status': 'COMPUTED' if reason is None else 'NOT_ESTABLISHED',
                               'reason': reason or '', 'friction': lo,
                               'force_n': rc.get('lower_force_n')},
                  row_counts={k: counts[k] for k in FRICTION_RANGE_STATUSES if k in counts},
                  one_end_parts=_one_end_parts(ctx, p, along_coil, sensitivity))
        row = (getattr(ctx, 'fs_rows', None) or {}).get(p['label'])
        if row is not None:
            row['roll_contact'] = rc
            op['friction_source']['words'] = bproc.route_friction_words(row)


def _back_out_here(case):
    """A back-out on the case's own bite cache, for ``section`` called without one."""
    from . import band_diagnosis as bd      # here: band_diagnosis imports this module
    cache = bd._BiteCache(case)

    def back_out(src, force_n, state_model):
        return bproc.route_back_out(cache, case, src, force_n, state_model=state_model)
    return back_out


# ============================================================================== sentences
_KIND_WORDS ={'maximum': 'at most', 'minimum': 'at least', 'window': 'between',
               'none': 'the limit'}
# what the tool's own limit rests on, in plain words (register rows of each class)
MODEL_CAVEATS = {
    'chatter_marks': ('the critical speed of the tool\'s linear chatter screen, with a damping '
                      'nobody has measured for this stand and not checked on a mill'),
    'roll_kiss': 'the bending at which the tool\'s roll model makes the work rolls touch',
    'troughs_creases': 'an isolated-span formula, cautious for wide foil',
    'coil_ridges': 'the tool\'s winding model for the pass under study, not checked on a coil',
    'coil_build': 'the tool\'s winding model for the pass under study, not checked on a coil',
    'heat_stripes': 'the tool\'s roll temperature and shape models',
}
# the same for a row read from a pass's own sub-state (package 5)
SUB_MODEL_CAVEATS = {
    'coil_ridges': ('the tool\'s winding model for this pass with the coil sizes entered for the '
                    'case, not checked on a coil'),
    'coil_build': ('the tool\'s winding model for this pass with the coil sizes entered for the '
                   'case, not checked on a coil'),
}
# where a limit comes from: register limit_from -> origin; the skidding threshold is the tool's
LIMIT_ORIGINS = ('entered', 'published', 'computed', 'tool_threshold', 'none')
HEADLINE_ORIGINS = ('entered', 'published')
TOOL_THRESHOLD_IDS = ('skidding',)
_PASS_CODE = re.compile(r'^[A-Z]{1,4}\d{1,2}$')


def limit_origin(reg):
    if reg['id'] in TOOL_THRESHOLD_IDS:
        return 'tool_threshold'
    return {'model': 'computed', 'mill_limits': 'entered', 'entered': 'entered',
            'catalogue': 'published', 'published_rule': 'published'}.get(reg['limit_from'],
                                                                         'none')


def pass_name(label, src, is_case_pass=None):
    """'F2, 30 → 18 µm': the code of the label (when it has one) and the gauges (µm below
    0.1 mm, else mm, both in one unit). The label 'case pass' names the pass under study
    unless ``is_case_pass`` is False (a route row a user labelled so: its gauges alone)."""
    h0, h1 = src['entry_thickness_m'], src['exit_thickness_m']
    unit, k = ('µm', 1e6) if max(h0, h1) < 1e-4 else ('mm', 1e3)
    g = f'{_g(h0 * k)} → {_g(h1 * k)} {unit}'
    code = (label or '').split(' ')[0]
    if label == CASE_PASS_LABEL and is_case_pass is not False:
        return f'the pass under study, {g}'
    return f'{code}, {g}' if _PASS_CODE.match(code) else g


def route_pass_name(p):
    """``pass_name`` of a route pass dict (``route``): its label, gauges and identity."""
    return pass_name(p['label'], p['src'], p.get('is_case_pass'))


def _plain_std(text):
    """A limit source without square-bracket tags or a nested remark."""
    t = re.sub(r'\s*\[[^\]]*\]', '', text or '')
    t = re.sub(r'\s*\(a published limit\)', '', t)
    return t.replace('(', '').replace(')', '').strip()


def _origin_words(row):
    o, cid = row.get('limit_origin'), row['class_id']
    std = _plain_std(row['limit_source'].get('standard'))
    if o == 'entered':
        return ('from the data sheet you entered' if cid in _MILL_QUANTITIES or
                cid == 'bending_range' else 'entered by you')
    if cid == 'herringbone':
        return std                              # the tool's reading, said in the text itself
    if o == 'published':
        return f'published: {std}'
    if o == 'computed':
        if row.get('computed_from') == SUB_PATH and cid in SUB_MODEL_CAVEATS:
            return 'computed by the tool: ' + SUB_MODEL_CAVEATS[cid]
        return 'computed by the tool: ' + MODEL_CAVEATS.get(cid, std)
    if o == 'tool_threshold':
        return 'a threshold the tool sets, not published or checked'
    return std or 'no source'


def _limit_words(row):
    lim, u = row['limit'], row['limit_unit']
    if lim is None:
        return 'no number'
    if row['limit_kind'] == 'window':
        return f'between {q(lim[0], u)} and {q(lim[1], u)}'
    return f'{_KIND_WORDS[row["limit_kind"]]} {q(lim, u)}'


def _est_value(row, e):
    if e.get('value_status') == OUTSIDE_AMOUNT_NOT_KNOWN:
        return e['short']
    if e.get('value_status') == NO_CRITICAL_SPEED:
        return f'no critical speed up to {_g(SPEED_SCAN_M_S[1])} m/s'
    if e.get('value_status') == 'UNSTABLE_AT_LOWEST_SCANNED_SPEED':
        return (f'unstable already at the lowest speed scanned, {_g(SPEED_SCAN_M_S[0])} m/s, '
                'so the operating speed is above the critical speed')
    if row.get('estimates_are') == 'limit':
        return (f'{_KIND_WORDS[row["limit_kind"]]} {q(e["limit"], row["limit_unit"])}'
                if e.get('limit') is not None else 'no onset in the searched range')
    return q(e['value'], row['value_unit'])


def _estimate_words(row):
    return ' and '.join(f'{_est_value(row, e)} for the {e["name"]}'
                        for e in row['estimates'] or [])


def _room(row):
    """'Room to the limit: x, y % of it.' or 'Outside the limit by x.' (a percentage only up
    to 100 % of the limit; temperatures in kelvin only)."""
    dm = _diff_unit(row['value_unit'] or row['limit_unit'])
    if row.get('margin_outside_amount_not_known'):
        # SPEC24 package 7 review: no number for the estimate outside the limit
        m = row['margin']
        if m is None:
            return ' Outside the limit by an amount not known.'
        return (' Outside the limit by an amount not known for one estimate; '
                + (f'room to the limit for the other: {q(m, dm)}.' if m >= 0 else
                   f'the other is outside it by {q(-m, dm)}.'))
    f = row['margin_fraction']
    pct = (f', {_pct(abs(f))} of the limit' if f is not None and abs(f) <= 1 else '')
    if row.get('margin_range'):
        lo, hi = row['margin_range']
        if lo >= 0:
            return f' Room to the limit: {q(lo, dm)} to {q(hi, dm)}.'
        if hi < 0:
            return f' Outside the limit by {q(-hi, dm)} to {q(-lo, dm)}.'
        return (f' From {q(-lo, dm)} outside the limit to {q(hi, dm)} of room, depending on '
                'the estimate.')
    if row['margin'] is None:
        return ''
    if row['margin'] == 0:
        return ' At the limit, which counts as within it.'
    if row['margin'] >= 0:
        return f' Room to the limit: {q(row["margin"], dm)}{pct}.'
    return f' Outside the limit by {q(-row["margin"], dm)}{pct}.'


_ESTIMATE_VERDICT = {
    'WITHIN_FOR_EVERY_ESTIMATE': 'Within the limit for both estimates.',
    'OUTSIDE_FOR_EVERY_ESTIMATE': 'Outside the limit for both estimates.',
    'DEPENDS_ON_THE_ESTIMATE': ('Within the limit for one estimate and outside for the other; '
                                'which holds has not been measured for this case.')}


def sentence(row):
    """The plain sentence of a row. One pattern for a row with a value and a limit: what, on
    which pass, the value, the limit and where it comes from, then the room to the limit; one
    template per other status (L2); three significant digits, units always, temperatures in
    °C."""
    st, name = row['status'], row['plain_name']
    if st not in rr.ROW_STATUSES:
        raise ValueError(f'row status {st!r} has no sentence')
    pn = row.get('pass_name') or ''
    on = f' on {pn}' if pn else ''
    why = row.get('_why') or ''
    val = q(row['value'], row['value_unit']) if row['value'] is not None else None
    note = f' {row["engine_note"][0].upper()}{row["engine_note"][1:]}.' \
        if row.get('engine_note') else ''
    if row.get('_own'):
        # SPEC24 package 6: the gauge, flatness and speed-change rows build their own sentence
        # on the same pattern (what, pass, value, limit, where from, room) with what the
        # number rests on
        s = row['_own']
    elif st in ('WITHIN_LIMIT', 'OUTSIDE_LIMIT') and row['margin'] is not None:
        s = (f'{name}{on}: {val}; limit {_limit_words(row)}, {_origin_words(row)}.'
             + _room(row))
    elif st == 'WITHIN_LIMIT':
        s = f'{name}{on}: within the limit: {why}.'
    elif st == 'OUTSIDE_LIMIT':
        s = (f'{name}{on}: outside the limit: {why}.' if why else
             f'{name}{on}: {val}; limit {_limit_words(row)}, {_origin_words(row)}. '
             'Outside the limit.')
    elif st in _ESTIMATE_VERDICT:
        if row.get('estimates_are') == 'limit':
            s = (f'{name}{on}: {val}; limit {_estimate_words(row)}, {_origin_words(row)}.')
        else:
            s = (f'{name}{on}: {_estimate_words(row)}; limit {_limit_words(row)}, '
                 f'{_origin_words(row)}.')
        s += ' ' + _ESTIMATE_VERDICT[st] + _room(row)
    elif st == 'NO_PUBLISHED_LIMIT':
        s = (f'{name}{on}: {_estimate_words(row) if row.get("estimates") else val}; no '
             'published limit was found for this product.')
    elif st == 'LIMIT_ONLY_NO_MODEL':
        gauge = q(row.get('final_gauge_m'), 'm') if row.get('final_gauge_m') else 'the final gauge'
        if row['limit'] is not None:
            tables = row.get('tables') or []
            n_lim = len({x['limit_per_m2'] for x in tables
                         if x['limit_per_m2'] is not None})
            s = (f'{name}: ' + ('tightest ' if n_lim > 1 else '')
                 + f'limit at {gauge} {_limit_words(row)}, published: '
                 f'{_plain_std(row["limit_source"]["standard"])}.'
                 + (f' The tables of this product at this gauge: {row["limits_words"]}. Which '
                    'one holds is set by the standard and the grade on the order.'
                    if len(tables) > 1 else '')
                 + ' The tool does not predict pinholes.')
        else:
            s = (f'{name}: the published limit is "{row["limit_source"]["standard"]}"; no '
                 f'table of the tool gives a number at {gauge}. The tool does not predict '
                 'pinholes.')
    elif st == 'INFORMATION_ONLY':
        extra = (f' and {q(row["value_second"], "fraction")}' if row.get('value_second')
                 is not None else '')
        s = (f'{name}: the route\'s {row["quantity"]} is {val}{extra}; a source reports '
             f'"{row["limit_source"]["standard"]}". This is a published window, not an '
             'acceptance limit.')
    elif st == 'NO_MODEL':
        lim = row['limit_source']['standard']
        if lim in ('', 'no published limit'):
            lim = ('by agreement' if row.get('judged_by') == 'by_agreement'
                   else 'not published in the tool\'s sources')
        else:
            lim = f'published: "{lim}"'
        s = f'{name}: arises in rolling; the tool has no model for it. The limit is {lim}.'
    elif st == 'SET_BEFORE_OR_AFTER_ROLLING':
        s = (f'{name}: set {_where(row)}; the tool cannot say whether this set-up meets '
             f'"{row["limit_source"]["standard"]}".')
    elif st == 'ARISES_IN_DOUBLED_PASS_NOT_MODELLED':
        s = (f'{name}: arises in the doubled last pass, which the tool does not model; the '
             'passes before it are checked.')
    elif st == 'NOT_KNOWN_WHETHER_LAST_PASS_IS_DOUBLED':
        s = (f'{name}{on}: whether the last pass is doubled is not entered; set it under What '
             'are you rolling.')
        if row.get('status_if_single'):
            s += ' If it is rolled single: ' + row['sentence_if_single']
    elif st == 'LIMIT_NOT_ENTERED':
        v = _estimate_words(row) if row.get('estimates') else (val or 'a value')
        s = f'{name}{on}: {v}; no limit entered, so it is not checked: {why}.'
    elif st == 'CASE_PASS_ONLY':
        s = (f'{name}: computed for the pass under study, {row["case_name"]}, only.'
             if row.get('case_name') else
             f'{name}: computed for the pass under study only, which is not in this route.')
        if row.get('not_selected'):
            s = s[:-1] + '; this pass is not among the passes chosen to be computed on their own.'
    elif st == 'NOT_ASSESSABLE':
        s = f'{name}{on}: not assessable: {why}.'
        if row.get('limit') is not None:
            s += f' The limit is {_limit_words(row)}, {_origin_words(row)}.'
    elif st == 'NOT_ASSESSED_NEEDS_YOUR_VALUE':
        s = f'{name}{on}: not assessed: needs your value: {why}.'
    elif st == 'LIMIT_IN_ANOTHER_UNIT_NOT_COMPARED':
        s = (f'{name}{on}: the limit is given in another unit or condition than the tool '
             'computes, so the two are not compared.')
    elif st == 'NO_COMPARISON_OTHER_ALLOY':
        band = row.get('limit_band')
        span = f', {_g(100 * band[0])} to {q(band[1], "fraction")} reduction' if band else ''
        s = (f'{name}{on}: {val}; no comparison: the onset band{span} ({HERRINGBONE_BASIS}), is '
             f'applied only to Al-Mg alloys with 2 % Mg or more, and {why}.')
    elif st == 'NO_COMPARISON_NEEDS_TENSILE_STRENGTH':
        s = (f'{name}{on}: no comparison: enter the tensile strength. For information, the '
             f'flow stress of the pass is {val}; the minimum is {q(row["limit"], "Pa")}, '
             f'{_origin_words(row)}.')
    elif st == 'FORWARD_SLIP_NOT_USED':
        s = (f'{name}{on}: not assessed: the foil roll-gap model gives a forward slip of {val}, '
             'larger than a producer plans with at this thickness, so it is not used. The threshold is '
             f'{_limit_words(row)}, {_origin_words(row)}.')
    elif st == 'DEPENDS_ON_THE_FRICTION_RANGE':
        # SPEC26 package 2 review: formed by merge_friction_ends with both ends; this is the
        # one-line form for a row given that status by hand
        s = (f'{name}{on}: depends on the friction within the range your logged force allows: '
             'within the limit at one end and outside at the other.')
    else:
        raise ValueError(f'row status {st!r} has no sentence')
    s += note
    if row.get('target_note'):                                       # issue 95
        s += ' ' + row['target_note']
    if row.get('doubtful'):
        s = s[:-1] + DOUBTFUL_SUFFIX + '.'
    return s


_UPSTREAM = 'before rolling (casting, hot rolling or the stock)'
_DOWNSTREAM = 'after rolling (annealing, slitting, coating or finishing)'


def _where(row):
    a = row['arises_in']
    parts = ([_UPSTREAM] if 'upstream' in a else []) + ([_DOWNSTREAM] if 'downstream' in a
                                                         else [])
    return ' and '.join(parts) or 'outside rolling'


# ============================================================================== section
def _product_scope(prod):
    sc = prod.single_stand_scope
    if sc is None:
        return {'status': 'SINGLE_STAND_SCREEN', 'sentence': '', 'sources': []}
    text = sc.text.rstrip('.').replace('(', '').replace(')', '')
    return {'status': sc.topic, 'sources': list(sc.sources),
            'sentence': (f'{prod.name}: {text[0].lower()}{text[1:]}, as published in '
                         f'{" and ".join(sc.sources)}. The tool screens one stand at a time '
                         'with one flow stress per pass and does not model this; the table '
                         'below is for the passes as entered.')}


def placement(reg_row):
    """'per_pass' or 'route': where a register row of a product goes in the table."""
    t = reg_row['treatment']
    if t in ('NO_MODEL', 'OUTSIDE', 'DOUBLED', 'RULE_LIMIT', 'ROUTE_WINDOW'):
        return 'route'
    if reg_row['scope_today'] == 'final_pass':
        return 'route'
    return 'per_pass'


def _finish(row):
    if 'K' in (row['value_unit'], row['limit_unit']) and row['margin'] is not None:
        # a temperature has no ratio scale here: the margin in kelvin only (no fraction)
        row.update(margin_fraction=None, margin_fraction_range=None,
                   margin_fraction_status='TEMPERATURE_MARGIN_IN_KELVIN_ONLY')
    why = row.pop('_why', '')
    row['_why'] = why
    row['sentence'] = sentence(row)
    row.pop('_why')
    row.pop('_own', None)
    core = row.pop('_core', None)
    if core:
        # the row's sentence without what the number rests on (for the headline lists)
        row['sentence_short'] = core
    if row['status'] == 'NOT_ASSESSABLE' and not row['reason']:
        row['reason'] = why
    return row


def _pass_row(ctx, reg, p, doubled):
    row = _blank(reg, 'this_pass', p['label'])
    row['pass_name'] = pass_name(p['label'], p['src'], p['is_case_pass'])
    cid = reg['id']
    t = reg['treatment']
    try:
        if t == 'NEW_GAUGE':                         # SPEC24 package 6
            _fill_thickness(ctx, row, p)
            if _is_last(ctx, p):
                # SPEC29 package 15 (added key): the gauge's noise beside the budget
                row['measurement_noise'] = _measurement_noise(ctx, row, p)
        elif t in ('NEW_FLAT_I', 'FLAT_OTHER'):
            _fill_flatness(ctx, row, p)
        elif cid in GAUGE_BUDGET_IDS:
            _fill_off_gauge(ctx, row, p)
        elif cid in CASE_ONLY_IDS or t == 'EXIST_CASE':
            if p['is_case_pass'] and cid in _CASE_FILLERS:
                # scope: where the table has this class's values: every checked pass when each
                # other pass has its own state (package 5), else the pass under study only
                row['scope'] = ctx.case_scope
                row['computed_from'] = 'main_result'
                _CASE_FILLERS[cid](ctx, row, p)
            elif p['is_case_pass']:
                _not_assessable(row, 'the tool has no value for this class on this pass')
            else:
                _sub_row(ctx, row, p)
        elif cid in _EVERY_FILLERS:
            _EVERY_FILLERS[cid](ctx, row, p)
        else:
            _not_assessable(row, 'the tool has no value for this class on this pass')
        if (cid in ONE_SIDED_IDS or t in ('NEW_GAUGE', 'NEW_FLAT_I', 'FLAT_OTHER')) and \
                row['status'] not in ('CASE_PASS_ONLY',):
            _one_sided(ctx, row, p)               # SPEC30 package 8
    except bproc.SECTION_ERRORS as exc:
        _not_assessable(row, 'the row could not be formed', bproc.failed(cid, exc)['error'])
    _target_note(ctx, row)                        # issue 95
    if ctx.model_ranges[p['label']]['status'] == MODEL_RANGE[1]:
        row['doubtful'] = True
    if doubled == 'not_known' and _is_last(ctx, p):
        _finish(row)
        row['status_if_single'] = row['status']
        row['sentence_if_single'] = row['sentence']
        row['status'] = 'NOT_KNOWN_WHETHER_LAST_PASS_IS_DOUBLED'
    return _finish(row)


def _sub_ctx(ctx, p):
    """The context of a pass's own sub-state: its sub-case and reduced result; the route, the
    product and the model ranges of the main run."""
    e = ctx.states[p['label']]
    sub = _Ctx(e['_sub'], e['_state'], [dict(p, is_case_pass=True)])
    sub.sub, sub.checked, sub.product_id = True, ctx.checked, ctx.product_id
    sub.doubled = getattr(ctx, 'doubled', None)
    sub.doubled_from = getattr(ctx, 'doubled_from', None)
    sub.model_ranges = ctx.model_ranges
    sub.not_carried = {x['input']: x['what'] for x in _not_carried(ctx.case)}
    sub.temperature_offset_k = ctx.temperature_offset_k
    return sub


def _sub_row(ctx, row, p):
    """A case-pass-only class on another pass (SPEC24 package 5): read from that pass's own
    sub-state; a failed state makes the row not assessable with its reason (never another
    pass's number, L15); a pass not selected reads CASE_PASS_ONLY."""
    e = ctx.states.get(p['label']) or {'status': 'NOT_SELECTED'}
    if e['status'] == 'NOT_SELECTED':
        row.update(status='CASE_PASS_ONLY', scope='case_pass_only',
                   case_label=ctx.case_label, case_name=ctx.case_name,
                   not_selected=isinstance(ctx.per_pass, list))
        return row
    row['computed_from'] = SUB_PATH
    if e['status'] == 'FAILED':
        return _not_assessable(row, 'the computation of this pass on its own did not finish',
                               e['reason'])
    if row['class_id'] not in _CASE_FILLERS:
        return _not_assessable(row, 'the tool has no value for this class on this pass')
    return _CASE_FILLERS[row['class_id']](_sub_ctx(ctx, p), row, p)


_ROUTE_FILLERS = {'RULE_LIMIT': _fill_pinholes, 'ROUTE_WINDOW': _fill_route_window}


def _route_row(ctx, reg, doubled):
    row = _blank(reg, 'route', '')
    t = reg['treatment']
    try:
        if t == 'NO_MODEL':
            row['status'] = 'NO_MODEL'
        elif t == 'OUTSIDE':
            row['status'] = 'SET_BEFORE_OR_AFTER_ROLLING'
        elif t == 'DOUBLED':
            row['status'] = ('NOT_KNOWN_WHETHER_LAST_PASS_IS_DOUBLED' if doubled == 'not_known'
                             else 'ARISES_IN_DOUBLED_PASS_NOT_MODELLED')
        elif t in _ROUTE_FILLERS:
            row['scope'] = 'final_pass' if t == 'RULE_LIMIT' else 'route'
            _ROUTE_FILLERS[t](ctx, row, ctx.checked, reg)
        elif reg['id'] == 'strength_elongation':
            row['scope'] = 'final_pass'
            _fill_strength(ctx, row, ctx.checked, reg)
        else:
            _not_assessable(row, 'the tool has no value for this class on the route')
    except bproc.SECTION_ERRORS as exc:
        _not_assessable(row, 'the row could not be formed', bproc.failed(reg['id'], exc)['error'])
    return _finish(row)


def _order(rows, origins):
    """Rows by room to their limit: first those outside by a known amount (by fraction),
    then those outside (for an estimate) by an amount not known, which cannot be ranked by size
    and are taken in register class order, then those within (by fraction)."""
    order = {c: i for i, c in enumerate(rr.CLASS_IDS)}
    cand = []
    for i, r in enumerate(rows):
        if r['status'] not in MARGIN_STATUSES or r['limit_origin'] not in origins:
            continue
        f = r['margin_fraction']
        if r.get('margin_outside_amount_not_known'):
            group, f = (0, f) if f is not None and f < 0 else (1, 0.0)
        elif f is None:
            continue
        else:
            group = 0 if f < 0 else 2
        cand.append(((group, f, order[r['class_id']], i), r))
    return [r for _, r in sorted(cand, key=lambda x: x[0])]


def _short(r):
    """'<what> on <pass>: <value>; limit <limit>, <origin>. <room>' (the row's own pattern;
    a gauge or flatness row without the sentences on what its number rests on)."""
    if r.get('sentence_short'):
        return r['sentence_short']
    return r['sentence'] if not r.get('doubtful') else r['sentence'][:-len(DOUBTFUL_SUFFIX) - 1]


def _weakest(rows):
    """Among rows whose limit is entered or published (never one the tool computes itself):
    the row with the smallest margin fraction (a range: its lower end); ties by register class
    order, then the order given. Temperatures have no fraction and are named apart."""
    best = _order(rows, HEADLINE_ORIGINS)
    if not best:
        return {'status': 'NO_MARGIN_IN_THE_TABLE', 'label': None, 'class_id': None,
                'margin_fraction': None,
                'sentence': 'No row against an entered or published limit has both a value and '
                            'a limit, so no smallest room is named.'}
    r = best[0]
    return {'status': 'NAMED', 'label': r['label'] or None, 'class_id': r['class_id'],
            'margin_fraction': r['margin_fraction'],
            'sentence': ('Closest to an entered or published limit'
                         + (' or to the herringbone band' if r['class_id'] == 'herringbone' else '')
                         + ': ' + _short(r)
                         + ' It is named to read first, not a verdict on the pass.')}


def _closest_computed(rows, n=3):
    """The rows closest to a limit the tool computes itself (or a threshold it sets), never the
    headline: the n smallest margin fractions. The chatter row is left out (SPEC29 A12 fix 7):
    its onset speed is too low for foil stock, so it led this list on passes mills run daily; it
    keeps its own row."""
    return [{'label': r['label'], 'class_id': r['class_id'],
             'margin_fraction': r['margin_fraction'], 'sentence': _short(r)}
            for r in _order([r for r in rows if r['class_id'] != 'chatter_marks'],
                            ('computed', 'tool_threshold'))[:n]]


def _closest_temperature(rows):
    t = [r for r in rows if r['margin_fraction_status'] == 'TEMPERATURE_MARGIN_IN_KELVIN_ONLY'
         and r['status'] in MARGIN_STATUSES and r['limit_origin'] in HEADLINE_ORIGINS]
    if not t:
        return None
    r = min(t, key=lambda r: r['margin'])
    return {'label': r['label'], 'class_id': r['class_id'], 'margin_k': r['margin'],
            'sentence': ('Closest temperature to its limit, by the room in kelvin: '
                         + _short(r))}


def checked_passes(case, sc, passes):
    """``(checked passes, doubled, where from, in route)`` of a route. A doubled last pass is not
    among the checked ones. It is in the route only when the route goes down to the product gauge:
    with a product gauge entered below the route's last exit gauge, every pass of the route is a
    pass before the doubled one, so every pass is checked and ``in route`` is False."""
    pid = sc['product'] or case['material'].get('product')
    doubled, doubled_from = rr.last_pass_doubled(pid, case)
    if doubled != 'yes' or not passes:
        return list(passes), doubled, doubled_from, doubled == 'yes'
    final = (sc.get('recipe') or {}).get('final_thickness_m')
    if final is not None and final < passes[-1]['src']['exit_thickness_m'] * (1 - 1e-9):
        return list(passes), doubled, doubled_from, False
    return passes[:-1], doubled, doubled_from, True


def section(case, result, gauge_forces=None, back_out=None):
    """The ``setup_check`` result section (``case``: the effective case of ``diagnose``;
    ``gauge_forces``: a callable giving the force derivatives of the pass under study for the
    gauge budget, SPEC24 package 6; without it the pass under study has no gauge budget;
    ``back_out(src, force_n, state_model)``: the back-out of SPEC26 on the run's bite cache,
    for the lower end of a friction where the rolls touch; without it a cache of its own)."""
    sc = case.get('setup_check')
    if sc is None:
        return bproc.not_supplied('setup_check is null or absent')
    pid = sc['product'] or case['material'].get('product')
    chosen = 'setup_check.product' if sc['product'] else 'material.product'
    prod = bpr.product(pid)
    reg = rr.register(pid, case)
    passes, left, rule = route(case, sc)
    checked, doubled, doubled_from, doubled_in_route = checked_passes(case, sc, passes)
    ctx = _Ctx(case, result, passes)
    ctx.checked = checked
    ctx.last_label = checked[-1]['label'] if checked else None
    ctx.product_id = pid
    ctx.model_ranges = {p['label']: model_range(ctx, p) for p in passes}
    ctx.per_pass = sc['per_pass']
    run_stage.reached('passes')
    # the doubled last pass on its own, beside the states of the route (an estimate, apart)
    pack = None
    if doubled_in_route and passes:
        why = doubled_pack.why_not(case, sc, passes[-1])
        pack = {'why_not': why, 'state': None,
                'sub': None if why else doubled_pack.pack_case(case, passes[-1])}
    ctx.states = per_pass_states(case, checked, sc, pack)       # SPEC24 package 5
    run_stage.reached('limits')
    # SPEC30 package 6: the waits between the passes, before the rows (only when entered); the
    # table checks the recipe's proposal: the waits apply to the route you entered (O12)
    waits = None
    if sc.get('between_passes') is not None:
        from . import recipe_search
        proposal = bool(((sc.get('recipe') or {}).get(recipe_search.PRE_KEY) or {})
                        .get('checked'))
        waits = between_passes.block(case, result, passes, ctx.last_label, proposal)
        ctx.temperature_offset_k = between_passes.offsets(waits)
    # SPEC26 package 2: the friction of each checked pass and where it came from
    ctx.route_friction = route_friction_rows(result, case)
    ctx.fs_rows = {}
    ctx.back_out = (back_out if back_out is not None or not ctx.route_friction
                    else _back_out_here(case))
    ctx.case_scope = ('this_pass' if all(e['status'] in ('CASE_PASS', 'COMPUTED', 'FAILED')
                                         for e in ctx.states.values()) else 'case_pass_only')
    # SPEC24 package 6: the gauge budget over the route (each pass from its own state)
    ctx.sc, ctx.doubled, ctx.gauge_forces, ctx.loops = sc, doubled, gauge_forces, {}
    ctx.doubled_from = doubled_from
    ctx.flat_passes, ctx.flat_classes = [], None
    ctx.gauge = gauge_block(ctx, sc)
    ctx.gauge_by_label = {e['label']: e for e in ctx.gauge['passes']}
    scope = _product_scope(prod)
    per_pass_reg = [r for r in reg if placement(r) == 'per_pass']
    route_reg = [r for r in reg if placement(r) == 'route']
    out_passes = []
    for p in checked:
        rows = [_pass_row(ctx, r, p, doubled) for r in per_pass_reg]
        out_passes.append({'label': p['label'], 'row_index': p['row_index'],
                           'is_case_pass': p['is_case_pass'],
                           'model_range': ctx.model_ranges[p['label']],
                           'pass_name': pass_name(p['label'], p['src'], p['is_case_pass']),
                           'rows': rows, 'weakest': _weakest(rows),
                           # SPEC24 package 9 (added key): the plain names of the roll
                           # model's two estimates on this pass, from its own state (A7)
                           'estimate_names': _level_words(ctx, p),
                           # SPEC26 package 2 (added key): the friction used on this pass and
                           # where it came from; for a backed-out one its roll contact
                           'friction_source': friction_source(ctx, p, rows)})
    route_rows = [_route_row(ctx, r, doubled) for r in route_reg]
    for e in ctx.gauge['passes']:
        e.pop('_src', None)
    # SPEC24 package 7: Part B, how each setting moves each margin of a pass (opt-in; inside
    # its own guard, L6: an error is this block's FAILED status, the table stands)
    ctx.per_pass_reg = per_pass_reg
    ctx.rows_by_label = {p['label']: {r['class_id']: r for r in p['rows']} for p in out_passes}
    sensitivity = _sensitivity(ctx, sc)
    _apply_speed_terms(ctx, sensitivity, out_passes, per_pass_reg, doubled)
    # SPEC25 package 2: along the coil, last and inside its own guard (L6)
    if sc.get('along_coil') is not None:
        run_stage.reached('coil')
    along_coil = along_coil_block(case, checked, ctx)
    # SPEC26 package 2 review: a pass whose friction range comes from the roll contact gets its
    # rows at both ends of the range (Part B and the along-coil block above read the pass as
    # computed, at the upper end)
    friction_range_rows(ctx, out_passes, sc, along_coil, sensitivity)
    every = [r for p in out_passes for r in p['rows']] + route_rows
    sentences = []
    flags = [CHECKED_FLAG]
    if scope['status'] != 'SINGLE_STAND_SCREEN':
        sentences.append(scope['sentence'])
        flags.append(SCOPE_FLAG)
    if doubled == 'yes' and not doubled_in_route:
        flags.append(DOUBLED_FLAG)
        sentences.append('The double pass (two sheets rolled together) down to the product gauge '
                         'is not in the route. Every pass of the route comes before it and is '
                         'checked.')
    elif doubled == 'yes':
        flags.append(DOUBLED_FLAG)
        sentences.append(
            f'The last pass, {route_pass_name(passes[-1])}, is doubled (two sheets rolled '
            'together). It is shown apart as an estimate and not counted: the route is checked '
            'up to the pass before it' + (f', {route_pass_name(checked[-1])}.'
                                          if checked else '; no pass is left to check.'))
    if any(r['status'] in OUTSIDE_STATUSES for r in every):
        flags.append(OUTSIDE_FLAG)
    if any(r['status'] == 'DEPENDS_ON_THE_ESTIMATE' for r in every):
        flags.append(DEPENDS_FLAG)
    if any(p['model_range']['status'] == MODEL_RANGE[1] for p in out_passes):
        flags.append(DOUBTFUL_FLAG)
    if ALONG_COIL_FLAG in (along_coil.get('flags') or []):
        flags.append(ALONG_COIL_FLAG)
    weakest = _weakest(every)
    sentences.append(weakest['sentence'])
    temperature = _closest_temperature(every)
    if temperature:
        sentences.append(temperature['sentence'])
    computed = _closest_computed(every)
    sentences.append(NOT_A_VERDICT)
    engine = _engine_block(ctx, case)
    if engine['computed_labels'] or engine['failed_labels']:
        sentences.append(engine['sentence'])
    case_label = next((p['label'] for p in passes if p['is_case_pass']), None)
    rt = {'labels': [p['label'] for p in passes], 'left_out': left,
          'case_pass_label': case_label,
          'case_pass_status': 'CASE_PASS_IN_ROUTE' if case_label else 'CASE_PASS_NOT_IN_ROUTE',
          'last_pass_doubled': doubled, 'last_pass_doubled_from': doubled_from,
          'checked_labels': [p['label'] for p in checked], 'rule': rule}
    if doubled == 'yes' and not doubled_in_route:
        rt['doubled_pass_in_route'] = False    # added key, only then
    nm = {'no_model': [r['class_id'] for r in route_rows if r['treatment'] == 'NO_MODEL'],
          'set_before_or_after_rolling': [r['class_id'] for r in route_rows
                                          if r['treatment'] == 'OUTSIDE'],
          'doubled_pass': [r['class_id'] for r in route_rows if r['treatment'] == 'DOUBLED']}
    counts = {}
    for r in every:
        counts[r['status']] = counts.get(r['status'], 0) + 1
    out = {'status': STATUS, 'not_supplied': False,
           'product': {'id': prod.id, 'name': prod.name, 'family': prod.family,
                       'chosen_from': chosen},
           'product_scope': scope, 'route': rt, 'per_pass': sc['per_pass'],
           'passes': out_passes, 'route_rows': route_rows, 'weakest': weakest,
           'closest_temperature': temperature,
           'closest_to_computed_limits': computed,
           'not_modelled': nm,
           'status_counts': {k: counts[k] for k in rr.ROW_STATUSES if k in counts},
           'sentences': sentences, 'provenance': sc['provenance'],
           'basis': _basis(engine), 'flags': flags,
           'limitations': list(LIMITATIONS) + ([SUB_LIMITATION] if engine['computed_labels']
                                                else []),
           'per_pass_engine': engine,
           'targets': sc.get('targets'),
           'targets_used': targets_used(ctx),
           'gauge_tolerance': ctx.gauge,
           'flatness': {'status': 'COMPUTED', 'not_supplied': False, 'what': FLATNESS_WHAT,
                        'passes': ctx.flat_passes, 'classes': ctx.flat_classes or [],
                        'basis': list(FLATNESS_BASIS)},
           'sensitivity': sensitivity,
           'along_coil': along_coil,
           # SPEC27 package 2: the recipe, last and in its own guard (L6); package 3: with the
           # rows of the check, for the check of a proposed route
           'recipe': recipe_block(case, result, passes, checked, out_passes, along_coil, ctx)}
    if waits is not None:
        out['between_passes'] = waits             # SPEC30 package 6 (added key, waits only)
    fl_block = full_length_block(ctx, out_passes)
    if fl_block is not None:
        out['full_length'] = fl_block             # SPEC30 package 8 (added key)
    if doubled_in_route and passes:
        # SPEC29 package 12 (added key, a doubled last pass only): the doubled pass estimated as
        # one strip of twice the gauge; never the headline, never in the counts (O4, H5)
        out['doubled_pass'] = doubled_pass_block(case, passes[-1], doubled_from)
        if out['doubled_pass']['status'] != 'FAILED':
            out['doubled_pass']['pack'] = doubled_pack.block(ctx, passes[-1], pack)
    # issue 95 rank 5 (added key): the strip break indicators, last; never the headline, never in
    # the counts
    out['break_indicators'] = break_block(ctx, sc, out_passes, along_coil)
    # issue 95 rank 7 (added keys): output, drive energy and the off-gauge length at head and
    # tail, after everything else; computed figures, never in the headline or the counts
    out['output_energy'] = output_block(ctx, sc, out_passes, along_coil)
    out['off_gauge_length'] = off_gauge_block(ctx, along_coil)
    # issue 95 rank 9 (added keys, only where they apply): the surface for coating of battery foil
    # and the final anneal of an annealed product, last; published figures, never in the headline
    # or the counts
    for key, form in (('surface_for_coating', coating_block), ('final_anneal', anneal_block)):
        block = form(ctx, sc)
        if block is not None:
            out[key] = block
    json.dumps(out, allow_nan=False)
    return out


# SPEC29 package 12: the doubled pass of the set-up check, an estimate
DOUBLED_ESTIMATE_STATUSES = ('ESTIMATE_WITHIN_ENTERED_LIMIT', 'ESTIMATE_ABOVE_ENTERED_LIMIT',
                             'ESTIMATE_LIMIT_NOT_ENTERED', 'ESTIMATE_NOT_AVAILABLE',
                             'ESTIMATE_NOT_CREDIBLE_NOT_USED')
DOUBLED_ESTIMATE_WORDS = {
    'ESTIMATE_NOT_CREDIBLE_NOT_USED': 'not credible: not used',
    'ESTIMATE_WITHIN_ENTERED_LIMIT': 'estimate within the entered limit',
    'ESTIMATE_ABOVE_ENTERED_LIMIT': 'estimate above the entered limit',
    'ESTIMATE_LIMIT_NOT_ENTERED': 'estimate; no limit entered',
    'ESTIMATE_NOT_AVAILABLE': 'no estimate'}
DOUBLED_NOT_BUILT = (
    'troughs per sheet: they need the lateral stress of the spans of the doubled pass, which '
    'the route check does not form for a pass it does not check',
    'the split between the two sheets: each sheet is taken as half the pack, in gauge and in '
    'tension, with no slip between them',
    'the matt side, bright spots and new pinholes: they arise between the sheets')
DOUBLED_BLOCK_SENTENCE = ('Not the headline and not counted: the route is checked up to the pass '
                          'before the doubled pass, and the doubled pass is shown here only as '
                          'an estimate (one strip of twice the gauge).')


def _doubled_limit_row(quantity, words, value, unit, limit, source, not_used=None):
    row = {'quantity': quantity, 'name': words, 'value': value, 'unit': unit,
           'limit': limit, 'limit_kind': 'maximum',
           'limit_source': source if limit is not None else None}
    if not_used:     # ruling B: a not-credible thin fallback is never compared with a limit
        row.update(status='ESTIMATE_NOT_CREDIBLE_NOT_USED',
                   status_words=DOUBLED_ESTIMATE_WORDS['ESTIMATE_NOT_CREDIBLE_NOT_USED'],
                   reason=not_used)
        return row
    if value is None:
        st = 'ESTIMATE_NOT_AVAILABLE'
    elif limit is None:
        st = 'ESTIMATE_LIMIT_NOT_ENTERED'
    else:
        m, f, fs, _ = margin_of(value, limit, 'maximum')
        row.update(margin=m, margin_fraction=f, margin_fraction_status=fs)
        st = ('ESTIMATE_WITHIN_ENTERED_LIMIT' if m >= 0 else 'ESTIMATE_ABOVE_ENTERED_LIMIT')
    row.update(status=st, status_words=DOUBLED_ESTIMATE_WORDS[st])
    return row


def doubled_pass_block(case, last, doubled_from):
    """``setup_check.doubled_pass`` (SPEC29 package 12): the doubled last pass of the route
    (``last``, gauges per sheet) as one strip of twice the gauge (``thin_gauge.one_strip``):
    force, torque and roll power against the entered mill limits with their margins, each row
    an ESTIMATE status; per-sheet rows that need no roll gap (the floor of the doubled pass,
    the wrinkle rule, the pinhole tables at the sheet's gauge). Not the headline, not in the
    counts; an error is the block's FAILED status (L6)."""
    try:
        inputs = (case.get('setup_check') or {}).get('doubled_inputs')
        sheets = (inputs or {}).get('sheets') or 2
        est = thin_gauge.one_strip(case, last['src'], 'doubled', label=last['label'],
                                   kind_from=doubled_from or 'not entered', sheets=sheets)
        lim = case.get('mill_limits') or {}
        src_words = 'the mill limits you entered (mill_limits)'
        nu = est.get('not_used_reason')
        rows = [_doubled_limit_row('separating_force_n', 'roll force', est.get('force_n'), 'N',
                                   lim.get('max_separating_force_n'), src_words, nu),
                _doubled_limit_row('torque_per_work_roll_nm', 'torque per work roll',
                                   est.get('torque_per_work_roll_nm'), 'N m',
                                   lim.get('max_torque_per_work_roll_nm'), src_words, nu),
                _doubled_limit_row('roll_mechanical_power_w', 'roll power',
                                   est.get('roll_mechanical_power_w'), 'W',
                                   lim.get('max_roll_mechanical_power_w'), src_words, nu)]
        h1 = last['src']['exit_thickness_m']
        e_strip = case['material']['youngs_modulus_pa']
        per_sheet = [{
            'item': 'floor', 'gauge_per_sheet_m': h1, 'record': est['floor'],
            'sentence': est['floor']['sentence']}, {
            'item': 'wrinkle_rule', 'gauge_per_sheet_m': h1,
            'wrinkle_onset_i_units': 1e5 * last['src']['exit_tension_pa'] / e_strip,
            'sentence': ('Wrinkle rule of thumb per sheet: residual compression above '
                         f'{1e5 * last["src"]["exit_tension_pa"] / e_strip:.3g} I-units at the '
                         'exit tension wrinkles a sheet [V S27; D]; the tension of each sheet '
                         'is the pack\'s tension as a stress (the split between the sheets is '
                         'not modelled).')}]
        stds, st_status, basis = recipe_rules.standards_for(case, None)
        rules = thin_gauge.doubled_rules(last['src'], case['material'].get('temper'), inputs)
        tables = {t['standard']: t for t in bpr.PINHOLE_LIMITS}
        pin = []
        for sname in stds:
            band, prow = recipe_rules.pinhole_lookup(tables[sname], h1)
            pin.append({'standard': sname, 'band': None if band is None else band['label'],
                        'rows': prow})
        per_sheet.append({'item': 'pinholes', 'gauge_per_sheet_m': h1, 'status': st_status,
                          'standard_basis': basis, 'standards': pin})
        return {'status': est['status'], 'not_supplied': False, 'label': last['label'],
                'last_pass_doubled_from': doubled_from, 'estimate': est,
                'limit_rows': rows, 'per_sheet_rows': per_sheet,
                'not_built': list(DOUBLED_NOT_BUILT),
                # SPEC29 package 14: published practice of the doubled pass, marks only (O20)
                'rules': rules,
                'friction_range': doubled_pack.friction_range(case, last)
                if est['status'] == thin_gauge.ESTIMATE else None,
                'headline': False, 'counted': False,
                'flags': [thin_gauge.ESTIMATE_FLAG] + rules['flags'],
                'sentence': DOUBLED_BLOCK_SENTENCE + ' ' + est['sentence']}
    except (ValueError, KeyError, TypeError, ArithmeticError) as exc:
        return {'status': 'FAILED', 'not_supplied': False,
                'error': f'doubled_pass: {type(exc).__name__}: {exc}'}


def recipe_block(case, result, passes, checked, out_passes=None, along_coil=None, ctx=None):
    """``setup_check.recipe`` (SPEC27 package 2): not supplied without the input, else the
    block of ``recipe_search.section``; an error is the block's FAILED status (L6), never the
    table's. ``out_passes`` (package 3): the table's passes with their rows (None where the
    table did not finish), read by the check of a proposed route. Package 4: the block gains
    the record (``passes``, ``states``, ``record``; ``recipe_record.add_to_block``) from the
    table's passes and the along-coil block ``along_coil``; ``ctx``: the table's context (for
    a second roll start). A fault there is the record's own FAILED status; the block stands."""
    if (case.get('setup_check') or {}).get('recipe') is None:
        return bproc.not_supplied('setup_check.recipe is null or absent')
    from . import recipe_search
    try:
        block = recipe_search.section(case, result, passes, checked, out_passes)
    except bproc.SECTION_ERRORS as exc:
        return bproc.failed('setup_check.recipe', exc)
    from . import recipe_record
    return recipe_record.add_to_block(block, case, result, checked, out_passes, along_coil, ctx)


def along_coil_block(case, checked=None, ctx=None):
    """``setup_check.along_coil`` (SPEC25 package 2): not supplied without the input, else the
    block of ``coil_course.section``; an error is the block's FAILED status (L6), never the
    table's. ``checked``: the checked passes (formed by the block when None, so the block is
    formed also when the table could not be). SPEC25 packages 3 and 4: each pass gains
    ``speed_states`` (``coil_states.add_to_block``) from the table's context ``ctx`` (the main
    result and the per-pass states); without it (the table did not finish) they read not
    computed. A fault there is the speed states' own FAILED status; the timeline stands."""
    if (case.get('setup_check') or {}).get('along_coil') is None:
        return bproc.not_supplied('setup_check.along_coil is null or absent')
    from . import coil_course
    try:
        if checked is None:
            checked = coil_course._checked(case)
        block = coil_course.section(case, checked)
    except bproc.SECTION_ERRORS as exc:
        return bproc.failed('setup_check.along_coil', exc)
    from . import coil_states
    try:
        coil_states.add_to_block(block, case, checked, ctx)
    except bproc.SECTION_ERRORS as exc:
        err = bproc.failed('setup_check.along_coil speed states', exc)
        for ent in (block.get('passes') or {}).values():
            ent['speed_states'] = dict(err, sentences=[], sentence='')
    # SPEC25 package 5: the reels of each pass beside its timeline and speed states, in their
    # own guard (L6)
    from . import reel_budget
    try:
        reel_budget.add_to_block(block, case, checked, ctx)
    except bproc.SECTION_ERRORS as exc:
        err = bproc.failed('setup_check.along_coil reels', exc)
        for ent in (block.get('passes') or {}).values():
            ent['reels'] = dict(err, sentences=[], sentence='')
    # SPEC25 package 6: the roll crown and the bending along the coil, in their own guard (L6)
    from . import coil_crown
    try:
        coil_crown.add_to_block(block, case, checked, ctx)
    except bproc.SECTION_ERRORS as exc:
        err = bproc.failed('setup_check.along_coil roll crown', exc)
        for ent in (block.get('passes') or {}).values():
            ent['crown'] = dict(err, sentences=[], sentence='')
    # SPEC25 package 7: the tail estimate, in its own guard (L6)
    from . import coil_tail
    try:
        coil_tail.add_to_block(block, case, checked, ctx)
    except bproc.SECTION_ERRORS as exc:
        err = bproc.failed('setup_check.along_coil tail', exc)
        for ent in (block.get('passes') or {}).values():
            ent['tail'] = dict(err, sentences=[], sentence='')
    return block


def break_block(ctx, sc, out_passes, along_coil):
    """``setup_check.break_indicators`` (issue 95 rank 5): rules of thumb beside the table, from
    the finished rows and the along-coil block, in its own guard (L6). It is formed last and
    nothing reads it: no tally, flag, weakest margin or sentence of the section."""
    from . import break_indicators
    try:
        return break_indicators.section(ctx, sc, out_passes, along_coil)
    except bproc.SECTION_ERRORS as exc:
        return bproc.failed('setup_check.break_indicators', exc)


def output_block(ctx, sc, out_passes, along_coil):
    """``setup_check.output_energy`` (issue 95 rank 7): output and drive energy per pass and for
    the route, from the finished rows and the along-coil block, in its own guard (L6). Nothing
    reads it."""
    from . import output_energy
    try:
        return output_energy.section(ctx, sc, out_passes, along_coil)
    except bproc.SECTION_ERRORS as exc:
        return bproc.failed('setup_check.output_energy', exc)


def off_gauge_block(ctx, along_coil):
    """``setup_check.off_gauge_length`` (issue 95 rank 7): the strip outside the thickness
    tolerance at head and tail, from the finished along-coil block, in its own guard (L6).
    Nothing reads it."""
    from . import output_energy
    try:
        return output_energy.off_gauge_section(ctx, along_coil)
    except bproc.SECTION_ERRORS as exc:
        return bproc.failed('setup_check.off_gauge_length', exc)


def coating_block(ctx, sc):
    """``setup_check.surface_for_coating`` (issue 95 rank 9): what is published to move the wetting
    value, and the roughness beside a published window, for battery collector foil (None for any
    other product), in its own guard (L6). Nothing reads it."""
    from . import after_mill
    try:
        return after_mill.coating_section(ctx, sc)
    except bproc.SECTION_ERRORS as exc:
        return bproc.failed('setup_check.surface_for_coating', exc)


def anneal_block(ctx, sc):
    """``setup_check.final_anneal`` (issue 95 rank 9): the published rule for the anneal time of
    an annealed product (None for a hard one), in its own guard (L6). Nothing reads it."""
    from . import after_mill
    try:
        return after_mill.anneal_section(ctx, sc)
    except bproc.SECTION_ERRORS as exc:
        return bproc.failed('setup_check.final_anneal', exc)


def _sensitivity(ctx, sc):
    """``setup_check.sensitivity`` (SPEC24 package 7): not supplied without the input, else
    the block of ``setup_sensitivity.section``; an error is the block's FAILED status (L6)."""
    if sc.get('sensitivity') is None:
        return bproc.not_supplied('setup_check.sensitivity is null or absent')
    from . import setup_sensitivity
    try:
        return setup_sensitivity.section(ctx, sc)
    except bproc.SECTION_ERRORS as exc:
        return bproc.failed('setup_check.sensitivity', exc)


def _apply_speed_terms(ctx, sens, out_passes, per_pass_reg, doubled):
    """SPEC24 package 8: the speed-change row of a pass whose exit speed the sensitivity run
    re-solved takes its speed term from those states (``setup_sensitivity.speed_terms``) in
    place of the budget's own estimate; the row is formed again by its filler and the pass's
    weakest margin with it. The gauge block keeps the re-solved terms beside the budget's."""
    terms = (sens or {}).get('speed_terms') if isinstance(sens, dict) else None
    if not terms:
        return
    ctx.speed_resolved = terms
    reg = next((r for r in per_pass_reg if r['id'] == 'off_gauge_speed_change'), None)
    by_label = {p['label']: p for p in ctx.checked}
    for op in out_passes:
        lab = op['label']
        if lab not in terms:
            continue
        g = ctx.gauge_by_label.get(lab)
        if g is not None:
            g['speed_term_from_resolved_states'] = {
                k: {x: v[x] for x in ('status', 'dforce_du_n_per_m_s', 'elasticities')
                    if x in v} for k, v in terms[lab]['ends'].items()}
        if reg is None:
            continue
        new = _pass_row(ctx, reg, by_label[lab], doubled)
        if g is not None:
            g.pop('_src', None)
        op['rows'] = [new if r['class_id'] == 'off_gauge_speed_change' else r
                      for r in op['rows']]
        op['weakest'] = _weakest(op['rows'])
        ctx.rows_by_label[lab]['off_gauge_speed_change'] = new


def rows_from_states(mctx, items):
    """The table rows of one or more consecutive checked passes from re-solved states (SPEC24
    package 7). ``items``: in rolling order, ``(p, sub, state, src)`` with ``p`` the route's
    pass, ``sub`` its (perturbed) sub-case, ``state`` the reduced result of ``sub`` and
    ``src`` the pass's values in that state. Each pass's rows are formed by the fillers of the
    table, with the pass as the pass under study of its own state (L15: nothing of another
    state is read); the gauge budget runs over these passes, from the variation the route
    carries into the first of them at the operating point (the passes before it are not
    perturbed), with the route's stock gauge. Returns ``{label: {class_id: row}}`` and the gauge
    entries ``{label: entry}``."""
    local = [dict(p, src=src) for p, _, _, src in items]
    g = _Ctx(mctx.case, None, local)
    g.checked = local
    g.local_states = {lp['label']: st for lp, (_, _, st, _) in zip(local, items)}
    g.product_id, g.sc, g.doubled, g.loops = mctx.product_id, mctx.sc, mctx.doubled, {}
    g.doubled_from = getattr(mctx, 'doubled_from', None)
    g.gauge_forces = None
    labels = [p['label'] for p in mctx.checked]
    i = labels.index(local[0]['label'])
    carry0 = None
    if i > 0:
        prev = mctx.gauge_by_label[labels[i - 1]].get('budgets') or {}
        carry0 = {e: (prev.get(e) or {}).get('exit') for e in GAUGE_ESTIMATES}
    stock = mctx.checked[0]['src']['entry_thickness_m']
    gauge = gauge_block(g, mctx.sc, stock=stock, carry0=carry0)
    gauge['classes'] = None
    by_label = {e['label']: e for e in gauge['passes']}
    out = {}
    for lp, (p, sub, state, _) in zip(local, items):
        sp = dict(lp, is_case_pass=True, row_index=0)
        pc = _Ctx(sub, state, [sp])
        pc.checked, pc.last_label = mctx.checked, mctx.last_label
        pc.product_id, pc.sc, pc.doubled = mctx.product_id, mctx.sc, mctx.doubled
        pc.doubled_from = getattr(mctx, 'doubled_from', None)
        pc.per_pass, pc.case_scope = 'all', 'this_pass'
        pc.states = {sp['label']: {'label': sp['label'], 'status': 'CASE_PASS'}}
        pc.model_ranges = {sp['label']: model_range(pc, sp)}
        pc.gauge, pc.gauge_by_label = gauge, by_label
        pc.gauge_forces = (lambda st=state: st.get('setup_gauge_forces'))
        pc.loops, pc.flat_passes, pc.flat_classes = {}, [], None
        # SPEC30 package 6: the re-solved states carry the same waits as the table
        pc.temperature_offset_k = getattr(mctx, 'temperature_offset_k', {})
        out[sp['label']] = {r['id']: _pass_row(pc, r, sp, mctx.doubled)
                            for r in mctx.per_pass_reg}
    for e in gauge['passes']:
        e.pop('_src', None)
    return out, by_label


CASE_ONLY_BASIS_START = 'The pass under study carries the roll stack'
SUB_BASIS = (
    'Every checked pass carries its own roll stack, shape, trough and coil values: each pass '
    'other than the pass under study is computed as the pass under study of its own case on '
    'the lean set-up path (its own gauges, flow stress, friction, tensions and speed; the '
    'case\'s strip width, roll radius, roll stack, spray header, oil, coil sizes and mill). A '
    'pass whose own computation did not finish reads not assessable; no row takes a number of '
    'another pass. The coil sizes entered for the case serve every pass [D, SPEC24: analyst '
    'choice, open point O13].')
SUB_LIMITATION = ('Every pass is computed with the case\'s mill, roll stack and cambers, spray '
                  'header and coil sizes; a pass rolled with another roll set, header setting or '
                  'coil is not described.')


def _basis(engine):
    out = list(BASIS)
    if engine['computed_labels'] or engine['failed_labels']:
        out[[i for i, b in enumerate(out) if b.startswith(CASE_ONLY_BASIS_START)][0]] = SUB_BASIS
    return out


def _engine_block(ctx, case):
    """``per_pass_engine``: per checked pass where its case-pass-only values come from, what
    each sub-state takes from where, and the values read (private keys removed)."""
    passes = []
    for p in ctx.checked:
        e = ctx.states[p['label']]
        passes.append({k: v for k, v in e.items() if not k.startswith('_')})
    waits = ctx.sc.get('between_passes') is not None
    return {'per_pass': ctx.per_pass, 'path': SUB_PATH,
            'passes': passes,
            'computed_labels': [e['label'] for e in passes if e['status'] == 'COMPUTED'],
            'failed_labels': [e['label'] for e in passes if e['status'] == 'FAILED'],
            'from_the_pass': list(SUB_STATE_FROM_THE_PASS),
            'from_the_case': list(SUB_STATE_FROM_THE_CASE) + (
                [SUB_STATE_ENTRY_WITH_WAITS] if waits else []),
            'not_carried_to_other_passes': _not_carried(case),
            'sentence': SUB_STATE_SENTENCE + (' ' + SUB_STATE_WAITS_SENTENCE if waits else '')}


def all_sentences(sec):
    """Every plain sentence of a section (for the wording tests)."""
    if not isinstance(sec, dict) or sec.get('not_supplied'):
        return []
    out = list(sec.get('sentences') or [])
    for p in sec.get('passes') or []:
        out += p['model_range']['reasons']
        out += [r['sentence'] for r in p['rows']]
        out.append(p['weakest']['sentence'])
        fs = p.get('friction_source') or {}
        out += [fs[k] for k in ('words', 'held_words') if fs.get(k)]
    out += [r['sentence'] for r in sec.get('route_rows') or []]
    out += [x['sentence'] for x in sec.get('closest_to_computed_limits') or []]
    return out


def gauge_words(sec):
    """The plain words of the gauge budget block (disturbances and contributions), which the
    report shows from package 9 on."""
    gt = (sec or {}).get('gauge_tolerance') or {}
    return ([d['sentence'] for d in gt.get('disturbances') or []]
            + [t['words'] for e in gt.get('passes') or []
               for b in (e.get('budgets') or {}).values() if b for t in b['terms']])
