"""Refresh the homepage's Google Scholar snapshot once per day."""

import argparse
from datetime import date, datetime, time
import json
import os
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urljoin, urlsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
PAGE_SIZE = 100
METRICS = {"citations": "citations", "hIndex": "h_index", "i10Index": "i10_index"}
PROFILE_LABELS = {"Citations": "citations", "h-index": "hIndex", "i10-index": "i10Index"}
SCHOLAR_ORIGIN = "https://scholar.google.com"
SCHOLAR_AGENT = "AcademicHomepageStats/1.0"


def fetch_json(url):
    request = Request(url, headers={"Accept": "application/json"})
    with urlopen(request, timeout=15) as response:
        return json.load(response)


def validate(snapshot, profile_id, now):
    acquired = date.fromisoformat(snapshot["asOf"])
    if snapshot["profileId"] != profile_id or acquired > now.date():
        raise ValueError("Invalid profile or snapshot date")
    collected = datetime.combine(acquired, time.min, now.tzinfo)
    if stamp := snapshot.get("collectedAt"):
        collected = datetime.fromisoformat(stamp)
        if collected.tzinfo is None or collected.astimezone(now.tzinfo).date() != acquired or collected > now:
            raise ValueError("Invalid Scholar collection time")
    counts = [snapshot[field] for field in (*METRICS, "indexedRecords")]
    if any(type(count) is not int or count < 0 for count in counts):
        raise ValueError("Invalid Scholar count")
    if snapshot["i10Index"] > snapshot["indexedRecords"] or snapshot["hIndex"] > snapshot["indexedRecords"]:
        raise ValueError("Incomplete Scholar record count")
    yearly = snapshot["yearly"]
    years = [year for year, _ in yearly]
    if not yearly or years != sorted(set(years)):
        raise ValueError("Invalid Scholar citation years")
    if any(type(year) is not int or not 1900 <= year <= now.year
           or type(count) is not int or count < 0 for year, count in yearly):
        raise ValueError("Invalid yearly citation count")
    if snapshot["partialYear"] != acquired.year:
        raise ValueError("Invalid current year")
    return collected


def author_page(profile_id, api_key, start):
    query = urlencode({
        "engine": "google_scholar_author",
        "author_id": profile_id,
        "hl": "en",
        "num": PAGE_SIZE,
        "cstart": start,
        "no_cache": "true",
        "api_key": api_key,
    })
    reply = fetch_json(f"https://serpapi.com/search.json?{query}")
    if reply["search_metadata"]["status"] != "Success" or reply["search_parameters"]["author_id"] != profile_id:
        raise ValueError("Scholar author query did not succeed")
    return reply


def collect(profile_id, api_key, today):
    reply = author_page(profile_id, api_key, 0)
    statistics = reply["cited_by"]
    all_time = {key: stat["all"] for row in statistics["table"] for key, stat in row.items()}
    yearly = sorted([row["year"], row["citations"]] for row in statistics["graph"])
    records = set()
    start = 0
    while True:
        articles = reply["articles"]
        page_ids = {article["citation_id"] for article in articles}
        if len(page_ids) != len(articles) or page_ids & records:
            raise ValueError("Repeated Scholar records")
        records.update(page_ids)
        if not reply.get("serpapi_pagination", {}).get("next"):
            break
        if len(articles) != PAGE_SIZE:
            raise ValueError("Incomplete Scholar page")
        start += PAGE_SIZE
        reply = author_page(profile_id, api_key, start)
    return {
        "asOf": today.isoformat(),
        "profileId": profile_id,
        **{field: all_time[key] for field, key in METRICS.items()},
        "yearly": yearly,
        "partialYear": today.year,
        "indexedRecords": len(records),
        "source": "serpapi",
    }


