"""The built page equals its sources (SPEC28 package 2).

``physicroll/band_app_assets.py`` is written by
``docs/dev/gap-implementation/app-page-sources/build.py`` and never edited by hand (its
``PAGE_TEMPLATE`` head excepted). These tests join the sources exactly as ``build.py`` joins them
(the ``0*.js`` files in name order, then ``app.css``) and compare, without running Node, so a
source changed without a rebuild, or a hand edit of the built file, fails in the main suite.
"""
from pathlib import Path
import unittest

from physicroll import band_app_assets

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / 'docs' / 'dev' / 'gap-implementation' / 'app-page-sources'
BUILT = ROOT / 'physicroll' / 'band_app_assets.py'


def joined_js():
    names = sorted(p.name for p in SOURCES.glob('0*.js'))
    return ''.join((SOURCES / n).read_text(encoding='utf-8') for n in names)


def joined_css():
    return (SOURCES / 'app.css').read_text(encoding='utf-8')


class BuiltPageEqualsSources(unittest.TestCase):

    def test_sources_present(self):
        names = sorted(p.name for p in SOURCES.glob('0*.js'))
        self.assertEqual(names[0], '01_core.js')       # build.py: the function opens here
        self.assertEqual(names[-1], '07_events.js')    # and closes here (rule R6)
        self.assertTrue((SOURCES / 'build.py').is_file())

    def test_app_js_equals_joined_sources(self):
        self.assertTrue(band_app_assets.APP_JS == joined_js(),
                        'APP_JS differs from the joined 0*.js sources: run '
                        'python docs/dev/gap-implementation/app-page-sources/build.py')

    def test_app_css_equals_source(self):
        self.assertTrue(band_app_assets.APP_CSS == joined_css(),
                        'APP_CSS differs from app.css: run '
                        'python docs/dev/gap-implementation/app-page-sources/build.py')

    def test_built_file_is_what_build_py_writes(self):
        """The text from ``APP_CSS = `` on is exactly what ``build.py`` writes (so nothing is
        added after the two constants by hand); the head above it is kept as it is."""
        text = BUILT.read_text(encoding='utf-8')
        head = text[:text.index('APP_CSS = ')]
        expected = (head + "APP_CSS = r'''" + joined_css() + "'''\n\nAPP_JS = r'''"
                    + joined_js() + "'''\n")
        self.assertTrue(text == expected, 'physicroll/band_app_assets.py is not what build.py '
                                          'makes from the sources')
        self.assertIn('PAGE_TEMPLATE = ', head)


if __name__ == '__main__':
    unittest.main()
