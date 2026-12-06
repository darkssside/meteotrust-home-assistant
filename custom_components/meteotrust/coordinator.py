"""One API request per location and refresh cycle, shared by every entity."""

from datetime import timedelta
import logging

from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import InvalidAuth, MeteoTrustError
from .const import DEFAULT_INTERVAL, DOMAIN

LOGGER = logging.getLogger(__name__)


class MeteoTrustCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, client):
        super().__init__(
            hass,
            LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(
                minutes=entry.options.get("scan_interval", entry.data.get("scan_interval", DEFAULT_INTERVAL))
            ),
        )
        self.client = client
        self.entry = entry

    async def _async_update_data(self):
        try:
            return await self.client.weather()
        except InvalidAuth as err:
            raise ConfigEntryAuthFailed("The MeteoTrust API key must be replaced") from err
        except MeteoTrustError as err:
            raise UpdateFailed(str(err)) from err
