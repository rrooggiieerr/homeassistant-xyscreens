"""Tests for the XY Screens diagnostics."""

from unittest.mock import MagicMock

from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.components.diagnostics import get_diagnostics_for_config_entry
from pytest_homeassistant.typing import ClientSessionGenerator

from custom_components.xyscreens.const import DOMAIN
from homeassistant.components.cover import DOMAIN as COVER_DOMAIN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .conftest import SERIAL_PORT, TIME_CLOSE, TIME_OPEN


async def test_diagnostics(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
    init_integration: MockConfigEntry,
    mock_xyscreens: MagicMock,
    entity_registry: er.EntityRegistry,
) -> None:
    """Test the config entry diagnostics."""
    mock_xyscreens.async_test_connection.return_value = False
    entity_id = entity_registry.async_get_entity_id(
        COVER_DOMAIN, DOMAIN, init_integration.entry_id
    )

    diagnostics = await get_diagnostics_for_config_entry(
        hass, hass_client, init_integration
    )

    assert diagnostics == {
        "entry": {
            "version": 2,
            "minor_version": 2,
            "data": {
                "serial_port": SERIAL_PORT,
                "address": "AAEEEE",
                "device_type": "projector_screen",
            },
            "options": {
                "time_open": TIME_OPEN,
                "time_close": TIME_CLOSE,
                "inverted": False,
            },
        },
        "settings": {
            "device_type": "projector_screen",
            "down_time": TIME_OPEN,
            "up_time": TIME_CLOSE,
            "inverted": False,
        },
        "entities": [
            {"entity_id": entity_id, "translation_key": "projector_screen"},
        ],
        "screen": {
            "state": "UP",
            "position": 0.0,
            "can_connect": False,
        },
    }
