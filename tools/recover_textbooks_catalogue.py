"""Put the textbooks catalogue (textbooks.json) back together after it was lost, from what still exists.

What happened, in plain words: on 28 November 2026 the release "textbooks" reached GitHub's limit of 1,000 files.
textbooks.json could not be uploaded any more, so it disappeared; the next merges started from "0 books" and their
clean-up step deleted every book older than two days that the short catalogue did not list. textbooks/shelves.py
now prevents all of that. This tool makes the best catalogue possible from what is left:

  1. An older full catalogue (--base): the books it lists are kept, each with only the versions whose files still
     exist; a book whose newest file is gone gets its newest remaining version back as the current one; a book with
     no file left is taken out, and its build key is written to the rebuild list.
  2. Book files no catalogue lists (found in the releases):
       - a newer file of a book the old catalogue lists: added as that book's newest version (the old record's
         licence, credit, originals and so on are kept, the file's own size, SHA-256 and page count are used);
       - a book the old catalogue does not know: a record is made from the book file itself (its title, licence,
         publisher, language, description, source, group and page count are written inside every ZIM file we
         make), marked "recovered": true with an empty fingerprint, and its key goes on the rebuild list so the
         next build writes its full record again.
  3. The manifests still waiting (--manifests): merged last, exactly as the workflow's merge does.
  4. "pieces_done" (the backfill's list of finished pieces): pieces whose books are gone are taken out (the
     backfill builds them again); pieces with a recovered book are put in.

It never deletes or uploads anything: it writes textbooks.json, rebuild-keys.txt (keys whose newest book file is
gone), refresh-keys.txt (keys of the books recovered from their files) and recovery-report.txt into --out.
Publishing is done with textbooks/shelves.py publish (which checks the result at its address).

Use:
  python tools/recover_textbooks_catalogue.py --base old-textbooks.json --assets assets.json \
      --zims folder-of-zim-files --manifests folder-of-manifests --keys file-keys.json --out recovered
  assets.json: {release: {file name: {"size", "digest", "created"}}} (shelves.GitHub().releases() gives it);
  file-keys.json: {file name: build key} where known (from the build jobs' logs); folder-of-zim-files: copies of
  the book files that no catalogue lists (only those are read).
"""

import argparse
import glob
import json
import lzma
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "textbooks"))

import build_textbooks as B  # noqa: E402
import shelves as S  # noqa: E402

RECOVERED_NOTE = ("Recovered on 28 November 2026 from the book file, after the catalogue was lost; the next build "
                  "of this book writes its full record again.")


# ====================================================================== reading our own ZIM files

