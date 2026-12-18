"""Coordinator pentru integrarea Orange România."""

from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import ClientFurnizorOrange
from .const import (
    CONF_INTERVAL_ORE,
    CONF_PAROLA,
    CONF_UTILIZATOR,
    DEFAULT_INTERVAL_ORE,
    DOMAIN,
)
from .exceptions import EroareAutentificare, EroareConectare, EroareParsare
from .modele import InstantaneuFurnizor

_LOGGER = logging.getLogger(__name__)


class CoordonatorOrange(DataUpdateCoordinator[InstantaneuFurnizor]):
    """Actualizează periodic datele contului Orange."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.entry = entry
        interval_ore = int(
            entry.options.get(
                CONF_INTERVAL_ORE,
                entry.data.get(CONF_INTERVAL_ORE, DEFAULT_INTERVAL_ORE),
            )
        )
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(hours=max(interval_ore, 1)),
        )
        self.client = ClientFurnizorOrange(
            sesiune=async_get_clientsession(hass),
            utilizator=str(entry.data[CONF_UTILIZATOR]),
            parola=str(entry.data[CONF_PAROLA]),
            optiuni={**entry.data, **entry.options},
        )

    async def _async_update_data(self) -> InstantaneuFurnizor:
        try:
            return await self.client.async_obtine_instantaneu()
        except EroareAutentificare as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except (EroareConectare, EroareParsare) as err:
            raise UpdateFailed(str(err)) from err
        except Exception as err:  # noqa: BLE001
            raise UpdateFailed(f"Eroare neașteptată Orange: {err}") from err
