# Localization QA Checklist (general — any game)

Run every check before every build. Automated checks are cheap — never skip them.

> An Arabic translation of this checklist lives in `qa-checklist.ar.md` — this English file is
> the single source of truth; keep the translation in sync in the same commit.

**Item tags:** `[AUTO]` = enforced by `scripts/qa_check.py` / `scripts/glossary_validate.py` —
execute them, exit code must be 0 · `[MANUAL]` = human / LQA judgment · `[GATE]` = process
discipline, verified by inspection of the workflow artifacts.

## Project-start gate (one-time, before any translation work)
- [ ] [MANUAL] Engine readiness verified with pseudo-Arabic (SKILL.md phase_1_5_engine_readiness): shaping, RTL, glyphs, no truncation, tags and plurals survive
- [ ] [MANUAL] Arabic font chosen: embedding license OK, glyph coverage verified, line height raised for Arabic (SKILL.md phase_1_5_engine_readiness)

## Automated checks (zero violations required)

### Tag & variable integrity
- [ ] [AUTO] Extracted tag/variable sets identical per entry — EXACT tokens AND per-token counts (renaming `<b>` → `<ب>` fails this; plain char counting does not) — qa_check.py
- [ ] [AUTO] Every variable (`%s` `{0}` `{name}` `$VAR`) appears the SAME COUNT in target
- [ ] [AUTO] Open/close tags balanced (`<b>...</b>`) — compared against imbalances already in the source
- [ ] [AUTO] No tag renamed or translated (exact-token multiset comparison)

### Batch integrity
- [ ] [GATE] No change outside the declared batch list
- [ ] [AUTO] No change to tag characters
- [ ] [AUTO] Untouched lines copied byte-for-byte (no re-encoding)
- [ ] [GATE] Original game files patched in place — never regenerated from the working export
- [ ] [AUTO] File encoding, BOM state and CRLF/LF pattern unchanged per file (byte rules)

### Content integrity
- [ ] [AUTO] Project-level settings recorded as _project_meta rows in the glossary BEFORE first translation: digits system, wrap policy, name-style exceptions, gender policy, punctuation policy, diacritics policy — glossary_validate.py
- [ ] [AUTO] Every number in source present in target — no invented numbers
- [ ] [MANUAL] Concatenated numbers decoded and read fully before claiming any loss
- [ ] [AUTO] Zero leftover old term forms (run qa_check.py with --forbidden census list)
- [ ] [AUTO] Zero violations of the recorded digit system (default: 0-9; Eastern digits only if explicitly chosen in the glossary as a project-level setting)
- [ ] [AUTO] Zero spaces before punctuation
- [ ] [AUTO] Zero double spaces
- [ ] [AUTO] Every KEY maps to exactly ONE target string (structure)
- [ ] [MANUAL] Identical source text under DIFFERENT keys translates differently ONLY with a verified context reason, recorded in the translation memory (file | key | reason)
- [ ] [AUTO] No Latin , ? ; inside Arabic sentences (outside copied tags/tokens)
- [ ] [AUTO] Zero bidi-override controls (U+202A-U+202E); isolates/RLM only per the recorded punctuation-policy
- [ ] [AUTO] Every counted/plural key carries all SIX Arabic forms (zero one two few many other) — or the recorded whole-sentence fallback where the engine format allows fewer
- [ ] [MANUAL] Every remaining Latin entry justified (internal name / deliberate exception)

### Proper-noun decisions (Section 1 of SKILL.md)
- [ ] [GATE] Every title/rank/place/book name has a recorded decision (translated vs transliterated)
- [ ] [GATE] Ambiguous proper nouns were presented in ONE approval table (see SKILL.md 1.4) and approved once — not asked one by one
- [ ] [GATE] Transliterated names with a possible translation were approved in the approval table, or changed per the user
- [ ] [GATE] Transliterated place/book names were approved in the approval table BEFORE first use (see SKILL.md 1.4)
- [ ] [MANUAL] Every unified look-alike pair was context-verified as the SAME entity (file | entry | line | neighbors); rejected pairs logged WITH their one-line reason
- [ ] [AUTO+GATE] Unification applied as ONE guarded pass (census of old forms = 0 across the whole corpus — qa_check.py --forbidden); execution may be split into declared, non-overlapping batches

### Length & display
- [ ] [AUTO] Over-long lines flagged against the MEASURED project limit (qa_check.py --max-line-chars; they break on auto-wrap and invert word order)
- [ ] [GATE] No auto-wrap applied to any line containing a tag
- [ ] [GATE] No auto-wrap at an assumed width — display width measured, not guessed
- [ ] [MANUAL] Font glyph coverage verified (no □ boxes)

## Human checks (LQA) — all [MANUAL]
- [ ] >=10% sample reviewed IN GAME, stratified by risk: 100% of short UI + 100% of sensitive lines + random narrative to reach the total (percentages recorded)
- [ ] Accuracy: meaning matches the source
- [ ] Consistency: terms match the glossary
- [ ] Tone: character voice preserved
- [ ] Cultural fit: sensitive content reviewed
- [ ] Display: text shown fully, no truncation, in all contexts
- [ ] Every note logged as: file | entry id | source | suggestion

## Delivery check — all [GATE]
- [ ] Dry-run sample (50-100 entries) reviewed and signed off before the full build — REQUIRED on the first project and after any major change to tools or templates; recommended otherwise (see SKILL.md phase_8_5_dry_run)
- [ ] Glossary updated; every new term registered before use
- [ ] Translation memory (loc/tm.csv) updated from approved batches
- [ ] Package: full Data + install/readme + reports + SHA256 recorded
- [ ] Previous version archived (never delete data)
- [ ] Master report updated
- [ ] Package archive delivered — and a direct link delivered ONLY on explicit user request (full game text is copyrighted; public redistribution needs consent)
- [ ] In-game testing NOT claimed unless it actually happened
