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

Errors (L6): ``section`` is called inside its own guard in ``diagnose`` (an error makes the
section ``FAILED`` and the rest of the result stands); an error inside one row makes that row
``NOT_ASSESSABLE`` with the error as its reason."""
import copy
import json
import math
import multiprocessing
import os
import re
from concurrent.futures import ProcessPoolExecutor

from . import band_process as bproc
from . import band_products as bpr
from . import band_signatures as bsig
from . import band_width as bw
from . import recipe_rules
from . import reject_register as rr
from . import strip_shape as ss

STATUS = 'SET_UP_CHECK_SCREENING_NOT_A_VERDICT'
SECTION = 'setup_check'
KEYS = ('product', 'route_labels', 'targets', 'disturbances', 'per_pass', 'per_pass_workers',
        'sensitivity', 'provenance')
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
                   'OUTSIDE_FOR_EVERY_ESTIMATE', 'DEPENDS_ON_THE_ESTIMATE')
OUTSIDE_STATUSES = ('OUTSIDE_LIMIT', 'OUTSIDE_FOR_EVERY_ESTIMATE')
NO_CRITICAL_SPEED = 'NO_CRITICAL_SPEED_IN_SCAN'
SPEED_SCAN_M_S = (0.05, 60.0)     # the chatter scan of band_diagnosis (SPEED_SCAN_M_S)

CHECKED_FLAG = 'SET_UP_CHECKED'
OUTSIDE_FLAG = 'SET_UP_OUTSIDE_A_LIMIT'
DEPENDS_FLAG = 'SET_UP_DEPENDS_ON_UNKNOWN_ESTIMATE'
DOUBTFUL_FLAG = 'PASS_OUTSIDE_MODEL_RANGE_DOUBTFUL'
SCOPE_FLAG = 'PRODUCT_USUALLY_ROLLED_OUTSIDE_THE_TOOL_RANGE'
DOUBLED_FLAG = 'LAST_PASS_DOUBLED_NOT_CHECKED'
TOP_FLAGS = (CHECKED_FLAG, OUTSIDE_FLAG, DEPENDS_FLAG, DOUBTFUL_FLAG, SCOPE_FLAG, DOUBLED_FLAG)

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
    'published (a standard, a catalogue limit, a published screen band), computed (a result of '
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
    'Herringbone: the pass reduction against the published 0.40 / 0.45 bands, which are for hard '
    'Al-Mg alloys; skidding: the forward slip against the 0.005 analyst threshold of the screen.',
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
    'Thickness and flatness against the product tolerance are not compared in this version.',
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
    for key in ('targets', 'disturbances', 'sensitivity'):
        v = section.get(key)
        allowed = ('provenance',) if key == 'targets' else ()
        if v is not None and (not isinstance(v, dict) or set(v) - set(allowed)):
            raise ValueError(f'setup_check.{key} must be null or an empty object'
                             + (' (or one with a provenance only)' if allowed else '')
                             + ': its keys come with a later version of the set-up check')
        if key == 'targets' and isinstance(v, dict) and 'provenance' in v:
            _text('targets.provenance', v['provenance'])
        out[key] = None if v is None else dict(v)
    out['per_pass'] = _per_pass(section.get('per_pass', 'all'), out['route_labels'],
                                case.get('schedule') or [])
    w = section.get('per_pass_workers')
    if w is not None and (isinstance(w, bool) or not isinstance(w, int)
                          or not 1 <= w <= MAX_WORKERS):
        raise ValueError(f'setup_check.per_pass_workers must be null or a whole number from 1 '
                         f'to {MAX_WORKERS} (the processes that compute the passes)')
    out['per_pass_workers'] = w
    return out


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
    """Three significant digits, never an exponent (L11)."""
    s = f'{x:.3g}'
    if 'e' in s:
        s = f'{x:.0f}' if abs(x) >= 1 else f'{x:.6f}'.rstrip('0')
    return s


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


def _fill_mill(ctx, row, p):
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


def _fill_herringbone(ctx, row, p):
    r = _reduction(p)
    lim = bsig.HERRINGBONE_ELEVATED_REDUCTION
    row.update(judge([{'name': 'reduction', 'value': r, 'limit': lim}], 'maximum'))
    risk = ('HIGH' if r >= bsig.HERRINGBONE_HIGH_REDUCTION else 'ELEVATED' if r >= lim
            else 'LOW')
    row.update(value=r, value_unit='fraction', limit=lim, limit_kind='maximum',
               limit_unit='fraction', risk_level=risk,
               limit_source=_source('the published onset band of 0.40 to 0.45 reduction', (),
                                    'CIT', 'Szucs et al. 2020 and Alcoa citing Schey; the '
                                           'bands are for hard Al-Mg alloys'))
    return row


def _fill_skidding(ctx, row, p):
    if p['row_index'] == 0 or p['is_case_pass']:
        f = _get(ctx.result, 'screens', 'forward_slip', 'forward_slip_fraction')
    else:
        sw = _by_label(_get(ctx.result, 'schedule_sweep', 'rows'), p) or {}
        if 'rejected' in sw:
            return _not_assessable(row, 'the roll-gap model gave no result for this pass, so '
                                        'there is no forward slip', sw['rejected'])
        f = sw.get('forward_slip_fraction')
    if f is None:
        return _not_assessable(row, 'no forward slip was computed for this pass')
    lim = bsig.MARGINAL_FORWARD_SLIP
    row.update(judge([{'name': 'forward slip', 'value': f, 'limit': lim}], 'minimum'))
    row.update(value=f, value_unit='fraction', limit=lim, limit_kind='minimum',
               limit_unit='fraction',
               limit_source=_source('the forward-slip threshold of the screen', (), 'D',
                                    'an analyst threshold, not verified; at zero forward slip '
                                    'the roll skids (kinematic limit)'))
    return row


# ---- temperatures
def _fill_softening(ctx, row, p):
    tc = ctx.result.get('thermal_check')
    if not _usable(tc):
        return _not_assessable(row, 'the process temperature check did not run')
    t = _by_label(tc.get('strip_exit_temperatures'), p)
    if t is None or t.get('value') is None:
        return _not_assessable(row, 'no strip exit temperature was computed for this pass',
                               (t or {}).get('note') or '')
    v = t['value'] + 273.15
    if tc.get('product_id') not in (None, ctx.product_id) and t.get('published_high') is not None:
        row.update(value=v, value_unit='K')
        return _not_assessable(row, _OTHER_PRODUCT)
    row.update(value=v, value_unit='K', quantity='strip exit temperature',
               engine_note='the strip exit temperature of the pass is an indicator of the coil '
                           'temperature, not the coil temperature')
    if t.get('published_high') is None:
        row.update(status='NO_PUBLISHED_LIMIT')
    else:
        lim = t['published_high'] + 273.15
        row.update(judge([{'name': 'strip exit temperature', 'value': v, 'limit': lim,
                           'published_temperature_max': True}], 'maximum'))
        row.update(limit=lim, limit_kind='maximum', limit_unit='K',
                   limit_source=_source(t.get('basis') or 'published coil limit',
                                        t.get('sources') or (), t.get('read_status') or '',
                                        t.get('note') or ''))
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


def _fill_fire(ctx, row, p):
    tc = ctx.result.get('thermal_check')
    fl = (tc or {}).get('fire_limits') if isinstance(tc, dict) else None
    if not isinstance(fl, dict) or fl.get('not_supplied'):
        t = _by_label((tc or {}).get('strip_exit_temperatures') if isinstance(tc, dict)
                      else None, p)
        if t is not None and t.get('value') is not None:
            row.update(value=t['value'] + 273.15, value_unit='K')
        row.update(status='LIMIT_NOT_ENTERED', _why='no oil flash point entered')
        row['limit_source'] = _source('the oil flash point entered', (), 'entered', '')
        return row
    fr = next((x for x in fl.get('rows') or [] if x.get('item') == 'strip_exit_temperature'
               and _by_label([x], p) is not None), None)
    if fr is None:
        return _not_assessable(row, 'no strip exit temperature was compared for this pass')
    m, f, fs, _ = margin_of(fr['value_k'], fr['limit_k'], 'maximum')
    row.update(value=fr['value_k'], value_unit='K', limit=fr['limit_k'], limit_kind='maximum',
               limit_unit='K', margin=m, margin_fraction=f, margin_fraction_status=fs,
               status='WITHIN_LIMIT' if fr['verdict'] == 'BELOW_LIMIT' else 'OUTSIDE_LIMIT',
               limit_source=_source('the oil flash point entered', (), 'entered',
                                    'a value at the flash point counts as reached'))
    return row


# ---- model range
def model_range(ctx, p):
    """INSIDE_MODEL_RANGE or OUTSIDE_MODEL_RANGE_RESULT_DOUBTFUL with plain reasons and the
    engine's own text."""
    reasons, engine = [], []
    if p['row_index'] == 0:
        if ctx.result.get('bite') is None:
            reasons.append('the roll-gap model gave no result for this pass')
            engine.append(ctx.result.get('bite_fallback_reason') or ctx.result.get(
                'bite_error') or '')
        mark = _get(ctx.result, 'case_bite_credibility', 'mark')
    else:
        sw = _by_label(_get(ctx.result, 'schedule_sweep', 'rows'), p)
        if sw is None or 'rejected' in sw:
            reasons.append('the roll-gap model gave no result for this pass')
            engine.append((sw or {}).get('rejected') or 'no row in the per-pass scan')
        ebd = _by_label(_get(ctx.result, 'foil_regime', 'extended_bite_domain', 'passes'), p)
        mark = (ebd or {}).get('bite_credibility') or (sw or {}).get('bite_credibility')
    if mark == 'FORCE_OUTSIDE_REPORTED_RANGE':
        reasons.append('the foil-model roll force lies outside the 0.9 to 2.3 kN/mm reported '
                       'for battery-foil passes')
    return {'status': MODEL_RANGE[1] if reasons else MODEL_RANGE[0], 'reasons': reasons,
            'engine_reasons': [e for e in engine if e],
            'bite_credibility': mark}


