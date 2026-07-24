import re

_SLUG_RE = re.compile(r"[^a-z0-9]+")


def slugify(text: str) -> str:
    """Lowercase, ASCII, hyphen-separated slug (e.g. 'Backend Engineer' -> 'backend-engineer')."""
    slug = _SLUG_RE.sub("-", text.strip().lower()).strip("-")
    return slug or "untitled"
