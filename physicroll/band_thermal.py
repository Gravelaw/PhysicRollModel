"""SPEC14 Part 3: sensitivity of the cooling-stripe result to the heat partition and the spray
coefficient (``width.thermal_sensitivity``).

The tool's cooling-stripe statements rest on two supplied inputs that the literature does not
pin down: the strip share of the bite heat (the battery demo used 0.84; the only measured
foil-mill partition gives 0.11-0.33 to the strip [PT-T16, abstract only, a net balance]) and the
spray heat-transfer coefficient (simulated 2.5-4.3 kW/m2K for kerosene on a work roll [PT-T18];
about 5-13 kW/m2K computed from a plate test [PT-T19]). This block re-evaluates the planted
stripe across those values.

Linearity relied on (stated in the result): for a fixed spray coefficient the roll thermal
model is linear in the heat entering the roll, with the coolant temperature as the zero of the
radius growth, so the stripe (actual header minus healthy header) and every event history scale
exactly with the roll heat share per roll; this is checked in the block by one direct solve.
The onset heights depend only on the stripe's shape, not on its height. A different spray
coefficient changes the shape and is solved again (steady state, onsets and event transients),
which costs a few seconds, so the spray-coefficient rows are computed only with
``model_options.thermal_sensitivity: "full"``; the default ``"partition"`` gives the heat-partition
rows at the case spray coefficient (the case's own onsets reused). The flatness states are recomputed for
every combination (they are not linear). Pass-heating strip temperature rises scale with the
strip share (``bite_tribology.pass_heating``: strip heat = share x bite heat).
"""
import math
from dataclasses import replace

from . import band_products as bp
from .band_process import use_computed_heat_partition
from .band_width import STRIPE_THRESHOLD_M, is_case_pass
from . import exit_temperature as etl
from . import reject_register
from . import roll_thermal as rt

MODES = ('off', 'partition', 'full')
DEFAULT_MODE = 'partition'     # cheap: heat-partition rows at the case spray coefficient
MEASURED_STRIP_SHARES = (0.33, 0.11)        # PT-T16 measured range, high and low
PREVIOUS_DEMO_STRIP_SHARE = 0.84            # the demos' value before SPEC14 (both demos)
PUBLISHED_SPRAY_HTC = ((2500.0, 'published low, simulated kerosene on a work roll [PT-T18]'),
                       (4300.0, 'published high, simulated kerosene on a work roll [PT-T18]'),
                       (13000.0, 'upper end computed from a plate test (oil 3-6 x below '
                                 'water) [PT-T19]; not a roll'))
# SPEC29 A12 fix 5: what a foil mill's own oil flow can mean, as a mean around the roll. 0.5 to
# 2 kW/m2K is the estimate for kerosene of roll_thermal; Horak et al. 2011 (Engineering Mechanics
# 18(2):81-89, oil sprays) with the demo's oil flow gives about 1.5 [D, council review of
# 2026-12-29]. The published 2.5 to 4.3 above is a mean over the sprayed patch, not the roll.
LOW_SPRAY_HTC = ((1000.0, 'low cooling: inside the range a foil mill\'s oil flow can mean '
                          '[D, oil flow]'),
                 (500.0, 'lowest cooling: lower end of the estimate for kerosene sprays [D]'))
PREVIOUS_DEMO_SPRAY_HTC = 2000.0            # the battery demo's value before SPEC14
# Allowed difference between a table row and a direct solve, as a share of the largest stripe
# height. The steady roll solution is iterated to a temperature tolerance, so a stripe (the
# difference of two such solutions) agrees between the two routes to about 1e-5 on a coarse grid
# (2.7e-5 measured on the short-roll fixture with a blocked nozzle; 5e-13 on the demos). A
# source the table does not account for misses by order one (review of Phase 3a: 58 against
# 19 um). 1e-3 separates the two.
LINEARITY_TOLERANCE = 1e-3


# ---------------------------------------------- published records beside the shares (SPEC29 p4)
# L2 G-TH-05 [L2-YIN03 FT, text copy; the nozzle table damaged]: strip exit surface temperatures
# across the width for three nozzle states on the pass of bite_tribology.
# MEASURED_FOIL_PARTITION_RECORD. A reference record, shown in the guide (section 8); it is not
# compared with width.local_state (that waits for the nozzle table, SPEC29 N.R7).
CLOSED_ZONE_RECORD = {
    'id': 'CLOSED_ZONE_RECORD',
    'source': 'L2-YIN03', 'read_level': 'FT',
    'read_note': 'text copy of the journal PDF; the nozzle table is damaged in the copy',
    'same_pass_as': 'bite_tribology.MEASURED_FOIL_PARTITION_RECORD',
    'pass': {'alloy': '3A21 (3003 type)', 'width_m': 1.010, 'entry_thickness_m': 85e-6,
             'exit_thickness_m': 45e-6, 'speed_m_s': [5.0, 6.4]},
    'measurement': ('strip exit surface temperature by infra-red at five points across the '
                    '1010 mm width, three nozzle states, two coils each'),
    'open_or_even_c': [[85.0, 87.0], [82.0, 83.0], [69.0, 70.0], [65.0, 67.0]],
    'open_or_even_note': ('all zone nozzles open or evenly set: four coil levels, each flat '
                          'within 2 K across the width (which coil and state each level belongs '
                          'to is not given in the research note)'),
    'closed_zone_c': [69.0, 71.0], 'beside_closed_zone_c': [61.0, 62.0],
    'difference_k': [7.0, 10.0],
    'reading': ('with the zone nozzles closed over one part of the width (state III) the strip '
                'there leaves 7 to 10 K hotter than beside it, at 85 → 45 µm and 5 to 6 m/s'),
    'lacks': ('which nozzles or rows were closed or open in each state (the table is damaged; '
              'SPEC29 N.R7)', 'the five temperatures point by point',
              'the roll surface temperature', 'the flatness or gauge that went with it'),
    'use': ('reference only; not compared with width.local_state until the nozzle table is '
            're-read (SPEC29 N.R7)')}


def published_share_record():
    """The ``published_record`` of a measured-share row of ``width.thermal_sensitivity``
    (SPEC29 package 4): where the measured high and low come from, read in full since. The
    row's own basis words are kept as they were (changing them is not additive)."""
    from .bite_tribology import MEASURED_FOIL_PARTITION_RECORD as rec
    p = rec['pass']
    return {'record': 'bite_tribology.MEASURED_FOIL_PARTITION_RECORD',
            'source': f"{rec['source']} {rec['read_level']}",
            'same_source_as': sorted(rec['same_source_as']),
            'strip_shares': list(rec['strip_shares']),
            'pass': (f"{p['alloy']}, {p['width_m'] * 1e3:.0f} mm, "
                     f"{p['entry_thickness_m'] * 1e6:.0f} → {p['exit_thickness_m'] * 1e6:.0f} µm, "
                     f"{p['speed_m_s'][0]:.1f} to {p['speed_m_s'][1]:.1f} m/s, "
                     f"{p['force_n'][0] / 1e3:.0f} to {p['force_n'][1] / 1e3:.0f} kN (kN "
                     'inferred; the table header reads MN)'),
            'reading': rec['reading'],
            'note': ('the basis words of this row ("abstract only") are kept as they were; the '
                     'full text has since been read (L-HEAT-02)')}


_STATE_WORDS = {'MANIFEST_BUCKLE': 'buckled in the mill',
                'LATENT_UNDER_TENSION': 'hidden by the strip tension',
                'BELOW_REPORTING_THRESHOLD': 'too small to report'}


def low_spray_words(rows, case_htc, low):
    """One or two plain sentences on the rows with little cooling (SPEC29 A12 fix 5), or None
    without such a row."""
    base = rows[0]
    picked = [r for r in rows[1:] if r['spray_htc_w_m2k'] in low
              and r['strip_heat_share'] == base['strip_heat_share']]
    if not picked:
        return None

    def one(r):
        s = f'{r["spray_htc_w_m2k"]:,.0f} W/(m²·K): thermal crown {r["thermal_crown_m"] * 1e6:.3g} µm'
        if r['stripe_peak_m'] is None:
            return s + ', no stripe above the detection threshold'
        return (s + f', stripe {r["stripe_peak_m"] * 1e6:.3g} µm, band '
                + _STATE_WORDS.get(r['state_in_mill'], str(r['state_in_mill'])))
    turned = any(r['state_in_mill'] != base['state_in_mill'] for r in picked)
    return ('The spray cooling of a foil mill is not well known. With the value entered, '
            + one(base) + '. With less cooling, which the oil flow of a foil mill can mean, '
            + '; '.join(one(r) for r in picked) + '.'
            + (' The verdict on the band changes over this range, so it rests on the cooling '
               'entered.' if turned else ''))


def _with_record(row, basis):
    """Add ``published_record`` to a measured-share row (SPEC29 package 4, added key)."""
    if isinstance(basis, str) and basis.startswith('measured '):
        row['published_record'] = published_share_record()
    return row


def share_to_fraction(share):
    """Strip share of the bite heat -> roll heat fraction per work roll, as the engine uses it:
    (1 - strip share) / 2 (two work rolls share the rest equally)."""
    return (1.0 - share) / 2.0


def fraction_to_share(fraction):
    return 1.0 - 2.0 * fraction


def _time_above(times, dev, thr):
    """Total time with dev > thr (linear interpolation between records)."""
    if thr is None:
        return None
    tot = 0.0
    for (t0, d0), (t1, d1) in zip(zip(times, dev), zip(times[1:], dev[1:])):
        a, b = d0 > thr, d1 > thr
        if a and b:
            tot += t1 - t0
        elif a != b and d1 != d0:
            tc = t0 + (thr - d0) / (d1 - d0) * (t1 - t0)
            tot += (t1 - tc) if b else (tc - t0)
    return tot


def _state(states):
    fb = states['with_feedback']
    return fb['state'], fb['state_after_tension_release'], fb['peak_i_units']


def _largest(steady_like, th, bw):
    z = steady_like['z_m']
    stripes = steady_like['stripes']
    if not stripes:
        return None
    return max(stripes, key=lambda s: abs(s['peak_deviation_m']))


def _variant(th, htc, bw):
    """Steady healthy / actual / deviation and the largest stripe for another spray HTC."""
    th2 = _copy_thermal(th, htc)
    healthy = th2.steady([1.0] * th2.count)
    actual = healthy if all(v == 1.0 for v in th2.levels) else th2.steady(th2.levels)
    z = actual['z_m']
    dev = [a - b for a, b in zip(actual['radius_growth_m'], healthy['radius_growth_m'])]
    idx = bw._inside(z, th2.centre, th2.width)
    stripes = bw._runs([z[i] for i in idx], [dev[i] for i in idx], bw.STRIPE_THRESHOLD_M)
    return th2, healthy, actual, {'z_m': z, 'local_deviation_m': dev, 'stripes': stripes,
                                  'thermal_crown_m': actual['thermal_crown_m']}


def _copy_thermal(th, htc):
    import copy
    th2 = copy.copy(th)
    th2.header = replace(th.header, spray_mean_htc_w_m2k=htc)
    return th2


_EV_KEYS = ('peak_deviation_m', 'manifest_threshold_m', 'released_threshold_m',
           'peak_state_with_feedback', 'peak_state_after_tension_release', 'visible_time_s',
           'visible_time_basis', 'visible_time_lower_bound_s', 'time_above_manifest_threshold_s',
           'time_above_released_threshold_s', 'band_life_s', 'band_life_lower_bound_s')


def _event_rows(ev_section, scale):
    """Per event, the event section's own metrics at this roll heat scale: scale 1 is the event
    as simulated (the section's values, unchanged), any other scale its ``scaled`` entry, both
    from ``band_width.event_metrics`` (signed, on the event's own sign)."""
    rows = []
    for e in (ev_section or {}).get('events') or []:
        if abs(scale - 1.0) <= 1e-12:
            src = e
        else:
            src = next((x for x in e.get('scaled') or [] if abs(x['scale'] - scale) <= 1e-12),
                       None)
            if src is None:
                continue
        row = {'label': e['label'], 'sign': 'HEATING' if e['peak_deviation_m'] >= 0
               else 'COOLING'}
        row.update({k: src.get(k) for k in _EV_KEYS})
        row['in_mill'] = row['peak_state_with_feedback']
        row['after_release'] = row['peak_state_after_tension_release']
        man = row['manifest_threshold_m']
        row['ratio_peak_to_in_mill_threshold'] = (
            None if not man or row['peak_deviation_m'] is None
            else abs(row['peak_deviation_m']) / abs(man))
        rows.append(row)
    return rows


def share_rows(case_frac):
    """(share, basis) rows: the case value, the measured high and low, the demos' former value."""
    shares = [(fraction_to_share(case_frac), 'case value')]
    for s, why in ((MEASURED_STRIP_SHARES[0], 'measured high [PT-T16, abstract only, net '
                    'balance]'), (MEASURED_STRIP_SHARES[1], 'measured low [PT-T16, abstract '
                                  'only, net balance]'),
                   (PREVIOUS_DEMO_STRIP_SHARE, 'the demos\' value before SPEC14')):
        if all(abs(s - x) > 1e-9 for x, _ in shares):
            shares.append((s, why))
    return shares


