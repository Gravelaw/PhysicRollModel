"""Along the coil, part 2 (SPEC25 packages 3 and 4): the roll gap at each speed from thread to
run speed, as if it ran steady there, and the optional bearing oil-film term.

Per pass of ``setup_check.along_coil.passes`` and per friction end of the set-up check's
sensitivity run (``setup_sensitivity.friction_ends(case, 'exit_speed')``: friction held, the
tool's unfitted placeholder law, the load-sharing law when it is entered, the law you entered
under ``tribology.speed_law``), the roll gap is solved again at each speed of a grid from the
thread speed ``u_th`` to the run speed ``u_run`` (``speed_grid``). Each end's friction and the
strip's share of the bite heat are formed by the helpers the sensitivity run uses
(``setup_sensitivity.law_context`` from the pass's own set-up state, then ``end_job`` for each
moved speed), so one place decides what an end is. Each state is quasi-static (L19): no inertia
of strip or rolls, no time; the roll-temperature transient is not here.

Per state, through the engine's bite cache with the pass's own roll-gap model
(``band_width.bite_model_name`` of the set-up state; nominal solves, no sensitivities):

- force, forward slip, torque per work roll, roll and motor power (``mill_limits.
  pass_quantities``), film thickness, film ratio and regime (``band_process.friction_single``);
- heat per width, strip share and strip exit temperature (``band_process.heating_row``, the
  engine's own row; with the computed heat share's offset of SPEC24 package 8 at a law end) and
  the power-balance self-check (``mill_limits.power_balance``);
- the exit gauge at the run screw position for two gauge responses, the gap open and the work
  rolls touching outside the strip (the pass's pointwise kiss stiffness), from
  ``(M + K)(h - h_run) = F(h) - F_run`` [derived in SPEC25 from P4R 5.2, p07: the open gap
  ``M (h - S0) = F(h)`` and the kiss spring ``M (h - S0k) = F(h) + F_k0 - K (h - h_run)`` with the
  run screw positions ``S0``, ``S0k``; the kiss force at run ``F_k0`` cancels], by a verified
  bracket and the Illinois method with the residual checked (L3);
- the screw move that holds the gauge, ``-(F(u) - F_run)/M``;
- the entry tension that holds the gauge at the run screw position (``F(h_run, T) = F_run``,
  same method), with its reel force against the entered reel range.

With friction held speed does not reach the roll gap (the bite has no speed in it): force, slip
and gauge are the same arithmetic at every speed (exact), only power and heat change. At the
run speed every end's friction is the friction the set-up state used (the offset law is formed
as a change, exactly zero there), so every end's run state is the pass's set-up state (L9).

Bearing oil film (package 4, ``along_coil.bearing_oil_film``, off unless entered): the film in
the backup-roll bearings closes the gap as it thickens with speed, ``h = S + P/M - O(V, P)``
[TR-TIE16 EX eq. 3]; it enters as its change from the run state, ``dO = O(V, P) - O(V_run,
P_run)`` (zero at run, L8), so each gauge response gains ``(M + K)(h - h_run) = F(h) - F_run -
M dO(h)``. Two forms: ``saturating`` ``O = a x / (x + b)``, ``x = V / F`` [TR-KUC FT eq. 5, in
SI], and a maker's speed curve times a force modifier [TR-IJCA9 EX], linear between the entered
points and not extrapolated (``OUTSIDE_ENTERED_CURVE``, as the main-drive power curve).

Errors (L6): each pass and each state fails alone; a refused state reads ``BITE_REFUSED`` with
its reason and is never filled from another end or model (L15)."""
import copy
import json
import math
from types import SimpleNamespace

from . import band_process as bproc
from . import coil_course as cc
from . import setup_check as sc
from . import setup_sensitivity as ss

# the speed grid: the thread speed, these fractions of the run speed above it, and the run speed
SPEED_FRACTIONS = (0.1, 0.2, 0.4, 0.6, 0.8)     # [D, SPEC25: analyst choice] (package 3)
PASS_STATUSES = ('COMPUTED', 'NOT_COMPUTED_NEEDS_INPUT', 'NOT_COMPUTED_SPEED_ABOVE_RUN',
                 'NOT_COMPUTED_NO_STATE', 'NOT_A_CHECKED_PASS', 'FAILED')
STATE_STATUSES = ('COMPUTED', 'BITE_REFUSED', 'OUTSIDE_LAW_RANGE', 'FAILED')
GAUGE_STATUSES = ('COMPUTED', 'NOT_APPLICABLE_ROLLS_APART', 'NOT_AVAILABLE', 'NOT_FOUND',
                  'BITE_REFUSED', 'OUTSIDE_ENTERED_CURVE')
TENSION_STATUSES = ('FOUND', 'NOT_ATTAINABLE_BELOW_FLOW_STRESS', 'NOT_ATTAINABLE_ABOVE_ZERO',
                    'SEARCH_REFUSED')
REEL_STATUSES = ('WITHIN_ENTERED_RANGE', 'OUTSIDE_ENTERED_RANGE', 'NO_RANGE_ENTERED')
ESTIMATES = ('gap_open', 'rolls_touch')
# the root-finders (L3): the bracket is widened by these relative steps, doubling, at most
# BRACKET_STEPS times; the root is accepted when its residual is at most RESIDUAL_FRACTION of the
# run force [D, SPEC25: analyst choice; measured on the demo and the test fixture: the Illinois
# method ends at 2e-15 of it or below]
BRACKET_FIRST_STEP = 0.01      # [D, SPEC25: analyst choice]
BRACKET_STEPS = 14              # [D, SPEC25: analyst choice]
RESIDUAL_FRACTION = 1e-7        # [D, SPEC25: analyst choice]
ILLINOIS_ITERATIONS = 80
# a gauge change below this share of the gauge is printed as "the same as at run speed" (L17)
# [D, SPEC25: analyst choice; the residual accepted moves the gauge by less than 1e-7 of it]
GAUGE_RESOLUTION_FRACTION = 1e-6    # [D, SPEC25: analyst choice]
TENSION_NEAR_FLOW_STRESS = 1e-6     # the highest entry tension searched: (1 - this) times it

STEADY_SENTENCE = ('At each speed from thread to run speed the roll gap is solved as if it ran '
                   'steady there (no inertia of strip or rolls).')
HEAD_SENTENCE = ('The states at thread speed keep the run tensions and are read at the run gauge '
                 'or at the run screw position: they are not the gauge of the strip head while '
                 'threading, which is not computed.')
RUN_SENTENCE = ('At the run speed every end gives the pass\'s own set-up state: each end\'s '
                'friction there is the friction the set-up used.')
FILM_NOT_ENTERED = ('The bearing oil film is not included: its coefficients come from a '
                    'kiss-roll speed test or the bearing maker, and none were entered.')
END_WORDS = ss.END_WORDS
ESTIMATE_WORDS = {'gap_open': 'with the gap open',
                  'rolls_touch': 'with the work rolls touching outside the strip'}
MODEL_WORDS = {'experimental_mattress': 'the foil roll-gap model',
               'reduced_half_space': 'the foil roll-gap model (reduced half-space)',
               'hitchcock': 'the sheet roll-gap model'}
STATE_MODEL = {'experimental_mattress': 'mattress', 'reduced_half_space': 'half_space',
               'hitchcock': 'hitchcock'}

