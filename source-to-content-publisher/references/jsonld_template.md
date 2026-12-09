# JSON-LD Template (no-code twin; code mode uses render_html.py --jsonld-escape)

Rules (canonical):
1. **Omit every key with no stated value** — no empty strings, no zeros, no
   guessed values. `validThrough` is omitted when the source gives no closing
   date ("If a job posting never expires, or you do not know when the job will
   expire, do not include this property").
2. No trailing commas. Escape `"` as `\"` and line breaks as `\n` inside strings.
3. One `<script type="application/ld+json">` block per page, in the head or at
   the end of the body.
4. `jobLocation` may be an array (several locations -> several objects).
5. `validThrough` accepts date or datetime.
6. `description` uses only `p`, `ul`, `li`, `br`, and must not equal `title`.
7. `@context` is `https://schema.org`.

## JobPosting skeleton

```json
{
  "@context": "https://schema.org/",
  "@type": "JobPosting",
  "title": "{{title_as_received}}",
  "description": "{{description_html}}",
  "identifier": {
    "@type": "PropertyValue",
    "name": "{{hiring_organization_name}}",
    "value": "{{job_id}}"
  },
  "datePosted": "{{date_posted}}",
  "validThrough": "{{valid_through}}",
  "employmentType": ["FULL_TIME"],
  "hiringOrganization": {
    "@type": "Organization",
    "name": "{{hiring_organization_name}}",
    "sameAs": "{{same_as_url}}",
    "logo": "{{logo_url}}"
  },
  "jobLocation": [
    {
      "@type": "Place",
      "address": {
        "@type": "PostalAddress",
        "streetAddress": "{{street_address}}",
        "addressLocality": "{{locality}}",
        "addressRegion": "{{region}}",
        "postalCode": "{{postal_code}}",
        "addressCountry": "{{country}}"
      }
    }
  ],
  "jobLocationType": "TELECOMMUTE",
  "applicantLocationRequirements": [
    { "@type": "Country", "name": "{{country_name}}" }
  ],
  "baseSalary": {
    "@type": "MonetaryAmount",
    "currency": "{{currency}}",
    "value": {
      "@type": "QuantitativeValue",
      "minValue": {{salary_min}},
      "maxValue": {{salary_max}},
      "unitText": "MONTH"
    }
  },
  "directApply": {{direct_apply}},
  "educationRequirements": {
    "@type": "EducationalOccupationalCredential",
    "credentialCategory": "{{credential_category}}"
  },
  "experienceRequirements": {
    "@type": "OccupationalExperienceRequirements",
    "monthsOfExperience": {{experience_months}}
  }
}
```

Notes:
- Remote combos (Google fact 16): use `applicantLocationRequirements` +
  `jobLocationType`, **or** `jobLocation` + `jobLocationType`, **or** all three.
  A fully remote job without `applicantLocationRequirements` is shown to anyone
  in the `jobLocation` country — flag that choice to the user.
- `employmentType` may be an array when the source names several types.
- `baseSalary` only when the publisher is the employer or an authorized agency
  and the employer stated the figure and it is visible on the page. Never
  estimate, never convert currency.
- Delete the `identifier`, `educationRequirements`, `experienceRequirements`,
  `baseSalary`, `validThrough`, `jobLocationType`,
  `applicantLocationRequirements` blocks entirely when their facts are not
  stated.
- `salary_min`/`salary_max`/`experience_months`/`direct_apply` are numbers or
  booleans: no quotes around them.

## Article skeleton (schema_mode = article)

```json
{
  "@context": "https://schema.org/",
  "@type": "Article",
  "headline": "{{headline}}",
  "inLanguage": "{{in_language}}",
  "datePublished": "{{date_published}}",
  "dateModified": "{{date_modified}}",
  "author": { "@type": "Organization", "name": "{{author_name}}" },
  "publisher": { "@type": "Organization", "name": "{{site_name}}" }
}
```

For a news publisher use `"@type": "NewsArticle"` and add
`"datePublished"` from the source event date when stated.
