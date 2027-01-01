#!/usr/bin/env python3
"""qa_check.py — the automated QA gate for Arabic game localization (SKILL.md phase_7).

Compares ORIGINAL (source-language) files against MODIFIED (translated) files and
enforces the checks marked [AUTO] in references/qa-checklist.md. EXECUTE this script;
do not re-implement it per project — re-implementations drift. Python 3.8+, stdlib only.

Modes:
  line (default)         two trees or two files compared line-by-line (path + line number)
  --format csv           one CSV pair joined on a key column: --key-col --src-col --tgt-col
  --format json          one JSON pair of flat or nested key->string objects

Flags:
  --digits western|eastern|auto   digit-system policy ('auto' reads it from --glossary _project_meta)
  --glossary FILE                 project glossary CSV — auto-configures the digit policy
  --forbidden FILE                census list: one old term form per line; none may appear in targets

Exit codes: 0 = pass, 1 = violations found, 2 = environment/usage error.
"""

import argparse
import csv
import json
import pathlib
import re
import sys
from collections import Counter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _araloc_common import (  # noqa: E402
    ARABIC_INDIC_RE,
    COMBINED_TOKENS,
    ICU_RE,
    WESTERN_DIGIT_RE,
    extract_numbers,
    extract_tokens,
    find_bidi_overrides,
    strip_isolates,
    strip_tokens,
)


class Entry:
    __slots__ = ("file", "key", "src", "tgt", "raw_src", "raw_tgt")

    def __init__(self, file, key, src, tgt, raw_src=None, raw_tgt=None):
        self.file, self.key, self.src, self.tgt = file, key, src, tgt
        self.raw_src, self.raw_tgt = raw_src, raw_tgt


def usage_error(msg):
    """Environment/usage failure — exit code 2, never conflated with violations (exit 1)."""
    print("qa_check: %s" % msg, file=sys.stderr)
    sys.exit(2)


class Report:
    def __init__(self):
        self.items = []

    def error(self, file, key, check, msg):
        self.items.append(("ERROR", file, key, check, msg))

    def warn(self, file, key, check, msg):
        self.items.append(("WARN", file, key, check, msg))

    @property
    def errors(self):
        return [i for i in self.items if i[0] == "ERROR"]


# ---------------------------------------------------------------- loaders

def load_bytes_map(path):
    p = pathlib.Path(path)
    if not p.exists():
        usage_error("path does not exist: %s" % p)
    if p.is_dir():
        return {str(f.relative_to(p)): f.read_bytes() for f in sorted(p.rglob("*")) if f.is_file()}
    return {p.name: p.read_bytes()}


def decode_bytes(raw):
    try:
        return raw.decode("utf-8"), None
    except UnicodeDecodeError as exc:
        return raw.decode("latin-1"), "not valid UTF-8 (%s)" % exc


def iter_line_entries(orig_map, mod_map, rep):
    for rel in sorted(set(orig_map) | set(mod_map)):
        if rel not in orig_map:
            rep.warn(rel, "-", "coverage", "file exists only in MODIFIED")
            continue
        if rel not in mod_map:
            rep.error(rel, "-", "coverage", "file missing in MODIFIED — data loss?")
            continue
        ob, mb = orig_map[rel], mod_map[rel]
        if ob == mb:
            continue  # byte-identical (untouched asset/text) — nothing to check
        otext, oerr = decode_bytes(ob)
        mtext, merr = decode_bytes(mb)
        if oerr or merr:
            # changed but not UTF-8 text (texture/audio/binary): line checks are meaningless —
            # one WARN for manual review instead of per-line garbage errors
            rep.warn(rel, "-", "encoding",
                     "changed file is not UTF-8 text (orig err: %s | mod err: %s) — manual review, line checks skipped"
                     % (oerr or "-", merr or "-"))
            continue
        olines = otext.split("\n")
        mlines = mtext.split("\n")
        if len(olines) != len(mlines):
            rep.error(rel, "-", "structure",
                      "line count changed: %d -> %d (auto-wrap? dropped lines?)" % (len(olines), len(mlines)))
            continue
        obl = ob.split(b"\n")
        mbl = mb.split(b"\n")
        for i, (s, t) in enumerate(zip(olines, mlines), 1):
            raw_s = obl[i - 1] if i - 1 < len(obl) else None
            raw_t = mbl[i - 1] if i - 1 < len(mbl) else None
            yield Entry(rel, "line %d" % i, s, t, raw_s, raw_t)


