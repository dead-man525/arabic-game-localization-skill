# Localization QA Checklist (general — any game)

Run every check before every build. Automated checks are cheap — never skip them.

## Project-start gate (one-time, before any translation work)
- [ ] Engine readiness verified with pseudo-Arabic (SKILL.md phase_1_5): shaping, RTL, glyphs, no truncation, tags and plurals survive

## Automated checks (zero violations required)

### Tag & variable integrity
- [ ] Count of `<>[]{}%` chars identical in source and target, per entry
- [ ] Every variable (`%s` `{0}` `{name}` `$VAR`) appears the SAME COUNT in target
- [ ] Open/close tags balanced (`<b>...</b>`) — compared against errors already in source
- [ ] No tag renamed or translated

### Batch integrity
- [ ] No change outside the declared batch list
- [ ] No change to tag characters
- [ ] Untouched lines copied byte-for-byte (no re-encoding)
- [ ] Original game files patched in place — never regenerated from the working export
- [ ] File encoding, BOM state and CRLF/LF pattern unchanged per file (byte rules — qa_check.py)

### Content integrity
- [ ] The project-level settings are recorded as _project_meta rows in the glossary BEFORE first translation: digits system, wrap policy, name-style exceptions, gender policy, punctuation policy — see glossary-template.csv
- [ ] Every number in source present in target — no invented numbers
- [ ] Concatenated numbers decoded and read fully before claiming any loss
- [ ] Zero leftover old term forms
- [ ] Zero violations of the recorded digit system (default: 0-9; Eastern digits only if explicitly chosen in the glossary as a project-level setting)
- [ ] Zero spaces before punctuation
- [ ] Zero double spaces
- [ ] Every KEY maps to exactly ONE target string
- [ ] Identical source text under DIFFERENT keys translates differently ONLY with a verified context reason, recorded in the translation memory (file | key | reason)
- [ ] No Latin , ? ; inside Arabic sentences (outside copied tags/tokens)
- [ ] Zero bidi-override controls (U+202A-U+202E); isolates/RLM only per the recorded punctuation-policy
- [ ] Every counted/plural key carries all SIX Arabic forms (zero one two few many other) — or the recorded whole-sentence fallback where the engine format allows fewer
- [ ] Every remaining Latin entry justified (internal name / deliberate exception)

### Proper-noun decisions (Section 1 of SKILL.md)
- [ ] Every title/rank/place/book name has a recorded decision (translated vs transliterated)
- [ ] Ambiguous proper nouns were presented in ONE batch decision table (see SKILL.md 1.4) and approved once — not asked one by one
- [ ] Transliterated names with a possible translation were approved in the batch table, or changed per the user
- [ ] Transliterated place/book names were approved in the batch table BEFORE first use (see SKILL.md 1.4)
- [ ] Every unified look-alike pair was context-verified as the SAME entity (file | entry | line | neighbors); rejected pairs logged WITH their one-line reason
- [ ] Unification applied as ONE guarded pass (census of old forms = 0 across the whole corpus); execution may be split into declared, non-overlapping batches

### Length & display
- [ ] Over-long lines flagged (they break on auto-wrap and invert word order)
- [ ] No auto-wrap applied to any line containing a tag
- [ ] No auto-wrap at an assumed width — display width measured, not guessed
- [ ] Font glyph coverage verified (no □ boxes)

## Human checks (LQA)
- [ ] >=10% sample reviewed IN GAME, not in a spreadsheet
- [ ] Accuracy: meaning matches the source
- [ ] Consistency: terms match the glossary
- [ ] Tone: character voice preserved
- [ ] Cultural fit: sensitive content reviewed
- [ ] Display: text shown fully, no truncation, in all contexts
- [ ] Every note logged as: file | entry id | source | suggestion

## Delivery check
- [ ] Dry-run sample (50-100 entries) reviewed and signed off before the full build — REQUIRED on the first project and after any major change to tools or templates; recommended otherwise (see SKILL.md phase_8_5)
- [ ] Glossary updated; every new term registered before use
- [ ] Translation memory (loc/tm.csv) updated from approved batches
- [ ] Package: full Data + install/readme + reports + SHA1 recorded
- [ ] Previous version archived (never delete data)
- [ ] Master report updated
- [ ] Package archive delivered — and a direct link delivered ONLY on explicit user request (full game text is copyrighted; public redistribution needs consent)
- [ ] In-game testing NOT claimed unless it actually happened
