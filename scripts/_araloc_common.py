"""Shared helpers for the arabic-game-localization skill scripts.

Keep this file next to qa_check.py / tokenize.py / glossary_validate.py —
they import it from the same directory. The token patterns here are the
CONTRACT between tokenize.py (protection) and qa_check.py (verification):
change them in ONE place only. Python 3.8+, standard library only.
"""

import re

# One alternation = one left-to-right scan; list order = priority.
# ICU plural/select expressions must be matched FIRST so their inner braces
# are not captured as separate tokens.
_ICU = r"\{\s*\w+\s*,\s*(?:plural|select)\s*,(?:[^{}]|\{[^{}]*\})*\}"

# Order matters: the alternation scans left-to-right, so a DOUBLE-delimiter format
# must be listed BEFORE its single-delimiter cousin — otherwise only the inner unit
# is tokenized and the outer braces/brackets LEAK to the translator as live markup.
TOKEN_PATTERNS = [
    re.compile(_ICU),                                       # {count, plural, one {..} other {..}} — first: inner braces belong to it
    re.compile(r"<[^<>\n]{1,100}>"),                        # <b>, </b>, <color=#f00>, <sprite name="x">
    re.compile(r"\{\{[^{}\n]{0,120}\}\}"),                  # i18next {{count}} — before the single-brace pattern
    re.compile(r"\$\{[^{}\n]{0,120}\}"),                    # ${score} (JS/Gradle) — before $VAR
    re.compile(r"\[\[[^\[\]\n]{0,120}\]\]"),                # [[wiki_link]] — before the single-bracket pattern
    re.compile(r"\[[^\[\]\n]{1,100}\]"),                    # [b], [/b], [color=red], [img;path]
    re.compile(r"\{[^{}\n]{0,120}\}"),                      # {0}, {name}
    re.compile(r"%(?:\d+\$)?[-#0 +]*\d*(?:\.\d+)?[a-zA-Z@%]"),  # %s %d %.2f %1$s %@ %%
    re.compile(r"%[A-Za-z_][A-Za-z0-9_]*%"),                # %PLAYER_NAME%
    re.compile(r"\$[A-Za-z_][A-Za-z0-9_]*"),                # $VAR, $score
    re.compile(r"@[A-Za-z_][A-Za-z0-9_]*@"),                # @VAR@ (some engines)
]

COMBINED_TOKENS = re.compile("|".join("(?:" + p.pattern + ")" for p in TOKEN_PATTERNS))
ICU_RE = re.compile(_ICU)

# Inert token markers used by tokenize.py — characters virtually absent from game strings.
TOKEN_OPEN, TOKEN_CLOSE = "\u27e6", "\u27e7"  # ⟦ ⟧

# Bidirectional characters
BIDI_OVERRIDE_CPS = (0x202A, 0x202B, 0x202C, 0x202D, 0x202E)   # LRE RLE PDF LRO RLO — FORBIDDEN
BIDI_ISOLATE_CPS = (0x2066, 0x2067, 0x2068, 0x2069, 0x200E, 0x200F)  # LRI RLI FSI PDI RLM LRM — allowed

ARABIC_INDIC_RE = re.compile(r"[\u0660-\u0669\u06F0-\u06F9]")
WESTERN_DIGIT_RE = re.compile(r"[0-9]")


def extract_tokens(text):
    """All tag/variable tokens in order of appearance."""
    return [m.group(0) for m in COMBINED_TOKENS.finditer(text)]


def strip_tokens(text):
    """Text with every token removed — for digit/policy checks on translatable text only."""
    return COMBINED_TOKENS.sub("", text)


def extract_numbers(text):
    """Digit runs in the translatable text (tokens excluded)."""
    return re.findall(r"\d+", strip_tokens(text))


def find_bidi_overrides(text):
    """List of forbidden bidi-override characters present in text."""
    return [c for c in text if ord(c) in BIDI_OVERRIDE_CPS]


def strip_isolates(text):
    """Remove allowed invisible isolate/RLM/LRM characters before comparisons."""
    return "".join(c for c in text if ord(c) not in BIDI_ISOLATE_CPS)
