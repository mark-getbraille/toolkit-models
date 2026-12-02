"""Self-test of the books made from official data files and copies (data_books.py), with MADE-UP data only for the
FDA and USDA files: nothing is downloaded.

It checks that the module is registered once and its request word gives its four keys; that every number of the
"Emergency radio frequencies" book matches the rules it cites (the expected values are typed here a second time from
47 CFR parts 80, 87, 95 and 97, weather.gov/nwr and CISA's AUXFOG, so a slip in the data file fails the test); that
the radio book is built from the data file with its sources; that the Orange Book is grouped by active ingredient
with its products, patents and trade-name redirects; that the PLANTS checklist becomes one page per genus with
synonyms, hybrids and the common-name index; that the canning guide is split at its own Guide title pages; that a
changed FDA policy stops the build; and that what was left out says why, with its address.

Run it from the repository's folder:   python3 -m pytest textbooks/test_data_books.py
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_textbooks as B  # noqa: E402
import data_books as D  # noqa: E402
import more_refs  # noqa: E402
import refs_kit as K  # noqa: E402
import sources  # noqa: E402


def table(key):
    """The rows of the radio data file's table with this key."""
    for s in D.radio_data()["sections"]:
        for t in s.get("tables", []):
            if t["key"] == key:
                return t["rows"]
    raise KeyError(key)


def test_registered():
    assert D in more_refs.modules() and more_refs.MODULES.count("data_books") == 1
    assert sources.expand_keys(["data-books"]) == D.KEYS
    assert sorted(D.COLLECTION.own_keys()) == sorted(D.KEYS)
    for _title, reason in D.NOT_INCLUDED:
        assert "Index: https://" in reason


# ---------------------------------------------------------------------- the radio numbers, typed a second time

def test_noaa_weather_radio():
    # weather.gov/nwr: "these seven frequencies (MHz): 162.400 162.425 162.450 162.475 162.500 162.525 162.550"
    assert [r[0] for r in table("noaa_weather_radio")] == ["162.400", "162.425", "162.450", "162.475", "162.500",
                                                           "162.525", "162.550"]


def test_frs():
    # 47 CFR 95.563 and 95.567 (0.5 W ERP on 8 to 14, 2 W on the others)
    expected = {1: "462.5625", 2: "462.5875", 3: "462.6125", 4: "462.6375", 5: "462.6625", 6: "462.6875",
                7: "462.7125", 8: "467.5625", 9: "467.5875", 10: "467.6125", 11: "467.6375", 12: "467.6625",
                13: "467.6875", 14: "467.7125", 15: "462.5500", 16: "462.5750", 17: "462.6000", 18: "462.6250",
                19: "462.6500", 20: "462.6750", 21: "462.7000", 22: "462.7250"}
    rows = table("frs")
    assert {int(c): f for c, f, _p in rows} == expected and len(rows) == 22
    assert all(p == ("0.5" if 8 <= int(c) <= 14 else "2") for c, _f, p in rows)


def test_gmrs():
    # 47 CFR 95.1763 and 95.1767
    rows = {r[0]: r for r in table("gmrs")}
    freqs = {k: r[1].split(", ") for k, r in rows.items()}
    assert freqs["462 MHz main channels (8)"] == [f"462.{x}" for x in ("5500", "5750", "6000", "6250", "6500",
                                                                         "6750", "7000", "7250")]
    assert freqs["467 MHz main channels (8)"] == [f"467.{x}" for x in ("5500", "5750", "6000", "6250", "6500",
                                                                         "6750", "7000", "7250")]
    assert freqs["462 MHz interstitial channels (7)"] == [f"462.{x}" for x in ("5625", "5875", "6125", "6375",
                                                                                 "6625", "6875", "7125")]
    assert freqs["467 MHz interstitial channels (7)"] == [f"467.{x}" for x in ("5625", "5875", "6125", "6375",
                                                                                 "6625", "6875", "7125")]
    assert rows["462 MHz main channels (8)"][3].startswith("50 watts")
    assert rows["462 MHz interstitial channels (7)"][3] == "5 watts ERP"
    assert rows["467 MHz interstitial channels (7)"][3] == "0.5 watt ERP"
    assert sum(len(v) for v in freqs.values()) == 30
    # every FRS frequency is a GMRS frequency too (47 CFR 95.563: shared)
    assert {r[1] for r in table("frs")} <= {f for v in freqs.values() for f in v}