BASIS = (
    'Speed states [SPEC25 package 3, the p07 sweep of P4R 5.2 in the engine]: at the thread '
    'speed, at 0.1, 0.2, 0.4, 0.6 and 0.8 of the run speed where above the thread speed, and at '
    'the run speed [D, SPEC25: analyst choice], the roll gap solved as if it ran steady there '
    '(no inertia of strip or rolls, no time), with the run gauges, tensions and flow stress, the '
    'pass\'s own roll-gap model and the run screw position.',
    'Friction at each speed: one state per friction end of the set-up check\'s sensitivity run, '
    'formed by the same helpers (friction held at the friction the set-up used; the placeholder '
    'or load-sharing law by the offset form mu(u) = mu_used + [mu_closure(u) - mu_closure(u_run)] '
    'with the inlet radius, forward slip and mean pressure of the set-up bite held, floored at '
    'the closure\'s valley friction; an entered law anchored at the friction the set-up used); at '
    'a law end the strip\'s share of the bite heat follows the computed share by the same offset '
    'form. With computed friction every end, the case\'s own included, takes its friction from '
    'its law in this way; the friction fixed point is not solved again at each speed.',
    'Gauge at the run screw position [derived in SPEC25 from P4R 5.2, p07]: (M + K)(h - h_run) = '
    'F(h) - F_run, the gap open (K the kiss stiffness you entered, else zero) and with the work '
    'rolls touching outside the strip (K the pass\'s kiss stiffness at the pointwise level of the '
    'roll model); M the mill modulus of the gap mode; F the roll force at the state\'s friction '
    'with the run entry gauge and tensions; a verified bracket, the Illinois method and the '
    'residual checked (at most 1e-7 of the run force) [D, SPEC25: analyst choice].',
    'Two readings of each state, kept apart: held_gauge, the exit gauge held at the run gauge '
    '(the state\'s force, slip, torque, power and heat are all at the run gauge), with the screw '
    'move that holds it, -(F(u) - F_run)/M, the same for both gauge responses in this equation '
    '(the roll contact outside the strip follows the gauge, which is held); and held_screw, the '
    'screw at its run position, each gauge response with the roll force at its own solution. '
    'Where the work rolls touch, the roll contact takes K / (K + S) of the load a screw move adds '
    '(S the strip\'s secant stiffness between the two readings) [derived in SPEC25]. The entry '
    'tension that holds both the gauge and the screw at their run values: F(h_run, T) = F_run, by '
    'the same method, searched from zero to just below the flow stress; its reel force is the '
    'tension times the width and the entry gauge.',
    'Values between the grid speeds are not interpolated in this package. Measured on the test '
    'fixture, a straight line between two grid speeds misses the state solved half way by up to '
    '4.25 % of the force (F2 at 5 m/s, on the steep part just above the speeds the roll gap '
    'refuses at the placeholder end) and 0.0015 of the gauge change; packages 5 to 7 decide '
    'whether they need more points.',
    'Heat and power per state: the engine\'s pass heating row and pass quantities at the state '
    '(roll power 2 T V_r / R with the state\'s own slip; motor power with the entered drive '
    'efficiency, else 1), and the power balance of the mill limits as a self-check.',
    'A state the roll-gap model refuses reads refused with its reason (L-BITE-11: the foil model '
    'stops where the friction reaches the strip\'s shear strength); nothing is taken from another '
    'end or model.',
)
LIMITATIONS = (
    'Each speed state is the roll gap as if it ran steady at that speed: no inertia, no time, no '
    'control acting; the run gauges, tensions and screw position are held, and the flow stress '
    'has no rate or temperature term unless the case enters one.',
    'Friction against speed is not known for this mill: each end is one of the tool\'s '
    'assumptions (or your own statement), and a mill can lie outside all of them.',
)
FILM_BASIS = (
    'Bearing oil film [SPEC25 package 4]: h = S + P/M - O(V, P) [TR-TIE16 EX eq. 3], entered as '
    'its change from the run state dO = O(V, P) - O(V_run, P_run), so (M + K)(h - h_run) = F(h) '
    '- F_run - M dO(h); V the roll surface speed of the state, P the roll force at the solved '
    'gauge. The film thickens with speed and closes the gap [TR-IJCA9 EX].',
)
FILM_FORMS = ('saturating', 'speed_curve_times_force_modifier')
FILM_KEYS = ('form', 'a_m', 'b_m_s_per_n', 'speed_curve', 'force_modifier', 'zeroing_force_n',
             'provenance')
FILM_WHERE = cc.WHERE + '.bearing_oil_film'
FILM_A_MAX_M = 1e-3       # the brief's range of a (0, 1e-3] m
CURVE_POINTS = (2, 20)
ZEROING_TOLERANCE = 1e-9  # the force modifier's factor at the zeroing force must be 1 within this


# ============================================================================== bearing film
def _pos(v):
    return not isinstance(v, bool) and isinstance(v, (int, float)) and math.isfinite(v) and v > 0


def _curve(v, key, xk, yk, words):
    w = f'{FILM_WHERE}.{key}'
    lo, hi = CURVE_POINTS
    if not isinstance(v, list) or not lo <= len(v) <= hi:
        raise ValueError(f'{w} must be a list of {lo} to {hi} points {{{xk}, {yk}}}')
    out = []
    for i, p in enumerate(v):
        if not isinstance(p, dict) or set(p) != {xk, yk}:
            raise ValueError(f'{w}[{i}] must be an object with exactly {xk} and {yk}')
        if not (_pos(p[xk]) and _pos(p[yk])):
            raise ValueError(f'{w}[{i}] must have {xk} and {yk} above zero ({words}; a point of '
                             'zero is refused)')
        out.append({xk: float(p[xk]), yk: float(p[yk])})
    xs = [p[xk] for p in out]
    if any(b <= a for a, b in zip(xs, xs[1:])):
        raise ValueError(f'{w} must have its {xk} increasing from point to point')
    return out


def validate_film(v):
    """``setup_check.along_coil.bearing_oil_film`` (null = off). Strict keys; the keys of the
    other form must be absent or null; messages "setup_check.along_coil.bearing_oil_film.<key>
    must be ..."."""
    if v is None:
        return None
    if not isinstance(v, dict):
        raise ValueError(f'{FILM_WHERE} must be an object or null')
    extra = sorted(set(v) - set(FILM_KEYS))
    if extra:
        raise ValueError(f'{FILM_WHERE} has unknown keys {extra}; allowed: {list(FILM_KEYS)}')
    form = v.get('form')
    if form not in FILM_FORMS:
        raise ValueError(f'{FILM_WHERE}.form must be one of {list(FILM_FORMS)}')
    prov = v.get('provenance')
    if not isinstance(prov, str) or not prov.strip():
        raise ValueError(f'{FILM_WHERE}.provenance must be a non-empty text (where the '
                         'coefficients come from)')
    out = {k: None for k in FILM_KEYS}
    out.update(form=form, provenance=prov)
    own = (('a_m', 'b_m_s_per_n') if form == 'saturating'
           else ('speed_curve', 'force_modifier', 'zeroing_force_n'))
    for k in FILM_KEYS[1:-1]:
        if k not in own and v.get(k) is not None:
            raise ValueError(f'{FILM_WHERE}.{k} must be null for the form {form!r}')
    if form == 'saturating':
        a, b = v.get('a_m'), v.get('b_m_s_per_n')
        if not (_pos(a) and a <= FILM_A_MAX_M):
            raise ValueError(f'{FILM_WHERE}.a_m must be a film above 0 and at most 1e-3 m')
        if not _pos(b):
            raise ValueError(f'{FILM_WHERE}.b_m_s_per_n must be above zero (it divides the '
                             'speed-to-force ratio; zero is refused)')
        out.update(a_m=float(a), b_m_s_per_n=float(b))
        return out
    out['speed_curve'] = _curve(v.get('speed_curve'), 'speed_curve', 'roll_surface_speed_m_s',
                                'film_m', 'the maker\'s speed curve at the zeroing force')
    out['force_modifier'] = _curve(v.get('force_modifier'), 'force_modifier', 'force_n',
                                   'factor', 'the factor on the film against roll force')
    z = v.get('zeroing_force_n')
    if not _pos(z):
        raise ValueError(f'{FILM_WHERE}.zeroing_force_n must be a force above zero')
    out['zeroing_force_n'] = float(z)
    f, st = _interp(out['force_modifier'], 'force_n', 'factor', z)
    if st is not None or abs(f - 1.0) > ZEROING_TOLERANCE:
        raise ValueError(f'{FILM_WHERE}.force_modifier must give the factor 1 at the zeroing '
                         'force (the speed curve is measured there)')
    return out


