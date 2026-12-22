"""Set-up check, Part B (SPEC24 package 7): how each setting moves each margin, and how far a
setting can go before the first margin is used up.

For a chosen checked pass (``setup_check.sensitivity.passes``: the last checked pass by
default, open point O9) and a fixed list of settings (``SETTINGS``, open point O10: tilt left
out), every sensitivity comes from re-solved states, never from scaling one result: the pass is
the pass under study of its own sub-case (as in package 5) on the lean set-up path, and each
setting is moved by two step sizes in both directions (four states). The table rows of the pass
are formed from each state by the fillers of the table (``setup_check.rows_from_states``), and
the change of every margin of the pass, for every estimate the row carries, is a central
difference of two states. With ``reduction`` the next checked pass is re-solved too, from the
moved intermediate gauge, and its margins are differenced as well.

Cells (``cells[]``, one per pass, setting, class, quantity and estimate):

- ``NO_LINK_IN_MODEL``: the register's table of links (``reject_register.LINKS``) says the
  engine has no path from the setting to the class, and the re-solved values are exactly
  equal (L13: the same arithmetic). "the model has no link here". A declared zero whose values
  differ is not a structural zero: the cell is computed as any other and says so
  (``link_declared_absent_but_changed``, block flag ``LINK_TABLE_CONTRADICTED``).
- ``NO_EFFECT_AT_THIS_POINT``: linked, and the change over each step is at most the measured
  accuracy of that class (L13, ``ACCURACY_FACTOR`` times the largest difference between the
  base state and the base state re-solved with the roll-stack, roll-gap and search tolerances
  tightened tenfold). "no effect at this point (below what the model resolves)", the words of
  package 6; no number (L17).
- ``LINEAR`` / ``NONLINEAR``: the two step sizes agree within ``LINEARITY_TOLERANCE`` of the
  larger slope plus the measured accuracy carried through each difference; a nonlinear cell
  gives both slopes, never their mean.
- ``STATUS_CHANGED_IN_STEP``: between the states of a difference the roll-gap model changes,
  the work rolls start or stop touching outside the strip (a class read from the roll stack or
  the gauge budget), a different check becomes active, the nearer end of a window changes, the
  estimates of the row change, or the row loses its margin. Reported as such, not as a slope.
  A margin that only crosses its limit inside the step keeps its slope (``crosses_limit_in_step``).
- ``FAILED``: a state of the difference did not finish (its reason); never zero, never a stop
  of the run (L6).
- ``NOT_ASSESSABLE``: the row is not assessable at the operating point (its reason, A6 rule
  (c)), or the pass re-solved on its own does not give the table's row.

A margin is in the row's own unit; a cell is a slope in that unit per unit of the setting (SI),
never an elasticity, so no base value is divided by (L1) and a temperature, whose zero is
arbitrary, gets kelvin per unit of the setting (A6 rule (e)).

"What moves it" (``moves[]``): for each margin at risk of the pass the three settings with the
largest change per setting step, with the direction; settings without a link are listed apart.

Windows (``windows[]``), one setting at a time with the others held, in the setting's own unit,
for each direction: the linear estimate of the change at which the first margin against an
entered or published limit (A6 rule (b)) is used up, over every estimate of every such row (the
window is the smallest; it names the row and the estimate that set it), then ONE re-solved state
at that change (open point O11). Margins against limits the tool computes itself are listed
beside. A window is bounded by the setting's entered range (the bending range and the work-roll
diameter range of the mill data sheet), else by a stated search range.

Friction ends (SPEC24 package 8): the settings that act through the oil film (exit speed, oil
inlet temperature, roll roughness) run at each end of ``friction_ends``: the case as it is (the
states above, ``cells[].end`` the case's own end) and, from the pass's own base state
(``law_context``), friction set in every moved state by the chatter scan's offset law
(``band_process.offset_friction_law``) with the strip heat share by the same offset form
(``diagnose(heat_share_anchor=...)``). Cells, windows and the line per setting carry the end;
the speed term of the gauge budget (``speed_terms``) is the roll-force cell against the exit
speed at each end. The ends are model assumptions, never bounds of a mill (A2). With a law
entered under ``tribology.speed_law`` (SPEC25 package 1) the exit speed has one more named end,
``entered_law`` ("friction from the law you entered"), the user's own statement, not checked;
where it gives no friction or one the roll gap refuses no state is run and the cell says so."""
import copy
import json
import math
import multiprocessing
import os
import re
import sys
import warnings
from collections import namedtuple
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager

from . import band_process as bproc
from . import band_roll_stack as brs
from . import reject_register as rr
from . import run_stage
from . import setup_check as sc

STATUS = 'SENSITIVITY_SCREENING_LINEAR_ABOUT_THE_SET_UP'
KEYS = ('passes', 'settings', 'workers')
PASS_CHOICES = ('last_checked', 'all')
MAX_WORKERS = sc.MAX_WORKERS
DEFAULT_WORKERS = sc.DEFAULT_WORKERS

Setting = namedtuple('Setting', 'name kind steps paths unit words needs film')
# [D, SPEC24: analyst choice, the research's steps] name, kind ('rel': a share of the setting;
# 'abs': added in its SI unit; 'camber': an added parabolic work-roll camber on radius), the two
# step sizes, the case paths moved together (relative ones each by its own value), the unit of
# the setting, its plain name, the input it needs, and whether it acts through the oil film
SETTINGS = (
    Setting('exit_speed', 'rel', (0.02, 0.05), ('pass.exit_speed_m_s',), 'm/s',
            'the exit speed', 'the exit speed of the pass', True),
    Setting('entry_tension', 'rel', (0.02, 0.05), ('pass.entry_tension_pa',), 'Pa',
            'the entry tension', 'the entry tension of the pass', False),
    Setting('exit_tension', 'rel', (0.02, 0.05), ('pass.exit_tension_pa',), 'Pa',
            'the exit tension', 'the exit tension of the pass', False),
    Setting('reduction', 'rel', (0.02, 0.05), ('pass.exit_thickness_m',), 'm',
            'the exit gauge of the pass', 'the exit gauge of the pass', False),
    Setting('oil_inlet_temperature', 'abs', (2.0, 5.0), ('tribology.inlet_temperature_k',),
            'K', 'the oil inlet temperature', 'the oil inputs (tribology)', True),
    Setting('bending', 'abs', (10e3, 25e3), ('width_model.roll_stack.bending_n_per_chock',),
            'N per chock', 'the work-roll bending', 'the roll stack (width_model.roll_stack)',
            False),
    Setting('work_roll_camber', 'camber', (2e-6, 5e-6),
            ('width_model.roll_stack.work_roll_ground_camber',), 'm',
            'an added parabolic work-roll camber (on radius)',
            'the roll stack (width_model.roll_stack)', False),
    Setting('spray_level', 'rel', (0.02, 0.05), ('width_model.spray_header.spray_mean_htc_w_m2k',),
            'W/m2K', 'the spray level (as its heat-transfer coefficient, which the header\'s '
            'flow exponent links to the flow)',
            'the spray header (width_model.spray_header)', False),
    Setting('coolant_temperature', 'abs', (2.0, 5.0), ('width_model.coolant_temperature_k',),
            'K', 'the coolant temperature', 'the roll thermal inputs (width_model)', False),
    Setting('work_roll_radius', 'rel', (0.02, 0.035), ('pass.work_roll_radius_m',), 'm',
            'the work-roll radius (regrind)', 'the work-roll radius', False),
    Setting('roll_roughness', 'rel', (0.02, 0.05),
            ('tribology.surface_finish.roll_roughness_rq_m', 'lubrication.roll_roughness_rq_m'),
            'm', 'the work-roll roughness', 'the roll roughness (tribology or lubrication)', True),
    Setting('coil_start_temperature', 'abs', (2.0, 5.0), ('tribology.strip_entry_temperature_k',),
            'K', 'the strip temperature at the entry coil', 'the oil inputs (tribology)', False),
)
SETTING_NAMES = tuple(s.name for s in SETTINGS)
_BY_NAME = {s.name: s for s in SETTINGS}

LINEARITY_TOLERANCE = 0.15  # [D, SPEC24: analyst choice] the research's "nl" mark, 15 %
AT_RISK_FRACTION = 0.10     # [D, SPEC24: analyst choice] the app's amber threshold
AT_RISK_SMALLEST = 5        # the brief's five smallest margin fractions of the pass
WINDOW_CHECK_FRACTION = 0.02  # [D, SPEC24: analyst choice] a check within 2 % of the limit
SEARCH_RANGE_FRACTION = 0.5   # [D, SPEC24: analyst choice] +-50 % of a setting without a range
SEARCH_RANGE_K = 20.0         # [D, SPEC24: analyst choice] +-20 K of a temperature setting
SEARCH_FLOOR_K = 273.15       # a temperature setting is not searched below 0 degC (unit only)
ACCURACY_FACTOR = 10.0      # L13: ten times the largest difference of the tightened state
TIGHTEN_FACTOR = 10.0       # L13: the solver tolerances tightened tenfold
# [D, SPEC24 package 8 review: analyst choice] a declared missing link holds within four
# floating-point spacings at the row's scale; measured: 1 spacing (strip exit temperature against
# the exit speed with friction held, the coarse F1 fixture with computed friction), 0 elsewhere
LINK_ROUNDING_SPACINGS = 4.0  # [D, SPEC24 package 8 review: analyst choice] (see above)
TOP_SETTINGS = 3            # the brief's three settings that move a margin most

CELL_STATUSES = ('NO_LINK_IN_MODEL', 'NO_EFFECT_AT_THIS_POINT', 'LINEAR', 'NONLINEAR',
                 'STATUS_CHANGED_IN_STEP', 'FAILED', 'NOT_ASSESSABLE',
                 # SPEC25 package 1, the entered law's end only: no state is run where the law
                 # gives no friction (below its range) or one the roll gap refuses (L10)
                 'OUTSIDE_LAW_RANGE', 'BITE_REFUSED')
LAW_CELL_STATUSES = ('OUTSIDE_LAW_RANGE', 'BITE_REFUSED')
SETTING_STATUSES = ('COMPUTED', 'NOT_AVAILABLE')
WINDOW_STATUSES = ('CONFIRMED', 'LINEAR_ESTIMATE_ONLY', 'NO_MARGIN_USED_UP_IN_RANGE',
                   'USED_UP_AMOUNT_NOT_KNOWN', 'CHECK_STATE_LOST_A_ROW', 'NO_LINK_IN_MODEL',
                   'NOT_ESTABLISHED', 'ALREADY_OUTSIDE')
PASS_STATUSES = ('COMPUTED', 'NOT_CHECKED', 'BASE_FAILED')
STATE_FAILED_FLAG = 'SENSITIVITY_STATE_FAILED'
LINK_FLAG = 'LINK_TABLE_CONTRADICTED'
WORDS = {
    'NO_LINK_IN_MODEL': 'the model has no link here',
    'NO_EFFECT_AT_THIS_POINT': sc.NO_EFFECT,
}
FRICTION_HELD = 'with friction held'
FRICTION_LAW = 'with friction from the tool\'s unfitted placeholder law'
FRICTION_LOAD_SHARING = 'with friction from the load-sharing law'
FRICTION_ENTERED = 'with friction from the law you entered'     # SPEC25 package 1

# SPEC24 package 8: the settings that act through the oil film (P4R 3.5) run at each friction
# end that applies: the case as it is (the first end, package 7's states) and the others, each
# perturbed state's friction set by the offset law of the chatter scan
# (band_process.offset_friction_law) and the strip heat share by the same offset form on the
# computed share. The ends are model assumptions, never bounds of what a mill does (A2).
ENDS = rr.FRICTION_ENDS
END_FRICTION = {'friction_held': FRICTION_HELD, 'placeholder_law': FRICTION_LAW,
                'load_sharing_law': FRICTION_LOAD_SHARING, 'entered_law': FRICTION_ENTERED}
END_WORDS = {'friction_held': 'friction held',
             'placeholder_law': 'friction from the tool\'s unfitted placeholder law',
             'load_sharing_law': 'friction from the load-sharing law',
             'entered_law': 'friction from the law you entered'}
# SPEC25 package 1: a law entered under ``tribology.speed_law`` is one more named end, of the
# exit speed only (the law has no oil temperature or roughness in it); its friction in a moved
# state is ``bite_tribology.speed_law_friction`` anchored at the friction the pass's base state
# used at its exit speed. It is the user's statement about the mill, not checked by the tool.
ENTERED_END = 'entered_law'
ENTERED_SETTINGS = ('exit_speed',)
BITE_FRICTION_MAX = 0.3      # the roll-gap models' friction limit (chatter.BitePass, L-BITE-11)
ENTERED_BASIS = (
    'The law you entered (tribology.speed_law) is one more friction end of the exit speed: in '
    'every moved state the friction is the law\'s, anchored at the friction the pass\'s base '
    'state used at its exit speed, mu(u) = mu_op + A [exp(-u/u0) - exp(-u_op/u0)] or mu_op '
    '(u/u_op)^(-n) [derived in SPEC25], with u the strip exit speed; the strip\'s share of the '
    'bite heat follows the computed share by the same offset form as at the other law ends. '
    'Below the speed the law is valid from, or where it gives a friction the roll gap refuses '
    '(not above 0.3 and above zero), no state is run and the cell says so; nothing is clamped '
    'and no other end\'s number stands in. The oil inlet temperature and the roughness do not '
    'enter the law, so they are not run at this end.')
ENTERED_LIMITATION = (
    'The law you entered is your statement about the mill, shown with its provenance; the tool '
    'does not check it, and a mill can lie outside every end, this one included.')
HEATERS_FLAG = 'HEATERS_NOT_IN_HEAT_SHARE'
HEATERS_WORDS = 'the edge heaters\' heat is not in this estimate'
LAW_FAILED_FLAG = 'FRICTION_LAW_END_NOT_FORMED'
NO_SUCH_MEASUREMENT = ('the tool\'s sources hold no such measurement for aluminium in '
                       'kerosene')
FILM_SETTING_WORDS = 'the exit speed, the oil inlet temperature and the work-roll roughness'

# L13: what the accuracy state tightens (each tenfold): the roll stack's load and residual
# tolerances, the roll-gap fixed points (foil and half-space models, the friction fixed point)
# and the roll model's searches (bending for a flat profile, kiss onset)
TIGHTENED = (('roll_stack', 'StackNumerics.load_tolerance'),
             ('roll_stack', 'StackNumerics.residual_tolerance'),
             ('foil_bite', '_FIXED_POINT_TOL'), ('halfspace_bite', '_TOL_DH'),
             ('halfspace_bite', '_NEWTON_TOL'), ('band_process', 'FRICTION_FIXED_POINT_TOL'),
             ('band_roll_stack', 'BENDING_SEARCH_TOLERANCE_N'),
             ('band_roll_stack', 'LOW_ORDER_TOLERANCE_I_UNITS'),
             ('band_roll_stack', 'ONSET_BENDING_TOLERANCE_N'),
             ('band_roll_stack', 'ONSET_GAP_TOLERANCE_M'))

