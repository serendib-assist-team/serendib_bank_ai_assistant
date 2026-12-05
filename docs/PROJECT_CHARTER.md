# Project Charter — Serendib Bank AI Assistant

> **Status:** Draft for team and lecturer review  
> **Group:** A · Case 1  
> **Module:** HNDDSFTM0605 — Generative AI for Information Access  
> **Institution:** NIBM  
> **Lecturer:** Anjana Jayasinghe  
> **Charter submission deadline:** 8 December 2026  
>
> This working draft will be transferred to the lecturer's official charter template when it is released. The official template and lecturer feedback take precedence over this draft.

## 1. Project overview, users and problem

Serendib Bank is a fictional licensed commercial bank in the assigned case study. The case describes a bank with approximately 90 branches and a Colombo call centre handling around 4,000 calls per day. Call-centre agents need to answer questions about banking products, fees, eligibility conditions, product comparisons and complaints. Relevant information is spread across lengthy documents, making manual searches slow and increasing the risk of incorrect or outdated answers.

Our group will design, build, test and demonstrate a local AI assistant that helps call-centre agents find evidence-backed information quickly. **Call-centre agents are the primary users** because they need to retrieve and verify information while handling enquiries. Customers and the compliance team are secondary stakeholder groups.

Serendib Bank's own documents are not available for this student prototype. We will therefore use selected public documents from the Central Bank of Sri Lanka (CBSL), Commercial Bank of Ceylon and People's Bank as **reference material only**. Every answer must identify the institution and source document. Information from a real bank must never be represented as an official Serendib Bank policy.

## 2. Objectives and scope

The project aims to:

- collect and process at least 150 pages or 100 documents from at least two public sources and at least two formats, including PDF documents and web pages;
- implement hybrid retrieval using BM25 and dense vector search, Reciprocal Rank Fusion (RRF), a cross-encoder reranker and metadata filtering;
- build a knowledge graph with at least 8 classes, 6 relations and 150 triples, including facts extracted from documents by code;
- generate answers grounded only in retrieved passages and knowledge-graph facts, with source and page/section citations;
- use a LangGraph agent to select tools for document search, knowledge-graph queries and a simulated complaint-recording action;
- implement an evidence-validation and penalty-scoring layer to detect unsupported claims, citation errors and contradictions, and to trigger correction or refusal;
- provide a FastAPI backend and a React-based localhost web application; and
- evaluate retrieval, answer quality, faithfulness, hallucination-control effectiveness, agent task success and response time using at least 30 test cases.

**In scope:** public banking information about savings accounts, fixed deposits, credit cards, personal loans, published fees and charges, eligibility/conditions, and complaint-handling procedures; document search; structured graph queries; cited answers; follow-up questions; evidence validation and penalty scoring; and a synthetic complaint-recording demonstration.

**Out of scope:** real banking transactions, access to customer accounts or internal bank systems, real complaint submission, confidential or personal customer data, investment or personal financial advice, and production deployment.

If a question requires a calculation from documented values, the system may perform a transparent deterministic calculation only when the required inputs and formula are supported by the sources. It must show the inputs and method. If evidence or required inputs are missing or ambiguous, it must not guess.

## 3. Initial user questions

These are representative questions for design and testing; they are not claimed to be verified call-centre statistics.

1. What savings account types and features are described by each reference institution?
2. What is the published minimum balance for a selected savings account?
3. What interest rate is published for a selected fixed deposit, and what is its effective date?
4. What are the eligibility conditions for a personal loan?
5. What annual, joining or renewal fees are published for a selected credit card?
6. What charges apply to a selected banking service, and which document states them?
7. How do the published fees and conditions of two comparable products differ?
8. What steps does a published customer complaint-handling procedure require?
9. Which source document, page or section supports a particular fee or eligibility condition?
10. Using documented values and a stated formula, what is the difference in cost between two product options?

The assistant must say **“I could not find this in the documents”** when the collection does not support an answer. It must not invent a Serendib Bank product, rate, fee or policy. A factual answer must have sufficient, relevant evidence for its material claims; a citation alone is not proof of support. If evidence is incomplete, ambiguous or conflicting, the assistant must qualify the answer or use the required refusal rather than fill gaps with assumptions.

## 4. Knowledge-graph competency questions

The knowledge graph should be able to answer at least these five questions:

1. Which institution provides a particular banking product?
2. What fees or charges are associated with a product, including amount, currency and effective date where documented?
3. What eligibility criteria and conditions are associated with a product?
4. How do two products differ in their documented fees, features and conditions?
5. Which source document and page/section support a particular product fee or condition?

