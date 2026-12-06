"""Shared device identity; coordinates and credentials are not diagnostic attributes."""

from datetime import datetime, timezone
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .api import timestamp
from .const import DOMAIN, MAX_AGE_SECONDS


class MeteoTrustEntity(CoordinatorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, key):
        super().__init__(coordinator)
        entry = coordinator.entry
        self._attr_unique_id = f"{entry.unique_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id)},
            name=entry.title,
            manufacturer="MeteoTrust",
            model="Weather API",
            entry_type="service",
        )

    @property
    def available(self):
        observed = (
            timestamp(self.coordinator.data.get("current", {}).get("observed_at")) if self.coordinator.data else None
        )
        return (
            super().available
            and observed is not None
            and -300 <= (datetime.now(timezone.utc) - observed).total_seconds() <= MAX_AGE_SECONDS
        )
