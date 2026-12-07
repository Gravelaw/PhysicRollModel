"""SPEC23 package 10: two recipe rules, look-ups against published limits (no model).

``recipe_checks`` (an optional v2 case section) and the result section of the same name hold
two RULE CHECKS, each a status and a plain sentence:

- **Softening of the coil** against published temperatures. The coil temperature is the one
  entered, else the winding temperature of ``width.coil_temperature`` (an upper bound: the
  modelled strip exit temperature), else the check is not assessable and says what is missing.
  (a) Battery collector foil (``thermal_check.battery_coil_limits_apply``): elongation falls
  with time at coil temperatures of 90 C and above, by over 20 % at worst; a 98 C coil decays
  for over 60 days; coils at or below 80 C settle in 16-20 days [PT-T1 PT-T2 EX; the report did
  not see the figures]. The time above 90 C is the entered hold time or the computed cooling
  curve's time to fall below 90 C (``wound_roll.time_to_fall_below``, via the limit rows of
  ``width.coil_temperature``); the published 75 / 80 C coil limits stay with ``thermal_check``
  and ``width.coil_temperature``, whose verdicts this module does not change. (b) The softening
  onset of the alloy group of ``material.alloy`` (``band_products.SOFTENING_ONSETS``): 200-220 C
  for 8079 / 8021 and above 260 C for 1050 [TM-LB6 EX, figure values partly unreadable]; 8021
  foil of 40 um from 180 C when heated at 40 C/h [TM-LB18 EX]; 1235-H18 "softens fast above
  220 C", a vendor statement [BG-G43 VP], applied only to a case with temper H18 entered
  (another or no temper: its own status). The onsets come from heating
  tests, not from a coil cooling down: a rough guide, not a limit. Context only, not used:
  "above 200 C needed before softening shows" for the strip in the roll gap [PT-T4; no alloy
  named]; recovery of 1050 at 140-220 C with activation energy 131-186 kJ/mol [PT-T32]; 1100-H18
  strength after long holding [PT-T31 PT-T39].
  MISSING in every source: a time-temperature limit per alloy for a coil (only the battery-foil
  90 C statement has a time scale, and its figures were not seen). So there are no kinetics: no
  recovery or softening model, no equivalent time from an activation energy.
- **Pinholes**: the ACCEPTANCE limit the product must meet at the final gauge, by product
  standard and grade (``band_products.PINHOLE_LIMITS``): GB/T 3198-2020 [PK-S14; since SPEC29
  package 2 the bands from 4.0 to 20 µm from the standard's own text, EX, 4.0 to below 6.0 µm by
  agreement, status ``BY_AGREEMENT_NO_NUMBER``], GB/T 33143-2022 [BF-S2 EX], T/ZZB 2638-2022
  [BG-G3 FT]; and, only when entered as ``pinhole_standard`` (no product maps to them, so the
  committed results are unchanged), IS 16011:2012 [PQF-IS16011 FT] and T/ZZB 1203-2019
  [PQF-TZZB1203 FT]. MISSING in every source: any table relating pinhole count to gauge for a given
  stock, alloy or oil filtration grade; any filtration-grade data. The rule states the
  applicable limit; it does not predict pinholes.

A gauge or grade outside the sourced tables gets its own status, never an extrapolation and
never a pass. Neither rule touches an evidence item or a hypothesis score.

Units: gauges in metres (the standards state micrometres; converted once in
``band_products``), temperatures in kelvin (the sources state Celsius), pinhole limits per
square metre as the standards state them.
"""
import math

from . import band_products as bpr

STATUS = 'RULE_CHECK_AGAINST_PUBLISHED_LIMITS_NOT_A_MODEL'
SECTION = 'recipe_checks'
OPTIONAL_KEYS = ('coil_temperature_k', 'hold_time_s', 'pinhole_standard', 'pinhole_grade',
                 'final_gauge_m')
COIL_TEMPERATURE_RANGE_K = (250.0, 600.0)
HOLD_TIME_MAX_S = 1e8
FINAL_GAUGE_MAX_M = 1e-3
GAUGE_TOL_M = 1e-12           # [D, SPEC23: analyst choice] closed band ends, lower band at a tie
TEMPERATURE_TOL_K = 1e-9      # [D, SPEC23: analyst choice] equality with a published onset

# flags
CHECKED_FLAG = 'RECIPE_RULES_CHECKED'
DECAY_FLAG = 'COIL_ABOVE_ELONGATION_DECAY_TEMPERATURE'
ONSET_FLAG = 'COIL_ABOVE_PUBLISHED_SOFTENING_ONSET'
GAUGE_FLAG = 'FINAL_GAUGE_NOT_COVERED_BY_PINHOLE_TABLE'
TOP_FLAGS = (CHECKED_FLAG, DECAY_FLAG, ONSET_FLAG, GAUGE_FLAG)

