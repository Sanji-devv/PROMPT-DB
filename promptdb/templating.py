"""{{variable}} placeholders inside prompts."""
import re

PATTERN = re.compile(r"\{\{\s*([^{}\n]+?)\s*\}\}")


def variables(*texts) -> list:
    """Placeholder names in the order they first appear."""
    return list(dict.fromkeys(name for text in texts for name in PATTERN.findall(text)))


def render(text: str, values: dict) -> str:
    """Fill the placeholders. Ones without a value stay as they are."""
    return PATTERN.sub(lambda m: str(values.get(m.group(1)) or m.group(0)), text)
