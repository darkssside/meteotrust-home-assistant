"""UI setup and API-key reauthentication for MeteoTrust."""

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import AccessDenied, InvalidAuth, MeteoTrustClient, MeteoTrustError, RateLimited
from .const import DEFAULT_INTERVAL, DOMAIN


def interval_schema(default):
    return vol.Schema(
        {vol.Required("scan_interval", default=default): vol.All(vol.Coerce(int), vol.Range(min=10, max=1440))}
    )


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def _validate(self, data):
        client = MeteoTrustClient(
            async_get_clientsession(self.hass), data["api_key"].strip(), data["latitude"], data["longitude"]
        )
        await client.weather()

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                user_input["api_key"] = user_input["api_key"].strip()
                await self.async_set_unique_id(f"{user_input['latitude']:.5f}_{user_input['longitude']:.5f}")
                self._abort_if_unique_id_configured()
                await self._validate(user_input)
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except AccessDenied:
                errors["base"] = "access_denied"
            except RateLimited:
                errors["base"] = "rate_limited"
            except MeteoTrustError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(title=user_input["name"], data=user_input)
        schema = vol.Schema(
            {
                vol.Required("name", default="MeteoTrust"): str,
                vol.Required("api_key"): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                ),
                vol.Required("latitude", default=self.hass.config.latitude): vol.All(
                    vol.Coerce(float), vol.Range(min=-90, max=90)
                ),
                vol.Required("longitude", default=self.hass.config.longitude): vol.All(
                    vol.Coerce(float), vol.Range(min=-180, max=180)
                ),
                vol.Required("scan_interval", default=DEFAULT_INTERVAL): vol.All(
                    vol.Coerce(int), vol.Range(min=10, max=1440)
                ),
            }
        )
        return self.async_show_form(
            step_id="user", data_schema=self.add_suggested_values_to_schema(schema, user_input), errors=errors
        )

    async def async_step_reauth(self, entry_data):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        entry = self._get_reauth_entry()
        errors = {}
        if user_input is not None:
            data = {**entry.data, "api_key": user_input["api_key"].strip()}
            try:
                await self._validate(data)
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except AccessDenied:
                errors["base"] = "access_denied"
            except RateLimited:
                errors["base"] = "rate_limited"
            except MeteoTrustError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_update_reload_and_abort(entry, data_updates={"api_key": data["api_key"]})
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(
                {
                    vol.Required("api_key"): selector.TextSelector(
                        selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                    )
                }
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return OptionsFlow()


class OptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        default = self.config_entry.options.get(
            "scan_interval", self.config_entry.data.get("scan_interval", DEFAULT_INTERVAL)
        )
        return self.async_show_form(step_id="init", data_schema=interval_schema(default))
