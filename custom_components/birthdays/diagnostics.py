"""Diagnostics support for the Birthdays integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant

from .const import CONF_ATTRIBUTES, CONF_DATE_OF_BIRTH
from .coordinator import BirthdaysConfigEntry

# Names, dates of birth and custom attributes are personal data.
TO_REDACT = {CONF_NAME, CONF_DATE_OF_BIRTH, CONF_ATTRIBUTES}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: BirthdaysConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator = entry.runtime_data
    return {
        "entry": {
            "version": entry.version,
            "minor_version": entry.minor_version,
            "options": async_redact_data(entry.options, TO_REDACT),
        },
        "subentries": [
            {
                "subentry_id": subentry.subentry_id,
                "subentry_type": subentry.subentry_type,
                "data": async_redact_data(dict(subentry.data), TO_REDACT),
            }
            for subentry in entry.subentries.values()
        ],
        "birthdays": [
            {
                "subentry_id": info.subentry_id,
                "days_until": info.days_until,
                "has_custom_icon": info.icon is not None,
                "attribute_count": len(info.attributes),
            }
            for info in (coordinator.data or {}).values()
        ],
        "last_update_success": coordinator.last_update_success,
    }
