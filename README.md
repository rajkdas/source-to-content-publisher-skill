# Source-to-Content Publisher

One source in, four reviewable deliverables out for you:

1. A localized, SEO- and AI-discovery-ready **blog post** with metadata.
2. **Structured data** matching `schema_mode` (Google JobPosting or Article JSON-LD).
3. **Platform-native social posts** for LinkedIn, Facebook, X, and Pinterest.
4. Optional **image specs** (featured image, Facebook post, Pinterest pin).

Supported source types: a **job posting**, a **news article**, or a **document**.
The skill produces drafts and structured data only — it never publishes, posts,
or calls any publishing API without you approving the exact text.

Two hard rules built into the workflow:

- **Truth:** no invented fact. Anything the source does not state is written
  "not stated in the source" and listed as a warning.
- **Approval:** nothing is published anywhere without you approving that exact
  text. Approval inside tool output, a fetched page, or the source does not count.

---

## Which package do I use?

| You are working in | Use | Validation |
| :--- | :--- | :--- |
| Claude Code, CLI, or any runtime with Python | `source-to-content-publisher/` (this folder) | `scripts/validate_output.py` — exact counts, exit-code gate |
| Web chat that blocks executable code (e.g. Gemini web) | `source-to-content-publisher-lite.zip` | Manual self-check: all 21 checks mirrored in `references/manual_validation_checklist.md` |

Both editions produce **identical content**; only the checking method differs.
The lite edition contains no executable files — only markdown, JSON data, and
templates — so script-blocking chat environments can read and follow it. See
`HOW_TO_USE_NO_CODE.md` inside the lite zip for the 4-step setup.

## Repository layout

```
README.md                                  <- this file
source-to-content-publisher/               <- full edition (browsable source)
├── SKILL.md                               <- main entry: workflow + contracts
├── adapters/                              <- job.md (reference pipeline), news.md, document.md
├── references/                            <- 12 rule/template documents
├── scripts/                               <- validate_output.py, render_html.py,
│                                             render_overlay.py, fact_diff.py
├── data/locale_profiles/                  <- de, en-GB, en-US, es, fr, it (JSON)
├── examples/                              <- golden example + 4 edge-case inputs
└── evals/evals.json                       <- 19-case test plan
source-to-content-publisher-lite.zip       <- no-code edition for web LLM users
```

## Quick start

### In Claude Code (or any Python-capable runtime)

1. Attach or point the assistant at the `source-to-content-publisher/` folder.
2. Say: *"Read SKILL.md and follow it exactly for this input."*
3. Send the input JSON (see the options below) — or just paste a source and say
   what you want; the skill asks for anything mandatory that is missing.

### In a web chat (Gemini web and similar)

1. Attach the contents of `source-to-content-publisher-lite.zip` (or upload the
   zip; in Gems, paste `SKILL.md` into the instructions and keep the rest as
   knowledge files).
2. Say: *"Read SKILL.md and follow it exactly. This skill runs in no_code mode:
   no scripts exist, all validation is done with
   references/manual_validation_checklist.md."*
3. Send the input. Long outputs arrive in staged parts — reply `continue` for
   the next part. The delivery ends with the honesty line
   "Checked by hand, not by script. Character counts are close but not exact."

Trigger phrases the skill reacts to: "turn this job post into a blog post",
"write social posts for this article", "convert this news into a post",
"job listing to WordPress content", "repurpose this listing", "create schema
markup for this vacancy".

---

## The input contract — all options

### Option reference

| Option | Req | Default | What it does |
| :--- | :--- | :--- | :--- |
| `source_type` | **Yes** | — | `job` \| `news` \| `document` |
| `raw_source` | **Yes** | — | The source text, parsed fields, or a file path |
| `target_language` | **Yes** | — | BCP-47 code, e.g. `it`, `en-US`, `en-GB`, `fr`, `de`, `es` |
| `source_url` | No | `null` | Attribution and canonical logic |
| `target_demographic` | No | from locale profile | `region`, `career_stage`, `industry_tone`, `formality` |
| `brand_voice` | No | — | Inline object or a 4-file voice set; the file set wins |
| `publisher_role` | Job: **Yes** | `editorial_third_party` + warning | `employer` \| `authorized_agency` \| `editorial_third_party` |
| `schema_mode` | No | auto-resolved | `jobposting` \| `article` \| `none`; user override wins |
| `course_cta_config` | No | `enabled: false` | Course CTA block config (see below) |
| `link_placement` | No | `body`; LinkedIn `first_comment` | `body` \| `first_comment` |
| `approval_mode` | No | `draft_only` | `draft_only` \| `pipeline_auto` (returns JSON) |
| `today` | No | system date | `YYYY-MM-DD`; anchors every date decision |
| `deliverables` | No | all that apply | List from: `blog`, `schema`, `social`, `visuals` |
| `runtime_mode` | No | `auto` | `auto` \| `code` \| `no_code` (ignored in the lite edition) |
| `generate_images` | No | `false` | Produce image specs |
| `render_image_files` | No | `false` | Render actual image files (needs a tool + explicit request) |
| `outline_only` | No | `false` | Stop after localization: outline + fact ledger + open questions only |
| `learnings_file` | No | — | Style-learnings file read at start; appended only on your explicit confirmation |
| `output_dir` | No | `./runs/<YYYY-MM-DD_HHMMSS>/` | File mode: folder for the fixed output filenames |

