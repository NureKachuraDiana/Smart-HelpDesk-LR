
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.triage import classify_issue
from app.retrieval import load_cards, search_cards


def evaluate(dataset_path):
    cards = load_cards(ROOT / "data" / "category_cards.json")

    rows = []
    category_correct = 0
    priority_correct = 0
    exact_correct = 0
    hit_at_2 = 0

    with dataset_path.open(encoding="utf-8") as file:
        for line in file:
            item = json.loads(line)

            prediction = classify_issue(
                item["title"],
                item["description"],
            )

            selected_cards = search_cards(
                item["title"],
                item["description"],
                cards,
            )

            category_ok = (
                prediction["category"] == item["expected_category"]
            )
            priority_ok = (
                prediction["priority"] == item["expected_priority"]
            )
            exact_ok = category_ok and priority_ok

            card_hit = any(
                card["category"] == item["expected_category"]
                for card in selected_cards
            )

            category_correct += category_ok
            priority_correct += priority_ok
            exact_correct += exact_ok
            hit_at_2 += card_hit

            rows.append({
                "id": item["id"],
                "expected": (
                    f'{item["expected_category"]}/'
                    f'{item["expected_priority"]}'
                ),
                "predicted": (
                    f'{prediction["category"]}/'
                    f'{prediction["priority"]}'
                ),
                "cards": ",".join(
                    card["id"] for card in selected_cards
                ),
                "result": "OK" if exact_ok else "ERROR",
            })

    total = len(rows)

    if total == 0:
        raise ValueError("Dataset is empty.")

    print("\nРЕЗУЛЬТАТИ КЛАСИФІКАЦІЇ")
    print("-" * 90)

    for row in rows:
        print(
            f'{row["id"]}: {row["result"]} | '
            f'Очікувалось: {row["expected"]} | '
            f'Отримано: {row["predicted"]} | '
            f'Картки: {row["cards"]}'
        )

    print("\nМЕТРИКИ")
    print(f"Кількість заявок: {total}")
    print(
        f"Точність категорії: "
        f"{category_correct}/{total} "
        f"({category_correct / total * 100:.1f}%)"
    )
    print(
        f"Точність пріоритету: "
        f"{priority_correct}/{total} "
        f"({priority_correct / total * 100:.1f}%)"
    )
    print(
        f"Повний збіг: "
        f"{exact_correct}/{total} "
        f"({exact_correct / total * 100:.1f}%)"
    )
    print(
        f"Hit@2: {hit_at_2}/{total} "
        f"({hit_at_2 / total * 100:.1f}%)"
    )


if __name__ == "__main__":
    dataset = ROOT / "data" / "triage-test.jsonl"
    evaluate(dataset)
