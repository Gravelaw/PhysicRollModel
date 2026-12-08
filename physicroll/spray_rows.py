"""Multi-row spray header (SPEC23 package 9): ``width_model.spray_rows``.

Opt-in. Without the key the header is the single row of ``width_model.spray_header`` and every
number is unchanged, bit for bit (no default row layout is assumed). With it, one to four rows
per work roll, each with a role, a share of the header's flow, its own geometry where entered
(else the header's), whether the zone valves switch it, whether it stays on when a zone closes,
its own coolant temperature where entered, and its own nozzle levels and blocked nozzles.

Frames and units. Per work roll: the same header of rows on both work rolls (as
``spray_header``). ``flow_share`` is the row's fraction of the header's TOTAL flow: the spray
coefficient ``spray_header.spray_mean_htc_w_m2k`` is the header total, and so is the oil flow
``local_coupling.oil_flow_per_nozzle_m3_s / spray_header.nozzle_pitch_m`` per barrel length.
Each row's cooling weight is its own ``SprayHeader.weight_profile`` (``level**n``), its liquid
its own ``flow_profile`` (linear in its level); both are summed with the shares
(``roll_thermal`` section of package 9) [derived in SPEC23]. Coolant temperatures in K. The
model is a circumferential mean: which side of the roll (entry or exit) a row sprays from and
the arc it wets are not resolved. Nozzle references are ``(row, index)``; the results give
flat indices over the rows in order (row 0's nozzles first) beside ``row`` and
``row_nozzle_indices``.

Roles and defaults (research 1.5): ``basic`` (set to the strip width, not switched by the
flatness zones; stays on when a zone closes) [P3-LEC VP; P3-WEN EX 20-30 % of the header flow;
P3-EP237 EX], ``selective`` (zone-controlled, 70-80 %), ``edge`` (zone-controlled, 26 mm
zones), ``hot_edge`` (zone-controlled, its own coolant up to 120 C [P3-LEC VP]). A row the zone
valves switch cannot also stay on when its zone closes (refused).

The oil-supply bound of a valve event (L-FRIC-10). A single-row header (no ``spray_rows``)
cannot say whether oil keeps arriving when a zone closes: both bounds are reported as before.
With rows, the header says it: when rows that stay on cover every strip sample with liquid,
the bound is ``follows_valves`` (the steady supply of every row at its levels: the rows that
stay on keep supplying, the switched rows stop), with the basis "the entered rows say which keep
supplying when a zone closes (steady supply, no carry-over)"; the supply held as before the
event is reported beside it as the carry-over bound. When the rows that stay on supply more than
the film needs everywhere on the strip the two bounds coincide. An entered ``event_oil_supply``
keeps precedence. No row that stays on, rows that stay on that leave part of the strip dry, or
an event that switches a nozzle of a row that stays on: no choice, both bounds open.

Valve types are not modelled here: the flatness loop's ``valve_levels`` hold what a valve can
do (on/off, steps; a pulse-width valve as levels of its duty ratio, 10-90 % drawn [P3-LEC VP]);
no valve dynamics, pulse timing or minimum on and off time (research 1.5: not found).
"""
import copy
import math

from . import roll_thermal as rt
from .band_process import int_list, keys, not_supplied, num

WHERE = 'width_model.spray_rows'
ROLES = ('basic', 'selective', 'edge', 'hot_edge')
# research 1.5 table: basic rows follow the strip width and stay on; the others are switched
ROLE_ZONE_CONTROLLED = {'basic': False, 'selective': True, 'edge': True, 'hot_edge': True}
ROLE_STAYS_ON = {'basic': True, 'selective': False, 'edge': False, 'hot_edge': False}
GEOMETRY_KEYS = ('nozzle_pitch_m', 'standoff_m', 'spray_angle_rad', 'offset_angle_rad',
                 'first_nozzle_position_m', 'footprint_profile', 'footprint_width_m',
                 'htc_flow_exponent')
ROW_KEYS = ('role', 'flow_share') + GEOMETRY_KEYS + (
    'zone_controlled', 'stays_on_when_zone_closes', 'coolant_temperature_k', 'nozzle_levels',
    'blocked_nozzle_indices')
COOLANT_RANGE_K = (200.0, 600.0)          # SPEC23 package 9 input range
FLAG_MODELLED = 'SPRAY_ROWS_MODELLED'
FLAG_FROM_ROWS = 'OIL_SUPPLY_FROM_THE_ROWS_THAT_STAY_ON'
TOP_FLAGS = (FLAG_MODELLED, FLAG_FROM_ROWS)
# the bound a header of rows chooses: the steady supply of the rows as entered (coordinator's
# decision overruling SPEC23 package 9's 'held'; the published rows that stay on [P3-LEC VP;
# P3-WEN EX; P3-EP237 EX] are what makes the entered header say it)
ROWS_BASIS = ('the entered rows say which keep supplying when a zone closes (steady supply, no '
              'carry-over)')
CARRY_OVER_BASIS = 'oil supply held as before the event (carry-over bound)'
ROLES_TABLE = [
    {'role': 'basic', 'zone_controlled': 'set to the strip width, not to flatness',
     'typical_share': '20-30 % of the header flow [P3-WEN EX]; lubrication alone under '
                      '10 l/min [P3-EP237 EX]', 'stays_on_when_zone_closes': 'yes'},
    {'role': 'selective', 'zone_controlled': 'yes, at the shapemeter pitch',
     'typical_share': '70-80 %', 'stays_on_when_zone_closes': 'no'},
    {'role': 'edge', 'zone_controlled': 'yes (26 mm rows)', 'typical_share': 'not found',
     'stays_on_when_zone_closes': 'not found'},
    {'role': 'hot_edge', 'zone_controlled': 'yes, outside the strip edge',
     'typical_share': 'not found', 'stays_on_when_zone_closes': 'not found'}]
LIMITATIONS = (
    'Rows as entered, each adding its own cooling weight with its flow share; no interaction '
    'between rows or banks (published: higher levels can cool less).',
    'No valve dynamics, pulse timing or minimum on and off time (not found in any open '
    'source); the loop\'s valve levels and dwell times are the only valve model.',
    'Circumferential mean: the side (entry or exit) and the arc a row sprays are not '
    'resolved.')


