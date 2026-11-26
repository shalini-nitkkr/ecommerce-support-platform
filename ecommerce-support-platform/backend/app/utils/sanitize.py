"""Input normalisation. React escapes output, SQLAlchemy parameterises queries;
this module only removes control characters and enforces sane whitespace."""
import re

_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def clean_text(value: str) -> str:
    return _CONTROL.sub("", value).strip()
