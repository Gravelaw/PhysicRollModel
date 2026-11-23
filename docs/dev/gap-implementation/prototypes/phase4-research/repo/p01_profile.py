"""Profile one diagnose() of the mill-data case: which sections cost the time."""
import cProfile, pstats, io, sys
from physicroll import band_diagnosis as bd
REPO = '/home/user/PhysicRollModel'
case = bd.load_case(REPO + '/scenarios/band_diagnosis_mill_data.json')
pr = cProfile.Profile(); pr.enable(); bd.diagnose(case); pr.disable()
s = io.StringIO(); st = pstats.Stats(pr, stream=s).sort_stats('cumulative'); st.print_stats(70)
print(s.getvalue())
