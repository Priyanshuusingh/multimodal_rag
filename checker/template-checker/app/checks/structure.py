"""
Structure check module.
Verifies required sections, section order, page count, and structural layout elements.
"""

from typing import List
from app.parsers.base import ParsedDocument
from app.rules.rule_schema import TemplateRules
from app.checks.base import Issue


def check_structure(doc: ParsedDocument, rules: TemplateRules) -> List[Issue]:
    issues: List[Issue] = []

    if doc.is_scanned_or_empty:
        issues.append(
            Issue(
                category="structure",
                severity="error",
                location="Document",
                found="Empty or non-text document",
                expected="Readable structured document",
                message="The document contains no readable text or is scanned.",
                deduction=30.0,
            )
        )
        return issues

    # 1. Page count check
    if rules.length:
        if rules.length.min_pages is not None and doc.page_count < rules.length.min_pages:
            issues.append(
                Issue(
                    category="structure",
                    severity="error",
                    location=f"Document Length (Pages)",
                    found=f"{doc.page_count} pages",
                    expected=f"At least {rules.length.min_pages} pages",
                    message=f"Document is {doc.page_count} page(s) long; template requires at least {rules.length.min_pages} pages.",
                    deduction=10.0,
                )
            )
        elif rules.length.max_pages is not None and doc.page_count > rules.length.max_pages:
            issues.append(
                Issue(
                    category="structure",
                    severity="warning",
                    location=f"Document Length (Pages)",
                    found=f"{doc.page_count} pages",
                    expected=f"At most {rules.length.max_pages} pages",
                    message=f"Document exceeds maximum length: {doc.page_count} pages found, maximum is {rules.length.max_pages}.",
                    deduction=5.0,
                )
            )

        # Word count check if specified
        if rules.length.min_words is not None and doc.word_count < rules.length.min_words:
            issues.append(
                Issue(
                    category="structure",
                    severity="error",
                    location="Document Length (Words)",
                    found=f"{doc.word_count} words",
                    expected=f"At least {rules.length.min_words} words",
                    message=f"Document has {doc.word_count} words, falling short of {rules.length.min_words} minimum.",
                    deduction=10.0,
                )
            )

    # 2. Required sections presence & ordering
    if rules.required_sections:
        # Normalize titles for matching
        doc_section_titles = [s.title.strip() for s in doc.sections]
        doc_section_lower = [t.lower() for t in doc_section_titles]

        # Check for missing required sections
        matched_positions = []
        for req in rules.required_sections:
            req_clean = req.strip()
            req_lower = req_clean.lower()

            found_idx = -1
            for idx, d_title_lower in enumerate(doc_section_lower):
                if (
                    req_lower in d_title_lower
                    or d_title_lower in req_lower
                    or (req_lower == "title page" and ("title" in d_title_lower or "report" in d_title_lower))
                    or (req_lower == "cover page" and "cover" in d_title_lower)
                ):
                    found_idx = idx
                    break


            if found_idx == -1:
                issues.append(
                    Issue(
                        category="structure",
                        severity="error",
                        location=f"Section '{req_clean}'",
                        found="Missing",
                        expected=f"Section titled '{req_clean}'",
                        message=f"Required section '{req_clean}' is missing from the document.",
                        deduction=10.0,
                    )
                )
            else:
                matched_positions.append((req_clean, found_idx))

        # Check section order if order matters
        if rules.section_order_matters and len(matched_positions) > 1:
            for i in range(len(matched_positions) - 1):
                cur_name, cur_pos = matched_positions[i]
                next_name, next_pos = matched_positions[i + 1]
                if cur_pos > next_pos:
                    issues.append(
                        Issue(
                            category="structure",
                            severity="warning",
                            location=f"Section '{next_name}'",
                            found=f"Appears before '{cur_name}'",
                            expected=f"Must appear after '{cur_name}'",
                            message=f"Section '{next_name}' appears before '{cur_name}', violating template sequence.",
                            deduction=5.0,
                        )
                    )

    # 3. Layout elements (TOC, captions, page numbers)
    if rules.elements:
        if rules.elements.toc and not doc.has_toc:
            issues.append(
                Issue(
                    category="structure",
                    severity="error",
                    location="Document Layout",
                    found="No Table of Contents detected",
                    expected="Table of Contents included",
                    message="Template requires a Table of Contents (TOC), but none was found.",
                    deduction=10.0,
                )
            )
        if rules.elements.figure_captions and not doc.figure_captions and any("fig" in p.text.lower() for p in doc.paragraphs):
            issues.append(
                Issue(
                    category="structure",
                    severity="warning",
                    location="Figure Captions",
                    found="No standard figure captions found",
                    expected="Captions starting with 'Figure ...' or 'Fig.'",
                    message="Figures mentioned in text without standard 'Figure' captions.",
                    deduction=5.0,
                )
            )
        if rules.elements.table_captions and doc.tables and not doc.table_captions:
            issues.append(
                Issue(
                    category="structure",
                    severity="warning",
                    location="Table Captions",
                    found=f"{len(doc.tables)} tables without captions",
                    expected="Captions starting with 'Table ...'",
                    message="Tables present in document lack standard 'Table' captions.",
                    deduction=5.0,
                )
            )

    # Page numbers
    if rules.header_footer and rules.header_footer.page_numbers:
        if not doc.has_page_numbers:
            issues.append(
                Issue(
                    category="structure",
                    severity="warning",
                    location="Header/Footer",
                    found="No page numbers detected",
                    expected="Page numbers in header/footer",
                    message="Template requires page numbers, but none were detected.",
                    deduction=5.0,
                )
            )

    return issues
