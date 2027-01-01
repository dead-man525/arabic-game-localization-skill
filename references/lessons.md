# Documented lessons — transferable, from real projects

Single copy of the lessons listed in SKILL.md §5. Read this file when: planning batch sizes,
planning a term-unification campaign, diagnosing drift or false-friend name pairs, or
troubleshooting length/wrap/glyph failures. Do not keep a second inline copy anywhere (two copies drift).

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
