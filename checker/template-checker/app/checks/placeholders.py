"""
Placeholders and Duplicates Check Module.
Flags leftover template text such as 'Your Name Here', 'Lorem ipsum',
and verbatim unedited template instructions.
"""

from typing import List
from app.parsers.base import ParsedDocument
from app.rules.rule_schema import TemplateRules
from app.checks.base import Issue


def check_placeholders(doc: ParsedDocument, rules: TemplateRules) -> List[Issue]:
    issues: List[Issue] = []

    if doc.is_scanned_or_empty:
        return issues

    placeholder_phrases = rules.placeholders or [
        "your name here",
        "lorem ipsum",
        "[insert",
        "<insert",
        "[your name]",
        "author name",
    ]

    for p in doc.paragraphs:
        p_text_lower = p.text.lower()
        for phrase in placeholder_phrases:
            phrase_lower = phrase.lower()
            if phrase_lower in p_text_lower:
                issues.append(
                    Issue(
                        category="placeholders",
                        severity="error",
                        location=f"Paragraph {p.index + 1} (Page {p.page_num})",
                        found=f"Contains placeholder phrase '{phrase}'",
                        expected="Student's own customized text",
                        message=f"Paragraph {p.index + 1} contains leftover template placeholder text: '{phrase}'.",
                        deduction=10.0,
                    )
                )

    # Check for consecutive identical paragraphs (copy-paste glitch)
    for i in range(len(doc.paragraphs) - 1):
        p1 = doc.paragraphs[i]
        p2 = doc.paragraphs[i + 1]
        if (
            len(p1.text.split()) > 8
            and p1.text.strip().lower() == p2.text.strip().lower()
            and not p1.is_heading
        ):
            issues.append(
                Issue(
                    category="placeholders",
                    severity="warning",
                    location=f"Paragraph {p2.index + 1} (Page {p2.page_num})",
                    found="Duplicate paragraph content",
                    expected="Unique section content",
                    message=f"Paragraph {p2.index + 1} is an exact duplicate of Paragraph {p1.index + 1}.",
                    deduction=5.0,
                )
            )

    return issues
