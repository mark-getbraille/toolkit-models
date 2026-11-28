"""The braille emergency set (the owner's request of 28 November 2026): a short set of the most important survival
pages, made only of public-domain and openly licensed text, laid out for an embosser. Not a source module itself: the
survival module (survival.py, key surv:braille_emergency_set) makes the library book from it and publishes the files
it makes beside that book.

In plain words:
  - The text of the set is one plain file, braille_set/emergency-set-source.txt, written by hand from the sources it
    names (each part ends with its source; the last part lists every source and its licence). A few simple marks
    give it its shape (parse):
        @title, @subtitle, @line   the title page
        # Heading                  a section of the front matter (a new braille page, centred heading)
        #part Heading              a part (a new braille page, centred heading; listed in the contents)
        ## Heading                 a heading inside a part (cell 5; listed in the contents)
        ### Heading                a smaller heading (cell 7)
        - item / 1. item           list items (cell 1, runover cell 3)
        anything else              a paragraph (first line cell 3, runover cell 1)
  - make_files() turns it into three files for the owner and for the release:
        braille-emergency-set.brf  Unified English Braille, contracted (grade 2), translated by liblouis with the
                                   table en-ueb-g2.ctb and the BRF display table; 40 cells by 25 lines; a title page
                                   and contents pages numbered p1, p2 ..., then the text pages numbered 1, 2 ...;
                                   the braille page number at the right of line 25; lines end in CR LF and pages in
                                   a form feed, as embossers expect.
        braille-emergency-set.txt  the same text as plain print (UTF-8), for reading on a computer or notetaker.
        braille-emergency-set.docx the same text as a Word document with real headings (made here from scratch,
                                   with nothing but Python's own zip and XML, so no extra library is needed).
    liblouis is needed only for the BRF: it is looked for in TOOLKIT_LIBLOUIS (the folder liblouis was installed
    into, the same variable the Digital Accessibility Toolkit's tests use), then in build/liblouis-inst of this
    repository and of the Toolkit next to it. The files are made on a computer that has liblouis and committed in
    braille_set/; the library build only copies them, so the GitHub build needs no liblouis.
  - book_parts() gives the same text as HTML pages, one per part, for the library book.

Run from the repository's folder (needs liblouis for the BRF):
  python3 textbooks/braille_set.py                     make the three files in textbooks/braille_set/
  python3 textbooks/braille_set.py --copy <folder>     and copy them into a folder too
"""

import ctypes
import html
import io
import os
import re
import shutil
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.join(HERE, "braille_set")
SOURCE = os.path.join(FOLDER, "emergency-set-source.txt")   # the hand-written text (never overwritten)
BASENAME = "braille-emergency-set"
FILES = [f"{BASENAME}.brf", f"{BASENAME}.txt", f"{BASENAME}.docx"]

WIDTH, LINES = 40, 25                  # cells per line and lines per page of the embosser
TEXT_LINES = LINES - 1                 # line 25 holds only the braille page number
TABLE = "en-us-brf.dis,en-ueb-g2.ctb"  # UEB contracted, written as North American braille ASCII (BRF)
GUIDE_DOT = '"'                        # dot 5 in braille ASCII: the guide dots of the contents


# ====================================================================== the text

def parse(text):
    """(meta, blocks) of the set's text: meta {"title", "subtitle", "lines": [...]}; blocks [(kind, words)] with
    kind one of "front" (# heading), "part" (#part heading), "h2", "h3", "item", "para". Blank lines only part
    paragraphs; a list item's number ("1.") is kept in its words."""
    meta, blocks = {"title": "", "subtitle": "", "lines": []}, []
    for raw in text.replace("\r", "").split("\n"):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("@title "):
            meta["title"] = line[7:].strip()
        elif line.startswith("@subtitle "):
            meta["subtitle"] = line[10:].strip()
        elif line.startswith("@line "):
            meta["lines"].append(line[6:].strip())
        elif line.startswith("#part "):
            blocks.append(("part", line[6:].strip()))
        elif line.startswith("### "):
            blocks.append(("h3", line[4:].strip()))
        elif line.startswith("## "):
            blocks.append(("h2", line[3:].strip()))
        elif line.startswith("# "):
            blocks.append(("front", line[2:].strip()))
        elif line.startswith("- "):
            blocks.append(("item", line[2:].strip()))
        elif re.match(r"\d+\. ", line):
            blocks.append(("item", line))
        else:
            blocks.append(("para", line))
    return meta, blocks


