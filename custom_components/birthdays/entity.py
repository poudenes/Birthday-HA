"""Base entity for the Birthdays integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigSubentry
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import BirthdaysCoordinator
from .models import BirthdayInfo


class BirthdayEntity(CoordinatorEntity[BirthdaysCoordinator]):
    """An entity that belongs to one person (one config subentry)."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: BirthdaysCoordinator, subentry: ConfigSubentry, key: str
    ) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        self._subentry_id = subentry.subentry_id
        self._attr_unique_id = f"{subentry.subentry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, subentry.subentry_id)},
            name=subentry.title,
            manufacturer="Birthdays",
            model="Birthday",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def birthday(self) -> BirthdayInfo | None:
        """Return the calculated birthday info for this person."""
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get(self._subentry_id)

    @property
    def available(self) -> bool:
        """Return if the entity is available."""
        return super().available and self.birthday is not None
