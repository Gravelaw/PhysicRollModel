"""Thin gauges and the doubled pass (SPEC29): the gauge floors as one table.

``FLOORS`` holds the tool's rule of what it builds to, what it covers with a mark and what it
refuses, for the two kinds of last pass: a SINGLE SHEET (both sides bright) and a DOUBLED pass
(two sheets in one roll gap, one matt side each). Each threshold is a gauge PER SHEET at the
exit of the last pass. The table is the owner's scope decision on the research's reading of
published reports (``docs/research/band-screening-2026-11/thin-foil-lowest-gauge.md`` Part 5.1,
cited ``LG Part 5.1``); it is not a physical limit and no number in it was measured on a mill.
Every cell carries its evidence level and its sources as the research note gives them (read
tags never upgraded).

The engine (``band_diagnosis``, the block ``foil_regime.gauge_floor``), the set-up check (the
model-domain row's ``gauge_floor``) and the recipe search (the product gauge) read this one
table, so that the same floors and the same words appear everywhere.

``ROLL_GAP_REACH_M`` is a different thing: the guard of the roll-gap models on the STRIP in the
roll gap (``chatter.BITE_MIN_EXIT_THICKNESS_M``, 8 µm). A single sheet of 8 µm meets it, and so
does a doubled pack of 2 x 4.0 µm (one strip of 8 µm); only a single sheet of 6 to below 8 µm
needs a roll gap below it. Nothing below a refuse floor is solved, by any path.

Standard library only; nothing here changes a roll-gap number.
"""
import math

from .chatter import BITE_MIN_EXIT_THICKNESS_M

SCHEMA = 'physicroll.thin_gauge.v1'
KINDS = ('single_sheet', 'doubled')
NOT_KNOWN = 'not_known'
LEVELS = ('build', 'cover_marked', 'refuse')
NEEDS_KIND = 'NEEDS_KIND'
ROLL_GAP_REACH_M = BITE_MIN_EXIT_THICKNESS_M    # the guard of the roll-gap models on the strip
GAUGE_TOL_M = 1e-12                             # a gauge within this of a threshold is on it

# The flags of the floors (written inside the blocks that carry a floor record, never into a
# result's top-level flag list: the guided app does not translate them yet, SPEC29 package 18)
COVERED_FLAG = 'GAUGE_FLOOR_COVERED_WITH_MARK'
REFUSED_FLAG = 'GAUGE_BELOW_FLOOR_REFUSED'
NEEDS_KIND_FLAG = 'LAST_PASS_KIND_NEEDED_BELOW_8_UM'
FLAGS = {
    COVERED_FLAG: 'The last-pass gauge is in the band the tool covers with a mark: reported as '
                  'rolled by few or only at the limit, with no published check.',
    REFUSED_FLAG: 'The last-pass gauge is below the floor for its kind of last pass; the tool '
                  'solves nothing there.',
    NEEDS_KIND_FLAG: 'Below 8 µm the floors differ by kind of last pass, and whether the last '
                     'pass is doubled is not known.'}
LEVEL_FLAG = {'build': None, 'cover_marked': COVERED_FLAG, 'refuse': REFUSED_FLAG,
              NEEDS_KIND: NEEDS_KIND_FLAG}

KIND_WORDS = {'single_sheet': 'single-sheet last pass (both sides bright)',
              'doubled': 'doubled last pass (two sheets, one matt side each)',
              NOT_KNOWN: 'last pass of a kind not known (single sheet or doubled)'}
LEVEL_WORDS = {'build': 'built to', 'cover_marked': 'covered with a mark',
               'refuse': 'refused', NEEDS_KIND: 'needs the kind of last pass'}

# kind -> rows from the thinnest level up; each row: the level, the lowest gauge per sheet of
# the level (None: no lower end), the evidence line and the sources of LG Part 5.1, the sentence
FLOORS = {
    'single_sheet': (
        {'level': 'refuse', 'low_m': None, 'high_m': 6e-6,
         'gauge_words': 'below 6 µm',
         'evidence': 'absence of any report as product or trial, plus two patents (EX)',
         'sources': ('LG-CN45B EX', 'LG-CN2019 EX'),
         'sentence': 'No single-sheet aluminium foil below 6 µm is reported, as product or as '
                     'trial; two patents state that 4.5 µm single sheet is beyond the rolling '
                     'limit; such gauges are rolled doubled [LG-CN45B EX, LG-CN2019 EX].'},
        {'level': 'cover_marked', 'low_m': 6e-6, 'high_m': 8e-6,
         'gauge_words': '6 µm to below 8 µm',
         'evidence': 'trade statements (VP); weak for 6 µm',
         'sources': ('LG-CBEA24 VP', 'TF-SMM25b VP', 'TF-CBEA23 VP'),
         'sentence': 'Single sheet of 6 µm to below 8 µm: reported as produced by few (7 µm) or '
                     'only as an open question (6 µm); no published set-up; below every '
                     'published check [LG-CBEA24 VP, TF-SMM25b VP, TF-CBEA23 VP].'},
        {'level': 'build', 'low_m': 8e-6, 'high_m': None,
         'gauge_words': '8 µm and above',
         'evidence': ('producers\' statements of volume (VP); two patent set-ups (EX); no '
                      'standard read below 8 µm; no measured pass'),
         'sources': ('TF-STD25 VP', 'TF-SMM25b VP', 'LG-CBEA24 VP', 'TF-CN1207 EX',
                     'LG-CN45B EX'),
         'sentence': 'Single sheet of 8 µm and above: inside the floors the tool is built to; '
                     '8 µm two-side-bright foil is reported in volume production by a few '
                     'producers and two patents print set-ups ending at 8 and 9 µm; no measured '
                     'pass [TF-STD25 VP, TF-SMM25b VP, LG-CBEA24 VP, TF-CN1207 EX, LG-CN45B '
                     'EX].'}),
    'doubled': (
        {'level': 'refuse', 'low_m': None, 'high_m': 4.0e-6,
         'gauge_words': 'below 4.0 µm per sheet',
         'evidence': ('laboratory and other-process evidence (FT, VP); one unverified trader\'s '
                      'claim against it'),
         'sources': ('TF-NIE24 FT', 'LG-KIT89 EX', 'LG-LAB VP', 'LG-ZR12 VP'),
         'sentence': 'Rolled aluminium foil below 4 µm is not reported as a product of a foil '
                     'mill; thinner layers are made by beating, by vapour deposition or as '
                     'laboratory pieces rolled inside other sheets (one trader\'s claim of 3 µm '
                     'is unverified) [TF-NIE24 FT, LG-KIT89 EX, LG-LAB VP, LG-ZR12 VP].'},
        {'level': 'cover_marked', 'low_m': 4.0e-6, 'high_m': 4.5e-6,
         'gauge_words': '4.0 µm to below 4.5 µm per sheet',
         'evidence': ('a standard\'s lower limit (EX); one review (EX); two patents (one '
                      'abstract only); trade statements (VP)'),
         'sources': ('TF-GB3198 EX', 'LG-FUK90 EX', 'TF-CN1028 EX', 'LG-CN6L AB', 'LG-BM06 VP',
                     'TF-SMM21 VP', 'TF-CBEA23 VP'),
         'sentence': 'Doubled pass of 2 x 4.0 µm to below 2 x 4.5 µm: at the limit of doubled '
                     'rolling; published routes use four or six sheets or unequal sheets; no '
                     'producer\'s data sheet [TF-GB3198 EX, LG-FUK90 EX, TF-CN1028 EX, LG-CN6L '
                     'AB, LG-BM06 VP, TF-SMM21 VP, TF-CBEA23 VP].'},
        {'level': 'build', 'low_m': 4.5e-6, 'high_m': None,
         'gauge_words': '4.5 µm per sheet and above',
         'evidence': ('a product standard (EX); producers\' sheets (VP); a mill builder\'s '
                      'stated minimum (VP); patents with schedules (EX), one with a force'),
         'sources': ('LG-GB22642 EX', 'TF-AMC VP', 'TF-SAM VP', 'LG-CNMN21 VP', 'LG-ACH VP',
                     'LG-CN45B EX', 'TF-CN2022 EX', 'PQF-CN102 EX'),
         'sentence': 'Doubled pass of 2 x 4.5 µm and above: inside the floors the tool is built '
                     'to; capacitor foil of 4.5 µm is a standard product rolled doubled, and '
                     'patents print doubled set-ups ending at 4.5 to 5 µm per sheet [LG-GB22642 '
                     'EX, TF-AMC VP, TF-SAM VP, LG-CNMN21 VP, LG-ACH VP, LG-CN45B EX, TF-CN2022 '
                     'EX, PQF-CN102 EX].'}),
}
FLOORS_SOURCE = ('the owner\'s scope decision on the floors of LG Part 5.1 (thin-foil-lowest-'
                 'gauge.md), SPEC29; a rule of what the tool solves, marks and refuses, not a '
                 'physical limit')
NEEDS_KIND_SENTENCE = ('Below 8 µm the floors differ by kind of last pass (single sheet: 8 µm '
                       'built to, 6 µm to below 8 µm covered with a mark, below 6 µm refused; '
                       'doubled: 4.5 µm per sheet built to, 4.0 µm to below 4.5 µm covered '
                       'with a mark, below 4.0 µm refused): enter whether the last pass is '
                       'doubled (material.final_pass_doubled).')
REACH_SENTENCE = ('The roll gap of the tool reaches a strip of 8 µm today (the guard of the '
                  'roll-gap models is on the strip in the roll gap); this gauge needs a thinner '
                  'strip, so no roll gap is solved for it.')
DOUBLED_STRIP_SENTENCE = ('The 8 µm guard of the roll-gap models is on the strip in the roll '
                          'gap: a doubled pack is two sheets in one roll gap (a pack of 2 x 4.0 '
                          'µm is a strip of 8 µm); the tool does not model the pack, and shows '
                          'it only as an estimate, one strip of twice the gauge, beside that '
                          'statement (SPEC29 package 12).')


def _check_table():
    for kind in KINDS:
        rows = FLOORS[kind]
        if tuple(r['level'] for r in rows) != ('refuse', 'cover_marked', 'build'):
            raise ValueError(f'FLOORS[{kind!r}]: levels must run refuse, cover_marked, build')
        if rows[0]['low_m'] is not None or rows[-1]['high_m'] is not None:
            raise ValueError(f'FLOORS[{kind!r}]: open at both ends')
        for a, b in zip(rows, rows[1:]):
            if a['high_m'] != b['low_m']:
                raise ValueError(f'FLOORS[{kind!r}]: the levels must meet')
        for r in rows:
            if not r['sources'] or not r['evidence'] or not r['sentence']:
                raise ValueError(f'FLOORS[{kind!r}] {r["level"]}: evidence, sources and '
                                 'sentence are required')


_check_table()


def floor_m(kind, level):
    """The lowest gauge per sheet of ``level`` for ``kind`` (None for 'refuse')."""
    return next(r['low_m'] for r in FLOORS[kind] if r['level'] == level)


def lowest_floor_m():
    """The lowest gauge per sheet any kind of last pass is covered at (4.0 µm, doubled)."""
    return min(floor_m(k, 'cover_marked') for k in KINDS)


def _row(gauge_per_sheet_m, kind):
    for r in reversed(FLOORS[kind]):
        if r['low_m'] is None or gauge_per_sheet_m >= r['low_m'] - GAUGE_TOL_M:
            return r
    return FLOORS[kind][0]


