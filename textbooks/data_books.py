"""Four reference books the owner asked for on 2026-12-02, each from an official copy or an official data file, so the
Toolkit's Assistant can search and quote them. Keys: data-books (every book), databook:<name>.

What this module builds, in plain words, each IN FULL:
  - databook:usda_complete_guide_home_canning_2015: the USDA "Complete Guide to Home Canning" (Agriculture
    Information Bulletin No. 539, revised 2015), the whole guide, one page per part. USDA's own copy
    (www.nifa.usda.gov) closes the connection on programs without answering (checked 2026-12-02), and the National
    Center for Home Food Preservation's copies sit on a site marked "All rights reserved", so the PDF is read from the
    Internet Archive's copy of USDA's PDF (its own title page, "Agriculture Information Bulletin No. 539", is checked
    at every build);
  - databook:fda_orange_book: the FDA's Orange Book (Approved Drug Products with Therapeutic Equivalence
    Evaluations), made from the FDA's own monthly data files (products.txt, patent.txt and exclusivity.txt in the
    zip on the "Orange Book Data Files" page): one page per active ingredient with every product's trade name,
    dosage form and route, strength, applicant, application number, approval date, therapeutic equivalence code and
    marketing status, and the patents and exclusivity listed for it; every trade name leads to its ingredient's page;
  - databook:usda_plants_checklist: the USDA NRCS PLANTS Database's complete checklist (plantlst.txt, the
    download its own site offers): one page per genus, grouped by family, with every accepted plant's symbol,
    scientific name, common name, family and its other names (synonyms), and an index of common names. (Each
    plant's state distribution is only given by the site's program, one plant at a time, not in a download, so it is
    left out and its address given.);
  - databook:emergency_radio_frequencies: "Emergency radio frequencies", written here from public-domain facts in
    the data file emergency_radio_frequencies.json (each number with its source: 47 CFR parts 80, 87, 95 and 97, the
    National Weather Service and CISA's AUXFOG), checked by test_data_books.py so the numbers cannot drift.

Licences: the canning guide, the Orange Book data and the PLANTS checklist are works of the US government (17 U.S.C.
105; the builder checks govinfo's quotation of that law, or the agency's own words, at every build): FDA's website
policy says its contents "are in the public domain and may be republished, reprinted and otherwise used freely by
anyone"; the PLANTS help document says "Our plant information, including the distribution maps, lists, and text, is
not copyrighted and is free for any use". The radio book's words are this library's own (CC0); the facts are from
public-domain sources. robots.txt: www.fda.gov allows /media/ (Crawl-delay 30, honoured); plants.sc.egov.usda.gov
has no robots.txt rules (its address answers with the web application's page); archive.org allows the files
(checked 2026-12-02).

Looked at and not built (NOT_INCLUDED, with the reasons): the Lyons Press "Illustrated Guide to Edible Wild Plants"
(a commercial compilation, not a government original), SARE's "Manage Insects on Your Farm" and "Building Soils for
Better Crops" (no open licence: personal use only), USDA's own canning PDF at nifa.usda.gov (refuses programs) and
the PLANTS state distribution.

Run from the repository's folder:
  python3 textbooks/data_books.py databook:emergency_radio_frequencies --out build/textbooks
  python3 textbooks/data_books.py databook:fda_orange_book --out build/textbooks --limit 20      (a small test)
  python3 textbooks/data_books.py --list data-books
"""

import collections
import csv
import datetime
import html
import io
import json
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refs_kit as K  # noqa: E402

PREFIX = "databook"
HERE = os.path.dirname(os.path.abspath(__file__))
RADIO_DATA = os.path.join(HERE, "emergency_radio_frequencies.json")

# The groups (collections) of the library the books go into; each group already exists in its own module.
GROUP_PRESERVING = "preserving"       # preserving.py: home food preserving
GROUP_HEALTH = "health"               # "Reference, health and safety"
GROUP_PLANTS = "plantid"              # plant_id.py: plant identification
GROUP_RADIO = "radio"                 # radio_books.py: "Reference, radio communications"

# ====================================================================== the USDA canning guide (a PDF)

CANNING_NOTICE = ("A publication of the US Department of Agriculture (Agriculture Information Bulletin No. 539, "
                  "revised 2015): public domain in the US. This copy is the Internet Archive's copy of USDA's PDF "
                  "(USDA's own site refuses programs). Food safety: follow the guide's tested methods, jar sizes and "
                  "processing times exactly and adjust for your altitude; low-acid foods (vegetables, meat, poultry, "
                  "fish) must be processed in a pressure canner. Badly canned food can cause botulism, which can "
                  "kill: when in doubt, throw it out. For a possible poisoning call Poison Help, 1-800-222-1222, or "
                  "911.")
