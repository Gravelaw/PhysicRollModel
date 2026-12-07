"""Check runs of docs/research/band-screening-2026-11/thin-foil-lowest-gauge.md (Part 4).

Read-only on the repository: imports ``physicroll`` and calls the two foil roll-gap models
directly with the inputs printed below. It writes nothing but its own output (redirect stdout to
``lg_checks.out`` beside this file).

Run from the repository root, one section at a time or all of them:

    PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 python3.12 \
        docs/dev/gap-implementation/prototypes/thin-foil-lowest-gauge/lg_checks.py [section ...]

Sections: commit formulas mattress halfspace doubled bounds bounds2 film

Nothing here is a prediction for a mill. Every number printed is MODEL OUTPUT for the stated
inputs, or a published formula evaluated for stated inputs. The sections ``mattress``,
``halfspace`` and ``doubled`` lower one constant IN THE MEMORY OF THIS PROCESS ONLY (the 8 um
exit-gauge guard of the roll-gap models, ``foil_bite.BITE_MIN_EXIT_THICKNESS_M``) to see what the
equations do below the guard, and restore it. That is a probe of the equations, not a result the
tool gives. Nothing on disk changes.

Mill of the runs: the battery-foil demo (scenarios/band_diagnosis_battery_foil.json): work roll
radius 0.135 m, steel rolls (210 GPa, 0.3). Strip: mean flow stress 185 MPa, entry / exit tension
38 / 42 MPa (the scenario's own values for its thinnest row, as in tf_checks.py). Width 1 m, so
the force is per metre of width. Doubled rows: ONE strip of twice the gauge (an assumption; no
sheet-to-sheet model), at 185 MPa and at 150 MPa (the value the earlier note used for a doubled
packaging pass).
"""
import json
import math
import signal
import subprocess
import sys
import time

from physicroll import chatter
from physicroll import foil_bite as fb
from physicroll import halfspace_bite as hs

SCENARIO = 'scenarios/band_diagnosis_battery_foil.json'
RADIUS = 0.135
Y_HARD, Y_SOFTER = 185e6, 150e6
TB, TF = 38e6, 42e6
REDUCTIONS = (0.30, 0.40, 0.50)
FRICTIONS = (0.01, 0.02, 0.03, 0.05)
# exit gauges of the single-sheet scan, descending, in um
SCAN_UM = (20, 18, 16, 14, 13, 12, 11, 10, 9, 8, 7.5, 7, 6.5, 6, 5.5, 5, 4.5, 4, 3.5, 3, 2.5, 2,
           1.5, 1)
# doubled packs as one strip: exit gauge per sheet in um -> strip exit = twice that
PACKS_UM = (7, 6.5, 6, 5.5, 5, 4.5, 4, 3.5, 3)
PACK_REDUCTIONS = (0.30, 0.40, 0.50, 0.60)
PROBE_FLOOR_M = 5e-7
HS_TIME_LIMIT_S = 120


class _Timeout(Exception):
    pass


def _alarm(signum, frame):
    raise _Timeout()


def head(title):
    print()
    print('== ' + title)
    sys.stdout.flush()


def commit():
    head('commit')
    rev = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(['git', 'status', '--porcelain', '--', 'physicroll', 'scenarios'],
                           capture_output=True, text=True).stdout.strip()
    print('  repository commit:', rev)
    print('  uncommitted changes under physicroll/ or scenarios/:', dirty or 'none')
    print('  guards read from the code: chatter.BITE_MIN_EXIT_THICKNESS_M = %g m, '
          'chatter.HITCHCOCK_MIN_EXIT_THICKNESS_M = %g m, chatter.BITE_MAX_REDUCTION = %g, '
          'foil_bite.EXTENDED_GAUGE_M = %g m'
          % (chatter.BITE_MIN_EXIT_THICKNESS_M, chatter.HITCHCOCK_MIN_EXIT_THICKNESS_M,
             chatter.BITE_MAX_REDUCTION, fb.EXTENDED_GAUGE_M))
    p = json.load(open(SCENARIO))['pass']
    print('  scenario %s pass: R %.3f m, friction %.3g, width %.2f m'
          % (SCENARIO, p['work_roll_radius_m'], p['friction_coefficient'], p['width_m']))


