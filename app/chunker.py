import re

MARKER = r"^\s*(?:\d*\[)?\((\d+[A-Z]?|[a-z]{1,2})\)\s*"
ROMAN = {"i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x", "xi", "xii"}
MAX_LENGTH = 2000


def is_next_number(mark, last, rest):
    if not mark[0].isdigit() or rest[:1].islower():
        return False
    if not last:
        return mark == "1"
    number = int(re.match(r"\d+", mark).group())
    last_number = int(re.match(r"\d+", last).group())
    return number == last_number + 1 or (number == last_number and mark > last)


def is_next_letter(mark, last, rest):
    if mark[0].isdigit():
        return False
    if not last:
        return mark in ("a", "b")
    gap = ord(mark[0]) - ord(last[0])
    if mark in ROMAN:
        return len(mark) == 1 and gap == 1
    return mark > last and gap <= 3


def split_by(text, is_next):
    pieces = [{"mark": "", "text": ""}]
    last = ""
    for line in text.splitlines(keepends=True):
        match = re.match(MARKER, line)
        if match and is_next(match.group(1), last, line[match.end():]):
            last = match.group(1)
            pieces.append({"mark": f"({last})", "text": ""})
        pieces[-1]["text"] += line
    return [piece for piece in pieces if piece["text"].strip()]


def split_chunks(text):
    if len(text) <= MAX_LENGTH:
        return [{"place": "", "text": text}]
    chunks = []
    for part in split_by(text, is_next_number):
        if len(part["text"]) <= MAX_LENGTH:
            chunks.append({"place": part["mark"], "text": part["text"]})
            continue
        for clause in split_by(part["text"], is_next_letter):
            chunks.append({"place": part["mark"] + clause["mark"], "text": clause["text"]})
    return chunks