# Approval table — filled example (shape only)

Copy the SHAPE for your project. Every transliterated term and every contested translation passes
through ONE table like this (SKILL.md §1.4). Status flow: proposed -> approved / changed / rejected.
Rejected rows MUST carry a one-line reason — the reason is what stops a later agent from
re-proposing the same wrong unification. After approval: write approved rows into `loc/glossary.csv`
with `approved_in` = batch id/date, and log rejected proposals into `loc/rejections.csv`.

| # | term (source) | proposed Arabic | type | why | status |
|---|---|---|---|---|---|
| 1 | king | ملك | translated | natural Arabic equivalent exists | approved |
| 2 | Jarl | يارل | transliterated | culture-specific rank, no Arabic counterpart; variants يارل/جارل — the approved form wins | approved |
| 3 | Black Stone Town | بلدة الحجر الأسود | translated | compositional place name — translation keeps the meaning | approved |
| 4 | Darkmoor | داركمور | transliterated | invented name with no semantic content to translate | approved |
| 5 | Thieves' Guild | العصابة اللصوصية | translated | first proposal read like a criminal record — changed in review | changed -> تحالف اللصوص, approved |
| 6 | Secunda (moon) | سيكوندا | transliterated | distinct entity — NOT a typo of another term | approved |
| 7 | Retching Netch (tavern) ↔ Reach (region) | — | — | proposed unification of a look-alike pair | rejected — tavern ≠ region, two different entities (reason logged in rejections.csv) |
| 8 | Thorbald | ثوربالد | transliterated | distinct character from Thorald/Thorbad — edit-distance-1 false friends, context-verified | approved |
