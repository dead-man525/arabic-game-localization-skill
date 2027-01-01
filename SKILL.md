---
name: game-arabic-localization
description: General skill for localizing ANY game's text into Arabic — UI, dialogue, books, item/place/title names. Use for: extracting game strings, building a binding glossary, batch-approving proper-noun decisions (transliterations never proceed silently), translating with context, protecting placeholders/tags, unifying terms across thousands of entries, running automated QA, handling RTL/gender/plurals, and packaging a testable build. NOT specific to any single game. Arabic triggers (use when the user asks in Arabic): تعريب الألعاب، تعريب لعبة، ترجمة نصوص لعبة إلى العربية، مسرد مصطلحات، حماية الوسوم، فحص جودة التعريب، تعريب Skyrim والمودات، أسماء الأماكن والمناصب.
license: MIT
compatibility: Works with any agent that reads/writes plain-text game files. scripts/ need Python 3.8+ (stdlib only). phase_1_5 needs the game engine itself for the readiness check.
---

# Game Text Localization into Arabic — GENERAL SKILL

This skill localizes **any** game's text into Arabic. It teaches **principles and
decision rules**, not one game's lore. Examples below are illustrative only —
apply the RULE, not the example.

> **ملخص عربي للقواعد الصلبة (النص الإنجليزي أدناه هو المرجع التفصيلي):**
> 1) المعنى والأرقام والتواريخ من ملف اللغة المصدر؛ أما العرض ومواقع الوسوم فمن البايتات
>    المخزّنة كما يقرؤها المحرك — ولا يُدقَّق وسم أو رقم عبر مخرَج دالة فكّ عرض.
> 2) الوسوم والمتغيرات تُنسخ حرفيًا وبالعدد نفسه، والأسطر غير المعدّلة تُنسخ بايتًا بايت.
> 3) لا تثبيت لأي مصطلح قبل اعتماده في جدول اعتماد واحد (دفعة واحدة)، والمرفوض يُسجَّل مع سببه.
> 4) حدود الطول تُقاس لكل مشروع ولكل عنصر واجهة — لا ثوابت عالمية، ولا لفّ آلي لسطر فيه وسم.
> 5) لا حذف بيانات (كل نسخة تُؤرشف)، ولا رفع علني إلا بإذن صريح (النصوص محفوظة بحقوق الناشر)، ولا ادعاء اختبار داخل اللعبة لم يحدث.

---

## 0.1 READING PROTOCOL ★ (do this at every session start)

```yaml
- FIRST (when building or extending a project glossary): open references/glossary-template.csv — it is the START of every project glossary. Copy it, then extend it.
- BEFORE BUILD : open references/qa-checklist.md — run every check it lists; all automated checks must reach zero.
- AUTOMATED   : EXECUTE scripts/qa_check.py (original vs modified), scripts/glossary_validate.py (on the
  glossary) and scripts/tokenize.py (protect before translation, restore after). Run them — never
  re-implement them per project; scripts/selftest.py must pass after any change to scripts/.
- NEVER  : rely on memory of these two files. They are the source of truth.
```

---

## 0. CORE PRINCIPLES (non-negotiable)

```yaml
P1_source_of_truth: "MEANING, NUMBERS, DATES: the ORIGINAL source-language file is the only truth.
    RENDERING, TAG POSITIONS, storage conventions: the stored bytes AS THE ENGINE READS THEM
    are the truth. Never audit tags or numbers through a display-decoder's output — the inverse
    reorders tags and digits (a healthy stored line reads broken; a broken one reads healthy)."
P2_placeholders: "Tags and variables are copied VERBATIM, same count. Never translate, rename, or drop them."
P3_no_fragment_assembly: "Never build sentences from fragments in code. One full sentence with named variables."
P4_no_key_translation: "Never translate keys, IDs, file names, or internal identifiers."
P5_byte_copy_untouched: "Lines you did not change are copied byte-for-byte. Re-encoding can corrupt glyph rendering.
    BYTE RULES: never change a file's encoding or newline style (CRLF/LF); never introduce a BOM;
    patch the original file IN PLACE — never regenerate it from a working export (see phase_2)."
P6_never_delete: "Archive every version. Rollback must always be possible."
P7_never_claim_tested: "Never say 'tested in game' unless the user actually tested it."
P8_machine_translation_is_draft: "Machine output is a draft until a human reviews it."
P9_glossary_first: "Build and bind the glossary BEFORE translating. New term -> register it in the approved glossary BEFORE first use; only an APPROVED entry may lock a term."
```

---

