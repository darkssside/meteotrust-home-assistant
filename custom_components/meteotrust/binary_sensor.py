"""Observed tablet state, never inferred from a sent command."""
from homeassistant.components.binary_sensor import BinarySensorEntity
from .tablet import TabletEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(TabletSensor(entry.runtime_data, key)
                       for key in ("screen_on", "meteotrust_visible", "keyguard_locked"))


class TabletSensor(TabletEntity, BinarySensorEntity):
    @property
    def is_on(self):
        return (self.coordinator.data or {}).get(self.key)