# ============================================================================= SPEC29 package 9
# A header (or row) whose nozzles are not all the same distance apart: explicit positions or
# blocks of (count, spacing), each block with its own nozzle type where entered. Kept in the
# validated case only when entered (R3); without it every number is the equal-spacing one.
LAYOUT_FORMS = ('nozzle_positions_m', 'blocks')
LAYOUT_PARALLEL = ('footprint_widths_m', 'flow_factors')    # with nozzle_positions_m only
LAYOUT_INPUT_KEYS = LAYOUT_FORMS + LAYOUT_PARALLEL
BLOCK_REQUIRED = ('count', 'spacing_m')
BLOCK_OPTIONAL = ('footprint_width_m', 'spray_angle_rad', 'flow_factor')
SIDES = ('entry', 'exit')
FLOW_FACTOR_RANGE = (0.01, 100.0)        # input range of a nozzle's flow against the reference
SAME_SPACING_TOL_M = 1e-6                # two gaps within 1 µm are one spacing (display runs)
LAYOUT_FLAG = 'SPRAY_LAYOUT_ENTERED'
LAYOUT_SPACING_FLAG = 'SPRAY_LAYOUT_SPACING_EVIDENCE_FROM_POSITIONS'
LAYOUT_FLAGS = {
    LAYOUT_FLAG: ('The spray header (or a row) was entered with its nozzle positions or blocks '
                  'of spacing: the cooling weight follows the real positions, each block with '
                  'its own nozzle type where entered.'),
    LAYOUT_SPACING_FLAG: ('The nozzles are not all the same distance apart: an observed band '
                          'gap is compared with the distance between the real nozzles nearest '
                          'its two ends, not with one pitch.')}
LAYOUT_NORMALISATION = (
    'weight = L / sum(phi(q_i)) * sum(phi(s_i*q_i) * f_i(z) / w_i): L the covered length (each '
    'nozzle owns half the distance to each neighbour, the end nozzles mirror their one '
    'neighbour), q_i the flow factor, s_i the level, f_i the footprint shape (integral w_i), phi '
    'the per-nozzle weight (level**n for cooling, linear for the liquid); a healthy header '
    'averages 1 over its covered length [derived in SPEC29]')
LAYOUT_SIDE_NOTE = 'recorded and reported; the model is a circumferential mean and does not read it'
# SPEC30 package 7: a header (or row) fed from one end. The pressure fall is entered (two gauges or
# the header maker); its shape between the fed point and the far nozzle is the tool's choice
FEED_KEYS = ('end', 'pressure_fall_fraction', 'provenance')
FEED_ENDS = ('near', 'far', 'centre', 'both')
FEED_FALL_MAX = 0.6                       # the input range (0, 0.6] of the brief
FEED_END_WORDS = {'near': 'fed at the end of nozzle 1', 'far': 'fed at the other end',
                  'centre': 'fed in the middle', 'both': 'fed at both ends'}
FEED_LOW_WORDS = {'near': 'at the far end', 'far': 'at the end of nozzle 1',
                  'centre': 'at the two ends', 'both': 'in the middle'}
FEED_PRESSURE_SHAPE = (  # [D, SPEC30: analyst choice] the pressure along a header
    'p(xi) = p_fed (1 - dp (1 - (1 - xi)^3)), xi the distance from the fed nozzle over the '
    'distance from the fed nozzle to the farthest one (centre feed: from the centre out; both '
    'ends: from each end to the centre); the friction term of the manifold momentum equation with '
    'a flow falling linearly along the header, the momentum term left out [derived in SPEC30 from '
    'ID-MAN EX]; nozzle flow ~ sqrt(p) [SN8 VP; SN5 VP]; the flow factors are then normalised as '
    'any flow factors (a healthy header averages 1 over its covered length)')
FEED_REFERENCE = ('One spray-bar guide\'s worked example of a bar fed from one end loses 6.8 % of '
                  'the pressure at the far nozzle [ID-BJ VP]: a reference, not your header.')


def validate_feed(where, v):
    """``feed`` of a header or row (SPEC30 package 7): null, or ``{end, pressure_fall_fraction,
    provenance}`` with ``end`` near, far, centre or both and the fall in (0, 0.6]."""
    if v is None:
        return None
    w = f'{where}.feed'
    keys(w, v, FEED_KEYS)
    if v['end'] not in FEED_ENDS:
        raise ValueError(f'{w}.end must be one of {list(FEED_ENDS)} (near: the barrel end of '
                         'nozzle 1)')
    dp = num(f'{w}.pressure_fall_fraction', v['pressure_fall_fraction'])
    if not 0 < dp <= FEED_FALL_MAX:
        raise ValueError(f'{w}.pressure_fall_fraction must be above 0 and at most 0.6 (the '
                         'pressure at the low point below the fed point, as a share of the '
                         'pressure there)')
    if not isinstance(v['provenance'], str) or not v['provenance'].strip():
        raise ValueError(f'{w}.provenance must be a nonempty text (e.g. two gauges, 4.9 and '
                         '4.6 bar)')
    return {'end': v['end'], 'pressure_fall_fraction': dp, 'provenance': v['provenance']}


def feed_flow_factors(positions_m, feed):
    """Per nozzle the flow factor of a header fed at ``feed['end']`` with the entered pressure
    fall (``FEED_PRESSURE_SHAPE``), normalised to a mean of 1. The cube is formed by
    multiplication (no ``**``) and the mean is an exactly rounded sum (``math.fsum``: the built-in
    ``sum`` rounds differently from Python 3.12 on), so the factors are the same on every
    machine."""
    xs = list(positions_m)
    if len(xs) < 2:
        raise ValueError('a header fed from one end needs at least two nozzles')
    a, b = xs[0], xs[-1]
    half, c = (b - a) / 2, (a + b) / 2
    dp, end = feed['pressure_fall_fraction'], feed['end']
    q = []
    for x in xs:
        if end == 'near':
            xi = (x - a) / (b - a)
        elif end == 'far':
            xi = (b - x) / (b - a)
        elif end == 'centre':
            xi = abs(x - c) / half
        else:
            xi = min(x - a, b - x) / half
        u = 1.0 - xi
        q.append(math.sqrt(1.0 - dp * (1.0 - u * u * u)))
    m = math.fsum(q) / len(q)
    return [v / m for v in q]


def feed_words(feed):
    """'fed at the end of nozzle 1, 6.8 % lower pressure at the far end'."""
    return (f'{FEED_END_WORDS[feed["end"]]}, {feed["pressure_fall_fraction"] * 100:.3g} % lower '
            f'pressure {FEED_LOW_WORDS[feed["end"]]}')


def feed_layout(where, d, own_layout, pitch, first, barrel_length_m, geometry, feed):
    """The layout of a header or row with a feed: its own layout (positions or blocks), else
    one block of its own equal nozzles (``pitch``, centred, or from ``first``), with the flow
    factors of the feed. A feed and entered flow factors are one source too many (R5)."""
    if d.get('flow_factors') is not None or any(
            isinstance(b, dict) and b.get('flow_factor') is not None
            for b in (d.get('blocks') or [])):
        raise ValueError(f'{where}.feed and entered flow factors are not allowed together: the '
                         'flow of the nozzles has one source (the feed or the flow factors)')
    if own_layout is None:
        length = float(barrel_length_m)
        if first is None:
            count = max(1, int(math.floor(length / pitch + 1e-9)))
            spec = {'blocks': [{'count': count, 'spacing_m': pitch}]}
        else:
            count = int(math.floor((length - first) / pitch + 1e-9)) + 1
            spec = {'blocks': [{'count': count, 'spacing_m': pitch}],
                    'first_nozzle_position_m': first}
        _, lay = validate_layout(where, spec, barrel_length_m, geometry)
    else:
        lay = copy.deepcopy(own_layout)
    lay['flow_factors'] = feed_flow_factors(lay['positions_m'], feed)
    lay['feed'] = dict(feed, words=feed_words(feed), shape=FEED_PRESSURE_SHAPE,
                       reference=FEED_REFERENCE)
    lay['words'] = f'{lay["words"]}; {feed_words(feed)}'
    return lay


