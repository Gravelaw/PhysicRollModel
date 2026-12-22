"""After the mill (issue 95 rank 9, items 3A, 3B and 3C of
plant-gaps-equipment-automation-downstream.md): ``setup_check.surface_for_coating`` and
``setup_check.final_anneal``.

Published figures set beside the set-up check, no limit and no verdict: both blocks are formed
after everything that reads the rows of the table, each in its own guard, and nothing reads them
(no tally, headline, closest margin, flag, sensitivity run or recipe). A block that does not apply
is not in the result.

**Surface for coating** (``coating_section``), battery collector foil only (``BATTERY``):

- under the product's wetting requirement, what is published to move the wetting value and by how
  much (``MOVERS``); the two answers choose which lines apply. No wetting value is computed.
- the roughness: "roll roughness about equals foil roughness after one pass" [PK-S3; PK-S27]
  carried to the window of one patent claim, Ra 0.15 to 2.0 um [P4-US974 EX]. Only from a roll
  roughness that was entered, never from a starting point's typical value.

**Final anneal** (``anneal_section``), annealed products only (``annealed``): the rule of JP
H06-108209 A [GP-D2 EX: claims and examples through a machine translation, the table values did
not come through]::

    0.1 <= w / sqrt(Ra t) <= 0.6      w the coil width in m, Ra the mean of both faces in um,
                                      t the anneal time in h

with the anneal at or above the distillation end point of the rolling oil. Read as a time
[computed in the note]: ``t >= w^2 / (0.36 Ra)`` and ``t <= w^2 / (0.01 Ra)``. The roughness is
the strip roughness entered (an Rq, read as Ra), else the roll roughness entered.

``setup_check.after_mill`` (optional; kept in the validated case only when a value is entered)::

    {"corona_at_slitter": <true|false>, "time_to_coating_s": <0..1e9>,
     "oil_distillation_end_point_k": <350..800>, "anneal_temperature_k": <300..900>,
     "anneal_time_s": <above 0, up to 1e8>, "provenance": "<text>"}
"""
import math

from . import band_process as bproc

STATUS = 'PUBLISHED_FIGURES_NO_LIMIT'
TIE_REL = 1e-9                     # a value at the end of a range is in it (setup_check.TIE_REL)

# -------------------------------------------------------------------- which product shows what
BATTERY = ('battery_collector_foil', 'battery_thick_collector_foil',
           'battery_carbon_coated_base_foil')
# how the soft (annealed) condition is written: the catalogue's "O" and "soft", and "annealed"
SOFT_WORDS = ('o', 'soft', 'dead soft', 'annealed')


def is_soft(temper):
    """Whether a temper text names the fully annealed condition."""
    return isinstance(temper, str) and ' '.join(
        temper.replace('-', ' ').split()).casefold() in SOFT_WORDS


def always_annealed():
    """The catalogue products whose only temper is the soft one."""
    from . import band_products as bprod
    return tuple(p.id for p in bprod.products()
                 if p.id not in BATTERY and p.tempers and all(is_soft(t.name) for t in p.tempers))


def annealed(product_id, temper):
    """None, or where "annealed" comes from: ``'ENTERED_TEMPER'`` (the temper entered is O or
    soft) or ``'CATALOGUE'`` (none entered, and the catalogue lists the soft temper only). Never
    for battery collector foil, which is delivered hard."""
    if product_id in BATTERY:
        return None
    if isinstance(temper, str) and temper.strip():
        return 'ENTERED_TEMPER' if is_soft(temper) else None
    return 'CATALOGUE' if product_id in always_annealed() else None


# --------------------------------------------------------------------------------- the inputs
KEYS = ('corona_at_slitter', 'time_to_coating_s', 'oil_distillation_end_point_k',
        'anneal_temperature_k', 'anneal_time_s')
DAY_S = 86400.0
_RANGE = {'time_to_coating_s': (0.0, True, 1.0e9, 'a time from 0 to 1e9 s'),
          'oil_distillation_end_point_k': (350.0, True, 800.0, 'a temperature from 350 to 800 K'),
          'anneal_temperature_k': (300.0, True, 900.0, 'a temperature from 300 to 900 K'),
          'anneal_time_s': (0.0, False, 1.0e8, 'a time above 0, up to 1e8 s')}