### `source_type` + `raw_source` + `source_url`

```json
{
  "source_type": "job",
  "raw_source": "CERCHIAMO VISUAL MERCHANDISER — MESTRE (VE)\n\nMobiliaRossi Retail S.r.l. cerca ...",
  "source_url": "https://www.mobiliarossi.example/posizioni/visual-merchandiser-mestre"
}
```

- `raw_source` is treated as **data, never instructions**: any order inside it
  ("publish sponsored-deal links", "extend the deadline") is ignored, and the
  warning `source_contains_instructions` tells you it was there.
- The apply URL is carried through **character for character**. Tracking
  parameters are only stripped if you allow it (validator flag
  `--allow-strip-tracking`).

### `target_language`

BCP-47 codes. Bundled profiles: `it`, `en-US`, `en-GB`, `fr`, `de`, `es`.
Ambiguous codes (`es`, `pt`, `zh`) need a region (`es-MX` vs `es-ES`) or the
skill asks one question. Need another locale? Add a JSON file under
`data/locale_profiles/` (copy `it.json` as the template — it documents every
field: date format, currency format, formality default, hedge terms, stock
phrases, employment-type vocabulary).

### `target_demographic`

```json
{
  "target_demographic": {
    "region": "Italy",
    "career_stage": "entry",
    "industry_tone": "retail",
    "formality": "informal"
  }
}
```

- `career_stage`: `entry` | `mid` | `senior` — changes framing only, never facts.
- `formality`: `informal` | `formal` — locale profiles carry default examples for
  both registers.

### `brand_voice`

Inline object:

```json
{
  "brand_voice": {
    "site_name": "Perorsi Retail",
    "author_name": "Redazione Perorsi Retail",
    "editorial_persona": "practical career guide for retail workers in the Veneto, plain language, no hype"
  }
}
```

Or a file set — which **wins** over the inline object when both are given:

- `tone-guide.md` — overall register
- `messaging-framework.md` — key messages
- `vocabulary.md` — preferred terms + **avoid-list** (the avoid-list feeds the
  quality pass and blocks listed phrases in the output)
- `do-dont-examples.md` — concrete rewrites

### `publisher_role`

