"""Openly licensed farming, beekeeping and fish-farming collections for the reference library (the owner's decision
of 5 December 2026: these may go into the sold Toolkit because their licences allow commercial use and changes).
Keys: farm:<name> and farm:<source>:<piece>; request words farm-open-1, farm-open-2 ... (every book, in blocks of
CHUNK keys, so one request stays within one workflow run's 256 jobs), farm-bees, farm-cip, farm-alberta, farm-seeds,
and farm-cgspace-1, farm-cgspace-2 ... (CGSpace in blocks of CHUNK). In the group "Reference, homesteading"
(homestead.py), except the old seed catalogues, which are in "Reference, gardening and lawn care" (gardening.py).

What this module builds, in plain words:
  - farm:beeaware: BeeAware, Plant Health Australia's honey bee site, every page about bee pests and diseases (American
    foulbrood, varroa, small hive beetle, chalkbrood, nosema and the others), bee biosecurity, the Australian Honey
    Bee Industry Biosecurity Code of Practice, pollination and pesticides, and the bee industry: CC BY 3.0 Australia,
    its copyright page checked at every build;
  - farm:cgspace:<handle>: manuals, training material and extension material of the CGIAR research centres (ILRI,
    CIAT, IITA, IWMI, the Alliance of Bioversity and CIAT, WorldFish, ICARDA, IFPRI and others) from CGSpace, their
    open repository, one book per item: only Open Access items in English under CC BY or CC BY-SA, each item's own
    record read again at every build (a record that no longer says CC BY or CC BY-SA, or no longer Open Access, is
    refused: the toolkit is sold, so NonCommercial and NoDerivatives items are never built);
  - farm:cip:<handle>: the International Potato Center's (CIP) manuals, books, training and extension material,
    from CGSpace in the same way (CIP: "It is licensed for use under the Creative Commons Attribution 4.0
    International License");
  - farm:alberta_factsheets:<n>: the Government of Alberta's agriculture fact sheets for farmers (Agri-Facts and
    others) under the Open Government Licence - Alberta, FACTS_PER_BOOK to a book, each fact sheet one page;
    farm:alberta_<slug>: each of its agriculture guides, reference and educational material, one book each, one page
    per chapter. Every publication's own page is checked for "Licence Open Government Licence - Alberta" at every
    build; only the publication pages and their PDFs are read, never open.alberta.ca/api/ (robots.txt disallows it),
    10 seconds apart (its Crawl-delay);
  - farm:seeds:<n>: old seed and nursery catalogues of vegetable and fruit seeds and plants (the USDA National
    Agricultural Library's collection on the Internet Archive), SEEDS_PER_BOOK to a book, each catalogue one page of
    its machine-read text: the 1,000 most-read of the 21,430 such catalogues dated before 1931, which the builder
    checks again on each item's record at every build (public domain in the US). They describe the old (heirloom)
    varieties, their seeds and their prices.
The lists of CGSpace items, Alberta publications and seed catalogues are in catalogues/farm_open.json, a snapshot made
by tools/snapshot_farm_open.py; without it only farm:beeaware is offered.

Every book carries the farm safety note (SAFETY). Each book's licence is shown as the source gives it, with its credit.

Not built (NOT_INCLUDED, with the reason): Farm Radio International's scripts (no open licence found: "All Rights
Reserved"), Virginia Cooperative Extension (reprint allowed, changes not said), WorldFish's own archive (its
robots.txt shuts out AI companies' readers and says ai-train=no), Poultry Hub Australia (no licence), BeeAware's
Biosecurity Manual (CC BY-NC-ND), CGSpace items under NonCommercial, NoDerivatives or "all rights reserved" terms,
the newer seed catalogues and the other languages.

Run from the repository's folder:
  python3 textbooks/farm_open.py farm:beeaware --out build/textbooks --limit 3
  python3 textbooks/farm_open.py --list farm-open-1
"""

import functools
import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import homestead as H  # noqa: E402
import open_refs_kit as G  # noqa: E402
import refs_kit as K  # noqa: E402

PREFIX = "farm"
GROUP = H.GROUP                        # "homestead": "Reference, homesteading"
GARDEN = "garden"                      # the seed catalogues: "Reference, gardening and lawn care" (gardening.py)
GROUPS = dict(H.GROUPS)
HERE = os.path.dirname(os.path.abspath(__file__))
SNAPSHOT = os.path.join(HERE, "catalogues", "farm_open.json")

