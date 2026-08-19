# Soil Boring Log Extractor

A custom **Deep Learning Package (`.dlpk`)** for the **Process Text Using AI Model**
tool in the ArcGIS Pro GeoAI toolbox. It reads soil boring log **PDFs**, sends each to an **LLM provider** (Anthropic Claude, OpenAI, or Google
Gemini — the end user's choice), and returns a structured table or feature class — one row per
lithology layer (classification, depths, SPT, core recovery, coordinates), plus a
GeoJSON export.

This repo exists to make the `.dlpk` **easy to share, deliver, update, and
re-target** — treating the source (`.py` + `.emd` + `config/`) as the thing under
version control, and the `.dlpk` as a **built, versioned artifact**.

> Accompanies the Esri blog *"Build Your Own: Extracting Geotechnical Reports with a
> Custom AI Model in ArcGIS Pro."* See [docs/BLOG-ALIGNMENT.md](docs/BLOG-ALIGNMENT.md).

Documentation:

https://doc.esri.com/en/arcgis-pro/latest/tool-reference/geoai/process-text-using-ai-model.html?tabs=dialog

https://pro.arcgis.com/en/pro-app/3.4/tool-reference/geoai/using-third-party-language-models-with-arcgis.htm

---

## What makes this easy to share and modify

Three things people need to change are **externalized into `config/`** and bundled
inside the `.dlpk`, so you rarely edit the Python:

| File | Controls | Who changes it |
|---|---|---|
| `src/config/settings.json` | Default **provider** + per-provider endpoint/model/fallback/tokens | Solution owner (rebuild) |
| `src/config/extraction_prompt.md` | **What to extract** (the domain knowledge) | Solution owner (rebuild) |
| `src/config/output_fields.json` | Output attribute-table schema | Solution owner (rebuild) |

And the knobs an **end user** needs are exposed as **Model Arguments** right in the
geoprocessing tool — no need to open the `.dlpk` at all:

| Model Argument | Purpose |
|---|---|
| **Provider** | `anthropic`, `openai`, `gemini`, or `azure` |
| **API Key** (required) | Key for the chosen provider — each customer supplies their own |
| **Model** | Override the default model for this run |
| **Fallback Model** | Model used if the primary is unavailable (same provider) |
| **API Endpoint (azure)** | Required for `azure`: full Azure chat-completions URL (deployment + api-version) |
| **Pages Per Chunk** (optional) | Split large / multi-borehole PDFs into N-page chunks to avoid truncation (0 = whole PDF) |
| **Prompt File** (optional) | Point at a different prompt `.md`/`.txt` on disk for this run |
| **Output Fields File** (optional) | Point at a different field-schema JSON for this run |

> **Providers.** Anthropic is the proven default. **Azure OpenAI** (`azure`) is
> field-validated (a tester ran it against Azure GPT-5.4). OpenAI and Gemini are built to
> each provider's current PDF-input format but should get a live smoke test before you
> rely on them; PDF support and limits differ by provider. See
> [docs/API-KEY-SETUP.md](docs/API-KEY-SETUP.md).

Precedence at runtime: **tool Model Argument → bundled `config/` → embedded default.**
A missing config file always falls back to the embedded default, so the package can
never be bricked by a bad edit.

---

## Repository layout

```
soil-boring-extractor/
├── VERSION                      current semver, stamped into the package
├── CHANGELOG.md
├── README.md  CLAUDE.md
├── src/
│   ├── SoilBoringExtractor.py   inference function (the 5 framework methods)
│   ├── SoilBoringExtractor.emd  model definition ({InferenceFunction, ModelType})
│   └── config/
│       ├── settings.json
│       ├── extraction_prompt.md
│       └── output_fields.json
├── build/build_dlpk.py          packages src/ -> dist/*.dlpk (stdlib only)
├── dist/                        build output (.dlpk files are gitignored)
├── docs/
│   ├── CUSTOMER-SETUP.md        end-user install + run in ArcGIS Pro
│   ├── API-KEY-SETUP.md         getting + supplying a provider API key
│   ├── COMPATIBILITY.md         ArcGIS Pro version notes (known-good 3.6)
│   ├── LESSONS-LEARNED.md       improving extraction accuracy for a new log style
│   ├── UPDATING.md              maintainer: edit -> version -> build -> release
│   ├── REMOTE-HOSTING.md        hosted delivery + auto-update path
│   ├── BLOG-ALIGNMENT.md        how this repo maps to the companion blog
│   └── OUTREACH-EMAIL.md        reusable customer getting-started email
└── samples/                     (place sample boring-log PDFs + expected output here)
```

## Build it

```bash
# ArcGIS Pro Python (or any Python 3.8+); stdlib only, no install needed
"C:\Program Files\ArcGIS\Pro\bin\Python\envs\arcgispro-py3\python.exe" build/build_dlpk.py
```

Produces (every artifact is named by its default provider):
- `dist/SoilBoringExtractor-Anthropic-v<VERSION>.dlpk` — immutable, attach to a GitHub Release
- `dist/SoilBoringExtractor-Anthropic.dlpk` — stable filename for the hosted/auto-update slot

Add `--provider openai` or `--provider gemini` for the turnkey OpenAI/Gemini variants
(`SoilBoringExtractor-OpenAI-*`, `-Gemini-*`). See [docs/UPDATING.md](docs/UPDATING.md).

## Prerequisites (end user)

- **ArcGIS Pro 3.6 or newer, Advanced license** (Process Text Using AI Model requires
  Advanced). Some earlier builds (e.g. 3.5.6) ship a tool-script bug — see
  [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md).
- An **Anthropic API key** — see [docs/API-KEY-SETUP.md](docs/API-KEY-SETUP.md).
- Only run `.dlpk` files **from a source you trust** — a `.dlpk` contains executable
  Python. Processing a PDF sends its contents to the model provider (Anthropic); know
  your data and the provider's terms before pointing this at sensitive material.

Full walkthrough: [docs/CUSTOMER-SETUP.md](docs/CUSTOMER-SETUP.md).

## Known items to confirm

- **`ModelType` value** — the `.emd` uses `"ProcessText"` (matches the working
  package). Confirm against your ArcGIS Pro version; the older extensibility docs list
  only the three earlier text-analysis model types.
- **Depth unit labels** — output field aliases read `(m)` while field names/values are
  in feet (`FromDepthFt`, `ToDepthFt`). Preserved as-is from the original package;
  align in `config/output_fields.json` if your data is one or the other. (Flagged in
  the blog too.)
- **Smoke-test each build in ArcGIS Pro** before distributing — see
  [docs/UPDATING.md](docs/UPDATING.md).