# softening statuses
ABOVE_90 = 'ABOVE_90_C_ELONGATION_DECAY_REPORTED'
NOT_ABOVE_90 = 'NOT_ABOVE_90_C'
NOT_BATTERY = 'NOT_APPLICABLE_NOT_BATTERY_FOIL'
NO_TEMPERATURE = 'NOT_ASSESSABLE_NO_COIL_TEMPERATURE'
BELOW_ONSET = 'BELOW_PUBLISHED_SOFTENING_ONSET'
INSIDE_ONSET = 'INSIDE_PUBLISHED_ONSET_RANGE'
ABOVE_ONSET = 'ABOVE_PUBLISHED_SOFTENING_ONSET'
NO_ONSET = 'NO_PUBLISHED_ONSET_FOR_THIS_ALLOY'
OTHER_TEMPER = 'ONSET_STATED_FOR_ANOTHER_TEMPER'
_SEVERITY = {BELOW_ONSET: 0, INSIDE_ONSET: 1, ABOVE_ONSET: 2}
# pinhole statuses
LIMIT_FOUND = 'LIMIT_FOUND'
NOT_COVERED = 'GAUGE_NOT_COVERED_BY_TABLE'
NOT_CAPTURED = 'GRADE_NOT_CAPTURED_IN_SOURCE'
BY_AGREEMENT = 'BY_AGREEMENT_NO_NUMBER'   # SPEC29 package 2: the standard gives the band, no number
NO_TABLE = 'NO_TABLE_FOR_PRODUCT'
NO_PRODUCT = 'NO_PRODUCT_ENTERED'
CHECKED = 'CHECKED'
NOT_ASSESSABLE = 'NOT_ASSESSABLE'

# products -> standards (material.product); a pinhole_standard entered replaces this
BATTERY_STANDARDS = ('GB/T 33143-2022', 'T/ZZB 2638-2022')
PACKAGING_STANDARDS = ('GB/T 3198-2020',)
PRODUCT_RULE = ('battery collector foil (the products whose coil limits the thermal check '
                'applies: ' + ', '.join(bpr.THERMAL_COLLECTOR_PRODUCTS) + ') -> GB/T '
                '33143-2022 and T/ZZB 2638-2022; packaging and household foil (family '
                'packaging_household) -> GB/T 3198-2020; any other product has no table here')

BASIS = (
    'Rule checks against published values, no model: a coil temperature against the published '
    'battery-foil 90 C statement and the published softening onsets; the final gauge against '
    'the published pinhole acceptance limits.',
    'Coil temperature: the one entered (recipe_checks.coil_temperature_k); else the highest coil '
    'temperature of width.coil_temperature (the winding temperature of a cooling coil, an upper '
    'bound; the hottest point at the longest hold time of a coil that warms); else not '
    'assessable.',
    'Battery 90 C row: above 90 C the published elongation decay is reported [PT-T1 PT-T2 '
    'EX]. The boundary value itself is not defined by the source (the same report writes "above '
    '90 C" and ">= 90 C", beside the limit "<= 90 C at the least"): a coil at exactly 90 C is '
    'within, by the one rule the thermal check and the coil temperature section use '
    '(band_products.exceeds_published_maximum, strict, relative tolerance 1e-9). The time above '
    '90 C is the entered hold time (with an entered '
    'temperature) or the cooling curve\'s time to fall below 90 C (width.coil_temperature); the '
    'published statement gives no minimum time.',
    'Softening onset: per published row of the alloy group (material.alloy without an AA or '
    'EN AW prefix, matched exactly): below the onset, inside its range (a single published '
    'temperature counts as a range of one point; an onset given as "above" a temperature has '
    'no upper end), or above it; the group status is the highest of its rows. A row stated '
    'for one temper (1235-H18, a vendor statement [BG-G43 VP]) applies only when the case '
    'enters that temper.',
    'Pinhole look-up [D, SPEC23: analyst choice]: the band whose closed range contains the '
    'final gauge within 1e-12 m; at an end shared by two bands the LOWER band (10 um is in 8-10 '
    'um of T/ZZB 2638); a gauge in no band is not covered (never extrapolated).',
    'Final gauge: the one entered (recipe_checks.final_gauge_m); else the smallest exit gauge '
    'of the pass list (the case pass, then the schedule rows in order; the first such row at a '
    'tie).',
    'Standard: the one entered (recipe_checks.pinhole_standard); else by material.product: '
    + PRODUCT_RULE + '.',
    'Units: gauges in metres (the standards state micrometres), temperatures in kelvin (the '
    'sources state Celsius), pinhole limits per square metre as all three standards state them.',
)
LIMITATIONS = (
    'Rule checks only: no softening, recovery or pinhole model; nothing here changes a pass, an '
    'evidence item or a hypothesis score.',
    'Softening: onset temperatures and the battery-foil 90 C statement only, with no kinetics; '
    'the onsets come from heating tests, not from a coil cooling down (a rough guide, not a '
    'limit); a temperature below an onset is not shown to be safe.',
    'Pinholes: the acceptance limit the product must meet at the final gauge, by standard and '
    'grade; the tool does not predict pinholes, and no stock, alloy cleanliness or oil '
    'filtration enters (none is published).',
    # SPEC29 (the recorded wording exception after packages 18 and 19): since package 2 the
    # bands to 20 µm come from the standard's own text; only the 20-40 µm band is a transcription
    'The GB/T 3198-2020 pinhole table up to 20 µm is Table 8 of the standard\'s own text, read '
    'as an extract [PK-S14 EX] (4.0 to below 6.0 µm by agreement, no number); its 20-40 µm band '
    'is a third-party transcription [V], not seen in the extract; the GB/T 33143-2022 table is '
    'a draft English translation read as excerpts [BF-S2 EX].',
)


