#!/usr/bin/env python3
"""glossary_validate.py — validate a project glossary against the skill's shape (SKILL.md §7).

Checks the CSV shape (key,source,arabic,type,approved_in,note[,status,category]), the type
enum, key uniqueness, value collisions, _project_meta settings, and template hygiene.

Usage:
  python3 glossary_validate.py --glossary FILE [--settings digits,gender-policy,...]

Exit codes: 0 = no errors (warnings possible), 1 = errors found, 2 = usage error.
"""

import argparse
import csv
import pathlib
import sys

REQUIRED_COLS = ["key", "source", "arabic", "type", "approved_in", "note"]
OPTIONAL_COLS = ["status", "category"]
TYPE_ENUM = {"translated", "transliterated", "never-translate", "exception", "project-setting"}
STATUS_ENUM = {"pending", "approved", "rejected", "illustrative"}
TEMPLATE_MARKER = "template-example"
SETTINGS_REQUIRED = ["digits"]           # error if missing
SETTINGS_RECOMMENDED = ["gender-policy", "punctuation-policy", "diacritics-policy"]  # warn


def is_placeholder(value):
    v = (value or "").strip()
    return v.startswith("<") and v.endswith(">")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Validate a project glossary CSV.")
    ap.add_argument("--glossary", required=True)
    ap.add_argument("--settings", default=",".join(SETTINGS_RECOMMENDED),
                    help="comma-separated _project_meta settings to warn about if missing")
    args = ap.parse_args(argv)

    problems = []   # (level, message)

    with open(args.glossary, encoding="utf-8-sig", newline="") as fh:
        reader = csv.reader(fh)
        rows = [r for r in reader if r and any(c.strip() for c in r)]

    if not rows:
        print("ERROR: glossary is empty")
        return 1
    header = [c.strip().lstrip("\ufeff") for c in rows[0]]
    missing = [c for c in REQUIRED_COLS if c not in header]
    if missing:
        problems.append(("ERROR", "missing required column(s): %s" % ", ".join(missing)))
    unknown = [c for c in header if c not in REQUIRED_COLS + OPTIONAL_COLS]
    if unknown:
        problems.append(("WARN", "unknown column(s): %s" % ", ".join(unknown)))
    idx = {c: header.index(c) for c in header if c in REQUIRED_COLS + OPTIONAL_COLS}

    seen_keys = {}
    seen_source = {}
    seen_arabic = {}
    settings = {}
    template_rows = 0

    for n, row in enumerate(rows[1:], start=2):
        get = lambda col: row[idx[col]] if col in idx and idx[col] < len(row) else ""
        if len(row) != len(header):
            problems.append(("ERROR", "row %d: %d field(s), header has %d" % (n, len(row), len(header))))
            continue
        key, source, arabic, typ, approved_in = get("key"), get("source"), get("arabic"), get("type"), get("approved_in")
        status = get("status")

        if is_placeholder(key) and is_placeholder(source):
            problems.append(("WARN", "row %d: placeholder shape row <%s> — must carry %r in approved_in"
                             % (n, key, TEMPLATE_MARKER)))
            if approved_in != TEMPLATE_MARKER:
                problems.append(("ERROR", "row %d: placeholder row not guarded with approved_in=%r — a loader may ingest it as a real entry"
                                 % (n, TEMPLATE_MARKER)))
            continue

        if not key.strip():
            problems.append(("ERROR", "row %d: empty key — the glossary row is unusable" % n))
        elif not source.strip():
            problems.append(("ERROR", "row %d (%s): empty source — this row can never match a string; it is dead weight that hides real coverage" % (n, key)))
        if typ not in TYPE_ENUM:
            problems.append(("ERROR", "row %d (%s): type %r not in %s" % (n, key, typ, sorted(TYPE_ENUM))))
        if typ in ("translated", "transliterated") and not arabic.strip():
            problems.append(("ERROR", "row %d (%s): type=%s but arabic is empty" % (n, key, typ)))
        if not approved_in.strip():
            problems.append(("ERROR", "row %d (%s): approved_in is empty — no approval, no lock (SKILL.md §1.3)" % (n, key)))
        if approved_in.strip() == TEMPLATE_MARKER:
            template_rows += 1
        if status and status not in STATUS_ENUM:
            problems.append(("ERROR", "row %d (%s): status %r not in %s" % (n, key, status, sorted(STATUS_ENUM))))

        if key == "_project_meta":
            # one row per setting — uniqueness is per setting NAME in `source`, not per key
            name = source.strip()
            if name in settings:
                problems.append(("ERROR", "row %d: duplicate _project_meta setting %r (set at row %d)"
                                 % (n, name, settings[name])))
            else:
                settings[name] = arabic.strip()
            continue

        if key.strip():
            if key in seen_keys:
                problems.append(("ERROR", "row %d: duplicate key %r (first at row %d)" % (n, key, seen_keys[key])))
            else:
                seen_keys[key] = n

        s_norm, a_norm = source.strip().lower(), arabic.strip()
        if s_norm:
            if s_norm in seen_source and seen_source[s_norm][0] != a_norm:
                problems.append(("WARN", "row %d: source %r has two Arabic values (%r / %r) — allowed only with a recorded context reason"
                                 % (n, source, seen_source[s_norm][0], a_norm)))
            else:
                seen_source[s_norm] = (a_norm, n)
        if a_norm:
            if a_norm in seen_arabic and seen_arabic[a_norm][0] != s_norm:
                problems.append(("WARN", "row %d (%s): Arabic value %r already used for %r — value collision, give each entity its own form"
                                 % (n, key, arabic, seen_arabic[a_norm][1])))
            else:
                seen_arabic[a_norm] = (s_norm, key)

    if template_rows:
        problems.append(("WARN", "%d row(s) still marked %r — replace template rows with THIS project's terms before approval"
                         % (template_rows, TEMPLATE_MARKER)))

    for s in SETTINGS_REQUIRED:
        if s not in settings:
            problems.append(("ERROR", "missing required _project_meta setting: %s" % s))
    digits_val = settings.get("digits", "").strip().lower()
    if digits_val in ("arabic-indic", "eastern", "eastern-arabic-indic") and "digit-separators" not in settings:
        problems.append(("ERROR", "Eastern digits chosen but 'digit-separators' _project_meta setting is missing (SKILL.md §3 digits_and_dates)"))
    want = [s.strip() for s in args.settings.split(",") if s.strip()]
    for s in want:
        if s not in settings:
            problems.append(("WARN", "missing recommended _project_meta setting: %s (decide BEFORE first translation)" % s))

    errors = [p for p in problems if p[0] == "ERROR"]
    for level, msg in problems:
        print("%-5s %s" % (level, msg))
    print("glossary_validate: %d ERROR | %d WARN | %d term row(s), %d setting row(s)"
          % (len(errors), len(problems) - len(errors),
             len([k for k in seen_keys if k != "_project_meta"]), len(settings)))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
