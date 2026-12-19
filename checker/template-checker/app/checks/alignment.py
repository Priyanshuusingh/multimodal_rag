"""
Alignment check module.
Verifies body alignment, heading alignment, and centered elements.
"""

from typing import List
from app.parsers.base import ParsedDocument
from app.rules.rule_schema import TemplateRules
from app.checks.base import Issue


def check_alignment(doc: ParsedDocument, rules: TemplateRules) -> List[Issue]:
    issues: List[Issue] = []

    if doc.is_scanned_or_empty:
        return issues

    # 1. Body Paragraph Alignment
    if rules.body and rules.body.alignment:
        exp_align = rules.body.alignment.lower()
        body_paras = [p for p in doc.paragraphs if not p.is_heading and len(p.text.split()) > 5]

        align_mismatches = []
        for p in body_paras:
            if p.alignment and p.alignment.lower() != exp_align:
                align_mismatches.append((p, p.alignment.lower()))

        # If a significant proportion of body text doesn't match expected alignment
        if align_mismatches:
            sample_p, found_a = align_mismatches[0]
            severity = "warning"
            deduction = 5.0
            issues.append(
                Issue(
                    category="alignment",
                    severity=severity,
                    location=f"Paragraph {sample_p.index + 1} (Page {sample_p.page_num})",
                    found=f"'{found_a}' alignment in {len(align_mismatches)} paragraph(s)",
                    expected=f"'{exp_align}' alignment",
                    message=f"Body paragraph alignment is '{found_a}'; template requires '{exp_align}'. Affects {len(align_mismatches)} paragraph(s).",
                    deduction=deduction,
                )
            )

    # 2. Headings Alignment
    if rules.headings:
        heading_rules_by_lvl = {h.level: h for h in rules.headings if h.alignment}

        for h in doc.headings:
            lvl = h.heading_level or 1
            h_rule = heading_rules_by_lvl.get(lvl)
            if not h_rule or not h_rule.alignment:
                continue

            exp_h_align = h_rule.alignment.lower()
            if h.alignment and h.alignment.lower() != exp_h_align:
                issues.append(
                    Issue(
                        category="alignment",
                        severity="warning",
                        location=f"Heading '{h.text}' (Page {h.page_num})",
                        found=f"'{h.alignment}' alignment",
                        expected=f"'{exp_h_align}' alignment",
                        message=f"Heading '{h.text}' is aligned '{h.alignment}'; template requires '{exp_h_align}'.",
                        deduction=5.0,
                    )
                )

    return issues
