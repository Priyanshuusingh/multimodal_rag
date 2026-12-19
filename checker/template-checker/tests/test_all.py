"""
Comprehensive test suite for Template Checker.
Tests rule extraction, document parsing, check engines, scoring,
reporting, edge cases, and FastAPI endpoints.
"""

import os
import sys
import pytest
from fastapi.testclient import TestClient

# Add app to path
TESTS_DIR = os.path.dirname(__file__)
ROOT_DIR = os.path.abspath(os.path.join(TESTS_DIR, ".."))
sys.path.insert(0, ROOT_DIR)

from tests.create_sample_files import generate_all_samples
from app.parsers import parse_document
from app.rules import extract_rules_from_document, TemplateRules
from app.checks import run_all_checks
from app.scoring import compute_scores
from app.report import generate_submission_report, generate_batch_report
from app.main import app

SAMPLES_DIR = os.path.join(TESTS_DIR, "samples")


@pytest.fixture(scope="session", autouse=True)
def setup_sample_files():
    generate_all_samples(SAMPLES_DIR)


def test_rule_extraction_from_docx():
    template_path = os.path.join(SAMPLES_DIR, "sample_template.docx")
    parsed_doc = parse_document(template_path, "sample_template.docx")
    rules = extract_rules_from_document(parsed_doc)

    assert rules is not None
    assert rules.body is not None
    assert "times" in rules.body.font.lower()
    assert abs(rules.body.size_pt - 12.0) <= 0.5
    assert rules.body.alignment == "justify"
    assert abs(rules.body.line_spacing - 1.5) <= 0.2

    # Margins
    assert rules.page is not None
    assert abs(rules.page.margins_cm.left - 3.0) <= 0.3
    assert abs(rules.page.margins_cm.top - 2.5) <= 0.3

    # Required sections
    assert "Abstract" in rules.required_sections
    assert "Introduction" in rules.required_sections
    assert "Conclusion" in rules.required_sections
    assert "References" in rules.required_sections

    # Elements
    assert rules.elements.toc is True
    assert rules.header_footer.page_numbers is True


def test_good_submission_compliance():
    template_path = os.path.join(SAMPLES_DIR, "sample_template.docx")
    sub_path = os.path.join(SAMPLES_DIR, "good_submission.docx")

    t_doc = parse_document(template_path, "sample_template.docx")
    rules = extract_rules_from_document(t_doc)

    s_doc = parse_document(sub_path, "good_submission.docx")
    issues = run_all_checks(s_doc, rules)
    report = generate_submission_report(s_doc, rules, issues)

    # High score for good submission
    assert report.overall_score >= 85.0
    # No fatal error issues
    error_issues = [i for i in issues if i.severity == "error"]
    assert len(error_issues) == 0


def test_bad_submission_detects_violations():
    template_path = os.path.join(SAMPLES_DIR, "sample_template.docx")
    sub_path = os.path.join(SAMPLES_DIR, "bad_submission.docx")

    t_doc = parse_document(template_path, "sample_template.docx")
    rules = extract_rules_from_document(t_doc)

    s_doc = parse_document(sub_path, "bad_submission.docx")
    issues = run_all_checks(s_doc, rules)
    report = generate_submission_report(s_doc, rules, issues)

    # Bad submission must receive significantly lower score
    assert report.overall_score < 70.0

    issue_messages = " ".join([i.message.lower() for i in issues])
    issue_found = " ".join([i.found.lower() for i in issues])

    # 1. Font mismatch check (Arial vs Times New Roman)
    assert "arial" in issue_found or "font" in issue_messages

    # 2. Margin mismatch check
    assert any("margin" in i.category or "margin" in i.location.lower() for i in issues)

    # 3. Missing required section ("Methodology")
    missing_sec_issues = [i for i in issues if "methodology" in i.location.lower()]
    assert len(missing_sec_issues) > 0

    # 4. Section order violation
    order_issues = [i for i in issues if "violating template sequence" in i.message.lower() or "appears before" in i.message.lower()]
    assert len(order_issues) > 0

    # 5. Placeholder detected ("Your Name Here")
    placeholder_issues = [i for i in issues if "your name here" in i.message.lower()]
    assert len(placeholder_issues) > 0

    # 6. Typos and repeated words
    lang_issues = [i for i in issues if i.category == "spelling_grammar"]
    assert len(lang_issues) > 0


