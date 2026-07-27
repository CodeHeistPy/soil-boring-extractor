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

## What to tell a customer who hits the 3.5.6 error

It's an ArcGIS Pro tool bug, not their setup or your package. Have them **update ArcGIS
Pro to 3.6+** and retry; their API key, model, and the `.dlpk` are all fine.
