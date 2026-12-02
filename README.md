# Academic Homepage Template

A multilingual academic homepage for GitHub Pages, with English, Simplified Chinese, and Traditional Chinese pages. It includes a research profile, news archive, selected/all & theme-filtered publications, one-click BibTeX citations (`assets/bibtex.json`), a searchable publication index, and a two-column printable academic CV with direct multilingual PDF download support.

[Live demo](https://llmir.github.io/academic-homepage-template/) · [Use this template](https://github.com/llmir/academic-homepage-template/generate)

## Create your site

1. Select **Use this template** to create a new repository. Name it `yourname.github.io` for a personal site, or use a project repository name for a site under a subpath.
2. Replace the example records in `content/profile.json`, `content/publications.json`, and `content/news.json`. Set `example` to `false` after replacing the demo profile. Place your images and resume/CV PDFs in `site/assets/` (for example `site/assets/cv/`).
3. In **Settings → Pages**, choose **GitHub Actions** as the source. Push to `main` or run **Deploy academic homepage** in **Actions**. The workflow sets the site and repository URLs for the new repository and runs `scripts/check.py --production`.

本模板提供英、简、繁三语首页、论文主题筛选与 BibTeX 弹窗、以及带双语多版本 PDF 直接下载的在线学术简历。点击 **Use this template**，修改 `content/` 中的个人资料、论文和动态，将简历 PDF 放入 `site/assets/cv/`，再到 **Settings → Pages** 选择 **GitHub Actions** 即可发布。

## Preview locally

Use Python 3.11 or newer.

```sh
python3 -m pip install -r requirements.txt
python3 scripts/build.py --preview
python3 scripts/check.py
python3 -m http.server 8000 --directory site
```

Open the preview at `http://localhost:8000/`. Preview mode sets `noindex,nofollow` and disables visitor tracking. Use `python3 scripts/check.py --production` after building without `--preview`.

## Edit content

| File | What to edit |
| --- | --- |
| `content/profile.json` | Name, institution, biography, research interests, experience (`focus`, optional `lab` and `logo`), `publicationThemes`, `cvDownloads` (or legacy `cvPdf`), optional `cvExtraMetric`, profile links, and service. |
| `content/publications.json` | Publication title, date, authors, venue, keywords, optional `themes`, `entryType` (`article` / `inproceedings`), `doi`, custom `bibtex`, figure, and links. |
| `content/news.json` | Dated announcements. Link to a publication by its `id` or to an external source with `url`. |

Use `{"en": "English", "zh": "简体中文"}` for localized text. Traditional Chinese is generated from Simplified Chinese. Set `selected: true` for featured papers and `preprint: true` for preprints. Assign theme IDs from `profile.json` (`publicationThemes`) to `publications[].themes` to enable the homepage Research Theme filter, and `build.py` automatically generates `site/assets/bibtex.json` for one-click BibTeX citations.

For a paper figure, set `figure.path`, `figure.caption`, and `figure.source`. An optional `figure.thumbnail` can point to a smaller crop. In the profile, set `cvDownloads` to offer direct English/Chinese PDF download buttons for both concise resumes and full CVs (or set `cvPdf` for a single file). A profile link may use the `cv`, `scholar`, `github`, `orcid`, `researchgate`, `openreview`, or `wechat` icon identifier.

An experience entry can set `logo` to the path of an institution's mark and a concise `focus` summary, subject to the institution's brand guidelines.

## Optional analytics

- **Google Scholar**. Set `scholarId` to the author ID from your Scholar profile and add `SERPAPI_KEY` as a GitHub Actions secret for automatic citation collection. The workflow reuses a valid daily snapshot. Set `timeZone` to an IANA time zone if you want the daily boundary in local time.
- **Visitor map**. Set `visitors` to an object with the public `key` and `statsId` from your own [MapMyVisitors widget](https://mapmyvisitors.com/). The workflow publishes the collected counts as a small JSON snapshot. When you want recurring collection, add `schedule` under `on` in `.github/workflows/pages.yml` with a GitHub Actions cron interval.

The demo uses a labeled citation example and a static basemap. It ships with analytics providers disabled. Add your own provider settings when publishing a personal site.

## License and assets

The original code is available under the [MIT License](LICENSE). Institutional and service marks identify their respective organizations. Use publication figures and profile media according to their sources' terms.

- The [Apollo 17 Blue Marble](https://science.nasa.gov/resource/the-blue-marble/) is a credited NASA demonstration image included under [NASA's media guidance](https://www.nasa.gov/nasa-brand-center/images-and-media/).
- The fallback basemap uses [Natural Earth public-domain data](https://www.naturalearthdata.com/about/terms-of-use/).
- The bundled Noto Sans KR Latin font is available under the [SIL Open Font License](site/assets/fonts/OFL-Noto-Sans-KR.txt).
