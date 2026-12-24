"""After the mill (issue 95 rank 9, items 3A, 3B and 3C of
plant-gaps-equipment-automation-downstream.md): ``setup_check.surface_for_coating`` and
``setup_check.final_anneal``.

Published figures set beside the set-up check, no limit and no verdict: both blocks are formed
after everything that reads the rows of the table, each in its own guard, and nothing reads them
(no tally, headline, closest margin, flag, sensitivity run or recipe). A block that does not apply
is not in the result.

**Surface for coating** (``coating_section``), battery collector foil only (``BATTERY``):

- under the product's wetting requirement, what is published to move the wetting tension and by
  how much (``MOVERS``); the two answers choose which lines apply. No wetting tension is computed.
- the roughness: "roll roughness about equals foil roughness after one pass" [PK-S3; PK-S27]
  carried to the window of one patent claim, Ra 0.15 to 2.0 um along and across rolling [P4-US974
  EX]. A roll roughness speaks for the across direction only. The roll of the last pass
  (``last_pass_roll_roughness_rq_m``), else the mill's one roughness, and the sentence says which;
  never a starting point's typical value.

**Final anneal** (``anneal_section``), products annealed after the last pass only (``annealed``).
Full form for the soft temper; short form for a partly annealed one (H21 to H28): the temperature
beside the oil's end of distillation and the published facts, no time range and no judgement of the
time, because the rule was found on foil annealed soft (anneal-tempers-and-last-pass-roughness.md).
The rule of JP
H06-108209 A [GP-D2 EX: claims and examples through a machine translation, the table values did
not come through]::

    0.1 <= w / sqrt(Ra t) <= 0.6      w the coil width in m, Ra the mean of both faces in um,
                                      t the anneal time in h

with the anneal at or above the distillation end point of the rolling oil. Read as a time
[computed in the note]: ``t >= w^2 / (0.36 Ra)`` and ``t <= w^2 / (0.01 Ra)``. The roughness, in
this order, is the strip roughness entered, the last pass's roll, the mill's roll (each an Rq, read
as Ra); from a roll it stands for the bright faces of a doubled foil only, which the block says.

``setup_check.after_mill`` (optional; kept in the validated case only when a value is entered)::

    {"corona_at_slitter": <true|false>, "time_to_coating_s": <0..1e9>,
     "oil_distillation_end_point_k": <350..800>, "anneal_temperature_k": <300..900>,
     "anneal_time_s": <above 0, up to 1e8>,
     "last_pass_roll_roughness_rq_m": <above 0, up to 1e-4>, "provenance": "<text>"}
"""
import math
import re

from . import band_process as bproc

STATUS = 'PUBLISHED_FIGURES_NO_LIMIT'
TIE_REL = 1e-9                     # a value at the end of a range is in it (setup_check.TIE_REL)

# -------------------------------------------------------------------- which product shows what
BATTERY = ('battery_collector_foil', 'battery_thick_collector_foil',
           'battery_carbon_coated_base_foil')
# how the soft (annealed) condition is written: the catalogue's "O" and "soft", and "annealed"
SOFT_WORDS = ('o', 'soft', 'dead soft', 'annealed')
# rolled harder than wanted, then annealed part of the way back, after the last pass [JA-1, JA-2]:
# H21 to H28, with or without a third digit (the page uses the same pattern), and two wordings
PARTIAL_PATTERN = '^h ?2[1-8][0-9]?$'
PARTIAL_WORDS = ('partly annealed', 'partially annealed')


def _plain(temper):
    return ' '.join(temper.replace('-', ' ').split()).casefold() if isinstance(temper, str) else ''


def is_soft(temper):
    """Whether a temper text names the fully annealed condition."""
    return _plain(temper) in SOFT_WORDS


def is_partly_annealed(temper):
    """Whether a temper text names a partly annealed condition."""
    t = _plain(temper)
    return t in PARTIAL_WORDS or re.match(PARTIAL_PATTERN, t) is not None


def always_annealed():
    """The catalogue products whose only temper is the soft one."""
    from . import band_products as bprod
    return tuple(p.id for p in bprod.products()
                 if p.id not in BATTERY and p.tempers and all(is_soft(t.name) for t in p.tempers))