def has_layout(d):
    """True when the header or row dict enters a layout (either form)."""
    return isinstance(d, dict) and any(d.get(k) is not None for k in LAYOUT_FORMS)


def validate_side(where, value):
    """``side`` of a header or row: 'entry', 'exit' or null (recorded only)."""
    if value is not None and value not in SIDES:
        raise ValueError(f'{where}.side must be "entry", "exit" or null (the side of the roll '
                         'the row sprays from; recorded, not modelled)')
    return value


def _geometric_width(geometry, angle):
    standoff = geometry.get('standoff_m')
    offset = geometry.get('offset_angle_rad') or 0.0
    return 2 * standoff * math.tan(angle / 2) * math.cos(offset)


def _runs(positions):
    """Runs of equal spacing of a list of positions (for the words "18 at 26 mm, ...")."""
    gaps = [b - a for a, b in zip(positions, positions[1:])]
    runs = []
    for g in gaps:
        if runs and abs(runs[-1]['spacing_m'] - g) <= SAME_SPACING_TOL_M:
            runs[-1]['gaps'] += 1
        else:
            runs.append({'spacing_m': g, 'gaps': 1})
    return [{'count': r['gaps'], 'spacing_m': r['spacing_m']} for r in runs]


def validate_layout(where, d, barrel_length_m, geometry):
    """The layout of a header or row dict ``d`` (None when ``d`` enters none). ``geometry``:
    the header's (or row's) ``standoff_m``, ``offset_angle_rad`` (for a block's
    ``spray_angle_rad``). Returns the validated entered keys and the derived ``layout``."""
    if not has_layout(d):
        for k in LAYOUT_PARALLEL:
            if d.get(k) is not None:
                raise ValueError(f'{where}.{k} needs {where}.nozzle_positions_m (one entry per '
                                 'nozzle)')
        return None
    if d.get('nozzle_positions_m') is not None and d.get('blocks') is not None:
        raise ValueError(f'{where}: enter the nozzle positions (nozzle_positions_m) or the blocks '
                         '(blocks), not both')
    length = float(barrel_length_m)
    entered = {}
    if d.get('nozzle_positions_m') is not None:
        if d.get('first_nozzle_position_m') is not None:
            raise ValueError(f'{where}.first_nozzle_position_m is not read with '
                             'nozzle_positions_m (the positions give nozzle 1); leave it out')
        xs = d['nozzle_positions_m']
        if not isinstance(xs, list) or len(xs) < 2:
            raise ValueError(f'{where}.nozzle_positions_m must be a list of at least 2 positions '
                             '[m] from the barrel end of nozzle 1')
        xs = [num(f'{where}.nozzle_positions_m[{i}]', v) for i, v in enumerate(xs)]
        for i, (a, b) in enumerate(zip(xs, xs[1:])):
            if b <= a:
                raise ValueError(f'{where}.nozzle_positions_m must be strictly increasing '
                                 f'(position {i + 1} is {b:.6g} m after {a:.6g} m)')
        if xs[0] < 0 or xs[-1] > length:
            raise ValueError(f'{where}.nozzle_positions_m must lie on the barrel [0, '
                             f'{length:.6g}] m (from {xs[0]:.6g} to {xs[-1]:.6g} m)')
        n = len(xs)
        widths, factors = [None] * n, [1.0] * n
        for k in LAYOUT_PARALLEL:
            v = d.get(k)
            if v is None:
                continue
            if not isinstance(v, list) or len(v) != n:
                raise ValueError(f'{where}.{k} needs one entry per nozzle ({n}), got '
                                 f'{len(v) if isinstance(v, list) else "no list"}')
            if k == 'footprint_widths_m':
                widths = [None if x is None else num(f'{where}.{k}[{i}]', x, positive=True,
                                                     hi=5.0) for i, x in enumerate(v)]
            else:
                factors = [num(f'{where}.{k}[{i}]', x, lo=FLOW_FACTOR_RANGE[0],
                               hi=FLOW_FACTOR_RANGE[1]) for i, x in enumerate(v)]
            entered[k] = list(widths if k == 'footprint_widths_m' else factors)
        entered['nozzle_positions_m'] = xs
        gaps = [b - a for a, b in zip(xs, xs[1:])]
        covered = (xs[-1] - xs[0]) + gaps[0] / 2 + gaps[-1] / 2
        blocks, runs = None, _runs(xs)
        form = 'nozzle_positions_m'
    else:
        for k in LAYOUT_PARALLEL:
            if d.get(k) is not None:
                raise ValueError(f'{where}.{k} goes with nozzle_positions_m; with blocks each '
                                 'block carries footprint_width_m, spray_angle_rad, flow_factor')
        bl = d['blocks']
        if not isinstance(bl, list) or not bl:
            raise ValueError(f'{where}.blocks must be a nonempty list of {{count, spacing_m}} '
                             'from the barrel end of nozzle 1')
        blocks = []
        for i, b in enumerate(bl):
            bw = f'{where}.blocks[{i}]'
            keys(bw, b, BLOCK_REQUIRED, BLOCK_OPTIONAL)
            c = b['count']
            if isinstance(c, bool) or not isinstance(c, int) or c < 1:
                raise ValueError(f'{bw}.count must be a whole number of nozzles >= 1')
            sp = num(f'{bw}.spacing_m', b['spacing_m'], positive=True, hi=length)
            blk = {'count': c, 'spacing_m': sp}
            if b.get('footprint_width_m') is not None and b.get('spray_angle_rad') is not None:
                raise ValueError(f'{bw}: enter footprint_width_m or spray_angle_rad, not both')
            if b.get('footprint_width_m') is not None:
                blk['footprint_width_m'] = num(f'{bw}.footprint_width_m', b['footprint_width_m'],
                                               positive=True, hi=5.0)
            if b.get('spray_angle_rad') is not None:
                blk['spray_angle_rad'] = num(f'{bw}.spray_angle_rad', b['spray_angle_rad'],
                                             positive=True, hi=math.radians(170))
            if b.get('flow_factor') is not None:
                blk['flow_factor'] = num(f'{bw}.flow_factor', b['flow_factor'],
                                         lo=FLOW_FACTOR_RANGE[0], hi=FLOW_FACTOR_RANGE[1])
            blocks.append(blk)
        entered['blocks'] = [dict(b) for b in blocks]
        covered = math.fsum(b['count'] * b['spacing_m'] for b in blocks)
        first = d.get('first_nozzle_position_m')
        if first is None:       # the nozzles centred on the barrel, as an equal header
            span = math.fsum([(b['count'] - 1) * b['spacing_m'] for b in blocks]
                             + [(a['spacing_m'] + b['spacing_m']) / 2
                                for a, b in zip(blocks, blocks[1:])])
            x0 = (length - span) / 2
        else:
            x0 = num(f'{where}.first_nozzle_position_m', first, nonnegative=True)
            entered['first_nozzle_position_m'] = x0
        xs, widths, factors, start = [], [], [], x0
        for k, b in enumerate(blocks):
            if k:
                start += (blocks[k - 1]['count'] - 1) * blocks[k - 1]['spacing_m'] + (
                    blocks[k - 1]['spacing_m'] + b['spacing_m']) / 2
            w = b.get('footprint_width_m')
            if w is None and b.get('spray_angle_rad') is not None:
                w = _geometric_width(geometry, b['spray_angle_rad'])
            b['first_index'] = len(xs)
            b['first_position_m'] = start
            xs += [start + j * b['spacing_m'] for j in range(b['count'])]
            b['last_position_m'] = xs[-1]
            b['footprint_width_used_m'] = w
            b['footprint_width_from'] = ('entered' if b.get('footprint_width_m') is not None else
                                         'spray_angle_rad' if w is not None else 'header')
            b.setdefault('flow_factor', 1.0)
            widths += [w] * b['count']
            factors += [b['flow_factor']] * b['count']
        if xs[0] < -1e-12 * length or xs[-1] > length * (1 + 1e-12):
            raise ValueError(f'{where}.blocks: the nozzles must lie on the barrel [0, '
                             f'{length:.6g}] m (from {xs[0]:.6g} to {xs[-1]:.6g} m; covered '
                             f'length {covered:.6g} m)')
        runs = [{'count': b['count'], 'spacing_m': b['spacing_m']} for b in blocks]
        form = 'blocks'
    gaps = [b - a for a, b in zip(xs, xs[1:])]
    n = len(xs)
    layout = {'form': form, 'nozzle_count': n, 'positions_m': xs,
              'footprint_widths_m': widths, 'flow_factors': factors,
              'covered_length_m': covered, 'mean_spacing_m': covered / n,
              'smallest_spacing_m': min(gaps) if gaps else covered,
              'largest_spacing_m': max(gaps) if gaps else covered,
              'blocks': blocks, 'spacing_runs': runs,
              'words': layout_words(form, blocks, runs, n),
              'normalisation': LAYOUT_NORMALISATION}
    return entered, layout