def collect_public_profile(profile_id, today):
    from bs4 import BeautifulSoup
    from protego import Protego

    query = urlencode({"user": profile_id, "hl": "en", "pagesize": PAGE_SIZE})
    url = f"{SCHOLAR_ORIGIN}/citations?{query}"
    headers = {"User-Agent": SCHOLAR_AGENT}
    request = Request(f"{SCHOLAR_ORIGIN}/robots.txt", headers=headers)
    with urlopen(request, timeout=10) as response:
        rules = Protego.parse(response.read().decode("utf-8"))
    if not rules.can_fetch(url, SCHOLAR_AGENT):
        raise PermissionError("Scholar author profile unavailable to automated clients")

    request = Request(url, headers=headers)
    with urlopen(request, timeout=15) as response:
        actual = urlsplit(response.geturl())
        if (actual.scheme, actual.hostname, actual.path) != ("https", "scholar.google.com", "/citations"):
            raise ValueError("Unexpected Scholar profile landing page")
        if parse_qs(actual.query).get("user") != [profile_id]:
            raise ValueError("Unexpected Scholar profile identifier")
        profile = BeautifulSoup(response.read(), "html.parser")

    def number(element):
        return int(element.get_text(strip=True).replace(",", ""))

    more = profile.select_one("#gsc_bpf_more[disabled]")
    records = profile.select("tr.gsc_a_tr")
    if not more or not records:
        raise ValueError("Incomplete public author record list")
    totals = {}
    for row in profile.select("#gsc_rsb_st tr"):
        cells = row.find_all("td")
        if cells and cells[0].get_text(strip=True) in PROFILE_LABELS:
            totals[PROFILE_LABELS[cells[0].get_text(strip=True)]] = number(cells[1])
    yearly = sorted([number(year), number(value)] for year, value in zip(
        profile.select(".gsc_g_t"), profile.select(".gsc_g_al"), strict=True))
    return {
        "asOf": today.isoformat(),
        "profileId": profile_id,
        **totals,
        "yearly": yearly,
        "partialYear": today.year,
        "indexedRecords": len(records),
        "source": "public-profile",
    }


def refresh(snapshot_file, published_url, api_key, now, profile_id, public_profile=False):
    checked_in = json.loads(snapshot_file.read_text(encoding="utf-8"))
    best, best_at = None, datetime.min.replace(tzinfo=now.tzinfo)
    if checked_in and checked_in.get("profileId") == profile_id:
        best, best_at = checked_in, validate(checked_in, profile_id, now)
    try:
        published = fetch_json(f"{published_url}?checked={int(now.timestamp())}")
        published_at = validate(published, profile_id, now)
        published_source = published.get("source")
        preferred_source = published_source == "serpapi"
        same_day_refresh = best and published_at.date() == best_at.date() and published_source and (preferred_source or not best.get("source"))
        if published_at > best_at or same_day_refresh:
            best, best_at = published, published_at
    except (OSError, KeyError, TypeError, ValueError) as error:
        print(f"Published Scholar snapshot unavailable ({type(error).__name__})")

    today = now.date()
    if public_profile or (api_key and (best is None or best_at.date() < today or best.get("source") != "serpapi")):
        try:
            updated = collect_public_profile(profile_id, today) if public_profile else collect(profile_id, api_key, today)
            updated["collectedAt"] = now.isoformat(timespec="seconds")
            validate(updated, profile_id, now)
            best = updated
            print(f"Refreshed Scholar from {best['source']}")
        except HTTPError as error:
            print(f"Scholar refresh unavailable (HTTP {error.code})")
        except (OSError, KeyError, IndexError, TypeError, ValueError) as error:
            print(f"Scholar refresh unavailable ({type(error).__name__})")

    if best and best != checked_in:
        snapshot_file.write_text(json.dumps(best, indent=2) + "\n", encoding="utf-8")
    if best:
        print(f"Using Scholar snapshot from {best.get('collectedAt') or best['asOf']}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--public-profile", action="store_true",
                     help="refresh manually from a permitted public author profile")
    args = cli.parse_args()
    profile = json.loads((ROOT / "content/profile.json").read_text(encoding="utf-8"))
    if profile_id := profile.get("scholarId"):
        site = (os.environ.get("SITE_URL") or profile.get("site", "")).rstrip("/") + "/"
        now = datetime.now(ZoneInfo(profile.get("timeZone", "UTC")))
        refresh(ROOT / "content/scholar.json", urljoin(site, "scholar.json"),
                os.environ.get("SERPAPI_KEY"), now, profile_id, args.public_profile)
