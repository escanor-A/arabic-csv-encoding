#!/usr/bin/env python3
"""Make an Arabic CSV readable: find its encoding, and write it as UTF-8.

    python fixcsv.py students.csv
    python fixcsv.py students.csv --fix clean.csv --bom

Egyptian portals and older Excel files still export Windows-1256, and a UTF-8 file
opened as Windows-1256 turns "أحمد" into "ÃÍãÏ". This reads the bytes, picks the
decoding that produces Arabic letters instead of symbols, repairs text that was
double-encoded, and writes a UTF-8 file that opens correctly.
"""

import argparse
import csv
import io
import sys

# Characters that do not belong in an Arabic CSV; when they show up, the text was
# read with the wrong encoding somewhere earlier.
MOJIBAKE_CHARS = "§£¤¥©¨¦¬ÃØÙâ€ï»¿"


def arabic_letters(text):
    return sum(1 for character in text if "\u0600" <= character <= "\u06ff")


def markers(text):
    return sum(1 for character in text if character in MOJIBAKE_CHARS)


def looks_broken(text):
    return markers(text) > 0


def decode_best(data):
    """Return (encoding, text, whether the bytes were not valid UTF-8)."""
    try:
        return "utf-8-sig", data.decode("utf-8-sig"), False
    except UnicodeDecodeError:
        pass

    best = None
    for encoding in ("cp1256", "cp1252"):
        try:
            text = data.decode(encoding)
        except UnicodeDecodeError:
            continue
        quality = arabic_letters(text) - 10 * markers(text)
        if best is None or quality > best[0]:
            best = (quality, encoding, text)
    if best is None:
        return "latin-1", data.decode("latin-1"), True
    return best[1], best[2], True


def repair(text):
    """Undo a double encoding. Returns (encoding it was broken by, fixed text)."""
    if not looks_broken(text):
        return None, text
    for encoding in ("cp1256", "cp1252"):
        try:
            candidate = text.encode(encoding).decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            continue
        if not looks_broken(candidate) and arabic_letters(candidate) > 0:
            return encoding, candidate
    return None, text


def read_file(path):
    """The text of the file, the encoding it was read with, and a note on what happened."""
    with open(path, "rb") as handle:
        data = handle.read()
    encoding, text, guessed = decode_best(data)
    broken_by, fixed = repair(text)

    notes = ["not valid UTF-8, read as %s" % encoding if guessed else "valid UTF-8"]
    if broken_by:
        notes.append("the text inside had been UTF-8 read as %s, and has been repaired" % broken_by)
    return fixed, encoding, "; ".join(notes)


def rows_of(text):
    return list(csv.reader(io.StringIO(text)))


def report(path):
    text, encoding, note = read_file(path)
    rows = rows_of(text)
    lines = ["%s" % path, "  encoding: %s (%s)" % (encoding, note)]
    if rows:
        lines.append("  %d rows, %d columns" % (len(rows), max(len(row) for row in rows)))
        lines.append("  first row: %s" % ", ".join(rows[0]))
        if len(rows) > 1:
            lines.append("  second row: %s" % ", ".join(rows[1]))
    else:
        lines.append("  the file is empty")
    return "\n".join(lines)


def fix(path, out, bom):
    text, encoding, note = read_file(path)
    rows = rows_of(text)
    buffer = io.StringIO()
    # Excel expects CRLF line endings, and csv handles the quoting.
    csv.writer(buffer, lineterminator="\r\n").writerows(rows)

    with open(out, "w", encoding="utf-8-sig" if bom else "utf-8", newline="") as handle:
        handle.write(buffer.getvalue())

    return ("%s -> %s\n  encoding: %s (%s)\n  %d rows written as UTF-8%s"
            % (path, out, encoding, note, len(rows), " with a BOM" if bom else ""))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read and fix the encoding of an Arabic CSV.")
    parser.add_argument("path", help="the CSV to look at")
    parser.add_argument("--fix", metavar="OUT", help="write a clean UTF-8 copy here")
    parser.add_argument("--bom", action="store_true",
                        help="with --fix, start the file with a BOM so Excel on Windows reads it as UTF-8")
    args = parser.parse_args(argv)

    if args.fix:
        print(fix(args.path, args.fix, args.bom))
        return 0
    print(report(args.path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
