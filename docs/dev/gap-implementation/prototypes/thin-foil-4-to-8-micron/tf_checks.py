"""Check runs of docs/research/band-screening-2026-11/thin-foil-4-to-8-micron.md (Part 2).

Read-only on the repository: imports ``physicroll``, reads committed scenarios and the product
catalogue, calls the engine and the roll-gap models with the inputs printed below. It writes
nothing but its own output (redirect stdout to ``tf_checks.out`` beside this file).

Run from the repository root, one section at a time or all of them (about a minute on one core):

    PYTHONPATH=. python3.12 docs/dev/gap-implementation/prototypes/thin-foil-4-to-8-micron/tf_checks.py [section ...]

Sections: commit catalogue engine sweep8 lifted doubled context recipe pinholes side

Nothing here is a prediction for a mill. Every number printed is MODEL OUTPUT for the stated
inputs, or a catalogue entry with its source id. Section ``lifted`` changes one constant IN THE
MEMORY OF THIS PROCESS ONLY (the 8 um exit-gauge guard of the roll-gap models) to see what the
equations do below the guard; that is a probe of the equations, not a result the tool gives.
"""
import copy
import json
import math
import subprocess
import sys
import time

from physicroll import band_diagnosis as bd
from physicroll import band_products as bp
from physicroll import chatter
from physicroll import foil_bite as fb
from physicroll import halfspace_bite as hs
from physicroll import recipe_rules as rules
from physicroll import recipe_search as rsearch
from physicroll import reject_register as rreg

SCENARIO = 'scenarios/band_diagnosis_battery_foil.json'
LOW, HIGH = 4e-6, 8e-6

# The pass under study of the engine runs: single-sheet passes ending at 8, 7, 6, 5 and 4 um.
# Entry gauge at 42 % reduction, the reduction of the one published single-sheet pass to 8 um
# found for this note (13.8 -> 8 um, TF-CN1207). Adjusted against the committed scenario and
# why: entry and exit gauge (the question); flow stress, tensions and speed set to the values
# the scenario itself carries for its thinnest pass (row ALT2 25 -> 12 um: 185 MPa, 38 / 42 MPa,
# 10 m/s) in place of those of its 30 um pass; the schedule emptied so that one run stays under
# a second (its seven rows are thicker passes and do not bear on the question). Roll radius
# 0.135 m, friction 0.03, width 1.2 m, mill, oil, sprays, observation: as committed.
PASSES_UM = ((13.8, 8.0), (12.1, 7.0), (10.3, 6.0), (8.6, 5.0), (6.9, 4.0))
THIN = {'mean_flow_stress_pa': 185e6, 'entry_tension_pa': 38e6, 'exit_tension_pa': 42e6,
        'exit_speed_m_s': 10.0}


def head(title):
    print()
    print('== ' + title)


def um(x):
    return '%.4g um' % (x * 1e6)


def commit():
    head('commit')
    rev = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(['git', 'status', '--porcelain', '--', 'physicroll', 'scenarios'],
                           capture_output=True, text=True).stdout.strip()
    print('  repository commit:', rev)
    print('  uncommitted changes under physicroll/ or scenarios/:', dirty or 'none')
    print('  guards read from the code: chatter.BITE_MIN_EXIT_THICKNESS_M = %g m, '
          'chatter.HITCHCOCK_MIN_EXIT_THICKNESS_M = %g m, chatter.BITE_MAX_REDUCTION = %g, '
          'foil_bite.EXTENDED_GAUGE_M = %g m, band_diagnosis.FOIL_LOAD_RANGE_N_M = %s'
          % (chatter.BITE_MIN_EXIT_THICKNESS_M, chatter.HITCHCOCK_MIN_EXIT_THICKNESS_M,
             chatter.BITE_MAX_REDUCTION, fb.EXTENDED_GAUGE_M, bd.FOIL_LOAD_RANGE_N_M))


def _span(r):
    if r is None:
        return None
    return (r.low, r.high)


