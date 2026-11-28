"""Shelves: which GitHub release each book, manifest and the catalogue go into, so that no release ever fills up.

Why this exists, in plain words: a GitHub release holds at most 1,000 files. On 28 November 2026 the release
"textbooks" reached 1,000 (976 books and 24 manifests), so the catalogue textbooks.json could not be uploaded any
more, the Toolkit and Program Downloader found no catalogue, and the next merge started from "0 books". This module
spreads the files over several releases ("shelves") and keeps the catalogue in a release that never fills.

Where things go now:
  textbooks             the catalogue textbooks.json (the address the Toolkit and Program Downloader read, unchanged)
                        and the books uploaded there before 28 November 2026. No NEW book goes in here any more.
  textbooks-2, -3, ...  new books whose manifest says "textbooks": the first shelf with room is used, a new one is
                        made when they are all full.
  <release>-shelf-2 ... the same for any other release (publications-voa, medicines, libretexts-human ...): a book
                        stays in its own release while there is room, then goes to "<release>-shelf-2", -3 ...
  textbooks-manifests   the build manifests waiting for the catalogue merge (and -shelf-2 ... if ever needed); the
                        merge deletes each one only after textbooks.json is published and checked.
  textbooks-catalogue   a backup copy of textbooks.json (and textbooks-previous.json, the one before it). The merge
                        reads it when the copy in "textbooks" cannot be downloaded.

Every book's catalogue record carries its own "release" and full download address "url" (the Toolkit and Program
Downloader already download each book from its "url"), so moving books between shelves never needs the programs
changed.

The rules that keep a release from filling:
  - SHELF_LIMIT (990): a file is never uploaded into a release that would then hold more than this; the next shelf
    is used. Replacing a file under the same name (news pieces, VOA years) adds no file, so it may stay.
  - If GitHub still refuses ("file_count limited to 1000"), for example because another job filled the shelf at the
    same moment, that shelf is counted as full and the files go to the next one.
  - The catalogue is uploaded under a temporary name first, then the old one is replaced and the new one renamed,
    so a failed upload never leaves the release without a catalogue.
  - The merge never starts from an empty catalogue: when neither copy of the old catalogue can be read, it stops
    with an error instead of publishing a short one (fetch_catalogue), and it refuses a result with fewer books than
    before (check_not_shorter).
  - The clean-up deletes only a file that is an older copy of a book the catalogue lists and no longer lists among
    that book's versions; a file the catalogue does not know at all is never deleted (cleanup_plan).

Command line (used by .github/workflows/textbooks.yml; every command uses the GitHub command-line tool "gh"):
  python textbooks/shelves.py upload build/textbooks            upload a build's books and manifests to shelves
  python textbooks/shelves.py fetch-catalogue previous.json      the published catalogue, or stop with an error
  python textbooks/shelves.py collect merged                    download every waiting manifest into merged/
  python textbooks/shelves.py publish merged/textbooks.json     publish the catalogue (and its backup), checked
  python textbooks/shelves.py forget-manifests merged           delete the manifests the published catalogue holds
  python textbooks/shelves.py cleanup merged/textbooks.json --previous merged/previous.json [--dry-run]
  python textbooks/shelves.py counts                            how many files each release holds (JSON)
"""

import argparse
import datetime
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

REPO = "mark-getbraille/toolkit-models"
BASE = f"https://github.com/{REPO}/releases/download"      # + "/<release>/<file>"
SHELF_LIMIT = 990               # never upload into a release that would then hold more files than this
GITHUB_LIMIT = 1000             # GitHub's own limit of files per release
CATALOGUE_RELEASE = "textbooks"  # where textbooks.json is published (the Toolkit's and Program Downloader's address)
CATALOGUE_BACKUP = "textbooks-catalogue"   # the backup copy, read when the main one cannot be
MANIFEST_RELEASE = "textbooks-manifests"   # the manifests waiting for the merge
CATALOGUE = "textbooks.json"
PREVIOUS = "textbooks-previous.json"
TEMPORARY = "textbooks.json.new"
FULL_WORDS = "file_count limited"   # what GitHub answers when a release already holds 1,000 files
KEEP_DAYS = 2                   # the clean-up leaves files younger than this (a running build's new files)


class ShelfError(RuntimeError):
    """Something that must stop the job, said in plain words."""


# ====================================================================== which shelf