def layout_words(form, blocks, runs, n):
    """"18 at 26 mm, 22 at 35 mm" (blocks), or the runs of equal gaps of entered positions."""
    if form == 'blocks':
        return ', '.join(f'{b["count"]} at {b["spacing_m"] * 1e3:.4g} mm' for b in blocks)
    return (f'{n} nozzles at entered positions: ' + ', '.join(
        f'{r["count"]} gaps of {r["spacing_m"] * 1e3:.4g} mm' for r in runs))


def layout_object(layout):
    """The ``roll_thermal.SprayLayout`` of a validated ``layout`` (None: None)."""
    if layout is None:
        return None
    return rt.SprayLayout(positions_m=tuple(layout['positions_m']),
                          footprint_widths_m=tuple(layout['footprint_widths_m']),
                          flow_factors=tuple(layout['flow_factors']),
                          covered_length_m=layout['covered_length_m'],
                          groups=layout_groups(layout)).validate()


def layout_groups(layout):
    """(first index, last index, spacing, words) per block; for entered positions per run of
    equal gaps (the nozzles at both ends of the run's gaps)."""
    if layout['blocks'] is not None:
        return tuple((b['first_index'], b['first_index'] + b['count'] - 1, b['spacing_m'],
                      f'{b["count"]} at {b["spacing_m"] * 1e3:.4g} mm') for b in layout['blocks'])
    out, i = [], 0
    for r in layout['spacing_runs']:
        out.append((i, i + r['count'], r['spacing_m'],
                    f'{r["count"]} gaps of {r["spacing_m"] * 1e3:.4g} mm'))
        i += r['count']
    return tuple(out)


def check_entered_pitch(where, d, layout):
    """With a layout ``nozzle_pitch_m`` is derived (the mean spacing, for display): an entered
    value must equal it (a validated case read again carries it)."""
    v = d.get('nozzle_pitch_m')
    if v is None:
        return
    v = num(f'{where}.nozzle_pitch_m', v, positive=True)
    if abs(v - layout['mean_spacing_m']) > 1e-9 * layout['mean_spacing_m']:
        raise ValueError(f'{where}.nozzle_pitch_m is derived when the nozzles are entered by '
                         f'position or block (the mean spacing, {layout["mean_spacing_m"]:.6g} '
                         'm, for display only); leave it out')


# ============================================================================= validation
def _bool(where, value, default):
    if value is None:
        return default
    if not isinstance(value, bool):
        raise ValueError(f'{where} must be true or false (or null for the default of the role)')
    return value