CHUNK = 200                            # keys in one "farm-cgspace-<n>" word (one workflow run takes at most 256)
FACTS_PER_BOOK = 40                    # Alberta fact sheets in one book
SEEDS_PER_BOOK = 50                    # old seed catalogues in one book

SAFETY = ("Farm safety: read and follow every pesticide, fertiliser and animal medicine label and your local rules; "
          "wear the protective clothing a label asks for and keep children and animals away. Handle livestock calmly "
          "with an escape route; wash your hands after touching animals, manure or fish ponds. Anyone allergic to bee "
          "stings should carry their emergency medicine and not work bees alone. Advice written for one country or "
          "climate may not suit yours: ask your local extension or agriculture office.")

CC_BY_3_AU = "https://creativecommons.org/licenses/by/3.0/au/"
CC0_URL = "https://creativecommons.org/publicdomain/zero/1.0/"
OGL_ALBERTA = "https://open.alberta.ca/licence"
ALBERTA_TEXT = r"Licence\s+Open Government Licence - Alberta"
CGSPACE = "https://cgspace.cgiar.org"
IA = "https://archive.org"
OLD_LICENCE = "Public domain (published before 1931)"
OLD_URL = "https://www.copyright.gov/help/faq/faq-duration.html"


# ====================================================================== the snapshot

