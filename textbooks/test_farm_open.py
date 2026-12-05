"""Self-test of the openly licensed farming, beekeeping and fish-farming collections (farm_open.py), with MADE-UP
records only: nothing is downloaded.

It checks that the module is registered once and its request words give its keys (and that a chunk word never asks
for more than one workflow run's jobs); that only CC BY, CC BY-SA and CC0 CGSpace licences are accepted (never
NonCommercial, NoDerivatives or "all rights reserved"); that a CGSpace record whose licence has changed is refused at
build time; that an old seed catalogue dated 1931 or later is refused and an older one becomes a page with its
address; that an Alberta fact sheet whose page no longer states the Open Government Licence - Alberta is left out;
and that every source not built says why, with its address.

Run it from the repository's folder:   python3 -m pytest textbooks/test_farm_open.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_textbooks as B  # noqa: E402
import directory_sources as D  # noqa: E402
import farm_open as F  # noqa: E402
import more_refs  # noqa: E402
import sources  # noqa: E402

# A made-up snapshot: two CGSpace items, one CIP item, three Alberta publications and three seed catalogues.
FAKE = {
    "cgspace": [{"uuid": "00000000-0000-0000-0000-000000000001", "handle": "10568/1", "title": "Pond fish farming "
                 "made simple", "kind": "Manual", "rights": "CC-BY-4.0", "issued": "2020", "publisher": "Example"},
                {"uuid": "00000000-0000-0000-0000-000000000002", "handle": "10568/2", "title": "Goat keeping",
                 "kind": "Training Material", "rights": "CC-BY-SA-4.0", "issued": "2019", "publisher": "Example"}],
    "cip": [{"uuid": "00000000-0000-0000-0000-000000000003", "handle": "10568/3", "title": "Sweet potato seed",
             "kind": "Manual", "rights": "CC-BY-4.0", "issued": "2018", "publisher": "International Potato Center"}],
    "alberta": [{"slug": "made-up-fact-sheet", "title": "Made-up fact sheet", "kind": "Fact Sheet", "ministry": "x"},
                {"slug": "another-fact-sheet", "title": "Another fact sheet", "kind": "Fact Sheet", "ministry": "x"},
                {"slug": "made-up-guide", "title": "Made-up guide", "kind": "Guide", "ministry": "x"}],
    "seeds": [{"identifier": "madeupcat1905", "title": "Example Seed Company catalogue", "date": "1905",
               "downloads": 9},
              {"identifier": "madeupcat1935", "title": "Later catalogue", "date": "1935", "downloads": 8}],
}


def fake_snapshot(monkeypatch):
    """Use the made-up snapshot."""
    monkeypatch.setattr(F, "snapshot", lambda: FAKE)


def test_registered():
    assert F in more_refs.modules() and more_refs.MODULES.count("farm_open") == 1
    assert sources.expand_keys(["farm-bees"]) == ["farm:beeaware"]
    for _title, reason in F.NOT_INCLUDED:
        assert "Index: https://" in reason
    assert "farm:beeaware" in F.COLLECTION.own_keys()
    for word, keys in F.WORDS.items():
        if word[-1].isdigit():
            assert len(keys()) <= F.CHUNK <= 256


def test_keys_from_snapshot(monkeypatch):
    fake_snapshot(monkeypatch)
    assert F.cgspace_keys() == ["farm:cgspace:10568-1", "farm:cgspace:10568-2"]
    assert F.cip_keys() == ["farm:cip:10568-3"]
    assert F.seed_keys() == ["farm:seeds:1"]
    assert F.alberta_keys()[0] == "farm:alberta_factsheets:1"
    assert F.alberta_keys()[1:] == ["farm:alberta_made_up_guide"]
    pdf = F.alberta_pdfs()[0]
    assert pdf["licence"] == "OGL-Alberta" and pdf["licence_page"] == "https://open.alberta.ca/publications/made-up-guide"
    assert F.all_keys()[0] == "farm:beeaware" and len(F.all_keys()) == 7


def test_only_open_cgspace_licences():
    assert F.cg_licence("CC-BY-4.0") == ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/")
    assert F.cg_licence("CC-BY-SA-4.0")[0] == "CC BY-SA 4.0"
    assert F.cg_licence("CC-BY-3.0-IGO")[0] == "CC BY 3.0 IGO"
    assert F.cg_licence("CC0-1.0")[0].startswith("CC0")
    for bad in ("CC-BY-NC-4.0", "CC-BY-NC-SA-4.0", "CC-BY-ND-4.0", "CC-BY-NC-ND", "Copyrighted; all rights reserved",
                "Other", ""):
        assert F.cg_licence(bad) == ("", ""), bad
    assert B.licence_kind(F.cg_licence("CC-BY-SA-4.0")[0]) == "share-alike"


def test_changed_cgspace_licence_refused(monkeypatch, tmp_path):
    fake_snapshot(monkeypatch)
    record = {"uuid": FAKE["cgspace"][0]["uuid"], "lastModified": "2026-01-01",
              "metadata": {"dcterms.license": [{"value": "CC-BY-NC-4.0"}],
                           "dcterms.accessRights": [{"value": "Open Access"}]}}
    monkeypatch.setattr(D, "readable", lambda url, cache=None: True)
    monkeypatch.setattr(B, "fetch", lambda url, cache=None, binary=False: json.dumps(record))
    left = []
    assert F.CGSPACE_BOOK("cgspace:10568-1", str(tmp_path), None, left) is None
    assert "CC-BY-NC-4.0" in left[0]["reason"] and "sold" in left[0]["reason"]


def test_seed_catalogue_dates(monkeypatch, tmp_path):
    fake_snapshot(monkeypatch)
    answers = {
        "https://archive.org/metadata/madeupcat1905": json.dumps(
            {"metadata": {"date": "1905", "publisher": "Example Seed Company"},
             "files": [{"name": "madeupcat1905_djvu.txt"}]}),
        "https://archive.org/download/madeupcat1905/madeupcat1905_djvu.txt":
            "Early Example Tomato. A fine red tomato, ripening early, very productive.\n\n" * 5,
        "https://archive.org/metadata/madeupcat1935": json.dumps(
            {"metadata": {"date": "1935"}, "files": [{"name": "madeupcat1935_djvu.txt"}]}),
    }
    monkeypatch.setattr(D, "ai_refused", lambda url, cache=None: False)
    monkeypatch.setattr(B, "fetch", lambda url, cache=None, binary=False: answers[url])
    left = []
    book = F.seeds_book("seeds:1", str(tmp_path), None, left)
    assert [p.title for p in book.pages] == ["Example Seed Company catalogue (1905)"]
    assert "Early Example Tomato" in book.pages[0].body and "archive.org/details/madeupcat1905" in book.pages[0].body
    assert book.licence == "Public domain (published before 1931)" and book.group == "garden"
    assert any("before 1931" in x["reason"] and x["title"] == "Later catalogue" for x in left)


def test_alberta_page_without_licence_left_out(monkeypatch, tmp_path):
    fake_snapshot(monkeypatch)
    monkeypatch.setattr(D, "ai_refused", lambda url, cache=None: False)
    monkeypatch.setattr(B, "allowed_by_robots", lambda url, cache=None: True)
    monkeypatch.setattr(B, "fetch", lambda url, cache=None, binary=False:
                        "<html><body><h1>Made-up</h1><p>Licence Alberta King's Printer Terms of Use</p></body></html>")
    left = []
    book = F.alberta_facts_book("alberta_factsheets:1", str(tmp_path), None, left)
    assert book.pages == [] and len(left) == 2
    assert all("Open Government Licence - Alberta" in x["reason"] for x in left)
