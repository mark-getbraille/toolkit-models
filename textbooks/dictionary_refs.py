"""Dictionaries and thesauri from the research note of 2026-11-28 (group A: clearly free to redistribute, so they may
go into the toolkit, which is sold), in the existing group "Reference, dictionaries and thesauri" (with Open English
WordNet, wordnet_dict.py). Keys: lex:<name>. Request word: dictionary-refs (every book here, with the index; well under
256 jobs).

What this module builds, in plain words, each IN FULL, one entry per word, alphabetically, searchable:
  - GCIDE, the GNU Collaborative International Dictionary of English: Webster's Revised Unabridged Dictionary of
    1913, cleaned up and marked up, with newer words from WordNet; GPL 3 or later (its README, checked in the
    download at every build). Its special letters (marked like <eacute/>) are written as the letters themselves,
    from the table in its own webfont.txt.
  - Roget's Thesaurus of English Words and Phrases (1911 edition, Project Gutenberg eBook 10681), public domain
    (published before 1931): one page per heading (1 Existence ... 1000 Temple), in its classes and sections.
  - Moby Thesaurus II by Grady Ward (Project Gutenberg eBook 3202): about 30,000 words with their synonyms, placed in
    the public domain by its author.
  - Lewis and Short's A Latin Dictionary (1879), from the Perseus Digital Library's TEI files on GitHub (CC BY-SA;
    the Perseus site itself is never read: its robots.txt names AI readers).
  - lex:index, a guide to these dictionaries and to the others in the library (facts and links, CC0).
Project Gutenberg's own files are read from its official mirror gutenberg.pglaf.org (www.gutenberg.org did not answer
when checked); its header, footer and licence text are left out and the books are credited as Gutenberg's texts.

Not built (NOT_INCLUDED): Webster's 1913 as a separate book (GCIDE is the same dictionary, corrected), Strunk's
Elements of Style, Fowler's King's English, the Nuttall Encyclopaedia and Hobson-Jobson (all already in the Kiwix
library's Project Gutenberg), the Liddell-Scott-Jones Greek lexicon (its Greek is in Beta Code, Latin letters standing
for Greek ones, which a screen reader reads as nonsense), and the SCOWL word lists (a database for making spelling
checkers, not a book).

Run from the repository's folder:
  python3 textbooks/dictionary_refs.py lex:index --out build/textbooks
  python3 textbooks/dictionary_refs.py lex:moby_thesaurus --out build/textbooks --limit 3
  python3 textbooks/dictionary_refs.py --list dictionary-refs
"""

import html
import os
import re
import sys
import tarfile
import unicodedata
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import open_refs_kit as G  # noqa: E402
import practical_index as X  # noqa: E402
import refs_kit as K  # noqa: E402

PREFIX = "lex"
GROUP = "dictionaries"
GROUPS = {}                     # the group exists (wordnet_dict.py)
OLD = "Public domain (published before 1931)"
OLD_URL = "https://www.copyright.gov/help/faq/faq-duration.html"
DEDICATED = "Public domain (dedicated by its authors)"
PGLAF = "https://gutenberg.pglaf.org"


def dictionary_book(name, title, subject, publisher, licence, licence_url, source, description, notice, entries,
                    entry_html, limit=None, country="International"):
    """A Book of one entry per headword, planned in pages as Open English WordNet's are (wordnet_dict.plan_pages):
    entries is {headword: data}; entry_html(headword, data, where) gives each entry's HTML; every headword is also a
    search title (redirect) to its page."""
    import build_textbooks as B
    import wordnet_dict as W
    pages = W.plan_pages(entries)
    if limit:
        pages = pages[:limit]
    where = {w: (p, W.anchor(w)) for _u, p, words in pages for w in words}
    book = K.new_book(f"{PREFIX}_{name}", title, subject, GROUP, publisher, licence, licence_url, source, description,
                      notice, country=country, changes="written out as dictionary entries, alphabetically")
    for unit, path, words in pages:
        page_title = words[0] if len(words) == 1 else f"{words[0]} to {words[-1]}"
        book.pages.append(B.Page(path, page_title, "\n".join(entry_html(w, entries[w], where) for w in words), 0,
                                 unit))
        for w in words:
            book.redirects.append((f"word/{w}", w, path))
    return book


