#!/usr/bin/env python3
"""render_overlay.py -- text overlay on a background image (optional helper).

Spec v2.2 section 5.5: overlay text is added by CODE, never by the image model
(image models distort text; the prompt always says "no text, no letters, no logos").

code mode:   render_overlay.py --background bg.png --spec spec.json -o overlay.png
             Renders a PNG (requires Pillow; if Pillow is missing the script exits 2,
             which per spec 2A switches the run to no_code mode).
fallback:    render_overlay.py --background bg.png --spec spec.json --svg overlay.svg
             Emits the paste-ready SVG snippet that spec 5.5 promises in no_code mode.
             Works with the standard library only.

spec.json shape (the layout_spec of references/visual_specs_guide.md):
{
  "headline_overlay": "...",          # required, target_language text
  "subheadline_overlay": "...",       # optional
  "badge_text": "...",                # optional (e.g. "JOB" / local equivalent)
  "brand_placement": "...",           # optional footer line
  "width": 1200, "height": 630,
  "colors": {"panel": "#1f2937", "panel_opacity": 0.78,
             "text": "#ffffff", "accent": "#f59e0b"},
  "font_family": "sans-serif",
  "max_text_width_ratio": 0.86
}

Exit 0 ok; exit 2 on usage/unreadable input/missing Pillow for PNG mode.
Idempotency (spec 5.5): if the output file already exists with the same spec,
the script rewrites the same bytes; it never regenerates the background image.
"""

import argparse
import json
import sys
from pathlib import Path
from xml.sax.saxutils import escape


