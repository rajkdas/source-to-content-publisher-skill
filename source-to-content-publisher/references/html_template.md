# HTML Template (filled by the model in no_code mode)

`code` mode never uses this file: `scripts/render_html.py` renders `html_body`
from `markdown_body`. This template is the no-code twin. Fill every
`{{double_brace}}` slot; delete any block whose input is absent (do not leave
empty sections).

Rules:
- One `<h1>` only. `<h2>` per section. No inline styles, no classes needed.
- Allowed tags in `description_html` (JSON-LD): `p`, `ul`, `li`, `br` only —
  this full page template may use the extra structural tags below.
- The apply link href must be the source `apply_url`, unchanged.
- Escape any literal `<`, `>`, `&` from source text (`&amp;`, `&lt;`, `&gt;`).

```html
<article lang="{{target_language}}">
  <h1>{{h1_title}}</h1>

  <p><strong>{{tldr_label}}</strong> {{tldr_ai_summary}}</p>

  <h2>{{key_facts_heading}}</h2>
  <ul>
    <li><strong>{{role_label}}:</strong> {{title_as_received}}</li>
    <li><strong>{{company_label}}:</strong> {{company}}</li>
    <li><strong>{{location_label}}:</strong> {{location}}</li>
    <li><strong>{{contract_label}}:</strong> {{contract}}</li>
    <li><strong>{{schedule_label}}:</strong> {{schedule}}</li>
    <!-- salary / reference / published / closing lines only when stated -->
  </ul>

  <h2>{{responsibilities_heading}}</h2>
  <ul>
    <li>{{responsibility_1}}</li>
    <li>{{responsibility_2}}</li>
  </ul>

  <h2>{{requirements_heading}}</h2>
  <ul>
    <li>{{requirement_1}}</li>
  </ul>

  <h2>{{offer_heading}}</h2>
  <p>{{offer_paragraph}}</p>

  <h2>{{how_to_apply_heading}}</h2>
  <ol>
    <li>{{apply_step_1}}</li>
    <li><a href="{{apply_url}}">{{apply_button_text}}</a></li>
  </ol>

  <!-- CTA aside only when course_cta_config.enabled; default placement after apply -->
  <aside aria-label="{{cta_heading}}">
    <h2>{{cta_heading}}</h2>
    <p>{{free_offer_line}}</p>
    <p>{{paid_course_line}}</p>
    <p><em>{{disclosure_text}}</em></p>
  </aside>

  <p class="general-guidance"><em>{{general_guidance_label}}:</em> {{general_guidance_text}}</p>
</article>
```

JSON-LD block placement (one block per page, head or end of body):

```html
<script type="application/ld+json">
{{jsonld}}
</script>
```

Fill `{{jsonld}}` from `jsonld_template.md` (code mode escapes it with
`render_html.py --jsonld-escape`; in no_code mode apply the escape rules by
hand: `"` -> `\"`, newline -> `\n`, no raw control characters).
