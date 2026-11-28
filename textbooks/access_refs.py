"""Disability and accessibility reference works from the research note of 2026-11-28 (group A: clearly free to
redistribute, so they may go into the toolkit, which is sold), in the existing groups "Reference, disability and
accessibility" and "Reference, blind and low-vision living". Keys: aref:<name>. Request words (each at most 256
jobs):
  aref-policy      the US National Council on Disability's reports (in six books by title) and the World Bank's
                   disability-inclusion reports that are under CC BY (one book each)
  aref-guides      Whaikaha (New Zealand's Ministry of Disabled People), the NHS service manual's accessibility pages,
                   the Inclusive Design Guide, the Accessible Books Consortium's Charter, the journal Disability and
                   the Global South (one book per issue)
  aref-software    DAISY Ace (checking EPUB accessibility), MathCAT (maths in speech and braille) and the Speech
                   Dispatcher manual
  access-refs      every book of this module, with the index
The open journal Review of Disability Studies is built with the other journals (directory_pubs.py, pub:rds:<year>,
request word directory-all:rds).

What this module builds, in plain words, each IN FULL:
  - National Council on Disability (NCD) reports, 1984 to now: every report the NCD's sitemap lists (266 on
    2026-11-28), each one page with the report's summary page and the whole report's text from its PDF; US federal
    works (public domain). Six books by the first letter of the report's address, so no build job is too big.
  - World Bank Open Knowledge Repository reports on disability inclusion (education, health care, ID systems,
    employment, disaster risk, water, transport, measuring disability): only those whose record says CC BY 3.0 IGO,
    checked again from the record at every build (the newer CC BY-NC ones are refused: the toolkit is sold).
  - Whaikaha, Ministry of Disabled People (New Zealand): its guides, resources and "about us" pages (not its news),
    CC BY 4.0 (Crown copyright), from its sitemap.
  - NHS digital service manual, accessibility section (NHS England), Open Government Licence v3.0.
  - The Inclusive Design Guide (Inclusive Design Research Centre, OCAD University), CC BY 3.0.
  - Charter for Accessible Publishing (Accessible Books Consortium, WIPO), CC BY 4.0 under WIPO's terms for online
    content published since its open access policy of November 2016 (this PDF is of 2020).
  - Disability and the Global South (DGS), an open journal, CC BY 3.0: one book per issue, each article's PDF a page.
  - DAISY Ace user documentation and MathCAT documentation (DAISY Consortium; MIT licence in each repository, which
    has no other licence for its documentation folder), read from the repositories' Markdown.
  - Speech Dispatcher's manual (Brailcom), GNU Free Documentation License 1.2 or later (no invariant sections), from
    its Texinfo source on raw.githubusercontent.com (blind_living_more.py had it as a link only, because github.com's
    web pages refuse programs; the raw file answers and its licence is in it).
  - aref:index, the guide to these books and to the related books elsewhere in the library (facts and links, CC0).

Not built (NOT_INCLUDED): UKAAF's standards ("Not for re-sale": the toolkit is sold, so they wait for UKAAF's written
permission, like Hesperian's books), the Emacspeak manual (copies may be made only "without charge"), the ILO's
disability publications (the owner has not decided; ILO's robots.txt says ai-train=no), the other ABC guides (dated
before WIPO's open licence or written by others) and the DAISY Pipeline guide (its documentation licence could not be
confirmed).

Run from the repository's folder:
  python3 textbooks/access_refs.py aref:index --out build/textbooks
  python3 textbooks/access_refs.py aref:inclusive_design_guide --out build/textbooks --limit 3
  python3 textbooks/access_refs.py --list access-refs
"""

import os
import re
import sys
import urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import open_refs_kit as G  # noqa: E402
import practical_index as X  # noqa: E402
import refs_kit as K  # noqa: E402

PREFIX = "aref"
GROUP = "disability"
VISION = "vision"
GROUPS = {}                     # both groups already exist ("disability", "vision")
ALLOWED = G.ALLOWED

# ====================================================================== National Council on Disability reports

NCD = "https://www.ncd.gov"
NCD_SITEMAP = f"{NCD}/sitemap.xml"
NCD_PAGES = r"^https://www\.ncd\.gov/report/[a-z0-9-]+/$"
# The six books: the reports by the first letter of their address.
NCD_PIECES = {"0-c": r"/report/[0-9a-c]", "d-f": r"/report/[d-f]", "g-l": r"/report/[g-l]",
              "m-o": r"/report/[m-o]", "p-r": r"/report/[p-r]", "s-z": r"/report/[s-z]"}
