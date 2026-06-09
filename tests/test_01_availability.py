"""Задание 1: Проверка доступности сервиса.

Подход: используем метод GET /person-profile/v1/profile/current
как "пинг" сервиса. Если API возвращает корректный ответ с профилем -
сервис доступен.

Проверяем:
- HTTP статус 200
- Структуру JSON (наличие обязательных полей)
- Соответствие Pydantic-схеме
- Время ответа
- Обработку ошибок авторизации
"""
import time
import pytest
import responses

from config import config


class TestServiceAvailability:
    """Проверка доступности сервиса QIWI API."""

    def test_api_returns_200_on_profile_request(self, api_client, setup_mocks):
        """API возвращает 200 OK при запросе профиля."""
        response = api_client.session.get(
            f"{config.BASE_URL}/person-profile/v1/profile/current"
        )
        assert response.status_code == 200, (
            f"Ожидался статус 200, получен {response.status_code}"
        )

    def test_profile_response_has_required_fields(self, api_client, setup_mocks):
        """Ответ содержит обязательные поля authInfo и contractInfo."""
        profile = api_client.get_profile()

        assert profile.authInfo is not None, "Отсутствует authInfo"
        assert profile.contractInfo is not None, "Отсутствует contractInfo"
        assert profile.authInfo.personId > 0, "personId должен быть положительным"
        assert profile.contractInfo.contractId > 0, "contractId должен быть положительным"

    def test_profile_matches_pydantic_schema(self, api_client, setup_mocks):
        """Ответ полностью соответствует Pydantic-схеме."""
        # Если данные не соответствуют схеме, Pydantic выбросит ValidationError
        profile = api_client.get_profile()
        assert profile is not None

    def test_api_response_time_under_5_seconds(self, api_client, setup_mocks):
        """Время ответа API не превышает 5 секунд."""
        start = time.time()
        api_client.get_profile()
        elapsed = time.time() - start

        assert elapsed < 5.0, (
            f"Время ответа {elapsed:.2f}с превышает лимит 5с"
        )

    def test_api_returns_401_on_invalid_token(self, api_client, mock_api):
        """API возвращает 401 при невалидном токене."""
        mock_api.add(
            responses.GET,
            f"{config.BASE_URL}/person-profile/v1/profile/current",
            json={"code": "auth.invalid", "message": "Invalid token"},
            status=401,
        )

        from api_client.client import QIWIApiError

        with pytest.raises(QIWIApiError) as exc_info:
            api_client.get_profile()

        assert exc_info.value.status_code == 401

    def test_api_returns_valid_json_format(self, api_client, setup_mocks):
        """Ответ — валидный JSON с корректным Content-Type."""
        response = api_client.session.get(
            f"{config.BASE_URL}/person-profile/v1/profile/current"
        )
        assert "application/json" in response.headers.get("Content-Type", "")

        # Не должно быть исключений при парсинге
        data = response.json()
        assert isinstance(data, dict)
