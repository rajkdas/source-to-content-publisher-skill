# Localization Style Guide (canonical for module 5.1)

## 1. Language lock

All prose, headings, metadata, social copy, alt text, and image overlay text use
`target_language`. Keep brand names and proper nouns. Never mix a second language
into body copy (the validator's `language_lock` check flags it).

## 2. Locale profiles are data, not prose

Profiles live in `data/locale_profiles/<locale>.json`. Bundled: `it`, `en-US`,
`en-GB`, `fr`, `es`, `de`. Each profile carries: vocabulary notes, register and
address form, date and currency format, month names, common job terms,
employment-type wording, CTA keywords and default disclosure, endorsement and
live-word lists, stopwords (used by the validator's language lock), stock-phrase
list, and hedge terms.

**Language-code parsing:** ISO 639-1 language (lowercase), optional ISO 15924
script (title case), optional ISO 3166-1 region (uppercase). Examples: `it`,
`pt-BR`, `zh-Hans-CN`. For ambiguous codes (`es`, `pt`, `zh`) require a region or
ask once.

**Unknown locale:** build a minimal profile inline with the same keys (at minimum
`stopwords`, `month_names`, `hedge_terms`, `stock_phrases`, `common_job_terms`,
`employment_type_words`, `cta_keywords`, `disclosure_default`), record it as a
candidate for the data folder, and tell the user the profile is new and untested.

## 3. Dates and money

- Format by locale: use the profile's `date_format` and `currency_format`.
- Keep the source currency. **Do not convert. Do not round.**
- **Quantifier hedges in money and date statements survive into the output:**
  circa / about / at least / up to / from X to Y / in base all'esperienza-like
  variability qualifiers keep their meaning. The validator fails a run where a
  range or quantifier was tightened (spec 8, hedge_preservation).

## 4. Career stage

Adjust the **framing only** (`target_demographic.career_stage`): what the role
offers an entry-level reader vs a senior reader. Do not change the requirements
themselves — a stated "almeno 2 anni" is never rewritten to fit a stage.

## 5. Terms of unknown local use

If unsure of the local term, keep the source term in brackets once
("visual merchandiser [allestitore]"). Do not invent a term. If the source term
is itself a brand or a CCNL reference, keep it verbatim.

## 6. Per-locale re-validation

Producing a second locale is **not** a translation pass on a finished artifact.
Every locale run repeats the full pipeline for that locale: lengths recount per
language (limits are characters/words, not meaning), language lock re-checks,
stock-phrase list applies per locale, hooks are rewritten (not translated), and
the validator runs again. Never reuse an approved English hook in Italian.

## Formality examples (from the profiles)

| Locale | Default | Informal | Formal |
| :--- | :--- | :--- | :--- |
| it | informal | "Candidati entro il 31 gennaio" | "Si prega di inviare la candidatura" |
| en-US | informal | "Apply by January 31" | "Please submit your application" |
| fr | formal | tu only if brand voice asks | "Merci d'envoyer votre candidature" |
| es | informal | "Inscríbete antes del 31 de enero" | "Se ruega enviar la candidatura" |
| de | formal | du only if brand voice asks | "Bitte senden Sie Ihre Bewerbung" |

`target_demographic.formality` and the brand-voice file set (when provided)
override the profile default.
