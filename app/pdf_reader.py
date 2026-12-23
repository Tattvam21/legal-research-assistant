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

if __name__ == "__main__":
    text = read_pdf("corpus/it-act-2000/source.pdf")
    text = clean_it_act(text)
    sections = split_sections(text)
    print("Sections found:", len(sections))
    for section in sections:
        print(section["number"], "|", section["heading"])