def always_partly_annealed():
    """The catalogue products whose every temper is annealed after the last pass, soft or partly,
    and not the soft one only."""
    from . import band_products as bprod
    soft = always_annealed()
    return tuple(p.id for p in bprod.products()
                 if p.id not in BATTERY and p.id not in soft and p.tempers
                 and all(is_soft(t.name) or is_partly_annealed(t.name) for t in p.tempers))


SHORT_FORM = ('ENTERED_PARTIAL_TEMPER', 'CATALOGUE_PARTIAL')


def annealed(product_id, temper):
    """None, or where "annealed" comes from. Full form: ``'ENTERED_TEMPER'`` (the temper entered
    is O or soft) or ``'CATALOGUE'`` (none entered, and the catalogue lists the soft temper only).
    Short form (``SHORT_FORM``): ``'ENTERED_PARTIAL_TEMPER'`` (H21 to H28, "partly annealed") or
    ``'CATALOGUE_PARTIAL'`` (none entered, and every temper listed is soft or partly annealed).
    Never for battery collector foil, which is delivered hard, nor for H1, H3 and H4 tempers or
    words such as "semi-hard"."""
    if product_id in BATTERY:
        return None
    if isinstance(temper, str) and temper.strip():
        return ('ENTERED_TEMPER' if is_soft(temper) else
                'ENTERED_PARTIAL_TEMPER' if is_partly_annealed(temper) else None)
    return ('CATALOGUE' if product_id in always_annealed() else
            'CATALOGUE_PARTIAL' if product_id in always_partly_annealed() else None)


# --------------------------------------------------------------------------------- the inputs
KEYS = ('corona_at_slitter', 'time_to_coating_s', 'oil_distillation_end_point_k',
        'anneal_temperature_k', 'anneal_time_s', 'last_pass_roll_roughness_rq_m')
DAY_S = 86400.0
_RANGE = {'time_to_coating_s': (0.0, True, 1.0e9, 'a time from 0 to 1e9 s'),
          'oil_distillation_end_point_k': (350.0, True, 800.0, 'a temperature from 350 to 800 K'),
          'anneal_temperature_k': (300.0, True, 900.0, 'a temperature from 300 to 900 K'),
          'anneal_time_s': (0.0, False, 1.0e8, 'a time above 0, up to 1e8 s'),
          'last_pass_roll_roughness_rq_m': (0.0, False, 1.0e-4,
                                            'a roughness above 0, up to 1e-4 m')}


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
LAST_PASS_KEY = ('setup_check', 'after_mill', 'last_pass_roll_roughness_rq_m')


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


def _roll(case, inp, typical):
    """(value, from) of the roll the foil takes its roughness from: the last pass's when entered
    (``LAST_PASS_ROLL``), else the mill's one roughness (``MILL_ROLL``); (None, None) without."""
    v = inp.get(LAST_PASS_KEY[-1])
    if v is not None and '.'.join(LAST_PASS_KEY) not in typical:
        return v, 'LAST_PASS_ROLL'
    v = _entered(case, ROLL_KEYS, typical)
    return (None, None) if v is None else (v, 'MILL_ROLL')


def _last_pass_doubled(ctx, typical):
    """Whether the last pass is rolled doubled: as entered (a starting point's answer says nothing
    about this product), else as the catalogue says; False when neither says so."""
    entered = ctx.case['material'].get('final_pass_doubled')
    if entered is not None and 'material.final_pass_doubled' not in typical:
        return bool(entered)
    if ctx.product_id is None:
        return False
    from . import reject_register as rr
    return rr.last_pass_doubled(ctx.product_id)[0] == 'yes'


# -------------------------------------------------------------------------- surface for coating
COATING_TITLE = 'Surface for coating'
COATING_STATEMENT = ('Published figures beside the product\'s requirements: no limit, and not '
                     'counted in the marks above.')