BASIS = (
    'Every sensitivity is a central difference of re-solved states: the pass as the pass under '
    'study of its own case on the lean set-up path (package 5), one setting moved at a time by '
    'two step sizes in both directions; the table rows of each state are formed by the fillers '
    'of the table, so a margin is the table\'s margin in that state. Steps: 2 % and 5 % of a '
    'relative setting (3.5 % for the work-roll radius), 2 and 5 K, 10 and 25 kN per chock, 2 and '
    '5 um of added camber on radius [D, SPEC24: analyst choice, the research\'s steps].',
    'A cell is the change of the margin in its own unit per unit of the setting (never an '
    'elasticity: nothing is divided by a value that can be zero; a temperature margin in kelvin).',
    'Linear when the two steps agree within 15 % of the larger slope [D, SPEC24: analyst choice, '
    'the research\'s mark] plus what the model resolves carried through each difference; else not '
    'linear, both slopes given.',
    'What the model resolves (L13): the base state re-solved with the roll-stack, roll-gap and '
    'search tolerances tightened tenfold; per class ten times the largest difference of any of '
    'its margins or values. A change at most this size reads "no effect at this point".',
    'No link: the register\'s table of links, from the model\'s structure (P4R 3.4: '
    'temperatures never reach flow stress or film; bending, camber and the entry crown never '
    'reach force, gauge or strip temperature; with friction held, speed, oil and roughness '
    'never reach the roll gap; the spray never reaches film or friction; the coolant '
    'temperature reaches nothing the table reads), each checked by re-solved values equal to '
    'the base value, exactly or within four floating-point spacings at the row\'s scale (the '
    'model\'s own arithmetic may cancel only to rounding; measured: 1 spacing, the strip exit '
    'temperature against the exit speed with friction held) [D, SPEC24 package 8 review: '
    'analyst choice].',
    'With a computed friction every state solves the friction fixed point at its tolerance '
    'divided by ten, and the accuracy state at it divided by a hundred, so the stencil is not '
    'noisier than what the accuracy measures (measured on the coarse F1 fixture with the '
    'load-sharing law: the roll force moves 15.4 kN over the 2 % speed step against an accuracy '
    'of 42.3 kN at the default tolerance and of 2.56 kN at the tightened one); the table, at '
    'the default tolerance, is compared with the run\'s base within ten times its difference to '
    'a base state at that tolerance.',
    'A status or regime change inside a difference (the roll-gap model, the rolls touching '
    'outside the strip, the active check, the nearer end of a window, the estimates) is '
    'reported as such, not as a slope; a margin that only crosses its limit keeps its slope.',
    'Windows: one setting at a time, the others held; the linear estimate over every estimate '
    'of every row against an entered or published limit, the smallest named with the estimate '
    'that sets it; one re-solved state at that change holds it when the named margin there '
    'is within 2 % of its limit and no other is beyond 2 % of its limit [D, SPEC24: analyst '
    'choice] (a temperature: within 2 % of its room at the operating point). A row that has a '
    'margin at the operating point and none in the check state ends the window there: it is '
    'not established beyond the steps of the difference. Bounded by the entered bending range '
    'and work-roll diameter range, else by +-50 % of the setting or +-20 K and never below '
    '0 degC [D, SPEC24: analyst choice], the roll model\'s own search ranges for bending and '
    'camber, and the gauges of the pass and the next for the exit gauge. A setting with no '
    'link to any margin of the table gets no window and no state.',
    'Speed, oil inlet temperature and roll roughness (the settings that act through the oil '
    'film, P4R 3.5) run at each friction end that applies, each end a cell and a window of its '
    'own: friction as the case has it (held, or the closure\'s fixed point with a computed '
    'friction; package 7\'s states), and friction set in every moved state by the offset law of '
    'the chatter scan, mu = mu_used + [mu_law(state) - mu_law(operating point)], floored at the '
    'law\'s valley friction, with the inlet-angle radius, forward slip and mean pressure held at '
    'the operating bite (band_process.offset_friction_law; the tool\'s unfitted placeholder law, '
    'and the load-sharing law when it is entered). At a law end the strip\'s share of the bite '
    'heat follows the computed share by the same offset form [derived in SPEC24] (unless the '
    'computed share drives the heating already); the computed share counts the bite heat only, '
    'so roll-end heaters are not in it (flag HEATERS_NOT_IN_HEAT_SHARE).',
)
LIMITATIONS = (
    'A window is a linear estimate checked by one re-solved state, one setting at a time; two '
    'settings moved together can use a margin up sooner or later.',
    'A structural zero is a missing link of the model, not of the mill: the tool has no path '
    'from that setting to that quantity, so the cell says nothing about the mill.',
    'The friction ends of speed, oil inlet temperature and roughness are two model '
    'assumptions, not bounds: the placeholder law is not fitted, published measurements on '
    'steel show another shape (friction falls quickly with speed, then levels off), and the '
    'tool\'s sources hold no such measurement for aluminium in kerosene; a mill can lie outside '
    'both ends.',
)


# ============================================================================== validation
def validate(v, route_labels):
    """``setup_check.sensitivity`` (null = Part B not run). Strict keys; ``passes``
    ``'last_checked'`` (default), ``'all'`` or a list of route labels; ``settings`` null (all)
    or a list of ``SETTING_NAMES``; ``workers`` null (min(4, cpu)) or 1 to 8."""
    if v is None:
        return None
    if not isinstance(v, dict):
        raise ValueError('setup_check.sensitivity must be an object or null')
    extra = sorted(set(v) - set(KEYS))
    if extra:
        raise ValueError(f'setup_check.sensitivity has unknown keys {extra}; allowed: '
                         f'{list(KEYS)} (the steps are fixed)')
    p = v.get('passes', 'last_checked')
    if p is None:
        p = 'last_checked'
    if isinstance(p, str):
        if p not in PASS_CHOICES:
            raise ValueError(f'setup_check.sensitivity.passes must be one of '
                             f'{list(PASS_CHOICES)} or a list of route labels')
    elif (not isinstance(p, list) or not p or not all(isinstance(x, str) for x in p)
          or len(set(p)) != len(p)):
        raise ValueError('setup_check.sensitivity.passes must be one of '
                         f'{list(PASS_CHOICES)} or a list of distinct route labels')
    else:
        for x in p:
            if x not in route_labels:
                raise ValueError(f'setup_check.sensitivity.passes must name passes of the '
                                 f'route: {x!r} is not in the route')
        p = list(p)
    s = v.get('settings')
    if s is not None:
        if (not isinstance(s, list) or not s or not all(isinstance(x, str) for x in s)
                or len(set(s)) != len(s)):
            raise ValueError('setup_check.sensitivity.settings must be null or a list of '
                             'distinct setting names')
        bad = [x for x in s if x not in SETTING_NAMES]
        if bad:
            raise ValueError(f'setup_check.sensitivity.settings must name settings of '
                             f'{list(SETTING_NAMES)}: {bad} are not')
        s = [x for x in SETTING_NAMES if x in s]       # the fixed order
    w = v.get('workers')
    if w is not None and (isinstance(w, bool) or not isinstance(w, int)
                          or not 1 <= w <= MAX_WORKERS):
        raise ValueError(f'setup_check.sensitivity.workers must be null or a whole number '
                         f'from 1 to {MAX_WORKERS} (the processes that compute the states)')
    return {'passes': p, 'settings': s, 'workers': w}


# ============================================================================== case paths
def _get(d, path):
    for k in path.split('.'):
        if not isinstance(d, dict):
            return None
        d = d.get(k)
    return d


def _set(d, path, v):
    ks = path.split('.')
    for k in ks[:-1]:
        d = d[k]
    d[ks[-1]] = v


def available(setting, sub):
    """(True, '') or (False, why): whether the setting can be moved in this sub-case."""
    if setting.kind == 'camber':
        if not isinstance(_get(sub, 'width_model.roll_stack'), dict):
            return False, 'no roll stack is entered'
        c = _get(sub, setting.paths[0])
        if c is not None and c.get('form') != 'parabolic':
            return False, ('the entered work-roll camber is not parabolic, so an added '
                           'parabolic camber is not formed')
        return True, ''
    present = [p for p in setting.paths if _get(sub, p) is not None]
    if not present:
        return False, f'it needs {setting.needs}, which is not entered'
    if setting.kind == 'rel' and _get(sub, present[0]) == 0:
        # L1: a relative step of a zero setting does not move it
        return False, 'it is zero, so a step in per cent does not move it'
    return True, ''


def base_value(setting, sub):
    """The setting's value at the operating point, in its SI unit (an added camber: 0)."""
    if setting.kind == 'camber':
        c = _get(sub, setting.paths[0])
        return 0.0 if c is None else c['radius_amplitude_m']
    return next(_get(sub, p) for p in setting.paths if _get(sub, p) is not None)


def step_si(setting, x0, step):
    """A step in the setting's SI unit."""
    return x0 * step if setting.kind == 'rel' else step


def perturb(sub, setting, dx):
    """A copy of ``sub`` with the setting moved by ``dx`` (SI); every path of the setting
    moves together (a relative setting: each path by the same share of its own value)."""
    out = copy.deepcopy(sub)
    if setting.kind == 'camber':
        c = _get(out, setting.paths[0])
        a = (0.0 if c is None else c['radius_amplitude_m']) + dx
        _set(out, setting.paths[0], {'form': 'parabolic', 'radius_amplitude_m': a})
        return out
    x0 = base_value(setting, sub)
    for p in setting.paths:
        v = _get(out, p)
        if v is None:
            continue
        _set(out, p, v * (1.0 + dx / x0) if setting.kind == 'rel' else v + dx)
    return out


def search_range(setting, x0, sub, mctx, p, nxt):
    """(low, high, where it comes from): the values a window searches, in SI."""
    ml = mctx.case.get('mill_limits') or {}
    if setting.name == 'bending':
        r = ml.get('bending_force_range_n_per_chock')
        if r is not None:
            return float(r[0]), float(r[1]), 'the bending range of the mill data sheet you entered'
        lo, hi = brs.BENDING_SEARCH_RANGE_N_PER_CHOCK
        return lo, hi, 'the bending range the roll model searches (no bending range entered)'
    if setting.kind == 'camber':
        lo, hi = brs.ONSET_CAMBER_RANGE_M
        return lo, hi, 'the camber range the roll model searches'
    if setting.name == 'work_roll_radius':
        r = ml.get('work_roll_diameter_range_m')
        if r is not None:
            return (r[0] / 2.0, r[1] / 2.0,
                    'the work-roll radius range, from the diameter range of the mill data '
                    'sheet you entered')
    if setting.kind == 'abs':
        lo = max(x0 - SEARCH_RANGE_K, min(SEARCH_FLOOR_K, x0))
        where = 'a search range of 20 K either way' + (', not below 0 °C'
                                                        if lo > x0 - SEARCH_RANGE_K else '')
        return lo, x0 + SEARCH_RANGE_K, where
    lo, hi = sorted((x0 * (1 - SEARCH_RANGE_FRACTION), x0 * (1 + SEARCH_RANGE_FRACTION)))
    where = 'a search range of 50 % either way'
    if setting.name == 'reduction':
        h0 = p['src']['entry_thickness_m']
        if hi > h0:
            hi, where = h0, where + ', up to the entry gauge of the pass'
        if nxt is not None and lo < nxt['src']['exit_thickness_m']:
            lo, where = nxt['src']['exit_thickness_m'], where + (', down to the exit gauge of '
                                                                  'the next pass')
    return lo, hi, where


def friction_words(case):
    return END_FRICTION[own_end(case)]


def own_end(case):
    """The friction end of package 7's states: the case as it is."""
    trib = case.get('tribology') or {}
    if not trib.get('use_computed_friction'):
        return 'friction_held'
    return 'load_sharing_law' if bproc.is_load_sharing(trib) else 'placeholder_law'


def friction_ends(case, setting=None):
    """The friction ends of a film setting, the case's own first; none but the own end without
    the oil inputs (no friction law). With ``tribology.speed_law`` entered, the exit speed
    (``setting`` 'exit_speed', or None) has one more end last, ``entered_law`` (SPEC25)."""
    trib = case.get('tribology')
    own = own_end(case)
    if not isinstance(trib, dict):
        return [own]
    ends = ['friction_held', 'placeholder_law'] + (
        ['load_sharing_law'] if bproc.is_load_sharing(trib) else [])
    out = [own] + [e for e in ends if e != own]
    if trib.get('speed_law') and (setting is None or setting in ENTERED_SETTINGS):
        out.append(ENTERED_END)
    return out


def heaters_entered(case):
    """Whether roll-end heaters are entered (``width_model.roll_ends.heaters``): their heat is
    not in the computed heat share (L14)."""
    re_ = _get(case, 'width_model.roll_ends')
    return isinstance(re_, dict) and bool(re_.get('heaters'))


# ============================================================================== friction ends
class _BiteView:
    """The operating bite of a state as the offset law reads it (``bproc.offset_friction_law``)."""

    def __init__(self, b):
        self.flags = tuple(b.get('flags') or ())
        self.forward_slip_fraction = b['forward_slip_fraction']
        self.contact_radius_ratio = b['contact_radius_ratio']
        self.separating_force_n = b['separating_force_n']
        self.contact_length_m = b['contact_length_m']


def law_context(sub, base_state):
    """What the friction ends of one pass need, from the pass's own base state (L15: its own
    bite): ``{'status': 'FORMED', ...}`` or ``{'status': 'NOT_FORMED', 'reason'}``. The level is
    the friction the base state used; the law's change is evaluated with the inlet-angle radius,
    forward slip and mean pressure of the base state's bite held (as the chatter scan holds
    them); the heat share's anchor is the base state's computed strip share."""
    from . import band_diagnosis as bd      # here: band_diagnosis imports this module
    bite = (base_state or {}).get('bite')
    if not isinstance(bite, dict) or bite.get('separating_force_n') is None:
        return {'status': 'NOT_FORMED', 'reason': 'the pass has no roll-gap result at the '
                                                  'operating point, so no friction law is formed'}
    eff = bd.validate_case(sub)
    trib = eff['tribology']
    fr = sc._get(base_state, 'process', 'friction', 'operating') or {}
    fl = sc._get(base_state, 'process', 'flow_stress', 'passes') or []
    heat = sc._get(base_state, 'process', 'heating', 'operating') or {}
    mu_used = fr.get('used_friction_coefficient', eff['pass']['friction_coefficient'])
    y_used = (fl[0].get('used_mean_flow_stress_pa') if fl and isinstance(fl[0], dict)
              else None) or eff['pass']['mean_flow_stress_pa']
    case = dict(eff, **{'pass': dict(eff['pass'], friction_coefficient=mu_used,
                                     mean_flow_stress_pa=y_used)})
    part = heat.get('heat_partition') or {}
    f_c = part.get('strip_heat_fraction_computed_before_surface_cycle',
                   part.get('strip_heat_fraction_computed'))
    computed_share = bproc.use_computed_heat_partition(trib)
    view = _BiteView(bite)
    out = {'status': 'FORMED', 'friction_used': mu_used, 'case': case, 'bite': view,
           'share_used': heat.get('strip_heat_fraction', trib['strip_heat_fraction']),
           'heat_share_anchor': None if computed_share else f_c,
           'heat_share': ('COMPUTED_SHARE_FOLLOWS_THE_STATE' if computed_share else
                          'OFFSET_FROM_THE_COMPUTED_SHARE' if f_c is not None else
                          'HELD_NO_COMPUTED_SHARE'),
           'heaters': heaters_entered(eff), 'laws': {}}
    for end in ('placeholder_law', 'load_sharing_law'):
        if end == 'load_sharing_law' and not bproc.is_load_sharing(trib):
            continue
        t = end_tribology(trib, end)
        law, held = bproc.offset_friction_law(t, case, view)
        out['laws'][end] = {'law': law, 'tribology': t,
                            'held': {k: v for k, v in held.items() if k != 'law'}}
    if trib.get('speed_law'):
        out['entered'] = entered_context(trib['speed_law'], mu_used,
                                         eff['pass']['exit_speed_m_s'])
    return out


def entered_context(law, mu_op, u_op):
    """The entered law's end of one pass (SPEC25 package 1): anchored at the friction the
    base state used, ``mu_op``, at the pass's exit speed ``u_op``; ``NOT_FORMED`` when the
    anchor itself lies outside the law's range."""
    from . import bite_tribology as bt
    mu, st = bt.speed_law_friction(law, mu_op, u_op, u_op)
    out = {'law': dict(law), 'friction_used': mu_op, 'exit_speed_m_s': u_op}
    if st != 'COMPUTED':
        return dict(out, status='NOT_FORMED', reason=(
            f'the pass runs at {sc._g(u_op)} m/s, below the {sc._g(law["valid_from_m_s"])} m/s '
            'the law you entered is valid from'))
    return dict(out, status='FORMED')


