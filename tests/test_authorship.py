"""The author's credit and the origin mark travel with the software (NOTICE, the package data, the
citation file, the page's head, docs/authorship.md) and agree with each other."""
from html.parser import HTMLParser
from pathlib import Path
import re
import unittest

from physicroll import app_name
from physicroll import band_app_assets as assets

ROOT = Path(__file__).resolve().parents[1]
EMAIL = re.compile(r'[\w.+-]+@[\w-]+(\.[\w-]+)+')


def read(name):
    return (ROOT / name).read_text(encoding='utf-8')


def field(text, name):
    """The value of a one-line ``name: value`` of the citation file, without quotes."""
    found = re.findall(rf'(?m)^[ -]*{re.escape(name)}: *"?([^"\n]*)"?$', text)
    if len(found) != 1:
        raise AssertionError(f'{name}: {found}')
    return found[0]


class Head(HTMLParser):
    """The ``meta`` names of the page's head, and the text a person sees in the body."""

    def __init__(self, page):
        super().__init__()
        self.meta, self.in_head, self.body = {}, False, []
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        if tag == 'head':
            self.in_head = True
        a = dict(attrs)
        if tag == 'meta' and self.in_head and 'name' in a:
            self.meta.setdefault(a['name'], []).append(a['content'])

    def handle_endtag(self, tag):
        if tag == 'head':
            self.in_head = False

    def handle_data(self, data):
        if not self.in_head:
            self.body.append(data)


class AuthorshipTests(unittest.TestCase):
    def setUp(self):
        self.project = read('pyproject.toml')
        self.version = re.search(r'(?m)^version = "([^"]+)"$', self.project).group(1)

    def test_constants(self):
        self.assertEqual(app_name.AUTHOR, 'Akshay Jain / Gravelaw')
        self.assertEqual(app_name.ORIGIN, 'https://github.com/Gravelaw/PhysicRollModel')
        self.assertRegex(app_name.ORIGIN_MARK, r'\Aphysicroll-origin-[0-9a-f]{32}\Z')

    def test_notice(self):
        notice = read('NOTICE')
        self.assertTrue(notice.startswith(
            f'{app_name.APP_NAME}\nCopyright 2026 {app_name.AUTHOR}\n'))
        self.assertIn(app_name.ORIGIN, notice)
        self.assertIn('packaging/THIRD-PARTY-NOTICES.md', notice)
        self.assertTrue((ROOT / 'packaging' / 'THIRD-PARTY-NOTICES.md').is_file())

    def test_package_data(self):
        self.assertIn(f'\nauthors = [{{name = "{app_name.AUTHOR}"}}]\n', self.project)
        self.assertIn(f'\nSource = "{app_name.ORIGIN}"\n', self.project)
        self.assertIn('\nlicense-files = ["LICENSE", "NOTICE"]\n', self.project)

    def test_what_builds_a_distribution_takes_the_notice(self):
        # the installer's folder gets both files with the package's metadata
        self.assertIn("copy_metadata('physicroll')", read('packaging/windows/band-app.spec'))
        self.assertIn("('pyproject.toml', 'LICENSE', 'NOTICE')",
                      read('scripts/check_installed_wheel.py'))
        self.assertIn("'LICENSE','NOTICE','CITATION.cff'", read('scripts/package.py'))
        self.assertIn('cp -r pyproject.toml LICENSE NOTICE physicroll', read('packaging/README.md'))

    def test_citation(self):
        cff = read('CITATION.cff')
        self.assertEqual(field(cff, 'cff-version'), '1.2.0')
        self.assertEqual(field(cff, 'title'), app_name.APP_NAME)
        self.assertEqual(field(cff, 'version'), self.version)
        self.assertEqual(field(cff, 'license'), 'Apache-2.0')
        self.assertEqual(field(cff, 'repository-code'), app_name.ORIGIN)
        self.assertRegex(field(cff, 'date-released'), r'\A\d{4}-\d{2}-\d{2}\Z')
        self.assertEqual(f"{field(cff, 'given-names')} {field(cff, 'family-names')} / "
                         f"{field(cff, 'alias')}", app_name.AUTHOR)

    def test_page_head(self):
        head = Head(assets.page_html('t'))
        self.assertEqual(head.meta['author'], [app_name.AUTHOR])
        self.assertEqual(head.meta['generator'], [
            f'{app_name.APP_NAME} {app_name.ORIGIN} {app_name.ORIGIN_MARK}'])
        # nothing a person sees
        body = ''.join(head.body)
        for text in (app_name.AUTHOR, app_name.ORIGIN, app_name.ORIGIN_MARK):
            self.assertNotIn(text, body)

    def test_no_email_address(self):
        self.assertRegex('someone@example.org', EMAIL)
        authors = re.search(r'(?m)^authors = .*$', self.project).group(0)
        self.assertNotIn('email', authors)
        for name, text in (('authors', authors), *((n, read(n)) for n in (
                'NOTICE', 'CITATION.cff', 'docs/authorship.md'))):
            self.assertNotRegex(text, EMAIL, name)

    def test_docs(self):
        page = read('docs/authorship.md')
        for text in (app_name.AUTHOR, app_name.ORIGIN, 'packaging/allowed_signers',
                     'git -c gpg.ssh.allowedSignersFile=packaging/allowed_signers verify-tag',
                     'gravelaw namespaces="git,physicroll-authorship" <public key>'):
            self.assertIn(text, page)
        readme = read('README.md')
        for text in ('Copyright 2026 ' + app_name.AUTHOR, '(LICENSE)', '(NOTICE)',
                     '(CITATION.cff)', '(docs/authorship.md)'):
            self.assertIn(text, readme)


if __name__ == '__main__':
    unittest.main()
