import sys


def clear_screen():
    sys.stdout.write("\033[2J\033[H")
    sys.stdout.flush()


def show_main_menu():
    clear_screen()
    print("=" * 40)
    print("  ГЛАВНОЕ МЕНЮ")
    print("=" * 40)
    print("  1. Собрать ссылки (парсеры)")
    print("  2. Обработать данные (PDF → датасет)")
    print("  0. Выход")
    print("=" * 40)


def get_main_choice():
    while True:
        choice = input("Введите номер (1, 2 или 0): ").strip()
        if choice == "0":
            print("Выход.")
            sys.exit(0)
        elif choice == "1":
            return "sources"
        elif choice == "2":
            return "processing"
        else:
            print("Неверный ввод. Попробуйте снова.\n")


def show_sources_menu():
    clear_screen()
    print("=" * 40)
    print("  ВЫБЕРИТЕ ИСТОЧНИКИ ДЛЯ СБОРА")
    print("=" * 40)
    print("  1. КиберЛенинка (API)")
    print("  2. eLibrary (Selenium)")
    print("  3. Академия СК (PDF-ссылки)")
    print("  4. Все источники сразу")
    print("  0. Назад")
    print("=" * 40)


def get_sources_choice():
    while True:
        choice = input("Введите номер (1, 2, 3, 4 или 0): ").strip()
        if choice == "0":
            return None
        elif choice == "1":
            return ["cyberleninka"]
        elif choice == "2":
            return ["elibrary"]
        elif choice == "3":
            return ["skr"]
        elif choice == "4":
            return ["cyberleninka", "elibrary", "skr"]
        else:
            print("Неверный ввод. Попробуйте снова.\n")


def show_processing_menu():
    clear_screen()
    print("=" * 40)
    print("  ОБРАБОТКА ДАННЫХ (ЭКСТРАКТОРЫ)")
    print("=" * 40)
    print("  1. PDF-экстрактор (СК): ссылки → фрагменты")
    print("  2. Экстрактор КиберЛенинки (HTML → фрагменты)")
    print("  3. Экстрактор eLibrary (Selenium + PDF → фрагменты)")
    print("  4. Все экстракторы сразу")
    print("  5. Собрать датасет (фрагменты → JSONL)")
    print("  0. Назад")
    print("=" * 40)


def get_processing_choice():
    while True:
        choice = input("Введите номер (1, 2, 3, 4, 5 или 0): ").strip()
        if choice == "0":
            return None
        elif choice == "1":
            return "skr"
        elif choice == "2":
            return "cyberleninka"
        elif choice == "3":
            return "elibrary"
        elif choice == "4":
            return "all"
        elif choice == "5":
            return "dataset"
        else:
            print("Неверный ввод. Попробуйте снова.\n")


def ask_params():
    query = input("Введите поисковый запрос (по умолчанию 'тактика допроса'): ").strip()
    if not query:
        query = "тактика допроса"
        print(f"Используем запрос по умолчанию: '{query}'")

    pages_input = input("Сколько страниц собирать (по умолчанию 2): ").strip()
    max_pages = int(pages_input) if pages_input.isdigit() else 2

    return query, max_pages