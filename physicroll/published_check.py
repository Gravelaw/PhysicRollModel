"""Run the published cases (``published_cases``) through the engine and record hits and misses.

    python -m physicroll.published_check                     the outcomes, as text
    python -m physicroll.published_check --json              the same as JSON
    python -m physicroll.published_check --write PATH        write docs/validation/published-cases.md
    python -m physicroll.published_check --check PATH        exit 1 when PATH is out of date

It only reads the engine: no constant, weight, rule or tolerance is changed for a case, and no
assumption is changed after a run. A miss stays a miss. Agreement here is with other mills; it is
not a check of any reader's mill and changes no trust level.

Outcome of a number, per row and quantity:

- ``within``: the model is inside the measurement's uncertainty (or, where the source states none,
  the 10 % band of ``benchmarks``) and no assumption moves the model by more than that;
- ``outside``: it is not, and it stays on the same side at both ends of every assumption;
- ``not decisive``: the model is inside, but an assumption moves it by more than the uncertainty;
  or it is outside, but would not be at an end of some assumption;
- ``not decisive: <why>``: the source itself leaves the comparison open, whatever the ratio; the
  readings of the source stand side by side;
- ``not runnable: <why>``: the engine refuses the row.

Outcome of a fault: where "Find causes" puts the confirmed cause. ``in the top three`` counts the
place in the list; entries that stand level with it are named. ``no answer speaks for it`` is kept
apart: the place is then only the order of the list, not a finding.
"""
import argparse
import copy
import json
import math
import sys

from . import band_diagnosis, band_faults, band_plain, wound_roll
from . import published_cases as pc
from .bite_tribology import Lubricant, inlet_film_thickness
from .chatter import BitePass, StandModel, converged_bite_state

WITHIN, OUTSIDE, NOT_DECISIVE = 'within', 'outside', 'not decisive'
NOT_RUNNABLE = 'not runnable'
TOP_THREE, LOWER, NOT_LISTED = 'in the top three', 'listed lower', 'not listed'
NO_ENTRY, NOTHING_SPEAKS = 'no entry in the tool', 'no answer speaks for it'
CELLS = 128
ZERO_C = 273.15
# friction tried when it is worked out from a force, lowest to highest
FRICTION_GRID = tuple(round(0.01 * i, 2) for i in range(1, 51))

# the 54 mm stack of the tool's source (wound_roll.PUBLISHED_STACK_LAWS, 'thicker_stack')
THICK_STACK_LAW = {'kind': 'pfeiffer', 'k1_pa': 0.81e6, 'k2': 62.2}


# --------------------------------------------------------------------------- the models
def mean_flow_stress_pa(a, b, n, entry_m, exit_m):
    """Mean over the pass of ``a*(1 + b*e)**n`` (uniaxial), e from 0 to 2/sqrt(3)*ln(H/h)."""
    e1 = 2 / math.sqrt(3) * math.log(entry_m / exit_m)
    return a * ((1 + b * e1) ** (n + 1) - 1) / (b * (n + 1) * e1)


def _bite(entry, exit_, width, radius, flow, friction, modulus):
    p = BitePass(entry, exit_, width, radius, flow, friction, 0.0, 0.0)
    return converged_bite_state(p, cells=CELLS, max_radius_ratio=3.0,
                                roll_youngs_modulus_pa=modulus, roll_poisson_ratio=0.3)


def film_model(x, a):
    oil = Lubricant(1.915, 20.0 + ZERO_C, 0.079, 3.29e-8, conductivity_w_mk=0.125,
                    name='oil of AS-SUT89')
    r = inlet_film_thickness(
        oil, roll_surface_speed_m_s=x['roll_speed_m_s'],
        strip_entry_speed_m_s=x['roll_speed_m_s'] * x['exit_m'] / x['entry_m'],
        entry_thickness_m=x['entry_m'], exit_thickness_m=x['exit_m'],
        contact_radius_m=0.0788 * a['radius_ratio'], plane_strain_yield_pa=a['yield_pa'],
        back_tension_pa=0.0, inlet_temperature_k=x['temperature_c'] + ZERO_C
        + a['temperature_offset_k'], thermal_correction=bool(a['thermal']))
    return {'film': r['film_thickness_m'], 'theory': r['film_thickness_m']}


