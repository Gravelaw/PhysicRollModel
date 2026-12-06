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
                          'µm is a strip of 8 µm); the tool does not yet estimate a pack as one '
                          'strip of twice the gauge (a later step), so a doubled pass has no '
                          'roll gap here.')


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
    DEFAULT_FOIL_MODEL: 'The roll gap comes from the default foil model (the experimental '
                        'mattress model); not validated.',
    SECOND_FOIL_MODEL: 'The roll gap comes only from the second foil model (the reduced '
                       'half-space model), which is not validated; the default foil model gave '
                       'no result here or was not chosen.',
    NO_ROLL_GAP: 'No roll gap: no roll-gap model gave a result for this pass, so every part '
                 'that needs one is not assessed.',
    SHEET_MODEL: 'The roll gap comes from the sheet-gauge model (slab with Hitchcock '
                 'flattening).',
    SUPPLIED: 'The roll-gap values were supplied, not computed by the tool.'}
_MODEL_SOURCE = {'experimental_mattress': DEFAULT_FOIL_MODEL,
                 'reduced_half_space': SECOND_FOIL_MODEL,
                 'hitchcock': SHEET_MODEL, 'supplied': SUPPLIED}


def bite_source(bite_model, bite_error=None):
    """``{'source', 'text'}`` of one pass: the default foil model, the second foil model only
    (unvalidated), or no roll gap (TF rank 1 (a)); a sheet-gauge pass and supplied values have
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
            'needs_kind': NEEDS_KIND_SENTENCE, 'flags': dict(FLAGS)}
