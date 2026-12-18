import requests
import time
import json
import os


def search_articles(query, max_pages=6, max_results=50):
    base_url = "https://cyberleninka.ru"
    api_url = f"{base_url}/api/search"
    articles = []
    seen_links = set()

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Content-Type": "application/json",
    }

    for page in range(1, max_pages + 1):
        if len(articles) >= max_results:
            break

        print(f"Запрос к API (POST), страница {page}...")

        payload = {
            "mode": "articles",
            "q": query,
            "size": 10,
            "from": (page - 1) * 10
        }

        try:
            response = requests.post(api_url, json=payload, headers=headers, timeout=10)
            response.raise_for_status()
            data = response.json()

            batch = data.get("articles", [])
            if not batch:
                print("Статьи на этой странице закончились.")
                break

            added = 0
            for item in batch:
                title = item.get("name", "").strip()
                title = title.replace("<b>", "").replace("</b>", "")

                href = item.get("link", "")
                if href and href.startswith("/"):
                    href = base_url + href

                if not href or href in seen_links:
                    continue

                seen_links.add(href)
                articles.append({"title": title, "url": href})
                added += 1

                if len(articles) >= max_results:
                    break

            print(f"  Найдено на странице: {len(batch)}, добавлено новых: {added}")
            time.sleep(2)

        except Exception as e:
            print(f"Ошибка на странице {page}: {e}")
            break

    return articles


def collect(query="тактика допроса", max_pages=6, max_results=50):
    print("[КиберЛенинка] Запуск сбора")
    found = search_articles(query, max_pages=max_pages, max_results=max_results)

    save_dir = os.path.join("data", "raw", "cyberleninka")
    os.makedirs(save_dir, exist_ok=True)
    out_path = os.path.join(save_dir, "links.json")

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(found, f, ensure_ascii=False, indent=2)

    print(f"\n[КиберЛенинка] Всего найдено статей: {len(found)}")
    print(f"[КиберЛенинка] Сохранено в {out_path}")
    for i, art in enumerate(found, 1):
        print(f"{i}. {art['title']}")
        print(f"   {art['url']}")
    return found


if __name__ == "__main__":
    collect()