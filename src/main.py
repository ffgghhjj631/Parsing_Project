import time
from src.ui.menu import (
    show_main_menu, get_main_choice,
    show_sources_menu, get_sources_choice,
    show_processing_menu, get_processing_choice,
    ask_params,
)
from src.sources import cyberleninka, elibrary, skr
from src.processing import pdf_extractor, cyberleninka_extractor, elibrary_extractor, dataset_builder


def run_sources():
    selected = get_sources_choice()
    if not selected:
        return

    query, max_pages = ask_params()

    print(f"\nЗапуск сбора для: {', '.join(selected)}")
    print(f"Запрос: '{query}', страниц: {max_pages}\n")

    for i, source_name in enumerate(selected):
        print(f"\n===== [{source_name.upper()}] =====")
        if source_name == "cyberleninka":
            res = cyberleninka.collect(query=query, max_pages=max_pages)
        elif source_name == "elibrary":
            res = elibrary.collect(query=query, max_pages=max_pages)
        elif source_name == "skr":
            res = skr.collect()
        else:
            continue

        print(f"[{source_name}] Результат: {len(res) if isinstance(res, list) else res}")

        if i < len(selected) - 1:
            print("Пауза 5 секунд перед следующим источником...")
            time.sleep(5)

    input("\nНажмите Enter, чтобы вернуться в главное меню...")


def run_processing():
    while True:
        show_processing_menu()
        choice = get_processing_choice()
        if choice is None:
            return

        if choice == "skr":
            print("\n[Обработка] Запуск PDF-экстрактора (СК)...")
            pdf_extractor.process_skr_links()
        elif choice == "cyberleninka":
            print("\n[Обработка] Запуск экстрактора КиберЛенинки...")
            cyberleninka_extractor.process_cyberleninka_links()
        elif choice == "elibrary":
            print("\n[Обработка] Запуск экстрактора eLibrary...")
            elibrary_extractor.process_elibrary_links()
        elif choice == "all":
            print("\n[Обработка] Запуск всех экстракторов...")
            pdf_extractor.process_skr_links()
            cyberleninka_extractor.process_cyberleninka_links()
            elibrary_extractor.process_elibrary_links()
        elif choice == "dataset":
            print("\n[Обработка] Запуск сборки датасета...")
            dataset_builder.build_dataset()

        input("\nНажмите Enter, чтобы вернуться в меню обработки...")


def main():
    while True:
        show_main_menu()
        choice = get_main_choice()
        if choice == "sources":
            show_sources_menu()
            run_sources()
        elif choice == "processing":
            run_processing()


if __name__ == "__main__":
    main()