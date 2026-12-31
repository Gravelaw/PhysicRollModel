"""Coupled pass physics for the band screening engine (case schema ``physicroll.band_case.v2``).

Status: ``SCREENING_RESULT_NOT_PLANT_VALIDATED``. Integration layer only: every equation lives
in the wrapped modules, which this file calls and never re-implements:

- ``bite_tribology``: inlet film (Wilson & Walowit form), PLACEHOLDER friction closure
  ``mu(Lambda)`` (not fitted), friction vs speed, pass heating, Voce / power hardening and
  ``schedule_flow_stress``;
- ``mill_dynamics``: gaugemeter AGC frequency response and stability, static gauge shifts,
  coil-synchronous frequencies, torsional modes and roll-speed ripple (the flow-stress and
  friction force sensitivities are the same central differences, +-0.5 % and +-2 %, taken
  here through the engine's bite cache so the perturbed bites use the operating bite model);
- ``slab._solve_grid`` (Hitchcock bites) and ``foil_bite.solve_mattress_bite`` (experimental
  mattress bites): interface slip dissipation, the friction power of the pass heating.

Couplings made here (integration choices, documented in the result):

- friction fixed point on the contact radius, friction -> bite -> R' -> friction, at most
  ``FRICTION_FIXED_POINT_ITERATIONS`` passes; the friction kept is the last one whose bite was
  derived, so friction, bite and R' are mutually consistent to ``FRICTION_FIXED_POINT_TOL``;
- inputs to ``friction_at_speed``: radius of the film's inlet angle ``R*film_radius_ratio(bite)``
  (``R'`` of a Hitchcock bite, the undeformed ``R`` of a mattress bite [BT-S3 EX; SPEC17]),
  plane-strain yield ``2Y/sqrt(3)``, back tension = entry tension, roll surface speed
  ``u_exit/(1+f)``, strip entry speed ``u_exit*h_exit/h_entry`` (SPEC6 6.7);
- the placeholder closure keeps friction near 0.09 over most of the common industrial
  film-ratio window: its end values match the one abstract on aluminium [BT-S6 AB], but
  neither its level nor its slope with speed is supported (SPEC6 6.7; SPEC17 X22);
- speed-consistent critical speed: the exit speed ``u`` with ``u = u_crit(mu(u))``, scanned
  and bisected in log speed with the contact radius held at the operating value;
- AGC: the supplied loop and, when no force filter is supplied, the same loop with a 25 Hz
  first-order force filter (the AGC/chatter interaction rests on the loop roll-off); the AGC
  result never changes hypothesis evidence; static formulas are tension-coupling-off
  (tensions held by regulators).

NOT modelled here: anything the wrapped modules do not model (see their docstrings).
"""
from dataclasses import asdict, replace
import copy
import math
from types import SimpleNamespace

from . import bite_tribology as bt
from . import mill_dynamics as md
from .chatter import BitePass, critical_speed
from .foil_bite import solve_mattress_bite
from .materials import PowerHardeningLaw
from .model import Scenario
from .slab import _solve_grid
from .strip_shape import ALUMINIUM_NU

FRICTION_FIXED_POINT_ITERATIONS = 5
FRICTION_FIXED_POINT_TOL = 1e-4          # absolute friction change (analyst choice)
CURVE_SPEEDS_M_S = (1.0, 40.0)
CURVE_POINTS = 16
SLOPE_REFERENCE_SPEEDS_M_S = (2.0, 25.0)  # SPEC6 6.7 quotes the slope between these speeds
SPEED_CONSISTENT_SCAN_M_S = (0.5, 50.0)
SPEED_CONSISTENT_POINTS = 6
SPEED_CONSISTENT_REL_TOL = 0.01
SPEED_CONSISTENT_MAX_ITERATIONS = 6
DEFAULT_FORCE_FILTER_HZ = 25.0
STRIP_DENSITY_KG_M3 = 2700.0             # aluminium; used for the span wave speed c = sqrt(E/rho)
MATTRESS_FLAG = 'BITE_FROM_EXPERIMENTAL_MATTRESS_MODEL'
HALF_SPACE_FLAG = 'BITE_FROM_REDUCED_HALF_SPACE_MODEL'
STATIC_LABEL = ('static formulas with tension coupling OFF (tensions held by the reel '
                'regulators); with coupling on the constant-speed spans drive the DC gauge '
                'response to the mass-flow limit (mill_dynamics docstring)')
NOT_SUPPLIED = 'NOT_SUPPLIED'


def not_supplied(reason):
    """Uniform marker for an optional section whose inputs are absent."""
    return {'status': NOT_SUPPLIED, 'not_supplied': True, 'reason': reason}


# SPEC24 package 3: the one reason every section skipped on the set-up path carries
# (band_diagnosis.diagnose(case, path='setup')); a skipped section is never FAILED or empty
SETUP_PATH_REASON = 'not computed on the set-up path'


def not_computed_setup():
    """The marker of a section the set-up path skips (``not_supplied`` with its one reason)."""
    return not_supplied(SETUP_PATH_REASON)


# What an optional section's handler turns into that section's FAILED status (the rest of the
# diagnosis goes on): a refused input or a numerical failure, and the programming errors a
# not-supplied or refused sub-result can cause (a None formatted or compared, a missing key).
# The latter are named with their type in the message, so a test that reads the section's
# status or the width failures sees them.
SECTION_ERRORS = (ValueError, ArithmeticError, TypeError, KeyError, IndexError)


def failed(section, exc):
    text = (str(exc) if isinstance(exc, (ValueError, ArithmeticError))
            else f'{type(exc).__name__}: {exc}')
    return {'status': 'FAILED', 'not_supplied': False, 'error': f'{section}: {text}'}


# ============================================================================= validation
def _is_num(value):
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)


def num(where, value, *, positive=False, nonnegative=False, lo=None, hi=None):
    if not _is_num(value):
        raise ValueError(f'{where} must be a finite number in SI units (not bool/null)')
    value = float(value)
    if positive and value <= 0:
        raise ValueError(f'{where} must be > 0')
    if nonnegative and value < 0:
        raise ValueError(f'{where} must be >= 0')
    if lo is not None and value < lo:
        raise ValueError(f'{where} must be >= {lo}')
    if hi is not None and value > hi:
        raise ValueError(f'{where} must be <= {hi}')
    return value


def opt_num(where, value, **kw):
    return None if value is None else num(where, value, **kw)


def boolean(where, value):
    if not isinstance(value, bool):
        raise ValueError(f'{where} must be true or false')
    return value


def keys(where, data, required, optional=()):
    if not isinstance(data, dict):
        raise ValueError(f'{where} must be a JSON object')
    missing = set(required) - set(data)
    unknown = set(data) - set(required) - set(optional)
    if missing or unknown:
        raise ValueError(f'{where}: missing keys {sorted(missing)}, unknown keys {sorted(unknown)}')


def num_list(where, value, **kw):
    if not isinstance(value, list):
        raise ValueError(f'{where} must be a list')
    return [num(f'{where}[{i}]', v, **kw) for i, v in enumerate(value)]


def int_list(where, value):
    if not isinstance(value, list):
        raise ValueError(f'{where} must be a list')
    for i, v in enumerate(value):
        if isinstance(v, bool) or not isinstance(v, int) or v < 0:
            raise ValueError(f'{where}[{i}] must be an int >= 0')
    return sorted(set(value))


LUBRICANT_KEYS = ('viscosity_ref_pa_s', 'reference_temperature_k',
                  'temperature_viscosity_coefficient_per_k',
                  'pressure_viscosity_coefficient_per_pa')
# SPEC18 package 5: optional lubricant keys (absent -> None, or 'barus'); kept in every
# validated case so the inputs block shows them
LUBRICANT_OPTIONAL_P5 = ('viscosity_table', 'pressure_law', 'roelands_z', 'eyring_stress_pa',
                         'eyring_stress_pressure_coefficient', 'limiting_shear_stress_pa',
                         'limiting_shear_pressure_coefficient')
_LUB_RANGES = {'roelands_z': ('(0, 2]', 0.0, 2.0, True),
               'eyring_stress_pa': ('[1e4, 1e9] Pa', 1e4, 1e9, False),
               'eyring_stress_pressure_coefficient': ('(0, 0.1]', 0.0, 0.1, True),
               'limiting_shear_stress_pa': ('[1e4, 5e9] Pa', 1e4, 5e9, False),
               'limiting_shear_pressure_coefficient': ('(0, 1]', 0.0, 1.0, True)}
VISCOSITY_TABLE_MESSAGE = ('tribology.lubricant.viscosity_table must be null or >= 2 points with '
                           'increasing temperature and non-increasing viscosity')


def _lubricant_options(lub):
    out = {}
    table = lub.get('viscosity_table')
    if table is None:
        out['viscosity_table'] = None
    else:
        if not isinstance(table, list) or len(table) < 2:
            raise ValueError(VISCOSITY_TABLE_MESSAGE)
        pts = []
        for pt in table:
            if not isinstance(pt, dict) or set(pt) != {'temperature_k', 'viscosity_pa_s'} or \
                    not _is_num(pt['temperature_k']) or not _is_num(pt['viscosity_pa_s']):
                raise ValueError(VISCOSITY_TABLE_MESSAGE)
            pts.append({'temperature_k': float(pt['temperature_k']),
                        'viscosity_pa_s': float(pt['viscosity_pa_s'])})
        try:
            bt._table([(x['temperature_k'], x['viscosity_pa_s']) for x in pts])
        except ValueError as exc:
            raise ValueError(VISCOSITY_TABLE_MESSAGE) from exc
        out['viscosity_table'] = pts
    law = lub.get('pressure_law') or 'barus'
    if law not in bt.PRESSURE_LAWS:
        raise ValueError(f'tribology.lubricant.pressure_law must be one of {bt.PRESSURE_LAWS}')
    out['pressure_law'] = law
    for key, (text, lo, hi, open_lo) in _LUB_RANGES.items():
        v = lub.get(key)
        if v is not None:
            if not _is_num(v) or (v <= lo if open_lo else v < lo) or v > hi:
                raise ValueError(f'tribology.lubricant.{key} must be null or in {text}')
            v = float(v)
        out[key] = v
    return out


# SPEC18 package 6: optional friction-closure keys (a given closure is normalised to all keys)
CLOSURE_OPTIONAL_P6 = ('model', 'contact_friction', 'contact_ratio_curve', 'valley_film_curve',
                       'valley_model')
CONTACT_FRICTION_MESSAGE = (
    'tribology.friction_closure.contact_friction is required for the load_sharing_curve model: '
    'the sources span 0.013 to 0.1, so no default is set; supply the friction on the contact '
    'areas, for example identified from your measured roll force or forward slip, or from a '
    'strip-drawing test with your oil and roll finish')


def _closure_curve(where, value, field):
    msg = (f'{where} must be null or a list of 2 to 12 {{"film_ratio", "{field}"}} points with '
           'increasing film ratio')
    if value is None:
        return None
    if not isinstance(value, list) or not 2 <= len(value) <= 12:
        raise ValueError(msg)
    out = []
    for pt in value:
        if not isinstance(pt, dict) or set(pt) != {'film_ratio', field} or \
                not _is_num(pt['film_ratio']) or not _is_num(pt[field]):
            raise ValueError(msg)
        out.append({'film_ratio': float(pt['film_ratio']), field: float(pt[field])})
    try:
        bt._curve(where, [(x['film_ratio'], x[field]) for x in out],
                  'contact' if field == 'contact_ratio' else 'valley')
    except ValueError as exc:
        raise ValueError(f'{where}: {exc}') from exc
    return out


def _closure_options(clo):
    model = clo.get('model') or 'placeholder_exponential'
    if model not in bt.CLOSURE_MODELS:
        raise ValueError(f'tribology.friction_closure.model must be one of {bt.CLOSURE_MODELS}')
    valley = clo.get('valley_model') or 'constant'
    if valley not in bt.VALLEY_MODELS:
        raise ValueError('tribology.friction_closure.valley_model must be one of '
                         f'{bt.VALLEY_MODELS}')
    mu_c = clo.get('contact_friction')
    if mu_c is not None:
        if not _is_num(mu_c) or not 0 < mu_c <= 1:
            raise ValueError('tribology.friction_closure.contact_friction must be in (0, 1]')
        mu_c = float(mu_c)
    if model == 'load_sharing_curve' and mu_c is None:
        raise ValueError(CONTACT_FRICTION_MESSAGE)
    return {'model': model, 'contact_friction': mu_c,
            'contact_ratio_curve': _closure_curve('tribology.friction_closure.contact_ratio_curve',
                                                  clo.get('contact_ratio_curve'),
                                                  'contact_ratio'),
            'valley_film_curve': _closure_curve('tribology.friction_closure.valley_film_curve',
                                                clo.get('valley_film_curve'),
                                                'valley_film_over_roughness'),
            'valley_model': valley}


def closure_kwargs(clo):
    """FrictionClosure arguments from a validated friction_closure dict."""
    out = {k: clo[k] for k in ('mu_b', 'mu_v', 'lambda0')}
    for k in ('model', 'contact_friction', 'valley_model'):
        if clo.get(k) is not None:
            out[k] = clo[k]
    if clo.get('contact_ratio_curve') is not None:
        out['contact_ratio_curve'] = tuple((x['film_ratio'], x['contact_ratio'])
                                           for x in clo['contact_ratio_curve'])
    if clo.get('valley_film_curve') is not None:
        out['valley_film_curve'] = tuple((x['film_ratio'], x['valley_film_over_roughness'])
                                         for x in clo['valley_film_curve'])
    return out


def is_load_sharing(trib):
    clo = (trib or {}).get('friction_closure')
    return bool(clo) and clo.get('model') == 'load_sharing_curve'


def bite_mean_pressure_pa(case, bite):
    """Mean bite pressure F/(width*L) of a bite response, or None without a bite."""
    if bite is None:
        return None
    return bite.separating_force_n / (case['pass']['width_m'] * bite.contact_length_m)


TRIBOLOGY_KEYS = ('lubricant', 'surface_finish', 'inlet_temperature_k',
                  'strip_entry_temperature_k', 'strip_heat_fraction', 'thermal_correction',
                  'use_computed_friction')
TRIBOLOGY_OPTIONAL = ('friction_closure', 'temperature_limit_k', 'oil_flash_point_k',
                      'oil_supply_temperature_cap_k',   # SPEC17 A10: user limits, no default
                      'interface_conductance_w_m2k', 'use_computed_heat_partition',   # SPEC18 p9
                      'speed_law')                  # SPEC25 package 1: kept only when entered
INTERFACE_CONDUCTANCE_RANGE_W_M2K = (1e3, 1e9)
HARDENING_COMMON = ('law', 'provenance', 'prior_equivalent_strain', 'reference_thickness_m',
                    'use_computed_flow_stress')
HARDENING_LAW_KEYS = {
    'power': ('yield_stress_pa', 'strength_coefficient_pa', 'exponent'),
    'voce': ('initial_stress_pa', 'saturation_stress_pa', 'characteristic_strain',
             'stage_iv_slope_pa'),
    'tome_voce': ('saturation_scale_pa', 'stage_iv_slope_pa', 'initial_hardening_rate_pa')}
HARDENING_OPTIONAL = ('rate_temperature',)        # SPEC18 package 8 (B1), null by default
# SPEC29 package 16: anneal steps of the route, written to the validated case only when entered
HARDENING_OPTIONAL_ENTERED = ('anneals',)
ANNEAL_KEYS = ('after_exit_thickness_m', 'kind', 'flow_stress_drop_fraction', 'provenance')
MAX_ANNEALS = 10
RATE_TEMPERATURE_KEYS = ('rate_sensitivity', 'reference_strain_rate_per_s',
                         'temperature_coefficient_per_k', 'reference_temperature_k',
                         'rate_sensitivity_slope_per_k', 'provenance', 'use_rate_temperature')
SIGNED_HARDENING_KEYS = ('stage_iv_slope_pa',)   # may be negative (work softening, B2)


def _fire_limit(t, key):
    """SPEC17 A10: an optional user limit in kelvin, 250-700 K; never defaulted."""
    v = t.get(key)
    if v is None:
        return None
    v = num(f'tribology.{key}', v)
    if not 250.0 <= v <= 700.0:
        raise ValueError(f'tribology.{key} must be in [250, 700] K')
    return v


SPEED_LAW_KEYS = ('form', 'e_folding_speed_m_s', 'standstill_excess', 'exponent',
                  'valid_from_m_s', 'provenance')
SPEED_LAW_REQUIRED = {'plateau_exponential': ('e_folding_speed_m_s', 'standstill_excess'),
                      'power': ('exponent',)}


def validate_speed_law(v):
    """``tribology.speed_law`` (SPEC25 package 1): a friction-against-speed law the user enters
    [form: TR 1.2 a (i), (ii)], used only as one more friction end of the set-up check's
    sensitivity run (``setup_sensitivity``; not by the chatter scan, the foil gauge speed
    sensitivity or the schedule sweep, SPEC25 O12). Strict keys; messages
    "tribology.speed_law.<key> must be ...". ``form`` ``'plateau_exponential'`` (needs
    ``e_folding_speed_m_s`` in (0, 100] m/s and ``standstill_excess`` in [0, 0.3]) or ``'power'``
    (needs ``exponent`` in [0, 2]; ``valid_from_m_s`` > 0 or null); every speed is the STRIP
    EXIT speed (a law fitted against roll speed differs by the forward slip, a few per cent on
    the TR-BOE20 steel tests); the keys of the other form
    must be null; ``provenance`` nonempty text. Returns the six keys (null where not used)."""
    if not isinstance(v, dict):
        raise ValueError('tribology.speed_law must be null or an object')
    unknown = sorted(set(v) - set(SPEED_LAW_KEYS))
    if unknown:
        raise ValueError(f'tribology.speed_law: unknown keys {unknown}; the keys are '
                         f'{list(SPEED_LAW_KEYS)}')
    form = v.get('form')
    if form not in bt.SPEED_LAW_FORMS:
        raise ValueError("tribology.speed_law.form must be 'plateau_exponential' or 'power'")
    prov = v.get('provenance')
    if not isinstance(prov, str) or not prov.strip():
        raise ValueError('tribology.speed_law.provenance must be a nonempty text: where the '
                         'coefficients come from')
    out = {k: None for k in SPEED_LAW_KEYS}
    out.update(form=form, provenance=prov)
    for k in SPEED_LAW_KEYS[1:5]:
        if v.get(k) is not None and k not in SPEED_LAW_REQUIRED[form] and not (
                form == 'power' and k == 'valid_from_m_s'):
            raise ValueError(f'tribology.speed_law.{k} must be null for the {form} form '
                             '(it belongs to the other form)')
    for k in SPEED_LAW_REQUIRED[form]:
        if v.get(k) is None:
            raise ValueError(f'tribology.speed_law.{k} must be given for the {form} form')
    if form == 'plateau_exponential':
        u0 = v['e_folding_speed_m_s']
        if not _is_num(u0) or not 0 < u0 <= 100:
            raise ValueError('tribology.speed_law.e_folding_speed_m_s must be in (0, 100] m/s '
                             '(a zero e-folding speed has no law)')
        a = v['standstill_excess']
        if not _is_num(a) or not 0 <= a <= 0.3:
            raise ValueError('tribology.speed_law.standstill_excess must be in [0, 0.3] (the '
                             'friction at standstill minus the plateau)')
        out.update(e_folding_speed_m_s=float(u0), standstill_excess=float(a))
    else:
        n = v['exponent']
        if not _is_num(n) or not 0 <= n <= 2:
            raise ValueError('tribology.speed_law.exponent must be in [0, 2]')
        out['exponent'] = float(n)
        lo = v.get('valid_from_m_s')
        if lo is not None:
            if not _is_num(lo) or not lo > 0:
                raise ValueError('tribology.speed_law.valid_from_m_s must be > 0 m/s or null')
            out['valid_from_m_s'] = float(lo)
    return out


def validate_tribology(t):
    keys('tribology', t, TRIBOLOGY_KEYS, TRIBOLOGY_OPTIONAL)
    lub = t['lubricant']
    keys('tribology.lubricant', lub, LUBRICANT_KEYS,
         ('conductivity_w_mk', 'name') + LUBRICANT_OPTIONAL_P5)
    out_lub = {k: num(f'tribology.lubricant.{k}', lub[k]) for k in LUBRICANT_KEYS}
    out_lub['conductivity_w_mk'] = opt_num('tribology.lubricant.conductivity_w_mk',
                                           lub.get('conductivity_w_mk'), positive=True)
    name = lub.get('name', 'rolling oil')
    if not isinstance(name, str) or not name.strip():
        raise ValueError('tribology.lubricant.name must be a nonempty string')
    out_lub['name'] = name
    out_lub.update(_lubricant_options(lub))
    fin = t['surface_finish']
    keys('tribology.surface_finish', fin, ('roll_roughness_rq_m', 'strip_roughness_rq_m'))
    out_fin = {k: num(f'tribology.surface_finish.{k}', fin[k], nonnegative=True) for k in fin}
    clo = t.get('friction_closure')
    out_clo = None
    if clo is not None:
        keys('tribology.friction_closure', clo, ('mu_b', 'mu_v', 'lambda0'),
             CLOSURE_OPTIONAL_P6)
        out_clo = {k: num(f'tribology.friction_closure.{k}', clo[k])
                   for k in ('mu_b', 'mu_v', 'lambda0')}
        out_clo.update(_closure_options(clo))
    out = {'lubricant': out_lub, 'surface_finish': out_fin, 'friction_closure': out_clo,
           'inlet_temperature_k': num('tribology.inlet_temperature_k', t['inlet_temperature_k']),
           'strip_entry_temperature_k': num('tribology.strip_entry_temperature_k',
                                            t['strip_entry_temperature_k']),
           'strip_heat_fraction': num('tribology.strip_heat_fraction', t['strip_heat_fraction'],
                                      lo=0.0, hi=1.0),
           'temperature_limit_k': opt_num('tribology.temperature_limit_k',
                                          t.get('temperature_limit_k')),
           'oil_flash_point_k': _fire_limit(t, 'oil_flash_point_k'),
           'oil_supply_temperature_cap_k': _fire_limit(t, 'oil_supply_temperature_cap_k'),
           'thermal_correction': boolean('tribology.thermal_correction', t['thermal_correction']),
           'use_computed_friction': boolean('tribology.use_computed_friction',
                                            t['use_computed_friction'])}
    # SPEC18 package 9: computed heat partition (both null by default)
    hc = t.get('interface_conductance_w_m2k')
    if hc is not None:
        lo, hi = INTERFACE_CONDUCTANCE_RANGE_W_M2K
        hc = num('tribology.interface_conductance_w_m2k', hc)
        if not lo <= hc <= hi:
            raise ValueError(f'tribology.interface_conductance_w_m2k must be in [{lo:g}, {hi:g}] '
                             'W/m2K or null')
    out['interface_conductance_w_m2k'] = hc
    uc = t.get('use_computed_heat_partition')
    out['use_computed_heat_partition'] = (None if uc is None else boolean(
        'tribology.use_computed_heat_partition', uc))
    # SPEC25 package 1: kept only when entered, so that every committed result is unchanged
    if t.get('speed_law') is not None:
        out['speed_law'] = validate_speed_law(t['speed_law'])
    lubricant, finish, closure = tribology_objects(out)
    try:
        lubricant.validate()
        finish.validate()
        closure.validate()
    except ValueError as exc:
        raise ValueError(f'tribology: {exc}') from exc
    return out


def tribology_objects(t):
    lub = t['lubricant']
    lubricant = bt.Lubricant(
        viscosity_ref_pa_s=lub['viscosity_ref_pa_s'],
        reference_temperature_k=lub['reference_temperature_k'],
        temperature_viscosity_coefficient_per_k=lub['temperature_viscosity_coefficient_per_k'],
        pressure_viscosity_coefficient_per_pa=lub['pressure_viscosity_coefficient_per_pa'],
        conductivity_w_mk=lub['conductivity_w_mk'], name=lub['name'],
        viscosity_table=(None if lub.get('viscosity_table') is None else tuple(
            (x['temperature_k'], x['viscosity_pa_s']) for x in lub['viscosity_table'])),
        **{k: lub.get(k) for k in LUBRICANT_OPTIONAL_P5[2:]},
        pressure_law=lub.get('pressure_law', 'barus'))
    finish = bt.SurfaceFinish(**t['surface_finish'])
    closure = (bt.FrictionClosure() if t['friction_closure'] is None
               else bt.FrictionClosure(**closure_kwargs(t['friction_closure'])))
    return lubricant, finish, closure


def validate_rate_temperature(rt, use_computed):
    """``hardening.rate_temperature`` (SPEC18 package 8): the five numbers of
    ``bite_tribology.RateTemperatureFactor``, ``provenance`` and ``use_rate_temperature``."""
    keys('hardening.rate_temperature', rt, RATE_TEMPERATURE_KEYS)
    prov = rt['provenance']
    if not isinstance(prov, str) or not prov.strip():
        raise ValueError('hardening.rate_temperature.provenance must be a nonempty string')
    out = {k: num(f'hardening.rate_temperature.{k}', rt[k]) for k in RATE_TEMPERATURE_KEYS[:5]}
    out['provenance'] = prov
    out['use_rate_temperature'] = boolean('hardening.rate_temperature.use_rate_temperature',
                                          rt['use_rate_temperature'])
    try:
        rate_temperature_factor(out).validate()
    except ValueError as exc:
        raise ValueError(f'hardening.rate_temperature: {exc}') from exc
    if out['use_rate_temperature'] and not use_computed:
        raise ValueError('hardening.rate_temperature.use_rate_temperature needs '
                         'use_computed_flow_stress')
    return out


def rate_temperature_factor(rt):
    return bt.RateTemperatureFactor(**{k: rt[k] for k in RATE_TEMPERATURE_KEYS[:6]})