def entered_friction(ec, u):
    """``(mu, None)`` of the entered law at exit speed ``u``, or ``(None, (status, reason))``
    where it gives no friction or one the roll gap refuses (L10: no clamp)."""
    from . import bite_tribology as bt
    if ec.get('status') != 'FORMED':
        return None, ('OUTSIDE_LAW_RANGE', ec.get('reason') or 'the law is not formed')
    law = ec['law']
    mu, st = bt.speed_law_friction(law, ec['friction_used'], ec['exit_speed_m_s'], u)
    if st != 'COMPUTED':
        return None, ('OUTSIDE_LAW_RANGE', f'at {sc._g(u)} m/s the law you entered is not used: '
                      f'it is valid from {sc._g(law["valid_from_m_s"])} m/s')
    if not 0 < mu <= BITE_FRICTION_MAX:
        return None, ('BITE_REFUSED', f'at {sc._g(u)} m/s the law you entered gives a friction '
                      f'of {sc._g(mu)}, which the roll gap does not accept (it needs above zero '
                      f'and at most {sc._g(BITE_FRICTION_MAX)})')
    return mu, None


def end_tribology(trib, end):
    """The tribology whose closure an end's law reads: the placeholder law (no closure
    entered) or the load-sharing law as entered."""
    return dict(trib, friction_closure=None) if end == 'placeholder_law' else trib


def end_job(lc, end, sp, setting):
    """The job of a moved sub-case ``sp`` at a friction end other than the case's own (its
    friction, and its heat share by ``heat_share_anchor``). ``(job, what was set)``."""
    out = copy.deepcopy(sp)
    trib = out.get('tribology')
    set_ = {}
    if end == ENTERED_END:
        mu, refused = entered_friction(lc.get('entered') or {}, out['pass']['exit_speed_m_s'])
        if trib.get('use_computed_friction'):
            trib['use_computed_friction'] = False
        if refused is not None:
            set_.update(law_status=refused[0], law_reason=refused[1])
            return {'sub': out, 'law_refused': {'status': refused[0],
                                                'reason': refused[1]}}, set_
        out['pass']['friction_coefficient'] = mu
        set_['friction_coefficient'] = mu
        job = {'sub': out}
        if lc['heat_share_anchor'] is not None:
            job['heat_share_anchor'] = lc['heat_share_anchor']
        return job, set_
    if end == 'friction_held':
        # the case computes friction (and maybe the heat share): hold both at the base state's
        trib['use_computed_friction'] = False
        out['pass']['friction_coefficient'] = lc['friction_used']
        if trib.get('use_computed_heat_partition'):
            trib['use_computed_heat_partition'] = False
            trib['strip_heat_fraction'] = lc['share_used']
        set_['friction_coefficient'] = lc['friction_used']
        return {'sub': out}, set_
    from . import band_diagnosis as bd
    law = lc['laws'][end]
    trib_at = None
    if setting.name != 'exit_speed':
        trib_at = end_tribology(bd.validate_case(sp)['tribology'], end)
    mu, raw = law['law'](out['pass']['exit_speed_m_s'], trib_at, grouped=True)
    out['pass']['friction_coefficient'] = mu
    if trib.get('use_computed_friction'):
        trib['use_computed_friction'] = False
    set_.update(friction_coefficient=mu, law_friction_coefficient=raw)
    job = {'sub': out}
    if lc['heat_share_anchor'] is not None:
        job['heat_share_anchor'] = lc['heat_share_anchor']
    return job, set_


def law_slope(lc, end, u, h):
    """d mu/du of an end's law at the pass (central difference over the small speed step)."""
    law = lc['laws'][end]['law']
    return (law(u + h, grouped=True)[0] - law(u - h, grouped=True)[0]) / (2.0 * h)


# ============================================================================== states
SENS_READ_PATHS = sc.SUB_READ_PATHS + (
    ('bite_error',), ('bite_fallback_reason',), ('case_bite_credibility',), ('chatter',),
    ('mill_limits',), ('thermal_check',), ('screens', 'forward_slip'), ('flags',),
    # package 8: the level, flow stress and heat share a friction end is anchored at
    ('process', 'friction', 'operating'), ('process', 'flow_stress', 'passes'),
    ('process', 'heating', 'operating'))


def slim(result):
    """The parts of a state the table rows read (``SENS_READ_PATHS``), long lists dropped."""
    out = {}
    for path in SENS_READ_PATHS:
        src, dst = result, out
        for k in path[:-1]:
            src = src.get(k) if isinstance(src, dict) else None
            dst = dst.setdefault(k, {})
        if isinstance(src, dict) and path[-1] in src:
            dst[path[-1]] = sc._prune(src[path[-1]])
    return out


class _Tight:
    """A StackNumerics factory with the load and residual tolerances tightened tenfold."""

    def __init__(self, cls):
        self.cls = cls

    def __call__(self, **kw):
        from . import roll_stack as rs
        kw.setdefault('load_tolerance', rs.LOAD_TOLERANCE / TIGHTEN_FACTOR)
        kw.setdefault('residual_tolerance', rs.RESIDUAL_TOLERANCE / TIGHTEN_FACTOR)
        return self.cls(**kw)


@contextmanager
def tightened():
    """The solver tolerances of ``TIGHTENED`` divided by ``TIGHTEN_FACTOR`` for one state
    (restored after; in a pooled process the patch lives only in that process)."""
    from . import band_process, band_roll_stack, foil_bite, halfspace_bite, roll_stack
    mods = {'band_process': band_process, 'band_roll_stack': band_roll_stack,
            'foil_bite': foil_bite, 'halfspace_bite': halfspace_bite}
    saved = []
    try:
        for mod, name in TIGHTENED:
            if mod == 'roll_stack':
                continue
            m = mods[mod]
            saved.append((m, name, getattr(m, name)))
            setattr(m, name, getattr(m, name) / TIGHTEN_FACTOR)
        saved.append((roll_stack, 'StackNumerics', roll_stack.StackNumerics))
        roll_stack.StackNumerics = _Tight(roll_stack.StackNumerics)
        yield
    finally:
        for m, name, v in reversed(saved):
            setattr(m, name, v)


@contextmanager
def friction_tolerance(divisor):
    """The friction fixed point's tolerance divided by ``divisor`` for one state (SPEC24
    package 8 review): with a computed friction every state of the run solves the fixed point
    at the tightened tolerance, and the accuracy state tightens it once more, so the stencil is
    not noisier than what the accuracy measures. None: unchanged."""
    if not divisor:
        yield
        return
    saved = bproc.FRICTION_FIXED_POINT_TOL
    try:
        bproc.FRICTION_FIXED_POINT_TOL = saved / divisor
        yield
    finally:
        bproc.FRICTION_FIXED_POINT_TOL = saved


def state(job):
    """One re-solved state: ``diagnose(sub, path='setup', lean=True, setup_forces=True)``
    reduced by ``slim``; ``job['tight']`` with the tightened tolerances. A state that raises
    (an input the step makes invalid included) is ``FAILED`` with the error (L6); module level
    so a spawned process can run it."""
    from . import band_diagnosis as bd
    if job.get('law_refused'):
        # SPEC25: the entered law gives no friction here (or one the roll gap refuses); no
        # state is run, the cell carries the status and the reason
        return {'status': job['law_refused']['status'], 'reason': job['law_refused']['reason']}
    kw = ({'heat_share_anchor': job['heat_share_anchor']}
          if job.get('heat_share_anchor') is not None else {})
    try:
        with friction_tolerance(job.get('friction_tol_divisor')):
            if job.get('tight'):
                with tightened():
                    r = bd.diagnose(job['sub'], path='setup', lean=True, setup_forces=True,
                                    **kw)
            else:
                r = bd.diagnose(job['sub'], path='setup', lean=True, setup_forces=True, **kw)
    except Exception as exc:                # noqa: BLE001 (L6: one state fails alone)
        return {'status': 'FAILED', 'reason': bproc.failed('sensitivity state', exc)['error']}
    return {'status': 'COMPUTED', 'state': slim(json.loads(bd.result_json(r)))}


def run_states(jobs, workers, runner=None):
    """The states of ``jobs`` in order: in this process for one worker (or inside a child
    process), else in a process pool of the spawn context; a pool that cannot start falls back
    to this process. Each state is the same function of the same input either way, so the
    results are identical (tested)."""
    runner = runner or state
    if workers <= 1 or len(jobs) <= 1 or multiprocessing.parent_process() is not None:
        return [runner(j) for j in jobs]
    try:
        ctx = multiprocessing.get_context('spawn')
        with ProcessPoolExecutor(max_workers=min(workers, len(jobs)), mp_context=ctx) as ex:
            return list(ex.map(runner, jobs))
    except Exception as exc:                # noqa: BLE001 (no pool: the same states here)
        # SPEC28 O7: say so (as band_survey._parallel_rows does); the result is the same
        warnings.warn(f'setup_sensitivity.run_states: process pool failed ({exc!r}); the '
                      'states ran in this process', RuntimeWarning, stacklevel=2)
        return [runner(j) for j in jobs]


def workers_to_use(sv):
    w = sv.get('workers')
    if w is None:
        w = min(DEFAULT_WORKERS, os.cpu_count() or 1)
    return max(1, w)


# ============================================================================== quantities
def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _status(row):
    return row.get('status_if_single') or row['status']


def quantities(row):
    """{key: (number, margin fraction or None)} of one row: ``('margin', estimate)`` for every
    estimate with a margin (``'single'`` for a row without estimates), ``('value', name)`` for
    the row's value, and the kiss force per estimate of the roll-kiss row."""
    out = {}
    st = _status(row)
    if st in sc.MARGIN_STATUSES:
        ests = row.get('estimates')
        if ests:
            for e in ests:
                m, f = e.get('margin'), e.get('margin_fraction')
                if m is None and _num(e.get('value')) and row.get('limit') is not None \
                        and row.get('estimates_are') != 'limit':
                    m, f, _, _ = sc.margin_of(e['value'], row['limit'], row['limit_kind'])
                if _num(m):
                    out[('margin', e['name'])] = (m, f if _num(f) else None)
        elif _num(row.get('margin')):
            # one estimate left of several (package 7: the other has no value there) keeps its
            # name, so a difference never pairs two different estimates
            f = row['margin_fraction'] if _num(row.get('margin_fraction')) else None
            out[('margin', row.get('single_estimate') or 'single')] = (row['margin'], f)
        if row.get('margin_fraction_status') == 'TEMPERATURE_MARGIN_IN_KELVIN_ONLY':
            out = {k: (v[0], None) for k, v in out.items()}
    if _num(row.get('value')) and row.get('estimates_are') != 'limit' and st in (
            sc.MARGIN_STATUSES + ('NO_PUBLISHED_LIMIT', 'LIMIT_NOT_ENTERED')):
        out[('value', 'value')] = (row['value'], None)
    for name, k in sorted((row.get('kiss_force_n') or {}).items()):
        if _num(k):
            out[('kiss_force', name)] = (k, None)
    return out


def _window_end(row):
    """The nearer end of a window limit ('low' or 'high'), else None."""
    if row.get('limit_kind') != 'window' or not _num(row.get('value')):
        return None
    lo, hi = row['limit']
    return 'low' if row['value'] - lo <= hi - row['value'] else 'high'


def row_markers(row):
    """What must not change inside a difference for a slope to stand (L7)."""
    return {'status_family': ('margin' if _status(row) in sc.MARGIN_STATUSES
                              else _status(row)),
            'estimates': tuple(sorted(e['name'] for e in row.get('estimates') or [])),
            'active_check': row.get('quantity'), 'window_end': _window_end(row)}


STACK_CLASS_IDS = ('bending_range', 'roll_kiss', 'edge_tension', 'profile', 'flatness',
                   'profile_flatness_mismatch', 'thickness', 'off_gauge_speed_change')
# the classes that read the kiss stiffness (an inner difference of two stack states: the gauge
# response with the work rolls touching)
KISS_STIFFNESS_CLASS_IDS = ('thickness', 'off_gauge_speed_change')


def state_markers(st):
    """Regime of a state: the roll-gap model, and per roll-model level whether the work rolls
    touch outside the strip and whether the contact set changed inside the kiss-stiffness
    step."""
    flags = set((st.get('bite') or {}).get('flags') or [])
    from .band_width import HALF_SPACE_FLAG, MATTRESS_FLAG
    bite = ('none' if st.get('bite') is None else 'experimental_mattress'
            if MATTRESS_FLAG in flags else 'reduced_half_space' if HALF_SPACE_FLAG in flags
            else (st.get('bite') or {}).get('source'))
    stack = {}
    lv = sc._get(st, 'width', 'roll_stack', 'levels') or {}
    for k in ('pointwise', 'kernel'):
        v = lv.get(k)
        if isinstance(v, dict):
            kf = sc._get(v, 'base', 'kiss_force_n')
            ks = (v.get('kiss_stiffness') or {}).get('status')
            stack[k] = (None if kf is None else kf > 0, ks == 'KISS_SET_CHANGED_WITHIN_STEP',
                        v.get('status') == 'BASE_NOT_CONVERGED')
    return {'bite_model': bite, 'stack': stack}


def _changes(base_m, other_m, row_b, row_o, cid):
    """Plain words for what changed between the base and another state of a difference."""
    out = []
    if base_m['bite_model'] != other_m['bite_model']:
        out.append('the roll-gap model changes')
    if cid in STACK_CLASS_IDS:
        for k, b in base_m['stack'].items():
            o = other_m['stack'].get(k)
            if o is None:
                out.append(f'the {k} level of the roll model is not available')
            elif b[0] != o[0]:
                out.append(f'the work rolls {"stop" if b[0] else "start"} touching outside the '
                           f'strip ({k} level)')
            elif o[1] and not b[1] and cid in KISS_STIFFNESS_CLASS_IDS:
                out.append(f'the roll contact changes inside the kiss-stiffness step ({k} level)')
            elif o[2] and not b[2]:
                out.append(f'the roll stack does not converge ({k} level)')
    a, b = row_markers(row_b), row_markers(row_o)
    if a['status_family'] != b['status_family']:
        out.append('the row has no margin there (' + (b['status_family'] if b['status_family']
                                                       != 'margin' else 'a margin')
                   .replace('_', ' ').lower() + ')')
    elif a['estimates'] != b['estimates']:
        out.append('the estimates of the row change')
    elif a['active_check'] != b['active_check']:
        out.append('a different check of the row becomes active')
    elif a['window_end'] != b['window_end']:
        out.append('the other end of the range becomes the nearer one')
    return out


# ============================================================================== the run
def _job_key(*parts):
    return '|'.join(str(x) for x in parts)