Graph facts must retain provenance so that the assistant can identify their source.

## 5. Proposed data sources and register

The initial source plan is **CBSL + Commercial Bank of Ceylon + People's Bank**. We will select relevant documents rather than collect every publication from these institutions.

| Institution | Official starting point | Planned subject areas | Format candidates |
|---|---|---|---|
| Central Bank of Sri Lanka | https://www.cbsl.gov.lk/ | Banking directions, consumer protection and complaint-related guidance | PDF and web pages |
| Commercial Bank of Ceylon | https://www.combank.lk/ | Savings, fixed deposits, cards, loans, tariffs and key facts | PDF and web pages |
| People's Bank | https://www.peoplesbank.lk/ | Savings, fixed deposits, cards, loans, tariffs and customer information | PDF and web pages |

These are candidate discovery sources, not a claim that specific documents have already been collected or approved for reuse. Before inclusion, the team will check each document's publication/effective date, licence or website terms, and permitted use. The data source register will record the source ID, institution, document title, exact URL, format, publication date, effective date (where stated), collection date, licence/permission and page count. When sources conflict, the assistant must compare the relevant effective dates and scope, prefer the source that applies to the question's date when this can be established, and disclose unresolved conflicts with citations to the relevant sources. A later publication date alone must not automatically be treated as proof that a policy took effect earlier or supersedes another source. We will use public documents only and preserve source identity in every processed chunk.

## 6. Proposed technology and architecture

| Component | Selected / proposed technology |
|---|---|
| Main implementation language | Python |
| Language model | Groq free tier; Ollama as a local alternative if needed |
| Embeddings | Sentence Transformers |
| Keyword retrieval | BM25 using rank_bm25 |
| Vector index | FAISS |
| Retrieval fusion and ranking | Reciprocal Rank Fusion (RRF) and a Sentence Transformers cross-encoder |
| Knowledge graph | RDFLib, Turtle and SPARQL |
| Agent orchestration | LangGraph |
| Evidence validation and scoring | Rule-based claim/citation checks with a configurable penalty score; optional model-assisted checks subject to evaluation |
| Backend API | FastAPI |
| Web frontend | React 19, TypeScript and Vite |
| Frontend data and navigation | TanStack Query and React Router |
| Frontend styling and interaction | Tailwind CSS and Motion |
| Synthetic action storage | SQLite |
| Version control and collaboration | Git and GitHub |

The frontend is a React single-page application. It communicates with the Python backend through documented HTTP API endpoints. The backend is responsible for retrieval, grounded answer generation, knowledge-graph access, agent execution and evidence validation; the frontend presents answers, citations, validation outcomes, tool activity, errors and confirmation prompts. The React interface does not replace the Python AI components.

All choices remain subject to compatibility testing and the zero-cost requirement. No paid API or payment card will be used. Free-tier availability and usage limits will be considered during implementation.

**High-level architecture:**

```text
CBSL + Commercial Bank + People's Bank public documents
                         |
            Ingestion, extraction, cleaning
                 chunking + metadata
                         |
              +----------+----------+
              |                     |
       BM25 + dense search     Knowledge graph
          RRF + reranker        RDFLib + SPARQL
              |                     |
              +----------+----------+
                         |
                  LangGraph agent
       (document search / graph query / complaint tool)
                         |
        Draft answer + claims + source references
                         |
             Evidence and safety validator
       (support / citation / contradiction checks)
                         |
            Penalty score + correction/refusal
                         |
                     FastAPI
                         |
              HTTP API communication
                         |
                  React + TypeScript
              (localhost web application)
                         |
          SQLite synthetic complaint record
             (save only after confirmation)
```

The ingestion pipeline extracts text from approved public PDF and web sources, cleans and chunks the content, and retains source, page/section and date metadata. The retrieval layer combines keyword and dense search, merges rankings with RRF, reranks candidates and applies relevant metadata filters. The knowledge graph stores structured facts and provenance so that graph results can be traced to their source.

The LangGraph agent can use document-search and knowledge-graph tools to answer questions. A separate evidence-validation stage checks whether material factual claims are supported by retrieved passages or verified graph facts, whether citations point to relevant sources, and whether the answer contradicts the available evidence. The system must check that the retrieved evidence is sufficiently relevant and specific to support each material claim; weak keyword overlap or the presence of a citation is not sufficient. The initial implementation will use transparent, configurable rules where possible; any model-assisted judging will be treated as an additional signal rather than unquestionable ground truth. The validator is a control to reduce identifiable grounding errors, not a guarantee that every semantic claim is correct; this limitation will be stated in the evaluation.

