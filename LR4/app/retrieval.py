
import json
import re
from pathlib import Path


CATEGORY_ORDER = {
    "account": 0,
    "backend": 1,
    "frontend": 2,
    "other": 3,
}


def load_cards(path="data/category_cards.json"):
    with Path(path).open(encoding="utf-8") as file:
        cards = json.load(file)

    if not isinstance(cards, list):
        raise ValueError("Category cards must be a JSON list.")

    return cards


def search_cards(title, description, cards):
    text = f"{title} {description}".casefold()
    words = re.findall(r"\w+", text, flags=re.UNICODE)
    scored = []

    for card in cards:
        score = 0

        for keyword in card["keywords"]:
            keyword = keyword.casefold()

            if " " in keyword:
                matched = keyword in text
            else:
                matched = any(
                    word.startswith(keyword)
                    for word in words
                )

            if matched:
                score += 1

        if score > 0:
            scored.append((score, card))

    if not scored:
        other = next(
            card for card in cards
            if card["id"] == "C-OTHER"
        )
        return [other]

    scored.sort(
        key=lambda item: (
            -item[0],
            CATEGORY_ORDER[item[1]["category"]],
        )
    )

    return [card for _, card in scored[:2]]
