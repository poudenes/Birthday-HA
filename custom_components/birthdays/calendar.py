"""Calendar for the Birthdays integration."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .coordinator import BirthdaysConfigEntry, BirthdaysCoordinator
from .models import BirthdayInfo, birthday_in_year

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: BirthdaysConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the birthday calendar."""
    async_add_entities([BirthdaysCalendar(entry.runtime_data)])


def _calendar_event(info: BirthdayInfo, day: date) -> CalendarEvent:
    """Create an all-day calendar event for a birthday on a given day."""
    age = day.year - info.date_of_birth.year
    summary = f"\N{BIRTHDAY CAKE} {info.name} ({age})" if age > 0 else info.name
    return CalendarEvent(
        start=day,
        end=day + timedelta(days=1),
        summary=summary,
        description=f"{info.name}: {age}",
        uid=f"{info.subentry_id}_{day.year}",
    )


class BirthdaysCalendar(CoordinatorEntity[BirthdaysCoordinator], CalendarEntity):
    """A calendar with every birthday of a birthday list, every year."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_translation_key = "birthdays"

    def __init__(self, coordinator: BirthdaysCoordinator) -> None:
        """Initialize the calendar."""
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = entry.entry_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Birthdays",
            model="Birthday list",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def _birthdays(self) -> list[BirthdayInfo]:
        return list((self.coordinator.data or {}).values())

    @property
    def event(self) -> CalendarEvent | None:
        """Return the current or next upcoming birthday."""
        if not (birthdays := self._birthdays):
            return None
        upcoming = min(birthdays, key=lambda info: (info.days_until, info.name))
        return _calendar_event(upcoming, upcoming.next_birthday)

    async def async_get_events(
        self,
        hass: HomeAssistant,
        start_date: datetime,
        end_date: datetime,
    ) -> list[CalendarEvent]:
        """Return all birthdays within a datetime range."""
        first_year = dt_util.as_local(start_date).year
        last_year = dt_util.as_local(end_date).year

        events: list[CalendarEvent] = []
        for info in self._birthdays:
            for year in range(first_year, last_year + 1):
                if year < info.date_of_birth.year:
                    continue
                day = birthday_in_year(info.date_of_birth, year)
                event_start = dt_util.start_of_local_day(day)
                event_end = event_start + timedelta(days=1)
                if event_start < end_date and event_end > start_date:
                    events.append(_calendar_event(info, day))

        return sorted(events, key=lambda event: (event.start, event.summary))
