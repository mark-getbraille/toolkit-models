"""Government reference works from the research note of 2026-11-28 (group A: clearly free to redistribute, so they
may go into the toolkit, which is sold), in the existing groups "Reference, health and safety", "Reference, science
you can use", "Reference, weather, rocks and the sky", "Reference, trades and workplace safety" and "Reference, world
geography". Keys: govref:<name>. Request words (each at most 256 jobs):
  govref-health      Medical Subject Headings (MeSH, every heading with its definition), MyHealthfinder's
                     prevention topics, NIAID's diseases and conditions, NIEHS's environmental health topics and
                     NHGRI's Talking Glossary of genetic terms
  govref-science     EIA's Energy Explained, the National Weather Service glossary, NOAA's space weather phenomena
                     and the Met Office's "Learn about" pages
  govref-safety      the UK Health and Safety Executive's guidance (six books, by the first letter of the address)
  govref-places      OS Open Names: the named places, hills and waters of Great Britain, one page per county
  gov-refs           every book of this module, with the index

What this module builds, in plain words, each IN FULL:
  - MeSH (Medical Subject Headings), the US National Library of Medicine's medical vocabulary: every heading with its
    plain definition (scope note), its other names, its place in the tree and its "see also" headings, from NLM's
    yearly XML file (desc<year>.gz), alphabetically. A US government work; NLM's terms ask that NLM is named as the
    source and that nothing implies NLM endorses the toolkit (both in the notice).
  - MyHealthfinder (HHS Office of Disease Prevention and Health Promotion): its prevention topics from its free API
    (version 4), every section of each; its logo and address are shown on every page, as its terms ask.
  - NIAID diseases and conditions, NIEHS environmental health topics, NHGRI's Talking Glossary of Genetic Terms: US
    government works, text only (their pictures are not taken).
  - EIA Energy Explained, the NWS glossary (more than 2,000 terms), NOAA's Space Weather Prediction Center
    phenomena: US government works.
  - Met Office "Learn about" pages (weather, climate, space weather, forecasting) and HSE guidance: Open Government
    Licence v3.0 (UK).
  - OS Open Names (Ordnance Survey): every named populated place, hill, valley, lake, river and other named feature
    of Great Britain (roads and postcodes left out), with its kind, its nearest town or village, its district and
    postcode district, and its grid position; one page per county or unitary authority. Open Government Licence.
  - govref:index, the guide to these books (facts and links, CC0).

Not built (NOT_INCLUDED), each with the reason: NINDS, NIBIB, the Storm Prediction Center's Tornado FAQ and the Fire
Effects Information System (their robots.txt does not allow the library's reader), GARD (its pages mix in data from
Orphanet and OMIM, whose terms differ), GeoNames (its download site's robots.txt says "Disallow: /"), the Canadian
Geographical Names files (they answer programs "403"), the NAL Agricultural Thesaurus (a bot check), the Smithsonian
Open Access records and the NASA History books (not built in this pass).

Run from the repository's folder:
  python3 textbooks/gov_refs.py govref:index --out build/textbooks
  python3 textbooks/gov_refs.py govref:myhealthfinder --out build/textbooks --limit 3
  python3 textbooks/gov_refs.py --list gov-refs
"""

import csv
import gzip
import html
import io
import json
import os
import re
import sys
import urllib.error
import xml.etree.ElementTree as ET
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import open_refs_kit as G  # noqa: E402
import practical_index as X  # noqa: E402
import refs_kit as K  # noqa: E402

PREFIX = "govref"
GROUP = "health"
GROUPS = {}                     # every group used here already exists

# ====================================================================== MeSH

MESH_FOLDER = "https://nlmpubs.nlm.nih.gov/projects/mesh/MESH_FILES/xmlmesh/"
MESH_TERMS = "https://www.nlm.nih.gov/databases/download/terms_and_conditions_mesh.html"
MESH_TERMS_TEXT = r"NLM freely provides MeSH data"
MESH_NOTICE = ("Courtesy of the U.S. National Library of Medicine: Medical Subject Headings (MeSH), a work of the US "
               "government. NLM is the source of this data; this copy is not endorsed by NLM, and the toolkit's "
               "selection and layout are not NLM's. MeSH is updated every year; check the current headings at "
               "meshb.nlm.nih.gov.")


def mesh_newest(cache=None):
    """The address of the newest desc<year>.gz in NLM's folder ("" when none is listed)."""
    import build_textbooks as B
    if not K.readable(MESH_FOLDER, cache):
        return ""
    names = sorted(set(re.findall(r"desc(\d{4})\.gz", B.fetch(MESH_FOLDER, cache))))
    return f"{MESH_FOLDER}desc{names[-1]}.gz" if names else ""