NCD_NOTICE = ("A work of the National Council on Disability, an independent US federal agency (public domain, 17 "
              "U.S.C. 105). Each report is given as published: its findings and recommendations are of its date.")


def ncd_reports(cache=None):
    """The report pages the NCD's sitemap lists."""
    return [u for u in G.sitemap_urls(NCD_SITEMAP, cache) if re.match(NCD_PAGES, u)]


def ncd_book(name, work, cache=None, left_out=None, limit=None):
    """aref:ncd_reports:<piece>: the reports of one piece, each a page with its summary page's text and the whole
    report from its PDF (publications_more.pdf_item_body)."""
    import build_textbooks as B
    import publications_more as PM
    left_out = left_out if left_out is not None else []
    piece = name.split(":", 1)[1] if ":" in name else ""
    if piece not in NCD_PIECES:
        left_out.append({"title": name, "reason": "Unknown piece."})
        return None
    if not G.licence_still_stated(K.GOVINFO_POLICY, K.GOVINFO_TEXT, cache):
        left_out.append({"title": "NCD reports", "reason": "govinfo.gov's policy page no longer quotes 17 U.S.C. 105."})
        return None
    pages = [u for u in ncd_reports(cache) if re.search(NCD_PIECES[piece], u)]
    if limit:
        pages = pages[:limit]
    book = K.new_book(f"{PREFIX}_ncd_reports_{piece.replace('-', '_')}",
                      f"National Council on Disability reports: titles {piece.upper()}", "Disability policy (United "
                      "States)", GROUP, "National Council on Disability (NCD)", K.US_GOV, K.US_GOV_URL,
                      f"{NCD}/reports/", "The reports of the US National Council on Disability whose titles start "
                      f"with {piece.upper()}: employment, education, health care, transport, housing, parenting, "
                      "emergencies, benefits and civil rights, from 1984 to now, each with its summary and its whole "
                      "text.", NCD_NOTICE, changes="each report's summary page and PDF made into one web page")
    for url in pages:
        if not K.readable(url, cache):
            continue
        try:
            page_html = B.fetch(url, cache)
        except (urllib.error.URLError, OSError):
            left_out.append({"title": url, "reason": "Its page could not be read."})
            continue
        title = B.first_heading(page_html) or url.rstrip("/").rsplit("/", 1)[-1]
        summary = B._Cleaner({}, url).clean(B.article_content(page_html, {"content": G.MAIN, "drop": G.DROP}))
        body = summary
        files = G.pdf_links(url, r"/assets/uploads/reports/.*\.(docx?|pdf)$", cache)
        word = next((u for u in files if re.search(r"\.docx$", u)), "")
        pdf = next((u for u in files if u.endswith(".pdf")), "")
        text, source = "", ""
        if word:                         # the owner prefers Word files: the report is read from it when offered
            try:
                text, source = G.docx_html(B.fetch(word, cache, binary=True)), word
            except Exception:  # noqa: BLE001 - a damaged Word file: the PDF is read instead
                text = ""
        if not text and pdf:
            text, _n = PM.pdf_item_body(pdf, cache, left_out, title)
            source = pdf
        if text:
            body += f'<h2>The whole report</h2><p>From <a href="{B.esc(source)}">{B.esc(source)}</a>.</p>' + text
        for u in ([word] if word else []) + [u for u in files if u != word]:     # the Word file first
            book.originals.append({"url": u, "kind": u.rsplit(".", 1)[-1]})
        book.pages.append(B.Page(B.slug(url.rstrip("/").rsplit("/", 1)[-1], 60), title, body, 0, ""))
        book.originals.append({"url": url, "kind": "html"})
    return book


def ncd_sign(name):
    """The weekly sign: the list of report pages, and the month."""
    import directory_sources as D
    piece = name.split(":", 1)[1] if ":" in name else ""
    return K.sha([u for u in ncd_reports() if re.search(NCD_PIECES.get(piece, "$^"), u)], D.month_token())


# ====================================================================== World Bank disability-inclusion reports

