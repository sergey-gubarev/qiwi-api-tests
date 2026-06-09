"""Pytest-фикстуры для тестов API QIWI."""
import logging
import pytest
import responses

from api_client.client import QIWIApiClient
from config import config
from mocks.mock_responses import (
    MOCK_PROFILE,
    MOCK_ACCOUNTS,
    MOCK_PAYMENT_INFO,
    MOCK_TRANSACTION_SUCCESS,
)

# Настраиваем логирование
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


@pytest.fixture(scope="session")
def api_client() -> QIWIApiClient:
    """Создание клиента API (одиночка на всю сессию тестов)."""
    return QIWIApiClient()


@pytest.fixture
def mock_api():
    """Фикстура для активации мок-режима через responses."""
    if not config.USE_MOCKS:
        pytest.skip("Мок-режим отключён (QIWI_USE_MOCKS=false)")

    with responses.RequestsMock() as rsps:
        yield rsps


@pytest.fixture
def setup_mocks(mock_api):
    """Настройка стандартных мок-ответов."""
    base = config.BASE_URL.rstrip("/")

    # Профиль
    mock_api.add(
        responses.GET,
        f"{base}/person-profile/v1/profile/current",
        json=MOCK_PROFILE,
        status=200,
    )

    # Счета
    mock_api.add(
        responses.GET,
        f"{base}/funding-sources/v2/persons/{config.PERSON_ID}/accounts",
        json=MOCK_ACCOUNTS,
        status=200,
    )

    # Создание платежа
    mock_api.add(
        responses.POST,
        f"{base}/sinap/api/v2/terms/99/payments",
        json=MOCK_PAYMENT_INFO,
        status=200,
    )

    # История транзакций
    mock_api.add(
        responses.GET,
        f"{base}/payment-history/v2/transactions/11982501857",
        json=MOCK_TRANSACTION_SUCCESS,
        status=200,
    )

    return mock_api