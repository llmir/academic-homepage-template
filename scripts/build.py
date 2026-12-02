"""Render the academic homepage, publication index, and CV in three languages."""

from argparse import ArgumentParser
from datetime import UTC, datetime
from html import escape
from itertools import groupby
import json
import os
from pathlib import Path
import re
from urllib.parse import urljoin

from localize import LANGUAGES, localize


ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / 'content'
SITE = ROOT / 'site'
parser = ArgumentParser()
parser.add_argument('--preview', action='store_true', help='mark the preview noindex and disable visitor tracking')
args = parser.parse_args()


def load(name, default=None):
    path = CONTENT / f'{name}.json'
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else default


def text(value, zh):
    if isinstance(value, dict):
        return value.get('zh', value['en']) if zh else value['en']
    return value


def link(url, label, css=''):
    css_attr = f' class="{escape(css)}"' if css else ''
    return f'<a href="{escape(url)}"{css_attr}>{escape(label)}</a>'


profile = load('profile')
papers = sorted(load('publications', []), key=lambda item: item['date'], reverse=True)
news = sorted(load('news', []), key=lambda item: item['date'], reverse=True)
experience = profile.get('experience', [])
research = profile.get('research', [])
service = profile.get('service', {})
selected = {paper['id'] for paper in papers if paper.get('selected')}
names = {text(profile['name'], zh) for zh in (False, True)} | set(profile.get('authorAliases', []))
example = profile.get('example', False)
base = os.environ.get('SITE_URL') or profile.get('site', '')
base = base.rstrip('/') + '/' if base else ''
source = os.environ.get('SOURCE_URL') or profile.get('sourceCode', '')
scholar = load('scholar')
if scholar and scholar.get('profileId') != profile.get('scholarId'):
    scholar = None
visitor = profile.get('visitors') if not args.preview else None
if visitor and not (re.fullmatch(r'[a-zA-Z0-9_-]{15,120}', visitor['key'])
                    and re.fullmatch(r'[a-zA-Z0-9]{3,24}', visitor['statsId'])):
    raise ValueError('Supply your own public MapMyVisitors widget key and statistics ID.')
visitor_totals = load('visitor-stats', {})
if not visitor or visitor_totals.get('statsId') != visitor['statsId']:
    visitor_totals = {}


BASE_VERSION = '20261202'
CONFERENCE_VENUES = ('conference', 'workshop', 'symposium', 'proceedings', 'cvpr', 'iccv', 'eccv', 'neurips', 'icml', 'iclr', 'miccai', 'isbi', 'aaai', 'acl', 'emnlp')


def bibtex_entry(paper):
    if explicit := paper.get('bibtex'):
        return explicit.strip()
    key = f"ref{paper['date'][:4]}{re.sub(r'[^a-z0-9]+', '', paper['id'].lower())[:16]}"
    authors = ' and '.join(paper['authors'])
    title = text(paper['title'], False)
    venue = text(paper.get('venue', ''), False)
    url = paper.get('url') or paper.get('doiUrl') or ''
    doi = paper.get('doi') or (url.removeprefix('https://doi.org/') if url.startswith('https://doi.org/') else '')
    fields = [('author', authors), ('title', f'{{{title}}}')]
    if paper.get('preprint'):
        entry_type = 'misc'
        if m := re.search(r'arXiv:(\d{4}\.\d+)', venue):
            fields.extend([('eprint', m[1]), ('archivePrefix', 'arXiv')])
        elif venue:
            fields.append(('howpublished', venue))
    else:
        entry_type = paper.get('entryType') or (
            'inproceedings' if any(tok in venue.lower() for tok in CONFERENCE_VENUES) else 'article'
        )
        if venue:
            fields.append(('booktitle' if entry_type == 'inproceedings' else 'journal', venue))
    fields.append(('year', paper['date'][:4]))
    if doi:
        fields.append(('doi', doi))
    if url:
        fields.append(('url', url))
    body = ',\n'.join(f'  {k} = {{{v}}}' for k, v in fields)
    return f'@{entry_type}{{{key},\n{body}\n}}'


