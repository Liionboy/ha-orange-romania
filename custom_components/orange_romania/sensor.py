"""Senzori pentru Orange România."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import logging
import re
import unicodedata
from typing import Any, Callable

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import CoordonatorOrange
from .modele import ContUtilitate, FacturaUtilitate, InstantaneuFurnizor

_LOGGER = logging.getLogger(__name__)

TIP_UTILITATE = "telecom"
TIP_SERVICIU = "abonament"


# --------------------------------------------------------------------------
# Helpers de citire din InstantaneuFurnizor
# --------------------------------------------------------------------------

def _to_float(valoare: Any) -> float | None:
    if valoare in (None, "", "null", "unknown", "unavailable"):
        return None
    try:
        if isinstance(valoare, str):
            valoare = valoare.replace(" ", "").replace(",", ".")
        return float(valoare)
    except (TypeError, ValueError):
        return None


def _round2(valoare: Any) -> float | None:
    numar = _to_float(valoare)
    return round(numar, 2) if numar is not None else None


def _val_cont(instantaneu: InstantaneuFurnizor, cheie: str, id_cont: str) -> Any:
    for consum in instantaneu.consumuri:
        if consum.cheie == cheie and consum.id_cont == id_cont:
            return consum.valoare
    return None


def _val_global(instantaneu: InstantaneuFurnizor, cheie: str) -> Any:
    for consum in instantaneu.consumuri:
        if consum.cheie == cheie and consum.id_cont in (None, ""):
            return consum.valoare
    return None


def _ultima_factura(
    instantaneu: InstantaneuFurnizor, id_cont: str | None = None
) -> FacturaUtilitate | None:
    facturi = [
        factura
        for factura in instantaneu.facturi
        if id_cont is None or factura.id_cont == id_cont
    ]
    if not facturi:
        return None
    return max(
        facturi,
        key=lambda factura: (
            factura.data_emitere or date.min,
            factura.data_scadenta or date.min,
            str(factura.id_factura or ""),
        ),
    )


def _rest_plata(factura: FacturaUtilitate) -> float | None:
    raw = factura.date_brute if isinstance(factura.date_brute, dict) else {}
    return _to_float(
        raw.get("rest_plata")
        if raw.get("rest_plata") is not None
        else raw.get("amount_remaining")
    )


def _urmatoarea_scadenta(
    instantaneu: InstantaneuFurnizor, id_cont: str | None = None
) -> str | None:
    if id_cont is not None:
        valoare = _val_cont(instantaneu, "urmatoarea_scadenta", id_cont)
        if valoare not in (None, ""):
            return str(valoare)

    scadente: list[date] = []
    for factura in instantaneu.facturi:
        if id_cont is not None and factura.id_cont != id_cont:
            continue
        if factura.data_scadenta is None:
            continue
        rest = _rest_plata(factura)
        if rest is None:
            rest = 0.0
        if rest > 0:
            scadente.append(factura.data_scadenta)
    return min(scadente).isoformat() if scadente else None


def _urmatoarea_scadenta_global(instantaneu: InstantaneuFurnizor) -> str | None:
    """Scadența din facturile neachitate sau, în lipsa lor, din valorile pe abonament."""
    valoare = _urmatoarea_scadenta(instantaneu)
    if valoare:
        return valoare
    valori: list[str] = []
    for consum in instantaneu.consumuri:
        if consum.cheie != "urmatoarea_scadenta" or consum.id_cont in (None, ""):
            continue
        if consum.valoare in (None, ""):
            continue
        valori.append(str(consum.valoare))
    return min(valori) if valori else None


def _valoare_ultima_factura_cont(
    instantaneu: InstantaneuFurnizor, cont: ContUtilitate
) -> float | None:
    valoare = _val_cont(instantaneu, "valoare_ultima_factura", cont.id_cont)
    if valoare not in (None, ""):
        return _round2(valoare)
    factura = _ultima_factura(instantaneu, cont.id_cont)
    return _round2(factura.valoare) if factura else None


def _valoare_ultima_factura_global(instantaneu: InstantaneuFurnizor) -> float | None:
    factura = _ultima_factura(instantaneu)
    return _round2(factura.valoare) if factura else None


def _id_ultima_factura_cont(
    instantaneu: InstantaneuFurnizor, cont: ContUtilitate
) -> str | None:
    valoare = _val_cont(instantaneu, "id_ultima_factura", cont.id_cont)
    if valoare not in (None, ""):
        return str(valoare)
    factura = _ultima_factura(instantaneu, cont.id_cont)
    return factura.id_factura if factura else None


def _id_ultima_factura_global(instantaneu: InstantaneuFurnizor) -> str | None:
    factura = _ultima_factura(instantaneu)
    return factura.id_factura if factura else None


def _data_ultima_factura_cont(
    instantaneu: InstantaneuFurnizor, cont: ContUtilitate
) -> str | None:
    valoare = _val_cont(instantaneu, "data_ultima_factura", cont.id_cont)
    if valoare not in (None, ""):
        return str(valoare)
    factura = _ultima_factura(instantaneu, cont.id_cont)
    return factura.data_emitere.isoformat() if factura and factura.data_emitere else None


def _total_de_plata(instantaneu: InstantaneuFurnizor) -> float | None:
    valoare = _to_float(_val_global(instantaneu, "de_plata"))
    if valoare is not None:
        return round(valoare, 2)
    total = 0.0
    gasit = False
    for factura in instantaneu.facturi:
        rest = _rest_plata(factura)
        if rest is not None:
            gasit = True
            total += max(rest, 0.0)
    return round(total, 2) if gasit else None


def _total_neachitat(instantaneu: InstantaneuFurnizor) -> float | None:
    valoare = _to_float(_val_global(instantaneu, "total_neachitat"))
    if valoare is not None:
        return round(valoare, 2)
    return _total_de_plata(instantaneu)


def _sold_curent_global(instantaneu: InstantaneuFurnizor) -> float | None:
    valoare = _to_float(_val_global(instantaneu, "sold_curent"))
    return round(valoare, 2) if valoare is not None else None


# --------------------------------------------------------------------------
# Descrieri senzori
# --------------------------------------------------------------------------

@dataclass(frozen=True, kw_only=True)
class DescriereSenzorRezumat(SensorEntityDescription):
    functie_valoare: Callable[[InstantaneuFurnizor], Any]


@dataclass(frozen=True, kw_only=True)
class DescriereSenzorCont(SensorEntityDescription):
    functie_valoare: Callable[[InstantaneuFurnizor, ContUtilitate], Any]


SENZORI_REZUMAT: tuple[DescriereSenzorRezumat, ...] = (
    DescriereSenzorRezumat(
        key="numar_servicii",
        name="Număr servicii",
        icon="mdi:sim",
        functie_valoare=lambda i: _val_global(i, "numar_servicii") or len(i.conturi),
    ),
    DescriereSenzorRezumat(
        key="numar_facturi",
        name="Număr facturi",
        icon="mdi:file-document-multiple-outline",
        functie_valoare=lambda i: _val_global(i, "numar_facturi")
        if _val_global(i, "numar_facturi") is not None
        else len(i.facturi),
    ),
    DescriereSenzorRezumat(
        key="de_plata",
        name="De plată",
        icon="mdi:cash-clock",
        native_unit_of_measurement="RON",
        functie_valoare=_total_de_plata,
    ),
    DescriereSenzorRezumat(
        key="total_neachitat",
        name="Total neachitat",
        icon="mdi:cash-remove",
        native_unit_of_measurement="RON",
        functie_valoare=_total_neachitat,
    ),
    DescriereSenzorRezumat(
        key="sold_curent",
        name="Sold curent",
        icon="mdi:cash",
        native_unit_of_measurement="RON",
        functie_valoare=_sold_curent_global,
    ),
    DescriereSenzorRezumat(
        key="valoare_ultima_factura",
        name="Valoare ultima factură",
        icon="mdi:receipt-text-check",
        native_unit_of_measurement="RON",
        functie_valoare=_valoare_ultima_factura_global,
    ),
    DescriereSenzorRezumat(
        key="id_ultima_factura",
        name="ID ultima factură",
        icon="mdi:file-document-outline",
        functie_valoare=_id_ultima_factura_global,
    ),
    DescriereSenzorRezumat(
        key="urmatoarea_scadenta",
        name="Următoarea scadență",
        icon="mdi:calendar-clock",
        functie_valoare=lambda i: _urmatoarea_scadenta_global(i),
    ),
    DescriereSenzorRezumat(
        key="numar_abonamente_active",
        name="Număr abonamente active",
        icon="mdi:cellphone-check",
        functie_valoare=lambda i: _val_global(i, "numar_abonamente_active"),
    ),
    DescriereSenzorRezumat(
        key="numar_cartele_prepay",
        name="Număr cartele prepay",
        icon="mdi:sim-alert",
        functie_valoare=lambda i: _val_global(i, "numar_cartele_prepay"),
    ),
)


SENZORI_CONT: tuple[DescriereSenzorCont, ...] = (
    DescriereSenzorCont(
        key="de_plata",
        name="De plată",
        icon="mdi:cash-clock",
        native_unit_of_measurement="RON",
        functie_valoare=lambda i, c: _round2(_val_cont(i, "de_plata", c.id_cont)),
    ),
    DescriereSenzorCont(
        key="sold_curent",
        name="Sold curent",
        icon="mdi:cash",
        native_unit_of_measurement="RON",
        functie_valoare=lambda i, c: _round2(_val_cont(i, "sold_curent", c.id_cont)),
    ),
    DescriereSenzorCont(
        key="valoare_ultima_factura",
        name="Valoare ultima factură",
        icon="mdi:receipt-text-check",
        native_unit_of_measurement="RON",
        functie_valoare=_valoare_ultima_factura_cont,
    ),
    DescriereSenzorCont(
        key="id_ultima_factura",
        name="ID ultima factură",
        icon="mdi:file-document-outline",
        functie_valoare=_id_ultima_factura_cont,
    ),
    DescriereSenzorCont(
        key="urmatoarea_scadenta",
        name="Următoarea scadență",
        icon="mdi:calendar-clock",
        functie_valoare=lambda i, c: _urmatoarea_scadenta(i, c.id_cont),
    ),
    DescriereSenzorCont(
        key="data_ultima_factura",
        name="Data ultimei facturi",
        icon="mdi:calendar-text",
        functie_valoare=_data_ultima_factura_cont,
    ),
    DescriereSenzorCont(
        key="factura_restanta",
        name="Factură restantă",
        icon="mdi:alert-circle",
        functie_valoare=lambda i, c: _val_cont(i, "factura_restanta", c.id_cont),
    ),
    DescriereSenzorCont(
        key="cod_client",
        name="Cod client",
        icon="mdi:badge-account",
        functie_valoare=lambda i, c: _val_cont(i, "cod_client", c.id_cont),
    ),
    DescriereSenzorCont(
        key="nume_abonament",
        name="Abonament",
        icon="mdi:cellphone-text",
        functie_valoare=lambda i, c: _val_cont(i, "nume_abonament", c.id_cont),
    ),
    DescriereSenzorCont(
        key="data_urmatoarei_facturi",
        name="Data următoarei facturi",
        icon="mdi:calendar-refresh",
        functie_valoare=lambda i, c: _val_cont(i, "data_urmatoarei_facturi", c.id_cont),
    ),
)


# --------------------------------------------------------------------------
# Device info & slug
# --------------------------------------------------------------------------

def _slugify(text: str) -> str:
    valoare = unicodedata.normalize("NFKD", text or "")
    valoare = "".join(ch for ch in valoare if not unicodedata.combining(ch))
    valoare = re.sub(r"[^a-z0-9]+", "_", valoare.lower()).strip("_")
    return valoare or "orange"


def _alias_cont(cont: ContUtilitate) -> str:
    return str(cont.nume or cont.adresa or cont.id_cont or "Orange").strip()


def _slug_cont(cont: ContUtilitate) -> str:
    slug = _slugify(f"orange_{_alias_cont(cont)}")
    return slug[:60].rstrip("_")


def _info_device_principal(entry: ConfigEntry) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name="Orange România",
        manufacturer="Orange România",
        model="My Orange",
    )


def _info_device_cont(entry: ConfigEntry, cont: ContUtilitate) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, f"{entry.entry_id}_{cont.id_cont}")},
        name=f"Orange – {_alias_cont(cont)}",
        manufacturer="Orange România",
        model=str(cont.tip_cont or "Servicii Orange"),
        via_device=(DOMAIN, entry.entry_id),
    )


# --------------------------------------------------------------------------
# Entități
# --------------------------------------------------------------------------

class OrangeEntity(CoordinatorEntity[CoordonatorOrange]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: CoordonatorOrange) -> None:
        super().__init__(coordinator)


class SenzorRezumat(OrangeEntity, SensorEntity):
    entity_description: DescriereSenzorRezumat

    def __init__(
        self, coordinator: CoordonatorOrange, descriere: DescriereSenzorRezumat
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = descriere
        self._attr_unique_id = f"{coordinator.entry.entry_id}_{descriere.key}"
        self._attr_suggested_object_id = f"orange_romania_{descriere.key}"
        self._attr_device_info = _info_device_principal(coordinator.entry)

    @property
    def native_value(self) -> Any:
        if self.coordinator.data is None:
            return None
        return self.entity_description.functie_valoare(self.coordinator.data)


class SenzorContOrange(OrangeEntity, SensorEntity):
    entity_description: DescriereSenzorCont

    def __init__(
        self,
        coordinator: CoordonatorOrange,
        cont: ContUtilitate,
        descriere: DescriereSenzorCont,
    ) -> None:
        super().__init__(coordinator)
        self.cont = cont
        self.entity_description = descriere
        slug = _slug_cont(cont)
        self._attr_unique_id = (
            f"{coordinator.entry.entry_id}_orange_{cont.id_cont}_{descriere.key}"
        )
        self._attr_name = descriere.name
        self._attr_suggested_object_id = f"{slug}_{descriere.key}"
        self.entity_id = f"sensor.{slug}_{descriere.key}"
        self._attr_device_info = _info_device_cont(coordinator.entry, cont)

    @property
    def _cont_actual(self) -> ContUtilitate:
        if self.coordinator.data:
            for cont in self.coordinator.data.conturi:
                if cont.id_cont == self.cont.id_cont:
                    return cont
        return self.cont

    @property
    def available(self) -> bool:
        if self.coordinator.data is None:
            return False
        return any(
            cont.id_cont == self.cont.id_cont for cont in self.coordinator.data.conturi
        )

    @property
    def native_value(self) -> Any:
        if self.coordinator.data is None:
            return None
        return self.entity_description.functie_valoare(
            self.coordinator.data, self._cont_actual
        )

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        cont = self._cont_actual
        raw = cont.date_brute if isinstance(cont.date_brute, dict) else {}
        return {
            "id_cont": cont.id_cont,
            "nume_cont": cont.nume,
            "tip_serviciu": cont.tip_serviciu,
            "tip_utilitate": cont.tip_utilitate,
            "status_serviciu": cont.stare,
            "subscriber_id": raw.get("subscriberId"),
            "profile_id": raw.get("profileId"),
            "nume_abonament": raw.get("subscriptionName"),
        }


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: CoordonatorOrange = hass.data[DOMAIN][entry.entry_id]
    entitati: list[SensorEntity] = [
        SenzorRezumat(coordinator, descriere) for descriere in SENZORI_REZUMAT
    ]
    if coordinator.data:
        for cont in coordinator.data.conturi:
            entitati.extend(
                SenzorContOrange(coordinator, cont, descriere)
                for descriere in SENZORI_CONT
            )
    async_add_entities(entitati)
