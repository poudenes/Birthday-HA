"""Constants for the Birthdays integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "birthdays"
DEFAULT_NAME: Final = "Birthdays"

SUBENTRY_TYPE_BIRTHDAY: Final = "birthday"

CONF_DATE_OF_BIRTH: Final = "date_of_birth"
CONF_ATTRIBUTES: Final = "attributes"

# Legacy YAML configuration keys (kept for the one-time YAML import).
CONF_BIRTHDAYS: Final = "birthdays"
CONF_GLOBAL_CONFIG: Final = "config"

YAML_IMPORT_UNIQUE_ID: Final = "yaml_import"

EVENT_BIRTHDAY: Final = "birthday"

ATTR_AGE: Final = "age"
ATTR_AGE_AT_NEXT_BIRTHDAY: Final = "age_at_next_birthday"
ATTR_DATE_OF_BIRTH: Final = "date_of_birth"
ATTR_NEXT_BIRTHDAY: Final = "next_birthday"
ATTR_DAYS_UNTIL_BIRTHDAY: Final = "days_until_birthday"
