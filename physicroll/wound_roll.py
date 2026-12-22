"""Wound roll: one radial accretion model per lane and the entrained air film (SPEC19 package 9).

UNVALIDATED. Standard library only. Gap G9 (core) and G10 (film). The gap rows quote the
classical winding model from memory; everything used here is re-derived
[D, re-derived in SPEC19] (the equation itself is restated in SS-S42 EX).

Model. Axisymmetric wound roll, radius ``r`` from the core ``r_c`` to the outer radius ``s``;
``sigma_r`` radial (pressure ``P = -sigma_r``), ``sigma_t`` hoop; increments caused by one added
lap carry a ``d``.

- Equilibrium ``r*d(sigma_r)/dr + sigma_r - sigma_t = 0``; strains ``eps_r = du/dr``,
  ``eps_t = u/r``.
- Orthotropic increments: ``eps_t = (d_sigma_t - nu*d_sigma_r)/E_t``,
  ``eps_r = d_sigma_r/E_r - nu*d_sigma_t/E_t``; ``E_r`` depends on the pressure present.
- With ``d_sigma_t = y + r*y'`` (``y = d_sigma_r``): ``r^2*y'' + 3*r*y' - (E_t/E_r - 1)*y = 0``.
- Outer condition (thin ring of thickness ``h`` wound at hoop stress ``T_w``): ``y(s) = -T_w*h/s``.
- Core: ``u(r_c) = y*r_c/E_c`` (``E_c`` = pressure per unit radial strain of the core), so
  ``r_c*y'(r_c) = y(r_c)*(E_t/E_c - 1 + nu)``; a rigid core has ``E_t/E_c = 0``. For a
  thin-walled tube ``E_c = E_core*wall/r_c`` [D: ring under external pressure].
- After a lap ``sigma_r += y``; the hoop stress of every lap below ``+= y + r*y'``; radial
  displacement ``u = r*((y + r*y') - nu*y)/E_t``, accumulated per node.

Radial stack laws (EACH NEEDS AN INPUT in this module; there is NO default here): one radial
stack stiffness of wound aluminium foil is published, for one gauge (13 µm oily 8079, on
loading, 0.4 to 3.8 MPa [L2-OND20 FT, Fig. 7 digitised by script, SPEC29 N.R1]); it is the
named law ``{'kind': 'published', 'name': 'ond20_8079_13um_loading'}`` (``PUBLISHED_STACK_LAWS``,
SPEC29 package 5). The engine (``band_width.coil_winding_section``) uses it as the default only
near that gauge and inside that pressure range; this module never fills it in. For any other
foil measure the law with a press test on a stack of 50 to 200 laps of the oily foil: pressure
against strain gives ``K1`` and ``K2`` of the Pfeiffer form. ``'constant'``: ``E_r``;
``'ratio_of_hoop_modulus'``: ``E_r = E_t/ratio`` (context only: "about two orders of magnitude
softer than the bulk" for metal coils [SS-S40 VP, a retelling]); ``'pfeiffer'``:
``E_r = K2*(P + K1)`` [SS-S42 EX] (``P`` and ``K1`` in Pa, ``K2`` without unit).

Air layer [D: isothermal gas law and springs in series; the idea is in SS-S49 EX, SS-S50 AB]: an
air gap ``g0`` per lap at ambient pressure ``P_a`` thins to ``g(P) = g0*P_a/(P + P_a)`` with the
modulus ``P + P_a``; with the strip share ``h/(h + g)``:
``1/E_r,eq = (h/(h + g))/E_r + (g/(h + g))/(P + P_a)``. The gap enters the radial stiffness only,
not the radius of the stack [D, analyst choice].

Closed form used as the check [D]: ``E_r = E_t``, rigid core, constant ``T_w``:
``sigma_r(r) = -(T_w/2)*(1 + beta*r_c^2/r^2)*ln((R^2 + beta*r_c^2)/(r^2 + beta*r_c^2))``,
``sigma_t(r) = T_w - (T_w/2)*(1 - beta*r_c^2/r^2)*ln(same)``, ``beta = (1 - nu)/(1 + nu)``.

Numerical method: laps are lumped into layers of ``n_l`` laps (thickness ``n_l*h``); nodes at
the layer tops, node 0 on the core. For a new layer: second-order central differences of the
equation at the interior nodes with ``E_r`` from the pressure present there, the core condition
by a one-sided difference at node 0, ``y = -T_w*n_l*h/s`` at the top node; tridiagonal (Thomas)
solve; hoop increment at mid layer; then the layer is appended at its wound-on stress. FIRST
ORDER in the layer thickness (the error falls as 1/layers). A coil with fewer laps than the
requested layers is wound in ``floor(laps)`` layers (``layers_for``): layers x laps per layer is
always the physical lap count, so the resolution never changes the material wound. Cost O(layers^2): 150 layers about
0.05 s, 400 layers about 0.3 s.

Foil-bearing film [D, re-derived in SPEC19; formula quoted in SS-S58 EX/AB]: a web of tension
``T`` [N/m] wrapping a cylinder of radius ``R``, surfaces moving at ``U``, gas viscosity
``mu_g``: ``h0 = C*R*(6*mu_g*U/T)^(2/3)`` with ``C`` from ``H''' = (1 - H)/H^3`` (computed, not
typed). An UPPER BOUND: smooth, wide, impermeable web, no side leakage, no roughness venting.
"""
import math

STATUS = 'UNVALIDATED_WOUND_ROLL_ACCRETION_MODEL'
RADIAL_LAWS = ('constant', 'ratio_of_hoop_modulus', 'pfeiffer', 'published')
AMBIENT_PRESSURE_PA = 101325.0
AIR_VISCOSITY_PA_S = 1.8e-5          # [M: textbook value, not in the reports]
FLAG_HOOP_COMPRESSION = 'INNER_LAPS_IN_HOOP_COMPRESSION'
FLAG_LUMPED = 'LUMPED_LAYERS_FIRST_ORDER'
# an entered law of the kinds 'constant', 'ratio_of_hoop_modulus', 'pfeiffer' (the flag's name
# is kept; since SPEC29 package 5 it reads "a law you entered; one published law exists for
# 13 µm foil")
FLAG_STACK_LAW = 'RADIAL_STACK_LAW_IS_AN_INPUT_NO_ALUMINIUM_DATA_FOUND'
STACK_LAW_REQUIRED = (
    'radial_law is required here: one radial stack stiffness of wound aluminium foil is '
    'published, for 13 µm oily 8079 foil on loading from 0.4 to 3.8 MPa ({"kind": "published", '
    '"name": "ond20_8079_13um_loading"}); for other foil measure it with a press test on a '
    'stack of 50 to 200 laps of the oily foil (pressure against strain gives K1 and K2 of '
    '{"kind": "pfeiffer", "k1_pa", "k2"}), or enter {"kind": "constant", "radial_modulus_pa"} '
    'or {"kind": "ratio_of_hoop_modulus", "ratio"} as a stated assumption.')