def header(language, kind):
    zh = language != 'en'
    label = lambda en, cn: cn if zh else en
    _, home, _, cv = LANGUAGES[language]
    routes = {lang: files[{'home': 1, 'papers': 2, 'cv': 3}[kind]] for lang, files in LANGUAGES.items()}
    name = text(profile['name'], zh)
    title = f'{name} · {label("Academic homepage", "学术主页")}'
    description = text(profile.get('bio', ''), zh)
    related = ''
    if base:
        canonical = urljoin(base, routes[language])
        related = f'<link rel="canonical" href="{escape(canonical)}">\n'
        related += '\n'.join(f'<link rel="alternate" hreflang="{lang}" href="{escape(urljoin(base, path))}">'
                             for lang, path in routes.items())
        related += f'\n<meta property="og:url" content="{escape(canonical)}">'
        if image := profile.get('shareImage'):
            related += f'\n<meta property="og:image" content="{escape(urljoin(base, text(image, zh)))}">'
    sections = (
        (True, 'Biography', label('Biography', '个人简介')),
        (news, 'News', label('News', '动态')),
        (experience, 'Experience', label('Experience', '经历')),
        (True, 'Publications', label('Publications', '论文')),
        (any(service.values()), 'Service', label('Service', '学术服务')),
    )
    prefix = '' if kind == 'home' else home
    nav = ''.join(link(f'{prefix}#{anchor}', name) for enabled, anchor, name in sections if enabled)
    nav += link(cv, label('CV', '简历'))
    choices = ''.join(
        f'<li><a data-language-option href="{routes[lang]}" lang="{lang}" hreflang="{lang}"'
        f'{" aria-current=true" if lang == language else ""}>{files[0]}</a></li>'
        for lang, files in LANGUAGES.items()
    )
    return f'''<!doctype html>
<html lang="{language}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
{'<meta name="robots" content="noindex,nofollow">' if args.preview else ''}
<title>{escape(title)}</title><meta name="description" content="{escape(description)}">
<meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(description)}">
{related}
<link rel="stylesheet" href="assets/style.css?v={BASE_VERSION}"><link rel="stylesheet" href="assets/publication-design.css?v={BASE_VERSION}">
<script src="assets/site.js?v={BASE_VERSION}" defer></script></head>
<body id="Home"{' class="cv-document"' if kind == 'cv' else ''}>
<a class="skip" href="#main">{label('Skip to content', '跳到正文')}</a>
<header class="site-header"><div class="container header-inner">
{link(home, name)}<nav aria-label="{label('Primary navigation', '主导航')}">{nav}</nav>
<details class="language-switcher"><summary>{label('Language', '语言')}<span class="language-chevron" aria-hidden="true"></span></summary>
<ul aria-label="{label('Available languages', '可用语言')}">{choices}</ul></details>
</div></header>'''


def footer(zh):
    L = lambda en, cn: cn if zh else en
    source_link = ' · ' + link(source, L('Site source', '网站源码')) if source else ''
    return f'''<footer class="container footer"><p>© {datetime.now(UTC).year} {escape(text(profile['name'], zh))} · {link('#Home', L('Back to top ↑', '回到顶部 ↑'))}{source_link}</p></footer>
<dialog id="figure" aria-labelledby="fig-title"><div class="dialog-bar"><h2 id="fig-title"></h2><button type="button" data-close autofocus>{L('Close', '关闭')} ×</button></div>
<div class="fig-scroll"><img alt=""></div><div class="dialog-meta"><p data-fig-desc></p><a data-fig-source href="#Home">{L('Open figure source', '打开原图出处')} ↗</a></div></dialog>
<dialog class="bibtex-dialog" id="bibtex-dialog" aria-labelledby="bibtex-title">
<div class="dialog-bar"><h2 id="bibtex-title">{L('BibTeX Citation', 'BibTeX 引用格式')}</h2><button type="button" data-close autofocus>{L('Close', '关闭')} <span aria-hidden="true">×</span></button></div>
<div class="bibtex-body"><pre data-bibtex-code></pre></div>
<div class="dialog-meta bibtex-actions"><button type="button" class="bibtex-btn primary" data-bibtex-copy data-copied-label="{L('Copied ✓', '已复制 ✓')}">{L('Copy BibTeX', '复制 BibTeX')}</button><button type="button" class="bibtex-btn" data-bibtex-download>{L('Download .bib', '下载 .bib')}</button></div>
</dialog>
</body></html>'''


