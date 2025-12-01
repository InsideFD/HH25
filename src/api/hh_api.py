"""
Модуль для взаимодействия с API HeadHunter
"""
from time import sleep
from typing import Dict, List, Optional

import requests


class HHAPI:
    """Класс для работы с API HeadHunter"""

    BASE_URL = "https://api.hh.ru/"

    def __init__(self):
        """Инициализация класса для работы с API"""
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "HH-API-Client/1.0"
        })

    def get_employer_info(self, employer_id: int) -> Optional[Dict]:
        """
        Получить информацию о работодателе по ID

        Args:
            employer_id: ID работодателя на HH.ru

        Returns:
            Словарь с информацией о работодателе или None в случае ошибки
        """
        url = f"{self.BASE_URL}employers/{employer_id}"

        try:
            response = self.session.get(url)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            error_msg = f"Ошибка при получении данных о работодателе {employer_id}: {e}"
            print(error_msg)
            return None

    def get_employer_vacancies(self, employer_id: int,
                               per_page: int = 100) -> List[Dict]:
        """
        Получить вакансии работодателя

        Args:
            employer_id: ID работодателя на HH.ru
            per_page: Количество вакансий на странице

        Returns:
            Список словарей с информацией о вакансиях
        """
        url = f"{self.BASE_URL}vacancies"
        params = {
            "employer_id": employer_id,
            "per_page": per_page,
            "page": 0
        }

        all_vacancies = []

        try:
            while True:
                response = self.session.get(url, params=params)
                response.raise_for_status()
                data = response.json()

                vacancies = data.get("items", [])
                all_vacancies.extend(vacancies)

                if params["page"] >= data.get("pages", 1) - 1:
                    break

                params["page"] += 1
                sleep(0.1)

        except requests.exceptions.RequestException as e:
            error_msg = f"Ошибка при получении вакансий работодателя {employer_id}: {e}"
            print(error_msg)

        return all_vacancies

    def get_all_employers_data(self, company_ids: List[Dict]) -> Dict:
        """
        Получить данные обо всех компаниях и их вакансиях

        Args:
            company_ids: Список словарей с ID и названиями компаний

        Returns:
            Словарь с данными о компаниях и вакансиях
        """
        employers_data = {}

        for company in company_ids:
            print(f"Получаем данные для компании: {company['name']}")

            employer_info = self.get_employer_info(company["id"])
            if employer_info:
                vacancies = self.get_employer_vacancies(company["id"])

                employers_data[company["id"]] = {
                    "employer": employer_info,
                    "vacancies": vacancies
                }

            sleep(0.2)

        return employers_data
