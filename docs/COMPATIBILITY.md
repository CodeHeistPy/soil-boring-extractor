# ArcGIS Pro Compatibility

The **Process Text Using AI Model** tool (GeoAI) and its third-party-LLM extensibility
are new and actively changing, so the ArcGIS Pro **version matters as much as the
package**. The working recipe is *this `.dlpk` + a Pro version whose tool is intact*.
Test on the exact version(s) you support.

## Known-good

- **ArcGIS Pro 3.6** — verified end-to-end (Anthropic provider, 2026-07-24): the Model
  Arguments render, the package loads, and a real run produced output. Standardize
  customers on **3.6 or newer**.

## Known-bad

- **ArcGIS Pro 3.5.6** — the tool's **own validation script** crashes *before any package
  code runs*. Symptom, when setting the input layer / model in the tool dialog:

  ```
  Error 032659 updateParameters Error: ...
    ...ProcessTextUsingAIModel.tool\tool.script.validate.py, in _get_emd_path
    list_files = get_files(emd_path, extensions=[".emd"])
  NameError: name 'get_files' is not defined. Did you mean: 'list_files'?
  ```

  This is a **defect in that build's Process Text Using AI Model tool**
  (`ProcessTextUsingAIModel.tool\tool.script.validate.py`), **not** in this `.dlpk` — it
  fires for *any* `.dlpk`/`.emd` on that build, during parameter validation.
  **Fix:** update to ArcGIS Pro 3.6 (or report to Esri Support and ask which patch
  corrects it). Do **not** hand-edit the Program Files tool script — it's unsupported and
  overwritten on update. A repair install is a cheap thing to try if you suspect local
  corruption, but a genuine shipped defect needs a different Pro version.

## Other version considerations

- **Advanced license** required (all versions).
- **`ModelType`** — this package uses `"ProcessText"`. Confirm it against your Pro
  version; older extensibility docs list only the three earlier text-analysis model types.
- **Inference interface** — the five framework methods and how Model Arguments are passed
  can change across releases. Re-smoke-test on each Pro version you certify.

## Running on 3.5.6 anyway — Notebook workaround (field-validated)

The 3.5.6 defect is in the **tool UI's** parameter validation, not in the package or the
inference runtime. You can bypass the tool UI by running the `.dlpk` from an **ArcGIS Pro
Notebook** via the arcgis.learn text API — e.g. `TextModelExtension.from_model(<dlpk>)` —
and driving it in Python. A tester used exactly this to run the **OpenAI variant against
Azure OpenAI (GPT-5.4) on 3.5.6** end-to-end.

Notes from that run:
- **Esri Deep Learning Frameworks must be installed** for the notebook / arcgis.learn path
  (the tool UI path does not need them, but the notebook API does).
- **Azure** required the built-in `azure` provider (v1.2.0+) — `api-key` header + the full
  Azure deployment endpoint. Before that was built in, the tester hand-patched
  `build_provider_request()`; now just select `provider = azure` and set the endpoint.
- **Large PDFs truncate.** Processing a full multi-borehole PDF in one request hit
  `max_tokens` truncation → invalid/incomplete JSON. **The package now does this for you:**
  set the **Pages Per Chunk** Model Argument (v1.3.0) to split each PDF into N-page chunks,
  process each, and combine the records — no manual pre-splitting. Align the chunk size
  with your logs (pages per boring). (`MAX_TOKENS_CEILING = 32768` is a secondary guard.)
- **Format differences.** Logs from firms whose layout differs from the original tuning
  set may need prompt / output-field adjustments (`config/extraction_prompt.md`,
  `config/output_fields.json`) — expected, and the reason those are configurable.

## What to tell a customer who hits the 3.5.6 error

It's an ArcGIS Pro tool bug, not their setup or your package. Have them **update ArcGIS
Pro to 3.6+** and retry; their API key, model, and the `.dlpk` are all fine.