def _interp(points, xk, yk, x):
    """(y, None) linear between the points, or (None, (lo, hi)) outside them: not extrapolated
    (L10, as ``mill_limits.curve_power``)."""
    xs = [p[xk] for p in points]
    if not xs[0] <= x <= xs[-1]:
        return None, (xs[0], xs[-1])
    for a, b in zip(points, points[1:]):
        if x <= b[xk]:
            t = (x - a[xk]) / (b[xk] - a[xk])
            return a[yk] + t * (b[yk] - a[yk]), None
    return points[-1][yk], None


class OutsideCurve(ValueError):
    """A speed or force outside the entered bearing-film curve (not extrapolated)."""


def film_thickness(film, speed_m_s, force_n):
    """The bearing oil film O(V, P) [m] of the entered form; ``OutsideCurve`` outside the
    entered curve of the curve form."""
    if film['form'] == 'saturating':
        x = speed_m_s / force_n
        return film['a_m'] * x / (x + film['b_m_s_per_n'])
    o, r = _interp(film['speed_curve'], 'roll_surface_speed_m_s', 'film_m', speed_m_s)
    if r is not None:
        raise OutsideCurve(f'the roll surface speed of {sc._g(speed_m_s)} m/s is outside the '
                           f'entered speed curve ({sc._g(r[0])} to {sc._g(r[1])} m/s); the curve '
                           'is not extrapolated')
    f, r = _interp(film['force_modifier'], 'force_n', 'factor', force_n)
    if r is not None:
        raise OutsideCurve(f'the roll force of {sc.q(force_n, "N")} is outside the entered force '
                           f'modifier ({sc.q(r[0], "N")} to {sc.q(r[1], "N")}); it is not '
                           'extrapolated')
    return o * f


def film_change(film, run_speed_m_s, run_force_n):
    """``dO(V, P) = O(V, P) - O(V_run, P_run)``, formed in ONE place (L8): the run state gives
    exactly zero."""
    o_run = film_thickness(film, run_speed_m_s, run_force_n)

    def d(speed_m_s, force_n):
        if speed_m_s == run_speed_m_s and force_n == run_force_n:
            return 0.0
        return film_thickness(film, speed_m_s, force_n) - o_run
    return d


def film_words(film):
    if film['form'] == 'saturating':
        return (f'saturating form, O = a x / (x + b) with x the roll surface speed over the roll '
                f'force, a = {sc.q(film["a_m"], "m")}, b = {sc._g(film["b_m_s_per_n"])} m/s per '
                'N')
    return (f'the speed curve you entered ({len(film["speed_curve"])} points) times the force '
            f'modifier ({len(film["force_modifier"])} points), zeroed at '
            f'{sc.q(film["zeroing_force_n"], "N")}')


# ============================================================================== root-finders
def _illinois(f, a, fa, b, fb, tol_x):
    """A root of ``f`` in the verified bracket [a, b] (fa, fb of opposite sign)."""
    side = 0
    c, fc = a, fa
    for _ in range(ILLINOIS_ITERATIONS):
        c = (a * fb - b * fa) / (fb - fa)
        fc = f(c)
        if fc == 0 or abs(b - a) <= tol_x:
            return c, fc
        if (fc > 0) == (fb > 0):
            b, fb = c, fc
            if side == -1:
                fa /= 2.0
            side = -1
        else:
            a, fa = c, fc
            if side == 1:
                fb /= 2.0
            side = 1
    return c, fc


def solve_gauge(force_of, h_run, f_run, modulus, kiss, h_max, d_film=None):
    """The exit gauge where ``(M + K)(h - h_run) = F(h) - F_run - M dO(h)`` (``force_of(h)`` the
    roll force at exit gauge ``h``, falling with ``h``; ``d_film(force)`` the bearing film change
    at the state's speed, or None). The screw is held at its run position: the result is the
    held-screw reading. Returns ``{'status', 'exit_thickness_m', 'change_fraction', 'force_n'
    (the roll force at the solved gauge, the one its residual is formed with), 'residual_n',
    'reason'}``; a pure function of its arguments (no engine), so the bearing-film tests run it
    on a stated force law."""
    seen = {}

    def r(h):
        F = force_of(h)
        seen[h] = F
        out = (modulus + kiss) * (h - h_run) - (F - f_run)
        if d_film is not None:
            out += modulus * d_film(F)
        return out
    tol = RESIDUAL_FRACTION * f_run
    try:
        r0 = r(h_run)
        if r0 == 0:
            return _gauge_out(h_run, h_run, 0.0, seen[h_run])
        a, fa = h_run, r0
        b = fb = None
        for k in range(BRACKET_STEPS):
            step = BRACKET_FIRST_STEP * 2 ** k
            x = h_run * (1.0 + step) if r0 < 0 else h_run / (1.0 + step)
            if r0 < 0 and x >= h_max:
                x = h_max
            fx = r(x)
            if (fx > 0) != (r0 > 0) or fx == 0:
                b, fb = x, fx
                break
            a, fa = x, fx
            if r0 < 0 and x >= h_max:
                break
        if b is None:
            return {'status': 'NOT_FOUND', 'exit_thickness_m': None, 'change_fraction': None,
                    'reason': ('the gauge would reach the entry gauge of the pass' if r0 < 0
                               else 'no gauge was bracketed down to a hundredth of the run '
                                    'gauge')}
        h, fh = (b, fb) if fb == 0 else _illinois(r, a, fa, b, fb, 1e-15 * h_run)
    except OutsideCurve as exc:
        return {'status': 'OUTSIDE_ENTERED_CURVE', 'exit_thickness_m': None,
                'change_fraction': None, 'reason': str(exc)}
    except ValueError as exc:
        return {'status': 'BITE_REFUSED', 'exit_thickness_m': None, 'change_fraction': None,
                'reason': 'the roll-gap model refuses a gauge of the search',
                'model_message': str(exc)}
    if not abs(fh) <= tol:
        return {'status': 'NOT_FOUND', 'exit_thickness_m': None, 'change_fraction': None,
                'reason': 'the search did not reach its residual', 'residual_n': fh}
    return _gauge_out(h, h_run, fh, seen[h] if h in seen else force_of(h))


def _gauge_out(h, h_run, res, force):
    return {'status': 'COMPUTED', 'exit_thickness_m': h,
            'change_fraction': (h - h_run) / h_run, 'force_n': force, 'residual_n': res,
            'reason': ''}


