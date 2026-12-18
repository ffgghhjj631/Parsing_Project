import html
import json
import os
import re

JOURNAL_TITLES = [
    "расследование преступлений: проблемы и пути их решения",
    "вестник московской академии ск россии",
    "криминалистика; судебно-экспертная деятельность; оперативно-разыскная деятельность",
]


def fix_encoding(text):
    if not text:
        return text
    markers = ("Ð", "ñ", "ò", "î", "å", "ä", "å", "æ", "ç", "è", "é", "ê", "ë", "ì", "í", "ï", "ð", "ó", "ô", "õ", "ö", "÷", "ø", "ù", "ú", "û", "ü", "ý", "þ", "ÿ")
    marker_count = sum(text.count(m) for m in markers)
    total = max(len(text), 1)
    if marker_count / total > 0.25:
        try:
            return text.encode("latin-1", errors="ignore").decode("cp1251", errors="ignore")
        except Exception:
            return text
    return text


def normalize_whitespace(text):
    text = text.replace("ѝ", " ")
    text = html.unescape(text)
    text = re.sub(r"-\s+", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def strip_journal_titles(text):
    lower = text.lower()
    for title in JOURNAL_TITLES:
        if title in lower:
            text = re.sub(re.escape(title), "", text, flags=re.IGNORECASE)
    return text


def is_bibliography(text):
    lower = text.lower()
    if any(k in lower for k in ["использованные источники", "список литературы", "литература:", "библиография"]):
        return True
    digits = sum(c.isdigit() for c in text)
    dots = text.count(".")
    if digits > 40 and dots > 10:
        return True
    if len(re.findall(r"\[\d+\]", text)) >= 4:
        return True
    if len(re.findall(r"\bС\.\s*\d+", text)) >= 3:
        return True
    if len(re.findall(r"\b(?:М|СПб|С|Л|К|Новосибирск|Ростов|Москва)\.", text)) >= 4:
        return True
    if text.count("№") >= 4:
        return True
    return False


def is_garbage(text):
    lower = text.lower()
    digits = sum(c.isdigit() for c in text)
    percents = text.count("%")
    if digits > 40 and percents >= 2:
        return True
    if "таблица" in lower and digits > 20:
        return True
    if "диссертаци" in lower:
        return True
    # Таблицы/статистика
    if digits > 30 and any(k in lower for k in ["zoom", "формат", "карта памяти", "вес", "сертификат", "подключение"]):
        return True
    # «Да Нет» — таблицы/схемы
    if "да нет" in lower and len(text) > 100:
        return True
    # Остаточные кракозябры
    weird = sum(1 for c in text if 0xC0 <= ord(c) <= 0xFF)
    if weird / max(len(text), 1) > 0.3:
        return True
    return False


def clean_fragment(text, min_len=80, max_len=1500):
    if not text:
        return None
    text = fix_encoding(text)
    text = normalize_whitespace(text)
    text = strip_journal_titles(text)
    if len(text) < min_len:
        return None
    if is_bibliography(text) or is_garbage(text):
        return None
    if len(text) > max_len:
        text = text[:max_len].rsplit(" ", 1)[0] + "..."
    return text.strip()


def shingles(text, n=3):
    words = re.findall(r"\w+", text.lower())
    return set(tuple(words[i:i + n]) for i in range(len(words) - n + 1))


def deduplicate_fragments(fragments, similarity_threshold=0.6):
    unique = []
    shingle_sets = []
    for frag in fragments:
        frag_shingles = shingles(frag, n=3)
        is_dup = False
        for existing_shingles in shingle_sets:
            if not frag_shingles or not existing_shingles:
                continue
            intersection = len(frag_shingles & existing_shingles)
            union = len(frag_shingles | existing_shingles)
            if union and intersection / union >= similarity_threshold:
                is_dup = True
                break
        if not is_dup:
            unique.append(frag)
            shingle_sets.append(frag_shingles)
    return unique


def clean_fragments_list(fragments):
    cleaned = []
    for frag in fragments:
        c = clean_fragment(frag)
        if c:
            cleaned.append(c)
    return deduplicate_fragments(cleaned)


def clean_fragments_file(path):
    if not os.path.exists(path):
        print(f"[cleaner] Файл не найден: {path}")
        return
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    total_before = sum(len(item.get("fragments", [])) for item in data)
    for item in data:
        if "fragments" in item:
            item["fragments"] = clean_fragments_list(item["fragments"])
    total_after = sum(len(item.get("fragments", [])) for item in data)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"[cleaner] {path}: фрагментов до {total_before}, после {total_after}")


def clean_all_sources():
    paths = [
        "data/raw/skr/fragments.json",
        "data/raw/cyberleninka/fragments.json",
        "data/raw/elibrary/fragments.json",
    ]
    for p in paths:
        if os.path.exists(p):
            clean_fragments_file(p)
        else:
            print(f"[cleaner] Пропуск (нет файла): {p}")


if __name__ == "__main__":
    clean_all_sources()