def _fill_model_domain(ctx, row, p):
    mr = ctx.model_ranges[p['label']]
    if mr['status'] == MODEL_RANGE[0]:
        row.update(status='WITHIN_LIMIT', _why='the roll-gap model gave a result inside its '
                   'range' + (' (its force lies inside the range reported for battery-foil '
                              'passes; the foil model is not validated there)'
                              if mr['bite_credibility'] else ''))
    elif 'the roll-gap model gave no result for this pass' in mr['reasons']:
        _not_assessable(row, 'the roll-gap model gave no result for this pass',
                        '; '.join(mr['engine_reasons']))
    else:
        row.update(status='OUTSIDE_LIMIT', _why='; '.join(mr['reasons']))
    row['limit_source'] = _source('the range of the roll-gap models', (), 'V',
                                  '0.9 to 2.3 kN/mm reported for battery-foil passes [V S3, '
                                  'S4] for foil-model bites below 20 µm')
    return row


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
_LEVELS_OF = 'the two tension-feedback levels of the roll model (pointwise and kernel)'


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
        return _not_assessable(row, 'the roll stack gave no profile for this pass')
    row.update(value=min(e['value'] for e in est), value_unit='m', status='NO_PUBLISHED_LIMIT',
               estimates=est if len(est) > 1 else None, estimates_of=_LEVELS_OF,
               value_range=[min(e['value'] for e in est), max(e['value'] for e in est)],
               edge_drop_m={k: _get(v, 'base', 'edge_drop_m') for k, v in lv.items()})
    return row