NO_PREDICTION = 'The tool does not predict the wetting tension.'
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
    ('coil_hold', 'A hold of the hard coil at 80 to 160 °C for 1 hour or more after rolling: on 15 '
     'µm 1085 foil the contact angle of the coating solvent (lower wets better) went from 47° to '
     '43° (100 °C, 30 hours), 35° (120 °C, 30 hours) and 32° (160 °C, 1 hour), with the strength '
     'at 180, 175 and 160 MPa against 181. A later patent calls it an early method that improves '
     'the wetting but cannot cure it.', 'a patent, read in full; the judgement from an excerpt of '
     'the later one', ('JA-11', 'GP-D6')),
    ('lamps', 'Lamps of 300 to 400 °C on the foil at the slitter, with the coil kept at 60 to 80 '
     '°C before and corona repeated: 34 to 35 mN/m off the slitter. No size is given for each '
     'step alone.', 'a patent application, read in full', ('JA-12',)),
    ('carry_over', 'Less oil carried out of the mill (shields at the backup roll, air nozzles at '
     'the roll gap): no size is given.', 'a patent, from an abstract', ('GP-D11',)))
STORAGE_POINT_DAYS = 100.0
WINDOW_RA_M = (0.15e-6, 2.0e-6)           # P4-US974, claims
FINISH_ROLL_RA_UM = (0.04, 0.135)         # GP-D7 0.04-0.05; BF-S11 ... BF-S16 0.07-0.135
PRODUCER_RA_UM = (0.07, 0.22)             # BF-S9
# a mill value above this may be an earlier pass's roll: 0.135 um x 1.25 (Rq over Ra of a ground
# surface [JA-18, JA-21]) [computed]
HINT_ABOVE_RQ_M = 0.17e-6
WINDOW_WORDS = ('the window one patent claims for coating, Ra 0.15 to 2.0 µm along and across '
                'rolling')
RELATIONS = {'BELOW': 'below', 'INSIDE': 'inside', 'ABOVE': 'above'}
ALONG_WORDS = ('Along the rolling direction foil is smoother, and a roll roughness does not say by '
               'how much.')
ROUGHNESS_MISSING = ('Enter "Work-roll roughness Rq in the last pass" to see the foil roughness it '
                     'implies beside the published window for coating. A typical value is not used '
                     'here.')
ROUGHNESS_RQ_RA = ('You enter Rq and the window is in Ra. Rq is never the smaller of the two, for '
                   'ground surfaces usually about a quarter larger, so the foil\'s Ra lies at or '
                   'below the figure here.')
ROUGHNESS_DIRECTION = (
    'The patent asks for the window both along and across the rolling direction. Two of its own '
    'foils had Ra 0.24 and 0.30 µm across but 0.06 and 0.11 µm along, and missed its peel strength '
    'of 2.0 N per 25 mm (1.93 and 1.98). A roll roughness speaks for the across direction only.')
ROUGHNESS_CLAIM = ('A patent\'s claim is not a requirement on your foil. The patent roughens the '
                   'foil separately: published finishing rolls for battery foil lie below its '
                   'window.')
ROUGHNESS_ROLL_SETS = (
    'Published roll sets get smoother pass by pass: roughing Ra 0.15 to 0.32 µm, intermediate 0.09 '
    'to 0.25 µm, finishing 0.03 to 0.135 µm. If you entered the roll of an earlier pass, the foil '
    'is smoother than the figure here.')
ROUGHNESS_WEAR = ('A roll gets smoother as it runs, so the ground value is its roughest. No figure '
                  'is published for aluminium foil rolls; one comparison on 6.3 µm foil found the '
                  'same foil roughness from new and from worn rolls.')
ROUGHNESS_MATT = ('This is the bright face, the one the roll touches. The matt face of a doubled '
                  'foil is rougher and not set by the roll: published pairs, bright and matt, are '
                  '0.13 and 0.35 µm, and 0.24 and 0.45 to 0.62 µm.')
ROUGHNESS_REFERENCE = (
    'For reference, published for battery collector foil: finishing rolls Ra 0.04 to 0.135 µm; '
    'foil Ra 0.07 to 0.22 µm on both sides (one producer\'s patent), 0.094 µm measured on 13 µm '
    '1070 foil.')
