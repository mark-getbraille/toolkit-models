"""Practical skills, computers, electronics, radio and hobbies from the research note of 2026-11-28 (group A: clearly
free to redistribute, so they may go into the toolkit, which is sold), in the existing groups "Reference,
governments", "Reference, computer help and technology", "Reference, electronics repair and assistive technology",
"Reference, radio communications", "Reference, games and hobbies", "Reference, arts and crafts" and "Reference,
privacy, security and digital safety". Keys: skref:<name>. Request words (each at most 256 jobs):
  skref-govuk        GOV.UK's guides and answers from its Content API (five books)
  skref-computers    Calibre, Pandoc, VLC, Tails, the KDE UserBase wiki and KDE application handbooks, System76's
                     Linux articles, The Art of Command Line, Dive Into Python 3, How to Think Like a Computer
                     Scientist (Python 3), the Programming Historian
  skref-electronics  Arduino's documentation, SparkFun's tutorials, MicroPython, CircuitPython, KiCad and Dire Wolf
  skref-hobbies      Lichess puzzles (by theme) and chess openings, the IF Archive's game catalogues (not the games),
                     Simon Tatham's puzzle rules and FreeSewing's documentation
  skills-refs        every book of this module, with the index
The skills-related Stack Exchange sites, Wikiversity and Appropedia are Kiwix libraries: the library does not rebuild
them; the Stack Exchange ones are listed (reference only) in stack_exchange.py, Wikiversity gets a label here
(KIWIX_LABELS) for the toolkit's Kiwix library, and Appropedia already has survival.py's.

What this module builds, in plain words, each IN FULL (licence checked at every build):
  - GOV.UK (UK government): every "guide" and "answer" page, from the Content API (www.gov.uk/api; GOV.UK allows
    scraping that respects its robots.txt), Open Government Licence v3.0, UK rules only.
  - Calibre User Manual (GPL 3), Pandoc User's Guide (GPL 2 or later), VLC user documentation (CC BY-SA 4.0), Tails
    documentation (GPL 3 or later), KDE UserBase (CC BY-SA 4.0) and the handbooks of the main KDE programs (GNU FDL),
    System76's support articles (CC BY-SA 4.0, from their repository), The Art of Command Line (CC BY-SA 4.0), Dive
    Into Python 3 (CC BY-SA 3.0; old, Python 3.1 era), How to Think Like a Computer Scientist: Learning with Python 3
    (GNU FDL), the Programming Historian's English lessons (CC BY).
  - Arduino's documentation (its LICENSE says CC BY 4.0 but links and quotes CC BY-SA 4.0, so it is treated as CC
    BY-SA 4.0; its product datasheets are left out), SparkFun's tutorials (CC BY-SA 4.0, each read whole from its
    single-page view), MicroPython (MIT), CircuitPython (MIT), the KiCad manuals (CC BY 3.0 or GPL 3, as each manual
    says) and Dire Wolf's guides (GPL 2, the PDFs of its repository).
  - Lichess puzzles (CC0): puzzles in plain chess notation (the position as FEN and the moves), by theme, the most
    played first; the chess opening names (CC0); the IF Archive's indexes of games (CC BY 4.0: their descriptions,
    never the games); Simon Tatham's Portable Puzzle Collection manual (MIT); FreeSewing's documentation (MIT).
  - skref:index, the guide to these books (facts and links, CC0).

Not built (NOT_INCLUDED): the DAISY Pipeline guide (licence not confirmed), openSUSE's documentation (answers
programs 403), the Nextcloud user manual (its robots.txt keeps programs out of /server/), the IFDB database dump (a
MySQL dump; the IF Archive's own indexes are built instead) and the free-programming-books list (built in
open_textbooks.py).

Run from the repository's folder:
  python3 textbooks/skills_refs.py skref:index --out build/textbooks
  python3 textbooks/skills_refs.py skref:govuk:answers-a-l --out build/textbooks --limit 3
  python3 textbooks/skills_refs.py --list skills-refs
"""

import csv
import html
import io
import json
import os
import re
import sys
import urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import open_refs_kit as G  # noqa: E402
import practical_index as X  # noqa: E402
import refs_kit as K  # noqa: E402

PREFIX = "skref"
GROUP = "techdocs"
GROUPS = {}                     # every group used here already exists

# Kiwix libraries the toolkit lists from the Kiwix catalogue (not rebuilt here): their label in the toolkit.
KIWIX_LABELS = {
    "wikiversity_en_all": "CC BY-SA 4.0 (Wikiversity contributors); learning resources and courses",
}                               # (Appropedia's label is survival.py's)

# ====================================================================== GOV.UK (Content API)

GOVUK = "https://www.gov.uk"
GOVUK_TEXT = r"All content is available under the Open Government Licence v3\.0"
GOVUK_NOTICE = ("Contains public sector information licensed under the Open Government Licence v3.0 (GOV.UK). UK "
                "rules and services only: in the US and elsewhere, the law and the services differ.")
# Five books: the guides and the answers, each by the first letter of their address.
GOVUK_PIECES = {"guides-a-f": ("guide", r"^/[0-9a-f]"), "guides-g-o": ("guide", r"^/[g-o]"),
                "guides-p-z": ("guide", r"^/[p-z]"), "answers-a-l": ("answer", r"^/[0-9a-l]"),
                "answers-m-z": ("answer", r"^/[m-z]")}


def govuk_list(kind, cache=None):
    """[(path, title)] of every GOV.UK page of one format ("guide" or "answer"), from the search API."""
    import build_textbooks as B
    out, start = [], 0
    while True:
        url = f"{GOVUK}/api/search.json?filter_format={kind}&count=500&start={start}&fields=link,title"
        data = json.loads(B.fetch(url, cache))
        out += [(r["link"], r.get("title", r["link"])) for r in data.get("results", []) if r.get("link")]
        start += 500
        if start >= data.get("total", 0) or not data.get("results"):
            return sorted(dict.fromkeys(out))