def load_spec(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        sys.stderr.write(f"render_overlay.py: unreadable spec: {exc}\n")
        sys.exit(2)


def wrap_text(drawable_text, max_chars):
    """Greedy word wrap at max_chars per line."""
    words = str(drawable_text or "").split()
    lines, line = [], ""
    for w in words:
        if len(line) + len(w) + 1 <= max_chars or not line:
            line = f"{line} {w}".strip()
        else:
            lines.append(line)
            line = w
    if line:
        lines.append(line)
    return lines or [""]


def estimate_chars(width, ratio, font_pt):
    # ~0.55em average glyph width for sans-serif; conservative estimate only
    usable = width * ratio
    return max(10, int(usable / (font_pt * 0.55)))


def svg_render(spec):
    width = int(spec.get("width", 1200))
    height = int(spec.get("height", 630))
    colors = spec.get("colors") or {}
    panel = colors.get("panel", "#1f2937")
    opacity = float(colors.get("panel_opacity", 0.78))
    text_color = colors.get("text", "#ffffff")
    accent = colors.get("accent", "#f59e0b")
    family = spec.get("font_family", "sans-serif")
    ratio = float(spec.get("max_text_width_ratio", 0.86))

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img">',
        f'  <image href="background.png" x="0" y="0" width="{width}" height="{height}" preserveAspectRatio="xMidYMid slice"/>',
    ]
    y = height * 0.10
    if spec.get("badge_text"):
        badge = escape(spec["badge_text"])
        parts.append(f'  <rect x="{int(width*0.06)}" y="{int(y)}" rx="6" ry="6" '
                     f'width="{max(70, 18*len(spec["badge_text"]))}" height="36" fill="{accent}"/>')
        parts.append(f'  <text x="{int(width*0.06)+14}" y="{int(y)+25}" font-family="{family}" '
                     f'font-size="20" font-weight="700" fill="#111111">{badge}</text>')
        y += 52
    headline_lines = wrap_text(spec.get("headline_overlay", ""),
                               estimate_chars(width, ratio, 44))
    panel_h = 30 + 54 * len(headline_lines)
    if spec.get("subheadline_overlay"):
        sub_lines = wrap_text(spec["subheadline_overlay"], estimate_chars(width, ratio, 26))
        panel_h += 20 + 32 * len(sub_lines)
    if spec.get("brand_placement"):
        panel_h += 40
    panel_y = height - panel_h - int(height * 0.08)
    parts.append(f'  <rect x="0" y="{int(panel_y)}" width="{width}" height="{int(panel_h)}" '
                 f'fill="{panel}" fill-opacity="{opacity}"/>')
    ty = panel_y + 44
    for line in headline_lines:
        parts.append(f'  <text x="{int(width*0.07)}" y="{int(ty)}" font-family="{family}" '
                     f'font-size="44" font-weight="700" fill="{text_color}">{escape(line)}</text>')
        ty += 54
    if spec.get("subheadline_overlay"):
        ty += 8
        for line in wrap_text(spec["subheadline_overlay"], estimate_chars(width, ratio, 26)):
            parts.append(f'  <text x="{int(width*0.07)}" y="{int(ty)}" font-family="{family}" '
                         f'font-size="26" fill="{text_color}">{escape(line)}</text>')
            ty += 32
    if spec.get("brand_placement"):
        parts.append(f'  <text x="{int(width*0.07)}" y="{int(panel_y + panel_h - 16)}" font-family="{family}" '
                     f'font-size="20" fill="{text_color}" opacity="0.85">{escape(spec["brand_placement"])}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def png_render(spec, background, output):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        sys.stdout.write(json.dumps({
            "script": "render_overlay.py",
            "exit_code": 2,
            "error": "Pillow is not installed; PNG overlay unavailable. Per spec 2A switch to no_code mode "
                     "and use --svg (paste-ready SVG snippet) instead.",
        }))
        return 2
    img = Image.open(background).convert("RGB")
    width, height = spec.get("width"), spec.get("height")
    if width and height:
        img = img.resize((int(width), int(height)))
    else:
        width, height = img.size
    draw = ImageDraw.Draw(img, "RGBA")
    colors = spec.get("colors") or {}
    panel = colors.get("panel", "#1f2937")
    opacity = int(255 * float(colors.get("panel_opacity", 0.78)))
    text_color = colors.get("text", "#ffffff")
    accent = colors.get("accent", "#f59e0b")
    ratio = float(spec.get("max_text_width_ratio", 0.86))

    def font(size):
        for name in ("DejaVuSans-Bold.ttf", "DejaVuSans.ttf"):
            try:
                return ImageFont.truetype(name, size)
            except OSError:
                continue
        return ImageFont.load_default()

    f_head = font(44)
    f_sub = font(26)
    f_badge = font(20)
    f_brand = font(20)

    def wrapped(text, fnt):
        max_px = width * ratio
        lines, line = [], ""
        for w in str(text or "").split():
            trial = f"{line} {w}".strip()
            if draw.textlength(trial, font=fnt) <= max_px or not line:
                line = trial
            else:
                lines.append(line)
                line = w
        if line:
            lines.append(line)
        return lines or [""]

    panel_h = 24
    head_lines = wrapped(spec.get("headline_overlay", ""), f_head)
    sub_lines = wrapped(spec.get("subheadline_overlay", ""), f_sub) if spec.get("subheadline_overlay") else []
    panel_h += 54 * len(head_lines)
    panel_h += (20 + 32 * len(sub_lines)) if sub_lines else 0
    panel_h += 40 if spec.get("brand_placement") else 0
    panel_y = height - panel_h - int(height * 0.08)
    draw.rectangle([0, panel_y, width, panel_y + panel_h], fill=panel + f"{opacity:02x}" if len(panel) == 7 else panel)
    ty = panel_y + 20
    if spec.get("badge_text"):
        draw.rounded_rectangle([int(width*0.07), ty, int(width*0.07) + 18*len(spec["badge_text"]) + 20, ty + 34],
                               radius=6, fill=accent)
        draw.text((int(width*0.07) + 12, ty + 6), spec["badge_text"], font=f_badge, fill="#111111")
        ty += 46
    for line in head_lines:
        draw.text((int(width*0.07), ty), line, font=f_head, fill=text_color)
        ty += 54
    if sub_lines:
        ty += 8
        for line in sub_lines:
            draw.text((int(width*0.07), ty), line, font=f_sub, fill=text_color)
            ty += 32
    if spec.get("brand_placement"):
        draw.text((int(width*0.07), panel_y + panel_h - 30), spec["brand_placement"], font=f_brand,
                  fill=text_color)
    img.save(output, "PNG")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="render_overlay.py",
                                 description="Render localized text overlay onto a background image (spec 5.5).")
    ap.add_argument("--background", help="background image file (PNG/JPEG) for PNG mode")
    ap.add_argument("--spec", required=True, help="layout_spec JSON file")
    ap.add_argument("-o", "--output", required=True, help="output file (.png or .svg by --mode)")
    ap.add_argument("--svg", action="store_true", help="emit a paste-ready SVG instead of a PNG")
    args = ap.parse_args(argv)

    spec = load_spec(args.spec)
    if not spec.get("headline_overlay"):
        sys.stderr.write("render_overlay.py: spec.headline_overlay is required\n")
        return 2
    try:
        if args.svg:
            Path(args.output).write_text(svg_render(spec) + "\n", encoding="utf-8")
            return 0
        if not args.background:
            sys.stderr.write("render_overlay.py: --background is required for PNG mode (or use --svg)\n")
            return 2
        return png_render(spec, args.background, args.output)
    except OSError as exc:
        sys.stderr.write(f"render_overlay.py: {exc}\n")
        return 2


if __name__ == "__main__":
    sys.exit(main())