def gutenberg_text(url, cache=None):
    """A Project Gutenberg text without its header, footer and licence (between the START and END lines)."""
    import build_textbooks as B
    text = B.fetch(url, cache).replace("\r", "")
    m = re.search(r"\*\*\* ?START OF (THE|THIS) PROJECT GUTENBERG[^\n]*\n", text)
    text = text[m.end():] if m else text
    m = re.search(r"\*\*\* ?END OF (THE|THIS) PROJECT GUTENBERG", text)
    return text[:m.start()] if m else text


# ====================================================================== GCIDE

GCIDE_FOLDER = "https://ftp.gnu.org/gnu/gcide/"
GCIDE_TEXT = r"GCIDE is free software; you can redistribute it and/or modify it under the terms of the GNU General " \
             r"Public License as published by the Free Software Foundation; either version 3, or \(at your option\) " \
             r"any later version"
GCIDE_NOTICE = ("GNU Collaborative International Dictionary of English (GCIDE), based on Webster's Revised Unabridged "
                "Dictionary (1913) with additions from WordNet. Copyright (C) 1992-2012 Patrick J. Cassidy, (C) "
                "2012-2024 Sergey Poznyakoff and others. Free software: you can redistribute it and/or modify it "
                "under the terms of the GNU General Public License, version 3 or any later version "
                "(https://www.gnu.org/licenses/gpl-3.0.html); share-alike. Most entries are from 1913: some words, "
                "views and facts are old.")
# Letters the GCIDE marks with endings: <Xmac/ (macron), <Xacute/ and so on; the table in webfont.txt is read first.
MARKS = {"mac": "̄", "acute": "́", "grave": "̀", "cir": "̂", "um": "̈", "til": "̃",
         "dot": "̇", "breve": "̆", "ring": "̊", "cced": "̧", "ced": "̧", "sdot": "̣",
         "hook": "̉", "cr": "̆"}


def gcide_newest(cache=None):
    """The address of the newest gcide-<version>.tar.xz on ftp.gnu.org ("" when none)."""
    import build_textbooks as B
    if not K.readable(GCIDE_FOLDER, cache):
        return ""
    versions = sorted(set(re.findall(r"gcide-(\d+\.\d+)\.tar\.xz\"", B.fetch(GCIDE_FOLDER, cache))),
                      key=lambda v: [int(x) for x in v.split(".")])
    return f"{GCIDE_FOLDER}gcide-{versions[-1]}.tar.xz" if versions else ""


def gcide_entities(webfont):
    """{entity name: letters} from GCIDE's webfont.txt table (a row: octal, decimal, hex, <name/, ..., the Unicode
    letter, ...)."""
    table = {}
    for line in webfont.splitlines():
        m = re.match(r"^\d{3}\s+\d{3}\s+[0-9a-f]{2}\s+<([^/\s]+)/\s+(.*)$", line)
        if not m:
            continue
        cells = [c for c in re.split(r"\s{2,}", m.group(2).strip()) if c]
        letter = next((c for c in cells if len(c) == 1 and ord(c) > 127), "")
        if letter:
            table[m.group(1)] = letter
    return table


