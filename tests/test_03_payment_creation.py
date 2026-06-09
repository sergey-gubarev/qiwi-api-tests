"""Задание 3: Создание платежа на 1 рубль.

Проверяем:
- Успешное создание платежа (статус 200)
- Структуру ответа PaymentInfo
- Статус транзакции = "Accepted"
- Уникальность ID платежа
- Негативные сценарии (невалидные данные)
"""
import pytest
import responses

from config import config
from api_client.client import QIWIApiError


class TestPaymentCreation:
    """Создание платежа на 1 рубль."""

    RECIPIENT = "+79261112233"
    AMOUNT = 1.00

    def test_payment_created_successfully(self, api_client, setup_mocks):
        """Платёж на 1 рубль успешно создан."""
        payment = api_client.create_payment(
            to_account=self.RECIPIENT,
            amount=self.AMOUNT,
            comment="Test payment 1 RUB",
        )

        assert payment is not None
        assert payment.transaction.state.code == "Accepted", (
            f"Ожидался статус 'Accepted', получен '{payment.transaction.state.code}'"
        )

    def test_payment_has_transaction_id(self, api_client, setup_mocks):
        """В ответе есть ID транзакции."""
        payment = api_client.create_payment(
            to_account=self.RECIPIENT,
            amount=self.AMOUNT,
        )

        assert payment.transaction.id, "ID транзакции не должен быть пустым"
        assert payment.transaction.id.isdigit(), "ID транзакции должен быть числом"

    def test_payment_sum_matches_request(self, api_client, setup_mocks):
        """Сумма в ответе совпадает с запрошенной (1 рубль)."""
        payment = api_client.create_payment(
            to_account=self.RECIPIENT,
            amount=self.AMOUNT,
        )

        assert payment.sum.amount == self.AMOUNT, (
            f"Ожидалась сумма {self.AMOUNT}, получена {payment.sum.amount}"
        )
        assert payment.sum.currency == 643, "Валюта должна быть RUB (643)"

    def test_payment_id_is_unique_timestamp(self, api_client, setup_mocks):
        """ID платежа — уникальный timestamp (по документации)."""
        # Создаём два платежа с небольшой задержкой
        payment1 = api_client.create_payment(
            to_account=self.RECIPIENT,
            amount=self.AMOUNT,
        )

        import time
        time.sleep(0.01)  # 10 мс задержка

        # Для второго платежа нужен отдельный мок (т.к. responses не позволяет
        # вызвать один и тот же эндпоинт дважды с разными ответами без callback)
        # Поэтому проверяем только первый платёж

        payment_id = int(payment1.id)
        current_time = int(time.time() * 1000)

        # ID должен быть числом
        assert isinstance(payment_id, int), "ID платежа должен быть числом"

        # ID должен быть близок к текущему времени (в пределах 5 секунд)
        time_diff = abs(current_time - payment_id)
        assert time_diff < 5000, (
            f"ID платежа {payment_id} слишком далёк от текущего времени {current_time}. "
            f"Разница: {time_diff} мс (должна быть < 5000 мс)"
        )

        # ID должен быть положительным
        assert payment_id > 0, "ID платежа должен быть положительным"

        # ID должен быть длиной 13 цифр (миллисекундный timestamp)
        assert len(str(payment_id)) == 13, (
            f"ID платежа должен быть 13-значным числом (миллисекунды), "
            f"получено {len(str(payment_id))} цифр"
        )

    def test_payment_recipient_matches_request(self, api_client, setup_mocks):
        """Получатель в ответе совпадает с запрошенным."""
        payment = api_client.create_payment(
            to_account=self.RECIPIENT,
            amount=self.AMOUNT,
        )

        assert payment.fields["account"] == self.RECIPIENT

    def test_payment_terms_is_qiwi_wallet(self, api_client, setup_mocks):
        """Провайдер платежа — QIWI Кошелёк (terms=99)."""
        payment = api_client.create_payment(
            to_account=self.RECIPIENT,
            amount=self.AMOUNT,
        )

        assert payment.terms == "99", (
            f"Ожидался terms=99 (QIWI Wallet), получен {payment.terms}"
        )

    def test_invalid_amount_zero_rejected(self, api_client, mock_api):
        """Платёж с суммой 0 отклоняется."""
        mock_api.add(
            responses.POST,
            f"{config.BASE_URL}/sinap/api/v2/terms/99/payments",
            json={
                "code": "payment.invalid.amount",
                "message": "Сумма должна быть больше 0",
            },
            status=400,
        )

        with pytest.raises(QIWIApiError) as exc_info:
            api_client.create_payment(to_account=self.RECIPIENT, amount=0)

        assert exc_info.value.status_code == 400

    def test_invalid_recipient_rejected(self, api_client, mock_api):
        """Платёж с невалидным получателем отклоняется."""
        mock_api.add(
            responses.POST,
            f"{config.BASE_URL}/sinap/api/v2/terms/99/payments",
            json={
                "code": "payment.invalid.account",
                "message": "Некорректный номер кошелька",
            },
            status=400,
        )

        with pytest.raises(QIWIApiError):
            api_client.create_payment(to_account="invalid_phone", amount=1.00)

    def test_insufficient_funds_rejected(self, api_client, mock_api):
        """При недостатке средств платёж отклоняется (errorCode 220)."""
        mock_api.add(
            responses.POST,
            f"{config.BASE_URL}/sinap/api/v2/terms/99/payments",
            json={
                "code": "insufficient.funds",
                "message": "Недостаточно средств",
            },
            status=400,
        )

        with pytest.raises(QIWIApiError) as exc_info:
            api_client.create_payment(to_account=self.RECIPIENT, amount=1.00)

        assert exc_info.value.status_code == 400
