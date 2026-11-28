"""Every format a publisher offers, Word first: the shared helper for the "originals" of every book.

The owner's decisions of 28 November 2026 (/home/user/notes/helper-rules.txt):
  - Word files are preferable to PDFs. Wherever a publisher offers a Word or other editable copy (DOCX, DOC, ODT,
    RTF), the book is built from it and it is listed FIRST among the book's originals;
  - every format a publisher offers is kept as an original (Word, PDF, EPUB, plain text, HTML packages ...), never
    just one, so Program Downloader's "Download original sources" can fetch them all;
  - we never make our own conversions: only files the publisher (or the archive holding the book) itself offers are
    listed.

What this module does, in plain words:
  - kind_of(name) tells a file's kind from its name ("docx", "pdf", "epub", "txt" ...), and ordered(formats) puts a
    list of originals in the owner's order: Word copies, then PDF, then EPUB and the other book formats, then other
    files (zip packages, data), and web pages last;
  - sibling_formats(url) finds the other formats of a book from the address of one of its files, where the publisher's
    addresses follow a known pattern:
      Internet Archive items  their file list (archive.org/metadata/<item>, one request, remembered): the uploaded
                              files and the archive's own Text PDF, EPUB, DAISY, Kindle and full text (OCR) copies;
      Project Gutenberg       the book number gives its EPUB, plain text and zipped HTML files;
      govinfo.gov             the package's ZIP (every format govinfo holds: PDF, HTML, XML and its records), and the
                              HTML of the collections that have one;
  - expand(book) adds those sibling formats to a book's originals just before it is written (build_textbooks.
    write_book), so every module gains them without its own code;
  - page_formats(html, base) reads the download links of a publication page (Word, PDF, EPUB, text ...), optionally
    only those named like the PDF that was read (report.pdf -> report.docx), for drivers that read such a page;
  - word_pages(data) makes a Word (.docx) file into the book's pages (open_refs_kit.docx_html, the small Word reader
    added for the government references), one page per first-level heading.

Nothing here imports the builder at the top (the builder imports sources, which imports the collection modules).
"""

import html
import json
import re
import urllib.parse

# Word and other editable copies, in the owner's order of preference.
WORD_KINDS = ("docx", "doc", "odt", "rtf")
# The owner's order: Word, PDF, then the other book formats; other files after them; web pages ("html") last.
BOOK_KINDS = WORD_KINDS + ("pdf", "epub", "brf", "azw3", "mobi", "daisy", "txt", "djvu")   # brf: braille-ready
LAST_KINDS = ("html",)
# File endings and their kinds, longest first where one ending contains another ("_djvu.txt" before ".txt").
FORMAT_KINDS = (("_djvu.txt", "txt"), ("_daisy.zip", "daisy"), (".epub3.images", "epub"),
                (".epub.images", "epub"), (".epub.noimages", "epub"), (".kf8.images", "azw3"),
                (".kindle.images", "mobi"), (".txt.utf-8", "txt"), (".html.images", "html"), ("-h.zip", "zip"),
                (".docx", "docx"), (".doc", "doc"), (".odt", "odt"), (".rtf", "rtf"), (".pdf", "pdf"),
                (".epub", "epub"), (".brf", "brf"), (".azw3", "azw3"), (".mobi", "mobi"), (".djvu", "djvu"), (".txt", "txt"),
                (".imscc", "imscc"), (".zip", "zip"), (".xml", "xml"), (".json", "json"), (".csv", "csv"),
                (".htm", "html"), (".html", "html"))
DOWNLOAD_KINDS = BOOK_KINDS + ("zip", "imscc")      # what page_formats takes from a publication page


def kind_of(name):
    """The kind of an original from its file name or address ("docx", "pdf", "epub", "txt" for an OCR text, "daisy"
    for a DAISY zip ...), "" when the name says nothing (a web page without an ending, a picture)."""
    low = urllib.parse.unquote(urllib.parse.urlsplit(str(name)).path if "://" in str(name) else str(name)).lower()
    return next((kind for ending, kind in FORMAT_KINDS if low.endswith(ending)), "")


