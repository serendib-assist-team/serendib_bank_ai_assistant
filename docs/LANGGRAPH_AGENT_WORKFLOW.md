# LangGraph Agent Workflow

## Status

This module supplies the first executable LangGraph orchestration layer. It is
designed around injected services because the document retriever, RDFLib graph
query, Groq answer generation, and SQLite complaint store are separate project
components and are not yet implemented in the Python package.

## Workflow

1. Select up to three allowed tools.
2. Execute document search and/or knowledge-graph query.
3. If complaint recording is requested, stop and request explicit confirmation.
   The recorder is never called when confirmation is absent.
4. Draft an answer from retrieved evidence and graph facts.
5. Validate claims and citations with `validation.py`.
6. On the first validation failure, attempt one evidence-based correction.
7. Validate again; return the answer only if it passes, otherwise return exactly:
   **I could not find this in the documents**

The graph uses a finite recursion limit. Tool selection is injected as a service;
the production implementation should use the selected free-tier Groq model and
must validate its output against the allow-list. Tool inputs and synthetic
complaint fields are validated before the recorder is called.

## Service contract

Construct `AgentServices` with these callables:

- `select_tools(question)` returns names from `document_search`,
  `knowledge_graph_query`, and `complaint_record`.
- `document_search(question)` returns `evidence` and `citations` lists.
- `knowledge_graph_query(question)` returns `facts`, and may also return
  provenance-backed `evidence` and `citations`.
- `generate_answer(question, evidence, graph_facts)` returns `answer` and
  structured `claims`; claims contain `text`, `evidence_ids`, and
  `citation_ids`.
- `correct_answer(answer, validation_feedback, evidence, graph_facts)` returns
  the same structured answer shape.
- `record_complaint(payload)` writes only synthetic complaint data and returns
  a result dictionary.

The synthetic complaint payload accepts exactly `category` and `description`.
It does not accept customer identifiers or contact details. The caller must set
`complaint_confirmed=True` only after receiving an explicit user confirmation.
The score produced by the evidence validator never authorizes an action.

## Invocation

```python
from serendib_assistant.agent import AgentServices, build_agent, run_agent

services = AgentServices(
    select_tools=tool_selector,
    document_search=document_search,
    knowledge_graph_query=knowledge_graph_query,
    generate_answer=answer_generator,
    correct_answer=answer_corrector,
    record_complaint=complaint_recorder,
)
graph = build_agent(services)
result = run_agent(graph, {"question": "What does the source say?"})
```

The service callables above must be supplied by the application; this repository
does not yet provide production implementations for them.

## Tests

Run:

```bash
python -m pytest tests/test_agent.py tests/test_validation.py -q
```

These tests use deterministic fake services. They verify graph routing,
correction/refusal behavior, and the complaint confirmation boundary; they do
not claim that Groq, retrieval, RDFLib, or SQLite has been integrated.