def force_torque_model(x, a):
    """Per metre of width; the force and torque are scaled to the width assumed."""
    flow = a['flow_factor'] * mean_flow_stress_pa(199.60e6, 201.8, 0.097, x['entry_m'], x['exit_m'])
    s = _bite(x['entry_m'], x['exit_m'], 1.0, x['radius_m'], flow,
              x['friction'][int(a['friction_choice'])], a['roll_modulus_pa'])['slab']
    force, torque = s['separating_force_n'], 2 * s['torque_per_work_roll_nm']
    mean = force / s['contact_length_m']
    return {'force': a['strip_width_m'] * force, 'torque': a['strip_width_m'] * torque,
            'lever': torque / (force * math.sqrt(x['radius_m'] * (x['entry_m'] - x['exit_m']))),
            'mean_pressure': mean, 'mean_pressure_theory': mean,
            'top_pressure': s['max_pressure_pa'], 'top_pressure_theory': s['max_pressure_pa'],
            'entry_pressure': s['entry_pressure_pa']}


def torque_at_force_model(x, a):
    """The friction at which the model gives the measured force, then the torque there."""
    flow = a['flow_factor'] * mean_flow_stress_pa(270.8e6, 77.7, 0.143, x['entry_m'], x['exit_m'])
    width = x['width_m'] * (1 + a['spread'])
    target = a['force_factor'] * x['force_n_per_m'] * x['width_m']

    def at(mu):
        return _bite(x['entry_m'], x['exit_m'], width, x['radius_m'], flow, mu,
                     a['roll_modulus_pa'])['slab']

    last = first = None
    for mu in FRICTION_GRID:
        try:
            s = at(mu)
        except ValueError:
            if last is None:
                continue                      # too little friction to draw the strip in
            break
        f = s['separating_force_n']
        first = first or (mu, f)
        if f >= target:
            if last is None:
                raise ValueError(
                    f'the model\'s lowest force ({f / 1e3:.3g} kN at friction {mu:g}, the least that '
                    f'draws the strip in) is above the measured {target / 1e3:.3g} kN')
            lo, hi = last[0], mu
            for _ in range(40):
                mid = 0.5 * (lo + hi)
                if at(mid)['separating_force_n'] < target:
                    lo = mid
                else:
                    hi = mid
            s = at(0.5 * (lo + hi))
            return {'torque': 2 * s['torque_per_work_roll_nm'] / x['width_m'],
                    '_friction': 0.5 * (lo + hi), '_forward_slip': s['forward_slip_fraction']}
        last = (mu, f)
    if last is None:
        raise ValueError('the roll-gap model accepts the pass at no friction up to 0.5')
    raise ValueError(f'the model\'s highest force ({last[1] / 1e3:.3g} kN at friction {last[0]:g}) is '
                     f'below the measured {target / 1e3:.3g} kN')


def chain_modes(masses, stiffnesses):
    """Undamped modes of masses in a line between two walls: [(Hz, shape scaled to 1)]."""
    m, k = masses, stiffnesses

    def below(w2):
        n, d = 0, None
        for i in range(len(m)):
            d = k[i] + k[i + 1] - w2 * m[i] - (0.0 if d is None else k[i] ** 2 / d)
            d = d or -1e-300                  # exactly on a mode of the part before it
            n += d < 0
        return n

    out = []
    top = 2 * max((k[i] + k[i + 1]) / m[i] for i in range(len(m)))
    for j in range(len(m)):
        lo, hi = 0.0, top
        for _ in range(100):
            mid = 0.5 * (lo + hi)
            lo, hi = (lo, mid) if below(mid) > j else (mid, hi)
        w2 = 0.5 * (lo + hi)
        x = [0.0, 1.0]
        for i in range(len(m) - 1):
            x.append(((k[i] + k[i + 1] - w2 * m[i]) * x[-1] - k[i] * x[-2]) / k[i + 1])
        big = max(x[1:], key=abs)
        out.append((math.sqrt(w2) / (2 * math.pi), [v / big for v in x[1:]]))
    return out


def stack_model(x, a):
    law = THICK_STACK_LAW if a['thick_stack'] else {'kind': 'published', 'name': wound_roll.OND20_LAW}
    return {'modulus': wound_roll.radial_modulus_pa(law, x['pressure_pa'], hoop_modulus_pa=70e9,
                                                    thickness_m=x['gauge_m'])}


def stretch_model(x, a):
    """Stretch = force / mill modulus, the straight line of the tool's gauge equations; the
    modulus is that of a stand with two like springs per half."""
    m = a['mill_modulus_n_m']
    s = x['force_n'] / StandModel(1.0, 1.0, 4 * m, 4 * m, 0.0, 0.0).mill_modulus_n_m
    return {'stretch': s, 'stretch_offset': s + x['offset_m']}


