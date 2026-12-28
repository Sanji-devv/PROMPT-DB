"""Word-level comparison of two versions of a prompt."""
import re
from difflib import SequenceMatcher

WORD_LIMIT = 3000  # beyond this, comparing words gets slow; whole lines are compared instead


def diff(old: str, new: str) -> list:
    """Pieces of text as (mark, text): "=" in both, "-" only in old, "+" only in new."""
    a, b = (re.findall(r"\s+|\w+|[^\w\s]", text) for text in (old, new))
    if max(len(a), len(b)) > WORD_LIMIT:
        a, b = old.splitlines(keepends=True), new.splitlines(keepends=True)
    pieces = []
    for action, a1, a2, b1, b2 in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if action == "equal":
            pieces.append(("=", "".join(a[a1:a2])))
            continue
        if a2 > a1:
            pieces.append(("-", "".join(a[a1:a2])))
        if b2 > b1:
            pieces.append(("+", "".join(b[b1:b2])))
    return pieces
