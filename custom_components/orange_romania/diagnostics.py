"""Diagnostics pentru integrarea Orange România."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import CONF_PAROLA, DOMAIN


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    coordinator = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    data = dict(entry.data)
    optiuni = dict(entry.options)
    for container in (data, optiuni):
        if CONF_PAROLA in container:
            container[CONF_PAROLA] = "***"

    instantaneu: dict[str, Any] | None = None
    if coordinator is not None and coordinator.data is not None:
        instantaneu = {
            "furnizor": coordinator.data.furnizor,
            "conturi": len(coordinator.data.conturi),
            "facturi": len(coordinator.data.facturi),
            "consumuri": len(coordinator.data.consumuri),
            "extra": coordinator.data.extra,
        }

    return {"intrare": data, "optiuni": optiuni, "instantaneu": instantaneu}