def rank(kind):
    """Where a kind goes in the owner's order (smaller first): Word copies, PDF, EPUB and other book formats, then
    other files, then web pages."""
    kind = (kind or "").lower()
    if kind in BOOK_KINDS:
        return BOOK_KINDS.index(kind)
    if kind in LAST_KINDS:
        return len(BOOK_KINDS) + 2
    return len(BOOK_KINDS) + 1


def is_word(kind):
    """True for a Word or other editable copy (DOCX, DOC, ODT, RTF)."""
    return (kind or "").lower() in WORD_KINDS


def ordered(formats, kind=None):
    """The originals in the owner's order (ordered by rank, keeping the publisher's order within one kind), each
    address once (the first listing of an address wins, with any size or SHA-256 a later listing adds; the
    dictionaries themselves are kept, not copied). kind(entry)
    gives an entry's kind when it has none (default: kind_of of its address)."""
    kind = kind or (lambda f: kind_of(f.get("url", "")) or "html")
    first, out = {}, []
    for f in formats:
        url = (f or {}).get("url") or ""
        if not url:
            continue
        if url in first:
            known = first[url]
            for k in ("size", "sha256"):
                if f.get(k) and not known.get(k):
                    known[k] = f[k]
            continue
        first[url] = f                   # the same dictionary (a caller may fill in its size and SHA-256 later)
        out.append(f)
    return sorted(out, key=lambda f: rank(f.get("kind") or kind(f)))


def first_word(formats, kinds=("docx",)):
    """The first original of formats whose kind is one of kinds (the Word copy a book can be built from: .docx, which
    the Word reader reads), or None."""
    return next((f for f in formats if (f.get("kind") or kind_of(f.get("url", ""))) in kinds), None)


# ====================================================================== the Internet Archive

_IA_MEMO = {}                    # {item: its file list}, read once per run
IA_URL = re.compile(r"^https?://(?:www\.)?archive\.org/(?:details|download|metadata|stream)/([^/?#]+)", re.I)
# The archive's own copies worth keeping besides the uploaded files (its "format" names): the text PDF, EPUB, DAISY
# (for readers with print disabilities), Kindle and the full text read by OCR. Its greyscale and JPEG copies of the
# same scanned PDF, page pictures, OCR coordinates and records are left out (the same pages again, not a format).
IA_KEEP = {"Text PDF": "pdf", "Additional Text PDF": "pdf", "EPUB": "epub", "Daisy": "daisy", "DAISY": "daisy",
           "Kindle": "mobi", "MOBI": "mobi", "DjVuTXT": "txt", "Microsoft Word": "docx", "Word Document": "doc",
           "Rich Text Format": "rtf", "OpenDocument Text": "odt", "Plain Text": "txt", "Text": "txt",
           "Comic Book ZIP": "zip"}
IA_SKIP = re.compile(r"(_bw\.pdf|_jpg\.pdf|_text\.pdf|_jp2\.zip|_meta\.xml|_files\.xml|_marc\.xml|_dc\.xml|"
                     r"_scandata\.xml|_djvu\.xml|_hocr\.html|_chocr\.html\.gz|_searchtext\.txt\.gz|\.torrent|"
                     r"_page_numbers\.json|_loans\.json|_metasource\.xml)$", re.I)


def ia_identifier(url):
    """The Internet Archive item an address belongs to ("https://archive.org/download/pub-102/pub-102.pdf" ->
    "pub-102"), "" for any other address."""
    m = IA_URL.match(str(url or ""))
    return urllib.parse.unquote(m.group(1)) if m else ""


def ia_files(identifier, cache=None):
    """The file list of an Internet Archive item (its metadata, read once per run and kept in the cache folder when
    one is given); [] when it cannot be read."""
    if identifier not in _IA_MEMO:
        import build_textbooks as B
        try:
            meta = json.loads(B.fetch(f"https://archive.org/metadata/{identifier}", cache))
            _IA_MEMO[identifier] = [f for f in meta.get("files", []) if isinstance(f, dict)]
        except Exception:  # noqa: BLE001 - no file list: the book keeps the originals it has
            return []
    return _IA_MEMO[identifier]