def independent_sources(th):
    """The terms of the roll thermal problem of ``th`` (a ``band_width._Thermal``) that do not
    scale with the bite heat, as ``[{'source', 'text'}]`` (empty: the stripe, the crown and
    every event history are proportional to the roll heat share).

    The problem is written in the excess over the coolant temperature, which is also the zero
    of the radius growth (``_Thermal`` passes no ``reference_temperature_k``) and the start of
    every transient of the block (the steady states it starts from are themselves solutions of
    the same problem). Term by term (``roll_thermal._Problem``): the bite flux is the share
    times the bite heat; the mantle and background exchange are with the coolant (zero
    excess); a surface heater adds a flux of its own (``SURFACE_HEATERS``); the end exchange
    is with the end temperature, which is a source only where it differs from the coolant
    (``END_EXCHANGE_AT_ITS_OWN_TEMPERATURE``); a spray row with its own coolant temperature
    exchanges with that temperature (``SPRAY_ROWS_AT_OWN_COOLANT_TEMPERATURE``). Every
    segment of the block carries the case coolant temperature. The surface-cycle layer
    (``roll_skin``, with its backup-roll arc) is not used by the table or the events."""
    out = []
    tc = th.w['coolant_temperature_k']
    ends = th.ends
    if ends is not None:
        power = math.fsum(h['power_w'] for h in ends.heater_list)
        if power > 0.0:
            out.append({'source': 'SURFACE_HEATERS',
                        'text': f'roll surface heaters ({power:.4g} W into the roll)'})
        te = ends.end_temperature_k
        if any(h > 0.0 for h in ends.end_htc_pair) and te is not None and float(te) != tc:
            out.append({'source': 'END_EXCHANGE_AT_ITS_OWN_TEMPERATURE',
                        'text': f'heat exchange at the barrel ends with {float(te):.4g} K '
                                f'(coolant {tc:.4g} K)'})
    if th.rows is not None:
        own = [t for _, _, t in th.rows if t is not None and t != tc]
        if own:
            out.append({'source': 'SPRAY_ROWS_AT_OWN_COOLANT_TEMPERATURE',
                        'text': 'spray rows at their own coolant temperature ('
                                + ', '.join(f'{t:.4g} K' for t in own)
                                + f'; header coolant {tc:.4g} K)'})
    return out


def _sources_words(src):
    return '; '.join(s['text'] for s in src)


def zero_bite_parts(th):
    """The part of the steady solution that does not depend on the bite heat (the problem of
    ``th`` with the bite heat set to zero and every other source kept): the deviation actual
    header minus healthy header and the actual header's thermal crown. Cached per spray
    coefficient on ``th`` (two steady solves)."""
    cache = th.__dict__.setdefault('_zero_bite_cache', {})
    key = (th.header.spray_mean_htc_w_m2k, tuple(th.levels))
    if key not in cache:
        import copy
        t0 = copy.copy(th)
        t0.bite_heat = 0.0
        healthy = t0.steady([1.0] * t0.count)
        actual = healthy if all(v == 1.0 for v in t0.levels) else t0.steady(t0.levels)
        cache[key] = {'local_deviation_m': [a - b for a, b in zip(actual['radius_growth_m'],
                                                                  healthy['radius_growth_m'])],
                      'thermal_crown_m': actual['thermal_crown_m']}
    return cache[key]


def scaled_profile(dev, k, zero=None):
    """The steady deviation at ``k`` times the case roll heat share: ``k*dev`` without an
    independent source (the floats as before), else ``V + k*(dev - V)`` with ``V`` the zero-bite
    deviation (exact: the problem is linear in its sources at a fixed spray coefficient)."""
    if zero is None:
        return [v * k for v in dev]
    return [a + k * (d - a) for a, d in zip(zero, dev)]


def event_scales(case, case_frac, th=None):
    """Roll-heat scale factors the event section must also evaluate (None: no block, or a case
    with a source that does not scale with the bite heat: the sensitivity block then runs each
    share's events directly)."""
    mode = case['model_options'].get('thermal_sensitivity', DEFAULT_MODE)
    if mode == 'off' or not case_frac or case_frac <= 0:
        return None
    if th is not None and independent_sources(th):
        return None
    return [share_to_fraction(s) / case_frac for s, _ in share_rows(case_frac)[1:]]


def thermal_shape_off_case_share(case, th, steady, bw):
    """For the gauge trend when the case heat share has no steady stripe above the detection
    threshold: the thermal stripe's isolated shape (case-share profile, window = the stripe
    extent at the first share of ``share_rows`` at which the detector finds one, as the
    partition-mode sensitivity rows use), so that per-pass onsets belong to the stripe the
    per-pass table compares with. None when the block is off or no share has a stripe."""
    mode = case['model_options'].get('thermal_sensitivity', DEFAULT_MODE)
    frac = th.fraction
    if mode == 'off' or steady is None or not frac or frac <= 0:
        return None
    z, dev = steady['z_m'], steady['local_deviation_m']
    idx = bw._inside(z, th.centre, th.width)
    zi = [z[i] for i in idx]
    # a source that does not scale with the bite heat: the profile at each share is
    # V + k*(dev - V), and its shape changes with the share (the shape at the window share)
    zero = (zero_bite_parts(th)['local_deviation_m'] if independent_sources(th) else None)
    for share, _ in share_rows(frac):
        k = share_to_fraction(share) / frac
        if zero is None:
            runs = bw._runs(zi, [dev[i] * k for i in idx], bw.STRIPE_THRESHOLD_M)
        else:
            prof = scaled_profile(dev, k, zero)
            runs = bw._runs(zi, [prof[i] for i in idx], bw.STRIPE_THRESHOLD_M)
        if runs:
            big = max(runs, key=lambda x: abs(x['peak_deviation_m']))
            return {'shape': bw._isolate(z, dev if zero is None else prof, big),
                    'window_share': share, 'position_m': big['peak_position_m']}
    return None


LINEARITY_ROUNDING_LEVEL = 1e-9


def _linearity_words(lin):
    """The linearity check's difference in words. Below the rounding level the number itself is
    noise that changes with the platform's floating-point summation, so the note does not print
    it (the value stays in ``linearity_check_max_relative_difference``)."""
    if lin < LINEARITY_ROUNDING_LEVEL:
        return 'below 1e-9 (rounding level)'
    return f'{lin:.2g}'



def thermal_sensitivity(case, w, th, sp, steady, actual, events_out, bw, stripe_table=None):
    """The sensitivity block (see the module docstring). ``bw`` is ``band_width``."""
    mode = case['model_options'].get('thermal_sensitivity', DEFAULT_MODE)
    if mode == 'off':
        return bw.not_supplied('model_options.thermal_sensitivity is "off"')
    if steady is None or actual is None or th.bite_heat is None:
        return bw.not_assessable('no steady roll thermal state (bite heat not available)')
    if sp is None:
        return bw.not_assessable('no shape parameters (no bite and no shape inputs)')
    case_frac = th.fraction
    src = independent_sources(th)
    if not case_frac > 0 or not th.bite_heat > 0:
        if src:
            return bw.not_assessable(
                'the bite puts no heat into the roll (roll heat fraction per roll '
                f'{case_frac:g}, bite heat {th.bite_heat:g} W/m), so the bite\'s part of the '
                'stripe cannot be told apart from the part of the sources that do not depend '
                f'on it ({_sources_words(src)}); give a non-zero roll heat fraction to see the '
                'sensitivity')
        return bw.not_assessable(
            'the case puts no heat into the roll (roll heat fraction per roll '
            f'{case_frac:g}, bite heat {th.bite_heat:g} W/m): a zero baseline has nothing to '
            'scale; give a non-zero roll heat fraction to see the sensitivity')
    case_share = fraction_to_share(case_frac)
    case_htc = th.header.spray_mean_htc_w_m2k
    shares = share_rows(case_frac)
    scales = [share_to_fraction(s) / case_frac for s, _ in shares]
    htcs = [(case_htc, 'case value')]
    if mode == 'full':
        for h, why in PUBLISHED_SPRAY_HTC + ((PREVIOUS_DEMO_SPRAY_HTC, 'the battery demo\'s '
                                              'value before SPEC14'),):
            if all(abs(h - x) > 1e-6 for x, _ in htcs):
                htcs.append((h, why))
    # SPEC29 A12 fix 5: rows with little cooling in every mode; in the default mode at the case's
    # own heat share only and without the timed events (one more steady solve each)
    low = [(h, why) for h, why in LOW_SPRAY_HTC if h < case_htc - 1e-6]
    htcs += low
    # SPEC23 fix package (review of Phase 3a): with a source that does not scale with the bite
    # heat (heaters, end exchange at its own temperature, rows at their own coolant
    # temperature) the steady rows are V + k*(case - V), V the zero-bite solution (two more
    # steady solves per spray coefficient), and each share's events are a direct run (one
    # steady solve and one transient per share): the event metrics are not linear in the history
    zero0 = zero_bite_parts(th)['local_deviation_m'] if src else None
    # linearity check: one direct solve at the first other share, case HTC
    lin = None
    if len(shares) > 1:
        f2 = share_to_fraction(shares[1][0])
        th2 = _copy_thermal(th, case_htc)
        th2.fraction = f2
        h2 = th2.steady([1.0] * th2.count)
        a2 = h2 if all(v == 1.0 for v in th2.levels) else th2.steady(th2.levels)
        d2 = [a - b for a, b in zip(a2['radius_growth_m'], h2['radius_growth_m'])]
        k = f2 / case_frac
        ref = max(abs(v) for v in d2)
        if ref > 0:
            if zero0 is None:
                lin = max(abs(p - k * q) for p, q in zip(d2, steady['local_deviation_m'])) / ref
            else:
                pred = scaled_profile(steady['local_deviation_m'], k, zero0)
                lin = max(abs(p - q) for p, q in zip(d2, pred)) / ref
    if lin is not None and lin > LINEARITY_TOLERANCE:
        # the rows would not be what a direct solve gives: no table (lessons 2 and 12)
        return {'status': 'NOT_EVALUATED_SCALING_CHECK_FAILED', 'not_supplied': False,
                'mode': mode,
                'reason': ('the table scales the stripe with the roll heat share, and a direct '
                           f'solve at strip share {shares[1][0]:.3g} differs from the scaled '
                           f'profile by {lin:.2g} of its largest value (allowed '
                           f'{LINEARITY_TOLERANCE:g}); the rows are not shown because they '
                           'would not be what the model gives'),
                'linearity_check_max_relative_difference': lin,
                'linearity_tolerance': LINEARITY_TOLERANCE,
                'case_strip_heat_share': case_share, 'case_roll_heat_fraction_per_roll': case_frac,
                'case_spray_htc_w_m2k': case_htc,
                **({'independent_sources': src} if src else {})}
    rows, htc_info = [], []
    all_shares, all_scales = shares, scales
    for htc, hwhy in htcs:
        brief = mode != 'full' and htc != case_htc
        shares, scales = ((all_shares[:1], all_scales[:1]) if brief
                          else (all_shares, all_scales))
        if htc == case_htc:
            st, ev, th_h = steady, events_out, th
            ev_basis = ('the event section itself; other shares from its scaled entries '
                        '(band_width.event_metrics)') if w['events'] else 'no width_model.events'
        else:
            th2, _, act2, st = _variant(th, htc, bw)
            th_h = th2
            ev, ev_basis = None, ('not run for this row (thermal_sensitivity "full" runs them)'
                                  if brief and w['events'] else 'no width_model.events')
            if w['events'] and not brief:
                try:
                    ev = bw._events_section(th2, sp, act2, w['events'],
                                            scales=None if src else scales[1:])
                    ev_basis = 'event transient rerun at this spray coefficient'
                except ValueError as exc:
                    ev_basis = f'event transient failed: {exc}'
        zero = zero_bite_parts(th_h)['local_deviation_m'] if src else None
        zero_crown = zero_bite_parts(th_h)['thermal_crown_m'] if src else None
        ev_direct = {}
        if src and ev is not None:
            # each other share's events from a direct run at that share
            ev_basis = ('direct event runs at every share (sources that do not scale with the '
                        'bite heat: ' + _sources_words(src) + ')')
            for sc in scales[1:]:
                try:
                    ev_direct[sc] = _direct_events(th_h, sp, w, case_frac * sc, bw)
                except ValueError as exc:
                    ev_direct[sc] = None
                    ev_basis += f'; the run at {sc * case_frac:.3g} failed: {exc}'
        # SPEC14 review: the detector (band_width._runs) is a height threshold whose run
        # EXTENT also depends on the height, so a stripe is detected on every row's own scaled
        # profile; the position and shape are the same at every share for a fixed spray
        # coefficient
        z, dev = st['z_m'], st['local_deviation_m']
        idx = bw._inside(z, th.centre, th.width)
        zi = [z[i] for i in idx]
        info = {'spray_htc_w_m2k': htc, 'basis': hwhy, 'event_basis': ev_basis,
                'thermal_crown_at_case_share_m': st['thermal_crown_m']}
        per_row = []
        for k in scales:
            if zero is None:
                runs = bw._runs(zi, [dev[i] * k for i in idx], bw.STRIPE_THRESHOLD_M)
            else:
                pk_ = scaled_profile(dev, k, zero)
                runs = bw._runs(zi, [pk_[i] for i in idx], bw.STRIPE_THRESHOLD_M)
            per_row.append(max(runs, key=lambda x: abs(x['peak_deviation_m'])) if runs
                           else None)
        ref_i = next((i for i, x in enumerate(per_row) if x is not None), None)
        ref_on = None
        if ref_i is not None:
            ref = per_row[ref_i]
            pk_ref = abs(ref['peak_deviation_m'])
            reuse = next((t for t in (stripe_table or []) if htc == case_htc and ref_i == 0
                          and abs(t['position_m'] - ref['peak_position_m']) < 1e-12
                          and 'manifest_onset_peak_height_m' in t), None)
            if reuse is not None:      # the case's own onsets (same stripe, same window)
                ref_on = {kk: reuse[key] for kk, key in
                          (('mill', 'manifest_onset_peak_height_m'),
                           ('released', 'released_onset_peak_height_m'))}
            else:
                sd = scaled_profile(dev, scales[ref_i], zero)
                o = bw.onsets(z, bw._isolate(z, sd, ref), sp, position=ref['peak_position_m'])
                ref_on = {kk: None if o[kk] is None else o[kk] * pk_ref
                          for kk in ('mill', 'released')}
            info.update({'stripe_position_m': ref['peak_position_m'],
                         'stripe_sign': 'HOT_HIGH' if ref['peak_deviation_m'] > 0
                         else 'COLD_LOW',
                         'stripe_peak_at_case_share_m': (per_row[0]['peak_deviation_m']
                                                         if per_row[0] else None),
                         'in_mill_onset_height_m': ref_on['mill'],
                         'after_release_onset_height_m': ref_on['released'],
                         'onset_window_share': shares[ref_i][0]})
        else:
            info['largest_stripe'] = None
        htc_info.append(info)
        # the largest deviation inside the strip at the case share (unthresholded)
        peak_any = max((abs(dev[i]) for i in idx), default=0.0)
        for (share, swhy), k, s_row in zip(shares, scales, per_row):
            if zero is None:
                crown_k, largest_k = st['thermal_crown_m'] * k, peak_any * k
                ev_k = _event_rows(ev, k) if ev is not None else None
            else:
                pk_ = scaled_profile(dev, k, zero)
                crown_k = zero_crown + k * (st['thermal_crown_m'] - zero_crown)
                largest_k = max((abs(pk_[i]) for i in idx), default=0.0)
                if ev is None:
                    ev_k = None
                elif abs(k - 1.0) <= 1e-12:
                    ev_k = _event_rows(ev, 1.0)
                else:
                    ev_k = (None if ev_direct.get(k) is None
                            else _event_rows(ev_direct[k], 1.0))
            row = _with_record({'strip_heat_share': share, 'share_basis': swhy,
                   'roll_heat_fraction_per_roll': share_to_fraction(share),
                   'spray_htc_w_m2k': htc, 'spray_basis': hwhy,
                   'thermal_crown_m': crown_k,
                   'largest_deviation_in_strip_m': largest_k,
                   'events': ev_k}, swhy)
            if s_row is None:
                row.update(status='NO_STEADY_STRIPE_ABOVE_THRESHOLD', stripe_peak_m=None,
                           stripe_threshold_m=bw.STRIPE_THRESHOLD_M,
                           state_in_mill=None, state_after_tension_release=None)
            else:
                sd = scaled_profile(dev, k, zero)
                lv = bw.shape_levels(z, sd, sp)
                mill, rel, iu = _state(bw.stripe_states(lv, s_row['peak_position_m']))
                peak = abs(s_row['peak_deviation_m'])  # magnitude; the sign is in stripe_sign
                if mode == 'full' or zero is not None:
                    # a direct run isolates the stripe over its OWN extent: same onsets
                    o = bw.onsets(z, bw._isolate(z, sd, s_row), sp,
                                  position=s_row['peak_position_m'])
                    m_on = None if o['mill'] is None else o['mill'] * peak
                    r_on = None if o['released'] is None else o['released'] * peak
                    on_basis = 'this row\'s own stripe extent (as a direct run)'
                else:
                    m_on, r_on = ref_on['mill'], ref_on['released']
                    on_basis = (f'the stripe extent at strip share {shares[ref_i][0]:.3g} '
                                '(one window per spray coefficient; a direct run at another '
                                'share isolates its own extent, onsets differ by about 1 %)')
                row.update({
                    'status': 'EVALUATED', 'stripe_position_m': s_row['peak_position_m'],
                    'stripe_sign': 'HOT_HIGH' if s_row['peak_deviation_m'] > 0
                    else 'COLD_LOW', 'stripe_peak_m': peak,
                    'stripe_peak_on_diameter_m': 2 * peak,
                    'with_feedback_i_units': iu,
                    'linear_feedback_i_units': lv['linear_feedback_peak_i_units'],
                    'state_in_mill': mill, 'state_after_tension_release': rel,
                    'in_mill_onset_height_m': m_on, 'after_release_onset_height_m': r_on,
                    'onset_basis': on_basis,
                    'ratio_stripe_to_in_mill_onset': None if not m_on else peak / m_on,
                    'ratio_stripe_to_after_release_onset': None if not r_on else peak / r_on})
            rows.append(row)
    shares, scales = all_shares, all_scales
    base = rows[0]
    changed = []
    for r in rows[1:]:
        what = []
        if r['status'] != base['status']:
            what.append('steady stripe ' + ('appears above the detection threshold'
                                            if r['status'] == 'EVALUATED' else
                                            'falls below the detection threshold'))
        else:
            what += [f'steady stripe {k}' for k in ('state_in_mill',
                                                    'state_after_tension_release')
                     if r[k] != base[k]]
        for e0, e1 in zip(base['events'] or [], r['events'] or []):
            for k in ('in_mill', 'after_release'):
                if e0[k] != e1[k]:
                    what.append(f'event {e0["label"]} {k}')
        if what:
            changed.append({'strip_heat_share': r['strip_heat_share'],
                            'spray_htc_w_m2k': r['spray_htc_w_m2k'], 'changes': what})
    build = None
    if mode == 'full' and rows[0]['status'] != 'EVALUATED':
        build = {'status': 'NOT_ASSESSABLE',
                 'reason': 'no steady stripe above the detection threshold at the case share'}
    elif mode == 'full':
        try:
            build = steady_build_up(th, rows[0]['stripe_position_m'])
        except ValueError as exc:
            build = {'status': 'FAILED', 'error': str(exc)}
    pid = case['material'].get('product') or 'battery_collector_foil'
    try:
        check = bp.check_thermal(pid, strip_heat_fraction=case_share if 0 <= case_share <= 1
                                 else None, spray_htc_w_m2k=case_htc if case_htc > 0 else None)
    except ValueError as exc:
        check = [{'item': 'check_thermal', 'verdict': 'NO_PUBLISHED_RANGE', 'note': str(exc)}]
    return {
        'status': 'EVALUATED', 'not_supplied': False, 'mode': mode,
        'spray_rows_note': (None if mode == 'full' else
                            'only the rows with little cooling are computed beside the case\'s '
                            'own spray coefficient, at its own heat share: set '
                            'model_options.thermal_sensitivity to "full" for the published '
                            'coefficients at every share (a few seconds)'),
        'low_spray_words': low_spray_words(rows, case_htc, [h for h, _ in low]),
        'case_strip_heat_share': case_share, 'case_roll_heat_fraction_per_roll': case_frac,
        'case_spray_htc_w_m2k': case_htc,
        'share_conversion': 'roll heat fraction per work roll = (1 - strip share) / 2',
        'shares': [_with_record({'strip_heat_share': s,
                                 'roll_heat_fraction_per_roll': share_to_fraction(s),
                                 'basis': b}, b) for s, b in shares],
        'spray_coefficients': htc_info, 'rows': rows,
        'combinations_changing_a_state': changed,
        'steady_build_up': build,
        'linearity_check_max_relative_difference': lin,
        'linearity_note': ('stripe and event histories scaled with the roll heat share for a '
                           'fixed spray coefficient (linear roll thermal model, coolant '
                           'temperature as the zero); checked by one direct solve: maximum '
                           'relative difference ' + _linearity_words(lin) if lin is not None else
                           'linearity not checked (no stripe in the direct solve)'),
        **({'independent_sources': src, 'zero_bite_profile': _zero_bite_profile(
            th, steady, zero0, bw), 'independent_sources_note': (
            'sources that do not scale with the bite heat: ' + _sources_words(src) + '. The '
            'steady rows are the zero-bite solution V plus the share ratio times (case minus '
            'V), exact for the linear model; every other share\'s events are a direct run; '
            'onsets from each row\'s own stripe')} if src else {}),
        'literature_check_of_case_inputs': check,
        'note': ('The heat partition [PT-T16] was read as an abstract only and is a net balance '
                 '(not necessarily the split inside the bite); the spray coefficients are '
                 'simulated [PT-T18] or computed from a plate test [PT-T19]. Model '
                 'sensitivities, not plant data.')}


