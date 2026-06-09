"""HTTP-клиент для работы с API QIWI."""
import time
import logging
from typing import Optional

import requests
from requests import Response

from config import config
from models.schemas import (
    ProfileResponse,
    AccountsResponse,
    PaymentInfo,
    PaymentHistoryItem,
)

logger = logging.getLogger(__name__)


class QIWIApiClient:
    """Клиент для работы с API QIWI Кошелька.

    Инкапсулирует работу с HTTP, обработку ошибок и валидацию ответов.
    """

    def __init__(self, base_url: str = None, token: str = None, person_id: str = None):
        self.base_url = (base_url or config.BASE_URL).rstrip("/")
        self.person_id = person_id or config.PERSON_ID
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token or config.API_TOKEN}",
            "User-Agent": "QIWI-API-Tests/1.0",
        })
        self.session.timeout = config.REQUEST_TIMEOUT

    def _build_url(self, endpoint: str, **kwargs) -> str:
        """Формирует полный URL эндпоинта."""
        path = endpoint.format(person_id=self.person_id, wallet=self.person_id, **kwargs)
        return f"{self.base_url}{path}"

    def _handle_response(self, response: Response) -> dict:
        """Обработка ответа: проверка статуса и парсинг JSON."""
        logger.debug(f"Response [{response.status_code}]: {response.text[:200]}")

        if response.status_code >= 400:
            raise QIWIApiError(
                status_code=response.status_code,
                message=response.text,
                url=response.url,
            )

        if response.status_code == 204:
            return {}

        return response.json()

    # === Задание 1: Проверка доступности ===

    def get_profile(self) -> ProfileResponse:
        """Получение профиля пользователя (проверка доступности).

        GET /person-profile/v1/profile/current
        """
        url = self._build_url(config.ENDPOINTS["profile"])
        response = self.session.get(url)
        data = self._handle_response(response)
        return ProfileResponse(**data)

    # === Задание 2: Проверка баланса ===

    def get_accounts(self) -> AccountsResponse:
        """Получение списка счетов с балансами.

        GET /funding-sources/v2/persons/{personId}/accounts
        """
        url = self._build_url(config.ENDPOINTS["accounts"])
        response = self.session.get(url)
        data = self._handle_response(response)
        return AccountsResponse(**data)

    def get_account_balance(self, alias: str) -> float:
        """Получение баланса конкретного счёта.

        Если баланс пустой, делает повторный запрос с timeout и alias
        (согласно документации).
        """
        accounts_resp = self.get_accounts()
        target = next((a for a in accounts_resp.accounts if a.alias == alias), None)

        if not target:
            raise ValueError(f"Account with alias '{alias}' not found")

        # Повторный запрос, если balance пустой, но hasBalance=true
        if not target.balance and target.hasBalance:
            url = self._build_url(config.ENDPOINTS["accounts"])
            response = self.session.get(url, params={"timeout": 1000, "alias": alias})
            data = self._handle_response(response)
            accounts = AccountsResponse(**data).accounts
            target = next(a for a in accounts if a.alias == alias)

        if not target.balance:
            raise ValueError(f"Balance is empty for account '{alias}'")

        return target.balance.amount

    # === Задание 3: Создание платежа ===

    def create_payment(
            self,
            to_account: str,
            amount: float,
            currency: str = "643",
            comment: str = "",
    ) -> PaymentInfo:
        """Создание платежа на QIWI Кошелёк.

        POST /sinap/api/v2/terms/99/payments

        Args:
            to_account: Номер кошелька получателя (например, +79991234567)
            amount: Сумма платежа
            currency: Код валюты (643 - RUB)
            comment: Комментарий к платежу
        """
        url = self._build_url(config.ENDPOINTS["create_payment"])

        # Уникальный ID: 1000 * Unix time в секундах (по документации)
        payment_id = str(int(time.time() * 1000))

        payload = {
            "id": payment_id,
            "sum": {"amount": amount, "currency": currency},
            "paymentMethod": {"type": "Account", "accountId": "643"},
            "fields": {"account": to_account},
            "comment": comment,
        }

        response = self.session.post(url, json=payload)
        data = self._handle_response(response)
        return PaymentInfo(**data)

    # === Задание 4: Исполнение платежа ===

    def get_transaction(self, txn_id: str, txn_type: str = "OUT") -> dict:
        """Получение информации о транзакции.

        GET /payment-history/v2/transactions/{txnId}
        """
        url = self._build_url(config.ENDPOINTS["transaction"], txn_id=txn_id)
        response = self.session.get(url, params={"type": txn_type})
        return self._handle_response(response)

    def wait_for_payment_status(
            self,
            txn_id: str,
            expected_status: str = "SUCCESS",
            timeout: int = None,
            interval: int = None,
    ) -> dict:
        """Ожидание финального статуса платежа (polling).

        Args:
            txn_id: ID транзакции
            expected_status: Ожидаемый статус
            timeout: Максимальное время ожидания (сек)
            interval: Интервал между запросами (сек)
        """
        timeout = timeout or config.POLLING_TIMEOUT
        interval = interval or config.POLLING_INTERVAL
        start_time = time.time()

        while time.time() - start_time < timeout:
            txn = self.get_transaction(txn_id)
            current_status = txn.get("status")
            logger.info(f"Transaction {txn_id} status: {current_status}")

            if current_status in (expected_status, "ERROR"):
                return txn

            time.sleep(interval)

        raise TimeoutError(
            f"Payment {txn_id} did not reach status '{expected_status}' "
            f"within {timeout} seconds"
        )

    def get_payment_history(self, rows: int = 10) -> dict:
        """Получение истории платежей."""
        url = self._build_url(config.ENDPOINTS["payment_history"])
        response = self.session.get(url, params={"rows": rows})
        return self._handle_response(response)


class QIWIApiError(Exception):
    """Исключение для ошибок API QIWI."""

    def __init__(self, status_code: int, message: str, url: str):
        self.status_code = status_code
        self.message = message
        self.url = url
        super().__init__(f"[{status_code}] {url}: {message}")