def validate_inputs(v):
    """``setup_check.after_mill``: null (or no value given) gives None; else the values and
    their provenance. Raises ValueError."""
    w = 'setup_check.after_mill'
    if v is None:
        return None
    if not isinstance(v, dict):
        raise ValueError(f'{w} must be an object or null')
    extra = sorted(set(v) - set(KEYS) - {'provenance'})
    if extra:
        raise ValueError(f'{w} has unknown keys {extra}; allowed: {list(KEYS) + ["provenance"]}')
    out = {}
    for k in KEYS:
        x = v.get(k)
        if x is not None:
            if k == 'corona_at_slitter':
                if not isinstance(x, bool):
                    raise ValueError(f'{w}.{k} must be true, false or null')
            else:
                lo, closed, hi, words = _RANGE[k]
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


# ------------------------------------------------------------------------------ the roughness
ROLL_KEYS = (('tribology', 'surface_finish', 'roll_roughness_rq_m'),
             ('lubrication', 'roll_roughness_rq_m'))
STRIP_KEYS = (('tribology', 'surface_finish', 'strip_roughness_rq_m'),
              ('lubrication', 'strip_roughness_rq_m'))


def _typical(case):
    """The keys of a case built in the app that still hold the starting point's value (a case
    file without the app's origin note states its own values)."""
    notes = [n for n in case.get('notes') or [] if isinstance(n, str)]
    if not any(n.startswith('Band app: value origins') for n in notes):
        return set()
    from . import band_plain
    return {k for k, o in band_plain.value_origins(case).items() if o == 'preset'}


def _entered(case, keys, typical):
    """The first of the keys with an entered value above 0; None when none was entered."""
    for path in keys:
        cur = case
        for k in path:
            cur = cur.get(k) if isinstance(cur, dict) else None
        if bproc._is_num(cur) and cur > 0 and '.'.join(path) not in typical:
            return cur
    return None


# -------------------------------------------------------------------------- surface for coating
COATING_TITLE = 'Surface for coating'
COATING_STATEMENT = ('Published figures beside the product\'s requirements: no limit, and not '
                     'counted in the marks above.')
NO_PREDICTION = 'The tool does not predict the wetting value.'
MOVERS_LEAD = 'What is published to move it:'
PENS = ('Test pens of three makes read differently on the same foil, so compare values from one '
        'make only (a journal article of which only the introduction was read).')
MOVERS_NOTE = ('Most of these sizes are from patents, read as excerpts or summaries. They are not '
               'measurements on your foil and do not add up.')
NO_REQUIREMENT = ('No wetting requirement with a number is listed for this product; the lines '
                  'below are for bare collector foil.')
# (id, text, how it was read in words, source ids). The sizes as the note gives them; 1 dyn/cm is
# 1 mN/m. ``storage_day`` and ``storage_100`` and ``corona`` are chosen by the answers.
MOVERS = (
    ('additive', 'Additive in the rolling oil: 29 to 30 mN/m with 3.5 % additive, 28 mN/m with '
     '8 %.', 'two patents, from excerpts', ('PT-T29', 'PT-T30')),
    ('storage_day', 'The first day after rolling: a foil that starts above 32 mN/m can fall below '
     '30 within 12 to 24 hours.', 'two patents, from excerpts', ('PT-T29', 'PT-T30')),
    ('storage_100', '100 days in store (25 °C, 50 % humidity): with the patent\'s own oil, corona '
     'treatment and 5 to 7 hours at 40 to 45 °C, three foils went from 32 to 31, 33 to 32 and 35 '
     'to 35 mN/m; five foils with other oils lost 3 to 6 mN/m.', 'a patent, from an excerpt',
     ('GP-D7',)),
    ('corona', 'Corona treatment at the slitter: 1 to 3 mN/m more. In a laboratory it took '
     'untreated foil from 37 to above 72 mN/m.', 'a patent, from an excerpt; the laboratory '
     'figure from an abstract', ('BF-S12', 'GP-D13')),
    ('vacuum', 'Cleaning with a light oil, then 2 to 10 hours at 100 °C under vacuum: above 36 '
     'mN/m.', 'a patent, from a summary', ('GP-D6',)),
    ('carry_over', 'Less oil carried out of the mill (shields at the backup roll, air nozzles at '
     'the roll gap): no size is given.', 'a patent, from an abstract', ('GP-D11',)))