@functools.lru_cache(maxsize=1)
def snapshot():
    """The lists of catalogues/farm_open.json ({} when the file is not there yet)."""
    try:
        with open(SNAPSHOT, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def handle_piece(handle):
    """The key piece of a CGSpace handle ("10568/50607" -> "10568-50607")."""
    return handle.replace("/", "-")


def items_of(source):
    """{piece: item} of the CGSpace items of one source ("cgspace" or "cip") in the snapshot."""
    return {handle_piece(i["handle"]): i for i in snapshot().get(source, []) if i.get("handle")}


def alberta_split():
    """(fact sheets, other publications) of the Alberta list in the snapshot."""
    pubs = snapshot().get("alberta", [])
    return [p for p in pubs if p["kind"] == "Fact Sheet"], [p for p in pubs if p["kind"] != "Fact Sheet"]


def chunks(items, size):
    """{"1": first size items, "2": the next ...}."""
    return {str(n + 1): items[i:i + size] for n, i in enumerate(range(0, len(items), size))}


def name_of(slug):
    """A book name part from an address part ("agri-facts-123" -> "agri_facts_123")."""
    return re.sub(r"[^a-z0-9]+", "_", slug.lower()).strip("_")[:60]


# ====================================================================== BeeAware (CC BY 3.0 Australia)

BEEAWARE = "https://beeaware.org.au"
GUIDES = [
    G.web(GROUP, "beeaware", "BeeAware: honey bee pests, diseases and biosecurity (Plant Health Australia)",
          "Beekeeping: bee pests, diseases and biosecurity", "Plant Health Australia", "Australia", "CC BY 3.0 AU",
          CC_BY_3_AU, f"{BEEAWARE}/copyright/",
          r"licensed under a Creative Commons Attribution 3\.0 Australia licence",
          [f"{BEEAWARE}/pests/", f"{BEEAWARE}/pest_category/established-pests/",
           f"{BEEAWARE}/pest_category/exotic-pests/", f"{BEEAWARE}/biosecurity/", f"{BEEAWARE}/code-of-practice/",
           f"{BEEAWARE}/pollination/", f"{BEEAWARE}/industry/"],
          r"^https://beeaware\.org\.au/(archive-pest/[a-z0-9-]+|(biosecurity|code-of-practice|pollination|industry)"
          r"(/[a-z0-9-]+)*|background-to-beeaware|farm-biosecurity|national-bee-pest-surveillance-program)/$",
          "Plant Health Australia's honey bee pages, every page: each pest and disease of honey bees, established and "
          "exotic (American and European foulbrood, chalkbrood, sacbrood, nosema, small hive beetle, wax moth, braula "
          "fly, varroa and tropilaelaps mites, tracheal mite, Asian honey bees and hornets and others), with its "
          "signs, how it spreads and what to do; keeping bees healthy and inspecting hives; biosecurity for hives, "
          "vehicles and equipment; the Australian Honey Bee Industry Biosecurity Code of Practice, section by "
          "section; pollination of each crop, pesticides toxic to bees and what to do after a poisoning; and "
          "preparing for varroa.",
          "Copyright Plant Health Australia Limited (BeeAware, beeaware.org.au), licensed under the Creative Commons "
          "Attribution 3.0 Australia licence (https://creativecommons.org/licenses/by/3.0/au/); material of other "
          "contributors and trade marks are not covered. Reporting rules and contacts are for Australia: in another "
          "country, report a suspected exotic bee pest to your own agriculture department. " + SAFETY,
          depth=2, limit=200, content=(r'<div class="wrapper"[^>]*>', r'<div class="footer"'),
          drop=G.DROP + [r'<div class="breadcrumbs".*?</div>', r'<div id="gallery".*?<div class="introduction"'],
          units=[(r"/archive-pest/", "Bee pests and diseases"), (r"/biosecurity/", "Bee biosecurity"),
                 (r"/code-of-practice/", "Biosecurity Code of Practice"), (r"/pollination/", "Pollination"),
                 (r"/industry/", "The bee industry"), (r"", "About BeeAware")]),
]


# ====================================================================== CGSpace and CIP (CC BY, CC BY-SA)

def cg_meta(item, key, every=False):
    """One metadata field of a CGSpace item: its first value, or with every=True all its values joined by "; "."""
    values = [v.get("value", "") for v in (item.get("metadata") or {}).get(key) or []]
    return "; ".join(values) if every else (values[0] if values else "")


def cg_licence(rights):
    """(short licence, its address) of a CGSpace usage-rights value ("CC-BY-4.0" -> ("CC BY 4.0", deed)); the short
    form is "" for anything that is not CC BY, CC BY-SA or CC0 (NonCommercial, NoDerivatives, all rights reserved)."""
    import build_textbooks as B
    words = (rights or "").strip()
    if not re.match(r"(?i)^(CC-?BY(-SA)?([- ]\d\.\d)?(-IGO)?|CC0(-1\.0)?)$", words):
        return "", ""
    short = B.licence_short(words.replace("-", " ").replace("CC BY SA", "CC BY-SA"))
    if B.licence_kind(short) not in ("open", "share-alike"):
        return "", ""
    return short, (CC0_URL if short.startswith("CC0") else B._licence_address(short))


def cg_files(item_uuid, cache=None):
    """[{uuid, name, sizeBytes}] of the files in a CGSpace item's ORIGINAL bundle (from the programming interface,
    which CGSpace's robots.txt allows)."""
    import build_textbooks as B
    url = f"{CGSPACE}/server/api/core/items/{item_uuid}/bundles?embed=bitstreams&size=50"
    data = json.loads(B.fetch(url, cache))
    out = []
    for bundle in (data.get("_embedded") or {}).get("bundles") or []:
        if bundle.get("name") != "ORIGINAL":
            continue
        streams = ((bundle.get("_embedded") or {}).get("bitstreams") or {}).get("_embedded", {}).get("bitstreams", [])
        out += [{"uuid": s["uuid"], "name": s.get("name") or "", "sizeBytes": int(s.get("sizeBytes") or 0)}
                for s in streams]
    return out


def cg_book_maker(source, publisher_default, subject_default):
    """(make, sign) of one CGSpace item per key "farm:<source>:<handle>" (source "cgspace" or "cip")."""

    def make(name, work, cache=None, left_out=None, limit=None):
        import build_textbooks as B
        import directory_sources as D
        import formats_kit
        import publications_more as PM
        left_out = left_out if left_out is not None else []
        piece = name.split(":", 1)[1] if ":" in name else ""
        listed = items_of(source).get(piece)
        if not listed:
            left_out.append({"title": name, "reason": "Not in the snapshot (catalogues/farm_open.json)."})
            return None
        title = listed["title"]
        B.CRAWL_DELAY["cgspace.cgiar.org"] = max(B.CRAWL_DELAY.get("cgspace.cgiar.org", 0), 4)   # one at a time
        record_url = f"{CGSPACE}/server/api/core/items/{listed['uuid']}"
        if not D.readable(record_url, cache):
            left_out.append({"title": title, "reason": "CGSpace's robots.txt no longer allows its record, or shuts "
                             "out AI companies' readers."})
            return None
        item = json.loads(B.fetch(record_url, cache))
        licence, licence_url = cg_licence(cg_meta(item, "dcterms.license"))
        if not licence:
            rights = cg_meta(item, "dcterms.license") or "none"
            left_out.append({"title": title, "reason": f"Its record's licence ({rights}) is not CC BY or CC BY-SA; "
                             "the toolkit is sold, so it is not built."})
            return None
        if cg_meta(item, "dcterms.accessRights") != "Open Access":
            left_out.append({"title": title, "reason": "Its record is no longer marked Open Access."})
            return None
        files = cg_files(listed["uuid"], cache)
        pdfs = [f for f in files if f["name"].lower().endswith(".pdf")]
        if not pdfs:
            left_out.append({"title": title, "reason": "Its record has no PDF."})
            return None
        pdfs.sort(key=lambda f: (not re.search(r"(?i)(^|[^a-z])(eng?|english)([^a-z]|$)", f["name"]),
                                 -f["sizeBytes"]))
        stream = pdfs[0]
        if stream["sizeBytes"] > PM.PDF_MAX_BYTES:
            left_out.append({"title": title, "reason": "Its PDF is larger than this builder takes."})
            return None
        content = f"{CGSPACE}/server/api/core/bitstreams/{stream['uuid']}/content"
        if not D.readable(content, cache):
            left_out.append({"title": title, "reason": "robots.txt does not allow its file address."})
            return None
        os.makedirs(work, exist_ok=True)
        local = os.path.join(work, f"farm_{source}_{name_of(piece)}.pdf")
        if not os.path.exists(local):
            data = B.fetch(content, None, binary=True)
            if not data.startswith(b"%PDF"):
                left_out.append({"title": title, "reason": "Its file is not a PDF."})
                return None
            with open(local, "wb") as f:
                f.write(data)
        text = B.PdfText(local)
        sample = range(0, text.count, max(1, text.count // 20))
        if sum(1 for n in sample if len(" ".join(text.lines(n))) > 80) < 0.5 * len(sample):
            left_out.append({"title": title, "reason": "Most of its pages are scans without their words (no text "
                             "layer)."})
            return None
        publisher = cg_meta(item, "dcterms.publisher") or publisher_default
        subjects = [s for s in cg_meta(item, "dcterms.subject", every=True).split("; ") if s][:3]
        abstract = " ".join(cg_meta(item, "dcterms.abstract").split())
        description = (abstract[:700].rsplit(" ", 1)[0] + " ..." if len(abstract) > 700 else abstract) or \
            f"{title} ({publisher})."
        book = K.new_book(
            f"{PREFIX}_{source}_{name_of(piece)}", title, (subjects and subjects[0].capitalize()) or subject_default,
            GROUP, publisher, licence, licence_url, f"{CGSPACE}/handle/{listed['handle']}",
            f"{description} ({listed.get('kind', 'Manual')}, {publisher}, {cg_meta(item, 'dcterms.issued')[:4]}.)",
            f"From CGSpace, the open repository of the CGIAR research centres: {publisher}, licensed under "
            f"{licence} ({licence_url}). Pictures and material that the PDF credits to others keep their own "
            f"terms. " + SAFETY, country="International",
            authors=cg_meta(item, "dc.contributor.author", every=True),
            published=B.iso_date(cg_meta(item, "dcterms.issued")),
            changes="its PDF's text made into web pages, one per chapter of its bookmarks or ten pages at a time "
                    "(pictures left out)",
            original_pdf={"url": content, "size": os.path.getsize(local), "sha256": B.file_sha256(local)})
        book.originals = [{"url": f"{CGSPACE}/server/api/core/bitstreams/{f['uuid']}/content",
                           "kind": formats_kit.kind_of(f["name"]), "size": f["sizeBytes"]}
                          for f in files if f is not stream and formats_kit.kind_of(f["name"])]
        for i, (chapter, body, first, last) in enumerate(B.pdf_pages_html(local), 1):
            if chapter.startswith("Pages "):
                page_title = chapter if last > first else f"Page {first}"
            else:
                page_title = f"{chapter} (pages {first} to {last})" if last > first else f"{chapter} (page {first})"
            book.pages.append(B.Page(f"part-{i}-{B.slug(chapter, 40)}", page_title, body, i))
        if limit:
            book.pages = book.pages[:limit]
        book.version = f"CGSpace record {listed['handle']}, last modified {item.get('lastModified', '')[:10]}"
        return book

    def sign(name):
        """The weekly sign: the item's entry in the snapshot (no request: a thousand records are not asked every
        week). A new snapshot (tools/snapshot_farm_open.py) that changes an item's title or licence rebuilds it; the
        build itself always reads the record again."""
        listed = items_of(source).get(name.split(":", 1)[-1])
        return K.sha(listed) if listed else ""

    return make, sign


CGSPACE_BOOK, CGSPACE_SIGN = cg_book_maker("cgspace", "CGIAR", "Farming (CGIAR manuals)")
CIP_BOOK, CIP_SIGN = cg_book_maker("cip", "International Potato Center", "Potatoes and sweet potatoes")


# ====================================================================== Alberta (Open Government Licence - Alberta)

def alberta_page(slug):
    """The open.alberta.ca page of one publication."""
    return f"https://open.alberta.ca/publications/{slug}"


ALBERTA_NOTICE = ("Contains information licensed under the Open Government Licence - Alberta "
                  "(https://open.alberta.ca/licence). Laws, programs, prices and contacts are Alberta's and may have "
                  "changed since it was published. ")


def alberta_pdfs():
    """The PDF entries (build_textbooks.pdfdoc_book) of Alberta's guides, reference and educational material: the
    newest PDF on each publication's page, its licence line checked on that page at every build."""
    _facts, others = alberta_split()
    return [dict(group=GROUP, name=f"alberta_{name_of(p['slug'])}", title=f"{p['title']} (Alberta Agriculture)",
                 subject="Farming in Alberta", country="Canada", licence="OGL-Alberta", licence_url=OGL_ALBERTA,
                 publisher="Government of Alberta (agriculture ministry)", page=alberta_page(p["slug"]),
                 licence_page=alberta_page(p["slug"]), licence_text=ALBERTA_TEXT, pdf_pattern=r"/download/[^/]+\.pdf$",
                 level="reference", version=f"as published on {alberta_page(p['slug'])}",
                 description=f"{p['title']}: a {p['kind'].lower()} of the Government of Alberta's agriculture "
                             "ministry for farmers.", notice=ALBERTA_NOTICE + SAFETY)
            for p in others]


def alberta_fact_pieces():
    """{piece: [fact sheets]}: the Alberta fact sheets cut into books of FACTS_PER_BOOK."""
    facts, _others = alberta_split()
    return chunks(facts, FACTS_PER_BOOK)


def alberta_facts_book(name, work, cache=None, left_out=None, limit=None):
    """One book of Alberta agriculture fact sheets: each fact sheet's page is checked for the Open Government
    Licence - Alberta, then its newest PDF's text is one page of the book."""
    import build_textbooks as B
    import directory_sources as D
    import publications_more as PM
    left_out = left_out if left_out is not None else []
    piece = name.split(":", 1)[1] if ":" in name else ""
    sheets = alberta_fact_pieces().get(piece)
    if not sheets:
        left_out.append({"title": name, "reason": "Unknown piece."})
        return None
    if D.ai_refused(alberta_page(sheets[0]["slug"]), cache):
        left_out.append({"title": name, "reason": "open.alberta.ca's robots.txt shuts out AI companies' readers or "
                         "says ai-train=no; it is not read."})
        return None
    first, last = sheets[0]["title"][:1].upper(), sheets[-1]["title"][:1].upper()
    book = K.new_book(f"{PREFIX}_alberta_factsheets_{piece}", f"Alberta agriculture fact sheets, part {piece} "
                      f"(titles {first} to {last})", "Farming in Alberta", GROUP,
                      "Government of Alberta (agriculture ministry)", "OGL-Alberta", OGL_ALBERTA,
                      "https://open.alberta.ca/publications",
                      f"{len(sheets)} short fact sheets of the Government of Alberta's agriculture ministry for "
                      "farmers (crops, livestock, soil and water, farm buildings, food processing and farm business), "
                      "each on its own page.", ALBERTA_NOTICE + SAFETY, country="Canada",
                      changes="each fact sheet's PDF made into one web page (pictures left out)")
    for number, sheet in enumerate(sheets[:limit] if limit else sheets, 1):
        page = alberta_page(sheet["slug"])
        if not B.allowed_by_robots(page, cache):
            left_out.append({"title": sheet["title"], "reason": "robots.txt does not allow its page."})
            continue
        try:
            text = B.fetch(page, cache)
        except (urllib.error.URLError, OSError) as e:
            left_out.append({"title": sheet["title"], "reason": f"Its page could not be read ({e})."})
            continue
        words = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text)).split())
        if not re.search(ALBERTA_TEXT, words):
            left_out.append({"title": sheet["title"], "reason": "Its page no longer states the Open Government "
                             "Licence - Alberta."})
            continue
        pdf = B.newest_pdf(text, page, r"/download/[^/]+\.pdf$")
        if not pdf:
            left_out.append({"title": sheet["title"], "reason": "Its page links no PDF."})
            continue
        body, _count = PM.pdf_item_body(pdf, cache, left_out, sheet["title"])
        if not body:
            continue
        body = f'<p>Original: <a href="{B.esc(page)}">{B.esc(page)}</a></p>' + body
        book.pages.append(B.Page(f"{number:03d}-{B.slug(sheet['title'], 50)}", sheet["title"], body, 0, ""))
        book.originals.append({"url": pdf, "kind": "pdf"})
    return book


