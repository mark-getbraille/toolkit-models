"""Self-test of the Survival and rebuilding heading (survival.py, surv:) and of the braille emergency set
(braille_set.py), with MADE-UP data only: nothing is downloaded.

It checks that the module is registered once, in its own group "Survival and rebuilding", under its overall request
word and its theme words (each at most 256 jobs, together exactly every key); that every book has a licence the
toolkit may repackage, a description and a notice (the survival note, or the firearm note on every arms book); that
the military publications go through the release rule without claiming a release line themselves, and that the arms
manuals cut any part about explosives or grenades and that no title is about making, converting or suppressing
firearms; that nothing repeats another module's pages or Internet Archive items; that CAWST's resource pages and
Word files are read correctly from made-up copies, and a file without the checked licence line (or with a
non-commercial one) is left out; that the pre-1978 check refuses a copy that claims a copyright; that the index is
made offline with keys the library has and lists every book of the heading; that the braille set's text names a
source in every part, its three files are made and in step with the text, its braille file is 40 cells by 25 lines
with page numbers and a contents page and between 60 and 120 pages, and its files are published beside its book; and
that every NOT_INCLUDED row says where to find the source.

Run it from the repository's folder:   python3 -m pytest textbooks/test_survival.py
"""

import io
import json
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import braille_set as BS  # noqa: E402
import build_textbooks as B  # noqa: E402
import homestead_fill  # noqa: E402
import military_release  # noqa: E402
import more_refs  # noqa: E402
import practical_index as X  # noqa: E402
import sources  # noqa: E402
import survival as S  # noqa: E402

THEMES = ("surv-medicine", "surv-water", "surv-signals", "surv-food", "surv-blind", "surv-lawful-arms",
          "surv-power", "surv-braille")


def books():
    """Every web guide and PDF entry of the module."""
    return list(S.COLLECTION.guides.values()) + list(S.COLLECTION.pdfs.values())


# ====================================================================== registration

def test_registered_with_theme_words():
    assert S in more_refs.modules() and more_refs.MODULES.count("survival") == 1
    assert [m.COLLECTION.prefix for m in more_refs.modules()].count("surv") == 1
    every = sources.expand_keys(["survival"])
    assert every == S.COLLECTION.expand_keys(["survival"]) and len(every) == len(set(every)) <= 256
    assert set(every) == set(S.COLLECTION.own_keys())
    union = set()
    for word in THEMES:
        keys = sources.expand_keys([word])
        assert 1 < len(keys) == len(set(keys)) <= 256 and keys[0] == "surv:index", word
        union |= set(keys)
    assert union == set(every)
    assert sources.GROUPS["survival"] == "Survival and rebuilding"
    assert set(S.LICENCE_LINES) <= set(sources.LICENCE_LINES)
    assert sources.ALLOWED[S.PRE_1978] == "open"
    labels = more_refs.kiwix_labels()
    for name in ("appropedia_en_all", "energypedia_en_all", "irp.fas.org_en_military-medicine"):
        assert labels[name] == S.KIWIX_LABELS[name], name


# ====================================================================== the books

def test_every_book():
    for g in books():
        short = g["licence"] if g["licence"] in sources.NO_CHANGES else B.licence_short(g["licence"])
        assert B.licence_kind(short, bool(g.get("unchanged"))) or B.licence_kind(g["licence"]), g["name"]
        assert g["group"] == S.GROUP and g["description"], g["name"]
        assert S.SURVIVAL_NOTE in g["notice"] or "bowhunter education" in g["notice"] or \
            S.FIREARM_NOTE in g["notice"], g["name"]
        if g.get("old_public_domain"):
            assert int(g["published"]) < 1931 and g.get("archive"), g["name"]
        if g["name"] in S.COLLECTION.guides:
            assert g["licence_page"] and g["licence_text"], g["name"]
            pattern = re.compile(g["pages"])
            for url in g.get("urls", []):
                assert pattern.match(url), (g["name"], url)
        else:
            assert g.get("archive"), g["name"]
            assert g.get("old_public_domain") or (g.get("licence_page") and g.get("licence_text")), g["name"]


def test_military_books_follow_the_release_rule():
    military = [g for g in books() if g.get("military")]
    names = {g["name"] for g in military}
    assert {"call_tccc_handbook_2017", "pub_102_international_code_of_signals_1969", "army_tm_11_459_morse_code_1957",
            "usmc_mcrp_3_01a_rifle_marksmanship", "army_tc_3_22_9_rifle_carbine_2016"} <= names
    for g in military:
        assert "approved for public release" not in g["notice"].lower(), g["name"]
        assert not g.get("distribution_a"), g["name"]
    # An Internet Archive copy printing no statement is public, with a truthful line.
    rule = military_release.release_rule("TM 11-459 INTERNATIONAL MORSE CODE (INSTRUCTION) DEPARTMENT OF THE ARMY",
                                         "https://archive.org/download/made-up/made-up.pdf",
                                         "a work of the US armed forces")
    assert rule.verdict == "public" and "archive.org" in rule.release


