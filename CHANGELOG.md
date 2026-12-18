# Changelog

## 0.1.2 — 2026-12-18

- Adăugat iconiță/logo (`brand/icon.png`, `brand/icon@2x.png`, `brand/logo.png`) pentru Marketplace și dispozitive.

## 0.1.1 — 2026-12-18

- Factura consolidată Orange (aceeași referință pe toate liniile) nu mai lasă senzorii `unknown` pe celelalte abonamente: fiecare abonament își mapează soldul, factura, scadența și datele din propriul răspuns `invoiceInfo`.
- `sensor.orange_romania_urmatoarea_scadenta` folosește și scadențele pe abonament când nu există facturi neachitate.
- Test unitar pentru profiluri cu mai multe abonamente pe aceeași factură.

## 0.1.0 — 2026-12-18

- Versiune inițială standalone pentru Orange România (My Orange).
- Config flow cu user + parolă, opțiune pentru interval de actualizare (1–24h) și reautentificare.
- Coordinator cu polling și actualizare la schimbarea opțiunilor.
- Senzori per abonament și senzori sumar pe baza soldurilor și facturilor curente.
- Diagnostice cu parola mascată.
