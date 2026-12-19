"""
Formatting check module.
Verifies font family, font size, line spacing, margins, and heading styles
against template rules with configurable tolerances.
"""

from typing import List, Dict
from app.parsers.base import ParsedDocument
from app.rules.rule_schema import TemplateRules
from app.checks.base import Issue


def fonts_match(f1: str, f2: str) -> bool:
    """Normalize and match font family names."""
    if not f1 or not f2:
        return True
    clean1 = f1.lower().replace(" ", "").replace("-", "")
    clean2 = f2.lower().replace(" ", "").replace("-", "")
    return (
        clean1 == clean2
        or clean1 in clean2
        or clean2 in clean1
        or ("times" in clean1 and "times" in clean2)
        or ("arial" in clean1 and "arial" in clean2)
        or ("calibri" in clean1 and "calibri" in clean2)
    )


def check_formatting(doc: ParsedDocument, rules: TemplateRules) -> List[Issue]:
    issues: List[Issue] = []

    if doc.is_scanned_or_empty:
        issues.append(
            Issue(
                category="formatting",
                severity="info",
                location="Document",
                found="Non-text / scanned document",
                expected="Checkable text formatting",
                message="Formatting check skipped: document is scanned or contains no digital text.",
                deduction=0.0,
            )
        )
        return issues

    tol_size = rules.tolerances.font_size_pt
    tol_margin = rules.tolerances.margin_cm
    tol_spacing = rules.tolerances.line_spacing

    # 1. Page Margins Check
    if rules.page and rules.page.margins_cm and doc.margins_cm:
        expected_m = rules.page.margins_cm
        doc_m = doc.margins_cm

        for side in ["top", "bottom", "left", "right"]:
            exp_val = getattr(expected_m, side)
            found_val = doc_m.get(side)
            if exp_val is not None and found_val is not None:
                diff = abs(found_val - exp_val)
                if diff > tol_margin:
                    severity = "warning" if diff <= 0.6 else "error"
                    deduction = 5.0 if severity == "warning" else 10.0
                    issues.append(
                        Issue(
                            category="formatting",
                            severity=severity,
                            location=f"Page Margins ({side.capitalize()})",
                            found=f"{found_val:.2f} cm",
                            expected=f"{exp_val:.2f} cm (±{tol_margin} cm)",
                            message=f"{side.capitalize()} margin is {found_val:.2f} cm; template requires {exp_val:.2f} cm.",
                            deduction=deduction,
                        )
                    )

    # 2. Body Font, Size, and Line Spacing
    if rules.body:
        expected_font = rules.body.font
        expected_size = rules.body.size_pt
        expected_spacing = rules.body.line_spacing

        body_paras = [p for p in doc.paragraphs if not p.is_heading and len(p.text.split()) > 3]

        font_mismatch_paras = []
        size_mismatch_paras = []
        spacing_mismatch_paras = []

        for p in body_paras:
            # Check font
            if expected_font and p.font and not fonts_match(p.font, expected_font):
                font_mismatch_paras.append((p, p.font))

            # Check size
            if expected_size and p.size_pt:
                if abs(p.size_pt - expected_size) > tol_size:
                    size_mismatch_paras.append((p, p.size_pt))

            # Check line spacing
            if expected_spacing and p.line_spacing and doc.format == "docx":
                if abs(p.line_spacing - expected_spacing) > tol_spacing:
                    spacing_mismatch_paras.append((p, p.line_spacing))

            # Report mixed font outliers in paragraph
            if p.font_outliers:
                issues.append(
                    Issue(
                        category="formatting",
                        severity="info",
                        location=f"Paragraph {p.index + 1} (Page {p.page_num})",
                        found=f"Mixed fonts: {', '.join(p.font_outliers)}",
                        expected=f"Uniform {expected_font or 'body font'}",
                        message=f"Paragraph {p.index + 1} contains mixed fonts ({', '.join(p.font_outliers)}).",
                        deduction=0.0,
                    )
                )

        # Aggregate body font issues (up to 3 specific examples, then group)
        if font_mismatch_paras:
            sample_p, found_f = font_mismatch_paras[0]
            issues.append(
                Issue(
                    category="formatting",
                    severity="error",
                    location=f"Paragraph {sample_p.index + 1} (Page {sample_p.page_num})",
                    found=f"Font '{found_f}' in {len(font_mismatch_paras)} paragraph(s)",
                    expected=f"Font '{expected_font}'",
                    message=f"Body text uses '{found_f}'; template requires '{expected_font}'. Found in {len(font_mismatch_paras)} paragraph(s).",
                    deduction=10.0,
                )
            )

        if size_mismatch_paras:
            sample_p, found_s = size_mismatch_paras[0]
            issues.append(
                Issue(
                    category="formatting",
                    severity="error",
                    location=f"Paragraph {sample_p.index + 1} (Page {sample_p.page_num})",
                    found=f"{found_s} pt in {len(size_mismatch_paras)} paragraph(s)",
                    expected=f"{expected_size} pt (±{tol_size} pt)",
                    message=f"Body font size is {found_s} pt; template requires {expected_size} pt. Found in {len(size_mismatch_paras)} paragraph(s).",
                    deduction=10.0,
                )
            )

        if spacing_mismatch_paras:
            sample_p, found_sp = spacing_mismatch_paras[0]
            issues.append(
                Issue(
                    category="formatting",
                    severity="warning",
                    location=f"Paragraph {sample_p.index + 1} (Page {sample_p.page_num})",
                    found=f"{found_sp}x line spacing in {len(spacing_mismatch_paras)} paragraph(s)",
                    expected=f"{expected_spacing}x line spacing (±{tol_spacing})",
                    message=f"Body line spacing is {found_sp}x; template requires {expected_spacing}x.",
                    deduction=5.0,
                )
            )

    # 3. Headings Formatting
    if rules.headings:
        heading_rules_by_lvl = {h.level: h for h in rules.headings}

        for h in doc.headings:
            lvl = h.heading_level or 1
            h_rule = heading_rules_by_lvl.get(lvl)
            if not h_rule:
                continue

            # Heading font
            if h_rule.font and h.font and not fonts_match(h.font, h_rule.font):
                issues.append(
                    Issue(
                        category="formatting",
                        severity="warning",
                        location=f"Heading '{h.text}' (Page {h.page_num})",
                        found=f"Font '{h.font}'",
                        expected=f"Font '{h_rule.font}'",
                        message=f"Heading '{h.text}' uses '{h.font}'; template requires '{h_rule.font}'.",
                        deduction=5.0,
                    )
                )

            # Heading size
            if h_rule.size_pt and h.size_pt:
                if abs(h.size_pt - h_rule.size_pt) > tol_size:
                    issues.append(
                        Issue(
                            category="formatting",
                            severity="warning",
                            location=f"Heading '{h.text}' (Page {h.page_num})",
                            found=f"{h.size_pt} pt",
                            expected=f"{h_rule.size_pt} pt (±{tol_size} pt)",
                            message=f"Heading '{h.text}' is {h.size_pt} pt; template requires {h_rule.size_pt} pt.",
                            deduction=5.0,
                        )
                    )

            # Heading bold
            if h_rule.bold and not h.bold and doc.format == "docx":
                issues.append(
                    Issue(
                        category="formatting",
                        severity="warning",
                        location=f"Heading '{h.text}' (Page {h.page_num})",
                        found="Not bold",
                        expected="Bold",
                        message=f"Heading '{h.text}' is not bold; template requires bold headings.",
                        deduction=5.0,
                    )
                )

    return issues