def _zero_bite_profile(th, steady, zero, bw):
    """Inside the strip, the case deviation and its zero-bite part at the case spray
    coefficient: the per-pass table forms a pass's stripe as ``V + s*(case - V)`` from them."""
    z, dev = steady['z_m'], steady['local_deviation_m']
    idx = bw._inside(z, th.centre, th.width)
    return {'z_m': [z[i] for i in idx], 'case_deviation_m': [dev[i] for i in idx],
            'zero_bite_deviation_m': [zero[i] for i in idx],
            'basis': 'deviation actual header minus healthy header inside the strip, at the '
                     'case heat share and with the bite heat set to zero (case spray '
                     'coefficient)'}


def _direct_events(th, sp, w, fraction, bw):
    """The event section run directly at another roll heat fraction (its own steady start)."""
    import copy
    t2 = copy.copy(th)
    t2.fraction = fraction
    act = t2.steady(t2.levels)
    return bw._events_section(t2, sp, act, w['events'])


BUILD_UP_S = 1800.0


def steady_build_up(th, x):
    """Time for the steady stripe to build up from a healthy header (case pass, case inputs):
    one transient with the case nozzle levels from the healthy steady state, monitored at the
    stripe peak; times to 50, 63, 90 and 95 % of the steady stripe."""
    healthy = th.steady([1.0] * th.count)
    actual = th.steady(th.levels)
    z = actual['z_m']
    g0 = rt._interp(z, healthy['radius_growth_m'], x)
    target = rt._interp(z, actual['radius_growth_m'], x) - g0
    step = th.numerics['time_step_s']
    times = [k * 10.0 for k in range(int(BUILD_UP_S / 10.0) + 1)]
    sim = rt.simulate(th.roll, th.header, [th.segment(th.levels, BUILD_UP_S)], initial=healthy,
                      time_step_s=step, record_times_s=times, monitor_positions_m=[x], **th.kw)
    mon = sim['monitors'][0]
    dev = [v - g0 for v in mon['radius_growth_m']]
    out = {'status': 'EVALUATED', 'stripe_position_m': x, 'steady_stripe_m': target,
           'simulated_s': BUILD_UP_S,
           'basis': 'transient from the healthy steady state with the case nozzle levels, '
                    'monitor at the stripe peak (case pass, case heat share and spray)'}
    for f in (0.5, 0.632, 0.9, 0.95):           # BUILD_UP_PERCENTAGES
        t = None
        if target:
            prev = (mon['time_s'][0], 0.0)
            for tt, d in zip(mon['time_s'], dev):
                if d / target >= f:
                    t0, f0 = prev
                    f1 = d / target
                    t = tt if f1 == f0 else t0 + (f - f0) / (f1 - f0) * (tt - t0)
                    break
                prev = (tt, d / target)
        out[f'time_to_{int(round(f * 100))}_percent_s'] = t
    out['fraction_at_end'] = dev[-1] / target if target else None
    # a percentage not reached inside the simulated horizon keeps None; say so explicitly
    out['percentages_not_reached'] = [p for p in BUILD_UP_PERCENTAGES
                                      if out[f'time_to_{p}_percent_s'] is None]
    out['not_reached_note'] = (
        None if not out['percentages_not_reached'] else
        f'{_pct_list(out["percentages_not_reached"])} not reached within the simulated '
        f'{BUILD_UP_S:.0f} s' + ('' if out['fraction_at_end'] is None else
                                 f' ({out["fraction_at_end"] * 100:.3g} % at its end)'))
    return out


BUILD_UP_PERCENTAGES = (50, 63, 90, 95)


def _pct_list(ps):
    ps = [f'{p} %' for p in ps]
    return ps[0] if len(ps) == 1 else ', '.join(ps[:-1]) + ' and ' + ps[-1]


def build_up_text(b):
    """Words for the 50 and 90 % build-up times; a percentage not reached inside the simulated
    horizon is said to be not reached (with the horizon), never formatted as a number."""
    horizon = b.get('simulated_s') or BUILD_UP_S
    reached = [(p, b.get(f'time_to_{p}_percent_s')) for p in (50, 90)]
    done = [f'to {p} % in {t:.3g} s' for p, t in reached if t is not None]
    missing = [p for p, t in reached if t is None]
    parts = []
    if done:
        parts.append('the steady stripe builds up ' + ' and '.join(done))
    if missing:
        frac = b.get('fraction_at_end')
        parts.append(('but does not reach ' if done else 'the steady stripe does not reach ')
                     + ' or '.join(f'{p} %' for p in missing)
                     + f' within the simulated {horizon:.0f} s'
                     + ('' if frac is None else f', {frac * 100:.3g} % at its end'))
    return ' '.join(parts)


def strip_rise_at_share(h, share):
    """Strip temperature rise of a pass-heating row at another strip share. The row was
    computed with ITS OWN strip fraction (``tribology.strip_heat_fraction``), which need not be
    the width model's share; rise = share x Q / (rho c h u) is linear in the share, so it is
    rescaled from the row's own fraction, or recomputed from the heat input when that is 0."""
    fs = h.get('strip_heat_fraction')
    if fs:
        return h['strip_temperature_rise_k'] * share / fs
    from .bite_tribology import ALUMINIUM_VOLUMETRIC_HEAT_CAPACITY_J_M3K as rho_c
    return share * h['bite_heat_per_width_w_m'] / (rho_c * h['exit_thickness_m']
                                                    * h['exit_speed_m_s'])


HEAT_PARTITION_FLAG = 'HEAT_PARTITION_INPUTS_INCONSISTENT'


