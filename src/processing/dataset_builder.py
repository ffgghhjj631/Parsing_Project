import json
import os
import re

SITUATION_KEYWORDS = {
    "несовершеннолетний": [
        "несовершеннолетн", "малолетн", "подростк", "ребенок", "ребёнок",
        "педагог", "психолог", "ювенальн"
    ],
    "алиби": [
        "алиби", "проверка алиби", "местонахождение", "время совершения",
        "подтверждение алиби"
    ],
    "конфликтная": [
        "конфликтн", "противодейств", "отказ", "отрицает", "лжет",
        "ложные показания", "изоблич", "противодействие", "подозреваемый",
        "обвиняемый", "задержанный"
    ],
    "бесконфликтная": [
        "бесконфликтн", "правдивые показания", "готов давать",
        "свободный рассказ", "психологический контакт", "расположение",
        "свидетель", "потерпевший"
    ],
    "эксперт": [
        "эксперт", "специалист", "сведущ", "заключение", "экспертиза"
    ],
    "очная_ставка": [
        "очная ставка", "очн"
    ],
}


def classify_situation(text):
    lower = text.lower()
    priority = ["несовершеннолетний", "алиби", "эксперт", "очная_ставка", "конфликтная", "бесконфликтная"]
    for situation in priority:
        if any(k in lower for k in SITUATION_KEYWORDS[situation]):
            return situation
    return "иное"


def extract_scenario_solution(text):
    # Защищаем сокращения от разрыва
    protected = re.sub(
        r"\b(ч|ст|г|гг|С|М|СПб|т\.д|т\.п|гл|п|пп|абз|стр|см|ср|др|пр)\.",
        r"\1<DOT>",
        text
    )
    sentences = re.split(r"(?<=[.!?])\s+", protected)
    sentences = [s.replace("<DOT>", ".") for s in sentences]
    if len(sentences) >= 2:
        scenario = sentences[0]
        solution = " ".join(sentences[1:])
    else:
        scenario = text
        solution = ""
    if not solution:
        solution = text
    return scenario, solution


def build_dataset(out_path="data/processed/dataset.jsonl"):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    sources = [
        ("skr", "data/raw/skr/fragments.json"),
        ("cyberleninka", "data/raw/cyberleninka/fragments.json"),
        ("elibrary", "data/raw/elibrary/fragments.json"),
    ]
    total = 0
    stats = {}
    with open(out_path, "w", encoding="utf-8") as out:
        for source_name, path in sources:
            if not os.path.exists(path):
                print(f"[dataset_builder] Нет файла: {path}")
                continue
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            source_count = 0
            for item in data:
                title = item.get("title", "")
                url = item.get("url", "")
                fragments = item.get("fragments", [])
                if not fragments:
                    continue
                for frag in fragments:
                    situation = classify_situation(frag)
                    scenario, solution = extract_scenario_solution(frag)
                    record = {
                        "source": source_name,
                        "title": title,
                        "url": url,
                        "text": frag,
                        "situation": situation,
                        "scenario": scenario,
                        "solution": solution,
                    }
                    out.write(json.dumps(record, ensure_ascii=False) + "\n")
                    source_count += 1
                    total += 1
            stats[source_name] = source_count
            print(f"[dataset_builder] {source_name}: {source_count} записей")
    print(f"\n[dataset_builder] Всего строк в датасете: {total}")
    print(f"[dataset_builder] Сохранено в {out_path}")
    return total


if __name__ == "__main__":
    build_dataset()