def validate_hardening(h, material):
    if not isinstance(h, dict) or h.get('law') not in HARDENING_LAW_KEYS:
        raise ValueError("hardening.law must be 'power', 'voce' or 'tome_voce'")
    law_keys = HARDENING_LAW_KEYS[h['law']]
    keys('hardening', h, HARDENING_COMMON + law_keys,
         HARDENING_OPTIONAL + HARDENING_OPTIONAL_ENTERED)
    prov = h['provenance']
    if not isinstance(prov, str) or not prov.strip():
        raise ValueError('hardening.provenance must be a nonempty string')
    out = {'law': h['law'], 'provenance': prov,
           'prior_equivalent_strain': num('hardening.prior_equivalent_strain',
                                          h['prior_equivalent_strain'], nonnegative=True),
           'reference_thickness_m': num('hardening.reference_thickness_m',
                                        h['reference_thickness_m'], positive=True),
           'use_computed_flow_stress': boolean('hardening.use_computed_flow_stress',
                                               h['use_computed_flow_stress'])}
    for k in law_keys:
        out[k] = num(f'hardening.{k}', h[k], nonnegative=k not in SIGNED_HARDENING_KEYS)
    try:
        hardening_law(out, material).validate()
    except ValueError as exc:
        raise ValueError(f'hardening: {exc}') from exc
    rt = h.get('rate_temperature')
    out['rate_temperature'] = (None if rt is None else
                               validate_rate_temperature(rt, out['use_computed_flow_stress']))
    if h.get('anneals') is not None:      # SPEC29 package 16 (R3: only when entered)
        out['anneals'] = validate_anneals(h['anneals'])
    return out


def validate_anneals(v):
    """``hardening.anneals`` (SPEC29 package 16): 1 to 10 anneal steps, each
    ``{after_exit_thickness_m, kind, flow_stress_drop_fraction, provenance}``; ``kind``
    'full' (the strain restarts at zero after that gauge; no drop fraction) or 'partial'
    (``flow_stress_drop_fraction`` in (0, 1), entered: there is no default drop)."""
    if not isinstance(v, list) or not 1 <= len(v) <= MAX_ANNEALS:
        raise ValueError(f'hardening.anneals must be a list of 1 to {MAX_ANNEALS} anneal '
                         'steps or null')
    out, seen = [], set()
    for i, a in enumerate(v):
        w = f'hardening.anneals[{i}]'
        keys(w, a, ('after_exit_thickness_m', 'kind', 'provenance'),
             ('flow_stress_drop_fraction',))
        g = num(f'{w}.after_exit_thickness_m', a['after_exit_thickness_m'], positive=True)
        if not g < 0.1:
            raise ValueError(f'{w}.after_exit_thickness_m must be below 0.1 m')
        if g in seen:
            raise ValueError(f'{w}: two anneals after the same gauge')
        seen.add(g)
        kind = a['kind']
        if kind not in bt.ANNEAL_KINDS:
            raise ValueError(f"{w}.kind must be 'full' or 'partial'")
        d = a.get('flow_stress_drop_fraction')
        if kind == 'full':
            if d is not None:
                raise ValueError(f'{w}: a full anneal takes no flow_stress_drop_fraction '
                                 '(the strain restarts at zero)')
        else:
            d = num(f'{w}.flow_stress_drop_fraction', d, positive=True)
            if not d < 1:
                raise ValueError(f'{w}.flow_stress_drop_fraction must be in (0, 1)')
        p = a['provenance']
        if not isinstance(p, str) or not p.strip():
            raise ValueError(f'{w}.provenance must be a nonempty string')
        out.append({'after_exit_thickness_m': g, 'kind': kind,
                    'flow_stress_drop_fraction': d, 'provenance': p})
    return out


# SPEC29 package 16: published anneal steps and strengths of thin routes, shown with entered
# anneals as references, never used in a computation [TF Part 3.1, LG Part 4.3; read levels
# as the notes give them]
ANNEAL_REFERENCES = (
    {'source': 'LG-CN45B', 'read_level': 'EX',
     'text': 'a temper anneal at 120 °C for 15 h at 9 µm before a hard doubled pass '
             '2 x 9 -> 2 x 4.5 µm lowers the strength from 200 to 180 MPa'},
    {'source': 'TF-CN1048', 'read_level': 'EX',
     'text': 'an anneal at 170 to 190 °C before the doubled pass (14 + 11.8) -> (6 + 5) µm'},
    {'source': 'TF-CN1207', 'read_level': 'EX',
     'text': 'an anneal at 210 °C for 12 to 16 h at 30 µm, after roughing, before the '
             'passes 30 -> 13.8 -> 8 µm of two-side-bright battery foil'},
    {'source': 'TF-CN1207, TF-GNE25', 'read_level': 'EX, VP',
     'text': 'thin hard battery foil as a product has a strength of at least 260 to 280 MPa: '
             'an upper end for the flow stress of its last pass'})
ANNEAL_REFERENCES_USE = 'references shown beside entered anneals; not used in any number'


def schedule_gauges(ref, h0, h1, anneals=None):
    """The gauges of ``schedule_flow_stress`` for a pass h0 -> h1 from the law's reference
    gauge ``ref`` (``ref >= h0``), with the anneal gauges between the reference and the pass
    entry inserted (SPEC29 package 16), so that an anneal there acts between passes."""
    gauges = [ref, h0, h1] if ref > h0 * (1 + 1e-9) else [h0, h1]
    if not anneals:
        return gauges
    tol = bt.ANNEAL_GAUGE_REL_TOL
    mid = sorted({a['after_exit_thickness_m'] for a in anneals
                  if h0 * (1 + tol) < a['after_exit_thickness_m'] < ref * (1 - tol)},
                 reverse=True)
    return ([ref] + mid + [h0, h1]) if mid else gauges


def hardening_law(h, material):
    if h['law'] == 'power':
        return PowerHardeningLaw(alloy=material['alloy'], temper=material['temper'],
                                 yield_stress_pa=h['yield_stress_pa'],
                                 strength_coefficient_pa=h['strength_coefficient_pa'],
                                 exponent=h['exponent'], provenance=h['provenance'])
    if h['law'] == 'tome_voce':
        return bt.TomeVoceHardening(saturation_scale_pa=h['saturation_scale_pa'],
                                    stage_iv_slope_pa=h['stage_iv_slope_pa'],
                                    initial_hardening_rate_pa=h['initial_hardening_rate_pa'],
                                    provenance=h['provenance'])
    return bt.VoceHardening(initial_stress_pa=h['initial_stress_pa'],
                            saturation_stress_pa=h['saturation_stress_pa'],
                            characteristic_strain=h['characteristic_strain'],
                            stage_iv_slope_pa=h['stage_iv_slope_pa'], provenance=h['provenance'])


def validate_gauge_control(g):
    keys('gauge_control', g, ('compensation_gain', 'bandwidth_hz'), ('force_filter_hz',))
    out = {'compensation_gain': num('gauge_control.compensation_gain', g['compensation_gain']),
           'bandwidth_hz': num('gauge_control.bandwidth_hz', g['bandwidth_hz']),
           'force_filter_hz': opt_num('gauge_control.force_filter_hz', g.get('force_filter_hz'))}
    try:
        agc_of(out).validate()
    except ValueError as exc:
        raise ValueError(f'gauge_control: {exc}') from exc
    return out


def agc_of(g, force_filter_hz=None):
    ff = g['force_filter_hz'] if force_filter_hz is None else force_filter_hz
    return md.GaugemeterAGC(g['compensation_gain'], g['bandwidth_hz'], ff)


def validate_drive(d):
    keys('drive', d, ('inertias_kg_m2', 'stiffnesses_n_m_rad'))
    out = {'inertias_kg_m2': num_list('drive.inertias_kg_m2', d['inertias_kg_m2'], positive=True),
           'stiffnesses_n_m_rad': num_list('drive.stiffnesses_n_m_rad', d['stiffnesses_n_m_rad'],
                                           positive=True)}
    try:
        md.torsional_modes(out['inertias_kg_m2'], out['stiffnesses_n_m_rad'])
    except ValueError as exc:
        raise ValueError(f'drive: {exc}') from exc
    return out


def validate_incoming_variation(v):
    keys('incoming_variation', v, ('flow_stress_variation_fraction', 'coil_synchronous'))
    return {'flow_stress_variation_fraction': num(
                'incoming_variation.flow_stress_variation_fraction',
                v['flow_stress_variation_fraction'], positive=True, hi=0.5),
            'coil_synchronous': boolean('incoming_variation.coil_synchronous',
                                        v['coil_synchronous'])}


# ============================================================================= helpers
def pass_rows(case):
    """[(label, source dict)] for the case pass and every schedule pass."""
    return [('case pass', case['pass'])] + [(r['label'], r) for r in case['schedule']]


def bite_pass(case, src):
    p = case['pass']
    return BitePass(src['entry_thickness_m'], src['exit_thickness_m'], p['width_m'],
                    p['work_roll_radius_m'], src['mean_flow_stress_pa'],
                    src['friction_coefficient'], src['entry_tension_pa'], src['exit_tension_pa'])


def _logspace(lo, hi, n):
    return [lo * (hi / lo) ** (i / (n - 1)) for i in range(n)]


def is_mattress(bite):
    return MATTRESS_FLAG in bite.flags


def is_half_space(bite):
    return HALF_SPACE_FLAG in bite.flags


def is_foil_model(bite):
    """Either foil model (experimental mattress or reduced half-space)."""
    return is_mattress(bite) or is_half_space(bite)


def bite_source_word(bite):
    """'experimental_mattress', 'reduced_half_space' or the BiteResponse source."""
    if is_mattress(bite):
        return 'experimental_mattress'
    if is_half_space(bite):
        return 'reduced_half_space'
    return bite.source


# Inlet angle of the film [D, re-derived in SPEC17]: for a bite h(x) = h1 + x^2/R_c the inlet is
# at x_i = -sqrt(R_c*draft) and each roll surface's slope there is |x_i|/R_c = sqrt(draft/R_c).
# Hitchcock bite: R_c = R' (the deformed arc). Mattress bite: the roll is not an arc and its
# contact_radius_ratio L^2/(R*draft) is not a radius (it would give draft/L, the mean slope of
# the whole bite); the undeformed roll is used, R_c = R [BT-S3 EX]. The local slope of the
# mattress solution at the plastic entry is not used: its entry zone holds a rigid strip.
INLET_ANGLE_BASIS_MATTRESS = ('undeformed-roll inlet slope theta0 = sqrt(draft/R) [BT-S3 EX]; '
                              'the mattress contact_radius_ratio L^2/(R*draft) is not a radius')
INLET_ANGLE_BASIS_ARC = "inlet slope of the deformed circular arc theta0 = sqrt(draft/R') [D]"
INLET_ANGLE_BASIS_HALF_SPACE = INLET_ANGLE_BASIS_MATTRESS.replace('mattress', 'half-space')


def film_radius_ratio(bite):
    """Radius ratio R_c/R of the film's inlet angle (1.0 for a mattress or half-space bite)."""
    return 1.0 if is_foil_model(bite) else bite.contact_radius_ratio


def inlet_angle_basis(bite):
    if is_half_space(bite):
        return INLET_ANGLE_BASIS_HALF_SPACE
    return INLET_ANGLE_BASIS_MATTRESS if is_mattress(bite) else INLET_ANGLE_BASIS_ARC


def _mu_inputs(trib, src, radius, ratio, slip, exit_speed, mean_pressure_pa=None):
    h0, h1 = src['entry_thickness_m'], src['exit_thickness_m']
    extra = {} if mean_pressure_pa is None else {'mean_pressure_pa': mean_pressure_pa}
    return dict(extra, roll_surface_speed_m_s=exit_speed / (1 + slip),
                strip_entry_speed_m_s=exit_speed * h1 / h0, entry_thickness_m=h0,
                exit_thickness_m=h1, contact_radius_m=radius * ratio,
                plane_strain_yield_pa=2 / math.sqrt(3) * src['mean_flow_stress_pa'],
                back_tension_pa=src['entry_tension_pa'],
                inlet_temperature_k=trib['inlet_temperature_k'],
                thermal_correction=trib['thermal_correction'])


# same relative steps as mill_dynamics.flow_stress_sensitivity / friction_force_sensitivity
FLOW_STRESS_RELATIVE_STEP = 0.005
FRICTION_RELATIVE_STEP = 0.02


def bite_sensitivity(get_bite, bite_pass_, field, relative_step):
    """Central difference of the separating force and forward slip in ``field`` of the pass.

    ``get_bite(BitePass) -> BiteResponse`` derives the perturbed bites through the engine's
    bite cache with the SAME bite model as the operating bite (mill_dynamics' sensitivities
    always use the Hitchcock derivation, which rejects passes the mattress model solves and,
    where both work, would mix a Hitchcock force sensitivity with a mattress strip modulus).
    """
    nominal = getattr(bite_pass_, field)
    step = relative_step * nominal
    plus = get_bite(replace(bite_pass_, **{field: nominal + step}))
    minus = get_bite(replace(bite_pass_, **{field: nominal - step}))
    flags = []
    for f in tuple(plus.flags) + tuple(minus.flags):
        if f not in flags:
            flags.append(f)
    return {'dforce': (plus.separating_force_n - minus.separating_force_n) / (2 * step),
            'dslip': (plus.forward_slip_fraction - minus.forward_slip_fraction) / (2 * step),
            'step': step, 'relative_step': relative_step,
            'mean_force': 0.5 * (plus.separating_force_n + minus.separating_force_n),
            'bite_model': bite_source_word(plus),
            'flags': flags}


def flow_stress_sensitivity(get_bite, bite_pass_):
    d = bite_sensitivity(get_bite, bite_pass_, 'mean_flow_stress_pa', FLOW_STRESS_RELATIVE_STEP)
    return {'dforce_dflow_stress_m2': d['dforce'], 'dslip_dflow_stress_per_pa': d['dslip'],
            'flow_stress_step_pa': d['step'], 'relative_step': d['relative_step'],
            'mean_separating_force_n': d['mean_force'], 'bite_model': d['bite_model'],
            'flags': d['flags'],
            'basis': 'central difference of the bite of the operating bite model (+-0.5 %)'}


def friction_force_sensitivity(get_bite, bite_pass_):
    d = bite_sensitivity(get_bite, bite_pass_, 'friction_coefficient', FRICTION_RELATIVE_STEP)
    return {'dforce_dfriction_n': d['dforce'], 'dslip_dfriction': d['dslip'],
            'friction_step': d['step'], 'relative_step': d['relative_step'],
            'mean_separating_force_n': d['mean_force'], 'bite_model': d['bite_model'],
            'flags': d['flags'],
            'basis': 'central difference of the bite of the operating bite model (+-2 %)'}


def friction_at(trib, src, radius, ratio, slip, exit_speed, mean_pressure_pa=None):
    """Closure friction at a pass; ``mean_pressure_pa`` (of the pass's bite) is the bite state
    the computed valley models of the load-sharing closure need (the placeholder ignores it)."""
    lub, fin, clo = tribology_objects(trib)
    return bt.friction_at_speed(lub, fin, clo, **_mu_inputs(trib, src, radius, ratio, slip,
                                                           exit_speed, mean_pressure_pa))


LOAD_SHARING_ROW_KEYS = ('contact_area_ratio', 'contact_friction', 'valley_friction',
                         'valley_model', 'valley_film_thickness_m', 'valley_shear_stress_pa',
                         'valley_shear_capped', 'dmu_dlambda')


def _closure_row_keys(trib, res):
    """Keys of the load-sharing closure for a friction row (none for the placeholder)."""
    if not is_load_sharing(trib):
        return {}
    out = {k: res[k] for k in LOAD_SHARING_ROW_KEYS if k in res}
    out['closure_flags'] = [f for f in res['flags'] if f in (
        bt.LOAD_SHARING_FLAG, bt.PUBLISHED_CURVE_FLAG, bt.ENTERED_CONTACT_FRICTION_FLAG,
        bt.OUTSIDE_CURVE_FLAG, bt.LIMITING_SHEAR_FLAG)]
    return out


# ============================================================================= flow stress
def flow_stress_section(case, hardening):
    """Flow stress per pass from the hardening law (supplied value beside it)."""
    law = hardening_law(hardening, case['material'])
    ref = hardening['reference_thickness_m']
    rt = hardening.get('rate_temperature')
    rows, flags = [], []
    for label, src in pass_rows(case):
        h0, h1 = src['entry_thickness_m'], src['exit_thickness_m']
        row = {'label': label, 'entry_thickness_m': h0, 'exit_thickness_m': h1,
               'supplied_mean_flow_stress_pa': src['mean_flow_stress_pa']}
        try:
            if ref < h0 * (1 - 1e-9):
                raise ValueError(f'reference_thickness_m {ref:g} m is below the pass entry '
                                 f'thickness {h0:g} m')
            anneals = hardening.get('anneals')
            gauges = schedule_gauges(ref, h0, h1, anneals)
            res = bt.schedule_flow_stress(gauges, law,
                                          prior_equivalent_strain=hardening[
                                              'prior_equivalent_strain'],
                                          anneals=anneals)
            if anneals:           # SPEC29 package 16: per row only with anneals
                row['anneals_applied'] = [a for a in res['anneals']
                                          if a.get('status') == 'APPLIED']
            last = res['passes'][-1]
            for f in res['flags']:
                if f not in flags:
                    flags.append(f)
            row.update(computed_mean_flow_stress_pa=last['mean_flow_stress_pa'],
                       entry_equivalent_strain=last['entry_equivalent_strain'],
                       exit_equivalent_strain=last['exit_equivalent_strain'],
                       entry_flow_stress_pa=last['entry_flow_stress_pa'],
                       exit_flow_stress_pa=last['exit_flow_stress_pa'])
        except ValueError as exc:
            row['rejected'] = str(exc)
        if rt is not None and 'computed_mean_flow_stress_pa' in row:
            _rate_temperature_row(case, src, row, rt, flags)
        rows.append(row)
    out = {'status': bt.STATUS_HARDENING, 'law_type': hardening['law'],
           'law': asdict(law), 'prior_equivalent_strain': hardening['prior_equivalent_strain'],
           'reference_thickness_m': ref,
           'use_computed_flow_stress': hardening['use_computed_flow_stress'],
           'passes': rows, 'flags': flags,
           'note': 'Equivalent strain eps = prior + (2/sqrt(3))*ln(h_ref/h); the mean flow '
                   'stress of each pass is the strain average over that pass '
                   '(bite_tribology.schedule_flow_stress).'}
    # SPEC18 package 8: keys only when given (the artifacts stay additive)
    if rt is not None:
        out['rate_temperature'] = dict(
            rt, basis=RATE_TEMPERATURE_BASIS, consumers=RATE_TEMPERATURE_CONSUMERS,
            applied=rt['use_rate_temperature'], note=RATE_TEMPERATURE_NOTE,
            # SPEC29 package 6 (added key, only with an entered factor): reference only
            published_rate_bounds=published_rate_bounds(rows))
    out['alloy_group_context'] = alloy_group_context(case)
    if hardening.get('anneals'):      # SPEC29 package 16: keys only with entered anneals
        out['anneals'] = {'entered': [dict(a) for a in hardening['anneals']],
                          'basis': bt.ANNEAL_BASIS,
                          'references': [dict(r) for r in ANNEAL_REFERENCES],
                          'references_use': ANNEAL_REFERENCES_USE}
    return out


# ------------------------------------------------ rate and temperature (SPEC18 package 8, B1)
RATE_MEASURED_LIMIT_PER_S = 1e-2      # the measured range ends here [TM-LB1 EX]
RATE_EXTRAPOLATION_MULTIPLE = 100.0   # flag above 100 times it [SPEC18 package 8]
RATE_FROM_ARC_FLAG = 'STRAIN_RATE_FROM_UNDEFORMED_ARC'
BITE_TEMPERATURE_MISSING_FLAG = 'BITE_TEMPERATURE_NOT_AVAILABLE_REFERENCE_USED'
RATE_FACTOR_APPLIED_FLAG = 'FLOW_STRESS_RATE_TEMPERATURE_FACTOR_APPLIED'
RATE_EXTRAPOLATED_FLAG = 'RATE_SENSITIVITY_EXTRAPOLATED_BEYOND_MEASURED_RATES'
RATE_FACTOR_REJECTED_FLAG = 'RATE_TEMPERATURE_FACTOR_REJECTED'
RATE_TEMPERATURE_FLAGS = (RATE_FROM_ARC_FLAG, BITE_TEMPERATURE_MISSING_FLAG,
                          RATE_FACTOR_APPLIED_FLAG, RATE_EXTRAPOLATED_FLAG,
                          RATE_FACTOR_REJECTED_FLAG)
RATE_TEMPERATURE_BASIS = {
    'factor': '(rate/rate_ref)^m(T) * (1 - c_T*(T - T_ref)), m(T) = m + dm/dT*(T - T_ref) '
              'floored at 0 [form: TM report gap B1, "as the minimum"]',
    'strain_rate': 'mean bite rate (u/l_d)*ln(h0/h1) [TM gap B1] with l_d = sqrt(R*(h0 - h1)): '
                   'strain rate from the undeformed arc [D, SPEC18: avoids a fixed point with '
                   'the bite; the rate enters to the power m]',
    'bite_temperature': 'tribology.strip_entry_temperature_k + 0.5*strip_heat_fraction*w_pl/'
                        '(rho*c), w_pl = (2/sqrt(3))*Y*ln(h0/h1) from the unfactored flow '
                        'stress, rho*c 2.43e6 J/m3K [D, SPEC18: mid-bite strip temperature]; '
                        'the reference temperature without tribology'}
RATE_TEMPERATURE_NOTE = ('The measured rate sensitivity ends at 1e-2 /s [TM-LB1 EX]; rolling '
                         'rates are about five decades higher. The net of rate and temperature '
                         'at rolling conditions is not known; enter both or neither.')
# Which consumer takes the factored flow stress (use_rate_temperature true): it replaces the
# mean flow stress of every pass row of the effective case, so everything that reads that
# value takes it; the rows of process.flow_stress say so (flow_stress_with_rate_temperature_pa,
# used_mean_flow_stress_pa) and the flag FLOW_STRESS_RATE_TEMPERATURE_FACTOR_APPLIED is set.
RATE_TEMPERATURE_CONSUMERS = [
    {'consumer': 'bite_tribology.schedule_flow_stress', 'uses_factor': False,
     'how_shown': 'unchanged; its flag STRAIN_RATE_SENSITIVITY_IGNORED stays in its own result'},
    {'consumer': 'every bite model (Hitchcock, experimental mattress, reduced half-space) of '
                 'the case pass and the schedule', 'uses_factor': True,
     'how_shown': 'the bite takes the effective mean flow stress (effective_inputs.pass, '
                  'process.flow_stress.passes[].used_mean_flow_stress_pa)'},
    {'consumer': 'bite sensitivities (flow stress, friction, tensions, gauges)',
     'uses_factor': True,
     'how_shown': 'perturbed about the factored value; the strain-rate term itself is NOT a '
                  'force term in the stability calculation (chatter.rate_sensitivity_damping '
                  'reports it beside the heuristic bite damping)'},
    {'consumer': 'speed-change gauge shift (gauge_control)', 'uses_factor': True,
     'how_shown': 'through the bite; the factor is NOT re-evaluated at the changed speed'},
    {'consumer': 'pass heating', 'uses_factor': True,
     'how_shown': 'plastic work from the effective flow stress'},
    {'consumer': 'shape inputs and yield checks (width model, flatness)', 'uses_factor': True,
     'how_shown': 'through the bite and the effective flow stress'},
    {'consumer': 'the bite temperature of the factor itself', 'uses_factor': False,
     'how_shown': 'w_pl from the unfactored flow stress (bite_temperature_k in each row)'}]


# ------------------------------------------- published bounds of the rate term (SPEC29 package 6)
# L2 G-MAT-01. Reference only: shown beside the entered factor (rate_temperature), never used.
# Each published form on its own reference rate, as the source gives it. L2-TAN09's relative
# rate gradient (1100-H14, 3003-H24, to 1e3 /s) was read off a figure (Fig. 11a) by eye in the
# research note: it is listed, not entered as a value, until it is read from the paper.
PUBLISHED_RATE_TERMS = (
    {'id': 'L2-WAN97 1060', 'source': 'L2-WAN97', 'read_level': 'FT',
     'form': '(rate / 10 /s)^a1', 'parameter': 'a1', 'value': 0.0173,
     'reference_rate_per_s': 10.0, 'material': '1060 foil stock',
     'tested': 'cam-plastometer tests; test range and temper not stated',
     'note': 'text copy of the journal PDF; one table header damaged (the fourth column is not '
             'used)'},
    {'id': 'L2-WAN97 1100', 'source': 'L2-WAN97', 'read_level': 'FT',
     'form': '(rate / 10 /s)^a1', 'parameter': 'a1', 'value': 0.0309,
     'reference_rate_per_s': 10.0, 'material': '1100 foil stock',
     'tested': 'cam-plastometer tests; test range and temper not stated',
     'note': 'text copy of the journal PDF; one table header damaged (the fourth column is not '
             'used)'},
    {'id': 'TM-LB1', 'source': 'TM-LB1', 'read_level': 'EX',
     'form': '(rate / 1e-2 /s)^m', 'parameter': 'm', 'value': 0.027,
     'reference_rate_per_s': 1e-2, 'material': '16 µm 1235-H18 foil',
     'tested': '1e-5 to 1e-2 /s', 'note': 'the value the guide cites (L-MAT-01)'},
    {'id': 'L2-TAN09', 'source': 'L2-TAN09', 'read_level': 'FT',
     'form': '1 + C ln(rate / 1e-2 /s)', 'parameter': 'C', 'value': None,
     'reference_rate_per_s': 1e-2, 'material': 'half-hard 1100 (1100-H14) and 3003-H24',
     'tested': 'tensile tests from 1e-2 to 1e3 /s',
     'note': ('not entered as a value: the research note read C off Fig. 11a by eye (about '
              '0.004 to 0.008, a much smaller sensitivity than the other two); to be read from '
              'the paper before use')})
