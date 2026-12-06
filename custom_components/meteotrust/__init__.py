"""Set up MeteoTrust weather and sensors."""

from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import MeteoTrustClient
from .const import PLATFORMS
from .coordinator import MeteoTrustCoordinator


async def async_setup_entry(hass, entry):
    client = MeteoTrustClient(
        async_get_clientsession(hass), entry.data["api_key"], entry.data["latitude"], entry.data["longitude"]
    )
    coordinator = MeteoTrustCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    return True


async def async_reload_entry(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
