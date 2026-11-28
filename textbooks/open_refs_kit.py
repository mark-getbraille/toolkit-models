"""Shared helpers for the four reference modules added on 2026-11-28 from the research notes on openly licensed
sources (access_refs.py, open_textbooks.py, gov_refs.py with dictionary_refs.py, and skills_refs.py). Not a source
module itself (it is not in more_refs.MODULES).

What it gives them, in plain words:
  - web(): a web guide read by following its links from its contents page (any country, any open licence), its
    licence line checked on its licence page at every build;
  - listed_maker(): a web guide whose pages are listed in the site's sitemap (also sitemaps that are not named
    "sitemap...xml"), optionally cut into pieces (one book per letter, say) so no build job is too big;
  - repo_maker(): documentation kept as Markdown files in a public git repository, read by one shallow git clone (the
    way tech_kb.py reads Microsoft's), its licence file checked on raw.githubusercontent.com at every build;
  - pdf_set_maker(): one book made of several PDFs (a journal issue, a set of guides), each PDF one page, its licence
    line checked on its page at every build;
  - tar_pdf_maker(): one book made of the PDFs inside one .tar.gz archive (Kuphaldt's worksheets);
  - dspace_maker(): one report of a DSpace repository (the World Bank's) per key, built only when its own record
    still gives an open licence (a non-commercial one is refused: the toolkit is sold);
  - texinfo_html(): a Texinfo manual's source turned into pages (Speech Dispatcher's manual).

Every maker returns (make(name, work, cache, left_out, limit) -> Book or None, sign(name) -> str), the pair
refs_kit.Collection expects. Nothing here imports the builder at the top (the builder imports sources, which imports
the modules at its end).
"""

import datetime
import gzip
import hashlib
import html
import io
import os
import re
import sys
import tarfile
import tempfile
import urllib.error
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refs_kit as K  # noqa: E402

# Licence addresses used by the modules.
CC_BY_3 = "https://creativecommons.org/licenses/by/3.0/"
CC_BY_3_US = "https://creativecommons.org/licenses/by/3.0/us/"
CC_BY_3_IGO = "https://creativecommons.org/licenses/by/3.0/igo/"
CC_BY_4 = "https://creativecommons.org/licenses/by/4.0/"
CC_BY_SA_3 = "https://creativecommons.org/licenses/by-sa/3.0/"
CC_BY_SA_4 = "https://creativecommons.org/licenses/by-sa/4.0/"
GPL_2 = "https://www.gnu.org/licenses/old-licenses/gpl-2.0.html"
GPL_3 = "https://www.gnu.org/licenses/gpl-3.0.html"
GFDL = "https://www.gnu.org/licenses/fdl-1.3.html"
MIT_URL = "https://opensource.org/license/mit"
OGL_UK = "https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/"
OGL_CANADA = "https://open.canada.ca/en/open-government-licence-canada"

# The licences these modules add to sources.ALLOWED (through more_refs.allowed()): the MIT licence (permissive, like
# the BSD licence already allowed) and the licence of the GNU dictionary (GPL, share-alike).
ALLOWED = {"MIT": "open", "GPL-2.0-or-later": "share-alike", "GPL-3.0-or-later": "share-alike"}

# Where a page's text is: the <main> element, or the whole <body> with the menus, header and footer left out.
MAIN = K.MAIN
BODY = (r"<body\b[^>]*>", r"</body>")
DROP = K.DROP + [r"<header\b.*?</header>", r"<footer\b.*?</footer>"]


def web(group, name, title, subject, publisher, country, licence, licence_url, licence_page, licence_text, start,
        pages, description, notice, depth=2, follow=None, units=None, limit=300, content=None, drop=None, **more):
    """A web guide entry read by crawling (directory_sources.crawl) from start (one address or a list): the pages
    whose address matches pages are kept, following the pages themselves (or follow) depth levels deep, at most
    limit. licence_page must still contain licence_text (a regular expression) at every build."""
    starts = [start] if isinstance(start, str) else list(start)
    return dict(dict(K.WEB, group=group, country=country, licence=licence, licence_url=licence_url,
                     licence_page=licence_page, licence_text=licence_text),
                name=name, title=title, subject=subject, publisher=publisher, source=starts[0],
                description=description, notice=notice, crawl=[(s, depth) for s in starts],
                follow=follow or pages, pages=pages, unit_rules=list(units or []), limit=limit,
                content=content or MAIN, drop=drop or DROP, **more)