def test_arms_books_are_lawful_and_safe():
    arms = {f"surv:{e['name']}" for e in S.ARMS + S.ARMS_GUIDES}
    assert arms == set(sources.expand_keys(["surv-lawful-arms"])) - {"surv:index"}
    for g in S.ARMS + S.ARMS_GUIDES:
        if g.get("military"):
            assert g["cut_explosives"], g["name"]
            assert S.FIREARM_NOTE in g["notice"], g["name"]
    forbidden = re.compile(r"(?i)suppress|silencer|convert|conversion|reload|handload|ammunition making|explosive|"
                           r"grenade|incendiar|improvised|full.auto|machine gun|gunsmith")
    for g in books():
        assert not forbidden.search(g["title"]), g["name"]
    for words in ("lawful", "unloaded and locked", "988", "Nothing here is about making, converting or suppressing"):
        assert words in S.FIREARM_NOTE, words
    # The builder's cut: a part titled about grenades or explosives is left out of these manuals.
    assert B.NOT_FIELD_SAFE.search("Chapter 9. Hand Grenades") and B.NOT_FIELD_SAFE.search("Explosives")


def test_no_repeats_of_other_modules():
    """No page, starting address or Internet Archive item here is another module's."""
    others = [g for m in more_refs.modules() if m is not S
              for g in list(m.COLLECTION.guides.values()) + list(m.COLLECTION.pdfs.values())]
    others += sources.PDF_DOCS
    their_urls = {u if isinstance(u, str) else u[0] for g in others for u in g.get("urls", [])}
    their_starts = {s for g in others for s, _d in g.get("crawl") or []}
    their_archives = {g.get("archive") for g in others} - {None}
    for g in books():
        assert not set(g.get("urls", [])) & their_urls, g["name"]
        assert not {s for s, _d in g.get("crawl") or []} & their_starts, g["name"]
        assert g.get("archive") not in their_archives, g["name"]


def test_pre_1978_front_check():
    eric = S.COLLECTION.pdfs["eric_daily_living_skills_visually_impaired_1974"]
    assert eric["licence"] == S.PRE_1978 and eric["licence_page"] == S.PRE_1978_PAGE
    assert re.search(eric["licence_text"], "This Act does not provide copyright protection for any work that goes "
                                           "into the public domain before January 1, 1978.")
    assert re.search(eric["pdf_licence_text"], "DAILY LIVING SKILLS A made-up manual. STATE OF ILLINOIS OFFICE")
    assert not re.search(eric["pdf_licence_text"], "Copyright 1974 by a made-up publisher. STATE OF ILLINOIS")
    assert not re.search(eric["pdf_licence_text"], "PERMISSION TO REPRODUCE THIS COPYRIGHTED MATERIAL Illinois")


# ====================================================================== CAWST, from made-up copies

def made_up_page(title="Made-up Fact Sheet", docx="https://cdn.example/files/made-up_en.docx"):
    """A made-up CAWST resource page with Nuxt data (the shape of the real ones: references into one array)."""
    items = [["ShallowReactive", 1], {"data": 2}, ["ShallowReactive", 3], {"sanity-abc": 4}, {"data": 5},
             {"title": 6, "assets": 7}, title, [8, 12, 15],
             {"filename": 9, "localeCode": 10, "url": 11}, "Made-up_en.pdf", "en",
             "https://cdn.example/files/made-up_en.pdf",
             {"filename": 13, "localeCode": 10, "url": 14}, "Made-up_en.docx", docx,
             {"filename": 16, "localeCode": 17, "url": 18}, "Made-up_es.docx", "es", "https://cdn.example/es.docx"]
    return f'<html><script type="application/json" id="__NUXT_DATA__">{json.dumps(items)}</script></html>'


def made_up_docx(footer="This resource is open content and licensed under a Creative Commons Attribution-ShareAlike "
                        "4.0 International License.", heading="What is it?"):
    """A made-up Word file: a title, a heading, a paragraph, a list item and a footer with the licence line."""
    def par(text, style=""):
        props = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
        return f"<w:p>{props}<w:r><w:t>{text}</w:t></w:r></w:p>"
    doc = ("<w:document><w:body>" + par("Made-up Sheet", "Title") + par(heading, "Heading1") +
           par("Boil the water for one minute.") + par("Keep it covered.", "ListParagraph") +
           par("A second chapter", "Heading1") + par("More words. " * 50) + "</w:body></w:document>")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", doc)
        z.writestr("word/footer2.xml", f"<w:ftr>{par(footer)}</w:ftr>")
    return buf.getvalue()


