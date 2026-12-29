# شرح `arabic-csv-encoding` سطر بسطر

ملف واحد `fixcsv.py`، بايثون عادي من غير أي package، ومن غير إنترنت.

## الفكرة قبل الكود

ملف CSV فيه أسماء عربية جاي من بوابة حكومية أو من Excel قديم على ويندوز، غالباً مش UTF-8، هو **Windows-1256**. لما يتفتح في برنامج حديث بتشوف `ÃÍãÏ` أو `ط£ط­ظ…ط¯` بدل `أحمد`. والأسوأ إن الملف ساعات بيتحفظ مرتين: يتقرا بترميز غلط ويتكتب UTF-8، فالمشكلة بتتخزن في الملف نفسه، وكل اللي يقراه بعد كده بياخد نفس الغلط.

الحل المعتاد هو التخمين، والتخمين الغلط بيكسر الملف. الأداة دي بتقرا الـ bytes، وتقرر، وتقول اختارت ليه.

## الثوابت

```python
MOJIBAKE_CHARS = "§£¤¥©¨¦¬ÃØÙâ€ï»¿"
```

- الحروف دي مش موجودة في نص عربي سليم. لما تظهر، معناه إن حد قرا UTF-8 بترميز تاني. مثال: بايت `0xA7` (اللي هو جزء من الألف في UTF-8) بيتقري في Windows-1256 كـ `§`.
- القايمة دي هي كل معرفة الأداة بعلامات الخراب؛ مفيش regex ولا تخمين على الكلمات.

## `arabic_letters` و`markers`

```python
def arabic_letters(text):
    return sum(1 for character in text if "\u0600" <= character <= "\u06ff")
```

- `\u0600` لـ `\u06ff` هو نطاق الحروف العربية في Unicode. `sum(1 for ...)` بتعد الحروف من غير ليست وسيطة.
- الدالة دي هي مقياس "النص ده عربي فعلاً".

```python
def markers(text):
    return sum(1 for character in text if character in MOJIBAKE_CHARS)
```

- عدد علامات الخراب. `in` على نص بتدور على حرف واحد جواه.

## `decode_best` — أول قرار

```python
    try:
        return "utf-8-sig", data.decode("utf-8-sig"), False
    except UnicodeDecodeError:
        pass
```

- UTF-8 الأول، وبـ `utf-8-sig` عشان لو الملف فيه BOM (علامة Excel) تتشال من أول الحرف.
- لو الـ bytes بتتقرا UTF-8، يبقى هي UTF-8. الاحتمال إن بايتات عشوائية تطلع UTF-8 صحيح ضعيف جداً، والقاعدة دي بتوفر تخمين.

```python
    for encoding in ("cp1256", "cp1252"):
        try:
            text = data.decode(encoding)
        except UnicodeDecodeError:
            continue
        quality = arabic_letters(text) - 10 * markers(text)
```

- لو مش UTF-8، بنجرب الترميزين: 1256 (العربي، اللي البوابات المصرية بتستخدمه) و1252 (الغربي، اللي بيطلع منه `ÃÍãÏ`).
- `quality` بتفضل النص اللي فيه حروف عربية كتير وعلامات خراب قليلة. الوزن 10 على العلامة عشان علامة واحدة دليل قوي.
- `continue` لو الترميز رفض البايتات (فيه بايتات مش معرّفة في 1252 مثلاً).

```python
    if best is None:
        return "latin-1", data.decode("latin-1"), True
```

- `latin-1` هي الترميز الوحيد اللي بيقبل أي بايت، فهي شبكة الأمان الأخيرة. مفيش ملف بيوقف الأداة.

## `repair` — فك الترميز المزدوج

```python
    if not looks_broken(text):
        return None, text
```

- لو النص نضيف، مفيش حاجة نصلحها. الفحص قبل أي شغل.

```python
    for encoding in ("cp1256", "cp1252"):
        try:
            candidate = text.encode(encoding).decode("utf-8")
```

- الفكرة: النص الخربان هو UTF-8 اتقري بترميز غلط. فلو رجّعناه لترميزه الغلط (`encode`)، بنرجع للبايتات الأصلية، ولو قريناها UTF-8 (`decode`) بنرجع النص الصح.
- الاتنين في سطر واحد: `encode` بعدين `decode`، والنتيجة نص.

```python
        if not looks_broken(candidate) and arabic_letters(candidate) > 0:
            return encoding, candidate
```

