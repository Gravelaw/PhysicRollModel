"""Why the sheet passes of the route have no roll stack / thermal crown in a sub-case."""
import copy, sys, json
import p4common as pc
from physicroll import band_diagnosis as bd
c = pc.base_case('S1', (), quick=True)
r = bd.diagnose(copy.deepcopy(c))
w = r['width']
print('width status', w.get('status'), w.get('not_supplied'))
for k in ('thermal_steady', 'roll_stack', 'coil_temperature', 'troughs', 'shape_chain'):
    v = w.get(k)
    print(k, (v.get('status'), v.get('reason') or v.get('error')) if isinstance(v, dict) else type(v))
print(r['width'].get('failures'))
print(r['process'].get('heating', {}).get('operating', {}).get('rejected'))