CANNING = K.us_pdf(
    GROUP_PRESERVING, name="usda_complete_guide_home_canning_2015",
    title="Complete Guide to Home Canning (USDA, Agriculture Information Bulletin 539, 2015 revision)",
    subject="Home canning", publisher="US Department of Agriculture, National Institute of Food and Agriculture",
    archive="usda-complete-guide-to-home-canning-2015-revision",
    pdf_licence_text=r"Agriculture Information Bulletin No\. 539",
    published="2015", version="Revised 2015 (Internet Archive item usda-complete-guide-to-home-canning-2015-"
                              "revision, a copy of USDA's PDF)",
    description="USDA's tested home canning guide, whole: the principles of home canning (why food spoils, "
                "boiling-water and pressure canners, jars and lids, altitude), then canning fruit and fruit products, "
                "tomatoes, vegetables, poultry, red meats and seafood, fermented foods and pickled vegetables, and "
                "jams and jellies, each with its processing times.",
    notice=CANNING_NOTICE)

# The guide's own parts (the 2015 revision): its title pages say "Complete Guide to Home Canning, Guide 1" and so on.
CANNING_GUIDES = {
    1: "Principles of Home Canning",
    2: "Selecting, Preparing, and Canning Fruit and Fruit Products",
    3: "Selecting, Preparing, and Canning Tomatoes and Tomato Products",
    4: "Selecting, Preparing, and Canning Vegetables and Vegetable Products",
    5: "Preparing and Canning Poultry, Red Meats, and Seafoods",
    6: "Preparing and Canning Fermented Foods and Pickled Vegetables",
    7: "Preparing and Canning Jams and Jellies",
}


def canning_parts(page_lines):
    """[(title, first page index, last page index + 1)] of the canning guide from the first lines of each page
    (page_lines: a list, one list of lines per page): the front matter, then each Guide from its title page, with
    the glossary and the index of foods (inside Guide 1) as parts of their own. [] when no Guide title page is found
    (the PDF is not the 2015 guide)."""
    starts = []
    for n, lines in enumerate(page_lines):
        head = " ".join(" ".join(lines[:4]).split())
        m = re.match(r"Complete Guide to Home Canning Guide (\d)\b", head)
        if m and int(m.group(1)) in CANNING_GUIDES and int(m.group(1)) not in [g for g, _t, _n in starts]:
            starts.append((int(m.group(1)), f"Guide {m.group(1)}: {CANNING_GUIDES[int(m.group(1))]}", n))
    if not starts:
        return []
    marks = [("Front matter, acknowledgments and table of contents", 0)] + [(t, n) for _g, t, n in starts]
    first_two = starts[1][2] if len(starts) > 1 else len(page_lines)
    for label, pattern in (("Glossary of terms", r"^Glossary of Terms$"), ("Index of foods", r"^Index of Foods$")):
        for n in range(starts[0][2], first_two):
            if any(re.match(pattern, line.strip()) for line in page_lines[n][:5]):
                marks.append((label, n))
                break
    marks.sort(key=lambda x: x[1])
    return [(t, n, marks[i + 1][1] if i + 1 < len(marks) else len(page_lines)) for i, (t, n) in enumerate(marks)
            if (marks[i + 1][1] if i + 1 < len(marks) else len(page_lines)) > n]


def canning_book(name, work, cache=None, left_out=None, limit=None):
    """The canning guide: read whole by build_textbooks.pdfdoc_book (which finds the Internet Archive's PDF and
    checks the licence and the guide's own title page), then split into the guide's own parts (canning_parts)
    instead of groups of ten pages, as the PDF has no bookmarks."""
    import build_textbooks as B
    import directory_sources as D
    left_out = left_out if left_out is not None else []
    if D.ai_refused(f"https://archive.org/metadata/{CANNING['archive']}", cache):
        left_out.append({"title": CANNING["title"], "reason": "archive.org's robots.txt shuts out AI readers."})
        return None
    book = B.pdfdoc_book(CANNING, work, cache, left_out)
    if book is None:
        return None
    text = B.PdfText(os.path.join(work, f"{CANNING['name']}.pdf"))
    parts = canning_parts([text.lines(n)[:6] for n in range(text.count)])
    if parts:
        book.pages = [B.Page(f"part-{i}-{B.slug(t, 40)}", f"{t} (PDF pages {a + 1} to {e})", B.part_html(text, a, e), i)
                      for i, (t, a, e) in enumerate(parts, 1)]
    if limit:
        book.pages = book.pages[:limit]
    book.name = f"{PREFIX}_{CANNING['name']}"
    book.version, book.published, book.notice = CANNING["version"], CANNING["published"], CANNING_NOTICE
    return book


def canning_sign(name):
    """The weekly sign: the PDF's checksum or server date, as for the other PDFs (updates.pdf_sign)."""
    import updates
    return updates.pdf_sign(CANNING)

