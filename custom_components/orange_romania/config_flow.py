"""Config flow pentru Orange România."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import ClientFurnizorOrange
from .const import (
    CONF_INTERVAL_ORE,
    CONF_PAROLA,
    CONF_UTILIZATOR,
    DEFAULT_INTERVAL_ORE,
    DOMAIN,
    MAX_INTERVAL_ORE,
    MIN_INTERVAL_ORE,
)
from .exceptions import EroareAutentificare, EroareConectare, EroareParsare

_LOGGER = logging.getLogger(__name__)

_TEXT = TextSelector(TextSelectorConfig(type=TextSelectorType.TEXT))
_PASSWORD = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))
_INTERVAL_SELECTOR = NumberSelector(
    NumberSelectorConfig(
        min=MIN_INTERVAL_ORE,
        max=MAX_INTERVAL_ORE,
        step=1,
        mode=NumberSelectorMode.BOX,
    )
)


class FluxConfigurareOrange(config_entries.ConfigFlow, domain=DOMAIN):
    """Configurare și reconectare cont Orange."""

    VERSION = 1

    def __init__(self) -> None:
        self._reauth_entry: config_entries.ConfigEntry | None = None

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry):
        return FluxOptiuniOrange(config_entry)

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        erori: dict[str, str] = {}
        if user_input is not None:
            utilizator = str(user_input[CONF_UTILIZATOR]).strip()
            parola = str(user_input[CONF_PAROLA])
            interval = int(user_input.get(CONF_INTERVAL_ORE, DEFAULT_INTERVAL_ORE))
            client = ClientFurnizorOrange(
                sesiune=async_get_clientsession(self.hass),
                utilizator=utilizator,
                parola=parola,
                optiuni={},
            )
            try:
                unic = await client.async_testeaza_conexiunea()
            except EroareAutentificare:
                erori["base"] = "invalid_auth"
            except (EroareConectare, EroareParsare):
                erori["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Eroare neașteptată la configurarea Orange")
                erori["base"] = "unknown"
            else:
                await self.async_set_unique_id(f"{DOMAIN}_{unic.lower()}")
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title="Orange România",
                    data={
                        CONF_UTILIZATOR: utilizator,
                        CONF_PAROLA: parola,
                        CONF_INTERVAL_ORE: interval,
                    },
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_UTILIZATOR): _TEXT,
                vol.Required(CONF_PAROLA): _PASSWORD,
                vol.Optional(
                    CONF_INTERVAL_ORE, default=DEFAULT_INTERVAL_ORE
                ): _INTERVAL_SELECTOR,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=erori)

    async def async_step_reauth(
        self, entry_data: dict[str, Any]
    ) -> config_entries.ConfigFlowResult:
        entry_id = self.context.get("entry_id")
        self._reauth_entry = (
            self.hass.config_entries.async_get_entry(entry_id) if entry_id else None
        )
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        erori: dict[str, str] = {}
        entry = self._reauth_entry
        if entry is None:
            return self.async_abort(reason="reauth_failed")

        if user_input is not None:
            parola = str(user_input[CONF_PAROLA])
            client = ClientFurnizorOrange(
                sesiune=async_get_clientsession(self.hass),
                utilizator=str(entry.data[CONF_UTILIZATOR]),
                parola=parola,
                optiuni={},
            )
            try:
                await client.async_testeaza_conexiunea()
            except EroareAutentificare:
                erori["base"] = "invalid_auth"
            except (EroareConectare, EroareParsare):
                erori["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Eroare neașteptată la reconectarea Orange")
                erori["base"] = "unknown"
            else:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_PAROLA: parola}
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_PAROLA): _PASSWORD}),
            errors=erori,
            description_placeholders={
                "username": str(entry.data.get(CONF_UTILIZATOR, ""))
            },
        )


class FluxOptiuniOrange(config_entries.OptionsFlow):
    """Opțiuni: intervalul de actualizare."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(
                title="",
                data={CONF_INTERVAL_ORE: int(user_input[CONF_INTERVAL_ORE])},
            )

        curent = int(
            self._config_entry.options.get(
                CONF_INTERVAL_ORE,
                self._config_entry.data.get(CONF_INTERVAL_ORE, DEFAULT_INTERVAL_ORE),
            )
        )
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {vol.Required(CONF_INTERVAL_ORE, default=curent): _INTERVAL_SELECTOR}
            ),
        )
