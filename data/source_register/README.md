# Public Document Source Register

This directory tracks public banking and regulatory sources considered for the
Serendib Bank AI Assistant project.

## Files

### `source_candidates.csv`

Records candidate sources identified for possible collection.

- Includes official document indexes, download libraries, individual PDF links
  and relevant public web pages.
- `candidate_id` uniquely identifies each candidate source.
- `review_date` records when the candidate source was reviewed or identified.
- `source_format` is provisional and must be verified by the Data Engineer.
- Publication and effective dates should remain blank until verified against
  the original source.
- Candidate entries do not count as collected documents.

### `source_register.csv`

Records individual documents actually collected and retained for the project.

Each collected document must have its own unique `document_id`.

Required metadata includes:

- Institution and publisher
- Document title and original source URL
- Publication date and effective date, where available
- Actual collection date
- Verified format (PDF, HTML or another supported format)
- Licence or reuse terms
- Permission status
- Relevant notes

Do not add a document to this register until it has actually been collected.
Never use a candidate review date as a document collection date.

## Collection targets

The project requires:

- At least 150 pages OR at least 100 documents
- At least two public sources
- At least two formats, including PDF documents and web pages

Index pages and download-library pages help identify documents but must not be
counted as individual collected documents.

## Source and licensing rules

1. Prefer official publisher websites and preserve the original source URL.
2. Verify publication dates, effective dates and whether documents are current.
3. Check copyright, licence and reuse terms before redistributing collected files.
4. Do not assume that publicly accessible content is automatically licensed for
   unrestricted reuse.
5. Use the following permission statuses:
   - Pending verification
   - Reuse permitted
   - Permission required
   - Reference only
   - Excluded
6. Check for duplicate, superseded, withdrawn or outdated documents.
7. Do not collect confidential, restricted or real customer information.
8. Preserve the identity of the original institution and publisher.
9. Documents from other banks are external reference material only. Their
   products, rates, fees and terms must never be presented as Serendib Bank
   policies.

## Initial candidate sources

The initial candidates include:

- Central Bank of Sri Lanka (CBSL): banking directions, circulars, guidelines
  and financial consumer protection material.
- Commercial Bank of Ceylon: public rates, tariffs, account terms and
  downloadable resources.

The Data Engineer must verify each candidate, identify relevant individual
documents, collect them and update `source_register.csv` with accurate metadata.
