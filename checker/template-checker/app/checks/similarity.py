"""
Content Similarity and Relevance Check Module.
Compares section content against template guidance text and required keywords
using TF-IDF cosine similarity.
"""

from typing import List
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.parsers.base import ParsedDocument
from app.rules.rule_schema import TemplateRules
from app.checks.base import Issue


def compute_text_similarity(text1: str, text2: str) -> float:
    if not text1.strip() or not text2.strip():
        return 0.0
    try:
        vect = TfidfVectorizer().fit_transform([text1, text2])
        sim_matrix = cosine_similarity(vect[0:1], vect[1:2])
        return float(sim_matrix[0][0])
    except Exception:
        # Fallback to Jaccard word set similarity
        s1 = set(text1.lower().split())
        s2 = set(text2.lower().split())
        if not s1 or not s2:
            return 0.0
        return len(s1 & s2) / len(s1 | s2)


def check_similarity(doc: ParsedDocument, rules: TemplateRules) -> List[Issue]:
    issues: List[Issue] = []

    if doc.is_scanned_or_empty or not rules.sections_guidance:
        return issues

    doc_sections_map = {s.title.strip().lower(): s for s in doc.sections}

    for guidance in rules.sections_guidance:
        g_title_lower = guidance.title.strip().lower()

        # Find matching section in document
        matched_sec = None
        for d_title_lower, sec in doc_sections_map.items():
            if g_title_lower in d_title_lower or d_title_lower in g_title_lower:
                matched_sec = sec
                break

        if not matched_sec:
            continue

        sec_text = matched_sec.combined_text.strip()
        sec_words = sec_text.split()

        # Check min paragraphs/length
        if guidance.min_paragraphs and len(matched_sec.paragraphs) < guidance.min_paragraphs and len(sec_words) < 30:
            issues.append(
                Issue(
                    category="similarity",
                    severity="warning",
                    location=f"Section '{guidance.title}'",
                    found=f"{len(matched_sec.paragraphs)} paragraph(s), {len(sec_words)} words",
                    expected=f"Detailed section with at least {guidance.min_paragraphs} paragraph(s)",
                    message=f"Section '{guidance.title}' appears substantially incomplete ({len(sec_words)} words).",
                    deduction=5.0,
                )
            )

        # Check verbatim copy of template instructions
        if guidance.reference_text and len(guidance.reference_text.split()) > 10:
            sim = compute_text_similarity(sec_text, guidance.reference_text)
            if sim > 0.85:
                issues.append(
                    Issue(
                        category="similarity",
                        severity="error",
                        location=f"Section '{guidance.title}'",
                        found=f"Cosine similarity {sim:.2f} to template prompt",
                        expected="Original student content",
                        message=f"Section '{guidance.title}' is nearly identical to the template's instructional text rather than original student work.",
                        deduction=15.0,
                    )
                )

        # Check expected keywords coverage if specified
        if guidance.expected_content_keywords:
            text_lower = sec_text.lower()
            present_kw = [kw for kw in guidance.expected_content_keywords if kw.lower() in text_lower]
            coverage = len(present_kw) / len(guidance.expected_content_keywords)
            if coverage < 0.2 and len(sec_words) > 20:
                missing_kw = [kw for kw in guidance.expected_content_keywords if kw.lower() not in text_lower]
                issues.append(
                    Issue(
                        category="similarity",
                        severity="info",
                        location=f"Section '{guidance.title}'",
                        found=f"{len(present_kw)}/{len(guidance.expected_content_keywords)} expected topic keywords found",
                        expected=f"Coverage of key concepts (e.g., {', '.join(missing_kw[:3])})",
                        message=f"Section '{guidance.title}' has low coverage of template guidance keywords.",
                        deduction=2.0,
                    )
                )

    return issues
