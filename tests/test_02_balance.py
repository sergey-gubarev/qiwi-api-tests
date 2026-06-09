"""Задание 2: Проверка баланса.

Ключевое условие: баланс всегда должен быть больше 0.

Проверяем:
- Наличие рублёвого счёта (qw_wallet_rub)
- Баланс > 0
- Структуру ответа accounts[]
- Повторный запрос при пустом balance (по документации)
- Негативные сценарии (404, нулевой баланс)
"""
import pytest
import responses

from config import config
from api_client.client import QIWIApiError


class TestBalance:
    """Проверка баланса QIWI Кошелька."""

    def test_rub_account_exists(self, api_client, setup_mocks):
        """Рублёвый счёт (qw_wallet_rub) существует."""
        accounts = api_client.get_accounts()
        rub_accounts = [a for a in accounts.accounts if a.alias == "qw_wallet_rub"]

        assert len(rub_accounts) == 1, (
            f"Ожидался 1 рублёвый счёт, найдено {len(rub_accounts)}"
        )

    def test_balance_is_positive(self, api_client, setup_mocks):
        """Баланс рублёвого счёта больше 0."""
        balance = api_client.get_account_balance("qw_wallet_rub")

        assert balance > 0, (
            f"Баланс должен быть > 0, получен {balance}"
        )

    def test_balance_has_correct_currency(self, api_client, setup_mocks):
        """Валюта баланса — RUB (643)."""
        accounts = api_client.get_accounts()
        rub_account = next(a for a in accounts.accounts if a.alias == "qw_wallet_rub")

        assert rub_account.balance.currency == 643, (
            f"Ожидалась валюта 643 (RUB), получена {rub_account.balance.currency}"
        )

    def test_accounts_structure_is_valid(self, api_client, setup_mocks):
        """Структура ответа accounts соответствует схеме."""
        accounts = api_client.get_accounts()

        assert len(accounts.accounts) > 0, "Список счетов не должен быть пустым"

        for account in accounts.accounts:
            assert account.alias, "alias не должен быть пустым"
            assert account.title, "title не должен быть пустым"
            assert account.currency in (643, 840, 978), (
                f"Неизвестная валюта: {account.currency}"
            )

    def test_retry_on_empty_balance(self, api_client, mock_api):
        """При пустом balance делается повторный запрос с timeout и alias."""
        # Первый ответ — пустой balance
        empty_balance_response = {
            "accounts": [{
                "alias": "qw_wallet_rub",
                "fsAlias": "qb_wallet",
                "bankAlias": "QIWI",
                "title": "QIWI Wallet",
                "hasBalance": True,
                "currency": 643,
                "type": {"id": "WALLET", "title": "QIWI Wallet"},
                "balance": None,  # Пустой баланс
            }]
        }

        # Второй ответ - с балансом
        filled_balance_response = {
            "accounts": [{
                "alias": "qw_wallet_rub",
                "fsAlias": "qb_wallet",
                "bankAlias": "QIWI",
                "title": "QIWI Wallet",
                "hasBalance": True,
                "currency": 643,
                "type": {"id": "WALLET", "title": "QIWI Wallet"},
                "balance": {"amount": 500.00, "currency": 643},
            }]
        }

        mock_api.add(
            responses.GET,
            f"{config.BASE_URL}/funding-sources/v2/persons/{config.PERSON_ID}/accounts",
            json=empty_balance_response,
            status=200,
        )
        mock_api.add(
            responses.GET,
            f"{config.BASE_URL}/funding-sources/v2/persons/{config.PERSON_ID}/accounts",
            json=filled_balance_response,
            status=200,
        )

        balance = api_client.get_account_balance("qw_wallet_rub")
        assert balance == 500.00

    def test_wallet_not_found_returns_404(self, api_client, mock_api):
        """При несуществующем кошельке API возвращает 404."""
        mock_api.add(
            responses.GET,
            f"{config.BASE_URL}/funding-sources/v2/persons/{config.PERSON_ID}/accounts",
            json={"code": "wallet.not.found", "message": "Wallet not found"},
            status=404,
        )

        with pytest.raises(QIWIApiError) as exc_info:
            api_client.get_accounts()

        assert exc_info.value.status_code == 404

    @pytest.mark.parametrize("invalid_balance", [0, -100, -0.01])
    def test_negative_or_zero_balance_detected(self, api_client, mock_api, invalid_balance):
        """Клиент корректно возвращает нулевой/отрицательный баланс (для дальнейшей валидации)."""
        mock_api.add(
            responses.GET,
            f"{config.BASE_URL}/funding-sources/v2/persons/{config.PERSON_ID}/accounts",
            json={
                "accounts": [{
                    "alias": "qw_wallet_rub",
                    "fsAlias": "qb_wallet",
                    "bankAlias": "QIWI",
                    "title": "QIWI Wallet",
                    "hasBalance": True,
                    "currency": 643,
                    "type": {"id": "WALLET", "title": "QIWI Wallet"},
                    "balance": {"amount": invalid_balance, "currency": 643},
                }]
            },
            status=200,
        )

        # Клиент возвращает значение как есть
        balance = api_client.get_account_balance("qw_wallet_rub")
        assert balance == invalid_balance, (
            f"Клиент должен вернуть значение {invalid_balance}, получено {balance}"
        )
        # А бизнес-валидация (баланс > 0) - это отдельный слой,
        # который должен проверяться на уровне тестов/сервиса, а не клиента