# ====================================================================== sitemaps

def sitemap_urls(sitemap, cache=None, rounds=2):
    """Every page address listed in a sitemap, following a sitemap index into the sitemaps it lists (any <loc> that
    looks like a sitemap: ends in .xml or has "sitemap" in it), up to rounds levels deep."""
    import build_textbooks as B
    found, todo, seen = [], [sitemap], set()
    for _round in range(rounds + 1):
        nxt = []
        for url in todo:
            if url in seen or not K.readable(url, cache):
                continue
            seen.add(url)
            try:
                if url.endswith(".gz"):          # a compressed sitemap (MediaWiki's)
                    data = B.fetch(url, cache, binary=True)
                    text = (gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data).decode("utf-8", "replace")
                else:
                    text = B.fetch(url, cache)
            except (urllib.error.URLError, OSError, EOFError):
                continue
            for loc in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", text):
                loc = html.unescape(loc)
                (nxt if re.search(r"\.xml(\.gz)?$|sitemap", loc, re.I) else found).append(loc)
        todo = nxt
    return list(dict.fromkeys(found))


def piece_filter(piece, rules):
    """The regular expression of a piece (rules: {piece: expression}); None for no piece (the whole list)."""
    return rules.get(piece) if piece else None


def listed_maker(prefix, entry, sitemap, pieces=None, address_of=None):
    """(make, sign) of a web guide whose pages come from sitemap (only those matching entry["pages"]). pieces:
    {piece: regular expression of the addresses in that piece} for a big site cut into several books (keys
    "<prefix>:<name>:<piece>"). address_of: a function giving the address to read for a listed one (or None)."""
    pieces = pieces or {}

    def urls(name, cache=None):
        piece = name.split(":", 1)[1] if ":" in name else ""
        rule = piece_filter(piece, pieces)
        out = []
        for u in sitemap_urls(sitemap, cache):
            u = address_of(u) if address_of else u
            if u and re.match(entry["pages"], u) and (rule is None or re.search(rule, u)):
                out.append(u)
        return list(dict.fromkeys(out))

    def make(name, work, cache=None, left_out=None, limit=None):
        import directory_sources as D
        left_out = left_out if left_out is not None else []
        piece = name.split(":", 1)[1] if ":" in name else ""
        found = urls(name, cache)
        if not found:
            left_out.append({"title": entry["title"], "reason": f"Its sitemap ({sitemap}) lists no pages now."})
            return None
        spec = dict(entry, urls=found, sitemap="", start=[], crawl=None, limit=max(len(found), 1))
        if piece:
            spec["title"] = f"{entry['title']}: {entry.get('piece_titles', {}).get(piece, piece.upper())}"
        book = D.guide_book(spec, cache, left_out, limit)
        if book is None:
            return None
        book.name = f"{prefix}_{entry['name']}" + (f"_{re.sub(r'[^a-z0-9]+', '_', piece)}" if piece else "")
        for field in ("published", "notice", "region", "language"):
            if entry.get(field):
                setattr(book, field, entry[field])
        return book

    def sign(name):
        import directory_sources as D
        return K.sha(urls(name), D.month_token())

    return make, sign


# ====================================================================== Markdown in git repositories

def strip_mdx(text):
    """Markdown of an MDX page: its import and export lines and its JSX tags left out (the words between them
    kept)."""
    text = re.sub(r"^(import|export)\s.*$", "", text, flags=re.M)
    return re.sub(r"</?[A-Z][A-Za-z0-9.]*\b[^>]*?/?>", "", text)


def repo_files(clone, folders, exts, skip=None):
    """[(part, path)] of the files with one of exts under folders of a clone, in sorted order; the part is the
    folder below the named one (or the named folder's own last name)."""
    out = []
    for folder in folders:
        base = os.path.join(clone, folder)
        if os.path.isfile(base):
            out.append((os.path.basename(os.path.dirname(base)) or "Contents", base))
            continue
        for root, dirs, files in os.walk(base):
            dirs.sort()
            for f in sorted(files):
                path = os.path.join(root, f)
                rel = os.path.relpath(path, clone).replace(os.sep, "/")
                if not f.lower().endswith(tuple(exts)) or (skip and re.search(skip, rel)):
                    continue
                below = os.path.relpath(root, base).split(os.sep)[0]
                part = below if below != "." else (os.path.basename(base.rstrip("/")) or "Contents")
                out.append((part.replace("-", " ").replace("_", " ").strip().capitalize() or "Contents", path))
    return out


