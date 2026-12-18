import json
import os
import re
import time
import pymupdf
import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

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


def extract_text_from_pdf(pdf_bytes):
    try:
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
        full_text = ""
        for page in doc:
            full_text += page.get_text("text") + "\n"
        doc.close()
        return full_text
    except Exception as e:
        print(f"  Ошибка чтения PDF: {e}")
        return ""


def search_keywords(text, keywords=KEYWORDS, context_window=CONTEXT_WINDOW):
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


def process_elibrary_links(
    links_path="data/raw/elibrary/links.json",
    out_path="data/raw/elibrary/fragments.json",
    limit=None,
):
    if not os.path.exists(links_path):
        print(f"[elibrary_extractor] Файл не найден: {links_path}")
        return []

    with open(links_path, "r", encoding="utf-8") as f:
        links = json.load(f)

    existing = {}
    if os.path.exists(out_path):
        try:
            with open(out_path, "r", encoding="utf-8") as f:
                for item in json.load(f):
                    existing[item["url"]] = item
            print(f"[elibrary_extractor] Найдено в кэше: {len(existing)}")
        except Exception:
            pass

    if limit:
        links = links[:limit]

    to_process = [item for item in links if item["url"] not in existing]
    print(f"[elibrary_extractor] Всего: {len(links)}, к обработке: {len(to_process)}")

    if not to_process:
        print("[elibrary_extractor] Нечего обрабатывать.")
        return list(existing.values())

    options = webdriver.ChromeOptions()
    # БЕЗ headless — чтобы видеть окно и войти вручную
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
    driver.set_page_load_timeout(180)
    driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
        "source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    })

    output = list(existing.values())
    try:
        print("\n" + "=" * 50)
        print("  РУЧНАЯ АВТОРИЗАЦИЯ eLibrary")
        print("=" * 50)
        print("1. В открывшемся окне браузера войдите в eLibrary (логин/пароль).")
        print("2. После входа (когда увидите свою страницу) вернитесь сюда.")
        print("3. Нажмите Enter в консоли, чтобы продолжить.")
        driver.get("https://elibrary.ru/item.asp?id=11592061")
        input("Нажмите Enter, когда авторизуетесь...")

        page = driver.page_source
        if "Незарегистрированный пользователь" in page:
            print("[elibrary_extractor] Всё ещё не авторизованы. Выход.")
            return output
        print("[elibrary_extractor] Авторизация подтверждена. Продолжаем...")

        for i, item in enumerate(to_process, 1):
            url = item["url"]
            print(f"\n[{i}/{len(to_process)}] {item.get('title', '')[:70]}...")
            try:
                driver.get(url)
                time.sleep(2)

                pdf_links = driver.find_elements(By.XPATH, "//a[contains(@href, 'file_article')]")
                if not pdf_links:
                    print("  Ссылка на PDF не найдена.")
                    output.append({
                        "title": item.get("title", ""),
                        "url": url,
                        "text_len": 0,
                        "fragments": [],
                        "error": "PDF link not found",
                    })
                    continue

                pdf_links[0].click()
                time.sleep(3)

                if len(driver.window_handles) > 1:
                    driver.switch_to.window(driver.window_handles[-1])
                    time.sleep(2)

                try:
                    pdf_url = driver.current_url
                    cookies = driver.get_cookies()
                    cookie_str = "; ".join(f"{c['name']}={c['value']}" for c in cookies)
                    headers = {
                        "User-Agent": "Mozilla/5.0 ...",
                        "Cookie": cookie_str,
                        "Referer": url,
                    }
                    resp = requests.get(pdf_url, headers=headers, timeout=30)
                    if resp.status_code == 200 and resp.content[:4] == b"%PDF":
                        text = extract_text_from_pdf(resp.content)
                        fragments = search_keywords(text)
                        output.append({
                            "title": item.get("title", ""),
                            "url": url,
                            "text_len": len(text),
                            "fragments": fragments,
                        })
                        print(f"  PDF скачан, текст {len(text)} симв., фрагментов {len(fragments)}")
                    else:
                        print(f"  Не PDF или ошибка: status={resp.status_code}")
                        output.append({
                            "title": item.get("title", ""),
                            "url": url,
                            "text_len": 0,
                            "fragments": [],
                            "error": f"PDF not fetched (status={resp.status_code})",
                        })
                except Exception as e:
                    print(f"  Ошибка скачивания PDF: {e}")
                    output.append({
                        "title": item.get("title", ""),
                        "url": url,
                        "text_len": 0,
                        "fragments": [],
                        "error": str(e),
                    })

                if len(driver.window_handles) > 1:
                    driver.close()
                    driver.switch_to.window(driver.window_handles[0])

            except Exception as e:
                print(f"  Ошибка: {e}")
                output.append({
                    "title": item.get("title", ""),
                    "url": url,
                    "text_len": 0,
                    "fragments": [],
                    "error": str(e),
                })

    finally:
        try:
            driver.quit()
        except:
            pass

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"\n[elibrary_extractor] Сохранено в {out_path}")
    return output


if __name__ == "__main__":
    process_elibrary_links(limit=3)