def mesh_records(path, limit=None):
    """[(heading, {ui, note, terms, trees, see})] of a MeSH descriptor file (gzip XML), read as a stream."""
    out = []
    with gzip.open(path) as f:
        for _event, el in ET.iterparse(f):
            if el.tag != "DescriptorRecord":
                continue
            name = (el.findtext("DescriptorName/String") or "").strip()
            notes, terms = [], []
            for concept in el.iter("Concept"):
                note = " ".join((concept.findtext("ScopeNote") or "").split())
                if note and concept.get("PreferredConceptYN") == "Y":
                    notes.insert(0, note)
                elif note:
                    notes.append(note)
                terms += [(t.findtext("String") or "").strip() for t in concept.iter("Term")]
            see = [(s.findtext("DescriptorReferredTo/DescriptorName/String") or "").strip()
                   for s in el.iter("SeeRelatedDescriptor")]
            out.append((name, {"ui": el.findtext("DescriptorUI") or "", "notes": notes,
                               "terms": [t for t in dict.fromkeys(terms) if t and t != name],
                               "trees": [t.text for t in el.iter("TreeNumber") if t.text],
                               "see": [s for s in see if s]}))
            el.clear()
            if limit and len(out) >= limit:
                break
    return out


def mesh_entry_html(name, rec, where):
    """The page part of one heading: its definition, other names, tree numbers and "see also" links."""
    import wordnet_dict as W
    esc = html.escape

    def link(word):
        target = where.get(word)
        return f'<a href="{target[0]}#{target[1]}">{esc(word)}</a>' if target else esc(word)
    parts = [f'<h2 id="{W.anchor(name)}">{esc(name)}</h2>']
    for note in rec["notes"] or ["(No definition is given for this heading.)"]:
        parts.append(f"<p>{esc(note)}</p>")
    if rec["terms"]:
        parts.append("<p>Other names: " + esc("; ".join(rec["terms"])) + "</p>")
    if rec["see"]:
        parts.append("<p>See also: " + ", ".join(link(s) for s in rec["see"]) + "</p>")
    if rec["trees"]:
        parts.append(f"<p>Tree numbers: {esc(', '.join(rec['trees']))}. MeSH number {esc(rec['ui'])}.</p>")
    return "\n".join(parts)


def mesh_book(name, work, cache=None, left_out=None, limit=None):
    """govref:mesh: every heading of the newest MeSH file, alphabetically (pages planned as WordNet's are)."""
    import build_textbooks as B
    import wordnet_dict as W
    left_out = left_out if left_out is not None else []
    if not G.licence_still_stated(MESH_TERMS, MESH_TERMS_TEXT, cache):
        left_out.append({"title": "MeSH", "reason": "NLM's terms page no longer says what was checked."})
        return None
    url = mesh_newest(cache)
    if not url:
        left_out.append({"title": "MeSH", "reason": "NLM's folder lists no descriptor file now."})
        return None
    year = re.search(r"desc(\d{4})", url).group(1)
    path = K.download_file(url, cache, f"mesh_desc{year}.gz")
    records = dict(mesh_records(path, limit * 50 if limit else None))
    pages = W.plan_pages(records)
    where = {w: (p, W.anchor(w)) for _u, p, words in pages for w in words}
    book = K.new_book(f"{PREFIX}_mesh", f"Medical Subject Headings (MeSH) {year}", "Medical terms (vocabulary)",
                      GROUP, "U.S. National Library of Medicine (NLM)", K.US_GOV, K.US_GOV_URL,
                      "https://www.nlm.nih.gov/mesh/meshhome.html",
                      f"The National Library of Medicine's Medical Subject Headings for {year}, in full: "
                      f"{len(records):,} headings, each with its plain definition, its other names, its place in "
                      "the MeSH tree and its related headings. Look a term up with the book's search, or browse "
                      "alphabetically.", MESH_NOTICE,
                      changes="NLM's XML file written out as a dictionary, alphabetically")
    for _n, (unit, path_, words) in enumerate(pages[:limit] if limit else pages, 1):
        title = words[0] if len(words) == 1 else f"{words[0]} to {words[-1]}"
        book.pages.append(B.Page(path_, title, "\n".join(mesh_entry_html(w, records[w], where) for w in words),
                                 0, unit))
        for w in words:
            book.redirects.append((f"term/{w}", w, path_))
    book.published = year
    book.version = f"MeSH {year} ({url.rsplit('/', 1)[-1]})"
    book.originals = [{"url": url, "kind": "zip"}, {"url": MESH_TERMS, "kind": "html"}]
    return book