def repo_maker(prefix, spec):
    """(make, sign) of one book made from the Markdown files of a public git repository. spec: name, title,
    subject, group, publisher, country, licence, licence_url, description, notice, repo ("owner/name"), branch,
    folders (folders or files, relative to the repository), exts (default .md), skip (a regular expression of
    paths left out), licence_file and licence_text (the licence file must still say it), published (optional), part
    (one part name for every page, instead of one part per folder)."""

    def make(name, work, cache=None, left_out=None, limit=None):
        import build_textbooks as B
        import refs_common as R
        import tech_kb as T
        left_out = left_out if left_out is not None else []
        raw = f"https://raw.githubusercontent.com/{spec['repo']}/{spec['branch']}/{spec['licence_file']}"
        try:
            licence_text = B.fetch(raw, cache) if K.readable(raw, cache) else ""
        except (urllib.error.URLError, OSError):
            licence_text = ""
        if not re.search(spec["licence_text"], " ".join(licence_text.split())):
            left_out.append({"title": spec["title"], "reason": f"Its repository's licence file ({raw}) could not be "
                             "read or no longer states the licence that was checked."})
            return None
        exts = spec.get("exts", (".md",))
        patterns = [f"/{f}" if "." in f.rsplit("/", 1)[-1] else f"/{f}/**" for f in spec["folders"]]
        clone = R.shallow_clone(f"https://github.com/{spec['repo']}", work, patterns, ref=spec["branch"])
        commit, commit_date = R.git_facts(clone)
        plan = repo_files(clone, spec["folders"], exts, spec.get("skip"))
        if limit:
            plan = plan[:limit]
        links, used = {}, set()
        for _part, path in plan:
            page = B.slug(re.sub(r"\.\w+$", "", os.path.relpath(path, clone).replace(os.sep, "-")), 90)
            while page in used:
                page += "-2"
            used.add(page)
            links[os.path.normpath(path)] = page
            links[os.path.normpath(re.sub(r"\.\w+$", "", path))] = page
        book = K.new_book(f"{prefix}_{spec['name']}", spec["title"], spec["subject"], spec["group"], spec["publisher"],
                          spec["licence"], spec["licence_url"], f"https://github.com/{spec['repo']}",
                          spec["description"], spec["notice"], country=spec.get("country", "International"),
                          changes="its Markdown files made into web pages (pictures replaced by their descriptions)")
        parts = {}
        for part, path in plan:
            part = spec.get("part") or part          # one part for the whole book, when the spec names it
            with open(path, encoding="utf-8", errors="replace") as f:
                text = f.read()
            if path.endswith(".mdx"):
                text = strip_mdx(text)
            title, body = T.md_page(text, path, clone, links, "md")
            if not R.page_text(body):
                continue
            number = parts.setdefault(part, len(parts) + 1)
            rel = os.path.relpath(path, clone).replace(os.sep, "/")
            book.pages.append(B.Page(links[os.path.normpath(path)], title or os.path.basename(rel), body, number,
                                     part))
        book.published = spec.get("published") or commit_date
        book.version = f"{spec['repo']} commit {commit[:12]} of {commit_date}"
        book.originals = [{"url": f"https://github.com/{spec['repo']}", "kind": "html"}, {"url": raw, "kind": "txt"}]
        return book

    def sign(name):
        import updates
        return updates.git_head(f"https://github.com/{spec['repo']}") or ""

    return make, sign


# ====================================================================== sets of PDFs

def pdf_title(body, fallback):
    """A page title from a PDF's text: its first line of words (up to 120 letters), or fallback."""
    words = " ".join(html.unescape(re.sub(r"<[^>]+>|\[Page \d+\]", " ", body[:3000])).split())
    words = re.split(r"(?<=[a-z0-9.?!])\s{1,}(?=[A-Z][a-z])", words)[0] if words else ""
    return (words[:120].rsplit(" ", 1)[0] + "...") if len(words) > 120 else (words or fallback)


