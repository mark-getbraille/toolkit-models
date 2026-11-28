"""The one-time repair of the textbooks releases after 28 November 2026 (run by .github/workflows/textbooks-repair.yml).

What it does, in plain words, in this order:
  1. Frees places in the release "textbooks": every manifest-*.json waiting there is copied to the release
     "textbooks-manifests" (where the workflow now keeps them), checked (same size and SHA-256 as the original),
     and only then deleted from "textbooks". Broken half-uploaded files there (GitHub calls them "starter": they
     cannot be downloaded but still take a place) are deleted too.
  2. Puts the catalogue back together (tools/recover_textbooks_catalogue.py): from the last full catalogue that
     was saved (tools/recovery-2026-11-28/textbooks-2026-11-23.json.xz), every book file that still exists in the
     releases, the waiting manifests, and the build keys read from the build jobs' logs
     (tools/recovery-2026-11-28/file-keys.json). Books whose files no catalogue lists are read from their own ZIM
     files, so each needs to be downloaded once.
  3. Checks it (every address in it is a file that exists; it has books) and publishes it with
     textbooks/shelves.py: a backup copy in "textbooks-catalogue", then textbooks/textbooks.json, the address the
     Toolkit and Program Downloader read, checked at that address.
  4. Writes the keys to build again (rebuild-keys.txt: books whose newest file was deleted;
     refresh-keys.txt: books listed from their files, whose full records come back when they are built again),
     in batches of at most 250 keys, ready to paste into Actions > Build textbooks > Run workflow.

With --dry-run nothing is changed on GitHub: it says what it would move and delete, and writes the catalogue it
would publish into --out (the workflow keeps it as a downloadable artifact).

  python tools/repair_textbooks.py --out build/repair [--dry-run]
"""

import argparse
import glob
import json
import lzma
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "textbooks"))
sys.path.insert(0, HERE)

import recover_textbooks_catalogue as R  # noqa: E402
import shelves as S  # noqa: E402

SAVED = os.path.join(HERE, "recovery-2026-11-28")
BASE = os.path.join(SAVED, "textbooks-2026-11-23.json.xz")
FILE_KEYS = os.path.join(SAVED, "file-keys.json")
BATCH = 250                      # keys per "Build textbooks" run (GitHub runs at most 256 jobs per run)


def say(text):
    """Print a line at once (the workflow's log shows it as it happens)."""
    print(text, flush=True)


def broken_files(repo, tag):
    """[(asset id, name)] of the half-uploaded files of a release (state other than "uploaded")."""
    _c, out, _e = S.run_gh(["api", f"repos/{repo}/releases/tags/{tag}", "--jq", ".id"])
    rid = out.strip()
    _c, out, _e = S.run_gh(["api", f"repos/{repo}/releases/{rid}/assets?per_page=100", "--paginate", "--jq",
                            '.[] | select(.state != "uploaded") | [.id, .name] | @tsv'])
    return [tuple(line.split("\t", 1)) for line in out.splitlines() if line.strip()]


def move_manifests(gh, releases, work, dry_run):
    """Step 1: copy each manifest in "textbooks" to "textbooks-manifests", check the copy, then delete the original.
    Returns the number moved."""
    waiting = {n: a for n, a in releases.get(S.CATALOGUE_RELEASE, {}).items()
               if n.startswith("manifest-") and n.endswith(".json")}
    say(f"{len(waiting)} manifests wait in the textbooks release.")
    if dry_run or not waiting:
        for n in sorted(waiting):
            say(f"  would move {n}")
        return 0
    gh.create(S.MANIFEST_RELEASE, *S.release_text(S.MANIFEST_RELEASE))
    os.makedirs(work, exist_ok=True)
    moved = 0
    for name, a in sorted(waiting.items()):
        local = os.path.join(work, name)
        want = (a.get("digest") or "").replace("sha256:", "")
        if not gh.download(S.CATALOGUE_RELEASE, name, local) or (want and S.sha256_of(local) != want):
            say(f"  {name}: the download did not match; left where it is")
            continue
        ok, err = gh.upload(S.MANIFEST_RELEASE, local)
        copy = gh.releases().get(S.MANIFEST_RELEASE, {}).get(name) if ok else None
        if not copy or copy.get("size") != a.get("size") or (want and copy.get("digest", "").replace("sha256:", "")
                                                               != want):
            say(f"  {name}: the copy could not be checked ({err.strip()[-200:]}); left where it is")
            continue
        gh.delete(S.CATALOGUE_RELEASE, name)
        moved += 1
        say(f"  moved {name} (checked: {a.get('size')} bytes, SHA-256 {want[:12]}...)")
    return moved


def remove_broken(gh, repo, dry_run):
    """Step 1b: delete the half-uploaded files of the textbooks release."""
    broken = broken_files(repo, S.CATALOGUE_RELEASE)
    for _id, name in broken:
        say(f"  {'would delete' if dry_run else 'deleting'} the half-uploaded file {name}")
        if not dry_run:
            gh.delete(S.CATALOGUE_RELEASE, name)
    return len(broken)


def needed_zims(base, releases):
    """[(release, file)] of the book files no saved catalogue lists and whose book it does not know: those are read
    from their own ZIM files, so they are downloaded."""
    listed, names = set(), {b["name"] for b in base.get("books", [])}
    for b in base.get("books", []):
        for v in b.get("versions") or [{"file": b["file"], "url": b["url"]}]:
            listed.add((R.release_of(v["url"]), v["file"]))
    return sorted((tag, n) for tag, files in releases.items() for n in files
                  if n.endswith(".zim") and (tag, n) not in listed and S.book_name_of(n) not in names)


