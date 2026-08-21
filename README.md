# Intelligent Ticket Triage Pipeline

A Python-based RAG-powered ticket triage pipeline that analyzes customer support tickets and produces a structured triage output.

The pipeline combines semantic retrieval, product-aware knowledge-base filtering, LLM-based classification, and structured output generation to determine the affected product, issue category, urgency, relevant knowledge-base information, recommended support team, and a customer-facing first response.

> **Learning Project:** The implementation is intentionally structured as a modular, step-by-step pipeline. The complete workflow can be executed through a single command, while each individual stage can also be executed independently to make the RAG workflow easier to understand, inspect, and debug.

---

## Project Overview

The pipeline accepts a support ticket containing a subject and body and processes it through the following stages:

1. Load the knowledge base
2. Split documents into structured chunks
3. Generate embeddings
4. Store embeddings in ChromaDB
5. Retrieve relevant knowledge-base context
6. Add guaranteed product-specific context
7. Pass the ticket and retrieved context to the LLM
8. Validate the response using a Pydantic schema
9. Produce the final structured triage output

The project provides a root-level `main.py` entry point that orchestrates the complete workflow automatically.

On the first run, `main.py` checks whether the local ChromaDB vector store exists and contains data. If the knowledge base has not been built yet, it automatically runs the document loading, splitting, embedding, and vector-store creation stages before processing the ticket.

On subsequent runs, the existing vector store is reused instead of rebuilding the knowledge base.

The final output contains:

* Product area
* Issue category
* Urgency
* Reasoning
* Knowledge-base match
* Recommended response team
* Draft first response

---

## Requirements

### Python

Python 3.11+ is recommended.

### Dependencies

The project uses:

* Python
* LangChain
* LangChain Community
* LangChain Core
* LangChain Google GenAI
* Sentence Transformers
* ChromaDB
* Pydantic
* Python Dotenv
* uv

Install `uv` if it is not already installed:

```bash
pip install uv
```

Create the virtual environment and install the dependencies:

```bash
uv venv
```

```bash
uv pip install -r requirements.txt
```

---

## Environment Variables

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key
MODEL=your_model_name
```

The `.env` file is intentionally excluded from Git.

The ChromaDB directory is also excluded from Git because it is generated locally.

---

# Running the Project

The recommended way to run the complete ticket triage pipeline is through the root-level `main.py` entry point.

## Run the Complete Pipeline

Provide a ticket ID directly:

```bash
uv run python -m main TKT-10002
```

This single command automatically handles the complete workflow:

1. Checks whether the ChromaDB vector store already exists and contains data.
2. If the knowledge base is missing or empty, runs the ingestion pipeline:

   * Document loading
   * Document splitting
   * Embedding generation
   * ChromaDB vector-store creation
3. Loads `data/tickets.json`.
4. Finds the requested ticket by ID.
5. Runs the ticket through the triage pipeline.
6. Prints the structured triage output as JSON.

### Interactive Ticket Selection

If no ticket ID is provided, the program prompts for one:

```bash
uv run python -m main
```

For example:

```text
Enter ticket ID: TKT-10002
```

The ticket ID lookup is case-insensitive.

If the ticket ID does not exist in `data/tickets.json`, the program prints an error message and exits.

---

## Knowledge Base Initialization and Idempotency

`main.py` is designed to avoid rebuilding the knowledge base every time the project is executed.

Before running the ingestion pipeline, it checks the ChromaDB collection:

```text
chroma_db/
└── db_knowledge_base
```

The knowledge base is considered ready when the `db_knowledge_base` collection exists and contains data (`collection.count() > 0`).

### First Run

If the ChromaDB vector store does not exist or the collection is empty, `main.py` automatically runs:

```text
document_loader()
        ↓
document_splitter()
        ↓
create_embeddings()
        ↓