def intro(zh, cv):
    name = escape(text(profile['name'], zh))
    portrait = profile.get('portrait')
    if portrait:
        path = escape(portrait)
        photo = f'<a class="portrait-frame" href="{path}" data-figure data-portrait data-caption="{name}" aria-haspopup="dialog"><img class="portrait" src="{path}" alt="{name}"></a>'
    else:
        photo = f'<div class="portrait-frame portrait-placeholder" aria-hidden="true">{escape(profile.get("initials", ""))}</div>'
    links = [{'label': {'en': 'Academic CV', 'zh': '学术简历'}, 'url': cv, 'icon': 'cv'}, *profile.get('links', [])]
    socials = ''.join(
        f'<a href="{escape(item["url"])}">'
        f'{icon(item.get("icon"))}{escape(text(item["label"], zh))}</a>' for item in links
    )
    email = profile.get('email')
    return f'''<section class="intro-band" aria-labelledby="Name"><div class="container intro-grid">{photo}
<div class="intro-text"><div class="identity"><h1 id="Name">{name}</h1></div>
<p class="intro-role">{escape(text(profile.get('role', ''), zh))}</p>
<div class="intro-affiliations"><span>{escape(text(profile.get('affiliation', ''), zh))}</span>
<span class="intro-degree">{escape(text(profile.get('degree', ''), zh))}</span></div>
{f'<p class="email-line">{link("mailto:" + email, email)}</p>' if email else ''}
<nav class="social-links" aria-label="{'学术档案' if zh else 'Academic profiles'}">{socials}</nav>
<p class="intro-interests">{escape(' · '.join(text(profile.get('interests', []), zh)))}</p>
</div></div></section>'''


def icon(name):
    if name not in {'cv', 'scholar', 'github', 'orcid', 'researchgate', 'openreview', 'wechat'}:
        return ''
    return f'<svg class="profile-icon" aria-hidden="true" viewBox="0 0 24 24"><use href="assets/profile-icons.svg#{name}"></use></svg>'


