"""Make textbooks/catalogues/farm_open.json: the fixed lists of items for textbooks/farm_open.py (keys farm:...), the
openly licensed farming, beekeeping and fish-farming collections the owner allowed into the sold Toolkit on
5 December 2026.

Why a snapshot: each build job builds one book, and must not search a whole repository first. This script searches
once, politely, and writes only what the builder needs (an id, a title, a date). The builder then checks each item's
own record again at every build (its licence, its date), so a list that grows old can never let in a book whose
licence has changed. Run it again a few times a year and commit the new file.

What it lists, in plain words:
  - cgspace: CGSpace (the CGIAR research centres' repository) items of the kinds "Manual", "Training Material" and
    "Extension Material" that are Open Access, in English, have their files, and are under CC BY or CC BY-SA (never
    NonCommercial or NoDerivatives); items published by the International Potato Center are listed under cip instead;
  - cip: the International Potato Center's (CIP) items of the kinds "Manual", "Book", "Training Material" and
    "Extension Material" in CGSpace, Open Access, in English, under CC BY or CC BY-SA;
    (CGSpace's robots.txt allows /server/api/ for every reader, and names no AI company's reader; its item web pages
    answered "429 Too Many Requests", so only the programming interface is used, one request at a time.)
  - alberta: Government of Alberta agriculture publications on open.alberta.ca of the kinds "Fact Sheet", "Guide",
    "Reference Material" and "Educational Material", for the audience "Farmers", under the Open Government Licence -
    Alberta, from the agriculture ministries (old and new names), read from the publication list pages (never
    /api/, which robots.txt disallows), 10 seconds apart (its Crawl-delay); administrative papers left out;
  - seeds: the most-read old seed and nursery catalogues of the USDA National Agricultural Library's collection on the
    Internet Archive: catalogues of vegetable or fruit seeds and plants, dated before 1931 (public domain in the US),
    with their machine-read text, the CATALOGUES_TAKEN most downloaded, cut into books of SEEDS_PER_BOOK by date.

Usage (from the repository's folder):
    python3 tools/snapshot_farm_open.py --pages build/farm-open-pages             (reads what is missing, writes)
    python3 tools/snapshot_farm_open.py --pages build/farm-open-pages --no-fetch  (only writes, from saved pages)
"""

import argparse
import datetime
import hashlib
import html
import json
import os
import re
import time
import urllib.parse
import urllib.request

USER_AGENT = "DigitalAccessibilityToolkit-textbooks/1.0 (open textbooks for blind readers; " \
             "github.com/mark-getbraille/toolkit-models)"
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "textbooks", "catalogues",
                   "farm_open.json")
PAUSE = {"cgspace.cgiar.org": 4, "open.alberta.ca": 10, "archive.org": 3}   # seconds between two requests

CGSPACE = "https://cgspace.cgiar.org/server/api/discover/search/objects"
CGSPACE_FACET = "https://cgspace.cgiar.org/server/api/discover/facets/usageRights"
CGSPACE_KINDS = ["Manual", "Training Material", "Extension Material"]
CIP_KINDS = ["Manual", "Book", "Training Material", "Extension Material"]
CIP = "International Potato Center"
# A CGSpace usage-rights value that is CC BY or CC BY-SA (any version, IGO too) or CC0, and nothing else.
OPEN_RIGHTS = re.compile(r"^(CC-?BY(-SA)?([- ]\d\.\d)?(-IGO)?|CC0(-1\.0)?)$", re.I)

ALBERTA = "https://open.alberta.ca/publications"
ALBERTA_MINISTRIES = ["agriculture-and-irrigation", "agriculture-forestry-and-rural-economic-development",
                      "agricultureandforestry", "agricultureandruraldevelopment"]
ALBERTA_KINDS = ["Fact Sheet", "Guide", "Reference Material", "Educational Material"]
# Administrative papers that are not farming information (governance notes, award forms, rental offers): left out.
ALBERTA_SKIP = re.compile(r"(?i)governance at a glance|nomination|award|leasable|minister'?s? (office|mandate)")