# SPEC29 package 5: the one published stack law for wound aluminium foil (L2 G-SH-01; research
# step N.R1, docs/research/band-screening-2026-11/literature-reread-steps.md section 2). The
# Pfeiffer form of this module, E_r = K2*(P + K1), P and K1 in Pa, K2 without unit; fitted by
# relative least squares to the loading branch of the 5.72 mm stack digitised from Fig. 7 of
# L2-OND20 (69 points, 0.40 to 3.80 MPa; the points are in
# docs/dev/gap-implementation/prototypes/literature-reread/ond20_fig7_digitised.csv).
OND20_LAW = 'ond20_8079_13um_loading'
PUBLISHED_STACK_LAWS = {
    OND20_LAW: {
        'form': 'pfeiffer', 'k2': 76.5, 'k1_pa': 0.50e6,
        'form_words': 'E_r = K2 (P + K1), P and K1 in Pa, K2 without unit',
        'pressure_range_pa': (0.4e6, 3.8e6),
        'gauge_m': 13e-6, 'alloy': '8079',
        'condition': ('oily foil cut from wound coils, with air between the laps; stack of '
                      '5.72 mm between polished plates, loaded at 0.1 mm/min (loading branch)'),
        'fit': ('relative least squares on 69 digitised points, 0.40 to 3.80 MPa: rms 2.9 %, '
                'largest residual 8.7 % (at 0.40 MPa); point uncertainty about ±5 MPa'),
        'rms_relative': 0.029, 'largest_relative_residual': 0.087,
        'thicker_stack': ('the 54.2 mm stack of the same paper is 7 to 16 % softer from 1.9 to '
                          '6.8 MPa (its own fit K2 = 62.2, K1 = 0.81 MPa); the law is not '
                          'stretched above 3.8 MPa with these constants'),
        'unloading': ('unloading is 2.4 to 6.4 times stiffer than loading (0.5 to 2.9 MPa); the '
                      'winding model has no unloading'),
        'other_gauges': ('one gauge only: the authors say thinner foil gives a softer stack and '
                         'give no law for it'),
        'source': 'L2-OND20', 'read_level': 'FT',
        'read_note': 'Fig. 7 digitised by script from the embedded image (SPEC29 N.R1)',
        'mark': 'one measured law, one gauge',
    },
}
# the gauge band in which the named law is the default of the engine ("near 13 µm") [D,
# SPEC29: analyst choice: the 9 to 20 µm of the package 5 text]
PUBLISHED_LAW_GAUGE_BAND_M = (9e-6, 20e-6)
FLAG_STACK_PUBLISHED = 'RADIAL_STACK_LAW_PUBLISHED_ONE_GAUGE'
FLAG_STACK_OUTSIDE_PRESSURES = 'RADIAL_STACK_LAW_OUTSIDE_MEASURED_PRESSURES'
FLAG_STACK_OTHER_GAUGE = 'RADIAL_STACK_LAW_OTHER_GAUGE'
# flags written inside width.coil_winding (never into a result's top-level flag list: the
# guided app does not translate them yet, SPEC29 package 19)
STACK_LAW_FLAGS = {
    FLAG_STACK_PUBLISHED: ('The coil stack follows the one published stack law for wound '
                           'aluminium foil (13 µm oily 8079, on loading, 0.4 to 3.8 MPa): one '
                           'measured law, one gauge.'),
    FLAG_STACK_OUTSIDE_PRESSURES: ('The coil reaches pressures outside the 0.4 to 3.8 MPa at '
                                   'which the published stack law was measured.'),
    FLAG_STACK_OTHER_GAUGE: ('The strip gauge is outside 9 to 20 µm; the published stack law '
                             'was measured on 13 µm foil only.'),
}
BASIS = ('[D, re-derived in SPEC19] axisymmetric accretion: r^2*y\'\' + 3*r*y\' - (E_t/E_r - 1)*y '
         '= 0 per added layer, y(s) = -T_w*n_l*h/s, core r_c*y\' = y*(E_t/E_c - 1 + nu); laps '
         'lumped into layers (first order in the layer thickness)')
LIMITATIONS = (
    'Elastic laps (the lane model of package 10 adds a plastic strain).',
    'Plane model per lane: no axial stress, no coupling across the width in this module.',
    'No interlayer slip; no telescoping or V-buckle margin.',
    'The radial stack law is supplied or is the one published law (13 µm oily 8079 foil, '
    'loading, 0.4 to 3.8 MPa); the result depends on it strongly.',
    'Laps are lumped into layers: first order in the layer thickness.',
    'No thermal or creep term; the air gap enters the radial stiffness only, not the radius.',
)
_C_CACHE = {}


def _num(name, value, lo=None, hi=None, positive=False, lo_open=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f'{name} must be a finite number')
    v = float(value)
    if positive and v <= 0:
        raise ValueError(f'{name} must be positive')
    if lo is not None and (v < lo or (lo_open and v == lo)):
        raise ValueError(f'{name} must be {">" if lo_open else ">="} {lo}')
    if hi is not None and v > hi:
        raise ValueError(f'{name} must be <= {hi}')
    return v


def validate_radial_law(law):
    """The radial stack law as a validated dict (``ValueError`` names what to measure)."""
    if not isinstance(law, dict) or law.get('kind') not in RADIAL_LAWS:
        raise ValueError(STACK_LAW_REQUIRED)
    k = law['kind']
    if k == 'published':
        if set(law) != {'kind', 'name'}:
            raise ValueError('radial_law published needs name only')
        if law['name'] not in PUBLISHED_STACK_LAWS:
            raise ValueError(f'radial_law published: name must be one of '
                             f'{sorted(PUBLISHED_STACK_LAWS)}')
        return {'kind': k, 'name': law['name']}
    if k == 'constant':
        if set(law) != {'kind', 'radial_modulus_pa'}:
            raise ValueError('radial_law constant needs radial_modulus_pa only')
        return {'kind': k, 'radial_modulus_pa': _num('radial_law.radial_modulus_pa',
                                                     law['radial_modulus_pa'], positive=True,
                                                     hi=1e12)}
    if k == 'ratio_of_hoop_modulus':
        if set(law) != {'kind', 'ratio'}:
            raise ValueError('radial_law ratio_of_hoop_modulus needs ratio only')
        return {'kind': k, 'ratio': _num('radial_law.ratio', law['ratio'], lo=1.0, hi=1e4)}
    if set(law) != {'kind', 'k1_pa', 'k2'}:
        raise ValueError('radial_law pfeiffer needs k1_pa and k2')
    return {'kind': k, 'k1_pa': _num('radial_law.k1_pa', law['k1_pa'], positive=True, hi=1e8),
            'k2': _num('radial_law.k2', law['k2'], positive=True, hi=1e4)}


def stack_law_flag(law):
    """The flag of a validated law on every result: the published law's, else the entered law's."""
    return FLAG_STACK_PUBLISHED if law['kind'] == 'published' else FLAG_STACK_LAW


def published_law_record(name):
    """The named law as a JSON-safe record (constants, units, range, conditions, source)."""
    pub = PUBLISHED_STACK_LAWS[name]
    return dict(pub, name=name, pressure_range_pa=list(pub['pressure_range_pa']))