def widgets(zh):
    label = lambda en, cn: cn if zh else en
    summary = scholar
    if not summary and example:
        summary = {'citations': 278, 'hIndex': 8, 'i10Index': 7, 'indexedRecords': 12,
                   'yearly': [[2021, 7], [2022, 17], [2023, 34], [2024, 56], [2025, 71], [2026, 93]]}
    cards = []
    if summary:
        title = label('Example citation profile', '引用统计示例')
        scholar_attrs = ''
        stamp = ''
        if scholar:
            title = link(f'https://scholar.google.com/citations?user={scholar["profileId"]}', 'Google Scholar')
            stamp = scholar.get('collectedAt') or scholar.get('asOf', '')
            scholar_attrs = f' data-scholar-profile="{escape(scholar["profileId"])}" data-scholar-collected-at="{escape(stamp)}"'
        bars = summary['yearly'][-6:]
        bound = max(1, max((value for _, value in bars), default=0))
        graphic = ''.join(f'<div><span>{count}</span><div class="chart-well"><i style="height:{100 * count / bound:.1f}%"></i></div><span>{year}</span></div>'
                          for year, count in bars)
        metrics = ''.join(
            f'<div><strong{" data-scholar-value=" + repr(key) if scholar else ""}>{summary[key]}</strong><span>{name}</span></div>'
            for key, name in (
                ('hIndex', label('h-index', 'h 指数')), ('i10Index', label('i10-index', 'i10 指数')),
                ('indexedRecords', label('Scholar records', '收录条目')),
            )
        )
        time_display = escape(stamp[:16].replace('T', ' ')) if 'T' in stamp else escape(summary.get('asOf', ''))
        cards.append(f'''<section class="scholar-card" aria-labelledby="sch-title"{scholar_attrs}>
<div class="scholar-top"><span id="sch-title">{title}</span><time datetime="{escape(stamp)}">{time_display}</time></div>
<div class="scholar-total"><strong{" data-scholar-value=\"citations\"" if scholar else ""}>{summary['citations']:,}</strong><span>{label('TOTAL CITATIONS','总被引次数')}</span></div>
<div class="scholar-metrics">{metrics}</div>
<div class="scholar-chart"><p>{label('Citations by year', '年度引用')}</p><div class="chart-bars">{graphic}</div></div></section>''')
    if visitor or example:
        fallback = f'<div class="visitor-off" data-visitor-fallback{" hidden" if visitor else ""}><img src="assets/visitor-world.svg" width="804" height="367" alt="{label("World map", "世界地图")}"></div>'
        tracking = ''
        stats_attrs = ''
        if visitor:
            date = escape(visitor_totals.get('asOf', ''))
            tag = label('Updated from MapMyVisitors', '更新自 MapMyVisitors')
            stats_attrs = f' data-visitor-stats="{visitor["statsId"]}" data-visitor-as-of="{date}" data-visitor-updated-label="{tag}" title="{tag} · {date}"'
            tracking = f'''<a class="visitor-image" data-visitor-widget href="https://mapmyvisitors.com/web/{visitor['statsId']}">
<img src="https://mapmyvisitors.com/map.png?d={visitor['key']}&amp;cl=ffffff&amp;w=420" width="420" height="229" alt="{label('Visitor world map', '访客世界地图')}"></a>
<p class="map-status" data-visitor-unavailable hidden>{label('Visitor map unavailable', '访客地图暂不可用')}</p>'''
        totals = ''.join(f'<div><dt>{name}</dt><dd><strong data-visitor-value="{key}">{visitor_totals.get(key, "—")}</strong></dd></div>'
                         for key, name in (('total', label('Total views', '累计浏览量')), ('today', label('Today', '今日浏览量')), ('last7', label('Prior 7 days', '前 7 天'))))
        cards.append(f'<section class="visitor-card" aria-label="{label("Visitor statistics", "访客统计")}">{tracking}{fallback}<dl class="visitor-metrics"{stats_attrs}>{totals}</dl></section>')
    return f'<aside class="stats-section" id="Contact"><div class="footer-widgets">{"".join(cards)}</div></aside>' if cards else ''


def annotation(author, paper, zh):
    title = f'<strong>{escape(author)}</strong>' if author in names else escape(author)
    marks = ''
    if author in paper.get('cofirst', []):
        marks += f'<sup class="author-mark joint" aria-label="{"共同第一作者" if zh else "Co-first author"}">*</sup>'
    if author in paper.get('corresponding', []):
        marks += f'<sup class="author-mark correspondence" aria-label="{"通讯作者" if zh else "Corresponding author"}">†</sup>'
    return f'<span class="author-name">{title}{marks}</span>'


def publication(paper, zh, on_home):
    title = text(paper['title'], zh)
    url = paper.get('url')
    year = paper['date'][:4]
    selection = '' if not on_home or not selected else (' data-representative' if paper['id'] in selected else ' hidden')
    themes = ' '.join(paper.get('themes', []))
    theme_attr = f' data-themes="{escape(themes)}"' if themes else ''
    authors = ', '.join(annotation(name, paper, zh) for name in paper['authors'])
    fig = ''
    if figure := paper.get('figure'):
        caption = escape(text(figure['caption'], zh))
        image = escape(figure['path'])
        fig = f'''<figure class="pub-figure"><div class="pub-figure-area">
<a href="{image}" class="pub-figure-link" data-figure data-caption="{caption}" data-source="{escape(figure['source'])}" aria-haspopup="dialog">
<img src="{escape(figure.get('thumbnail', figure['path']))}" alt="{caption}" width="960" height="540" loading="lazy" decoding="async"><span class="zoom" aria-hidden="true">+</span></a>
</div><figcaption>{link(figure['source'], text(figure['caption'], zh))}</figcaption></figure>'''
    resources = ([link(url, '论文' if zh else 'Paper', 'pub-link')] if url else [])
    resources += [link(item['url'], text(item['label'], zh), 'pub-link') for item in paper.get('links', [])]
    cite_btn = f'<button type="button" class="pub-link pub-cite" data-cite="{escape(paper["id"])}" hidden>BibTeX</button>'
    resources.append(cite_btn)
    preprint = f'<span class="status">{"预印本" if zh else "Preprint"}</span>' if paper.get('preprint') else ''
    role = paper.get('role')
    credit = f'<span class="contrib first">{escape(text(role, zh))}</span>' if role else ''
    return f'''<article id="{escape(paper['id'])}" class="pub-row{' with-figure' if fig else ''}" data-year="{year}"{theme_attr} data-original-title="{escape(text(paper['title'], False))}"{selection}>
{fig}<div class="pub-text">
<p class="pub-keywords">{escape(' · '.join(text(paper.get('keywords', []), zh)))}</p>
<h3>{link(url, title) if url else escape(title)}</h3><p class="pub-authors">{authors}{credit}</p>
<p class="pub-desc">{escape(text(paper.get('description', ''), zh))}</p>
<div class="pub-meta"><span class="pub-venue">{escape(text(paper['venue'], zh))} {year}</span>{preprint}{' '.join(resources)}</div></div></article>'''