def govuk_page_html(content):
    """The HTML of one Content API item: a guide's parts (each with its heading) or an answer's body."""
    details = content.get("details") or {}
    parts = details.get("parts") or []
    if parts:
        return "".join(f"<h2>{html.escape(p.get('title', ''))}</h2>{p.get('body', '')}" for p in parts)
    return details.get("body", "") or details.get("introductory_paragraph", "") or ""


def govuk_book(name, work, cache=None, left_out=None, limit=None):
    """skref:govuk:<piece>: the guides or answers of one piece, each a page."""
    import build_textbooks as B
    left_out = left_out if left_out is not None else []
    piece = name.split(":", 1)[1] if ":" in name else ""
    if piece not in GOVUK_PIECES:
        left_out.append({"title": name, "reason": "Unknown piece."})
        return None
    kind, rule = GOVUK_PIECES[piece]
    if not G.licence_still_stated(f"{GOVUK}/help/reuse-govuk-content", GOVUK_TEXT, cache) and \
            not G.licence_still_stated(f"{GOVUK}/", GOVUK_TEXT, cache):
        left_out.append({"title": "GOV.UK", "reason": "GOV.UK no longer states the Open Government Licence."})
        return None
    items = [(p, t) for p, t in govuk_list(kind, cache) if re.search(rule, p)]
    if limit:
        items = items[:limit]
    words = "guides" if kind == "guide" else "quick answers"
    book = K.new_book(f"{PREFIX}_govuk_{piece.replace('-', '_')}", f"GOV.UK {words}: {piece.split('-', 1)[1].upper()}",
                      "UK government services and rules", "government", "Government Digital Service (GOV.UK)",
                      "OGL-UK-3.0", G.OGL_UK, f"{GOVUK}/",
                      f"GOV.UK's plain-language {words} for life in the UK whose addresses start with "
                      f"{piece.split('-', 1)[1].upper()}: benefits, driving, money and tax, housing, work, disability, "
                      "consumer rights, travel and more, each page whole.", GOVUK_NOTICE, country="United Kingdom",
                      changes="the Content API's pages made into web pages")
    for path, title in items:
        url = f"{GOVUK}/api/content{path}"
        if not K.readable(url, cache):
            continue
        try:
            content = json.loads(B.fetch(url, cache))
        except (urllib.error.URLError, OSError, ValueError):
            left_out.append({"title": title, "reason": "The Content API did not give this page."})
            continue
        body = B._Cleaner({}, GOVUK + path).clean(govuk_page_html(content))
        if not body.strip():
            continue
        body += f'<p>Original: <a href="{GOVUK}{html.escape(path)}">{GOVUK}{html.escape(path)}</a></p>'
        book.pages.append(B.Page(B.slug(path.strip("/"), 60), content.get("title") or title, body, 0, ""))
        book.originals.append({"url": GOVUK + path, "kind": "html"})
    return book


def govuk_sign(name):
    """The weekly sign: the list of pages of the piece, and the month."""
    import directory_sources as D
    kind, rule = GOVUK_PIECES.get(name.split(":", 1)[-1], ("guide", "$^"))
    return K.sha([p for p, _t in govuk_list(kind) if re.search(rule, p)], D.month_token())


# ====================================================================== computers

def gh_raw(repo, path):
    """The raw.githubusercontent.com address of a file of a GitHub repository (branch in repo: "owner/name/branch")."""
    return f"https://raw.githubusercontent.com/{repo}/{path}"


