# CLAUDE.md — Soil Boring Log Extractor (custom .dlpk)

> Persistent project context. Read before working in this repo.

## 1. What this is

A custom **Deep Learning Package (`.dlpk`)** for ArcGIS Pro's **Process Text Using AI
Model** tool (GeoAI → Text Analysis). It reads soil boring log **PDFs** with an LLM
provider — **Anthropic Claude** (default), **OpenAI**, **Google Gemini**, or **Azure
OpenAI / AI Foundry** — chosen by the end user at runtime, and returns a structured
feature class (one row per lithology layer) plus a GeoJSON. Origin: the working `soil_claude.dlpk` (class was
`IncidentReports`, a leftover name from the Esri sample), repackaged here as a
version-controlled, shareable project.

**Multi-provider (v1.1.0):** a provider-adapter layer (`build_provider_request` /
`parse_provider_response`, `SUPPORTED_PROVIDERS`) handles each provider's endpoint,
auth header, PDF embedding, JSON-mode, and response shape. Per-provider defaults live in
`config/settings.json` under `providers` (deep-merged over `DEFAULT_PROVIDERS`), so
endpoints/models are correctable without a code edit if a provider API drifts. Anthropic
is byte-for-byte the proven path; **OpenAI/Gemini are verified against current docs but
not yet run against a live key** — smoke-test each provider before relying on it.
**Anthropic path confirmed end-to-end in ArcGIS Pro on 2026-07-24** (v1.1.0 `.dlpk`:
Model Arguments render, renamed class loads, bundled `config/` reads, real run
produced output).

**The point of this repo is delivery**: treat `src/` as source, build a **versioned**
`.dlpk`, and make it easy to share, update, and re-target — without hand-editing a
distributed `.dlpk`.

## 2. Architecture

- `src/SoilBoringExtractor.emd` — `{"InferenceFunction": "SoilBoringExtractor.py",
  "ModelType": "ProcessText"}`. Two keys only (matches the proven package).
- `src/SoilBoringExtractor.py` — the inference class implementing the five framework
  methods: `__init__`, `initialize`, `getParameterInfo`, `getConfiguration`, `predict`.
- `src/config/` — externalized configuration bundled into the `.dlpk`:
  `settings.json` (model/fallback/max_tokens/temperature/endpoint),
  `extraction_prompt.md` (the system prompt = domain knowledge),
  `output_fields.json` (output attribute schema).
- `build/build_dlpk.py` — stdlib-only build → `dist/*.dlpk`.

**Runtime config precedence:** tool Model Argument (kwargs) → bundled `config/` →
embedded default constant. Config loading is defensive: a missing/broken config file
falls back to the embedded default and logs a warning; it never breaks a run.

## 3. Two tiers of configurability (design intent)

- **End user, in the Pro tool dialog, no `.dlpk` editing** — via Model Arguments
  exposed by `getParameterInfo`: Provider (anthropic/openai/gemini), API Key (required),
  Model, Fallback Model, Prompt File (optional path), Output Fields File (optional path).
- **Solution owner, rebuild a variant** — edit `config/`, bump version, run the build.
  This sets the defaults the end user sees, the extraction prompt, and the output
  schema. Re-targeting to a new document type = rewrite `extraction_prompt.md` +
  `output_fields.json`, rebuild.

## 4. How Model Arguments work (verified against the tool UI)

Whatever `getParameterInfo()` returns renders as editable **Model Arguments** rows in
the geoprocessing dialog. Each dict's `name` is the kwarg key the value arrives under in
`getConfiguration`/`predict`; `value` is the default shown; `required`/`displayName`/
`description` drive the UI. This is how end users configure the tool without opening the
package. (Confirmed from the tool dialog screenshot showing "Claude API Key" under
Model Arguments.)

## 5. Build & test

```bash
PY="C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe"
"$PY" build/build_dlpk.py          # -> dist/SoilBoringExtractor-Anthropic-v<VERSION>.dlpk (+ stable); add --provider openai|gemini for variants
"$PY" -m py_compile src/SoilBoringExtractor.py   # syntax check
```

Config-loading logic can be unit-tested off-Pro by stubbing `arcpy`/`requests`/
`pandas`/`arcgis` and exercising `load_settings` / `load_extraction_prompt` /
`load_output_fields` / `getConfiguration` (see the session that created this repo).
**Actual tool behavior requires ArcGIS Pro (Advanced license)** — always smoke-test a
build there before distributing (see `docs/UPDATING.md`).

## 6. Delivery (chosen)