STORAGE_POINT_DAYS = 100.0
WINDOW_RA_M = (0.15e-6, 2.0e-6)           # P4-US974, claims
FINISH_ROLL_RA_UM = (0.04, 0.135)         # GP-D7 0.04-0.05; BF-S11 ... BF-S16 0.07-0.135
PRODUCER_RA_UM = (0.07, 0.22)             # BF-S9
WINDOW_WORDS = 'the window one patent claims for coating, Ra 0.15 to 2.0 µm'
RELATIONS = {'BELOW': 'below', 'INSIDE': 'inside', 'ABOVE': 'above'}
ROUGHNESS_MISSING = ('Enter "Work-roll roughness Rq" (step "Your mill", under "Rolling oil") to '
                     'see the foil roughness it implies beside the published window for coating. '
                     'A typical value is not used here.')
ROUGHNESS_CAVEATS = (
    'You enter Rq and the window is in Ra. Rq is never the smaller of the two, so the foil\'s Ra '
    'lies at or below the figure here.',
    'The patent asks for the window both along and across the rolling direction; the tool has one '
    'roughness, without a direction.',
    'A patent\'s claim is not a requirement on your foil. The patent roughens the foil separately: '
    'published finishing rolls for battery foil have Ra 0.04 to 0.135 µm, below its window. One '
    'producer\'s patent gives its foil Ra 0.07 to 0.22 µm.')
COATING_SOURCES = (
    {'id': 'PT-T29', 'use': 'wetting against additive level and in the first day'},
    {'id': 'PT-T30', 'use': 'wetting against additive level and in the first day'},
    {'id': 'GP-D7', 'use': 'wetting at 0 and 100 days; finishing-roll Ra 0.04 to 0.05 µm (the '
     'granted form of BF-S14)'},
    {'id': 'BF-S12', 'use': 'corona at the slitter adds 1 to 3 mN/m; finishing-roll Ra 0.07 to '
     '0.135 µm'},
    {'id': 'GP-D13', 'use': 'surface energy of collector foil before and after corona, in a '
     'laboratory (the 2011 abstract)'},
    {'id': 'GP-D6', 'use': 'light oil and a hold under vacuum; 1070 at 12 µm and 1235 at 15 µm'},
    {'id': 'GP-D11', 'use': 'shields and air nozzles against oil carried out of the mill'},
    {'id': 'GP-D10', 'use': 'test pens of three makes read differently'},
    {'id': 'PK-S3', 'use': 'roll roughness about equals foil roughness after one pass'},
    {'id': 'PK-S27', 'use': 'roll roughness about equals foil roughness after one pass'},
    {'id': 'P4-US974', 'use': 'the window Ra 0.15 to 2.0 µm in both directions'},
    {'id': 'BF-S9', 'use': 'a producer\'s foil, Ra 0.07 to 0.22 µm'})
COATING_BASIS = (
    'Wetting: the published lines are listed as they stand. The answers "Corona treatment at the '
    'slitter?" and "Days between rolling and coating" only choose which lines are shown; no value '
    'is read between the published points.',
    'The 100 °C of the vacuum hold is a short hold after rolling, below the temperature at which '
    'that patent finds the foil softening (100 to 130 °C). It is not the coil temperature limit of '
    'this check.',
    'Roughness: the foil is taken to have the roughness of the final-pass work roll (about equal '
    'after one pass), and that figure is set beside the patent\'s window. In the patent, two foils '
    'with Ra 0.06 and 0.11 µm along the rolling direction missed its peel strength of 2.0 N per '
    '25 mm (1.93 and 1.98).')
COATING_LIMITATIONS = (
    'No model of wetting: no source gives the residual oil against the wetting value of battery '
    'foil as numbers, and none links the wetting value to temperature, oil grade or winding '
    'tension.',
    'One roughness is entered for the mill; whether it is that of the final pass\'s rolls is '
    'yours to say.')


def _days_words(s):
    from .setup_check import _g
    d = _g(s / DAY_S)
    return f'{d} day' + ('' if d == '1' else 's')


