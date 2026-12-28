"""{{variable}} and {{variable=default}} placeholders inside prompts."""
import re

PATTERN = re.compile(r"\{\{\s*([^{}\n=]+?)\s*(?:=(?!=)\s*([^{}\n]*?)\s*)?\}\}")


def variables(*texts) -> list:
    """Placeholder names in the order they first appear."""
    return list(dict.fromkeys(m.group(1) for text in texts for m in PATTERN.finditer(text)))


def defaults(*texts) -> dict:
    """Default values by name. One default covers every use of that name; the first one wins."""
    found = {}
    for text in texts:
        for match in PATTERN.finditer(text):
            if match.group(2):
                found.setdefault(match.group(1), match.group(2))
    return found


def resolve(values: dict, *texts) -> dict:
    """The defaults of these texts, overridden by the values that are not empty."""
    return {**defaults(*texts), **{k: v for k, v in values.items() if v not in (None, "")}}


def render(text: str, values: dict) -> str:
    """Fill the placeholders. Ones without a value stay as they are."""
    return PATTERN.sub(lambda m: str(values.get(m.group(1), m.group(0))), text)
