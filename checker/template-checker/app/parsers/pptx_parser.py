"""
PPTX Parser for Template Checker.
Extracts slides, shapes, text, font formatting, alignments, titles/headings,
and notes from PowerPoint presentations.
"""

from typing import List, Dict, Optional
from collections import Counter
import pptx
from pptx.enum.text import PP_ALIGN

from app.parsers.base import (
    ParsedDocument,
    ParagraphContent,
    RunContent,
    SectionContent,
)

INCH_TO_CM = 2.54


def pptx_alignment_to_str(align_enum) -> str:
    if align_enum == PP_ALIGN.CENTER:
        return "center"
    elif align_enum == PP_ALIGN.RIGHT:
        return "right"
    elif align_enum == PP_ALIGN.JUSTIFY:
        return "justify"
    return "left"


class PptxParser:
    def __init__(self, filepath_or_stream, filename: str = "presentation.pptx"):
        self.prs = pptx.Presentation(filepath_or_stream)
        self.filename = filename

    def parse(self) -> ParsedDocument:
        parsed = ParsedDocument(filename=self.filename, format="pptx")
        parsed.page_count = len(self.prs.slides)

        # Slide dimensions
        width_cm = round(self.prs.slide_width.inches * INCH_TO_CM, 1)
        height_cm = round(self.prs.slide_height.inches * INCH_TO_CM, 1)
        parsed.page_size = f"{width_cm}x{height_cm}cm"

        total_words = 0
        para_idx = 0
        current_section: Optional[SectionContent] = None

        for slide_idx, slide in enumerate(self.prs.slides):
            slide_num = slide_idx + 1

            # Slide title if present
            slide_title = None
            if slide.shapes.title and slide.shapes.title.text.strip():
                slide_title = slide.shapes.title.text.strip()

            for shape in slide.shapes:
                if not shape.has_text_frame:
                    continue

                for p in shape.text_frame.paragraphs:
                    text = p.text.strip()
                    if not text:
                        continue

                    words = len(text.split())
                    total_words += words

                    align_str = pptx_alignment_to_str(p.alignment)
                    line_spacing = round(p.line_spacing, 2) if p.line_spacing else 1.2

                    runs_content: List[RunContent] = []
                    font_counts = Counter()
                    size_counts = Counter()

                    for r in p.runs:
                        rtxt = r.text.strip()
                        if not rtxt:
                            continue
                        rfont = r.font.name or "Calibri"
                        rsize = r.font.size.pt if r.font.size else 18.0
                        rbold = bool(r.font.bold)
                        ritalic = bool(r.font.italic)

                        runs_content.append(
                            RunContent(
                                text=rtxt,
                                font=rfont,
                                size_pt=rsize,
                                bold=rbold,
                                italic=ritalic,
                            )
                        )
                        c_cnt = len(rtxt)
                        font_counts[rfont] += c_cnt
                        size_counts[rsize] += c_cnt

                    dominant_font = font_counts.most_common(1)[0][0] if font_counts else "Calibri"
                    dominant_size = size_counts.most_common(1)[0][0] if size_counts else 18.0

                    is_heading = False
                    heading_level = None

                    # If this shape is slide title or level 0 in title shape
                    if (slide.shapes.title and shape == slide.shapes.title) or text == slide_title:
                        is_heading = True
                        heading_level = 1
                    elif dominant_size >= 24.0:
                        is_heading = True
                        heading_level = 1 if dominant_size >= 32.0 else 2

                    para_obj = ParagraphContent(
                        index=para_idx,
                        text=text,
                        font=dominant_font,
                        size_pt=dominant_size,
                        line_spacing=line_spacing,
                        alignment=align_str,
                        bold=all(r.bold for r in runs_content) if runs_content else False,
                        italic=all(r.italic for r in runs_content) if runs_content else False,
                        is_heading=is_heading,
                        heading_level=heading_level,
                        heading_title=text if is_heading else None,
                        page_num=slide_num,
                        runs=runs_content,
                        dominant_font=dominant_font,
                        dominant_size_pt=dominant_size,
                    )
                    parsed.paragraphs.append(para_obj)

                    if is_heading:
                        parsed.headings.append(para_obj)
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

        parsed.word_count = total_words
        return parsed
