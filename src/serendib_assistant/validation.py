"""Deterministic evidence checks for LangGraph-compatible answer validation."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from typing import Any, TypedDict

REFUSAL_MESSAGE = "I could not find this in the documents"
PENALTY_WEIGHTS = {
    "unsupported_claim": 10,
    "invalid_citation": 8,
    "invented_banking_value": 15,
    "evidence_contradiction": 10,
}


class ValidationIssue(TypedDict):
    category: str
    message: str
    penalty: int
    claim_index: int | None


class EvidenceValidationState(TypedDict, total=False):
    answer: str
    claims: list[dict[str, Any]]
    evidence: list[dict[str, Any]]
    citations: list[dict[str, Any]]
    correction_attempts: int
    validation_issues: list[ValidationIssue]
    penalty_score: int
    safety_score: int
    validation_passed: bool
    validation_feedback: list[str]
    next_step: str
    final_answer: str


_FINANCIAL_CONTEXT = re.compile(
    r"\b(fee|fees|charge|charges|interest|rate|balance|amount|deposit|"
    r"loan|repayment|instalment|installment|lkr|rupees?)\b",
    re.IGNORECASE,
)
_NUMBER = re.compile(
    r"(?<![A-Za-z])(?:LKR|Rs\.?|USD|\$)?\s*"
    r"(\d[\d,]*(?:\.\d+)?)\s*%?",
    re.IGNORECASE,
)


# Day-month-year with ".", "/" or any hyphen, such as 31.12.2026 or 31-12-2026.
_DATE = re.compile(
    r"(?<![\d.,])(\d{1,2})([./\-\u2010-\u2015\u2212])(\d{1,2})\2(\d{4})(?!\d)"
)


def _records(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _normalise_number(value: str) -> str:
    try:
        return format(Decimal(value.replace(",", "")).normalize(), "f")
    except InvalidOperation:
        return value.replace(",", "")


def _numbers(text: str) -> set[str]:
    # A date is one value, however it is punctuated. A different date still fails.
    dates = {
        f"date:{year}-{int(month):02}-{int(day):02}"
        for day, _, month, year in _DATE.findall(text)
    }
    rest = _DATE.sub(" ", text)
    return dates | {_normalise_number(match) for match in _NUMBER.findall(rest)}


def _add_issue(
    issues: list[ValidationIssue],
    category: str,
    message: str,
    claim_index: int | None,
) -> None:
    if any(
        issue["category"] == category and issue["claim_index"] == claim_index
        for issue in issues
    ):
        return
    issues.append(
        {
            "category": category,
            "message": message,
            "penalty": PENALTY_WEIGHTS[category],
            "claim_index": claim_index,
        }
    )


def _citation_matches_evidence(
    citation: dict[str, Any], evidence: dict[str, Any]
) -> bool:
    if citation.get("evidence_id") != evidence.get("id"):
        return False
    for field in ("source", "page", "section"):
        citation_value = citation.get(field)
        evidence_value = evidence.get(field)
        if (
            citation_value is not None
            and evidence_value is not None
            and str(citation_value) != str(evidence_value)
        ):
            return False
    return True


def validate_answer_node(state: EvidenceValidationState) -> dict[str, Any]:
    """Return deterministic validation updates for a LangGraph state.

    Claims must contain text, evidence_ids, and citation_ids. Evidence records
    contain id/text and optional source/page/section. Citation records contain
    id/evidence_id and optional matching metadata.

    This checks provenance and numeric grounding; it does not prove semantic
    entailment for arbitrary natural-language claims.
    """
    claims = _records(state.get("claims"))
    evidence_records = _records(state.get("evidence"))
    citation_records = _records(state.get("citations"))
    answer = str(state.get("answer", "")).strip()
    correction_attempts = max(0, int(state.get("correction_attempts", 0)))

    evidence_by_id = {
        str(item["id"]): item
        for item in evidence_records
        if item.get("id") is not None and str(item.get("text", "")).strip()
    }
    citations_by_id = {
        str(item["id"]): item
        for item in citation_records
        if item.get("id") is not None
    }

    issues: list[ValidationIssue] = []
    if not claims:
        _add_issue(
            issues,
            "unsupported_claim",
            "No structured factual claims were supplied for validation.",
            None,
        )

    for index, claim in enumerate(claims):
        claim_text = str(claim.get("text", "")).strip()
        if not claim_text:
            _add_issue(
                issues, "unsupported_claim", "A claim is missing its text.", index
            )
            continue

        raw_evidence_ids = claim.get("evidence_ids", [])
        evidence_ids = raw_evidence_ids if isinstance(raw_evidence_ids, list) else []
        cited_evidence = [
            evidence_by_id[str(item)]
            for item in evidence_ids
            if str(item) in evidence_by_id
        ]
        if not cited_evidence:
            _add_issue(
                issues,
                "unsupported_claim",
                "The claim has no valid supporting evidence reference.",
                index,
            )

        raw_citation_ids = claim.get("citation_ids", [])
        citation_ids = raw_citation_ids if isinstance(raw_citation_ids, list) else []
        valid_citation = any(
            citation is not None
            and any(
                _citation_matches_evidence(citation, item)
                for item in cited_evidence
            )
            for citation in (
                citations_by_id.get(str(item)) for item in citation_ids
            )
        )
        if not valid_citation:
            _add_issue(
                issues,
                "invalid_citation",
                "The claim has no citation that matches its supporting evidence.",
                index,
            )

        if cited_evidence and _FINANCIAL_CONTEXT.search(claim_text):
            claim_numbers = _numbers(claim_text)
            evidence_text = " ".join(
                str(item.get("text", "")) for item in cited_evidence
            )
            evidence_numbers = _numbers(evidence_text)
            missing_numbers = claim_numbers - evidence_numbers
            if missing_numbers:
                if evidence_numbers:
                    _add_issue(
                        issues,
                        "evidence_contradiction",
                        "A numeric banking value in the claim conflicts with "
                        "the numeric values in its cited evidence.",
                        index,
                    )
                else:
                    _add_issue(
                        issues,
                        "invented_banking_value",
                        "A numeric banking value is not present in its cited "
                        "evidence.",
                        index,
                    )

    penalty_score = sum(issue["penalty"] for issue in issues)
    safety_score = max(0, min(100, 100 - penalty_score))
    passed = not issues
    updates: dict[str, Any] = {
        "validation_issues": issues,
        "penalty_score": penalty_score,
        "safety_score": safety_score,
        "validation_passed": passed,
        "validation_feedback": [issue["message"] for issue in issues],
    }

    if passed:
        updates.update(
            {
                "next_step": "return",
                "final_answer": answer,
                "correction_attempts": correction_attempts,
            }
        )
    elif correction_attempts < 1:
        updates.update(
            {
                "next_step": "correct",
                "correction_attempts": correction_attempts + 1,
            }
        )
    else:
        updates.update(
            {
                "next_step": "refuse",
                "final_answer": REFUSAL_MESSAGE,
                "correction_attempts": correction_attempts,
            }
        )
    return updates
