"""
FastAPI Backend for Template Checker.
Endpoints for uploading templates, extracting and editing rules,
and checking single or batch student submissions.
"""

import io
import os
from typing import List, Optional
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd

from app.parsers import parse_document
from app.rules import TemplateRules, extract_rules_from_document
from app.checks import run_all_checks
from app.report import (
    generate_submission_report,
    generate_batch_report,
    SingleSubmissionReport,
    BatchClassReport,
    batch_report_to_dataframe,
)

app = FastAPI(
    title="Template Checker API",
    description="Automated document compliance, formatting, structure, and typo checking against reference templates.",
    version="1.0.0",
)

# Enable CORS for frontend integrations
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory storage for active template and rules
active_template_rules: Optional[TemplateRules] = None
latest_batch_report: Optional[BatchClassReport] = None


@app.get("/")
def root():
    return {
        "service": "Template Checker API",
        "status": "online",
        "has_active_template": active_template_rules is not None,
    }


@app.post("/api/template/upload", response_model=TemplateRules)
async def upload_template(file: UploadFile = File(...)):
    """Upload reference template document (.docx, .pdf, .pptx) and extract rules."""
    global active_template_rules
    contents = await file.read()
    filename = file.filename or "template.docx"

    try:
        buffer = io.BytesIO(contents)
        parsed_doc = parse_document(buffer, filename=filename)
        rules = extract_rules_from_document(parsed_doc)
        active_template_rules = rules
        return rules
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse template: {str(e)}")


@app.get("/api/rules", response_model=TemplateRules)
def get_rules():
    """Get currently active template rules."""
    global active_template_rules
    if active_template_rules is None:
        # Return default empty rules
        return TemplateRules()
    return active_template_rules


@app.put("/api/rules", response_model=TemplateRules)
def update_rules(rules: TemplateRules):
    """Teacher review endpoint: update rules, weights, tolerances, and custom dictionary."""
    global active_template_rules
    active_template_rules = rules
    return active_template_rules


@app.post("/api/check/single", response_model=SingleSubmissionReport)
async def check_single_submission(
    file: UploadFile = File(...),
    student_name: Optional[str] = Form(None),
):
    """Check a single student submission against active template rules."""
    global active_template_rules
    if active_template_rules is None:
        raise HTTPException(
            status_code=400,
            detail="No template loaded. Please upload a template or configure rules first.",
        )

    contents = await file.read()
    filename = file.filename or "submission.docx"

    try:
        buffer = io.BytesIO(contents)
        parsed_doc = parse_document(buffer, filename=filename)
        issues = run_all_checks(parsed_doc, active_template_rules)
        report = generate_submission_report(
            doc=parsed_doc,
            rules=active_template_rules,
            issues=issues,
            student_name=student_name,
        )
        return report
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to check submission: {str(e)}")


@app.post("/api/check/batch", response_model=BatchClassReport)
async def check_batch_submissions(files: List[UploadFile] = File(...)):
    """Check a batch of student submissions and return class summary table and reports."""
    global active_template_rules, latest_batch_report
    if active_template_rules is None:
        raise HTTPException(
            status_code=400,
            detail="No template loaded. Please upload a template or configure rules first.",
        )

    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded.")

    reports: List[SingleSubmissionReport] = []

    for f in files:
        try:
            contents = await f.read()
            fname = f.filename or "submission.docx"
            buffer = io.BytesIO(contents)
            parsed_doc = parse_document(buffer, filename=fname)
            issues = run_all_checks(parsed_doc, active_template_rules)
            rep = generate_submission_report(doc=parsed_doc, rules=active_template_rules, issues=issues)
            reports.append(rep)
        except Exception as e:
            # Honor edge case: never fail batch because one file is corrupt
            error_doc = parse_document(io.BytesIO(b""), filename=f.filename or "corrupted_file.docx")
            error_doc.is_scanned_or_empty = True
            error_doc.parse_warnings.append(f"Failed to parse file: {str(e)}")
            issues = run_all_checks(error_doc, active_template_rules)
            rep = generate_submission_report(doc=error_doc, rules=active_template_rules, issues=issues)
            reports.append(rep)

    batch_report = generate_batch_report(reports)
    latest_batch_report = batch_report
    return batch_report


@app.get("/api/export/batch/csv")
def export_batch_csv():
    """Export the latest batch results to a CSV file."""
    global latest_batch_report
    if latest_batch_report is None or not latest_batch_report.summary_table:
        raise HTTPException(status_code=404, detail="No batch report available to export.")

    df = batch_report_to_dataframe(latest_batch_report)
    csv_bytes = df.to_csv(index=False).encode("utf-8")

    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=class_compliance_report.csv"},
    )
