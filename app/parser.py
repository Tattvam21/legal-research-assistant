import re

PATTERN = r"^\s*(?:\d*\[)?(\d+[A-Z]*)\.\s*(.+?)\.(?:\s*[–—]|\])(.*)$"
START = r"^\s*(?:\d*\[)?\d+[A-Z]*\.\s"

SAMPLE = """43. First heading.–Text of the first section.
This line continues it.
43A. Second heading.–Text of the second section.
44. Third heading.–Text of the third section."""

def split_sections(text):
    lines = text.splitlines()
    sections = []
    i = 0
    while i < len(lines):
        line = lines[i]
        match = re.match(PATTERN, line)
        if not match and re.match(START, line) and i + 1 < len(lines):
            joined = line.strip() + " " + lines[i + 1].strip()
            match = re.match(PATTERN, joined)
            if match:
                i += 1
        if match:
            sections.append({
                "number": match.group(1),
                "heading": match.group(2),
                "text": match.group(3),
            })
        elif sections:
            sections[-1]["text"] += "\n" + line
        i += 1
    return sections

if __name__ == "__main__":
    for section in split_sections(SAMPLE):
        print(section["number"], "|", section["heading"], "|", section["text"])