def solve_tension(force_at, t_run, f_run, y):
    """The entry tension ``T`` with ``F(T) = F_run`` at the run gauge (``force_at(T)`` falls
    with ``T``), searched over [0, y) (L3: bracket verified, residual checked)."""
    tol = RESIDUAL_FRACTION * f_run

    def g(t):
        return force_at(t) - f_run
    try:
        g0 = g(t_run)
        if g0 == 0:
            return {'status': 'FOUND', 'entry_tension_pa': t_run, 'reason': ''}
        top = y * (1.0 - TENSION_NEAR_FLOW_STRESS)
        a, fa, b, fb = t_run, g0, None, None
        for k in range(1, BRACKET_STEPS + 1):
            x = (t_run + (top - t_run) * (1.0 - 0.5 ** k) if g0 > 0
                 else (t_run * 0.5 ** k if k < BRACKET_STEPS else 0.0))
            fx = g(x)
            if (fx > 0) != (g0 > 0) or fx == 0:
                b, fb = x, fx
                break
            a, fa = x, fx
        if b is None and g0 > 0:
            fx = g(top)
            if fx <= 0:
                b, fb = top, fx
        if b is None and g0 < 0:
            fx = g(0.0)
            if fx >= 0:
                b, fb = 0.0, fx
        if b is None:
            if g0 > 0:
                return {'status': 'NOT_ATTAINABLE_BELOW_FLOW_STRESS', 'entry_tension_pa': None,
                        'side': 'flow_stress',
                        'reason': ('the roll force stays above its run value up to an entry '
                                   'tension just below the flow stress')}
            return {'status': 'NOT_ATTAINABLE_ABOVE_ZERO', 'entry_tension_pa': None,
                    'side': 'zero',
                    'reason': ('the roll force stays below its run value down to no entry '
                               'tension')}
        t, ft = (b, fb) if fb == 0 else _illinois(g, a, fa, b, fb, 1e-12 * y)
    except ValueError as exc:
        return {'status': 'SEARCH_REFUSED', 'entry_tension_pa': None,
                'reason': 'the roll-gap model refuses an entry tension of the search',
                'model_message': str(exc)}
    if not abs(ft) <= tol:
        return {'status': 'SEARCH_REFUSED', 'entry_tension_pa': None,
                'reason': 'the search did not reach its residual'}
    return {'status': 'FOUND', 'entry_tension_pa': t, 'reason': ''}


# ============================================================================== grid
def speed_grid(u_th, u_run, refine=False):
    """The speeds of the states, increasing: ``u_th``, the fractions of ``u_run`` above it,
    ``u_run``; ``refine`` adds the midpoints (L18)."""
    us = [u_th] + [f * u_run for f in SPEED_FRACTIONS if f * u_run > u_th] + [u_run]
    us = sorted(set(us))
    if refine:
        us = sorted(set(us) | {(a + b) / 2.0 for a, b in zip(us, us[1:])})
    return us


def interpolate(states, u, key):
    """A value of the states (one end, in speed order) at speed ``u``, linear between the two
    computed states around it; None where either is not computed or ``u`` is outside."""
    def val(s):
        v = s
        for k in key.split('.'):
            v = v.get(k) if isinstance(v, dict) else None
        return v
    for a, b in zip(states, states[1:]):
        if a['exit_speed_m_s'] <= u <= b['exit_speed_m_s']:
            va, vb = val(a), val(b)
            if va is None or vb is None:
                return None
            t = (u - a['exit_speed_m_s']) / (b['exit_speed_m_s'] - a['exit_speed_m_s'])
            return va + t * (vb - va)
    return None


# ============================================================================== one pass
def _force_no_foil_mill_applies(model_name, end, mu, force_n, width_m):
    """The reason a state of a friction-law end is refused, or None (SPEC29 A12). The half-space
    foil model has no friction at which it stops (the mattress model stops where the friction
    reaches the strip's shear strength), so at the low-speed friction of a law it returns forces
    no foil mill applies. Above the top of what builders print, about 6 kN per mm of strip width
    (``thin_gauge.MILL_CAPACITY_N_M``), the state is not used. A held friction is the user's own
    and is never refused here."""
    from . import thin_gauge as tg
    top = tg.MILL_CAPACITY_N_M[1]
    if model_name != 'reduced_half_space' or end == 'friction_held' or force_n / width_m <= top:
        return None
    return (f'{MODEL_WORDS.get(model_name, "the roll-gap model")} refuses the pass at a friction '
            f'of {sc._g(mu)}: it would take {force_n / width_m / 1e6:.3g} kN per mm of strip '
            f'width, more than foil mills are built to apply (about {top / 1e6:.0f} kN/mm)')


def _plain_refusal(model_name, mu, message):
    words = MODEL_WORDS.get(model_name, 'the roll-gap model')
    if 'shear' in message.lower():
        return (f'{words} refuses the pass at a friction of {sc._g(mu)}: the friction reaches '
                'the shear strength of the strip in the roll gap, where the model stops '
                '(sticking friction is not modelled)')
    return f'{words} refuses the pass at a friction of {sc._g(mu)}'