## 1. THE NAME DECISION FRAMEWORK  ★ (most important section)

Every proper noun in a game — titles, ranks, places, books, items, factions,
characters — goes through this decision tree. **Do not default to transliteration
or translation; decide per term, and record the decision in the glossary.**

### 1.1 Titles & Ranks (king, CEO, duke, Jarl, chief, captain...)

```yaml
STEP_1_can_it_be_translated:
  YES -> TRANSLATE to the natural Arabic equivalent.
         king  -> ملك
         CEO   -> رئيس تنفيذي
         queen -> ملكة
  NO (no clear Arabic equivalent exists) -> TRANSLITERATE (write the sound in Arabic letters)
         AND ADD TO THE BATCH DECISION TABLE (see 1.4) — no silent transliteration, even for titles.
         duke  -> دوق
         Jarl  -> يارل   (a culture-specific rank with no Arabic counterpart;
                          attested variants يارل/جارل — the project glossary's approved form wins)

STEP_2_translation_gives_weird_or_wrong_meaning:
  -> TRANSLITERATE instead, BUT ONLY INTO THE BATCH DECISION TABLE (see 1.4).
     Never silently choose transliteration when a translation exists but feels off.
     Ask in the batch: "This title translates to X, which reads strangely. Transliterate to Y instead?"
```

### 1.2 Books, Memoirs, Places, and Other Proper Names

```yaml
STEP_1_can_it_be_translated:
  YES -> TRANSLATE it.
         "Black Stone Town" -> بلدة الحجر الأسود
         "Iron Mountain"    -> الجبل الحديدي
  NO (translation has no meaning / is not a real name) -> TRANSLITERATE
         AND ADD TO THE BATCH DECISION TABLE (see 1.4).
         invented fantasy names with no semantic content -> write the sound in Arabic letters.

STEP_2_after_transliterating_place_or_book_names:
  -> ADD TO THE BATCH DECISION TABLE (see 1.4): adopt the AI's transliteration as-is, or change it?
     Record the final choice in the glossary. Never finalize a transliterated
     proper name without the user's sign-off.
```

### 1.3 Universal rules for ALL proper nouns

```yaml
- Record EVERY decision in the glossary: term | source | chosen Arabic | type (translated/transliterated) | approved_in (batch id / date / user sign-off) | note.
- Consistency beats brilliance: once a term is approved, use it EVERYWHERE, in every file, every batch.
- When several translations are possible: the FIRST APPROVED translation wins and is locked (see 1.4) — never the first string to appear. Never vary after approval.
- Internal/code names (e.g. BrowsMaleHumanoid01, AudioTemplateWolf) are NEVER translated — invisible to players.
- Some games ship deliberate exceptions (a conlang, a song, a developer string). Respect them; do not "fix" them.
- APPROVAL IS THE TRIGGER FOR LOCK: a term is only locked once the user approves it (in the batch table or by sign-off). No lock, no consistency.
- NO SILENT TRANSLITERATION: every term written as transliteration (title, rank, place, book, item, faction...) is presented in the batch decision table for one-time approval. A transliterated term is never locked without approval, not even a title.
```

### 1.4 Batch approval — the DEFAULT for many names  ★

In any game with MANY proper nouns (hundreds or thousands), never ask one name at a time. Instead:

```yaml
1_collect:  walk every proper noun; assign the rule, the type (translated/transliterated) and the reasoning per entry.
2_table:    present ONE decision table to the user:
            | # | term (source) | proposed Arabic | type | why | status |
            status starts as "proposed" for every row.
3_approve_once: the user marks rows Approve / Change / Skip — most rows are accepted as-is; only exceptions need per-row editing.
4_lock:     on approval, write the rows into the glossary (source -> Arabic) and lock them. Until approval, they are NOT locked.
5_exceptions: reserve single, per-name questions ONLY for a genuinely ambiguous case that cannot be resolved from the batch — one specific name, never the routine.
6_rejected_log: every row marked Skip/Change MUST carry a one-line reason, persisted with the
            table. Rejected look-alike pairs are usually TWO DIFFERENT ENTITIES, not drift
            (attested cases: Secunda the moon ≠ a verb typo; the "Retching Netch" tavern ≠
            the Reach region; Thorald / Thorbald / Thorbad = three distinct characters).
            Without the reason on record, a later agent re-proposes the same wrong unification.
```

Approval happens ONCE (one table). Application is ONE logically guarded pass: its END STATE is
verified by a census (zero old forms left anywhere). Execution MAY be split into declared,
non-overlapping entry-list batches (phase_6) — splitting the WORK is fine, splitting the END
STATE is not: partial application leaves the corpus mixed (one name in four spellings across
files), which is how drift accumulates in the first place.

