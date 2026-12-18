import json
import os
import re
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup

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


def extract_article_text(html):
    soup = BeautifulSoup(html, "html.parser")
    ocr = soup.find("div", class_="ocr")
    if not ocr:
        return ""
    for tag in ocr.find_all(["script", "style"]):
        tag.decompose()
    text = ocr.get_text(" ", strip=True)
    return re.sub(r"\s+", " ", text).strip()


def search_keywords_in_text(text, keywords=KEYWORDS, context_window=CONTEXT_WINDOW):
    lower = text.lower()
    fragments = []
    for pattern in keywords:
        for match in re.finditer(pattern, lower, flags=re.IGNORECASE):
            start = max(0, match.start() - context_window)
            end = min(len(text), match.end() + context_window)
            frag = text[start:end].strip()
            if len(frag) > 60:
                fragments.append(frag)
    unique = list(dict.fromkeys(fragments))
    return clean_fragments_list(unique)


def process_cyberleninka_links(
    links_path="data/raw/cyberleninka/links.json",
    out_path="data/raw/cyberleninka/fragments.json",
    limit=None,
):
    if not os.path.exists(links_path):
        print(f"[cyberleninka_extractor] Файл не найден: {links_path}")
        return []

    with open(links_path, "r", encoding="utf-8") as f:
        links = json.load(f)

    existing = {}
    if os.path.exists(out_path):
        try:
            with open(out_path, "r", encoding="utf-8") as f:
                for item in json.load(f):
                    existing[item["url"]] = item
            print(f"[cyberleninka_extractor] Найдено в кэше: {len(existing)}")
        except Exception:
            pass

    if limit:
        links = links[:limit]

    to_process = [item for item in links if item["url"] not in existing]
    print(f"[cyberleninka_extractor] Всего: {len(links)}, к обработке: {len(to_process)}")

    output = list(existing.values())

    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
        "source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    })

    try:
        for i, item in enumerate(to_process, 1):
            url = item["url"]
            print(f"[{i}/{len(to_process)}] {item.get('title', '')[:60]}...")
            try:
                driver.get(url)
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "div.ocr"))
                )
                html = driver.page_source
                text = extract_article_text(html)
                if not text:
                    print("  — текст не найден")
                    output.append({"title": item.get("title", ""), "url": url, "text_len": 0, "fragments": [], "error": "text not found"})
                    continue
                fragments = search_keywords_in_text(text)
                output.append({"title": item.get("title", ""), "url": url, "text_len": len(text), "fragments": fragments})
                print(f"  — текст {len(text)} симв., фрагментов {len(fragments)}")
            except Exception as e:
                print(f"  — ошибка: {e}")
                output.append({"title": item.get("title", ""), "url": url, "text_len": 0, "fragments": [], "error": str(e)})
            time.sleep(2)
    finally:
        driver.quit()

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"\n[cyberleninka_extractor] Сохранено в {out_path}")
    return output


if __name__ == "__main__":
    process_cyberleninka_links(limit=3)