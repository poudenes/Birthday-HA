"""Sensors for the Birthdays integration."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import (
    ATTR_AGE_AT_NEXT_BIRTHDAY,
    ATTR_DATE_OF_BIRTH,
    ATTR_NEXT_BIRTHDAY,
    SUBENTRY_TYPE_BIRTHDAY,
)
from .coordinator import BirthdaysConfigEntry, BirthdaysCoordinator
from .entity import BirthdayEntity
from .models import BirthdayInfo

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class BirthdaySensorEntityDescription(SensorEntityDescription):
    """Describes a birthday sensor."""

    value_fn: Callable[[BirthdayInfo], int | date]
    main_entity: bool = False


SENSORS: tuple[BirthdaySensorEntityDescription, ...] = (
    # The main entity of the device: named after the person, e.g.
    # sensor.frodo_baggins, with the number of days until the next birthday.
    BirthdaySensorEntityDescription(
        key="days_until",
        translation_key="days_until",
        value_fn=lambda info: info.days_until,
        main_entity=True,
    ),
    BirthdaySensorEntityDescription(
        key="age",
        translation_key="age",
        value_fn=lambda info: info.age,
    ),
    BirthdaySensorEntityDescription(
        key="next_birthday",
        translation_key="next_birthday",
        device_class=SensorDeviceClass.DATE,
        value_fn=lambda info: info.next_birthday,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BirthdaysConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the birthday sensors."""
    coordinator = entry.runtime_data
    for subentry_id, subentry in entry.subentries.items():
        if subentry.subentry_type != SUBENTRY_TYPE_BIRTHDAY:
            continue
        async_add_entities(
            (
                BirthdaySensor(coordinator, subentry, description)
                for description in SENSORS
            ),
            config_subentry_id=subentry_id,
        )


class BirthdaySensor(BirthdayEntity, SensorEntity):
    """A sensor with information about one birthday."""

    entity_description: BirthdaySensorEntityDescription

    def __init__(
        self,
        coordinator: BirthdaysCoordinator,
        subentry: ConfigSubentry,
        description: BirthdaySensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, subentry, description.key)
        self.entity_description = description
        if description.main_entity:
            # Use the device (person) name as the entity name.
            self._attr_name = None

    @property
    def native_value(self) -> int | date | None:
        """Return the state of the sensor."""
        if (info := self.birthday) is None:
            return None
        return self.entity_description.value_fn(info)

    @property
    def icon(self) -> str | None:
        """Return a custom icon for the main sensor, if one is configured."""
        if self.entity_description.main_entity and (info := self.birthday):
            return info.icon
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return birthday details and custom attributes on the main sensor."""
        if not self.entity_description.main_entity or (info := self.birthday) is None:
            return None
        return {
            ATTR_DATE_OF_BIRTH: info.date_of_birth.isoformat(),
            ATTR_AGE_AT_NEXT_BIRTHDAY: info.age_at_next_birthday,
            ATTR_NEXT_BIRTHDAY: info.next_birthday.isoformat(),
            **info.attributes,
        }