PUBLISHED_RATE_SENTENCE = ('Reference only, the entered factor is the one used: the published '
                           'rate terms disagree (a1 0.017 to 0.031 from a plastometer law for '
                           'foil stock, m 0.027 on 1235-H18 foil below 1e-2 /s, and a much '
                           'smaller one read by eye off a figure for half-hard 1100 and 3003, not '
                           'entered); none tested H18 foil between 1e3 and 1e4 /s.')


def published_rate_factors(strain_rate_per_s):
    """The factor on flow stress of each published rate term at one strain rate (None where the
    term is not entered as a value). Reference only."""
    rate = num('strain_rate_per_s', strain_rate_per_s, positive=True)
    return [{'id': t['id'], 'factor': (None if t['value'] is None else
                                       (rate / t['reference_rate_per_s']) ** t['value'])}
            for t in PUBLISHED_RATE_TERMS]


def published_rate_bounds(rows):
    """``published_rate_bounds`` of the rate-temperature block: the published terms and, per
    pass row with a strain rate, their factors (reference only)."""
    passes = [{'label': r['label'], 'strain_rate_per_s': r['strain_rate_per_s'],
               'factors': published_rate_factors(r['strain_rate_per_s'])}
              for r in rows if r.get('strain_rate_per_s')]
    return {'terms': [dict(t) for t in PUBLISHED_RATE_TERMS], 'passes': passes,
            'sentence': PUBLISHED_RATE_SENTENCE,
            'basis': ('reference only (SPEC29 package 6): each term on its own reference rate, as '
                      'published; the entered rate_temperature factor is the one used')}

def _rate_temperature_row(case, src, row, rt, flags):
    """Strain rate, bite temperature and factor of one pass row (SPEC18 package 8)."""
    trib = case['tribology']
    h0, h1 = src['entry_thickness_m'], src['exit_thickness_m']
    radius = case['pass']['work_roll_radius_m']
    y = row['computed_mean_flow_stress_pa']
    try:
        ld = math.sqrt(radius * (h0 - h1))
        rate = bt.mean_bite_strain_rate_per_s(src['exit_speed_m_s'], ld, h0, h1)
        row['strain_rate_per_s'] = rate
        row['strain_rate_contact_length_m'] = ld
        _add(flags, RATE_FROM_ARC_FLAG)
        if trib is not None:
            w_pl = 2 / math.sqrt(3) * y * math.log(h0 / h1)
            t = (trib['strip_entry_temperature_k'] + 0.5 * trib['strip_heat_fraction'] * w_pl
                 / bt.ALUMINIUM_VOLUMETRIC_HEAT_CAPACITY_J_M3K)
            row['bite_temperature_basis'] = 'mid-bite strip temperature [D, SPEC18]'
        else:
            t = rt['reference_temperature_k']
            row['bite_temperature_basis'] = ('reference temperature (no tribology: '
                                             'bite temperature not available)')
            _add(flags, BITE_TEMPERATURE_MISSING_FLAG)
        row['bite_temperature_k'] = t
        if rate > RATE_MEASURED_LIMIT_PER_S * RATE_EXTRAPOLATION_MULTIPLE:
            _add(flags, RATE_EXTRAPOLATED_FLAG)
        fr, ft, m = rate_temperature_factor(rt).parts(rate, t)
        row.update(rate_sensitivity_at_bite_temperature=m, rate_factor=fr,
                   temperature_factor=ft, rate_temperature_factor=fr * ft,
                   flow_stress_with_rate_temperature_pa=y * fr * ft)
    except ValueError as exc:
        row['rate_temperature_rejected'] = str(exc)
        _add(flags, RATE_FACTOR_REJECTED_FLAG)


def _add(flags, flag):
    if flag not in flags:
        flags.append(flag)


X2_SENTENCE = ('A positive stage-IV (late) hardening slope is right for 1200-type and '
               'solute-bearing grades [TM-LB3 AB] and wrong in sign for purified-matrix Al-Fe '
               'alloys and high-purity grades beyond 80 % reduction [TM-LB2 EX]; it is '
               'temperature-dependent in 8079 [TM-LB7 AB]. Nothing selects a law by alloy '
               'group: the law and its sign are your entry.')


def alloy_group_context(case):
    """The X2 sentence and the alloy-group table row for ``material.alloy``: the table
    (``band_products.alloy_group_reference``) has no alloy matching of its own, so no row is
    selected (SPEC18 package 8 left this open)."""
    return {'alloy': case['material']['alloy'], 'row': None,
            'reason': 'band_products.alloy_group_reference has no alloy matching of its own; '
                      'see that table (thin-gauge products guide) for the rows by alloy group',
            'sentence': X2_SENTENCE}


def rate_sensitivity_damping(case, bite, flow_section, dforce_dflow_stress_m2, heuristic):
    """The force term in phase with gap velocity that a rate-sensitive flow stress gives
    (SPEC18 package 8, D) [D, re-derived in SPEC18]: the thickness strain rate in the bite gains
    ``-h_dot/h_mean`` when the gap moves at ``h_dot``, so
    ``d(eps_dot)/eps_dot = -h_dot*l_d/(h_mean*u*ln(h0/h1))``, ``dY/Y = m*d(eps_dot)/eps_dot``,
    ``dF = F_Y*dY``. Hence ``F_hdot_rate = -F_Y*Y*m*l_d/(h_mean*u*ln(h0/h1))`` and the
    equivalent transit fraction ``beta_rate = F_hdot_rate*u/(F_h*l_d) =
    F_Y*Y*m/(Q*h_mean*ln(h0/h1))``, ``Q = -F_h``. REPORTED only: no stability calculation uses
    it."""
    p = case['pass']
    rows = [r for r in flow_section.get('passes') or [] if r.get('label') == 'case pass']
    if not rows or rows[0].get('rate_sensitivity_at_bite_temperature') is None:
        raise ValueError('no rate sensitivity for the case pass (its flow-stress row has no '
                         'rate and temperature factor)')
    m = rows[0]['rate_sensitivity_at_bite_temperature']
    h0, h1 = bite.entry_thickness_m, bite.exit_thickness_m
    h_mean, ln_r = 0.5 * (h0 + h1), math.log(h0 / h1)
    y, u, ld = p['mean_flow_stress_pa'], p['exit_speed_m_s'], bite.contact_length_m
    q = -bite.dforce_dexit_thickness_n_m
    f_hdot = -dforce_dflow_stress_m2 * y * m * ld / (h_mean * u * ln_r)
    beta = dforce_dflow_stress_m2 * y * m / (q * h_mean * ln_r)
    return {'rate_sensitivity': m, 'dforce_dgap_velocity_n_s_m': f_hdot,
            'equivalent_transit_fraction': beta, 'heuristic_transit_fraction': heuristic,
            'share_of_heuristic': beta / heuristic if heuristic else None,
            'formula': 'F_hdot_rate = -F_Y*Y*m*l_d/(h_mean*u*ln(h0/h1)); beta_rate = '
                       'F_Y*Y*m/(Q*h_mean*ln(h0/h1)), Q = -F_h',
            'basis': '[D, re-derived in SPEC18] rate-sensitive flow stress with the mean bite '
                     'strain rate; m at the bite temperature of the case pass; F_Y = dF/dY of '
                     'the operating bite model',
            'note': 'reported only: the stability results use the heuristic unchanged (gap C3 '
                    'is not implemented)'}


def apply_flow_stress(case, section):
    """Replace the supplied flow stress by the computed one in the case pass and schedule.

    Rows are matched by position (``flow_stress_section`` builds them from ``pass_rows`` in
    order), not by label: a schedule row may legally be labelled 'case pass' too."""
    rows = section['passes']
    if len(rows) != len(pass_rows(case)):
        raise ValueError('flow stress rows do not match the case pass and schedule')
    rt = section.get('rate_temperature')
    use_rt = rt is not None and rt['use_rate_temperature']
    for (_, src), row in zip(pass_rows(case), rows):
        if use_rt and 'flow_stress_with_rate_temperature_pa' in row:
            src['mean_flow_stress_pa'] = row['flow_stress_with_rate_temperature_pa']
            row['rate_temperature_factor_applied'] = True
            _add(section['flags'], RATE_FACTOR_APPLIED_FLAG)
        elif 'computed_mean_flow_stress_pa' in row:
            src['mean_flow_stress_pa'] = row['computed_mean_flow_stress_pa']
            if use_rt:
                row['rate_temperature_factor_applied'] = False
        row['used_mean_flow_stress_pa'] = src['mean_flow_stress_pa']


# ============================================================================= friction
def case_pass_bite(case, src, op_bite):
    """The operating bite when ``src`` IS the case pass (``band_width.is_case_pass`` on the
    effective case) and one exists, else None (the caller derives). Review finding: with a
    supplied bite the case-pass row of a per-row table re-derived a different bite."""
    from .band_width import is_case_pass     # local import: band_width imports this module
    return op_bite if op_bite is not None and is_case_pass(case, src) else None


def friction_single(case, src, trib, cache, op_bite=None):
    """Closure friction at the bite of the SUPPLIED friction (no fixed point): used for display
    when the computed friction does not replace the supplied one (that bite is derived anyway,
    except for the case pass with a supplied operating bite, which is used)."""
    radius = case['pass']['work_roll_radius_m']
    u = src['exit_speed_m_s']
    out = {'exit_speed_m_s': u, 'supplied_friction_coefficient': src['friction_coefficient'],
           'method': 'single evaluation at the contact radius of the supplied-friction bite'}
    try:
        bite = (case_pass_bite(case, src, op_bite)
                or cache.get(bite_pass(case, src)))
        ratio, slip = bite.contact_radius_ratio, bite.forward_slip_fraction
        film_ratio, basis = film_radius_ratio(bite), inlet_angle_basis(bite)
        out['bite_source'] = bite_source_word(bite)
        p_mean = bite_mean_pressure_pa(case, bite)
    except ValueError as exc:
        ratio, slip = 1.0, 0.0
        film_ratio, basis = 1.0, INLET_ANGLE_BASIS_MATTRESS + ' (no bite)'
        p_mean = None
        out['bite_error'] = str(exc)
        out['method'] += ' (bite rejected: undeformed roll radius used)'
    res = friction_at(trib, src, radius, film_ratio, slip, u, p_mean)
    out.update(_closure_row_keys(trib, res))
    out.update(computed_friction_coefficient=res['friction_coefficient'], converged=None,
               iterations=[], contact_radius_ratio=ratio, forward_slip_fraction=slip,
               film_inlet_radius_ratio=film_ratio, inlet_angle_basis=basis,
               film_thickness_m=res['film_thickness_m'], film_ratio=res['film_ratio'],
               regime=res['regime'],
               in_common_industrial_window=res['in_common_industrial_window'],
               dmu_droll_speed_per_m_s=res['dmu_dspeed_per_m_s'],
               dmu_dexit_speed_per_m_s=res['dmu_dspeed_per_m_s'] / (1 + slip))
    return out


def friction_fixed_point(case, src, trib, cache):
    """friction -> bite -> R' -> friction (<= 5 passes) at the pass's own exit speed."""
    radius = case['pass']['work_roll_radius_m']
    u = src['exit_speed_m_s']
    ratio, slip = 1.0, 0.0
    film_ratio, basis = 1.0, INLET_ANGLE_BASIS_MATTRESS + ' (no bite)'
    p0 = None
    if is_load_sharing(trib) and trib['friction_closure']['valley_model'] != 'constant':
        # the computed valley models need a bite state from the start: the supplied-friction
        # bite's mean pressure (its own derivation; a rejection rejects the row)
        p0 = bite_mean_pressure_pa(case, cache.get(bite_pass(case, src)))
    first = friction_at(trib, src, radius, film_ratio, slip, u, p0)
    mu = first['friction_coefficient']
    history = [{'iteration': 0, 'contact_radius_ratio': ratio, 'forward_slip_fraction': slip,
                'friction_coefficient': mu}]
    converged, error, last, bite = False, None, first, None
    for k in range(1, FRICTION_FIXED_POINT_ITERATIONS + 1):
        trial = dict(src, friction_coefficient=mu)
        try:
            bite = cache.get(bite_pass(case, trial))
        except ValueError as exc:
            error = str(exc)
            bite = None
            break
        ratio, slip = bite.contact_radius_ratio, bite.forward_slip_fraction
        film_ratio, basis = film_radius_ratio(bite), inlet_angle_basis(bite)
        res = friction_at(trib, src, radius, film_ratio, slip, u,
                          bite_mean_pressure_pa(case, bite))
        new = res['friction_coefficient']
        history.append({'iteration': k, 'contact_radius_ratio': ratio,
                        'forward_slip_fraction': slip, 'friction_coefficient': new,
                        'bite_friction_coefficient': mu})
        last = res
        if abs(new - mu) <= FRICTION_FIXED_POINT_TOL:
            converged = True
            break
        mu = new
    f = 1 + slip
    out = {'exit_speed_m_s': u, 'supplied_friction_coefficient': src['friction_coefficient'],
           'computed_friction_coefficient': mu, 'converged': converged,
           'iterations': history, 'tolerance': FRICTION_FIXED_POINT_TOL,
           'contact_radius_ratio': ratio, 'forward_slip_fraction': slip,
           'film_inlet_radius_ratio': film_ratio, 'inlet_angle_basis': basis,
           'film_thickness_m': last['film_thickness_m'], 'film_ratio': last['film_ratio'],
           'regime': last['regime'],
           'in_common_industrial_window': last['in_common_industrial_window'],
           'dmu_droll_speed_per_m_s': last['dmu_dspeed_per_m_s'],
           'dmu_dexit_speed_per_m_s': last['dmu_dspeed_per_m_s'] / f,
           'bite_source': None if bite is None else bite_source_word(bite),
           'method': 'fixed point friction -> bite -> contact radius -> friction'}
    out.update(_closure_row_keys(trib, last))
    if error is not None:
        out['bite_error'] = error
    return out


def friction_section(case, trib, cache, op_bite=None):
    """Per-pass friction. ``op_bite``: the supplied operating bite (or None), used by the
    single evaluation for the case pass and any identical schedule row; the fixed point
    (use_computed_friction) iterates friction, so its bites are genuinely different passes."""
    rows = []
    fixed = trib['use_computed_friction']
    for label, src in pass_rows(case):
        try:
            row = (friction_fixed_point(case, src, trib, cache) if fixed
                   else friction_single(case, src, trib, cache, op_bite))
        except ValueError as exc:
            row = {'exit_speed_m_s': src['exit_speed_m_s'],
                   'supplied_friction_coefficient': src['friction_coefficient'],
                   'rejected': str(exc)}
        row['label'] = label
        rows.append(row)
    lub = tribology_objects(trib)[0]
    flags = [bt.PLACEHOLDER_FLAG]
    if is_load_sharing(trib):
        flags = [bt.LOAD_SHARING_FLAG, bt.ENTERED_CONTACT_FRICTION_FLAG]
        if trib['friction_closure']['contact_ratio_curve'] is None:
            flags.append(bt.PUBLISHED_CURVE_FLAG)
        for row in rows:
            for f in row.get('closure_flags') or []:
                if f not in flags:
                    flags.append(f)
    if not lub.is_default_law():       # keys only then: default results unchanged
        for row in rows:
            row['viscosity_law'] = lub.viscosity_law_text()
        flags += lub.viscosity_flags(trib['inlet_temperature_k'])
    extra = {}
    if lub.limiting_shear_stress_at(1.0) is not None:   # supplied: check against the bound
        notes = []
        for (label, src), row in zip(pass_rows(case), rows):
            try:
                bite = case_pass_bite(case, src, op_bite) or cache.get(bite_pass(case, src))
            except ValueError:
                continue
            p_mean = bite.separating_force_n / (case['pass']['width_m'] * bite.contact_length_m)
            f, sentences = lub.limiting_shear_check(p_mean)
            row['limiting_shear_stress_over_mean_pressure'] = (
                lub.limiting_shear_stress_at(p_mean) / p_mean)
            if f:
                row['lubricant_flags'] = f
                notes += sentences
                for x in f:
                    if x not in flags:
                        flags.append(x)
        if notes:
            extra['limitations'] = [notes[0]]
    if is_load_sharing(trib):
        extra['limitations'] = list(bt.LOAD_SHARING_LIMITATIONS) + extra.get('limitations', [])
        return {'status': bt.STATUS_LOAD_SHARING,
                'use_computed_friction': trib['use_computed_friction'],
                'operating': rows[0], 'schedule': rows[1:], **extra, 'flags': flags,
                'note': bt.LOAD_SHARING_NOTE + (
                    ' With use_computed_friction the friction is a fixed point friction -> '
                    f'bite -> friction (at most {FRICTION_FIXED_POINT_ITERATIONS} passes); '
                    'otherwise it is evaluated once at the supplied-friction bite.')}
    return {'status': bt.STATUS_FRICTION, 'use_computed_friction': trib['use_computed_friction'],
            'operating': rows[0], 'schedule': rows[1:], **extra,
            'flags': flags,
            'note': ('PLACEHOLDER friction closure (not fitted): its end values 0.09 and 0.008 '
                     'match the one abstract on aluminium [BT-S6 AB], but it keeps friction '
                     'near 0.09 over most of the common industrial film-ratio window (0.01-0.5), '
                     'so neither its level nor its slope with speed (dmu/du) is supported. '
                     'With use_computed_friction the friction is a fixed point friction -> '
                     f'bite -> R\' -> friction (at most {FRICTION_FIXED_POINT_ITERATIONS} passes, '
                     f'tolerance {FRICTION_FIXED_POINT_TOL:g}); otherwise it is evaluated once '
                     'at the contact radius of the supplied-friction bite.')}


def apply_friction(case, section):
    rows = [section['operating']] + section['schedule']
    for (label, src), row in zip(pass_rows(case), rows):
        if 'computed_friction_coefficient' in row:
            src['friction_coefficient'] = row['computed_friction_coefficient']
        row['used_friction_coefficient'] = src['friction_coefficient']


def friction_curve_not_formed(slip):
    """``process.friction_speed_curve`` of a pass whose forward slip lies outside the range the
    curve is formed for: ``NOT_ASSESSABLE`` with the slip and a plain reason, never ``FAILED``
    (the friction used by the pass is unchanged; the readers take no slope from it)."""
    lim = bt.CURVE_FORWARD_SLIP_LIMIT
    return {'status': 'NOT_ASSESSABLE', 'not_supplied': False, 'forward_slip_fraction': slip,
            'forward_slip_range': [-lim, lim], 'flags': [],
            'reason': (f'the forward slip of the pass under study, {slip:.3g}, is outside the '
                       f'range the friction-against-speed curve is formed for ({-lim:g} to '
                       f'{lim:g}); the curve and its slope are not formed, the friction of the '
                       'pass is unchanged')}


def friction_curve(case, trib, bite):
    p = case['pass']
    radius = p['work_roll_radius_m'] * film_radius_ratio(bite)
    speeds = sorted(set(_logspace(*CURVE_SPEEDS_M_S, CURVE_POINTS)
                        + [p['exit_speed_m_s']] + list(SLOPE_REFERENCE_SPEEDS_M_S)))
    lub, fin, clo = tribology_objects(trib)
    curve = bt.friction_speed_curve(
        lub, fin, clo, exit_speeds_m_s=speeds, entry_thickness_m=p['entry_thickness_m'],
        exit_thickness_m=p['exit_thickness_m'], contact_radius_m=radius,
        plane_strain_yield_pa=2 / math.sqrt(3) * p['mean_flow_stress_pa'],
        back_tension_pa=p['entry_tension_pa'], inlet_temperature_k=trib['inlet_temperature_k'],
        forward_slip_fraction=bite.forward_slip_fraction,
        thermal_correction=trib['thermal_correction'],
        mean_pressure_pa=bite_mean_pressure_pa(case, bite))
    pts = [{k: q[k] for k in ('exit_speed_m_s', 'friction_coefficient', 'film_thickness_m',
                              'film_ratio', 'regime', 'dmu_dexit_speed_per_m_s')}
           for q in curve['points']]
    by_speed = {q['exit_speed_m_s']: q for q in pts}
    a, b = SLOPE_REFERENCE_SPEEDS_M_S
    mean_slope = ((by_speed[b]['friction_coefficient'] - by_speed[a]['friction_coefficient'])
                  / (b - a))
    op = by_speed[p['exit_speed_m_s']]
    return {'status': curve['status'], 'points': pts,
            'operating_exit_speed_m_s': p['exit_speed_m_s'],
            'operating_friction_coefficient': op['friction_coefficient'],
            'supplied_friction_coefficient': p['friction_coefficient'],
            'contact_radius_m': radius, 'forward_slip_fraction': bite.forward_slip_fraction,
            'inlet_angle_basis': inlet_angle_basis(bite),
            'mean_slope_per_m_s': mean_slope, 'mean_slope_speeds_m_s': [a, b],
            'flags': curve['flags'],
            **({'closure_note': bt.LOAD_SHARING_NOTE} if is_load_sharing(trib) else {}),
            'note': 'Contact radius and forward slip held at the operating bite; the absolute '
                    'values are placeholders, the slope is the useful output.'}


# ============================================================================= heating
def friction_power_per_width(case, src, bite, cells, roll_e, roll_nu, state=None):
    """Interface slip dissipation of the pass, both interfaces, per unit width [W/m].

    ``state``: the half-space state of ``bite`` (``_BiteCache.state_for``); without it a
    half-space bite is solved again."""
    p = case['pass']
    h0, h1, u = src['entry_thickness_m'], src['exit_thickness_m'], src['exit_speed_m_s']
    width, radius = p['width_m'], p['work_roll_radius_m']
    if is_half_space(bite):
        if state is not None:
            diss = state['extra']['slip_dissipation_both_interfaces_over_roll_speed_n']
            slip = bite.forward_slip_fraction
        else:
            from .halfspace_bite import engine_nominal, solve_half_space_bite   # local
            r = solve_half_space_bite(
                h0, h1, width, radius, src['mean_flow_stress_pa'],
                src['friction_coefficient'], src['entry_tension_pa'], src['exit_tension_pa'],
                roll_youngs_modulus_pa=roll_e, roll_poisson_ratio=roll_nu,
                strip_plane_strain_modulus_pa=(case['material']['youngs_modulus_pa']
                                               / (1 - ALUMINIUM_NU ** 2)),
                shear_cap_factor=case['model_options'].get('shear_cap_factor', 1.0))
            diss, slip = (engine_nominal(r['slip_dissipation_both_interfaces_over_roll_speed_n']),
                          engine_nominal(r['forward_slip_fraction']))
        return (diss * (u / (1 + slip)) / width,
                'reduced half-space slip dissipation x roll surface speed / width')
    if is_mattress(bite):
        m = solve_mattress_bite(h0, h1, width, radius, src['mean_flow_stress_pa'],
                                src['friction_coefficient'], src['entry_tension_pa'],
                                src['exit_tension_pa'], roll_youngs_modulus_pa=roll_e,
                                roll_poisson_ratio=roll_nu, cells=max(cells, 200))
        vr = u / (1 + m['forward_slip_fraction'])
        return (m['slip_dissipation_both_interfaces_over_roll_speed_n'] * vr / width,
                'experimental mattress slip dissipation x roll surface speed / width')
    if bite.source == 'supplied':
        return 0.0, 'not available for a supplied bite response (friction power set to 0)'
    s = Scenario('band_heat', True, h0, h1, width, u * h1 / h0, radius, STRIP_DENSITY_KG_M3,
                 src['mean_flow_stress_pa'], src['friction_coefficient'],
                 src['entry_tension_pa'], src['exit_tension_pa'], 1.0)
    res = _solve_grid(s, cells, 'established', None, radius * bite.contact_radius_ratio)
    return (res['solid_slip_dissipation_both_interfaces_w'] / width,
            'slab solid_slip_dissipation_both_interfaces_w at the Hitchcock contact radius / '
            'width')


COMPUTED_HEAT_FLAG = 'STRIP_HEAT_FRACTION_COMPUTED_FROM_INTERFACE_MODEL'
SUPPLIED_HEAT_FLAG = 'STRIP_HEAT_FRACTION_SUPPLIED_NOT_COMPUTED'
ROLL_ENTRY_ASSUMED_FLAG = 'ROLL_ENTRY_TEMPERATURE_ASSUMED_COOLANT_OR_OIL'
HEAT_SHARE_DIFFERENCE_WARN = 0.1      # report: entered and computed share differ by more


def use_computed_heat_partition(trib):
    return bool(trib and trib.get('use_computed_heat_partition'))


def _roll_thermal_inputs(case):
    w = case.get('width_model')
    if w is not None:
        r = w['roll']
        return (r['conductivity_w_mk'], r['density_kg_m3'], r['specific_heat_j_kgk'],
                'width_model.roll')
    from .roll_thermal import RollThermalProperties   # local: defaults only
    d = RollThermalProperties(radius_m=1.0, barrel_length_m=1.0)
    return (d.conductivity_w_mk, d.density_kg_m3, d.specific_heat_j_kgk,
            'defaults of roll_thermal.RollThermalProperties (no width_model.roll)')


SURFACE_CYCLE_ENTRY_FLAG = 'ROLL_ENTRY_TEMPERATURE_FROM_SURFACE_CYCLE'
SPRAY_BALANCE_ENTRY_FLAG = 'ROLL_ENTRY_TEMPERATURE_FROM_SPRAY_BALANCE'
SPRAY_BALANCE_BASIS = (
    'steady balance of the roll with its spray, solved together with the strip share [D, SPEC29 '
    'A12]: T_roll = T_coolant + (heat of the bite into one roll per width)/(2*pi*R*(h_spray + '
    'h_background)), the mean around the roll under the strip; no heat flow along the barrel')
SPRAY_BALANCE_PROBE_K = 10.0      # step of the linear solve (the partition is linear in it)