# ====================================================================== the FDA Orange Book (data files)

FDA = "https://www.fda.gov"
OB_PAGE = f"{FDA}/drugs/drug-approvals-and-databases/orange-book-data-files"
OB_ZIP = f"{FDA}/media/76860/download?attachment"
FDA_POLICY = f"{FDA}/about-fda/about-website/website-policies"
FDA_TEXT = r"They are in the public domain and may be republished, reprinted and otherwise used freely by anyone"
OB_NOTICE = ("Made from the FDA's Orange Book data files; the FDA's website contents are in the public domain. "
             "Information, not medical advice: ask a pharmacist or doctor before changing a medicine. The FDA updates "
             "the Orange Book every month; this book is as of the data files named on its first page.")
STATUS = {"RX": "Prescription", "OTC": "Over the counter", "DISCN": "Discontinued"}
STATUS_ORDER = {"RX": 0, "OTC": 1, "DISCN": 2}
APPL = {"N": "NDA", "A": "ANDA"}


def tilde_rows(text):
    """The rows of one of the Orange Book's tilde (~) separated files as dicts by its header line."""
    lines = [line for line in text.replace("\r", "").split("\n") if line.strip()]
    if not lines:
        return []
    head = lines[0].split("~")
    return [dict(zip(head, line.split("~"))) for line in lines[1:]]


def sentence_case(text):
    """"AMPHETAMINE ASPARTATE; DEXTROAMPHETAMINE SULFATE" -> "Amphetamine aspartate; dextroamphetamine sulfate"."""
    text = (text or "").strip().lower()
    return text[:1].upper() + text[1:]


def form_route(text):
    """"TABLET;ORAL" or "Solution;intravenous" -> "Tablet (oral)": the dosage form, then how it is taken."""
    form, _sep, route = (text or "").partition(";")
    form, route = sentence_case(form), route.strip().lower()
    return f"{form} ({route})" if route else form


def orange_book_pages(products, patents=(), exclusivity=(), limit=None):
    """(pages, redirects) of the Orange Book from its rows: one page per active ingredient (unit: its first letter),
    products sorted by marketing status (prescription, over the counter, discontinued), then trade name; the
    patents and exclusivity of the ingredient's applications; and redirects from each trade name that belongs to
    one ingredient only. limit: only so many ingredient pages (a small test build)."""
    import build_textbooks as B
    by_ingredient = collections.defaultdict(list)
    for r in products:
        if r.get("Ingredient"):
            by_ingredient[r["Ingredient"].strip()].append(r)
    pat = collections.defaultdict(list)
    for r in patents:
        pat[(r.get("Appl_Type", ""), r.get("Appl_No", ""), r.get("Product_No", ""))].append(r)
    exc = collections.defaultdict(list)
    for r in exclusivity:
        exc[(r.get("Appl_Type", ""), r.get("Appl_No", ""), r.get("Product_No", ""))].append(r)
    pages, paths, trade = [], {}, collections.defaultdict(set)
    for ingredient in sorted(by_ingredient):
        if limit and len(pages) >= limit:
            break
        rows = sorted(by_ingredient[ingredient],
                      key=lambda r: (STATUS_ORDER.get(r.get("Type", ""), 3), r.get("Trade_Name", ""),
                                     r.get("Strength", ""), r.get("Appl_No", "")))
        path = "ingredient-" + B.slug(ingredient, 60)
        n = 2
        while path in paths.values():
            path = f"ingredient-{B.slug(ingredient, 56)}-{n}"
            n += 1
        paths[ingredient] = path
        counts = collections.Counter(r.get("Type", "") for r in rows)
        body = [f"<p>Active ingredient: {B.esc(sentence_case(ingredient))}. {len(rows)} approved "
                f"product{'s' if len(rows) != 1 else ''}: " +
                ", ".join(f"{counts[t]} {STATUS[t].lower()}" for t in ("RX", "OTC", "DISCN") if counts[t]) +
                ".</p>"]
        for t in ("RX", "OTC", "DISCN"):
            group = [r for r in rows if r.get("Type") == t]
            if not group:
                continue
            body.append(f"<h2>{STATUS[t]} products</h2>")
            body.append(K.rows_table(
                [(r.get("Trade_Name", ""), form_route(r.get("DF;Route", "")),
                  r.get("Strength", ""), r.get("Applicant_Full_Name") or r.get("Applicant", ""),
                  f"{APPL.get(r.get('Appl_Type', ''), r.get('Appl_Type', ''))} {r.get('Appl_No', '')}, product "
                  f"{r.get('Product_No', '')}", r.get("Approval_Date", ""), r.get("TE_Code", "") or "none",
                  "yes" if r.get("RLD") == "Yes" else "no") for r in group],
                ("Trade name", "Dosage form (route)", "Strength", "Applicant", "Application", "Approval date",
                 "Therapeutic equivalence code", "Reference listed drug")))
            for r in group:
                trade[r.get("Trade_Name", "").strip()].add(ingredient)
        listed = []
        for r in rows:
            key = (r.get("Appl_Type", ""), r.get("Appl_No", ""), r.get("Product_No", ""))
            for p in pat.get(key, []):
                listed.append((r.get("Trade_Name", ""), f"{APPL.get(key[0], key[0])} {key[1]}, product {key[2]}",
                               f"patent {p.get('Patent_No', '')}", p.get("Patent_Expire_Date_Text", "")))
            for e in exc.get(key, []):
                listed.append((r.get("Trade_Name", ""), f"{APPL.get(key[0], key[0])} {key[1]}, product {key[2]}",
                               f"exclusivity {e.get('Exclusivity_Code', '')}", e.get("Exclusivity_Date", "")))
        if listed:
            body.append("<h2>Patents and exclusivity listed</h2><p>A generic version usually cannot be approved "
                        "until these end (the codes are explained in the Orange Book's appendices, on the FDA's "
                        "page).</p>")
            body.append(K.rows_table(sorted(set(listed)), ("Trade name", "Application", "Patent or exclusivity",
                                                           "Ends")))
        first = ingredient[:1].upper()
        pages.append(B.Page(path, sentence_case(ingredient), "".join(body), 0,
                            f"Ingredients {first}" if first.isalpha() else "Ingredients 0 to 9"))
    redirects = []
    used = set(paths.values())
    for name, ingredients in sorted(trade.items()):
        if not name or len(ingredients) != 1:
            continue
        ingredient = next(iter(ingredients))
        if sentence_case(name) == sentence_case(ingredient):
            continue                    # a generic sold under its own name: the page title says it already
        rpath = "trade-" + B.slug(name, 60)
        if rpath in used:
            continue
        used.add(rpath)
        redirects.append((rpath, f"{name} (trade name of {sentence_case(ingredient)})", paths[ingredient]))
    return pages, redirects


