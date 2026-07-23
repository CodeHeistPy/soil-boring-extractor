#!/usr/bin/env python
"""Build a distributable .dlpk from the source in src/.

A .dlpk is just a ZIP of the inference function (.py), the model definition
(.emd), and any bundled files (here: the config/ folder). This script stages
those files, validates that the .emd points at a real .py, and writes two
artifacts to dist/:

  * SoilBoringExtractor-v<VERSION>.dlpk  -> immutable, attach to a GitHub Release
  * SoilBoringExtractor.dlpk             -> stable name for the hosted/.dlpk_remote
                                            slot (replace in place to auto-update)

Runs on stdlib only (any Python 3.8+, including ArcGIS Pro's). Usage:

    python build/build_dlpk.py
"""
import json
import os
import sys
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(REPO, "src")
DIST = os.path.join(REPO, "dist")
PKG = "SoilBoringExtractor"  # must match the .emd/.py basenames


def read_version():
    with open(os.path.join(REPO, "VERSION"), "r", encoding="utf-8") as f:
        return f.read().strip()


def collect_files():
    """Return [(absolute_path, archive_name)] for everything that goes in the .dlpk."""
    entries = []
    for name in (f"{PKG}.py", f"{PKG}.emd"):
        p = os.path.join(SRC, name)
        if not os.path.isfile(p):
            sys.exit(f"ERROR: missing required source file: {p}")
        entries.append((p, name))
    config_dir = os.path.join(SRC, "config")
    if os.path.isdir(config_dir):
        for root, _dirs, files in os.walk(config_dir):
            for fn in sorted(files):
                ap = os.path.join(root, fn)
                arc = os.path.relpath(ap, SRC).replace(os.sep, "/")
                entries.append((ap, arc))
    return entries


def validate(entries):
    """Fail loudly on the mistakes that produce a silently-broken package."""
    names = {arc for _p, arc in entries}
    emd_path = os.path.join(SRC, f"{PKG}.emd")
    with open(emd_path, "r", encoding="utf-8") as f:
        emd = json.load(f)
    inf = emd.get("InferenceFunction")
    if inf not in names:
        sys.exit(f"ERROR: .emd InferenceFunction '{inf}' is not in the package files: {sorted(names)}")
    if not emd.get("ModelType"):
        sys.exit("ERROR: .emd is missing 'ModelType'.")
    # Validate bundled JSON config parses (catches a stray comma before shipping).
    for _p, arc in entries:
        if arc.endswith(".json"):
            with open(_p, "r", encoding="utf-8") as f:
                try:
                    json.load(f)
                except json.JSONDecodeError as e:
                    sys.exit(f"ERROR: {arc} is not valid JSON: {e}")
    print(f"  .emd -> InferenceFunction={inf}, ModelType={emd['ModelType']}  OK")


def write_zip(out_path, entries):
    if os.path.exists(out_path):
        os.remove(out_path)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        for ap, arc in entries:
            z.write(ap, arc)
    size_kb = os.path.getsize(out_path) / 1024.0
    print(f"  wrote {os.path.relpath(out_path, REPO)}  ({size_kb:.1f} KB, {len(entries)} files)")


def main():
    version = read_version()
    os.makedirs(DIST, exist_ok=True)
    entries = collect_files()
    print(f"Building {PKG} v{version}")
    for _p, arc in entries:
        print(f"  + {arc}")
    validate(entries)
    versioned = os.path.join(DIST, f"{PKG}-v{version}.dlpk")
    stable = os.path.join(DIST, f"{PKG}.dlpk")
    write_zip(versioned, entries)
    write_zip(stable, entries)
    print("\nDone. Next steps:")
    print(f"  * SMOKE-TEST {os.path.relpath(versioned, REPO)} in ArcGIS Pro before distributing (see docs/UPDATING.md).")
    print(f"  * Attach {PKG}-v{version}.dlpk to a GitHub Release.")
    print(f"  * Replace the hosted file with {PKG}.dlpk for .dlpk_remote consumers (see docs/REMOTE-HOSTING.md).")


if __name__ == "__main__":
    main()
