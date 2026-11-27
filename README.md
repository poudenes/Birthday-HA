<p align="center">
  <img src="icon.png" alt="Birthdays" width="160">
</p>

<h1 align="center">Birthdays for Home Assistant</h1>

<p align="center">
  Never forget a birthday again. Track the birthdays of family and friends in Home Assistant,<br>
  see them in a calendar, and automate congratulations.
</p>

<p align="center">
  <a href="https://github.com/poudenes/Birthday-HA/releases"><img src="https://img.shields.io/github/v/release/poudenes/Birthday-HA?style=flat-square" alt="Release"></a>
  <a href="https://github.com/poudenes/Birthday-HA/actions/workflows/validate.yml"><img src="https://img.shields.io/github/actions/workflow/status/poudenes/Birthday-HA/validate.yml?label=validate&style=flat-square" alt="Validate"></a>
  <a href="https://github.com/poudenes/Birthday-HA/actions/workflows/tests.yml"><img src="https://img.shields.io/github/actions/workflow/status/poudenes/Birthday-HA/tests.yml?label=tests&style=flat-square" alt="Tests"></a>
  <img src="https://img.shields.io/badge/Home%20Assistant-2026.3%2B-41BDF5?style=flat-square&logo=home-assistant" alt="Home Assistant 2026.3+">
  <img src="https://img.shields.io/badge/HACS-Custom-orange?style=flat-square" alt="HACS Custom">
</p>

---

## Features

- **Set up entirely in the UI.** No YAML needed: create a birthday list and add people with a date picker.
- **One device per person** with these entities:
  | Entity | Example | Description |
  | --- | --- | --- |
  | Sensor (main) | `sensor.frodo_baggins` | Days until the next birthday (`0` on the day itself) |
  | Sensor | `sensor.frodo_baggins_age` | Current age in years |
  | Sensor | `sensor.frodo_baggins_next_birthday` | Date of the next birthday |
  | Binary sensor | `binary_sensor.frodo_baggins_birthday_today` | `on` all day on the birthday |
