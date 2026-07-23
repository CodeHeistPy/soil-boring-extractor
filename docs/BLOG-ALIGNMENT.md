# Blog Alignment

Tracks how this repo maps to the companion Esri blog *"Build Your Own: Extracting
Geotechnical Reports with a Custom AI Model in ArcGIS Pro"* and resolves the open items
flagged while authoring. Keep this current as either the code or the blog changes.

## The blog's thesis, made concrete

The blog's "How to Modify It for Your Own Reports" says the two things that make the
package domain-specific are **the extraction prompt** and **the output schema**, with
the model/fallback/batch as a third tuning lever. This repo operationalizes exactly
that split:

| Blog concept | This repo |
|---|---|
| "The extraction prompt is the domain expertise" | `src/config/extraction_prompt.md` (editable; per-run override via the **Prompt File** Model Argument) |
| "The output schema is the contract for the attribute table" | `src/config/output_fields.json` |
| "The model, fallback, batch size are tuning, not surgery" | `src/config/settings.json` + **Claude Model** / **Fallback Model** Model Arguments |
| "Treat the prompt as configuration, a library keyed to document type" | Prompt is a standalone file; multiple prompts can be kept and selected via the Prompt File argument or per-variant rebuilds |
| "getParameterInfo turns a list into the model-arguments interface" | `getParameterInfo` now exposes key + model + fallback + prompt/fields overrides |

## Open items from the blog — status

The blog flags three open items in its intro. Status here:

1. **`ModelType` value ("ProcessText") needs confirming against the Pro version.**
   → Repo uses `"ProcessText"` in `src/SoilBoringExtractor.emd` (matches the working
   package). Still flagged as *confirm-in-Pro* in the README and UPDATING smoke test.
   **Open — verify in your Pro version.**

2. **Depth field aliases say meters while values are feet.**
   → Carried over **as-is** in `src/config/output_fields.json` (aliases `(m)` on
   `FromDepthFt`/`ToDepthFt`, plus Ground/Water/Hole Depth). Not silently changed —
   this is a data/domain decision. **Open — align aliases (or values) to your data,
   then rebuild.** This is now a one-line edit in `output_fields.json`.

3. **How much real code to show in the methods section.**
   → The five framework methods (`__init__`, `initialize`, `getParameterInfo`,
   `getConfiguration`, `predict`) are intact in `src/SoilBoringExtractor.py` and safe to
   quote. Note that `getParameterInfo`/`getConfiguration` were **extended** here beyond
   the blog's description (they now handle model/fallback/prompt overrides and load the
   bundled `config/`), so quote from this version, not the original.

## Naming discrepancy to reconcile

- The blog's `.emd` example uses `"InferenceFunction": "SoilBoring.py"`.
- This repo's file/class is **`SoilBoringExtractor.py`** / class `SoilBoringExtractor`.

Pick one canonical name and make both match. Recommended: update the blog example to
`SoilBoringExtractor.py` (more descriptive), or rename the repo files if you prefer
`SoilBoring`. The `.emd` `InferenceFunction`, the `.py` filename, and the class name
must all agree — the build script enforces that the `.emd` points at a file present in
the package.

## Attribution

The scripting is an Esri R&D collaboration; the companion blog carries the named
attribution. Preserve that attribution wherever this package is published.

## Facts the blog and repo should keep consistent

- **Advanced license** required for Process Text Using AI Model.
- **Trusted-source** caution for `.dlpk` (executable Python) and **data-to-provider**
  caution (PDF contents sent to Anthropic).
- The accuracy check narrative (a 10-log validation set, sequence/count/depth correct;
  the "two location fields" ambiguity → fix in the prompt) is consistent with this
  package's behavior and the "verify against source" guidance in CUSTOMER-SETUP.
