# שיעור 09 — לולאת הערכת תרגום

מטרת המטלה היא לבנות באמצעות Codex CLI לולאה להערכת תרגום על בסיס ארבעה טקסטים סינתטיים באנגלית בנושא שימוש בבינה מלאכותית בחינוך.

## מצב נוכחי

- ארבעת הטקסטים נמצאים בתיקייה `texts/`. הסקריפט `validate_texts.py` אימת שבכל טקסט יש 60–100 מילים.
- סביבת Python מקומית הוקמה ו־RapidFuzz נבדקה. התקנת התלויות עדיין חלקית. החבילות `sentence-transformers` ו־`matplotlib` טרם הותקנו.
- המודל `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` טרם הורד או נטען, וממד הווקטור הצפוי (384) טרם אומת.
- ניסוי התרגום טרם הורץ. התיקיות `runs/`, `results/`, `screenshots/` ו־`versions/` מיועדות לשלבי ההמשך.

לבדיקה חוזרת של הטקסטים ב־Windows, הריצו משורש הפרויקט:

```powershell
.\.venv\Scripts\python.exe validate_texts.py
```