def shelf_series(release):
    """The shelves of a release in the order they are filled. For "textbooks": "textbooks-2", "textbooks-3", ...
    (the release "textbooks" keeps the catalogue and its older books but takes no new book, so it can never fill).
    For any other release: the release itself, then "<release>-shelf-2", "<release>-shelf-3", ... (the word "shelf"
    keeps a shelf from ever having the name of another real release, such as "personal-ocw-2"). Endless."""
    if release == CATALOGUE_RELEASE:
        n = 2
        while True:
            yield f"{release}-{n}"
            n += 1
    yield release
    n = 2
    while True:
        yield f"{release}-shelf-{n}"
        n += 1


def base_release(tag):
    """The release a shelf belongs to: "textbooks-3" -> "textbooks", "publications-voa-shelf-2" ->
    "publications-voa"; any other name is its own release ("personal-ocw-6", "textbooks-archive-2026")."""
    m = re.fullmatch(r"(.+)-shelf-\d+", tag)
    if m:
        return m.group(1)
    if re.fullmatch(rf"{CATALOGUE_RELEASE}-\d+", tag):
        return CATALOGUE_RELEASE
    return tag


def choose_shelf(release, assets, files=(), limit=SHELF_LIMIT, full=()):
    """The first shelf of `release` (shelf_series) that can take `files` (a list of file names) without holding more
    than `limit` files. assets: {release: set of file names it holds now} (a release not in it is empty or does not
    exist yet). A file already in a shelf replaces itself and adds nothing, so a shelf holding all the files is
    always fine. full: shelves GitHub has refused, skipped whatever the count says."""
    files = list(files)
    for tag in shelf_series(release):
        if tag in full:
            continue
        held = assets.get(tag, set())
        new = [f for f in files if f not in held]
        if not new or len(held) + len(new) <= limit:
            return tag


def place_manifest(manifest, assets, limit=SHELF_LIMIT, full=()):
    """Choose the shelf for a built manifest's files and point its books there: manifest["release"], each book's
    "release" and "url" are rewritten. `full`: shelves GitHub has refused (treated as full). Returns the shelf; the
    files are counted into `assets` (as they will be once uploaded)."""
    release = base_release(manifest.get("release") or CATALOGUE_RELEASE)
    files = list(manifest.get("files") or [])
    tag = choose_shelf(release, assets, files, limit, full)
    manifest["release"] = tag
    for entry in manifest.get("books", []):
        entry["release"] = tag
        entry["url"] = f"{BASE}/{tag}/{entry['file']}"
        for v in entry.get("versions") or []:      # a manifest's book has no versions yet; kept right if it has
            if v.get("file") == entry["file"]:
                v["url"] = entry["url"]
    assets.setdefault(tag, set()).update(files)
    return tag


# ====================================================================== talking to GitHub (through gh)

TRANSIENT = ("HTTP 500", "HTTP 502", "HTTP 503", "HTTP 504", "couldn't respond to your request in time",
             "timed out", "connection reset")


def _is_read(args):
    """True for a gh call that only reads (gh api without a method other than GET): safe to repeat."""
    if not args or args[0] != "api":
        return False
    for i, a in enumerate(args):
        if a in ("-X", "--method") and i + 1 < len(args) and args[i + 1].upper() != "GET":
            return False
        if a.startswith("--method=") and a.split("=", 1)[1].upper() != "GET":
            return False
    return True


def run_gh(args, check=True, tries=5, sleep=time.sleep):
    """Run gh with these arguments; (return code, output, error words). A read that meets one of GitHub's
    temporary errors (500/502/503/504, a time-out) is tried again after 5, 15, 45 and 120 seconds, because
    GitHub sometimes cannot list a repository with many releases in one go; writes are never repeated."""
    waits = (5, 15, 45, 120)
    for attempt in range(tries):
        out = subprocess.run(["gh", *args], capture_output=True, text=True)
        if not out.returncode or not _is_read(args) or attempt == tries - 1:
            break
        if not any(t.lower() in (out.stderr or "").lower() for t in TRANSIENT):
            break
        sleep(waits[min(attempt, len(waits) - 1)])
    if check and out.returncode:
        raise ShelfError(f"gh {' '.join(args[:3])} failed: {out.stderr.strip()[-500:]}")
    return out.returncode, out.stdout, out.stderr