Never present an endless series of individual questions for hundreds of names. The workflow is: table once, review once, lock once.

---

## 2. WORKFLOW (10 phases — follow in order)

```yaml
phase_1_inventory:
  - Count total entries; count Arabic / Latin / empty.
  - Sample the Latin: most is usually internal names -> do NOT translate.
  - Priority: menus first (makes the game navigable), then item names, then books, then dialogue (largest).

phase_1_5_engine_readiness:   # GATE — before ANY glossary work or translation
  - Inject 20-50 real-looking Arabic lines (pseudo-localization) into an UNTRANSLATED build,
    including lines with tags in position and counted/plural strings.
  - Verify IN GAME: letters join (shaping) and are not disconnected/reversed; direction reads RTL;
    no □ missing-glyph boxes; nothing truncated; tags survive; the plural selector does not break.
  - If shaping/RTL fails: STOP. Fix rendering first (font/plugin/engine) — translating into an
    engine that cannot draw Arabic wastes the entire effort.
  - One-time gate per project; re-run after any engine/font change. Record engine, font and
    verdict in the project report.

phase_2_extract:
  - Export all strings to a reviewable format (CSV/JSON) with: key, source text, CONTEXT (where shown, who speaks), length limit, meaning of each variable.
  - The export is a WORKING COPY for translation and review only. The original game file is the
    source of truth: apply final changes by patching the original IN PLACE — never regenerate it
    from the export (a re-serializer changes escaping, key order and untouched bytes).
  - Context is MANDATORY per entry. Dialogue is translated as whole conversations (neighboring lines included).

phase_3_glossary:
  - Build BEFORE translating. Apply Section 1 decision framework to every proper noun.
  - Mark explicitly with the glossary type enum: translated / transliterated / never-translate
    (internal ids and deliberate engine exceptions — §1.3) / exception.
  - Record the project-level settings in the glossary as _project_meta rows, one per setting
    (digits=0-9|arabic-indic, wrap policy, name-style exceptions, gender policy, punctuation policy).

phase_4_placeholder_protection:   # BEFORE translation — never after
  - Replace every tag/variable with an inert token before translation; restore after —
    mechanically: scripts/tokenize.py protect -> translate -> restore (its count verification is part of QA).
  - Every token in source MUST appear the SAME COUNT in target. Missing/extra = hard error.
  - Reordering a token's position is allowed (Arabic may invert sentence order). Renaming is forbidden.
  - Check open/close tag balance (<b>...</b>). Compare against errors already in the source so you don't flag inherited ones.

phase_5_translate:   # runs on PROTECTED text only — never on raw strings with live tags
  - Translate the token-protected strings produced in phase_4.
  - Contextual, never literal. Polysemous words translate by MEANING, not dictionary default.
  - Idioms are localized, not translated word-for-word.
  - Text must read as if written in Arabic originally — no translation smell.
  - Preserve each character's voice through vocabulary, not dialect.

phase_6_batch_unification:
  - After initial translation, unify mechanically in small auditable batches:
    terms | dates | names | visible UI text | mechanical fixes (digits/spaces) | duplications.
  - Each batch = an explicit entry list (file + id). NEVER blind global find-replace.
  - Unify by KEY, not by source text: identical source strings under DIFFERENT keys may
    legitimately translate differently by context (Open = افتح for a button vs مفتوح for a
    state; Save = احفظ vs توفير). Verify context before unifying, and record every intentional
    split (file | key | reason) in the translation memory.

phase_7_automated_qa:   # run before EVERY build
  - Run references/qa-checklist.md IN FULL (automated + human + delivery sections).
  - Execute scripts/qa_check.py over the whole project (original vs modified) and attach its report
    to the build; every ERROR must be fixed before proceeding.
  - Do NOT re-list the checks here — that reference is their SINGLE source of truth.
  - Do NOT pass a build with any unchecked item or any non-zero check.

phase_8_human_lqa:
  - Sample >=10% reviewed IN GAME, not in a spreadsheet.
  - Check: accuracy, consistency, tone, cultural fit, no truncation.
  - Log every note as: file | entry id | source | suggestion -> merge into translation memory.

phase_8_5_dry_run:   # recommended on the FIRST project / major change — before the full build
  - Apply the pipeline to 50-100 entries (the hardest class of entries), review the result,
    confirm the glossary and QA checks hold up, THEN scale to the full file.
  - Do NOT scale to the full corpus until the small sample is signed off.

phase_9_build_and_package:
  - Build from the approved base, never from a hand-edited copy.
  - One package: full Data folder + install/readme (install + rollback steps) + review reports.
  - Record size + SHA1 + entry count. Deliver the package as an archive.
  - Upload (and deliver any direct link) ONLY on the user's explicit request.
    Never upload silently: full game text is copyrighted — public redistribution needs
    the user's explicit consent; otherwise deliver the archive locally for the user to
    share privately.

phase_10_archive_and_track:
  - Archive every version. Update the master report with each package. Keep a remaining-work inventory.
```

