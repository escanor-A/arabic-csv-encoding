import os
import tempfile
import unittest

import fixcsv

TEXT = "الاسم,المدينة,الدرجة\nأحمد علي,الفيوم,85\nفاطمة السيد,القاهرة,91\n"


def write_bytes(data):
    handle = tempfile.NamedTemporaryFile("wb", suffix=".csv", delete=False)
    handle.write(data)
    handle.close()
    return handle.name


class ReadingTheBytes(unittest.TestCase):
    def test_utf8_is_recognised(self):
        path = write_bytes(TEXT.encode("utf-8"))
        try:
            text, encoding, note = fixcsv.read_file(path)
        finally:
            os.unlink(path)
        self.assertEqual(text, TEXT)
        self.assertEqual(encoding, "utf-8-sig")
        self.assertIn("valid UTF-8", note)

    def test_windows_1256_is_recognised(self):
        path = write_bytes(TEXT.encode("cp1256"))
        try:
            text, encoding, note = fixcsv.read_file(path)
        finally:
            os.unlink(path)
        self.assertEqual(encoding, "cp1256")
        self.assertIn("أحمد علي", text)
        self.assertIn("not valid UTF-8", note)

    def test_mojibake_is_repaired(self):
        broken = TEXT.encode("utf-8").decode("cp1256")
        self.assertTrue(fixcsv.looks_broken(broken))
        path = write_bytes(broken.encode("utf-8"))
        try:
            text, encoding, note = fixcsv.read_file(path)
        finally:
            os.unlink(path)
        self.assertEqual(text, TEXT)
        self.assertIn("repaired", note)

    def test_ascii_only_is_fine(self):
        path = write_bytes(b"name,city\nAhmed,Fayoum\n")
        try:
            text, encoding, note = fixcsv.read_file(path)
        finally:
            os.unlink(path)
        self.assertIn("Ahmed", text)


class TheLittleHelpers(unittest.TestCase):
    def test_counting_arabic_letters(self):
        self.assertEqual(fixcsv.arabic_letters("abc"), 0)
        self.assertEqual(fixcsv.arabic_letters("أحمد"), 4)

    def test_clean_text_is_not_broken(self):
        self.assertFalse(fixcsv.looks_broken(TEXT))

    def test_a_stray_symbol_marks_it_broken(self):
        self.assertTrue(fixcsv.looks_broken("ط§ظ„ط§ط³ظ…"))


class WritingTheFixedFile(unittest.TestCase):
    def test_the_fixed_file_reads_back_the_same(self):
        source = write_bytes(TEXT.encode("cp1256"))
        handle = tempfile.NamedTemporaryFile(suffix=".csv", delete=False)
        handle.close()
        try:
            fixcsv.fix(source, handle.name, False)
            with open(handle.name, "rb") as opened:
                written = opened.read()
            # the fixed file uses CRLF line endings, which is what Excel expects
            self.assertEqual(written.decode("utf-8").replace("\r\n", "\n"), TEXT)
            self.assertFalse(written.startswith(b"\xef\xbb\xbf"))
        finally:
            os.unlink(source)
            os.unlink(handle.name)

    def test_the_bom_option_adds_a_bom(self):
        source = write_bytes(TEXT.encode("utf-8"))
        handle = tempfile.NamedTemporaryFile(suffix=".csv", delete=False)
        handle.close()
        try:
            fixcsv.fix(source, handle.name, True)
            with open(handle.name, "rb") as opened:
                written = opened.read()
            self.assertTrue(written.startswith(b"\xef\xbb\xbf"))
            self.assertIn("أحمد", written.decode("utf-8-sig"))
        finally:
            os.unlink(source)
            os.unlink(handle.name)


class TheRows(unittest.TestCase):
    def test_rows_and_columns(self):
        rows = fixcsv.rows_of(TEXT)
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0], ["الاسم", "المدينة", "الدرجة"])

    def test_a_quoted_comma_stays_one_field(self):
        rows = fixcsv.rows_of('a,b\n"الفيوم, مصر",85\n')
        self.assertEqual(rows[1][0], "الفيوم, مصر")


if __name__ == "__main__":
    unittest.main()
