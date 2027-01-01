#!/usr/bin/env python3
"""tokenize.py — mechanical tag/variable protection and restoration (SKILL.md phase_4).

protect: replaces every tag/variable with inert tokens (T1..Tn) so the translator never
         sees live markup — translation runs on protected text only.
restore: puts the original tokens back and VERIFIES each one came back exactly once
         (dropped = hard error; reordered = allowed; renamed = impossible by construction).

Usage:
  python3 tokenize.py protect --in FILE [--out FILE] [--map FILE]
  python3 tokenize.py restore --in FILE.protected --map FILE.tokens.json [--out FILE]

Files must be UTF-8. If the game file is not UTF-8, convert a working copy first and
patch the original in place (byte rules, SKILL.md P5).
Exit codes: 0 ok, 2 usage error, 3 verification failure.
"""

import argparse
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _araloc_common import COMBINED_TOKENS, TOKEN_CLOSE, TOKEN_OPEN  # noqa: E402


def protect_text(text):
    mapping = {}
    counter = [0]

    def sub(m):
        counter[0] += 1
        key = "T%d" % counter[0]
        mapping[key] = m.group(0)
        return TOKEN_OPEN + key + TOKEN_CLOSE

    return COMBINED_TOKENS.sub(sub, text), mapping


def cmd_protect(args):
    src = pathlib.Path(args.in_)
    text = src.read_text(encoding="utf-8")
    if TOKEN_OPEN in text or TOKEN_CLOSE in text:
        print("tokenize: %s already contains token markers %s / %s — a pre-marked file corrupts the "
              "restore map; protect the ORIGINAL untranslated file only" % (src, TOKEN_OPEN, TOKEN_CLOSE),
              file=sys.stderr)
        return 2
    protected, mapping = protect_text(text)
    out = pathlib.Path(args.out) if args.out else src.with_name(src.name + ".protected")
    mapf = pathlib.Path(args.map) if args.map else src.with_name(src.name + ".tokens.json")
    out.write_text(protected, encoding="utf-8")
    mapf.write_text(json.dumps({"file": src.name, "count": len(mapping), "tokens": mapping},
                               ensure_ascii=False, indent=1), encoding="utf-8")
    print("protected: %d token(s) -> %s (map: %s)" % (len(mapping), out, mapf))


def cmd_restore(args):
    prot = pathlib.Path(args.in_)
    mapf = pathlib.Path(args.map)
    text = prot.read_text(encoding="utf-8")
    data = json.loads(mapf.read_text(encoding="utf-8"))
    mapping = data["tokens"]

    token_re = re.compile(re.escape(TOKEN_OPEN) + r"(T\d+)" + re.escape(TOKEN_CLOSE))
    seen = {}
    problems = []

    def sub(m):
        key = m.group(1)
        seen[key] = seen.get(key, 0) + 1
        if key not in mapping:
            problems.append("unknown token in protected file: %s" % key)
            return m.group(0)
        return mapping[key]

    restored = token_re.sub(sub, text)
    if TOKEN_OPEN in restored or TOKEN_CLOSE in restored:
        problems.append("leftover token markers after restore (a token was renamed or mangled)")
    for key in mapping:
        n = seen.get(key, 0)
        if n == 0:
            problems.append("token %s MISSING from protected file (dropped during translation)" % key)
        elif n > 1:
            problems.append("token %s appears %d time(s) — duplicated during translation" % (key, n))
    if problems:
        for p in problems:
            print("ERROR: %s" % p, file=sys.stderr)
        sys.exit(3)

    if args.out:
        out = pathlib.Path(args.out)
    elif prot.name.endswith(".protected"):
        out = prot.with_name(prot.name[: -len(".protected")])
    else:
        out = prot.with_name(prot.name + ".restored")
    out.write_text(restored, encoding="utf-8")
    print("restored OK: %d token(s) verified -> %s" % (len(mapping), out))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Protect/restore tags and variables mechanically.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_prot = sub.add_parser("protect", help="replace tags/variables with inert tokens")
    p_prot.add_argument("--in", dest="in_", required=True)
    p_prot.add_argument("--out")
    p_prot.add_argument("--map")

    p_res = sub.add_parser("restore", help="restore original tokens and verify counts")
    p_res.add_argument("--in", dest="in_", required=True)
    p_res.add_argument("--map", required=True)
    p_res.add_argument("--out")

    args = ap.parse_args(argv)
    try:
        if args.cmd == "protect":
            return cmd_protect(args) or 0
        return cmd_restore(args) or 0
    except OSError as exc:
        print("tokenize: %s" % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
