# Project Charter — Serendib Bank AI Assistant

## Group details

| Item | Answer |
|---|---|
| Group letter | A |
| Case | Case 1 — Serendib Bank |
| Group leader | Pawara Sithumina |
| GitHub repository | https://github.com/serendib-assist-team/serendib_bank_ai_assistant |

| No. | Student name | Student ID | GitHub username |
|---:|---|---|---|
| 1 | Pawara Sithumina | To be completed | Pawarasithumina |
| 2–7 | To be completed by the group | To be completed | To be completed |

## 1 · Users and problem

Our main users are Serendib Bank call-centre agents. The bank is fictional and its case study describes a busy call centre where agents must answer questions about products, fees, eligibility and complaints. The information is spread across long documents, so finding the correct and current answer can take time and may lead to incorrect information being given to customers. For example, an agent may need to find the minimum balance and applicable fees for a savings account and show the customer which official document supports the answer. Our prototype will help agents find evidence-backed information more quickly.

## 2 · Scope

| In scope | Out of scope |
|---|---|
| Public banking information about savings, fixed deposits, cards, personal loans, published fees, eligibility and complaint procedures. | Real customer accounts, transactions or access to bank systems. |
| Document search, knowledge-graph queries, cited answers, follow-up questions and refusal when evidence is insufficient. | Real complaint submission, confidential information and real customer data. |
| A simulated complaint-recording action using synthetic data and explicit confirmation. | Investment or personal financial advice and production banking deployment. |
| Banking-scope checks, evidence/citation validation, basic caching and privacy-aware session handling. | Answering unrelated general-purpose questions. |

The bank's own documents are not available for this prototype. Public CBSL and selected licensed-bank documents will be used as reference material only. Answers must identify the original institution and must not present another bank's policy as Serendib Bank policy. The prototype will use synthetic data only.

## 3 · Data source register

The following are candidate public sources. The exact documents, permissions, collection dates and page counts must be recorded in the source register before ingestion; the entries below do not claim that the documents have already been collected.

| Source | Link | Format | Licence or permission | Approx. size |
|---|---|---|---|---|
| Central Bank of Sri Lanka | https://www.cbsl.gov.lk/ | PDF and web pages | Check document licence/website terms before use | To be inventoried |
| Commercial Bank of Ceylon | https://www.combank.lk/ | PDF and web pages | Check document licence/website terms before use | To be inventoried |
| People's Bank | https://www.peoplesbank.lk/ | PDF and web pages | Check document licence/website terms before use | To be inventoried |

Target: at least two public sources, at least two formats and at least 150 pages or 100 documents in total. Record exact title, URL, format, licence/permission, collection date and page count for every selected document.

**Personal data:** The project dataset will contain no real personal data. Any customer or complaint examples created by the team will be clearly labelled fictional or synthetic.

## 4 · Five competency questions

| No. | Competency question |
|---:|---|
| 1 | Which institution provides a particular banking product? |
| 2 | What fees or charges are associated with a product, and when do they apply? |
| 3 | What eligibility criteria and conditions are associated with a product? |
| 4 | How do two products differ in their documented fees, features and conditions? |
| 5 | Which source document and page or section supports a particular fee or condition? |

**Main classes:** Institution, BankingProduct, SavingsAccount, FixedDeposit, CreditCard, PersonalLoan, Fee, EligibilityCriterion, Document, ComplaintProcedure.

**Main relations:** offersProduct, hasFee, hasEligibility, hasCondition, describedIn, supportedBy, appliesTo, hasEffectiveDate.

## 5 · Tools for your agent

| Tool name | What it does | Reads or changes? | Needs confirmation? |
|---|---|---|---|
| document_search | Finds relevant passages in the approved document collection and returns source/page metadata. | Reads | No |
| knowledge_graph_query | Queries banking facts and their provenance using the knowledge graph. | Reads | No |
| complaint_record | Saves a simulated complaint record to SQLite using synthetic data. | Changes | **Yes — explicit user confirmation before writing** |