MODELS = {'N-01': film_model, 'N-02': force_torque_model, 'N-04': torque_at_force_model,
          'N-06': stack_model, 'N-07': stretch_model}


# --------------------------------------------------------------------------- family N
def judge(measured, base, ends, uncertainty):
    """The outcome from the shown values: ``ends`` are the model at the assumptions' ends."""
    def inside(v):
        return abs(v / measured - 1) <= uncertainty + 1e-12
    if inside(base):
        moved = any(abs(v / base - 1) > uncertainty for v in ends)
        return NOT_DECISIVE if moved else WITHIN
    crossed = any(inside(v) or (v > measured) != (base > measured) for v in ends)
    return NOT_DECISIVE if crossed else OUTSIDE


def run_number_case(case):
    model = MODELS[case.id]
    base_a = {a.key: a.value for a in case.assumptions}
    out = []
    for row in case.rows:
        published = row.published
        try:
            base = model(row.inputs, base_a)
        except ValueError as exc:
            out += [{'case': case.id, 'row': row.label, 'series': row.series, 'quantity': q.key,
                     'published': published[q.key], 'model': None, 'ratio': None,
                     'outcome': f'{NOT_RUNNABLE}: {exc}', 'sensitivity': [], 'matters_most': None,
                     'readings': [], 'extra': {}} for q in case.quantities]
            continue
        ends = []
        for a in case.assumptions:
            for v in (a.low, a.high):
                if v == a.value:
                    continue
                try:
                    ends.append((a, v, model(row.inputs, dict(base_a, **{a.key: v})), None))
                except ValueError as exc:
                    ends.append((a, v, None, str(exc)))
        for q in case.quantities:
            b, m = base[q.key] * q.scale, published[q.key]
            sens = [{'assumption': a.key, 'at': v, 'model': None if r is None else r[q.key] * q.scale,
                     'change': None if r is None else r[q.key] / base[q.key] - 1, 'refused': why}
                    for a, v, r, why in ends]
            known = [s for s in sens if s['model'] is not None]
            most = max(known, key=lambda s: abs(s['change']))
            outcome = (f'{NOT_DECISIVE}: {q.undecided}' if q.undecided else
                       judge(m, b, [s['model'] for s in known], q.uncertainty))
            readings = []
            if q.side_by_side:
                key, values = q.side_by_side
                for v, words in values:
                    r = b if v == base_a[key] else next(
                        s['model'] for s in sens if (s['assumption'], s['at']) == (key, v))
                    readings.append({'words': words, 'model': r, 'ratio': r / m})
            out.append({'case': case.id, 'row': row.label, 'series': row.series, 'quantity': q.key,
                        'published': m, 'model': b, 'ratio': b / m, 'outcome': outcome,
                        'sensitivity': sens, 'matters_most': most['assumption'],
                        'readings': readings,
                        'extra': {k[1:]: v for k, v in base.items() if k.startswith('_')}})
    return out


# --------------------------------------------------------------------------- family F
def fault_run_case(case, run):
    """The case file of a run: the tool's typical mill, what the source prints, and only the
    observations the source gives."""
    c = copy.deepcopy(next(p['case'] for p in band_plain.presets() if p['id'] == case.mill))
    c['name'] = f'published case {case.id} {run.label}'.strip()
    for key, value, _ in case.printed:
        node = c
        *path, last = key.split('.')
        for k in path:
            node = node[k]
        if last not in node:
            raise KeyError(key)
        node[last] = value
    ob = c['observation']
    if run.kind != band_faults.BANDS:
        ob[band_faults.KIND_KEY] = run.kind
    ob.update(copy.deepcopy(run.observation))
    return band_plain.apply_profile(c, 'quick')[0]


def _listed(result, kind):
    """[(id, title, level key, answers that speak for it)] in the tool's order."""
    if kind == band_faults.BANDS:
        return [(h['id'], h['title'], h['score'],
                 sum(e['verdict'] == 'SUPPORTS' for e in h['evidence'])) for h in
                sorted(result['hypotheses'], key=lambda h: h['rank'])]
    return [(r['id'], r['name'], (r['standing'], r['n_for']), r['n_for'])
            for r in result['fault_view']['rows']]


def place_of(listed, cause):
    ids = [x[0] for x in listed]
    if cause not in ids:
        return {'id': cause, 'place': None, 'level_from': None, 'level_to': None, 'speaks_for': 0,
                'title': cause}
    i = ids.index(cause)
    same = [j for j, x in enumerate(listed) if x[2] == listed[i][2]]
    return {'id': cause, 'title': listed[i][1], 'place': i + 1, 'level_from': min(same) + 1,
            'level_to': max(same) + 1, 'speaks_for': listed[i][3]}


