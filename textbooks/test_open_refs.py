"""Self-test of the reference modules added on 2026-11-28 from the research notes on openly licensed sources
(open_refs_kit.py and the modules that use it), with MADE-UP data only: nothing is downloaded.

It checks that each module is registered once and its request words reach sources.expand_keys, each at most 256 jobs
and without duplicates, and together cover every key; that every book is in an existing library group, has a licence
the toolkit may repackage that is open or share-alike (never non-commercial or personal use: the toolkit is sold), a
licence check made at build time, a description and a notice; that no web guide, PDF or repository is listed twice
here or elsewhere in the library; that each index lists only books the library has; that the shared helpers
(sitemap lists, PDF sets, DSpace licence guard, Texinfo pages, MDX clean-up) behave on made-up input; that the
Review of Disability Studies journal leaves out articles whose record states no licence; and that every row of
NOT_INCLUDED says where to find the source.

Run it from the repository's folder:   python3 -m pytest textbooks/test_open_refs.py
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import access_refs as AR  # noqa: E402
import build_textbooks as B  # noqa: E402
import dictionary_refs as DR  # noqa: E402
import gov_refs as GR  # noqa: E402
import more_refs  # noqa: E402
import open_refs_kit as G  # noqa: E402
import open_textbooks as OT  # noqa: E402
import practical_index as X  # noqa: E402
import skills_refs as SR  # noqa: E402
import sources  # noqa: E402

# module name: (module, key prefix, theme words, the word for every book)
MODULES = {
    "access_refs": (AR, "aref", ["aref-policy", "aref-guides", "aref-software"], "access-refs"),
    "open_textbooks": (OT, "otext", ["otext-science", "otext-computing", "otext-open-books"], "open-textbooks"),
    "gov_refs": (GR, "govref", ["govref-health", "govref-science", "govref-safety", "govref-places"], "gov-refs"),
    "dictionary_refs": (DR, "lex", [], "dictionary-refs"),
    "skills_refs": (SR, "skref", ["skref-govuk", "skref-computers", "skref-electronics", "skref-hobbies"],
                    "skills-refs"),
}
SELF = [m for m, *_ in MODULES.values()]


def entries(module):
    """Every PDF and web guide entry of a module."""
    return list(module.COLLECTION.pdfs.values()) + list(module.COLLECTION.guides.values())


def test_registered_and_word_sizes():
    for name, (module, prefix, words, every) in MODULES.items():
        assert more_refs.MODULES.count(name) == 1 and module in more_refs.modules(), name
        for word in words + [every]:
            keys = sources.expand_keys([word])
            assert keys == module.COLLECTION.expand_keys([word]), word
            assert keys and len(keys) == len(set(keys)) <= 256, word
            assert all(k.startswith(prefix + ":") for k in keys), word
        assert set(sources.expand_keys([every])) == set(module.COLLECTION.own_keys()), name
        if words:
            themed = set().union(*(sources.expand_keys([w]) for w in words))
            assert themed | {f"{prefix}:index"} == set(module.COLLECTION.own_keys()), name
        assert set(module.LICENCE_LINES) <= set(sources.LICENCE_LINES)
        for row in module.NOT_INCLUDED:
            assert row in sources.NOT_INCLUDED
        assert more_refs.module_for(f"{prefix}:index") is module


def test_groups_exist_and_licences_are_open():
    for module in SELF:
        assert module.COLLECTION.group in sources.GROUPS
        for e in entries(module):
            assert e["group"] in sources.GROUPS, e["name"]
            assert e["description"] and e["notice"] and e["title"] and e["subject"], e["name"]
            kind = B.licence_kind(B.licence_short(e["licence"]))
            assert kind in ("open", "share-alike"), e["name"]
            assert not e.get("personal_use"), e["name"]
            assert e["licence_text"] and (e.get("licence_page") or e.get("page")), e["name"]
    assert sources.ALLOWED["MIT"] == "open"


def test_maker_specs_are_open():
    for spec in (AR.ACE_SPEC, AR.MATHCAT_SPEC, AR.DGS_SPEC, AR.WHAIKAHA_ENTRY, OT.SOCRATIC_SPEC, OT.NIST_SPEC,
                 OT.OSSU_SPEC, OT.FPB_SPEC, OT.EXERCISM_SPEC, OT.NWE_ENTRY, OT.TURING_ENTRY, GR.HSE_ENTRY,
                 AR.CHARTER_SPEC, SR.SYSTEM76_SPEC, SR.COMMAND_LINE_SPEC, SR.ARDUINO_SPEC, SR.DIREWOLF_SPEC,
                 SR.FREESEWING_SPEC):
        assert spec["group"] in sources.GROUPS
        assert B.licence_kind(B.licence_short(spec["licence"])) in ("open", "share-alike"), spec["name"]
        assert spec["description"] and spec["notice"]
        assert spec.get("licence_text"), spec["name"]


def test_no_duplicates_in_the_library():
    ours = {"pdf": [], "source": []}
    for module in SELF:
        for e in entries(module):
            if e.get("pdf"):
                ours["pdf"].append(e["pdf"])
            elif e.get("source"):
                ours["source"].append(e["source"])
    for group in ours.values():
        assert len(group) == len(set(group))
    pdfs, starts = set(), set()
    for m in more_refs.modules():
        if m in SELF:
            continue
        for e in entries(m):
            pdfs.add(e.get("pdf"))
            starts.add(e.get("source"))
    for e in sources.PDF_DOCS:
        pdfs.add(e.get("pdf"))
    assert not set(ours["pdf"]) & pdfs
    assert not set(ours["source"]) & starts
    # NCD: parenting.py links one report; it is linked, not a book of its own there
    assert not any("ncd.gov" in (e.get("source") or "") for m in more_refs.modules() if m not in SELF
                   for e in entries(m))


def test_index_books(monkeypatch):
    monkeypatch.setattr(B, "fetch", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no fetch")))
    for module, prefix, _words, _every in MODULES.values():
        left_out = []
        book = module.INDEX_BOOK("index", "/nonexistent", None, left_out)
        assert book.licence == "CC0 1.0" and book.name == f"{prefix}_index"
        assert len(book.pages) == len(module.INDEX_SECTIONS)
        assert left_out == [], left_out
        for _part, intro, rows in module.INDEX_SECTIONS:
            assert intro
            for kind, what, words, *more in rows:
                assert kind in ("key", "word", "manuals", "link"), what
                if kind == "key":
                    assert X.key_exists(what), what
                if kind == "word":
                    assert sources.expand_keys([what]) != [what] or what.startswith("directory-all:"), what
                if kind == "link":
                    assert words.startswith("https://") and more and more[0], what
        listed = {what for _p, _i, rows in module.INDEX_SECTIONS for kind, what, *_r in rows if kind == "key"}
        assert set(module.COLLECTION.own_keys()) - {f"{prefix}:index"} <= listed


def test_not_included_rows_say_where():
    for module in SELF:
        assert module.NOT_INCLUDED
        for title, reason in module.NOT_INCLUDED:
            assert title and reason and "Index: https://" in reason, title


# ====================================================================== the shared helpers

def test_sitemap_urls_follow_an_index(monkeypatch):
    pages = {
        "https://made-up.example/sitemap.xml": "<sitemapindex><sitemap><loc>https://made-up.example/sitemap.xml/"
                                               "sitemap/Pages/1</loc></sitemap></sitemapindex>",
        "https://made-up.example/sitemap.xml/sitemap/Pages/1": "<urlset><url><loc>https://made-up.example/a</loc></url>"
                                                               "<url><loc>https://made-up.example/b&amp;c</loc></url>"
                                                               "</urlset>",
    }
    monkeypatch.setattr(B, "fetch", lambda url, cache=None, **k: pages[url])
    monkeypatch.setattr(G.K, "readable", lambda url, cache=None: True)
    assert G.sitemap_urls("https://made-up.example/sitemap.xml") == ["https://made-up.example/a",
                                                                     "https://made-up.example/b&c"]


def test_listed_maker_pieces(monkeypatch):
    entry = dict(G.K.WEB, name="made_up", title="Made up", pages=r"^https://x\.example/report/[a-z-]+/$")
    monkeypatch.setattr(G, "sitemap_urls", lambda s, cache=None: ["https://x.example/report/apple/",
                                                                  "https://x.example/report/zebra/",
                                                                  "https://x.example/news/one/"])
    seen = {}

    def fake_guide(spec, cache=None, left_out=None, limit=None):
        seen["urls"] = spec["urls"]
        return B.Book(name="x", title=spec["title"], subject="s", level="reference", group="disability",
                      publisher="p", country="c", licence="CC BY 4.0", licence_url="u", source="s")
    import directory_sources as D
    monkeypatch.setattr(D, "guide_book", fake_guide)
    make, _sign = G.listed_maker("aref", entry, "https://x.example/sitemap.xml", pieces={"a-m": r"/report/[a-m]"})
    book = make("made_up:a-m", "/nonexistent")
    assert seen["urls"] == ["https://x.example/report/apple/"]
    assert book.name == "aref_made_up_a_m" and book.title == "Made up: A-M"


def test_pdf_set_plan(monkeypatch):
    monkeypatch.setattr(G, "pdf_links", lambda page, pattern, cache=None: [page + "1.pdf", page + "2.pdf"])
    _make, sign = G.pdf_set_maker("aref", AR.DGS_SPEC, pieces={"vol-1": ["https://dgsjournal.org/vol-1/"]})
    assert sign("dgs:vol-1") == sign("dgs:vol-1")
    for slug in AR.DGS_ISSUES:
        assert AR.DGS_SPEC["piece_titles"][slug].startswith("Volume ")
    assert AR.DGS_SPEC["piece_titles"]["vol-8-no-1-2"] == "Volume 8, number 1 and 2"


def test_dspace_maker_refuses_non_commercial(monkeypatch):
    make, _sign = G.dspace_maker("aref", "https://made-up.example", {"1": ("10986/1", "A report")}, "s", "b")

    def fake(entry, work, cache=None, left_out=None):
        return B.Book(name=entry[2], title=entry[3], subject="s", level="reference", group="disability",
                      publisher="p", country="c", licence=licence[0], licence_url="u", source="s")
    licence = ["CC BY-NC 3.0 IGO"]
    monkeypatch.setattr(B, "dspace_book", fake)
    left_out = []
    assert make("worldbank:1", "/nonexistent", None, left_out) is None
    assert "not an open one" in left_out[0]["reason"]
    licence[0] = "CC BY 3.0 IGO"
    assert make("worldbank:1", "/nonexistent").name == "aref_worldbank_1"
    assert make("worldbank:9", "/nonexistent", None, []) is None


def test_world_bank_list():
    assert len(AR.WORLD_BANK) == len({h for h, _t in AR.WORLD_BANK.values()})
    for number, (handle, title) in AR.WORLD_BANK.items():
        assert handle == f"10986/{number}" and title
    assert "42608" not in AR.WORLD_BANK          # Tanzania: CC BY-NC, so not listed


def test_texinfo_pages():
    texi = ("\\input texinfo\n@setfilename x.info\n@node Top\n@top X\n@menu\n* One::\n@end menu\n"
            "@chapter Introduction\n@cindex intro\nSpeech @code{server} for @emph{you}.\n\n@section Setup\n"
            "@example\nspd-say hello @@ there\n@end example\n@itemize\n@item first\n@end itemize\n"
            "@chapter Usage\nSee @ref{Setup}. Mail @email{a@@b.example}.\n@bye\n")
    pages = G.texinfo_pages(texi)
    assert [t for t, _b in pages] == ["Introduction", "Usage"]
    first = pages[0][1]
    assert "<p>Speech server for you.</p>" in first and "<h2>Setup</h2>" in first
    assert "<pre>spd-say hello @ there\n</pre>" in first and "<li>first</li>" in first
    assert "cindex" not in first and "menu" not in first
    assert "see Setup" in pages[1][1] and "a@b.example" in pages[1][1]


def test_mdx_and_repo_files(tmp_path):
    assert G.strip_mdx("import X from 'y'\n# Title\n<Note>Keep these words</Note>\n").strip().splitlines() == \
        ["# Title", "Keep these words"]
    (tmp_path / "docs" / "guide").mkdir(parents=True)
    (tmp_path / "docs" / "guide" / "b.md").write_text("# B")
    (tmp_path / "docs" / "a.md").write_text("# A")
    (tmp_path / "docs" / "skip.png").write_text("x")
    found = [(p, os.path.basename(f)) for p, f in G.repo_files(str(tmp_path), ["docs"], (".md",))]
    assert found == [("Docs", "a.md"), ("Guide", "b.md")]


def test_rds_journal_needs_a_stated_licence(monkeypatch):
    import directory_pubs as DP
    spec = DP.SOURCES["rds"]
    assert spec["licence_required"] and spec["driver"] == "dir_ojs" and spec["group"] == "journals"
    assert "rds" in DP.ALL_PIECES and "directory-all:rds" in AR.INDEX_SECTIONS[0][2][-3][1]
    records = [{"meta": {"date": ["2014-12-29"], "rights": ["Copyright (c) 2014 The Review"], "title": ["Old"],
                         "identifier": ["https://www.rdsjournal.org/index.php/journal/article/view/7"]},
                "datestamp": "2014-12-29"}]
    monkeypatch.setattr(DP, "oai_records", lambda base, params, cache=None: records)
    left_out = []
    assert DP.ojs_items(spec, "2014", None, left_out, None) == []
    assert "1 articles have another licence" in left_out[0]["reason"]


def test_open_textbooks_details():
    # Crowell's books: each checked on his site and in its own PDF; his Light and Matter series is in cat:otl
    for e in OT.PHYSICS_PDFS:
        assert e["pdf_licence_text"] and e["licence_page"].startswith("https://www.lightandmatter.com")
        assert e.get("archive") or e["pdf"].startswith("https://www.lightandmatter.com/")
    assert not any("lm_" in (e.get("archive") or "") for e in OT.PHYSICS_PDFS)
    # African Minds: a newer book's chapters share its DOI; an older book is its first PDF only (later ones are reviews)
    links = ["https://books.africanminds.co.za/10.47622/9780639891453_intro.pdf",
             "https://books.africanminds.co.za/10.47622/9780639891453_1.pdf",
             "https://books.africanminds.co.za/10.47622/9999999999999_1.pdf"]
    assert OT.am_pdfs(links) == links[:2]
    old = ["http://www.africanminds.co.za/wp-content/uploads/2015/11/Book-WEB.pdf",
           "http://www.africanminds.co.za/wp-content/uploads/2016/03/Review.pdf"]
    assert OT.am_pdfs(old) == old[:1] and OT.am_pdfs([]) == []
    assert re.search(OT.AM_FRONT_NOT, "Creative Commons Attribution-NonCommercial 4.0")
    assert re.search(OT.AM_FRONT_OK, "licensed under a Creative Commons Attribution 4.0 International License")
    # Carpentries: one book per lesson, every page under the lesson's own address
    assert len(OT.CARPENTRY_GUIDES) == len(OT.CARPENTRIES)
    for e in OT.CARPENTRY_GUIDES:
        assert re.match(e["pages"], e["source"] + "01-intro.html") and not re.match(e["pages"], e["source"] +
                                                                                    "instructor/01-intro.html")
    # MacTutor: biographies, not the letter pages nor the Extras pages it does not own
    bio = OT.COLLECTION.guides["mactutor_biographies_e"]
    assert re.match(bio["pages"], "https://mathshistory.st-andrews.ac.uk/Biographies/Euler/")
    assert not re.match(bio["pages"], "https://mathshistory.st-andrews.ac.uk/Biographies/letter-e/")
    assert not re.match(bio["pages"], "https://mathshistory.st-andrews.ac.uk/Extras/Euler/")
    # New World Encyclopedia: articles only, one book per letter
    nwe = OT.NWE_ENTRY["pages"]
    assert re.match(nwe, "https://www.newworldencyclopedia.org/entry/Albert_Einstein")
    assert not re.match(nwe, "https://www.newworldencyclopedia.org/entry/Special:Random")
    assert re.search(OT.NWE_PIECES["a"], "/entry/Albert_Einstein") and re.search(OT.NWE_PIECES["other"], "/entry/1066")


def test_turing_way_addresses(monkeypatch):
    monkeypatch.setattr(G, "sitemap_urls", lambda s, cache=None: ["http://localhost:3000",
                                                                  "http://localhost:3000/foreword/background"])
    _make, sign = OT.TURING_BOOK, OT.TURING_SIGN
    import directory_sources as D
    seen = {}

    def fake_guide(spec, cache=None, left_out=None, limit=None):
        seen["urls"] = spec["urls"]
        return None
    monkeypatch.setattr(D, "guide_book", fake_guide)
    OT.TURING_BOOK("the_turing_way", "/nonexistent")
    assert seen["urls"] == ["https://book.the-turing-way.org/foreword/background"]


def test_docx_html_and_maker(monkeypatch):
    import io
    import zipfile
    w = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    doc = (f'<w:document {w}><w:body>'
           '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>The Charter</w:t></w:r></w:p>'
           '<w:p><w:r><w:t>Publishers </w:t></w:r><w:r><w:t>agree.</w:t></w:r></w:p>'
           '<w:p><w:pPr><w:numPr/></w:pPr><w:r><w:t>First point</w:t></w:r></w:p>'
           '<w:tbl><w:tr><w:tc><w:p><w:r><w:t>A</w:t></w:r></w:p></w:tc></w:tr></w:tbl>'
           '</w:body></w:document>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", doc)
    data = buf.getvalue()
    out = G.docx_html(data)
    assert out == ("<h2>The Charter</h2><p>Publishers agree.</p><ul><li>First point</li></ul>"
                   "<table><tr><td>A</td></tr></table>")
    monkeypatch.setattr(G, "licence_still_stated", lambda page, rule, cache=None: True)
    monkeypatch.setattr(G.K, "readable", lambda url, cache=None: True)
    monkeypatch.setattr(B, "fetch", lambda url, cache=None, binary=False, **k: data)
    book = AR.CHARTER_BOOK("abc_charter_accessible_publishing", "/nonexistent")
    assert [p.title for p in book.pages] == ["The Charter"]
    kinds = [o["kind"] for o in book.originals]
    assert kinds[0] == "docx" and "pdf" in kinds and book.originals[0]["sha256"]     # the Word file first


def test_gov_refs_details(tmp_path):
    import gzip
    xml = ("<DescriptorRecordSet><DescriptorRecord><DescriptorUI>D1</DescriptorUI><DescriptorName><String>Made-up "
           "Fever</String></DescriptorName><TreeNumberList><TreeNumber>C01.1</TreeNumber></TreeNumberList>"
           "<SeeRelatedList><SeeRelatedDescriptor><DescriptorReferredTo><DescriptorName><String>Made-up Chill</String>"
           "</DescriptorName></DescriptorReferredTo></SeeRelatedDescriptor></SeeRelatedList><ConceptList>"
           "<Concept PreferredConceptYN=\"Y\"><ScopeNote>A made-up rise in heat. </ScopeNote><TermList><Term>"
           "<String>Made-up Fever</String></Term><Term><String>Pretend Pyrexia</String></Term></TermList></Concept>"
           "</ConceptList></DescriptorRecord></DescriptorRecordSet>")
    path = tmp_path / "desc.gz"
    path.write_bytes(gzip.compress(xml.encode()))
    (name, rec), = GR.mesh_records(str(path))
    assert name == "Made-up Fever" and rec["notes"] == ["A made-up rise in heat."]
    assert rec["terms"] == ["Pretend Pyrexia"] and rec["see"] == ["Made-up Chill"] and rec["trees"] == ["C01.1"]
    page = GR.mesh_entry_html(name, rec, {"Made-up Chill": ("words-made", "w-Made-up-Chill")})
    assert 'href="words-made#w-Made-up-Chill"' in page and "Tree numbers: C01.1" in page
    rows = [{"NAME1": "Made Hill", "NAME2": "", "TYPE": "landform", "LOCAL_TYPE": "Hill Or Mountain",
             "POPULATED_PLACE": "Madeton", "DISTRICT_BOROUGH": "", "POSTCODE_DISTRICT": "MT1",
             "GEOMETRY_X": "100", "GEOMETRY_Y": "200"}]
    assert "Made Hill: near Madeton; postcode district MT1; grid position 100 E, 200 N" in GR.os_page_html(rows)
    assert GR.OS_KEEP == {"populatedPlace", "landform", "hydrography", "other"}
    assert re.match(GR.HSE_ENTRY["pages"], "https://www.hse.gov.uk/coshh/basics/") and \
        not re.match(GR.HSE_ENTRY["pages"], "https://www.hse.gov.uk/news/2026.htm")
    assert GR.MYHF_NOTICE.startswith("Content source: MyHealthfinder, https://odphp.health.gov/myhealthfinder")
    # the sources that keep programs out are links only, never books
    built = " ".join(str(e) for e in GR.COLLECTION.guides.values())
    for host in ("ninds.nih.gov", "nibib.nih.gov", "spc.noaa.gov", "research.fs.usda.gov", "rarediseases"):
        assert host not in built


def test_dictionary_parsers():
    table = DR.gcide_entities("204 132  84 <aum/    auml      \\\"a            ä   ae    a umlaut\n"
                              "221 145  91 <ae/     aelig     \\ae            æ   ae    ligature ae\n")
    assert table == {"aum": "ä", "ae": "æ"}
    text = ("<p><ent>Made</ent><br/\n<hw>Made</hw>, <pos>a.</pos> <def>Not real; <ae/ther.</def><br/\n"
            "[<source>1913 Webster</source>]</p>\n<p><note><hand/ A note.</note></p>\n"
            "<p><ent>Zed</ent><br/\n<def>The letter <aum/ <omac/.</def></p>")
    entries = DR.gcide_entries([text], table)
    assert entries == {"Made": ["Made, a. Not real; æther.", "☞ A note."], "Zed": ["The letter ä ō."]}
    roget = ("CLASS I\nWORDS EXPRESSING ABSTRACT RELATIONS\n\nSECTION I.\nEXISTENCE\n\n1. Existence — N. existence,\n"
             "being.\n     reality, actuality.\nV. exist, be.\n\n2. Inexistence — N. inexistence.\n")
    heads = DR.roget_headings(roget)
    assert [(h[2], h[3]) for h in heads] == [("1", "Existence"), ("2", "Inexistence")]
    assert heads[0][0] == "Class I: Words expressing abstract relations" and heads[0][1] == "Section I: Existence"
    assert heads[0][4] == ["N. existence, being.", "reality, actuality.", "V. exist, be."]
    assert DR.moby_entries("alpha,beta,gamma\nlone\nbeta,alpha\n") == {"alpha": ["beta", "gamma"], "beta": ["alpha"]}
    assert DR.gutenberg_text.__doc__


def test_skills_details(tmp_path):
    # GOV.UK: a guide's parts, or an answer's body
    guide = {"details": {"parts": [{"title": "Overview", "body": "<p>Made up.</p>"}]}}
    assert SR.govuk_page_html(guide) == "<h2>Overview</h2><p>Made up.</p>"
    assert SR.govuk_page_html({"details": {"body": "<p>Answer.</p>"}}) == "<p>Answer.</p>"
    paths = ["/apply-made-up", "/zebra-licence", "/0800-numbers"]
    for piece, (kind, rule) in SR.GOVUK_PIECES.items():
        assert kind in ("guide", "answer") and piece.startswith(kind[:5])
    covered = {p for p in paths for _k, rule in SR.GOVUK_PIECES.values() if re.search(rule, p)}
    assert covered == set(paths)
    # Lichess: puzzles of a theme by rating band, the most played first, read from a zstandard CSV
    import zstandard
    rows = ("PuzzleId,FEN,Moves,Rating,RatingDeviation,Popularity,NbPlays,Themes,GameUrl,OpeningTags\n"
            "a1,8/8/8/8/8/8/8/K6k w - - 0 1,a1a2 h1h2,1250,80,90,10,fork short,u,\n"
            "a2,8/8/8/8/8/8/8/K6k b - - 0 1,h1h2 a1a2 h2h3,1290,80,90,99,fork,u,\n"
            "a3,8/8/8/8/8/8/8/K6k w - - 0 1,a1b1 h1g1,1700,80,90,5,pin,u,\n")
    path = tmp_path / "p.csv.zst"
    path.write_bytes(zstandard.ZstdCompressor().compress(rows.encode()))
    got = SR.puzzle_rows(str(path), "fork")
    assert [(b, r["PuzzleId"]) for b, r in got] == [(1200, "a2"), (1200, "a1")]
    page = SR.puzzle_html(got[0][1])
    assert "Black plays h1h2" in page and "Solution (find it first): a1a2 h2h3" in page
    # the Kiwix libraries are labelled, not rebuilt; the new Stack Exchange sites are reference only
    import stack_exchange as SE
    assert set(SR.KIWIX_LABELS) <= set(more_refs.kiwix_labels())
    assert "puzzling.stackexchange.com_en_all" in SE.KIWIX_REFERENCE_ONLY
    assert len(SE.SITES) == len({s["kiwix"] for s in SE.SITES})
    # SparkFun is read from each tutorial's single-page view; KiCad and the Carpentries check each page's line
    sparkfun = SR.COLLECTION.guides["sparkfun_tutorials"]
    assert re.sub(*sparkfun["fetch_as"], "https://learn.sparkfun.com/tutorials/x") == \
        "https://learn.sparkfun.com/tutorials/x/all"
    assert SR.COLLECTION.guides["kicad_manuals"]["page_mark"]
    assert SR.COLLECTION.guides["tails_documentation"]["group"] == "privacy"