def kind_from_word(word):
    """'yes' / 'no' / anything else (``reject_register.last_pass_doubled``) -> kind."""
    return {'yes': 'doubled', 'no': 'single_sheet'}.get(word, NOT_KNOWN)


def floor_level(gauge_per_sheet_m, kind):
    """``(level, sentence, sources)`` of a last-pass gauge per sheet: level 'build',
    'cover_marked' or 'refuse' (``FLOORS``), or ``NEEDS_KIND`` when ``kind`` is 'not_known' and
    the two kinds disagree (from 4.0 µm to below 8 µm). Below 4.0 µm every kind refuses; from
    8 µm up every kind is built to."""
    if gauge_per_sheet_m is None or not gauge_per_sheet_m > 0:
        raise ValueError('floor_level needs a positive gauge per sheet (m)')
    if kind in KINDS:
        r = _row(gauge_per_sheet_m, kind)
        return r['level'], r['sentence'], tuple(r['sources'])
    if kind != NOT_KNOWN:
        raise ValueError(f'kind must be one of {list(KINDS) + [NOT_KNOWN]}')
    single = _row(gauge_per_sheet_m, 'single_sheet')
    double = _row(gauge_per_sheet_m, 'doubled')
    if single['level'] == double['level']:
        # both refuse (below 4.0 µm) or both build (8 µm and above): the stricter wording
        r = double if single['level'] == 'refuse' else single
        return r['level'], r['sentence'], tuple(r['sources'])
    return NEEDS_KIND, NEEDS_KIND_SENTENCE, ()


def strip_gauge_m(gauge_per_sheet_m, kind):
    """The gauge in the roll gap: twice the sheet for a doubled pass, the sheet for a single
    sheet, None when the kind is not known."""
    if kind == 'doubled':
        return 2.0 * gauge_per_sheet_m
    if kind == 'single_sheet':
        return gauge_per_sheet_m
    return None


def record(gauge_per_sheet_m, kind, kind_from, pass_label):
    """The floor record a result carries for one pass (``foil_regime.gauge_floor``, the
    set-up check's model-domain row): the kind and where it came from, the level and its words,
    the evidence and sources of the cell, the flag (None when built to) and the sentence."""
    level, sentence, sources = floor_level(gauge_per_sheet_m, kind)
    if kind in KINDS:
        row = _row(gauge_per_sheet_m, kind)
    elif level in ('build', 'refuse'):          # both kinds agree; the row floor_level quoted
        row = _row(gauge_per_sheet_m, 'single_sheet' if level == 'build' else 'doubled')
    else:
        row = None
    words = [sentence]
    strip = strip_gauge_m(gauge_per_sheet_m, kind)
    if level == 'cover_marked' and strip is not None and strip < ROLL_GAP_REACH_M - GAUGE_TOL_M:
        words.append(REACH_SENTENCE)
    if kind == 'doubled' and level != 'refuse':
        words.append(DOUBLED_STRIP_SENTENCE)
    return {'pass': pass_label, 'gauge_per_sheet_m': gauge_per_sheet_m,
            'kind': kind, 'kind_from': kind_from, 'strip_gauge_m': strip,
            'level': level, 'level_words': LEVEL_WORDS[level],
            'evidence': row['evidence'] if row else None,
            'sources': list(sources), 'flag': LEVEL_FLAG[level],
            'sentence': ' '.join(words), 'basis': FLOORS_SOURCE}


# ------------------------------------------------------------------ the source of a roll gap
DEFAULT_FOIL_MODEL = 'DEFAULT_FOIL_MODEL'
SECOND_FOIL_MODEL = 'SECOND_FOIL_MODEL_ONLY_UNVALIDATED'
NO_ROLL_GAP = 'NO_ROLL_GAP'
SHEET_MODEL = 'SHEET_GAUGE_MODEL'
SUPPLIED = 'SUPPLIED_ROLL_GAP'
BITE_SOURCES = {
    DEFAULT_FOIL_MODEL: 'The roll gap comes from the experimental mattress foil model; not '
                        'validated, and too low in force on thin foil.',
    SECOND_FOIL_MODEL: 'The roll gap comes from the reduced half-space foil model, which is not '
                       'validated on a mill.',
    NO_ROLL_GAP: 'No roll gap: no roll-gap model gave a result for this pass, so every part '
                 'that needs one is not assessed.',
    SHEET_MODEL: 'The roll gap comes from the sheet-gauge model (slab with Hitchcock '
                 'flattening).',
    SUPPLIED: 'The roll-gap values were supplied, not computed by the tool.'}
_MODEL_SOURCE = {'experimental_mattress': DEFAULT_FOIL_MODEL,
                 'reduced_half_space': SECOND_FOIL_MODEL,
                 'hitchcock': SHEET_MODEL, 'supplied': SUPPLIED}


def bite_source(bite_model, bite_error=None):
    """``{'source', 'text'}`` of one pass: the mattress foil model, the half-space foil
    model (both unvalidated), or no roll gap (TF rank 1 (a)); a sheet-gauge pass and supplied values have
    their own words. ``bite_model`` is ``band_width.bite_model_name`` of the bite (None: no
    bite); a pass with ``bite_error`` and no bite has no roll gap."""
    code = NO_ROLL_GAP if bite_model is None else _MODEL_SOURCE.get(bite_model, NO_ROLL_GAP)
    if bite_error and bite_model is None:
        code = NO_ROLL_GAP
    return {'source': code, 'text': BITE_SOURCES[code]}


def table():
    """The floors as one JSON-serialisable dict (for a reader and the guide)."""
    return {'schema': SCHEMA, 'basis': FLOORS_SOURCE,
            'roll_gap_reach_m': ROLL_GAP_REACH_M,
            'kinds': {k: [{'level': r['level'], 'low_m': r['low_m'], 'high_m': r['high_m'],
                           'gauge_words': r['gauge_words'], 'evidence': r['evidence'],
                           'sources': list(r['sources']), 'sentence': r['sentence']}
                          for r in FLOORS[k]] for k in KINDS},
            'needs_kind': NEEDS_KIND_SENTENCE, 'flags': dict(FLAGS),
            # SPEC29 package 13 (A1): no basis below 8 µm; Stone's printed form as context
            'below_8_um_single_sheet': NO_BASIS_BELOW_8_UM,
            'stone_minimum_context': {'form': STONE_FORM, 'source': STONE_SOURCE,
                                      'use': 'context, not a floor',
                                      'sentence': STONE_SENTENCE}}


# ================================================== force records by gauge (SPEC29 package 3)
# Published forces of thin passes, one record per pass, kept BESIDE the credibility gate
# (``band_diagnosis.FOIL_LOAD_RANGE_N_M``, 0.9 to 2.3 kN/mm), which stays as it is (SPEC29 O1).
# A record is a reference: it never changes a number, a mark, a gate or a status. Sources: TF
# Part 3.1 (thin-foil-4-to-8-micron.md), LG Parts 2.2, 2.3, 4.3, 5.3 (thin-foil-lowest-gauge.md),
# L2 G-RG-02 (literature-second-pass.md), and the two trade pages S3, S4 behind today's range
# (guide section 3, ``band_diagnosis.FOIL_SOURCES``). Read levels are copied as the notes give
# them, never upgraded. Every record is a set-up table, a patent claim or a trade figure except
# the three passes of L2-WAN97 (measured); none carries width, roll diameter and force together
# for a pass below 13 µm (L2 G-RG-02).
TONNE_FORCE_N = 9.80665e3        # 1 t (force) = 9.80665 kN, the conversion of the notes
RECORD_KINDS = ('single_sheet', 'doubled', 'four_sheets', 'route')
RECORD_KIND_WORDS = {'single_sheet': 'single-sheet passes', 'doubled': 'doubled passes',
                     'four_sheets': 'passes of four sheets',
                     'route': 'a route (load not given per pass)'}
# strip exit gauge classes [D, SPEC29: analyst choice]: lower end included, upper end excluded
GAUGE_CLASSES = (('below_10_um', None, 10e-6, 'below 10 µm'),
                 ('10_to_13_um', 10e-6, 13e-6, '10 to 13 µm'),
                 ('13_to_20_um', 13e-6, 20e-6, '13 to 20 µm'),
                 ('20_to_50_um', 20e-6, 50e-6, '20 to 50 µm'))
GAUGE_CLASSES_SOURCE = ('[D, SPEC29: analyst choice] classes of strip exit gauge (the strip in the '
                        'roll gap, twice the sheet for a doubled pass), lower end included; a '
                        'record whose exit gauge is printed as a range is classed by its '
                        'thinnest exit; above 50 µm no class')
MILL_CAPACITY_N_M = (3e6, 6e6)   # reference only [LG-HY VP, LG-VIG VP; derived]
MILL_CAPACITY_SOURCE = ('about 3 to 6 kN per mm of strip width, derived from builders\' force and '
                        'width ranges (500 to 700 t, or up to 8000 kN, on widths of 1450 to 2300 '
                        'mm, for strips of 1.2 to 1.7 m) [LG-HY VP, LG-VIG VP; derived, LG Part '
                        '2.1]; a reference, not a limit: an entered mill force limit stays the '
                        'limit')
LOAD_CELL_NOTE = ('printed forces are load-cell totals; with the rolls touching beside the strip '
                  'part of the load passes roll to roll (L-BITE-15): force per strip width is '
                  'an upper bound on the strip\'s share')
RECORDS_BASIS = ('reference only (SPEC29 package 3): the records sit beside the credibility '
                 'mark, whose 0.9 to 2.3 kN/mm range and gate are unchanged; no record changes '
                 'a number, a mark or a status')
WIDTH_BASES = {
    'printed': 'width printed in the source',
    'assumed_in_note': 'width not printed; the range assumed in the research note',
    'assumed_in_spec29': ('width not printed and not assumed in the research note; 1.0 to 1.6 m '
                          'assumed here as in LG Part 4.3, or the range the note assumes for '
                          'the same patent [D, SPEC29: analyst choice]'),
    'per_barrel': 'force printed per length of roll barrel, not per strip width',
    'not_attributed': 'a load per width printed for a route, not for one pass'}
INSIDE_RECORDS = 'INSIDE_PRINTED_RECORDS'
ABOVE_RECORDS = 'ABOVE_PRINTED_RECORDS'
BELOW_RECORDS = 'BELOW_PRINTED_RECORDS'
NO_RECORD = 'NO_RECORD_FOR_THIS_CLASS'
ABOVE_CAPACITY = 'ABOVE_MILL_CAPACITY_REFERENCE'
INSIDE_CAPACITY = 'INSIDE_MILL_CAPACITY_REFERENCE'
BELOW_CAPACITY = 'BELOW_MILL_CAPACITY_REFERENCE'
POSITION_WORDS = {INSIDE_RECORDS: 'inside the printed records',
                  ABOVE_RECORDS: 'above the printed records',
                  BELOW_RECORDS: 'below the printed records',
                  NO_RECORD: 'no printed record for this class'}
CAPACITY_WORDS = {ABOVE_CAPACITY: 'above what foil mills are built to apply',
                  INSIDE_CAPACITY: 'within what foil mills are built to apply, near its top',
                  BELOW_CAPACITY: 'below what foil mills are built to apply'}
KIND_OF_MODEL_BITE = 'single_sheet'
MODEL_BITE_KIND_NOTE = ('the roll gap of the tool is one sheet of the entered gauge (a doubled '
                        'pass is not modelled), so it is compared with single-sheet records')


def _t(lo, hi=None):
    """A printed force in tonnes (force) -> (low, high) in N."""
    return (lo * TONNE_FORCE_N, (lo if hi is None else hi) * TONNE_FORCE_N)