def publication_list(zh, on_home=False):
    groups = []
    for year, group in groupby(papers, key=lambda paper: paper['date'][:4]):
        members = list(group)
        hidden = ' hidden' if on_home and selected and not any(paper['id'] in selected for paper in members) else ''
        rows = ''.join(publication(paper, zh, on_home) for paper in members)
        groups.append(f'<section class="pub-group" aria-label="{year}"{hidden}><h3 class="pub-year">{year}</h3>{rows}</section>')
    return ''.join(groups)


def timeline(zh, records):
    rows = []
    for entry in records:
        title = text(entry['title'], zh)
        url = '#' + entry['publication'] if entry.get('publication') else entry.get('url')
        name = link(url, title) if url else f'<strong>{escape(title)}</strong>'
        summary = escape(text(entry.get('description', ''), zh))
        date = escape(entry['date'])
        rows.append(f'<li><time datetime="{date}">{date.replace("-", ".")}</time><p>{name} · {summary}</p></li>')
    return f'<ul class="news-list">{"".join(rows)}</ul>'


def news_section(zh):
    if not news:
        return ''
    count = profile.get('recentNews', 5)
    archive = ''.join(f'<h3 id="News-{year}">{year}</h3>{timeline(zh, records)}'
                      for year, records in groupby(news[count:], key=lambda entry: entry['date'][:4]))
    if archive:
        archive = f'<details class="news-archive"><summary>{"往期动态" if zh else "Earlier updates"}</summary>{archive}</details>'
    return f'<section class="container section"><h2 id="News">{"学术动态" if zh else "News"}</h2>{timeline(zh, news[:count])}{archive}</section>'


def experience_items(zh):
    rows = []
    for item in experience:
        logo = item.get('logo')
        mark = f'<span class="experience-mark"><img src="{escape(logo)}" alt="" width="44" height="44" loading="lazy"></span>' if logo else ''
        lab = f'<p class="experience-lab">{escape(text(item["lab"], zh))}</p>' if item.get('lab') else ''
        focus = f'<p class="experience-focus">{escape(text(item["focus"], zh))}</p>' if item.get('focus') else ''
        rows.append(f'<li{" class=experience-with-logo" if mark else ""}>{mark}<div class="experience-content"><h3>{escape(text(item["organization"], zh))}</h3>{lab}'
                    f'<p class="experience-detail"><span>{escape(text(item["role"], zh))}</span>'
                    f'<span class="experience-date">{escape(text(item["period"], zh))}</span></p>{focus}</div></li>')
    return ''.join(rows)


def service_items(zh):
    terms = (('journals', '期刊审稿人' if zh else 'Journal Reviewer'), ('conferences', '会议审稿人' if zh else 'Conference Reviewer'))
    rows = ''.join(f'<div><dt>{name}</dt><dd><ul>{"".join(f"<li>{escape(text(venue, zh))}</li>" for venue in service.get(key, []))}</ul></dd></div>'
                   for key, name in terms if service.get(key))
    return f'<dl class="service-list">{rows}</dl>' if rows else ''


