from pathlib import Path
from jinja2 import Environment, StrictUndefined


PROMPT_PATH = Path("prompts/study_helper_v1.txt")
PROMPT_VERSION = "1.5"
SCHEMA_VERSION = "1.0"


def render_prompt(question: str, documents: list[dict]) -> tuple[str, str]:
    template = PROMPT_PATH.read_text(encoding="utf-8")
    env = Environment(undefined=StrictUndefined)
    user_context = "\n".join(
        f"<document index=\"{index}\" title=\"{doc.get('title', 'Без назви')}\">\n"
        f"{doc.get('content', '')[:4000]}\n</document>"
        for index, doc in enumerate(documents)
    )
    rendered = env.from_string(template).render(
        question=question,
        documents=user_context or "<document>Джерело не надано.</document>",
        schema_version=SCHEMA_VERSION,
    )
    return template[:1200], rendered