def computed_heat_partition_beside(result):
    """SPEC18 package 9: the computed strip share of the case pass beside the supplied one and
    the measured foil-mill range (None when no computed share exists)."""
    heating = ((result.get('process') or {}).get('heating') or {})
    op = heating.get('operating') if isinstance(heating, dict) else None
    part = (op or {}).get('heat_partition') if isinstance(op, dict) else None
    if not isinstance(part, dict) or part.get('strip_heat_fraction_computed') is None:
        return None
    f_c, f_s = part['strip_heat_fraction_computed'], part['supplied_strip_heat_fraction']
    lo, hi = part['measured_strip_share_foil_mill']['range']
    return {'supplied_strip_heat_fraction': f_s, 'computed_strip_heat_fraction': f_c,
            'measured_strip_share_foil_mill': [lo, hi],
            'measured_source': part['measured_strip_share_foil_mill']['source'],
            'used': ('computed' if use_computed_heat_partition(result['inputs'].get(
                'tribology')) else 'supplied'),
            'text': (f'Strip share of the bite heat: entered {f_s:.3g}, computed {f_c:.3g} by '
                     f'the interface model (measured on a foil mill: {lo:g} to {hi:g}, '
                     'abstract only). The '
                     + ('computed' if use_computed_heat_partition(
                         result['inputs'].get('tribology')) else 'entered')
                     + ' value drives the thermal results.')}


def _computed_partition_key(result):
    c = computed_heat_partition_beside(result)
    return {} if c is None else {'computed_heat_partition': c}


def heat_partition_consistency(case):
    """None when consistent (or only one input given); else the two values and who uses which.
    The roll thermal model uses width_model.roll_heat_fraction_per_roll; pass heating uses
    tribology.strip_heat_fraction; leaving the former null derives it from the latter."""
    w, trib = case.get('width_model'), case.get('tribology')
    if not w or not trib or w.get('roll_heat_fraction_per_roll') is None:
        return None
    f_w, fs = w['roll_heat_fraction_per_roll'], trib['strip_heat_fraction']
    if abs(f_w - share_to_fraction(fs)) <= 1e-9:
        return None
    return {'flag': HEAT_PARTITION_FLAG,
            'width_model_roll_heat_fraction_per_roll': f_w,
            'width_model_strip_share_equivalent': fraction_to_share(f_w),
            'tribology_strip_heat_fraction': fs,
            'tribology_roll_heat_fraction_per_roll_equivalent': share_to_fraction(fs),
            'text': (f'The two heat-partition inputs disagree: the roll thermal model (stripes, '
                     f'crown, events) uses width_model.roll_heat_fraction_per_roll {f_w:.3g} '
                     f'(strip share {fraction_to_share(f_w):.3g}); pass heating (strip '
                     f'temperatures) uses tribology.strip_heat_fraction {fs:.3g} (roll fraction '
                     f'{share_to_fraction(fs):.3g} per roll). Neither is changed; leave '
                     'width_model.roll_heat_fraction_per_roll null to derive it from '
                     'tribology.strip_heat_fraction.')}


def attach_per_pass(result):
    """Per-pass stripe-to-onset ratio and strip exit temperature for each strip share (case
    spray coefficient), from the gauge-trend onsets and the pass-heating rows; the stripe at a
    pass is the case-pass stripe scaled by that pass's bite heat (same shape, linear model)."""
    w = result.get('width') or {}
    ts = w.get('thermal_sensitivity')
    if not isinstance(ts, dict) or ts.get('status') != 'EVALUATED':
        return
    heating = (result.get('process') or {}).get('heating') or {}
    gt = w.get('gauge_trend') or {}
    if not isinstance(heating, dict) or 'operating' not in heating or not gt.get('rows'):
        ts['per_pass'] = None
        ts['per_pass_note'] = 'no pass-heating schedule or gauge trend to combine'
        return
    op = heating['operating']
    # identity by position, never by label (review of ac2e7df): the gauge trend has one row
    # per schedule row in order (the case pass alone without a schedule), as pass heating has
    sched = list(heating.get('schedule') or [])
    if sched and len(sched) != len(gt['rows']):
        ts['per_pass'] = None
        ts['per_pass_note'] = 'gauge-trend and pass-heating rows do not match'
        return
    base_row = next((r for r in ts['rows'] if r['strip_heat_share'] == ts['case_strip_heat_share']
                     and r['spray_htc_w_m2k'] == ts['case_spray_htc_w_m2k']), None)
    if base_row is None:
        ts['per_pass'] = None
        ts['per_pass_note'] = 'no case row in the sensitivity block'
        return
    case_share = ts['case_strip_heat_share']
    # unthresholded largest deviation inside the strip at the case pass and share (the stripe
    # shape is the same at every pass and share in the linear model); a pass reports a stripe
    # only where its scaled height clears the detection threshold, as a direct run would
    peak0 = base_row.get('largest_deviation_in_strip_m') or 0.0
    thr = STRIPE_THRESHOLD_M
    # SPEC23 fix package: a source that does not scale with the bite heat; a pass's stripe is
    # V + s*(case - V) (s = share ratio x bite-heat ratio), and its shape is not the case
    # stripe's, so the gauge-trend onsets (the case stripe's shape) are not compared with it
    zbp = ts.get('zero_bite_profile') if ts.get('independent_sources') else None

    def pass_height(s_):
        return max((abs(v + s_ * (d - v)) for v, d in zip(zbp['zero_bite_deviation_m'],
                                                           zbp['case_deviation_m'])),
                   default=0.0)
    op_heat = None if op.get('rejected') else op.get('bite_heat_per_width_w_m')
    # SPEC14 review: the onsets must belong to the stripe they are compared with. With a model
    # steady stripe the gauge trend's onsets are that stripe's; with the Gaussian reference
    # stripe they are not, so the thermal stripe's own per-pass onsets (computed by the gauge
    # trend for the window the sensitivity rows use) are taken, or none
    gaussian = gt.get('reference_stripe_kind') == 'gaussian_reference'
    tso = gt.get('thermal_shape_onsets')
    if not gaussian:
        on_keys = ('manifest_onset_stripe_height_m', 'released_onset_stripe_height_m')
        shape_basis = ('the case-share steady stripe (gauge trend, its isolated shape at each '
                       'pass)')
        shape_reason = None
    elif tso:
        on_keys = ('thermal_shape_manifest_onset_height_m',
                   'thermal_shape_released_onset_height_m')
        shape_basis = ('the thermal stripe shape found at strip share '
                       f'{tso["window_strip_heat_share"]:.3g} (no stripe above the detection '
                       'threshold at the case share; gauge trend, thermal_shape_onsets)')
        shape_reason = None
    else:
        on_keys = None
        shape_basis = None
        shape_reason = ('the gauge-trend onsets are for the Gaussian reference stripe, not for '
                        'a thermal stripe shape')
    if zbp is not None:
        on_keys = None
        shape_basis = None
        shape_reason = ('with sources that do not scale with the bite heat ('
                        + _sources_words(ts['independent_sources']) + ') the stripe of a pass '
                        'has another shape than the case-pass stripe the gauge-trend onsets '
                        'belong to')
    out = []
    for j, g in enumerate(gt['rows']):
        h = sched[j] if sched else op
        reasons = []
        if g.get('rejected'):
            reasons.append(f'gauge trend: {g["rejected"]}')
        if h is not None and h.get('rejected'):
            reasons.append(f'pass heating: {h["rejected"]}')
        h_ok = h is not None and not h.get('rejected')
        heat = h.get('bite_heat_per_width_w_m') if h_ok else None
        if not op_heat:
            heat = None                           # no case-pass heat: nothing to scale
        for sh in ts['shares']:
            share = sh['strip_heat_share']
            k = share_to_fraction(share) / ts['case_roll_heat_fraction_per_roll']
            height = (None if heat is None else peak0 * k * heat / op_heat if zbp is None
                      else pass_height(k * heat / op_heat))
            stripe = height if height is not None and height > thr else None
            on = None if g.get('rejected') or on_keys is None else g.get(on_keys[0])
            ron = None if g.get('rejected') or on_keys is None else g.get(on_keys[1])
            t_exit = None
            if h_ok and h.get('strip_temperature_rise_k') is not None:
                t_exit = h['entry_temperature_k'] + strip_rise_at_share(h, share)
            row = {'label': g['label'], 'exit_thickness_m': g.get('exit_thickness_m'),
                   'strip_heat_share': share, 'bite_heat_per_width_w_m': heat,
                   'stripe_peak_m': stripe, 'scaled_largest_deviation_m': height,
                   'below_detection_threshold': height is not None and stripe is None,
                   'in_mill_onset_height_m': on, 'after_release_onset_height_m': ron,
                   'onset_shape_basis': shape_basis,
                   'ratio_stripe_to_in_mill_onset': (None if stripe is None or not on
                                                     else stripe / on),
                   'ratio_stripe_to_after_release_onset': (None if stripe is None or not ron
                                                           else stripe / ron),
                   'strip_exit_temperature_c': None if t_exit is None else t_exit - 273.15,
                   'above_battery_coil_limit_80c': (None if t_exit is None
                                                    else t_exit - 273.15 > 80.0)}
            if reasons:
                row['not_assessable_reason'] = '; '.join(reasons)
            elif shape_reason and stripe is not None:
                row['not_assessable_reason'] = shape_reason
            out.append(row)
    ts['per_pass'] = out
    own = [r for r in out if r['strip_heat_share'] == case_share]
    man = [r['label'].split()[0] for r in own if (r['ratio_stripe_to_in_mill_onset'] or 0) >= 1]
    lat = [r['label'].split()[0] for r in own if r['ratio_stripe_to_in_mill_onset'] is not None
           and r['ratio_stripe_to_in_mill_onset'] < 1]
    below = [r['label'].split()[0] for r in own if r['below_detection_threshold']]
    na = [r['label'].split()[0] for r in own if r.get('not_assessable_reason')]
    held = (f'the case-pass stripe ({peak0 * 1e6:.3g} um)' if not gaussian else
            f'a {gt.get("reference_stripe_peak_m", 0.0) * 1e6:.3g} um Gaussian reference stripe '
            '(no steady stripe above the detection threshold at the case heat share)')
    if gaussian and tso:
        onset_words = (' The onsets compared are those of the thermal stripe shape (window at '
                       f'strip share {tso["window_strip_heat_share"]:.3g}), not of the Gaussian '
                       'reference stripe.')
    elif gaussian:
        onset_words = (' No ratio is given: ' + shape_reason + ' (no thermal stripe above the '
                       'detection threshold at any heat share of the case pass).')
    else:
        onset_words = ''
    if zbp is not None:
        onset_words = (' The stripe heights include the part of the sources that do not depend '
                       'on the bite heat; no ratio to an onset is given: ' + shape_reason + '.')
    ts['per_pass_text'] = (
        f'Two questions, two answers. The gauge trend holds {held} unchanged on every pass. '
        'The stripe each pass would itself '
        + ('produce scales with that pass\'s bite heat' if zbp is None else
           'produce changes with that pass\'s bite heat') + ' (same spray, same nozzle, steady state; the '
        'roll needs minutes to reach it, radial time constant about 4-7 min computed for a '
        '260 mm roll [PT-T25]): at the case heat share '
        + '; '.join(x for x in (
            f'it would buckle in the mill on {", ".join(man)}' if man else '',
            f'it would stay latent on {", ".join(lat)}' if lat else '',
            f'no stripe above the detection threshold on {", ".join(below)}' if below else '',
            f'not assessable on {", ".join(na)}' if na else '') if x)
        + ('' if (man or lat or below or na) else 'no pass to assess') + '.' + onset_words)
    ts['per_pass_onset_shape_basis'] = shape_basis
    if shape_reason:
        ts['per_pass_onsets_not_given_reason'] = shape_reason
    # beside the gauge-trend text (which band_diagnosis may rebuild for credibility)
    gt['own_stripe_text'] = ('The text above holds '
                             + ('the case-pass stripe' if not gaussian
                                else 'the Gaussian reference stripe') + ' on every pass. '
                             + ts['per_pass_text'].split('. ', 2)[-1]
                             + ' (width.thermal_sensitivity.per_pass)')
    ts['per_pass_note'] = ((
        ('Stripe at a pass = the case-pass stripe x (that pass\'s bite heat / the case pass\'s) x '
         '(roll share / case roll share), at the case spray coefficient (linear model, same '
         'stripe shape); onsets from the gauge trend '
         + ('(the case stripe\'s shape at each pass)' if not gaussian
            else 'for ' + shape_basis if shape_basis
            else '(none: ' + shape_reason + ')') + '. ') if zbp is None else (
        'Stripe at a pass = the largest deviation inside the strip of V + s x (case - V), V the '
        'zero-bite deviation and s = (that pass\'s bite heat / the case pass\'s) x (roll share / '
        'case roll share), at the case spray coefficient (zero_bite_profile); no onsets (' +
        shape_reason + '). ')) + (
        'Strip exit temperature = entry + pass-heating rise x (share / the strip fraction that '
        'pass-heating row used, tribology.strip_heat_fraction); a strip '
        'exit temperature is not a coil temperature (the 80 C battery limit is for the coil '
        '[PT-T1]), and the experimental mattress bite inflates friction heat.'))


# --------------------------------------------------------------------------- thermal_check
PROPERTY_RISK_FLAG = 'MODELLED_EXIT_TEMPERATURE_ABOVE_BATTERY_COIL_LIMIT'
EXIT_IS_NOT_COIL = ('A modelled strip exit temperature is not a coil temperature (the '
                    'published limits are for the coil, PT-T1), and the experimental mattress '
                    'bite inflates friction heat; read these as indicators.')
NO_PROPERTY_MODEL = ('The tool has no model of property change after rolling, no roll-wear '
                     'model and no temperature-to-surface-finish model; the statements here are '
                     'literature statements, not model outputs.')
QUARTER_BARREL = (0.20, 0.25)
SHEET_FROM_M = 100e-6          # the engine's foil-regime threshold (band_width.FOIL_GAUGE_M)


STRIP_EXIT_RULE = (
    'One row per pass: the schedule rows in order (row_index i >= 1 = schedule row i-1) and the '
    'operating pass (row_index 0) unless a schedule row IS the case pass (band_width.'
    'is_case_pass: same gauges, flow stress, friction and tensions); then that pass is listed '
    'once, with the operating pass\'s own value when the identical schedule row was not '
    'assessable, and it is final when either index is a final pass.')