def _rec(rid, source, read_level, cited, kind, sheets, gauge_words, strip_entry_m, strip_exit_m,
         force_printed, force_n, width_m, width_basis, width_words, lacks, *, alloy, speed,
         tensions, roll_diameter_m=None, strip_exit_high_m=None, force_per_width_n_m=None,
         per_width_basis='per strip width', read_note=None, note=None):
    if force_per_width_n_m is None and force_n is not None and width_m is not None:
        force_per_width_n_m = (force_n[0] / width_m[1], force_n[1] / width_m[0])
    return {'id': rid, 'source': source, 'read_level': read_level, 'read_note': read_note,
            'cited_from': cited, 'kind': kind, 'sheets': sheets, 'gauge_words': gauge_words,
            'strip_entry_m': strip_entry_m, 'strip_exit_m': strip_exit_m,
            'strip_exit_high_m': strip_exit_high_m,
            'force_printed': force_printed,
            'force_n': None if force_n is None else list(force_n),
            'width_m': None if width_m is None else list(width_m),
            'width_basis': width_basis, 'width_words': width_words,
            'force_per_width_n_m': (None if force_per_width_n_m is None
                                    else list(force_per_width_n_m)),
            'force_per_width_basis': per_width_basis,
            'roll_diameter_m': roll_diameter_m, 'alloy': alloy, 'speed': speed,
            'tensions': tensions, 'lacks': list(lacks), 'note': note}


_W_LG = (1.0, 1.6)        # the width range LG Part 4.3 assumes where none is printed
FORCE_RECORDS = (
    _rec('TF-CN1207-last', 'TF-CN1207', 'EX', 'TF Part 3.1; LG Parts 2.2, 4.3, 5.3',
         'single_sheet', 1, '13.8 → 8 µm', 13.8e-6, 8e-6, '3000 to 4500 kN', (3000e3, 4500e3),
         (1.2, 1.6), 'assumed_in_note', 'not printed; 1.2 to 1.6 m assumed in TF Part 3.1',
         ('strip width', 'exit (rewind) tension', 'forward slip',
          'ranges, not one operating point'),
         alloy='two-side-bright battery foil (alloy printed in the patent, not in the note)',
         speed='600 to 850 m/min', tensions='unwind 45 to 85 N/mm²; rewind not printed',
         roll_diameter_m=0.240),
    _rec('TF-CN1207-before-last', 'TF-CN1207', 'EX', 'TF Part 3.1', 'single_sheet', 1,
         '30 → 13.8 µm', 30e-6, 13.8e-6, '2300 to 3500 kN', (2300e3, 3500e3), (1.2, 1.6),
         'assumed_in_spec29', 'not printed; 1.2 to 1.6 m, the range TF Part 3.1 assumes for '
         'the same patent\'s last pass [D, SPEC29: analyst choice]',
         ('strip width', 'exit (rewind) tension', 'roll diameter of this pass', 'forward slip',
          'ranges, not one operating point'),
         alloy='two-side-bright battery foil (alloy printed in the patent, not in the note)',
         speed='850 to 1150 m/min', tensions='unwind 30 to 85 N/mm²; rewind not printed'),
    _rec('LG-CN45B-single', 'LG-CN45B', 'EX', 'LG Parts 2.2, 4.3, 5.3', 'single_sheet', 1,
         '19 → 9 µm', 19e-6, 9e-6, '1800 ± 100 kN', (1700e3, 1900e3), _W_LG, 'assumed_in_note',
         'not printed; 1.0 to 1.6 m assumed in LG Part 4.3',
         ('strip width', 'roll diameter', 'speed', 'forward slip'),
         alloy='hard 1235', speed='not printed', tensions='50 to 70 / 35 to 45 N/mm²'),
    _rec('LG-CN45B-doubled', 'LG-CN45B', 'EX', 'LG Parts 2.3, 4.3, 5.3', 'doubled', 2,
         '2 × 9 → 2 × 4.5 µm', 18e-6, 9e-6, '1800 ± 100 kN', (1700e3, 1900e3), _W_LG,
         'assumed_in_note', 'not printed; 1.0 to 1.6 m assumed in LG Part 4.3',
         ('strip width', 'roll diameter', 'speed', 'forward slip'),
         alloy='hard 1235 after a temper anneal of 120 °C for 15 h at 9 µm',
         speed='not printed', tensions='35 to 40 / 30 to 40 N/mm²',
         note='the same printed force as the single-sheet pass 19 → 9 µm of the same route'),
    _rec('TF-CN1048', 'TF-CN1048', 'EX', 'TF Part 3.1; LG Part 4.3', 'doubled', 2,
         '(14 + 11.8) → (6 + 5) µm, unequal sheets', 25.8e-6, 11e-6, '250 to 350 t on 1240 mm',
         _t(250, 350), (1.24, 1.24), 'printed', '1240 mm, printed',
         ('roll diameter', 'forward slip', 'flow stress'),
         alloy='not stated in the note; annealed at 170 to 190 °C before the pass',
         speed='400 to 600 m/min',
         tensions='4.5 to 5.5 / 3.0 to 4.0 kgf/mm² (44 to 54 / 29 to 39 MPa)'),
    _rec('PK-S16', 'PK-S16', 'FT', 'TF Part 3.1; LG Part 4.3; P4 Part 1.3', 'doubled', 2,
         '2 × 14 → 2 × 6.5 µm', 28e-6, 13e-6, 'about 500 t (4903 kN)', (4903e3, 4903e3),
         (0.84, 1.48), 'printed', '840 to 1480 mm, the range of widths rolled (not per coil)',
         ('roll diameter', 'forward slip', 'flow stress', 'the width of the coil the force '
          'belongs to'),
         alloy='1145', speed='466 to 530 m/min', tensions='37 to 52 / 34 to 39 MPa',
         note='plant targets and logged ranges of a thesis; below 460 t "can result in creases"'),
    _rec('PQF-CN102', 'PQF-CN102', 'EX', 'TF Part 3.1; LG Part 4.3', 'doubled', 2,
         '2 × 13 → 2 × 5 µm', 26e-6, 10e-6, '2600 to 3000 kN', (2600e3, 3000e3), _W_LG,
         'assumed_in_note', 'not printed; 1.0 to 1.6 m assumed in LG Part 4.3',
         ('strip width', 'roll diameter', 'forward slip', 'flow stress'),
         alloy='not stated in the note', speed='550 to 750 m/min',
         tensions='50 to 55 / 40 N/mm²'),
    _rec('TF-CN1011', 'TF-CN1011', 'EX', 'TF Parts 3.1, 3.9', 'doubled', 2,
         '2 × 14.5 → 2 × 6 µm', 29e-6, 12e-6, '1400 kN', (1400e3, 1400e3), _W_LG,
         'assumed_in_spec29', 'not printed; 1.0 to 1.6 m assumed as in LG Part 4.3 [D, SPEC29: '
         'analyst choice]',
         ('strip width', 'roll diameter', 'forward slip'),
         alloy='not stated in the note', speed='580 m/min', tensions='back 30 / front 45 N/mm²'),
    _rec('TF-CN2016', 'TF-CN2016', 'EX', 'TF Parts 3.1, 3.9', 'doubled', 2,
         '2 × 14 to 2 × 15 → 2 × 6 to 2 × 6.5 µm', 30e-6, 12e-6, '2700 to 3100 kN',
         (2700e3, 3100e3), _W_LG, 'assumed_in_spec29', 'not printed; 1.0 to 1.6 m assumed as '
         'in LG Part 4.3 [D, SPEC29: analyst choice]',
         ('strip width', 'roll diameter', 'tensions', 'forward slip'),
         alloy='not stated in the note', strip_exit_high_m=13e-6,
         speed='350 to 650 m/min (printed "350 to 6500", read as 650 in the note)',
         tensions='not printed'),
    _rec('TF-EP136-second-doubled', 'TF-EP136', 'EX', 'TF Part 3.1', 'doubled', 2,
         '2 × 27 → 2 × 13 µm', 54e-6, 26e-6, '373 t on 1490 mm', _t(373), (1.49, 1.49),
         'printed', '1490 mm, printed', ('roll diameter', 'forward slip', 'flow stress'),
         alloy='8006', speed='686 m/min',
         tensions='7.23 / 4.83 kgf/mm² (70.9 / 47.4 MPa)'),
    _rec('TF-EP136-first-doubled', 'TF-EP136', 'EX', 'TF Part 3.1', 'doubled', 2,
         '2 × 55 → 2 × 27 µm', 110e-6, 54e-6, '363 t on 1520 mm', _t(363), (1.52, 1.52),
         'printed', '1520 mm, printed', ('roll diameter', 'forward slip', 'flow stress'),
         alloy='8006', speed='582 m/min',
         tensions='3.97 / 5.10 kgf/mm² (38.9 / 50.0 MPa)'),
    _rec('TF-CN1028', 'TF-CN1028', 'EX', 'TF Part 3.1; LG Parts 2.3, 4.3', 'four_sheets', 4,
         '4 × 10 to 12 → 4 × 4 to 4.8 µm', 48e-6, 16e-6, '250 to 350 t', _t(250, 350), _W_LG,
         'assumed_in_note', 'not printed; 1.0 to 1.6 m assumed in LG Part 4.3',
         ('strip width', 'roll diameter', 'forward slip'),
         alloy='not stated in the note', strip_exit_high_m=19.2e-6, speed='600 to 700 m/min',
         tensions='35 to 50 / 30 to 45 N/mm²',
         note='about 67 % reduction: above the 65 % limit of both foil models of the tool'),
    _rec('L2-EP152-a', 'L2-EP152', 'FT', 'L2 G-RG-02, G-RG-06', 'single_sheet', 1,
         '40 → 20 µm', 40e-6, 20e-6, '1100 kN total, 1000 N/mm of barrel (barrel 1100 mm)',
         (1100e3, 1100e3), None, 'per_barrel', 'strip width not printed; force per barrel '
         'length of 1100 mm', ('strip width', 'tensions', 'forward slip'),
         alloy='alloyed foil (as printed)', speed='320 m/min', tensions='not given',
         roll_diameter_m=0.165, force_per_width_n_m=(1.0e6, 1.0e6),
         per_width_basis=('per barrel length, not per strip width: a lower bound on the force '
                          'per strip width [derived]'),
         note='work rolls 165 mm diameter, backup rolls 380 mm; the only record with the roll '
              'diameter printed'),
    _rec('L2-EP152-b', 'L2-EP152', 'FT', 'L2 G-RG-02, G-RG-06', 'single_sheet', 1,
         '40 → 20 µm', 40e-6, 20e-6, '550 N/mm of barrel (barrel 1100 mm)', None, None,
         'per_barrel', 'strip width not printed; force per barrel length of 1100 mm',
         ('strip width', 'tensions', 'forward slip'),
         alloy='alloyed foil (as printed)', speed='450 m/min', tensions='not given',
         roll_diameter_m=0.165, force_per_width_n_m=(0.55e6, 0.55e6),
         per_width_basis=('per barrel length, not per strip width: a lower bound on the force '
                          'per strip width [derived]'),
         note='the same gauge after the backup rolls were changed; not a clean speed test'),
    _rec('L2-YIN03', 'L2-YIN03', 'FT', 'L2 G-RG-02, G-TH-03', 'single_sheet', 1, '85 → 45 µm',
         85e-6, 45e-6, '1280 to 1300 kN (the table header reads MN; kN inferred [derived])',
         (1280e3, 1300e3), (1.01, 1.01), 'printed', '1010 mm, printed',
         ('roll diameter', 'tensions', 'forward slip (the two printed speeds per coil contradict '
          'mass flow as labelled; not used)'),
         alloy='3A21 (3003 type)', speed='5.0 to 6.4 m/s', tensions='not given',
         read_note='text mirror of the journal PDF; one table damaged',
         note='six coils on a "1350" foil mill'),
    _rec('L2-WAN97-1', 'L2-WAN97', 'FT', 'L2 G-RG-02', 'single_sheet', 1, '0.40 → 0.24 mm',
         400e-6, 240e-6, '1533 kN', (1533e3, 1533e3), (0.84, 0.84), 'printed',
         '840 mm, printed', ('roll radius', 'friction'), alloy='1100', speed='not stated here',
         tensions='10.4 / 6.7 kN', read_note='text mirror of the journal PDF; one table header '
         'damaged', note='measured; the paper\'s set-up force model is not used (re-read first, '
         'SPEC29 N.R6)'),
    _rec('L2-WAN97-2', 'L2-WAN97', 'FT', 'L2 G-RG-02', 'single_sheet', 1, '0.24 → 0.15 mm',
         240e-6, 150e-6, '1564 kN', (1564e3, 1564e3), (0.84, 0.84), 'printed',
         '840 mm, printed', ('roll radius', 'friction'), alloy='1100', speed='not stated here',
         tensions='11.7 / 4.9 kN', read_note='text mirror of the journal PDF; one table header '
         'damaged', note='measured; the paper\'s set-up force model is not used (re-read first, '
         'SPEC29 N.R6)'),
    _rec('L2-WAN97-3', 'L2-WAN97', 'FT', 'L2 G-RG-02', 'single_sheet', 1, '0.16 → 0.11 mm',
         160e-6, 110e-6, '1105 kN', (1105e3, 1105e3), (0.84, 0.84), 'printed',
         '840 mm, printed', ('roll radius', 'friction'), alloy='1100', speed='not stated here',
         tensions='6.1 / 2.6 kN', read_note='text mirror of the journal PDF; one table header '
         'damaged', note='measured; the paper\'s set-up force model is not used (re-read first, '
         'SPEC29 N.R6)'),
    _rec('S3-S4', 'S3, S4', 'V', 'guide section 3; band_diagnosis.FOIL_SOURCES', 'route', None,
         'battery-foil routes of 260 or 280 µm down to doubled passes of 2 × 15 and 2 × 12 µm',
         None, None, 'about 0.9 to 2.3 kN per mm of width (conversion D)', None, None,
         'not_attributed', 'not given per pass', ('the pass each load belongs to', 'strip width',
                                                  'roll diameter', 'tensions per pass'),
         alloy='battery foil (1235D on S4)', speed='per route, not per load', tensions='29 to 49 / '
         '34 to 44 MPa [V S3]', force_per_width_n_m=(0.9e6, 2.3e6),
         per_width_basis='per width as converted (conversion D); not per pass',
         read_note='two trade pages', note='the range behind the credibility mark '
         '(band_diagnosis.FOIL_LOAD_RANGE_N_M), unchanged; in no gauge class (no gauge per load)'),
)