# --------------------------------------------------------------------------- published formulas


def formulas():
    head('formulas: published minimum-gauge formulas evaluated for a small steel work roll '
         '(NOT tool results; the formulas are the sources\', the evaluation is this script\'s)')
    e_roll, nu = 210e9, 0.3
    e_star = e_roll / (1 - nu ** 2)
    print('  Stone as printed in a 2020 review: h_min = 3.58 mu D (1.15 s - t) / E, D = roll diameter,')
    print('  s = yield strength, t = tension (mean of 38 and 42 MPa = 40 MPa here), E = 210 GPa.')
    print('  "0.78 form": the same with 0.78 in place of 3.58 (a 2017 paper as the review prints it).')
    print('  Fleck et al. 1992 eq. 29 as the guide 10.2 prints it: entry gauge below which the no-slip')
    print('  zone appears, h_0c = 12 R r^0.5 mu^1.24 (Y_s / E*)^0.76, Y_s = plane-strain strength,')
    print('  E* = E / (1 - nu^2); evaluated at r = 0.5. This is a regime boundary, not a minimum gauge.')
    print('  columns: R, flow stress, friction -> Stone, 0.78 form, eq. 29 boundary (all um)')
    for radius in (0.10, 0.12, 0.135, 0.15):
        for y in (150e6, 185e6, 250e6):
            for mu in (0.01, 0.02, 0.03, 0.05):
                stone = 3.58 * mu * 2 * radius * (1.15 * y - 40e6) / e_roll
                low = 0.78 * mu * 2 * radius * (1.15 * y - 40e6) / e_roll
                ys = 2 * y / math.sqrt(3)
                h0c = 12 * radius * 0.5 ** 0.5 * mu ** 1.24 * (ys / e_star) ** 0.76
                print('  R %.3f m, Y %3.0f MPa, mu %.2f: Stone %6.2f um; 0.78 form %5.2f um; '
                      'eq. 29 boundary (entry gauge) %5.1f um'
                      % (radius, y / 1e6, mu, stone * 1e6, low * 1e6, h0c * 1e6))
    print('  reading for a pack: a doubled pack of two sheets of gauge h is, as one strip, a strip of')
    print('  gauge 2h. So a formula value H for the strip means H/2 per sheet for the pack:')
    for radius in (0.10, 0.135, 0.15):
        for y in (150e6, 185e6):
            row = []
            for mu in (0.02, 0.03, 0.05):
                low = 0.78 * mu * 2 * radius * (1.15 * y - 40e6) / e_roll
                row.append('mu %.2f: single %.2f um, per sheet doubled %.2f um' % (mu, low * 1e6, low * 5e5))
            print('  0.78 form, R %.3f m, Y %3.0f MPa: %s' % (radius, y / 1e6, '; '.join(row)))
    print('  mass and length: 2.70 g/cm3')
    for h in (1, 2, 3, 4, 4.5, 5, 6, 7, 8):
        print('     %.1f um: %.2f g/m2, %.0f km per tonne at 1.2 m width' % (h, 2.7 * h, 1e6 / (2.7 * h * 1.2) / 1e3))


# --------------------------------------------------------------------------- the two models


def _mattress(h0, h1, radius, y, mu, tb=TB, tf=TF):
    """(text, result or None) of the default foil model called directly."""
    try:
        r = fb.solve_mattress_bite(h0, h1, 1.0, radius, y, mu, tb, tf)
        return ('%.2f kN/mm, slip %.2f, %s, flat %.0f %%, peak %.1f x Ys%s' % (
            r['force_per_width_n_m'] / 1e6, r['forward_slip_fraction'], r['regime'],
            100 * (r.get('flat_zone_share') or 0), r['max_pressure_pa'] / r['plane_strain_strength_pa'],
            ', NEAR_LIMIT' if 'NEAR_MATTRESS_LIMITING_THICKNESS' in r['flags'] else ''), r)
    except ValueError as exc:
        s = str(exc)
        if 'sticking exit' in s:
            s = 'refused: no-slip state reached before the exit'
        elif 'limiting' in s:
            s = 'refused: at or below the limiting gauge of the model'
        elif 'shear yield' in s or 'sticking' in s:
            s = 'refused: Coulomb shear above shear yield'
        else:
            s = 'refused: ' + s[:100]
        return (s, None)


