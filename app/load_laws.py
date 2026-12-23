from app.database import connect, save_law
from app.dpdp_act import parse_dpdp_act
from app.parser import split_sections
from app.pdf_reader import clean_it_act, read_pdf

IT_ACT_URL = "https://indiacode.gov.in/items/d41fe391-b9c0-40b1-afdc-ad034c7ac62f"
DPDP_ACT_URL = "https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf"

DPDP_IN_FORCE = {"1", "2", "18", "19", "20", "21", "22", "23", "24", "25", "26",
                 "35", "38", "39", "40", "41", "42", "43"}
DPDP_PARTLY = {"6", "27", "44"}


def it_act_status(section):
    if section["heading"].startswith("["):
        return "omitted"
    return "in force"


def dpdp_act_status(section):
    if section["number"] in DPDP_IN_FORCE:
        return "in force"
    if section["number"] in DPDP_PARTLY:
        return "partly in force"
    return "not yet in force"


def load_it_act(conn):
    text = clean_it_act(read_pdf("corpus/it-act-2000/source.pdf"))
    sections = split_sections(text)
    for section in sections:
        section["status"] = it_act_status(section)
    save_law(conn, "Information Technology Act, 2000", "IT Act", IT_ACT_URL, sections)


def load_dpdp_act(conn):
    sections = parse_dpdp_act("corpus/dpdp-act-2023/source.pdf")
    for section in sections:
        section["status"] = dpdp_act_status(section)
    save_law(conn, "Digital Personal Data Protection Act, 2023", "DPDP Act", DPDP_ACT_URL, sections)


if __name__ == "__main__":
    conn = connect()
    load_it_act(conn)
    load_dpdp_act(conn)
    rows = conn.execute(
        """
        SELECT documents.short_name, sections.status, COUNT(*) AS total
        FROM sections
        JOIN documents ON documents.id = sections.document_id
        GROUP BY documents.id, sections.status
        """
    )
    for row in rows:
        print(row["short_name"], "|", row["status"], "|", row["total"])
    conn.close()