def licence_still_stated(page, text_rule, cache=None):
    """True when page still says text_rule (a regular expression), in its HTML or its words."""
    import build_textbooks as B
    if not K.readable(page, cache):
        return False
    try:
        page_html = B.fetch(page, cache)
    except (urllib.error.URLError, OSError):
        return False
    words = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", page_html)).split())
    return bool(re.search(text_rule, page_html) or re.search(text_rule, words))


def pdf_links(page, pattern, cache=None):
    """The PDF addresses page links that match pattern, in order."""
    import build_textbooks as B
    import directory_sources as D
    if not K.readable(page, cache):
        return []
    return [u for u in D.any_links(B.fetch(page, cache), page) if re.search(pattern, u)]


def pdf_set_maker(prefix, spec, pieces=None):
    """(make, sign) of a book made of several PDFs, each one page. spec: the usual book fields, licence_page and
    licence_text, and either pdfs ([(title or "", address)]) or pages (pages whose PDF links matching pdf_pattern
    are the PDFs). pieces: {piece: [pages]} for a source cut into several books (keys "<prefix>:<name>:<piece>"),
    with piece_titles {piece: words}."""
    pieces = pieces or {}

    def plan(name, cache=None):
        piece = name.split(":", 1)[1] if ":" in name else ""
        if spec.get("pdfs"):
            return list(spec["pdfs"])
        out = []
        for page in (pieces.get(piece) if piece else spec.get("pages", [])) or []:
            out += [("", u) for u in pdf_links(page, spec.get("pdf_pattern", r"\.pdf$"), cache)]
        return list(dict.fromkeys(out))

    def make(name, work, cache=None, left_out=None, limit=None):
        import build_textbooks as B
        import publications_more as PM
        left_out = left_out if left_out is not None else []
        piece = name.split(":", 1)[1] if ":" in name else ""
        if not licence_still_stated(spec["licence_page"], spec["licence_text"], cache):
            left_out.append({"title": spec["title"], "reason": f"Its licence page ({spec['licence_page']}) no longer "
                             "states the licence that was checked."})
            return None
        title = spec["title"] + (f": {spec.get('piece_titles', {}).get(piece, piece)}" if piece else "")
        book = K.new_book(f"{prefix}_{spec['name']}" + (f"_{re.sub(r'[^a-z0-9]+', '_', piece)}" if piece else ""),
                          title, spec["subject"], spec["group"], spec["publisher"], spec["licence"],
                          spec["licence_url"], spec.get("source") or spec["licence_page"], spec["description"],
                          spec["notice"], country=spec.get("country", "International"),
                          changes="each PDF's text made into one web page (pictures left out)")
        items = plan(name, cache)
        if limit:
            items = items[:limit]
        for number, (words, url) in enumerate(items, 1):
            body, _count = PM.pdf_item_body(url, cache, left_out, words or url)
            if not body:
                continue
            page_title = words or pdf_title(body, url.rsplit("/", 1)[-1])
            body = f'<p>Original: <a href="{B.esc(url)}">{B.esc(url)}</a></p>' + body
            book.pages.append(B.Page(f"{number:03d}-{B.slug(page_title, 50)}", page_title, body, 0, ""))
            book.originals.append({"url": url, "kind": "pdf"})
        book.published = spec.get("published", "")
        return book

    def sign(name):
        import directory_sources as D
        return K.sha(plan(name), D.month_token())

    return make, sign


