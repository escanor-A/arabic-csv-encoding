# arabic-csv-encoding

Read an Arabic CSV whose letters came out as symbols, and write it back as UTF-8.

```bash
python fixcsv.py example-broken-export.csv
```

```
example-broken-export.csv
  encoding: utf-8-sig (valid UTF-8; the text inside had been UTF-8 read as cp1256, and has been repaired)
  3 rows, 3 columns
  first row: الاسم, المدينة, الدرجة
  second row: أحمد علي, الفيوم, 85
```

```bash
python fixcsv.py example-broken-export.csv --fix clean.csv --bom
```

```
example-broken-export.csv -> clean.csv
  encoding: utf-8-sig (valid UTF-8; the text inside had been UTF-8 read as cp1256, and has been repaired)
  3 rows written as UTF-8 with a BOM
```

A real Windows-1256 file prints `encoding: cp1256 (not valid UTF-8, read as cp1256)` instead, and is converted the same way.

## The problem

A CSV of Arabic names exported from an Egyptian government portal, an old Access database or Excel on a Windows machine is often **Windows-1256**, not UTF-8. Opened in a modern program it shows `ÃÍãÏ` or `ط£ط­ظ…ط¯` instead of `أحمد`. Worse, the file is sometimes saved twice: first read with the wrong encoding and then written as UTF-8, so the symbols become permanent and every later reader inherits them.

Guessing is the usual fix, and guessing wrong corrupts the file. This tool reads the bytes, decides what they are, and says why.

## What it does

- Tries UTF-8 first. Valid UTF-8 is taken as UTF-8, because bytes that happen to be valid multi-byte UTF-8 are almost never anything else.
- If the bytes are not UTF-8, decodes them as Windows-1256 and as Windows-1252, and keeps the one that yields Arabic letters instead of stray symbols.
- Looks for the marks of a double encoding (`§`, `Ã`, `Ø`, `Ù`, `ï»¿`) and, when the text is recoverable, undoes it: the text is re-encoded to the encoding that broke it and read back as UTF-8.
- `--fix` writes a clean UTF-8 copy, with `\r\n` line endings and the quoting Excel expects, and `--bom` adds the byte-order mark that makes Excel on Windows open UTF-8 as UTF-8.
- Prints the row count, the column count and the first two rows, so you can see at a glance whether the letters are right.

## What it does not do

- It does not read `.xlsx` or `.xls`. Save as CSV first.
- It does not fix a file where the wrong encoding lost bytes for good: when a UTF-8 file was read as Windows-1252, some bytes have no character there and are already gone. The tool then reports the encoding it found and leaves the text alone rather than inventing letters.
- It does not decide which columns are names or numbers, and it does not clean the content: only the encoding.
- Detection is a heuristic, and the report always says what it decided and why, so a wrong guess is visible instead of silent.

## Files

- `fixcsv.py` - the tool, standard library only.
- `test_fixcsv.py` - 11 tests, no network, no sample files needed: each test writes the bytes it wants to test.
- `example-broken-export.csv` - a small file in the state a portal export often reaches you in: UTF-8 that was once read as Windows-1256 and saved again. Open it on GitHub and the letters are symbols; the tool puts them back.

## Run the tests

```bash
python -m unittest -q test_fixcsv
```
