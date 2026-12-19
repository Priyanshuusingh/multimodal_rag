"""
DOCX Parser for Template Checker.
Extracts styles, direct formatting, effective inherited formatting,
margins, headers/footers, captions, tables, and document sections.
"""

import os
from typing import Optional, Dict, Any, List, Tuple
from collections import Counter
import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, Cm
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

from app.parsers.base import (
    ParsedDocument,
    ParagraphContent,
    RunContent,
    TableContent,
    SectionContent,
)


def alignment_to_str(alignment_enum) -> Optional[str]:
    if alignment_enum is None:
        return None
    # WD_ALIGN_PARAGRAPH mapping
    mapping = {
        WD_ALIGN_PARAGRAPH.LEFT: "left",
        WD_ALIGN_PARAGRAPH.CENTER: "center",
        WD_ALIGN_PARAGRAPH.RIGHT: "right",
        WD_ALIGN_PARAGRAPH.JUSTIFY: "justify",
    }
    return mapping.get(alignment_enum, "left")


def get_style_font_and_size(style) -> Tuple[Optional[str], Optional[float], Optional[bool], Optional[bool]]:
    """Traverse style hierarchy to find inherited font name and size."""
    curr = style
    visited = set()
    font_name = None
    size_pt = None
    bold = None
    italic = None

    while curr is not None and curr.name not in visited:
        visited.add(curr.name)
        if hasattr(curr, "font") and curr.font:
            if font_name is None and curr.font.name:
                font_name = curr.font.name
            if size_pt is None and curr.font.size:
                size_pt = curr.font.size.pt
            if bold is None and curr.font.bold is not None:
                bold = curr.font.bold
            if italic is None and curr.font.italic is not None:
                italic = curr.font.italic
        if font_name and size_pt and (bold is not None) and (italic is not None):
            break
        curr = getattr(curr, "base_style", None)

    return font_name, size_pt, bold, italic