def alberta_facts_sign(name):
    """The weekly sign: the list of the piece's fact sheets (a new snapshot that changes it rebuilds the book)."""
    sheets = alberta_fact_pieces().get(name.split(":", 1)[-1])
    return K.sha(sheets) if sheets else ""


# ====================================================================== old seed and nursery catalogues

def seed_pieces():
    """{piece: [catalogues]}: the old seed catalogues of the snapshot (sorted by date) in books of SEEDS_PER_BOOK."""
    return chunks(snapshot().get("seeds", []), SEEDS_PER_BOOK)


def seeds_book(name, work, cache=None, left_out=None, limit=None):
    """One book of old seed and nursery catalogues: each catalogue's Internet Archive record is read (its date must
    be before 1931) and its machine-read text is one page."""
    import build_textbooks as B
    import directory_sources as D
    import publications_more as PM
    left_out = left_out if left_out is not None else []
    piece = name.split(":", 1)[1] if ":" in name else ""
    items = seed_pieces().get(piece)
    if not items:
        left_out.append({"title": name, "reason": "Unknown piece."})
        return None
    if D.ai_refused(f"{IA}/metadata/x", cache):
        left_out.append({"title": name, "reason": "archive.org's robots.txt shuts out AI companies' readers."})
        return None
    years = f"{items[0]['date']} to {items[-1]['date']}"
    book = K.new_book(f"{PREFIX}_seed_catalogues_{piece}", f"Old seed and nursery catalogues, {years} (part {piece})",
                      "Seed catalogues and old (heirloom) varieties", GARDEN,
                      "Seed companies and nurseries of their time; scanned by the USDA National Agricultural Library",
                      OLD_LICENCE, OLD_URL, f"{IA}/details/usdanationalagriculturallibrary",
                      f"{len(items)} old catalogues of vegetable and fruit seeds and plants, {years}, from the USDA "
                      "National Agricultural Library's collection: the varieties each seed company or nursery "
                      "offered, how it described them (often with growing hints), and its prices. Useful for the "
                      "history and names of old (heirloom) varieties. Each catalogue is one page of machine-read "
                      "text.",
                      "Old catalogues in the US public domain (published before 1931), read from their Internet "
                      "Archive scans: the machine-read text has the scanner's mistakes and their pictures are left "
                      "out. Prices, addresses and the claims of the time are long out of date; old catalogues "
                      "sometimes name seed treatments and garden chemicals now banned. " + SAFETY,
                      changes="each catalogue's machine-read text made into one web page (pictures left out)",
                      published=items[-1]["date"])
    skipped = 0
    for number, cat in enumerate(items[:limit] if limit else items, 1):
        ident = cat["identifier"]
        try:
            record = json.loads(B.fetch(f"{IA}/metadata/{urllib.parse.quote(ident)}", cache))
        except (urllib.error.URLError, OSError, ValueError):
            skipped += 1
            continue
        meta = record.get("metadata") or {}
        year = re.match(r"\d{4}", str(meta.get("date") or ""))
        if not year or int(year.group(0)) >= 1931:
            left_out.append({"title": cat["title"], "reason": "Its Internet Archive record does not show it was "
                             f"published before 1931 ({meta.get('date') or 'no date'})."})
            continue
        txt = next((f.get("name", "") for f in record.get("files") or []
                    if str(f.get("name", "")).endswith("_djvu.txt")), "")
        if not txt:
            skipped += 1
            continue
        address = f"{IA}/download/{urllib.parse.quote(ident)}/{urllib.parse.quote(txt)}"
        try:
            text = B.fetch(address, cache)
        except (urllib.error.URLError, OSError):
            skipped += 1
            continue
        if len(text.split()) < 30:
            skipped += 1
            continue
        publisher = str(meta.get("publisher") or "")
        head = K.dl([("Published", f"{publisher} ({year.group(0)})" if publisher else year.group(0)),
                     ("Internet Archive", f"{IA}/details/{ident}")])
        page_title = f"{cat['title']} ({year.group(0)})"
        book.pages.append(B.Page(f"{number:03d}-{B.slug(cat['title'], 50)}", page_title,
                                 head + PM.pre_html(text), 0, ""))
        book.originals.append({"url": f"{IA}/details/{ident}", "kind": "page"})
        book.originals.append({"url": address, "kind": "txt"})
    if skipped:
        left_out.append({"title": book.title, "reason": f"{skipped} catalogues had no readable text."})
    return book