OKR = "https://openknowledge.worldbank.org"
# Reports whose record said "CC BY 3.0 IGO" on 2026-11-28 (the record is read again at every build; one that has
# changed to a non-commercial licence is refused). number: (handle, title).
WORLD_BANK = {
    "38345": ("10986/38345", "Disability Inclusion and Accountability Framework (2022)"),
    "37080": ("10986/37080", "A Landscape Review of ICT for Disability-inclusive Education (2022)"),
    "38353": ("10986/38353", "Disability-Inclusive Health Care Systems (2022)"),
    "34848": ("10986/34848", "Creating Disability-Inclusive ID Systems (2020)"),
    "36628": ("10986/36628", "Disability Inclusion in Latin America and the Caribbean (2021)"),
    "38089": ("10986/38089", "The Importance of Designing Gender and Disability Inclusive Laws (2022)"),
    "37173": ("10986/37173", "Disability Inclusion in Disaster Risk Management: the Caribbean (2022)"),
    "37967": ("10986/37967", "Understanding Multidimensional Determinants of Disability-Inclusive Education (2022)"),
    "36627": ("10986/36627", "Barriers and Opportunities to Employment for Persons with Disabilities in the Russian "
                             "Federation (2021)"),
    "34073": ("10986/34073", "Disability Inclusion in Nigeria (2020)"),
    "35164": ("10986/35164", "Traffic Crash Injuries and Disabilities (2021)"),
    "36326": ("10986/36326", "Learners with Disabilities and COVID-19 School Closures (2021)"),
    "36521": ("10986/36521", "Policy Recommendations on Accelerating Inclusive Employment of Persons with "
                             "Disabilities (2021)"),
    "35448": ("10986/35448", "Invisible or Mainstream? Disability in Surveys and Censuses in Low- and Middle-Income "
                             "Countries (2021)"),
    "37231": ("10986/37231", "Criteria for the World Bank's Disability-Inclusive Investment Project Financing (2021)"),
    "34429": ("10986/34429", "Scaling Up Disability Inclusion in Water Projects (2020)"),
    "35536": ("10986/35536", "Who is Disabled in Sub-Saharan Africa? (2021)"),
    "33220": ("10986/33220", "Disability Measurement in Household Surveys (2020)"),
    "27542": ("10986/27542", "Including Persons with Disabilities in Water Sector Operations (2017)"),
    "34038": ("10986/34038", "Disability Pensions in the European Union (2017)"),
    "25179": ("10986/25179", "Income Support for Persons with Disabilities in the Middle East and North Africa (2016)"),
    "25182": ("10986/25182", "Disability in the Palestinian Territories (2016)"),
    "22353": ("10986/22353", "Assessing Disability in Working Age Population (2015)"),
    "17104": ("10986/17104", "Accessibility of Urban Transport for People with Disabilities and Limited Mobility "
                             "(2012)"),
    "27369": ("10986/27369", "Disability and Poverty in Developing Countries (2011)"),
    "27711": ("10986/27711", "Disability and International Cooperation and Development (2010)"),
    "5950": ("10986/5950", "Escaping Stigma and Neglect: People with Disabilities in Sierra Leone (2009)"),
    "10974": ("10986/10974", "Unlocking the Economic Potential of Persons with Disabilities in MENA (2009)"),
    "7964": ("10986/7964", "Workshop on Strengthening Disability Measurement across South Asian Countries (2008)"),
    "11783": ("10986/11783", "Disability and Social Safety Nets in Developing Countries (2005)"),
    "11221": ("10986/11221", "Examining Inclusion: Disability and Community Driven Development (2005)"),
    "14892": ("10986/14892", "Poverty Reduction Strategies: Their Importance for Disability (2004)"),
    "10380": ("10986/10380", "Education for All: Including Children with Disabilities (2003)"),
}
WB_BOOK, WB_SIGN = G.dspace_maker(PREFIX, OKR, WORLD_BANK, "Disability inclusion (international development)",
                                  "World Bank")

# ====================================================================== web guides

