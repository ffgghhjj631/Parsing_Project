import json
import os
import re
import time
import pymupdf
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

from src.processing.cleaner import clean_fragments_list

KEYWORDS = [
    r"допрос\w*",
    r"тактик\w*\s+допрос\w*",
    r"психологическ\w+\s+контакт\w*",
    r"изоблич\w*",
    r"алиби",
    r"очн\w+\s+ставк\w*",
    r"предъявлен\w+\s+доказательств\w*",
]

CONTEXT_WINDOW = 250


def is_toc_line(fragment):
    return fragment.count(".") > 20 or "...." in fragment


def search_keywords_in_pdf(pdf_url, keywords=KEYWORDS, context_window=CONTEXT_WINDOW):
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    try:
        resp = requests.get(pdf_url, headers=headers, timeout=30)
        resp.raise_for_status()
        pdf_bytes = resp.content
    except Exception as e:
        return [], 0, f"Ошибка загрузки: {e}"

    try:
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
        full_text = ""
        for page in doc:
            full_text += page.get_text("text") + "\n"
        doc.close()
    except Exception as e:
        return [], 0, f"Ошибка чтения PDF: {e}"

    lower_text = full_text.lower()
    fragments = []

    for pattern in keywords:
        for match in re.finditer(pattern, lower_text, flags=re.IGNORECASE):
            start = max(0, match.start() - context_window)
            end = min(len(full_text), match.end() + context_window)
            frag = full_text[start:end].replace("\n", " ").strip()
            if len(frag) > 60 and not is_toc_line(frag):
                fragments.append(frag)

    unique = list(dict.fromkeys(fragments))
    cleaned = clean_fragments_list(unique)
    return cleaned, len(full_text), None


def process_skr_links(
    links_path="data/raw/skr/links.json",
    out_path="data/raw/skr/fragments.json",
    limit=None,
    workers=4,
):
    if not os.path.exists(links_path):
        print(f"[pdf_extractor] Файл не найден: {links_path}")
        return []

    with open(links_path, "r", encoding="utf-8") as f:
        links = json.load(f)

    existing = {}
    if os.path.exists(out_path):
        try:
            with open(out_path, "r", encoding="utf-8") as f:
                for item in json.load(f):
                    existing[item["url"]] = item
            print(f"[pdf_extractor] Найдено в кэше: {len(existing)} записей")
        except Exception:
            pass

    if limit:
        links = links[:limit]

    to_process = [item for item in links if item["url"] not in existing]
    print(f"[pdf_extractor] Всего ссылок: {len(links)}, к обработке: {len(to_process)}")

    output = list(existing.values())
    empty_count = 0
    error_count = 0

    def worker(item):
        fragments, text_len, err = search_keywords_in_pdf(item["url"])
        return item, fragments, text_len, err

    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = [executor.submit(worker, item) for item in to_process]
        for i, fut in enumerate(as_completed(futures), 1):
            item, fragments, text_len, err = fut.result()
            title = item.get("title", "")[:70]
            if err:
                print(f"[{i}/{len(to_process)}] {title} — {err}")
                error_count += 1
            elif not fragments:
                print(f"[{i}/{len(to_process)}] {title} — 0 фрагментов")
                empty_count += 1
            else:
                print(f"[{i}/{len(to_process)}] {title} — текст {text_len} симв., фрагментов {len(fragments)}")
                output.append({
                    "title": item.get("title", ""),
                    "url": item["url"],
                    "filename": item.get("filename", ""),
                    "text_len": text_len,
                    "fragments": fragments,
                })

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"\n[pdf_extractor] С фрагментами: {len(output)}, пустых: {empty_count}, ошибок: {error_count}")
    print(f"[pdf_extractor] Сохранено в {out_path}")
    return output


if __name__ == "__main__":
    process_skr_links(limit=None, workers=4)