from pypdf import PdfReader

from app.parser import split_sections

def read_pdf(path):
    reader = PdfReader(path)
    pages = []
    for page in reader.pages:
        pages.append(page.extract_text())
    return "\n".join(pages)


def clean_it_act(text):
    start = text.index("BE it enacted")
    text = text[start:]
    return text.replace("266A. [", "66A. [")

def clean_dpdp_rules(text):
    start = text.index("MINISTRY OF ELECTRONICS")
    text = text[start:]
    return text[:text.index("FIRST SCHEDULE")]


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