class PassStates:
    """What every state of one pass shares: the pass's friction context, roll-gap model, bite
    cache, mill modulus, kiss stiffness and run state."""

    def __init__(self, case, p, base_state, names):
        from . import band_diagnosis as bd
        from . import band_width as bw
        self.p = p
        sub = sc.sub_case(case, p)
        trib = case.get('tribology')
        if isinstance(trib, dict):
            self.lc = ss.law_context(sub, base_state)
            if self.lc['status'] != 'FORMED':
                raise _NoState(self.lc['reason'])
            self.case = self.lc['case']
        else:
            self.lc = None
            eff = bd.validate_case(sub)
            self.case = eff
        self.trib = self.case.get('tribology')
        bite = base_state.get('bite') if isinstance(base_state, dict) else None
        if self.case['model_options'].get('bite_response_override') is not None:
            raise _NoState('the roll gap of this pass is supplied from outside, so it cannot be '
                           'solved at another speed')
        if not isinstance(bite, dict) or bite.get('separating_force_n') is None:
            raise _NoState('the pass has no roll-gap result at the operating point')
        self.model_name = bw.bite_model_name(SimpleNamespace(flags=bite.get('flags') or [],
                                                             source='derived'))
        self.model = STATE_MODEL[self.model_name]
        self.cache = bd._BiteCache(self.case)
        self.src = dict(self.case['pass'])
        fgc = self.case.get('foil_gauge_control')
        self.gap_mode, self.modulus = sc._modulus(
            fgc, {'stand_mill_modulus_n_m': bd._stand(self.case).mill_modulus_n_m})
        entered_k = (fgc or {}).get('kiss_stiffness_n_m')
        lv, bad, why = sc._stack_levels(base_state)
        self.kiss = {'gap_open': (entered_k if entered_k is not None else 0.0, '')}
        if lv is None:
            self.kiss['rolls_touch'] = (None, why)
        elif 'pointwise' in bad:
            self.kiss['rolls_touch'] = (None, bad['pointwise'])
        else:
            self.kiss['rolls_touch'] = sc._kiss_of(lv['pointwise'])
        self.names = {'gap_open': sc._estimate_names(SimpleNamespace(case=self.case))['gap_open'],
                      'rolls_touch': (ESTIMATE_WORDS['rolls_touch'] + ', '
                                      + names.get('pointwise', 'at the first estimate of the '
                                                  'roll model'))}
        ml_ = self.case.get('mill_limits') or {}
        self.eta = ml_.get('drive_efficiency') or 1.0
        self.reel_range = ml_.get('entry_reel_tension_range_n')
        self.h_run = self.src['exit_thickness_m']
        self.run = self.cache.state(self._q(self.src), self.model)
        self.f_run = self.run['force_n']
        self.v_run = self.src['exit_speed_m_s'] / (1.0 + self.run['forward_slip_fraction'])

    def _q(self, src):
        return bproc.bite_pass(self.case, src)

    def force(self, src, **ov):
        return self.cache.state(self._q(dict(src, **ov)), self.model)['force_n']

    def end_case(self, end, u):
        """The case of one end at exit speed ``u`` (``setup_sensitivity.end_job``)."""
        sp = dict(self.case, **{'pass': dict(self.case['pass'], exit_speed_m_s=u)})
        if self.lc is None:            # no tribology: friction held is the only end
            return {'sub': copy.deepcopy(sp)}, {'friction_coefficient':
                                                sp['pass']['friction_coefficient']}
        return ss.end_job(self.lc, end, sp, ss._BY_NAME['exit_speed'])

    def solve(self, end, u, derive=True, **pass_over):
        """The friction and the roll gap of one end at exit speed ``u``: ``(out, solved)`` with
        ``out`` the state's first keys (``status`` set when the law or the roll gap refuses it,
        ``solved`` then None) and ``solved`` ``{'job', 'sub', 'src', 'trib', 'bite', 'st'}``.
        The ONE place a state's friction and roll gap are formed: the speed states (``state``),
        the heat history of the roll crown (SPEC25 package 6, ``heat``) and the tail estimate
        (SPEC25 package 7, ``coil_tail``) all start here. ``pass_over``: pass values set after
        the end's friction is formed (the tail's entry tension; none for the speed states), so
        the end's friction is the one at speed ``u`` with the run tensions. ``derive`` False
        (the tail): the nominal roll-gap solve only, no derived bite response (``bite`` None),
        so a state is refused only where the roll gap itself refuses it."""
        job, set_ = self.end_case(end, u)
        out = {'exit_speed_m_s': u, 'exit_speed_m_min': u * 60.0}
        if job.get('law_refused'):
            return dict(out, status=job['law_refused']['status'],
                        reason=job['law_refused']['reason']), None
        cs = job['sub']
        if pass_over:
            cs = dict(cs, **{'pass': dict(cs['pass'], **pass_over)})
        src, trib = cs['pass'], cs.get('tribology')
        mu = src['friction_coefficient']
        out['friction_coefficient'] = mu
        if 'law_friction_coefficient' in set_:
            out['law_friction_coefficient'] = set_['law_friction_coefficient']
        q = self._q(src)
        try:
            bite = self.cache.get(q, model=self.model) if derive else None
            st = self.cache.state(q, self.model)
        except ValueError as exc:
            return dict(out, status='BITE_REFUSED',
                        reason=_plain_refusal(self.model_name, mu, str(exc)),
                        model_message=str(exc)), None
        why = _force_no_foil_mill_applies(self.model_name, end, mu, st['force_n'],
                                          src['width_m'])
        if why:
            return dict(out, status='BITE_REFUSED', reason=why, model_message=why), None
        return out, {'job': job, 'sub': cs, 'src': src, 'trib': trib, 'bite': bite, 'st': st}

    def heating(self, solved):
        """``(friction row, heating row)`` of a solved state (``solve``): the engine's pass
        heating row at the state, with the computed heat share's offset at a law end; ``(None,
        None)`` without the oil inputs, the heating row ``{'rejected': reason}`` when the heating
        refuses it."""
        cs, src, trib, bite, job = (solved[k] for k in ('sub', 'src', 'trib', 'bite', 'job'))
        if not isinstance(trib, dict):
            return None, None
        fr = bproc.friction_single(cs, src, trib, self.cache, op_bite=bite)
        e, nu = cs['stand']['roll_youngs_modulus_pa'], cs['stand']['roll_poisson_ratio']
        hs = self.cache.state_for(bite) if bproc.is_half_space(bite) else None
        kw = ({'heat_share_anchor': job['heat_share_anchor']}
              if job.get('heat_share_anchor') is not None else {})
        try:
            heat = bproc.heating_row(cs, src, bite, trib, cs['model_options']['cells'], e,
                                     nu, hs, fr, **kw)
        except ValueError as exc:
            heat = {'rejected': str(exc)}
        return fr, heat

    def heat(self, end, u):
        """The bite heat of one end at exit speed ``u`` for the roll-temperature transient
        (SPEC25 package 6): the state's roll force (at the run gauge, the reading "if the gauge is
        held at the run gauge"), its heating row and the heat per width and roll share the width
        section takes from it (``band_width.thermal_heat_inputs``, the ONE place). ``status``
        ``COMPUTED``, the state's refusal, or ``HEAT_NOT_AVAILABLE`` with its reason."""
        from . import band_width as bw
        out, solved = self.solve(end, u)
        if solved is None:
            return out
        out.update(force_n=solved['st']['force_n'])
        _, heat = self.heating(solved)
        if heat is None or heat.get('rejected'):
            return dict(out, status='HEAT_NOT_AVAILABLE',
                        reason=('needs the oil inputs (tribology)' if heat is None
                                else heat['rejected']))
        fraction, fbasis, q, hbasis, _ = bw.thermal_heat_inputs(
            self.case['width_model'], solved['trib'], heat)
        out.update(status='COMPUTED', bite_heat_per_width_w_m=q,
                   roll_heat_fraction_per_roll=fraction, roll_heat_fraction_basis=fbasis,
                   bite_heat_basis=hbasis, strip_heat_fraction=heat['strip_heat_fraction'],
                   flags=([ss.HEATERS_FLAG] if solved['job'].get('heat_share_anchor')
                          is not None and self.lc.get('heaters') else []))
        if heat.get('strip_heat_fraction_offset_status'):
            out['strip_heat_fraction_offset_status'] = heat['strip_heat_fraction_offset_status']
        return out

    def state(self, end, u, film=None):
        out, solved = self.solve(end, u)
        if solved is None:
            return out
        cs, src, bite, st = (solved[k] for k in ('sub', 'src', 'bite', 'st'))
        job = solved['job']
        from . import mill_limits as ml
        qty, qflags = ml.pass_quantities(cs, src, st, self.eta)
        out.update(status='COMPUTED', force_n=st['force_n'],
                   forward_slip_fraction=st['forward_slip_fraction'],
                   torque_per_work_roll_nm=qty['torque_per_work_roll_nm'],
                   roll_surface_speed_m_s=qty['roll_surface_speed_m_s'],
                   roll_mechanical_power_w=qty['roll_mechanical_power_w'],
                   motor_power_w=qty['motor_power_w'], flags=list(qflags))
        fr, heat = self.heating(solved)
        if fr is not None:
            out.update(film_thickness_m=fr.get('film_thickness_m'),
                       film_ratio=fr.get('film_ratio'), regime=fr.get('regime'),
                       closure_friction_coefficient=fr.get('computed_friction_coefficient'))
        if heat is None or heat.get('rejected'):
            out['heat_status'] = 'NOT_AVAILABLE'
            out['heat_reason'] = ('needs the oil inputs (tribology)' if heat is None
                                  else heat['rejected'])
        else:
            out.update(heat_status='COMPUTED',
                       bite_heat_per_width_w_m=heat['bite_heat_per_width_w_m'],
                       strip_heat_fraction=heat['strip_heat_fraction'],
                       strip_exit_temperature_k=heat['exit_temperature_k'],
                       strip_temperature_rise_k=heat['strip_temperature_rise_k'])
            if heat.get('strip_heat_fraction_offset_status'):
                out['strip_heat_fraction_offset_status'] = heat[
                    'strip_heat_fraction_offset_status']
                if job.get('heat_share_anchor') is not None and self.lc.get('heaters'):
                    out['flags'].append(ss.HEATERS_FLAG)
        out['power_balance_status'] = ml.power_balance(cs, src, qty, heat)['status']
        # two readings of one state (never mixed): the gauge held at the run gauge (the force,
        # slip, torque, power and heat above are all at the run exit gauge), and the screw held
        # at its run position (each gauge response with the roll force at its own solution)
        move = ((self.f_run - st['force_n']) / self.modulus + 0.0 if self.modulus > 0
                else None)          # -(F(u) - F_run)/M, never a minus zero
        out['held_gauge'] = {
            'force_n': st['force_n'],
            'screw_move_m': {e: (move if self.kiss[e][0] is not None
                                 and not (e == 'rolls_touch' and self.kiss[e][0] == 0)
                                 else None) for e in ESTIMATES}}
        out['held_screw'] = self._gauges(src, st)
        for e, g in out['held_screw'].items():
            g['roll_contact_share_of_a_screw_move'] = _contact_share(
                g, self.kiss[e][0], st['force_n'], self.h_run)
        if film is not None:
            out['held_screw_with_bearing_film'] = self._gauges(src, st, film)
            # holding the gauge with the film, h = S + P/M - O: the screw also takes the film's
            # change, dS = -(F(u) - F_run)/M + dO (None outside the entered curve)
            v = src['exit_speed_m_s'] / (1.0 + st['forward_slip_fraction'])
            try:
                d_o = film_change(film, self.v_run, self.f_run)(v, st['force_n'])
            except OutsideCurve:
                d_o = None
            out['held_gauge']['screw_move_with_bearing_film_m'] = (
                None if move is None or d_o is None else move + d_o)
        out['entry_tension_to_hold_gauge_and_screw'] = self._tension(src, st)
        return out

    def _gauges(self, src, st, film=None):
        d_film = None
        if film is not None:
            try:
                d = film_change(film, self.v_run, self.f_run)
            except OutsideCurve as exc:
                return {e: {'status': 'OUTSIDE_ENTERED_CURVE', 'exit_thickness_m': None,
                            'change_fraction': None, 'reason': f'at the run state {exc}'}
                        for e in ESTIMATES}
            v = src['exit_speed_m_s'] / (1.0 + st['forward_slip_fraction'])
            d_film = (lambda F, v=v, d=d: d(v, F))
        out = {}
        for e in ESTIMATES:
            k, why = self.kiss[e]
            if k is None:
                out[e] = {'status': 'NOT_AVAILABLE', 'exit_thickness_m': None,
                          'change_fraction': None, 'reason': why}
            elif e == 'rolls_touch' and k == 0:
                out[e] = {'status': 'NOT_APPLICABLE_ROLLS_APART', 'exit_thickness_m': None,
                          'change_fraction': None,
                          'reason': 'the work rolls do not touch outside the strip on this pass'}
            else:
                out[e] = solve_gauge(lambda h: self.force(src, exit_thickness_m=h), self.h_run,
                                     self.f_run, self.modulus, k,
                                     src['entry_thickness_m'] * (1.0 - 1e-6), d_film)
            out[e]['kiss_stiffness_n_m'] = k
        return out

    def _tension(self, src, st):
        y = src['mean_flow_stress_pa']
        out = solve_tension(lambda t: self.force(src, entry_tension_pa=t),
                            src['entry_tension_pa'], self.f_run, y)
        t = out.get('entry_tension_pa')
        if t is not None:
            f = t * self.case['pass']['width_m'] * src['entry_thickness_m']
            out['entry_tension_change_fraction'] = (t - src['entry_tension_pa']) / \
                src['entry_tension_pa'] if src['entry_tension_pa'] else None
            out['entry_reel_force_n'] = f
            if self.reel_range is None:
                out['reel_status'] = 'NO_RANGE_ENTERED'
            else:
                lo, hi = self.reel_range
                out['reel_status'] = ('WITHIN_ENTERED_RANGE' if lo <= f <= hi
                                      else 'OUTSIDE_ENTERED_RANGE')
                out['entry_reel_tension_range_n'] = list(self.reel_range)
        out['sentence'] = tension_sentence(out, src['entry_tension_pa'])
        return out