def known_keys():
    """Every key the code can build (tools/library_inventory.py books), [] when it cannot be read."""
    out = subprocess.run([sys.executable, os.path.join(HERE, "library_inventory.py"), "books"], capture_output=True,
                         text=True, cwd=ROOT, timeout=1200)
    try:
        return json.loads(out.stdout).get("keys", [])
    except ValueError:
        return []


def check(catalogue, releases):
    """Raise S.ShelfError unless the catalogue has books and every address in it is a file that exists."""
    if not S.catalogue_ok(catalogue):
        raise S.ShelfError("The rebuilt catalogue has no books; nothing was published.")
    missing = []
    for b in catalogue["books"]:
        for url in [b["url"]] + [v["url"] for v in b.get("versions") or []]:
            tag, _sep, name = url.split("/download/")[-1].partition("/")
            if name not in releases.get(tag, {}):
                missing.append(url)
    if missing:
        raise S.ShelfError(f"{len(missing)} addresses in the rebuilt catalogue are not files (first: {missing[0]}); "
                           "nothing was published.")


def batches(keys):
    """The keys as comma-separated batches of at most BATCH."""
    return [",".join(keys[i:i + BATCH]) for i in range(0, len(keys), BATCH)]


def main(argv=None):
    """The command line (see the module docstring)."""
    p = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    p.add_argument("--out", default="build/repair")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--repo", default=os.environ.get("GH_REPO") or S.REPO)
    a = p.parse_args(argv)
    gh = S.GitHub(a.repo)
    os.makedirs(a.out, exist_ok=True)
    try:
        releases = gh.releases()
        say(f"The textbooks release holds {len(releases.get(S.CATALOGUE_RELEASE, {}))} files.")
        moved = move_manifests(gh, releases, os.path.join(a.out, "moving"), a.dry_run)
        broken = remove_broken(gh, a.repo, a.dry_run)
        releases = gh.releases()
        # every waiting manifest (moved ones in textbooks-manifests; in a dry run still in textbooks)
        mdir = os.path.join(a.out, "manifests")
        S.collect_manifests(gh, mdir)
        with lzma.open(BASE, "rt", encoding="utf-8") as f:
            base = json.load(f)
        with open(FILE_KEYS, encoding="utf-8") as f:
            keys = json.load(f)
        zdir = os.path.join(a.out, "zims")
        os.makedirs(zdir, exist_ok=True)
        need = needed_zims(base, releases)
        say(f"Reading {len(need)} book files that no saved catalogue lists...")
        for tag, name in need:
            if not os.path.exists(os.path.join(zdir, name)) and not gh.download(tag, name, os.path.join(zdir, name)):
                say(f"  {tag}/{name} could not be downloaded; it is left out of the catalogue for now")
        assets = {t: {n: {"size": x.get("size"), "digest": x.get("digest"), "created": x.get("created")}
                      for n, x in files.items()} for t, files in releases.items()}
        manifests = sorted(glob.glob(os.path.join(mdir, "manifest-*.json")))
        catalogue, rebuild, report = R.recover(base, assets, zdir, manifests, keys, known_keys())
        check(catalogue, releases)
        refresh = sorted({b["key"] for b in catalogue["books"] if b.get("recovered") and b.get("key")})
        restore = [k for k in rebuild if k not in set(refresh)]
        path = os.path.join(a.out, "textbooks.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(catalogue, f, indent=1, ensure_ascii=False)
        for name, keys_ in (("rebuild-keys.txt", restore), ("refresh-keys.txt", refresh)):
            with open(os.path.join(a.out, name), "w", encoding="utf-8") as f:
                f.write("\n\n".join(batches(keys_)) + "\n")
        with open(os.path.join(a.out, "recovery-report.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(report) + "\n")
        recovered = sum(1 for b in catalogue["books"] if b.get("recovered"))
        say(f"Rebuilt catalogue: {len(catalogue['books'])} books ({recovered} listed from their own files); "
            f"{len(restore)} keys to build again for lost books, {len(refresh)} to refresh recovered records.")
        if a.dry_run:
            say(f"Dry run: nothing changed on GitHub ({moved} moved, {broken} broken files found).")
        else:
            S.publish_catalogue(gh, path)
        summary = os.environ.get("GITHUB_STEP_SUMMARY")
        if summary:
            with open(summary, "a", encoding="utf-8") as f:
                f.write(f"## Textbooks repair{' (dry run)' if a.dry_run else ''}\n\n"
                        f"- Catalogue: {len(catalogue['books'])} books ({recovered} listed from their own files)"
                        f"{'' if a.dry_run else ', published and checked'}.\n"
                        f"- Manifests moved to textbooks-manifests: {moved}; half-uploaded files: {broken}.\n"
                        f"- Keys to build again (paste one batch at a time into Build textbooks > keys):\n\n")
                for title, keys_ in (("Lost books", restore), ("Recovered records", refresh)):
                    for i, b in enumerate(batches(keys_), 1):
                        f.write(f"{title}, batch {i}:\n\n```\n{b}\n```\n\n")
    except S.ShelfError as e:
        say(f"::error::{e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