- **A calendar per list** (for example `calendar.family`) with every birthday, every year. It works with the calendar dashboard card and calendar triggers.
- **A `birthday` event** on the event bus at midnight for each person who has a birthday that day.
- **Custom attributes**, per person or for a whole list. They can be templates.
- **Leap days handled.** Someone born on 29 February celebrates on 28 February in non-leap years.
- **Imports your old YAML config.** Configurations of [Miicroo/ha-birthdays](https://github.com/Miicroo/ha-birthdays) are imported automatically.
- **Translated** into English and Dutch.

## Requirements

- Home Assistant **2026.3** or newer.

## Installation

### Marketplace / HACS (recommended)

From Home Assistant 2026.11, HACS is built in as the **Marketplace**.

1. Go to **Settings > Marketplace** (on older versions, open **HACS**).
2. Select **Add from link** in the top-right corner (on older HACS versions: **⋮ > Custom repositories**).
3. Enter `https://github.com/poudenes/Birthday-HA` and choose the type **Integration**.
4. Find **Birthdays** in the list and select **Download**.
5. Restart Home Assistant.

### Manual

1. Download the [latest release](https://github.com/poudenes/Birthday-HA/releases).
2. Copy the folder `custom_components/birthdays` into the `custom_components` folder of your Home Assistant configuration directory.
3. Restart Home Assistant.

## Configuration

1. Go to **Settings > Devices & services** and select **Add integration**.
2. Search for **Birthdays** and give your list a name, for example `Family` or `Friends`.
3. Open the integration and select **Add birthday**. Enter:
   - **Name**: the person's name. This is also the device name.
   - **Date of birth**: type it, for example `22-09-1921` (day-month-year) or `1921-09-22`. `/` and `.` also work as separators.
   - **Icon** (optional): an icon for the main sensor. The default is a balloon (`mdi:balloon`).
   - **Attributes** (optional): extra attributes (see below).
4. Repeat step 3 for everyone you want to track.

To change or remove a birthday, open the integration and use the **⋮** menu next to the person.

You can create more than one list. Each list gets its own calendar.

## Attributes

### Built-in attributes

The main sensor (for example `sensor.frodo_baggins`) has these attributes:

| Attribute | Example | Description |
| --- | --- | --- |
| `date_of_birth` | `1921-09-22` | Date of birth |
| `age_at_next_birthday` | `105` | The age the person turns on their next birthday |
| `next_birthday` | `2026-09-22` | Date of the next birthday |

### Custom attributes

You can add your own attributes to a person, for example:

```yaml
occupation: Ring-bearer
home: Bag End
```

Read them in templates with `state_attr`:

```jinja
{{ state_attr('sensor.frodo_baggins', 'home') }}
```

### Global attributes

Attributes that apply to everyone in a list can be set under **Settings > Devices & services > Birthdays > Configure**.
If a person has an attribute with the same name, the person's value is used.

### Template attributes

Attribute values can be templates. Use `this` to access the birthday. Templates are rendered at midnight and on every reload.

| Property of `this` | Description |
| --- | --- |
| `this.name` | Name of the person |
| `this.date_of_birth` | Date of birth (`YYYY-MM-DD`) |
| `this.days_until_birthday` (or `this.state`) | Days until the next birthday |
| `this.age` | Current age |
| `this.age_at_next_birthday` | Age on the next birthday |
| `this.next_birthday` | Date of the next birthday (`YYYY-MM-DD`) |
| `this.icon` | Configured icon, or `None` |
| `this.unique_id` | Internal ID of the birthday |

Example: the age in days.

```yaml
days_since_birth: "{{ ((as_timestamp(now()) - as_timestamp(this.date_of_birth)) / 86400) | int }}"
```

If a template fails to render, the attribute is set to `None` and a warning is written to the log.

## Automations

### Get notified on someone's birthday at a time you choose

Use the **Birthday today** binary sensors with a time trigger:

```yaml
automation:
  - alias: "Birthday reminder"
    triggers:
      - trigger: time
        at: "08:00:00"
    conditions:
      - condition: template
        value_template: >
          {{ states.binary_sensor
             | selectattr('entity_id', 'search', '_birthday_today$')
             | selectattr('state', 'eq', 'on') | list | count > 0 }}
    actions:
      - action: notify.notify
        data:
          title: "🎂 Birthday!"
          message: >
            {% for s in states.binary_sensor
               | selectattr('entity_id', 'search', '_birthday_today$')
               | selectattr('state', 'eq', 'on') %}
            {{ device_attr(device_id(s.entity_id), 'name') }} turns {{ s.attributes.age }} today!
            {% endfor %}
```

Or for one person:

```yaml
automation:
  - alias: "Frodo's birthday"
    triggers:
      - trigger: time
        at: "09:00:00"
    conditions:
      - condition: state
        entity_id: binary_sensor.frodo_baggins_birthday_today
        state: "on"
    actions:
      - action: notify.notify
        data:
          message: "Frodo turns {{ state_attr('binary_sensor.frodo_baggins_birthday_today', 'age') }} today!"
```

### Using the `birthday` event

At midnight, a `birthday` event is fired for each person whose birthday it is. The event data contains:

| Key | Description |
| --- | --- |
| `name` | Name of the person |
| `age` | The age the person turns today |
| `date_of_birth` | Date of birth |
| `config_entry_id` | ID of the birthday list |
| `subentry_id` | ID of the birthday |

```yaml
automation:
  - alias: "Birthday event"
    triggers:
      - trigger: event
        event_type: birthday
    actions:
      - action: notify.notify
        data:
          title: "Birthday!"
          message: "{{ trigger.event.data.name }} turns {{ trigger.event.data.age }} today!"
```

> [!NOTE]
> The event fires only at midnight. If Home Assistant is not running at midnight, the event is missed.
> The **Birthday today** binary sensor does not have this problem.

### Remind me a week in advance

```yaml
automation:
  - alias: "Birthday next week"
    triggers:
      - trigger: numeric_state
        entity_id: sensor.frodo_baggins
        below: 8
    actions:
      - action: notify.notify
        data:
          message: "Frodo's birthday is in {{ states('sensor.frodo_baggins') }} days."
```

### Calendar triggers

You can also use the calendar:

```yaml
automation:
  - alias: "Birthday from calendar"
    triggers:
      - trigger: calendar
        event: start
        entity_id: calendar.family
        offset: "8:00:00"
    actions:
      - action: notify.notify
        data:
          message: "Today: {{ trigger.calendar_event.summary }}"
```

## Dashboard examples

### Upcoming birthdays, sorted

With the [auto-entities](https://github.com/thomasloven/lovelace-auto-entities) card:

```yaml
type: custom:auto-entities
card:
  type: entities
  title: Upcoming birthdays
filter:
  include:
    - integration: birthdays
      domain: sensor
      attributes:
        date_of_birth: "*"
sort:
  method: state
  numeric: true
show_empty: false
```

### Calendar

```yaml
type: calendar
entities:
  - calendar.family
initial_view: listWeek
```

## Migrating from YAML (Miicroo/ha-birthdays)

This integration uses the same domain (`birthdays`) as [Miicroo/ha-birthdays](https://github.com/Miicroo/ha-birthdays), so remove that integration first. If your `configuration.yaml` still has a `birthdays:` section, it is **imported once** into a list called *Birthdays*. Both old formats are supported (a plain list, or `config:` + `birthdays:`).

After the import, a repair notice asks you to remove the `birthdays:` section from `configuration.yaml`.

**What changes:**

| Before | Now |
| --- | --- |
| `birthdays.frodo_baggins` | `sensor.frodo_baggins` |
| State: days until birthday | Same |
| `age_at_next_birthday` attribute | Same, plus `sensor.frodo_baggins_age` |
| `calendar.birthdays` | `calendar.birthdays` (named after the list) |
| Event `birthday` with `name` and `age` | Same, plus extra data |

Update your automations and dashboards to use the new `sensor.` entity IDs. Templates that loop over `states.birthdays` can use this instead:

```jinja
{{ integration_entities('birthdays') | select('match', 'sensor\.') | list }}
```

## Troubleshooting

To get debug logs, add this to `configuration.yaml` and restart:

```yaml
logger:
  logs:
    custom_components.birthdays: debug
```

Diagnostics are available under **Settings > Devices & services > Birthdays > ⋮ > Download diagnostics**. Names, dates of birth and attributes are removed from the file.

Found a bug or have an idea? [Open an issue](https://github.com/poudenes/Birthday-HA/issues).

## Development

```bash
python3.14 -m venv .venv && source .venv/bin/activate
pip install -r requirements_test.txt
pytest
```

## Credits

Inspired by [Miicroo/ha-birthdays](https://github.com/Miicroo/ha-birthdays). This is a rewrite for modern Home Assistant, with a UI config flow, devices, sensors and a calendar.

## License

[MIT](LICENSE)