WHAIKAHA = "https://www.whaikaha.govt.nz"
WHAIKAHA_ENTRY = dict(
    K.WEB, group=GROUP, name="whaikaha", title="Whaikaha, Ministry of Disabled People (New Zealand): guides and "
    "resources", subject="Disability support and rights (New Zealand)", publisher="Whaikaha - Ministry of Disabled "
    "People (New Zealand Government)", country="New Zealand", licence="CC BY 4.0", licence_url=G.CC_BY_4,
    licence_page=f"{WHAIKAHA}/copyright",
    licence_text=r"Creative Commons Attribution 4\.0 International \(CC BY 4\.0\)", source=f"{WHAIKAHA}/",
    pages=r"^https://www\.whaikaha\.govt\.nz/(resources|about-us|know-your-rights)(/[a-z0-9-]+)*$",
    content=G.MAIN, drop=G.DROP,
    description="New Zealand's Ministry of Disabled People: plain-language guides and resources on disability "
                "support services, funding and equipment, rights, the New Zealand Disability Strategy, Enabling Good "
                "Lives, and the ministry's own work and accessible documents (its news pages are not included).",
    notice="Crown copyright, Whaikaha - Ministry of Disabled People, licensed for re-use under the Creative Commons "
           "Attribution 4.0 International licence (https://creativecommons.org/licenses/by/4.0/). Reproduced "
           "accurately; Whaikaha's logos and emblems are not included and not licensed.")
WHAIKAHA_BOOK, WHAIKAHA_SIGN = G.listed_maker(PREFIX, WHAIKAHA_ENTRY, f"{WHAIKAHA}/sitemap.xml")

GUIDES = [
    G.web(GROUP, "nhs_service_manual_accessibility", "NHS digital service manual: accessibility",
          "Web and digital accessibility (UK)", "NHS England", "United Kingdom", "OGL-UK-3.0", G.OGL_UK,
          "https://service-manual.nhs.uk/accessibility", r"Open Government Licence v3\.0",
          "https://service-manual.nhs.uk/accessibility",
          r"^https://service-manual\.nhs\.uk/accessibility(/[a-z0-9-]+)*$",
          "NHS England's guidance on making digital services accessible: what every NHS service must do, how to make "
          "services accessible, getting started, the new WCAG 2.2 criteria, and accessibility in product and delivery, "
          "user research, content, design, development and testing.",
          "Contains public sector information licensed under the Open Government Licence v3.0 (NHS England).",
          depth=2, limit=120),
    G.web(GROUP, "inclusive_design_guide", "The Inclusive Design Guide (Inclusive Design Research Centre)",
          "Inclusive design", "Inclusive Design Research Centre, OCAD University", "Canada", "CC BY 3.0", G.CC_BY_3,
          "https://guide.inclusivedesign.ca/", r"licensed under a Creative Commons CC BY 3\.0",
          ["https://guide.inclusivedesign.ca/insights/", "https://guide.inclusivedesign.ca/practices/",
           "https://guide.inclusivedesign.ca/tools/", "https://guide.inclusivedesign.ca/activities/"],
          r"^https://guide\.inclusivedesign\.ca/(insights|practices|tools|activities)/([a-z0-9-]+/)?$",
          "Short, plain pages on designing for everyone: insights (one size does not fit all, diversity, "
          "personalisation), practices (co-design, flexible and adaptable design, sharing), tools and activities "
          "for design teams.",
          "Created by the community members of the Inclusive Design Research Centre at OCAD University; licensed "
          "under Creative Commons CC BY 3.0 (https://creativecommons.org/licenses/by/3.0/).",
          depth=2, limit=120,
          units=[(r"/insights/", "Insights"), (r"/practices/", "Practices"), (r"/tools/", "Tools"),
                 (r"/activities/", "Activities")]),
]

# ====================================================================== PDFs

WIPO_TERMS = "https://www.wipo.int/en/web/terms-of-use"
WIPO_TEXT = r"new WIPO online publications and other online content are issued under an Attribution 4\.0 International"
PDFS = []
# The Charter, read from its Word file (the owner prefers Word files); its PDF is listed after it in the originals.
CHARTER_SPEC = dict(
    name="abc_charter_accessible_publishing", title="Charter for Accessible Publishing (Accessible Books Consortium)",
    subject="Accessible publishing", group=GROUP, publisher="Accessible Books Consortium (WIPO)",
    country="International", licence="CC BY 4.0", licence_url=G.CC_BY_4,
    docx="https://www.wipo.int/documents/102554/102064/abc_charter.docx", source="https://www.wipo.int/web/abc/"
    "publishing", other_formats=[("https://www.wipo.int/documents/102554/102064/abc_charter.pdf", "pdf")],
    licence_page=WIPO_TERMS, licence_text=WIPO_TEXT, published="2020",
    description="The Accessible Books Consortium's Charter for Accessible Publishing: the eight principles publishers "
                "sign to make their e-books and digital publications usable by people who are blind, have low vision "
                "or are otherwise print disabled.",
    notice="Source: World Intellectual Property Organization (WIPO), Accessible Books Consortium. Under WIPO's terms "
           "of use, its online content published since November 2016 is issued under the Creative Commons Attribution "
           "4.0 International licence (CC BY 4.0); this copy is not endorsed by WIPO.")