def _exit_limits(case, pid):
    """The limits of ``exit_temperature`` for this case. Without a product there is none; the
    doubled last pass of a product other than collector foil is not compared (the temperature is
    that of a single sheet)."""
    if pid is None:
        return {etl.EARLIER: None, etl.LAST: None}
    out = etl.limits(pid, min(p['exit_thickness_m'] for p in
                              [case['pass']] + list(case.get('schedule') or [])),
                     etl.entered_k(case))
    if out[etl.LAST] is not None and pid not in bp.THERMAL_COLLECTOR_PRODUCTS and \
            reject_register.last_pass_doubled(pid, case)[0] == 'yes':
        out[etl.LAST] = None
    return out


def _k_to_c(k):
    return None if k is None else k - 273.15


# --------------------------------------------------------------------------- SPEC17 A5 / X3
SPRAY_BASIS_FLAG = 'SPRAY_COEFFICIENT_BASIS_NOT_COMPARABLE'
SPRAY_VALUE_BASIS = ('circumferential mean under a healthy header (model definition, '
                     'roll_thermal.py)')
SPRAY_PUBLISHED_BASIS = ('jet zone: the published kerosene value is the CFD average over the '
                         'roll-wall patch of one cooling zone with two nozzles [SN14 FT, garbled '
                         'mirror; = PT-T18]')
SPRAY_NOT_COMPARABLE_REASON = (
    'the published value is an average over the roll-wall patch of one cooling zone [SN14 FT], '
    "not a circumferential mean like the model's coefficient, so the two are not comparable; "
    'converting it needs the wetted arc of the plant: for arcs of 20 to 90 degrees its '
    'circumferential mean is 0.14 to 1.07 kW/m2K [computed]')


def footprint_equivalent_htc(spray_mean_htc_w_m2k, background_htc_w_m2k, wetted_arc_rad):
    """Coefficient inside the wetted arc that gives the model's circumferential mean.

    [D, re-derived in SPEC17] The roll boundary condition uses the circumferential mean
    ``h_mean(z) = (1/2pi) * integral h(theta, z) dtheta``. A spray wetting an arc ``phi`` with
    ``h_fp`` and leaving the rest at ``h_bg`` gives ``h_mean = h_bg + (h_fp - h_bg)*phi/(2pi)``.
    The model writes ``h_mean = h_bg + spray_mean_htc*weight``; for a healthy header
    (weight 1): ``h_fp = h_bg + spray_mean_htc * 2pi/phi``.
    """
    return background_htc_w_m2k + spray_mean_htc_w_m2k * 2 * math.pi / wetted_arc_rad


def spray_basis(w, prod):
    """Basis keys of the spray-coefficient finding; the verdict itself is not changed."""
    h = w['spray_header']
    out = {'value_basis': SPRAY_VALUE_BASIS, 'published_basis': SPRAY_PUBLISHED_BASIS,
           'basis_comparable': 'NOT_COMPARABLE',
           'basis_comparable_reason': SPRAY_NOT_COMPARABLE_REASON,
           'basis_comparable_source': 'SN14 FT (= PT-T18); docs/research/band-screening-2026-11/'
                                      'spray-nozzles.md, section 3 (c)'}
    arc = w.get('spray_wetted_arc_rad')
    if arc is not None:
        h_fp = footprint_equivalent_htc(h['spray_mean_htc_w_m2k'], h['background_htc_w_m2k'],
                                        arc)
        out.update(spray_wetted_arc_rad=arc, footprint_equivalent_w_m2k=h_fp,
                   footprint_equivalent_verdict=bp.check_thermal(
                       prod, spray_htc_w_m2k=h_fp)[0]['verdict'],
                   footprint_equivalent_formula=(
                       'h_fp = background_htc + spray_mean_htc * 2*pi/arc [D, SPEC17]'))
    return out


# ------------------------------------------- plausibility of the spray coefficient (SPEC29 p17)
# Research step N.R2 (literature-reread-steps.md section 4; SPEC29 A1): the band 1 to 4.7 kW/m2K
# is arithmetic on water flat jets on a rotating roll [SN4 FT, Table 3: the AVERAGE OVER 900 mm OF
# ROLL SURFACE around one header] divided by the water-to-oil ratio 3 to 6 [SN16 FT; L2-YAM60 FT
# supports it]: a mean over about 0.9 m of roll surface per header, NOT a value on the wetted
# patch. On the directly sprayed patch published oil values are 4 to 14 kW/m2K [SN16 FT by
# figure; L2-YAM60 FT by its correlation]. An entered coefficient is compared only after its basis
# is stated, with each band only on a basis that band uses; nothing is marked "above" on a basis
# the sources do not use. A reference: it changes no verdict, number or score, and it does not
# replace a calibration on the mill.
SPRAY_PLAUSIBILITY_BAND = (1000.0, 4700.0)   # W/m2K, mean over about 0.9 m of roll surface per header [derived from SN4 FT, SN16 FT, L2-YAM60 FT; SPEC29 N.R2]
SPRAY_PATCH_BAND = (4000.0, 14000.0)         # W/m2K, on the directly sprayed patch [SN16 FT by figure; L2-YAM60 FT by correlation; SPEC29 N.R2]
SPRAY_BAND_AVERAGING_LENGTH_M = 0.9          # the averaging length of SN4's Table 3 (+200 to -700 mm)
SPRAY_BAND_LENGTH_TOLERANCE = 0.2            # [D, SPEC29: analyst choice] a roll circumference within 20 % of 0.9 m is taken as the band's averaging basis
SPRAY_BAND_SOURCES = ('SN4 FT (water flat jets on a rotating roll, Table 3, the average over 900 '
                      'mm of roll surface); SN16 FT (oil 3 to 6 times below water on a sprayed '
                      'plate); L2-YAM60 FT (kerosene 3.4 to 3.7 times below water by its '
                      'correlations); arithmetic [derived], SPEC29 N.R2')
SPRAY_PATCH_SOURCES = ('SN16 FT (a low-viscosity aluminium rolling oil on a plate under a full '
                       'cone, about 4 to 10 kW/m2K, read by eye from its figures); L2-YAM60 FT '
                       '(a kerosene jet, 4 to 14 kW/m2K from its printed correlations at 11 to '
                       '71 l/m2s) [SPEC29 N.R2]')
SPRAY_BAND_INSIDE = 'INSIDE_REFERENCE_BAND'
SPRAY_BAND_BELOW = 'BELOW_REFERENCE_BAND'
SPRAY_BAND_ABOVE = 'ABOVE_REFERENCE_BAND'
SPRAY_BAND_OTHER_LENGTH = 'NOT_COMPARED_OTHER_AVERAGING_LENGTH'
SPRAY_BAND_NEEDS_ARC = 'NOT_COMPARED_NEEDS_THE_WETTED_ARC'
SPRAY_BAND_WORDS = {SPRAY_BAND_INSIDE: 'inside the reference band',
                    SPRAY_BAND_BELOW: 'below the reference band',
                    SPRAY_BAND_ABOVE: 'above the reference band',
                    SPRAY_BAND_OTHER_LENGTH: 'not compared: averaged over another length',
                    SPRAY_BAND_NEEDS_ARC: 'not compared: needs the wetted arc'}
SPRAY_BAND_NOT_CALIBRATION = ('A reference band, not a check of your mill: it does not replace a '
                              'calibration of the coefficient on the mill (band_thermal.'
                              'calibrate_spray_coefficient).')
SPRAY_ARC_CAVEAT = ('the comparison through the wetted arc holds only if the arc entered is the '
                    'roll surface the spray and its run-off cover, not the impact line')


def _band_position(v, band):
    lo, hi = band
    return (SPRAY_BAND_BELOW if v < lo else SPRAY_BAND_ABOVE if v > hi else SPRAY_BAND_INSIDE)


def spray_plausibility(w, work_roll_radius_m):
    """``plausibility_band`` of the spray-coefficient finding (SPEC29 package 17, A1): the basis
    of the entered coefficient stated first (a mean around the work roll, one header), then two
    reference bands, each compared only on its own basis: the mean over about 0.9 m of roll
    surface per header (1 to 4.7 kW/m2K) with the entered coefficient when the roll's
    circumference is within 20 % of 0.9 m; the directly sprayed patch (4 to 14 kW/m2K) with the
    footprint-equivalent coefficient when a wetted arc is entered. Reference only."""
    h = w['spray_header']
    v = h['spray_mean_htc_w_m2k']
    circ = 2 * math.pi * work_roll_radius_m
    ok_len = abs(circ / SPRAY_BAND_AVERAGING_LENGTH_M - 1) <= SPRAY_BAND_LENGTH_TOLERANCE + 1e-12
    kw = lambda x: f'{x * 1e-3:.3g} kW/m²K'
    lo, hi = SPRAY_PLAUSIBILITY_BAND
    mean = {'id': 'mean_over_roll_surface_per_header', 'range_w_m2k': [lo, hi],
            'basis': 'a mean over about 0.9 m of roll surface per header',
            'sources': SPRAY_BAND_SOURCES, 'compared_value': 'entered coefficient',
            'value_w_m2k': v, 'roll_circumference_m': circ}
    if ok_len:
        st = _band_position(v, SPRAY_PLAUSIBILITY_BAND)
        mean.update(position=st, sentence=(
            f'Your coefficient {kw(v)}, a mean around a roll of {circ:.2f} m circumference '
            f'(within 20 % of the band\'s 0.9 m), against {kw(lo)} to {kw(hi)} as a mean over '
            f'about 0.9 m of roll surface per header: {SPRAY_BAND_WORDS[st]}.'))
    else:
        mean.update(position=SPRAY_BAND_OTHER_LENGTH, sentence=(
            f'The band {kw(lo)} to {kw(hi)} is a mean over about 0.9 m of roll surface per '
            f'header; your coefficient {kw(v)} is a mean around a roll of {circ:.2f} m '
            'circumference, another averaging length, so the two are not compared.'))
    plo, phi = SPRAY_PATCH_BAND
    patch = {'id': 'directly_sprayed_patch', 'range_w_m2k': [plo, phi],
             'basis': 'on the directly sprayed patch (the impact area)',
             'sources': SPRAY_PATCH_SOURCES,
             'compared_value': 'footprint-equivalent coefficient inside the wetted arc'}
    arc = w.get('spray_wetted_arc_rad')
    if arc is None:
        patch.update(position=SPRAY_BAND_NEEDS_ARC, value_w_m2k=None, sentence=(
            f'On the directly sprayed patch published oil values are {kw(plo)} to {kw(phi)}; '
            'your coefficient is an average around the roll and compares with them only '
            'through the wetted arc (width_model.spray_wetted_arc_rad), which is not entered.'))
    else:
        fp = footprint_equivalent_htc(v, h['background_htc_w_m2k'], arc)
        st = _band_position(fp, SPRAY_PATCH_BAND)
        patch.update(position=st, value_w_m2k=fp, spray_wetted_arc_rad=arc, sentence=(
            f'With the wetted arc of {math.degrees(arc):.3g} degrees your coefficient '
            f'corresponds to {kw(fp)} inside the arc, against {kw(plo)} to {kw(phi)} published '
            f'for oil on the directly sprayed patch: {SPRAY_BAND_WORDS[st]}; '
            f'{SPRAY_ARC_CAVEAT}.'))
    basis = ('Your coefficient is a mean around the work roll under one header (the model\'s '
             'definition); each band below is compared only on its own basis.')
    return {'entered_basis': SPRAY_VALUE_BASIS, 'entered_basis_sentence': basis,
            'bands': [mean, patch], 'not_a_calibration': SPRAY_BAND_NOT_CALIBRATION,
            'reference_only': True,
            'sentence': ' '.join([basis, mean['sentence'], patch['sentence'],
                                  SPRAY_BAND_NOT_CALIBRATION])}


# --------------------------------------------------------------------------- SPEC17 A10
FIRE_FLAG_STRIP = 'STRIP_EXIT_TEMPERATURE_AT_OR_ABOVE_OIL_FLASH_POINT'
FIRE_FLAG_OIL = 'OIL_TEMPERATURE_AT_OR_ABOVE_OIL_FLASH_POINT'
FIRE_FLAG_CAP = 'OIL_SUPPLY_TEMPERATURE_ABOVE_SITE_CAP'
FIRE_NOTE = ('A modelled strip exit temperature is an indicator (EXIT_IS_NOT_COIL); no oil-mist '
             "or vapour model; limits are the user's.")
FIRE_LEVERS = (
    {'lever': 'higher pass reduction', 'effect': 'more plastic work per pass',
     'basis': 'pass-heating formula [D]'},
    {'lever': 'higher friction', 'effect': 'more slip dissipation', 'basis': '[D]'},
    {'lever': 'a closed or weak coolant zone, a lower coolant flow',
     'effect': 'less heat taken from the rolls', 'basis': 'roll thermal model [D]'},
    {'lever': 'a higher oil supply temperature', 'effect': 'hotter oil at the bite',
     'basis': 'direct'},
    {'lever': 'higher speed', 'effect': 'more heat per unit time into the rolls; the model\'s '
     'strip temperature rise per pass does not depend on speed [D]; plant reports give 77 C '
     'at 550 m/min and 98-100 C at 600 m/min [PT-T1, PT-T2 EX]', 'basis': '[D]; PT-T1, PT-T2'})


def _fire_context():
    out = []
    for s in bp.OIL_WHAT_GOES_WRONG + bp.OIL_PROPERTIES:
        if s.topic in ('flash_point', 'fire'):
            out.append({'topic': s.topic, 'text': s.text, 'sources': list(s.sources),
                        'read_status': s.effective_read_status()})
    return out


