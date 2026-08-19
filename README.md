# Intelligent Ticket Triage Pipeline

A Python-based RAG-powered ticket triage pipeline that analyzes customer support tickets and produces a structured triage output.

The pipeline combines semantic retrieval, product-aware knowledge-base filtering, LLM-based classification, and structured output generation to determine the affected product, issue category, urgency, relevant knowledge-base information, recommended support team, and a customer-facing first response.

> **Learning Project:** The current implementation is intentionally structured as a step-by-step pipeline. Each stage can be executed independently to make the RAG workflow easier to understand and inspect.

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

The final output contains:

- Product area
- Issue category
- Urgency
- Reasoning
- Knowledge-base match
- Recommended response team
- Draft first response

---

## Requirements

### Python

Python 3.11+ is recommended.

### Dependencies

The project uses:

- Python
- LangChain
- LangChain Community
- LangChain Core
- LangChain Google GenAI
- Sentence Transformers
- ChromaDB
- Pydantic
- Python Dotenv
- uv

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

The project is currently designed as a learning-oriented pipeline.

Run the following modules **in order**.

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

Runs the complete ticket triage pipeline and produces the structured triage output.

---

# Pipeline Architecture

```mermaid
flowchart TD

    A["Customer Support Ticket<br/>subject + body"]

    A --> B["agent/triage.py<br/>Build Retrieval Query"]

    B --> C["rag/retriever.py<br/>Product-Aware Retrieval"]

    C --> D["Sentence Transformer<br/>all-MiniLM-L6-v2"]

    D --> E[("ChromaDB<br/>db_knowledge_base")]

    E --> F["Semantic Top-K Results"]

    C --> G["Product Mapping<br/>PRODUCT_TO_OWN_DOC"]

    G --> H["Product's Own Documentation<br/>Overview + Core Modules"]

    F --> I["Merge + Deduplicate Context"]

    H --> I

    I --> J["agent/prompts.py<br/>Grounding Rules + Ticket Context"]

    A --> J

    J --> K["Gemini LLM<br/>ChatGoogleGenerativeAI"]

    K --> L["agent/schemas.py<br/>Pydantic TriageOutput"]

    L --> M["Structured Triage Output"]

    M --> N["Product Area"]
    M --> O["Issue Category"]
    M --> P["Urgency P1-P4"]
    M --> Q["Reasoning"]
    M --> R["Knowledge Base Match"]
    M --> S["Recommended Response Team"]
    M --> T["Draft First Response"]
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

| File | Purpose |
|---|---|
| `cloudsync.md` | CloudSync product capabilities, modules and support information |
| `databridge-pro.md` | DataBridge Pro product reference |
| `analyticshub.md` | AnalyticsHub product reference and integrations |
| `workflowengine.md` | WorkflowEngine product reference |
| `securevault.md` | SecureVault product reference |

## Shared Documentation

| File | Purpose |
|---|---|
| `authentication-sso.md` | Authentication and SSO related information |
| `performance-and-integrations.md` | Shared performance and integration troubleshooting |
| `onboarding.md` | Customer onboarding information |
| `billing-and-plans.md` | Billing and plan related information |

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

- Product classification
- Issue classification
- Urgency classification
- Reasoning
- Knowledge-base matching
- Response-team recommendation
- First-response generation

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

### Structured output

Pydantic is used to validate the final LLM response.

### Grounded generation

The LLM is instructed not to invent:

- Product capabilities
- Troubleshooting procedures
- Causes not supported by evidence
- Internal support actions
- Escalations or assignments

---

# Current Scope

The current implementation focuses on the **Intelligent Ticket Triage** pipeline.

The pipeline is currently exposed as a Python function:

```python
triage_ticket(ticket)
```

and can be executed through:

```bash
uv run python -m agent.triage
```

A REST API layer can be added later if required.

---

# Learning Project

This project is intentionally built as a modular learning implementation.

Each stage of the RAG pipeline can be executed independently:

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

This makes it possible to inspect and understand each stage instead of hiding the entire workflow behind a single command.

---

# Tech Stack

- **Python**
- **LangChain**
- **Google Gemini**
- **Sentence Transformers**
- **ChromaDB**
- **Pydantic**
- **uv**
- **RAG (Retrieval-Augmented Generation)**

---

# Future Improvements

- Batch evaluation across the complete ticket dataset
- Automated evaluation harness
- FastAPI endpoint
- Hybrid lexical + semantic retrieval
- Improved retrieval evaluation and metrics
- Automated pipeline execution
