"""LangGraph orchestration for the Serendib Bank assistant.

Concrete retrieval, model, and storage implementations are injected through
AgentServices. This keeps the workflow testable while those components are
developed independently.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from langgraph.graph import END, START, StateGraph

from serendib_assistant.validation import (
    REFUSAL_MESSAGE,
    EvidenceValidationState,
    validate_answer_node,
)

DOCUMENT_SEARCH = "document_search"
KNOWLEDGE_GRAPH_QUERY = "knowledge_graph_query"
COMPLAINT_RECORD = "complaint_record"
ALLOWED_TOOLS = {DOCUMENT_SEARCH, KNOWLEDGE_GRAPH_QUERY, COMPLAINT_RECORD}
MAX_TOOL_CALLS = 3
MAX_GRAPH_STEPS = 12
CONFIRMATION_MESSAGE = (
    "Please confirm before I record this synthetic complaint. "
    "No record has been created yet."
)


class AgentState(EvidenceValidationState, total=False):
    question: str
    tool_plan: list[str]
    tool_results: dict[str, Any]
    graph_facts: list[dict[str, Any]]
    complaint_payload: dict[str, Any]
    complaint_confirmed: bool
    complaint_confirmation_required: bool
    complaint_recorded: bool
    complaint_result: dict[str, Any]
    trace: list[dict[str, Any]]
    error: str


ToolSelector = Callable[[str], Sequence[str]]
SearchTool = Callable[[str], dict[str, Any]]
AnswerGenerator = Callable[
    [str, list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]],
    dict[str, Any],
]
AnswerCorrector = Callable[
    [
        str,
        list[str],
        list[dict[str, Any]],
        list[dict[str, Any]],
        list[dict[str, Any]],
    ],
    dict[str, Any],
]
ComplaintRecorder = Callable[[dict[str, Any]], dict[str, Any]]


class AgentServices:
    """Application services required by the graph.

    Implementations are supplied by the retrieval, LLM, KG, and storage
    components. No external service is called by this module itself.
    """

    def __init__(
        self,
        *,
        select_tools: ToolSelector,
        document_search: SearchTool,
        knowledge_graph_query: SearchTool,
        generate_answer: AnswerGenerator,
        correct_answer: AnswerCorrector,
        record_complaint: ComplaintRecorder,
    ) -> None:
        self.select_tools = select_tools
        self.document_search = document_search
        self.knowledge_graph_query = knowledge_graph_query
        self.generate_answer = generate_answer
        self.correct_answer = correct_answer
        self.record_complaint = record_complaint


def _records(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _trace(state: AgentState, event: str, **details: Any) -> list[dict[str, Any]]:
    entries = list(state.get("trace", []))
    entries.append({"event": event, **details})
    return entries


def _select_tools_node(services: AgentServices):
    def node(state: AgentState) -> dict[str, Any]:
        question = str(state.get("question", "")).strip()
        if not question:
            return {
                "tool_plan": [],
                "error": "A non-empty question is required.",
                "trace": _trace(
                    state, "tool_selection_failed", reason="empty_question"
                ),
            }

        requested = services.select_tools(question)
        plan: list[str] = []
        for name in requested:
            if name in ALLOWED_TOOLS and name not in plan:
                plan.append(name)
            if len(plan) == MAX_TOOL_CALLS:
                break

        return {
            "tool_plan": plan,
            "trace": _trace(state, "tools_selected", tools=plan),
        }

    return node


def _execute_tools_node(services: AgentServices):
    def node(state: AgentState) -> dict[str, Any]:
        question = str(state.get("question", "")).strip()
        plan = state.get("tool_plan", [])
        results: dict[str, Any] = {}
        evidence: list[dict[str, Any]] = []
        citations: list[dict[str, Any]] = []
        graph_facts: list[dict[str, Any]] = []
        trace = list(state.get("trace", []))

        if not plan:
            return {
                "tool_results": results,
                "evidence": evidence,
                "citations": citations,
                "graph_facts": graph_facts,
                "complaint_confirmation_required": False,
                "complaint_recorded": False,
                "next_step": "refuse",
                "final_answer": REFUSAL_MESSAGE,
                "trace": trace + [{"event": "no_valid_tools_selected"}],
            }

        for tool_name in plan:
            if tool_name == DOCUMENT_SEARCH:
                result = services.document_search(question) or {}
                results[tool_name] = result
                evidence.extend(_records(result.get("evidence")))
                citations.extend(_records(result.get("citations")))
            elif tool_name == KNOWLEDGE_GRAPH_QUERY:
                result = services.knowledge_graph_query(question) or {}
                results[tool_name] = result
                graph_facts.extend(_records(result.get("facts")))
                evidence.extend(_records(result.get("evidence")))
                citations.extend(_records(result.get("citations")))
            elif tool_name == COMPLAINT_RECORD:
                if state.get("complaint_confirmed") is not True:
                    return {
                        "tool_results": results,
                        "evidence": evidence,
                        "citations": citations,
                        "graph_facts": graph_facts,
                        "complaint_confirmation_required": True,
                        "complaint_recorded": False,
                        "final_answer": CONFIRMATION_MESSAGE,
                        "trace": trace + [
                            {"event": "complaint_confirmation_required"}
                        ],
                    }

                payload = state.get("complaint_payload")
                if not isinstance(payload, dict):
                    raise ValueError("A complaint payload is required.")
                if set(payload) != {"category", "description"}:
                    raise ValueError(
                        "Synthetic complaints may contain only category "
                        "and description."
                    )
                category = str(payload.get("category", "")).strip()
                description = str(payload.get("description", "")).strip()
                if not category or len(category) > 80:
                    raise ValueError("Complaint category must be 1–80 characters.")
                if not description or len(description) > 2000:
                    raise ValueError("Complaint description must be 1–2000 characters.")

                safe_payload = {"category": category, "description": description}
                complaint_result = services.record_complaint(safe_payload)
                results[tool_name] = complaint_result
                trace.append({"event": "complaint_recorded"})

        return {
            "tool_results": results,
            "evidence": evidence,
            "citations": citations,
            "graph_facts": graph_facts,
            "complaint_confirmation_required": False,
            "complaint_recorded": COMPLAINT_RECORD in results,
            "complaint_result": results.get(COMPLAINT_RECORD, {}),
            "trace": trace + [{"event": "tools_executed", "tools": list(results)}],
        }

    return node


def _draft_answer_node(services: AgentServices):
    def node(state: AgentState) -> dict[str, Any]:
        generated = services.generate_answer(
            str(state.get("question", "")),
            _records(state.get("evidence")),
            _records(state.get("graph_facts")),
            _records(state.get("citations")),
        )
        if not isinstance(generated, dict):
            raise TypeError("Answer generator must return a dictionary.")

        return {
            "answer": str(generated.get("answer", "")),
            "claims": _records(generated.get("claims")),
            "citations": (
                _records(generated.get("citations"))
                or _records(state.get("citations"))
            ),
            "trace": _trace(state, "answer_drafted"),
        }

    return node


def _correct_answer_node(services: AgentServices):
    def node(state: AgentState) -> dict[str, Any]:
        corrected = services.correct_answer(
            str(state.get("answer", "")),
            [str(item) for item in state.get("validation_feedback", [])],
            _records(state.get("evidence")),
            _records(state.get("graph_facts")),
            _records(state.get("citations")),
        )
        if not isinstance(corrected, dict):
            raise TypeError("Answer corrector must return a dictionary.")

        return {
            "answer": str(corrected.get("answer", "")),
            "claims": _records(corrected.get("claims")),
            "citations": (
                _records(corrected.get("citations"))
                or _records(state.get("citations"))
            ),
            "trace": _trace(state, "answer_correction_attempted"),
        }

    return node


def _validation_node(state: AgentState) -> dict[str, Any]:
    updates = validate_answer_node(state)
    trace = _trace(
        state,
        "answer_validated",
        passed=updates["validation_passed"],
        penalty_score=updates["penalty_score"],
        next_step=updates["next_step"],
    )
    return {**updates, "trace": trace}


def _after_tools(state: AgentState) -> str:
    if state.get("complaint_confirmation_required"):
        return "finish"
    plan = state.get("tool_plan", [])
    if plan == [COMPLAINT_RECORD] and state.get("complaint_recorded"):
        return "finish"
    if not any(name in plan for name in (DOCUMENT_SEARCH, KNOWLEDGE_GRAPH_QUERY)):
        return "finish"
    return "draft"


def _after_validation(state: AgentState) -> str:
    return "correct" if state.get("next_step") == "correct" else "finish"


def build_agent(services: AgentServices):
    """Build and compile the assistant graph with injected application tools."""
    workflow = StateGraph(AgentState)
    workflow.add_node("select_tools", _select_tools_node(services))
    workflow.add_node("execute_tools", _execute_tools_node(services))
    workflow.add_node("draft_answer", _draft_answer_node(services))
    workflow.add_node("validate_answer", _validation_node)
    workflow.add_node("correct_answer", _correct_answer_node(services))

    workflow.add_edge(START, "select_tools")
    workflow.add_edge("select_tools", "execute_tools")
    workflow.add_conditional_edges(
        "execute_tools",
        _after_tools,
        {"draft": "draft_answer", "finish": END},
    )
    workflow.add_edge("draft_answer", "validate_answer")
    workflow.add_conditional_edges(
        "validate_answer",
        _after_validation,
        {"correct": "correct_answer", "finish": END},
    )
    workflow.add_edge("correct_answer", "validate_answer")
    return workflow.compile()


def run_agent(graph: Any, state: AgentState) -> AgentState:
    """Invoke the graph with a finite recursion limit."""
    return graph.invoke(state, config={"recursion_limit": MAX_GRAPH_STEPS})