def fire_limits(case, temps):
    """SPEC17 A10: oil and strip temperatures against the user's flash point and site cap.

    Rule check only (evidence-neutral); no default limit, the catalogue statements are
    context. Returns (block, flags)."""
    trib, w = case.get('tribology') or {}, case.get('width_model') or {}
    flash, cap = trib.get('oil_flash_point_k'), trib.get('oil_supply_temperature_cap_k')
    out = {'context': _fire_context(), 'levers_that_raise_temperature': [dict(x) for x in
                                                                           FIRE_LEVERS],
           'note': FIRE_NOTE}
    if flash is None and cap is None:
        out.update(status='NOT_SUPPLIED', not_supplied=True, rows=[],
                   reason='no oil flash point and no oil supply temperature cap given '
                          '(tribology.oil_flash_point_k, tribology.oil_supply_temperature_cap_k)')
        return out, []
    rows, flags = [], []

    def row(item, value, limit, basis, label=None):
        r = {'item': item, 'value_k': value, 'limit_k': limit, 'margin_k': limit - value,
             'verdict': 'BELOW_LIMIT' if value < limit else 'AT_OR_ABOVE_LIMIT',
             'limit_basis': basis}
        if label is not None:
            r['label'] = label
        rows.append(r)
        return r['verdict'] == 'AT_OR_ABOVE_LIMIT'
    oils = []
    if trib.get('inlet_temperature_k') is not None:
        oils.append(('oil_inlet_temperature', trib['inlet_temperature_k']))
    if w.get('coolant_temperature_k') is not None:
        oils.append(('coolant_temperature_as_oil_supply', w['coolant_temperature_k']))
    for item, value in oils:
        if flash is not None and row(item, value, flash, 'oil flash point (user, '
                                     'tribology.oil_flash_point_k)'):
            flags.append(FIRE_FLAG_OIL)
        if cap is not None and row(item, value, cap, 'oil supply temperature cap (user, '
                                   'tribology.oil_supply_temperature_cap_k)'):
            flags.append(FIRE_FLAG_CAP)
    if flash is not None:
        for f in temps:
            if f.get('value') is None:
                continue
            if row('strip_exit_temperature', f['value'] + 273.15, flash,
                   'oil flash point (user, tribology.oil_flash_point_k)', f.get('label')):
                flags.append(FIRE_FLAG_STRIP)
    flags = list(dict.fromkeys(flags))
    out.update(status='CHECKED', not_supplied=False, rows=rows)
    return out, flags


def thermal_check(result, case):
    """SPEC14 Part 2: the case's thermal inputs and the modelled thermal outputs against the
    process-temperature literature (``band_products.check_thermal``). Evidence-neutral: it
    never changes a number or a score. Returns None for a v1 case or a case without any
    thermal section (results unchanged)."""
    w, trib = case.get('width_model'), case.get('tribology')
    if case.get('case_schema') != 'physicroll.band_case.v2':
        return None
    if w is None and trib is None:
        return {'status': 'NOT_SUPPLIED', 'not_supplied': True,
                'reason': 'no width_model and no tribology: nothing thermal in the case'}
    pid = case['material'].get('product')
    sheet = case['pass']['exit_thickness_m'] >= SHEET_FROM_M
    # without a product the general foil ranges apply ('household_foil' stands for any
    # non-battery foil in check_thermal: it selects the general finishing-oil range only)
    prod = pid or 'household_foil'
    collector = pid in bp.THERMAL_COLLECTOR_PRODUCTS

    def lit(f):
        if sheet and f['verdict'] != 'NO_PUBLISHED_RANGE':
            f['verdict_against_foil_literature'] = f['verdict']
            f['verdict'] = 'NO_PUBLISHED_RANGE'
            f['basis'] += ('; the case pass is sheet gauge and the literature has foil-mill data '
                           'only (verdict against the foil range kept beside)')
        return f
    flags, inputs, outputs, texts = [], [], [], []
    spray_flag = False
    width = result.get('width') if isinstance(result.get('width'), dict) else {}
    ts = width.get('thermal_sensitivity') if isinstance(width, dict) else None
    # ---- inputs
    used = (width.get('inputs_used') or {}) if isinstance(width, dict) else {}
    frac = used.get('roll_heat_fraction_per_roll')
    if frac is not None:
        share = fraction_to_share(frac)
        basis = used.get('roll_heat_fraction_basis') or ''
    elif trib is not None:
        share, basis = trib['strip_heat_fraction'], 'tribology.strip_heat_fraction'
        frac = share_to_fraction(share)
    else:
        share = None
    if share is not None and 0 <= share <= 1:
        f = lit(bp.check_thermal(prod, strip_heat_fraction=share)[0])
        f['conversion'] = (f'strip share {share:.3g} <-> roll heat fraction per work roll '
                           f'{frac:.3g} = (1 - strip share) / 2 ({basis})')
        inputs.append(f)
    if w is not None:
        htc = w['spray_header']['spray_mean_htc_w_m2k']
        if htc > 0:
            # simulated on an aluminium cold mill [PT-T18]: not foil-only, no sheet caveat
            f = bp.check_thermal(prod, spray_htc_w_m2k=htc)[0]
            f.update(spray_basis(w, prod))
            # SPEC29 package 17 (added key): two reference bands, each on its own basis
            f['plausibility_band'] = spray_plausibility(w, case['pass']['work_roll_radius_m'])
            spray_flag = True
            inputs.append(f)
        t_c = _k_to_c(w.get('coolant_temperature_k'))
        if t_c is not None:
            f = lit(bp.check_thermal(prod, oil_supply_temperature_c=t_c, stand='finishing')[0])
            f['item'] = 'coolant_temperature_as_oil_supply'
            f['note'] = ((f.get('note') or '') + '; width_model.coolant_temperature_k read as the '
                         'oil supply temperature of a finishing (foil) pass').strip('; ')
            inputs.append(f)
    if trib is not None and trib.get('inlet_temperature_k') is not None:
        f = lit(bp.check_thermal(prod, oil_supply_temperature_c=_k_to_c(
            trib['inlet_temperature_k']), stand='finishing')[0])
        f['item'] = 'oil_inlet_temperature'
        inputs.append(f)
    lub = (trib or {}).get('lubricant') or {}
    if lub.get('viscosity_ref_pa_s') is not None:
        inputs.append({
            'item': 'oil_viscosity_40c', 'value': lub['viscosity_ref_pa_s'],
            'published_low': bp.VISC_40C.low, 'published_high': bp.VISC_40C.high,
            'unit': 'Pa s (case, dynamic) / m^2/s (literature, kinematic)',
            'verdict': 'NO_PUBLISHED_RANGE',
            'basis': ('the case gives a dynamic viscosity at '
                      f'{_k_to_c(lub.get("reference_temperature_k")) or 0:.4g} C; the '
                      'literature gives kinematic viscosity at 40 C (1.5-2.0 cSt); the oil '
                      'density needed to convert is not a case input, so no verdict'),
            'sources': list(bp.VISC_40C.sources),
            'read_status': bp.VISC_40C.effective_read_status(), 'note': ''})
    # spray overlap against the published 10-30 % (never above 50 %)
    cov = (result.get('screens') or {}).get('spray_coverage') if isinstance(
        result.get('screens'), dict) else None
    ov = cov.get('overlap_fraction') if isinstance(cov, dict) else None
    overlaps = [(ov, None)]
    # SPEC23 package 9: with spray rows the header-level overlap describes no row of the case
    if w is not None and w.get('spray_rows') is None:
        h = w['spray_header']
        from .band_width import _header      # SPEC22: the one footprint-width property
        hdr = _header(w)
        if hdr.layout is not None:      # SPEC29 package 9: one row per block, the block named
            # also when the spray screen gives an overlap: that one is the smallest over the
            # nozzles and would hide a block above the published maximum
            from .band_width import _block_pairs
            overlaps = [((b['footprint_width_m'] - b['spacing_m']) / b['footprint_width_m'],
                         b['block']) for b in _block_pairs(hdr)]
        elif ov is not None:
            pass
        else:
            wf = hdr.effective_footprint_width_m
            overlaps = [((wf - h['nozzle_pitch_m']) / wf if wf > 0 else None, None)]
    for ov, block in overlaps:
        if ov is None:
            continue
        o_rng, o_max = bp.SPRAY_OVERLAP.values[0], bp.SPRAY_OVERLAP.values[1]
        v = ('ABOVE_PUBLISHED_LIMIT' if ov > o_max.high + 1e-12 else
             'BELOW_PUBLISHED_RANGE' if ov < o_rng.low - 1e-12 else
             'ABOVE_PUBLISHED_RANGE' if ov > o_rng.high + 1e-12 else 'WITHIN_PUBLISHED_RANGE')
        inputs.append({
            'item': 'spray_footprint_overlap', 'value': ov, 'published_low': o_rng.low,
            'published_high': o_rng.high, 'unit': 'fraction', 'verdict': v,
            'basis': ('footprint overlap (W_eff - pitch) / W_eff of the spray screen against the '
                      'published 10-30 %, never above 50 % [PT-T22, PT-T21]; the definition '
                      'varies between sources: 10-30 % or 10-50 % of the pattern width [PT-T21; '
                      'PT-T22; SN7; SN13]; the spray screen itself has no overlap threshold (it '
                      'only flags gaps between fans)'),
            'sources': list(bp.SPRAY_OVERLAP.sources),
            'read_status': bp.SPRAY_OVERLAP.effective_read_status(), 'note': '',
            # SPEC29 package 9: the block of a header of mixed spacing (key only then)
            **({'block': block} if block is not None else {})})
    # ---- outputs: strip exit temperature per pass (reused from thermal_sensitivity.per_pass)
    pc = result.get('product_check') if isinstance(result.get('product_check'), dict) else {}
    # final passes by row index (0 = the case pass, i >= 1 = schedule row i-1), never by
    # label: a schedule row may be labelled 'case pass' too (review of ac2e7df)
    finals = set(pc.get('final_pass_row_indices') or [])
    # the pass-heating rows themselves (computed with tribology.strip_heat_fraction, the
    # input pass heating uses; the same numbers thermal_sensitivity.per_pass rescales)
    rows = []
    heat = (result.get('process') or {}).get('heating') if isinstance(
        result.get('process'), dict) else None
    merged = {}
    # SPEC29 package 11 (ruling B): a pass whose roll gap is a not-credible thin fallback is
    # read as a pass without a pass-heating result, with the reason (shown, not used)
    not_used = {x['label']: x['reason'] for x in ((result.get('foil_regime') or {}).get(
        'thin_fallback_not_used') or []) if isinstance(result.get('foil_regime'), dict)}

    def _nu(h, label):
        if isinstance(h, dict) and label in not_used and not h.get('rejected'):
            return dict(h, rejected=not_used[label])
        return h
    if isinstance(heat, dict) and 'operating' in heat:
        sched = [_nu(x, x.get('label')) for x in heat.get('schedule') or []]
        op = _nu(heat['operating'], 'case pass')
        # review of ad3f3dc: "the schedule lists the case pass" is the engine's pass identity
        # (band_width.is_case_pass on the case's schedule rows, by position), never exit gauge
        # and speed: a different pass at the same exit gauge and speed keeps the operating
        # pass's own temperature beside it
        case_rows = case.get('schedule') or []
        same = ([j + 1 for j, r in enumerate(case_rows) if is_case_pass(case, r)]
                if len(case_rows) == len(sched) else [])
        src = [(j + 1, x) for j, x in enumerate(sched)]
        if not same:
            src = [(0, op)] + src        # the case pass when the schedule does not list it
        else:
            j0 = same[0]
            sj = sched[j0 - 1]
            if sj.get('rejected') and not op.get('rejected'):
                # the identical schedule row was not assessable: show the operating pass's
                # own value in its place (one row), and say so
                src = [(0, op) if i == j0 else (i, x) for i, x in src]
                merged[0] = {'identical_schedule_row_index': j0,
                             'identical_schedule_row_label': sj.get('label'),
                             'identical_schedule_row_status': 'NOT_ASSESSABLE',
                             'identical_schedule_row_reason': sj['rejected']}
            else:
                merged[j0] = {'is_the_case_pass': True}
                if op.get('rejected') and not sj.get('rejected'):
                    merged[j0].update(operating_row_status='NOT_ASSESSABLE',
                                      operating_row_reason=op['rejected'])
            # the case pass and its identical schedule row are one pass: final if either is
            finals_extra = {0, j0} if (0 in finals or j0 in finals) else set()
            finals = finals | finals_extra
        for i, h in src:
            rows.append((h['label'], None if h.get('rejected') else _k_to_c(
                h.get('exit_temperature_k')), i in finals, h.get('rejected'), i))
    temps = []
    limits = _exit_limits(case, pid)
    for label, t, final, why, idx in rows:
        if t is None:
            # a pass whose bite (hence pass heating) was rejected: not assessable, never a
            # property risk; the other passes keep their comparisons
            temps.append({'item': 'modelled_strip_exit_temperature', 'label': label,
                          'row_index': idx,
                          'value': None, 'published_low': None, 'published_high': None,
                          'unit': 'degC', 'verdict': 'NOT_ASSESSABLE',
                          'basis': 'no pass-heating result for this pass',
                          'reason': why or 'no exit temperature', 'sources': [],
                          'read_status': None, 'note': why or '', 'is_final_pass': final,
                          'above_90c': None} | merged.get(idx, {}))
            continue
        # SPEC29 A14: the limit of the pass, before the last or the last (where no final pass
        # is known, the last pass's holds for every row)
        f = etl.finding(t, limits[etl.LAST if final or not finals else etl.EARLIER], prod)
        f['label'] = label
        f['row_index'] = idx
        f['is_final_pass'] = final
        f['above_90c'] = t > bp.COIL_OUT_FINAL_LIMIT_LOOSE.high
        f.update(merged.get(idx, {}))
        if 'identical_schedule_row_index' in f:
            f['note'] = ((f.get('note') or '') + '; ' + (
                f'the identical schedule row {f["identical_schedule_row_label"]} (row '
                f'{f["identical_schedule_row_index"]}) was not assessable: '
                f'{f["identical_schedule_row_reason"]}; the operating pass\'s own value is '
                'shown')).strip('; ')
        temps.append(f)
    # the published statement on the property decay holds whatever limit was entered
    risk = [f for f in temps if collector and f['value'] is not None
            and bp.exceeds_published_maximum(f['value'], bp.COIL_OUT_FINAL_LIMIT.high)
            and (f['is_final_pass'] or not finals)]
    op_note = None
    if isinstance(heat, dict) and isinstance(heat.get('operating'), dict) and \
            heat['operating'].get('rejected'):
        ok = [f['label'] for f in temps if f['value'] is not None]
        op_note = (f'The operating pass has no strip exit temperature '
                   f'({heat["operating"]["rejected"]}); schedule passes still assessed: '
                   + (', '.join(ok) if ok else 'none') + '.')
    property_risk = None
    if risk:
        flags.append(PROPERTY_RISK_FLAG)
        decay = next(s for s in bp.PT_MATERIAL if s.topic == 'battery_property_decay')
        property_risk = {
            'passes': [f['label'] for f in risk],
            'literature_statement': decay.text, 'sources': list(decay.sources),
            'note': EXIT_IS_NOT_COIL + ' ' + NO_PROPERTY_MODEL}
    # ---- outputs: stripe height, thermal crown, growth times
    st = width.get('thermal_steady') if isinstance(width, dict) else None
    if isinstance(st, dict) and st.get('stripes') is not None:
        big = max(st['stripes'], key=lambda x: abs(x['peak_deviation_m']), default=None)
        if big is not None:
            f = bp.check_thermal(prod, stripe_height_diameter_m=2 * abs(big['peak_deviation_m']))[0]
            f['note'] = (f'largest steady stripe {abs(big["peak_deviation_m"]) * 1e6:.3g} um on '
                         'radius (x2 on diameter) at '
                         f'{big["peak_position_m"]:.4g} m; ' + f['note'])
            outputs.append(f)
        crown = st.get('thermal_crown_m')
        if crown is not None:
            f = bp.check_thermal(prod, thermal_crown_m=abs(2 * crown))[0]
            f['note'] = (f'model thermal crown {crown * 1e6:.3g} um on radius, {2 * crown * 1e6:.3g}'
                         ' um on diameter (compared); the published 30 um does not say whether '
                         'it is on diameter or radius')
            outputs.append(f)
    ev = (width.get('thermal_events') or {}).get('events') if isinstance(
        width.get('thermal_events'), dict) else None
    tau = bp.AXIAL_TAU.low
    growth = {'axial_decay_time_constant_s': tau, 'radial_time_constant_s':
              [bp.RADIAL_TAU.low, bp.RADIAL_TAU.high],
              'sources': ['PT-T18', 'PT-T25'], 'read_status': 'computed'}
    if ev:
        growth['event_time_to_half_peak_s'] = [e.get('time_to_half_peak_s') for e in ev]
    build = (ts or {}).get('steady_build_up') if isinstance(ts, dict) else None
    if isinstance(build, dict) and build.get('status') == 'EVALUATED':
        growth['steady_build_up'] = {k: build[k] for k in build if k.startswith('time_to_')}
        growth['steady_build_up'].update(
            simulated_s=build.get('simulated_s', BUILD_UP_S),
            fraction_at_end=build.get('fraction_at_end'),
            percentages_not_reached=build.get('percentages_not_reached', [
                p for p in BUILD_UP_PERCENTAGES if build.get(f'time_to_{p}_percent_s') is None]))
    parts = []
    if ev and growth['event_time_to_half_peak_s'][0] is not None:
        parts.append(f'the short event reaches half its peak in '
                     f'{growth["event_time_to_half_peak_s"][0]:.3g} s (axial decay time constant '
                     f'of a 52 mm stripe about {tau:.0f} s, computed)')
    if 'steady_build_up' in growth:
        parts.append(build_up_text(growth['steady_build_up'])
                     + ' (radial time constant 4-7 min computed for a 260 mm roll)')
    growth['text'] = ('Growth: ' + '; '.join(parts) + '. A plant-identified flatness response '
                      'of about 20 s is of the order of the short local (axial) time scale and '
                      'of an event\'s rise, not of the minutes a steady stripe needs to build.'
                      ) if parts else None
    # ---- quarter-barrel positional note (no new observation key)
    note_q = None
    obs = case['observation']
    length = width.get('barrel_length_m') if isinstance(width, dict) else None
    if length and obs.get('band_positions_across_width_m'):
        lo, hi = QUARTER_BARREL
        hits = [x for x in obs['band_positions_across_width_m']
                if lo * length <= x <= hi * length or lo * length <= length - x <= hi * length]
        note_q = {'positions_in_quarter_zones_m': hits,
                  'zones_m': [[lo * length, hi * length],
                              [length - hi * length, length - lo * length]],
                  'text': ('Positional note only (no score): a roll hotter at 1/5-1/4 of the '
                           'barrel from each end gave quarter looseness after roughing, removed '
                           'by larger nozzles there [PT-T38]. '
                           + (f'Observed bands in those zones: {", ".join(f"{x:.3g}" for x in hits)} m.'
                              if hits else 'No observed band lies in those zones.')),
                  'sources': ['PT-T38']}
    fire, fire_flags = fire_limits(case, temps)
    incons = heat_partition_consistency(case)
    if incons:
        flags.append(HEAT_PARTITION_FLAG)
        texts.append(incons['text'])
    # SPEC17 flags appended last, so the existing flags keep their positions
    if spray_flag:
        flags.append(SPRAY_BASIS_FLAG)
    flags.extend(fire_flags)
    if collector:
        texts.append(EXIT_IS_NOT_COIL)
    texts.append(NO_PROPERTY_MODEL)
    return {'status': bp.STATUS, 'not_supplied': False, 'product_id': pid,
            'battery_coil_limits_apply': collector,
            'inputs': inputs, 'strip_exit_temperatures': temps,
            'strip_exit_temperature_rule': STRIP_EXIT_RULE,
            **({'operating_pass_note': op_note} if op_note else {}),
            'coil_limits_c': {'entering_final_pass': bp.COIL_IN_FINAL_LIMIT.high,
                              'leaving_final_pass': bp.COIL_OUT_FINAL_LIMIT.high,
                              'elongation_decay_above': bp.COIL_OUT_FINAL_LIMIT_LOOSE.high},
            'outputs': outputs, 'growth': growth, 'property_risk': property_risk,
            'quarter_barrel_note': note_q, 'heat_partition_inputs': incons,
            **_computed_partition_key(result),
            'fire_limits': fire,
            'texts': texts, 'flags': flags,
            'note': 'Evidence-neutral literature comparison: it never changes a number or a '
                    'score.'}


