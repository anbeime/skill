---
name: citation-verification
description: Verify academic DOIs, BibTeX entries, and inline manuscript citations against live Crossref and OpenAlex registries to flag fabricated references, retracted papers, and author/year metadata drift before publication.
version: 1.0.0
author: lewis-hue
tags:
  - academic
  - research
  - citations
  - bibtex
  - doi
license: MIT
---

# Academic Citation Verification

## Task Objective

- Purpose: Deterministically verify academic DOIs and BibTeX references in Markdown, LaTeX, Quarto, and `.bib` files against live Crossref and OpenAlex scholarly metadata registries.
- Core capabilities:
  - Extract and normalize DOIs while skipping fenced Markdown code blocks and explicit ignore markers (`verify-citations: ignore`).
  - Detect fabricated or non-existent DOIs (`NOT_FOUND`), retracted publications (`RETRACTED`), and author or publication-year drift (`METADATA_MISMATCH`).
  - Fail closed on transient API failures (`HTTP 429`, `5xx`, or timeouts) as `NETWORK_ERROR` rather than silently reporting a citation as verified.
- Activation triggers: Literature reviews, academic papers, technical whitepapers, BibTeX bibliography audits, and pre-merge documentation quality checks.

## Usage

### Input

Provide one or more manuscript or bibliography files (`.md`, `.tex`, `.qmd`, `.bib`) or inline citation text containing DOIs.

| Parameter | Type | Required | Description |
| --- | --- | --- | --- |
| `input_files` | list[string] | Yes | Paths to Markdown, LaTeX, Quarto, or BibTeX files to audit |
| `strict_drift` | boolean | No | Treat `METADATA_MISMATCH` findings as blocking (default: `false`) |
| `mailto` | string | No | Contact email placed in the polite-pool Crossref/OpenAlex `User-Agent` header |

### Output

A structured JSON audit report and summary table assigning each unique DOI one of five deterministic verdicts (`VERIFIED`, `METADATA_MISMATCH`, `RETRACTED`, `NOT_FOUND`, `NETWORK_ERROR`).

```json
{
  "total": 2,
  "results": [
    {
      "doi": "10.1038/nature12373",
      "status": "VERIFIED",
      "registry_year": 2013,
      "registry_first_author": "Nan",
      "issues": []
    },
    {
      "doi": "10.1038/s41586-023-09999-z",
      "status": "NOT_FOUND",
      "registry_year": null,
      "registry_first_author": "",
      "issues": ["DOI not found in Crossref or OpenAlex"]
    }
  ]
}
```

## Core Workflow

### Step 1: Extract and Normalize DOIs

1. Strip Markdown fenced code blocks (matching opening fence delimiter character and length for both backtick and tilde fences, including inside blockquotes) and skip lines containing `verify-citations: ignore`.
2. Match candidate DOIs (`10.\d{4,9}/[-._;()/:A-Za-z0-9]+`), strip URL prefixes (`https://doi.org/`, `http://dx.doi.org/`, `doi:`), trim trailing sentence punctuation, and deduplicate case-insensitively.
3. For `.bib` files, parse each entry's citation key, claimed `year`, and claimed first-author surname alongside its normalized DOI.

### Step 2: Query Authoritative Registries

Query both public read-only APIs with a polite `User-Agent` header (zero API keys required):

1. Crossref REST API: `https://api.crossref.org/works/{url_encoded_doi}`
2. OpenAlex Works API: `https://api.openalex.org/works/https://doi.org/{url_encoded_doi}`

Inspect Crossref retraction metadata (`update-to` and `updated-by` entries whose `type` contains `retract`, plus `relation.is-retracted-by`) and OpenAlex `is_retracted`.

### Step 3: Classify Deterministic Verdicts

Apply strict precedence:

1. `RETRACTED` if either registry confirms a retraction signal.
2. `NOT_FOUND` if both Crossref and OpenAlex return HTTP 404.
3. `NETWORK_ERROR` if either registry returns a transient error (`429`, `5xx`, or timeout) without a confirmed retraction.
4. `METADATA_MISMATCH` if `abs(bib_year - registry_year) > 1` (allowing a 1-year online-first vs. print offset) or if normalized first-author surname tokens disagree (comparing against Crossref `family` or the trailing tokens of OpenAlex `display_name`).
5. `VERIFIED` only when registry checks succeed cleanly with no retraction or metadata drift.

## Precautions

- Never guess or invent a replacement DOI from model memory when a reference returns `NOT_FOUND`; search Crossref or OpenAlex by title and author or ask the author for the primary source.
- Never treat HTTP 200 on a single registry as `VERIFIED` when the second registry fails with HTTP 429 or a timeout, because retraction flags can appear in one registry before the other.
- Keep verification strictly read-only and free of API secrets; optional MIT CLI and MCP reference implementations are available at [eye-verify-citations](https://github.com/lewis-hue/eye-verify-citations) and [the-eye-citation-mcp](https://github.com/lewis-hue/the-eye-citation-mcp).

## Examples

### Example 1: Auditing a BibTeX Bibliography Before Submission

**Input:**
```bibtex
@article{valid2013,
  author = {Nan, Xiaolin},
  year = {2013},
  doi = {10.1038/nature12373}
}

@article{hallucinated2023,
  author = {Doe, Jane},
  year = {2023},
  doi = {10.1038/s41586-023-09999-z}
}
```

**Output:**
```text
[VERIFIED] 10.1038/nature12373
[NOT_FOUND] 10.1038/s41586-023-09999-z (DOI not found in Crossref or OpenAlex)
Gate decision: BLOCK (1 NOT_FOUND reference requires author remediation)
```

### Example 2: Skipping Synthetic Example DOIs in Documentation

**Input:**
````markdown
Real reference: https://doi.org/10.1038/nature12373

```bibtex
doi = {10.1000/synthetic-example}
```
````

**Output:**
```text
[VERIFIED] 10.1038/nature12373
Gate decision: PASS (synthetic DOI inside fenced code block ignored)
```
