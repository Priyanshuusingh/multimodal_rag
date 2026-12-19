"""
Language and Grammar Check Module.
Uses pyspellchecker and rule-based grammar checks.
Ignores proper nouns, citations, code tokens, URLs, and honors custom teacher dictionary.
"""

import re
from typing import List, Set
from spellchecker import SpellChecker

from app.parsers.base import ParsedDocument
from app.rules.rule_schema import TemplateRules
from app.checks.base import Issue

# Regex patterns to ignore
URL_PATTERN = re.compile(r"https?://\S+|www\.\S+")
EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")
CITATION_PATTERN = re.compile(r"\[\d+(?:,\s*\d+)*\]|\([A-Za-z]+(?:\s+et\s+al\.)?,?\s*\d{4}\)")
CODE_OR_MATH_PATTERN = re.compile(r"[<>{}\\\$_\^=\+\*/]{2,}|[a-zA-Z0-9_]+\(\)")
REPEATED_WORD_PATTERN = re.compile(r"\b([a-zA-Z]{2,})\s+\1\b", re.IGNORECASE)
SPACE_BEFORE_PUNCT_PATTERN = re.compile(r"\w+\s+[,;:\.\?!]")


class LanguageChecker:
    def __init__(self, custom_words: List[str] = None):
        self.spell = SpellChecker(language="en")
        if custom_words:
            self.spell.word_frequency.load_words([w.lower().strip() for w in custom_words if w.strip()])

    def clean_text_for_checking(self, text: str) -> str:
        # Strip URLs, citations, emails
        t = URL_PATTERN.sub(" ", text)
        t = EMAIL_PATTERN.sub(" ", t)
        t = CITATION_PATTERN.sub(" ", t)
        t = CODE_OR_MATH_PATTERN.sub(" ", t)
        return t

    def check(self, doc: ParsedDocument, rules: TemplateRules) -> List[Issue]:
        issues: List[Issue] = []

        if doc.is_scanned_or_empty:
            return issues

        # Teacher custom dictionary
        custom_words: Set[str] = set(w.lower().strip() for w in rules.custom_dictionary)
        self.spell.word_frequency.load_words(list(custom_words))

        typo_count = 0
        grammar_count = 0
        max_typo_reports = 15  # cap individual issues to prevent log bloating

        for p in doc.paragraphs:
            raw_text = p.text.strip()
            if not raw_text or len(raw_text.split()) < 2:
                continue

            cleaned_text = self.clean_text_for_checking(raw_text)

            # 1. Grammar Check: Repeated words (e.g. "the the")
            for rep_match in REPEATED_WORD_PATTERN.finditer(cleaned_text):
                repeated_word = rep_match.group(1)
                # Ignore numbers and known repetitions like 'that that'
                if repeated_word.lower() not in ("that", "had"):
                    grammar_count += 1
                    if len(issues) < max_typo_reports:
                        issues.append(
                            Issue(
                                category="spelling_grammar",
                                severity="warning",
                                location=f"Paragraph {p.index + 1} (Page {p.page_num})",
                                found=f"Repeated word '{repeated_word} {repeated_word}'",
                                expected=f"Single '{repeated_word}'",
                                message=f"Grammar issue in Paragraph {p.index + 1}: duplicate consecutive word '{repeated_word}'.",
                                deduction=3.0,
                            )
                        )

            # 2. Grammar Check: Punctuation spacing (e.g. "word , word")
            for punct_match in SPACE_BEFORE_PUNCT_PATTERN.finditer(cleaned_text):
                err_token = punct_match.group(0)
                grammar_count += 1
                if len(issues) < max_typo_reports:
                    issues.append(
                        Issue(
                            category="spelling_grammar",
                            severity="info",
                            location=f"Paragraph {p.index + 1} (Page {p.page_num})",
                            found=f"'{err_token}'",
                            expected="No space before punctuation mark",
                            message=f"Punctuation spacing issue in Paragraph {p.index + 1}: space before punctuation in '{err_token}'.",
                            deduction=1.0,
                        )
                    )

            # 3. Spelling Check
            # Extract alphabetic words
            tokens = re.findall(r"\b[A-Za-z]+(?:'[A-Za-z]+)?\b", cleaned_text)
            for word in tokens:
                # Ignore single letters, uppercase acronyms (e.g., NASA, AI, COVID), capitalized words that could be proper nouns
                if len(word) <= 1:
                    continue
                if word.isupper() and len(word) <= 6:
                    continue
                # If capitalized and not start of sentence, could be proper noun (e.g. London, Einstein)
                if word[0].isupper() and not cleaned_text.startswith(word):
                    # Quick skip if proper noun
                    continue

                low_word = word.lower()
                if low_word in custom_words:
                    continue

                if low_word in self.spell.unknown([low_word]):
                    # Check if candidates exist
                    candidates = self.spell.candidates(low_word)
                    top_suggestion = next(iter(candidates)) if candidates else "Check spelling"

                    typo_count += 1
                    if len(issues) < max_typo_reports:
                        issues.append(
                            Issue(
                                category="spelling_grammar",
                                severity="warning",
                                location=f"Paragraph {p.index + 1} (Page {p.page_num})",
                                found=f"'{word}'",
                                expected=f"Suggestion: '{top_suggestion}'",
                                message=f"Possible typo in Paragraph {p.index + 1}: '{word}' (did you mean '{top_suggestion}'?).",
                                deduction=2.0,
                            )
                        )

        # Summary deduction if many typos
        if typo_count > max_typo_reports:
            issues.append(
                Issue(
                    category="spelling_grammar",
                    severity="error",
                    location="Document-wide Spelling",
                    found=f"{typo_count} total spelling issues detected",
                    expected="Clean, proofread text",
                    message=f"Document contains {typo_count} potential spelling errors. First {max_typo_reports} listed above.",
                    deduction=10.0,
                )
            )

        return issues