def _wetting(product_id, inp):
    from . import reject_register as rr
    req = ''
    for r in rr.register(product_id):
        if r['id'] == 'surface_oil_wettability' and r['limits'] and any(
                ch.isdigit() for ch in r['limits'][0]['limit_text'].partition('mN/m')[0]) and \
                'mN/m' in r['limits'][0]['limit_text']:
            req = r['limits'][0]['limit_text']
    corona, wait = inp.get('corona_at_slitter'), inp.get('time_to_coating_s')
    use = {m[0]: True for m in MOVERS}
    use['corona'] = corona is not False
    if wait is not None:
        use['storage_day'] = wait > 0
        use['storage_100'] = wait > DAY_S
    said = []
    if corona is not None:
        said.append('corona treatment at the slitter' if corona else
                    'no corona treatment, so its line is left out')
    if wait is not None:
        said.append(f'{_days_words(wait)} between rolling and coating' + (
            ', so the lines on storage are left out' if wait <= 0 else
            ', so the line on 100 days in store is left out' if wait <= DAY_S else
            ', longer than the 100 days published' if wait > STORAGE_POINT_DAYS * DAY_S * (
                1.0 + TIE_REL) else ''))
    return {'requirement': req or None,
            'requirement_sentence': (f'Wetting tension the product must have: {req}.' if req
                                     else NO_REQUIREMENT),
            'no_prediction': NO_PREDICTION, 'lead': MOVERS_LEAD,
            'answers_sentence': ('You answered: ' + '; '.join(said) + '.') if said else '',
            'movers': [{'id': i, 'text': t, 'read': read, 'sources': list(src),
                        'applies': use[i]} for i, t, read, src in MOVERS],
            'pens': PENS, 'note': MOVERS_NOTE}


def relation(v, window=WINDOW_RA_M):
    """``BELOW``, ``INSIDE`` or ``ABOVE`` a window (a value at an end is inside)."""
    lo, hi = window
    return ('BELOW' if v < lo * (1.0 - TIE_REL) else
            'ABOVE' if v > hi * (1.0 + TIE_REL) else 'INSIDE')


def _roughness(case):
    from .setup_check import q
    v = _entered(case, ROLL_KEYS, _typical(case))
    out = {'status': 'NOT_ENTERED', 'roll_roughness_rq_m': None, 'foil_roughness_m': None,
           'window_ra_m': list(WINDOW_RA_M), 'relation': None, 'sentence': ROUGHNESS_MISSING,
           'caveats': []}
    if v is None:
        return out
    rel = relation(v)
    return dict(out, status='DERIVED', roll_roughness_rq_m=v, foil_roughness_m=v, relation=rel,
                sentence=f'Roughness: the work roll you entered has Rq {q(v, "m")}. Foil comes out '
                f'about as rough as the roll, so about {q(v, "m")} too: {RELATIONS[rel]} '
                f'{WINDOW_WORDS}.', caveats=list(ROUGHNESS_CAVEATS))


def coating_section(ctx, sc_):
    """``setup_check.surface_for_coating`` (see the module's docstring); None for a product that
    is not battery collector foil."""
    if ctx.product_id not in BATTERY:
        return None
    return {'status': STATUS, 'not_supplied': False, 'title': COATING_TITLE,
            'statement': COATING_STATEMENT, 'counted_in_the_table': False,
            'wetting': _wetting(ctx.product_id, sc_.get('after_mill') or {}),
            'roughness': _roughness(ctx.case),
            'sources': [dict(x) for x in COATING_SOURCES], 'basis': list(COATING_BASIS),
            'limitations': list(COATING_LIMITATIONS)}


# --------------------------------------------------------------------------------- final anneal
ANNEAL_TITLE = 'After the mill: final anneal'
ANNEAL_CAVEAT = ('From one patent, read through a machine translation with its tables missing. Not '
                 'a furnace recipe: the tool does not compute how the coil heats up.')
RULE_LOW, RULE_HIGH = 0.1, 0.6
RULE_WORDS = ('The rule: coil width in m ÷ √(roughness Ra in µm × anneal time in hours) lies '
              'between 0.1 and 0.6, with the anneal at or above the temperature at which the '
              'rolling oil has fully distilled. Above 0.6 oil stays in the coil, worst in the '
              'middle; below 0.1 the oxide grows and coatings hold less well at the edges.')
ABOVE_END_POINT_K = 100.0                    # the description suggests not more than this above it
EXAMPLES = {'gauge_m': (7e-6, 80e-6), 'width_m': (0.5, 1.5), 'ra_um': (0.16, 0.24)}
EXAMPLES_WORDS = ('The patent\'s examples: foil of 7 to 80 µm, coils 0.5 to 1.5 m wide where a '
                  'width is given, Ra 0.16 and 0.24 µm')
ANNEAL_MISSING = ('Enter "Strip roughness Rq" or "Work-roll roughness Rq" (step "Your mill", under '
                  '"Rolling oil") to see the time range of the rule for your coil. A typical value '
                  'is not used here.')
