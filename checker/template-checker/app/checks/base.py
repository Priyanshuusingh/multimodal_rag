"""
Base Issue data structure for Template Checker.
"""

from typing import Optional
from pydantic import BaseModel


class Issue(BaseModel):
    category: str  # structure, formatting, alignment, layout, spelling_grammar, similarity, placeholders
    severity: str  # error, warning, info
    location: str  # e.g., "Paragraph 4", "Section 'Introduction'", "Page 2"
    found: str
    expected: str
    message: str
    deduction: float = 0.0
