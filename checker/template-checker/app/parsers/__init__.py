"""
Parser factory and exports.
"""

import os
from typing import Union, BinaryIO
from app.parsers.base import (
    ParsedDocument,
    ParagraphContent,
    RunContent,
    SectionContent,
    TableContent,
)
from app.parsers.docx_parser import DocxParser
from app.parsers.pdf_parser import PdfParser
from app.parsers.pptx_parser import PptxParser


def parse_document(file_source: Union[str, BinaryIO], filename: str) -> ParsedDocument:
    ext = os.path.splitext(filename)[1].lower()
    if ext == ".docx":
        parser = DocxParser(file_source, filename=filename)
        return parser.parse()
    elif ext == ".pdf":
        parser = PdfParser(file_source, filename=filename)
        return parser.parse()
    elif ext in (".pptx", ".ppt"):
        parser = PptxParser(file_source, filename=filename)
        return parser.parse()
    else:
        raise ValueError(f"Unsupported document format: '{ext}'. Supported formats: .docx, .pdf, .pptx")


__all__ = [
    "ParsedDocument",
    "ParagraphContent",
    "RunContent",
    "SectionContent",
    "TableContent",
    "DocxParser",
    "PdfParser",
    "PptxParser",
    "parse_document",
]
