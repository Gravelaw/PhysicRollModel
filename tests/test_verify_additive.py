"""``docs/dev/gap-implementation/verify_additive.py``: a recorded exception is accepted only for the
file, the path and the two values it names (issue 88, SPEC29 amendments A7 to A13)."""
import importlib.util
import json
import unittest
from pathlib import Path

from tests import before_a12

TOOL = Path(__file__).resolve().parents[1] / 'docs/dev/gap-implementation/verify_additive.py'
spec = importlib.util.spec_from_file_location('verify_additive', TOOL)
va = importlib.util.module_from_spec(spec)
spec.loader.exec_module(va)
ARTIFACTS = Path(__file__).resolve().parents[1] / 'artifacts' / 'band_diagnosis'


def at(value, path):
    """The value at a path of ``walk``. A key may hold dots (a pass label), so the keys that are
    there are tried, the longest first."""
    if not path:
        return value
    if path[0] == '[':
        i, rest = path[1:].split(']', 1)
        return at(value[int(i)], rest)
    for k in sorted(value, key=len, reverse=True):
        rest = path[1 + len(k):]
        if path[1:].startswith(k) and rest[:1] in ('', '.', '['):
            return at(value[k], rest)
    raise KeyError(path)


def changed_again(name, path, after, later):
    """True when a later block changed the place once more: it starts from ``after`` there, or it
    changed a whole list or object that holds the place."""
    for block in later:
        paths = block.get(name, {})
        if '' in paths:                 # the whole file, computed from other inputs
            return True
        if path in paths:
            return paths[path][0] == after
        if any(path.startswith((p.removesuffix(' (list)') + '[', p + '.')) for p in paths
               if p.endswith(' (list)') or paths[p][1] is None):
            return True
    return False


def recorded_result(name, later):
    """(result, later blocks) to compare the places of a block with: an example the tenth block
    names as a whole (other inputs, SPEC29 A12) is read as it was before, with the blocks before
    that one."""
    for i, block in enumerate(later):
        if '' in block.get(name, {}) and (before_a12.RESULTS / f'{name}.gz').exists():
            return before_a12.result(name.removesuffix('.result.json')), later[:i]
    return json.loads((ARTIFACTS / name).read_text(encoding='utf-8')), later


OLD = {'rows': [{'id': 'a', 'status': 'x'}, {'id': 'b', 'status': 'x'}]}
NEW = {'rows': [{'id': 'a', 'status': 'y'}, {'id': 'b', 'status': 'x'}]}
PATH = '.rows[0].status'
RECORD = {'one.json': {PATH: [va.digest('x'), va.digest('y')]}}


