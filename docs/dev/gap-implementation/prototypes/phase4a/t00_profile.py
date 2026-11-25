"""Time and profile one full diagnose() of a scenario (default: the mill-data scenario).
usage: python3 -B t00_profile.py <scenario.json> <tag>"""
import cProfile, pstats, io, sys, time, json
from physicroll import band_diagnosis as bd
REPO = '/home/user/PhysicRollModel'
scen = sys.argv[1] if len(sys.argv) > 1 else REPO + '/scenarios/band_diagnosis_mill_data.json'
tag = sys.argv[2] if len(sys.argv) > 2 else 'mill'
case = bd.load_case(scen)
t = time.time(); bd.diagnose(case); dt = time.time() - t
print('plain wall s', round(dt, 2))
case = bd.load_case(scen)
pr = cProfile.Profile(); pr.enable(); bd.diagnose(case); pr.disable()
s = io.StringIO(); st = pstats.Stats(pr, stream=s).sort_stats('cumulative'); st.print_stats(90)
print(s.getvalue())