def radial_modulus_pa(law, pressure_pa, *, hoop_modulus_pa, thickness_m=None,
                      air_gap_m=0.0) -> float:
    """Radial stack modulus at the pressure present, with the air layer in series."""
    law = validate_radial_law(law)
    p = max(0.0, float(pressure_pa))
    if law['kind'] == 'constant':
        er = law['radial_modulus_pa']
    elif law['kind'] == 'ratio_of_hoop_modulus':
        er = hoop_modulus_pa / law['ratio']
    elif law['kind'] == 'published':
        pub = PUBLISHED_STACK_LAWS[law['name']]
        er = pub['k2'] * (p + pub['k1_pa'])
    else:
        er = law['k2'] * (p + law['k1_pa'])
    if air_gap_m:
        if thickness_m is None:
            raise ValueError('thickness_m is required with an air gap')
        g = air_gap_m * AMBIENT_PRESSURE_PA / (p + AMBIENT_PRESSURE_PA)
        h = thickness_m
        er = 1.0 / ((h / (h + g)) / er + (g / (h + g)) / (p + AMBIENT_PRESSURE_PA))
    return er


def _thomas(a, b, c, d):
    n = len(b)
    cp, dp = [0.0] * n, [0.0] * n
    if b[0] == 0:
        raise ArithmeticError('zero pivot at the core')
    cp[0] = c[0] / b[0]
    dp[0] = d[0] / b[0]
    for i in range(1, n):
        m = b[i] - a[i] * cp[i - 1]
        if m == 0 or not math.isfinite(m):
            raise ArithmeticError(f'zero or non-finite pivot at node {i}')
        cp[i] = c[i] / m if i < n - 1 else 0.0
        dp[i] = (d[i] - a[i] * dp[i - 1]) / m
    x = [0.0] * n
    x[-1] = dp[-1]
    for i in range(n - 2, -1, -1):
        x[i] = dp[i] - cp[i] * x[i + 1]
    return x


class WoundLane:
    """One lane wound layer by layer. Arrays: ``r`` (undeformed node radii, layer tops; node 0
    the core surface), ``radial_stress`` (nodes), ``hoop_stress``, ``wound_on``,
    ``plastic_strain`` (layers), ``displacement`` (nodes)."""

    def __init__(self, *, core_radius_m, thickness_m, laps_per_layer, hoop_modulus_pa,
                 poisson_ratio, radial_law, core_stiffness_pa=None, air_gap_m=0.0):
        self.rc = _num('core_radius_m', core_radius_m, positive=True, hi=5.0)
        self.h = _num('thickness_m', thickness_m, positive=True, hi=0.01)
        self.nl = _num('laps_per_layer', laps_per_layer, positive=True, hi=1e6)
        self.Et = _num('hoop_modulus_pa', hoop_modulus_pa, positive=True, hi=1e13)
        self.nu = _num('poisson_ratio', poisson_ratio, lo=0.0, hi=0.499)
        self.law = validate_radial_law(radial_law)
        self.Ec = (None if core_stiffness_pa is None else
                   _num('core_stiffness_pa', core_stiffness_pa, positive=True, hi=1e13))
        self.gap = _num('air_gap_m', air_gap_m, lo=0.0, hi=1e-4)
        self.layer_gaps = []          # air gap of each layer at ambient pressure (package 11)
        self.d = self.nl * self.h
        self.r = [self.rc]
        self.radial_stress = [0.0]
        self.hoop_stress = []
        self.wound_on = []
        self.plastic_strain = []
        self.displacement = [0.0]

    @property
    def outer_radius_m(self):
        return self.r[-1] + self.displacement[-1]

    def _er(self, p, gap=None):
        return radial_modulus_pa(self.law, p, hoop_modulus_pa=self.Et, thickness_m=self.h,
                                 air_gap_m=self.gap if gap is None else gap)

    def gap_under_pressure_m(self):
        """Air gap of each layer at the pressure now on it (``g0*P_a/(P + P_a)``)."""
        out = []
        for k, g0 in enumerate(self.layer_gaps):
            p = max(0.0, -0.5 * (self.radial_stress[k] + self.radial_stress[k + 1]))
            out.append(g0 * AMBIENT_PRESSURE_PA / (p + AMBIENT_PRESSURE_PA))
        return out

    def add_layer(self, tension_pa, plastic_strain=0.0, air_gap_m=None):
        t = _num('tension_pa', tension_pa, lo=0.0, hi=5e9)
        g_new = self.gap if air_gap_m is None else _num('air_gap_m', air_gap_m, lo=0.0, hi=1e-3)
        n = len(self.r) - 1
        s = self.r[-1] + self.d
        top = -t * self.d / s
        dl = self.d
        if n == 0:
            ds = [top]
            dst = []
            du = [ds[0] * self.rc / self.Ec if self.Ec else 0.0]
        else:
            N = n + 1
            a, b, c, d = [0.0] * N, [0.0] * N, [0.0] * N, [0.0] * N
            k = (self.Et / self.Ec if self.Ec else 0.0) - 1 + self.nu
            b[0] = -self.rc / dl - k
            c[0] = self.rc / dl
            for i in range(1, n):
                r = self.r[i]
                g2 = self.Et / self._er(-self.radial_stress[i], self.layer_gaps[i - 1])
                a[i] = r * r / dl ** 2 - 1.5 * r / dl
                b[i] = -2 * r * r / dl ** 2 - (g2 - 1)
                c[i] = r * r / dl ** 2 + 1.5 * r / dl
            b[n] = 1.0
            d[n] = top
            ds = _thomas(a, b, c, d)
            dst = []
            for i in range(n):
                rm = 0.5 * (self.r[i] + self.r[i + 1])
                dst.append(0.5 * (ds[i] + ds[i + 1]) + rm * (ds[i + 1] - ds[i]) / dl)
            du = []
            for i in range(N):
                if i == 0:
                    der = (ds[1] - ds[0]) / dl
                elif i == n:
                    der = (ds[n] - ds[n - 1]) / dl
                else:
                    der = (ds[i + 1] - ds[i - 1]) / (2 * dl)
                r = self.r[i]
                du.append(r * ((ds[i] + r * der) / self.Et - self.nu * ds[i] / self.Et))
        for i, v in enumerate(ds):
            self.radial_stress[i] += v
            self.displacement[i] += du[i]
        for i, v in enumerate(dst):
            self.hoop_stress[i] += v
        self.r.append(s)
        self.radial_stress.append(0.0)
        self.hoop_stress.append(t)
        self.wound_on.append(t)
        self.plastic_strain.append(float(plastic_strain))
        self.layer_gaps.append(g_new)
        self.displacement.append(self.displacement[-1])
        self.last_increment = {'radial': ds, 'top': top, 'outer_radius_m': s}
        return ds


def _taper(points, radius):
    if not points:
        return None
    pts = sorted(points)
    if radius <= pts[0][0]:
        return pts[0][1]
    if radius >= pts[-1][0]:
        return pts[-1][1]
    for (r0, t0), (r1, t1) in zip(pts, pts[1:]):
        if r0 <= radius <= r1:
            return t0 + (t1 - t0) * (radius - r0) / (r1 - r0)
    return pts[-1][1]