def tar_pdf_maker(prefix, spec):
    """(make, sign) of a book made of the PDFs inside one .tar.gz archive (spec["archive"]), each PDF one page,
    sorted by file name; its licence line checked on spec["licence_page"] at every build."""

    def make(name, work, cache=None, left_out=None, limit=None):
        import build_textbooks as B
        left_out = left_out if left_out is not None else []
        if not licence_still_stated(spec["licence_page"], spec["licence_text"], cache):
            left_out.append({"title": spec["title"], "reason": f"Its licence page ({spec['licence_page']}) no longer "
                             "states the licence that was checked."})
            return None
        if not K.readable(spec["archive"], cache):
            left_out.append({"title": spec["title"], "reason": "The site's robots.txt does not allow its archive."})
            return None
        path = K.download_file(spec["archive"], cache, f"{prefix}_{spec['name']}.tar.gz", max_age_days=30)
        book = K.new_book(f"{prefix}_{spec['name']}", spec["title"], spec["subject"], spec["group"],
                          spec["publisher"], spec["licence"], spec["licence_url"], spec["licence_page"],
                          spec["description"], spec["notice"], country=spec.get("country", "United States"),
                          changes="each worksheet PDF's text made into one web page (pictures left out)")
        with tarfile.open(path, "r:gz") as tar:
            members = sorted((m for m in tar.getmembers() if m.isfile() and m.name.lower().endswith(".pdf")),
                             key=lambda m: m.name)
            if limit:
                members = members[:limit]
            for m in members:
                data = tar.extractfile(m).read()
                with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
                    f.write(data)
                    tmp = f.name
                try:
                    text = B.PdfText(tmp)
                    body = B.part_html(text, 0, min(text.count, 60))
                except Exception:  # noqa: BLE001 - a broken PDF in the archive is skipped and said
                    left_out.append({"title": m.name, "reason": "This PDF in the archive could not be read."})
                    continue
                finally:
                    os.unlink(tmp)
                if not body.strip():
                    continue
                base = os.path.basename(m.name)[:-4]
                book.pages.append(B.Page(B.slug(base, 60), pdf_title(body, base), body, 0, ""))
        book.published = spec.get("published", "")
        book.originals = [{"url": spec["archive"], "kind": "zip"}]
        return book

    def sign(name):
        return K.last_modified(spec["archive"]) or ""

    return make, sign


# ====================================================================== DSpace reports

def dspace_maker(prefix, site, records, subject, body):
    """(make, sign) of one DSpace report per key "<prefix>:<base>:<number>", where records is {number: (handle,
    title)}. build_textbooks.dspace_book reads the record's licence, title and PDF; the book is kept only when that
    licence is an open one (CC BY): a non-commercial or no-derivatives record is refused, because the toolkit is
    sold."""

    def make(name, work, cache=None, left_out=None, limit=None):
        import build_textbooks as B
        left_out = left_out if left_out is not None else []
        number = name.split(":", 1)[1] if ":" in name else ""
        if number not in records:
            left_out.append({"title": name, "reason": "Unknown report."})
            return None
        handle, title = records[number]
        book = B.dspace_book((site, handle, f"{prefix}_worldbank_{number}", title, subject, body, "CC BY 3.0 IGO"),
                             work, cache, left_out)
        if book is None:
            return None
        if B.licence_kind(B.licence_short(book.licence)) != "open":
            left_out.append({"title": title, "reason": f"Its record's licence ({book.licence}) is not an open one; "
                             "the toolkit is sold, so only CC BY reports are kept."})
            return None
        if limit:
            book.pages = book.pages[:limit]
        return book

    def sign(name):
        import directory_sources as D
        return K.sha(records.get(name.split(":", 1)[-1]), D.month_token())

    return make, sign


# ====================================================================== Texinfo

TEXI_HEADS = {"chapter": 1, "unnumbered": 1, "appendix": 1, "section": 2, "unnumberedsec": 2, "appendixsec": 2,
              "subsection": 3, "unnumberedsubsec": 3, "subsubsection": 4}


