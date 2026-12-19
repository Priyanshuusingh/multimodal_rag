"""
Report generation module for Template Checker.
Generates comprehensive single-submission reports and class-level batch reports.
"""

from typing import List, Dict, Any, Optional
import os
import pandas as pd
from pydantic import BaseModel, Field

from app.checks.base import Issue
from app.scoring import ScoringResult, compute_scores
from app.rules.rule_schema import TemplateRules
from app.parsers.base import ParsedDocument


class SingleSubmissionReport(BaseModel):
    filename: str
    student_name: str
    format: str
    overall_score: float
    category_scores: Dict[str, Any]
    formula_explanation: str
    top_three_fixes: List[str]
    issues_by_category: Dict[str, List[Dict[str, Any]]]
    all_issues: List[Dict[str, Any]]
    skipped_or_approximate_checks: List[str]
    word_count: int
    page_count: int


class BatchClassReport(BaseModel):
    total_submissions: int
    average_score: float
    highest_score: float
    lowest_score: float
    submissions: List[SingleSubmissionReport]
    summary_table: List[Dict[str, Any]]


def infer_student_name(filename: str) -> str:
    """Infer student name from filename (e.g. John_Doe_Assignment.docx -> John Doe)."""
    base = os.path.splitext(os.path.basename(filename))[0]
    # Remove common assignment keywords
    clean = (
        base.replace("submission", "")
        .replace("assignment", "")
        .replace("report", "")
        .replace("lab", "")
        .replace("-", " ")
        .replace("_", " ")
        .strip()
    )
    if clean:
        parts = [p.capitalize() for p in clean.split() if not p.isdigit()]
        if parts:
            return " ".join(parts[:3])
    return base


def generate_submission_report(
    doc: ParsedDocument,
    rules: TemplateRules,
    issues: List[Issue],
    student_name: Optional[str] = None,
) -> SingleSubmissionReport:
    scores = compute_scores(issues, rules)

    # Group issues by category
    grouped_issues: Dict[str, List[Dict[str, Any]]] = {}
    for issue in issues:
        cat = issue.category
        dump = issue.model_dump() if hasattr(issue, "model_dump") else issue.dict()
        grouped_issues.setdefault(cat, []).append(dump)

    # Top three fixes: prioritize error severity first, then highest deduction
    sorted_issues = sorted(
        issues,
        key=lambda i: (
            0 if i.severity == "error" else (1 if i.severity == "warning" else 2),
            -i.deduction,
        ),
    )

    top_three_fixes = []
    for issue in sorted_issues:
        if issue.deduction > 0 and len(top_three_fixes) < 3:
            top_three_fixes.append(
                f"[{issue.category.capitalize()}] At {issue.location}: {issue.message} (Expected: {issue.expected})"
            )

    if not top_three_fixes and not issues:
        top_three_fixes.append("Excellent work! No formatting, structure, or language issues found.")

    # Skipped or approximate checks
    skipped_notes = list(doc.parse_warnings)
    if doc.format == "pdf":
        skipped_notes.append("Font styles and paragraph line spacing were approximated from PDF geometric bounding boxes.")
    elif doc.format == "pptx":
        skipped_notes.append("Document margins are presentation slide boundaries.")

    name = student_name or infer_student_name(doc.filename)

    cat_scores_dump = {}
    for k, v in scores.category_scores.items():
        cat_scores_dump[k] = v.model_dump() if hasattr(v, "model_dump") else v.dict()

    all_issues_dump = [
        (i.model_dump() if hasattr(i, "model_dump") else i.dict()) for i in issues
    ]

    return SingleSubmissionReport(
        filename=doc.filename,
        student_name=name,
        format=doc.format,
        overall_score=scores.overall_score,
        category_scores=cat_scores_dump,
        formula_explanation=scores.formula_explanation,
        top_three_fixes=top_three_fixes,
        issues_by_category=grouped_issues,
        all_issues=all_issues_dump,
        skipped_or_approximate_checks=skipped_notes,
        word_count=doc.word_count,
        page_count=doc.page_count,
    )



def generate_batch_report(reports: List[SingleSubmissionReport]) -> BatchClassReport:
    if not reports:
        return BatchClassReport(
            total_submissions=0,
            average_score=0.0,
            highest_score=0.0,
            lowest_score=0.0,
            submissions=[],
            summary_table=[],
        )

    table_rows = []
    scores_list = []

    for r in reports:
        scores_list.append(r.overall_score)
        cats = r.category_scores
        row = {
            "Student Name": r.student_name,
            "Filename": r.filename,
            "Format": r.format.upper(),
            "Total Score": r.overall_score,
            "Structure": cats.get("structure", {}).get("raw_score", 0.0),
            "Formatting & Align": cats.get("formatting_alignment", {}).get("raw_score", 0.0),
            "Spelling & Grammar": cats.get("spelling_grammar", {}).get("raw_score", 0.0),
            "Similarity": cats.get("content_similarity", {}).get("raw_score", 0.0),
            "Issue Count": len(r.all_issues),
            "Pages": r.page_count,
            "Words": r.word_count,
        }
        table_rows.append(row)

    avg_s = round(sum(scores_list) / len(scores_list), 1)
    high_s = max(scores_list)
    low_s = min(scores_list)

    return BatchClassReport(
        total_submissions=len(reports),
        average_score=avg_s,
        highest_score=high_s,
        lowest_score=low_s,
        submissions=reports,
        summary_table=table_rows,
    )


def batch_report_to_dataframe(batch: BatchClassReport) -> pd.DataFrame:
    return pd.DataFrame(batch.summary_table)