SPHINX = (r'role="main"[^>]*>', r'<footer|<div class="sphinxsidebar|<div class="rst-footer')
COMPUTER_GUIDES = [
    G.web(GROUP, "calibre_user_manual", "calibre User Manual", "E-books (calibre)", "Kovid Goyal (calibre)",
          "International", "GPL-3.0", G.GPL_3, gh_raw("kovidgoyal/calibre/master", "COPYRIGHT"), r"License: GPL-3",
          "https://manual.calibre-ebook.com/", r"^https://manual\.calibre-ebook\.com/(?!_)[a-z0-9_/-]+\.html$",
          "The manual of calibre, the free e-book manager many blind readers use: the main window, adding and "
          "converting books, the e-book viewer and editor, the content server, news downloads, the command line "
          "and frequently asked questions.", "Copyright Kovid Goyal; calibre and its manual are free software under "
          "the GNU General Public License version 3 (share-alike).", depth=2, limit=500, content=SPHINX),
    G.web(GROUP, "pandoc_users_guide", "Pandoc User's Guide", "Document conversion (Pandoc)", "John MacFarlane "
          "(Pandoc)", "International", "GPL-2.0-or-later", G.GPL_2, gh_raw("jgm/pandoc/main", "COPYRIGHT"),
          r"released under the \[?GPL\]?,\s+version 2 or later", "https://pandoc.org/MANUAL.html",
          r"^https://pandoc\.org/MANUAL\.html$", "The complete guide to Pandoc, the program that converts between "
          "Word, Markdown, HTML, EPUB, LaTeX and dozens of other formats from the command line: options, templates, "
          "Markdown extensions, citations, filters and every output format.", "Copyright John MacFarlane; Pandoc "
          "and its manual are released under the GNU General Public License, version 2 or later (share-alike).",
          depth=1, limit=3, content=G.BODY),
    G.web(GROUP, "vlc_user_documentation", "VLC user documentation", "Media player (VLC)", "VideoLAN",
          "International", "CC BY-SA 4.0", G.CC_BY_SA_4, "https://docs.videolan.me/vlc-user/en/",
          r"(?i)licensed under a\s*CC-BY-SA 4\.0", "https://docs.videolan.me/vlc-user/en/",
          r"^https://docs\.videolan\.me/vlc-user/en/(?!_|genindex|search)[a-z0-9_/.-]+\.html$",
          "VideoLAN's guide to VLC: installing it, playing files, discs and streams, subtitles, converting media, "
          "its settings and its keyboard shortcuts.", "VideoLAN documentation, licensed under the Creative Commons "
          "Attribution-ShareAlike 4.0 International licence (share-alike).", depth=3, limit=400, content=SPHINX),
    G.web("privacy", "tails_documentation", "Tails documentation", "Safe computing (Tails)", "Tails developers",
          "International", "GPL-3.0-or-later", G.GPL_3, "https://tails.net/doc/about/license/",
          r"released under the GNU/GPL \(version 3 or above\)", "https://tails.net/doc/",
          r"^https://tails\.net/doc/([a-z0-9_-]+/)+(index\.en\.html)?$",
          "The documentation of Tails, the portable operating system that protects privacy and comes with the Orca "
          "screen reader: installing it, starting it, connecting to Tor, the persistent storage, encryption and "
          "keeping safe.", "Tails documentation, copyright the Tails developers, released under the GNU General "
          "Public License version 3 or later (share-alike).", depth=2, limit=500),
    G.web(GROUP, "kde_userbase", "KDE UserBase wiki", "Linux desktop (KDE Plasma)", "KDE community",
          "International", "CC BY-SA 4.0", G.CC_BY_SA_4, "https://userbase.kde.org/Welcome_to_KDE_UserBase",
          r"Content is available under Creative Commons License SA 4\.0",
          "https://userbase.kde.org/Welcome_to_KDE_UserBase",
          r"^https://userbase\.kde\.org/(?!Special:|Talk:|User:|File:|Category:|Template:|index\.php|.*/[a-z]{2}"
          r"(-[a-z]+)?$)[A-Za-z0-9_%()'.,-]+(/[A-Za-z0-9_%()'.,-]+)?$",
          "KDE's user wiki in English: using the Plasma desktop and every KDE program, with tips and tutorials "
          "(the accessibility pages are also in a11y_community.py).", "KDE UserBase, content available under "
          "Creative Commons License SA 4.0 (share-alike) unless otherwise noted.", depth=2, limit=2500,
          content=(r'<div id="mw-content-text"[^>]*>', r'<div class="printfooter"|<div id="catlinks"'),
          page_mark=r"Creative Commons License SA 4\.0"),
    G.web(GROUP, "dive_into_python_3", "Dive Into Python 3 (Mark Pilgrim)", "Programming (Python)", "Mark Pilgrim",
          "United States", "CC BY-SA 3.0", G.CC_BY_SA_3, "https://diveintopython3.net/about.html",
          r"licensed under the CC-BY-SA-3\.0 license", "https://diveintopython3.net/table-of-contents.html",
          r"^https://diveintopython3\.net/(?!index|table-of-contents|about)[a-z0-9-]+\.html$",
          "A Python 3 book for experienced programmers: native data types, strings, regular expressions, closures, "
          "classes and iterators, files, XML, serialising, web services and porting. Written for Python 3.1, so "
          "some details are out of date.", "Dive Into Python 3 by Mark Pilgrim, licensed under the Creative Commons "
          "Attribution-ShareAlike 3.0 licence (share-alike). An older book (2009).", depth=1, limit=60,
          content=G.BODY),
    G.web(GROUP, "think_like_computer_scientist_python3", "How to Think Like a Computer Scientist: Learning with "
          "Python 3 (Rhodes Local Edition)", "Programming (Python)", "Peter Wentworth, Jeffrey Elkner, Allen B. "
          "Downey and Chris Meyers", "International", "GFDL", G.GFDL,
          "https://openbookproject.net/thinkcs/python/english3e/copyright.html", r"GNU Free Documentation License",
          "https://openbookproject.net/thinkcs/python/english3e/",
          r"^https://openbookproject\.net/thinkcs/python/english3e/(?!genindex|search|copyright)[a-z0-9_]+\.html$",
          "A first programming course in Python 3: variables, functions, turtle graphics, conditionals, loops, "
          "strings, lists, files, modules, recursion, classes and objects, with exercises.",
          "Copyright Peter Wentworth, Jeffrey Elkner, Allen B. Downey and Chris Meyers; permission is granted to "
          "copy, distribute and/or modify it under the GNU Free Documentation License (share-alike).", depth=1,
          limit=60, content=SPHINX),
    G.web(GROUP, "programming_historian", "The Programming Historian (English lessons)", "Computing for research "
          "(beginners)", "ProgHist Ltd and the lessons' authors", "International", "CC BY 4.0", G.CC_BY_4,
          "https://programminghistorian.org/en/about", r"published under a Creative Commons .CC-BY. license",
          "https://programminghistorian.org/en/lessons", r"^https://programminghistorian\.org/en/lessons/[a-z0-9-]+$",
          "Peer-reviewed beginners' lessons in digital skills: the command line, Python and R, text analysis, OCR, "
          "maps, spreadsheets and data, web scraping and more.", "Each lesson by its named authors, published under "
          "the Creative Commons Attribution 4.0 licence (CC BY) by the Programming Historian.", depth=1, limit=300,
          content=G.MAIN),
]
# The main KDE programs' handbooks (each handbook's credits page must still name the GNU FDL).
KDE_APPS = [("okular", "Okular (document viewer)"), ("dolphin", "Dolphin (file manager)"), ("kate", "Kate (text "
            "editor)"), ("konsole", "Konsole (terminal)"), ("elisa", "Elisa (music player)"), ("gwenview",
            "Gwenview (picture viewer)"), ("spectacle", "Spectacle (screenshots)"), ("kmail2", "KMail (e-mail)")]
