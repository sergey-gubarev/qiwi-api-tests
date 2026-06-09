"""Конфигурация проекта.

Все настройки вынесены в переменные окружения для безопасности.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Загружаем .env из корня проекта
load_dotenv(Path(__file__).parent / ".env")


class Config:
    """Конфигурация API QIWI."""

    # Базовые настройки
    BASE_URL: str = os.getenv("QIWI_BASE_URL", "https://edge.qiwi.com")
    API_TOKEN: str = os.getenv("QIWI_API_TOKEN", "mock_token_for_testing")
    PERSON_ID: str = os.getenv("QIWI_PERSON_ID", "79999999999")

    # Режим работы: true - использовать моки, false - реальный API
    USE_MOCKS: bool = os.getenv("QIWI_USE_MOCKS", "true").lower() == "true"

    # Таймауты
    REQUEST_TIMEOUT: int = int(os.getenv("QIWI_TIMEOUT", "10"))
    POLLING_TIMEOUT: int = int(os.getenv("QIWI_POLLING_TIMEOUT", "30"))
    POLLING_INTERVAL: int = int(os.getenv("QIWI_POLLING_INTERVAL", "2"))

    # Заголовки по умолчанию
    @property
    def headers(self) -> dict:
        return {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.API_TOKEN}",
        }

    # Эндпоинты
    ENDPOINTS = {
        "profile": "/person-profile/v1/profile/current",
        "accounts": "/funding-sources/v2/persons/{person_id}/accounts",
        "create_payment": "/sinap/api/v2/terms/99/payments",
        "transaction": "/payment-history/v2/transactions/{txn_id}",
        "payment_history": "/payment-history/v2/persons/{wallet}/payments",
    }


config = Config()