"""
Base data structures and parser interface for Template Checker.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class RunContent(BaseModel):
    text: str
    font: Optional[str] = None
    size_pt: Optional[float] = None
    bold: Optional[bool] = False
    italic: Optional[bool] = False


class ParagraphContent(BaseModel):
    index: int
    text: str
    font: Optional[str] = None
    size_pt: Optional[float] = None
    line_spacing: Optional[float] = None
    alignment: Optional[str] = None  # left, center, right, justify
    bold: Optional[bool] = False
    italic: Optional[bool] = False
    is_heading: bool = False
    heading_level: Optional[int] = None
    heading_title: Optional[str] = None
    page_num: Optional[int] = 1
    runs: List[RunContent] = Field(default_factory=list)
    dominant_font: Optional[str] = None
    dominant_size_pt: Optional[float] = None
    font_outliers: List[str] = Field(default_factory=list)


class TableContent(BaseModel):
    rows_count: int
    cols_count: int
    caption: Optional[str] = None
    text_content: List[str] = Field(default_factory=list)


class SectionContent(BaseModel):
    title: str
    level: int = 1
    start_para_index: int
    paragraphs: List[str] = Field(default_factory=list)
    combined_text: str = ""


class ParsedDocument(BaseModel):
    filename: str
    format: str  # docx, pdf, pptx
    page_count: int = 1
    word_count: int = 0
    margins_cm: Optional[Dict[str, float]] = None
    page_size: Optional[str] = None
    paragraphs: List[ParagraphContent] = Field(default_factory=list)
    headings: List[ParagraphContent] = Field(default_factory=list)
    sections: List[SectionContent] = Field(default_factory=list)
    tables: List[TableContent] = Field(default_factory=list)
    headers: List[str] = Field(default_factory=list)
    footers: List[str] = Field(default_factory=list)
    has_page_numbers: bool = False
    has_toc: bool = False
    figure_captions: List[str] = Field(default_factory=list)
    table_captions: List[str] = Field(default_factory=list)
    is_scanned_or_empty: bool = False
    parse_warnings: List[str] = Field(default_factory=list)