CHARTER_BOOK, CHARTER_SIGN = G.docx_maker(PREFIX, CHARTER_SPEC)

# Disability and the Global South: one book per issue (the issue pages list each article's PDF).
DGS = "https://dgsjournal.org"
DGS_ISSUES = ["volume-1-number-1", "volume-1-no-2", "volume-2-number-1", "vol-2-no-2", "vol-2-no-3", "vol-3-no-1",
              "vol-3-no-2", "vol-4-no-1", "vol-5-no-1", "vol-5-no-2", "vol-6-no-1", "vol-6-no-2", "vol-7-no-1-2",
              "vol-8-no-1-2", "vol-8-no-2", "vol-9-no-1", "vol-10-no-1", "vol-10-no-2", "vol-11-no-1", "vol-12-no-1"]
DGS_SPEC = dict(name="disability_global_south", title="Disability and the Global South", subject="Disability studies "
                "(the Global South)", group=GROUP, publisher="Disability and the Global South (DGS) and the articles' "
                "authors", country="International", licence="CC BY 3.0", licence_url=G.CC_BY_3,
                source=f"{DGS}/all-issues/", licence_page=f"{DGS}/all-issues/",
                licence_text=r"licensed under a Creative Commons Attribution 3\.0 License", pdf_pattern=
                r"^https://dgsjournal\.org/wp-content/uploads/.*\.pdf$",
                description="One issue of Disability and the Global South, the open journal on disability outside "
                            "the rich countries: every article whole, from its PDF.",
                notice="© The authors. Licensed under the Creative Commons Attribution 3.0 licence "
                       "(https://creativecommons.org/licenses/by/3.0/), as the journal states.",
                piece_titles={s: re.sub(r"(volume|vol)-(\d+)-(number|no)-(.+)", r"Volume \2, number \4", s)
                              .replace("-", " and ") for s in DGS_ISSUES})
DGS_BOOK, DGS_SIGN = G.pdf_set_maker(PREFIX, DGS_SPEC, pieces={s: [f"{DGS}/{s}/"] for s in DGS_ISSUES})

# ====================================================================== software documentation

MIT_TEXT = r"MIT License.*Permission is hereby granted, free of charge"
ACE_SPEC = dict(name="daisy_ace", title="DAISY Ace by DAISY: user documentation", subject="Checking EPUB accessibility",
                group=GROUP, publisher="DAISY Consortium", licence="MIT", licence_url=G.MIT_URL, repo="daisy/ace",
                branch="master", folders=["website/content"], licence_file="LICENSE.txt", licence_text=MIT_TEXT,
                description="The documentation of Ace by DAISY, the free checker of EPUB accessibility: why Ace, "
                            "installing and running it, the Ace app, the command line, its HTML and JSON reports, "
                            "settings, logging, the HTTP API, and the rules it checks.",
                notice="Copyright (c) 2017 DAISY Consortium. Released under the MIT licence (permission is granted, "
                       "free of charge, to deal in it without restriction, keeping the copyright and permission "
                       "notice).")
MATHCAT_SPEC = dict(name="mathcat", title="MathCAT: maths in speech and braille (documentation)", subject="Maths "
                    "accessibility: speech and braille (Nemeth, UEB)", group=VISION, publisher="Neil Soiffer and the "
                    "DAISY Consortium", licence="MIT", licence_url=G.MIT_URL, repo="daisy/MathCAT", branch="main",
                    folders=["docs/index.md", "docs/users.md", "docs/callers.md", "docs/helpers.md",
                             "docs/developers.md"], licence_file="LICENSE", licence_text=MIT_TEXT,
                    description="The documentation of MathCAT, the library that NVDA and other screen readers use to "
                                "speak maths and show it in braille (Nemeth, UEB and other codes): its settings and "
                                "speech styles for users, and its guides for programs that call it and for helpers "
                                "who add languages and braille codes.",
                    notice="Copyright (c) 2022 NSoiffer. Released under the MIT licence (permission is granted, free "
                           "of charge, to deal in it without restriction, keeping the copyright and permission "
                           "notice).")