def gcide_letter(name, table):
    """The letters of one GCIDE entity: from its table, else a base letter with its mark ("omac" -> o with a macron),
    else the name in brackets."""
    if name in table:
        return table[name]
    fixed = {"ae": "æ", "AE": "Æ", "oe": "œ", "OE": "Œ", "hand": "☞", "ldquo": "“", "rdquo": "”", "lsquo": "‘",
             "rsquo": "’", "frac12": "½", "frac14": "¼", "frac34": "¾", "frac13": "⅓", "frac23": "⅔", "deg": "°",
             "prime": "′", "bprime": "″", "sec": "″", "minus": "−", "sect": "§", "pound": "£", "th": "th",
             "lt": "<", "gt": ">", "ndash": "–", "mdash": "—", "cflex": "^", "?": "(?)", "middot": "·"}
    if name in fixed:
        return fixed[name]
    m = re.match(r"^([A-Za-z]+?)(mac|acute|grave|cir|um|til|dot|breve|ring|cced|ced|sdot|hook|cr)$", name)
    if m and len(m.group(1)) <= 2:
        return m.group(1) + MARKS[m.group(2)] * len(m.group(1))
    m = re.match(r"^([A-Za-z]{1,2})(sl|it)$", name)          # a slashed or italic letter of the pronunciations
    if m:
        return m.group(1)
    if len(name) > 3:                                         # a usage label such as <Archaic/
        return f"({name})"
    return f"[{name}]"


def gcide_text(markup, table):
    """Plain words of a piece of GCIDE markup: entities as letters, tags left out, spaces tidied."""
    markup = re.sub(r"\[<source>.*?</source>\]", "", markup, flags=re.S)
    markup = re.sub(r"<br/?", " ", markup)
    markup = re.sub(r"<([A-Za-z0-9?]+)/", lambda m: "\x00" + gcide_letter(m.group(1), table) + "\x01", markup)
    markup = re.sub(r"<[^>]*>", "", markup).replace("\x00", "").replace("\x01", "")
    return unicodedata.normalize("NFC", " ".join(html.unescape(markup).split()))    # "o" + macron -> "ō"


def gcide_entries(files, table, limit=None):
    """{headword: [paragraph texts]} of the CIDE.* files (a list of their texts): each <p> starting with <ent>
    begins a headword; the paragraphs after it (notes, quotations, more senses) belong to it."""
    entries, current = {}, None
    for text in files:
        for para in re.findall(r"<p>(.*?)</p>", text, flags=re.S):
            heads = re.findall(r"<ent>(.*?)</ent>", para)
            if heads:
                current = [gcide_text(h, table) for h in heads if gcide_text(h, table)]
                para = re.sub(r"<ent>.*?</ent>(<br/?\s*)?", "", para)
            if not current:
                continue
            words = gcide_text(para, table)
            if words:
                for head in current:
                    entries.setdefault(head, []).append(words)
            if limit and len(entries) >= limit:
                return entries
    return entries


def gcide_entry_html(word, paras, where):
    """One headword's entry: its paragraphs in order."""
    import wordnet_dict as W
    return f'<h2 id="{W.anchor(word)}">{html.escape(word)}</h2>' + "".join(f"<p>{html.escape(p)}</p>"
                                                                           for p in paras)


def gcide_book(name, work, cache=None, left_out=None, limit=None):
    """lex:gcide: the newest GCIDE release, its licence checked in its own README."""
    left_out = left_out if left_out is not None else []
    url = gcide_newest(cache)
    if not url:
        left_out.append({"title": "GCIDE", "reason": "ftp.gnu.org lists no GCIDE release now."})
        return None
    version = re.search(r"gcide-([\d.]+)\.tar", url).group(1)
    path = K.download_file(url, cache, f"gcide-{version}.tar.xz")
    files, readme, webfont = [], "", ""
    with tarfile.open(path, "r:xz") as tar:
        for m in tar.getmembers():
            base = os.path.basename(m.name)
            if not m.isfile():
                continue
            if re.match(r"^CIDE\.[A-Z]$", base):
                files.append((base, tar.extractfile(m).read().decode("latin-1")))
            elif base == "README":
                readme = tar.extractfile(m).read().decode("utf-8", "replace")
            elif base == "webfont.txt":
                webfont = tar.extractfile(m).read().decode("utf-8", "replace")
    if not re.search(GCIDE_TEXT, " ".join(readme.split())):
        left_out.append({"title": "GCIDE", "reason": "Its README no longer states the GPL version 3 or later."})
        return None
    entries = gcide_entries([t for _n, t in sorted(files)], gcide_entities(webfont), limit * 40 if limit else None)
    book = dictionary_book("gcide", f"GNU Collaborative International Dictionary of English (GCIDE {version})",
                           "English dictionary", "GNU Project (Patrick J. Cassidy, Sergey Poznyakoff and "
                           "contributors), from Webster's 1913 and WordNet", "GPL-3.0-or-later", G.GPL_3,
                           "https://www.gnu.org/software/gcide/",
                           f"The GNU Collaborative International Dictionary of English, version {version}, in full: "
                           f"{len(entries):,} headwords from Webster's Revised Unabridged Dictionary of 1913, "
                           "corrected and with newer words added, each with its pronunciation, part of speech, word "
                           "history, senses, notes and quotations.", GCIDE_NOTICE, entries, gcide_entry_html, limit)
    book.published = version
    book.version = f"GCIDE {version}"
    book.originals = [{"url": url, "kind": "zip"}]
    return book


