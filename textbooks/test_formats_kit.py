"""Self-tests of formats_kit.py (every format a publisher offers, Word first) and of the drivers that use it, with
made-up books, records and files only: nothing is downloaded (every answer is given by the test).

It checks the owner's order (Word and other editable copies first, then PDF, EPUB and the other book formats, other
files, web pages last); an Internet Archive item's formats from its file list (the archive's own copies kept, the
same scan's greyscale copy and page pictures left out); Project Gutenberg's and govinfo's formats from their address
patterns; a publication page's formats of the same name; that write_book adds the sibling formats and that
originals_of and merge() put every book's originals in the owner's order (old original_pdf records too); that an
official PDF entry lists its other formats and is made from its Word copy (and not when the PDF must be read); and
the driver lists of DSpace, LibreTexts, the Open Textbook Library, Open Book Publishers and open.canada.ca.

Run it from the textbooks folder:   python3.12 -m pytest -q test_formats_kit.py
"""

import io
import json
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_textbooks as B  # noqa: E402
import formats_kit as F  # noqa: E402

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def made_up_docx(headings=("Getting ready", "Staying safe")):
    """A small made-up Word file: a title paragraph, then a first-level heading and a long paragraph for each."""
    body = '<w:p><w:r><w:t>A made-up guide</w:t></w:r></w:p>'
    for h in headings:
        body += (f'<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>{h}</w:t></w:r></w:p>'
                 f'<w:p><w:r><w:t>{"Made-up words about " + h.lower() + ". " * 1}{"More made-up words. " * 30}'
                 '</w:t></w:r></w:p>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", f'<w:document xmlns:w="{W}"><w:body>{body}</w:body></w:document>')
    return buf.getvalue()


def made_up_book(**kw):
    """A made-up Book with an original PDF and a source page."""
    fields = dict(name="madeup", title="Made-up Guide", subject="Safety", level="reference", group="reference",
                  publisher="Made-up Agency", country="United States", licence="Public domain (US government work)",
                  licence_url="https://www.copyright.gov/title17/92chap1.html#105",
                  source="https://agency.example.gov/guide", original_pdf={"url": "https://agency.example.gov/g.pdf"})
    fields.update(kw)
    book = B.Book(**fields)
    book.pages = [B.Page("p1", "Page 1", "<p>Words.</p>", 1)]
    return book


# A made-up Internet Archive file list: the archive's own copies, the same scan again, an upload and a private file.
IA_FILES = [{"name": "guide.pdf", "format": "Text PDF", "size": "1000"},
            {"name": "guide_bw.pdf", "format": "Grayscale PDF", "size": "900"},
            {"name": "guide.epub", "format": "EPUB", "size": "300"},
            {"name": "guide_djvu.txt", "format": "DjVuTXT", "size": "50"},
            {"name": "guide_daisy.zip", "format": "Daisy", "size": "400"},
            {"name": "guide_jp2.zip", "format": "Single Page Processed JP2 ZIP", "size": "9000"},
            {"name": "Guide (editable).docx", "format": "Microsoft Word", "source": "original", "size": "120"},
            {"name": "notes.odt", "format": "Unknown", "source": "original", "size": "10"},
            {"name": "lending.epub", "format": "EPUB", "private": "true"},
            {"name": "guide_meta.xml", "format": "Metadata", "source": "original"}]


def test_kinds_and_the_owners_order():
    assert F.kind_of("x/Report.DOCX") == "docx" and F.kind_of("a_djvu.txt") == "txt"
    assert F.kind_of("https://archive.org/download/a/a_daisy.zip") == "daisy" and F.kind_of("x.jpg") == ""
    assert F.kind_of("https://www.gutenberg.org/ebooks/5.epub3.images") == "epub"
    files = [{"url": "https://a.org/page", "kind": "html"}, {"url": "https://a.org/x.zip", "kind": "zip"},
             {"url": "https://a.org/x.txt", "kind": "txt"}, {"url": "https://a.org/x.epub", "kind": "epub"},
             {"url": "https://a.org/x.pdf", "kind": "pdf"}, {"url": "https://a.org/x.rtf", "kind": "rtf"},
             {"url": "https://a.org/x.docx", "kind": "docx"}, {"url": "https://a.org/x.pdf", "size": 5}]
    out = F.ordered(files)
    assert [f["kind"] for f in out] == ["docx", "rtf", "pdf", "epub", "txt", "zip", "html"]
    assert out[2]["size"] == 5                                  # a later listing's size fills in the first
    assert out[0] is files[6]                                   # the same dictionaries, not copies
    assert F.is_word("ODT") and not F.is_word("pdf")
    assert F.first_word(out)["url"] == "https://a.org/x.docx"


def test_internet_archive_formats_from_the_file_list():
    out = F.ia_formats_of("guide-item", IA_FILES)
    kinds = [f["kind"] for f in out]
    assert kinds == ["docx", "odt", "pdf", "epub", "daisy", "txt"]
    urls = [f["url"] for f in out]
    assert urls[0] == "https://archive.org/download/guide-item/Guide%20%28editable%29.docx"
    assert not any("_bw.pdf" in u or "_jp2" in u or "lending" in u or "_meta" in u for u in urls)
    assert F.ia_identifier("https://archive.org/details/guide-item") == "guide-item"
    assert F.ia_identifier("https://archive.org/download/guide-item/guide.pdf") == "guide-item"
    assert F.ia_identifier("https://example.org/details/x") == ""


def test_gutenberg_and_govinfo_by_their_address_patterns():
    assert F.gutenberg_number("https://www.gutenberg.org/ebooks/10681") == "10681"
    assert F.gutenberg_number("https://gutenberg.pglaf.org/1/0/6/8/10681/10681-0.txt") == "10681"
    kinds = [f["kind"] for f in F.sibling_formats("https://www.gutenberg.org/ebooks/10681")]
    assert "epub" in kinds and "txt" in kinds and "zip" in kinds
    code = F.govinfo_formats("https://www.govinfo.gov/content/pkg/USCODE-2023-title42/pdf/USCODE-2023-title42-chap"
                             "126.pdf")
    assert [f["kind"] for f in code] == ["html", "zip"]
    assert code[0]["url"].endswith("/USCODE-2023-title42/html/USCODE-2023-title42-chap126.htm")
    assert code[1]["url"] == "https://www.govinfo.gov/content/pkg/USCODE-2023-title42.zip"
    pub = F.govinfo_formats("https://www.govinfo.gov/app/details/GOVPUB-TD-made-up1")
    assert pub == [{"url": "https://www.govinfo.gov/content/pkg/GOVPUB-TD-made-up1.zip", "kind": "zip"}]
    assert F.govinfo_formats("https://www.govinfo.gov/content/pkg/GOVPUB-TD-made-up1.zip") == []    # its own ZIP
    assert F.sibling_formats("https://example.org/a.pdf") == []


def test_publication_page_formats_of_the_same_name():
    page = ('<a href="/files/guide-2024.pdf">PDF</a> <a href="/files/Guide-2024.docx">Word</a> '
            '<a href="/files/guide-2024.epub">EPUB</a> <a href="/files/other-report.docx">Another</a> '
            '<a href="/about">About</a>')
    out = F.page_formats(page, "https://agency.example.gov/pubs/guide", like="https://agency.example.gov/files/"
                         "guide-2024.pdf")
    assert [f["kind"] for f in out] == ["docx", "pdf", "epub"]
    assert len(F.page_formats(page, "https://agency.example.gov/pubs/guide")) == 4
    braille = page + '<a href="/files/The Guide 2024_V1.brf">Braille volume 1</a>'
    out = F.page_formats(braille, "https://agency.example.gov/pubs/guide", like="https://agency.example.gov/files/"
                         "guide-2024.pdf", pattern=r"The Guide 2024_V\d+\.brf$")
    assert out[-1] == {"url": "https://agency.example.gov/files/The%20Guide%202024_V1.brf", "kind": "brf"}
    assert [f["kind"] for f in F.spec_formats([("https://a.org/x.pdf", "pdf"), "https://a.org/x.odt",
                                               {"url": "https://a.org/page"}])] == ["odt", "pdf", "html"]


def test_word_pages_one_per_heading():
    pages = F.word_pages(made_up_docx(), "Made-up Guide")
    assert [p.title for p in pages] == ["Made-up Guide", "Getting ready", "Staying safe"]   # front matter first
    assert [p.title for p in F.word_pages(made_up_docx(headings=()), "No headings")] == ["No headings"]
    assert "Getting ready" in pages[-2].body and "More made-up words" in pages[-1].body


def test_write_book_adds_sibling_formats_word_first(tmp_path, monkeypatch):
    def fake_fetch(url, cache=None, binary=False, tries=4):
        assert url == "https://archive.org/metadata/guide-item"
        return json.dumps({"files": IA_FILES})
    monkeypatch.setattr(B, "fetch", fake_fetch)
    monkeypatch.setattr(B, "robots_for_originals", lambda url: True)
    F._IA_MEMO.pop("guide-item", None)
    book = made_up_book(original_pdf={"url": "https://archive.org/download/guide-item/guide.pdf"},
                        source="https://archive.org/details/guide-item")
    entry = B.write_book(book, str(tmp_path))
    kinds = [o["kind"] for o in entry["originals"]]
    assert kinds[:2] == ["docx", "odt"] and kinds.index("pdf") < kinds.index("epub") < kinds.index("html")
    assert "daisy" in kinds and kinds[-1] == "html"
    assert all(o["may_download"] for o in entry["originals"])
    assert entry["original_pdf"]["url"].endswith("guide.pdf")          # kept for the toolkit's older reader


def test_originals_of_puts_word_first_and_merge_reorders(tmp_path):
    book = made_up_book(originals=[{"url": "https://agency.example.gov/g.docx", "kind": "docx"},
                                   {"url": "https://agency.example.gov/g.epub"}])
    kinds = [o["kind"] for o in B.originals_of(book, lambda url: True)]
    assert kinds == ["docx", "pdf", "epub", "html"]
    common = dict(group="books", title="Old", licence="Public domain (published before 1931)",
                  licence_text="Public domain (published before 1931)")
    old = {"books": [dict(common, name="old_one", originals=[{"url": "https://a.org/p", "kind": "html"},
                                                             {"url": "https://a.org/x.pdf", "kind": "pdf"},
                                                             {"url": "https://a.org/x.doc", "kind": "doc"}]),
                     dict(common, name="older_one", source="https://www.gutenberg.org/ebooks/10681",
                          original_pdf={"url": "https://a.org/old.pdf", "size": 7, "sha256": ""})]}
    data = B.merge([], old, robots=lambda url: True)
    books = {b["name"]: b for b in data["books"]}
    assert [o["kind"] for o in books["old_one"]["originals"]] == ["doc", "pdf", "html"]
    migrated = books["older_one"]["originals"]                  # an old original_pdf record, with its siblings
    assert migrated[0]["url"] == "https://a.org/old.pdf" and migrated[0]["size"] == 7
    assert any(o["kind"] == "epub" and "gutenberg" in o["url"] for o in migrated)
    gutenberg = [o for o in migrated if "www.gutenberg.org" in o["url"]]
    assert gutenberg and not any(o["may_download"] for o in gutenberg)    # its robot policy: links to open


def test_pdf_entry_lists_formats_and_is_made_from_word(monkeypatch):
    page = ('<a href="/f/guide.pdf">PDF</a><a href="/f/guide.docx">Word</a><a href="/f/guide.epub">EPUB</a>'
            '<a href="/f/unrelated.pdf">Other</a>')
    data = made_up_docx()

    def fake_fetch(url, cache=None, binary=False, tries=4):
        return {"https://agency.example.gov/pub": page, "https://agency.example.gov/f/guide.docx": data}[url]
    monkeypatch.setattr(B, "fetch", fake_fetch)
    monkeypatch.setattr(B, "allowed_by_robots", lambda url, cache=None: True)
    import refs_kit
    monkeypatch.setattr(refs_kit, "readable", lambda url, cache=None: True)
    entry = {"title": "Made-up Guide", "pdf": "https://agency.example.gov/f/guide.pdf",
             "page": "https://agency.example.gov/pub"}
    formats = B.pdf_formats(entry, entry["pdf"], entry["page"])
    assert [f["kind"] for f in formats] == ["docx", "epub"]          # the PDF itself is the book's original_pdf
    pages = B.word_copy_pages(entry, formats)
    assert pages and formats[0]["size"] == len(data) and len(formats[0]["sha256"]) == 64
    assert B.word_copy_pages(dict(entry, distribution_a=True), formats) == []     # parts cut by the PDF's bookmarks
    assert B.word_copy_pages(dict(entry, split_sections=True), formats) == []
    listed = B.pdf_formats(dict(entry, formats=[("https://agency.example.gov/f/guide.odt", "odt")]), entry["pdf"],
                           entry["page"])
    assert listed == [{"url": "https://agency.example.gov/f/guide.odt", "kind": "odt"}]   # its own list: no page read


def test_dspace_lists_every_file_of_its_record():
    streams = [{"uuid": "1", "name": "report-eng.pdf", "sizeBytes": 100},
               {"uuid": "2", "name": "report-fre.pdf", "sizeBytes": 90},
               {"uuid": "3", "name": "report-eng.docx", "sizeBytes": 50},
               {"uuid": "4", "name": "cover.jpg", "sizeBytes": 5}]
    out = B.dspace_formats("https://repo.example.org/server/api/core", streams, streams[0])
    assert [f["kind"] for f in out] == ["docx", "pdf"]
    assert out[0]["url"] == "https://repo.example.org/server/api/core/bitstreams/3/download" and out[0]["english"]


def test_driver_lists_libretexts_otl_obp_canada():
    import courses
    import open_catalogues as O
    import publications_more as M
    links = {"online": "https://chem.libretexts.org/x", "pdf": "https://downloads.libretexts.org/api/v1/download/c-1/pdf",
             "zip": "https://downloads.libretexts.org/api/v1/download/c-1/pages",
             "files": "https://downloads.libretexts.org/api/v1/download/c-1/publication",
             "lms": "https://downloads.libretexts.org/api/v1/download/c-1/thincc",
             "buy": "https://commons.libretexts.org/store/product/c-1"}
    assert [f["kind"] for f in courses.lt_formats({"links": links}, links["pdf"])] == ["zip", "zip", "imscc"]
    otl = {"formats": [{"type": "PDF", "url": "https://press.example.edu/book.pdf"},
                       {"type": "MS Word", "url": "https://press.example.edu/book.docx"},
                       {"type": "eBook", "url": "https://press.example.edu/book.epub"},
                       {"type": "Online", "url": "https://press.example.edu/book/"},
                       {"type": "Hardcopy", "url": "https://shop.example.com/book"}]}
    assert [f["kind"] for f in O.otl_formats(otl, "https://press.example.edu/book.pdf")] == ["docx", "epub", "html"]
    work = {"publications": [{"publicationType": "PDF", "locations": [{"fullTextUrl": "https://archive.org/download/"
                                                                                       "obp/obp.pdf"}]},
                             {"publicationType": "EPUB", "locations": [{"fullTextUrl": "https://archive.org/download/"
                                                                                        "obp/obp.epub"}]},
                             {"publicationType": "PAPERBACK", "locations": [{"fullTextUrl": "https://x.org/p"}]}]}
    assert O.obp_formats(work, "https://archive.org/download/obp/obp.pdf") == [
        {"url": "https://archive.org/download/obp/obp.epub", "kind": "epub"}]
    record = {"resources": [{"url": "https://publications.gc.ca/a.pdf", "format": "PDF", "language": ["en"]},
                            {"url": "https://publications.gc.ca/a.docx", "format": "DOCX", "language": ["en"]},
                            {"url": "https://publications.gc.ca/a-fr.docx", "format": "DOCX", "language": ["fr"]},
                            {"url": "https://www.canada.ca/a.html", "format": "HTML", "language": ["en"]}]}
    assert [d["kind"] for d in M.canada_documents(record)] == ["docx", "pdf"]
    assert M.canada_files(record) == [("https://publications.gc.ca/a.pdf", "")]


def test_word_files_own_heading_styles():
    """A Word file whose chapters use its own style (not "Heading 1") is still split into chapters."""
    styles = (f'<w:styles xmlns:w="{W}"><w:style w:type="paragraph" w:styleId="ChapterName"><w:name '
              'w:val="Chapter Name"/></w:style><w:style w:type="paragraph" w:styleId="TOC1"><w:name w:val="toc 1"/>'
              '<w:pPr><w:outlineLvl w:val="0"/></w:pPr></w:style><w:style w:type="paragraph" w:styleId="CaseHead">'
              '<w:name w:val="Case Head"/><w:pPr><w:outlineLvl w:val="1"/></w:pPr></w:style></w:styles>')
    body = ""
    for name in ("Contracts", "Remedies"):
        body += (f'<w:p><w:pPr><w:pStyle w:val="ChapterName"/></w:pPr><w:r><w:t>{name}</w:t></w:r></w:p>'
                 f'<w:p><w:r><w:t>{"Made-up words. " * 40}</w:t></w:r></w:p>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", f'<w:document xmlns:w="{W}"><w:body>{body}</w:body></w:document>')
        z.writestr("word/styles.xml", styles)
    data = buf.getvalue()
    assert F.style_levels(data) == {"ChapterName": 1, "CaseHead": 2}        # a table of contents is never one
    assert [p.title for p in F.word_pages(data, "Made-up Law")] == ["Contracts", "Remedies"]


def _dspace_page(handle="10986/1", rights="CC BY 3.0 IGO"):
    """A made-up DSpace 7 item page with its saved state, escaped the way Angular escapes it."""
    def stream(uuid, name, size, bundle="ORIGINAL"):
        return {"data": {"type": "bitstream", "uuid": uuid, "bundleName": bundle, "sizeBytes": size,
                         "metadata": {"dc.title": [{"value": name}]}}}
    cache = {"x/item": {"data": {"type": "item", "uuid": "11111111-2222-3333-4444-555555555555", "handle": handle,
                                 "lastModified": "2026-01-02T03:04:05Z",
                                 "metadata": {"dc.title": [{"value": "A made-up report"}],
                                              "dc.rights": [{"value": rights}],
                                              "dc.date.issued": [{"value": "2024"}]}}},
             "x/1": stream("e1", "made-up_eng.pdf", 100), "x/2": stream("f2", "made-up_fre.pdf", 900),
             "x/3": stream("t3", "made-up_eng.pdf.txt", 9, "TEXT")}
    text = json.dumps({"NGRX_STATE": {"core": {"cache/object": cache}}})
    for char, code in (("&", "&a;"), ('"', "&q;"), ("'", "&s;"), ("<", "&l;"), (">", "&g;")):
        text = text.replace(char, code)
    return f'<html><body><script id="dspace-angular-state" type="application/json">{text}</script></body></html>'


def test_dspace_record_comes_from_the_item_page_never_the_disallowed_api(monkeypatch):
    """WHO IRIS, the World Bank and FAO disallow /server/api/* except core/bitstreams in robots.txt (checked
    4 December 2026): the record is read from /handle/<handle>, the file from /server/api/core/bitstreams/<id>/content."""
    asked = []

    def fake_fetch(url, cache=None, binary=False, tries=4):
        asked.append(url)
        return _dspace_page()

    monkeypatch.setattr(B, "fetch", fake_fetch)
    monkeypatch.setattr(B, "allowed_by_robots", lambda url, cache=None: "/server/api/pid" not in url)
    record = B.dspace_record("https://repo.example.org", "10986/1")
    assert asked == ["https://repo.example.org/handle/10986/1"]
    assert record["lastModified"].startswith("2026-01-02") and B.dspace_meta(record, "dc.rights") == "CC BY 3.0 IGO"
    assert [f["name"] for f in record["files"] if f["bundleName"] == "ORIGINAL"] == ["made-up_eng.pdf",
                                                                                     "made-up_fre.pdf"]
    assert B.dspace_content_url("https://repo.example.org", "e1") == \
        "https://repo.example.org/server/api/core/bitstreams/e1/content"
    assert B.dspace_page_record("<html>no state</html>") == {}
    original = [f for f in record["files"] if f["bundleName"] == "ORIGINAL"]      # as dspace_book passes them
    out = B.dspace_formats("https://repo.example.org", original, original[0])
    assert [(f["kind"], f["english"]) for f in out] == [("pdf", False)]      # the French PDF, listed as an original