def mesh_sign(name):
    """The weekly sign: the newest file's address and its date on NLM's server."""
    url = mesh_newest()
    return K.sha(url, K.last_modified(url)) if url else ""


# ====================================================================== MyHealthfinder

MYHF_API = "https://odphp.health.gov/myhealthfinder/api/v4"
MYHF_TERMS = ("https://odphp.health.gov/our-work/national-health-initiatives/health-literacy/consumer-health-content/"
              "free-web-content/apis-developers/terms-use")
MYHF_TERMS_TEXT = r"must display the\s+MyHealthfinder logo and URL"
MYHF_URL = "https://odphp.health.gov/myhealthfinder"
MYHF_NOTICE = ("Content source: MyHealthfinder, https://odphp.health.gov/myhealthfinder (Office of Disease Prevention "
               "and Health Promotion, US Department of Health and Human Services), shown with its logo on every page "
               "as its terms of use ask. A US government work; not medical advice for you: ask your doctor or nurse.")
LOGO_PATH = "media/myhealthfinder-logo.svg"


def myhf_json(url, cache=None):
    """The JSON answer of one API address."""
    import build_textbooks as B
    return json.loads(B.fetch(url, cache))


def myhf_topics(cache=None):
    """[(id, title)] of every English topic."""
    data = myhf_json(f"{MYHF_API}/itemlist.json?Type=topic", cache)
    return [(i["Id"], i["Title"]) for i in data["Result"]["Items"]["Item"]]


def myhf_book(name, work, cache=None, left_out=None, limit=None):
    """govref:myhealthfinder: every topic, each a page with all its sections, the logo and address on top."""
    import build_textbooks as B
    import refs_common as R
    left_out = left_out if left_out is not None else []
    if not G.licence_still_stated(MYHF_TERMS, MYHF_TERMS_TEXT, cache):
        left_out.append({"title": "MyHealthfinder", "reason": "Its API terms no longer say what was checked."})
        return None
    if not R.api_readable(f"{MYHF_API}/itemlist.json", cache):
        left_out.append({"title": "MyHealthfinder", "reason": "Its robots.txt does not allow the API."})
        return None
    book = K.new_book(f"{PREFIX}_myhealthfinder", "MyHealthfinder: prevention and wellness topics", "Health "
                      "(prevention)", GROUP, "Office of Disease Prevention and Health Promotion (ODPHP), US "
                      "Department of Health and Human Services", K.US_GOV, K.US_GOV_URL, MYHF_URL,
                      "MyHealthfinder's plain-language topics on staying healthy: screenings, vaccines, heart "
                      "health, healthy eating, physical activity, mental health, pregnancy, children's and older "
                      "adults' health, each with the basics and the steps to take.", MYHF_NOTICE,
                      changes="the API's topics made into web pages")
    topics = myhf_topics(cache)
    if limit:
        topics = topics[:limit]
    logo = ""
    for number, (tid, title) in enumerate(topics, 1):
        try:
            res = myhf_json(f"{MYHF_API}/topicsearch.json?TopicId={tid}", cache)["Result"]["Resources"]["Resource"][0]
        except (urllib.error.URLError, OSError, KeyError, IndexError, ValueError):
            left_out.append({"title": title, "reason": "The API did not give this topic."})
            continue
        if not logo and res.get("HealthfinderLogo"):
            try:
                book.resources[LOGO_PATH] = (B.fetch(res["HealthfinderLogo"], cache, binary=True), "image/svg+xml")
                logo = LOGO_PATH
            except (urllib.error.URLError, OSError):
                pass
        picture = f'<img src="{logo}" alt="MyHealthfinder logo"> ' if logo else ""
        head = f'<p>{picture}Content source: MyHealthfinder, <a href="{MYHF_URL}">{MYHF_URL}</a>.</p>'
        body = [head]
        for section in (res.get("Sections") or {}).get("section", []):
            body.append(f"<h2>{html.escape(section.get('Title', ''))}</h2>")
            body.append(B._Cleaner({}, res.get("AccessibleVersion") or MYHF_URL).clean(section.get("Content", "")))
        if res.get("AccessibleVersion"):
            body.append(f'<p>Original: <a href="{html.escape(res["AccessibleVersion"])}">'
                        f'{html.escape(res["AccessibleVersion"])}</a></p>')
            book.originals.append({"url": res["AccessibleVersion"], "kind": "html"})
        book.pages.append(B.Page(f"{number:03d}-{B.slug(title, 50)}", title, "\n".join(body), 0,
                                 res.get("Categories", "") or ""))
    return book


