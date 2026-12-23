from app.database import connect, save_law
from app.parser import split_sections
from app.pdf_reader import clean_it_act, read_pdf

IT_ACT_URL = "https://indiacode.gov.in/items/d41fe391-b9c0-40b1-afdc-ad034c7ac62f"

if __name__ == "__main__":
    text = clean_it_act(read_pdf("corpus/it-act-2000/source.pdf"))
    sections = split_sections(text)
    conn = connect()
    save_law(conn, "Information Technology Act, 2000", IT_ACT_URL, sections)
    count = conn.execute("SELECT COUNT(*) FROM sections").fetchone()[0]
    print("Sections saved:", count)
    conn.close()