# 📋 Template Checker — Full Project Overview

A tool for teachers and educators to automatically check student documents against a reference template and return a transparent score with detailed per-issue explanations.

---

## 🎯 What It Does

A teacher uploads a **template** once. Students upload their **submissions**. The system:
1. Extracts formatting/structural rules from the template automatically
2. Lets the teacher review and edit the extracted rules
3. Checks every submission against those rules
4. Returns a **score out of 100** with a full issue breakdown

---

## 🗂️ Project Structure

```
/Users/ayushi/Documents/checker/
├── requirements.txt              ← Python dependencies
├── venv/                         ← Python virtual environment
└── template-checker/             ← Main project root
    ├── app/
    │   ├── main.py               ← FastAPI REST API (backend)
    │   ├── cli.py                ← Command-line interface
    │   ├── scoring.py            ← Score calculation engine
    │   ├── report.py             ← Report generation
    │   ├── parsers/
    │   │   ├── docx_parser.py    ← DOCX reader (312 lines)
    │   │   ├── pdf_parser.py     ← PDF reader  (257 lines)
    │   │   └── pptx_parser.py    ← PPTX reader (154 lines)
    │   ├── rules/
    │   │   ├── rule_schema.py    ← Pydantic rule models
    │   │   └── extract_rules.py  ← Auto rule extractor
    │   └── checks/
    │       ├── structure.py      ← Section/order checks (181 lines)
    │       ├── formatting.py     ← Font/size/spacing checks (212 lines)
    │       ├── alignment.py      ← Paragraph alignment checks (69 lines)
    │       ├── language.py       ← Spelling/grammar (146 lines)
    │       ├── similarity.py     ← Content similarity (105 lines)
    │       └── placeholders.py   ← "Lorem ipsum" / placeholder detection (66 lines)
    ├── frontend/
    │   └── app.py                ← Streamlit teacher dashboard (229 lines)
    └── tests/
        ├── test_all.py           ← Full test suite (16 tests, all passing)
        ├── create_sample_files.py← Sample doc generator
        └── samples/
            ├── sample_template.docx / .pdf / .pptx
            ├── good_submission.docx
            ├── bad_submission.docx / .pdf / .pptx
```

**Total:** ~2,736 lines of Python code across 21 source files.

---

## 🧰 Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Backend API** | FastAPI + Uvicorn | REST endpoints for upload, extract rules, check, report |
| **Frontend UI** | Streamlit | Teacher dashboard — upload, edit rules, view scores |
| **CLI** | argparse (Python) | Command-line interface for scripting / batch use |
| **DOCX parsing** | python-docx | Read fonts, styles, paragraphs, sections, TOC, headers/footers |
| **PDF parsing** | PyMuPDF + pdfplumber | Extract text, layout, page dimensions, positions |
| **PPTX parsing** | python-pptx | Read slides, text boxes, font/size from presentations |
| **Data validation** | Pydantic v2 | Rule schema definition and validation |
| **Spell checking** | pyspellchecker | Word-level spell checking (ignores proper nouns, URLs) |
| **Content similarity** | scikit-learn (TF-IDF) | Cosine similarity between submission sections and template |
| **Data processing** | pandas | Batch result tables, CSV/Excel export |
| **Testing** | pytest + httpx | 16 automated tests covering all check categories |

---

## 🔄 How It Works — Full Workflow

```mermaid
flowchart TD
    A["👩‍🏫 Teacher uploads Template\n(.docx / .pdf / .pptx)"] --> B["🔍 Parser reads the file\n(DocxParser / PdfParser / PptxParser)"]
    B --> C["📏 Rule Extractor\nextract_rules.py"]
    C --> D["📋 TemplateRules JSON\n(font, size, spacing, sections, margins...)"]
    D --> E["👩‍🏫 Teacher reviews & edits\nrules in Streamlit UI"]
    E --> F["📂 Student submits document"]
    F --> G["🔍 Parser reads submission"]
    G --> H1["🏗️ Structure Check\nsections, order, page count"]
    G --> H2["🖋️ Formatting Check\nfont, size, line spacing, margins"]
    G --> H3["↔️ Alignment Check\njustify, indent, centered headings"]
    G --> H4["📝 Language Check\nspelling, grammar, custom dictionary"]
    G --> H5["🔗 Similarity Check\nTF-IDF cosine similarity per section"]
    G --> H6["⚠️ Placeholder Check\nLorem ipsum, 'Your Name Here'"]
    H1 & H2 & H3 & H4 & H5 & H6 --> I["📊 Scoring Engine\nscoring.py"]
    I --> J["📄 Report Generator\nreport.py"]
    J --> K["🎯 Final Score + Issue List\n+ Top 3 Fix Recommendations"]
```

---

## 📐 Scoring Formula

Each check category has a **weight** (teacher-adjustable):

| Category | Default Weight | How Scored |
|----------|---------------|------------|
| Structure | **30%** | Missing sections, wrong order, page count violations |
| Formatting + Alignment | **30%** | Font mismatches, wrong sizes, bad alignment, margin errors |
| Spelling & Grammar | **20%** | Misspelled words, grammar errors |
| Content Similarity | **20%** | TF-IDF cosine similarity vs template sections |