ACE_BOOK, ACE_SIGN = G.repo_maker(PREFIX, ACE_SPEC)
MATHCAT_BOOK, MATHCAT_SIGN = G.repo_maker(PREFIX, MATHCAT_SPEC)

SPEECHD_TEXI = "https://raw.githubusercontent.com/brailcom/speechd/master/doc/speech-dispatcher.texi"
SPEECHD_TEXT = r"under the terms of the GNU Free Documentation License, Version 1\.2 or any later version"


def speechd_book(name, work, cache=None, left_out=None, limit=None):
    """aref:speech_dispatcher_manual: the manual's Texinfo source, its licence line checked in it, one page per
    chapter (open_refs_kit.texinfo_pages)."""
    import build_textbooks as B
    left_out = left_out if left_out is not None else []
    if not K.readable(SPEECHD_TEXI, cache):
        left_out.append({"title": "Speech Dispatcher manual", "reason": "The robots.txt does not allow its source."})
        return None
    text = B.fetch(SPEECHD_TEXI, cache)
    words = " ".join(text.split())
    if not re.search(SPEECHD_TEXT, words) or not re.search(r"with no Invariant Sections", words):
        left_out.append({"title": "Speech Dispatcher manual", "reason": "Its source no longer states the GNU FDL "
                         "without invariant sections."})
        return None
    book = K.new_book(f"{PREFIX}_speech_dispatcher_manual", "Speech Dispatcher manual", "Screen reader speech "
                      "(Linux)", VISION, "Brailcom, o.p.s. and the Speech Dispatcher authors", "GFDL 1.2 or later",
                      "https://www.gnu.org/licenses/old-licenses/fdl-1.2.html", "https://github.com/brailcom/speechd",
                      "The manual of Speech Dispatcher, the speech server that Orca and other Linux screen readers "
                      "speak through: what it does, installing and configuring it, its output modules (eSpeak NG, "
                      "Festival and others), its client programs and the SSIP protocol.",
                      "Copyright (C) Brailcom, o.p.s. Permission is granted to copy, distribute and/or modify this "
                      "document under the terms of the GNU Free Documentation License, Version 1.2 or any later "
                      "version published by the Free Software Foundation; with no Invariant Sections, no Front-Cover "
                      "Texts, and no Back-Cover Texts (https://www.gnu.org/licenses/old-licenses/fdl-1.2.html).",
                      country="International", changes="its Texinfo source made into web pages, one per chapter")
    for number, (title, body) in enumerate(G.texinfo_pages(text), 1):
        book.pages.append(B.Page(f"{number:02d}-{B.slug(title, 50)}", title, body, number, ""))
    if limit:
        book.pages = book.pages[:limit]
    book.originals = [{"url": SPEECHD_TEXI, "kind": "txt"}]
    return book


def speechd_sign(name):
    """The weekly sign: the repository's newest commit."""
    import updates
    return updates.git_head("https://github.com/brailcom/speechd") or ""


# ====================================================================== keys and the index

def keys_of(entries):
    """The build keys of some entries of this module."""
    return [f"{PREFIX}:{e['name']}" for e in entries]


NCD_KEYS = [f"{PREFIX}:ncd_reports:{p}" for p in NCD_PIECES]
WB_KEYS = [f"{PREFIX}:worldbank:{n}" for n in WORLD_BANK]
DGS_KEYS = [f"{PREFIX}:dgs:{s}" for s in DGS_ISSUES]
GUIDE_KEYS = [f"{PREFIX}:whaikaha"] + keys_of(GUIDES) + [f"{PREFIX}:abc_charter_accessible_publishing"] + DGS_KEYS
SOFTWARE_KEYS = [f"{PREFIX}:daisy_ace", f"{PREFIX}:mathcat", f"{PREFIX}:speech_dispatcher_manual"]

