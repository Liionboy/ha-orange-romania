# Orange România — Home Assistant

Integrare Home Assistant **neoficială** pentru contul **Orange România (My Orange)**:
solduri, facturi, scadențe și detalii abonamente, direct în HA.

## Funcționalități

- Autentificare cu contul My Orange (telefon sau email + parolă) — tokenul se reînnoiește automat.
- Câte un device per abonament/număr, cu senzori:
  - De plată / Sold curent
  - Valoare ultima factură / ID ultima factură
  - Următoarea scadență / Data ultimei facturi / Data următoarei facturi
  - Factură restantă
  - Cod client / Abonament
- Senzori sumar: număr servicii, număr facturi, de plată, total neachitat, sold curent, ultima factură, următoarea scadență, abonamente active, cartele prepay.
- Actualizare automată la interval configurabil (implicit 6 ore).

## Instalare (HACS / Marketplace)

Repository-ul nu e în catalogul default; adaugă-l ca repository custom:

1. **Home Assistant 2026.11+**: `Settings → Marketplace → Add from link` → `https://github.com/Liionboy/ha-orange-romania`
2. **HACS clasic**: HACS → Integrations → ⋮ → Custom repositories → adaugă URL-ul de mai sus, categoria *Integration*.
3. Instalează **Orange România**.
4. `Settings → Devices & services → Add integration → Orange România`
5. Introdu utilizatorul (număr de telefon sau email) și parola contului My Orange.

## Card Lovelace (opțional)

`cards/orange-romania-card.js` — card cu solduri, ultima factură, scadențe și lista abonamentelor.

1. Copiază fișierul în `/config/www/orange_romania/orange-romania-card.js`.
2. Adaugă resursa în HA (Settings → Dashboards → Resources): URL `/local/orange_romania/orange-romania-card.js?v=1.1.0`, tip `module`.
3. În dashboard folosește:

```yaml
type: custom:orange-romania-card
title: Orange România
```

## Senzori (exemple)

- `sensor.orange_romania_sold_curent`
- `sensor.orange_romania_de_plata`
- `sensor.orange_romania_urmatoarea_scadenta`
- `sensor.orange_romania_valoare_ultima_factura`
- per abonament: `sensor.orange_<numar>_..._sold_curent`, `..._de_plata`, `..._urmatoarea_scadenta` etc.

## Limitări și note

- Integrare neoficială, bazată pe API-ul aplicației My Orange; nu este afiliată Orange România.
- Se poate strica dacă Orange schimbă API-ul sau fluxul de autentificare.
- Credențialele rămân stocate în configurația Home Assistant (nu pleacă nicăieri altundeva).
- Numerele de telefon și profilele sunt afișate în entități și atribute; tratează backupurile HA ca sensibile.

## Credite

Fluxul de autentificare și endpointurile API Orange din `api.py` sunt adaptate după integrarea open-source
[HAForgeLabs/utilitati_romania](https://github.com/HAForgeLabs/utilitati_romania) (licență MIT, autor Marius Onițiu),
la rândul ei derivată din integrări open-source semnate Cristian Necrea. Mulțumiri autorilor.

## Licență

MIT — vezi [LICENSE](LICENSE).
