import re

from app.database import connect
from app.llm import ask_llm
from app.search import keyword_search

RULES = """You are a legal research assistant.
Answer the question using ONLY the sections below.
After each statement, cite its law and section exactly like this: [IT Act, Section 12] or [DPDP Rules, Rule 3].
Never mention a section that is not below.
If a section is marked omitted, say that it is no longer law.
If the sections do not answer the question, reply with only: NOT_FOUND"""


def build_prompt(question, sections):
    parts = [RULES]
    for section in sections:
        parts.append(
            f"[{section['short_name']}, {section['unit']} {section['number']}] {section['heading']} "
            f"(status: {section['status']})\n{section['text']}"
        )
    parts.append(f"Question: {question}")
    return "\n\n".join(parts)


def find_citations(draft):
    return set(re.findall(r"\[([^\[\],]+), (Section|Rule) (\d+[A-Z]*)", draft))


def check_citations(draft, sections):
    cited = find_citations(draft)
    allowed = {(section["short_name"], section["unit"], section["number"]) for section in sections}
    mentioned = set(re.findall(r"(?:section|rule)\s+(\d+[A-Z]*)", draft, re.IGNORECASE))
    numbers = {section["number"] for section in sections}
    return bool(cited) and cited <= allowed and mentioned <= numbers


def add_warnings(draft, sections):
    cited = find_citations(draft)
    for section in sections:
        name = (section["short_name"], section["unit"], section["number"])
        if name in cited and section["status"] != "in force":
            draft += f"\n\nWarning: {name[0]}, {name[1]} {name[2]} is {section['status']}."
    return draft


def answer(conn, question):
    sections = keyword_search(conn, question)
    if not sections:
        return None, sections
    draft = ask_llm(build_prompt(question, sections))
    if "NOT_FOUND" in draft or not check_citations(draft, sections):
        return None, sections
    return add_warnings(draft, sections), sections


if __name__ == "__main__":
    conn = connect()
    question = input("Your question: ")
    text, sections = answer(conn, question)
    if text:
        print(text)
    else:
        print("I cannot answer this from the law I have. Closest sections:")
        for section in sections:
            print("-", section["short_name"], section["unit"], section["number"], section["heading"])
    conn.close()