def catalogue():
    head('catalogue: products whose final or single-sheet gauge overlaps 4 to 8 um')
    for pid in bp.product_ids():
        p = bp.product(pid)
        fg, ss = _span(p.final_gauge_m), _span(p.single_sheet_gauge_m)
        over = fg is not None and fg[0] is not None and fg[0] <= HIGH and (fg[1] is None or fg[1] >= LOW)
        note_hit = any(w in (p.final_gauge_m.note or '') for w in ('0.006',)) if p.final_gauge_m else False
        if not (over or note_hit):
            continue
        print('  %s (%s)' % (pid, p.name))
        print('     final gauge %s .. %s  note: %s  sources %s'
              % (um(fg[0]), um(fg[1]), p.final_gauge_m.note, p.final_gauge_m.sources))
        if ss:
            print('     single-sheet gauge %s .. %s  note: %s  sources %s'
                  % (um(ss[0]), um(ss[1]), p.single_sheet_gauge_m.note, p.single_sheet_gauge_m.sources))
        else:
            print('     single-sheet gauge: none recorded')
        print('     rolled_mode %s; final_pass_doubled %s; single_stand_scope %s'
              % (p.rolled_mode, p.final_pass_doubled, p.single_stand_scope))
        print('     last_pass_doubled as the register reads it:', rreg.last_pass_doubled(pid))
        for s in p.schedules:
            last = s.gauges_m[-2:]
            print('     schedule "%s": last pass %s -> %s, doubled_from_index %s'
                  % (s.label, last[0], last[1], getattr(s, 'doubled_from_index', None)))
        est = bp.estimated_flow_stress(pid)
        print('     estimated flow stress: %s' % {k: est[k] for k in ('value_pa', 'origin', 'read_tag')
                                                 if k in est})
    print('  products with the smallest final gauge just above the range:')
    for pid in bp.product_ids():
        p = bp.product(pid)
        fg = _span(p.final_gauge_m)
        if fg and HIGH < fg[0] <= 12e-6:
            print('     %s: from %s (%s), final_pass_doubled %s'
                  % (pid, um(fg[0]), p.final_gauge_m.note, p.final_gauge_m and p.final_pass_doubled))


_SEEN = set()


def _dig(d, key):
    """First value of ``key`` found anywhere inside a nested result dict (None when absent)."""
    if isinstance(d, dict):
        if key in d and not isinstance(d[key], (dict, list)):
            return d[key]
        for v in d.values():
            got = _dig(v, key)
            if got is not None:
                return got
    return None


def _case(h0_um, h1_um, bite_model=None, doubled=None):
    case = json.load(open(SCENARIO))
    case = copy.deepcopy(case)
    case['pass'].update(entry_thickness_m=h0_um * 1e-6, exit_thickness_m=h1_um * 1e-6, **THIN)
    case['schedule'] = []
    if bite_model:
        case['model_options']['bite_model'] = bite_model
    if doubled is not None:
        case['material']['final_pass_doubled'] = doubled
    return case


def _engine_row(h0, h1, bite_model=None, doubled=None):
    t0 = time.time()
    try:
        r = bd.diagnose(_case(h0, h1, bite_model, doubled), path='setup', lean=True)
    except ValueError as exc:
        print('  %g -> %g um (%s): diagnose REFUSED the case: %s' % (h0, h1, bite_model or 'auto', exc))
        return None
    fr = r['foil_regime'] or {}
    b = fr.get('bite') or {}
    print('  %g -> %g um, reduction %.0f %%, bite_model %s%s  (%.1f s)'
          % (h0, h1, 100 * (h0 - h1) / h0, bite_model or 'auto',
             '' if doubled is None else ', final_pass_doubled %s' % doubled, time.time() - t0))
    print('     status %s; path %s' % (r['status'], r['path']))
    print('     roll gap solved: %s; model: %s' % (r['bite'] is not None, b.get('model')))
    if r['bite'] is not None:
        fpw = b.get('separating_force_per_width_n_m')
        print('     force per width %.3f kN/mm; inside the reported 0.9-2.3: %s; forward slip %.3f'
              % (fpw / 1e6, b.get('force_per_width_within_reported_range'), b.get('forward_slip_fraction')))
        print('     bite flags:', b.get('flags'))
        print('     case_bite_credibility:', r.get('case_bite_credibility'))
    else:
        print('     bite_error:', r.get('bite_error'))
    print('     foil_regime.case_position:', fr.get('case_position'))
    below = fr.get('below_bite_model_floor') or {}
    print('     below_bite_model_floor.case_pass_below_floor:', below.get('case_pass_below_floor'))
    if below.get('text') and below['text'] not in _SEEN:
        _SEEN.add(below['text'])
        print('     below_bite_model_floor.text (printed once per wording):', below['text'])
    print('     foil_regime.flags:', fr.get('flags'))
    rk = fr.get('roll_kiss')
    print('     foil_regime.roll_kiss:', rk.get('status') if isinstance(rk, dict) else rk,
          '-', rk.get('reason') if isinstance(rk, dict) else '')
    keep = [f for f in r['flags'] if any(w in f for w in (
        'BITE', 'GAUGE', 'FOIL', 'CLOSED_GAP', 'DOUBLED', 'PRODUCT_RANGE', 'NO_BITE', 'CREDIB', 'SLIP'))]
    print('     result flags (roll gap, gauge, product):', keep)
    print('     sections: ' + '; '.join('%s %s' % (key, (r.get(key) or {}).get('status'))
                                        for key in ('chatter', 'levers', 'gauge_control', 'mill_limits')))
    sc = (r.get('width') or {}).get('shape_chain') or {}
    print('     width.shape_chain.status:', sc.get('status'))
    proc = r.get('process') or {}
    fo = (proc.get('friction') or {}).get('operating') or {}
    print('     process.friction.operating: film %s m, film ratio %s, regime %s'
          % tuple(_dig(fo, k) for k in ('film_thickness_m', 'film_ratio', 'regime')))
    ho = (proc.get('heating') or {}).get('operating') or {}
    print('     process.heating.operating: %s' % ('rejected (no roll gap)' if 'rejected' in ho else
                                                  'exit temperature %s K' % ho.get('exit_temperature_k')))
    print('     hypotheses_status:', r.get('hypotheses_status'))
    for row in (r.get('product_check') or {}).get('rows') or []:
        print('     product_check outside_published_range:', row.get('outside_published_range'))
        for f in row.get('findings') or []:
            if f.get('verdict') != 'WITHIN_PUBLISHED_RANGE':
                print('        %s: %s (value %s, published %s .. %s, %s)'
                      % (f.get('item'), f.get('verdict'), f.get('value'), f.get('published_low'),
                         f.get('published_high'), f.get('sources')))
    return r


