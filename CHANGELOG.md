# Changelog

All notable changes to the Soil Boring Log Extractor `.dlpk`. This project follows
[Semantic Versioning](https://semver.org/): `MAJOR.MINOR.PATCH`.

- **MAJOR** — output schema or required Model Arguments change in a breaking way.
- **MINOR** — new capability or new optional Model Argument, backward compatible.
- **PATCH** — prompt tuning, model default change, bug fix; same schema.

Keep this in sync with the `VERSION` file and `__version__` in
`src/SoilBoringExtractor.py`.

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
