# Samples

Put non-sensitive sample material here to support demos and regression checks:

- `pdfs/` — a few representative boring-log PDFs (redact/clear anything confidential).
- `expected/` — the extracted output you consider correct for those PDFs (a frozen
  "ground truth" GeoJSON or CSV), so you can compare after any prompt/model change.

The blog describes exactly this practice: a frozen ground-truth file built while
checking a 10-log validation set, so the comparison can be re-run against any future
change. Keeping a small ground-truth set here lets you validate that a prompt tweak or
model swap didn't regress stratigraphy, layer counts, or total depths.

> Do not commit client-confidential logs. Use cleared/synthetic samples for anything
> that ships in the repo.