def engine():
    head('engine: band_diagnosis.diagnose(case, path="setup", lean=True) on a copy of %s' % SCENARIO)
    print('  inputs changed: pass gauges; flow stress 185 MPa, tensions 38 / 42 MPa, speed 10 m/s (the'
          ' scenario\'s own values for its thinnest row ALT2); schedule emptied. Kept: R 0.135 m, friction'
          ' 0.03, width 1.2 m, AA1235 H18, product battery_collector_foil, final_pass_doubled false.')
    for h0, h1 in PASSES_UM:
        _engine_row(h0, h1)
    print('  -- the same 8 um pass with the reduced half-space model where the sheet model fails')
    _engine_row(13.8, 8.0, 'auto_half_space')
    print('  -- an 8 um pass at a smaller reduction (25 %), default model')
    _engine_row(10.7, 8.0)
    print('  -- a 7 um pass entered as a doubled last pass (material.final_pass_doubled true)')
    _engine_row(12.1, 7.0, None, True)


def _mattress(h0, h1, radius, y, mu, tb, tf):
    try:
        r = fb.solve_mattress_bite(h0, h1, 1.0, radius, y, mu, tb, tf)
        return ('%.2f kN/mm, slip %.2f, %s%s' % (
            r['force_per_width_n_m'] / 1e6, r['forward_slip_fraction'], r['regime'],
            ', NEAR_LIMIT' if 'NEAR_MATTRESS_LIMITING_THICKNESS' in r['flags'] else ''), r)
    except ValueError as exc:
        s = str(exc)
        if 'sticking exit' in s:
            s = 'refused: no-slip state reached before the exit (' + s.split(' m <=')[0].split('h_n = ')[-1] + ' m)'
        elif 'limiting' in s:
            s = 'refused: at or below the limiting gauge of the model'
        elif 'shear yield' in s or 'sticking' in s:
            s = 'refused: Coulomb shear above shear yield'
        else:
            s = 'refused: ' + s[:90]
        return (s, None)


def _halfspace(h0, h1, radius, y, mu, tb, tf):
    t0 = time.time()
    try:
        r = hs.solve_half_space_bite(h0, h1, 1.0, radius, y, mu, tb, tf)
        return ('%.2f kN/mm, slip %.2f, zones %s, flat zone %.0f %% of %.2f mm contact, peak %.1f x the '
                'plane-strain strength (%.1f s)' % (
                    r['force_per_width_n_m'] / 1e6, r['forward_slip_fraction'], r['zone_structure'],
                    100 * r['flat_zone_share'], r['contact_length_m'] * 1e3,
                    r['max_pressure_pa'] / r['plane_strain_strength_pa'], time.time() - t0))
    except ValueError as exc:
        return 'refused: %s (%.1f s)' % (str(exc)[:110], time.time() - t0)