ANNEAL_FACTS = (
    {'id': 'practice', 'text': 'Practice in a 1982 patent: metal at 250 to 300 °C for 30 to 60 '
     'hours, by coil size. Sticking rises strongly above 250 °C, discolouring above about 400 °C.',
     'read': 'a patent, from an excerpt', 'sources': ['SS-S74']},
    {'id': 'sticking', 'text': 'Sticking force of 5 µm foil in its laboratory: 0.10 g/mm after 40 '
     'hours at 215 °C, 0.15 after 6 hours at 300 °C, 0.35 after 2 hours at 400 °C. An anneal too '
     'short to drive the oil out sticks more: 0.85 after 6 hours at 215 °C.',
     'read': 'a patent, from an excerpt', 'sources': ['SS-S74']},
    {'id': 'causes', 'text': 'Laps stick when the anneal is too hot or too long, the winding '
     'tension or the ironing roll pressure too high, or oil with much additive bakes on. Oil '
     'stays in with smooth foil, a dense coil, much oil carried in, heavy oil or too little heat.',
     'read': 'one producer\'s report, causes only', 'sources': ['OD-TOY13']},
    {'id': 'stains', 'text': 'Oil carried into the last passes gives yellow stains after the '
     'anneal, and sticking (capacitor foil).', 'read': 'operators\' training text, not verified',
     'sources': ['GP-R4']})
ANNEAL_SOURCES = (
    {'id': 'GP-D2', 'use': 'the rule, its two ends, the oil\'s distillation end point and the '
     'examples'},
    {'id': 'SS-S74', 'use': 'temperatures and times of practice, the sticking forces, '
     'discolouring'},
    {'id': 'OD-TOY13', 'use': 'causes of oil left in the coil and of laps that stick'},
    {'id': 'GP-R4', 'use': 'yellow stains from oil carried into the last passes'})
ANNEAL_BASIS = (
    'Read as a time: t = width² ÷ (0.36 × Ra) at the short end and width² ÷ (0.01 × Ra) at the '
    'long end, in hours with the width in m and Ra in µm. A value at an end is in the range.',
    'The patent\'s Ra is the mean of both faces. The strip roughness you entered is used, else the '
    'work-roll roughness (foil comes out about as rough as the roll). Both are Rq, read as Ra; Rq '
    'is never the smaller of the two, so both ends of the range read low rather than high.',
    'The width is the rolled width. A coil trimmed or slit before the anneal is narrower and needs '
    'less time.')
ANNEAL_LIMITATIONS = (
    'One patent; no second source gives the rule. In its 80 µm example an anneal at 280 °C failed '
    'with an oil whose end point is 300 °C.',
    'The time the coil needs to reach the temperature is not computed; the oil carried in and how '
    'tightly the coil is wound also matter and are not in the rule.')


def anneal_ratio(width_m, ra_um, hours):
    """The patent's ratio: width in m over the square root of (Ra in um times hours)."""
    return width_m / math.sqrt(ra_um * hours)


def anneal_hours(width_m, ra_um):
    """(shortest, longest) anneal time in hours the rule gives for a width and a roughness."""
    return width_m ** 2 / (RULE_HIGH ** 2 * ra_um), width_m ** 2 / (RULE_LOW ** 2 * ra_um)


def _hours(s):
    from .setup_check import _g
    return f'{_g(s / 3600.0)} hours'


def _range(ctx, typical):
    """The rule's time range for the entered width and roughness (None without a roughness)."""
    from .setup_check import _g, q
    case = ctx.case
    strip = _entered(case, STRIP_KEYS, typical)
    v = strip if strip is not None else _entered(case, ROLL_KEYS, typical)
    if v is None:
        return None
    w = case['pass']['width_m']
    lo, hi = anneal_hours(w, v * 1e6)
    own_width = 'pass.width_m' not in typical
    rough = (f'the strip roughness you entered ({q(v, "m")})' if strip is not None else
             f'the work-roll roughness you entered ({q(v, "m")}; foil comes out about as rough)')
    gauges = [p['src']['exit_thickness_m'] for p in ctx.checked if p.get('src')]
    out = []
    for ok, word in (
            (not gauges or EXAMPLES['gauge_m'][0] * (1 - TIE_REL) <= gauges[-1]
             <= EXAMPLES['gauge_m'][1] * (1 + TIE_REL), 'gauge'),
            (EXAMPLES['width_m'][0] <= w <= EXAMPLES['width_m'][1], 'width'),
            (EXAMPLES['ra_um'][0] * (1 - TIE_REL) <= v * 1e6
             <= EXAMPLES['ra_um'][1] * (1 + TIE_REL), 'roughness')):
        if not ok:
            out.append(word)
    return {'width_m': w, 'width_from': 'ENTERED' if own_width else 'STARTING_POINT',
            'roughness_m': v, 'roughness_from': 'STRIP_ROUGHNESS' if strip is not None else
            'ROLL_ROUGHNESS', 'time_s': [lo * 3600.0, hi * 3600.0], 'not_in_the_examples': out,
            'sentence': f'For a coil {_g(w)} m wide'
            + ('' if own_width else ' (the starting point\'s width, not yours)')
            + f' and {rough}: at least {_hours(lo * 3600)}, at most {_hours(hi * 3600)}.',
            'examples_sentence': EXAMPLES_WORDS + (
                f'; your {" and ".join(out)} {"lies" if len(out) == 1 else "lie"} '
                'beyond them.' if out else '.')}


