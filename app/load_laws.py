import re

from app.database import connect, save_law
from app.dpdp_act import parse_dpdp_act, parse_schedule
from app.parser import split_schedules, split_sections
from app.pdf_reader import (
    clean_dpdp_rules,
    clean_dpdp_rules_schedules,
    clean_intermediary_rules,
    clean_it_act,
    clean_it_act_schedule,
    read_pdf,
)

IT_ACT_URL = "https://indiacode.gov.in/items/d41fe391-b9c0-40b1-afdc-ad034c7ac62f"
DPDP_ACT_URL = "https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf"
DPDP_RULES_URL = "https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf"
INTERMEDIARY_RULES_URL = "https://www.meity.gov.in/static/uploads/2026/03/0b576f2071694b52e4cd6bb1b6dfab1e.pdf"

DPDP_IN_FORCE = {"1", "2", "18", "19", "20", "21", "22", "23", "24", "25", "26",
                 "35", "38", "39", "40", "41", "42", "43"}
DPDP_PARTLY = {"6", "27", "44"}
DPDP_RULES_IN_FORCE = {"1", "2", "4", "17", "18", "19", "20", "21",
                       "First Schedule", "Fifth Schedule", "Sixth Schedule"}


def tidy(section):
    # The PDFs put changed words in brackets, often with a footnote number, such as "1[Tribunal]".
    section["heading"] = re.sub(r"\d?\[|\]", "", section["heading"])
    section["text"] = section["text"].lstrip(" \n–—")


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


def dpdp_rules_status(section):
    if section["number"] in DPDP_RULES_IN_FORCE:
        return "in force"
    return "not yet in force"


def load_it_act(conn):
    text = read_pdf("corpus/it-act-2000/source.pdf")
    sections = split_sections(clean_it_act(text))
    sections += split_schedules(clean_it_act_schedule(text))
    for section in sections:
        # The status comes first, because it needs the bracket that tidy removes.
        section["status"] = it_act_status(section)
        tidy(section)
    save_law(
        conn,
        "Information Technology Act, 2000",
        "IT Act",
        "Section",
        IT_ACT_URL,
        sections,
    )


def load_dpdp_act(conn):
    path = "corpus/dpdp-act-2023/source.pdf"
    sections = parse_dpdp_act(path) + [parse_schedule(path)]
    for section in sections:
        section["status"] = dpdp_act_status(section)
    save_law(
        conn,
        "Digital Personal Data Protection Act, 2023",
        "DPDP Act",
        "Section",
        DPDP_ACT_URL,
        sections,
    )


def load_dpdp_rules(conn):
    text = read_pdf("corpus/dpdp-rules-2025/source.pdf")
    sections = split_sections(clean_dpdp_rules(text))
    sections += split_schedules(clean_dpdp_rules_schedules(text))
    for section in sections:
        section["status"] = dpdp_rules_status(section)
    save_law(
        conn,
        "Digital Personal Data Protection Rules, 2025",
        "DPDP Rules",
        "Rule",
        DPDP_RULES_URL,
        sections,
    )


def load_intermediary_rules(conn):
    text = clean_intermediary_rules(read_pdf("corpus/intermediary-rules-2021/source.pdf", smallest=11))
    sections = split_sections(text)
    for section in sections:
        section["status"] = "in force"
        tidy(section)
    save_law(
        conn,
        "IT (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021",
        "Intermediary Rules",
        "Rule",
        INTERMEDIARY_RULES_URL,
        sections,
    )


def load_all_laws(conn):
    load_it_act(conn)
    load_dpdp_act(conn)
    load_dpdp_rules(conn)
    load_intermediary_rules(conn)


if __name__ == "__main__":
    conn = connect()
    load_all_laws(conn)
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