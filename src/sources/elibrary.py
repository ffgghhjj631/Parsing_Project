from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import re
import json
import os


def extract_item_id(url):
    m = re.search(r"id=(\d+)", url)
    return m.group(1) if m else url


def search_elibrary(query, max_links=50, max_pages=10):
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

    options.add_argument("--disable-background-timer-throttling")
    options.add_argument("--disable-backgrounding-occluded-windows")
    options.add_argument("--disable-renderer-backgrounding")

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)

    driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
        "source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    })

    results = []
    skipped = 0
    duplicates = 0
    seen_ids = set()

    try:
        print("Открывается eLibrary ...")
        driver.get("https://elibrary.ru/querybox.asp")

        print("Ожидается форма поиска...")
        search_input = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.NAME, "ftext"))
        )

        exact_query = f'"{query}"' if '"' not in query else query
        print(f"Вводится запрос: {exact_query}")
        search_input.clear()
        search_input.send_keys(exact_query)

        print("Ставятся галочки в окне поиска...")
        checkboxes = [
            "where_name",
            "where_abstract",
            "where_keywords",
            "type_article",
            "type_disser",
            "search_fulltext"
        ]
        for cb_name in checkboxes:
            try:
                cb = driver.find_element(By.NAME, cb_name)
                if not cb.is_selected():
                    cb.click()
            except:
                pass

        print("Нажимается кнопка 'Поиск'...")
        try:
            driver.find_element(By.XPATH, "//a[contains(text(), 'Поиск')]").click()
        except:
            driver.execute_script("query_message();")

        page_num = 1
        while len(results) < max_links and page_num <= max_pages:
            print(f"ожидание таблицы результатов... (страница {page_num})")
            WebDriverWait(driver, 30).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "table#restab"))
            )
            time.sleep(2)

            rows = driver.find_elements(By.CSS_SELECTOR, "table#restab tr")
            if len(rows) <= 1:
                print("Таблица результатов пуста или не загрузилась. Ждём ещё 5 секунд...")
                time.sleep(5)
                rows = driver.find_elements(By.CSS_SELECTOR, "table#restab tr")

            for row in rows:
                if len(results) >= max_links:
                    break

                try:
                    link = row.find_element(By.CSS_SELECTOR, "a[href*='/item.asp?id=']")
                    title = link.text.strip()
                    href = link.get_attribute("href")

                    if not title or len(title) < 5:
                        continue

                    item_id = extract_item_id(href)
                    if item_id in seen_ids:
                        duplicates += 1
                        continue

                    row_html = row.get_attribute("innerHTML")
                    if "download_green.png" in row_html:
                        seen_ids.add(item_id)
                        results.append({"title": title, "url": href, "id": item_id})
                        print(f"[ПОЛНЫЙ ТЕКСТ] {title[:70]}...")
                    else:
                        skipped += 1

                except Exception:
                    continue

            if len(results) >= max_links:
                break

            try:
                next_link = driver.find_element(
                    By.XPATH,
                    "//a[contains(text(), 'Следующая страница') or contains(text(), 'Далее')]"
                )
                next_link.click()
                page_num += 1
                time.sleep(3)
            except Exception:
                print("Следующая страница не найдена.")
                break

        if not results:
            print("Полные статьи не найдены.")

    except Exception as e:
        print(f"Критическая ошибка: {e}")
    finally:
        try:
            driver.quit()
        except:
            pass

    return results, skipped, duplicates


def collect(query="тактика допроса", max_links=50, max_pages=5):
    print("[eLibrary] Запуск сбора")
    found, skipped_count, dup_count = search_elibrary(
        query, max_links=max_links, max_pages=max_pages
    )

    save_dir = os.path.join("data", "raw", "elibrary")
    os.makedirs(save_dir, exist_ok=True)
    out_path = os.path.join(save_dir, "links.json")

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(found, f, ensure_ascii=False, indent=2)

    print(f"\n[eLibrary] Итого найдено статей с доступным полным текстом: {len(found)}")
    print(f"[eLibrary] Отфильтровано (неполные/недоступные): {skipped_count}")
    print(f"[eLibrary] Дубликатов пропущено: {dup_count}")
    print(f"[eLibrary] Сохранено в {out_path}")
    for i, art in enumerate(found, 1):
        print(f"{i}. {art['title']}")
        print(f"   {art['url']}")
    return found


if __name__ == "__main__":
    collect()