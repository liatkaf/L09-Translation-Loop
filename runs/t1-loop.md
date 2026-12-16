# t1 — isolated translation and context leakage

The first three translation stages used three fresh Codex threads.
The same-session comparison resumed a separate thread that had seen the original.

| Call | Thread ID |
| --- | --- |
| fr | `01a27f7b-cfb3-7482-a19c-307cca9a5f49` |
| he | `01a27f7b-f7f0-7652-ba3d-9738eeccbb98` |
| en | `01a27f7c-1eb5-7801-9165-a413287d20a6` |
| context | `01a27f7c-40b0-7863-bf2a-385ec1e3b155` |
| resumed | `01a27f7c-40b0-7863-bf2a-385ec1e3b155` |

## Original

This study examines how AI-generated hints affect revision in a writing classroom. Learners received either questions from an AI assistant or comments written by an instructor. The analysis compared the specificity of revisions and the explanations learners gave for accepting suggestions. Learners who received questions explained their choices more often, while instructor comments led to more precise changes in evidence use. The findings suggest that the format of feedback influences which revision skills learners practice.

## French

Cette étude examine l’effet des pistes de réflexion générées par l’IA sur la révision des textes dans un cours de rédaction. Les apprenants ont reçu soit des questions formulées par un assistant d’IA, soit des commentaires rédigés par un enseignant. L’analyse a comparé le degré de précision des révisions et les explications données par les apprenants pour justifier leur acceptation des suggestions. Les apprenants ayant reçu des questions ont expliqué leurs choix plus souvent, tandis que les commentaires de l’enseignant ont conduit à des modifications plus précises dans l’utilisation des éléments de preuve. Les résultats suggèrent que la forme de la rétroaction influence les compétences en révision que les apprenants mettent en pratique.

## Hebrew

מחקר זה בוחן את השפעתם של כיווני חשיבה שמייצרת בינה מלאכותית על שכתוב טקסטים בקורס כתיבה. הלומדים קיבלו שאלות שניסח עוזר בינה מלאכותית או הערות שכתב מורה. הניתוח השווה בין הקבוצות את מידת הדיוק של התיקונים ואת ההסברים שנתנו הלומדים כדי לנמק את החלטתם לקבל את ההצעות. הלומדים שקיבלו שאלות הסבירו את בחירותיהם לעיתים קרובות יותר, ואילו הערות המורה הובילו לשינויים מדויקים יותר בשימוש בראיות. הממצאים מצביעים על כך שצורת המשוב משפיעה על מיומנויות השכתוב שהלומדים מיישמים בפועל.

## Final English (blind)

This study examines the impact of AI-generated prompts for reflection on text revision in a writing course. Learners received either questions formulated by an AI assistant or comments written by a teacher. The analysis compared the two groups in terms of the accuracy of their revisions and the explanations learners provided to justify their decisions to accept the suggestions. Learners who received questions explained their choices more frequently, whereas the teacher’s comments led to more precise changes in the use of evidence. The findings suggest that the form of feedback influences the revision skills learners apply in practice.

## Final English (same session)

This study examines how AI-generated prompts for reflection affect text revision in a writing course. Learners received either questions formulated by an AI assistant or comments written by a teacher. The analysis compared the two groups in terms of the precision of their revisions and the explanations learners gave to justify their decision to accept the suggestions. Learners who received questions explained their choices more often, while the teacher’s comments led to more precise changes in the use of evidence. The findings suggest that the format of feedback influences which revision skills learners put into practice.

### Edits from original: Final English (blind)

- replace: how → the impact of
- replace: hints affect → prompts for reflection on text
- replace: classroom. → course.
- replace: from → formulated by
- replace: an instructor. → a teacher.
- replace: specificity → two groups in terms
- insert: ∅ → the accuracy of their
- replace: gave for accepting → provided to justify their decisions to accept the
- replace: often, while instructor → frequently, whereas the teacher’s
- replace: evidence use. → the use of evidence.
- replace: format → form
- replace: which → the
- insert: ∅ → apply in

Levenshtein: 0.7118. Cosine: 0.9120.

### Edits from original: Final English (same session)

- replace: hints → prompts for reflection
- insert: ∅ → text
- replace: classroom. → course.
- replace: from → formulated by
- replace: an instructor. → a teacher.
- replace: specificity → two groups in terms
- insert: ∅ → the precision of their
- replace: for accepting → to justify their decision to accept the
- replace: instructor → the teacher’s
- replace: evidence use. → the use of evidence.
- insert: ∅ → put into

Levenshtein: 0.7583. Cosine: 0.9086.