def seeds_sign(name):
    """The weekly sign: the piece's list of catalogues (they are old and do not change)."""
    return K.sha(seed_pieces().get(name.split(":", 1)[-1]))


# ====================================================================== keys

def cgspace_keys():
    """Every farm:cgspace:<handle> key of the snapshot."""
    return [f"{PREFIX}:cgspace:{p}" for p in items_of("cgspace")]


def cip_keys():
    """Every farm:cip:<handle> key of the snapshot."""
    return [f"{PREFIX}:cip:{p}" for p in items_of("cip")]


def alberta_keys():
    """Every Alberta key: the fact sheet books, then one key per guide, reference or educational publication."""
    return [f"{PREFIX}:alberta_factsheets:{p}" for p in alberta_fact_pieces()] + \
        [f"{PREFIX}:{e['name']}" for e in alberta_pdfs()]


def seed_keys():
    """Every farm:seeds:<n> key."""
    return [f"{PREFIX}:seeds:{p}" for p in seed_pieces()]


def all_keys():
    """Every key of this module."""
    return [f"{PREFIX}:beeaware"] + cip_keys() + cgspace_keys() + alberta_keys() + seed_keys()


def chunk_words():
    """{"farm-cgspace-1": first CHUNK CGSpace keys, ...}, and the same for every key ("farm-open-1" ...), so a request
    stays within one workflow run's 256 jobs."""
    words = {}
    for word, keys in (("farm-cgspace", cgspace_keys), ("farm-open", all_keys)):
        for n, i in enumerate(range(0, len(keys()), CHUNK)):
            words[f"{word}-{n + 1}"] = (lambda k=keys, a=i: k()[a:a + CHUNK])
    return words


