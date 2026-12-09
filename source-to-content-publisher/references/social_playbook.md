# Social Playbook (canonical for module 5.4)

## Evidence-tier registry (canonical definitions)

Every reach/engagement number written anywhere carries a tier tag **and a date**:

| Tag | Meaning | Trust |
| :--- | :--- | :--- |
| `[platform]` | Stated by the platform itself (docs, product UI) | Highest |
| `[vendor]` | Stated by a tool vendor (AuthoredUp, shielding tools); unverified by the platform | Medium |
| `[crowd]` | Community consensus from practitioners | Low |
| `[inference]` | Our own reasoning | Lowest |

Rules:
- Un-tagged numbers must not be written into any output.
- Engagement multipliers ("saves weigh 5x a like", "reply = 27x") are
  owner-planning numbers only. They live in this file with their tiers and are
  **never** written into output copy or implied by wording. The validator warns
  on any `Nx` pattern in copy.
- Platform hard limits (`[platform]`, stable): X 280 weighted chars; LinkedIn
  3,000; Pinterest title 100 / description 500.

## LinkedIn fold table [vendor], dated 2026-12

The three studied repos disagree (140 / 210 / 60-90), so we publish a range and
a device split, not a fact:

| Device | Visible before the fold | Rule |
| :--- | :--- | :--- |
| Mobile (majority of feed views) | ~140 chars `[vendor]` | The hook must land its key point before ~140 chars. |
| Desktop | ~210 chars `[vendor]` | Treat anything past 210 as invisible. |

## Hooks

Allowed patterns (use one only if it is true):
- role + place;
- direct question to the reader;
- requirement-fit ("If you already do X, read this");
- skill bridge;
- deadline **only when `valid_through` is stated**.

Banned: invented urgency, invented numbers, "nobody tells you" curiosity bait,
fake personal stories, all-caps openers. Hook templates that embed statistics
("I analyzed 500 viral threads...") stay banned unless the number exists in the
fact ledger.

## Platform table

| Platform | Hook | Body | Limits | Link |
| :--- | :--- | :--- | :--- | :--- |
| LinkedIn | Key point in the first ~140 characters (mobile fold). Never rely on text after 210. | 3-5 bullet points: role impact, place, key requirement. Soft mention of the free lesson if CTA enabled and not misleading. | 700-1,300 chars (platform max 3,000). 3-5 hashtags `[vendor]` (default; 0-3 niche also defensible — never present the count as a platform rule). | `first_comment` by default. |
| Facebook | Conversational question about the place or role. | Short paragraphs. Clear action to read the full post. | 300-600 chars. 2-4 hashtags. | In body. |
| X | Role + place + one tag. | One idea. | <= 280 **weighted** chars (algorithm below). URL counts 23. CJK and most emoji count 2. 1-2 hashtags. | In body as `{URL}`. |
| Pinterest | Keyword first: role + place + "job" in the local word. Keyword in the first 40 characters of the title. | Describe what the reader gets. End with a plain action. | Title <= 100. Description <= 500. 2-5 hashtags. | Pin destination URL (not in text). |

## X weighted-count algorithm (exact; mirrors the validator)

1. Strip Markdown formatting.
2. Replace every `https?://\S+` match (and the `{URL}` placeholder) with 23
   characters.
3. Count remaining code points: 2 for Hangul AC00-D7A3, CJK 2E80-A4CF and
   F900-FAFF, fullwidth FF00-FF60, emoji/symbol 1F000-1FAFF and 2600-27BF; 1
   otherwise.

## Engagement multipliers (owner planning only — never in copy)

| Claim | Tier | Date | Use |
| :--- | :--- | :--- | :--- |
| "Comments weigh more than likes in feed ranking" | `[vendor]` | 2026-12 | Directional only |
| "Saves weigh ~5x a like" | `[vendor]` | 2026-12 | Directional only |
| "Reply = 27x reach of a like" | `[crowd]` | 2026-12 | Treat as folklore |

None of these have primary sources. They inform *how* the owner plans, not what
the copy says. No wording may imply a multiplier ("comment for 27x reach" is a
banned construction).

## Free-lesson mention

Optional per platform. If the lesson is paid or not related to the job, omit it
from social copy. Never imply the employer endorses it.

## Link placement

`link_placement` default: `first_comment` for LinkedIn, `body` for others.
Treat reach effects of body links as a setting to A/B, not a fact.