def gauge_class(strip_exit_m):
    """``(id, words)`` of the strip exit gauge class (``GAUGE_CLASSES``), or ``(None, words)``."""
    if strip_exit_m is None:
        return None, 'no strip exit gauge'
    for cid, lo, hi, words in GAUGE_CLASSES:
        if (lo is None or strip_exit_m >= lo - GAUGE_TOL_M) and strip_exit_m < hi - GAUGE_TOL_M:
            return cid, words
    return None, 'above 50 µm (no class)'


def _check_records():
    ids = [r['id'] for r in FORCE_RECORDS]
    if len(set(ids)) != len(ids):
        raise ValueError('FORCE_RECORDS: ids must be unique')
    for r in FORCE_RECORDS:
        if r['kind'] not in RECORD_KINDS or r['width_basis'] not in WIDTH_BASES:
            raise ValueError(f'FORCE_RECORDS {r["id"]}: kind or width basis')
        if not (r['source'] and r['read_level'] and r['lacks'] and r['force_printed']):
            raise ValueError(f'FORCE_RECORDS {r["id"]}: source, read level, force and lacks '
                             'are required')


_check_records()


def record_class(r):
    """The gauge class id of a record (by its thinnest strip exit; None for a route)."""
    return gauge_class(r['strip_exit_m'])[0]


def _per_strip_width(r):
    return r['width_basis'] not in ('per_barrel', 'not_attributed')


def _kn(x):
    return f'{x * 1e-6:.3g}'


def force_records_view(strip_exit_m, kind, force_per_width_n_m, *, force_limit_entered=False):
    """The records of the pass's strip exit gauge class and kind beside a force per strip width
    (N/m): ``position`` against their span (``INSIDE_PRINTED_RECORDS``,
    ``ABOVE_PRINTED_RECORDS``, ``BELOW_PRINTED_RECORDS``, ``NO_RECORD_FOR_THIS_CLASS``), the
    count, how many have a printed width, the load-cell line, and the mill-capacity reference
    (``ABOVE_MILL_CAPACITY_REFERENCE`` above 6 kN/mm) only when no mill force limit is entered.
    Reference only: nothing here changes a mark or a gate."""
    if force_per_width_n_m is None or not force_per_width_n_m > 0:
        raise ValueError('force_records_view needs a positive force per width (N/m)')
    if kind not in RECORD_KINDS:
        raise ValueError(f'kind must be one of {list(RECORD_KINDS)}')
    cid, cwords = gauge_class(strip_exit_m)
    in_class = [r for r in FORCE_RECORDS if cid is not None and record_class(r) == cid]
    mine = [r for r in in_class if r['kind'] == kind]
    others = {}
    for r in in_class:
        if r['kind'] != kind:
            others[r['kind']] = others.get(r['kind'], 0) + 1
    spanned = [r for r in mine if _per_strip_width(r) and r['force_per_width_n_m']]
    span = ([min(r['force_per_width_n_m'][0] for r in spanned),
             max(r['force_per_width_n_m'][1] for r in spanned)] if spanned else None)
    f = force_per_width_n_m
    if span is None:
        pos = NO_RECORD
    elif f > span[1]:
        pos = ABOVE_RECORDS
    elif f < span[0]:
        pos = BELOW_RECORDS
    else:
        pos = INSIDE_RECORDS
    printed = sum(r['width_basis'] == 'printed' for r in mine)
    lower = [r['id'] for r in mine if r['width_basis'] == 'per_barrel']
    what = f'{RECORD_KIND_WORDS[kind]} with a strip exit of {cwords}'
    if span is None:
        words = (f'{_kn(f)} kN/mm: no printed record of {what}'
                 + (f' ({len(mine)} per barrel length only)' if mine else ''))
    else:
        words = (f'{_kn(f)} kN/mm: {POSITION_WORDS[pos]} of {what} ({len(spanned)} record'
                 f'{"" if len(spanned) == 1 else "s"}, {printed} with a printed width; '
                 f'{_kn(span[0])} to {_kn(span[1])} kN/mm per strip width)')
    if others:
        words += ('; in the same class ' + ', '.join(
            f'{n} record{"" if n == 1 else "s"} of {RECORD_KIND_WORDS[k]}'
            for k, n in sorted(others.items())) + ', not compared')
    out = {'strip_exit_gauge_m': strip_exit_m, 'kind': kind,
           'gauge_class': cid, 'gauge_class_words': cwords,
           'force_per_width_n_m': f, 'position': pos,
           'records': [r['id'] for r in mine], 'count': len(mine),
           'with_printed_width': printed,
           'span_n_m': span, 'per_barrel_lower_bounds': lower,
           'other_kinds_in_class': others,
           'load_cell_note': LOAD_CELL_NOTE}
    if force_limit_entered:
        out['mill_capacity'] = None
        out['mill_capacity_note'] = ('a mill force limit is entered '
                                     '(mill_limits.max_separating_force_n): it is the limit, '
                                     'so the capacity reference is not shown')
    else:
        lo, hi = MILL_CAPACITY_N_M
        cap = ABOVE_CAPACITY if f > hi else BELOW_CAPACITY if f < lo else INSIDE_CAPACITY
        out['mill_capacity'] = {'range_n_m': list(MILL_CAPACITY_N_M), 'position': cap,
                                'source': MILL_CAPACITY_SOURCE}
        words += (f'; {CAPACITY_WORDS[cap]}, about {_kn(lo)} to {_kn(hi)} kN/mm (from builders\' '
                  'pages)')
    out['sentence'] = 'Against the published force records: ' + words + '.'
    out['basis'] = RECORDS_BASIS
    return out


def records_table():
    """The force records, the classes and the capacity reference as one JSON-safe dict."""
    return {'schema': SCHEMA, 'basis': RECORDS_BASIS,
            'classes': [{'id': c, 'low_m': lo, 'high_m': hi, 'words': w}
                        for c, lo, hi, w in GAUGE_CLASSES],
            'classes_source': GAUGE_CLASSES_SOURCE,
            'mill_capacity_n_m': list(MILL_CAPACITY_N_M),
            'mill_capacity_source': MILL_CAPACITY_SOURCE,
            'load_cell_note': LOAD_CELL_NOTE, 'width_bases': dict(WIDTH_BASES),
            'records': [dict(r, gauge_class=record_class(r)) for r in FORCE_RECORDS]}


# ============================== the roll gap of thin single-sheet passes (SPEC29 package 11)
# Below a strip exit of 12 µm the mattress foil model (the experimental mattress model) stops
# at the demo friction (TF Part 2.2; SPEC29 section 0.4): under the model rule 'auto' a pass
# whose strip exit is below THIN_FALLBACK_BELOW_M and that both the sheet model and the
# mattress model refuse is solved by the half-space foil model (the reduced half-space model),
# unvalidated (``band_diagnosis._BiteCache.get``, ``NOMINAL_MODEL_ORDER``). The guard of 8 µm
# on the strip (``ROLL_GAP_REACH_M``) is unchanged: nothing below it runs.
THIN_FALLBACK_BELOW_M = 12e-6     # [D, SPEC29: analyst choice: where the mattress foil model's solved range ends at the demo friction, TF Part 2.2]
FALLBACK_FLAG = 'THIN_PASS_SECOND_FOIL_MODEL_FALLBACK'
PAIR_SLIP_MARK = 'FORWARD_SLIP_LARGE_CONSTANT_FRICTION_NO_SLIP_ZONE_MODEL'
PAIR_SLIP_LIMIT = 0.4             # the slip at which the set-up check's speed row is not assessable
# flags written inside the thin-pass blocks (``foil_regime.thin_pass_friction_pair``, the set-up
# check's model-domain row), never into a result's top-level flag list (SPEC29 package 18)
THIN_PASS_FLAGS = {
    FALLBACK_FLAG: ('The roll gap of a pass with a strip exit below 12 µm comes from the '
                    'reduced half-space foil model, not validated: the mattress foil model '
                    'gave no result there.')}
FALLBACK_REASON = ('below a {:.3g} µm strip exit the reduced half-space foil model '
                   'is tried when the mattress foil model refuses (SPEC29 package 11): {}')
