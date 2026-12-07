"""Browser tests of the band app's page (SPEC28 package 2 onwards).

What this folder is: tests that start the band app (``physicroll.band_app``) on a copy of fixture
runs made from the committed worked-example results (``fixtures.py``) and drive its page in a
headless Chromium through Playwright for Python, at a desktop size (1366 x 900) and a phone size
(390 x 844). They cover the front page, both ways in, the result pages, tables, charts, the runs
list, the connection, the data sheet and the installed app's own routes. A test fails on any
script error or refused request it did not declare. The CI job is
``.github/workflows/browser-checks.yml``; screenshots go to ``tests_browser/out`` (not committed).

How to run it, from the repository root::

    python -m unittest discover -s tests_browser -t . -v

The main suite (``python -m unittest discover -s tests``) never collects these tests.

What it needs: the test-only tools pinned in ``tests_browser/requirements.txt`` (Playwright for
Python and its dependencies; never a dependency of the package), and a Chromium: either
Playwright's own download (``python -m playwright install chromium``) or one named by the
environment variable ``BAND_BROWSER_EXECUTABLE``. No engine run and no network access are needed:
the runs are built from committed results. Without Playwright every test here is skipped. The
other settings are in ``tests_browser/base.py``.
"""