def ia_formats_of(identifier, files):
    """[{url, kind, size, sha256?}] of the formats an Internet Archive item offers, from its file list (IA_KEEP and
    every uploaded document), in the owner's order. Files marked private (lending only) are left out."""
    out = []
    for f in files:
        name = str(f.get("name") or "")
        if not name or f.get("private") in (True, "true") or IA_SKIP.search(name):
            continue
        kind = IA_KEEP.get(str(f.get("format") or ""))
        if not kind and f.get("source") == "original" and kind_of(name) in BOOK_KINDS:
            kind = kind_of(name)            # an uploaded Word, PDF, EPUB or text file: the publisher's own
        if not kind:
            continue
        entry = {"url": f"https://archive.org/download/{identifier}/{urllib.parse.quote(name)}", "kind": kind,
                 "size": int(f.get("size") or 0)}
        if re.fullmatch(r"[0-9a-f]{64}", str(f.get("sha256") or "")):
            entry["sha256"] = f["sha256"]
        out.append(entry)
    return ordered(out)


def ia_formats(identifier, cache=None):
    """[{url, kind, size}] of every format of an Internet Archive item (ia_formats_of its file list)."""
    return ia_formats_of(identifier, ia_files(identifier, cache)) if identifier else []


# ====================================================================== Project Gutenberg and govinfo (by pattern)

GUTENBERG_NUMBER = re.compile(r"gutenberg\.(?:org|pglaf\.org)/(?:ebooks/|cache/epub/|files/|(?:\d/)+)(\d+)(?=[/.?#]|$)")


def gutenberg_number(url):
    """The Project Gutenberg book number in an address (www.gutenberg.org/ebooks/10681, gutenberg.pglaf.org/1/0/6/8/
    10681/10681-0.txt -> "10681"), "" when there is none."""
    m = GUTENBERG_NUMBER.search(str(url or ""))
    return m.group(1) if m else ""


def gutenberg_formats(number):
    """The files Project Gutenberg offers for every book, by its number: EPUB 3 with pictures, EPUB without pictures,
    plain text (UTF-8) and the zipped HTML. Its website asks programs to use its mirrors (sources.
    NO_AUTOMATED_DOWNLOAD), so these are listed as links to open."""
    if not number:
        return []
    base = f"https://www.gutenberg.org/cache/epub/{number}/pg{number}"
    return [{"url": f"{base}-images-3.epub", "kind": "epub"}, {"url": f"{base}.epub", "kind": "epub"},
            {"url": f"{base}.txt", "kind": "txt"}, {"url": f"{base}-h.zip", "kind": "zip"}]


GOVINFO_PDF = re.compile(r"^https?://www\.govinfo\.gov/(?:content|link|app/details)/pkg/([A-Z0-9][A-Za-z0-9_.-]*)"
                         r"(?:/pdf/([A-Za-z0-9_.-]+)\.pdf)?", re.I)
GOVINFO_DETAILS = re.compile(r"^https?://www\.govinfo\.gov/app/details/([A-Z0-9][A-Za-z0-9_.-]*)(?:/([A-Za-z0-9_.-]+))?")
# The govinfo collections whose documents have an HTML copy beside the PDF (at /html/<granule>.htm).
GOVINFO_HTML = ("USCODE", "PLAW", "BILLS", "FR", "CRPT", "CHRG", "CPRT", "CDOC", "CREC", "CRECB")


def govinfo_formats(url):
    """The other formats of a govinfo.gov document, from the address of its PDF or details page: the package's ZIP
    (govinfo's "ZIP" download: every format it holds, PDF, HTML, XML and its records) and, for the collections that
    have one (GOVINFO_HTML), the document's HTML."""
    m = GOVINFO_PDF.match(str(url or "")) or GOVINFO_DETAILS.match(str(url or ""))
    if not m:
        return []
    package, granule = m.group(1), m.group(2) or m.group(1)
    if re.search(r"(?i)\.(zip|xml|htm|html|pdf|txt)$", package):
        return []                        # the address of one of the package's own files (its ZIP ...), not a document
    out = [{"url": f"https://www.govinfo.gov/content/pkg/{package}.zip", "kind": "zip"}]
    if package.split("-", 1)[0].upper() in GOVINFO_HTML:
        out.insert(0, {"url": f"https://www.govinfo.gov/content/pkg/{package}/html/{granule}.htm", "kind": "html"})
    return out