def load_csv_rows(path, key_col, src_col, tgt_col):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    missing = [c for c in (key_col, src_col, tgt_col) if c not in (rows[0] if rows else {})]
    if missing:
        usage_error("CSV %s is missing column(s): %s" % (path, ", ".join(missing)))
    out, seen, dups = {}, set(), []
    for i, r in enumerate(rows, start=2):
        k = r[key_col]
        if k in seen:
            dups.append(k)  # reported as ERROR — never silently swallowed
        out[k] = r  # last row wins only AFTER the duplicate is on record
        seen.add(k)
    return out, dups


def iter_csv_entries(orig_path, mod_path, key_col, src_col, tgt_col, rep):
    orig, dups_o = load_csv_rows(orig_path, key_col, src_col, tgt_col)
    mod, dups_m = load_csv_rows(mod_path, key_col, src_col, tgt_col)
    for k in dups_o:
        rep.error(orig_path, k, "dup-key", "duplicate key in ORIGINAL csv (last row would silently win) — fix the file")
    for k in dups_m:
        rep.error(mod_path, k, "dup-key", "duplicate key in MODIFIED csv (last row would silently win) — fix the file")
    for k in sorted(set(orig) | set(mod)):
        if k not in orig:
            rep.warn(mod_path, k, "coverage", "key exists only in MODIFIED")
            continue
        if k not in mod:
            rep.error(orig_path, k, "coverage", "key missing in MODIFIED — dropped entry?")
            continue
        yield Entry(orig_path, k, orig[k][src_col], mod[k][tgt_col])


def flatten_json(obj, prefix=""):
    out = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            out.update(flatten_json(v, "%s.%s" % (prefix, k) if prefix else k))
    elif isinstance(obj, list):
        raise ValueError("JSON contains lists — flatten to keyed objects first")
    elif isinstance(obj, str):
        out[prefix] = obj
    return out


