"""Phase 4b planner prototype c01: one set-up-like run of the base case (p4common, case pass F2
or F1) through diagnose(), capturing the arguments the engine passes to the roll stack section
(case, w, sp, steady, wc, bite), the case-pass bite heat and heat fraction; pickled for c02.
usage: P4B_REPO=<worktree> PYTHONPATH=<worktree>:. python3 c01_capture.py F2"""
import pickle, sys, time, copy
from p4common import base_case
from physicroll import band_width as bw, band_diagnosis as bd
CP = sys.argv[1] if len(sys.argv) > 1 else 'F2'
case = base_case(CP, ())
cap = {}
orig = bw.roll_stack_section
def spy(case_, w, sp, steady, wc, bite):
    cap.update(case=copy.deepcopy(case_), w=copy.deepcopy(w), sp=copy.deepcopy(sp),
               steady=copy.deepcopy(steady), wc=copy.deepcopy(wc), bite=bite)
    return orig(case_, w, sp, steady, wc, bite)
bw.roll_stack_section = spy
t = time.time()
res = bd.diagnose(copy.deepcopy(case))
cap['seconds'] = time.time() - t
wd = res['width']
cap['thermal_steady_keys'] = sorted((wd.get('thermal_steady') or {}).keys())
ts = wd['inputs_used']
for k in ('bite_heat_per_width_w_m', 'roll_heat_fraction_per_roll', 'heat_basis', 'thermal_crown_m'):
    cap[k] = ts.get(k)
cap['case_heat'] = {k: v for k, v in (res.get('thermal_check') or {}).items() if 'heat' in k}
lv = wd['roll_stack']['levels']
cap['stack_summary'] = {n: {'kiss': (lv[n].get('base') or {}).get('kiss_force_n'),
                            'bend': (lv[n].get('bending_for_flat_low_order') or {}).get('bending_n_per_chock')}
                        for n in lv}
cap['mill_limits'] = res.get('mill_limits', {}).get('passes')
print('diagnose', round(cap['seconds'], 1), 's', cap['stack_summary'], 'heat', cap.get('bite_heat_per_width_w_m'), cap.get('roll_heat_fraction_per_roll'), cap['thermal_steady_keys'][:40])
pickle.dump(cap, open(f'c01_{CP}.pkl', 'wb'))