def _halfspace(h0, h1, radius, y, mu, tb=TB, tf=TF, warm=None):
    """(text, result or None, solution or None, seconds) of the reduced half-space model."""
    t0 = time.time()
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(HS_TIME_LIMIT_S)
    try:
        r, sol = hs.solve_half_space_bite(h0, h1, 1.0, radius, y, mu, tb, tf, warm_start=warm,
                                          with_solution=True)
        signal.alarm(0)
        conv = r.get('convergence') or {}
        how = 'cold' if conv.get('cold_start', True) else 'warm'
        if 'COLD_START_BY_FRICTION_CONTINUATION' in r['flags']:
            how = 'cold by friction continuation'
        txt = ('%.2f kN/mm, slip %.2f, zones %s, flat %.0f %% of %.2f mm, peak %.1f x Ys, start %s'
               % (r['force_per_width_n_m'] / 1e6, r['forward_slip_fraction'], r['zone_structure'],
                  100 * r['flat_zone_share'], r['contact_length_m'] * 1e3,
                  r['max_pressure_pa'] / r['plane_strain_strength_pa'], how))
        return txt, r, sol, time.time() - t0
    except _Timeout:
        return 'no answer within %d s (stopped by this script)' % HS_TIME_LIMIT_S, None, None, time.time() - t0
    except ValueError as exc:
        signal.alarm(0)
        return 'refused: %s' % str(exc)[:120], None, None, time.time() - t0
    finally:
        signal.alarm(0)


def _lower_guard():
    old = fb.BITE_MIN_EXIT_THICKNESS_M
    fb.BITE_MIN_EXIT_THICKNESS_M = PROBE_FLOOR_M
    return old


def _summary(rows):
    """rows: list of (exit_um, result or None), descending gauge. Text of the solved range."""
    solved = [h for h, r in rows if r is not None]
    if not solved:
        return 'solves none of the scanned gauges'
    contiguous = None
    for h, r in rows:
        if r is None:
            if contiguous is not None:
                break
            continue
        contiguous = h
    first = next(h for h, r in rows if r is not None)
    holes = [h for h, r in rows if r is None and min(solved) < h < first]
    return ('thickest solved %g um; solved without a gap down to %g um; thinnest solved at all %g um%s'
            % (first, contiguous, min(solved), '; refused in between at ' + ', '.join('%g' % h for h in holes) if holes else ''))


def mattress():
    head('mattress: PROBE of the default foil model, guard lowered to %g um in this process only. '
         'Single sheet, R %.3f m, Y 185 MPa, 38/42 MPa' % (PROBE_FLOOR_M * 1e6, RADIUS))
    old = _lower_guard()
    try:
        for red in REDUCTIONS:
            for mu in FRICTIONS:
                rows = []
                for h1_um in SCAN_UM:
                    h1 = h1_um * 1e-6
                    txt, r = _mattress(h1 / (1 - red), h1, RADIUS, Y_HARD, mu)
                    rows.append((h1_um, r))
                    print('  red %2.0f %%, mu %.2f, exit %4.1f um: %s' % (100 * red, mu, h1_um, txt))
                print('  >> SUMMARY mattress single, red %2.0f %%, mu %.2f: %s' % (100 * red, mu, _summary(rows)))
                sys.stdout.flush()
    finally:
        fb.BITE_MIN_EXIT_THICKNESS_M = old
    print('  guard restored: %g m' % fb.BITE_MIN_EXIT_THICKNESS_M)