def _bending_range(ctx):
    rng = (ctx.case.get('mill_limits') or {}).get('bending_force_range_n_per_chock')
    return list(rng) if rng is not None else None


def _fill_bending(ctx, row, p):
    rs, lv = _levels(ctx)
    if lv is None:
        return _no_stack(row, ctx)
    est = []
    for k, v in lv.items():
        b = v.get('bending_for_flat_low_order') or {}
        if b.get('status') == 'FOUND':
            est.append({'name': _LEVEL_NAMES[k], 'value': b['bending_n_per_chock']})
    if not est:
        return _not_assessable(row, 'the bending that gives a flat strip was not found')
    rng = _bending_range(ctx)
    row.update(value=min(e['value'] for e in est), value_unit='N per chock',
               value_range=[min(e['value'] for e in est), max(e['value'] for e in est)],
               estimates_of=_LEVELS_OF, quantity='bending for a flat strip (order 2)')
    if rng is None:
        row.update(status='LIMIT_NOT_ENTERED', estimates=est if len(est) > 1 else None,
                   _why='no bending range entered in the mill data sheet')
        return row
    row.update(judge([dict(e, limit=rng) for e in est], 'window'))
    row.update(limit=rng, limit_kind='window', limit_unit='N per chock',
               limit_source=_source('the bending range entered (mill data sheet)', (),
                                    'entered', ''))
    return row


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
        return _not_assessable(row, 'the roll stack gave no roll-contact state for this pass')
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
        return _not_assessable(row, 'no edge tension was computed')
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


