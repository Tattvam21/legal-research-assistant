import re

from app.database import connect
from app.llm import ask_llm
from app.search import search

MAX_LAW_TEXT = 40000

RULES = """You are a legal research assistant.
Answer the question in full sentences, using ONLY the law below.
End every sentence with the exact place it comes from, like this: [IT Act, Section 12(1)], [DPDP Rules, Rule 3] or [DPDP Act, Schedule].
An answer without a place in square brackets is not allowed.
Never mention a section that is not below.
If a section is marked omitted, say that it is no longer law.
If the law below does not answer the question, reply with only: NOT_FOUND"""

RETRY = """That answer has a missing or wrong place in square brackets.
Write it again and end every sentence with the correct place from the law above.
Inside the brackets write only the law and one place, like [IT Act, Section 12(1)] or [DPDP Rules, First Schedule].
Do not write words like "item" or "and" inside the brackets. For two places, use two pairs of brackets."""

BRACKET = r"\[([^\[\]]*(?:Section|Rule|Schedule)[^\[\]]*)\]"
CITATION = r"([^,]+), ((?:Section|Rule) \d+[A-Z]*|(?:[A-Z][a-z]+ )?Schedule)((?:\(\w+\))*)"
# The PDFs also write "section 2" in short, as "s. 2".
MENTION = r"\b(?:section|rule|s\.)\s+(\d+[A-Z]*)"


def make_label(chunk):
    return f"{chunk['short_name']}, {chunk['name']}{chunk['place']}"


def build_prompt(question, chunks):
    parts = [RULES]
    for chunk in chunks:
        parts.append(
            f"[{make_label(chunk)}] {chunk['heading']} "
            f"(status: {chunk['status']})\n{chunk['text']}"
        )
    parts.append(f"Question: {question}")
    return "\n\n".join(parts)


def fit_prompt(chunks):
    kept = []
    total = 0
    for chunk in chunks:
        total += len(chunk["text"])
        if total > MAX_LAW_TEXT:
            break
        kept.append(chunk)
    return kept


def place_exists(place, chunk):
    if chunk["place"].startswith(place):
        return True
    if not place.startswith(chunk["place"]):
        return False
    deeper = place[len(chunk["place"]):]
    return all(mark in chunk["text"] for mark in re.findall(r"\(\w+\)", deeper))


def find_citations(draft):
    citations = []
    for text in re.findall(BRACKET, draft):
        match = re.fullmatch(CITATION, text)
        citations.append(match.groups() if match else None)
    return citations


def citation_exists(citation, chunks):
    if citation is None:
        return False
    short_name, name, place = citation
    for chunk in chunks:
        same_section = (chunk["short_name"], chunk["name"]) == (short_name, name)
        if same_section and place_exists(place, chunk):
            return True
    return False


def check_citations(draft, chunks):
    citations = find_citations(draft)
    if not citations:
        return False
    if not all(citation_exists(citation, chunks) for citation in citations):
        return False
    known = {chunk["number"] for chunk in chunks}
    for chunk in chunks:
        known.update(re.findall(MENTION, chunk["text"], re.IGNORECASE))
    mentioned = set(re.findall(MENTION, draft, re.IGNORECASE))
    return mentioned <= known


def add_warnings(draft, chunks):
    cited = {citation[:2] for citation in find_citations(draft)}
    warned = set()
    for chunk in chunks:
        name = (chunk["short_name"], chunk["name"])
        if name in cited and name not in warned and chunk["status"] != "in force":
            warned.add(name)
            draft += f"\n\nWarning: {name[0]}, {name[1]} is {chunk['status']}."
    return draft


def write_answer(question, chunks):
    prompt = build_prompt(question, chunks)
    draft = ask_llm(prompt)
    if "NOT_FOUND" in draft:
        return None
    if check_citations(draft, chunks):
        return draft
    draft = ask_llm(f"{prompt}\n\nYour last answer was: {draft}\n{RETRY}")
    if "NOT_FOUND" in draft or not check_citations(draft, chunks):
        return None
    return draft


def answer(conn, question):
    chunks = fit_prompt(search(conn, question))
    if not chunks:
        return None, chunks
    draft = write_answer(question, chunks)
    if draft is None:
        return None, chunks
    return add_warnings(draft, chunks), chunks


if __name__ == "__main__":
    conn = connect()
    question = input("Your question: ")
    text, chunks = answer(conn, question)
    if text:
        print(text)
    else:
        print("I cannot answer this from the law I have. Closest places:")
        for chunk in chunks:
            print("-", make_label(chunk), chunk["heading"])
    conn.close()