def test_scoring_weights_and_formula():
    template_path = os.path.join(SAMPLES_DIR, "sample_template.docx")
    sub_path = os.path.join(SAMPLES_DIR, "bad_submission.docx")

    t_doc = parse_document(template_path, "sample_template.docx")
    rules = extract_rules_from_document(t_doc)
    s_doc = parse_document(sub_path, "bad_submission.docx")

    issues = run_all_checks(s_doc, rules)
    scoring = compute_scores(issues, rules)

    assert 0.0 <= scoring.overall_score <= 100.0
    assert "Total Score =" in scoring.formula_explanation
    assert "Structure & Organization" in [c.category_name for c in scoring.category_scores.values()]


def test_pdf_parsing_and_checks():
    pdf_path = os.path.join(SAMPLES_DIR, "sample_template.pdf")
    p_doc = parse_document(pdf_path, "sample_template.pdf")

    assert p_doc.format == "pdf"
    assert p_doc.page_count >= 1
    assert p_doc.word_count > 0
    # PDF parse warning generated
    assert any("PDF" in w for w in p_doc.parse_warnings)


def test_pptx_parsing_and_checks():
    pptx_path = os.path.join(SAMPLES_DIR, "sample_template.pptx")
    p_doc = parse_document(pptx_path, "sample_template.pptx")

    assert p_doc.format == "pptx"
    assert p_doc.page_count >= 1
    assert p_doc.word_count > 0


def test_batch_report_and_csv_generation():
    template_path = os.path.join(SAMPLES_DIR, "sample_template.docx")
    t_doc = parse_document(template_path, "sample_template.docx")
    rules = extract_rules_from_document(t_doc)

    good_doc = parse_document(os.path.join(SAMPLES_DIR, "good_submission.docx"), "good_submission.docx")
    bad_doc = parse_document(os.path.join(SAMPLES_DIR, "bad_submission.docx"), "bad_submission.docx")

    rep1 = generate_submission_report(good_doc, rules, run_all_checks(good_doc, rules))
    rep2 = generate_submission_report(bad_doc, rules, run_all_checks(bad_doc, rules))

    batch = generate_batch_report([rep1, rep2])
    assert batch.total_submissions == 2
    assert batch.highest_score >= batch.lowest_score
    assert len(batch.summary_table) == 2


def test_fastapi_endpoints():
    client = TestClient(app)

    # 1. Health check
    res_root = client.get("/")
    assert res_root.status_code == 200

    # 2. Upload template
    template_path = os.path.join(SAMPLES_DIR, "sample_template.docx")
    with open(template_path, "rb") as f:
        res_tmpl = client.post(
            "/api/template/upload",
            files={"file": ("sample_template.docx", f, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        )
    assert res_tmpl.status_code == 200
    tmpl_data = res_tmpl.json()
    assert "required_sections" in tmpl_data

    # 3. Get rules
    res_rules = client.get("/api/rules")
    assert res_rules.status_code == 200

    # 4. Check single submission
    good_path = os.path.join(SAMPLES_DIR, "good_submission.docx")
    with open(good_path, "rb") as f:
        res_check = client.post(
            "/api/check/single",
            files={"file": ("good_submission.docx", f, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
            data={"student_name": "Alice Smith"},
        )
    assert res_check.status_code == 200
    single_data = res_check.json()
    assert single_data["student_name"] == "Alice Smith"
    assert single_data["overall_score"] >= 80.0

    # 5. Check batch submissions
    bad_path = os.path.join(SAMPLES_DIR, "bad_submission.docx")
    with open(good_path, "rb") as f1, open(bad_path, "rb") as f2:
        res_batch = client.post(
            "/api/check/batch",
            files=[
                ("files", ("good_submission.docx", f1, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")),
                ("files", ("bad_submission.docx", f2, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")),
            ],
        )
    assert res_batch.status_code == 200
    batch_data = res_batch.json()
    assert batch_data["total_submissions"] == 2

    # 6. Export CSV
    res_csv = client.get("/api/export/batch/csv")
    assert res_csv.status_code == 200
    assert "text/csv" in res_csv.headers["content-type"]
    assert "Student Name,Filename,Format" in res_csv.text