def sweep8():
    head('sweep8: the roll-gap models called directly for passes ending at 8 um (width 1 m)')
    print('  columns: entry gauge, reduction, roll radius, flow stress, friction, tensions -> mattress model')
    for h0 in (10.7e-6, 12.0e-6, 13.8e-6, 16.0e-6):
        for radius in (0.135, 0.12):
            for y in (185e6, 250e6):
                for mu in (0.01, 0.02, 0.03, 0.04):
                    txt, _ = _mattress(h0, 8e-6, radius, y, mu, 38e6, 42e6)
                    print('  %5.1f -> 8 um (%2.0f %%), R %.3f m, Y %3.0f MPa, mu %.2f, 38/42 MPa: %s'
                          % (h0 * 1e6, 100 * (h0 - 8e-6) / h0, radius, y / 1e6, mu, txt))
    print('  -- tension raised to the top of the published unwind range (85 MPa entry, 60 MPa exit), Y 250 MPa')
    for h0 in (12.0e-6, 13.8e-6):
        for mu in (0.01, 0.02, 0.03):
            txt, _ = _mattress(h0, 8e-6, 0.12, 250e6, mu, 85e6, 60e6)
            print('  %5.1f -> 8 um, R 0.120 m, Y 250 MPa, mu %.2f, 85/60 MPa: %s' % (h0 * 1e6, mu, txt))
    print('  -- the reduced half-space model on the 42 % and the 33 % pass (R 0.135 m, 185 MPa, 38/42 MPa)')
    for h0 in (13.8e-6, 12.0e-6):
        for mu in (0.02, 0.03):
            print('  %5.1f -> 8 um, mu %.2f: %s' % (h0 * 1e6, mu, _halfspace(h0, 8e-6, 0.135, 185e6, mu, 38e6, 42e6)))
    print('  -- thinnest exit gauge the mattress model solves at 42 % reduction, R 0.135 m, 185 MPa, 38/42 MPa')
    for mu in (0.01, 0.02, 0.03, 0.04):
        best = None
        for h1_um in (30, 25, 22, 20, 18, 16, 15, 14, 13, 12, 11, 10, 9, 8):
            txt, r = _mattress(h1_um * 1e-6 / 0.58, h1_um * 1e-6, 0.135, 185e6, mu, 38e6, 42e6)
            if r is None:
                break
            best = (h1_um, txt)
        print('  mu %.2f: thinnest solved exit %s' % (mu, best))


def lifted():
    head('lifted: PROBE with the 8 um guard lowered to 1 um in this process only (not a tool result)')
    old = (chatter.BITE_MIN_EXIT_THICKNESS_M, fb.BITE_MIN_EXIT_THICKNESS_M)
    fb.BITE_MIN_EXIT_THICKNESS_M = 1e-6
    try:
        for h0_um, h1_um in PASSES_UM[1:]:
            for mu in (0.005, 0.01, 0.02, 0.03):
                txt, _ = _mattress(h0_um * 1e-6, h1_um * 1e-6, 0.135, 185e6, mu, 38e6, 42e6)
                print('  mattress %g -> %g um, R 0.135 m, 185 MPa, mu %.3f, 38/42 MPa: %s' % (h0_um, h1_um, mu, txt))
        for h0_um, h1_um in ((12.1, 7.0), (10.3, 6.0), (6.9, 4.0)):
            print('  half-space %g -> %g um, mu 0.02: %s'
                  % (h0_um, h1_um, _halfspace(h0_um * 1e-6, h1_um * 1e-6, 0.135, 185e6, 0.02, 38e6, 42e6)))
    finally:
        fb.BITE_MIN_EXIT_THICKNESS_M = old[1]
    print('  guard restored: %g m' % fb.BITE_MIN_EXIT_THICKNESS_M)


