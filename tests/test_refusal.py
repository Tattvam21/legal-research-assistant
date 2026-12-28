import tempfile
import unittest
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from app.answer import answer
from app.main import app

CHUNKS = [
    {
        "short_name": "IT Act",
        "name": "Section 66C",
        "number": "66C",
        "place": "",
        "heading": "Punishment for identity theft",
        "text": "Whoever makes use of the password of any other person shall be punished.",
        "status": "in force",
        "document_id": 1,
    }
]
GOOD = "It is a crime [IT Act, Section 66C]."
INVENTED = "It is a crime [IT Act, Section 999]."


def fake_search(chunks):
    return patch("app.answer.search", return_value=chunks)


def fake_model(*replies):
    # The fake model gives these replies in order, so the tests need no Ollama.
    return patch("app.answer.ask_llm", side_effect=replies)


class AnswerTest(unittest.TestCase):
    def test_good_answer_is_shown(self):
        with fake_search(CHUNKS), fake_model(GOOD):
            self.assertEqual(answer(None, "question"), (GOOD, CHUNKS))

    def test_model_says_not_found(self):
        with fake_search(CHUNKS), fake_model("NOT_FOUND"):
            self.assertEqual(answer(None, "question"), (None, CHUNKS))

    def test_invented_section_is_refused_after_one_retry(self):
        with fake_search(CHUNKS), fake_model(INVENTED, INVENTED) as model:
            self.assertEqual(answer(None, "question"), (None, CHUNKS))
        self.assertEqual(model.call_count, 2)

    def test_retry_can_correct_the_answer(self):
        with fake_search(CHUNKS), fake_model(INVENTED, GOOD):
            self.assertEqual(answer(None, "question"), (GOOD, CHUNKS))

    def test_model_is_not_asked_without_any_law(self):
        with fake_search([]), fake_model() as model:
            self.assertEqual(answer(None, "question"), (None, []))
        model.assert_not_called()


class PageTest(unittest.TestCase):
    def setUp(self):
        # Use an empty database in a temporary folder, never the real one.
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        database = patch("app.database.DB_PATH", f"{folder.name}/test.db")
        database.start()
        self.addCleanup(database.stop)
        self.client = TestClient(app)

    def log_in(self):
        account = {"username": "tester", "password": "only-for-tests", "repeat": "only-for-tests"}
        self.client.post("/setup", data=account)

    def test_every_page_needs_a_login(self):
        for page in ["/", "/threads", "/threads/1", "/library", "/upload", "/evaluation", "/health"]:
            with self.subTest(page=page):
                reply = self.client.get(page, follow_redirects=False)
                self.assertEqual(reply.status_code, 303)
                self.assertEqual(reply.headers["location"], "/login")

    def test_wrong_password_is_refused(self):
        self.log_in()
        self.client.post("/logout")
        reply = self.client.post("/login", data={"username": "tester", "password": "wrong"})
        self.assertEqual(reply.status_code, 401)

    def test_refusal_page_shows_the_closest_sections(self):
        self.log_in()
        with fake_search(CHUNKS), fake_model("NOT_FOUND"):
            page = self.client.post("/", data={"question": "What is the punishment for murder?"}).text
        self.assertIn("No answer found", page)
        self.assertIn('href="/sections/1/66C"', page)
        self.assertIn("1 refused", self.client.get("/health").text)

    def test_message_when_the_model_does_not_answer(self):
        self.log_in()
        with fake_search(CHUNKS), fake_model(httpx.ConnectError("off")):
            page = self.client.post("/", data={"question": "What is identity theft?"}).text
        self.assertIn("The AI model did not answer", page)


if __name__ == "__main__":
    unittest.main()