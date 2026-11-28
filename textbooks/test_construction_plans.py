"""Self-test of the construction plans heading (construction_plans.py, cplan:), with MADE-UP data only: nothing is
downloaded.

It checks that the module is registered once (more_refs.MODULES) with its own group "Construction plans and building
resources", in the library guide's top-level sections, and that every request word reaches sources.expand_keys with
at most 256 jobs, together covering every key; that every single book has a licence the toolkit may repackage, a
description, a version, a notice with the safety note, and its licence check (the before-1931 check, a government
licence page, the release rule, or the ICC copyright notice for FEMA P-361); that no Internet Archive item or PDF
address is used twice here or by another book of the library, and the single books are left out of the plan sets; that
the USDA titles go to the right theme; that Tesseract's TSV is cleaned to real words and the OCR page carries the mark
"Text read by machine from the drawing; check measurements."; that a plan set's book carries each plan's original PDF
and links it (made-up PDF); that a single scanned book without words is read by machine instead of refused, with its
PDF inside; that the NDSU, NPS and Forest Service lists are read right from made-up pages; that the index is made
offline with keys the library has (by reference, nothing downloaded twice); that every offered format is listed in
"originals" with a Word copy first, then the PDF, and a .docx copy is built from; that the licence lines, ALLOWED
and the NOT_INCLUDED rows (each with an address, building codes among them) reach sources.py; and that the
workflow installs Tesseract only for cplan: keys.

Run it from the repository's folder:   python3 -m pytest textbooks/test_construction_plans.py
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_textbooks as B  # noqa: E402
import construction_plans as C  # noqa: E402
import directory_sources as D  # noqa: E402
import library_guide  # noqa: E402
import more_refs  # noqa: E402
import practical_index as X  # noqa: E402
import sources  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def test_registered_with_its_own_heading():
    assert C in more_refs.modules() and more_refs.MODULES.count("construction_plans") == 1
    assert [m for m in more_refs.modules() if m.COLLECTION.prefix == "cplan"] == [C]
    assert sources.GROUPS["construction_plans"] == "Construction plans and building resources"
    assert library_guide.SECTIONS["construction_plans"] == ("Construction plans and building resources",
                                                            "cplan:index")
    assert ("cplan:index", "Construction plans and building resources", "construction-plans") in \
        library_guide.SECTION_GUIDES
    assert set(C.LICENCE_LINES) <= set(sources.LICENCE_LINES)
    assert sources.ALLOWED[C.UT_PD] == "open" and sources.ALLOWED[C.PLAN_EXCHANGE] == "open"
    for row in C.NOT_INCLUDED:
        assert row in sources.NOT_INCLUDED and "Index: http" in row[1], row[0]
    rows = " ".join(r[0] + " " + r[1] for r in C.NOT_INCLUDED)
    for words in ("Building codes", "owner's decision", "pub:usda_farmers_bulletins", "Request Rejected",
                  "Midwest Plan Service", "permission"):
        assert words in rows, words


def test_request_words_at_most_256_jobs():
    every = sources.expand_keys(["construction-plans"])
    assert set(every) == set(C.COLLECTION.own_keys()) and len(every) == len(set(every)) <= 256
    themed = set()
    for word in C.THEMES:
        keys = sources.expand_keys([word])
        assert 0 < len(keys) == len(set(keys)) <= 256, word
        assert more_refs.module_for(word) is C, word
        themed |= set(keys)
    assert themed | {"cplan:index"} == set(every)          # every book is in at least one theme
    assert len([k for k in every if k.startswith("cplan:bthl:")]) == C.BTHL_PIECES
    assert {k for k in every if k.startswith("cplan:usda_plans:")} == \
        {f"cplan:usda_plans:{t}" for t, _n, _w in C.USDA_THEMES}


def test_every_single_book_licence_and_safety():
    names = set()
    for e in C.PDFS:
        assert e["name"] not in names and e["group"] == "construction_plans", e["name"]
        names.add(e["name"])
        assert e["description"] and e["version"] and e["title"] and e["subject"], e["name"]
        assert "Safety:" in e["notice"] and "building department" in e["notice"], e["name"]
        assert B.licence_kind(B.licence_short(e["licence"])) or B.licence_kind(e["licence"]), e["name"]
        if e.get("old_public_domain"):
            assert int(e["published"]) < 1931 and "Published in" in e["description"], e["name"]
        elif e.get("distribution_a") or e.get("military"):
            assert e.get("archive"), e["name"]                 # judged by the release rule on its own front pages
        elif e["licence"] == "OGL-Alberta":
            assert e["licence_page"] == e["page"] and "Open Government Licence - Alberta" in e["notice"]
        else:
            assert e["licence"] == C.US_GOV and e.get("licence_page") and e.get("licence_text"), e["name"]
    p361 = C.COLLECTION.pdfs["fema_p361_safe_rooms_2021"]
    assert "International Code Council" in p361["notice"] and "All rights reserved" in p361["notice"]
    assert "not a building code in force" in C.COMMERCE[0]["notice"]
    assert {e.get("language") for e in C.CANADA_OLD} == {None, "fra"}
    for g in C.GUIDES:
        assert g["licence"].startswith("CC BY-SA") and "Safety:" in g["notice"], g["name"]


def test_nothing_used_twice_in_the_library():
    mine = [e.get("archive") or e.get("pdf") or e.get("page") for e in C.PDFS]
    assert len(mine) == len(set(mine))
    elsewhere = set()
    for m in more_refs.modules():
        if m is C:
            continue
        for e in list(m.COLLECTION.pdfs.values()) + list(m.COLLECTION.guides.values()):
            elsewhere.update(x for x in (e.get("archive"), e.get("pdf"), e.get("source")) if x)
    elsewhere.update(x for e in sources.PDF_DOCS for x in (e.get("archive"), e.get("pdf")) if x)
    assert not set(mine) & elsewhere, set(mine) & elsewhere
    assert not {g["source"] for g in C.GUIDES} & elsewhere
    assert C.single_archives() == {e["archive"] for e in C.PDFS if e.get("archive")}
    assert not C.FS_ALREADY & {e.get("pdf", "").split("/t-d/pubs/")[-1] for e in C.PDFS}


def test_usda_themes_on_made_up_titles():
    cases = {"3-bedroom farmhouse : masonry construction": "houses", "Pole-frame cabin": "houses",
             "Three-bedroom house for the handicapped": "houses", "Hog houses": "livestock",
             "Broiler house : pole construction": "livestock", "Bathrooms": "rooms",
             "Bedrooms and clothes closets": "rooms", "Machinery storage and shop": "storage",
             "Greenhouse, plastic covered": "storage", "Three utility trusses : lap-nailed construction": "other"}
    for title, theme in cases.items():
        assert C.usda_theme(title) == theme, title
    assert C.USDA_EXCLUDE.search("Dietary guidelines and your health")


def test_usda_items_leave_out_single_books(monkeypatch):
    docs = [dict(identifier="farmhouseplansfo658unit", title="Farmhouse plans for Northeastern States"),
            dict(identifier="madeup1unit", title="Made-up cabin", date="1968"),
            dict(identifier="madeup2unit", title="Using credit to finance farmhouse improvements"),
            dict(identifier="madeup3unit", title="Made-up hog houses")]
    monkeypatch.setattr(C, "ia_docs", lambda query, cache=None: docs)
    items = C.usda_items("houses")
    assert [i["archive"] for i in items] == ["madeup1unit"] and items[0]["year"] == "1968"
    assert items[0]["url"] == "" and items[0]["page"] == "https://archive.org/details/madeup1unit"


def test_tsv_cleaning_and_ocr_mark():
    head = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"
    rows = ["5\t1\t1\t1\t1\t1\t10\t100\t50\t20\t95.1\tSIDE",
            "5\t1\t1\t1\t1\t2\t70\t100\t50\t20\t91.0\tELEVATION",
            "5\t1\t2\t1\t1\t1\t10\t40\t50\t20\t88.0\t12'-6\"",
            "5\t1\t2\t1\t1\t2\t70\t40\t50\t20\t30.0\tHOUSE",           # too unsure
            "5\t1\t3\t1\t1\t1\t10\t200\t50\t20\t96.0\t~|=",            # hatching read as letters
            "5\t1\t3\t1\t1\t2\t10\t200\t50\t20\t90.0\tRAFTERS"]
    assert C.tsv_lines(head + "\n".join(rows)) == ["12'-6\"", "SIDE ELEVATION", "RAFTERS"]
    page = C.ocr_html([(1, ["FRONT ELEVATION"]), (2, [])])
    assert C.OCR_MARK == "Text read by machine from the drawing; check measurements."
    assert C.OCR_MARK in page and "[Page 2]" in page and "FRONT ELEVATION" in page


def test_text_parts_order(monkeypatch, tmp_path):
    pdf = tmp_path / "x.pdf"
    pdf.write_bytes(b"%PDF-made-up")
    monkeypatch.setattr(C, "has_words", lambda path: False)
    monkeypatch.setattr(C, "ia_ocr_text", lambda archive, cache=None: "")
    monkeypatch.setattr(C, "page_count", lambda path: 2)
    monkeypatch.setattr(C, "ocr_pdf", lambda path, pages=40: [(1, ["CROSS SECTION"]), (2, ["PLAN"])])
    parts = C.text_parts(str(pdf), "madeup")
    assert parts[0][0] == "Text read by machine" and C.OCR_MARK in parts[0][1]
    monkeypatch.setattr(C, "ocr_pdf", lambda path, pages=40: None)          # no Tesseract on this machine
    assert "no OCR program" in C.text_parts(str(pdf))[0][1]
    monkeypatch.setattr(C, "ia_ocr_text", lambda archive, cache=None: "Made-up words of the scan. " * 20)
    assert "machine-read text" in C.text_parts(str(pdf), "madeup")[0][1]


def test_plan_set_carries_each_original_pdf(monkeypatch, tmp_path):
    monkeypatch.setattr(B, "allowed_by_robots", lambda url, cache=None: True)
    monkeypatch.setattr(B, "fetch", lambda url, cache=None, binary=False: b"%PDF-1.4 made-up plan")
    monkeypatch.setattr(C, "text_parts", lambda local, archive="", cache=None: [("Text read by machine",
                                                                                  C.ocr_html([(1, ["BARN"])]))])
    items = [dict(title="Plan 5184: made-up tourist cabin", url="https://example.org/5184.pdf",
                  page="https://example.org/plans", year="1938", about="A made-up plan."),
             dict(title="A plan without a PDF", url="", page="https://example.org/plans")]
    spec = dict(C.SETS["ndsu_plans"], title="Made-up plans", description="Made up.")
    left_out = []
    book = C.bundle_book("ndsu_plans:horse", spec, items, str(tmp_path), None, left_out)
    assert book.name == "cplan_ndsu_plans_horse" and book.licence == C.PLAN_EXCHANGE
    assert len(book.pages) == 1 and book.pages[0].title == "Plan 5184: made-up tourist cabin"
    (path, (data, kind)), = book.resources.items()
    assert kind == "application/pdf" and data.startswith(b"%PDF") and f'href="{path}"' in book.pages[0].body
    assert C.OCR_MARK in book.pages[0].body and "Year: 1938" in book.pages[0].body
    assert book.originals == [{"url": "https://example.org/5184.pdf", "kind": "pdf"}]
    assert left_out and left_out[0]["title"] == "A plan without a PDF"
    assert "Safety:" in book.notice and "University" in book.notice


def test_too_big_pdf_is_linked_not_carried(tmp_path, monkeypatch):
    pdf = tmp_path / "big.pdf"
    pdf.write_bytes(b"%PDF" + b"0" * 100)
    book = B.Book(name="x", title="x", subject="x", level="reference", group="construction_plans", publisher="x",
                  country="x", licence="x", licence_url="x", source="x")
    monkeypatch.setattr(C, "ATTACH_LIMIT", 50)
    html = C.attach(book, str(pdf), "big", "https://example.org/big.pdf", [0])
    assert not book.resources and "too big" in html and "https://example.org/big.pdf" in html


def test_scanned_single_book_read_by_machine(monkeypatch, tmp_path):
    entry = C.COLLECTION.pdfs["hodgson_steel_square_1903"]
    work = tmp_path / "work"
    work.mkdir()

    def refused(entry, work_dir, cache=None, left_out=None):
        """build_textbooks.pdfdoc_book on a scan without words: the PDF downloaded, then refused."""
        (work / f"{entry['name']}.pdf").write_bytes(b"%PDF-1.4 made-up scan")
        left_out.append({"title": entry["title"], "reason": "Most of its pages are scanned pictures without their "
                         "words (no text layer), so it cannot be read aloud from this copy."})
        return None

    monkeypatch.setattr(B, "pdfdoc_book", refused)
    monkeypatch.setattr(D, "ai_refused", lambda url, cache=None: False)
    monkeypatch.setattr(B, "archive_pdf", lambda ident, cache=None: (f"https://archive.org/download/{ident}/x.pdf",
                                                                      f"https://archive.org/details/{ident}"))
    monkeypatch.setattr(C, "text_parts", lambda local, archive="", cache=None: [("Text", "<p>Made-up rafters.</p>")])
    left_out = []
    book = C.COLLECTION.book_for("cplan:hodgson_steel_square_1903", str(work), None, left_out)
    assert not left_out and book.name == "cplan_hodgson_steel_square_1903"
    assert book.pages[0].title == "The original PDF" and book.resources
    assert book.published == "1903" and book.licence == entry["licence"] and "OCR" in book.notice


def test_military_scan_is_not_read_by_machine(monkeypatch, tmp_path):
    def refused(entry, work_dir, cache=None, left_out=None):
        left_out.append({"title": entry["title"], "reason": "no text layer"})
        return None

    monkeypatch.setattr(B, "pdfdoc_book", refused)
    monkeypatch.setattr(D, "ai_refused", lambda url, cache=None: False)
    left_out = []
    assert C.COLLECTION.book_for("cplan:army_tm_5_704_construction_print_reading_1969", str(tmp_path), None,
                                 left_out) is None
    assert left_out and "no text layer" in left_out[0]["reason"]


def test_list_parsers_on_made_up_pages():
    ndsu = ('<table><tr><th>TITLE</th></tr><tr><td>1 ROOM TOURIST CABIN, 10X14</td><td><a href="http://www.ag.ndsu.'
            'edu/aben-plans/5184.pdf">5184</a></td><td>\'38</td><td>1</td></tr><tr><td>MADE-UP MWPS SHED</td><td>'
            '<a href="http://www.ag.ndsu.edu/aben-plans/72311.pdf">72311</a></td><td>\'80</td><td>2</td></tr></table>')
    rows = C.parse_ndsu(ndsu)
    assert rows[0] == dict(title="1 ROOM TOURIST CABIN, 10X14", number="5184", year="1938", pages="1",
                           url="https://www.ag.ndsu.edu/aben-plans/5184.pdf")
    assert C.ndsu_year("'87R") == "1987, revised" and C.ndsu_year("") == ""
    nps = ('<a href="/orgs/1739/upload/preservation-brief-02-repointing.pdf">Repointing Mortar Joints.</a>'
           '<a href="/orgs/1739/upload/NPS-TPS-WildfireAdaptation-PB-52-508.pdf">Wildfire Adaptation</a>'
           '<a href="/orgs/1739/upload/brochure.pdf">Brochure</a>')
    assert C.parse_nps(nps) == [
        ("Preservation Brief 2: Repointing Mortar Joints",
         "https://www.nps.gov/orgs/1739/upload/preservation-brief-02-repointing.pdf"),
        ("Preservation Brief 52: Wildfire Adaptation",
         "https://www.nps.gov/orgs/1739/upload/NPS-TPS-WildfireAdaptation-PB-52-508.pdf")]
    fs = [dict(pname="Accessible Gates for Trails and Roads", parea="Recreation", pnumber="1423 2311P", pyear=2014,
               plinktopub="pdfpubs/pdf14232311/x.pdf"),
          dict(pname="Fire Shelter Bridges", parea="Fire", plinktopub="pdfpubs/a/b.pdf"),
          dict(pname="Made-up toilet guide", parea="Recreation", plinktopub="htmlpubs/x/"),
          dict(pname="Crosscut Saw Manual bridges", parea="Recreation",
               plinktopub="pdfpubs/pdf77712508/pdf77712508dpi300.pdf")]
    picked = C.fs_pick(fs)
    assert [p["url"] for p in picked] == ["https://www.fs.usda.gov/t-d/pubs/pdfpubs/pdf14232311/x.pdf"]
    assert C.bucket("5184", 6) == C.bucket("5184", 6) and 1 <= C.bucket("x", 70) <= 70


def test_index_offline_by_reference(monkeypatch):
    monkeypatch.setattr(B, "fetch", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no fetch")))
    book_fn, _sign = C.COLLECTION.makers["index"]
    left_out = []
    book = book_fn("index", "work", None, left_out)
    assert book.pages and book.licence == X.CC0_INDEX and not left_out, left_out
    body = " ".join(p.body for p in book.pages)
    for key in ("build:army_fm_5_426_carpentry", "rate:navy_builder_1_c_1969", "skill:accp_en5155_carpentry_i",
                "trade:cfr_29_1926_construction", "apt:usda_rammed_earth_walls_1926",
                "pdf:ada_2010_standards_accessible_design", "civic:hud_doj_reasonable_modifications",
                "bush:beard_shelters_shacks_shanties_1914", "cplan:usda_plans:houses", "cplan:ut_plans:1"):
        assert key in body, key
    assert "check every measurement" in body and "codes.iccsafe.org" in body


def test_workflow_installs_tesseract_for_cplan_only():
    text = open(os.path.join(HERE, "..", ".github", "workflows", "textbooks.yml"), encoding="utf-8").read()
    step = re.search(r"- name: Install Tesseract OCR.*?run: ([^\n]+)", text, re.S)
    assert step and "tesseract-ocr" in step.group(1)
    assert "if: startsWith(matrix.key, 'cplan:')" in step.group(0)


def made_up_docx():
    """A tiny made-up Word file: a heading and a paragraph."""
    import io
    import zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", '<w:document><w:body><w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr>'
                   '<w:r><w:t>Framing the walls</w:t></w:r></w:p><w:p><w:r><w:t>Made-up words about studs and '
                   'plates, long enough to be a chapter of its own in this made-up file.</w:t></w:r></w:p>'
                   '</w:body></w:document>')
    return buf.getvalue()


def test_word_first_then_pdf_then_the_rest(monkeypatch):
    files = [{"url": "https://example.org/x.pdf", "kind": "pdf"}, {"url": "https://example.org/x_djvu.txt",
                                                                     "kind": "txt"},
             {"url": "https://example.org/x.docx", "kind": "docx"}, {"url": "https://example.org/x.epub",
                                                                      "kind": "epub"}]
    assert [f["kind"] for f in C.ordered(files)] == ["docx", "pdf", "epub", "txt"]
    assert C.kind_of("plan_djvu.txt") == "txt" and C.kind_of("plan.ODT") == "odt" and C.kind_of("x.jpg") == ""
    page = '<a href="/d/1/x.docx">Word</a><a href="/d/1/x.pdf">PDF</a><a href="/about">About</a>'
    assert [f["kind"] for f in C.page_formats(page, "https://open.alberta.ca/publications/x")] == ["docx", "pdf"]
    book = B.Book(name="x", title="x", subject="x", level="reference", group="construction_plans", publisher="x",
                  country="x", licence=C.US_GOV, licence_url="x", source="x",
                  original_pdf={"url": "https://example.org/x.pdf", "size": 5, "sha256": "ab"})
    monkeypatch.setattr(B, "fetch", lambda url, cache=None, binary=False: made_up_docx())
    parts = C.apply_formats(book, files)
    assert [o["kind"] for o in book.originals][:2] == ["docx", "pdf"] and not book.original_pdf
    assert book.originals[0]["sha256"] and parts and parts[-1][0] == "Framing the walls"
    listed = B.originals_of(book, robots=lambda url: True)
    assert [o["kind"] for o in listed][:2] == ["docx", "pdf"] and all("may_download" in o for o in listed)
    plain = B.Book(name="y", title="y", subject="y", level="reference", group="construction_plans", publisher="y",
                   country="y", licence=C.US_GOV, licence_url="y", source="y",
                   original_pdf={"url": "https://example.org/y.pdf"})
    assert C.apply_formats(plain, [{"url": "https://example.org/y.epub", "kind": "epub"}]) == []
    assert plain.original_pdf and plain.originals == [{"url": "https://example.org/y.epub", "kind": "epub"}]


def test_plan_set_builds_from_word_when_offered(monkeypatch, tmp_path):
    monkeypatch.setattr(B, "allowed_by_robots", lambda url, cache=None: True)
    monkeypatch.setattr(B, "fetch", lambda url, cache=None, binary=False:
                        made_up_docx() if url.endswith(".docx") else b"%PDF-1.4 made-up")
    monkeypatch.setattr(C, "ia_formats", lambda archive, cache=None: [
        {"url": "https://archive.org/download/m/m.docx", "kind": "docx"},
        {"url": "https://archive.org/download/m/m.pdf", "kind": "pdf"}])
    monkeypatch.setattr(C, "text_parts", lambda *a, **k: (_ for _ in ()).throw(AssertionError("PDF text read")))
    items = [dict(title="Made-up cabin", url="https://archive.org/download/m/m.pdf", archive="m",
                  page="https://archive.org/details/m")]
    spec = dict(C.SETS["usda_plans"], title="Made-up", description="Made up.")
    book = C.bundle_book("usda_plans:houses", spec, items, str(tmp_path), None, [])
    assert "studs and plates" in " ".join(p.body for p in book.pages) and book.resources
    assert [o["kind"] for o in book.originals] == ["docx", "pdf"]