- **GitHub Releases** — versioned, immutable `SoilBoringExtractor-<Provider>-v<VERSION>.dlpk`.
- **Hosted auto-update** — replace a stable-named `SoilBoringExtractor-<Provider>.dlpk`
  (AGO/Portal DLPK item, update in place). `.dlpk_remote` pointer is an option but its
  exact schema is **not publicly documented — confirm in Pro before relying on it.**
  See `docs/REMOTE-HOSTING.md`.
- Audience: **external customers**, each bringing their own provider API key.

## 7. Known gotchas / facts

- **Renamed from `IncidentReports` → `SoilBoringExtractor`** (files + class together,
  emd updated). **Confirmed working in ArcGIS Pro 2026-07-24** — the framework loads the
  renamed class and runs it end-to-end, so class discovery is not name-locked.
- **`ModelType: "ProcessText"`** matches the working package but is not in the older
  published extensibility examples (which list three earlier text-analysis types).
  Confirm against your Pro version.
- **ArcGIS Pro version matters — verified on 3.6, broken on 3.5.6.** Pro **3.5.6** ships a
  bug in the Process Text Using AI Model tool's *own* validation script
  (`tool.script.validate.py` → `_get_emd_path` → `NameError: name 'get_files' is not
  defined`) that crashes during parameter validation before any package code runs — it's
  Esri-side, fires for any `.dlpk`, and is fixed by using Pro **3.6+**. Full details:
  `docs/COMPATIBILITY.md`. The tool is new/evolving; certify the `.dlpk` per Pro version.
  **3.5.6 workaround (field-validated):** the bug is in the tool *UI* validation, not the
  runtime — run the `.dlpk` from an ArcGIS Pro **Notebook** via the arcgis.learn text API
  (`TextModelExtension.from_model()`; needs Esri Deep Learning Frameworks installed).
- **Azure OpenAI (`azure` provider):** OpenAI chat-completions body but the `api-key`
  header (not Bearer) + a user-supplied full deployment endpoint (`…/deployments/<name>/
  chat/completions?api-version=…`), required via the **API Endpoint (azure)** Model
  Argument; `getConfiguration` errors if azure has no endpoint. openai + azure share the
  request/parse path. Field-validated against Azure GPT-5.4 on 3.5.6.
- **Large PDFs truncate the JSON.** Multi-borehole PDFs can exceed one response. Fix: the
  **Pages Per Chunk** Model Argument (v1.3.0) splits each PDF into N-page chunks in memory
  via `pypdf` (`build_pdf_chunks()`), processes each, and combines the records;
  `MAX_TOKENS_CEILING = 32768` is a secondary guard. Set chunk size to your logs' pages-
  per-boring so a borehole isn't split. `predict()` iterates flattened
  `(pdf, base64, label)` work items; default `pages_per_chunk = 0` = whole-PDF (unchanged).
- **Depth unit-label mismatch**: `output_fields.json` aliases read `(m)` on
  foot-named/foot-valued fields (`FromDepthFt`, `ToDepthFt`, Ground/Water/Hole Depth).
  Carried over as-is from the original; the blog flags it. Align in config when known.
- **Model defaults**: `claude-sonnet-4-6` / `claude-haiku-4-5` are current, valid IDs.
  `temperature: 0.0` is valid for those. If a variant defaults to `claude-opus-4-8` or
  `claude-sonnet-5`, those **reject sampling params** — set `"temperature": null` in
  settings (the request omits temperature when null).
- **`.dlpk` is a plain ZIP**; the original had `.py` + `.emd` at the zip root (no
  subfolder). The build keeps files at root and adds `config/` beside them. `__file__`
  in the `.py` resolves to the unpacked location, so `config/` sits next to it.
- **Do not hand-edit a distributed `.dlpk`.** Edit `src/`, bump `VERSION` +
  `__version__` + CHANGELOG, rebuild.

## 8. Companion blog

Accompanies an Esri blog (title: *"From Stranded PDFs to a Living Map: Reading Boring Logs
with AI in ArcGIS Pro"*). A repo↔blog cross-reference is kept **locally** in
`docs/BLOG-ALIGNMENT.md` (gitignored, not published) until the blog is out — at which point
a link to the published post can be added back to the README. Scripting is an Esri R&D
collaboration; the companion blog carries the named attribution.

## 9. Working style

- **Don't break proven extraction logic.** `predict()`'s parsing is byte-for-byte the
  working behavior; changes there need a Pro smoke test and ground-truth comparison.
- **Prefer config edits over code edits** for prompts/fields/models.
- **Verify capability claims against Esri docs**, not filenames or assumptions —
  especially anything about `.dlpk_remote`, `ModelType`, and how the framework loads the
  inference class.
- Convert relative dates to absolute in notes. Update this file when you learn something.
