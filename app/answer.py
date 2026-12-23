import re

from app.database import connect
from app.llm import ask_llm
from app.search import keyword_search

RULES = """You are a legal research assistant.
Answer the question using ONLY the sections below.
After each statement, cite its section like this: [Section 12].
Never mention a section that is not below.
If a section is marked omitted, say that it is no longer law.
If the sections do not answer the question, reply with only: NOT_FOUND"""


def build_prompt(question, sections):
    parts = [RULES]
    for section in sections:
        parts.append(
            f"[Section {section['number']}] {section['heading']} "
            f"(status: {section['status']})\n{section['text']}"
        )
    parts.append(f"Question: {question}")
    return "\n\n".join(parts)


def check_citations(draft, sections):
    cited = set(re.findall(r"section\s+(\d+[A-Z]*)", draft, re.IGNORECASE))
    allowed = {section["number"] for section in sections}
    return bool(cited) and cited <= allowed


def answer(conn, question):
    sections = keyword_search(conn, question)
    if not sections:
        return None, sections
    draft = ask_llm(build_prompt(question, sections))
    if "NOT_FOUND" in draft or not check_citations(draft, sections):
        return None, sections
    return draft, sections


if __name__ == "__main__":
    conn = connect()
    question = input("Your question: ")
    text, sections = answer(conn, question)
    if text:
        print(text)
    else:
        print("I cannot answer this from the law I have. Closest sections:")
        for section in sections:
            print("-", section["number"], section["heading"])
    conn.close()