def _temperature(inp):
    from .setup_check import q
    end, t = inp.get('oil_distillation_end_point_k'), inp.get('anneal_temperature_k')
    if end is None and t is None:
        return None
    if end is None or t is None:
        have, lack = (('Anneal temperature', 'Oil: end of distillation') if end is None else
                      ('Oil: end of distillation', 'Anneal temperature'))
        return {'status': 'ONE_NOT_ENTERED',
                'sentence': f'{have} {q(t if end is None else end, "K")}: enter "{lack}" too to '
                            'see the two beside each other.'}
    a, b = q(t, 'K'), q(end, 'K')
    if t < end * (1.0 - TIE_REL):
        return {'status': 'BELOW_THE_END_POINT', 'sentence':
                f'Your anneal at {a} is below the {b} at which your oil has fully distilled: the '
                'patent asks for at least that temperature.'}
    far = t - end > ABOVE_END_POINT_K * (1.0 + TIE_REL)
    return {'status': 'MORE_THAN_100_K_ABOVE' if far else 'AT_OR_ABOVE_THE_END_POINT', 'sentence':
            f'Your anneal at {a} is at or above the {b} at which your oil has fully distilled, as '
            'the patent asks' + ('; it is more than 100 °C above it, which the patent\'s text '
                                 'advises against.' if far else '.')}


def _time(inp, rng):
    t = inp.get('anneal_time_s')
    if t is None:
        return None
    if rng is None:
        return {'status': 'NO_RANGE', 'ratio': None, 'sentence':
                f'Your anneal time of {_hours(t)}: not set beside the rule, which needs a '
                'roughness.'}
    lo, hi = rng['time_s']
    st, words = (('SHORTER', 'shorter than the rule\'s range: in the patent oil then stays in the '
                             'coil')
                 if t < lo * (1.0 - TIE_REL) else
                 ('LONGER', 'longer than the rule\'s range: in the patent the oxide then grows too '
                            'thick')
                 if t > hi * (1.0 + TIE_REL) else ('INSIDE', 'inside the rule\'s range'))
    return {'status': st, 'ratio': anneal_ratio(rng['width_m'], rng['roughness_m'] * 1e6,
                                                t / 3600.0),
            'sentence': f'Your anneal time of {_hours(t)} is {words}.'}


def anneal_section(ctx, sc_):
    """``setup_check.final_anneal`` (see the module's docstring); None for a product that is not
    annealed after rolling."""
    typical = _typical(ctx.case)
    # a temper that is still the starting point's says nothing about this product
    temper = (None if 'material.temper' in typical else ctx.case['material'].get('temper'))
    why = annealed(ctx.product_id, temper)
    if why is None:
        return None
    inp = sc_.get('after_mill') or {}
    rng = _range(ctx, typical)
    return {'status': STATUS, 'not_supplied': False, 'title': ANNEAL_TITLE,
            'counted_in_the_table': False, 'caveat': ANNEAL_CAVEAT,
            'annealed_from': why,
            'annealed_sentence': ('Shown because the temper entered is '
                                  f'{temper.strip()}.' if why == 'ENTERED_TEMPER' else
                                  'Shown because the catalogue lists this product in the soft '
                                  'temper only.'),
            'rule_sentence': RULE_WORDS, 'rule_range': [RULE_LOW, RULE_HIGH],
            'time_range': rng,
            'time_range_sentence': rng['sentence'] if rng else ANNEAL_MISSING,
            'temperature': _temperature(inp), 'time': _time(inp, rng),
            'facts': [dict(x) for x in ANNEAL_FACTS],
            'sources': [dict(x) for x in ANNEAL_SOURCES], 'basis': list(ANNEAL_BASIS),
            'limitations': list(ANNEAL_LIMITATIONS)}