def validate(sr, header, barrel_length_m, local_coupling_raw=None):
    """``width_model.spray_rows`` = null or ``{"rows": [1 to 4 rows], "provenance": text}``.
    ``header``: the validated ``spray_header`` dict; ``local_coupling_raw``: the case's raw
    ``local_coupling`` (to record whether ``event_oil_supply`` was entered)."""
    if sr is None:
        return None
    # 'event_oil_supply_entered' is derived at validation; a validated case read again keeps it
    keys(WHERE, sr, ('rows', 'provenance'), ('event_oil_supply_entered',))
    prov = sr['provenance']
    if not isinstance(prov, str) or not prov.strip():
        raise ValueError(f'{WHERE}.provenance must be a nonempty text (where the row layout '
                         'comes from, e.g. the header drawing)')
    rows_in = sr['rows']
    if not isinstance(rows_in, list) or not 1 <= len(rows_in) <= rt.SPRAY_ROWS_MAX:
        raise ValueError(f'{WHERE}.rows must be a list of 1 to {rt.SPRAY_ROWS_MAX} rows per work '
                         'roll')
    rows = []
    for r, row in enumerate(rows_in):
        where = f'{WHERE}.rows[{r}]'
        keys(where, row, ('role', 'flow_share'), ROW_KEYS + LAYOUT_INPUT_KEYS + ('side', 'layout',
                                                                              'feed'))
        role = row['role']
        if role not in ROLES:
            raise ValueError(f'{where}.role must be one of {list(ROLES)}')
        share = num(f'{where}.flow_share', row['flow_share'])
        if not 0 < share <= 1:
            raise ValueError(f'{where}.flow_share must be in (0, 1] (the row\'s fraction of the '
                             'header\'s total flow)')
        out = {'role': role, 'flow_share': share}
        for k in GEOMETRY_KEYS:
            out[k] = row.get(k)
        zc = _bool(f'{where}.zone_controlled', row.get('zone_controlled'),
                   ROLE_ZONE_CONTROLLED[role])
        so = _bool(f'{where}.stays_on_when_zone_closes', row.get('stays_on_when_zone_closes'),
                   ROLE_STAYS_ON[role])
        if zc and so:
            raise ValueError(f'{where}: a row the zone valves switch (zone_controlled true) '
                             'cannot also stay on when its zone closes '
                             '(stays_on_when_zone_closes true)')
        out['zone_controlled'], out['stays_on_when_zone_closes'] = zc, so
        t = row.get('coolant_temperature_k')
        if t is not None:
            t = num(f'{where}.coolant_temperature_k', t)
            if not COOLANT_RANGE_K[0] <= t <= COOLANT_RANGE_K[1]:
                raise ValueError(f'{where}.coolant_temperature_k must be in [200, 600] K or null '
                                 '(the case coolant)')
        out['coolant_temperature_k'] = t
        lv = row.get('nozzle_levels')
        if lv is not None:
            if not isinstance(lv, list):
                raise ValueError(f'{where}.nozzle_levels must be a list of levels in [0, 1]')
            lv = [num(f'{where}.nozzle_levels[{i}]', v, lo=0.0, hi=1.0)
                  for i, v in enumerate(lv)]
        out['nozzle_levels'] = lv
        out['blocked_nozzle_indices'] = int_list(f'{where}.blocked_nozzle_indices',
                                                 row.get('blocked_nozzle_indices') or [])
        # SPEC29 package 9: the row's own nozzle positions or blocks, and its side (each kept
        # only when entered)
        geo = {'standoff_m': row.get('standoff_m') if row.get('standoff_m') is not None
               else header['standoff_m'],
               'offset_angle_rad': row.get('offset_angle_rad')
               if row.get('offset_angle_rad') is not None else header['offset_angle_rad']}
        got = validate_layout(where, row, barrel_length_m, geo)
        if got is not None:
            entered, lay = got
            check_entered_pitch(where, row, lay)
            out.update(entered)
            out['nozzle_pitch_m'] = lay['mean_spacing_m']
            out['layout'] = lay
        # SPEC30 package 7: the row's feed (kept only when entered)
        feed = validate_feed(where, row.get('feed'))
        if feed is not None:
            if (out.get('layout') is None and header.get('layout') is not None
                    and row.get('nozzle_pitch_m') is None
                    and row.get('first_nozzle_position_m') is None):
                raise ValueError(f'{where}.feed needs the row\'s own nozzles (nozzle_positions_m, '
                                 'blocks or nozzle_pitch_m): the row takes the header\'s layout')
            out['layout'] = feed_layout(where, row, out.get('layout'),
                                        row.get('nozzle_pitch_m') or header['nozzle_pitch_m'],
                                        row.get('first_nozzle_position_m'), barrel_length_m, geo,
                                        feed)
            out['feed'] = feed
        side = validate_side(where, row.get('side'))
        if side is not None:
            out['side'] = side
        try:
            hdr = row_header(out, header)
            count = len(hdr.nozzle_positions(barrel_length_m))
        except ValueError as exc:
            raise ValueError(f'{where}: {exc}') from None
        if lv is not None and len(lv) != count:
            raise ValueError(f'{where}.nozzle_levels needs one level per nozzle of the row '
                             f'({count}), got {len(lv)}')
        for i in out['blocked_nozzle_indices']:
            if i >= count:
                raise ValueError(f'{where}.blocked_nozzle_indices: nozzle index {i} out of range '
                                 f'(row {r} has {count} nozzles)')
        rows.append(out)
    total = math.fsum(r['flow_share'] for r in rows)
    if abs(total - 1.0) > rt.SPRAY_ROWS_SHARE_TOL:
        raise ValueError(f'{WHERE}.rows: the flow shares must sum to 1 within '
                         f'{rt.SPRAY_ROWS_SHARE_TOL:g} (they sum to {total:.10g})')
    entered = sr.get('event_oil_supply_entered')
    if entered is None:
        entered = isinstance(local_coupling_raw, dict) and \
            local_coupling_raw.get('event_oil_supply') is not None
    elif not isinstance(entered, bool):
        raise ValueError(f'{WHERE}.event_oil_supply_entered is derived at validation: true or '
                         'false')
    return {'rows': rows, 'provenance': prov, 'event_oil_supply_entered': entered}


def row_header(row, header):
    """``roll_thermal.SprayHeader`` of one validated row: its own geometry where entered, else
    the header's; the coefficients are the header's (the header total; not read per row).
    SPEC29 package 9: the row's own layout where entered; a row that enters no spacing of its
    own (no layout, no pitch, no first position) takes the header's layout where it has one."""
    def pick(k, default=None):
        v = row.get(k)
        return header.get(k, default) if v is None else v
    opts = {}
    for k in ('footprint_profile', 'footprint_width_m', 'htc_flow_exponent'):
        v = pick(k)
        if v is not None:
            opts[k] = v
    lay = row.get('layout')
    if lay is None and header.get('layout') is not None and row.get('nozzle_pitch_m') is None \
            and row.get('first_nozzle_position_m') is None:
        lay = header['layout']
    if lay is not None:
        opts['layout'] = layout_object(lay)
    first = row.get('first_nozzle_position_m')
    return rt.SprayHeader(nozzle_pitch_m=pick('nozzle_pitch_m'), standoff_m=pick('standoff_m'),
                          spray_angle_rad=pick('spray_angle_rad'),
                          offset_angle_rad=pick('offset_angle_rad'),
                          spray_mean_htc_w_m2k=header['spray_mean_htc_w_m2k'],
                          background_htc_w_m2k=header['background_htc_w_m2k'],
                          first_nozzle_position_m=first, **opts).validate()


def flat_refs(where, rows_layout, row, indices):
    """Flat indices of ``indices`` of row ``row`` (``row`` None: a single-row header or a
    header of one row). Refuses an index beyond the row with the row named."""
    if rows_layout is None:
        if row is not None:
            raise ValueError(f'{where}.row needs width_model.spray_rows (a header of rows)')
        return list(indices)
    counts, offsets = rows_layout['counts'], rows_layout['offsets']
    if row is None:
        if len(counts) != 1:
            raise ValueError(f'{where}.row is needed: the header has {len(counts)} rows '
                             '(width_model.spray_rows)')
        row = 0
    if isinstance(row, bool) or not isinstance(row, int) or not 0 <= row < len(counts):
        raise ValueError(f'{where}.row must be a row index in [0, {len(counts) - 1}]')
    for i in indices:
        if i >= counts[row]:
            raise ValueError(f'{where}: nozzle index {i} out of range (row {row} has '
                             f'{counts[row]} nozzles)')
    return [offsets[row] + i for i in indices]


