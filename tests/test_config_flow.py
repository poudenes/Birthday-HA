"""Tests for the Birthdays config flow."""

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.birthdays.const import (
    CONF_ATTRIBUTES,
    CONF_DATE_OF_BIRTH,
    DOMAIN,
    SUBENTRY_TYPE_BIRTHDAY,
)
from homeassistant import config_entries
from homeassistant.const import CONF_ICON, CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType


async def test_user_flow(hass: HomeAssistant) -> None:
    """A birthday list can be created."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_NAME: "Family"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Family"
    assert result["options"] == {CONF_ATTRIBUTES: {}}


async def test_user_flow_duplicate(hass: HomeAssistant) -> None:
    """The same list name cannot be added twice."""
    MockConfigEntry(domain=DOMAIN, title="Family", unique_id="family").add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_NAME: "Family"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_add_and_reconfigure_birthday(hass: HomeAssistant) -> None:
    """A birthday can be added and edited as a subentry."""
    entry = MockConfigEntry(
        domain=DOMAIN, title="Family", unique_id="family", options={}
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_TYPE_BIRTHDAY),
        context={"source": config_entries.SOURCE_USER},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    # The balloon icon is suggested for new birthdays.
    icon_key = next(k for k in result["data_schema"].schema if k == CONF_ICON)
    assert icon_key.description == {"suggested_value": "mdi:balloon"}

    # Invalid input shows errors.
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {CONF_NAME: " ", CONF_DATE_OF_BIRTH: "2999-01-01"},
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {
        CONF_NAME: "invalid_name",
        CONF_DATE_OF_BIRTH: "date_in_future",
    }

    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {
            CONF_NAME: "Frodo Baggins",
            CONF_DATE_OF_BIRTH: "22-09-1921",
            CONF_ICON: "mdi:ring",
            CONF_ATTRIBUTES: {"home": "Bag End"},
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    subentry = next(iter(entry.subentries.values()))
    assert subentry.title == "Frodo Baggins"
    assert subentry.data == {
        CONF_NAME: "Frodo Baggins",
        CONF_DATE_OF_BIRTH: "1921-09-22",
        CONF_ICON: "mdi:ring",
        CONF_ATTRIBUTES: {"home": "Bag End"},
    }
    assert hass.states.get("sensor.frodo_baggins") is not None

    result = await entry.start_subentry_reconfigure_flow(hass, subentry.subentry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reconfigure"

    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {CONF_NAME: "Frodo", CONF_DATE_OF_BIRTH: "1921-09-22"},
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()

    subentry = entry.subentries[subentry.subentry_id]
    assert subentry.title == "Frodo"
    assert CONF_ICON not in subentry.data


async def test_options_flow(hass: HomeAssistant) -> None:
    """Global attributes can be edited and are validated."""
    entry = MockConfigEntry(
        domain=DOMAIN, title="Family", unique_id="family", options={}
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_ATTRIBUTES: {"nested": {"no": "dicts"}}}
    )
    assert result["errors"] == {CONF_ATTRIBUTES: "invalid_attributes"}

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_ATTRIBUTES: {"group": "family"}}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {CONF_ATTRIBUTES: {"group": "family"}}