ROUGHNESS_HINT = ('Your value is above the published finishing rolls for battery foil. It may be '
                  'the roll of an earlier pass.')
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
    {'id': 'P4-US974', 'use': 'the window Ra 0.15 to 2.0 µm in both directions; two foils along '
     'and across'},
    {'id': 'BF-S9', 'use': 'a producer\'s foil, Ra 0.07 to 0.22 µm on both sides'},
    {'id': 'BF-S51', 'use': 'Ra 0.094 µm measured on 13 µm 1070 foil'},
    {'id': 'JA-11', 'use': 'a hold of the hard coil at 80 to 160 °C: contact angles and '
     'strengths'},
    {'id': 'JA-12', 'use': 'lamps at the slitter, a coil hold at 60 to 80 °C and corona; '
     'finishing-roll Ra 0.07 to 0.09 µm'},
    {'id': 'RG1', 'use': 'roll roughness by pass, down to 0.03 µm at the last one'},
    {'id': 'RG5', 'use': 'roll roughness by pass, up to 0.32 µm at the first one'},
    {'id': 'BF-S13', 'use': 'roll roughness by pass for battery foil: 0.25, 0.10 and 0.07 µm'},
    {'id': 'JA-15', 'use': 'the foil takes on the finish of the work roll'},
    {'id': 'JA-17', 'use': 'the same foil roughness from new and from worn rolls, 6.3 µm foil'},
    {'id': 'JA-18', 'use': 'Rq about 1.25 times Ra for a random surface'},
    {'id': 'JA-21', 'use': 'Rq over Ra by process, ground surfaces about 1.25'},
    {'id': 'GP-D2', 'use': 'bright and matt face, Ra 0.13 and 0.35 µm'},
    {'id': 'P3-US0488', 'use': 'bright and matt face, Ra 0.24 and 0.45 to 0.62 µm'})
COIL_HOLD_BASIS = ('The 80 to 160 °C of the coil hold is one patent\'s window; its own table shows '
                   'the strength falling as the hold gets hotter. It is not the coil temperature '
                   'limit of this check.')
COATING_BASIS = (
    'Wetting: the published lines are listed as they stand. The answers "Corona treatment at the '
    'slitter?" and "Days between rolling and coating" only choose which lines are shown; no value '
    'is read between the published points.',
    'The 100 °C of the vacuum hold is a short hold after rolling, below the temperature at which '
    'that patent finds the foil softening (100 to 130 °C). It is not the coil temperature limit of '
    'this check.',
    COIL_HOLD_BASIS,
    'Roughness: across the rolling direction the foil is taken to have the roughness of the last '
    'pass\'s work roll (about equal after one pass), and that figure is set beside the patent\'s '
    'window. The two foils that missed the patent\'s peel strength were inside the window across '
    '(Ra 0.24 and 0.30 µm) and below it along (0.06 and 0.11 µm).')
COATING_LIMITATIONS = (
    'No model of wetting: no source gives the residual oil against the wetting tension of '
    'battery foil as numbers, and none links the wetting tension to temperature, oil grade '
    'or winding tension.',
    'The foil takes its roughness from the rolls of the last pass. Without a value for them the '
    'mill\'s one roughness stands in; published roll sets differ between the first and the last '
    'pass by a factor of about 2 to 10.')


def _days_words(s):
    from .setup_check import _g
    d = _g(s / DAY_S)
    return f'{d} day' + ('' if d == '1' else 's')


def _requirement_sentence(req):
    """Whose requirement it is and for which gauges: T/ZZB 1203 covers 10 to 16 µm; GB/T 33143
    prints 30 mN/m as a recommendation [BF-S1]."""
    values, _, clause = req.partition(' (')
    values = values.replace(', ≥', ' and').replace('≥', 'at least')
    return (f'Wetting tension asked for by one group standard for 10 to 16 µm foil '
            f'({clause}: {values}. GB/T 33143 recommends at least '
            '30 mN/m.')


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
            'requirement_sentence': _requirement_sentence(req) if req else NO_REQUIREMENT,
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