def layout(sr, header, barrel_length_m):
    """Counts, offsets, row headers and flat level and role sets of a validated header of rows
    (None for a single-row header)."""
    if sr is None:
        return None
    hdrs = [row_header(r, header) for r in sr['rows']]
    counts = [len(h.nozzle_positions(barrel_length_m)) for h in hdrs]
    offsets = [sum(counts[:r]) for r in range(len(counts))]
    levels, zone, stays, row_of = [], set(), set(), []
    for r, (row, n) in enumerate(zip(sr['rows'], counts)):
        lv = list(row['nozzle_levels']) if row['nozzle_levels'] is not None else [1.0] * n
        for i in row['blocked_nozzle_indices']:
            lv[i] = 0.0
        levels += lv
        flat = range(offsets[r], offsets[r] + n)
        if row['zone_controlled']:
            zone |= set(flat)
        if row['stays_on_when_zone_closes']:
            stays |= set(flat)
        row_of += [(r, i) for i in range(n)]
    return {'headers': hdrs, 'counts': counts, 'offsets': offsets, 'levels': levels,
            'zone_flat': zone, 'stays_flat': stays, 'row_of': row_of}


def thermal_rows(sr, lay):
    """The ``rows`` argument of ``roll_thermal`` (header, share, coolant or None)."""
    return [(h, r['flow_share'], r['coolant_temperature_k'])
            for h, r in zip(lay['headers'], sr['rows'])]


# ============================================================================= oil supply
def oil_supply_choice(sr, lay, rows_rt, mode, z_cells, a0, a1):
    """Which oil-supply bound the header chooses (L-FRIC-10). ``mode``: the case's
    ``event_oil_supply`` (validated, default ``held``); ``z_cells``: the thermal cell centres;
    ``a0, a1``: the strip. Returns ``{'event_oil_supply', 'chosen_by', 'basis', ...}``;
    ``chosen_by`` is ``'entered'``, ``'header'`` or None (both bounds stay open)."""
    stays = [r for r, row in enumerate(sr['rows']) if row['stays_on_when_zone_closes']]
    out = {'event_oil_supply': mode, 'rows_that_stay_on': stays}
    if sr['event_oil_supply_entered']:
        out.update(chosen_by='entered', basis='entered (width_model.local_coupling.'
                                              'event_oil_supply); it keeps precedence')
        return out
    if not stays:
        out.update(chosen_by=None, basis=(
            'no row stays on when a zone closes: whether oil keeps arriving on a closed lane '
            'is not known, so both bounds are reported (as for a single-row header)'))
        return out
    sub = [rows_rt[r] for r in stays]
    tot = math.fsum(s for _, s, _ in sub)
    sub = [(h, s / tot, t) for h, s, t in sub]
    lv = []
    for r in stays:
        o, n = lay['offsets'][r], lay['counts'][r]
        lv += lay['levels'][o:o + n]
    flow = rt.rows_flow_profile(sub, z_cells, lv)
    dry = [z for z, f in zip(z_cells, flow) if a0 <= z <= a1 and f <= 0.0]
    if dry:
        out.update(chosen_by=None, basis=(
            f'the rows that stay on leave {len(dry)} strip cells without liquid (from '
            f'{min(dry):.4g} m to {max(dry):.4g} m on the barrel): they do not cover the strip '
            'width, so both bounds are reported; a zone that closes over those cells starves '
            'its lane in the bound with the supply following the valves'))
        return out
    out.update(event_oil_supply='follows_valves', chosen_by='header', basis=ROWS_BASIS)
    return out


def event_choice(choice, stays_flat, start_levels, levels_during):
    """The header's choice for one event: None (both bounds open) when no choice was made or the
    event switches a nozzle of a row that stays on; else the choice dict."""
    if choice is None or choice.get('chosen_by') is None:
        return None
    if choice['chosen_by'] == 'header' and any(
            any(lv[i] != start_levels[i] for i in stays_flat) for lv in levels_during):
        return None
    return choice


# ============================================================================= results
def _mean(vals):
    return math.fsum(vals) / len(vals) if vals else None


def steady_rows_block(sr, th, actual, healthy):
    """``width.thermal_steady.rows``: per row the role, share, settings and its cooling weight
    over the strip (actual and healthy levels), its coolant temperature and the heat it removes;
    the header's choice of the oil-supply bound."""
    if sr is None:
        return not_supplied('width_model.spray_rows is null or absent (a single-row header)')
    ra, rh = actual.get('rows') or {}, healthy.get('rows') or {}
    z = actual['z_m']
    a0, a1 = th.centre - th.width / 2, th.centre + th.width / 2
    inside = [j for j, x in enumerate(z) if a0 <= x <= a1]
    out_rows = []
    for r, (row, hdr) in enumerate(zip(sr['rows'], th.rows_layout['headers'])):
        blk_a, blk_h = ra['rows'][r], rh['rows'][r]
        wa = [blk_a['weight_profile'][j] for j in inside]
        wh = [blk_h['weight_profile'][j] for j in inside]
        out_rows.append({
            'index': r, 'role': row['role'], 'flow_share': row['flow_share'],
            'zone_controlled': row['zone_controlled'],
            'stays_on_when_zone_closes': row['stays_on_when_zone_closes'],
            'coolant_temperature_k': blk_a['coolant_temperature_used_k'],
            'coolant_temperature_entered': row['coolant_temperature_k'] is not None,
            'nozzle_count': blk_a['nozzle_count'], 'first_flat_index': blk_a['first_flat_index'],
            'nozzle_pitch_m': hdr.nozzle_pitch_m,
            # SPEC29 package 9: only when entered
            **({'layout_words': row['layout']['words']} if row.get('layout') is not None
               else {}),
            **({'side': row['side']} if row.get('side') is not None else {}),
            'effective_footprint_width_m': hdr.effective_footprint_width_m,
            'footprint_profile': hdr.footprint_profile,
            'htc_flow_exponent': hdr.htc_flow_exponent,
            'nozzle_positions_m': blk_a['nozzle_positions_m'],
            'nozzle_levels': blk_a['nozzle_levels'],
            'mean_weight_over_strip': _mean(wa), 'min_weight_over_strip': min(wa) if wa else None,
            'healthy_mean_weight_over_strip': _mean(wh),
            'heat_out_w': blk_a.get('heat_out_w')})
    comb = [actual['spray_weight'][j] for j in inside]
    return {'status': 'COMPUTED', 'not_supplied': False, 'provenance': sr['provenance'],
            'rows': out_rows, 'header_mean_weight_over_strip': _mean(comb),
            'header_min_weight_over_strip': min(comb) if comb else None,
            'background_heat_out_w': ra.get('background_heat_out_w'),
            'oil_supply_bound': dict(th.oil_choice) if th.oil_choice is not None else None,
            'frame': rt.ROWS_FRAME,
            'basis': {'weight': 'h = h_bg + h_spray*sum_r share_r*weight_r(z), weight_r the '
                                'row\'s own weight_profile (level**n) [derived in SPEC23]',
                      'coolant': 'h_bg*(T - T_c) + sum_r h_spray*share_r*weight_r*(T - T_r): a '
                                 'row hotter than the roll heats it [derived in SPEC23]',
                      'liquid': 'sum_r share_r*flow_r(z), linear in each row\'s level',
                      'roles': ROLES_TABLE},
            'limitations': list(LIMITATIONS)}


