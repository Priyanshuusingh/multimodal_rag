# 🔮 Unified Multimodal Academic & Document Intelligence Suite — Complete Project Overview

> **Three integrated AI & Document Intelligence tools in one unified application**, switchable in a single click from the sidebar.

This workspace brings together **three complete modules** inside a unified Streamlit interface ([app.py](file:///Users/ayushi/Documents/multimodal_rag/app.py)), alongside REST API and web frontend support:

1. **🔮 Multimodal PDF RAG** — Chat with PDFs containing text, tables, charts, and diagrams with inline visual citations.
2. **📝 Question Generator & Interactive Quiz** — Generate grounded MCQs, Short-Answer, Viva, and Worked-Problem questions from your indexed PDFs, complete with rubrics, deterministic/AI grading, and attempt history.
3. **📋 Template Compliance & Grading Checker** — Compare `.docx`, `.pdf`, and `.pptx` submissions against a reference template and produce transparent, weighted scores with per-issue deductions and fix recommendations.

---

## 🧠 Unified Architecture

```mermaid
flowchart LR
    Sidebar["Sidebar Mode Switcher (app.py)"]
    Sidebar -->|"🔮 RAG Chat"| RAG["Multimodal PDF RAG"]
    Sidebar -->|"📝 Question Generator"| QG["Question Generator & Quiz"]
    Sidebar -->|"📋 Template Checker"| TC["Template Compliance Checker"]

    subgraph SharedStore ["Shared Document Index"]
        PDF["Uploaded PDFs"] --> Ingest["ingest.py + utils.py (PyMuPDF + Groq Vision)"]
        Ingest --> Chroma[("ChromaDB (chroma_db/)")]
        Ingest --> DocStore[("LocalFileStore (docstore/)")]
    end

    RAG -->|"rag_chain.py"| Chroma & DocStore
    QG -->|"question_gen.py"| Chroma & DocStore
    TC -->|"checker_page.py -> checker/template-checker"| Parsers["DOCX / PDF / PPTX Parsers & Checks"]
```

---

## 1️⃣ Project 1: Multimodal PDF RAG

> Chat with your PDF documents — including the **images, charts, tables, and diagrams** inside them.

### What It Does
Traditional RAG pipelines skip images completely. This module extracts both text and embedded figures simultaneously, uses a vision model to make images searchable, and displays the exact source images inline alongside cited answers.

### Pipeline & Key Files
- **Configuration ([config.py](file:///Users/ayushi/Documents/multimodal_rag/config.py))**:
  - `EMBEDDING_MODEL`: `all-MiniLM-L6-v2` (local HuggingFace embeddings)
  - `SUMMARIZER_MODEL`: `llama-3.2-11b-vision-preview` (Groq Vision for image descriptions)
  - `ANSWER_MODEL`: `openai/gpt-oss-120b` (Groq LLM for answer generation)
  - `CHUNK_SIZE`: `1000`, `CHUNK_OVERLAP`: `200`, `RETRIEVAL_TOP_K`: `5`
- **Ingestion ([ingest.py](file:///Users/ayushi/Documents/multimodal_rag/ingest.py) & [utils.py](file:///Users/ayushi/Documents/multimodal_rag/utils.py))**:
  - Extracts text blocks per page using PyMuPDF (`fitz`) and splits them with `RecursiveCharacterTextSplitter`.
  - Extracts embedded raster images, resizes them via Pillow (`resize_image_to_base64`), and generates detailed descriptions via Groq Vision (`describe_image_with_groq`).
  - Uses a multi-vector strategy: stores searchable embeddings in **ChromaDB** (`chroma_db/`) and raw text chunks + base64 images in a custom `LocalFileStore` (`docstore/`), keyed by `doc_id`.
  - Tracks MD5 hashes in `ingested_files.json` to prevent duplicate re-ingestion.
- **Retrieval & Answering ([rag_chain.py](file:///Users/ayushi/Documents/multimodal_rag/rag_chain.py))**:
  - Runs similarity search (`k=6`) against ChromaDB, fetches raw text/images from `docstore/`, builds a grounded prompt citing document names and page numbers, and returns answers with `sources` and `image_refs`.
- **Interfaces**:
  - **Streamlit UI ([app.py](file:///Users/ayushi/Documents/multimodal_rag/app.py))**: Dark glassmorphic UI with document upload/deletion, index clearing, stat cards, chat history, expandable source cards, and inline referenced images.
  - **FastAPI + React ([api.py](file:///Users/ayushi/Documents/multimodal_rag/api.py) & [frontend/](file:///Users/ayushi/Documents/multimodal_rag/frontend))**: REST endpoints (`/api/stats`, `/api/documents`, `/api/upload`, `/api/ask`, `/api/clear`) and a React 19 + Vite + Tailwind CSS frontend shell.

---

## 2️⃣ Project 2: Question Generator & Diagnostic Quiz

> Implemented in [question_gen.py](file:///Users/ayushi/Documents/multimodal_rag/question_gen.py) following the **Diagnostic and quiz generation** specification in [bankSKILL.md](file:///Users/ayushi/Documents/multimodal_rag/bankSKILL.md#L121-L134).

### What It Does
Turns your indexed PDFs into an interactive study and assessment engine. Every generated question is grounded strictly in retrieved document chunks and image descriptions, complete with source citations and grading rubrics.

### Features & Workflow
1. **Grounded Context Retrieval (`_retrieve_context_chunks`)**:
   - Pulls chunks from ChromaDB and `docstore/` across all indexed PDFs or filtered to a single selected document, with an optional topic/focus query.
2. **Flexible Question Generation (`generate_questions`)**:
   - **Question Types**: `MCQ`, `Short-Answer`, `Viva-Style`, and `Coding / Worked-Problem`.
   - **Difficulty Levels**: `Mixed`, `Easy`, `Medium`, or `Hard`.
   - **Count**: Configurable from 2 to 12 questions per batch.
   - **Structured Output**: Each question includes `id`, `type`, `difficulty`, `topic`, `question`, `options` (4 choices for MCQs), `correct_answer`, `rubric`, `explanation`, and `source_citation` (document + page).
3. **Three Interactive Tabs**:
   - **🎯 Interactive Quiz & Grading**:
     - Deterministic auto-scoring for MCQs.
     - Rubric-based AI evaluation (`evaluate_free_text_answer` via Groq) for Short-Answer, Viva, and Worked-Problem responses, returning a 0–100 score, feedback, and the rubric criteria.
   - **📖 Study Bank & Rubrics**:
     - Expandable study cards showing model answers, rubrics, explanations, and source citations.
     - One-click export to **JSON** (`question_bank.json`) and **Markdown** (`question_bank.md`).
   - **🕒 Attempt History**:
     - Persists quiz attempt timestamps, documents, topics, question counts, and overall scores in `quiz_attempts.json`.

---

## 3️⃣ Project 3: Template Compliance & Grading Checker

> Integrated into the main app via [checker_page.py](file:///Users/ayushi/Documents/multimodal_rag/checker_page.py), powered by the [checker/template-checker/](file:///Users/ayushi/Documents/multimodal_rag/checker/template-checker) engine.

### What It Does
Automatically evaluates student or employee document submissions (`.docx`, `.pdf`, `.pptx`) against a reference template, producing a transparent score out of 100 with exact per-issue deductions and plain-language fix recommendations.

### Core Principles
- **Explain Every Deduction**: Every issue reports exact location, found value, expected value, and point penalty.
- **Teacher Has the Final Say**: Extracted rules, tolerances, required sections, custom dictionary, and category weights are all editable before grading.
- **Do Not Penalise What Is Not Specified**: Only checks properties extracted from the template or added by the reviewer.
- **Never Silently Guess**: Uncheckable/scanned elements are surfaced as skipped/approximate notices rather than unfair deductions.

### Architecture & Engines ([checker/template-checker/app/](file:///Users/ayushi/Documents/multimodal_rag/checker/template-checker/app))
- **Parsers (`parsers/`)**:
  - `docx_parser.py` — Resolves run → paragraph → style → document inheritance; excludes tables/headers from body checks.
  - `pdf_parser.py` — PyMuPDF + `pdfplumber` geometry-based layout and font inference.
  - `pptx_parser.py` — `python-pptx` slide, shape, and typography parser.
- **Rule Extraction (`rules/`)**:
  - `rule_schema.py` & `extract_rules.py` — Extracts `TemplateRules` (fonts, sizes, margins, line spacing, required sections, weights, tolerances).
- **6 Checking Engines (`checks/`)**:
  - `structure.py` — Required sections, sequence, page count, TOC, captions.
  - `formatting.py` — Font family, font size, margins, line spacing, heading styles.
  - `alignment.py` — Body alignment, centered headings/captions.
  - `language.py` — `pyspellchecker` spell checking, duplicate words, punctuation spacing, custom dictionary support.
  - `similarity.py` — TF-IDF cosine similarity (`scikit-learn`) and keyword coverage.
  - `placeholders.py` — Detects leftover template placeholders (e.g., `Lorem ipsum`, `Your Name Here`).
- **Scoring & Reporting (`scoring.py`, `report.py`)**:
  - Produces single-submission and batch class reports with class average/high/low metrics, CSV export, top 3 recommended fixes, and itemized issue tables.
- **Additional Interfaces**:
  - Standalone FastAPI backend (`checker/template-checker/app/main.py`), CLI (`checker/template-checker/app/cli.py`), standalone Streamlit app (`checker/template-checker/frontend/app.py`), and Pytest suite (`checker/template-checker/tests/test_all.py`).

---

## 🛠️ Complete Tech Stack

| Layer | Technologies | Used In |
| :--- | :--- | :--- |
| **UI & Dashboards** | Streamlit (`app.py`, `checker_page.py`, `question_gen.py`), React 19 + Vite + Tailwind CSS (`frontend/`) | All 3 Projects |
| **REST APIs** | FastAPI + Uvicorn + Pydantic v2 | `api.py`, `checker/template-checker/app/main.py` |
| **LLM & Vision** | Groq (`llama-3.2-11b-vision-preview`, `openai/gpt-oss-120b`), LangChain (`langchain`, `langchain-groq`) | RAG Chat & Question Generator |
| **Embeddings & Vector DB** | HuggingFace (`sentence-transformers/all-MiniLM-L6-v2`), ChromaDB, custom `LocalFileStore` | RAG Chat & Question Generator |
| **Document Parsing** | PyMuPDF (`fitz`), Pillow (`PIL`), `python-docx`, `pdfplumber`, `python-pptx` | All 3 Projects |
| **NLP, Checks & Data** | `pyspellchecker`, `scikit-learn` (TF-IDF), `pandas` | Template Checker & Quiz History |
| **Testing** | `pytest`, `httpx` | Template Checker |

---

## 📁 Complete Repository Structure

```
multimodal_rag/
├── app.py                        # Unified Streamlit entry point (sidebar switcher for all 3 modes)
├── config.py                     # Groq API key, model names, chunking & storage configuration
├── ingest.py                     # PDF text/image extraction, LocalFileStore, ChromaDB indexing
├── rag_chain.py                  # Multimodal RAG retrieval & Groq prompt generation
├── utils.py                      # Image resizing/base64 & Groq Vision image summarization
├── question_gen.py               # Question Generator, interactive quiz, AI/MCQ grading & export
├── checker_page.py               # Embedded Template Checker UI wrapper for Streamlit
├── api.py                        # FastAPI backend for the Multimodal RAG React frontend
├── requirements.txt              # Unified Python dependencies for all 3 projects
├── .env                          # Environment variables (GROQ_API_KEY)
├── chroma_db/                    # Persisted ChromaDB vector store
├── docstore/                     # Persisted raw text chunks & base64 images
├── extracted_images/             # Extracted PDF images
├── ingested_files.json           # MD5 deduplication cache for indexed PDFs
├── quiz_attempts.json            # Recorded quiz attempt history & scores
├── frontend/                     # React 19 + Vite + Tailwind CSS web frontend
└── checker/                      # Template Compliance & Grading Checker project
    ├── template-checker/
    │   ├── app/
    │   │   ├── main.py           # Standalone FastAPI backend
    │   │   ├── cli.py            # Command-line batch checker
    │   │   ├── parsers/          # DOCX, PDF, PPTX parsers
    │   │   ├── rules/            # Pydantic rule schema & auto-extractor
    │   │   ├── checks/           # Structure, formatting, alignment, language, similarity, placeholders
    │   │   ├── scoring.py        # Weighted scoring engine
    │   │   └── report.py         # Single & batch report generators
    │   ├── frontend/app.py       # Standalone Streamlit dashboard
    │   └── tests/                # Pytest test suite & sample files
    └── venv/                     # Checker Python virtual environment
```

---

## 🚀 Setup & Running Guide

### 1. Environment Variables
Create a `.env` file in the root directory:
```env
GROQ_API_KEY=your_groq_api_key_here
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the Unified App (All 3 Projects in One Place)
```bash
streamlit run app.py
```
Use the sidebar buttons to switch anytime with one click:
- **🔮 RAG Chat** — Upload PDFs and chat with text, tables, and charts
- **📝 Question Generator** — Generate grounded quizzes and grade answers
- **📋 Template Checker** — Check `.docx` / `.pdf` / `.pptx` submissions against a template

### 4. Optional Standalone Modes
- **Multimodal RAG FastAPI + React**:
  ```bash
  uvicorn api:app --reload --port 8000
  cd frontend && npm install && npm run dev
  ```
- **Template Checker Tests**:
  ```bash
  pytest -v checker/template-checker/tests/test_all.py
  ```
- **Template Checker Standalone API / CLI**:
  ```bash
  cd checker/template-checker
  uvicorn app.main:app --reload --port 8000
  python -m app.cli extract-rules --template tests/samples/sample_template.docx
  ```