def myhf_sign(name):
    """The weekly sign: the list of topics, and the month."""
    import directory_sources as D
    return K.sha(myhf_topics(), D.month_token())


# ====================================================================== OS Open Names

OS_DOWNLOAD = "https://api.os.uk/downloads/v1/products/OpenNames/downloads?area=GB&format=CSV&redirect"
OS_PRODUCT = "https://api.os.uk/downloads/v1/products/OpenNames"
OS_LICENCE_PAGE = "http://os.uk/opendata/licence"
OS_KEEP = {"populatedPlace", "landform", "hydrography", "other"}
OS_NOTICE = ("Contains OS data © Crown copyright and database right; licensed under the Open Government Licence v3.0 "
             "(https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Positions are British "
             "National Grid metres (easting, northing).")


def os_rows(path, limit=None):
    """{county: [row dict]} of the OS Open Names CSV zip: the kinds in OS_KEEP (postcodes and roads left out)."""
    by_county = {}
    with zipfile.ZipFile(path) as z:
        header = z.read("Doc/OS_Open_Names_Header.csv").decode("utf-8-sig").strip().split(",")
        for member in sorted(n for n in z.namelist() if n.startswith("Data/") and n.endswith(".csv")):
            for row in csv.reader(io.TextIOWrapper(z.open(member), "utf-8-sig")):
                r = dict(zip(header, row))
                if r.get("TYPE") not in OS_KEEP or r.get("LOCAL_TYPE") == "Postcode":
                    continue
                county = r.get("COUNTY_UNITARY") or r.get("DISTRICT_BOROUGH") or r.get("REGION") or "Other"
                by_county.setdefault((r.get("COUNTRY", ""), county), []).append(r)
            if limit and len(by_county) >= limit:
                break
    return by_county


def os_page_html(rows):
    """One county's page: its names by kind, each with its nearest place, district, postcode district and position."""
    esc = html.escape
    by_kind = {}
    for r in rows:
        by_kind.setdefault(r["LOCAL_TYPE"] or r["TYPE"], []).append(r)
    out = []
    for kind in sorted(by_kind):
        out.append(f"<h2>{esc(kind)}</h2><ul>")
        for r in sorted(by_kind[kind], key=lambda r: r["NAME1"].lower()):
            name = r["NAME1"] + (f" ({r['NAME2']})" if r.get("NAME2") else "")
            bits = [b for b in (r.get("POPULATED_PLACE") and f"near {r['POPULATED_PLACE']}",
                                r.get("DISTRICT_BOROUGH"), r.get("POSTCODE_DISTRICT") and
                                f"postcode district {r['POSTCODE_DISTRICT']}") if b]
            out.append(f"<li>{esc(name)}: {esc('; '.join(bits) + '; ' if bits else '')}grid position "
                       f"{esc(r['GEOMETRY_X'])} E, {esc(r['GEOMETRY_Y'])} N</li>")
        out.append("</ul>")
    return "".join(out)


def os_book(name, work, cache=None, left_out=None, limit=None):
    """govref:os_open_names: one page per county or unitary authority, by country."""
    import build_textbooks as B
    left_out = left_out if left_out is not None else []
    if not G.licence_still_stated(OS_LICENCE_PAGE, r"Open Government Licence", cache):
        left_out.append({"title": "OS Open Names", "reason": "The OS open data licence page no longer names the Open "
                         "Government Licence."})
        return None
    import refs_common as R
    if not R.api_readable(OS_PRODUCT, cache):
        left_out.append({"title": "OS Open Names", "reason": "The OS download service does not allow programs."})
        return None
    product = json.loads(B.fetch(OS_PRODUCT, cache))
    path = K.download_file(OS_DOWNLOAD, cache, f"os_open_names_{product.get('version', 'new')}.zip")
    with zipfile.ZipFile(path) as z:
        licence = z.read("Doc/licence.txt").decode("utf-8", "replace")
    if "os.uk/opendata/licence" not in licence:
        left_out.append({"title": "OS Open Names", "reason": "The download's licence file no longer points to the OS "
                         "open data licence."})
        return None
    counties = os_rows(path, limit)
    book = K.new_book(f"{PREFIX}_os_open_names", "OS Open Names: named places of Great Britain", "Place names "
                      "(Great Britain)", "geography", "Ordnance Survey", "OGL-UK-3.0", G.OGL_UK,
                      "https://www.ordnancesurvey.co.uk/products/os-open-names",
                      "Ordnance Survey's gazetteer of Great Britain: every named city, town, village and hamlet, "
                      "hill, mountain, valley, river, lake, bay and other named feature (roads and postcodes left "
                      "out), each with its nearest town or village, district, postcode district and grid position; "
                      "one page per county or unitary authority, by country.", OS_NOTICE, country="United Kingdom",
                      changes="the CSV files grouped into one page per county, by kind of feature")
    for n, ((country, county), rows) in enumerate(sorted(counties.items()), 1):
        book.pages.append(B.Page(f"{n:03d}-{B.slug(county, 50)}", f"{county} ({country})", os_page_html(rows), 0,
                                 country))
    book.published = product.get("version", "")
    book.version = f"OS Open Names {product.get('version', '')}"
    book.originals = [{"url": OS_PRODUCT, "kind": "html"}]
    return book


