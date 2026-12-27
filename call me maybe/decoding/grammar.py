"""Regular expressions describing the JSON values the model may write.

Each type has two patterns, applied to all the text generated so far:
the first accepts an unfinished value, the second a finished one.
"""

import re

# What may follow a value inside a JSON object.
END = rb"[,}\s].*"

# A normal character, or an escape. The escapes \b and \f are left out: they
# would turn a regex such as \bcat\b into invisible control characters.
CHAR = rb'(?:[^"\\\x00-\x1f]|\\["\\/nt])'

INTEGER = rb"-?(?:0|[1-9]\d*)"

GRAMMARS = {
    "string": (
        re.compile(rb' ?(?:"' + CHAR + rb"*\\?)?"),
        re.compile(rb' ?("' + CHAR + rb'*")(?:' + END + rb")?", re.DOTALL),
    ),
    "integer": (
        re.compile(rb" ?(?:-|" + INTEGER + rb")?"),
        re.compile(rb" ?(" + INTEGER + rb")" + END, re.DOTALL),
    ),
    "number": (
        re.compile(rb" ?(?:-|" + INTEGER + rb"(?:\.\d*)?)?"),
        re.compile(rb" ?(" + INTEGER + rb"(?:\.\d+)?)" + END, re.DOTALL),
    ),
}