def fault_outcome(places, has_entry):
    if not has_entry:
        return NO_ENTRY
    p = min(places, key=lambda x: x['place'] or 10 ** 6)
    if p['place'] is None:
        return NOT_LISTED
    if not p['speaks_for']:
        return NOTHING_SPEAKS
    return TOP_THREE if p['place'] <= 3 else LOWER


def run_fault_case(case):
    out = []
    for run in case.runs:
        row = {'case': case.id, 'run': run.label, 'kind': run.kind}
        try:
            result = band_diagnosis.diagnose(fault_run_case(case, run))
        except (ValueError, ArithmeticError) as exc:
            out.append(dict(row, outcome=f'{NOT_RUNNABLE}: {exc}', places=[], first=None, n=0))
            continue
        listed = _listed(result, run.kind)
        places = [place_of(listed, c) for c in run.causes or run.nearest]
        level = sum(x[2] == listed[0][2] for x in listed)
        out.append(dict(row, outcome=fault_outcome(places, bool(run.causes)), places=places,
                        first={'id': listed[0][0], 'title': listed[0][1], 'level_with': level - 1},
                        n=len(listed)))
    return out


def run_all():
    pc.validate()
    return {'numbers': [r for c in pc.NUMBER_CASES if c.status == pc.ENTERED
                        for r in run_number_case(c)],
            'faults': [r for c in pc.FAULT_CASES for r in run_fault_case(c)]}


# --------------------------------------------------------------------------- our reading of misses
# written after the run, about the outcome only; nothing in the engine or the data follows from it
READINGS = {
    ('N-01', 'film'):
        'Two things. The tool takes the inlet as a straight wedge. That holds while the film is thin '
        'beside half the draft; here it is up to 2.4 times half the draft, and the thesis itself says '
        'the roll curve matters then. On the 0.43 mm strip the film measured is also well below the '
        "thesis's own theory, by a factor 1.25 to 2.1. A foil-mill film is a small part of the draft, "
        'so the first point should matter less there; the second is open.',
    ('N-01', 'theory'):
        'Same oil, same gauges, two formulas: the tool\'s has no roll curve and no shortage of oil, '
        'the thesis\'s has both. They are close at low speed and part as the film grows.',
    ('N-02', 'force'):
        'Not a verdict on the tool. The table does not fit the rest of its own thesis: on 100 mm the '
        "printed force is a mean pressure of 177 and 204 MPa, while the thesis's own pressure curves "
        'for the same two tests have means of about 305 to 370 MPa. The table fits about half the '
        'system: a strip of about 50 mm, or one of two load cells. The thesis does not say which.',
    ('N-02', 'torque'):
        'Same doubt as the force: both rolls on about 50 mm, or one roll on 100 mm.',
    ('N-02', 'lever', 'lubricated'):
        'Model form, as in N-04: for the force it gives, the tool gives 14 % too much torque. This '
        'needs no width, but it takes the printed force and torque as belonging to the same half.',
    ('N-02', 'mean_pressure', 'lubricated'):
        'Close to the limit: 11 % above the pin, which the thesis says reads low near the exit, and '
        "equal to the author's own calculation.",
    ('N-02', 'top_pressure'):
        'The tool has a pressure peak that the pin does not show; the author\'s own calculation has '
        'it too, and higher. The thesis says the pin reads low near the exit.',
    ('N-02', 'entry_pressure'):
        'Model form: the tool takes one mean yield stress for the whole bite, so it starts too high '
        'at the entry, where the strip has not hardened yet. The mean over the bite is close.',
    ('N-04', 'torque'):
        'Model form: one constant friction gives the force, and then 7 to 16 % too much torque at '
        'every point. The tool overstates the torque, or the friction it needs for the force, on '
        'this mill.',
    ('N-06', 'modulus', '10 µm foil'):
        'Model form at low pressure: the source finds a constant stiffness of 140 MPa up to 1 MPa, '
        'the tool\'s law keeps falling. From 2 MPa up the two are close.',
    ('N-06', 'modulus', '35 µm foil'):
        'Outside the law\'s scope: the tool uses it from 9 to 20 µm and flags other gauges. The case '
        'shows the flag is needed: a 35 µm stack is 1.5 to 2.7 times stiffer.',
    ('N-07', 'stretch'):
        'Model form: a mill is soft at low force and stiffens. One modulus from zero force gives a '
        'third to two thirds of the real stretch. The tool is safe for small changes about a working '
        'force, not for setting a gap from zero.',
    ('N-07', 'stretch_offset'):
        "With the authors' offset the line fits from about 70 kN up and is too high below, where the "
        'real curve bends.',
}
FAULT_READINGS = {
    ('F-01', ''): 'No entry for an intermediate roll. What the case could still test fails: with '
                  'marks back after every roll change the tool puts a mill vibration first, not a '
                  'pattern from the roll grinder. It has no spacing or grinder data to go on.',
    ('F-02', ''): 'No entry for a side support roll. The rule under test works: a spacing that stays '
                  'when the speed doubles puts both mill vibrations far down. Herringbone comes first '
                  'only because 5.35 mm is close to the contact length of the typical mill we had to '
                  'assume.',
    ('F-03', ''): 'A hit, but not through the stand model: for the typical sheet mill assumed here the '
                  'tool computes 150 Hz. 290 Hz passes on the general range of 90 to 300 Hz, near its '
                  'upper end. The strongest point, the speed margin, also comes from the assumed '
                  'mill, not from the source.',
    ('F-07', 'holes'): 'Missing question: "follows the coil" is not asked for holes, so nothing '
                       'speaks for any of the six entries.',
    ('F-07', 'roll marks'): 'Level in points with herringbone, which is ahead on the reduction and '
                            'oil film of the typical foil mill, not on anything seen.',
    ('F-08', ''): 'Not evidence that the tool finds such faults: the entry for residue from the oil was '
                  'written after this case and from the same source. It stands level with three '
                  'others: the look is the only answer that speaks for it.',
    ('F-09', 'read as pressed points'): 'The lane spacing, the clue that solved it, is not used.',
    ('F-09', 'read as black spots'): 'The nearest entry leads, but on the look alone; the lane '
                                     'spacing is not used.',
    ('F-10', ''): 'A hit on the look. The entry speaks of a burr, a turned or a thick edge; it names '
                  'neither of the two causes the trials found, first-pass draft and winding tension.',
    ('F-11', 'sag'): 'Air between the laps comes first with two answers for it. The paper names air '
                     'as one reason for the sag, so the advice is not wrong, but the sag itself is '
                     'fourth.',
    ('F-14', ''): 'The nearest entry leads. Its check, the repeat length against the roll, would fit '
                  'here too and point to the roll body; the source is the bearing sleeve.',
    ('F-15', ''): 'Not a real hit: nine entries stand level on "along the strip" and the place among '
                  'them is the order of the list.',
}