def _roughness(ctx, inp):
    from .setup_check import q
    typical = _typical(ctx.case)
    v, src = _roll(ctx.case, inp, typical)
    out = {'status': 'NOT_ENTERED', 'roll_roughness_rq_m': None, 'foil_roughness_m': None,
           'window_ra_m': list(WINDOW_RA_M), 'relation': None, 'sentence': ROUGHNESS_MISSING,
           'hint': None, 'caveats': [], 'reference': None}
    if v is None:
        return out
    rel, a = relation(v), q(v, 'm')
    own = src == 'LAST_PASS_ROLL'
    lies = f'In that direction it lies {RELATIONS[rel]} {WINDOW_WORDS}. {ALONG_WORDS}'
    sentence = (f'Roughness: the work roll of the last pass has Rq {a}. Across the rolling '
                f'direction foil comes out about as rough as its last roll, so about {a} too. '
                f'{lies}' if own else
                'Roughness: no value was entered for the rolls of the last pass, so the one '
                f'entered for the mill is used, Rq {a}. If the last pass runs on these rolls, foil '
                f'comes out about as rough across the rolling direction, about {a}. {lies}')
    caveats = [ROUGHNESS_RQ_RA, ROUGHNESS_DIRECTION, ROUGHNESS_CLAIM]
    if not own:
        caveats.append(ROUGHNESS_ROLL_SETS)
    caveats.append(ROUGHNESS_WEAR)
    if _last_pass_doubled(ctx, typical):
        caveats.append(ROUGHNESS_MATT)
    return dict(out, status=src, roll_roughness_rq_m=v, foil_roughness_m=v, relation=rel,
                sentence=sentence, caveats=caveats, reference=ROUGHNESS_REFERENCE,
                hint=(ROUGHNESS_HINT if not own and v > HINT_ABOVE_RQ_M * (1.0 + TIE_REL)
                      else None))