def plan(mctx, sv):
    """The passes and settings to run and the jobs of the first round (base, accuracy and the
    four states per setting; with ``reduction`` the next pass too). Returns (passes, jobs)
    with ``jobs`` an ordered dict-like list of (key, job)."""
    checked = mctx.checked
    labels = [p['label'] for p in checked]
    want = sv['passes']
    if want == 'last_checked':
        sel = labels[-1:]
    elif want == 'all':
        sel = list(labels)
    else:
        sel = list(want)
    names = sv['settings'] or list(SETTING_NAMES)
    passes, jobs = [], []
    for lab in sel:
        if lab not in labels:
            passes.append({'label': lab, 'status': 'NOT_CHECKED',
                           'reason': 'the doubled last pass is not checked'})
            continue
        i = labels.index(lab)
        p = checked[i]
        nxt = checked[i + 1] if i + 1 < len(checked) else None
        sub = sc.sub_case(mctx.case, p)
        sub_n = sc.sub_case(mctx.case, nxt) if nxt is not None else None
        ent = {'label': lab, 'p': p, 'next': nxt, 'sub': sub, 'sub_next': sub_n,
               'status': 'COMPUTED', 'settings': []}
        jobs.append((_job_key(lab, 'base'), {'sub': sub}))
        jobs.append((_job_key(lab, 'tight'), {'sub': sub, 'tight': True}))
        need_next = nxt is not None and 'reduction' in names
        if need_next:
            jobs.append((_job_key(lab, 'base', 'next'), {'sub': sub_n}))
            jobs.append((_job_key(lab, 'tight', 'next'), {'sub': sub_n, 'tight': True}))
        if computed_friction(mctx.case):
            # package 8 review: the base at the table's own tolerance (the run's states solve
            # the friction fixed point tighter), for the table-to-state agreement (L9)
            jobs.append((_job_key(lab, 'base_default'), {'sub': sub, 'keep_tolerance': True}))
            if need_next:
                jobs.append((_job_key(lab, 'base_default', 'next'),
                             {'sub': sub_n, 'keep_tolerance': True}))
        for name in names:
            s = _BY_NAME[name]
            ok, why = available(s, sub)
            if not ok:
                ent['settings'].append({'name': name, 'status': 'NOT_AVAILABLE', 'reason': why,
                                        'needs': s.needs, 'words': s.words})
                continue
            x0 = base_value(s, sub)
            h = [step_si(s, x0, st) for st in s.steps]
            lo, hi, rfrom = search_range(s, x0, sub, mctx, p, nxt)
            ent['settings'].append({'name': name, 'status': 'COMPUTED', 'words': s.words,
                                    'unit': s.unit, 'kind': s.kind, 'value': x0,
                                    'steps': list(s.steps), 'steps_si': h,
                                    'range': [lo, hi], 'range_from': rfrom,
                                    'friction': friction_words(mctx.case) if s.film else None,
                                    **({'end': own_end(mctx.case),
                                        'ends': friction_ends(mctx.case, s.name)}
                                       if s.film else {})})
            for k, hk in enumerate(h):
                for sign in (+1, -1):
                    sp = perturb(sub, s, sign * hk)
                    jobs.append((_job_key(lab, name, k, sign), {'sub': sp}))
                    if s.name == 'reduction' and nxt is not None:
                        jobs.append((_job_key(lab, name, k, sign, 'next'),
                                     {'sub': _next_sub(sub_n, sp)}))
        passes.append(ent)
    return passes, jobs


def _next_sub(sub_n, sub_p):
    """The next pass's sub-case starting from the (moved) exit gauge of this pass."""
    out = copy.deepcopy(sub_n)
    out['pass']['entry_thickness_m'] = sub_p['pass']['exit_thickness_m']
    return out


def _src(p, sub):
    return dict(p['src'], **{k: sub['pass'][k] for k in sc.SUB_PASS_KEYS})


def table_of(mctx, ent, states, key_suffix, sub, sub_n=None):
    """The rows of the pass (and of the next pass with ``sub_n``) from the states of one
    stencil point. Returns ({label: {class: row}}, failed reason or '')."""
    lab = ent['label']
    st = states.get(_job_key(lab, *key_suffix))
    items = []
    if st is None or st['status'] != 'COMPUTED':
        return None, (st or {}).get('reason', 'not computed')
    items.append((ent['p'], sub, st['state'], _src(ent['p'], sub)))
    if sub_n is not None:
        stn = states.get(_job_key(lab, *key_suffix, 'next'))
        if stn is None or stn['status'] != 'COMPUTED':
            return None, (stn or {}).get('reason', 'not computed')
        items.append((ent['next'], sub_n, stn['state'], _src(ent['next'], sub_n)))
    try:
        rows, gauge = sc.rows_from_states(mctx, items)
    except bproc.SECTION_ERRORS as exc:
        return None, bproc.failed('sensitivity rows', exc)['error']
    markers = {it[0]['label']: state_markers(it[2]) for it in items}
    return {'rows': rows, 'markers': markers, 'gauge': gauge}, ''


def section(mctx, sc_in):
    """``setup_check.sensitivity`` for the table's context ``mctx`` (``setup_check.section``).
    Three rounds of states: the base, the accuracy state and the stencils at the case's own
    friction end; then the stencils at the other friction ends (formed from the base state)
    with the window checks of the own end; then the window checks of the other ends."""
    sv = sc_in['sensitivity']
    passes, jobs = plan(mctx, sv)
    workers = workers_to_use(sv)
    tag = _tagger(mctx)
    run_stage.reached('settings')
    results = run_states([tag(j) for _, j in jobs], workers)
    states = {k: r for (k, _), r in zip(jobs, results)}
    ljobs = law_jobs(mctx, passes, states)
    first = assemble(mctx, copy.deepcopy(passes), states, other_ends=False)
    wjobs = window_jobs(mctx, first)
    round2 = ljobs + wjobs
    if not ljobs:
        run_stage.reached('windows')
    for (k, _), r in zip(round2, run_states([tag(j) for _, j in round2], workers)):
        states[k] = r
    built = assemble(mctx, passes, states)
    checks = [(k, j) for k, j in window_jobs(mctx, built) if k not in states]
    run_stage.reached('windows')
    for (k, _), r in zip(checks, run_states([tag(j) for _, j in checks], workers)):
        states[k] = r
    finish_windows(mctx, built, states)
    # SPEC25: a job where the entered law gives no state is not a re-solved state
    unrun = sum(1 for _, j in ljobs + checks if j.get('law_refused'))
    n_states = len(jobs) + len(round2) + len(checks) - unrun
    out = output(mctx, built, n_states, workers, states)
    out['state_count_by_end'] = {
        'own_end': len(jobs) + len(wjobs),
        'other_ends': len(ljobs) + len(checks) - unrun}
    return out


def _tagger(mctx):
    """With a computed friction (``tribology.use_computed_friction``) every state solves the
    friction fixed point at its tolerance divided by ``TIGHTEN_FACTOR`` (the accuracy state at
    ``TIGHTEN_FACTOR`` squared): measured on the coarse F1 fixture with the load-sharing law,
    the force moves 15.3 kN over the 2 % speed step and 38.3 kN over the 5 % step, while the
    base state at the default tolerance and the tightened one differ by 4.23 kN (accuracy 42.3
    kN), so at the default tolerance the cell read "no effect" from convergence noise; with
    every state tightened the step changes are 15.4 and 38.5 kN against an accuracy of 2.56 kN
    (the tolerance-1e-5 base against the tolerance-1e-6 one: 256 N), and a state costs about
    0.1 to 0.3 s more (one more iteration of the fixed point, 1.6 to 3.2 s a state)."""
    if not computed_friction(mctx.case):
        return lambda j: j

    def tag(j):
        if not j.get('keep_tolerance'):
            j['friction_tol_divisor'] = TIGHTEN_FACTOR
        return j
    return tag


def computed_friction(case):
    return bool((case.get('tribology') or {}).get('use_computed_friction'))


def law_jobs(mctx, passes, states):
    """The stencils of the film settings at the friction ends other than the case's own, from
    each pass's base state (its friction law is formed there, ``law_context``)."""
    jobs = []
    for ent in passes:
        if ent['status'] != 'COMPUTED':
            continue
        lab = ent['label']
        films = [s for s in ent['settings'] if s['status'] == 'COMPUTED' and len(s.get('ends')
                                                                              or []) > 1]
        if not films:
            continue
        base = states.get(_job_key(lab, 'base')) or {}
        if base.get('status') != 'COMPUTED':
            continue                     # the pass reads BASE_FAILED (assemble)
        try:
            lc = law_context(ent['sub'], base['state'])
        except bproc.SECTION_ERRORS as exc:
            lc = {'status': 'NOT_FORMED', 'reason': bproc.failed('friction law', exc)['error']}
        ent['_law'] = lc
        ent['_end_subs'] = {}
        if lc['status'] != 'FORMED':
            continue
        for s in films:
            st = _BY_NAME[s['name']]
            for end in s['ends'][1:]:
                for k, hk in enumerate(s['steps_si']):
                    for sign in (+1, -1):
                        job, set_ = end_job(lc, end, perturb(ent['sub'], st, sign * hk), st)
                        key = _job_key(lab, s['name'], end, k, sign)
                        ent['_end_subs'][key] = (job['sub'], set_)
                        jobs.append((key, job))
    return jobs


# ============================================================================== cells
def _accuracy(base, tight):
    """Per (label, class): ten times the largest difference between the base and the
    tightened state of any margin or value of the class (None: not measured)."""
    out = {}
    for lab, rows in base['rows'].items():
        trows = (tight or {}).get('rows', {}).get(lab) if tight else None
        for cid, row in rows.items():
            qb = quantities(row)
            if trows is None or cid not in trows:
                out[(lab, cid)] = {'status': 'NOT_MEASURED', 'threshold': None,
                                   'largest_difference': None}
                continue
            qt = quantities(trows[cid])
            diffs = [abs(qb[k][0] - qt[k][0]) for k in qb if k in qt]
            d = max(diffs) if diffs else 0.0
            out[(lab, cid)] = {'status': 'MEASURED', 'threshold': ACCURACY_FACTOR * d,
                               'largest_difference': d}
    return out


def _cell_base(ent, lab, s, cid, key, row, pass_name):
    return {'pass_label': lab, 'pass_name': pass_name, 'of_pass': ent['label'],
            'setting': s['name'], 'class_id': cid, 'plain_name': row['plain_name'],
            'quantity': key[0], 'estimate': None if key[1] in ('single', 'value') else key[1],
            'unit': _change_unit(row, key), 'per_unit': s['unit'],
            'limit_origin': row.get('limit_origin'), 'friction': s.get('friction'),
            'link': 'linked', 'status': None, 'd_per_unit': None, 'change_per_step': None,
            'accuracy': None, 'reason': '', 'changed': [], 'crosses_limit_in_step': False,
            **({'end': s['end']} if s.get('end') else {}),
            **({'flags': list(s['flags']), 'heaters_words': s['heaters_words']}
               if s.get('flags') else {})}


def _change_unit(row, key):
    if key[0] == 'kiss_force':
        return 'N'
    u = row.get('limit_unit') or row.get('value_unit') or ''
    if key[0] == 'margin':
        return sc._diff_unit(u)
    return sc._diff_unit(row.get('value_unit') or u)


def end_setting(ent, s, end):
    """The setting entry as one friction end sees it (its words, its end, its flags)."""
    if end is None or end == s.get('end'):
        return s
    out = dict(s, end=end, friction=END_FRICTION[end], flags=[])
    lc = ent.get('_law') or {}
    if end != 'friction_held' and lc.get('heaters') and lc.get('heat_share') != \
            'HELD_NO_COMPUTED_SHARE':
        out['flags'] = [HEATERS_FLAG]
        out['heaters_words'] = HEATERS_WORDS
    return out


def _end_points(mctx, ent, states, s, end):
    """The four stencil tables of a setting at a friction end other than the case's own."""
    lc = ent.get('_law') or {}
    pts = {}
    for k in (0, 1):
        for sign in (+1, -1):
            key = _job_key(ent['label'], s['name'], end, k, sign)
            if lc.get('status') != 'FORMED':
                pts[(k, sign)] = (None, 'the friction law of this end could not be formed: '
                                  + lc.get('reason', 'no base state'))
                continue
            sub_p, set_ = ent['_end_subs'][key]
            if set_.get('law_status'):
                pts[(k, sign)] = (None, LawRefusal(set_['law_reason'], set_['law_status']))
                continue
            pts[(k, sign)] = table_of(mctx, ent, states, (s['name'], end, k, sign), sub_p)
    return pts


class LawRefusal(str):
    """The reason of a stencil point where the entered law gives no state, with its status
    (``LAW_CELL_STATUSES``)."""

    def __new__(cls, reason, status):
        out = super().__new__(cls, reason)
        out.status = status
        return out


def assemble(mctx, passes, states, other_ends=True):
    """Cells from the states of the first round (pure: a function of the states, tested with
    stated states). ``other_ends``: also the cells of the film settings at the friction ends
    other than the case's own (from their own states)."""
    built = {'passes': passes, 'cells': [], 'accuracy': {}, 'base_agreement': [],
             'flags': [], 'tables': {}}
    for ent in passes:
        if ent['status'] != 'COMPUTED':
            continue
        lab = ent['label']
        names = [s['name'] for s in ent['settings'] if s['status'] == 'COMPUTED']
        with_next = ent['next'] is not None and 'reduction' in names
        base, why = table_of(mctx, ent, states, ('base',), ent['sub'],
                             ent['sub_next'] if with_next else None)
        if base is None:
            ent.update(status='BASE_FAILED', reason=why)
            built['flags'].append(STATE_FAILED_FLAG)
            continue
        tight, twhy = table_of(mctx, ent, states, ('tight',), ent['sub'],
                               ent['sub_next'] if with_next else None)
        acc = _accuracy(base, tight)
        built['accuracy'][lab] = {f'{k[0]}|{k[1]}': v for k, v in acc.items()}
        ent['accuracy_state'] = 'COMPUTED' if tight else 'FAILED'
        ent['accuracy_reason'] = twhy
        conv = None
        if _job_key(lab, 'base_default') in states:
            # L9 with a computed friction: the table solves the fixed point at the default
            # tolerance; its own convergence (ten times the difference to the run's tighter
            # base) is part of the agreement tolerance
            dflt, _ = table_of(mctx, ent, states, ('base_default',), ent['sub'],
                               ent['sub_next'] if with_next else None)
            conv = _accuracy(base, dflt) if dflt else None
            ent['table_tolerance_state'] = 'COMPUTED' if dflt else 'FAILED'
        agree = _agreement(mctx, base, acc, conv)
        built['base_agreement'] += agree
        differs = {(a['label'], a['class_id']) for a in agree if a['status'] == 'DIFFERS'}
        ent['base'] = base
        ent['_base_state'] = states[_job_key(lab, 'base')]['state']
        built['tables'][lab] = {'base': base}
        for s in ent['settings']:
            if s['status'] != 'COMPUTED':
                continue
            sname = s['name']
            nx = with_next and sname == 'reduction'
            pts = {}
            for k in (0, 1):
                for sign in (+1, -1):
                    sub_p = perturb(ent['sub'], _BY_NAME[sname], sign * s['steps_si'][k])
                    t, w = table_of(mctx, ent, states, (sname, k, sign), sub_p,
                                    _next_sub(ent['sub_next'], sub_p) if nx else None)
                    pts[(k, sign)] = (t, w)
            built['tables'][lab][sname] = pts
            ends = [None] + ((s.get('ends') or [])[1:] if other_ends else [])
            for end in ends:
                se = end_setting(ent, s, end)
                epts = pts if end is None else _end_points(mctx, ent, states, s, end)
                if end is not None:
                    built['tables'][lab][f'{sname}|{end}'] = epts
                    if se.get('flags'):
                        built['flags'] += se['flags']
                    if any(t is None for t, _ in epts.values()) and \
                            (ent.get('_law') or {}).get('status') != 'FORMED':
                        built['flags'].append(LAW_FAILED_FLAG)
                for plab, rows in base['rows'].items():
                    if plab != lab and not nx:
                        continue
                    pname = sc.pass_name(plab, (ent['p'] if plab == lab
                                                else ent['next'])['src'])
                    for cid, row in rows.items():
                        built['cells'] += _cells_of(mctx, ent, se, plab, pname, cid, row, base,
                                                    epts, acc.get((plab, cid)),
                                                    (plab, cid) in differs, built['flags'])
    built['flags'] = sorted(set(built['flags']))
    return built