**Formula:**
```
Category Score = max(0, 100 − penalties)
Total Score = Σ (category_score × category_weight)
```

**Example output:**
```
Score: 95.1 / 100
Formula: (100.0 × 30%) + (85.0 × 30%) + (100.0 × 20%) + (98.0 × 20%) = 95.1
```

---

## 🔌 API Endpoints (FastAPI — `http://127.0.0.1:8000`)

| Method | Endpoint | What It Does |
|--------|----------|--------------|
| `POST` | `/extract-rules` | Upload template → returns extracted `TemplateRules` JSON |
| `POST` | `/check` | Upload template + submission → returns full issue list + score |
| `POST` | `/batch-check` | Upload template + multiple submissions → returns class-wide table |
| `GET` | `/docs` | Swagger interactive API documentation |

---

## 🖥️ Streamlit UI (`http://localhost:8501`)

| Step | What you see |
|------|-------------|
| **Step 1** | Upload a template file (drag & drop) |
| **Step 2** | View auto-extracted rules (font, size, sections, margins…) |
| **Step 3** | Edit rule weights, tolerances, or add custom required sections |
| **Step 4** | Upload one or many student submissions |
| **Step 5** | See per-submission score, issue table, and top 3 fix suggestions |
| **Step 6** | Download class-wide results as CSV/Excel |

---

## 💻 CLI Usage

```bash
# Extract rules from a template
python app/cli.py extract \
  --template tests/samples/sample_template.docx \
  --output rules.json

# Check a single submission
python app/cli.py check \
  --template tests/samples/sample_template.docx \
  --submission tests/samples/good_submission.docx

# Batch check a folder of submissions
python app/cli.py batch \
  --template tests/samples/sample_template.docx \
  --submissions-dir tests/samples/
```

---

## 📦 Check Modules — What Each Detects

### `structure.py`
- Required sections present (Title Page, Abstract, Introduction, Conclusion, References)
- Sections in correct order
- Page count within min/max range
- Missing TOC, cover page, header/footer

### `formatting.py`
- Font family (e.g. Times New Roman)
- Font size (±0.5 pt tolerance)
- Line spacing (e.g. 1.5× weighted by word count)
- Page margins (±0.2 cm tolerance)
- Bold/italic usage on headings
- Heading levels and sizes

### `alignment.py`
- Body paragraph alignment (justified, left, center, right)
- Heading alignment (centered)
- Caption alignment
- Indentation

### `language.py`
- Misspelled words (ignores proper nouns, URLs, code)
- Leftover placeholder phrases
- Custom teacher dictionary support
- Multi-language detection

### `similarity.py`
- TF-IDF cosine similarity between submission sections and template
- Per-section similarity scores
- Flags sections with very low similarity (possible off-topic content)

### `placeholders.py`
- Detects "Lorem ipsum", "Your Name Here", "Insert text here"
- Flags template boilerplate left in submission

---

## 🧪 Test Suite

```bash
cd /Users/ayushi/Documents/checker/template-checker
/Users/ayushi/Documents/checker/venv/bin/pytest -v
```

**Result: 16 passed ✅**

| Test | Covers |
|------|--------|
| `test_docx_parser` | DOCX file reading |
| `test_rule_extraction` | Auto rule extraction from template |
| `test_structure_check` | Section detection and order |
| `test_formatting_check` | Font/size/spacing validation |
| `test_alignment_check` | Alignment detection |
| `test_language_check` | Spell check |
| `test_similarity_check` | TF-IDF scoring |
| `test_placeholder_check` | Placeholder detection |
| `test_scoring` | Weighted score calculation |
| `test_report_generation` | Report output format |
| `test_api_extract_rules` | FastAPI `/extract-rules` endpoint |
| `test_api_check` | FastAPI `/check` endpoint |
| *(+ 4 more edge-case tests)* | Edge cases across all modules |

---

## 🚀 Currently Running

| Service | URL | Status |
|---------|-----|--------|
| FastAPI backend | http://127.0.0.1:8000/docs | ✅ Running |
| Streamlit UI | http://localhost:8501 | ✅ Running |

> [!TIP]
> Use the **Streamlit UI** at http://localhost:8501 for a no-code experience.
> Use the **API** at http://127.0.0.1:8000/docs for programmatic/automated use.
> Use the **CLI** (`python app/cli.py`) for scripting and batch automation.

---

## ⚠️ Edge Cases Handled

| Situation | How it's handled |
|-----------|-----------------|
| Styles vs direct DOCX formatting | Resolves effective value: run → paragraph → style → document default |
| Mixed fonts in one paragraph | Reports dominant font + lists outliers |
| Scanned / image-only PDF | Reports "not checkable" — does not penalize student |
| Corrupt file in a batch | Flags that file, continues processing the rest |
| Table/header/footer text | Checked separately; not counted as body text |
| Technical text (code, equations, citations) | Excluded from spell check |
| "Title Page" vs "Cover Page" | Normalized in rule extraction — both accepted |
