"""Tests for the XY Screens cover entity."""

from datetime import timedelta
import logging
from typing import Any
from unittest.mock import MagicMock

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant.common import (
    MockConfigEntry,
    async_fire_time_changed,
    mock_restore_cache,
)
from xyscreens import XYScreensConnectionError, XYScreensState

from custom_components.xyscreens.const import DOMAIN
from homeassistant.components.cover import (
    ATTR_CURRENT_POSITION,
    ATTR_POSITION,
    DOMAIN as COVER_DOMAIN,
    SERVICE_CLOSE_COVER,
    SERVICE_OPEN_COVER,
    SERVICE_SET_COVER_POSITION,
    SERVICE_STOP_COVER,
    CoverState,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import ATTR_ENTITY_ID, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant, State
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component

ENTITY_ID = "cover.projector_screen"


@pytest.fixture
def entity_id(
    init_integration: MockConfigEntry, entity_registry: er.EntityRegistry
) -> str:
    """Return the entity ID of the cover."""
    entity_id = entity_registry.async_get_entity_id(
        COVER_DOMAIN, DOMAIN, init_integration.entry_id
    )
    assert entity_id is not None
    return entity_id


async def _call(
    hass: HomeAssistant,
    service: str,
    entity_id: str,
    data: dict[str, Any] | None = None,
) -> None:
    """Call a cover action."""
    await hass.services.async_call(
        COVER_DOMAIN,
        service,
        {ATTR_ENTITY_ID: entity_id, **(data or {})},
        blocking=True,
    )


async def _update(hass: HomeAssistant, entity_id: str) -> None:
    """Ask the cover to update its state."""
    await async_setup_component(hass, "homeassistant", {})
    await hass.services.async_call(
        "homeassistant",
        "update_entity",
        {ATTR_ENTITY_ID: entity_id},
        blocking=True,
    )


async def _tick(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, seconds: float
) -> None:
    """Move time forward and run what became due."""
    freezer.tick(timedelta(seconds=seconds))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def test_initial_state(hass: HomeAssistant, entity_id: str) -> None:
    """Test the cover is open, with an unknown position, before any update."""
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == CoverState.OPEN
    assert ATTR_CURRENT_POSITION not in state.attributes


@pytest.mark.parametrize(
    ("inverted", "service", "called", "not_called"),
    [
        (False, SERVICE_OPEN_COVER, "async_up", "async_down"),
        (False, SERVICE_CLOSE_COVER, "async_down", "async_up"),
        (True, SERVICE_OPEN_COVER, "async_down", "async_up"),
        (True, SERVICE_CLOSE_COVER, "async_up", "async_down"),
    ],
)
async def test_open_close(
    hass: HomeAssistant,
    mock_xyscreens: MagicMock,
    entity_id: str,
    service: str,
    called: str,
    not_called: str,
) -> None:
    """Test opening and closing moves the screen, and inverting swaps them."""
    await _call(hass, service, entity_id)

    getattr(mock_xyscreens, called).assert_awaited_once_with()
    getattr(mock_xyscreens, not_called).assert_not_awaited()


async def test_stop(
    hass: HomeAssistant, mock_xyscreens: MagicMock, entity_id: str
) -> None:
    """Test stopping the screen updates the state straight away."""
    mock_xyscreens.update_status.return_value = (XYScreensState.STOPPED, 40.0)

    await _call(hass, SERVICE_STOP_COVER, entity_id)
    await hass.async_block_till_done()

    mock_xyscreens.async_stop.assert_awaited_once_with()
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == CoverState.OPEN
    assert state.attributes[ATTR_CURRENT_POSITION] == 60


@pytest.mark.parametrize(("inverted", "library_position"), [(False, 60), (True, 40)])
async def test_set_position(
    hass: HomeAssistant,
    mock_xyscreens: MagicMock,
    entity_id: str,
    library_position: int,
) -> None:
    """Test setting the position, which the library counts from the top."""
    await _call(hass, SERVICE_SET_COVER_POSITION, entity_id, {ATTR_POSITION: 40})

    mock_xyscreens.async_set_position.assert_awaited_once_with(library_position)


async def test_set_current_position(
    hass: HomeAssistant, mock_xyscreens: MagicMock, entity_id: str
) -> None:
    """Test setting the position the screen is already at doesn't move it."""
    await _update(hass, entity_id)

    await _call(hass, SERVICE_SET_COVER_POSITION, entity_id, {ATTR_POSITION: 100})

    mock_xyscreens.async_set_position.assert_not_awaited()


async def test_set_position_while_moving(
    hass: HomeAssistant, mock_xyscreens: MagicMock, entity_id: str
) -> None:
    """Test setting the position a moving screen passes still stops it there."""
    mock_xyscreens.update_status.return_value = (XYScreensState.DOWNWARD, 40.0)
    await _update(hass, entity_id)
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.attributes[ATTR_CURRENT_POSITION] == 60

    await _call(hass, SERVICE_SET_COVER_POSITION, entity_id, {ATTR_POSITION: 60})

    mock_xyscreens.async_set_position.assert_awaited_once_with(40)


@pytest.mark.parametrize(
    ("inverted", "screen_state", "library_position", "expected_state", "position"),
    [
        (False, XYScreensState.UP, 0.0, CoverState.OPEN, 100),
        (False, XYScreensState.UPWARD, 40.0, CoverState.OPENING, 60),
        (False, XYScreensState.STOPPED, 40.0, CoverState.OPEN, 60),
        (False, XYScreensState.DOWNWARD, 40.0, CoverState.CLOSING, 60),
        (False, XYScreensState.DOWN, 100.0, CoverState.CLOSED, 0),
        (True, XYScreensState.UP, 0.0, CoverState.CLOSED, 0),
        (True, XYScreensState.UPWARD, 40.0, CoverState.CLOSING, 40),
        (True, XYScreensState.STOPPED, 40.0, CoverState.OPEN, 40),
        (True, XYScreensState.DOWNWARD, 40.0, CoverState.OPENING, 40),
        (True, XYScreensState.DOWN, 100.0, CoverState.OPEN, 100),
    ],
)
async def test_state(
    hass: HomeAssistant,
    mock_xyscreens: MagicMock,
    entity_id: str,
    screen_state: XYScreensState,
    library_position: float,
    expected_state: CoverState,
    position: int,
) -> None:
    """Test the cover state and position for each screen state."""
    mock_xyscreens.update_status.return_value = (screen_state, library_position)

    await _update(hass, entity_id)

    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == expected_state
    assert state.attributes[ATTR_CURRENT_POSITION] == position


async def test_updater_stops_when_idle(
    hass: HomeAssistant,
    mock_xyscreens: MagicMock,
    entity_id: str,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Test the state updates every second while moving, and stops after."""
    mock_xyscreens.update_status.return_value = (XYScreensState.DOWNWARD, 50.0)
    await _call(hass, SERVICE_CLOSE_COVER, entity_id)

    await _tick(hass, freezer, 1)
    assert mock_xyscreens.update_status.call_count == 1
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == CoverState.CLOSING

    await _tick(hass, freezer, 1)
    assert mock_xyscreens.update_status.call_count == 2

    mock_xyscreens.update_status.return_value = (XYScreensState.DOWN, 100.0)
    await _tick(hass, freezer, 1)
    assert mock_xyscreens.update_status.call_count == 3
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == CoverState.CLOSED

    await _tick(hass, freezer, 5)
    assert mock_xyscreens.update_status.call_count == 3


async def test_updater_stops_on_unload(
    hass: HomeAssistant,
    init_integration: MockConfigEntry,
    mock_xyscreens: MagicMock,
    entity_id: str,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Test removing the cover stops its updater."""
    mock_xyscreens.update_status.return_value = (XYScreensState.DOWNWARD, 50.0)
    await _call(hass, SERVICE_CLOSE_COVER, entity_id)

    await hass.config_entries.async_unload(init_integration.entry_id)
    await hass.async_block_till_done()
    assert init_integration.state is ConfigEntryState.NOT_LOADED

    await _tick(hass, freezer, 5)
    mock_xyscreens.update_status.assert_not_called()


async def test_unavailable(
    hass: HomeAssistant,
    mock_xyscreens: MagicMock,
    entity_id: str,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Test a connection error makes the cover unavailable until it reconnects."""
    caplog.set_level(logging.INFO)
    mock_xyscreens.async_test_connection.reset_mock()
    mock_xyscreens.update_status.return_value = (XYScreensState.DOWNWARD, 50.0)

    # Lowering starts the updater at once a second.
    await _call(hass, SERVICE_CLOSE_COVER, entity_id)

    error = XYScreensConnectionError()
    error.__cause__ = OSError("Port not found")
    mock_xyscreens.async_stop.side_effect = error
    mock_xyscreens.async_test_connection.return_value = False

    with pytest.raises(HomeAssistantError) as exc_info:
        await _call(hass, SERVICE_STOP_COVER, entity_id)

    assert exc_info.value.translation_key == "connection_error"
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == STATE_UNAVAILABLE
    assert f"{entity_id} is unavailable: Port not found" in caplog.text

    # The updater now tests the connection every 5 seconds instead of every
    # second.
    await _tick(hass, freezer, 1)
    mock_xyscreens.async_test_connection.assert_not_awaited()
    await _tick(hass, freezer, 4)
    mock_xyscreens.async_test_connection.assert_awaited_once_with()
    await _tick(hass, freezer, 5)
    assert mock_xyscreens.async_test_connection.await_count == 2
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == STATE_UNAVAILABLE
    mock_xyscreens.update_status.assert_not_called()
    assert caplog.text.count("is unavailable") == 1

    mock_xyscreens.async_test_connection.return_value = True
    await _tick(hass, freezer, 5)

    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == CoverState.CLOSING
    assert f"{entity_id} is back online" in caplog.text


@pytest.mark.parametrize(
    ("inverted", "attributes", "library_position", "expected_state"),
    [
        (False, {ATTR_CURRENT_POSITION: 0}, 100, CoverState.CLOSED),
        (False, {ATTR_CURRENT_POSITION: 60}, 40, CoverState.OPEN),
        (True, {ATTR_CURRENT_POSITION: 30}, 30, CoverState.OPEN),
        (False, {}, None, CoverState.OPEN),
    ],
)
async def test_restore_position(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_xyscreens: MagicMock,
    entity_registry: er.EntityRegistry,
    attributes: dict[str, Any],
    library_position: int | None,
    expected_state: CoverState,
) -> None:
    """Test the position is restored after a restart."""
    mock_config_entry.add_to_hass(hass)
    entity_registry.async_get_or_create(
        COVER_DOMAIN,
        DOMAIN,
        mock_config_entry.entry_id,
        config_entry=mock_config_entry,
        suggested_object_id="projector_screen",
    )
    mock_restore_cache(hass, [State(ENTITY_ID, CoverState.OPEN, attributes)])

    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    if library_position is None:
        mock_xyscreens.restore_position.assert_not_called()
    else:
        mock_xyscreens.restore_position.assert_called_once_with(library_position)
    state = hass.states.get(ENTITY_ID)
    assert state is not None
    assert state.state == expected_state
    assert state.attributes.get(ATTR_CURRENT_POSITION) == attributes.get(
        ATTR_CURRENT_POSITION
    )


async def test_entity_id_change(
    hass: HomeAssistant,
    mock_xyscreens: MagicMock,
    entity_id: str,
    entity_registry: er.EntityRegistry,
) -> None:
    """Test the cover keeps working after its entity ID changes."""
    entity_registry.async_update_entity(
        entity_id, new_entity_id="cover.home_cinema_screen"
    )
    await hass.async_block_till_done()

    assert hass.states.get(entity_id) is None
    assert hass.states.get("cover.home_cinema_screen") is not None

    await _call(hass, SERVICE_OPEN_COVER, "cover.home_cinema_screen")
    mock_xyscreens.async_up.assert_awaited_once_with()
