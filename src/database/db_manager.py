"""
Модуль для управления базой данных вакансий
"""
from typing import Dict, List

import psycopg2

from config.config import Config


class DBManager:
    """Класс для управления базой данных вакансий"""

    def __init__(self):
        """Инициализация менеджера базы данных"""
        self.config = Config.get_db_config()

    def _connect(self):
        """Создание подключения к базе данных"""
        return psycopg2.connect(**self.config)

    def get_companies_and_vacancies_count(self) -> List[Dict]:
        """
        Получает список всех компаний и количество вакансий у каждой

        Returns:
            Список словарей с названием компании и количеством вакансий
        """
        conn = self._connect()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                SELECT e.name, COUNT(v.vacancy_id) as vacancy_count
                FROM employers e
                LEFT JOIN vacancies v ON e.employer_id = v.employer_id
                GROUP BY e.employer_id, e.name
                ORDER BY vacancy_count DESC
            """)

            result = []
            for row in cursor.fetchall():
                result.append({
                    "company": row[0],
                    "vacancies_count": row[1]
                })

            return result
        except Exception as e:
            print(f"Ошибка при получении данных о компаниях: {e}")
            return []
        finally:
            cursor.close()
            conn.close()

    def get_all_vacancies(self) -> List[Dict]:
        """
        Получает список всех вакансий с указанием названия компании,
        названия вакансии, зарплаты и ссылки на вакансию

        Returns:
            Список словарей с информацией о вакансиях
        """
        conn = self._connect()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                SELECT
                    e.name as company_name,
                    v.name as vacancy_name,
                    v.salary_from,
                    v.salary_to,
                    v.currency,
                    v.alternate_url
                FROM vacancies v
                JOIN employers e ON v.employer_id = e.employer_id
                ORDER BY e.name, v.name
            """)

            result = []
            for row in cursor.fetchall():
                salary = "Не указана"
                if row[2] or row[3]:
                    salary_parts = []
                    if row[2]:
                        salary_parts.append(f"от {row[2]}")
                    if row[3]:
                        salary_parts.append(f"до {row[3]}")
                    salary = " ".join(salary_parts)
                    if row[4]:
                        salary += f" {row[4]}"

                result.append({
                    "company_name": row[0],
                    "vacancy_name": row[1],
                    "salary": salary,
                    "url": row[5]
                })

            return result
        except Exception as e:
            print(f"Ошибка при получении всех вакансий: {e}")
            return []
        finally:
            cursor.close()
            conn.close()

    def get_avg_salary(self) -> float:
        """
        Получает среднюю зарплату по вакансиям

        Returns:
            Средняя зарплата
        """
        conn = self._connect()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                SELECT AVG((COALESCE(salary_from, 0) +
                COALESCE(salary_to, 0)) / 2) as avg_salary
                FROM vacancies
                WHERE (salary_from IS NOT NULL OR salary_to IS NOT NULL)
                AND currency = 'RUR'
            """)

            result = cursor.fetchone()[0]
            return round(float(result), 2) if result else 0.0
        except Exception as e:
            print(f"Ошибка при расчете средней зарплаты: {e}")
            return 0.0
        finally:
            cursor.close()
            conn.close()

    def get_vacancies_with_higher_salary(self) -> List[Dict]:
        """
        Получает список всех вакансий, у которых зарплата выше средней

        Returns:
            Список вакансий с зарплатой выше средней
        """
        conn = self._connect()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                SELECT
                    e.name as company_name,
                    v.name as vacancy_name,
                    v.salary_from,
                    v.salary_to,
                    v.currency,
                    v.alternate_url
                FROM vacancies v
                JOIN employers e ON v.employer_id = e.employer_id
                WHERE (
                    (COALESCE(v.salary_from, 0) + COALESCE(v.salary_to, 0))
                    / 2 >
                    (SELECT AVG((COALESCE(salary_from, 0) +
                    COALESCE(salary_to, 0)) / 2)
                     FROM vacancies
                     WHERE (salary_from IS NOT NULL OR salary_to IS NOT NULL)
                     AND currency = 'RUR')
                )
                AND v.currency = 'RUR'
                ORDER BY (COALESCE(v.salary_from, 0) +
                         COALESCE(v.salary_to, 0)) / 2 DESC
            """)

            result = []
            for row in cursor.fetchall():
                salary = "Не указана"
                if row[2] or row[3]:
                    salary_parts = []
                    if row[2]:
                        salary_parts.append(f"от {row[2]}")
                    if row[3]:
                        salary_parts.append(f"до {row[3]}")
                    salary = " ".join(salary_parts)
                    if row[4]:
                        salary += f" {row[4]}"

                result.append({
                    "company_name": row[0],
                    "vacancy_name": row[1],
                    "salary": salary,
                    "url": row[5]
                })

            return result
        except Exception as e:
            error_msg = f"Ошибка при получении вакансий с высокой зарплатой: {e}"
            print(error_msg)
            return []
        finally:
            cursor.close()
            conn.close()

    def get_vacancies_with_keyword(self, keyword: str) -> List[Dict]:
        """
        Получает список всех вакансий, в названии которых содержатся слова

        Args:
            keyword: Ключевое слово для поиска

        Returns:
            Список вакансий, содержащих ключевое слово в названии
        """
        conn = self._connect()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                SELECT
                    e.name as company_name,
                    v.name as vacancy_name,
                    v.salary_from,
                    v.salary_to,
                    v.currency,
                    v.alternate_url
                FROM vacancies v
                JOIN employers e ON v.employer_id = e.employer_id
                WHERE LOWER(v.name) LIKE LOWER(%s)
                ORDER BY e.name, v.name
            """, (f'%{keyword}%',))

            result = []
            for row in cursor.fetchall():
                salary = "Не указана"
                if row[2] or row[3]:
                    salary_parts = []
                    if row[2]:
                        salary_parts.append(f"от {row[2]}")
                    if row[3]:
                        salary_parts.append(f"до {row[3]}")
                    salary = " ".join(salary_parts)
                    if row[4]:
                        salary += f" {row[4]}"

                result.append({
                    "company_name": row[0],
                    "vacancy_name": row[1],
                    "salary": salary,
                    "url": row[5]
                })

            return result
        except Exception as e:
            error_msg = f"Ошибка при поиске по ключевому слову: {e}"
            print(error_msg)
            return []
        finally:
            cursor.close()
            conn.close()
