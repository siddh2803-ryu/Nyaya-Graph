"""
NyayaGraph Word-Level Diff Engine
Implements VER-04 and VIS-02:
Highlights exact word modifications (e.g. ₹5,00,000 to ₹50,000) between expected and found text.
"""

import difflib
from typing import Any, Dict, List, Optional


def compute_word_diff(expected: str, found: str) -> Dict[str, Any]:
    """
    Compute structured word-level diff between expected canonical text and found text.
    Produces list of diff tokens: 'equal', 'removed' (expected), 'added' (found).
    """
    words_expected = expected.split()
    words_found = found.split()

    matcher = difflib.SequenceMatcher(None, words_expected, words_found)
    tokens: List[Dict[str, str]] = []

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            tokens.append({
                "type": "equal",
                "text": " ".join(words_expected[i1:i2]),
            })
        elif tag == "replace":
            tokens.append({
                "type": "removed",
                "text": " ".join(words_expected[i1:i2]),
            })
            tokens.append({
                "type": "added",
                "text": " ".join(words_found[j1:j2]),
            })
        elif tag == "delete":
            tokens.append({
                "type": "removed",
                "text": " ".join(words_expected[i1:i2]),
            })
        elif tag == "insert":
            tokens.append({
                "type": "added",
                "text": " ".join(words_found[j1:j2]),
            })

    return {
        "expected": expected,
        "found": found,
        "tokens": tokens,
    }