def orange_book_about(names, when):
    """The first page: what the Orange Book is and how to read a page (this library's own words) and which data
    files it was made from."""
    import build_textbooks as B
    return B.Page("about", "About this book",
                  "<p>The Orange Book is the FDA's list of drug products approved as safe and effective, with its "
                  "evaluations of which generic products are therapeutically equivalent to the brand-name product. "
                  "Each page here is one active ingredient (or combination of ingredients). Its tables give every "
                  "product's trade name, dosage form and route (how it is taken), strength, the company that holds "
                  "the approval (the applicant), the application number (NDA for a new drug, ANDA for a generic), "
                  "the approval date, and the therapeutic equivalence code.</p><p>A therapeutic equivalence code "
                  "that starts with A (such as AB) means the FDA considers the product therapeutically equivalent to "
                  "the reference product and it can usually be substituted; a code that starts with B means the FDA "
                  "does not consider it equivalent. \"Reference listed drug: yes\" marks the product that generics "
                  "are compared with. Discontinued products are no longer marketed but are still listed.</p>"
                  f"<p>Made from the FDA's data files {B.esc(', '.join(names))}, as published {B.esc(when)}, "
                  f"from {B.esc(OB_PAGE)}.</p><p>{B.esc(OB_NOTICE)}</p>", 0, "About")


def licence_ok(page, pattern, cache=None):
    """True when the agency page still says the licence words (pattern, a regular expression)."""
    import build_textbooks as B
    if not K.readable(page, cache):
        return False
    words = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", B.fetch(page, None))).split())
    return bool(re.search(pattern, words))