def spray_balance_entry(case, bite_heat_per_width, partition):
    """(roll surface temperature entering the bite, basis) from the steady balance of the roll
    with its spray, or None without a width model (the roll then enters at the oil temperature,
    as before). ``partition(roll_entry)``: the pass's ``pass_heat_partition``. The computed strip
    share is linear in the roll's entry temperature, so two evaluations give the solution."""
    w = case.get('width_model')
    if w is None:
        return None
    h = w['spray_header']['spray_mean_htc_w_m2k'] + w['spray_header']['background_htc_w_m2k']
    t_c = w['coolant_temperature_k']
    shares = []
    for t in (t_c, t_c + SPRAY_BALANCE_PROBE_K):
        f = partition((t, SPRAY_BALANCE_BASIS)).get('strip_heat_fraction_computed')
        if f is None:
            return None
        shares.append(f)
    slope = (shares[1] - shares[0]) / SPRAY_BALANCE_PROBE_K
    if not h > 0:
        return None
    a = bite_heat_per_width / (2 * 2 * math.pi * case['pass']['work_roll_radius_m'] * h)
    rise = max(0.0, a * (1 - shares[0]) / (1 + a * slope))
    return t_c + rise, SPRAY_BALANCE_BASIS


def pass_heat_partition(case, src, bite, trib, plastic_power, friction_power, friction_row,
                        roll_entry=None):
    """``heat_partition`` of one pass (SPEC18 package 9), or ``not_supplied`` with the reason.
    Reported beside the supplied share; it drives pass heating and the width model's default
    roll heat fraction only with ``tribology.use_computed_heat_partition``."""
    if trib is None:
        return not_supplied('needs tribology')
    if bite is None:
        return not_supplied('needs a bite')
    lub, _, clo = tribology_objects(trib)
    film = (friction_row or {}).get('film_thickness_m')
    hc_given = trib.get('interface_conductance_w_m2k')
    if hc_given is None and not film:
        return not_supplied('needs the film thickness of the pass (its friction row) or '
                            'tribology.interface_conductance_w_m2k')
    k_r, rho_r, c_r, roll_basis = _roll_thermal_inputs(case)
    w = case.get('width_model')
    if roll_entry is not None:                      # SPEC18 package 10
        t_r0, t_basis = roll_entry
    elif w is not None:
        t_r0, t_basis = w['coolant_temperature_k'], 'width_model.coolant_temperature_k'
    else:
        t_r0, t_basis = trib['inlet_temperature_k'], 'tribology.inlet_temperature_k'
    u = src['exit_speed_m_s']
    kw = dict(plastic_power_per_width_w_m=plastic_power,
              friction_power_per_width_w_m=friction_power,
              contact_length_m=bite.contact_length_m,
              roll_surface_speed_m_s=u / (1 + bite.forward_slip_fraction),
              exit_thickness_m=src['exit_thickness_m'], exit_speed_m_s=u,
              entry_thickness_m=src['entry_thickness_m'],
              strip_entry_temperature_k=trib['strip_entry_temperature_k'],
              roll_entry_surface_temperature_k=t_r0, roll_conductivity_w_mk=k_r,
              roll_density_kg_m3=rho_r, roll_specific_heat_j_kgk=c_r)
    if hc_given is not None:
        hc, hc_basis = hc_given, 'tribology.interface_conductance_w_m2k (entered)'
    else:
        k_oil = lub.effective_conductivity_w_mk()
        hc = k_oil / film
        hc_basis = (f'k_oil/h = {k_oil:g} W/mK / {film:.4g} m [row A3]; k_oil '
                    + ('[M] default 0.13 W/mK (published for a kerosine foil base oil: 0.125 '
                       'W/mK at ambient pressure, 0.25 W/mK in the nip [E6 FT])'
                       if lub.conductivity_w_mk is None else 'entered')
                    + '; film: smooth inlet film of the friction row ('
                    + str((friction_row or {}).get('bite_source') or 'bite') + ' bite, '
                    + (clo.model if trib.get('friction_closure') else 'placeholder_exponential')
                    + ' closure)')
    res = bt.heat_partition(interface_conductance_w_m2k=hc, **kw)
    out = dict(res)
    out['interface_conductance_basis'] = hc_basis
    out['film_thickness_m'] = film if hc_given is None else None
    out['roll_properties_basis'] = roll_basis
    out['roll_entry_surface_temperature_k'] = t_r0
    out['roll_entry_surface_temperature_basis'] = t_basis
    out['flags'] = list(res['flags']) + [
        ROLL_ENTRY_ASSUMED_FLAG if roll_entry is None else
        SPRAY_BALANCE_ENTRY_FLAG if t_basis == SPRAY_BALANCE_BASIS else SURFACE_CYCLE_ENTRY_FLAG]
    out['supplied_strip_heat_fraction'] = trib['strip_heat_fraction']
    out['measured_strip_share_foil_mill'] = {
        'range': list(bt.MEASURED_FOIL_STRIP_SHARE),
        'source': '[V abstract: Yin et al. 2003; TM-LA19 AB] measurement on a foil mill, '
                  'a net balance; gauge and speed not in the abstract'}
    if hc_given is None:
        out['strip_heat_fraction_at_published_oil_conductivities'] = [
            {'oil_conductivity_w_mk': k, 'tag': tag,
             'strip_heat_fraction': bt.heat_partition(interface_conductance_w_m2k=k / film,
                                                      **kw)['strip_heat_fraction_computed']}
            for k, tag in zip(bt.PUBLISHED_OIL_CONDUCTIVITIES_W_MK,
                              ('[E6 FT] ambient pressure', '[E6 FT] in the nip'))]
    return out


def coupled_heat_partition(case, src, bite, trib, plastic_power, friction_power, friction_row):
    """``pass_heat_partition`` with the roll entering at its steady temperature where the
    computed share drives the heating (SPEC29 A12 fix 4: strip and roll solved together); as
    before where the share is only reported beside the entered one."""
    def partition(entry=None):
        return pass_heat_partition(case, src, bite, trib, plastic_power, friction_power,
                                   friction_row, roll_entry=entry)
    if not use_computed_heat_partition(trib):
        return partition()
    entry = spray_balance_entry(case, plastic_power + friction_power, partition)
    return partition(entry)


HEAT_SHARE_OFFSET_BASIS = (
    'offset form of the friction law [derived in SPEC24]: share = entered share + [computed '
    'share at this state - computed share at the operating point] (heat_share_anchor), clipped '
    'to [0, 1]; the computed share is the bite heat partition, which counts the bite heat only')


def heating_row(case, src, bite, trib, cells, roll_e, roll_nu, state=None, friction_row=None,
                heat_share_anchor=None):
    """One pass's heating. ``heat_share_anchor`` (SPEC24 package 8, the set-up check's
    sensitivity states only): the computed strip share at the operating point; the strip share
    then follows the computed one by the offset form (``HEAT_SHARE_OFFSET_BASIS``) unless the
    computed share already drives the heating (``use_computed_heat_partition``). Exact only
    when the bite is the only heat source (L14): roll-end heaters are not in the computed
    share, and the caller says so."""
    power, basis = friction_power_per_width(case, src, bite, cells, roll_e, roll_nu, state)
    fs = trib['strip_heat_fraction'] if trib else 0.0
    t_in = trib['strip_entry_temperature_k'] if trib else 293.15

    def heating(share):
        return bt.pass_heating(entry_thickness_m=src['entry_thickness_m'],
                               exit_thickness_m=src['exit_thickness_m'],
                               exit_speed_m_s=src['exit_speed_m_s'],
                               mean_flow_stress_pa=src['mean_flow_stress_pa'],
                               strip_heat_fraction=share, entry_temperature_k=t_in,
                               friction_power_per_width_w_m=power,
                               temperature_limit_k=trib['temperature_limit_k'] if trib else None)
    res = heating(fs)
    part = None
    if trib is not None:      # SPEC18 package 9 (none without tribology: rows unchanged)
        try:
            part = coupled_heat_partition(case, src, bite, trib,
                                          res['plastic_power_per_width_w_m'], power,
                                          friction_row)
        except ValueError as exc:
            part = failed('heat_partition', exc)
    f_c = (part or {}).get('strip_heat_fraction_computed')
    computed_used = use_computed_heat_partition(trib) and f_c is not None
    offset = {}
    if computed_used:
        res = heating(min(1.0, max(0.0, f_c)))
    elif heat_share_anchor is not None:
        if f_c is None:
            offset = {'strip_heat_fraction_offset_status': 'NOT_AVAILABLE_SHARE_HELD'}
        else:
            d = f_c - heat_share_anchor
            share = fs + d
            res = heating(min(1.0, max(0.0, share)))
            offset = {'strip_heat_fraction_offset_status': 'APPLIED',
                      'strip_heat_fraction_offset': d,
                      'strip_heat_fraction_offset_clipped': not 0.0 <= share <= 1.0,
                      'strip_heat_fraction_basis': HEAT_SHARE_OFFSET_BASIS}
    flags = list(res['flags'])
    if computed_used:
        flags = [COMPUTED_HEAT_FLAG if f == SUPPLIED_HEAT_FLAG else f for f in flags]
    if bite.source == 'supplied' and not is_foil_model(bite):
        flags.append('FRICTION_POWER_NOT_AVAILABLE_FOR_SUPPLIED_BITE')
    extra = {}
    if part is not None:
        extra['heat_partition'] = part
        if f_c is not None and not use_computed_heat_partition(trib):
            extra['supplied_minus_computed_strip_heat_fraction'] = fs - f_c
        if computed_used:
            extra['strip_heat_fraction_basis'] = ('computed: bite heat partition '
                                                  '(heat_partition, clipped to [0, 1])')
    extra.update(offset)
    return {**_heating_keys(res, power, basis, flags), **extra}


def _heating_keys(res, power, basis, flags):
    return {'plastic_power_per_width_w_m': res['plastic_power_per_width_w_m'],
            'friction_power_per_width_w_m': power, 'friction_power_basis': basis,
            'bite_heat_per_width_w_m': res['bite_heat_per_width_w_m'],
            'strip_heat_fraction': res['strip_heat_fraction'],
            'roll_heat_fraction_per_roll': res['roll_heat_fraction_per_roll'],
            'heat_to_each_work_roll_per_width_w_m': res['heat_to_each_work_roll_per_width_w_m'],
            'entry_temperature_k': res['entry_temperature_k'],
            'exit_temperature_k': res['exit_temperature_k'],
            'strip_temperature_rise_k': res['strip_temperature_rise_k'],
            'temperature_limit_k': res['temperature_limit_k'], 'flags': flags}


def state_bite_view(state):
    """The object ``offset_friction_law`` reads, from a nominal roll-gap state
    (``band_diagnosis.NominalPassStates.state``, ``_BiteCache.state``): ``flags`` (the state's
    flags with the model's flag added: ``MATTRESS_FLAG`` for the experimental foil model,
    ``HALF_SPACE_FLAG`` for the half-space model, so ``is_foil_model`` and
    ``film_radius_ratio`` read it as they read a derived bite), ``forward_slip_fraction``,
    ``contact_radius_ratio``, ``separating_force_n`` (the state's ``force_n``),
    ``contact_length_m`` and ``source`` ('derived', as ``coil_states`` names a state's bite).
    The same attributes ``setup_sensitivity._BiteView`` gives from a result's bite."""
    flags = list(state.get('flags') or [])
    extra = {'experimental_mattress': MATTRESS_FLAG,
             'reduced_half_space': HALF_SPACE_FLAG}.get(state.get('model'))
    if extra is not None and extra not in flags:
        flags.append(extra)
    return SimpleNamespace(flags=tuple(flags),
                           forward_slip_fraction=state['forward_slip_fraction'],
                           contact_radius_ratio=state['contact_radius_ratio'],
                           separating_force_n=state['force_n'],
                           contact_length_m=state['contact_length_m'], source='derived')


NOMINAL_HEATING_BASIS = ('power balance of the nominal state: friction power = roll power '
                         '(mill_limits.pass_quantities) + net tension power - homogeneous '
                         'plastic power')


def nominal_heating(case, src, state):
    """The pass heating of a nominal roll-gap state (SPEC27 package 1; the pass search's strip
    exit temperature). ``case``: validated; ``src``: the pass (entry and exit thickness, exit
    speed, mean flow stress, entry and exit tension); ``state``: its nominal state.

    The engine's ``heating_row`` forms the friction power from the bite's slip dissipation
    (``friction_power_per_width``); this helper forms it from the power balance the mill-limit
    self-check uses (``mill_limits.power_balance``): bite dissipation = roll power + net tension
    power, friction power = dissipation - plastic power; then ``bite_tribology.pass_heating``
    with the ENTERED strip heat share (``tribology.strip_heat_fraction``; 0 and 293.15 K entry
    without tribology, as ``heating_row``), or with ``tribology.use_computed_heat_partition`` the
    computed share, as the engine (SPEC29 A12 fix 4; the entered one where it cannot be formed,
    and the row's flags say which). The two agree within the power-balance tolerance
    where the balance holds. Roll-end heaters are in neither; a
    heat-share anchor is not applied. Returns the keys of a heating row (``_heating_keys``).
    ``ValueError`` when the state has no torque (no roll power), and when the balance gives a
    negative friction power beyond the power-balance tolerance of the dissipation (below it the
    friction power is set to 0 and the basis says so)."""
    from . import mill_limits as ml    # local: this module's own imports stay as they were
    q, _ = ml.pass_quantities(case, src, state, 1.0)
    if q['roll_mechanical_power_w'] is None:
        raise ValueError('the roll-gap result gives no torque for this pass, so the pass '
                         'heating cannot be formed from the roll power')
    width = case['pass']['width_m']
    h0, h1, u = src['entry_thickness_m'], src['exit_thickness_m'], src['exit_speed_m_s']
    tension = (src['exit_tension_pa'] - src['entry_tension_pa']) * h1 * u * width
    total = (q['roll_mechanical_power_w'] + tension) / width
    p_pl = 2 / math.sqrt(3) * src['mean_flow_stress_pa'] * math.log(h0 / h1) * h1 * u
    power, basis = total - p_pl, NOMINAL_HEATING_BASIS
    if power < 0:
        if -power > ml.POWER_BALANCE_TOLERANCE * abs(total):
            raise ValueError(f'the power balance of the nominal state gives a negative friction '
                             f'power ({power:.4g} W/m): the roll power and the tension power '
                             f'are below the plastic power')
        power, basis = 0.0, basis + ' (a negative value within the balance tolerance set to 0)'
    trib = case.get('tribology')
    share = trib['strip_heat_fraction'] if trib else 0.0
    f_c = nominal_strip_share(case, src, state, trib, p_pl, power)
    res = bt.pass_heating(entry_thickness_m=h0, exit_thickness_m=h1, exit_speed_m_s=u,
                          mean_flow_stress_pa=src['mean_flow_stress_pa'],
                          strip_heat_fraction=(share if f_c is None
                                               else min(1.0, max(0.0, f_c))),
                          entry_temperature_k=(trib['strip_entry_temperature_k'] if trib
                                               else 293.15),
                          friction_power_per_width_w_m=power,
                          temperature_limit_k=trib['temperature_limit_k'] if trib else None)
    flags = list(res['flags'])
    if f_c is not None:
        flags = [COMPUTED_HEAT_FLAG if f == SUPPLIED_HEAT_FLAG else f for f in flags]
    return _heating_keys(res, power, basis, flags)


def nominal_strip_share(case, src, state, trib, plastic_power, friction_power):
    """The computed strip share of a nominal state where ``use_computed_heat_partition`` is on,
    with the oil film of that state; None where it is off or cannot be formed."""
    if not use_computed_heat_partition(trib):
        return None
    try:
        view = state_bite_view(state)
        row = friction_at(trib, src, case['pass']['work_roll_radius_m'], film_radius_ratio(view),
                          view.forward_slip_fraction, src['exit_speed_m_s'],
                          bite_mean_pressure_pa(case, view))
        part = coupled_heat_partition(case, src, view, trib, plastic_power, friction_power, row)
        return part.get('strip_heat_fraction_computed')
    except (ValueError, KeyError, ZeroDivisionError):
        return None


def heating_section(case, trib, cache, op_bite, cells, roll_e, roll_nu, friction=None,
                    heat_share_anchor=None):
    """``friction``: the friction section (its rows give each pass's film thickness, matched
    by position) for the computed heat partition (SPEC18 package 9). ``heat_share_anchor``
    (SPEC24 package 8): for the operating row only (``heating_row``)."""
    fr_rows = ([friction.get('operating')] + list(friction.get('schedule') or [])
               if isinstance(friction, dict) and 'operating' in friction else [])
    rows = []
    for i, (label, src) in enumerate(pass_rows(case)):
        row = {'label': label, 'exit_thickness_m': src['exit_thickness_m'],
               'exit_speed_m_s': src['exit_speed_m_s']}
        try:
            bite = op_bite if i == 0 else (case_pass_bite(case, src, op_bite)
                                           or cache.get(bite_pass(case, src)))
            if bite is None:
                raise ValueError('no bite response for the case pass')
            state_for = getattr(cache, 'state_for', None)
            state = state_for(bite) if state_for is not None and is_half_space(bite) else None
            row.update(heating_row(case, src, bite, trib, cells, roll_e, roll_nu, state,
                                   fr_rows[i] if i < len(fr_rows) else None,
                                   **({'heat_share_anchor': heat_share_anchor}
                                      if i == 0 and heat_share_anchor is not None else {})))
        except ValueError as exc:
            row['rejected'] = str(exc)
        rows.append(row)
    return {'status': bt.STATUS_HEATING, 'operating': rows[0], 'schedule': rows[1:],
            'note': 'Bite heat per width = homogeneous plastic work + interface slip '
                    'dissipation of the pass solution; strip keeps strip_heat_fraction, each '
                    'work roll (1 - strip_heat_fraction)/2 (bite_tribology.pass_heating).'}


# ============================================================================= speed-consistent
OFFSET_FRICTION_LAW = ('mu(x) = mu_used + [mu_closure(x) - mu_closure(x_op)], floored at the '
                       'closure\'s valley friction at the operating point: the closure supplies '
                       'the change, the friction used at the operating point the level; the '
                       'inlet-angle radius, the forward slip and the mean bite pressure are held '
                       'at the operating bite')


def offset_friction_law(trib, case, bite):
    """The offset friction law of the speed-consistent chatter scan (SPEC24 package 8: the ONE
    helper the scan and the set-up check's sensitivity run share). ``trib``: the validated
    tribology whose closure supplies the change; ``case['pass']``: the operating pass (its
    friction is the level, ``mu_used``); ``bite``: the operating bite (any object with
    ``flags``, ``forward_slip_fraction``, ``contact_radius_ratio``, ``separating_force_n`` and
    ``contact_length_m``), whose inlet-angle radius, forward slip and mean pressure are held.

    Returns ``(law, held)``: ``law(u, trib_at=None, grouped=False) -> (mu, mu_closure)`` with
    ``mu = max(floor, mu_used + mu_closure(u) - mu_closure(u_op))``, the closure evaluated at
    exit speed ``u`` with ``trib_at`` (default ``trib``: a moved oil temperature or roughness
    enters here) and at the operating speed with ``trib``; ``held`` the held values, the
    anchor and the floor (the placeholder's ``mu_v``; the load-sharing closure's valley
    friction at the operating point). With ``grouped=True`` the operating point with
    ``trib_at`` None gives exactly ``mu_used`` (the change is formed first and is exactly zero,
    L8)."""
    p = case['pass']
    radius = p['work_roll_radius_m']
    ratio, slip = film_radius_ratio(bite), bite.forward_slip_fraction
    _, _, closure = tribology_objects(trib)
    p_mean = bite_mean_pressure_pa(case, bite)
    anchor_res = friction_at(trib, p, radius, ratio, slip, p['exit_speed_m_s'], p_mean)
    anchor = anchor_res['friction_coefficient']
    # floor: the closure's valley friction (the placeholder's mu_v; the load-sharing closure's
    # valley friction at the operating point)
    floor = anchor_res.get('valley_friction', closure.mu_v)
    mu_used = p['friction_coefficient']

    def law(u, trib_at=None, grouped=False):
        raw = friction_at(trib if trib_at is None else trib_at, p, radius, ratio, slip, u,
                          p_mean)['friction_coefficient']
        # the closure's SLOPE is used, anchored at the friction used at the operating point;
        # ``grouped`` (the set-up check) forms the change first, so that no change gives
        # exactly mu_used (L8); the scan keeps its own order (its results stay bit-identical)
        if grouped:
            return max(floor, mu_used + (raw - anchor)), raw
        return max(floor, mu_used + raw - anchor), raw
    return law, {'contact_radius_ratio_held': ratio, 'forward_slip_fraction_held': slip,
                 'mean_pressure_held_pa': p_mean, 'closure_friction_at_operating_speed': anchor,
                 'friction_used': mu_used, 'floor': floor, 'law': OFFSET_FRICTION_LAW}


def offset_friction(trib, case, bite, u, trib_at=None, grouped=False):
    """The friction of the offset law at exit speed ``u`` (``offset_friction_law``)."""
    return offset_friction_law(trib, case, bite)[0](u, trib_at, grouped)[0]


def speed_consistent_critical_speed(case, trib, cache, stand, spans, beta, op_bite, scan_range):
    """Exit speed u with u = u_crit(mu(u)) (friction falls with speed), both beta and 0."""
    p = case['pass']
    law, held = offset_friction_law(trib, case, op_bite)
    ratio, slip = held['contact_radius_ratio_held'], held['forward_slip_fraction_held']
    anchor, mu_used = held['closure_friction_at_operating_speed'], held['friction_used']
    memo = {}

    def at(u):
        if u not in memo:
            mu, raw = law(u)
            row = {'exit_speed_m_s': u, 'friction_coefficient': mu,
                   'placeholder_closure_friction_coefficient': raw}
            try:
                bite = cache.get(bite_pass(case, dict(p, friction_coefficient=mu)))
                c = critical_speed(stand, bite, spans, speed_range_m_s=scan_range,
                                   bite_damping_transit_fraction=beta)
                c0 = c.get('without_bite_damping', c)
                row.update(critical_exit_speed_m_s=_crit(c, scan_range),
                           critical_exit_speed_without_bite_damping_m_s=_crit(c0, scan_range),
                           critical_status=c['status'])
            except ValueError as exc:
                row['rejected'] = str(exc)
            memo[u] = row
        return memo[u]

    def g(u, key):
        r = at(u)
        if 'rejected' in r:
            return None
        uc = r[key]
        return -math.inf if uc is None else u - uc

    speeds = _logspace(*SPEED_CONSISTENT_SCAN_M_S, SPEED_CONSISTENT_POINTS)
    roots, lowest, unrefined = {}, {}, {}
    for key in ('critical_exit_speed_m_s', 'critical_exit_speed_without_bite_damping_m_s'):
        vals = [(u, g(u, key)) for u in speeds]
        vals = [(u, v) for u, v in vals if v is not None]
        root, status = None, 'NO_CROSSING_IN_SCAN'
        if vals and vals[0][1] >= 0 and vals[0][0] != speeds[0]:
            # the lower scan speeds have no bite (rejected by the operating bite's model): the
            # crossing lies at or below the lowest assessable speed, not at it
            status = 'UNSTABLE_AT_LOWEST_ASSESSABLE_SPEED'
            lowest[key] = vals[0][0]
        elif vals and vals[0][1] >= 0:
            status, root = 'UNSTABLE_AT_LOWEST_SCANNED_SPEED', vals[0][0]
        else:
            for (ua, va), (ub, vb) in zip(vals, vals[1:]):
                if va < 0 <= vb:
                    root, brk = _illinois(lambda u: g(u, key), ua, va, ub, vb)
                    status = 'CROSSING_FOUND'
                    if brk is not None:      # not refined to the tolerance: say so
                        status = 'CROSSING_BRACKETED_NOT_REFINED'
                        unrefined[key] = list(brk)
                    break
        roots[key] = (root, status)
    scan = [memo[u] for u in sorted(memo)]
    names = {'critical_exit_speed_m_s': 'with_bite_damping',
             'critical_exit_speed_without_bite_damping_m_s': 'without_bite_damping'}
    extra = ({'lowest_assessable_exit_speed_m_s': {names[k]: v for k, v in lowest.items()},
              'scan_note': 'speeds below the lowest assessable one have no roll bite with the '
                           "operating bite's model (see scan[].rejected)"}
             if lowest else {})          # keys only then
    if unrefined:                        # keys only then
        extra['crossing_bracket_m_s'] = {names[k]: v for k, v in unrefined.items()}
    if is_load_sharing(trib):            # keys only then: default results unchanged
        extra['friction_closure'] = 'load_sharing_curve'
        extra['closure_note'] = ('The load-sharing closure supplies the slope (the '
                                 '"placeholder_closure_*" keys hold its values); floored at its '
                                 'valley friction at the operating point.')
    return {**extra, 'status': roots['critical_exit_speed_m_s'][1],
            'speed_consistent_critical_exit_speed_m_s': roots['critical_exit_speed_m_s'][0],
            'speed_consistent_critical_exit_speed_without_bite_damping_m_s':
                roots['critical_exit_speed_without_bite_damping_m_s'][0],
            'status_without_bite_damping': roots[
                'critical_exit_speed_without_bite_damping_m_s'][1],
            'bite_damping_transit_fraction': beta, 'contact_radius_ratio_held': ratio,
            'inlet_angle_basis': inlet_angle_basis(op_bite),
            'friction_used_at_operating_speed': mu_used,
            'placeholder_closure_friction_at_operating_speed': anchor,
            'friction_law': ('mu(u) = mu_used + [mu_closure(u) - mu_closure(u_op)], floored at '
                             'the closure mu_v: the placeholder closure supplies the slope, the '
                             'friction used at the operating point the level'),
            'forward_slip_fraction_held': slip, 'scan': scan,
            'relative_tolerance': SPEED_CONSISTENT_REL_TOL,
            'note': 'Solves u = u_crit(mu(u)) by a log-speed scan and Illinois regula falsi in '
                    'log speed (bracket below 1 % or 6 iterations); mu(u) from the '
                    'placeholder closure with the inlet-angle radius and forward slip held at '
                    'the operating bite. Friction falling with speed lowers the critical speed.'}


