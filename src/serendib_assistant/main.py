
"""Configured FastAPI entry point for the Serendib banking assistant."""

from __future__ import annotations

import logging
import threading
from typing import Any

from fastapi import FastAPI

from serendib_assistant.agent import run_agent
from serendib_assistant.api import (
    BackendUnavailableError,
    ChatRequest,
    ComplaintDetails,
    create_app,
)
from serendib_assistant.application import AgentRuntime, create_agent_runtime
from serendib_assistant.retrieval.service import create_document_search

logger = logging.getLogger(__name__)

COMPLAINT_UNAVAILABLE_MESSAGE = (
    "Complaint submission is not available yet. "
    "You can still ask questions about complaint procedures."
)

UNSUPPORTED_ANSWER = (
    "I couldn't find sufficient approved evidence to answer that question."
)


def create_integrated_app() -> FastAPI:
    """Create the API and lazily initialize its application services."""

    app = create_app()

    runtime: AgentRuntime | None = None
    runtime_lock = threading.Lock()

    def get_runtime() -> AgentRuntime:
        """Initialize retrieval and the agent once, on the first chat request."""

        nonlocal runtime

        if runtime is not None:
            return runtime

        with runtime_lock:
            if runtime is not None:
                return runtime

            try:
                document_search = create_document_search()

                def unavailable_complaint_recorder(
                    payload: dict[str, Any],
                ) -> dict[str, Any]:
                    raise BackendUnavailableError(
                        "Complaint submission is not configured."
                    )

                runtime = create_agent_runtime(
                    document_search=document_search,
                    record_complaint=unavailable_complaint_recorder,
                )

            except BackendUnavailableError:
                raise
            except Exception as exc:
                logger.exception(
                    "Could not initialize the assistant application services."
                )
                raise BackendUnavailableError(
                    "Required assistant services are unavailable."
                ) from exc

        return runtime

    def chat_handler(request: ChatRequest) -> dict[str, Any]:
        """Run one user message through the actual LangGraph agent."""

        application_runtime = get_runtime()

        try:
            result = run_agent(
                application_runtime.agent,
                {"question": request.message},
            )
        except Exception as exc:
            logger.exception("The assistant agent failed.")
            raise BackendUnavailableError(
                "The assistant could not complete the request."
            ) from exc

        if not isinstance(result, dict):
            raise TypeError("The agent returned an invalid state.")

        # Complaint details are not collected by the current ChatRequest.
        # Never create a pending confirmation without explicit details.
        if result.get("complaint_confirmation_required") is True:
            answer = COMPLAINT_UNAVAILABLE_MESSAGE
        else:
            answer = str(
                result.get("final_answer")
                or result.get("answer")
                or UNSUPPORTED_ANSWER
            ).strip()

        if not answer:
            answer = UNSUPPORTED_ANSWER

        # Convert agent citations into the API's strict Source model.
        sources: list[dict[str, Any]] = []
        seen_sources: set[tuple[Any, ...]] = set()

        for citation in result.get("citations", []):
            if not isinstance(citation, dict):
                continue

            title = citation.get("title")
            publisher = citation.get("publisher")

            if not isinstance(title, str) or not title.strip():
                continue
            if not isinstance(publisher, str) or not publisher.strip():
                continue

            source = {
                "title": title,
                "publisher": publisher,
                "page": citation.get("page"),
                "section": citation.get("section"),
                "url": citation.get("url"),
            }

            source_key = (
                source["title"],
                source["publisher"],
                source["page"],
                source["section"],
                source["url"],
            )

            if source_key not in seen_sources:
                seen_sources.add(source_key)
                sources.append(source)

        # Report only tools that the agent actually selected.
        tool_calls: list[dict[str, str]] = []
        tool_plan = result.get("tool_plan", [])
        tool_results = result.get("tool_results", {})

        if isinstance(tool_plan, list) and isinstance(tool_results, dict):
            for tool_name in tool_plan:
                if not isinstance(tool_name, str):
                    continue

                executed = tool_name in tool_results

                if tool_name == "document_search":
                    summary = (
                        "Document search completed."
                        if executed
                        else "Document search was not completed."
                    )
                elif tool_name == "knowledge_graph_query":
                    summary = (
                        "Knowledge graph query completed."
                        if executed
                        else "Knowledge graph query was not completed."
                    )
                elif tool_name == "complaint_record":
                    summary = "Complaint submission is not available yet."
                else:
                    summary = (
                        "Tool executed." if executed else "Tool was not executed."
                    )

                tool_calls.append(
                    {
                        "name": tool_name,
                        "status": "completed" if executed else "not_run",
                        "summary": summary,
                    }
                )

        return {
            "answer": answer,
            "sources": sources,
            "tool_calls": tool_calls,
            "confirmation_required": False,
        }

    def confirmation_handler(
        pending_action_id: str,
        details: ComplaintDetails,
    ) -> dict[str, Any]:
        """Keep complaint confirmation disabled until collection is implemented."""

        raise BackendUnavailableError(
            "Complaint submission is not configured yet."
        )

    # Configure the existing API rather than replacing its routes.
    app.state.chat_handler = chat_handler
    app.state.confirmation_handler = confirmation_handler

    return app


# Run with:
# uvicorn serendib_assistant.main:app --reload
app = create_integrated_app()