def home(language):
    zh = language != 'en'
    label = lambda en, cn: cn if zh else en
    _, _, index, cv = LANGUAGES[language]
    areas = ''.join(f'<li><strong>{escape(text(item["title"], zh))}.</strong> {escape(text(item["description"], zh))}</li>' for item in research)
    history = f'<section class="container section"><h2 id="Experience">{label("Experience", "经历")}</h2><ul class="experience-list">{experience_items(zh)}</ul></section>' if experience else ''
    activities = f'<section class="container section"><h2 id="Service">{label("Academic Service", "学术服务")}</h2>{service_items(zh)}</section>' if any(service.values()) else ''
    controls = ''
    if selected and len(selected) < len(papers):
        controls = f'''<div class="publication-view" data-publication-view role="group" aria-label="{label('Publication view','论文展示方式')}" hidden>
<button type="button" data-publication-mode="selected" aria-pressed="true">{label('Selected', '代表作')} <span class="view-count">{len(selected)}</span></button>
<button type="button" data-publication-mode="all" aria-pressed="false">{label('All', '全部论文')} <span class="view-count">{len(papers)}</span></button></div>'''
    themes = profile.get('publicationThemes', [])
    theme_bar = ''
    if themes and any(paper.get('themes') for paper in papers):
        theme_buttons = [f'<button type="button" data-theme-mode="all" aria-pressed="true">{escape(label("All themes", "全部主题"))}</button>']
        theme_buttons.extend(
            f'<button type="button" data-theme-mode="{escape(item["id"])}" aria-pressed="false">{escape(text(item["label"], zh))}</button>'
            for item in themes
        )
        theme_bar = f'<div class="publication-themes" data-publication-themes role="group" aria-label="{label("Research theme filter", "研究主题筛选")}" hidden>{"".join(theme_buttons)}</div>'
    example_note = f'<p class="section-note">{label("Example content for the academic homepage template.", "这是学术主页模板的示例内容。")}</p>' if example else ''
    return header(language, 'home') + f'''<main id="main">{intro(zh, cv)}
<section class="container section bio-section"><h2 id="Biography">{label('Biography','个人简介')}</h2>{example_note}
<div class="biography-layout">{widgets(zh)}<div class="bio"><p>{escape(text(profile.get('bio', ''), zh))}</p><ul class="bio-methods">{areas}</ul></div></div></section>
{news_section(zh)}{history}
<section class="container section publications"><div class="section-title"><h2 id="Publications">{label('Publications','学术论文')}</h2>
<div class="publication-controls">{controls}{link(index + '#filters', label('Search publications','检索论文'), 'publication-search')}</div></div>
{theme_bar}{publication_list(zh, on_home=bool(controls))}</section>{activities}</main>''' + footer(zh)


def index(language):
    zh = language != 'en'
    label = lambda en, cn: cn if zh else en
    years = sorted({paper['date'][:4] for paper in papers}, reverse=True)
    options = ''.join(f'<option>{year}</option>' for year in years)
    return header(language, 'papers') + f'''<main id="main" class="container archive"><div class="section-title"><h1>{label('Publication Index','完整论文目录')}</h1></div>
<div id="filters" class="filters" hidden><label>{label('Search','搜索')}<input type="search" id="find" placeholder="{label('Title, author, venue','题名、作者、期刊或会议')}"></label>
<label>{label('Year','年份')}<select id="year"><option value="">{label('All years','全部年份')}</option>{options}</select></label></div>
<p id="count" class="section-note" aria-live="polite" data-template="{label('{n} records','{n} 条记录')}">{len(papers)} {label('records','条记录')}</p>
<div id="pub-index">{publication_list(zh)}</div><p id="empty" hidden>{label('No publications match your search.','没有符合条件的论文。')}</p>
</main>''' + footer(zh)