IA_SEARCH = "https://archive.org/advancedsearch.php"
SEEDS_QUERY = ("collection:usdanationalagriculturallibrary AND subject:(catalogs) AND "
               "(subject:(vegetables) OR subject:(fruit)) AND date:[1800-01-01 TO 1930-12-31] AND format:(DjVuTXT)")
CATALOGUES_TAKEN = 1000
SEEDS_PER_BOOK = 50

_last = {}


def get(url, folder, fetch=True):
    """The body of url as text, kept in folder (so a stopped run picks up where it stopped), the site's pause kept."""
    path = os.path.join(folder, hashlib.sha256(url.encode()).hexdigest()[:40])
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return f.read()
    if not fetch:
        raise FileNotFoundError(url)
    host = urllib.parse.urlsplit(url).hostname
    for attempt in range(5):
        wait = PAUSE.get(host, 3) - (time.monotonic() - _last.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=120) as r:
                text = r.read().decode("utf-8", "replace")
            break
        except OSError as e:          # 429 and 503: back off, longer each time
            print(f"  {e} ({url}); waiting", flush=True)
            if attempt == 4:
                raise
            time.sleep(60 * (attempt + 1))
        finally:
            _last[host] = time.monotonic()
    os.makedirs(folder, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return text


# ====================================================================== CGSpace

def cgspace_rights(folder, fetch, kinds):
    """The open usage-rights values (OPEN_RIGHTS) found among Open Access items of those kinds."""
    found = set()
    for kind in kinds:
        url = CGSPACE_FACET + "?" + urllib.parse.urlencode(
            [("f.itemtype", f"{kind},equals"), ("f.accessRights", "Open Access,equals"), ("size", "100")])
        for v in json.loads(get(url, folder, fetch))["_embedded"]["values"]:
            if OPEN_RIGHTS.match(v["label"].strip()):
                found.add(v["label"])
    return sorted(found)


def meta(item, key):
    """The first value of one metadata field of a CGSpace item ("" when none)."""
    values = (item.get("metadata") or {}).get(key) or []
    return values[0]["value"] if values else ""


def cgspace_items(folder, fetch, kinds, publisher=None):
    """[{uuid, handle, title, kind, rights, issued, publisher}] of the Open Access English items of those kinds under
    an open licence (only those of publisher, when given)."""
    out = {}
    for rights in cgspace_rights(folder, fetch, kinds):
        for kind in kinds:
            page = 0
            while True:
                params = [("query", "dcterms.language:en"), ("f.itemtype", f"{kind},equals"),
                          ("f.accessRights", "Open Access,equals"), ("f.usageRights", f"{rights},equals"),
                          ("f.has_content_in_original_bundle", "true,equals"), ("dsoType", "ITEM"),
                          ("size", "100"), ("page", str(page))]
                if publisher:
                    params.append(("f.publisher", f"{publisher},equals"))
                d = json.loads(get(CGSPACE + "?" + urllib.parse.urlencode(params), folder, fetch))
                result = d["_embedded"]["searchResult"]
                for o in result["_embedded"]["objects"]:
                    item = o["_embedded"]["indexableObject"]
                    out[item["uuid"]] = {"uuid": item["uuid"], "handle": item.get("handle") or "",
                                         "title": " ".join(meta(item, "dc.title").split()), "kind": kind,
                                         "rights": meta(item, "dcterms.license"),
                                         "issued": meta(item, "dcterms.issued")[:10],
                                         "publisher": meta(item, "dcterms.publisher")}
                page += 1
                if page >= result["page"].get("totalPages", 0):
                    break
            print(f"cgspace {publisher or 'all'} {kind} {rights}: {len(out)} so far", flush=True)
    return sorted(out.values(), key=lambda i: i["handle"])


# ====================================================================== Alberta

def alberta_items(folder, fetch):
    """[{slug, title, kind, ministry}] of the Alberta agriculture publications (see the module docstring)."""
    out = {}
    for ministry in ALBERTA_MINISTRIES:
        for kind in ALBERTA_KINDS:
            page = 1
            while True:
                # (no "topic" filter: with all five filters the site answers "520" from page 2 on)
                params = [("organization", ministry), ("license_id", "OGLA"), ("audience", "Farmers"),
                          ("pubtype", kind)]
                if page > 1:          # the site answers "520" when page=1 is written out
                    params.append(("page", str(page)))
                url = ALBERTA + "?" + urllib.parse.urlencode(params)
                text = get(url, folder, fetch)
                found = re.findall(r'<a\b[^>]*href="/publications/([^"?/#]+)"[^>]*>\s*([^<]+?)\s*</a>', text)
                new = 0
                for slug, title in found:
                    title = " ".join(html.unescape(title).split())
                    if slug not in out and title and not title.lower().startswith(("read more", "more")) and \
                            not ALBERTA_SKIP.search(title):
                        out[slug] = {"slug": slug, "title": title, "kind": kind, "ministry": ministry}
                        new += 1
                total = re.search(r"(\d[\d,]*) results?", re.sub(r"<[^>]+>", " ", text))
                total = int(total.group(1).replace(",", "")) if total else 0
                if not new or page * 10 >= total:
                    break
                page += 1
            print(f"alberta {ministry} {kind}: {len(out)} so far", flush=True)
    return sorted(out.values(), key=lambda i: (i["kind"], i["title"].lower()))


# ====================================================================== seed catalogues

def seed_catalogues(folder, fetch):
    """[{identifier, title, date, downloads}] of the CATALOGUES_TAKEN most-read old catalogues, sorted by date."""
    url = IA_SEARCH + "?" + urllib.parse.urlencode(
        [("q", SEEDS_QUERY), ("fl[]", "identifier"), ("fl[]", "title"), ("fl[]", "date"), ("fl[]", "downloads"),
         ("sort[]", "downloads desc"), ("rows", str(CATALOGUES_TAKEN)), ("output", "json")])
    docs = json.loads(get(url, folder, fetch))["response"]["docs"]
    out = [{"identifier": d["identifier"], "title": " ".join(str(d.get("title") or d["identifier"]).split()),
            "date": str(d.get("date") or "")[:4], "downloads": int(d.get("downloads") or 0)} for d in docs]
    return sorted(out, key=lambda d: (d["date"], d["title"].lower()))


def main(argv=None):
    """Read what is missing (unless --no-fetch), then write the snapshot file."""
    p = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    p.add_argument("--pages", default="build/farm-open-pages", help="folder that keeps every answer read")
    p.add_argument("--no-fetch", action="store_true", help="only write the file from the saved answers")
    a = p.parse_args(argv)
    fetch = not a.no_fetch
    cip = cgspace_items(a.pages, fetch, CIP_KINDS, CIP)
    cip_ids = {i["uuid"] for i in cip}
    cgspace = [i for i in cgspace_items(a.pages, fetch, CGSPACE_KINDS)
               if i["uuid"] not in cip_ids and i["publisher"] != CIP]
    seeds = seed_catalogues(a.pages, fetch)
    alberta = alberta_items(a.pages, fetch)
    snapshot = {"read": datetime.date.today().isoformat(),
                "sources": {"cgspace": CGSPACE, "alberta": ALBERTA, "seeds": IA_SEARCH + "?q=" + SEEDS_QUERY},
                "cgspace": cgspace, "cip": cip, "alberta": alberta, "seeds": seeds}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, indent=0, ensure_ascii=False)
        f.write("\n")
    print(f"{OUT}: {len(cgspace)} CGSpace, {len(cip)} CIP, {len(alberta)} Alberta, {len(seeds)} seed catalogues")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