def _fill_off_gauge(ctx, row, p):
    h1 = p['src']['exit_thickness_m']
    est = []
    sh = _get(ctx.result, 'gauge_control', 'speed_change_gauge_shift')
    if isinstance(sh, dict) and sh.get('exit_thickness_change_m') is not None and h1 > 0:
        est.append({'name': ('thickness gauge control at the stand, speed change from '
                             f'{q(sh.get("from_exit_speed_m_s"), "m/s")} to '
                             f'{q(sh.get("to_exit_speed_m_s"), "m/s")}'),
                    'value': sh['exit_thickness_change_m'] / h1})
    sp = _get(ctx.result, 'foil_gauge_control', 'speed')
    if isinstance(sp, dict) and sp.get('percent_per_m_s') is not None:
        est.append({'name': 'foil gauge control by speed and tension, per 1 m/s of speed',
                    'value': sp['percent_per_m_s'] / 100.0})
    if not est:
        return _not_assessable(row, 'no gauge change at a speed change was computed')
    row.update(value=est[0]['value'], value_unit='fraction', estimates=est,
               status='COMPARISON_NOT_IN_THIS_VERSION',
               estimates_of='the stand\'s gauge control and the foil gauge control by speed '
                            'and tension')
    return row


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


def _fill_waiting(ctx, row, p):
    row.update(status='COMPARISON_NOT_IN_THIS_VERSION')
    return row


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


