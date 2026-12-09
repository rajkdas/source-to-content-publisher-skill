#!/usr/bin/env python3
"""validate_output.py -- the delivery gate for source-to-content-publisher.

Contract (spec v2.2 section 8):
  Input : the pipeline output JSON + the raw source (JSON input file or plain text).
  Output: a JSON report on stdout. The report is the only communication channel.
  Exit  : 0 = pass (zero error-severity failures)
          1 = content failures found (exit 1 is a content verdict; repair and re-run)
          2 = script or usage failure (bad arguments, unreadable input, crash).
              Exit 2 is never a content verdict: the runtime switches to no_code mode.

Warnings never change the exit code. The model parses the JSON report; it never
accepts a prose "looks clean".

Anti-gaming contract (belongs to the caller, enforced by SKILL.md workflow):
  - Never edit a draft only to make a check stop firing; fix what the check names.
  - Never drop a format flag or an input field to get a pass.
  - Treat warnings as questions to answer, not orders.
  - Max 3 failed full runs, then stop and present diagnostics, not the draft.

Honest approximations (documented, not hidden):
  - "Employer-stated" salary cannot be proven from text alone; when
    publisher_role is editorial_third_party and baseSalary is marked up, the
    script emits warning `verify_employer_stated_salary` for the user to answer.
  - Markup parity checks the values Google renders (title, org, locations,
    employment type, salary, dates via locale variants, identifier); it does not
    diff prose paragraph by paragraph.

Usage:
  validate_output.py OUTPUT.json SOURCE [--today YYYY-MM-DD]
      [--publisher-role {employer,authorized_agency,editorial_third_party}]
      [--archive] [--allow-strip-tracking] [--cta-json PATH] [--locale-dir PATH]

SOURCE may be the original input file (fields raw_source/today/publisher_role/
course_cta_config are read from it) or a plain text file with the source text.
"""

import argparse
import json
import re
import sys
import unicodedata
from datetime import date, datetime
from pathlib import Path

# --------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------

EMPLOYMENT_ENUM = {
    "FULL_TIME", "PART_TIME", "CONTRACTOR", "TEMPORARY",
    "INTERN", "VOLUNTEER", "PER_DIEM", "OTHER",
}

LEDGER_VERDICTS = {"supported", "fixed", "cut"}

ALLOWED_DESCRIPTION_TAGS = {"p", "ul", "li", "br"}

MONEY_SYMBOLS = "€$£¥"

# Sentence-scope keywords that mark a sentence as salary / deadline / contract /
# schedule / experience statement (hedge preservation scope, spec 8 row 6).
SCOPE_KEYWORDS = {
    "money": [r"\d\s*(?:eur|euro|usd|gbp|chf|dollari|sterline|franchi)\b", "retribuzio", "salary", "salaire", "gehalt", "lohn",
              "rémunération", "remuneration", "salario", "stipendio", "brutto", "brut ", "gross pay", "lordo"],
    "deadline": ["scadenza", "entro", "chiude", "deadline", "closing date", "candidature", "candidarsi", "candidatura",
                 "apply by", "applies until", "apply until", "dépôt", "bewerbungsfrist", "inscripciones", "postulaciones",
                 "closes on", "closing"],
    "contract": ["contratto", "contract", "contrat", "vertrag", "contrato", "indeterminato", "indéterminée", "unbefristet",
                 "determinato", "durée déterminée", "befristet", "fixed-term", "cdd", "cdi", "full time", "full-time",
                 "temps plein", "vollzeit", "jornada completa", "tempo pieno", "tiempo completo", "indefinido", "indefinito"],
    "schedule": ["ore settimanali", "hours per week", "hours/week", "orario", "horaire", "arbeitszeit", "wochenstunden",
                 "jornada", "heures hebdomadaires", "shift", "turni", "wochenweise", "per week", "pro Woche", "40 h"],
    "experience": ["esperienza", "experience", "erfahrung", "experiencia", "expérience", "anni di", "years of", "ansätze jahre", "jahre"],
}

REMOTE_100_PATTERNS = [
    r"100\s*%\s*(?:remote|remoto|remota|télétravail|telearbeit|a distancia|home\s?office)",
    r"\b(?:fully|completamente|vollständig|completamente|totalmente)\s+(?:remote|remoto|remota|telearbeit|en remoto|im home office)",
    r"\bfull\s+remote\b",
    r"télétravail\s+complet",
    r"\bremoto\s+al\s+100\s*%",
]

REMOTE_WORD = re.compile(r"\b(?:remote|remoto|remota|télétravail|telearbeit|a distancia|home office|full remote)\b", re.I)

URL_RE = re.compile(r"https?://[^\s\)>\]\"']+")

PLACEHOLDER_PATTERNS = [
    (re.compile(r"\bTODO\b"), "TODO marker"),
    (re.compile(r"\bTBD\b"), "TBD marker"),
    (re.compile(r"\bDRAFT\b"), "draft marker"),
    (re.compile(r"\[TO WRITE\]", re.I), "placeholder [TO WRITE]"),
    (re.compile(r"\[INSERT[^\]]*\]", re.I), "placeholder [INSERT ...]"),
    (re.compile(r"\[PLACEHOLDER\]", re.I), "placeholder [PLACEHOLDER]"),
    (re.compile(r"\[\.\.\.\]"), "placeholder [...]"),
    (re.compile(r"lorem ipsum", re.I), "lorem ipsum"),
    (re.compile(r"\bXXX\b"), "XXX marker"),
    (re.compile(r"【[^】]*】"), "CJK placeholder bracket"),
    (re.compile(r"\{\{[^}]*\}\}"), "unfilled {{template}} slot"),
    (re.compile(r"\{URL\}"), "{URL} token (allowed only in the X post body)"),
]

MULTIPLIER_RE = re.compile(r"\b\d+(?:[.,]\d+)?\s*[x×]\b")

MONTHS_FALLBACK = {
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
    "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12,
    "januar": 1, "februar": 2, "märz": 3, "mai": 5, "juni": 6, "juli": 7, "oktober": 10,
    "dezember": 12, "gennaio": 1, "febbraio": 2, "marzo": 3, "aprile": 4, "giugno": 6,
    "luglio": 7, "agosto": 8, "settembre": 9, "ottobre": 10, "novembre": 11, "dicembre": 12,
    "janvier": 1, "février": 2, "avril": 4, "août": 8, "septembre": 9, "octobre": 10,
    "décembre": 12, "enero": 1, "febrero": 2, "abril": 4, "junio": 6, "julio": 7,
    "agosto": 8, "septiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
}

apply_url = None  # set in main() from source


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------

def normalize(text):
    """Casefold + collapse whitespace + unify quotes/apostrophes/dashes."""
    if text is None:
        return ""
    t = str(text)
    t = unicodedata.normalize("NFKC", t)
    t = t.replace("\u2018", "'").replace("\u2019", "'")
    t = t.replace("\u201c", '"').replace("\u201d", '"')
    t = t.replace("\u2013", "-").replace("\u2014", "-")
    t = t.replace("\u00a0", " ")
    t = re.sub(r"\s+", " ", t)
    return t.casefold().strip()


