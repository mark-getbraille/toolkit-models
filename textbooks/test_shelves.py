"""Self-tests of the shelves (shelves.py): which release each book, manifest and the catalogue go into so that no
release reaches GitHub's 1,000 files, and the guards that keep the catalogue from being lost or published short.
Everything is made up: a pretend GitHub (FakeGitHub) stands in for the real one, nothing is downloaded or uploaded.

Run it from the repository's folder:   python3 -m pytest textbooks/test_shelves.py
"""

import datetime
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_textbooks as B  # noqa: E402
import shelves as S  # noqa: E402
import updates as U  # noqa: E402


class FakeGitHub:
    """A pretend GitHub with releases in memory: {tag: {name: {"id", "size", "created", "data"}}}. It refuses an
    upload that would make a release hold more than GitHub's 1,000 files (or `cap`), as GitHub does."""

    def __init__(self, releases=None, cap=S.GITHUB_LIMIT, fail=()):
        """releases: {tag: [file names]} to start with; fail: file names whose upload always fails."""
        self.rel = {}
        self.cap = cap
        self.fail = set(fail)
        self.log = []
        self.next_id = 1
        for tag, names in (releases or {}).items():
            self.rel[tag] = {}
            for n in names:
                self._add(tag, n, b"x", "2026-01-01T00:00:00Z")

    def _add(self, tag, name, data, created="2026-11-28T00:00:00Z"):
        """Put a file in a release."""
        self.rel[tag][name] = {"name": name, "id": self.next_id, "size": len(data), "created": created, "data": data}
        self.next_id += 1

    def releases(self):
        """{tag: {name: asset}} (copies)."""
        return {t: {n: dict(a) for n, a in files.items()} for t, files in self.rel.items()}

    def create(self, tag, title, notes):
        """Make a release."""
        if tag not in self.rel:
            self.rel[tag] = {}
            self.log.append(("create", tag))

    def upload(self, tag, path):
        """Upload (replacing a file of the same name)."""
        name = os.path.basename(path)
        if name in self.fail:
            return False, "HTTP 502: Bad Gateway"
        files = self.rel[tag]
        if name not in files and len(files) >= self.cap:
            return False, "HTTP 422: Validation Failed\nfile_count limited to 1000 assets per release"
        with open(path, "rb") as f:
            self._add(tag, name, f.read())
        self.log.append(("upload", tag, name))
        return True, ""

    def delete(self, tag, name):
        """Delete a file."""
        self.rel.get(tag, {}).pop(name, None)
        self.log.append(("delete", tag, name))

    def rename(self, asset_id, name):
        """Rename a file by its id."""
        for tag, files in self.rel.items():
            for old, a in list(files.items()):
                if a["id"] == asset_id:
                    del files[old]
                    a["name"] = name
                    files[name] = a
                    self.log.append(("rename", tag, old, name))
                    return
        raise AssertionError("no such asset")

    def download(self, tag, name, dest):
        """Write a file to dest; False when it is not there."""
        a = self.rel.get(tag, {}).get(name)
        if a is None:
            return False
        os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
        with open(dest, "wb") as f:
            f.write(a["data"])
        return True


def zims(n, prefix="old"):
    """n made-up book file names."""
    return [f"{prefix}{i}.2026-11-27.zim" for i in range(n)]


def write_manifest(folder, key, release, files):
    """A made-up build: its book files and its manifest, as build_textbooks writes them."""
    os.makedirs(folder, exist_ok=True)
    books = []
    for f in files:
        with open(os.path.join(folder, f), "wb") as out:
            out.write(b"zim " + f.encode())
        books.append({"name": f.split(".")[0], "file": f, "release": release, "url": f"{B.RELEASE}/{f}",
                      "size": 4, "sha256": "s", "title": f, "group": "reference"})
    manifest = {"key": key, "release": release, "books": books, "files": list(files), "done": [key]}
    path = os.path.join(folder, f"manifest-{key}.json")
    with open(path, "w", encoding="utf-8") as out:
        json.dump(manifest, out)
    return path


def test_shelf_names():
    """"textbooks" takes no new books (its shelves start at textbooks-2); any other release is used first, then
    "<release>-shelf-2"; a real release name such as personal-ocw-6 is never taken for a shelf of another."""
    series = S.shelf_series("textbooks")
    assert [next(series) for _ in range(3)] == ["textbooks-2", "textbooks-3", "textbooks-4"]
    series = S.shelf_series("personal-ocw-6")
    assert [next(series) for _ in range(2)] == ["personal-ocw-6", "personal-ocw-6-shelf-2"]
    assert S.base_release("textbooks-3") == "textbooks"
    assert S.base_release("publications-voa-shelf-2") == "publications-voa"
    assert S.base_release("personal-ocw-6") == "personal-ocw-6"
    assert S.base_release("textbooks-archive-2026") == "textbooks-archive-2026"


