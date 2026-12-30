from __future__ import annotations

import re
import unicodedata

_ZERO_WIDTH_CHARS = re.compile(r"[\u200b\u200c\u200d\u2060\ufeff\u00ad]")
_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_HORIZONTAL_WHITESPACE = re.compile(r"[^\S\n]+")
_SPACES_AROUND_NEWLINE = re.compile(r" *\n *")
_REPEATED_NEWLINES = re.compile(r"\n{3,}")

_CHAR_TRANSLATION = str.maketrans(
    {
        "\u2018": "'",
        "\u2019": "'",
        "\u201a": "'",
        "\u201b": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u201e": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u2212": "-",
        "\u2022": "-",
        "\u00a0": " ",
        "\u2028": "\n",
        "\u2029": "\n",
    }
)


def normalize_text(text: str) -> str:
    """Normalize extracted CV text for deterministic keyword matching.

    Steps:
        1. Normalize Unicode (NFKC) so visually identical characters compare equal.
        2. Normalize line breaks (CRLF / CR -> LF).
        3. Remove zero-width and control characters.
        4. Map typographic quotes, dashes and bullets to plain equivalents.
        5. Convert to lowercase.
        6. Collapse repeated spaces/tabs and excessive blank lines.

    Meaningful punctuation (e.g. "c++", "node.js", "ci/cd", "2+ years"),
    words and numbers are preserved.

    Returns an empty string for non-string or empty input.
    """
    if not isinstance(text, str) or not text:
        return ""

    normalized = unicodedata.normalize("NFKC", text)

    normalized = normalized.replace("\r\n", "\n").replace("\r", "\n")

    normalized = _ZERO_WIDTH_CHARS.sub("", normalized)
    normalized = _CONTROL_CHARS.sub("", normalized)

    normalized = normalized.translate(_CHAR_TRANSLATION)

    normalized = normalized.lower()

    normalized = normalized.replace("\t", " ")
    normalized = _HORIZONTAL_WHITESPACE.sub(" ", normalized)
    normalized = _SPACES_AROUND_NEWLINE.sub("\n", normalized)
    normalized = _REPEATED_NEWLINES.sub("\n\n", normalized)

    return normalized.strip()
