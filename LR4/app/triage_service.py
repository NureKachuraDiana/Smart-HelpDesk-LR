
import time

from app.providers import ProviderUnavailable
from app.retrieval import load_cards, search_cards
from app.triage import classify_issue
from app.triage_schemas import TriageSuggestion


class TriageService:
    def __init__(
        self,
        provider=None,
        mode="disabled",
        cards_path="data/category_cards.json",
    ):
        self.provider = provider
        self.mode = mode
        self.cards = load_cards(cards_path)

    def build_prompt(self, title, description, selected_cards):
        card_text = "\n".join(
            f"{card['id']}: {card['rule']}"
            for card in selected_cards
        )

        return f"""
Ти класифікуєш заявки служби підтримки.

Назва: {title}
Опис: {description}

Дозволені категорії: frontend, backend, account, other.
Дозволені пріоритети: low, medium, high.

Правила категорій:
- account: вхід, пароль, обліковий запис, сесія, права доступу.
- backend: сервер, API, база даних, збереження.
- frontend: інтерфейс, кнопки, форми, відображення.
- other: документація, загальні запити, невідомий компонент.

Правила пріоритетів:
- high: підтверджена втрата даних, порушення контролю доступу або повна недоступність основної функції для всіх без обходу.
- medium: часткова проблема, окремі користувачі або наявний обхідний шлях.
- low: косметична помилка, друкарська помилка або запит на нову функцію.

Картки знань:
{card_text}

Поверни лише JSON з полями category, priority, summary.
summary має бути українською мовою, від 1 до 160 символів.
""".strip()

    def run(self, title, description):
        started = time.perf_counter()
        rules = classify_issue(title, description)

        selected_cards = search_cards(
            title,
            description,
            self.cards,
        )

        if self.mode == "disabled" or self.provider is None:
            rules["summary"] = (
                "Попередня класифікація за правилами; потрібна перевірка."
            )

            return self._result(
                rules,
                "rule_based",
                True,
                "disabled",
                [],
                started,
            )

        prompt = self.build_prompt(
            title,
            description,
            selected_cards,
        )

        try:
            raw = self.provider.generate(prompt)

            if not isinstance(raw, str):
                raise ValueError("Provider response must be text.")

            if len(raw.encode("utf-8")) > 4096:
                raise ValueError("Provider response is too large.")

            suggestion = TriageSuggestion.model_validate_json(raw)

            return self._result(
                suggestion.model_dump(),
                "mock",
                False,
                None,
                [card["id"] for card in selected_cards],
                started,
            )

        except TimeoutError:
            error_code = "timeout"
        except ProviderUnavailable:
            error_code = "unavailable"
        except Exception:
            error_code = "invalid_output"

        rules["summary"] = (
            "Попередня класифікація за правилами; потрібна перевірка."
        )

        return self._result(
            rules,
            "rule_based",
            True,
            error_code,
            [card["id"] for card in selected_cards],
            started,
        )

    @staticmethod
    def _result(
        suggestion,
        source,
        fallback_used,
        error_code,
        retrieved_card_ids,
        started,
    ):
        return {
            "suggestion": suggestion,
            "source": source,
            "fallback_used": fallback_used,
            "error_code": error_code,
            "needs_review": True,
            "retrieved_card_ids": retrieved_card_ids,
            "latency_ms": max(
                0,
                int((time.perf_counter() - started) * 1000),
            ),
        }