MAKERS = {"cgspace": (CGSPACE_BOOK, CGSPACE_SIGN), "cip": (CIP_BOOK, CIP_SIGN),
          "alberta_factsheets": (alberta_facts_book, alberta_facts_sign), "seeds": (seeds_book, seeds_sign)}
PIECES = {"cgspace": lambda: list(items_of("cgspace")), "cip": lambda: list(items_of("cip")),
          "alberta_factsheets": lambda: list(alberta_fact_pieces()), "seeds": lambda: list(seed_pieces())}
# (every word stays within one workflow run's 256 jobs: the whole module and CGSpace only in numbered blocks)
WORDS = {"farm-bees": lambda: [f"{PREFIX}:beeaware"], "farm-cip": cip_keys, "farm-alberta": alberta_keys,
         "farm-seeds": seed_keys, **chunk_words()}
COLLECTION = K.Collection(PREFIX, GROUP, guides=GUIDES, pdfs=alberta_pdfs(), makers=MAKERS, pieces=PIECES,
                          words=WORDS)

LICENCE_LINES = {
    "farm_beeaware": "beeaware.org.au/copyright/ (checked 2026-12-05 and at every build): \"With the exception of any "
                     "material protected by a trade mark and except where otherwise indicated, this website is "
                     "licensed under a Creative Commons Attribution 3.0 Australia licence.\" robots.txt: "
                     "\"User-agent: * Disallow: /wp-admin/\"; no AI rules.",
    "farm_cgspace": "cgspace.cgiar.org: each item's record (dcterms.license, read at every build), for example "
                    "\"CC-BY-4.0\"; only CC BY, CC BY-SA and CC0 records that are \"Open Access\" are built. "
                    "robots.txt (checked 2026-12-05) blocks only old named crawlers and the search pages, allows "
                    "/server/api/ for every reader, names no AI company's reader and has no content signals. Its item "
                    "web pages answered \"429 Too Many Requests\", so only the programming interface is read, four "
                    "seconds apart.",
    "farm_cip": "cipotato.org/publications/ (checked 2026-12-05): \"This publication is copyrighted by the "
                "International Potato Center (CIP). It is licensed for use under the Creative Commons Attribution 4.0 "
                "International License\"; each item's own CGSpace record is read at every build as for farm_cgspace. "
                "cipotato.org's robots.txt: \"User-agent: * Disallow:\" (Crawl-delay 10); no AI rules.",
    "farm_alberta": "open.alberta.ca publication pages: \"Usage / Licence Licence Open Government Licence - Alberta\", "
                    "read on each page at every build (checked 2026-12-05). robots.txt disallows /api/, /revision/, "
                    "/dataset/rate/ and dataset histories (Crawl-delay 10); only publication pages, list pages and "
                    "their PDFs are read. No AI rules.",
    "farm_seeds": "archive.org items of the collection usdanationalagriculturallibrary: \"The contributing institution "
                  "believes that this item is not in copyright\", and each item's record date before 1931 (checked at "
                  "every build). archive.org's robots.txt allows the files; no AI rules (checked 2026-12-05).",
}

