# Updating & Releasing (maintainer guide)

The `.dlpk` is a **build artifact**. Never hand-edit a distributed `.dlpk`. Edit the
source in `src/`, bump the version, rebuild, smoke-test, release.

## The loop

```
edit src/config/*  (or src/*.py)
  -> bump VERSION + __version__ + CHANGELOG.md
  -> python build/build_dlpk.py
  -> SMOKE-TEST the .dlpk in ArcGIS Pro
  -> commit + tag + GitHub Release  (and/or replace the hosted file)
```

## 1. Make the change

Most changes are **config, not code**:

| To change… | Edit |
|---|---|
| What gets extracted (fields, instructions, document type) | `src/config/extraction_prompt.md` |
| Output attribute-table schema | `src/config/output_fields.json` |
| Default model / fallback / max tokens / temperature | `src/config/settings.json` |
| Framework behavior (parsing, batching, error handling) | `src/SoilBoringExtractor.py` |

**Re-targeting to a different document type** (e.g. environmental Phase I, utility
as-builts): rewrite `extraction_prompt.md` to describe that document and its fields,
update `output_fields.json` to match, bump a **minor** version, rebuild. The plumbing
carries over unchanged. (This is the "prompt + schema are the two things you change"
thesis from the blog, made concrete.)

> Keeping the prompt and the output fields **in sync** matters: a field the prompt
> produces but the schema omits won't appear in the table, and vice-versa.

## 2. Bump the version

Update all three to the same value:
- `VERSION`
- `__version__` in `src/SoilBoringExtractor.py`
- a new section in `CHANGELOG.md`

Semver: schema/required-arg break = **major**; new optional arg/capability = **minor**;
prompt/model/bugfix = **patch**.

## 3. Build

```bash
"C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe" build/build_dlpk.py
```

The script validates the `.emd` and bundled JSON, then writes artifacts named by the
default provider (from `config/settings.json`) — e.g.
`dist/SoilBoringExtractor-Anthropic-v<VERSION>.dlpk` and
`dist/SoilBoringExtractor-Anthropic.dlpk`.

### Provider variants (turnkey per-provider files)

To hand a customer a file whose **default Provider** is already set (so they only
enter their API key), build a variant:

```bash
python build/build_dlpk.py --provider openai   # -> dist/SoilBoringExtractor-OpenAI-v<VERSION>.dlpk (+ stable name)
python build/build_dlpk.py --provider gemini   # -> dist/SoilBoringExtractor-Gemini-v<VERSION>.dlpk
python build/build_dlpk.py                      # default (Anthropic) -> dist/SoilBoringExtractor-Anthropic-v<VERSION>.dlpk
```

A variant is identical to the base package except for the top-level `provider` field
written into the bundled `config/settings.json`. The end user can still switch providers
at run time in Model Arguments — the variant only changes the default. Before sending a
variant, confirm that provider's default **model** in `config/settings.json` is one your
customer's key can access (the `openai`/`gemini` defaults are placeholders).

## 4. Smoke-test in ArcGIS Pro (do not skip)

The build cannot verify ArcGIS runtime behavior. Before distributing, in Pro:

1. Point **Process Text Using AI Model** at the new `.dlpk`.
2. Confirm **all Model Arguments render** (Claude API Key, Claude Model, Fallback Model,
   Prompt File, Output Fields File).
3. Run against **1–2 known PDFs** and confirm the output matches the prior version
   (or your intended change).
4. Confirm the bundled `config/` is being read — the tool log prints
   `SoilBoringExtractor v<VERSION>` and `Using Claude model: …`. If a config edit
   didn't take effect, the package may not be reading its bundled `config/` folder from
   the unpacked location; verify and report.

> First time only: also confirm the renamed class (`SoilBoringExtractor`) loads. The
> original working package used the class name `IncidentReports`; if the tool fails to
> find the inference class, that's the first thing to check.

## 5. Release

- **GitHub:** commit, tag `v<VERSION>`, create a Release, attach
  `SoilBoringExtractor-<Provider>-v<VERSION>.dlpk`. Customers download a known, immutable version.
- **Hosted auto-update:** replace the hosted file with `SoilBoringExtractor-<Provider>.dlpk`
  (stable name). See [REMOTE-HOSTING.md](REMOTE-HOSTING.md).

Tell customers what changed (link the CHANGELOG entry). If the output schema changed,
call it out — their downstream maps/layers may need updating.
