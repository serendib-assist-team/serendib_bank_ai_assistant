# LangGraph Agent Workflow

## Status

This module supplies the first executable LangGraph orchestration layer and a
Groq adapter. The adapter provides real model-backed tool selection, answer
drafting, and one correction attempt. Document retrieval, RDFLib graph queries,
and synthetic complaint storage remain injected application services; they
are not yet production integrations.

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

The graph uses a finite recursion limit. The Groq adapter validates model output
against Pydantic schemas and the tool allow-list. The answer prompt receives the
available evidence and citation IDs; generated claim references are restricted
to IDs supplied by the retrieval services. The deterministic validator checks
provenance and numeric grounding, but does not prove semantic entailment for
arbitrary natural-language claims.

## Groq configuration

Set these values in the project root `.env` file:

```dotenv
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b
```

Never commit `.env` or paste the API key into source code, GitHub issues, or
chat. Install dependencies with:

```bash
pip install -r requirements.txt
```

Create the services using `create_groq_services` from
`serendib_assistant.llm`. Supply the document search, knowledge-graph query,
and complaint recorder callables. The adapter does not implement those data
services itself.

## Service contract

Construct `AgentServices` through `create_groq_services` or provide these
callables directly:

- `select_tools(question)` returns names from `document_search`,
  `knowledge_graph_query`, and `complaint_record`.
- `document_search(question)` returns `evidence` and `citations` lists.
- `knowledge_graph_query(question)` returns `facts`, and may also return
  provenance-backed `evidence` and `citations`.
- `generate_answer(question, evidence, graph_facts, citations)` returns
  `answer` and structured `claims`; claims contain `text`,
  `evidence_ids`, and `citation_ids`.
- `correct_answer(answer, validation_feedback, evidence, graph_facts,
  citations)` returns the same structured answer shape.
- `record_complaint(payload)` writes only synthetic complaint data and returns
  a result dictionary.

The synthetic complaint payload accepts exactly `category` and `description`.
It does not accept customer identifiers or contact details. The caller must set
`complaint_confirmed=True` only after receiving an explicit user confirmation.
The score produced by the evidence validator never authorizes an action.

## Invocation

```python
from serendib_assistant.agent import build_agent, run_agent
from serendib_assistant.llm import create_groq_services

services = create_groq_services(
    document_search=document_search,
    knowledge_graph_query=knowledge_graph_query,
    record_complaint=complaint_recorder,
)
graph = build_agent(services)
result = run_agent(graph, {"question": "What does the source say?"})
```

The three data-service callables above must be supplied by the application.
Until those services are implemented, the Groq adapter can be tested with fake
services but the complete production assistant is not yet connected.

## Tests

Run:

```bash
python -m pytest tests/test_agent.py tests/test_validation.py tests/test_llm.py -q
```

The tests use deterministic fake services and do not make live Groq API calls.