class RecordedExceptions(unittest.TestCase):
    def left(self, name='one.json', new=NEW, record=RECORD):
        out = {'added': [], 'removed': {}, 'changed': {}, 'list_grew': []}
        va.walk(OLD, new, '', out)
        return va.not_recorded(name, {**out['changed'], **out['removed']}, record)

    def test_the_recorded_change_is_accepted(self):
        self.assertEqual(self.left(), [])

    def test_anything_else_is_not(self):
        self.assertEqual(self.left(record={}), [PATH])
        self.assertEqual(self.left(name='two.json'), [PATH])
        other = {'rows': [{'id': 'a', 'status': 'z'}, {'id': 'b', 'status': 'x'}]}
        self.assertEqual(self.left(new=other), [PATH])              # another value there
        more = {'rows': [{'id': 'a', 'status': 'y'}, {'id': 'b', 'status': 'y'}]}
        self.assertEqual(self.left(new=more), ['.rows[1].status'])  # another place

    def test_a_removed_key(self):
        new = {'rows': [{'id': 'a'}, {'id': 'b', 'status': 'x'}]}
        gone = {'one.json': {PATH: [va.digest('x'), None]}}
        self.assertEqual(self.left(new=new, record=gone), [])
        self.assertEqual(self.left(new=new), [PATH])
        self.assertEqual(self.left(record=gone), [PATH])

    def test_the_file_names_worked_examples_only(self):
        files = json.loads(va.EXCEPTIONS.read_text(encoding='utf-8'))['files']
        self.assertEqual(set(files), {f'{n}-demo.result.json' for n in (
            'setup-check', 'setup-check-forces', 'along-coil', 'recipe', 'machine-today')})

    def test_the_sixth_names_the_eleven_worked_examples(self):
        fifth, sixth, seventh, eighth, ninth, tenth, *more = va.recorded_blocks()
        self.assertEqual(set(sixth), {f'{n}-demo.result.json' for n in (
            'battery-foil', 'lengthwise-bands', 'thin-gauge-chatter', 'bearing-order', 'mill-data',
            'realistic-header', 'setup-check', 'along-coil', 'setup-check-forces', 'recipe',
            'machine-today')})
        # a value the seventh changed as a whole (a list whose elements moved, a window gone)
        moved = {n: [p.removesuffix(' (list)') for p in x] for n, x in seventh.items()}
        twice = under = 0
        for name, paths in sixth.items():
            committed, later = recorded_result(name, [eighth, ninth, tenth, *more])
            for path, (before, after) in paths.items():
                self.assertNotEqual(before, after)
                again = seventh.get(name, {}).get(path)
                if again:                                            # changed once more
                    self.assertEqual(again[0], after, path)
                elif any(path.startswith((p + '[', p + '.')) for p in moved.get(name, ())):
                    under += 1
                    self.assertIn('.setup_check.recipe.', path)
                elif changed_again(name, path, after, later):
                    self.assertRegex(path, r'^\.(?:hypotheses\[|screens\.herringbone\.|recommended_next|'
                                           r'setup_check\.(?:passes\[|output_energy\.limitations))')
                else:
                    value = at(committed, path)
                    self.assertIsInstance(value, str, path)          # words only
                    self.assertEqual(va.digest(value), after, path)
                if path in fifth.get(name, {}):                      # changed a second time
                    twice += 1
                    self.assertEqual(fifth[name][path][1], before, path)
        self.assertGreater(twice, 0)
        self.assertEqual(under, 39)

    def test_the_tenth_names_a_whole_file_only_where_the_inputs_changed(self):
        tenth, *later = va.recorded_blocks()[5:]
        whole = {n for n, paths in tenth.items() if '' in paths}
        self.assertEqual(whole, {f'{n}-demo.result.json' for n in (
            'battery-foil', 'mill-data', 'realistic-header', 'setup-check', 'setup-check-forces',
            'along-coil', 'recipe', 'machine-today')} | {'product-survey.result.json'})
        for name, paths in tenth.items():
            committed = json.loads((ARTIFACTS / name).read_text(encoding='utf-8'))
            if name in whole:
                self.assertEqual(list(paths), [''], name)            # nothing beside it
            for path, (before, after) in paths.items():
                self.assertNotEqual(before, after)
                if any(name in b if path == '' else changed_again(name, path, after, [b])
                       for b in later):
                    continue                                         # changed once more
                self.assertEqual(va.digest(at(committed, path.removesuffix(' (list)'))), after,
                                 (name, path))

    def test_the_eleventh_names_the_double_pass_estimates_of_the_survey(self):
        eleventh = va.recorded_blocks()[6]
        self.assertEqual(set(eleventh), {'product-survey.result.json'})
        for name, paths in eleventh.items():
            committed = json.loads((ARTIFACTS / name).read_text(encoding='utf-8'))
            for path, (before, after) in paths.items():
                self.assertNotEqual(before, after)
                self.assertRegex(path, r'^\.rows\[\d+\]\.one_strip_estimate\.')
                self.assertEqual(va.digest(at(committed, path.removesuffix(' (list)'))), after,
                                 (name, path))

    def test_the_twelfth_is_the_exit_temperature_limits(self):
        """SPEC29 A14: the recipe example is another proposal; the other examples changed only in
        the limit of the passes before the last, never in a temperature."""
        tenth, *_, twelfth = va.recorded_blocks()[5:]
        recipe = 'recipe-demo.result.json'
        self.assertEqual({n for n, paths in twelfth.items() if '' in paths}, {recipe})
        self.assertEqual(twelfth[recipe][''][0], tenth[recipe][''][1])
        for name, paths in twelfth.items():
            committed = json.loads((ARTIFACTS / name).read_text(encoding='utf-8'))
            for path, (before, after) in paths.items():
                self.assertEqual(va.digest(at(committed, path.removesuffix(' (list)'))), after,
                                 (name, path))
                if name != recipe:
                    self.assertRegex(path, r'^\.thermal_check\.strip_exit_temperatures\[[^\]]+\]\.'
                                           r'(?:basis|note|published_high|sources \(list\)|verdict)$')


if __name__ == '__main__':
    unittest.main()
