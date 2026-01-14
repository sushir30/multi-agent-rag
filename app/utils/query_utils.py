# utils/query_utils.py

import re
import unicodedata


def normalize_query(query: str) -> str:
    q = query.lower().strip()

    # Normalize unicode (hyphens, etc.)
    q = unicodedata.normalize("NFKD", q)

    # Replace all dash-like chars with hyphen
    q = re.sub(r"[‐-‒–—―]", "-", q)

    # Normalize whitespace around hyphens
    q = re.sub(r"\s*-\s*", "-", q)

    # Remove duplicate whitespace
    q = re.sub(r"\s+", " ", q)

    return q


def is_semantic_followup(new_q: str, prev_q: str) -> bool:
    if not prev_q:
        return False

    new_tokens = set(normalize_query(new_q).split())
    old_tokens = set(normalize_query(prev_q).split())

    # If mostly same terms → follow-up
    overlap = len(new_tokens & old_tokens)
    return overlap >= max(1, len(new_tokens) * 0.6)