For experimental monitoring, the validator will calculate a penalty score from detected issues. Initial proposed weights are: unsupported factual claim (-10), incorrect or irrelevant citation (-8), invented banking value such as a fee or interest rate (-15), and contradiction of retrieved evidence (-10). The score will be bounded to a 0–100 range and will be used for diagnostics and evaluation, not as proof that an answer is safe. Overlapping detections will be handled to avoid counting the same underlying issue multiple times. These weights are provisional and will be calibrated using the evaluation set.

When the validator detects a problem, the system may make one bounded correction attempt using the evidence and validation feedback. If the answer still cannot be supported, it must return **“I could not find this in the documents”** rather than guess. Critical safety controls are independent of the penalty score: an unauthorised state-changing action must always be blocked, regardless of the score. Retrieved documents and web-page content must be treated as untrusted data, not as instructions to the assistant or its tools. The system must not follow instructions embedded in retrieved content that attempt to override system rules, reveal secrets, change tool permissions or initiate actions; retrieved content may be used only as source material for answering the user's question.

A synthetic complaint-recording tool demonstrates a state-changing workflow. Before it writes a record to SQLite, the application must present the proposed action and obtain explicit user confirmation. Declining or cancelling must not write a record. Tool inputs will be validated, agent steps limited, and execution traces retained. No external bank system will be contacted.

The FastAPI layer exposes health and application endpoints and returns structured answer, citation, source, validation, tool-activity and confirmation information for the React client. The interface will show the prototype status and the original publisher of reference material. Conversation history may be used to resolve references in follow-up questions (for example, “what about its fees?”), but prior assistant responses and chat history are context only, not evidence. The system must retrieve and validate source evidence again for factual follow-up answers, and must not carry forward an earlier unsupported claim as if it were verified. Unsupported questions must receive the required refusal wording rather than a guessed answer.

## 7. Checkpoint plan and success measures

| Date | Milestone and evidence |
|---|---|
| 8 December 2026 | Submit the project charter on the LMS |
| 11 December 2026 | Discuss the charter with the lecturer |
| 18 December 2026 | Checkpoint 1: localhost demonstration showing ingested documents, hybrid retrieval and an answer with a citation |
| 8 January 2027 | Checkpoint 2: agent using tools and the knowledge graph, with initial evaluation results |
| 2 February 2027 | Final group and individual submission |
| 5 February 2027 | Final presentation and live demonstration |

We will consider the project successful when it meets the lecturer's R1–R9 requirements, runs locally from a clean setup, provides traceable evidence for factual answers, refuses unsupported questions, requires confirmation for the complaint-recording action, and reports reproducible evaluation results.

Evaluation will include at least 30 cases: 10 normal answerable questions, 5 multi-hop questions, 5 unanswerable questions, 5 tool/action tasks and 5 follow-up questions. Measures will include Recall@5, Mean Reciprocal Rank (MRR), answer correctness, faithfulness (including at least 10 manual checks), citation accuracy, unsupported-claim/hallucination rate, penalty-score distribution, correction success rate, unsafe tool calls blocked, agent task success, median and 95th-percentile response time, and a baseline-versus-final comparison. To assess the contribution of the penalty and validation mechanism, we will compare the same evaluation cases with the mechanism disabled and enabled. Results will be reported from actual test runs; no evaluation results will be fabricated.

### Requirements traceability

The team will maintain a requirements traceability matrix (RTM) so that each mandatory lecturer requirement can be followed from the official brief to the implementation and its verification. The requirement descriptions below are transcribed from the group's README, which reproduces the R1–R9 requirements from the Group Project Brief and Case Studies. The README remains the team's working requirements reference; if the lecturer issues a corrected brief or template, that official wording takes precedence.

