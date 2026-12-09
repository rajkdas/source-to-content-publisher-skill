#!/usr/bin/env python3
"""fact_diff.py -- advisory diff of draft vs source (optional helper, spec 7).

Diffs the draft (markdown body + social copy) against the raw source for:
  - numbers (currency amounts, percentages, bare numbers)
  - dates
  - names (capitalized token sequences; heuristic)
  - hedges (quantifier/range words that must survive, spec 5.6)

This tool is a REPORT, not a gate: exit 0 whenever it runs (exit 2 only on
usage/unreadable input). The gate is validate_output.py. Its manual twin is
manual checklist items 2 and 3 in references/manual_validation_checklist.md.

Usage:
  fact_diff.py DRAFT.md SOURCE [--locale-dir PATH] [--json]
  fact_diff.py OUTPUT.json SOURCE     (extracts blog_post.markdown_body + social copy)

Interpretation:
  "number/date in draft not in source"  -> candidate invention; remove or ledger it
  "hedge in source missing from draft"  -> candidate dropped hedge; restore it
  "names in draft not in source"        -> check invented people/brands
"""

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

URL_RE = re.compile(r"https?://[^\s\)>\]\"']+")
HEDGE_FALLBACK = ["circa", "about", "approximately", "around", "at least", "almeno", "mindestens",
                  "environ", "aproximadamente", "up to", "fino a", "bis zu", "jusqu'à", "hasta",
                  "more than", "over", "oltre", "plus de", "más de", "mehr als", "from", "between",
                  "until", "by", "entro il", "part-time", "part time", "tempo parziale", "Teilzeit"]


def normalize(t):
    t = unicodedata.normalize("NFKC", str(t or ""))
    t = t.replace("\u2018", "'").replace("\u2019", "'").replace("\u2013", "-").replace("\u2014", "-")
    return re.sub(r"\s+", " ", t).casefold().strip()


def strip_markdown(t):
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t or "")
    return re.sub(r"[*_`#>]+", "", t)


def get_draft_text(draft_path):
    raw = Path(draft_path).read_text(encoding="utf-8")
    try:
        data = json.loads(raw)
        if isinstance(data, dict):
            parts = [data.get("blog_post", {}).get("markdown_body", ""),
                     data.get("blog_post", {}).get("tldr_ai_summary", "")]
            parts += [v for v in data.get("social_posts", {}).values() if isinstance(v, (str, dict))]
            text = "\n".join(x if isinstance(x, str) else json.dumps(x, ensure_ascii=False) for x in parts if x)
            if text.strip():
                return text
    except json.JSONDecodeError:
        pass
    return raw