def os_sign(name):
    """The weekly sign: the product's version."""
    import build_textbooks as B
    try:
        return json.loads(B.fetch(OS_PRODUCT, None)).get("version", "")
    except (urllib.error.URLError, OSError, ValueError):
        return ""


# ====================================================================== web guides

US_HEALTH_GUIDES = [
    K.guide(GROUP, "niaid_diseases_conditions", "NIAID: diseases and conditions", "Infectious and immune diseases",
            "National Institute of Allergy and Infectious Diseases (NIH)", "https://www.niaid.nih.gov/diseases-"
            "conditions", r"^https://www\.niaid\.nih\.gov/diseases-conditions/[a-z0-9-]+$",
            "NIAID's pages on infectious, immune and allergic diseases: HIV, tuberculosis, malaria, influenza, "
            "COVID-19, asthma, food allergy, autoimmune diseases and many more, with their causes, prevention, "
            "treatment and research.", "Text prepared by NIAID (public domain); its pictures are not included.",
            limit=400),
    K.guide(GROUP, "niehs_health_topics", "NIEHS: environmental health topics", "Environmental health",
            "National Institute of Environmental Health Sciences (NIH)", "https://www.niehs.nih.gov/health/topics",
            r"^https://www\.niehs\.nih\.gov/health/topics/[a-z0-9-]+(/[a-z0-9-]+)*$",
            "NIEHS's topics on health and the environment: air pollution, lead, mould, pesticides, climate and "
            "health, endocrine disruptors and other agents, conditions and the people most at risk.",
            "A work of the National Institute of Environmental Health Sciences (public domain); its pictures are "
            "not included.", depth=2, follow=r"^https://www\.niehs\.nih\.gov/health/topics/[a-z0-9-]+$", limit=300),
    K.guide(GROUP, "nhgri_talking_glossary", "Talking Glossary of Genomic and Genetic Terms (NHGRI)", "Genetics "
            "(glossary)", "National Human Genome Research Institute (NIH)", "https://www.genome.gov/genetics-"
            "glossary", r"^https://www\.genome\.gov/genetics-glossary/[A-Za-z0-9-]+$",
            "NHGRI's glossary of genetics: about 250 terms, from allele and chromosome to whole genome sequencing, "
            "each explained in plain words by a scientist.", "Information from the National Human Genome Research "
            "Institute (genome.gov), in the public domain; NHGRI asks to be acknowledged as its source.", limit=400),
]

SCIENCE_GUIDES = [
    K.guide("scienceuse", "eia_energy_explained", "Energy Explained (US Energy Information Administration)",
            "Energy", "US Energy Information Administration (EIA)", "https://www.eia.gov/energyexplained/",
            r"^https://www\.eia\.gov/energyexplained/[a-z0-9-]+/([a-z0-9-]+\.php)?$",
            "EIA's plain guide to energy: what energy is, oil, gasoline, diesel, natural gas, coal, nuclear, "
            "electricity, hydropower, solar, wind, geothermal and biomass, energy and the environment, and using and "
            "saving energy at home.", "A work of the US Energy Information Administration (public domain).", depth=2,
            follow=r"^https://www\.eia\.gov/energyexplained/[a-z0-9-]+/$", limit=300,
            licence_page="https://www.eia.gov/about/copyrights_reuse.php",
            licence_text=r"U\.S\. government publications are in the public domain"),
    K.us_web("earthsky", name="nws_glossary", title="National Weather Service glossary", subject="Weather (glossary)",
             publisher="NOAA National Weather Service", source="https://forecast.weather.gov/glossary.php",
             urls=["https://forecast.weather.gov/glossary.php?letter=number"] +
             [f"https://forecast.weather.gov/glossary.php?letter={c}" for c in "abcdefghijklmnopqrstuvwxyz"],
             pages=r"^https://forecast\.weather\.gov/glossary\.php\?letter=[a-z]+$", content=G.BODY,
             crawl=[("https://forecast.weather.gov/glossary.php?letter=a", 0)], limit=40,
             description="More than 2,000 terms, phrases and abbreviations the National Weather Service uses in its "
                         "forecasts and warnings, one page per letter.",
             notice="A work of NOAA's National Weather Service (public domain)."),
    K.guide("earthsky", "swpc_space_weather_phenomena", "Space weather phenomena (NOAA Space Weather Prediction "
            "Center)", "Space weather", "NOAA Space Weather Prediction Center", "https://www.swpc.noaa.gov/phenomena",
            r"^https://www\.swpc\.noaa\.gov/phenomena/[a-z0-9-]+$",
            "What the Sun does to Earth, in plain words: solar flares, coronal mass ejections, the solar wind, "
            "geomagnetic storms, the aurora, radio blackouts, solar radiation storms and the solar cycle.",
            "A work of NOAA's Space Weather Prediction Center (public domain).", limit=60,
            content=(r'id="main-content"[^>]*>', r"<footer")),
]