def coating_section(ctx, sc_):
    """``setup_check.surface_for_coating`` (see the module's docstring); None for a product that
    is not battery collector foil."""
    if ctx.product_id not in BATTERY:
        return None
    inp = sc_.get('after_mill') or {}
    return {'status': STATUS, 'not_supplied': False, 'title': COATING_TITLE,
            'statement': COATING_STATEMENT, 'counted_in_the_table': False,
            'wetting': _wetting(ctx.product_id, inp),
            'roughness': _roughness(ctx, inp),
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
ANNEAL_MISSING = ('Enter "Strip roughness Rq" or "Work-roll roughness Rq in the last pass" to see '
                  'the time range of the rule for your coil. A typical value is not used here.')
DOUBLED_SENTENCE = (
    'The last pass is rolled doubled, so the roll sets the bright faces only. The matt faces are '
    'rougher (published: 0.35 against 0.13 µm in the patent\'s own 7 µm foil), the mean of both '
    'faces is higher than the roll\'s figure, and the times here read long. Enter "Strip roughness '
    'Rq" as the mean of the bright and the matt face to see the range for your foil.')
# the short form (partly annealed tempers)
SHORT_CAVEAT = ('Published facts, most from patents read as excerpts. Not a furnace recipe: the '
                'tool does not compute how the coil heats up.')
NO_RANGE_SHORT = (
    'The time rule is not worked out for a partly annealed temper. It was published for foil '
    'annealed soft, with anneals 40 to 120 °C above the temperature at which the oil has fully '
    'distilled. The time of a partial anneal is set by the strength wanted.')
BETWEEN_PASSES = ('An anneal between passes is not looked at: the rule and the figures here are '
                  'for the last anneal of the finished coil.')
ANNEAL_FACTS = (
    {'id': 'practice', 'text': 'Practice in a 1982 patent: metal at 250 to 300 °C for 30 to 60 '
     'hours, by coil size. Sticking rises strongly above 250 °C, discolouring above about 400 °C.',
     'read': 'a patent, read in full', 'sources': ['SS-S74']},
    {'id': 'sticking', 'text': 'Sticking force of 5 µm foil in its laboratory: 0.10 g/mm after 40 '
     'hours at 215 °C, 0.15 after 6 hours at 300 °C, 0.35 after 2 hours at 400 °C. An anneal too '
     'short to drive the oil out sticks more and wets poorly: 0.70 after 2 hours and 0.85 after 6 '
     'hours at 215 °C.',
     'read': 'a patent, read in full', 'sources': ['SS-S74']},
    {'id': 'causes', 'text': 'Laps stick when the anneal is too hot or too long, the winding '
     'tension or the ironing roll pressure too high, or oil with much additive bakes on. Oil '
     'stays in with smooth foil, a dense coil, much oil carried in, heavy oil or too little heat.',
     'read': 'one producer\'s report, causes only', 'sources': ['OD-TOY13']},
    {'id': 'stains', 'text': 'Oil carried into the last passes gives yellow stains after the '
     'anneal, and sticking (capacitor foil).', 'read': 'operators\' training text, not verified',
     'sources': ['GP-R4']})
# the short form: the first line named for what it is, a full anneal, and what is published on
# partial ones
SHORT_FACTS = (
    dict(ANNEAL_FACTS[0], text=ANNEAL_FACTS[0]['text'].replace(
        'Practice in a 1982 patent:', 'Practice for a full anneal, in a 1982 patent:')),
    *ANNEAL_FACTS[1:],
    {'id': 'partial_cycles', 'text': 'Published partial anneals: 240 to 270 °C for fin stock of '
     '0.10 to 0.13 mm; 245 to 255 °C for under 10 hours with the furnace at most 10 °C hotter than '
     'the metal; 200 to 300 °C for up to 15 hours.', 'read': 'patents, from excerpts',
     'sources': ['HX-S22', 'JA-4']},
    {'id': 'partial_too_short', 'text': 'A partial anneal is often too short for the oil: one '
     'patent on 8011 container foil puts the time the strength needs at 10 to 15 hours and the '
     'time the oil needs at 25 to 120 hours or more.', 'read': 'a patent, from an excerpt',
     'sources': ['JA-5']},
    {'id': 'fin_standard', 'text': 'The fin stock standard expects less of partly annealed foil: '
     'water-brush class A or B for temper O, A to F for H22, H24 and H26.',
     'read': 'a standard, from a text copy', 'sources': ['PQS-YS951']},
    {'id': 'vacuum_furnace', 'text': 'A 1971 patent: the temperature that drove the oil out of a '
     'coil was one that fully annealed the foil; it used a furnace under partial vacuum to get '
     'clean foil with less than a full anneal.', 'read': 'a patent, read in full',
     'sources': ['JA-3']},
    {'id': 'other_ways', 'text': 'Other published ways: washing the strip before the anneal; a '
     'hold at 180 to 220 °C for 8 to 16 hours before the property temperature.',
     'read': 'a trade article; a patent, from an excerpt', 'sources': ['JA-9', 'WE-CN197']})
ANNEAL_SOURCES = (
    {'id': 'GP-D2', 'use': 'the rule, its two ends, the oil\'s distillation end point and the '
     'examples'},
    {'id': 'SS-S74', 'use': 'temperatures and times of practice, the sticking forces, '
     'discolouring'},
    {'id': 'OD-TOY13', 'use': 'causes of oil left in the coil and of laps that stick'},
    {'id': 'GP-R4', 'use': 'yellow stains from oil carried into the last passes'})
SHORT_SOURCES = (
    {'id': 'GP-D2', 'use': 'the time rule and its examples, all on foil annealed soft'},
    *ANNEAL_SOURCES[1:],
    {'id': 'JA-1', 'use': 'what an H2 temper is, a European standard'},
    {'id': 'JA-2', 'use': 'what an H2 temper is, an American handbook'},
    {'id': 'PQF-WO99', 'use': 'the anneal above the boiling point of the rolling oil'},
    {'id': 'JA-5', 'use': 'the anneal above the oil\'s end point; the time for the strength and '
     'the time for the oil'},
    {'id': 'HX-S22', 'use': 'partial anneals of fin stock'},
    {'id': 'JA-4', 'use': 'partial anneals of cold-rolled strip'},
    {'id': 'PQS-YS951', 'use': 'water-brush classes by temper'},
    {'id': 'JA-3', 'use': 'clean foil with less than a full anneal, under partial vacuum'},
    {'id': 'JA-9', 'use': 'the strip washed before the anneal, so no stage for the oil'},
    {'id': 'WE-CN197', 'use': 'a hold for the oil before the property temperature'})
ANNEAL_BASIS = (
    'Read as a time: t = width² ÷ (0.36 × Ra) at the short end and width² ÷ (0.01 × Ra) at the '
    'long end, in hours with the width in m and Ra in µm. A value at an end is in the range.',
    'The patent\'s Ra is the mean of both faces, measured along the length of the foil. Used here, '
    'in this order: the strip roughness you entered; the roughness of the last pass\'s work roll; '
    'the one work-roll roughness of the mill. All are Rq, read as Ra. Rq is never the smaller, and '
    'foil is smoother along its length than across it, where rolls are usually measured: both make '
    'the times here read short rather than long.',
    'The width is the rolled width. A coil trimmed or slit before the anneal is narrower and needs '
    'less time.')
ANNEAL_LIMITATIONS = (
    'One patent; no second source gives the rule. In its 80 µm example an anneal at 280 °C failed '
    'with an oil whose end point is 300 °C.',
    'The time the coil needs to reach the temperature is not computed; the oil carried in and how '
    'tightly the coil is wound also matter and are not in the rule.',
    BETWEEN_PASSES)
SHORT_BASIS = (
    'An H2 temper is rolled harder than wanted and then annealed part of the way back, so the coil '
    'is annealed after the last pass. H1 is not annealed, H3 is stabilised at a low temperature '
    'and H4 gets its heat when the lacquer is cured.',
    'The two ends of the time rule were found on foil annealed soft. A partial anneal usually sits '
    'near the oil\'s end of distillation and is shorter, so a range worked out for it would read '
    'short by an unknown amount.')
SHORT_LIMITATIONS = (
    'No published rule gives the time of a partial anneal from the coil\'s width, and none its '
    'wetting against time.',
    'The time the coil needs to reach the temperature is not computed.',
    BETWEEN_PASSES)


def anneal_ratio(width_m, ra_um, hours):
    """The patent's ratio: width in m over the square root of (Ra in um times hours)."""
    return width_m / math.sqrt(ra_um * hours)


def anneal_hours(width_m, ra_um):
    """(shortest, longest) anneal time in hours the rule gives for a width and a roughness."""
    return width_m ** 2 / (RULE_HIGH ** 2 * ra_um), width_m ** 2 / (RULE_LOW ** 2 * ra_um)


def _hours(s):
    from .setup_check import _g
    return f'{_g(s / 3600.0)} hours'


def _range(ctx, inp, typical):
    """The rule's time range for the entered width and roughness (None without a roughness)."""
    from .setup_check import _g, q
    case = ctx.case
    strip = _entered(case, STRIP_KEYS, typical)
    v, src = (strip, 'STRIP_ROUGHNESS') if strip is not None else _roll(case, inp, typical)
    if v is None:
        return None
    w = case['pass']['width_m']
    lo, hi = anneal_hours(w, v * 1e6)
    own_width = 'pass.width_m' not in typical
    a = q(v, 'm')
    rough = {'STRIP_ROUGHNESS': f'the strip roughness you entered ({a})',
             'LAST_PASS_ROLL': f'the roughness of the last pass\'s work roll ({a}; foil comes out '
                               'about as rough)',
             'MILL_ROLL': f'the work-roll roughness entered for the mill ({a}; no value was '
                          'entered for the last pass\'s rolls)'}[src]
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
            'roughness_m': v, 'roughness_from': 'ROLL_ROUGHNESS' if src == 'MILL_ROLL' else src,
            'time_s': [lo * 3600.0, hi * 3600.0], 'not_in_the_examples': out,
            'sentence': f'For a coil {_g(w)} m wide'
            + ('' if own_width else ' (the starting point\'s width, not yours)')
            + f' and {rough}: at least {_hours(lo * 3600)}, at most {_hours(hi * 3600)}.',
            'doubled_sentence': (DOUBLED_SENTENCE if strip is None
                                 and _last_pass_doubled(ctx, typical) else None),
            'examples_sentence': EXAMPLES_WORDS + (
                f'; your {" and ".join(out)} {"lies" if len(out) == 1 else "lie"} '
                'beyond them.' if out else '.')}


