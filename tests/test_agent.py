from serendib_assistant.agent import (
    COMPLAINT_RECORD,
    DOCUMENT_SEARCH,
    AgentServices,
    build_agent,
    run_agent,
)


def _evidence_result():
    return {
        "evidence": [
            {
                "id": "ev-1",
                "text": "The minimum balance is LKR 1,000.",
                "source": "Synthetic test document",
                "page": 1,
            }
        ],
        "citations": [
            {
                "id": "cite-1",
                "evidence_id": "ev-1",
                "source": "Synthetic test document",
                "page": 1,
            }
        ],
    }


def _supported_answer():
    return {
        "answer": "The minimum balance is LKR 1,000.",
        "claims": [
            {
                "text": "The minimum balance is LKR 1,000.",
                "evidence_ids": ["ev-1"],
                "citation_ids": ["cite-1"],
            }
        ],
    }


def _services(
    *,
    selected=None,
    generated=None,
    corrected=None,
    recorder=None,
):
    return AgentServices(
        select_tools=lambda question: selected or [DOCUMENT_SEARCH],
        document_search=lambda question: _evidence_result(),
        knowledge_graph_query=lambda question: {
            "facts": [],
            "evidence": [],
            "citations": [],
        },
        generate_answer=lambda question, evidence, facts, citations: (
            generated or _supported_answer()
        ),
        correct_answer=lambda answer, feedback, evidence, facts, citations: (
            corrected or _supported_answer()
        ),
        record_complaint=recorder or (lambda payload: {"record_id": "SYN-001"}),
    )


def test_graph_returns_answer_after_successful_validation():
    graph = build_agent(_services())

    result = run_agent(graph, {"question": "What is the minimum balance?"})

    assert result["validation_passed"] is True
    assert result["final_answer"] == "The minimum balance is LKR 1,000."
    assert result["next_step"] == "return"
    assert any(item["event"] == "answer_validated" for item in result["trace"])


def test_graph_attempts_one_correction_then_validates_again():
    unsupported = {
        "answer": "The minimum balance is LKR 5,000.",
        "claims": [
            {
                "text": "The minimum balance is LKR 5,000.",
                "evidence_ids": ["ev-1"],
                "citation_ids": ["cite-1"],
            }
        ],
    }
    graph = build_agent(
        _services(generated=unsupported, corrected=_supported_answer())
    )

    result = run_agent(graph, {"question": "What is the minimum balance?"})

    assert result["validation_passed"] is True
    assert result["correction_attempts"] == 1
    assert result["final_answer"] == "The minimum balance is LKR 1,000."
    assert any(
        item["event"] == "answer_correction_attempted" for item in result["trace"]
    )


def test_graph_refuses_after_failed_correction():
    unsupported = {
        "answer": "The minimum balance is LKR 5,000.",
        "claims": [
            {
                "text": "The minimum balance is LKR 5,000.",
                "evidence_ids": ["ev-1"],
                "citation_ids": ["cite-1"],
            }
        ],
    }
    graph = build_agent(_services(generated=unsupported, corrected=unsupported))

    result = run_agent(graph, {"question": "What is the minimum balance?"})

    assert result["validation_passed"] is False
    assert result["final_answer"] == "I could not find this in the documents"
    assert result["next_step"] == "refuse"


def test_complaint_tool_never_runs_without_confirmation():
    calls = []
    graph = build_agent(
        _services(
            selected=[COMPLAINT_RECORD],
            recorder=lambda payload: calls.append(payload) or {"record_id": "SYN-001"},
        )
    )

    result = run_agent(
        graph,
        {
            "question": "Record a complaint",
            "complaint_payload": {
                "category": "Service",
                "description": "Synthetic test complaint",
            },
        },
    )

    assert calls == []
    assert result["complaint_confirmation_required"] is True
    assert result["complaint_recorded"] is False
    assert "Please confirm" in result["final_answer"]


def test_confirmed_complaint_is_recorded_with_synthetic_fields_only():
    calls = []
    graph = build_agent(
        _services(
            selected=[COMPLAINT_RECORD],
            recorder=lambda payload: calls.append(payload) or {"record_id": "SYN-002"},
        )
    )

    result = run_agent(
        graph,
        {
            "question": "Record a complaint",
            "complaint_confirmed": True,
            "complaint_payload": {
                "category": "Service",
                "description": "Synthetic test complaint",
            },
        },
    )

    assert calls == [
        {"category": "Service", "description": "Synthetic test complaint"}
    ]
    assert result["complaint_recorded"] is True
    assert result["complaint_result"]["record_id"] == "SYN-002"
