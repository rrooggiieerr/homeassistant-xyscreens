"""Fixtures for the XY Screens integration tests."""

from collections.abc import AsyncGenerator, Generator
from unittest.mock import MagicMock, create_autospec, patch

import pytest
from pytest_homeassistant.common import MockConfigEntry
from xyscreens import XYScreens, XYScreensState

from custom_components.xyscreens.const import (
    CONF_ADDRESS_XYSCREENS,
    CONF_DEVICE_TYPE,
    CONF_DEVICE_TYPE_PROJECTOR_SCREEN,
    CONF_INVERTED,
    CONF_SERIAL_PORT,
    CONF_TIME_CLOSE,
    CONF_TIME_OPEN,
    DOMAIN,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import HomeAssistant

SERIAL_PORT = "/dev/ttyUSB0"
TIME_OPEN = 20
TIME_CLOSE = 25


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Enable custom integrations in every test."""


@pytest.fixture(autouse=True)
def mock_usb(hass: HomeAssistant) -> None:
    """Mark the usb dependency as set up.

    The usb integration needs aiousbwatcher, which isn't installed with the test
    requirements, and the tests don't need USB discovery.
    """
    hass.config.components.add("usb")


@pytest.fixture
def mock_xyscreens_class() -> Generator[MagicMock]:
    """Patch the XYScreens client class where the integration creates clients."""
    mock_class = create_autospec(XYScreens)
    screen = mock_class.return_value
    screen.async_test_connection.return_value = True
    screen.update_status.return_value = (XYScreensState.UP, 0.0)
    with (
        patch("custom_components.xyscreens.XYScreens", mock_class),
        patch("custom_components.xyscreens.config_flow.XYScreens", mock_class),
    ):
        yield mock_class


@pytest.fixture
def mock_xyscreens(mock_xyscreens_class: MagicMock) -> MagicMock:
    """Return the mocked XYScreens client."""
    return mock_xyscreens_class.return_value


@pytest.fixture
def inverted() -> bool:
    """Return whether the cover behavior is inverted.

    Parametrize this fixture to test the inverted behavior.
    """
    return False


@pytest.fixture
def mock_config_entry(inverted: bool) -> MockConfigEntry:
    """Return a config entry for a projector screen."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Projector screen AAEEEE",
        version=2,
        minor_version=2,
        data={
            CONF_SERIAL_PORT: SERIAL_PORT,
            CONF_ADDRESS: CONF_ADDRESS_XYSCREENS,
            CONF_DEVICE_TYPE: CONF_DEVICE_TYPE_PROJECTOR_SCREEN,
        },
        options={
            CONF_TIME_OPEN: TIME_OPEN,
            CONF_TIME_CLOSE: TIME_CLOSE,
            CONF_INVERTED: inverted,
        },
    )


@pytest.fixture
async def init_integration(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, mock_xyscreens: MagicMock
) -> AsyncGenerator[MockConfigEntry]:
    """Set up the integration, and unload it again after the test.

    Unloading removes the cover entity, which stops its updater, so no timer
    keeps running after the test.
    """
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert mock_config_entry.state is ConfigEntryState.LOADED

    yield mock_config_entry

    if mock_config_entry.state is ConfigEntryState.LOADED:
        await hass.config_entries.async_unload(mock_config_entry.entry_id)
        await hass.async_block_till_done()