def texinfo_pages(text):
    """[(title, HTML)] of a Texinfo manual: one page per chapter (its sections as headings inside it). Texinfo's
    @-commands are turned into plain words: @code{x} -> x, examples kept as preformatted text, lists as lists, and
    the commands that only steer printing (@node, @cindex, @set and the like) left out."""
    text = text.replace("\r", "")
    text = re.sub(r"@c(omment)?\b[^\n]*", "", text)
    text = re.sub(r"@ignore\b.*?@end ignore", "", text, flags=re.S)
    text = re.sub(r"@(iftex|ifhtml|tex|html|titlepage|macro)\b.*?@end \1", "", text, flags=re.S)
    text = re.sub(r"@menu\b.*?@end menu", "", text, flags=re.S)
    text = re.sub(r"@(?:email|url|uref)\{([^},]*)(?:,\s*([^}]*))?\}", lambda m: m.group(2) or m.group(1), text)
    text = re.sub(r"@x?ref\{([^},]*)[^}]*\}", r"see \1", text)
    text = re.sub(r"@pxref\{([^},]*)[^}]*\}", r"see \1", text)
    for _ in range(3):
        text = re.sub(r"@(?:code|samp|var|emph|strong|file|kbd|key|command|option|env|dfn|cite|acronym|abbr|t|b|i|r|"
                      r"sc|w|asis|math|footnote|dmn|indicateurl)\{([^{}]*)\}", r"\1", text)
    text = text.replace("@@", "\x01").replace("@{", "{").replace("@}", "}").replace("@dots{}", "...")
    text = text.replace("@copyright{}", "(C)").replace("@tab", "\t").replace("@*", "\n")
    pages, title, parts, para, mode = [], "", [], [], ""

    def flush():
        if para:
            words = " ".join(" ".join(para).split())
            if words:
                parts.append(f"<p>{html.escape(words)}</p>")
            para.clear()

    for line in text.split("\n"):
        m = re.match(r"@(\w+)\s*(.*)$", line)
        if mode == "pre":
            if re.match(r"@end (example|smallexample|verbatim|lisp|display|format)\b", line):
                parts.append("</pre>")
                mode = ""
            else:
                parts.append(html.escape(line.replace("\x01", "@")) + "\n")
            continue
        if m and m.group(1) in TEXI_HEADS:
            flush()
            level = TEXI_HEADS[m.group(1)]
            if level == 1:
                if title and parts:
                    pages.append((title, "".join(parts)))
                title, parts = m.group(2).strip(), []
            else:
                parts.append(f"<h{level}>{html.escape(m.group(2).strip())}</h{level}>")
            continue
        if m and m.group(1) in ("example", "smallexample", "verbatim", "lisp", "display", "format"):
            flush()
            parts.append("<pre>")
            mode = "pre"
            continue
        if m and m.group(1) in ("itemize", "enumerate", "table", "ftable", "vtable", "multitable"):
            flush()
            parts.append("<ul>")
            continue
        if m and m.group(1) == "end" and m.group(2).split()[:1] and m.group(2).split()[0] in (
                "itemize", "enumerate", "table", "ftable", "vtable", "multitable"):
            flush()
            parts.append("</ul>")
            continue
        if m and m.group(1) in ("item", "itemx"):
            flush()
            parts.append(f"<li>{html.escape(m.group(2).strip())}</li>" if m.group(2).strip() else "<li></li>")
            continue
        if m and m.group(1) in ("deffn", "defun", "defvar", "deftypefn", "defopt"):
            flush()
            parts.append(f"<h4>{html.escape(m.group(2).strip())}</h4>")
            continue
        if m and (m.group(1) in ("node", "cindex", "findex", "vindex", "kindex", "set", "setfilename", "settitle",
                                 "include", "printindex", "end", "noindent", "page", "contents", "bye", "top",
                                 "dircategory", "direntry", "copying", "insertcopying", "syncodeindex", "finalout",
                                 "setchapternewpage", "headings", "paragraphindent", "documentencoding", "sp",
                                 "vskip", "author", "title", "subtitle", "center", "group", "need", "exampleindent",
                                 "defcodeindex", "ifinfo", "ifnottex", "ifnothtml", "shorttitlepage", "detailmenu",
                                 "quotation", "cartouche", "subheading", "heading")
                  or line.startswith("\\input")):
            if m and m.group(1) in ("subheading", "heading") and m.group(2).strip():
                flush()
                parts.append(f"<h3>{html.escape(m.group(2).strip())}</h3>")
            continue
        if not line.strip():
            flush()
            continue
        para.append(line.replace("\x01", "@"))
    flush()
    if title and parts:
        pages.append((title, "".join(parts)))
    return pages


def dated(text):
    """"YYYY-MM-DD" when text is a plain date, else "" (for "published" fields read from data files)."""
    try:
        return datetime.date.fromisoformat((text or "")[:10]).isoformat()
    except ValueError:
        return ""


def address_host(url):
    """The host of an address ("www.example.org")."""
    return urllib.parse.urlsplit(url).hostname or ""


# ====================================================================== Word files (the owner prefers them)

