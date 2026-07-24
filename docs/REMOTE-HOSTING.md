# Remote Hosting & Auto-Update

Goal: let customers stay on the latest package with minimal friction. Two delivery
lanes, used together:

1. **GitHub Releases** — immutable, versioned `.dlpk` per release. The audit trail and
   the "give me exactly v1.2.0" path.
2. **A single hosted file customers reference** — replace it in place to push an update
   to everyone at once.

## Lane 1 — GitHub Releases (source of truth + versioned artifacts)

- Source lives in this repo; each release tags a version and attaches the
  provider-named artifacts, e.g. `SoilBoringExtractor-Anthropic-v<VERSION>.dlpk`
  (and `-OpenAI-` / `-Gemini-` variants).
- Customers download the specific version they want and browse to it in the tool.
- Best for: traceability, letting a customer pin a version, and internal review.

## Lane 2 — Hosted package (the auto-update story)

### Option A — ArcGIS Online / Portal "Deep Learning Package" item (recommended)

A `.dlpk` is a first-class ArcGIS item type. This is the cleanest hosted path,
especially for customers inside your organization or a shared org.

1. In ArcGIS Pro or ArcGIS Online, **add the provider file** (e.g.
   `SoilBoringExtractor-Anthropic.dlpk`) **as a Deep Learning Package item**
   (Content → New item → your file, or share from Pro).
2. **Share** it to the appropriate group(s) / audience.
3. Customers reference the hosted item in **Process Text Using AI Model** (the tool
   accepts a model definition stored locally *or hosted on your portal / ArcGIS Living
   Atlas*).
4. **To update:** replace the item's file in place (Item → **Update**), keeping the same
   item and URL. Consumers pick up the new package the next time they pull it — no
   re-share, no new link.

> Cross-org note: if your customers are in **their own** ArcGIS orgs, an item in your
> org isn't directly usable by them unless it's public/downloadable. For separate orgs,
> deliver the file (GitHub Release or a stable download URL) and have them add it to
> their own org, or make the item public.

### Option B — `.dlpk_remote` pointer file

ArcGIS accepts a small **`.dlpk_remote`** pointer as the model definition input — a
lightweight file that references a `.dlpk` hosted elsewhere, so consumers reference the
pointer and always resolve to the current hosted package.

> **Not fully documented publicly.** The exact `.dlpk_remote` file schema and its
> auto-resolve behavior are **not confirmed** in the public ArcGIS Pro docs at the time
> of writing, and vary by Pro/Enterprise version. **Confirm the format against your
> ArcGIS Pro version before standardizing on it** — create one via the supported Pro
> workflow rather than hand-authoring, and validate that replacing the hosted `.dlpk`
> propagates to consumers. Do not assume a specific JSON shape. Until confirmed, prefer
> Option A, which is documented and reliable.

## Recommended combined flow

```
build  ->  SoilBoringExtractor-Anthropic-v1.2.0.dlpk  -> GitHub Release (immutable, versioned)
       ->  SoilBoringExtractor-Anthropic.dlpk          -> replace the hosted AGO/Portal item
                                                           (same item, customers get latest)
```

Keep the **stable-named** file (e.g. `SoilBoringExtractor-Anthropic.dlpk`) as the hosted
slot and the **versioned** file for releases. The build produces both every time, per
provider (`--provider openai|gemini` for the others).

## What "auto-update" does and doesn't mean

- Replacing a hosted item pushes the new package to anyone who **pulls it fresh** — it
  does not reach into a customer's machine and swap a local copy they already
  downloaded.
- If the **output schema** changes between versions, downstream maps/layers may need
  attention. Communicate schema changes explicitly (CHANGELOG + a note to consumers),
  and consider bumping a **major** version so the change is visible.