def gcide_sign(name):
    """The weekly sign: the newest release's address."""
    return gcide_newest()


# ====================================================================== Roget's Thesaurus (1911)

ROGET_URL = f"{PGLAF}/1/0/6/8/10681/10681-0.txt"
ROGET_NOTICE = ("Roget's Thesaurus of English Words and Phrases (1911 edition), from Project Gutenberg's eBook 10681. "
                "Public domain in the United States (published before 1931). An old book: some words and views are "
                "of its time. \"&c\" means \"and so on\", and a number after a word points to another heading.")
POS = r"(N|V|Adj|Adv|Int|Phr|Prep|Conj|Pron)\."


def roget_headings(text):
    """[(class, section, number, name, [paragraphs])] of Roget's text: a heading starts with "<number>. <Name> — ";
    the paragraphs begin at each part of speech ("N.", "V.", "Adj." ...) and at each indented line."""
    out, klass, section, current = [], "", "", None
    lines = text.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        if re.match(r"^CLASS [IVX]+\s*$", line):
            klass = f"{line.strip().title()}: {lines[i + 1].strip().capitalize()}" if i + 1 < len(lines) else line
            i += 2
            continue
        if re.match(r"^SECTION [IVX]+\.?\s*$", line):
            section = f"{line.strip().rstrip('.').title()}: {lines[i + 1].strip().capitalize()}" \
                if i + 1 < len(lines) else line
            i += 2
            continue
        m = re.match(r"^(\d+[a-z]?)\. (.+?) — (.*)$", line)
        if m:
            current = (klass, section, m.group(1), m.group(2).strip(), [m.group(3).strip()])
            out.append(current)
        elif current is not None and line.strip():
            paras = current[4]
            if re.match(rf"^{POS}\s", line) or line.startswith("     "):
                paras.append(line.strip())
            else:
                paras[-1] += " " + line.strip()
        i += 1
    return out


def roget_book(name, work, cache=None, left_out=None, limit=None):
    """lex:roget_thesaurus_1911: one page per heading, in its classes."""
    import build_textbooks as B
    left_out = left_out if left_out is not None else []
    if not K.readable(ROGET_URL, cache):
        left_out.append({"title": "Roget's Thesaurus", "reason": "The mirror's robots.txt does not allow it."})
        return None
    text = gutenberg_text(ROGET_URL, cache)
    if not re.search(r"ROGET'S THESAURUS", text[:3000]):
        left_out.append({"title": "Roget's Thesaurus", "reason": "The file is not the thesaurus that was checked."})
        return None
    heads = roget_headings(text)
    if limit:
        heads = heads[:limit]
    book = K.new_book(f"{PREFIX}_roget_thesaurus_1911", "Roget's Thesaurus of English Words and Phrases (1911)",
                      "English thesaurus", GROUP, "Peter Mark Roget (1911 edition; Project Gutenberg eBook 10681)",
                      OLD, OLD_URL, "https://www.gutenberg.org/ebooks/10681",
                      "Roget's Thesaurus in full: about 1,000 headings of ideas, from Existence to Temple, each with "
                      "its words and phrases by part of speech (nouns, verbs, adjectives, adverbs, phrases) and its "
                      "pointers to related headings. Search for a word to find the headings it is in.",
                      ROGET_NOTICE, country="United Kingdom", changes="the text made into one page per heading")
    for klass, section, number, head, paras in heads:
        body = f"<p>{html.escape(section)}</p>" + "".join(f"<p>{html.escape(p)}</p>" for p in paras)
        book.pages.append(B.Page(f"heading-{number}", f"{number}. {head}", body, 0, klass))
    book.published = "1911"
    book.version = "Project Gutenberg eBook 10681"
    book.originals = [{"url": ROGET_URL, "kind": "txt"}]
    return book


