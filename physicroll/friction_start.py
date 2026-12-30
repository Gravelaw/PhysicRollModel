"""A starting friction for a foil pass by its entry gauge, with its range (science review of
2026-12-29, fixes 1 and 2; SPEC29 amendment A12).

No catalogue gives the friction of a foil pass. What exists are published passes with a printed
roll force. The review backed the friction out of eight of them with a roll-gap solver of its
own whose rolls flatten as elastic half-spaces (the reduced half-space model of
``halfspace_bite`` agrees with it): the friction falls as the foil gets thinner. One value for
every pass (0.03, the demos' value until then) is too high for thin foil and too low for foil
stock. With the experimental mattress model, which gives too little force on thin foil, the two
errors partly cancelled; so the starting points change the friction and the foil model together
(``bite_model`` 'auto_half_space').

The value is a STARTING value: it rests on assumed flow stress (200 MPa where none is printed),
roll radius (135 mm) and, for two passes, strip width, and it holds the roll force of other
mills. ``MOVES``: 30 MPa of flow stress or 15 to 20 mm of roll radius move each friction by 9 to
25 %. A friction backed out of the plant's own logged forces replaces it. Nothing here changes a
friction the person entered.
"""

import math

# (entry gauge m, starting value, low, high): linear in ln(entry gauge) between the anchors,
# held below the first; no value above the last [D from the passes of SOURCES]
ANCHORS = (
    (19e-6, 0.022, 0.018, 0.026),
    (30e-6, 0.022, 0.018, 0.026),
    (80e-6, 0.0275, 0.025, 0.03),
    (116e-6, 0.045, 0.04, 0.055),
    (450e-6, 0.045, 0.04, 0.055),
)
LARGEST_ENTRY_M = ANCHORS[-1][0]
SMALLEST_ENTRY_WITH_A_RECORD_M = ANCHORS[0][0]
# (pass, printed force, friction backed out, source)
SOURCES = (
    ('450 to 215 µm, 8006', '2.03 kN/mm', '0.055', 'EP 1 365 868 B1, Table 5'),
    ('215 to 116 µm, 8006', '1.86 kN/mm', '0.053', 'EP 1 365 868 B1, Table 5'),
    ('116 to 55 µm, 8006, two coils', '1.62 and 1.89 kN/mm', '0.039 and 0.041',
     'EP 1 365 868 B1, Table 5'),
    ('85 to 45 µm, 3A21', '1.28 kN/mm', '0.028', 'thin_gauge force records'),
    ('73 to 31 µm, 1100', 'printed as a load group', '0.025 to 0.031', 'Fleck et al. 1992, '
                                                                       'Fig. 8'),
    ('40 to 20 µm', '1.0 kN per mm of barrel', '0.032', 'thin_gauge force records'),
    ('30 to 13.8 µm, width assumed', '1.44 to 2.92 kN/mm', '0.020 to 0.026',
     'thin_gauge force records'),
    ('19 to 9 µm, width assumed', '1.06 to 1.9 kN/mm', '0.018 to 0.022',
     'thin_gauge force records'),
)
MOVES = '30 MPa of flow stress or 15 to 20 mm of roll radius move each of them by 9 to 25 %'
BASIS = ('friction backed out of the printed roll forces of eight published foil passes, with '
         'assumed flow stress and roll radius; ' + MOVES + '. A starting value, not a measurement '
         'on your mill')
SHORT_TABLE = ('about 0.045 at an entry gauge of 0.12 to 0.45 mm, 0.028 near 80 µm and 0.022 at '
               '30 µm and below')
ROUND = 4


# ---- the pack of a double pass (two sheets together), by the entry gauge of the PACK (twice the
# sheet's). Backed out with the tool's own half-space foil model, the pack taken as one strip
# (thin_gauge.one_strip), from the eight published double passes with a printed force
# (thin_gauge.FORCE_RECORDS): flow stress 200 MPa and roll radius 135 mm for all, the same
# assumptions as above; the printed tensions, 40 MPa where none is printed. For the six packs of
# 18 to 30 um the single-sheet value (0.022) gives a force of 0.95 to 5.3 times the middle of the
# printed one (median 2.9); the value here gives 0.37 to 2.1 times (median 1.0), and 0.32 to 2.1
# when the value is taken from the other five only. So: right on average, a factor of about two
# to three either way for one pass. 25 MPa less flow stress takes about a third off the force.
PACK_ANCHORS = (
    (18e-6, 0.016, 0.011, 0.024),
    (30e-6, 0.016, 0.011, 0.024),
    (54e-6, 0.029, 0.025, 0.033),
    (110e-6, 0.041, 0.036, 0.046),
    (450e-6, 0.041, 0.036, 0.046),
)
PACK_SMALLEST_ENTRY_WITH_A_RECORD_M = PACK_ANCHORS[0][0]
# (force record, friction at the lower and the upper end of its printed force per width)
PACK_SOURCES = (
    ('LG-CN45B-doubled', 0.0109, 0.0135), ('TF-CN1048', 0.0153, 0.0171),
    ('PQF-CN102', 0.0139, 0.0167), ('PK-S16', 0.0201, 0.0242),
    ('TF-CN1011', 0.0118, 0.0138), ('TF-CN2016', 0.0149, 0.0181),
    ('TF-EP136-second-doubled', 0.0292, 0.0292), ('TF-EP136-first-doubled', 0.0408, 0.0408))
