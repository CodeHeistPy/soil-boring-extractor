# Changelog

All notable changes to the Soil Boring Log Extractor `.dlpk`. This project follows
[Semantic Versioning](https://semver.org/): `MAJOR.MINOR.PATCH`.

- **MAJOR** — output schema or required Model Arguments change in a breaking way.
- **MINOR** — new capability or new optional Model Argument, backward compatible.
- **PATCH** — prompt tuning, model default change, bug fix; same schema.

Keep this in sync with the `VERSION` file and `__version__` in
`src/SoilBoringExtractor.py`.

## [1.3.1] — 2026-07-31

### Changed
- **Provider-neutral continuity pass** across docs and the tool's user-facing strings, to
  match multi-provider support (v1.1+): the inference class `description` no longer reads
  "Uses Anthropic Claude … linked in a feature class" — it names all four providers and
  drops the feature-class-only phrasing; the **API Key** argument description now lists the
  Azure key too. README / CUSTOMER-SETUP / API-KEY-SETUP / OUTREACH-EMAIL: "Anthropic API
  key" → "your provider's key", and provider enumerations now include **Azure**.
- CUSTOMER-SETUP intro reflects folder-or-table input; README intro provider list and blog
  title updated.
- Removed the internal `BLOG-ALIGNMENT.md` and blog references from the published repo
  (kept locally, gitignored); a link to the published post can be added later.

No functional change — cosmetic strings and documentation only.

## [1.3.0] — 2026-07-27

### Added
- **Built-in PDF page-range chunking.** New **Pages Per Chunk** Model Argument (and
  `pages_per_chunk` in `settings.json`; default `0` = whole PDF). When > 0, each PDF is
  split in memory into consecutive N-page chunks via `pypdf`, each sent to the model
  separately, and the extracted layer records are combined — turning the field workaround
  for token-truncation on large / multi-borehole PDFs into a first-class feature. Falls
  back to whole-PDF if `pypdf` is unavailable or a split fails. Tip: align the chunk size
  with your logs (pages per boring) so a single borehole isn't split across chunks.

### Changed
- `predict()` now iterates flattened `(source_pdf, base64, chunk_label)` work items; tool
  messages show the chunk label (e.g. `[p1-2]`). Whole-PDF behavior is unchanged at the
  default `pages_per_chunk = 0`.

## [1.2.0] — 2026-07-27

### Added
- **Azure OpenAI / Azure AI Foundry provider** (`azure`). Same chat-completions body as
  OpenAI, but the **`api-key`** auth header (not `Authorization: Bearer`) and a
  user-supplied full Azure deployment endpoint
  (`…/openai/deployments/<deployment>/chat/completions?api-version=…`). New **API Endpoint
  (azure)** Model Argument; `getConfiguration` requires an endpoint when `provider=azure`.
  Field-validated: a tester ran the OpenAI variant against **Azure GPT-5.4** on ArcGIS Pro
  3.5.6 after only swapping the auth header + endpoint — now built in, no hand-patching.
- Raised the truncation-retry ceiling to **32768** (`MAX_TOKENS_CEILING`, was 16000).

### Notes
- **Large / multi-borehole PDFs** can exceed a single response and truncate the JSON. The
  reliable fix is to split the source PDF into smaller **page ranges** and process each
  (see `docs/COMPATIBILITY.md`). In-package chunking is a candidate future enhancement.
- **Running on ArcGIS Pro 3.5.6:** the geoprocessing tool UI is broken (see COMPATIBILITY),
  but the `.dlpk` runs from an **ArcGIS Pro Notebook** via the arcgis.learn text API
  (`TextModelExtension.from_model()`), which bypasses the tool-UI validation. Requires the
  Esri Deep Learning Frameworks installed. Confirmed by a tester.
- Extraction quality varies by log format; other firms' logs (e.g. CTL) may need prompt /
  output-field tuning — edit `config/extraction_prompt.md` + `config/output_fields.json`.

## [1.1.0] — 2026-07-23

### Added
- **Multi-provider support.** The end user picks **Provider** (`anthropic`, `openai`,
  or `gemini`) + **Model** + a matching **API Key** at runtime, all as Model Arguments —
  no dlpk editing. A provider-adapter layer handles each provider's endpoint, auth
  header, PDF embedding, JSON-mode, and response shape:
  - Anthropic — `/v1/messages`, `x-api-key`, base64 `document` block (unchanged/proven).
  - OpenAI — `/v1/chat/completions`, `Authorization: Bearer`, `{type:"file"}` base64
    data-URI, `max_completion_tokens`, `response_format:{type:"json_object"}`.
  - Gemini — `:generateContent?key=`, `inline_data` base64 PDF, `system_instruction`,
    `generationConfig.responseMimeType:"application/json"`.
- Per-provider defaults (endpoint, model, fallback, max_tokens, temperature) in
  `config/settings.json` (now a `providers` map), overridable at runtime; endpoints are
  config-driven so a provider API change can be corrected without a code edit.

### Changed
- `getParameterInfo` adds the **Provider** argument and renames the provider-specific
  labels: "Claude API Key" → **API Key**, "Claude Model" → **Model**.
- `settings.json` restructured from flat keys to `{provider, providers:{...}}`
  (deep-merged over embedded defaults; a partial provider block inherits missing keys).

### Notes / verify
- OpenAI and Gemini paths are implemented against each provider's **current** documented
  PDF-input format but have **not** been run against a live key here — smoke-test each
  provider you intend to use (same as the Anthropic Pro smoke test). PDF support and
  size limits differ per provider (Anthropic ~32 MB request; Gemini inline up to 50 MB /
  1000 pages; OpenAI via the file content part).
- The bundled `openai`/`gemini` default model ids are placeholders — set them to a model
  your key can access. The Anthropic default (`claude-sonnet-4-6`) is verified current.

## [1.0.0] — 2026-07-23

First versioned, source-controlled release. Repackages the working
`soil_claude.dlpk` as a maintainable, shareable project.

### Added
- **Externalized configuration** bundled in the `.dlpk` (`config/settings.json`,
  `config/extraction_prompt.md`, `config/output_fields.json`), loaded at runtime with
  fallback to embedded defaults. Re-target the package by editing config, not code.
- **End-user Model Arguments** exposed via `getParameterInfo`: Claude Model, Fallback
  Model, Prompt File (optional), Output Fields File (optional) — alongside the existing
  Claude API Key. End users configure the tool without opening the `.dlpk`.
- **Runtime precedence**: tool Model Argument → bundled `config/` → embedded default.
- `build/build_dlpk.py` — deterministic, versioned build (stdlib only); validates the
  `.emd` and bundled JSON before packaging.
- Documentation set under `docs/` (customer setup, API-key setup, updating, remote
  hosting, blog alignment).

### Changed
- Renamed the inference class/files from `IncidentReports` to `SoilBoringExtractor`
  (the original carried a vestigial name from the Esri sample). The `.emd`
  `InferenceFunction` and class name were renamed together.
- `max_tokens`, `temperature`, model, and `anthropic-version` now come from config;
  `temperature` is omitted from the request when `null` (keeps the package compatible
  with models that reject sampling parameters).

### Preserved (intentionally unchanged)
- The extraction/parsing logic in `predict()` is byte-for-byte the proven behavior.
- Default model `claude-sonnet-4-6`, fallback `claude-haiku-4-5`.
- The known depth unit-label mismatch (`(m)` aliases on foot-named fields) is carried
  over as-is; see README "Known items to confirm."

### Verify before distributing
- Smoke-test the built `.dlpk` in ArcGIS Pro (Advanced license). Confirm the extra
  Model Arguments render, and that the bundled `config/` is read from inside the
  unpacked package. See `docs/UPDATING.md`.
