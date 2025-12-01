"""
Основной модуль программы для работы с базой данных вакансий
"""
from api.hh_api import HHAPI
from config.config import Config
from database.db_creator import DBCreator
from database.db_manager import DBManager


def setup_database() -> bool:
    """
    Настройка базы данных

    Returns:
        True если настройка прошла успешно, иначе False
    """
    print("1. Создание базы данных и таблиц...")
    db_creator = DBCreator()

    # Создаем базу данных
    if not db_creator.create_database():
        return False

    # Создаем таблицы
    if not db_creator.create_tables():
        return False

    return True


def fill_database() -> bool:
    """
    Заполнение базы данных данными с HH.ru

    Returns:
        True если заполнение прошло успешно, иначе False
    """
    print("\n2. Получение данных с HH.ru...")
    hh_api = HHAPI()
    db_creator = DBCreator()

    try:
        employers_data = hh_api.get_all_employers_data(Config.COMPANIES)

        print("\n3. Заполнение базы данных...")
        successful_companies = 0

        for employer_id, data in employers_data.items():
            employer = data["employer"]
            vacancies = data["vacancies"]

            msg = "Добавляем данные компании: "
            msg += f"{employer['name']} ({len(vacancies)} вакансий)"
            print(msg)

            # Добавляем работодателя
            if db_creator.insert_employer_data(employer):
                # Добавляем вакансии
                successful_vacancies = 0
                for vacancy in vacancies:
                    if db_creator.insert_vacancy_data(vacancy, employer_id):
                        successful_vacancies += 1

                success_msg = "Успешно добавлено вакансий: "
                success_msg += f"{successful_vacancies}/{len(vacancies)}"
                print(success_msg)
                successful_companies += 1

        total_msg = "Успешно обработано компаний: "
        total_msg += f"{successful_companies}/{len(Config.COMPANIES)}"
        print(f"\n{total_msg}")
        return successful_companies > 0

    except Exception as e:
        print(f"Ошибка при заполнении базы данных: {e}")
        return False


def user_interface():
    """Интерфейс пользователя для работы с базой данных"""
    db_manager = DBManager()

    while True:
        print("\n" + "=" * 50)
        print("МЕНЮ УПРАВЛЕНИЯ БАЗОЙ ДАННЫХ ВАКАНСИЙ")
        print("=" * 50)
        print("1. Показать компании и количество вакансий")
        print("2. Показать все вакансии")
        print("3. Показать среднюю зарплату")
        print("4. Показать вакансии с зарплатой выше средней")
        print("5. Поиск вакансий по ключевому слову")
        print("0. Выход")

        choice = input("\nВыберите опцию: ").strip()

        if choice == "1":
            print("\n--- Компании и количество вакансий ---")
            companies = db_manager.get_companies_and_vacancies_count()
            if companies:
                for company in companies:
                    msg = f"{company['company']}: {company['vacancies_count']}"
                    msg += " вакансий"
                    print(msg)
            else:
                print("Нет данных о компаниях")

        elif choice == "2":
            print("\n--- Все вакансии ---")
            vacancies = db_manager.get_all_vacancies()
            if vacancies:
                for vacancy in vacancies:
                    print(f"Компания: {vacancy['company_name']}")
                    print(f"Вакансия: {vacancy['vacancy_name']}")
                    print(f"Зарплата: {vacancy['salary']}")
                    print(f"Ссылка: {vacancy['url']}")
                    print("-" * 40)
            else:
                print("Нет данных о вакансиях")

        elif choice == "3":
            avg_salary = db_manager.get_avg_salary()
            print(f"\nСредняя зарплата по всем вакансиям: {avg_salary} RUB")

        elif choice == "4":
            print("\n--- Вакансии с зарплатой выше средней ---")
            high_salary = db_manager.get_vacancies_with_higher_salary()
            if high_salary:
                for vacancy in high_salary:
                    print(f"Компания: {vacancy['company_name']}")
                    print(f"Вакансия: {vacancy['vacancy_name']}")
                    print(f"Зарплата: {vacancy['salary']}")
                    print(f"Ссылка: {vacancy['url']}")
                    print("-" * 40)
            else:
                print("Нет вакансий с зарплатой выше средней")

        elif choice == "5":
            keyword = input("Введите ключевое слово для поиска: ").strip()
            if keyword:
                print(f"\n--- Результаты поиска по слову '{keyword}' ---")
                found = db_manager.get_vacancies_with_keyword(keyword)
                if found:
                    for vacancy in found:
                        print(f"Компания: {vacancy['company_name']}")
                        print(f"Вакансия: {vacancy['vacancy_name']}")
                        print(f"Зарплата: {vacancy['salary']}")
                        print(f"Ссылка: {vacancy['url']}")
                        print("-" * 40)
                else:
                    print("Вакансии по вашему запросу не найдены.")
            else:
                print("Ключевое слово не может быть пустым.")

        elif choice == "0":
            print("Выход из программы...")
            break

        else:
            print("Неверный выбор. Попробуйте снова.")


def main():
    """Основная функция программы"""
    print("=== Система управления вакансиями с HH.ru ===\n")

    # Настройка базы данных
    if not setup_database():
        print("\nОшибка настройки базы данных. Программа завершена.")
        return

    # Заполнение базы данных
    if not fill_database():
        print("\nОшибка заполнения базы данных. Программа завершена.")
        return

    print("\n4. База данных успешно заполнена!")

    # Запуск интерфейса пользователя
    user_interface()


if __name__ == "__main__":
    main()