def layers_for(laps, layers_requested):
    """(layers used, laps per layer) so that layers x laps per layer = laps, the physical lap
    count ``(R - r_c)/h``: the requested layers when the coil has at least that many laps, else
    one layer per whole lap (``floor(laps)``, at least 1), the fractional lap shared among them
    (10.5 laps: 10 layers of 1.05 laps; under one lap: one layer of that fraction). A
    numerical resolution setting never changes the amount of material wound."""
    used = layers_requested if laps >= layers_requested else max(1, int(math.floor(laps + 1e-9)))
    return used, laps / used


def wind_uniform(*, core_radius_m, outer_radius_m, thickness_m, winding_tension_pa,
                 hoop_modulus_pa, poisson_ratio, radial_law, core_stiffness_pa=None,
                 layers=150, air_gap_m=0.0, tension_taper=None) -> dict:
    """A uniform strip wound from the core to ``outer_radius_m`` in ``layers`` lumped layers.

    ``radial_law`` is REQUIRED (``validate_radial_law``; no default). ``tension_taper``: list of
    ``(radius_m, tension_pa)`` points, linear between them, end values held. Radial stress is
    given at the node radii (layer tops, ``node_radius_m``), hoop and wound-on stress at the
    layer mid radii (``radius_m``). A failed solve returns ``status`` ``SOLVE_FAILED``.
    """
    rc = _num('core_radius_m', core_radius_m, positive=True, hi=5.0)
    R = _num('outer_radius_m', outer_radius_m, positive=True, hi=5.0)
    if R <= rc:
        raise ValueError('outer_radius_m must exceed core_radius_m')
    h = _num('thickness_m', thickness_m, positive=True, hi=0.01)
    tw = _num('winding_tension_pa', winding_tension_pa, lo=0.0, hi=5e9)
    if isinstance(layers, bool) or not isinstance(layers, int) or not 1 <= layers <= 2000:
        raise ValueError('layers must be an integer in [1, 2000]')
    taper = None
    if tension_taper is not None:
        if not isinstance(tension_taper, (list, tuple)) or len(tension_taper) < 2:
            raise ValueError('tension_taper needs at least two (radius_m, tension_pa) points')
        taper = [(_num('tension_taper radius', p[0], positive=True, hi=5.0),
                  _num('tension_taper tension', p[1], lo=0.0, hi=5e9)) for p in tension_taper]
    laps = (R - rc) / h
    used, nl = layers_for(laps, layers)
    lane = WoundLane(core_radius_m=rc, thickness_m=h, laps_per_layer=nl,
                     hoop_modulus_pa=hoop_modulus_pa, poisson_ratio=poisson_ratio,
                     radial_law=radial_law, core_stiffness_pa=core_stiffness_pa,
                     air_gap_m=air_gap_m)
    base = {'status': STATUS, 'basis': BASIS, 'limitations': list(LIMITATIONS),
            'radial_law': lane.law, 'laps': laps, 'laps_per_layer': lane.nl, 'layers': layers,
            'layers_requested': layers, 'layers_used': used}
    try:
        for _ in range(used):
            mid = lane.r[-1] + lane.d / 2
            t = tw if taper is None else _taper(taper, mid)
            lane.add_layer(t)
    except ArithmeticError as exc:
        return dict(base, status='SOLVE_FAILED', reason=str(exc), layers_wound=len(lane.wound_on),
                    flags=[stack_law_flag(lane.law), FLAG_LUMPED])
    mids = [0.5 * (a + b) for a, b in zip(lane.r, lane.r[1:])]
    flags = [stack_law_flag(lane.law), FLAG_LUMPED]
    if min(lane.hoop_stress) < 0:
        flags.append(FLAG_HOOP_COMPRESSION)
    return dict(base, node_radius_m=list(lane.r), radial_stress_pa=list(lane.radial_stress),
                radius_m=mids, hoop_stress_pa=list(lane.hoop_stress),
                wound_on_tension_pa=list(lane.wound_on),
                radial_displacement_m=list(lane.displacement),
                outer_radius_m=lane.outer_radius_m,
                max_pressure_pa=max(-v for v in lane.radial_stress),
                min_hoop_stress_pa=min(lane.hoop_stress), flags=flags)


def isotropic_rigid_core_closed_form(radius_m, core_radius_m, outer_radius_m, tension_pa,
                                     poisson_ratio) -> tuple:
    """(sigma_r, sigma_t) at ``radius_m`` for E_r = E_t, a rigid core and constant tension."""
    r, rc, R, tw, nu = radius_m, core_radius_m, outer_radius_m, tension_pa, poisson_ratio
    beta = (1 - nu) / (1 + nu)
    L = math.log((R * R + beta * rc * rc) / (r * r + beta * rc * rc))
    return (-(tw / 2) * (1 + beta * rc * rc / r ** 2) * L,
            tw - (tw / 2) * (1 - beta * rc * rc / r ** 2) * L)


def foil_bearing_constant(eps=1e-6, step=1e-3, h_max=1e4) -> float:
    """``C`` of ``h0 = C*R*(6*mu*U/T)^(2/3)``: integrate ``H''' = (1 - H)/H^3`` from
    ``H = 1 + eps*exp(-xi)`` towards ``-xi`` (RK4) until ``H > h_max``; the curvature there."""
    key = (eps, step, h_max)
    if key in _C_CACHE:
        return _C_CACHE[key]
    y = [1 + eps, -eps, eps]

    def f(v):
        return [v[1], v[2], (1 - v[0]) / v[0] ** 3]
    hs = -step
    n = 0
    while y[0] < h_max and n < 10 ** 7:
        k1 = f(y)
        k2 = f([a + 0.5 * hs * b for a, b in zip(y, k1)])
        k3 = f([a + 0.5 * hs * b for a, b in zip(y, k2)])
        k4 = f([a + hs * b for a, b in zip(y, k3)])
        y = [a + hs * (b + 2 * c + 2 * d + e) / 6 for a, b, c, d, e in zip(y, k1, k2, k3, k4)]
        n += 1
    _C_CACHE[key] = y[2]
    return y[2]


def entrained_air_film_m(radius_m, surface_speed_sum_m_s, tension_per_width_n_m,
                         viscosity_pa_s=AIR_VISCOSITY_PA_S) -> float:
    """Foil-bearing air film on a cylinder: an UPPER BOUND (smooth, wide, impermeable web, no
    side leakage) [D, re-derived in SPEC19; SS-S58 EX/AB]."""
    R = _num('radius_m', radius_m, positive=True, hi=5.0)
    U = _num('surface_speed_sum_m_s', surface_speed_sum_m_s, positive=True, hi=200.0)
    T = _num('tension_per_width_n_m', tension_per_width_n_m, positive=True, hi=1e7)
    mu = _num('viscosity_pa_s', viscosity_pa_s, positive=True, hi=1.0)
    return foil_bearing_constant() * R * (6 * mu * U / T) ** (2 / 3)