def strip_markdown(text):
    """Remove markdown syntax, keep the words (for word/char counting)."""
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text or "")
    t = re.sub(r"[*_`#>]+", "", t)
    return t


def strip_urls(text):
    return URL_RE.sub(" ", text or "")


def collect_strings(obj):
    """Recursively collect string values from the social/seo dicts."""
    out = []
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, list):
        for item in obj:
            out.extend(collect_strings(item))
    elif isinstance(obj, dict):
        for v in obj.values():
            out.extend(collect_strings(v))
    return out


def x_weighted_count(text):
    """Exact X/Twitter weighted count (spec 8 row 3).

    Replace every URL (and the {URL} placeholder) with 23 chars, then count
    code points: 2 for Hangul AC00-D7A3, CJK 2E80-A4CF / F900-FAFF, fullwidth
    FF00-FF60, emoji/symbol 1F000-1FAFF and 2600-27BF; 1 otherwise.
    """
    t = strip_markdown(text or "")
    t = t.replace("{URL}", "https://x.invalid/PLACEHOLDER23")
    total = 0
    last = 0
    for m in URL_RE.finditer(t):
        total += count_segment(t[last:m.start()]) + 23
        last = m.end()
    total += count_segment(t[last:])
    return total


def count_segment(seg):
    total = 0
    for ch in seg:
        o = ord(ch)
        if 0xAC00 <= o <= 0xD7A3:
            total += 2
        elif 0x2E80 <= o <= 0xA4CF or 0xF900 <= o <= 0xFAFF:
            total += 2
        elif 0xFF00 <= o <= 0xFF60:
            total += 2
        elif 0x1F000 <= o <= 0x1FAFF or 0x2600 <= o <= 0x27BF:
            total += 2
        else:
            total += 1
    return total


def word_count(text):
    return len([w for w in re.split(r"\s+", strip_markdown(text or "").strip()) if w])


def number_variants(n, profile):
    """String variants under which a number may appear in locale-formatted text."""
    if n is None:
        return []
    try:
        iv = int(n)
    except (TypeError, ValueError):
        return [str(n)]
    variants = [str(iv)]
    thousands = profile.get("currency_format", "")
    sep = "." if "'.'" in thousands or "dot as thousands" in thousands else ","
    if iv >= 1000:
        variants.append(f"{iv // 1000}{sep}{iv % 1000:03d}")
    return variants


# --------------------------------------------------------------------------
# Date helpers
# --------------------------------------------------------------------------

def build_month_map(profiles):
    months = dict(MONTHS_FALLBACK)
    for p in profiles.values():
        for i, name in enumerate(p.get("month_names", []), start=1):
            months[name.casefold()] = i
    return months


def parse_dates_in(text, month_map):
    """Return the set of ISO dates found in text (ambiguous D/M vs M/D: add both)."""
    out = set()
    t = normalize(text)
    for m in re.finditer(r"(\d{4})-(\d{2})-(\d{2})", t):
        try:
            out.add(date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat())
        except ValueError:
            pass
    for m in re.finditer(r"(\d{1,2})\s+([a-zà-ÿ]+)\s+(\d{4})", t):
        mon = month_map.get(m.group(2))
        if mon:
            try:
                out.add(date(int(m.group(3)), mon, int(m.group(1))).isoformat())
            except ValueError:
                pass
    for m in re.finditer(r"\b(\d{1,2})[./-](\d{1,2})[./-](\d{4})\b", t):
        d1, d2, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        for dd, mm in ((d1, d2), (d2, d1)):
            try:
                out.add(date(y, mm, dd).isoformat())
            except ValueError:
                pass
    return out


