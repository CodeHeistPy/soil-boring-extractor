# Customer Outreach Email (template)

Reusable getting-started email for customers. Fill the `[bracketed]` placeholders,
attach the right `.dlpk` (or paste the repo link once it's public), and drop in the
repo/blog links when they're live.

- **Which file to attach:** a provider file — `SoilBoringExtractor-Anthropic-v<VERSION>.dlpk`,
  `-OpenAI-...`, or `-Gemini-...`. Each defaults to that provider (the customer only pastes
  a key) but they can still switch provider in the tool.
- **Links to fill when live:** GitHub repo, blog post.

---

**Subject:** Getting started with the Soil Boring Log Extractor

Hi [Name],

Following up with the tool I mentioned — it turns boring log PDFs into mapped, queryable data with no manual transcription.

What it is: a custom model package (`.dlpk`) that runs inside ArcGIS Pro's **Process Text Using AI Model** tool. Point it at a table of boring-log PDFs and it returns a feature class with one row per soil layer — classification, depths, SPT, coordinates — plus a GeoJSON.

**What you'll need**
- ArcGIS Pro **3.6 or newer** with the **Advanced** license (some earlier builds have a tool bug)
- An API key from one provider — Anthropic, OpenAI, Google Gemini, or Azure OpenAI (you supply your own; nothing is stored in the package)

**Getting started (~5 min)**
1. Open **Process Text Using AI Model** and set **Input Model Definition File** to the attached `.dlpk`.
2. Under **Model Arguments**, pick your **Provider** and paste your **API Key**.
3. Run it against a table whose rows hold the full paths to your PDFs.

I'm finalizing a **GitHub repo** (package + full setup and how-to-modify docs) and a **blog** that walks through the whole thing — I'll send both links shortly.

**Making it yours:** two files control everything domain-specific — the extraction prompt (what to pull out) and the output fields (what lands in your table). Edit those and you can retarget the same package at a different report type entirely, without touching the integration.

Where I'd love to take this next is an **agentic workflow** — multiple AI agents each specialized in a different log format, so a mixed stack of logs from different firms just works.

We're also starting to **test logs with handwritten entries**. If you have some you're open to sharing, we'd be glad to run them through and see how it holds up — and I'm happy to jump on a call and try it live on a few of your own logs.

One note: processing a PDF sends its contents to your chosen AI provider, so confirm that's acceptable for your data before using anything sensitive.

Best,
[Your name]