def reading(row):
    k = (row['case'], row['quantity'])
    return READINGS.get(k + (row['series'],)) or READINGS.get(k, '')


# --------------------------------------------------------------------------- the document
DOC_PATH = 'docs/validation/published-cases.md'
HOW = {'FT': 'full text, the parts named', 'EX': 'extract', 'VP': 'vendor or trade page',
       'AB': 'abstract', 'note': 'research note of this repository'}
ORDER = (WITHIN, NOT_DECISIVE, OUTSIDE)


def _n(v):
    if v is None:
        return '-'
    return f'{v:.3g}' if abs(v) < 1000 else f'{v:.4g}' if abs(v) < 1e4 else f'{v:.0f}'


_SHOWN = {'Pa': (1e-6, 'MPa'), 'N/m': (1e-6, 'kN/mm')}


def _with_unit(vs, unit):
    k, u = _SHOWN.get(unit, (1.0, unit))
    return f'{" to ".join(_n(v * k) for v in vs)} {u}'.strip()


def _span(vs):
    a, b = _n(min(vs)), _n(max(vs))
    return a if a == b else f'{a} to {b}'


def _table(head, rows):
    esc = [[str(c).replace('|', '/').replace('\n', ' ') for c in r] for r in rows]
    return ['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)] + [
        '| ' + ' | '.join(r) + ' |' for r in esc] + ['']


def _tally(rows):
    keys = [r['outcome'].split(':')[0] for r in rows]
    if len(keys) == 1 or len({r['outcome'] for r in rows}) == 1 and ':' in rows[0]['outcome']:
        return rows[0]['outcome']
    return ', '.join(f'{k} {keys.count(k)} of {len(keys)}' for k in ORDER + (NOT_RUNNABLE,)
                     if k in keys)


def _groups(numbers):
    out = {}
    for r in numbers:
        out.setdefault((r['case'], r['quantity'], r['series']), []).append(r)
    return out