KDE_DOCS = "https://docs.kde.org/stable_kf6/en"
KDE_HANDBOOKS = [
    G.web(GROUP, f"kde_handbook_{app}", f"KDE handbook: {words}", "Linux desktop (KDE programs)", "KDE community "
          "(the handbook's authors)", "International", "GFDL", G.GFDL, f"{KDE_DOCS}/{app}/{app}/credits.html",
          r"GNU Free Documentation License", f"{KDE_DOCS}/{app}/{app}/index.html",
          rf"^{re.escape(KDE_DOCS)}/{app}/{app}/[a-z0-9_-]+\.html$",
          f"The handbook of {words}, one of KDE's programs: using it, its menus, settings and keyboard shortcuts.",
          "Documentation copyright its named authors, licensed under the GNU Free Documentation License "
          "(share-alike).", depth=2, limit=150, content=G.BODY)
    for app, words in KDE_APPS
]
SYSTEM76_SPEC = dict(name="system76_support", title="System76 support articles (Pop!_OS and Linux)", subject=
                     "Linux how-to (Pop!_OS, Ubuntu)", group=GROUP, publisher="System76", licence="CC BY-SA 4.0",
                     licence_url=G.CC_BY_SA_4, repo="system76/docs", branch="master", folders=["src/content/docs"],
                     exts=(".md", ".mdx"), licence_file="LICENSE.md",
                     licence_text=r"Creative Commons Attribution-ShareAlike 4\.0 International License",
                     part="Articles", country="United States",
                     description="System76's plain Linux how-to articles: installing and recovering Pop!_OS and "
                                 "Ubuntu, sound, Wi-Fi, batteries, printers, firmware, accessibility and fixing "
                                 "common problems.",
                     notice="System76 support documentation, licensed under the Creative Commons Attribution-"
                            "ShareAlike 4.0 International licence (share-alike).")
COMMAND_LINE_SPEC = dict(name="art_of_command_line", title="The Art of Command Line", subject="Command line (Linux "
                         "and macOS)", group=GROUP, publisher="Joshua Levy and contributors", licence="CC BY-SA 4.0",
                         licence_url=G.CC_BY_SA_4, repo="jlevy/the-art-of-command-line", branch="master",
                         folders=["README.md"], licence_file="README.md",
                         licence_text=r"Creative Commons Attribution-ShareAlike 4\.0 International License",
                         part="Guide", description="One long page of short, practical command-line tips for Linux "
                         "and macOS: basics, everyday use, processing files and data, system debugging and one-liners.",
                         notice="By Joshua Levy and contributors, licensed under the Creative Commons Attribution-"
                                "ShareAlike 4.0 International licence (share-alike).")
SYSTEM76_BOOK, SYSTEM76_SIGN = G.repo_maker(PREFIX, SYSTEM76_SPEC)
COMMAND_LINE_BOOK, COMMAND_LINE_SIGN = G.repo_maker(PREFIX, COMMAND_LINE_SPEC)

# ====================================================================== electronics and radio

ELEC = "electronics"
ARDUINO_SPEC = dict(name="arduino_documentation", title="Arduino documentation", subject="Microcontrollers "
                    "(Arduino)", group=ELEC, publisher="Arduino", licence="CC BY-SA 4.0", licence_url=G.CC_BY_SA_4,
                    repo="arduino/docs-content", branch="main",
                    folders=["content/learn", "content/programming", "content/software", "content/tutorials",
                             "content/built-in-examples", "content/micropython"], licence_file="LICENSE.md",
                    licence_text=r"Creative Commons Attribution-ShareAlike 4\.0 International",
                    description="Arduino's official documentation: learning electronics and programming, the "
                                "language reference, the IDE and cloud software, tutorials, the built-in examples "
                                "and MicroPython on Arduino boards (the product datasheets are left out).",
                    notice="The Arduino Documentation, licensed under the Creative Commons licence linked from its "
                           "LICENSE file (Attribution-ShareAlike 4.0 International; treated as share-alike, the "
                           "stricter of the two names it gives).")
