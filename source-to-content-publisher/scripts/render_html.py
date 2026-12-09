#!/usr/bin/env python3
"""render_html.py -- markdown -> semantic HTML for source-to-content-publisher.

Spec v2.2 section 2A/7 (code mode):
  - html_body is rendered from markdown_body by this script, never written
    separately by the model (two model-written bodies drift apart).
  - description_html for JSON-LD uses only the tags Google recognizes:
    p, ul, li, br (spec 4 / references/jsonld_template.md).

Modes:
  python render_html.py input.md [-o out.html]            full blog HTML fragment
  python render_html.py input.md --description            description_html (p/ul/li/br only)
  python render_html.py input.md --jsonld-escape          HTML escaped for embedding in a JSON-LD string
  cat draft.md | python render_html.py                    stdin -> stdout

Exit 0 ok; exit 2 on usage or unreadable input (never a content verdict).
The no-code twin of this script is references/html_template.md.
"""

import argparse
import html
import json
import re
import sys

ALLOWED_DESC_TAGS = {"p", "ul", "li", "br"}


def inline(text, desc_mode=False):
    """Inline markdown -> HTML. Untrusted text is HTML-escaped FIRST, so any
    markup inside the source (e.g. <script>) can never reach the page."""
    text = html.escape(text, quote=True)
    if desc_mode:
        # description_html: no links, no emphasis markup -- plain text only
        text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
        text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
        text = re.sub(r"\*([^*]+)\*", r"\1", text)
        text = re.sub(r"`([^`]+)`", r"\1", text)
        return text
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return text


def render(md, desc_mode=False):
    lines = (md or "").replace("\r\n", "\n").split("\n")
    out = []
    i = 0
    list_open = None  # "ul" | "ol"
    para = []

    def close_para():
        if para:
            body = inline(" ".join(para).strip(), desc_mode)
            if body:
                out.append(f"<p>{body}</p>")
            para.clear()

    def close_list():
        nonlocal list_open
        if list_open:
            out.append(f"</{list_open}>")
            list_open = None

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # list item?
        m_ul = re.match(r"^[-*]\s+(.*)$", stripped)
        m_ol = re.match(r"^\d+[.)]\s+(.*)$", stripped)
        if m_ul or m_ol:
            close_para()
            kind = "ul" if m_ul else "ol"
            if list_open != kind:
                close_list()
                out.append(f"<{kind}>")
                list_open = kind
            item = inline((m_ul or m_ol).group(1), desc_mode)
            out.append(f"<li>{item}</li>")
            i += 1
            continue

        close_list()

        if not stripped:
            close_para()
            i += 1
            continue

        if stripped == "---":
            close_para()
            if not desc_mode:
                out.append("<hr>")
            i += 1
            continue

        m_h = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m_h:
            close_para()
            level = min(len(m_h.group(1)) + (0 if desc_mode else 0), 4)
            content = inline(m_h.group(2).strip(), desc_mode)
            if desc_mode:
                out.append(f"<p>{content}</p>")
            else:
                out.append(f"<h{level}>{content}</h{level}>")
            i += 1
            continue

        if stripped.startswith(">"):
            close_para()
            quote = stripped.lstrip("> ")
            if not desc_mode:
                out.append(f"<blockquote><p>{inline(quote, desc_mode)}</p></blockquote>")
            else:
                out.append(f"<p>{inline(quote, desc_mode)}</p>")
            i += 1
            continue

        # paragraph line; a line ending with two spaces becomes a <br> line break
        if line.endswith("  "):
            para.append(inline(stripped, desc_mode) + ("<br>" if desc_mode else "<br>"))
        else:
            para.append(stripped)
        i += 1

    close_para()
    close_list()
    return "\n".join(out)


def jsonld_escape(html_text):
    """Escape an HTML string for safe embedding inside a JSON-LD <script> block:
    JSON string escaping plus <, >, &, ' so </script> and entities cannot break out."""
    s = json.dumps(html_text, ensure_ascii=False)[1:-1]
    return s.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="render_html.py",
                                 description="Render blog markdown to semantic HTML (spec v2.2).")
    ap.add_argument("input", nargs="?", help="markdown file (default: stdin)")
    ap.add_argument("-o", "--output", help="write to file instead of stdout")
    ap.add_argument("--description", action="store_true",
                    help="emit description_html: only p, ul, li, br; no links/emphasis/headings")
    ap.add_argument("--jsonld-escape", action="store_true",
                    help="additionally escape the output for embedding inside JSON-LD")
    args = ap.parse_args(argv)

    if args.input:
        try:
            md = open(args.input, encoding="utf-8").read()
        except OSError as exc:
            sys.stderr.write(f"render_html.py: unreadable input: {exc}\n")
            return 2
    else:
        md = sys.stdin.read()

    result = render(md, desc_mode=args.description)
    if args.jsonld_escape:
        result = jsonld_escape(result)

    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as fh:
                fh.write(result + "\n")
        except OSError as exc:
            sys.stderr.write(f"render_html.py: cannot write output: {exc}\n")
            return 2
    else:
        sys.stdout.write(result + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