def _hs_scan(label, gauges_um, red, mu, y, stop_after=3):
    """Descending scan: cold start at each gauge; where the cold start fails and a thicker gauge
    was solved, a warm start from that solution (the solver's own ``warm_start`` argument: gauge
    continuation). Stops after ``stop_after`` gauges in a row with no solution."""
    rows, last, misses = [], None, 0
    for h1_um in gauges_um:
        h1 = h1_um * 1e-6
        h0 = h1 / (1 - red)
        txt, r, sol, dt = _halfspace(h0, h1, RADIUS, y, mu)
        how = 'cold'
        if r is None and last is not None:
            txt2, r, sol, dt2 = _halfspace(h0, h1, RADIUS, y, mu, warm=last)
            dt += dt2
            how = 'warm from the next thicker solved gauge'
            if r is None:
                txt = txt + ' | warm start: ' + txt2
            else:
                txt = txt2 + ' [cold start had: ' + txt[:70] + ']'
        rows.append((h1_um, r))
        print('  %s red %2.0f %%, mu %.2f, Y %3.0f, exit %4.1f um (%s, %.0f s): %s'
              % (label, 100 * red, mu, y / 1e6, h1_um, how, dt, txt))
        sys.stdout.flush()
        if r is None:
            misses += 1
            if misses >= stop_after:
                print('  %s red %2.0f %%, mu %.2f: scan stopped after %d gauges in a row without a solution'
                      % (label, 100 * red, mu, stop_after))
                break
        else:
            misses = 0
            last = sol
    return rows


def halfspace():
    head('halfspace: PROBE of the reduced half-space model (opt-in in the tool), guard lowered to '
         '%g um in this process only. Single sheet, R %.3f m, Y 185 MPa, 38/42 MPa' % (PROBE_FLOOR_M * 1e6, RADIUS))
    old = _lower_guard()
    gauges = tuple(h for h in SCAN_UM if h <= 12)
    try:
        for red in REDUCTIONS:
            for mu in FRICTIONS:
                rows = _hs_scan('half-space single', gauges, red, mu, Y_HARD)
                print('  >> SUMMARY half-space single, red %2.0f %%, mu %.2f: %s' % (100 * red, mu, _summary(rows)))
                sys.stdout.flush()
    finally:
        fb.BITE_MIN_EXIT_THICKNESS_M = old
    print('  guard restored: %g m' % fb.BITE_MIN_EXIT_THICKNESS_M)


def doubled():
    head('doubled: a doubled pack taken as ONE strip of twice the gauge (an assumption; no '
         'sheet-to-sheet model). Both models, R %.3f m, 38/42 MPa. The guard is lowered as above but '
         'no strip here is thinner than 6 um.' % RADIUS)
    old = _lower_guard()
    try:
        for y in (Y_SOFTER, Y_HARD):
            for red in PACK_REDUCTIONS:
                for mu in FRICTIONS:
                    mrows, hrows = [], []
                    for s_um in PACKS_UM:
                        h1 = 2 * s_um * 1e-6
                        h0 = h1 / (1 - red)
                        txt, r = _mattress(h0, h1, RADIUS, y, mu)
                        mrows.append((s_um, r))
                        print('  mattress   pack %g+%g um (strip %g -> %g um), red %2.0f %%, mu %.2f, Y %3.0f: %s'
                              % (s_um, s_um, h0 * 1e6, h1 * 1e6, 100 * red, mu, y / 1e6, txt))
                    # the half-space model only where it is asked: 7+7, 6+6, 5+5, 4+4 and 3+3
                    last = None
                    for s_um in (7, 6, 5, 4, 3):
                        h1 = 2 * s_um * 1e-6
                        h0 = h1 / (1 - red)
                        txt, r, sol, dt = _halfspace(h0, h1, RADIUS, y, mu)
                        if r is None and last is not None:
                            txt2, r, sol, dt2 = _halfspace(h0, h1, RADIUS, y, mu, warm=last)
                            dt += dt2
                            txt = (txt2 + ' [cold start had: ' + txt[:70] + ']') if r is not None \
                                else txt + ' | warm start: ' + txt2
                        if sol is not None:
                            last = sol
                        hrows.append((s_um, r))
                        print('  half-space pack %g+%g um (strip %g -> %g um), red %2.0f %%, mu %.2f, Y %3.0f (%.0f s): %s'
                              % (s_um, s_um, h0 * 1e6, h1 * 1e6, 100 * red, mu, y / 1e6, dt, txt))
                        sys.stdout.flush()
                    print('  >> SUMMARY doubled (gauge per sheet), Y %3.0f, red %2.0f %%, mu %.2f: mattress: %s | half-space: %s'
                          % (y / 1e6, 100 * red, mu, _summary(mrows), _summary(hrows)))
                    sys.stdout.flush()
    finally:
        fb.BITE_MIN_EXIT_THICKNESS_M = old
    print('  guard restored: %g m' % fb.BITE_MIN_EXIT_THICKNESS_M)


