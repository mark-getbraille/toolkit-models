"""Self-test of the recent manuals collection (manuals/recent_manuals.py, recent_inbox_items.json and the "ia_list"
part of build_manuals.py), with no downloads.

It checks that the category is listed with a plain name, a notice and its chosen list; that every listed item has an
identifier (once), a title, a kind and a recent year when it has one; that no item is a copy of a manual-copying
site; and that ia_list_entries turns each item into an index entry with its kind and its Internet Archive page.

Run it from the repository's folder:   python3 -m pytest manuals/test_recent_manuals.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_manuals as B  # noqa: E402
import categories as C  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def items():
    with open(os.path.join(HERE, C.CATEGORIES["recent_manuals"]["ia_list"]), encoding="utf-8") as f:
        return json.load(f)


def test_category_listed():
    cat = C.CATEGORIES["recent_manuals"]
    assert cat["name"] and cat["kind"] == "manuals" and cat["licence"] and cat["description"] and cat["notice"]


def test_the_list_is_sound():
    got = items()
    ids = [d["identifier"] for d in got]
    assert len(got) > 500 and len(ids) == len(set(ids))
    for d in got:
        assert d["title"] and d["type"]
        assert d["year"] is None or d["year"] >= 2015, d
        assert not B.copy_site_item(d["identifier"], d), d["identifier"]
    assert {d["type"] for d in got} >= {"cars and motorcycles", "phones and personal electronics"}


def test_entries_carry_their_kind_and_page():
    entries = B.ia_list_entries(C.CATEGORIES["recent_manuals"]["ia_list"])
    assert len(entries) == len(items())
    e = entries[0]
    assert e["type"] and e["id"].startswith("ia-")
    assert e["manuals"][0]["page"].startswith("https://archive.org/details/") and e["manuals"][0]["ia"]
