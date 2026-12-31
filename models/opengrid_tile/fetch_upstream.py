"""
Download the official openGrid files listed in upstream_manifest.json into
upstream/, unmodified, and record their sha256 in upstream/SOURCES.json.

Uses the public Printables GraphQL download-link endpoint (no login). Files
already present with the recorded hash are skipped; a changed upstream file
is reported, never silently replaced (use --force to accept the new one).

Run:  .venv\\Scripts\\python models\\opengrid_tile\\fetch_upstream.py [--force]
"""
import datetime
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

MODEL_DIR = Path(__file__).resolve().parent
UP = MODEL_DIR / "upstream"
API = "https://api.printables.com/graphql/"
UA = {"User-Agent": "3d_llm-fetch/1.0", "Content-Type": "application/json"}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download_link(print_id, file_id, ftype):
    q = ("mutation { getDownloadLink(id: %s, printId: %s, fileType: %s, "
         "source: model_detail) { ok errors { field messages } output { link } } }"
         % (file_id, print_id, ftype))
    req = urllib.request.Request(API, data=json.dumps({"query": q}).encode(), headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        res = json.load(r)["data"]["getDownloadLink"]
    if not res["ok"]:
        raise RuntimeError(f"no link for {file_id}: {res['errors']}")
    return res["output"]["link"]


def main():
    force = "--force" in sys.argv
    man = json.loads((MODEL_DIR / "upstream_manifest.json").read_text(encoding="utf-8"))
    UP.mkdir(exist_ok=True)
    rec_path = UP / "SOURCES.json"
    rec = json.loads(rec_path.read_text(encoding="utf-8")) if rec_path.exists() else {}
    bad = 0
    for f in man["files"]:
        dst = UP / f["name"]
        old = rec.get(f["name"])
        if dst.exists() and old and sha256(dst) == old["sha256"] and not force:
            print(f"[OK] {f['name']} (cached)")
            continue
        link = download_link(f["print"], f["id"], f["type"])
        req = urllib.request.Request(link, headers={"User-Agent": UA["User-Agent"]})
        with urllib.request.urlopen(req, timeout=300) as r:
            data = r.read()
        digest = hashlib.sha256(data).hexdigest()
        if old and old["sha256"] != digest and not force:
            print(f"[!] {f['name']}: upstream changed ({old['sha256'][:12]} -> {digest[:12]}); "
                  "kept the old file. Re-run with --force to accept.")
            bad += 1
            continue
        dst.write_bytes(data)
        src = man["sources"][f["print"]]
        rec[f["name"]] = {
            "printables_model": src["url"],
            "printables_file_id": f["id"],
            "author": src["author"],
            "license": src["license"],
            "role": f["role"],
            "bytes": len(data),
            "sha256": digest,
            "downloaded": datetime.date.today().isoformat(),
        }
        print(f"[OK] {f['name']} {len(data)} bytes")
    rec_path.write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
