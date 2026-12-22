import hashlib
import hmac
import json
from types import SimpleNamespace
from urllib.parse import urlencode

import pytest
from fastapi import HTTPException

from app import auth
from app.config import Settings


def signed_init_data(user_id: int, bot_token: str) -> str:
    values = {
        "auth_date": "1760000000",
        "user": json.dumps({"id": user_id}),
    }
    check_string = "\n".join(f"{key}={values[key]}" for key in sorted(values))
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    values["hash"] = hmac.new(secret, check_string.encode(), hashlib.sha256).hexdigest()
    return urlencode(values)


def test_settings_parse_multiple_admin_ids():
    settings = Settings(
        _env_file=None,
        telegram_bot_token="test-token",
        telegram_group_chat_id="test-group",
        admin_telegram_ids="101, 202,101",
    )

    assert settings.admin_ids == frozenset({101, 202})
    assert settings.dev_admin_id == 101


def test_settings_keep_supporting_legacy_admin_id():
    settings = Settings(
        _env_file=None,
        telegram_bot_token="test-token",
        telegram_group_chat_id="test-group",
        admin_telegram_id=101,
    )

    assert settings.admin_ids == frozenset({101})


def test_legacy_admin_setting_accepts_comma_separated_ids():
    settings = Settings(
        _env_file=None,
        telegram_bot_token="test-token",
        telegram_group_chat_id="test-group",
        admin_telegram_id="101, 202",
    )

    assert settings.admin_ids == frozenset({101, 202})


def test_settings_reject_malformed_admin_ids():
    with pytest.raises(ValueError, match="must contain comma-separated integers"):
        Settings(
            _env_file=None,
            telegram_bot_token="test-token",
            telegram_group_chat_id="test-group",
            admin_telegram_ids="101,not-a-number",
        )


def test_verify_init_data_accepts_any_configured_admin(monkeypatch):
    token = "test-token"
    monkeypatch.setattr(
        auth,
        "get_settings",
        lambda: SimpleNamespace(telegram_bot_token=token, admin_ids=frozenset({101, 202})),
    )

    assert auth.verify_init_data(signed_init_data(202, token))["id"] == 202


def test_verify_init_data_rejects_non_admin(monkeypatch):
    token = "test-token"
    monkeypatch.setattr(
        auth,
        "get_settings",
        lambda: SimpleNamespace(telegram_bot_token=token, admin_ids=frozenset({101, 202})),
    )

    with pytest.raises(HTTPException) as error:
        auth.verify_init_data(signed_init_data(303, token))

    assert error.value.status_code == 403