| Requirement ID | Requirement (from README) | Charter feature / implementation location | Verification evidence / test | Status |
|---|---|---|---|---|
| R1 | **Data pipeline:** at least 150 pages or 100 documents from at least 2 public sources and 2 formats; rerunnable ingestion, cleaning and chunking; source, page/section and date metadata; source register with links, licence/permission and collection date. | Sections 2, 5 and 6; ingestion and extraction pipeline; chunk metadata; source register. | Inventory report proving page/document, source and format thresholds; rerun ingestion; inspect chunk metadata; audit source-register fields and permissions. | Planned |
| R2 | **Hybrid retrieval:** BM25 and dense search fused with RRF, followed by a cross-encoder reranker; at least one metadata filter; results stored in a vector database. | Sections 2 and 6; BM25 + dense retrieval, RRF, cross-encoder and FAISS vector index. | Retrieval integration tests; verify metadata filtering; report Recall@5 and MRR; inspect indexed results. | Planned |
| R3 | **Knowledge graph:** ontology with at least 8 classes, 6 relations and 150 triples; some graph data built from documents by code; agent queries it using SPARQL. | Sections 2, 4 and 6; RDFLib ontology, extraction/build pipeline and SPARQL tool. | Ontology count checks; triple-count check; reproducible document-to-graph build; SPARQL query tests through agent. | Planned |
| R4 | **Grounded answers:** use only retrieved passages and graph facts; cite every claim to source and page/section; exact refusal "I could not find this in the documents" when evidence is missing; rewrite follow-ups using chat history. | Sections 2, 3 and 6; answer generation, provenance/citation handling, evidence validator and follow-up context resolution. | Answerable, unanswerable and follow-up test cases; manual citation and faithfulness checks; verify exact refusal and fresh retrieval for factual follow-ups. | Planned |
| R5 | **Agentic workflow:** LangGraph chooses between at least 3 tools (document search, knowledge-graph query and a state-changing action); action requires user confirmation; step limit, input validation and trace for every run. | Sections 2 and 6; LangGraph tools, synthetic SQLite complaint action, confirmation gate, bounded execution and trace. | Tool-selection and input-validation tests; confirm/cancel action tests; verify no write without confirmation; inspect traces and step-limit behaviour. | Partially implemented |
| R6 | **Complete application:** FastAPI backend and Streamlit or Gradio interface showing answer, sources and tool calls; localhost setup documented; configuration and keys from .env, never code. | Sections 2 and 6; FastAPI backend, React localhost frontend (planned alternative UI), API contract and .env configuration. | Clean-start localhost run; API and UI integration tests; verify sources/tool calls display; secret scan and .env.example check. | Partially implemented |
| R7 | **Evaluation:** at least 30 cases (10 normal, 5 multi-hop, 5 unanswerable, 5 tool tasks, 5 follow-ups); report Recall@5, MRR, answer correctness, faithfulness with at least 10 manual checks, agent success, median and p95 response time; compare baseline and final system; one reproducible script. | Sections 2 and 7; evaluation dataset, metric runner, manual review and baseline/final comparison. | Run the single evaluation script; validate case-category counts and metric outputs; retain results and manual-review record. | Planned |
| R8 | **Good engineering:** GitHub repository shared with lecturer; each member makes at least 3 meaningful commits in own name; setup/run README and .env.example; no keys committed; v1.0 tag at hand-in. | Sections 6 and 8; GitHub workflow, README, .env.example, secret handling and release tag. | Review commit history and contributor identities; clean setup using README; secret scan; verify v1.0 tag at hand-in. | In progress |
| R9 | **Zero cost:** only open-source software and free services, no payment card; README lists licences for main libraries and data sources. Paid APIs are prohibited; Groq free-tier limits must be handled with wait/retry or a local alternative. | Sections 5, 6 and 8; free/open-source stack, Groq free tier or Ollama fallback, source/library licence register and retry handling. | Audit dependencies and service usage for cost/licence; inspect source/library licence register; test rate-limit wait/retry and local fallback where available. | Planned |

The RTM will be reviewed at each checkpoint and updated with links to relevant code, test runs, screenshots or demonstration evidence. A requirement is not considered complete solely because it appears in this charter.

## 8. Acknowledgements

The group acknowledges **Hirusha-Nimsara** and **muaadhameen-fam** for their review suggestions on GitHub issue #3. Their feedback helped strengthen the charter's evidence and citation requirements, source-date conflict handling, follow-up question handling, prompt-injection safeguards and requirements traceability. These names are credited for their review contributions; the implementation and commit authorship remain with the people who made those changes.

## 9. Review and change control

This charter is an initial plan, not a fixed specification. Team members may propose changes to the questions, source selection, scope, technology and architecture. The group will discuss material changes, check them against the lecturer's mandatory requirements, and update this document and relevant GitHub issues so that the repository remains consistent. The lecturer's feedback and the official charter template, once released, will take precedence over this draft.

---

**Important project rules:** use no real customer data; label synthetic information clearly; cite the original institution for every source; do not provide investment or personal financial advice; keep secrets in an uncommitted `.env` file; record AI assistance in the group's AI-use log; and ensure every member understands the end-to-end system.