# the friction pairs of a thin pass by kind of temper [LG Part 4.3, run: bounds, bounds2]: the
# friction values at which the tool's foil models meet the printed forces of published thin
# passes (fits with assumed width, radius and flow stress); a second evaluation point, never
# the case's friction (SPEC29 O3)
HARD_TEMPERS = ('H18', 'H19')
THIN_FRICTION_PAIRS = {'hard': (0.015, 0.02), 'other': (0.02, 0.03)}
TEMPER_CLASS_WORDS = {'hard': 'hard temper (H18, H19)', 'other': 'other tempers'}
FRICTION_PAIR_SOURCE = ('LG Part 4.3 [run: bounds, bounds2]: the tool\'s models fitted to '
                        'printed set-ups of thin passes; model fit, not measured')
FRICTION_PAIR_SENTENCE = ('Friction values at which the tool\'s model meets the printed forces '
                          'of published thin passes (fits with assumed width and radius); not '
                          'measured, not the friction of your mill. They are shown beside the '
                          'case\'s own friction and used for no row, mark or status.')
FRICTION_PAIR_BASIS = ('reference only (SPEC29 package 11): nominal solves at the pair and at '
                       'the case\'s friction, with the case\'s model rule; the case\'s friction '
                       'stays the case\'s; the replay phase (issue 21) is to confirm or replace '
                       'the pair from a logged thin pass')
NO_RESULT_AT_FRICTION = 'the half-space foil model gives no result at this friction'
PAIR_ROLES = ('pair_low', 'pair_high', 'case')
PAIR_ROLE_WORDS = {'pair_low': 'lower friction of the pair', 'pair_high': 'higher friction of '
                   'the pair', 'case': 'the case\'s own friction'}
MODEL_WORDS = {'experimental_mattress': 'the experimental mattress foil model',
               'reduced_half_space': 'the reduced half-space foil model',
               'hitchcock': 'the sheet-gauge model'}


FALLBACK_NOT_USED_REASON = ('the roll gap of this pass is the half-space foil model\'s and is '
                            'not credible: shown, not used')


def fallback_not_used(option, model, strip_exit_m, flags, force_per_width_n_m):
    """True for a roll gap that came from the thin-pass fallback (the model rule 'auto' took the
    half-space foil model below a 12 µm strip exit because the mattress model refused, or
    'auto_half_space' took it where the sheet model stops: SPEC29 A12) AND is marked not credible
    (``band_diagnosis.bite_credibility``). Such a roll gap is shown with its marks and not used by the mill-limit check, the thermal check against the coil limit, the set-up
    check's rows of that pass and the recipe search (SPEC29 package 11, ruling B): before the
    package such a pass had no roll gap at all."""
    if option not in ('auto', 'auto_half_space') or model != 'reduced_half_space' \
            or force_per_width_n_m is None or not thin_fallback_applies(strip_exit_m):
        return False
    from .band_diagnosis import CREDIBILITY_OUTSIDE, bite_credibility
    return bite_credibility(flags, force_per_width_n_m)[0] == CREDIBILITY_OUTSIDE


def thin_fallback_applies(strip_exit_m):
    """True when a strip exit is below ``THIN_FALLBACK_BELOW_M`` (and at or above the reach)."""
    return (strip_exit_m is not None and ROLL_GAP_REACH_M - GAUGE_TOL_M <= strip_exit_m
            < THIN_FALLBACK_BELOW_M - GAUGE_TOL_M)


def temper_class(temper):
    """'hard' for H18 and H19 (any suffix after the digits is read as that temper), else
    'other'."""
    t = str(temper or '').strip().upper()
    return 'hard' if any(t == h or t.startswith(h) for h in HARD_TEMPERS) else 'other'


def friction_pair(temper):
    """``(class, (low, high))`` of a thin pass's temper (``THIN_FRICTION_PAIRS``)."""
    c = temper_class(temper)
    return c, THIN_FRICTION_PAIRS[c]


NOT_CREDIBLE = 'FORCE_OUTSIDE_REPORTED_RANGE'   # band_diagnosis.CREDIBILITY_OUTSIDE
NEAR_RECORDS_FACTOR = 1.25      # [D, SPEC29: analyst choice] "near" the printed records: within 25 % of the span's nearer end
FRICTION_FIRST = 'The friction entered is the first thing to check.'


def _pair_row(role, mu, solve, width_m, strip_exit_m, force_limit_entered, credibility=None,
              option='auto'):
    row = {'role': role, 'role_words': PAIR_ROLE_WORDS[role], 'friction_coefficient': mu}
    try:
        st = solve(mu)
    except ValueError as exc:
        why = str(exc)
        words = (NO_RESULT_AT_FRICTION if 'reduced half-space' in why or 'half-space' in why
                 else 'no roll-gap model gives a result at this friction')
        row.update(model=None, force_per_width_n_m=None, forward_slip_fraction=None,
                   bite_source=bite_source(None, why), refused=why, marks=[],
                   sentence=f'At friction {mu:g} ({PAIR_ROLE_WORDS[role]}): {words}.')
        return row
    fpw = st['force_n'] / width_m
    model = st['model']
    marks = []
    if model == 'reduced_half_space' and option == 'auto':
        marks.append(FALLBACK_FLAG)
    slip = st['forward_slip_fraction']
    if slip is not None and slip >= PAIR_SLIP_LIMIT:
        marks.append(PAIR_SLIP_MARK)
    rec = force_records_view(strip_exit_m, KIND_OF_MODEL_BITE, fpw,
                             force_limit_entered=force_limit_entered)
    mark = None
    if credibility is not None:
        mark, _ = credibility(st.get('flags'), fpw)
    row['bite_credibility'] = mark
    row.update(model=model, model_words=MODEL_WORDS.get(model, model),
               force_per_width_n_m=fpw, forward_slip_fraction=slip,
               bite_source=bite_source(model), refused=None, marks=marks,
               force_records=rec,
               sentence=(f'At friction {mu:g} ({PAIR_ROLE_WORDS[role]}): {_kn(fpw)} kN/mm, '
                         f'forward slip {slip:.2f}, from {MODEL_WORDS.get(model, model)}'
                         + ('; experimental, not validated below 12 µm' if model ==
                            'reduced_half_space' else '; experimental, not validated')
                         + ('; forward slip 0.4 or more: the constant-friction model has no '
                            'no-slip zone and the slip is not credible'
                            if PAIR_SLIP_MARK in marks else '')
                         + ('; force outside the 0.9 to 2.3 kN/mm reported for battery-foil '
                            'passes: not credible, not used' if mark == NOT_CREDIBLE else '')
                         + '.'))
    return row


def _near_records(row):
    """'inside' or 'near' when a credible row's force lies inside the printed records of its
    class or within ``NEAR_RECORDS_FACTOR`` of the span's nearer end, else None."""
    if row.get('force_per_width_n_m') is None or row.get('bite_credibility') == NOT_CREDIBLE:
        return None
    rec = row.get('force_records') or {}
    span, f = rec.get('span_n_m'), row['force_per_width_n_m']
    if rec.get('position') == INSIDE_RECORDS:
        return 'inside'
    if span and span[0] / NEAR_RECORDS_FACTOR <= f <= span[1] * NEAR_RECORDS_FACTOR:
        return 'near'
    return None


def pair_conclusion(rows, option='auto'):
    """The plain conclusion of a friction pair (SPEC29 package 11, coordinator's item 4): when
    the case's own friction gives a fallback or a not-credible force while a friction of the
    temper's pair gives a force inside or near the published records, say so and point to the
    friction entered; else None. No status, no score."""
    case = next((r for r in rows if r['role'] == 'case'), None)
    if case is None:
        return None
    half = case.get('model') == 'reduced_half_space'
    fallback = half and option == 'auto'
    bad = fallback or case.get('bite_credibility') == NOT_CREDIBLE or case.get('model') is None
    if not bad:
        return None
    good = [(r, _near_records(r)) for r in rows if r['role'] != 'case']
    good = [(r, w) for r, w in good if w]
    if not good:
        return None
    mu = case['friction_coefficient']
    if case.get('model') is None:
        head = f'At the friction entered ({mu:g}) no roll-gap model gives a result at this gauge'
    elif fallback:
        head = (f'At the friction entered ({mu:g}) the mattress foil model gives no roll gap at '
                'this gauge and the half-space model\'s force '
                f'({_kn(case["force_per_width_n_m"])} kN/mm) is '
                + ('not credible' if case.get('bite_credibility') == NOT_CREDIBLE
                   else 'unvalidated'))
    else:
        head = (f'At the friction entered ({mu:g}) the '
                + ('half-space' if half else 'mattress') + ' foil model\'s force '
                f'({_kn(case["force_per_width_n_m"])} kN/mm) is not credible')
    mus = sorted(r['friction_coefficient'] for r, _ in good)
    fs = sorted(r['force_per_width_n_m'] for r, _ in good)
    where = 'inside' if all(w == 'inside' for _, w in good) else 'inside or near'
    mu_w = f'{mus[0]:g}' if len(mus) == 1 else f'{mus[0]:g} to {mus[-1]:g}'
    f_w = _kn(fs[0]) if len(fs) == 1 else f'{_kn(fs[0])} to {_kn(fs[-1])}'
    return (f'{head}; at {mu_w}, the friction values fitted to published set-ups for this '
            f'temper, the force is {f_w} kN/mm, {where} the published records. '
            + FRICTION_FIRST)


def friction_pair_block(label, src, temper, solve, *, width_m, force_limit_entered=False,
                        gauge_floor=None, credibility=None, option='auto'):
    """The thin pass ``label`` at the friction pair of its temper and at the case's own friction
    (``src['friction_coefficient']``), side by side: per friction the model, force per strip
    width, forward slip, marks and the force records view (``force_records_view``). ``solve``
    takes a friction and returns a nominal state (``band_diagnosis.NominalPassStates.state``
    keys ``force_n``, ``forward_slip_fraction``, ``model``) or raises ``ValueError``. A refusal
    is a row with its reason, never retried with another friction. Reference only: never read
    by a row, a mark or a status. None when the strip exit is not below 12 µm."""
    h1 = src['exit_thickness_m']
    if not thin_fallback_applies(h1):
        return None
    cls, (lo, hi) = friction_pair(temper)
    rows = [_pair_row(r, mu, solve, width_m, h1, force_limit_entered, credibility,
                      option)
            for r, mu in zip(PAIR_ROLES, (lo, hi, src['friction_coefficient']))]
    conclusion = pair_conclusion(rows, option)
    flags = sorted({m for r in rows for m in r['marks'] if m == FALLBACK_FLAG})
    out = {'label': label, 'strip_exit_gauge_m': h1,
           'entry_thickness_m': src['entry_thickness_m'],
           'temper': temper, 'temper_class': cls, 'temper_class_words': TEMPER_CLASS_WORDS[cls],
           'pair': [lo, hi], 'pair_source': FRICTION_PAIR_SOURCE,
           'case_friction_coefficient': src['friction_coefficient'],
           'rows': rows, 'flags': flags,
           'flag_sentences': {f: THIN_PASS_FLAGS[f] for f in flags},
           'conclusion': conclusion,
           'sentence': ((conclusion + ' ' if conclusion else '')
                        + f'{label}, strip exit {h1 * 1e6:.3g} µm (no published measured pass '
                        'below 13 µm checks a roll-gap model): '
                        + ' '.join(r['sentence'] for r in rows) + ' ' + FRICTION_PAIR_SENTENCE),
           'basis': FRICTION_PAIR_BASIS}
    if gauge_floor is not None:
        out['gauge_floor'] = gauge_floor
    return out


