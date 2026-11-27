"""Config flow for the Birthdays integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryData,
    ConfigSubentryFlow,
    OptionsFlow,
    SubentryFlowResult,
)
from homeassistant.const import CONF_ICON, CONF_NAME, CONF_UNIQUE_ID
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    IconSelector,
    ObjectSelector,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
from homeassistant.util import dt as dt_util, slugify

from .const import (
    CONF_ATTRIBUTES,
    CONF_BIRTHDAYS,
    CONF_DATE_OF_BIRTH,
    DEFAULT_NAME,
    DOMAIN,
    SUBENTRY_TYPE_BIRTHDAY,
    YAML_IMPORT_UNIQUE_ID,
)
from .models import parse_date

DEFAULT_ICON = "mdi:balloon"

BIRTHDAY_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_NAME): TextSelector(),
        # A typed date: much faster than a date picker for dates decades ago.
        vol.Required(CONF_DATE_OF_BIRTH): TextSelector(
            TextSelectorConfig(type=TextSelectorType.TEXT)
        ),
        vol.Optional(CONF_ICON): IconSelector(),
        vol.Optional(CONF_ATTRIBUTES): ObjectSelector(),
    }
)

ATTRIBUTES_SCHEMA = vol.Schema({vol.Optional(CONF_ATTRIBUTES): ObjectSelector()})


def _validate_attributes(value: Any) -> dict[str, Any] | None:
    """Return the attributes as a dict, or None when they are invalid.

    Attributes must be a flat mapping of names to simple values.
    """
    if value in (None, ""):
        return {}
    if not isinstance(value, dict):
        return None
    for key, item in value.items():
        if not isinstance(key, str) or not key.strip():
            return None
        if item is not None and not isinstance(item, (str, int, float, bool)):
            return None
    return dict(value)


def _validate_birthday(
    user_input: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, str]]:
    """Validate and normalize the birthday form."""
    errors: dict[str, str] = {}
    data: dict[str, Any] = {}

    name = str(user_input.get(CONF_NAME, "")).strip()
    if not name:
        errors[CONF_NAME] = "invalid_name"
    data[CONF_NAME] = name

    try:
        date_of_birth = parse_date(str(user_input[CONF_DATE_OF_BIRTH]))
    except KeyError, ValueError:
        errors[CONF_DATE_OF_BIRTH] = "invalid_date"
    else:
        if date_of_birth > dt_util.now().date():
            errors[CONF_DATE_OF_BIRTH] = "date_in_future"
        data[CONF_DATE_OF_BIRTH] = date_of_birth.isoformat()

    if icon := user_input.get(CONF_ICON):
        data[CONF_ICON] = icon

    attributes = _validate_attributes(user_input.get(CONF_ATTRIBUTES))
    if attributes is None:
        errors[CONF_ATTRIBUTES] = "invalid_attributes"
    else:
        data[CONF_ATTRIBUTES] = attributes

    return data, errors


class BirthdaysConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Birthdays."""

    VERSION = 1
    MINOR_VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> BirthdaysOptionsFlow:
        """Return the options flow."""
        return BirthdaysOptionsFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(
        cls, config_entry: ConfigEntry
    ) -> dict[str, type[ConfigSubentryFlow]]:
        """Return the subentry types supported by this integration."""
        return {SUBENTRY_TYPE_BIRTHDAY: BirthdaySubentryFlow}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Create a birthday list."""
        errors: dict[str, str] = {}
        if user_input is not None:
            name = str(user_input[CONF_NAME]).strip()
            if not name:
                errors[CONF_NAME] = "invalid_name"
            else:
                await self.async_set_unique_id(slugify(name))
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=name, data={}, options={CONF_ATTRIBUTES: {}}
                )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {vol.Required(CONF_NAME, default=DEFAULT_NAME): TextSelector()}
            ),
            errors=errors,
        )

    async def async_step_import(self, import_data: dict[str, Any]) -> ConfigFlowResult:
        """Import a legacy YAML configuration."""
        await self.async_set_unique_id(YAML_IMPORT_UNIQUE_ID)
        self._abort_if_unique_id_configured(reload_on_update=False)

        subentries: list[ConfigSubentryData] = []
        seen_unique_ids: set[str] = set()
        for birthday in import_data[CONF_BIRTHDAYS]:
            unique_id = slugify(birthday.get(CONF_UNIQUE_ID) or birthday[CONF_NAME])
            if unique_id in seen_unique_ids:
                unique_id = None
            else:
                seen_unique_ids.add(unique_id)
            data: dict[str, Any] = {
                CONF_NAME: birthday[CONF_NAME],
                CONF_DATE_OF_BIRTH: birthday[CONF_DATE_OF_BIRTH],
                CONF_ATTRIBUTES: birthday.get(CONF_ATTRIBUTES) or {},
            }
            if birthday.get(CONF_ICON):
                data[CONF_ICON] = birthday[CONF_ICON]
            subentries.append(
                ConfigSubentryData(
                    data=data,
                    subentry_type=SUBENTRY_TYPE_BIRTHDAY,
                    title=birthday[CONF_NAME],
                    unique_id=unique_id,
                )
            )

        return self.async_create_entry(
            title=DEFAULT_NAME,
            data={},
            options={CONF_ATTRIBUTES: import_data.get(CONF_ATTRIBUTES) or {}},
            subentries=subentries,
        )


class BirthdaysOptionsFlow(OptionsFlow):
    """Manage global attributes that are added to every birthday."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Edit the global attributes."""
        errors: dict[str, str] = {}
        if user_input is not None:
            attributes = _validate_attributes(user_input.get(CONF_ATTRIBUTES))
            if attributes is None:
                errors[CONF_ATTRIBUTES] = "invalid_attributes"
            else:
                return self.async_create_entry(data={CONF_ATTRIBUTES: attributes})

        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                ATTRIBUTES_SCHEMA, user_input or self.config_entry.options
            ),
            errors=errors,
        )


class BirthdaySubentryFlow(ConfigSubentryFlow):
    """Add or edit a single birthday."""

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Add a birthday."""
        errors: dict[str, str] = {}
        if user_input is not None:
            data, errors = _validate_birthday(user_input)
            if not errors:
                return self.async_create_entry(title=data[CONF_NAME], data=data)

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                BIRTHDAY_SCHEMA, user_input or {CONF_ICON: DEFAULT_ICON}
            ),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Edit an existing birthday."""
        subentry = self._get_reconfigure_subentry()
        errors: dict[str, str] = {}
        if user_input is not None:
            data, errors = _validate_birthday(user_input)
            if not errors:
                return self.async_update_and_abort(
                    self._get_entry(),
                    subentry,
                    title=data[CONF_NAME],
                    data=data,
                )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                BIRTHDAY_SCHEMA, user_input or dict(subentry.data)
            ),
            errors=errors,
        )