def _place_words(p):
    if p['place'] is None:
        return f'{p["title"]}: not listed'
    level = '' if p['level_from'] == p['level_to'] else (
        f', level with places {p["level_from"]} to {p["level_to"]}')
    return f'{p["title"]}: place {p["place"]}{level}'


def _by_reading(rows, key, tail=''):
    return '; '.join(f'{_span([r["readings"][i][key] for r in rows])}{tail} {x["words"]}'
                     for i, x in enumerate(rows[0]['readings']))


def _model_cell(rows, unit):
    if not rows:
        return '-'
    if rows[0]['readings']:
        return _by_reading(rows, 'model', f' {unit}')
    return f'{_span([r["model"] for r in rows])} {unit}'.strip()


def _ratio_cell(rows):
    if not rows:
        return '-'
    return _by_reading(rows, 'ratio') if rows[0]['readings'] else _span([r['ratio'] for r in rows])


def summary(results):
    """Counts of the outcomes, for the document and the tests."""
    num, flt = results['numbers'], results['faults']
    measured = {(c.id, q.key) for c in pc.NUMBER_CASES for q in c.quantities if q.kind == 'measured'}
    m = [r['outcome'].split(':')[0] for r in num if (r['case'], r['quantity']) in measured]
    o = [r['outcome'].split(':')[0] for r in num if (r['case'], r['quantity']) not in measured]
    f = [r['outcome'].split(':')[0] for r in flt]
    top = [r for r in flt if r['outcome'] == TOP_THREE]
    return {'measured': {k: m.count(k) for k in sorted(set(m))},
            'model_values': {k: o.count(k) for k in sorted(set(o))},
            'faults': {k: f.count(k) for k in sorted(set(f))},
            'top_three_by_list_order_only': sum(
                min(p['level_to'] for p in r['places']) > 3 for r in top)}


