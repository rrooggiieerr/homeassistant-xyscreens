"""Tests for setting up, unloading and migrating XY Screens config entries."""

from unittest.mock import MagicMock

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.xyscreens.const import (
    CONF_DEVICE_TYPE,
    CONF_DEVICE_TYPE_PROJECTOR_SCREEN,
    CONF_INVERTED,
    CONF_SERIAL_PORT,
    CONF_TIME_CLOSE,
    CONF_TIME_OPEN,
    DOMAIN,
)
from homeassistant.components.cover import DOMAIN as COVER_DOMAIN
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .conftest import SERIAL_PORT, TIME_CLOSE, TIME_OPEN


async def test_setup_and_unload(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_xyscreens_class: MagicMock,
) -> None:
    """Test setting up creates one client, stored in runtime_data."""
    mock_config_entry.add_to_hass(hass)

    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.LOADED
    mock_xyscreens_class.assert_called_once_with(
        SERIAL_PORT, bytes.fromhex("AAEEEE"), TIME_OPEN, TIME_CLOSE
    )
    assert mock_config_entry.runtime_data is mock_xyscreens_class.return_value

    await hass.config_entries.async_unload(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.NOT_LOADED


async def test_setup_not_ready(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, mock_xyscreens: MagicMock
) -> None:
    """Test setup is retried when the serial port can't be opened."""
    mock_xyscreens.async_test_connection.return_value = False
    mock_config_entry.add_to_hass(hass)

    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_migrate_from_version_1(
    hass: HomeAssistant, mock_xyscreens: MagicMock
) -> None:
    """Test a version 1 entry migrates to version 2.2."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=SERIAL_PORT,
        version=1,
        minor_version=1,
        data={
            CONF_SERIAL_PORT: SERIAL_PORT,
            CONF_TIME_OPEN: TIME_OPEN,
            CONF_TIME_CLOSE: TIME_CLOSE,
        },
    )
    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert entry.version == 2
    assert entry.minor_version == 2
    assert entry.title == f"{SERIAL_PORT} AAEEEE"
    assert entry.unique_id == f"{SERIAL_PORT}-aaeeee"
    assert entry.data == {
        CONF_SERIAL_PORT: SERIAL_PORT,
        CONF_ADDRESS: "AAEEEE",
        CONF_DEVICE_TYPE: CONF_DEVICE_TYPE_PROJECTOR_SCREEN,
    }
    assert entry.options == {
        CONF_TIME_OPEN: TIME_OPEN,
        CONF_TIME_CLOSE: TIME_CLOSE,
        CONF_INVERTED: False,
    }


async def test_migrate_from_version_2_1(
    hass: HomeAssistant, mock_xyscreens: MagicMock
) -> None:
    """Test a version 2.1 entry migrates to version 2.2 and keeps its options."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=SERIAL_PORT,
        version=2,
        minor_version=1,
        data={CONF_SERIAL_PORT: SERIAL_PORT},
        options={
            CONF_TIME_OPEN: TIME_OPEN,
            CONF_TIME_CLOSE: TIME_CLOSE,
            CONF_INVERTED: True,
        },
    )
    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert entry.version == 2
    assert entry.minor_version == 2
    assert entry.data[CONF_ADDRESS] == "AAEEEE"
    assert entry.options[CONF_INVERTED] is True


@pytest.mark.parametrize("version", [3, 4])
async def test_migrate_from_newer_version(
    hass: HomeAssistant, mock_xyscreens: MagicMock, version: int
) -> None:
    """Test an entry from a newer version isn't loaded."""
    entry = MockConfigEntry(domain=DOMAIN, version=version, minor_version=1)
    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.MIGRATION_ERROR
    mock_xyscreens.async_test_connection.assert_not_awaited()


async def test_migrate_entity_unique_id(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_xyscreens: MagicMock,
    entity_registry: er.EntityRegistry,
) -> None:
    """Test the cover's old unique ID is replaced by the config entry ID."""
    mock_config_entry.add_to_hass(hass)
    entity = entity_registry.async_get_or_create(
        COVER_DOMAIN, DOMAIN, "old-unique-id", config_entry=mock_config_entry
    )

    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    migrated = entity_registry.async_get(entity.entity_id)
    assert migrated is not None
    assert migrated.unique_id == mock_config_entry.entry_id

    # A reload finds the unique ID already migrated and leaves it alone.
    await hass.config_entries.async_reload(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    reloaded = entity_registry.async_get(entity.entity_id)
    assert reloaded is not None
    assert reloaded.unique_id == mock_config_entry.entry_id
