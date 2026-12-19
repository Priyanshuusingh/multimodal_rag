"""
Rule schema definitions for Template Checker.
Allows automatic extraction and teacher customization of rules.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class MarginsCm(BaseModel):
    top: Optional[float] = 2.5
    bottom: Optional[float] = 2.5
    left: Optional[float] = 3.0
    right: Optional[float] = 2.5


class PageRule(BaseModel):
    size: Optional[str] = "A4"
    orientation: Optional[str] = "portrait"
    margins_cm: Optional[MarginsCm] = Field(default_factory=MarginsCm)


class TextStyleRule(BaseModel):
    font: Optional[str] = "Times New Roman"
    size_pt: Optional[float] = 12.0
    line_spacing: Optional[float] = 1.5
    alignment: Optional[str] = "justify"  # left, center, right, justify
    bold: Optional[bool] = False
    italic: Optional[bool] = False


class HeadingRule(BaseModel):
    level: int = 1
    font: Optional[str] = "Times New Roman"
    size_pt: Optional[float] = 14.0
    bold: Optional[bool] = True
    italic: Optional[bool] = False
    alignment: Optional[str] = "center"


class HeaderFooterRule(BaseModel):
    page_numbers: Optional[bool] = True
    position: Optional[str] = "bottom-center"
    header_text: Optional[str] = None
    footer_text: Optional[str] = None


class ElementsRule(BaseModel):
    toc: Optional[bool] = False
    figure_captions: Optional[bool] = False
    table_captions: Optional[bool] = False
    cover_page: Optional[bool] = False


class LengthRule(BaseModel):
    min_pages: Optional[int] = None
    max_pages: Optional[int] = None
    min_words: Optional[int] = None
    max_words: Optional[int] = None


class Tolerances(BaseModel):
    font_size_pt: float = 0.5
    margin_cm: float = 0.2
    line_spacing: float = 0.15


class Weights(BaseModel):
    structure: float = 30.0
    formatting_alignment: float = 30.0
    spelling_grammar: float = 20.0
    content_similarity: float = 20.0


class SectionGuidance(BaseModel):
    title: str
    expected_content_keywords: List[str] = Field(default_factory=list)
    reference_text: Optional[str] = None
    min_paragraphs: Optional[int] = None


class TemplateRules(BaseModel):
    page: Optional[PageRule] = Field(default_factory=PageRule)
    body: Optional[TextStyleRule] = Field(default_factory=TextStyleRule)
    headings: List[HeadingRule] = Field(default_factory=list)
    required_sections: List[str] = Field(default_factory=list)
    section_order_matters: bool = True
    header_footer: Optional[HeaderFooterRule] = Field(default_factory=HeaderFooterRule)
    elements: Optional[ElementsRule] = Field(default_factory=ElementsRule)
    length: Optional[LengthRule] = Field(default_factory=LengthRule)
    tolerances: Tolerances = Field(default_factory=Tolerances)
    weights: Weights = Field(default_factory=Weights)
    custom_dictionary: List[str] = Field(default_factory=list)
    placeholders: List[str] = Field(
        default_factory=lambda: [
            "your name here",
            "lorem ipsum",
            "[insert title]",
            "[insert name]",
            "[insert date]",
            "<insert",
            "[your name]",
            "author name",
        ]
    )
    sections_guidance: List[SectionGuidance] = Field(default_factory=list)
    source_template_filename: Optional[str] = None
    source_format: Optional[str] = None