def _agreement(mctx, base, acc, conv=None):
    """L9: the table's margins (from the main result and the package 5 states) against the
    margins of the pass re-solved on its own, per class: 'AGREES' within the measured accuracy,
    else 'DIFFERS' (its cells read not assessable)."""
    out = []
    for lab, rows in base['rows'].items():
        main = mctx.rows_by_label.get(lab) or {}
        for cid, row in rows.items():
            m = main.get(cid)
            if m is None:
                continue
            qa, qb = quantities(m), quantities(row)
            qa = {k: v for k, v in qa.items() if k[0] == 'margin'}
            qb = {k: v for k, v in qb.items() if k[0] == 'margin'}
            if not qa and not qb and _status(m) == _status(row):
                continue
            a = acc.get((lab, cid)) or {}
            thr = a.get('threshold') or 0.0
            if conv is not None:
                thr = max(thr, (conv.get((lab, cid)) or {}).get('threshold') or 0.0)
            same_keys = set(qa) == set(qb)
            d = max([abs(qa[k][0] - qb[k][0]) for k in qa if k in qb] or [0.0])
            ok = same_keys and _status(m) == _status(row) and d <= thr
            out.append({'label': lab, 'class_id': cid, 'status': 'AGREES' if ok else 'DIFFERS',
                        'largest_difference': d, 'threshold': thr,
                        'table_status': _status(m), 'state_status': _status(row)})
    return out


def _cells_of(mctx, ent, s, plab, pname, cid, row, base, pts, acc, differs, flags):
    """The cells of one row of one pass for one setting (L2: every status worded)."""
    out = []
    qb = quantities(row)
    keys = [k for k in qb]
    st0 = _status(row)
    if st0 == 'NOT_ASSESSABLE' and not keys:
        c = _cell_base(ent, plab, s, cid, ('margin', 'single'), row, pname)
        c.update(status='NOT_ASSESSABLE', reason=_plain_reason(row),
                 engine_reason=row.get('reason') or '')
        c['words'] = cell_words(c, s)
        return [c]
    linked = rr.linked(s['name'], cid, mctx.case, next_pass=plab != ent['label'],
                       end=s.get('end'))
    h = s['steps_si']
    for key in keys:
        c = _cell_base(ent, plab, s, cid, key, row, pname)
        c['link'] = 'linked' if linked else 'no_link_declared'
        c['accuracy'] = None if acc is None else acc['threshold']
        c['base_value'] = qb[key][0]
        if key[0] == 'margin':
            c['base_fraction'] = qb[key][1]
        bad = [w for (t, w) in pts.values() if t is None]
        law_bad = [w for w in bad if getattr(w, 'status', None) in LAW_CELL_STATUSES]
        if law_bad:
            c.update(status=law_bad[0].status, reason=str(law_bad[0]))
        elif bad:
            c.update(status='FAILED', reason=bad[0])
            flags.append(STATE_FAILED_FLAG)
        elif differs and key[0] == 'margin':
            c.update(status='NOT_ASSESSABLE',
                     reason='the pass re-solved on its own does not give the table\'s margin of '
                            'this row')
        else:
            vals, changed, missing = {}, [], False
            m0 = base['markers'][plab]
            for (k, sign), (t, _) in pts.items():
                ro = t['rows'][plab].get(cid)
                if ro is None:
                    missing = True
                    continue
                qo = quantities(ro)
                if key not in qo:
                    missing = True
                ch = _changes(m0, t['markers'][plab], row, ro, cid)
                for x in ch:
                    if x not in changed:
                        changed.append(x)
                if key in qo:
                    vals[(k, sign)] = qo[key][0]
            v0 = qb[key][0]
            exact = (not missing and all(v == v0 for v in vals.values()) and not changed)
            c['exact_zero'] = exact
            # package 8 review (L13): a declared missing link holds when every re-solved value
            # is within LINK_ROUNDING_SPACINGS floating-point spacings of the base value (at the
            # scale the row's value and limit are formed at); the model's own arithmetic may
            # cancel only to rounding (speed against the strip temperature with friction held)
            spacings = _spacings(row, v0, vals.values())
            within = (not linked and not exact and not missing and not changed
                      and spacings is not None and spacings <= LINK_ROUNDING_SPACINGS)
            if within:
                c['link_within_rounding'] = {'spacings': spacings,
                                             'allowed_spacings': LINK_ROUNDING_SPACINGS}
            if not linked and (exact or within):
                c['status'] = 'NO_LINK_IN_MODEL'
            elif changed or missing:
                c.update(status='STATUS_CHANGED_IN_STEP', changed=changed or
                         ['the row has no such quantity in a moved state'])
            else:
                if not linked:
                    c['link_declared_absent_but_changed'] = True
                    flags.append(LINK_FLAG)
                d = [(vals[(k, 1)] - vals[(k, -1)]) / 2.0 for k in (0, 1)]
                thr = c['accuracy']
                if thr is not None and all(abs(x) <= thr for x in d):
                    c['status'] = 'NO_EFFECT_AT_THIS_POINT'
                else:
                    sl = [d[k] / h[k] for k in (0, 1)]
                    noise = 0.0 if thr is None else thr / h[0] + thr / h[1]
                    lin = abs(sl[0] - sl[1]) <= LINEARITY_TOLERANCE * max(map(abs, sl)) + noise
                    c.update(status='LINEAR' if lin else 'NONLINEAR', d_per_unit=sl,
                             change_per_step=d)
                    if key[0] == 'margin':
                        c['crosses_limit_in_step'] = any((v < 0) != (v0 < 0)
                                                         for v in vals.values())
        c['words'] = cell_words(c, s)
        out.append(c)
    return out


def _spacings(row, v0, values):
    """The largest difference of ``values`` from ``v0`` in floating-point spacings at the scale
    of the row (the larger of the value, the base value and the limit: a margin is formed as
    limit minus value). None when nothing has a scale."""
    scale = [abs(v0)] + [abs(x) for x in (row.get('value'),) if _num(x)]
    lim = row.get('limit')
    scale += [abs(x) for x in (lim if isinstance(lim, (list, tuple)) else [lim]) if _num(x)]
    ulp = math.ulp(max(scale))
    if not ulp > 0:
        return None
    return max((abs(v - v0) for v in values), default=0.0) / ulp


def _step_words(s, k=0):
    """'2 % (0.2 m/s)' or '2 K' or '10 kN per chock'."""
    hs = s['steps_si'][k]
    if s['kind'] == 'rel':
        return f'{sc._g(100 * s["steps"][k])} % ({sc.q(hs, s["unit"])})'
    return sc.q(hs, 'K difference' if s['unit'] == 'K' else s['unit'])


def _amount(c, v):
    """A change of a cell's quantity in its unit (and in % of the limit for a margin with a
    fraction)."""
    s = sc.q(abs(v), c['unit'])
    f = c.get('base_fraction')
    if c['quantity'] == 'margin' and f is not None and c.get('base_value'):
        lim = abs(c['base_value'] / f) if f else None
        if lim:
            s += f' ({sc._g(100 * abs(v) / lim)} % of the limit)'
    return s


def cell_words(c, s):
    """The plain words of a cell (L2: one template per status; L17: no number below the
    accuracy)."""
    st = c['status']
    tail = f' ({c["friction"]})' if c.get('friction') else ''
    if c.get('heaters_words') and tail:
        tail = tail[:-1] + f'; {c["heaters_words"]})'
    if st in WORDS:
        return WORDS[st] + tail
    if st == 'LINEAR':
        d = c['change_per_step'][0]
        dirw = 'raises' if d > 0 else 'lowers'
        return (f'raising {s["words"]} by {_step_words(s)} {dirw} it by {_amount(c, d)} (the two '
                'steps agree)' + tail)
    if st == 'NONLINEAR':
        a = c['d_per_unit'][0] * s['steps_si'][0]
        b = c['d_per_unit'][1] * s['steps_si'][0]
        return (f'not linear: per {_step_words(s)} of {s["words"]}, '
                f'{"+" if a >= 0 else "-"}{_amount(c, a)} from the small step and '
                f'{"+" if b >= 0 else "-"}{_amount(c, b)} from the large step' + tail)
    if st == 'STATUS_CHANGED_IN_STEP':
        return 'changes within the step, so no slope is given: ' + '; '.join(c['changed'])
    if st == 'FAILED':
        return ('a re-solved state did not finish, so this cell has no value (the reason is '
                'kept with the cell)')
    if st == 'NOT_ASSESSABLE':
        return 'not assessable: ' + (c['reason'] or 'the row has no margin here')
    if st in LAW_CELL_STATUSES:
        return 'no value: ' + c['reason'] + tail
    raise ValueError(f'cell status {st!r} has no words')


# ============================================================================== moves
def _setting(ent, name):
    return next(s for s in ent['settings'] if s['name'] == name)


def at_risk(mctx, lab):
    """The rows of the pass whose margin is at risk: the five smallest margin fractions and
    every one below 0.10, of rows with a limit (temperatures, which have no fraction, by the
    closest one)."""
    rows = list((mctx.rows_by_label.get(lab) or {}).values())
    cand = [r for r in rows if _status(r) in sc.MARGIN_STATUSES
            and r.get('margin_fraction') is not None and r.get('limit_origin') != 'none']
    cand.sort(key=lambda r: (r['margin_fraction'], rr.CLASS_IDS.index(r['class_id'])))
    sel = cand[:AT_RISK_SMALLEST] + [r for r in cand[AT_RISK_SMALLEST:]
                                     if r['margin_fraction'] < AT_RISK_FRACTION]
    temps = [r for r in rows if r.get('margin_fraction_status') ==
             'TEMPERATURE_MARGIN_IN_KELVIN_ONLY' and _status(r) in sc.MARGIN_STATUSES]
    if temps:
        sel.append(min(temps, key=lambda r: r['margin']))
    return sel


def moves(mctx, built):
    """Per margin at risk the settings that move it most. Rows against entered or published
    limits come first; rows against limits the tool computes itself (or a threshold it sets)
    follow, each sentence saying so (A6 rule (b))."""
    out = []
    for ent in built['passes']:
        if ent['status'] != 'COMPUTED':
            continue
        lab = ent['label']
        for row in at_risk(mctx, lab):
            cells = [c for c in built['cells'] if c['pass_label'] == lab and c['of_pass'] == lab
                     and c['class_id'] == row['class_id'] and c['quantity'] == 'margin']
            per, nolink, noeff, other = {}, [], [], []
            for name in {c['setting'] for c in cells}:
                cs = [c for c in cells if c['setting'] == name]
                num = [c for c in cs if c['status'] in ('LINEAR', 'NONLINEAR')]
                if num:
                    best = max(num, key=lambda c: abs(c['change_per_step'][0]))
                    per[name] = best
                elif all(c['status'] == 'NO_LINK_IN_MODEL' for c in cs):
                    nolink.append(name)
                elif all(c['status'] in ('NO_LINK_IN_MODEL', 'NO_EFFECT_AT_THIS_POINT')
                         for c in cs):
                    noeff.append(name)
                else:
                    other.append({'setting': name, 'statuses': sorted({c['status']
                                                                       for c in cs})})
            order = sorted(per, key=lambda n: (-abs(per[n]['change_per_step'][0]),
                                               SETTING_NAMES.index(n)))
            top = []
            for n in order[:TOP_SETTINGS]:
                c = per[n]
                top.append({'setting': n, 'estimate': c['estimate'], 'status': c['status'],
                            **({'end': c['end']} if c.get('end') else {}),
                            'change_per_step': c['change_per_step'][0],
                            'd_per_unit': c['d_per_unit'][0], 'words': c['words']})
            m = {'label': lab, 'pass_name': row['pass_name'], 'class_id': row['class_id'],
                 'plain_name': row['plain_name'], 'margin': row['margin'],
                 'margin_fraction': row['margin_fraction'], 'status': row['status'],
                 'limit_origin': row['limit_origin'],
                 'group': ('entered_or_published' if row['limit_origin'] in sc.HEADLINE_ORIGINS
                           else 'computed_by_the_tool'),
                 'moved_most_by': top,
                 'not_linked_in_the_model': sorted(nolink, key=SETTING_NAMES.index),
                 'no_effect_at_this_point': sorted(noeff, key=SETTING_NAMES.index),
                 'not_counted': other}
            m['sentence'] = move_sentence(m, ent)
            out.append(m)
    return ([m for m in out if m['group'] == 'entered_or_published']
            + [m for m in out if m['group'] != 'entered_or_published'])


def move_sentence(m, ent):
    lead = ('' if m['group'] == 'entered_or_published' else
            'Beside, against a limit the tool computes itself' if m['limit_origin'] == 'computed'
            else 'Beside, against a threshold the tool sets itself')
    name = m['plain_name'] if not lead else _lc(m['plain_name'])
    head = (lead + ': ' if lead else '') + f'{name} on {m["pass_name"]} (' + _room_words(m) + ')'
    if m['moved_most_by']:
        parts = [(f'{t["estimate"]}: ' if t['estimate'] else '') + t['words']
                 for t in m['moved_most_by']]
        s = head + ' is moved most as follows: ' + '; '.join(parts) + '.'
    else:
        s = head + ': no setting of the list moves it measurably at this point.'
    if m['not_linked_in_the_model']:
        s += (' Not linked in the model: ' + ', '.join(_setting(ent, n)['words']
                                                     for n in m['not_linked_in_the_model'])
              + '.')
    return s


def _room_words(m):
    f = m.get('margin_fraction')
    if f is None:
        return f'room {sc.q(m["margin"], "K difference")}' if m.get('margin') is not None \
            else 'no margin'
    if f >= 0:
        return f'room {sc._g(100 * f)} % of the limit' if f <= 1 else 'room above the limit'
    return 'outside the limit' + (f' by {sc._g(-100 * f)} % of it' if f >= -1 else '')


# ============================================================================== windows
# cells that count for a window: a slope, or a link whose change is below what the model
# resolves at this point (it may act further out: the check state at the range end says)
COUNTED = ('LINEAR', 'NONLINEAR', 'NO_EFFECT_AT_THIS_POINT')
NOT_ESTABLISHED_STATUSES = ('STATUS_CHANGED_IN_STEP', 'FAILED') + LAW_CELL_STATUSES


def _candidates(built, ent, sname, end=None):
    """Margin cells of a setting (at one friction end) that can end a window: rows against
    entered or published limits (A6 rule (b)); the others are listed beside."""
    cells = [c for c in built['cells'] if c['of_pass'] == ent['label'] and c['setting'] == sname
             and c['quantity'] == 'margin' and c.get('end') == end]
    head = [c for c in cells if c['limit_origin'] in sc.HEADLINE_ORIGINS]
    beside = [c for c in cells if c['limit_origin'] not in sc.HEADLINE_ORIGINS]
    return head, beside


_SENTENCE_END = re.compile(r'\.(\s|$)')


def _plain_reason(row):
    """The plain reason of a not-assessable row (its sentence after "not assessable: ", to the
    end of that sentence; a decimal point is not an end)."""
    t = row.get('sentence') or ''
    i = t.find('not assessable: ')
    if i < 0:
        return 'the row has no margin at the operating point'
    t = t[i + len('not assessable: '):]
    m = _SENTENCE_END.search(t)
    return t[:m.start()] if m else t


def _lc(t):
    return t[:1].lower() + t[1:] if t[1:2].islower() else t


def _linear_end(cells, direction, reach=math.inf):
    """(dx, cell) of the first margin used up moving the setting in ``direction`` (+1/-1),
    over margins within their limits whose slope falls that way; and the margins already
    outside with the change that brings each back within (when the move raises it, within the
    range searched)."""
    best, outside = None, []
    for c in cells:
        m = c.get('base_value')
        if m is None:
            continue
        num = c['status'] in ('LINEAR', 'NONLINEAR')
        sl = c['d_per_unit'][0] if num else 0.0
        if m < 0:
            back = -m / abs(sl) if num and direction * sl > 0 else None
            if back is not None and back > reach:
                back = None
            outside.append({'cell': c, 'back_within_at': back})
            continue
        if not num:
            continue
        if direction * sl < 0:
            dx = m / abs(sl)
            if best is None or dx < best[0]:
                best = (dx, c)
    return best, outside