def test_choose_shelf_refuses_a_nearly_full_release():
    """A release that would hold more than SHELF_LIMIT files is skipped; a file already in it (replaced under the
    same name) adds nothing, so it may stay."""
    assets = {"publications-voa": set(zims(989)), "textbooks-2": set(zims(990))}
    assert S.choose_shelf("publications-voa", assets, ["new.zim"]) == "publications-voa"
    assert S.choose_shelf("publications-voa", assets, ["a.zim", "b.zim"]) == "publications-voa-shelf-2"
    assert S.choose_shelf("publications-voa", assets, ["old1.2026-11-27.zim"]) == "publications-voa"
    assert S.choose_shelf("textbooks", assets, ["new.zim"]) == "textbooks-3"
    assert S.choose_shelf("textbooks", {}, ["new.zim"]) == "textbooks-2"


def test_place_manifest_points_books_at_their_shelf():
    """The manifest and each of its books get the shelf's name and full download address."""
    manifest = {"release": "textbooks", "files": ["a.2026-11-28.zim"],
                "books": [{"file": "a.2026-11-28.zim", "url": f"{B.RELEASE}/a.2026-11-28.zim", "release": "textbooks"}]}
    assets = {"textbooks-2": set(zims(990))}
    assert S.place_manifest(manifest, assets) == "textbooks-3"
    book = manifest["books"][0]
    assert manifest["release"] == book["release"] == "textbooks-3"
    assert book["url"] == f"{S.BASE}/textbooks-3/a.2026-11-28.zim"
    assert "a.2026-11-28.zim" in assets["textbooks-3"]


def test_upload_never_fills_textbooks(tmp_path):
    """With "textbooks" nearly full, a build's books go to textbooks-2, its manifest (pointing there) to
    textbooks-manifests, and "textbooks" gets nothing."""
    gh = FakeGitHub({"textbooks": zims(976) + ["textbooks.json"]})
    out = str(tmp_path / "build")
    write_manifest(out, "ctry_peru", "textbooks", ["peru.2026-11-28.zim"])
    assert S.upload_build(out, gh, pause=0) == {"manifest-ctry_peru.json": "textbooks-2"}
    assert len(gh.rel["textbooks"]) == 977
    assert "peru.2026-11-28.zim" in gh.rel["textbooks-2"]
    staged = json.loads(gh.rel["textbooks-manifests"]["manifest-ctry_peru.json"]["data"])
    assert staged["books"][0]["url"] == f"{S.BASE}/textbooks-2/peru.2026-11-28.zim"
    assert staged["release"] == staged["books"][0]["release"] == "textbooks-2"


def test_upload_moves_on_when_github_refuses(tmp_path):
    """When GitHub refuses a shelf (another job filled it meanwhile), the files go to the next shelf and what got
    into the full one is taken out again."""
    gh = FakeGitHub({"publications-voa": zims(985)}, cap=986)
    out = str(tmp_path / "build")
    write_manifest(out, "pub_voa_2026", "publications-voa", ["v1.zim", "v2.zim"])
    assert S.upload_build(out, gh, pause=0) == {"manifest-pub_voa_2026.json": "publications-voa-shelf-2"}
    assert "v1.zim" not in gh.rel["publications-voa"] and len(gh.rel["publications-voa"]) == 985
    assert {"v1.zim", "v2.zim"} <= set(gh.rel["publications-voa-shelf-2"])


def test_upload_keeps_back_a_manifest_whose_books_failed(tmp_path):
    """A manifest is uploaded only when all its books were; otherwise the job fails, so the catalogue never lists
    a missing file."""
    gh = FakeGitHub({}, fail={"bad.zim"})
    out = str(tmp_path / "build")
    write_manifest(out, "k1", "textbooks", ["bad.zim"])
    write_manifest(out, "k2", "textbooks", ["good.zim"])
    with pytest.raises(S.ShelfError):
        S.upload_build(out, gh, tries=2, pause=0)
    assert set(gh.rel["textbooks-manifests"]) == {"manifest-k2.json"}


def test_fetch_catalogue_never_starts_from_nothing(tmp_path):
    """The old catalogue comes from "textbooks", else from its backup; when neither has one with books, the job
    stops with an error instead of merging from nothing."""
    good = json.dumps({"books": [{"name": "a"}]}).encode()
    gh = FakeGitHub({"textbooks-catalogue": []})
    gh._add("textbooks-catalogue", "textbooks.json", good)
    assert S.fetch_catalogue(gh, str(tmp_path / "p.json"))["books"] == [{"name": "a"}]
    gh = FakeGitHub({"textbooks": []})
    gh._add("textbooks", "textbooks.json", b'{"books": []}')
    with pytest.raises(S.ShelfError):
        S.fetch_catalogue(gh, str(tmp_path / "p2.json"))