class GitHub:
    """The few release operations this module needs, through the gh command-line tool (GH_TOKEN in the
    environment). Tests give a made-up object with the same methods instead."""

    def __init__(self, repo=REPO):
        """repo: owner/name."""
        self.repo = repo

    def releases(self):
        """{tag: {file name: {"id", "size", "created", "digest"}}} of every release (every page)."""
        _c, out, _e = run_gh(["api", f"repos/{self.repo}/releases?per_page=30", "--paginate", "--jq",
                              '.[] | {tag: .tag_name, assets: [.assets[] | {name, id, size, created: .created_at, '
                              'digest: (.digest // "")}]}'])
        found = {}
        for line in out.splitlines():
            if line.strip():
                r = json.loads(line)
                found[r["tag"]] = {a["name"]: a for a in r["assets"]}
        return found

    def create(self, tag, title, notes):
        """Make a release (nothing when it exists already)."""
        if run_gh(["release", "view", tag, "--repo", self.repo], check=False)[0]:
            run_gh(["release", "create", tag, "--repo", self.repo, "--title", title, "--notes", notes])

    def upload(self, tag, path):
        """Upload a file (replacing one with the same name); (True, "") or (False, GitHub's words)."""
        code, _o, err = run_gh(["release", "upload", tag, path, "--clobber", "--repo", self.repo], check=False)
        return code == 0, err

    def delete(self, tag, name):
        """Delete one file of a release (nothing when it is not there)."""
        run_gh(["release", "delete-asset", tag, name, "-y", "--repo", self.repo], check=False)

    def rename(self, asset_id, name):
        """Rename a release file (GitHub keeps its address under the new name)."""
        run_gh(["api", "-X", "PATCH", f"repos/{self.repo}/releases/assets/{asset_id}", "-f", f"name={name}"])

    def download(self, tag, name, dest):
        """Download one release file to dest; True when it came."""
        os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
        code, _o, _e = run_gh(["release", "download", tag, "-p", name, "-O", dest, "--clobber", "--repo", self.repo],
                              check=False)
        if code == 0 and os.path.exists(dest):
            return True
        try:                                       # the repository is public: its plain download address
            url = f"https://github.com/{self.repo}/releases/download/{tag}/{urllib.parse.quote(name)}"
            req = urllib.request.Request(url, headers={"User-Agent": "toolkit-models-shelves"})
            with urllib.request.urlopen(req, timeout=300) as r, open(dest, "wb") as f:
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
            return True
        except (urllib.error.URLError, OSError):
            if os.path.exists(dest):
                os.remove(dest)
            return False


def asset_names(releases):
    """{tag: set of file names} from GitHub.releases()."""
    return {tag: set(files) for tag, files in releases.items()}


# ====================================================================== release titles

def release_text(tag):
    """(title, notes) for a new shelf, in the words the workflow always used for each kind of release."""
    base = base_release(tag)
    listed = "listed in the textbooks release's textbooks.json"
    if base == "textbooks":
        return (f"Open textbooks ({tag})", "Open textbooks and reference works as ZIM files for the Digital "
                f"Accessibility Toolkit's offline libraries (they open in the free Kiwix apps too); {listed}. "
                "Each book's licence, credit and original are in textbooks.json and on its welcome page. Built by "
                "textbooks/build_textbooks.py.")
    if base.startswith(MANIFEST_RELEASE):
        return ("Textbook manifests waiting for the catalogue", "Build manifests of the textbooks workflow, waiting "
                "to be merged into textbooks.json; each is deleted once the catalogue that holds it is published.")
    if base == CATALOGUE_BACKUP:
        return ("Textbooks catalogue (backup copy)", "A backup copy of textbooks.json (and the one before it, "
                "textbooks-previous.json). The address the programs read stays the textbooks release.")
    if "-archive-" in base:
        return (f"Older versions: {tag}", "Older versions of the books, kept (textbooks.json lists each book's "
                "versions).")
    if base == "medicines":
        return ("Medicines: official drug labels", "The official US labels of human and animal medicines "
                "(DailyMed), one ZIM book per group, for the Digital Accessibility Toolkit (textbooks/medications.py)."
                f" Information, not medical advice: ask a pharmacist, doctor or veterinarian. {listed[0].upper()}"
                f"{listed[1:]}.")
    if base.startswith(("libretexts-", "courses-")):
        return (f"Open courses: {tag}", "Open courses and textbooks for the Digital Accessibility Toolkit "
                f"(textbooks/courses.py), each with its licence and credit on its welcome page; {listed}.")
    if base.startswith("personal-"):
        return (f"Personal use only: {tag}", "Courses under non-commercial licences, for personal use only "
                f"(textbooks/courses.py); each book's licence and credit are on its welcome page; {listed}.")
    return (f"Publications: {tag}", "Periodicals, journals, reports, news and history for the Digital "
            f"Accessibility Toolkit (textbooks/periodicals.py); {listed}.")