def read_source(path=SOURCE):
    """The parsed set (parse) of the text file."""
    with open(path, encoding="utf-8") as f:
        return parse(f.read())


def sources_of(blocks):
    """The "Source: ..." lines of the set, in order (every part must name its source)."""
    return [words for kind, words in blocks if kind == "para" and words.startswith("Source:")]


# ====================================================================== liblouis

def find_liblouis():
    """(library file, tables folder) of a liblouis installation, or (None, None): TOOLKIT_LIBLOUIS first, then
    build/liblouis-inst of this repository and of the Digital Accessibility Toolkit's checkout beside it."""
    repo = os.path.dirname(HERE)
    for prefix in (os.environ.get("TOOLKIT_LIBLOUIS", ""), os.path.join(repo, "build", "liblouis-inst"),
                   os.path.join(os.path.dirname(repo), "video-transcriber", "build", "liblouis-inst")):
        if not prefix:
            continue
        for name in ("lib/liblouis.so", "lib/liblouis.dylib", "bin/liblouis.dll"):
            lib = os.path.join(prefix, name)
            tables = os.path.join(prefix, "share", "liblouis", "tables")
            if os.path.exists(lib) and os.path.isdir(tables):
                return lib, tables
    return None, None


class Louis:
    """A small ctypes door to liblouis: translate(text) gives the contracted UEB of one paragraph as braille ASCII."""

    def __init__(self, lib_path, tables):
        """Load the library and point it at its tables folder."""
        os.environ["LOUIS_TABLEPATH"] = tables
        self.lib = ctypes.CDLL(lib_path)
        self.lib.lou_charSize.restype = ctypes.c_int
        self.wide = ctypes.c_uint16 if self.lib.lou_charSize() == 2 else ctypes.c_uint32
        wp, ip = ctypes.POINTER(self.wide), ctypes.POINTER(ctypes.c_int)
        self.lib.lou_translateString.argtypes = [ctypes.c_char_p, wp, ip, wp, ip, ctypes.c_void_p, ctypes.c_void_p,
                                                 ctypes.c_int]
        self.lib.lou_translateString.restype = ctypes.c_int
        self.lib.lou_version.restype = ctypes.c_char_p
        self.version = self.lib.lou_version().decode()

    def translate(self, text):
        """The braille ASCII of text (one paragraph; no line breaks)."""
        if not text:
            return ""
        source = (self.wide * (len(text) + 1))(*[ord(c) for c in text])
        cap = len(text) * 4 + 64
        out = (self.wide * cap)()
        n, m = ctypes.c_int(len(text)), ctypes.c_int(cap)
        if self.lib.lou_translateString(TABLE.encode(), source, ctypes.byref(n), out, ctypes.byref(m), None, None,
                                        0) != 1:
            raise RuntimeError("liblouis could not translate a paragraph")
        return "".join(chr(out[i]) for i in range(m.value)).upper()


# ====================================================================== braille layout

def wrap(cells, first, runover, width=WIDTH):
    """The lines of one translated paragraph: the first line starts at cell first+1, the others at runover+1 (cells
    counted from 0 here). A braille word longer than a line is divided after a slash, dot or hyphen where it can be,
    else at the end of the line."""
    words, lines, line = cells.split(), [], " " * first
    for word in words:
        while True:
            room = width - len(line) - (0 if line.strip() == "" else 1)
            if len(word) <= room:
                line = (line + word) if line.strip() == "" else f"{line} {word}"
                break
            if line.strip() and len(word) <= width - runover:
                lines.append(line)
                line = " " * runover
                continue
            # a word longer than a whole line (a web address): divide it
            room = width - len(line) - (0 if line.strip() == "" else 1)
            if room < 6:                 # too little room left on this line: start the next one
                lines.append(line)
                line = " " * runover
                continue
            cut = max((word.rfind(c, 0, room) + 1 for c in "/.-"), default=0) or room
            part, word = word[:cut], word[cut:]
            lines.append((line + part) if line.strip() == "" else f"{line} {part}")
            line = " " * runover
    if line.strip():
        lines.append(line)
    return lines


