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
        keys(where, row, ('role', 'flow_share'), ROW_KEYS + LAYOUT_INPUT_KEYS + ('side', 'layout'))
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
