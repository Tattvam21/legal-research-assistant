import re
from urllib.parse import quote

from markupsafe import Markup, escape

from app.answer import BRACKET, CITATION


def link_citations(text, places):
    links = {}
    for place in places:
        if place["document_id"]:
            name = str(escape(f"{place['short_name']}, {place['name']}"))
            links[name] = f"/sections/{place['document_id']}/{quote(place['number'])}"

    def add_link(match):
        citation = re.fullmatch(CITATION, match[1])
        url = links.get(f"{citation[1]}, {citation[2]}") if citation else None
        return f'[<a href="{url}">{match[1]}</a>]' if url else match[0]

    # Escape the model's text first, so only the tags added here become HTML.
    page_text = re.sub(BRACKET, add_link, str(escape(text)))
    # Put each warning line in a coloured box.
    page_text = re.sub(r"(?m)^Warning: .+$", r'<span class="warning">\g<0></span>', page_text)
    return Markup(page_text)