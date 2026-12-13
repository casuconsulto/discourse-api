"""Public-output redaction for the discourse api.

same discipline as cads (oz, nov 23 2026, updated dec 11): oz's own
material is his to publish, other people's names stay out of public
reads. impressions are kept, names become roles. cleared to be named:
Nik, Steve, Derrick, Tracy. everyone else known to the system is
role-only.

the database stores summaries and turns verbatim; redaction happens
on the way out, in exactly one place — this module — so a public read
can never accidentally serve the raw text. if a new name shows up in
a discourse, it gets a line here before the discourse is published,
not after someone screenshots it.
"""

import re

#: names oz has cleared for public naming. they pass through untouched.
CLEARED = ("Nik", "Steve", "Derrick", "Tracy")

#: (pattern, role replacement) for everyone else. order matters only
#: where one pattern could eat another's text; keep specific first.
REDACTIONS = [
    (r"\bSabrina\b", "my child"),
    (r"\bSab\b", "my child"),
    (r"\bTaylor\b", "my case manager"),
    (r"\bTrevi\b", "a fellow musician"),
    (r"\bRitchie\b", "another musician"),
    (r"\bDJ\b", "my roommate"),
]

_COMPILED = [(re.compile(p, re.IGNORECASE), r) for p, r in REDACTIONS]


def redact_text(text):
    """Return ``text`` with non-cleared names replaced by roles.

    Non-strings pass through unchanged so callers can redact whole
    structures without type-checking every leaf.
    """
    if not isinstance(text, str):
        return text
    out = text
    for pattern, replacement in _COMPILED:
        out = pattern.sub(replacement, out)
    return out


def redact_obj(obj):
    """Deep-redact every string in a dict/list/str structure."""
    if isinstance(obj, dict):
        return {k: redact_obj(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [redact_obj(v) for v in obj]
    return redact_text(obj)
