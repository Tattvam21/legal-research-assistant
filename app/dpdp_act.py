import re

from pypdf import PdfReader

START = r"^\s*(\d+)\.\s+(.*)$"
LAW_REFERENCE = r"\d+ of \d{4}\.?"


def read_page(page):
    body = []
    notes = []
    starts = {}

    def visit(text, cm, tm, font, size):
        x = tm[4]
        y = tm[5]
        real_size = size * tm[0]
        if real_size < 8.5:
            notes.append((y, text.strip()))
        elif y < 750:
            match = re.match(r"^\s*(\d+)\.", text)
            if match and x < 150:
                starts[match.group(1)] = y
                text = "\n" + text.strip() + " "
            body.append(text)

    page.extract_text(visitor_text=visit)
    return "".join(body), notes, starts


def find_heading(start_y, notes):
    lines = []
    next_y = start_y
    for y, text in notes:
        if text and abs(y - next_y) < 4:
            lines.append(text)
            next_y = y - 9.5
    heading = re.sub(LAW_REFERENCE, "", " ".join(lines))
    return heading.strip().rstrip(".")


def parse_dpdp_act(path):
    headings = {}
    pages = []
    for page in PdfReader(path).pages[:20]:
        body, notes, starts = read_page(page)
        body = body.split("vlk/kkj.k")[0]
        pages.append(body)
        for number, y in starts.items():
            headings[number] = find_heading(y, notes)

    sections = []
    for line in "\n".join(pages).splitlines():
        match = re.match(START, line)
        if match:
            number = match.group(1)
            sections.append({
                "number": number,
                "heading": headings[number],
                "text": match.group(2),
            })
        elif sections:
            sections[-1]["text"] += "\n" + line
    return sections


def parse_schedule(path):
    rows = []
    pieces = []

    def visit(text, cm, tm, font, size):
        x = tm[4]
        y = tm[5]
        if not text.strip() or not 300 < y < 650:
            return
        if x < 150:
            rows.append(y)
        else:
            pieces.append((x, y, text))

    PdfReader(path).pages[20].extract_text(visitor_text=visit)
    lines = []
    for number, top in enumerate(rows, start=1):
        bottom = rows[number] if number < len(rows) else 0
        row = [(x, text) for x, y, text in pieces if bottom + 1 < y < top + 1]
        breach = "".join(text for x, text in row if x < 400)
        penalty = "".join(text for x, text in row if x >= 400)
        lines.append(f"{number}. {' '.join(breach.split())} Penalty: {' '.join(penalty.split())}")
    return {
        "number": "Schedule",
        "heading": "Penalties, see section 33(1)",
        "text": "\n".join(lines),
    }


if __name__ == "__main__":
    sections = parse_dpdp_act("corpus/dpdp-act-2023/source.pdf")
    print("Sections found:", len(sections))
    for section in sections:
        print(section["number"], "|", section["heading"])
    print(parse_schedule("corpus/dpdp-act-2023/source.pdf")["text"])