THERMAL_MEASUREMENTS = (
    'Log the coil temperature before and after the final pass: published battery-foil limits '
    'are <= 75 C entering and <= 80 C leaving it (above 90 C elongation decays for weeks) '
    '[PT-T1, PT-T2].',
    'Log the oil supply temperature against the 38-45 C window (battery foil 40-45 C [PT-T1, '
    'PT-T6]; a ladder defect below 38 C at one plant [PT-T3]).',
    'Measure the dyne level at 0 h and 24 h after rolling: it can fall from above 32 to below '
    '30 dyn within 12-24 h as base oil evaporates [PT-T29, PT-T30].')


# issue 100: the oil window comes from battery collector foil (products-battery-foil.md, "Rolling
# oil": BF-S12, BF-S13, BF-S16 = PT-T6, excerpts), the product whose catalogue entry cites them;
# every other product gets the check without a window
OIL_WINDOW_PRODUCTS = ('battery_collector_foil',)
OIL_LOG_NO_WINDOW = ('Log the oil supply temperature through the coil; the tool holds no window '
                     'for this product.')


def thermal_measurements(case):
    """The temperature logs the process-temperature research makes worth taking (foil gauge or
    a battery product)."""
    pid = case['material'].get('product')
    if case['pass']['exit_thickness_m'] < SHEET_FROM_M or (pid and pid in bp.GRADE_TABLES):
        return [x if pid in OIL_WINDOW_PRODUCTS or not x.startswith('Log the oil supply')
                else OIL_LOG_NO_WINDOW for x in THERMAL_MEASUREMENTS]
    return []


# ============================================ spray coefficient calibration (SPEC18 package 11)
CALIBRATION_STATUS = 'CALIBRATION_FIT_TO_ENTERED_MEASUREMENT_NOT_VALIDATED'
CALIBRATION_REFUSED = 'CALIBRATION_NOT_FITTED'
CALIBRATION_KINDS = ('roll_surface_temperature_after_stop', 'thermal_camber')
CALIBRATION_KEYS = ('kind', 'positions_m', 'values', 'provenance')
CALIBRATION_OPTIONAL = ('seconds_after_stop', 'search_range_w_m2k', 'uncertainty')
CALIBRATION_MIN_POINTS = 5
CALIBRATION_DEFAULT_RANGE = (500.0, 20000.0)
CALIBRATION_SCAN = 9                  # geometric start values [D, SPEC18]
CALIBRATION_BRACKET_RATIO = 1.02      # golden section stops below this bracket ratio
CALIBRATION_GOLDEN_MAX = 12
CALIBRATION_NEAR_MINIMUM = 1.10       # range within 10 % of the minimum misfit
CALIBRATION_QUICK = {'axial_cell_m': 0.02, 'radial_cells': 6, 'time_step_s': 5.0}
CALIBRATION_HEAT_SHARE_STEP = 0.10    # +10 % roll heat fraction for the sensitivity [D]
CALIBRATION_HOW_TO_USE = ('enter the value as width_model.spray_header.spray_mean_htc_w_m2k; '
                          'nothing is changed automatically')
CALIBRATION_BASIS = (
    'circumferential mean under a healthy header; see the spray basis statement of the thermal '
    'check: the fitted number is the circumferential-mean spray coefficient of THIS model '
    '(top-hat footprints, the case\'s background coefficient, heat share and bite heat) for '
    'THIS mill, not a jet-zone or footprint coefficient; published spray coefficients are '
    'quoted on bases that are not established (gap X3), so the fitted value is not compared '
    'with them')
CALIBRATION_LIMITATIONS = [
    'One coefficient for the whole header.',
    'Background coefficient, heat share and bite heat are taken from the case, so their errors '
    'go into the fit (the result gives the shift of the fit for a 10 % higher roll heat '
    'fraction).',
    'End effects (necks, chocks) are not modelled.',
    'The after-stop phase uses the background coefficient only (sprays off, no bite heat).',
    'The thermal camber is compared with both profiles reduced by their own mean over the '
    'positions (the reference of a measured camber is unknown) [D].',
    'The fitted value depends on the grid: quick numerics (20 mm axial cells, 6 radial cells) '
    'and the case\'s grid differ by a few per cent (a camber made with the quick grid on the '
    'battery-foil roll fits 3390 W/m2K quick and 3269 W/m2K on the case grid) [run]; fit '
    'with numerics \'case\' for the value you enter.']
GOLDEN = (math.sqrt(5) - 1) / 2


def validate_calibration(cal, barrel_length_m):
    """The calibration measurement (SPEC18 package 11). Raises ValueError for malformed input;
    too few points is a named outcome of the routine, not an error."""
    where = 'calibration'
    if not isinstance(cal, dict):
        raise ValueError(f'{where} must be a JSON object')
    missing = set(CALIBRATION_KEYS) - set(cal)
    unknown = set(cal) - set(CALIBRATION_KEYS) - set(CALIBRATION_OPTIONAL)
    if missing or unknown:
        raise ValueError(f'{where}: missing keys {sorted(missing)}, unknown keys '
                         f'{sorted(unknown)}')
    kind = cal['kind']
    if kind not in CALIBRATION_KINDS:
        raise ValueError(f'{where}.kind must be one of {CALIBRATION_KINDS}')
    prov = cal['provenance']
    if not isinstance(prov, str) or not prov.strip():
        raise ValueError(f'{where}.provenance must be a nonempty string')

    def nums(key, lo, hi, text):
        v = cal[key]
        if not isinstance(v, list) or not all(
                isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
                and lo <= x <= hi for x in v):
            raise ValueError(f'{where}.{key} must be a list of numbers in {text}')
        return [float(x) for x in v]
    pos = nums('positions_m', 0.0, barrel_length_m, f'[0, {barrel_length_m:g}] m (the barrel)')
    if any(b <= a for a, b in zip(pos, pos[1:])):
        raise ValueError(f'{where}.positions_m must be strictly increasing')
    if kind == 'thermal_camber':
        vals = nums('values', -1e-3, 1e-3, '[-1e-3, 1e-3] m (radius growth)')
    else:
        vals = nums('values', 250.0, 700.0, '[250, 700] K')
    if len(vals) != len(pos):
        raise ValueError(f'{where}.values must have the same length as positions_m')
    t = cal.get('seconds_after_stop')
    if kind == 'roll_surface_temperature_after_stop':
        if t is None or isinstance(t, bool) or not isinstance(t, (int, float)) or \
                not 0 <= t <= 3600:
            raise ValueError(f'{where}.seconds_after_stop must be in [0, 3600] s for '
                             'roll_surface_temperature_after_stop')
        t = float(t)
    elif t is not None:
        raise ValueError(f'{where}.seconds_after_stop is only for '
                         'roll_surface_temperature_after_stop')
    rng = cal.get('search_range_w_m2k')
    if rng is None:
        rng = list(CALIBRATION_DEFAULT_RANGE)
    elif (not isinstance(rng, list) or len(rng) != 2
          or not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in rng)
          or not 100 <= rng[0] < rng[1] <= 1e5):
        raise ValueError(f'{where}.search_range_w_m2k must be two numbers, 100 <= lo < hi '
                         '<= 1e5')
    u = cal.get('uncertainty')
    if u is not None:
        hi = 1e-3 if kind == 'thermal_camber' else 100.0
        if isinstance(u, bool) or not isinstance(u, (int, float)) or not 0 < u <= hi:
            raise ValueError(f'{where}.uncertainty must be in (0, {hi:g}] '
                             + ('m' if kind == 'thermal_camber' else 'K')
                             + ' (one standard deviation of a measured value) or null')
        u = float(u)
    return {'kind': kind, 'positions_m': pos, 'values': vals, 'seconds_after_stop': t,
            'search_range_w_m2k': [float(rng[0]), float(rng[1])], 'uncertainty': u,
            'provenance': prov}