def _cluster_blobs(data, compression):
    """The blobs of one cluster's bytes (after its first byte) as a list of bytes."""
    if compression == 5:
        import zstandard
        data = zstandard.ZstdDecompressor().decompressobj().decompress(data)
    elif compression == 4:
        data = lzma.LZMADecompressor().decompress(data)
    first = struct.unpack_from("<I", data, 0)[0]
    offsets = [struct.unpack_from("<I", data, 4 * i)[0] for i in range(first // 4)]
    return [data[offsets[i]:offsets[i + 1]] for i in range(len(offsets) - 1)]


def read_zim(path):
    """{"metadata": {name: text}, "index_title": the welcome page's title, "front": number of front articles} of a
    ZIM file written by textbooks/zimwrite.py (version 6: namespaces C, M, W, X)."""
    with open(path, "rb") as f:
        data = f.read()
    (magic, _major, _minor, _uuid, entries, clusters, url_ptr, _title_ptr, cluster_ptr, _mime, _main, _layout,
     _check) = struct.unpack_from("<IHH16sIIQQQQIIQ", data, 0)
    if magic != 72173914:
        raise ValueError(f"{os.path.basename(path)} is not a ZIM file")
    cpos = [struct.unpack_from("<Q", data, cluster_ptr + 8 * i)[0] for i in range(clusters)]
    cache = {}

    def blob(cluster, number):
        """One blob of a cluster."""
        if cluster not in cache:
            start = cpos[cluster]
            end = cpos[cluster + 1] if cluster + 1 < clusters else len(data)
            cache[cluster] = _cluster_blobs(data[start + 1:end], data[start] & 0x0F)
        return cache[cluster][number]

    found = {"metadata": {}, "index_title": "", "front": 0}
    for i in range(entries):
        pos = struct.unpack_from("<Q", data, url_ptr + 8 * i)[0]
        mime, extra, namespace = struct.unpack_from("<HBc", data, pos)
        if mime == 0xFFFF:
            continue                                        # a redirect
        cluster, number = struct.unpack_from("<II", data, pos + 8)
        rest = data[pos + 16:]
        url, _sep, rest = rest.partition(b"\0")
        title = rest.partition(b"\0")[0]
        url = url.decode("utf-8", "replace")
        if namespace == b"M" and not url.startswith("Illustration"):
            found["metadata"][url] = blob(cluster, number).decode("utf-8", "replace")
        elif namespace == b"C" and url == "index":
            found["index_title"] = title.decode("utf-8", "replace") or url
        elif namespace == b"X" and url == "listing/titleOrdered/v1":
            found["front"] = len(blob(cluster, number)) // 4
    return found


# ====================================================================== records

def release_of(url):
    """The release named in a download address."""
    return url.split("/download/")[-1].split("/")[0] if "/download/" in url else ""


def date_of(file, created=""):
    """The build date in a file name ("a.2026-11-27.zim" or "a_2026-11.zim"), else the upload date."""
    m = re.search(r"\.(\d{4}-\d{2}-\d{2})\.zim$", file)
    if m:
        return m.group(1)
    return (created or "")[:10]


def guess_key(file, keys, known_keys):
    """The build key of a book file: from the build logs (keys), else "<prefix>:<rest of its name>" when the code
    knows such a key ("lopen_braille_usuel_1920" -> "lopen:braille_usuel_1920"), else ""."""
    if file in keys:
        return keys[file]
    name = S.book_name_of(file)
    prefix, _sep, rest = name.partition("_")
    for key in (f"{prefix}:{rest}", f"{prefix}:{name}"):
        if key in known_keys:
            return key
    plain = {}
    for key in known_keys:                     # "lopen:freedict:afr-eng" is the book "lopen_freedict_afr_eng";
        parts = key.split(":")                 # "lopen:wpcourse:kiche" the book "lopen_kiche"
        for form in (parts, parts[:1] + parts[2:]):
            plain.setdefault("_".join(form).replace("-", "_"), set()).add(key)
    found = plain.get(name, set())
    return next(iter(found)) if len(found) == 1 else ""


def record_from_zim(path, release, asset, key):
    """A catalogue record made from one of our ZIM files (see the module docstring), marked recovered."""
    z = read_zim(path)
    m = z["metadata"]
    file = os.path.basename(path)
    licence, _sep, licence_url = (m.get("License") or "").rpartition(" ")
    if not licence_url.startswith("http"):
        licence, licence_url = (m.get("License") or "").strip(), ""
    tags = dict(t.split(":", 1) for t in (m.get("Tags") or "").split(";") if t.startswith("_category:"))
    subject = [t for t in (m.get("Tags") or "").split(";") if t and not t.startswith("_")]
    personal = release.startswith("personal-")
    entry = {
        "id": file[:-4], "name": m.get("Name") or S.book_name_of(file), "title": z["index_title"] or m.get("Title", ""),
        "subject": subject[0].replace("-", " ") if subject else "", "level": "reference",
        "group": tags.get("_category", "") or "reference", "publisher": m.get("Creator", ""),
        "credit": m.get("Creator", ""), "country": "", "licence": licence, "licence_url": licence_url,
        "licence_kind": B.licence_kind(licence), "licence_text": B.licence_words(licence, False, personal),
        "unchanged": False, "personal_use": personal, "version": "", "language": m.get("Language", "eng"),
        "flavour": m.get("Flavour", ""), "date": m.get("Date") or date_of(file, asset.get("created")),
        "published": "", "region": "", "size": int(asset.get("size") or os.path.getsize(path)),
        "sha256": (asset.get("digest") or "").replace("sha256:", "") or S.sha256_of(path),
        "article_count": z["front"], "file": file, "url": f"{S.BASE}/{release}/{file}", "release": release,
        "description": m.get("LongDescription") or m.get("Description", ""), "source": m.get("Source", ""),
        "authors": [], "original_pdf": {}, "original_epub": {}, "practice_note": "", "grades": "",
        "key": key, "fingerprint": "", "content_sha256": "", "recovered": True, "recovered_note": RECOVERED_NOTE,
    }
    return entry


def version_record(file, release, asset, built, note):
    """A "versions" record for a file found in a release."""
    return {"file": file, "url": f"{S.BASE}/{release}/{file}", "size": int(asset.get("size") or 0),
            "sha256": (asset.get("digest") or "").replace("sha256:", ""), "content_sha256": "", "published": "",
            "built": built, "change_note": note}


def recover(base, assets, zim_dir, manifests, keys, known_keys=()):
    """(catalogue, rebuild keys, report lines) - see the module docstring. assets: {release: {name: asset}}."""
    report = []
    where = {(tag, name): a for tag, files in assets.items() for name, a in files.items()}
    books, rebuild, gone_keys = {}, set(), set()
    listed, templates = set(), {}
    for b in base.get("books", []):
        versions = list(b.get("versions") or [{"file": b["file"], "url": b["url"], "size": b.get("size"),
                                               "sha256": b.get("sha256"), "built": b.get("date", "")}])
        for v in versions:
            listed.add((release_of(v["url"]), v["file"]))
        kept = [v for v in versions if (release_of(v["url"]), v["file"]) in where]
        if not kept:
            templates[b["name"]] = b             # a newer file of it may still exist (below)
            if b.get("key"):
                rebuild.add(b["key"])
                gone_keys.add(b["key"])
            report.append(f"gone: {b['name']} ({b.get('key', '')})")
            continue
        entry = dict(b, versions=kept)
        if (release_of(b["url"]), b["file"]) not in where:      # its newest file is gone: the newest left
            top = kept[0]
            entry.update(file=top["file"], url=top["url"], id=top["file"][:-4], size=top.get("size", b.get("size")),
                         sha256=top.get("sha256", b.get("sha256")), date=top.get("built") or b.get("date", ""),
                         release=release_of(top["url"]))
            if b.get("key"):
                rebuild.add(b["key"])
            report.append(f"older version made current: {b['name']}")
        books[entry["name"]] = entry
    known_names = set(books)
    for (tag, name), a in sorted(where.items()):
        if not name.endswith(".zim") or (tag, name) in listed:
            continue
        book = S.book_name_of(name)
        built = date_of(name, a.get("created"))
        if book not in known_names and book in templates:    # its listed files are gone, but this newer one is not
            t = templates[book]
            books[book] = dict(t, versions=[])
            known_names.add(book)
            rebuild.discard(t.get("key"))
            gone_keys.discard(t.get("key"))
            report.append(f"kept with a newer file: {book}")
        if book in known_names:
            b = books[book]
            v = version_record(name, tag, a, built, "Rebuilt (recovered: the catalogue that listed it was lost)")
            versions = sorted([v] + list(b["versions"]), key=lambda x: (x.get("built", ""), x["file"]), reverse=True)
            b["versions"] = versions
            if versions[0]["file"] == name:
                path = os.path.join(zim_dir or "", name)
                count = read_zim(path)["front"] if zim_dir and os.path.exists(path) else b.get("article_count", 0)
                b.update(file=name, url=v["url"], id=name[:-4], size=v["size"], sha256=v["sha256"], date=built,
                         release=tag, article_count=count, content_sha256="")
            report.append(f"newer file added: {name}")
            continue
        path = os.path.join(zim_dir or "", name)
        if not zim_dir or not os.path.exists(path):
            report.append(f"not read (no copy given): {tag}/{name}")
            continue
        key = guess_key(name, keys, set(known_keys))
        try:
            entry = record_from_zim(path, tag, a, key)
        except (ValueError, struct.error, OSError) as e:
            report.append(f"could not be read: {name} ({e})")
            continue
        entry["versions"] = [version_record(name, tag, a, built, "First version (recovered)")]
        if entry["name"] in books:             # two unknown files of one book: the newest is current
            other = books[entry["name"]]
            versions = sorted(other["versions"] + entry["versions"], key=lambda x: (x["built"], x["file"]),
                              reverse=True)
            entry = entry if versions[0]["file"] == name else other
            entry["versions"] = versions
        books[entry["name"]] = entry
        if key:
            rebuild.add(key)
        else:
            report.append(f"no build key known: {name}")
        report.append(f"recovered from the book file: {name}")
    existing = dict(base, books=list(books.values()))
    done = set(base.get("pieces_done", [])) - gone_keys
    done |= {b["key"] for b in books.values() if b.get("recovered") and str(b.get("key", "")).startswith("pub:")}
    existing["pieces_done"] = sorted(done)
    catalogue = B.merge(sorted(manifests), existing, robots=None)
    built_now = {b["key"] for b in catalogue["books"] if not b.get("recovered") and b.get("key")}
    return B.hide_keys_in(catalogue), sorted(rebuild - built_now), report


def main(argv=None):
    """The command line (see the module docstring)."""
    p = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    p.add_argument("--base", required=True, help="an older full textbooks.json")
    p.add_argument("--assets", required=True, help="JSON {release: {file: {size, digest, created}}}")
    p.add_argument("--zims", default=None, help="a folder with copies of the book files no catalogue lists")
    p.add_argument("--manifests", default=None, help="a folder with the manifests still waiting")
    p.add_argument("--keys", default=None, help="JSON {file name: build key}")
    p.add_argument("--known-keys", default=None, help="JSON list of every key the code can build")
    p.add_argument("--out", required=True)
    a = p.parse_args(argv)
    with open(a.base, encoding="utf-8") as f:
        base = json.load(f)
    with open(a.assets, encoding="utf-8") as f:
        assets = json.load(f)
    keys = {}
    if a.keys:
        with open(a.keys, encoding="utf-8") as f:
            keys = json.load(f)
    known = []
    if a.known_keys:
        with open(a.known_keys, encoding="utf-8") as f:
            known = json.load(f)
    manifests = sorted(glob.glob(os.path.join(a.manifests, "manifest-*.json"))) if a.manifests else []
    catalogue, rebuild, report = recover(base, assets, a.zims, manifests, keys, known)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "textbooks.json"), "w", encoding="utf-8") as f:
        json.dump(catalogue, f, indent=1, ensure_ascii=False)
    refresh = sorted({b["key"] for b in catalogue["books"] if b.get("recovered") and b.get("key")})
    restore = [k for k in rebuild if k not in set(refresh)]
    with open(os.path.join(a.out, "rebuild-keys.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(restore) + ("\n" if restore else ""))     # books whose newest file is gone
    with open(os.path.join(a.out, "refresh-keys.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(refresh) + ("\n" if refresh else ""))     # books listed from their file only
    with open(os.path.join(a.out, "recovery-report.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(report) + "\n")
    recovered = sum(1 for b in catalogue["books"] if b.get("recovered"))
    print(f"textbooks.json: {len(catalogue['books'])} books ({recovered} recovered from their files); "
          f"{len(restore)} keys to build again to restore lost books (rebuild-keys.txt), {len(refresh)} to write "
          "the full records of the recovered ones (refresh-keys.txt).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
