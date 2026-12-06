"""Four explicit tablet actions exposed as Home Assistant buttons."""
from homeassistant.components.button import ButtonEntity
from .tablet import TabletEntity

ICONS = {"meteotrust": "mdi:weather-partly-cloudy", "loxone": "mdi:home-automation",
         "screen_on": "mdi:monitor", "screen_off": "mdi:monitor-off"}


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(TabletButton(entry.runtime_data, key) for key in ICONS)


class TabletButton(TabletEntity, ButtonEntity):
    def __init__(self, coordinator, key):
        super().__init__(coordinator, key)
        self._attr_icon = ICONS[key]

    async def async_press(self):
        await self.coordinator.command(self.key)
