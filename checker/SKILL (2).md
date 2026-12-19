---
name: template-checker
description: Check student or employee documents against a teacher-supplied template and produce a match score, a typo and grammar report, and a formatting and alignment report. Use this skill whenever the user wants to compare uploaded .docx, .pdf or .pptx files to a template, grade submissions for format compliance, check assignments, reports or lab files for typos, fonts, margins, headings or alignment, build a rule set from a template, or bulk-review a class's submissions, even if they do not say "template checker" explicitly.
---

# Template Checker

Compares submitted documents against a reference template and returns a transparent score with a per-issue explanation. A teacher uploads a template once; then uploads one or many submissions to be checked.

## Core principles

1. **Explain every deduction.** Each issue must state what was found, what was expected, and where (page, paragraph or section). Example: "Paragraph 4 uses Arial 11; template requires Times New Roman 12."
2. **Rules come from the template, but the teacher has the final say.** Extract rules automatically, show them, and let the teacher edit weights, tolerances and required sections before checking.
3. **Do not penalise what the template does not specify.** Only check properties the template defines or the teacher explicitly adds.
4. **Never silently guess.** If a property cannot be read reliably (for example, fonts in a scanned PDF), report it as "not checkable" rather than failing the student.

## Workflow

### Step 1: Identify input formats
- `.docx` (preferred): formatting is read directly from the file structure. Use `python-docx`.
- `.pdf`: text and positions only; formatting is inferred. Use `pdfplumber` or PyMuPDF. Warn the teacher that formatting checks are approximate.
- `.pptx`: use `python-pptx`.
- Scanned or image-only PDFs: run OCR first and disable formatting checks.

Template and submission should normally be the same format. If they differ, convert the template to match (for example, DOCX to PDF) or restrict checks to structure and text.

### Step 2: Extract rules from the template
Produce a rule set (JSON) with these sections. Include only what is found.

```json
{
  "page": {"size": "A4", "margins_cm": {"top": 2.5, "bottom": 2.5, "left": 3.0, "right": 2.5}},
  "body": {"font": "Times New Roman", "size_pt": 12, "line_spacing": 1.5, "alignment": "justify"},
  "headings": [
    {"level": 1, "font": "Times New Roman", "size_pt": 14, "bold": true, "alignment": "center"}
  ],
  "required_sections": ["Title Page", "Abstract", "Introduction", "Conclusion", "References"],
  "section_order_matters": true,
  "header_footer": {"page_numbers": true, "position": "bottom-center"},
  "elements": {"toc": true, "figure_captions": true, "table_captions": true},
  "length": {"min_pages": 8, "max_pages": 15}
}
```

Show this rule set to the teacher for review before use.

### Step 3: Run the checks on each submission
Run each category independently and return a list of issues with severity (`error`, `warning`, `info`), location and message.

| Category | What to verify |
|---|---|
| Structure | Required sections present, correct order, no unexpected missing parts, page count within range |
| Formatting | Font family and size, line spacing, margins, heading styles, bold and italic use |
| Alignment | Paragraph alignment (left, right, centre, justified), indentation, centred titles and captions |
| Layout elements | Header, footer, page numbers, table of contents, captions, cover page |
| Spelling and grammar | LanguageTool or `pyspellchecker`; ignore proper nouns, code and URLs; honour the teacher's custom dictionary |
| Content similarity | Sentence embeddings (`sentence-transformers`) per section against the template's expected content or guidance text |
| Duplicates and placeholders | Leftover template text such as "Your Name Here" or "Lorem ipsum" |

Formatting checks should use a tolerance (for example, font size within 0.5 pt, margins within 0.2 cm) to avoid false alarms.

### Step 4: Score
Use weighted categories. Defaults (teacher-adjustable):

| Category | Weight |
|---|---|
| Structure | 30% |
| Formatting and alignment | 30% |
| Spelling and grammar | 20% |
| Content similarity | 20% |

Per category: `score = 100 - penalty`, where each issue subtracts a points value by severity, capped at zero. Report the category scores and the weighted total. Keep the formula visible in the report so the teacher can justify grades.

### Step 5: Report
For each submission produce:
1. Overall score and category breakdown
2. Issue list grouped by category, each with location, found value, expected value and severity
3. A short plain-language summary of the top three fixes

For a batch, also produce a class table (student, total score, category scores, issue count), sortable and exportable to CSV or Excel.

## Implementation guidance

When asked to build the project, use this layout:

```
template-checker/
├── app/
│   ├── main.py            # FastAPI app: upload template, upload submissions, fetch results
│   ├── parsers/           # docx_parser.py, pdf_parser.py, pptx_parser.py
│   ├── rules/             # extract_rules.py, rule_schema.py
│   ├── checks/            # structure.py, formatting.py, alignment.py, language.py, similarity.py
│   ├── scoring.py
│   └── report.py
├── frontend/              # Streamlit for a first version, React later
├── tests/                 # sample template + good and bad submissions
└── requirements.txt
```

Build order: DOCX rule extraction, then structure and formatting checks with scoring, then language checks, then similarity, then the teacher dashboard with bulk upload, then PDF support.

Suggested libraries: `python-docx`, `pdfplumber`, `PyMuPDF`, `python-pptx`, `language-tool-python`, `pyspellchecker`, `sentence-transformers`, `pandas`, `FastAPI`, `Streamlit`.

## Edge cases

- **Styles vs direct formatting (DOCX):** a paragraph may inherit its font from a style. Resolve the effective value (run, then paragraph, then style, then document defaults) before comparing.
- **Mixed fonts in one paragraph:** report the dominant font and list outliers.
- **Tables, headers and footers:** check them separately; do not count their text as body text.
- **Multiple languages:** detect the language per document and select the matching spell-check dictionary.
- **Technical text:** exclude code blocks, equations and citations from spell checks.
- **Large batches:** process files in a queue and show progress; never fail the batch because one file is corrupt, flag that file and continue.
- **Privacy:** submissions are student work. Store them only for the session or an explicit retention period, and do not send content to external services without the teacher's knowledge.

## Output rules

- Use plain, specific language in issue messages.
- Always include location and expected-versus-found values.
- Keep the report understandable to a student, not just the teacher.
- State clearly which checks were skipped and why.