PACK_BASIS = ('friction backed out of the printed roll forces of eight published double passes '
              'with the tool\'s half-space foil model, the two sheets taken as one strip, with '
              'an assumed flow stress (200 MPa) and roll radius (135 mm) and, for four of them, '
              'an assumed strip width. It is a fitted value: it also takes up what the model '
              'leaves out between the two sheets, so it is not a measured friction, and a '
              'force computed with it is not a check of the model')


def _at(entry_m, i, anchors=ANCHORS):
    if entry_m <= anchors[0][0]:
        return anchors[0][i]
    for a, b in zip(anchors, anchors[1:]):
        if entry_m <= b[0]:
            t = math.log(entry_m / a[0]) / math.log(b[0] / a[0])
            return a[i] + t * (b[i] - a[i])
    return anchors[-1][i]


def applies(entry_m):
    """True for an entry gauge the table covers (at most 0.45 mm; below 19 µm its end value is
    held)."""
    return bool(entry_m is not None and 0 < entry_m <= LARGEST_ENTRY_M * (1 + 1e-9))


def friction_start(entry_m):
    """The starting friction of a foil pass by its entry gauge (m), or None above 0.45 mm."""
    return round(_at(entry_m, 1), ROUND) if applies(entry_m) else None


def friction_range(entry_m):
    """``(low, high)`` of the published passes near this entry gauge, or None above 0.45 mm."""
    if not applies(entry_m):
        return None
    return round(_at(entry_m, 2), ROUND), round(_at(entry_m, 3), ROUND)


def pack_start(pack_entry_m):
    """The starting friction of a double pass by the entry gauge of the pack, twice the sheet's
    (m), or None above 0.45 mm."""
    return round(_at(pack_entry_m, 1, PACK_ANCHORS), ROUND) if applies(pack_entry_m) else None


def pack_range(pack_entry_m):
    """``(low, high)`` of the published double passes near this pack entry gauge, or None."""
    if not applies(pack_entry_m):
        return None
    return (round(_at(pack_entry_m, 2, PACK_ANCHORS), ROUND),
            round(_at(pack_entry_m, 3, PACK_ANCHORS), ROUND))


def is_start_value(friction, entry_m):
    """True when ``friction`` is this table's starting value for a single-sheet pass of this
    entry gauge: a value the tool set, not one the person entered."""
    mu = friction_start(entry_m)
    return mu is not None and friction is not None and abs(friction - mu) <= 1e-9


def position(friction, entry_m, pack=False):
    """'below', 'inside' or 'above' the range at this entry gauge; None without one."""
    r = pack_range(entry_m) if pack else friction_range(entry_m)
    if r is None or friction is None:
        return None
    return ('below' if friction < r[0] * (1 - 1e-9) else
            'above' if friction > r[1] * (1 + 1e-9) else 'inside')


def _um(x):
    return f'{x * 1e6:.3g} µm'


def _kn(x):
    return f'{x * 1e-6:.3g}'


def range_row(label, src, solve, *, width_m, pack=False):
    """One pass at both ends of the friction range of its entry gauge: ``solve(friction)``
    returns a nominal state (``force_n``, ``forward_slip_fraction``, ``model``) or raises
    ``ValueError``. None when the table has no value for the pass. Shown beside the pass; used
    for no row, mark or status. ``pack``: ``src`` is the pack of a double pass as one strip
    (gauges twice the sheet's), with the range of the published double passes."""
    h0, mu = src['entry_thickness_m'], src.get('friction_coefficient')
    rng = pack_range(h0) if pack else friction_range(h0)
    if rng is None:
        return None
    ends = []
    for m in rng:
        try:
            st = solve(m)
            ends.append({'friction_coefficient': m, 'model': st['model'],
                         'force_per_width_n_m': st['force_n'] / width_m,
                         'forward_slip_fraction': st['forward_slip_fraction'], 'refused': None})
        except ValueError as exc:
            ends.append({'friction_coefficient': m, 'model': None, 'force_per_width_n_m': None,
                         'forward_slip_fraction': None, 'refused': str(exc)})
    fs = [e['force_per_width_n_m'] for e in ends]
    pos = position(mu, h0, pack)
    if all(f is not None for f in fs):
        force = f'the force is {_kn(fs[0])} to {_kn(fs[1])} kN/mm'
    else:
        force = ('the force is ' + ' and '.join(
            'not computed' if f is None else f'{_kn(f)} kN/mm' for f in fs)
            + f' at friction {rng[0]:.3g} and {rng[1]:.3g}')
    what = 'published double passes near this gauge' if pack else 'published passes near this gauge'
    words = (f'{label} (entry {_um(h0)}{" for the two sheets together" if pack else ""}): {what} give a friction of '
             f'{rng[0]:.3g} to {rng[1]:.3g}; over that range {force}.')
    if pos in ('below', 'above'):
        words += f' The friction of this pass, {mu:.3g}, is {pos} the range.'
    return {'label': label, 'entry_thickness_m': h0, 'exit_thickness_m': src['exit_thickness_m'],
            'friction_coefficient': mu, 'friction_range': list(rng),
            'friction_start': pack_start(h0) if pack else friction_start(h0), 'position': pos, 'ends': ends,
            'force_per_width_range_n_m': fs if all(f is not None for f in fs) else None,
            'below_the_thinnest_record': h0 < (PACK_SMALLEST_ENTRY_WITH_A_RECORD_M if pack else
                                               SMALLEST_ENTRY_WITH_A_RECORD_M) * (1 - 1e-9),
            'sentence': words}


SENTENCE = ('The range comes from ' + BASIS + '. It is shown beside the friction of the pass and '
            'changes no row, mark or status.')