# ============================ the doubled pass as one strip of twice the gauge (SPEC29 package 12)
# A doubled pack (two sheets in one roll gap, one matt side each) solved as ONE strip of twice
# the gauge: entry and exit gauge twice the sheet's, tensions as stresses unchanged, width and
# flow stress as entered, by the case's model rule (with the thin fallback of package 11). An
# estimate everywhere it appears (H5): never the headline of a set-up check, never counted among
# the limits within or outside, never read by a hypothesis.
ESTIMATE_FLAG = 'ESTIMATE_ONE_STRIP_OF_TWICE_THE_GAUGE'
ESTIMATE = 'ESTIMATE'
ESTIMATE_STATUSES = ('ESTIMATE', 'REFUSED_BELOW_FLOOR', 'NOT_MODELLED_MORE_THAN_TWO_SHEETS',
                     'NO_ROLL_GAP')
ESTIMATE_SENTENCE = ('The two sheets are treated as one strip of twice the gauge: an estimate. '
                     'One published route prints the same force for a single pass 19 → 9 µm '
                     'and the doubled pass 2 × 9 → 2 × 4.5 µm [LG-CN45B EX]; the tool\'s models '
                     'give the two within 12 to 22 % at friction 0.015 to 0.02. No source tests '
                     'it.')
LEAVES_OUT = ('sheet-to-sheet interface (its oil film and its friction, not modelled)',
              'how the matt sides form (not modelled)',
              'sheets of unequal gauge, width or flatness (the two sheets are taken as equal)')
LEAVES_OUT_SENTENCE = ('It leaves out the sheet-to-sheet interface (its oil film and friction), '
                       'how the matt sides form, and sheets of unequal gauge, width or flatness.')
HEATING_BASIS = ('[derived in SPEC29] the pack\'s strip temperature equals that of one strip of '
                 'twice the gauge (twice the heat, twice the mass); each sheet carries half the '
                 'strip\'s heat; the matt interface is not modelled')
MORE_THAN_TWO_SENTENCE = ('More than two sheets in one roll gap is not modelled: no published '
                          'force model, no interface friction, no data; it is the published '
                          'route to 4.0 µm (LG Part 5.1).')
CAPACITOR_SENTENCE = ('4.5 to 6 µm per sheet: capacitor-foil gauge; pinholes by agreement, '
                      'thousands per m² published [TF-GB3198 EX; LG Part 5.1].')
CAPACITOR_BAND_M = (4.5e-6, 6e-6)
ONE_STRIP_BASIS = ('SPEC29 package 12: one nominal roll-gap solve of the pack as one strip of '
                   'twice the gauge with the case\'s model rule; an estimate, information only '
                   '(no hypothesis, no headline, no count reads it)')
ONE_STRIP_FLAGS = {
    ESTIMATE_FLAG: ('A doubled pass is estimated as one strip of twice the gauge: an estimate, '
                    'shown beside the "not modelled" statement and read by nothing else.')}


def doubled_floor(gauge_per_sheet_m, kind_from, label, sheets=2):
    """The floor record of a doubled pass per sheet (``record`` with the kind 'doubled'), with
    the capacitor-foil sentence from 4.5 to 6 µm per sheet; more than two sheets reads not
    modelled."""
    rec = record(gauge_per_sheet_m, 'doubled', kind_from, label)
    rec['sheets'] = sheets
    lo, hi = CAPACITOR_BAND_M
    if rec['level'] == 'build' and lo - GAUGE_TOL_M <= gauge_per_sheet_m < hi - GAUGE_TOL_M:
        rec['sentence'] += ' ' + CAPACITOR_SENTENCE
    if sheets != 2:
        rec['sentence'] += ' ' + MORE_THAN_TWO_SENTENCE
    return rec


def one_strip(case, src, kind, *, nominal=None, label='doubled pass', kind_from='entered',
              sheets=2):
    """The doubled pass ``src`` (gauges PER SHEET) as one strip of twice the gauge (SPEC29
    package 12). ``case``: a validated case (width, roll radius, tribology, model rule);
    ``nominal``: a ``band_diagnosis.NominalPassStates`` of it (made when None). Returns force,
    force per strip width, torque, roll power, forward slip, the model, the pass heating (the
    pack's strip temperature; each sheet half the heat), the force records of doubled passes
    in the strip's class, the floor record per sheet, the flag and the sentences. Below the
    refuse floor nothing is solved (H4); more than two sheets is not modelled. Never raises for
    a pass the models refuse: the status says so."""
    from . import band_process as bproc
    from . import mill_limits as ml
    if kind != 'doubled':
        raise ValueError('one_strip is for a doubled pass (kind "doubled")')
    h0, h1 = src['entry_thickness_m'], src['exit_thickness_m']
    floor = doubled_floor(h1, kind_from, label, sheets)
    out = {'label': label, 'sheets': sheets, 'status': ESTIMATE, 'flag': ESTIMATE_FLAG,
           'gauge_per_sheet_entry_m': h0, 'gauge_per_sheet_exit_m': h1,
           'strip_entry_thickness_m': 2 * h0, 'strip_exit_thickness_m': 2 * h1,
           'floor': floor, 'leaves_out': list(LEAVES_OUT),
           'sentence': ESTIMATE_SENTENCE + ' ' + LEAVES_OUT_SENTENCE,
           'basis': ONE_STRIP_BASIS}
    if sheets != 2:
        out.update(status='NOT_MODELLED_MORE_THAN_TWO_SHEETS',
                   sentence=MORE_THAN_TWO_SENTENCE)
        return out
    if floor['level'] == 'refuse':
        out.update(status='REFUSED_BELOW_FLOOR', sentence=floor['sentence'])
        return out
    strip = dict(src, entry_thickness_m=2 * h0, exit_thickness_m=2 * h1)
    if nominal is None:
        from .band_diagnosis import NominalPassStates
        nominal = NominalPassStates(case)
    try:
        st = nominal.state(strip)
    except ValueError as exc:
        out.update(status='NO_ROLL_GAP', refused=str(exc),
                   bite_source=bite_source(None, str(exc)),
                   sentence=(f'No roll-gap model gives a result for the pack as one strip of '
                             f'{2 * h0 * 1e6:.3g} → {2 * h1 * 1e6:.3g} µm: {exc}. '
                             + ESTIMATE_SENTENCE))
        return out
    width = case['pass']['width_m']
    q, qflags = ml.pass_quantities(case, strip, st, 1.0)
    fpw = st['force_n'] / width
    try:
        heat = bproc.nominal_heating(case, strip, st)
        heating = {'pack_exit_temperature_k': heat['exit_temperature_k'],
                   'pack_temperature_rise_k': heat['strip_temperature_rise_k'],
                   'entry_temperature_k': heat['entry_temperature_k'],
                   'strip_heat_fraction': heat['strip_heat_fraction'],
                   'heat_per_sheet_share': 0.5,
                   'bite_heat_per_width_w_m': heat['bite_heat_per_width_w_m'],
                   'basis': HEATING_BASIS}
    except (ValueError, KeyError, TypeError) as exc:
        heating = {'status': 'NOT_ASSESSABLE', 'reason': str(exc), 'basis': HEATING_BASIS}
    marks = [ESTIMATE_FLAG]
    if st['model'] == 'reduced_half_space' and \
            case['model_options']['bite_model'] == 'auto':
        marks.append(FALLBACK_FLAG)
    if st['forward_slip_fraction'] is not None and \
            st['forward_slip_fraction'] >= PAIR_SLIP_LIMIT:
        marks.append(PAIR_SLIP_MARK)
    rec = force_records_view(2 * h1, 'doubled', fpw)
    from .band_diagnosis import bite_credibility
    mark, _ = bite_credibility(st.get('flags'), fpw)
    # ruling B (SPEC29 package 11): a not-credible thin fallback is shown, not used
    not_used = fallback_not_used(case['model_options']['bite_model'], st['model'], 2 * h1,
                                 st.get('flags'), fpw)
    out.update(bite_credibility=mark, not_used=not_used,
               not_used_reason=FALLBACK_NOT_USED_REASON if not_used else None)
    out.update(model=st['model'], model_words=MODEL_WORDS.get(st['model'], st['model']),
               bite_source=bite_source(st['model']),
               force_n=st['force_n'], force_per_width_n_m=fpw,
               torque_per_work_roll_nm=q['torque_per_work_roll_nm'],
               roll_mechanical_power_w=q['roll_mechanical_power_w'],
               roll_surface_speed_m_s=q['roll_surface_speed_m_s'],
               forward_slip_fraction=st['forward_slip_fraction'],
               friction_coefficient=src['friction_coefficient'],
               pass_heating=heating, force_records=rec, marks=marks,
               quantity_flags=qflags,
               sentence=(f'The doubled pass 2 × {h0 * 1e6:.3g} → 2 × {h1 * 1e6:.3g} µm '
                         f'as one strip of {2 * h0 * 1e6:.3g} → {2 * h1 * 1e6:.3g} µm: '
                         f'{_kn(fpw)} kN/mm, forward slip {st["forward_slip_fraction"]:.2f}, '
                         f'from {MODEL_WORDS.get(st["model"], st["model"])}, not validated'
                         + ('; outside the 0.9 to 2.3 kN/mm reported for battery-foil passes: '
                            'not credible' + (', not used' if not_used else '')
                            if mark == NOT_CREDIBLE else '') + '. '
                         + ESTIMATE_SENTENCE + ' ' + LEAVES_OUT_SENTENCE + ' '
                         + rec['sentence']))
    return out


# ================================== single sheet from 8 down to 6 µm (SPEC29 package 13, A1)
# Research step N.R3 (literature-reread-steps.md section 3) found no published basis for a
# single-sheet roll gap between 8 and 6 µm: no model check and no measured aluminium pass below
# 13 µm in the four papers read. The roll-gap reach therefore stays at 8 µm for every model
# (ROLL_GAP_REACH_M); a single sheet of 6 to below 8 µm stays "covered with a mark, not solved"
# (FLOORS). What is added is Stone's minimum gauge in its printed form, as a CONTEXT value beside
# the floors: never a floor, a limit, a mark or a status.
NO_BASIS_BELOW_8_UM = ('No published model check and no measured aluminium pass below 13 µm '
                       'was found for a single-sheet roll gap between 8 and 6 µm (SPEC29 N.R3, '
                       'four papers read, one as an abstract only): the single sheet of 6 to '
                       'below 8 µm stays covered with a mark, not solved.')
STONE_CONSTANT = 1.5441          # the minimum of (e^m - 1)/m^2 at m = 1.5936 [R3-PLOS14 FT; computed]
STONE_FORM = ('h_min = 1.5441 C0 f R K, C0 = 16 (1 - nu^2) / (pi E) of the steel roll (the roll '
              'term only), K = 1.15 x flow stress, f friction, R work-roll radius: Stone\'s '
              'formula with Hitchcock\'s constant, h_min = 3.58 f D K / E [R3-PLOS14 FT, eq. 1; '
              'the constant 1.5441 verified as the minimum of (e^m - 1)/m^2, SPEC29 N.R3]')
STONE_SOURCE = 'R3-PLOS14 FT (Tang et al. 2014, PLoS ONE 9(9) e106637), eq. (1); SPEC29 N.R3'
STONE_SENTENCE = ('Stone\'s minimum gauge in its printed form is context, not a floor: on the '
                  'battery-foil demo\'s inputs it gives 20 to 29 µm (the coded and the printed '
                  'form at friction 0.03), above the gauges routes already make, the known gap '
                  'between the formula and foil practice. The floors are the tool\'s scope; '
                  'this number moves none of them.')