HOLD_BOTH = 'hold both the gauge and the screw at their run values'
TENSION_HEADS = {
    'NOT_ATTAINABLE_BELOW_FLOW_STRESS': f'No entry tension below the flow stress would {HOLD_BOTH}',
    'NOT_ATTAINABLE_ABOVE_ZERO': f'No entry tension above zero would {HOLD_BOTH}',
    'SEARCH_REFUSED': f'The entry tension that would {HOLD_BOTH} is not found'}
REEL_RANGE_WORDS = {'WITHIN_ENTERED_RANGE': 'within the unwind tension range you entered',
                    'OUTSIDE_ENTERED_RANGE': 'outside the unwind tension range you entered',
                    'NO_RANGE_ENTERED': 'not compared: no unwind tension range is entered'}


def tension_sentence(t, t_run):
    """The plain sentence of the entry tension that would hold both the gauge and the screw
    at their run values, one per status of ``TENSION_STATUSES`` (SPEC25 package 8 review)."""
    st = t.get('status')
    if st != 'FOUND':
        why = t.get('reason') or ''
        return TENSION_HEADS.get(st, f'The entry tension that would {HOLD_BOTH} is not '
                                     'computed') + (f': {why}.' if why else '.')
    ch = t.get('entry_tension_change_fraction')
    out = f'An entry tension of {sc.q(t["entry_tension_pa"], "Pa")}'
    if ch is not None:
        out += (' (the run value)' if ch == 0 else
                f' ({"+" if ch > 0 else "-"}{sc.q(abs(ch), "fraction")} against the run\'s '
                f'{sc.q(t_run, "Pa")})')
    out += f' would {HOLD_BOTH}'
    if t.get('entry_reel_force_n') is not None:
        out += f'; its reel force of {sc.q(t["entry_reel_force_n"], "N")} is '
        rs = t.get('reel_status')
        out += REEL_RANGE_WORDS.get(rs, 'not compared with a range')
        if rs in ('WITHIN_ENTERED_RANGE', 'OUTSIDE_ENTERED_RANGE') and \
                t.get('entry_reel_tension_range_n'):
            lo, hi = t['entry_reel_tension_range_n']
            out += f' ({sc.q(lo, "N")} to {sc.q(hi, "N")})'
    return out + '.'


def _contact_share(g, kiss, f_held, h_run):
    """Of the load a screw move adds to the stack at this state, the share the roll contact
    outside the strip takes, K / (K + S), with S the strip's secant stiffness between the run
    gauge (force at the held gauge) and this response's held-screw solution [derived in SPEC25
    from the gauge equation]; None without a change of gauge or a kiss stiffness."""
    if g.get('status') != 'COMPUTED' or not kiss or g['exit_thickness_m'] == h_run:
        return None if g.get('status') != 'COMPUTED' or g['exit_thickness_m'] == h_run else 0.0
    stiff = (f_held - g['force_n']) / (g['exit_thickness_m'] - h_run)
    return kiss / (kiss + stiff) if kiss + stiff > 0 else None


