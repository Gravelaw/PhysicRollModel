"""Bite-level helpers for the Phase 4 prototypes: nominal roll-gap solves through the engine's
own cache (band_diagnosis._BiteCache.state: one solve, no sensitivities), the engine's
speed-dependent friction law and the pass quantities of mill_limits. Private engine names are
used on purpose (a prototype); nothing here changes the repository."""
import copy, math
from physicroll import band_diagnosis as bd, band_process as bp, bite_tribology as bt
from physicroll import mill_limits as ml

KEYS = ('entry_thickness_m', 'exit_thickness_m', 'mean_flow_stress_pa', 'friction_coefficient',
        'entry_tension_pa', 'exit_tension_pa', 'exit_speed_m_s')


class Mill:
    def __init__(self, case):
        self.case = bd.validate_case(copy.deepcopy(case))
        self.cache = bd._BiteCache(self.case)
        self.p = self.case['pass']
        self.trib = self.case['tribology']
        self.mill_modulus = bd._stand(self.case).mill_modulus_n_m
        self.solves = 0

    def src(self, **ov):
        s = {k: self.p[k] for k in KEYS}
        s.update(ov)
        return s

    def bite_pass(self, s):
        return bd.BitePass(s['entry_thickness_m'], s['exit_thickness_m'], self.p['width_m'],
                           s.get('work_roll_radius_m', self.p['work_roll_radius_m']),
                           s['mean_flow_stress_pa'], s['friction_coefficient'],
                           s['entry_tension_pa'], s['exit_tension_pa'])

    def state(self, s, model=None):
        """Nominal state. model None = the engine's 'auto' rule on nominal solves: the sheet
        (Hitchcock) model when it accepts the pass, else the experimental mattress model.
        Returns the state dict; raises ValueError with both reasons when neither runs."""
        q = self.bite_pass(s)
        self.solves += 1
        if model is not None:
            return self.cache.state(q, model)
        try:
            return self.cache.state(q, 'hitchcock')
        except ValueError as exc:
            try:
                st = dict(self.cache.state(q, 'mattress'))
            except ValueError as exc2:
                raise ValueError(f'hitchcock: {exc}; mattress: {exc2}') from exc2
            st['hitchcock_rejection'] = str(exc)
            return st

    def quantities(self, s, st):
        case = self.case
        if 'work_roll_radius_m' in s:
            case = copy.deepcopy(case)
            case['pass']['work_roll_radius_m'] = s['work_roll_radius_m']
        q, flags = ml.pass_quantities(case, s, st, 1.0)
        return q, flags

    def closure(self, s, st, speed=None):
        """Placeholder friction closure at the pass (film, film ratio, friction): the engine's
        friction_at with the film inlet on the undeformed roll for a foil model."""
        foil = st.get('model') != 'hitchcock'
        ratio = 1.0 if foil else st['contact_radius_ratio']
        p_mean = st['force_n'] / (self.p['width_m'] * st['contact_length_m'])
        u = s['exit_speed_m_s'] if speed is None else speed
        radius = s.get('work_roll_radius_m', self.p['work_roll_radius_m'])
        return bp.friction_at(self.trib, s, radius, ratio, st['forward_slip_fraction'], u, p_mean)

    def heating(self, s, st, q):
        """Strip exit temperature with the entered heat share: dissipation = roll power + net
        tension power (the identity mill_limits.power_balance checks), through
        bite_tribology.pass_heating."""
        w = self.p['width_m']
        tension_power = (s['exit_tension_pa'] - s['entry_tension_pa']) * s['exit_thickness_m'] \
            * s['exit_speed_m_s'] * w
        # roll power with the roll gap's own slip: mill_limits.pass_quantities takes the roll
        # surface speed as the exit speed when the slip is 0.5 or more, which would step the
        # power (and this heat) up by the factor 1 + slip there
        radius = s.get('work_roll_radius_m', self.p['work_roll_radius_m'])
        p_roll = 2 * st['torque_per_work_roll_nm'] * (s['exit_speed_m_s'] / (1 + st['forward_slip_fraction'])) / radius
        total = (p_roll + tension_power) / w
        p_pl = 2 / math.sqrt(3) * s['mean_flow_stress_pa'] \
            * math.log(s['entry_thickness_m'] / s['exit_thickness_m']) \
            * s['exit_thickness_m'] * s['exit_speed_m_s']
        return bt.pass_heating(entry_thickness_m=s['entry_thickness_m'],
                               exit_thickness_m=s['exit_thickness_m'],
                               exit_speed_m_s=s['exit_speed_m_s'],
                               mean_flow_stress_pa=s['mean_flow_stress_pa'],
                               strip_heat_fraction=self.trib['strip_heat_fraction'],
                               entry_temperature_k=self.trib['strip_entry_temperature_k'],
                               friction_power_per_width_w_m=max(0.0, total - p_pl))


def secant(f, x0, x1, tol=1e-10, itmax=40):
    f0, f1 = f(x0), f(x1)
    for _ in range(itmax):
        if f1 == f0:
            break
        x2 = x1 - f1 * (x1 - x0) / (f1 - f0)
        if abs(x2 - x1) <= tol * abs(x1):
            return x2
        x0, f0, x1, f1 = x1, f1, x2, f(x2)
    return x1
