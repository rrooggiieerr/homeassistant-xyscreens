"""Diagnostics support for the XY Screens integration."""

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from . import XYScreensConfigEntry
from .const import (
    CONF_DEVICE_TYPE,
    CONF_DEVICE_TYPE_PROJECTOR_SCREEN,
    CONF_INVERTED,
    CONF_TIME_CLOSE,
    CONF_TIME_OPEN,
)


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: XYScreensConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    screen = entry.runtime_data
    state, position = screen.update_status()
    time_open = entry.options[CONF_TIME_OPEN]
    entity_registry = er.async_get(hass)

    return {
        "entry": {
            "version": entry.version,
            "minor_version": entry.minor_version,
            "data": dict(entry.data),
            "options": dict(entry.options),
        },
        "settings": {
            "device_type": entry.data.get(
                CONF_DEVICE_TYPE, CONF_DEVICE_TYPE_PROJECTOR_SCREEN
            ),
            # The open time is how long the screen takes to go down, the close
            # time how long it takes to go up, as passed to the XYScreens client.
            "down_time": time_open,
            "up_time": entry.options.get(CONF_TIME_CLOSE, time_open),
            "inverted": entry.options.get(CONF_INVERTED, False),
        },
        "entities": [
            {
                "entity_id": entity_entry.entity_id,
                # Ends in _inverted when the state translations are inverted.
                "translation_key": entity_entry.translation_key,
            }
            for entity_entry in er.async_entries_for_config_entry(
                entity_registry, entry.entry_id
            )
        ],
        "screen": {
            "state": state.name,
            # The library's position, where 0 is fully up and 100 is fully down.
            "position": position,
            # Whether the serial port can be opened. The screen doesn't reply to
            # commands, so this can't tell whether the screen itself is listening.
            "can_connect": await screen.async_test_connection(),
        },
    }
