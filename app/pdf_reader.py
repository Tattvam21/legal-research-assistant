from pypdf import PdfReader

from app.parser import split_sections


def read_pdf(path, smallest=0):
    parts = []

    def keep_large_text(text, cm, tm, font, size):
        if size >= smallest:
            parts.append(text)
        elif "\n" in text:
            parts.append("\n")

    for page in PdfReader(path).pages:
        page.extract_text(visitor_text=keep_large_text)
        parts.append("\n")
    return "".join(parts)


def clean_it_act(text):
    start = text.index("BE it enacted")
    end = text.index("1[THE FIRST SCHEDULE")
    text = text[start:end]
    return text.replace("266A. [", "66A. [")


def clean_it_act_schedule(text):
    start = text.index("1[THE FIRST SCHEDULE")
    end = text.index("______", start)
    return text[start:end]


def clean_dpdp_rules(text):
    start = text.index("MINISTRY OF ELECTRONICS")
    text = text[start:]
    return text[:text.index("FIRST SCHEDULE")]


def clean_dpdp_rules_schedules(text):
    start = text.index("FIRST SCHEDULE")
    end = text.index("[F. No.", start)
    return text[start:end]


def clean_intermediary_rules(text):
    text = text[:text.index("APPENDIX")]
    return text.replace(
        "3. (1) Due diligence by an intermediary: An",
        "3. Due diligence by an intermediary.—(1) An",
    )


if __name__ == "__main__":
    text = read_pdf("corpus/it-act-2000/source.pdf")
    text = clean_it_act(text)
    sections = split_sections(text)
    print("Sections found:", len(sections))
    for section in sections:
        print(section["number"], "|", section["heading"])