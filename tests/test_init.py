"""Tests for setting up the Birthdays integration and its entities."""

from datetime import datetime

from freezegun.api import FrozenDateTimeFactory
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_fire_time_changed,
)

from custom_components.birthdays.const import (
    CONF_ATTRIBUTES,
    CONF_DATE_OF_BIRTH,
    DOMAIN,
    EVENT_BIRTHDAY,
    SUBENTRY_TYPE_BIRTHDAY,
)
from homeassistant.config_entries import ConfigEntryState, ConfigSubentryData
from homeassistant.const import CONF_NAME, STATE_OFF, STATE_ON
from homeassistant.core import Event, HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util


def _birthday(name: str, dob: str, **extra) -> ConfigSubentryData:
    return ConfigSubentryData(
        data={CONF_NAME: name, CONF_DATE_OF_BIRTH: dob, **extra},
        subentry_type=SUBENTRY_TYPE_BIRTHDAY,
        title=name,
        unique_id=None,
    )


@pytest.fixture
async def entry(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> MockConfigEntry:
    """Set up a birthday list with two people on 12 September 2026."""
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    freezer.move_to(
        datetime(2026, 9, 12, 10, 0, tzinfo=dt_util.get_time_zone("Europe/Amsterdam"))
    )
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Family",
        unique_id="family",
        options={
            CONF_ATTRIBUTES: {
                "group": "hobbits",
                "turns": "{{ this.age_at_next_birthday }}",
            }
        },
        subentries_data=[
            _birthday(
                "Frodo Baggins",
                "1921-09-22",
                icon="mdi:ring",
                attributes={"group": "fellowship"},
            ),
            _birthday("Sam Gamgee", "1980-09-12"),
        ],
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_setup_and_unload(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """The entry sets up and unloads."""
    assert entry.state is ConfigEntryState.LOADED
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_entities(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Sensors and binary sensors show the right values."""
    frodo = hass.states.get("sensor.frodo_baggins")
    assert frodo.state == "10"
    assert frodo.attributes["icon"] == "mdi:ring"
    assert frodo.attributes["date_of_birth"] == "1921-09-22"
    assert frodo.attributes["age_at_next_birthday"] == 105
    assert frodo.attributes["next_birthday"] == "2026-09-22"
    # Entity attributes override global attributes; templates are rendered.
    assert frodo.attributes["group"] == "fellowship"
    assert frodo.attributes["turns"] == 105

    assert hass.states.get("sensor.frodo_baggins_age").state == "104"
    assert hass.states.get("sensor.frodo_baggins_next_birthday").state == "2026-09-22"
    assert (
        hass.states.get("binary_sensor.frodo_baggins_birthday_today").state == STATE_OFF
    )

    assert hass.states.get("sensor.sam_gamgee").state == "0"
    assert hass.states.get("sensor.sam_gamgee").attributes["group"] == "hobbits"
    assert hass.states.get("sensor.sam_gamgee_age").state == "46"
    assert hass.states.get("binary_sensor.sam_gamgee_birthday_today").state == STATE_ON


async def test_midnight_update_and_event(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    """At midnight the states update and a birthday event is fired."""
    events: list[Event] = async_capture_events(hass, EVENT_BIRTHDAY)

    # Midnight on 22 September: Frodo's birthday.
    freezer.move_to(
        datetime(2026, 9, 22, 0, 0, 0, tzinfo=dt_util.get_time_zone("Europe/Amsterdam"))
    )
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert hass.states.get("sensor.frodo_baggins").state == "0"
    assert (
        hass.states.get("binary_sensor.frodo_baggins_birthday_today").state == STATE_ON
    )
    assert hass.states.get("sensor.sam_gamgee").state == "355"

    frodo_events = [e for e in events if e.data["name"] == "Frodo Baggins"]
    assert len(frodo_events) == 1
    assert frodo_events[0].data["age"] == 105


async def test_calendar(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """The calendar shows the next birthday and returns events in a range."""
    state = hass.states.get("calendar.family")
    assert state.state == STATE_ON  # Sam's birthday is today (all-day event)
    assert state.attributes["message"] == "\N{BIRTHDAY CAKE} Sam Gamgee (46)"

    result = await hass.services.async_call(
        "calendar",
        "get_events",
        {
            "entity_id": "calendar.family",
            "start_date_time": "2026-09-01T00:00:00+02:00",
            "end_date_time": "2027-09-30T00:00:00+02:00",
        },
        blocking=True,
        return_response=True,
    )
    summaries = [event["summary"] for event in result["calendar.family"]["events"]]
    assert summaries == [
        "\N{BIRTHDAY CAKE} Sam Gamgee (46)",
        "\N{BIRTHDAY CAKE} Frodo Baggins (105)",
        "\N{BIRTHDAY CAKE} Sam Gamgee (47)",
        "\N{BIRTHDAY CAKE} Frodo Baggins (106)",
    ]


async def test_yaml_import(
    hass: HomeAssistant, issue_registry: ir.IssueRegistry
) -> None:
    """A legacy YAML configuration is imported into a config entry."""
    assert await async_setup_component(
        hass,
        DOMAIN,
        {
            DOMAIN: {
                "config": {"attributes": {"source": "yaml"}},
                "birthdays": [
                    {"name": "Frodo Baggins", "date_of_birth": "1921-09-22"},
                    {
                        "unique_id": "bilbo",
                        "name": "Bilbo Baggins",
                        "date_of_birth": "1890-09-22",
                        "icon": "mdi:ring",
                        "attributes": {"home": "Bag End"},
                    },
                ],
            }
        },
    )
    await hass.async_block_till_done()

    entries = hass.config_entries.async_entries(DOMAIN)
    assert len(entries) == 1
    entry = entries[0]
    assert entry.options == {CONF_ATTRIBUTES: {"source": "yaml"}}
    titles = sorted(subentry.title for subentry in entry.subentries.values())
    assert titles == ["Bilbo Baggins", "Frodo Baggins"]
    assert hass.states.get("sensor.bilbo_baggins").attributes["home"] == "Bag End"
    assert issue_registry.async_get_issue(DOMAIN, "deprecated_yaml") is not None


async def test_yaml_import_legacy_list(hass: HomeAssistant) -> None:
    """The oldest YAML format (a plain list) is imported too."""
    assert await async_setup_component(
        hass,
        DOMAIN,
        {
            DOMAIN: [
                {"name": "Elvis", "date_of_birth": "1935-01-08", "icon": "mdi:music"}
            ]
        },
    )
    await hass.async_block_till_done()
    assert hass.states.get("sensor.elvis").attributes["icon"] == "mdi:music"
