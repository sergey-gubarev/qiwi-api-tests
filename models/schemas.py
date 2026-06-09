"""Pydantic-модели для валидации ответов API QIWI."""
from typing import Optional, List
from pydantic import BaseModel, Field


class Money(BaseModel):
    """Сумма с валютой."""
    amount: float
    currency: int  # ISO-4217: 643 - RUB, 840 - USD, 978 - EUR


class AccountType(BaseModel):
    """Тип счёта."""
    id: str
    title: str


class Balance(BaseModel):
    """Баланс счёта."""
    amount: float
    currency: int


class Account(BaseModel):
    """Счёт QIWI Кошелька."""
    alias: str
    fsAlias: str
    bankAlias: str
    title: str
    hasBalance: bool
    currency: int
    type: AccountType
    balance: Optional[Balance] = None


class AccountsResponse(BaseModel):
    """Ответ на запрос списка счетов."""
    accounts: List[Account]


class AuthInfo(BaseModel):
    """Информация об авторизации."""
    personId: int
    registrationDate: str
    boundEmail: Optional[str] = None
    ip: Optional[str] = None
    lastLoginDate: Optional[str] = None


class ContractInfo(BaseModel):
    """Информация о кошельке."""
    blocked: bool
    contractId: int
    creationDate: str


class ProfileResponse(BaseModel):
    """Ответ на запрос профиля."""
    authInfo: AuthInfo
    contractInfo: ContractInfo


class TransactionState(BaseModel):
    """Состояние транзакции."""
    code: str  # Accepted


class Transaction(BaseModel):
    """Транзакция в процессинге."""
    id: str
    state: TransactionState


class PaymentInfo(BaseModel):
    """Информация о созданном платеже."""
    id: str
    terms: str
    fields: dict
    sum: Money
    source: str
    comment: Optional[str] = None
    transaction: Transaction


class PaymentHistoryItem(BaseModel):
    """Элемент истории платежей."""
    txnId: int
    personId: int
    date: str
    errorCode: int
    error: Optional[str] = None
    status: str  # WAITING / SUCCESS / ERROR
    type: str  # IN / OUT
    statusText: str
    account: str
    sum: Money
    commission: Money
    total: Money


class PaymentHistoryResponse(BaseModel):
    """Ответ на запрос истории платежей."""
    data: List[PaymentHistoryItem]
    nextTxnId: Optional[int] = None
    nextTxnDate: Optional[str] = None