The agent will have a step limit, validate tool inputs and keep a trace of each run. The system will check whether questions are banking-related, ask for clarification when intent is unclear and politely redirect unrelated questions. Generated factual claims and citations will be checked against retrieved evidence. Unsupported claims, invalid citations and contradictions will lower an internal validation score; the system will make one bounded correction attempt and otherwise refuse with: “I could not find this in the documents.” The score is a diagnostic aid, not a guarantee of correctness.

## 6 · Architecture sketch

```text
Public PDFs and web pages (CBSL / selected banks)
                    |
       Ingestion, extraction, cleaning
             chunking + metadata
                    |
          +---------+----------+
          |                    |
   BM25 + dense search    RDFLib knowledge graph
   FAISS + reranking       facts + provenance
          |                    |
          +---------+----------+
                    |
             LangGraph agent
       document / graph / complaint tools
                    |
       Evidence, citation and scope checks
          correction, penalty or refusal
                    |
                 FastAPI
                    |
          Local web interface
                    |
       SQLite (synthetic complaints,
        sessions and retrieval cache)

First component to build: document ingestion and searchable
document collection, followed by the first cited-answer path.
```

Proposed free/open-source technologies: Python, Sentence Transformers, BM25, FAISS, RDFLib, LangGraph, FastAPI and SQLite. Ollama will be considered for local LLM inference; Groq may be used only within its free limits. No paid APIs or payment cards will be used. The current frontend is React, but the brief specifies Streamlit or Gradio; this needs lecturer confirmation before treating React as satisfying that requirement.

Privacy measures for the prototype include synthetic data, session separation, access checks before any personal-data retrieval, sensitive-data masking and avoiding unnecessary sensitive information in prompts or logs. Caching will initially apply to general document-retrieval results, not customer-specific answers or complaint actions.

## 7 · Plan for the two checkpoints

| Checkpoint | What will work by then | Who works on it |
|---|---|---|
| Checkpoint 1 · Fri 18 Dec 2026 | Localhost walking skeleton: approved documents ingested, hybrid search working and an answer displayed with a source citation. | All members; tasks and owners tracked through GitHub issues. |
| Checkpoint 2 · Fri 8 Jan 2027 | LangGraph agent using the document, knowledge-graph and confirmed complaint tools; initial evaluation results and a working demonstration. | All members; tasks and owners tracked through GitHub issues. |

Evaluation will include at least 30 cases: 10 normal questions, 5 multi-hop questions, 5 unanswerable questions, 5 tool tasks and 5 follow-ups. We will report Recall@5, MRR, answer correctness, faithfulness (including at least 10 manual checks), agent task success, and median and 95th-percentile response time. We will compare a simple baseline with the final system. As an additional comparison, a human will answer the same questions using the same source documents. AI configurations will be run multiple times where practical. We will also measure citation accuracy, unsupported/incorrect information, refusal behaviour, LLM calls and token usage. Results will come from actual runs, not estimated figures.

## 8 · How you will share the work

We will use GitHub issues and pull requests to divide and track tasks, review changes and avoid duplicate work. The group will communicate through its agreed group chat and meetings. Every member is expected to write code, make at least three meaningful commits in their own name, review the overall architecture and understand the end-to-end system. We will maintain the README, source register, test evidence and AI-use log as the project develops.

## 9 · Questions for your lecturer

1. The brief requires a Streamlit or Gradio interface, while our current frontend work uses React. Can React be accepted, or must we provide a Streamlit/Gradio interface?
2. Are the selected public CBSL and licensed-bank documents acceptable as reference material for the fictional Serendib Bank case, provided we clearly identify their original publishers?
3. Is the proposed human-baseline comparison and repeated AI-run evaluation suitable as additional evaluation, alongside all required R7 metrics?
4. Are our proposed evidence-validation, privacy and synthetic-data controls appropriate for the scope of this academic prototype?
