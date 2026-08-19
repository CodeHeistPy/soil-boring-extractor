# Customer Setup — running the Soil Boring Log Extractor in ArcGIS Pro

Audience: an end user in ArcGIS Pro. You do **not** need to open, unzip, or edit the
`.dlpk`. You only need the package file, an API key for your chosen provider, and either
a folder of boring-log PDFs or a feature class/table that points at them.

## 1. Prerequisites

- **ArcGIS Pro 3.6 or newer** with the **Advanced** license (Process Text Using AI Model
  requires Advanced). Some earlier builds — e.g. **3.5.6** — ship a bug in the tool's own
  validation script; see [COMPATIBILITY.md](COMPATIBILITY.md).
- The **`SoilBoringExtractor-*.dlpk`** file you were sent (e.g.
  `SoilBoringExtractor-Anthropic.dlpk`, `-OpenAI`, `-Gemini`, or `-Azure`), from your provider, a
  GitHub Release, or a shared ArcGIS Online item.
- An **API key** for your chosen provider — see [API-KEY-SETUP.md](API-KEY-SETUP.md).
- Internet access from the machine running Pro (the tool calls the provider's API).

> Security: only run `.dlpk` files from a source you trust — they contain executable
> Python. Each PDF you process is sent to your chosen AI provider; confirm your data and
> that provider's terms allow it before using sensitive documents.

## 2. Prepare your input

The tool accepts your boring-log PDFs in either of two ways — pick whichever fits:

**Option A — point at a folder (simplest).** Give the tool's **Input** a folder that
contains your boring-log PDFs. The tool enumerates the files in the folder and hands each
one to the model — there's no table to build. Good when you just have a directory of logs
to process.

**Option B — a feature class or table of paths.** Use a feature class/table with a text
field holding the **full path to each PDF**, one row per PDF. Use this when the paths
already live in a dataset, or you want to process a specific subset. Example field
`PDFPath`:

| OBJECTID | PDFPath |
|---|---|
| 1 | `C:\projects\logs\B-1.pdf` |
| 2 | `C:\projects\logs\B-2.pdf` |

Either way:
- Use local paths the machine can read. A single PDF may contain multiple boreholes —
  they will all be extracted.
- Non-PDF files are skipped automatically.
- Very large / multi-borehole PDFs can truncate the output — use **Pages Per Chunk**
  (Step 3) to split them into page ranges, or split the source PDF (~24 MB is the safe
  per-request ceiling).

## 3. Run the tool

1. Open **Geoprocessing → Process Text Using AI Model** (GeoAI → Text Analysis).
2. **Input Layer or Table** — your folder of PDFs (Option A), or your feature class/table of PDF paths (Option B).
3. **Input Model Definition File** — browse to the `SoilBoringExtractor-*.dlpk` you were sent.
4. **Output Layer or Table** — name your result.
5. If you used a table (Option B), set the field that holds the PDF path as the input text field (Data Fields). For a folder (Option A), the tool handles this for you.
6. Under **Model Arguments**, fill in:
   - **Provider** — `anthropic`, `openai`, `gemini`, or `azure` (leave the default if unsure).
   - **API Key** — a key for the chosen provider (required). See [API-KEY-SETUP.md](API-KEY-SETUP.md).
   - **API Endpoint (azure)** — required only for `azure`: your full Azure chat-completions URL.
   - **Model** — leave the default, or set a model that provider/key can access.
   - **Fallback Model** — leave as-is unless you have a reason to change it.
   - **Pages Per Chunk** (optional) — for large / multi-borehole PDFs that truncate: split
     each PDF into N-page chunks (e.g. the number of pages per boring log). `0` = whole PDF.
   - **Prompt File** / **Output Fields File** — leave blank to use what's packaged.
7. Run.

## 4. What you get

A point feature class, **one row per lithology layer**, with header attributes
(Boring Log #, Project, Location, dates, rig/method/driller, coordinates) repeated per
layer, plus per-layer classification, depths, SPT, and core-recovery fields. Rows
geolocate wherever the log provided coordinates. A GeoJSON export is also written
next to the input PDFs.

## 5. Reading the results

- Each point carries its full ordered layer stack — configure a **popup** to show the
  subsurface profile.
- Symbolize by depth-to-refusal, dominant soil type, or groundwater encountered.
- **Verify against the source.** LLM extraction is strong on stratigraphy but can be
  tripped up by ambiguous header fields (e.g. two "location" fields on one form). Spot-
  check a few logs against their PDFs, especially header fields, before relying on the
  output for decisions.
- **A new style of log extracting poorly?** That's a prompt-tuning task, not a rebuild —
  refine the extraction instructions (often via the **Prompt File** Model Argument, no
  rebuild needed). See [LESSONS-LEARNED.md](LESSONS-LEARNED.md).

## 6. Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| "Claude API key must be supplied…" | Fill in the **Claude API Key** Model Argument. |
| 401 / authentication error | Bad or revoked key; regenerate (see API-KEY-SETUP.md). |
| Empty / error rows | The PDF wasn't readable text, path was wrong, or it wasn't a `.pdf`. Check the `Error` field in the output. |
| Model-not-found error | The **Model** value is not valid for that provider; clear it to use the default. |
| Incomplete / invalid JSON, or truncated output on a big PDF | The response hit the token limit. Set the **Pages Per Chunk** Model Argument (e.g. the number of pages per boring log) so the PDF is processed in smaller pieces. See [COMPATIBILITY.md](COMPATIBILITY.md). |
| `azure` provider error about a missing endpoint | Set the **API Endpoint (azure)** Model Argument to your full Azure chat-completions URL (deployment + api-version). |
| Tool runs but tool needs Advanced license | Confirm your Pro license level. |
| `Error 032659 … NameError: name 'get_files' is not defined` (on setting the model) | Bug in ArcGIS Pro's own tool-validation script on some builds (e.g. **3.5.6**) — not this package. Update to **Pro 3.6+**. See [COMPATIBILITY.md](COMPATIBILITY.md). |