def test_cawst_resource_and_docx():
    title, docx, pdf = S.cawst_resource(made_up_page())
    assert title == "Made-up Fact Sheet" and docx.endswith("made-up_en.docx") and pdf.endswith("_en.pdf")
    paragraphs, words = S.docx_paragraphs(made_up_docx())
    assert ("Title", "Made-up Sheet") in paragraphs and ("Heading1", "What is it?") in paragraphs
    assert re.search(S.CC_TEXTS[S.CC_BY_SA_4], words) and not re.search(S.NOT_COMMERCIAL, words)
    page = S.paragraphs_html(paragraphs)
    assert "<h2>What is it?</h2>" in page and "<li>Keep it covered.</li>" in page
    assert [t for t, _p in S.split_chapters(paragraphs)] == ["Front matter", "A second chapter"]
    for licence, line in ((S.CC_BY_3, "licensed under the Creative Commons Attribution Works 3.0 Unported License"),
                          (S.CC_BY_4, "licensed under the Creative Commons Attribution Works 4.0 International "
                                      "License")):
        assert re.search(S.CC_TEXTS[licence], line), licence
    assert re.search(S.NOT_COMMERCIAL, "Attribution-NonCommercial-ShareAlike 4.0")


def test_cawst_book_offline(monkeypatch):
    calls = []

    def fetch(url, cache=None, binary=False, tries=4):
        """Made-up answers: a resource page, or a Word file (one without the licence line for the straining sheet)."""
        calls.append(url)
        if binary:
            return made_up_docx(footer="Made-up footer, no licence.") if "straining" in url else made_up_docx()
        slug = url.rsplit("/", 1)[-1]
        return made_up_page(title=slug, docx=f"https://cdn.example/files/{slug}_en.docx")

    monkeypatch.setattr(B, "fetch", fetch)
    monkeypatch.setattr(S.K, "readable", lambda url, cache=None: True)
    left = []
    book = S.cawst_book("cawst_water_treatment_fact_sheets", "work", None, left)
    assert book is not None and book.licence == S.CC_BY_SA_4 and book.group == S.GROUP
    assert len(book.pages) == len(S.FACT_SHEETS) - 1                     # the straining sheet is left out
    assert any("straining" in x["title"] for x in left) and "CC BY-SA 4.0" in left[0]["reason"]
    assert all("cdn.example" in u or "washresources" in u for u in calls)
    assert {"url": "https://cdn.example/files/boiling-fact-sheet_en.docx"} in book.originals
    manual = S.cawst_book("cawst_latrine_construction_manual", "work", None, [])
    assert manual is None                                                 # made-up files print CC BY-SA, not CC BY 4.0


# ====================================================================== the index

