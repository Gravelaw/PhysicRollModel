"""SPEC27 prototype: CPU cost of one nominal roll-gap solve under the machine's present load, to
scale the run times of r01 against the research's unloaded figures (P4R 4.1: about 0.03 s for
the foil (mattress) model and 0.07 s for the sheet model, p12_solve_timing.py).

usage: PYTHONPATH=/home/user/PhysicRollModel:. python3.12 -B t01_solve_cost.py
"""
import os
import time

import rc_common as rc

OUT = os.path.join(rc.HERE, 't01_solve_cost')
log = rc.Tee(OUT + '.out')


def main():
    eff = rc.effective(rc.load('band_diagnosis_mill_data.json'))
    base = {'mean_flow_stress_pa': 175e6, 'friction_coefficient': 0.03,
            'entry_tension_pa': 35e6, 'exit_tension_pa': 40e6, 'exit_speed_m_s': 13.0}
    out = {}
    for name, h0, h1, model in (('sheet S1 260->135', 260e-6, 135e-6, 'hitchcock'),
                                ('foil F1 50->30', 50e-6, 30e-6, 'mattress'),
                                ('foil F2 30->18', 30e-6, 18e-6, 'mattress')):
        times = []
        for k in range(8):
            n = rc.Nominal(eff)          # a fresh cache: every call solves
            src = dict(base, entry_thickness_m=h0, exit_thickness_m=h1 * (1 + 1e-4 * k))
            t, w = time.process_time(), time.time()
            n.cache.state(rc.bproc.bite_pass(eff, src), model)
            times.append((time.process_time() - t, time.time() - w))
        cpu = sorted(x[0] for x in times)[len(times) // 2]
        wall = sorted(x[1] for x in times)[len(times) // 2]
        out[name] = {'median_cpu_s': cpu, 'median_wall_s': wall}
        log(f'{name:20s} {model:10s} median CPU {cpu*1e3:6.1f} ms, wall {wall*1e3:6.1f} ms '
            f'(8 solves; four cores busy with another batch)')
    rc.dump(OUT + '.json', out)


if __name__ == '__main__':
    main()
