"""Finds prompts whose texts are the same or nearly the same."""
import re
from collections import Counter

from .store import fold

ALIKE = 0.85  # share of words two texts have in common


def similar_groups(prompts) -> list:
    """Lists of prompts that belong together, the largest group first."""
    texts = []
    for prompt in prompts:
        words = Counter(re.findall(r"\w+", fold(f"{prompt.body} {prompt.negative}")))
        if words:
            texts.append((words.total(), words, prompt))
    texts.sort(key=lambda each: (each[0], each[2].id))
    parent = {prompt.id: prompt.id for _, _, prompt in texts}

    def root(key):
        while parent[key] != key:
            key = parent[key]
        return key

    for i, (size, words, prompt) in enumerate(texts):
        for other_size, other_words, other in texts[i + 1:]:
            if size < ALIKE * other_size:
                break  # sorted by length: the rest is even longer
            common = (words & other_words).total()
            if common >= ALIKE * (size + other_size - common):
                parent[root(other.id)] = root(prompt.id)
    groups = {}
    for _, _, prompt in texts:
        groups.setdefault(root(prompt.id), []).append(prompt)
    return sorted((g for g in groups.values() if len(g) > 1), key=len, reverse=True)