def test_merge_refuses_a_missing_old_catalogue(tmp_path):
    """build_textbooks --merge stops (and writes nothing) when the old catalogue is missing or empty, unless the
    very first catalogue is being made on purpose."""
    out = tmp_path / "merged"
    assert B.main(["--merge", "--existing", str(tmp_path / "missing.json"), "--out", str(out)]) == 1
    assert not (out / "textbooks.json").exists()
    (tmp_path / "empty.json").write_text('{"books": []}')
    assert B.main(["--merge", "--existing", str(tmp_path / "empty.json"), "--out", str(out)]) == 1
    assert B.main(["--merge", "--allow-empty-start", "--out", str(out)]) == 0
    assert (out / "textbooks.json").exists()


def test_publish_never_leaves_textbooks_without_a_catalogue(tmp_path):
    """The new catalogue goes in under a temporary name, then takes the old one's place; the backup release keeps
    the one before; a release with no room, a shorter catalogue or a wrong copy at the address all stop."""
    gh = FakeGitHub({"textbooks": zims(976)})
    gh._add("textbooks", "textbooks.json", b'{"books": [{"name": "old"}]}')
    path = tmp_path / "textbooks.json"
    path.write_text(json.dumps({"books": [{"name": "old"}, {"name": "new"}]}))
    S.publish_catalogue(gh, str(path), check=lambda tag, name: S.sha256_of(str(path)))
    assert json.loads(gh.rel["textbooks"]["textbooks.json"]["data"])["books"][1] == {"name": "new"}
    assert len(gh.rel["textbooks"]) == 977 and "textbooks.json.new" not in gh.rel["textbooks"]
    names = [x[2] for x in gh.log if x[0] == "delete" and x[1] == "textbooks"]
    renames = [x for x in gh.log if x[0] == "rename" and x[1] == "textbooks"]
    assert names == ["textbooks.json"] and renames[-1][3] == "textbooks.json"
    S.publish_catalogue(gh, str(path), check=lambda tag, name: S.sha256_of(str(path)))
    assert "textbooks-previous.json" in gh.rel["textbooks-catalogue"]
    with pytest.raises(S.ShelfError):
        S.publish_catalogue(gh, str(path), check=lambda tag, name: None)
    full = FakeGitHub({"textbooks": zims(1000)})
    with pytest.raises(S.ShelfError):
        S.replace_file(full, "textbooks", str(path), "textbooks.json")
    with pytest.raises(S.ShelfError):
        S.check_not_shorter({"books": [1]}, {"books": [1, 2]})


def test_collect_and_forget_manifests(tmp_path):
    """Waiting manifests are read from textbooks-manifests and from "textbooks" (where older runs put them), and
    only those are deleted after the catalogue is published."""
    gh = FakeGitHub({"textbooks": ["a.zim"], "textbooks-manifests": []})
    gh._add("textbooks", "manifest-old.json", b'{"books": []}')
    gh._add("textbooks-manifests", "manifest-new.json", b'{"books": []}')
    staged = S.collect_manifests(gh, str(tmp_path / "merged"))
    assert {(s["release"], s["name"]) for s in staged} == {("textbooks", "manifest-old.json"),
                                                         ("textbooks-manifests", "manifest-new.json")}
    assert (tmp_path / "merged" / "manifest-old.json").exists()
    gh._add("textbooks-manifests", "manifest-later.json", b'{"books": []}')   # arrived after the merge began
    assert S.forget_manifests(gh, str(tmp_path / "merged")) == 2
    assert set(gh.rel["textbooks-manifests"]) == {"manifest-later.json"} and set(gh.rel["textbooks"]) == {"a.zim"}


def test_cleanup_deletes_only_older_copies_of_known_books():
    """Only an old file of a book the catalogue lists, and not among its versions, may go; a file the catalogue
    does not know (its manifest not merged yet) stays; with a catalogue shorter than before nothing is deleted."""
    url = f"{S.BASE}/textbooks-2/a.2026-11-27.zim"
    catalogue = {"books": [{"name": "a", "file": "a.2026-11-27.zim", "url": url,
                            "versions": [{"file": "a.2026-11-27.zim", "url": url}]}]}
    old = "2026-11-01T00:00:00Z"
    releases = {"textbooks-2": {"a.2026-11-27.zim": {"created": old}, "a.2026-11-01.zim": {"created": old},
                                "unknown.2026-11-01.zim": {"created": old},
                                "a.2026-11-28.zim": {"created": "2026-11-28T00:00:00Z"}}}
    now = datetime.datetime(2026, 11, 28, 12, tzinfo=datetime.timezone.utc)
    assert S.cleanup_plan(catalogue, releases, now=now) == [("textbooks-2", "a.2026-11-01.zim")]
    assert S.cleanup_plan(catalogue, releases, previous={"books": [1, 2]}, now=now) == []