def roget_sign(name):
    """The weekly sign: the file's date on the mirror."""
    return K.last_modified(ROGET_URL) or ""


# ====================================================================== Moby Thesaurus II

MOBY_URL = f"{PGLAF}/3/2/0/3202/files/mthesaur.txt"
MOBY_ABOUT = f"{PGLAF}/3/2/0/3202/3202-0.txt"
MOBY_NOTICE = ("Moby Thesaurus II by Grady Ward (Project Gutenberg eBook 3202), placed in the public domain by its "
               "author. A list of related words, not definitions: check a word's meaning in a dictionary.")


def moby_entries(text, limit=None):
    """{root word: [related words]} of mthesaur.txt (one line per root: the root, then its words, by commas)."""
    out = {}
    for line in text.splitlines():
        words = [w.strip() for w in line.split(",") if w.strip()]
        if len(words) > 1:
            out.setdefault(words[0], []).extend(words[1:])
        if limit and len(out) >= limit:
            break
    return out


def moby_entry_html(word, related, where):
    """One root word with its related words (each a link when it is a root word too)."""
    import wordnet_dict as W

    def link(w):
        target = where.get(w)
        return f'<a href="{target[0]}#{target[1]}">{html.escape(w)}</a>' if target else html.escape(w)
    return f'<h2 id="{W.anchor(word)}">{html.escape(word)}</h2><p>{len(related)} related words: ' + \
        ", ".join(link(w) for w in related) + "</p>"


def moby_book(name, work, cache=None, left_out=None, limit=None):
    """lex:moby_thesaurus: every root word with its related words."""
    left_out = left_out if left_out is not None else []
    if not G.licence_still_stated(MOBY_ABOUT, r"(?i)public domain", cache):
        left_out.append({"title": "Moby Thesaurus", "reason": "Its Gutenberg page no longer says public domain."})
        return None
    path = K.download_file(MOBY_URL, cache, "mthesaur.txt")
    with open(path, encoding="latin-1") as f:
        entries = moby_entries(f.read(), limit * 40 if limit else None)
    book = dictionary_book("moby_thesaurus", "Moby Thesaurus II (Grady Ward)", "English thesaurus",
                           "Grady Ward (Project Gutenberg eBook 3202)", DEDICATED,
                           "https://www.gutenberg.org/ebooks/3202", "https://www.gutenberg.org/ebooks/3202",
                           f"The Moby Thesaurus in full: {len(entries):,} words, each with every related word it "
                           "lists (2.5 million in all), the largest free English thesaurus.", MOBY_NOTICE, entries,
                           moby_entry_html, limit, country="United States")
    book.published = "2002"
    book.version = "Moby Thesaurus II (Project Gutenberg eBook 3202)"
    book.originals = [{"url": MOBY_URL, "kind": "txt"}, {"url": MOBY_ABOUT, "kind": "txt"}]
    return book


def moby_sign(name):
    """The weekly sign: the file's date on the mirror."""
    return K.last_modified(MOBY_URL) or ""


# ====================================================================== Lewis and Short (Perseus, on GitHub)