def orange_book(name, work, cache=None, left_out=None, limit=None):
    """The Orange Book from the FDA's data files (one page per active ingredient)."""
    import build_textbooks as B
    left_out = left_out if left_out is not None else []
    if not licence_ok(FDA_POLICY, FDA_TEXT, cache):
        left_out.append({"title": "Orange Book", "reason": "FDA's website policy no longer says its contents are "
                         "in the public domain, or its robots.txt refuses it."})
        return None
    if not K.readable(OB_ZIP, cache):
        left_out.append({"title": "Orange Book", "reason": "www.fda.gov's robots.txt does not allow its data file."})
        return None
    data = B.fetch(OB_ZIP, None, binary=True)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        files = {i.filename.lower(): i for i in z.infolist()}
        if "products.txt" not in files:
            left_out.append({"title": "Orange Book", "reason": "The FDA's zip has no products.txt."})
            return None
        read = {n: z.read(files[n]).decode("utf-8", "replace") for n in ("products.txt", "patent.txt",
                                                                       "exclusivity.txt") if n in files}
        when = datetime.date(*files["products.txt"].date_time[:3]).isoformat()
    pages, redirects = orange_book_pages(tilde_rows(read["products.txt"]), tilde_rows(read.get("patent.txt", "")),
                                         tilde_rows(read.get("exclusivity.txt", "")), limit)
    book = K.new_book(f"{PREFIX}_fda_orange_book", "Orange Book: Approved Drug Products with Therapeutic "
                      "Equivalence Evaluations (FDA)", "Approved drugs and generic equivalents", GROUP_HEALTH,
                      "US Food and Drug Administration, Center for Drug Evaluation and Research", K.US_GOV,
                      K.US_GOV_URL, OB_PAGE,
                      "Every drug product in the FDA's Orange Book, one page per active ingredient: each product's "
                      "trade name, dosage form and route, strength, applicant, application number, approval date, "
                      "therapeutic equivalence code and whether it is prescription, over the counter or "
                      "discontinued, with the patents and exclusivity listed. Search a trade name to reach its "
                      "ingredient's page.", OB_NOTICE,
                      changes="the FDA's data files made into one page per active ingredient")
    book.pages = [orange_book_about(sorted(read), when)] + pages
    book.redirects = redirects
    book.published = when
    book.version = f"Orange Book data files of {when}"
    book.originals.append({"url": OB_ZIP, "kind": "zip"})
    return book


def orange_book_sign(name):
    """The weekly sign: the data file's server date and size (the FDA updates it every month)."""
    import updates
    return K.sha(updates.head_signs(OB_ZIP))


# ====================================================================== the USDA PLANTS checklist (data file)

PLANTS_SITE = "https://plants.sc.egov.usda.gov"
PLANTS_LIST = f"{PLANTS_SITE}/DocumentLibrary/Txt/plantlst.txt"
PLANTS_HELP = f"{PLANTS_SITE}/DocumentLibrary/Pdf/PLANTS_Help_Document_2022.pdf"
PLANTS_TEXT = (r"Our plant information, including the distribution maps, lists, and text, is not copyrighted and "
               r"is free for any use")
PLANTS_NOTICE = ("From the USDA Natural Resources Conservation Service's PLANTS Database, whose plant information is "
                 "not copyrighted and is free for any use. Cite it as: USDA, NRCS. The PLANTS Database "
                 "(http://plants.usda.gov). National Plant Data Team, Greensboro, NC USA. A name in a list is not a "
                 "sign that a plant is safe to eat or touch.")


def genus_of(name):
    """The genus of a scientific name ("Abutilon abutiloides (Jacq.) Garcke" -> "Abutilon"; a hybrid genus written
    "×Agropogon" or "× Agropogon" stays "×Agropogon")."""
    words = (name or "").split()
    if not words:
        return ""
    if words[0] in ("×", "X", "x") and len(words) > 1:
        return "×" + words[1]
    return words[0]


def is_genus_name(name):
    """True when a scientific name is a genus itself ("Abutilon Mill.", "×Achnella Barkworth"), not a species or
    lower rank: the word after the genus is an author, not a lower-case (or hybrid "×") epithet."""
    words = (name or "").split()
    if words and words[0] in ("×", "X", "x"):
        words = words[1:]
    return bool(words) and (len(words) == 1 or not re.match(r"[a-z×]", words[1]))


def plants_rows(text):
    """The checklist's rows as dicts: symbol, synonym (the synonym's own symbol, "" for an accepted name), name,
    common and family (a synonym row has no common name or family: they are its accepted name's)."""
    rows = []
    for r in csv.reader(io.StringIO(text.replace("\ufeff", ""))):
        if len(r) < 5 or r[0] == "Symbol":
            continue
        rows.append({"symbol": r[0].strip(), "synonym": r[1].strip(), "name": r[2].strip(),
                     "common": r[3].strip(), "family": r[4].strip()})
    return rows