- بنقبل الإصلاح لو النتيجة مالهاش علامات خراب وفيها عربي. الشرط التاني بيمنع إن نص إنجليزي يتقري غلط ويطلع فاضي.
- لو `encode` أو `decode` رفضوا، بنكمل للترميز التاني. لو الاتنين فشلوا، بنرجع النص زي ما هو — الأداة مش بتخترع حروف.

## `read_file`

```python
    notes = ["not valid UTF-8, read as %s" % encoding if guessed else "valid UTF-8"]
    if broken_by:
        notes.append("the text inside had been UTF-8 read as %s, and has been repaired" % broken_by)
    return fixed, encoding, "; ".join(notes)
```

- الدالة بترجع تلات حاجات: النص، الترميز، والملاحظة. الملاحظة هي اللي بتظهر للمستخدم، فبتقول الحقيقة كاملة: الملف كان إيه، وحصل فيه إيه.
- الفصل بين `decode_best` و`repair` مقصود: كل واحدة بتعمل قرار واحد، والاختبارات بتختبر كل واحدة لوحدها.

## `rows_of` و`report`

```python
def rows_of(text):
    return list(csv.reader(io.StringIO(text)))
```

- `csv.reader` بيتعامل مع علامات التنصيص والفواصل جوه الحقول، و`StringIO` بتحول النص لملف في الذاكرة عشان `csv` تقراه.

```python
        lines.append("  %d rows, %d columns" % (len(rows), max(len(row) for row in rows)))
```

- `max` على أطوال السطور، لأن بعض السطور ممكن تكون أقصر (سطر ناقص في الآخر).

## `fix`

```python
    csv.writer(buffer, lineterminator="\r\n").writerows(rows)
```

- بنكتب بـ `csv.writer` مش بإيدنا، عشان الحقول اللي فيها فاصلة تتحط بين علامات تنصيص صح.
- `\r\n` هي نهاية السطر اللي Excel على ويندوز بيتوقعها؛ `\n` لوحدها بتعمل سطور ملزوقة في بعض برامج قديمة.

```python
    with open(out, "w", encoding="utf-8-sig" if bom else "utf-8", newline="") as handle:
```

- `utf-8-sig` بتضيف BOM في الأول. من غير BOM، Excel على ويندوز بيفتح UTF-8 كأنه ترميز محلي ويرجع الحروف غلط تاني.
- `newline=""` شرط `csv` عشان ميحولش `\r\n` لـ `\n\n`.

## `main`

```python
    parser.add_argument("path")
    parser.add_argument("--fix", metavar="OUT")
    parser.add_argument("--bom", action="store_true")
```

- الوضع الافتراضي تقرير بس، ومفيش كتابة من غير `--fix`. `--bom` لوحدها مالهاش معنى، فمكتوب في الـ help إنها مع `--fix`.

## الـ tests

`test_fixcsv.py` فيه 11 اختبار بدون إنترنت، وكل واحد بيكتب البايتات اللي عايز يختبرها في ملف مؤقت:

- UTF-8 عادي، وWindows-1256 حقيقي (بيتكتب بـ `encode("cp1256")` مش بأرقام مكتوبة بإيد)، ونص خربان بيتصلح.
- الملف الإنجليزي العادي (ASCII) بيتقري من غير مشاكل.
- عدّ الحروف العربية وعلامات الخراب.
- `--fix` بيكتب ملف بيتقري بنفس النص، و`--bom` بيضيف BOM فعلاً.
- سطر فيه فاصلة جوه علامات تنصيص بيفضل حقل واحد.

## الفقرة اللي تقولها بصوت عالي

> أي حد في مصر اشتغل على بيانات جاية من بوابة حكومية أو من Excel قديم شاف الحروف العربية بتبقى رموز: `ÃÍãÏ` بدل `أحمد`. السبب إن الملف Windows-1256 مش UTF-8، وأحياناً حد قراه بترميز غلط وحفظه، فالمشكلة اتخزنت جوه الملف. الأداة دي بتقرا البايتات، وتقرر الترميز الصح، وتفك الترميز المزدوج لما يكون ممكن، وتكتب نسخة UTF-8 نظيفة بمقاس Excel، ومعاها BOM لو محتاج. وبتقول دايماً اختارت إيه وليه، عشان لو التخمين غلط يبان مش يتخبى.
