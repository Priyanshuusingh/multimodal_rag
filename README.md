# 🔮 Multimodal Academic & Document Intelligence Suite

> **Chat with your PDFs (text, charts & diagrams), generate grounded quizzes, and check document compliance against templates — all in one unified app.**

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![LangChain](https://img.shields.io/badge/LangChain-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)
![Groq](https://img.shields.io/badge/Groq-F55036?style=for-the-badge&logoColor=white)
![ChromaDB](https://img.shields.io/badge/ChromaDB-FF6B35?style=for-the-badge&logoColor=white)
![HuggingFace](https://img.shields.io/badge/HuggingFace-FFD21E?style=for-the-badge&logo=huggingface&logoColor=black)

---

## 🚀 Three Integrated Modules (One-Click Sidebar Switcher)

Switch seamlessly between all three tools from the sidebar in `app.py`:

### 1. 🔮 Multimodal PDF RAG (`rag_chain.py`, `ingest.py`, `utils.py`)
- **Extracts text and images simultaneously** from PDFs using PyMuPDF (`fitz`).
- **Summarizes charts, graphs, and diagrams** using Groq Vision (`llama-3.2-11b-vision-preview`) so visuals become semantically searchable.
- **Multi-vector local storage**: Embeds text & image summaries with local HuggingFace `all-MiniLM-L6-v2` into **ChromaDB** (`chroma_db/`), while storing raw text chunks and base64 images in `LocalFileStore` (`docstore/`).
- **Inline visual citations**: Displays the exact source images and page numbers alongside Groq-generated answers (`openai/gpt-oss-120b`).

### 2. 📝 Question Generator & Interactive Quiz (`question_gen.py`)
- **Grounded question generation**: Generates **MCQs**, **Short-Answer**, **Viva-Style**, and **Coding / Worked-Problem** questions directly from your indexed PDFs (all documents or a specific file, with optional topic focus and difficulty level).
- **Interactive quiz & grading**: Deterministic auto-scoring for MCQs and rubric-based AI evaluation for free-text responses.
- **Study bank & export**: View expected answers, grading rubrics, explanations, and source citations, or export to **JSON** and **Markdown**.
- **Attempt history**: Tracks quiz scores and timestamps locally in `quiz_attempts.json`.

### 3. 📋 Template Compliance & Grading Checker (`checker_page.py`, `checker/template-checker/`)
- **Multi-format support**: Compares `.docx`, `.pdf`, and `.pptx` submissions against a reference template.
- **Customizable rules**: Auto-extracts fonts, sizes, margins, line spacing, required sections, tolerances, and grading weights — all editable before checking.
- **6 checking engines**: Structure, formatting, alignment, spelling/grammar (`pyspellchecker`), TF-IDF content similarity (`scikit-learn`), and placeholder detection.
- **Transparent reporting**: Generates class summary tables, CSV exports, top 3 fix recommendations, and itemized per-issue deductions.

---

## 🧠 Architecture

```
Sidebar Switcher (app.py)
 ├── 🔮 RAG Chat            ──▶ rag_chain.py ──▶ ChromaDB + LocalFileStore ──▶ Groq LLM
 ├── 📝 Question Generator  ──▶ question_gen.py ──▶ ChromaDB + LocalFileStore ──▶ Groq LLM
 └── 📋 Template Checker    ──▶ checker_page.py ──▶ checker/template-checker (DOCX/PDF/PPTX)
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Unified Frontend** | Streamlit (dark glassmorphism UI) |
| **Web Frontend (Optional)** | React 19 + Vite + Tailwind CSS (`frontend/`) |
| **REST APIs** | FastAPI + Uvicorn (`api.py`, `checker/template-checker/app/main.py`) |
| **PDF & Doc Parsing** | PyMuPDF (`fitz`), `python-docx`, `pdfplumber`, `python-pptx`, Pillow |
| **Vision & Chat LLMs** | Groq (`llama-3.2-11b-vision-preview`, `openai/gpt-oss-120b`) |
| **Embeddings & Vector DB** | HuggingFace (`all-MiniLM-L6-v2`), ChromaDB, `LocalFileStore` |
| **Checks & NLP** | `pyspellchecker`, `scikit-learn` (TF-IDF), `pandas` |

---

## ⚙️ Setup & Installation

### 1. Clone the repository
```bash
git clone https://github.com/Priyanshuusingh/multimodal_rag.git
cd multimodal_rag
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Set up environment variables
Create a `.env` file in the root directory:
```env
GROQ_API_KEY=your_groq_api_key_here
```
Get a Groq API key at [console.groq.com](https://console.groq.com).

### 4. Run the Unified App
```bash
streamlit run app.py
```

### 5. Optional: FastAPI + React Frontend
```bash
# Terminal 1: Backend API
uvicorn api:app --reload --port 8000

# Terminal 2: React Frontend
cd frontend
npm install
npm run dev
```

### 6. Optional: Run Template Checker Tests
```bash
pytest -v checker/template-checker/tests/test_all.py
```

---

## 📁 Project Structure

```
multimodal_rag/
├── app.py                  # Unified Streamlit entry point & sidebar mode switcher
├── config.py               # Model configuration, chunking & path constants
├── ingest.py               # PDF parsing, image extraction, ChromaDB & LocalFileStore
├── rag_chain.py            # Multimodal retrieval & Groq answer generation
├── utils.py                # Image resizing/base64 & Groq Vision summarization
├── question_gen.py         # Question Generator, interactive quiz, grading & export
├── checker_page.py         # Embedded Template Checker UI for Streamlit
├── api.py                  # FastAPI backend for the React frontend
├── frontend/               # React + Vite + Tailwind CSS web UI
├── checker/                # Template Compliance & Grading Checker project
├── requirements.txt        # Unified Python dependencies
├── PROJECT_OVERVIEW.md     # Detailed technical overview of all 3 modules
└── .env                    # API keys (not committed)
```