def test_murs_and_cb():
    # 47 CFR 95.2763 and 95.2773
    assert [(r[1], r[2]) for r in table("murs")] == [("151.820", "11.25 kHz"), ("151.880", "11.25 kHz"),
                                                     ("151.940", "11.25 kHz"), ("154.570", "20 kHz"),
                                                     ("154.600", "20 kHz")]
    # 47 CFR 95.963 (channel 23 is out of order) and 95.931 (channel 9)
    cb = ["26.965", "26.975", "26.985", "27.005", "27.015", "27.025", "27.035", "27.055", "27.065", "27.075",
          "27.085", "27.105", "27.115", "27.125", "27.135", "27.155", "27.165", "27.175", "27.185", "27.205",
          "27.215", "27.225", "27.255", "27.235", "27.245", "27.265", "27.275", "27.285", "27.295", "27.305",
          "27.315", "27.325", "27.335", "27.345", "27.355", "27.365", "27.375", "27.385", "27.395", "27.405"]
    assert [(int(c), f) for c, f in table("cb")] == list(enumerate(cb, 1))
    key = {r[0]: r for r in table("cb_key")}
    assert key["9"][1] == "27.065" and "ONLY" in key["9"][2] and "95.931" in key["9"][2]
    assert key["19"][1] == "27.185" and "not a rule" in key["19"][2]


def test_marine_amateur_aviation():
    # 47 CFR 80.373(f), 80.310 and 80.1011
    marine = {r[0]: r[1] for r in table("marine")}
    assert marine == {"16": "156.800", "9": "156.450", "22A": "157.100", "13": "156.650", "70": "156.525"}
    # AUXFOG appendix C calling frequencies; each inside its band of 47 CFR 97.301 (Region 2)
    bands = {"10 m": (28.0, 29.7), "6 m": (50.0, 54.0), "2 m": (144.0, 148.0), "1.25 m": (222.0, 225.0),
             "70 cm": (420.0, 450.0)}
    calling = {(r[0], r[1]) for r in table("ham_calling")}
    assert {("2 m", "146.520"), ("70 cm", "446.000"), ("6 m", "52.525"), ("10 m", "29.600"),
            ("1.25 m", "223.500")} <= calling
    assert all(bands[b][0] <= float(f) <= bands[b][1] for b, f in calling)
    hf = {r[1] for r in table("ham_hf_emergency")}
    assert {"14300", "18160", "21360", "3750", "3985", "7240"} <= hf
    # 47 CFR 97.303(h): carrier 1.5 kHz below each center
    sixty = [(float(a), float(b)) for _n, a, b in table("ham_60m")]
    assert [b for _a, b in sixty] == [5332.0, 5348.0, 5358.5, 5373.0, 5405.0]
    assert all(abs(b - a - 1.5) < 1e-9 for a, b in sixty)
    # 47 CFR 87.173(b) and 95.2963
    aviation = [r[0] for r in table("aviation")]
    assert aviation == ["121.500 MHz", "243.000 MHz", "406.0 to 406.1 MHz"]


def test_every_section_names_sources_and_rules():
    data = D.radio_data()
    for s in data["sections"]:
        assert s["sources"] and all(k in data["sources"] for k in s["sources"])
    words = " ".join(" ".join(s.get("notes", [])) + s.get("intro", "") for s in data["sections"])
    for rule in ("95.305", "95.1705", "97.5", "97.403", "97.405", "80.13(c)", "95.2905", "95.931"):
        assert rule in words


def test_radio_book():
    book = D.radio_book("emergency_radio_frequencies", "/tmp/none")
    assert book.licence == K.CC0 and book.group == "radio" and "911" in book.notice
    titles = [p.title for p in book.pages]
    assert titles[0] == "Start here: who may transmit on what" and titles[-1] == "Sources and when they were checked"
    cb = next(p for p in book.pages if p.path == "cb")
    assert "<td>9</td><td>27.065</td>" in cb.body and "<h2>Sources</h2>" in cb.body
    assert D.radio_sign("x") == D.radio_sign("x")


# ---------------------------------------------------------------------- the Orange Book (made-up rows)

PRODUCTS = """Ingredient~DF;Route~Trade_Name~Applicant~Strength~Appl_Type~Appl_No~Product_No~TE_Code~Approval_Date~RLD~RS~Type~Applicant_Full_Name
MADEUPOL~TABLET;ORAL~MADEUPOL~ACME~10MG~A~099001~001~AB~Jan 2, 2020~No~No~RX~ACME GENERICS LLC
MADEUPOL~TABLET;ORAL~BRANDOL~BRANDCO~10MG~N~099000~001~AB~Jan 1, 2010~Yes~Yes~RX~BRAND COMPANY INC
MADEUPOL~TABLET;ORAL~OLDOL~OLDCO~5MG~N~099002~001~~Approved Prior to Jan 1, 1982~No~No~DISCN~OLD COMPANY
FAKEZINE; MADEUPOL~CAPSULE;ORAL~COMBIFAKE~BRANDCO~1MG;10MG~N~099003~001~~Mar 3, 2021~Yes~Yes~OTC~BRAND COMPANY INC
"""
PATENTS = """Appl_Type~Appl_No~Product_No~Patent_No~Patent_Expire_Date_Text~Drug_Substance_Flag~Drug_Product_Flag~Patent_Use_Code~Delist_Flag~Submission_Date
N~099000~001~9999999~Feb 1, 2030~Y~~~~
"""
EXCL = """Appl_Type~Appl_No~Product_No~Exclusivity_Code~Exclusivity_Date
N~099003~001~NP~Mar 3, 2024
"""