PERSEUS_RAW = "https://raw.githubusercontent.com/PerseusDL/lexica/master"
LS_FILES = [f"{PERSEUS_RAW}/CTS_XML_TEI/perseus/pdllex/lat/ls/lat.ls.perseus-eng{n}.xml" for n in (1, 2)]
PERSEUS_LICENCE = f"{PERSEUS_RAW}/README.md"
PERSEUS_TEXT = r"Available under a Creative Commons Attribution-ShareAlike \(CC BY-SA\) license"
PERSEUS_NOTICE = ("Lewis, Charlton T. and Short, Charles. A Latin Dictionary. Oxford: Clarendon Press, 1879. From the "
                  "Perseus Digital Library (http://www.perseus.tufts.edu/), TEI files at "
                  "https://github.com/PerseusDL/lexica, licensed under Creative Commons Attribution-ShareAlike "
                  "(share-alike). Corrections should be offered to the Perseus Digital Library.")


def ls_entries(paths, limit=None):
    """{headword: [entry texts]} of the Lewis and Short TEI files: each <entryFree>'s key (its number ending left
    out) and its words."""
    out = {}
    for path in paths:
        for _event, el in ET.iterparse(path):
            if el.tag != "entryFree":
                continue
            head = re.sub(r"\d+$", "", el.get("key") or "").strip()
            words = " ".join("".join(el.itertext()).split())
            if head and words:
                out.setdefault(head, []).append(words)
            el.clear()
            if limit and len(out) >= limit:
                return out
    return out


def ls_book(name, work, cache=None, left_out=None, limit=None):
    """lex:lewis_short_latin: every entry of the dictionary."""
    left_out = left_out if left_out is not None else []
    if not G.licence_still_stated(PERSEUS_LICENCE, PERSEUS_TEXT, cache):
        left_out.append({"title": "Lewis and Short", "reason": "The repository no longer states CC BY-SA."})
        return None
    paths = [K.download_file(u, cache, f"perseus_{u.rsplit('/', 1)[-1]}") for u in LS_FILES]
    entries = ls_entries(paths, limit * 40 if limit else None)
    book = dictionary_book("lewis_short_latin", "A Latin Dictionary (Lewis and Short, 1879)", "Latin dictionary",
                           "Charlton T. Lewis and Charles Short (Clarendon Press, 1879); Perseus Digital Library",
                           "CC BY-SA", G.CC_BY_SA_4, "https://github.com/PerseusDL/lexica",
                           f"Lewis and Short's Latin-English dictionary in full: {len(entries):,} Latin words with "
                           "their meanings, grammar, word history and quotations from Latin authors (with the "
                           "author and passage).", PERSEUS_NOTICE, entries, gcide_entry_html, limit)
    book.published = "1879"
    book.version = "PerseusDL/lexica, master"
    book.originals = [{"url": u, "kind": "xml"} for u in LS_FILES] + [{"url": PERSEUS_LICENCE, "kind": "txt"}]
    return book


def ls_sign(name):
    """The weekly sign: the repository's newest commit."""
    import updates
    return updates.git_head("https://github.com/PerseusDL/lexica") or ""


# ====================================================================== keys and the index