def stone_printed_minimum_m(friction, work_roll_radius_m, mean_flow_stress_pa, *,
                            roll_youngs_modulus_pa, roll_poisson_ratio):
    """Stone's minimum gauge in its printed form (``STONE_FORM``, no tension term): context only."""
    c0 = 16 * (1 - roll_poisson_ratio ** 2) / (math.pi * roll_youngs_modulus_pa)
    return STONE_CONSTANT * c0 * friction * work_roll_radius_m * 1.15 * mean_flow_stress_pa


def stone_context(src, work_roll_radius_m, *, roll_youngs_modulus_pa, roll_poisson_ratio):
    """The context record of one pass: Stone's printed minimum gauge at the pass's friction,
    roll and flow stress, the same less the mean tension, the form, source and sentence, and
    the pass's exit gauge beside it. Reference only (SPEC29 A1, package 13)."""
    y, mu = src['mean_flow_stress_pa'], src['friction_coefficient']
    v = stone_printed_minimum_m(mu, work_roll_radius_m, y,
                                roll_youngs_modulus_pa=roll_youngs_modulus_pa,
                                roll_poisson_ratio=roll_poisson_ratio)
    tm = 0.5 * (src['entry_tension_pa'] + src['exit_tension_pa'])
    less = v * (1.15 * y - tm) / (1.15 * y) if y > 0 else None
    h1 = src['exit_thickness_m']
    return {'printed_minimum_m': v, 'printed_minimum_less_mean_tension_m': less,
            'exit_thickness_m': h1, 'exit_below_printed_minimum': h1 < v,
            'friction_coefficient': mu, 'work_roll_radius_m': work_roll_radius_m,
            'form': STONE_FORM, 'source': STONE_SOURCE, 'use': 'context, not a floor',
            'sentence': (f'Stone\'s minimum gauge as printed: {v * 1e6:.3g} µm at friction '
                         f'{mu:g} ({less * 1e6:.3g} µm less the mean tension); the pass exits '
                         f'at {h1 * 1e6:.3g} µm. ' + STONE_SENTENCE)}


# ============================================= rule rows of the doubled pass (SPEC29 package 14)
# Published practice of the doubled pass, as RULE rows inside ``setup_check.doubled_pass``: each
# row marks and never blocks (SPEC29 O20), names its source and read level, and reads "needs this
# input" where its value is not entered; no rule has a default (H7). Sources: TF Part 3.1 (the
# doubled-pass records of thin-foil-4-to-8-micron.md and "what these records have in common"),
# LG Parts 3.2, 5.1 (thin-foil-lowest-gauge.md). The numbers are those of the research notes,
# read levels never upgraded; nothing here changes a roll gap, a mark, a status or a count.
RULE_KIND = 'RULE'
RULE_INSIDE = 'RULE_INSIDE_PUBLISHED_PRACTICE'
RULE_OUTSIDE = 'RULE_OUTSIDE_PUBLISHED_PRACTICE'
RULE_NEEDS_INPUT = 'RULE_NEEDS_INPUT'
RULE_NOT_APPLICABLE = 'RULE_NOT_APPLICABLE'
RULE_NO_LIMIT = 'RULE_SHOWN_NO_PUBLISHED_LIMIT'
RULE_REFUSED = 'RULE_REFUSED_NOT_MODELLED'
RULE_REFERENCE = 'RULE_REFERENCE_ONLY'
RULE_STATUSES = (RULE_INSIDE, RULE_OUTSIDE, RULE_NEEDS_INPUT, RULE_NOT_APPLICABLE, RULE_NO_LIMIT,
                 RULE_REFUSED, RULE_REFERENCE)
RULE_STATUS_WORDS = {
    RULE_INSIDE: 'inside published practice',
    RULE_OUTSIDE: 'outside published practice (a mark, not a block)',
    RULE_NEEDS_INPUT: 'needs this input',
    RULE_NOT_APPLICABLE: 'the published practice is for another case',
    RULE_NO_LIMIT: 'shown; no published limit',
    RULE_REFUSED: 'refused: not modelled',
    RULE_REFERENCE: 'a published reference, not compared'}
RULE_FLAG = 'DOUBLED_PASS_OUTSIDE_PUBLISHED_PRACTICE'
DOUBLED_RULE_FLAGS = {
    RULE_FLAG: ('A rule of published doubled-pass practice (reduction, speed, roll roughness, '
                'partner sheet, width) marks the doubled pass as outside that practice: a mark, '
                'not a block.')}
DOUBLED_RULES_BASIS = ('SPEC29 package 14: published practice of the doubled pass as rule rows; '
                       'each marks and never blocks (O20); no rule has a default (H7); the rows '
                       'are not counted and are not the headline of the set-up check')
RECORDS_TF31 = ('the published doubled-pass records of TF Part 3.1 (patents TF-CN1011, TF-CN1048, '
                'TF-CN2016, TF-CN2022, TF-CN1028, PQF-CN102, LG-CN45B EX; a thesis PK-S16 FT)')
HARD_PACK_REDUCTION_MAX = 0.5          # at most 50 % for a hard doubled pass [LG-CN45B EX]
PUBLISHED_DOUBLED_REDUCTION = (0.50, 0.62)   # the doubled-pass records [TF Part 3.1, EX and FT]
PUBLISHED_DOUBLED_SPEED_M_MIN = (350.0, 750.0)   # the doubled-pass records [TF Part 3.1]
FINISHING_ROLL_RA_M = (0.03e-6, 0.06e-6)      # finishing work roll, 6.5 µm and thinner [TF Part 3.1]
FINISHING_RA_GAUGE_M = 6.5e-6          # the gauge per sheet up to which TF Part 3.1 states that window
PARTNER_SHEET_MAX_M = 6.5e-6           # partner of a 4.5 µm sheet at most 6.5 µm [TF-CN2022 EX, LG Part 3.2]
PARTNER_RULE_UP_TO_M = 4.6e-6          # [D, SPEC29: analyst choice] the rule applies to a thinner sheet up to 4.6 µm, the top of the patent's printed 4.45 to 4.6 µm
WIDTH_STANDARD_MAX_M = 1.05            # GB/T 22642 at 4.5 µm [LG-GB22642 EX]
WIDTH_VENDOR_MAX_M = 1.35              # vendor pages at 4.5 µm: up to 1000 to 1350 mm [LG-CHAL VP]
WIDTH_RULE_BELOW_M = 5.0e-6            # [D, SPEC29: analyst choice] the 4.5 µm widths apply below 5 µm per sheet; at 5 µm a 1695 mm width is published [LG-NEWS26 VP]
MATT_RA_REFERENCE_M = (0.45e-6, 0.62e-6)   # measured matt side at 10 to 18 µm per sheet [TF-EP136 EX]
RA_WORDS = 'roughness Ra (the arithmetic mean height of the surface profile)'
DOUBLED_INPUT_KEYS = ('provenance', 'partner_sheet_entry_thickness_m',
                      'partner_sheet_exit_thickness_m', 'sheets', 'finishing_roll_ra_m')
MAX_SHEETS = 6


def validate_doubled_inputs(section):
    """``setup_check.doubled_inputs`` (SPEC29 package 14; kept in the validated case only when
    entered): the inputs of the doubled-pass rules. ``provenance`` (text, required); the other
    sheet's entry and exit gauges (m; the route's gauges are the first sheet's); ``sheets``
    (whole number 2 to 6: more than two is refused as not modelled); the finishing work roll's
    roughness Ra (m). Each optional; none has a default."""
    if not isinstance(section, dict):
        raise ValueError('setup_check.doubled_inputs must be an object or null')
    extra = sorted(set(section) - set(DOUBLED_INPUT_KEYS))
    if extra:
        raise ValueError(f'setup_check.doubled_inputs has unknown keys {extra}; allowed: '
                         f'{list(DOUBLED_INPUT_KEYS)}')
    p = section.get('provenance')
    if not isinstance(p, str) or not p.strip():
        raise ValueError('setup_check.doubled_inputs.provenance must be a non-empty text')
    out = {'provenance': p}

    def num(key, hi):
        v = section.get(key)
        if v is None:
            return None
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) \
                or not 0 < v < hi:
            raise ValueError(f'setup_check.doubled_inputs.{key} must be null or a number above '
                             f'0 and below {hi:g}')
        return float(v)
    out['partner_sheet_entry_thickness_m'] = num('partner_sheet_entry_thickness_m', 1e-3)
    out['partner_sheet_exit_thickness_m'] = num('partner_sheet_exit_thickness_m', 1e-3)
    pe, px = out['partner_sheet_entry_thickness_m'], out['partner_sheet_exit_thickness_m']
    if pe is not None and px is not None and not px < pe:
        raise ValueError('setup_check.doubled_inputs.partner_sheet_exit_thickness_m must be '
                         'below partner_sheet_entry_thickness_m')
    out['finishing_roll_ra_m'] = num('finishing_roll_ra_m', 5e-6)
    s = section.get('sheets')
    if s is not None and (isinstance(s, bool) or not isinstance(s, int)
                          or not 2 <= s <= MAX_SHEETS):
        raise ValueError(f'setup_check.doubled_inputs.sheets must be null or a whole number '
                         f'from 2 to {MAX_SHEETS}')
    out['sheets'] = s
    return out


def _um(x):
    return f'{x * 1e6:.3g} µm'


def _rule(rule, name, status, sentence, *, value=None, unit=None, published=None, source,
          inp=None):
    return {'rule': rule, 'kind': RULE_KIND, 'blocks': False, 'name': name, 'value': value,
            'unit': unit, 'published': published, 'source': source, 'input': inp,
            'status': status, 'status_words': RULE_STATUS_WORDS[status],
            'sentence': sentence}


def _window(v, lo, hi, tol=1e-12):
    return RULE_INSIDE if lo - tol <= v <= hi + tol else RULE_OUTSIDE


