"""
Rule Extraction Module for Template Checker.
Extracts rules automatically from a parsed template document.
Follows Principle 3: "Do not penalise what the template does not specify.
Only check properties the template defines or the teacher explicitly adds."
"""

from typing import Optional, List, Dict
from collections import Counter
from app.parsers.base import ParsedDocument
from app.rules.rule_schema import (
    TemplateRules,
    PageRule,
    MarginsCm,
    TextStyleRule,
    HeadingRule,
    HeaderFooterRule,
    ElementsRule,
    LengthRule,
    SectionGuidance,
)


def extract_rules_from_document(doc: ParsedDocument) -> TemplateRules:
    rules = TemplateRules()
    rules.source_template_filename = doc.filename
    rules.source_format = doc.format

    # 1. Page rules
    if doc.margins_cm:
        rules.page = PageRule(
            size=doc.page_size or "A4",
            orientation="portrait",
            margins_cm=MarginsCm(
                top=doc.margins_cm.get("top", 2.5),
                bottom=doc.margins_cm.get("bottom", 2.5),
                left=doc.margins_cm.get("left", 3.0),
                right=doc.margins_cm.get("right", 2.5),
            ),
        )

    # 2. Body text style
    # Filter for body paragraphs (not headings, not captions), weighted by word count
    body_paras = [p for p in doc.paragraphs if not p.is_heading and len(p.text.split()) > 3]
    if body_paras:
        font_counter = Counter()
        size_counter = Counter()
        align_counter = Counter()
        line_spacing_counter = Counter()

        for p in body_paras:
            words_weight = len(p.text.split())
            if p.font:
                font_counter[p.font] += words_weight
            if p.size_pt:
                size_counter[p.size_pt] += words_weight
            if p.alignment:
                align_counter[p.alignment] += words_weight
            if p.line_spacing:
                line_spacing_counter[p.line_spacing] += words_weight

        dom_font = font_counter.most_common(1)[0][0] if font_counter else "Times New Roman"
        dom_size = size_counter.most_common(1)[0][0] if size_counter else 12.0
        dom_align = align_counter.most_common(1)[0][0] if align_counter else "justify"
        dom_spacing = line_spacing_counter.most_common(1)[0][0] if line_spacing_counter else 1.5

        rules.body = TextStyleRule(
            font=dom_font,
            size_pt=dom_size,
            line_spacing=dom_spacing,
            alignment=dom_align,
            bold=False,
            italic=False,
        )


    # 3. Headings rules
    heading_by_level: Dict[int, List] = {}
    for h in doc.headings:
        lvl = h.heading_level or 1
        heading_by_level.setdefault(lvl, []).append(h)

    rules.headings = []
    for lvl in sorted(heading_by_level.keys()):
        h_list = heading_by_level[lvl]
        f_cnt = Counter(h.font for h in h_list if h.font)
        s_cnt = Counter(h.size_pt for h in h_list if h.size_pt)
        a_cnt = Counter(h.alignment for h in h_list if h.alignment)

        h_font = f_cnt.most_common(1)[0][0] if f_cnt else (rules.body.font if rules.body else "Times New Roman")
        h_size = s_cnt.most_common(1)[0][0] if s_cnt else 14.0
        h_align = a_cnt.most_common(1)[0][0] if a_cnt else "center"
        is_bold = any(h.bold for h in h_list)

        rules.headings.append(
            HeadingRule(
                level=lvl,
                font=h_font,
                size_pt=h_size,
                bold=is_bold,
                alignment=h_align,
            )
        )

    # 4. Required sections
    req_sections = []
    for sec in doc.sections:
        clean_title = sec.title.strip()
        # Normalize title page / cover page so student's own title is allowed
        if clean_title.lower().startswith("title page"):
            clean_title = "Title Page"
        elif clean_title.lower().startswith("cover page"):
            clean_title = "Cover Page"

        # Avoid counting duplicate titles
        if clean_title and clean_title not in req_sections:
            req_sections.append(clean_title)


    rules.required_sections = req_sections
    rules.section_order_matters = len(req_sections) > 1

    # 5. Header / Footer rules
    rules.header_footer = HeaderFooterRule(
        page_numbers=doc.has_page_numbers,
        position="bottom-center" if doc.has_page_numbers else None,
        header_text=doc.headers[0] if doc.headers else None,
        footer_text=doc.footers[0] if doc.footers else None,
    )

    # 6. Elements
    rules.elements = ElementsRule(
        toc=doc.has_toc,
        figure_captions=len(doc.figure_captions) > 0,
        table_captions=len(doc.table_captions) > 0,
        cover_page=False,
    )

    # 7. Document length
    min_p = max(1, doc.page_count - 1)
    max_p = doc.page_count + 5
    rules.length = LengthRule(min_pages=min_p, max_pages=max_p)

    # 8. Section guidance & keywords for content similarity
    guidances = []
    non_content_titles = {
        "table of contents",
        "contents",
        "title page",
        "cover page",
        "references",
        "bibliography",
    }
    for sec in doc.sections:
        clean_title = sec.title.strip()
        # Skip non-content structural sections from strict similarity checking
        if clean_title.lower() in non_content_titles or any(nc in clean_title.lower() for nc in ["contents", "title page"]):
            continue

        # Extract keywords (words > 4 chars, not common stop words)
        words = [w.lower().strip(",.:;()\"'") for w in sec.combined_text.split() if len(w) > 4]
        word_freq = Counter(words).most_common(10)
        keywords = [w for w, _ in word_freq]

        guidances.append(
            SectionGuidance(
                title=clean_title,
                expected_content_keywords=keywords,
                reference_text=sec.combined_text[:1000] if sec.combined_text else None,
                min_paragraphs=len(sec.paragraphs),
            )
        )
    rules.sections_guidance = guidances


    return rules