# ------------------------------------------------ lanes across the width (SPEC19 package 10)
# Tension allocation [D, re-derived in SPEC19: the "relaxation radius" of the pseudo-2D models,
# SS-S44 AB, SS-S45 EX, written as a strain allocation]. A new layer lies on lane j at mid radius
# s_j = outer_j + n_l*h_j/2. All lanes of one lap share the unstrained circumference 2*pi*s0
# apart from their own length excess e_j, so eps_j = (s_j - s0)/s0 - e_j,
# sigma_j = min(max(E*eps_j, 0), sigma_y) (a web carries no compression; yield cap),
# eps_p,j = max(0, eps_j - sigma_y/E), and s0 balances the force:
# sum_j w_j*h_j*sigma_j = T_w*sum_j w_j*h_j (bisection between the exact ends: every lane slack
# at max_j s_j/(1 + e_j), every lane at yield at min_j s_j/(1 + e_j + sigma_y/E); the bracket
# is checked before and the force residual after, ALLOCATION_FORCE_TOL; zero tension: zero).
ALLOCATION_BASIS = ('[D, re-derived in SPEC19] relaxation-radius allocation as a strain '
                    'allocation (SS-S44 AB, SS-S45 EX): eps_j = (s_j - s0)/s0 - e_j at the '
                    'layer mid radius, sigma_j = min(max(E*eps_j, 0), sigma_y), force balance '
                    'by bisection on s0')
# Where a new layer's strain is taken: the specification's mid layer, or the planner
# prototype's layer top (kept to reproduce the prototype's table) [D, analyst choice]
ALLOCATION_RADII = ('mid_layer', 'layer_top')
ALLOCATION_FORCE_TOL = 1e-9    # force residual of the allocation, share of the yield force
FLAG_LANE_YIELDS = 'WINDING_LANE_YIELDS'
FLAG_LANE_SLACK = 'WINDING_LANE_SLACK'


def allocate_tension(mid_radii_m, thicknesses_m, widths_m, length_excess, mean_tension_pa, *,
                     youngs_modulus_pa, yield_stress_pa):
    """(s0, [(sigma_j, eps_p,j)]) of one lap across the lanes (see ALLOCATION_BASIS)."""
    E, sy = youngs_modulus_pa, yield_stress_pa
    if mean_tension_pa >= sy:
        raise ValueError('the mean winding tension must be below the yield stress')
    if mean_tension_pa < 0:
        raise ValueError('the mean winding tension must not be negative')
    s, h, w, e = list(mid_radii_m), list(thicknesses_m), list(widths_m), list(length_excess)
    if any(not ej > -1 for ej in e):
        raise ValueError('a lane length excess must be above -1 (the lane would have no length)')
    area = math.fsum(a * b for a, b in zip(w, h))
    target = mean_tension_pa * area

    def total(s0):
        return math.fsum(wj * hj * min(max(E * ((sj - s0) / s0 - ej), 0.0), sy)
                         for wj, hj, sj, ej in zip(w, h, s, e))
    # exact ends from the lane equations: lane j is unstrained at s0 = s_j/(1 + e_j) and at
    # yield at s0 = s_j/(1 + e_j + sigma_y/E); above the largest unstrained radius every lane is
    # slack (total 0), below the smallest yield radius every lane is at yield (total sigma_y*A)
    hi = max(sj / (1 + ej) for sj, ej in zip(s, e)) * (1 + 1e-12)
    lo = min(sj / (1 + ej + sy / E) for sj, ej in zip(s, e)) * (1 - 1e-12)
    if mean_tension_pa == 0:
        return hi, [(0.0, 0.0) for _ in s]
    if not total(lo) >= target >= total(hi):
        raise ValueError('the tension allocation has no bracket: the lanes cannot carry the mean '
                         'winding tension between all slack and all at yield')
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if total(mid) > target:
            lo = mid
        else:
            hi = mid
        if hi - lo <= 1e-15 * hi:
            break
    s0 = 0.5 * (lo + hi)
    if abs(total(s0) - target) > ALLOCATION_FORCE_TOL * sy * area:
        raise ValueError('the tension allocation did not balance the winding force (residual '
                         f'{abs(total(s0) - target) / area:.3g} Pa against the mean tension)')
    out = []
    for sj, ej in zip(s, e):
        eps = (sj - s0) / s0 - ej
        out.append((min(max(E * eps, 0.0), sy), max(0.0, eps - sy / E)))
    return s0, out


def wind_lanes(*, core_radius_m, outer_radius_m, thicknesses_m, widths_m, length_excess=None,
               winding_tension_pa, hoop_modulus_pa, poisson_ratio, yield_stress_pa, radial_law,
               core_stiffness_pa=None, layers=150, air_gap_m=0.0, tension_taper=None,
               allocation_radius='mid_layer', air_gap_of=None) -> dict:
    """Lanes wound together: the same number of laps per layer in every lane (laps from the
    nominal thickness, the width-weighted mean of ``thicknesses_m``), each lane its own WoundLane, coupled only
    through ``allocate_tension`` per layer. ``radial_law`` is REQUIRED."""
    law = validate_radial_law(radial_law)
    if allocation_radius not in ALLOCATION_RADII:
        raise ValueError(f'allocation_radius must be one of {ALLOCATION_RADII}')
    frac = 0.5 if allocation_radius == 'mid_layer' else 1.0
    n = len(thicknesses_m)
    if n < 1 or len(widths_m) != n:
        raise ValueError('thicknesses_m and widths_m need one value per lane')
    e = [0.0] * n if length_excess is None else list(length_excess)
    rc = _num('core_radius_m', core_radius_m, positive=True, hi=5.0)
    R = _num('outer_radius_m', outer_radius_m, positive=True, hi=5.0)
    if R <= rc:
        raise ValueError('outer_radius_m must exceed core_radius_m')
    if isinstance(layers, bool) or not isinstance(layers, int) or not 1 <= layers <= 2000:
        raise ValueError('layers must be an integer in [1, 2000]')
    sy = _num('yield_stress_pa', yield_stress_pa, positive=True, hi=5e9)
    E = _num('hoop_modulus_pa', hoop_modulus_pa, positive=True, hi=1e13)
    tw = _num('winding_tension_pa', winding_tension_pa, lo=0.0, hi=5e9)
    # width-weighted means over the lanes: the strip's mean thickness sets the physical lap
    # count, and the mean mid radius the taper and air-gap radius; a narrower lane counts by
    # its width, so cutting an unchanged strip into other lanes changes nothing
    wsum = math.fsum(widths_m)
    h_nom = math.fsum(w_ * h_ for w_, h_ in zip(widths_m, thicknesses_m)) / wsum
    used, nl = layers_for((R - rc) / h_nom, layers)
    lanes = [WoundLane(core_radius_m=rc, thickness_m=h, laps_per_layer=nl, hoop_modulus_pa=E,
                       poisson_ratio=poisson_ratio, radial_law=law,
                       core_stiffness_pa=core_stiffness_pa, air_gap_m=air_gap_m)
             for h in thicknesses_m]
    rows = []
    status = STATUS
    reason = None
    try:
        for k in range(used):
            mids = [ln.outer_radius_m + ln.d * frac for ln in lanes]
            smean = math.fsum(w_ * m_ for w_, m_ in zip(widths_m, mids)) / wsum
            t = tw if tension_taper is None else _taper(tension_taper, smean)
            s0, alloc = allocate_tension(mids, thicknesses_m, widths_m, e, t,
                                         youngs_modulus_pa=E, yield_stress_pa=sy)
            gap = None if air_gap_of is None else air_gap_of(smean, t)
            for ln, (sig, ep) in zip(lanes, alloc):
                ln.add_layer(sig, ep, gap)
            rows.append({'layer': k + 1, 'laps': (k + 1) * nl, 'relaxation_radius_m': s0})
    except (ArithmeticError, ValueError) as exc:     # a solve or allocation that fails
        status, reason = 'SOLVE_FAILED', str(exc)
    flags = [stack_law_flag(law), FLAG_LUMPED]
    out = {'status': status, 'laps_per_layer': nl, 'layers_wound': len(rows), 'layers': layers,
           'layers_requested': layers, 'layers_used': used,
           'lanes': lanes, 'radial_law': law, 'basis': BASIS, 'allocation_basis': ALLOCATION_BASIS,
           'flags': flags, 'limitations': list(LIMITATIONS)}
    if reason:
        out['reason'] = reason
    return out