# ====================================================================== the build job: upload to shelves

def upload_build(out_dir, gh, limit=SHELF_LIMIT, tries=4, pause=30):
    """Upload every manifest's files in out_dir to a shelf with room (place_manifest), then the manifest itself
    (pointing at where its books really are) to the manifests shelf. A manifest is uploaded only when all its files
    were; otherwise the job fails at the end (ShelfError), so the catalogue never lists a missing file.
    Returns {manifest file name: shelf}."""
    assets = asset_names(gh.releases())
    done, problems = {}, []
    for path in sorted(glob.glob(os.path.join(out_dir, "manifest-*.json"))):
        with open(path, encoding="utf-8") as f:
            manifest = json.load(f)
        full = set()
        while True:
            held_before = set(assets.get(choose_shelf(base_release(manifest.get("release") or CATALOGUE_RELEASE),
                                                      assets, manifest.get("files") or [], limit, full), set()))
            tag = place_manifest(manifest, assets, limit, full)
            title, notes = release_text(tag)
            gh.create(tag, title, notes)
            refused, failed, sent = False, None, []
            for name in manifest.get("files") or []:
                for attempt in range(tries):
                    ok, err = gh.upload(tag, os.path.join(out_dir, name))
                    if ok:
                        sent.append(name)
                        break
                    if FULL_WORDS in err:
                        refused = True
                        break
                    if attempt + 1 < tries:
                        time.sleep(pause)
                else:
                    failed = name
                if refused or failed:
                    break
            if refused:                            # filled by someone else meanwhile: the next shelf
                full.add(tag)
                for name in sent:                  # what got in is taken out again (the copies go to the next shelf)
                    if name not in held_before:
                        gh.delete(tag, name)
                print(f"{tag} is full; {os.path.basename(path)} goes to the next shelf.")
                continue
            break
        if failed:
            problems.append(f"{failed} could not be uploaded to {tag}")
            continue
        with open(path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=1, ensure_ascii=False)
        mtag = choose_shelf(MANIFEST_RELEASE, assets, [os.path.basename(path)], limit)
        gh.create(mtag, *release_text(mtag))
        for attempt in range(tries):
            ok, err = gh.upload(mtag, path)
            if ok:
                assets.setdefault(mtag, set()).add(os.path.basename(path))
                done[os.path.basename(path)] = tag
                break
            if attempt + 1 < tries:
                time.sleep(pause)
        else:
            problems.append(f"{os.path.basename(path)} could not be uploaded to {mtag} ({err.strip()[-200:]})")
    if problems:
        raise ShelfError("Some files were not uploaded: " + "; ".join(problems))
    return done


# ====================================================================== the catalogue job

def catalogue_ok(data):
    """True for a catalogue worth building on: a dict with a non-empty list of books."""
    return isinstance(data, dict) and isinstance(data.get("books"), list) and len(data["books"]) > 0


def fetch_catalogue(gh, dest):
    """Download the published catalogue to dest: from "textbooks", else from the backup release. Raises ShelfError
    (the job stops) when neither gives a catalogue with books: the merge must never start from nothing."""
    for tag, name in ((CATALOGUE_RELEASE, CATALOGUE), (CATALOGUE_BACKUP, CATALOGUE), (CATALOGUE_BACKUP, PREVIOUS)):
        if gh.download(tag, name, dest):
            try:
                with open(dest, encoding="utf-8") as f:
                    data = json.load(f)
            except (OSError, ValueError):
                data = None
            if catalogue_ok(data):
                print(f"The catalogue published in {tag}/{name}: {len(data['books'])} books.")
                return data
            print(f"{tag}/{name} is not a usable catalogue; trying the next copy.")
    raise ShelfError("The published catalogue (textbooks.json) could not be downloaded from the textbooks release or "
                     "its backup. Nothing was published: merging now would start from no books and lose the "
                     "library. Put a good textbooks.json back (see the workflow's notes), then run again.")