create_vector_store()
```

### Subsequent Runs

If the collection already contains data, the ingestion pipeline is skipped.

This means you can repeatedly run:

```bash
uv run python -m main TKT-10002
```

without rebuilding the entire knowledge base from scratch each time.

If `chroma_db/` is deleted or the collection becomes empty, the ingestion process will automatically run again on the next execution.

> `chroma_db/` is generated locally and is not committed to Git.

---

# Running Individual Stages (for Learning / Debugging)

Although `main.py` is the recommended way to run the project end-to-end, each pipeline stage can still be executed independently.

This is intentionally preserved because the project is a learning-oriented implementation. Running each module separately makes it easier to understand what happens at every stage of a RAG pipeline and to inspect or debug individual components.

## 1. Load Knowledge Base

```bash
uv run python -m rag.loader
```

Loads all Markdown knowledge-base documents from:

```text
knowledge_base/
```

---

## 2. Split Knowledge Base

```bash
uv run python -m rag.splitter
```

Splits the Markdown documents using their heading structure and recursively splits large sections into smaller chunks.

---

## 3. Generate Embeddings

```bash
uv run python -m rag.embedder
```

Generates vector embeddings for the knowledge-base chunks using:

```text
all-MiniLM-L6-v2
```

---

## 4. Create ChromaDB Vector Store

```bash
uv run python -m rag.vector_store
```

Creates the local:

```text
chroma_db/
```

directory and stores the document chunks, metadata, and embeddings.

The resulting ChromaDB collection is:

```text
db_knowledge_base
```

> `chroma_db/` is generated locally and is not committed to Git.

---

## 5. Test Retrieval

```bash
uv run python -m rag.retriever
```

Runs a retrieval test using a sample ticket and performs product-aware knowledge-base retrieval.

---

## 6. Run the Triage Pipeline

```bash
uv run python -m agent.triage
```

Runs the ticket triage pipeline directly and produces the structured triage output.

This module-level command is useful when specifically testing or debugging the triage component. For normal end-to-end execution, use:

```bash
uv run python -m main <ticket_id>
```

---

# Pipeline Architecture

```mermaid
flowchart TD

    A["Customer Support Ticket<br/>subject + body"]

    A --> B["main.py<br/>End-to-End Entry Point"]

    B --> C{"ChromaDB<br/>Knowledge Base Exists?"}

    C -->|No / Empty| D["rag/loader.py<br/>Document Loading"]
    D --> E["rag/splitter.py<br/>Document Splitting"]
    E --> F["rag/embedder.py<br/>Embedding Generation"]
    F --> G["rag/vector_store.py<br/>ChromaDB"]

    C -->|Yes| H["Existing ChromaDB"]

    G --> I["rag/retriever.py<br/>Product-Aware Retrieval"]
    H --> I

    I --> J["Sentence Transformer<br/>all-MiniLM-L6-v2"]

    J --> K[("ChromaDB<br/>db_knowledge_base")]

    K --> L["Semantic Top-K Results"]

    I --> M["Product Mapping<br/>PRODUCT_TO_OWN_DOC"]

    M --> N["Product's Own Documentation<br/>Overview + Core Modules"]

    L --> O["Merge + Deduplicate Context"]

    N --> O

    O --> P["agent/prompts.py<br/>Grounding Rules + Ticket Context"]

    A --> P

    P --> Q["Gemini LLM<br/>ChatGoogleGenerativeAI"]

    Q --> R["agent/schemas.py<br/>Pydantic TriageOutput"]

    R --> S["Structured Triage Output"]

    S --> T["Product Area"]
    S --> U["Issue Category"]
    S --> V["Urgency P1-P4"]
    S --> W["Reasoning"]
    S --> X["Knowledge Base Match"]
    S --> Y["Recommended Response Team"]
    S --> Z["Draft First Response"]
```

---

# RAG Pipeline

The knowledge-base portion of the system follows this flow:

```mermaid
flowchart LR

    A["knowledge_base/*.md"]
    --> B["rag/loader.py<br/>Document Loading"]

    B --> C["rag/splitter.py<br/>Markdown Header Splitting"]

    C --> D["Recursive Character Splitting"]

    D --> E["rag/embedder.py<br/>all-MiniLM-L6-v2"]

    E --> F["rag/vector_store.py<br/>ChromaDB"]

    F --> G["rag/retriever.py<br/>Product-Aware Retrieval"]

    G --> H["Retrieved Knowledge Context"]

    H --> I["agent/triage.py"]

    I --> J["Gemini LLM"]

    J --> K["Structured TriageOutput"]