---

## 3. ARABIC-SPECIFIC RULES (apply to ANY game)

```yaml
direction_bidi:
  - Arabic is bidirectional. Latin names/numbers inside Arabic text can reorder punctuation.
  - Exactly ONE space between an Arabic word and an adjacent number or Latin name.
  - Test mixed strings (Latin names, parentheses, percentages, ranges).

punctuation_and_bidi:
  - Arabic sentences use Arabic punctuation: ، ؛ ؟ — Latin , ? ; inside Arabic sentences is an
    error (except inside copied tags/tokens or deliberate engine strings).
  - Percent sign follows the recorded digits policy: % with Western digits, ٪ with Eastern digits.
  - FORBIDDEN: bidi-override controls (U+202A-U+202E) anywhere in translated text.
  - Directional isolates (U+2066-U+2069) or RLM/LRM are allowed around dynamic slots that may
    receive Latin text/numbers; they are invisible characters and are EXEMPT from token/number
    QA comparisons. Record the choice as `punctuation-policy` in _project_meta.
  - Parentheses mirror visually in RTL: verify mixed strings like "Ali (HP: 12)" render with
    brackets on the correct side.

typography:
  - NEVER letter-spacing on Arabic — it breaks cursive joins.
  - Diacritics: light, on NEW names only — never full-text vocalization.
  - Fonts: designed for screens; verify glyph coverage (missing glyph = □ box).

gender:
  - Arabic marks gender in verbs/adjectives. Decide EARLY: masculine default, or neutral rephrase ("عليك أن..." instead of "يجب عليك/عليكِ").
  - If the player character is customizable: plan BOTH forms in the string table from the start.

plurals:
  - Arabic has SIX plural forms (zero, one, two, few 3-10, many 11-99, other). English has two.
  - Many games expect only two and break in Arabic. Use whole-sentence messages with plural selectors, never fragment assembly.
  - ENGINE FALLBACK: if the engine supports fewer forms, do NOT jam six strings into two slots —
    rewrite to whole-sentence messages that stay correct for every count (consistent with P3), and
    record the fallback as a project setting. QA still requires six forms wherever the format allows them.

digits_and_dates:
  - DEFAULT POLICY: Western digits (0-9) — the standard in games. Use 0-9 everywhere by default.
  - EXCEPTION: Eastern Arabic-Indic digits are allowed ONLY when the user explicitly chooses them
    for a market/project. One system, chosen once at glossary time and RECORDED as a project-level
    setting row in the project row of the glossary. The QA check enforces THAT recorded system.
  - Concatenated numbers are NOT missing numbers — decode and read the full line before claiming loss.
  - Mirrored/split dates: the SOURCE file is the reference, never the stored form.
  - Unify date format across all text.

register_diglossia:
  menus_UI_subtitles: "simplified MSA"
  epic_high_fantasy_narration: "higher MSA"
  modern_NPC_dialogue: "regional dialect only if the game calls for it"
  books_in_game: "full MSA, complete sentences"
  lists_and_items: "short nominal phrases, no verbs where possible"
  rule: "simplified MSA with common words — حقيبة not محفظة. No dialect, no archaism."

cultural_sensitivity:
  - Religion, modesty, alcohol, pork, gambling-like mechanics, loot boxes: extra review; may be regulated or blocked in some markets.
  - Review with a local consultant BEFORE launch, not after complaints.
```

---

## 4. LENGTH & EXPANSION

```yaml
- Arabic may expand or shrink text noticeably vs English (roughly 20-30% in typical cases — a heuristic, not a universal constant). Never assume equal length.
- There is NO universal line-length constant. MEASURE the real display width for THIS
  project (engine + font + layout: what the game actually renders per line), then flag
  lines above that limit. Two limits may coexist: one for dialogue/subtitles, one for
  books/long-form text — measure each separately.
- Example from one project (NOT a rule): a first-guess start was 90 chars for dialogue-ish
  text and ~42 chars for a book's display width — both found by measuring, never assumed.
- NEVER auto-wrap a line containing a tag.
- NEVER auto-wrap at a fixed assumed width. The fatal error was trimming at an unmeasured width
  (one project auto-wrapped books at 70 and inverted the visual word order). Measure first.
- Split the sentence instead of lengthening it. Never shorten at the cost of meaning in dialogue.
```