def _calibration_model(case, w, heat, fraction, numerics):
    """evaluate(h) -> model values at the measurement positions (the steady problem exactly as
    band_width builds it, with spray_mean_htc_w_m2k = h)."""
    from . import band_width as bwm

    def evaluate(h, cal, frac=fraction):
        wt = dict(w, spray_header=dict(w['spray_header'], spray_mean_htc_w_m2k=h),
                  numerics=numerics)
        th = bwm._Thermal(case, wt, heat, frac)
        steady = th.steady(th.levels)
        z = steady['z_m']
        if cal['kind'] == 'thermal_camber':
            prof = steady['radius_growth_m']
        elif cal['seconds_after_stop'] == 0:
            prof = steady['surface_temperature_k']
        else:
            # sprays off (every nozzle of every row at 0) and no bite heat; the same solver
            # arguments as the steady solution (grid, expansion, ends and rows: th.kw)
            seg = replace(th.segment([0.0] * th.count, cal['seconds_after_stop']),
                          bite_heat_per_width_w_m=0.0)
            sim = rt.simulate(th.roll, th.header, [seg], initial=steady,
                              time_step_s=th.numerics['time_step_s'],
                              record_times_s=[cal['seconds_after_stop']], **th.kw)
            prof = sim['snapshots'][-1]['surface_temperature_k']
        return [rt._interp(z, prof, x) for x in cal['positions_m']]
    return evaluate


def _misfit(model, cal):
    meas = cal['values']
    if cal['kind'] == 'thermal_camber':
        mm, ms = sum(model) / len(model), sum(meas) / len(meas)
        model, meas = [x - mm for x in model], [x - ms for x in meas]
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(model, meas)) / len(meas))


def _search(fun, lo, hi):
    """9 geometric values, then golden section in ln h inside the best bracket (ratio < 1.02,
    at most 12 more evaluations). Returns (best h, best misfit, curve, at_limit)."""
    curve = {}

    def f(h):
        if h not in curve:
            curve[h] = fun(h)
        return curve[h]
    hs = [lo * (hi / lo) ** (i / (CALIBRATION_SCAN - 1)) for i in range(CALIBRATION_SCAN)]
    vals = [f(h) for h in hs]
    i = min(range(len(hs)), key=lambda k: vals[k])
    if i in (0, len(hs) - 1):
        return hs[i], vals[i], curve, True
    a, b = math.log(hs[i - 1]), math.log(hs[i + 1])
    c, d = b - GOLDEN * (b - a), a + GOLDEN * (b - a)
    fc, fd = f(math.exp(c)), f(math.exp(d))
    n = 2
    while b - a > math.log(CALIBRATION_BRACKET_RATIO) and n < CALIBRATION_GOLDEN_MAX:
        if fc < fd:
            b, d, fd = d, c, fc
            c = b - GOLDEN * (b - a)
            fc = f(math.exp(c))
        else:
            a, c, fc = c, d, fd
            d = a + GOLDEN * (b - a)
            fd = f(math.exp(d))
        n += 1
    h_best = min(curve, key=curve.get)
    return h_best, curve[h_best], curve, False


def _range_below(curve, level):
    """[lo, hi] of h where the misfit curve (linear in ln h between evaluations) is at or
    below ``level``, around its minimum; an end of the searched range is returned as it is."""
    pts = sorted(curve.items())
    k = min(range(len(pts)), key=lambda i: pts[i][1])

    def cross(i, j):
        (h1, m1), (h2, m2) = pts[i], pts[j]
        if m1 == m2:
            return h1
        t = (level - m1) / (m2 - m1)
        return math.exp(math.log(h1) + t * (math.log(h2) - math.log(h1)))
    lo = pts[0][0]
    for i in range(k, 0, -1):
        if pts[i - 1][1] > level:
            lo = cross(i, i - 1)
            break
    hi = pts[-1][0]
    for i in range(k, len(pts) - 1):
        if pts[i + 1][1] > level:
            hi = cross(i, i + 1)
            break
    return [lo, hi]


def calibrate_spray_coefficient(case, calibration, *, numerics='quick', heat_row=None):
    """Fit the circumferential-mean spray coefficient of the case's header to an entered roll
    surface temperature scan after a stop or a thermal camber (SPEC18 package 11; command line
    only, ``python -m physicroll.band_cli CASE.json --calibrate-spray FILE.json``).

    ``numerics``: 'quick' (20 mm axial cells, 6 radial cells, 5 s steps) or 'case' (the case's
    width numerics). ``heat_row``: the case-pass heating row (default: built as ``diagnose``
    builds it). Returns the fit, or a refusal with a named ``outcome`` and no number."""
    import time as _time
    from . import band_diagnosis as bdm
    from . import band_width as bwm
    t0 = _time.perf_counter()
    if heat_row is None:
        eff, heat_row, bite_error = bdm.case_pass_heat_row(case)
    else:
        eff, bite_error = bdm.validate_case(case), None
    w = eff.get('width_model')
    if w is None:
        raise ValueError('the spray calibration needs a case with a width_model')
    cal = validate_calibration(calibration, w['roll']['barrel_length_m'])
    if numerics == 'quick':
        num = dict(CALIBRATION_QUICK)
    elif numerics == 'case':
        num = dict(bwm.DEFAULT_NUMERICS, **(w['numerics'] or {}))
    else:
        raise ValueError("numerics must be 'quick' or 'case'")
    fraction, fbasis, heat, hbasis, _ = bwm.thermal_heat_inputs(w, eff['tribology'], heat_row)
    unit = 'm' if cal['kind'] == 'thermal_camber' else 'K'
    base = {'status': CALIBRATION_STATUS, 'kind': cal['kind'], 'provenance': cal['provenance'],
            'case_spray_mean_htc_w_m2k': w['spray_header']['spray_mean_htc_w_m2k'],
            'basis': CALIBRATION_BASIS, 'numerics': num, 'misfit_unit': unit,
            'search_range_w_m2k': cal['search_range_w_m2k'],
            'how_to_use': CALIBRATION_HOW_TO_USE, 'limitations': list(CALIBRATION_LIMITATIONS),
            'assumed_inputs': {
                'roll_heat_fraction_per_roll': fraction, 'roll_heat_fraction_basis': fbasis,
                'bite_heat_per_width_w_m': heat, 'bite_heat_basis': hbasis,
                'background_htc_w_m2k': w['spray_header']['background_htc_w_m2k'],
                'coolant_temperature_k': w['coolant_temperature_k'],
                'roll': {k: w['roll'][k] for k in ('conductivity_w_mk', 'density_kg_m3',
                                                    'specific_heat_j_kgk')},
                'effect_if_wrong': (
                    'the fitted coefficient absorbs the error of each: see '
                    'heat_share_sensitivity for the roll heat fraction (the stripe height '
                    'scales with it); a wrong coolant temperature shifts every modelled '
                    'temperature and is absorbed by the fit of an absolute temperature scan '
                    '(a camber reduced by its mean is not affected by a uniform shift); '
                    'roll conductivity and heat capacity set the after-stop decay')}}

    def refuse(outcome, reason, **extra):
        out = dict(base, status=CALIBRATION_REFUSED, outcome=outcome, reason=reason,
                   fitted_spray_mean_htc_w_m2k=None, **extra)
        out['wall_time_s'] = _time.perf_counter() - t0
        return out
    if len(cal['positions_m']) < CALIBRATION_MIN_POINTS:
        return refuse('TOO_FEW_POINTS', f'{len(cal["positions_m"])} positions; at least '
                      f'{CALIBRATION_MIN_POINTS} are needed to fit one coefficient with a '
                      'residual to check it')
    span = max(cal['values']) - min(cal['values'])
    if span == 0 or (cal['uncertainty'] is not None and span <= cal['uncertainty']):
        return refuse('NO_CONTRAST', f'the measured values span {span:.4g} {unit}'
                      + (f', not more than the entered uncertainty {cal["uncertainty"]:g}'
                         if cal['uncertainty'] is not None else '')
                      + ': a profile without contrast cannot determine the coefficient')
    if heat is None:
        return refuse('NO_BITE_HEAT', 'bite heat per width not supplied and not computable'
                      + (f' ({bite_error})' if bite_error else ''))
    evaluate = _calibration_model(eff, w, heat, fraction, num)
    evals = [0]

    def fun(h, frac=fraction):
        evals[0] += 1
        return _misfit(evaluate(h, cal, frac), cal)
    lo, hi = cal['search_range_w_m2k']
    h_fit, m_fit, curve, at_limit = _search(fun, lo, hi)
    out = dict(base)
    out['misfit_curve'] = [{'spray_mean_htc_w_m2k': h, 'misfit_rms': m}
                           for h, m in sorted(curve.items())]
    out['evaluations'] = evals[0]
    near = _range_below(curve, CALIBRATION_NEAR_MINIMUM * m_fit)
    out['range_within_10_percent_of_minimum_w_m2k'] = near
    out['misfit_rms'] = m_fit
    flags = ['FIT_TO_ENTERED_MEASUREMENT_NOT_VERIFIED']
    if near[0] <= lo * (1 + 1e-12) and near[1] >= hi * (1 - 1e-12):
        out.update(status=CALIBRATION_REFUSED, outcome='NOT_DETERMINED_FLAT_MISFIT',
                   fitted_spray_mean_htc_w_m2k=None, minimum_at_w_m2k=h_fit,
                   reason='the misfit stays within 10 % of its minimum over the whole search '
                          'range: the measurement does not determine the coefficient (the '
                          'header was off, or the scan holds no contrast the sprays set)')
        out['flags'] = flags + ['NOT_DETERMINED_FLAT_MISFIT']
        out['wall_time_s'] = _time.perf_counter() - t0
        return out
    if at_limit:
        out.update(status=CALIBRATION_REFUSED, outcome='AT_SEARCH_LIMIT',
                   fitted_spray_mean_htc_w_m2k=None,
                   minimum_at_w_m2k=h_fit,
                   reason='the smallest misfit lies at an end of the search range: not a fit')
        out['flags'] = flags + ['AT_SEARCH_LIMIT']
        out['wall_time_s'] = _time.perf_counter() - t0
        return out
    out['outcome'] = 'FITTED'
    out['fitted_spray_mean_htc_w_m2k'] = h_fit
    h_case = base['case_spray_mean_htc_w_m2k']
    if h_case:
        out['ratio_fitted_to_case'] = h_fit / h_case
    else:
        out['ratio_fitted_to_case'] = None
        out['ratio_fitted_to_case_reason'] = ('the case spray coefficient is zero (the header '
                                              'off in the case): no ratio to it')
    model = evaluate(h_fit, cal)
    meas = cal['values']
    if cal['kind'] == 'thermal_camber':
        mm, ms = sum(model) / len(model), sum(meas) / len(meas)
        res = [(a - mm) - (b - ms) for a, b in zip(model, meas)]
    else:
        res = [a - b for a, b in zip(model, meas)]
    out['residuals'] = res
    out['model_at_fit'] = model
    if cal['uncertainty'] is not None:
        u = cal['uncertainty']
        out['range_within_measurement_uncertainty_w_m2k'] = _range_below(
            curve, math.sqrt(m_fit ** 2 + u ** 2))
        out['uncertainty_basis'] = (
            '[D] the coefficients whose RMS misfit is at most sqrt(minimum^2 + u^2), u the '
            'entered uncertainty of one measured value (linear in ln h between evaluations)')
    # heat share: refit with a 10 % higher roll heat fraction (narrowed search)
    frac2 = fraction * (1 + CALIBRATION_HEAT_SHARE_STEP)
    if frac2 <= 1:
        lo2, hi2 = max(lo, h_fit / 3), min(hi, h_fit * 3)
        h2, _, _, lim2 = _search(lambda h: fun(h, frac2), lo2, hi2)
        out['heat_share_sensitivity'] = {
            'roll_heat_fraction_per_roll': frac2, 'fitted_spray_mean_htc_w_m2k': h2,
            'at_search_limit': lim2,
            'dln_fitted_over_dln_roll_heat_fraction': (math.log(h2 / h_fit)
                                                       / math.log(1 + CALIBRATION_HEAT_SHARE_STEP)),
            'note': 'refit with a 10 % higher roll heat fraction: a wrong heat share moves the '
                    'fitted coefficient by about this exponent times its relative error'}
    arc = w.get('spray_wetted_arc_rad')
    if arc is not None:
        out['footprint_equivalent_w_m2k'] = footprint_equivalent_htc(
            h_fit, w['spray_header']['background_htc_w_m2k'], arc)
        out['footprint_equivalent_basis'] = ('h_fp = background_htc + fitted * 2*pi/'
                                             'spray_wetted_arc_rad [D, SPEC17]')
    out['evaluations'] = evals[0]
    out['flags'] = flags
    out['wall_time_s'] = _time.perf_counter() - t0
    out['time_per_evaluation_s'] = out['wall_time_s'] / max(1, evals[0])
    return out