def _illinois(fun, a, fa, b, fb):
    """Root of fun in log(u) between a (fa < 0) and b (fb >= 0): Illinois regula falsi.
    Returns (root, bracket): ``bracket`` is None when the bracket closed to the tolerance,
    else the last bracket ``(a, b)`` (the bite rejected a point inside it, or the iteration
    limit came first): the root is then an estimate inside that bracket."""
    la, lb = math.log(a), math.log(b)
    if math.isinf(fa):
        fa = -b          # 'stable over the scan' at a: treat as far below the root
    side = 0
    closed = False
    for _ in range(SPEED_CONSISTENT_MAX_ITERATIONS):
        if lb - la <= math.log1p(SPEED_CONSISTENT_REL_TOL):
            closed = True
            break
        lc = (la * fb - lb * fa) / (fb - fa)
        lc = min(max(lc, la + 0.02 * (lb - la)), lb - 0.02 * (lb - la))
        fc = fun(math.exp(lc))
        if fc is None:
            break
        if math.isinf(fc):
            fc = -math.exp(lb)
        if fc >= 0:
            lb, fb = lc, fc
            if side == 1:
                fa /= 2
            side = 1
        else:
            la, fa = lc, fc
            if side == -1:
                fb /= 2
            side = -1
    else:
        closed = lb - la <= math.log1p(SPEED_CONSISTENT_REL_TOL)
    root = math.exp((la * fb - lb * fa) / (fb - fa)) if fb != fa else math.exp(lb)
    return root, (None if closed else (math.exp(la), math.exp(lb)))


def _crit(c, scan_range):
    if c['status'] == 'UNSTABLE_AT_LOWEST_SCANNED_SPEED':
        return scan_range[0]
    return c['critical_exit_speed_m_s']


CHATTER_NOT_RELIABLE = 'NOT_RELIABLE_ABOVE_SPAN_WAVE_LIMIT'
CHATTER_RELIABLE = 'WITHIN_SPAN_WAVE_LIMIT'


def chatter_reliability(onsets_hz, limit_hz):
    """The one rule of the chatter reliability (SPEC12 A3): not reliable when any chatter
    onset frequency lies above the span-wave limit (the lumped spans hold below it)."""
    onsets = [f for f in onsets_hz if f]
    return CHATTER_NOT_RELIABLE if onsets and max(onsets) > limit_hz else CHATTER_RELIABLE


def span_wave_limit_hz(case):
    sp = case['spans']
    c = math.sqrt(sp['strip_youngs_modulus_pa'] / STRIP_DENSITY_KG_M3)
    return min(c / (2 * sp['entry_span_length_m']), c / (2 * sp['exit_span_length_m']))


# ============================================================================= gauge control
def _response_rows(res, names):
    rows = []
    for name, r in zip(names, res['responses']):
        rows.append({'source': name, 'frequency_hz': r['frequency_hz'],
                     'with_agc_exit_thickness_per_unit_disturbance':
                         r['exit_thickness_per_unit_disturbance'],
                     'with_agc_exit_thickness_phase_rad': r['exit_thickness_phase_rad'],
                     'no_agc_exit_thickness_per_unit_disturbance':
                         r['no_agc_exit_thickness_per_unit_disturbance'],
                     'no_agc_exit_thickness_phase_rad': r['no_agc_exit_thickness_phase_rad'],
                     'cylinder_stroke_per_unit_disturbance':
                         r['cylinder_stroke_per_unit_disturbance'],
                     'agc_to_no_agc_magnitude_ratio': r['agc_to_no_agc_magnitude_ratio']})
    return rows


def _agc_crit_summary(st):
    w, wo = st['critical_speed_with_agc'], st['critical_speed_without_agc']
    return {'agc': st['agc'], 'stable_at_operating_speed': st['stable'],
            'max_growth_rate_per_s': st['max_growth_rate_per_s'],
            'critical_exit_speed_with_agc_m_s': w['critical_exit_speed_m_s'],
            'critical_status_with_agc': w['status'],
            'critical_exit_speed_without_agc_m_s': wo['critical_exit_speed_m_s'],
            'critical_speed_relative_change': st['critical_speed_relative_change'],
            'critical_exit_speed_with_agc_without_bite_damping_m_s':
                w.get('without_bite_damping', {}).get('critical_exit_speed_m_s'),
            'critical_status_with_agc_without_bite_damping':
                w.get('without_bite_damping', {}).get('status'),
            'critical_exit_speed_without_agc_without_bite_damping_m_s':
                wo.get('without_bite_damping', {}).get('critical_exit_speed_m_s'),
            'critical_speed_relative_change_without_bite_damping':
                st.get('critical_speed_relative_change_without_bite_damping'),
            'onset_frequency_with_agc_hz': w['onset_frequency_hz'],
            'flags': st['flags']}


def gauge_control_section(case, gc, stand, bite, spans, beta, roll_freqs, trib, get_bite,
                          scan_range):
    p = case['pass']
    u = p['exit_speed_m_s']
    agc = agc_of(gc)
    names = sorted(roll_freqs)
    freqs = [roll_freqs[n] for n in names]
    out = {'status': md.STATUS, 'not_supplied': False, 'inputs': dict(gc),
           'roll_frequencies_hz': dict(roll_freqs), 'flags': [], 'limitations': [],
           'static_formulas_label': STATIC_LABEL}
    for dist, key in (('work_backup_runout', 'runout'), ('entry_thickness', 'entry_thickness')):
        res = md.agc_frequency_response(stand, bite, spans, u, agc, freqs, disturbance=dist,
                                        bite_damping_transit_fraction=beta)
        out[key] = {'disturbance': dist, 'disturbance_unit': res['disturbance_unit'],
                    'responses': _response_rows(res, names),
                    'analytic_static_with_agc_tension_off':
                        res['analytic_static_exit_thickness_per_unit_disturbance_tension_off'],
                    'analytic_static_no_agc_tension_off':
                        res['analytic_static_exit_thickness_per_unit_disturbance_tension_off_'
                            'no_agc']}
        if dist == 'work_backup_runout':
            out['eccentricity_amplification_vs_no_agc'] = res[
                'eccentricity_amplification_vs_no_agc']
            out['mill_modulus_n_m'] = res['mill_modulus_n_m']
            out['strip_modulus_n_m'] = res['strip_modulus_n_m']
    st = md.agc_stability(stand, bite, spans, u, agc, speed_range_m_s=scan_range,
                          bite_damping_transit_fraction=beta)
    out['chatter_with_loop'] = {'supplied_loop': _agc_crit_summary(st)}
    if gc['force_filter_hz'] is None:
        st2 = md.agc_stability(stand, bite, spans, u, agc_of(gc, DEFAULT_FORCE_FILTER_HZ),
                               speed_range_m_s=scan_range, bite_damping_transit_fraction=beta)
        out['chatter_with_loop']['with_25_hz_force_filter'] = _agc_crit_summary(st2)
    else:
        out['chatter_with_loop']['with_25_hz_force_filter'] = None
    out['flags'].append('AGC_CHATTER_INTERACTION_DEPENDS_ON_LOOP_ROLL_OFF')
    out['limitations'].append(
        'An idealised first-order cylinder loop lags 90 degrees above its bandwidth and acts as '
        'negative damping of the loaded stand mode; a real loop rolls off faster. The AGC '
        'chatter numbers are shown for the supplied loop and with a 25 Hz force filter; they '
        'do not enter the hypothesis evidence.')
    out['speed_change_gauge_shift'] = None
    if trib is not None:
        try:
            sens = friction_force_sensitivity(get_bite, bite_pass(case, p))
            radius = p['work_roll_radius_m']
            lo_u = 0.5 * u
            p_mean = bite_mean_pressure_pa(case, bite)
            mu_hi = friction_at(trib, p, radius, film_radius_ratio(bite),
                                bite.forward_slip_fraction, u, p_mean)['friction_coefficient']
            mu_lo = friction_at(trib, p, radius, film_radius_ratio(bite),
                                bite.forward_slip_fraction, lo_u, p_mean)['friction_coefficient']
            shift = md.speed_change_gauge_shift(sens['dforce_dfriction_n'], mu_hi - mu_lo,
                                                stand.mill_modulus_n_m, bite.strip_modulus_n_m,
                                                gc['compensation_gain'])
            out['speed_change_gauge_shift'] = {
                'from_exit_speed_m_s': lo_u, 'to_exit_speed_m_s': u,
                'friction_at_low_speed': mu_lo, 'friction_at_operating_speed': mu_hi,
                'delta_friction': mu_hi - mu_lo,
                'dforce_dfriction_n': sens['dforce_dfriction_n'],
                'sensitivity_bite_model': sens['bite_model'],
                'exit_thickness_change_m': shift['exit_thickness_change_m'],
                'exit_thickness_change_without_agc_m':
                    shift['exit_thickness_change_without_agc_m'],
                'separating_force_change_n': shift['separating_force_change_n'],
                'cylinder_stroke_change_m': shift['cylinder_stroke_change_m'],
                'label': STATIC_LABEL}
            if is_load_sharing(trib):          # key only then: default results unchanged
                out['speed_change_gauge_shift']['friction_closure'] = 'load_sharing_curve'
            if supplied_bite_mix(bite):
                note = SENSITIVITY_MIX_NOTE.format(sens['bite_model'])
                out['speed_change_gauge_shift']['flags'] = [SENSITIVITY_MIX_FLAG]
                out['speed_change_gauge_shift']['note'] = note
                out['flags'].append(SENSITIVITY_MIX_FLAG)
                out['limitations'].append(note)
        except ValueError as exc:
            out['speed_change_gauge_shift'] = {'rejected': str(exc)}
    return out


# ============================================================================= drive
def drive_modes(drive):
    tm = md.torsional_modes(drive['inertias_kg_m2'], drive['stiffnesses_n_m_rad'])
    modes = [{'name': f'torsional_{i + 1}', 'frequency_hz': f, 'family': 'torsional_drive'}
             for i, f in enumerate(tm['elastic_frequencies_hz'])]
    return tm, modes


def drive_section(case, drive, stand, bite, spans, beta, gc):
    tm, modes = drive_modes(drive)
    u = case['pass']['exit_speed_m_s']
    out = {'status': md.STATUS, 'not_supplied': False, 'inputs': dict(drive),
           'torsional': {k: tm[k] for k in ('frequencies_hz', 'elastic_frequencies_hz',
                                            'mode_shapes', 'rigid_body_mode_present',
                                            'first_elastic_frequency_hz', 'flags')},
           'catalogue_modes': modes,
           'pitch_at_operating_speed_m': [{'name': m['name'], 'frequency_hz': m['frequency_hz'],
                                           'strip_pitch_m': u / m['frequency_hz']}
                                          for m in modes],
           'roll_speed_ripple': None}
    if bite is not None and modes:
        try:
            agc = agc_of(gc) if gc else None
            rr = md.roll_speed_ripple_response(stand, bite, spans, u,
                                               [m['frequency_hz'] for m in modes], agc=agc,
                                               bite_damping_transit_fraction=beta)
            out['roll_speed_ripple'] = {
                'with_agc': agc is not None, 'disturbance_unit': 'm/s of roll surface speed',
                'responses': [{k: r[k] for k in (
                    'frequency_hz', 'exit_thickness_per_unit_disturbance',
                    'exit_thickness_per_relative_speed_m', 'entry_tension_per_unit_disturbance',
                    'exit_tension_per_unit_disturbance')} for r in rr['responses']],
                'analytic_dc_limit': rr['analytic_dc_limit'], 'flags': rr['flags']}
        except ValueError as exc:
            out['roll_speed_ripple'] = {'rejected': str(exc)}
    return out


# ============================================================================= incoming
def incoming_section(case, iv, stand, bite, spans, beta, gc, get_bite):
    p = case['pass']
    u = p['exit_speed_m_s']
    h0, h1 = p['entry_thickness_m'], p['exit_thickness_m']
    dy = iv['flow_stress_variation_fraction'] * p['mean_flow_stress_pa']
    alpha = gc['compensation_gain'] if gc else 0.0
    sens = flow_stress_sensitivity(get_bite, bite_pass(case, p))
    shift = md.hardness_gauge_shift(sens['dforce_dflow_stress_m2'], dy, stand.mill_modulus_n_m,
                                    bite.strip_modulus_n_m, alpha)
    out = {'status': md.STATUS, 'not_supplied': False, 'inputs': dict(iv),
           'flow_stress_amplitude_pa': dy,
           'dforce_dflow_stress_m2': sens['dforce_dflow_stress_m2'],
           'dslip_dflow_stress_per_pa': sens['dslip_dflow_stress_per_pa'],
           'sensitivity_bite_model': sens['bite_model'],
           'static': {'compensation_gain': alpha,
                      'exit_thickness_change_m': shift['exit_thickness_change_m'],
                      'exit_thickness_change_without_agc_m':
                          shift['exit_thickness_change_without_agc_m'],
                      'relative_exit_thickness_change': shift['exit_thickness_change_m'] / h1,
                      'label': STATIC_LABEL},
           'coil_synchronous': None, 'flags': list(sens['flags'])}
    if supplied_bite_mix(bite):
        out['flags'].append(SENSITIVITY_MIX_FLAG)
        out['limitations'] = [SENSITIVITY_MIX_NOTE.format(sens['bite_model'])]
    d_coil = case['kinematics']['entry_coil_diameter_m']
    if iv['coil_synchronous']:
        if d_coil is None:
            out['coil_synchronous'] = not_supplied('kinematics.entry_coil_diameter_m is null')
        else:
            cs = md.coil_synchronous_frequencies(u * h1 / h0, d_coil, 3, entry_thickness_m=h0,
                                                 exit_thickness_m=h1)
            agc = agc_of(gc) if gc else md.GaugemeterAGC(0.0, DEFAULT_FORCE_FILTER_HZ)
            res = md.agc_frequency_response(
                stand, bite, spans, u, agc, [x['frequency_hz'] for x in cs['harmonics']],
                disturbance='flow_stress', flow_sensitivity=sens,
                bite_damping_transit_fraction=beta)
            rows = []
            for x, r in zip(cs['harmonics'], res['responses']):
                rows.append({'order': x['order'], 'frequency_hz': x['frequency_hz'],
                             'exit_strip_pitch_m': x['exit_strip_pitch_m'],
                             'exit_thickness_amplitude_with_agc_m':
                                 r['exit_thickness_per_unit_disturbance'] * dy
                                 if gc else None,
                             'exit_thickness_amplitude_no_agc_m':
                                 r['no_agc_exit_thickness_per_unit_disturbance'] * dy})
            out['coil_synchronous'] = {'entry_coil_diameter_m': d_coil,
                                       'entry_speed_m_s': u * h1 / h0,
                                       'decoiler_rotation_hz': cs['decoiler_rotation_hz'],
                                       'harmonics': rows}
    return out


SENSITIVITY_MIX_FLAG = 'FORCE_SENSITIVITY_DERIVED_NOT_FROM_SUPPLIED_BITE'
SENSITIVITY_MIX_NOTE = ('With a supplied bite response the force sensitivity here comes from '
                        'perturbed bites of the derived bite model ({}) while the strip modulus '
                        'is the supplied one, so the two may be inconsistent.')


def supplied_bite_mix(bite):
    """True when ``bite`` is a supplied (override) bite: finite-difference force sensitivities
    then come from a derived model and are combined with the supplied strip modulus."""
    return bite.source == 'supplied' and not is_foil_model(bite)


def replace_bite_flags(bite, extra):
    return replace(bite, flags=tuple(bite.flags) + tuple(f for f in extra if f not in bite.flags))


# ============================================ friction identification (SPEC18 package 7, BT-G6)
# Inversion of a constant-friction bite to entered pass records (force, and where measured
# forward slip and torque). Every number below is the brief's (SPEC18 package 7) [D].
IDENT_STATUS = 'IDENTIFIED_FROM_ENTERED_RECORDS_NOT_VERIFIED'
IDENT_BRACKET = (0.003, 0.3)
IDENT_REL_TOL = 1e-4               # relative, in the matched quantity
IDENT_MAX_SOLVES = 12              # secant of mu_F
IDENT_REFINE_SOLVES = 8            # refinement of a scan root (slip, torque) [D]
IDENT_EDGE_HALVINGS = 6            # halvings of a refused stretch's edge [D, as the route's]
IDENT_SCAN = (0.4, 2.5, 9)         # geometric scan around mu_F
IDENT_EXPONENT_STEP = 0.01         # mu_F*(1 +- 0.01)
IDENT_CONSISTENT_LIMIT = 2.0       # |normalised residual|
IDENT_WEAK_SLIP_EXPONENT = 0.5
IDENT_Y_SCALE = (0.5, 2.0)
IDENT_NEWTON_ITERATIONS = 8
IDENT_PARABOLA_STEPS = 6           # repeated parabola of the joint fit [D, deviation]
IDENT_PARABOLA_TOL = 1e-4          # in ln mu [D]
IDENT_DIFFERS_FRACTION = 0.20
IDENT_MIN_CONTACT_RATIO = 0.05
IDENT_FILM_RATIO_SPREAD = 0.20
IDENT_DEFAULT_VALLEY_FRICTION = 0.008
PASS_RECORD_UNCERTAINTY_DEFAULTS = {'force_uncertainty_fraction': 0.05,
                                    'slip_uncertainty_absolute': 0.01,
                                    'torque_uncertainty_fraction': 0.10}   # [D] analyst choices
IDENT_FLAG = 'FRICTION_IDENTIFIED_FROM_ENTERED_RECORDS'
IDENT_WEAK_SLIP_FLAG = 'FORWARD_SLIP_INSENSITIVE_TO_FRICTION_IN_THIS_REGIME'
IDENT_SLIP_NOT_REPRODUCED_FLAG = 'MEASURED_SLIP_NOT_REPRODUCED_BY_CONSTANT_FRICTION_BITE'
IDENT_DIFFERS_FLAG = 'IDENTIFIED_FRICTION_DIFFERS_FROM_CASE_FRICTION'
IDENT_FLAGS = (IDENT_FLAG, IDENT_WEAK_SLIP_FLAG, IDENT_SLIP_NOT_REPRODUCED_FLAG, IDENT_DIFFERS_FLAG)
IDENT_WEAK_SLIP_SENTENCE = ('with a no-slip zone the forward slip hardly depends on friction; the '
                            'force is the better indicator here')
IDENT_TWO_UNKNOWNS_NOTE = 'two unknowns from two numbers: there is no redundancy to check them'
IDENT_HOW_TO_USE = ('to use a value, enter it as pass.friction_coefficient; nothing is applied '
                    'automatically')
IDENT_UNCERTAINTY_BASIS = ('[D, first-order propagation] u = (entered uncertainty of the '
                           'quantity)/|d(quantity)/d ln(mu)| at mu_F (force and torque in ln, '
                           'slip absolute); interval mu*exp(-u) to mu*exp(+u)')
IDENT_LIMITATIONS = [
    'Constant friction through the bite: a friction distribution is the published remedy for '
    'foil forward slip [BT-S5 AB]; it is not built.',
    'The bite model\'s own status enters the identified value: on the published foil case the '
    'mattress bite gives W_bar 49.8 and the reduced half-space bite 88.9 to 92.9, while the '
    'printed model gives 78 to 134 depending on an unstated end length; an identified friction '
    'absorbs that spread, by about 12 % from load and 30 % from slip on that case.',
    'Flow stress is taken as entered (the force-and-slip pair also returns a flow-stress scale, '
    'with no redundancy to check it).',
    'Forward slip of the reduced half-space bite is defined to elastic order only (the no-slip '
    'zone creeps by up to 0.6 %, which is 1 to 2.5 % of the slip; SPEC18 package 2, item 4).',
    'Simple forward-slip formulas are reported as unreliable [BT-S37 SN]; none is used.',
    'No closed-gap load share: the logged force is compared with the roll-gap force only, so '
    'where the work rolls touch outside the strip the friction from force is too high (on the '
    'demo route\'s final foil pass, with 21.5 % of the screw load through the roll contact, '
    'by about 11 %).',       # SPEC26 section 0 item 5 [computed, s42/p26/a04_kiss.py]
    'The entered numbers are not verified: calibrated stays false.']


def _quantity_of(state, name):
    return {'force': state['force_n'], 'slip': state['forward_slip_fraction'],
            'torque': state.get('torque_per_work_roll_nm')}[name]


class _Solver:
    """Counts the distinct solves of one record; ``solve(mu, y_scale)`` -> state or None."""

    def __init__(self, fun):
        self.fun, self.seen, self.errors = fun, {}, {}

    def __call__(self, mu, y_scale=1.0):
        key = (mu, y_scale)
        if key not in self.seen:
            try:
                self.seen[key] = self.fun(mu, y_scale)
            except ValueError as exc:
                self.seen[key] = None
                self.errors[key] = str(exc)
        return self.seen[key]

    @property
    def solves(self):
        return len(self.seen)


def _residual(name, state, meas, unc):
    """Normalised residual of one quantity: ln for force and torque, absolute for slip."""
    v = _quantity_of(state, name)
    if v is None or (name != 'slip' and v <= 0):
        return None
    if name == 'slip':
        return (v - meas) / unc
    return math.log(v / meas) / unc


def _match_error(name, value, meas, unc):
    """g(mu) of a root search: ln ratio for force/torque, difference for slip; and the test."""
    if name == 'slip':
        return value - meas, abs(value - meas) <= IDENT_REL_TOL * max(abs(meas), unc)
    return math.log(value / meas), abs(value / meas - 1) <= IDENT_REL_TOL


def _not_found(reason, **extra):
    return dict({'status': 'NOT_FOUND', 'value': None, 'reason': reason}, **extra)


def _secant_force(solver, mu0, meas):
    """Step 1: mu with F_model(mu) = F_meas (secant in ln mu from the case friction and
    mu*(F_meas/F_model)^(1/2); <= 12 solves; bracket [0.003, 0.3])."""
    lo, hi = (math.log(x) for x in IDENT_BRACKET)
    x0 = min(max(math.log(mu0), lo), hi)
    st = solver(math.exp(x0))
    if st is None:
        return _not_found('the bite model rejected the pass at the case friction: '
                          + solver.errors[(math.exp(x0), 1.0)])
    g0, ok = _match_error('force', st['force_n'], meas, 0.0)
    if ok:
        return {'status': 'FOUND', 'value': math.exp(x0), 'solves': 1}
    x1 = x0 - 0.5 * g0
    used = 1
    while used < IDENT_MAX_SOLVES:
        at_edge = False
        if x1 < lo or x1 > hi:
            edge = lo if x1 < lo else hi
            if x0 == edge:
                return _not_found(f'no friction in [{IDENT_BRACKET[0]:g}, {IDENT_BRACKET[1]:g}] '
                                  f'reproduces the force (the model force at {math.exp(edge):.4g} '
                                  f'is {st["force_n"]:.4g} N against {meas:.4g} N)',
                                  solves=used)
            x1, at_edge = edge, True
        mu1 = math.exp(x1)
        st1 = solver(mu1)
        used += 1
        if st1 is None:
            return _not_found(f'the bite model rejected the pass at friction {mu1:.4g}: '
                              + solver.errors[(mu1, 1.0)], solves=used)
        g1, ok = _match_error('force', st1['force_n'], meas, 0.0)
        if ok:
            return {'status': 'FOUND', 'value': mu1, 'solves': used}
        if g1 == g0:
            return _not_found('the force does not change with friction here', solves=used)
        x2 = x1 - g1 * (x1 - x0) / (g1 - g0)
        if at_edge and (x2 - x1) * (x1 - x0) > 0:
            return _not_found(f'no friction in [{IDENT_BRACKET[0]:g}, {IDENT_BRACKET[1]:g}] '
                              f'reproduces the force (the model force at {mu1:.4g} is '
                              f'{st1["force_n"]:.4g} N against {meas:.4g} N)', solves=used)
        x0, g0, st, x1 = x1, g1, st1, x2
    return _not_found(f'secant not converged in {IDENT_MAX_SOLVES} solves', solves=used)


def _bracketed_force(solver, meas, secant):
    """The fallback of the pass-records identification (SPEC26 fault 8 (a)): when the secant
    returns ``NOT_FOUND``, ``friction_from_force`` on the same solver; ``search`` records
    which search gave the value, ``secant_reason`` why the secant stopped."""
    def solve(mu):
        st = solver(mu)
        if st is None:
            raise ValueError(solver.errors[(mu, 1.0)])
        return st['force_n']
    r = friction_from_force(solve, meas)
    if r['status'] == 'FOUND':
        return {'status': 'FOUND', 'value': r['value'], 'solves': r['solves'],
                'search': 'bracketed', 'secant_reason': secant['reason']}
    return dict(secant, search='bracketed', bracketed_status=r['status'],
                bracketed_reach=r['reach'])


