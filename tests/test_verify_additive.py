"""``docs/dev/gap-implementation/verify_additive.py``: a recorded exception is accepted only for the
file, the path and the two values it names (issue 88, SPEC29 amendment A7)."""
import importlib.util
import json
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / 'docs/dev/gap-implementation/verify_additive.py'
spec = importlib.util.spec_from_file_location('verify_additive', TOOL)
va = importlib.util.module_from_spec(spec)
spec.loader.exec_module(va)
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


if __name__ == '__main__':
    unittest.main()
