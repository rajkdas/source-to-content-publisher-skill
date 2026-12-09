# Quality Pass (canonical for module 5.6)

The polish pass runs **twice, in a fixed order**, after the first draft, on blog
prose and social copy. It skips the key facts box, lists of requirements, and
structured data.

## Two-pass ownership table

| Pass | Owns | Must not touch |
| :--- | :--- | :--- |
| Pass 1 — words | Banned vocabulary (tiered dictionary, see `ai_patterns_dictionary.md`), filler, stacked hedges, repeated openers, stock phrases | Sentence structure, facts, layout |
| Pass 2 — structure | Sentence-length spread, repeated sentence openers, parallel negation, tricolons, neat-paragraph-ending patterns; pick **1-2 structural interventions per piece, vary them across pieces** | Word choices already made in pass 1, facts |

Voice is not a third pass here: voice comes from the brand-voice input (file set
or inline object). If none exists, keep the locale profile's register.

## Calibration

- **Short-text rule.** Under ~400 words (X, Pinterest, short Facebook), run a
  reduced audit set: theme explicitness, hedging, specificity, shape
  convergence. Structural moves like tangents and time jumps need room; skip
  them.
- **Frequency, not presence.** A banned word is an error per occurrence; a
  structural pattern is a warning only when its density crosses the per-language
  floor. Presence-only rules cause repair-loop thrash.
- **Convergence trap.** "When you avoid one AI pattern, don't fall into a new
  one." The fix for a cliche is never another cliche.
- **Hedge preservation.** Quantifiers and ranges from the source (circa, about,
  at least, up to, from X to Y, part-time, until) must survive both passes. The
  polish pass never tightens, rounds, or drops them. Canonical enforcement:
  validator `hedge_preservation` + manual checklist item 3.
- **Loop budget.** One full polish cycle; a second cycle only for failed checks.
  Past two cycles the text over-edits into choppy, voiceless prose.

## Not allowed in any pass

New facts, invented examples, invented quotes, invented anecdotes, added
numbers, "plausible-specificity frames" (first-person experience the source does
not contain). Missing specifics are requested from the user, never manufactured.

## Stock-phrase lists (per language)

Canonical machine-readable lists live in `data/locale_profiles/<locale>.json`
(`stock_phrases`); the validator reads them from there. The lists below are the
same content for the human pass — if they ever differ, the JSON files win.

- **it:** in un mondo in continua evoluzione; non cercare oltre; opportunita
  imperdibile; non perdere l'occasione; realizza il tuo sogno; la tua carriera
  decolla; un ambiente dinamico e stimolante; immergersi nel.
- **en:** in today's fast-paced world; look no further; game-changer; unlock
  your potential; dive into; elevate your; take your career to the next level;
  in the ever-evolving landscape; it's important to note that.
- **fr:** dans un monde en constante evolution; ne cherchez plus; opportunite a
  ne pas manquer; un environnement dynamique et stimulant; plongeons dans.
- **es:** en un mundo en constante evolucion; no busques mas; oportunidad
  imperdible; un ambiente dinamico y estimulante; sumergete en.
- **de:** in einer sich standig verändernden Welt; suchen Sie nicht weiter; ein
  dynamisches und inspirierendes Umfeld; tauchen Sie ein in.

## Language-agnostic checks

Sentence-length spread, repeated sentence openers, repeated n-grams, uniform
paragraph lengths. Do **not** claim the text "beats AI detectors". The goal is
clear, natural writing.

Re-run the validator after the pass. `fact_diff.py` (advisory) can list numbers,
dates, and hedges that the pass may have moved.