def _scan(solver, center):
    lo_f, hi_f, n = IDENT_SCAN
    mus = [center * lo_f * (hi_f / lo_f) ** (i / (n - 1)) for i in range(n)]
    mus[(n - 1) // 2] = center
    return [(m, solver(m)) for m in mus
            if IDENT_BRACKET[0] <= m <= IDENT_BRACKET[1]]


def _scan_root(solver, scan, name, meas, unc, center):
    """Step 2: the root of quantity ``name`` on the scan nearest ``center``, refined by
    Illinois regula falsi in ln mu. In order: the centre when it already meets the test; the
    sign change between neighbouring accepted scan points nearest the centre (a refused point,
    or a force or torque not above zero, is not accepted), refined; where such a bracket spans
    refused points and its refinement meets a refusal, both edges of the refused stretch are
    searched by ``IDENT_EDGE_HALVINGS`` halvings each; else an accepted scan point that meets
    the test, whatever its neighbours (nearest the centre); else not found with a plain reason
    (a refused stretch where the value passes the measured one is named)."""
    vals = []
    for m, st in scan:
        v = None if st is None else _quantity_of(st, name)
        vals.append(None if v is None or (name != 'slip' and v <= 0) else
                    _match_error(name, v, meas, unc))
    acc = [i for i, gv in enumerate(vals) if gv is not None]
    if not acc:
        return _not_found('the model returns no value of this quantity on the scan')
    for i in acc:
        if vals[i][1] and scan[i][0] == center:
            return {'status': 'FOUND', 'value': center, 'multiple_roots': False,
                    'roots_on_scan': 1}

    def g(m):
        st = solver(m)
        v = None if st is None else _quantity_of(st, name)
        return None if v is None or (name != 'slip' and v <= 0) else \
            _match_error(name, v, meas, unc)

    def refine(a, ga, b, gb):
        """(value, None) or (None, (refused, reason))."""
        la, lb, side = math.log(a), math.log(b), 0
        for _ in range(IDENT_REFINE_SOLVES):
            lc = (la * gb - lb * ga) / (gb - ga) if gb != ga else 0.5 * (la + lb)
            mc = math.exp(lc)
            r = g(mc)
            if r is None:
                return None, (True, f'the bite model rejected the pass at friction {mc:.4g}')
            gc, ok = r
            if ok:
                return mc, None
            if (gc > 0) == (gb > 0):
                lb, gb = lc, gc
                if side == 1:
                    ga /= 2
                side = 1
            else:
                la, ga = lc, gc
                if side == -1:
                    gb /= 2
                side = -1
        return None, (False, f'refinement not converged in {IDENT_REFINE_SOLVES} solves '
                             f'(between {math.exp(la):.5g} and {math.exp(lb):.5g})')

    def halve(i, j):
        """From accepted scan point i toward refused neighbour j: a point that meets the test,
        or an accepted point of the other sign refined against the last accepted one."""
        a, b, ga = scan[i][0], scan[j][0], vals[i][0]
        for _ in range(IDENT_EDGE_HALVINGS):
            m = math.sqrt(a * b)
            r = g(m)
            if r is None:
                b = m
                continue
            gm, ok = r
            if ok:
                return m
            if gm * ga < 0:
                return (refine(a, ga, m, gm) if a < m else refine(m, gm, a, ga))[0]
            a, ga = m, gm
        return None

    def across(i, k):
        """A sign change between accepted scan points i < k with refused points between."""
        for e, toward in ((i, i + 1), (k, k - 1)):
            v = halve(e, toward)
            if v is not None:
                return v
        return None

    def near(m):
        return abs(math.log(m / center))

    brackets = [(i, k) for i, k in zip(acc, acc[1:])
                if vals[i][0] == 0 or vals[i][0] * vals[k][0] < 0]
    hits = [i for i in acc if vals[i][1]]
    why = None
    if brackets:
        i, k = min(brackets, key=lambda t: near(math.sqrt(scan[t[0]][0] * scan[t[1]][0])))
        value, why = refine(scan[i][0], vals[i][0], scan[k][0], vals[k][0])
        if value is None and why[0] and k > i + 1:
            value = across(i, k)
            if value is None:
                why = (True, _refused_stretch(scan[i][0], scan[k][0], meas))
        if value is not None:
            return {'status': 'FOUND', 'value': value, 'multiple_roots': len(brackets) > 1,
                    'roots_on_scan': len(brackets)}
    if hits:
        i = min(hits, key=lambda t: near(scan[t][0]))
        n = len(hits) + sum(1 for a, b in brackets if not (vals[a][1] or vals[b][1]))
        return {'status': 'FOUND', 'value': scan[i][0], 'multiple_roots': n > 1,
                'roots_on_scan': n}
    if why is not None:
        return _not_found(why[1])
    measured = [_quantity_of(st, name) for _, st in scan if st is not None]
    measured = [v for v in measured if v is not None]
    return _not_found(f'no friction between {scan[0][0]:.4g} and {scan[-1][0]:.4g} reproduces '
                      f'the measured value {meas:.4g} (model range {min(measured):.4g} to '
                      f'{max(measured):.4g})')


def _refused_stretch(lo, hi, meas):
    return (f'the bite model refuses the pass between friction {lo:.4g} and {hi:.4g}, where '
            f'its value passes the measured value {meas:.4g}')


def _objective(st, meas, unc):
    rs = [r for r in (_residual(n, st, meas[n], unc[n]) for n in meas) if r is not None]
    return sum(r * r for r in rs) if len(rs) == len(meas) else None


def _joint(solver, scan, meas, unc):
    """Step 3: minimiser of the sum of squared normalised residuals over the scan, refined by a
    parabola in ln mu through the best three points."""
    pts = [(m, _objective(st, meas, unc)) for m, st in scan if st is not None]
    pts = [(m, j) for m, j in pts if j is not None]
    if not pts:
        return _not_found('no scan point returns every measured quantity')
    i = min(range(len(pts)), key=lambda k: pts[k][1])
    at_edge = i in (0, len(pts) - 1)
    mu, first, steps = pts[i][0], None, 0
    if not at_edge:
        # three points bracketing the minimum, in ln mu; the parabola's vertex replaces the
        # worst-placed point and the parabola is repeated (successive parabolic interpolation,
        # SPEC18 package 7 deviation: one parabola on the 9-point scan is 6 % off on exact data
        # of the half-space bite) until the vertex moves less than 1e-4 in ln mu
        tri = [(math.log(m), j) for m, j in pts[i - 1:i + 2]]
        for steps in range(1, IDENT_PARABOLA_STEPS + 1):
            (x0, j0), (x1, j1), (x2, j2) = tri
            den = (x0 - x1) * (x0 - x2) * (x1 - x2)
            a = (x2 * (j1 - j0) + x1 * (j0 - j2) + x0 * (j2 - j1)) / den
            b = (x2 * x2 * (j0 - j1) + x1 * x1 * (j2 - j0) + x0 * x0 * (j1 - j2)) / den
            if not a > 0:
                break
            xv = min(max(-b / (2 * a), x0), x2)
            if first is None:
                first = math.exp(xv)
            moved = abs(xv - math.log(mu))
            mu = math.exp(xv)
            if moved < IDENT_PARABOLA_TOL or xv in (x0, x1, x2):
                break
            stv = solver(mu)
            jv = None if stv is None else _objective(stv, meas, unc)
            if jv is None:
                break
            # keep the bracket (lowest point in the middle)
            pts3 = sorted(tri + [(xv, jv)])
            k = min(range(1, 3), key=lambda q: pts3[q][1])
            tri = pts3[k - 1:k + 2]
            mu = math.exp(tri[1][0]) if tri[1][1] <= jv else mu
    st = solver(mu)
    if st is None:
        return _not_found(f'the bite model rejected the pass at friction {mu:.4g}')
    res = {n: _residual(n, st, meas[n], unc[n]) for n in meas}
    return {'status': 'FOUND', 'value': mu, 'at_scan_edge': at_edge,
            'first_parabola_value': first, 'parabola_steps': steps,
            'normalised_residuals': res,
            'consistent': all(r is not None and abs(r) <= IDENT_CONSISTENT_LIMIT
                              for r in res.values())}


def _friction_and_flow_stress(solver, mu0, meas, unc, first_jacobian):
    """Step 4: (mu, Y scale) reproducing force and slip exactly; Newton in (ln mu, ln s)."""
    lo, hi = (math.log(x) for x in IDENT_BRACKET)
    slo, shi = (math.log(x) for x in IDENT_Y_SCALE)
    x, y = math.log(mu0), 0.0
    jac = first_jacobian
    for it in range(IDENT_NEWTON_ITERATIONS + 1):
        st = solver(math.exp(x), math.exp(y))
        if st is None:
            return _not_found(f'the bite model rejected the pass at friction {math.exp(x):.4g}, '
                              f'flow-stress scale {math.exp(y):.4g}')
        r1, ok1 = _match_error('force', st['force_n'], meas['force'], 0.0)
        r2, ok2 = _match_error('slip', st['forward_slip_fraction'], meas['slip'], unc['slip'])
        if ok1 and ok2:
            return {'status': 'FOUND', 'friction_coefficient': math.exp(x),
                    'flow_stress_scale': math.exp(y), 'iterations': it,
                    'note': IDENT_TWO_UNKNOWNS_NOTE}
        if it == IDENT_NEWTON_ITERATIONS:
            break
        h = math.log1p(IDENT_EXPONENT_STEP)
        if jac is None:
            sx = solver(math.exp(x + h), math.exp(y))
            if sx is None:
                return _not_found('a derivative solve was rejected')
            jac = [[math.log(sx['force_n'] / st['force_n']) / h, None],
                   [(sx['forward_slip_fraction'] - st['forward_slip_fraction']) / h, None]]
        sy = solver(math.exp(x), math.exp(y + h))
        if sy is None:
            return _not_found('a derivative solve was rejected')
        jac[0][1] = math.log(sy['force_n'] / st['force_n']) / h
        jac[1][1] = (sy['forward_slip_fraction'] - st['forward_slip_fraction']) / h
        det = jac[0][0] * jac[1][1] - jac[0][1] * jac[1][0]
        if det == 0:
            return _not_found('force and slip respond alike to friction and flow stress here')
        dx = -(r1 * jac[1][1] - r2 * jac[0][1]) / det
        dy = -(jac[0][0] * r2 - jac[1][0] * r1) / det
        nx, ny = x + dx, y + dy
        if not (lo <= nx <= hi and slo <= ny <= shi):
            if (x in (lo, hi) and not lo <= nx <= hi) or (y in (slo, shi) and not slo <= ny <= shi):
                return _not_found(f'the pair leaves friction [{IDENT_BRACKET[0]:g}, '
                                  f'{IDENT_BRACKET[1]:g}] or flow-stress scale '
                                  f'[{IDENT_Y_SCALE[0]:g}, {IDENT_Y_SCALE[1]:g}]')
            nx, ny = min(max(nx, lo), hi), min(max(ny, slo), shi)
        x, y, jac = nx, ny, None
    return _not_found(f'Newton not converged in {IDENT_NEWTON_ITERATIONS} iterations')


def friction_exponents(solver, mu):
    """``d ln(.)/d ln(mu)`` of force, forward slip and torque at ``mu`` (central difference with
    mu*(1 +- 0.01)) and ``d f/d ln(mu)``; values None where a solve is rejected."""
    lo, hi = solver(mu * (1 - IDENT_EXPONENT_STEP)), solver(mu * (1 + IDENT_EXPONENT_STEP))
    out = {'load_exponent_in_friction': None, 'slip_exponent_in_friction': None,
           'torque_exponent_in_friction': None, 'dslip_dln_friction': None}
    if lo is None or hi is None:
        return out
    d = math.log((1 + IDENT_EXPONENT_STEP) / (1 - IDENT_EXPONENT_STEP))
    out['load_exponent_in_friction'] = math.log(hi['force_n'] / lo['force_n']) / d
    f_lo, f_hi = lo['forward_slip_fraction'], hi['forward_slip_fraction']
    out['dslip_dln_friction'] = (f_hi - f_lo) / d
    if f_lo > 0 and f_hi > 0:
        out['slip_exponent_in_friction'] = math.log(f_hi / f_lo) / d
    t_lo, t_hi = lo.get('torque_per_work_roll_nm'), hi.get('torque_per_work_roll_nm')
    if t_lo and t_hi and t_lo > 0 and t_hi > 0:
        out['torque_exponent_in_friction'] = math.log(t_hi / t_lo) / d
    return out


def _uncertainty(value, u):
    if value is None or u is None:
        return None
    return {'ln_half_width': u, 'interval': [value * math.exp(-u), value * math.exp(u)],
            'basis': IDENT_UNCERTAINTY_BASIS}


def identify_record(solve, mu0, meas, unc):
    """Identification of one record (steps 1-5 of SPEC18 package 7).

    ``solve(mu, y_scale)`` -> state dict (``force_n``, ``forward_slip_fraction``,
    ``torque_per_work_roll_nm``) or ValueError; ``mu0`` the case friction; ``meas`` {'force',
    'slip', 'torque'} (None when not measured); ``unc`` the three uncertainties (force and
    torque fractions, slip absolute)."""
    solver = _Solver(solve)
    measured = {k: v for k, v in meas.items() if v is not None}
    row = {'friction_from_force': _secant_force(solver, mu0, meas['force'])}
    if row['friction_from_force']['status'] == 'NOT_FOUND':
        # SPEC26 fault 8 (a): the secant stops when its start or a step is refused although a
        # root exists; the bracketed search of route friction then decides (records where the
        # secant found a root are unchanged)
        row['friction_from_force'] = _bracketed_force(solver, meas['force'],
                                                      row['friction_from_force'])
    mu_f = row['friction_from_force']['value']
    center = mu_f if mu_f is not None else mu0
    ex = friction_exponents(solver, center)
    row['exponents_at'] = center
    row.update(ex)
    st_f = solver(center)
    scan = _scan(solver, center)
    for name, key in (('slip', 'friction_from_slip'), ('torque', 'friction_from_torque')):
        if meas.get(name) is None:
            row[key] = {'status': 'NOT_MEASURED', 'value': None}
        elif st_f is not None and _quantity_of(st_f, name) is None:
            row[key] = {'status': 'NOT_RETURNED_BY_MODEL', 'value': None}
        else:
            row[key] = _scan_root(solver, scan, name, meas[name], unc[name], center)
    # uncertainty of each identified value from the entered uncertainty [D, first order]
    e_f, e_t = ex['dslip_dln_friction'], ex['torque_exponent_in_friction']
    e_load = ex['load_exponent_in_friction']
    us = {'friction_from_force': unc['force'] / abs(e_load) if e_load else None,
          'friction_from_slip': unc['slip'] / abs(e_f) if e_f else None,
          'friction_from_torque': unc['torque'] / abs(e_t) if e_t else None}
    for key, u in us.items():
        if row[key].get('value') is not None:
            row[key]['uncertainty'] = _uncertainty(row[key]['value'], u)
    weak = (ex['slip_exponent_in_friction'] is not None
            and abs(ex['slip_exponent_in_friction']) < IDENT_WEAK_SLIP_EXPONENT)
    row['slip_weakly_determined'] = weak
    if weak and meas.get('slip') is not None:
        row['friction_from_slip']['weakly_determined'] = True
        row['friction_from_slip']['note'] = IDENT_WEAK_SLIP_SENTENCE
    row['normalised_residuals_at_friction_from_force'] = (
        {n: _residual(n, st_f, measured[n], unc[n]) for n in measured}
        if mu_f is not None and st_f is not None else None)
    row['friction_joint'] = _joint(solver, scan, measured, {n: unc[n] for n in measured})
    if meas.get('slip') is not None:
        jac = None
        if ex['load_exponent_in_friction'] is not None and mu_f is not None:
            jac = [[ex['load_exponent_in_friction'], None], [ex['dslip_dln_friction'], None]]
        row['friction_and_flow_stress'] = _friction_and_flow_stress(
            solver, center, meas, unc, jac)
    else:
        row['friction_and_flow_stress'] = {'status': 'NOT_MEASURED',
                                           'reason': 'needs force and forward slip'}
    row['agreement'] = _agreement(row, us)
    row['solves'] = solver.solves
    row['state_at_friction_from_force'] = st_f if mu_f is not None else None
    return row


def _agreement(row, us):
    """Pairwise agreement of the single-quantity values (difference in ln mu against twice the
    combined first-order uncertainty) and the outcome name."""
    keys = [k for k in ('friction_from_force', 'friction_from_slip', 'friction_from_torque')
            if row[k].get('value') is not None]
    pairs = []
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            d = math.log(row[b]['value'] / row[a]['value'])
            ua, ub = us[a], us[b]
            comb = math.sqrt(ua * ua + ub * ub) if ua is not None and ub is not None else None
            pairs.append({'pair': [a, b], 'difference_in_ln_friction': d,
                          'combined_uncertainty': comb,
                          'within_two_uncertainties': (None if comb is None else
                                                       abs(d) <= IDENT_CONSISTENT_LIMIT * comb)})
    joint = row['friction_joint']
    if row['friction_from_force']['status'] != 'FOUND':
        outcome = 'FORCE_NOT_MATCHED'
    elif len(keys) == 1 and all(row[k]['status'] in ('NOT_MEASURED', 'NOT_RETURNED_BY_MODEL')
                                for k in ('friction_from_slip', 'friction_from_torque')):
        outcome = 'SINGLE_MEASUREMENT'
    elif joint.get('consistent') and all(p['within_two_uncertainties'] is not False
                                         for p in pairs) and len(keys) > 1:
        outcome = 'MEASUREMENTS_AGREE'
    else:
        outcome = 'MEASUREMENTS_CONTRADICT'
    return {'outcome': outcome, 'pairs': pairs,
            'basis': 'joint fit consistent (every |normalised residual| <= 2) and every pair '
                     'within twice its combined uncertainty'}


def _median(xs):
    s = sorted(xs)
    n = len(s)
    return None if not n else (s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2]))