INDEX_SECTIONS = [
    ("Disability policy and research", "Reports on disability policy in the United States and around the world.",
     [("key", k, f"National Council on Disability reports, titles {k.rsplit(':', 1)[1].upper()}") for k in NCD_KEYS] +
     [("key", f"{PREFIX}:worldbank:{n}", f"World Bank: {t}") for n, (_h, t) in WORLD_BANK.items()] +
     [("key", k, f"Disability and the Global South, {DGS_SPEC['piece_titles'][k.rsplit(':', 1)[1]]}")
      for k in DGS_KEYS] +
     [("word", "directory-all:rds", "Review of Disability Studies (open journal, CC BY 4.0), one book a year"),
      ("link", "ILO publications on disability and work", "https://www.ilo.org/topics-and-sectors/disability-and-work",
       "CC BY 4.0 since May 2023, but the owner has not decided yet (the ILO's robots.txt says ai-train=no)."),
      ("link", "UKAAF standards and guidance", "https://www.ukaaf.org/standards/",
       "Free to reproduce with credit but \"not for re-sale\": waiting for UKAAF's written permission.")]),
    ("Guides on access and inclusion", "Plain guides from governments and designers.",
     [("key", f"{PREFIX}:whaikaha", "Whaikaha, Ministry of Disabled People (New Zealand)")] +
     [("key", k, e["title"]) for k, e in zip(keys_of(GUIDES), GUIDES)] +
     [("key", f"{PREFIX}:abc_charter_accessible_publishing", CHARTER_SPEC["title"])]),
    ("Accessibility software", "Documentation of free accessibility programs.",
     [("key", f"{PREFIX}:daisy_ace", ACE_SPEC["title"]), ("key", f"{PREFIX}:mathcat", MATHCAT_SPEC["title"]),
      ("key", f"{PREFIX}:speech_dispatcher_manual", "Speech Dispatcher manual"),
      ("link", "Emacspeak User's Manual", "https://tvraman.github.io/emacspeak/manual/",
       "Copies may be made only \"without charge\", and the toolkit is sold: open it in a browser."),
      ("link", "DAISY Pipeline 2 documentation", "https://daisy.github.io/pipeline/",
       "The software is LGPL, but no licence for its user guide could be found.")]),
]
INDEX_BOOK, INDEX_SIGN = X.index_maker(
    PREFIX, GROUP, "Disability and accessibility references: a guide", "Disability and accessibility",
    "A guide to the disability policy reports, accessibility guides and accessibility software manuals added from "
    "the research of November 2026, with the key of each book and the sources that are links only.", INDEX_SECTIONS,
    country="International")

MAKERS = {"index": (INDEX_BOOK, INDEX_SIGN), "ncd_reports": (ncd_book, ncd_sign), "worldbank": (WB_BOOK, WB_SIGN),
          "whaikaha": (WHAIKAHA_BOOK, WHAIKAHA_SIGN), "dgs": (DGS_BOOK, DGS_SIGN), "daisy_ace": (ACE_BOOK, ACE_SIGN),
          "mathcat": (MATHCAT_BOOK, MATHCAT_SIGN), "speech_dispatcher_manual": (speechd_book, speechd_sign),
          "abc_charter_accessible_publishing": (CHARTER_BOOK, CHARTER_SIGN)}
PIECES = {"ncd_reports": lambda: list(NCD_PIECES), "worldbank": lambda: list(WORLD_BANK),
          "dgs": lambda: list(DGS_ISSUES)}
WORDS = {
    "aref-policy": lambda: NCD_KEYS + WB_KEYS,
    "aref-guides": lambda: GUIDE_KEYS,
    "aref-software": lambda: SOFTWARE_KEYS,
    "access-refs": lambda: [f"{PREFIX}:index"] + NCD_KEYS + WB_KEYS + GUIDE_KEYS + SOFTWARE_KEYS,
}
COLLECTION = K.Collection(PREFIX, GROUP, guides=GUIDES, pdfs=PDFS, makers=MAKERS, pieces=PIECES, words=WORDS)