def extract(draft_text, source_text, profile):
    d_clean = strip_markdown(URL_RE.sub(" ", draft_text))
    d_clean = re.sub(r"^\s*\d+[.)]\s", " ", d_clean, flags=re.M)
    d_clean = re.sub(r"#[\wÀ-ÿ]+", " ", d_clean)
    s_clean = strip_markdown(URL_RE.sub(" ", source_text))

    number_re = re.compile(r"\d[\d.,]*")
    dates_re = re.compile(r"\b\d{1,2}\s+[A-Za-zÀ-ÿ]{3,10}\s+\d{4}\b|\b\d{4}-\d{2}-\d{2}\b")
    name_re = re.compile(r"\b[A-ZÀ-Þ][a-zà-ÿ]+(?:\s+[A-ZÀ-Þ][a-zà-ÿ]+)*\b")

    def tokens(text):
        return set(number_re.findall(text)), set(dates_re.findall(text)), set(name_re.findall(text))

    d_nums, d_dates, _ = tokens(d_clean)
    s_nums, s_dates, _ = tokens(s_clean)

    def norm_set(s):
        return set(normalize(x) for x in s)

    def num_key(x):
        return x.strip(".,").replace(",", ".").rstrip("0").rstrip(".") if "." in x or "," in x else x

    s_num_keys = {num_key(x) for x in norm_set(s_nums)}
    extra_nums = sorted({x for x in d_nums if num_key(x) not in s_num_keys and num_key(x) not in normalize(s_clean)})

    extra_dates = sorted({normalize(d) for d in d_dates
                          if normalize(d) not in normalize(s_clean)
                          and not any(part in normalize(s_clean) for part in [normalize(d)])})

    draft_norm = normalize(draft_text)
    hedges = list((profile or {}).get("hedge_terms") or HEDGE_FALLBACK)
    src_scoped = []
    for sent in re.split(r"(?<=[.!?\n;])\s+", normalize(source_text)):
        if re.search(r"retribuzio|salary|salaire|gehalt|salario|scadenza|entro|deadline|closing|candidat|contratto|contract|vertrag|contrato|orario|horaire|arbeitszeit|jornada|esperienza|experience|erfahrung|experiencia|expérience|full[- ]time|temps plein|vollzeit", sent):
            src_scoped.append(sent)
    src_hedges, missing_hedges = set(), []
    for h in hedges:
        pat = r"\b" + re.escape(normalize(h)).replace("\\ ", "\\s+") + r"\b"
        for sent in src_scoped:
            if re.search(pat, sent):
                src_hedges.add(h)
                if not re.search(pat, draft_norm):
                    missing_hedges.append(h)
                break

    d_names = set(name_re.findall(d_clean))
    s_names = set(name_re.findall(s_clean))
    stop_names = {"In", "The", "And", "Le", "La", "Il", "Un", "Una", "Cosa", "Chi", "Come", "Offerta", "Lavoro", "Job", "Il", "Lo"}
    extra_names = sorted({n for n in d_names - s_names
                          if normalize(n) not in normalize(s_clean) and n.split()[0] not in stop_names})

    return {
        "numbers_in_draft_not_in_source": extra_nums[:30],
        "dates_in_draft_not_in_source": extra_dates,
        "hedges_required_by_source": sorted(src_hedges),
        "hedges_missing_in_draft": missing_hedges,
        "names_in_draft_not_in_source": extra_names[:30],
    }


def main(argv=None):
    ap = argparse.ArgumentParser(prog="fact_diff.py",
                                 description="Advisory draft-vs-source diff: numbers, dates, names, hedges.")
    ap.add_argument("draft", help="draft markdown file or pipeline output JSON")
    ap.add_argument("source", help="raw source (input JSON or plain text)")
    ap.add_argument("--locale-dir", help="locale profiles dir for per-language hedge terms")
    ap.add_argument("--json", action="store_true", help="JSON output (default: human-readable)")
    args = ap.parse_args(argv)

    try:
        draft_text = get_draft_text(args.draft)
    except OSError as exc:
        sys.stderr.write(f"fact_diff.py: unreadable draft: {exc}\n")
        return 2
    try:
        source_raw = Path(args.source).read_text(encoding="utf-8")
    except OSError as exc:
        sys.stderr.write(f"fact_diff.py: unreadable source: {exc}\n")
        return 2
    try:
        data = json.loads(source_raw)
        source_text = data.get("raw_source", source_raw) if isinstance(data, dict) else source_raw
        if not isinstance(source_text, str):
            source_text = json.dumps(source_text, ensure_ascii=False)
    except json.JSONDecodeError:
        source_text = source_raw

    profile = None
    if args.locale_dir:
        p = Path(args.locale_dir)
        if p.is_dir():
            for f in sorted(p.glob("*.json")):
                try:
                    profile = json.loads(f.read_text(encoding="utf-8"))
                    break
                except (json.JSONDecodeError, OSError):
                    continue

    result = extract(draft_text, source_text, profile)
    result["note"] = ("report only, not a gate; the delivery gate is validate_output.py "
                      "(exit 0/1/2 per spec 8)")
    if args.json:
        sys.stdout.write(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("fact_diff -- draft vs source (advisory report)")
        print(f"  numbers in draft not in source : {result['numbers_in_draft_not_in_source'] or 'none'}")
        print(f"  dates in draft not in source   : {result['dates_in_draft_not_in_source'] or 'none'}")
        print(f"  hedges required by source      : {result['hedges_required_by_source'] or 'none'}")
        print(f"  hedges MISSING in draft        : {result['hedges_missing_in_draft'] or 'none'}")
        print(f"  names in draft not in source   : {result['names_in_draft_not_in_source'] or 'none'}")
        print(f"  ({result['note']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