# ====================================================================== every format of a book

def sibling_formats(url, cache=None, network=True):
    """The other formats of the book an address belongs to, where its publisher's addresses follow a known pattern
    (see the module notes); network=False reads no file list (only the address patterns)."""
    if ia_identifier(url):
        return ia_formats(ia_identifier(url), cache) if network else []
    if gutenberg_number(url):
        return gutenberg_formats(gutenberg_number(url))
    if "govinfo.gov/" in str(url):
        return govinfo_formats(url)
    return []


def book_addresses(book):
    """Every address a Book names as its original (its original PDF and EPUB, its originals and its source page)."""
    import build_textbooks as B
    urls = [book.original_pdf.get("url"), book.original_epub.get("url")]
    urls += [o.get("url") for o in book.originals]
    urls.append(B.source_address(book.source))
    return [u for u in urls if u]


def expand(book, cache=None, network=True):
    """Add to book.originals every other format its publisher offers (sibling_formats of each of its addresses; an
    Internet Archive item is asked once), and put them in the owner's order. Returns the formats added."""
    added, asked = [], set()
    have = set(book_addresses(book))
    for url in book_addresses(book):
        key = ia_identifier(url) or gutenberg_number(url) or url
        if key in asked:
            continue
        asked.add(key)
        for f in sibling_formats(url, cache, network):
            if f["url"] not in have:
                have.add(f["url"])
                added.append(f)
    if added:
        book.originals = ordered(list(book.originals) + added)
    return added


def entry_formats(entry_originals_candidates):
    """The candidates of a catalogue entry built before (build_textbooks.entry_originals) with the formats their
    addresses' patterns give (no file list is read), in the owner's order."""
    out = list(entry_originals_candidates)
    for c in entry_originals_candidates:
        out += sibling_formats((c or {}).get("url", ""), network=False)
    return ordered([c for c in out if (c or {}).get("url")])


# ====================================================================== publication pages

def stem(url):
    """A file's name without its ending, in small letters ("https://x.gov/a/Report-2024.pdf" -> "report-2024")."""
    name = urllib.parse.unquote(urllib.parse.urlsplit(str(url)).path).rstrip("/").rsplit("/", 1)[-1].lower()
    return re.sub(r"\.[a-z0-9]{2,5}$", "", name)


def page_formats(page_html, base, like=None, kinds=DOWNLOAD_KINDS, pattern=None):
    """[{url, kind}] of the downloadable files a publication page links (Word, PDF, EPUB, braille-ready, text,
    zip ...), in the owner's order. like: the address of the file that was read; then only files with the same name
    (report.pdf -> report.docx, report.epub) are taken, so a page that links many publications gives only this one's
    formats; pattern: a regular expression of more addresses to take (a book's braille-ready volumes, named
    differently)."""
    out, seen = [], set()
    for href in re.findall(r'href\s*=\s*["\']([^"\']+)["\']', page_html or "", re.I):
        url = urllib.parse.urljoin(base, html.unescape(href.strip()))
        url = urllib.parse.quote(url, safe=":/?&=%#+@;,~!$'()*[]")      # spaces in a file name as %20
        kind = kind_of(url)
        if kind not in kinds or url in seen or not url.startswith(("http://", "https://")):
            continue
        if like and stem(url) != stem(like) and not (pattern and re.search(pattern, urllib.parse.unquote(url))):
            continue
        seen.add(url)
        out.append({"url": url, "kind": kind})
    return ordered(out)