ARDUINO_BOOK, ARDUINO_SIGN = G.repo_maker(PREFIX, ARDUINO_SPEC)
ELECTRONICS_GUIDES = [
    G.web(ELEC, "sparkfun_tutorials", "SparkFun tutorials", "Electronics and making", "SparkFun Electronics",
          "United States", "CC BY-SA 4.0", G.CC_BY_SA_4,
          "https://learn.sparkfun.com/tutorials/how-to-solder-through-hole-soldering/all",
          r"tutorials are CC BY-SA 4\.0", "https://learn.sparkfun.com/tutorials",
          r"^https://learn\.sparkfun\.com/tutorials/(?!tags/)[a-z0-9-]+$",
          "SparkFun's electronics tutorials, each whole: soldering, circuits, sensors, microcontrollers, motors, "
          "batteries, wireless and hundreds of product guides.", "SparkFun tutorials are licensed under the "
          "Creative Commons Attribution-ShareAlike 4.0 licence (share-alike); their pictures are left out.",
          depth=2, follow=r"^https://learn\.sparkfun\.com/tutorials/tags/[a-z0-9-]+$", limit=1100,
          fetch_as=(r"$", "/all"), page_mark=r"tutorials are CC BY-SA 4\.0", content=G.BODY),
    G.web(ELEC, "micropython_docs", "MicroPython documentation", "Microcontrollers (MicroPython)",
          "Damien P. George and the MicroPython contributors", "International", "MIT", G.MIT_URL,
          "https://docs.micropython.org/en/latest/license.html", r"The MIT License \(MIT\)",
          "https://docs.micropython.org/en/latest/",
          r"^https://docs\.micropython\.org/en/latest/(?!_|genindex|search|py-modindex)[a-z0-9_/.-]+\.html$",
          "The documentation of MicroPython, Python for small boards: the language, its libraries, and the guides "
          "for each board family (ESP32, RP2, pyboard and others).", "Copyright (c) 2013-2017 Damien P. George and "
          "others, under the MIT licence.", depth=3, limit=500, content=SPHINX),
    G.web(ELEC, "circuitpython_docs", "CircuitPython documentation", "Microcontrollers (CircuitPython)",
          "Adafruit and the MicroPython and CircuitPython contributors", "International", "MIT", G.MIT_URL,
          gh_raw("adafruit/circuitpython/main", "LICENSE"), r"The MIT License \(MIT\)",
          "https://docs.circuitpython.org/en/latest/README.html",
          r"^https://docs\.circuitpython\.org/en/latest/(?!_|genindex|search|py-modindex)[a-z0-9_/.-]+\.html$",
          "The documentation of CircuitPython, Adafruit's Python for microcontrollers: its core modules, libraries, "
          "boards and how it differs from MicroPython.", "Copyright the MicroPython and CircuitPython "
          "contributors, under the MIT licence.", depth=3, limit=600, content=SPHINX),
    G.web(ELEC, "kicad_manuals", "KiCad manuals", "Circuit design (KiCad)", "The KiCad Documentation Contributors",
          "International", "CC BY 3.0", G.CC_BY_3, "https://docs.kicad.org/",
          r"Unless otherwise stated, all text and images on this website are licensed under either a choice of the "
          r"Creative Commons Attributions? License", "https://docs.kicad.org/10.0/en/",
          r"^https://docs\.kicad\.org/10\.0/en/[a-z_]+/[a-z_]+\.html$",
          "The KiCad manuals: getting started, the schematic editor, the PCB editor, the Gerber viewer, the drawing "
          "sheet editor, the calculator tools and the command-line interface (usable without sight).",
          "Copyright the KiCad Documentation Contributors; each manual may be distributed and modified under the "
          "GNU General Public License version 3 or later, or the Creative Commons Attribution licence version 3.0 "
          "or later (the latter is used here).", depth=1, limit=30, content=G.BODY,
          page_mark=r"You may distribute it and/or modify it under the terms of either"),
]
DIREWOLF_DOCS = ["User-Guide", "Raspberry-Pi-APRS", "Raspberry-Pi-APRS-Tracker", "Raspberry-Pi-SDR-IGate",
                 "Successful-APRS-IGate-Operation", "APRS-Telemetry-Toolkit", "APRStt-Implementation-Notes",
                 "APRStt-Listening-Example", "APRStt-interface-for-SARTrack", "AIS-Reception", "Bluetooth-KISS-TNC",
                 "AX25_plus_FEC_equals_FX25", "2400-4800-PSK-for-APRS-Packet-Radio", "Going-beyond-9600-baud",
                 "Why-is-9600-only-twice-as-fast-as-1200", "A-Better-APRS-Packet-Demodulator-Part-1-1200-baud",
                 "A-Better-APRS-Packet-Demodulator-Part-2-9600-baud", "A-Closer-Look-at-the-WA8LMF-TNC-Test-CD",
                 "WA8LMF-TNC-Test-CD-Results"]
DIREWOLF_SPEC = dict(name="dire_wolf_guides", title="Dire Wolf guides (APRS and packet radio)", subject="Amateur "
                     "radio: APRS and packet", group="radio", publisher="John Langner, WB2OSZ", licence="GPL-2.0",
                     licence_url=G.GPL_2, source="https://github.com/wb2osz/direwolf",
                     licence_page=gh_raw("wb2osz/direwolf/master", "LICENSE"),
                     licence_text=r"GNU GENERAL PUBLIC LICENSE\s+Version 2",
                     pdfs=[(d.replace("-", " ").replace("_", " "), gh_raw("wb2osz/direwolf/master", f"doc/{d}.pdf"))
                           for d in DIREWOLF_DOCS],
                     description="The guides of Dire Wolf, the free sound-card modem and TNC for APRS and packet "
                                 "radio that runs from the command line: the User Guide, Raspberry Pi trackers and "
                                 "IGates, APRStt touch tones, AIS, FX.25, telemetry and its demodulator notes.",
                     notice="Dire Wolf documentation by John Langner, WB2OSZ, part of Dire Wolf under the GNU General "
                            "Public License version 2 (share-alike).", country="United States")
DIREWOLF_BOOK, DIREWOLF_SIGN = G.pdf_set_maker(PREFIX, DIREWOLF_SPEC)

# ====================================================================== hobbies: chess, text adventures, puzzles

HOBBY = "gameshobby"
LICHESS_PUZZLES = "https://database.lichess.org/lichess_db_puzzle.csv.zst"
LICHESS_TEXT = r"released under the\s+Creative Commons CC0 license"
LICHESS_THEMES = {"mateIn1": "Mate in one", "mateIn2": "Mate in two", "mateIn3": "Mate in three", "fork": "Forks",
                  "pin": "Pins", "skewer": "Skewers", "discoveredAttack": "Discovered attacks", "sacrifice":
                  "Sacrifices", "endgame": "Endgames", "rookEndgame": "Rook endgames", "pawnEndgame": "Pawn endgames",
                  "backRankMate": "Back-rank mates", "hangingPiece": "Hanging pieces", "promotion": "Promotion",
                  "deflection": "Deflection", "opening": "Opening traps"}
PUZZLES_PER_BOOK = 1500
PUZZLE_NOTICE = ("Puzzles from the Lichess open database (database.lichess.org), released under Creative Commons CC0. "
                 "Positions are in FEN notation and moves in UCI notation (from-square to-square, such as e2e4): "
                 "the first move is the opponent's; then find the best reply.")


