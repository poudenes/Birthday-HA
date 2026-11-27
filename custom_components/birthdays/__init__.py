"""The Birthdays integration.

Track birthdays of family and friends: days until the next birthday,
current age, a "birthday today" binary sensor, a calendar and a
`birthday` event on the event bus.
"""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import SOURCE_IMPORT
from homeassistant.const import CONF_ICON, CONF_NAME, CONF_UNIQUE_ID, Platform
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import config_validation as cv, issue_registry as ir
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.typing import ConfigType

from .const import (
    CONF_ATTRIBUTES,
    CONF_BIRTHDAYS,
    CONF_DATE_OF_BIRTH,
    CONF_GLOBAL_CONFIG,
    DEFAULT_NAME,
    DOMAIN,
)
from .coordinator import BirthdaysConfigEntry, BirthdaysCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.CALENDAR,
    Platform.SENSOR,
]

# ---------------------------------------------------------------------------
# Legacy YAML configuration. It is only used to import an existing
# configuration (compatible with Miicroo/ha-birthdays) into the UI once.
# ---------------------------------------------------------------------------
_ATTRIBUTES_SCHEMA = vol.Schema({cv.string: cv.string})

_BIRTHDAY_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_UNIQUE_ID): cv.string,
        vol.Required(CONF_NAME): cv.string,
        vol.Required(CONF_DATE_OF_BIRTH): cv.date,
        vol.Optional(CONF_ICON): cv.icon,
        vol.Optional(CONF_ATTRIBUTES, default={}): _ATTRIBUTES_SCHEMA,
    }
)

_LIST_SCHEMA = vol.All(cv.ensure_list, [_BIRTHDAY_SCHEMA])

_DICT_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_BIRTHDAYS): _LIST_SCHEMA,
        vol.Optional(CONF_GLOBAL_CONFIG, default={}): vol.Schema(
            {vol.Optional(CONF_ATTRIBUTES, default={}): _ATTRIBUTES_SCHEMA}
        ),
    }
)

CONFIG_SCHEMA = vol.Schema(
    {DOMAIN: vol.Any(_DICT_SCHEMA, _LIST_SCHEMA)}, extra=vol.ALLOW_EXTRA
)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Import a legacy YAML configuration, if present."""
    if DOMAIN in config:
        hass.async_create_task(_async_import_yaml(hass, config[DOMAIN]))
    return True


async def _async_import_yaml(hass: HomeAssistant, conf: Any) -> None:
    """Start an import flow for the YAML configuration and raise a repair."""
    if isinstance(conf, dict):
        birthdays = conf[CONF_BIRTHDAYS]
        global_attributes = conf[CONF_GLOBAL_CONFIG].get(CONF_ATTRIBUTES, {})
    else:
        birthdays = conf
        global_attributes = {}

    import_data = {
        CONF_ATTRIBUTES: dict(global_attributes),
        CONF_BIRTHDAYS: [
            {
                CONF_NAME: birthday[CONF_NAME],
                CONF_DATE_OF_BIRTH: birthday[CONF_DATE_OF_BIRTH].isoformat(),
                CONF_ICON: birthday.get(CONF_ICON),
                CONF_ATTRIBUTES: dict(birthday.get(CONF_ATTRIBUTES, {})),
                CONF_UNIQUE_ID: birthday.get(CONF_UNIQUE_ID),
            }
            for birthday in birthdays
        ],
    }

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_IMPORT}, data=import_data
    )

    if result["type"] is FlowResultType.CREATE_ENTRY or (
        result["type"] is FlowResultType.ABORT
        and result.get("reason") == "already_configured"
    ):
        ir.async_create_issue(
            hass,
            DOMAIN,
            "deprecated_yaml",
            is_fixable=False,
            is_persistent=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="deprecated_yaml",
            translation_placeholders={"title": DEFAULT_NAME},
        )
    else:
        _LOGGER.error("Importing the YAML configuration failed: %s", result)
        ir.async_create_issue(
            hass,
            DOMAIN,
            "import_failed",
            is_fixable=False,
            is_persistent=False,
            severity=ir.IssueSeverity.ERROR,
            translation_key="import_failed",
        )


async def async_setup_entry(hass: HomeAssistant, entry: BirthdaysConfigEntry) -> bool:
    """Set up Birthdays from a config entry."""
    coordinator = BirthdaysCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    # Recalculate every day at local midnight.
    entry.async_on_unload(
        async_track_time_change(
            hass, coordinator.async_handle_midnight, hour=0, minute=0, second=0
        )
    )

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Reload when options change or birthdays (subentries) are added,
    # edited or removed.
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: BirthdaysConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_update_listener(
    hass: HomeAssistant, entry: BirthdaysConfigEntry
) -> None:
    """Reload the config entry after a change."""
    hass.config_entries.async_schedule_reload(entry.entry_id)