```

---

# Knowledge Base

The knowledge base contains product-specific documentation and shared support documentation.

## Product Documentation

| File                | Purpose                                                         |
| ------------------- | --------------------------------------------------------------- |
| `cloudsync.md`      | CloudSync product capabilities, modules and support information |
| `databridge-pro.md` | DataBridge Pro product reference                                |
| `analyticshub.md`   | AnalyticsHub product reference and integrations                 |
| `workflowengine.md` | WorkflowEngine product reference                                |
| `securevault.md`    | SecureVault product reference                                   |

## Shared Documentation

| File                              | Purpose                                            |
| --------------------------------- | -------------------------------------------------- |
| `authentication-sso.md`           | Authentication and SSO related information         |
| `performance-and-integrations.md` | Shared performance and integration troubleshooting |
| `onboarding.md`                   | Customer onboarding information                    |
| `billing-and-plans.md`            | Billing and plan related information               |

The knowledge base is used exclusively as the retrieval source for the RAG pipeline.

---

# How It Works

## 1. Document Loading

`rag/loader.py`

Loads all `.md` files from the `knowledge_base/` directory using LangChain's document loaders.

---

## 2. Document Splitting

`rag/splitter.py`

Documents are first split using Markdown headings:

```text
#
##
###
```

Large sections are then further split using `RecursiveCharacterTextSplitter`.

Each chunk also stores metadata such as:

```text
source
heading_path
```

The `heading_path` preserves the document hierarchy and helps maintain the context of each retrieved chunk.

---

## 3. Embeddings

`rag/embedder.py`

The project uses:

```text
all-MiniLM-L6-v2
```

from Sentence Transformers to convert each knowledge-base chunk into a vector representation.

---

## 4. Vector Store

`rag/vector_store.py`

The generated embeddings and their corresponding document chunks are stored in a persistent ChromaDB collection:

```text
db_knowledge_base
```

The collection is stored locally inside:

```text
chroma_db/
```

The root-level `main.py` checks this collection before starting the ingestion pipeline so that an already-built knowledge base can be reused.

---

## 5. Product-Aware Retrieval

`rag/retriever.py`

The retriever does not blindly search the entire knowledge base.

When a ticket contains a product, retrieval is restricted to:

```text
Product-specific documentation
+
Shared troubleshooting documentation
```

Semantic similarity is then used to retrieve the most relevant chunks.

This helps prevent unrelated product documentation from being retrieved simply because it contains similar keywords.

---

## 6. Guaranteed Product Context

Semantic search can sometimes fail to retrieve information that is important for validating whether a product actually supports a capability.

To address this, the pipeline separately retrieves the product's:

```text
Overview
Core Modules
```

These sections are included in the LLM context regardless of their semantic ranking.

The resulting context therefore contains:

```text
Product-specific reference context
+
Semantic retrieval results
```

The contexts are merged and deduplicated before being passed to the LLM.

---

## 7. LLM Triage

`agent/triage.py`

The ticket and retrieved knowledge-base context are passed to the Gemini model.

The LLM performs:

* Product classification
* Issue classification
* Urgency classification
* Reasoning
* Knowledge-base matching
* Response-team recommendation
* First-response generation

The model is instructed to remain grounded in the ticket and retrieved knowledge-base content.

---

## 8. Structured Output

`agent/schemas.py`

The LLM response is validated using the `TriageOutput` Pydantic schema.

The final output contains:

```text
product_area
issue_category
urgency
reasoning
knowledge_base_match
recommended_response_team
draft_first_response
```

This prevents the pipeline from relying on unrestricted free-form model output.

---

# Project Structure

```text
intelligent-ticket-triage-pipeline/
│
├── agent/
│   ├── __init__.py
│   ├── prompts.py
│   ├── schemas.py
│   └── triage.py
│
├── rag/
│   ├── __init__.py
│   ├── loader.py
│   ├── splitter.py
│   ├── embedder.py
│   ├── vector_store.py
│   └── retriever.py
│
├── knowledge_base/
│   ├── cloudsync.md
│   ├── databridge-pro.md
│   ├── analyticshub.md
│   ├── workflowengine.md
│   ├── securevault.md
│   ├── authentication-sso.md
│   ├── performance-and-integrations.md
│   ├── onboarding.md
│   └── billing-and-plans.md
│
├── data/
│   └── tickets.json
│
├── .env
├── .gitignore
├── main.py
├── README.md
├── requirements.txt
└── pyproject.toml
```

> `.env` and `chroma_db/` are local resources and should not be committed to Git.

---

# Key Design Decisions

### Product filtering

Retrieval is restricted to the ticket's product documentation and shared troubleshooting documents to reduce cross-product retrieval errors.

### Guaranteed product context

The product's Overview and Core Modules sections are explicitly included in the retrieval context to help validate product capabilities.

### Persistent knowledge base

The ChromaDB vector store is persisted locally so that the knowledge base does not need to be rebuilt for every ticket.

`main.py` checks whether the `db_knowledge_base` collection contains data before deciding whether ingestion is required.

### Structured output

Pydantic is used to validate the final LLM response.

### Grounded generation

The LLM is instructed not to invent:

* Product capabilities
* Troubleshooting procedures
* Causes not supported by evidence
* Internal support actions
* Escalations or assignments

---

# Current Scope

The current implementation focuses on the **Intelligent Ticket Triage** pipeline.

The primary entry point is:

```bash
uv run python -m main <ticket_id>
```

The `main.py` entry point orchestrates the complete workflow, including knowledge-base initialization when required, ticket lookup, retrieval, and triage.

The underlying triage functionality is also exposed as a Python function:

```python
triage_ticket(ticket)
```

Individual RAG and triage modules can still be executed independently for learning, testing, and debugging.

A REST API layer can be added later if required.

---

# Learning Project

This project is intentionally built as a modular learning implementation.

The complete pipeline can be executed through:

```bash
uv run python -m main TKT-10002
```

At the same time, each stage remains independently executable so that the RAG workflow can be studied and inspected:

```text
loader
   ↓
splitter
   ↓
embedder
   ↓
vector_store
   ↓
retriever
   ↓
triage
```

This separation makes it possible to understand what happens at each stage instead of hiding the entire RAG workflow behind a single implementation.

For normal end-to-end execution, however, `main.py` is the recommended entry point.

---

# Tech Stack

* **Python**
* **LangChain**
* **Google Gemini**
* **Sentence Transformers**
* **ChromaDB**
* **Pydantic**
* **uv**
* **RAG (Retrieval-Augmented Generation)**

---

# Future Improvements

* Batch evaluation across the complete ticket dataset
* Automated evaluation harness
* FastAPI endpoint
* Hybrid lexical + semantic retrieval
* Improved retrieval evaluation and metrics
* Automated knowledge-base refresh when source documents change
* Improved ticket-level evaluation and observability
