# Template Checker (Compliance & Grading System)

An automated document compliance, formatting, structure, and typo grading system built according to the `template-checker` specification.

Compares student or employee submissions (`.docx`, `.pdf`, `.pptx`) against a reference template and produces a transparent, weighted score with detailed per-issue deductions and plain-language fixes.

---

## Architecture Overview

```
template-checker/
├── app/
│   ├── main.py            # FastAPI backend: template upload, rule customization, batch checking
│   ├── cli.py             # CLI interface for command-line batch verification
│   ├── parsers/           # Document parsers for DOCX, PDF, PPTX
│   │   ├── base.py
│   │   ├── docx_parser.py # Effective style inheritance & run-level formatting
│   │   ├── pdf_parser.py  # PyMuPDF geometry-based layout & font inference
│   │   └── pptx_parser.py # python-pptx slide, shape & typography parser
│   ├── rules/             # Rule schema & automatic template rule extraction
│   │   ├── rule_schema.py
│   │   └── extract_rules.py
│   ├── checks/            # Independent checking engines
│   │   ├── base.py
│   │   ├── structure.py   # Required sections, sequence, page count, TOC, captions
│   │   ├── formatting.py  # Font family, font size, margins, line spacing, heading styles
│   │   ├── alignment.py   # Body paragraph alignment, centered headings/captions
│   │   ├── language.py    # pyspellchecker, duplicate words, punctuation spacing
│   │   ├── similarity.py  # TF-IDF cosine similarity & concept keyword coverage
│   │   └── placeholders.py# Template placeholders ('Your Name Here', 'Lorem ipsum')
│   ├── scoring.py         # Category deductions, weighted grading & formula transparency
│   └── report.py          # Single submission reports & class-level batch summaries
├── frontend/
│   └── app.py             # Streamlit Teacher Dashboard (interactive rule tuning & inspection)
├── tests/
│   ├── create_sample_files.py # Generators for sample templates & test submissions
│   ├── test_all.py        # Pytest test suite (100% passing)
│   └── samples/           # Sample DOCX, PDF, and PPTX test files
└── requirements.txt
```

---

## Core Principles Implemented

1. **Explain Every Deduction**: Every issue details exact location (`Paragraph 4 (Page 1)`), found value, expected value, and the deduction penalty.
2. **Teacher Has the Final Say**: Rules, section requirements, tolerances, and category weights are extracted automatically and fully customizable.
3. **Do Not Penalise What Is Not Specified**: Submissions are only evaluated against extracted template properties or teacher additions.
4. **Never Silently Guess**: Non-digital/scanned PDFs or uncheckable elements are flagged as "approximate / not checkable" without unfair deductions.
5. **Robust Parsing & Style Inheritance**: Resolves run -> paragraph -> style -> document defaults before comparing. Excludes tables and headers from body text.

---

## Quick Start

### 1. Activate Environment

```bash
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Run Test Suite

```bash
pytest -v template-checker/tests/test_all.py
```

### 3. Launch the Teacher Dashboard (Streamlit)

```bash
streamlit run frontend/app.py
```
*Features:*
- Upload reference template (`.docx`, `.pdf`, `.pptx`).
- Interactive sliders for grading weights (`Structure`, `Formatting`, `Spelling & Grammar`, `Similarity`).
- Edit tolerances (`font_size_pt`, `margin_cm`), required sections, and custom dictionary.
- Bulk upload submissions and view class summary table, score distributions, and export to CSV.
- Detailed student drill-down with score breakdown, top 3 fixes, and itemized issues table.

### 4. Launch FastAPI Backend

```bash
uvicorn app.main:app --reload --port 8000
```
- Interactive API Docs: `http://localhost:8000/docs`
- `POST /api/template/upload`: Upload template & extract rules
- `GET /api/rules` / `PUT /api/rules`: View and customize rules
- `POST /api/check/single`: Check individual submission
- `POST /api/check/batch`: Check batch submissions with class report
- `GET /api/export/batch/csv`: Download class report as CSV

### 5. Run from Command Line (CLI)

```bash
# Extract rules from template
python -m app.cli extract-rules --template tests/samples/sample_template.docx

# Check submissions against template
python -m app.cli check \
  --template tests/samples/sample_template.docx \
  --submissions tests/samples/good_submission.docx tests/samples/bad_submission.docx \
  --output-csv class_results.csv
```
