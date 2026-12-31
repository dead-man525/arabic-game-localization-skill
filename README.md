# Game Arabic Localization — مهارة تعريب نصوص الألعاب

مهارة وكيل (Agent Skill) لتعريب نصوص الألعاب إلى العربية: سير عمل كامل من استخراج
النصوص إلى بناء الحزمة والتحقق، مبنية على خبرة مشاريع تعريب حقيقية وأدبيات الصناعة.

## المحتوى

| الملف | الوصف |
|---|---|
| `SKILL.md` | المهارة الكاملة: القواعد الصلبة، سير العمل (10 مراحل)، قواعد العربية، حدود الطول، الدروس الموثقة |
| `references/qa-checklist.md` | قائمة فحص جودة التعريب (آلية + بشرية + تسليم) |
| `references/glossary-template.csv` | قالب مسرد مصطلحات EN→AR جاهز للاستخدام |

## التثبيت

```bash
npx skills add <owner>/<repo>@game-arabic-localization
```

## ما تغطيه المهارة

- استخراج النصوص وبناء المسرد قبل الترجمة
- حماية الوسوم والمتغيرات (`%s` `{0}` `<br>` …) بنفس العدد
- دفعات توحيد آلية: مصطلحات، تواريخ، أسماء، إصلاحات ميكانيكية
- فحص QA آلي: وسوم، أرقام، اتساق، طول، تغطية محارف الخط
- قواعد العربية: RTL، الجنس، صيغ الجمع الست، الأرقام والتواريخ، السجل اللغوي
- دروس موثقة من تعريب سكايرم العربي (92,724 مدخلًا) و10 مشاريع تعريب أخرى

## المصادر

- مهارة `localize` — Claude-Code-Game-Studios (GitHub)
- أداة `game-arabizer` — 6afe (GitHub): خط عربي للألعاب
- أداة `arabic-pseudo-loc` — huroofloc (GitHub)
- أدلة صناعة التعريب: generalistprogrammer.com، observer.games، dev.to، gamedevblocks.com
- وثائق Godot الرسمية: internationalizing_games
- خبرة مشروع تعريب سكايرم العربي: STYLE_AR.md، TERMS_AR.csv، RESEARCH_LESSONS.md