def _ls_slope(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    return None if sxx == 0 else sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx


def record_source(case, rec):
    """The pass dict of a record: the case pass with the record's entered values."""
    src = dict(case['pass'])
    for k in ('exit_speed_m_s', 'entry_thickness_m', 'exit_thickness_m', 'entry_tension_pa',
              'exit_tension_pa', 'mean_flow_stress_pa'):
        if rec.get(k) is not None:
            src[k] = rec[k]
    return src


def implied_contact_friction(trib, case, src, state, mu, foil):
    """Contact friction mu_c = (mu - (1 - A)*mu_v)/A at the film ratio of the bite at mu
    [D, SPEC18: package 6's load sharing solved for the contact friction]."""
    _, _, clo = tribology_objects(trib)
    radius = case['pass']['work_roll_radius_m']
    ratio = 1.0 if foil else state['contact_radius_ratio']
    p_mean = state['force_n'] / (case['pass']['width_m'] * state['contact_length_m'])
    res = friction_at(trib, dict(src, friction_coefficient=mu), radius, ratio,
                      state['forward_slip_fraction'], src['exit_speed_m_s'], p_mean)
    lam = res['film_ratio']
    curve = clo.contact_curve()
    a, _, held = bt.contact_ratio_at(lam, curve)
    mu_v = clo.mu_v if trib.get('friction_closure') is not None else IDENT_DEFAULT_VALLEY_FRICTION
    out = {'film_ratio': lam, 'contact_area_ratio': a, 'valley_friction': mu_v,
           'curve_is_published_default': clo.contact_ratio_curve is None,
           'outside_curve_end_value_held': held,
           'basis': '[D, SPEC18: package 6\'s load sharing solved for the contact friction] '
                    'mu_c = (mu - (1 - A)*mu_v)/A, constant valley friction'}
    if a < IDENT_MIN_CONTACT_RATIO:
        out.update(contact_friction=None,
                   reason=f'contact ratio {a:.3g} below {IDENT_MIN_CONTACT_RATIO:g}: the '
                          'contact areas carry too little of the load to identify their friction')
    else:
        out['contact_friction'] = (mu - (1 - a) * mu_v) / a
    return out


def friction_identification(case, records, cache, op_bite, perturbed_model):
    """``process.friction_identification`` (SPEC18 package 7): friction identified from entered
    pass records with the bite model ``perturbed_model`` (that of the operating bite
    ``op_bite``); REPORTED only, never applied (``calibrated`` false)."""
    foil = perturbed_model in ('mattress', 'half_space')
    if not records:
        return not_supplied('measurement.pass_records is null or absent')
    trib = case['tribology']
    mu_case = case['pass']['friction_coefficient']
    rows, flags, extra_lims = [], [IDENT_FLAG], []
    for i, rec in enumerate(records):
        src = record_source(case, rec)
        base = bite_pass(case, src)

        def solve(mu, y_scale, base=base):
            return cache.state(replace(base, friction_coefficient=mu,
                                       mean_flow_stress_pa=base.mean_flow_stress_pa * y_scale),
                               model=perturbed_model)
        unc = {'force': rec['force_uncertainty_fraction'],
               'slip': rec['slip_uncertainty_absolute'],
               'torque': rec['torque_uncertainty_fraction']}
        meas = {'force': rec['separating_force_n'], 'slip': rec['forward_slip_fraction'],
                'torque': rec['torque_per_work_roll_nm']}
        row = identify_record(solve, mu_case, meas, unc)
        st = row.pop('state_at_friction_from_force')
        row = dict({'label': rec['label'], 'exit_speed_m_s': src['exit_speed_m_s'],
                    'measured': meas, 'uncertainties': unc}, **row)
        row['model_at_friction_from_force'] = (None if st is None else {
            'force_n': st['force_n'], 'forward_slip_fraction': st['forward_slip_fraction'],
            'torque_per_work_roll_nm': st.get('torque_per_work_roll_nm'),
            'contact_length_m': st['contact_length_m'], 'flags': st['flags']})
        if st is not None and 'NO_SLIP_ZONE_CREEP_ABOVE_ONE_PERCENT' in st['flags']:
            row['creep_limitation'] = True
            if 'creep' not in extra_lims:
                extra_lims.append('creep')
        if row['slip_weakly_determined'] and meas['slip'] is not None and \
                IDENT_WEAK_SLIP_FLAG not in flags:
            flags.append(IDENT_WEAK_SLIP_FLAG)
        res_f = row['normalised_residuals_at_friction_from_force']
        if res_f and res_f.get('slip') is not None and abs(res_f['slip']) > \
                IDENT_CONSISTENT_LIMIT or (meas['slip'] is not None and
                                           row['friction_from_slip']['status'] == 'NOT_FOUND'):
            row['slip_not_reproduced'] = True
            if IDENT_SLIP_NOT_REPRODUCED_FLAG not in flags:
                flags.append(IDENT_SLIP_NOT_REPRODUCED_FLAG)
        if trib is not None and st is not None:
            try:
                row['contact_friction_implied'] = implied_contact_friction(
                    trib, case, src, st, row['friction_from_force']['value'], foil)
            except ValueError as exc:
                row['contact_friction_implied'] = failed('contact friction implied', exc)
        else:
            row['contact_friction_implied'] = not_supplied(
                'needs tribology and the friction from force' if trib is None
                else 'the friction from force was not found')
        rows.append(row)
    mu_fs = [r['friction_from_force']['value'] for r in rows
             if r['friction_from_force']['value'] is not None]
    summary = {'friction_from_force': mu_fs, 'median': _median(mu_fs),
               'spread': (max(mu_fs) - min(mu_fs)) if mu_fs else None,
               'case_friction_coefficient': mu_case, 'slope_per_ln_exit_speed': None}
    pts = [(math.log(r['exit_speed_m_s']), r['friction_from_force']['value']) for r in rows
           if r['friction_from_force']['value'] is not None]
    if len({x for x, _ in pts}) >= 2:
        summary['slope_per_ln_exit_speed'] = _ls_slope([x for x, _ in pts], [y for _, y in pts])
    med = summary['median']
    if med is not None and abs(med / mu_case - 1) > IDENT_DIFFERS_FRACTION:
        flags.append(IDENT_DIFFERS_FLAG)
    summary['sentence'] = _ident_sentence(summary, rows)
    if trib is None:
        suggested = not_supplied('needs tribology')
    else:
        cs = [(r['contact_friction_implied']['film_ratio'],
               r['contact_friction_implied']['contact_friction']) for r in rows
              if r['contact_friction_implied'].get('contact_friction') is not None]
        suggested = {'contact_friction': _median([c for _, c in cs]),
                     'values': [c for _, c in cs],
                     'spread': (max(c for _, c in cs) - min(c for _, c in cs)) if cs else None,
                     'slope_per_ln_film_ratio': None,
                     'note': 'the published observation is that one contact friction does not '
                             'fit a speed range (E7 FT); enter a value as '
                             'tribology.friction_closure.contact_friction only by choice'}
        lams = [lam for lam, _ in cs]
        if len(cs) >= 2 and max(lams) > (1 + IDENT_FILM_RATIO_SPREAD) * min(lams):
            suggested['slope_per_ln_film_ratio'] = _ls_slope([math.log(x) for x in lams],
                                                             [c for _, c in cs])
    joints = [r['friction_joint']['value'] for r in rows
              if r['friction_joint'].get('value') is not None]
    lims = list(IDENT_LIMITATIONS)
    if extra_lims:
        from .halfspace_bite import CREEP_LIMITATION
        lims.append(CREEP_LIMITATION)
    if IDENT_SLIP_NOT_REPRODUCED_FLAG in flags:
        from .foil_bite import LARGE_SLIP_EXPLANATION
        lims.append(LARGE_SLIP_EXPLANATION)
    return {'status': IDENT_STATUS,
            'bite_model': {'mattress': 'experimental_mattress',
                           'half_space': 'reduced_half_space'}.get(perturbed_model, 'hitchcock'),
            'uncertainty_defaults': dict(PASS_RECORD_UNCERTAINTY_DEFAULTS,
                                         basis='[D] analyst choices'),
            'rows': rows, 'summary': summary, 'suggested_contact_friction': suggested,
            'declaration': {'coefficient': _median(joints),
                            'fit_uses_force_torque_slip': all(
                                r['measured']['slip'] is not None
                                and r['measured']['torque'] is not None for r in rows),
                            'calibrated': False, 'source': 'identified from entered pass records'},
            'how_to_use': IDENT_HOW_TO_USE, 'flags': flags, 'limitations': lims}


def _ident_sentence(summary, rows):
    mu = summary['friction_from_force']
    if not mu:
        return ('No friction reproduces the entered force of any record; see the reasons per '
                'record.')
    text = (f'Friction from force: {", ".join(f"{m:.4g}" for m in mu)} (median '
            f'{summary["median"]:.4g}, case value {summary["case_friction_coefficient"]:.4g})')
    if len(mu) > 1:
        text += f', spread {summary["spread"]:.3g}'
    if summary['slope_per_ln_exit_speed'] is not None:
        text += (f'; slope with exit speed {summary["slope_per_ln_exit_speed"]:.3g} per unit '
                 'ln(u)')
    return text + '. Reported only: nothing is applied.'


# ============================================================ friction from a logged roll force
# SPEC26 package 1: a route pass (schedule[i]) or the pass under study may carry the roll force
# the mill logged (measured_roll_force_n); with no friction entered, the friction is backed out
# of that force by a bracketed root search on the pass's own roll-gap model and then used
# exactly where an entered friction would be. An entered friction is never replaced (L24).
FORCE_SCAN_POINTS = 13          # geometric scan over IDENT_BRACKET [D, SPEC26: analyst choice]
FORCE_TOL_LN = 1e-6             # |ln(F_model/F_logged)| at the root [D, SPEC26: analyst choice]
FORCE_EDGE_HALVINGS = 6         # halvings of the accepted run's edge [D, SPEC26: analyst choice]
FORCE_MAX_ILLINOIS = 30         # Illinois steps in ln(mu) [D, SPEC26: analyst choice]
FORCE_FLOW_STRESS_STEP = 0.05   # the two flow-stress ends, +-5 % [D, SPEC26: analyst choice]
PAIR_FORCE_STEP = 0.01          # force step of the pair's spread [D, SPEC26: analyst choice]
PAIR_SLIP_STEP = 0.10           # relative slip step of the spread [D, SPEC26: analyst choice]
# Identity measured on the demo route (SPEC26 section 0 item 4 (a), s42/p26/a07): at frictions
# 0.0237 and 0.0371 (not scan points) the largest relative error of the backed-out friction is
# 1.16e-6 at FORCE_TOL_LN and 2.1e-8 at a tenth of it; ten times the first (L13).
FORCE_IDENTITY_REL_TOL = 1.2e-5
FORCE_STATUSES = ('FOUND', 'ABOVE_MODEL_REACH', 'BELOW_MODEL_REACH', 'MODEL_REJECTS_THE_PASS',
                  'NOT_CONVERGED', 'MODEL_SWITCH_AT_THIS_FRICTION')
ROUTE_FRICTION_STATUS = 'FRICTION_FROM_LOGGED_FORCE_SCREENING_MODEL'
ROUTE_FRICTION_FLAG = 'FRICTION_FROM_LOGGED_ROLL_FORCE'
ROUTE_FLOW_STRESS_ESTIMATED_FLAG = 'FLOW_STRESS_ESTIMATED_FOR_A_ROUTE_PASS'
FRICTION_SOURCES = ('entered', 'backed_out_of_logged_force', 'computed_closure')
FLOW_STRESS_SOURCES = ('entered', 'estimated', 'hardening_law')
LOGGED_FORCE_KEYS = ('measured_roll_force_n', 'measured_forward_slip_fraction',
                     'measured_torque_per_work_roll_n_m', 'measured_provenance')
ESTIMATE_MARKER = 'mean_flow_stress_estimated'
# the state model of cache.state -> the engine's plain model name (band_width.bite_model_name)
STATE_MODEL_NAME = {'hitchcock': 'hitchcock', 'mattress': 'experimental_mattress',
                    'half_space': 'reduced_half_space'}
MODEL_WORDS = {'hitchcock': 'the sheet roll-gap model (Hitchcock flattening; a screening model)',
               'experimental_mattress': 'the experimental foil roll-gap model (a screening '
                                        'model)',
               'reduced_half_space': 'the reduced half-space foil roll-gap model (a screening '
                                     'model)'}
ROLL_CONTACT_SENTENCE = ('If the work rolls touch outside the strip in this pass, the friction '
                         'is lower than this.')
ESTIMATE_WORDS = 'with an estimated flow stress'
# SPEC26 package 2 (section 0 item 5): where the pass's own roll-stack state carries a force
# other than the strip's on the screws (roll contact outside the strip, or a bender share), the
# friction backed out of the whole logged force is the upper end of what the force allows and
# the friction backed out of the force less that other force is the lower end; stated, not
# refined (O4). Statuses of ``roll_contact``:
ROLL_CONTACT_STATUSES = ('ROLLS_TOUCH_FORCE_INCLUDES_ROLL_CONTACT', 'ROLL_CONTACT_NOT_IN_FORCE',
                         'ROLL_CONTACT_NOT_ESTABLISHED', 'NOT_COMPUTED_FOR_THIS_PASS')
ROLL_CONTACT_CONDITION = 'Computed at the upper end of the friction your force allows'
ROLL_CONTACT_BASIS = (
    'A logged force is the screw load (L25): strip force plus the roll contact outside the '
    'strip plus the bender share the roll stack books on the screws. The pass\'s own state is '
    'computed at the friction backed out of the whole force, the upper end: the roll-gap force '
    'at that friction equals the whole force, which is at least the strip\'s share. The lower '
    'end is the friction backed out of the force less the largest other-than-strip force '
    '(screw load less strip force) of the converged levels of that same state, on the same '
    'roll-gap model; it is a lower end only because the other force grows with friction at a '
    'held gauge, which was measured on the demo route\'s two foil passes only (F1: 0.47 MN per '
    'unit ln(friction) against 1.92 MN for the strip; F2: 1.95 against 4.72 MN) [computed, '
    's42/p26/a04_kiss.py]. A level that did not converge is not read (L15). The interval is '
    'stated, not refined (about three more roll-stack states per pass would refine it) '
    '[derived in SPEC26].')
ROUTE_FRICTION_LIMITATIONS = [
    'One logged force gives one unknown: the friction is backed out with the flow stress held '
    'as given; force alone cannot give flow stress and friction together.',
    'The backed-out friction absorbs every error of the roll-gap model, of the flow stress and '
    'of the logged force; it is a property of the model it came from, not a measured friction.',
    'A logged force is the screw load (load cells): where the work rolls touch outside the '
    'strip or a bender share reaches the screws, part of it does not go through the strip and '
    'the friction backed out of the whole force is too high.',
    'The same force through another roll-gap model gives another friction (on the demo route '
    'the foil model gives a lower friction than the sheet model on the sheet passes).']


# the search of ``friction_from_force`` as a result states it (a plain sentence, as the model
# rule below)
ROUTE_SEARCH_RULE = (
    f'The model force is computed at {FORCE_SCAN_POINTS} frictions spaced evenly in '
    f'ln(friction) from {IDENT_BRACKET[0]:g} to {IDENT_BRACKET[1]:g}. A scan friction whose '
    f'force already matches the logged force (|ln(F/F_logged)| at most {FORCE_TOL_LN:g}) is '
    'the answer, the closest one where several do. Otherwise the first pair of neighbouring '
    'accepted frictions whose forces lie on either side of the logged force is narrowed down '
    'by regula falsi in ln(friction) to that tolerance. Where the force passes the logged '
    'force only across frictions the model refuses, each edge of that refused stretch is '
    f'halved {FORCE_EDGE_HALVINGS} times to look for an accepted friction on the other side, '
    'and without one the search stops there. Where the force stays on one side, the edge of '
    f'the accepted range on the side the force points to is halved {FORCE_EDGE_HALVINGS} times '
    'in the same way, and without a root the furthest force the model reaches is reported.')
# the model rule of ``route_back_out`` as a result states it (its own sentence: a result never
# carries a docstring, whose text depends on the Python version)
ROUTE_MODEL_RULE = (
    'The friction is backed out on the pass\'s own roll-gap model. With the sheet, the foil or '
    'the half-space model chosen in the model options, that model only; with the automatic '
    'choice, the sheet model first, and when it finds the friction that is the pass\'s model; '
    'otherwise the foil model (the half-space model for the automatic half-space choice), and '
    'where the sheet model also accepts the friction found there, or the engine\'s own bite at '
    'that friction takes another model, the status says the model switches at this friction '
    '(the engine would derive another bite there, whose force differs). The two flow-stress '
    'ends use the pass\'s model only.')


def _plain_model_reason(message):
    """The roll-gap model's own refusal message in plain words (the raw message is kept beside
    it in the result)."""
    m = (message or '').lower()
    if 'radius ratio' in m or 'flattening' in m:
        return ('the roll flattening is beyond what the circular-arc model covers (its limit on '
                'the flattened roll radius, model_options.max_radius_ratio)')
    if 'shear' in m:
        return ('the friction would reach the shear strength of the strip, so the strip would '
                'stick to the roll, which this model does not cover')
    if 'neutral point' in m or 'no-slip' in m or 'no slip' in m:
        return ('the model finds no point in the roll gap where strip and roll move together, '
                'which this model does not cover')
    if 'exit thickness' in m or 'floor' in m or 'um' in m:
        return 'the model does not cover an exit gauge this thin'
    return 'the roll-gap model refuses the pass there'


def friction_from_force(solve, force_n):
    """Friction whose model force equals ``force_n`` (SPEC26 1.2, section 0 item 2).

    ``solve(mu)`` returns the model force [N] or raises ``ValueError`` (the model refuses).
    The search: ``FORCE_SCAN_POINTS`` frictions geometric over ``IDENT_BRACKET``; an accepted
    scan point whose |ln(F/F_logged)| is within ``FORCE_TOL_LN`` (the Illinois step's own
    acceptance) is returned as it is, the smallest residual of several, with ``bracket`` that
    point twice; else Illinois in ln(mu) on the first sign change of ln(F/F_logged) between
    adjacent accepted points, to ``FORCE_TOL_LN``; with no sign change, ``FORCE_EDGE_HALVINGS``
    halvings of the accepted run's edge on the side the force points to (force rises with
    friction), then the reach is reported; where the sign changes only across refused scan
    points, both edges of that refused stretch are halved and, with no accepted root there,
    ``NOT_CONVERGED`` with those two scan points as ``bracket``. L3: the bracket is two
    evaluated points of opposite sign (or the one evaluated point that meets the acceptance);
    the residual at the returned friction is evaluated and decides. Returns ``{status, value,
    solves, reach, residual_ln, bracket}``; ``status`` one of ``FOUND``, ``ABOVE_MODEL_REACH``,
    ``BELOW_MODEL_REACH`` (``reach`` then carries ``force_at_edge_n``, ``edge_friction``,
    ``edge_reason`` in plain words and the model's own ``edge_model_message``),
    ``MODEL_REJECTS_THE_PASS``, ``NOT_CONVERGED``."""
    if not _is_num(force_n) or force_n <= 0:
        raise ValueError('the logged roll force must be a number above zero')
    seen = {}

    def ev(x):
        mu = math.exp(x)
        if mu not in seen:
            try:
                f = solve(mu)
                if not _is_num(f) or f <= 0:
                    raise ValueError(f'no force above zero at friction {mu:.4g}')
                seen[mu] = (math.log(f / force_n), f, None)
            except ValueError as exc:
                seen[mu] = (None, None, str(exc))
        return seen[mu]

    def g(x):
        return ev(x)[0]

    lo, hi = (math.log(v) for v in IDENT_BRACKET)
    xs = [lo + (hi - lo) * i / (FORCE_SCAN_POINTS - 1) for i in range(FORCE_SCAN_POINTS)]
    pts = [(x, g(x)) for x in xs]
    ok = [(x, v) for x, v in pts if v is not None]
    reach = {'accepted_friction_on_scan': None, 'force_on_scan_n': None}
    if not ok:
        first = next(iter(seen.values()))[2]
        reach.update(edge_reason=_plain_model_reason(first), edge_model_message=first)
        return {'status': 'MODEL_REJECTS_THE_PASS', 'value': None, 'solves': len(seen),
                'reach': reach, 'residual_ln': None, 'bracket': None}
    reach['accepted_friction_on_scan'] = [math.exp(ok[0][0]), math.exp(ok[-1][0])]
    reach['force_on_scan_n'] = [force_n * math.exp(min(v for _, v in ok)),
                                force_n * math.exp(max(v for _, v in ok))]

    def found(x, fx, a, b):
        return {'status': 'FOUND', 'value': math.exp(x), 'solves': len(seen), 'reach': reach,
                'residual_ln': fx, 'bracket': [math.exp(min(a, b)), math.exp(max(a, b))]}

    def hit(v):                     # the acceptance of the Illinois step, exact zero included
        return abs(v) <= FORCE_TOL_LN

    def illinois(a, fa, b, fb):
        if hit(fa):
            return found(a, fa, a, b)
        if hit(fb):
            return found(b, fb, a, b)
        a0, b0, side = a, b, 0
        for _ in range(FORCE_MAX_ILLINOIS):
            c = (a * fb - b * fa) / (fb - fa)
            fc = g(c)
            if fc is None:
                return {'status': 'NOT_CONVERGED', 'value': None, 'solves': len(seen),
                        'reach': reach, 'residual_ln': None,
                        'bracket': [math.exp(min(a0, b0)), math.exp(max(a0, b0))],
                        'reason': f'the model refused the pass at friction {math.exp(c):.4g} '
                                  'inside the bracket'}
            if abs(fc) <= FORCE_TOL_LN:
                return found(c, fc, a0, b0)
            if (fc > 0) == (fb > 0):
                b, fb = c, fc
                if side == 1:
                    fa /= 2
                side = 1
            else:
                a, fa = c, fc
                if side == -1:
                    fb /= 2
                side = -1
        return {'status': 'NOT_CONVERGED', 'value': None, 'solves': len(seen), 'reach': reach,
                'residual_ln': None, 'bracket': [math.exp(min(a, b)), math.exp(max(a, b))],
                'reason': f'not settled in {FORCE_MAX_ILLINOIS} steps'}

    # an accepted scan point that already meets the acceptance is the answer, whatever its
    # neighbours are (a root on the last accepted point before a refusal has no accepted pair
    # to bracket it); of several, the smallest residual; ``bracket`` is that point itself
    hits = [(abs(v), x, v) for x, v in ok if hit(v)]
    if hits:
        _, x, v = min(hits)
        return found(x, v, x, x)
    for (a, fa), (b, fb) in zip(pts, pts[1:]):
        if fa is not None and fb is not None and fa * fb < 0:
            return illinois(a, fa, b, fb)

    def halve(i, j):
        """Halvings from accepted scan point ``i`` toward refused neighbour ``j`` for an
        accepted friction of the other sign; returns (result or None, last accepted x,
        x refused beyond it)."""
        a, b = pts[i][0], pts[j][0]
        fa = pts[i][1]
        for _ in range(FORCE_EDGE_HALVINGS):
            m = 0.5 * (a + b)
            gm = g(m)
            if gm is None:
                b = m
                continue
            if hit(gm):
                return found(m, gm, m, m), a, b
            if gm * fa < 0:         # the lower friction first, as the scan pairs
                return (illinois(a, fa, m, gm) if a < m else illinois(m, gm, a, fa)), a, b
            a, fa = m, gm
        return None, a, b

    idx = [i for i, (_, v) in enumerate(pts) if v is not None]
    if not (all(v < 0 for _, v in ok) or all(v > 0 for _, v in ok)):
        # signs differ only across refused scan points: the force passes the logged force
        # where the model refuses; search both edges of that refused stretch
        i = next(i for i, k in zip(idx, idx[1:]) if pts[i][1] * pts[k][1] < 0)
        k = idx[idx.index(i) + 1]
        for e, toward in ((i, i + 1), (k, k - 1)):
            out, _, _ = halve(e, toward)
            if out is not None:
                return out
        return {'status': 'NOT_CONVERGED', 'value': None, 'solves': len(seen), 'reach': reach,
                'residual_ln': None,
                'bracket': [math.exp(pts[i][0]), math.exp(pts[k][0])],
                'reason': f'the model refuses the pass between friction '
                          f'{math.exp(pts[i][0]):.4g} and {math.exp(pts[k][0]):.4g}, where '
                          'its force passes the logged force'}
    want_up = all(v < 0 for _, v in ok)
    i_edge = max(idx) if want_up else min(idx)
    j = i_edge + (1 if want_up else -1)
    edge_x, beyond = pts[i_edge][0], None
    if 0 <= j < len(pts):
        out, edge_x, b = halve(i_edge, j)
        if out is not None:
            return out
        beyond = ev(b)[2]
    reach.update(force_at_edge_n=ev(edge_x)[1], edge_friction=math.exp(edge_x),
                 edge_is_bracket_end=not 0 <= j < len(pts),
                 edge_model_message=beyond,
                 edge_reason=(_plain_model_reason(beyond) if beyond is not None else
                              f'the search range of friction ends at '
                              f'{IDENT_BRACKET[1 if want_up else 0]:g}'))
    return {'status': 'ABOVE_MODEL_REACH' if want_up else 'BELOW_MODEL_REACH', 'value': None,
            'solves': len(seen), 'reach': reach, 'residual_ln': None, 'bracket': None}


def _force_solver(cache, case, src, state_model, y_scale=1.0):
    base = bite_pass(case, dict(src, friction_coefficient=IDENT_BRACKET[0]))
    y = base.mean_flow_stress_pa * y_scale

    def solve(mu):
        return cache.state(replace(base, friction_coefficient=mu, mean_flow_stress_pa=y),
                           model=state_model)['force_n']
    return solve, base


def route_back_out(cache, case, src, force_n, y_scale=1.0, state_model=None):
    """The back-out of 1.2 on the pass's own model. ``state_model`` given (the flow-stress
    ends): that model only. Else by ``model_options.bite_model``: 'hitchcock', 'mattress',
    'half_space': that model; 'auto' ('auto_half_space'): Hitchcock first and, when it gives
    ``FOUND``, that is the pass's model; else the mattress (half-space) model, and Hitchcock is
    solved once at its root: if Hitchcock accepts it the status is
    ``MODEL_SWITCH_AT_THIS_FRICTION`` (the engine would derive the Hitchcock bite there, whose
    force differs). For the 'auto' options a ``FOUND`` root is also derived through the
    engine's own bite cache, and a derivation that takes another model reads
    ``MODEL_SWITCH_AT_THIS_FRICTION`` too (L15). ``model`` is the plain model name."""
    if state_model is not None:
        solve, _ = _force_solver(cache, case, src, state_model, y_scale)
        out = friction_from_force(solve, force_n)
        out.update(model=STATE_MODEL_NAME[state_model], state_model=state_model, tried=[])
        return out
    option = case['model_options']['bite_model']
    if option in STATE_MODEL_NAME:
        out = route_back_out(cache, case, src, force_n, y_scale, option)
        return out
    fallback = 'mattress' if option == 'auto' else 'half_space'
    first = route_back_out(cache, case, src, force_n, y_scale, 'hitchcock')
    if first['status'] == 'FOUND':
        out = first
    else:
        out = route_back_out(cache, case, src, force_n, y_scale, fallback)
        out['tried'] = [{'model': 'hitchcock', 'status': first['status'],
                         'reach': first['reach'], 'solves': first['solves']}]
        if out['status'] == 'FOUND':
            solve, _ = _force_solver(cache, case, src, 'hitchcock', y_scale)
            try:
                solve(out['value'])
                accepts = True
            except ValueError:
                accepts = False
            if accepts:
                out.update(status='MODEL_SWITCH_AT_THIS_FRICTION',
                           value_in_this_model=out['value'], value=None,
                           engine_model='hitchcock')
                return out
    if out['status'] == 'FOUND':
        from .band_width import bite_model_name     # local: band_width imports this module
        _, base = _force_solver(cache, case, src, out['state_model'], y_scale)
        try:
            name = bite_model_name(cache.get(replace(
                base, friction_coefficient=out['value'],
                mean_flow_stress_pa=base.mean_flow_stress_pa * y_scale)))
        except ValueError:
            name = None
        if name is not None and name != out['model']:
            out.update(status='MODEL_SWITCH_AT_THIS_FRICTION', value_in_this_model=out['value'],
                       value=None, engine_model=name)
    return out


def _logged_sources(case):
    """[(label, src, is_pass)] for the pass under study and every route row with a logged
    force, the pass under study first, then route order."""
    out = [('case pass', case['pass'], True)] + [(r['label'], r, False) for r in case['schedule']]
    return [x for x in out if x[1].get('measured_roll_force_n') is not None]


def _back_out_key(src):
    return (src['entry_thickness_m'], src['exit_thickness_m'], src['mean_flow_stress_pa'],
            src['entry_tension_pa'], src['exit_tension_pa'], src['measured_roll_force_n'])


def _end(cache, case, src, main, scale):
    y = src['mean_flow_stress_pa'] * scale
    r = route_back_out(cache, case, src, src['measured_roll_force_n'], scale,
                       state_model=main['state_model'])
    out = {'flow_stress_pa': y, 'status': r['status'], 'value': r['value'],
           'change_fraction': None if r['value'] is None else r['value'] / main['value'] - 1,
           'solves': r['solves']}
    if r['status'] != 'FOUND':
        out['reach'] = r['reach']
    return out


def _pair(cache, case, src, main):
    """Force and forward slip together (SPEC26 1.3 step 5, O3): reported only, never used."""
    s_meas, f_meas = src['measured_forward_slip_fraction'], src['measured_roll_force_n']
    base = bite_pass(case, dict(src, friction_coefficient=main['value']))
    unc = {'slip': PASS_RECORD_UNCERTAINTY_DEFAULTS['slip_uncertainty_absolute']}

    def run(ff, fs):
        solver = _Solver(lambda mu, ys: cache.state(replace(
            base, friction_coefficient=mu, mean_flow_stress_pa=base.mean_flow_stress_pa * ys),
            model=main['state_model']))
        return _friction_and_flow_stress(solver, main['value'],
                                         {'force': f_meas * ff, 'slip': s_meas * fs}, unc, None)
    at = run(1.0, 1.0)
    out = {'status': at['status'], 'reported_only': True,
           'friction_coefficient': at.get('friction_coefficient'),
           'flow_stress_scale': at.get('flow_stress_scale'),
           'flow_stress_pa': (None if at.get('flow_stress_scale') is None
                              else at['flow_stress_scale'] * src['mean_flow_stress_pa']),
           'note': IDENT_TWO_UNKNOWNS_NOTE, 'reason': at.get('reason')}
    if at['status'] != 'FOUND':
        return out
    moves_mu, moves_y, failed_steps = [], [], []
    for name, ff, fs in (('force -1 %', 1 - PAIR_FORCE_STEP, 1.0),
                         ('force +1 %', 1 + PAIR_FORCE_STEP, 1.0),
                         ('slip -10 %', 1.0, 1 - PAIR_SLIP_STEP),
                         ('slip +10 %', 1.0, 1 + PAIR_SLIP_STEP)):
        r = run(ff, fs)
        if r['status'] != 'FOUND':
            failed_steps.append({'step': name, 'reason': r.get('reason')})
            continue
        moves_mu.append((name, r['friction_coefficient'] / at['friction_coefficient'] - 1))
        moves_y.append((name, r['flow_stress_scale'] / at['flow_stress_scale'] - 1))
    out['spread'] = {
        'force_step_fraction': PAIR_FORCE_STEP, 'slip_step_fraction': PAIR_SLIP_STEP,
        'friction_largest_change_fraction': (max((abs(v) for _, v in moves_mu), default=None)),
        'flow_stress_largest_change_fraction': (max((abs(v) for _, v in moves_y),
                                                    default=None)),
        'by_step': [{'step': n, 'friction_change_fraction': a, 'flow_stress_change_fraction': b}
                    for (n, a), (_, b) in zip(moves_mu, moves_y)],
        'steps_without_a_pair': failed_steps}
    return out


def _torque(cache, case, src, main):
    """The friction from the logged torque (as the pass records): reported only."""
    base = bite_pass(case, dict(src, friction_coefficient=main['value']))
    solver = _Solver(lambda mu, ys: cache.state(replace(base, friction_coefficient=mu),
                                                model=main['state_model']))
    st = solver(main['value'])
    if st is None or _quantity_of(st, 'torque') is None:
        return {'status': 'NOT_RETURNED_BY_MODEL', 'value': None, 'reported_only': True}
    r = _scan_root(solver, _scan(solver, main['value']), 'torque',
                   src['measured_torque_per_work_roll_n_m'],
                   PASS_RECORD_UNCERTAINTY_DEFAULTS['torque_uncertainty_fraction'], main['value'])
    return dict(r, reported_only=True)


def route_friction(case, cache, flags):
    """The fill of SPEC26 1.3, called after the flow stress and before the friction section:
    for the pass under study and every route row with a logged force, the friction backed out
    of that force (one back-out per distinct key, so a row equal to the pass gets the identical
    friction and stays the case pass). With ``use_computed_friction`` the friction law gives
    the friction the pass is computed with (``computed_closure``, finished after the friction
    section; an entered friction is kept as ``entered_friction`` for comparison); where the law
    needs a starting friction (``closure_needs_start``) and none was entered, the backed-out
    friction is that start (``closure_start_friction``), and without one the run stops with a
    plain message. Otherwise an entered friction is kept (L24), or the backed-out value is
    written into the effective case, and a pass left without one stops the run with a plain
    message (O5). Returns the unfinished block (``route_friction_finish``
    completes it after the friction section), or None without a logged force."""
    logged = _logged_sources(case)
    if not logged:
        return None
    trib = case['tribology']
    closure = trib is not None and trib['use_computed_friction']
    h = case['hardening']
    law = h is not None and h['use_computed_flow_stress']
    memo, rows = {}, []
    for label, src, is_pass in logged:
        key = _back_out_key(src)
        if key not in memo:
            main = route_back_out(cache, case, src, src['measured_roll_force_n'])
            ends = None
            if main['status'] == 'FOUND':
                ends = {'step_fraction': FORCE_FLOW_STRESS_STEP,
                        'lower': _end(cache, case, src, main, 1 - FORCE_FLOW_STRESS_STEP),
                        'higher': _end(cache, case, src, main, 1 + FORCE_FLOW_STRESS_STEP)}
            memo[key] = (main, ends)
        main, ends = copy.deepcopy(memo[key])
        entered = src['friction_coefficient']
        row = {'label': label, 'is_case_pass': is_pass,
               'measured': {k: src.get(k) for k in LOGGED_FORCE_KEYS},
               'flow_stress_used_pa': src['mean_flow_stress_pa'],
               'flow_stress_source': ('hardening_law' if law else 'estimated'
                                      if src.get(ESTIMATE_MARKER) else 'entered'),
               'model': main['model'], 'back_out': main}
        if row['flow_stress_source'] == 'estimated':
            from .band_products import estimated_flow_stress
            est = estimated_flow_stress(case['material'].get('product'))
            row['flow_stress_estimate'] = dict(est, value_equals_estimate=abs(
                est['value_pa'] - src['mean_flow_stress_pa'])
                <= 1e-9 * est['value_pa'])
        if closure:
            # the friction law gives the friction the pass is computed with (finalised in
            # ``route_friction_finish``); an entered friction is kept for comparison only
            row.update(friction_source='computed_closure', friction_used=None)
            if entered is not None:
                row['entered_friction'] = entered
            elif closure_needs_start(trib):
                # the law's pressure-dependent valley needs a bite at a starting friction
                if main['status'] != 'FOUND':
                    raise ValueError(failed_closure_start_message(label, src, main, is_pass))
                src['friction_coefficient'] = main['value']
                row['closure_start_friction'] = main['value']
        elif entered is not None:
            row.update(friction_source='entered', friction_used=entered,
                       entered_friction=entered)
            if main['status'] == 'FOUND':
                row['difference_fraction'] = (None if entered == 0 else
                                              main['value'] / entered - 1)
                if entered == 0:
                    row['difference_fraction_status'] = 'ENTERED_FRICTION_IS_ZERO'
        elif main['status'] == 'FOUND':
            src['friction_coefficient'] = main['value']
            row.update(friction_source='backed_out_of_logged_force', friction_used=main['value'])
        else:
            raise ValueError(failed_back_out_message(label, src, main, is_pass))
        row['flow_stress_ends'] = ends if ends is not None else {
            'status': 'NOT_COMPUTED', 'reason': 'no friction was backed out at the flow '
                                                'stress used'}
        if src.get('measured_forward_slip_fraction') is not None:
            row['pair'] = (_pair(cache, case, src, main) if main['status'] == 'FOUND' else
                           {'status': 'NOT_COMPUTED', 'reported_only': True,
                            'reason': 'no friction was backed out of the force'})
        if src.get('measured_torque_per_work_roll_n_m') is not None:
            row['friction_from_torque'] = (
                _torque(cache, case, src, main) if main['status'] == 'FOUND' else
                {'status': 'NOT_COMPUTED', 'reported_only': True,
                 'reason': 'no friction was backed out of the force'})
        row['roll_contact'] = {'status': 'NOT_COMPUTED_FOR_THIS_PASS',
                               'sentence': ROLL_CONTACT_SENTENCE}
        rows.append((row, src, is_pass))
    if any(r['friction_source'] == 'backed_out_of_logged_force' for r, _, _ in rows):
        _add(flags, ROUTE_FRICTION_FLAG)
    return {'_rows': rows}


def closure_needs_start(trib):
    """Whether the friction law needs a starting friction: the load-sharing law with a
    pressure-dependent valley model takes its first bite pressure from a bite at the pass's
    friction (``friction_fixed_point``)."""
    return is_load_sharing(trib) and trib['friction_closure'].get('valley_model') not in (
        None, 'constant')


def _logged_name(label, is_pass=None):
    """The pass a message names: the pass under study (its own record, ``is_pass``; for a
    caller that does not say, the label 'case pass'), else the route pass by its label."""
    if is_pass or (is_pass is None and label == 'case pass'):
        return 'the pass under study'
    return f'route pass "{label}"'


def failed_closure_start_message(label, src, main, is_pass=None):
    """The plain message that stops the run when the friction law needs a starting friction
    and the pass has none (no entered friction, no friction backed out of its force)."""
    from .setup_check import q          # local: setup_check imports band_width -> this module
    name = _logged_name(label, is_pass)
    return (f'Friction for {name}: the friction law of this case needs a friction to start '
            'from, and this pass has none: no friction was entered and none was backed out of '
            f'the logged roll force of {q(src["measured_roll_force_n"], "N")} '
            f'({_status_words(main)}). Enter a friction for this pass, or log a roll force the '
            'model can reach.')


def failed_back_out_message(label, src, main, is_pass=None):
    """O5: the plain message that stops the run for a pass left without a friction."""
    from .setup_check import q          # local: setup_check imports band_width -> this module
    name = _logged_name(label, is_pass)
    return (f'Friction for {name}: none was backed out of the logged roll force of '
            f'{q(src["measured_roll_force_n"], "N")}: {_status_words(main)}. Enter a friction '
            'for this pass, or check the logged force and the flow stress '
            f'({q(src["mean_flow_stress_pa"], "Pa")}).')


def _status_words(bo):
    """One status of the back-out in plain words (L2: each status worded on its own)."""
    from .setup_check import q, _g
    model = MODEL_WORDS.get(bo.get('model'), 'the roll-gap model')
    reach = bo.get('reach') or {}
    st = bo['status']
    if st == 'FOUND':
        return f'friction {_g(bo["value"])} in {model}'
    if st == 'ABOVE_MODEL_REACH':
        return (f'the force is above what {model} gives at any friction it accepts (at most '
                f'{q(reach.get("force_at_edge_n"), "N")}, at friction '
                f'{_g(reach.get("edge_friction"))}; above that friction '
                f'{reach.get("edge_reason")})')
    if st == 'BELOW_MODEL_REACH':
        return (f'the force is below what {model} gives at any friction it accepts (at least '
                f'{q(reach.get("force_at_edge_n"), "N")}, at friction '
                f'{_g(reach.get("edge_friction"))}; below that friction '
                f'{reach.get("edge_reason")})')
    if st == 'MODEL_REJECTS_THE_PASS':
        return (f'{model} solves this pass at no friction between {_g(IDENT_BRACKET[0])} and '
                f'{_g(IDENT_BRACKET[1])} ({reach.get("edge_reason")})')
    if st == 'NOT_CONVERGED':
        lo, hi = bo.get('bracket') or (None, None)
        return (f'the search in {model} did not settle between friction {_g(lo)} and '
                f'{_g(hi)}' if lo is not None else f'the search in {model} did not settle')
    if st == 'MODEL_SWITCH_AT_THIS_FRICTION':
        other = MODEL_WORDS.get(bo.get('engine_model'), 'another roll-gap model')
        return (f'the friction that gives this force in {model} '
                f'({_g(bo.get("value_in_this_model"))}) is one where the tool would compute '
                f'the pass in {other}, which gives another force')
    raise ValueError(f'unknown back-out status {st!r}')


def _flow_stress_words(row):
    from .setup_check import q
    y = q(row['flow_stress_used_pa'], 'Pa')
    src = row['flow_stress_source']
    if src == 'estimated':
        return f'{ESTIMATE_WORDS} of {y} (the finished strip\'s strength; see below)'
    if src == 'hardening_law':
        return f'with the flow stress your hardening law gives for this pass, {y}'
    return f'with your flow stress of {y}'


def _ends_words(row):
    from .setup_check import _g
    ends = row.get('flow_stress_ends') or {}
    if 'lower' not in ends:
        return 'the change with the flow stress was not computed'
    parts = []
    for side, word in (('lower', 'lower'), ('higher', 'higher')):
        e = ends[side]
        if e['status'] == 'FOUND':
            parts.append(f'a {_g(100 * ends["step_fraction"])} % {word} flow stress gives '
                         f'{_g(e["value"])}')
        else:
            why = {'ABOVE_MODEL_REACH': 'the force is above its reach',
                   'BELOW_MODEL_REACH': 'the force is below its reach'}.get(
                       e['status'], 'the model refuses the pass')
            parts.append(f'at a {_g(100 * ends["step_fraction"])} % {word} flow stress no '
                         f'friction in the model gives this force ({why})')
    return ', '.join(parts)


def route_friction_words(row):
    """The one sentence per pass of L23: a backed-out friction names (a) that it was backed out
    of the logged roll force, (b) the roll-gap model by its plain name and that it is a
    screening model, (c) the flow stress it rests on and what a 5 % different flow stress
    gives; L25's sentence where the roll contact is not computed; A3 (b): "with an estimated
    flow stress" where the flow stress came from the estimate action."""
    from .setup_check import q, _g
    bo = row['back_out']
    force = q(row['measured']['measured_roll_force_n'], 'N')
    model = MODEL_WORDS.get(row['model'], 'the roll-gap model')
    fs = _flow_stress_words(row)
    src = row['friction_source']
    tail = []
    if row.get('roll_contact'):
        tail.append(roll_contact_words(row['roll_contact']))
    if row['flow_stress_source'] == 'estimated':
        tail.append(ESTIMATE_SENTENCE)
    if bo['status'] == 'FOUND':
        found = (f'backed out of your logged roll force of {force} in {model}, {fs}: '
                 f'{_ends_words(row)}')
    else:
        found = None
    if src == 'backed_out_of_logged_force':
        text = f'Friction {_g(row["friction_used"])}, {found}.'
    elif src == 'entered':
        if found is not None:
            diff = row.get('difference_fraction')
            rel = ('' if diff is None else
                   f' ({_g(abs(100 * diff))} % {"higher" if diff > 0 else "lower"})'
                   if diff != 0 else ' (the same)')
            text = (f'Friction {_g(row["friction_used"])} as you entered it; your logged roll '
                    f'force of {force} corresponds to {_g(bo["value"])}{rel} in {model}, {fs} '
                    f'(that value is backed out of the force and not used): {_ends_words(row)}.')
        else:
            text = (f'Friction {_g(row["friction_used"])} as you entered it; no friction was '
                    f'backed out of your logged roll force of {force} {fs}: '
                    f'{_status_words(bo)}.')
        if row.get('friction_law_gave_no_value'):
            text += (' The tool\'s friction law, which the case asks for, gave no value for '
                     'this pass, so the friction you entered is used.')
    else:
        used = row.get('friction_used')
        lead = (f'Friction {_g(used)} from the tool\'s friction law, as the case asks (the law '
                'is not fitted)' if used is not None else
                'Friction from the tool\'s friction law, as the case asks (the law is not '
                'fitted)')
        if row.get('entered_friction') is not None:
            lead += f'; the friction you entered, {_g(row["entered_friction"])}, is not used'
        if found is not None:
            text = (f'{lead}; your logged roll force of {force} would give {_g(bo["value"])} in '
                    f'{model}, {fs} ({_ends_words(row)}); that value is not used'
                    + (' except as the friction law\'s starting value'
                       if row.get('closure_start_friction') is not None else '') + '.')
        else:
            text = (f'{lead}; no friction was backed out of your logged roll force of {force} '
                    f'{fs}: {_status_words(bo)}.')
    return ' '.join([text] + tail)


def roll_contact_words(rc):
    """The roll contact of a backed-out friction in plain words, one sentence per status of
    ``ROLL_CONTACT_STATUSES`` (L2). Where the rolls touch it is the condition line of SPEC26
    2.2: the pass was computed at the upper end, the interval the force allows from the roll
    contact alone, kept apart from the flow-stress dependence (two different uncertainties,
    never added into one figure)."""
    from .setup_check import _g
    st = (rc or {}).get('status', 'NOT_COMPUTED_FOR_THIS_PASS')
    if st == 'ROLLS_TOUCH_FORCE_INCLUDES_ROLL_CONTACT':
        hi = _g(rc['upper_friction'])
        why = ('the work rolls touch outside the strip, so part of your force went through the '
               'roll contact' if rc.get('cause') == 'roll_contact' else
               'part of the bending force is carried on the screws, so not all of your force '
               'went through the strip')
        if rc.get('lower_friction') is not None:
            rng = (f'from the roll contact alone, the friction lies between '
                   f'{_g(rc["lower_friction"])} and {hi}')
        else:
            rng = (f'from the roll contact alone, the friction lies at or below {hi}; no lower '
                   f'end was found ({_status_words(rc["lower_back_out"])})')
        lo = rc.get('lower_friction')
        state = rc.get('lower_state') or {}
        parts = rc.get('one_end_parts') or []
        if rc.get('rows_at_both_ends'):
            rows = (f'The rows of this pass were computed at both ends of the range, at '
                    f'{_g(lo)} and at {hi}; a row whose status differs between the two says so '
                    'and is not called within or outside.')
            if parts:
                rows += (f' Computed at {hi} only and not repeated at {_g(lo)}: '
                         + _join_and(parts) + '.')
        elif state.get('status') == 'NOT_ESTABLISHED':
            rows = (f'The pass was computed at {hi}; {state.get("reason")}, so its rows read '
                    'not established over the friction range.')
        else:
            rows = f'The rows of this pass were computed at {hi}.'
        return (f'{ROLL_CONTACT_CONDITION}: {why}; {rng}. {rows} This range is at the flow '
                'stress used; the change with the flow stress is a separate uncertainty and is '
                'not added to it.')
    if st == 'ROLL_CONTACT_NOT_IN_FORCE':
        return ('In this pass\'s own state the work rolls do not touch outside the strip and no '
                'bending force is carried on the screws, so the whole logged force is taken as '
                'the strip\'s.')
    if st == 'ROLL_CONTACT_NOT_ESTABLISHED':
        return (f'Whether part of your force went through roll contact is not established for '
                f'this pass ({rc.get("reason") or "the roll stack gave no usable state"}). '
                + ROLL_CONTACT_SENTENCE)
    return ROLL_CONTACT_SENTENCE


def _join_and(parts):
    return parts[0] if len(parts) == 1 else ', '.join(parts[:-1]) + ' and ' + parts[-1]


def friction_cell_words(row):
    """The friction of one pass in a table cell: the value and where it came from, with the
    roll-contact condition in a few words where it applies (the full sentences are the row's
    ``words``)."""
    from .setup_check import _g
    used, src = row.get('friction_used'), row.get('friction_source')
    if used is None:
        return 'no friction'
    if src == 'backed_out_of_logged_force':
        rc = row.get('roll_contact') or {}
        text = f'{_g(used)}, backed out of your logged roll force'
        if rc.get('status') == 'ROLLS_TOUCH_FORCE_INCLUDES_ROLL_CONTACT':
            text += (f' (computed at the upper end: from the roll contact alone '
                     + (f'{_g(rc["lower_friction"])} to {_g(used)}'
                        if rc.get('lower_friction') is not None else f'at or below {_g(used)}')
                     + ')')
        return text
    if src == 'computed_closure':
        return f'{_g(used)}, from the tool\'s friction law (not fitted)'
    return f'{_g(used)}, as entered'


ESTIMATE_SENTENCE = (
    'The flow stress of this pass is the estimated figure (the finished strip\'s strength), not '
    'a value of your mill; earlier passes are softer than the finished strip, so for them the '
    'estimate is too high and the friction worked out of the force too low (on the demo route '
    'the first pass, 20 % softer, gave 0.0193 instead of 0.03). Your logged force holds the roll '
    'force against the mill\'s maximum; every other result of this pass that uses the roll gap '
    'rests on the estimate (on the demo route a 10 % different flow stress moved the roll-stack '
    'results by up to 4.5 % and the thickness budget by up to 48 %).')


def _closure_values(case, friction):
    """{id(src): the friction the law gave for that pass, or None} from the friction section
    (``process.friction``); None when the section is not given (a caller of its own)."""
    if friction is None:
        return None
    rows = ([friction['operating']] + list(friction['schedule'])
            if isinstance(friction, dict) and 'operating' in friction else [])
    out = {id(src): None for _, src in pass_rows(case)}
    for (_, src), r in zip(pass_rows(case), rows):
        out[id(src)] = r.get('computed_friction_coefficient')
    return out


def route_friction_finish(block, case, friction=None):
    """Completes ``process.route_friction`` after the friction section: the friction the
    closure gave (``computed_closure``), whether each row is the case pass on the effective
    case, the results that rest on the flow stress, and the words (L23). ``friction``: the
    friction section; where the law gave no value for a pass with an entered friction, the
    pass was computed at the entered friction and its row says so."""
    from .band_width import is_case_pass
    law = _closure_values(case, friction)
    rows = []
    for row, src, is_pass in block['_rows']:
        if (row['friction_source'] == 'computed_closure' and law is not None
                and law.get(id(src)) is None and row.get('entered_friction') is not None):
            entered = row['entered_friction']
            row.update(friction_source='entered', friction_used=entered,
                       friction_law_gave_no_value=True)
            bo = row['back_out']
            if bo['status'] == 'FOUND':
                row['difference_fraction'] = None if entered == 0 else bo['value'] / entered - 1
                if entered == 0:
                    row['difference_fraction_status'] = 'ENTERED_FRICTION_IS_ZERO'
        if row['friction_source'] == 'computed_closure':
            row['friction_used'] = src['friction_coefficient']
            if law is not None and law.get(id(src)) is None:
                row['friction_used'] = None
            if row['friction_used'] is None:
                name = _logged_name(row['label'], is_pass)
                raise ValueError(f'Friction for {name}: the friction law gave no value (see '
                                 'process.friction); enter a friction for this pass')
        if not row['is_case_pass']:
            row['is_case_pass'] = is_case_pass(case, src)
        if row['friction_source'] == 'backed_out_of_logged_force':
            row['rests_on_flow_stress'] = rests_on_flow_stress(row)
        row['words'] = route_friction_words(row)
        rows.append(row)
    return {'status': ROUTE_FRICTION_STATUS, 'rows': rows,
            'basis': {'search': ROUTE_SEARCH_RULE,
                      'identity_tolerance': FORCE_IDENTITY_REL_TOL,
                      'identity_measurement': 'relative error of the backed-out friction '
                                              '1.16e-6 at the tolerance and 2.1e-8 at a tenth '
                                              'of it on the demo route (SPEC26 section 0 item '
                                              '4 (a)); ten times the first (L13)',
                      'model_rule': ROUTE_MODEL_RULE,
                      'flow_stress_ends': f'the back-out repeated at {1 - FORCE_FLOW_STRESS_STEP:g}'
                                          f' and {1 + FORCE_FLOW_STRESS_STEP:g} times the flow '
                                          'stress used, on the pass\'s model, re-solved',
                      'tags': '[derived in SPEC26]; constants [D, SPEC26: analyst choice]'},
            'held_by_logged_force': {'table': FORCE_HELD_RESULTS,
                                     'tolerance': FORCE_HELD_TOLERANCE, 'basis': HELD_BASIS},
            'flags': ([ROUTE_FRICTION_FLAG] if any(
                r['friction_source'] == 'backed_out_of_logged_force' for r in rows) else [])
            + ([ROUTE_FLOW_STRESS_ESTIMATED_FLAG] if any(
                r['flow_stress_source'] == 'estimated' for r in rows) else []),
            'limitations': list(ROUTE_FRICTION_LIMITATIONS)}


# ------------------------------------------- what a logged force holds (SPEC26 A3 (c), measured)
# Measured on the demo route (docs/dev/gap-implementation/prototypes/route-friction/
# a08_flow_stress_split.py, .out, .json): every pass of S1..F2 logs the strip force of the
# demo's own solution, the friction is backed out per pass and the whole set-up check and the
# along-coil block are recomputed, with the flow stress of every pass 10 % lower and 10 %
# higher, and with the product's one estimated figure (180 MPa) on every pass against the
# demo's 150 to 180 MPa. A row's move is the largest relative change of its value, limit,
# margin and estimates over the five passes. The resolution case (every force times
# exp(FORCE_TOL_LN), what the back-out itself resolves) moves no number by more than 6.65e-5
# (S1, the bending of a near-zero bending need); ten times that is FORCE_HELD_TOLERANCE (L13).
# A result is held by the logged force when it moves within that tolerance under both +-10 %
# flow stresses and keeps its status. Measured: only the roll force against the mill's
# maximum (at most 8.3e-7) is held among the results that depend on the roll gap; the reel
# tensions, the herringbone screen and the coil timeline do not depend on friction or flow
# stress at all. Everything else moves, the roll-stack rows included: the work rolls' contact
# outside the strip by up to 4.5 %, the bending for a flat strip by 0.1 to 2.4 % (and by a
# factor of five on S1, whose bending need is near zero), the screw load (strip force plus roll
# contact) by up to 0.23 %; drive power 4.1 %, torque 1.9 %, roll speed 2.3 %, the thickness
# budget 48 %, flatness up to seven-fold, the chatter limit 72 %, skidding 59 %, the edge
# tension 73 %, the strip exit temperature 0.18 % (about 0.6 K); along the coil (F2) the
# crown 10 %, the reels 9.7 %, the speed states 31 %, the tail 15 %. With the flat estimate the
# first sheet pass (S1, 150 MPa in the demo, 20 % low against 180) backs out 0.0193 instead of
# 0.03, at the lower edge of the sheet model's window: its gauge sensitivities cannot be formed,
# so the thickness budget of every later pass is not assessable, and its skidding row reads
# outside the threshold (slip 0.42 %). Results with no value on the demo route are not
# classified (held None).
FORCE_HELD_TOLERANCE = 6.65e-4      # ten times the resolution case's largest move (measured)
FORCE_HELD_RESULTS = {
    # class_id: held, the measured largest move under a 10 % flow-stress error and under the
    # flat estimate (fractions; None: no value on the demo route)
    'mill_force': {'plain': "Roll force against the mill's maximum", 'held': True,
                   'flow_stress_10pct': 8.33e-07, 'flat_estimate': 4.58e-07},
    'reel_tension_entry': {'plain': 'Unwind reel tension against its range', 'held': True,
                           'flow_stress_10pct': 0.0, 'flat_estimate': 0.0},
    'reel_tension_exit': {'plain': 'Rewind reel tension against its range', 'held': True,
                          'flow_stress_10pct': 0.0, 'flat_estimate': 0.0},
    'herringbone': {'plain': "Herringbone (pass reduction against the tool's band)",
                    'held': True, 'flow_stress_10pct': 0.0, 'flat_estimate': 0.0},
    'roll_kiss': {'plain': 'Work rolls touching outside the strip', 'held': False,
                  'flow_stress_10pct': 0.0452, 'flat_estimate': 0.0246},
    'bending_range': {'plain': 'Bending for a flat strip against the bending range',
                      'held': False, 'flow_stress_10pct': 5.38, 'flat_estimate': 8.3},
    'mill_power': {'plain': "Drive power against the mill's maximum", 'held': False,
                   'flow_stress_10pct': 0.0406, 'flat_estimate': 0.0841},
    'mill_torque': {'plain': "Torque per work roll against the mill's maximum", 'held': False,
                    'flow_stress_10pct': 0.0188, 'flat_estimate': 0.0415},
    'mill_speed': {'plain': "Roll and strip speed against the mill's maximum", 'held': False,
                   'flow_stress_10pct': 0.0231, 'flat_estimate': 0.0408},
    'thickness': {'plain': 'Thickness against the tolerance', 'held': False,
                  'flow_stress_10pct': 0.483, 'flat_estimate': None},
    'flatness': {'plain': 'Flatness', 'held': False, 'flow_stress_10pct': 7.12,
                 'flat_estimate': 36.0},
    'chatter_marks': {'plain': 'Chatter marks (operating speed against the critical speed)',
                      'held': False, 'flow_stress_10pct': 0.721, 'flat_estimate': 0.845},
    'skidding': {'plain': "Skidding (forward slip against the screen's threshold)",
                 'held': False, 'flow_stress_10pct': 0.589, 'flat_estimate': 1.02},
    'edge_tension': {'plain': 'Tension at the strip edge (tight or slack edge)', 'held': False,
                     'flow_stress_10pct': 0.727, 'flat_estimate': 1.02},
    'fire': {'plain': "Strip exit temperature against the oil's flash point", 'held': False,
             'flow_stress_10pct': 0.00177, 'flat_estimate': 0.00367},
    'coil_locked_gauge_marks': {'plain': 'Gauge marks locked to the coil or mandrel',
                                'held': False, 'flow_stress_10pct': 0.063,
                                'flat_estimate': 0.0635},
    'coil_ridges': {'plain': 'Ridges in the coil (critical ridge height)', 'held': None},
    'troughs_creases': {'plain': 'Troughs and creases in the spans', 'held': None},
    'heat_stripes': {'plain': 'Heat stripes (stripe height against the onset height)',
                     'held': None},
    'model_domain': {'plain': 'Roll-gap model inside its range', 'held': None},
    'off_gauge_speed_change': {'plain': 'Thickness change at a speed change', 'held': None},
    'profile_flatness_mismatch': {'plain': 'Edge waves or centre buckle from a profile '
                                           'mismatch', 'held': None},
    'screw_load': {'plain': 'Screw load (strip force plus roll contact outside the strip)',
                   'held': False, 'flow_stress_10pct': 0.00228, 'flat_estimate': 0.000608},
    'along_coil.timeline': {'plain': 'Along the coil: the coil timeline', 'held': True,
                            'flow_stress_10pct': 0.0},
    'along_coil.crown': {'plain': 'Along the coil: the roll crown', 'held': False,
                         'flow_stress_10pct': 0.101},
    'along_coil.reels': {'plain': 'Along the coil: the reel budget', 'held': False,
                         'flow_stress_10pct': 0.0973},
    'along_coil.speed_states': {'plain': 'Along the coil: the roll gap at each speed',
                                'held': False, 'flow_stress_10pct': 0.306},
    'along_coil.tail': {'plain': 'Along the coil: the tail estimate', 'held': False,
                        'flow_stress_10pct': 0.153}}
HELD_BASIS = ('measured on the demo route S1..F2 with each pass logging its own strip force: '
              'a result is held by the logged force when a 10 % lower and a 10 % higher flow '
              'stress (friction backed out again) move it within FORCE_HELD_TOLERANCE, ten '
              'times what the back-out itself resolves (L13); the moves are the demo\'s, not a '
              'bound for another route [derived in SPEC26, a08]')


def rests_on_flow_stress(row):
    """Per pass (A3 (c)): the results the logged force holds, those that rest on the split
    between flow stress and friction (the estimate, where the flow stress is estimated), and
    those not classified, by the measured table."""
    held = [v['plain'] for v in FORCE_HELD_RESULTS.values() if v['held'] is True]
    rest = [v['plain'] for v in FORCE_HELD_RESULTS.values() if v['held'] is False]
    other = [v['plain'] for v in FORCE_HELD_RESULTS.values() if v['held'] is None]
    return {'held_by_logged_force': held, 'rest_on_flow_stress': rest, 'not_classified': other,
            'rest_on_the_estimate': row['flow_stress_source'] == 'estimated',
            'tolerance': FORCE_HELD_TOLERANCE, 'basis': HELD_BASIS}