LICENCE_LINES = {
    "aref_ncd": "www.ncd.gov: reports of the National Council on Disability, an independent US federal agency: works "
                "of the US government (17 U.S.C. 105, checked on govinfo.gov's policies page at every build). Its "
                "robots.txt names only its sitemap.",
    "aref_worldbank": "openknowledge.worldbank.org records (DSpace REST API, read 2026-11-28): dc.rights \"CC BY 3.0 "
                      "IGO\" for each report listed; the record is read again at every build and a report whose "
                      "licence is no longer CC BY is refused (several newer reports are CC BY-NC 3.0 IGO and are not "
                      "listed).",
    "aref_whaikaha": "www.whaikaha.govt.nz/copyright: \"Whaikaha - Ministry of Disabled People licences its material "
                     "for re-use under Creative Commons Attribution 4.0 International (CC BY 4.0) Licence\", "
                     "reproduced accurately, logos excluded.",
    "aref_nhs": "service-manual.nhs.uk footer: \"All content is available under the Open Government Licence v3.0, "
                "except where otherwise stated.\"",
    "aref_inclusive_design": "guide.inclusivedesign.ca footer: \"This documentation is licensed under a Creative "
                             "Commons CC BY 3.0\".",
    "aref_wipo": "www.wipo.int/en/web/terms-of-use: \"Except for some content published under more restrictive terms, "
                 "new WIPO online publications and other online content are issued under an Attribution 4.0 "
                 "International CC license (CC BY 4.0)\". Only the Charter (a PDF of May 2020, under the "
                 "Consortium's own name) is taken; the older guides are left out.",
    "aref_dgs": "dgsjournal.org/all-issues/: \"All material available for download © The Authors. This work is "
                "licensed under a Creative Commons Attribution 3.0 License\".",
    "aref_ace_mathcat": "github.com/daisy/ace LICENSE.txt: \"MIT License, Copyright (c) 2017 DAISY Consortium\"; "
                        "github.com/daisy/MathCAT LICENSE: \"MIT License, Copyright (c) 2022 NSoiffer\". Neither "
                        "repository's documentation folder has a licence of its own (checked 2026-11-28).",
    "aref_speechd": "brailcom/speechd doc/speech-dispatcher.texi: \"Permission is granted to copy, distribute and/or "
                    "modify this document under the terms of the GNU Free Documentation License, Version 1.2 or any "
                    "later version ... with no Invariant Sections\".",
    "aref_index": "The index (aref:index) is the toolkit's own facts and links, CC0.",
}

NOT_INCLUDED = [
    ("UKAAF standards and guidance (braille, UEB maths, large print, audio, accessible PDF and Office, EPUB, Easy "
     "Read)", "Each PDF says \"Not for re-sale. You may reproduce in whole or in part with acknowledgement to UKAAF.\" "
     "The toolkit is sold, so, as with Hesperian's books, they wait for UKAAF's written permission (add UKAAF to the "
     "permission letters). Index: https://www.ukaaf.org/standards/"),
    ("Emacspeak User's Manual (T. V. Raman)", "\"Permission is granted to make and distribute verbatim copies of this "
     "manual without charge\": copies may only be given away free, and the toolkit is sold (the library treats such "
     "permissions as non-commercial). Index: https://tvraman.github.io/emacspeak/manual/"),
    ("ILO publications on disability and work", "CC BY 4.0 since 3 May 2023, but the owner has not decided on them "
     "yet, and the ILO's robots.txt says ai-train=no. Index: https://www.ilo.org/topics-and-sectors/disability-and-work"),
    ("Accessible Books Consortium: Starter Kit (2016), eBook Guidelines for Self-Publishing Authors (2016), 15 Top "
     "Tips for Accessible EPUB 3", "WIPO's CC BY 4.0 covers only content published since its open access policy of "
     "November 2016; the Starter Kit and the authors' guide are dated June and January 2016, and the Top Tips are "
     "Benetech's own paper, so their licence could not be confirmed. Index: https://www.wipo.int/web/abc/publishing"),
    ("DAISY Pipeline 2 documentation", "The software is LGPL, but the pipeline repository has no licence file for "
     "its website or user guide (checked 2026-11-28), so the guide's licence could not be confirmed. Index: "
     "https://daisy.github.io/pipeline/"),
    ("World Bank disability reports under CC BY-NC 3.0 IGO (Malawi, Tanzania, Nigeria, Uzbekistan, Kyrgyz Republic, "
     "emergency preparedness and others)", "Non-commercial: the toolkit is sold, so only the CC BY reports are built. "
     "Index: https://openknowledge.worldbank.org/"),
]


def main(argv=None):
    """The command line (see the module docstring)."""
    return K.main_for(COLLECTION, __doc__, argv)


if __name__ == "__main__":
    sys.exit(main())
