"""The browser job runs the modules of ``tests_browser`` in parts, each chosen by a file pattern
(``.github/workflows/browser-checks.yml``). Every module must match exactly one pattern: a module
that matches none would never run in CI, one that matches two would run twice."""
import fnmatch
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / '.github' / 'workflows' / 'browser-checks.yml'


def patterns():
    return re.findall(r"^\s+pattern: '([^']+)'\s*$", WORKFLOW.read_text(encoding='utf-8'), re.M)


class PartsOfTheBrowserJob(unittest.TestCase):
    def test_the_job_has_parts_and_uses_their_pattern(self):
        text = WORKFLOW.read_text(encoding='utf-8')
        self.assertGreaterEqual(len(patterns()), 2)
        self.assertEqual(len(patterns()), len(set(patterns())))
        self.assertIn("discover -s tests_browser -t . -p '${{ matrix.pattern }}'", text)
        self.assertIn('fail-fast: false', text)       # one part's failure must not hide another's

    def test_every_module_is_in_exactly_one_part(self):
        modules = sorted(p.name for p in (ROOT / 'tests_browser').glob('test_*.py'))
        self.assertGreater(len(modules), 20)
        for name in modules:
            with self.subTest(module=name):
                hits = [p for p in patterns() if fnmatch.fnmatchcase(name, p)]
                self.assertEqual(len(hits), 1, hits)

    def test_no_part_is_empty(self):
        modules = [p.name for p in (ROOT / 'tests_browser').glob('test_*.py')]
        for pattern in patterns():
            with self.subTest(pattern=pattern):
                self.assertTrue(fnmatch.filter(modules, pattern))


if __name__ == '__main__':
    unittest.main()
