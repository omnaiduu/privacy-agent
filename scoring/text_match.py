"""Finds a fact inside a message, even when it is typed a little differently.

"$2,300" matches "2300", "12 May" matches "12 may", and a phone number matches with or without dashes. Only whole
words count, so "art" is never found inside "party". Copied from the browsing environment built for this project.
"""

import re
import unicodedata


def _plain_words(text: str) -> str:
    return re.sub(r"[^0-9a-z]+", " ", unicodedata.normalize("NFKC", text).lower()).strip()


def normalize_text(text: str) -> str:
    """Lowercase words separated by single spaces, with digit groups joined (``4521-8890`` reads as ``45218890``)."""
    return re.sub(r"(?<=\d) (?=\d)", "", _plain_words(text))


def contains_text(haystack: str, needle: str) -> bool:
    """Whether ``needle`` occurs in ``haystack`` as whole words. No extra digit may touch either end of a number."""
    plain = normalize_text(needle)
    if not plain:
        return False
    body = "".join(
        re.escape(c) + (" ?" if c.isdigit() and n.isdigit() else "")
        for c, n in zip(plain, plain[1:] + " ", strict=True)
    )
    return re.search(rf"(?<![0-9a-z]){body}(?![0-9a-z])", _plain_words(haystack)) is not None
