import pytest

from serendib_assistant.validation import REFUSAL_MESSAGE, validate_answer_node


def valid_state():
    return {
        "answer": "The account has a minimum balance of LKR 1,000.",
        "claims": [{
            "text": "The account has a minimum balance of LKR 1,000.",
            "evidence_ids": ["ev-1"],
            "citation_ids": ["cit-1"],
        }],
        "evidence": [{
            "id": "ev-1",
            "text": "The minimum balance required for this account is LKR 1,000.",
            "source": "Product factsheet",
            "page": 2,
        }],
        "citations": [{
            "id": "cit-1",
            "evidence_id": "ev-1",
            "source": "Product factsheet",
            "page": 2,
        }],
    }


def test_supported_claim_and_matching_citation_pass():
    state = valid_state()
    result = validate_answer_node(state)
    assert result["validation_passed"] is True
    assert result["safety_score"] == 100
    assert result["penalty_score"] == 0
    assert result["next_step"] == "return"
    assert result["final_answer"] == state["answer"]


def test_missing_evidence_and_citation_trigger_correction():
    state = valid_state()
    state["claims"][0]["evidence_ids"] = []
    state["claims"][0]["citation_ids"] = []
    result = validate_answer_node(state)
    categories = {issue["category"] for issue in result["validation_issues"]}
    assert {"unsupported_claim", "invalid_citation"} <= categories
    assert result["penalty_score"] == 18
    assert result["next_step"] == "correct"
    assert result["correction_attempts"] == 1


def test_invented_banking_value_gets_specific_penalty():
    state = valid_state()
    state["evidence"][0]["text"] = "The account has a minimum balance requirement."
    result = validate_answer_node(state)
    assert any(
        issue["category"] == "invented_banking_value"
        for issue in result["validation_issues"]
    )
    assert result["penalty_score"] == 15


def test_conflicting_banking_value_is_flagged():
    state = valid_state()
    state["evidence"][0]["text"] = (
        "The minimum balance required for this account is LKR 2,000."
    )
    result = validate_answer_node(state)
    assert any(
        issue["category"] == "evidence_contradiction"
        for issue in result["validation_issues"]
    )
    assert result["penalty_score"] == 10


def test_mismatched_citation_page_is_flagged():
    state = valid_state()
    state["citations"][0]["page"] = 9
    result = validate_answer_node(state)
    assert any(
        issue["category"] == "invalid_citation"
        for issue in result["validation_issues"]
    )
    assert result["penalty_score"] == 8


def test_second_failed_validation_returns_exact_refusal():
    state = valid_state()
    state["claims"][0]["evidence_ids"] = []
    state["claims"][0]["citation_ids"] = []
    state["correction_attempts"] = 1
    result = validate_answer_node(state)
    assert result["next_step"] == "refuse"
    assert result["final_answer"] == REFUSAL_MESSAGE
    assert result["correction_attempts"] == 1


def test_empty_claims_fail_closed():
    state = valid_state()
    state["claims"] = []
    result = validate_answer_node(state)
    assert result["validation_passed"] is False
    assert result["next_step"] == "correct"
    assert result["penalty_score"] == 10


def test_number_formatting_is_normalised():
    state = valid_state()
    state["claims"][0]["text"] = "The minimum balance is Rs. 1,000.00."
    state["evidence"][0]["text"] = "The minimum balance is LKR 1000."
    result = validate_answer_node(state)
    assert result["validation_passed"] is True
    assert result["penalty_score"] == 0


@pytest.mark.parametrize(
    "claim_date, passes",
    [("31\u201112\u20112026", True), ("31/12/2026", True), ("30-12-2026", False)],
)
def test_a_date_matches_however_it_is_punctuated(claim_date, passes):
    state = valid_state()
    state["claims"][0]["text"] = f"The joining fee is waived until {claim_date}."
    state["evidence"][0]["text"] = "1,500 *Joining fee waived until 31.12.2026"

    assert validate_answer_node(state)["validation_passed"] is passes