# ------------------------------------------------ nip and coil temperature (SPEC19 package 11)
AIR_CONDUCTIVITY_W_MK = 0.026          # [M: textbook value, not in the reports]
# issue 95: mu_n is the friction between one lap and the next under the nip ("effective friction
# coefficient between web layers", SS-S49 EX; the kinetic friction between layers mu_k of
# OD-GOOD01 EX and OD-REN13 EX); the rule is an upper limit that holds at low nip load
# (OD-GOOD01 EX, OD-JOR01 EX). No value for oily aluminium foil is published.
NIP_BASIS = ('wound-in tension T_w + mu_n*N/h with an ironing roll [gap row G10, from SS-S49 EX; '
             'mu_n is the friction between one lap and the next under the nip, an input (no '
             'value for oily foil is published)]; an upper limit that holds at low nip load '
             '[OD-GOOD01 EX, OD-JOR01 EX]')

# ------------------------------------------------ the air film past the nip (issue 95)
# Two published forms of the air that passes the nip of the ironing roll and the coil, each for
# smooth surfaces with no side leakage (other-defects-and-nip.md, Part B (1)). Speed: both
# formulas use the MEAN surface speed of the two rolls (OD-LEE01: the web speed u of the
# Reynolds equation 12*mu*u*d(ph)/ds, both rolls rolling at u; OD-TG97 eq. 7:
# V = (V_nip + V_roll)/2). The functions below take the tool's surface_speed_sum_m_s (the sum
# of the two surface speeds, as entrained_air_film_m) and use half of it.
NIP_RIGID_SOURCE = ('Lee, Shelton, Chang (2001) eq. 9-10, after Chang, Chambers, Shelton '
                    '(1994) [OD-LEE01 FT, equation seen as page image]')
NIP_ELASTIC_SOURCE = ('Chang, Chambers, Shelton (1996) as printed in Taylor and Good (1997) '
                      'eq. 11, 13-17 [OD-TG97, page images]')
# the cases computed in OD-LEE01 (its Table 1): roll radii, web speed, nip force per width
NIP_RIGID_RADIUS_RANGE_M = (0.051, 0.203)
NIP_RIGID_SPEED_RANGE_M_S = (7.62, 12.7)
NIP_RIGID_FORCE_MAX_N_M = 370.0
# the fits of OD-TG97 eq. 10-13 by combined modulus E*, and the U', W' they were fitted on
NIP_ELASTIC_MODULUS_RANGES_PA = ((0.69e6, 4.8e6), (4.8e6, 34.47e6))
NIP_ELASTIC_U_RANGE = (5.9e-9, 7.36e-8)
NIP_ELASTIC_W_RANGE = (3.0e-3, 1.42e-1)
# h_c of the two fits: (lower modulus, upper modulus, coefficient, exponents of U', W', G)
NIP_ELASTIC_FITS = ((0.69e6, 4.8e6, 7.4, 0.66, -0.21, -0.33),      # OD-TG97 eq. 13
                    (4.8e6, 34.47e6, 12.5, 0.71, -0.2, -0.23))      # OD-TG97 eq. 11
# a rubber cover is close to incompressible [M: textbook value, not in the reports]
RUBBER_POISSON_RATIO = 0.5
NIP_FILM_NOTE = ('an upper estimate from a published formula for smooth surfaces with no side '
                 'leakage; not verified on aluminium foil')


def nip_effective_radius_m(coil_radius_m, nip_roll_radius_m):
    """``r_e = R1*R2/(R1 + R2)`` (OD-TG97 eq. 6; OD-LEE01 eq. 9 ``R = 2*r_e``)."""
    r1 = _num('coil_radius_m', coil_radius_m, positive=True, hi=5.0)
    r2 = _num('nip_roll_radius_m', nip_roll_radius_m, positive=True, hi=5.0)
    return r1 * r2 / (r1 + r2)


def nip_air_film_rigid_m(coil_radius_m, nip_roll_radius_m, surface_speed_sum_m_s,
                         nip_force_per_width_n_m, viscosity_pa_s=AIR_VISCOSITY_PA_S,
                         ambient_pressure_pa=AMBIENT_PRESSURE_PA) -> float:
    """Air past the nip of two rigid rolls, compressible air (OD-LEE01 eq. 10):
    ``h_c/R = 2.4*mu*u/F + 2.408*(mu*u/(p_a*R))^(2/3) - 1.8e-6``, ``R = 2*R1*R2/(R1 + R2)``,
    ``u`` the mean surface speed (half of ``surface_speed_sum_m_s``). A negative value (outside
    the computed cases, at low speed) is returned as 0."""
    R = 2.0 * nip_effective_radius_m(coil_radius_m, nip_roll_radius_m)
    u = 0.5 * _num('surface_speed_sum_m_s', surface_speed_sum_m_s, positive=True, hi=200.0)
    F = _num('nip_force_per_width_n_m', nip_force_per_width_n_m, positive=True, hi=1e6)
    mu = _num('viscosity_pa_s', viscosity_pa_s, positive=True, hi=1.0)
    pa = _num('ambient_pressure_pa', ambient_pressure_pa, positive=True, hi=1e7)
    h = R * (2.4 * mu * u / F + 2.408 * (mu * u / (pa * R)) ** (2.0 / 3.0) - 1.8e-6)
    return max(0.0, h)


def nip_combined_modulus_pa(coil_radial_modulus_pa, coil_poisson_ratio, cover_modulus_pa,
                            cover_poisson_ratio=RUBBER_POISSON_RATIO) -> float:
    """``E* = 1/((1 - nu_r^2)/E_r + (1 - nu_nip^2)/E_nip)`` (OD-TG97 eq. 17)."""
    er = _num('coil_radial_modulus_pa', coil_radial_modulus_pa, positive=True, hi=1e13)
    en = _num('cover_modulus_pa', cover_modulus_pa, positive=True, hi=1e13)
    nr = _num('coil_poisson_ratio', coil_poisson_ratio, lo=0.0, hi=0.5)
    nn = _num('cover_poisson_ratio', cover_poisson_ratio, lo=0.0, hi=0.5)
    return 1.0 / ((1 - nr * nr) / er + (1 - nn * nn) / en)