def layout_rows(sr, th):
    """The rows for the spray-bar drawing (``width.spray_layout``-style dict entries)."""
    if sr is None:
        return None
    lay = th.rows_layout
    out = []
    for r, (row, hdr) in enumerate(zip(sr['rows'], lay['headers'])):
        o, n = lay['offsets'][r], lay['counts'][r]
        out.append({'index': r, 'role': row['role'], 'flow_share': row['flow_share'],
                    'zone_controlled': row['zone_controlled'],
                    'stays_on_when_zone_closes': row['stays_on_when_zone_closes'],
                    'coolant_temperature_k': row['coolant_temperature_k'],
                    'nozzle_positions_m': list(th.positions[o:o + n]),
                    'nozzle_levels': list(th.levels[o:o + n]),
                    'nozzle_pitch_m': hdr.nozzle_pitch_m,
                    'effective_footprint_width_m': hdr.effective_footprint_width_m,
                    'first_flat_index': o,
                    # SPEC29 package 9: only when entered
                    **({'layout_words': row['layout']['words']}
                       if row.get('layout') is not None else {}),
                    **({'side': row['side']} if row.get('side') is not None else {})})
    return out


# ============================================================================= SPEC29 package 10
# Typical spray headers per mill class (spray-headers-by-product.md, SH §8.2, §1.3, §5). Each
# value is tagged: 'published' with its source id and read level as the note prints it, or
# 'assumed' with the reason. Offered as a starting point, never a default (H7, SPEC25 L20): no
# function of the engine reads them; a case gets them only when someone copies the fragment in.
# The spray coefficient is not part of a typical header (its basis problem is unchanged,
# SH §8.2; L-HEAT-03): the fragment leaves spray_mean_htc_w_m2k and background_htc_w_m2k out.
TYPICAL_PROVENANCE = "typical header from the literature (SPEC29), not your mill's"
TYPICAL_CLASSES = ('foil_mill', 'foil_mill_fine_edges', 'four_high_cold', 'six_high_cold',
                   'can_stock_mixed')
TYPICAL_ROW_OPTIONS = ('one_selective', 'basic_and_selective')


def _pub(value, source, level, note=''):
    return {'value': value, 'tag': 'published', 'source': source, 'read_level': level,
            'note': note}


def _ass(value, note):
    return {'value': value, 'tag': 'assumed', 'source': None, 'read_level': None, 'note': note}


_FAN = _pub(math.radians(30), 'SN5', 'VP', 'fan angle 30°, a catalogue step (20, 30, 45, 60°)')
_TWIST = _pub(math.radians(15), 'SN5', 'VP', 'twist 15° built into the nozzle')
_STANDOFF = _ass(0.13, 'nozzle to roll 0.13 m: no foil or aluminium cold mill publishes it; set so '
                       'that the footprint is about 1.3 spacings of 52 mm (SH §8.2)')
_PITCH_FOIL = _pub(0.052, 'SN6', 'VP', '52 mm zones (valve maker)')
_FLOW_FOIL = _ass(10 / 60000, '10 l/min per nozzle: no flow per nozzle is published for a foil '
                              'mill; inside the published 3 to 31.6 l/min (SH §8.2)')
_ENTRY_FOIL = _pub('entry', 'SH-2', 'FT', 'the positioning frame stands on the strip entry side')
TYPICAL_HEADERS = {
    'foil_mill': {
        'label': 'foil mill, one selective row at 52 mm',
        'rows': {'one_selective': _pub('one selective row', 'SN2', 'FT'),
                 'basic_and_selective': _pub([0.25, 0.75], 'SN2', 'FT',
                                             'option: basic 25 % and selective 75 % of the flow')},
        'nozzle_pitch_m': _PITCH_FOIL, 'spray_angle_rad': _FAN, 'offset_angle_rad': _TWIST,
        'standoff_m': _STANDOFF, 'side': _ENTRY_FOIL, 'flow_per_nozzle_m3_s': _FLOW_FOIL,
        'note': 'general foil-mill practice, not specific to a product (SH §1.3 finding 6)'},
    'foil_mill_fine_edges': {
        'label': 'foil mill, 26 mm at both edges and 52 mm in the body',
        'rows': {'one_selective': _pub('one selective row', 'SN2', 'FT'),
                 'basic_and_selective': _pub([0.25, 0.75], 'SN2', 'FT',
                                             'option: basic 25 % and selective 75 % of the flow')},
        'edge_spacing_m': _pub(0.026, 'SH-3', 'EX', '26 mm at the edges, 52 mm in the centre '
                                                    '(also SN6 VP)'),
        'nozzle_pitch_m': _PITCH_FOIL, 'spray_angle_rad': _FAN, 'offset_angle_rad': _TWIST,
        'standoff_m': _STANDOFF, 'side': _ENTRY_FOIL, 'flow_per_nozzle_m3_s': _FLOW_FOIL,
        'edge_nozzles_per_side': _ass(6, 'no foil mill\'s count of edge nozzles is published '
                                         '(SH §2.1); a parameter: enter your own'),
        'note': 'every published mixed layout has the fine nozzles at both edges (SH §1.3 '
                'finding 1); general foil-mill practice, not a plant\'s'},
    'four_high_cold': {
        'label': 'single-stand four-high cold mill, two selective rows at 52 mm',
        'rows': {'two_selective': _pub([0.5, 0.5], 'SN14', 'FT', 'two rows per work roll, equal '
                                                                 'share')},
        'nozzle_pitch_m': _pub(0.052, 'SN14', 'FT', '34 nozzles per row at 52 mm on an 1800 mm '
                                                    'mill'),
        'spray_angle_rad': _FAN, 'offset_angle_rad': _TWIST, 'standoff_m': _STANDOFF,
        'side': _pub('entry', 'SN14', 'FT', 'entry side only'),
        'flow_per_nozzle_m3_s': _pub(31.6 / 60000, 'SN14', 'FT', '31.6 l/min per nozzle'),
        'pressure_pa': _pub(5e5, 'SN14', 'FT', '5 bar'),
        'note': 'fan, twist and distance are not published for this class: the foil-mill values '
                'are used, tagged as above'},
    'six_high_cold': {
        'label': 'six-high cold mill, two selective work-roll rows',
        'rows': {'two_selective': _pub([0.5, 0.5], 'SH-4', 'FT', 'two work-roll rows (20 per '
                                                                 'row); equal share assumed')},
        'nozzle_pitch_m': _ass(0.052, 'the spacing is not published (20 nozzles per row without '
                                      'the spacing, SH-4 FT); 52 mm as the other classes'),
        'spray_angle_rad': _FAN, 'offset_angle_rad': _TWIST, 'standoff_m': _STANDOFF,
        'side': _ass(None, 'not set: entry side [SH-5 VP] and entry and exit [SN24 EX] '
                           'disagree'),
        'flow_per_nozzle_m3_s': _pub(30 / 60000, 'SH-4', 'FT', '30 l/min per nozzle'),
        'note': 'the intermediate-roll row of the published beam is outside a four-high model and '
                'is left out'},
    'can_stock_mixed': {
        'label': 'can-stock cold mill, 25 × 26 mm, 16 × 52 mm, 25 × 26 mm',
        'rows': {'one_selective': _ass('one row', 'the rows are not stated in SH-1 EX')},
        'blocks': _pub([{'count': 25, 'spacing_m': 0.026}, {'count': 16, 'spacing_m': 0.052},
                        {'count': 25, 'spacing_m': 0.026}], 'SH-1', 'EX',
                       '66 zones one to one with the shape roll; 3104 at 1790 mm width'),
        'spray_angle_rad': _FAN, 'offset_angle_rad': _TWIST, 'standoff_m': _STANDOFF,
        'side': _ass(None, 'not published for can stock'),
        'note': ('a can-stock cold mill (tandem or single stand not stated): outside the '
                 'single-stand screen, an example of a published mixed header')},
}
CAN_STOCK_COVERED_M = 2.132         # 50 x 26 + 16 x 52 mm [computed, SH §5]


