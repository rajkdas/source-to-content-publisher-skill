# Visual Specs Guide (canonical for module 5.5)

## When

`generate_images: true` fills `visual_assets` with `included: true`. Image files
are produced only when `render_image_files` is also true **and** a working image
tool exists. Otherwise: specs only, `generated_file_path: null`.

## Assets

| Key | Platform | Size | Notes |
| :--- | :--- | :--- | :--- |
| `blog_featured` | Blog | 1200x630 (1.91:1) | 1.91:1 for 1200x630. |
| `facebook_post` | Facebook | 1200x630 | Space for logo. |
| `pinterest_pin` | Pinterest | 1000x1500 (2:3) | Top badge, title card, bottom action pill. |

Each asset has: `aspect_ratio`, `dimensions_px`, `image_generation_prompt`,
`layout_spec` (`background_style`, `headline_overlay`, `subheadline_overlay`,
`badge_text`, `brand_placement`), `alt_text`, `generated_file_path`.

## Rules

1. `image_generation_prompt` describes the scene only and **ends with "no text,
   no letters, no logos, no watermark"**.
2. Overlay text is added by code (HTML/SVG template -> PNG), never by the image
   model. Text stays in `target_language`.
   - `code` mode: `scripts/render_overlay.py` makes the PNG
     (`--background` + `--spec`; exits 2 if Pillow is missing -> switch to
     `no_code`).
   - `no_code` mode: return `layout_spec` with exact overlay strings plus a
     paste-ready SVG snippet (`render_overlay.py --svg` output), and set
     `generated_file_path` to `null`.
3. No real people, no company logos or brand imagery unless the user supplies
   licensed files.
4. `generated_file_path` is `null` unless a file was really created.
5. When `generate_images` is `false`, `visual_assets` is
   `{ "included": false, "blog_featured": null, "facebook_post": null,
   "pinterest_pin": null }`.
6. **Idempotency:** re-running with the same inputs reuses existing files instead
   of regenerating. If the owner provides an image style-guide file (palette,
   typography, badge shapes), it overrides the defaults below.

## Default layout_spec values (overridden by an owner style-guide file)

| Field | blog_featured / facebook_post (1200x630) | pinterest_pin (1000x1500) |
| :--- | :--- | :--- |
| `background_style` | flat deep color or soft product-scene render | light background, vertical composition |
| `badge_text` | local "JOB" equivalent, top-left pill | same, larger pill |
| `headline_overlay` | localized role + city (<= 60 chars) | role + city + local "job" word (<= 70 chars) |
| `subheadline_overlay` | company + contract, one line | apply deadline if stated, else company |
| `brand_placement` | site name, bottom strip, 60% opacity | site name above the action pill |

## alt_text

Written per asset, in `target_language`, describing what the image shows (not
"image of..."). Collected in `blog_post.alt_texts` too.