def doubled():
    head('doubled: a doubled pass taken as ONE strip of twice the gauge (an assumption; no sheet-to-sheet model)')
    # (name, 2 x entry, 2 x exit, entry stress, exit stress, flow stress list, published force and width)
    cases = (
        ('PK-S16 2x14 -> 2x6.5 um, 1145', 28e-6, 13e-6, 45e6, 37e6, (150e6, 175e6),
         'about 4903 kN on 0.84 to 1.48 m: 3.3 to 5.8 kN/mm'),
        ('PQF-CN102 2x13 -> 2x5 um', 26e-6, 10e-6, 52e6, 40e6, (150e6, 175e6),
         '2600 to 3000 kN, width not printed; 62 % as the gauges give it'),
        # two records read for this note (kgf/mm2 converted with 9.807): a patent trial with width,
        # load, speed and both tensions for two doubled passes of an 8006 alloy, and a patent with a
        # doubled pass of two unequal sheets to 6 + 5 um on a 1240 mm coil after an intermediate anneal
        ('TF-EP136 8006 2x27 -> 2x13 um', 54e-6, 26e-6, 70.9e6, 47.4e6, (180e6, 220e6),
         '373 t on 1.49 m: 2.46 kN/mm, 686 m/min'),
        ('TF-EP136 8006 2x55 -> 2x27 um', 110e-6, 54e-6, 38.9e6, 50.0e6, (180e6, 220e6),
         '363 t on 1.52 m: 2.34 kN/mm, 582 m/min'),
        ('TF-CN1048 (14+11.8) -> (6+5) um', 25.8e-6, 11e-6, 49e6, 34e6, (120e6, 150e6),
         '250 to 350 t on 1.24 m: 2.0 to 2.8 kN/mm, 400 to 600 m/min'),
        ('2x12 -> 2x6 um (no published record; 50 %)', 24e-6, 12e-6, 45e6, 40e6, (150e6,), 'none'),
        ('2x9 -> 2x4.5 um (no published record; 50 %)', 18e-6, 9e-6, 45e6, 40e6, (150e6,), 'none'),
        ('2x8 -> 2x4 um (no published record; 50 %)', 16e-6, 8e-6, 45e6, 40e6, (150e6,), 'none'),
    )
    for name, h0, h1, tb, tf, ys, published in cases:
        for y in ys:
            for mu in (0.01, 0.02, 0.03, 0.04):
                txt, _ = _mattress(h0, h1, 0.135, y, mu, tb, tf)
                print('  %-44s Y %3.0f MPa, mu %.2f, R 0.135 m: %s   [published: %s]' % (name, y / 1e6, mu, txt, published))
    print('  roll radius 0.135 m and the flow stresses are ASSUMED in every row: no record prints the roll diameter '
          'with the force, and none prints a flow stress.')


def context():
    head('context: two published thin-gauge formulas evaluated for the scenario mill (not tool results)')
    e_roll, nu = 210e9, 0.3
    e_star = e_roll / (1 - nu ** 2)
    for radius in (0.135, 0.12):
        for y in (185e6, 250e6):
            for mu in (0.01, 0.02, 0.03, 0.05):
                stone = 3.58 * mu * 2 * radius * (y - 40e6) / e_roll      # foil_bite._stone, mean tension 40 MPa
                # Fleck et al. 1992 eq. 29 as the guide 10.2 prints it: entry gauge below which the
                # no-slip zone appears, h_0c = 12 R r^0.5 mu^1.24 (Y_s/E_R*)^0.76, Y_s plane strain
                ys = 2 * y / math.sqrt(3)
                h0c = 12 * radius * 0.42 ** 0.5 * mu ** 1.24 * (ys / e_star) ** 0.76
                # the two forms printed in TF-REN20 (a review, extract): Stone 3.58 mu D (1.15 s - t)/E and
                # the 'theoretical minimum' of TF-XIA17 as the review prints it, 0.78 mu D (1.15 s - t)/E,
                # with s the yield strength, t the front tension (42 MPa here), D the roll diameter
                st2 = 3.58 * mu * 2 * radius * (1.15 * y - 42e6) / e_roll
                xiao = 0.78 * mu * 2 * radius * (1.15 * y - 42e6) / e_roll
                print('  R %.3f m, Y %3.0f MPa, mu %.2f: Stone t_min as coded %5.2f um; Stone as printed in the review '
                      '%5.2f um; 0.78-form of the review %5.2f um; Fleck eq. 29 entry gauge of the regime boundary '
                      'at r 0.42 %5.1f um' % (radius, y / 1e6, mu, stone * 1e6, st2 * 1e6, xiao * 1e6, h0c * 1e6))
    print('  thickness tolerance in absolute terms:')
    for h in (4, 4.5, 5, 6, 6.35, 7, 8):
        print('     %.2f um: ' % h + ', '.join('+/-%g %% = +/-%.3f um' % (p, h * p / 100) for p in (2, 3, 5, 6, 8)))
    print('  mass per area at 2700 kg/m3 and length per tonne at 1.2 m width:')
    for h in (4, 5, 6, 7, 8, 12):
        print('     %g um: %.2f g/m2, %.0f km per tonne' % (h, 2.7 * h, 1e6 / (2.7 * h * 1.2) / 1e3))


