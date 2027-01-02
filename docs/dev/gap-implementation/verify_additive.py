"""Check that the working-tree artifacts differ from HEAD only by additions.

For every artifacts/band_diagnosis/*.result.json: every path present at HEAD must still hold the
same value; a list may gain elements (the old list must be a subsequence of the new one); new
dict keys are counted. Moved hypothesis scores, order or standings are printed; they pass only when
every changed place of them is a recorded exception.
Run from the repository root.

A change that the owner allowed is a recorded exception (SPEC29, amendments): it is accepted only
where ``recorded_exceptions.json`` beside this file names the file, the path, and the digest of the
value before and after. Any other change, also to the same path, is NOT ADDITIVE.
"""
import glob
import hashlib
import json
import subprocess
import sys
from pathlib import Path

EXCEPTIONS = Path(__file__).with_name('recorded_exceptions.json')


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()[:16]


def recorded_blocks():
    """The recorded exceptions, one {file: {path: [before, after]}} per block: ``files`` (the
    fifth), ``sixth``, ``seventh``, ``eighth``, ``ninth``, ``tenth``, ``eleventh`` (the double
    pass's, SPEC29 A13) and ``twelfth``. A path in more than one
    changed each time, so each block names its own two digests. The path '' stands for the whole
    file: an example whose inputs changed (tenth) or whose passes did (the recipe's, twelfth)."""
    data = json.loads(EXCEPTIONS.read_text(encoding='utf-8'))
    return [data['files'], data['sixth'], data['seventh'], data['eighth'], data['ninth'],
            data['tenth'], data['eleventh'], data['twelfth']]


def not_recorded(name, values, recorded):
    """The changed or removed paths of ``values`` ({path: (before, after)}, a removed key without
    an after) that no recorded exception names with both digests (null for a removed key)."""
    allowed = recorded.get(name, {})
    return [p for p, v in values.items()
            if allowed.get(p) != [digest(v[0]), digest(v[1]) if len(v) > 1 else None]]


def sub(old, new):
    it = iter(new)
    return all(any(same(o, n) for n in it) for o in old)


def same(a, b):
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def walk(old, new, path, out):
    if isinstance(old, dict) and isinstance(new, dict):
        for k in old:
            if k not in new:
                out['removed'][path + '.' + k] = (old[k],)
            else:
                walk(old[k], new[k], path + '.' + k, out)
        out['added'] += [path + '.' + k for k in new if k not in old]
    elif isinstance(old, list) and isinstance(new, list):
        if len(old) == len(new):
            for i, (o, n) in enumerate(zip(old, new)):
                walk(o, n, f'{path}[{i}]', out)
        elif sub(old, new):
            out['list_grew'].append(f'{path} (+{len(new) - len(old)})')
        else:
            out['changed'][path + ' (list)'] = (old, new)
    elif not same(old, new):
        out['changed'][path] = (old, new)


def main():
    bad = False
    blocks = recorded_blocks()
    for p in sorted(glob.glob('artifacts/band_diagnosis/*.result.json')):
        r = subprocess.run(['git', 'show', 'HEAD:' + p], capture_output=True, text=True)
        if r.returncode:
            print(p, 'NEW FILE')
            continue
        old, new = json.loads(r.stdout), json.load(open(p))
        out = {'added': [], 'removed': {}, 'changed': {}, 'list_grew': []}
        walk(old, new, '', out)
        hyp = lambda x: [(h['id'], h['score'], h.get('standing')) for h in x.get('hypotheses', [])]
        moved = hyp(old) != hyp(new)
        name = p.split('/')[-1]
        if any(recorded.get(name, {}).get('') == [digest(old), digest(new)]
               for recorded in blocks):
            print(f'{name}: computed from other inputs, the whole file a recorded exception')
            continue
        n = len(out['changed']) + len(out['removed'])
        for k in ('changed', 'removed'):
            for recorded in blocks:
                out[k] = {x: out[k][x] for x in not_recorded(name, out[k], recorded)}
        n -= len(out['changed']) + len(out['removed'])
        if n:
            print(f"{name}: {n} changed or removed, each a recorded exception")
        print(f"{p.split('/')[-1]}: added {len(out['added'])}, lists grown {len(out['list_grew'])}, "
              f"changed {len(out['changed'])}, removed {len(out['removed'])}, "
              f"hypotheses {'MOVED' if moved else 'same'}")
        for k in ('changed', 'removed'):
            for x in list(out[k])[:12]:
                print('   ', k, x)
        if '-v' in sys.argv:
            for x in out['added'] + out['list_grew']:
                print('    +', x)
        # a move shows as changed places, judged above; only a hypothesis put in or taken out does not
        listed = len(old.get('hypotheses', [])) == len(new.get('hypotheses', []))
        bad = bad or out['changed'] or out['removed'] or (moved and not listed)
    print('RESULT:', 'NOT ADDITIVE' if bad else 'additive only')


if __name__ == '__main__':
    main()