def window_jobs(mctx, built):
    """One check state per setting and direction; none for a setting with no counted margin
    (no link, or every linked margin changes within the step or failed)."""
    jobs = []
    built['windows'] = []
    for ent in built['passes']:
        if ent['status'] != 'COMPUTED':
            continue
        for s0 in ent['settings']:
            if s0['status'] != 'COMPUTED':
                continue
            for end in [s0.get('end')] + list((s0.get('ends') or [])[1:]):
                s = end_setting(ent, s0, end)
                if not any(c['setting'] == s['name'] and c.get('end') == s.get('end')
                           for c in built['cells']):
                    continue                 # an end not assembled in this round
                head, beside = _candidates(built, ent, s['name'], s.get('end'))
                own = s is s0
                for direction in (+1, -1):
                    w = _window(mctx, ent, s, head, beside, direction)
                    if s.get('end'):
                        w['end'] = s['end']
                    built['windows'].append(w)
                    if w.get('_x') is None:
                        continue
                    sp = perturb(ent['sub'], _BY_NAME[s['name']], w['_x'] - s['value'])
                    suffix = ((s['name'], 'window', direction) if own
                              else (s['name'], s['end'], 'window', direction))
                    key = _job_key(ent['label'], *suffix)
                    job = {'sub': sp}
                    if not own:
                        job, _ = end_job(ent['_law'], s['end'], sp, _BY_NAME[s['name']])
                    w['_suffix'] = suffix
                    w['_sub'] = job['sub']
                    jobs.append((key, job))
                    if s['name'] == 'reduction' and ent['next'] is not None:
                        jobs.append((_job_key(key, 'next'),
                                     {'sub': _next_sub(ent['sub_next'], sp)}))
    return jobs


def _window(mctx, ent, s, head, beside, direction):
    x0, (lo, hi) = s['value'], s['range']
    reach = (hi - x0) if direction > 0 else (x0 - lo)
    reach = max(reach, 0.0)
    best, outside = _linear_end(head, direction, reach)
    bside, _ = _linear_end(beside, direction, reach)
    w = {'label': ent['label'], 'pass_name': sc.pass_name(ent['label'], ent['p']['src'],
                                                          ent['p'].get('is_case_pass')),
         'setting': s['name'], 'direction': 'raise' if direction > 0 else 'lower',
         'value': x0, 'unit': s['unit'], 'range': [lo, hi], 'range_from': s['range_from'],
         'friction': s.get('friction'), 'held': 'one setting at a time, the others held',
         'already_outside': [_out_words(o) for o in outside],
         'linear_change': None, 'linear_change_fraction': None, 'ending': None,
         'ending_estimates': [], 'beside': None, 'only_no_effect': False,
         'not_counted': [{'class_id': c['class_id'], 'plain_name': c['plain_name'],
                          'estimate': c['estimate'], 'label': c['pass_label'],
                          'status': c['status'], 'changed': c.get('changed') or []}
                         for c in head if c['status'] in NOT_ESTABLISHED_STATUSES],
         'check': None, 'status': None, '_large_step': s['steps_si'][1]}
    if bside is not None:
        dx, c = bside
        w['beside'] = {'class_id': c['class_id'], 'plain_name': c['plain_name'],
                       'estimate': c['estimate'], 'linear_change': dx,
                       'limit_origin': c['limit_origin'], 'within_range': dx <= reach}
    counted = [c for c in head if c['status'] in COUNTED]
    if not counted:
        # no state is run: nothing the window could end on moves in the model
        w.update(status='NOT_ESTABLISHED' if w['not_counted'] else 'NO_LINK_IN_MODEL', _x=None)
        return w
    w['only_no_effect'] = all(c['status'] == 'NO_EFFECT_AT_THIS_POINT' for c in counted)
    if best is not None and best[0] <= reach:
        dx, c = best
        w.update(linear_change=dx, ending={'class_id': c['class_id'],
                                          'plain_name': c['plain_name'],
                                          'estimate': c['estimate'], 'label': c['pass_label'],
                                          'pass_name': c['pass_name']},
                 _x=x0 + direction * dx, _mode='end')
        w['ending_estimates'] = [{'estimate': o['estimate'],
                                  'linear_change': (o['base_value'] / abs(o['d_per_unit'][0])
                                                    if direction * o['d_per_unit'][0] < 0
                                                    and o['base_value'] >= 0 else None)}
                                 for o in head if o['class_id'] == c['class_id']
                                 and o['pass_label'] == c['pass_label']
                                 and o['status'] in ('LINEAR', 'NONLINEAR')]
    else:
        w.update(_x=x0 + direction * reach, _mode='range')
    if s['kind'] == 'rel' and w['linear_change'] is not None:
        w['linear_change_fraction'] = w['linear_change'] / abs(x0)
    return w


def _out_words(o):
    c = o['cell']
    return {'class_id': c['class_id'], 'plain_name': c['plain_name'], 'estimate': c['estimate'],
            'label': c['pass_label'], 'pass_name': c['pass_name'], 'margin': c['base_value'],
            'back_within_at': o['back_within_at']}


def _tol_ok(m, frac, m0, sign=0):
    """Whether a re-solved margin is at its limit within the check tolerance (``sign`` 0:
    either side; +1: at or above -tol)."""
    if frac is not None and m != 0 and m0 is not None:
        lim = abs(m / frac)
    else:
        lim = None
    tol = WINDOW_CHECK_FRACTION * (lim if lim is not None else abs(m0 or 0.0))
    return m >= -tol if sign > 0 else abs(m) <= tol


def finish_windows(mctx, built, states):
    """Read the check states and set each window's status (CONFIRMED, LINEAR_ESTIMATE_ONLY,
    NO_MARGIN_USED_UP_IN_RANGE, CHECK_STATE_LOST_A_ROW; NO_LINK_IN_MODEL and NOT_ESTABLISHED
    without a state); ALREADY_OUTSIDE when a margin against an entered or published limit is
    negative at the operating point (the window is then among the others; the margins outside
    are stated once per pass, ``pass_statements``)."""
    ents = {e['label']: e for e in built['passes']}
    for w in built['windows']:
        ent = ents[w['label']]
        s = end_setting(ent, _setting(ent, w['setting']), w.get('end'))
        if w['status'] is None:
            suffix = w.pop('_suffix')
            sp = w.pop('_sub')
            nx = s['name'] == 'reduction' and ent['next'] is not None
            t, why = table_of(mctx, ent, states, suffix, sp,
                              _next_sub(ent['sub_next'], sp) if nx else None)
            head, _ = _candidates(built, ent, s['name'], s.get('end'))
            w['check'] = _read_check(w, t, why, head)
            lst = (states.get(_job_key(ent['label'], *suffix)) or {}).get('status')
            if t is None and lst in LAW_CELL_STATUSES:
                # SPEC25: the entered law gives no state at the window's change
                w['check']['law_status'] = lst
            w['status'] = w['check']['status']
        w.pop('_x', None)
        w.pop('_mode', None)
        w.pop('_large_step', None)
        w['window_status'] = w['status']
        if w['already_outside']:
            w['status'] = 'ALREADY_OUTSIDE'
        w['sentence'] = window_sentence(w, s)


def _lost_reason(ro, estimate):
    """(status in the check state, plain reason) of a row that lost its margin there."""
    if not ro:
        return 'NOT_FORMED', 'the row could not be formed in that state'
    st = _status(ro)
    if st == 'NOT_ASSESSABLE':
        return st, _plain_reason(ro)
    if st in sc.MARGIN_STATUSES:
        for m in ro.get('estimates_without_value') or []:
            if m['name'] == estimate:
                return 'ESTIMATE_WITHOUT_VALUE', m['words']
        return st, 'this estimate of the row has no value in that state'
    return st, (rr.STATUS_SENTENCES.get(st, '').rstrip('.') or 'it has no margin there')


def _check_margin(c, m, f):
    out = {'class_id': c['class_id'], 'estimate': c['estimate'], 'label': c['pass_label'],
           'margin': m, 'margin_fraction': f}
    if f is not None and abs(f) > 1:
        # A6 rule (b): no margin is given as more than 100 % of a limit (the margin stays)
        out.update(margin_fraction=None, margin_fraction_status='MORE_THAN_THE_LIMIT')
    return out


def _read_check(w, t, why, head):
    out = {'margins': [], 'lost': [], 'beyond': [], 'reason': ''}
    mode = w.get('_mode')
    out['at'] = 'linear_estimate' if mode == 'end' else 'range_end'
    x_end = w['_x']
    out['value'] = x_end
    if t is None:
        out.update(status='LINEAR_ESTIMATE_ONLY', reason='the re-solved check state did not '
                   'finish: ' + why, resolved='NOT_COMPUTED')
        return out
    dx_total = abs(x_end - w['value'])
    first, raw = None, {}
    for c in head:
        if c['status'] not in COUNTED or c.get('base_value') is None or c['base_value'] < 0:
            continue
        ro = t['rows'][c['pass_label']].get(c['class_id'])
        q = quantities(ro) if ro else {}
        key = ('margin', c['estimate'] or 'single')
        out_nk = {x['name']: x for x in (ro or {}).get('outside_amount_not_known') or []}
        if key not in q and (c['estimate'] in out_nk or (c['estimate'] is None
                                                          and len(out_nk) == 1)):
            # outside its limit there by an amount not known: used up at or before this
            # change, not a lost row (SPEC24 package 7 review)
            x = out_nk.get(c['estimate']) or next(iter(out_nk.values()))
            out['beyond'].append({'class_id': c['class_id'], 'plain_name': c['plain_name'],
                                  'estimate': c['estimate'], 'label': c['pass_label'],
                                  'pass_name': c['pass_name'],
                                  'words': x.get('short') or x['words'],
                                  'room_at_large_step': _room_at_large_step(c, w)})
            continue
        if key not in q:
            # the row had a margin at the operating point and has none in the check state: the
            # claim of the window ends here, never "no margin used up"
            st, reason = _lost_reason(ro, c['estimate'])
            out['lost'].append({'class_id': c['class_id'], 'plain_name': c['plain_name'],
                                'estimate': c['estimate'], 'label': c['pass_label'],
                                'pass_name': c['pass_name'], 'status_in_state': st,
                                'reason': reason})
            continue
        m, f = q[key]
        raw[id(c)] = (m, f)
        out['margins'].append(_check_margin(c, m, f))
        if not _tol_ok(m, f, c['base_value'], +1):
            m0 = c['base_value']
            sec = dx_total * m0 / (m0 - m) if m0 - m != 0 else None
            if first is None or (sec is not None and sec < first[0]):
                first = (sec, c, m)
    if out['lost']:
        out['status'] = 'CHECK_STATE_LOST_A_ROW'
        return out
    e = w.get('ending')
    big = w.get('_large_step') or 0.0
    if out['beyond']:
        named_row = [x for x in out['beyond'] if mode == 'end' and x['class_id'] == e['class_id']
                     and x['label'] == e['label']]
        other_rows = [x for x in out['beyond'] if x not in named_row]
        if mode == 'end' and named_row and not other_rows and first is None:
            # the named row is past its limit there for an estimate with no number: the
            # window holds when an estimate of that row with a number is at its limit
            ok = any(_tol_ok(raw_m, raw_f, c['base_value'])
                     for c in head for (raw_m, raw_f) in [raw.get(id(c), (None, None))]
                     if raw_m is not None and c['class_id'] == e['class_id']
                     and c['pass_label'] == e['label'])
            out['status'] = 'CONFIRMED' if ok else 'USED_UP_AMOUNT_NOT_KNOWN'
            out['between'] = [_lower_end(named_row, big), dx_total]
            return out
        out['status'] = 'USED_UP_AMOUNT_NOT_KNOWN'
        out['used_up_rows'] = other_rows or named_row
        out['between'] = [_lower_end(out['used_up_rows'], big), dx_total]
        return out
    if mode == 'end':
        c0 = next(c for c in head if c['class_id'] == e['class_id']
                  and c['estimate'] == e['estimate'] and c['pass_label'] == e['label'])
        m, f = raw[id(c0)]
        if _tol_ok(m, f, c0['base_value']) and (first is None or first[1] is c0):
            out['status'] = 'CONFIRMED'
            return out
        out['status'] = 'LINEAR_ESTIMATE_ONLY'
        if first is not None and first[1] is not c0:
            out['first_at_check'] = {'class_id': first[1]['class_id'],
                                     'plain_name': first[1]['plain_name'],
                                     'estimate': first[1]['estimate']}
            out['between'] = [first[0], dx_total]
        else:
            m0 = c0['base_value']
            sec = dx_total * m0 / (m0 - m) if m0 - m > 0 else None
            out['between'] = [sec, dx_total] if m < 0 else [dx_total, sec]
        return out
    # range end: no margin should be used up there
    if first is None:
        out['status'] = 'NO_MARGIN_USED_UP_IN_RANGE'
    else:
        out['status'] = 'LINEAR_ESTIMATE_ONLY'
        out['first_at_check'] = {'class_id': first[1]['class_id'],
                                 'plain_name': first[1]['plain_name'],
                                 'estimate': first[1]['estimate']}
        out['between'] = [first[0], dx_total]
    return out


def _room_at_large_step(c, w):
    """Whether the cell's margin still had room at the larger step in the window's direction
    (from the cell's own large-step slope)."""
    d = 1 if w['direction'] == 'raise' else -1
    if c['status'] not in ('LINEAR', 'NONLINEAR') or w.get('_large_step') is None:
        return False
    return c['base_value'] + d * c['d_per_unit'][1] * w['_large_step'] >= 0


def _lower_end(rows, big):
    """The change up to which a margin used up by an amount not known still had room: the
    larger step where every such row had room there, else zero."""
    return big if rows and all(x['room_at_large_step'] for x in rows) else 0.0


def _change_words(s, dx):
    """A change of a setting in its unit, with the share of the setting for a relative one."""
    u = 'K difference' if s['unit'] == 'K' else s['unit']
    t = sc.q(dx, u)
    if s['kind'] == 'rel' and s['value']:
        t += f' ({sc._g(100 * dx / abs(s["value"]))} %)'
    return t


def _range_words(w, s):
    u = s['unit']
    return f'{sc.q(w["range"][0], u)} to {sc.q(w["range"][1], u)}'


def _steps_words(s):
    """'steps of 2 % and 5 %' or 'steps of 2 and 5 K'."""
    a, b = s['steps']
    if s['kind'] == 'rel':
        return f'steps of {sc._g(100 * a)} % and {sc._g(100 * b)} %'
    u = 'K difference' if s['unit'] == 'K' else s['unit']
    return f'steps of {sc.q(a, u)} and {sc.q(b, u)}'


def _est(e):
    return f' ({e["estimate"]})' if e.get('estimate') else ''


