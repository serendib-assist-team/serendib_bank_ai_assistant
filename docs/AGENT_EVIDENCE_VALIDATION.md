# Agent Evidence Validation

## Purpose

The evidence validator is a deterministic, LangGraph-compatible node. It receives
structured claims from answer generation and checks evidence references, citation
metadata, and numeric values in banking-related claims.

This first implementation is deliberately conservative. It does **not** prove
semantic entailment for arbitrary natural-language claims. Model confidence alone
must never be treated as proof of support.

## State contract

The node expects:

- `answer`: generated answer text.
- `claims`: objects with `text`, `evidence_ids`, and `citation_ids`.
- `evidence`: records with `id`, `text`, and optional `source`, `page`,
  and `section`.
- `citations`: records with `id`, `evidence_id`, and optional matching metadata.
- `correction_attempts`: number of correction attempts already used.

It returns `validation_issues`, `penalty_score`, `safety_score`,
`validation_passed`, `validation_feedback`, and `next_step`.

## Routing

- `return`: validation passed; return `final_answer`.
- `correct`: validation failed and the one allowed correction has not yet been
  used. Send `validation_feedback` to the answer-revision node and regenerate
  structured claims.
- `refuse`: validation still failed after correction; return exactly:
  **I could not find this in the documents**

Register `validate_answer_node` in the future LangGraph StateGraph and route
`next_step` to the return, correction, or refusal path. The current repository
does not yet contain a LangGraph graph, so this commit supplies the reusable
node and tested state contract rather than claiming end-to-end integration.

## Initial penalty weights

| Detected issue | Penalty |
|---|---:|
| Unsupported factual claim | 10 |
| Invalid or mismatched citation | 8 |
| Invented numeric banking value | 15 |
| Numeric contradiction with cited evidence | 10 |

The score is `max(0, 100 - total penalties)`. It is a diagnostic evaluation
signal, not a guarantee of correctness or the sole release gate. Duplicate
detections of the same category within one claim are counted once.

## Security boundary

The penalty score must never authorize an action. Complaint-record creation needs
a separate explicit-confirmation gate. Successful validation, a high score, or
a retry must not bypass that gate.

## Tests

From the repository root:

```bash
python -m pytest tests/test_validation.py -q
```