def nip_elastic_fit(combined_modulus_pa):
    """The fit of OD-TG97 for this ``E*`` (a row of ``NIP_ELASTIC_FITS``), or None outside
    0.69 to 34.47 MPa. At 4.8 MPa, where the two ranges meet, the upper fit."""
    e = float(combined_modulus_pa)
    for row in reversed(NIP_ELASTIC_FITS):
        if row[0] <= e <= row[1]:
            return row
    return None


def nip_air_film_elastic_m(coil_radius_m, nip_roll_radius_m, surface_speed_sum_m_s,
                           nip_force_per_width_n_m, combined_modulus_pa,
                           viscosity_pa_s=AIR_VISCOSITY_PA_S,
                           ambient_pressure_pa=AMBIENT_PRESSURE_PA) -> float:
    """Air past the nip of elastic rolls after expansion to atmospheric pressure (OD-TG97
    eq. 11 and 13): ``h_c = r_e*C*U'^a*W'^b*G^c`` with ``U' = eta*V/(p_a*r_e)``,
    ``W' = F/(p_a*r_e)``, ``G = E*/p_a``, ``V`` the mean surface speed (half of
    ``surface_speed_sum_m_s``). ``ValueError`` when ``E*`` lies outside 0.69 to 34.47 MPa."""
    re_ = nip_effective_radius_m(coil_radius_m, nip_roll_radius_m)
    v = 0.5 * _num('surface_speed_sum_m_s', surface_speed_sum_m_s, positive=True, hi=200.0)
    F = _num('nip_force_per_width_n_m', nip_force_per_width_n_m, positive=True, hi=1e6)
    eta = _num('viscosity_pa_s', viscosity_pa_s, positive=True, hi=1.0)
    pa = _num('ambient_pressure_pa', ambient_pressure_pa, positive=True, hi=1e7)
    es = _num('combined_modulus_pa', combined_modulus_pa, positive=True, hi=1e13)
    fit = nip_elastic_fit(es)
    if fit is None:
        raise ValueError('combined_modulus_pa lies outside the fits of 0.69 to 34.47 MPa')
    _, _, c, a, b, g = fit
    return re_ * c * (eta * v / (pa * re_)) ** a * (F / (pa * re_)) ** b * (es / pa) ** g


def nip_elastic_parameters(coil_radius_m, nip_roll_radius_m, surface_speed_sum_m_s,
                           nip_force_per_width_n_m, viscosity_pa_s=AIR_VISCOSITY_PA_S,
                           ambient_pressure_pa=AMBIENT_PRESSURE_PA):
    """(U', W') of OD-TG97 eq. 14-15 at these inputs."""
    re_ = nip_effective_radius_m(coil_radius_m, nip_roll_radius_m)
    v = 0.5 * float(surface_speed_sum_m_s)
    return (viscosity_pa_s * v / (ambient_pressure_pa * re_),
            float(nip_force_per_width_n_m) / (ambient_pressure_pa * re_))


def nip_film_outside(form, coil_radii_m, nip_roll_radius_m, surface_speed_sum_m_s,
                     nip_force_per_width_n_m, viscosity_pa_s=AIR_VISCOSITY_PA_S,
                     ambient_pressure_pa=AMBIENT_PRESSURE_PA):
    """What lies outside what the source computed, as short phrases (empty: inside). ``form``
    'rigid': the radii, speed and nip force of the cases of OD-LEE01; 'elastic': the U' and W'
    of the fit of OD-TG97, at each of ``coil_radii_m`` (the core and the full coil)."""
    out = []
    if form == 'rigid':
        lo, hi = NIP_RIGID_RADIUS_RANGE_M
        rs = [r for r in coil_radii_m if not lo <= r <= hi]
        if rs:
            out.append(f'coil radius {_rng_mm(rs)} (the source covers {lo * 1e3:.0f} to '
                       f'{hi * 1e3:.0f} mm)')
        if not lo <= nip_roll_radius_m <= hi:
            out.append(f'ironing roll radius {nip_roll_radius_m * 1e3:.4g} mm (the source covers '
                       f'{lo * 1e3:.0f} to {hi * 1e3:.0f} mm)')
        u = 0.5 * surface_speed_sum_m_s
        slo, shi = NIP_RIGID_SPEED_RANGE_M_S
        if not slo <= u <= shi:
            out.append(f'speed {u:.3g} m/s (the source covers 7.6 to 12.7 m/s)')
        if nip_force_per_width_n_m > NIP_RIGID_FORCE_MAX_N_M:
            out.append(f'nip load {nip_force_per_width_n_m:.4g} N/m (the source covers up to '
                       f'{NIP_RIGID_FORCE_MAX_N_M:.0f} N/m)')
        return out
    us, ws = zip(*(nip_elastic_parameters(r, nip_roll_radius_m, surface_speed_sum_m_s,
                                          nip_force_per_width_n_m, viscosity_pa_s,
                                          ambient_pressure_pa) for r in coil_radii_m))
    for name, vals, (lo, hi), what in (("U'", us, NIP_ELASTIC_U_RANGE, 'speed'),
                                       ("W'", ws, NIP_ELASTIC_W_RANGE, 'load')):
        bad = [v for v in vals if not lo <= v <= hi]
        if bad:
            out.append(f'the {what} parameter {name} {min(bad):.3g}'
                       + (f' to {max(bad):.3g}' if len(bad) > 1 and max(bad) != min(bad) else '')
                       + f' (fitted: {lo:.3g} to {hi:.3g})')
    return out


def _rng_mm(rs):
    lo, hi = min(rs) * 1e3, max(rs) * 1e3
    return f'{lo:.4g} mm' if abs(hi - lo) < 1e-9 else f'{lo:.4g} to {hi:.4g} mm'
COOLING_CELLS = 40
COOLING_STEPS = 400


def wound_in_tension_pa(winding_tension_pa, thickness_m, load_per_width_n_m, traction_coefficient,
                        yield_stress_pa):
    """(tension, capped) with an ironing roll; capped just below yield (the allocation needs a
    mean below yield)."""
    t = winding_tension_pa + traction_coefficient * load_per_width_n_m / thickness_m
    cap = yield_stress_pa * (1 - 1e-6)
    return (min(t, cap), t >= cap)


def radial_conductivity_w_mk(thickness_m, gap_m, strip_conductivity_w_mk, gap_conductivity_w_mk):
    """Laps and gaps in series: ``k_r = (h + g)/(h/k_s + g/k_g)``."""
    h, g = thickness_m, gap_m
    return (h + g) / (h / strip_conductivity_w_mk + g / gap_conductivity_w_mk)


def axial_conductivity_w_mk(thickness_m, gap_m, strip_conductivity_w_mk):
    """Laps in parallel along the width: ``k_z = k_s*h/(h + g)``."""
    return strip_conductivity_w_mk * thickness_m / (thickness_m + gap_m)


def _tdma(a, b, c, d):
    return _thomas(a, b, c, d)


