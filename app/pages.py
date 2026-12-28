from fastapi.templating import Jinja2Templates

from app.links import link_citations

# What the page files share: the templates and the messages used on more than one page.
OLLAMA_ERROR = (
    "The AI model did not answer. Check that Ollama is open and that the models named in "
    "settings.toml are downloaded, then try again."
)

MAX_QUESTION = 1000
QUESTION_ERROR = f"Type a question of up to {MAX_QUESTION} characters."


def remove_empty_lines(text):
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())


templates = Jinja2Templates(directory="app/templates")
templates.env.filters["remove_empty_lines"] = remove_empty_lines
templates.env.filters["link_citations"] = link_citations