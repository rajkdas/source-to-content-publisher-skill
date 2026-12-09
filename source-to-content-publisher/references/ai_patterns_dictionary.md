# AI Patterns Dictionary (tiered; English seed)

Purpose: the word/structure catalog for quality pass 1 ("words"). Built fresh
from permissive sources only:

- Seed word tiers adapted from `lguz/humanize-writing-skill`
  (MIT license): Tier 1 and Tier 2 word lists and the "replace transitions only
  when clustered" rule.
- Calibration concepts adapted from `harshaneel/humanize` (MIT license):
  counting on the finished draft, severity mapping ("one strong, or two
  moderate, or four weak instances" = the top band), loop budget.
- Structural patterns rewritten from scratch for this skill's registers
  (job posts, news summaries, document explainers). Nothing here is copied from
  share-alike (CC BY-SA) catalogs.

Scope limits (honest):
- This seed is **English-only**. Non-English runs rely on the language-agnostic
  checks (sentence-length spread, repeated openers, repeated n-grams) plus the
  per-language stock-phrase and hedge lists in `data/locale_profiles/`. Add
  candidate word lists per locale as data files — never by translating this
  list mechanically.
- The goal is clear, natural writing. Never claim a text "beats AI detectors".

## Tier 1 — banned, error per occurrence

Delve, tapestry, pivotal, testament (to), realm, intricate, myriad, nuanced,
foster, embark (on a journey), harness, elevate, seamless/seamlessly, robust,
leverage (as a verb for "use"), supercharge, unlock (your potential), navigate
(the landscape), testament to, beacon, game-changer, landscape (metaphorical),
journey (career journey), dive in / deep dive (when not the literal act), unpack
(metaphorical), tapestry of.

Replacement move: state the plain verb. "leverage the platform" -> "use the
platform". "delve into requirements" -> "the requirements are...".

## Tier 2 — error when clustered (2+ in one paragraph, or 4+ in a piece)

Crucial, essential, vital, significant, comprehensive, cutting-edge, innovative,
transformative, dynamic, exciting opportunity, competitive salary (when the
source does not state one), fast-paced, rewarding, passionate, dedicated,
committed to excellence, streamline, empower, elevate (repeated), robust
(repeated), utilize (for "use"), facilitate, moreover, furthermore, additionally
(as paragraph openers).

## Tier 3 — formal transitions, replace only when stacked

Moreover, furthermore, in conclusion, consequently, nonetheless, notwithstanding,
hereby, thus (sentence-initial), hence (sentence-initial). Two or fewer per
piece is fine; stacked use is the tell.

## Structural patterns (warning when density crosses the floor)

Each entry: pattern -> why it is a tell -> fix.

1. **Tricolon ("X, Y, and Z" triads)** in every list of three -> AI balances
   threes mechanically -> keep at most one per piece; break the rhythm elsewhere.
2. **"Not only... but also" / "It's not about X, it's about Y"** negation-contrast
   frames stacked -> rhetorical tic -> state the positive claim directly.
3. **Neat paragraph-ending summary sentence** ("Ultimately, ...", "In short, ...")
   on 30%+ of paragraphs -> human drafts end mid-thought more often -> cut the
   summary; let the fact end the paragraph.
4. **Rhetorical question immediately answered** ("What makes this role different?
   The team.") -> filler frame -> merge into one sentence or delete.
5. **Em dash overuse** (more than 1 per 500 words `[inference]`, adapted from
   lguz's threshold) -> punctuation tell -> use commas, parentheses, or periods.
6. **Bolded-phrase headers in every paragraph** -> content-mill template ->
   keep bold for the key-facts box only.
7. **"In today's X world" opener** -> stock opener (also in stock-phrase lists)
   -> open with the subject.
8. **Uniform sentence lengths / missing burstiness** -> statistical tell ->
   vary: one short sentence after two long ones is enough; no forced fragments.
9. **"Whether you're a X or a Y" universal-audience frame** -> scaled-content
   pattern -> name the actual reader.
10. **Invented-plausible specifics** ("an expert once said...", "recently, teams
    have found...") -> fabrication risk, banned outright in this skill -> only
    ledger-backed specifics.

## Severity mapping (adapted from harshaneel, MIT)

For each category (Tier 1 words, Tier 2 words, Tier 3 stacking, structural
patterns): one strong instance, or two moderate instances, or four weak
instances = severity 3 (must fix). Below that, note and continue. Count on the
**finished** draft, never from memory; write the counts into
`validation_report.checks[].measured` when reporting a self-check.

## What to protect (never edit in any pass)

Direct quotes, numbers, dates, hedge quantifiers, proper nouns, CCNL/contract
terms, URLs, structured data, the key facts box, requirements lists.