def render(results):
    by_id = {c.id: c for c in pc.NUMBER_CASES}
    s = summary(results)
    out = ['# Published cases', '',
           '<!-- generated by python -m physicroll.published_check --write; do not edit by hand -->',
           '',
           'This page runs the tool on cases other people published: measured passes on other mills, '
           'and faults whose cause was found. It shows where the tool agrees and where it does not.',
           '',
           '- What it is: agreement with published cases, on other mills, alloys and decades.',
           '- What it is not: agreement with your mill. No trust level in the app changes because of '
           'this page.',
           '- Nothing in the tool was changed to make a case pass. A miss stays a miss.',
           '- What a source does not give is assumed. Each assumption has a range, set before the '
           'first run except for the strip width of N-02, and the page shows how far it moves the '
           'answer.',
           '- Two set-ups were completed after the first run. N-04 is run as wide strip, because the '
           'tool refuses the narrow strip of the test. N-07 has a second comparison with an offset '
           'its authors print; the first comparison stays beside it.',
           '- Two sources were read again after the first run. N-05 was withdrawn: its tables do not '
           'give its own frequencies. In N-02 the strip width is not printed for the two tests, so '
           'its force and torque are shown on both readings and settle nothing; comparisons that '
           'need no width were added.',
           '- "Our reading" is our opinion on why a case missed. It is not a finding of the source.',
           '', '## In short', '']
    m = s['measured']
    out += [f'- Numbers against a measurement: {sum(m.values())} comparisons. Within: '
            f'{m.get(WITHIN, 0)}. Outside: {m.get(OUTSIDE, 0)}. Not decisive: '
            f'{m.get(NOT_DECISIVE, 0)}. Not runnable: {m.get(NOT_RUNNABLE, 0)}.',
            f'- They come from {len({r["case"] for r in results["numbers"]})} papers, so rows of one '
            'paper are not independent; the 12 rows of N-07 count twice, without and with an offset, '
            'and the pressures of N-02 are three readings of one curve.',
            f'- {sum(bool(r["readings"]) for r in results["numbers"])} of the "not decisive" are '
            'open because of the source (force and torque of N-02), not '
            'because of an assumption of ours.']
    f = s['faults']
    out += [f'- Faults: {len(results["faults"])} runs of {len(pc.FAULT_CASES)} cases. Confirmed cause '
            f'in the top three: {f.get(TOP_THREE, 0)}, of which '
            f'{s["top_three_by_list_order_only"]} by the order of the list only. Listed lower: '
            f'{f.get(LOWER, 0)}. No answer speaks for it: {f.get(NOTHING_SPEAKS, 0)}. No entry in the '
            f'tool: {f.get(NO_ENTRY, 0)}.', '',
            '## Numbers', '',
            'Ratio is model over published value. "Within" means inside the uncertainty of the '
            'measurement; where the source states none, inside 10 %. "Not decisive" means an '
            'assumption could change the verdict.', '']
    rows = []
    for (cid, qk, series), g in _groups(results['numbers']).items():
        c = by_id[cid]
        q = next(q for q in c.quantities if q.key == qk)
        ok = [r for r in g if r['model'] is not None]
        most = [r['matters_most'] for r in ok]
        name = max(sorted(set(most)), key=most.count) if most else None
        what = next((a.what for a in c.assumptions if a.key == name), '-')
        rows.append([cid, f'{c.source_id or "no id"}; {HOW[c.read_level]}',
                     f'{q.name} ({q.kind}), {series}, {len(g)} row{"s" if len(g) > 1 else ""}',
                     f'{_span([r["published"] for r in g])} {q.unit}'.strip(),
                     _model_cell(ok, q.unit), _ratio_cell(ok), _tally(g), what])
    out += _table(('case', 'source, how read', 'what is compared', 'published', 'model', 'ratio',
                   'outcome', 'assumption that matters most'), rows)
    out += ['### Our reading of the misses', '']
    seen = []
    for (cid, qk, series), g in _groups(results['numbers']).items():
        t = reading(g[0])
        if any(r['outcome'] != WITHIN for r in g) and t and t not in seen:
            seen.append(t)
            q = next(q for q in by_id[cid].quantities if q.key == qk)
            where = f', {series}' if (cid, qk, series) in READINGS else ''
            out.append(f'- {cid}, {q.name}{where}: {t}')
    out += ['', '### Sources and assumptions', '']
    for c in pc.NUMBER_CASES:
        if c.status != pc.ENTERED:
            continue
        out += [f'**{c.id}. {c.title}.** {c.reference}. Read: {c.read_words}. Numbers from: '
                f'{c.where}. Uncertainty: '
                + '; '.join(dict.fromkeys(q.uncertainty_words for q in c.quantities)) + '.', '']
        if c.run_note:
            out += [f'Run: {c.run_note}', '']
        out += [f'Not entered: {c.not_entered}', '']
        g = [r for r in results['numbers'] if r['case'] == c.id]
        rows = []
        for a in c.assumptions:
            ch = [x['change'] for r in g for x in r['sensitivity']
                  if x['assumption'] == a.key and x['change'] is not None]
            rows.append([a.what, _with_unit([a.value], a.unit),
                         _with_unit([a.low, a.high], a.unit), a.why, a.origin,
                         f'{min(ch + [0]) * 100:+.1f} to {max(ch + [0]) * 100:+.1f} %'])
        out += _table(('assumption', 'value', 'range', 'why', 'from',
                       'moves the model by (all rows)'), rows)
    out += ['### Every row', '',
            'The last column gives the model at the two ends of the assumption that moves it most.', '']
    rows = []
    for r in results['numbers']:
        q = next(q for q in by_id[r['case']].quantities if q.key == r['quantity'])
        ends = [x['model'] for x in r['sensitivity'] if x['assumption'] == r['matters_most']
                and x['model'] is not None]
        rows.append([r['case'], r['row'], q.key.replace('_', ' '), _n(r['published']),
                     _by_reading([r], 'model') if r['readings'] else _n(r['model']),
                     _by_reading([r], 'ratio') if r['readings'] else
                     '-' if r['ratio'] is None else f'{r["ratio"]:.2f}', r['outcome'],
                     f'{_span(ends + [r["model"]])} {q.unit}'.strip() if ends else '-'])
    out += _table(('case', 'row', 'quantity', 'published', 'model', 'ratio', 'outcome',
                   'model over that range'), rows)
    out += ['## Faults with a confirmed cause', '',
            'Each case gives the tool only what the source says was seen. Everything else stays '
            'unanswered. The mill is the tool\'s typical foil or sheet mill, except for what the '
            'source prints; the source\'s own mill is rarely described. Bands are run in the quick '
            'profile of the app. "Level" means the same points: the order inside such a group says '
            'nothing.', '']
    rows = []
    for r in results['faults']:
        c = pc.fault_case(r['case'])
        run = next(x for x in c.runs if x.label == r['run'])
        lead = '-' if r['first'] is None else r['first']['title'] + (
            f' (level with {r["first"]["level_with"]} more)' if r['first']['level_with'] else '')
        rows.append([c.id + (f', {run.label}' if run.label else '')
                     + (' (carry-over, steel)' if c.carry_over else ''), run.kind, run.observed,
                     f'{c.cause} [{c.grade}]', r['outcome'],
                     ('' if run.causes else 'nearest: ') + '; '.join(map(_place_words, r['places'])),
                     lead])
    out += _table(('case', 'kind', 'observed', 'confirmed cause', 'outcome', 'where the tool put it',
                   'what it put first'), rows)
    out += ['In brackets: A a change was made and the fault went; B a measurement found the cause; C '
            'the authors state it.', '', '### Our reading', '']
    for r in results['faults']:
        t = FAULT_READINGS.get((r['case'], r['run']))
        if t:
            out.append(f'- {r["case"]}{", " + r["run"] if r["run"] else ""}: {t}')
    out += ['', '### Sources and fairness', '']
    rows = []
    for c in pc.FAULT_CASES:
        rows.append([c.id, f'{c.title}. {c.reference}', f'{HOW[c.read_level]}: {c.read_words}',
                     c.product, c.confirmed, c.fair,
                     '; '.join(dict.fromkeys(x.not_entered for x in c.runs if x.not_entered)),
                     '; '.join(w for _, _, w in c.printed) or 'nothing'])
    out += _table(('case', 'source', 'how read', 'product', 'how confirmed', 'fair test?',
                   'left unanswered', 'mill values from the source'), rows)
    out += ['## Cases to obtain', '']
    out += _table(('case', 'what', 'what is missing'),
                  [[c.id, f'{c.title}. {c.reference}', c.reason] for c in pc.NUMBER_CASES
                   if c.status == pc.TO_OBTAIN]
                  + [[f'fault, {k}', w, why] for w, k, why in pc.FAULTS_TO_OBTAIN])
    out += ['## Not usable', '']
    out += _table(('case', 'why'), [[c.id, f'{c.title}: {c.reason}'] for c in pc.NUMBER_CASES
                                    if c.status == pc.NOT_USABLE])
    out += ['Numbers that look usable and are not:', '']
    out += _table(('source', 'why'), [[a, w] for a, _, w in pc.WARNED])
    out += ['## What the set cannot test yet', '', 'No usable published case was found for:', '']
    out += [f'- {t}' for t in pc.NOT_TESTED]
    out += ['', '## Confirmed causes with no entry in the tool', '']
    out += [f'{i}. {t}' for i, t in enumerate(pc.NO_ENTRY_CAUSES, 1)]
    out += ['', '## Marks per backup-roll turn in published cases', '']
    out += _table(('marks per turn', 'what is published', 'kind of evidence'), pc.MARKS_PER_TURN)
    out += ['No confirmed case with 2 to 11 evenly spaced marks per backup-roll turn was found.', '',
            'Limits of this answer: about a dozen subject searches; some journals were reached at '
            'abstract level only. Roll-shop gauges that measure across a diameter cannot see shapes '
            'with 3, 5 or 7 lobes, so such a roll would not show in a grinder report. That nothing '
            'was found does not show that it never happens. The tool\'s ranking was not changed.', '']
    return '\n'.join(out)


