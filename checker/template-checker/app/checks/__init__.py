"""
Checking engines package for Template Checker.
"""

from typing import List
from app.parsers.base import ParsedDocument
from app.rules.rule_schema import TemplateRules
from app.checks.base import Issue
from app.checks.structure import check_structure
from app.checks.formatting import check_formatting
from app.checks.alignment import check_alignment
from app.checks.language import LanguageChecker
from app.checks.placeholders import check_placeholders
from app.checks.similarity import check_similarity


def run_all_checks(doc: ParsedDocument, rules: TemplateRules) -> List[Issue]:
    all_issues: List[Issue] = []

    # 1. Structure
    all_issues.extend(check_structure(doc, rules))

    # 2. Formatting
    all_issues.extend(check_formatting(doc, rules))

    # 3. Alignment
    all_issues.extend(check_alignment(doc, rules))

    # 4. Placeholders & Duplicates
    all_issues.extend(check_placeholders(doc, rules))

    # 5. Language & Grammar
    lang_checker = LanguageChecker(custom_words=rules.custom_dictionary)
    all_issues.extend(lang_checker.check(doc, rules))

    # 6. Similarity
    all_issues.extend(check_similarity(doc, rules))

    return all_issues


__all__ = [
    "Issue",
    "check_structure",
    "check_formatting",
    "check_alignment",
    "check_placeholders",
    "check_similarity",
    "run_all_checks",
]
