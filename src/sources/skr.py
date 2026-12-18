import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, unquote
import json
import os


def find_journal_links(page_url):
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    try:
        resp = requests.get(page_url, headers=headers, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
    except Exception as e:
        print(f"Ошибка загрузки {page_url}: {e}")
        return []

    journal_keywords = [
        "расслед_прест",
        "vestnik",
        "расследование преступлений",
        "вестник московской академии",
    ]
    ignore_keywords = [
        "редколлегия",
        "сведения о журнале",
        "свидетельство",
        "информация о журнале",
        "регистрации",
    ]

    found = []
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if not href.lower().endswith(".pdf"):
            continue
        title = a.get_text(strip=True)
        full_url = urljoin(page_url, href)
        filename = unquote(href.split("/")[-1])
        combined = (title + " " + filename).lower()

        if any(ig in combined for ig in ignore_keywords):
            continue
        if not any(kw in combined for kw in journal_keywords):
            continue

        found.append({"title": title, "url": full_url, "filename": filename})

    return found


def collect(query=None, max_pages=None):
    print("[СК] Запуск сбора")
    pages = [
        "https://academy-skrf.ru/izdat/page.php",
        "https://academy-skrf.ru/izdat/vestnik.php",
    ]
    all_links = []
    for page in pages:
        print(f"Парсим страницу: {page}")
        links = find_journal_links(page)
        print(f"Найдено журналов: {len(links)}")
        all_links.extend(links)

    save_dir = os.path.join("data", "raw", "skr")
    os.makedirs(save_dir, exist_ok=True)
    out_path = os.path.join(save_dir, "links.json")

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(all_links, f, ensure_ascii=False, indent=2)

    print(f"\n[СК] Всего ссылок: {len(all_links)}")
    print(f"[СК] Сохранено в {out_path}")
    for i, item in enumerate(all_links, 1):
        print(f"{i}. {item['title']}")
        print(f"   {item['url']}")

    return all_links


if __name__ == "__main__":
    collect()