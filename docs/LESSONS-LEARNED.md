# Lessons Learned — Improving Extraction Accuracy

Extraction quality depends on how well the **extraction prompt** matches the boring-log
format you're feeding it. The packaged prompt was tuned against one family of logs; a log
from a different firm or jurisdiction can lay out its depths, columns, classification
codes, and header fields differently, and the first pass on that new style may get some
things wrong — misgrouped rows, the wrong classification, or the wrong value pulled into a
header field.

That's expected, and it's fixable without touching the plumbing. The extraction prompt is
the domain knowledge, written in plain language — refining it is how you teach the package
a new log style.

## The loop: check against the source, then refine

The reliable way to improve accuracy is a short iterate-and-verify loop:

1. **Run a few** of the new-style logs (start with 2–5, not the whole archive).
2. **Compare the output to the source PDF**, layer by layer and header by header. Build a
   small "ground-truth" note of what the correct answer should be — you'll reuse it every
   time you tweak the prompt.
3. **Find where it's wrong**, and *why*. Usually it's ambiguity in the form, not a model
   failure — the guidance just didn't tell the model how this layout works.
4. **Refine the extraction prompt** to remove that ambiguity (see below).
5. **Re-run and re-compare.** Repeat until the stratigraphy, codes, depths, and header
   fields match the log.

> LLM extraction of *data* (filter / itemize / aggregate) is reliable and self-consistent;
> the failures are almost always **ambiguous guidance**, which you fix in the prompt.

## Two ways to refine the prompt

**Fast, no rebuild — the `Prompt File` Model Argument (recommended while iterating).**
Copy the packaged prompt (`config/extraction_prompt.md`) to a working file, edit it, and in
the tool set the **Prompt File** Model Argument to that file's path. That prompt is used
for the run instead of the packaged one — so you can iterate as many times as you like
without rebuilding or re-sending the `.dlpk`.

**Bake it in — once the prompt is good.** Put the refined prompt into
`config/extraction_prompt.md` and rebuild the `.dlpk` (see [UPDATING.md](UPDATING.md)) so
everyone gets it. Because logs are not standardized, a good pattern is a **small library of
prompts keyed to document type** — one per format you commonly see — and point **Prompt
File** at the right one per run.

## What to actually change in the prompt

Concrete moves that fix most new-format problems:

- **Name the exact field when two look alike.** Real example: logs that carry *two* fields
  both labeled "location" — a city and a named site — and the model grabbed the city. The
  fix is one clear line: *"For Location, use the named site (not the city)."* Whenever a
  value comes back inconsistent, the fix is usually a sentence naming which one you mean.
- **Describe the new layout.** Tell the model where depths, classification codes, blow
  counts, and descriptions live on *this* form (e.g. "the USCS code is the two-letter code
  at the left of each interval row").
- **Point at the legend / key.** If the log defines its own symbols or class names on the
  first page(s), instruct the model to use the log's legend over any generic list.
- **State the depth/row rules** if this format groups rows differently — one row per
  interval, how to read single-value depth markers, whether to merge or keep sub-rows.
- **State the units** explicitly (feet vs meters) so depths and elevations aren't
  mislabeled. (See the depth-alias note in the README — align labels to your data.)

## When the fields themselves need to change

If a new log style carries information you want captured but the output table doesn't have
a column for it, that's an **output-schema** change, not just a prompt change: add the
field to `config/output_fields.json` (or a run-time **Output Fields File**) *and* reference
it in the prompt so the model produces it. Keep the prompt and the output fields in sync —
a field the prompt produces but the schema omits won't appear, and vice-versa.

## Verifying a refinement

- **Spot-check header fields first** — they're where ambiguity bites (project, location,
  dates, coordinates). The layer stratigraphy is usually the strong part.
- **Force a reconciliation:** the last `to_depth` should land at or near the reported hole
  depth; an itemized layer list should sum to the total. If a scalar and its breakdown
  don't agree, something's off.
- **Keep the ground-truth note** so any later prompt or model change can be re-checked
  against it.

## Other levers (secondary to the prompt)

- **Model choice.** A more capable model can help on dense or degraded logs; set the
  **Model** Model Argument. Prompt clarity usually matters more than model size, so refine
  the prompt first.
- **Pages Per Chunk.** If a large multi-borehole PDF truncates or drops later boreholes,
  set **Pages Per Chunk** so each log is read on its own (see
  [COMPATIBILITY.md](COMPATIBILITY.md)).

The takeaway: the extraction is only as unambiguous as the guidance you give it, and you
find the ambiguities by checking output against source. A new log style is a prompt-tuning
task, not a rebuild of the integration.
