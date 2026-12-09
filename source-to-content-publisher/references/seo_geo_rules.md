# SEO and AI-Discovery Rules (canonical for module 5.2)

## 1. H1 pattern (job adapter)

The H1 starts with the localized job-offer pattern from the locale profile
(`h1_pattern`), e.g. Italian: `Offerta di lavoro [Role] presso [Brand] – [City]`.
News and document adapters use a descriptive H1 instead (see the adapter files).

## 2. Meta fields

- `meta_title` <= 60 chars (aim <= 55).
- `meta_description` 130-155 chars (aim 138-150), with role, place, and action.
- `slug`: localized kebab-case, no dates, no ids.
- `focus_keyword` + `secondary_keywords` follow the source vocabulary, not an
  invented keyword list.

## 3. TL;DR (AI summary)

`tldr_ai_summary` follows the intro. It states who hires, role, place, contract
(if stated), and how to apply. 40-60 words (aim 44-56). Every statement in it is
ledger-backed.

## 4. Structure

Use descriptive H2 headings. Add a "key facts" list right after the TL;DR
(Role, Company, Location, Contract, Apply link). Mark missing items with the
locale profile's `not_stated` phrase (e.g. "non indicato nell'annuncio").

**Required job-post order:**
1. Opening and role context.
2. Key facts box.
3. Responsibilities.
4. Requirements.
5. What the company offers. If salary or benefits are missing, say that details
   are shared during selection **only if the source says so**. Otherwise write
   "not stated in the source".
6. How to apply (steps + button to `apply_url`).
7. Course CTA block (if enabled; default placement `after_apply`): free step
   first, then paid course. Include `disclosure_text`. Respect `format_note`
   exactly. Never imply the course is needed to apply, or that the employer
   endorses it.
8. Localized tags, 4-8.

## 5. AI discovery — myth table (keep; do not "fix" these wrongly)

Google states that **no special markup or machine-readable file is needed** for
AI-driven search; clear structure and true content are enough.

| Myth (seen in the wild) | Fact |
| :--- | :--- |
| "Add FAQ schema so AI answers pick you up" | No special markup is required; FAQ markup does not unlock AI answers. |
| "You need an llms.txt for AI crawlers" | Not a Google requirement; clear structure and true content are what matter. |
| "Hidden text or a bot-only summary helps AI indexing" | Hidden/cloaked text risks spam policies. |
| "More keywords, more AI citations" | Keyword stuffing risks spam policies and reads as scaled content. |
| "AI Overviews need a special feed" | No special feed; normal crawlable, well-structured pages. |

## 6. Anti-scaled-content rule

Two posts made by this skill must not share the same body except for facts. Add
value only through **grounded, labeled help**: a short general explanation of the
role and how to prepare, clearly marked as general guidance ("Informazione
generale, non presente nell'annuncio" — in the target language), never as a
claim about the company.

**Shape-convergence check:** before finishing a batch, compare the skeletons
(headings, list shapes, opener types) of the last 2-3 posts in the same channel
and vary the structure. Fixing one cliche must not introduce another.

## 7. No fixed quotas

Do not hardcode "at least 5 interlinks" or "FAQs of 40-60 words" as rules. Quotas
of that kind contradict Google's own guidance (value first, no scaled-content
formulas) and produce formulaic posts. Interlink and FAQ choices follow the
source and the site's real structure.

## 8. Learning loop

When `learnings_file` is provided, read it at workflow step 1 and apply confirmed
corrections. Append a new entry (date, context, learning) **only when the user
explicitly confirms it**. The file lives outside the skill package so updates
cannot wipe it.
