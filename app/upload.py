import re
from html.parser import HTMLParser
from io import BytesIO

import httpx

from app.chunker import split_chunks
from app.database import save_law
from app.parser import split_sections
from app.pdf_reader import read_pdf

MAX_BYTES = 20 * 1024 * 1024
MAX_PIECE = 20000
BLOCK_TAGS = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6"}
HIDDEN_TAGS = {"script", "style", "title"}

# A line that starts with a number and a dot: "12. Power to make rules"
NUMBERED_LINE = r"^\s*(?:\d*\[)?(\d+[A-Z]*)\.\s+(\S.*)$"

# A line that holds only a schedule title: "THE FIRST SCHEDULE" or "SCHEDULE II"
SCHEDULE_LINE = r"^\s*(?:\d*\[)?(?:THE )?(?:[A-Z]+ )?SCHEDULE(?:[ -]+[IVX\d]+)?\s*(?:[\[(].*)?$"

# The title of the next chapter, in capitals, at the end of a section
CHAPTER_TITLE = r"(?:\n\s*CHAPTER [IVXLC\d]+[A-Z]*\b[^a-z]*)+\Z"

# A heading that ends with a dot and a dash: "Penalties.—" or "Penalties.-"
HEADING = r"(?!\()(.{3,250}?)(?:\.\s*[–—]|\.-)(.*)"


class UploadError(Exception):
    pass


class TextReader(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in HIDDEN_TAGS:
            self.hidden += 1
        elif tag in BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in HIDDEN_TAGS and self.hidden:
            self.hidden -= 1
        elif tag in BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(re.sub(r"\s+", " ", data))


def read_html(data):
    try:
        page = data.decode("utf-8")
    except UnicodeDecodeError:
        page = data.decode("cp1252", errors="replace")
    reader = TextReader()
    reader.feed(page)
    reader.close()
    return "".join(reader.parts)


def remove_marks(text):
    # Lines with no letter or number, like "@" or "____", are not part of the law.
    lines = [line for line in text.splitlines() if any(sign.isalnum() for sign in line)]
    return "\n".join(lines)


def read_file(filename, data):
    if not data:
        raise UploadError("This file is empty.")
    if len(data) > MAX_BYTES:
        raise UploadError("This file is larger than 20 MB.")
    if data.startswith(b"%PDF"):
        try:
            text = read_pdf(BytesIO(data))
        except Exception as error:
            raise UploadError("This PDF is damaged or locked with a password.") from error
    elif filename.lower().endswith((".html", ".htm")):
        text = read_html(data)
    else:
        raise UploadError("Only PDF and HTML files can be added.")
    if len(re.findall(r"[A-Za-z]{3,}", text)) < 50:
        raise UploadError(
            "This file has almost no English text to read. "
            "It may be a scan, which is a picture of the pages."
        )
    if len(re.findall(r"\b(?:shall|must)\b", text, re.IGNORECASE)) < 2:
        raise UploadError("This file does not read like an Act or a set of rules.")
    return remove_marks(text)


def split_number(number):
    digits = re.match(r"\d+", number).group()
    return int(digits), number[len(digits):]


def comes_next(number, last):
    if not last:
        return split_number(number)[0] == 1
    value, letters = split_number(number)
    last_value, last_letters = split_number(last)
    if value == last_value:
        return letters > last_letters
    return 0 < value - last_value <= 10


def keep_in_order(found):
    sections = []
    for section in found:
        last = sections[-1]["number"] if sections else ""
        if comes_next(section["number"], last):
            sections.append(dict(section))
        elif sections:
            sections[-1]["text"] += f"\n{section['number']}. {section['heading']}. {section['text']}"
    return sections


def split_heading(text):
    match = re.match(HEADING, text, re.DOTALL)
    if match:
        return " ".join(match.group(1).split()), match.group(2)
    first, _, rest = text.partition("\n")
    first = first.strip()
    if not first.startswith("(") and len(first) <= 100 and (first.endswith(".") or rest.startswith("(")):
        return first.rstrip(". "), rest
    return " ".join(text.split()[:8]) + " ...", text


def remove_repeated_title(text, next_number):
    # Some files print "14." and its heading on their own lines just before section 14.
    return re.sub(rf"\n\s*{next_number}\.[ ]*\n.{{0,300}}\Z", "", text, flags=re.DOTALL)


def split_numbered_lines(text):
    # The contents list and the law itself both start at 1, so each 1 starts a new list.
    lists = []
    for line in text.splitlines():
        match = re.match(NUMBERED_LINE, line)
        number = match.group(1) if match else ""
        if number == "1":
            lists.append([{"number": number, "text": match.group(2)}])
        elif lists and number and comes_next(number, lists[-1][-1]["number"]):
            last = lists[-1][-1]
            last["text"] = remove_repeated_title(last["text"], number)
            lists[-1].append({"number": number, "text": match.group(2)})
        elif lists:
            lists[-1][-1]["text"] += "\n" + line
    # The law has far more text than its contents list.
    longest = max(lists, key=lambda items: sum(len(item["text"]) for item in items), default=[])
    for section in longest:
        section["heading"], section["text"] = split_heading(section["text"])
    return longest


def cut_schedules(sections):
    for position, section in enumerate(sections):
        match = re.search(SCHEDULE_LINE, section["text"], re.MULTILINE)
        if match:
            section["text"] = section["text"][:match.start()]
            return sections[:position + 1]
    return sections


def find_sections(text):
    with_dash = keep_in_order(split_sections(text))
    numbered = split_numbered_lines(text)
    sections = with_dash if len(with_dash) >= len(numbered) else numbered
    sections = cut_schedules(sections)
    if len(sections) < 2:
        raise UploadError("No numbered sections were found in this file.")
    for section in sections:
        section["text"] = re.sub(CHAPTER_TITLE, "", section["text"])
        section["text"] = section["text"].strip() or section["heading"]
        omitted = section["heading"].startswith("[")
        section["status"] = "omitted" if omitted else "not checked for later changes"
        if max(len(chunk["text"]) for chunk in split_chunks(section["text"])) > MAX_PIECE:
            raise UploadError(f"The file could not be split correctly after number {section['number']}.")
    return sections


def missing_numbers(sections):
    found = [section["number"] for section in sections]
    last_value = split_number(found[-1])[0]
    missing = [str(value) for value in range(1, last_value + 1) if str(value) not in found]
    for number in found:
        value, letters = split_number(number)
        if len(letters) == 1 and letters != "A":
            before = f"{value}{chr(ord(letters) - 1)}"
            if before not in found:
                missing.append(before)
    return missing


def check_names(conn, title, short_name):
    if not title or len(title) > 200:
        raise UploadError("Write the full name of the law, up to 200 characters.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 &-]{1,39}", short_name):
        raise UploadError("The short name can have 2 to 40 letters, numbers, spaces, & and -.")
    cursor = conn.execute(
        "SELECT title FROM documents WHERE lower(title) = lower(?) OR lower(short_name) = lower(?)",
        (title, short_name),
    )
    if cursor.fetchone():
        raise UploadError("A law with this name is already in the library.")


def add_law(conn, title, short_name, unit, filename, data):
    title = " ".join(title.split())
    short_name = " ".join(short_name.split())
    if unit not in ("Section", "Rule"):
        raise UploadError("Choose Section or Rule.")
    check_names(conn, title, short_name)
    sections = find_sections(read_file(filename, data))
    try:
        save_law(conn, title, short_name, unit, "", sections)
    except httpx.HTTPError as error:
        raise UploadError("Ollama did not answer. Open Ollama and try again.") from error
    return sections