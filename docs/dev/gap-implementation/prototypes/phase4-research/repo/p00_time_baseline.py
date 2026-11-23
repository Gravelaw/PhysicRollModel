"""Time one full diagnose() of the mill-data case and compare with the committed result."""
import json, time, sys
from physicroll import band_diagnosis as bd
REPO = '/home/user/PhysicRollModel'
case = bd.load_case(REPO + '/scenarios/band_diagnosis_mill_data.json')
t = time.time()
res = bd.diagnose(case)
dt = time.time() - t
out = json.loads(bd.result_json(res))
ref = json.load(open(REPO + '/artifacts/band_diagnosis/mill-data-demo.result.json'))
print('diagnose() wall time s', round(dt, 1))
print('force N', out['bite']['separating_force_n'], ref['bite']['separating_force_n'])
print('same result as committed artifact:', out == ref)
json.dump(out, open(sys.argv[1], 'w'))