KEYS = [f"{PREFIX}:gcide", f"{PREFIX}:roget_thesaurus_1911", f"{PREFIX}:moby_thesaurus", f"{PREFIX}:lewis_short_latin"]
INDEX_SECTIONS = [
    ("English dictionaries and thesauri", "Definitions, word histories and words of like meaning.",
     [("key", f"{PREFIX}:gcide", "GCIDE: Webster's 1913, corrected and extended (GPL)"),
      ("key", f"{PREFIX}:roget_thesaurus_1911", "Roget's Thesaurus (1911)"),
      ("key", f"{PREFIX}:moby_thesaurus", "Moby Thesaurus II"),
      ("word", "wordnet", "Open English WordNet: dictionary and thesaurus"),
      ("link", "Strunk, The Elements of Style; Fowler, The King's English; the Nuttall Encyclopaedia; Hobson-Jobson",
       "https://www.gutenberg.org/", "Public domain and already in the Kiwix library's Project Gutenberg.")]),
    ("Latin and Greek", "Dictionaries of the classical languages.",
     [("key", f"{PREFIX}:lewis_short_latin", "Lewis and Short, A Latin Dictionary (1879)"),
      ("link", "Liddell-Scott-Jones Greek-English Lexicon (Perseus)", "https://github.com/PerseusDL/lexica",
       "CC BY-SA, but its Greek is in Beta Code (Latin letters for Greek ones), which a screen reader cannot read "
       "as Greek.")]),
]
INDEX_BOOK, INDEX_SIGN = X.index_maker(
    PREFIX, GROUP, "Dictionaries and thesauri: a guide", "Dictionaries and thesauri",
    "A guide to the dictionaries and thesauri added from the research of November 2026 and to the others in the "
    "library, with the key of each book.", INDEX_SECTIONS, country="International")

MAKERS = {"index": (INDEX_BOOK, INDEX_SIGN), "gcide": (gcide_book, gcide_sign),
          "roget_thesaurus_1911": (roget_book, roget_sign), "moby_thesaurus": (moby_book, moby_sign),
          "lewis_short_latin": (ls_book, ls_sign)}
WORDS = {"dictionary-refs": lambda: [f"{PREFIX}:index"] + KEYS}
COLLECTION = K.Collection(PREFIX, GROUP, makers=MAKERS, words=WORDS)

LICENCE_LINES = {
    "lex_gcide": "GCIDE's README (in every release, checked at every build): \"GCIDE is free software; you can "
                 "redistribute it and/or modify it under the terms of the GNU General Public License as published by "
                 "the Free Software Foundation; either version 3, or (at your option) any later version.\"",
    "lex_gutenberg": "Roget's Thesaurus (1911, eBook 10681): published before 1931, public domain in the US. Moby "
                     "Thesaurus II (eBook 3202): placed in the public domain by Grady Ward. Read from Project "
                     "Gutenberg's official mirror gutenberg.pglaf.org (no robots.txt rules); Gutenberg's header, "
                     "footer and licence text are left out.",
    "lex_perseus": "github.com/PerseusDL/lexica README: \"Available under a Creative Commons Attribution-ShareAlike "
                   "(CC BY-SA) license. Reuse must credit the Perseus Digital Library\" (checked at every build); "
                   "www.perseus.tufts.edu is not read (its robots.txt names AI readers).",
    "lex_index": "The index (lex:index) is the toolkit's own facts and links, CC0.",
}

NOT_INCLUDED = [
    ("Webster's Revised Unabridged Dictionary (1913, Project Gutenberg eBook 29765)", "The same dictionary as GCIDE, "
     "which is built from it with its errors corrected (lex:gcide). Index: https://www.gutenberg.org/ebooks/29765"),
    ("Strunk, The Elements of Style (1918); Fowler, The King's English (1924); The Nuttall Encyclopaedia (1907); "
     "Hobson-Jobson (1903)", "Public domain and already in the Kiwix library's Project Gutenberg, so not built again. "
     "Index: https://www.gutenberg.org/ebooks/37134"),
    ("Liddell-Scott-Jones Greek-English Lexicon (Perseus, CC BY-SA)", "Its Greek is written in Beta Code (Latin "
     "letters standing for Greek ones), which a screen reader reads as nonsense; it needs converting to Greek "
     "letters first. Index: https://github.com/PerseusDL/lexica"),
    ("SCOWL / English Speller Database word lists (Kevin Atkinson)", "Permissive, but it is a database for making "
     "spelling checkers (its lists are generated by its own tools), not a book to read; GCIDE and WordNet cover "
     "spelling look-ups. Index: https://github.com/en-wl/wordlist"),
]


def main(argv=None):
    """The command line (see the module docstring)."""
    return K.main_for(COLLECTION, __doc__, argv)


if __name__ == "__main__":
    sys.exit(main())
