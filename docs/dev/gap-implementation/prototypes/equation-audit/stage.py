"""Run one bounded stage of the follow-up: python3.12 stage.py half | f105 [first|second]"""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import perturb2 as p2
p = json.load(open(p2.HERE + '/plan2.json'))
reps = sorted({(v['rep'], v['run']) for v in p.values()}, key=lambda t: (p2.RUNS.index(t[1]), t[0]))
what = sys.argv[1]
if what == 'half':
    jobs = [(r, '0.5', run) for r, run in reps if not p2.done(r, '0.5', run)]
else:
    jobs = [(r, '1.05', run) for r, run in reps if not p2.done(r, '1.05', run)
            and (p2.moved(p2.done(r, '2', run)) or p2.moved(p2.done(r, '0.5', run)))]
    if len(sys.argv) > 2:
        h = (len(jobs) + 1) // 2
        jobs = jobs[:h] if sys.argv[2] == 'first' else jobs[h:]
print('jobs', len(jobs), flush=True)
p2.launch(jobs, njobs=3)
print('done', flush=True)
