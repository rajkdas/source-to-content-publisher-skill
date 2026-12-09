# JobPosting Schema Rules (canonical for module 5.3)

Source of truth: Google Search Central, "Job posting (JobPosting) structured
data" — https://developers.google.com/search/docs/appearance/structured-data/job-posting

## Snapshot (freshness rule)

- Bundled snapshot date: **2026-12-09** (full page text re-verified; 23 facts
  listed below).
- Before building the JSON-LD, if a web tool exists, confirm the
  required-property list against the live Google page and record the check in
  `runtime.notes`. Without a web tool, use this bundled snapshot and record its
  date in `runtime.notes`.
- **If the docs contradict the spec, the docs win.** Update this file and the
  snapshot date, then re-run the validator.
- Re-verification policy is an owner decision (spec open item 12.8: quarterly or
  per release).

## The 23 verified facts

**Structure and properties**

1. Required properties: `title`, `description`, `datePosted`, `hiringOrganization`,
   `jobLocation` (with `addressCountry`). Remote jobs: "The `jobLocation`
   property isn't required if `applicantLocationRequirements` is present."
2. Recommended: `validThrough`, `employmentType`, `directApply`, `identifier`,
   `baseSalary`, `jobLocationType`, `applicantLocationRequirements`. Beta
   (labeled on the page): `educationRequirements`, `experienceRequirements`.
3. `employmentType` values, case-sensitive, one or more in an array:
   `FULL_TIME`, `PART_TIME`, `CONTRACTOR`, `TEMPORARY`, `INTERN`, `VOLUNTEER`,
   `PER_DIEM`, `OTHER`.
4. "The structured data must appear on the same page as the job description that
   job seekers can read in their browser." Markup must match visible content.
5. `validThrough`: "If a job posting never expires, or you do not know when the
   job will expire, do not include this property." Removal page: "Failure to
   take timely action on expired jobs may result in a manual action."
6. One job per page; no `JobPosting` on list pages ("Irrelevant content" policy
   and technical guidelines).
7. Third-party sites: "don't attempt to modify the job title... provide the title
   as you received it from the employer."
8. Content policies apply to a blog that adds a course offer: "Advertisements
   disguised as a job posting" is not allowed; postings on behalf of an
   organization without authorization are not allowed; misrepresentation
   includes "falsely implying affiliation with, or endorsement by, another
   individual or organization"; "content that doesn't add any value to the job
   posting" is not allowed; postings that require payment from applicants are
   not allowed; a posting must have a clear way to apply.
9. "Jobs marked as TELECOMMUTE must be fully remote. Don't mark up jobs that
   allow occasional work-from-home..." The description "must clearly state that
   the job is 100% remote."
10. **`baseSalary`: "Only employers can provide `baseSalary`."** It is "the
    actual base salary for the job, as provided by the employer (not an
    estimate)". A third-party republisher must never estimate or convert;
    include it only when the employer stated it and it is visible on the page.
11. **`description` must be a complete representation** of the job "including
    job responsibilities, qualifications, skills, working hours, education
    requirements, and experience requirements", and "can't be the same as the
    `title`". Recognized tags: `p`, `ul`, `li`; breaks via `br`, `p`, or
    newline; header and character-level tags are not recognized but safe. The
    "Incomplete content" policy makes gaps a data-quality warning
    (`incomplete_description`), never an invitation to invent.
12. **`title` best practices**: job title only; no job codes, addresses, dates,
    salaries, or company names; never use `name` instead of `title`;
    special-character stuffing risks "Spammy Structured Markup". This does not
    override the third-party as-received rule (fact 7).
13. **`validThrough` is "required for job postings that have an expiration
    date"** — include it whenever the source states a closing date; omit only
    when unknown or never-expiring.
14. **Multiple locations are an array** — "If the job has multiple locations,
    add multiple `jobLocation` properties in an array."
15. **`hiringOrganization`**: the company, not the branch ("Starbucks, Inc", not
    "Starbucks on Main Street"); `"confidential"` for anonymous hiring;
    third-party logo goes on `hiringOrganization` with an aspect ratio between
    0.75 and 2.5, and "The `logo` property is only eligible to be shown on your
    job site, and isn't treated as the canonical logo."
16. **Remote property combinations** — three scenarios:
    `applicantLocationRequirements` + `jobLocationType`; `jobLocation` +
    `jobLocationType`; or all three. "If a remote job doesn't contain
    `applicantLocationRequirements`, Google shows the job to anyone in the
    country specified in `jobLocation`." Flag that choice to the user.
17. **`directApply`** means "a short and simple application process... without
    unnecessary intermediate steps"; apply instructions "must be for directly
    contacting the actual company hiring for the job, or their representative."
18. **Canonical URLs** for the same job under different URLs on the same site.
19. **Indexing API**: "For job posting URLs, we recommend using the Indexing API
    instead of sitemaps because the Indexing API prompts Googlebot to crawl your
    page sooner." Sitemap hygiene: accurate `lastmod`, no list or search pages,
    canonical page in the sitemap.
20. **Rich Results Test** is the named validation step: "Validate your code using
    the Rich Results Test."
21. **The "Editorial content" policy in full**: no "obstructive text and images,
    excessive and distracting ads, or content that doesn't add any value to the
    job posting"; no grammatically incorrect content; proper capitalization;
    "avoiding writing text in all caps"; "only use acronyms or abbreviations
    that are widely understood." This policy governs the course-CTA block.
22. **"Jobs without a way to apply" includes login-walled descriptions**: "Users
    must be able to see the job posting details without the need to login."
23. **Beta details**: `educationRequirements.credentialCategory` uses
    `high school`, `associate degree`, `bachelor degree`, `professional
    certificate`, `postgraduate degree`, or `no requirements`;
    `experienceRequirements.monthsOfExperience` is the minimum months; both must
    also be described in `description`. Google "continues to support
    TELECOMMUTE as an `additionalProperty`" but encourages the new schema. Most
    properties occur once unless stated otherwise.

## Field-by-field output rules

- `title_as_received`: copy the source title; strip only line breaks and
  surrounding spaces. `h1_title` and `title_display` may differ.
- `description_html`: only `p`, `ul`, `li`, `br`. Never the same as the title.
  Missing section -> `incomplete_description` warning + "not stated in the
  source" on the page.
- `employment_type`: map source words to the eight allowed values; a list when
  the source names several; `OTHER` only if nothing fits.
- `identifier`: the employer's job ID or reference code if present; otherwise omit.
- `hiring_organization.name`: the company, not the branch; `"confidential"` only
  when the employer is anonymous in the source. `logo_url` on third-party sites:
  aspect ratio 0.75-2.5, only if the site may show it.
- `job_location`: array with one element, or several when the source states
  multiple locations. Remote combos follow fact 16.
- `direct_apply`: `true` only when the apply path is short and simple (no
  repeated logins or intermediate steps) and points to the actual employer or
  their representative.
- `lifecycle`: if `valid_through` is before `today`, set `status: expired`, add
  warning `job_expired`, and stop unless the user confirms an archive post.
  When the source states a closing date, `valid_through` is required.
- Duplicate job under another URL -> return `canonical_url` and warning
  `possible_duplicate`.
- Include a field only if its value is in the ledger with `status: stated`. No
  empty or guessed values.

## Delivery reminders (notes for the owner; the skill never calls these)

- Google recommends the Indexing API for job URLs (fact 19) — the call belongs
  to the owner's publishing stack, not this skill.
- Validate with the Rich Results Test before publishing (fact 20); in `no_code`
  mode say this line in the delivery.
