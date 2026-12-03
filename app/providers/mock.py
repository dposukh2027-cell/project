import asyncio
import re
from app.providers.base import Provider, ProviderError
from app.contracts import AnswerSchema, Claim, Source


class MockProvider(Provider):
    def __init__(self, failure: str | None = None, delay: float = 0.05):
        self.failure = failure
        self.delay = delay

    async def generate(self, system_prompt: str, user_prompt: str, timeout: float) -> AnswerSchema:
        await asyncio.sleep(min(self.delay, timeout))
        if self.failure == "timeout":
            raise ProviderError("timeout", "Модель не відповіла вчасно", True)
        if self.failure == "rate_limit":
            raise ProviderError("rate_limit", "Сервіс моделі обмежив частоту", True, 1)
        if self.failure == "unavailable":
            raise ProviderError("unavailable", "Провайдер тимчасово недоступний", True)
        if self.failure == "invalid_json":
            raise ProviderError("invalid_json", "Провайдер повернув некоректний JSON", False)
        if self.failure == "mid_stream":
            raise ProviderError("unavailable", "Потік перервано", True)

        question_match = re.search(
            r"Запитання користувача:\s*(.+?)(?:\n\s*(?:Поверни лише JSON|$))",
            user_prompt,
            flags=re.DOTALL,
        )
        question = question_match.group(1).strip() if question_match else ""
        if len(question) > 220:
            question = question[:220].rstrip() + "..."
        documents = re.findall(
            r'<document index="[^"]+" title="([^"]+)">\s*(.*?)\s*</document>',
            user_prompt,
            flags=re.DOTALL,
        )
        clean_documents = [(title, content.strip()) for title, content in documents if content.strip()]
        insufficient = not clean_documents or any(
            token in question.lower()
            for token in ("невідом", "немає даних", "unknown")
        )
        if clean_documents:
            title, content = clean_documents[0]
            excerpt = content[:500]
            sentences = [
                sentence.strip()
                for sentence in re.split(r"[.!?;\n]+", content)
                if sentence.strip()
            ]
            question_words = [
                word.lower()
                for word in re.findall(r"[^\W\d_]{4,}", question, re.UNICODE)
            ]
            ranked = sorted(
                sentences,
                key=lambda sentence: sum(
                    1 for word in question_words
                    if word in sentence.lower()
                ),
                reverse=True,
            )
            selected_sentences = ranked[:3] if ranked else [content[:500]]
            claim_text = " ".join(selected_sentences)
        else:
            title = "Джерело не надано"
            excerpt = ""
            claim_text = ""
        claims = []
        if clean_documents:
            for index, sentence in enumerate(selected_sentences, start=1):
                claims.append(Claim(
                    text=sentence,
                    sources=[Source(
                        document=title,
                        section=f"Пункт {index}",
                        excerpt=sentence,
                    )],
                    insufficient_data=False,
                ))
        else:
            claims = [Claim(
                text="У наданих конспектах немає даних для цієї відповіді.",
                sources=[],
                insufficient_data=True,
            )]
        return AnswerSchema(
            summary=(
                f"За запитанням «{question[:220]}» у джерелі «{title}» знайдено "
                f"{len(selected_sentences)} {('релевантний фрагмент' if len(selected_sentences) == 1 else 'релевантні фрагменти')}. "
                f"Нижче наведено окремі формулювання з оригінального тексту конспекту. "
                f"Відповідь зібрана без додавання фактів поза наданими матеріалами."
                if clean_documents
                else "Даних недостатньо для підтвердження відповіді."
            ),
            claims=[] if insufficient else claims,
            insufficient_data=insufficient,
            missing_information=["Точне джерело або фрагмент конспекту"] if insufficient else [],
            provenance="mock",
        )
