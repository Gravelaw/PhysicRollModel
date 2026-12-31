"""Lengthwise-band physics and hypotheses for the band screening engine (schema v2).

Status: ``SCREENING_RESULT_NOT_PLANT_VALIDATED``. Integration layer for bands that run ALONG the
strip at fixed width positions. Equations live in the wrapped modules and are only called here:

- ``roll_thermal``: circumferentially averaged axisymmetric work-roll temperature and thermal
  radius growth under a spray header (steady state and transients);
- ``strip_shape``: roll bump -> thickness transfer with the exit-tension feedback, differential
  elongation, I-units, latent/manifest bands, Shohet-Townsend dead band, crown heredity, coil
  ridge build-up, tension troughs, two-tone positions, grinding feed pitch, spacing analysis.

Integration choices (SPEC6 6.2 / 6.7; each is reported in the result):

- Stripes are found by DIFFERENCING two steady solutions under the same pass: radius growth
  with the actual header state (blocked / partial nozzles) minus radius growth with a healthy
  header (all levels 1). The difference is thresholded directly at ``STRIPE_THRESHOLD_M``
  (``local_stripes`` with ``smooth_order=0`` would subtract the strip mean, which turns the
  zero background of a difference profile into a spurious cold stripe). Events are differenced
  against the steady state they start from.
- The exit-tension feedback ``N_x' = -dF/dsigma_exit / width`` [m] is ALWAYS passed to the
  shape chain; three levels are reported (rigid-transfer bound, compliance only, with
  feedback), plus the with-feedback profile before the band-wise saturation scaling
  (``i_units_linear_feedback``, the one to plot). Band states come from strip_shape's
  Rayleigh-quotient rule: in the mill (``state``, ``buckling_utilisation``; tension beside a
  compressed zone stabilises it) and after tension release (``state_after_tension_release``,
  local mode). A LATENT band (flat in the mill) still counts as a model band: it shows on a
  shapemeter and may buckle once tension is released.
- Onsets: stripe heights at which a band first buckles in the mill and after release, found
  by geometric bisection of the scaled shape on a >= 10 mm grid; an after-release onset that
  coincides with the height at which the band first exceeds the 2 I-unit reporting threshold
  is flagged as limited by that threshold (an upper bound). ``gauge_trend`` uses the model
  stripe and a smooth Gaussian reference (half-peak width 100 mm); a top-hat's sharp edges
  give spike artefacts.
- Event visible time: time above the in-mill manifest threshold when reached, else above the
  after-release threshold, else above the reporting threshold (``visible_time_basis``).
- Events run as one transient. Each connected group of adjacent switched nozzles is a stripe
  with its own monitor; the stripe with the largest peak governs the event metrics. An event's
  metrics use the history only up to the start of the next event switching nozzles in the same
  neighbourhood (``attribution_window_end_s``); beyond it a fade is a lower bound, never this
  event's value. The peak profile (shape, thresholds) is the snapshot AT the governing
  stripe's measured peak time: event boundaries are always recorded, a peak between records
  triggers a second run that records it.
- The healthy-header nozzle-pattern ripple (healthy growth minus its moving average over one
  nozzle pitch, interior of the strip) is reported and fed through the shape chain.
- The smooth thermal crown (centre minus strip-edge mean) goes to the crown / heredity model:
  gap crown used = supplied mechanical gap crown - 2 x healthy thermal crown (both work rolls).
- Incoming ridges [D, this integration layer]: local force per width
  ``dp' = (F_hin/W + N_x'*E*xi/H)*dH - Q_eff*dh`` with roll compliance ``dh = 2*C(lam)*dp'``
  gives ``dh = 2*C*(F_hin/W + N_x'*E*xi/H)*dH/(1 + 2*C*Q_eff)``, ``lam = 2 x ridge width``
  (clamped to [4a, R]); limits: rigid rolls -> dh = 0 (full elongation xi*dH/H), dominant
  tension feedback -> dh = (h/H)*dH (no elongation). The exit ridge dh is wound into the coil.
- Stripe growth after a spray change: ``dR/dt = 2*alpha*factor*dq/(rho*c)`` with
  ``dq = (h_before - h_after)*(T_surface - T_coolant)`` (SPEC6 6.7), reported beside the
  simulated initial rate. The model's fade (half-decay of the order of a minute) is slower
  than the ~20 s first-order flatness response identified on a plant (Dohmae & Okamura 2012):
  an open discrepancy (possible causes, none modelled: bite heat depending on the roll
  surface temperature, emulsion-level heat transfer, per-revolution effects).

Phase 3 (SPEC9, battery foil): without a case-pass bite the section still runs (troughs, coil
ridge build-up with the proportional-transfer estimate, positions, two-tone, grinding, the
roll thermal state when ``bite_heat_per_width_w_m`` is supplied); the shape chain uses the
optional ``width_model.shape_inputs`` (precedence over a derived bite) or is NOT_ASSESSABLE
part by part (``shape_chain``); model-band rules then give NEUTRAL 'model not assessable'.
Six optional foil observations and the rule-based ``foil_tension_lines`` hypothesis [V S27,
S28]; extensions of the nozzle, roll-surface, trough and heat-streak rules (tagged in place).

NOT modelled here: everything the wrapped modules do not model; lateral strip tracking; the
second work roll's own header (``rolls_carrying_stripe`` says how many rolls carry a stripe);
closed-gap (roll-kissing) rolling; any physical model of foil tension lines.
"""
import math
import sys

from . import band_local
from . import band_products
from . import band_roll_stack
from . import roll_thermal as rt
from . import spray_rows as srw
from . import strip_shape as ss
from .band_process import (SECTION_ERRORS, failed, int_list, keys, not_computed_setup,
                           not_supplied, num, num_list,
                           use_computed_heat_partition,
                           opt_num)

STRIPE_THRESHOLD_M = 1e-7          # analyst choice: reporting threshold for radius stripes
REFERENCE_STRIPE_HEIGHT_M = 0.5e-6  # SPEC6 6.2 gauge_trend reference stripe (no model stripe)
REFERENCE_HALF_PEAK_WIDTH_M = 0.1   # smooth Gaussian reference, ~one cooling zone (analyst)
ONSET_GRID_M = 0.01                 # onset bisections and gauge_trend on a >= 10 mm grid
REPORTING_LIMIT_FACTOR = 1.05       # onset within 5 % of the reporting-threshold height
ISOLATION_MARGIN_M = 0.1            # stripe isolated over [start - margin, end + margin]
ONSET_SEARCH_MAX_M = 50e-6
ONSET_RELATIVE_TOL = 0.015          # geometric bisection to a 1.5 % bracket
RECOVERY_MIN_S = 600.0
RECORD_INTERVAL_S = 2.0
HISTORY_MAX_POINTS = 300
INITIAL_RATE_WINDOW_S = 5.0
SNAPSHOT_TIME_TOL_S = 1e-6          # a snapshot within this of the measured peak time is 'at' it
DEFAULT_NUMERICS = {'axial_cell_m': 0.005, 'radial_cells': 16, 'time_step_s': 1.0}
DEFAULT_XI = 1.0
LITERATURE_BAND_LIFE_S = (20.0, 120.0)
POSITION_TOLERANCE_DEFAULT_M = 0.01
STRIP_POISSON_RATIO = ss.ALUMINIUM_NU
EDGE_OR_CENTRE_FRACTION = 0.15
FAMILY = 'lengthwise'

ROLL_KEYS = ('barrel_length_m', 'conductivity_w_mk', 'density_kg_m3', 'specific_heat_j_kgk',
             'expansion_coefficient_per_k', 'poisson_ratio', 'expansion_constraint')
HEADER_KEYS = ('nozzle_pitch_m', 'standoff_m', 'spray_angle_rad', 'offset_angle_rad',
               'spray_mean_htc_w_m2k', 'background_htc_w_m2k')
HEADER_OPTIONAL = ('footprint_profile', 'footprint_width_m', 'htc_flow_exponent')   # SPEC22
# SPEC29 package 9: the header's nozzle positions or blocks, its side; ``layout`` is derived at
# validation (a validated case read again carries it)
HEADER_LAYOUT_KEYS = ('nozzle_positions_m', 'footprint_widths_m', 'flow_factors', 'blocks',
                      'first_nozzle_position_m', 'side', 'layout',
                      'feed')         # SPEC30 package 7 (kept only when entered)
VENDOR_OVERLAP_MAX_WIDTH_OVER_PITCH = 1.5   # 1.1 to 1.5 nozzle pitches [SN2; SN7; SN13]
FP_FLAG_STAND_IN = 'FOOTPRINT_PROFILE_STAND_IN'
FP_FLAG_EXPONENT = 'SPRAY_FLOW_EXPONENT_APPLIED'
FP_FLAG_WIDE = 'FOOTPRINT_WIDER_THAN_VENDOR_PRACTICE'
FP_TOP_FLAGS = (FP_FLAG_STAND_IN, FP_FLAG_EXPONENT, FP_FLAG_WIDE)
FP_WIDE_NOTE = ('fans overlap more than makers recommend (1.1 to 1.5 nozzle pitches [SN2; SN7; '
                'SN13]); a blocked nozzle is smoothed more than on such a header')
FP_EXPONENT_NOTE = ('cooling is taken as proportional to flow; published exponents are 0.5 to '
                    '1.0, with which the stripe of this partly blocked nozzle would be 7 to 45 % '
                    'smaller [computed]')
WIDTH_REQUIRED = ('roll', 'spray_header', 'coolant_temperature_k')
WIDTH_DEFAULTS = {
    'strip_centre_m': None, 'roll_heat_fraction_per_roll': None,
    'bite_heat_per_width_w_m': None, 'blocked_nozzle_indices': [], 'nozzle_levels': None,
    'events': [], 'numerics': None, 'rolls_carrying_stripe': 1,
    'shape_disturbing_coefficient': None, 'heredity_coefficient': None, 'gap_crown_m': None,
    'entry_crown_m': None, 'incoming_ridges': [], 'coil': None, 'previous_strip_widths_m': [],
    'grinding': None, 'cooling_zone_pitch_m': None, 'deflector_roll_radius_m': None,
    'lateral_compressive_stress_pa': None, 'shape_inputs': None,
    # SPEC17 A5 / X3: arc of the circumference the spray wets [rad]; used only to express the
    # circumferential-mean spray coefficient on a jet-zone basis in thermal_check, never in the
    # roll thermal model
    'spray_wetted_arc_rad': None,
    # SPEC17 A1 / G6: a supplied strip temperature scan across the width (not computed)
    'strip_temperature': None,
    # SPEC17 BT-G4 (screening version): friction / film stripes as a second band source
    'friction_stripe_screen': None,
    # SPEC17 G13: a measured roll ground profile (radius deviation) through the existing transfer
    'roll_ground_profile': None,
    # SPEC18 package 10 (A4, G8): angular layout of sprays and backup contact for the roll
    # surface cycle within one revolution
    'circumferential_layout': None,
    # SPEC19 package 1 (A2 inputs, BT-G12, A1 computed): local state across the width
    'local_coupling': None,
    # SPEC19 package 4 (G5): a closed spray loop with the tool's own control law
    'flatness_control': None,
    # SPEC19 package 5 (A6): emulation of a plant zone step test
    'zone_step_test': None,
    # SPEC19 package 10 (G9): the exit profile wound lane by lane (needs width_model.coil)
    'coil_winding': None,
    # SPEC19 package 11: deflector roll roughness (traction) and the coil temperature
    'deflector_roll_roughness_rq_m': None, 'coil_thermal': None,
    # SPEC19 package 12 (G11): roller alignment survey of the two spans (misalignment, taper)
    'span_alignment': None,
    # SPEC23 package 3 (G1, G2, BT-G2, G15): the roll stack at both feedback levels, beside
    'roll_stack': None,
    # SPEC23 package 6 (G3): the lateral-flow filter of P3-OGA91 eq. 18, an option beside xi
    'lateral_flow': None,
    # SPEC23 package 8 (G7, A7): end loss and surface heaters of the roll thermal model, and the
    # plant's strip-edge tension limit for the edge indicator of the roll stack
    'roll_ends': None,
    # SPEC23 package 9 (L-HEAT-16, L-FRIC-10): a header of 1 to 4 rows per work roll with roles,
    # flow shares, what stays on and a coolant temperature per row; null = the single row of
    # spray_header (no default row layout)
    'spray_rows': None}
CONTINUITY = ('continuous', 'intermittent', 'both')
APPEARANCES = ('gloss_or_shade', 'loose_or_buckle', 'tight', 'stain', 'crease_or_flute')
OBS_V2_BOOL = ('positions_repeat_across_coils', 'positions_change_after_work_roll_change',
               'changes_with_coolant_zone_switching', 'visible_only_after_tension_release',
               'worse_toward_outer_wraps', 'changes_with_tension', 'follows_previous_strip_edges',
               'worse_at_higher_speed')
OBS_V2_KEYS = ('lengthwise_continuity', 'intermittent_duration_s', 'band_width_m',
               'band_spacing_m', 'appearance') + OBS_V2_BOOL
# SPEC9 9.3 (battery foil): OPTIONAL v2 observation fields (absent = null), so existing v2 case
# files keep loading
OBS_FOIL_BOOL = ('worse_at_lower_tension', 'changes_with_ironing_roll_pressure',
                 'changes_with_exit_air_blowoff', 'changes_after_roll_wiper_cleaning',
                 'tracks_speed_changes', 'appeared_after_narrower_coil')
OBS_V2_OPTIONAL = OBS_FOIL_BOOL
OBS_V2_ALL = OBS_V2_KEYS + OBS_V2_OPTIONAL
SHAPE_INPUT_KEYS = ('strip_stiffness_per_width_pa', 'exit_tension_force_sensitivity_per_width_m',
                    'bite_half_length_m', 'provenance')
FOIL_GAUGE_M = 100e-6               # SPEC9 9.2: below this exit gauge the foil-regime block


# ============================================================================= validation
def validate_observation_v2(ob):
    """Validate the v2 lengthwise observation fields (all nullable)."""
    out = {}
    c = ob['lengthwise_continuity']
    if c is not None and c not in CONTINUITY:
        raise ValueError(f'observation.lengthwise_continuity must be one of {CONTINUITY} or null')
    out['lengthwise_continuity'] = c
    a = ob['appearance']
    if a is not None and a not in APPEARANCES:
        raise ValueError(f'observation.appearance must be one of {APPEARANCES} or null')
    out['appearance'] = a
    out['intermittent_duration_s'] = opt_num('observation.intermittent_duration_s',
                                             ob['intermittent_duration_s'], positive=True)
    out['band_width_m'] = opt_num('observation.band_width_m', ob['band_width_m'], positive=True,
                                  hi=10.0)
    out['band_spacing_m'] = opt_num('observation.band_spacing_m', ob['band_spacing_m'],
                                    positive=True, hi=10.0)
    for k in OBS_V2_BOOL + OBS_V2_OPTIONAL:
        v = ob.get(k)
        if v is not None and not isinstance(v, bool):
            raise ValueError(f'observation.{k} must be true, false or null')
        out[k] = v
    return out


def validate_shape_inputs(si):
    """SPEC9 9.1: supplied shape-chain inputs (e.g. from a plant foil model), or None."""
    if si is None:
        return None
    keys('width_model.shape_inputs', si, SHAPE_INPUT_KEYS)
    prov = si['provenance']
    if not isinstance(prov, str) or not prov.strip():
        raise ValueError('width_model.shape_inputs.provenance must be a nonempty string')
    return {'strip_stiffness_per_width_pa': num(
                'width_model.shape_inputs.strip_stiffness_per_width_pa',
                si['strip_stiffness_per_width_pa'], positive=True),
            'exit_tension_force_sensitivity_per_width_m': num(
                'width_model.shape_inputs.exit_tension_force_sensitivity_per_width_m',
                si['exit_tension_force_sensitivity_per_width_m'], nonnegative=True, hi=1.0),
            'bite_half_length_m': num('width_model.shape_inputs.bite_half_length_m',
                                      si['bite_half_length_m'], positive=True, hi=0.1),
            'provenance': prov}


LAYOUT_WHERE = 'width_model.circumferential_layout'
LAYOUT_MAX_SPRAY_ARCS = 6
LAYOUT_ARC_TOL_RAD = 1e-6


def _layout_region(where, r, extra=()):
    keys(where, r, ('start_rad', 'arc_rad') + tuple(extra))
    start = num(f'{where}.start_rad', r['start_rad'])
    arc = num(f'{where}.arc_rad', r['arc_rad'])
    if not 0 <= start < 2 * math.pi:
        raise ValueError(f'{where}.start_rad must be in [0, 2*pi)')
    if not arc > 0:
        raise ValueError(f'{where}.arc_rad must be > 0')
    if start + arc > 2 * math.pi + 1e-12:
        raise ValueError(f'{where}: start_rad + arc_rad ({start + arc:.6g} rad) exceeds one '
                         'revolution (2*pi): the region would pass the bite')
    return {'start_rad': start, 'arc_rad': arc}


def validate_circumferential_layout(lay, wetted_arc=None):
    """SPEC18 package 10: ``{"spray_arcs": [{"start_rad", "arc_rad"}], "backup_contact": null |
    {"start_rad", "arc_rad", "conductance_w_m2k", "backup_surface_temperature_k"},
    "provenance"}``; angles in the direction of rotation from the bite exit, in [0, 2*pi);
    regions sorted, not overlapping one another (the bite is checked against the case-pass
    bite in the section)."""
    if lay is None:
        return None
    w = LAYOUT_WHERE
    keys(w, lay, ('spray_arcs', 'provenance'), ('backup_contact',))
    prov = lay['provenance']
    if not isinstance(prov, str) or not prov.strip():
        raise ValueError(f'{w}.provenance must be a nonempty string')
    arcs = lay['spray_arcs']
    if not isinstance(arcs, list) or not 1 <= len(arcs) <= LAYOUT_MAX_SPRAY_ARCS:
        raise ValueError(f'{w}.spray_arcs must be a list of 1 to {LAYOUT_MAX_SPRAY_ARCS} arcs')
    sprays = [_layout_region(f'{w}.spray_arcs[{i}]', a) for i, a in enumerate(arcs)]
    regions = [(f'spray arc {i}', r) for i, r in enumerate(sprays)]
    bc = lay.get('backup_contact')
    backup = None
    if bc is not None:
        where = f'{w}.backup_contact'
        backup = _layout_region(where, bc, ('conductance_w_m2k', 'backup_surface_temperature_k'))
        backup['conductance_w_m2k'] = num(f'{where}.conductance_w_m2k', bc['conductance_w_m2k'],
                                          positive=True)
        if backup['conductance_w_m2k'] > 1e9:
            raise ValueError(f'{where}.conductance_w_m2k must be <= 1e9 W/m2K')
        backup['backup_surface_temperature_k'] = num(
            f'{where}.backup_surface_temperature_k', bc['backup_surface_temperature_k'],
            lo=200.0, hi=700.0)
        regions.append(('backup contact', backup))
    for i in range(len(sprays) - 1):
        if sprays[i + 1]['start_rad'] < sprays[i]['start_rad']:
            raise ValueError(f'{w}.spray_arcs must be sorted by start_rad')
    for i, (na, a) in enumerate(regions):
        for nb, b in regions[i + 1:]:
            lo = max(a['start_rad'], b['start_rad'])
            hi = min(a['start_rad'] + a['arc_rad'], b['start_rad'] + b['arc_rad'])
            if hi > lo + 1e-12:
                raise ValueError(
                    f'{w}: {na} ({a["start_rad"]:.4g} to {a["start_rad"] + a["arc_rad"]:.4g} '
                    f'rad) overlaps {nb} ({b["start_rad"]:.4g} to '
                    f'{b["start_rad"] + b["arc_rad"]:.4g} rad)')
    total = sum(r['arc_rad'] for r in sprays)
    if wetted_arc is not None and abs(total - wetted_arc) > LAYOUT_ARC_TOL_RAD:
        raise ValueError(f'{w}: the spray arcs must add up to width_model.spray_wetted_arc_rad '
                         f'({total:.6g} rad against {wetted_arc:.6g} rad)')
    return {'spray_arcs': sprays, 'backup_contact': backup, 'provenance': prov}


FC_WHERE = 'width_model.flatness_control'
FC_REQUIRED = ('valve_levels', 'minimum_on_time_s', 'minimum_off_time_s', 'dead_band_i_units',
               'provenance')
FC_DEFAULTS = {'initial_level': None, 'control_zone_nozzles': None, 'integral_gain': 0.1,
               'control_interval_s': 2.0, 'low_order_removed': 2, 'target_i_units': None,
               'supplied_actuators': None, 'horizon_s': 1800.0, 'shapemeter_distance_m': None,
               'display_time_constant_s': 0.0, 'include_local_sources': False,
               'bending_from_roll_stack': False}


# issue 95: how much looser than the middle the target's edges are; written out only when given,
# so a case without it stays as it was
FC_TARGET_EDGE = 'target_edge_i_units'


def _fc_num(key, value, lo, hi, lo_open=False):
    where = f'{FC_WHERE}.{key}'
    words = f'in {"(" if lo_open else "["}{lo:g}, {hi:g}]'
    try:
        v = num(where, value)
    except ValueError:
        raise ValueError(f'{where} must be a number {words}') from None
    if (v <= lo if lo_open else v < lo) or v > hi:
        raise ValueError(f'{where} must be {words}')
    return v


def validate_flatness_control(fc, local_coupling=None):
    """``width_model.flatness_control`` (SPEC19 package 4), or None. Zone counts against the
    shapemeter and nozzle indices are checked in ``check_flatness_control_zones``."""
    if fc is None:
        return None
    w = FC_WHERE
    keys(w, fc, FC_REQUIRED, tuple(FC_DEFAULTS) + (FC_TARGET_EDGE,))
    out = dict(FC_DEFAULTS)
    lv = fc['valve_levels']
    msg = f'{w}.valve_levels must be 2 to 41 strictly increasing values in [0, 1]'
    if not isinstance(lv, list) or not 2 <= len(lv) <= 41:
        raise ValueError(msg)
    try:
        lv = [num(f'{w}.valve_levels[{i}]', v, lo=0.0, hi=1.0) for i, v in enumerate(lv)]
    except ValueError:
        raise ValueError(msg) from None
    if any(b <= a for a, b in zip(lv, lv[1:])):
        raise ValueError(msg)
    out['valve_levels'] = lv
    init = fc.get('initial_level')
    if init is None:
        init = lv[-1]
    elif isinstance(init, bool) or init not in lv:
        raise ValueError(f'{w}.initial_level must be one of valve_levels')
    out['initial_level'] = float(init)
    for k in ('minimum_on_time_s', 'minimum_off_time_s'):
        out[k] = _fc_num(k, fc[k], 0.0, 600.0)
    out['dead_band_i_units'] = _fc_num('dead_band_i_units', fc['dead_band_i_units'], 0.0, 100.0,
                                       True)
    groups = fc.get('control_zone_nozzles')
    if groups is not None:
        gm = f'{w}.control_zone_nozzles must be a list of non-empty, disjoint lists of nozzle ' \
             'indices, or null'
        if not isinstance(groups, list) or not groups:
            raise ValueError(gm)
        seen = set()
        out_g = []
        for i, g in enumerate(groups):
            if not isinstance(g, list) or not g:
                raise ValueError(gm)
            if any(isinstance(x, list) for x in g):
                g = _pair_list(f'{w}.control_zone_nozzles[{i}]', g)   # SPEC23 package 9
                key = {tuple(x) for x in g}
            else:
                g = int_list(f'{w}.control_zone_nozzles[{i}]', g)
                key = set(g)
            if seen & key:
                raise ValueError(gm)
            seen |= key
            out_g.append(g)
        groups = out_g
    out['control_zone_nozzles'] = groups
    if fc.get('integral_gain') is not None:
        out['integral_gain'] = _fc_num('integral_gain', fc['integral_gain'], 0.0, 1.0, True)
    if fc.get('control_interval_s') is not None:
        out['control_interval_s'] = _fc_num('control_interval_s', fc['control_interval_s'],
                                            0.5, 60.0)
    lo = fc.get('low_order_removed', 2)
    if isinstance(lo, bool) or not isinstance(lo, int) or not -1 <= lo <= 4:
        raise ValueError(f'{w}.low_order_removed must be an int in [-1, 4]')
    out['low_order_removed'] = lo
    tg = fc.get('target_i_units')
    if tg is not None:
        tm = f'{w}.target_i_units must be one value in [-200, 200] per shapemeter zone, or null'
        if not isinstance(tg, list):
            raise ValueError(tm)
        try:
            tg = [num(f'{w}.target_i_units[{i}]', v, lo=-200.0, hi=200.0)
                  for i, v in enumerate(tg)]
        except ValueError:
            raise ValueError(tm) from None
    out['target_i_units'] = tg
    if fc.get(FC_TARGET_EDGE) is not None:                   # issue 95
        if tg is not None:
            raise ValueError(f'{w}: give target_i_units (one value per zone) or {FC_TARGET_EDGE} '
                             '(one number for loose edges), not both')
        out[FC_TARGET_EDGE] = _fc_num(FC_TARGET_EDGE, fc[FC_TARGET_EDGE], 0.0, 200.0, True)
    acts = fc.get('supplied_actuators')
    if acts is not None:
        am = (f'{w}.supplied_actuators must be null or 1-4 of {{"name", '
              '"influence_i_units_per_unit": [per zone], "minimum", "maximum"}')
        if not isinstance(acts, list) or not 1 <= len(acts) <= 4:
            raise ValueError(am)
        out_a = []
        for i, a in enumerate(acts):
            keys(f'{w}.supplied_actuators[{i}]', a,
                 ('name', 'influence_i_units_per_unit', 'minimum', 'maximum'))
            if not isinstance(a['name'], str) or not a['name'].strip():
                raise ValueError(f'{w}.supplied_actuators[{i}].name must be a nonempty string')
            inf = num_list(f'{w}.supplied_actuators[{i}].influence_i_units_per_unit',
                           a['influence_i_units_per_unit'], lo=-1e4, hi=1e4)
            mn = num(f'{w}.supplied_actuators[{i}].minimum', a['minimum'])
            mx = num(f'{w}.supplied_actuators[{i}].maximum', a['maximum'])
            if mx <= mn:
                raise ValueError(f'{w}.supplied_actuators[{i}].maximum must exceed minimum')
            out_a.append({'name': a['name'], 'influence_i_units_per_unit': inf,
                          'minimum': mn, 'maximum': mx})
        acts = out_a
    out['supplied_actuators'] = acts
    if fc.get('horizon_s') is not None:
        out['horizon_s'] = _fc_num('horizon_s', fc['horizon_s'], 600.0, 7200.0)
    d = fc.get('shapemeter_distance_m')
    out['shapemeter_distance_m'] = None if d is None else _fc_num('shapemeter_distance_m', d,
                                                                  0.0, 20.0, True)
    if fc.get('display_time_constant_s') is not None:
        out['display_time_constant_s'] = _fc_num('display_time_constant_s',
                                                 fc['display_time_constant_s'], 0.0, 60.0)
    inc = fc.get('include_local_sources', False)
    if not isinstance(inc, bool):
        raise ValueError(f'{w}.include_local_sources must be true or false')
    if inc and local_coupling is None:
        raise ValueError(f'{w}.include_local_sources needs width_model.local_coupling')
    out['include_local_sources'] = inc
    bend = fc.get('bending_from_roll_stack', False)          # SPEC23 package 4
    if bend is None:
        bend = False
    if not isinstance(bend, bool):
        raise ValueError(f'{w}.bending_from_roll_stack must be true or false')
    if bend and any(a['name'].strip() == 'bending' for a in acts or []):
        raise ValueError(f'{w}.supplied_actuators: an actuator named "bending" cannot be '
                         'supplied with bending_from_roll_stack true (the roll stack gives it)')
    out['bending_from_roll_stack'] = bend
    pv = fc['provenance']
    if not isinstance(pv, str) or not pv.strip():
        raise ValueError(f'{w}.provenance must be a nonempty string')
    out['provenance'] = pv
    return out


def _pair_list(where, g):
    """SPEC23 package 9: a control zone given as ``[[row, index], ...]`` (sorted, unique)."""
    out = []
    for j, x in enumerate(g):
        if not isinstance(x, list) or len(x) != 2 or any(
                isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in x):
            raise ValueError(f'{where}[{j}] must be a nozzle index or a [row, index] pair of ints '
                             '>= 0 (all entries of a zone in the same form)')
        out.append([x[0], x[1]])
    return [list(x) for x in sorted({tuple(x) for x in out})]


def _check_row_references(out, barrel_length_m):
    """SPEC23 package 9: every nozzle reference of a width model with ``spray_rows`` is
    ``(row, index)`` (a plain index only with one row); an index beyond its row is refused
    with the row named; the loop and the step test act only on zone-controlled rows."""
    sr = out['spray_rows']
    lay = srw.layout(sr, out['spray_header'], barrel_length_m)
    n_rows = len(sr['rows'])
    if n_rows > 1 and (out['blocked_nozzle_indices'] or out['nozzle_levels'] is not None):
        raise ValueError('width_model.blocked_nozzle_indices and width_model.nozzle_levels refer '
                         'to the single-row header: with several spray rows give them per row '
                         '(width_model.spray_rows.rows[r].nozzle_levels, .blocked_nozzle_indices)')
    if n_rows == 1:
        row = sr['rows'][0]
        if (out['blocked_nozzle_indices'] or out['nozzle_levels'] is not None) and (
                row['blocked_nozzle_indices'] or row['nozzle_levels'] is not None):
            raise ValueError('width_model.spray_rows.rows[0] and the header both give nozzle '
                             'levels or blocked nozzles: give them in one place')
        srw.flat_refs('width_model.blocked_nozzle_indices', lay, None,
                      out['blocked_nozzle_indices'])
        if out['nozzle_levels'] is not None and len(out['nozzle_levels']) != lay['counts'][0]:
            raise ValueError(f'width_model.nozzle_levels needs one level per nozzle '
                             f'({lay["counts"][0]})')
    for i, e in enumerate(out['events']):
        srw.flat_refs(f'width_model.events[{i}]', lay, e.get('row'), e['nozzle_indices'])
    zt = out['zone_step_test']
    if zt is not None:
        flat = srw.flat_refs(ZT_WHERE, lay, zt.get('row'), zt['nozzle_indices'])
        if any(i not in lay['zone_flat'] for i in flat):
            raise ValueError(f'{ZT_WHERE}: row {lay["row_of"][flat[0]][0]} is not zone-controlled; '
                             'the step test acts only on rows the zone valves switch')
    fc = out['flatness_control']
    if fc is not None and fc['control_zone_nozzles'] is not None:
        _fc_flat_groups(fc['control_zone_nozzles'], lay)


def _fc_flat_groups(groups, lay):
    """Flat indices of entered control zones on a header of rows (validated: zone-controlled
    rows only, disjoint)."""
    out, seen = [], set()
    for k, g in enumerate(groups):
        where = f'{FC_WHERE}.control_zone_nozzles[{k}]'
        if g and isinstance(g[0], list):
            flat = []
            for r, i in g:
                flat += srw.flat_refs(where, lay, r, [i])
        else:
            flat = srw.flat_refs(where, lay, None, g)
        for i in flat:
            if i not in lay['zone_flat']:
                r, j = lay['row_of'][i]
                raise ValueError(f'{where}: nozzle {j} of row {r} is on a row the zone valves do '
                                 'not switch; the flatness loop acts only on zone-controlled rows')
        if seen & set(flat):
            raise ValueError(f'{FC_WHERE}.control_zone_nozzles must be disjoint')
        seen |= set(flat)
        out.append(sorted(flat))
    return out


ZT_WHERE = 'width_model.zone_step_test'
ZT_DEFAULT_WINDOWS_S = (20.0, 40.0, 60.0)


def _zt_num(key, value, lo, hi, lo_open=False):
    where = f'{ZT_WHERE}.{key}'
    words = f'in {"(" if lo_open else "["}{lo:g}, {hi:g}]'
    try:
        v = num(where, value)
    except ValueError:
        raise ValueError(f'{where} must be a number {words}') from None
    if (v <= lo if lo_open else v < lo) or v > hi:
        raise ValueError(f'{where} must be {words}')
    return v


def validate_zone_step_test(st):
    """``width_model.zone_step_test`` (SPEC19 package 5), or None."""
    if st is None:
        return None
    w = ZT_WHERE
    keys(w, st, ('nozzle_indices', 'provenance'),
         ('level', 'hold_s', 'fit_windows_s', 'time_step_s', 'shapemeter_distance_m',
          'display_time_constant_s', 'row'))
    idx = st['nozzle_indices']
    if not isinstance(idx, list) or not idx:
        raise ValueError(f'{w}.nozzle_indices must be a non-empty list of nozzle indices')
    idx = int_list(f'{w}.nozzle_indices', idx)
    out = {'nozzle_indices': idx,
           'level': _zt_num('level', st.get('level', 0.0), 0.0, 1.0),
           'hold_s': _zt_num('hold_s', st.get('hold_s', 60.0), 10.0, 3600.0),
           'time_step_s': _zt_num('time_step_s', st.get('time_step_s', 0.5), 0.1, 5.0),
           'shapemeter_distance_m': None,
           'display_time_constant_s': _zt_num('display_time_constant_s',
                                              st.get('display_time_constant_s', 1.0), 0.0,
                                              60.0)}
    if st.get('row') is not None:          # SPEC23 package 9: the row of the switched nozzles
        out['row'] = st['row']
    if st.get('shapemeter_distance_m') is not None:
        out['shapemeter_distance_m'] = _zt_num('shapemeter_distance_m',
                                               st['shapemeter_distance_m'], 0.0, 20.0, True)
    wins = st.get('fit_windows_s')
    if wins is None:
        wins = [x for x in ZT_DEFAULT_WINDOWS_S if x <= out['hold_s']] or [out['hold_s']]
    else:
        wm = (f'{w}.fit_windows_s must be 1 to 6 increasing values in [10, hold_s '
              f'({out["hold_s"]:g} s)]')
        if not isinstance(wins, list) or not 1 <= len(wins) <= 6:
            raise ValueError(wm)
        try:
            wins = [num(f'{w}.fit_windows_s[{i}]', v, lo=10.0, hi=out['hold_s'])
                    for i, v in enumerate(wins)]
        except ValueError:
            raise ValueError(wm) from None
        if any(b <= a for a, b in zip(wins, wins[1:])):
            raise ValueError(wm)
    out['fit_windows_s'] = [float(x) for x in wins]
    pv = st['provenance']
    if not isinstance(pv, str) or not pv.strip():
        raise ValueError(f'{w}.provenance must be a nonempty string')
    out['provenance'] = pv
    return out


def check_flatness_control_zones(w, shapemeter):
    """Zone-count checks of ``width_model.flatness_control`` against the shapemeter and the
    header (called by the case validation once both sections are validated)."""
    zt = w.get('zone_step_test')
    if zt is not None and w.get('spray_rows') is None:     # rows: _check_row_references
        count = len(_header(w).nozzle_positions(w['roll']['barrel_length_m']))
        if max(zt['nozzle_indices']) >= count:
            raise ValueError(f'{ZT_WHERE}.nozzle_indices: nozzle index '
                             f'{max(zt["nozzle_indices"])} out of range (header has {count} '
                             'nozzles)')
    fc = w['flatness_control']
    if fc is None:
        return
    n = shapemeter['zone_count']
    if fc['target_i_units'] is not None and len(fc['target_i_units']) != n:
        raise ValueError(f'{FC_WHERE}.target_i_units must be one value in [-200, 200] per '
                         f'shapemeter zone ({n}), or null')
    for i, a in enumerate(fc['supplied_actuators'] or []):
        if len(a['influence_i_units_per_unit']) != n:
            raise ValueError(f'{FC_WHERE}.supplied_actuators[{i}].influence_i_units_per_unit '
                             f'needs one value per shapemeter zone ({n})')
    count = len(_header(w).nozzle_positions(w['roll']['barrel_length_m']))
    for g in (fc['control_zone_nozzles'] if w.get('spray_rows') is None else None) or []:
        if max(g) >= count:
            raise ValueError(f'{FC_WHERE}.control_zone_nozzles: nozzle index {max(g)} out of '
                             f'range (header has {count} nozzles)')


def validate_width_model(w, pass_):
    if not isinstance(w, dict):
        raise ValueError('width_model must be a JSON object or null')
    keys('width_model', w, WIDTH_REQUIRED, tuple(WIDTH_DEFAULTS))
    out = dict(WIDTH_DEFAULTS)
    keys('width_model.roll', w['roll'], ROLL_KEYS)
    roll = {k: num(f'width_model.roll.{k}', w['roll'][k]) for k in ROLL_KEYS
            if k != 'expansion_constraint'}
    if w['roll']['expansion_constraint'] not in rt.EXPANSION_CONSTRAINTS:
        raise ValueError(f'width_model.roll.expansion_constraint must be one of '
                         f'{rt.EXPANSION_CONSTRAINTS}')
    roll['expansion_constraint'] = w['roll']['expansion_constraint']
    out['roll'] = roll
    # SPEC29 package 9: with nozzle positions or blocks the pitch is derived (the mean spacing)
    hs = w['spray_header']
    with_layout = srw.has_layout(hs)
    req = tuple(k for k in HEADER_KEYS if not (with_layout and k == 'nozzle_pitch_m'))
    keys('width_model.spray_header', hs, req, HEADER_OPTIONAL + HEADER_LAYOUT_KEYS
         + (('nozzle_pitch_m',) if with_layout else ()))
    out['spray_header'] = {k: num(f'width_model.spray_header.{k}', hs[k]) for k in req}
    # SPEC22: optional header keys, kept in the validated case only when given
    if hs.get('footprint_profile') is not None:
        if hs['footprint_profile'] not in rt.FOOTPRINT_PROFILES:
            raise ValueError('width_model.spray_header.footprint_profile must be "tophat" or '
                             '"parabolic"')
        out['spray_header']['footprint_profile'] = hs['footprint_profile']
    if hs.get('footprint_width_m') is not None:
        v = hs['footprint_width_m']
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) \
                or not 0 < v <= 5.0:
            raise ValueError('width_model.spray_header.footprint_width_m (the pattern width '
                             'along the barrel) must be > 0 and <= 5 m')
        out['spray_header']['footprint_width_m'] = float(v)
    if hs.get('htc_flow_exponent') is not None:
        v = hs['htc_flow_exponent']
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0.5 <= v <= 1.0:
            raise ValueError('width_model.spray_header.htc_flow_exponent must be in [0.5, 1.0]')
        out['spray_header']['htc_flow_exponent'] = float(v)
    _validate_header_layout(hs, out['spray_header'], roll['barrel_length_m'])
    out['coolant_temperature_k'] = num('width_model.coolant_temperature_k',
                                       w['coolant_temperature_k'])
    for k in ('strip_centre_m', 'roll_heat_fraction_per_roll', 'bite_heat_per_width_w_m',
              'shape_disturbing_coefficient', 'heredity_coefficient', 'gap_crown_m',
              'entry_crown_m', 'cooling_zone_pitch_m', 'deflector_roll_radius_m',
              'lateral_compressive_stress_pa'):
        out[k] = opt_num(f'width_model.{k}', w.get(k))
    if out['deflector_roll_radius_m'] is not None and out['deflector_roll_radius_m'] <= 0:
        raise ValueError('width_model.deflector_roll_radius_m must be positive')
    arc = w.get('spray_wetted_arc_rad')
    if arc is not None:
        arc = num('width_model.spray_wetted_arc_rad', arc)
        if not 0 < arc <= 2 * math.pi:
            raise ValueError('width_model.spray_wetted_arc_rad must be in (0, 2*pi]')
    out['spray_wetted_arc_rad'] = arc
    out['strip_temperature'] = _validate_strip_temperature(w.get('strip_temperature'),
                                                           roll['barrel_length_m'])
    out['friction_stripe_screen'] = _validate_friction_screen(w.get('friction_stripe_screen'),
                                                              roll['barrel_length_m'])
    out['roll_ground_profile'] = _validate_roll_profile(w.get('roll_ground_profile'),
                                                        roll['barrel_length_m'])
    out['circumferential_layout'] = validate_circumferential_layout(
        w.get('circumferential_layout'), arc)
    out['local_coupling'] = band_local.validate_local_coupling(w.get('local_coupling'))
    out['flatness_control'] = validate_flatness_control(w.get('flatness_control'),
                                                        out['local_coupling'])
    out['zone_step_test'] = validate_zone_step_test(w.get('zone_step_test'))
    out['blocked_nozzle_indices'] = int_list('width_model.blocked_nozzle_indices',
                                             w.get('blocked_nozzle_indices', []))
    if w.get('nozzle_levels') is not None:
        out['nozzle_levels'] = num_list('width_model.nozzle_levels', w['nozzle_levels'],
                                        lo=0.0, hi=1.0)
    events = []
    for i, e in enumerate(_listv('width_model.events', w.get('events', []))):
        keys(f'width_model.events[{i}]', e, ('start_s', 'duration_s', 'nozzle_indices', 'level'),
             ('label', 'row'))
        label = e.get('label')
        if label is not None and (not isinstance(label, str) or not label.strip()):
            raise ValueError(f'width_model.events[{i}].label must be a nonempty string or null')
        idx = int_list(f'width_model.events[{i}].nozzle_indices', e['nozzle_indices'])
        if not idx:
            raise ValueError(f'width_model.events[{i}].nozzle_indices must not be empty')
        events.append({'start_s': num(f'width_model.events[{i}].start_s', e['start_s'],
                                      nonnegative=True),
                       'duration_s': num(f'width_model.events[{i}].duration_s', e['duration_s'],
                                         positive=True, hi=1e5),
                       'nozzle_indices': idx,
                       'level': num(f'width_model.events[{i}].level', e['level'], lo=0.0,
                                    hi=1.0),
                       'label': label})
        if e.get('row') is not None:        # SPEC23 package 9: (row, index) references
            events[-1]['row'] = e['row']
    out['events'] = events
    if w.get('numerics') is not None:
        keys('width_model.numerics', w['numerics'], ('axial_cell_m', 'radial_cells',
                                                     'time_step_s'))
        n = w['numerics']
        rc = n['radial_cells']
        if isinstance(rc, bool) or not isinstance(rc, int) or not 3 <= rc <= 200:
            raise ValueError('width_model.numerics.radial_cells must be an int in [3, 200]')
        out['numerics'] = {'axial_cell_m': num('width_model.numerics.axial_cell_m',
                                               n['axial_cell_m'], positive=True),
                           'radial_cells': rc,
                           'time_step_s': num('width_model.numerics.time_step_s',
                                              n['time_step_s'], positive=True)}
    nr = w.get('rolls_carrying_stripe', 1)
    if nr not in (1, 2) or isinstance(nr, bool):
        raise ValueError('width_model.rolls_carrying_stripe must be 1 or 2')
    out['rolls_carrying_stripe'] = nr
    ridges = []
    for i, r in enumerate(_listv('width_model.incoming_ridges', w.get('incoming_ridges', []))):
        keys(f'width_model.incoming_ridges[{i}]', r, ('position_m', 'height_m', 'width_m'))
        ridges.append({'position_m': num(f'width_model.incoming_ridges[{i}].position_m',
                                         r['position_m'], nonnegative=True),
                       'height_m': num(f'width_model.incoming_ridges[{i}].height_m',
                                       r['height_m'], positive=True, hi=1e-3),
                       'width_m': num(f'width_model.incoming_ridges[{i}].width_m',
                                      r['width_m'], positive=True, hi=10.0)})
    out['incoming_ridges'] = ridges
    coil = w.get('coil')
    if coil is not None:
        keys('width_model.coil', coil, ('inner_radius_m', 'outer_radius_m',
                                        'winding_tension_pa', 'compaction_factor'))
        out['coil'] = {'inner_radius_m': num('width_model.coil.inner_radius_m',
                                             coil['inner_radius_m'], positive=True),
                       'outer_radius_m': num('width_model.coil.outer_radius_m',
                                             coil['outer_radius_m'], positive=True),
                       'winding_tension_pa': num('width_model.coil.winding_tension_pa',
                                                 coil['winding_tension_pa'], nonnegative=True),
                       'compaction_factor': opt_num('width_model.coil.compaction_factor',
                                                    coil['compaction_factor'], positive=True,
                                                    hi=1.0)}
        if out['coil']['outer_radius_m'] <= out['coil']['inner_radius_m']:
            raise ValueError('width_model.coil.outer_radius_m must exceed inner_radius_m')
    else:
        out['coil'] = None
    out['coil_winding'] = validate_coil_winding(
        w.get('coil_winding'), out.get('coil'),
        exit_thickness_m=(pass_ or {}).get('exit_thickness_m') if isinstance(pass_, dict)
        else None)
    out['coil_thermal'] = validate_coil_thermal(w.get('coil_thermal'), out['coil_winding'])
    if out['coil_thermal'] is not None and out.get('coil') is None:
        raise ValueError('width_model.coil_thermal needs width_model.coil')
    out['deflector_roll_roughness_rq_m'] = opt_num('width_model.deflector_roll_roughness_rq_m',
                                                   w.get('deflector_roll_roughness_rq_m'),
                                                   positive=True, hi=1e-4)
    out['span_alignment'] = validate_span_alignment(w.get('span_alignment'),
                                                    out['deflector_roll_radius_m'])
    out['shape_inputs'] = validate_shape_inputs(w.get('shape_inputs'))
    out['roll_stack'] = band_roll_stack.validate(w.get('roll_stack'), roll['barrel_length_m'],
                                                 pass_['width_m'], out['roll_ground_profile'],
                                                 entry_thickness_m=pass_['entry_thickness_m'],
                                                 entry_crown_m=out['entry_crown_m'],
                                                 strip_centre_m=out['strip_centre_m'])
    out['lateral_flow'] = validate_lateral_flow(w.get('lateral_flow'))
    out['roll_ends'] = validate_roll_ends(w.get('roll_ends'), roll['barrel_length_m'])
    out['previous_strip_widths_m'] = num_list('width_model.previous_strip_widths_m',
                                              w.get('previous_strip_widths_m', []),
                                              positive=True)
    g = w.get('grinding')
    if g is not None:
        keys('width_model.grinding', g, ('traverse_speed_m_s', 'roll_rotation_hz'))
        out['grinding'] = {k: num(f'width_model.grinding.{k}', g[k], positive=True) for k in g}
    # physics-domain checks that need the module objects
    roll_obj = _roll(out, pass_['work_roll_radius_m'])
    header = _header(out)
    try:
        roll_obj.validate()
        header.validate()
        count = len(header.nozzle_positions(roll_obj.barrel_length_m))
    except ValueError as exc:
        raise ValueError(f'width_model: {exc}') from exc
    out['spray_rows'] = srw.validate(w.get('spray_rows'), out['spray_header'],
                                     roll['barrel_length_m'], w.get('local_coupling'))
    if out['spray_rows'] is not None:
        _check_row_references(out, roll['barrel_length_m'])
        return out
    for i in out['blocked_nozzle_indices'] + [j for e in events for j in e['nozzle_indices']]:
        if i >= count:
            raise ValueError(f'width_model nozzle index {i} out of range (header has {count} '
                             'nozzles)')
    for i, e in enumerate(events):
        if 'row' in e:
            raise ValueError(f'width_model.events[{i}].row needs width_model.spray_rows (a '
                             'header of rows)')
    zt = out['zone_step_test']
    if zt is not None and 'row' in zt:
        raise ValueError(f'{ZT_WHERE}.row needs width_model.spray_rows (a header of rows)')
    fc = out['flatness_control']
    if fc is not None and any(not isinstance(i, int) for g in fc['control_zone_nozzles'] or []
                              for i in g):
        raise ValueError(f'{FC_WHERE}.control_zone_nozzles: [row, index] pairs need '
                         'width_model.spray_rows (a header of rows)')
    if out['nozzle_levels'] is not None and len(out['nozzle_levels']) != count:
        raise ValueError(f'width_model.nozzle_levels needs one level per nozzle ({count})')
    if out['rolls_carrying_stripe'] not in (1, 2):
        raise ValueError('width_model.rolls_carrying_stripe must be 1 or 2')
    return out


def validate_lateral_flow(lf):
    """SPEC23 package 6: ``width_model.lateral_flow`` = null or ``{"beta": (0, 1],
    "provenance": text}``. ``beta`` has no default: the one published value, 0.05, is for steel
    [P3-OGA91 FT eq. 18]."""
    if lf is None:
        return None
    keys('width_model.lateral_flow', lf, ('beta', 'provenance'))
    beta = num('width_model.lateral_flow.beta', lf['beta'])
    if not 0 < beta <= 1:
        raise ValueError('width_model.lateral_flow.beta must be in (0, 1] (the one published '
                         'value, 0.05, is for steel)')
    prov = lf['provenance']
    if not isinstance(prov, str) or not prov.strip():
        raise ValueError('width_model.lateral_flow.provenance must be a nonempty text (where '
                         'beta comes from)')
    return {'beta': beta, 'provenance': prov}


RE_WHERE = 'width_model.roll_ends'
RE_KEYS = ('end_htc_w_m2k', 'end_temperature_k', 'heaters', 'edge_tension_limit_pa')


def validate_roll_ends(re_, barrel_length_m):
    """SPEC23 package 8: ``width_model.roll_ends`` = null or ``{"end_htc_w_m2k": number or
    [z = 0, z = L] (default 0: adiabatic), "end_temperature_k": null (the coolant temperature) or
    a number, "heaters": [{"start_m", "end_m", "power_w"}] (barrel coordinate; W into ONE work
    roll's surface over the zone, circumferential mean; at most 4, inside the barrel, not
    overlapping), "edge_tension_limit_pa": null or > 0 (the largest edge tension ABOVE the mean
    exit tension the plant accepts; no default), "provenance": text}``."""
    if re_ is None:
        return None
    w = RE_WHERE
    keys(w, re_, ('provenance',), RE_KEYS)
    prov = re_['provenance']
    if not isinstance(prov, str) or not prov.strip():
        raise ValueError(f'{w}.provenance must be a nonempty text (where the end data come from)')
    hv = re_.get('end_htc_w_m2k', 0.0)
    if isinstance(hv, list):
        if len(hv) != 2:
            raise ValueError(f'{w}.end_htc_w_m2k must be one number or two numbers [z = 0, '
                             'z = L]')
        pair = [num(f'{w}.end_htc_w_m2k[{i}]', v, nonnegative=True, hi=rt.END_HTC_MAX_W_M2K)
                for i, v in enumerate(hv)]
    else:
        v = num(f'{w}.end_htc_w_m2k', hv, nonnegative=True, hi=rt.END_HTC_MAX_W_M2K)
        pair = [v, v]
    te = opt_num(f'{w}.end_temperature_k', re_.get('end_temperature_k'), lo=200.0, hi=600.0)
    hs = re_.get('heaters', [])
    if not isinstance(hs, list) or len(hs) > rt.END_HEATERS_MAX:
        raise ValueError(f'{w}.heaters must be a list of at most {rt.END_HEATERS_MAX} heaters')
    heaters = []
    for i, h in enumerate(hs):
        hw = f'{w}.heaters[{i}]'
        keys(hw, h, rt.HEATER_KEYS)
        a = num(f'{hw}.start_m', h['start_m'], nonnegative=True)
        b = num(f'{hw}.end_m', h['end_m'], positive=True)
        pw = num(f'{hw}.power_w', h['power_w'], nonnegative=True, hi=rt.HEATER_POWER_MAX_W)
        if b <= a:
            raise ValueError(f'{hw}.end_m must exceed start_m (a heater zone has a length)')
        if b > barrel_length_m * (1 + 1e-12):
            raise ValueError(f'{hw} must lie on the barrel: end_m {b:.6g} m is beyond the barrel '
                             f'end at {barrel_length_m:.6g} m')
        heaters.append({'start_m': a, 'end_m': b, 'power_w': pw})
    order = sorted(range(len(heaters)), key=lambda i: heaters[i]['start_m'])
    for i, j in zip(order, order[1:]):
        if heaters[j]['start_m'] < heaters[i]['end_m']:
            raise ValueError(f'{w}.heaters[{i}] and heaters[{j}] overlap '
                             f'({heaters[i]["start_m"]:.6g} to {heaters[i]["end_m"]:.6g} m and '
                             f'{heaters[j]["start_m"]:.6g} to {heaters[j]["end_m"]:.6g} m)')
    lim = opt_num(f'{w}.edge_tension_limit_pa', re_.get('edge_tension_limit_pa'), positive=True,
                  hi=1e9)
    return {'end_htc_w_m2k': pair, 'end_temperature_k': te, 'heaters': heaters,
            'edge_tension_limit_pa': lim, 'provenance': prov}


def roll_ends_object(w):
    """``roll_thermal.RollEnds`` of a validated width model, or None without
    ``width_model.roll_ends`` (then every thermal call is the adiabatic one, bit for bit)."""
    re_ = w.get('roll_ends')
    if re_ is None:
        return None
    return rt.RollEnds(end_htc_w_m2k=tuple(re_['end_htc_w_m2k']),
                       end_temperature_k=re_['end_temperature_k'],
                       heaters=tuple(dict(h) for h in re_['heaters']))


SPAN_ALIGNMENT_SPAN_KEYS = ('misalignment_m_per_m', 'taper_radius_difference_m',
                            'roller_radius_m', 'roller')
SPAN_ROLLER_KEYS = ('outer_diameter_m', 'wall_thickness_m', 'face_length_m',
                    'youngs_modulus_pa', 'wrap_angle_rad')
SPAN_LATERAL_BASIS_COMPUTED = 'computed from span_alignment (misalignment and taper only)'
SPAN_LATERAL_BASIS_SUPPLIED = 'supplied'
SPAN_COMPUTED_OBSERVED_NOTE = '(lateral stress computed from the entered roller alignment)'


def validate_span_alignment(sa, deflector_radius):
    """``width_model.span_alignment`` (SPEC19 package 12): None, or ``{"entry_span": S |
    null, "exit_span": S | null, "provenance"}`` from a roller alignment survey. Misalignment
    in m per m (a survey reading in mm per metre divided by 1000), taper as the roller radius
    difference over the strip width."""
    if sa is None:
        return None
    where = 'width_model.span_alignment'
    if not isinstance(sa, dict):
        raise ValueError(f'{where} must be a JSON object or null')
    keys(where, sa, ('provenance',), ('entry_span', 'exit_span'))
    prov = sa['provenance']
    if not isinstance(prov, str) or not prov.strip():
        raise ValueError(f'{where}.provenance must be a nonempty text (e.g. the date and '
                         'method of the roller alignment survey)')
    out = {'provenance': prov}
    for name in ('entry_span', 'exit_span'):
        sp = sa.get(name)
        if sp is None:
            out[name] = None
            continue
        ws = f'{where}.{name}'
        keys(ws, sp, (), SPAN_ALIGNMENT_SPAN_KEYS)
        m = sp.get('misalignment_m_per_m')
        if m is not None:
            if isinstance(m, bool) or not isinstance(m, (int, float)) or not math.isfinite(m) \
                    or not 0 <= m <= 0.1:
                raise ValueError(f'{ws}.misalignment_m_per_m is the roller misalignment in m '
                                 'per m: 0 to 0.1 (0 to 100 mm per metre; a survey reading '
                                 'of 0.5 mm/m is entered as 0.0005)')
            m = float(m)
        dr = sp.get('taper_radius_difference_m')
        if dr is not None:
            if isinstance(dr, bool) or not isinstance(dr, (int, float)) \
                    or not math.isfinite(dr) or not 0 <= dr <= 1e-3:
                raise ValueError(f'{ws}.taper_radius_difference_m is the roller radius '
                                 'difference across the strip width: 0 to 0.001 m (0 to 1 mm; '
                                 'a 10 um taper from the roller grinding report is 1e-05)')
            dr = float(dr)
        rr = opt_num(f'{ws}.roller_radius_m', sp.get('roller_radius_m'), positive=True,
                     hi=5.0)
        if dr is not None and rr is None and deflector_radius is None:
            raise ValueError(f'{ws}.taper_radius_difference_m needs the roller radius: give '
                             f'{ws}.roller_radius_m or width_model.deflector_roll_radius_m')
        roller = sp.get('roller')
        if roller is not None:
            keys(f'{ws}.roller', roller, SPAN_ROLLER_KEYS)
            wr_ = f'{ws}.roller'
            d = num(f'{wr_}.outer_diameter_m', roller['outer_diameter_m'], positive=True,
                    hi=5.0)
            roller = {'outer_diameter_m': d,
                      'wall_thickness_m': num(f'{wr_}.wall_thickness_m',
                                              roller['wall_thickness_m'], positive=True,
                                              hi=d / 2),
                      'face_length_m': num(f'{wr_}.face_length_m', roller['face_length_m'],
                                           positive=True, hi=20.0),
                      'youngs_modulus_pa': num(f'{wr_}.youngs_modulus_pa',
                                               roller['youngs_modulus_pa'], lo=1e9, hi=1e13),
                      'wrap_angle_rad': num(f'{wr_}.wrap_angle_rad', roller['wrap_angle_rad'],
                                            positive=True, hi=math.pi)}
        out[name] = {'misalignment_m_per_m': m, 'taper_radius_difference_m': dr,
                     'roller_radius_m': rr, 'roller': roller}
    return out


def _listv(where, value):
    if not isinstance(value, list):
        raise ValueError(f'{where} must be a list')
    return value


def _roll(w, radius):
    r = w['roll']
    return rt.RollThermalProperties(
        radius_m=radius, barrel_length_m=r['barrel_length_m'], density_kg_m3=r['density_kg_m3'],
        specific_heat_j_kgk=r['specific_heat_j_kgk'], conductivity_w_mk=r['conductivity_w_mk'],
        expansion_coefficient_per_k=r['expansion_coefficient_per_k'],
        poisson_ratio=r['poisson_ratio'])


def _validate_header_layout(hs, out, barrel_length_m):
    """SPEC29 package 9: the header's nozzle positions or blocks and its side, written into
    the validated header ``out`` only when entered: the entered keys, ``layout`` (derived) and
    ``nozzle_pitch_m`` = the mean spacing (display only)."""
    where = 'width_model.spray_header'
    if hs.get('first_nozzle_position_m') is not None and hs.get('blocks') is None:
        raise ValueError(f'{where}.first_nozzle_position_m goes with blocks (an equal header is '
                         'centred on the barrel; a row of width_model.spray_rows takes its own)')
    got = srw.validate_layout(where, hs, barrel_length_m, out)
    if got is not None:
        entered, lay = got
        srw.check_entered_pitch(where, hs, lay)
        out.update(entered)
        out['nozzle_pitch_m'] = lay['mean_spacing_m']
        out['layout'] = lay
    # SPEC30 package 7: a header fed from one end; without a layout the feed makes one of the
    # header's own equal nozzles (the equal-header path is untouched without a feed)
    feed = srw.validate_feed(where, hs.get('feed'))
    if feed is not None:
        out['layout'] = srw.feed_layout(where, hs, out.get('layout'), out['nozzle_pitch_m'], None,
                                        barrel_length_m, out, feed)
        out['feed'] = feed
    side = srw.validate_side(where, hs.get('side'))
    if side is not None:
        out['side'] = side


def _header(w):
    h = w['spray_header']
    return rt.SprayHeader(nozzle_pitch_m=h['nozzle_pitch_m'], standoff_m=h['standoff_m'],
                          spray_angle_rad=h['spray_angle_rad'],
                          offset_angle_rad=h['offset_angle_rad'],
                          spray_mean_htc_w_m2k=h['spray_mean_htc_w_m2k'],
                          background_htc_w_m2k=h['background_htc_w_m2k'],
                          **header_options(h))


def header_options(h):
    """The SPEC22 header options of a validated ``spray_header`` dict (only those given);
    SPEC29 package 9: the layout object where one is entered."""
    out = {k: h[k] for k in HEADER_OPTIONAL if h.get(k) is not None}
    if h.get('layout') is not None:
        out['layout'] = srw.layout_object(h['layout'])
    return out


def _block_pairs(header):
    """SPEC29 package 9: per block (or run of equal gaps of entered positions) of a header with
    a layout, its words, its spacing and the footprint width of its nozzles over that spacing
    (the largest in the block)."""
    lay = header.layout
    widths = header.nozzle_footprint_widths_m(len(lay.positions_m))
    out = []
    for first, last, spacing, words in lay.groups:
        w = max(widths[first:last + 1])
        out.append({'block': words, 'spacing_m': spacing, 'footprint_width_m': w,
                    'footprint_width_over_spacing': w / spacing})
    return out


def header_description(header, feed=None):
    """The footprint keys reported with the thermal section and the spray layout. SPEC29
    package 9: with a layout the ratio is the largest footprint over spacing of its blocks (the
    mean spacing would hide a block), and the blocks are listed. SPEC30 package 7: the feed of
    the header where one is entered (added key)."""
    if feed is not None:
        return dict(header_description(header), feed={
            'end': feed['end'], 'pressure_fall_fraction': feed['pressure_fall_fraction'],
            'provenance': feed['provenance'], 'words': srw.feed_words(feed)})
    if header.layout is not None:
        blocks = _block_pairs(header)
        return {'footprint_profile': header.footprint_profile,
                'footprint_width_source': header.footprint_width_source,
                'footprint_width_over_pitch': max(b['footprint_width_over_spacing']
                                                  for b in blocks),
                'footprint_width_over_spacing_by_block': blocks,
                'htc_flow_exponent': header.htc_flow_exponent}
    return {'footprint_profile': header.footprint_profile,
            'footprint_width_source': header.footprint_width_source,
            'footprint_width_over_pitch': header.effective_footprint_width_m
            / header.nozzle_pitch_m,
            'htc_flow_exponent': header.htc_flow_exponent}


def one_sided_block(w, steady):
    """``width.thermal_steady.one_sided`` (SPEC30 package 7): the largest difference of the
    healthy radius growth from its mirror about the strip centre on the strip, where, and
    whether it switches the full-length roll model on (above ``ONE_SIDED_GROWTH_M``, with a
    roll stack that includes the thermal camber). The difference comes from the iterated
    steady roll temperature; it is stored at 5 significant digits (the trigger reads it
    unrounded)."""
    d, at = band_roll_stack.mirror_difference(steady)
    rsi = w.get('roll_stack') or {}
    lim = band_roll_stack.ONE_SIDED_GROWTH_M
    switches = d > lim and bool(rsi.get('include_thermal_camber'))
    um = f'{d * 1e6:.2g} µm'
    if switches:
        s = (f'The header cools one side more: the healthy roll growth differs from its mirror '
             f'by up to {um}. The roll stack is solved over the full barrel length.')
    elif d > lim:
        s = (f'The header cools one side more: the healthy roll growth differs from its mirror '
             f'by up to {um}. No roll stack with the thermal camber reads it.')
    else:
        s = ('The healthy roll growth is symmetric about the strip centre within 0.01 µm: the '
             'half roll model applies.')
    return {'largest_mirror_difference_m': float(f'{d:.5g}'), 'at_m': at,
            'threshold_m': lim, 'switches_full_length': switches, 'sentence': s}


def header_flags(header):
    flags = []
    if header.footprint_profile != 'tophat':
        flags.append(FP_FLAG_STAND_IN)
    if header.htc_flow_exponent != 1.0:
        flags.append(FP_FLAG_EXPONENT)
    if header.layout is not None:     # SPEC29 package 9: per block
        if any(b['footprint_width_over_spacing'] > VENDOR_OVERLAP_MAX_WIDTH_OVER_PITCH
               for b in _block_pairs(header)):
            flags.append(FP_FLAG_WIDE)
        return flags
    if header.effective_footprint_width_m / header.nozzle_pitch_m > \
            VENDOR_OVERLAP_MAX_WIDTH_OVER_PITCH:
        flags.append(FP_FLAG_WIDE)
    return flags


def wide_blocks(header):
    """SPEC29 package 9: the blocks whose fans overlap more than makers recommend (named in
    the note beside FP_FLAG_WIDE); empty without a layout."""
    if header.layout is None:
        return []
    return [b['block'] for b in _block_pairs(header)
            if b['footprint_width_over_spacing'] > VENDOR_OVERLAP_MAX_WIDTH_OVER_PITCH]


# ============================================================================= helpers
def _interp(xs, ys, x):
    return rt._interp(xs, ys, x)   # same linear interpolation as the thermal model


def _runs(z, values, threshold):
    """Contiguous same-sign runs with |value| > threshold (stripes of a difference profile)."""
    out, i, n = [], 0, len(z)
    while i < n:
        if abs(values[i]) <= threshold:
            i += 1
            continue
        sgn = values[i] > 0
        j = i
        while j + 1 < n and abs(values[j + 1]) > threshold and (values[j + 1] > 0) == sgn:
            j += 1
        k = max(range(i, j + 1), key=lambda m: abs(values[m]))
        half = abs(values[k]) / 2
        a = k
        while a > i and abs(values[a - 1]) >= half:
            a -= 1
        b = k
        while b < j and abs(values[b + 1]) >= half:
            b += 1
        start = (z[i - 1] + z[i]) / 2 if i > 0 else z[i]
        end = (z[j] + z[j + 1]) / 2 if j + 1 < n else z[j]
        out.append({'start_m': start, 'end_m': end, 'center_m': (start + end) / 2,
                    'width_m': end - start, 'peak_deviation_m': values[k],
                    'peak_position_m': z[k],
                    'width_at_half_peak_m': (z[b] - z[a]) + (z[1] - z[0]),
                    'sign': 'HOT_HIGH' if sgn else 'COLD_LOW'})
        i = j + 1
    return out


def _moving_average_local(z, values, windows):
    """SPEC29 package 9: ``_moving_average`` with its own window at each sample (the local
    nozzle spacing of a header of mixed spacing)."""
    dz = z[1] - z[0]
    n = len(values)
    out = []
    for i in range(n):
        half = windows[i] / 2 / dz
        reach = int(math.ceil(half + 0.5))
        acc = wsum = 0.0
        for k in range(-reach, reach + 1):
            wt = max(0.0, min(k + 0.5, half) - max(k - 0.5, -half))
            j = i + k
            if wt > 0 and 0 <= j < n:
                acc += wt * values[j]
                wsum += wt
        out.append(acc / wsum)
    return out


def _moving_average(z, values, window):
    """Centred moving average over exactly ``window`` metres (cells weighted by overlap)."""
    dz = z[1] - z[0]
    half = window / 2 / dz            # half-window in cells
    reach = int(math.ceil(half + 0.5))
    weights = [(k, max(0.0, min(k + 0.5, half) - max(k - 0.5, -half)))
               for k in range(-reach, reach + 1)]
    weights = [(k, wt) for k, wt in weights if wt > 0]
    n = len(values)
    out = []
    for i in range(n):
        acc = wsum = 0.0
        for k, wt in weights:
            j = i + k
            if 0 <= j < n:
                acc += wt * values[j]
                wsum += wt
        out.append(acc / wsum)
    return out


def _inside(z, centre, width):
    return ss.strip_sample_indices(z, centre, width)


CASE_PASS_KEYS = ('entry_thickness_m', 'exit_thickness_m', 'mean_flow_stress_pa',
                  'friction_coefficient', 'entry_tension_pa', 'exit_tension_pa')
CASE_PASS_REL_TOL = 1e-9


def is_case_pass(case, src):
    """True when ``src`` is None or a schedule row that IS the case pass: every bite-defining
    parameter (gauges, mean flow stress, friction, tensions; width and roll radius are
    case-wide) equals the case pass within a relative 1e-9. Exit speed does not define the
    bite and is not compared. ``case`` must be the EFFECTIVE case (computed flow stress /
    friction already applied to the pass and every row), so like is compared with like.
    A row with the case gauges but another friction, flow stress or tension is a different
    pass: it gets its own bite and never the case pass's ``shape_inputs`` (review finding)."""
    if src is None:
        return True
    p = case['pass']
    if src['friction_coefficient'] is None or p['friction_coefficient'] is None:
        # SPEC26 1.4: before the fill (the built case read by the app's route model) a
        # friction may be null with a logged force: equal only when both are null and the
        # logged forces are equal; after the fill both sides carry the one back-out's value
        fa, fb = src.get('measured_roll_force_n'), p.get('measured_roll_force_n')
        if not (src['friction_coefficient'] is None and p['friction_coefficient'] is None
                and fa is not None and fb is not None
                and abs(fa - fb) <= CASE_PASS_REL_TOL * max(abs(fa), abs(fb))):
            return False
    keys = [k for k in CASE_PASS_KEYS if k != 'friction_coefficient'
            or src[k] is not None]
    if any((src[k] is None) != (p[k] is None) for k in keys):
        return False       # a flow stress the hardening law fills later (SPEC26 1.1)
    return all(src[k] is None or abs(src[k] - p[k]) <= CASE_PASS_REL_TOL * max(abs(src[k]),
                                                                               abs(p[k]))
               for k in keys)


def shape_params_or_none(case, bite, w, src=None):
    """(shape params, basis) for the strip_shape chain of the case pass (``src`` None) or of a
    schedule row, or (None, None) when neither a bite nor ``width_model.shape_inputs`` is
    available. SPEC9 9.1: supplied shape inputs take precedence over a derived bite for the
    case pass (they describe that pass only); other schedule passes use their own bite."""
    si = w.get('shape_inputs')
    if si is not None and is_case_pass(case, src):
        return shape_params(case, bite, w, src, supplied=si), 'shape_inputs_supplied'
    if bite is None:
        return None, None
    return shape_params(case, bite, w, src), 'derived_bite'


def shape_params(case, bite, w, src=None, supplied=None):
    """Pass parameters for the strip_shape chain (exit-tension feedback always on).

    ``supplied``: validated ``width_model.shape_inputs``; its strip stiffness, exit-tension
    force sensitivity and bite half-length replace the bite's. The entry force sensitivity
    (incoming ridges only) is then the bite's when a bite exists, else None."""
    p = case['pass']
    s = p if src is None else src
    width = p['width_m']
    centre = w['strip_centre_m'] if w['strip_centre_m'] is not None else \
        w['roll']['barrel_length_m'] / 2
    if supplied is not None:
        q = supplied['strip_stiffness_per_width_pa']
        a = supplied['bite_half_length_m']
        nx = supplied['exit_tension_force_sensitivity_per_width_m']
    else:
        q = bite.strip_modulus_n_m / width
        a = bite.contact_length_m / 2
        nx = -bite.dforce_dexit_tension_m2 / width
    return {'exit_thickness_m': s['exit_thickness_m'],
            'entry_thickness_m': s['entry_thickness_m'],
            'strip_stiffness_per_width_pa': q,
            'bite_half_length_m': a,
            'roll_radius_m': p['work_roll_radius_m'], 'strip_width_m': width,
            'mean_tension_pa': s['exit_tension_pa'], 'strip_centre_m': centre,
            'n_rolls': w['rolls_carrying_stripe'],
            'roll_youngs_modulus_pa': case['stand']['roll_youngs_modulus_pa'],
            'roll_poisson_ratio': case['stand']['roll_poisson_ratio'],
            'strip_youngs_modulus_pa': case['material']['youngs_modulus_pa'],
            'strip_poisson_ratio': STRIP_POISSON_RATIO,
            'xi': w['shape_disturbing_coefficient'] if w['shape_disturbing_coefficient']
            is not None else DEFAULT_XI,
            'yield_stress_pa': case['material']['yield_stress_pa'],
            'exit_tension_force_sensitivity_per_width_m': nx,
            'entry_force_sensitivity_per_width_pa': (None if bite is None else
                                                     bite.dforce_dentry_thickness_n_m / width),
            # SPEC19 package 8: the bite's slip sensitivities for the width-coupling kernel
            # (None with supplied shape inputs: they describe a stiffness, not a bite)
            'kernel_inputs': (None if bite is None or supplied is not None else {
                'entry_tension_force_sensitivity_per_width_m':
                    -bite.dforce_dentry_tension_m2 / width,
                'dslip_dexit_thickness_per_m': bite.dslip_dexit_thickness_per_m,
                'dslip_dexit_tension_per_pa': bite.dslip_dexit_tension_per_pa,
                'dslip_dentry_tension_per_pa': bite.dslip_dentry_tension_per_pa})}


def _tsf(z, dev, sp, feedback=True):
    kw = {k: sp[k] for k in ('exit_thickness_m', 'strip_stiffness_per_width_pa',
                             'bite_half_length_m', 'roll_radius_m', 'strip_width_m',
                             'mean_tension_pa', 'strip_centre_m', 'n_rolls',
                             'roll_youngs_modulus_pa', 'roll_poisson_ratio',
                             'strip_youngs_modulus_pa', 'strip_poisson_ratio', 'xi',
                             'yield_stress_pa')}
    if feedback:
        kw['exit_tension_force_sensitivity_per_width_m'] = sp[
            'exit_tension_force_sensitivity_per_width_m']
    return ss.thermal_stripe_flatness(z, dev, **kw)


def _bands(bands):
    """Band dicts of strip_shape.flatness_from_elongation, passed through unchanged (in-mill
    Rayleigh state and utilisation, tension-released local and global modes)."""
    return [dict(b) for b in bands]


def _linear_feedback_i_units(fb, sp):
    """With-feedback I-unit profile BEFORE the band-wise saturation scaling (for plotting:
    the saturated profile jumps at the band edges). Same transfer and elongation chain as
    strip_shape.thermal_stripe_flatness; I = 1e5*(eps - mean(eps))."""
    if not fb['saturated_bands']:
        return list(fb['flatness']['i_units'])
    zs, drs, h = fb['z_m'], fb['local_radius_deviation_m'], sp['exit_thickness_m']
    tr = ss.transfer_radius_profile(
        zs, drs, bite_half_length_m=sp['bite_half_length_m'],
        strip_stiffness_per_width_pa=sp['strip_stiffness_per_width_pa'],
        roll_radius_m=sp['roll_radius_m'], n_rolls=sp['n_rolls'],
        roll_youngs_modulus_pa=sp['roll_youngs_modulus_pa'],
        roll_poisson_ratio=sp['roll_poisson_ratio'],
        exit_tension_force_sensitivity_per_width_m=sp[
            'exit_tension_force_sensitivity_per_width_m'],
        exit_thickness_m=h, strip_youngs_modulus_pa=sp['strip_youngs_modulus_pa'], xi=sp['xi'])
    el = ss.differential_elongation(zs, [h] * len(zs),
                                    [h + v for v in tr['local_thickness_change_m']], xi=sp['xi'])
    eps = el['elongation']
    m = math.fsum(eps) / len(eps)
    return [(v - m) / ss.I_UNIT for v in eps]


RIGID_NOT_DEFINED = 'RIGID_BOUND_NOT_DEFINED'
RIGID_NOT_DEFINED_FLAG = 'RIGID_BOUND_NOT_DEFINED_BUMP_REACHES_GAUGE'
COMPLIANCE_NOT_DEFINED = 'COMPLIANCE_ONLY_LEVEL_NOT_DEFINED'
COMPLIANCE_NOT_DEFINED_FLAG = 'COMPLIANCE_ONLY_LEVEL_NOT_DEFINED_CHANGE_REACHES_GAUGE'
_NOT_DEFINED = (RIGID_NOT_DEFINED, COMPLIANCE_NOT_DEFINED)


def shape_levels(z, dev, sp):
    """Rigid bound, compliance-only and exit-tension-feedback flatness of a radius profile."""
    fb = _tsf(z, dev, sp, True)
    co = None if fb.get('compliance_only_level_reason') else _tsf(z, dev, sp, False)
    idx = _inside(z, sp['strip_centre_m'], sp['strip_width_m'])
    zs = [z[i] for i in idx]
    h = sp['exit_thickness_m']
    rigid_exit = [h - sp['n_rolls'] * dev[i] for i in idx]
    rg, rigid_reason = None, None
    if min(rigid_exit) <= 0:
        # review finding: the rigid bound is not defined when the rigid thickness change
        # reaches the gauge; the compliant levels are kept
        bump = max(dev[i] for i in idx)
        rigid_reason = (f'rigid bound not defined: the rigid thickness change n_rolls x peak '
                        f'bump = {sp["n_rolls"]} x {bump:.3g} m = {sp["n_rolls"] * bump:.3g} m '
                        f'reaches or exceeds the exit gauge {h:.3g} m')
    else:
        el = ss.differential_elongation(zs, [h] * len(zs), rigid_exit, xi=sp['xi'])
        rg = ss.flatness_from_elongation(
            zs, el['elongation'], youngs_modulus_pa=sp['strip_youngs_modulus_pa'],
            poisson_ratio=sp['strip_poisson_ratio'], thickness_m=h,
            mean_tension_pa=sp['mean_tension_pa'], yield_stress_pa=sp['yield_stress_pa'])
    peak_dr = max(fb['local_radius_deviation_m'], key=abs)
    peak_dh = fb['peak_local_thickness_change_m']
    out = {
        'status': fb['status'], 'released_status': fb['released_status'],
        'manifest_after_release_band_count': fb['manifest_after_release_band_count'],
        'released_global_status': fb['released_global_status'],
        'released_global_max_utilisation': fb['released_global_max_utilisation'],
        'z_m': fb['z_m'],
        'local_radius_deviation_m': fb['local_radius_deviation_m'],
        'local_thickness_change_m': fb['local_thickness_change_m'],
        'i_units_with_feedback': fb['flatness']['i_units'],
        'i_units_linear_feedback': _linear_feedback_i_units(fb, sp),
        'i_units_compliance_only': None if co is None else co['flatness']['i_units'],
        'i_units_rigid': None if rg is None else rg['i_units'],
        'rigid_transfer_bound_i_units': (None if rg is None
                                         else fb['rigid_transfer_bound_i_units']),
        'compliance_only_peak_i_units': fb['compliance_only_peak_i_units'],
        'feedback_peak_i_units': fb['feedback_peak_i_units'],
        'linear_feedback_peak_i_units': fb['linear_feedback_peak_i_units'],
        'peak_radius_deviation_m': peak_dr, 'peak_local_thickness_change_m': peak_dh,
        'peak_transfer_ratio_with_feedback': (peak_dh / (-sp['n_rolls'] * peak_dr)
                                              if peak_dr else None),
        'compliance_only_peak_transfer_ratio': (
            fb['compliance_only_peak_local_thickness_change_m'] / (-sp['n_rolls'] * peak_dr)
            if peak_dr and co is not None else None),
        'effective_strip_stiffness_per_width_pa': fb['effective_strip_stiffness_per_width_pa'],
        'tension_feedback_stiffness_per_width_pa':
            fb['tension_feedback_stiffness_per_width_pa'],
        'exit_tension_force_sensitivity_per_width_m':
            fb['exit_tension_force_sensitivity_per_width_m'],
        'reporting_threshold_i_units': fb['flatness']['reporting_threshold_i_units'],
        'mean_tension_pa': sp['mean_tension_pa'],
        'levels': {
            'rigid': ({'status': RIGID_NOT_DEFINED, 'released_status': None,
                       'peak_abs_i_units': None, 'bands': [], 'reason': rigid_reason}
                      if rg is None else
                      {'status': rg['status'], 'released_status': rg['released_status'],
                       'peak_abs_i_units':
                       max(abs(rg['max_i_units']), abs(rg['min_i_units'])),
                       'bands': _bands(rg['bands'])}),
            'compliance_only': ({'status': COMPLIANCE_NOT_DEFINED, 'released_status': None,
                                 'peak_abs_i_units': None, 'bands': [],
                                 'reason': fb['compliance_only_level_reason']}
                                if co is None else
                                {'status': co['status'],
                                 'released_status': co['released_status'],
                                 'peak_abs_i_units': co['compliance_only_peak_i_units'],
                                 'bands': _bands(co['bands'])}),
            'with_feedback': {'status': fb['status'],
                              'released_status': fb['released_status'],
                              'peak_abs_i_units': fb['feedback_peak_i_units'],
                              'bands': _bands(fb['bands']),
                              'saturated_bands': fb['saturated_bands']}},
        'flags': fb['flags']}
    if rg is None:
        # keys only when the rigid bound is undefined, so other results keep their content
        out['rigid_level_reason'] = rigid_reason
        out['flags'] = sorted(set(out['flags']) | {RIGID_NOT_DEFINED_FLAG})
    if co is None:
        out['compliance_only_level_reason'] = fb['compliance_only_level_reason']
        out['flags'] = sorted(set(out['flags']) | {COMPLIANCE_NOT_DEFINED_FLAG})
    return out


def _band_at(bands, x):
    hit = [b for b in bands if b['start_m'] <= x <= b['end_m']]
    return max(hit, key=lambda b: abs(b['peak_i_units'])) if hit else None


def stripe_states(levels, x):
    """Per level: the band containing position x (peak I-units and state) or below threshold."""
    out = {}
    for name in ('rigid', 'compliance_only', 'with_feedback'):
        st = levels['levels'][name]['status']
        if st in _NOT_DEFINED:
            out[name] = {'peak_i_units': None, 'state': st,
                         'state_after_tension_release': st,
                         'buckling_utilisation': None, 'released_buckling_utilisation': None,
                         'reason': levels['levels'][name]['reason']}
            continue
        b = _band_at(levels['levels'][name]['bands'], x)
        out[name] = ({'peak_i_units': b['peak_i_units'], 'state': b['state'],
                      'state_after_tension_release': b['state_after_tension_release'],
                      'buckling_utilisation': b['buckling_utilisation'],
                      'released_buckling_utilisation': b['released_buckling_utilisation'],
                      'effective_buckling_width_m': b['effective_buckling_width_m'],
                      'released_buckling_width_m': b['released_buckling_width_m'],
                      'sense': b['sense'], 'band_width_m': b['width_m'],
                      'band_buckling_stress_pa': b['band_buckling_stress_pa'],
                      'local_total_stress_pa': b['local_total_stress_pa'],
                      'saturated': b.get('saturated', False)}
                     if b else {'peak_i_units': None, 'state': 'BELOW_REPORTING_THRESHOLD',
                                'state_after_tension_release': 'BELOW_REPORTING_THRESHOLD',
                                'buckling_utilisation': None,
                                'released_buckling_utilisation': None})
    return out


ONSET_KINDS = {'mill': ('status', 'MANIFEST_BUCKLE_BANDS'),
               'released': ('released_status', 'MANIFEST_AFTER_RELEASE_BANDS')}


def coarse_grid(z, prof):
    """Linear resampling onto a uniform grid of at least ONSET_GRID_M (cheaper onsets)."""
    if z[1] - z[0] >= ONSET_GRID_M * 0.999:
        return list(z), list(prof)
    n = max(4, int(round((z[-1] - z[0]) / ONSET_GRID_M)))
    zc = [z[0] + i * (z[-1] - z[0]) / n for i in range(n + 1)]
    return zc, [_interp(z, prof, x) for x in zc]


ONSET_FOUND = 'FOUND'
ONSET_NOT_REACHED = 'NOT_REACHED_WITHIN_SEARCH_CEILING'
ONSET_DOMAIN_LIMIT = 'NOT_REACHED_BEFORE_FEEDBACK_MODEL_DOMAIN_LIMIT'


def band_state_at(result, x):
    """In-mill and after-release state of the with-feedback band containing ``x`` in a
    ``_tsf`` result (the rule of ``stripe_states``: the band whose [start, end] contains x,
    the largest |peak| when two do; None outside every band)."""
    b = _band_at(result['bands'], x)
    return None if b is None else (b['state'], b['state_after_tension_release'])


POSITION_STATES = {'mill': (0, 'MANIFEST_BUCKLE'),
                   'released': (1, 'MANIFEST_AFTER_TENSION_RELEASE')}


def onset_search(z, shape, sp, kind='mill', hi=None, lo=None, position=None):
    """Smallest factor s with a MANIFEST band (kind 'mill': in the mill; 'released': after
    tension release) for s*shape, decided from the with-feedback result only.

    Returns ``{'status', 'scale', 'domain_limit_scale'}``: ``FOUND`` with the onset scale
    (geometric bisection to ONSET_RELATIVE_TOL); ``NOT_REACHED_WITHIN_SEARCH_CEILING`` when the
    band is still latent at ``hi``; ``NOT_REACHED_BEFORE_FEEDBACK_MODEL_DOMAIN_LIMIT`` when the
    with-feedback calculation itself leaves its domain (ValueError) before any manifest band,
    with the largest valid scale in ``domain_limit_scale`` (never an onset). An undefined
    compliance-only bound does not decide anything (review finding: it used to count as
    manifest). ``lo``: a scale known not to exceed the onset (bracket). ``position``: decide
    from the band containing that position only (``band_state_at``, the rule of
    ``stripe_states``) instead of any band of the profile (default)."""
    out = {'status': ONSET_NOT_REACHED, 'scale': None, 'domain_limit_scale': None}
    peak = max(abs(v) for v in shape)
    if peak <= 0:
        return out
    key, value = ONSET_KINDS[kind]
    s_hi = (ONSET_SEARCH_MAX_M if hi is None else hi) / peak

    def manifest(sc):
        """True / False from the with-feedback result; None when it is outside its domain."""
        try:
            r = _tsf(z, [sc * v for v in shape], sp)
        except ValueError:
            return None
        if position is None:
            return r[key] == value
        st = band_state_at(r, position)
        i, val = POSITION_STATES[kind]
        return st is not None and st[i] == val
    s_lo = s_hi * 1e-4 if lo is None or lo >= s_hi else lo
    top = manifest(s_hi)
    if top is None:
        # bracket the domain boundary: largest valid scale below s_hi
        if manifest(s_lo) is None:
            out.update(status=ONSET_DOMAIN_LIMIT, domain_limit_scale=s_lo)
            return out
        a, b = s_lo, s_hi
        while b / a > 1 + ONSET_RELATIVE_TOL:
            mid = math.sqrt(a * b)
            if manifest(mid) is None:
                b = mid
            else:
                a = mid
        if not manifest(a):
            out.update(status=ONSET_DOMAIN_LIMIT, domain_limit_scale=a)
            return out
        s_hi = a
    elif not top:
        return out
    if manifest(s_lo):
        out.update(status=ONSET_FOUND, scale=s_lo)
        return out
    while s_hi / s_lo > 1 + ONSET_RELATIVE_TOL:
        mid = math.sqrt(s_lo * s_hi)
        m = manifest(mid)
        if m is None:        # domain failure inside a valid bracket: keep the valid top
            s_hi = mid
        elif m:
            s_hi = mid
        else:
            s_lo = mid
    out.update(status=ONSET_FOUND, scale=s_hi)
    return out


def position_manifest(z, shape, sp, kind, scale, position):
    """True / False: the band at ``position`` is manifest (kind) for scale*shape; None when the
    with-feedback calculation leaves its domain."""
    try:
        r = _tsf(z, [scale * v for v in shape], sp)
    except ValueError:
        return None
    st = band_state_at(r, position)
    i, val = POSITION_STATES[kind]
    return st is not None and st[i] == val


def onset_scale(z, shape, sp, kind='mill', hi=None, lo=None):
    """Onset scale of ``onset_search`` (None unless FOUND)."""
    return onset_search(z, shape, sp, kind, hi, lo)['scale']


def manifest_onset_scale(z, shape, sp, hi=None):
    return onset_scale(z, shape, sp, 'mill', hi)


def onsets(z, shape, sp, position=None):
    """In-mill and after-release onset scales on the coarse grid, plus the scale at which the
    linear-feedback peak reaches the reporting threshold (bands exist only above it). The
    reporting scale brackets the after-release onset from below (a band must be reported
    before it can buckle), the after-release onset brackets the in-mill one (tension only
    stabilises).

    ``position`` (review of 631195a): the onsets of the band AT that position (the rule of
    ``stripe_states``), so they pair with the states read there. A band elsewhere (the loose
    lanes beside an over-cooled stripe) no longer counts; the whole-profile onsets are kept
    under ``out['whole_profile']``. Where the band at the position is already manifest at
    the whole-profile onset the two are the same number (a hot stripe: unchanged results)."""
    zc, pc = coarse_grid(z, shape)
    out = {'mill': None, 'released': None, 'reporting': None}
    peak = max(abs(v) for v in pc)
    if peak <= 0:
        if position is not None:
            out['whole_profile'] = dict(out)
        return out
    lin = _tsf(zc, [v * REFERENCE_STRIPE_HEIGHT_M / peak for v in pc], sp)
    li = lin['linear_feedback_peak_i_units'] or 0.0
    thr = lin['flatness']['reporting_threshold_i_units']
    if li > 0:
        out['reporting'] = REFERENCE_STRIPE_HEIGHT_M / peak * thr / li
    lo = None if out['reporting'] is None else out['reporting'] * (1 - 1e-6)
    rel = onset_search(zc, pc, sp, 'released', lo=lo)
    out['released'] = rel['scale']
    mil = onset_search(zc, pc, sp, 'mill',
                       lo=None if out['released'] is None else out['released'] * 0.999)
    out['mill'] = mil['scale']
    # the scale at which the with-feedback calculation leaves its domain, when that ends the
    # search before an onset (never an onset); keys only then
    for name, r in (('released', rel), ('mill', mil)):
        if r['status'] == ONSET_DOMAIN_LIMIT:
            out[f'{name}_domain_limit'] = r['domain_limit_scale']
    if position is None:
        return out
    whole = dict(out)
    out = {'whole_profile': whole, 'position_m': position}
    # reporting: the band at the position is the same-sign lane of the linear-feedback I-unit
    # profile that contains it; it is reported once that lane's own peak exceeds the
    # threshold (linear below buckling). When that lane holds the profile peak this is the
    # whole-profile value (a hot stripe; the stripe of a restored nozzle when it is the
    # largest |I|)
    lin_i = _linear_feedback_i_units(lin, sp)
    zs = lin['z_m']
    j = min(range(len(zs)), key=lambda i: abs(zs[i] - position))
    sgn = lin_i[j] > 0
    a = b = j
    while a > 0 and (lin_i[a - 1] > 0) == sgn and lin_i[a - 1] != 0:
        a -= 1
    while b < len(zs) - 1 and (lin_i[b + 1] > 0) == sgn and lin_i[b + 1] != 0:
        b += 1
    li_x = max(abs(lin_i[i]) for i in range(a, b + 1))
    out['lane_m'] = [zs[a], zs[b]]
    if li_x > 0 and whole['reporting'] is not None and abs(li_x - li) <= 1e-9 * li:
        out['reporting'] = whole['reporting']   # the lane holds the profile peak
    else:
        out['reporting'] = None if li_x <= 0 else REFERENCE_STRIPE_HEIGHT_M / peak * thr / li_x
    lo_rel = None if out['reporting'] is None else out['reporting'] * (1 - 1e-6)
    for name in ('released', 'mill'):
        sc = whole[name]
        if sc is None:
            # no band of the profile is manifest within the search (or before the feedback
            # model's domain limit): neither is the band at the position
            out[name] = None
            if f'{name}_domain_limit' in whole:
                out[f'{name}_domain_limit'] = whole[f'{name}_domain_limit']
            continue
        if position_manifest(zc, pc, sp, name, sc, position):
            out[name] = sc                    # the band at the position is the first manifest
            continue
        lo_ = lo_rel if name == 'released' else (
            None if out['released'] is None else out['released'] * 0.999)
        lo_ = max(lo_ or 0.0, sc * (1 - 1e-6))
        r = onset_search(zc, pc, sp, name, lo=lo_, position=position)
        out[name] = r['scale']
        if r['status'] == ONSET_DOMAIN_LIMIT:
            out[f'{name}_domain_limit'] = r['domain_limit_scale']
        # bands elsewhere in the profile reach this state first (or alone): where, at their
        # onset (never fed to evidence; reported beside)
        try:
            rr = _tsf(zc, [sc * v for v in pc], sp)
        except ValueError:
            rr = None
        i, val = POSITION_STATES[name]
        where = [] if rr is None else [
            {'peak_position_m': b['peak_position_m'], 'start_m': b['start_m'],
             'end_m': b['end_m'], 'sense': b['sense']}
            for b in rr['bands'] if (b['state'], b['state_after_tension_release'])[i] == val
            and not b['start_m'] <= position <= b['end_m']]
        out[f'neighbour_{name}'] = {'scale': sc, 'bands': where}
    return out


DOMAIN_LIMIT_NOTE = ('not reached before the with-feedback flatness calculation leaves its '
                     'domain (elongation or thickness outside the model)')


def domain_limit_text(height):
    """Plain words for a search ended by the feedback model's domain (never an onset)."""
    return f'not reached before the feedback model leaves its domain at about ' \
           f'{height * 1e6:.3g} um'


def _limited(onset, reporting):
    return (onset is not None and reporting is not None
            and onset <= reporting * REPORTING_LIMIT_FACTOR)


def _isolate(z, dev, stripe):
    a, b = stripe['start_m'] - ISOLATION_MARGIN_M, stripe['end_m'] + ISOLATION_MARGIN_M
    return [v if a <= x <= b else 0.0 for x, v in zip(z, dev)]


def _reference_stripe(z, centre, height=REFERENCE_STRIPE_HEIGHT_M):
    """Smooth Gaussian reference stripe, half-peak width REFERENCE_HALF_PEAK_WIDTH_M (a
    top-hat's sharp edges give spike artefacts in the shape chain)."""
    sig = REFERENCE_HALF_PEAK_WIDTH_M / (2 * math.sqrt(2 * math.log(2)))
    return [height * math.exp(-0.5 * ((x - centre) / sig) ** 2) for x in z]


# ============================================================================= thermal
class _Thermal:
    def __init__(self, case, w, bite_heat, fraction):
        p = case['pass']
        self.w = w
        self.roll = _roll(w, p['work_roll_radius_m'])
        self.header = _header(w)
        self.length = self.roll.barrel_length_m
        self.positions = self.header.nozzle_positions(self.length)
        self.count = len(self.positions)
        self.centre = (w['strip_centre_m'] if w['strip_centre_m'] is not None
                       else self.length / 2)
        self.width = p['width_m']
        self.bite_heat, self.fraction = bite_heat, fraction
        num_ = dict(DEFAULT_NUMERICS, **(w['numerics'] or {}))
        self.numerics = num_
        self.kw = {'axial_cell_m': num_['axial_cell_m'], 'radial_cells': num_['radial_cells'],
                   'expansion_constraint': w['roll']['expansion_constraint']}
        # SPEC23 package 8: every thermal call (steady, healthy, events, loop, step test) gets
        # the entered ends; without width_model.roll_ends the calls are unchanged
        self.ends = roll_ends_object(w)
        if self.ends is not None:
            self.kw['ends'] = self.ends
        # SPEC23 package 9: a header of rows (flat nozzle indices over the rows in order); without
        # width_model.spray_rows every call and number is the single-row one
        self.spray_rows = w.get('spray_rows')
        self.rows_layout = self.rows = self.oil_choice = None
        # SPEC29 package 9: a header (or row) entered by nozzle positions or blocks
        self.layout_entered = header_layout_entered(w)
        if self.spray_rows is not None:
            self._init_rows(w)
            return
        base = list(w['nozzle_levels']) if w['nozzle_levels'] is not None else [1.0] * self.count
        for i in w['blocked_nozzle_indices']:
            base[i] = 0.0
        self.levels = base

    def _init_rows(self, w):
        sr = self.spray_rows
        lay = srw.layout(sr, w['spray_header'], self.length)
        if len(sr['rows']) == 1 and (w['nozzle_levels'] is not None
                                     or w['blocked_nozzle_indices']):
            # one row: the header-level levels and blocked nozzles are the row's
            lv = (list(w['nozzle_levels']) if w['nozzle_levels'] is not None
                  else [1.0] * lay['counts'][0])
            for i in w['blocked_nozzle_indices']:
                lv[i] = 0.0
            lay['levels'] = lv
        self.rows_layout = lay
        self.rows = srw.thermal_rows(sr, lay)
        self.kw['rows'] = self.rows
        self.positions = [x for h in lay['headers'] for x in h.nozzle_positions(self.length)]
        self.count = len(self.positions)
        self.levels = list(lay['levels'])
        grid = rt._Grid(self.roll, self.kw['axial_cell_m'], self.kw['radial_cells'])
        self.oil_choice = srw.oil_supply_choice(
            sr, lay, self.rows, (w.get('local_coupling') or {}).get('event_oil_supply') or 'held',
            grid.z, self.centre - self.width / 2, self.centre + self.width / 2)

    def weight_profile(self, z, levels):
        """The header's cooling weight at ``levels`` (flat over the rows with spray_rows)."""
        if self.rows is None:
            return self.header.weight_profile(z, levels)
        return rt.rows_weight_profile(self.rows, z, levels)

    def flow_profile(self, z, levels):
        """The header's liquid profile at ``levels`` (linear in each level)."""
        if self.rows is None:
            return self.header.flow_profile(z, levels)
        return rt.rows_flow_profile(self.rows, z, levels)

    def nearest_levels(self, z_points, levels):
        """Per point the level of the nearest nozzle; with rows the largest over the rows of
        each row's nearest nozzle (a lane any row still sprays reads open)."""
        pos = self.positions
        if self.rows is None:
            return [levels[min(range(len(pos)), key=lambda k: abs(pos[k] - x))] for x in z_points]
        lay, out = self.rows_layout, []
        for x in z_points:
            best = 0.0
            for o, n in zip(lay['offsets'], lay['counts']):
                j = min(range(o, o + n), key=lambda k: abs(pos[k] - x))
                best = max(best, levels[j])
            out.append(best)
        return out

    def flat_events(self, events):
        """Events with flat nozzle indices (with rows: ``row`` and ``row_nozzle_indices``
        beside); without rows the events themselves."""
        if self.rows is None:
            return events
        out = []
        for i, e in enumerate(events):
            row = e.get('row', 0)
            flat = srw.flat_refs(f'width_model.events[{i}]', self.rows_layout, e.get('row'),
                                 e['nozzle_indices'])
            out.append(dict(e, nozzle_indices=flat, row=row,
                            row_nozzle_indices=list(e['nozzle_indices'])))
        return out

    def nozzle_spacings(self):
        """SPEC29 package 9: per flat nozzle the spacing it sits at (the pitch of an equal
        header or row; the length a nozzle of a layout owns)."""
        if self.rows is None:
            return self.header.local_spacings_m(self.count)
        lay = self.rows_layout
        return [v for h, n in zip(lay['headers'], lay['counts']) for v in h.local_spacings_m(n)]

    def spacing_at(self, x):
        """The spacing of the nozzle nearest ``x`` (SPEC29 package 9)."""
        sp = self.nozzle_spacings()
        j = min(range(self.count), key=lambda k: abs(self.positions[k] - x))
        return sp[j]

    def segment(self, levels, duration=1.0):
        return rt.ThermalSegment(duration_s=duration, bite_heat_per_width_w_m=self.bite_heat,
                                 roll_heat_fraction_per_roll=self.fraction,
                                 strip_width_m=self.width, strip_centre_m=self.centre,
                                 coolant_temperature_k=self.w['coolant_temperature_k'],
                                 nozzle_levels=list(levels))

    def steady(self, levels):
        return rt.steady_state(self.roll, self.header, self.segment(levels), **self.kw)


def spray_layout(case):
    """The spray header and strip of a v2 case as the width section reads them (``_Thermal``,
    the same code path): nozzle positions on the barrel [m], the EFFECTIVE flow level of each
    nozzle (``nozzle_levels``, else 1.0, with every ``blocked_nozzle_indices`` entry at 0.0),
    the nozzle pitch and effective footprint width [m], the barrel length [m], and the strip
    centre, start and end on the barrel [m]. Raises ``ValueError`` for a case without a width
    model or with an invalid one (the width model's own validation messages). SPEC23 package 9:
    with ``spray_rows`` the positions and levels are flat over the rows in order (row 0 first)
    and ``rows`` gives per row its nozzles, levels, role, share, whether the zone valves switch
    it and whether it stays on (the spray-bar drawing); the pitch and footprint keys are the
    header's."""
    w = case.get('width_model')
    if w is None:
        raise ValueError('width_model is required for the spray layout')
    th = _Thermal(case, validate_width_model(w, case['pass']), 0.0, 0.0)
    return {'nozzle_positions_m': list(th.positions), 'nozzle_levels': list(th.levels),
            'nozzle_pitch_m': th.header.nozzle_pitch_m,
            'effective_footprint_width_m': th.header.effective_footprint_width_m,
            'barrel_length_m': th.length, 'strip_centre_m': th.centre,
            'strip_width_m': th.width, 'strip_start_m': th.centre - th.width / 2,
            'strip_end_m': th.centre + th.width / 2,
            **header_description(th.header, th.w['spray_header'].get('feed')),
            # SPEC23 package 9: the rows for the drawing (absent for a single-row header)
            **({'rows': srw.layout_rows(th.spray_rows, th)} if th.rows is not None else {}),
            # SPEC29 package 9: the blocks in words ("18 at 26 mm, 22 at 35 mm") and the side,
            # only when entered
            **({'layout_words': th.w['spray_header']['layout']['words'],
                'layout_form': th.w['spray_header']['layout']['form']}
               if (th.w['spray_header'].get('layout') is not None) else {}),
            **({'side': th.w['spray_header']['side']}
               if th.w['spray_header'].get('side') is not None else {})}


def _steady_section(th, sp):
    healthy = th.steady([1.0] * th.count)
    actual = healthy if all(v == 1.0 for v in th.levels) else th.steady(th.levels)
    z = actual['z_m']
    dev = [a - b for a, b in zip(actual['radius_growth_m'], healthy['radius_growth_m'])]
    a0, a1 = th.centre - th.width / 2, th.centre + th.width / 2
    idx = _inside(z, th.centre, th.width)
    stripes = _runs([z[i] for i in idx], [dev[i] for i in idx], STRIPE_THRESHOLD_M)
    for s in stripes:
        j = min(range(th.count), key=lambda k: abs(th.positions[k] - s['peak_position_m']))
        s['nearest_nozzle_index'] = j
        s['nearest_nozzle_position_m'] = th.positions[j]
        s['nearest_nozzle_level'] = th.levels[j]
    # nozzle-pattern ripple of the healthy header over the strip interior
    pitch = th.header.nozzle_pitch_m
    if th.layout_entered:       # SPEC29 package 9: the window is the local spacing
        win = [th.spacing_at(x) for x in z]
        ma = _moving_average_local(z, healthy['radius_growth_m'], win)
        keep = [a0 + v <= x <= a1 - v for x, v in zip(z, win)]
    else:
        ma = _moving_average(z, healthy['radius_growth_m'], pitch)
        keep = [a0 + pitch <= x <= a1 - pitch for x in z]
    ripple = [g - m if k else 0.0 for k, g, m in zip(keep, healthy['radius_growth_m'], ma)]
    inner = [r for k, r in zip(keep, ripple) if k]
    out = {
        'status': actual['status'], 'z_m': z,
        'radius_growth_m': actual['radius_growth_m'],
        'healthy_radius_growth_m': healthy['radius_growth_m'],
        'local_deviation_m': dev, 'surface_temperature_k': actual['surface_temperature_k'],
        'healthy_surface_temperature_k': healthy['surface_temperature_k'],
        'htc_w_m2k': actual['htc_w_m2k'], 'heat_flux_w_m2': actual['heat_flux_w_m2'],
        'nozzle_positions_m': th.positions, 'nozzle_levels': th.levels,
        'blocked_nozzle_indices': list(th.w['blocked_nozzle_indices']),
        'effective_footprint_width_m': th.header.effective_footprint_width_m,
        'thermal_crown_m': actual['thermal_crown_m'],
        'healthy_thermal_crown_m': healthy['thermal_crown_m'],
        'strip_start_m': a0, 'strip_end_m': a1, 'strip_centre_m': th.centre,
        'max_surface_excess_temperature_k': max(actual['surface_temperature_k'])
        - th.w['coolant_temperature_k'],
        'stripe_threshold_m': STRIPE_THRESHOLD_M,
        'stripe_method': 'difference actual header - healthy header (same pass), thresholded '
                         'directly (no polynomial de-trend)',
        'stripes': stripes,
        'nozzle_pattern_ripple': {
            'window_m': pitch, 'peak_to_peak_m': (max(inner) - min(inner)) if inner else 0.0,
            'interior_start_m': a0 + pitch, 'interior_end_m': a1 - pitch,
            'profile_m': ripple},
        'solver': {k: actual['solver'][k] for k in ('converged', 'iterations',
                                                    'residual_temperature_equivalent_k')},
        'relative_energy_residual': actual['relative_energy_residual'],
        'expansion_factor': actual['expansion_factor'],
        'flags': actual['flags']}
    # SPEC22: footprint description, flags and notes (keys added after the earlier ones)
    out.update(header_description(th.header, th.w['spray_header'].get('feed')))
    hf = header_flags(th.header)
    if hf:
        out['flags'] = list(out['flags']) + [f for f in hf if f not in out['flags']]
    notes = []
    if FP_FLAG_STAND_IN in hf:
        notes.append(rt.FOOTPRINT_STAND_IN_BASIS)
    if FP_FLAG_WIDE in hf:
        notes.append(FP_WIDE_NOTE)
    if th.header.htc_flow_exponent == 1.0 and any(0.0 < v < 1.0 for v in th.levels):
        notes.append(FP_EXPONENT_NOTE)
    if notes:
        out['footprint_notes'] = notes
    # SPEC29 package 9: the layout as entered (only when one is entered)
    if th.layout_entered:
        out['nozzle_pattern_ripple']['window_rule'] = (
            'the moving-average window is the local nozzle spacing at each sample (a header of '
            'mixed spacing); window_m is the mean spacing')
    if th.layout_entered:
        # SPEC30 package 7 (added key, a header or row with a layout, flow factors or a feed):
        # how far the healthy growth is from its mirror about the strip centre
        out['one_sided'] = one_sided_block(th.w, out)
    if th.layout_entered or side_entered(th.w):
        out['spray_layout'] = layout_block(th.w, th)
        wb = wide_blocks(th.header)
        if wb:
            out['footprint_notes'] = list(out.get('footprint_notes') or []) + [
                'blocks wider than vendor practice: ' + '; '.join(wb)]
    # SPEC23 package 8: the fall-off beyond the strip edges (always; its own FAILED status, L6)
    try:
        out['edge_falloff'] = rt.edge_falloff(actual, th.roll, th.centre, th.width,
                                              th.ends.heater_list if th.ends else ())
    except SECTION_ERRORS as exc:
        out['edge_falloff'] = failed('thermal_steady.edge_falloff', exc)
    if th.ends is not None:
        out['roll_ends'] = actual.get('ends')
    # SPEC23 package 9: the rows of the header (not supplied for a single-row header)
    try:
        out['rows'] = srw.steady_rows_block(th.spray_rows, th, actual, healthy)
    except SECTION_ERRORS as exc:
        out['rows'] = failed('thermal_steady.rows', exc)
    return out, healthy, actual, dev


def _rows_loss_change(th, z, x, t_s, lv_before, lv_after):
    """SPEC23 package 9: the drop of the surface heat loss at ``x`` (W/m2) when the levels go
    from ``lv_before`` to ``lv_after``, each row at its own coolant temperature:
    ``h_spray*sum_r share_r*(w_r,before - w_r,after)*(T_s - T_r)``."""
    hs = th.header.spray_mean_htc_w_m2k
    tc = th.w['coolant_temperature_k']
    lay = th.rows_layout
    acc = []
    for (h, s, t), o, n in zip(th.rows, lay['offsets'], lay['counts']):
        wb = _interp(z, h.weight_profile(z, lv_before[o:o + n]), x)
        wa = _interp(z, h.weight_profile(z, lv_after[o:o + n]), x)
        acc.append(s * (wb - wa) * (t_s - (tc if t is None else t)))
    return hs * math.fsum(acc)


def _event_levels(th, active):
    lv = list(th.levels)
    for e in active:
        for i in e['nozzle_indices']:
            lv[i] = e['level']
    return lv


def _nozzle_groups(e):
    """Connected groups of adjacent nozzle indices of an event (each group is one stripe)."""
    groups = []
    for i in sorted(e['nozzle_indices']):
        if groups and i == groups[-1][-1] + 1:
            groups[-1].append(i)
        else:
            groups.append([i])
    return groups


def _event_region(th, groups):
    """[(lo, hi)] neighbourhood of each stripe (nozzle span +- ISOLATION_MARGIN_M)."""
    return [(min(th.positions[i] for i in g) - ISOLATION_MARGIN_M,
             max(th.positions[i] for i in g) + ISOLATION_MARGIN_M) for g in groups]


def _regions_overlap(ra, rb):
    return any(a0 <= b1 and b0 <= a1 for a0, a1 in ra for b0, b1 in rb)


def _attribution(k, starts, regions, end):
    """(window end [s, timeline], flags) of event k: its metrics are attributable until another
    event that switches nozzles in the same neighbourhood starts (that event's growth would be
    read as this one's); an earlier such event leaves its residual in this event's history."""
    ts, flags, window_end = starts[k], [], end
    for j, (tj, rj) in enumerate(zip(starts, regions)):
        if j == k or not _regions_overlap(regions[k], rj):
            continue
        if tj > ts + 1e-9:
            window_end = min(window_end, tj)
        elif tj < ts - 1e-9:
            if 'EARLIER_EVENT_IN_SAME_REGION' not in flags:
                flags.append('EARLIER_EVENT_IN_SAME_REGION')
        elif 'CONCURRENT_EVENT_IN_SAME_REGION' not in flags:
            flags.append('CONCURRENT_EVENT_IN_SAME_REGION')
    return window_end, flags


def _window(times, ts, tw):
    return [i for i, t in enumerate(times) if ts - 1e-9 <= t <= tw + 1e-9]


def _stripe_metrics(times, dev, sel, ts):
    return rt.history_metrics([times[i] - ts for i in sel], [dev[i] for i in sel])


def _threshold_times(tw_times, tw_sdev, thr, sign, ts, te, tw):
    """(time to the threshold from the event start, fade time after the event end, time
    above) of the signed stripe history against a signed stripe-height threshold."""
    t_on = fade = None
    if thr is not None and thr * sign > 0:
        t_on = _first_cross(tw_times, tw_sdev, ts, abs(thr), up=True)
        if t_on is not None and max(te, t_on) <= tw + 1e-9:
            t_off = _first_cross(tw_times, tw_sdev, max(te, t_on), abs(thr), up=False)
            fade = None if t_off is None else t_off - te
    return (None if t_on is None else t_on - ts, fade,
            None if t_on is None or fade is None else te + fade - t_on)


NEIGHBOUR_TEXT = ('The over-cooled stripe of a restored nozzle is tight (short) at its own '
                  'position; the loose bands sit beside it, in the compensating lanes. The '
                  'thresholds, times and visible time of this event are those of the band at '
                  'the stripe; neighbour_bands_* give the lanes beside it (never used as '
                  'evidence).')


def event_metrics(z, prof, k_pk, sp, on, at_mon, times, dev, sel, ts, te, tw, end, peak_change,
                  duration, flags, scale=1.0, nozzle_x=None):
    """States, thresholds and threshold times of an event stripe, its peak profile and history
    scaled by ``scale`` (1 = the event as simulated). Shared by the event section and the
    thermal sensitivity block (SPEC14), so the two cannot drift. Everything is evaluated on
    the event's own sign (a restored nozzle gives a negative, over-cooled stripe). ``on`` are
    the onset scales of the unscaled profile (None: shape chain not assessable); thresholds are
    stripe heights and do not change with ``scale``."""
    row = {'scale': scale} if scale != 1.0 else {}
    pk_prof = [v * scale for v in prof]
    sdev = [v * scale for v in dev]
    shape = None
    if on is not None:
        try:
            shape = shape_levels(z, pk_prof, sp)
        except ValueError as exc:
            row['shape_error'] = str(exc)
    if shape is None:
        row['manifest_threshold_m'] = row['reporting_threshold_m'] = None
        row['released_threshold_m'] = None
        row['peak_state_with_feedback'] = row['peak_state_after_tension_release'] = None
    else:
        row['peak_shape'] = shape
        for name in ('mill', 'released', 'reporting'):
            key = {'mill': 'manifest', 'released': 'released', 'reporting': 'reporting'}[name]
            row[f'{key}_threshold_m'] = None if on[name] is None else on[name] * at_mon
            if f'{name}_domain_limit' in on:
                # the search ended at the feedback model's domain: no threshold (the band
                # is treated as not reaching this state), never read as a threshold
                row[f'{key}_threshold_domain_limit_m'] = on[f'{name}_domain_limit'] * at_mon
        row['released_threshold_limited_by_reporting_threshold'] = _limited(
            on['released'], on['reporting'])
        states = stripe_states(shape, z[k_pk])
        row['peak_state_with_feedback'] = states['with_feedback']['state']
        row['peak_state_after_tension_release'] = states['with_feedback'][
            'state_after_tension_release']
        row['peak_stripe_states'] = states
    if scale != 1.0:
        row['peak_deviation_m'] = peak_change * scale
    sign = 1.0 if peak_change >= 0 else -1.0
    tw_times = [times[i] for i in sel]
    tw_sdev = [sign * sdev[i] for i in sel]
    for name in ('manifest', 'released', 'reporting'):
        t_to, fade, above = _threshold_times(tw_times, tw_sdev, row[f'{name}_threshold_m'],
                                             sign, ts, te, tw)
        row[f'time_to_{name}_threshold_s'] = t_to
        row[f'fade_time_below_{name}_threshold_s'] = fade
        row[f'time_above_{name}_threshold_s'] = above
    # review of 631195a: bands elsewhere in the profile that reach a manifest state before
    # (or without) the band at the stripe: reported beside, labelled, never evidence
    if shape is not None and on is not None:
        nb = {}
        for name, key in (('mill', 'manifest'), ('released', 'released')):
            n = on.get(f'neighbour_{name}')
            if not n:
                continue
            thr_n = n['scale'] * at_mon
            t_to, fade, above = _threshold_times(tw_times, tw_sdev, thr_n, sign, ts, te, tw)
            ref = z[k_pk] if nozzle_x is None else nozzle_x
            nb[key] = {'threshold_m': thr_n,
                       'band_offsets_from_event_nozzles_m': [
                           b['peak_position_m'] - ref for b in n['bands']],
                       'band_senses': [b['sense'] for b in n['bands']],
                       'time_to_threshold_s': t_to, 'time_above_threshold_s': above,
                       'reached_by_this_event': t_to is not None}
        if nb:
            row['neighbour_bands'] = nb
            row['neighbour_bands_note'] = NEIGHBOUR_TEXT
            words = []
            for key, what in (('manifest', 'buckle in the mill'),
                              ('released', 'show after tension release')):
                if key not in nb:
                    continue
                n = nb[key]
                where = ', '.join(f'{o:+.3g} m' for o in
                                  n['band_offsets_from_event_nozzles_m']) or 'beside it'
                words.append(
                    f'bands at {where} from the event nozzles would {what} once the stripe '
                    f'reaches {abs(n["threshold_m"]) * 1e6:.3g} um'
                    + (f', which this event reaches, for {n["time_above_threshold_s"]:.3g} s'
                       if n['time_above_threshold_s'] is not None else
                       ', which this event reaches' if n['reached_by_this_event'] else
                       ', which this event does not reach'))
            row['neighbour_bands_text'] = (
                'Whole profile: ' + '; '.join(words) + '. ' + NEIGHBOUR_TEXT)
    basis = ('manifest' if row['time_to_manifest_threshold_s'] is not None
             else 'reporting' if row['time_to_reporting_threshold_s'] is not None else None)
    row['band_life_basis'] = basis
    fade = row[f'fade_time_below_{basis}_threshold_s'] if basis else None
    row['band_life_s'] = None if (basis is None or fade is None) else duration + fade
    row['band_life_lower_bound_s'] = None
    if basis and fade is None:
        flags.append('FADE_BEYOND_ATTRIBUTION_WINDOW' if tw < end - 1e-9
                     else 'FADE_BEYOND_SIMULATED_RECOVERY')
        row['band_life_lower_bound_s'] = tw - ts
    # visible time: in the mill if it buckles there, else after tension release, else
    # the time it stays above the reporting threshold (a shapemeter stripe only)
    vis = next((n for n in ('manifest', 'released', 'reporting')
                if row[f'time_to_{n}_threshold_s'] is not None), None)
    row['visible_time_basis'] = {'manifest': 'in_mill_manifest',
                                 'released': 'manifest_after_tension_release',
                                 'reporting': 'above_reporting_threshold_only',
                                 None: None}[vis]
    row['visible_time_s'] = None if vis is None else row[f'time_above_{vis}_threshold_s']
    row['visible_time_lower_bound_s'] = (
        tw - (ts + row[f'time_to_{vis}_threshold_s'])
        if vis is not None and row['visible_time_s'] is None else None)
    return row


def _events_section(th, sp, actual, events, shape_reason=None, scales=None, local=None):
    """One transient from the steady state through all events (overlaps combined).

    Per event: one monitor per connected group of adjacent switched nozzles (a stripe); the
    stripe with the largest peak governs the event metrics. Metrics use the history up to the
    start of the next event in the same neighbourhood (attribution window); what lies beyond
    it is reported as a lower bound, not as this event's value. The peak profile is the
    snapshot AT the governing stripe's measured peak time (event boundaries are always
    recorded; a missing peak time is recorded by a second run).

    ``local`` (SPEC19 package 2): None (no key), a dict put into every row as
    ``local_sources`` (not supplied / not assessable), or a callable of the event context
    returning that row's ``local_sources``; the simulation is the same in every case.

    SPEC23 package 9: with spray rows the events' ``(row, index)`` references become flat
    indices (each row reports ``row`` and ``row_nozzle_indices`` beside them)."""
    events = th.flat_events(events)
    t0 = min(e['start_s'] for e in events)
    marks = sorted({0.0} | {e['start_s'] - t0 for e in events}
                   | {e['start_s'] - t0 + e['duration_s'] for e in events})
    recovery = max(RECOVERY_MIN_S, 4 * max(e['duration_s'] for e in events))
    end = marks[-1] + recovery
    marks.append(end)
    segs = []
    for a, b in zip(marks, marks[1:]):
        if b - a <= 1e-9:
            continue
        active = [e for e in events if e['start_s'] - t0 <= a + 1e-9
                  and e['start_s'] - t0 + e['duration_s'] >= b - 1e-9]
        segs.append(th.segment(_event_levels(th, active), b - a))
    groups = [_nozzle_groups(e) for e in events]
    regions = [_event_region(th, g) for g in groups]
    stripe_x = [[sum(th.positions[i] for i in g) / len(g) for g in gs] for gs in groups]
    monitors = [x for xs in stripe_x for x in xs]
    first_monitor = [sum(len(xs) for xs in stripe_x[:k]) for k in range(len(events))]
    starts = [e['start_s'] - t0 for e in events]
    attrib = [_attribution(k, starts, regions, end) for k in range(len(events))]
    step = th.numerics['time_step_s']
    interval = max(RECORD_INTERVAL_S, step)
    n_rec = int(end / interval)
    records = sorted({k * interval for k in range(n_rec + 1)} | set(marks))
    z = actual['z_m']
    base = actual['radius_growth_m']

    def run(record_times):
        return rt.simulate(th.roll, th.header, segs, initial=actual, time_step_s=step,
                           record_times_s=record_times, monitor_positions_m=monitors, **th.kw)

    def governing(sim, k):
        """Per-stripe histories and metrics in the attribution window; governing index."""
        ts, tw = starts[k], attrib[k][0]
        out = []
        for g, (nz, x) in enumerate(zip(groups[k], stripe_x[k])):
            mon = sim['monitors'][first_monitor[k] + g]
            times = mon['time_s']
            g0 = _interp(z, base, x)
            dev = [v - g0 for v in mon['radius_growth_m']]
            sel = _window(times, ts, tw)
            out.append({'nozzle_indices': nz, 'x': x, 'times': times, 'dev': dev, 'sel': sel,
                        'met': _stripe_metrics(times, dev, sel, ts)})
        gov = max(range(len(out)), key=lambda i: (abs(out[i]['met']['peak_change']), -i))
        return out, gov

    def peak_times(sim):
        out = []
        for k in range(len(events)):
            st, gov = governing(sim, k)
            out.append(starts[k] + st[gov]['met']['time_of_peak_s'])
        return out

    def levels_at(t):
        """Nozzle levels at time ``t`` of the timeline: a valve counts as switched from its
        start to its end inclusive (the snapshot at the end shows the switched state)."""
        return _event_levels(th, [e for e, s in zip(events, starts)
                                  if s - 1e-9 <= t <= s + e['duration_s'] + 1e-9])

    sim = run(records)
    missing = [t for t in peak_times(sim)
               if not any(abs(s['time_s'] - t) <= SNAPSHOT_TIME_TOL_S for s in sim['snapshots'])]
    rerun = bool(missing)
    if rerun:
        sim = run(sorted(set(records) | set(missing)))
    rows = []
    for k, e in enumerate(events):
        ts = starts[k]
        te = ts + e['duration_s']
        tw, att_flags = attrib[k]
        flags = list(att_flags)
        if tw < end - 1e-9:
            flags.append('LATER_EVENT_IN_SAME_REGION')
            if tw < te - 1e-9:
                flags.append('PEAK_TRUNCATED_BY_LATER_EVENT')
        stripes, gov = governing(sim, k)
        gs = stripes[gov]
        x, times, dev, sel, met = gs['x'], gs['times'], gs['dev'], gs['sel'], gs['met']
        # analytic initial growth rate from the change of the local cooling
        lv_after = _event_levels(th, [e])
        hdr = th.header
        h_before = _interp(z, actual['htc_w_m2k'], x)
        t_s = _interp(z, actual['surface_temperature_k'], x)
        if th.rows is None or not any(t is not None for _, _, t in th.rows):
            w_after = th.weight_profile(z, lv_after)
            h_after = (hdr.background_htc_w_m2k
                       + hdr.spray_mean_htc_w_m2k * _interp(z, w_after, x))
            dq = (h_before - h_after) * (t_s - th.w['coolant_temperature_k'])
        else:
            # SPEC23 package 9: the change of each row's loss at its own coolant temperature
            dq = _rows_loss_change(th, z, x, t_s, th.levels, lv_after)
            h_after = h_before - _rows_loss_change(th, z, x, t_s + 1.0, th.levels, lv_after) + dq
        roll = th.roll
        analytic = (2 * roll.expansion_coefficient_per_k * actual['expansion_factor'] * dq
                    / (roll.density_kg_m3 * roll.specific_heat_j_kgk))
        window = max(INITIAL_RATE_WINDOW_S,
                     2 * min(step, sim['solver']['internal_time_step_cap_s']))
        window = min(window, e['duration_s'])
        sim_rate = (_interp(times, dev, ts + window) - _interp(times, dev, ts)) / window
        t_peak = ts + met['time_of_peak_s']
        snap = min(sim['snapshots'], key=lambda s: (abs(s['time_s'] - t_peak), s['time_s']))
        if abs(snap['time_s'] - t_peak) > SNAPSHOT_TIME_TOL_S:
            flags.append('PEAK_SNAPSHOT_OFFSET_FROM_MEASURED_PEAK')
        prof = [g - b for g, b in zip(snap['radius_growth_m'], base)]
        # isolate this event's stripes: zero outside its nozzle groups' neighbourhoods
        prof = [v if any(lo <= zz <= hi for lo, hi in regions[k]) else 0.0
                for zz, v in zip(z, prof)]
        at_mon = _interp(z, prof, x)
        k_pk = max(range(len(z)), key=lambda i: abs(prof[i]))
        row = {'index': k, 'label': e.get('label') or f'event {k}',
               'start_s': e['start_s'], 'duration_s': e['duration_s'],
               'nozzle_indices': e['nozzle_indices'], 'level': e['level'],
               **({'row': e['row'], 'row_nozzle_indices': e['row_nozzle_indices']}
                  if th.rows is not None else {}),
               'nozzle_positions_m': [th.positions[i] for i in e['nozzle_indices']],
               'monitor_position_m': x,
               'governing_stripe_index': gov,
               'stripes': [{'index': i, 'nozzle_indices': s['nozzle_indices'],
                            'nozzle_positions_m': [th.positions[j] for j in s['nozzle_indices']],
                            'monitor_position_m': s['x'],
                            'peak_deviation_m': s['met']['peak_change'],
                            'time_of_peak_s': s['met']['time_of_peak_s'],
                            'time_to_half_peak_s': s['met']['time_to_half_peak_s'],
                            'governing': i == gov} for i, s in enumerate(stripes)],
               'attribution_window_end_s': tw - ts,
               'local_htc_before_w_m2k': h_before, 'local_htc_during_w_m2k': h_after,
               'surface_excess_temperature_k': t_s - th.w['coolant_temperature_k'],
               'net_surface_flux_change_w_m2': dq,
               'analytic_initial_growth_rate_m_s': analytic,
               'simulated_initial_growth_rate_m_s': sim_rate,
               'initial_rate_window_s': window,
               'peak_deviation_m': met['peak_change'],
               'time_of_peak_s': met['time_of_peak_s'],
               'time_to_half_peak_s': met['time_to_half_peak_s'],
               'peak_snapshot_time_s': snap['time_s'] - ts,
               'stripe_peak_position_m': z[k_pk], 'stripe_peak_deviation_m': prof[k_pk]}
        on = None
        try:
            if sp is None:
                raise ValueError(f'shape chain NOT_ASSESSABLE: {shape_reason}')
            # the onsets of the band AT the stripe peak (the position its states are read at)
            on = onsets(z, prof, sp, position=z[k_pk])
        except ValueError as exc:
            row['shape_error'] = str(exc)
        row.update(event_metrics(z, prof, k_pk, sp, on, at_mon, times, dev, sel, ts, te, tw,
                                 end, met['peak_change'], e['duration_s'], flags, 1.0,
                                 nozzle_x=x))
        # SPEC14: the same metrics at other roll heat shares (the model is linear in the roll
        # heat at a fixed spray coefficient: profile and history scale, thresholds do not)
        if scales:
            row['scaled'] = [{k2: v for k2, v in event_metrics(
                z, prof, k_pk, sp, on, at_mon, times, dev, sel, ts, te, tw, end,
                met['peak_change'], e['duration_s'], [], sc, nozzle_x=x).items()
                if k2 not in ('peak_shape', 'peak_stripe_states')} | {'scale': sc}
                for sc in scales]
        if flags:
            row['flags'] = flags
        if isinstance(local, dict):
            row['local_sources'] = dict(local)
        elif local is not None:
            row['local_sources'] = local({
                'snapshots': sim['snapshots'], 'peak_snapshot': snap, 'start_s': ts,
                'duration_s': e['duration_s'], 'x': x, 'base_radius': base,
                'base_surface': actual['surface_temperature_k'],
                'levels_at': levels_at})
        hist = [i for i, t in enumerate(times) if t >= ts - 1e-9]
        stride = max(1, int(math.ceil(len(hist) / HISTORY_MAX_POINTS)))
        keep = hist[::stride]
        if keep[-1] != hist[-1]:
            keep.append(hist[-1])
        row['history'] = {'time_s': [times[i] - ts for i in keep],
                          'radius_deviation_m': [dev[i] for i in keep]}
        rows.append(row)
    return {'status': sim['status'], 'events': rows, 'timeline_end_s': end,
            'recovery_s': recovery, 'time_origin_s': t0,
            'peak_snapshots_recorded_by_second_run': rerun,
            'solver': {k: sim['solver'][k] for k in ('time_step_s', 'internal_time_step_cap_s',
                                                     'steps')},
            'relative_energy_residual': sim['relative_energy_residual'],
            'flags': sim['flags'],
            'growth_rate_note': ('Radius growth follows the radial heat integral, so right after '
                                 'a spray change the stripe grows at 2*alpha*factor*dq/(rho*c) '
                                 'whatever the radial distribution; short-lived bands arise '
                                 'because the stripe crosses the manifest threshold within '
                                 'seconds to tens of seconds and fades over about a minute '
                                 'after the zone returns, not because the roll skin responds '
                                 'fast.'),
            'open_discrepancy': ('The 20 s first-order flatness response identified on a plant '
                                 '(Dohmae & Okamura 2012) is faster than this model\'s decay; '
                                 'possible causes (none modelled): bite heat depending on the '
                                 'roll surface temperature, emulsion-level heat transfer, '
                                 'per-revolution effects.'),
            'band_life_definition': 'band_life_s = event duration + time after the event ends '
                                    'for the stripe to fall below the manifest threshold (or the '
                                    'reporting threshold when it never becomes manifest)',
            'stripe_definition': 'one monitor per connected group of adjacent switched nozzles '
                                 '(a stripe); the stripe with the largest peak radius deviation '
                                 'governs the event metrics (governing_stripe_index), the others '
                                 'are listed under stripes',
            'attribution_definition': 'event metrics use the monitor history from the event '
                                      'start to attribution_window_end_s: the start of the next '
                                      'event switching nozzles within the isolation margin '
                                      f'({ISOLATION_MARGIN_M:g} m) of this one, else the end of '
                                      'the run; a fade beyond it gives only a lower bound '
                                      '(flag FADE_BEYOND_ATTRIBUTION_WINDOW), a later event '
                                      'starting during this one truncates its peak (flag '
                                      'PEAK_TRUNCATED_BY_LATER_EVENT); an earlier event in the '
                                      'same neighbourhood leaves its residual in the history '
                                      '(flag EARLIER_EVENT_IN_SAME_REGION)',
            'visible_time_definition': 'visible_time_s = time above the in-mill manifest '
                                       'threshold if reached, else above the after-release '
                                       'threshold, else above the reporting threshold '
                                       '(visible_time_basis says which); thresholds are '
                                       'stripe heights at the monitor position, from the peak '
                                       'profile scaled (onsets on a >= 10 mm grid), for the band '
                                       'at the stripe peak, where the peak states are read '
                                       '(bands elsewhere: neighbour_bands, never evidence)'}


def _first_cross(times, values, after, thr, up):
    """First time >= after at which values reach thr (up: v >= thr; down: v < thr)."""
    def cond(v):
        return v >= thr if up else v < thr
    v0 = _interp(times, values, after)
    if cond(v0):
        return after
    prev_t, prev_v = after, v0
    for t, v in zip(times, values):
        if t <= after:
            continue
        if cond(v):
            if v == prev_v:
                return t
            return prev_t + (thr - prev_v) / (v - prev_v) * (t - prev_t)
        prev_t, prev_v = t, v
    return None


# ============================================================================= other parts
def _crown(case, w, healthy_crown):
    p = case['pass']
    h0, h1, width = p['entry_thickness_m'], p['exit_thickness_m'], p['width_m']
    win = ss.shohet_townsend_window(h1, width)
    out = {'shohet_townsend_window': {k: win[k] for k in (
        'upper_bound', 'lower_bound', 'upper_bound_i_units', 'lower_bound_i_units', 'beta',
        'thickness_to_width_ratio')},
        'half_width_i_units': (win['upper_bound_i_units'] - win['lower_bound_i_units']) / 2,
        'healthy_thermal_crown_m': healthy_crown, 'heredity': None, 'classification': None}
    if None in (w['gap_crown_m'], w['entry_crown_m'], w['heredity_coefficient']):
        out['heredity_status'] = ('NOT_SUPPLIED: gap_crown_m, entry_crown_m and '
                                  'heredity_coefficient are all needed')
        return out
    if healthy_crown is None:
        out['heredity_status'] = ('NOT_ASSESSABLE: the gap crown used needs the healthy-header '
                                  'thermal crown (no roll thermal solution)')
        return out
    gap = w['gap_crown_m'] - 2 * healthy_crown
    her = ss.crown_heredity(gap, w['entry_crown_m'], h0, h1, w['heredity_coefficient'])
    cls = ss.classify_crown_change(w['entry_crown_m'], h0, her['exit_crown_m'], h1, width)
    out['heredity_status'] = 'EVALUATED'
    out['gap_crown_supplied_m'] = w['gap_crown_m']
    out['gap_crown_used_m'] = gap
    out['gap_crown_basis'] = ('supplied mechanical gap crown - 2 x healthy-header thermal crown '
                              '(both work rolls; the thermal crown closes the centre gap)')
    out['heredity'] = {k: her[k] for k in ('exit_crown_m', 'proportional_crown_m',
                                           'heredity_coefficient', 'entry_relative_crown',
                                           'exit_relative_crown', 'relative_crown_change',
                                           'relative_crown_change_i_units')}
    out['classification'] = {k: cls[k] for k in ('status', 'relative_crown_change',
                                                 'relative_crown_change_i_units',
                                                 'excess_beyond_window',
                                                 'excess_beyond_window_i_units')}
    return out


def _ridge_proportional(case, ridge, coil, reason):
    """SPEC9 9.1, no bite: the exit ridge from the proportional-transfer limit dh = (h/H)*dH
    (the dominant-tension-feedback limit of the transfer above; a no-bite ESTIMATE, not a
    bound) wound into the coil; the in-pass flatness is not assessable."""
    p = case['pass']
    h, big_h = p['exit_thickness_m'], p['entry_thickness_m']
    ratio = h / big_h
    out = {'position_m': ridge['position_m'], 'entry_ridge_height_m': ridge['height_m'],
           'ridge_width_m': ridge['width_m'], 'exit_to_entry_ridge_ratio': ratio,
           'proportional_ratio_h_over_H': ratio, 'exit_ridge_height_m': ratio * ridge['height_m'],
           'transfer_basis': 'PROPORTIONAL_TRANSFER_LIMIT_NO_BITE',
           'flatness_status': 'NOT_ASSESSABLE', 'peak_i_units': None, 'state': 'NOT_ASSESSABLE',
           'flatness_reason': reason,
           'flags': ['RIDGE_EXIT_HEIGHT_FROM_PROPORTIONAL_LIMIT_NO_BITE'], 'coil': None}
    if coil is not None:
        out['coil'] = _coil_buildup(case, coil, ratio * ridge['height_m'], h)
    return out


def _coil_buildup(case, coil, exit_ridge, h):
    cb = ss.coil_ridge_buildup(exit_ridge, h, coil['inner_radius_m'], coil['outer_radius_m'],
                               case['material']['yield_stress_pa'], coil['winding_tension_pa'],
                               case['material']['youngs_modulus_pa'],
                               coil['compaction_factor'] or ss.DEFAULT_COMPACTION_FACTOR)
    return {k: cb[k] for k in ('status', 'ridge_height_m', 'wraps_at_outer_radius',
                               'radial_build_up_at_outer_radius_m',
                               'hoop_strain_at_outer_radius', 'yield_margin_strain',
                               'critical_ridge_height_at_outer_radius_m',
                               'ridge_to_critical_ratio', 'yield_onset_radius_m',
                               'affected_length_fraction', 'compaction_factor')}


def _ridge(case, w, sp, ridge, z, coil, reason=None):
    """Flatness effect of an incoming ridge in this pass and its coil build-up [D]."""
    if sp is None or sp.get('entry_force_sensitivity_per_width_pa') is None:
        return _ridge_proportional(case, ridge, coil, reason or (
            'the ridge transfer needs the entry-thickness force sensitivity of a derived bite '
            '(not part of width_model.shape_inputs)'))
    h, big_h = sp['exit_thickness_m'], sp['entry_thickness_m']
    a = sp['bite_half_length_m']
    lam = min(max(2 * ridge['width_m'], ss.SHORT_WAVELENGTH_FACTOR * a), sp['roll_radius_m'])
    c = ss.roll_line_compliance_m2_n(lam, a, sp['roll_youngs_modulus_pa'],
                                     sp['roll_poisson_ratio'])
    nx, e, xi = (sp['exit_tension_force_sensitivity_per_width_m'],
                 sp['strip_youngs_modulus_pa'], sp['xi'])
    q_eff = sp['strip_stiffness_per_width_pa'] + nx * e * xi / h
    drive = sp['entry_force_sensitivity_per_width_pa'] + nx * e * xi / big_h
    ratio = 2 * c * drive / (1 + 2 * c * q_eff)          # dh/dH
    idx = _inside(z, sp['strip_centre_m'], sp['strip_width_m'])
    zs = [z[i] for i in idx]
    d_in = [ridge['height_m'] if abs(x - ridge['position_m']) <= ridge['width_m'] / 2 + 1e-12
            else 0.0 for x in zs]
    entry = [big_h + v for v in d_in]
    exit_ = [h + ratio * v for v in d_in]
    el = ss.differential_elongation(zs, entry, exit_, xi=xi)
    fl = ss.flatness_from_elongation(zs, el['elongation'], youngs_modulus_pa=e,
                                     poisson_ratio=sp['strip_poisson_ratio'], thickness_m=h,
                                     mean_tension_pa=sp['mean_tension_pa'],
                                     yield_stress_pa=sp['yield_stress_pa'])
    band = _band_at(fl['bands'], ridge['position_m'])
    out = {'position_m': ridge['position_m'], 'entry_ridge_height_m': ridge['height_m'],
           'ridge_width_m': ridge['width_m'], 'dominant_wavelength_m': lam,
           'roll_compliance_m2_n': c, 'exit_to_entry_ridge_ratio': ratio,
           'proportional_ratio_h_over_H': h / big_h,
           'exit_ridge_height_m': ratio * ridge['height_m'],
           'flatness_status': fl['status'],
           'peak_i_units': None if band is None else band['peak_i_units'],
           'state': 'BELOW_REPORTING_THRESHOLD' if band is None else band['state'],
           'transfer_basis': 'DERIVED_TRANSFER',
           'flags': ['RIDGE_TRANSFER_DERIVED_IN_INTEGRATION_LAYER'],
           'coil': None}
    if coil is not None:
        out['coil'] = _coil_buildup(case, coil, ratio * ridge['height_m'], h)
    return out


# SPEC17 X12 [SS-S55 EX]: the isolated-span thresholds are conservative for wide foil
WIDE_FOIL_TROUGH_NOTE = (
    'Screening value from an isolated-span formula. For aluminium and copper foil below 25 um '
    'and wider than 0.6-1 m, wrinkles needed about 15 times the predicted roller misalignment '
    '[SS-S55 EX]: at foil gauge this threshold is conservative.')


def _validate_strip_temperature(s, barrel):
    if s is None:
        return None
    where = 'width_model.strip_temperature'
    keys(where, s, ('positions_m', 'temperature_k', 'provenance'),
         ('expansion_coefficient_per_k',))
    pos = s['positions_m']
    msg = f'{where}.positions_m must be >= 3 strictly increasing positions on the barrel'
    if not isinstance(pos, list) or len(pos) < 3:
        raise ValueError(msg)
    try:
        pos = [num(f'{where}.positions_m[{i}]', v) for i, v in enumerate(pos)]
    except ValueError:
        raise ValueError(msg) from None
    if any(b <= a for a, b in zip(pos, pos[1:])) or pos[0] < 0 or pos[-1] > barrel:
        raise ValueError(msg)
    temps = s['temperature_k']
    tmsg = f'{where}.temperature_k needs one value in [250, 700] K per position'
    if not isinstance(temps, list) or len(temps) != len(pos):
        raise ValueError(tmsg)
    try:
        temps = [num(f'{where}.temperature_k[{i}]', v, lo=250.0, hi=700.0)
                 for i, v in enumerate(temps)]
    except ValueError:
        raise ValueError(tmsg) from None
    a = s.get('expansion_coefficient_per_k')
    if a is not None:
        if isinstance(a, bool) or not isinstance(a, (int, float)) or not math.isfinite(a) \
                or not 1e-6 < a < 1e-4:
            raise ValueError(f'{where}.expansion_coefficient_per_k must be in (1e-6, 1e-4) or '
                             'null')
        a = float(a)
    pv = s['provenance']
    if not isinstance(pv, str) or not pv.strip():
        raise ValueError(f'{where}.provenance must be a nonempty string')
    return {'positions_m': pos, 'temperature_k': temps, 'expansion_coefficient_per_k': a,
            'provenance': pv}


def _interp_held(xs, ys, x):
    """Linear interpolation; outside the scan the end value is held."""
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    lo, hi = 0, len(xs) - 1
    while hi - lo > 1:
        m = (lo + hi) // 2
        if xs[m] <= x:
            lo = m
        else:
            hi = m
    f = (x - xs[lo]) / (xs[hi] - xs[lo])
    return ys[lo] + f * (ys[hi] - ys[lo])


ST_FLAG_SUPPLIED = 'STRIP_TEMPERATURE_TERM_SUPPLIED_PROFILE'
ST_FLAG_COVER = 'STRIP_TEMPERATURE_SCAN_DOES_NOT_COVER_STRIP'
ST_FLAG_NO_MECH = 'STRIP_TEMPERATURE_TERM_WITHOUT_MECHANICAL_PROFILE'
ST_FLAG_STATE = 'STRIP_TEMPERATURE_CHANGES_A_BAND_STATE'
ST_MEANINGS = {
    'mechanical': "the model's flatness as it is today (width.shape.steady, with feedback)",
    'as_measured_hot': 'what a shapemeter without temperature compensation senses; also the '
                       'state of the strip in the mill and of a sample released while hot',
    'after_cooling': 'equal to mechanical (no flatness controller in the model); stated so '
                     'that the reader sees it',
    'after_cooling_if_hot_reading_held_flat': (
        'BOUNDING CASE: if a flatness control had removed everything the hot shapemeter '
        'showed, the cold strip would carry the negative of the thermal term (a hot fibre '
        'becomes tight); needs the controller of G5 to be more than a bound')}
ST_LIMITATIONS = (
    'The temperature profile is an input, not computed (no per-width heat balance, gap A3).',
    'The thermal strain is not fed back into the bite or the exit-tension feedback.',
    'Where the mechanical profile was saturation-scaled (slack band) the sum is indicative.',
    'The temperature at the shapemeter is assumed equal to the scan.',
    'The after-cooling profile assumes no creep or set in the coil (gap A8).',
    'No flatness controller: the bounding case is a bound, not a prediction.')


def strip_temperature_section(case, w, shape_steady, z_strip, strip_start, strip_end):
    """SPEC17 A1 / G6: flatness measured hot against after cooling, from a SUPPLIED scan.

    [D, re-derived in SPEC17] With eps_m the model's mechanical elongation (referred to a
    uniform temperature) the stress a shapemeter senses in the hot strip follows
    eps_m + eps_T; after the coil has cooled only eps_m is left. Without a flatness controller
    'after_cooling' equals 'mechanical'; the held-flat case is a bound. The term is reported
    beside the width section's verdicts and never folded into them or into any evidence.
    """
    s = w.get('strip_temperature')
    if s is None:
        return not_supplied('width_model.strip_temperature is null or absent')
    flags = [ST_FLAG_SUPPLIED]
    mech_ok = (isinstance(shape_steady, dict) and isinstance(shape_steady.get('z_m'), list)
               and isinstance(shape_steady.get('i_units_with_feedback'), list)
               and len(shape_steady['z_m']) > 2)
    z = list(shape_steady['z_m']) if mech_ok else list(z_strip)
    if len(z) < 3:
        raise ValueError('fewer than 3 strip samples for the strip temperature term')
    xs, ys = s['positions_m'], s['temperature_k']
    temps = [_interp_held(xs, ys, x) for x in z]
    dz = z[1] - z[0]
    a0, a1 = strip_start, strip_end
    extrap = max(0.0, min(xs[0], a1) - a0) + max(0.0, a1 - max(xs[-1], a0))
    if extrap > dz:
        flags.append(ST_FLAG_COVER)
    alpha = s['expansion_coefficient_per_k']
    th = (ss.thermal_flatness_term(z, temps) if alpha is None
          else ss.thermal_flatness_term(z, temps, expansion_coefficient_per_k=alpha))
    flags += th['flags']
    m = case['material']
    kw = dict(youngs_modulus_pa=m['youngs_modulus_pa'], poisson_ratio=STRIP_POISSON_RATIO,
              thickness_m=case['pass']['exit_thickness_m'],
              mean_tension_pa=case['pass']['exit_tension_pa'], yield_stress_pa=m['yield_stress_pa'])

    def prof(name, iu, available=True):
        f = ss.flatness_from_elongation(z, [v * 1e-5 for v in iu], **kw)
        return {'name': name, 'meaning': ST_MEANINGS[name], 'available': available,
                'i_units': f['i_units'], 'status': f['status'],
                'released_status': f['released_status'], 'max_i_units': f['max_i_units'],
                'min_i_units': f['min_i_units'], 'bands': f['bands']}
    zero = [0.0] * len(z)
    mech_iu = list(shape_steady['i_units_with_feedback']) if mech_ok else zero
    if not mech_ok:
        flags.append(ST_FLAG_NO_MECH)
    profiles = {
        'mechanical': prof('mechanical', mech_iu, mech_ok),
        'as_measured_hot': prof('as_measured_hot', [a + b for a, b in
                                                    zip(mech_iu, th['i_units'])]),
        'after_cooling': prof('after_cooling', mech_iu, mech_ok),
        'after_cooling_if_hot_reading_held_flat': prof(
            'after_cooling_if_hot_reading_held_flat', [-b for b in th['i_units']])}
    changes = []
    for src, other in (('mechanical', 'as_measured_hot'), ('as_measured_hot', 'mechanical')):
        for b in profiles[src]['bands']:
            o = _band_at(profiles[other]['bands'], b['peak_position_m'])
            differs = (o is None or o['state'] != b['state']
                       or o['state_after_tension_release'] != b['state_after_tension_release'])
            changes.append({
                'profile': src, 'peak_position_m': b['peak_position_m'],
                'peak_i_units': b['peak_i_units'], 'state': b['state'],
                'state_after_tension_release': b['state_after_tension_release'],
                'other_profile': other,
                'other_state': None if o is None else o['state'],
                'other_state_after_tension_release': (None if o is None else
                                                      o['state_after_tension_release']),
                'other_peak_i_units': None if o is None else o['peak_i_units'],
                'state_differs': differs})
    if any(c['state_differs'] for c in changes):
        flags.append(ST_FLAG_STATE)
    dev = th['temperature_deviation_k']
    return {'status': 'SCREENING_RESULT_NOT_PLANT_VALIDATED', 'not_supplied': False,
            'provenance': s['provenance'],
            'expansion_coefficient_per_k': th['expansion_coefficient_per_k'],
            'expansion_coefficient_basis': (
                '[M] 23.6e-6 /K, textbook value used by the gap reports, not verified there '
                '(default)' if alpha is None else 'supplied'),
            'i_units_per_kelvin': th['i_units_per_kelvin'],
            'z_m': z, 'temperature_k': temps, 'mean_temperature_k': th['mean_temperature_k'],
            'max_temperature_deviation_k': max(abs(d) for d in dev),
            'scan_coverage': {'scan_start_m': xs[0], 'scan_end_m': xs[-1],
                              'strip_start_m': a0, 'strip_end_m': a1,
                              'extrapolated_width_m': extrap,
                              'rule': 'linear between scan points; end values held outside'},
            'thermal_i_units': th['i_units'], 'profiles': profiles, 'state_changes': changes,
            'basis': {'thermal_term': th['formula_basis'],
                      'profiles': '[D, re-derived in SPEC17] hot = mechanical + thermal; after '
                                  'cooling = mechanical (no controller); held-flat = -thermal '
                                  '(bounding case)',
                      'literature': 'a hotter fibre reads loose in the mill and the difference '
                                    'disappears when the coil cools [TM-LA13 EX]; steel: '
                                    '1 C = 1.2 I-units [TM-LA30 EX]; about 2.4 I-units per K '
                                    'for aluminium [computed]'},
            'flags': flags, 'limitations': list(ST_LIMITATIONS)}


def _validate_friction_screen(s, barrel):
    if s is None:
        return None
    where = 'width_model.friction_stripe_screen'
    keys(where, s, (), ('reference_half_peak_width_m', 'stripes'))
    ref = s.get('reference_half_peak_width_m')
    if ref is not None:
        if isinstance(ref, bool) or not isinstance(ref, (int, float)) or not math.isfinite(ref) \
                or not 0 < ref <= 1:
            raise ValueError(f'{where}.reference_half_peak_width_m must be in (0, 1] m or null')
        ref = float(ref)
    stripes = s.get('stripes', [])
    if not isinstance(stripes, list):
        raise ValueError(f'{where}.stripes must be a list (it may be empty)')
    out = []
    for i, x in enumerate(stripes):
        w_i = f'{where}.stripes[{i}]'
        keys(w_i, x, ('position_m', 'half_peak_width_m', 'friction_change_fraction'),
             ('label',))
        pos = num(f'{w_i}.position_m', x['position_m'])
        if not 0 <= pos <= barrel:
            raise ValueError(f'{w_i}.position_m must be >= 0 and on the barrel')
        hw = num(f'{w_i}.half_peak_width_m', x['half_peak_width_m'])
        if not 0 < hw <= 1:
            raise ValueError(f'{w_i}.half_peak_width_m must be in (0, 1] m')
        fr = num(f'{w_i}.friction_change_fraction', x['friction_change_fraction'])
        if not -0.9 <= fr <= 5 or fr == 0:
            raise ValueError(f'{w_i}.friction_change_fraction must be in [-0.9, 5] and not 0')
        lab = x.get('label')
        if lab is not None and (not isinstance(lab, str) or not lab.strip()):
            raise ValueError(f'{w_i}.label must be a nonempty string or null')
        out.append({'position_m': pos, 'half_peak_width_m': hw,
                    'friction_change_fraction': fr, 'label': lab})
    return {'reference_half_peak_width_m': ref, 'stripes': out}


FS_FLAG_APPLIED = 'FRICTION_STRIPE_SCREEN_APPLIED'
FS_FLAG_NOT_SATURATED = 'FRICTION_STRIPE_LINEAR_FEEDBACK_NOT_SATURATED'
FS_PUBLISHED_EXPONENT = [2.0, 2.6]
FS_PUBLISHED_EXPONENT_NOTE = ('[derived by the bite report, slope read by eye from BT-S1 Fig. '
                              '6a; regimes II-III at fixed gauge and reduction]')
FS_TREND_END = ('Whether a friction stripe grows as gauge falls therefore depends on the '
                'exit-tension feedback, the least supported element of the shape chain.')
FS_SIGN_NOTE = ('A locally higher friction makes the strip locally thicker and the fibre tight; '
                'a locally lower friction makes it loose. For a hot roll stripe the film path '
                '(thinner film, more friction) therefore acts against the roll-growth path '
                '(larger roll, thinner strip). The net sign is not known (gap A2).')
FS_LIMITATIONS = (
    'Linear sensitivity chain: dh from dF/dmu times a supplied friction change; the band-wise '
    'saturation of the roll-bump chain is not applied.',
    'dF/dmu is a central difference (+-2 %) of a constant-friction bite; at foil gauge that '
    'bite is the experimental mattress model, which returns 0.42 of the reference load on '
    'the one published benchmark (physicroll.benchmarks, BT-V1).',
    'The with-feedback level rests on the linear exit-tension feedback: published mill models '
    'use it in this form [P3-IHI09 FT eq. 17; P3-OGA91 FT eq. 19, on entry and exit; P3-MAS83 '
    'FT flow chart], none of them validates its size for a narrow band at foil gauge, and '
    'P3-ZHA23 [EX] names the assumption that the stress at the bite exit equals the far-field '
    'stress; the compliance-only level is shown beside it.',
    'Friction is taken as uniform through the bite; no film model across the width, no '
    'starvation (BT-G12), no coupling to the roll temperature (gap A2); entry tension uniform.',
    'No evidence item: the screen does not change any hypothesis score (SPEC17 open decision '
    '3).')
FS_PLACEHOLDER_NOTE = ('The closure\'s slope is not supported by data (X22); these conversions '
                       'show orders of magnitude only.')


def _gauss(z, c, b, amp):
    return [amp * math.exp(-4 * math.log(2) * ((x - c) / b) ** 2) for x in z]


def _friction_i_units(z, dp, sp, feedback):
    h = sp['exit_thickness_m']
    tr = ss.transfer_force_profile(
        z, dp, bite_half_length_m=sp['bite_half_length_m'],
        strip_stiffness_per_width_pa=sp['strip_stiffness_per_width_pa'],
        roll_radius_m=sp['roll_radius_m'], roll_youngs_modulus_pa=sp['roll_youngs_modulus_pa'],
        roll_poisson_ratio=sp['roll_poisson_ratio'],
        exit_tension_force_sensitivity_per_width_m=(
            sp['exit_tension_force_sensitivity_per_width_m'] if feedback else None),
        exit_thickness_m=h, strip_youngs_modulus_pa=sp['strip_youngs_modulus_pa'],
        xi=sp['xi'])
    dh = tr['local_thickness_change_m']
    el = ss.differential_elongation(z, [h] * len(z), [h + v for v in dh], xi=sp['xi'])
    eps = el['elongation']
    m = math.fsum(eps) / len(eps)
    return tr, [1e5 * (e - m) for e in eps], eps


def _monotonic_words(values):
    if all(b > a for a, b in zip(values, values[1:])):
        return 'rises'
    if all(b < a for a, b in zip(values, values[1:])):
        return 'falls'
    overall = 'up' if values[-1] > values[0] else 'down'
    return f'is not monotonic (overall {overall})'


def friction_trend_text(rows):
    """Trend of the three quantities over the credible rows, ordered by falling exit gauge."""
    ok = sorted([r for r in rows if 'rejected' not in r], key=lambda r: -r['exit_thickness_m'])
    if len(ok) < 2:
        return ('Fewer than two assessable passes: no trend. ' + FS_TREND_END)
    span = (f'{ok[0]["exit_thickness_m"] * 1e3:.3g} -> {ok[-1]["exit_thickness_m"] * 1e3:.3g} '
            'mm')
    ex = [r['load_exponent_in_friction'] for r in ok]
    co = [abs(r['i_units_per_percent_friction_compliance_only']) for r in ok]
    fb = [abs(r['i_units_per_percent_friction_with_feedback']) for r in ok]
    names = ', '.join(r['label'].split()[0] for r in ok)
    return (f'As the exit gauge falls ({span}, {names}): the load '
            f'exponent in friction {_monotonic_words(ex)} ({ex[0]:.3g} to {ex[-1]:.3g}); the '
            f'compliance-only I-units per 1 % friction {_monotonic_words(co)} in magnitude '
            f'({co[0]:.3g} to {co[-1]:.3g}); with exit-tension feedback the magnitude '
            f'{_monotonic_words(fb)} (between {min(fb):.3g} and {max(fb):.3g}). '
            + FS_TREND_END)


def _friction_row(case, w, src, label, bite, sens, z, b_ref):
    width = case['pass']['width_m']
    sp, sp_basis = shape_params_or_none(case, bite, w, None if src is case['pass'] else src)
    if sp is None:
        raise ValueError('no bite and no shape inputs for this pass')
    mu = src['friction_coefficient']
    fpw = bite.separating_force_n / width
    m_mu = sens['dforce_dfriction_n'] / width
    zc = sp['strip_centre_m']
    k = min(range(len(z)), key=lambda i: abs(z[i] - zc))
    dp = [m_mu * v for v in _gauss(z, zc, b_ref, 0.01 * mu)]
    _, iu_fb, _ = _friction_i_units(z, dp, sp, True)
    _, iu_co, _ = _friction_i_units(z, dp, sp, False)
    nx = sp['exit_tension_force_sensitivity_per_width_m']
    return {'label': label, 'exit_thickness_m': src['exit_thickness_m'],
            'friction_coefficient': mu, 'force_per_width_n_m': fpw,
            'dforce_per_width_dfriction_n_m': m_mu,
            'load_exponent_in_friction': m_mu * mu / fpw,
            'i_units_per_percent_friction_with_feedback': iu_fb[k],
            'i_units_per_percent_friction_compliance_only': iu_co[k],
            'feedback_limit_i_units_per_percent': (
                None if not nx else -1e5 * m_mu * 0.01 * mu
                / (nx * sp['strip_youngs_modulus_pa'])),
            'shape_inputs_basis': sp_basis, 'bite_model': bite_model_name(bite),
            'bite_flags': list(bite.flags), 'sensitivity_bite_model': sens.get('bite_model')}, sp


def friction_stripes_section(case, w, op_bite, get_bite, friction_sensitivity, steady_shape,
                             th, trib, friction_row, bite_error=None):
    """SPEC17 BT-G4, screening version: a local friction difference as a band source.

    With ``M_mu = (dF/dmu)/width`` of the existing bite (central difference +-2 %), a friction
    stripe ``dmu(z)`` gives ``dp0' = M_mu*dmu`` at an unchanged gap, ``dh`` by
    ``strip_shape.transfer_force_profile`` (with and without the exit-tension feedback) and the
    flatness as the shape chain computes it. Reported beside the roll-bump chain, never summed
    into it, and never evidence (open decision 3).
    """
    s = w.get('friction_stripe_screen')
    if s is None:
        return not_supplied('width_model.friction_stripe_screen is null or absent')
    if op_bite is None or friction_sensitivity is None:
        return {'status': 'NOT_ASSESSABLE', 'not_supplied': False,
                'reason': ('no bite for the case pass'
                           + (f' ({bite_error})' if bite_error else '')
                           + ': dF/dmu is not available'), 'flags': []}
    b_ref = s['reference_half_peak_width_m'] or REFERENCE_HALF_PEAK_WIDTH_M
    p = case['pass']
    centre, width = th.centre, th.width
    if isinstance(steady_shape, dict) and isinstance(steady_shape.get('z_m'), list) \
            and len(steady_shape['z_m']) >= 4:
        z = list(steady_shape['z_m'])
        grid_basis = 'the strip samples of width.shape.steady'
    else:
        n = max(4, int(round(width / 0.005)))
        z = [centre - width / 2 + (i + 0.5) * width / n for i in range(n)]
        grid_basis = 'a uniform 5 mm grid over the strip (no steady shape)'
    flags = [FS_FLAG_APPLIED]
    # passes: the case pass and every other schedule pass (a schedule row that IS the case
    # pass is listed once, under its own label, with the operating bite)
    srcs, case_label = [], 'case pass'
    for r in case['schedule']:
        if is_case_pass(case, r):
            case_label = r['label']
    srcs.append((case_label, p, True))
    srcs += [(r['label'], r, False) for r in case['schedule'] if not is_case_pass(case, r)]
    rows, case_row, case_sp = [], None, None
    for label, src, is_case in srcs:
        try:
            bite = op_bite if is_case else get_bite(src)
            sens = friction_sensitivity(src)
            row, sp = _friction_row(case, w, src, label, bite, sens, z, b_ref)
            if is_case:
                case_row, case_sp = row, sp
        except ValueError as exc:
            row = {'label': label, 'exit_thickness_m': src['exit_thickness_m'],
                   'friction_coefficient': src['friction_coefficient'], 'rejected': str(exc)}
        row['is_case_pass'] = is_case
        rows.append(row)
    rows.sort(key=lambda r: -r['exit_thickness_m'])
    out = {'status': 'SCREENING_RESULT_NOT_PLANT_VALIDATED', 'not_supplied': False,
           'grid_basis': grid_basis, 'reference_half_peak_width_m': b_ref,
           'reference_half_peak_width_basis': ('supplied' if s['reference_half_peak_width_m']
                                               else 'default, the gauge trend\'s reference'),
           'per_pass': rows, 'trend_text': friction_trend_text(rows),
           'sign_note': FS_SIGN_NOTE, 'stripes': []}
    if case_row is None:
        out.update(status='NOT_ASSESSABLE', reason=next(
            (r['rejected'] for r in rows if r['is_case_pass']), 'case pass not assessable'),
            flags=flags, limitations=list(FS_LIMITATIONS))
        return out
    fb_value = case_row['i_units_per_percent_friction_with_feedback']
    out['case_pass'] = {
        'label': case_row['label'], 'force_per_width_n_m': case_row['force_per_width_n_m'],
        'friction_coefficient': case_row['friction_coefficient'],
        'dforce_per_width_dfriction_n_m': case_row['dforce_per_width_dfriction_n_m'],
        'load_exponent_in_friction': case_row['load_exponent_in_friction'],
        'published_load_exponent': list(FS_PUBLISHED_EXPONENT),
        'published_load_exponent_note': FS_PUBLISHED_EXPONENT_NOTE}
    out['reference'] = {
        'stripe': (f'Gaussian friction stripe dmu = 0.01*mu*exp(-4 ln2 ((z - z_c)/b)^2) at the '
                   f'strip centre, b = {b_ref:g} m'),
        'i_units_per_percent_friction_with_feedback': fb_value,
        'i_units_per_percent_friction_compliance_only':
            case_row['i_units_per_percent_friction_compliance_only'],
        'friction_change_fraction_for_reporting_threshold': (
            None if fb_value == 0 else 0.01 * 2 / abs(fb_value)),
        'feedback_limit_i_units_per_percent': case_row['feedback_limit_i_units_per_percent']}
    mu, m_mu, sp = case_row['friction_coefficient'], case_row['dforce_per_width_dfriction_n_m'], \
        case_sp
    for i, st in enumerate(s['stripes']):
        dmu = _gauss(z, st['position_m'], st['half_peak_width_m'],
                     st['friction_change_fraction'] * mu)
        tr, _, eps = _friction_i_units(z, [m_mu * v for v in dmu], sp, True)
        fl = ss.flatness_from_elongation(
            z, eps, youngs_modulus_pa=sp['strip_youngs_modulus_pa'],
            poisson_ratio=sp['strip_poisson_ratio'], thickness_m=sp['exit_thickness_m'],
            mean_tension_pa=sp['mean_tension_pa'], yield_stress_pa=sp['yield_stress_pa'])
        band = _band_at(fl['bands'], st['position_m'])
        peak = max(fl['i_units'], key=abs)
        if any(b['state'] == 'MANIFEST_BUCKLE' for b in fl['bands']):
            if FS_FLAG_NOT_SATURATED not in flags:
                flags.append(FS_FLAG_NOT_SATURATED)
        out['stripes'].append({
            'index': i, 'label': st['label'], 'position_m': st['position_m'],
            'half_peak_width_m': st['half_peak_width_m'],
            'friction_change_fraction': st['friction_change_fraction'],
            'peak_local_thickness_change_m': tr['peak_local_thickness_change_m'],
            'peak_i_units': peak, 'sense': None if band is None else band['sense'],
            'state': 'BELOW_REPORTING_THRESHOLD' if band is None else band['state'],
            'state_after_tension_release': (None if band is None
                                            else band['state_after_tension_release']),
            'band': band, 'bands': fl['bands'], 'i_units': fl['i_units'], 'z_m': z,
            'reporting_threshold_i_units': ss.DEFAULT_REPORTING_THRESHOLD_I_UNITS})
    if trib is not None and isinstance(friction_row, dict) \
            and friction_row.get('film_ratio') is not None:
        out['conversion_placeholder'] = _friction_placeholder(trib, friction_row)
    out['flags'] = flags
    out['limitations'] = list(FS_LIMITATIONS)
    return out


def _friction_placeholder(trib, row):
    from . import band_process as bproc
    from . import bite_tribology as bt
    _, fin, clo = bproc.tribology_objects(trib)
    lam = row['film_ratio']
    load_sharing = clo.model == 'load_sharing_curve'
    if load_sharing and row.get('dmu_dlambda') is not None:
        d = row['dmu_dlambda']             # the friction row's slope (its bite state)
    else:
        d = bt.friction_coefficient(lam, clo)['dmu_dlambda']
    beta = trib['lubricant']['temperature_viscosity_coefficient_per_k']
    rr, rs = fin.roll_roughness_rq_m, fin.strip_roughness_rq_m
    mu_used = row.get('used_friction_coefficient', row.get('supplied_friction_coefficient'))
    per_k = d * lam * (-beta)
    per_rough = d * lam * (-0.1 * rr ** 2 / (rr ** 2 + rs ** 2))
    extra = ({'friction_closure': 'load_sharing_curve', 'note_closure': bt.LOAD_SHARING_NOTE}
             if load_sharing else {})      # keys only then
    return {**extra, 'flags': [bt.LOAD_SHARING_FLAG if load_sharing else bt.PLACEHOLDER_FLAG],
            'film_ratio': lam, 'dmu_dlambda': d,
            'friction_change_per_kelvin_oil': per_k,
            'friction_change_per_kelvin_oil_fraction': None if not mu_used else per_k / mu_used,
            'friction_change_per_10_percent_roll_roughness': per_rough,
            'friction_change_per_10_percent_roll_roughness_fraction':
                None if not mu_used else per_rough / mu_used,
            'friction_coefficient_used': mu_used,
            'basis': ('dmu/dT = dmu/dLambda * Lambda * (-beta) (film proportional to the inlet '
                      'viscosity, eta0 ~ exp(-beta dT)); dmu per +10 % roll Rq = dmu/dLambda * '
                      'Lambda * (-0.1 Rq_r^2/(Rq_r^2 + Rq_s^2)) [D]; '
                      + ('load-sharing closure' if load_sharing else 'placeholder closure')),
            'note': FS_PLACEHOLDER_NOTE}


def _case_radii(case):
    """(label, radius) of every roller or coil radius the case gives (SPEC17 G12)."""
    out = []
    w = case.get('width_model')
    if w is not None:
        if w.get('deflector_roll_radius_m') is not None:
            out.append(('width_model.deflector_roll_radius_m', w['deflector_roll_radius_m']))
        coil = w.get('coil')
        if coil is not None:
            out.append(('width_model.coil.inner_radius_m', coil['inner_radius_m']))
            out.append(('width_model.coil.outer_radius_m', coil['outer_radius_m']))
    k = case.get('kinematics') or {}
    for i, d in enumerate(k.get('deflector_roll_diameters_m') or []):
        out.append((f'kinematics.deflector_roll_diameters_m[{i}]/2', d / 2))
    if k.get('exit_coil_diameter_m') is not None:
        out.append(('kinematics.exit_coil_diameter_m/2', k['exit_coil_diameter_m'] / 2))
    return out


TL_PUBLISHED_PITCH_M = [0.005, 0.020]
TL_HOW_TO_TEST = ('Measure the pitch at two coil radii and two gauges: this candidate predicts '
                  'pitch proportional to sqrt(radius x gauge).')
TL_BASIS = ('entrained-air corrugation in winding has the same remedies and thin-gauge trend '
            '[SS-S53 EX, SS-S66 EX]; wavelength formula re-derived (classical shell); no onset '
            'condition, no air-film model (G9, G10)')
TL_NOTE = ('not evidence: almost any foil coil gives a candidate pitch inside the published '
           '5-20 mm')


def candidate_tension_line_pitch(exit_thickness_m, radii, observed_spacing_m=None):
    """SPEC17 G12: the shell-buckling pitch at each radius of the case; a candidate for
    comparison only, never evidence (the tension-line rules are unchanged)."""
    out = {'formula': 'pitch = 2*pi*sqrt(R*t)/(12*(1 - nu^2))^(1/4) [D, re-derived in SPEC17; '
                      'reported from memory as 3.47*sqrt(R*t)]',
           'poisson_ratio': STRIP_POISSON_RATIO, 'rows': [], 'pitch_range_m': None,
           'published_pitch_m': list(TL_PUBLISHED_PITCH_M),
           'observed_spacing_m': observed_spacing_m, 'observed_inside_candidate_range': None,
           'how_to_test': TL_HOW_TO_TEST, 'basis': TL_BASIS, 'note': TL_NOTE}
    if exit_thickness_m >= FOIL_GAUGE_M:
        out['status'] = 'NOT_APPLICABLE_ABOVE_FOIL_GAUGE'
        return out
    if not radii:
        out['status'] = 'NO_RADIUS_IN_CASE'
        return out
    rows = [{'where': where, 'radius_m': r,
             'pitch_m': ss.shell_buckling_wavelength_m(r, exit_thickness_m, STRIP_POISSON_RATIO)}
            for where, r in radii]
    lo, hi = min(x['pitch_m'] for x in rows), max(x['pitch_m'] for x in rows)
    out.update(status='CANDIDATE_NOT_ESTABLISHED', rows=rows, pitch_range_m=[lo, hi])
    if observed_spacing_m is not None:
        out['observed_inside_candidate_range'] = lo <= observed_spacing_m <= hi
    return out


def _validate_roll_profile(s, barrel):
    if s is None:
        return None
    where = 'width_model.roll_ground_profile'
    keys(where, s, ('positions_m', 'radius_deviation_m', 'provenance'),
         ('detrend_order', 'rolls_carrying'))
    pos = s['positions_m']
    msg = f'{where}.positions_m must be >= 5 strictly increasing positions on the barrel'
    if not isinstance(pos, list) or len(pos) < 5:
        raise ValueError(msg)
    try:
        pos = [num(f'{where}.positions_m[{i}]', v) for i, v in enumerate(pos)]
    except ValueError:
        raise ValueError(msg) from None
    if any(b <= a for a, b in zip(pos, pos[1:])) or pos[0] < 0 or pos[-1] > barrel:
        raise ValueError(msg)
    dev = s['radius_deviation_m']
    dmsg = f'{where}.radius_deviation_m needs one value in [-1e-3, 1e-3] m per position'
    if not isinstance(dev, list) or len(dev) != len(pos):
        raise ValueError(dmsg)
    try:
        dev = [num(f'{where}.radius_deviation_m[{i}]', v, lo=-1e-3, hi=1e-3)
               for i, v in enumerate(dev)]
    except ValueError:
        raise ValueError(dmsg) from None
    order = s.get('detrend_order', ROLL_PROFILE_DETREND_ORDER_DEFAULT)
    if order is not None and (isinstance(order, bool) or not isinstance(order, int)
                              or not 0 <= order <= 6):
        raise ValueError(f'{where}.detrend_order must be an int in [0, 6] or null')
    nr = s.get('rolls_carrying', 1)
    if isinstance(nr, bool) or nr not in (1, 2):
        raise ValueError(f'{where}.rolls_carrying must be 1 or 2')
    pv = s['provenance']
    if not isinstance(pv, str) or not pv.strip():
        raise ValueError(f'{where}.provenance must be a nonempty string')
    return {'positions_m': pos, 'radius_deviation_m': dev, 'detrend_order': order,
            'rolls_carrying': nr, 'provenance': pv}


# SPEC20 part 3: order 2 removes a parabolic crown only; on a cosine-ground roll (80 um crown
# on diameter, 70 degree half angle) it leaves a W-shaped residual of 0.68 um peak to peak on
# radius, order 4 under 0.02 um [computed, prototypes/grinding-research/detrend_check.py,
# curve form assumed]
ROLL_PROFILE_DETREND_ORDER_DEFAULT = 4
DETREND_ORDERS_COMPARED = (2, 4)
RP_FLAG_ORDER = 'ROLL_PROFILE_BANDS_DEPEND_ON_DETREND_ORDER'
# SPEC20 part 4: two samples per feature [D]; the narrow stripe of the guide's worked case [D]
NARROW_STRIPE_REFERENCE_WIDTH_M = 0.030
RP_FLAG_GRID = 'ROLL_PROFILE_GRID_TOO_COARSE'
RP_ORDER_SENTENCE = ('The bands of this profile depend on the de-trending order: subtract the '
                     "grinder's target curve before entering the profile, or state the curve.")
RP_FLAG_SUPPLIED = 'ROLL_GROUND_PROFILE_SUPPLIED'
RP_FLAG_BAND = 'ROLL_GROUND_PROFILE_BAND_ABOVE_THRESHOLD'
RP_LIMITATIONS = (
    "The profile is one roll's ground shape, measured cold and off the mill.",
    'Marks narrower than about two grid cells or than 4a (four bite half-lengths) are smoothed.',
    'No wear growth during the campaign.',
    'No barrel-position modulation by roll bending (needs the roll stack, gap G1).',
    'The removed polynomial (crown or camber) is reported only; it is not passed to the crown '
    'or heredity model.',
    'The hypotheses roll_surface_band and grinding_feed_marks stay rule-based and do not read '
    'this section.',
    'A report taken on a roll not thermally settled carries a thermal profile of the size of '
    'the grinding tolerance: 3.3 um per K on a 280 mm roll [computed; rest time about a day, '
    'RG5].',
    'Grinder gauges measure diameter: deviations are halved for the radius input.')
RP_PUBLISHED_STIFFNESS = ('thin aluminium 0.236 mm: 176 / 57.8 kN/mm2, ratio 3.04; thin '
                          'stainless: ratio 28, transfer almost negligible (model output) '
                          '[SS-S3 FT]')
RP_LV_KEYS = ('status', 'released_status', 'z_m', 'local_radius_deviation_m',
              'local_thickness_change_m', 'i_units_with_feedback', 'i_units_linear_feedback',
              'rigid_transfer_bound_i_units', 'compliance_only_peak_i_units',
              'feedback_peak_i_units', 'linear_feedback_peak_i_units', 'levels', 'flags')


def roll_profile_section(case, w, sp, shape_reason, z, th, thermal_steady, bite=None):
    """SPEC17 G13: a measured roll ground profile through the existing transfer.

    The supplied radius deviation (one roll, positive = larger roll) is interpolated onto the
    width section's grid (end values held outside the scan), de-trended over the strip by
    ``roll_thermal.local_stripes`` (the removed polynomial is reported, not passed on) and put
    through ``shape_levels`` exactly as a thermal stripe [SS-S3 FT: grinding residuals and
    wear transfer like thermal stripes; the transfer itself is the project's, D]. Reported
    beside the width section, never evidence.
    """
    s = w.get('roll_ground_profile')
    if s is None:
        return not_supplied('width_model.roll_ground_profile is null or absent')
    if sp is None:
        return {'status': 'NOT_ASSESSABLE', 'not_supplied': False,
                'reason': shape_reason or 'no shape parameters', 'flags': []}
    xs, ys = s['positions_m'], s['radius_deviation_m']
    a0, a1 = th.centre - th.width / 2, th.centre + th.width / 2
    if xs[-1] < a0 or xs[0] > a1:
        # held end values over the whole strip would read as a flat roll: not a measurement
        return {'status': 'NOT_ASSESSABLE', 'not_supplied': False, 'flags': [],
                'reason': f'the measured profile ({xs[0]:.4g} to {xs[-1]:.4g} m) lies entirely '
                          f'outside the strip ({a0:.4g} to {a1:.4g} m): it says nothing about the '
                          'roll under the strip'}
    vals = [_interp_held(xs, ys, x) for x in z]
    dz = z[1] - z[0]
    extrap = max(0.0, min(xs[0], a1) - a0) + max(0.0, a1 - max(xs[-1], a0))
    spr = dict(sp, n_rolls=s['rolls_carrying'])

    def detrended(order):
        lo_ = rt.local_stripes(z, vals, th.centre, th.width, threshold_m=STRIPE_THRESHOLD_M,
                               smooth_order=order)
        bz = dict(zip(lo_['z_m'], lo_['local_radius_deviation_m']))
        dv = [bz.get(x, 0.0) for x in z]
        return lo_, bz, dv, shape_levels(z, dv, spr)
    loc, by_z, dev, lv = detrended(s['detrend_order'])
    smooth = [a - b for a, b in zip(
        [v for x, v in zip(z, vals) if x in by_z], loc['local_radius_deviation_m'])]
    out = {'status': 'SCREENING_RESULT_NOT_PLANT_VALIDATED', 'not_supplied': False,
           'provenance': s['provenance'], 'detrend_order': s['detrend_order'],
           'rolls_carrying': s['rolls_carrying'],
           'scan_coverage': {'scan_start_m': xs[0], 'scan_end_m': xs[-1], 'strip_start_m': a0,
                             'strip_end_m': a1, 'extrapolated_width_m': extrap,
                             'rule': 'linear between scan points; end values held outside'},
           'removed_polynomial_m': smooth, 'removed_polynomial_z_m': list(loc['z_m']),
           'removed_polynomial_peak_to_peak_m': (max(smooth) - min(smooth)) if smooth else 0.0,
           'removed_polynomial_note': ('the removed crown or camber belongs to the crown model; '
                                       'it is reported and drawn, not passed to it'),
           'measured_on_strip_m': [v for x, v in zip(z, vals) if x in by_z],
           'stripes': loc['stripes'], 'local_stripes_status': loc['status'],
           'local_stripes_flags': loc['flags']}
    out.update({k: lv[k] for k in RP_LV_KEYS if k in lv})
    stripe_input = {'stripes': loc['stripes'], 'z_m': z, 'local_deviation_m': dev}
    try:
        out['stripe_table'] = steady_stripe_table(stripe_input, lv, spr)
        out['stripe_table_basis'] = 'steady_stripe_table (states and onsets per stripe)'
    except (ValueError, KeyError):
        out['stripe_table'] = [dict(position_m=st['peak_position_m'],
                                    peak_radius_deviation_m=st['peak_deviation_m'],
                                    width_at_half_peak_m=st['width_at_half_peak_m'],
                                    **stripe_states(lv, st['peak_position_m']))
                               for st in loc['stripes']]
        out['stripe_table_basis'] = 'stripe_states at each stripe peak'
    # combined with the thermal stripes of the same roll
    if not isinstance(thermal_steady, dict) or 'local_deviation_m' not in thermal_steady:
        out['combined_with_thermal'] = not_supplied('no roll thermal solution')
    elif s['rolls_carrying'] != w['rolls_carrying_stripe']:
        out['combined_with_thermal'] = not_assessable(
            f'rolls_carrying {s["rolls_carrying"]} differs from '
            f'width_model.rolls_carrying_stripe {w["rolls_carrying_stripe"]}: the two radius '
            'deviations are not on the same roll(s)')
    else:
        comb = shape_levels(thermal_steady['z_m'],
                            [a + _interp_held(z, dev, x) for x, a in
                             zip(thermal_steady['z_m'], thermal_steady['local_deviation_m'])],
                            sp)
        out['combined_with_thermal'] = {k: comb[k] for k in RP_LV_KEYS if k in comb}
    # stiffness indicator [SS-S3 FT idea and ratios; the project's analogue D]
    p = case['pass']
    big = max(loc['stripes'], key=lambda x: abs(x['peak_deviation_m']), default=None)
    a_half = sp['bite_half_length_m']
    lam = None if big is None else min(max(2 * big['width_at_half_peak_m'], 4 * a_half),
                                       sp['roll_radius_m'])
    roll_term = (None if lam is None else 1 / (2 * ss.roll_line_compliance_m2_n(
        lam, a_half, sp['roll_youngs_modulus_pa'], sp['roll_poisson_ratio'])))
    kf1 = (None if bite is None else bite.separating_force_n / p['width_m']
           / (p['entry_thickness_m'] - p['exit_thickness_m']))
    out['stiffness_check'] = {
        'strip_foundation_modulus_pa': kf1,
        'strip_foundation_modulus_basis': ("(F/width)/(h_entry - h_exit), Patel's kf1 as the "
                                           'report restates it [SS-S3 FT]'),
        'roll_term_pa': roll_term, 'wavelength_m': lam,
        'wavelength_basis': 'twice the half-peak width of the largest stripe, clamped to [4a, R]',
        'ratio_strip_to_roll': (None if kf1 is None or not roll_term else kf1 / roll_term),
        'published_context': RP_PUBLISHED_STIFFNESS,
        'basis': ("roll term 1/(2*C(lam)) is the project's analogue, not Patel's kf2 (its "
                  'definition was not recorded) [D]')}
    # observed positions: information only
    obs = case['observation']
    if obs['band_positions_across_width_m']:
        tol, tbasis = position_tolerance(obs, w['spray_header']['nozzle_pitch_m'],
                                         layout_spacing(w)[0])
        peaks = [b['peak_position_m'] for b in lv['levels']['with_feedback']['bands']]
        out['position_match'] = {
            'tolerance_m': tol, 'tolerance_basis': tbasis,
            'matches': ss.match_positions(peaks, obs['band_positions_across_width_m'],
                                          tol)['matches'],
            'note': 'information only: not evidence'}
    else:
        out['position_match'] = None
    flags = list(lv.get('flags') or []) + [RP_FLAG_SUPPLIED]
    if lv['levels']['with_feedback']['bands']:
        flags.append(RP_FLAG_BAND)
    # SPEC20 part 3: the bands with de-trending orders 2 and 4 (always computed)
    tol, tbasis = position_tolerance(obs, w['spray_header']['nozzle_pitch_m'],
                                     layout_spacing(w)[0])
    runs = {}
    for order in DETREND_ORDERS_COMPARED:
        runs[order] = ((loc, dev, lv) if order == s['detrend_order']
                       else (lambda r: (r[0], r[2], r[3]))(detrended(order)))

    def bands_of(lv_):
        return [{'peak_position_m': b['peak_position_m'], 'peak_i_units': b['peak_i_units'],
                 'state': b['state'],
                 'state_after_tension_release': b['state_after_tension_release']}
                for b in lv_['levels']['with_feedback']['bands']]
    b2, b4 = (bands_of(runs[o][2]) for o in DETREND_ORDERS_COMPARED)

    def same(a, b):
        if len(a) != len(b):
            return False
        return all(abs(x['peak_position_m'] - y['peak_position_m']) <= tol
                   and x['state'] == y['state']
                   and x['state_after_tension_release'] == y['state_after_tension_release']
                   for x, y in zip(a, b))
    diffs = [abs(a - b) for a, b in zip(runs[2][1], runs[4][1])]
    k = max(range(len(z)), key=lambda i: diffs[i])
    depends = not same(b2, b4)
    out['detrend_sensitivity'] = {
        'bands_order_2': b2, 'bands_order_4': b4,
        'largest_local_deviation_difference_m': diffs[k],
        'largest_difference_position_m': z[k], 'bands_depend_on_order': depends,
        'position_tolerance_m': tol, 'position_tolerance_basis': tbasis,
        'sentence': RP_ORDER_SENTENCE if depends else None,
        'basis': ('order 2 removes a parabolic crown only; on a cosine-ground roll it leaves a '
                  'W-shaped residual (0.68 um peak to peak on radius for an 80 um diameter '
                  'crown, 70 degree half angle), order 4 under 0.02 um [computed, curve form '
                  'assumed]')}
    if depends:
        flags.append(RP_FLAG_ORDER)
    # SPEC20 part 4: what the station grid can carry (a flag and a sentence only)
    gaps = [b - a for a, b in zip(xs, xs[1:]) if b > a0 and a < a1]
    largest = max(gaps) if gaps else None
    resolvable = None if largest is None else 2 * largest
    ref = obs['band_width_m']
    ref_basis = ('observation.band_width_m' if ref is not None else
                 f'{NARROW_STRIPE_REFERENCE_WIDTH_M * 1e3:g} mm, the narrow stripe of the '
                 "guide's worked case [D]")
    ref = ref if ref is not None else NARROW_STRIPE_REFERENCE_WIDTH_M
    coarse = resolvable is not None and resolvable > ref
    out['grid'] = {'largest_spacing_inside_strip_m': largest,
                   'smallest_resolvable_width_m': resolvable,
                   'basis': 'two samples per feature [D]',
                   'reference_width_m': ref, 'reference_width_basis': ref_basis,
                   'too_coarse': coarse,
                   'sentence': (f'this profile cannot show a mark narrower than '
                                f'{resolvable * 1e3:.3g} mm; a missing band here does not mean '
                                'the roll has none' if coarse else None)}
    if coarse:
        flags.append(RP_FLAG_GRID)
    out['flags'] = flags
    out['limitations'] = list(RP_LIMITATIONS)
    return out


def _troughs(case, w, obs):
    p, spans = case['pass'], case['spans']
    out = {}
    for name, h, length, tension in (
            ('entry_span', p['entry_thickness_m'], spans['entry_span_length_m'],
             p['entry_tension_pa']),
            ('exit_span', p['exit_thickness_m'], spans['exit_span_length_m'],
             p['exit_tension_pa'])):
        if not tension > 0:
            out[name] = not_assessable('no span tension entered, so trough onset cannot be '
                                       'assessed (the trough and wrinkle thresholds scale with '
                                       'the span tension)')
            continue
        try:
            r = ss.tension_trough_screen(
                h, length, tension, p['width_m'], roller_radius_m=w['deflector_roll_radius_m'],
                lateral_compressive_stress_pa=w['lateral_compressive_stress_pa'],
                observed_spacing_m=obs['band_spacing_m'],
                youngs_modulus_pa=case['material']['youngs_modulus_pa'],
                poisson_ratio=STRIP_POISSON_RATIO)
            out[name] = {k: r[k] for k in (
                'status', 'thickness_m', 'span_length_m', 'tension_stress_pa',
                'wrinkle_wavelength_m', 'wrinkle_amplitude_m',
                'expected_trough_count_across_width', 'trough_critical_lateral_stress_pa',
                'roller_radius_m', 'roller_wrinkle_critical_lateral_stress_pa',
                'lateral_compressive_stress_pa', 'observed_spacing_to_wavelength_ratio',
                'observed_spacing_consistent', 'flags')}
            if h < FOIL_GAUGE_M:
                out[name]['wide_foil_note'] = WIDE_FOIL_TROUGH_NOTE
            _span_generators(case, w, name, h, length, tension, out[name], obs)
        except ValueError as exc:
            out[name] = {'status': 'REJECTED', 'error': str(exc)}
    return out


def _span_generators(case, w, name, h, length, tension, row, obs):
    """SPEC19 package 12 (G11): the lateral stress that the entered roller misalignment and
    taper put into this span. A supplied plant stress keeps driving the screen exactly as
    before; the computed one is then reported beside it and compared. Without a supplied
    stress, a computed one drives the screen (``lateral_stress_basis``)."""
    supplied = w['lateral_compressive_stress_pa']
    row['lateral_stress_basis'] = None if supplied is None else SPAN_LATERAL_BASIS_SUPPLIED
    sa = w.get('span_alignment')
    sp = None if sa is None else sa.get(name)
    if sp is None:
        row['generators'] = not_supplied(
            'no width_model.span_alignment' if sa is None else
            f'no width_model.span_alignment.{name}')
        return
    p, e = case['pass'], case['material']['youngs_modulus_pa']
    rr = sp['roller_radius_m']
    rr_src = f'width_model.span_alignment.{name}.roller_radius_m'
    if rr is None:
        rr, rr_src = w['deflector_roll_radius_m'], 'width_model.deflector_roll_radius_m'
    if rr is None:
        rr_src = 'not given'
    try:
        g = ss.span_lateral_stress(
            h, length, tension, p['width_m'], misalignment_rad=sp['misalignment_m_per_m'],
            taper_radius_difference_m=sp['taper_radius_difference_m'], roller_radius_m=rr,
            roller=sp['roller'], youngs_modulus_pa=e, poisson_ratio=STRIP_POISSON_RATIO)
    except ValueError as exc:
        row['generators'] = failed('span_alignment', exc)
        return
    g = {k: v for k, v in g.items() if k != 'sources'}
    g.update({'status': 'COMPUTED', 'not_supplied': False, 'roller_radius_source': rr_src,
              'provenance': sa['provenance']})
    row['generators'] = g
    lat = g['computed_lateral_compressive_stress_pa']
    if lat is None:
        return
    screen = ss.tension_trough_screen(
        h, length, tension, p['width_m'], roller_radius_m=rr, lateral_compressive_stress_pa=lat,
        observed_spacing_m=obs['band_spacing_m'], youngs_modulus_pa=e,
        poisson_ratio=STRIP_POISSON_RATIO)
    if supplied is None:
        row.update({'status': screen['status'], 'lateral_compressive_stress_pa': lat,
                    'roller_radius_m': rr,
                    'roller_wrinkle_critical_lateral_stress_pa':
                        screen['roller_wrinkle_critical_lateral_stress_pa'],
                    'flags': screen['flags'],
                    'lateral_stress_basis': SPAN_LATERAL_BASIS_COMPUTED})
        return
    g['supplied_vs_computed'] = {
        'supplied_pa': supplied, 'computed_pa': lat,
        'computed_over_supplied': None if supplied == 0 else lat / supplied,
        'status_from_supplied': row['status'], 'status_from_computed': screen['status'],
        'statuses_agree': row['status'] == screen['status'],
        'note': 'the supplied plant value drives the screen and the evidence; the computed '
                'value is shown beside it'}


def position_tolerance(obs, nozzle_pitch, smallest_spacing=None):
    """SPEC29 package 9: ``smallest_spacing`` (a header of mixed spacing) replaces the pitch:
    a quarter of the smallest spacing [D, SPEC29: analyst choice, O11]."""
    if obs['band_width_m'] is not None:
        return obs['band_width_m'] / 2, 'half the observed band width'
    if smallest_spacing is not None:
        return smallest_spacing / 4, ('one quarter of the smallest nozzle spacing (the nozzles '
                                      'are not all the same distance apart)')
    if nozzle_pitch is not None:
        return nozzle_pitch / 4, 'one quarter of the nozzle pitch'
    return POSITION_TOLERANCE_DEFAULT_M, '10 mm default (no band width or nozzle pitch)'


# ============================================================================= SPEC29 package 9
MIXED_SPACING_MATCH = 'MATCHES_REAL_NOZZLE_DISTANCE'
MIXED_SPACING_NO_MATCH = 'DOES_NOT_MATCH_REAL_NOZZLE_DISTANCE'
MIXED_SPACING_NOT_COMPARABLE = 'NOT_COMPARABLE_MIXED_SPACING'
MIXED_SPACING_BASIS = ('each observed gap (between neighbouring observed band positions) against '
                       'the distance between the real nozzles nearest its two ends, within the '
                       'position tolerance; a band spacing alone is not comparable with nozzles '
                       'that are not all the same distance apart [D, SPEC29: analyst choice, '
                       'O13]')


def header_layout_entered(w):
    """True when the width model's header or one of its rows enters nozzle positions or
    blocks (SPEC29 package 9)."""
    if w is None:
        return False
    if (w.get('spray_header') or {}).get('layout') is not None:
        return True
    sr = w.get('spray_rows')
    return sr is not None and any(r.get('layout') is not None for r in sr['rows'])


def side_entered(w):
    """True when the header or a row records the side of the roll (SPEC29 package 9)."""
    if (w.get('spray_header') or {}).get('side') is not None:
        return True
    sr = w.get('spray_rows')
    return sr is not None and any(r.get('side') is not None for r in sr['rows'])


def layout_spacing(w):
    """(smallest spacing, nozzle positions) of a width model whose header or rows enter a
    layout; (None, None) otherwise. With rows: the smallest spacing over the rows (an equal
    row by its pitch) and the positions of every row, merged."""
    if not header_layout_entered(w):
        return None, None
    length = w['roll']['barrel_length_m']
    sr = w.get('spray_rows')
    hdrs = [_header(w)] if sr is None else [srw.row_header(r, w['spray_header'])
                                             for r in sr['rows']]
    smallest, xs = None, set()
    for h in hdrs:
        pos = h.nozzle_positions(length)
        if h.layout is not None and len(pos) > 1:
            sp = min(b - a for a, b in zip(pos, pos[1:]))
        else:
            sp = h.nozzle_pitch_m
        smallest = sp if smallest is None else min(smallest, sp)
        xs |= set(pos)
    return smallest, sorted(xs)


def real_spacing_match(obs_positions, nozzle_positions, tol):
    """Each gap between neighbouring observed positions against the distance between the
    nozzles nearest its two ends (SPEC29 package 9, ``MIXED_SPACING_BASIS``)."""
    pos = sorted(set(obs_positions))
    rows = []
    for a, b in zip(pos, pos[1:]):
        ia = min(range(len(nozzle_positions)), key=lambda k: abs(nozzle_positions[k] - a))
        ib = min(range(len(nozzle_positions)), key=lambda k: abs(nozzle_positions[k] - b))
        real = nozzle_positions[ib] - nozzle_positions[ia]
        ok = ia != ib and abs((b - a) - real) <= tol
        rows.append({'gap_m': b - a, 'from_m': a, 'to_m': b, 'nozzle_indices': [ia, ib],
                     'real_nozzle_distance_m': real, 'difference_m': (b - a) - real,
                     'matches': ok})
    return {'status': MIXED_SPACING_MATCH if rows and all(r['matches'] for r in rows)
            else MIXED_SPACING_NO_MATCH, 'tolerance_m': tol, 'gaps': rows,
            'basis': MIXED_SPACING_BASIS}


def _layout_words(lay):
    return {k: lay[k] for k in ('form', 'words', 'nozzle_count', 'covered_length_m',
                                'mean_spacing_m', 'smallest_spacing_m', 'largest_spacing_m',
                                'blocks', 'spacing_runs', 'positions_m', 'footprint_widths_m',
                                'flow_factors')}


def layout_block(w, th):
    """``width.thermal_steady.spray_layout``: the header's (and rows') layout as entered, the
    normalisation, the side where entered, the mean healthy weight over each block of the
    header, the flag. Only when a layout is entered (SPEC29 package 9)."""
    h = w['spray_header']
    out = {'status': 'ENTERED', 'header': None, 'rows': [],
           'normalisation': srw.LAYOUT_NORMALISATION,
           'side': h.get('side'), 'side_note': srw.LAYOUT_SIDE_NOTE,
           'flags': [srw.LAYOUT_FLAG] if header_layout_entered(w) else []}
    if h.get('layout') is not None:
        lay = h['layout']
        out['header'] = _layout_words(lay)
        if th.rows is None:     # the mean healthy weight over each block's covered span
            z = [(j + 0.5) * 0.0005 for j in range(int(round(th.length / 0.0005)))]
            wt = th.header.weight_profile(z, None)
            blocks = []
            for first, last, spacing, words in th.header.layout.groups:
                lo = th.positions[first] - spacing / 2
                hi = th.positions[last] + spacing / 2
                vals = [v for x, v in zip(z, wt) if lo + spacing <= x <= hi - spacing]
                blocks.append({'block': words, 'spacing_m': spacing,
                               'interior_start_m': lo + spacing, 'interior_end_m': hi - spacing,
                               'mean_healthy_weight': (math.fsum(vals) / len(vals)
                                                       if vals else None)})
            out['header']['mean_healthy_weight_by_block'] = blocks
            out['header']['mean_healthy_weight_over_covered_length'] = (
                math.fsum(wt) * 0.0005 / lay['covered_length_m'])
            out['header']['mean_weight_basis'] = (
                'the healthy weight integrated over the barrel (0.5 mm cells) over the covered '
                'length: 1 when every footprint lies on the barrel; per block the mean over its '
                'span less one spacing at each end')
    for r, row in enumerate((w.get('spray_rows') or {}).get('rows') or []):
        if row.get('layout') is not None or row.get('side') is not None:
            out['rows'].append({'index': r, 'side': row.get('side'),
                                **({'layout': _layout_words(row['layout'])}
                                   if row.get('layout') is not None else {})})
    return out


def observed_gaps(obs):
    pos = obs['band_positions_across_width_m']
    spacing = None
    if len(pos) >= 2 and len(set(pos)) >= 2:
        spacing = ss.spacing_analysis(pos)
    if obs['band_spacing_m'] is not None:
        return [obs['band_spacing_m']], spacing, 'observation.band_spacing_m'
    if spacing is not None:
        return spacing['gaps_m'], spacing, 'gaps between observed band positions'
    return None, spacing, None


def _positions(case, w, obs, steady, events, ridges, troughs, two_tone, grinding_pitch, th):
    """Observed against predicted positions and pitches. ``steady`` may be None (no roll
    thermal solution, SPEC9 9.1): the blocked / low-level nozzles still come from the header
    inputs (``th``), the steady stripes are then empty."""
    pos = obs['band_positions_across_width_m']
    pitch = w['spray_header']['nozzle_pitch_m']
    smallest, lay_pos = layout_spacing(w)       # SPEC29 package 9 (None without a layout)
    tol, basis = position_tolerance(obs, pitch, smallest)
    th_pos = th.positions
    low = [th_pos[i] for i, lv in enumerate(th.levels) if lv < 1.0]
    predicted = {
        'steady_stripes': [s['peak_position_m'] for s in steady['stripes']] if steady else [],
        'blocked_or_low_level_nozzles': low,
        'event_nozzles': sorted({x for e in events for x in e['nozzle_positions_m']}),
        'event_stripe_peaks': [e['stripe_peak_position_m'] for e in events],
        'incoming_ridges': [r['position_m'] for r in ridges],
        'two_tone': list(two_tone['band_positions_m']) if two_tone else []}
    pitches = {'nozzle_pitch_m': pitch, 'cooling_zone_pitch_m': w['cooling_zone_pitch_m'],
               'grinding_feed_pitch_m': grinding_pitch,
               'trough_wavelength_entry_span_m': troughs['entry_span'].get('wrinkle_wavelength_m'),
               'trough_wavelength_exit_span_m': troughs['exit_span'].get('wrinkle_wavelength_m')}
    gaps, spacing, gap_basis = observed_gaps(obs)
    out = {'observed_positions_m': list(pos), 'tolerance_m': tol, 'tolerance_basis': basis,
           'predicted_positions_m': predicted, 'pitches_m': pitches,
           'spacing_analysis': None if spacing is None else
           {k: spacing[k] for k in ('status', 'positions_m', 'gaps_m', 'mean_gap_m',
                                    'coefficient_of_variation', 'regular')},
           'observed_gaps_m': gaps, 'observed_gaps_basis': gap_basis,
           'position_matches': {}, 'spacing_matches': {},
           'steady_stripes_basis': ('roll thermal steady state' if steady else
                                    'NOT_ASSESSABLE: no roll thermal solution')}
    if pos:
        for name, pred in predicted.items():
            m = ss.match_positions(pred, pos, tol)
            out['position_matches'][name] = {
                'status': m['status'], 'unmatched_positions_m': m['unmatched_positions_m'],
                'matches': m['matches']}
    if gaps:
        for name, p in pitches.items():
            if p is None:
                continue
            if name == 'nozzle_pitch_m' and lay_pos is not None:
                out['spacing_matches'][name] = mixed_spacing_match(pos, lay_pos, tol)
                continue
            out['spacing_matches'][name] = spacing_match(gaps, p)
    if lay_pos is not None:     # SPEC29 package 9 (keys only with a layout)
        out['nozzle_spacing_rule'] = MIXED_SPACING_BASIS
        out['flags'] = [srw.LAYOUT_SPACING_FLAG]
    return out


def mixed_spacing_match(obs_positions, nozzle_positions, tol):
    """The nozzle-pitch spacing check of a header of mixed spacing (SPEC29 package 9): the
    real nozzle distances where band positions are observed, else not comparable."""
    if len(set(obs_positions)) >= 2:
        return real_spacing_match(obs_positions, nozzle_positions, tol)
    return {'status': MIXED_SPACING_NOT_COMPARABLE, 'basis': MIXED_SPACING_BASIS}


MAX_SPACING_MULTIPLE = 8.5     # strip_shape.match_spacing caps the multiple at 8


def spacing_match(gaps, pitch):
    """match_spacing, or NOT_COMPARABLE when every gap exceeds 8.5 pitches (the module caps
    the multiple at 8 and would report misleading deviations of many pitches)."""
    min_ratio = min(gaps) / pitch
    if min_ratio > MAX_SPACING_MULTIPLE:
        return {'status': 'NOT_COMPARABLE_GAP_EXCEEDS_8_PITCHES', 'candidate_pitch_m': pitch,
                'min_gap_in_pitches': min_ratio}
    m = ss.match_spacing(gaps, pitch)
    return {'status': m['status'], 'candidate_pitch_m': pitch, 'multiples': m['multiples'],
            'gaps': m['gaps']}


def steady_stripe_table(steady, lv, sp):
    """States and onsets of each steady stripe; ``lv``: shape_levels of the whole steady
    deviation. The onsets are those of the band at the stripe peak, where its states are
    read (a cold stripe's loose neighbour lanes are not its onset)."""
    table = [dict(position_m=s['peak_position_m'], peak_radius_deviation_m=s[
        'peak_deviation_m'], stripe_width_m=s['width_m'],
        width_at_half_peak_m=s['width_at_half_peak_m'],
        **stripe_states(lv, s['peak_position_m'])) for s in steady['stripes']]
    for s, row in zip(steady['stripes'], table):
        on = onsets(steady['z_m'], _isolate(steady['z_m'], steady['local_deviation_m'], s), sp,
                    position=s['peak_position_m'])
        pk = abs(s['peak_deviation_m'])
        for key, name in (('manifest_onset_peak_height_m', 'mill'),
                          ('released_onset_peak_height_m', 'released'),
                          ('reporting_onset_peak_height_m', 'reporting')):
            row[key] = None if on[name] is None else on[name] * pk
            if f'{name}_domain_limit' in on:
                row[key[:-2] + '_domain_limit_m'] = on[f'{name}_domain_limit'] * pk
        row['released_onset_limited_by_reporting_threshold'] = _limited(
            on['released'], on['reporting'])
    return table


def _gauge_trend(case, w, get_bite, steady, centre, coil, z_grid, op_bite, shape_reason,
                 thermal_shape=None):
    """Same stripe on every schedule pass. ``steady`` may be None (Gaussian reference stripe
    on ``z_grid``). Per pass the shape parameters come from the pass's own bite; the case pass
    uses ``width_model.shape_inputs`` when supplied (SPEC9 9.1) and is rejected with the bite
    error when it has neither. ``op_bite``: the case-pass bite (or None). ``thermal_shape``
    (``band_thermal.thermal_shape_off_case_share``): with the Gaussian reference stripe, the
    thermal stripe found at another heat share; its per-pass onsets are added
    (``thermal_shape_*_onset_height_m``) for the sensitivity per-pass table."""
    th_z = steady['z_m'] if steady else z_grid
    rows_src = case['schedule'] or [dict(case['pass'], label='case pass')]
    if steady and steady['stripes']:
        big = max(steady['stripes'], key=lambda s: abs(s['peak_deviation_m']))
        shape = _isolate(th_z, steady['local_deviation_m'], big)
        basis = (f'largest steady stripe (peak {big["peak_deviation_m"]:.3e} m at '
                 f'{big["peak_position_m"]:.4g} m), isolated; onsets by scaling its own shape')
    else:
        shape = _reference_stripe(th_z, centre)
        basis = (f'{REFERENCE_STRIPE_HEIGHT_M:g} m Gaussian reference stripe (half-peak width '
                 f'{REFERENCE_HALF_PEAK_WIDTH_M:g} m) at the strip centre (no steady stripe)')
    zc, shape_c = coarse_grid(th_z, shape)
    peak_ref = max(shape_c, key=abs)
    if steady and steady['stripes']:
        thermal_shape = None              # the model stripe's own onsets already serve
    shape_t = None if thermal_shape is None else coarse_grid(th_z, thermal_shape['shape'])[1]
    peak_t = None if shape_t is None else abs(max(shape_t, key=abs))
    peak_x = zc[max(range(len(shape_c)), key=lambda i: abs(shape_c[i]))]
    ref = _reference_stripe(zc, peak_x)
    rows = []
    for src in rows_src:
        row = {'label': src['label'], 'entry_thickness_m': src['entry_thickness_m'],
               'exit_thickness_m': src['exit_thickness_m'],
               'exit_tension_pa': src['exit_tension_pa'],
               'friction_coefficient': src['friction_coefficient'],
               'mean_flow_stress_pa': src['mean_flow_stress_pa']}
        try:
            # review finding: the case pass always uses the operating bite (the same object
            # the steady shape section used, supplied or derived); only genuinely different
            # passes derive their own
            if is_case_pass(case, src):
                if op_bite is None and w.get('shape_inputs') is None:
                    raise ValueError(f'shape chain NOT_ASSESSABLE: {shape_reason}')
                bite = op_bite
            else:
                bite = get_bite(src)
            sp, sp_basis = shape_params_or_none(case, bite, w, src)
            lv = shape_levels(zc, shape_c, sp)
            st = stripe_states(lv, peak_x)['with_feedback']
            win = ss.shohet_townsend_window(src['exit_thickness_m'], case['pass']['width_m'])
            on = onsets(zc, shape_c, sp, position=peak_x)    # paired with st at peak_x
            on_ref = onsets(zc, ref, sp)

            def h(scale, height):
                return None if scale is None else scale * height
            row.update(
                shape_inputs_basis=sp_basis,
                bite_source=(None if bite is None else 'reduced_half_space'
                             if HALF_SPACE_FLAG in bite.flags else bite.source),
                bite_model=bite_model_name(bite),
                bite_flags=[] if bite is None else list(bite.flags),
                separating_force_per_width_n_m=(None if bite is None else
                                                bite.separating_force_n
                                                / case['pass']['width_m']),
                strip_stiffness_per_width_pa=sp['strip_stiffness_per_width_pa'],
                tension_feedback_stiffness_per_width_pa=lv[
                    'tension_feedback_stiffness_per_width_pa'],
                kernel_feedback_ratio_to_pointwise=kernel_ratio(sp),
                bite_half_length_m=sp['bite_half_length_m'],
                transfer_factor_with_feedback=lv['peak_transfer_ratio_with_feedback'],
                transfer_factor_compliance_only=lv['compliance_only_peak_transfer_ratio'],
                rigid_i_units=lv['rigid_transfer_bound_i_units'],
                compliance_only_i_units=lv['compliance_only_peak_i_units'],
                feedback_i_units=lv['feedback_peak_i_units'],
                linear_feedback_i_units=lv['linear_feedback_peak_i_units'],
                saturated=bool(lv['levels']['with_feedback']['saturated_bands']),
                state=st['state'],
                state_after_tension_release=st['state_after_tension_release'],
                buckling_utilisation=st['buckling_utilisation'],
                released_buckling_utilisation=st['released_buckling_utilisation'],
                band_buckling_stress_pa=st.get('band_buckling_stress_pa'),
                band_width_m=st.get('band_width_m'),
                effective_buckling_width_m=st.get('effective_buckling_width_m'),
                shohet_townsend_half_width_i_units=(win['upper_bound_i_units']
                                                    - win['lower_bound_i_units']) / 2,
                shohet_townsend_upper_i_units=win['upper_bound_i_units'],
                shohet_townsend_lower_i_units=win['lower_bound_i_units'],
                manifest_onset_stripe_height_m=h(on['mill'], abs(peak_ref)),
                released_onset_stripe_height_m=h(on['released'], abs(peak_ref)),
                reporting_onset_stripe_height_m=h(on['reporting'], abs(peak_ref)),
                released_onset_limited_by_reporting_threshold=_limited(on['released'],
                                                                       on['reporting']),
                manifest_onset_height_reference_m=h(on_ref['mill'], REFERENCE_STRIPE_HEIGHT_M),
                released_onset_height_reference_m=h(on_ref['released'],
                                                    REFERENCE_STRIPE_HEIGHT_M),
                reporting_onset_height_reference_m=h(on_ref['reporting'],
                                                     REFERENCE_STRIPE_HEIGHT_M),
                released_onset_reference_limited_by_reporting_threshold=_limited(
                    on_ref['released'], on_ref['reporting']))
            if shape_t is not None and peak_t > 0:
                on_t = onsets(zc, shape_t, sp, position=thermal_shape['position_m'])
                row.update(thermal_shape_manifest_onset_height_m=h(on_t['mill'], peak_t),
                           thermal_shape_released_onset_height_m=h(on_t['released'], peak_t))
            for o, height, keys_ in (
                    (on, abs(peak_ref), {'mill': 'manifest_onset_stripe_height_m',
                                         'released': 'released_onset_stripe_height_m'}),
                    (on_ref, REFERENCE_STRIPE_HEIGHT_M,
                     {'mill': 'manifest_onset_height_reference_m',
                      'released': 'released_onset_height_reference_m'})):
                for name, k in keys_.items():
                    if f'{name}_domain_limit' in o:      # keys only then (no onset)
                        row[k[:-2] + '_domain_limit_m'] = o[f'{name}_domain_limit'] * height
        except ss.ShapeDomainError as exc:
            row['rejected'] = exc.plain             # a plant reader's reason, no array bound
            row['rejected_outside_model_range'] = True    # the bite ran; the shape did not
        except ValueError as exc:
            row['rejected'] = str(exc)
        h1 = src['exit_thickness_m']
        if 'rejected' in row:
            # bite-free: the flatness dead band needs only gauge and width (review follow-up)
            try:
                win = ss.shohet_townsend_window(h1, case['pass']['width_m'])
                row.update(shohet_townsend_half_width_i_units=(win['upper_bound_i_units']
                                                               - win['lower_bound_i_units']) / 2,
                           shohet_townsend_upper_i_units=win['upper_bound_i_units'],
                           shohet_townsend_lower_i_units=win['lower_bound_i_units'])
            except ValueError as exc:
                row['shohet_townsend_error'] = str(exc)
        row['critical_ridge_height_m'] = None
        if coil is not None:
            try:
                cb = ss.coil_ridge_buildup(0.0, h1, coil['inner_radius_m'],
                                           coil['outer_radius_m'],
                                           case['material']['yield_stress_pa'],
                                           coil['winding_tension_pa'],
                                           case['material']['youngs_modulus_pa'],
                                           coil['compaction_factor']
                                           or ss.DEFAULT_COMPACTION_FACTOR)
                row['critical_ridge_height_m'] = cb['critical_ridge_height_at_outer_radius_m']
            except ValueError as exc:
                row['critical_ridge_error'] = str(exc)
        try:
            row['trough_critical_lateral_stress_pa'] = ss.trough_critical_lateral_stress_pa(
                h1, case['spans']['exit_span_length_m'], src['exit_tension_pa'],
                case['material']['youngs_modulus_pa'], STRIP_POISSON_RATIO)
        except ValueError as exc:
            row['trough_critical_lateral_stress_pa'] = None
            row['trough_error'] = str(exc)
        rows.append(row)
    out = {'reference_stripe_peak_m': peak_ref, 'reference_stripe_position_m': peak_x,
           'reference_stripe_basis': basis,
           'reference_stripe_description': (
               f'smooth Gaussian stripe, half-peak width {REFERENCE_HALF_PEAK_WIDTH_M:g} m (about '
               f'one cooling zone), centred at {peak_x:.4g} m; its height is bisected for the '
               '*_onset_height_reference_m columns'),
           'evaluation_grid_m': zc[1] - zc[0],
           'rows': rows, 'text': _trend_text(rows, peak_ref)}
    out['reference_stripe_kind'] = ('model_steady_stripe' if steady and steady['stripes']
                                    else 'gaussian_reference')
    if shape_t is not None:
        out['thermal_shape_onsets'] = {
            'window_strip_heat_share': thermal_shape['window_share'],
            'position_m': thermal_shape['position_m'],
            'basis': ('no steady stripe above the detection threshold at the case heat share; '
                      'thermal_shape_*_onset_height_m are the onsets of the thermal stripe '
                      'shape (case-share profile, isolated over the stripe extent at strip '
                      f'share {thermal_shape["window_share"]:.3g}, the window the sensitivity '
                      'rows use) with each pass\'s own shape parameters')}
    # Bite-free span thresholds per pass and their trend sentence: only for a foil-regime case
    # or a schedule with a pass without a bite (the passes they matter for), so that sheet
    # results without such passes keep their exact content
    if (case['pass']['exit_thickness_m'] < FOIL_GAUGE_M
            or any('rejected' in r for r in rows)):
        for src, row in zip(rows_src, rows):
            _span_thresholds(case, w, src, row)
        out['bite_free_text'] = _bite_free_text(rows)
    return out


def _span_thresholds(case, w, src, row):
    """Trough onset and roller-wrinkle thresholds of both spans of one pass (bite-free; the
    same ``tension_trough_screen`` call as the case-pass ``troughs`` section, with this pass's
    gauges and tensions)."""
    sp, m, p = case['spans'], case['material'], case['pass']
    for name, h, length, tension in (
            ('entry_span', src['entry_thickness_m'], sp['entry_span_length_m'],
             src['entry_tension_pa']),
            ('exit_span', src['exit_thickness_m'], sp['exit_span_length_m'],
             src['exit_tension_pa'])):
        try:
            r = ss.tension_trough_screen(
                h, length, tension, p['width_m'], roller_radius_m=w['deflector_roll_radius_m'],
                lateral_compressive_stress_pa=None, observed_spacing_m=None,
                youngs_modulus_pa=m['youngs_modulus_pa'], poisson_ratio=STRIP_POISSON_RATIO)
            row[f'trough_critical_lateral_stress_{name}_pa'] = r[
                'trough_critical_lateral_stress_pa']
            row[f'roller_wrinkle_critical_lateral_stress_{name}_pa'] = r[
                'roller_wrinkle_critical_lateral_stress_pa']
        except ValueError as exc:
            row[f'trough_critical_lateral_stress_{name}_pa'] = None
            row[f'roller_wrinkle_critical_lateral_stress_{name}_pa'] = None
            row[f'span_threshold_error_{name}'] = str(exc)


BITE_FREE_SERIES = (
    ('shohet_townsend_half_width_i_units', 'flatness dead band half-width', 1.0, 'I-units', 3),
    ('critical_ridge_height_m', 'critical coil ridge height', 1e6, 'um', 3),
    ('trough_critical_lateral_stress_exit_span_pa', 'trough onset lateral stress, exit span',
     1e-3, 'kPa', 3),
    ('trough_critical_lateral_stress_entry_span_pa', 'trough onset lateral stress, entry span',
     1e-3, 'kPa', 3),
    ('roller_wrinkle_critical_lateral_stress_exit_span_pa', 'roller-wrinkle threshold, exit span',
     1e-6, 'MPa', 3),
    ('roller_wrinkle_critical_lateral_stress_entry_span_pa',
     'roller-wrinkle threshold, entry span', 1e-6, 'MPa', 3))


def _bite_free_text(rows):
    """How each bite-free quantity changes from the thickest to the thinnest pass (by exit
    gauge), passes without a roll bite included."""
    order = sorted(rows, key=lambda r: -r['exit_thickness_m'])
    if len(order) < 2:
        return 'Fewer than two passes: no bite-free trend statement.'
    a, b = order[0], order[-1]
    nobite = [r['label'] for r in order if 'rejected' in r]
    parts = []
    for key, label, scale, unit, d in BITE_FREE_SERIES:
        vals = [r.get(key) for r in order]
        vals = [v for v in vals if isinstance(v, (int, float)) and not isinstance(v, bool)]
        if len(vals) < 2 or vals[0] == 0:
            continue
        mags = [abs(v) for v in vals]
        falls = all(y < x for x, y in zip(mags, mags[1:]))
        rises = all(y > x for x, y in zip(mags, mags[1:]))
        how = ('in magnitude ' if vals[0] < 0 else '') + (
            'falls on every pass' if falls else 'rises on every pass' if rises
            else 'not monotonic')
        parts.append(f'{label} {vals[0] * scale:.{d}g} -> {vals[-1] * scale:.{d}g} {unit} '
                     f'(x{mags[-1] / mags[0]:.2g}, {how})')
    if not parts:
        return 'No bite-free quantity available on two passes.'
    return (f'Bite-free thresholds (no roll bite needed), thickest to thinnest pass, '
            f'{a["label"]} ({a["exit_thickness_m"] * 1e6:.3g} um) to {b["label"]} '
            f'({b["exit_thickness_m"] * 1e6:.3g} um)'
            + (f', including passes without a roll bite ({", ".join(nobite)})' if nobite else '')
            + ': ' + '; '.join(parts) + '.')


def _trend_text(rows, peak):
    """Plain-words gauge trend, generated from the gauge_trend numbers."""
    # thick -> thin by exit gauge (a schedule may list an alternative route after the main one)
    ok = sorted((r for r in rows if 'rejected' not in r), key=lambda r: -r['exit_thickness_m'])
    if len(ok) < 2:
        return ('Fewer than two assessable passes: no gauge trend statement.' if ok or not rows
                else 'No pass assessable.') + _rejected_text(rows)
    a, b = ok[0], ok[-1]

    def um(x, limited=False, row=None, key=None):
        if x is None:
            dl = None if row is None else row.get(key[:-2] + '_domain_limit_m')
            return domain_limit_text(dl) if dl else 'not reached below 50 um'
        return f'{x * 1e6:.3g} um' + (' (reporting-threshold limited)' if limited else '')

    def ratio(x, y):
        return x / y if x and y else None
    ga, gb = a['exit_thickness_m'] * 1e3, b['exit_thickness_m'] * 1e3
    la, lb = a['linear_feedback_i_units'], b['linear_feedback_i_units']
    text = (f'Same {abs(peak) * 1e6:.3g} um roll stripe on every pass, {ga:.3g} mm -> '
            f'{gb:.3g} mm: linear-feedback I-units {la:.3g} -> {lb:.3g} (x{lb / la:.2f}; '
            + (f'rigid bound x{b["rigid_i_units"] / a["rigid_i_units"]:.2f}). '
               if a['rigid_i_units'] and b['rigid_i_units'] else
               'rigid bound not defined on ' + ', '.join(
                   r['label'] for r in (a, b) if not r['rigid_i_units'])
               + ': the rigid thickness change reaches the gauge). '))
    states = [(r['label'], r['state'], r['state_after_tension_release']) for r in ok]
    mill = sum(1 for _, m, _ in states if m == 'MANIFEST_BUCKLE')
    rel = sum(1 for _, _, x in states if x == 'MANIFEST_AFTER_TENSION_RELEASE')
    text += (f'In the mill this stripe buckles on {mill} of {len(ok)} passes (utilisation '
             f'{a["buckling_utilisation"] or 0:.2g} -> {b["buckling_utilisation"] or 0:.2g}); '
             f'after tension release on {rel} of {len(ok)} (utilisation '
             f'{a["released_buckling_utilisation"] or 0:.2g} -> '
             f'{b["released_buckling_utilisation"] or 0:.2g}). ')
    changes = [f'{r["label"]}: {r["state"]} / {r["state_after_tension_release"]}'
               for prev, r in zip(ok, ok[1:])
               if (prev['state'], prev['state_after_tension_release'])
               != (r['state'], r['state_after_tension_release'])]
    if changes:
        text += 'State changes along the schedule at ' + '; '.join(changes) + '. '
    carriers = []
    for label, mk, rk, lk in (
            ('model stripe', 'manifest_onset_stripe_height_m', 'released_onset_stripe_height_m',
             'released_onset_limited_by_reporting_threshold'),
            ('Gaussian reference', 'manifest_onset_height_reference_m',
             'released_onset_height_reference_m',
             'released_onset_reference_limited_by_reporting_threshold')):
        rm, rr = ratio(a[mk], b[mk]), ratio(a[rk], b[rk])
        text += (f'Onset stripe height, {label}: in the mill {um(a[mk], row=a, key=mk)} -> '
                 f'{um(b[mk], row=b, key=mk)}, after release {um(a[rk], a[lk], a, rk)} -> '
                 f'{um(b[rk], b[lk], b, rk)}. ')
        if rm is None and a[mk] and b[mk] is None and not b.get(mk[:-2] + '_domain_limit_m'):
            # SPEC12 stage A: not reached on the thin pass = above the 50 um search ceiling,
            # so the thick/thin ratio is at most a/50 um (a rise beyond the search)
            rm = a[mk] / ONSET_SEARCH_MAX_M
            text += (f'For the {label} the in-mill onset rises beyond the '
                     f'{ONSET_SEARCH_MAX_M * 1e6:.3g} um search ceiling on the thin pass '
                     f'(thick/thin ratio below {rm:.2g}). ')
        if rm is not None and rr is not None:
            carriers.append((label, rm, rr))
    for label, rm, rr in carriers:
        if max(rm, rr) < 1.5 and min(rm, rr) <= 1 / 1.5:
            # SPEC9 finding: at foil gauge the onsets can RISE toward thin gauge (the ratio
            # test above only looked for a fall and called this 'no change')
            text += (f'For the {label} the onsets RISE toward the thin pass (thick/thin ratio '
                     f'{rm:.2g} in the mill, {rr:.2g} after release): in this model the stripe '
                     'is LESS likely to show at thinner gauge, so the model does not reproduce '
                     '"worse at thinner gauge" for it. ')
        elif max(rm, rr) < 1.5:
            text += f'For the {label} neither onset changes much with gauge. '
        else:
            which = 'after-release onset' if rr >= rm else 'in-mill onset'
            text += (f'For the {label} the gauge trend is carried by the {which} (thick/thin '
                     f'ratio {max(rm, rr):.2g} against {min(rm, rr):.2g}). ')
    lim = [r['label'] for r in ok if r['released_onset_limited_by_reporting_threshold']
           or r['released_onset_reference_limited_by_reporting_threshold']]
    if lim:
        text += ('After-release onsets on ' + ', '.join(lim) + ' are limited by the 2 I-unit '
                 'reporting threshold (a band must first be reported), so they are upper '
                 'bounds of the buckling onset. ')
    text += ('Flatness dead band half-width '
             f'{a["shohet_townsend_half_width_i_units"]:.3g} -> '
             f'{b["shohet_townsend_half_width_i_units"]:.3g} I-units.')
    return text + _rejected_text(rows)


def _rejected_text(rows):
    bad = [r for r in rows if 'rejected' in r]
    if not bad:
        return ''
    return (' Not assessable (excluded from the trend): '
            + '; '.join(f'{r["label"]} ({r["rejected"]})' for r in bad) + '.')


# ============================================================================= section
def bite_model_name(bite):
    """'hitchcock', 'experimental_mattress', 'reduced_half_space', 'supplied' or None."""
    if bite is None:
        return None
    if MATTRESS_FLAG in bite.flags:
        return 'experimental_mattress'
    if HALF_SPACE_FLAG in bite.flags:
        return 'reduced_half_space'
    return 'supplied' if bite.source == 'supplied' else 'hitchcock'


MATTRESS_FLAG = 'BITE_FROM_EXPERIMENTAL_MATTRESS_MODEL'
HALF_SPACE_FLAG = 'BITE_FROM_REDUCED_HALF_SPACE_MODEL'


# ================================================ roll surface cycle (SPEC18 package 10, A4, G8)
SURFACE_CYCLE_WEIGHTS = 9            # unit solutions spanning the spray-weight range [D]
SURFACE_CYCLE_TOLERANCE_K = 1e-4     # periodicity of the unit solutions [D]
MEAN_COEFFICIENT_BIAS = 0.05         # flag when a mean_coefficient_ratio differs from 1 by more
CYCLE_FLAG = 'ROLL_SURFACE_CYCLE_COMPUTED'
CYCLE_BIAS_FLAG = 'CIRCUMFERENTIAL_MEAN_COEFFICIENT_BIASED'


def _deep_temperature(field, depth, radius):
    """Steady bulk temperature at radius R - depth for every axial station (linear in r
    between the cell centres of the circumferential-mean field)."""
    r = radius - depth
    rs = field['r_m']
    rows = field['temperature_k']
    if r <= rs[0]:
        return list(rows[0])
    i = max(k for k in range(len(rs)) if rs[k] <= r)
    if i >= len(rs) - 1:
        return list(rows[-1])
    f = (r - rs[i]) / (rs[i + 1] - rs[i])
    return [a + f * (b - a) for a, b in zip(rows[i], rows[i + 1])]


def surface_cycle_layout(w, radius, contact_length):
    """The arcs (time fractions from bite entry) of the layout and the table of the layout used
    (angles from the bite exit in the direction of rotation). ValueError naming the region
    when a region overlaps the bite."""
    lay = w['circumferential_layout']
    theta_b = contact_length / radius
    fb = contact_length / (2 * math.pi * radius)
    regions = [('spray', f'spray arc {i}', r) for i, r in enumerate(lay['spray_arcs'])]
    if lay['backup_contact'] is not None:
        regions.append(('backup', 'backup contact', lay['backup_contact']))
    regions.sort(key=lambda t: t[2]['start_rad'])
    table = [{'region': 'bite', 'start_rad': 2 * math.pi - theta_b, 'arc_rad': theta_b,
              'start_deg': math.degrees(2 * math.pi - theta_b),
              'end_deg': 360.0, 'basis': 'contact length of the case-pass bite'}]
    limit = 2 * math.pi - theta_b
    for kind, name, r in regions:
        if r['start_rad'] + r['arc_rad'] > limit + 1e-12:
            raise ValueError(f'{LAYOUT_WHERE}: {name} ({r["start_rad"]:.4g} to '
                             f'{r["start_rad"] + r["arc_rad"]:.4g} rad) overlaps the bite '
                             f'({limit:.4g} to {2 * math.pi:.4g} rad before the bite exit)')
        table.append({'region': name, 'start_rad': r['start_rad'], 'arc_rad': r['arc_rad'],
                      'start_deg': math.degrees(r['start_rad']),
                      'end_deg': math.degrees(r['start_rad'] + r['arc_rad'])})
    arcs, pos = [('bite', 0.0, fb, None)], fb
    for kind, name, r in regions:
        a = fb + r['start_rad'] / (2 * math.pi)
        b = fb + (r['start_rad'] + r['arc_rad']) / (2 * math.pi)
        if a > pos + 1e-12:
            arcs.append(('air', pos, a, None))
        arcs.append((kind, a, b, r))
        pos = b
    if pos < 1 - 1e-12:
        arcs.append(('air', pos, 1.0, None))
    arcs[-1] = arcs[-1][:2] + (1.0,) + arcs[-1][3:]
    return arcs, table, fb


def _skin_arcs(pattern, h_spray, background, coolant, bite_flux):
    out = []
    for kind, a, b, r in pattern:
        if kind == 'bite':
            out.append({'kind': 'bite', 'start_fraction': a, 'end_fraction': b,
                        'heat_flux_w_m2': bite_flux, 'htc_w_m2k': 0.0,
                        'sink_temperature_k': None})
        elif kind == 'spray':
            out.append({'kind': 'spray', 'start_fraction': a, 'end_fraction': b,
                        'heat_flux_w_m2': 0.0, 'htc_w_m2k': h_spray,
                        'sink_temperature_k': coolant})
        elif kind == 'backup':
            out.append({'kind': 'backup', 'start_fraction': a, 'end_fraction': b,
                        'heat_flux_w_m2': 0.0, 'htc_w_m2k': r['conductance_w_m2k'],
                        'sink_temperature_k': r['backup_surface_temperature_k']})
        else:
            out.append({'kind': 'air', 'start_fraction': a, 'end_fraction': b,
                        'heat_flux_w_m2': 0.0, 'htc_w_m2k': background,
                        'sink_temperature_k': coolant})
    return out


def _cycle_unit_at(grid, units, wt, key):
    """Unit solution at spray weight ``wt``: linear in the weight between the unit solutions of
    ``grid`` (continued with the end interval's slope outside it)."""
    if len(grid) == 1:
        return units[0][key]
    i = max(0, min(len(grid) - 2, max(j for j in range(len(grid)) if grid[j] <= wt)
                   if wt >= grid[0] else 0))
    f = (wt - grid[i]) / (grid[i + 1] - grid[i])
    a, b = units[i][key], units[i + 1][key]
    return None if a is None else [x + f * (y - x) for x, y in zip(a, b)]


def roll_surface_cycle_section(case, w, th, actual, bite, steady, healthy=None):
    """``width.roll_surface_cycle`` (SPEC18 package 10): the per-revolution surface layer on top
    of the steady circumferential-mean field, per axial station (one-way).

    ``healthy`` (SPEC19 package 1, additive key ``healthy_bite_entry_temperature_k``): the
    healthy-header steady solution; its bite entry temperature comes from the same unit
    solutions (unit solutions are added only at healthy weights outside the actual grid, which
    leaves every value inside it unchanged) with the healthy weight, flux and deep field."""
    from . import roll_skin
    lay = w['circumferential_layout']
    if lay is None:
        return not_supplied('width_model.circumferential_layout is null or absent')
    if actual is None:
        return not_assessable('needs the steady thermal solution')
    if bite is None:
        return not_assessable('needs the case-pass bite (contact length and forward slip)')
    if th.rows is not None and any(t is not None and t != w['coolant_temperature_k']
                                   for _, _, t in th.rows):
        # SPEC23 package 9: the surface cycle has one coolant temperature per spray arc
        return not_assessable('spray rows with their own coolant temperature: the surface '
                              'cycle takes one coolant temperature for every spray arc')
    if th.ends is not None and any(h['power_w'] > 0.0 for h in th.ends.heater_list):
        # SPEC23 fix package: the layer takes the steady model's surface flux as the bite flux;
        # a heater's flux is part of it, and the arc a heater acts on is not entered
        return not_assessable('roll surface heaters entered: the surface cycle puts the whole '
                              'surface heat flux of the steady model into the roll gap arc, and '
                              'the arc a heater acts on is not known')
    roll, hdr = th.roll, th.header
    radius = roll.radius_m
    k = roll.conductivity_w_mk
    rho_c = roll.density_kg_m3 * roll.specific_heat_j_kgk
    tc = w['coolant_temperature_k']
    u = case['pass']['exit_speed_m_s']
    v_r = u / (1 + bite.forward_slip_fraction)
    t_rev = 2 * math.pi * radius / v_r
    ld = bite.contact_length_m
    pattern, table, fb = surface_cycle_layout(w, radius, ld)
    phi = sum(r['arc_rad'] for r in lay['spray_arcs'])
    bg, hm = hdr.background_htc_w_m2k, hdr.spray_mean_htc_w_m2k
    z, weights = actual['z_m'], actual['spray_weight']
    qmean = actual['heat_flux_w_m2']
    depth = roll_skin.LAYER_DEPTH_FACTOR * math.sqrt(k / rho_c * t_rev)
    t_deep = _deep_temperature(actual['field'], depth, radius)
    t_bk = lay['backup_contact']['backup_surface_temperature_k'] if lay['backup_contact'] \
        else None
    wl, wh = min(weights), max(weights)
    grid = sorted({wl + (wh - wl) * i / (SURFACE_CYCLE_WEIGHTS - 1)
                   for i in range(SURFACE_CYCLE_WEIGHTS)} | ({0.0} if 0.0 in weights else set()))

    def h_spray(wt):
        return bg + hm * wt * 2 * math.pi / phi
    units = []
    for wt in grid:
        units.append(roll_skin.unit_solutions(
            conductivity_w_mk=k, volumetric_heat_capacity_j_m3k=rho_c, revolution_time_s=t_rev,
            arcs=_skin_arcs(pattern, h_spray(wt), bg, tc, 1.0), coolant_temperature_k=tc,
            tolerance_k=SURFACE_CYCLE_TOLERANCE_K))
    tf = units[0]['time_fraction']
    dts = [b - a for a, b in zip([0.0] + tf[:-1], tf)]
    kinds = []      # (kind, arc) per step
    arcs0 = _skin_arcs(pattern, 0.0, bg, tc, 1.0)
    for f in tf:
        a = next(x for x in arcs0 if x['start_fraction'] < f <= x['end_fraction'] + 1e-12)
        kinds.append(a)

    def unit_at(wt, key):
        return _cycle_unit_at(grid, units, wt, key)
    rows = {'bite_entry_temperature_k': [], 'bite_exit_temperature_k': [],
            'minimum_temperature_k': [], 'mean_surface_temperature_k': [], 'swing_k': [],
            'mean_coefficient_ratio': [], 'mean_model_surface_temperature_k': [],
            'mean_minus_mean_model_k': []}
    histories = []
    bite_last = max(i for i, a in enumerate(kinds) if a['kind'] == 'bite')
    for j, (wt, qm, td) in enumerate(zip(weights, qmean, t_deep)):
        qb = qm * 2 * math.pi * radius / ld
        ua, ub = unit_at(wt, 'per_unit_bite_flux_k_per_w_m2'), unit_at(wt, 'per_unit_deep_excess')
        uc = unit_at(wt, 'per_unit_backup_excess')
        ts = [tc + qb * x + (td - tc) * y for x, y in zip(ua, ub)]
        if uc is not None:
            ts = [t + (t_bk - tc) * c for t, c in zip(ts, uc)]
        mean = sum(t * d for t, d in zip(ts, dts))
        hs = [h_spray(wt) if a['kind'] == 'spray' else a['htc_w_m2k'] for a in kinds]
        sinks = [tc if a['sink_temperature_k'] is None else a['sink_temperature_k']
                 for a in kinds]
        mean_h = sum(h * d for h, d in zip(hs, dts))
        hq = sum(h * (t - s_) * d for h, t, s_, d in zip(hs, ts, sinks, dts))
        ratio = (hq / (mean - tc)) / mean_h if mean != tc and mean_h > 0 else None
        rows['bite_entry_temperature_k'].append(ts[-1])
        rows['bite_exit_temperature_k'].append(ts[bite_last])
        rows['minimum_temperature_k'].append(min(ts))
        rows['mean_surface_temperature_k'].append(mean)
        rows['swing_k'].append(max(ts) - min(ts))
        rows['mean_coefficient_ratio'].append(ratio)
        mm = actual['surface_temperature_k'][j]
        rows['mean_model_surface_temperature_k'].append(mm)
        rows['mean_minus_mean_model_k'].append(mean - mm)
        histories.append(ts)
    if healthy is not None:
        # SPEC19 package 1: the healthy header's bite entry temperature on the same z_m
        hw = healthy['spray_weight']
        extra = sorted({x for x in (min(hw), max(hw)) if x < grid[0] or x > grid[-1]})
        hgrid, hunits = list(grid), list(units)
        for wt in extra:
            u_ = roll_skin.unit_solutions(
                conductivity_w_mk=k, volumetric_heat_capacity_j_m3k=rho_c,
                revolution_time_s=t_rev, arcs=_skin_arcs(pattern, h_spray(wt), bg, tc, 1.0),
                coolant_temperature_k=tc, tolerance_k=SURFACE_CYCLE_TOLERANCE_K)
            j = sum(1 for g_ in hgrid if g_ < wt)
            hgrid.insert(j, wt)
            hunits.insert(j, u_)
        h_deep = _deep_temperature(healthy['field'], depth, radius)
        h_entry = []
        for wt, qm, td in zip(hw, healthy['heat_flux_w_m2'], h_deep):
            qb = qm * 2 * math.pi * radius / ld
            ua = _cycle_unit_at(hgrid, hunits, wt, 'per_unit_bite_flux_k_per_w_m2')
            ub = _cycle_unit_at(hgrid, hunits, wt, 'per_unit_deep_excess')
            uc = _cycle_unit_at(hgrid, hunits, wt, 'per_unit_backup_excess')
            te = tc + qb * ua[-1] + (td - tc) * ub[-1]
            if uc is not None:
                te += (t_bk - tc) * uc[-1]
            h_entry.append(te)
    # the three stations
    stations = [('strip centre', th.centre)]
    stripes = (steady or {}).get('stripes') or []
    if stripes:
        big = max(stripes, key=lambda s_: abs(s_['peak_deviation_m']))
        stations.append(('largest steady stripe', big['peak_position_m']))
    healthy = [x for x, lv in zip(th.positions, th.levels) if lv == 1.0]
    if healthy:
        stations.append(('first station under a healthy nozzle', healthy[0]))
    angle = [math.degrees((f - fb) * 2 * math.pi) % 360.0 for f in tf]
    cycles = []
    for name, x in stations:
        j = min(range(len(z)), key=lambda i: abs(z[i] - x))
        cycles.append({'station': name, 'z_m': z[j], 'angle_from_bite_exit_deg': angle,
                       'time_fraction_from_bite_entry': tf,
                       'surface_temperature_k': histories[j],
                       'bite_entry_temperature_k': rows['bite_entry_temperature_k'][j],
                       'bite_exit_temperature_k': rows['bite_exit_temperature_k'][j],
                       'minimum_temperature_k': rows['minimum_temperature_k'][j],
                       'mean_surface_temperature_k': rows['mean_surface_temperature_k'][j],
                       'mean_model_surface_temperature_k':
                           rows['mean_model_surface_temperature_k'][j]})
    scales = roll_skin.time_scales(
        conductivity_w_mk=k, volumetric_heat_capacity_j_m3k=rho_c, revolution_time_s=t_rev,
        radius_m=radius, mean_htc_w_m2k=bg + hm,
        event_durations_s=[e['duration_s'] for e in w['events']])
    flags = [CYCLE_FLAG]
    ratios = [r for r in rows['mean_coefficient_ratio'] if r is not None]
    worst = max(ratios, key=lambda r: abs(r - 1)) if ratios else None
    bias = None
    if worst is not None and abs(worst - 1) > MEAN_COEFFICIENT_BIAS:
        flags.append(CYCLE_BIAS_FLAG)
    if worst is not None:
        bias = (f'The effective mean cooling coefficient of this layout is {worst:.3f} of the '
                f'circumferential mean at the most affected station: the mean model '
                + ('over' if worst < 1 else 'under') + f'-states the cooling by '
                f'{abs(1 - worst) * 100:.1f} %. Reported only; the bulk model is not corrected.')
    if healthy is not None:          # key only then (SPEC19 package 1)
        rows['healthy_bite_entry_temperature_k'] = h_entry
    return {'status': roll_skin.STATUS, 'not_supplied': False, 'z_m': z, **rows,
            'cycles': cycles, 'layout_used': table, 'layout_provenance': lay['provenance'],
            'revolution_time_s': t_rev, 'roll_surface_speed_m_s': v_r,
            'bite_fraction_of_revolution': fb, 'layer_depth_m': depth,
            'deep_temperature_k': t_deep,
            'unit_solution_weights': grid, 'time_scales': scales, 'bias_sentence': bias,
            'worst_mean_coefficient_ratio': worst,
            'basis': {'model': '[D, re-derived in SPEC18] periodic 1D layer under the surface '
                               '(roll_skin), deep boundary at 6*sqrt(a*t_rev) held at the '
                               'steady circumferential-mean temperature; linear in the bite '
                               'flux, the deep and the backup excess, interpolated linearly '
                               f'in the spray weight between {len(grid)} unit solutions [D]',
                      'spray_coefficient': 'background + spray_mean_htc*weight*2*pi/phi on the '
                                           'spray arcs (the footprint identity of SPEC17 '
                                           'package 3: the angular mean equals the mean model)',
                      'bite_flux': 'circumferential-mean flux of the steady model x 2*pi*R/l_d '
                                   'under the strip, no cooling in the bite',
                      'time_scale_kinds': scales['scale_meaning']},
            'flags': flags, 'limitations': list(roll_skin.LIMITATIONS) + [
                'One-dimensional layer per axial station: no axial conduction inside the layer '
                '(the bulk field carries it). With sprays all round on the template case the '
                'layer mean departs from the mean model by up to about 0.4 K at the nozzle scale '
                'and 0.5 K at the strip edges; averaged over a nozzle pitch, by less than 1 % of '
                'the surface excess in the strip interior [run].']}



# ======================================== closed spray loop (SPEC19 package 4, G5; I5)
MADE_BAND_MIN_S = 20.0   # [D, analyst choice; the literature band life is 20-120 s,
#                          LITERATURE_BAND_LIFE_S]
PREDICTED_EVENTS_MAX = 50
FC_STATUS = 'UNVALIDATED_FLATNESS_LOOP_SIMULATION_ANALYST_CONTROL_LAW'
FC_FLAG_SIMULATED = 'FLATNESS_LOOP_SIMULATED'
FC_FLAG_NOT_SETTLED = 'FLATNESS_LOOP_NOT_SETTLED'
FC_FLAG_TRIMMING = 'FLATNESS_LOOP_TRIMMING_LIMIT_CYCLE'
FC_FLAG_MADE = 'CONTROL_MADE_BAND'
FC_FLAG_LOW_ORDER = 'LOW_ORDER_FLATNESS_LEFT_TO_BENDING_NOT_MODELLED'
FC_FLAG_COARSE = 'FLATNESS_LOOP_ON_COARSE_GRID'
FC_TOP_FLAGS = (FC_FLAG_SIMULATED, FC_FLAG_NOT_SETTLED, FC_FLAG_TRIMMING,
                'CONTROL_INCREASES_RESIDUAL', 'CONTROL_ZONE_AT_LIMIT', FC_FLAG_MADE,
                FC_FLAG_LOW_ORDER, FC_FLAG_COARSE, 'CONTROL_ZONE_WITHOUT_AUTHORITY',
                'BENDING_INFLUENCE_LINEARISED_AT_BASE_STATE',
                'KISS_CHANGES_WITHIN_BENDING_RANGE',
                'BENDING_RESULT_INDICATIVE_ROLL_CONTACT_CHANGED')   # last three: SPEC23 p. 4
FC_FLAG_NO_AUTHORITY = 'CONTROL_ZONE_WITHOUT_AUTHORITY'
FC_LOW_ORDER_SENTENCE = ('This part is left to the bender and the tilt, which this tool does not '
                         'model.')
FC_WHAT_IT_IS = ('What such a loop would do with these settings on this model: the control law '
                 "is the tool's own [D, SPEC19: analyst design], not the plant's controller; "
                 'the roll model takes the heat share and the spray coefficient as inputs. '
                 '"Could the control make or remove a band" is answered as could / could not '
                 'within the model, never as did.')
FC_UNSETTLED_NOTE = ('The loop has not settled: its end state is one moment of a loop that keeps '
                     'switching, not the flatness the mill would have.')
FC_SENSITIVITY_NOTE = (
    'Whether such a loop settles or keeps trimming is sensitive to choices of the control law '
    'nobody has measured: how the shapemeter zones are weighted (here by their coverage of the '
    'strip) and when the first valve change is allowed (here one dwell time after the start). '
    'On the battery-foil demo the planner\'s variant (every covered zone weighted equally, the '
    'first change at once) settles after 1382 s, this one keeps trimming [run, '
    'tests/test_band_flatness_demos.py].')
FC_STATUS_WORDS = {'SETTLED': 'The valves stop moving after {t} s.',
                   'TRIMMING_WITHIN_BAND': 'The valves keep stepping; the zone error stays below '
                                           '{x} I-units.',
                   'NOT_SETTLED': 'The loop does not settle: {n} valve changes in {h} s.'}
FC_LIMITATIONS = (
    "The control law is the tool's own [D, SPEC19: analyst design]; the reports give its "
    'structure only.',
    'One spray header on one work roll.',
    'Linear readings: a buckled band reads less (SPEC19 package 7).',
    'The low-order part (mean, tilt, parabola) is assumed removed by bending and tilt, which '
    'are not modelled.',
    'The weak or blocked nozzle itself is not known to the controller.',
    'No feed-forward, no speed or gauge interaction.',
    'The valve events predicted here do not enter width.thermal_events or any evidence item.')


# SPEC29 package 9: zones of a header of mixed spacing without entered groups [D, SPEC29: analyst
# choice, O12]; grouping by count assumes one spacing
FC_LAYOUT_ZONES = ('one nozzle per zone: the nozzles are not all the same distance apart, so '
                   'zones are not grouped by count (enter control_zone_nozzles for the plant\'s '
                   'zones)')


def _fc_groups(fc, th, w):
    if getattr(th, 'rows', None) is not None:     # SPEC23 package 9: zone-controlled rows only
        return _fc_row_groups(fc, th, w)
    if fc['control_zone_nozzles'] is not None:
        return [list(g) for g in fc['control_zone_nozzles']], 'entered'
    if getattr(th, 'layout_entered', False):     # SPEC29 package 9 (O12)
        return [[i] for i in range(th.count)], FC_LAYOUT_ZONES
    pitch = w.get('cooling_zone_pitch_m')
    per = max(1, int(round(pitch / th.header.nozzle_pitch_m))) if pitch else 1
    groups = [list(range(k, min(k + per, th.count))) for k in range(0, th.count, per)]
    return groups, (f'groups of {per} adjacent nozzles from nozzle 0 '
                    + ('(round(cooling_zone_pitch_m/nozzle_pitch_m))' if pitch else
                       '(one nozzle per zone: no cooling_zone_pitch_m)'))


def _fc_row_groups(fc, th, w):
    """Control zones on a header of rows (flat indices, zone-controlled rows only). Entered:
    the ``(row, index)`` lists. Default: zone ``k`` takes nozzles ``k*m_r`` to ``k*m_r + m_r -
    1`` of every zone-controlled row ``r``, ``m_r = round(cooling_zone_pitch_m / row pitch)``
    (1 without it), so rows of the same layout switch together; another layout is entered."""
    lay = th.rows_layout
    if fc['control_zone_nozzles'] is not None:
        return _fc_flat_groups(fc['control_zone_nozzles'], lay), 'entered'
    zc = [r for r, row in enumerate(th.spray_rows['rows']) if row['zone_controlled']]
    if getattr(th, 'layout_entered', False):     # SPEC29 package 9 (O12)
        return ([[i] for r in zc for i in range(lay['offsets'][r],
                                                  lay['offsets'][r] + lay['counts'][r])],
                FC_LAYOUT_ZONES + '; the zone-controlled rows only')
    pitch = w.get('cooling_zone_pitch_m')
    per = {r: (max(1, int(round(pitch / lay['headers'][r].nozzle_pitch_m))) if pitch else 1)
           for r in zc}
    nz = max((-(-lay['counts'][r] // per[r]) for r in zc), default=0)
    groups = []
    for k in range(nz):
        g = []
        for r in zc:
            o, n = lay['offsets'][r], lay['counts'][r]
            g += [o + i for i in range(k * per[r], min((k + 1) * per[r], n))]
        if g:
            groups.append(sorted(g))
    return groups, ('zone k takes nozzles k*m to k*m + m - 1 of every zone-controlled row '
                    '(rows ' + ', '.join(str(r) for r in zc) + '), m = round(cooling_zone_pitch_m'
                    ' / row pitch) or 1; the rows that are not zone-controlled are not actuators')


def _linear_i_units(zs, dev, sp):
    """Linear exit-tension-feedback I-units of a radius deviation on the strip samples, no
    saturation, mean removed (eps = -xi*dh/h)."""
    h = sp['exit_thickness_m']
    tr = ss.transfer_radius_profile(
        zs, dev, bite_half_length_m=sp['bite_half_length_m'],
        strip_stiffness_per_width_pa=sp['strip_stiffness_per_width_pa'],
        roll_radius_m=sp['roll_radius_m'], n_rolls=sp['n_rolls'],
        roll_youngs_modulus_pa=sp['roll_youngs_modulus_pa'],
        roll_poisson_ratio=sp['roll_poisson_ratio'],
        exit_tension_force_sensitivity_per_width_m=sp[
            'exit_tension_force_sensitivity_per_width_m'],
        exit_thickness_m=h, strip_youngs_modulus_pa=sp['strip_youngs_modulus_pa'], xi=sp['xi'])
    eps = [-sp['xi'] * v / h for v in tr['local_thickness_change_m']]
    m = math.fsum(eps) / len(eps)
    return [(e - m) / ss.I_UNIT for e in eps]


class _ReadingOperator:
    """Zone readings of a radius deviation [D, SPEC19]: the linear transfer is symmetric, so
    the zone means are ``M*dev`` with row ``j`` = the transfer of zone ``j``'s weight row
    (scaled by 1e-6 into the transfer's range and back); then the roll-mean removal and
    neighbour spreading of ``band_sensors.readings``."""

    def __init__(self, zs, sp, a0, a1, edges, spreading):
        from . import band_sensors as bsn
        self.bsn, self.edges, self.spreading = bsn, edges, spreading
        self.zs, self.sp, self._a = zs, sp, (a0, a1)
        rows = bsn.zone_weight_rows(zs, a0, a1, edges)
        self.cov = [c for _, c in rows]
        self.m = [None if r is None else [v * 1e6 for v in _linear_i_units(
            zs, [x * 1e-6 for x in r], sp)] for r, _ in rows]

    def means(self, dev):
        return [None if r is None else math.fsum(a * b for a, b in zip(r, dev))
                for r in self.m]

    def readings(self, dev, extra_means=None):
        ms = self.means(dev)
        if extra_means is not None:
            ms = [None if m is None else m + e for m, e in zip(ms, extra_means)]
        return self.bsn.readings(list(zip(ms, self.cov)), self.edges, self.spreading)[0]

    def direct(self, dev):
        """The direct route (transfer, then zone means): for the operator test."""
        iu = _linear_i_units(self.zs, dev, self.sp)
        a0, a1 = self._a
        means = self.bsn.zone_means(self.zs, iu, a0, a1, self.edges)
        return self.bsn.readings(means, self.edges, self.spreading)[0]


def _nozzle_words(th, flat):
    """Nozzle numbers (1-based) for a sentence; with spray rows as 'row r: i, j'."""
    if th.rows is None:
        return ', '.join(str(i + 1) for i in flat)
    by = {}
    for i in flat:
        r, j = th.rows_layout['row_of'][i]
        by.setdefault(r, []).append(str(j + 1))
    return '; '.join(f'row {r}: {", ".join(v)}' for r, v in sorted(by.items()))


def _predicted_events(timeline, groups, initial, dt, horizon):
    """Per control zone every maximal interval with a valve level other than ``initial``."""
    out = []
    for k, g in enumerate(groups):
        cur = None
        for t, levels in timeline:
            lv = levels[k]
            if lv != initial and cur is None:
                cur = {'start_s': t, 'nozzle_indices': list(g), 'acc': 0.0, 'changes': 1,
                       'last': lv}
            elif cur is not None and lv != cur['last'] and lv != initial:
                cur['changes'] += 1
            if cur is not None:
                if lv == initial:
                    cur['end'] = t
                    out.append(cur)
                    cur = None
                else:
                    cur['acc'] += lv * dt
                    cur['last'] = lv
        if cur is not None:
            cur['end'] = None
            out.append(cur)
    rows = []
    for e in sorted(out, key=lambda x: (x['start_s'], x['nozzle_indices'][0])):
        end = e['end'] if e['end'] is not None else horizon
        dur = end - e['start_s']
        rows.append({'start_s': e['start_s'],
                     'duration_s': None if e['end'] is None else dur,
                     'nozzle_indices': e['nozzle_indices'],
                     'level': e['acc'] / dur if dur > 0 else e['last'],
                     'changes': e['changes'],
                     'open_at_horizon': e['end'] is None})
    return rows


SHAPE_FLAG_OUTSIDE_RANGE = 'STRIP_SHAPE_OUTSIDE_MODEL_RANGE'
def _oil_mode(w, th=None):
    """The oil-supply bound a transient uses: with spray rows the bound the header (or the
    entry) chose; else ``event_oil_supply`` (default ``held``)."""
    ch = getattr(th, 'oil_choice', None)
    if ch is not None and ch.get('chosen_by') is not None:
        return ch['event_oil_supply']
    return (w.get('local_coupling') or {}).get('event_oil_supply') or 'held'


def oil_supply_note(w, local, th=None):
    """Which oil-supply bound a transient with local terms used (``event_oil_supply``), and
    the other bound's note; None without local terms. SPEC23 package 9: with spray rows the
    block also says who chose the bound (``chosen_by``: the entry, the header, or nobody)."""
    if local is None:
        return None
    out = _oil_supply_note(w, local, th)
    ch = getattr(th, 'oil_choice', None)
    if ch is not None:
        out['chosen_by'] = ch['chosen_by']
        out['choice_basis'] = ch['basis']
        if out['event_oil_supply'] == 'follows_valves':
            out['basis'] = ('oil supply following the valves at once (steady supply model of '
                            'every row at its levels: a row that stays on goes on supplying; no '
                            'carry-over)')
        if ch['chosen_by'] == 'header':
            out['basis'] = ('oil supply following the valves, the bound chosen by the header: '
                            + srw.ROWS_BASIS)
            out['note'] = ('the rows that stay on keep supplying, the switched rows stop; the '
                           'carry-over bound (the supply held as before the switch) was not '
                           'run; run with event_oil_supply held to see it')
    return out


def _oil_supply_note(w, local, th=None):
    mode = _oil_mode(w, th)
    has_flow = (local.get('params') or {}).get('supply') is not None
    out = {'event_oil_supply': mode,
           'basis': ('oil supply held as before the valve change' if mode == 'held' else
                     'oil supply following the valves at once (steady supply model, no '
                     'carry-over, single-row header)'),
           'local_terms_basis': (
               'every local term is a change from the starting steady state (its own local '
               'state, at no surface change and the starting supply, subtracted term by term)'
               + ('' if mode == 'held' else
                  '; the difference between the switched and the starting supply appears as a '
                  'step at the first sample')),
           'other_bound_run': False}
    if has_flow and mode == 'held':
        out['note'] = ('with the supply following the valves a closed zone would also starve '
                       'the film; run with event_oil_supply follows_valves to see that bound')
    elif has_flow:
        out['note'] = ('the lower bound (supply held) was not run; run with event_oil_supply '
                       'held to see it')
    else:
        out['note'] = 'no oil flow entered: the two bounds are the same'
    return out



TARGET_LEFT_TOL_I_UNITS = 0.01      # [D, issue 95: analyst choice] below it: nothing for the sprays


def loose_edge_words(n):
    """The words of a loose-edge target, the same in every result (issue 95)."""
    return f'loose edges, {n:.4g} I-units at the edge'


# on the cause "Profile and flatness mismatch", and beside the modelled flatness-roll readings
LOOSE_TARGET_CAUSE = ('Your flatness target is loose on purpose ({words}): smooth loose edges up to '
                      'that are meant, not this fault. The score does not read the target.')
LOOSE_TARGET_READINGS = ('Your flatness target ({words}) is not in these readings: they show the '
                         'bands only, not the whole shape of the strip.')


def loose_edge_target_of(case):
    """The entered loose-edge target of a case, I-units at the edge against the middle, or None
    (issue 95)."""
    w = (case or {}).get('width_model')
    fc = w.get('flatness_control') if isinstance(w, dict) else None
    return fc.get(FC_TARGET_EDGE) if isinstance(fc, dict) else None


def _fc_target(fc, centres, weights, sp, bender=False):
    """(one target per zone or None, the ``target`` block of the result or None). Issue 95."""
    from . import flatness_control as flc
    n = fc.get(FC_TARGET_EDGE)
    if n is None:
        if fc['target_i_units'] is None:
            return None, None
        tg, words = fc['target_i_units'], 'one value per zone'
        kind, basis = 'per_zone', 'entered per shapemeter zone'
    else:
        tg = flc.loose_edge_target(centres, weights, sp['strip_centre_m'], sp['strip_width_m'], n)
        words, kind = loose_edge_words(n), 'loose_edges'
        basis = ('a parabola from the middle of the strip to its edges, read at the zone '
                 'middles, mean removed [D, issue 95: analyst choice; smooth bow as in SS-S31 '
                 'Fig. 14]; a real target curve is the plant\'s own value per zone')
    order = fc['low_order_removed']
    left = flc.remove_low_order(tg, flc.low_order_basis(centres, weights, order), weights)[0]
    big = max((abs(v) for v, wt in zip(left, weights) if wt > 0), default=0.0)
    if bender:
        split = ('The bender aims at this target, starting from a flat strip; what it cannot '
                 'shape is left to the tilt and the sprays.')
    elif big <= TARGET_LEFT_TOL_I_UNITS:
        split = ('The shape of this target is smooth, so it is left to the bender and the tilt: '
                 'the sprays do the same as for a flat target.')
    else:
        split = f'Up to {big:.3g} I-units of this target are left to the sprays.'
    return tg, {'kind': kind, 'words': words, 'edge_i_units': n, 'i_units': list(tg),
                'left_to_sprays_i_units': big, 'split_sentence': split, 'basis': basis,
                'sign': 'positive: longer, loose'}


FC_MIN_ZONES = 2      # a zone reading is relative to the strip mean: one zone reads zero


def flatness_control_section(case, w, th, sp, healthy, actual, local=None, roll_stack=None,
                             bending_resolve=None):
    """``width.flatness_control`` (SPEC19 package 4): a closed spray loop with the tool's own
    control law (``flatness_control``) on ``roll_thermal.ControlledRun``, read through the
    shapemeter operator of ``band_sensors``. Reported beside the width section; never evidence.
    ``local``: ``{'params', 'sens', 'idx'}`` of the local sources (with
    ``include_local_sources``). ``roll_stack``: ``width.roll_stack``, used only with
    ``bending_from_roll_stack`` (SPEC23 package 4: the bender as a computed actuator);
    ``bending_resolve(delta_n_per_chock)``: the stack re-solved at a bending change
    (``band_roll_stack.resolve_bending``), for the tangent check at the end bending."""
    from . import band_sensors as bsn
    from . import flatness_control as flc
    fc = w.get('flatness_control')
    if fc is None:
        return not_supplied('width_model.flatness_control is null or absent')
    sm = (case.get('measurement') or {}).get('shapemeter')
    if sm is None:
        return not_assessable('needs measurement.shapemeter')
    if actual is None or healthy is None:
        return not_assessable('needs the steady roll thermal solution')
    if sp is None:
        return not_assessable('needs the shape parameters of the case pass')
    if fc['include_local_sources'] and local is None:
        return not_assessable('include_local_sources needs width.local_state and the force '
                              'sensitivities of the case-pass bite')
    groups, gbasis = _fc_groups(fc, th, w)
    if not groups:
        return not_assessable('no spray row is zone-controlled (width_model.spray_rows): the '
                              'loop has no zone valve to act on')
    init = fc['initial_level']

    def nozzle_levels(u):
        lv = list(th.levels)
        for k, g in enumerate(groups):
            for i in g:
                lv[i] = th.levels[i] * u[k]
        return lv

    def healthy_levels(u):
        lv = [1.0] * th.count
        for k, g in enumerate(groups):
            for i in g:
                lv[i] = u[k]
        return lv
    nk = len(groups)
    u0 = [init] * nk
    start = actual if nozzle_levels(u0) == list(th.levels) else th.steady(nozzle_levels(u0))
    ref = (healthy if healthy_levels(u0) == [1.0] * th.count
           else th.steady(healthy_levels(u0)))
    z = start['z_m']
    idx = (list(local['idx']) if fc['include_local_sources'] and local is not None
           else _inside(z, sp['strip_centre_m'], sp['strip_width_m']))
    zs = [z[i] for i in idx]
    a0 = sp['strip_centre_m'] - sp['strip_width_m'] / 2
    a1 = sp['strip_centre_m'] + sp['strip_width_m'] / 2
    centre = sm['centre_m'] if sm['centre_m'] is not None else th.centre
    edges = bsn.zone_edges(centre, sm['zone_width_m'], sm['zone_count'],
                           sm['edge_zone_width_m'], sm['edge_zone_count_per_side'])
    op = _ReadingOperator(zs, sp, a0, a1, edges, sm['neighbour_spreading_fraction'])
    ref_g = [ref['radius_growth_m'][i] for i in idx]
    ref_s = ref['surface_temperature_k']
    # local_changes takes differences from the HEALTHY header (band_local contract); the
    # mechanical reading's reference (ref, the header at the initial level) is the healthy one
    # whenever that level is the top level
    healthy_s = healthy['surface_temperature_k']
    hot = fc['include_local_sources']
    compensated = bool(sm.get('temperature_compensated'))
    force_rows = None
    if hot:
        from . import band_local
        force_rows = [None if r is None else [v * 1e3 for v in band_local._force_i_units(
            zs, [x * 1e-3 for x in r], sp, True)] for r, _ in bsn.zone_weight_rows(
            zs, a0, a1, edges)]
        lsens, lparams = local['sens'], local['params']
        supply_of = local.get('supply_of')
    now = {'levels': None}               # the nozzle levels of the state being read

    def extra_means(surface):
        if not hot:
            return None
        from . import band_local
        dtr = [surface[i] - healthy_s[i] for i in idx]
        # the oil supply held as at the start, or following the valves (event_oil_supply)
        p_now = band_local.supply_params(lparams, supply_of, now['levels'], _oil_mode(w, th))
        ch = band_local.local_changes(zs, dtr, p_now)
        dp = [lsens['dforce_per_width_dfriction_n_m'] * d for d in ch['friction_change']]
        if ch.get('flow_stress_change_fraction') is not None:
            dp = [a + lsens['dforce_per_width_dflow_stress_m'] * lsens['flow_stress_pa'] * b
                  for a, b in zip(dp, ch['flow_stress_change_fraction'])]
        out = [None if r is None else math.fsum(a * b for a, b in zip(r, dp))
               for r in force_rows]
        if not compensated and ch.get('strip_exit_temperature_k') is not None:
            it = ss.thermal_flatness_term(zs, ch['strip_exit_temperature_k'])['i_units']
            tm = bsn.zone_means(zs, it, a0, a1, edges)
            out = [None if o is None else o + (m or 0.0) for o, (m, _) in zip(out, tm)]
        return out

    def readings_of(state):
        dev = [state['radius_growth_m'][i] - g for i, g in zip(idx, ref_g)]
        return op.readings(dev, extra_means(state['surface_temperature_k']))

    def readings_at(u):
        now['levels'] = nozzle_levels(u)
        st = th.steady(now['levels'])
        return readings_of(st)

    def advance(lv, d, dt):
        now['levels'] = nozzle_levels(lv)
        return run.advance(now['levels'], d, dt)
    weights = [c if r is not None else 0.0 for r, c in zip(op.m, op.cov)]
    # a zone reads its mean minus the strip mean, and the low-order part (order p) is removed
    # before the gain acts: with fewer than max(2, p + 2) zones over the strip nothing is left
    # to control (one zone: the influence is zero and no gain exists)
    covered = sum(1 for x in weights if x > 0)
    need = max(FC_MIN_ZONES, fc['low_order_removed'] + 2)
    if covered < need:
        return not_assessable(
            f'the control needs at least {need} shapemeter zones over the strip (here '
            f'{covered}): a zone reads its mean minus the strip mean'
            + (f' and the low-order part up to order {fc["low_order_removed"]} is removed'
               if fc['low_order_removed'] >= 0 else '')
            + ', so with fewer zones nothing is left to control')
    for a in fc['supplied_actuators'] or []:
        if not any(wt > 0 and v != 0 for wt, v in zip(weights,
                                                      a['influence_i_units_per_unit'])):
            return not_assessable(f'the supplied actuator "{a["name"]}" has no effect on any '
                                  'zone over the strip, so no gain can be formed')
    actuators = fc['supplied_actuators']
    bend_act = bend_block = None
    if fc.get('bending_from_roll_stack'):                     # SPEC23 package 4

        def to_readings(means):
            if len(means) != len(op.cov):
                return None
            return bsn.readings(list(zip(means, op.cov)), edges,
                                sm['neighbour_spreading_fraction'])[0]
        bend_act, bend_block = band_roll_stack.loop_bending(
            roll_stack, case['mill_limits']['bending_force_range_n_per_chock'], to_readings,
            weights)
        if bend_act is not None:
            actuators = list(actuators or []) + [bend_act]
    centres = [(lo + hi) / 2 for lo, hi in zip(edges, edges[1:])]
    targets, target_block = _fc_target(fc, centres, weights, sp,
                                       bend_act is not None)
    infl = flc.influence_matrix(readings_at, u0, groups)
    diag = []
    for k, g in enumerate(groups):
        xk = sum(th.positions[i] for i in g) / len(g)
        j = min(range(len(centres)), key=lambda q: abs(centres[q] - xk))
        diag.append({'control_zone': k, 'shapemeter_zone': j, 'i_units_per_unit_level':
                     infl[j][k]})
    def why_dead(g):
        return ('blocked' if all(th.levels[i] == 0 for i in g) else
                'no effect on the measured zones')

    def dead_note(g):
        """SPEC23 package 9: a zone whose zone-controlled nozzles are blocked has no authority
        even where a row that is not zone-controlled still sprays (that row is no actuator)."""
        if th.rows is None or why_dead(g) != 'blocked':
            return {}
        lay = th.rows_layout
        xs = [th.positions[i] for i in g]
        # SPEC29 package 9: the reach is the row's own spacing at each nozzle (its pitch for an
        # equal row, unchanged)
        sp = th.nozzle_spacings()
        other = [r for r, row in enumerate(th.spray_rows['rows']) if not row['zone_controlled']
                 and any(th.levels[j] > 0 and min(xs) - sp[j]
                         <= th.positions[j] <= max(xs) + sp[j]
                         for j in range(lay['offsets'][r], lay['offsets'][r] + lay['counts'][r]))]
        if not other:
            return {}
        return {'rows_still_spraying': other,
                'note': 'its zone-controlled nozzles are blocked; row(s) '
                        + ', '.join(str(r) for r in other) + ' still spray there but are not '
                        'switched by the zone valves, so the zone has no authority'}
    try:
        ctrl = flc.ZoneController(
            infl, weights, groups, fc['valve_levels'], init, fc['minimum_on_time_s'],
            fc['minimum_off_time_s'], fc['dead_band_i_units'], integral_gain=fc['integral_gain'],
            low_order=fc['low_order_removed'], targets=targets,
            supplied_actuators=actuators, zone_centres_m=centres)
    except flc.NoAuthorityError:
        blocked = all(why_dead(g) == 'blocked' for g in groups)
        if blocked and any(dead_note(g) for g in groups):
            return not_assessable('the selected spray zones have no effect: their '
                                  'zone-controlled nozzles are blocked (rows that are not '
                                  'zone-controlled still spray there but are not actuators)')
        return not_assessable(
            'the selected spray zones have no effect: their nozzles are blocked' if blocked
            else 'the selected spray zones have no effect on the measured zones (their nozzles '
                 'are blocked or reach no zone over the strip)')
    except flc.DependentZonesError as exc:
        return not_assessable(
            'the control zones are not independent over the measured zones: zones '
            + ', '.join(str(k + 1) for k in exc.zones) + ' (nozzles '
            + '; '.join(', '.join(str(i + 1) for i in groups[k]) for k in exc.zones)
            + ') act alike, so no gain separates them')
    dead = [k for k, a in enumerate(ctrl.authority) if not a]
    no_authority = [{'control_zone': k, 'nozzle_indices': groups[k], 'reason': why_dead(groups[k]),
                     'held_at_level': init, **dead_note(groups[k])} for k in dead]
    ts = min(th.numerics['time_step_s'], fc['control_interval_s'])
    ci = max(1, int(round(fc['control_interval_s'] / ts))) * ts
    u_exit = case['pass']['exit_speed_m_s']
    delay = (0 if fc['shapemeter_distance_m'] is None
             else int(round(fc['shapemeter_distance_m'] / (u_exit * ci))))
    run = rt.ControlledRun(th.roll, th.header, th.segment(nozzle_levels(u0)), initial=start,
                           **th.kw)
    timeline, zhist, bhist = [], [], []

    def on_step(t, shown, res, levels):
        timeline.append((t, list(levels)))
        zhist.append((t, shown, res))
        if bend_act is not None:
            a = [x for x in ctrl.last['actuators'] if x['name'] == 'bending'][0]
            # the bending change is minus the controller's setting (band_roll_stack.loop_bending)
            bhist.append((-a['setting'], -a['unclipped']))
    now['levels'] = nozzle_levels(u0)
    out = flc.run_loop(advance, readings_of,
                       ctrl, horizon_s=fc['horizon_s'], control_interval_s=ci, time_step_s=ts,
                       delay_intervals=delay,
                       display_time_constant_s=fc['display_time_constant_s'], on_step=on_step)
    horizon = out['horizon_s']
    thr = ss.DEFAULT_REPORTING_THRESHOLD_I_UNITS
    win_start = horizon - out['settle_window_s']
    nz = len(edges) - 1
    r0 = out['initial']['residual_i_units']
    outcomes = []
    for j in range(nz):
        if r0[j] is None:
            outcomes.append({'zone': j, 'outcome': None, 'reason': 'no strip under the zone'})
            continue
        series = [(t, res[j]) for t, _, res in zhist]
        above_t = sum(ci for _, v in series if abs(v) >= thr)
        last_ok = all(abs(v) < thr for t, v in series if t > win_start + 1e-9)
        if abs(r0[j]) >= thr:
            word = 'REMOVED' if last_ok else 'REMAINS'
        else:
            word = 'MADE' if above_t > MADE_BAND_MIN_S else 'NONE'
        outcomes.append({'zone': j, 'residual_start_i_units': r0[j],
                         'residual_largest_i_units': max((v for _, v in series), key=abs),
                         'residual_end_i_units': series[-1][1],
                         'time_above_reporting_threshold_s': above_t,
                         'outcome': word})
    made = [o for o in outcomes if o['outcome'] == 'MADE']
    # zone histories: at most four zones (largest initial residual, largest final residual,
    # largest excursion, the zone over the largest steady stripe), thinned
    cand = [j for j in range(nz) if r0[j] is not None]
    pick = []

    def add(j):
        if j is not None and j not in pick:
            pick.append(j)
    add(max(cand, key=lambda j: abs(r0[j])) if cand else None)
    add(max(cand, key=lambda j: abs(out['final']['residual_i_units'][j] or 0.0))
        if cand else None)
    add(max(cand, key=lambda j: max(abs(r[j]) for _, _, r in zhist)) if cand else None)
    sdev = [actual['radius_growth_m'][i] - healthy['radius_growth_m'][i] for i in idx]
    kbig = max(range(len(idx)), key=lambda i: abs(sdev[i]))
    if abs(sdev[kbig]) > 0:                  # the zone over the largest steady stripe
        add(bsn.zone_of(edges, zs[kbig]))
    stride = max(1, int(math.ceil(len(zhist) / HISTORY_MAX_POINTS)))
    keep = list(range(0, len(zhist), stride))
    if keep[-1] != len(zhist) - 1:
        keep = (keep if len(keep) < HISTORY_MAX_POINTS else keep[:-1]) + [len(zhist) - 1]
    zone_hist = [{'zone': j, 'time_s': [zhist[i][0] for i in keep],
                  'reading_i_units': [zhist[i][1][j] for i in keep],
                  'residual_i_units': [zhist[i][2][j] for i in keep]} for j in pick[:4]]
    ev = _predicted_events(timeline, groups, init, ci, horizon)
    if th.rows is not None:                 # SPEC23 package 9: (row, index) to copy per row
        for e in ev:
            e['row_references'] = [list(th.rows_layout['row_of'][i]) for i in e['nozzle_indices']]
    # valve map (thinned): control zones against time
    vmap = {'time_s': [timeline[i][0] for i in keep],
            'levels': [timeline[i][1] for i in keep]}
    # limit cycle (estimate) of an unsettled loop: changes per zone in the last window
    per_zone = [0] * nk
    win_changes = {}
    prev = u0
    for t, lv in timeline:
        for k in range(nk):
            if lv[k] != prev[k]:
                per_zone[k] += 1
                if t > win_start + 1e-9:
                    win_changes[k] = win_changes.get(k, 0) + 1
        prev = lv
    cycle = None
    if out['status'] != 'SETTLED' and win_changes:
        busiest = max(win_changes.values())
        cycle = {'zones_switching_in_last_window': sorted(win_changes),
                 'period_estimate_s': 2 * out['settle_window_s'] / busiest,
                 'amplitude_i_units': (out['last_window']['max_abs_residual_i_units_highest']
                                       - out['last_window']['max_abs_residual_i_units_lowest'])
                 / 2,
                 'basis': 'period: twice the last window over the most changes of one control '
                          'zone in it (an up and a down step per cycle); amplitude: half the '
                          'range of the largest zone residual in the last window [D]'}
    lo_e = out['initial']['low_order_coefficients']
    fin_e = out['final']['low_order_coefficients']
    err_end = ctrl.error_terms(out['final']['readings_i_units'])
    low_part = [None if (e is None or r is None) else e - r
                for e, r in zip(err_end[0], err_end[1])]
    covd = [j for j in range(nz) if low_part[j] is not None]
    edge_centre = None
    if len(covd) >= 3:
        cj = min(covd, key=lambda j: abs(centres[j] - th.centre))
        edge_centre = (low_part[covd[0]] + low_part[covd[-1]]) / 2 - low_part[cj]
    flags = [FC_FLAG_SIMULATED, FC_FLAG_LOW_ORDER] + list(out['flags'])
    if out['status'] == 'NOT_SETTLED':
        flags.append(FC_FLAG_NOT_SETTLED)
    elif out['status'] == 'TRIMMING_WITHIN_BAND':
        flags.append(FC_FLAG_TRIMMING)
    if made:
        flags.append(FC_FLAG_MADE)
    if th.numerics['axial_cell_m'] > sm['zone_width_m'] / 4:
        flags.append(FC_FLAG_COARSE)
    if no_authority:
        flags.append(FC_FLAG_NO_AUTHORITY)
    if out['status'] == 'SETTLED':
        sentence = FC_STATUS_WORDS['SETTLED'].format(t=f'{out["last_valve_change_s"] or 0:.4g}')
    elif out['status'] == 'TRIMMING_WITHIN_BAND':
        sentence = FC_STATUS_WORDS['TRIMMING_WITHIN_BAND'].format(
            x=f'{out["last_window"]["max_abs_residual_i_units_highest"]:.3g}')
    else:
        sentence = FC_STATUS_WORDS['NOT_SETTLED'].format(n=out['valve_changes'],
                                                         h=f'{horizon:.4g}')
    out.update({
        'status_sentence': sentence, 'what_it_is': FC_WHAT_IT_IS,
        'end_state_note': None if out['status'] == 'SETTLED' else FC_UNSETTLED_NOTE,
        'provenance': fc['provenance'],
        **({'target': target_block} if target_block else {}),       # issue 95
        'reading_basis': (
            'as measured hot: linear exit-tension-feedback transfer of the radius difference '
            'from the healthy reference plus the film and flow-stress terms'
            + ('' if compensated else ' and the strip temperature term')
            + ' (width_model.flatness_control.include_local_sources)' if hot else
            'mechanical: linear exit-tension-feedback transfer of the radius difference from '
            'the healthy reference, mean removed, no band-wise saturation; zone means, roll-mean '
            'removal and neighbour spreading of the shapemeter operator (band_sensors)'),
        'set_up': {
            'zones': [{'index': j, 'start_m': lo, 'end_m': hi, 'coverage_fraction': c}
                      for j, (lo, hi, c) in enumerate(zip(edges, edges[1:], op.cov))],
            'control_zones': [{'index': k, 'nozzle_indices': g,
                               'nozzle_positions_m': [th.positions[i] for i in g]}
                              for k, g in enumerate(groups)],
            'control_zone_basis': gbasis,
            'influence_diagonal': diag,
            'influence_matrix_condition_note': (
                'one-sided difference of steady readings per unit level (step 0.2) at the '
                'initial levels; the gain is regularised with 0.01 of the largest diagonal of '
                "B^T W B [D, SPEC19: analyst choice]"),
            'reference_basis': ('steady radius growth of a HEALTHY header at the initial valve '
                                'levels (the stripe difference convention: ground camber and '
                                'set-up taken to match the healthy state)'),
            'numerics': {'axial_cell_m': th.numerics['axial_cell_m'],
                         'radial_cells': th.numerics['radial_cells'],
                         'time_step_s': ts, 'control_interval_s': ci,
                         'delay_intervals': delay}},
        'valve_changes_per_control_zone': per_zone,
        'valve_map': vmap, 'zone_histories': zone_hist,
        **({'control_zones_without_authority': no_authority,
            'control_zones_without_authority_note': (
                'control zone ' + ', '.join(str(x['control_zone'] + 1) for x in no_authority)
                + ' has no authority (' + '; '.join(
                    f'nozzles {_nozzle_words(th, x["nozzle_indices"])}: '
                    f'{x["reason"]}' + (f', {x["note"]}' if x.get('note') else '')
                    for x in no_authority)
                + '): it is held at its starting level and the loop runs with the others')}
           if no_authority else {}),
        'predicted_events': ev[:PREDICTED_EVENTS_MAX], 'predicted_event_count': len(ev),
        'predicted_events_note': ('predicted by the flatness loop with the tool\'s own control '
                                  'law; not a log of what happened. In the key names of '
                                  'width_model.events: one can be copied into events to get '
                                  'the event analysis for it (the valve level, not times the '
                                  "nozzles' own levels). They enter no evidence."
                                  + (' With spray rows the nozzle indices are flat over the '
                                     'rows; row_references gives the (row, index) pairs, one '
                                     'event per row to copy.' if th.rows is not None else '')),
        'zone_outcomes': outcomes, 'bands_made_by_switching': made,
        'limit_cycle': cycle,
        'low_order': {'coefficients_start': lo_e, 'coefficients_end': fin_e,
                      'edge_to_centre_i_units': edge_centre,
                      'sentence': FC_LOW_ORDER_SENTENCE},
        'outcome_sensitivity': (FC_SENSITIVITY_NOTE if out['status'] in (
            'SETTLED', 'TRIMMING_WITHIN_BAND') else None),
        'status_vocabulary': list(flc.LOOP_STATUSES), 'model_status': FC_STATUS,
        'flags': flags, 'limitations': list(FC_LIMITATIONS) + list(out['limitations']),
        **({'oil_supply': oil_supply_note(w, local, th)} if hot else {})})
    if bend_block is None:
        out['bending'] = not_supplied('width_model.flatness_control.bending_from_roll_stack is '
                                      'false or absent')
    else:
        out['bending'] = _fc_bending_result(bend_block, bend_act, bhist, keep, zhist, ctrl,
                                            out, centres, bending_resolve, to_readings)
        for f in out['bending']['flags']:
            if f not in out['flags']:
                out['flags'].append(f)
        if bend_act is not None:
            out['low_order']['low_order_with_bending'] = (
                band_roll_stack.LOW_ORDER_WITH_BENDING
                + (' ' + FC_INDICATIVE_NOTE if band_roll_stack.FLAG_TANGENT_MISS
                   in out['bending']['flags'] else ''))
            out['basis']['bending'] = (
                'the bender is a supplied actuator of step 2 with the pointwise bending '
                'influence of width.roll_stack (the kernel level\'s vector stays in '
                'width.roll_stack.levels.kernel.bending_influence and in bending.other_level) '
                '[D, SPEC23: analyst choice; open point O4]; a tangent at the base state')
    return out


FC_INDICATIVE_NOTE = ('Indicative only: the roll contact changed along the way, so the '
                      'bender\'s effect used by the loop no longer holds at the bending it ends '
                      'at (bending.tangent_check).')


def _fc_bending_result(block, act, bhist, keep, zhist, ctrl, out, centres, resolve=None,
                       to_readings=None):
    """``width.flatness_control.bending`` (SPEC23 package 4) after the run."""
    from . import flatness_control as flc
    res = dict(block)
    res['flags'] = list(block['flags'])
    if act is None:
        return res
    res['setting_history'] = {
        'time_s': [zhist[i][0] for i in keep],
        'bending_setting_n_per_chock': [bhist[i][0] for i in keep],
        'unclipped_setting_n_per_chock': [bhist[i][1] for i in keep],
        'note': 'the bending change from the bending in use at each control step (step 2 of '
                'the law: an instant least-squares fit, clipped to the bending range), thinned'}
    clipped = sum(1 for s, u in bhist if s != u)
    s_end = bhist[-1][0]
    res.update({'setting_start_n_per_chock': bhist[0][0], 'setting_end_n_per_chock': s_end,
                'bending_end_n_per_chock': block['bending_in_use_n_per_chock'] + s_end,
                'control_steps_at_range_limit': clipped,
                'at_range_limit_at_end': bhist[-1][0] != bhist[-1][1]})
    if clipped:
        res['range_limit_sentence'] = (
            f'In {clipped} of {len(bhist)} control steps the bending the fit asked for lay '
            'outside the bending range and the range limit was used instead; the rest of the '
            'error was left to the sprays.')
    else:
        res['range_limit_sentence'] = ('The bending the fit asked for stayed inside the bending '
                                       'range at every control step.')
    w = ctrl.w
    basis2 = flc.low_order_basis(centres, w, 2)
    rows = {}
    for when, key in (('start', 'initial'), ('end', 'final')):
        rd = out[key]['readings_i_units']
        raw = [None if (r is None or wi <= 0) else r - t
               for r, t, wi in zip(rd, ctrl.targets, w)]
        after = ctrl.error_terms(rd)[0]
        cb = flc.remove_low_order(raw, basis2, w)[1]
        ca = flc.remove_low_order(after, basis2, w)[1]
        row = {'before_fit_i_units': cb, 'after_fit_i_units': ca}
        if len(cb) == 3 and cb[2] != 0.0:
            row['order2_taken_by_bending_fraction'] = 1.0 - ca[2] / cb[2]
            row['order2_status'] = 'COMPUTED'
        else:
            row['order2_taken_by_bending_fraction'] = None
            row['order2_status'] = 'NO_ORDER2_PART_BEFORE_THE_FIT'
        rows[when] = row
    res['low_order_left_to_bending_after_fit'] = dict(
        rows, basis='order 0, 1, 2 coefficients (mean, tilt, parabola; weighted Gram-Schmidt '
                    'on the covered zones) of the zone error before and after the bender\'s fit; '
                    'the loop then removes the low-order part up to low_order_removed as if by '
                    'ideal actuators',
        low_order_removed=ctrl.low_order)
    parts = []
    for when in ('start', 'end'):
        r = rows[when]
        if r['order2_status'] == 'COMPUTED':
            share = 100 * r['order2_taken_by_bending_fraction']
            parts.append(f'at the {when} the bender takes, by its straight-line effect, '
                         f'{share:.3g} % of the order-2 part '
                         f'({r["before_fit_i_units"][2]:.4g} to '
                         f'{r["after_fit_i_units"][2]:.4g} I-units)')
        else:
            parts.append(f'at the {when} the zone error has no order-2 part')
    res['sentence'] = ('The bender acts as a computed actuator with the pointwise bending '
                       f'influence; {parts[0]}; {parts[1]}; the bending change ends at '
                       f'{s_end / 1e3:.4g} kN per chock from the bending in use.')
    tc = band_roll_stack.tangent_check(
        None if resolve is None else resolve(s_end), act['influence_i_units_per_unit'], s_end,
        to_readings, ctrl.w, basis2)
    res['tangent_check'] = tc
    res['flags'] += tc['flags']
    if tc['flags']:
        res['sentence'] += ' ' + FC_INDICATIVE_NOTE
    return res


# ======================================== zone step test emulation (SPEC19 package 5, A6; X5)
ZT_FLAG = 'ZONE_STEP_TEST_EMULATED'
ZT_PUBLISHED_TIME_CONSTANT_S = 20.0     # [Dohmae & Okamura 2012, as cited by the project]
ZT_SERIES = ('roll_growth_only', 'roll_growth_plus_strip_temperature', 'mechanical_net',
             'as_measured_hot')
ZT_SERIES_MEANING = {
    'roll_growth_only': 'roll growth alone (the roll body; bulk_s)',
    'roll_growth_plus_strip_temperature': 'roll growth plus the strip temperature term read '
                                          'hot (the roll body and the roll surface)',
    'mechanical_net': 'roll growth plus the film and flow-stress terms (the roll body and the '
                      'roll surface)',
    'as_measured_hot': 'all four terms read hot (the roll body and the roll surface)'}
ZT_NOT_EVIDENCE = ('A match with the published 20 s is not evidence that this is what the plant '
                   'measured: the coupling factor, the inlet weight and the display filter are '
                   'assumptions, and no plant test protocol is recorded.')
ZT_WINDOW_SENTENCE = ('A first-order fit to a response with several time scales gives a constant '
                      'that depends on the test length and grows over longer tests: the '
                      'constant belongs to the test as much as to the mill.')
ZT_LIMITATIONS = (
    'The strip-to-roll coupling, the inlet weight and the display filter are assumptions.',
    'The fit depends on the window, which is the point of the emulation.',
    'Over a short test the fitted dead time and time constant trade off against each other: a '
    'small change of the transport delay or the display filter can move the fitted constant '
    'markedly; read the constants of the longer windows beside it.',
    'One spray header on one work roll; no controller acting during the test.',
    'The surface temperature is the circumferential mean of the bulk model; the per-revolution '
    'layer of width.roll_surface_cycle is not used here.',
    'The fit is the tool\'s own least squares on a fixed grid [D, SPEC19]; no plant fitting '
    'protocol is recorded.')


def _delayed(times, values, delay):
    if delay <= 0:
        return list(values)
    out = []
    for t in times:
        tt = t - delay
        out.append(0.0 if tt <= times[0] else _interp(times, values, tt))
    return out


def _filtered(times, values, tau):
    if tau <= 0:
        return list(values)
    out = [values[0]]
    for i in range(1, len(values)):
        dt = times[i] - times[i - 1]
        out.append(out[-1] + dt / (tau + dt) * (values[i] - out[-1]))
    return out


def _txt_status(code):
    return str(code).lower().replace('_', ' ') if code else 'refused'


def zone_step_test_section(case, w, th, sp, actual, local=None, bite=None):
    """``width.zone_step_test`` (SPEC19 package 5): one spray zone switched from the case's
    steady state, the reading of the shapemeter zone under it, delayed and filtered, and a first
    order plus dead time fitted per window (``flatness_control.fit_first_order_dead_time``).
    ``local``: ``{'params', 'sens'}`` of the local sources (series with the strip, film and
    flow-stress terms only then). Reported beside the width section; never evidence."""
    from . import band_sensors as bsn
    from . import flatness_control as flc
    from . import roll_skin
    zt = w.get('zone_step_test')
    if zt is None:
        return not_supplied('width_model.zone_step_test is null or absent')
    sm = (case.get('measurement') or {}).get('shapemeter')
    if sm is None:
        return not_assessable('needs measurement.shapemeter')
    if actual is None:
        return not_assessable('needs the steady roll thermal solution')
    if sp is None:
        return not_assessable('needs the shape parameters of the case pass')
    z = actual['z_m']
    # the strip samples of the local state when its terms are used (the same samples as its
    # supply profile), else those of the shape chain
    idx = (list(local['idx']) if local is not None and local.get('idx') is not None
           else _inside(z, sp['strip_centre_m'], sp['strip_width_m']))
    zs = [z[i] for i in idx]
    a0 = sp['strip_centre_m'] - sp['strip_width_m'] / 2
    a1 = sp['strip_centre_m'] + sp['strip_width_m'] / 2
    centre = sm['centre_m'] if sm['centre_m'] is not None else th.centre
    edges = bsn.zone_edges(centre, sm['zone_width_m'], sm['zone_count'],
                           sm['edge_zone_width_m'], sm['edge_zone_count_per_side'])
    spread = sm['neighbour_spreading_fraction']
    op = _ReadingOperator(zs, sp, a0, a1, edges, spread)
    # SPEC23 package 9: with spray rows the (row, index) references as flat indices
    zidx = (zt['nozzle_indices'] if th.rows is None else
            srw.flat_refs(ZT_WHERE, th.rows_layout, zt.get('row'), zt['nozzle_indices']))
    x = sum(th.positions[i] for i in zidx) / len(zidx)
    j = bsn.zone_of(edges, x)
    if j is None or op.m[j] is None:
        return not_assessable('the switched nozzles are under no shapemeter zone over the strip')
    if sum(1 for r in op.m if r is not None) < FC_MIN_ZONES:
        return not_assessable('the step test needs at least two shapemeter zones over the strip: '
                              'a zone reads its mean minus the strip mean, so one zone reads '
                              'zero whatever the sprays do')
    lv = list(th.levels)
    if all(lv[i] == zt['level'] for i in zidx):
        return not_assessable(f'the switched nozzles are already at level {zt["level"]:g} in '
                              'the case: the test switches nothing, so there is no step '
                              'response to fit')
    for i in zidx:
        lv[i] = zt['level']
    ts = zt['time_step_s']
    # whole steps that reach the hold time (a hold time that is not a multiple of the step is
    # run to the next step after it, so every fit window, at most the hold time, is covered)
    n = max(1, int(math.ceil(zt['hold_s'] / ts - 1e-9)))
    run = rt.ControlledRun(th.roll, th.header, th.segment(lv), initial=actual, **th.kw)
    base_g = [actual['radius_growth_m'][i] for i in idx]
    base_s = [actual['surface_temperature_k'][i] for i in idx]
    rows_w = bsn.zone_weight_rows(zs, a0, a1, edges)
    have_local = local is not None
    if have_local:
        from . import band_local
        force_rows = [None if r is None else [v * 1e3 for v in band_local._force_i_units(
            zs, [q * 1e-3 for q in r], sp, True)] for r, _ in rows_w]
        lp, ls_ = local['params'], local['sens']
        lp_sw = band_local.supply_params(lp, local.get('supply_of'), lv, _oil_mode(w, th))
    cov = [c for _, c in rows_w]

    def reading(means):
        return bsn.readings(list(zip(means, cov)), edges, spread)[0][j]

    def local_readings(ch):
        """(force term, strip temperature term) readings of one set of local changes."""
        dp = [ls_['dforce_per_width_dfriction_n_m'] * d for d in ch['friction_change']]
        if ch.get('flow_stress_change_fraction') is not None:
            dp = [a + ls_['dforce_per_width_dflow_stress_m'] * ls_['flow_stress_pa'] * b
                  for a, b in zip(dp, ch['flow_stress_change_fraction'])]
        r_ff_ = reading([None if r is None else math.fsum(a * b for a, b in zip(r, dp))
                         for r in force_rows])
        r_t_ = 0.0
        if ch.get('strip_exit_temperature_k') is not None:
            it = ss.thermal_flatness_term(zs, ch['strip_exit_temperature_k'])['i_units']
            r_t_ = reading([m for m, _ in bsn.zone_means(zs, it, a0, a1, edges)])
        return r_ff_, r_t_
    if have_local:
        # every step is a change from the STARTING steady state: both states are evaluated
        # against the healthy-header reference (the start at d0, the step at d0 + dtr) and
        # subtracted (band_local.change_between); d0 from the local state, else one healthy
        # steady solve
        d0 = local.get('d0')
        if d0 is None:
            hs = th.steady([1.0] * th.count)['surface_temperature_k']
            d0 = [actual['surface_temperature_k'][i] - hs[i] for i in idx]
    times = [0.0]
    ser = {k: [0.0] for k in ZT_SERIES}
    surf, surf_rel = [0.0], [0.0]
    for k in range(1, n + 1):
        st = run.advance(lv, ts, ts)
        dev = [st['radius_growth_m'][i] - g for i, g in zip(idx, base_g)]
        dtr = [st['surface_temperature_k'][i] - b for i, b in zip(idx, base_s)]
        r_roll = reading(op.means(dev))
        times.append(k * ts)
        ser['roll_growth_only'].append(r_roll)
        wz = rows_w[j][0]
        surf.append(math.fsum(a * b for a, b in zip(wz, dtr)))
        sm_ = [None if r is None else math.fsum(a * b for a, b in zip(r, dtr))
               for r, _ in rows_w]
        surf_rel.append(bsn.readings(list(zip(sm_, cov)), edges, 0.0)[1][j])
        if have_local:
            # the oil supply held as before the switch, or following it (event_oil_supply)
            r_ff, r_t = local_readings(band_local.change_between(
                zs, d0, [a + b for a, b in zip(d0, dtr)], lp, lp_sw))
            ser['roll_growth_plus_strip_temperature'].append(r_roll + r_t)
            ser['mechanical_net'].append(r_roll + r_ff)
            ser['as_measured_hot'].append(r_roll + r_ff + r_t)
    u = case['pass']['exit_speed_m_s']
    delay = 0.0 if zt['shapemeter_distance_m'] is None else zt['shapemeter_distance_m'] / u
    tau_f = zt['display_time_constant_s']
    stride = max(1, int(math.ceil(len(times) / HISTORY_MAX_POINTS)))
    keep = list(range(0, len(times), stride))
    if keep[-1] != len(times) - 1:
        keep = (keep if len(keep) < HISTORY_MAX_POINTS else keep[:-1]) + [len(times) - 1]
    series, ratios = {}, {}
    names = ZT_SERIES if have_local else ZT_SERIES[:1]
    for name in names:
        y = _filtered(times, _delayed(times, ser[name], delay), tau_f)
        fits = [flc.fit_first_order_dead_time(times, y, wd) for wd in zt['fit_windows_s']]
        series[name] = {'meaning': ZT_SERIES_MEANING[name],
                        'time_s': [times[i] for i in keep],
                        'reading_i_units': [y[i] for i in keep], 'fits': fits}
        ratios[name] = [None if f['time_constant_s'] is None else
                        f['time_constant_s'] / ZT_PUBLISHED_TIME_CONSTANT_S for f in fits]
    for name in ZT_SERIES:
        if name not in series:
            series[name] = not_supplied('needs width_model.local_coupling (local sources)')
    # the window dependence (a test twice as long, where the windows contain the pair)
    wins = zt['fit_windows_s']
    pairs = []
    for name in names:
        fits = {f['window_s']: f for f in series[name]['fits']}
        for wd in wins:
            f1, f2 = fits.get(wd), fits.get(2 * wd)
            if f1 and f2 and f1['time_constant_s'] and f2['time_constant_s']:
                pairs.append({'series': name, 'window_s': wd, 'time_constant_s':
                              f1['time_constant_s'], 'twice_as_long_window_s': 2 * wd,
                              'twice_as_long_time_constant_s': f2['time_constant_s']})
    first = wins[0]

    def fit_of(name):
        return (series[name]['fits'][0] if isinstance(series[name], dict) and
                'fits' in series[name] else None)

    def refusal(f):
        if f.get('status') == flc.FIT_RECORD_TOO_SHORT:
            return (f'the {f["window_s"]:g} s window holds {f.get("points_in_window")} points '
                    f'of the record, too few for a first-order fit; take a smaller time step')
        return f'the fit of the {f["window_s"]:g} s window was refused: ' \
            f'{_txt_status(f.get("status"))}'
    def value(f):
        # a constant at an end of the search grid is not determined by the window
        tau = f['time_constant_s']
        if flc.FIT_FLAG_LIMIT in (f.get('flags') or []):
            return (f'{"at most" if tau <= flc.FIT_TAU_GRID_S[0] else "at least"} {tau:.3g} s '
                    '(the end of the fit\'s search grid: not determined by this window)')
        return f'{tau:.3g} s'
    f1, f2 = fit_of('roll_growth_only'), fit_of('as_measured_hot')
    t1 = None if f1 is None else f1['time_constant_s']
    t2 = None if f2 is None else f2['time_constant_s']
    finding = (f'A test of {first:g} s would fit '
               + (f'{value(f1)} from roll growth alone' if t1 is not None else
                  f'nothing from roll growth alone ({refusal(f1)})')
               + (f' and {value(f2)} as measured hot' if t2 is not None else
                  ' (the strip-side terms need width_model.local_coupling)' if f2 is None else
                  f' and nothing as measured hot ({refusal(f2)})')
               + f'; the published value is {ZT_PUBLISHED_TIME_CONSTANT_S:g} s.')
    roll_pairs = [q for q in pairs if q['series'] == 'roll_growth_only']
    if roll_pairs:
        p0 = roll_pairs[-1]                   # the longest pair of the roll-growth series
        finding += (f' A test twice as long ({p0["twice_as_long_window_s"]:g} s instead of '
                    f'{p0["window_s"]:g} s) fits {p0["twice_as_long_time_constant_s"]:.3g} s '
                    f'instead of {p0["time_constant_s"]:.3g} s ({p0["series"].replace("_", " ")}'
                    '). ' + ZT_WINDOW_SENTENCE)
    finding += ' ' + ZT_NOT_EVIDENCE
    v_r = u / (1 + (bite.forward_slip_fraction if bite is not None else 0.0))
    roll, hdr = th.roll, th.header
    scales = roll_skin.time_scales(
        conductivity_w_mk=roll.conductivity_w_mk,
        volumetric_heat_capacity_j_m3k=roll.density_kg_m3 * roll.specific_heat_j_kgk,
        revolution_time_s=2 * math.pi * roll.radius_m / v_r, radius_m=roll.radius_m,
        mean_htc_w_m2k=hdr.background_htc_w_m2k + hdr.spray_mean_htc_w_m2k,
        event_durations_s=[zt['hold_s']])
    flags = [ZT_FLAG] + sorted({fl for nm in names for f in series[nm]['fits']
                                for fl in f['flags']})
    return {'status': 'SCREENING_RESULT_NOT_PLANT_VALIDATED', 'not_supplied': False,
            'provenance': zt['provenance'], 'nozzle_indices': zidx,
            **({'row': zt.get('row', 0), 'row_nozzle_indices': zt['nozzle_indices']}
               if th.rows is not None else {}),
            'level': zt['level'], 'hold_s': zt['hold_s'], 'time_step_s': ts,
            'shapemeter_zone_index': j, 'nozzle_mean_position_m': x,
            'transport_delay_s': delay,
            'transport_delay_basis': ('shapemeter_distance_m / exit speed'
                                      if zt['shapemeter_distance_m'] is not None
                                      else 'no shapemeter distance given: no delay'),
            'display_time_constant_s': tau_f, 'fit_windows_s': list(wins),
            'series': series,
            'surface_temperature_change_k': {'time_s': [times[i] for i in keep],
                                             'zone_mean_k': [surf[i] for i in keep],
                                             'zone_mean_minus_roll_mean_k':
                                                 [surf_rel[i] for i in keep]},
            'published': {'time_constant_s': ZT_PUBLISHED_TIME_CONSTANT_S,
                          'source': rt.SOURCES['dohmae_2012'],
                          'note': 'first-order flatness response to one cooling zone, '
                                  'identified on a plant; test length, zone width and filter '
                                  'not recorded in the project'},
            'ratio_to_published': ratios, 'window_dependence': pairs,
            'finding': finding, 'not_evidence_note': ZT_NOT_EVIDENCE,
            'time_scales': {
                'model_scales': {k_: scales[k_] for k_ in ('per_revolution_s', 'surface_film_s',
                                                           'bulk_s', 'mean_htc_w_m2k')},
                'scale_meaning': scales['scale_meaning'],
                'test_over_scales': scales['events'][0],
                'surface_path': ('circumferential-mean surface of the bulk model (the '
                                 'per-revolution layer of width.roll_surface_cycle is not used '
                                 'in the step test)'),
                'roll_surface_speed_basis': ('exit speed / (1 + forward slip) of the case-pass '
                                             'bite' if bite is not None else
                                             'exit speed (no bite: forward slip not known)')},
            'basis': {'reading': 'the reading of the shapemeter zone over the switched nozzles '
                                 '(zone mean minus roll mean, the operator of the flatness '
                                 'loop), of the difference from the starting steady state',
                      'local_terms': 'film and flow-stress terms through the force transfer, '
                                     'strip temperature term read hot (width.local_sources '
                                     'formulas) of the surface change at each step',
                      'fit': '[D, SPEC19: least squares on a fixed grid; no plant fitting '
                             'protocol is recorded]'},
            'flags': flags, 'limitations': list(ZT_LIMITATIONS),
            **({'oil_supply': oil_supply_note(w, local, th)} if have_local else {})}

# ======================================== winding by lanes (SPEC19 package 10, G9; I7; X8)
CW_STATUS = 'UNVALIDATED_LANE_WINDING_MODEL_BESIDE_THE_LINEAR_CRITERION'
CW_FLAG_BESIDE = 'COIL_WINDING_MODEL_REPORTED_BESIDE_LINEAR_CRITERION'
CW_FLAG_YIELDS = 'WINDING_LANE_YIELDS'
CW_FLAG_SLACK = 'WINDING_LANE_SLACK'
CW_FLAG_DISAGREES = 'WINDING_DISAGREES_WITH_LINEAR_RIDGE_CRITERION'
CW_FLAG_HOOP = 'WINDING_INNER_LAPS_IN_HOOP_COMPRESSION'
CW_FLAG_STACK = 'RADIAL_STACK_LAW_IS_AN_INPUT_NO_ALUMINIUM_DATA_FOUND'
CW_TOP_FLAGS = (CW_FLAG_BESIDE, CW_FLAG_YIELDS, CW_FLAG_SLACK, CW_FLAG_DISAGREES, CW_FLAG_HOOP,
                CW_FLAG_STACK, 'WINDING_YIELD_VERDICT_DEPENDS_ON_ALLOCATION_POINT',
                'WOUND_IN_TENSION_CAPPED_AT_YIELD', 'ENTRAINED_AIR_FILM_EXCEEDS_STRIP_THICKNESS',
                'AIR_CASES_BRACKET_THE_NIP_EFFECT', 'NIP_AIR_FILM_FROM_PUBLISHED_FORMULA',
                'NIP_AIR_FILM_OUTSIDE_SOURCE_RANGE')
CW_KEYS = ('radial_law', 'core_stiffness_pa', 'lane_width_m', 'layers', 'tension_taper',
           'thickness_profile', 'include_length_profile', 'air_gap_m', 'provenance',
           'allocation_radius', 'ironing_roll', 'air')
AIR_MODES = ('entrained_film', 'none', 'both')
CW_FLAG_CAPPED = 'WOUND_IN_TENSION_CAPPED_AT_YIELD'
CW_FLAG_FILM_THICK = 'ENTRAINED_AIR_FILM_EXCEEDS_STRIP_THICKNESS'
CW_FLAG_BRACKET = 'AIR_CASES_BRACKET_THE_NIP_EFFECT'
CW_AIR_NOTE = ('upper bound: smooth, wide, impermeable web, no side leakage [gap study, note to '
               'G10]')
CW_BOUND_WORDS = {'none': 'the nip removes all the air (bound: no air in the coil)',
                  'entrained_film': 'the nip removes none of the air (bound: the full entrained '
                                    'film in every lap)'}
CW_NARROW = ('a coil diameter profile across the width, or a measured air content of the wound '
             'coil, would narrow the two bounds; no nip film formula is in the reports')
# issue 95: the air past the nip from a published formula, in place of the upper bound, when the
# ironing roll's diameter and surface are given (wound_roll.nip_air_film_*)
CW_FLAG_NIP_FILM = 'NIP_AIR_FILM_FROM_PUBLISHED_FORMULA'
CW_FLAG_NIP_OUTSIDE = 'NIP_AIR_FILM_OUTSIDE_SOURCE_RANGE'
IRONING_ROLL_COVERS = ('steel', 'rubber')
CW_NIP_WORDS = ('the air a published nip formula lets past (an upper estimate: that film in '
                'every lap)')
CW_NIP_NARROW = ('the upper case is the air past the nip from a published formula: an upper '
                 'estimate for smooth surfaces with no side leakage, not verified on aluminium '
                 'foil')
CW_NARROW_NOT_USED = ('a coil diameter profile across the width, or a measured air content of '
                      'the wound coil, would narrow the two bounds; the published nip formula '
                      'is not used here: ')
CW_DEFAULT_LANE_WIDTH_M = 0.05
CW_CLOSE_TO_YIELD_FRACTION = 0.05   # [D, analyst choice] peak within 5 % of yield: not decided
CW_FLAG_ALLOCATION = 'WINDING_YIELD_VERDICT_DEPENDS_ON_ALLOCATION_POINT'
CW_VERDICTS = ('YIELDS', 'DOES_NOT_YIELD', 'CLOSE_TO_YIELD_NOT_DECIDED',
               'NOT_DECIDED_DEPENDS_ON_ALLOCATION_POINT')
CW_VERDICT_WORDS = {'YIELDS': 'yields', 'DOES_NOT_YIELD': 'does not yield',
                    'CLOSE_TO_YIELD_NOT_DECIDED': 'close to yield, not decided',
                    'NOT_DECIDED_DEPENDS_ON_ALLOCATION_POINT':
                        'not decided: depends on the allocation point'}


def _cw_variant_verdict(yielding_fraction, peak_pa, yield_pa):
    if yielding_fraction > 0:
        return 'YIELDS'
    if peak_pa >= (1 - CW_CLOSE_TO_YIELD_FRACTION) * yield_pa:
        return 'CLOSE_TO_YIELD_NOT_DECIDED'
    return 'DOES_NOT_YIELD'


def _cw_lane_verdict(a, b):
    """Verdict of a lane from the verdicts under the two allocation points."""
    if (a == 'YIELDS') != (b == 'YIELDS'):
        return 'NOT_DECIDED_DEPENDS_ON_ALLOCATION_POINT'
    if a == 'YIELDS':
        return 'YIELDS'
    if 'CLOSE_TO_YIELD_NOT_DECIDED' in (a, b):
        return 'CLOSE_TO_YIELD_NOT_DECIDED'
    return 'DOES_NOT_YIELD'


def _cw_lane_numbers(res, lanes):
    """Effective compaction factor, yielding length share and peak stress per lane."""
    wl, nl = res['lanes'], res['laps_per_layer']
    nlayers = len(wl[0].wound_on)
    # width-weighted means: a narrower last lane counts by its width, so the reference of the
    # compaction factor does not depend on how the strip is cut into lanes
    wsum = math.fsum(x['width_m'] for x in lanes)
    h_mean = math.fsum(x['width_m'] * x['thickness_m'] for x in lanes) / wsum
    outer_mean = math.fsum(x['width_m'] * ln.outer_radius_m for x, ln in zip(lanes, wl)) / wsum
    out = []
    for x, ln in zip(lanes, wl):
        lengths = [0.5 * (ln.r[k] + ln.r[k + 1]) for k in range(nlayers)]
        yl = sum(L for L, ep in zip(lengths, ln.plastic_strain) if ep > 0) / sum(lengths)
        ddh = x['thickness_m'] - h_mean
        dR = ln.outer_radius_m - outer_mean
        out.append({'yielding_length_fraction': yl, 'peak_stress_pa': max(ln.wound_on),
                    'effective_compaction_factor': (dR / (nl * nlayers * ddh)
                                                    if abs(ddh) > 1e-12 * h_mean else None)})
    return out
CW_MAX_RADII = 60
CW_USED_BY_EVIDENCE = ('the present linear coil criterion (strip_shape.coil_ridge_buildup with '
                       'its compaction factor): the coil verdicts, the ridge hypothesis and every '
                       'score use it; this section is reported beside it and changes none')
CW_STACK_SENTENCE = ('The stack stiffness is a law you entered; one published law exists, for '
                     '13 µm oily 8079 foil on loading (0.4 to 3.8 MPa) [L2-OND20 FT]. With a '
                     'stiffer or softer stack the answer changes: for one lane 0.1 um thicker '
                     'the coil takes up between about 0.02 and 0.77 of laps x thickness '
                     'difference (see the guide, section 7.15).')
# SPEC29 package 5: the one published stack law (wound_roll.PUBLISHED_STACK_LAWS), the default
# only for a strip of 9 to 20 µm and a coil whose peak pressure lies in the law's measured range
CW_PUBLISHED_SENTENCE = (
    'The stack stiffness is the one published stack law for wound aluminium foil: E_r = 76.5 '
    '(P + 0.50 MPa), measured on 13 µm oily 8079 foil on loading from 0.4 to 3.8 MPa [L2-OND20 '
    'FT, figure digitised by script; relative rms 2.9 %]. One measured law, one gauge: thinner '
    'foil is softer and has no law; a thicker stack of the same foil is 7 to 16 % softer; '
    'unloading is 2.4 to 6.4 times stiffer and is not modelled. With a stiffer or softer stack '
    'the answer changes (see the guide, section 7.15).')
CW_LAW_ORIGIN_WORDS = {
    'default': ('the default: no radial_law was entered and the strip exit is in the law\'s '
                'gauge band of 9 to 20 µm'),
    'entered_by_name': 'chosen by name in width_model.coil_winding.radial_law',
    'entered': 'entered in width_model.coil_winding.radial_law'}
CW_BELOW_RANGE_WORDS = ('laps near the outer surface carry less than the lowest measured '
                        'pressure (0.4 MPa) in every coil; there the law is extrapolated to its '
                        'intercept K2 x K1 (38 MPa)')
CW_LIMITATIONS = (
    'Those of the single-lane model: elastic laps apart from the plastic strain of the '
    'allocation; plane model per lane (no axial stress); no interlayer slip; stack law supplied; '
    'lumped layers (first order); no thermal or creep term.',
    'Perfectly registered lanes (no oscillation, no tracking); lanes are coupled only through '
    'the tension allocation (no bending of the lap across the width).',
    'Elastic-perfectly plastic lap with the tensile yield stress; plastic thinning ignored.',
    'The thickness and length profile of the case pass is taken as constant along the coil.',
    'coil_ridge_buildup, the ridge hypothesis and its evidence are unchanged and do not read '
    'this section; the length difference after unwinding is an additional profile, not read by '
    'the shapemeter section (it is what the strip shows after unwinding, not in the mill).',
)


def validate_coil_winding(cw, coil, exit_thickness_m=None):
    """``width_model.coil_winding`` (SPEC19 package 10): None, or the validated dict. Without a
    ``radial_law`` the one published stack law is the default (SPEC29 package 5) only for a
    strip exit of 9 to 20 µm (``wound_roll.PUBLISHED_LAW_GAUGE_BAND_M``): ``radial_law`` stays
    None here and the section applies the law and checks its pressure range. At any other
    gauge ``radial_law`` is required (the message says what to measure and that the published
    law may be chosen by name)."""
    from . import wound_roll as wr
    if cw is None:
        return None
    where = 'width_model.coil_winding'
    if not isinstance(cw, dict):
        raise ValueError(f'{where} must be a JSON object or null')
    keys(where, cw, (), CW_KEYS)
    if coil is None:
        raise ValueError(f'{where} needs width_model.coil')
    lo_g, hi_g = wr.PUBLISHED_LAW_GAUGE_BAND_M
    if cw.get('radial_law') is None and exit_thickness_m is not None and \
            lo_g - 1e-12 <= exit_thickness_m <= hi_g + 1e-12:
        law = None          # the published law, as the default (applied in the section)
    else:
        try:
            law = wr.validate_radial_law(cw.get('radial_law'))
        except ValueError as exc:
            gauge = ('' if exit_thickness_m is None else
                     f' (the published stack law is the default only for a strip exit of 9 to '
                     f'20 µm; this pass ends at {exit_thickness_m * 1e6:.3g} µm, so the law is '
                     'used here only if you choose it by name)')
            raise ValueError(f'{where}.radial_law: {exc}{gauge}') from None
    prov = cw.get('provenance')
    if not isinstance(prov, str) or not prov.strip():
        raise ValueError(f'{where}.provenance must be a nonempty text')
    out = {'radial_law': law, 'provenance': prov}
    ec = cw.get('core_stiffness_pa')
    out['core_stiffness_pa'] = None if ec is None else num(f'{where}.core_stiffness_pa', ec,
                                                           positive=True, hi=1e13)
    lw = cw.get('lane_width_m')
    out['lane_width_m'] = None if lw is None else num(f'{where}.lane_width_m', lw, lo=0.005,
                                                      hi=0.5)
    layers = cw.get('layers', 150)
    if isinstance(layers, bool) or not isinstance(layers, int) or not 20 <= layers <= 400:
        raise ValueError(f'{where}.layers must be an integer in [20, 400]')
    out['layers'] = layers
    tp = cw.get('tension_taper')
    if tp is not None:
        if not isinstance(tp, list) or not 2 <= len(tp) <= 20:
            raise ValueError(f'{where}.tension_taper must be null or 2-20 points')
        pts = []
        for i, p in enumerate(tp):
            keys(f'{where}.tension_taper[{i}]', p, ('radius_m', 'tension_pa'))
            pts.append((num(f'{where}.tension_taper[{i}].radius_m', p['radius_m'], positive=True),
                        num(f'{where}.tension_taper[{i}].tension_pa', p['tension_pa'], lo=0.0)))
        if any(b[0] <= a[0] for a, b in zip(pts, pts[1:])) or pts[0][0] < coil['inner_radius_m'] \
                or pts[-1][0] > coil['outer_radius_m']:
            raise ValueError(f'{where}.tension_taper radii must increase inside the coil')
        tp = pts
    out['tension_taper'] = tp
    prof = cw.get('thickness_profile')
    if prof is not None:
        keys(f'{where}.thickness_profile', prof, ('positions_m', 'thickness_deviation_m'))
        pos = num_list(f'{where}.thickness_profile.positions_m', prof['positions_m'])
        dev = num_list(f'{where}.thickness_profile.thickness_deviation_m',
                       prof['thickness_deviation_m'], lo=-1e-4, hi=1e-4)
        if len(pos) < 3 or len(pos) != len(dev) or any(b <= a for a, b in zip(pos, pos[1:])):
            raise ValueError(f'{where}.thickness_profile needs >= 3 increasing positions and one '
                             'deviation per position')
        prof = {'positions_m': pos, 'thickness_deviation_m': dev}
    out['thickness_profile'] = prof
    inc = cw.get('include_length_profile', True)
    if not isinstance(inc, bool):
        raise ValueError(f'{where}.include_length_profile must be true or false')
    out['include_length_profile'] = inc
    out['air_gap_m'] = num(f'{where}.air_gap_m', cw.get('air_gap_m', 0.0), lo=0.0, hi=1e-4)
    ar = cw.get('allocation_radius', 'mid_layer')
    if ar not in wr.ALLOCATION_RADII:
        raise ValueError(f'{where}.allocation_radius must be one of {wr.ALLOCATION_RADII}')
    out['allocation_radius'] = ar
    ir = cw.get('ironing_roll')
    if ir is not None:
        keys(f'{where}.ironing_roll', ir, ('load_per_width_n_m', 'traction_coefficient'),
             ('diameter_m', 'cover', 'cover_modulus_pa'))
        raw = ir
        ir = {'load_per_width_n_m': num(f'{where}.ironing_roll.load_per_width_n_m',
                                        ir['load_per_width_n_m'], positive=True, hi=1e5),
              'traction_coefficient': num(f'{where}.ironing_roll.traction_coefficient',
                                          ir['traction_coefficient'], positive=True, hi=1.0)}
        # issue 95: the roll's size and surface (optional; written only when given)
        if raw.get('diameter_m') is not None:
            ir['diameter_m'] = num(f'{where}.ironing_roll.diameter_m', raw['diameter_m'],
                                   positive=True, hi=2.0)
        if raw.get('cover') is not None:
            if raw['cover'] not in IRONING_ROLL_COVERS:
                raise ValueError(f'{where}.ironing_roll.cover must be one of '
                                 f'{IRONING_ROLL_COVERS}')
            ir['cover'] = raw['cover']
        if raw.get('cover_modulus_pa') is not None:
            if ir.get('cover') != 'rubber':
                raise ValueError(f'{where}.ironing_roll.cover_modulus_pa needs cover "rubber"')
            ir['cover_modulus_pa'] = num(f'{where}.ironing_roll.cover_modulus_pa',
                                         raw['cover_modulus_pa'], positive=True, hi=1e10)
    out['ironing_roll'] = ir
    air = cw.get('air')
    if air is not None:
        keys(f'{where}.air', air, ('mode',), ('viscosity_pa_s',))
        if air['mode'] not in AIR_MODES:
            raise ValueError(f'{where}.air.mode must be one of {AIR_MODES}')
        visc = air.get('viscosity_pa_s')
        air = {'mode': air['mode'], 'viscosity_pa_s': None if visc is None else num(
            f'{where}.air.viscosity_pa_s', visc, positive=True, hi=1.0)}
        if air['mode'] != 'none' and out['air_gap_m'] > 0:
            raise ValueError(f'{where}: give air_gap_m or an entrained air film, not both')
    out['air'] = air
    return out


def lane_cooling_stress(lanes, temps, youngs_modulus_pa,
                        expansion_per_k=ss.ALUMINIUM_EXPANSION_PER_K):
    """(reference temperature, stress change per lane) on cooling to a common temperature.
    The reference is the mean weighted by lane cross-section (width x thickness): the stress
    changes then carry no net force (sum of area x stress = 0), they only redistribute stress
    at the existing mean tension. An unweighted mean would put a spurious mean stress on the
    coil whenever a lane is narrower (the last lane) or thinner."""
    area = [x['width_m'] * x['thickness_m'] for x in lanes]
    ref = math.fsum(a * t for a, t in zip(area, temps)) / math.fsum(area)
    return ref, [youngs_modulus_pa * expansion_per_k * (t - ref) for t in temps]


def _lane_mean(z, v, a, b):
    vals = [y for x, y in zip(z, v) if a <= x < b]
    if not vals:
        x = 0.5 * (a + b)
        return _interp(z, v, x)
    return sum(vals) / len(vals)


def _cw_air_mode(cw):
    mode = (cw.get('air') or {}).get('mode')
    if mode is None and cw.get('ironing_roll') is not None:
        return 'both'      # no nip film formula: the two bounds
    return mode or 'none'


def _cw_nip_film(cw, coil, law, hoop_modulus_pa, u_exit, visc):
    """Issue 95: the air past the nip of the ironing roll and the coil from a published formula,
    or why it is not used. None without an ironing roll diameter (nothing changes then). A steel
    roll takes the rigid form (OD-LEE01 eq. 10); a rubber-covered roll the elastic form of
    OD-TG97 when the cover's modulus is given and the combined modulus E* lies in its fits
    (0.69 to 34.47 MPa). E* combines the cover (Poisson ratio 0.5) with the coil's radial stack
    modulus at zero pressure (the softest value, so the larger film) [D, analyst choice]."""
    from . import wound_roll as wr
    ir = cw.get('ironing_roll')
    if not isinstance(ir, dict) or ir.get('diameter_m') is None:
        return None
    rn = ir['diameter_m'] / 2
    load = ir['load_per_width_n_m']
    radii = (coil['inner_radius_m'], coil['outer_radius_m'])
    ssum = 2 * u_exit
    block = {'diameter_m': ir['diameter_m'], 'cover': ir.get('cover'),
             'nip_load_per_width_n_m': load, 'surface_speed_m_s': u_exit,
             'speed_basis': ('the mean surface speed of the coil and the ironing roll, both at '
                             'the strip speed (the formulas take the mean of the two)'),
             'viscosity_pa_s': visc, 'used': False, 'note': wr.NIP_FILM_NOTE}
    cover = ir.get('cover')
    if cover is None:
        return dict(block, form=None, reason='whether the ironing roll is steel or '
                    'rubber-covered is not given, so the two bounds are kept')
    if cover == 'steel':
        form, src = 'rigid', wr.NIP_RIGID_SOURCE

        def film(r):
            return wr.nip_air_film_rigid_m(r, rn, ssum, load, visc)
    else:
        if ir.get('cover_modulus_pa') is None:
            return dict(block, form=None, reason='the modulus of the roll cover is not given, '
                        'so the two bounds are kept')
        er = wr.radial_modulus_pa(law, 0.0, hoop_modulus_pa=hoop_modulus_pa)
        es = wr.nip_combined_modulus_pa(er, wr_poisson(), ir['cover_modulus_pa'])
        block.update(cover_modulus_pa=ir['cover_modulus_pa'], coil_radial_modulus_pa=er,
                     combined_modulus_pa=es,
                     modulus_basis='E* = 1/((1 - nu_r^2)/E_r + (1 - 0.5^2)/E_cover) with the '
                                   'coil\'s stack modulus at zero pressure [D, analyst choice]')
        if wr.nip_elastic_fit(es) is None:
            return dict(block, form=None, reason=(
                f'the combined modulus of cover and coil, {es / 1e6:.3g} MPa, lies outside the '
                'published fits (0.69 to 34.47 MPa), so the two bounds are kept'))
        form, src = 'elastic', wr.NIP_ELASTIC_SOURCE

        def film(r):
            return wr.nip_air_film_elastic_m(r, rn, ssum, load, es, visc)
    f0, f1 = film(radii[0]), film(radii[1])
    outside = wr.nip_film_outside(form, radii, rn, ssum, load, visc)
    words = (f'Air past the ironing roll: {f0 * 1e6:.3g} µm at the core and {f1 * 1e6:.3g} µm '
             f'at the full coil, {wr.NIP_FILM_NOTE}.')
    if outside:
        words += ' Outside what the source computed: ' + '; '.join(outside) + '.'
    block.update(form=form, used=True, source=src, film_at_core_m=f0,
                 film_at_outer_radius_m=f1, outside_source_range=outside, sentence=words,
                 basis=('the film past the nip in every lap in place of the full entrained film '
                        '(the upper case); the lower case stays "no air"'))
    block['_film'] = film
    return block


def _cw_summary(sec):
    return {'flags': list(sec.get('flags') or []), 'per_lane': [
        {k: p.get(k) for k in ('centre_m', 'verdict', 'effective_compaction_factor',
                               'max_wound_on_tension_pa', 'max_pressure_pa',
                               'yielding_length_fraction')} for p in sec.get('per_lane') or []],
        'mean_air_gap_under_pressure_m': sec.get('mean_air_gap_under_pressure_m')}


def coil_winding_section(case, w, shape, centre, width, _air=None):
    """SPEC19 package 10: the exit profile wound lane by lane, BESIDE the linear criterion.
    Package 11: an ironing roll (wound-in tension) and air (an entrained film per layer, none,
    or both as the two bounds of the nip effect)."""
    from . import wound_roll as wr
    cw = w.get('coil_winding')
    if cw is None:
        return not_supplied('width_model.coil_winding is null or absent')
    # SPEC29 package 5: the stack law used, and where it came from
    if cw['radial_law'] is None:
        law, law_origin = {'kind': 'published', 'name': wr.OND20_LAW}, 'default'
    else:
        law = cw['radial_law']
        law_origin = 'entered_by_name' if law['kind'] == 'published' else 'entered'
    mode = _cw_air_mode(cw)
    if mode == 'both' and _air is None:
        lo = coil_winding_section(case, w, shape, centre, width, _air='none')
        if lo.get('status') != CW_STATUS:
            return lo
        hi = coil_winding_section(case, w, shape, centre, width, _air='entrained_film')
        nipf = lo.get('nip_film') if isinstance(lo.get('nip_film'), dict) else {}
        upper = CW_NIP_WORDS if nipf.get('used') else CW_BOUND_WORDS['entrained_film']
        lo['air_cases'] = {'none': dict(_cw_summary(lo), words=CW_BOUND_WORDS['none']),
                           'entrained_film': dict(_cw_summary(hi), words=upper)}
        if hi.get('status') != CW_STATUS:       # SPEC29 package 5: e.g. the default law withdrawn
            lo['air_cases']['entrained_film'].update(status=hi.get('status'),
                                                     reason=hi.get('reason'))
        if nipf.get('used'):                    # issue 95: the published nip film
            lo['air_cases_note'] = ('the main result above is the bound "'
                                    + CW_BOUND_WORDS['none'] + '"; ' + CW_NIP_NARROW)
        else:
            lo['air_cases_note'] = ('the main result above is the bound "'
                                    + CW_BOUND_WORDS['none'] + '"; '
                                    + (CW_NARROW_NOT_USED + nipf['reason'] if nipf.get('reason')
                                       else CW_NARROW))
        for f in hi.get('flags') or []:
            if f not in lo['flags']:
                lo['flags'].append(f)
        if not nipf.get('used') and CW_FLAG_BRACKET not in lo['flags']:
            lo['flags'].append(CW_FLAG_BRACKET)
        return lo
    run_mode = _air or mode
    coil = w['coil']
    st = shape.get('steady') if isinstance(shape, dict) else None
    has_steady = isinstance(st, dict) and isinstance(st.get('z_m'), list) and \
        isinstance(st.get('local_thickness_change_m'), list)
    if cw['thickness_profile'] is None and not has_steady:
        return not_assessable('no thickness profile: neither width_model.coil_winding.'
                              'thickness_profile nor a steady flatness profile of the case pass')
    mat = case['material']
    h0 = case['pass']['exit_thickness_m']
    E, sy = mat['youngs_modulus_pa'], mat['yield_stress_pa']
    sm = (case.get('measurement') or {}).get('shapemeter') or {}
    lw = cw['lane_width_m'] or sm.get('zone_width_m') or CW_DEFAULT_LANE_WIDTH_M
    a0, a1 = centre - width / 2, centre + width / 2
    n = max(4, int(math.ceil(width / lw - 1e-9)))
    if n * lw > width + 1e-9 and int(math.ceil(width / lw - 1e-9)) >= 4:
        edges = [a0 + i * lw for i in range(n)] + [a1]
    else:
        edges = [a0 + i * width / n for i in range(n + 1)]
    lanes = []
    for i in range(n):
        a, b = edges[i], edges[i + 1]
        if cw['thickness_profile'] is not None:
            tp = cw['thickness_profile']
            xs = [a + (k + 0.5) * (b - a) / 10 for k in range(10)]
            dh = sum(_interp(tp['positions_m'], tp['thickness_deviation_m'], x) for x in xs) / 10
            basis = 'supplied thickness_profile'
        else:
            dh = _lane_mean(st['z_m'], st['local_thickness_change_m'], a, b)
            for r in shape.get('ridges') or []:
                if r.get('exit_ridge_height_m') is None:
                    continue
                lo, hi = r['position_m'] - r['ridge_width_m'] / 2, r['position_m'] + \
                    r['ridge_width_m'] / 2
                cover = max(0.0, min(b, hi) - max(a, lo)) / (b - a)
                dh += cover * r['exit_ridge_height_m']
            basis = 'width.shape.steady local_thickness_change_m (with feedback) plus ridges'
        e = 0.0
        if cw['include_length_profile'] and has_steady and \
                isinstance(st.get('i_units_linear_feedback'), list):
            e = 1e-5 * _lane_mean(st['z_m'], st['i_units_linear_feedback'], a, b)
        lanes.append({'centre_m': 0.5 * (a + b), 'width_m': b - a, 'thickness_m': h0 + dh,
                      'thickness_deviation_m': dh, 'length_excess_i_units': e * 1e5,
                      '_e': e})
    # package 11: wound-in tension with an ironing roll; air per layer
    tw = coil['winding_tension_pa']
    nip = None
    capped = False
    taper = cw['tension_taper']
    if cw.get('ironing_roll') is not None:
        ir = cw['ironing_roll']
        tw, capped = wr.wound_in_tension_pa(tw, h0, ir['load_per_width_n_m'],
                                            ir['traction_coefficient'], sy)
        add = ir['traction_coefficient'] * ir['load_per_width_n_m'] / h0
        if taper is not None:
            taper = [(r, min(t + add, sy * (1 - 1e-6))) for r, t in taper]
        nip = {'load_per_width_n_m': ir['load_per_width_n_m'],
               'traction_coefficient': ir['traction_coefficient'],
               'winding_tension_pa': coil['winding_tension_pa'], 'wound_in_tension_pa': tw,
               'capped_at_yield': capped, 'basis': wr.NIP_BASIS}
    u_exit = case['pass']['exit_speed_m_s']
    visc = (cw.get('air') or {}).get('viscosity_pa_s') or wr.AIR_VISCOSITY_PA_S
    nip_film = _cw_nip_film(cw, coil, law, E, u_exit, visc)       # issue 95
    nip_fn = None if nip_film is None else nip_film.pop('_film', None)
    gap_of = None
    if run_mode == 'entrained_film' and nip_fn is not None:
        def gap_of(radius, tension):
            return min(1e-3, nip_fn(radius))
    elif run_mode == 'entrained_film':
        def gap_of(radius, tension):
            return min(1e-3, wr.entrained_air_film_m(radius, 2 * u_exit, max(tension, 1.0) * h0,
                                                     visc))
    res = wr.wind_lanes(
        core_radius_m=coil['inner_radius_m'], outer_radius_m=coil['outer_radius_m'],
        thicknesses_m=[x['thickness_m'] for x in lanes], widths_m=[x['width_m'] for x in lanes],
        length_excess=[x['_e'] for x in lanes], winding_tension_pa=tw,
        hoop_modulus_pa=E, poisson_ratio=wr_poisson(), yield_stress_pa=sy,
        radial_law=law, core_stiffness_pa=cw['core_stiffness_pa'],
        layers=cw['layers'], air_gap_m=cw['air_gap_m'], tension_taper=taper,
        allocation_radius=cw['allocation_radius'], air_gap_of=gap_of)
    for x in lanes:
        x.pop('_e')
    published = law['kind'] == 'published'
    flags = [CW_FLAG_BESIDE, wr.FLAG_STACK_PUBLISHED if published else CW_FLAG_STACK]
    base = {'provenance': cw['provenance'], 'radial_law': law,
            'used_by_the_evidence': CW_USED_BY_EVIDENCE,
            'stack_sentence': CW_PUBLISHED_SENTENCE if published else CW_STACK_SENTENCE,
            'lanes': lanes, 'lane_profile_basis': basis,
            'laps_per_layer': res['laps_per_layer'], 'layers': cw['layers'],
            'layers_requested': res['layers_requested'], 'layers_used': res['layers_used'],
            'allocation_radius': cw['allocation_radius'],
            'basis': {'model': res['basis'], 'allocation': res['allocation_basis']},
            'limitations': list(CW_LIMITATIONS)}
    if res['status'] != wr.STATUS:
        return dict(base, status='SOLVE_FAILED', reason=res.get('reason'),
                    layers_wound=res['layers_wound'], flags=flags)
    wl = res['lanes']
    if published:
        stack_law = _cw_stack_law(law, law_origin, wl, h0)
        if law_origin == 'default' and stack_law['outside_measured_pressures']:
            # never applied silently outside its range (SPEC29 A1): the default is withdrawn
            return dict(not_assessable(
                'width_model.coil_winding has no radial_law and the one published stack law '
                'is the default only inside its measured pressures (0.4 to 3.8 MPa); this coil '
                f'reaches a peak pressure of {stack_law["peak_pressure_pa"] / 1e6:.3g} MPa. '
                'Choose the law by name to use it outside that range, or enter another '
                '(a press test on a stack of 50 to 200 laps of the oily foil gives K1 and K2).'),
                stack_law=stack_law, flags=[CW_FLAG_BESIDE])
        flags += stack_law['flags']
    nl = res['laps_per_layer']
    nlayers = len(wl[0].wound_on)
    pick = sorted({int(round(k * (nlayers - 1) / (CW_MAX_RADII - 1)))
                   for k in range(CW_MAX_RADII)}) if nlayers > CW_MAX_RADII else list(range(nlayers))
    lane_w = [x['width_m'] for x in lanes]
    mean_r = [math.fsum(wd * 0.5 * (ln.r[k] + ln.r[k + 1]) for wd, ln in zip(lane_w, wl))
              / math.fsum(lane_w) for k in pick]           # width-weighted, as below
    # width-weighted means: a narrower last lane counts by its width, so the reference of the
    # compaction factor does not depend on how the strip is cut into lanes
    wsum = math.fsum(x['width_m'] for x in lanes)
    h_mean = math.fsum(x['width_m'] * x['thickness_m'] for x in lanes) / wsum
    outer_mean = math.fsum(x['width_m'] * ln.outer_radius_m for x, ln in zip(lanes, wl)) / wsum
    laps = nl * nlayers
    per_lane, wound, hoop, press, plast = [], [], [], [], []
    for x, ln in zip(lanes, wl):
        lengths = [0.5 * (ln.r[k] + ln.r[k + 1]) for k in range(nlayers)]
        total = sum(lengths)
        yl = sum(L for L, ep in zip(lengths, ln.plastic_strain) if ep > 0) / total
        sl = sum(L for L, t in zip(lengths, ln.wound_on) if t <= 0) / total
        first = next((k for k, ep in enumerate(ln.plastic_strain) if ep > 0), None)
        ddh = x['thickness_m'] - h_mean
        dR = ln.outer_radius_m - outer_mean
        per_lane.append({
            'centre_m': x['centre_m'], 'max_wound_on_tension_pa': max(ln.wound_on),
            'min_hoop_stress_pa': min(ln.hoop_stress),
            'max_hoop_stress_pa': max(ln.hoop_stress),     # over every layer, not the sample
            'max_pressure_pa': max(-v for v in ln.radial_stress),
            'first_yield_radius_m': None if first is None else 0.5 * (ln.r[first]
                                                                     + ln.r[first + 1]),
            'first_yield_laps': None if first is None else (first + 1) * nl,
            'yielding_length_fraction': yl, 'slack_length_fraction': sl,
            'outer_radius_deviation_m': dR,
            'effective_compaction_factor': (dR / (laps * ddh) if abs(ddh) > 1e-12 * h_mean
                                            else None),
            'max_plastic_i_units': max(ln.plastic_strain) * 1e5})
        wound.append([ln.wound_on[k] for k in pick])
        hoop.append([ln.hoop_stress[k] for k in pick])
        press.append([-0.5 * (ln.radial_stress[k] + ln.radial_stress[k + 1]) for k in pick])
        plast.append([ln.plastic_strain[k] for k in pick])
        if yl > 0 and CW_FLAG_YIELDS not in flags:
            flags.append(CW_FLAG_YIELDS)
        if sl > 0 and CW_FLAG_SLACK not in flags:
            flags.append(CW_FLAG_SLACK)
        if min(ln.hoop_stress) < 0 and CW_FLAG_HOOP not in flags:
            flags.append(CW_FLAG_HOOP)
    # the other allocation point (decision after package 10): a verdict that flips with this
    # discretisation choice is not reported as a plain yes or no
    other = 'layer_top' if cw['allocation_radius'] == 'mid_layer' else 'mid_layer'
    res2 = wr.wind_lanes(
        core_radius_m=coil['inner_radius_m'], outer_radius_m=coil['outer_radius_m'],
        thicknesses_m=[x['thickness_m'] for x in lanes], widths_m=[x['width_m'] for x in lanes],
        length_excess=[1e-5 * x['length_excess_i_units'] for x in lanes],
        winding_tension_pa=tw, hoop_modulus_pa=E,
        poisson_ratio=wr_poisson(), yield_stress_pa=sy, radial_law=law,
        core_stiffness_pa=cw['core_stiffness_pa'], layers=cw['layers'],
        air_gap_m=cw['air_gap_m'], tension_taper=taper, allocation_radius=other,
        air_gap_of=gap_of)
    main_n = _cw_lane_numbers(res, lanes)
    other_n = _cw_lane_numbers(res2, lanes) if res2['status'] == wr.STATUS else None
    sens = []
    for j, (pl, a) in enumerate(zip(per_lane, main_n)):
        va = _cw_variant_verdict(a['yielding_length_fraction'], a['peak_stress_pa'], sy)
        if other_n is None:
            vb, b = None, None
            verdict = va
        else:
            b = other_n[j]
            vb = _cw_variant_verdict(b['yielding_length_fraction'], b['peak_stress_pa'], sy)
            verdict = _cw_lane_verdict(va, vb)
        pl['verdict'] = verdict
        pl['verdict_words'] = CW_VERDICT_WORDS[verdict]
        sens.append({'centre_m': pl['centre_m'],
                     cw['allocation_radius']: {'verdict': va, **a},
                     other: None if b is None else {'verdict': vb, **b}})
        if verdict == 'NOT_DECIDED_DEPENDS_ON_ALLOCATION_POINT' and CW_FLAG_ALLOCATION not in flags:
            flags.append(CW_FLAG_ALLOCATION)
    allocation_sensitivity = {
        'used': cw['allocation_radius'], 'other': other,
        'other_status': res2['status'], 'lanes': sens,
        'close_to_yield_fraction': CW_CLOSE_TO_YIELD_FRACTION,
        'basis': ('the other allocation point run beside the chosen one; a lane whose verdict '
                  'differs reads "not decided: depends on the allocation point"; a peak within '
                  f'{CW_CLOSE_TO_YIELD_FRACTION:.0%} of the yield stress without yielding reads '
                  '"close to yield, not decided" [D, analyst choice]')}
    # after unwinding: the plastic stretch as a length difference (an ADDITIONAL profile)
    zc = [x['centre_m'] for x in lanes]
    outer = [ln.plastic_strain[-1] for ln in wl]
    lmean = []
    for ln in wl:
        lengths = [0.5 * (ln.r[k] + ln.r[k + 1]) for k in range(nlayers)]
        lmean.append(sum(L * ep for L, ep in zip(lengths, ln.plastic_strain)) / sum(lengths))

    def centred(v):
        # the width-weighted mean over the lanes (a narrow lane counts by its width)
        m = math.fsum(wd * a for wd, a in zip(lane_w, v)) / math.fsum(lane_w)
        return [(a - m) * 1e5 for a in v]
    mech = [x['length_excess_i_units'] for x in lanes]
    after = {}
    for key, prof in (('plastic_i_units_outer_wraps', centred(outer)),
                      ('plastic_i_units_length_mean', centred(lmean)),
                      ('with_mechanical_profile', [a + b for a, b in zip(
                          centred([m * 1e-5 for m in mech]), centred(lmean))])):
        entry = {'i_units': prof}
        try:
            fl = ss.flatness_from_elongation(zc, [1e-5 * v for v in prof], youngs_modulus_pa=E,
                                             poisson_ratio=STRIP_POISSON_RATIO, thickness_m=h0,
                                             mean_tension_pa=0.0, yield_stress_pa=sy)
            entry.update(status=fl['status'], released_status=fl['released_status'],
                         bands=_bands(fl['bands']))
        except ValueError as exc:
            entry['flatness_error'] = str(exc)
        after[key] = entry
    after['basis'] = ('plastic hoop strain of the laps (mean removed), on the lane centres; the '
                      'mechanical profile is the lane mean of i_units_linear_feedback; no creep')
    # beside the linear criterion
    beside = []
    targets = []
    for r in shape.get('ridges') or []:
        if isinstance(r.get('coil'), dict):
            targets.append(('incoming ridge', r['position_m'], r['coil']))
    bands = ((st or {}).get('levels') or {}).get('with_feedback', {}).get('bands') or [] \
        if has_steady else []
    if bands:
        big = max(bands, key=lambda b: abs(b['peak_i_units']))
        j = min(range(n), key=lambda k: abs(lanes[k]['centre_m'] - big['peak_position_m']))
        dh_lane = lanes[j]['thickness_m'] - h_mean
        try:
            lin = _coil_buildup(case, coil, abs(dh_lane), h0)
        except ValueError:
            lin = None
        targets.append(('largest model band', big['peak_position_m'], lin))
    for label, pos, lin in targets:
        j = min(range(n), key=lambda k: abs(lanes[k]['centre_m'] - pos))
        pl = per_lane[j]
        lane_state = {'YIELDS': 'YIELDS', 'DOES_NOT_YIELD': 'ELASTIC'}.get(pl['verdict'],
                                                                          pl['verdict'])
        row = {'source': label, 'position_m': pos, 'lane_centre_m': lanes[j]['centre_m'],
               'lane_model_state': lane_state,
               'effective_compaction_factor': pl['effective_compaction_factor'],
               'linear_status': None if lin is None else lin['status'],
               'linear_critical_ridge_height_m': None if lin is None else lin[
                   'critical_ridge_height_at_outer_radius_m'],
               'linear_compaction_factor': None if lin is None else lin['compaction_factor']}
        if lin is not None:
            lin_yields = lin['status'] == 'RIDGE_YIELDS_STRIP'
            row['linear_yields'] = lin_yields
            if lane_state not in ('YIELDS', 'ELASTIC'):
                row['agrees'] = None
                row['note'] = (f'the lane model is {CW_VERDICT_WORDS[lane_state]}; the tally '
                               'uses the linear criterion')
            else:
                row['agrees'] = lin_yields == (lane_state == 'YIELDS')
            if row['agrees'] is False:
                row['note'] = (f'the lane model says {lane_state.lower()}, the linear criterion '
                               f'says {str(lin["status"]).lower().replace("_", " ")}; the tally '
                               'uses the linear criterion')
                if CW_FLAG_DISAGREES not in flags:
                    flags.append(CW_FLAG_DISAGREES)
        beside.append(row)
    extra = {}
    # the coil's mean air gap: weighted by lane width x lap length (the area of each layer of
    # each lane), so neither the lane grid nor the layer count changes it
    gw, gs = [], []
    for x, ln in zip(lanes, wl):
        for k, g in enumerate(ln.gap_under_pressure_m()):
            gw.append(x['width_m'] * 0.5 * (ln.r[k] + ln.r[k + 1]))
            gs.append(g)
    extra['mean_air_gap_under_pressure_m'] = (math.fsum(a * b for a, b in zip(gw, gs))
                                              / math.fsum(gw)) if gs else 0.0
    extra['air_mode'] = run_mode
    if capped and CW_FLAG_CAPPED not in flags:
        flags.append(CW_FLAG_CAPPED)
    if nip is not None:
        extra['nip'] = nip
    if nip_film is not None:                    # issue 95: written only with a roll diameter
        extra['nip_film'] = nip_film
        if run_mode == 'entrained_film' and nip_film.get('used'):
            extra['air_film_source'] = 'nip_formula'
            for f in [CW_FLAG_NIP_FILM] + ([CW_FLAG_NIP_OUTSIDE]
                                           if nip_film['outside_source_range'] else []):
                if f not in flags:
                    flags.append(f)
    # supplementary estimates: each one's failure is its own block's status, never the
    # winding result's
    if cw.get('air') is not None or cw.get('ironing_roll') is not None:
        try:
            extra['air_entrainment'] = _cw_air_entrainment(coil, h0, u_exit, visc,
                                                           nip is not None)
            f1 = extra['air_entrainment'].get('film_at_outer_radius_m')
            if f1 is not None and f1 > h0 and CW_FLAG_FILM_THICK not in flags:
                flags.append(CW_FLAG_FILM_THICK)
        except SECTION_ERRORS as exc:
            extra['air_entrainment'] = failed('air_entrainment', exc)
    try:
        _cw_deflector(case, w, cw, h0, u_exit, visc, extra)
    except SECTION_ERRORS as exc:
        extra['deflector_roll'] = failed('deflector_roll', exc)
    if published:
        extra['stack_law'] = stack_law
    return dict(base, status=CW_STATUS, radius_m=mean_r, wound_on_tension_pa=wound,
                hoop_stress_pa=hoop, pressure_pa=press, plastic_strain=plast,
                per_lane=per_lane, after_unwinding=after, beside_linear_criterion=beside,
                allocation_sensitivity=allocation_sensitivity, **extra, flags=flags)


def _cw_stack_law(law, origin, wound_lanes, exit_thickness_m):
    """SPEC29 package 5: the published stack law as used, with the pressures the coil reaches
    against the law's measured range and the gauge against its band. The peak pressure decides
    "outside" (the outermost laps of every coil are below the range; their share is given)."""
    from . import wound_roll as wr
    rec = wr.published_law_record(law['name'])
    lo, hi = rec['pressure_range_pa']
    peak = max(max(-v for v in ln.radial_stress) for ln in wound_lanes)
    below = total = 0.0
    for ln in wound_lanes:
        for k in range(len(ln.wound_on)):
            length = 0.5 * (ln.r[k] + ln.r[k + 1])
            p = -0.5 * (ln.radial_stress[k] + ln.radial_stress[k + 1])
            total += length
            below += length if p < lo else 0.0
    g_lo, g_hi = wr.PUBLISHED_LAW_GAUGE_BAND_M
    outside = peak > hi or peak < lo
    other_gauge = not g_lo - 1e-12 <= exit_thickness_m <= g_hi + 1e-12
    flags = []
    if outside:
        flags.append(wr.FLAG_STACK_OUTSIDE_PRESSURES)
    if other_gauge:
        flags.append(wr.FLAG_STACK_OTHER_GAUGE)
    words = [f'Stack law: {rec["name"]} ({CW_LAW_ORIGIN_WORDS[origin]}); {rec["mark"]}.',
             f'Peak pressure in the coil {peak / 1e6:.3g} MPa '
             + ('(inside' if not outside else '(outside') + ' the measured 0.4 to 3.8 MPa); '
             f'{below / total:.0%} of the wound length lies below 0.4 MPa ({CW_BELOW_RANGE_WORDS}).']
    if other_gauge:
        words.append(f'The strip is {exit_thickness_m * 1e6:.3g} µm, outside the 9 to 20 µm '
                     'band around the measured 13 µm: ' + rec['other_gauges'] + '.')
    return {'law': rec, 'origin': origin, 'origin_words': CW_LAW_ORIGIN_WORDS[origin],
            'gauge_band_m': list(wr.PUBLISHED_LAW_GAUGE_BAND_M),
            'strip_exit_gauge_m': exit_thickness_m, 'other_gauge': other_gauge,
            'peak_pressure_pa': peak, 'outside_measured_pressures': outside,
            'wound_length_share_below_range': below / total,
            'flags': flags, 'flag_sentences': {f: wr.STACK_LAW_FLAGS[f]
                                               for f in [wr.FLAG_STACK_PUBLISHED] + flags},
            'sentence': ' '.join(words)}


def _cw_air_entrainment(coil, h0, u_exit, visc, with_nip):
    """The foil-bearing air film where the strip wraps the coil. The film is set by the WEB
    tension at the wrap (the baseline winding tension): an ironing roll adds its traction at
    the nip, after the wrap, and presses air out there. With no web tension the foil-bearing
    estimate does not apply (the strip is not pulled onto the coil at the wrap)."""
    from . import wound_roll as wr
    t_web = coil['winding_tension_pa']
    basis = ('foil-bearing film h0 = C*R*(6*mu*U/T)^(2/3) with T the web tension at the wrap '
             '(the baseline winding tension; an ironing roll adds its traction at the nip, '
             'after the wrap) [D, re-derived in SPEC19; SS-S58 EX/AB]')
    if not t_web > 0:
        return {'status': 'NOT_ASSESSABLE', 'not_supplied': False,
                'reason': ('no web tension at the wrap (coil.winding_tension_pa is zero'
                           + ('; the ironing roll alone presses the strip on' if with_nip
                              else '') + '): the foil-bearing film estimate does not apply'),
                'tension_used_pa': 0.0, 'basis': basis, 'note': CW_AIR_NOTE}
    ri, ro = coil['inner_radius_m'], coil['outer_radius_m']
    f0 = wr.entrained_air_film_m(ri, 2 * u_exit, t_web * h0, visc)
    f1 = wr.entrained_air_film_m(ro, 2 * u_exit, t_web * h0, visc)
    return {'film_at_core_m': f0, 'film_at_outer_radius_m': f1,
            'film_over_strip_thickness': [f0 / h0, f1 / h0],
            'surface_speed_sum_m_s': 2 * u_exit, 'viscosity_pa_s': visc,
            'tension_used_pa': t_web,
            'tension_basis': 'the web tension at the wrap (baseline winding tension)',
            'basis': basis, 'note': CW_AIR_NOTE}


def _cw_deflector(case, w, cw, h0, u_exit, visc, extra):
    from . import wound_roll as wr
    dr = w.get('deflector_roll_radius_m')
    if dr is not None and (cw.get('air') is not None or cw.get('ironing_roll') is not None):
        t_exit = case['pass']['exit_tension_pa'] * h0
        film = wr.entrained_air_film_m(dr, 2 * u_exit, max(t_exit, 1.0), visc)
        sf = (case.get('tribology') or {}).get('surface_finish') or {}
        rq_s, rq_d = sf.get('strip_roughness_rq_m'), w.get('deflector_roll_roughness_rq_m')
        block = {'radius_m': dr, 'film_m': film, 'note': CW_AIR_NOTE}
        if rq_s is not None and rq_d is not None:
            ratio = film / math.hypot(rq_s, rq_d)
            block.update(film_over_combined_roughness=ratio,
                         traction='LIKELY_LOST' if ratio > 3 else 'KEPT',
                         traction_basis='traction is lost when the film exceeds about three '
                                        'times the combined roughness [SS-S58 EX/AB]')
        else:
            block['traction'] = 'NOT_ASSESSABLE'
            block['traction_reason'] = ('needs tribology.surface_finish.strip_roughness_rq_m '
                                        'and width_model.deflector_roll_roughness_rq_m')
        extra['deflector_roll'] = block


FAULT_COIL_LAW_WORDS = ('the coil reaches a pressure where the stiffness of the foil stack is not '
                        'known; choose it under "The coil" in "Your mill"')


def coil_beside_fault(case):
    """Issue 95 (rank 6): what the winding model gives for a badly wound coil without the band
    model: ``{'winding', 'air'}`` of a validated case.

    ``winding`` (None without ``width_model.coil_winding``): ``coil_winding_section`` itself,
    with the strip even across the width (the entered thickness profile when the case has one)
    where the band run would take the computed exit profile: per air case whether laps are in
    hoop compression and over which coil radii. ``air`` (None without ``width_model.coil``): the
    film past the ironing roll from the published nip formula, else the full entrained film as
    the upper of two bounds."""
    w = case.get('width_model')
    coil = w.get('coil') if isinstance(w, dict) else None
    if not coil:
        return {'winding': None, 'air': None}
    from . import wound_roll as wr
    cw = w.get('coil_winding')
    h0, u = case['pass']['exit_thickness_m'], case['pass']['exit_speed_m_s']
    width = case['pass']['width_m']
    winding, nip = None, None
    if cw is not None:
        even = dict(cw)
        if cw['thickness_profile'] is None:      # lanes all alike: a few wide ones do
            even.update(thickness_profile={'positions_m': [0.0, width / 2, width],
                                           'thickness_deviation_m': [0.0, 0.0, 0.0]},
                        lane_width_m=0.5)
        mode = _cw_air_mode(cw)
        cases, bad = [], None
        for m in (('none', 'entrained_film') if mode == 'both' else (mode,)):
            try:
                sec = coil_winding_section(case, dict(w, coil_winding=even), {}, width / 2, width,
                                           _air=m)
            except SECTION_ERRORS as exc:
                sec = failed('coil_winding', exc)
            nip = sec.get('nip_film') or nip
            if sec.get('status') != CW_STATUS:
                bad = bad or sec
                continue
            low = [min(v) for v in zip(*sec['hoop_stress_pa'])]
            pressed = [r for r, v in zip(sec['radius_m'], low) if v < 0]
            hoop = CW_FLAG_HOOP in sec['flags']
            cases.append({
                'air': 'none' if m == 'none' else 'nip' if sec.get('air_film_source') else 'all',
                'inner_laps_in_hoop_compression': hoop,
                'min_hoop_stress_pa': min(x['min_hoop_stress_pa'] for x in sec['per_lane']),
                # over the sampled radii; None when only a lap between two samples is pressed
                'from_radius_m': min(pressed, default=None),
                'to_radius_m': max(pressed, default=None)})
        if cases:
            winding = {'status': 'COMPUTED', 'cases': cases, 'provenance': cw['provenance'],
                       'strip': ('the entered thickness profile' if cw['thickness_profile']
                                 is not None else 'even across the width')}
        else:
            law = isinstance(bad.get('stack_law'), dict)
            winding = {'status': 'NOT_ASSESSABLE', 'cases': [], 'reason': bad.get('reason')
                       or bad.get('error'), 'words': FAULT_COIL_LAW_WORDS if law else ''}
    air = None
    if nip and nip.get('used'):
        air = {'kind': 'nip_formula', 'film_at_core_m': nip['film_at_core_m'],
               'film_at_outer_radius_m': nip['film_at_outer_radius_m'],
               'outside_source_range': nip['outside_source_range'], 'exit_thickness_m': h0,
               'source': nip['source']}
    else:
        visc = ((cw or {}).get('air') or {}).get('viscosity_pa_s') or wr.AIR_VISCOSITY_PA_S
        try:
            full = _cw_air_entrainment(coil, h0, u, visc, bool((cw or {}).get('ironing_roll')))
        except SECTION_ERRORS as exc:
            full = failed('air_entrainment', exc)
        if full.get('film_at_core_m') is not None:
            air = {'kind': 'bounds', 'film_at_core_m': full['film_at_core_m'],
                   'film_at_outer_radius_m': full['film_at_outer_radius_m'],
                   'exit_thickness_m': h0}
    return {'winding': winding, 'air': air}


LAP_PRESSURE_PROV = ('no build-up entered: even tension, rigid core and the one published stack '
                     'stiffness')


def laps_beside_fault(case):
    """Issue 101: the pressure between the laps of the wound coil, for the rows on laps that
    stick, from ``coil_winding_section`` alone (no band section), of a validated case. Without an
    entered build-up (``width_model.coil_winding``) the published stack law is taken where the
    section takes it as its default (9 to 20 µm, inside its measured pressures). None without a
    coil or without a law for this gauge; ``{'status', 'words'}`` when the section gives no
    result. ``slip_friction``: the friction between two laps below which the winding torque alone
    can turn them on each other, ``w*h*R/(2*pi*r^2*p(r))`` per unit width (arithmetic on the
    computed pressure), over the inner three quarters of the build-up: the outermost laps carry
    little pressure in every coil."""
    w = case.get('width_model')
    coil = w.get('coil') if isinstance(w, dict) else None
    if not coil:
        return None
    from . import wound_roll as wr
    p_, h0 = case['pass'], case['pass']['exit_thickness_m']
    width, cw = p_['width_m'], w.get('coil_winding')
    entered = cw is not None
    if not entered:
        try:
            cw = validate_coil_winding({'provenance': LAP_PRESSURE_PROV}, coil, h0)
        except ValueError:
            return {'status': 'NO_STACK_LAW', 'words': LAP_LAW_WORDS.format(
                lo=f'{wr.PUBLISHED_LAW_GAUGE_BAND_M[0] * 1e6:.3g}',
                hi=f'{wr.PUBLISHED_LAW_GAUGE_BAND_M[1] * 1e6:.3g}'),
                'words_short': LAP_LAW_SHORT.format(
                    lo=f'{wr.PUBLISHED_LAW_GAUGE_BAND_M[0] * 1e6:.3g}',
                    hi=f'{wr.PUBLISHED_LAW_GAUGE_BAND_M[1] * 1e6:.3g}')}
    lanes = cw['thickness_profile'] is not None
    if not lanes:
        cw = dict(cw, thickness_profile={'positions_m': [0.0, width / 2, width],
                                         'thickness_deviation_m': [0.0, 0.0, 0.0]},
                  lane_width_m=0.5)
    try:                                   # no air between the laps: the higher pressure
        sec = coil_winding_section(case, dict(w, coil_winding=cw), {}, width / 2, width,
                                   _air='none')
    except SECTION_ERRORS as exc:
        sec = failed('coil_winding', exc)
    if sec.get('status') != CW_STATUS:
        law = isinstance(sec.get('stack_law'), dict)
        return {'status': 'NOT_ASSESSABLE', 'words': FAULT_COIL_LAW_WORDS if law else '',
                'reason': sec.get('reason') or sec.get('error')}
    radii, press = sec['radius_m'], sec['pressure_pa']
    lw = [x['width_m'] for x in sec['lanes']]
    mean = [math.fsum(a * b for a, b in zip(lw, col)) / math.fsum(lw) for col in zip(*press)]
    r0, r1 = coil['inner_radius_m'], coil['outer_radius_m']
    mid = min(range(len(radii)), key=lambda k: abs(radii[k] - 0.5 * (r0 + r1)))
    out = {'status': 'COMPUTED', 'entered': entered, 'body_pressure_pa': mean[mid],
           'body_radius_m': radii[mid], 'core_pressure_pa': mean[0], 'core_radius_m': radii[0],
           'yield_stress_pa': case['material']['yield_stress_pa'],
           'published_law': sec['radial_law']['kind'] == 'published'}
    if lanes:
        k = max(range(len(press)), key=lambda j: press[j][mid])
        out.update(lane_pressure_pa=press[k][mid], lane_centre_m=sec['lanes'][k]['centre_m'])
    torque = coil['winding_tension_pa'] * h0 * r1              # per unit width, at the full coil
    need = [torque / (2 * math.pi * r * r * p) for r, p in zip(radii, mean)
            if p > 0 and r <= r0 + 0.75 * (r1 - r0)]
    out['slip_friction'] = max(need) if need else None
    fin = (case.get('tribology') or {}).get('surface_finish') or {}
    rq = fin.get('strip_roughness_rq_m')
    out['combined_roughness_m'] = None if not rq else math.sqrt(2.0) * rq
    return out


LAP_LAW_WORDS = ('The published coil data covers {lo} to {hi} µm: if the coil with the fault is in that '
                 'range, enter its gauge in step 2 to see the pressure between the laps.')
LAP_LAW_SHORT = ('The published coil data covers {lo} to {hi} µm: if your coil is in that range, '
                 'enter its gauge to see the lap pressure.')


def spans_beside_fault(case):
    """Issue 95 (rank 8): the trough check of the two free spans for wrinkles, without the band
    model: ``_troughs`` itself (it needs no roll gap) on a validated case, ``{'entry_span',
    'exit_span'}``; None without the width inputs."""
    w = case.get('width_model')
    if not isinstance(w, dict):
        return None
    try:
        return _troughs(case, w, case['observation'])
    except SECTION_ERRORS:
        return None


def wr_poisson():
    """Hoop-radial Poisson ratio of the stack (the strip's, as the shape chain)."""
    return STRIP_POISSON_RATIO


# ======================================== coil temperature (SPEC19 package 11, A8; I8 in part)
CT_KEYS = ('surface_htc_w_m2k', 'ambient_temperature_k', 'strip_conductivity_w_mk', 'gap_medium',
           'interlayer_gap_m', 'hold_times_s', 'provenance')
CT_STATUS = 'UNVALIDATED_COIL_COOLING_ESTIMATE'
CT_FLAG_UPPER = 'COIL_WINDING_TEMPERATURE_TAKEN_AS_STRIP_EXIT_UPPER_BOUND'
CT_REGIME_WORDS = {
    'cooling': 'the coil is hotter than its surroundings and cools down',
    'warming': 'the coil is colder than its surroundings and warms up',
    'at_ambient': 'the coil is already at the surrounding temperature and stays there'}
CT_WARMING_WORDS = ('the coil is colder than its surroundings and warms up toward {ta:.5g} K: '
                    'a time to fall below a limit does not apply')
CT_AT_AMBIENT_WORDS = ('the coil is already at the surrounding temperature: it neither cools '
                       'nor warms, so a time to fall below a limit does not apply')
CT_FLAG_STRESS = 'COIL_COOLING_STRESS_REACHES_YIELD'
CT_TOP_FLAGS = (CT_FLAG_UPPER, CT_FLAG_STRESS)
CT_DEFAULT_HOLD_TIMES_S = (3600.0, 14400.0, 86400.0)
CT_LIMITATIONS = (
    'The temperature at winding is the modelled strip exit temperature of the case pass: an '
    'upper bound (no loss between the roll gap and the coil).',
    'No heat from the next laps while winding; no radiation beyond the surface coefficient; a '
    'uniform gap between laps; the coil starts uniformly hot (per lane differences only for the '
    'stress estimate).',
    'No creep of the hoop stress and no recovery of the foil properties at coil temperature '
    '(A8 stress part and B7 are Phase 3).',
    'The surface coefficient, the ambient temperature, the strip conductivity and the gap are '
    'inputs; the radial conductivity rests on the gap and its medium.',
)


def validate_coil_thermal(ct, coil_winding):
    if ct is None:
        return None
    where = 'width_model.coil_thermal'
    if not isinstance(ct, dict):
        raise ValueError(f'{where} must be a JSON object or null')
    keys(where, ct, ('surface_htc_w_m2k', 'ambient_temperature_k', 'strip_conductivity_w_mk',
                     'gap_medium', 'provenance'), ('interlayer_gap_m', 'hold_times_s'))
    out = {'surface_htc_w_m2k': num(f'{where}.surface_htc_w_m2k', ct['surface_htc_w_m2k'],
                                    positive=True, hi=500.0),
           'ambient_temperature_k': num(f'{where}.ambient_temperature_k',
                                        ct['ambient_temperature_k'], lo=250.0, hi=400.0),
           'strip_conductivity_w_mk': num(f'{where}.strip_conductivity_w_mk',
                                          ct['strip_conductivity_w_mk'], lo=50.0, hi=300.0)}
    if ct['gap_medium'] not in ('oil', 'air'):
        raise ValueError(f'{where}.gap_medium must be "oil" or "air"')
    out['gap_medium'] = ct['gap_medium']
    prov = ct['provenance']
    if not isinstance(prov, str) or not prov.strip():
        raise ValueError(f'{where}.provenance must be a nonempty text')
    out['provenance'] = prov
    g = ct.get('interlayer_gap_m')
    if g is None:
        air = None if coil_winding is None else _cw_air_mode(coil_winding)
        if air not in ('entrained_film', 'both') and not (coil_winding or {}).get('air_gap_m'):
            raise ValueError(f'{where}.interlayer_gap_m is required unless width_model.'
                             'coil_winding runs with air (its mean gap under pressure is used)')
        out['interlayer_gap_m'] = None
    else:
        out['interlayer_gap_m'] = num(f'{where}.interlayer_gap_m', g, positive=True, hi=1e-4)
    ht = ct.get('hold_times_s')
    if ht is None:
        ht = list(CT_DEFAULT_HOLD_TIMES_S)
    else:
        ht = num_list(f'{where}.hold_times_s', ht, positive=True, hi=1e7)
        if not 1 <= len(ht) <= 8 or any(b <= a for a, b in zip(ht, ht[1:])):
            raise ValueError(f'{where}.hold_times_s needs 1-8 increasing values')
    out['hold_times_s'] = ht
    return out


def coil_cooling_fractions(case, h, times_s, gap_m):
    """The coil cooling of ``coil_temperature_section`` for a coil wound at gauge ``h`` with the
    lap gap ``gap_m`` (SPEC30 package 6: the ONE call, shared with ``between_passes``): the gap
    conductivity and its basis, the radial and axial conductivities, the heat capacity per
    volume and ``wound_roll.coil_cooling`` after each of ``times_s`` (fractions of the excess
    over the surroundings), with the case's coil radii, width and coil cooling inputs."""
    from . import wound_roll as wr
    from . import bite_tribology as bt
    w = case['width_model']
    ct, coil, gap = w['coil_thermal'], w['coil'], gap_m
    if ct['gap_medium'] == 'oil':
        trib = case.get('tribology') or {}
        lub = trib.get('lubricant') or {}
        k_g = (lub.get('conductivity_w_mk') if lub.get('conductivity_w_mk') is not None
               else bt.DEFAULT_OIL_CONDUCTIVITY_W_MK)
        kg_basis = ('tribology.lubricant.conductivity_w_mk' if lub.get('conductivity_w_mk')
                    is not None else 'default oil conductivity 0.13 W/mK [M]')
    else:
        k_g, kg_basis = wr.AIR_CONDUCTIVITY_W_MK, 'air 0.026 W/mK [M]'
    ks = ct['strip_conductivity_w_mk']
    kr = wr.radial_conductivity_w_mk(h, gap, ks, k_g)
    kz = wr.axial_conductivity_w_mk(h, gap, ks)
    rc = bt.ALUMINIUM_VOLUMETRIC_HEAT_CAPACITY_J_M3K * h / (h + gap)
    cool = wr.coil_cooling(inner_radius_m=coil['inner_radius_m'],
                           outer_radius_m=coil['outer_radius_m'], width_m=case['pass']['width_m'],
                           surface_htc_w_m2k=ct['surface_htc_w_m2k'], k_radial_w_mk=kr,
                           k_axial_w_mk=kz, rho_c_j_m3k=rc, hold_times_s=times_s)
    return {'k_gap_w_mk': k_g, 'k_gap_basis': kg_basis, 'k_radial_w_mk': kr,
            'k_axial_w_mk': kz, 'rho_c_j_m3k': rc, 'cooling': cool}


def coil_temperature_section(case, result):
    """SPEC19 package 11: cooling of the coil from the winding temperature (an upper bound),
    against the published coil limits; never evidence. Called after thermal_check."""
    from . import wound_roll as wr
    from . import bite_tribology as bt
    from . import band_products as bpr
    w = case.get('width_model') or {}
    ct = w.get('coil_thermal')
    if ct is None:
        return not_supplied('width_model.coil_thermal is null or absent')
    coil = w.get('coil')
    if coil is None:
        return not_assessable('needs width_model.coil (the coil radii)')
    proc = result.get('process') or {}
    op = ((proc.get('heating') or {}).get('operating') or {}) if isinstance(proc, dict) else {}
    t_wind = op.get('exit_temperature_k')
    if t_wind is None:
        return not_assessable('needs the modelled strip exit temperature of the case pass '
                              '(process.heating, which needs tribology and hardening)')
    width = result.get('width') or {}
    cws = width.get('coil_winding') if isinstance(width.get('coil_winding'), dict) else {}
    h = case['pass']['exit_thickness_m']
    gap = ct['interlayer_gap_m']
    gap_basis = 'supplied'
    if gap is None:
        gap = cws.get('mean_air_gap_under_pressure_m') or (
            ((cws.get('air_cases') or {}).get('entrained_film') or {}).get(
                'mean_air_gap_under_pressure_m'))
        nip_used = bool((cws.get('nip_film') or {}).get('used'))      # issue 95
        gap_basis = ('the mean air gap under pressure of width.coil_winding'
                     + ('' if cws.get('mean_air_gap_under_pressure_m') else
                        ' (its upper air case: the air past the nip from a published formula)'
                        if nip_used else ' (its entrained-film bound)'))
        if not gap:
            return not_assessable('no interlayer gap: width.coil_winding did not run with air')
    cf = coil_cooling_fractions(case, h, ct['hold_times_s'], gap)
    k_g, kg_basis, kr, kz, rc, cool = (cf[k] for k in (
        'k_gap_w_mk', 'k_gap_basis', 'k_radial_w_mk', 'k_axial_w_mk', 'rho_c_j_m3k', 'cooling'))
    ks = ct['strip_conductivity_w_mk']
    ta = ct['ambient_temperature_k']

    def temp(theta):
        return ta + theta * (t_wind - ta)
    # theta is the normalised excess over ambient (1 at winding, 0 at ambient): its largest
    # value is the hottest point only while the coil is hotter than its surroundings
    regime = ('cooling' if t_wind > ta else 'warming' if t_wind < ta else 'at_ambient')
    rows = [{'time_s': r['time_s'],
             'hottest_k': max(temp(r['hottest']), temp(r['coldest'])),
             'mean_k': temp(r['mean']),
             'outer_surface_mid_width_k': temp(r['outer_surface_mid_width']),
             'coldest_k': min(temp(r['hottest']), temp(r['coldest']))}
            for r in cool['rows']]
    flags = [CT_FLAG_UPPER]
    tc = result.get('thermal_check') if isinstance(result.get('thermal_check'), dict) else {}
    limit_rows = []
    if tc.get('battery_coil_limits_apply') and isinstance(tc.get('coil_limits_c'), dict):
        srcs = {'entering_final_pass': bpr.COIL_IN_FINAL_LIMIT,
                'leaving_final_pass': bpr.COIL_OUT_FINAL_LIMIT,
                'elongation_decay_above': bpr.COIL_OUT_FINAL_LIMIT_LOOSE}
        for key, lim_c in tc['coil_limits_c'].items():
            lim_k = lim_c + 273.15
            theta = (lim_k - ta) / (t_wind - ta) if t_wind != ta else None
            # the one rule for a published maximum (strict; shared with thermal_check and
            # recipe_checks): band_products.exceeds_published_maximum, in degrees Celsius
            above = bpr.exceeds_published_maximum(t_wind - 273.15, lim_c)
            tfall = (None if not above or theta is None or theta <= 0 else
                     wr.time_to_fall_below(cool['hottest_history'], theta))
            # the null time has two meanings: the coil never gets below a limit under the
            # surrounding temperature, or not within the longest hold time computed
            fall_status = ('BELOW_AT_WINDING' if not above else
                           'LIMIT_BELOW_AMBIENT' if theta is None or theta <= 0 else
                           'FOUND' if tfall is not None else 'NOT_REACHED_WITHIN_LONGEST_HOLD')
            fall_time = 0.0 if not above else tfall
            reason = None
            if regime != 'cooling':
                # the coil does not cool: "time to fall below" does not apply
                fall_status, fall_time = ('COIL_WARMS_NOT_COOLS' if regime == 'warming'
                                          else 'AT_AMBIENT_ALREADY'), None
                reason = (CT_WARMING_WORDS.format(ta=ta) if regime == 'warming' else
                          CT_AT_AMBIENT_WORDS)
            st = srcs.get(key)
            limit_rows.append({'limit': key, 'limit_k': lim_k,
                               'source': None if st is None else list(st.sources),
                               'at_winding': 'ABOVE' if above else 'BELOW',
                               'time_to_fall_below_s': fall_time,
                               'time_to_fall_below_status': fall_status,
                               'longest_hold_time_s': max(ct['hold_times_s']),
                               **({'reason': reason} if reason else {})})
    lane_stress, per_lane, mean_t = None, None, None
    ls = width.get('local_state') if isinstance(width.get('local_state'), dict) else {}
    lanes = cws.get('lanes') if cws else None
    if lanes and isinstance(ls.get('strip_exit_temperature_k'), list) and \
            isinstance(ls.get('z_m'), list):
        temps = []
        for x in lanes:
            a, b = x['centre_m'] - x['width_m'] / 2, x['centre_m'] + x['width_m'] / 2
            temps.append(_lane_mean(ls['z_m'], ls['strip_exit_temperature_k'], a, b))
        E = case['material']['youngs_modulus_pa']
        mean_t, dsig = lane_cooling_stress(lanes, temps, E)
        per_lane = [{'centre_m': x['centre_m'], 'winding_temperature_k': t}
                    for x, t in zip(lanes, temps)]
        lane_stress = []
        sy = case['material']['yield_stress_pa']
        for x, d, pl in zip(lanes, dsig, cws.get('per_lane') or []):
            final = None
            hs = cws.get('hoop_stress_pa')
            j = lanes.index(x)
            if pl.get('max_hoop_stress_pa') is not None:
                final = pl['max_hoop_stress_pa'] + d       # the largest over every layer
            elif hs:
                final = max(hs[j]) + d
            lane_stress.append({'centre_m': x['centre_m'], 'stress_change_pa': d,
                                'final_hoop_stress_with_cooling_pa': final})
            if final is not None and final >= sy and CT_FLAG_STRESS not in flags:
                flags.append(CT_FLAG_STRESS)
    out = {'status': CT_STATUS, 'provenance': ct['provenance'],
           'winding_temperature_k': t_wind,
           'winding_temperature_basis': ('process.heating.operating.exit_temperature_k: the '
                                         'modelled strip exit temperature of the case pass, an '
                                         'upper bound at winding'),
           'per_lane': per_lane,
           'conductivities': {'radial_w_mk': kr, 'axial_w_mk': kz, 'gap_m': gap,
                              'gap_basis': gap_basis, 'gap_medium': ct['gap_medium'],
                              'gap_conductivity_w_mk': k_g, 'gap_conductivity_basis': kg_basis,
                              'strip_conductivity_w_mk': ks, 'volumetric_heat_capacity_j_m3k': rc,
                              'basis': 'k_r = (h + g)/(h/k_s + g/k_g) (series), k_z = k_s*h/(h + '
                                       'g) (parallel), rho*c of aluminium times h/(h + g) [D, '
                                       'SPEC19; k_r << k_z: gap A8, TM-LA33 EX, TM-LA32 EX]'},
           'regime': regime, 'regime_words': CT_REGIME_WORDS[regime],
           'time_scales': cool['time_scales'], 'cooling': rows, 'limit_rows': limit_rows,
           'lane_stress_on_cooling_pa': lane_stress,
           'lane_reference_temperature_k': mean_t,
           'lane_reference_basis': ('mean of the lane temperatures weighted by lane width x '
                                    'thickness (the stress changes carry no net force)'),
           'basis': {'cooling': cool['method'] + ' (exact product for a uniform start, core side '
                                                 'adiabatic, convection on the outer surface and '
                                                 'both end faces) [D, classical]',
                     'lane_stress': ('d_sigma_j = E*alpha*(T_j - mean T): a hotter lane ends '
                                     'tighter; an upper bound (no radial relaxation, no creep)')},
           'flags': flags, 'limitations': list(CT_LIMITATIONS)}
    return out


def coil_temperature_beside_thermal_check(sec):
    """The rows added beside thermal_check's coil limits (its verdicts are not changed)."""
    return {'note': ('computed coil temperature beside the published coil limits; the verdicts '
                     'above compare the strip exit temperature and are unchanged'),
            'winding_temperature_k': sec['winding_temperature_k'],
            'limit_rows': sec['limit_rows'],
            'hottest_after_hold_k': [{'time_s': r['time_s'], 'hottest_k': r['hottest_k']}
                                     for r in sec['cooling']]}


# ======================================== width-coupling kernel (SPEC19 package 8, G3; X17)
WC_STATUS = 'SECOND_ESTIMATE_OF_THE_TENSION_FEEDBACK_NOT_VALIDATED'
WC_FLAG = 'WIDTH_COUPLING_KERNEL_REPORTED'
WC_FLAG_BELOW_HALF = 'KERNEL_FEEDBACK_BELOW_HALF_OF_POINTWISE'
WC_FLAG_SIGN = 'KERNEL_CLOSURES_DISAGREE_IN_SIGN'
WC_FLAG_UNDEFINED = 'KERNEL_STEADY_STATE_NOT_DEFINED'
WC_TOP_FLAGS = (WC_FLAG, WC_FLAG_BELOW_HALF, WC_FLAG_SIGN, WC_FLAG_UNDEFINED)
WC_USED_BY_EVIDENCE = ('the with-feedback level (pointwise exit-tension feedback): every band '
                       'state, onset, gauge-trend row, screen and evidence item uses it; the '
                       'kernel level is a second estimate beside it and enters no tally')
WC_LIMITATIONS = (
    'Linear, small perturbations of a uniform pass; half-infinite spans (a span shorter than '
    'about half a band wavelength is not covered).',
    'The lateral closure (how the strip is held at the roll gap) is an analyst choice [D]; the '
    'kernel level uses no_lateral_velocity; all three closures are printed, none is picked to '
    'agree with the pointwise value.',
    'Slip sensitivities of a constant-friction bite (at foil gauge the experimental mattress or '
    'the reduced half-space model); no roll stack, no closed gap, no lateral metal flow.',
    'Published mill models use the pointwise exit-tension feedback in this form [P3-IHI09 FT '
    'eq. 17; P3-OGA91 FT eq. 19, on entry and exit; P3-MAS83 FT flow chart]; none of them '
    'validates its size for a narrow band at foil gauge, and P3-ZHA23 [EX] names the '
    'assumption that the stress at the bite exit equals the far-field stress, which the kernel '
    'removes; this kernel is a re-derivation, not a validation, and it does not confirm the '
    'feedback at foil gauge.',
    'The three present levels, the band states, the friction screen, the local sources, the '
    'flatness loop, the step test and every evidence item still use the pointwise feedback.',
)
WC_MEANING = ('For bands the kernel is not wavenumber-dependent: it reduces to a factor on the '
              'tension feedback. A smaller feedback suppresses a band less, so with the kernel a '
              'band reads larger than with the full (pointwise) feedback; the rigid bound, the '
              'compliance-only level, the kernel level and the with-feedback level bracket the '
              'answer.')


WC_ENTRY_TENSION_NOTE = ('the pointwise feedback with the entry-tension term (P3-OGA91 eq. 19 '
                         'takes the same strain on both sides), beside the closures; the kernel '
                         'already contains the entry side (K5); nothing reads it')
WC_FLAG_SPAN = 'SPAN_SHORTER_THAN_DEVELOPMENT_LENGTH'
WC_TOP_FLAGS = WC_TOP_FLAGS + (WC_FLAG_SPAN,)
# [D, SPEC23 package 6: analyst choice; the kernel's own criterion of SPEC19 package 8] a span
# with kappa*L below this is shorter than the length over which the far-field stress develops
SPAN_DEVELOPMENT_KAPPA_L = 3.0           # [D, SPEC23: analyst choice]
SPAN_CHECK_BASIS = ('kappa*L = 2*pi/wavelength x span length for each span of the case (spans.'
                    'entry_span_length_m, spans.exit_span_length_m), for the wavelength of the '
                    'largest band (twice its half-peak width, as the development length) and for '
                    'the low-order shape (2 x strip width); below 3 the span is shorter than the '
                    'development length [D, SPEC23: analyst choice; the kernel\'s criterion of '
                    'SPEC19 package 8]. Finite spans are checked, not built: the boundary '
                    'condition at a roller was not derived (open point O10).')


def span_check(band_wavelength_m, sp, spans):
    """SPEC23 package 6 (finite spans, not built): ``kappa*L`` for each span and wavelength,
    with the flag ``SPAN_SHORTER_THAN_DEVELOPMENT_LENGTH`` below 3."""
    if not isinstance(spans, dict):
        return not_supplied('no spans given to the check')
    waves = [('largest_band', band_wavelength_m), ('low_order_shape', 2 * sp['strip_width_m'])]
    rows, flags = [], []
    for skey in ('entry_span_length_m', 'exit_span_length_m'):
        length = spans.get(skey)
        for wname, lam in waves:
            row = {'span': skey, 'span_length_m': length, 'wavelength': wname,
                   'wavelength_m': lam}
            if lam is None:
                row.update(status='NO_BAND', kappa_l=None)
            elif length is None:
                row.update(status='NO_SPAN_LENGTH', kappa_l=None)
            else:
                kl = 2 * math.pi / lam * length
                row['kappa_l'] = kl
                if kl < SPAN_DEVELOPMENT_KAPPA_L:
                    row['status'] = 'SHORTER_THAN_DEVELOPMENT_LENGTH'
                    if WC_FLAG_SPAN not in flags:
                        flags.append(WC_FLAG_SPAN)
                else:
                    row['status'] = 'HALF_INFINITE_SPAN_STANDS'
            rows.append(row)
    short = [r for r in rows if r['status'] == 'SHORTER_THAN_DEVELOPMENT_LENGTH']
    if short:
        sentence = ('At least one span is shorter than the length over which the stress across '
                    'the width develops (' + ', '.join(
                        f'{r["span"].replace("_length_m", "").replace("_", " ")} for the '
                        f'{r["wavelength"].replace("_", " ")}, kappa*L {r["kappa_l"]:.3g}'
                        for r in short) + '): the half-infinite span of the kernel does not '
                    'hold there, and a finite span is not built.')
    else:
        sentence = ('Every span is long against the wavelengths checked (kappa*L at least '
                    f'{SPAN_DEVELOPMENT_KAPPA_L:g}), so the half-infinite span of the kernel '
                    'stands.')
    return {'status': 'CHECKED', 'not_supplied': False, 'rows': rows,
            'criterion_kappa_l': SPAN_DEVELOPMENT_KAPPA_L, 'sentence': sentence,
            'basis': SPAN_CHECK_BASIS, 'flags': flags}


def _kernel(sp, closure):
    ki = sp['kernel_inputs']
    return ss.width_coupling_kernel(
        strip_stiffness_per_width_pa=sp['strip_stiffness_per_width_pa'],
        exit_tension_force_sensitivity_per_width_m=sp['exit_tension_force_sensitivity_per_width_m'],
        entry_tension_force_sensitivity_per_width_m=ki['entry_tension_force_sensitivity_per_width_m'],
        dslip_dexit_thickness_per_m=ki['dslip_dexit_thickness_per_m'],
        dslip_dexit_tension_per_pa=ki['dslip_dexit_tension_per_pa'],
        dslip_dentry_tension_per_pa=ki['dslip_dentry_tension_per_pa'],
        exit_thickness_m=sp['exit_thickness_m'],
        strip_youngs_modulus_pa=sp['strip_youngs_modulus_pa'],
        strip_poisson_ratio=sp['strip_poisson_ratio'], xi=sp['xi'], closure=closure)


def kernel_ratio(sp):
    """Kernel feedback / pointwise feedback with the kernel level's closure (None when not
    defined or without a derived bite)."""
    if sp is None or not sp.get('kernel_inputs'):
        return None
    try:
        k = _kernel(sp, ss.KERNEL_CLOSURE)
    except ValueError:
        return None
    return k['ratio_to_pointwise'] if k['defined'] else None


def _kernel_level(lv, sp, k):
    zs, drs, h = lv['z_m'], lv['local_radius_deviation_m'], sp['exit_thickness_m']
    tr = ss.transfer_radius_profile(
        zs, drs, bite_half_length_m=sp['bite_half_length_m'],
        strip_stiffness_per_width_pa=sp['strip_stiffness_per_width_pa'],
        roll_radius_m=sp['roll_radius_m'], n_rolls=sp['n_rolls'],
        roll_youngs_modulus_pa=sp['roll_youngs_modulus_pa'],
        roll_poisson_ratio=sp['roll_poisson_ratio'], feedback_stiffness_per_width_pa=k)
    exit_profile = [h + v for v in tr['local_thickness_change_m']]
    if min(exit_profile) <= 0:
        raise ValueError('the kernel level\'s thickness change reaches the exit gauge')
    el = ss.differential_elongation(zs, [h] * len(zs), exit_profile, xi=sp['xi'])
    fl = ss.flatness_from_elongation(
        zs, el['elongation'], youngs_modulus_pa=sp['strip_youngs_modulus_pa'],
        poisson_ratio=sp['strip_poisson_ratio'], thickness_m=h,
        mean_tension_pa=sp['mean_tension_pa'], yield_stress_pa=sp['yield_stress_pa'])
    peak = max(abs(fl['max_i_units']), abs(fl['min_i_units']))
    lin = lv.get('linear_feedback_peak_i_units')
    return {'closure': ss.KERNEL_CLOSURE, 'i_units': fl['i_units'], 'peak_i_units': peak,
            'bands': _bands(fl['bands']), 'status': fl['status'],
            'released_status': fl['released_status'],
            'peak_ratio_to_linear_feedback': (peak / abs(lin) if lin else None),
            'note': 'linear, no band-wise saturation (as the linear-feedback level)'}


# SPEC29 A12 fix 6: at foil gauge the two estimates of the tension feedback give the I-units of a
# band several times apart (9 times on the battery-foil example), and the point where the band
# goes slack lies between them.
FOIL_VERDICT_MAX_EXIT_M = 2e-4           # foil: up to 0.2 mm (EN 12258-1)
UNDECIDED_IN_MILL = 'UNDECIDED_IN_MILL'
UNDECIDED_FLAG = 'BAND_STATE_UNDECIDED_BETWEEN_TWO_ESTIMATES'
PLANT_ZONE_GAIN = {
    'source': 'Dohmae, Okamura (2012), Trans. SICE 48(4):193, doi 10.9746/sicetr.48.193',
    'exit_thickness_m': 1.5e-4, 'i_units_per_zone': 6.0,
    'note': 'one coolant zone at 1025 mm width and 160 m/min; the only plant value found; the '
            'on/off span may be twice this'}


def _overlapping(bands, x0, x1):
    hit = [b for b in bands if b['start_m'] <= x1 and b['end_m'] >= x0
           and b['sense'] == 'LOOSE_LONG']
    return max(hit, key=lambda b: abs(b['peak_i_units'])) if hit else None


def band_state_between_estimates(lv, wc, events, exit_thickness_m):
    """Whether the two estimates of the tension feedback agree on "hidden" or "buckled in the
    mill" for each loose band of the steady profile and each timed event (foil gauge only; None
    above it or without a second estimate). An event takes the second estimate's peak ratio of
    the steady profile (linear in the stripe height) [D]."""
    kl = (wc or {}).get('kernel_level') or {}
    if exit_thickness_m > FOIL_VERDICT_MAX_EXIT_M or not isinstance(lv, dict) or \
            'levels' not in lv or kl.get('bands') is None:
        return None
    first = lv['levels']['with_feedback']['bands']
    rows = []
    for b in first:
        if b['sense'] != 'LOOSE_LONG':
            continue
        o = _overlapping(kl['bands'], b['start_m'], b['end_m'])
        second = 'BELOW_REPORTING_THRESHOLD' if o is None else o['state']
        rows.append({'what': 'steady band', 'position_m': b['peak_position_m'],
                     'start_m': b['start_m'], 'end_m': b['end_m'],
                     'first_estimate_i_units': b['peak_i_units'],
                     'second_estimate_i_units': None if o is None else o['peak_i_units'],
                     'first_estimate_state': b['state'], 'second_estimate_state': second,
                     'agree': b['state'] == second})
    ratio = kl.get('peak_ratio_to_linear_feedback')
    for e in ((events or {}).get('events') or []) if ratio else []:
        a, t = e.get('peak_deviation_m'), e.get('manifest_threshold_m')
        s = e.get('peak_state_with_feedback')
        if not a or not t or s not in ('MANIFEST_BUCKLE', 'LATENT_UNDER_TENSION'):
            continue
        second = 'MANIFEST_BUCKLE' if abs(a) * ratio >= abs(t) else 'LATENT_UNDER_TENSION'
        rows.append({'what': 'event', 'label': e.get('label'),
                     'first_estimate_state': s, 'second_estimate_state': second,
                     'agree': s == second})
    if not rows:
        return None
    open_ = [r for r in rows if not r['agree']]
    out = {'status': 'UNDECIDED' if open_ else 'BOTH_ESTIMATES_AGREE', 'bands': rows,
           'plant_zone_gain': dict(PLANT_ZONE_GAIN)}
    if open_:
        out['sentence'] = (
            'Whether the band stays hidden under the strip tension or buckles in the mill is '
            'not decided at this thickness: the tool\'s two estimates of the tension effect '
            'disagree, and neither is checked on a foil mill. The ranking therefore leaves it '
            'out. A test decides: close one cooling zone for one to three minutes and '
            'read the flatness roll.')
    return out


def width_coupling_section(lv, sp, w=None, spans=None):
    """SPEC19 package 8: the width-coupling kernel, a second estimate of the tension feedback,
    BESIDE the present levels (always computed for a derived bite; nothing reads it). SPEC23
    package 6 adds the row ``pointwise_with_entry_tension`` and, with ``spans`` (the case's
    ``spans``), the ``span_check``."""
    if sp is None or not sp.get('kernel_inputs'):
        return not_assessable('needs the slip sensitivities of a derived case-pass bite '
                              '(supplied shape inputs carry none)')
    if not isinstance(lv, dict) or 'z_m' not in lv:
        return not_assessable('needs the steady flatness profile of the case pass')
    closures = [_kernel(sp, c) for c in ss.LATERAL_CLOSURES]
    main = closures[0]
    flags = [WC_FLAG]
    if main['defined'] and main['ratio_to_pointwise'] is not None and \
            main['ratio_to_pointwise'] < 0.5:
        flags.append(WC_FLAG_BELOW_HALF)
    signs = {(c['feedback_stiffness_per_width_pa'] or 0) > 0 for c in closures
             if c['feedback_stiffness_per_width_pa'] is not None}
    if len(signs) > 1:
        flags.append(WC_FLAG_SIGN)
    if not all(c['defined'] for c in closures):
        flags.append(WC_FLAG_UNDEFINED)
    if main['defined']:
        try:
            level = _kernel_level(lv, sp, main['feedback_stiffness_per_width_pa'])
        except ValueError as exc:
            level = {'status': 'NOT_DEFINED', 'reason': str(exc)}
    else:
        level = {'status': 'NOT_DEFINED', 'reason': main.get('reason')}
    bands = lv['levels']['with_feedback']['bands']
    big = max(bands, key=lambda b: abs(b['peak_i_units'])) if bands else None
    dev = {'wavelength_m': None, 'distance_to_95_percent_m': None,
           'fraction_at_shapemeter': None, 'shapemeter_distance_m': None}
    if big is not None:
        zz, iu = lv['z_m'], lv.get('i_units_linear_feedback') or lv['i_units_with_feedback']
        inside = [i for i, x in enumerate(zz) if big['start_m'] <= x <= big['end_m']]
        lam = None
        if inside:
            pk = max((iu[i] for i in inside), key=abs)
            half_idx = [i for i in inside if abs(iu[i]) >= 0.5 * abs(pk)]
            half = zz[half_idx[-1]] - zz[half_idx[0]] if half_idx else 0.0
            lam = 2 * half if half > 0 else None
        if lam:
            dev['wavelength_m'] = lam
            dev['wavelength_basis'] = ('twice the half-peak width of the largest band of the '
                                       'with-feedback level')
            dev['distance_to_95_percent_m'] = ss.distance_to_development(
                0.95, lam, sp['strip_poisson_ratio'])
            d = None
            for key in ('flatness_control', 'zone_step_test'):
                sec = (w or {}).get(key)
                if isinstance(sec, dict) and sec.get('shapemeter_distance_m') is not None:
                    d = sec['shapemeter_distance_m']
                    break
            if d is not None:
                dev['shapemeter_distance_m'] = d
                dev['fraction_at_shapemeter'] = ss.stress_development_fraction(
                    d, lam, sp['strip_poisson_ratio'])
    pt = main['pointwise_feedback_stiffness_per_width_pa']
    ratios = [c['ratio_to_pointwise'] for c in closures]
    words = ', '.join('not defined' if (r is None or not c['defined']) else f'{r:.2g}'
                      for r, c in zip(ratios, closures))
    finding = (f'An independent estimate of the tension feedback gives {words} of the value used '
               'by the standard levels (closures ' + ', '.join(ss.LATERAL_CLOSURES) + ').')
    if level.get('peak_i_units') is not None and lv.get('linear_feedback_peak_i_units'):
        finding += (f' With the first, the band would read {level["peak_i_units"]:.3g} '
                    f'I-units instead of {abs(lv["linear_feedback_peak_i_units"]):.3g} (linear, '
                    'no saturation).')
    try:
        et = ss.pointwise_feedback_with_entry_tension(
            sp['exit_tension_force_sensitivity_per_width_m'],
            sp['kernel_inputs']['entry_tension_force_sensitivity_per_width_m'],
            sp['exit_thickness_m'], sp['strip_youngs_modulus_pa'], sp['xi'])
        et_row = {k: et[k] for k in ('feedback_stiffness_per_width_pa', 'ratio_to_pointwise',
                                     'entry_tension_force_sensitivity_per_width_m', 'basis')}
        et_row.update(status='COMPUTED', note=WC_ENTRY_TENSION_NOTE)
    except ValueError as exc:
        et_row = {'status': 'NOT_DEFINED', 'reason': str(exc),
                  'feedback_stiffness_per_width_pa': None, 'ratio_to_pointwise': None}
    span = span_check(dev['wavelength_m'], sp, spans)
    flags += [f for f in span.get('flags', []) if f not in flags]
    return {'status': WC_STATUS, 'used_by_the_evidence': WC_USED_BY_EVIDENCE,
            'meaning': WC_MEANING, 'finding': finding, 'closures': closures,
            'pointwise_with_entry_tension': et_row, 'span_check': span,
            'pointwise': {'feedback_stiffness_per_width_pa': pt,
                          'effective_stiffness_over_strip_stiffness':
                              1 + pt / sp['strip_stiffness_per_width_pa']},
            'kernel_level': level, 'development': dev,
            'basis': {'kernel': ss.KERNEL_BASIS,
                      'closure_of_the_kernel_level': ss.KERNEL_CLOSURE + ' [D, SPEC19: analyst '
                                                     'choice]',
                      'development': '1 - (1 + c*kappa*x)*exp(-kappa*x), c = b/(kappa*a) of the '
                                     'closure, kappa = 2*pi/wavelength'},
            'flags': flags, 'limitations': list(WC_LIMITATIONS)}


# ======================================== lateral-flow filter (SPEC23 package 6, G3; option)
LF_STATUS = 'OPTION_LATERAL_FLOW_FILTER_NOT_VALIDATED'
LF_FLAG = 'LATERAL_FLOW_FILTER_REPORTED'
LF_TOP_FLAGS = (LF_FLAG,)
LF_WAVELENGTHS_M = (0.02, 0.05, 0.10, 0.30)   # the research's table (P3 1.3)
LF_USED_BY_EVIDENCE = ('nothing: the standard levels, every band state, onset, screen and '
                       'evidence item stay without the filter; it is reported beside them')
LF_READING = ('The published lateral-flow relation filters short wavelengths in the bite; with '
              'the tension feedback included its effect on a band is small, because the exit '
              'tension follows the length strain and the feedback is filtered with it.')
LF_LIMITATIONS = (
    'The relation is "ad hoc" in its source, written for steel (E 206 GPa there), attributed to '
    'Matsumoto et al. (not read) and unverified for aluminium foil; beta has no default here.',
    'Linear: no band-wise saturation; the arc of contact is the case bite\'s, the reduction the '
    'case pass\'s, the flow stress the case pass\'s mean flow stress.',
    'It does not settle which feedback level holds, nor the local stripe transfer spread.')


def _lf_params(case, sp, lf_in):
    p = case['pass']
    return {'beta': lf_in['beta'],
            'reduction': 1.0 - p['exit_thickness_m'] / p['entry_thickness_m'],
            'arc_m': 2.0 * sp['bite_half_length_m'],
            'flow_stress_pa': p['mean_flow_stress_pa'],
            'strip_modulus_pa': sp['strip_youngs_modulus_pa']}


def _lf_flatness(zs, tr, sp):
    h = sp['exit_thickness_m']
    exit_profile = [h + v for v in tr['local_thickness_change_m']]
    if min(exit_profile) <= 0:
        raise ValueError('the filtered thickness change reaches the exit gauge')
    el = ss.differential_elongation(zs, [h] * len(zs),
                                    [h + v for v in tr['length_strain_thickness_change_m']],
                                    xi=sp['xi'])
    return ss.flatness_from_elongation(
        zs, el['elongation'], youngs_modulus_pa=sp['strip_youngs_modulus_pa'],
        poisson_ratio=sp['strip_poisson_ratio'], thickness_m=h,
        mean_tension_pa=sp['mean_tension_pa'], yield_stress_pa=sp['yield_stress_pa'])


def _lf_level(fl, unfiltered_peak):
    peak = max(abs(fl['max_i_units']), abs(fl['min_i_units']))
    return {'status': fl['status'], 'released_status': fl['released_status'],
            'i_units': fl['i_units'], 'peak_i_units': peak, 'bands': _bands(fl['bands']),
            'unfiltered_peak_i_units': unfiltered_peak,
            'peak_ratio_to_unfiltered': (peak / abs(unfiltered_peak) if unfiltered_peak
                                         else None)}


def lateral_flow_section(case, w, lv, sp, wc):
    """SPEC23 package 6: ``width.shape.lateral_flow``. The linear-feedback level and the
    kernel level of the steady profile with the lateral-flow filter of P3-OGA91 eq. 18, their
    peaks against the unfiltered ones, and the single-cosine band ratios at the research's four
    wavelengths. ``NOT_SUPPLIED`` without ``width_model.lateral_flow``; nothing reads it."""
    lf_in = w.get('lateral_flow')
    if lf_in is None:
        return not_supplied('width_model.lateral_flow is null or absent')
    if sp is None or not isinstance(lv, dict) or 'z_m' not in lv:
        return not_assessable('needs the steady flatness profile of the case pass')
    try:
        lf = _lf_params(case, sp, lf_in)
        zs = lv['z_m']
        common = dict(bite_half_length_m=sp['bite_half_length_m'],
                      strip_stiffness_per_width_pa=sp['strip_stiffness_per_width_pa'],
                      roll_radius_m=sp['roll_radius_m'], n_rolls=sp['n_rolls'],
                      roll_youngs_modulus_pa=sp['roll_youngs_modulus_pa'],
                      roll_poisson_ratio=sp['roll_poisson_ratio'])
        tr = ss.transfer_radius_profile(
            zs, lv['local_radius_deviation_m'], **common, lateral_flow=lf,
            exit_tension_force_sensitivity_per_width_m=sp[
                'exit_tension_force_sensitivity_per_width_m'],
            exit_thickness_m=sp['exit_thickness_m'],
            strip_youngs_modulus_pa=sp['strip_youngs_modulus_pa'], xi=sp['xi'])
        linear = _lf_level(_lf_flatness(zs, tr, sp), lv.get('linear_feedback_peak_i_units'))
        linear['level'] = 'linear feedback (pointwise) with the filter'
        if linear['peak_ratio_to_unfiltered'] is None:      # SPEC24 package 5: key only then
            linear['peak_ratio_reason'] = (
                LF_FLAT_REASON if lv.get('linear_feedback_peak_i_units') is not None else
                'the linear feedback level without the filter has no peak to compare with')
    except (ValueError, ArithmeticError) as exc:
        return failed('shape.lateral_flow', exc)
    kernel, k_of_f = _lf_kernel(zs, lv, sp, lf, wc, common)
    rows = []
    for lam in LF_WAVELENGTHS_M:
        row = {'wavelength_m': lam}
        for name, k in (('no_feedback', 0.0),
                        ('kernel', k_of_f),
                        ('pointwise', linear_k(sp))):
            if k is None:
                row[name] = None
                continue
            try:
                r = ss.lateral_flow_cosine_ratio(
                    lam, bite_half_length_m=sp['bite_half_length_m'],
                    strip_stiffness_per_width_pa=sp['strip_stiffness_per_width_pa'],
                    lateral_flow=lf, feedback_stiffness_per_width_pa=k,
                    roll_youngs_modulus_pa=sp['roll_youngs_modulus_pa'],
                    roll_poisson_ratio=sp['roll_poisson_ratio'])
            except ValueError:
                row[name] = None
                row[name + '_status'] = 'NOT_DEFINED'
                continue
            row['filter'] = r['filter']
            row[name] = r['band_ratio']
        rows.append(row)
    pk, ratio = linear['peak_i_units'], linear['peak_ratio_to_unfiltered']
    finding = (f'With the lateral-flow filter (beta {lf["beta"]:.3g}) the band of the linear '
               f'feedback level reads {pk:.4g} I-units'
               + (f', {ratio:.4g} of the unfiltered value' if ratio is not None else '') + '.')
    if kernel.get('peak_ratio_to_unfiltered') is not None:
        finding += (f' At the kernel level it reads {kernel["peak_i_units"]:.4g} I-units, '
                    f'{kernel["peak_ratio_to_unfiltered"]:.4g} of the unfiltered value.')
    elif kernel.get('flatness_status') is not None:
        finding += ' At the kernel level there is no ratio: ' + kernel['reason'] + '.'
    else:
        finding += ' At the kernel level it is not formed: ' + kernel['reason'] + '.'
    r50 = [r for r in rows if r['wavelength_m'] == 0.05]
    if r50 and r50[0].get('pointwise') is not None:
        finding += (' For one 50 mm band the filter alone gives '
                    f'{r50[0]["no_feedback"]:.3g}; with the feedback the band keeps '
                    f'{r50[0]["pointwise"]:.3g} (pointwise)'
                    + (f' and {r50[0]["kernel"]:.3g} (kernel level)'
                       if r50[0].get('kernel') is not None else '') + ' of its height.')
    return {'status': LF_STATUS, 'not_supplied': False, 'provenance': lf_in['provenance'],
            'parameters': lf, 'used_by_the_evidence': LF_USED_BY_EVIDENCE,
            'how_to_read': LF_READING, 'finding': finding,
            'linear_feedback': linear, 'kernel_level': kernel,
            'single_cosine_band_ratio': rows,
            'single_cosine_note': ('band height with / without the filter for one cosine of the '
                                   'wavelength, per feedback level (no feedback, kernel called '
                                   'with xi*F, pointwise); the filter value is F'),
            'basis': {'filter': ss.LATERAL_FLOW_BASIS,
                      'kernel': 'width_coupling_kernel called with xi*F per component (the '
                                'kernel takes xi in K3 and K4, the length-strain relations) '
                                '[derived in SPEC23]',
                      'parameters': 'r = 1 - h/H of the case pass, l_d = the bite\'s arc of '
                                    'contact (2a), k_f = the case pass mean flow stress, E = the '
                                    'strip modulus'},
            'flags': [LF_FLAG], 'limitations': list(LF_LIMITATIONS)}


class _KernelUndefined(ValueError):
    """The kernel called with ``xi*F`` has no linear steady state (``Q + K <= 0``)."""


LF_FLAT_REASON = 'the steady profile is flat at this level, so there is no band to filter'
LF_KERNEL_F_FLOOR = 1e-9                 # the bisection's lower end (xi*F must be > 0)


def linear_k(sp):
    """The pointwise feedback stiffness of the shape chain, ``N_x'*E*xi/h``."""
    return ss._feedback(sp['exit_tension_force_sensitivity_per_width_m'],
                        sp['exit_thickness_m'], sp['strip_youngs_modulus_pa'], sp['xi'])[1]


def _lf_kernel(zs, lv, sp, lf, wc, common):
    """(kernel level with the filter, ``F -> K`` or None)."""
    if not sp.get('kernel_inputs'):
        return ({'status': 'NOT_DEFINED', 'reason': 'the kernel needs the slip sensitivities '
                 'of a derived case-pass bite'}, None)

    def defined(f):
        return _kernel(dict(sp, xi=sp['xi'] * f), ss.KERNEL_CLOSURE)['defined']

    def k_of_f(f):
        k = _kernel(dict(sp, xi=sp['xi'] * f), ss.KERNEL_CLOSURE)
        if not k['defined']:
            raise _KernelUndefined(f)
        return k['feedback_stiffness_per_width_pa']
    unf = ((wc or {}).get('kernel_level') or {}).get('peak_i_units')
    try:
        tr = ss.transfer_radius_profile(zs, lv['local_radius_deviation_m'], **common,
                                        lateral_flow=lf, feedback_stiffness_per_width_pa=k_of_f)
        out = _lf_level(_lf_flatness(zs, tr, sp), unf)
        out['level'] = 'kernel level with the filter (kernel called with xi*F)'
        if out['peak_ratio_to_unfiltered'] is None:
            # SPEC24 package 5 (section 0 item 6): no ratio without an unfiltered peak; the
            # status and reason say which null it is (L2); keys only then
            out['flatness_status'] = out['status']
            out['status'] = 'NOT_DEFINED'
            out['reason'] = (LF_FLAT_REASON if unf is not None else
                             'the kernel level without the filter has no peak to compare with')
        return out, k_of_f
    except _KernelUndefined:
        if not defined(1.0):
            return ({'status': 'NOT_DEFINED', 'unfiltered_peak_i_units': unf,
                     'reason': 'the kernel level itself has no linear steady state'}, k_of_f)
        # the filter value below which the kernel called with xi*F has no linear steady
        # state, by bisection (L3: the bracket is verified: defined at 1, not at lo)
        lo, hi = LF_KERNEL_F_FLOOR, 1.0
        if defined(lo):
            return ({'status': 'NOT_DEFINED', 'unfiltered_peak_i_units': unf,
                     'reason': 'the kernel called with xi*F had no linear steady state for '
                               'one component'}, k_of_f)
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            if defined(mid):
                hi = mid
            else:
                lo = mid
        f_c = hi
        lam_c = 2 * math.pi * lf['arc_m'] / math.sqrt(
            (1.0 / f_c - 1.0) * lf['flow_stress_pa']
            / (lf['beta'] * lf['strip_modulus_pa'] * lf['reduction']))
        return ({'status': 'OUTSIDE_THE_KERNELS_RANGE', 'unfiltered_peak_i_units': unf,
                 'filter_bound': f_c, 'wavelength_bound_m': lam_c,
                 'reason': (f'called with xi*F the kernel has no linear steady state for '
                            f'components shorter than {lam_c * 1e3:.3g} mm (filter below '
                            f'{f_c:.3g}), and the profile contains them; the kernel level '
                            'with the filter is not formed (no component is dropped)')},
                k_of_f)
    except ValueError as exc:
        return {'status': 'NOT_DEFINED', 'unfiltered_peak_i_units': unf,
                'reason': str(exc)}, k_of_f


# ======================================== buckling with a wavelength search (SPEC19 package 6, G4)
BUCKLING_MODELS = ('sine_mode', 'sine_mode_and_fe')
BF_STATUS = 'UNVALIDATED_LINEAR_BUCKLING_BESIDE_THE_SINE_MODE'
BF_FLAG_BESIDE = 'BUCKLING_FE_REPORTED_BESIDE_SINE_MODE'
BF_FLAG_MILL = 'BUCKLING_FE_IN_MILL_STATE_DIFFERS_FROM_SINE_MODE'
BF_FLAG_RELEASED = 'BUCKLING_FE_RELEASED_STATE_DIFFERS_FROM_SINE_MODE'
BF_FLAG_TABLE = 'DEAD_LOAD_KEEPS_REPORTED_BAND_FLAT_ON_TABLE'
BF_TOP_FLAGS = (BF_FLAG_BESIDE, BF_FLAG_MILL, BF_FLAG_RELEASED, BF_FLAG_TABLE)
BF_NOT_IN_TALLY = ('The wave heights, the saturated stress and the table states of this section '
                   'do NOT change any band state, onset, gauge-trend row, evidence item or score: '
                   'the tally uses the sine-mode states.')
BF_FLAT_ON_TABLE_NOTE = ('lies flat on a table under its own weight in this estimate; the length '
                         'difference is still there and may show when the sheet is hung, slit '
                         'or levelled')
RELEASED_SAMPLE_LENGTH_FACTOR = 1.0   # [D, analyst choice: a square sample] longest half-wave
BF_MAX_EVENTS = 4                     # events with a peak shape searched (run-time budget)
BF_USED_BY_EVIDENCE = ('the present (sine-mode) band states: state and '
                       'state_after_tension_release of width.shape; this section changes no '
                       'state, onset, gauge-trend row or score')
BF_LIMITATIONS = (
    'Linear bifurcation of a flat, infinitely long strip with free edges: critical load, '
    'wavelength and mode.',
    'Wave height (SPEC19 package 7): a one-mode Ritz estimate on the frozen critical mode with a '
    'fibre membrane model (no in-plane shear, no lateral stress), softer than a plate: an UPPER '
    'ESTIMATE, of the order of what that mode gives, not a height a person would measure on a '
    'sample. The saturated stress (stress of a buckled band clipped near minus its critical '
    'value) comes from the same estimate.',
    'On a table: a gravity criterion on a rigid flat table (one-sided dead load, not an elastic '
    'foundation), weightless mode shape at each wavelength, aluminium density 2700 kg/m3 from '
    'memory, no friction, adhesion or finite sample length.',
    'One mode per profile and state: the most critical one. When it buckles, other bands are '
    'not decided by this section.',
    'The stress profile is the modelled far-field profile of the case pass (linear exit-tension '
    'feedback, before the band-wise saturation), not a measured one; longitudinal stress only, '
    'no lateral stress, no shear; elastic.',
    'After release: tension zero and half-waves up to the strip width (a square sample, an '
    'analyst choice); no dead load and no finite sample length. The mode is nearly always at '
    'the longest half-wave searched (a whole-sheet mode).',
    'On the published local buckles (SS-V2, SS-V3) the half-wave is about twice the measured '
    'share of the buckle width (benchmarks SS-V2-WIDE-STRIP, SS-V3-WIDE-STRIP): not validated.',
)


def _bf_profile(prof):
    """Nodes on a >= ONSET_GRID_M grid (every n-th sample) and the residual stress."""
    z = prof['z_m']
    iu = prof['i_units_linear_feedback']
    step = max(1, int(math.ceil(ONSET_GRID_M / (z[1] - z[0]) - 1e-9))) if len(z) > 1 else 1
    while len(z[::step]) > 400:
        step += 1
    return z[::step], iu[::step]


def _bf_state(z, iu, sp, tension, longest, label):
    from . import strip_buckling as sb
    E = sp['strip_youngs_modulus_pa']
    s = [-E * 1e-5 * v for v in iu]
    spacing = min(b - a for a, b in zip(z, z[1:]))
    r = sb.critical_mode(z, s, thickness_m=sp['exit_thickness_m'], youngs_modulus_pa=E,
                         poisson_ratio=sp['strip_poisson_ratio'], mean_tension_pa=tension,
                         edges=('free', 'free'), half_wave_range_m=(4 * spacing, longest))
    out = {'support': SUPPORT_WORDS[label], 'mean_tension_pa': tension, 'status': r['status'],
           'critical_multiplier': r['critical_multiplier'], 'utilisation': r['utilisation'],
           'state': ('NO_COMPRESSION' if r['critical_multiplier'] is None else
                     'BUCKLES' if r['utilisation'] >= 1.0 else 'FLAT'),
           'half_wave_range_m': r['half_wave_range_m'], 'flags': r['flags'],
           'at_search_limit': r['at_search_limit']}
    if r['critical_multiplier'] is None:
        return out
    lam = r['critical_multiplier']
    i0 = min(range(len(s)), key=lambda i: s[i])
    out.update({
        'critical_profile_peak_loose_i_units': lam * max(iu),
        'critical_net_stress_at_most_compressed_fibre_pa': tension + lam * s[i0],
        'half_wavelength_m': r['half_wavelength_m'], 'wavelength_m': 2 * r['half_wavelength_m'],
        'mode_peak_position_m': r['mode_peak_position_m'],
        'mode_width_10_percent_m': r['mode_width_10_percent_m'],
        'mode_width_50_percent_m': r['mode_width_50_percent_m'],
        'half_wave_over_mode_width': r['half_wave_over_mode_width'],
        'mode_localisation': ('LOCAL' if r['mode_width_10_percent_m'] < 0.5 * (z[-1] - z[0])
                              else 'WHOLE_SHEET')})
    # SPEC19 package 7: one-mode Ritz amplitude and saturated stress (an upper estimate)
    pb = sb.post_buckling(z, s, r, thickness_m=sp['exit_thickness_m'], youngs_modulus_pa=E,
                          mean_tension_pa=tension)
    ip = max(range(len(iu)), key=lambda i: iu[i])
    whole = 'whole-sheet ' if out['mode_localisation'] == 'WHOLE_SHEET' else ''
    out['post_buckling'] = {
        'state': pb['state'], 'amplitude_m': pb['amplitude_m'],
        'peak_to_valley_m': pb['peak_to_valley_m'], 'wave_i_units': pb.get('wave_i_units'),
        'reading_at_profile_peak_i_units': pb['saturated_i_units'][ip],
        'linear_reading_at_profile_peak_i_units': iu[ip],
        'basis': pb['basis'],
        'wording': (f'a wave of the order of {pb["peak_to_valley_m"] * 1e3:.2g} mm peak to '
                    f'valley in the {whole}mode of half-wave {r["half_wavelength_m"] * 1e3:.3g} mm '
                    f'({out["support"]}); an upper estimate, not a measured height'
                    if pb['state'] == 'BUCKLED' else 'no wave: the profile is below its '
                    'critical state')}
    if label == 'in_mill' and pb['state'] == 'BUCKLED':
        out['post_buckling']['z_m'] = list(z)
        out['post_buckling']['saturated_i_units'] = pb['saturated_i_units']
        out['post_buckling']['saturated_stress_pa'] = pb['saturated_stress_pa']
    return out


SUPPORT_WORDS = {'in_mill': 'in the mill under the exit tension, free strip edges',
                 'after_release': 'hanging free after release, without tension or weight',
                 'on_table': 'lying on a rigid flat table under its own weight'}


def _bf_table(z, iu, sp):
    from . import strip_buckling as sb
    E = sp['strip_youngs_modulus_pa']
    s = [-E * 1e-5 * v for v in iu]
    d = sb.dead_load_lift(z, s, thickness_m=sp['exit_thickness_m'], youngs_modulus_pa=E,
                          poisson_ratio=sp['strip_poisson_ratio'],
                          density_kg_m3=sp.get('strip_density_kg_m3'))
    out = {'support': SUPPORT_WORDS['on_table'], 'state': d['state'],
           'scale_to_lift': d['scale_to_lift'],
           'lift_limit_peak_i_units': (None if d['scale_to_lift'] is None
                                       else d['scale_to_lift'] * max(iu)),
           'half_wavelength_m': d.get('half_wavelength_m'),
           'peak_to_valley_on_table_m': d['peak_to_valley_on_table_m'],
           'weightless_peak_to_valley_m': d.get('weightless_peak_to_valley_m'),
           'mode_peak_position_m': d.get('mode_peak_position_m'),
           'mode_width_10_percent_m': d.get('mode_width_10_percent_m'),
           'mode_localisation': (None if d.get('mode_width_10_percent_m') is None else
                                 'LOCAL' if d['mode_width_10_percent_m'] < 0.5 * (z[-1] - z[0])
                                 else 'WHOLE_SHEET'),
           'at_search_limit': d['at_search_limit'], 'density_kg_m3': d['density_kg_m3'],
           'basis': d['basis'], 'flags': d['flags']}
    if d['state'] == 'LIFTS':
        out['wording'] = (f'lifts above about {out["lift_limit_peak_i_units"]:.2g} I-units of '
                          f'profile peak; a wave of the order of '
                          f'{d["peak_to_valley_on_table_m"] * 1e3:.2g} mm peak to valley in the '
                          f'mode of half-wave {d["half_wavelength_m"] * 1e3:.3g} mm on the table; '
                          'an upper estimate, not a measured height')
    else:
        out['wording'] = ('the whole profile ' + BF_FLAT_ON_TABLE_NOTE)
    return out


def _bf_band_rows(bands, mill, rel, table=None):
    """Per present band: its sine-mode states beside what the wavelength search says."""
    rows = []
    for b in bands:
        row = {'start_m': b['start_m'], 'end_m': b['end_m'], 'peak_position_m': b.get(
            'peak_position_m'), 'peak_i_units': b['peak_i_units'], 'sense': b.get('sense'),
            'sine_mode_state': b['state'],
            'sine_mode_state_after_tension_release': b['state_after_tension_release'],
            'sine_mode_buckling_utilisation': b.get('buckling_utilisation')}
        for key, st, present, manifest in (
                ('in_mill', mill, b['state'], 'MANIFEST_BUCKLE'),
                ('after_release', rel, b['state_after_tension_release'],
                 'MANIFEST_AFTER_TENSION_RELEASE')):
            governs = (st.get('mode_peak_position_m') is not None
                       and b['start_m'] <= st['mode_peak_position_m'] <= b['end_m'])
            if st['state'] in ('FLAT', 'NO_COMPRESSION'):
                fe = 'FLAT'
            elif st.get('mode_localisation') == 'WHOLE_SHEET':
                fe = 'WHOLE_SHEET_MODE_NOT_A_BAND'   # compare released_global_status instead
            elif governs:
                fe = 'BUCKLES'
            else:
                fe = 'NOT_DECIDED_ONE_MODE'
            agrees = None if fe in ('NOT_DECIDED_ONE_MODE', 'WHOLE_SHEET_MODE_NOT_A_BAND') else (
                (fe == 'BUCKLES') == (present == manifest))
            row[key] = {'wavelength_search_state': fe, 'mode_peaks_in_this_band': governs,
                        'agrees_with_sine_mode': agrees}
            if agrees is False:
                row[key]['note'] = (
                    f'the wavelength search says {fe.lower().replace("_", " ")}, the sine mode '
                    f'says {present.lower().replace("_", " ")}; the evidence uses the sine '
                    'mode')
            pb = st.get('post_buckling') or {}
            if fe == 'BUCKLES' and pb.get('state') == 'BUCKLED':
                row[key]['wave'] = pb['wording']
        if table is not None:
            governs = (table.get('mode_peak_position_m') is not None
                       and b['start_m'] <= table['mode_peak_position_m'] <= b['end_m'])
            if table['state'] == 'LIES_FLAT':
                ts = 'LIES_FLAT'
            elif table.get('mode_localisation') == 'WHOLE_SHEET':
                ts = 'WHOLE_SHEET_MODE_NOT_A_BAND'
            elif governs:
                ts = 'LIFTS'
            else:
                ts = 'NOT_DECIDED_ONE_MODE'
            row['on_table'] = {'table_state': ts, 'mode_peaks_in_this_band': governs}
            if ts == 'LIFTS':
                row['on_table']['wave'] = table['wording']
            if ts == 'LIES_FLAT' and b['state_after_tension_release'] == \
                    'MANIFEST_AFTER_TENSION_RELEASE':
                row['on_table']['note'] = ('reported visible after tension release by the sine '
                                           'mode, but ' + BF_FLAT_ON_TABLE_NOTE
                                           + '; the tally keeps the sine-mode state')
                row['on_table']['keeps_reported_band_flat'] = True
        rows.append(row)
    return rows


def _bf_one(prof, sp, label):
    z, iu = _bf_profile(prof)
    width = z[-1] - z[0]
    mill = _bf_state(z, iu, sp, sp['mean_tension_pa'], 2 * width, 'in_mill')
    rel = _bf_state(z, iu, sp, 0.0, RELEASED_SAMPLE_LENGTH_FACTOR * width, 'after_release')
    table = _bf_table(z, iu, sp)
    bands = (prof.get('levels') or {}).get('with_feedback', {}).get('bands') or []
    out = {'label': label, 'nodes': len(z), 'node_spacing_m': z[1] - z[0],
           'profile_peak_loose_i_units': max(iu), 'profile_peak_tight_i_units': min(iu),
           'in_mill': mill, 'after_release': rel, 'on_table': table,
           'bands': _bf_band_rows(bands, mill, rel, table),
           'sine_mode_released_global_status': prof.get('released_global_status')}
    g = prof.get('released_global_status')
    if rel.get('mode_localisation') == 'WHOLE_SHEET' and g is not None:
        out['after_release_whole_sheet_agrees_with_sine_mode'] = (
            (rel['state'] == 'BUCKLES') == (g == 'GLOBAL_BUCKLE_AFTER_RELEASE'))
    if rel.get('mode_localisation') == 'WHOLE_SHEET':
        out['after_release_note'] = (
            'after release the wavelength search finds a whole-sheet mode '
            f'({rel["state"].lower()}, utilisation {rel["utilisation"]:.3g}); compare it with '
            'the sine mode\'s whole-sheet indicator, not with a band')
    return out


def buckling_fe_section(shape, events, sp, option):
    """SPEC19 package 6: linear buckling with a wavelength search (strip_buckling) for the
    steady profile and each event's peak shape, BESIDE the present sine-mode states. Opt-in
    (model_options.buckling_model = 'sine_mode_and_fe'); nothing reads it."""
    if option != 'sine_mode_and_fe':
        return not_supplied('model_options.buckling_model is sine_mode')
    steady = shape.get('steady')
    if sp is None or not isinstance(steady, dict) or 'i_units_linear_feedback' not in steady:
        return not_assessable('needs the steady flatness profile of the case pass')
    flags = [BF_FLAG_BESIDE]
    profiles = [_bf_one(steady, sp, 'steady')]
    skipped = 0
    for ev in events or []:
        ps = ev.get('peak_shape')
        if not isinstance(ps, dict) or 'i_units_linear_feedback' not in ps:
            continue
        if len(profiles) > BF_MAX_EVENTS:
            skipped += 1
            continue
        profiles.append(_bf_one(ps, sp, f'event {ev.get("index")}: {ev.get("label")}'))
    for p in profiles:
        for row in p['bands']:
            if row['in_mill']['agrees_with_sine_mode'] is False and BF_FLAG_MILL not in flags:
                flags.append(BF_FLAG_MILL)
            if row['after_release']['agrees_with_sine_mode'] is False and \
                    BF_FLAG_RELEASED not in flags:
                flags.append(BF_FLAG_RELEASED)
        if p.get('after_release_whole_sheet_agrees_with_sine_mode') is False and \
                BF_FLAG_RELEASED not in flags:
            flags.append(BF_FLAG_RELEASED)
            if (row.get('on_table') or {}).get('keeps_reported_band_flat') and \
                    BF_FLAG_TABLE not in flags:
                flags.append(BF_FLAG_TABLE)
        for st in (p['in_mill'], p['after_release'], p['on_table']):
            flags += [f for f in st['flags'] if f not in flags]
    out = {'status': BF_STATUS, 'used_by_the_evidence': BF_USED_BY_EVIDENCE,
           'not_in_the_tally': BF_NOT_IN_TALLY,
           'profiles': profiles,
           'basis': {'model': 'strip_buckling.critical_mode: ' + _sb_basis(),
                     'stress_profile': 'width.shape i_units_linear_feedback (the modelled '
                                       'far-field profile before the band-wise saturation), '
                                       'sigma_res = -E*1e-5*I, on a >= 10 mm node grid',
                     'edges': 'free (the strip edges)',
                     'in_mill': 'the exit tension of the case pass held fixed; half-waves '
                                'from 4 node spacings to twice the strip width',
                     'after_release': 'tension zero; half-waves from 4 node spacings to the '
                                      'strip width [D, analyst choice: a square sample]',
                     'wave_height': 'strip_buckling.post_buckling: ' + _sb_attr('AMPLITUDE_BASIS'),
                     'on_table': 'strip_buckling.dead_load_lift: ' + _sb_attr('TABLE_BASIS')
                                 + '; half-waves from 1/40 to 4 times the strip width, 24 '
                                   'wavenumbers'},
           'flags': flags, 'limitations': list(BF_LIMITATIONS)}
    if skipped:
        out['events_not_searched'] = skipped
    return out


def _sb_basis():
    from . import strip_buckling as sb
    return sb.BASIS


def _sb_attr(name):
    from . import strip_buckling as sb
    return getattr(sb, name)


def not_assessable(reason):
    return {'status': 'NOT_ASSESSABLE', 'not_supplied': False, 'reason': reason}


def thermal_heat_inputs(w, trib, heat_row):
    """(roll heat fraction per roll, its basis, bite heat per width, its basis, computed strip
    share or None) of the steady thermal problem: the ONE place the width section and the spray
    calibration (band_thermal.calibrate_spray_coefficient) take them from."""
    f_c = ((heat_row or {}).get('heat_partition') or {}).get('strip_heat_fraction_computed')
    if w['roll_heat_fraction_per_roll'] is not None:
        fraction, fbasis = w['roll_heat_fraction_per_roll'], 'supplied'
    elif use_computed_heat_partition(trib) and f_c is not None:
        # SPEC18 package 9: the case pass's computed share (clipped to [0, 1])
        fraction = (1 - min(1.0, max(0.0, f_c))) / 2
        fbasis = ('computed: (1 - strip share of the bite heat partition of the case pass)/2 '
                  '(tribology.use_computed_heat_partition)')
    elif (heat_row or {}).get('strip_heat_fraction_offset_status') == 'APPLIED':
        # SPEC24 package 8: a set-up sensitivity state whose strip share follows the computed
        # one by the offset form (band_process.heating_row, heat_share_anchor)
        fraction = (1 - heat_row['strip_heat_fraction']) / 2
        fbasis = '(1 - strip share by the offset form of the computed share)/2'
    else:
        fraction = (1 - trib['strip_heat_fraction']) / 2
        fbasis = '(1 - tribology.strip_heat_fraction)/2'
    if w['bite_heat_per_width_w_m'] is not None:
        heat, hbasis = w['bite_heat_per_width_w_m'], 'supplied'
    elif heat_row is not None and 'bite_heat_per_width_w_m' in heat_row:
        heat = heat_row['bite_heat_per_width_w_m']
        hbasis = 'computed: plastic work + interface slip dissipation of the pass (' + \
            heat_row['friction_power_basis'] + ')'
    else:
        heat, hbasis = None, None
    return fraction, fbasis, heat, hbasis, f_c


def roll_stack_section(case, w, sp, steady, wc, bite, onset_kinds=band_roll_stack.ONSET_KINDS):
    """SPEC23 package 3: ``width.roll_stack`` (``band_roll_stack.section``); an error is this
    section's own FAILED status (L6), never an abort of ``diagnose``."""
    try:
        return band_roll_stack.section(case, w, sp, steady, wc, bite, onset_kinds)
    except SECTION_ERRORS as exc:
        return failed('roll_stack', exc)


def width_section(case, bite, get_bite, heat_row, trib, flags, bite_error=None,
                  friction_sensitivity=None, friction_row=None, friction_get_bite=None,
                  local_sensitivity=None, setup_path=None):
    """The ``width`` result section (SPEC6 6.2). ``get_bite(src)`` returns the bite of a
    schedule pass (effective values) or raises ValueError.

    SPEC9 9.1: without a case-pass bite the section still runs. Tension troughs, coil ridge
    build-up (proportional-transfer estimate) and the critical ridge height, positions and
    spacing, two-tone and grinding pitch need no bite; the roll thermal steady state and
    events need ``bite_heat_per_width_w_m`` (supplied when there is no bite) and the roll heat
    fraction. The shape chain (transfer, flatness, onsets, gauge trend of the case pass) uses
    ``width_model.shape_inputs`` when supplied (they take precedence over a derived bite),
    else the bite; with neither its parts are individually NOT_ASSESSABLE with the bite error
    as the reason (``shape_chain``).

    ``local_sensitivity()`` (SPEC19 package 2) returns the case-pass bite's force sensitivities
    for ``width.local_sources``; called only with ``width_model.local_coupling``.

    ``setup_path`` (SPEC24 package 3): None (the diagnosis, default), ``'setup'`` or
    ``'setup_lean'``. On the set-up path ``gauge_trend``, ``flatness_control`` and
    ``zone_step_test`` are not computed (``band_process.not_computed_setup()``; none of them
    feeds another part of this section's values); ``'setup_lean'`` also leaves out the
    kiss-onset searches by added camber and by strip width (the onset by bending stays).
    ``thermal_events`` is computed on every path: the shapemeter profiles, the local sources,
    the predicted positions, the thermal sensitivity, the thermal check and the foil-regime
    wrinkle comparison read it."""
    if setup_path not in (None, 'setup', 'setup_lean'):
        raise ValueError("setup_path must be None, 'setup' or 'setup_lean'")
    w = case.get('width_model')
    if w is None:
        return not_supplied('width_model is null or absent')
    p = case['pass']
    out = {'status': 'SCREENING_RESULT_NOT_PLANT_VALIDATED', 'not_supplied': False,
           'failures': [], 'flags': [], 'limitations': [
               'Circumferentially averaged roll temperature; top-hat spray footprints.',
               'Shape chain: half-space roll compliance, linear exit-tension feedback with an '
               'approximate band-wise saturation, k = 4 narrow-band buckling (from memory).',
               'Stripe detection by differencing against a healthy-header solution; the '
               'stripe threshold is an analyst choice.',
               'Not plant-validated.']}
    sp, sp_basis = shape_params_or_none(case, bite, w)
    shape_reason = None
    if sp is None:
        shape_reason = ('no bite response for the case pass'
                        + (f' ({bite_error})' if bite_error else '')
                        + ' and no width_model.shape_inputs: the strip stiffness, bite '
                          'half-length and exit-tension feedback are unknown')
        flags.append('WIDTH_SHAPE_CHAIN_NOT_ASSESSABLE_NO_BITE')
        out['flags'].append('WIDTH_SHAPE_CHAIN_NOT_ASSESSABLE_NO_BITE')
    elif sp_basis == 'shape_inputs_supplied':
        flags.append('SHAPE_INPUTS_SUPPLIED')
        out['flags'].append('SHAPE_INPUTS_SUPPLIED')
    out['shape_chain'] = {
        'status': 'EVALUATED' if sp is not None else 'NOT_ASSESSABLE',
        'basis': sp_basis, 'reason': shape_reason,
        'provenance': (w['shape_inputs']['provenance'] if sp_basis == 'shape_inputs_supplied'
                       else None),
        'parts_needing_it': ['shape.steady', 'shape.steady_stripe_table',
                             'shape.nozzle_pattern_ripple', 'thermal_events peak shapes and '
                             'thresholds', 'gauge_trend (case pass)',
                             'incoming ridge flatness in the pass'],
        'parts_without_it': ['thermal_steady', 'thermal_events (radius histories)',
                             'troughs', 'coil ridge build-up and critical ridge height',
                             'positions', 'two_tone', 'grinding_feed_pitch_m',
                             'shape.crown (Shohet-Townsend window)']}
    fraction, fbasis, heat, hbasis, f_c = thermal_heat_inputs(w, trib, heat_row)
    thermal_reason = None
    if heat is None:
        thermal_reason = ('bite heat per width not supplied (width_model.bite_heat_per_width_w_m) '
                          'and not computable' + (' without a bite' if bite is None else ''))
        flags.append('WIDTH_THERMAL_NOT_ASSESSABLE_NO_BITE_HEAT')
    th = _Thermal(case, w, heat, fraction)
    out['barrel_length_m'] = th.length
    out['inputs_used'] = {
        'roll_heat_fraction_per_roll': fraction, 'roll_heat_fraction_basis': fbasis,
        'bite_heat_per_width_w_m': heat, 'bite_heat_basis': hbasis,
        'numerics': th.numerics, 'strip_centre_m': th.centre, 'strip_width_m': th.width,
        'n_rolls': w['rolls_carrying_stripe'],
        'xi': (w['shape_disturbing_coefficient'] if w['shape_disturbing_coefficient']
               is not None else DEFAULT_XI),
        'mean_tension_pa': p['exit_tension_pa'],
        'strip_stiffness_per_width_pa': sp['strip_stiffness_per_width_pa'] if sp else None,
        'bite_half_length_m': sp['bite_half_length_m'] if sp else None,
        'exit_tension_force_sensitivity_per_width_m':
            sp['exit_tension_force_sensitivity_per_width_m'] if sp else None,
        'shape_inputs_basis': sp_basis,
        'exit_tension_feedback': 'always applied (SPEC6 6.7)'}
    steady = healthy = actual = None
    if thermal_reason is not None:
        out['thermal_steady'] = not_assessable(thermal_reason)
    else:
        try:
            steady, healthy, actual, dev = _steady_section(th, sp)
            out['thermal_steady'] = steady
            out['flags'] += [f for f in steady['flags'] if f not in out['flags']]
            flags += [f for f in steady['flags'] if f in FP_TOP_FLAGS and f not in flags]
        except SECTION_ERRORS as exc:
            out['thermal_steady'] = failed('thermal_steady', exc)
            out['failures'].append(out['thermal_steady']['error'])
    # SPEC18 package 10: the roll surface within one revolution (one-way, key only additive)
    try:
        out['roll_surface_cycle'] = roll_surface_cycle_section(case, w, th, actual, bite, steady,
                                                               healthy=healthy)
        if out['roll_surface_cycle'].get('status') == 'UNVALIDATED_ROLL_SURFACE_CYCLE':
            out['flags'] += [f for f in out['roll_surface_cycle']['flags']
                             if f not in out['flags']]
    except ValueError as exc:
        out['roll_surface_cycle'] = not_assessable(str(exc))
    # SPEC19 package 1: local state across the width (one-way; NOT_SUPPLIED without the key)
    local_ctx = {}
    try:
        out['local_state'] = band_local.local_state_section(
            case, w, th, steady, trib, bite, heat_row, friction_row,
            out['roll_surface_cycle'], context=local_ctx)
    except SECTION_ERRORS as exc:
        out['local_state'] = failed('local_state', exc)
        out['failures'].append(out['local_state']['error'])
    flags += [f for f in (out['local_state'].get('flags') or [])
              if f in band_local.TOP_LEVEL_FLAGS and f not in flags]
    shape = {'steady': None, 'nozzle_pattern_ripple': None, 'crown': None, 'ridges': []}
    shape_domain_reason = None
    if steady is not None and sp is None:
        shape['steady'] = not_assessable(shape_reason)
        shape['nozzle_pattern_ripple'] = not_assessable(shape_reason)
    elif steady is not None:
        try:
            lv = shape_levels(steady['z_m'], steady['local_deviation_m'], sp)
            shape['steady'] = lv
            shape['steady_stripe_table'] = steady_stripe_table(steady, lv, sp)
        except ss.ShapeDomainError as exc:
            shape_domain_reason = exc.plain
            shape['steady'] = dict(not_assessable(shape_domain_reason), outside_model_range=True)
            flags.append(SHAPE_FLAG_OUTSIDE_RANGE)
        except SECTION_ERRORS as exc:
            shape['steady'] = failed('shape.steady', exc)
            out['failures'].append(shape['steady']['error'])
        # SPEC19 package 8: the width-coupling kernel beside the levels (always on)
        try:
            shape['width_coupling'] = width_coupling_section(shape.get('steady'), sp, w,
                                                             case.get('spans'))
        except SECTION_ERRORS as exc:
            shape['width_coupling'] = failed('shape.width_coupling', exc)
        flags += [f for f in (shape['width_coupling'].get('flags') or [])
                  if f in WC_TOP_FLAGS and f not in flags]
        # SPEC23 package 6: the lateral-flow filter (option; NOT_SUPPLIED without the key)
        # SPEC24 package 5 (L6): an error here is this entry's FAILED, never the width section's
        try:
            shape['lateral_flow'] = lateral_flow_section(case, w, shape.get('steady'), sp,
                                                         shape.get('width_coupling'))
        except SECTION_ERRORS as exc:
            shape['lateral_flow'] = failed('shape.lateral_flow', exc)
            out['failures'].append(shape['lateral_flow']['error'])
        flags += [f for f in (shape['lateral_flow'].get('flags') or [])
                  if f in LF_TOP_FLAGS and f not in flags]
        try:
            rip = steady['nozzle_pattern_ripple']['profile_m']
            if max(abs(v) for v in rip) > 0:
                lv = shape_levels(steady['z_m'], rip, sp)
                shape['nozzle_pattern_ripple'] = {
                    k: lv[k] for k in ('status', 'released_status',
                                       'rigid_transfer_bound_i_units',
                                       'compliance_only_peak_i_units', 'feedback_peak_i_units',
                                       'linear_feedback_peak_i_units', 'i_units_with_feedback',
                                       'i_units_linear_feedback')}
                shape['nozzle_pattern_ripple']['peak_to_peak_m'] = steady[
                    'nozzle_pattern_ripple']['peak_to_peak_m']
                shape['nozzle_pattern_ripple']['band_count_with_feedback'] = len(
                    lv['levels']['with_feedback']['bands'])
        except SECTION_ERRORS as exc:
            shape['nozzle_pattern_ripple'] = failed('shape.nozzle_pattern_ripple', exc)
    elif sp is None:
        shape['steady'] = not_assessable(shape_reason)
    if steady is not None and sp is None:
        shape['width_coupling'] = not_assessable(shape_reason)
    if 'lateral_flow' not in shape:
        shape['lateral_flow'] = (not_supplied('width_model.lateral_flow is null or absent')
                                 if w.get('lateral_flow') is None else
                                 not_assessable(shape_reason or 'needs the steady flatness '
                                                'profile of the case pass'))
    try:
        shape['crown'] = _crown(case, w, steady['healthy_thermal_crown_m'] if steady else None)
    except SECTION_ERRORS as exc:
        shape['crown'] = failed('shape.crown', exc)
        out['failures'].append(shape['crown']['error'])
    # SPEC23 package 3: the roll stack at both feedback levels (beside; never evidence)
    out['roll_stack'] = roll_stack_section(
        case, w, sp, steady, shape.get('width_coupling'), bite,
        ('bending',) if setup_path == 'setup_lean' else band_roll_stack.ONSET_KINDS)
    if out['roll_stack'].get('status') == 'FAILED':
        out['failures'].append(out['roll_stack']['error'])
    flags += [f for f in (out['roll_stack'].get('flags') or [])
              if f in band_roll_stack.TOP_FLAGS and f not in flags]
    if isinstance(shape['crown'], dict) and shape['crown'].get('status') != 'FAILED':
        try:
            shape['crown'].update(band_roll_stack.crown_rows(out['roll_stack'], shape['crown'],
                                                             case, w))
        except SECTION_ERRORS as exc:
            shape['crown']['gap_crown_from_roll_stack'] = failed('shape.crown roll stack', exc)
    # SPEC19 package 2: the force sensitivities and the event callback of the local sources
    local_sens, local_ev, local_reason = None, None, None
    if w.get('local_coupling') is None:
        local_ev = not_supplied('width_model.local_coupling is null or absent')
    elif not local_ctx:
        local_reason = 'needs width.local_state (' + str(
            out['local_state'].get('reason') or out['local_state'].get('error')) + ')'
    elif sp is None:
        local_reason = f'needs the shape parameters of the case pass ({shape_reason})'
    elif local_sensitivity is None:
        local_reason = 'no force sensitivities of the case-pass bite'
    else:
        try:
            local_sens = local_sensitivity()
            local_ev = band_local.event_sources(local_ctx, sp, local_sens, th)
        except SECTION_ERRORS as exc:
            local_reason = f'force sensitivities of the case-pass bite: {exc}'
    if local_ev is None:
        local_ev = band_local.not_assessable(local_reason)
    if w['events'] and actual is not None:
        try:
            from . import band_thermal
            out['thermal_events'] = _events_section(
                th, sp, actual, w['events'], shape_reason,
                scales=band_thermal.event_scales(case, th.fraction, th), local=local_ev)
        except SECTION_ERRORS as exc:
            out['thermal_events'] = failed('thermal_events', exc)
            out['failures'].append(out['thermal_events']['error'])
    elif w['events']:
        out['thermal_events'] = not_assessable('steady roll thermal state not available'
                                               + (f' ({thermal_reason})' if thermal_reason
                                                  else ''))
    else:
        out['thermal_events'] = not_supplied('no width_model.events')
    between = band_state_between_estimates(shape.get('steady'), shape.get('width_coupling'),
                                           out['thermal_events'], case['pass']['exit_thickness_m'])
    if between is not None:                    # SPEC29 A12 fix 6 (foil gauge only)
        shape['band_state_between_estimates'] = between
        if between['status'] == 'UNDECIDED':
            flags.append(UNDECIDED_FLAG)
    # SPEC19 package 4: a closed spray loop with the tool's own control law (never evidence)
    if setup_path is not None:
        out['flatness_control'] = not_computed_setup()
    else:
        try:
            lp = ({'params': local_ctx['params'], 'sens': local_sens, 'idx': local_ctx['idx'],
                   'supply_of': local_ctx.get('supply_of')}
                  if local_ctx and local_sens is not None else None)
            out['flatness_control'] = flatness_control_section(
                case, w, th, sp, healthy, actual, lp, roll_stack=out['roll_stack'],
                bending_resolve=lambda dj: band_roll_stack.resolve_bending(
                    case, w, sp, steady, shape.get('width_coupling'), bite, dj))
        except SECTION_ERRORS as exc:
            out['flatness_control'] = failed('flatness_control', exc)
            out['failures'].append(out['flatness_control']['error'])
    flags += [f for f in (out['flatness_control'].get('flags') or [])
              if f in FC_TOP_FLAGS and f not in flags]
    # SPEC19 package 5: zone step test emulation (never evidence)
    if setup_path is not None:
        out['zone_step_test'] = not_computed_setup()
    else:
        try:
            lz = ({'params': local_ctx['params'], 'sens': local_sens, 'idx': local_ctx['idx'],
                   'supply_of': local_ctx.get('supply_of'), 'd0': local_ctx.get('d0')}
                  if local_ctx and local_sens is not None else None)
            out['zone_step_test'] = zone_step_test_section(case, w, th, sp, actual, lz, bite)
        except SECTION_ERRORS as exc:
            out['zone_step_test'] = failed('zone_step_test', exc)
            out['failures'].append(out['zone_step_test']['error'])
    if ZT_FLAG in (out['zone_step_test'].get('flags') or []) and ZT_FLAG not in flags:
        flags.append(ZT_FLAG)
    try:
        if local_reason is not None:
            out['local_sources'] = band_local.not_assessable(local_reason)
        else:
            out['local_sources'] = band_local.local_sources_section(
                case, w, local_ctx, sp, local_sens, shape.get('steady'), th,
                (out['thermal_events'] or {}).get('events'))
    except SECTION_ERRORS as exc:
        out['local_sources'] = failed('local_sources', exc)
        out['failures'].append(out['local_sources']['error'])
    flags += [f for f in (out['local_sources'].get('flags') or [])
              if f in band_local.SOURCE_FLAGS + srw.TOP_FLAGS and f not in flags]
    # SPEC23 package 9: a header of rows; its choice of the oil-supply bound where it was used
    if th.rows is not None:
        used = [(out.get(k) or {}).get('oil_supply') or {} for k in ('flatness_control',
                                                                    'zone_step_test')]
        for f in [srw.FLAG_MODELLED] + ([srw.FLAG_FROM_ROWS] if any(
                u.get('chosen_by') == 'header' for u in used) else []):
            if f not in flags:
                flags.append(f)
    cell = th.numerics['axial_cell_m']
    z = steady['z_m'] if steady else [(i + 0.5) * cell for i in
                                      range(max(4, int(round(th.length / cell))))]
    for r in w['incoming_ridges']:
        try:
            shape['ridges'].append(_ridge(case, w, sp, r, z, w['coil'], shape_reason))
        except ValueError as exc:
            shape['ridges'].append({'position_m': r['position_m'], 'rejected': str(exc)})
    # SPEC19 package 10: winding by lanes, beside the linear criterion (never evidence)
    try:
        out['coil_winding'] = coil_winding_section(case, w, shape, th.centre, th.width)
    except SECTION_ERRORS as exc:
        out['coil_winding'] = failed('coil_winding', exc)
        out['failures'].append(out['coil_winding']['error'])
    flags += [f for f in (out['coil_winding'].get('flags') or [])
              if f in CW_TOP_FLAGS and f not in flags]
    bm_opt = (case.get('model_options') or {}).get('buckling_model')
    if bm_opt is not None:
        # SPEC19 package 6: opt-in, beside the present states (key only when the option is set)
        try:
            shape['buckling_fe'] = buckling_fe_section(
                shape, ((out.get('thermal_events') or {}).get('events') or []), sp, bm_opt)
        except SECTION_ERRORS as exc:
            shape['buckling_fe'] = failed('shape.buckling_fe', exc)
            out['failures'].append(shape['buckling_fe']['error'])
        flags += [f for f in (shape['buckling_fe'].get('flags') or [])
                  if f in BF_TOP_FLAGS and f not in flags]
    out['shape'] = shape
    try:
        a0, a1 = th.centre - th.width / 2, th.centre + th.width / 2
        out['strip_temperature'] = strip_temperature_section(
            case, w, shape['steady'], [z[i] for i in _inside(z, th.centre, th.width)], a0, a1)
    except SECTION_ERRORS as exc:
        out['strip_temperature'] = failed('strip_temperature', exc)
        out['failures'].append(out['strip_temperature']['error'])
    st_flags = (out['strip_temperature'].get('flags') or []) if isinstance(
        out['strip_temperature'], dict) else []
    flags += [f for f in st_flags if f not in flags]
    out['troughs'] = _troughs(case, w, case['observation'])
    two_tone = (ss.two_tone_positions_m(w['previous_strip_widths_m'], th.centre, th.width)
                if w['previous_strip_widths_m'] else None)
    grinding_pitch = None
    if w['grinding'] is not None:
        try:
            grinding_pitch = ss.grinding_feed_pitch_m(w['grinding']['traverse_speed_m_s'],
                                                      w['grinding']['roll_rotation_hz'])
        except SECTION_ERRORS as exc:
            out['failures'].append(f'grinding: {exc}')
    out['two_tone'] = None if two_tone is None else {
        k: two_tone[k] for k in ('status', 'band_positions_m', 'edges')}
    out['grinding_feed_pitch_m'] = grinding_pitch
    events = out['thermal_events'].get('events', []) if isinstance(
        out['thermal_events'], dict) else []
    try:
        out['positions'] = _positions(case, w, case['observation'], steady, events,
                                      w['incoming_ridges'], out['troughs'], two_tone,
                                      grinding_pitch, th)
    except SECTION_ERRORS as exc:
        out['positions'] = failed('positions', exc)
        out['failures'].append(out['positions']['error'])
    if setup_path is not None:
        out['gauge_trend'] = not_computed_setup()
    else:
        try:
            from . import band_thermal
            t_shape = (band_thermal.thermal_shape_off_case_share(case, th, steady,
                                                                  sys.modules[__name__])
                       if steady and not steady['stripes'] else None)
            out['gauge_trend'] = _gauge_trend(case, w, get_bite, steady, th.centre, w['coil'],
                                              z, bite, shape_reason, t_shape)
        except SECTION_ERRORS as exc:
            out['gauge_trend'] = failed('gauge_trend', exc)
            out['failures'].append(out['gauge_trend']['error'])
    # SPEC14 Part 3: heat partition and spray coefficient sensitivity of the stripe result
    try:
        from . import band_thermal
        if shape_domain_reason is not None:
            raise ss.ShapeDomainError(shape_domain_reason, shape_domain_reason)
        out['thermal_sensitivity'] = band_thermal.thermal_sensitivity(
            case, w, th, sp, steady, actual, out['thermal_events'], sys.modules[__name__],
            shape.get('steady_stripe_table') if isinstance(shape, dict) else None)
    except ss.ShapeDomainError as exc:
        out['thermal_sensitivity'] = not_assessable(f'not assessed: {exc.plain}')
    except SECTION_ERRORS as exc:
        # an optional block: no error inside it may abort the diagnosis
        out['thermal_sensitivity'] = failed('thermal_sensitivity', exc)
        out['failures'].append(out['thermal_sensitivity']['error'])
        flags.append('THERMAL_SENSITIVITY_FAILED')
    ts = out['thermal_sensitivity']
    if f_c is not None and isinstance(ts, dict) and ts.get('status') == 'EVALUATED':
        # SPEC18 package 9: the computed share beside the rows (the stripes stay those above)
        ts['computed_strip_share'] = {
            'strip_heat_share': f_c, 'roll_heat_fraction_per_roll': (1 - f_c) / 2,
            'used_by_the_rows_above': fbasis.startswith('computed'),
            'note': 'strip share of the bite heat partition of the case pass '
                    '(process.heating.operating.heat_partition); the rows above are evaluated '
                    'at their own shares'}
    # SPEC17 G13: a measured roll ground profile through the existing transfer
    try:
        out['roll_profile'] = roll_profile_section(case, w, sp, shape_reason, z, th,
                                                   out.get('thermal_steady'), bite)
    except SECTION_ERRORS as exc:
        out['roll_profile'] = failed('roll_profile', exc)
        out['failures'].append(out['roll_profile']['error'])
    rp_flags = [f for f in ((out['roll_profile'].get('flags') or []) if isinstance(
        out['roll_profile'], dict) else []) if f in (RP_FLAG_SUPPLIED, RP_FLAG_BAND, RP_FLAG_ORDER,
                                        RP_FLAG_GRID)]
    flags += [f for f in rp_flags if f not in flags]
    # SPEC17 BT-G4: friction / film stripes as a second band source (screening version)
    try:
        out['friction_stripes'] = friction_stripes_section(
            case, w, bite, friction_get_bite or get_bite, friction_sensitivity,
            shape.get('steady'), th,
            trib, friction_row, bite_error)
    except SECTION_ERRORS as exc:
        out['friction_stripes'] = failed('friction_stripes', exc)
        out['failures'].append(out['friction_stripes']['error'])
    fs_flags = (out['friction_stripes'].get('flags') or []) if isinstance(
        out['friction_stripes'], dict) else []
    flags += [f for f in fs_flags if f not in flags]
    if out['failures']:
        flags.append('WIDTH_SECTION_PARTIAL_FAILURE')
    if steady and any(s['sign'] == 'HOT_HIGH' for s in steady['stripes']):
        flags.append('MODEL_STEADY_THERMAL_STRIPES_PRESENT')
    return out


# ============================================================================= hypotheses
def ev(criterion, observed, expected, verdict, weight=None, basis='observation'):
    """Evidence item (same structure as band_diagnosis._ev)."""
    if verdict not in ('SUPPORTS', 'CONTRADICTS', 'NEUTRAL', 'NOT_OBSERVED'):
        raise AssertionError(verdict)
    if verdict in ('SUPPORTS', 'CONTRADICTS'):
        if weight not in ('strong', 'moderate', 'weak'):
            raise AssertionError(weight)
    else:
        weight = None
    return {'criterion': criterion, 'observed': observed, 'expected': expected,
            'verdict': verdict, 'weight': weight, 'basis': basis}


def _rule(obs, key, criterion, expected, on_true=None, on_false=None):
    v = obs[key]
    if v is None:
        return ev(criterion, 'not observed', expected, 'NOT_OBSERVED')
    rule = on_true if v else on_false
    txt = 'true' if v else 'false'
    if rule is None:
        return ev(criterion, txt, expected, 'NEUTRAL')
    return ev(criterion, txt, expected, rule[0], rule[1])


def _choice(obs, key, criterion, expected, mapping):
    v = obs[key]
    if v is None:
        return ev(criterion, 'not observed', expected, 'NOT_OBSERVED')
    rule = mapping.get(v)
    if rule is None:
        return ev(criterion, v, expected, 'NEUTRAL')
    return ev(criterion, v, expected, rule[0], rule[1])


def _orientation(obs):
    o = obs['orientation']
    if o is None:
        return ev('orientation', 'not observed', 'longitudinal', 'NOT_OBSERVED')
    if o == 'longitudinal':
        return ev('orientation', o, 'longitudinal', 'SUPPORTS', 'moderate')
    return ev('orientation', o, 'longitudinal', 'CONTRADICTS', 'strong')


def _worse_thin(obs, weight, why):
    w = obs['worse_at_thinner_gauge']
    if w is None:
        return ev('worse at thinner gauge', 'not observed', 'true', 'NOT_OBSERVED')
    if w:
        return ev('worse at thinner gauge', 'true', f'true ({why})', 'SUPPORTS', weight)
    return ev('worse at thinner gauge', 'false', 'true', 'NEUTRAL')


def _fmt_pos(xs):
    return ', '.join(f'{x:.4g} m' for x in xs) if xs else 'none'


def _match_any(pred, pos, tol):
    if not pred or not pos:
        return []
    m = ss.match_positions(pred, pos, tol)
    return [r['observed_position_m'] for r in m['matches'] if r['matched']]


class Facts:
    """Model facts for the lengthwise rules, from the width section or the v1 coolant screen."""

    def __init__(self, case, width, screens, process):
        obs = case['observation']
        self.obs = obs
        self.positions = list(obs['band_positions_across_width_m'])
        w = case.get('width_model')
        self.width_ok = isinstance(width, dict) and not width.get('not_supplied', True) \
            and 'thermal_steady' in width and 'z_m' in width.get('thermal_steady', {})
        # SPEC9 9.1: the width section may run without the roll thermal solution or without
        # the shape chain; model-band rules then say 'model not assessable' (never contradict)
        self.width_ran = (isinstance(width, dict) and not width.get('not_supplied', True)
                          and width.get('status') not in ('FAILED', 'NOT_ASSESSABLE'))
        steady_shape = ((width.get('shape') or {}).get('steady')
                        if isinstance(width, dict) else None)
        self.shape_ok = (self.width_ok and isinstance(steady_shape, dict)
                         and steady_shape.get('status') not in ('FAILED', 'NOT_ASSESSABLE'))
        self.model_reason = None
        if self.width_ran and not self.width_ok:
            self.model_reason = ('no roll thermal solution: '
                                 + str((width.get('thermal_steady') or {}).get(
                                     'reason', (width.get('thermal_steady') or {}).get(
                                         'error', 'not available'))))
        elif self.width_ran and not self.shape_ok:
            self.model_reason = ('shape chain: ' + str((steady_shape or {}).get(
                'reason', (steady_shape or {}).get('error', 'not available'))))
        self.exit_thickness = case['pass']['exit_thickness_m']
        # SPEC17 G12: radii in the case, for the candidate tension-line pitch
        self.radii = _case_radii(case)
        self.film_ratio, self.film_basis = None, None
        coolant = case['coolant']
        pitch = (w['spray_header']['nozzle_pitch_m'] if w is not None else
                 coolant['nozzle_pitch_m'] if coolant is not None else None)
        self.nozzle_pitch = pitch
        self.zone_pitch = w['cooling_zone_pitch_m'] if w is not None else None
        # SPEC29 package 9: a header of mixed spacing compares gaps with the real nozzles
        smallest, self.layout_positions = layout_spacing(w)
        self.tol, self.tol_basis = position_tolerance(obs, pitch, smallest)
        self.gaps, self.spacing, self.gap_basis = observed_gaps(obs)
        self.header_known = False
        self.l1_predicted, self.l1_source = [], None
        # interval sources (phase-1 band-risk stripes) keep their bounds: a band anywhere
        # inside an uncovered zone matches it (review finding), as in screens.band_position_match
        self.l1_intervals = None
        self.steady_bands = []      # (position, with_feedback state) per steady stripe
        self.events = []
        self.event_positions = []
        self.undecided_events = set()
        self.two_tone = []
        self.ridges = []
        self.ridge_supplied = bool(w and w['incoming_ridges'])
        self.troughs = None
        self.crown_class = None
        self.feed_pitch = None
        self.grinding_supplied = bool(w and w['grinding'])
        if w is not None:
            p = case['pass']
            self.strip_centre = (w['strip_centre_m'] if w['strip_centre_m'] is not None
                                 else w['roll']['barrel_length_m'] / 2)
            self.strip_width = p['width_m']
        elif coolant is not None:
            self.strip_centre = coolant['barrel_length_m'] / 2
            self.strip_width = case['pass']['width_m']
        else:
            self.strip_centre = self.strip_width = None
        if self.width_ok:
            st = width['thermal_steady']
            self.header_known = True
            low = [st['nozzle_positions_m'][i] for i, lv in enumerate(st['nozzle_levels'])
                   if lv < 1.0]
            hot = [s['peak_position_m'] for s in st['stripes'] if s['sign'] == 'HOT_HIGH']
            self.l1_predicted = sorted(set(low + hot))
            self.l1_source = 'model steady stripes and blocked / low-level nozzles'
            table = (width['shape'] or {}).get('steady_stripe_table') or []
            self.steady_bands = [(r['position_m'], r['with_feedback']['state'],
                                  r['with_feedback']['state_after_tension_release'])
                                 for r in table if r['peak_radius_deviation_m'] > 0]
            # SPEC29 A12 fix 6: a state on which the two estimates disagree speaks neither way
            between = (width['shape'] or {}).get('band_state_between_estimates') or {}
            loose = [r for r in between.get('bands') or [] if not r['agree']]
            self.steady_bands = [
                (x, UNDECIDED_IN_MILL if any(
                    r['what'] == 'steady band' and r['start_m'] <= x <= r['end_m']
                    for r in loose) else s, rel) for x, s, rel in self.steady_bands]
            self.undecided_events = {r['label'] for r in loose if r['what'] == 'event'}
            te = width.get('thermal_events') or {}
            self.events = te.get('events', []) if isinstance(te, dict) else []
            self.event_positions = sorted({x for e in self.events
                                           for x in e['nozzle_positions_m']
                                           + [e['stripe_peak_position_m']]})
            self.two_tone = (width.get('two_tone') or {}).get('band_positions_m', [])
            self.ridges = [r for r in (width['shape'] or {}).get('ridges', [])
                           if 'rejected' not in r]
            self.troughs = width.get('troughs')
            crown = (width['shape'] or {}).get('crown') or {}
            self.crown_class = ((crown.get('classification') or {}).get('status')
                                if isinstance(crown, dict) else None)
            self.feed_pitch = width.get('grinding_feed_pitch_m')
        elif self.width_ran and isinstance(width.get('positions'), dict) \
                and 'predicted_positions_m' in width['positions']:
            # no roll thermal solution: the blocked / low-level nozzles are still known
            self.header_known = True
            pred = width['positions']['predicted_positions_m']
            self.l1_predicted = sorted(set(pred.get('blocked_or_low_level_nozzles') or []))
            self.l1_source = 'blocked / low-level nozzles (no roll thermal solution)'
            self.two_tone = (width.get('two_tone') or {}).get('band_positions_m', [])
            self.ridges = [r for r in (width.get('shape') or {}).get('ridges', [])
                           if 'rejected' not in r]
            self.troughs = width.get('troughs')
            self.feed_pitch = width.get('grinding_feed_pitch_m')
        elif screens is not None and isinstance(screens.get('spray_coverage'), dict) and \
                screens['spray_coverage'].get('status') != 'NOT_ASSESSED_HEADER_OF_ROWS':
            self.header_known = True
            self.l1_predicted = [s['center_m'] for s in screens['band_risk_stripes'] or []]
            self.l1_intervals = [dict(s) for s in screens['band_risk_stripes'] or []]
            self.l1_source = 'phase-1 spray coverage band-risk stripes (no width model)'
        self.process = process
        fr = (process or {}).get('friction') if isinstance(process, dict) else None
        op = fr.get('operating') if isinstance(fr, dict) else None
        if isinstance(op, dict) and isinstance(op.get('film_ratio'), (int, float)):
            self.film_ratio = op['film_ratio']
            self.film_basis = 'tribology inlet film at the operating point'
        elif screens is not None and isinstance(screens.get('film_regime'), dict):
            self.film_ratio = screens['film_regime']['film_ratio']
            self.film_basis = 'lubrication-screen inlet film (Wilson & Walowit form)'

    def model_bands_at_positions(self):
        if not self.steady_bands:
            return []
        if self.positions:
            return [b for b in self.steady_bands
                    if any(abs(b[0] - p) <= self.tol for p in self.positions)]
        return list(self.steady_bands)


def _tension_release_rules(facts, states, label, not_assessable=None):
    """Tension-release rules (coordinator follow-up to SPEC6 6.7). ``states``: (in-mill state,
    state after tension release) of the model bands. Observation 'visible only after tension
    release' true: SUPPORTS moderate with a band LATENT in the mill and MANIFEST after release,
    CONTRADICTS weak with a band MANIFEST in the mill; false: SUPPORTS moderate with a band
    MANIFEST in the mill, CONTRADICTS weak with only in-mill-LATENT bands. Plus the unchanged
    rule: MANIFEST (in the mill) band with appearance loose_or_buckle SUPPORTS moderate."""
    obs = facts.obs
    out = []
    crit = f'visible only after tension release vs {label}'
    exp = 'true: LATENT in mill and MANIFEST after release; false: MANIFEST in mill'
    v = obs['visible_only_after_tension_release']
    mill = [m for m, _ in states]
    txt_states = ', '.join(f'{m} / {r}' for m, r in states) or 'no band'
    if v is None:
        out.append(ev(crit, 'not observed', exp, 'NOT_OBSERVED'))
    elif not states and not_assessable:
        out.append(ev(crit, f'{str(v).lower()}; model not assessable ({not_assessable})', exp,
                      'NEUTRAL', basis='model not assessable'))
    elif not states:
        out.append(ev(crit, f'{str(v).lower()}; model no band', exp, 'NEUTRAL'))
    elif v and any(m == 'LATENT_UNDER_TENSION' and r == 'MANIFEST_AFTER_TENSION_RELEASE'
                   for m, r in states):
        out.append(ev(crit, f'true; model {txt_states}', exp, 'SUPPORTS', 'moderate'))
    elif v and any(m == 'MANIFEST_BUCKLE' for m in mill):
        out.append(ev(crit, f'true; model {txt_states}', exp, 'CONTRADICTS', 'weak'))
    elif not v and any(m == 'MANIFEST_BUCKLE' for m in mill):
        out.append(ev(crit, f'false; model {txt_states}', exp, 'SUPPORTS', 'moderate'))
    elif not v and all(m == 'LATENT_UNDER_TENSION' for m in mill):
        out.append(ev(crit, f'false; model {txt_states}', exp, 'CONTRADICTS', 'weak'))
    else:
        out.append(ev(crit, f'{str(v).lower()}; model {txt_states}', exp, 'NEUTRAL'))
    crit2 = f'loose / buckle appearance vs MANIFEST {label}'
    a = obs['appearance']
    if a is None:
        out.append(ev(crit2, 'not observed', 'MANIFEST model band and loose_or_buckle',
                      'NOT_OBSERVED'))
    elif a == 'loose_or_buckle' and any(m == 'MANIFEST_BUCKLE' for m in mill):
        out.append(ev(crit2, f'{a}; model MANIFEST', 'MANIFEST model band and loose_or_buckle',
                      'SUPPORTS', 'moderate'))
    else:
        out.append(ev(crit2, f'{a}; model {", ".join(mill) or "no band"}',
                      'MANIFEST model band and loose_or_buckle', 'NEUTRAL'))
    return out


def _spacing_multiple(facts, pitch, criterion, weight, pitch_name):
    if pitch_name == 'nozzle pitch' and getattr(facts, 'layout_positions', None) is not None:
        return _mixed_spacing_ev(facts, criterion, weight)
    if facts.gaps is None:
        return ev(criterion, 'spacing not observed', f'integer multiple of the {pitch_name}',
                  'NOT_OBSERVED')
    if pitch is None:
        return ev(criterion, f'gaps {_fmt_pos(facts.gaps)}', f'{pitch_name} not known',
                  'NOT_OBSERVED', basis='input')
    m = spacing_match(facts.gaps, pitch)
    obs_txt = f'gaps {_fmt_pos(facts.gaps)} ({facts.gap_basis}); {pitch_name} {pitch:.4g} m'
    if m['status'] == 'ALL_GAPS_MATCH':
        return ev(criterion, obs_txt + f'; multiples {m["multiples"]}',
                  f'integer multiple of the {pitch_name}', 'SUPPORTS', weight)
    return ev(criterion, obs_txt + f'; {m["status"]}', f'integer multiple of the {pitch_name}',
              'NEUTRAL')


def _mixed_spacing_ev(facts, criterion, weight):
    """SPEC29 package 9: the spacing rule on a header of mixed spacing. Observed positions:
    each gap against the real nozzle distance (SUPPORTS with the rule's weight when every gap
    matches, else NEUTRAL); a band spacing alone: NEUTRAL, not comparable (O13)."""
    exp = 'gaps equal to real nozzle distances (nozzles not all the same distance apart)'
    if facts.gaps is None:
        return ev(criterion, 'spacing not observed', exp, 'NOT_OBSERVED')
    if len(set(facts.positions)) < 2:
        return ev(criterion, f'gaps {_fmt_pos(facts.gaps)} ({facts.gap_basis}); '
                  f'{MIXED_SPACING_NOT_COMPARABLE}: a spacing alone is not comparable to one '
                  'nozzle spacing', exp, 'NEUTRAL')
    m = real_spacing_match(facts.positions, facts.layout_positions, facts.tol)
    real = ', '.join(f'{g["real_nozzle_distance_m"]:.4g}' for g in m['gaps'])
    obs_txt = (f'gaps {_fmt_pos([g["gap_m"] for g in m["gaps"]])} (between observed positions); '
               f'real nozzle distances {real} m')
    if m['status'] == MIXED_SPACING_MATCH:
        return ev(criterion, obs_txt + f'; {MIXED_SPACING_MATCH}', exp, 'SUPPORTS', weight)
    return ev(criterion, obs_txt + f'; {m["status"]}', exp, 'NEUTRAL')


def _fmt_intervals(stripes):
    return ', '.join(f'{s["start_m"]:.4g}-{s["end_m"]:.4g} m' for s in stripes) or 'none'


def _interval_hits(f):
    """Observed positions inside a band-risk interval widened by the tolerance: the same
    ``band_signatures.match_band_positions`` the coolant screen uses, so they cannot disagree."""
    from .band_signatures import match_band_positions
    m = match_band_positions(f.l1_intervals, f.positions, f.tol)
    return [r['observed_position_m'] for r in m['matches'] if r['matched_stripes']]


def _interval_match_ev(f, crit):
    hits = _interval_hits(f)
    model = f'model intervals {_fmt_intervals(f.l1_intervals)} ({f.l1_source})'
    exp = f'inside an interval widened by {f.tol:.3g} m ({f.tol_basis})'
    if hits:
        return ev(crit, f'observed {_fmt_pos(hits)} inside {model}', exp, 'SUPPORTS', 'strong')
    return ev(crit, f'no observed position inside or within {f.tol:.3g} m of {model}', exp,
              'CONTRADICTS', 'weak')


def _interval_pred(f):
    # keys only where the interval matching was used, so results without observed positions
    # (the v1 demos) keep their exact content
    if not f.l1_intervals or not f.positions:
        return {}
    return {'model_intervals_m': [[s['start_m'], s['end_m']] for s in f.l1_intervals],
            'position_match_basis': 'interval (band-risk stripe bounds widened by the '
                                    'tolerance), as screens.band_position_match'}


def _h_nozzle(f):
    o = f.obs
    e = [_orientation(o)]
    crit = 'band positions vs model stripes / blocked or low-level nozzles'
    if not f.header_known:
        e.append(ev(crit, 'no width model or coolant header data', 'match', 'NOT_OBSERVED',
                    basis='input'))
    elif not f.positions:
        e.append(ev(crit, f'positions not observed (model: {_fmt_pos(f.l1_predicted)})',
                    'match', 'NOT_OBSERVED'))
    elif f.l1_intervals:
        e.append(_interval_match_ev(f, crit))
    else:
        hits = _match_any(f.l1_predicted, f.positions, f.tol)
        if hits:
            e.append(ev(crit, f'observed {_fmt_pos(hits)} on model {_fmt_pos(f.l1_predicted)} '
                        f'({f.l1_source})', f'within {f.tol:.3g} m ({f.tol_basis})', 'SUPPORTS',
                        'strong'))
        else:
            e.append(ev(crit, f'no observed position near {_fmt_pos(f.l1_predicted)} '
                        f'({f.l1_source})', f'within {f.tol:.3g} m', 'CONTRADICTS', 'weak'))
    e.append(_choice(o, 'lengthwise_continuity', 'continuity', 'continuous',
                     {'continuous': ('SUPPORTS', 'moderate'), 'both': ('SUPPORTS', 'moderate'),
                      'intermittent': ('CONTRADICTS', 'weak')}))
    e.append(_rule(o, 'positions_repeat_across_coils', 'positions repeat across coils', 'true',
                   ('SUPPORTS', 'moderate'), ('CONTRADICTS', 'moderate')))
    e.append(_rule(o, 'positions_change_after_work_roll_change',
                   'positions change after work-roll change', 'false (same place)',
                   ('CONTRADICTS', 'moderate'), ('SUPPORTS', 'moderate')))
    e.append(_spacing_multiple(f, f.nozzle_pitch, 'spacing vs nozzle pitch', 'moderate',
                               'nozzle pitch'))
    e.append(_choice(o, 'appearance', 'appearance', 'loose_or_buckle',
                     {'loose_or_buckle': ('SUPPORTS', 'moderate'),
                      'stain': ('CONTRADICTS', 'weak'),
                      'crease_or_flute': ('CONTRADICTS', 'weak')}))
    bands = f.model_bands_at_positions()
    crit = 'model band at an observed position above the reporting threshold'
    if not f.width_ran and not f.width_ok:
        e.append(ev(crit, 'no width model', 'latent or manifest band', 'NOT_OBSERVED',
                    basis='input'))
    elif not f.shape_ok:
        e.append(ev(crit, f'model not assessable ({f.model_reason})', 'latent or manifest band',
                    'NEUTRAL', basis='model not assessable'))
    elif not f.positions:
        e.append(ev(crit, 'positions not observed', 'latent or manifest band', 'NOT_OBSERVED'))
    else:
        reported = [(x, s, r) for x, s, r in bands if s != 'BELOW_REPORTING_THRESHOLD']
        if reported:
            e.append(ev(crit, '; '.join(f'{x:.4g} m: {s} / {r}' for x, s, r in reported),
                        'latent or manifest band', 'SUPPORTS', 'moderate', 'model'))
        else:
            e.append(ev(crit, 'no model stripe band at the observed positions',
                        'latent or manifest band', 'NEUTRAL', basis='model'))
    states = [(s, r) for _, s, r in bands if s != 'BELOW_REPORTING_THRESHOLD']
    e += _tension_release_rules(f, states, 'steady model band',
                                None if f.shape_ok else f.model_reason)
    e.append(_worse_thin(o, 'weak', 'relative thickness error and buckling stress'))
    e.append(_choice(o, 'faces', 'faces', 'both', {'both': ('SUPPORTS', 'weak')}))
    # SPEC9 9.4 extensions [D]: a thermal stripe follows heat input slowly (minutes), so speed
    # tracking neither supports nor contradicts it; a band that goes with wiper cleaning points
    # to wiper debris rather than to the spray
    e.append(_rule(o, 'tracks_speed_changes', 'tracks speed changes',
                   'n/a (a thermal stripe follows the heat input slowly)', None, None))
    e.append(_rule(o, 'changes_after_roll_wiper_cleaning', 'changes after roll wiper cleaning',
                   'false (a wiper-debris band would)', ('CONTRADICTS', 'weak'), None))
    pred = {'model_positions_m': f.l1_predicted, 'model_position_source': f.l1_source,
            'position_tolerance_m': f.tol, **_interval_pred(f), 'steady_model_bands': [
                {'position_m': x, 'state': s, 'state_after_tension_release': r}
                for x, s, r in f.steady_bands]}
    return e, pred


def _h_zone(f):
    o = f.obs
    e = [_orientation(o)]
    e.append(_choice(o, 'lengthwise_continuity', 'continuity', 'intermittent or both',
                     {'intermittent': ('SUPPORTS', 'strong'), 'both': ('SUPPORTS', 'strong'),
                      'continuous': ('CONTRADICTS', 'moderate')}))
    e.append(_rule(o, 'changes_with_coolant_zone_switching', 'changes with coolant zone switching',
                   'true', ('SUPPORTS', 'strong'), ('CONTRADICTS', 'strong')))
    d = o['intermittent_duration_s']
    lives = [(x['visible_time_s'], x['visible_time_basis']) for x in f.events
             if x.get('visible_time_s')]
    bounds = [x['visible_time_lower_bound_s'] for x in f.events
              if x.get('visible_time_lower_bound_s') and not x.get('visible_time_s')]
    crit = 'intermittent duration vs model visible time'
    no_shape = [x for x in f.events if x.get('shape_error')]
    if d is None:
        e.append(ev(crit, 'not observed', 'within 0.3-3 x model visible time', 'NOT_OBSERVED'))
    elif f.events and not lives and not bounds and len(no_shape) == len(f.events):
        e.append(ev(crit, f'{d:.4g} s; model visible time not assessable '
                    f'({no_shape[0]["shape_error"]})', 'within 0.3-3 x model visible time',
                    'NEUTRAL', basis='model not assessable'))
    elif not lives and bounds:
        e.append(ev(crit, f'{d:.4g} s; model visible time beyond the simulated recovery (> '
                    f'{", ".join(f"{b:.4g} s" for b in bounds)})',
                    'within 0.3-3 x model visible time', 'NEUTRAL', basis='model'))
    elif lives:
        ok = [L for L, _ in lives if 0.3 * L <= d <= 3 * L]
        e.append(ev(crit, f'{d:.4g} s; model visible time '
                    + ', '.join(f'{L:.4g} s ({b})' for L, b in lives),
                    'within 0.3-3 x model visible time', 'SUPPORTS' if ok else 'NEUTRAL',
                    'moderate' if ok else None, 'model'))
    elif f.events:
        # review finding: simulated events that never make a reportable band (or a mix of
        # those and shape errors) are model output, not 'no model events': no literature
        # support; the model amplitude is not trusted enough to contradict either
        def state(x):
            if x.get('shape_error'):
                return f'shape error: {x["shape_error"]}'
            return (f'{x.get("peak_state_with_feedback")} in the mill / '
                    f'{x.get("peak_state_after_tension_release")} after release')
        txt = '; '.join(f'{x.get("label") or "event " + str(x.get("index"))}: {state(x)}'
                        for x in f.events)
        e.append(ev(crit, f'{d:.4g} s; the supplied model events produce no reportable band '
                    f'(no visible time) - {txt}', 'within 0.3-3 x model visible time',
                    'NEUTRAL', basis='model'))
    else:
        lo, hi = LITERATURE_BAND_LIFE_S
        ok = 0.3 * lo <= d <= 3 * hi
        e.append(ev(crit, f'{d:.4g} s; no model events (literature {lo:g}-{hi:g} s)',
                    f'within 0.3-3 x {lo:g}-{hi:g} s', 'SUPPORTS' if ok else 'NEUTRAL',
                    'weak' if ok else None))
    crit = 'band positions vs event nozzle positions'
    if not f.event_positions:
        e.append(ev(crit, 'no zone-switching events supplied', 'match', 'NOT_OBSERVED',
                    basis='input'))
    elif not f.positions:
        e.append(ev(crit, f'positions not observed (events at {_fmt_pos(f.event_positions)})',
                    'match', 'NOT_OBSERVED'))
    else:
        hits = _match_any(f.event_positions, f.positions, f.tol)
        e.append(ev(crit, f'observed {_fmt_pos(hits)} on events {_fmt_pos(f.event_positions)}'
                    if hits else f'no observed position near {_fmt_pos(f.event_positions)}',
                    f'within {f.tol:.3g} m', 'SUPPORTS' if hits else 'NEUTRAL',
                    'strong' if hits else None))
    pitch = f.zone_pitch if f.zone_pitch is not None else f.nozzle_pitch
    e.append(_spacing_multiple(f, pitch, 'spacing vs cooling-zone (or nozzle) pitch', 'weak',
                               'cooling-zone pitch' if f.zone_pitch is not None
                               else 'nozzle pitch'))
    e.append(_rule(o, 'positions_repeat_across_coils', 'positions repeat across coils',
                   'false (positions wander with the controller)', None, ('SUPPORTS', 'weak')))
    e.append(_choice(o, 'appearance', 'appearance', 'loose_or_buckle or tight',
                     {'loose_or_buckle': ('SUPPORTS', 'weak'), 'tight': ('SUPPORTS', 'weak')}))
    e.append(_worse_thin(o, 'weak', 'manifest threshold falls with gauge'))
    states = [(UNDECIDED_IN_MILL if x.get('label') in f.undecided_events
               else x['peak_state_with_feedback'], x['peak_state_after_tension_release'])
              for x in f.events
              if x.get('peak_state_with_feedback') not in (None, 'BELOW_REPORTING_THRESHOLD')]
    e += _tension_release_rules(f, states, 'event peak band',
                                f'shape chain: {no_shape[0]["shape_error"]}'
                                if f.events and len(no_shape) == len(f.events) else
                                (f.model_reason if f.width_ran and not f.width_ok else None))
    pred = {'event_positions_m': f.event_positions,
            'events': [{k: x.get(k) for k in ('index', 'label', 'monitor_position_m',
                                              'peak_deviation_m',
                                              'time_to_manifest_threshold_s', 'band_life_s',
                                              'band_life_basis', 'visible_time_s',
                                              'visible_time_basis', 'peak_state_with_feedback',
                                              'peak_state_after_tension_release')}
                       for x in f.events],
            'literature_band_life_s': list(LITERATURE_BAND_LIFE_S)}
    return e, pred


def _h_roll_surface(f):
    o = f.obs
    e = [_orientation(o)]
    ch, dis = o['positions_change_after_work_roll_change'], o['disappears_after_work_roll_change']
    crit = 'positions change / band disappears after work-roll change'
    # SPEC9 9.4: backup-roll lines are printed through the work roll onto the strip, so with a
    # band that disappears after a BACKUP-roll change, persistence across a work-roll change
    # is expected for this hypothesis and must not count as a strong contradiction
    bur = o['disappears_after_backup_roll_change'] is True
    why = ('; band disappeared after a backup-roll change (backup-roll lines printed through '
           'the work roll persist across a work-roll change), so downgraded to weak'
           if bur else '')
    if ch is not None:
        e.append(ev(crit, f'positions change: {str(ch).lower()}' + ('' if ch else why), 'true',
                    'SUPPORTS' if ch else 'CONTRADICTS',
                    'strong' if ch or not bur else 'weak'))
    elif dis is not None:
        e.append(ev(crit, f'disappears after work-roll change: {str(dis).lower()}'
                    + ('' if dis else why), 'true', 'SUPPORTS' if dis else 'CONTRADICTS',
                    'strong' if dis else ('weak' if bur else 'moderate')))
    else:
        e.append(ev(crit, 'not observed', 'true', 'NOT_OBSERVED'))
    crit = 'follows previous strip edges / two-tone position'
    fe = o['follows_previous_strip_edges']
    hits = _match_any(f.two_tone, f.positions, f.tol)
    if fe or hits:
        why = []
        if fe:
            why.append('follows previous strip edges: true')
        if hits:
            why.append(f'observed {_fmt_pos(hits)} on two-tone {_fmt_pos(f.two_tone)}')
        e.append(ev(crit, '; '.join(why), 'true or on a two-tone position', 'SUPPORTS',
                    'strong'))
    elif fe is None and not (f.two_tone and f.positions):
        e.append(ev(crit, 'not observed', 'true or on a two-tone position', 'NOT_OBSERVED'))
    else:
        e.append(ev(crit, f'follows previous edges: {fe}; two-tone {_fmt_pos(f.two_tone)}',
                    'true or on a two-tone position', 'NEUTRAL'))
    e.append(_rule(o, 'positions_repeat_across_coils', 'positions repeat across coils', 'true',
                   ('SUPPORTS', 'moderate'), None))
    e.append(_choice(o, 'lengthwise_continuity', 'continuity', 'continuous',
                     {'continuous': ('SUPPORTS', 'moderate'),
                      'intermittent': ('CONTRADICTS', 'moderate')}))
    e.append(_choice(o, 'appearance', 'appearance', 'gloss_or_shade',
                     {'gloss_or_shade': ('SUPPORTS', 'moderate'),
                      'loose_or_buckle': ('CONTRADICTS', 'weak')}))
    e.append(_choice(o, 'faces', 'faces', 'one', {'one': ('SUPPORTS', 'moderate')}))
    e.append(_rule(o, 'changes_with_coolant_zone_switching', 'changes with coolant zone switching',
                   'false', ('CONTRADICTS', 'moderate'), None))
    # SPEC9 9.4 extensions [V S25, S17]: wiper debris, wide coil after narrow, backup-roll lines
    e.append(_rule(o, 'changes_after_roll_wiper_cleaning', 'changes after roll wiper cleaning',
                   'true (wiper debris)', ('SUPPORTS', 'strong'), ('CONTRADICTS', 'weak')))
    e.append(_rule(o, 'appeared_after_narrower_coil', 'appeared after a narrower coil',
                   'true (wide coil rolled after a narrow one)', ('SUPPORTS', 'strong'), None))
    e.append(_rule(o, 'disappears_after_backup_roll_change',
                   'disappears after backup-roll change',
                   'true (backup-roll lines printed through the work roll)',
                   ('SUPPORTS', 'moderate'), None))
    return e, {'two_tone_positions_m': f.two_tone,
               'note': 'settle by roll inspection and a work-roll change test'}


# SPEC20 part 1: printed final-pass feeds 9-53 mm [RG5; RG7 computed]; ceiling set just above
# the largest, an analyst choice [D]
FEED_MARK_SPACING_CEILING_M = 0.060
FEED_RANGE_NOTE = (
    'Printed final-pass traverse feeds per roll revolution: 9-25 mm on an aluminium cold-mill '
    'roll [RG5] and 24-53 mm on a foil roll [RG7, computed from the printed settings]; the law '
    'pitch = traverse per roll revolution is confirmed [RG8 FT, RG11 VP]. A wide, irregular '
    'spiral from table float does not follow the feed law and belongs with roll_surface_band '
    '[RG8 FT].')


def _h_grinding(f):
    o = f.obs
    e = [_orientation(o)]
    crit = 'spacing vs grinding feed pitch (1-3 x, within 10 %)'
    p = f.feed_pitch
    if not f.grinding_supplied or p is None:
        e.append(ev(crit, 'no grinding data', 'match', 'NOT_OBSERVED', basis='input'))
    elif f.gaps is None:
        e.append(ev(crit, f'spacing not observed (feed pitch {p * 1e3:.4g} mm)', 'match',
                    'NOT_OBSERVED'))
    else:
        notes, ok = [], True
        for g in f.gaps:
            m = min(3, max(1, round(g / p)))
            dev = g / (m * p) - 1
            notes.append(f'{g * 1e3:.4g} mm = {m} x pitch {dev:+.1%}')
            ok = ok and abs(dev) <= 0.10
        e.append(ev(crit, '; '.join(notes) + f' (feed pitch {p * 1e3:.4g} mm)',
                    'every gap within 10 % of 1-3 x feed pitch', 'SUPPORTS' if ok else
                    'CONTRADICTS', 'strong' if ok else 'moderate'))
    ceil_mm = f'{FEED_MARK_SPACING_CEILING_M * 1e3:.0f} mm'
    crit = f'regular fine spacing (CV < 0.15, spacing < {ceil_mm})'
    sp = f.spacing
    if sp is None or len(sp['gaps_m']) < 2:
        e.append(ev(crit, 'fewer than three observed positions', f'regular and < {ceil_mm}',
                    'NOT_OBSERVED'))
    else:
        spacing = o['band_spacing_m'] if o['band_spacing_m'] is not None else sp['mean_gap_m']
        ok = (sp['coefficient_of_variation'] < 0.15
              and spacing < FEED_MARK_SPACING_CEILING_M)
        e.append(ev(crit, f'CV {sp["coefficient_of_variation"]:.3f}, spacing '
                    f'{spacing * 1e3:.4g} mm', f'regular and < {ceil_mm}',
                    'SUPPORTS' if ok else 'NEUTRAL', 'weak' if ok else None))
    e.append(_rule(o, 'positions_change_after_work_roll_change',
                   'positions change after work-roll change', 'true',
                   ('SUPPORTS', 'moderate'), ('CONTRADICTS', 'strong')))
    e.append(_choice(o, 'appearance', 'appearance', 'gloss_or_shade',
                     {'gloss_or_shade': ('SUPPORTS', 'moderate')}))
    e.append(_choice(o, 'lengthwise_continuity', 'continuity', 'continuous',
                     {'continuous': ('SUPPORTS', 'weak')}))
    return e, {'grinding_feed_pitch_m': p, 'feed_range_note': FEED_RANGE_NOTE}


def _h_ridge(f):
    o = f.obs
    e = [_orientation(o)]
    e.append(_rule(o, 'positions_repeat_across_coils', 'positions repeat across coils',
                   'false (fixed to the incoming coil, not the mill)', ('CONTRADICTS', 'moderate'),
                   ('SUPPORTS', 'moderate')))
    e.append(_rule(o, 'positions_change_after_work_roll_change',
                   'positions change after work-roll change', 'false',
                   ('CONTRADICTS', 'weak'), None))
    e.append(_rule(o, 'worse_toward_outer_wraps', 'worse toward outer wraps', 'true',
                   ('SUPPORTS', 'strong'), ('CONTRADICTS', 'moderate')))
    crit = 'band positions vs supplied incoming ridges'
    rpos = [r['position_m'] for r in f.ridges]
    if not f.ridge_supplied:
        e.append(ev(crit, 'no incoming ridges supplied', 'match', 'NOT_OBSERVED', basis='input'))
    elif not f.positions:
        e.append(ev(crit, f'positions not observed (ridges at {_fmt_pos(rpos)})', 'match',
                    'NOT_OBSERVED'))
    else:
        hits = _match_any(rpos, f.positions, f.tol)
        e.append(ev(crit, f'observed {_fmt_pos(hits)} on ridges {_fmt_pos(rpos)}' if hits
                    else f'no observed position near {_fmt_pos(rpos)}', f'within {f.tol:.3g} m',
                    'SUPPORTS' if hits else 'NEUTRAL', 'strong' if hits else None))
    coils = [r['coil'] for r in f.ridges if r.get('coil')]
    crit = 'model coil build-up of a supplied ridge'
    # SPEC9 9.1: without a bite the exit ridge is the proportional-transfer estimate, so its
    # coil result supports only weakly and never contradicts
    estimate = any(r.get('transfer_basis') == 'PROPORTIONAL_TRANSFER_LIMIT_NO_BITE'
                   for r in f.ridges if r.get('coil'))
    note = ' (exit ridge from the proportional-transfer estimate, no bite)' if estimate else ''
    if not coils:
        e.append(ev(crit, 'no ridge with coil data', 'RIDGE_YIELDS_STRIP', 'NOT_OBSERVED',
                    basis='input'))
    elif any(c['status'] == 'RIDGE_YIELDS_STRIP' for c in coils):
        e.append(ev(crit, ', '.join(c['status'] for c in coils) + note, 'RIDGE_YIELDS_STRIP',
                    'SUPPORTS', 'weak' if estimate else 'moderate', 'model'))
    elif estimate:
        e.append(ev(crit, ', '.join(c['status'] for c in coils) + note, 'RIDGE_YIELDS_STRIP',
                    'NEUTRAL', basis='model not assessable'))
    else:
        e.append(ev(crit, ', '.join(c['status'] for c in coils), 'RIDGE_YIELDS_STRIP',
                    'CONTRADICTS', 'weak', 'model'))
    crit = 'intermittent band with partial affected coil length'
    c = o['lengthwise_continuity']
    fr = [x['affected_length_fraction'] for x in coils]
    if c is None:
        e.append(ev(crit, 'continuity not observed', 'both/intermittent, fraction 0.05-0.95',
                    'NOT_OBSERVED'))
    elif c in ('both', 'intermittent') and any(0.05 <= x <= 0.95 for x in fr):
        e.append(ev(crit, f'{c}; affected length fraction {", ".join(f"{x:.3g}" for x in fr)}',
                    'both/intermittent, fraction 0.05-0.95', 'SUPPORTS', 'weak'))
    else:
        e.append(ev(crit, f'{c}; fractions {fr}', 'both/intermittent, fraction 0.05-0.95',
                    'NEUTRAL'))
    e.append(_worse_thin(o, 'moderate', 'critical ridge height scales with gauge'))
    e.append(_rule(o, 'visible_only_after_tension_release', 'visible only after tension release',
                   'true', ('SUPPORTS', 'weak'), None))
    return e, {'ridges': [{k: r.get(k) for k in ('position_m', 'exit_ridge_height_m', 'state')}
                          | {'coil_status': (r.get('coil') or {}).get('status')}
                          for r in f.ridges]}


def _h_troughs(f):
    o = f.obs
    e = [_orientation(o)]
    crit = 'spacing vs trough wavelength'
    tr = f.troughs or {}
    lams = [(n, tr[n]['wrinkle_wavelength_m']) for n in ('entry_span', 'exit_span')
            if isinstance(tr.get(n), dict) and tr[n].get('wrinkle_wavelength_m')]
    if not lams:
        e.append(ev(crit, 'no trough model', '0.5-2 x wavelength', 'NOT_OBSERVED',
                    basis='input'))
    elif f.gaps is None:
        e.append(ev(crit, 'spacing not observed', '0.5-2 x wavelength', 'NOT_OBSERVED'))
    else:
        s = o['band_spacing_m'] if o['band_spacing_m'] is not None else \
            sum(f.gaps) / len(f.gaps)
        ratios = [(n, s / lam) for n, lam in lams]
        txt = f'spacing {s * 1e3:.4g} mm; ' + ', '.join(f'{n}: {r:.3g} x wavelength'
                                                        for n, r in ratios)
        # review fix: a trough spacing needs a stated spacing or at least two regular gaps
        # (three or more bands, CV <= 0.1); one gap, or irregular gaps, between bands that may
        # have different causes cannot establish one
        established = (o['band_spacing_m'] is not None
                       or (len(f.gaps) >= 2 and bool(f.spacing and f.spacing.get('regular'))))
        if not established:
            why = ('one gap between two bands cannot establish a spacing' if len(f.gaps) < 2
                   else 'irregular gaps cannot establish a spacing')
            txt += f' ({why})'
        if any(0.5 <= r <= 2 for _, r in ratios):
            e.append(ev(crit, txt, '0.5-2 x wavelength (either span)', 'SUPPORTS',
                        'strong' if established else 'weak'))
        elif all(r < 0.25 or r > 4 for _, r in ratios) and established:
            e.append(ev(crit, txt, '0.5-2 x wavelength (outside a factor 4 contradicts)',
                        'CONTRADICTS', 'moderate'))
        else:
            e.append(ev(crit, txt, '0.5-2 x wavelength', 'NEUTRAL'))
    e.append(_choice(o, 'appearance', 'appearance', 'crease_or_flute',
                     {'crease_or_flute': ('SUPPORTS', 'strong'),
                      'stain': ('CONTRADICTS', 'moderate')}))
    e.append(_rule(o, 'changes_with_tension', 'changes with tension', 'true',
                   ('SUPPORTS', 'strong'), ('CONTRADICTS', 'strong')))
    crit = 'model trough status (either span)'
    sts = [tr[n]['status'] for n in ('entry_span', 'exit_span') if isinstance(tr.get(n), dict)]
    valid = [s for s in sts if s not in ('REJECTED', 'NOT_ASSESSABLE')]
    # SPEC19 package 12: statuses from a stress computed from span_alignment (no supplied
    # plant stress) count only a little and never against troughs
    computed = [tr[n]['status'] for n in ('entry_span', 'exit_span')
                if isinstance(tr.get(n), dict)
                and tr[n].get('lateral_stress_basis') == SPAN_LATERAL_BASIS_COMPUTED]
    expected = ('TROUGHS_EXPECTED', 'ROLLER_WRINKLE_EXPECTED')
    if computed:
        txt = f'{", ".join(sts)} {SPAN_COMPUTED_OBSERVED_NOTE}'
        if any(s in expected for s in computed):
            e.append(ev(crit, txt, 'TROUGHS_EXPECTED', 'SUPPORTS', 'weak', 'model'))
        else:
            e.append(ev(crit, txt, 'TROUGHS_EXPECTED', 'NEUTRAL', basis='model'))
    elif any(s in expected for s in valid):
        e.append(ev(crit, ', '.join(sts), 'TROUGHS_EXPECTED', 'SUPPORTS', 'moderate', 'model'))
    elif valid and all(s == 'BELOW_TROUGH_THRESHOLD' for s in valid):
        e.append(ev(crit, ', '.join(sts), 'TROUGHS_EXPECTED', 'CONTRADICTS', 'weak', 'model'))
    else:
        e.append(ev(crit, ', '.join(sts) or 'no trough model',
                    'TROUGHS_EXPECTED (needs lateral_compressive_stress_pa)', 'NOT_OBSERVED',
                    basis='input'))
    e.append(_choice(o, 'lengthwise_continuity', 'continuity', 'intermittent or both',
                     {'intermittent': ('SUPPORTS', 'weak'), 'both': ('SUPPORTS', 'weak')}))
    e.append(_worse_thin(o, 'moderate', 'trough threshold proportional to gauge'))
    e.append(_rule(o, 'positions_change_after_work_roll_change',
                   'positions change after work-roll change', 'false',
                   ('CONTRADICTS', 'weak'), None))
    # SPEC9 9.4 extensions [V S25]: creasing from ironing-roll pressure imbalance; creasing
    # possible at any exit gauge below 50 um; troughs need tension (a crease from a local loose
    # band is the exception, so the contradiction stays weak)
    e.append(_rule(o, 'changes_with_ironing_roll_pressure',
                   'changes with ironing-roll pressure', 'true', ('SUPPORTS', 'moderate'), None))
    h = f.exit_thickness
    gauge = ev('exit gauge (creasing possible below 50 um)', f'{h * 1e6:.4g} um',
               '< 50 um', 'SUPPORTS' if h < 50e-6 else 'NEUTRAL',
               'weak' if h < 50e-6 else None, 'input')
    e.append(_rule(o, 'worse_at_lower_tension', 'worse at lower tension',
                   'false (troughs need tension; a crease from a loose band is the exception)',
                   ('CONTRADICTS', 'weak'), None))
    e.append(_gate_gauge_support(e, gauge))
    return e, {'trough_wavelengths_m': {n: lam for n, lam in lams}, 'trough_status': sts}


def _h_profile(f):
    o = f.obs
    e = [_orientation(o)]
    crit = 'crown change vs Shohet-Townsend dead band'
    if f.crown_class is None:
        e.append(ev(crit, 'entry / gap crowns or heredity coefficient not supplied',
                    'outside the dead band', 'NOT_OBSERVED', basis='input'))
    elif f.crown_class == 'WITHIN_DEAD_BAND':
        e.append(ev(crit, f.crown_class, 'outside the dead band', 'CONTRADICTS', 'moderate',
                    'model'))
    else:
        e.append(ev(crit, f.crown_class, 'outside the dead band', 'SUPPORTS', 'strong', 'model'))
    crit = 'band positions: edges or centre vs spread across the width'
    pos = f.positions
    if not pos:
        e.append(ev(crit, 'positions not observed', 'all near the edges or all near the centre',
                    'NOT_OBSERVED'))
    elif f.strip_centre is None:
        e.append(ev(crit, 'strip position on the barrel unknown', 'edges or centre',
                    'NOT_OBSERVED', basis='input'))
    else:
        c, wd = f.strip_centre, f.strip_width
        lim = EDGE_OR_CENTRE_FRACTION * wd
        edge = [x for x in pos if wd / 2 - abs(x - c) <= lim]
        centre = [x for x in pos if abs(x - c) <= lim]
        interior = [x for x in pos if x not in edge and x not in centre]
        if len(edge) == len(pos) or len(centre) == len(pos):
            e.append(ev(crit, f'{_fmt_pos(pos)} (strip {c - wd / 2:.4g}-{c + wd / 2:.4g} m)',
                        'all within 15 % of the width of an edge or of the centre', 'SUPPORTS',
                        'moderate'))
        elif len(interior) >= 2:
            e.append(ev(crit, f'{len(interior)} interior positions {_fmt_pos(interior)}',
                        'all near edges or centre', 'CONTRADICTS', 'moderate'))
        else:
            e.append(ev(crit, _fmt_pos(pos), 'all near edges or centre', 'NEUTRAL'))
    bw = o['band_width_m']
    crit = 'band width'
    if bw is None:
        e.append(ev(crit, 'not observed', '> 150 mm', 'NOT_OBSERVED'))
    elif bw > 0.150:
        e.append(ev(crit, f'{bw * 1e3:.4g} mm', '> 150 mm', 'SUPPORTS', 'weak'))
    elif bw < 0.060:
        e.append(ev(crit, f'{bw * 1e3:.4g} mm', '> 150 mm (< 60 mm contradicts)',
                    'CONTRADICTS', 'weak'))
    else:
        e.append(ev(crit, f'{bw * 1e3:.4g} mm', '> 150 mm', 'NEUTRAL'))
    e.append(_choice(o, 'appearance', 'appearance', 'loose_or_buckle',
                     {'loose_or_buckle': ('SUPPORTS', 'moderate')}))
    e.append(_rule(o, 'visible_only_after_tension_release', 'visible only after tension release',
                   'true', ('SUPPORTS', 'weak'), None))
    e.append(_worse_thin(o, 'moderate', 'dead band shrinks as (h/w)^1.86'))
    return e, {'crown_classification': f.crown_class}


def _h_heat_streak(f):
    o = f.obs
    e = [_orientation(o)]
    e.append(_choice(o, 'appearance', 'appearance', 'gloss_or_shade',
                     {'gloss_or_shade': ('SUPPORTS', 'moderate'),
                      'crease_or_flute': ('CONTRADICTS', 'moderate')}))
    e.append(_rule(o, 'gauge_variation_detected', 'gauge variation', 'not detected', None,
                   ('SUPPORTS', 'weak')))
    e.append(_rule(o, 'positions_repeat_across_coils', 'positions repeat across coils', 'false',
                   ('CONTRADICTS', 'weak'), ('SUPPORTS', 'moderate')))
    e.append(_choice(o, 'lengthwise_continuity', 'continuity', 'intermittent or both',
                     {'intermittent': ('SUPPORTS', 'moderate'), 'both': ('SUPPORTS', 'moderate')}))
    e.append(_rule(o, 'worse_at_higher_speed', 'worse at higher speed', 'true',
                   ('SUPPORTS', 'moderate'), None))
    crit = 'tribology regime / exit strip temperature at the operating point'
    pr = f.process or {}
    fr = pr.get('friction') if isinstance(pr, dict) else None
    ht = pr.get('heating') if isinstance(pr, dict) else None
    regime = (fr or {}).get('operating', {}).get('regime') if isinstance(fr, dict) else None
    hot = None
    if isinstance(ht, dict) and isinstance(ht.get('operating'), dict):
        op = ht['operating']
        if op.get('temperature_limit_k') is not None and 'exit_temperature_k' in op:
            hot = op['exit_temperature_k'] > op['temperature_limit_k']
    k_regime = len(e)
    # SPEC17 (BT-G8, X21): the film-ratio label no longer supports. A film ratio below 1 is
    # normal mixed-regime operation (substantial asperity contact, a good roll imprint)
    # [BT-S3 EX, BT-S9 EX]; only an exit temperature above the supplied limit supports. The
    # film-collapse test of the gap study (film against additive length or contact
    # temperature) is NOT built: it needs BT-G3 / BT-G11.
    expected = ('above the temperature limit (a film ratio below 1 is normal mixed-regime '
                'operation and no longer counts [BT-S3 EX, BT-S9 EX])')
    if regime is None and hot is None:
        e.append(ev(crit, 'no tribology', expected, 'NOT_OBSERVED', basis='input'))
    elif hot:
        e.append(ev(crit, f'regime {regime}; exit temperature above limit: {hot}', expected,
                    'SUPPORTS', 'weak', 'model'))
    else:
        e.append(ev(crit, f'regime {regime}; exit temperature above limit: {hot}', expected,
                    'NEUTRAL', basis='model'))
    e.append(_rule(o, 'positions_change_after_work_roll_change',
                   'positions change after work-roll change', 'false',
                   ('CONTRADICTS', 'weak'), None))
    # SPEC9 9.4 extensions: a friction / oil-film band (no roll bump) tracks speed [V S17 for
    # the roughness cause; mechanism D]; a film comparable to the roughness makes friction
    # sensitive to local differences [V S11 for the film ratios; rule D]
    e.append(_rule(o, 'tracks_speed_changes', 'tracks speed changes', 'true',
                   ('SUPPORTS', 'strong'), ('CONTRADICTS', 'weak')))
    crit = 'film ratio at the operating point (0.3-3: friction sensitive to local differences)'
    lam = f.film_ratio
    k_film = len(e)
    if lam is None:
        e.append(ev(crit, 'no lubrication or tribology data', '0.3-3', 'NOT_OBSERVED',
                    basis='input'))
    else:
        ok = 0.3 <= lam <= 3
        e.append(ev(crit, f'oil film ÷ roughness = {lam:.3g} ({f.film_basis})', '0.3-3',
                    'SUPPORTS' if ok else 'NEUTRAL', 'weak' if ok else None, 'model'))
    e.append(_rule(o, 'changes_with_exit_air_blowoff', 'changes with exit air blow-off',
                   'n/a', None, None))
    # SPEC9 rule change (same gate as the foil gauge items): the operating-point regime and
    # film ratio describe the whole pass, not a band; at foil gauge they hold on practically
    # every pass, so they count only with a band-specific supporting observation
    for k in (k_regime, k_film):
        e[k] = _gate_gauge_support(e, e[k])
    return e, {'regime_at_operating_point': regime, 'exit_temperature_above_limit': hot,
               'film_ratio_at_operating_point': lam, 'film_ratio_basis': f.film_basis}


GAUGE_GATE_NOTE = ('; counted only with a band-specific supporting observation (rule change, '
                   'SPEC9 review: this case-wide quantity is shared by every band of the pass, '
                   'so on its own it made this hypothesis lead from the orientation alone)')


def _gate_gauge_support(e, item):
    """SPEC9 rule change: a SUPPORTS from a case-wide quantity (the exit gauge, basis 'input';
    the operating-point film ratio / tribology regime, basis 'model') counts only when
    the hypothesis also has a SUPPORTS from a plant observation other than the orientation
    (shared by the whole lengthwise family); otherwise it is reported as NEUTRAL. Gauge
    contradictions are kept."""
    if item['verdict'] != 'SUPPORTS':
        return item
    specific = any(x['verdict'] == 'SUPPORTS' and x['basis'] == 'observation'
                   and x['criterion'] != 'orientation' for x in e)
    if specific:
        return item
    return ev(item['criterion'], item['observed'] + GAUGE_GATE_NOTE, item['expected'],
              'NEUTRAL', basis=item['basis'])


def _tl_published():
    """(pitch low, pitch high, onset gauge, source id, read status) from the catalogue."""
    vals = band_products.TENSION_LINES.values
    pitch = next(v for v in vals if v.unit == 'm' and v.low is not None)
    onset = next(v for v in vals if v.low is None)
    sid = band_products.TENSION_LINES.sources[0]
    return pitch.low, pitch.high, onset.high, sid, band_products.sources()[sid].read_status


def _h_tension_lines(f):
    """Foil tension lines: a PUBLISHED DESCRIPTION, not a model (SPEC9 9.4, revised in SPEC12
    B3 from the catalogue's ``TENSION_LINES`` [BF-S21, excerpt]: longitudinal stripes at
    5-20 mm pitch that appear below 15 um and worsen as gauge falls; also [V S27, S28]; rule
    weights D)."""
    o = f.obs
    e = [_orientation(o)]
    p_lo, p_hi, onset, sid, rs = _tl_published()
    cite = f'[{sid}, {rs}]'
    crit = f'band spacing {p_lo * 1e3:.3g}-{p_hi * 1e3:.3g} mm, regular {cite}'
    exp = (f'regular {p_lo * 1e3:.3g}-{p_hi * 1e3:.3g} mm (published pitch); 3-30 mm or '
           'irregular weak; > 60 mm contradicts weakly')
    if f.gaps is None:
        e.append(ev(crit, 'spacing not observed', exp, 'NOT_OBSERVED'))
    else:
        stated = o['band_spacing_m'] is not None
        sp_ = o['band_spacing_m'] if stated else sum(f.gaps) / len(f.gaps)
        regular = stated or bool(f.spacing and f.spacing.get('regular'))
        txt = (f'{sp_ * 1e3:.4g} mm ({f.gap_basis}'
               + ('' if stated else f', {"regular" if regular else "irregular"} gaps') + ')')
        if p_lo <= sp_ <= p_hi and regular:
            e.append(ev(crit, txt, exp, 'SUPPORTS', 'strong'))
        elif 0.003 <= sp_ <= 0.030:
            e.append(ev(crit, txt, exp, 'SUPPORTS', 'weak'))
        elif sp_ > 0.060:
            e.append(ev(crit, txt, exp, 'CONTRADICTS', 'weak'))
        else:
            e.append(ev(crit, txt, exp, 'NEUTRAL'))
    h = f.exit_thickness
    crit = f'exit gauge (tension lines appear below {onset * 1e6:.3g} um {cite})'
    txt = f'{h * 1e6:.4g} um'
    exp = (f'< {onset * 1e6:.3g} um moderate [{sid}, S27]; {onset * 1e6:.3g}-30 um weak '
           '[S28]; > 100 um contradicts')
    if h < onset:
        gauge = ev(crit, txt, exp, 'SUPPORTS', 'moderate', 'input')
    elif h <= 30e-6:
        gauge = ev(crit, txt, exp, 'SUPPORTS', 'weak', 'input')
    elif h > 100e-6:
        gauge = ev(crit, txt, exp, 'CONTRADICTS', 'moderate', 'input')
    else:
        gauge = ev(crit, txt, exp, 'NEUTRAL', basis='input')
    k_gauge = len(e)
    e.append(gauge)
    e.append(_rule(o, 'worse_at_lower_tension', 'worse at lower tension', 'true',
                   ('SUPPORTS', 'strong'), ('CONTRADICTS', 'strong')))
    crit = 'changes with tension'
    if o['worse_at_lower_tension'] is not None:
        v = o['changes_with_tension']
        e.append(ev(crit, 'not observed' if v is None else str(v).lower(),
                    'true (only used when worse_at_lower_tension is not observed)',
                    'NOT_OBSERVED' if v is None else 'NEUTRAL'))
    else:
        e.append(_rule(o, 'changes_with_tension', crit, 'true', ('SUPPORTS', 'moderate'), None))
    e.append(_rule(o, 'changes_with_ironing_roll_pressure',
                   'changes with ironing-roll pressure', 'true', ('SUPPORTS', 'moderate'), None))
    e.append(_rule(o, 'changes_with_exit_air_blowoff', 'changes with exit air blow-off', 'true',
                   ('SUPPORTS', 'moderate'), None))
    e.append(_rule(o, 'positions_repeat_across_coils', 'positions repeat across coils',
                   'false', None, ('SUPPORTS', 'weak')))
    e.append(_choice(o, 'appearance', 'appearance', 'gloss_or_shade or crease_or_flute',
                     {'gloss_or_shade': ('SUPPORTS', 'weak'),
                      'crease_or_flute': ('SUPPORTS', 'weak'),
                      'loose_or_buckle': ('CONTRADICTS', 'weak'),
                      'stain': ('CONTRADICTS', 'weak')}))
    e.append(_worse_thin(o, 'weak', 'onset below about 15-30 um reported'))
    e[k_gauge] = _gate_gauge_support(e, e[k_gauge])
    return e, {'model': 'NONE: rule-based hypothesis, the tool has no physical model of '
                        'tension lines (5-20 mm pitch reported, vanishing above a threshold '
                        'tension)',
               'reported_pitch_m': [0.005, 0.020],
               'reported_onset_exit_gauge_m': [15e-6, 30e-6],
               'case_exit_thickness_m': h,
               'candidate_shell_buckling_pitch': candidate_tension_line_pitch(
                   h, f.radii, None if f.gaps is None else (
                       o['band_spacing_m'] if o['band_spacing_m'] is not None
                       else sum(f.gaps) / len(f.gaps)))}


def _h_stain(f):
    o = f.obs
    e = [_orientation(o)]
    e.append(_choice(o, 'appearance', 'appearance', 'stain',
                     {'stain': ('SUPPORTS', 'strong'),
                      'loose_or_buckle': ('CONTRADICTS', 'moderate'),
                      'crease_or_flute': ('CONTRADICTS', 'moderate')}))
    e.append(_choice(o, 'faces', 'faces', 'one', {'one': ('SUPPORTS', 'moderate')}))
    e.append(_choice(o, 'lengthwise_continuity', 'continuity', 'intermittent',
                     {'intermittent': ('SUPPORTS', 'weak')}))
    e.append(_rule(o, 'positions_repeat_across_coils', 'positions repeat across coils', 'true',
                   ('SUPPORTS', 'weak'), None))
    e.append(_rule(o, 'changes_with_tension', 'changes with tension', 'false',
                   ('CONTRADICTS', 'weak'), None))
    return e, {'note': 'no model quantity; settle by annealing a sample and checking wipers'}


LENGTHWISE_HYPOTHESES = (
    ('nozzle_thermal_stripe', 'Nozzle thermal stripe (blocked / partly blocked / mis-aimed)',
     'A blocked, partly blocked or mis-aimed nozzle leaves an under-cooled stripe; the work '
     'roll grows locally and over-rolls the strip there, giving a loose band (latent under '
     'tension, manifest once it buckles).',
     'Spray footprint check (pattern paper and the mill\'s own coolant, at standstill) and header '
     'inspection; compare the '
     'band positions on three consecutive coils with the nozzle positions on the barrel '
     'coordinate; shapemeter zone map.',
     ('clear or replace the blocked nozzle', 'check header pressure and filtration',
      'adjust spray overlap / offset angle')),
    ('cooling_zone_switching_transient', 'Cooling-zone switching transient',
     'Selective zone cooling (flatness control valves) or an intermittently blocking nozzle '
     'switches a zone off and on; each switch grows a thermal stripe for tens of seconds and '
     'it fades over about a minute after the zone returns: short-lived bands.',
     'Log the coolant valve states against the shapemeter zones and the band appearance '
     'times; compare the band duration with the valve-off intervals.',
     ('retune the flatness controller (zone dead band, rate limits)', 'check valve hysteresis '
      'and intermittent nozzle blockage', 'review the zone-to-nozzle mapping')),
    ('roll_surface_band', 'Roll-surface band (wear band, pick-up streak, two-tone step)',
     'A wear band, roll-coating (pick-up) streak, or a two-tone step at the edges of '
     'previously rolled narrower strip prints a band at a fixed width position until the '
     'work rolls are changed.',
     'Inspect the work-roll surface at the band positions; work-roll change test; compare the '
     'positions with the edges of earlier narrower widths.',
     ('change / regrind the work rolls', 'schedule wide-to-narrow', 'check roll coating')),
    ('grinding_feed_marks', 'Grinding feed marks',
     'Helical feed lines from the roll grinder; the lateral pitch is the traverse per roll '
     'revolution.',
     'Measure the band spacing and compare with the grinder traverse per revolution; inspect '
     'the roll surface; roll-change test.',
     ('change the grinding traverse / spark-out', 'regrind the work rolls')),
    ('incoming_ridge_coil_buildup', 'Incoming ridge, coil build-up',
     'A local high spot in the incoming profile stacks up lap by lap in the coil, stretches '
     'the band beyond yield, and leaves a tight-then-loose band, worse toward the outer laps.',
     'Entry profile scan of the incoming coil and an outside-profile scan of the wound coil; '
     'check whether the band is worse toward the outer laps and follows the incoming coil.',
     ('oscillate the winding (tracking offset)', 'lower the winding tension',
      'correct the upstream profile')),
    ('tension_troughs_or_creases', 'Tension troughs or creases',
     'Lateral buckling of thin strip under tension in a free span (troughs), which can be '
     'ironed into a crease on a roll.',
     'Vary the span tension and watch the bands; check roll alignment and crown of the '
     'deflector / idler rolls; measure the trough spacing.',
     ('align / re-crown the deflector rolls', 'adjust span tension',
      'shorten the free span')),
    ('profile_flatness_mismatch', 'Profile / flatness mismatch (edge wave, centre buckle)',
     'Relative crown change between entry and exit outside the Shohet-Townsend dead band: '
     'smooth edge waves or a centre buckle rather than narrow stripes.',
     'Entry and exit profile measurements; shapemeter map; compare the relative crowns.',
     ('adjust roll bending / thermal crown', 'match the gap crown to the entry crown')),
    ('heat_streak_or_film_variation',
     'Heat streak / friction or oil-film band (no roll bump)',
     'Local oil-film or friction variation across the width: milky heat streaks that wander in '
     'width and position (QCA-1), or, in foil where the oil film is comparable to the '
     'roughness, a cross-width difference in roughness or oil film that gives a flatness band '
     'without any geometric roll bump and tracks speed changes [V S11, S17; mechanism D].',
     'Compare band appearance with oil temperature and speed (does the band appear, move or '
     'fade with a speed change?); check whether the bands wander between coils; measure the '
     'work-roll roughness across the barrel.',
     ('lower the oil inlet temperature', 'increase coolant flow', 'reduce speed',
      'regrind for uniform roll roughness')),
    ('oil_carryover_drips_or_stain', 'Oil carry-over, drips or stain',
     'Coolant carried past the wipers, drips, or staining seen after annealing.',
     'Anneal a sample and look for stain; inspect wipers and drip shields.',
     ('repair wipers / air knives', 'check drip shields', 'adjust oil filtration')),
    ('foil_tension_lines', 'Foil tension lines (fine lengthwise stripes, worse at low tension)',
     'PUBLISHED DESCRIPTION, NOT A MODEL: longitudinal stripes at 5-20 mm pitch that appear '
     'below 15 um and worsen as gauge falls; drivers tension, roll roughness, roll parallelism, '
     'roll pressure and pass reduction [BF-S21, excerpt of a trade report of a producer talk]; '
     'wider and more visible at low strip tension and vanishing above a threshold tension '
     '[V S27, S28]; listed with ridge marks as typical battery-foil flatness defects [V S5]. '
     'The tool has no physical model of them.',
     'Raise the exit tension in steps and note the tension at which the lines vanish; vary the '
     'ironing-roll pressure per side and the exit air blow-off one at a time; check roll '
     'parallelism.',
     ('raise front (exit) tension (risks ridging)', 'adjust ironing-roll pressure per side',
      'reduce or redirect the exit air blow-off', 'check roll parallelism',
      'raise work-roll roughness')),
)

LENGTHWISE_BUILDERS = {
    'nozzle_thermal_stripe': _h_nozzle,
    'cooling_zone_switching_transient': _h_zone,
    'roll_surface_band': _h_roll_surface,
    'grinding_feed_marks': _h_grinding,
    'incoming_ridge_coil_buildup': _h_ridge,
    'tension_troughs_or_creases': _h_troughs,
    'profile_flatness_mismatch': _h_profile,
    'heat_streak_or_film_variation': _h_heat_streak,
    'oil_carryover_drips_or_stain': _h_stain,
    'foil_tension_lines': _h_tension_lines,
}


MEASUREMENT_TOPICS = ('Spray footprint check', 'coolant valve states', 'span tension',
                      'outside-profile scan', 'three consecutive coils')


def measurement_topic(line):
    """Key phrase of a lengthwise measurement line (used to avoid repeating a topic)."""
    return next((t for t in MEASUREMENT_TOPICS if t in line), None)


FOIL_MEASUREMENTS = (
    ('worse_at_lower_tension', 'Step the exit tension and note whether (and at which tension) '
                               'the bands fade.'),
    ('changes_with_ironing_roll_pressure', 'Change the ironing-roll pressure (per side) and, '
                                           'separately, the exit air blow-off, one at a time.'),
    ('changes_after_roll_wiper_cleaning', 'Clean the roll wipers with the mill stopped and '
                                          'locked out, and note whether the bands change.'),
    ('tracks_speed_changes', 'Note whether the bands appear, move or fade when the mill speed '
                             'changes.'),
    ('appeared_after_narrower_coil', 'Record whether the bands started when a wider coil '
                                     'followed a narrower one.'),
    (None, 'Compare the online shapemeter flatness with the offline sag of a sample laid flat '
           '(front tension masks the true shape at foil gauge).'))


def lengthwise_next_measurements(obs, exit_thickness_m=None):
    """Lengthwise measurement lines; with an exit gauge below 100 um (SPEC9 9.4) also the
    foil lines whose observation is still null (and the online/offline comparison)."""
    lines = []
    pos = obs['band_positions_across_width_m']
    if len(pos) < 3 or obs['positions_repeat_across_coils'] is None:
        lines.append('Map the lengthwise band positions across the width (barrel coordinate) '
                     'on three consecutive coils.')
    if obs['positions_change_after_work_roll_change'] is None:
        lines.append('Note whether the band positions move after a work-roll change.')
    if obs['changes_with_coolant_zone_switching'] is None:
        lines.append('Log the coolant valve states against the shapemeter zones and the times '
                     'the bands appear and fade.')
    lines.append('Spray footprint check of the header (pattern paper and the mill\'s own '
                     'coolant, at standstill).')
    if obs['worse_toward_outer_wraps'] is None:
        lines.append('Entry profile scan of the incoming coil and an outside-profile scan of '
                     'the wound coil (ridges; worse toward the outer laps?).')
    if obs['changes_with_tension'] is None:
        lines.append('Vary the span tension and note whether the bands change.')
    if obs['appearance'] in (None, 'stain'):
        lines.append('Anneal a sample to check for stain.')
    if exit_thickness_m is not None and exit_thickness_m < FOIL_GAUGE_M:
        for key, line in FOIL_MEASUREMENTS:
            if key is None or obs.get(key) is None or (
                    key == 'changes_with_ironing_roll_pressure'
                    and obs.get('changes_with_exit_air_blowoff') is None):
                lines.append(line)
    return lines
