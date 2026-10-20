"""
NyayaGraph Canonicalisation Engine (c14n-v1)

Implements deterministic text normalisation strictly according to Section 9.1 of PRD v3.
Applied in exact sequential order:
1. Unicode NFKC normalisation.
2. Curly quotes to straight quotes; en dash, em dash, minus sign to hyphen-minus.
3. Devanagari digits to ASCII digits.
4. Currency: 'Rs.', 'Rs', 'INR' and '₹' become the token 'inr'.
5. Remove commas between digits (5,00,000 becomes 500000).
6. Collapse every whitespace run (including newlines and non-breaking spaces) to one space; trim.
7. Unicode casefold (lowercase).
"""

import re
import unicodedata

C14N_VERSION = "c14n-v1"

# Devanagari numerals ० to ९ (U+0966 to U+096F)
DEVANAGARI_DIGITS = {
    0x0966: "0",
    0x0967: "1",
    0x0968: "2",
    0x0969: "3",
    0x096A: "4",
    0x096B: "5",
    0x096C: "6",
    0x096D: "7",
    0x096E: "8",
    0x096F: "9",
}

# Quotes and dashes mapping
QUOTE_DASH_TRANSLATION = {
    # Single quotes
    0x2018: "'",  # Left single quotation mark
    0x2019: "'",  # Right single quotation mark
    0x201A: "'",  # Single low-9 quotation mark
    0x201B: "'",  # Single high-reversed-9 quotation mark
    # Double quotes
    0x201C: '"',  # Left double quotation mark
    0x201D: '"',  # Right double quotation mark
    0x201E: '"',  # Double low-9 quotation mark
    0x201F: '"',  # Double high-reversed-9 quotation mark
    # Dashes
    0x2013: "-",  # En dash
    0x2014: "-",  # Em dash
    0x2212: "-",  # Minus sign
}


def canonicalise(text: str) -> str:
    """Normalise input text to canonical representation version c14n-v1."""
    if not text:
        return ""

    # Step 1: Unicode NFKC normalisation
    text = unicodedata.normalize("NFKC", text)

    # Step 2: Curly quotes to straight quotes; en dash, em dash, minus sign to hyphen-minus
    text = text.translate(QUOTE_DASH_TRANSLATION)

    # Step 3: Devanagari digits to ASCII digits
    text = text.translate(DEVANAGARI_DIGITS)

    # Step 4: Currency: "Rs.", "Rs", "INR" and ₹ become the token "inr"
    text = re.sub(r"(?:₹|\brs\.(?=\s|\d|$|\W)|\brs\b|\binr\b)", " inr ", text, flags=re.IGNORECASE)

    # Step 5: Remove commas between digits (e.g. 5,00,000 -> 500000)
    # Repeatedly remove commas surrounded by digits
    text = re.sub(r"(?<=\d),(?=\d)", "", text)

    # Step 6: Collapse every whitespace run (including newlines & NBSP) to one space; trim
    text = re.sub(r"\s+", " ", text).strip()

    # Step 7: Unicode casefold (lowercase)
    text = text.casefold()

    return text