def _temperature(inp, short=False):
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
                f'Your anneal at {a} is below the {b} at which your oil has fully distilled'
                + ('. Published practice drives the oil out at or above that temperature.' if short
                   else ': the patent asks for at least that temperature.')}
    far = t - end > ABOVE_END_POINT_K * (1.0 + TIE_REL)
    if short:
        return {'status': 'MORE_THAN_100_K_ABOVE' if far else 'AT_OR_ABOVE_THE_END_POINT',
                'sentence': f'Your anneal at {a} is at or above the {b} at which your oil has '
                'fully distilled, where published practice drives the oil out.' + (
                    ' It is more than 100 °C above it, which one patent on soft foil advises '
                    'against.' if far else '')}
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


def _why(why, product_id, temper):
    """The sentence that says why the part is shown."""
    if why == 'ENTERED_TEMPER':
        return (f'Shown because the temper entered is {temper.strip()}: the coil is annealed soft '
                'after the last pass.')
    if why == 'CATALOGUE':
        return 'Shown because the catalogue lists this product in the soft temper only.'
    if why == 'ENTERED_PARTIAL_TEMPER':
        return f'Shown in short form because the temper entered is {temper.strip()}' + (
            ': the coil is annealed part of the way after the last pass.'
            if _plain(temper) in PARTIAL_WORDS else
            '. An H2 temper is rolled harder than wanted and then annealed part of the way back, '
            'so this coil too is annealed after the last pass.')
    from . import band_products as bprod
    names = [t.name for t in bprod.product(product_id).tempers]
    return ('Shown in short form because every temper the catalogue lists for this product '
            f'({", ".join(names)}) is annealed after the last pass.'
            + (' Enter the temper O to see the time range of the rule as well.'
               if any(is_soft(n) for n in names) else ''))


