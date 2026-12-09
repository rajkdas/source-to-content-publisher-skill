# Adapter: document (outline)

Loaded at workflow step 2 for `source_type: document`. The `job` adapter is the
reference pipeline; this file overrides only what differs.

## Output

A summary post or explainer, plus social posts. Schema: `article`. Never emit
`JobPosting` fields.

## Rules

1. **Confidentiality gate (before anything else).** If the document is
   confidential, marked internal, or carries an NDA notice — stop and ask. Do
   not summarize, quote, or describe it.
2. **Long documents.** If the document is long, produce a section map first
   (headings + one-line description each) and ask which part to publish.
   `outline_only` is the recommended default for documents over ~3,000 words.
3. **Numbers, names, dates.** Keep them exactly as in the document. Mark each
   number with the document section in the ledger (`source_span` cites the
   section). Never round, convert, or update figures.
4. **Explainer framing.** Add value as labeled general guidance (what the
   document type is, how to read it), never as claims about the issuing
   organization beyond what the document states.
5. **Structure.** Keep the document's own section names when they are the clearest
   headings; otherwise use descriptive H2s. Do not mirror the full document
   structure 1:1 (anti-scaled-content rule, `seo_geo_rules.md` section 6).
6. **Quotes.** At most one short attributed blockquote per document section;
   verbatim, in quotation marks, never blended into our voice.
7. **Scanned or OCR text.** Note in `runtime.notes` when the source quality is
   poor; flag uncertain characters with `[unclear]` in the fact ledger rather
   than guessing.

## Social notes

- One takeaway per platform; the document title + publisher in the hook.
- For documents with public search value (guides, reports), a Pinterest pin with
  the document title as keyword-first title is allowed.

## Freshness

The JobPosting freshness rule does not apply. Record in `runtime.notes` the
document's date and version when stated.