NOT_INCLUDED = [
    ("Farm Radio International radio scripts and resource packs (scripts.farmradio.fm)", "No open licence was found: "
     "the script pages, the About page and farmradio.org all say \"© 2026 Farm Radio International. All Rights "
     "Reserved.\" and no Creative Commons statement could be found (checked 2026-12-05); the Word copies are on a "
     "host whose robots.txt says \"Disallow: /\". Index: https://scripts.farmradio.fm/"),
    ("Virginia Cooperative Extension publications (pubs.ext.vt.edu)", "\"Virginia Cooperative Extension materials are "
     "available for public use, reprint, or citation without further permission, provided the use includes credit "
     "...\": reprinting is allowed, but changes (the library turns books into web pages) are not clearly allowed, and "
     "some titles are sold (checked 2026-12-05). Index: https://www.pubs.ext.vt.edu/"),
    ("WorldFish Digital Archive (digitalarchive.worldfishcenter.org)", "Its robots.txt shuts out AI companies' "
     "readers and says \"ai-train=no\", so the sold Toolkit does not read it (checked 2026-12-05). WorldFish manuals "
     "that WorldFish also deposited in CGSpace under CC BY are built from CGSpace. Index: "
     "https://digitalarchive.worldfishcenter.org/"),
    ("Poultry Hub Australia (poultryhub.org)", "No licence: its disclaimer only says \"we impose no terms and "
     "conditions on your use of it\" and asks for acknowledgement; no grant of copyright permission for commercial "
     "use or changes was found (checked 2026-12-05). Index: https://www.poultryhub.org/"),
    ("BeeAware's Biosecurity Manual for Beekeepers (Plant Health Australia)", "\"released under a Creative Commons "
     "Attribution-Non-Commercial-No Derivatives 4.0 International licence\": not for a sold library. Index: "
     "https://beeaware.org.au/"),
    ("CGSpace items under CC BY-NC, CC BY-NC-SA, CC BY-ND, CC BY-NC-ND, \"Copyrighted; all rights reserved\" or "
     "\"Other\"", "Not open enough for the sold Toolkit (NonCommercial or NoDerivatives) or no licence; the personal "
     "library may take them. Items in other languages than English are not listed yet. Index: "
     "https://cgspace.cgiar.org/"),
    ("Alberta agriculture publications under the Alberta King's Printer Terms of Use or with no licence, and the "
     "older ministries' reports, statistics and serials", "Only Open Government Licence - Alberta fact sheets, guides, "
     "reference and educational material for farmers are built. Index: https://open.alberta.ca/publications"),
    ("The other old seed catalogues (about 72,000 more: flowers only, after 1930, or less read)", "Too many for one "
     "go; catalogues dated 1931 or later may still be in copyright in the US. The 1,000 most-read vegetable and fruit "
     "catalogues before 1931 are built. Index: https://archive.org/details/usdanationalagriculturallibrary"),
]


def main(argv=None):
    """The command line (see the module docstring)."""
    return K.main_for(COLLECTION, __doc__, argv)


if __name__ == "__main__":
    sys.exit(main())
