"""Package 4 measurement: every pass of the five-pass route (S1, S2, S3, F1, F2 of the mill-data
scenario, healthy base case of p4common) computed as the case pass of its own sub-case (schedule
empty), on the lean path of t01 (diagnosis-only sections, levers, speed-consistent scan and kiss
onsets skipped). Prints run time per pass and the per-pass values a set-up table needs.
usage: python3 -B t03_perpass.py [lean|fast]"""
import copy, json, sys, time
sys.argv = [sys.argv[0], 'route5', sys.argv[1] if len(sys.argv) > 1 else 'lean']
import t01_fastpath as T            # applies the stubs of the chosen mode (runs route5 once)
import p4common as pc
from physicroll import band_diagnosis as bd

NOLF = 'nolf' in sys.argv[0:] or True
rows = {}
tot = 0.0
for lab in ('S1', 'S2', 'S3', 'F1', 'F2'):
    c = pc.base_case(lab, (), quick=True)
    if NOLF:
        c['width_model']['lateral_flow'] = None   # works round the KeyError of t05
    t = time.time()
    r = bd.diagnose(copy.deepcopy(c))
    dt = time.time() - t
    tot += dt
    g = pc.getp
    o = {'s': round(dt, 2), 'bite': g(r, 'bite.source'), 'force_kN': (g(r, 'bite.separating_force_n') or 0) / 1e3}
    for lev in ('pointwise', 'kernel'):
        b = g(r, f'width.roll_stack.levels.{lev}.base') or {}
        o[lev] = {'kiss_kN': (b.get('kiss_force_n') or 0) / 1e3, 'crown_um': (b.get('crown_25_mm_m') or 0) * 1e6,
                  'bend_flat_kN': (g(r, f'width.roll_stack.levels.{lev}.bending_for_flat_low_order.bending_n_per_chock') or 0) / 1e3,
                  'bend_status': g(r, f'width.roll_stack.levels.{lev}.bending_for_flat_low_order.status'),
                  'edge': g(r, f'width.roll_stack.levels.{lev}.edge_tension.status')}
    o['stack_status'] = g(r, 'width.roll_stack.status')
    o['coil_wind_K'] = g(r, 'width.coil_temperature.winding_temperature_k')
    o['coil_status'] = g(r, 'width.coil_temperature.status')
    o['thermal_crown_um'] = (g(r, 'width.thermal_steady.thermal_crown_m') or 0) * 1e6
    o['troughs_exit'] = g(r, 'width.troughs.exit.status')
    rows[lab] = o
    print(lab, json.dumps(o), flush=True)
print('total per-pass s', round(tot, 1))
