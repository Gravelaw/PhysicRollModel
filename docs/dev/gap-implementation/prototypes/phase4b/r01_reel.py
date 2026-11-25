"""Phase 4b planner prototype r01: reel torque and tension budget through the ramps, mill-data
passes F1 and F2, with the reels of the Phase 4 research (assumed: motor 50 kg m2 at the motor
shaft, gear ratio 1, cores 0.15 m, entry coil 0.5 m, exit coil 0.45 m) and the inertia formula of
mill_dynamics. Frames: torque at the REEL shaft (N m), positive in the strip's direction of
travel for the rewind and against it for the unwind (braking); strip acceleration of the exit
strip a, entry strip a*h/H. usage: PYTHONPATH=<worktree> python3 r01_reel.py"""
import math
from physicroll import mill_dynamics as md
RHO, B, CORE, JM, N = 2700.0, 1.2, 0.15, 50.0, 1.0
PASSES = {'F1': (50e-6, 30e-6, 13.0, 35e6, 40e6), 'F2': (30e-6, 18e-6, 10.0, 38e6, 42e6)}
RANGE = {'entry': (1125.0, 4355.0), 'exit': (1875.0, 2485.0)}     # mill_limits (synthetic, P3-M1 VP)
EL = {'entry': -0.06, 'exit': -0.11}   # gauge elasticities to tension, F1 (P4R Part 3); per pass in the package
U_TH = 0.3
for name, (H, h, u, se, sx) in PASSES.items():
    Fe, Fx = se * B * H, sx * B * h
    print(f'{name}: tensions {Fe:.0f} N entry, {Fx:.0f} N exit (reel ranges {RANGE["entry"]}, {RANGE["exit"]})')
    for a_lab, a in (('0.5 m/s2', 0.5), ('75 s ramp', (u - U_TH) / 75.0)):
        for side, R, F, acc in (('entry', 0.5, Fe, a * h / H), ('entry', CORE + 0.0025, Fe, a * h / H),
                                ('exit', 0.45, Fx, a), ('exit', CORE, Fx, a)):
            J_motor_frame = md.reel_inertia_kg_m2(JM, RHO, B, R, CORE, N) if R > CORE else JM
            J = J_motor_frame * N ** 2                      # reel shaft
            M_tension = F * R
            M_inertia = J * acc / R
            dF = M_inertia / R                              # e = 1: no compensation
            w = u * (h / H if side == 'entry' else 1.0) / R
            P = (M_tension + M_inertia) * w
            share = dF / F
            dgauge = abs(EL[side]) * share
            print(f'   {a_lab:9s} {side:5s} R {R:.4f} m J {J:7.1f} kg m2: tension torque {M_tension:7.1f} N m, inertia torque {M_inertia:7.1f} N m'
                  f' -> uncompensated tension error {dF:6.0f} N ({100*share:5.1f} %), gauge {100*dgauge:4.2f} % (F1 elasticity);'
                  f' with the listed +-3 %: gauge {100*abs(EL[side])*0.03:4.2f} %; reel speed {w:6.1f} rad/s, power {P/1e3:5.2f} kW;'
                  f' lowest tension holdable (error = tension, e=1): {dF:5.0f} N')