def _strict_pairs(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError("duplicate JSON key: %r" % k)
        out[k] = v
    return out


def iter_json_entries(orig_path, mod_path, rep):
    def load(path):
        try:
            return flatten_json(json.loads(pathlib.Path(path).read_text(encoding="utf-8-sig"),
                                           object_pairs_hook=_strict_pairs))
        except (ValueError, OSError) as exc:
            rep.error(path, "-", "json-parse", "cannot parse JSON: %s" % exc)
            return {}
    orig = flatten_json(load(orig_path))
    mod = flatten_json(load(mod_path))
    for k in sorted(set(orig) | set(mod)):
        if k not in orig:
            rep.warn(mod_path, k, "coverage", "key exists only in MODIFIED")
            continue
        if k not in mod:
            rep.error(orig_path, k, "coverage", "key missing in MODIFIED — dropped entry?")
            continue
        yield Entry(orig_path, k, orig[k], mod[k])


# ---------------------------------------------------------------- per-entry checks

def check_tokens(e, cfg, rep):
    sc = Counter(extract_tokens(e.src))
    tc = Counter(extract_tokens(e.tgt))
    if sc != tc:
        missing, extra = sc - tc, tc - sc
        rep.error(e.file, e.key, "tokens",
                  "token mismatch — dropped/changed: %s ; extra/renamed: %s"
                  % (fmt_counter(missing), fmt_counter(extra)))


def check_tag_balance(e, cfg, rep):
    def imbalance(t):
        c = Counter()
        for m in re.finditer(r"<(/?)([A-Za-z_][\w:.\-]*)", t):
            c[m.group(2).lower()] += -1 if m.group(1) == "/" else 1
        return {k: v for k, v in c.items() if v != 0}

    if imbalance(e.src) != imbalance(e.tgt):
        rep.error(e.file, e.key, "tag-balance", "open/close tag imbalance changed vs source")


def check_numbers(e, cfg, rep):
    if Counter(extract_numbers(e.src)) != Counter(extract_numbers(e.tgt)):
        rep.error(e.file, e.key, "numbers",
                  "number multiset differs — missing, invented or duplicated numbers")


def check_digit_policy(e, cfg, rep):
    tgt = strip_isolates(strip_tokens(e.tgt))
    if cfg.digits == "western" and ARABIC_INDIC_RE.search(tgt):
        rep.error(e.file, e.key, "digits",
                  "Arabic-Indic digits present but recorded policy is Western 0-9")
    if cfg.digits == "eastern" and WESTERN_DIGIT_RE.search(tgt):
        rep.error(e.file, e.key, "digits",
                  "Western digits present but recorded policy is Eastern Arabic-Indic")


def check_untouched_bytes(e, cfg, rep):
    if e.raw_src is None or e.raw_tgt is None:
        return
    same_text = e.src.rstrip("\r") == e.tgt.rstrip("\r")
    if same_text and e.raw_src != e.raw_tgt:
        rep.error(e.file, e.key, "untouched-bytes",
                  "line not translated but its bytes changed (re-encoding? BOM? line endings?)")


ICU_FORMS = ("zero", "one", "two", "few", "many", "other")
ICU_BRANCH_RE = re.compile(r"(zero|one|two|few|many|other)\s*\{")


def check_icu_plurals(e, cfg, rep):
    for m in ICU_RE.finditer(e.tgt):
        expr = m.group(0)
        if ", plural," not in expr:
            continue
        present = set(ICU_BRANCH_RE.findall(expr))
        missing = [f for f in ICU_FORMS if f not in present]
        if missing:
            rep.error(e.file, e.key, "plural-forms",
                      "ICU plural missing Arabic form(s): %s" % ", ".join(missing))


def check_bidi(e, cfg, rep):
    overrides = find_bidi_overrides(e.tgt)
    if overrides:
        rep.error(e.file, e.key, "bidi-override",
                  "%d forbidden bidi-override control(s) (U+202A-U+202E) in target" % len(overrides))


ARABIC_CHAR_RE = re.compile(r"[\u0600-\u06FF]")
# Latin , ? ; inside Arabic sentences is flagged — EXCEPT digit-adjacent separators
# (12:30, 10,000, 1,5) which are legitimate values, not broken punctuation.
LATIN_PUNCT_RE = re.compile(r"(?<!\d)[,?;](?!\d)")
SPACE_BEFORE_PUNCT_RE = re.compile(r"\s+[،؛؟.!,:]")
DOUBLE_SPACE_RE = re.compile(r"(?<=\S)  (?=\S)")


def _policy_view(text):
    """Text with tokens MASKED (replaced by one placeholder char, not removed) so
    whitespace checks see the spacing exactly as the translator wrote it."""
    return COMBINED_TOKENS.sub("\uFFFD", strip_isolates(text))


def check_spaces(e, cfg, rep):
    tgt = _policy_view(e.tgt)
    if SPACE_BEFORE_PUNCT_RE.search(tgt):
        rep.error(e.file, e.key, "space-before-punct", "whitespace before punctuation")
    if DOUBLE_SPACE_RE.search(tgt):
        rep.error(e.file, e.key, "double-space", "double space inside text")


def check_latin_punct(e, cfg, rep):
    tgt = _policy_view(e.tgt)
    if ARABIC_CHAR_RE.search(tgt) and LATIN_PUNCT_RE.search(tgt):
        rep.error(e.file, e.key, "latin-punct",
                  "Latin , ? ; inside an Arabic sentence (waiver = recorded exception)")


def check_line_length(e, cfg, rep):
    if cfg.max_line_chars and len(strip_isolates(e.tgt)) > cfg.max_line_chars:
        rep.error(e.file, e.key, "line-length",
                  "%d chars exceed the MEASURED project limit %d" % (len(strip_isolates(e.tgt)), cfg.max_line_chars))


def check_census(e, cfg, rep):
    for term in cfg.forbidden:
        if term and term in e.tgt:
            rep.error(e.file, e.key, "census", "old form still present: %r" % term)


PER_ENTRY_CHECKS = [
    check_tokens,
    check_tag_balance,
    check_numbers,
    check_digit_policy,
    check_bidi,
    check_icu_plurals,
    check_untouched_bytes,
    check_spaces,
    check_latin_punct,
    check_line_length,
    check_census,
]


# ---------------------------------------------------------------- file-level byte rules

def check_file_bytes(orig_map, mod_map, rep):
    """P5 byte rules per file: encoding valid, BOM state unchanged, CRLF/LF pattern unchanged."""
    for rel in sorted(set(orig_map) & set(mod_map)):
        ob, mb = orig_map[rel], mod_map[rel]
        bom_o, bom_m = ob.startswith(b"\xef\xbb\xbf"), mb.startswith(b"\xef\xbb\xbf")
        if bom_o != bom_m:
            rep.error(rel, "-", "byte-rules",
                      "BOM state changed: original %s, modified %s" % (bom_o, bom_m))
        crlf_o = ob.count(b"\r\n"); lf_o = ob.count(b"\n") - crlf_o
        crlf_m = mb.count(b"\r\n"); lf_m = mb.count(b"\n") - crlf_m
        if (crlf_o, lf_o) != (crlf_m, lf_m) and (lf_o or crlf_o):
            rep.error(rel, "-", "byte-rules",
                      "newline pattern changed: CRLF %d->%d, LF %d->%d" % (crlf_o, crlf_m, lf_o, lf_m))


PO_STR_RE = re.compile(r'msgstr\[(\d)\]\s*"([^"]*)"')


def check_po_plurals(mod_map, rep):
    """Every .po entry with msgid_plural needs all six Arabic msgstr[0..5] non-empty."""
    for rel in sorted(mod_map):
        if not rel.endswith(".po"):
            continue
        text = decode_bytes(mod_map[rel])[0]
        for i, block in enumerate(re.split(r"\nmsgid ", text)):
            if "msgid_plural" not in block:
                continue
            forms = {int(n): val for n, val in PO_STR_RE.findall(block)}
            missing = [f for f in range(6) if f not in forms or not forms[f].strip()]
            if missing:
                rep.error(rel, "plural block #%d" % i, "plural-forms",
                          "missing/empty Arabic plural forms: %s" % missing)


# ---------------------------------------------------------------- global checks

def check_duplicate_source(entries, rep, limit=20):
    seen = {}
    for e in entries:
        if e.src.strip():
            # group by STRIPPED target: a trailing-space difference is not a real
            # context-split (it is caught separately by the whitespace checks)
            seen.setdefault(e.src, set()).add(e.tgt.strip())
    multi = [(s, ts) for s, ts in seen.items() if len({t for t in ts if t.strip()}) > 1]
    for s, ts in multi[:limit]:
        rep.warn("-", "-", "context-split",
                 "same source maps to %d targets — allowed only with a recorded context reason: %r -> %s"
                 % (len(ts), s[:60], sorted(ts)[:4]))
    if len(multi) > limit:
        rep.warn("-", "-", "context-split", "... and %d more multi-target sources" % (len(multi) - limit))


def check_unused_warnings(entries, rep):
    untranslated = Counter()
    empty = Counter()
    for e in entries:
        if not e.tgt.strip() and e.src.strip():
            empty[e.file] += 1
        elif e.src.strip() and e.src == e.tgt:
            untranslated[e.file] += 1
    for f, n in sorted(empty.items()):
        rep.warn(f, "-", "empty-target", "%d non-empty source(s) left with empty target — justify or fill" % n)
    for f, n in sorted(untranslated.items()):
        rep.warn(f, "-", "untranslated", "%d line(s) still identical to source — justify (internal names?) or translate" % n)


def fmt_counter(c):
    return ", ".join("%r x%d" % (k, v) for k, v in sorted(c.items())) or "(none)"


# ---------------------------------------------------------------- config

class Config:
    def __init__(self, digits="western", forbidden=None, max_line_chars=None):
        self.digits = digits
        self.forbidden = forbidden or []
        self.max_line_chars = max_line_chars


def load_glossary_policy(path, rep):
    try:
        with open(path, encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
    except OSError as exc:
        usage_error("cannot read glossary %s: %s" % (path, exc))
    for row in rows:
        if row.get("key") == "_project_meta" and row.get("source") == "digits":
            val = (row.get("arabic") or "").strip().lower()
            if val in ("arabic-indic", "eastern", "eastern-arabic-indic"):
                return "eastern"
            return "western"
    rep.warn(path, "_project_meta", "settings", "no digits row found in glossary — defaulting to Western 0-9")
    return "western"


def load_forbidden(path):
    if not path:
        return []
    return [ln.strip() for ln in pathlib.Path(path).read_text(encoding="utf-8").splitlines() if ln.strip()]


# ---------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description="Automated QA gate for Arabic game localization.")
    ap.add_argument("--original", required=True, help="original (source-language) file or directory")
    ap.add_argument("--modified", required=True, help="modified (translated) file or directory")
    ap.add_argument("--format", choices=("line", "csv", "json"), default="line")
    ap.add_argument("--key-col", default="key")
    ap.add_argument("--src-col", default="source")
    ap.add_argument("--tgt-col", default="arabic")
    ap.add_argument("--digits", choices=("western", "eastern", "auto"), default="western")
    ap.add_argument("--glossary", help="project glossary CSV (for --digits auto)")
    ap.add_argument("--forbidden", help="file with old term forms, one per line (census)")
    ap.add_argument("--max-line-chars", type=int,
                    help="character-count PROXY of the measured display width for this project "
                         "(measure real pixel width in-engine first, then set this) — target lines above it fail")
    ap.add_argument("--report", help="also write the report to this file")
    args = ap.parse_args(argv)

    rep = Report()
    cfg = Config(forbidden=load_forbidden(args.forbidden), max_line_chars=args.max_line_chars)
    cfg.digits = args.digits
    if args.digits == "auto":
        if not args.glossary:
            usage_error("--digits auto requires --glossary")
        cfg.digits = load_glossary_policy(args.glossary, rep)

    if pathlib.Path(args.original).is_dir() != pathlib.Path(args.modified).is_dir():
        usage_error("--original and --modified must be BOTH files or BOTH directories "
                    "(got a %s and a %s)" % ("directory" if pathlib.Path(args.original).is_dir() else "file",
                                             "directory" if pathlib.Path(args.modified).is_dir() else "file"))
    orig_map, mod_map = load_bytes_map(args.original), load_bytes_map(args.modified)
    if args.format == "csv":
        entries = list(iter_csv_entries(args.original, args.modified,
                                        args.key_col, args.src_col, args.tgt_col, rep))
    elif args.format == "json":
        entries = list(iter_json_entries(args.original, args.modified, rep))
    else:
        entries = list(iter_line_entries(orig_map, mod_map, rep))

    for e in entries:
        for check in PER_ENTRY_CHECKS:
            check(e, cfg, rep)

    if args.format == "line":
        check_file_bytes(orig_map, mod_map, rep)
        check_po_plurals(mod_map, rep)
    check_duplicate_source(entries, rep)
    check_unused_warnings(entries, rep)

    lines = []
    for level, f, k, check, msg in rep.items:
        lines.append("%-5s %-30s %-12s %-14s %s" % (level, f, k, check, msg))
    summary = ("qa_check: %d entry(ies) checked | %d ERROR | %d WARN | digit policy: %s"
               % (len(entries), len(rep.errors), len(rep.items) - len(rep.errors), cfg.digits))
    lines.append(summary)
    out = "\n".join(lines) + "\n"
    print(out)
    if args.report:
        pathlib.Path(args.report).write_text(out, encoding="utf-8")
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main())
