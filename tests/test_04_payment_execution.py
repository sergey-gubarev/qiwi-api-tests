"""Задание 4: Проверка исполнения платежа.

Проверяем:
- Статус транзакции после создания (SUCCESS / WAITING / ERROR)
- Сумма в истории платежей
- Баланс после исполнения (списание 1 рубля + комиссия)
- Polling при статусе WAITING
"""
import pytest
import responses

from config import config
from api_client.client import QIWIApiError


class TestPaymentExecution:
    """Исполнение созданного платежа."""

    TXN_ID = "11982501857"

    def test_transaction_reaches_success_status(self, api_client, mock_api):
        """Транзакция достигает статуса SUCCESS."""
        mock_api.add(
            responses.GET,
            f"{config.BASE_URL}/payment-history/v2/transactions/{self.TXN_ID}",
            json={
                "txnId": int(self.TXN_ID),
                "personId": 79999999999,
                "date": "2026-06-09T15:00:00+03:00",
                "errorCode": 0,
                "error": None,
                "status": "SUCCESS",
                "type": "OUT",
                "statusText": "Успешно",
                "account": "+79261112233",
                "sum": {"amount": 1.00, "currency": 643},
                "commission": {"amount": 0.00, "currency": 643},
                "total": {"amount": 1.00, "currency": 643},
            },
            status=200,
        )

        txn = api_client.wait_for_payment_status(self.TXN_ID, expected_status="SUCCESS")

        assert txn["status"] == "SUCCESS", (
            f"Ожидался статус SUCCESS, получен {txn['status']}"
        )

    def test_transaction_amount_matches_payment(self, api_client, mock_api):
        """Сумма в истории совпадает с суммой созданного платежа (1 рубль)."""
        mock_api.add(
            responses.GET,
            f"{config.BASE_URL}/payment-history/v2/transactions/{self.TXN_ID}",
            json={
                "txnId": int(self.TXN_ID),
                "status": "SUCCESS",
                "sum": {"amount": 1.00, "currency": 643},
                "commission": {"amount": 0.00, "currency": 643},
                "total": {"amount": 1.00, "currency": 643},
            },
            status=200,
        )

        txn = api_client.get_transaction(self.TXN_ID)

        assert txn["sum"]["amount"] == 1.00, (
            f"Сумма платежа должна быть 1.00, получена {txn['sum']['amount']}"
        )

    def test_balance_decreased_after_payment(self, api_client, mock_api):
        """После исполнения платежа баланс уменьшился на 1 рубль + комиссия."""
        # Исходный баланс: 1500.50
        # Платёж: 1.00 + комиссия 0.00
        # Ожидаемый баланс: 1499.50

        mock_api.add(
            responses.GET,
            f"{config.BASE_URL}/payment-history/v2/transactions/{self.TXN_ID}",
            json={
                "txnId": int(self.TXN_ID),
                "status": "SUCCESS",
                "sum": {"amount": 1.00, "currency": 643},
                "commission": {"amount": 0.00, "currency": 643},
                "total": {"amount": 1.00, "currency": 643},
            },
            status=200,
        )

        # Обновлённый баланс после платежа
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
                    "balance": {"amount": 1499.50, "currency": 643},
                }]
            },
            status=200,
        )

        initial_balance = 1500.50
        txn = api_client.get_transaction(self.TXN_ID)
        payment_total = txn["total"]["amount"]

        new_balance = api_client.get_account_balance("qw_wallet_rub")
        expected_balance = initial_balance - payment_total

        assert abs(new_balance - expected_balance) < 0.01, (
            f"Баланс должен быть {expected_balance}, получен {new_balance}"
        )

    def test_polling_on_waiting_status(self, api_client, mock_api):
        """При статусе WAITING клиент делает polling до SUCCESS."""
        # Первый запрос - WAITING
        mock_api.add(
            responses.GET,
            f"{config.BASE_URL}/payment-history/v2/transactions/{self.TXN_ID}",
            json={
                "txnId": int(self.TXN_ID),
                "status": "WAITING",
                "statusText": "Запрос обрабатывается",
            },
            status=200,
        )
        # Второй запрос - SUCCESS
        mock_api.add(
            responses.GET,
            f"{config.BASE_URL}/payment-history/v2/transactions/{self.TXN_ID}",
            json={
                "txnId": int(self.TXN_ID),
                "status": "SUCCESS",
                "statusText": "Успешно",
            },
            status=200,
        )

        txn = api_client.wait_for_payment_status(
            self.TXN_ID, expected_status="SUCCESS", timeout=10, interval=1
        )

        assert txn["status"] == "SUCCESS"

    def test_transaction_not_found_returns_404(self, api_client, mock_api):
        """При несуществующей транзакции API возвращает 404."""
        mock_api.add(
            responses.GET,
            f"{config.BASE_URL}/payment-history/v2/transactions/99999999999",
            json={"code": "transaction.not.found", "message": "Transaction not found"},
            status=404,
        )

        with pytest.raises(QIWIApiError) as exc_info:
            api_client.get_transaction("99999999999")

        assert exc_info.value.status_code == 404

    def test_error_status_preserves_error_code(self, api_client, mock_api):
        """При статусе ERROR сохраняется код ошибки."""
        mock_api.add(
            responses.GET,
            f"{config.BASE_URL}/payment-history/v2/transactions/{self.TXN_ID}",
            json={
                "txnId": int(self.TXN_ID),
                "status": "ERROR",
                "errorCode": 220,
                "error": "Недостаточно средств",
            },
            status=200,
        )

        txn = api_client.wait_for_payment_status(
            self.TXN_ID, expected_status="SUCCESS", timeout=5, interval=1
        )

        assert txn["status"] == "ERROR"
        assert txn["errorCode"] == 220