def bounds():
    head('bounds: the published thin passes of the two notes, solved with ASSUMED roll radius and '
         'flow stress, to see where the model force leaves the published force. Guard lowered as above.')
    # (name, entry strip gauge, exit strip gauge, entry stress, exit stress, radius list, flow stress
    #  list, published force)
    cases = (
        ('single 13.8 -> 8 um (TF-CN1207; roll 240 mm)', 13.8e-6, 8e-6, 65e6, 42e6, (0.12,), (185e6, 250e6),
         '3000 to 4500 kN, width not printed: 1.9 to 3.75 kN/mm on an assumed 1.2 to 1.6 m'),
        ('doubled (14+11.8) -> (6+5) um (TF-CN1048)', 25.8e-6, 11e-6, 49e6, 34e6, (0.115, 0.135), (120e6, 150e6),
         '250 to 350 t on 1.24 m: 2.0 to 2.8 kN/mm'),
        ('doubled 2x14 -> 2x6.5 um (PK-S16)', 28e-6, 13e-6, 45e6, 37e6, (0.115, 0.135), (150e6,),
         'about 4903 kN on 0.84 to 1.48 m: 3.3 to 5.8 kN/mm'),
        ('doubled 2x14.5 -> 2x6 um (TF-CN1011)', 29e-6, 12e-6, 30e6, 45e6, (0.115, 0.135), (150e6,),
         '1400 kN, width not printed: 0.9 to 1.4 kN/mm on an assumed 1.0 to 1.6 m'),
        ('doubled 2x13 -> 2x5 um (PQF-CN102)', 26e-6, 10e-6, 52e6, 40e6, (0.115, 0.135), (150e6,),
         '2600 to 3000 kN, width not printed: 1.6 to 3.0 kN/mm on an assumed 1.0 to 1.6 m'),
        ('doubled (12+14) -> (4.5+5.5) um (TF-CN2022)', 26e-6, 10e-6, 45e6, 40e6, (0.115, 0.135), (150e6,),
         'force not printed'),
        ('four sheets 4x12 -> 4x4 um as one strip (TF-CN1028)', 48e-6, 16e-6, 42e6, 38e6, (0.115, 0.135), (150e6,),
         '250 to 350 t, width not printed: 1.5 to 3.4 kN/mm on an assumed 1.0 to 1.6 m'),
    )
    old = _lower_guard()
    try:
        for name, h0, h1, tb, tf, radii, ys, published in cases:
            for radius in radii:
                for y in ys:
                    for mu in (0.01, 0.02, 0.03, 0.05):
                        txt, _ = _mattress(h0, h1, radius, y, mu, tb, tf)
                        htxt, _, _, dt = _halfspace(h0, h1, radius, y, mu, tb, tf)
                        print('  %-50s R %.3f, Y %3.0f, mu %.2f: mattress %s | half-space (%.0f s) %s   [published: %s]'
                              % (name, radius, y / 1e6, mu, txt, dt, htxt, published))
                        sys.stdout.flush()
    finally:
        fb.BITE_MIN_EXIT_THICKNESS_M = old
    print('  guard restored: %g m' % fb.BITE_MIN_EXIT_THICKNESS_M)
    print('  roll radius and flow stress are ASSUMED in every row; widths marked "assumed" are assumed.')