def check_not_shorter(new, old):
    """Raise ShelfError when the new catalogue lists fewer books than the old one: a merge only adds or replaces
    books, so a shorter result means something went wrong (for example an old catalogue that was not read)."""
    if len(new.get("books", [])) < len(old.get("books", [])):
        raise ShelfError(f"The new catalogue has {len(new.get('books', []))} books, the published one "
                         f"{len(old.get('books', []))}. Nothing was published.")


def collect_manifests(gh, folder):
    """Download every manifest waiting for the merge (the manifests shelves, and the "textbooks" release where
    older runs put them) into folder; writes folder/staged.json [{release, name}] so the same ones can be deleted
    after the catalogue is published. A manifest found twice keeps the copy of the newest shelf's upload."""
    releases = gh.releases()
    staged, newest = [], {}
    for tag, files in sorted(releases.items()):
        if tag != CATALOGUE_RELEASE and base_release(tag) != MANIFEST_RELEASE:
            continue
        for name, a in files.items():
            if name.startswith("manifest-") and name.endswith(".json"):
                staged.append({"release": tag, "name": name})
                if name not in newest or a.get("created", "") > newest[name][1]:
                    newest[name] = (tag, a.get("created", ""))
    os.makedirs(folder, exist_ok=True)
    for name, (tag, _when) in sorted(newest.items()):
        if not gh.download(tag, name, os.path.join(folder, name)):
            raise ShelfError(f"The manifest {name} in {tag} could not be downloaded; nothing was merged.")
    with open(os.path.join(folder, "staged.json"), "w", encoding="utf-8") as f:
        json.dump(staged, f, indent=1)
    print(f"{len(newest)} manifests waiting to be merged.")
    return staged


