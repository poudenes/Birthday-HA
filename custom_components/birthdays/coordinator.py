"""Coordinator that recalculates all birthdays once a day."""

from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ICON, CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import TemplateError
from homeassistant.helpers.template import Template, is_template_string
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import (
    ATTR_AGE,
    ATTR_AGE_AT_NEXT_BIRTHDAY,
    ATTR_DATE_OF_BIRTH,
    ATTR_DAYS_UNTIL_BIRTHDAY,
    ATTR_NEXT_BIRTHDAY,
    CONF_ATTRIBUTES,
    CONF_DATE_OF_BIRTH,
    DOMAIN,
    EVENT_BIRTHDAY,
    SUBENTRY_TYPE_BIRTHDAY,
)
from .models import BirthdayInfo

_LOGGER = logging.getLogger(__name__)

type BirthdaysConfigEntry = ConfigEntry[BirthdaysCoordinator]


class BirthdaysCoordinator(DataUpdateCoordinator[dict[str, BirthdayInfo]]):
    """Calculate the state of every birthday in a config entry."""

    config_entry: BirthdaysConfigEntry

    def __init__(self, hass: HomeAssistant, entry: BirthdaysConfigEntry) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            # No polling: a refresh is scheduled at local midnight instead.
            update_interval=None,
        )

    async def _async_update_data(self) -> dict[str, BirthdayInfo]:
        """Recalculate all birthdays for today."""
        today = dt_util.now().date()
        global_attributes: dict[str, Any] = self.config_entry.options.get(
            CONF_ATTRIBUTES, {}
        )

        data: dict[str, BirthdayInfo] = {}
        for subentry_id, subentry in self.config_entry.subentries.items():
            if subentry.subentry_type != SUBENTRY_TYPE_BIRTHDAY:
                continue
            try:
                date_of_birth = date.fromisoformat(subentry.data[CONF_DATE_OF_BIRTH])
            except KeyError, TypeError, ValueError:
                _LOGGER.error(
                    "Birthday '%s' has an invalid date of birth and is skipped",
                    subentry.title,
                )
                continue

            info = BirthdayInfo.calculate(
                subentry_id=subentry_id,
                name=subentry.data.get(CONF_NAME, subentry.title),
                date_of_birth=date_of_birth,
                icon=subentry.data.get(CONF_ICON) or None,
                today=today,
            )
            # Entity specific attributes override global attributes.
            attributes = {
                **global_attributes,
                **subentry.data.get(CONF_ATTRIBUTES, {}),
            }
            data[subentry_id] = replace(
                info, attributes=self._render_attributes(info, attributes)
            )
        return data

    def _render_attributes(
        self, info: BirthdayInfo, attributes: dict[str, Any]
    ) -> dict[str, Any]:
        """Render custom attributes, evaluating templates with `this`."""
        this = {
            "name": info.name,
            "unique_id": info.subentry_id,
            "state": info.days_until,
            "icon": info.icon,
            ATTR_DATE_OF_BIRTH: info.date_of_birth.isoformat(),
            ATTR_DAYS_UNTIL_BIRTHDAY: info.days_until,
            ATTR_AGE: info.age,
            ATTR_AGE_AT_NEXT_BIRTHDAY: info.age_at_next_birthday,
            ATTR_NEXT_BIRTHDAY: info.next_birthday.isoformat(),
        }
        rendered: dict[str, Any] = {}
        for key, value in attributes.items():
            if isinstance(value, str) and is_template_string(value):
                try:
                    rendered[key] = Template(value, self.hass).async_render(
                        {"this": this}
                    )
                except TemplateError as err:
                    _LOGGER.warning(
                        "Could not render attribute '%s' of birthday '%s': %s",
                        key,
                        info.name,
                        err,
                    )
                    rendered[key] = None
            else:
                rendered[key] = value
        return rendered

    async def async_handle_midnight(self, _now: datetime) -> None:
        """Recalculate at midnight and fire an event for today's birthdays."""
        await self.async_refresh()
        for info in (self.data or {}).values():
            if info.is_today:
                self.hass.bus.async_fire(
                    EVENT_BIRTHDAY,
                    {
                        "name": info.name,
                        ATTR_AGE: info.age,
                        ATTR_DATE_OF_BIRTH: info.date_of_birth.isoformat(),
                        "config_entry_id": self.config_entry.entry_id,
                        "subentry_id": info.subentry_id,
                    },
                )