def cv_download_ui(zh):
    label = lambda en, cn: cn if zh else en
    dl_svg = '<svg class="dl-icon" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v12m0 0-4-4m4 4 4-4M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2"/></svg>'
    dl_groups = profile.get('cvDownloads', [])
    if dl_groups:
        masthead_parts, sidebar_parts = [], []
        for group in dl_groups:
            buttons = []
            order = ('zh', 'en') if zh else ('en', 'zh')
            for i, key in enumerate(order):
                item = group.get(key)
                if not item or not item.get('url'):
                    continue
                cls = 'cv-dl-btn primary' if i == 0 else 'cv-dl-btn'
                default_lbl = '中文 PDF' if key == 'zh' else 'English PDF'
                lbl = text(item.get('label', default_lbl), zh)
                dl_attr = f' download="{escape(item["filename"])}"' if item.get('filename') else ' download'
                buttons.append(f'<a class="{cls}" href="{escape(item["url"])}"{dl_attr}>{dl_svg}<span>{escape(lbl)}</span></a>')
            if not buttons:
                continue
            btns_html = ''.join(buttons)
            group_lbl = escape(text(group.get('label', ''), zh))
            side_lbl = escape(text(group.get('sidebarLabel', group.get('label', '')), zh))
            masthead_parts.append(f'<div class="cv-dl-group"><span class="cv-dl-label">{group_lbl}</span><div class="cv-dl-actions">{btns_html}</div></div>')
            sidebar_parts.append(f'<div class="cv-sidebar-group"><span>{side_lbl}</span><div>{btns_html}</div></div>')
        if masthead_parts:
            top = f'<div class="cv-downloads" aria-label="{label("Download PDF versions", "下载 PDF 简历")}">{"".join(masthead_parts)}</div>'
            side = f'<div class="cv-sidebar-downloads" aria-label="{label("Quick PDF download", "PDF 快速下载")}"><p class="cv-sidebar-title">{label("Download PDF", "下载 PDF 版本")}</p>{"".join(sidebar_parts)}</div>'
            return top, side
    if legacy := profile.get('cvPdf'):
        href = escape(text(legacy, zh))
        btn = f'<a class="cv-dl-btn primary" href="{href}" download>{dl_svg}<span>{label("Download PDF", "下载 PDF")}</span></a>'
        top = f'<div class="cv-downloads" aria-label="{label("Download PDF versions", "下载 PDF 简历")}"><div class="cv-dl-group"><span class="cv-dl-label">{label("Curriculum Vitae", "学术简历")}</span><div class="cv-dl-actions">{btn}</div></div></div>'
        side = f'<div class="cv-sidebar-downloads" aria-label="{label("Quick PDF download", "PDF 快速下载")}"><p class="cv-sidebar-title">{label("Download PDF", "下载 PDF 版本")}</p><div class="cv-sidebar-group"><div>{btn}</div></div></div>'
        return top, side
    return '', ''


def cv_metrics_strip(zh):
    label = lambda en, cn: cn if zh else en
    summary = scholar
    if not summary and example:
        summary = {'citations': 278, 'hIndex': 8, 'i10Index': 7, 'indexedRecords': 12,
                   'yearly': [[2021, 7], [2022, 17], [2023, 34], [2024, 56], [2025, 71], [2026, 93]]}
    items = []
    if summary:
        items.append((label('Scholar Citations', 'Scholar 总引'), f'{summary["citations"]:,}', 'citations' if scholar else ''))
        items.append((label('h-index', 'h 指数'), f'{summary["hIndex"]}', 'hIndex' if scholar else ''))
    peer_reviewed = sum(1 for paper in papers if not paper.get('preprint'))
    items.append((label('Peer-Reviewed Papers', '同行评审论文'), f'{peer_reviewed}', ''))
    if extra := profile.get('cvExtraMetric'):
        items.append((escape(text(extra['label'], zh)), escape(str(text(extra['value'], zh))), ''))
    elif selected:
        items.append((label('Selected Works', '代表作'), f'{len(selected)}', ''))
    elif summary:
        items.append((label('Scholar Records', '收录条目'), f'{summary["indexedRecords"]}', 'indexedRecords' if scholar else ''))
    attrs = ''
    if scholar:
        collected = scholar.get('collectedAt') or scholar.get('asOf', '')
        attrs = f' data-scholar-profile="{escape(scholar["profileId"])}" data-scholar-collected-at="{escape(collected)}"'
    cols_style = f' style="--cv-metric-cols:{len(items)}"' if len(items) != 4 else ''
    cells = ''.join(
        f'<div><dt>{title}</dt><dd><strong{" data-scholar-value=" + repr(key) if key else ""}>{val}</strong></dd></div>'
        for title, val, key in items
    )
    return f'<dl class="cv-metrics"{attrs}{cols_style}>{cells}</dl>'