class _NoState(ValueError):
    """The pass has no state to start from (its own words)."""


def pass_ends(case, ps):
    """The friction ends of one pass's states (the ONE rule; the speed states and the tail
    estimate read it): every end of the sensitivity run's exit speed, friction held alone
    without the oil inputs."""
    return ['friction_held'] if ps.lc is None else ss.friction_ends(case, 'exit_speed')


def pass_states(case, p, base_state, names, u_th, u_run, film=None, refine=False):
    """``speed_states`` of one pass: every end at every speed of the grid."""
    name = sc.pass_name(p['label'], p['src'], p.get('is_case_pass'))
    try:
        ps = PassStates(case, p, base_state, names)
    except _NoState as exc:
        return _not('NOT_COMPUTED_NO_STATE', f'The speed states of {name} are not computed: '
                    f'{exc}.')
    ends = pass_ends(case, ps)
    speeds = speed_grid(u_th, u_run, refine)
    states = {e: [ps.state(e, u, film) for u in speeds] for e in ends}
    out = {'status': 'COMPUTED', 'label': p['label'], 'pass_name': name,
           'thread_speed_m_s': u_th, 'run_speed_m_s': u_run, 'speeds_m_s': speeds,
           'bite_model': ps.model_name, 'gap_mode': ps.gap_mode,
           'held_gauge_words': HELD_GAUGE_WORDS,
           'held_screw_words': HELD_SCREW_WORDS[ps.gap_mode],
           'mill_modulus_n_m': ps.modulus,
           'kiss_stiffness_n_m': {e: ps.kiss[e][0] for e in ESTIMATES},
           'estimate_names': dict(ps.names),
           'run_state': {'force_n': ps.f_run, 'forward_slip_fraction':
                         ps.run['forward_slip_fraction'], 'exit_thickness_m': ps.h_run,
                         'entry_tension_pa': ps.src['entry_tension_pa'],
                         'friction_coefficient': ps.src['friction_coefficient'],
                         'roll_surface_speed_m_s': ps.v_run},
           'ends': list(ends), 'end_words': {e: END_WORDS[e] for e in ends},
           'states': states,
           'state_count': sum(1 for e in ends for s in states[e]
                              if s['status'] in ('COMPUTED', 'BITE_REFUSED')),
           'roll_gap_solves': len(ps.cache.store),
           'bearing_film': 'ENTERED' if film is not None else 'NOT_ENTERED',
           'basis': list(BASIS) + (list(FILM_BASIS) if film is not None else []),
           'limitations': list(LIMITATIONS)}
    if ps.lc is not None and ps.lc.get('entered'):
        out['entered_law'] = {'status': ps.lc['entered'].get('status'),
                              'provenance': ps.lc['entered']['law'].get('provenance')}
    out['sentences'] = _sentences(out, name, film)
    return out


def _not(status, sentence, **extra):
    return dict({'status': status, 'sentence': sentence, 'sentences': [sentence]}, **extra)


# ============================================================================== words
HELD_GAUGE_WORDS = 'if the gauge is held at the run gauge'
HELD_SCREW_WORDS = {'position': 'if the screw stays at its run position',
                    'supplied_modulus': ('if the screw stays at its run position (with the mill '
                                         'modulus you entered)'),
                    'constant_force': 'if the roll force is held at its run value'}


def change_words(c):
    if c is None:
        return 'not computed'
    if abs(c) < GAUGE_RESOLUTION_FRACTION:
        return 'the same as at run speed'
    return f'{sc.q(abs(c), "fraction")} {"thicker" if c > 0 else "thinner"}'


def move_words(m, h_run):
    """A screw move of the held-gauge reading in plain words (a negative move closes the
    gap: h = S + F/M)."""
    if m is None:
        return 'no screw move (the roll force is held)'
    if abs(m) < GAUGE_RESOLUTION_FRACTION * h_run:
        return 'no screw move'
    return f'the screw {"closes" if m < 0 else "opens"} the gap by {sc.q(abs(m), "m")}'


def screw_cell(g):
    """One held-screw gauge response: the gauge change and the roll force at that gauge."""
    if g.get('status') == 'COMPUTED':
        return f'{change_words(g["change_fraction"])}, roll force {sc.q(g["force_n"], "N")}'
    if g.get('status') == 'NOT_APPLICABLE_ROLLS_APART':
        return 'the work rolls do not touch outside the strip'
    return 'not computed'


def _screw_clause(g, names):
    parts = []
    for e in ESTIMATES:
        x = g[e]
        if x['status'] == 'COMPUTED':
            parts.append(f'{change_words(x["change_fraction"])} {names[e]} (roll force '
                         f'{sc.q(x["force_n"], "N")})')
        elif x['status'] == 'NOT_APPLICABLE_ROLLS_APART':
            parts.append('the work rolls do not touch outside the strip, so there is no second '
                         'response')
        else:
            parts.append(f'not computed {names[e]} ({x["reason"]})')
    return ' and '.join(parts)


def _gauge_clause(x, h_run):
    m = x['held_gauge']['screw_move_m']['gap_open']
    return (f'{HELD_GAUGE_WORDS}, the roll force would be {sc.q(x["held_gauge"]["force_n"], "N")} '
            f'and {move_words(m, h_run).replace("the screw closes", "the screw would close")}'
            .replace('the screw opens', 'the screw would open'))


def state_sentence(x, o, lead):
    """One computed state in both readings, each with its label (never one number of each in
    one clause)."""
    h_run = o['run_state']['exit_thickness_m']
    return (f'{lead} (friction {sc._g(x["friction_coefficient"])}): {_gauge_clause(x, h_run)}; '
            f'{o["held_screw_words"]}, as if the roll gap ran steady at that speed, the exit '
            f'gauge would be {_screw_clause(x["held_screw"], o["estimate_names"])}.')


def _ends_sentence(ss_out):
    ends = ss_out['ends']
    words = [f'"{END_WORDS[e]}"' for e in ends]
    listed = cc._join(words)
    t = (f'Friction against speed is not known for this mill: the values are shown for {listed}'
         + (', each one of the tool\'s assumptions and not a limit of what the mill does, so a '
            'mill can lie outside all of them.' if len(ends) > 1 else
            ', one of the tool\'s assumptions and not a limit of what the mill does; with the oil '
            'inputs entered (tribology) the tool\'s placeholder law is shown beside it.'))
    el = ss_out.get('entered_law')
    if el:
        t += (' "Friction from the law you entered" is your statement about the mill, from: '
              f'{el.get("provenance") or ""}; the tool does not check it, and the mill can lie '
              'outside it too.')
    return t


def held_end_sentence(o):
    """The friction-held end in one sentence: speed does not reach the roll gap, so both
    readings give the run state at every speed (None when a state of that end is not
    computed)."""
    xs = o['states'].get('friction_held') or []
    if not xs or any(x['status'] != 'COMPUTED' for x in xs):
        return None
    x = xs[-1]
    return (f'With friction held, speed does not reach the roll gap: the same state at every '
            f'speed from {cc.speed_words(xs[0]["exit_speed_m_s"])} to '
            f'{cc.speed_words(x["exit_speed_m_s"])} (friction {sc._g(x["friction_coefficient"])}, '
            f'roll force {sc.q(x["force_n"], "N")}): whether the gauge or the screw is held, '
            'the gauge, the screw and the roll force stay at their run values; only the power and '
            'the heat change.')


