"""The release step: version 0.3.0rc1, its notes, packaging/release_info.py and the release jobs of
.github/workflows/windows-app.yml (read as text: the repository has no YAML parser).

Standard library only."""
import contextlib
import importlib.util
import io
from pathlib import Path
import re
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / '.github' / 'workflows' / 'windows-app.yml'


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


RI = load(ROOT / 'packaging' / 'release_info.py', 'release_info_under_test')
BI = load(ROOT / 'packaging' / 'build_info.py', 'build_info_for_release_test')


def jobs(text):
    """{job id: its lines} of the workflow's ``jobs:`` block."""
    body = text[text.index('\njobs:\n') + len('\njobs:\n'):]
    out, name = {}, None
    for line in body.splitlines():
        m = re.match(r'  ([A-Za-z0-9_-]+):\s*$', line)
        if m:
            name = m.group(1)
            out[name] = []
        elif name:
            out[name].append(line)
    return {k: '\n'.join(v) for k, v in out.items()}


def steps(job_text):
    """The steps of a job, each as its text, in order."""
    lines = job_text[job_text.index('    steps:\n'):].splitlines()[1:]
    out = []
    for line in lines:
        if line.startswith('      - '):
            out.append(line)
        elif out:
            out[-1] += '\n' + line
    return out


def run_scripts(text):
    """Every ``run:`` script of the workflow (one-line or block)."""
    out, lines = [], text.splitlines()
    for i, line in enumerate(lines):
        m = re.match(r'(\s*)(?:- )?run: ?(.*)$', line)
        if not m:
            continue
        if m.group(2) not in ('|', '>'):
            out.append(m.group(2))
            continue
        indent, block = len(m.group(1)), []
        for nxt in lines[i + 1:]:
            if nxt.strip() and len(nxt) - len(nxt.lstrip()) <= indent:
                break
            block.append(nxt)
        out.append('\n'.join(block))
    return out


