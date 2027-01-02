#!/usr/bin/env python3
"""selftest.py — inline self-tests for the skill's scripts (no external fixtures needed).

Run:  python3 scripts/selftest.py
Exit 0 = all tests pass. Run this after any change to scripts/ — a failing script
must never be committed.
"""

import json
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent


def run(args, expect=None):
    proc = subprocess.run([sys.executable] + args, capture_output=True, text=True)
    if expect is not None and proc.returncode != expect:
        print("FAIL: expected exit %s got %s for: %s\nstdout:\n%s\nstderr:\n%s"
              % (expect, proc.returncode, " ".join(args), proc.stdout, proc.stderr))
        return False, proc
    return True, proc


results = []


def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("PASS " if ok else "FAIL ") + name + ((" — " + detail) if detail and not ok else ""))


def main():
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="araloc-selftest-"))

    # ---------- qa_check: clean line-mode project ----------
    o, m = tmp / "clean" / "orig", tmp / "clean" / "mod"
    o.mkdir(parents=True); m.mkdir(parents=True)
    (o / "ui.txt").write_text("Start\nLevel 12\nYou have {gold} gold.\n", encoding="utf-8")
    (m / "ui.txt").write_text("ابدأ\nالمستوى 12\nلديك {gold} من الذهب.\n", encoding="utf-8")
    ok, _ = run([str(HERE / "qa_check.py"), "--original", str(o), "--modified", str(m)], expect=0)
    check("qa_check clean project passes", ok)

    # ---------- qa_check: dirty project must fail with the right checks ----------
    o, m = tmp / "dirty" / "orig", tmp / "dirty" / "mod"
    o.mkdir(parents=True); m.mkdir(parents=True)
    src = (
        "Open <b>menu</b> {name}\n"          # 1 tags + var
        "You found %d of %d coins\n"         # 2 printf numbers
        "Score: 42\n"                        # 3 untouched line
        "Level 5\n"                          # 4 numbers
        "Use [color=red]care[/color]\n"      # 5 bbcode
        "Price 10 gold\n"                    # 6 eastern digits violation
    )
    (o / "s.txt").write_text(src, encoding="utf-8")
    tgt = (
        "افتح <ب>القائمة</ب> {name}\n"                     # 1 token renamed + tag renamed
        "وجدت %d من العملات\n"                             # 2 one %d dropped
        "Score: 42\n"                                      # 3 same text — bytes kept same -> no error
        "المستوى 5\n"                                      # 4 numbers ok
        "استخدم [color=red]بحذر[/color]\n"                 # 5 bbcode ok
        "السعر ١٠ من الذهب\n"                              # 6 Arabic-Indic digits + number changed
    )
    (m / "s.txt").write_text(tgt, encoding="utf-8")
    ok, proc = run([str(HERE / "qa_check.py"), "--original", str(o), "--modified", str(m),
                    "--digits", "western"], expect=1)
    out = proc.stdout
    for frag in ("tokens", "numbers", "digits"):
        check("qa_check dirty flags %s" % frag, ok and frag in out)

    # untouched line with byte drift (line endings changed)
    o, m = tmp / "bytes" / "orig", tmp / "bytes" / "mod"
    o.mkdir(parents=True); m.mkdir(parents=True)
    (o / "b.txt").write_bytes(b"Same line\n")
    (m / "b.txt").write_bytes(b"Same line\r\n")
    ok, proc = run([str(HERE / "qa_check.py"), "--original", str(o), "--modified", str(m)], expect=1)
    check("qa_check detects byte drift on untouched line",
          ok and "untouched-bytes" in proc.stdout)

    # ---------- tokenize: protect -> simulate translation -> restore ----------
    work = tmp / "tok"
    work.mkdir()
    f = work / "s.txt"
    f.write_text("Hello <b>{name}</b> — %d items, [[link]]\n", encoding="utf-8")
    ok, _ = run([str(HERE / "tokenize.py"), "protect", "--in", str(f)], expect=0)
    prot = f.with_name("s.txt.protected")
    mapf = f.with_name("s.txt.tokens.json")
    protected = prot.read_text(encoding="utf-8")
    ok1 = ok and "⟦T" in protected and "<b>" not in protected
    check("tokenize protect removes live markup", ok1)
    translated = protected.replace("Hello", "مرحبًا")
    prot.write_text(translated, encoding="utf-8")
    ok, proc = run([str(HERE / "tokenize.py"), "restore", "--in", str(prot), "--map", str(mapf)], expect=0)
    restored = pathlib.Path(str(prot)[:-len(".protected")] if str(prot).endswith(".protected") else str(prot) + ".restored").read_text(encoding="utf-8")
    expected = "مرحبًا <b>{name}</b> — %d items, [[link]]\n"
    check("tokenize restore round-trips", ok and restored == expected)

    # tamper: drop a token during translation
    prot.write_text(protected.replace("⟦T2⟧", ""), encoding="utf-8")
    ok, proc = run([str(HERE / "tokenize.py"), "restore", "--in", str(prot), "--map", str(mapf)], expect=3)
    check("tokenize catches dropped token", ok and "MISSING" in proc.stderr)

    # ---------- glossary_validate: the SHIPPED template must pass (warnings only) ----------
    ok, proc = run([str(HERE / "glossary_validate.py"),
                    "--glossary", str(HERE.parent / "references" / "glossary-template.csv")], expect=0)
    check("glossary_validate: shipped template has no errors (warnings allowed)",
          ok and proc.returncode == 0)

    # ---------- glossary_validate: a well-formed glossary passes (warnings only) ----------
    good = tmp / "good.csv"
    good.write_text(
        "key,source,arabic,type,approved_in,note\n"
        "_project_meta,digits,0-9,project-setting,user-sign-off,western digits chosen\n"
        "k1,King,ملك,translated,batch-1,rank\n"
        "k2,Jarl,يارل,transliterated,batch-1,rank\n"
        "k3,InternalId01,,never-translate,user-sign-off,internal id\n"
        "<name>,<source>,<arabic>,<type>,template-example,<note>\n",
        encoding="utf-8")
    ok, proc = run([str(HERE / "glossary_validate.py"), "--glossary", str(good)], expect=0)
    check("glossary_validate: well-formed glossary passes (warnings allowed)",
          ok and proc.returncode == 0)

    # broken glossary must fail
    bad = tmp / "bad.csv"
    bad.write_text(
        "key,source,arabic,type,approved_in,note\n"
        "k1,King,ملك,translated,,\n"
        "k1,Duke,دوق,transliterated,batch-1,\n"
        "k2,Boss,بوس,badtype,batch-1,\n",
        encoding="utf-8")
    ok, proc = run([str(HERE / "glossary_validate.py"), "--glossary", str(bad)], expect=1)
    out = proc.stdout
    check("glossary_validate catches dup key/bad type/empty approval + missing digits setting",
          ok and all(f in out for f in ("duplicate key", "not in", "approved_in is empty", "digits")))

    # ---------- round-2 regressions (R-01..R-05) ----------
    o, m = tmp / "bin" / "orig", tmp / "bin" / "mod"
    o.mkdir(parents=True); m.mkdir(parents=True)
    (o / "ui.txt").write_text("Start\n", encoding="utf-8")
    (m / "ui.txt").write_text("ابدأ\n", encoding="utf-8")
    (o / "tex.png").write_bytes(b"\x89PNG\xff\xff")
    (m / "tex.png").write_bytes(b"\x89PNG\xff\xff")
    ok, proc = run([str(HERE / "qa_check.py"), "--original", str(o), "--modified", str(m)], expect=0)
    check("R-01 byte-identical non-UTF8 asset skipped silently",
          ok and "tex.png" not in proc.stdout)
    (m / "tex.png").write_bytes(b"\x89PNG-changed")
    ok, proc = run([str(HERE / "qa_check.py"), "--original", str(o), "--modified", str(m)], expect=0)
    check("R-01 changed non-UTF8 asset = one WARN, no per-line garbage",
          ok and proc.stdout.count("tex.png") == 1 and "not UTF-8 text" in proc.stdout)

    ok, proc = run([str(HERE / "qa_check.py"), "--original", str(tmp / "missing"), "--modified", str(m)], expect=2)
    check("R-02 missing path exits 2 (usage, not violations)", ok)

    o3, m3 = tmp / "dup_o.csv", tmp / "dup_m.csv"
    o3.write_text("key,source,arabic\nk1,Open,افتح\nk1,Open,مفتوح\n", encoding="utf-8")
    m3.write_text("key,source,arabic\nk1,Open,مفتوح\n", encoding="utf-8")
    ok, proc = run([str(HERE / "qa_check.py"), "--format", "csv", "--original", str(o3), "--modified", str(m3)], expect=1)
    check("R-03 duplicate CSV key flagged (no silent collapse)", ok and "dup-key" in proc.stdout)

    oj, mj = tmp / "dup_o.json", tmp / "dup_m.json"
    oj.write_text('{"a": {"k": "1"}, "a": {"k": "2"}}', encoding="utf-8")
    mj.write_text('{"a": {"k": "2"}}', encoding="utf-8")
    ok, proc = run([str(HERE / "qa_check.py"), "--format", "json", "--original", str(oj), "--modified", str(mj)], expect=1)
    check("R-03 duplicate JSON key flagged", ok and "json-parse" in proc.stdout)

    o4, m4 = tmp / "punct" / "orig" / "s.txt", tmp / "punct" / "mod" / "s.txt"
    o4.parent.mkdir(parents=True); m4.parent.mkdir(parents=True)
    o4.write_text("The time is 12:30 and costs 10,000 gold\n", encoding="utf-8")
    m4.write_text("الوقت 12:30 والتكلفة 10,000 من الذهب\n", encoding="utf-8")
    ok, proc = run([str(HERE / "qa_check.py"), "--original", str(o4.parent), "--modified", str(m4.parent)], expect=0)
    check("R-04 digit-adjacent separators not flagged", ok and "latin-punct" not in proc.stdout)
    m4.write_text("الوقت 12:30 والتكلفة 10,000 من الذهب, أيها البطل؟\n", encoding="utf-8")
    ok, proc = run([str(HERE / "qa_check.py"), "--original", str(o4.parent), "--modified", str(m4.parent)], expect=1)
    check("R-04 real Latin comma in Arabic sentence still flagged",
          ok and "latin-punct" in proc.stdout)

    tok2 = tmp / "pre.txt"
    tok2.write_text("Line ⟦T1⟧ with markers\n", encoding="utf-8")
    ok, proc = run([str(HERE / "tokenize.py"), "protect", "--in", str(tok2)], expect=2)
    check("R-05 protect refuses pre-marked text", ok)

    # ---------- round-3: token-contract regressions (D-01) ----------
    f3 = work / "d01.txt"
    f3.write_text("Have {{count}} and ${score} and [[wiki]] plus <b>B</b>\n", encoding="utf-8")
    ok, _ = run([str(HERE / "tokenize.py"), "protect", "--in", str(f3)], expect=0)
    prot3 = f3.with_name("d01.txt.protected").read_text(encoding="utf-8")
    check("D-01 double-delimiter formats fully tokenized (no leaked {} $ [])",
          ok and not any(ch in prot3 for ch in "{}[]$"))
    d01map = json.loads(f3.with_name("d01.txt.tokens.json").read_text(encoding="utf-8"))
    ok1 = set(d01map["tokens"].values()) == {"{{count}}", "${score}", "[[wiki]]", "<b>", "</b>"}
    ok, _ = run([str(HERE / "tokenize.py"), "restore", "--in", str(f3.with_name("d01.txt.protected")),
                 "--map", str(f3.with_name("d01.txt.tokens.json"))], expect=0)
    check("D-01 restore round-trips double-delimiter tokens",
          ok and ok1 and f3.read_text(encoding="utf-8") == "Have {{count}} and ${score} and [[wiki]] plus <b>B</b>\n")

    # ---------- round-3: validator / loader regressions (D-02..D-04) ----------
    gbad = tmp / "dead.csv"
    gbad.write_text(
        "key,source,arabic,type,approved_in,note\n"
        "_project_meta,digits,0-9,project-setting,user,ok\n"
        "k1,,ملك,translated,batch-1,\n"
        ",Duke,دوق,transliterated,batch-1,\n",
        encoding="utf-8")
    ok, proc = run([str(HERE / "glossary_validate.py"), "--glossary", str(gbad)], expect=1)
    check("D-02 glossary rows with empty key/source are errors",
          ok and "empty key" in proc.stdout and "empty source" in proc.stdout)

    o5, m5 = tmp / "mixorig", tmp / "mixmod.txt"
    o5.mkdir(); (o5 / "a.txt").write_text("Hi\n", encoding="utf-8")
    m5.write_text("مرحبًا\n", encoding="utf-8")
    ok, proc = run([str(HERE / "qa_check.py"), "--original", str(o5), "--modified", str(m5)], expect=2)
    check("D-03 mixed dir/file inputs = usage error (exit 2)", ok)

    o6, m6 = tmp / "ws_o.csv", tmp / "ws_m.csv"
    o6.write_text("key,source,arabic\nk1,Open,افتح\nk2,Open,افتح\n", encoding="utf-8")
    m6.write_text("key,source,arabic\nk1,Open,افتح\nk2,Open,افتح \n", encoding="utf-8")
    ok, proc = run([str(HERE / "qa_check.py"), "--format", "csv", "--original", str(o6), "--modified", str(m6)], expect=0)
    check("D-04 trailing-space-only target difference is not context-split", ok and "context-split" not in proc.stdout)

    # ---------- round-3: integration smoke (D-07) — protect -> translate -> restore -> gate ----------
    iproj = tmp / "integ"; iproj.mkdir()
    isrc = iproj / "s.txt"
    isrc.write_text("You have {{count}} coins, ${name}!\nUse [b]wisely[/b], %d left.\n", encoding="utf-8")
    ok, _ = run([str(HERE / "tokenize.py"), "protect", "--in", str(isrc)], expect=0)
    iprot = isrc.with_name("s.txt.protected")
    imod_text = "لديك ⟦T1⟧ من العملات يا ⟦T2⟧!\nاستخدمها ⟦T3⟧بحذر⟦T4⟧، بقي ⟦T5⟧.\n"
    iprot.write_text(imod_text, encoding="utf-8")
    ok, proc = run([str(HERE / "tokenize.py"), "restore", "--in", str(iprot),
                    "--map", str(isrc.with_name("s.txt.tokens.json"))], expect=0)
    check("D-07 integration: restore over reordered tokens round-trips",
          ok and "{{count}}" in isrc.read_text(encoding="utf-8") and "${name}" in isrc.read_text(encoding="utf-8"))
    iorig, imod = tmp / "integ" / "orig", tmp / "integ" / "mod"
    iorig.mkdir(); imod.mkdir()
    (iorig / "s.txt").write_text(isrc.read_text(encoding="utf-8"), encoding="utf-8")
    (imod / "s.txt").write_text(isrc.read_text(encoding="utf-8"), encoding="utf-8")
    ok, proc = run([str(HERE / "qa_check.py"), "--original", str(iorig), "--modified", str(imod)], expect=0)
    check("D-07 integration: qa gate green on full pipeline output", ok)
    # negative: a translation that drops tokens is caught at restore (exit 3)
    iprot.write_text("لديك ⟦T1⟧ فقط.\n", encoding="utf-8")
    ok, proc = run([str(HERE / "tokenize.py"), "restore", "--in", str(iprot),
                    "--map", str(isrc.with_name("s.txt.tokens.json"))], expect=3)
    check("D-07 integration: dropped tokens caught at restore", ok and "MISSING" in proc.stderr)

    # ---------- final byte-by-byte audit (F-08): digit-separators required with Eastern digits ----------
    ge1 = tmp / "east_nosep.csv"
    ge1.write_text(
        "key,source,arabic,type,approved_in,note\n"
        "_project_meta,digits,arabic-indic,project-setting,user,\n"
        "k1,King,ملك,translated,batch-1,\n",
        encoding="utf-8")
    ok, proc = run([str(HERE / "glossary_validate.py"), "--glossary", str(ge1)], expect=1)
    check("F-08 Eastern digits without digit-separators = error",
          ok and "digit-separators" in proc.stdout)
    ge2 = tmp / "east_sep.csv"
    ge2.write_text(
        "key,source,arabic,type,approved_in,note\n"
        "_project_meta,digits,arabic-indic,project-setting,user,\n"
        "_project_meta,digit-separators,٫ ٬,project-setting,user,\n"
        "k1,King,ملك,translated,batch-1,\n",
        encoding="utf-8")
    ok, proc = run([str(HERE / "glossary_validate.py"), "--glossary", str(ge2)], expect=0)
    check("F-08 Eastern digits WITH digit-separators passes", ok)
    gw = tmp / "west.csv"
    gw.write_text(
        "key,source,arabic,type,approved_in,note\n"
        "_project_meta,digits,0-9,project-setting,user,\n"
        "k1,King,ملك,translated,batch-1,\n",
        encoding="utf-8")
    ok, proc = run([str(HERE / "glossary_validate.py"), "--glossary", str(gw)], expect=0)
    check("F-08 Western digits never demands digit-separators",
          ok and "digit-separators" not in proc.stdout)

    # ---------- round-4: AR/EN checklist parity (automated for the drift rule) ----------
    def count_items(path):
        p = pathlib.Path(path)
        if not p.exists():
            return None, None
        text = p.read_text(encoding="utf-8")
        return len([ln for ln in text.splitlines() if ln.strip().startswith("- [ ]")]), text

    en_count, _ = count_items(HERE.parent / "references" / "qa-checklist.md")
    ar_count, _ = count_items(HERE.parent / "references" / "qa-checklist.ar.md")
    if en_count is None or ar_count is None:
        check("AR/EN checklist parity — files found", False, "missing file")
    else:
        check("AR/EN checklist parity — item counts equal", en_count == ar_count,
              "en=%d ar=%d" % (en_count, ar_count))

    failed = [r for r in results if not r[1]]
    print("\nselftest: %d/%d passed" % (len(results) - len(failed), len(results)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
