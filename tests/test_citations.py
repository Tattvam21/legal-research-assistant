import unittest

from app.answer import add_warnings, check_citations
from app.links import link_citations

CHUNKS = [
    {
        "short_name": "IT Act",
        "name": "Section 66C",
        "number": "66C",
        "place": "",
        "text": "Whoever makes use of the password of any other person shall be punished.",
        "status": "in force",
        "document_id": 1,
    },
    {
        "short_name": "IT Act",
        "name": "Section 66A",
        "number": "66A",
        "place": "",
        "text": "Omitted by the Jan Vishwas Act, 2023, s. 2 and Schedule.",
        "status": "omitted",
        "document_id": 1,
    },
    {
        "short_name": "DPDP Rules",
        "name": "Rule 7",
        "number": "7",
        "place": "(2)",
        "text": "(2) The company shall tell the Board (a) without delay and (b) within seventy-two hours.",
        "status": "not yet in force",
        "document_id": 3,
    },
]


class CheckCitationsTest(unittest.TestCase):
    def check(self, draft, expected):
        with self.subTest(draft=draft):
            self.assertEqual(check_citations(draft, CHUNKS), expected)

    def test_real_places_are_accepted(self):
        self.check("It is a crime [IT Act, Section 66C].", True)
        self.check("Tell the Board [DPDP Rules, Rule 7(2)(b)].", True)

    def test_invented_places_are_blocked(self):
        self.check("It is a crime [IT Act, Section 999].", False)
        self.check("It is a crime [DPDP Act, Section 66C].", False)
        self.check("Tell the Board [DPDP Rules, Rule 7(2)(z)].", False)
        self.check("True [IT Act, Section 66C]. False [IT Act, Section 999].", False)

    def test_answer_without_a_citation_is_blocked(self):
        self.check("It is a crime.", False)
        self.check("It is a crime under section 66C.", False)

    def test_invented_number_in_the_sentence_is_blocked(self):
        self.check("Section 999 makes it a crime [IT Act, Section 66C].", False)

    def test_short_form_of_section_is_understood(self):
        # The law prints "s. 2". The model may write it as "section 2".
        self.check("It was omitted by section 2 of that Act [IT Act, Section 66A].", True)


class WarningTest(unittest.TestCase):
    def test_warning_only_when_the_section_is_not_in_force(self):
        self.assertIn("Section 66A is omitted", add_warnings("Gone [IT Act, Section 66A].", CHUNKS))
        self.assertIn("not yet in force", add_warnings("Tell them [DPDP Rules, Rule 7].", CHUNKS))
        self.assertNotIn("Warning", add_warnings("A crime [IT Act, Section 66C].", CHUNKS))


class LinkTest(unittest.TestCase):
    def test_citation_becomes_a_link(self):
        html = link_citations("A crime [IT Act, Section 66C].", CHUNKS)
        self.assertIn('<a href="/sections/1/66C">IT Act, Section 66C</a>', html)

    def test_html_from_the_model_is_not_run(self):
        self.assertNotIn("<script>", link_citations("<script>alert(1)</script>", CHUNKS))


if __name__ == "__main__":
    unittest.main()