MET_OFFICE = G.web("earthsky", "met_office_learn_about", "Met Office: learn about weather and climate",
                   "Weather and climate (UK)", "Met Office (UK)", "United Kingdom", "OGL-UK-3.0", G.OGL_UK,
                   "https://www.metoffice.gov.uk/policies/legal", r"Open Government Licence",
                   ["https://weather.metoffice.gov.uk/learn-about/weather",
                    "https://weather.metoffice.gov.uk/learn-about/how-forecasts-are-made",
                    "https://weather.metoffice.gov.uk/learn-about/past-uk-weather-events",
                    "https://weather.metoffice.gov.uk/learn-about/space-weather"],
                   r"^https://weather\.metoffice\.gov\.uk/learn-about(/[a-z0-9-]+)+$",
                   "The Met Office's explanations of weather and climate: how weather works, clouds, rain, wind, "
                   "fog, thunder and lightning, weather forecasting, the seasons, climate change and space weather.",
                   "© Crown copyright, Met Office; licensed under the Open Government Licence v3.0.", depth=3,
                   limit=500)

HSE = "https://www.hse.gov.uk"
HSE_ENTRY = dict(
    K.WEB, group="trades", name="hse_guidance", title="HSE guidance: health and safety at work (UK)",
    subject="Workplace health and safety (UK)", publisher="Health and Safety Executive (HSE)",
    country="United Kingdom", licence="OGL-UK-3.0", licence_url=G.OGL_UK, licence_page=f"{HSE}/",
    licence_text=r"All content is available under the Open Government Licence v3\.0", source=f"{HSE}/",
    pages=r"^https://www\.hse\.gov\.uk/(?!news/|press/|search|statistics/assets|aboutus/meetings)"
          r"[a-z0-9-]+(/[a-z0-9._-]+)*/?$",
    content=G.MAIN, drop=G.DROP,
    description="The Health and Safety Executive's guidance for workplaces in Great Britain: risk assessment, COSHH "
                "and hazardous substances, manual handling, working at height, first aid at work, display screen "
                "equipment, noise, vibration, electricity, construction, asbestos, gas safety, stress, and the "
                "guidance for each industry.",
    notice="Contains public sector information published by the Health and Safety Executive and licensed under the "
           "Open Government Licence v3.0. UK law and practice: in the US, see OSHA.",
    piece_titles={"a-c": "topics A to C", "d-f": "topics D to F", "g-l": "topics G to L", "m-o": "topics M to O",
                  "p-r": "topics P to R", "s-z": "topics S to Z"})
HSE_PIECES = {"a-c": r"^https://www\.hse\.gov\.uk/[a-c]", "d-f": r"^https://www\.hse\.gov\.uk/[d-f]",
              "g-l": r"^https://www\.hse\.gov\.uk/[g-l]", "m-o": r"^https://www\.hse\.gov\.uk/[m-o]",
              "p-r": r"^https://www\.hse\.gov\.uk/[p-r]", "s-z": r"^https://www\.hse\.gov\.uk/[s-z]"}
HSE_BOOK, HSE_SIGN = G.listed_maker(PREFIX, HSE_ENTRY, f"{HSE}/sitemap.xml", pieces=HSE_PIECES)

# ====================================================================== keys and the index


def keys_of(entries):
    """The build keys of some entries of this module."""
    return [f"{PREFIX}:{e['name']}" for e in entries]


