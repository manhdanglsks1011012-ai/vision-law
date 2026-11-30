"""Natural ordering for titles and paths containing article numbers."""
import re
from unicodedata import normalize


def natural_key(text):
    return tuple(
        (1, int(part)) if part.isdecimal() else (0, part)
        for part in re.split(r'(\d+)', normalize('NFC', text).casefold())
    )