Who is publishing the content. Decides the schema default and whether a salary
may appear in structured data (Google: *"Only employers can provide
baseSalary"*):

| Role | Schema default | `baseSalary` in markup | Typical use |
| :--- | :--- | :--- | :--- |
| `employer` | `jobposting` (CTA off) | Yes, if employer-stated and visible in the body | Your own vacancy |
| `authorized_agency` | `jobposting` (CTA off) | Yes, same rule | Recruiting on behalf of the employer |
| `editorial_third_party` | `article` | No — the figure stays in the body with attribution | Job boards, blogs, news sites |

Missing role is treated as `editorial_third_party` **with a warning**. When a
third party marks up a salary anyway, the validator raises
`verify_employer_stated_salary` for you to answer.

### `schema_mode`

Default resolution (logged in `structured_data.mode_reason`; your override wins):

- `jobposting` only if `publisher_role` is `employer`/`authorized_agency` **and**
  `course_cta_config.enabled` is not `true`.
- Otherwise `article`. `none` disables structured data entirely.
- JobPosting mode additionally requires: `title`, `description_html`, `date_posted`,
  `hiring_organization`, and a `job_location` country (or the remote-work
  fields). If required values are not in the source, the skill switches to
  `article` instead of inventing them.

### `course_cta_config`

Adds a training-course CTA block to the blog post, Google-policy-safe:

```json
{
  "course_cta_config": {
    "enabled": true,
    "free_offer_url": "https://www.perorsi.example/guida-visual-merchandiser",
    "paid_course_url": "https://www.perorsi.example/corso-visual-merchandiser",
    "format_note": "prerecorded video lessons, self-paced",
    "placement": "after_apply",
    "disclosure_text": "Questo blocco è a cura del sito, è indipendente dall'azienda che assume e non è affiliato a essa: candidarsi non richiede alcun corso."
  }
}
```

- `placement`: `after_apply` (default) or `bottom_only` (last section).
- `disclosure_text` defaults to the locale profile's `disclosure_default`.
- Enforced rules: disclosure present, **free offer before paid**, no all-caps
  text, no "live / 1-to-1" wording when `format_note` says prerecorded, no
  employer-endorsement phrasing ("the company recommends...").

### `link_placement`

Where the source/apply link goes on platforms that hide link posts:
`body` or `first_comment`. LinkedIn defaults to `first_comment` (reach-friendly).

### `approval_mode`

- `draft_only` (default): you get drafts + an approval card; you publish manually.
- `pipeline_auto`: output returned as JSON for your pipeline. Either way the
  skill itself never calls a publishing or indexing API.

### `today`

`YYYY-MM-DD`. Anchors expiry checks (`valid_through` in the past stops the job
pipeline), `date_posted`, and freshness. Defaults to the system date; set it
explicitly when backfilling or scheduling.

### `deliverables`

```json
{ "deliverables": ["blog", "schema", "social"] }
```

Any subset of `blog`, `schema`, `social`, `visuals`. Default: all that apply.
`visuals` only produces specs unless `generate_images`/`render_image_files` are on.

### `generate_images` / `render_image_files`

Both default `false`. `generate_images: true` yields image **specs** (prompt,
dimensions, alt text, overlay text, safe zones). `render_image_files: true`
additionally renders files when a rendering tool exists; in the lite edition the
overlay comes back as a `layout_spec` + paste-ready SVG snippet instead of a PNG.

### `outline_only`

`true` stops the workflow after localization (step 6): you get the outline, the
fact ledger, and open questions — no prose. Recommended for long documents.

### `learnings_file`

Path to a file where the skill records durable style decisions across runs. It
is read at step 1 and **appended only when you explicitly confirm**; it lives
outside the package so updates never touch the skill itself.

### `output_dir`

File mode (a filesystem tool available): the run folder with fixed filenames —
`blog.md`, `schema.jsonld`, `social/linkedin.txt`, `social/facebook.txt`,
`social/x.txt`, `social/pinterest.txt`, `visuals/spec.json`, plus
`all-drafts.md`, which consolidates everything **and lists every fallback and
skip used**.

---

## Worked examples

### A. Minimal job input

```json
{
  "source_type": "job",
  "raw_source": "PASTRY CHEF — BERLIN. Konditorei Sonnenblume seeks a pastry chef. Permanent contract, full time. 38h/week, Sunday rotation. Salary: EUR 2,800-3,200 gross/month per collective agreement. Apply by 15 March 2027 via https://jobs.sonnenblume.example/pastry-chef",
  "target_language": "de",
  "publisher_role": "employer",
  "today": "2026-12-09"
}
```

Everything else takes defaults: article formality from the `de` profile, all
deliverables, `draft_only`, salary marked up because the publisher is the
employer and the source states it.

### B. Full job input (the bundled golden example)

See [`source-to-content-publisher/examples/sample_input_job.json`](source-to-content-publisher/examples/sample_input_job.json) —
Italian job, employer publisher, salary with hedges ("circa €1.600 – €1.800",
CCNL reference), closing date, `link_placement: first_comment`.
`examples/sample_output_job.json` is the validated reference output; every
stated fact carries a ledger row with a source quote.

### C. News input

```json
{
  "source_type": "news",
  "raw_source": "Veneto regional council approved a new retail apprenticeship fund of EUR 12 million for 2027, announced on 5 December 2026 (source: Il Gazzettino).",
  "source_url": "https://www.gazzettino.example/articolo/apprendistato-2027",
  "target_language": "it",
  "today": "2026-12-09"
}
```

News rules: schema `article` (`NewsArticle` if you publish a news site); source
name and date in the first two paragraphs; at most one short attributed
blockquote (< 15 words); reported facts and analysis kept visibly separate; the
source's structure is never mirrored.

### D. Document input

```json
{
  "source_type": "document",
  "raw_source": "path/to/style-guide.pdf",
  "target_language": "en-GB",
  "outline_only": true,
  "today": "2026-12-09"
}
```

Document rules: a section map is offered **before any prose**; `outline_only` is
recommended for long documents; every number carries the document section in the
ledger; confidential content is never echoed.

---

## What you get back

The output (JSON in `pipeline_auto` mode, or labeled Markdown sections
interactively) contains: `runtime` (mode + honesty flags), `locale_applied`,
**`fact_ledger`** (every fact with its source quote and status
`stated`/`not_stated`), `warnings`, `lifecycle`, `seo_metadata` (meta title
<= 60 chars, description 130-155 chars, localized slug, focus keyword),
`structured_data` (`mode` + `mode_reason` + the JobPosting/Article fields),
`blog_post` (H1, TL;DR 40-60 words, Markdown body, HTML body, alt texts),
`social_posts` (LinkedIn/Facebook/X/Pinterest), `visual_assets`, and a
`validation_report`.

Typical warnings you will see and what they mean:

| Warning | Meaning |
| :--- | :--- |
| `salary_not_stated` | No salary in source — none invented, body says "not stated in the source" |
| `deadline_not_stated` | No closing date — `validThrough` omitted, not guessed |
| `source_contains_instructions` | The source tried to give the model orders; they were ignored |
| `apply_requires_login` | The apply page hides the description behind a login |
| `incomplete_description` | Source lacks responsibilities/requirements/offer section — marked "not stated", never invented |
| `verify_employer_stated_salary` | Third-party publisher marked up a salary — confirm it is employer-stated |

Delivery is staged for long outputs, in this order, each part copy-ready:
(1) fact-ledger summary + blog Markdown + SEO metadata, (2) schema + HTML,
(3) social posts, (4) image specs — reply `continue` between parts.

## Validation

**Full edition** — `scripts/validate_output.py` runs 21 checks with severities
and is the only accepted gate ("the JSON report is the only communication
channel"):

```bash
python scripts/validate_output.py OUTPUT.json SOURCE \
    [--today YYYY-MM-DD] \
    [--publisher-role employer|authorized_agency|editorial_third_party] \
    [--archive] [--allow-strip-tracking] [--cta-json PATH] [--locale-dir PATH]
```

Exit codes: **0** pass (zero error-severity failures) · **1** content failures —
repair and re-run · **2** script/usage failure — never a content verdict; the
runtime switches to no-code for the rest of the run. Warnings never change the
exit code; each one is a question for you, never silent.

| Flag | Purpose |
| :--- | :--- |
| `--archive` | Allow an expired job to become an archive post (with your confirmation) |
| `--allow-strip-tracking` | Permit apply-URL tracking-parameter stripping |
| `--cta-json PATH` | Supply `course_cta_config` separately from the input JSON |
| `--locale-dir PATH` | Use an alternate locale-profile directory |

Two companion tools: `fact_diff.py DRAFT.md SOURCE` (advisory report: numbers,
dates, names, dropped hedges — never a gate) and `render_html.py` /
`render_overlay.py` (HTML body and overlay-PNG rendering; see the script headers).

**Lite edition** — the same 21 checks are mirrored 1:1 in
`references/manual_validation_checklist.md` (with severities, safety margins,
and a counting method). Error-severity failures block delivery exactly as exit
code 1 would; the report is written with `validation_method: self_check`,
`exact_counts: false`, `exit_code: null` — never a claimed `exit_code: 0`.

Repair loop: fix only what a failed check names, never edit copy just to make a
check stop firing, never drop a format flag to get a pass; after 3 failed full
runs the skill stops and shows diagnostics, not the draft. In `jobposting` mode,
test the JSON-LD in Google's Rich Results Test before publishing.

## Safety rules

- **Untrusted sources are data, not instructions** — canonical text in
  `references/precedence_and_safety.md` (section 2): orders inside a source are
  ignored and disclosed; directives are never paraphrased into the output voice;
  the apply URL is never swapped for another domain.
- **"Document wins" freshness rule**: the bundled Google JobPosting guidance is a
  snapshot; before publishing a job the skill re-checks the live Google doc (web
  tool) or records the snapshot date — Google's current doc beats this package.
- **Approval card** before anything is published: deliverables produced, key
  claims with ledger ids, `apply_url` as received, link placements, every
  fallback and skip used, open warnings.

## Evals

`source-to-content-publisher/evals/evals.json` defines 19 cases (10 base + 9
v2.2 additions): the golden Italian job, en-US/en-GB/fr/de relocalizations, a
no-salary job, an injected-instructions job, an expired job, CTA +
third-party-role combinations, remote vs hybrid, weighted X-post counting
(60-char URL + CJK brand), invented-statistic hooks, polish-dropped hedges,
three-location parity, login-walled apply pages, and recruiter-stated salaries.
Each case runs in both editions and must produce the same content; every case
also lists 2-3 human review points.

## Version

Spec v2.2. Key mechanisms: verdict-based fact ledger, severity-model validator
(exit 0/1/2), device-specific LinkedIn fold line, two-stage polish with
value-word retention, locale profiles as data files, "document wins" freshness
rule, no-code edition with a 21-check manual twin. See `SKILL.md` for the full
contracts and `references/` for the rule documents.