class DocxParser:
    def __init__(self, filepath_or_stream, filename: str = "document.docx"):
        self.doc = docx.Document(filepath_or_stream)
        self.filename = filename

    def parse(self) -> ParsedDocument:
        parsed = ParsedDocument(filename=self.filename, format="docx")

        # 1. Page margins and orientation from first section
        if self.doc.sections:
            sec = self.doc.sections[0]
            top_cm = round(sec.top_margin.cm, 2) if sec.top_margin else 2.5
            bottom_cm = round(sec.bottom_margin.cm, 2) if sec.bottom_margin else 2.5
            left_cm = round(sec.left_margin.cm, 2) if sec.left_margin else 2.5
            right_cm = round(sec.right_margin.cm, 2) if sec.right_margin else 2.5
            parsed.margins_cm = {
                "top": top_cm,
                "bottom": bottom_cm,
                "left": left_cm,
                "right": right_cm,
            }

            # Check paper size
            width_cm = round(sec.page_width.cm, 1) if sec.page_width else 21.0
            height_cm = round(sec.page_height.cm, 1) if sec.page_height else 29.7
            if abs(width_cm - 21.0) <= 0.5 and abs(height_cm - 29.7) <= 0.5:
                parsed.page_size = "A4"
            elif abs(width_cm - 21.6) <= 0.5 and abs(height_cm - 27.9) <= 0.5:
                parsed.page_size = "Letter"
            else:
                parsed.page_size = f"{width_cm}x{height_cm}cm"

        # 2. Check headers and footers
        for sec in self.doc.sections:
            # Header
            hdr_text = "\n".join([p.text.strip() for p in sec.header.paragraphs if p.text.strip()])
            if hdr_text:
                parsed.headers.append(hdr_text)
            # Footer
            ftr_text = "\n".join([p.text.strip() for p in sec.footer.paragraphs if p.text.strip()])
            if ftr_text:
                parsed.footers.append(ftr_text)

            # Check for page numbers in footer / header
            for part, text_content in [(sec.footer, ftr_text), (sec.header, hdr_text)]:
                xml_str = part._element.xml
                if (
                    "PAGE" in xml_str
                    or "w:fldSimple" in xml_str
                    or "page" in text_content.lower()
                    or any(token.isdigit() for token in text_content.split())
                ):
                    parsed.has_page_numbers = True


        # Default document style
        normal_font, normal_size, _, _ = (None, None, None, None)
        if "Normal" in self.doc.styles:
            normal_font, normal_size, _, _ = get_style_font_and_size(self.doc.styles["Normal"])
        normal_font = normal_font or "Calibri"
        normal_size = normal_size or 11.0

        # Page count tracking via page break elements
        page_breaks = 0
        total_words = 0

        current_section: Optional[SectionContent] = None
        para_idx = 0

        for p in self.doc.paragraphs:
            text = p.text.strip()
            # Count page breaks in paragraph xml
            p_xml = p._element.xml
            if 'w:type="page"' in p_xml or 'lastRenderedPageBreak' in p_xml:
                page_breaks += 1

            if not text:
                continue

            words = len(text.split())
            total_words += words

            # Check for TOC
            lower_text = text.lower()
            if (
                ("w:fldSimple" in p_xml and "TOC" in p_xml)
                or ("table of contents" in lower_text)
                or (lower_text == "contents")
                or ("toc" in lower_text.split())
            ):
                parsed.has_toc = True


            # Check for captions
            lower_text = text.lower()
            if lower_text.startswith("figure ") or lower_text.startswith("fig.") or lower_text.startswith("fig "):
                parsed.figure_captions.append(text)
            elif lower_text.startswith("table ") or lower_text.startswith("tbl."):
                parsed.table_captions.append(text)

            # Determine paragraph style and inheritance
            p_style = p.style
            s_font, s_size, s_bold, s_italic = get_style_font_and_size(p_style)
            effective_p_font = s_font or normal_font
            effective_p_size = s_size or normal_size

            # Alignment
            p_align = alignment_to_str(p.alignment)
            if not p_align and p_style and hasattr(p_style, "paragraph_format"):
                p_align = alignment_to_str(p_style.paragraph_format.alignment)
            p_align = p_align or "left"

            # Line spacing
            p_line_spacing = None
            if p.paragraph_format.line_spacing is not None:
                p_line_spacing = float(p.paragraph_format.line_spacing)
            elif p_style and hasattr(p_style, "paragraph_format") and p_style.paragraph_format.line_spacing is not None:
                p_line_spacing = float(p_style.paragraph_format.line_spacing)
            if p_line_spacing is None:
                p_line_spacing = 1.15  # standard default

            # Runs analysis: detect effective values and outliers
            runs_content: List[RunContent] = []
            font_counts = Counter()
            size_counts = Counter()

            for r in p.runs:
                r_text = r.text
                if not r_text:
                    continue
                r_font = r.font.name or effective_p_font
                r_size = r.font.size.pt if r.font.size else effective_p_size
                r_bold = r.bold if r.bold is not None else (s_bold if s_bold is not None else False)
                r_italic = r.italic if r.italic is not None else (s_italic if s_italic is not None else False)

                runs_content.append(
                    RunContent(
                        text=r_text,
                        font=r_font,
                        size_pt=r_size,
                        bold=bool(r_bold),
                        italic=bool(r_italic),
                    )
                )
                char_count = len(r_text)
                font_counts[r_font] += char_count
                size_counts[r_size] += char_count

            # Dominant font & size
            dominant_font = font_counts.most_common(1)[0][0] if font_counts else effective_p_font
            dominant_size = size_counts.most_common(1)[0][0] if size_counts else effective_p_size
            outliers = [
                f"'{f}' ({cnt} chars)"
                for f, cnt in font_counts.items()
                if f != dominant_font and cnt > 0
            ]

            # Detect headings
            style_name = p_style.name.lower() if p_style and p_style.name else ""
            is_heading = False
            heading_level = None

            if "heading 1" in style_name:
                is_heading = True
                heading_level = 1
            elif "heading 2" in style_name:
                is_heading = True
                heading_level = 2
            elif "heading 3" in style_name:
                is_heading = True
                heading_level = 3
            elif "title" in style_name:
                is_heading = True
                heading_level = 1
            elif (
                (dominant_size >= effective_p_size + 2.0 or (s_bold and dominant_size >= effective_p_size))
                and len(text.split()) <= 12
                and not text.endswith(".")
            ):
                # Heuristic heading detection for documents formatted without explicit heading styles
                is_heading = True
                heading_level = 1 if dominant_size >= 14 else 2

            para_obj = ParagraphContent(
                index=para_idx,
                text=text,
                font=dominant_font,
                size_pt=dominant_size,
                line_spacing=round(p_line_spacing, 2),
                alignment=p_align,
                bold=bool(s_bold or (runs_content and all(r.bold for r in runs_content))),
                italic=bool(s_italic or (runs_content and all(r.italic for r in runs_content))),
                is_heading=is_heading,
                heading_level=heading_level,
                heading_title=text if is_heading else None,
                page_num=page_breaks + 1,
                runs=runs_content,
                dominant_font=dominant_font,
                dominant_size_pt=dominant_size,
                font_outliers=outliers,
            )

            parsed.paragraphs.append(para_obj)

            if is_heading:
                parsed.headings.append(para_obj)
                # Close previous section and start new section
                if current_section:
                    current_section.combined_text = "\n".join(current_section.paragraphs)
                    parsed.sections.append(current_section)
                current_section = SectionContent(
                    title=text,
                    level=heading_level or 1,
                    start_para_index=para_idx,
                    paragraphs=[],
                )
            else:
                if current_section:
                    current_section.paragraphs.append(text)

            para_idx += 1

        if current_section:
            current_section.combined_text = "\n".join(current_section.paragraphs)
            parsed.sections.append(current_section)

        # Tables (separate from body paragraphs as required)
        for tbl in self.doc.tables:
            tbl_texts = []
            for row in tbl.rows:
                row_str = " | ".join([c.text.strip() for c in row.cells if c.text.strip()])
                if row_str:
                    tbl_texts.append(row_str)
            parsed.tables.append(
                TableContent(
                    rows_count=len(tbl.rows),
                    cols_count=len(tbl.columns) if tbl.rows else 0,
                    text_content=tbl_texts,
                )
            )

        # Page count calculation (breaks + 1, or word count approximation if no explicit breaks)
        # Average academic docx has ~350-450 words per page
        estimated_pages = max(page_breaks + 1, (total_words // 400) + 1 if total_words > 0 else 1)
        parsed.page_count = estimated_pages
        parsed.word_count = total_words

        return parsed