def plants_pages(rows, limit=None):
    """The pages of the checklist: one page per genus (unit: its family) with its accepted plants and their other
    names, a page of families with their genera, and the common-name index (one page per first letter, or per first
    two letters when a letter has more than 1,500 names). limit: only so many genus pages (a small test build)."""
    import build_textbooks as B
    accepted = [r for r in rows if not r["synonym"]]
    synonyms = collections.defaultdict(list)
    for r in rows:
        if r["synonym"]:
            synonyms[r["symbol"]].append(r["name"])
    genera = collections.defaultdict(list)
    for r in accepted:
        genera[genus_of(r["name"])].append(r)
    families = collections.defaultdict(set)
    pages, path_of = [], {}
    for genus in sorted(genera, key=lambda g: g.lstrip("×").casefold()):
        if limit and len(pages) >= limit:
            break
        plants = sorted(genera[genus], key=lambda r: (not is_genus_name(r["name"]), r["name"].casefold()))
        head = next((r for r in plants if is_genus_name(r["name"])), None)
        family = (head or plants[0])["family"] or "Family not given"
        families[family].add(genus)
        path = "genus-" + B.slug(genus.lstrip("×"), 50) + ("-hybrid" if genus.startswith("×") else "")
        path_of[genus] = path
        common = head["common"] if head and head["common"] else ""
        title = f"{genus} ({common}), {family}" if common else f"{genus}, {family}"
        table = K.rows_table([(r["symbol"], r["name"], r["common"] or "none given", r["family"],
                               "; ".join(sorted(synonyms.get(r["symbol"], []))) or "none")
                              for r in plants],
                             ("Symbol", "Scientific name", "Common name", "Family", "Other names (synonyms)"))
        body = (f"<p>Genus {B.esc(genus)}, family {B.esc(family)}: {len(plants)} accepted "
                f"name{'s' if len(plants) != 1 else ''} in the PLANTS checklist.</p>" + table)
        pages.append(B.Page(path, title, body, 0, f"Family {family}"))
    fam_body = ["<p>Every family in this book with its genera. Choose a genus to read its plants.</p>"]
    for family in sorted(families):
        links = ", ".join(f'<a href="{path_of[g]}">{B.esc(g)}</a>'
                          for g in sorted(families[family], key=lambda g: g.lstrip("×").casefold()))
        fam_body.append(f"<h2>{B.esc(family)}</h2><p>{links}</p>")
    index = [B.Page("families", "Families and their genera", "".join(fam_body), 0, "Indexes")]
    names = collections.defaultdict(list)
    for r in accepted:
        genus = genus_of(r["name"])
        if r["common"] and genus in path_of:
            names[r["common"][:1].upper()].append(r)
    for letter in sorted(names):
        entries = sorted(names[letter], key=lambda r: (r["common"].casefold(), r["name"]))
        groups = {letter: entries}
        if len(entries) > 1500:
            groups = collections.defaultdict(list)
            for r in entries:
                groups[r["common"][:2].capitalize()].append(r)
        for part in sorted(groups):
            rows_html = K.rows_table([(r["common"], r["name"], r["family"]) for r in groups[part]],
                                     ("Common name", "Scientific name", "Family"))
            links = "".join(f'<li><a href="{path_of[g]}">{B.esc(g)}</a></li>'
                            for g in sorted({genus_of(r["name"]) for r in groups[part]}))
            index.append(B.Page("common-names-" + B.slug(part, 10), f"Common names starting with {part}",
                                rows_html + f"<h2>Genus pages for these names</h2><ul>{links}</ul>", 0,
                                "Common names"))
    return index, pages


def plants_about(when):
    """The first page: what the checklist is and how the book is arranged (this library's own words)."""
    import build_textbooks as B
    return B.Page("about", "About this book",
                  "<p>The PLANTS Database of the USDA Natural Resources Conservation Service lists the vascular "
                  "plants, mosses, liverworts, hornworts and lichens of the United States and its territories. Each "
                  "plant has a symbol (a short code used in USDA work), an accepted scientific name with its "
                  "author, a common name where there is one, and a family. Older or other scientific names "
                  "(synonyms) lead to the accepted name.</p><p>This book has one page per genus, grouped by family; "
                  "the page \"Families and their genera\" lists them all, and the common-name pages let you find a "
                  "plant by its everyday name. Each plant's distribution by state is on the PLANTS website "
                  f"(https://plants.usda.gov/), one plant at a time.</p><p>Made from the checklist file "
                  f"{B.esc(PLANTS_LIST)}, dated {B.esc(when)}.</p><p>{B.esc(PLANTS_NOTICE)}</p>", 0, "About")


def plants_licence_ok(work, cache=None):
    """True when the PLANTS help document still says its plant information is not copyrighted."""
    import build_textbooks as B
    if not K.readable(PLANTS_HELP, cache):
        return False
    os.makedirs(work, exist_ok=True)
    local = os.path.join(work, "plants_help.pdf")
    with open(local, "wb") as f:
        f.write(B.fetch(PLANTS_HELP, None, binary=True))
    return bool(re.search(PLANTS_TEXT, B.front_text(local, pages=6)))


