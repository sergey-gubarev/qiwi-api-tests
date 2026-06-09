"""Мок-ответы API для офлайн-тестирования.

Основаны на реальных примерах из документации QIWI API.
"""

MOCK_PROFILE = {
    "authInfo": {
        "personId": 79999999999,
        "registrationDate": "2020-01-15T10:30:00+03:00",
        "boundEmail": "test@example.com",
        "ip": "192.168.1.1",
        "lastLoginDate": "2026-06-09T14:22:00+03:00",
    },
    "contractInfo": {
        "blocked": False,
        "contractId": 79999999999,
        "creationDate": "2020-01-15T10:30:00+03:00",
        "features": [],
        "identificationInfo": [
            {
                "bankAlias": "QIWI",
                "identificationLevel": "FULL",
                "passportExpired": False,
            }
        ],
    },
}

MOCK_ACCOUNTS = {
    "accounts": [
        {
            "alias": "qw_wallet_rub",
            "fsAlias": "qb_wallet",
            "bankAlias": "QIWI",
            "title": "QIWI Кошелёк",
            "hasBalance": True,
            "currency": 643,
            "type": {"id": "WALLET", "title": "QIWI Wallet"},
            "balance": {"amount": 1500.50, "currency": 643},
        },
        {
            "alias": "qw_wallet_usd",
            "fsAlias": "qb_wallet",
            "bankAlias": "QIWI",
            "title": "QIWI Wallet USD",
            "hasBalance": True,
            "currency": 840,
            "type": {"id": "WALLET", "title": "QIWI Wallet"},
            "balance": {"amount": 100.00, "currency": 840},
        },
    ]
}

MOCK_PAYMENT_INFO = {
    "id": "1718000000000",
    "terms": "99",
    "fields": {"account": "+79261112233"},
    "sum": {"amount": 1.0, "currency": "643"},  # float, не int
    "source": "account_643",
    "comment": "Test payment 1 RUB",
    "transaction": {
        "id": "11982501857",
        "state": {"code": "Accepted"},
    },
}

MOCK_TRANSACTION_SUCCESS = {
    "txnId": 11982501857,
    "personId": 79999999999,
    "date": "2026-06-09T15:00:00+03:00",
    "errorCode": 0,
    "error": None,
    "status": "SUCCESS",
    "type": "OUT",
    "statusText": "Успешно",
    "trmTxnId": "1718000000000",
    "account": "+79261112233",
    "sum": {"amount": 1.00, "currency": 643},
    "commission": {"amount": 0.00, "currency": 643},
    "total": {"amount": 1.00, "currency": 643},
    "provider": {
        "id": 99,
        "shortName": "QIWI Wallet",
        "longName": "Перевод на QIWI Кошелёк",
    },
}

MOCK_TRANSACTION_WAITING = {
    **MOCK_TRANSACTION_SUCCESS,
    "status": "WAITING",
    "statusText": "Запрос обрабатывается",
}

MOCK_TRANSACTION_ERROR = {
    **MOCK_TRANSACTION_SUCCESS,
    "status": "ERROR",
    "errorCode": 220,
    "error": "Недостаточно средств",
    "statusText": "Ошибка платежа",
}