def _text(results):
    lines = [f'{r["case"]:5} {r["row"][:44]:44} {r["quantity"]:15} {_n(r["published"]):>8} '
             f'{_n(r["model"]):>8} {_n(r["ratio"]):>6}  {r["outcome"]}' for r in results['numbers']]
    lines += [f'{r["case"]:5} {r["run"][:24]:24} {r["kind"]:10} {r["outcome"]}; '
              + '; '.join(map(_place_words, r['places']))
              + f'; first: {(r["first"] or {}).get("title", "-")}' for r in results['faults']]
    return '\n'.join(lines + [json.dumps(summary(results))])


def main(argv=None):
    ap = argparse.ArgumentParser(prog='python -m physicroll.published_check',
                                 description='Run the published cases and record the outcomes.')
    g = ap.add_mutually_exclusive_group()
    g.add_argument('--write', metavar='PATH', help=f'write the document ({DOC_PATH})')
    g.add_argument('--check', metavar='PATH', help='exit 1 if the document differs')
    g.add_argument('--json', action='store_true', help='print every row with its sensitivities')
    args = ap.parse_args(argv)
    results = run_all()
    if args.write:
        with open(args.write, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(render(results))
        print(f'wrote {args.write}')
    elif args.check:
        with open(args.check, encoding='utf-8') as fh:
            same = fh.read().replace('\r\n', '\n') == render(results)
        print('up to date' if same else f'{args.check}: out of date')
        return 0 if same else 1
    else:
        print(json.dumps(results, indent=1, ensure_ascii=False) if args.json else _text(results))
    return 0


if __name__ == '__main__':
    sys.exit(main())