def _cool_1d(edges, area_of, volume_of, k, rho_c, htc, area_out, times, inner_adiabatic=True):
    """theta(x, t) of a 1-D body from theta = 1, adiabatic at the first edge, convection
    (htc) to theta = 0 at the last. Backward Euler, integrated segment by segment through the
    sorted requested times: segment k runs from the previous requested time (or 0) to requested
    time k in COOLING_STEPS equal steps, so a step ends exactly on every requested time and the
    profile at a time does not depend on which later times are requested (one requested time:
    COOLING_STEPS equal steps from 0 to it).
    Returns (cell centres, cell heat capacities, profile at each requested time, the hottest
    value after every step of every segment with its time, monotone in time and starting at
    (0, 1), the surface factor). The surface factor turns the last cell-centre value into the
    value AT the convective boundary with the same two resistances the scheme uses between
    them: ``theta_s = theta_cell*R_conv/(R_conv + R_cond)``, ``R_conv = 1/(h*A)``,
    ``R_cond = (edge - x_c)/(k*A)``, i.e. ``theta_s = theta_cell/(1 + h*(edge - x_c)/k)``.
    The first cell's centre lies half a cell from the adiabatic edge (zero gradient there), so
    its value equals the boundary value to second order in the cell size."""
    n = len(edges) - 1
    xc = [0.5 * (edges[i] + edges[i + 1]) for i in range(n)]
    vol = [volume_of(edges[i], edges[i + 1]) * rho_c for i in range(n)]
    cond = [k * area_of(edges[i + 1]) / (xc[i + 1] - xc[i]) for i in range(n - 1)]
    last = 1.0 / (1.0 / (htc * area_out) + (edges[-1] - xc[-1]) / (k * area_out))
    theta = [1.0] * n
    out, hottest = {}, [(0.0, 1.0)]
    t_start = 0.0
    for target in sorted(times):
        span = target - t_start
        if span <= 0:                   # a repeated time: the profile already reached
            out[target] = list(theta)
            continue
        dt = span / COOLING_STEPS
        for step in range(1, COOLING_STEPS + 1):
            a, b, c, d = [0.0] * n, [0.0] * n, [0.0] * n, [0.0] * n
            for i in range(n):
                b[i] = vol[i] / dt
                d[i] = vol[i] / dt * theta[i]
                if i > 0:
                    a[i] = -cond[i - 1]
                    b[i] += cond[i - 1]
                if i < n - 1:
                    c[i] = -cond[i]
                    b[i] += cond[i]
            b[-1] += last
            theta = _tdma(a, b, c, d)
            hottest.append((t_start + step * dt, max(theta)))
        out[target] = list(theta)
        t_start = target
    surface = 1.0 / (1.0 + htc * (edges[-1] - xc[-1]) / k)
    return xc, vol, out, hottest, surface


def coil_cooling(*, inner_radius_m, outer_radius_m, width_m, surface_htc_w_m2k, k_radial_w_mk,
                 k_axial_w_mk, rho_c_j_m3k, hold_times_s):
    """Cooling of a uniformly hot hollow cylinder (core side adiabatic; convection on the outer
    surface and both end faces) as the product of a radial and an axial 1-D solution (exact for a
    uniform start and these conditions [D, classical]): ``theta = theta_r*theta_z``."""
    ri, ro, w = inner_radius_m, outer_radius_m, width_m
    redges = [ri + (ro - ri) * i / COOLING_CELLS for i in range(COOLING_CELLS + 1)]
    zedges = [w / 2 * i / COOLING_CELLS for i in range(COOLING_CELLS + 1)]   # mid width -> face
    rx, rvol, rprof, rhot, rsurf = _cool_1d(redges, lambda r: 2 * math.pi * r,
                                     lambda a, b: math.pi * (b * b - a * a), k_radial_w_mk,
                                     rho_c_j_m3k, surface_htc_w_m2k, 2 * math.pi * ro, hold_times_s)
    zx, zvol, zprof, zhot, zsurf = _cool_1d(zedges, lambda z: 1.0, lambda a, b: b - a, k_axial_w_mk,
                                     rho_c_j_m3k, surface_htc_w_m2k, 1.0, hold_times_s)
    rows = []
    for t in sorted(hold_times_s):
        tr, tz = rprof[t], zprof[t]
        mean_r = sum(v * m for v, m in zip(tr, rvol)) / sum(rvol)
        mean_z = sum(v * m for v, m in zip(tz, zvol)) / sum(zvol)
        # boundary values: the outer surface (radially) and the end face (axially), each
        # reconstructed from its last cell through the boundary resistances; the mid width
        # and the core side are symmetry / adiabatic planes, where the first cell's value is
        # the boundary value to second order
        r_s, z_s = tr[-1] * rsurf, tz[-1] * zsurf
        rows.append({'time_s': t, 'hottest': max(tr) * max(tz),
                     'coldest': min(tr + [r_s]) * min(tz + [z_s]),
                     'mean': mean_r * mean_z,
                     'outer_surface_mid_width': r_s * tz[0],
                     'outer_surface_cell_centre_mid_width': tr[-1] * tz[0],
                     'theta_r': tr, 'theta_z': tz,
                     'theta_r_outer_surface': r_s, 'theta_z_end_face': z_s})
    hottest = [(t, a * b) for (t, a), (_, b) in zip(rhot, zhot)]
    v = math.pi * (ro * ro - ri * ri) * w
    area = 2 * math.pi * ro * w + 2 * math.pi * (ro * ro - ri * ri)
    scales = {'radial_s': (ro - ri) ** 2 * rho_c_j_m3k / k_radial_w_mk,
              'axial_s': (w / 2) ** 2 * rho_c_j_m3k / k_axial_w_mk,
              'lumped_s': rho_c_j_m3k * v / (surface_htc_w_m2k * area),
              'biot_radial': surface_htc_w_m2k * (ro - ri) / k_radial_w_mk,
              'biot_axial': surface_htc_w_m2k * (w / 2) / k_axial_w_mk}
    return {'radius_m': rx, 'z_from_mid_width_m': zx, 'rows': rows, 'hottest_history': hottest,
            'time_scales': scales,
            'surface_values': ('surface values are reconstructed at the boundary: the outer '
                               'surface and the end face from the last cell through the '
                               'boundary resistances (theta_cell/(1 + h*half cell/k)); the '
                               'hottest point (core side, mid width: adiabatic and symmetry '
                               'planes) is the first cell centre, equal to the boundary value '
                               'to second order; the coldest point (outer corner) is the '
                               'product of the two boundary values'),
            'method': (f'product of two 1-D solutions, backward Euler, {COOLING_CELLS} cells, '
                       f'{COOLING_STEPS} equal steps from each hold time to the next '
                       '(from 0 to the first)')}


def time_to_fall_below(history, theta_limit):
    """First time the hottest point falls below ``theta_limit`` (linear between steps), or
    None within the history."""
    if history[0][1] < theta_limit:
        return 0.0
    for (t0, a), (t1, b) in zip(history, history[1:]):
        if b < theta_limit <= a:
            return t0 + (a - theta_limit) / (a - b) * (t1 - t0)
    return None