def recipe():
    head('recipe: what the recipe input accepts as the product gauge')
    for final in (12e-6, 9e-6, 8.5e-6, 8e-6, 7e-6, 6e-6, 4e-6):
        sec = {'provenance': 'thin-foil check', 'mode': 'propose', 'stock_thickness_m': 260e-6,
               'final_thickness_m': final}
        try:
            out = rsearch.validate(sec)
            print('  final_thickness_m %s: validate accepts it (final %s)' % (um(final), out.get('final_thickness_m')))
        except ValueError as exc:
            print('  final_thickness_m %s: validate refuses: %s' % (um(final), str(exc)[:200]))
    print('  constants: recipe_search.MODEL_MAX_REDUCTION %g, DEFAULT_MAX_REDUCTION %g, status word %s'
          % (rsearch.MODEL_MAX_REDUCTION, rsearch.DEFAULT_MAX_REDUCTION, rsearch.DOUBLED_NOT_PROPOSED))
    print('  register reading of the last pass (catalogue):')
    for pid in ('battery_collector_foil', 'converter_foil', 'cigarette_liner_foil', 'household_foil',
                'capacitor_cathode_foil'):
        print('     %s: %s' % (pid, rreg.last_pass_doubled(pid)))


def pinholes():
    head('pinholes: the limit tables the rule row reads, looked up at 4 to 9 um')
    for t in bp.PINHOLE_LIMITS:
        print('  %s (%s; source %s, read %s); not covered: %s'
              % (t['standard'], t['scope'], t['source'], t['read_tag'], '; '.join(t['uncovered'])))
        for h in (4.0, 4.5, 5.0, 6.0, 6.3, 6.5, 7.0, 8.0, 9.0):
            band, rows = rules.pinhole_lookup(t, h * 1e-6)
            if band is None:
                print('     %.1f um: gauge not covered' % h)
            else:
                print('     %.1f um: band "%s": %s' % (h, band['label'], [(r.get('grade'), r.get('limit_per_m2'), r.get('status')) for r in rows]))


def side():
    head('side: the parts beside the roll gap at 12 um and at 7 um (same scenario, lean set-up path)')
    for h0, h1 in ((24.0, 12.0), (12.1, 7.0)):
        r = bd.diagnose(_case(h0, h1), path='setup', lean=True)
        print('  %g -> %g um: roll gap solved %s' % (h0, h1, r['bite'] is not None))
        fo = ((r.get('process') or {}).get('friction') or {}).get('operating') or {}
        print('     inlet film %.3g m, film ratio %.3g, regime %s, friction of the placeholder closure %.3g '
              '(supplied %.3g); method: %s'
              % (fo.get('film_thickness_m'), fo.get('film_ratio'), fo.get('regime'),
                 fo.get('computed_friction_coefficient'), fo.get('supplied_friction_coefficient'),
                 fo.get('method')))
        ho = ((r.get('process') or {}).get('heating') or {}).get('operating') or {}
        print('     pass heating: %s' % ('rejected, no roll gap' if 'rejected' in ho
                                         else 'exit temperature %.1f K' % ho.get('exit_temperature_k')))
        w = r.get('width') or {}
        tr = (w.get('troughs') or {}).get('entry_span') or {}
        print('     entry-span trough rule: status %s, wrinkle wavelength %.3g m'
              % (tr.get('status'), tr.get('wrinkle_wavelength_m') or float('nan')))
        for key in ('thermal_steady', 'coil_winding', 'gauge_trend', 'friction_stripes', 'roll_stack'):
            v = w.get(key)
            print('     width.%s.status: %s' % (key, v.get('status') if isinstance(v, dict) else v))
        print('     width.shape_chain.status: %s' % ((w.get('shape_chain') or {}).get('status')))
        for key in ('chatter', 'gauge_control', 'drive', 'incoming_variation'):
            v = r.get(key)
            print('     %s.status: %s' % (key, v.get('status') if isinstance(v, dict) else v))


SECTIONS = {'commit': commit, 'catalogue': catalogue, 'engine': engine, 'sweep8': sweep8,
            'lifted': lifted, 'doubled': doubled, 'context': context, 'recipe': recipe,
            'pinholes': pinholes, 'side': side}

if __name__ == '__main__':
    names = sys.argv[1:] or list(SECTIONS)
    print('tf_checks.py: sections', ' '.join(names))
    for n in names:
        SECTIONS[n]()