def test_archive_skips_a_full_archive_release():
    """Older versions moved out of a crowded release never go into a full archive release: the next shelf of it."""
    books = []
    for i in range(2):
        b = None
        for built in ("2026-02-01", "2026-09-01"):
            file = f"b{i}.{built}.zim"
            b = U.merge_versions(b, {"name": f"b{i}", "file": file, "url": f"{B.RELEASE}/{file}", "size": 1,
                                     "sha256": "s", "content_sha256": built, "date": built})
        books.append(b)
    moves, _cat = U.archive_plan({"books": books}, {"textbooks": 12, "textbooks-archive-2026": 990}, at=10, to=10)
    assert [m["to"] for m in moves] == ["textbooks-archive-2026-shelf-2"] * 2


def test_release_text():
    """Every kind of shelf gets a title and notes in the workflow's words."""
    assert S.release_text("textbooks-2")[0] == "Open textbooks (textbooks-2)"
    assert S.release_text("publications-voa-shelf-2")[0] == "Publications: publications-voa-shelf-2"
    assert S.release_text("personal-ocw-6-shelf-2")[0].startswith("Personal use only")
    assert S.release_text("textbooks-manifests")[0].startswith("Textbook manifests")


def test_recover_catalogue_from_what_is_left(tmp_path):
    """tools/recover_textbooks_catalogue.py: a book whose files are gone is taken out (its key to build again), a
    book with a newer file keeps its record with that file, and a book no catalogue knew is listed from the ZIM file
    itself (title, licence, group and page count read from inside it), marked recovered."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
    import recover_textbooks_catalogue as R
    book = B.Book(name="tiny", title="A Tiny Made-up Book With a Long Title", subject="Knots", level="reference",
                  group="knots", publisher="Made-up Press", country="X", licence="CC BY 4.0",
                  licence_url="https://creativecommons.org/licenses/by/4.0/", source="https://example.org/",
                  pages=[B.Page("p", "Page", "<p>Words.</p>")])
    entry = B.write_book(book, str(tmp_path), datetime.date(2026, 11, 27), versioned=True)
    z = R.read_zim(str(tmp_path / entry["file"]))
    assert z["index_title"] == book.title and z["front"] == entry["article_count"]

    def old(name, file, key):
        """A record of the older catalogue."""
        url = f"{S.BASE}/textbooks/{file}"
        return {"name": name, "file": file, "url": url, "size": 1, "sha256": "s", "date": "2026-11-20",
                "key": key, "title": name, "group": "reference", "originals": [],
                "versions": [{"file": file, "url": url, "built": "2026-11-20"}]}
    base = {"books": [old("gone", "gone.2026-11-20.zim", "pdf:gone"), old("kept", "kept.2026-11-20.zim", "pdf:kept")],
            "pieces_done": ["pdf:gone"]}
    assets = {"textbooks": {"kept.2026-11-20.zim": {"size": 1, "created": "2026-11-20T00:00:00Z"},
                            "kept.2026-11-26.zim": {"size": 2, "digest": "sha256:ab",
                                                    "created": "2026-11-26T00:00:00Z"},
                            entry["file"]: {"size": entry["size"], "digest": "sha256:" + entry["sha256"],
                                            "created": "2026-11-27T00:00:00Z"}}}
    catalogue, rebuild, _report = R.recover(base, assets, str(tmp_path), [], {entry["file"]: "knot:tiny"})
    names = {b["name"]: b for b in catalogue["books"]}
    assert set(names) == {"kept", "tiny"} and "pdf:gone" in rebuild and "pdf:gone" not in catalogue["pieces_done"]
    assert names["kept"]["file"] == "kept.2026-11-26.zim" and len(names["kept"]["versions"]) == 2
    tiny = names["tiny"]
    assert tiny["recovered"] and tiny["title"] == book.title and tiny["licence"] == "CC BY 4.0"
    assert tiny["group"] == "knots" and tiny["key"] == "knot:tiny" and tiny["sha256"] == entry["sha256"]
    assert tiny["url"] == f"{S.BASE}/textbooks/{entry['file']}"