def _clause(w, s):
    """The window of one direction as a clause ('it can rise by about ...'), without the
    setting's name and without the margins already outside (stated once per pass)."""
    verb = 'rise' if w['direction'] == 'raise' else 'fall'
    moved = 'raised' if w['direction'] == 'raise' else 'lowered'
    st = w['window_status']
    if st == 'NO_LINK_IN_MODEL':
        return ('the tool has no link from it to any margin of the table against an entered or '
                'published limit, so no window is given; this is a gap of the model and says '
                'nothing about the mill')
    if st == 'NOT_ESTABLISHED':
        return ('no window is given: every margin it moves changes within the steps of the '
                'difference or a state did not finish')
    pre = ('the model links it to the margins, but the change is below what the model '
           'resolves at this point; ' if w.get('only_no_effect') else '')
    if st == 'NO_MARGIN_USED_UP_IN_RANGE':
        return (pre + f'it can {verb} to the end of the range searched ({_range_words(w, s)}, '
                f'{w["range_from"]}) without using up a margin against an entered or published '
                'limit, checked by one re-solved state there')
    e = w.get('ending')
    if st == 'CONFIRMED' and w['linear_change'] == 0:
        on = f' on {e["pass_name"]}' if e['label'] != w['label'] else ''
        return (f'it cannot {verb} without using up {_lc(e["plain_name"])}{on}{_est(e)}, which '
                'is at its limit at the operating point')
    ck = w.get('check') or {}
    if st == 'USED_UP_AMOUNT_NOT_KNOWN':
        rows = ck.get('used_up_rows') or ck.get('beyond') or []
        names = _beyond_words(rows, w)
        lo, hi = ck['between']
        where = ('the linear estimate' if ck.get('at') == 'linear_estimate'
                 else 'the end of the range searched')
        return (pre + f'{moved} by about {_change_words(s, hi)} ({where}), the re-solved state '
                f'has {names}; so the margin is used up '
                + (f'somewhere between about {_change_words(s, lo)} (the larger step, where it '
                   f'still has room) and {_change_words(s, hi)}' if lo > 0 else
                   f'at or before {_change_words(s, hi)}'))
    if st == 'CONFIRMED':
        on = f' on {e["pass_name"]}' if e['label'] != w['label'] else ''
        t = (pre + f'it can {verb} by about {_change_words(s, w["linear_change"])} before the '
             f'first margin, {_lc(e["plain_name"])}{on}{_est(e)}, is used up (linear estimate, '
             'checked by one re-solved state)')
        other = [x for x in w['ending_estimates'] if x['estimate'] != e['estimate']
                 and x['linear_change'] is not None]
        if other:
            t += ('; by the other estimate about ' + ', '.join(
                _change_words(s, x['linear_change']) for x in other))
        if ck.get('beyond'):
            t += ('; in that state ' + _beyond_words(ck['beyond'], w)
                  + ', past the limit already, so the margin is used up at or before this '
                    'change')
        return t
    ck = w['check'] or {}
    at = (f'{moved} by about {_change_words(s, abs(ck["value"] - w["value"]))}'
          if ck.get('value') is not None else moved)
    big = _change_words(s, s['steps_si'][1])
    if st == 'CHECK_STATE_LOST_A_ROW':
        groups = {}
        for x in ck['lost']:
            groups.setdefault((x['label'], x['class_id'], x['reason']), []).append(x)
        lost = '; '.join(
            _lc(g[0]['plain_name']) + (f' on {g[0]["pass_name"]}' if k[0] != w['label'] else '')
            + (' (' + ' and '.join(x['estimate'] for x in g) + ')' if g[0]['estimate'] else '')
            + f': {k[2]}' for k, g in groups.items())
        lead = (f'the linear estimate is a {verb} of about '
                f'{_change_words(s, w["linear_change"])} before {_lc(e["plain_name"])}{_est(e)} '
                'is used up, but ' if w['linear_change'] is not None else '')
        return (pre + lead + f'{at} ('
                + ('the linear estimate' if ck.get('at') == 'linear_estimate'
                   else 'the end of the range searched')
                + f'), the re-solved state loses a row it had at the operating point, {lost}; '
                f'so the window is not established beyond the steps of the difference ({big} '
                'either way)')
    if w['linear_change'] is not None:
        t = (f'the linear estimate is a {verb} of about {_change_words(s, w["linear_change"])} '
             f'before {_lc(e["plain_name"])}{_est(e)} is used up, but it does not hold: ')
    else:
        t = (pre + f'the linear estimate uses up no margin within the range searched '
             f'({_range_words(w, s)}), but it does not hold: ')
    if ck.get('law_status'):
        return t + 'the check state is not formed, ' + ck['reason'].split(': ', 1)[-1]
    if ck.get('resolved') == 'NOT_COMPUTED':
        return t + 'the re-solved check state did not finish'
    b = ck.get('between') or []
    if ck.get('first_at_check'):
        t += (f'{_lc(ck["first_at_check"]["plain_name"])}{_est(ck["first_at_check"])} is used '
              'up first in the re-solved state, ')
    if len(b) == 2 and b[0] is not None and b[1] is not None:
        lo, hi = sorted(b)
        t += (f'the margin is used up between about {_change_words(s, lo)} and '
              f'{_change_words(s, hi)}')
    elif len(b) == 2:
        known = b[0] if b[0] is not None else b[1]
        t += (f'the re-solved state at {_change_words(s, known)} does not use it up as the '
              'linear estimate says')
    return t


def _beyond_words(rows, w):
    groups = {}
    for x in rows:
        groups.setdefault((x['label'], x['class_id'], x['words']), []).append(x)
    return '; '.join(
        _lc(g[0]['plain_name']) + (f' on {g[0]["pass_name"]}' if k[0] != w['label'] else '')
        + (' (' + ' and '.join(x['estimate'] for x in g) + ')' if g[0]['estimate'] else '')
        + f' {k[2]}' for k, g in groups.items())


def _tails(w, s):
    """What is not counted for this setting and the margin beside it (one direction)."""
    t = ''
    if w['not_counted']:
        t += (' Not counted for this setting: ' + '; '.join(
            f'{_lc(x["plain_name"])}{_est(x)} ('
            + ('a re-solved state did not finish' if x['status'] == 'FAILED' else
               'the law you entered gives no state within the steps'
               if x['status'] in LAW_CELL_STATUSES else
               'changes within the step: ' + ', '.join(x['changed']))
            + ')' for x in w['not_counted']) + '.')
    if w.get('beside') and w['beside']['within_range']:
        b = w['beside']
        t += (f' Beside it, against a limit the tool computes itself: '
              f'{"raising" if w["direction"] == "raise" else "lowering"} it by about '
              f'{_change_words(s, b["linear_change"])} uses up {_lc(b["plain_name"])}{_est(b)} '
              '(linear estimate).')
    return t


def _note(s, w):
    film = (' (it acts only through friction, which is held here)'
            if w['window_status'] == 'NO_LINK_IN_MODEL' and s['name'] in rr._SPEED_TERM_ONLY
            and w.get('end') in (None, 'friction_held') else '')
    return film, (' One setting at a time, the others held'
                  + (f', {w["friction"]}' if w['friction'] else '') + '.')


def _name(s):
    return s['words'][:1].upper() + s['words'][1:]


def window_sentence(w, s):
    """The plain sentence of one direction (L2: one template per status)."""
    film, note = _note(s, w)
    return (f'{_name(s)} on {w["pass_name"]}: {_clause(w, s)}{film}.' + note + _tails(w, s))


MERGED = ('NO_MARGIN_USED_UP_IN_RANGE', 'NO_LINK_IN_MODEL', 'NOT_ESTABLISHED')


def _pair(wr, wl, s):
    """(body, film note, tails) of the two directions of one setting at one end."""
    film, _ = _note(s, wr)
    same = (wr['window_status'] == wl['window_status'] and wr['window_status'] in MERGED
            and wr['not_counted'] == wl['not_counted']
            and wr.get('only_no_effect') == wl.get('only_no_effect'))
    if same and wr['window_status'] == 'NO_MARGIN_USED_UP_IN_RANGE':
        pre = ('the model links it to the margins, but the change is below what the model '
               'resolves at this point; ' if wr.get('only_no_effect') else '')
        body = (pre + f'it can rise or fall to either end of the range searched '
                f'({_range_words(wr, s)}, {wr["range_from"]}) without using up a margin against '
                'an entered or published limit, checked by one re-solved state at each end')
    elif same:
        body = _clause(wr, s)
    else:
        body = _clause(wr, s) + '; ' + _clause(wl, s)
    wl2 = dict(wl, not_counted=[]) if wl['not_counted'] == wr['not_counted'] else wl
    return body, film, _tails(wr, s) + _tails(wl2, s)


def setting_sentence(wr, wl, s):
    """One sentence per setting: both directions in one when they give the same outcome."""
    _, note = _note(s, wr)
    head = f'{_name(s)} on {wr["pass_name"]}: '
    body, film, tails = _pair(wr, wl, s)
    return head + body + film + '.' + note + tails


def ends_sentence(by_end, settings):
    """The one line of a film setting at several friction ends (SPEC24 package 8): each end
    named in plain words, its own windows after it, never a range over the ends (A2: the ends
    are two model assumptions, not bounds of what the mill does). ``by_end``: ``[(end, w_raise,
    w_lower)]`` in the order of the ends, the case's own first; ``settings``: the setting
    entry of each end."""
    s0 = settings[by_end[0][0]]
    out = f'{_name(s0)} on {by_end[0][1]["pass_name"]}: '
    for i, (end, wr, wl) in enumerate(by_end):
        s = settings[end]
        body, film, tails = _pair(wr, wl, s)
        lead = f'with {END_WORDS[end]}, '
        if i:
            out += ' ' + lead[:1].upper() + lead[1:]
        else:
            out += lead
        out += body + film + (f' ({s["heaters_words"]})' if s.get('heaters_words') else '') \
            + '.' + tails
    return out + ' One setting at a time, the others held.'


# ============================================================================== per pass
def pass_statements(mctx, built):
    """Once per pass: the margins against entered or published limits already outside at the
    operating point, with the settings that would bring each back within (linear estimates,
    not checked) and what ends the same move first; and the rows not counted in any window
    (not assessable at the operating point) with their reasons."""
    out = []
    for ent in built['passes']:
        if ent['status'] != 'COMPUTED':
            continue
        lab = ent['label']
        ws = [w for w in built['windows'] if w['label'] == lab]
        rows = mctx.rows_by_label.get(lab) or {}
        outside = []
        for cid, row in rows.items():
            if row['limit_origin'] not in sc.HEADLINE_ORIGINS:
                continue
            q = {k: v for k, v in quantities(row).items() if k[0] == 'margin' and v[0] < 0}
            if not q:
                continue
            ests = [None if k[1] == 'single' else k[1] for k in q]
            back = []
            for w in ws:
                s = _setting(ent, w['setting'])
                for o in w['already_outside']:
                    if o['class_id'] != cid or o['label'] != lab or o['back_within_at'] is None:
                        continue
                    first = None
                    if w['ending'] is not None and w['linear_change'] is not None \
                            and w['linear_change'] <= o['back_within_at']:
                        first = {'class_id': w['ending']['class_id'],
                                 'plain_name': w['ending']['plain_name'],
                                 'estimate': w['ending']['estimate'],
                                 'linear_change': w['linear_change']}
                    back.append({'setting': w['setting'], 'direction': w['direction'],
                                 'estimate': o['estimate'], 'change': o['back_within_at'],
                                 'steps': list(s['steps']), 'ended_first_by': first,
                                 **({'end': w['end']} if w.get('end') and w['end'] !=
                                    s.get('end') else {})})
            outside.append({'class_id': cid, 'plain_name': row['plain_name'], 'estimates': ests,
                            'margin_fraction': row['margin_fraction'],
                            'limit_origin': row['limit_origin'], 'brought_back_by': back})
        not_counted = [{'class_id': cid, 'plain_name': r['plain_name'],
                        'limit_origin': r['limit_origin'], 'reason': _plain_reason(r)}
                       for cid, r in rows.items() if _status(r) == 'NOT_ASSESSABLE']
        st = {'label': lab, 'pass_name': sc.pass_name(lab, ent['p']['src'],
                                                      ent['p'].get('is_case_pass')),
              'already_outside': outside, 'not_counted': not_counted}
        fe = friction_ends_block(mctx, ent)
        if fe is not None:
            st['friction_ends'] = fe
        st['sentence'] = pass_sentence(st, ent)
        out.append(st)
    return out


def friction_ends_block(mctx, ent):
    """What the friction ends of the pass are and are not (once per pass; None when no film
    setting runs at more than one end)."""
    films = [s for s in ent['settings'] if s['status'] == 'COMPUTED'
             and len(s.get('ends') or []) > 1]
    if not films:
        return None
    lc = ent.get('_law') or {}
    ends = []
    for s in films:                          # the union, in order (the entered law: one more)
        ends += [e for e in s['ends'] if e not in ends]
    out = {'ends': list(ends), 'own_end': ends[0], 'settings': [s['name'] for s in films],
           'law_status': lc.get('status', 'NOT_FORMED'), 'law_reason': lc.get('reason', ''),
           'friction_used': lc.get('friction_used'), 'heat_share': lc.get('heat_share'),
           'heaters_entered': bool(lc.get('heaters')), 'laws': {}}
    sp = next((s for s in ent['settings'] if s['name'] == 'exit_speed'
               and s['status'] == 'COMPUTED'), None)
    u = ent['sub']['pass']['exit_speed_m_s']
    h = (sp['steps_si'][0] if sp else _BY_NAME['exit_speed'].steps[0] * u)
    for end, law in (lc.get('laws') or {}).items():
        out['laws'][end] = dict(law['held'], dmu_du_per_m_s=law_slope(lc, end, u, h),
                                speed_step_m_s=h, law=bproc.OFFSET_FRICTION_LAW)
    if ENTERED_END in ends:
        out['entered_law'] = entered_block(lc, u, h, [s['name'] for s in films
                                                      if ENTERED_END in s['ends']])
    out['sentence'] = friction_ends_sentence(mctx, out)
    return out


def entered_block(lc, u, h, settings):
    """The entered law's end of the pass for the once-per-pass sentence: the law, its
    provenance, its slope at the pass (central difference over the small speed step, when the
    law gives a friction at both sides) and the settings it is run for."""
    ec = lc.get('entered') or {}
    out = {'status': ec.get('status', 'NOT_FORMED'), 'reason': ec.get('reason', ''),
           'law': ec.get('law'), 'settings': settings, 'speed_step_m_s': h,
           'dmu_du_per_m_s': None}
    if out['status'] == 'FORMED':
        a, ra = entered_friction(ec, u + h)
        b, rb = entered_friction(ec, u - h)
        if ra is None and rb is None:
            out['dmu_du_per_m_s'] = (a - b) / (2.0 * h)
        else:
            out['slope_reason'] = (ra or rb)[1]
    return out


def entered_law_words(law):
    """The form and coefficients of an entered law in plain words."""
    if law['form'] == 'plateau_exponential':
        return ('plateau plus exponential against the strip exit speed, e-folding speed '
                f'{sc._g(law["e_folding_speed_m_s"])} m/s, friction at standstill '
                f'{sc._g(law["standstill_excess"])} above the plateau')
    t = f'power law against the strip exit speed, exponent {sc._g(law["exponent"])}'
    if law.get('valid_from_m_s') is not None:
        t += f', used from {sc._g(law["valid_from_m_s"])} m/s'
    return t


def entered_sentence(fe):
    """The words the once-per-pass sentence gains with a law entered (SPEC24 A10 (c) pattern,
    SPEC25 A3 (a)): one more end, the user's own statement with its provenance, not checked by
    the tool; a mill can lie outside every end."""
    e = fe['entered_law']
    law = e.get('law') or {}
    if e['status'] != 'FORMED':
        return (' The law you entered is not shown as an end on this pass: ' + e['reason'] + '.')
    d = e.get('dmu_du_per_m_s')
    slope = ('no slope at this pass: ' + e.get('slope_reason', '') if d is None
             else f'{sc._g(d)} per m/s at this pass')
    return (f' With the law you entered, the exit speed is shown at one more end, "friction '
            f'from the law you entered" ({entered_law_words(law)}; anchored at the friction of '
            f'this pass at its exit speed; {slope}). That law is your statement about the '
            f'mill, from: {law.get("provenance", "")}. The tool does not check it, and the oil '
            'inlet temperature and the work-roll roughness do not act through it. A mill can '
            'lie outside every end, this one included.')


