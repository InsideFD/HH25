"""
Модуль для создания базы данных и таблиц
"""
from typing import Dict

import psycopg2

from config.config import Config


class DBCreator:
    """Класс для создания базы данных и таблиц"""

    def __init__(self):
        """Инициализация класса для работы с БД"""
        self.config = Config.get_db_config()
        self.postgres_config = Config.get_postgres_config()

    def test_connection(self, config: Dict[str, str]) -> bool:
        """
        Проверить подключение к базе данных

        Args:
            config: Конфигурация подключения

        Returns:
            True если подключение успешно, иначе False
        """
        try:
            conn = psycopg2.connect(**config)
            conn.close()
            return True
        except psycopg2.Error as e:
            print(f"Ошибка подключения к БД {config['dbname']}: {e}")
            return False

    def create_database(self) -> bool:
        """
        Создание базы данных

        Returns:
            True если база данных создана или уже существует, иначе False
        """
        if not self.test_connection(self.postgres_config):
            print("Не удалось подключиться к PostgreSQL. Убедитесь, что:")
            print("1. PostgreSQL установлен и запущен")
            print("2. Пароль указан правильно в config.py")
            print("3. Сервер принимает подключения на localhost:5432")
            return False

        try:
            conn = psycopg2.connect(**self.postgres_config)
            conn.autocommit = True
            cursor = conn.cursor()

            check_query = """
                SELECT 1 FROM pg_catalog.pg_database WHERE datname = %s
            """
            cursor.execute(check_query, (self.config['dbname'],))
            exists = cursor.fetchone()

            if not exists:
                cursor.execute(f"CREATE DATABASE {self.config['dbname']}")
                print(f"База данных {self.config['dbname']} успешно создана")
            else:
                print(f"База данных {self.config['dbname']} уже существует")

            cursor.close()
            conn.close()
            return True

        except psycopg2.Error as e:
            print(f"Ошибка при создании базы данных: {e}")
            return False

    def create_tables(self) -> bool:
        """
        Создание таблиц в базе данных

        Returns:
            True если таблицы созданы успешно, иначе False
        """
        if not self.test_connection(self.config):
            print("Не удалось подключиться к созданной базе данных")
            return False

        try:
            conn = psycopg2.connect(**self.config)
            conn.autocommit = True
            cursor = conn.cursor()

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS employers (
                    employer_id INTEGER PRIMARY KEY,
                    name VARCHAR(255) NOT NULL,
                    description TEXT,
                    area VARCHAR(100),
                    site_url VARCHAR(255),
                    alternate_url VARCHAR(255),
                    open_vacancies INTEGER
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS vacancies (
                    vacancy_id INTEGER PRIMARY KEY,
                    employer_id INTEGER REFERENCES employers(employer_id)
                        ON DELETE CASCADE,
                    name VARCHAR(255) NOT NULL,
                    salary_from INTEGER,
                    salary_to INTEGER,
                    currency VARCHAR(10),
                    area VARCHAR(100),
                    published_at TIMESTAMP,
                    created_at TIMESTAMP,
                    archived BOOLEAN,
                    alternate_url VARCHAR(255),
                    schedule_name VARCHAR(100),
                    experience_name VARCHAR(100),
                    employment_name VARCHAR(100)
                )
            """)

            print("Таблицы успешно созданы")
            cursor.close()
            conn.close()
            return True

        except psycopg2.Error as e:
            print(f"Ошибка при создании таблиц: {e}")
            return False

    def insert_employer_data(self, employer_data: Dict) -> bool:
        """
        Вставка данных о работодателе в БД

        Args:
            employer_data: Данные о работодателе

        Returns:
            True если данные вставлены успешно, иначе False
        """
        try:
            conn = psycopg2.connect(**self.config)
            cursor = conn.cursor()

            area_name = ""
            if employer_data.get('area'):
                area_name = employer_data['area'].get('name', '')

            cursor.execute("""
                INSERT INTO employers (
                    employer_id, name, description, area, site_url,
                    alternate_url, open_vacancies
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (employer_id) DO UPDATE SET
                    name = EXCLUDED.name,
                    description = EXCLUDED.description,
                    area = EXCLUDED.area,
                    site_url = EXCLUDED.site_url,
                    alternate_url = EXCLUDED.alternate_url,
                    open_vacancies = EXCLUDED.open_vacancies
            """, (
                employer_data['id'],
                employer_data['name'],
                employer_data.get('description', ''),
                area_name,
                employer_data.get('site_url', ''),
                employer_data.get('alternate_url', ''),
                employer_data.get('open_vacancies', 0)
            ))

            conn.commit()
            cursor.close()
            conn.close()
            return True

        except Exception as e:
            error_msg = f"Ошибка при вставке работодателя {employer_data['name']}: {e}"
            print(error_msg)
            return False

    def insert_vacancy_data(self, vacancy_data: Dict,
                            employer_id: int) -> bool:
        """
        Вставка данных о вакансии в БД

        Args:
            vacancy_data: Данные о вакансии
            employer_id: ID работодателя

        Returns:
            True если данные вставлены успешно, иначе False
        """
        try:
            conn = psycopg2.connect(**self.config)
            cursor = conn.cursor()

            salary = vacancy_data.get('salary')
            salary_from = salary.get('from') if salary else None
            salary_to = salary.get('to') if salary else None
            currency = salary.get('currency') if salary else None

            area_name = ""
            if vacancy_data.get('area'):
                area_name = vacancy_data['area'].get('name', '')

            schedule_name = vacancy_data.get('schedule', {}).get('name', '')
            experience_name = vacancy_data.get('experience', {}).get('name', '')
            employment_name = vacancy_data.get('employment', {}).get('name', '')

            cursor.execute("""
                INSERT INTO vacancies (
                    vacancy_id, employer_id, name, salary_from, salary_to,
                    currency, area, published_at, created_at, archived,
                    alternate_url, schedule_name, experience_name,
                    employment_name
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                          %s, %s, %s)
                ON CONFLICT (vacancy_id) DO UPDATE SET
                    name = EXCLUDED.name,
                    salary_from = EXCLUDED.salary_from,
                    salary_to = EXCLUDED.salary_to,
                    currency = EXCLUDED.currency,
                    area = EXCLUDED.area,
                    published_at = EXCLUDED.published_at,
                    created_at = EXCLUDED.created_at,
                    archived = EXCLUDED.archived,
                    alternate_url = EXCLUDED.alternate_url,
                    schedule_name = EXCLUDED.schedule_name,
                    experience_name = EXCLUDED.experience_name,
                    employment_name = EXCLUDED.employment_name
            """, (
                vacancy_data['id'],
                employer_id,
                vacancy_data['name'],
                salary_from,
                salary_to,
                currency,
                area_name,
                vacancy_data.get('published_at'),
                vacancy_data.get('created_at'),
                vacancy_data.get('archived', False),
                vacancy_data.get('alternate_url', ''),
                schedule_name,
                experience_name,
                employment_name
            ))

            conn.commit()
            cursor.close()
            conn.close()
            return True

        except Exception as e:
            error_msg = f"Ошибка при вставке вакансии {vacancy_data['name']}: {e}"
            print(error_msg)
            return False