def _tagged(entry):
    return {k: entry[k] for k in ('value', 'tag', 'source', 'read_level', 'note')}


def typical_header(mill_class, barrel_length_m, *, rows=None, edge_nozzles_per_side=None):
    """A typical spray header of ``mill_class`` (``TYPICAL_CLASSES``) for a barrel of
    ``barrel_length_m``: ``{'width_model': {'spray_header': ..., 'spray_rows': ...},
    'values': {key: tagged value}, 'provenance', 'label', 'note', 'left_out'}``. The fragment
    has no spray coefficient (enter yours); the flow per nozzle and the pressure are tagged
    values, not keys of the header. ``rows`` picks a row option of the class; foil classes take
    ``'basic_and_selective'``. ``edge_nozzles_per_side`` (fine edges only) replaces the assumed
    count. Refuses a barrel shorter than the header."""
    if mill_class not in TYPICAL_HEADERS:
        raise ValueError(f'mill_class must be one of {list(TYPICAL_CLASSES)}')
    length = num('barrel_length_m', barrel_length_m, positive=True, hi=10.0)
    t = TYPICAL_HEADERS[mill_class]
    options = list(t['rows'])
    choice = options[0] if rows is None else rows
    if choice not in t['rows']:
        raise ValueError(f'rows must be one of {options} for {mill_class}')
    values = {k: _tagged(v) for k, v in t.items() if isinstance(v, dict) and 'tag' in v}
    values['rows'] = _tagged(t['rows'][choice])
    header = {'standoff_m': t['standoff_m']['value'],
              'spray_angle_rad': t['spray_angle_rad']['value'],
              'offset_angle_rad': t['offset_angle_rad']['value']}
    if mill_class == 'foil_mill_fine_edges':
        n_edge = t['edge_nozzles_per_side']['value']
        if edge_nozzles_per_side is not None:
            if isinstance(edge_nozzles_per_side, bool) or not isinstance(
                    edge_nozzles_per_side, int) or edge_nozzles_per_side < 1:
                raise ValueError('edge_nozzles_per_side must be a whole number >= 1')
            n_edge = edge_nozzles_per_side
            values['edge_nozzles_per_side'] = {
                'value': n_edge, 'tag': 'entered', 'source': None, 'read_level': None,
                'note': 'entered with the typical header'}
        fine, body = t['edge_spacing_m']['value'], t['nozzle_pitch_m']['value']
        n_body = int(math.floor((length - 2 * n_edge * fine) / body + 1e-9))
        if n_body < 1:
            raise ValueError(f'the barrel ({length:g} m) is shorter than {n_edge} edge nozzles of '
                             f'{fine * 1e3:g} mm at each side and one body nozzle of '
                             f'{body * 1e3:g} mm')
        header['blocks'] = [{'count': n_edge, 'spacing_m': fine},
                            {'count': n_body, 'spacing_m': body},
                            {'count': n_edge, 'spacing_m': fine}]
        values['blocks'] = {'value': copy.deepcopy(header['blocks']), 'tag': 'derived',
                            'source': None, 'read_level': None,
                            'note': 'edge blocks as tagged; the body fills the barrel '
                                    '(floor of what is left over 52 mm)'}
    elif mill_class == 'can_stock_mixed':
        if length < CAN_STOCK_COVERED_M - 1e-12:
            raise ValueError(f'the published can-stock header covers {CAN_STOCK_COVERED_M:g} m; '
                             f'the barrel ({length:g} m) is shorter')
        header['blocks'] = copy.deepcopy(t['blocks']['value'])
    else:
        pitch = t['nozzle_pitch_m']['value']
        if length < pitch:
            raise ValueError(f'the barrel ({length:g} m) is shorter than one spacing of '
                             f'{pitch * 1e3:g} mm')
        header['nozzle_pitch_m'] = pitch
    if t['side']['value'] is not None:
        header['side'] = t['side']['value']
    shares = t['rows'][choice]['value']
    roles = {'basic_and_selective': ('basic', 'selective')}.get(choice, ('selective',) * 2)
    spray_rows = None
    if isinstance(shares, list):
        spray_rows = {'provenance': TYPICAL_PROVENANCE,
                      'rows': [{'role': r, 'flow_share': s} for r, s in zip(roles, shares)]}
    return {'mill_class': mill_class, 'label': t['label'], 'provenance': TYPICAL_PROVENANCE,
            'note': t['note'], 'row_option': choice, 'row_options': options,
            'width_model': {'spray_header': header, 'spray_rows': spray_rows},
            'values': values,
            'left_out': ['spray_mean_htc_w_m2k and background_htc_w_m2k: the spray coefficient '
                         'is not part of a typical header (its basis problem is unchanged, '
                         'L-HEAT-03); enter your own',
                         'flow_per_nozzle_m3_s and pressure_pa are tagged values, not keys of the '
                         'header (the flow per nozzle enters as width_model.local_coupling.'
                         'oil_flow_per_nozzle_m3_s where the local coupling is used)']}