def friction_ends_sentence(mctx, fe):
    """The sentence beside the speed results (A2): the ends are the tool's two assumptions,
    the placeholder law is not fitted, published steel data show another shape, the tool's
    sources hold no such measurement for aluminium in kerosene, so a mill can lie outside both
    ends."""
    trib = mctx.case.get('tribology') or {}
    mu = fe.get('friction_used')
    if fe['law_status'] != 'FORMED':
        return ('The settings that act through the oil film (' + FILM_SETTING_WORDS + ') are '
                'shown with friction as the case has it only: the friction law of the other end '
                'could not be formed (' + (fe['law_reason'] or 'no base state') + ').')
    if trib.get('use_computed_friction'):
        src = ('the load-sharing law you entered' if fe['own_end'] == 'load_sharing_law'
               else 'the tool\'s unfitted placeholder law')
        lead = (f'Friction at this pass comes from {src} ({sc._g(mu)}); how it changes with '
                'speed is not known.')
    else:
        lead = (f'Friction at this pass is your value {sc._g(mu)}; how it changes with speed is '
                'not known.')
    laws = []
    for end in fe['ends']:
        if end == ENTERED_END:
            continue                         # its own words at the end (SPEC25)
        if end == 'friction_held':
            laws.append('"friction does not change with speed"')
        else:
            d = fe['laws'][end]['dmu_du_per_m_s']
            name = ('the tool\'s unfitted placeholder law' if end == 'placeholder_law'
                    else 'the load-sharing law you entered')
            laws.append(f'"friction changes as {name}" ({sc._g(d)} per m/s at this pass)')
    t = (lead + ' The effect of ' + FILM_SETTING_WORDS + ' is shown at '
         + {2: 'two ends', 3: 'three ends'}.get(len(laws), f'{len(laws)} ends')
         + ', each one of the tool\'s '
         'assumptions and not a limit of what the mill does: ' + '; '.join(laws) + '.')
    if fe['heat_share'] == 'OFFSET_FROM_THE_COMPUTED_SHARE':
        t += (' At a law end the strip\'s share of the bite heat follows the tool\'s computed '
              'share in the same way.')
    t += (' The placeholder law is not fitted; published measurements on steel show another '
          'shape (friction falls quickly with speed, then levels off), so a mill can lie outside '
          + ('both ends' if len(laws) == 2 else 'all of them')
          + '; ' + NO_SUCH_MEASUREMENT + '.')
    if fe['heaters_entered'] and fe['heat_share'] != 'HELD_NO_COMPUTED_SHARE':
        t += ' The edge heaters\' heat is not in the computed share, so it is not in this estimate.'
    if fe.get('entered_law'):
        t += entered_sentence(fe)
    return t


def pass_sentence(st, ent):
    parts = []
    for o in st['already_outside']:
        ests = [e for e in o['estimates'] if e]
        t = o['plain_name'] + (' (' + ' and '.join(ests) + ')' if ests else '')
        if o['brought_back_by']:
            bits = []
            for b in o['brought_back_by']:
                s = _setting(ent, b['setting'])
                bit = (f'{"a rise" if b["direction"] == "raise" else "a fall"} of '
                       f'{s["words"]} by about {_change_words(s, b["change"])}'
                       + (f' brings it back within its limit ({b["estimate"]})'
                          if b['estimate'] else ' brings it back within its limit')
                       + f' by the linear estimate from {_steps_words(s)}'
                       + (f' {END_FRICTION[b["end"]]}' if b.get('end') else '')
                       + ', not checked by a re-solved state')
                f = b['ended_first_by']
                if f is not None:
                    bit += (', but the same move first uses up ' + _lc(f['plain_name'])
                            + _est(f) + (', which is at its limit at the operating point'
                                         if f['linear_change'] == 0 else
                                         f' after about {_change_words(s, f["linear_change"])}'))
                bits.append(bit)
            t += ': ' + '; '.join(bits)
        else:
            t += ': no setting of the list brings it back within its limit inside the range ' \
                 'searched (linear estimates)'
        parts.append(t)
    s = f'On {st["pass_name"]}, '
    if parts:
        s += ('margins already outside at the operating point (every window below is among the '
              'other margins). ' + '. '.join(parts) + '.')
    else:
        s += 'no margin against an entered or published limit is outside at the operating point.'
    if st['not_counted']:
        s += (' Not counted in any window, as they are not assessable at the operating point: '
              + '; '.join(f'{_lc(r["plain_name"])}: {r["reason"]}' for r in st['not_counted'])
              + '.')
    if st.get('friction_ends'):
        s += ' ' + st['friction_ends']['sentence']
    return s


def setting_windows(built):
    out = []
    for ent in built['passes']:
        if ent['status'] != 'COMPUTED':
            continue
        for s in ent['settings']:
            if s['status'] != 'COMPUTED':
                out.append({'label': ent['label'], 'setting': s['name'],
                            'sentence': f'{_name(s)}: not available: {s["reason"]}.'})
                continue
            ends = [s.get('end')] + list((s.get('ends') or [])[1:])
            by = {}
            for end in ends:
                ws = {w['direction']: w for w in built['windows']
                      if w['label'] == ent['label'] and w['setting'] == s['name']
                      and w.get('end') == end}
                if 'raise' in ws and 'lower' in ws:
                    by[end] = ws
            own = by[ends[0]]
            line = {'label': ent['label'], 'setting': s['name'],
                    'statuses': [own['raise']['window_status'], own['lower']['window_status']],
                    'already_outside': bool(own['raise']['already_outside'])}
            if len(by) > 1:
                line['ends'] = [e for e in ends if e in by]
                line['statuses_by_end'] = {e: [by[e]['raise']['window_status'],
                                               by[e]['lower']['window_status']]
                                           for e in line['ends']}
                line['flags'] = sorted({f for e in line['ends']
                                        for f in end_setting(ent, s, e).get('flags') or []})
                line['sentence'] = ends_sentence(
                    [(e, by[e]['raise'], by[e]['lower']) for e in line['ends']],
                    {e: end_setting(ent, s, e) for e in line['ends']})
            else:
                line['sentence'] = setting_sentence(own['raise'], own['lower'], s)
            out.append(line)
    return out


# ============================================================================== output
def output(mctx, built, n_states, workers, states):
    mv = moves(mctx, built)
    ps = pass_statements(mctx, built)
    sw = setting_windows(built)
    passes = []
    for ent in built['passes']:
        e = {k: v for k, v in ent.items() if k not in ('p', 'next', 'sub', 'sub_next', 'base')
             and not k.startswith('_')}
        if ent.get('p') is not None:
            e['pass_name'] = sc.route_pass_name(ent['p'])
            e['next_label'] = ent['next']['label'] if ent['next'] is not None else None
        passes.append(e)
    counts = {}
    for c in built['cells']:
        if c['quantity'] == 'margin':
            counts[c['status']] = counts.get(c['status'], 0) + 1
    failed = sorted(k for k, v in states.items() if v.get('status') == 'FAILED')
    cells = [_public(c) for c in built['cells']]
    entered = any(ENTERED_END in (s.get('ends') or []) for ent in built['passes']
                  for s in ent.get('settings') or [])
    out = {'status': STATUS, 'not_supplied': False, 'passes': passes,
           'settings': list(SETTING_NAMES), 'cells': cells, 'moves': mv,
           'pass_statements': ps, 'setting_windows': sw,
           'windows': [_public(w) for w in built['windows']],
           'accuracy': built['accuracy'], 'base_agreement': built['base_agreement'],
           'margin_cell_counts': {k: counts[k] for k in CELL_STATUSES if k in counts},
           'state_count': n_states, 'workers': workers, 'failed_states': failed,
           'tightened': [f'{m}.{n}' for m, n in TIGHTENED],
           'basis': list(BASIS) + ([ENTERED_BASIS] if entered else []),
           'limitations': list(LIMITATIONS) + ([ENTERED_LIMITATION] if entered else []),
           'flags': built['flags'] + ([STATE_FAILED_FLAG] if failed and STATE_FAILED_FLAG
                                      not in built['flags'] else []),
           'sentences': ([p['sentence'] for p in ps] + [m['sentence'] for m in mv]
                         + [x['sentence'] for x in sw])}
    terms = speed_terms(mctx, built)
    if terms:                                # key only then (package 8)
        out['speed_terms'] = terms
        out['sentences'] += [t['sentence'] for t in terms.values()]
    json.dumps(out, allow_nan=False)
    return out


# ============================================================================== speed term
SPEED_TERM_BASIS = (
    'The speed term of the gauge budget from re-solved states (SPEC24 package 8): at each '
    'friction end, the change of the roll force with the exit speed is the sensitivity run\'s '
    'own cell of the roll force against the exit speed (central difference of the re-solved '
    'states at the small step; both steps when not linear), and the gauge change per speed '
    'change at the held setting is that force change over (mill modulus + kiss stiffness - '
    'dF/dh) of the base state (foil_gauge.gauge_sensitivities, the budget\'s own gauge '
    'responses); e_u = (u/h) dh/du. It counts a strain-rate effect only where the rate factor '
    'is applied in the states (use_rate_temperature).')


def _value_cell(built, lab, end, quantity='value'):
    return next((c for c in built['cells'] if c['pass_label'] == lab and c['of_pass'] == lab
                 and c['setting'] == 'exit_speed' and c['class_id'] == 'mill_force'
                 and c['quantity'] == quantity and c.get('end') == end), None)


def speed_terms(mctx, built):
    """``{label: entry}`` for every pass whose exit speed was run: per friction end the roll
    force against the exit speed (the run's own cell) and the speed elasticity of each gauge
    response it gives, with the budget's own elasticity beside and the check that the force
    cell and the roll-force margin cell agree (the two numbers the speed-change row and the
    sensitivity share)."""
    from . import foil_gauge
    out = {}
    for ent in built['passes']:
        if ent['status'] != 'COMPUTED' or not ent.get('base'):
            continue
        s = next((x for x in ent['settings'] if x['name'] == 'exit_speed'
                  and x['status'] == 'COMPUTED'), None)
        if s is None:
            continue
        lab = ent['label']
        g = (ent['base'].get('gauge') or {}).get(lab) or {}
        forces = sc._get(ent.get('_base_state'), 'setup_gauge_forces')
        u, h1 = ent['sub']['pass']['exit_speed_m_s'], ent['sub']['pass']['exit_thickness_m']
        entry = {'label': lab, 'pass_name': sc.pass_name(lab, ent['p']['src'],
                                                         ent['p'].get('is_case_pass')),
                 'exit_speed_m_s': u, 'speed_steps_m_s': list(s['steps_si']),
                 'budget_own_elasticities': {e: (v or {}).get('exit_speed') for e, v in
                                             (g.get('elasticities') or {}).items()},
                 'budget_own_friction_slope_per_m_s': g.get('friction_slope_per_m_s'),
                 'budget_own_law': sc.law_words(mctx.case),
                 'mill_modulus_n_m': g.get('mill_modulus_n_m'),
                 'kiss_stiffness_n_m': dict(g.get('kiss_stiffness_n_m') or {}),
                 'ends': {}, 'basis': SPEED_TERM_BASIS}
        for end in [s.get('end')] + list((s.get('ends') or [])[1:]):
            c = _value_cell(built, lab, end)
            m = _value_cell(built, lab, end, 'margin')
            name = end or 'as_entered'
            e_out = {'end': name, 'words': END_WORDS.get(end, 'as the case has it'),
                     'status': c['status'] if c else 'NOT_FORMED',
                     'reason': (c or {}).get('reason') or '',
                     'dforce_du_n_per_m_s': None, 'elasticities': {}, 'reasons': {}}
            if c and c['status'] in ('LINEAR', 'NONLINEAR'):
                sl = list(c['d_per_unit'])
                e_out['dforce_du_n_per_m_s'] = sl[0]
                e_out['dforce_du_large_step_n_per_m_s'] = sl[1]
                e_out['force_elasticity'] = [x * u / c['base_value'] for x in sl] \
                    if c['base_value'] else None
                for est, k in (g.get('kiss_stiffness_n_m') or {}).items():
                    if k is None or not isinstance(forces, dict) or \
                            forces.get('status') != 'COMPUTED':
                        e_out['reasons'][est] = (g.get('reasons') or {}).get(est) or \
                            'no gauge response of this estimate in the base state'
                        continue
                    try:
                        es = [foil_gauge.gauge_sensitivities(
                            dict(forces['forces'], mu=x), g['mill_modulus_n_m'], k)[
                                'dh_dfriction_m'] * u / h1 for x in sl]
                    except bproc.SECTION_ERRORS as exc:
                        e_out['reasons'][est] = str(exc)
                        continue
                    e_out['elasticities'][est] = es[0] if c['status'] == 'LINEAR' else max(
                        es, key=abs)
                    e_out.setdefault('elasticities_by_step', {})[est] = es
                if m and m['status'] in ('LINEAR', 'NONLINEAR'):
                    # the margin of a maximum moves against the force: the same states, so the
                    # two agree within what the model resolves of the roll force (L13: the
                    # class accuracy, ten times the base-to-tightened difference, per step)
                    lim = abs(m['base_value'] + c['base_value'])
                    tol = ((m['accuracy'] or 0.0) + 4 * sys.float_info.epsilon * lim) \
                        / s['steps_si'][0]
                    d = abs(-m['d_per_unit'][0] - sl[0])
                    e_out['agrees_with_force_margin_cell'] = {
                        'margin_cell_d_per_unit': m['d_per_unit'][0],
                        'difference': d, 'tolerance': tol,
                        'tolerance_from': 'the roll force\'s measured accuracy (L13) plus the '
                                          'rounding of limit minus force, over the small speed '
                                          'step',
                        'status': 'AGREES' if d <= tol else 'DIFFERS'}
            entry['ends'][name] = e_out
        entry['sentence'] = speed_term_sentence(entry)
        out[lab] = entry
    return out


_GAUGE_WORDS = {'gap_open': 'with the gap open',
                'rolls_touch': 'with the work rolls touching outside the strip'}


def speed_term_sentence(entry):
    """The speed term of the gauge budget from the re-solved states, end by end, with the
    budget's own estimate beside (L17: an elasticity below the budget's measured accuracy
    reads "no effect")."""
    def el(x):
        return (sc.NO_EFFECT if abs(x) < sc.ELASTICITY_ACCURACY else sc._g(x))
    parts = []
    for e in entry['ends'].values():
        lead = f'with {e["words"]}, '
        if e['status'] in ('LINEAR', 'NONLINEAR') and e['elasticities']:
            ests = [f'{el(e["elasticities"][k])} {w}' for k, w in _GAUGE_WORDS.items()
                    if k in e['elasticities']]
            f = e['dforce_du_n_per_m_s']
            parts.append(lead + f'the roll force {"falls" if f < 0 else "rises"} by '
                         f'{sc.q(abs(f), "N")} per m/s of exit speed, a gauge elasticity to '
                         'speed of '
                         + ' and '.join(ests)
                         + (' (not linear: the larger of the two steps)'
                            if e['status'] == 'NONLINEAR' else ''))
        elif e['status'] == 'NO_LINK_IN_MODEL':
            parts.append(lead + 'the model has no link from the speed to the roll gap')
        elif e['status'] == 'NO_EFFECT_AT_THIS_POINT':
            parts.append(lead + 'the roll force shows ' + sc.NO_EFFECT)
        elif e['status'] in LAW_CELL_STATUSES:
            parts.append(lead + 'no speed term: ' + (e.get('reason') or 'the law gives no state'))
        else:
            parts.append(lead + 'the speed term is not established (a re-solved state did not '
                                'finish or changed within the step)')
    own = entry.get('budget_own_elasticities') or {}
    beside = [f'{el(own[k])} {w}' for k, w in _GAUGE_WORDS.items() if own.get(k) is not None]
    return (f'Speed term of the gauge budget on {entry["pass_name"]}, from re-solved states: '
            + '; '.join(parts) + '.'
            + (' The budget\'s own estimate from the mean slope of '
               + entry.get('budget_own_law', 'the tool\'s unfitted placeholder law') + ': '
               + ' and '.join(beside) + '.' if beside else ''))


def _public(d):
    return {k: v for k, v in d.items() if not k.startswith('_')}


def all_sentences(sec):
    """Every plain sentence of the block (for the wording tests)."""
    if not isinstance(sec, dict) or sec.get('not_supplied') or sec.get('status') == 'FAILED':
        return []
    return (list(sec.get('sentences') or []) + [c['words'] for c in sec.get('cells') or []])
