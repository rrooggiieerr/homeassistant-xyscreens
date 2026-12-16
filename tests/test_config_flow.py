"""Tests for the XY Screens config flow."""

from typing import Any
from unittest.mock import MagicMock

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.xyscreens.const import (
    CONF_DEVICE_TYPE,
    CONF_DEVICE_TYPE_PROJECTOR_LIFT,
    CONF_DEVICE_TYPE_PROJECTOR_SCREEN,
    CONF_INVERTED,
    CONF_SERIAL_PORT,
    CONF_TIME_CLOSE,
    CONF_TIME_OPEN,
    DOMAIN,
)
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from .conftest import SERIAL_PORT, TIME_CLOSE, TIME_OPEN

USER_INPUT = {
    CONF_SERIAL_PORT: SERIAL_PORT,
    CONF_ADDRESS: "aaeeee",
    CONF_DEVICE_TYPE: CONF_DEVICE_TYPE_PROJECTOR_SCREEN,
    CONF_TIME_OPEN: TIME_OPEN,
    CONF_TIME_CLOSE: TIME_CLOSE,
    CONF_INVERTED: False,
}

RECONFIGURE_INPUT = {
    CONF_SERIAL_PORT: "/dev/ttyUSB1",
    CONF_ADDRESS: "EEEEEE",
    CONF_TIME_OPEN: 30,
    CONF_TIME_CLOSE: 35,
    CONF_INVERTED: True,
}

# Input that fails validation, the mocked connection test result, and the
# errors the form shows.
INVALID_INPUT = [
    ({CONF_ADDRESS: "ZZ"}, True, {CONF_ADDRESS: "invalid_address"}),
    ({CONF_ADDRESS: "AAEE"}, True, {CONF_ADDRESS: "invalid_address"}),
    ({}, False, {CONF_SERIAL_PORT: "cannot_connect"}),
]


async def test_user_flow(hass: HomeAssistant, mock_xyscreens: MagicMock) -> None:
    """Test the user flow creates an entry with the address in upper case."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["errors"] == {}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Projector screen AAEEEE"
    assert result["data"] == {
        CONF_SERIAL_PORT: SERIAL_PORT,
        CONF_ADDRESS: "AAEEEE",
        CONF_DEVICE_TYPE: CONF_DEVICE_TYPE_PROJECTOR_SCREEN,
    }
    assert result["options"] == {
        CONF_TIME_OPEN: TIME_OPEN,
        CONF_TIME_CLOSE: TIME_CLOSE,
        CONF_INVERTED: False,
    }
    assert result["result"].state is ConfigEntryState.LOADED


async def test_user_flow_projector_lift(
    hass: HomeAssistant, mock_xyscreens: MagicMock
) -> None:
    """Test the title of a projector lift entry."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {**USER_INPUT, CONF_DEVICE_TYPE: CONF_DEVICE_TYPE_PROJECTOR_LIFT},
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Projector lift AAEEEE"
    assert result["data"][CONF_DEVICE_TYPE] == CONF_DEVICE_TYPE_PROJECTOR_LIFT


@pytest.mark.parametrize(("invalid_input", "connects", "errors"), INVALID_INPUT)
async def test_user_flow_errors(
    hass: HomeAssistant,
    mock_xyscreens: MagicMock,
    invalid_input: dict[str, Any],
    connects: bool,
    errors: dict[str, str],
) -> None:
    """Test the user flow shows an error, and recovers once the input is fixed."""
    mock_xyscreens.async_test_connection.return_value = connects

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**USER_INPUT, **invalid_input}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["errors"] == errors

    mock_xyscreens.async_test_connection.return_value = True
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_ADDRESS] == "AAEEEE"


async def test_user_flow_already_configured(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, mock_xyscreens: MagicMock
) -> None:
    """Test a second entry with the same serial port and address is rejected."""
    mock_config_entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reconfigure_flow(
    hass: HomeAssistant, init_integration: MockConfigEntry
) -> None:
    """Test the reconfigure flow updates the entry and keeps its title."""
    result = await init_integration.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reconfigure"
    assert result["errors"] == {}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], RECONFIGURE_INPUT
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert init_integration.title == "Projector screen AAEEEE"
    assert init_integration.data == {
        CONF_SERIAL_PORT: "/dev/ttyUSB1",
        CONF_ADDRESS: "EEEEEE",
        CONF_DEVICE_TYPE: CONF_DEVICE_TYPE_PROJECTOR_SCREEN,
    }
    assert init_integration.options == {
        CONF_TIME_OPEN: 30,
        CONF_TIME_CLOSE: 35,
        CONF_INVERTED: True,
    }
    assert init_integration.state is ConfigEntryState.LOADED


@pytest.mark.parametrize(("invalid_input", "connects", "errors"), INVALID_INPUT)
async def test_reconfigure_flow_errors(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    mock_xyscreens: MagicMock,
    invalid_input: dict[str, Any],
    connects: bool,
    errors: dict[str, str],
) -> None:
    """Test the reconfigure flow shows an error, and recovers once fixed."""
    mock_xyscreens.async_test_connection.return_value = connects

    result = await init_integration.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**RECONFIGURE_INPUT, **invalid_input}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reconfigure"
    assert result["errors"] == errors

    mock_xyscreens.async_test_connection.return_value = True
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], RECONFIGURE_INPUT
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert init_integration.data[CONF_ADDRESS] == "EEEEEE"


async def test_reconfigure_flow_already_configured(
    hass: HomeAssistant, init_integration: MockConfigEntry
) -> None:
    """Test reconfiguring to the serial port and address of another entry."""
    MockConfigEntry(
        domain=DOMAIN,
        version=2,
        minor_version=2,
        data={
            CONF_SERIAL_PORT: "/dev/ttyUSB1",
            CONF_ADDRESS: "EEEEEE",
            CONF_DEVICE_TYPE: CONF_DEVICE_TYPE_PROJECTOR_SCREEN,
        },
        options={CONF_TIME_OPEN: 20, CONF_TIME_CLOSE: 20, CONF_INVERTED: False},
    ).add_to_hass(hass)

    result = await init_integration.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], RECONFIGURE_INPUT
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert init_integration.data[CONF_SERIAL_PORT] == SERIAL_PORT