# =============================================================================== validation
def _finite(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def validate(section):
    """The case section ``recipe_checks`` (strict keys; absent optional keys become null)."""
    w = SECTION
    if not isinstance(section, dict):
        raise ValueError(f'{w} must be a JSON object or null')
    extra = sorted(set(section) - set(OPTIONAL_KEYS) - {'provenance'})
    if extra:
        raise ValueError(f'{w} has unknown keys {extra}')
    prov = section.get('provenance')
    if not isinstance(prov, str) or not prov.strip():
        raise ValueError(f'{w}.provenance must be a nonempty text (where the values come from)')
    out = {k: section.get(k) for k in OPTIONAL_KEYS}
    out['provenance'] = prov
    t = out['coil_temperature_k']
    lo, hi = COIL_TEMPERATURE_RANGE_K
    if t is not None and (not _finite(t) or not lo <= t <= hi):
        raise ValueError(f'{w}.coil_temperature_k must be a number in [{lo:g}, {hi:g}] K or '
                         'null')
    hold = out['hold_time_s']
    if hold is not None:
        if not _finite(hold) or not 0 <= hold <= HOLD_TIME_MAX_S:
            raise ValueError(f'{w}.hold_time_s must be a number in [0, {HOLD_TIME_MAX_S:g}] s '
                             'or null')
        if t is None:
            raise ValueError(f'{w}.hold_time_s needs {w}.coil_temperature_k: it is the time the '
                             'coil stays at the entered temperature')
    if out['pinhole_standard'] is not None and \
            out['pinhole_standard'] not in bpr.PINHOLE_STANDARDS:
        raise ValueError(f'{w}.pinhole_standard must be one of {list(bpr.PINHOLE_STANDARDS)} '
                         'or null')
    if out['pinhole_grade'] is not None and out['pinhole_grade'] not in bpr.PINHOLE_GRADES:
        raise ValueError(f'{w}.pinhole_grade must be one of {list(bpr.PINHOLE_GRADES)} or null')
    g = out['final_gauge_m']
    if g is not None and (not _finite(g) or not 0 < g <= FINAL_GAUGE_MAX_M):
        raise ValueError(f'{w}.final_gauge_m must be a number in (0, {FINAL_GAUGE_MAX_M:g}] m '
                         'or null')
    for k in ('coil_temperature_k', 'hold_time_s', 'final_gauge_m'):
        if out[k] is not None:
            out[k] = float(out[k])
    return out


# =============================================================================== helpers
def _c(t_k):
    """Kelvin -> a Celsius text with at most 4 significant digits."""
    return f'{t_k - bpr.C_TO_K:.4g} °C'


def _um(h_m):
    return f'{h_m * 1e6:.4g} µm'


def _duration(s):
    if s < 120:
        return f'{s:.3g} s'
    if s < 7200:
        return f'{s / 60:.3g} min'
    if s < 172800:
        return f'{s / 3600:.3g} h'
    return f'{s / 86400:.3g} days'


def alloy_designation(alloy):
    """'AA8021' / 'EN AW-8021' / ' 8021 ' -> '8021' (upper case; no other change)."""
    text = (alloy or '').strip().upper()
    for prefix in ('EN AW-', 'EN AW ', 'ENAW-', 'AA'):
        if text.startswith(prefix):
            return text[len(prefix):].strip()
    return text


# =============================================================================== pinholes
def pinhole_band(table, gauge_m):
    """The band of ``table`` that holds ``gauge_m``: closed ends within ``GAUGE_TOL_M``; at an
    end shared by two bands the LOWER band [D, SPEC23: analyst choice]; None when no band holds
    it (no extrapolation). A band marked ``high_exclusive`` (the standard says "below" that
    gauge, T/ZZB 1203-2019) ends GAUGE_TOL_M short of its upper end, so the end belongs to the
    band above it."""
    hits = [b for b in table['bands']
            if (b['low_m'] is None or gauge_m >= b['low_m'] - GAUGE_TOL_M)
            and (gauge_m < b['high_m'] - GAUGE_TOL_M if b.get('high_exclusive')
                 else gauge_m <= b['high_m'] + GAUGE_TOL_M)]
    if not hits:
        return None
    return min(hits, key=lambda b: b['high_m'])


def pinhole_lookup(table, gauge_m, grade=None):
    """Rows for one standard at one gauge: ``grade`` None = every grade of the table; a table
    with one limit for every grade gives that one row whatever grade is entered."""
    band = pinhole_band(table, gauge_m)
    single = table['grades'] == (bpr.PINHOLE_SINGLE,)
    grades = (table['grades'] if grade is None or single else (grade,))
    rows = []
    for g in grades:
        row = {'standard': table['standard'], 'grade': g, 'source': table['source'],
               'read_tag': table['read_tag'], 'unit_as_stated': table['unit_as_stated']}
        if band is None:
            row.update(status=NOT_COVERED, band=None, limit_per_m2=None)
        elif band.get('by_agreement'):
            row.update(status=BY_AGREEMENT, band={'low_m': band['low_m'], 'high_m': band['high_m'],
                                                  'label': band['label']},
                       limit_per_m2=None)
        else:
            v = band['limits_as_stated'][table['grades'].index(g)]
            row.update(status=LIMIT_FOUND if v is not None else NOT_CAPTURED,
                       band={'low_m': band['low_m'], 'high_m': band['high_m'],
                             'label': band['label']},
                       limit_per_m2=bpr.pinholes_per_m2(v, table['unit_as_stated']))
        row['sentence'] = _pinhole_sentence(row, table, gauge_m, single and grade is not None,
                                            grade)
        rows.append(row)
    return band, rows


_GRADE_WORDS = {'ultra_high': 'ultra-high grade', 'high': 'high grade',
                'ordinary': 'ordinary grade', bpr.PINHOLE_SINGLE: 'every grade (one limit)'}


def _pinhole_sentence(row, table, gauge_m, grade_not_used, grade):
    std, gw = table['standard'], _GRADE_WORDS[row['grade']]
    if row['status'] == NOT_COVERED:
        return (f'{std} has no published limit for this gauge ({_um(gauge_m)}): no band of the '
                f'table holds it (not covered: {"; ".join(table["uncovered"])}). No limit is '
                'assumed or extrapolated.')
    lab = row['band']['label']
    if row['status'] == BY_AGREEMENT:
        return (f'{std}, {gw}, band {lab}: the standard sets no number here; the pinhole count '
                f'is by agreement between supplier and customer [{table["source"]} '
                f'{table["read_tag"]}]. No limit is assumed.')
    if row['status'] == NOT_CAPTURED:
        return (f'{std}, {gw}, band {lab}: the source as read does not give this limit (not '
                f'captured) [{table["source"]} {table["read_tag"]}]. No limit is assumed.')
    extra = (f' This standard sets one limit for every grade; the {_GRADE_WORDS[grade]} '
             'entered is not used.' if grade_not_used else '')
    return (f'{std}, {gw}, band {lab}: at most {row["limit_per_m2"]:g} pinholes per m², '
            f'{bpr.PINHOLE_NOT_A_PREDICTION} [{table["source"]} {table["read_tag"]}].{extra}')


def final_gauge(case, entered):
    """(gauge m, basis dict): the entered final gauge, else the smallest exit gauge of the pass
    list (case pass first, then the schedule rows; the first such row at a tie)."""
    if entered is not None:
        return entered, {'basis': 'entered', 'label': None, 'row_index': None,
                         'sentence': f'Final gauge {_um(entered)}, as entered.'}
    passes = [('case pass', case['pass'])] + [(r['label'], r) for r in case.get('schedule')
                                               or []]
    best = 0
    for i, (_, p) in enumerate(passes):
        if p['exit_thickness_m'] < passes[best][1]['exit_thickness_m']:
            best = i
    lab, p = passes[best]
    h = p['exit_thickness_m']
    return h, {'basis': 'smallest exit gauge of the pass list', 'label': lab, 'row_index': best,
               'sentence': (f'Final gauge {_um(h)}: the smallest exit gauge of the pass list '
                            f'(row "{lab}").')}


def standards_for(case, entered):
    """(standards, status, basis): the entered standard, else by material.product."""
    if entered is not None:
        return [entered], CHECKED, 'entered (recipe_checks.pinhole_standard)'
    pid = case['material'].get('product')
    if pid is None:
        return [], NO_PRODUCT, 'material.product is not entered'
    if pid in bpr.THERMAL_COLLECTOR_PRODUCTS:
        return list(BATTERY_STANDARDS), CHECKED, f'material.product {pid}'
    try:
        fam = bpr.product(pid).family
    except (ValueError, KeyError):
        fam = None
    if fam == 'packaging_household':
        return list(PACKAGING_STANDARDS), CHECKED, f'material.product {pid}'
    return [], NO_TABLE, f'material.product {pid}'


PINHOLE_CONTEXT_USE = 'context only, not used by the rule'


def pinhole_context(gauge_m):
    """The context of the pinhole rule at a final gauge (SPEC29 package 14): the repository's
    particle statement (``band_products.PINHOLE_CONTEXT``, TM-LB15, unchanged), what the full
    paper adds for 40 µm pouch foil (research step N.R8, context for that foil only) and, at a
    final gauge of 6 to 7 µm, the measured count at 6.35 µm [PK-S3 FT]. Never used by the rule:
    no status, no flag, nothing compared."""
    items = [dict(s.to_dict(), use=PINHOLE_CONTEXT_USE) for s in bpr.PINHOLE_CONTEXT]
    pc = bpr.PINHOLE_POUCH_FOIL_CONTEXT
    items.append({'topic': 'pouch_foil', 'text': pc['text'], 'sources': [pc['source']],
                  'read_status': pc['read_tag'], 'read_note': pc['read_note'],
                  'applies_to': pc['applies_to'],
                  'use': PINHOLE_CONTEXT_USE})
    rc = bpr.PINHOLE_REFERENCE_COUNT
    if rc['shown_from_m'] - GAUGE_TOL_M <= gauge_m <= rc['shown_to_m'] + GAUGE_TOL_M:
        items.append({'topic': 'reference_count', 'text': rc['text'], 'sources': [rc['source']],
                      'read_status': rc['read_tag'], 'read_note': rc['read_note'],
                      'gauge_m': rc['gauge_m'],
                      'count_per_m2': rc['count_per_m2'], 'use': 'reference, not a limit'})
    words = ' '.join(f'{x["text"]} [{", ".join(x["sources"])}; {x["read_status"]}]'
                     for x in items)
    return {'use': PINHOLE_CONTEXT_USE, 'items': items,
            'sentence': 'Context, not used by the rule: ' + words}


def pinholes(case, rc):
    stds, status, basis = standards_for(case, rc['pinhole_standard'])
    h, gb = final_gauge(case, rc['final_gauge_m'])
    out = {'status': status, 'standard_basis': basis, 'final_gauge_m': h, 'final_gauge': gb,
           'grade_entered': rc['pinhole_grade'], 'standards': []}
    tables = {t['standard']: t for t in bpr.PINHOLE_LIMITS}
    for s in stds:
        t = tables[s]
        band, rows = pinhole_lookup(t, h, rc['pinhole_grade'])
        out['standards'].append({
            'standard': s, 'scope': t['scope'], 'source': t['source'], 'read_tag': t['read_tag'],
            'read_note': t['read_note'],
            'gauge_status': NOT_COVERED if band is None else 'IN_BAND',
            'band': None if band is None else {'low_m': band['low_m'], 'high_m': band['high_m'],
                                               'label': band['label']},
            'uncovered': list(t['uncovered']), 'rows': rows})
    if stds:     # SPEC29 package 14 (added key): context, never used by the rule
        out['context'] = pinhole_context(h)
    if status == NO_PRODUCT:
        out['sentence'] = ('No pinhole limit looked up: no product is entered '
                           '(material.product) and no standard either '
                           '(recipe_checks.pinhole_standard).')
    elif status == NO_TABLE:
        out['sentence'] = (f'No pinhole table for this product ({basis}): the sourced tables '
                           'are for battery collector foil and for packaging and household '
                           'foil. Enter recipe_checks.pinhole_standard to use one of them.')
    else:
        out['sentence'] = (f'Pinhole acceptance limits at {_um(h)} ({gb["basis"]}) from '
                           f'{" and ".join(stds)} ({basis}); '
                           + ('every grade listed (no grade entered).'
                              if rc['pinhole_grade'] is None else
                              f'{_GRADE_WORDS[rc["pinhole_grade"]]} entered.'))
    return out


# =============================================================================== softening
def coil_temperature(result, rc):
    """The coil temperature the check compares: entered, else from width.coil_temperature."""
    if rc['coil_temperature_k'] is not None:
        t = rc['coil_temperature_k']
        return {'status': 'ENTERED', 'value_k': t,
                'sentence': f'Coil temperature {t:.5g} K ({_c(t)}), as entered.'}
    w = result.get('width') if isinstance(result.get('width'), dict) else {}
    ct = w.get('coil_temperature')
    if isinstance(ct, dict) and ct.get('winding_temperature_k') is not None and \
            ct.get('regime') is not None:
        t = max([ct['winding_temperature_k']] + [r['hottest_k'] for r in ct.get('cooling')
                                                 or []])
        regime = ct['regime']
        how = ('the winding temperature, an upper bound (the modelled strip exit temperature)'
               if regime != 'warming' else
               'the hottest point at the longest hold time (the coil warms up toward its '
               'surroundings)')
        return {'status': 'FROM_COIL_TEMPERATURE_SECTION', 'value_k': t, 'regime': regime,
                'winding_temperature_k': ct['winding_temperature_k'],
                'sentence': (f'Coil temperature {t:.5g} K ({_c(t)}): {how}, from the coil '
                             'temperature section.')}
    why = ''
    if isinstance(ct, dict):
        why = (' The coil temperature section was not computed: '
               + str(ct.get('reason') or ct.get('error') or 'no reason given') + '.')
    return {'status': 'MISSING', 'value_k': None,
            'sentence': ('No coil temperature: the check needs one, entered '
                         '(recipe_checks.coil_temperature_k) or computed '
                         '(width_model.coil_thermal).' + why)}


_FALL_WORDS = {
    'FOUND': 'it falls below 90 °C after about {t} on the computed cooling curve',
    'NOT_REACHED_WITHIN_LONGEST_HOLD': ('it is still above 90 °C at the longest hold time '
                                        'computed ({hold})'),
    'LIMIT_BELOW_AMBIENT': ('its surroundings are at or above 90 °C, so it does not fall below '
                            '90 °C'),
    'BELOW_AT_WINDING': 'it is not above 90 °C at winding (time above it: none)',
    'COIL_WARMS_NOT_COOLS': ('it warms up toward its surroundings, so a time to fall below '
                             '90 °C does not apply'),
    'AT_AMBIENT_ALREADY': ('it is already at the surrounding temperature, so a time to fall '
                           'below 90 °C does not apply'),
}


def _time_above_90(result, rc, temp):
    if temp['status'] == 'ENTERED':
        if rc['hold_time_s'] is None:
            return {'status': 'HOLD_TIME_NOT_ENTERED', 'value_s': None,
                    'words': 'the hold time at this temperature is not entered'}
        return {'status': 'ENTERED_HOLD_TIME', 'value_s': rc['hold_time_s'],
                'words': (f'it is held at this temperature for {_duration(rc["hold_time_s"])}, '
                          'as entered')}
    ct = result['width']['coil_temperature']
    row = next((r for r in ct.get('limit_rows') or []
                if r.get('limit') == 'elongation_decay_above'), None)
    if row is None:
        return {'status': 'NO_COOLING_CURVE_ROW', 'value_s': None,
                'words': ('the coil temperature section has no 90 °C row (it adds its limit '
                          'rows for battery collector foil only)')}
    st = row['time_to_fall_below_status']
    words = _FALL_WORDS.get(st, 'the cooling curve gives no time')
    t = row.get('time_to_fall_below_s')
    words = words.format(t=_duration(t) if t is not None else '',
                         hold=_duration(row.get('longest_hold_time_s') or 0.0))
    return {'status': st, 'value_s': t, 'longest_hold_time_s': row.get('longest_hold_time_s'),
            'words': words}


def battery_row(case, result, rc, temp):
    tc = result.get('thermal_check')
    if isinstance(tc, dict) and 'battery_coil_limits_apply' in tc:
        applies = bool(tc['battery_coil_limits_apply'])
        how = 'thermal_check.battery_coil_limits_apply'
    else:
        applies = case['material'].get('product') in bpr.THERMAL_COLLECTOR_PRODUCTS
        how = 'material.product (the thermal check\'s own rule)'
    d = bpr.BATTERY_ELONGATION_DECAY
    row = {'threshold_k': d['threshold_k'], 'source': d['source'], 'read_tag': d['read_tag'],
           'applies_basis': how, 'statement': d['statement']}
    if not applies:
        row.update(status=NOT_BATTERY, time_above_90_c=None,
                   sentence=('Not battery collector foil: the published 90 °C elongation '
                             'statement is for battery foil and is not applied.'))
        return row
    if temp['value_k'] is None:
        row.update(status=NO_TEMPERATURE, time_above_90_c=None,
                   sentence=('Battery foil 90 °C row not assessable: no coil temperature '
                             '(enter recipe_checks.coil_temperature_k, or width_model.'
                             'coil_thermal for a computed one).'))
        return row
    t = temp['value_k']
    above = bpr.exceeds_published_maximum(t - bpr.C_TO_K, d['threshold_k'] - bpr.C_TO_K)
    tim = _time_above_90(result, rc, temp)
    if not above and temp['status'] == 'ENTERED':
        tim = {'status': 'NOT_ABOVE', 'value_s': 0.0, 'words': 'it is not above 90 °C'}
    row['time_above_90_c'] = tim
    if above:
        row.update(status=ABOVE_90, sentence=(
            f'The coil at {_c(t)} is above 90 °C; {tim["words"]}. Published for battery '
            'foil: elongation falls with time above 90 °C, by over 20 % at worst; a '
            '98 °C coil decays for over 60 days; coils at or below 80 °C settle in 16-20 days '
            f'[{d["source"]}; {d["read_tag"]}]. A statement, not a model: no decay is '
            'computed.'))
    else:
        row.update(status=NOT_ABOVE_90, sentence=(
            f'The coil at {_c(t)} is not above 90 °C, where the published battery-foil '
            f'elongation decay starts [{d["source"]}; at exactly 90 °C the source does not say]; '
            'the 75 / 80 °C coil limits are checked by the process-temperature check.'))
    return row


def _onset_status(t, r):
    lo, hi = r['onset_low_k'], r['onset_high_k']
    if t < lo - TEMPERATURE_TOL_K:
        return BELOW_ONSET
    if hi is None:
        return INSIDE_ONSET if t > lo + TEMPERATURE_TOL_K else BELOW_ONSET
    if t <= hi + TEMPERATURE_TOL_K:
        return INSIDE_ONSET
    return ABOVE_ONSET


_ONSET_WORDS = {BELOW_ONSET: 'below the published softening onset',
                INSIDE_ONSET: 'inside the published onset range',
                ABOVE_ONSET: 'above the published softening onset'}


def _temper(t):
    return (t or '').strip().upper()


def _row_label(r):
    """'[source tag]', with 'a vendor statement' for a vendor row (weaker than a test)."""
    return (f'[{r["source"]} {r["read_tag"]}; a vendor statement]'
            if r['kind'] == 'vendor statement' else f'[{r["source"]} {r["read_tag"]}]')


def onset_row(case, temp):
    """The published onsets of the alloy group of ``material.alloy``. A row stated for one
    temper (the 1235-H18 vendor statement) applies only to a case with that temper entered; a
    case with another or no temper gets ``ONSET_STATED_FOR_ANOTHER_TEMPER`` for that row (the
    statement is not stretched)."""
    m = case['material']
    alloy = m.get('alloy')
    des = alloy_designation(alloy)
    case_temper = _temper(m.get('temper'))
    rows = [r for r in bpr.SOFTENING_ONSETS if des in r['alloys']]
    out = {'alloy': alloy, 'designation': des, 'temper': m.get('temper'), 'rows': []}
    if not rows:
        out.update(status=NO_ONSET, sentence=(
            f'No published softening onset for alloy {alloy} was found in the sources: '
            'no limit is assumed (published onsets: '
            + '; '.join(f'{r["group"]} {r["as_stated"]}' for r in bpr.SOFTENING_ONSETS)
            + ').'))
        return out
    unconfirmed = m.get('alloy_temper_stated') is False
    t = temp['value_k']
    for r in rows:
        x = {'group': r['group'], 'onset_low_k': r['onset_low_k'],
             'onset_high_k': r['onset_high_k'], 'as_stated': r['as_stated'],
             'condition': r['condition'], 'source': r['source'], 'read_tag': r['read_tag'],
             'temper': r['temper'], 'kind': r['kind']}
        lab = _row_label(r)
        if r['temper'] is not None and case_temper != _temper(r['temper']):
            x['status'] = OTHER_TEMPER
            x['sentence'] = (f'{r["group"]}: {r["as_stated"]} {lab}. The statement covers '
                             f'{des}-{r["temper"]} only; the case\'s temper is '
                             + (f'{m.get("temper")}' if case_temper else 'not entered')
                             + ': the case does not show that it is H18, so the statement is not '
                             'applied.')
        elif t is None:
            x['status'] = NO_TEMPERATURE
            x['sentence'] = (f'{r["group"]}: {r["as_stated"]} {lab}; not compared: no coil '
                             'temperature.')
        else:
            x['status'] = _onset_status(t, r)
            x['sentence'] = (f'{r["group"]}: the coil at {_c(t)} is {_ONSET_WORDS[x["status"]]} '
                             f'({r["as_stated"]}; {r["condition"]}) {lab}.')
        if r['temper'] is not None and x['status'] != OTHER_TEMPER and unconfirmed:
            x['sentence'] += (' The case\'s alloy and temper are a literature proposal, not a '
                              'plant statement (material.alloy_temper_stated is false).')
        out['rows'].append(x)
    applied = [x for x in out['rows'] if x['status'] != OTHER_TEMPER]
    vendor = any(x['kind'] == 'vendor statement' for x in applied)
    if not applied:
        out.update(status=OTHER_TEMPER, sentence=(
            f'Alloy {alloy}: the only published softening statement for it is stated for '
            'another temper than the case\'s (see the row); no limit is assumed.'))
        return out
    if t is None:
        out.update(status=NO_TEMPERATURE, sentence=(
            f'Softening onset of alloy {alloy} not compared: no coil temperature (enter '
            'recipe_checks.coil_temperature_k, or width_model.coil_thermal for a computed '
            'one).'))
        return out
    worst = max((x['status'] for x in applied), key=_SEVERITY.get)
    out['status'] = worst
    tail = (' At least one row is a vendor statement only, weaker than a published test.'
            if vendor else '')
    out['sentence'] = (f'Alloy {alloy}: the coil at {_c(t)} is {_ONSET_WORDS[worst]} in at '
                       f'least one published row; {bpr.SOFTENING_NOT_A_LIMIT}.' + tail
                       if worst != BELOW_ONSET else
                       f'Alloy {alloy}: the coil at {_c(t)} is below every published '
                       f'softening onset of this alloy; {bpr.SOFTENING_NOT_A_LIMIT}, and a '
                       'temperature below it is not shown to be safe.' + tail)
    return out


# SPEC29 package 6 (L2 G-MAT-04): softening in storage at room temperature after very large
# strain [L2-FAN22 FT, printed table]. A context line for collector products, not a limit: no
# status of its own, no flag, nothing compared.
STORAGE_SOFTENING = {
    'source': 'L2-FAN22', 'read_tag': 'FT',
    'applies_to': 'products of band_products.THERMAL_COLLECTOR_PRODUCTS',
    'basis': 'context, not a limit (printed table of one paper, two alloys)',
    'sentence': ('A hard 1xxx foil rolled to very large strain loses 3 to 5 % of its proof stress '
                 'in 4 to 16 days at room temperature [L2-FAN22 FT: 1060 with 0.04 % Cu at '
                 'strain 5.7, 196 → 186 MPa in 4 days; 1100 with 0.26 % Si at strain 5.5, '
                 '218 → 211 MPa in 16 days]: a strength measured days after rolling can be that '
                 'much below the as-rolled value.')}


def storage_softening(case):
    """The storage-softening context line for a collector product, else None (no key)."""
    if case['material'].get('product') not in bpr.THERMAL_COLLECTOR_PRODUCTS:
        return None
    return dict(STORAGE_SOFTENING)


def softening(case, result, rc):
    temp = coil_temperature(result, rc)
    out = {'status': CHECKED if temp['value_k'] is not None else NOT_ASSESSABLE,
           'coil_temperature': temp,
           'battery_90_c': battery_row(case, result, rc, temp),
           'onset': onset_row(case, temp)}
    st = storage_softening(case)        # SPEC29 package 6: a context line, collector products
    if st is not None:
        out['storage_softening'] = st
    if temp['value_k'] is None:
        out['reason'] = ('needs a coil temperature (entered, or width_model.coil_thermal)')
    return out


# =============================================================================== section
def section(case, result):
    """The ``recipe_checks`` result (the case has the section; the caller handles absence)."""
    rc = case['recipe_checks']
    soft = softening(case, result, rc)
    pin = pinholes(case, rc)
    flags = [CHECKED_FLAG]
    if soft['coil_temperature']['status'] == 'FROM_COIL_TEMPERATURE_SECTION':
        from .band_width import CT_FLAG_UPPER
        flags.append(CT_FLAG_UPPER)
    if soft['battery_90_c']['status'] == ABOVE_90:
        flags.append(DECAY_FLAG)
    if soft['onset']['status'] in (INSIDE_ONSET, ABOVE_ONSET):
        flags.append(ONSET_FLAG)
    if any(s['gauge_status'] == NOT_COVERED for s in pin['standards']):
        flags.append(GAUGE_FLAG)
    return {'status': STATUS, 'not_supplied': False, 'provenance': rc['provenance'],
            'softening': soft, 'pinholes': pin,
            'missing': [bpr.SOFTENING_MISSING, bpr.PINHOLE_MISSING],
            'basis': list(BASIS), 'flags': flags, 'limitations': list(LIMITATIONS),
            'note': ('Rule checks against published limits: no model, no score; neither rule '
                     'touches an evidence item or a hypothesis.')}


def all_sentences(sec):
    """Every sentence of the section a plant reader may see (for the L2 tests)."""
    out = []
    soft = sec['softening']
    out.append(soft['coil_temperature']['sentence'])
    if soft.get('reason'):
        out.append(soft['reason'])
    out.append(soft['battery_90_c']['sentence'])
    tim = soft['battery_90_c'].get('time_above_90_c')
    if tim:
        out.append(tim['words'])
    out.append(soft['onset']['sentence'])
    out += [r['sentence'] for r in soft['onset']['rows']]
    if soft.get('storage_softening'):
        out.append(soft['storage_softening']['sentence'])
    pin = sec['pinholes']
    out += [pin['sentence'], pin['final_gauge']['sentence']]
    for s in pin['standards']:
        out += [r['sentence'] for r in s['rows']]
    return out + list(sec['missing']) + list(sec['limitations']) + [sec['note']]