def test_orange_book_pages():
    pages, redirects = D.orange_book_pages(D.tilde_rows(PRODUCTS), D.tilde_rows(PATENTS), D.tilde_rows(EXCL))
    assert [p.title for p in pages] == ["Fakezine; madeupol", "Madeupol"]
    page = pages[1]
    assert page.unit == "Ingredients M" and "3 approved products: 2 prescription, 1 discontinued." in page.body
    assert page.body.index("BRANDOL") < page.body.index("MADEUPOL</td>") < page.body.index("OLDOL")
    assert "<td>BRANDOL</td><td>Tablet (oral)</td><td>10MG</td><td>BRAND COMPANY INC</td><td>NDA 099000, product 001" \
        "</td><td>Jan 1, 2010</td><td>AB</td><td>yes</td>" in page.body
    assert "<h2>Discontinued products</h2>" in page.body and "patent 9999999" in page.body
    assert "exclusivity NP" in pages[0].body and "Over the counter products" in pages[0].body
    targets = {title: target for _path, title, target in redirects}
    assert targets["BRANDOL (trade name of Madeupol)"] == page.path
    assert not any(t.startswith("MADEUPOL ") for t in targets)       # a generic under its own name: no redirect


def test_orange_book_stops_when_licence_changes(monkeypatch):
    monkeypatch.setattr(K, "readable", lambda url, cache=None: True)
    monkeypatch.setattr(B, "fetch", lambda url, cache=None, binary=False, tries=4: "<p>Copyright FDA</p>")
    left = []
    assert D.orange_book("fda_orange_book", "/tmp/none", None, left) is None and "public domain" in left[0]["reason"]


# ---------------------------------------------------------------------- the PLANTS checklist (made-up rows)

PLANTS = '''"Symbol","Synonym Symbol","Scientific Name with Author","Common Name","Family"
"\ufeffMADEX","","Madeupia Smith","madeup","Fakeaceae"
"MAAL","","Madeupia alba Smith","white madeup","Fakeaceae"
"MAAL","MAOL2","Madeupia olda Jones","",""
"MAAL2","","Madeupia ×hybrida Smith","hybrid madeup","Fakeaceae"
"XFAKE","","×Fakeria Brown","fakeria","Fakeaceae"
"OTHER","","Otheria nigra L.","black other","Otheraceae"
'''


def test_plants_pages():
    rows = D.plants_rows(PLANTS)
    assert rows[0]["symbol"] == "MADEX"                       # a stray byte-order mark is removed
    assert D.is_genus_name("Madeupia Smith") and not D.is_genus_name("Madeupia ×hybrida Smith")
    assert D.genus_of("×Fakeria Brown") == "×Fakeria"
    index, pages = D.plants_pages(rows)
    by_title = {p.title: p for p in pages}
    page = by_title["Madeupia (madeup), Fakeaceae"]
    assert page.unit == "Family Fakeaceae" and "3 accepted names" in page.body
    assert "<td>MAAL</td><td>Madeupia alba Smith</td><td>white madeup</td><td>Fakeaceae</td>" \
           "<td>Madeupia olda Jones</td>" in page.body
    assert page.body.index("Madeupia Smith") < page.body.index("Madeupia alba")
    assert "×Fakeria (fakeria), Fakeaceae" in by_title and "Otheria, Otheraceae" in by_title
    assert index[0].title == "Families and their genera" and 'href="genus-madeupia"' in index[0].body
    commons = {p.title: p for p in index[1:]}
    assert "Common names starting with W" in commons
    assert "<td>white madeup</td><td>Madeupia alba Smith</td>" in commons["Common names starting with W"].body


# ---------------------------------------------------------------------- the canning guide's parts

def test_canning_parts():
    pages = [["Complete Guide to", "Home Canning", "Agriculture Information", "Bulletin No. 539"], ["v"],
             ["Complete Guide to", "Home Canning", "Guide 1", "Principles of"], ["Principles of Home Canning", "1"],
             ["Principles", "1", "1-33", "Glossary of Terms"], ["1-36", "Index of Foods", "Guide Page"],
             ["Complete Guide to", "Home Canning", "Guide 2", "Selecting"], ["Fruit", "2"]]
    parts = D.canning_parts(pages)
    assert parts == [("Front matter, acknowledgments and table of contents", 0, 2),
                     ("Guide 1: Principles of Home Canning", 2, 4), ("Glossary of terms", 4, 5),
                     ("Index of foods", 5, 6),
                     ("Guide 2: Selecting, Preparing, and Canning Fruit and Fruit Products", 6, 8)]
    assert D.canning_parts([["Some other PDF"]]) == []
    assert D.CANNING["archive"] and re.search(D.CANNING["pdf_licence_text"], "Agriculture Information Bulletin No. 539")
    assert "pressure canner" in D.CANNING_NOTICE and "1-800-222-1222" in D.CANNING_NOTICE
