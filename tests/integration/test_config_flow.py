# pylint: disable=line-too-long, unused-argument
"""Test the config flow."""

import pytest
from requests_mock import Mocker

from custom_components.ms365_teams.integration.const_integration import CONF_UPDATE_INTERVAL
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from ..const import BASE_CONFIG_ENTRY, CLIENT_ID, CLIENT_SECRET, ENTITY_NAME
from ..helpers.mock_config_entry import MS365MockConfigEntry
from ..helpers.utils import build_token_url, mock_token
from .const_integration import AUTH_CALLBACK_PATH_DEFAULT, BASE_TOKEN_PERMS, DOMAIN
from .helpers_integration.mocks import MS365MOCKS


async def test_invalid_config(
    hass: HomeAssistant,
    requests_mock: Mocker,
) -> None:
    """Test the default config_flow."""
    mock_token(requests_mock, BASE_TOKEN_PERMS)
    MS365MOCKS.standard_mocks(requests_mock)

    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={
            "entity_name": ENTITY_NAME,
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "alt_auth_method": False,
            "chat_enable": "Disabled",
            "status_enable": "Update",
            "alternate_email": "jane@nomail.com",
            "api_options": {"country": "Default"},
        },
    )

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert "errors" in result
    assert "status_enable" in result["errors"]
    assert result["errors"]["status_enable"] == "status_enable_should_be_read"


async def test_options_flow(
    hass: HomeAssistant,
    setup_base_integration,
    base_config_entry: MS365MockConfigEntry,
) -> None:
    """Test the options flow."""

    result = await hass.config_entries.options.async_init(base_config_entry.entry_id)

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    schema = result["data_schema"].schema
    assert get_schema_default(schema, CONF_UPDATE_INTERVAL) == 30

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        user_input={
            CONF_UPDATE_INTERVAL: 5,
        },
    )
    assert result.get("type") is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_UPDATE_INTERVAL] == 5


@pytest.mark.parametrize(
    "set_home_account_id",
    [{"tenant_id": "9188040d-6c67-4c5b-b112-36a304b66dad"}],
    indirect=True,
)
async def test_default_flow_personal_account(
    hass: HomeAssistant,
    requests_mock: Mocker,
    set_home_account_id,
) -> None:
    """Test the default config_flow."""
    mock_token(requests_mock, BASE_TOKEN_PERMS)
    MS365MOCKS.standard_mocks(requests_mock)

    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["step_id"] == "user"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input=BASE_CONFIG_ENTRY,
    )
    assert result["step_id"] == "request_default"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        user_input={
            "url": build_token_url(result, AUTH_CALLBACK_PATH_DEFAULT),
        },
    )

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "request_default"
    assert "errors" in result
    assert "url" in result["errors"]
    assert result["errors"]["url"] == "personal_account"


def get_schema_default(schema, key_name):
    """Iterate schema to find a key."""
    for schema_key in schema:
        if schema_key == key_name:
            try:
                return schema_key.default()
            except TypeError:
                return None
    raise KeyError(f"{key_name} not found in schema")