def plants_book(name, work, cache=None, left_out=None, limit=None):
    """The PLANTS checklist book."""
    import build_textbooks as B
    left_out = left_out if left_out is not None else []
    if not plants_licence_ok(work, cache):
        left_out.append({"title": "PLANTS checklist", "reason": "The PLANTS help document no longer says its plant "
                         "information is not copyrighted, or the site's robots.txt refuses it."})
        return None
    if not K.readable(PLANTS_LIST, cache):
        left_out.append({"title": "PLANTS checklist", "reason": "The site's robots.txt does not allow the checklist."})
        return None
    rows = plants_rows(B.fetch(PLANTS_LIST, None))
    when = K.last_modified(PLANTS_LIST) or datetime.date.today().isoformat()
    index, pages = plants_pages(rows, limit)
    book = K.new_book(f"{PREFIX}_usda_plants_checklist", "PLANTS checklist: the plants of the United States by "
                      "family and genus (USDA NRCS)", "Plant names and families", GROUP_PLANTS,
                      "USDA Natural Resources Conservation Service, National Plant Data Team", K.US_GOV, K.US_GOV_URL,
                      "https://plants.usda.gov/",
                      "The complete checklist of the USDA PLANTS Database: every accepted plant of the United States "
                      "and its territories with its symbol, scientific name, common name and family, and its other "
                      "scientific names (synonyms), one page per genus grouped by family, with an index of common "
                      "names and of families.", PLANTS_NOTICE,
                      changes="the checklist file made into one page per genus, with indexes")
    book.pages = [plants_about(when)] + index + pages
    book.published = when
    book.version = f"PLANTS checklist file of {when}"
    book.originals.append({"url": PLANTS_LIST, "kind": "txt"})
    return book


def plants_sign(name):
    """The weekly sign: the checklist file's server date and size."""
    import updates
    return K.sha(updates.head_signs(PLANTS_LIST))


# ====================================================================== emergency radio frequencies (our data file)

RADIO_NOTICE = ("Written for this library (CC0) from public-domain sources: the FCC's rules (47 CFR parts 80, 87, 95 "
                "and 97), the National Weather Service and CISA's Auxiliary Communications Field Operations Guide; "
                "each page names its sources. Rules change: check the current rules before you buy or transmit. In "
                "an emergency, call 911 first if you can. Keep antennas far from power lines.")


def radio_data(path=RADIO_DATA):
    """The radio book's data file (emergency_radio_frequencies.json)."""
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def radio_pages(data):
    """One page per section of the data file (its introduction, tables with captions, notes and sources), and a
    last page listing every source with its address and licence."""
    import build_textbooks as B
    pages = []
    for n, s in enumerate(data["sections"], 1):
        body = [f"<p>{B.esc(s['intro'])}</p>"] if s.get("intro") else []
        for t in s.get("tables", []):
            body.append(f"<h2>{B.esc(t['caption'])}</h2>")
            body.append(K.rows_table(t["rows"], t["columns"]))
        if s.get("notes"):
            body.append("<h2>Notes</h2><ul>" + "".join(f"<li>{B.esc(x)}</li>" for x in s["notes"]) + "</ul>")
        body.append("<h2>Sources</h2><ul>" + "".join(
            f"<li>{B.esc(data['sources'][k]['title'])}: {B.esc(data['sources'][k]['url'])}</li>"
            for k in s.get("sources", [])) + "</ul>")
        pages.append(B.Page(s["id"], s["title"], "".join(body), n, ""))
    pages.append(B.Page("sources", "Sources and when they were checked",
                        f"<p>Every number in this book was copied from these sources and checked on "
                        f"{B.esc(data['checked'])}.</p><ul>" + "".join(
                            f"<li>{B.esc(v['title'])} ({B.esc(v['licence'])}): {B.esc(v['url'])}</li>"
                            for v in data["sources"].values()) + "</ul>", len(pages) + 1, ""))
    return pages


def radio_book(name, work, cache=None, left_out=None, limit=None):
    """The "Emergency radio frequencies" book from the data file (nothing is downloaded)."""
    data = radio_data()
    book = K.new_book(f"{PREFIX}_emergency_radio_frequencies", "Emergency radio frequencies: weather radio, FRS, "
                      "GMRS, MURS, CB, marine, ham and aviation", "Radio communications (emergency frequencies)",
                      GROUP_RADIO, "Digital Accessibility Toolkit (from FCC, NOAA and CISA sources)", K.CC0, K.CC0_URL,
                      "https://www.govinfo.gov/app/collection/cfr",
                      "A plain-language reference of the radio frequencies that matter in an emergency: the seven "
                      "NOAA Weather Radio frequencies, the FRS and GMRS channel tables with their power limits and "
                      "licence rules, the five MURS channels, CB channels 9 and 19 and all 40 CB channels, marine VHF "
                      "channels 16, 9, 22A, 13 and 70, the amateur (ham) calling and emergency frequencies, the "
                      "aviation emergency frequency 121.5 MHz and distress beacons, and who may transmit on what.",
                      RADIO_NOTICE, country="United States",
                      changes="written for this library from public-domain rules and guides")
    book.pages = radio_pages(data)[:limit] if limit else radio_pages(data)
    book.published = data["checked"]
    book.version = f"facts checked {data['checked']}"
    return book


def radio_sign(name):
    """The weekly sign: the data file's own contents (a change in the repository builds the book again)."""
    with open(RADIO_DATA, "rb") as f:
        return K.sha(f.read().decode("utf-8"))


