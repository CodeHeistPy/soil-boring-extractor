# Blog Alignment

Cross-references this repo against the companion Esri blog draft *"Build Your Own:
Extracting Geotechnical Reports with a Custom AI Model in ArcGIS Pro."*

**Last cross-referenced: 2026-07-30 — blog draft vs package v1.3.0.**
Canonical draft: `Geotech_Custom_dlpk_Blog_Revised.docx` (body text is unchanged from the
prior draft; it still carries review comments and package-feature updates are **not yet
incorporated** — the punch-list below stands).

The blog is the author's document (not in this repo). This file is the **punch-list of
revisions to review/accept**, then apply to the blog. It does not edit the blog itself.

## Still accurate — the core thesis holds (no change needed)

The blog's "How to Modify It for Your Own Reports" — the two things you change are the
**extraction prompt** and the **output schema**, with model/fallback as tuning — is
exactly what the package does, now even more literally: both are bundled `config/` files
loaded at runtime, with per-run override Model Arguments. If anything the claim is stronger
now. Also still accurate: Advanced license; trusted-source `.dlpk` caution; data-sent-to-
provider caution; "the `.emd` is a thin pointer, the logic lives in the Python"; the
five-method lifecycle; and the accuracy-check narrative + the "two location fields"
ambiguity lesson.

## Where the blog now LAGS the package (v1.3.0) — recommended revisions

Testing drove several additions the draft doesn't yet reflect. Edits by blog section:

1. **Provider is no longer just Anthropic (affects "The Tool…" and "getConfiguration").**
   The package is now **multi-provider**: Anthropic (default), OpenAI, Google Gemini, and
   **Azure OpenAI / AI Foundry**. The blog's getConfiguration line ("reads which model to
   call and its fallback … points at the Messages API endpoint") is Anthropic-specific.
   Suggest: describe a small **provider-adapter layer** that swaps endpoint, auth header,
   and request/response shape per provider; the user picks **provider + model + key** (and
   an endpoint for Azure) at runtime. The existing "text is sent to that provider" caution
   generalizes cleanly — just make "provider" explicitly plural.

2. **getParameterInfo exposes more than the API key now.** The blog says it "declares the
   API key as a required parameter." Current Model Arguments: **Provider, API Key, Model,
   Fallback Model, API Endpoint (azure), Pages Per Chunk, Prompt File, Output Fields File.**
   The point stands (getParameterInfo is where you expose knobs) — there are just more.

3. **New content candidate — large / multi-borehole PDFs & chunking.** Real finding: a full
   multi-borehole PDF can exceed the model's output limit and truncate the JSON. The package
   now has a **Pages Per Chunk** Model Argument that splits the PDF into page ranges,
   processes each, and combines the records. Worth a short paragraph — an honest production
   detail that pairs naturally with the accuracy section.

4. **"Verify against your Pro version" — now backed by concrete data.** The draft flags
   ModelType/version generically. Field finding: the package runs end-to-end on **ArcGIS Pro
   3.6**, but **3.5.6 ships a bug in the tool's own validation script** (`get_files`
   NameError in `tool.script.validate.py`) that blocks the geoprocessing UI. Workaround: run
   the `.dlpk` from an **ArcGIS Pro Notebook** (`TextModelExtension.from_model()`, needs the
   Esri Deep Learning Frameworks). Consider a short "version compatibility" note — it saves
   readers the exact pain the tester hit. (See `docs/COMPATIBILITY.md`.)

5. **Naming — the `.emd` example.** The blog shows `"InferenceFunction": "SoilBoring.py"`;
   the repo file/class is **`SoilBoringExtractor.py`**. Pick one and make them match — the
   `.emd` `InferenceFunction`, the `.py` filename, and the class name must all agree.

## Still-open items (status unchanged)

- **`ModelType: "ProcessText"`** — repo uses it; confirmed working on Pro 3.6. Keep the
  "confirm per version" caveat (tie it to item 4).
- **Depth unit-label mismatch** — repo preserves aliases `(m)` on foot-valued fields; the
  blog's "worthwhile cleanup" note still applies. One-line edit in `output_fields.json`.
- **Code snippets** — quote from the current `SoilBoringExtractor.py` (v1.3.0);
  `getParameterInfo` / `getConfiguration` have grown well beyond the draft's descriptions.

## Two editorial flags for a public post

- **Named project/client** — the accuracy section names a "Tucson corridor project." If the
  post goes public, confirm that reference is cleared for external use (the repo itself was
  scrubbed of it).
- **Attribution** — scripting is an Esri R&D collaboration; carry the named attribution in
  the blog (the repo keeps it generic).

## Review pass — reviewer/author notes (blog draft, 2026-07-29)

From the draft's review markup (comments + tracked changes, pre-acceptance):

- **Facts verified against the ArcGIS Pro 3.7 tool reference** (author note): Process Text
  Using AI Model is **Advanced-only** (Basic: No, Standard: No, Advanced: Yes) — official;
  matches our docs. The **trusted-source `.dlpk` caution** is an official Esri statement on
  the Input Model Definition File parameter — matches. **Remote-hosted third-party models
  run without local DL frameworks/GPU** (Usage section) — consistent with us: the DL
  Frameworks requirement we note is scoped to the **notebook / arcgis.learn** path
  (`TextModelExtension.from_model()`), not the tool path (see `COMPATIBILITY.md`).
- The **"text is sent to the provider" caution is our own editorial point, not an Esri
  quote** — we treat it the same way.
- **Pro 3.7** is now the current tool-reference version — newer than our known-good **3.6**,
  so "3.6 or newer" still holds.
- **Terminology (reviewer):** marketing is shifting **"GeoAI" → "Geospatial AI."** Prefer
  "Geospatial AI" for general references in both the blog and these docs; "GeoAI toolbox" is
  the literal ArcGIS Pro toolbox name and stays as-is where naming the product.
- Editorial-only (blog-side, not repo): "for your own workflows" vs "reports"; format the
  API-key / caution notes as insets.