def doubled_rule_rows(src, temper, inputs=None):
    """The rule rows of a doubled pass (``src``: the pass with gauges PER SHEET, its width and
    exit speed; ``temper``: ``material.temper``; ``inputs``: the validated
    ``setup_check.doubled_inputs`` or None). Each row: rule id, ``kind`` 'RULE', ``blocks``
    False, the value with its unit, the published window, the source with its read level, the
    input key where one is needed, the status (``RULE_STATUSES``) in words and a plain
    sentence. Reference practice only: never a block, a count or a headline (SPEC29 O20)."""
    inputs = inputs or {}
    h0, h1 = src['entry_thickness_m'], src['exit_thickness_m']
    rows = []
    red = (h0 - h1) / h0
    # reduction against the hard-pack rule [LG-CN45B EX]
    cls = temper_class(temper)
    if cls == 'hard':
        st = RULE_INSIDE if red <= HARD_PACK_REDUCTION_MAX + 1e-12 else RULE_OUTSIDE
        s = (f'Reduction of the doubled pass {red * 100:.0f} % against at most 50 % for a hard '
             f'pack (temper {temper}) [LG-CN45B EX]: {RULE_STATUS_WORDS[st]}.')
    else:
        st = RULE_NOT_APPLICABLE
        s = (f'Reduction of the doubled pass {red * 100:.0f} %: the rule "at most 50 %" is '
             f'published for a hard pack (H18, H19) [LG-CN45B EX]; the temper entered is '
             f'{temper or "not given"}.')
    rows.append(_rule('reduction_hard_pack', 'reduction, hard pack', st, s, value=red,
                      unit='fraction', published={'high': HARD_PACK_REDUCTION_MAX},
                      source='LG-CN45B EX'))
    lo, hi = PUBLISHED_DOUBLED_REDUCTION
    st = _window(red, lo, hi)
    rows.append(_rule('reduction_published', 'reduction, published records', st,
                      f'Reduction of the doubled pass {red * 100:.0f} % against the 50 to 62 % '
                      f'of the published doubled passes: {RULE_STATUS_WORDS[st]} [TF Part 3.1].',
                      value=red, unit='fraction', published={'low': lo, 'high': hi},
                      source=RECORDS_TF31))
    # speed
    v = src.get('exit_speed_m_s')
    lo, hi = PUBLISHED_DOUBLED_SPEED_M_MIN
    if v is None:
        rows.append(_rule('speed', 'exit speed', RULE_NEEDS_INPUT,
                          'Speed of the doubled pass: not entered; the published doubled passes '
                          'run at 350 to 750 m/min, slower than the single-sheet passes before '
                          'them [TF Part 3.1].', unit='m/min',
                          published={'low': lo, 'high': hi}, source=RECORDS_TF31,
                          inp='exit_speed_m_s of the doubled pass'))
    else:
        vm = v * 60.0
        st = _window(vm, lo, hi)
        rows.append(_rule('speed', 'exit speed', st,
                          f'Exit speed of the doubled pass {vm:.0f} m/min against the 350 to 750 '
                          f'm/min of the published doubled passes: {RULE_STATUS_WORDS[st]}; '
                          'they run slower than the single-sheet passes before them to keep the '
                          'tension and the edges under control [TF Part 3.1; TF-EP136 EX].',
                          value=vm, unit='m/min', published={'low': lo, 'high': hi},
                          source=RECORDS_TF31))
    # finishing roll roughness
    lo, hi = FINISHING_ROLL_RA_M
    ra = inputs.get('finishing_roll_ra_m')
    pub = {'low': lo, 'high': hi, 'gauge_per_sheet_up_to_m': FINISHING_RA_GAUGE_M}
    src_ra = ('TF Part 3.1: PQF-CN102, TF-CN1048, TF-CN2016, TF-CN2022, TF-CN1028 EX; one patent '
              'used 0.09 µm at 2 x 4.5 µm, LG-CN45B EX')
    if h1 > FINISHING_RA_GAUGE_M + GAUGE_TOL_M:
        rows.append(_rule('finishing_roll_roughness', 'finishing work roll roughness',
                          RULE_NOT_APPLICABLE,
                          f'Finishing work roll {RA_WORDS}: the published 0.03 to 0.06 µm is for '
                          f'6.5 µm per sheet and thinner; this pass ends at {_um(h1)} per sheet '
                          '[TF Part 3.1].', value=ra, unit='m', published=pub, source=src_ra,
                          inp='setup_check.doubled_inputs.finishing_roll_ra_m'))
    elif ra is None:
        rows.append(_rule('finishing_roll_roughness', 'finishing work roll roughness',
                          RULE_NEEDS_INPUT,
                          f'Finishing work roll {RA_WORDS}: not entered; the published doubled '
                          'passes of 6.5 µm per sheet and thinner use 0.03 to 0.06 µm, the '
                          'smoothest rolls of the route (one patent used 0.09 µm at 2 x 4.5 µm) '
                          '[TF Part 3.1; LG-CN45B EX].', unit='m', published=pub, source=src_ra,
                          inp='setup_check.doubled_inputs.finishing_roll_ra_m'))
    else:
        st = _window(ra, lo, hi, 1e-15)
        rows.append(_rule('finishing_roll_roughness', 'finishing work roll roughness', st,
                          f'Finishing work roll {RA_WORDS} {ra * 1e6:.3g} µm against the 0.03 to '
                          f'0.06 µm of the published doubled passes of 6.5 µm per sheet and '
                          f'thinner: {RULE_STATUS_WORDS[st]} (one patent used 0.09 µm at 2 x 4.5 '
                          'µm) [TF Part 3.1; LG-CN45B EX].', value=ra, unit='m', published=pub,
                          source=src_ra, inp='setup_check.doubled_inputs.finishing_roll_ra_m'))
    # mismatch of the two entry gauges
    pe = inputs.get('partner_sheet_entry_thickness_m')
    src_mm = 'TF-EP136 EX'
    if pe is None:
        rows.append(_rule('entry_gauge_mismatch', 'mismatch of the two entry gauges',
                          RULE_NEEDS_INPUT,
                          'Mismatch of the two entry gauges: the other sheet\'s entry gauge is '
                          'not entered; a mismatch of gauge or flatness between the two sheets '
                          'can make them slip on each other or buckle, more so the thinner the '
                          'sheets; no published limit [TF-EP136 EX].', unit='fraction',
                          source=src_mm,
                          inp='setup_check.doubled_inputs.partner_sheet_entry_thickness_m'))
    else:
        mm = abs(pe - h0) / min(pe, h0)
        rows.append(_rule('entry_gauge_mismatch', 'mismatch of the two entry gauges',
                          RULE_NO_LIMIT,
                          f'The two sheets enter at {_um(h0)} and {_um(pe)}, a mismatch of '
                          f'{mm * 100:.0f} % of the thinner; a mismatch of gauge or flatness '
                          'between the two sheets can make them slip on each other or buckle, more so the '
                          'thinner the sheets; no published limit [TF-EP136 EX].', value=mm,
                          unit='fraction', source=src_mm,
                          inp='setup_check.doubled_inputs.partner_sheet_entry_thickness_m'))
    # partner sheet of a 4.5 µm sheet
    px = inputs.get('partner_sheet_exit_thickness_m')
    pub = {'high': PARTNER_SHEET_MAX_M, 'thinner_sheet_up_to_m': PARTNER_RULE_UP_TO_M}
    src_p = 'TF-CN2022 EX (LG Part 3.2)'
    key = 'setup_check.doubled_inputs.partner_sheet_exit_thickness_m'
    thin = h1 if px is None else min(h1, px)
    if thin > PARTNER_RULE_UP_TO_M + GAUGE_TOL_M:
        rows.append(_rule('partner_sheet', 'partner sheet of a 4.5 µm sheet', RULE_NOT_APPLICABLE,
                          f'Partner sheet: the published "at most 6.5 µm" is for the partner of '
                          f'a 4.5 µm sheet; the thinner sheet here ends at {_um(thin)} '
                          '[TF-CN2022 EX].', value=px, unit='m', published=pub, source=src_p,
                          inp=key))
    elif px is None:
        rows.append(_rule('partner_sheet', 'partner sheet of a 4.5 µm sheet', RULE_NEEDS_INPUT,
                          'Partner sheet: the other sheet\'s exit gauge is not entered; one '
                          'patent rolls 4.5 µm sheets against a partner of at most 6.5 µm: with a '
                          'thicker partner the pinholes multiply, breaks rise and slitting gets '
                          'hard [TF-CN2022 EX].', unit='m', published=pub, source=src_p,
                          inp=key))
    else:
        thick = max(h1, px)
        st = RULE_INSIDE if thick <= PARTNER_SHEET_MAX_M + GAUGE_TOL_M else RULE_OUTSIDE
        rows.append(_rule('partner_sheet', 'partner sheet of a 4.5 µm sheet', st,
                          f'Partner sheet {_um(thick)} beside a sheet of {_um(thin)} against at '
                          f'most 6.5 µm: {RULE_STATUS_WORDS[st]}; with a thicker partner the '
                          'pinholes multiply, breaks rise and slitting gets hard [TF-CN2022 EX].',
                          value=thick, unit='m', published=pub, source=src_p, inp=key))
    # number of sheets
    n = inputs.get('sheets')
    if n is not None and n > 2:
        rows.append(_rule('sheets', 'number of sheets', RULE_REFUSED, MORE_THAN_TWO_SENTENCE,
                          value=n, unit='sheets', source='LG Part 5.1',
                          inp='setup_check.doubled_inputs.sheets'))
    else:
        rows.append(_rule('sheets', 'number of sheets', RULE_INSIDE,
                          'Two sheets in one roll gap: a doubled pass'
                          + (' (as entered).' if n == 2 else ' (the meaning of "doubled"; enter '
                             'the number of sheets if more).')
                          + ' More than two is refused as not modelled (LG Part 5.1).',
                          value=2, unit='sheets', source='LG Part 5.1',
                          inp='setup_check.doubled_inputs.sheets'))
    # width at 4.5 µm per sheet
    w = src.get('width_m')
    pub = {'standard_high': WIDTH_STANDARD_MAX_M, 'vendor_high': WIDTH_VENDOR_MAX_M,
           'gauge_per_sheet_below_m': WIDTH_RULE_BELOW_M}
    src_w = 'LG-GB22642 EX, LG-CHAL VP (LG Parts 3.1, 5.1)'
    if thin >= WIDTH_RULE_BELOW_M - GAUGE_TOL_M:
        rows.append(_rule('width', 'width at 4.5 µm per sheet', RULE_NOT_APPLICABLE,
                          f'Width: the published widths of 1050 to 1350 mm are for 4.5 µm per '
                          f'sheet; this pass ends at {_um(thin)} per sheet, and at 5 µm a width of '
                          '1695 mm is published [LG-GB22642 EX, LG-CHAL VP, LG-NEWS26 VP].',
                          value=w, unit='m', published=pub, source=src_w))
    elif w is None:
        rows.append(_rule('width', 'width at 4.5 µm per sheet', RULE_NEEDS_INPUT,
                          'Width: not entered; at 4.5 µm per sheet the published widths end at '
                          '1050 mm (the standard) to 1350 mm (vendor pages) [LG-GB22642 EX, '
                          'LG-CHAL VP].', unit='m', published=pub, source=src_w,
                          inp='width_m of the doubled pass'))
    else:
        st = RULE_INSIDE if w <= WIDTH_VENDOR_MAX_M + 1e-12 else RULE_OUTSIDE
        where = ('within the standard\'s 1050 mm' if w <= WIDTH_STANDARD_MAX_M + 1e-12 else
                 'above the standard\'s 1050 mm, within the vendors\' 1350 mm'
                 if st == RULE_INSIDE else 'wider than any published pack at this gauge')
        rows.append(_rule('width', 'width at 4.5 µm per sheet', st,
                          f'Width {w * 1e3:.0f} mm at {_um(thin)} per sheet: {where} '
                          f'[LG-GB22642 EX, LG-CHAL VP]; {RULE_STATUS_WORDS[st]}.',
                          value=w, unit='m', published=pub, source=src_w))
    # matt side roughness, a reference
    lo, hi = MATT_RA_REFERENCE_M
    rows.append(_rule('matt_side_roughness', 'matt side roughness', RULE_REFERENCE,
                      f'Matt side {RA_WORDS}: 0.45 to 0.62 µm measured on doubled packs at 10 to '
                      '18 µm per sheet, against 0.24 to 0.25 µm on the bright side '
                      '[TF-EP136 EX]; a published level, not compared: the tool does not predict '
                      'the matt side.', published={'low': lo, 'high': hi},
                      source='TF-EP136 EX'))
    return rows


def doubled_rules(src, temper, inputs=None):
    """The rule rows with their flag (``DOUBLED_PASS_OUTSIDE_PUBLISHED_PRACTICE`` when any row is
    outside published practice), the basis and the provenance of the entered inputs."""
    rows = doubled_rule_rows(src, temper, inputs)
    out = {'rows': rows, 'basis': DOUBLED_RULES_BASIS,
           'inputs_provenance': (inputs or {}).get('provenance'),
           'flags': [RULE_FLAG] if any(r['status'] == RULE_OUTSIDE for r in rows) else []}
    out['flag_sentences'] = {f: DOUBLED_RULE_FLAGS[f] for f in out['flags']}
    return out