# ---- route rows
def _fill_pinholes(ctx, row, checked, reg):
    if not checked:
        return _not_assessable(row, 'no pass is checked')
    h = checked[-1]['src']['exit_thickness_m']
    srcs = {s for r in reg['limits'] for s in r['sources']}
    tables = [t for t in bpr.PINHOLE_LIMITS if t['source'] in srcs]
    looked = []
    for t in tables:
        band, rows = recipe_rules.pinhole_lookup(t, h)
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
    return row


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
    v = e['mean_flow_stress_pa']
    row.update(value=v, value_unit='Pa', label=p['label'],
               pass_name=pass_name(p['label'], p['src']),
               quantity='entered mean flow stress of the last checked pass',
               engine_note='a check of the entered value, not a computed strength')
    if e.get('standard_min_pa') is None:
        row.update(status='NO_PUBLISHED_LIMIT')
        return row
    row.update(judge([{'name': 'entered flow stress', 'value': v,
                       'limit': e['standard_min_pa']}], 'minimum'))
    row.update(limit=e['standard_min_pa'], limit_kind='minimum', limit_unit='Pa',
               limit_source=_source(f'the standard minimum tensile strength of the '
                                    f'{e.get("band_label") or ""} band'.replace('  ', ' '),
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
# what the case-pass rows read from a state (pruned: long lists are dropped)
SUB_READ_PATHS = (('bite',), ('width', 'status'), ('width', 'failures'),
                  ('width', 'roll_stack'), ('width', 'thermal_steady'),
                  ('width', 'shape', 'steady'), ('width', 'shape', 'crown'),
                  ('width', 'shape', 'ridges'), ('width', 'troughs'),
                  ('width', 'coil_temperature'), ('foil_gauge_control',),
                  ('gauge_control', 'speed_change_gauge_shift'))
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
    out = {}
    for path in SUB_READ_PATHS:
        src, dst = result, out
        for k in path[:-1]:
            src = src.get(k) if isinstance(src, dict) else None
            dst = dst.setdefault(k, {})
        if isinstance(src, dict) and path[-1] in src:
            dst[path[-1]] = _prune(src[path[-1]])
    return out


def sub_state(sub):
    """One sub-state: ``diagnose(sub, path='setup', lean=True)`` reduced by ``slim``. A state
    that raises is ``FAILED`` with the error (L6); module level so a spawned process can run it."""
    from . import band_diagnosis as bd      # here: band_diagnosis imports this module
    try:
        r = bd.diagnose(sub, path='setup', lean=True)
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
    if workers <= 1 or len(subs) <= 1 or multiprocessing.parent_process() is not None:
        # one worker, one state, or already inside a child process (no pool of pools)
        return [sub_state(x) for x in subs]
    try:
        ctx = multiprocessing.get_context('spawn')
        with ProcessPoolExecutor(max_workers=workers, mp_context=ctx) as ex:
            return list(ex.map(sub_state, subs))
    except Exception:                       # noqa: BLE001 (no pool: the same states here)
        return [sub_state(x) for x in subs]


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


def per_pass_states(case, checked, sc):
    """``{label: entry}`` for every checked pass: the pass under study reads the main result
    (``CASE_PASS``); with ``per_pass`` 'all' or a list, every other selected pass gets its
    sub-state (``COMPUTED`` or ``FAILED``); unselected passes are ``NOT_SELECTED``. Each entry
    keeps the sub-case and the reduced state for the rows (removed before the result is
    returned)."""
    pp = sc['per_pass']
    sel = [p for p in checked if not p['is_case_pass']
           and (pp == 'all' or (isinstance(pp, list) and p['label'] in pp))]
    subs = [sub_case(case, p) for p in sel]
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


# ============================================================================== sentences
_KIND_WORDS = {'maximum': 'at most', 'minimum': 'at least', 'window': 'between',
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


def pass_name(label, src):
    """'F2, 30 → 18 µm': the code of the label (when it has one) and the gauges (µm below
    0.1 mm, else mm, both in one unit)."""
    h0, h1 = src['entry_thickness_m'], src['exit_thickness_m']
    unit, k = ('µm', 1e6) if max(h0, h1) < 1e-4 else ('mm', 1e3)
    g = f'{_g(h0 * k)} → {_g(h1 * k)} {unit}'
    code = (label or '').split(' ')[0]
    if label == CASE_PASS_LABEL:
        return f'the pass under study, {g}'
    return f'{code}, {g}' if _PASS_CODE.match(code) else g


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
    pn = row.get('pass_name') or ''
    on = f' on {pn}' if pn else ''
    why = row.get('_why') or ''
    val = q(row['value'], row['value_unit']) if row['value'] is not None else None
    note = f' {row["engine_note"][0].upper()}{row["engine_note"][1:]}.' \
        if row.get('engine_note') else ''
    if st in ('WITHIN_LIMIT', 'OUTSIDE_LIMIT') and row['margin'] is not None:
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
            s = (f'{name}: limit at {gauge} {_limit_words(row)}, published: '
                 f'{_plain_std(row["limit_source"]["standard"])}. The tool does not predict '
                 'pinholes.')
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
    elif st == 'COMPARISON_NOT_IN_THIS_VERSION':
        s = (f'{name}{on}: '
             + (f'{_estimate_words(row)}; ' if row.get('estimates') else
                f'{val}; ' if val is not None else '')
             + 'the comparison with the product tolerance is not in this version.')
    elif st == 'LIMIT_IN_ANOTHER_UNIT_NOT_COMPARED':
        s = (f'{name}{on}: the limit is given in another unit than the tool computes, so the '
             'two are not compared.')
    else:
        raise ValueError(f'row status {st!r} has no sentence')
    s += note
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
    if row['status'] == 'NOT_ASSESSABLE' and not row['reason']:
        row['reason'] = why
    return row


def _pass_row(ctx, reg, p, doubled):
    row = _blank(reg, 'this_pass', p['label'])
    row['pass_name'] = pass_name(p['label'], p['src'])
    cid = reg['id']
    t = reg['treatment']
    try:
        if t in ('NEW_GAUGE', 'NEW_FLAT_I', 'FLAT_OTHER'):
            row['scope'] = 'this_pass'
            _fill_waiting(ctx, row, p)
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
    except bproc.SECTION_ERRORS as exc:
        _not_assessable(row, 'the row could not be formed', bproc.failed(cid, exc)['error'])
    if ctx.model_ranges[p['label']]['status'] == MODEL_RANGE[1]:
        row['doubtful'] = True
    if doubled == 'not_known' and p is ctx.checked[-1]:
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
    sub.model_ranges = ctx.model_ranges
    sub.not_carried = {x['input']: x['what'] for x in _not_carried(ctx.case)}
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
    order = {c: i for i, c in enumerate(rr.CLASS_IDS)}
    cand = [(r['margin_fraction'], order[r['class_id']], i, r) for i, r in enumerate(rows)
            if r['status'] in MARGIN_STATUSES and r['margin_fraction'] is not None
            and r['limit_origin'] in origins]
    return [x[3] for x in sorted(cand, key=lambda x: x[:3])]


def _short(r):
    """'<what> on <pass>: <value>; limit <limit>, <origin>. <room>' (the row's own pattern)."""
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
            'sentence': ('Closest to an entered or published limit: ' + _short(r)
                         + ' It is named to read first, not a verdict on the pass.')}


def _closest_computed(rows, n=3):
    """The rows closest to a limit the tool computes itself (or a threshold it sets), never the
    headline: the n smallest margin fractions."""
    return [{'label': r['label'], 'class_id': r['class_id'],
             'margin_fraction': r['margin_fraction'], 'sentence': _short(r)}
            for r in _order(rows, ('computed', 'tool_threshold'))[:n]]


def _closest_temperature(rows):
    t = [r for r in rows if r['margin_fraction_status'] == 'TEMPERATURE_MARGIN_IN_KELVIN_ONLY'
         and r['status'] in MARGIN_STATUSES and r['limit_origin'] in HEADLINE_ORIGINS]
    if not t:
        return None
    r = min(t, key=lambda r: r['margin'])
    return {'label': r['label'], 'class_id': r['class_id'], 'margin_k': r['margin'],
            'sentence': ('Closest temperature to its limit, by the room in kelvin: '
                         + _short(r))}


def section(case, result):
    """The ``setup_check`` result section (``case``: the effective case of ``diagnose``)."""
    sc = case.get('setup_check')
    if sc is None:
        return bproc.not_supplied('setup_check is null or absent')
    pid = sc['product'] or case['material'].get('product')
    chosen = 'setup_check.product' if sc['product'] else 'material.product'
    prod = bpr.product(pid)
    reg = rr.register(pid, case)
    doubled, doubled_from = rr.last_pass_doubled(pid, case)
    passes, left, rule = route(case, sc)
    checked = passes[:-1] if doubled == 'yes' else list(passes)
    ctx = _Ctx(case, result, passes)
    ctx.checked = checked
    ctx.product_id = pid
    ctx.model_ranges = {p['label']: model_range(ctx, p) for p in passes}
    ctx.per_pass = sc['per_pass']
    ctx.states = per_pass_states(case, checked, sc)       # SPEC24 package 5
    ctx.case_scope = ('this_pass' if all(e['status'] in ('CASE_PASS', 'COMPUTED', 'FAILED')
                                         for e in ctx.states.values()) else 'case_pass_only')
    scope = _product_scope(prod)
    per_pass_reg = [r for r in reg if placement(r) == 'per_pass']
    route_reg = [r for r in reg if placement(r) == 'route']
    out_passes = []
    for p in checked:
        rows = [_pass_row(ctx, r, p, doubled) for r in per_pass_reg]
        out_passes.append({'label': p['label'], 'row_index': p['row_index'],
                           'is_case_pass': p['is_case_pass'],
                           'model_range': ctx.model_ranges[p['label']],
                           'pass_name': pass_name(p['label'], p['src']),
                           'rows': rows, 'weakest': _weakest(rows)})
    route_rows = [_route_row(ctx, r, doubled) for r in route_reg]
    every = [r for p in out_passes for r in p['rows']] + route_rows
    sentences = []
    flags = [CHECKED_FLAG]
    if scope['status'] != 'SINGLE_STAND_SCREEN':
        sentences.append(scope['sentence'])
        flags.append(SCOPE_FLAG)
    if doubled == 'yes':
        flags.append(DOUBLED_FLAG)
        sentences.append(
            f'The last pass, {pass_name(passes[-1]["label"], passes[-1]["src"])}, is doubled; '
            'the tool does not model the doubled pass, so the route is checked up to the pass '
            'before it' + (f', {pass_name(checked[-1]["label"], checked[-1]["src"])}.'
                           if checked else '; no pass is left to check.'))
    if any(r['status'] in OUTSIDE_STATUSES for r in every):
        flags.append(OUTSIDE_FLAG)
    if any(r['status'] == 'DEPENDS_ON_THE_ESTIMATE' for r in every):
        flags.append(DEPENDS_FLAG)
    if any(p['model_range']['status'] == MODEL_RANGE[1] for p in out_passes):
        flags.append(DOUBTFUL_FLAG)
    weakest = _weakest(every)
    sentences.append(weakest['sentence'])
    temperature = _closest_temperature(every)
    if temperature:
        sentences.append(temperature['sentence'])
    computed = _closest_computed(every)
    sentences.append(NOT_A_VERDICT)
    engine = _engine_block(ctx, case)
    if engine['computed_labels'] or engine['failed_labels']:
        sentences.append(SUB_STATE_SENTENCE)
    case_label = next((p['label'] for p in passes if p['is_case_pass']), None)
    rt = {'labels': [p['label'] for p in passes], 'left_out': left,
          'case_pass_label': case_label,
          'case_pass_status': 'CASE_PASS_IN_ROUTE' if case_label else 'CASE_PASS_NOT_IN_ROUTE',
          'last_pass_doubled': doubled, 'last_pass_doubled_from': doubled_from,
          'checked_labels': [p['label'] for p in checked], 'rule': rule}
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
           'per_pass_engine': engine}
    json.dumps(out, allow_nan=False)
    return out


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
    return {'per_pass': ctx.per_pass, 'path': SUB_PATH,
            'passes': passes,
            'computed_labels': [e['label'] for e in passes if e['status'] == 'COMPUTED'],
            'failed_labels': [e['label'] for e in passes if e['status'] == 'FAILED'],
            'from_the_pass': list(SUB_STATE_FROM_THE_PASS),
            'from_the_case': list(SUB_STATE_FROM_THE_CASE),
            'not_carried_to_other_passes': _not_carried(case),
            'sentence': SUB_STATE_SENTENCE}


def all_sentences(sec):
    """Every plain sentence of a section (for the wording tests)."""
    if not isinstance(sec, dict) or sec.get('not_supplied'):
        return []
    out = list(sec.get('sentences') or [])
    for p in sec.get('passes') or []:
        out += p['model_range']['reasons']
        out += [r['sentence'] for r in p['rows']]
        out.append(p['weakest']['sentence'])
    out += [r['sentence'] for r in sec.get('route_rows') or []]
    out += [x['sentence'] for x in sec.get('closest_to_computed_limits') or []]
    return out