---

## 5. DOCUMENTED LESSONS (transferable — from real projects)

```yaml
- "Long lines break on auto-wrap and invert word order -> shorter sentences + QA warning over the MEASURED line limit."
- "Missing glyphs in the font render as □ boxes -> check glyph coverage against the font at every build."
- "Alias/variable tags confuse quest text -> special handling with clear surrounding phrasing."
- "A term-unification campaign AFTER accumulation (>400 edits) is painful -> unify early."
- "A full Arabic project died from sheer workload -> fixed batch size + translation memory for sustainability."
- "Concatenated numbers are not missing data -> decode before claiming loss."
- "MEANING, NUMBERS, DATES: the source file is the reference. RENDERING and TAG POSITIONS: the stored bytes as the engine reads them — never audit tags/numbers through a display-decoder's output."
- "Untouched lines are copied byte-for-byte — re-encoding alters glyph rendering."
- "Human literary review is the real bottleneck — no tool replaces it."
- "Never claim in-game testing that did not happen."
- "Community localization thrives on player bug reports in a fixed format: id | source | suggestion."
- "Embedding glyphs in the game's own font file avoids conflicts with font mods; too many font libraries cause crashes — cap at 3."
- "Unify creature/item names with morphological rules, not per-name improvisation."
- "Edit-distance-1 name pairs in a large corpus are ~99% inflection noise, and dozens are FALSE
  FRIENDS — two different entities one letter apart. Context-check EVERY pair
  (file | entry | line | neighbors) before any unification batch; log rejections with reasons."
- "A legacy corpus translated before the glossary existed gets a unification campaign: census every
  form -> context-verify pairs -> ONE approval table -> a single guarded application pass (the
  re-encoder must reproduce untouched bytes exactly) -> gates proving nothing outside the declared
  entries changed."
```

---

## 6. DELIVERY CHECKLIST

```yaml
- Run references/qa-checklist.md IN FULL (automated + human + delivery sections) before every
  build. It is the SINGLE source of truth for the checklist — this section deliberately does
  NOT re-list it: a duplicated checklist drifts. The automated checks are enforced by executing
  scripts/qa_check.py (exit code must be 0). The hard invariants those checks enforce
  (archive-before-build, SHA recorded, no silent upload, no untested claims) are NEVER waived.
```

---

## 7. GLOSSARY TEMPLATE (SHAPE — replace with project terms)

Use `references/glossary-template.csv` — the SINGLE source of truth for the glossary SHAPE
(columns: `key,source,arabic,type,approved_in,note`; `type` ∈ translated | transliterated |
never-translate | exception | project-setting). Its rows are ILLUSTRATIVE EXAMPLES, never
binding decisions — start the project glossary with the `_project_meta` rows (project-level settings,
ONE ROW PER SETTING: setting name in `source`, value in `arabic` — digits system, wrap policy,
name-style exceptions, gender policy, punctuation policy), then REPLACE every example row with
THIS PROJECT'S actual terms before approval. Every example row says `template-example` in approved_in — an
unapproved placeholder, never a lockable decision. Never maintain a second inline copy here (two copies drift).

---

## 8. SOURCES

```yaml
- "Claude-Code-Game-Studios 'localize' skill (GitHub) — mode structure: scan/extract/validate/qa"
- "game-arabizer (GitHub: 6afe) — Arabic game pipeline: placeholder protection, 70+ term glossary, QA flags, 45 dialects"
- "arabic-pseudo-loc (GitHub: huroofloc) — Arabic pseudo-localization, six plural forms, shaping"
- "Industry guides: generalistprogrammer.com, observer.games, dev.to (klprism, gtelocalize), gamedevblocks.com, etranslationservices.com"
- "Godot official docs: internationalizing_games"
- "Real project experience: a full Skyrim Arabic localization (92,724 entries) + lessons from 10 community localization projects (Chinese, Japanese, Arabic)"
```

---
# END. Apply the RULES, not the examples. When proper-noun treatment is ambiguous at scale, collect into the BATCH DECISION TABLE (see 1.4). Reserve a per-name question for ONE genuinely ambiguous case only. Use references/glossary-template.csv before building the glossary and references/qa-checklist.md before every build.
