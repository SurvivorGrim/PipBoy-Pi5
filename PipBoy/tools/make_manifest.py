#!/usr/bin/env python3
"""Release helper: record the fingerprint (sha256) of every file in a Pip-Boy release in tools/releases.json, so
later installers can tell a file that's unchanged since some release (safe to update or remove) from one you
edited yourself.

    python3 tools/make_manifest.py RELEASE_PIPBOY_FOLDER [MANIFEST]

Fingerprints are added to what's already in the manifest (older releases are kept)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from installer import HERE, KEEP, sha256, starts, walk   # noqa: E402

if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    folder = sys.argv[1]
    manifest_path = sys.argv[2] if len(sys.argv) == 3 else os.path.join(HERE, "releases.json")
    try:
        with open(manifest_path) as f:
            manifest = json.load(f)
    except OSError:
        manifest = {"files": {}}
    with open(os.path.join(folder, "VERSION")) as f:
        version = f.read().strip()
    files = manifest["files"]
    for rel in walk(folder):
        if starts(rel, KEEP) or rel == "tools/releases.json" or rel.endswith(".pyc"):
            continue
        digests = files.setdefault(rel, [])
        digest = sha256(os.path.join(folder, rel))
        if digest not in digests:
            digests.append(digest)
    manifest["versions"] = sorted(set(manifest.get("versions", [])) | {version})
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=0, sort_keys=True)
    print("%s: %d files, versions %s" % (manifest_path, len(files), ", ".join(manifest["versions"])))