def spec_formats(items):
    """[{url, kind}] from a module's own list of formats: dictionaries {url, kind?}, (address, kind) pairs or plain
    addresses, in the owner's order."""
    out = []
    for item in items or []:
        if isinstance(item, dict) and item.get("url"):
            out.append(dict(item, kind=item.get("kind") or kind_of(item["url"]) or "html"))
        elif isinstance(item, (list, tuple)) and item:
            out.append({"url": item[0], "kind": (item[1] if len(item) > 1 else "") or kind_of(item[0]) or "html"})
        elif isinstance(item, str) and item:
            out.append({"url": item, "kind": kind_of(item) or "html"})
    return ordered(out)


# ====================================================================== building from the Word file

W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def style_levels(data):
    """{style id: heading level (1 = chapter)} of a Word file's own paragraph styles that are headings but not named
    "Heading 1" to "Heading 6" (which the reader knows): a style with an outline level (directly or through the style
    it is based on), else one named like a chapter or part title (level 1), a heading (2) or a subheading (3).
    Tables of contents are never headings. {} when the file has no styles part."""
    import io
    import xml.etree.ElementTree as ET
    import zipfile
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            root = ET.fromstring(z.read("word/styles.xml"))
    except (KeyError, zipfile.BadZipFile, ET.ParseError):
        return {}
    styles = {}
    for st in root.iter(f"{W_NS}style"):
        if st.get(f"{W_NS}type") != "paragraph":
            continue
        sid = st.get(f"{W_NS}styleId") or ""
        name = (st.find(f"{W_NS}name").get(f"{W_NS}val") if st.find(f"{W_NS}name") is not None else "") or sid
        outline = st.find(f"{W_NS}pPr/{W_NS}outlineLvl")
        based = st.find(f"{W_NS}basedOn")
        styles[sid] = (name, int(outline.get(f"{W_NS}val")) if outline is not None else None,
                       based.get(f"{W_NS}val") if based is not None else "")

    def outline_of(sid, depth=0):
        """The outline level of a style, through the styles it is based on (None when it has none)."""
        if sid not in styles or depth > 10:
            return None
        name, outline, based = styles[sid]
        return outline if outline is not None else outline_of(based, depth + 1)

    out = {}
    for sid, (name, _outline, _based) in styles.items():
        words = f"{sid} {name}".lower()
        if re.search(r"\btoc|contents", words) or any(re.fullmatch(r"heading ?\d|title", w.lower())
                                                     for w in (sid, name)):
            continue                     # tables of contents, and the styles the reader knows itself
        outline = outline_of(sid)
        if outline is not None and outline < 9:
            out[sid] = min(outline + 1, 5)
        elif re.search(r"chapter|^part ?(title|name)|parttitle", words):
            out[sid] = 1
        elif re.search(r"subheading|sub-heading|subhead", words):
            out[sid] = 3
        elif re.search(r"heading", words):
            out[sid] = 2
    return out


def word_pages(data, title, smallest=300):
    """[Page] of a Word (.docx) file: its text (open_refs_kit.docx_html: headings, including the file's own heading
    styles (style_levels), lists and tables, the words unchanged) split at its highest level of headings that occurs
    at least twice (its chapters); what comes before the first heading is the front matter, and a piece shorter than
    smallest characters joins the one before it. [] when the file has no text."""
    import build_textbooks as B
    import open_refs_kit as G
    body = G.docx_html(data, style_levels(data))
    if not re.sub(r"<[^>]+>", "", body).strip():
        return []
    level = next((n for n in range(2, 7) if len(re.findall(rf"<h{n}>", body)) >= 2), 0)
    if not level:
        return [B.Page("part-1-" + B.slug(title, 40), title, body, 1)]
    parts = []
    for part in re.split(rf"(?=<h{level}>)", body):
        if not part.strip():
            continue
        m = re.match(rf"<h{level}>(.*?)</h{level}>", part)
        name = html.unescape(m.group(1)) if m else ("Front matter" if parts else title)
        if parts and len(re.sub(r"<[^>]+>", "", part)) < smallest:
            parts[-1][1] += part
        else:
            parts.append([name, part])
    return [B.Page(f"part-{i}-{B.slug(name, 40)}", name, part, i) for i, (name, part) in enumerate(parts, 1)]
