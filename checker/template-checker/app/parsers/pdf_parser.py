"""
PDF Parser for Template Checker.
Infers structure, approximate formatting, margins, headings, and layout
from PDF documents using PyMuPDF (fitz) or pdfplumber.
"""

from typing import List, Dict, Optional, Tuple
from collections import Counter
import os

from app.parsers.base import (
    ParsedDocument,
    ParagraphContent,
    RunContent,
    SectionContent,
)

PT_TO_CM = 2.54 / 72.0


class PdfParser:
    def __init__(self, filepath_or_stream, filename: str = "document.pdf"):
        self.filepath_or_stream = filepath_or_stream
        self.filename = filename

    def parse(self) -> ParsedDocument:
        parsed = ParsedDocument(filename=self.filename, format="pdf")
        parsed.parse_warnings.append(
            "PDF format detected: formatting, font hierarchy, and margin checks are approximate."
        )

        import fitz  # PyMuPDF

        if isinstance(self.filepath_or_stream, str):
            doc = fitz.open(self.filepath_or_stream)
        else:
            # Bytes or buffer
            data = self.filepath_or_stream.read()
            doc = fitz.open(stream=data, filetype="pdf")

        parsed.page_count = len(doc)
        if parsed.page_count == 0:
            parsed.is_scanned_or_empty = True
            parsed.parse_warnings.append("The PDF has 0 pages.")
            return parsed

        total_words = 0
        all_sizes = Counter()
        all_fonts = Counter()

        # Step 1: First pass to gather overall page sizes, font distribution, and body font
        page_boxes = []
        for page_idx, page in enumerate(doc):
            rect = page.rect
            page_boxes.append(rect)
            blocks = page.get_text("dict")["blocks"]
            for b in blocks:
                if "lines" in b:
                    for line in b["lines"]:
                        for span in line["spans"]:
                            txt = span["text"].strip()
                            if txt:
                                size = round(span["size"], 1)
                                font = span["font"]
                                char_cnt = len(txt)
                                all_sizes[size] += char_cnt
                                all_fonts[font] += char_cnt

        if not all_sizes:
            parsed.is_scanned_or_empty = True
            parsed.parse_warnings.append(
                "No digital text extracted from PDF. Document appears to be scanned or image-only. Formatting checks cannot be performed reliably."
            )
            return parsed

        # Body font & size heuristic
        body_size = all_sizes.most_common(1)[0][0] if all_sizes else 11.0
        body_font = all_fonts.most_common(1)[0][0] if all_fonts else "Helvetica"

        # Approximate page size & margins
        first_page = page_boxes[0]
        w_cm = round(first_page.width * PT_TO_CM, 1)
        h_cm = round(first_page.height * PT_TO_CM, 1)
        if abs(w_cm - 21.0) <= 0.8 and abs(h_cm - 29.7) <= 0.8:
            parsed.page_size = "A4"
        elif abs(w_cm - 21.6) <= 0.8 and abs(h_cm - 27.9) <= 0.8:
            parsed.page_size = "Letter"
        else:
            parsed.page_size = f"{w_cm}x{h_cm}cm"

        # Second pass: Process paragraphs, headers/footers, headings
        para_idx = 0
        current_section: Optional[SectionContent] = None
        min_lefts = []
        min_rights = []
        min_tops = []
        min_bottoms = []

        for page_idx, page in enumerate(doc):
            p_num = page_idx + 1
            p_rect = page.rect
            blocks = page.get_text("dict")["blocks"]

            for b in blocks:
                if "lines" not in b:
                    continue

                bbox = b["bbox"]  # x0, y0, x1, y1
                # Check margins
                min_lefts.append(bbox[0])
                min_rights.append(p_rect.width - bbox[2])
                min_tops.append(bbox[1])
                min_bottoms.append(p_rect.height - bbox[3])

                # Collect paragraph text and spans
                para_spans = []
                para_text_parts = []

                is_top_header = bbox[1] < p_rect.height * 0.08
                is_bottom_footer = bbox[3] > p_rect.height * 0.92

                for line in b["lines"]:
                    line_spans = []
                    for span in line["spans"]:
                        stext = span["text"].strip()
                        if not stext:
                            continue
                        sfont = span["font"]
                        ssize = round(span["size"], 1)
                        sflags = span["flags"]  # bit 4 = bold, bit 1 = italic
                        is_bold = bool(sflags & 2 or sflags & 16 or "bold" in sfont.lower() or "black" in sfont.lower())
                        is_italic = bool(sflags & 1 or "italic" in sfont.lower() or "oblique" in sfont.lower())

                        line_spans.append(
                            RunContent(
                                text=stext,
                                font=sfont,
                                size_pt=ssize,
                                bold=is_bold,
                                italic=is_italic,
                            )
                        )
                        para_text_parts.append(stext)
                    para_spans.extend(line_spans)

                full_p_text = " ".join(para_text_parts).strip()
                if not full_p_text:
                    continue

                # Header/footer detection
                if is_top_header and len(full_p_text.split()) <= 15:
                    parsed.headers.append(full_p_text)
                    continue
                if is_bottom_footer:
                    parsed.footers.append(full_p_text)
                    # Check for page number
                    digits = [s for s in full_p_text.split() if s.isdigit()]
                    if digits or "page" in full_p_text.lower():
                        parsed.has_page_numbers = True
                    continue

                words = len(full_p_text.split())
                total_words += words

                # Paragraph dominant font, size, bold, italic
                p_font_counts = Counter(s.font for s in para_spans)
                p_size_counts = Counter(s.size_pt for s in para_spans)
                dominant_f = p_font_counts.most_common(1)[0][0] if p_font_counts else body_font
                dominant_s = p_size_counts.most_common(1)[0][0] if p_size_counts else body_size
                all_bold = all(s.bold for s in para_spans) if para_spans else False
                all_italic = all(s.italic for s in para_spans) if para_spans else False

                # Alignment estimation based on bbox x0 and width
                center_x = (bbox[0] + bbox[2]) / 2.0
                page_mid = p_rect.width / 2.0
                alignment = "left"
                if abs(center_x - page_mid) < 25.0 and (bbox[2] - bbox[0]) < p_rect.width * 0.7:
                    alignment = "center"
                elif bbox[0] > p_rect.width * 0.5:
                    alignment = "right"

                # Heading detection
                is_heading = False
                heading_level = None
                if (
                    (dominant_s >= body_size + 1.5 or (all_bold and dominant_s >= body_size))
                    and words <= 14
                    and not full_p_text.endswith(".")
                ):
                    is_heading = True
                    heading_level = 1 if dominant_s >= body_size + 3.0 else 2

                # Captions
                low_text = full_p_text.lower()
                if low_text.startswith("figure ") or low_text.startswith("fig."):
                    parsed.figure_captions.append(full_p_text)
                elif low_text.startswith("table ") or low_text.startswith("tbl."):
                    parsed.table_captions.append(full_p_text)
                elif "table of contents" in low_text or low_text == "contents":
                    parsed.has_toc = True

                para_obj = ParagraphContent(
                    index=para_idx,
                    text=full_p_text,
                    font=dominant_f,
                    size_pt=dominant_s,
                    line_spacing=1.2,  # estimated for PDF
                    alignment=alignment,
                    bold=all_bold,
                    italic=all_italic,
                    is_heading=is_heading,
                    heading_level=heading_level,
                    heading_title=full_p_text if is_heading else None,
                    page_num=p_num,
                    runs=para_spans,
                    dominant_font=dominant_f,
                    dominant_size_pt=dominant_s,
                )
                parsed.paragraphs.append(para_obj)

                if is_heading:
                    parsed.headings.append(para_obj)
                    if current_section:
                        current_section.combined_text = "\n".join(current_section.paragraphs)
                        parsed.sections.append(current_section)
                    current_section = SectionContent(
                        title=full_p_text,
                        level=heading_level or 1,
                        start_para_index=para_idx,
                        paragraphs=[],
                    )
                else:
                    if current_section:
                        current_section.paragraphs.append(full_p_text)

                para_idx += 1

        if current_section:
            current_section.combined_text = "\n".join(current_section.paragraphs)
            parsed.sections.append(current_section)

        # Inferred margins (10th percentile to avoid outliers)
        if min_lefts:
            min_lefts.sort()
            min_rights.sort()
            min_tops.sort()
            min_bottoms.sort()
            p10 = max(0, int(len(min_lefts) * 0.1))
            parsed.margins_cm = {
                "left": round(min_lefts[p10] * PT_TO_CM, 2),
                "right": round(min_rights[p10] * PT_TO_CM, 2),
                "top": round(min_tops[p10] * PT_TO_CM, 2),
                "bottom": round(min_bottoms[p10] * PT_TO_CM, 2),
            }

        parsed.word_count = total_words
        return parsed