GUIDES = US_HEALTH_GUIDES + SCIENCE_GUIDES + [MET_OFFICE]
HEALTH_KEYS = [f"{PREFIX}:mesh", f"{PREFIX}:myhealthfinder"] + keys_of(US_HEALTH_GUIDES)
SCIENCE_KEYS = keys_of(SCIENCE_GUIDES + [MET_OFFICE])
SAFETY_KEYS = [f"{PREFIX}:hse_guidance:{p}" for p in HSE_PIECES]
PLACE_KEYS = [f"{PREFIX}:os_open_names"]

INDEX_SECTIONS = [
    ("Health", "Medical terms, prevention and diseases, from US government sources.",
     [("key", f"{PREFIX}:mesh", "Medical Subject Headings (MeSH), every heading with its definition"),
      ("key", f"{PREFIX}:myhealthfinder", "MyHealthfinder prevention topics")] +
     [("key", k, e["title"]) for k, e in zip(keys_of(US_HEALTH_GUIDES), US_HEALTH_GUIDES)] +
     [("word", "medlineplus", "MedlinePlus health topics"),
      ("link", "NINDS disorders", "https://www.ninds.nih.gov/health-information/disorders",
       "Public domain, but its robots.txt cannot be read (it answers 403), so programs keep out."),
      ("link", "GARD rare diseases", "https://rarediseases.info.nih.gov/diseases",
       "Its pages mix in data from Orphanet and OMIM, whose terms differ: open it in a browser.")]),
    ("Energy, weather and space", "Plain explanations from the EIA, NOAA and the Met Office.",
     [("key", k, e["title"]) for k, e in zip(keys_of(SCIENCE_GUIDES + [MET_OFFICE]), SCIENCE_GUIDES + [MET_OFFICE])] +
     [("link", "The Online Tornado FAQ (Storm Prediction Center)", "https://www.spc.noaa.gov/faq/tornado/",
       "Public domain, but the site's robots.txt keeps all programs out.")]),
    ("Workplace safety (UK)", "The Health and Safety Executive's guidance, in six books.",
     [("key", k, f"HSE guidance, {HSE_ENTRY['piece_titles'][k.rsplit(':', 1)[1]]}") for k in SAFETY_KEYS] +
     [("word", "trades", "OSHA booklets and standards (US)")]),
    ("Places", "Gazetteers of named places.",
     [("key", f"{PREFIX}:os_open_names", "OS Open Names: named places of Great Britain"),
      ("link", "GeoNames", "https://www.geonames.org/", "CC BY 4.0, but its download site's robots.txt keeps all "
       "programs out."),
      ("link", "Canadian Geographical Names (CGNDB)", "https://natural-resources.canada.ca/maps-tools-and-"
       "publications/maps/geographical-names-canada", "Open Government Licence - Canada, but its files answer "
       "programs 403.")]),
]
INDEX_BOOK, INDEX_SIGN = X.index_maker(
    PREFIX, GROUP, "Government references: a guide", "Government reference works",
    "A guide to the government reference works added from the research of November 2026: medical terms and "
    "prevention, diseases, energy, weather and space weather, workplace safety in the UK and the place names of "
    "Great Britain, with the key of each book and the sources that are links only.", INDEX_SECTIONS,
    country="International")

MAKERS = {"index": (INDEX_BOOK, INDEX_SIGN), "mesh": (mesh_book, mesh_sign), "myhealthfinder": (myhf_book, myhf_sign),
          "os_open_names": (os_book, os_sign), "hse_guidance": (HSE_BOOK, HSE_SIGN)}
PIECES = {"hse_guidance": lambda: list(HSE_PIECES)}
WORDS = {
    "govref-health": lambda: HEALTH_KEYS,
    "govref-science": lambda: SCIENCE_KEYS,
    "govref-safety": lambda: SAFETY_KEYS,
    "govref-places": lambda: PLACE_KEYS,
    "gov-refs": lambda: [f"{PREFIX}:index"] + HEALTH_KEYS + SCIENCE_KEYS + SAFETY_KEYS + PLACE_KEYS,
}
COLLECTION = K.Collection(PREFIX, GROUP, guides=GUIDES, makers=MAKERS, pieces=PIECES, words=WORDS)