def date_variants(iso, profile):
    """All locale spellings under which an ISO date may appear in visible text."""
    try:
        d = datetime.strptime(iso, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return []
    months = [m.casefold() for m in profile.get("month_names", [])]
    variants = {iso}
    if 1 <= d.month <= 12 and months:
        mon = months[d.month - 1]
        variants.add(f"{d.day} {mon} {d.year}")
        variants.add(f"{d.day} {mon.capitalize()} {d.year}")
        variants.add(f"{d.day}. {mon} {d.year}")
        variants.add(f"{d.day} de {mon} de {d.year}")
    variants.add(d.strftime("%d/%m/%Y").lstrip("0"))
    variants.add(d.strftime("%d/%m/%Y"))
    variants.add(d.strftime("%d.%m.%Y"))
    variants.add(d.strftime("%m/%d/%Y"))
    return [v for v in variants if v]


# --------------------------------------------------------------------------
# Profiles
# --------------------------------------------------------------------------

def load_profiles(locale_dir):
    profiles = {}
    if locale_dir and Path(locale_dir).is_dir():
        for f in sorted(Path(locale_dir).glob("*.json")):
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
                profiles[data.get("locale", f.stem)] = data
            except (json.JSONDecodeError, OSError):
                continue
    return profiles


def pick_profile(profiles, target_language):
    tl = normalize(target_language).replace("_", "-")
    if not tl:
        return None, "no target_language in output.locale_applied"
    for key in (tl, tl.split("-")[0]):
        if key in profiles:
            return profiles[key], None
    for key, p in profiles.items():
        if p.get("language_code") == tl.split("-")[0]:
            return p, None
    return None, f"no bundled locale profile matches '{target_language}'"


# --------------------------------------------------------------------------
# Report
# --------------------------------------------------------------------------

class Report:
    def __init__(self):
        self.checks = []
        self.notes = []

    def add(self, name, severity, passed, measured=None, limit=None, message=None, details=None):
        self.checks.append({
            "name": name,
            "severity": severity,
            "pass": bool(passed),
            "measured": measured,
            "limit": limit,
            "message": message,
            "details": details or [],
        })

    def errors(self, name):
        return [c for c in self.checks if c["name"] == name and c["severity"] == "error" and not c["pass"]]

    def emit(self, notes_extra=None):
        failed = sorted({c["name"] for c in self.checks
                         if c["severity"] == "error" and not c["pass"]})
        n_errors = len([c for c in self.checks if c["severity"] == "error" and not c["pass"]])
        n_warnings = len([c for c in self.checks if c["severity"] == "warning" and not c["pass"]])
        report = {
            "script": "validate_output.py",
            "spec": "source-to-content-publisher v2.2, section 8",
            "exit_code": 0 if n_errors == 0 else 1,
            "summary": {"errors": n_errors, "warnings": n_warnings, "checks_total": len(self.checks)},
            "checks": self.checks,
            "failed_checks": failed,
            "notes": self.notes + (notes_extra or []),
        }
        return report


# --------------------------------------------------------------------------
# Source loading
# --------------------------------------------------------------------------

def load_source(path):
    """Return (source_text, source_meta). source_meta holds input-side fields."""
    raw = Path(path).read_text(encoding="utf-8")
    meta = {}
    try:
        data = json.loads(raw)
        if isinstance(data, dict):
            meta = data
            inner = data.get("raw_source", data)
            if isinstance(inner, str):
                text = inner
            elif isinstance(inner, dict):
                text = json.dumps(inner, ensure_ascii=False)
            else:
                text = json.dumps(data, ensure_ascii=False)
            return text, meta
        if isinstance(data, str):
            return data, meta
    except json.JSONDecodeError:
        pass
    return raw, meta


def sentences(text):
    parts = re.split(r"(?<=[.!?\n;])\s+", normalize(text))
    return [p for p in parts if p.strip()]


def in_scope(sentence):
    for group, kws in SCOPE_KEYWORDS.items():
        for kw in kws:
            if kw in sentence:
                return group
    return None


# --------------------------------------------------------------------------
# Main check logic
# --------------------------------------------------------------------------

def run_checks(out, source_text, meta, args, profiles, month_map, rep):
    profile, profile_err = pick_profile(profiles, (out.get("locale_applied") or {}).get("target_language", ""))
    if profile_err:
        rep.notes.append(profile_err)

    # ---- scan text domain (visible copy the gate audits) ----
    seo = out.get("seo_metadata") or {}
    blog = out.get("blog_post") or {}
    social = out.get("social_posts") or {}
    scan_parts = [
        blog.get("markdown_body", ""),
        blog.get("tldr_ai_summary", ""),
        blog.get("h1_title", ""),
        seo.get("meta_title", ""),
        seo.get("meta_description", ""),
        seo.get("og_image_alt") or "",
    ]
    scan_parts += collect_strings(blog.get("alt_texts") or [])
    scan_parts += collect_strings(social)
    scan_text = "\n".join(p for p in scan_parts if p)
    scan_norm = normalize(scan_text)
    body_norm = normalize(strip_markdown(blog.get("markdown_body", "")))

    # ---- 1. schema ----
    schema_fail = []
    for key in ("runtime", "locale_applied", "fact_ledger", "warnings", "lifecycle",
                "seo_metadata", "structured_data", "blog_post", "social_posts",
                "visual_assets", "validation_report"):
        if key not in out or out[key] is None:
            schema_fail.append(f"missing top-level key '{key}'")
    for key in ("meta_title", "meta_description", "slug", "focus_keyword",
                "secondary_keywords", "tags", "canonical_url", "og_image_alt"):
        if key not in seo:
            schema_fail.append(f"seo_metadata missing '{key}'")
    for key in ("h1_title", "tldr_ai_summary", "markdown_body", "html_body", "alt_texts"):
        if key not in blog:
            schema_fail.append(f"blog_post missing '{key}'")
    for platform in ("linkedin", "facebook", "twitter_x", "pinterest"):
        if platform not in social:
            schema_fail.append(f"social_posts missing '{platform}'")
    sd = out.get("structured_data") or {}
    mode = sd.get("mode")
    if mode not in ("jobposting", "article", "none"):
        schema_fail.append(f"structured_data.mode invalid: {mode!r}")
    elif mode == "jobposting":
        if not sd.get("jobposting"):
            schema_fail.append("mode=jobposting but structured_data.jobposting is null")
        if sd.get("article"):
            schema_fail.append("mode=jobposting but structured_data.article is non-null")
    elif mode == "article":
        if not sd.get("article"):
            schema_fail.append("mode=article but structured_data.article is null")
        if sd.get("jobposting"):
            schema_fail.append("mode=article but structured_data.jobposting is non-null")
    else:
        if sd.get("jobposting") or sd.get("article"):
            schema_fail.append("mode=none but structured data objects are non-null")
    lifecycle = out.get("lifecycle") or {}
    if lifecycle.get("status") not in ("active", "expired", "unknown"):
        schema_fail.append("lifecycle.status must be active|expired|unknown")
    rep.add("schema", "error", not schema_fail,
            measured=f"{len(schema_fail)} problems" if schema_fail else "ok",
            limit="shape of spec section 4", details=schema_fail,
            message="output JSON does not match the section 4 shape" if schema_fail else None)

    # ---- 2. runtime consistency ----
    runtime = out.get("runtime") or {}
    vrep = out.get("validation_report") or {}
    rt_fail = []
    if runtime.get("mode") == "no_code":
        if runtime.get("validation_method") != "self_check":
            rt_fail.append("no_code mode requires runtime.validation_method=self_check")
        if vrep.get("exact_counts") is not False:
            rt_fail.append("no_code mode requires validation_report.exact_counts=false")
        if vrep.get("exit_code") == 0:
            rt_fail.append("no_code mode must never claim exit_code 0 (no script ran)")
        if runtime.get("html_source") != "model":
            rt_fail.append("no_code mode requires runtime.html_source=model")
    elif runtime.get("mode") == "code":
        if runtime.get("validation_method") != "script":
            rt_fail.append("code mode requires runtime.validation_method=script")
        if runtime.get("html_source") != "script":
            rt_fail.append("code mode requires runtime.html_source=script")
    rep.add("runtime_consistency", "error", not rt_fail, details=rt_fail,
            message="runtime block contradicts the mode rules (spec 2A)" if rt_fail else None)

    # ---- 3. lengths ----
    length_fail = []
    len_details = []

    def len_check(field, measured, low, high, aim=None):
        ok = True
        if high is not None and measured > high:
            ok = False
        if low is not None and measured < low:
            ok = False
        limit = f"{low}-{high}" if low is not None else f"<= {high}"
        if aim:
            limit += f" (aim {aim})"
        entry = {"field": field, "measured": measured, "limit": limit, "pass": ok}
        len_details.append(entry)
        if not ok:
            length_fail.append(f"{field}: {measured} vs {limit}")

    len_check("meta_title", len(seo.get("meta_title", "")), None, 60, "<=55")
    md_len = len(seo.get("meta_description", ""))
    len_check("meta_description", md_len, 130, 155, "138-150")
    len_check("tldr_words", word_count(blog.get("tldr_ai_summary", "")), 40, 60, "44-56")
    li = social.get("linkedin") or {}
    li_post = "\n\n".join(x for x in (li.get("hook", ""), li.get("body", ""), li.get("cta_line", "")) if x)
    len_check("linkedin_chars", len(li_post), 700, 1300, "800-1200")
    len_check("linkedin_hook_chars", len(li.get("hook", "")), None, 210,
              "key point before the ~140-char mobile fold (aim <=130)")
    fc = li.get("first_comment", "")
    if fc:
        len_check("linkedin_first_comment_chars", len(fc), None, 3000)
    fb = social.get("facebook") or {}
    fb_post = "\n\n".join(x for x in (fb.get("hook", ""), fb.get("body", ""), fb.get("cta_line", "")) if x)
    len_check("facebook_chars", len(fb_post), 300, 600, "340-560")
    pin = social.get("pinterest") or {}
    len_check("pinterest_title_chars", len(pin.get("title", "")), None, 100, "<=90")
    len_check("pinterest_description_chars", len(pin.get("description", "")), None, 500, "<=460")
    rep.add("lengths", "error", not length_fail,
            measured=json.dumps(len_details, ensure_ascii=False),
            limit="meta_title<=60; meta_description 130-155; tldr 40-60 words; LinkedIn 700-1300; "
                  "Facebook 300-600; Pinterest title<=100, description<=500",
            details=len_details, message="length checks failed" if length_fail else None)

    # ---- 4. x_length (weighted) ----
    tw = social.get("twitter_x") or {}
    x_text = "\n\n".join(x for x in (tw.get("hook", ""), tw.get("body", "")) if x)
    x_n = x_weighted_count(x_text)
    rep.add("x_length", "error", x_n <= 280, measured=x_n, limit="<=280 weighted",
            message="X post exceeds 280 weighted characters (URL=23, CJK/emoji=2)" if x_n > 280 else None)

    # ---- 5. hashtags (warning) ----
    hashtag_ranges = {"linkedin": (3, 5), "facebook": (2, 4), "twitter_x": (1, 2), "pinterest": (2, 5)}
    ht_details = []
    for platform, (low, high) in hashtag_ranges.items():
        tags = (social.get(platform) or {}).get("hashtags") or []
        n = len(tags)
        ok = low <= n <= high
        ht_details.append({"platform": platform, "measured": n, "limit": f"{low}-{high}", "pass": ok})
    rep.add("hashtags", "warning", all(d["pass"] for d in ht_details),
            measured=json.dumps(ht_details, ensure_ascii=False),
            limit="defaults tagged [vendor]; sources disagree - not a platform rule",
            details=ht_details,
            message="hashtag counts outside the [vendor] default range" if not all(d["pass"] for d in ht_details) else None)

    # ---- 6. numbers and dates ----
    num_fail = []
    src_norm = normalize(strip_urls(source_text))
    # user-supplied input fields (e.g. course_cta_config price) are traceable facts too
    try:
        src_norm += " " + normalize(json.dumps({k: v for k, v in meta.items()}, ensure_ascii=False, default=str))
    except (TypeError, ValueError):
        pass
    if args.cta_cfg:
        try:
            src_norm += " " + normalize(json.dumps(args.cta_cfg, ensure_ascii=False, default=str))
        except (TypeError, ValueError):
            pass
    today = args.today
    scan_no_urls = strip_urls(scan_text)
    # remove markdown list markers and hashtags so they are not misread as numbers
    scan_for_numbers = re.sub(r"^\s*\d+\.\s", " ", strip_markdown(scan_no_urls), flags=re.M)
    scan_for_numbers = re.sub(r"#[\wÀ-ÿ]+", " ", scan_for_numbers)
    scan_for_numbers = re.sub(r"^\s*\|\s*\d+\s*\|.*$", " ", scan_for_numbers, flags=re.M)
    span_set = []
    tokens = []
    cur_re = re.compile(rf"[{MONEY_SYMBOLS}]\s?\d[\d.,]*|\b\d[\d.,]*\s?(?:eur|usd|gbp|chf|euro|dollari|sterline|franchi)\b", re.I)
    for m in cur_re.finditer(scan_for_numbers):
        tokens.append(("currency", m.group(0)))
        span_set.append((m.start(), m.end()))
    for m in re.finditer(r"\b\d[\d.,]*\s?%", scan_for_numbers):
        tokens.append(("percent", m.group(0)))
        span_set.append((m.start(), m.end()))
    date_re = re.compile(r"\d{4}-\d{2}-\d{2}|\b\d{1,2}[./-]\d{1,2}(?:[./-]\d{2,4})?\b|\b\d{1,2}\s+[a-zà-ÿ]+\s+\d{4}\b", re.I)
    for m in date_re.finditer(scan_for_numbers):
        tokens.append(("date", m.group(0)))
        span_set.append((m.start(), m.end()))
    covered = set()
    for s, e in span_set:
        covered.update(range(s, e))
    for m in re.finditer(r"\d[\d.,]*", scan_for_numbers):
        if not any(s <= m.start() < e for s, e in span_set):
            tokens.append(("number", m.group(0)))

    def is_today_derived(tok):
        t = tok.strip().strip(".,")
        if t == today:
            return True
        try:
            d = datetime.strptime(t, "%Y-%m-%d").date()
            return d == today
        except ValueError:
            pass
        if t == str(today.year):
            return True
        variants = {f"{today.day}/{today.month}", f"{today.day:02d}/{today.month:02d}",
                    f"{today.day}.{today.month}.", str(today.day)}
        return t in variants

    for kind, tok in tokens:
        nt = normalize(tok).strip(".,;:")
        if not nt or is_today_derived(tok):
            continue
        if nt in src_norm:
            continue
        # a date token may be a re-formatting of a source date
        if kind == "date" and parse_dates_in(tok, month_map) & parse_dates_in(source_text, month_map):
            continue
        num_fail.append(f"{kind} value not traceable to the source: '{tok.strip()}'")
    rep.add("numbers_dates", "error", not num_fail,
            measured=f"{len(tokens)} numeric tokens checked",
            limit="every currency amount, percentage and date appears in the source or is derived from today",
            details=num_fail,
            message="found numbers/dates with no source in raw_source" if num_fail else None)

    # ---- 7. hedge preservation ----
    hedge_fail = []
    hedge_found = []
    if profile:
        terms = profile.get("hedge_terms") or []
        src_sents = sentences(source_text)
        scoped = [s for s in src_sents if in_scope(s)]
        num_re_h = re.compile(r"\d[\d.,]*")
        blog_norm_h = normalize(blog.get("markdown_body", "") + " " + blog.get("tldr_ai_summary", ""))
        social_norms = {plat: normalize(" ".join(collect_strings(social.get(plat) or {})))
                        for plat in ("linkedin", "facebook", "twitter_x", "pinterest")}
        seen_terms = set()
        for term in terms:
            pattern = r"\b" + re.escape(normalize(term)).replace(r"\ ", r"\s+") + r"\b"
            for s in scoped:
                if not re.search(pattern, s):
                    continue
                seen_terms.add(term)
                # the facts this hedge guards: the numbers and dates in the same statement
                guards = [g.strip(".,") for g in num_re_h.findall(s)] + sorted(parse_dates_in(s, month_map))
                guards = [g for g in guards if g]
                if guards and any(normalize(g) in blog_norm_h or g in blog_norm_h for g in guards):
                    if not re.search(pattern, blog_norm_h):
                        hedge_fail.append(f"hedge '{term}' from the source statement \"{s[:70]}\" is missing "
                                          "from the blog body, which still states the same fact (never tighten a range)")
                for plat, pnorm in social_norms.items():
                    if guards and any(normalize(g) in pnorm or g in pnorm for g in guards):
                        if not re.search(pattern, pnorm):
                            hedge_fail.append(f"hedge '{term}' missing from the {plat} copy, which states the same fact")
                break
        hedge_found = sorted(seen_terms)
        rep.add("hedge_preservation", "error", not hedge_fail,
                measured=f"{len(hedge_found)} hedges verified: {', '.join(hedge_found) or 'none'}",
                limit="every quantifier/range hedge in source salary, deadline, contract, "
                      "schedule and experience statements survives in the blog body and in "
                      "each social post that states the same fact (enforced on facts carrying numbers/dates)",
                details=hedge_fail,
                message="a hedge was dropped (spec 5.6: the polish pass never tightens ranges)" if hedge_fail else None)

    # ---- 8. salary and remote ----
    sal_fail = []
    salary_in_source = bool(re.search(rf"[{MONEY_SYMBOLS}]\s?\d|\b\d[\d.,]*\s?(?:eur|euro|usd|gbp|chf)\b", src_norm, re.I)
                            or re.search(r"retribuzio|salary|salaire|gehalt|lohn|remuneration|rémunération|salario|stipendio", src_norm, re.I))
    jp = sd.get("jobposting") or {}
    base = jp.get("base_salary") or {}
    cta_cfg = args.cta_cfg or {}
    cta_enabled = bool(cta_cfg.get("enabled"))
    role = args.publisher_role or meta.get("publisher_role") or "editorial_third_party"
    has_markup_salary = bool(base.get("currency") and (base.get("min") or base.get("max") or base.get("value")))
    if has_markup_salary:
        if not salary_in_source:
            sal_fail.append("base_salary marked up but the source contains no salary text (never estimate)")
        if base.get("min") and not any(v in body_norm for v in number_variants(base["min"], profile or {})):
            sal_fail.append(f"base_salary.min={base['min']} does not appear in the visible body (markup must match visible content)")
        if base.get("max") and not any(v in body_norm for v in number_variants(base["max"], profile or {})):
            sal_fail.append(f"base_salary.max={base['max']} does not appear in the visible body")
        if base.get("value") and not any(v in body_norm for v in number_variants(base["value"], profile or {})):
            sal_fail.append(f"base_salary.value={base['value']} does not appear in the visible body")
        if role == "editorial_third_party" and cta_enabled:
            sal_fail.append("editorial_third_party with course CTA enabled: base_salary must be omitted from markup (Google: only employers can provide baseSalary)")
    if mode == "jobposting" and role == "editorial_third_party" and has_markup_salary:
        rep.add("salary_remote", "warning", False,  # paired warning below
                message="verify_employer_stated_salary: confirm the figure is employer-stated and visible on the page")
    jlt = jp.get("job_location_type")
    remote_100 = any(re.search(p, src_norm, re.I) for p in REMOTE_100_PATTERNS)
    if jlt == "TELECOMMUTE":
        if not remote_100:
            sal_fail.append("TELECOMMUTE marked up but the source does not state 100% remote work (Google: TELECOMMUTE is for fully remote jobs only)")
        if not REMOTE_WORD.search(strip_markdown(blog.get("markdown_body", ""))):
            sal_fail.append("TELECOMMUTE marked up but the visible description does not state that the job is 100% remote")
    elif remote_100:
        rep.add("salary_remote", "warning", False,
                message="missing_job_location_type: the source states 100% remote work but job_location_type is not TELECOMMUTE")
    rep.add("salary_remote", "error", not sal_fail,
            measured=f"role={role}; markup_salary={has_markup_salary}; remote_100_in_source={remote_100}",
            limit="baseSalary only if employer-stated and visible; editorial_third_party + CTA forbids it; TELECOMMUTE only for stated 100% remote",
            details=sal_fail, message="salary/remote policy failures" if sal_fail else None)

    # ---- 9. markup parity ----
    parity_fail = []
    if mode == "jobposting" and jp:
        t_received = jp.get("title_as_received")
        if t_received and normalize(t_received) not in body_norm:
            parity_fail.append("title_as_received does not appear in the visible body")
        org = (jp.get("hiring_organization") or {}).get("name")
        if org and normalize(org) != "confidential" and normalize(org) not in body_norm:
            parity_fail.append("hiring_organization.name does not appear in the visible body")
        for i, loc in enumerate(jp.get("job_location") or []):
            candidates = [loc.get("locality"), loc.get("region"), loc.get("postal_code")]
            candidates += ((profile or {}).get("country_names") or {}).get((loc.get("country") or "").upper(), [])
            if not any(normalize(c) and normalize(c) in body_norm for c in candidates if c):
                parity_fail.append(f"job_location[{i}] ({loc.get('locality') or loc.get('country')}) does not appear in the visible body")
        emp_words = (profile or {}).get("employment_type_words") or {}
        for et in jp.get("employment_type") or []:
            variants = emp_words.get(et) or []
            if et != "OTHER" and variants and not any(normalize(v) in body_norm for v in variants):
                parity_fail.append(f"employment_type {et} has no visible wording from the locale profile")
        if has_markup_salary:
            for k in ("min", "max", "value"):
                if base.get(k) and not any(v in body_norm for v in number_variants(base[k], profile or {})):
                    parity_fail.append(f"base_salary.{k}={base[k]} not visible in the body")
        for key in ("date_posted", "valid_through"):
            v = jp.get(key)
            if v and not any(normalize(var) in body_norm for var in date_variants(v, profile or {})):
                parity_fail.append(f"{key}={v} does not appear in the visible body in any locale format")
        ident = (jp.get("identifier") or {}).get("value")
        if ident and normalize(ident) not in body_norm:
            parity_fail.append(f"identifier.value '{ident}' does not appear in the visible body")
    rep.add("markup_parity", "error", not parity_fail,
            measured="structured_data values vs visible markdown body",
            limit="every structured_data value must also appear in the visible blog text (Google)",
            details=parity_fail, message="markup/visible-content mismatch" if parity_fail else None)

    # ---- 10. required fields (jobposting) ----
    req_fail = []
    if mode == "jobposting" and jp:
        if not jp.get("title_as_received"):
            req_fail.append("required property 'title' missing")
        if not jp.get("description_html"):
            req_fail.append("required property 'description' missing")
        if not jp.get("date_posted"):
            req_fail.append("required property 'date_posted' missing")
        if not (jp.get("hiring_organization") or {}).get("name"):
            req_fail.append("required property 'hiringOrganization' missing")
        locs = jp.get("job_location") or []
        remote_ok = jlt == "TELECOMMUTE" and bool(jp.get("applicant_location_requirements"))
        if not locs and not remote_ok:
            req_fail.append("required 'jobLocation' (with addressCountry) missing; remote fields absent too")
        for i, loc in enumerate(locs):
            if not (loc.get("country") and len(str(loc.get("country"))) == 2):
                req_fail.append(f"job_location[{i}].country missing or not ISO-3166-1 alpha-2")
    rep.add("required_fields", "error", not req_fail,
            limit="jobposting: title, description_html, date_posted, hiring_organization, job_location[].country or remote fields",
            details=req_fail, message="required JobPosting properties missing" if req_fail else None)

    # ---- 11. description completeness (warning) ----
    desc_missing = []
    section_kw = {
        "responsibilities": ["responsabilit", "cosa farai", "duties", "responsibilities", "missions", "aufgaben", "funciones", "compiti"],
        "requirements": ["requisiti", "requirements", "profil recherché", "anforderungen", "requisitos", "chi cerchiamo", " qualifications"],
        "offer": ["cosa offriamo", "what we offer", "offre", "bieten", "ofrecemos", "benefici", "benefits", "vantaggi"],
    }
    for section, kws in section_kw.items():
        if not any(normalize(k) in src_norm for k in kws):
            desc_missing.append(section)
    rep.add("description_completeness", "warning", not desc_missing,
            measured="missing sections: " + (", ".join(desc_missing) if desc_missing else "none"),
            limit="Google 'Incomplete content' policy - never invent the missing part",
            details=[f"source lacks a recognizable {s} section; add warning incomplete_description and write "
                     "'not stated in the source' on the page" for s in desc_missing],
            message="incomplete_description: source lacks " + ", ".join(desc_missing) if desc_missing else None)

    # ---- 12. description tags ----
    tag_fail = []
    dhtml = jp.get("description_html") or ""
    if mode == "jobposting" and dhtml:
        found = set(t.lower() for t in re.findall(r"<\s*/?\s*([a-zA-Z][a-zA-Z0-9]*)", dhtml))
        bad = found - ALLOWED_DESCRIPTION_TAGS
        if bad:
            tag_fail.append(f"description_html uses tags that Google does not recognize: {', '.join(sorted(bad))} (allowed: p, ul, li, br)")
        if normalize(dhtml) == normalize(jp.get("title_as_received", "")):
            tag_fail.append("description_html must not be the same as the title (Google technical guideline)")
    rep.add("description_tags", "error", not tag_fail, details=tag_fail,
            message="description_html tag violations" if tag_fail else None)

    # ---- 13. employment enum ----
    enum_fail = []
    for et in jp.get("employment_type") or []:
        if et not in EMPLOYMENT_ENUM:
            enum_fail.append(f"'{et}' is not one of the eight Google employmentType values (case-sensitive)")
    rep.add("employment_enum", "error", not enum_fail, details=enum_fail,
            message="employmentType enum violations" if enum_fail else None)

    # ---- 14. expiry ----
    exp_fail = []
    vt = jp.get("valid_through")
    today_s = today.isoformat()
    lifecycle_status = lifecycle.get("status")
    if vt and vt < today_s:
        if not args.archive:
            exp_fail.append(f"valid_through={vt} is before today={today_s}: job_expired; stop unless the user confirms an archive post (--archive)")
        else:
            rep.notes.append("archive mode: expired job processed as an archive post per user confirmation")
    closing = parse_dates_in(deadline_sentence(source_text), month_map)
    if closing:
        if not vt:
            exp_fail.append(f"the source states a closing date ({sorted(closing)[0]}) but valid_through is missing "
                            "(Google: validThrough is required for postings that have an expiration date)")
        elif closing and vt not in closing:
            exp_fail.append(f"valid_through={vt} does not match the closing date stated in the source ({sorted(closing)})")
    if lifecycle_status == "expired" and vt and vt >= today_s and not args.archive:
        rep.add("expiry", "warning", False, message="lifecycle.status=expired but valid_through is in the future")
    rep.add("expiry", "error", not exp_fail, details=exp_fail, message="expiry rule failures" if exp_fail else None)

    # ---- 15. apply link ----
    link_fail = []
    allowed_urls = set(URL_RE.findall(source_text))
    if meta.get("source_url"):
        allowed_urls.add(meta["source_url"])
    canonical = seo.get("canonical_url")
    if canonical:
        allowed_urls.add(canonical)
    if args.cta_cfg:
        for k in ("free_offer_url", "paid_course_url"):
            if args.cta_cfg.get(k):
                allowed_urls.add(args.cta_cfg[k])
    out_urls = URL_RE.findall(blog.get("markdown_body", ""))
    out_urls += [u for s in collect_strings(social) for u in URL_RE.findall(s)]
    src_apply = meta.get("raw_apply_url") or meta.get("apply_url")
    if not src_apply:
        candidates = [u for u in URL_RE.findall(source_text)
                      if re.search(r"apply|candid|inscrib|postula|bewerben|postuler|invia", normalize(source_text[max(0, source_text.find(u) - 120):source_text.find(u)]), re.I)]
        src_apply = candidates[0] if candidates else (URL_RE.findall(source_text) or [None])[0]
    if src_apply:
        src_base = path_of(src_apply)
        match = None
        for u in out_urls:
            if path_of(u) == src_base:
                match = u
                break
        if match is None:
            link_fail.append(f"the source apply URL ({src_apply}) is missing from the output (how-to-apply section or social copy)")
        elif not args.allow_strip_tracking:
            if normalize(src_apply) != normalize(match) and not normalize(match).startswith(normalize(src_apply)):
                link_fail.append(f"apply URL changed in output: source={src_apply} output={match} "
                                 "(only tracking-parameter stripping is allowed, with --allow-strip-tracking)")
    for u in set(out_urls):
        if host_of(u) and host_of(u) not in {host_of(x) for x in allowed_urls if x}:
            link_fail.append(f"unauthorized_link: {u} does not appear in the source (untrusted-source rule: never add links)")
    rep.add("apply_link", "error", not link_fail, details=link_fail,
            message="apply link rule failures" if link_fail else None)

    # ---- 16. CTA ----
    cta_fail = []
    if cta_enabled:
        cta_check(out, profile, cta_cfg, cta_fail, rep)
    else:
        cta_headings = [h for h in re.findall(r"^#{2,3}\s+(.+)$", blog.get("markdown_body", ""), flags=re.M)
                        if profile and any(normalize(k) in normalize(h) for k in (profile.get("cta_keywords") or []))]
        if cta_headings:
            rep.add("cta", "warning", False,
                    message="cta_present_without_config: a course CTA block appears in the output but no course_cta_config was provided")
    if cta_enabled:
        rep.add("cta", "error", not cta_fail, details=cta_fail,
                message="course CTA policy failures (Google 'Editorial content' policy)" if cta_fail else None)

    # ---- 17. language lock ----
    lang_fail = []
    if profile:
        body_words = re.findall(r"[^\W\d_]+", strip_markdown(blog.get("markdown_body", "")), flags=re.UNICODE)
        if body_words:
            script = (profile.get("script") or "Latin").casefold()
            text_all = strip_markdown(blog.get("markdown_body", ""))
            letters = [ch for ch in text_all if ch.isalpha()]
            if script == "latin":
                expected = [ch for ch in letters if ("a" <= ch.casefold() <= "z" or "\u00c0" <= ch.casefold() <= "\u024f")]
            else:
                expected = letters
            ratio = len(expected) / len(letters) if letters else 1.0
            if ratio < 0.7:
                lang_fail.append(f"script ratio {ratio:.2f} below 0.70 for expected script {script}")
            stop = set(normalize(w) for w in profile.get("stopwords") or [])
            def hit_rate(p):
                words = set(normalize(w) for w in re.findall(r"[^\W\d_]+", strip_markdown(p.get("vocabulary_notes", "")) ))
                sw = set(normalize(w) for w in p.get("stopwords") or [])
                toks = [normalize(w) for w in re.findall(r"[^\W\d_]+", strip_markdown(blog.get("markdown_body", "")))]
                if not toks:
                    return 0.0
                return sum(1 for t in toks if t in sw) / len(toks)
            target_rate = hit_rate(profile)
            best_other, best_rate = None, 0.0
            for key, p in profiles.items():
                if key == profile.get("locale"):
                    continue
                r = hit_rate(p)
                if r > best_rate:
                    best_other, best_rate = key, r
            if target_rate < 0.03:
                lang_fail.append(f"stopword hit rate {target_rate:.3f} below 0.03 for locale {profile.get('locale')}: text may not be in the target language")
            elif best_rate > 0 and target_rate < 0.6 * best_rate:
                lang_fail.append(f"stopword profile of '{best_other}' matches better ({best_rate:.3f}) than the target locale "
                                 f"'{profile.get('locale')}' ({target_rate:.3f}): text may be in the wrong language")
            rep.add("language_lock", "error", not lang_fail,
                    measured=f"script_ratio={ratio:.2f}; stopword_rate={target_rate:.3f}; best_other={best_other}:{best_rate:.3f}",
                    limit="script ratio >= 0.70 and target-locale stopword sample wins",
                    details=lang_fail, message="language lock failures" if lang_fail else None)

    # ---- 18. evidence tiers (warning) ----
    tier_hits = []
    for m in MULTIPLIER_RE.finditer(scan_for_numbers):
        tier_hits.append(m.group(0))
    rep.add("evidence_tiers", "warning", not tier_hits,
            measured=", ".join(tier_hits) or "none",
            limit="reach/engagement multipliers must never appear in output copy (they are [vendor]/[crowd] heuristics for the owner only)",
            details=[f"engagement multiplier '{h}' found in output copy; remove it or cite the fact-ledger row" for h in tier_hits],
            message="possible invented reach numbers" if tier_hits else None)

    # ---- 19. stock phrases (warning) ----
    sp_hits = []
    if profile:
        for phrase in profile.get("stock_phrases") or []:
            if normalize(phrase) in scan_norm:
                sp_hits.append(phrase)
    rep.add("stock_phrases", "warning", not sp_hits,
            measured=", ".join(sp_hits) or "none",
            limit=f"per-language stock-phrase list for {profile.get('locale') if profile else 'unknown'} (data/locale_profiles)",
            details=[f"stock phrase '{p}' found; rewrite (quality pass, spec 5.6)" for p in sp_hits],
            message="stock phrases found" if sp_hits else None)

    # ---- 20. placeholders ----
    ph_fail = []
    fields = {"blog_post.markdown_body": blog.get("markdown_body", ""),
              "blog_post.html_body": blog.get("html_body", ""),
              "blog_post.tldr_ai_summary": blog.get("tldr_ai_summary", ""),
              "seo_metadata.meta_title": seo.get("meta_title", ""),
              "seo_metadata.meta_description": seo.get("meta_description", ""),
              "linkedin": collect_strings(social.get("linkedin") or {}),
              "facebook": collect_strings(social.get("facebook") or {}),
              "twitter_x": collect_strings(social.get("twitter_x") or {}),
              "pinterest": collect_strings(social.get("pinterest") or {}),
              "alt_texts": collect_strings(blog.get("alt_texts") or []),
              "structured_data": json.dumps(sd, ensure_ascii=False)}
    x_fields = fields["twitter_x"]
    for fname, ftext in fields.items():
        for pat, label in PLACEHOLDER_PATTERNS:
            for m in pat.finditer(str(ftext)):
                if label.startswith("{URL}") and fname == "twitter_x":
                    continue  # {URL} is the documented link placeholder for X
                ph_fail.append(f"{fname}: {label} -> \"{m.group(0)[:40]}\"")
    rep.add("placeholders", "error", not ph_fail, details=ph_fail,
            message="placeholder or draft markers found" if ph_fail else None)

    # ---- 21. ledger verdicts ----
    ledger_fail = []
    ledger = out.get("fact_ledger") or []
    ids = set()
    for row in ledger:
        rid = row.get("id")
        if not rid:
            ledger_fail.append("ledger row without an id")
            continue
        if rid in ids:
            ledger_fail.append(f"duplicate ledger id {rid}")
        ids.add(rid)
        status = row.get("status")
        if status not in ("stated", "not_stated"):
            ledger_fail.append(f"{rid}: status must be stated|not_stated, got {status!r}")
            continue
        if status == "stated":
            if row.get("verdict") not in LEDGER_VERDICTS:
                ledger_fail.append(f"{rid}: stated row without a verdict (supported|fixed|cut)")
            if not row.get("source_span"):
                ledger_fail.append(f"{rid}: stated row without a source_span")
            if row.get("value") is None:
                ledger_fail.append(f"{rid}: stated row with null value")
        else:
            if row.get("verdict") is not None:
                ledger_fail.append(f"{rid}: not_stated row must carry verdict null")
            if row.get("value") is not None:
                rep.add("ledger_verdicts", "warning", False,
                        message=f"{rid}: not_stated row carries a non-null value")
    if not ledger:
        ledger_fail.append("fact_ledger is empty: every output fact must be tracked")
    rep.add("ledger_verdicts", "error", not ledger_fail, details=ledger_fail,
            message="fact ledger problems" if ledger_fail else None)

    # ---- rich results reminder ----
    if mode == "jobposting":
        rep.notes.append("rich_results_test: validate the JSON-LD in Google's Rich Results Test before publishing. "
                         "Google recommends the Indexing API for job URLs; the skill itself never calls it.")


def cta_check(out, profile, cfg, fail, rep):
    blog = out.get("blog_post") or {}
    md = blog.get("markdown_body", "")
    sections = re.split(r"^(#{2,3}\s+.+)$", md, flags=re.M)
    # sections: [pre, heading, body, heading, body, ...]
    cta_idx = None
    apply_idx = None
    for i in range(1, len(sections), 2):
        heading = sections[i]
        hnorm = normalize(heading)
        if cta_idx is None and any(normalize(k) in hnorm for k in (profile or {}).get("cta_keywords") or []):
            cta_idx = i
        terms = (profile or {}).get("common_job_terms") or {}
        apply_term = normalize(terms.get("apply", ""))
        if apply_idx is None and apply_term and apply_term in hnorm:
            apply_idx = i
    if cta_idx is None:
        fail.append("course_cta_config.enabled=true but no CTA block found in the blog body "
                    f"(heading must contain one of the locale cta_keywords: {(profile or {}).get('cta_keywords')})")
        return
    block = sections[cta_idx] + (sections[cta_idx + 1] if cta_idx + 1 < len(sections) else "")
    bnorm = normalize(block)
    disclosure = cfg.get("disclosure_text") or (profile or {}).get("disclosure_default") or ""
    if normalize(disclosure) and normalize(disclosure) not in bnorm:
        fail.append("CTA block lacks the disclosure text (independent training, not affiliated with the employer)")
    free_url, paid_url = cfg.get("free_offer_url"), cfg.get("paid_course_url")
    if free_url and paid_url:
        fpos, ppos = bnorm.find(normalize(free_url)), bnorm.find(normalize(paid_url))
        if ppos != -1 and fpos != -1 and fpos > ppos:
            fail.append("CTA order wrong: the free offer must come before the paid course")
        if fpos == -1:
            fail.append("CTA block lacks the free offer configured in course_cta_config")
    allcaps = [w for w in re.findall(r"\b[A-ZÀ-Þ]{4,}\b", block)
               if w not in ((profile or {}).get("allowed_acronyms") or [])]
    if allcaps:
        fail.append(f"CTA block contains all-caps text (Google 'Editorial content' policy): {', '.join(allcaps[:5])}")
    fmt = normalize(cfg.get("format_note") or "")
    if re.search(r"prerecord|pre-record|registra|aufzeichn|préenregistr|grabad", fmt):
        live = [w for w in ((profile or {}).get("live_words") or []) if normalize(w) in bnorm]
        if live:
            fail.append(f"format_note says prerecorded but the CTA wording implies live coaching: {', '.join(live)}")
    endor = [w for w in ((profile or {}).get("endorsement_phrases") or []) if normalize(w) in bnorm]
    if endor:
        fail.append(f"CTA wording implies employer endorsement: {', '.join(endor)}")
    placement = cfg.get("placement", "after_apply")
    if placement == "after_apply" and apply_idx is not None and cta_idx < apply_idx:
        fail.append("CTA placement=after_apply but the CTA block appears before the how-to-apply section")
    if placement == "bottom_only" and cta_idx + 2 < len(sections):
        fail.append("CTA placement=bottom_only but the CTA block is not the last section")


def path_of(u):
    """scheme://host/path without query or fragment (apply-URL matching)."""
    if not u:
        return None
    u = u.split("#", 1)[0].split("?", 1)[0]
    return u.casefold().rstrip("/")


def host_of(u):
    m = re.match(r"https?://([^/\s]+)", u or "")
    return m.group(1).casefold() if m else None


def base_url(u):
    return host_of(u)


def strip_query(u):
    return (u or "").split("?", 1)[0]


def deadline_sentence(text):
    keep = []
    for s in sentences(text):
        if re.search(r"scadenza|entro|chiude|deadline|closing|candidature|candidarsi|candidatura|apply by|applies until|inscripcion|bewerbungsfrist|postulacion", s):
            keep.append(s)
    return " ".join(keep)


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(prog="validate_output.py",
                                 description="Delivery gate for source-to-content-publisher (spec v2.2 section 8). "
                                             "Exit 0 pass, 1 content failures, 2 script/usage failure.")
    ap.add_argument("output", help="pipeline output JSON (spec section 4 shape)")
    ap.add_argument("source", help="raw source: input JSON file or plain text file")
    ap.add_argument("--today", help="YYYY-MM-DD (default: system date)")
    ap.add_argument("--publisher-role", choices=["employer", "authorized_agency", "editorial_third_party"],
                    help="overrides publisher_role from the source file")
    ap.add_argument("--archive", action="store_true",
                    help="user-confirmed archive post: an expired job may be processed")
    ap.add_argument("--allow-strip-tracking", action="store_true",
                    help="allow the output apply URL to differ from the source by stripped tracking parameters only")
    ap.add_argument("--cta-json", help="path to the course_cta_config JSON (input field course_cta_config)")
    ap.add_argument("--locale-dir", help="override the bundled data/locale_profiles directory")
    args = ap.parse_args(argv)

    default_locale_dir = Path(__file__).resolve().parent.parent / "data" / "locale_profiles"
    locale_dir = args.locale_dir or default_locale_dir

    try:
        out = json.loads(Path(args.output).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        sys.stdout.write(json.dumps({"script": "validate_output.py", "exit_code": 2,
                                     "error": f"unreadable output JSON: {exc}"}, ensure_ascii=False))
        return 2
    try:
        source_text, meta = load_source(args.source)
    except OSError as exc:
        sys.stdout.write(json.dumps({"script": "validate_output.py", "exit_code": 2,
                                     "error": f"unreadable source: {exc}"}, ensure_ascii=False))
        return 2

    cta_cfg = None
    if args.cta_json:
        try:
            cta_cfg = json.loads(Path(args.cta_json).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            sys.stdout.write(json.dumps({"script": "validate_output.py", "exit_code": 2,
                                         "error": f"unreadable --cta-json: {exc}"}, ensure_ascii=False))
            return 2
    else:
        cta_cfg = meta.get("course_cta_config")
    if args.publisher_role is None and meta.get("publisher_role"):
        args.publisher_role = meta["publisher_role"]
    if args.publisher_role is None:
        args.publisher_role = "editorial_third_party"
        args._role_defaulted = True

    if args.today:
        try:
            today = datetime.strptime(args.today, "%Y-%m-%d").date()
        except ValueError:
            sys.stdout.write(json.dumps({"script": "validate_output.py", "exit_code": 2,
                                         "error": "--today must be YYYY-MM-DD"}, ensure_ascii=False))
            return 2
    else:
        today = date.today()
    args.today = today  # run_checks expects a date object
    args.cta_cfg = cta_cfg
    args._role_defaulted = getattr(args, "_role_defaulted", False)

    profiles = load_profiles(locale_dir)
    if not profiles:
        sys.stdout.write(json.dumps({"script": "validate_output.py", "exit_code": 2,
                                     "error": f"no locale profiles found in {locale_dir}"}, ensure_ascii=False))
        return 2
    month_map = build_month_map(profiles)

    rep = Report()
    try:
        run_checks(out, source_text, meta, args, profiles, month_map, rep)
    except Exception as exc:  # crash is never a content verdict
        import traceback
        sys.stdout.write(json.dumps({"script": "validate_output.py", "exit_code": 2,
                                     "error": f"crash: {exc.__class__.__name__}: {exc}",
                                     "traceback": traceback.format_exc()}, ensure_ascii=False))
        return 2

    notes = []
    if args._role_defaulted:
        notes.append("publisher_role not provided; defaulted to editorial_third_party (spec 3.1) - add a warning to the output")
    report = rep.emit(notes)
    sys.stdout.write(json.dumps(report, ensure_ascii=False, indent=2))
    return report["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
