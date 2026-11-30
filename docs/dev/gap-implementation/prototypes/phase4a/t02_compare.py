"""Fast path against full path: every leaf present in both results, compared exactly; sections a
path skipped are listed, not compared. usage: python3 -B t02_compare.py <case> <mode>"""
import json, sys
case, mode = sys.argv[1], sys.argv[2]
a = json.load(open(f'out/{case}_full.json'))
b = json.load(open(f'out/{case}_{mode}.json'))
SKIP = {'signatures', 'hypotheses', 'leading_hypotheses', 'family_summary', 'strip_map',
        'recommended_next_measurements', 'time_simulation', 'forced_response', 'levers',
        'bite_derivations', 'flags', 'limitations', 'product_check'}
diffs, same, missing = [], 0, []

def walk(x, y, path):
    global same
    if isinstance(x, dict) and isinstance(y, dict):
        if y.get('status') == 'SKIPPED' or y.get('skipped'):
            missing.append(path); return
        for k in x:
            if k in y:
                walk(x[k], y[k], f'{path}.{k}')
            else:
                missing.append(f'{path}.{k}')
        return
    if isinstance(x, list) and isinstance(y, list) and len(x) == len(y):
        for i, (p, q) in enumerate(zip(x, y)):
            walk(p, q, f'{path}[{i}]')
        return
    if x == y:
        same += 1
    else:
        diffs.append((path, str(x)[:80], str(y)[:80]))

for k in a:
    if k in SKIP or k not in b:
        continue
    walk(a[k], b[k], k)
print('equal leaves', same, 'different', len(diffs), 'not in both', len(missing))
for d in diffs[:40]:
    print('DIFF', d)
print('first missing:', missing[:25])
