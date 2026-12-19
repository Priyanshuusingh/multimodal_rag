"""
Scoring module for Template Checker.
Computes category deductions, weighted overall score, and transparent formula breakdown.
"""

from typing import List, Dict, Any
from pydantic import BaseModel, Field
from app.checks.base import Issue
from app.rules.rule_schema import TemplateRules


class CategoryScore(BaseModel):
    category_key: str
    category_name: str
    weight_pct: float
    raw_score: float
    penalty: float
    weighted_score: float
    issue_count: int


class ScoringResult(BaseModel):
    overall_score: float
    category_scores: Dict[str, CategoryScore]
    formula_explanation: str
    total_deductions: float
    total_issues: int


# Mapping from issue category to scoring bucket
CATEGORY_MAPPING = {
    "structure": "structure",
    "layout": "structure",
    "formatting": "formatting_alignment",
    "alignment": "formatting_alignment",
    "placeholders": "formatting_alignment",
    "spelling_grammar": "spelling_grammar",
    "similarity": "content_similarity",
}


def compute_scores(issues: List[Issue], rules: TemplateRules) -> ScoringResult:
    weights = rules.weights
    category_defs = {
        "structure": {"name": "Structure & Organization", "weight": weights.structure},
        "formatting_alignment": {"name": "Formatting & Alignment", "weight": weights.formatting_alignment},
        "spelling_grammar": {"name": "Spelling & Grammar", "weight": weights.spelling_grammar},
        "content_similarity": {"name": "Content Similarity & Guidance", "weight": weights.content_similarity},
    }

    # Aggregate penalties per bucket
    penalties: Dict[str, float] = {k: 0.0 for k in category_defs}
    counts: Dict[str, int] = {k: 0 for k in category_defs}

    for issue in issues:
        bucket = CATEGORY_MAPPING.get(issue.category, "formatting_alignment")
        penalties[bucket] += issue.deduction
        counts[bucket] += 1

    cat_results: Dict[str, CategoryScore] = {}
    weighted_total = 0.0
    total_deductions = 0.0

    formula_parts = []

    for bucket, meta in category_defs.items():
        w = meta["weight"]
        p = penalties[bucket]
        total_deductions += p
        # Raw score capped at [0, 100]
        raw_score = max(0.0, round(100.0 - p, 1))
        weighted = round(raw_score * (w / 100.0), 2)
        weighted_total += weighted

        cat_results[bucket] = CategoryScore(
            category_key=bucket,
            category_name=meta["name"],
            weight_pct=w,
            raw_score=raw_score,
            penalty=round(p, 1),
            weighted_score=weighted,
            issue_count=counts[bucket],
        )

        formula_parts.append(f"({raw_score} × {w}%)")

    overall_score = round(min(100.0, max(0.0, weighted_total)), 1)
    formula_str = (
        f"Total Score = "
        + " + ".join(formula_parts)
        + f" = {overall_score}/100. "
        + "(Each category score = max(0, 100 - penalties))."
    )

    return ScoringResult(
        overall_score=overall_score,
        category_scores=cat_results,
        formula_explanation=formula_str,
        total_deductions=round(total_deductions, 1),
        total_issues=len(issues),
    )