def test_index_book_offline(monkeypatch):
    monkeypatch.setattr(B, "fetch", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no fetch")))
    book_fn, sign_fn = S.COLLECTION.makers["index"]
    left_out = []
    book = book_fn("index", "work", None, left_out)
    assert book.licence == X.CC0_INDEX and not left_out, left_out
    assert len(book.pages) == len(S.SECTIONS) == 11 and sign_fn("index")
    titles = " ".join(p.title for p in book.pages)
    for area in ("Medicine without hospitals", "Water and sanitation", "Long-term food", "Making and fixing",
                 "Power off the grid", "Navigation without GPS", "Communications", "For a blind person",
                 "Community rebuilding", "Lawful arms"):
        assert area in titles, area
    linked = {e[1] for _p, _i, items in S.SECTIONS for e in items}
    for key in S.COLLECTION.own_keys():
        assert key in linked or key == "surv:index", key
    for _p, _i, items in S.SECTIONS:
        for kind, what, *_rest in items:
            if kind == "key":
                assert X.key_exists(what), what
            if kind == "word":
                assert sources.expand_keys([what]) != [what] or what in sources.expand_keys(["all"]), what


def test_homestead_index_links_cawst():
    linked = {e[1] for _p, _i, items in homestead_fill.SECTIONS for e in items}
    assert "surv:cawst_water_treatment_fact_sheets" in linked
    assert not any("cawst.org" in str(e) for _p, _i, items in homestead_fill.SECTIONS for e in items)


# ====================================================================== the braille emergency set

def test_braille_text_names_its_sources():
    meta, blocks = BS.read_source()
    assert meta["title"] == "Braille Emergency Set" and meta["subtitle"]
    parts = [w for k, w in blocks if k == "part"]
    assert len(parts) == 7 and parts[-1] == "Sources and licences"
    # every heading inside parts 1 to 6 ends with a "Source:" paragraph before the next heading
    section, saw_source, in_parts = None, True, False
    for kind, words in blocks + [("h2", "end")]:
        if kind in ("part", "h2", "front"):
            if in_parts and section:
                assert saw_source, section
            in_parts = in_parts or kind == "part"
            if words == "Sources and licences":
                break
            section, saw_source = words if kind == "h2" else None, False
        elif kind == "para" and words.startswith("Source:"):
            saw_source = True
    text = " ".join(w for _k, w in blocks)
    for words in ("Open Government Licence v3.0", "Creative Commons Attribution-ShareAlike 4.0", "Public domain",
                  "CC0 1.0", "911", "988"):
        assert words in text, words
    assert len(BS.sources_of(blocks)) >= 25


def test_braille_files_made_and_in_step():
    meta, blocks = BS.read_source()
    for name in BS.FILES:
        assert os.path.exists(os.path.join(BS.FOLDER, name)), name
    assert BS.SOURCE not in [os.path.join(BS.FOLDER, n) for n in BS.FILES]   # the text is never overwritten
    with open(os.path.join(BS.FOLDER, BS.FILES[1]), encoding="utf-8") as f:
        assert f.read() == BS.plain_text(meta, blocks)
    with open(os.path.join(BS.FOLDER, BS.FILES[2]), "rb") as f:          # the same parts (zip bytes may differ
        made, fresh = zipfile.ZipFile(io.BytesIO(f.read())), zipfile.ZipFile(io.BytesIO(BS.docx(meta, blocks)))
    assert made.namelist() == fresh.namelist()                                # with the zlib version)
    assert all(made.read(n) == fresh.read(n) for n in made.namelist())
    with open(os.path.join(BS.FOLDER, BS.FILES[0]), encoding="ascii", newline="") as f:
        brf = f.read()
    assert BS.check_brf(brf) == []
    pages = brf.split("\f")
    assert 60 <= len(pages) <= 120
    assert pages[0].split("\r\n")[24].strip() == "P#A"                       # the title page is p1
    assert "3T5TS" in pages[1]                                                # "Contents" in contracted braille
    assert re.search(r'"{3,} #[A-J]+\r\n', pages[1])                           # guide dots and a page number
    assert pages[-1].split("\r\n")[24].strip().startswith("#")
    lib, tables = BS.find_liblouis()
    if lib:                                                                   # with liblouis: the BRF is the text's
        assert BS.brf(meta, blocks, BS.Louis(lib, tables))[0] == brf


def test_braille_layout_rules():
    long_word = "WWW4EXAMPLE4ORG_/A_/VERY_/LONG_/ADDRESS_/THAT_/DOES_/NOT_/FIT_/ON_/ONE_/LINE"
    lines = BS.wrap("SOME WORDS " * 20 + long_word, 2, 0)
    assert all(len(line) <= BS.WIDTH for line in lines)
    assert lines[0].startswith("  S") and not lines[1].startswith(" ")
    assert all(len(line) <= BS.WIDTH for line in BS.wrap("X" * 39 + " " + long_word, 0, 2))
    item = BS.wrap("A " * 30, 0, 2)
    assert item[1].startswith("  A")
    head = BS.centred("SHORT")[0]
    assert head.strip() == "SHORT" and len(head) - len(head.lstrip()) == (BS.WIDTH - 5) // 2
    bad = "\f".join(["X" * 41 + "\r\n" * 25])
    assert BS.check_brf(bad)


def test_braille_book_and_files_in_release(tmp_path, monkeypatch):
    monkeypatch.setattr(B, "fetch", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no fetch")))
    meta, blocks = BS.read_source()
    book = S.braille_book("braille_emergency_set", "work")
    assert len(book.pages) == len(BS.book_parts(meta, blocks)) == 8 and book.licence == S.CC_BY_SA_4
    assert "<li>" in book.pages[1].body and "Source:" in book.pages[1].body
    manifests = S.COLLECTION.build([S.BRAILLE_KEY], str(tmp_path), cache=str(tmp_path / "cache"))
    manifest = manifests[S.BRAILLE_KEY]
    assert manifest["books"] and set(BS.FILES) <= set(manifest["files"])
    for name in BS.FILES:
        assert (tmp_path / name).exists(), name
    downloads = manifest["books"][0]["downloads"]
    assert [d["file"] for d in downloads] == BS.FILES and all(d["url"].endswith(d["file"]) for d in downloads)
    with open(tmp_path / "manifest-surv_braille_emergency_set.json", encoding="utf-8") as f:
        assert json.load(f)["books"][0]["downloads"] == downloads


# ====================================================================== what was not built

def test_not_included():
    for row in S.NOT_INCLUDED:
        assert row in sources.NOT_INCLUDED and "Index: http" in row[1], row[0]
    names = " ".join(r[0] for r in S.NOT_INCLUDED)
    for words in ("FM 21-60", "Bowditch", "IAU", "Hunting with the Bow", "INEE", "ATF", "WHO Model List",
                  "Rainwater", "making, converting or suppressing"):
        assert words in names, words
