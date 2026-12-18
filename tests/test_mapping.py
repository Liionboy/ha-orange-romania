"""Teste unitare pentru maparea datelor Orange (fără Home Assistant)."""

from __future__ import annotations

import asyncio
import importlib
import sys
import types
import unittest
from datetime import date
from pathlib import Path

PKG_DIR = Path(__file__).resolve().parents[1] / "custom_components" / "orange_romania"
_pkg = types.ModuleType("orange_pkg")
_pkg.__path__ = [str(PKG_DIR)]
sys.modules.setdefault("orange_pkg", _pkg)

api = importlib.import_module("orange_pkg.api")


class TestHelpers(unittest.TestCase):
    def test_subscriber_facturabil(self):
        self.assertTrue(
            api._subscriber_facturabil(
                {
                    "status": "ACTIVE",
                    "subscriberType": "POSTPAY",
                    "profileId": "1",
                    "subscriberId": "2",
                }
            )
        )
        self.assertFalse(
            api._subscriber_facturabil(
                {"status": "ACTIVE", "subscriberType": "PREPAY"}
            )
        )
        self.assertFalse(
            api._subscriber_facturabil(
                {"status": "INACTIVE", "subscriberType": "POSTPAY"}
            )
        )

    def test_data_sigura(self):
        self.assertEqual(api._data_sigura("2026-12-18T10:00:00"), date(2026, 12, 18))
        self.assertEqual(api._data_sigura("2026-12-18"), date(2026, 12, 18))
        self.assertIsNone(api._data_sigura(""))

    def test_stare_factura(self):
        self.assertEqual(
            api._stare_factura(10.0, date(2020, 1, 1), None), "scadenta"
        )
        self.assertEqual(
            api._stare_factura(10.0, date(2999, 1, 1), None), "neplatita"
        )
        self.assertEqual(api._stare_factura(0.0, None, None), "platita")


class TestMapping(unittest.IsolatedAsyncioTestCase):
    async def test_instantaneu_din_date_simulate(self):
        provider = api.ClientFurnizorOrange(
            sesiune=None, utilizator="0700123456", parola="parola", optiuni={}
        )

        async def fake_get_all_data():
            return {
                "user_info": {"name": "Adrian Test", "email": "a@example.com"},
                "subscribers": [
                    {
                        "msisdn": "0700123456",
                        "status": "ACTIVE",
                        "subscriberType": "POSTPAY",
                        "profileId": "1001",
                        "subscriberId": "2002",
                        "subscriptionName": "Smart S",
                        "subscriptionTypeDisplayName": "Abonament",
                    },
                    {
                        "msisdn": "0700765432",
                        "status": "ACTIVE",
                        "subscriberType": "POSTPAY",
                        "profileId": "1001",
                        "subscriberId": "2003",
                        "subscriptionName": "TV Premium",
                    },
                ],
                "invoice_infos": {
                    "0700123456": {
                        "data": {
                            "customerNumber": "C123",
                            "invoiceInfo": {
                                "lastBillIssuedAmount": 49.99,
                                "lastBillIssueDate": "2026-12-01T10:00:00",
                                "nextBillDate": "2027-01-01T00:00:00",
                            },
                            "lastBill": {
                                "reference": "OR-2026-12",
                                "dueDate": "2026-12-20",
                            },
                            "balanceData": {
                                "serviceBalanceAmount": 49.99,
                                "totalBalanceAmount": 49.99,
                            },
                        }
                    },
                    "0700765432": {
                        "data": {
                            "customerNumber": "C123",
                            "invoiceInfo": {
                                "lastBillIssuedAmount": 49.99,
                                "lastBillIssueDate": "2026-12-01T10:00:00",
                                "nextBillDate": "2027-01-01T00:00:00",
                            },
                            "lastBill": {
                                "reference": "OR-2026-12",
                                "dueDate": "2026-12-20",
                            },
                            "balanceData": {
                                "serviceBalanceAmount": 49.99,
                                "totalBalanceAmount": 49.99,
                            },
                        }
                    },
                },
                "invoice_history": {},
            }

        provider.api.async_get_all_data = fake_get_all_data
        snap = await provider.async_obtine_instantaneu()

        self.assertEqual(snap.furnizor, "orange")
        self.assertEqual(len(snap.conturi), 2)
        self.assertEqual(snap.conturi[0].id_cont, "0700123456")
        self.assertEqual(len(snap.facturi), 1)
        self.assertEqual(snap.facturi[0].id_factura, "OR-2026-12")
        self.assertEqual(snap.facturi[0].valoare, 49.99)
        self.assertEqual(snap.facturi[0].data_scadenta, date(2026, 12, 20))

        consumuri = {(c.cheie, c.id_cont): c.valoare for c in snap.consumuri}
        self.assertEqual(consumuri[("sold_curent", "0700123456")], 49.99)
        self.assertEqual(consumuri[("sold_curent", "0700765432")], 49.99)
        self.assertEqual(consumuri[("valoare_ultima_factura", "0700765432")], 49.99)
        self.assertEqual(consumuri[("id_ultima_factura", "0700765432")], "OR-2026-12")
        self.assertEqual(consumuri[("urmatoarea_scadenta", "0700765432")], "2026-12-20")
        self.assertEqual(consumuri[("data_ultima_factura", "0700765432")], "2026-12-01")
        self.assertEqual(consumuri[("data_urmatoarei_facturi", "0700765432")], "2027-01-01")
        self.assertEqual(consumuri[("cod_client", "0700765432")], "C123")
        self.assertEqual(consumuri[("sold_curent", None)], 99.98)
        self.assertEqual(consumuri[("de_plata", None)], 99.98)


if __name__ == "__main__":
    unittest.main()
