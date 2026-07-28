#!/usr/bin/env python
"""Build a distributable .dlpk from the source in src/.

A .dlpk is just a ZIP of the inference function (.py), the model definition
(.emd), and any bundled files (here: the config/ folder). This script stages
those files, validates that the .emd points at a real .py, and writes artifacts
to dist/.

Default build (Anthropic default provider — named by provider like every artifact):
    python build/build_dlpk.py
      -> dist/SoilBoringExtractor-Anthropic-v<VERSION>.dlpk   (immutable, for a GitHub Release)
      -> dist/SoilBoringExtractor-Anthropic.dlpk             (stable name for hosting)

Provider variant (pre-set the default provider so a customer just adds their key):
    python build/build_dlpk.py --provider openai
      -> dist/SoilBoringExtractor-OpenAI-v<VERSION>.dlpk
      -> dist/SoilBoringExtractor-OpenAI.dlpk
    python build/build_dlpk.py --provider gemini    # -> ...-Gemini...

The only difference in a variant is the top-level "provider" field written into
the bundled config/settings.json. The end user can still switch providers at run
time in the tool's Model Arguments; the variant just changes the default.

Runs on stdlib only (any Python 3.8+, including ArcGIS Pro's).
"""
import argparse
import json
import os
import sys
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(REPO, "src")
DIST = os.path.join(REPO, "dist")
PKG = "SoilBoringExtractor"  # must match the .emd/.py basenames
SETTINGS_ARC = "config/settings.json"

# Display suffixes for provider variants (also the SUPPORTED_PROVIDERS set).
PROVIDER_LABEL = {"anthropic": "Anthropic", "openai": "OpenAI", "gemini": "Gemini", "azure": "Azure"}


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


def settings_with_provider(provider):
    """Read src/config/settings.json and return JSON bytes with 'provider' overridden."""
    path = os.path.join(SRC, "config", "settings.json")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if provider not in (data.get("providers") or {}):
        sys.exit(f"ERROR: provider '{provider}' has no block in config/settings.json.")
    data["provider"] = provider
    return json.dumps(data, indent=4).encode("utf-8")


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
    for _p, arc in entries:
        if arc.endswith(".json"):
            with open(_p, "r", encoding="utf-8") as f:
                try:
                    json.load(f)
                except json.JSONDecodeError as e:
                    sys.exit(f"ERROR: {arc} is not valid JSON: {e}")
    print(f"  .emd -> InferenceFunction={inf}, ModelType={emd['ModelType']}  OK")


def write_zip(out_path, entries, settings_override=None):
    if os.path.exists(out_path):
        os.remove(out_path)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        for ap, arc in entries:
            if settings_override is not None and arc == SETTINGS_ARC:
                z.writestr(arc, settings_override)
            else:
                z.write(ap, arc)
    size_kb = os.path.getsize(out_path) / 1024.0
    print(f"  wrote {os.path.relpath(out_path, REPO)}  ({size_kb:.1f} KB, {len(entries)} files)")


def main():
    parser = argparse.ArgumentParser(description="Build the SoilBoringExtractor .dlpk.")
    parser.add_argument("--provider", choices=sorted(PROVIDER_LABEL),
                        help="Pre-set the default provider and name the artifact accordingly "
                             "(e.g. --provider openai -> SoilBoringExtractor-OpenAI-v<VERSION>.dlpk).")
    args = parser.parse_args()

    version = read_version()
    os.makedirs(DIST, exist_ok=True)
    entries = collect_files()
    validate(entries)

    # Every artifact is named by its default provider (Anthropic/OpenAI/Gemini), so the
    # set is symmetric and there is no ambiguous unnamed file. Without --provider, the
    # default provider comes from config/settings.json.
    base_provider = "anthropic"
    try:
        with open(os.path.join(SRC, "config", "settings.json"), "r", encoding="utf-8") as f:
            base_provider = (json.load(f).get("provider") or "anthropic").lower()
    except Exception:
        pass
    effective_provider = (args.provider or base_provider).lower()
    suffix = "-" + PROVIDER_LABEL.get(effective_provider, effective_provider.capitalize())

    settings_override = settings_with_provider(args.provider) if args.provider else None
    print(f"Building {PKG}{suffix} v{version}  (default provider = {effective_provider})")
    for _p, arc in entries:
        print(f"  + {arc}")

    versioned = os.path.join(DIST, f"{PKG}{suffix}-v{version}.dlpk")
    stable = os.path.join(DIST, f"{PKG}{suffix}.dlpk")
    write_zip(versioned, entries, settings_override)
    write_zip(stable, entries, settings_override)

    print("\nDone. Next steps:")
    print(f"  * SMOKE-TEST {os.path.basename(versioned)} in ArcGIS Pro before distributing (see docs/UPDATING.md).")
    if args.provider:
        print(f"  * This variant defaults Provider to '{args.provider}'. Confirm the bundled default "
              f"model in config/settings.json is one your customer's key can access.")
    print(f"  * Attach the versioned .dlpk to a GitHub Release; use the stable-named file for hosting.")


if __name__ == "__main__":
    main()