LICENCE_LINES = {
    "govref_mesh": "www.nlm.nih.gov/databases/download/terms_and_conditions_mesh.html: \"NLM freely provides MeSH "
                   "data ... Users of the data agree to: acknowledge NLM as the source of the data in a clear and "
                   "conspicuous manner, not indicate or imply that NLM has endorsed its products\" (both in the "
                   "book's notice). A work of the US government.",
    "govref_myhealthfinder": "MyHealthfinder API terms of use: \"The user must display the MyHealthfinder logo and URL "
                             "as the content source wherever MyHealthfinder content is used\" (the logo and address "
                             "are on every page). robots.txt: \"Content-Signal: search=yes, ai-input=yes, "
                             "ai-train=yes\".",
    "govref_nih": "NIAID, NIEHS and NHGRI pages: works of the US government (17 U.S.C. 105, checked on govinfo.gov's "
                  "policies page at every build); genome.gov: \"Text, graphics ... on National Human Genome "
                  "Research Institute (NHGRI) websites are in the public domain, unless otherwise indicated\". Text "
                  "only: pictures marked as others' are never taken.",
    "govref_science": "eia.gov/about/copyrights_reuse.php: \"U.S. government publications are in the public domain "
                      "and are not subject to copyright protection\"; NWS and SWPC: works of NOAA (public domain).",
    "govref_met_office": "www.metoffice.gov.uk/policies/legal: \"Website terms of use contain licence provisions under "
                         "the terms of the UK Open Government Licence\".",
    "govref_hse": "www.hse.gov.uk footer: \"All content is available under the Open Government Licence v3.0, except "
                  "where otherwise stated\".",
    "govref_os": "OS Open Names (api.os.uk downloads, no key): the download's Doc/licence.txt: \"Your use of OS "
                 "OpenData is subject to the terms at http://os.uk/opendata/licence\", which is the Open Government "
                 "Licence v3.0 (checked at every build); attribution \"Contains OS data © Crown copyright and "
                 "database right\".",
    "govref_index": "The index (govref:index) is the toolkit's own facts and links, CC0.",
}

NOT_INCLUDED = [
    ("NINDS disorders index (National Institute of Neurological Disorders and Stroke)", "Public domain, but "
     "www.ninds.nih.gov answers the request for its robots.txt with 403, so the library's reader keeps out "
     "(checked 2026-11-28). Index: https://www.ninds.nih.gov/health-information/disorders"),
    ("NIBIB science topics", "Public domain, but its robots.txt ends with \"Disallow: /\" for every program (checked "
     "2026-11-28). Index: https://www.nibib.nih.gov/science-education/science-topics"),
    ("The Online Tornado FAQ (NOAA Storm Prediction Center)", "Public domain, but www.spc.noaa.gov's robots.txt says "
     "\"Disallow: /\" to every program. Index: https://www.spc.noaa.gov/faq/tornado/"),
    ("Fire Effects Information System (FEIS, USDA Forest Service)", "Public domain, but research.fs.usda.gov's "
     "robots.txt says \"Disallow: /\" to every program except a few named search engines; the library does not "
     "pretend to be one. Index: https://research.fs.usda.gov/feis"),
    ("GARD, Genetic and Rare Diseases Information Center (NCATS)", "Spot-checked 2026-11-28: its pages mix NIH text "
     "with data \"from Orphanet\" and OMIM (OMIM is Johns Hopkins University's copyright with its own terms), so "
     "the pages cannot be taken whole as public domain. Index: https://rarediseases.info.nih.gov/diseases"),
    ("GeoNames (CC BY 4.0)", "download.geonames.org's robots.txt says \"Disallow: /\" to every program. Index: "
     "https://www.geonames.org/"),
    ("Canadian Geographical Names (CGNDB, Natural Resources Canada)", "Open Government Licence - Canada, but its "
     "CSV files answer programs \"403\" (checked 2026-11-28). Index: https://download-telecharger.services.geo.ca/"
     "pub/nrcan_rncan/vector/geobase_cgn_toponyme/prov_csv_eng/"),
    ("NAL Agricultural Thesaurus and Glossary", "Ag Data Commons answered with a holding page (202), which may be a "
     "bot check; its licence is given as CC0 in one place and CC BY in another. Index: https://lod.nal.usda.gov/"),
    ("Smithsonian Open Access records (CC0, AWS open data bucket)", "About 11 million museum records, most of them a "
     "title and a number; not built in this pass (it needs its own reader that picks the records with "
     "descriptions). Index: https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/index.txt"),
    ("NASA History Series books and NASA e-books", "Not subject to copyright in the US, but the e-book page is "
     "drawn by script and the history books are spread over many pages; not built in this pass. Index: "
     "https://www.nasa.gov/history/history-publications-and-resources/"),
]


def main(argv=None):
    """The command line (see the module docstring)."""
    return K.main_for(COLLECTION, __doc__, argv)


if __name__ == "__main__":
    sys.exit(main())
