# Car Costs – Costi Auto per Home Assistant

Quanto ti costa davvero la nuova auto (benzina + corrente) e quanto avresti speso con la vecchia per gli stessi km? Car Costs lo calcola ogni giorno e ti dice quando l'acquisto si ripaga.

## Cosa fa
- **km** letti dal contachilometri (es. integrazione **MySkoda**) o dai rifornimenti
- **Corrente di casa** dal sensore kWh della presa/wallbox (`total_increasing`), al prezzo di casa
- **Rifornimenti e ricariche** a mano dalla card o con i servizi
- **Foto dello scontrino** → letto con **AI Task** (OpenAI, Gemini, Anthropic, Ollama con modello vision…), controlli e salvi
- **Confronto**: per ogni km la vecchia auto consuma `consumo × prezzo carburante` (fisso o sensore Tankerkönig)
- **Costi fissi** annuali (bollo, assicurazione, manutenzione) di entrambe, ripartiti per giorno
- **Ammortamento**: investimento = prezzo + spese extra − vendita vecchia auto; % recuperata e data di pareggio prevista

## Installazione
1. HACS → Repository personalizzati → `https://github.com/EdisonACDC/car-costs` (Integrazione)
2. Installa e riavvia Home Assistant
3. Impostazioni → Dispositivi e servizi → Aggiungi → **Car Costs**
4. Dashboard → Aggiungi card → `custom:car-costs-card` (la card si carica da sola, niente risorse da aggiungere)

```yaml
type: custom:car-costs-card
# config_entry_id: ...   # solo se segui più auto
# limit: 15
```

## Web app per il telefono
Apri `https://<tuo-home-assistant>/car-costs` (va bene anche l'indirizzo Nabu Casa), accedi con il tuo utente di Home Assistant e aggiungila alla schermata Home:
- **iPhone**: Safari → Condividi → *Aggiungi alla schermata Home*
- **Android**: Chrome → ⋮ → *Installa app*

Ha la stessa grafica della card: riepilogo, rifornimento, ricarica, 📷 scontrino. L'accesso resta salvato; *Esci* in fondo lo revoca. Con più auto: `/car-costs?entry=<config_entry_id>`.

## Servizi
| Servizio | Campi |
|---|---|
| `car_costs.add_refuel` | `liters`, `total_cost`, `odometer`, `date`, `station`, `note` |
| `car_costs.add_charge` | `kwh`, `total_cost` (vuoto a casa = prezzo di casa), `location` home/public |
| `car_costs.scan_receipt` | `image` (media o percorso file), `auto_add` |
| `car_costs.delete_entry` | `entry_id` |

Evento `car_costs_receipt_scanned` dopo ogni scontrino (utile per una notifica).

## Note
- Se hai il sensore della presa, le ricariche di casa sono già contate: a mano inserisci solo quelle fuori casa.
- La benzina della nuova auto è contata quando fai il pieno, il confronto con la vecchia per km: nelle prime settimane i numeri oscillano.
- Le foto degli scontrini restano in `/media/car_costs`.


## ziat007 fork (multi-currency)

This fork adds multi-currency support to `EdisonACDC/car-costs`:

- **Currency selector** in the integration config flow: `CZK` (default), `EUR`, `GBP`.
- **Relaxed numeric limits**: purchase price / investment up to 5,000,000, annual costs up to 100,000, per-unit prices up to 100 — so CZK values are accepted.
- **Dynamic currency display**: HA monetary sensors, the Lovelace card (`custom:car-costs-card`) and the `/car_costs` web app follow the selected currency.
- **Czech translations** in `translations/cs.json`; English/German/Italian euro-specific wording was made currency-neutral.

### Using the fork in HACS

Add this repository as a custom Integration repository in HACS:
`https://github.com/ziat007/car-costs`

After installing/restarting Home Assistant, add the **Car Costs** integration and choose your currency. Add the card with:

```yaml
type: custom:car-costs-card
```

Receipt photos are stored in `/media/car_costs`. The web app is at `https://<your-ha-host>/car_costs`.

This is a fork; upstream changes from `EdisonACDC/car-costs` must be re-applied on top of the patches listed in `SYNC_FROM_UPSTREAM.md`.

## Hybrid / PHEV support (0.2.2)
- Select `vehicle_type` = ICE / PHEV / EV in the integration setup.
- Optional EV km and petrol km entity inputs let the integration use existing Home Assistant sensors (`sensor.ceed_ev_km_daily`, `sensor.ceed_petrol_km_daily`) for an accurate split.
- PHEV maths: petrol-only L/100 km, EV kWh/100 km, EV share %, fuel/electricity cost per 100 km.
- Home vs away charging is split, with a configurable away price.
- AI receipts can tag charge vs fuel and home vs public location.
- Card shows EV share, petrol-only consumption, EV consumption and cost split.