class VersionAndNotesTest(unittest.TestCase):
    def test_the_version_is_one_this_project_releases(self):
        # canonical PEP 440, read the same way by the plain reader and by tomllib
        RI.parse(RI.pyproject_version())
        if sys.version_info >= (3, 11):
            import tomllib
            with open(ROOT / 'pyproject.toml', 'rb') as f:
                self.assertEqual(tomllib.load(f)['project']['version'], RI.pyproject_version())

    def test_the_version_has_its_notes(self):
        version = RI.pyproject_version()
        if '.dev' in version:
            self.skipTest('a development version between two releases needs no notes yet')
        notes = ROOT / 'docs' / 'releases' / f'{version}.md'
        self.assertTrue(notes.is_file(), notes)
        self.assertEqual(RI.notes_problems(version), [])
        text = notes.read_text(encoding='utf-8')
        self.assertIn(version, text)
        for word in ('TODO', 'TBD', 'FIXME', 'XXX', '<version>', '{{'):
            self.assertNotIn(word, text)

    def test_the_notes_say_what_an_installer_needs(self):
        version = RI.pyproject_version()
        if '.dev' in version:
            self.skipTest('a development version between two releases needs no notes yet')
        text = (ROOT / 'docs' / 'releases' / f'{version}.md').read_text(encoding='utf-8')
        info = RI.info(version)
        for want in (info['setup'] + '.exe', info['wheel'], 'SHA256SUMS.txt', 'More info',
                     'Run anyway', 'Python 3.10', 'pip install ' + info['wheel'],
                     'python -m physicroll.band_desktop', 'docs/limitations.md',
                     'compared with plant data'):
            self.assertIn(want, text)
        if 'rc' in version:
            self.assertIn('release candidate', text)

    def test_the_first_release_candidate_keeps_its_notes(self):
        # the notes of a published version stay in the repository
        self.assertEqual(RI.notes_problems('0.3.0rc1'), [])

    def test_notes_problems_finds_what_is_missing(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(RI.notes_problems('9.9.9', d), ['docs/releases/9.9.9.md is missing'])
            notes = Path(d) / 'docs' / 'releases' / '9.9.9.md'
            notes.parent.mkdir(parents=True)
            notes.write_text('Version 9.9.9. TODO: the downloads.\n', encoding='utf-8')
            self.assertEqual(len(RI.notes_problems('9.9.9', d)), 1)
            notes.write_text('The downloads.\n', encoding='utf-8')
            self.assertIn('does not name the version', RI.notes_problems('9.9.9', d)[0])
            notes.write_text('Version 9.9.9.\n', encoding='utf-8')
            self.assertEqual(RI.notes_problems('9.9.9', d), [])

    def test_info(self):
        self.assertEqual(RI.info('0.3.0rc1'), {
            'version': '0.3.0rc1', 'tag': 'v0.3.0rc1', 'notes': 'docs/releases/0.3.0rc1.md',
            'prerelease': 'true', 'title': 'Band Screening 0.3.0rc1',
            'wheel': 'physicroll-0.3.0rc1-py3-none-any.whl',
            'setup': 'band-screening-setup-0.3.0rc1'})
        self.assertEqual(RI.info('0.3.0')['prerelease'], 'false')


class PreReleaseRuleTest(unittest.TestCase):
    def test_pre_releases(self):
        for v in ('0.3.0.dev1', '0.3.0a1', '0.3.0b2', '0.3.0rc1', '0.3.0rc1.dev2', '1.0a0'):
            self.assertTrue(RI.is_prerelease(v), v)
        for v in ('0.3.0', '1.0', '0.3.0.post1', '2.10.3'):
            self.assertFalse(RI.is_prerelease(v), v)

    def test_only_canonical_versions(self):
        for v in ('0.3.0-rc1', '0.3.0RC1', 'v0.3.0', '0.3.0rc', '0.3.0+local', '0.3.0.alpha1',
                  ''):
            with self.assertRaises(ValueError, msg=v):
                RI.is_prerelease(v)

    def test_pep440_order(self):
        order = ['0.3.0.dev1', '0.3.0a1', '0.3.0b1', '0.3.0rc1.dev1', '0.3.0rc1', '0.3.0rc2',
                 '0.3.0', '0.3.0.post1', '0.3.1.dev1', '0.3.1', '0.10.0']
        self.assertEqual(sorted(order, key=RI.sort_key), order)
        self.assertEqual(RI.sort_key('0.3'), RI.sort_key('0.3.0'))

    def test_windows_file_version_of_dev_rc_and_final(self):
        """Four numbers, each 0..65535, never going backwards from dev to rc to final (equal:
        the installer and smoke S11 compare neither the file version nor AppVersion)."""
        seen = []
        for v in ('0.3.0.dev1', '0.3.0rc1', '0.3.0'):
            fv = BI.file_version(v)
            self.assertRegex(fv, r'^\d+\.\d+\.\d+\.\d+$')
            self.assertTrue(all(0 <= int(x) <= 65535 for x in fv.split('.')), fv)
            seen.append(tuple(int(x) for x in fv.split('.')))
        self.assertEqual(seen, sorted(seen))
        self.assertEqual(BI.file_version(RI.pyproject_version()), '0.3.0.0')
        # S11 installs "<version>+s11" over "<version>" and asks only that the uninstall entry's
        # version changes
        self.assertIn('"/DAppVersion=$env:APP_VERSION+s11"', WORKFLOW.read_text(encoding='utf-8'))


class CommandLineTest(unittest.TestCase):
    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = RI.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_the_tag_must_be_v_and_the_version(self):
        version = RI.pyproject_version()
        code, out, err = self.run_main('--tag', 'v' + version, '--check-notes')
        self.assertEqual((code, err), (0, ''))
        self.assertIn(f'tag=v{version}\n', out)
        self.assertIn('prerelease=true\n', out)
        code, out, err = self.run_main('--tag', 'v0.0.1')
        self.assertEqual(code, 1)
        self.assertIn('differs from the pyproject.toml version', err)

    def test_github_output_is_written_only_on_success(self):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / 'out.txt'
            self.assertEqual(self.run_main('--github-output', str(target))[0], 0)
            lines = target.read_text(encoding='utf-8').splitlines()
            self.assertIn('notes=docs/releases/' + RI.pyproject_version() + '.md', lines)
            target.unlink()
            self.assertEqual(self.run_main('--tag', 'v0', '--github-output', str(target))[0], 1)
            self.assertFalse(target.exists())


class WorkflowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = WORKFLOW.read_text(encoding='utf-8')
        cls.jobs = jobs(cls.text)

    def test_the_jobs(self):
        self.assertEqual(list(self.jobs), ['frozen-app', 'wheel', 'release', 'release-rehearsal'])
        # the Windows job runs on every event as before; the new ones never on a pull request
        # or a branch push
        self.assertNotIn('\n    if:', self.jobs['frozen-app'])
        self.assertIn("    if: github.event_name == 'workflow_dispatch' || (github.event_name == "
                      "'push' && github.ref_type == 'tag')\n", self.jobs['wheel'])
        self.assertIn("    if: github.event_name == 'push' && github.ref_type == 'tag'\n",
                      self.jobs['release'])
        self.assertIn("    if: github.event_name == 'workflow_dispatch'\n",
                      self.jobs['release-rehearsal'])
        for job in ('release', 'release-rehearsal'):
            self.assertIn('    needs: [frozen-app, wheel]\n', self.jobs[job])

    def test_triggers_unchanged(self):
        head = self.text[:self.text.index('\npermissions:')]
        self.assertIn('on:\n  pull_request:\n  push:\n    branches:\n      - main\n'
                      '      - dev/**\n      - claude/**\n', head)
        self.assertIn("    tags:\n      - 'v[0-9]*'\n", head)
        self.assertIn('  workflow_dispatch:\n', head)

    def test_only_the_release_job_can_write(self):
        self.assertIn('\npermissions:\n  contents: read\n\njobs:\n', self.text)
        self.assertEqual(self.text.count('contents: write'), 1)
        self.assertIn('    permissions:\n      contents: write\n      actions: read\n',
                      self.jobs['release'])
        self.assertIn('    permissions:\n      contents: read\n      actions: read\n',
                      self.jobs['release-rehearsal'])
        for job in ('frozen-app', 'wheel'):
            self.assertNotIn('permissions:', self.jobs[job])

    def test_checkouts_keep_no_credentials(self):
        self.assertEqual(self.text.count('uses: actions/checkout@v7'), 4)
        self.assertEqual(self.text.count('uses: actions/checkout@v7\n        with:\n'
                                         '          persist-credentials: false\n'), 4)

    def test_no_event_text_in_a_script(self):
        scripts = run_scripts(self.text)
        self.assertGreater(len(scripts), 20)
        for script in scripts:
            self.assertNotIn('${{', script)

    def test_the_wheel_job(self):
        wheel = self.jobs['wheel']
        self.assertIn('python packaging/release_info.py --github-output "$GITHUB_OUTPUT"', wheel)
        self.assertIn('python -m pip wheel --disable-pip-version-check --no-deps', wheel)
        self.assertIn('if [ "$found" != "$EXPECTED_WHEEL" ]; then', wheel)
        self.assertIn('python scripts/check_installed_wheel.py --wheel "$WHEEL_PATH"', wheel)
        self.assertIn('name: physicroll-wheel\n', wheel)
        self.assertIn("python-version: '3.12'", wheel)

    def test_the_release_job_guards_and_order(self):
        rel = self.jobs['release']
        st = steps(rel)
        index = {key: next(i for i, s in enumerate(st) if key in s) for key in (
            '--tag "$REF_NAME" --check-notes', 'merge-base --is-ancestor "$commit" origin/main',
            'grep -Fxq -- "$TAG"', 'gh run download "$GITHUB_RUN_ID"',
            'sha256sum -- "$SETUP_NAME.exe" "$WHEEL_NAME" > SHA256SUMS.txt',
            'args=(--draft --verify-tag', 'gh release upload', '"$draft" != true',
            'gh release edit "$TAG" --draft=false')}
        order = sorted(index, key=index.get)
        self.assertEqual(order, list(index))
        self.assertEqual(len(set(index.values())), len(index))
        # publishing is the last step, and the only one that turns the draft off
        self.assertEqual(index['gh release edit "$TAG" --draft=false'], len(st) - 1)
        self.assertEqual(rel.count('--draft=false'), 1)
        self.assertEqual(rel.count('gh release create'), 1)
        self.assertIn('args+=(--prerelease)', rel)
        self.assertIn('--notes-file "$NOTES"', rel)
        self.assertIn('fetch-depth: 0', rel)
        self.assertIn('GH_TOKEN: ${{ github.token }}', rel)
        self.assertIn('SETUP_NAME: ${{ needs.frozen-app.outputs.setup_name }}', rel)
        self.assertIn('WHEEL_NAME: ${{ needs.wheel.outputs.wheel_name }}', rel)

    def test_the_rehearsal_makes_no_release(self):
        reh = self.jobs['release-rehearsal']
        self.assertNotIn('gh release', reh)
        self.assertNotIn('gh api', reh)
        self.assertNotIn('contents: write', reh)
        self.assertIn('python packaging/release_info.py --check-notes', reh)
        self.assertIn('gh run download "$GITHUB_RUN_ID" -n "$SETUP_NAME"', reh)
        self.assertIn('gh run download "$GITHUB_RUN_ID" -n physicroll-wheel', reh)
        self.assertIn('sha256sum -- "$SETUP_NAME.exe" "$WHEEL_NAME" > SHA256SUMS.txt', reh)
        self.assertIn('name: release-rehearsal\n', reh)
        for word in ('title: $TITLE', 'pre-release: $PRERELEASE', "stat -c '  - %n: %s'"):
            self.assertIn(word, reh)

    def test_the_windows_job_hands_on_the_installer_name(self):
        win = self.jobs['frozen-app']
        self.assertIn('      setup_name: ${{ steps.build-info.outputs.setup_name }}\n', win)
        self.assertIn('"setup_name=band-screening-setup-$($info.version)" >> $env:GITHUB_OUTPUT',
                      win)
        self.assertIn('"setup_name=band-screening-setup-$($info.version)-$short" >> '
                      '$env:GITHUB_OUTPUT', win)


class ListedTest(unittest.TestCase):
    def test_listed_in_verify_tests(self):
        verify = (ROOT / 'docs' / 'dev' / 'gap-implementation' / 'verify_tests.sh').read_text(
            encoding='utf-8')
        self.assertIn('tests.test_release_step', verify)


if __name__ == '__main__':
    unittest.main()