def anneal_section(ctx, sc_):
    """``setup_check.final_anneal`` (see the module's docstring); None for a product that is not
    annealed after the last pass. ``form`` is ``FULL`` or ``SHORT``; the short form has no
    ``rule_sentence``, ``time_range`` or ``time``."""
    typical = _typical(ctx.case)
    # a temper that is still the starting point's says nothing about this product
    temper = (None if 'material.temper' in typical else ctx.case['material'].get('temper'))
    why = annealed(ctx.product_id, temper)
    if why is None:
        return None
    inp = sc_.get('after_mill') or {}
    short = why in SHORT_FORM
    rng = None if short else _range(ctx, inp, typical)
    facts, sources, basis, limits = (
        (SHORT_FACTS, SHORT_SOURCES, SHORT_BASIS, SHORT_LIMITATIONS) if short else
        (ANNEAL_FACTS, ANNEAL_SOURCES, ANNEAL_BASIS, ANNEAL_LIMITATIONS))
    return {'status': STATUS, 'not_supplied': False, 'title': ANNEAL_TITLE,
            'form': 'SHORT' if short else 'FULL',
            'counted_in_the_table': False, 'caveat': SHORT_CAVEAT if short else ANNEAL_CAVEAT,
            'annealed_from': why,
            'annealed_sentence': _why(why, ctx.product_id, temper),
            'rule_sentence': None if short else RULE_WORDS,
            'rule_range': None if short else [RULE_LOW, RULE_HIGH],
            'time_range': rng,
            'time_range_sentence': (NO_RANGE_SHORT if short else
                                    rng['sentence'] if rng else ANNEAL_MISSING),
            'temperature': _temperature(inp, short),
            'time': None if short else _time(inp, rng),
            'facts': [dict(x) for x in facts],
            'sources': [dict(x) for x in sources], 'basis': list(basis),
            'limitations': list(limits)}