def film():
    head('film: the smooth-surface inlet oil film formula of Wilson and Walowit as printed in a '
         '2000 paper on aluminium foil roughness, evaluated for thin passes (NOT a tool result)')
    print('  h_w = 6 eta alpha U / (theta0 (1 - exp(-alpha Ys))); eta oil viscosity at ambient pressure,')
    print('  alpha pressure-viscosity coefficient, U mean of roll speed and entry strip speed (slip left out:')
    print('  U = v (2 - r) / 2), theta0 inlet angle = sqrt(draft / R) of the UNDEFORMED roll R 0.135 m (a')
    print('  flattened roll has a smaller angle and so a thicker film: the values are lower bounds), Ys the')
    print('  plane-strain strength. alpha 1.2e-8 1/Pa; eta 2.5e-3 Pa s (the oil values the tool holds from a')
    print('  2001 foil lubrication paper) and 1.5e-3 Pa s (a thinner, hotter oil; assumed).')
    print('  film ratio = h_w / combined roughness; combined roughness taken as 1.77 x roll Ra (roll and a')
    print('  strip surface that copies the roll, r.m.s. = 1.25 Ra each; assumed).')
    alpha = 1.2e-8
    passes = (('single 13.8 -> 8 um', 13.8e-6, 8e-6, 185e6), ('single 10.3 -> 6 um', 10.3e-6, 6e-6, 185e6),
              ('single 7.8 -> 4.5 um', 7.8e-6, 4.5e-6, 185e6),
              ('doubled 2x12 -> 2x6 um', 24e-6, 12e-6, 150e6), ('doubled 2x9 -> 2x4.5 um', 18e-6, 9e-6, 150e6),
              ('doubled 2x8 -> 2x4 um', 16e-6, 8e-6, 150e6))
    for name, h0, h1, y in passes:
        ys = 2 * y / math.sqrt(3)
        theta = math.sqrt((h0 - h1) / RADIUS)
        red = (h0 - h1) / h0
        for eta in (2.5e-3, 1.5e-3):
            for v in (5.0, 10.0, 15.0):
                u = v * (2 - red) / 2
                hw = 6 * eta * alpha * u / (theta * (1 - math.exp(-alpha * ys)))
                ratios = ', '.join('Ra %.2f um: %.2f' % (ra, hw / (1.77 * ra * 1e-6)) for ra in (0.05, 0.09, 0.13))
                sheet = h1 / 2 if name.startswith('doubled') else h1
                print('  %-24s eta %.1f mPa s, roll speed %4.0f m/min: inlet angle %.2f mrad, film %.3f um '
                      '(%.1f %% of the exit gauge of one sheet); film ratio at %s'
                      % (name, eta * 1e3, v * 60, theta * 1e3, hw * 1e6, 100 * hw / sheet, ratios))


def _bound_rows(cases):
    for name, h0, h1, tb, tf, radii, ys, published in cases:
        for radius in radii:
            for y in ys:
                for mu in (0.01, 0.015, 0.02, 0.03):
                    txt, _ = _mattress(h0, h1, radius, y, mu, tb, tf)
                    htxt, _, _, dt = _halfspace(h0, h1, radius, y, mu, tb, tf)
                    print('  %-50s R %.3f, Y %3.0f, mu %.3f: mattress %s | half-space (%.0f s) %s   [published: %s]'
                          % (name, radius, y / 1e6, mu, txt, dt, htxt, published))
                    sys.stdout.flush()


def bounds2():
    head('bounds2: one published route that prints a force for a single-sheet pass to 9 um AND for the '
         'doubled pass after it (LG-CN45B, hard 1235, 2 x 9 -> 2 x 4.5 um), solved with ASSUMED roll '
         'radius and flow stress. Guard lowered as above (no strip here is thinner than 9 um).')
    cases = (
        ('single 19 -> 9 um (LG-CN45B pass 4)', 19e-6, 9e-6, 60e6, 40e6, (0.115, 0.135), (190e6, 210e6),
         '1800 +/- 100 kN, width not printed: 1.1 to 1.9 kN/mm on an assumed 1.0 to 1.6 m'),
        ('doubled 2x9 -> 2x4.5 um as one strip (pass 5)', 18e-6, 9e-6, 37.5e6, 35e6, (0.115, 0.135), (190e6, 210e6),
         '1800 +/- 100 kN, width not printed: 1.1 to 1.9 kN/mm on an assumed 1.0 to 1.6 m'),
    )
    old = _lower_guard()
    try:
        _bound_rows(cases)
    finally:
        fb.BITE_MIN_EXIT_THICKNESS_M = old
    print('  guard restored: %g m' % fb.BITE_MIN_EXIT_THICKNESS_M)
    print('  roll radius, flow stress and width are ASSUMED. The two passes print the same force in the source;')
    print('  they are patent set-up values, not a mill log.')


SECTIONS = {'commit': commit, 'formulas': formulas, 'mattress': mattress, 'halfspace': halfspace,
            'doubled': doubled, 'bounds': bounds, 'bounds2': bounds2, 'film': film}

if __name__ == '__main__':
    names = sys.argv[1:] or list(SECTIONS)
    print('lg_checks.py: sections', ' '.join(names))
    for n in names:
        SECTIONS[n]()