def puzzle_rows(path, theme, per_band=None):
    """The puzzles of one theme from the Lichess CSV (zstandard), the most played first within each rating band of
    200 points, PUZZLES_PER_BOOK in all: [(band, row)]."""
    import zstandard
    per_band = per_band or PUZZLES_PER_BOOK // 10
    bands = {}
    with open(path, "rb") as f:
        reader = csv.DictReader(io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(f), "utf-8"))
        for row in reader:
            if theme not in (row.get("Themes") or "").split():
                continue
            band = min(int(row.get("Rating") or 0) // 200 * 200, 2800)
            bands.setdefault(band, []).append(row)
    out = []
    for band in sorted(bands):
        rows = sorted(bands[band], key=lambda r: -int(r.get("NbPlays") or 0))[:per_band]
        out += [(band, r) for r in rows]
    return out


def puzzle_html(row):
    """One puzzle as words: its position (FEN), whose move, the moves of the solution and its rating."""
    esc = html.escape
    side = "White" if " w " in f" {row['FEN']} " else "Black"
    moves = row["Moves"].split()
    return (f"<h2>Puzzle {esc(row['PuzzleId'])} (rating {esc(row['Rating'])})</h2><p>Position (FEN): "
            f"{esc(row['FEN'])}. {side} has just to move: {side} plays {esc(moves[0] if moves else '')}.</p>"
            f"<p>Solution (find it first): {esc(' '.join(moves[1:]))}</p><p>Themes: {esc(row.get('Themes', ''))}. "
            f"Played {esc(row.get('NbPlays', '0'))} times on Lichess.</p>")


def puzzles_book(name, work, cache=None, left_out=None, limit=None):
    """skref:lichess_puzzles:<theme>: up to PUZZLES_PER_BOOK puzzles of the theme, by rating band."""
    import build_textbooks as B
    left_out = left_out if left_out is not None else []
    theme = name.split(":", 1)[1] if ":" in name else ""
    if theme not in LICHESS_THEMES:
        left_out.append({"title": name, "reason": "Unknown theme."})
        return None
    if not G.licence_still_stated("https://database.lichess.org/", LICHESS_TEXT, cache):
        left_out.append({"title": "Lichess puzzles", "reason": "The database page no longer states CC0."})
        return None
    if not K.readable(LICHESS_PUZZLES, cache):
        left_out.append({"title": "Lichess puzzles", "reason": "The robots.txt does not allow the puzzle file."})
        return None
    path = K.download_file(LICHESS_PUZZLES, cache, "lichess_db_puzzle.csv.zst", max_age_days=30)
    rows = puzzle_rows(path, theme, (limit or 0) or None)
    book = K.new_book(f"{PREFIX}_lichess_puzzles_{theme.lower()}", f"Chess puzzles: {LICHESS_THEMES[theme]} "
                      "(Lichess)", "Chess puzzles", HOBBY, "Lichess (lichess.org) players", "CC0", K.CC0_URL,
                      "https://database.lichess.org/#puzzles",
                      f"Chess puzzles on the theme \"{LICHESS_THEMES[theme]}\" "
                      "from the Lichess open database, in plain notation for reading with speech or braille, easiest "
                      "first: each with its position, the opponent's move, the solution (try it first) and its "
                      "rating.", PUZZLE_NOTICE, country="International",
                      changes="the CSV's puzzles of this theme written out as text, by rating band")
    for band in sorted({b for b, _r in rows}):
        body = "".join(puzzle_html(r) for b, r in rows if b == band)
        book.pages.append(B.Page(f"rating-{band}", f"Rated {band} to {band + 199}", body, 0, ""))
    book.originals = [{"url": LICHESS_PUZZLES, "kind": "zip"}]
    return book


def puzzles_sign(name):
    """The weekly sign: the puzzle file's date."""
    return K.last_modified(LICHESS_PUZZLES) or ""


OPENINGS_RAW = gh_raw("lichess-org/chess-openings/master", "")


def openings_book(name, work, cache=None, left_out=None, limit=None):
    """skref:chess_openings: every named opening (ECO code, name, moves), from Lichess's five TSV files."""
    import build_textbooks as B
    left_out = left_out if left_out is not None else []
    if not G.licence_still_stated(OPENINGS_RAW + "COPYING.txt", r"CC0|Creative Commons Zero|public domain", cache):
        left_out.append({"title": "Chess openings", "reason": "Its COPYING file no longer says CC0."})
        return None
    book = K.new_book(f"{PREFIX}_chess_openings", "Chess openings: names and moves (Lichess)", "Chess openings",
                      HOBBY, "Lichess (lichess-org/chess-openings) contributors", "CC0", K.CC0_URL,
                      "https://github.com/lichess-org/chess-openings", "Every named chess opening Lichess uses, by "
                      "ECO code (A to E): its name and its moves in standard notation.", "The chess-openings data of "
                      "Lichess, released under CC0 (public domain dedication).", country="International",
                      changes="the TSV files written out as lists")
    for letter in "abcde"[:limit or 5]:
        text = B.fetch(f"{OPENINGS_RAW}{letter}.tsv", cache)
        rows = list(csv.DictReader(io.StringIO(text), delimiter="\t"))
        items = "".join(f"<li>{html.escape(r.get('eco', ''))} {html.escape(r.get('name', ''))}: "
                        f"{html.escape(r.get('pgn', ''))}</li>" for r in rows)
        book.pages.append(B.Page(f"eco-{letter}", f"ECO {letter.upper()} openings", f"<ul>{items}</ul>", 0, ""))
        book.originals.append({"url": f"{OPENINGS_RAW}{letter}.tsv", "kind": "txt"})
    return book


def openings_sign(name):
    """The weekly sign: the repository's newest commit."""
    import updates
    return updates.git_head("https://github.com/lichess-org/chess-openings") or ""


HOBBY_GUIDES = [
    G.web(HOBBY, "if_archive_game_catalogue", "IF Archive: catalogue of interactive fiction games", "Text "
          "adventure games (catalogue)", "The Interactive Fiction Archive (IFTF)", "International", "CC BY 4.0",
          G.CC_BY_4, "https://ifarchive.org/misc/license.html", r"Creative Commons Attribution 4\.0",
          "https://ifarchive.org/indexes/if-archive/games/",
          r"^https://ifarchive\.org/indexes/if-archive/games/[a-z0-9_-]+/?$",
          "The IF Archive's catalogue of text adventure and interactive fiction games, by system (Z-code, Glulx, "
          "TADS, Twine, Ink and others): each file's name and description. The games themselves are not included "
          "(each has its own terms); fetch the ones you want from the Archive.",
          "The IF Archive's indexes and file descriptions are licensed under the Creative Commons Attribution 4.0 "
          "International licence; the games they describe belong to their authors.", depth=1, limit=150,
          content=G.BODY),
    G.web(HOBBY, "tatham_puzzles_manual", "Simon Tatham's Portable Puzzle Collection: the manual", "Logic puzzles "
          "(rules)", "Simon Tatham", "United Kingdom", "MIT", G.MIT_URL,
          "https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/licence.html", r"(?i)MIT licence|Permission is "
          r"hereby granted, free of charge", "https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/",
          r"^https://www\.chiark\.greenend\.org\.uk/~sgtatham/puzzles/doc/[a-z0-9-]+\.html$",
          "The rules and controls of more than 40 logic puzzles (Bridges, Mines, Net, Pattern, Solo, Towers and "
          "others), from Simon Tatham's free puzzle collection.", "Copyright Simon Tatham and others; distributed "
          "under the MIT licence.", depth=1, limit=80, content=G.BODY),
]
FREESEWING_SPEC = dict(name="freesewing_documentation", title="FreeSewing documentation", subject="Sewing and "
                       "made-to-measure patterns", group="crafts", publisher="FreeSewing (Joost De Cock and "
                       "contributors)", licence="MIT", licence_url=G.MIT_URL, repo="freesewing/freesewing",
                       branch="develop", folders=["sites/org/docs/docs", "sites/org/docs/designs"],
                       exts=(".md", ".mdx"), licence_file="LICENSE",
                       licence_text=r"MIT License.*Permission is hereby granted, free of charge",
                       description="FreeSewing's documentation: sewing terms, how to take body measurements, and the "
                                   "instructions, options and fabric notes for each of its made-to-measure designs "
                                   "(the pattern drawings are left out).",
                       notice="Copyright (c) Joost De Cock and the FreeSewing contributors, under the MIT licence.")
FREESEWING_BOOK, FREESEWING_SIGN = G.repo_maker(PREFIX, FREESEWING_SPEC)

# ====================================================================== keys and the index


def keys_of(entries):
    """The build keys of some entries of this module."""
    return [f"{PREFIX}:{e['name']}" for e in entries]


GUIDES = COMPUTER_GUIDES + KDE_HANDBOOKS + ELECTRONICS_GUIDES + HOBBY_GUIDES
GOVUK_KEYS = [f"{PREFIX}:govuk:{p}" for p in GOVUK_PIECES]
COMPUTER_KEYS = keys_of(COMPUTER_GUIDES + KDE_HANDBOOKS) + [f"{PREFIX}:system76_support",
                                                           f"{PREFIX}:art_of_command_line"]
ELECTRONICS_KEYS = [f"{PREFIX}:arduino_documentation"] + keys_of(ELECTRONICS_GUIDES) + [f"{PREFIX}:dire_wolf_guides"]
HOBBY_KEYS = [f"{PREFIX}:lichess_puzzles:{t}" for t in LICHESS_THEMES] + [f"{PREFIX}:chess_openings"] + \
    keys_of(HOBBY_GUIDES) + [f"{PREFIX}:freesewing_documentation"]

INDEX_SECTIONS = [
    ("GOV.UK", "The UK government's guides and quick answers.",
     [("key", k, f"GOV.UK, {k.rsplit(':', 1)[1].replace('-', ' ')}") for k in GOVUK_KEYS]),
    ("Computers and programming", "Manuals of free programs and beginners' programming books.",
     [("key", k, e["title"]) for k, e in zip(keys_of(COMPUTER_GUIDES + KDE_HANDBOOKS),
                                             COMPUTER_GUIDES + KDE_HANDBOOKS)] +
     [("key", f"{PREFIX}:system76_support", SYSTEM76_SPEC["title"]),
      ("key", f"{PREFIX}:art_of_command_line", COMMAND_LINE_SPEC["title"]),
      ("word", "computers", "the computers, phones and programming collection"),
      ("link", "openSUSE Leap documentation", "https://doc.opensuse.org/documentation/leap/",
       "GNU FDL, but the site answers programs 403."),
      ("link", "Nextcloud user manual", "https://docs.nextcloud.com/server/latest/user_manual/en/",
       "CC BY 3.0, but its robots.txt keeps programs out of /server/.")]),
    ("Electronics and radio", "Microcontrollers, circuits and packet radio.",
     [("key", f"{PREFIX}:arduino_documentation", ARDUINO_SPEC["title"])] +
     [("key", k, e["title"]) for k, e in zip(keys_of(ELECTRONICS_GUIDES), ELECTRONICS_GUIDES)] +
     [("key", f"{PREFIX}:dire_wolf_guides", DIREWOLF_SPEC["title"])]),
    ("Games, puzzles and sewing", "Chess, text adventures, logic puzzles and sewing.",
     [("key", f"{PREFIX}:lichess_puzzles:{t}", f"Chess puzzles: {w}") for t, w in LICHESS_THEMES.items()] +
     [("key", f"{PREFIX}:chess_openings", "Chess openings: names and moves")] +
     [("key", k, e["title"]) for k, e in zip(keys_of(HOBBY_GUIDES), HOBBY_GUIDES)] +
     [("key", f"{PREFIX}:freesewing_documentation", FREESEWING_SPEC["title"]),
      ("word", "stack-exchange", "Stack Exchange hobby sites in the Kiwix library (reference only)"),
      ("link", "Wikiversity and Appropedia (Kiwix)", "https://library.kiwix.org/",
       "CC BY-SA 4.0 Kiwix libraries (wikiversity_en_all, appropedia_en_all): pick them in the toolkit's Kiwix "
       "library.")]),
]
INDEX_BOOK, INDEX_SIGN = X.index_maker(
    PREFIX, GROUP, "Practical skills and hobbies: a guide", "Practical skills, computers and hobbies",
    "A guide to the books added from the research of November 2026 on practical skills: GOV.UK, free programs' "
    "manuals, programming, electronics and radio, chess, text adventures, puzzles and sewing.", INDEX_SECTIONS,
    country="International")

MAKERS = {"index": (INDEX_BOOK, INDEX_SIGN), "govuk": (govuk_book, govuk_sign),
          "system76_support": (SYSTEM76_BOOK, SYSTEM76_SIGN), "art_of_command_line": (COMMAND_LINE_BOOK,
                                                                                       COMMAND_LINE_SIGN),
          "arduino_documentation": (ARDUINO_BOOK, ARDUINO_SIGN), "dire_wolf_guides": (DIREWOLF_BOOK, DIREWOLF_SIGN),
          "lichess_puzzles": (puzzles_book, puzzles_sign), "chess_openings": (openings_book, openings_sign),
          "freesewing_documentation": (FREESEWING_BOOK, FREESEWING_SIGN)}
PIECES = {"govuk": lambda: list(GOVUK_PIECES), "lichess_puzzles": lambda: list(LICHESS_THEMES)}
WORDS = {
    "skref-govuk": lambda: GOVUK_KEYS,
    "skref-computers": lambda: COMPUTER_KEYS,
    "skref-electronics": lambda: ELECTRONICS_KEYS,
    "skref-hobbies": lambda: HOBBY_KEYS,
    "skills-refs": lambda: [f"{PREFIX}:index"] + GOVUK_KEYS + COMPUTER_KEYS + ELECTRONICS_KEYS + HOBBY_KEYS,
}
COLLECTION = K.Collection(PREFIX, GROUP, guides=GUIDES, makers=MAKERS, pieces=PIECES, words=WORDS)

LICENCE_LINES = {
    "skref_govuk": "www.gov.uk/help/reuse-govuk-content: \"To reuse content published on GOV.UK you must meet the "
                   "conditions of the Open Government Licence\" and \"You can scrape GOV.UK as long as you respect our "
                   "robots.txt policy\"; footer: \"All content is available under the Open Government Licence v3.0, "
                   "except where otherwise stated\".",
    "skref_computers": "calibre COPYRIGHT: \"License: GPL-3\"; pandoc COPYRIGHT: \"released under the GPL, version 2 "
                       "or later\"; VLC docs: \"licensed under a CC-BY-SA 4.0\"; Tails: \"released under the GNU/GPL "
                       "(version 3 or above)\"; KDE UserBase: \"Content is available under Creative Commons License SA "
                       "4.0\"; KDE handbooks' credits pages: GNU Free Documentation License; System76 docs LICENSE.md "
                       "and The Art of Command Line README: CC BY-SA 4.0; Dive Into Python 3: CC-BY-SA-3.0; How to "
                       "Think Like a Computer Scientist (RLE): GNU FDL; the Programming Historian: CC-BY.",
    "skref_electronics": "Arduino docs-content LICENSE.md (links and quotes CC BY-SA 4.0, treated as such); SparkFun "
                         "tutorials: \"tutorials are CC BY-SA 4.0\" on every page; MicroPython and CircuitPython: MIT; "
                         "KiCad manuals: \"You may distribute it and/or modify it under the terms of either the GNU "
                         "General Public License ... or the Creative Commons Attribution License, version 3.0 or "
                         "later\"; Dire Wolf: its repository's GPL version 2.",
    "skref_hobbies": "database.lichess.org: \"Database exports are released under the Creative Commons CC0 license\"; "
                     "lichess-org/chess-openings COPYING.txt: CC0; ifarchive.org/misc/license.html: indexes and "
                     "descriptions under CC BY 4.0 (the games are not included); Simon Tatham's puzzles: MIT; "
                     "FreeSewing LICENSE: MIT.",
    "skref_index": "The index (skref:index) is the toolkit's own facts and links, CC0.",
}

NOT_INCLUDED = [
    ("DAISY Pipeline 2 documentation", "Its documentation licence could not be confirmed (see access_refs.py). "
     "Index: https://daisy.github.io/pipeline/"),
    ("openSUSE Leap documentation (GNU FDL)", "doc.opensuse.org answers programs 403 (checked 2026-11-28). Index: "
     "https://doc.opensuse.org/documentation/leap/"),
    ("Nextcloud user manual (CC BY 3.0)", "docs.nextcloud.com's robots.txt disallows /server/, where the user manual "
     "is; its source repository is in reStructuredText, which this builder does not read. Index: "
     "https://docs.nextcloud.com/server/latest/user_manual/en/"),
    ("IFDB database dumps (CC BY 3.0 US)", "A MySQL dump that would need a database reader; the IF Archive's own "
     "game indexes (CC BY 4.0) are built instead, and the games themselves are never included. Index: "
     "https://ifarchive.org/indexes/if-archive/info/ifdb/"),
    ("Stack Exchange hobby sites, Wikiversity and Appropedia (Kiwix libraries)", "Kiwix's own files are not "
     "rebuilt; the Stack Exchange sites are listed as reference only in stack_exchange.py, Wikiversity is labelled "
     "here and Appropedia in survival.py for the toolkit's Kiwix library. Index: https://library.kiwix.org/"),
]


def main(argv=None):
    """The command line (see the module docstring)."""
    return K.main_for(COLLECTION, __doc__, argv)


if __name__ == "__main__":
    sys.exit(main())
