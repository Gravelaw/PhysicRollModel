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


def _at(entry_m, i):
    if entry_m <= ANCHORS[0][0]:
        return ANCHORS[0][i]
    for a, b in zip(ANCHORS, ANCHORS[1:]):
        if entry_m <= b[0]:
            t = math.log(entry_m / a[0]) / math.log(b[0] / a[0])
            return a[i] + t * (b[i] - a[i])
    return ANCHORS[-1][i]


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


def position(friction, entry_m):
    """'below', 'inside' or 'above' the range at this entry gauge; None without one."""
    r = friction_range(entry_m)
    if r is None or friction is None:
        return None
    return ('below' if friction < r[0] * (1 - 1e-9) else
            'above' if friction > r[1] * (1 + 1e-9) else 'inside')


def _um(x):
    return f'{x * 1e6:.3g} µm'


def _kn(x):
    return f'{x * 1e-6:.3g}'


def range_row(label, src, solve, *, width_m):
    """One pass at both ends of the friction range of its entry gauge: ``solve(friction)``
    returns a nominal state (``force_n``, ``forward_slip_fraction``, ``model``) or raises
    ``ValueError``. None when the table has no value for the pass. Shown beside the pass; used
    for no row, mark or status."""
    h0, mu = src['entry_thickness_m'], src.get('friction_coefficient')
    rng = friction_range(h0)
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
    pos = position(mu, h0)
    if all(f is not None for f in fs):
        force = f'the force is {_kn(fs[0])} to {_kn(fs[1])} kN/mm'
    else:
        force = ('the force is ' + ' and '.join(
            'not computed' if f is None else f'{_kn(f)} kN/mm' for f in fs)
            + f' at friction {rng[0]:.3g} and {rng[1]:.3g}')
    words = (f'{label} (entry {_um(h0)}): published passes near this gauge give a friction of '
             f'{rng[0]:.3g} to {rng[1]:.3g}; over that range {force}.')
    if pos in ('below', 'above'):
        words += f' The friction of this pass, {mu:.3g}, is {pos} the range.'
    return {'label': label, 'entry_thickness_m': h0, 'exit_thickness_m': src['exit_thickness_m'],
            'friction_coefficient': mu, 'friction_range': list(rng),
            'friction_start': friction_start(h0), 'position': pos, 'ends': ends,
            'force_per_width_range_n_m': fs if all(f is not None for f in fs) else None,
            'below_the_thinnest_record': h0 < SMALLEST_ENTRY_WITH_A_RECORD_M * (1 - 1e-9),
            'sentence': words}


SENTENCE = ('The range comes from ' + BASIS + '. It is shown beside the friction of the pass and '
            'changes no row, mark or status.')