def screw_move_sentence(o):
    """What the largest screw move of the held-gauge reading is and is not (once per pass):
    the gap-open arithmetic, the same for both responses in the equation solved, the roll
    contact's share where the work rolls touch, not a set-up value."""
    best = None
    for e in o['ends']:
        for x in o['states'][e]:
            m = ((x.get('held_gauge') or {}).get('screw_move_m') or {}).get('gap_open')
            if x['status'] == 'COMPUTED' and m is not None and (
                    best is None or abs(m) > abs(best[1])):
                best = (x, m)
    if best is None or abs(best[1]) < GAUGE_RESOLUTION_FRACTION * o['run_state'][
            'exit_thickness_m']:
        return None
    x, m = best
    d_f = x['held_gauge']['force_n'] - o['run_state']['force_n']
    t = (f'The screw moves are those of the reading "{HELD_GAUGE_WORDS}": the largest, '
         f'{sc.q(abs(m), "m")} at {cc.speed_words(x["exit_speed_m_s"])}, is the force change of '
         f'{sc.q(abs(d_f), "N")} over the mill modulus of {sc.q(o["mill_modulus_n_m"], "N/m")}, '
         'and the gauge equation gives the same move with the work rolls touching, since it ties '
         'their contact outside the strip to the gauge, which is held.')
    share = (x['held_screw'].get('rolls_touch') or {}).get('roll_contact_share_of_a_screw_move')
    if share:
        t += (f' With the work rolls touching, that contact takes about {sc.q(share, "fraction")} '
              'of the load a screw move adds at this state and the strip the rest, so a screw '
              'move moves that gauge less than with the gap open.')
    return t + (' It rests on the friction of this end, which is not fitted to a mill: it is not '
                'a set-up value.')


def _sentences(o, name, film):
    out = [f'{name}: {STEADY_SENTENCE}', _ends_sentence(o)]
    for e in o['ends']:
        sts = o['states'][e]
        s0 = sts[0]
        lead = (f'At thread speed, {cc.speed_words(s0["exit_speed_m_s"])}, with '
                f'{END_WORDS[e]}')
        first = s0 if s0['status'] == 'COMPUTED' else next(
            (s for s in sts if s['status'] == 'COMPUTED'), None)
        held = held_end_sentence(o) if e == 'friction_held' else None
        if held is not None:
            out.append(held)           # one sentence: the same state at every speed
        elif s0['status'] == 'COMPUTED':
            out.append(state_sentence(s0, o, lead))
        else:
            t = f'{lead}: not computed: {s0.get("reason", "")}.'
            if first is not None and first is not sts[-1]:
                t += ' ' + state_sentence(
                    first, o, f'The lowest speed with a state at this end is '
                              f'{cc.speed_words(first["exit_speed_m_s"])}')
            out.append(t)
        if film is not None and first is not None and first.get('held_screw_with_bearing_film'):
            mv = first['held_gauge'].get('screw_move_with_bearing_film_m')
            out.append(
                f'With the bearing oil film you entered, at '
                f'{cc.speed_words(first["exit_speed_m_s"])} and the same end: '
                f'{o["held_screw_words"]}, the exit gauge would be '
                f'{_screw_clause(first["held_screw_with_bearing_film"], o["estimate_names"])}'
                + ('' if mv is None else
                   f'; {HELD_GAUGE_WORDS}, '
                   f'{move_words(mv, o["run_state"]["exit_thickness_m"])} with the film')
                + '.')
    t = screw_move_sentence(o)
    if t:
        out.append(t)
    out.append(HEAD_SENTENCE)
    out.append(RUN_SENTENCE)
    return out


def _with_waits(st, ctx, label):
    """SPEC30 package 6 (added keys, only for a pass that enters after a wait entered in
    ``setup_check.between_passes``): each state's strip exit temperature shifted by the pass's
    offset (the rise does not read the entry temperature)."""
    off = (getattr(ctx, 'temperature_offset_k', None) or {}).get(label)
    if off is None or st.get('status') != 'COMPUTED':
        return
    st['entry_temperature_offset_k'] = off
    for rows in st['states'].values():
        for x in rows:
            if x.get('strip_exit_temperature_k') is not None:
                x['strip_exit_temperature_with_waits_k'] = x['strip_exit_temperature_k'] + off


# ============================================================================== block
def add_to_block(block, case, checked, ctx):
    """Add ``speed_states`` beside ``timeline`` to every pass of the along-coil block (in
    place). ``ctx``: the set-up table's context (``setup_check._Ctx``, the main result and the
    per-pass states), or None when the table did not finish."""
    ac = (case.get('setup_check') or {}).get('along_coil') or {}
    film = ac.get('bearing_oil_film')
    by_label = {p['label']: p for p in checked or []}
    u_th = ac.get('thread_speed_m_s')
    for lab, ent in (block.get('passes') or {}).items():
        p = by_label.get(lab)
        name = ent['pass_name']
        try:
            if p is None:
                st = _not('NOT_A_CHECKED_PASS', f'{name} is not a checked pass, so it has no '
                          'speed states.')
            elif u_th is None:
                st = _not('NOT_COMPUTED_NEEDS_INPUT', f'The speed states of {name} are not '
                          f'computed: they need {cc.NAMES["thread_speed_m_s"]} '
                          f'({cc.WHERE}.thread_speed_m_s).',
                          missing=[{'key': f'{cc.WHERE}.thread_speed_m_s',
                                    'name': cc.NAMES['thread_speed_m_s']}])
            else:
                u_run = cc._run_speed(case, p)
                base, why = (None, 'the set-up table did not finish') if ctx is None else \
                    sc._state_of(ctx, p)
                if not u_th < u_run:
                    st = _not('NOT_COMPUTED_SPEED_ABOVE_RUN', f'The speed states of {name} are '
                              f'not computed: the thread speed of {cc.speed_words(u_th)} is not '
                              f'below its run speed of {cc.speed_words(u_run)}.')
                elif base is None:
                    why = ('the pass is not computed on its own (setup_check.per_pass does not '
                           'select it)' if why == 'NOT_SELECTED' else why)
                    st = _not('NOT_COMPUTED_NO_STATE', f'The speed states of {name} are not '
                              f'computed: {why}.')
                else:
                    st = pass_states(case, p, base, sc._level_words(ctx, p), u_th, u_run, film)
                    _with_waits(st, ctx, lab)
        except bproc.SECTION_ERRORS as exc:
            st = dict(bproc.failed(f'{cc.WHERE} speed states of {name}', exc), sentences=[],
                      sentence='')
        ent['speed_states'] = st
        block['sentences'] = list(block.get('sentences') or []) + list(st.get('sentences') or [])
    block['sentences'].append(FILM_NOT_ENTERED if film is None else (
        f'The bearing oil film is included as a second gauge at every speed state: '
        f'{film_words(film)}; from: {film["provenance"]}. Its coefficients are yours; the tool '
        'does not check them.'))
    block['bearing_film_sentence'] = block['sentences'][-1]
    json.dumps(block, allow_nan=False)
    return block


def all_sentences(block):
    out = []
    for p in (block or {}).get('passes', {}).values():
        out += (p.get('speed_states') or {}).get('sentences') or []
    return out
