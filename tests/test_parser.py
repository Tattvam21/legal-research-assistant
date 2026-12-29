import unittest
from unittest.mock import patch

from app import load_laws
from app.chunker import split_chunks
from app.upload import UploadError, find_sections, missing_numbers, read_file

NEW_LAW = """THE SAMPLE ACT
1. Short title.
2. Duties.
4. Penalty.
1. Short title.—This Act may be called the Sample Act.
2. Duties.—Every company shall keep records.
It shall keep them for two years.
4. Penalty.—A company that breaks section 2 shall pay a fine."""


def read_official_laws():
    laws = {}

    def keep(conn, title, short_name, unit, source_url, sections):
        laws[short_name] = {section["number"]: section for section in sections}

    # Read the real PDFs, but catch the sections before they reach the database and the AI model.
    with patch("app.load_laws.save_law", keep):
        load_laws.load_it_act(None)
        load_laws.load_dpdp_act(None)
        load_laws.load_dpdp_rules(None)
        load_laws.load_intermediary_rules(None)
    return laws


class OfficialLawsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.laws = read_official_laws()

    def test_every_section_is_found(self):
        totals = {name: len(sections) for name, sections in self.laws.items()}
        self.assertEqual(
            totals, {"IT Act": 126, "DPDP Act": 45, "DPDP Rules": 30, "Intermediary Rules": 23}
        )

    def test_no_section_is_empty(self):
        for name, sections in self.laws.items():
            for number, section in sections.items():
                with self.subTest(law=name, number=number):
                    self.assertTrue(section["heading"].strip())
                    self.assertTrue(section["text"].strip())

    def test_headings_have_no_marks_from_the_pdf(self):
        for name, sections in self.laws.items():
            for number, section in sections.items():
                with self.subTest(law=name, number=number):
                    self.assertNotRegex(section["heading"], r"[\[\]]")
                    self.assertNotRegex(section["text"], r"^\s*[–—]")

    def test_text_is_under_the_right_number(self):
        self.assertIn("identity theft", self.laws["IT Act"]["66C"]["heading"])
        self.assertIn("three years", self.laws["IT Act"]["66C"]["text"])
        self.assertIn("seventy-two hours", self.laws["DPDP Rules"]["7"]["text"])
        self.assertIn("two hundred and fifty crore", self.laws["DPDP Act"]["Schedule"]["text"])

    def test_status_labels(self):
        self.assertEqual(self.laws["IT Act"]["66A"]["status"], "omitted")
        self.assertEqual(self.laws["IT Act"]["20"]["status"], "omitted")
        self.assertEqual(self.laws["IT Act"]["66C"]["status"], "in force")
        self.assertEqual(self.laws["DPDP Rules"]["7"]["status"], "not yet in force")


class NewLawTest(unittest.TestCase):
    def test_contents_list_is_skipped(self):
        sections = find_sections(NEW_LAW)
        self.assertEqual([section["number"] for section in sections], ["1", "2", "4"])
        self.assertEqual(sections[1]["heading"], "Duties")
        self.assertIn("two years", sections[1]["text"])

    def test_missing_number_is_reported(self):
        self.assertEqual(missing_numbers(find_sections(NEW_LAW)), ["3"])

    def test_files_that_are_not_laws_are_refused(self):
        story = b"<p>" + b"The quick brown fox jumps over the lazy dog. " * 20 + b"</p>"
        files = {
            "empty.pdf": b"",
            "broken.pdf": b"%PDF-1.7 broken",
            "letter.docx": b"PK",
            "story.html": story,
        }
        for filename, data in files.items():
            with self.subTest(file=filename), self.assertRaises(UploadError):
                read_file(filename, data)


class ChunkerTest(unittest.TestCase):
    def test_long_section_is_split_and_no_text_is_lost(self):
        part = "Every company shall keep records.\n" + "It shall keep them safe.\n" * 40
        text = "".join(f"({number}) {part}" for number in range(1, 5))
        chunks = split_chunks(text)
        self.assertEqual([chunk["place"] for chunk in chunks], ["(1)", "(2)", "(3)", "(4)"])
        self.assertEqual("".join(chunk["text"] for chunk in chunks), text)


if __name__ == "__main__":
    unittest.main()