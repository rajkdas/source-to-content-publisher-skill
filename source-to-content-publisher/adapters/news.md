# Adapter: news (outline)

Loaded at workflow step 2 for `source_type: news`. The `job` adapter is the
reference pipeline; this file overrides only what differs.

## Output

A short article or blog post that adds context, plus social posts. Schema:
`article` (`NewsArticle` if the publisher is a news site; use the Article
skeleton in `jsonld_template.md` and set `@type` accordingly). Never emit
`JobPosting` fields.

## Rules

1. **Attribution near the top.** Name the source and its date in the first two
   paragraphs; link to `source_url`.
2. **Paraphrase fully.** Quote at most one short phrase (under 15 words) per
   source, as an attributed blockquote (`precedence_and_safety.md` section 2,
   "quote safely"). Never copy paragraphs. Never mirror the structure of the
   source.
3. **Reported facts vs analysis.** Separate them. Label analysis visibly
   ("Analisi", "Our take" — in `target_language`). Ledger rows for analysis carry
   `key: analysis`; they never inherit `stated` status from the source.
4. **Unverified claims.** Do not state them as fact. Use "according to
   [source]". Claims that only exist inside the source keep their attribution in
   the output.
5. **Developing stories.** Add `corrections_policy` and `updated_on` fields when
   the story is developing; date every update.
6. **Numbers.** Every figure, date, and name in the output is ledger-backed with
   a source span (same bar as the job adapter). No invented context numbers.
7. **Anti-scaled content.** Add value through labeled context only — what the
   event means for the reader, grounded in the reported facts. No invented
   background statistics (validator: `numbers_dates`, `evidence_tiers`).

## Social notes

- X: one factual takeaway + `{URL}`; no deadline hooks (no `valid_through`
  concept here).
- LinkedIn/Facebook: what happened, who is affected, link to the full post.
- Pinterest: only when the piece has lasting search value (guides, evergreen
  topics); skip for spot news and say so in the delivery.

## Freshness

The JobPosting freshness rule does not apply. Still record in `runtime.notes`
whether a web tool was used to confirm the source page, and note its date.