def curriculum_vitae(language):
    zh = language != 'en'
    label = lambda en, cn: cn if zh else en
    _, _, index_path, _ = LANGUAGES[language]
    history = experience_items(zh)
    works = ''.join(
        f'<li><time>{paper["date"][:4]}</time><div>{link(index_path + "#" + paper["id"], text(paper["title"], zh))}'
        f'<small>{escape(text(paper["venue"], zh))}</small></div></li>'
        for paper in papers if not selected or paper['id'] in selected
    )
    activities = service_items(zh)
    downloads_bar, sidebar_downloads = cv_download_ui(zh)
    metrics_strip = cv_metrics_strip(zh)
    email = profile.get('email')
    role = escape(text(profile.get('role', ''), zh))
    affil = escape(text(profile.get('affiliation', ''), zh))
    position_line = f'{role} · {affil}' if role and affil else (role or affil)
    nav_items = [('research', label('Research', '研究方向'))]
    if history:
        nav_items.append(('experience', label('Experience', '经历')))
    nav_items.append(('publications', label('Selected publications', '代表作')))
    if activities:
        nav_items.append(('service', label('Academic Service', '学术服务')))
    local_nav = ''.join(link('#' + key, title) for key, title in nav_items)
    email_links = (
        f'{link("mailto:" + email, label("Email", "邮箱"), "cv-index-link")}'
        f'{link("mailto:" + email, email, "cv-print-link")}'
        if email else ''
    )
    return header(language, 'cv') + f'''<main id="main" class="academic-cv"><section class="cv-masthead" aria-labelledby="cv-name"><div class="container">
<div class="cv-identity">
<div><p class="cv-kicker">{label('Academic CV', '学术简历')}</p><h1 id="cv-name">{escape(text(profile['name'], zh))}</h1><p class="cv-affiliation">{position_line}</p></div>
<div class="cv-links">{email_links}<button type="button" class="cv-print" data-print-cv hidden>{label('Print Page', '打印本页')}</button></div>
</div>{metrics_strip}{downloads_bar}</div></section>
<div class="container cv-layout">
<aside class="cv-sidebar"><nav class="cv-nav" aria-label="{label('CV sections', '简历目录')}">{local_nav}</nav>{sidebar_downloads}</aside>
<div class="cv-content">
<section class="cv-section" aria-labelledby="research"><h2 id="research">{label('Research','研究方向')}</h2><p>{escape(text(profile.get('bio', ''), zh))}</p></section>
{f'<section class="cv-section" aria-labelledby="experience"><h2 id="experience">{label("Experience", "经历")}</h2><ul class="experience-list">{history}</ul></section>' if history else ''}
<section class="cv-section" aria-labelledby="publications"><div class="section-title"><h2 id="publications">{label('Selected publications','代表作')}</h2>{link(index_path, label('Full publication index','完整论文目录'))}</div><ul class="cv-list">{works}</ul></section>
{f'<section class="cv-section" aria-labelledby="service"><h2 id="service">{label("Academic Service", "学术服务")}</h2>{activities}</section>' if activities else ''}
</div></div></main>''' + footer(zh)


if __name__ == '__main__':
    for language, (_, *files) in LANGUAGES.items():
        for filename, render in zip(files, (home, index, curriculum_vitae), strict=True):
            html = render(language)
            (SITE / filename).write_text((localize(html) if language == 'zh-Hant' else html) + '\n', encoding='utf-8')
    bibtex_map = {paper['id']: bibtex_entry(paper) for paper in papers}
    (SITE / 'assets/bibtex.json').write_text(json.dumps(bibtex_map, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for filename, data in (('scholar.json', scholar), ('visitor-stats.json', visitor_totals if visitor else None)):
        destination = SITE / filename
        if data is None:
            destination.unlink(missing_ok=True)
        else:
            destination.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
