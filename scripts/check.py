"""Check the release files, local links, and HTML identifiers."""

from argparse import ArgumentParser
from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.parse import unquote, urlsplit

from localize import LANGUAGES


root = Path(__file__).resolve().parents[1]
site = root / 'site'
cli = ArgumentParser()
cli.add_argument('--production', action='store_true')
prod = cli.parse_args().production


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if anchor := values.get('id'):
            assert anchor not in self.ids, f'Duplicate HTML ID {anchor}'
            self.ids.add(anchor)
        self.urls.extend(values[key] for key in ('href', 'src', 'data-source') if values.get(key))


pages = {}
for language, (_, *files) in LANGUAGES.items():
    for filename in files:
        html = (site / filename).read_text(encoding='utf-8')
        assert f'<html lang="{language}">' in html, filename
        if prod:
            assert 'name="robots" content="noindex' not in html, filename
        pages[filename] = Page()
        pages[filename].feed(html)
        if 'data-visitor-stats=' in html:
            assert (site / 'visitor-stats.json').is_file(), filename

for filename, page in pages.items():
    for url in page.urls:
        target = urlsplit(url)
        if target.scheme:
            assert target.scheme in {'https', 'mailto'}, (filename, url)
            continue
        assert not target.netloc, (filename, url)
        destination = (site / (unquote(target.path) or filename)).resolve()
        assert site in destination.parents and destination.is_file(), (filename, url)
        if target.fragment and destination.name in pages:
            assert unquote(target.fragment) in pages[destination.name].ids, (filename, url)

publications = json.loads((root / 'content/publications.json').read_text(encoding='utf-8'))
bibtex_file = site / 'assets/bibtex.json'
assert bibtex_file.is_file(), 'Missing generated site/assets/bibtex.json'
bibtex_map = json.loads(bibtex_file.read_text(encoding='utf-8'))
for paper in publications:
    assert paper['id'] in bibtex_map and bibtex_map[paper['id']].strip(), paper['id']

print(f'Checked {len(pages)} pages, {len(publications)} publications, and all local links.')
