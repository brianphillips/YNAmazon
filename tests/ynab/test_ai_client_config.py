"""Tests for configurable OpenAI-compatible base URL and model settings."""

from unittest.mock import MagicMock, patch

from pydantic import SecretStr

from ynamazon import USER_AGENT
from ynamazon.settings import settings
from ynamazon.ynab_memo import _create_openai_client, generate_ai_summary


def test_create_openai_client_defaults(monkeypatch) -> None:
    monkeypatch.setattr(settings, "openai_api_key", SecretStr("test-key"))
    monkeypatch.setattr(settings, "openai_base_url", None)

    mock_openai = MagicMock()
    with patch("ynamazon.ynab_memo.OpenAI", mock_openai):
        _create_openai_client()

    mock_openai.assert_called_once_with(
        api_key="test-key",
        default_headers={"User-Agent": USER_AGENT},
    )


def test_create_openai_client_ignores_blank_base_url(monkeypatch) -> None:
    monkeypatch.setattr(settings, "openai_api_key", SecretStr("test-key"))
    monkeypatch.setattr(settings, "openai_base_url", "   ")

    mock_openai = MagicMock()
    with patch("ynamazon.ynab_memo.OpenAI", mock_openai):
        _create_openai_client()

    mock_openai.assert_called_once_with(
        api_key="test-key",
        default_headers={"User-Agent": USER_AGENT},
    )


def test_generate_ai_summary_uses_custom_base_url_and_model(monkeypatch) -> None:
    gemini_base_url = "https://generativelanguage.googleapis.com/v1beta/openai/"
    gemini_model = "gemini-flash-lite-latest"
    monkeypatch.setattr(settings, "openai_api_key", SecretStr("gemini-key"))
    monkeypatch.setattr(settings, "openai_base_url", gemini_base_url)
    monkeypatch.setattr(settings, "openai_model", gemini_model)

    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value.choices = [
        MagicMock(message=MagicMock(content="Coffee beans and filters"))
    ]
    mock_openai = MagicMock(return_value=mock_client)

    with patch("ynamazon.ynab_memo.OpenAI", mock_openai):
        result = generate_ai_summary(
            items=["Coffee beans", "Paper filters"],
            order_url="https://www.amazon.com/gp/your-account/order-details?orderID=123-1234567-1234567",
        )

    assert result == "Coffee beans and filters"
    mock_openai.assert_called_once_with(
        api_key="gemini-key",
        default_headers={"User-Agent": USER_AGENT},
        base_url=gemini_base_url,
    )
    assert mock_client.chat.completions.create.call_args.kwargs["model"] == gemini_model