def centred(cells, width=WIDTH):
    """The lines of a centred heading (at least 3 blank cells at each side, as BANA asks for long ones)."""
    out = []
    for line in wrap(cells, 0, 0, width - 6):
        text = line.strip()
        out.append(" " * ((width - len(text)) // 2) + text)
    return out


class Pages:
    """Braille pages being filled: lines go onto the current page; new_page() starts another; the page number is
    written on line 25 when the page is finished."""

    def __init__(self, number_of):
        """number_of(page index from 1) -> the page number's braille ("#A" or "P#A")."""
        self.pages, self.current, self.number_of = [], [], number_of

    def room(self):
        """How many text lines are left on the current page."""
        return TEXT_LINES - len(self.current)

    def add(self, lines, keep=1):
        """Add lines; when fewer than keep of them fit, start a new page first. A blank line at the top of a page is
        dropped."""
        if self.current and self.room() < min(keep, len(lines)):
            self.new_page()
        for line in lines:
            if not self.current and not line.strip():
                continue
            if self.room() == 0:
                self.new_page()
            self.current.append(line.rstrip())

    def new_page(self):
        """Finish the current page (if it has anything) and start an empty one."""
        if self.current:
            self.pages.append(self.current)
        self.current = []

    def finish(self):
        """Every page as 25 lines, with its number at the right end of line 25."""
        self.new_page()
        out = []
        for i, page in enumerate(self.pages, 1):
            lines = page + [""] * (TEXT_LINES - len(page))
            number = self.number_of(i)
            lines.append(" " * (WIDTH - len(number)) + number)
            out.append(lines)
        return out


def lay_out_body(blocks, louis):
    """(pages, contents) of the set's text: pages as finish() gives them; contents [(level, words, page)] of every
    front section, part and level-2 heading, with its page number."""
    pages = Pages(lambda i: louis.translate(str(i)))
    contents = []
    for kind, words in blocks:
        cells = louis.translate(words)
        if kind in ("front", "part"):
            pages.new_page()
            contents.append((1, words, len(pages.pages) + 1))
            pages.add(centred(cells) + [""])
        elif kind == "h2":
            lines = [""] + wrap(cells, 4, 4)
            pages.add(lines, keep=len(lines) + 1)       # a heading never ends a page
            contents.append((2, words, len(pages.pages) + 1))
        elif kind == "h3":
            lines = wrap(cells, 6, 6)
            pages.add(lines, keep=len(lines) + 1)
        elif kind == "item":
            pages.add(wrap(cells, 0, 2))
        else:
            pages.add(wrap(cells, 2, 0))
    return pages.finish(), contents


def contents_entry(louis, level, words, page):
    """The lines of one contents entry: the words (cell 1 for a part, cell 3 for a heading, runovers 2 cells further
    in), then guide dots and the page number at the right margin."""
    number = louis.translate(str(page))
    first, runover = (0, 2) if level == 1 else (2, 4)
    lines = wrap(louis.translate(words), first, runover, WIDTH - len(number) - 5)
    last = lines[-1]
    dots = WIDTH - len(last) - len(number) - 2
    lines[-1] = last + " " + GUIDE_DOT * dots + " " + number
    return lines


def lay_out_front(meta, contents, louis):
    """The title page and the contents pages (numbered p1, p2 ...)."""
    pages = Pages(lambda i: louis.translate(f"p{i}"))
    title = centred(louis.translate(meta["title"]))
    pages.add([""] * 3 + title + [""] + centred(louis.translate(meta["subtitle"])) + [""] * 2)
    for line in meta["lines"]:
        pages.add(centred(louis.translate(line)) + [""])
    pages.new_page()
    pages.add(centred(louis.translate("Contents")) + [""])
    for level, words, page in contents:
        lines = contents_entry(louis, level, words, page)
        pages.add(lines, keep=len(lines))
    return pages.finish()


def brf(meta, blocks, louis):
    """(BRF text, number of front pages, number of text pages) of the set."""
    body, contents = lay_out_body(blocks, louis)
    front = lay_out_front(meta, contents, louis)
    pages = front + body
    text = "\f".join("\r\n".join(page) + "\r\n" for page in pages)
    return text, len(front), len(body)


def check_brf(text):
    """The problems of a BRF text ([] when none): every page 25 lines, no line over 40 cells, only braille ASCII
    characters, and a page number at the end of line 25."""
    problems = []
    for n, page in enumerate(text.split("\f"), 1):
        lines = page.split("\r\n")
        if lines and lines[-1] == "":
            lines = lines[:-1]
        if len(lines) != LINES:
            problems.append(f"page {n} has {len(lines)} lines")
        for line in lines:
            if len(line) > WIDTH:
                problems.append(f"page {n} has a line of {len(line)} cells")
            if any(not (32 <= ord(c) <= 95) for c in line):
                problems.append(f"page {n} has a character outside braille ASCII")
        if lines and not re.search(r"[#A-Z][A-J#P]*$", lines[-1].strip() or "-"):
            problems.append(f"page {n} has no page number on line 25")
    return problems


# ====================================================================== print versions

def plain_text(meta, blocks):
    """The set as plain print text (UTF-8): headings in their own lines, underlined, list items with a dash."""
    out = [meta["title"], "=" * len(meta["title"]), "", meta["subtitle"], ""] + meta["lines"] + [""]
    contents = [("  " if k == "h2" else "") + w for k, w in blocks if k in ("front", "part", "h2")]
    out += ["Contents", "--------"] + contents + [""]
    for kind, words in blocks:
        if kind in ("front", "part"):
            out += ["", "", words.upper(), "=" * len(words), ""]
        elif kind == "h2":
            out += ["", words, "-" * len(words), ""]
        elif kind == "h3":
            out += ["", words, ""]
        elif kind == "item":
            out += [words if re.match(r"\d+\. ", words) else f"- {words}"]
        else:
            out += ["", words, ""]
    text = "\n".join(out)
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


def _w_par(words, style=None, numbered=False):
    """One WordprocessingML paragraph with a style (Title, Heading1 ...) or a plain list paragraph."""
    props = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
    if numbered:
        props = '<w:pPr><w:pStyle w:val="ListParagraph"/></w:pPr>'
    return (f'<w:p>{props}<w:r><w:t xml:space="preserve">{html.escape(words, quote=False)}</w:t></w:r></w:p>')


STYLES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:sz w:val="24"/></w:rPr>
</w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="120"/></w:pPr></w:pPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>
<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:qFormat/>
<w:rPr><w:b/><w:sz w:val="44"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:qFormat/>
<w:pPr><w:keepNext/><w:pageBreakBefore/><w:outlineLvl w:val="0"/></w:pPr>
<w:rPr><w:b/><w:sz w:val="36"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:qFormat/>
<w:pPr><w:keepNext/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:b/><w:sz w:val="30"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="heading 3"/><w:basedOn w:val="Normal"/><w:qFormat/>
<w:pPr><w:keepNext/><w:outlineLvl w:val="2"/></w:pPr><w:rPr><w:b/><w:sz w:val="26"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="ListParagraph"><w:name w:val="List Paragraph"/><w:basedOn w:val="Normal"/>
<w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr></w:style>
</w:styles>"""
CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml"
 ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
<Override PartName="/word/styles.xml"
 ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
</Types>"""
ROOT_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument"
 Target="word/document.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties"
 Target="docProps/core.xml"/>
</Relationships>"""
DOC_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles"
 Target="styles.xml"/>
</Relationships>"""


def docx(meta, blocks):
    """The set as a Word document (bytes): the title, then Heading 1 for each section and part (each on a new page),
    Heading 2 and 3 for the headings inside, list paragraphs for the items. Its zip entries carry a fixed date, so
    the same text always gives the same file."""
    body = [_w_par(meta["title"], "Title"), _w_par(meta["subtitle"])] + [_w_par(x) for x in meta["lines"]]
    styles = {"front": "Heading1", "part": "Heading1", "h2": "Heading2", "h3": "Heading3"}
    for kind, words in blocks:
        if kind in styles:
            body.append(_w_par(words, styles[kind]))
        elif kind == "item":
            body.append(_w_par(words if re.match(r"\d+\. ", words) else f"• {words}", numbered=True))
        else:
            body.append(_w_par(words))
    document = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
                + "".join(body) + '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1440" '
                'w:right="1440" w:bottom="1440" w:left="1440" w:header="720" w:footer="720" w:gutter="0"/>'
                "</w:sectPr></w:body></w:document>")
    core = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><cp:coreProperties '
            'xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>' + html.escape(meta["title"]) +
            "</dc:title><dc:creator>Digital Accessibility Toolkit (GetBraille.com)</dc:creator>"
            "<dc:language>en-US</dc:language></cp:coreProperties>")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in (("[Content_Types].xml", CONTENT_TYPES), ("_rels/.rels", ROOT_RELS),
                           ("word/_rels/document.xml.rels", DOC_RELS), ("word/document.xml", document),
                           ("word/styles.xml", STYLES), ("docProps/core.xml", core)):
            info = zipfile.ZipInfo(name, date_time=(2026, 11, 28, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)
    return buf.getvalue()


def book_parts(meta, blocks):
    """[(title, HTML)] of the set for the library book: one page per front section and part, with its headings and
    lists (escaped text only)."""
    parts, title, body, in_list = [], None, [], False

    def close():
        """End an open list."""
        nonlocal in_list
        if in_list:
            body.append("</ul>")
            in_list = False

    for kind, words in blocks:
        if kind in ("front", "part"):
            close()
            if title is not None:
                parts.append((title, "".join(body)))
            title, body = words, []
            continue
        if kind == "item":
            if not in_list:
                body.append("<ul>")
                in_list = True
            body.append(f"<li>{html.escape(words)}</li>")
            continue
        close()
        tag = {"h2": "h2", "h3": "h3"}.get(kind, "p")
        body.append(f"<{tag}>{html.escape(words)}</{tag}>")
    close()
    if title is not None:
        parts.append((title, "".join(body)))
    return parts


# ====================================================================== making the files

def make_files(folder=FOLDER, source=SOURCE, copy_to=None):
    """Make the BRF, TXT and DOCX of the set in folder (and copy them to copy_to); returns a summary dict with the
    page counts. Raises RuntimeError when liblouis is not found."""
    meta, blocks = read_source(source)
    lib, tables = find_liblouis()
    if not lib:
        raise RuntimeError("liblouis was not found: set TOOLKIT_LIBLOUIS to the folder it was installed into")
    louis = Louis(lib, tables)
    text, front, body = brf(meta, blocks, louis)
    problems = check_brf(text)
    if problems:
        raise RuntimeError("the BRF is not right: " + "; ".join(problems[:5]))
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, FILES[0]), "w", encoding="ascii", newline="") as f:
        f.write(text)
    with open(os.path.join(folder, FILES[1]), "w", encoding="utf-8", newline="\n") as f:
        f.write(plain_text(meta, blocks))
    with open(os.path.join(folder, FILES[2]), "wb") as f:
        f.write(docx(meta, blocks))
    if copy_to:
        os.makedirs(copy_to, exist_ok=True)
        for name in FILES:
            shutil.copy2(os.path.join(folder, name), os.path.join(copy_to, name))
    return {"front_pages": front, "text_pages": body, "pages": front + body, "liblouis": louis.version}


def main(argv=None):
    """The command line (see the module docstring)."""
    import argparse
    p = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    p.add_argument("--copy", default=None, help="also copy the three files into this folder")
    a = p.parse_args(argv)
    summary = make_files(copy_to=a.copy)
    print(f"Braille emergency set: {summary['pages']} braille pages ({summary['front_pages']} title and contents, "
          f"{summary['text_pages']} text), liblouis {summary['liblouis']}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