W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def docx_html(data, levels=None):
    """The HTML of a Word (.docx) file's body: headings (the "Heading 1" to "Heading 6" and "Title" styles, and the
    file's own heading styles given in levels: {style id: level 1 to 5}, formats_kit.style_levels) as <h2>..<h6>,
    list paragraphs as list items, other paragraphs as <p>, tables as tables; the words unchanged. Pictures are left
    out (their descriptions, when the file has them, are kept as "Picture: ...")."""
    levels = levels or {}
    import xml.etree.ElementTree as ET
    import zipfile
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    body = root.find(f"{W_NS}body")
    out, in_list = [], False

    def words(el):
        parts = []
        for node in el.iter():
            if node.tag == f"{W_NS}t" and node.text:
                parts.append(node.text)
            elif node.tag in (f"{W_NS}tab",):
                parts.append(" ")
            elif node.tag in (f"{W_NS}br", f"{W_NS}cr"):
                parts.append(" ")
            elif node.tag.endswith("}docPr") and node.get("descr"):
                parts.append(f" (Picture: {node.get('descr')}) ")
        return " ".join("".join(parts).split())

    for el in list(body) if body is not None else []:
        if el.tag == f"{W_NS}tbl":
            if in_list:
                out.append("</ul>")
                in_list = False
            rows = []
            for tr in el.iter(f"{W_NS}tr"):
                cells = [html.escape(words(tc)) for tc in tr.iter(f"{W_NS}tc")]
                rows.append("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
            out.append("<table>" + "".join(rows) + "</table>")
            continue
        if el.tag != f"{W_NS}p":
            continue
        text = words(el)
        if not text:
            continue
        style = el.find(f"{W_NS}pPr/{W_NS}pStyle")
        style = (style.get(f"{W_NS}val") if style is not None else "") or ""
        listed = el.find(f"{W_NS}pPr/{W_NS}numPr") is not None or style.lower().startswith("list")
        m = re.match(r"(?i)^(?:heading|titre|überschrift)\s*(\d)$", style)
        level = int(m.group(1)) + 1 if m else (2 if style.lower() == "title" else levels.get(style, -1) + 1)
        if listed and not level:
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{html.escape(text)}</li>")
            continue
        if in_list:
            out.append("</ul>")
            in_list = False
        if level:
            level = min(6, level)
            out.append(f"<h{level}>{html.escape(text)}</h{level}>")
        else:
            out.append(f"<p>{html.escape(text)}</p>")
    if in_list:
        out.append("</ul>")
    return "".join(out)


def docx_maker(prefix, spec):
    """(make, sign) of one book made from a Word file (spec["docx"]), the owner's preferred format; the PDF and any
    other formats offered (spec["other_formats"]: [(address, kind)]) are listed after it in the book's originals.
    Its licence line is checked on spec["licence_page"] at every build; one page per first-level heading."""

    def make(name, work, cache=None, left_out=None, limit=None):
        import build_textbooks as B
        left_out = left_out if left_out is not None else []
        if not licence_still_stated(spec["licence_page"], spec["licence_text"], cache):
            left_out.append({"title": spec["title"], "reason": f"Its licence page ({spec['licence_page']}) no longer "
                             "states the licence that was checked."})
            return None
        if not K.readable(spec["docx"], cache):
            left_out.append({"title": spec["title"], "reason": "The site's robots.txt does not allow its Word file."})
            return None
        data = B.fetch(spec["docx"], cache, binary=True)
        book = K.new_book(f"{prefix}_{spec['name']}", spec["title"], spec["subject"], spec["group"],
                          spec["publisher"], spec["licence"], spec["licence_url"], spec.get("source") or spec["docx"],
                          spec["description"], spec["notice"], country=spec.get("country", "International"),
                          changes="its Word file made into web pages (pictures left out)")
        parts = re.split(r"(?=<h2>)", docx_html(data))
        for number, part in enumerate(p for p in parts if p.strip()):
            m = re.match(r"<h2>(.*?)</h2>", part)
            title = html.unescape(m.group(1)) if m else spec["title"]
            book.pages.append(B.Page(f"{number:02d}-{B.slug(title, 50)}", title, part, 0, ""))
        if limit:
            book.pages = book.pages[:limit]
        book.published = spec.get("published", "")
        book.originals = [{"url": spec["docx"], "kind": "docx", "size": len(data),
                           "sha256": hashlib.sha256(data).hexdigest()}] + \
            [{"url": u, "kind": k} for u, k in spec.get("other_formats", [])]
        return book

    def sign(name):
        return K.last_modified(spec["docx"]) or ""

    return make, sign
