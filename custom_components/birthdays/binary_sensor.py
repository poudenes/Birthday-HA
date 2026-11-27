"""Binary sensors for the Birthdays integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import ATTR_AGE, SUBENTRY_TYPE_BIRTHDAY
from .coordinator import BirthdaysConfigEntry
from .entity import BirthdayEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BirthdaysConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the "birthday today" binary sensors."""
    coordinator = entry.runtime_data
    for subentry_id, subentry in entry.subentries.items():
        if subentry.subentry_type != SUBENTRY_TYPE_BIRTHDAY:
            continue
        async_add_entities(
            [BirthdayTodayBinarySensor(coordinator, subentry, "birthday_today")],
            config_subentry_id=subentry_id,
        )


class BirthdayTodayBinarySensor(BirthdayEntity, BinarySensorEntity):
    """On when it is the person's birthday today."""

    @property
    def is_on(self) -> bool | None:
        """Return True if the birthday is today."""
        if (info := self.birthday) is None:
            return None
        return info.is_today

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return the age the person turns (or turned) on this birthday."""
        if (info := self.birthday) is None:
            return None
        return {ATTR_AGE: info.age_at_next_birthday}