# ====================================================================== the collection

KEYS = ["databook:usda_complete_guide_home_canning_2015", "databook:fda_orange_book",
        "databook:usda_plants_checklist", "databook:emergency_radio_frequencies"]
COLLECTION = K.Collection(PREFIX, GROUP_HEALTH,
                          makers={"usda_complete_guide_home_canning_2015": (canning_book, canning_sign),
                                  "fda_orange_book": (orange_book, orange_book_sign),
                                  "usda_plants_checklist": (plants_book, plants_sign),
                                  "emergency_radio_frequencies": (radio_book, radio_sign)},
                          words={"data-books": lambda: list(KEYS)})

GROUPS = {}
LICENCE_LINES = {
    "usda_home_canning_2015": "USDA Complete Guide to Home Canning (Agriculture Information Bulletin No. 539, revised "
                              "2015): a USDA publication, no copyright notice in it (public domain, 17 U.S.C. 105). "
                              "USDA's own copy (www.nifa.usda.gov) closes the connection on programs (2026-12-02); "
                              "the Internet Archive item usda-complete-guide-to-home-canning-2015-revision (creator "
                              "\"US Department of Agriculture\") is a copy of USDA's PDF; archive.org's robots.txt "
                              "allows it. NCHFP's split copies (nchfp.uga.edu/papers/guide/) are not used: its "
                              "site says \"Copyright 2026 National Center for Home Food Preservation, All rights "
                              "reserved\".",
    "fda_orange_book": "FDA website policies (www.fda.gov/about-fda/about-website/website-policies, checked at every "
                       "build): \"Unless otherwise noted, the contents of the FDA website (www.fda.gov) -- both text "
                       "and graphics -- are not copyrighted. They are in the public domain and may be republished, "
                       "reprinted and otherwise used freely by anyone without the need to obtain permission from "
                       "FDA.\" www.fda.gov robots.txt allows /media/ with Crawl-delay 30 (honoured).",
    "usda_plants": "PLANTS Help Document (plants.sc.egov.usda.gov/DocumentLibrary/Pdf/PLANTS_Help_Document_2022.pdf, "
                   "checked at every build): \"Our plant information, including the distribution maps, lists, and "
                   "text, is not copyrighted and is free for any use.\" (Its images are not used: many are "
                   "copyrighted.)",
    "emergency_radio": "\"Emergency radio frequencies\" is this library's own words (CC0); its facts are from 47 CFR "
                       "parts 80, 87, 95 and 97 (govinfo.gov, 2025 edition), weather.gov/nwr and CISA's AUXFOG "
                       "(2016), all public domain.",
}
NOT_INCLUDED = [
    ("The Illustrated Guide to Edible Wild Plants (\"Department of the Army\", Lyons Press, 2003)", "Not a government "
     "original: Lyons Press compiled it, with its own colour photographs, from the edible-plants appendix of an Army "
     "survival handbook (the Library of Congress record says it \"originally appeared in the U.S. Army survival "
     "handbook, 1985 as an appendix\"). No Department of the Army publication of that title was found (Internet "
     "Archive, govinfo; 2026-12-02); the copies online are of the commercial book. The same Army text is in the "
     "library's survival manuals: FM 21-76 (1957, forage:), FM 21-76 / MCRP 3-02F (1992, pdf:army_fm_21_76_survival_"
     "1992) and ATP 3-50.21 (2018), appendices on edible and poisonous plants. Index: "
     "https://archive.org/details/isbn_9781585746613"),
    ("SARE: Manage Insects on Your Farm (2005) and Building Soils for Better Crops (4th edition, 2021)", "Written by "
     "university authors and published by SARE under USDA grants, not works of the US government; the PDFs carry no "
     "open licence and Manage Insects reprints others' material \"with permission\" (checked 2026-12-02). Free to "
     "download: personal use only. LibreTexts' copy of Building Soils (4th edition) is already in the library marked "
     "CC BY-NC 4.0 (personal use). Index: https://www.sare.org/resources/manage-insects-on-your-farm/ and "
     "https://www.sare.org/resources/building-soils-for-better-crops/"),
    ("USDA's own PDF of the Complete Guide to Home Canning (www.nifa.usda.gov)", "www.nifa.usda.gov closes the "
     "connection on programs without answering (2026-12-02), so the Internet Archive's copy of the same PDF is read "
     "(databook:usda_complete_guide_home_canning_2015). Index: https://www.nifa.usda.gov/"),
    ("PLANTS Database: each plant's distribution by state", "Not in any download: the site's program gives it one "
     "plant at a time. Link-only. Index: https://plants.usda.gov/"),
]


def main(argv=None):
    """The command line (see the module docstring)."""
    return K.main_for(COLLECTION, __doc__, argv)


if __name__ == "__main__":
    sys.exit(main())