def sha256_of(path):
    """The SHA-256 of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def replace_file(gh, tag, path, name, keep_old_as=None):
    """Put the file at path into release tag as `name` without ever leaving the release without one: upload it as
    a temporary name, then delete (or rename to keep_old_as) the old one, then rename the new one. Needs one free
    place in the release; raises ShelfError when there is none."""
    files = gh.releases().get(tag)
    if files is None:
        gh.create(tag, *release_text(tag))
        files = {}
    if TEMPORARY in files:
        gh.delete(tag, TEMPORARY)
        files.pop(TEMPORARY)
    extra = 1 + (1 if keep_old_as and keep_old_as not in files and name in files else 0)
    if len(files) + extra > GITHUB_LIMIT:
        raise ShelfError(f"The release {tag} holds {len(files)} files; there is no room to publish {name}.")
    temp_dir = os.path.join(os.path.dirname(os.path.abspath(path)), ".publish")
    os.makedirs(temp_dir, exist_ok=True)
    temp = os.path.join(temp_dir, TEMPORARY)
    with open(path, "rb") as src, open(temp, "wb") as dst:
        dst.write(src.read())
    ok, err = gh.upload(tag, temp)
    if not ok:
        raise ShelfError(f"{name} could not be uploaded to {tag}: {err.strip()[-300:]}")
    files = gh.releases()[tag]
    if name in files:
        if keep_old_as:
            if keep_old_as in files:
                gh.delete(tag, keep_old_as)
            gh.rename(files[name]["id"], keep_old_as)
        else:
            gh.delete(tag, name)
    gh.rename(files[TEMPORARY]["id"], name)


def public_sha256(tag, name, tries=5, pause=10):
    """The SHA-256 of a release file as anyone downloads it from its public address (None when it cannot be read)."""
    url = f"{BASE}/{tag}/{name}"
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "toolkit-models-catalogue-check"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return hashlib.sha256(r.read()).hexdigest()
        except (urllib.error.URLError, OSError):
            if attempt + 1 < tries:
                time.sleep(pause)
    return None


def publish_catalogue(gh, path, check=public_sha256):
    """Publish the catalogue: the backup copy first (textbooks-catalogue: the old one kept as textbooks-previous.json),
    then textbooks/textbooks.json, the address the programs read; then check that address gives exactly this file.
    Raises ShelfError when it does not (the manifests are then kept for the next run)."""
    with open(path, encoding="utf-8") as f:
        if not catalogue_ok(json.load(f)):
            raise ShelfError("The catalogue to publish has no books; it was not published.")
    replace_file(gh, CATALOGUE_BACKUP, path, CATALOGUE, keep_old_as=PREVIOUS)
    replace_file(gh, CATALOGUE_RELEASE, path, CATALOGUE)
    want = sha256_of(path)
    got = check(CATALOGUE_RELEASE, CATALOGUE)
    if got != want:
        what = "nothing" if got is None else "another file"
        raise ShelfError(f"textbooks.json was uploaded but its address gives {what}; the manifests are kept for the "
                         "next run.")
    print(f"textbooks.json published and checked ({want[:12]}...).")


def forget_manifests(gh, folder):
    """Delete the manifests listed in folder/staged.json (only call this after publish_catalogue succeeded)."""
    path = os.path.join(folder, "staged.json")
    if not os.path.exists(path):
        return 0
    with open(path, encoding="utf-8") as f:
        staged = json.load(f)
    for s in staged:
        gh.delete(s["release"], s["name"])
    return len(staged)


# ====================================================================== the clean-up

def book_name_of(file):
    """The book name in a file name: "a_book.2026-11-27.zim" -> "a_book", "voa_2008_2026-11.zim" -> "voa_2008"."""
    return re.sub(r"(\.\d{4}-\d{2}-\d{2}|_\d{4}-\d{2})?\.zim$", "", file)


def cleanup_plan(catalogue, releases, previous=None, now=None, keep_days=KEEP_DAYS):
    """The files the clean-up may delete: [(release, file)]. Only a .zim file older than keep_days that is an older
    copy of a book the catalogue lists (same book name) and is not one of that book's versions; a file whose book the
    catalogue does not know is kept (it may belong to a build whose catalogue was not published). Nothing at all when
    the catalogue is shorter than the previous one (something is wrong: see check_not_shorter)."""
    if previous is not None and len(catalogue.get("books", [])) < len(previous.get("books", [])):
        return []
    now = now or datetime.datetime.now(datetime.timezone.utc)
    old = (now - datetime.timedelta(days=keep_days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    listed, names = set(), set()
    for b in catalogue.get("books", []):
        names.add(b.get("name") or book_name_of(b["file"]))
        names.add(book_name_of(b["file"]))
        for v in b.get("versions") or []:
            listed.add((v["url"].split("/download/")[-1].split("/")[0], v["file"]))
        listed.add((b.get("url", "").split("/download/")[-1].split("/")[0], b["file"]))
    plan = []
    for tag, files in sorted(releases.items()):
        for name, a in sorted(files.items()):
            if (name.endswith(".zim") and (tag, name) not in listed and book_name_of(name) in names
                    and (a.get("created") or "9") < old):
                plan.append((tag, name))
    return plan


# ====================================================================== command line

def main(argv=None):
    """The command line (see the module docstring)."""
    p = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    p.add_argument("command", choices=["upload", "fetch-catalogue", "collect", "publish", "forget-manifests",
                                       "cleanup", "counts"])
    p.add_argument("path", nargs="?", default="")
    p.add_argument("--previous", default=None)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--repo", default=os.environ.get("GH_REPO") or REPO)
    a = p.parse_args(argv)
    gh = GitHub(a.repo)
    try:
        if a.command == "upload":
            for name, tag in upload_build(a.path or "build/textbooks", gh).items():
                print(f"{name}: books in {tag}")
        elif a.command == "fetch-catalogue":
            fetch_catalogue(gh, a.path or "previous.json")
        elif a.command == "collect":
            collect_manifests(gh, a.path or "merged")
        elif a.command == "publish":
            if a.previous and os.path.exists(a.previous):
                with open(a.path, encoding="utf-8") as f, open(a.previous, encoding="utf-8") as g:
                    check_not_shorter(json.load(f), json.load(g))
            publish_catalogue(gh, a.path)
        elif a.command == "forget-manifests":
            print(f"{forget_manifests(gh, a.path or 'merged')} merged manifests deleted.")
        elif a.command == "cleanup":
            with open(a.path, encoding="utf-8") as f:
                catalogue = json.load(f)
            previous = None
            if a.previous and os.path.exists(a.previous):
                with open(a.previous, encoding="utf-8") as f:
                    previous = json.load(f)
            plan = cleanup_plan(catalogue, gh.releases(), previous)
            for tag, name in plan:
                print(f"{'Would delete' if a.dry_run else 'Deleting'} {tag}/{name} (an older copy no version lists)")
                if not a.dry_run:
                    gh.delete(tag, name)
        elif a.command == "counts":
            print(json.dumps({t: len(f) for t, f in sorted(gh.releases().items())}, indent=1))
    except ShelfError as e:
        print(f"::error::{e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
