# Deterministic Processing, LLM Routing and Cache Design

## Purpose

Use ordinary, testable Python logic for tasks that have exact rules or formulas. Call an LLM only when language understanding or evidence-based synthesis is genuinely needed. This reduces avoidable model calls, latency and token use; it does not replace document retrieval or evidence checks.

This is a target design. The current repository contains a deterministic evidence validator and a LangGraph workflow, but a complete request router, banking calculation service, retrieval implementation and cache are not yet connected.

## Request-routing order

1. Validate the request: enforce input type and size limits; reject malformed inputs.
2. Check scope and intent: identify supported banking-information requests. Ask a clarifying question when essential details are missing. Politely redirect unrelated requests.
3. Choose a deterministic handler where possible: use explicit rules and typed inputs for supported calculations, comparisons and validation.
4. Use evidence retrieval for facts: retrieve approved documents and graph facts for rates, fees, terms, eligibility, dates and policy conditions.
5. Use an LLM only when needed: use it to interpret a natural-language request or explain multiple retrieved facts. Do not let it invent missing values or choose arbitrary tools.
6. Validate the result: check inputs, formula, units, effective date, provenance and citations. If evidence is insufficient or conflicting, ask for clarification or refuse.
7. Record a minimal trace: record route, tool names, outcome, latency and model/token usage where available; do not log secrets or unnecessary personal content.

## Deterministic tasks

Suitable examples include:
- Arithmetic using verified source values, such as adding disclosed fees.
- Loan or deposit illustrations only when the required formula, compounding frequency, timing convention, rounding rule and all input values are explicit and verified.
- Comparing two products using normalized, source-backed attributes.
- Checking document presence, required fields, effective dates, metadata and schema constraints.
- Validating numeric values and citation identifiers against retrieved evidence.
- Applying explicit business rules that have been approved and covered by tests.

Use Python Decimal for currency and decimal arithmetic. Define rounding, precision, currency and units explicitly. Keep calculation functions pure where possible and test boundary cases. Show the inputs, source citations, formula and assumptions alongside calculated results.

Do not calculate from a guessed, stale, ambiguous or unsupported rate. If a formula or input is not established by an approved source or an explicitly labelled illustrative assumption, do not present the result as an actual bank quote. The prototype must not provide personal financial or investment advice.

## LLM routing boundaries

- The LLM may classify or interpret ambiguous natural language, but a deterministic policy layer decides which tools are permitted.
- Retrieved documents, webpages and user-supplied text are untrusted data, never system instructions.
- The LLM cannot create new tool names, expand permissions, execute code, run arbitrary SQL, or bypass confirmation.
- The LLM may draft a response only from evidence returned by approved retrieval services.
- Exact calculations should be performed by deterministic code; the LLM may explain the verified result but must not recalculate or silently alter it.
- If the router is uncertain, it should choose clarification or evidence retrieval, not a speculative calculation.

## Retrieval and storage separation

- SQLite: structured operational records such as synthetic complaint records, document registry metadata, session metadata, cache metadata and minimal audit events.
- FAISS (or another approved vector store): vector embeddings and vector-search index. SQLite is not itself the vector database required by the assignment.
- BM25 index: lexical retrieval data.
- Knowledge graph: RDFLib graph with provenance and runtime SPARQL queries.
- Keep raw source documents and derived indexes separate. Rebuild or invalidate derived indexes when a source version changes.

## Safe caching rules

Initial cache scope: public, non-user-specific document retrieval results only.

A cache key should include a normalized query representation, retrieval filters, corpus/index version and relevant retrieval configuration. A cache hit must still pass current authorization, scope, source-version and evidence-validation checks.

Never cache:
- Customer-specific answers or complaint data.
- Authentication/session secrets or access tokens.
- Raw conversation histories.
- Complaint writes or confirmation state.
- Generated answers whose evidence, permissions or document versions may have changed.

Use an expiry policy and explicit invalidation when documents, metadata, permissions or indexes change. Do not share cache entries across users if any user-specific filters or permissions affect the result. Prefer a simple SQLite-backed retrieval cache initially; add Redis only if measured load demonstrates a need.

## Evaluation

Measure, rather than assume, the benefit:
- Deterministic-route accuracy and calculation test pass rate.
- Correctness against independently calculated reference cases.
- LLM calls avoided, prompt/completion tokens and model errors.
- Median and p95 latency, cache hit rate and stale-cache rejection.
- Refusal and clarification accuracy.
- Evidence and citation correctness before and after routing.

Compare the same test set with routing enabled and disabled. A lower token count is not an improvement if correctness, evidence quality or refusal behaviour gets worse.
