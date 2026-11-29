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

## Valuta e veicoli ibridi (0.2.2)

- **Valuta selezionabile**: `EUR` (predefinito, così le installazioni esistenti non cambiano unità), `CZK` o `GBP`. Sensori monetari, card e web app seguono la valuta scelta. I limiti numerici sono adattati alle valute con valori più alti.
- Cambiare valuta aggiorna unità ed etichette, ma **non converte gli importi già registrati**: non esiste un tasso di cambio, quindi i valori storici restano quelli inseriti.
- **Traduzioni**: aggiunto il ceco; i testi inglese/tedesco/italiano non sono più legati all'euro.
- **Tipologia veicolo** (`ICE`, `PHEV`, `EV`) selezionabile in configurazione. Per i veicoli ibridi/EV puoi indicare sensori Home Assistant opzionali con i km elettrici e i km a benzina: il calcolo usa quei valori invece di stimarli.
- **Nuovi sensori** per ibridi: km elettrici, km a benzina, consumo benzina, consumo elettrico, quota EV, costo carburante/elettricità per 100 km, kWh e costo delle ricariche fuori casa.
- **Ricariche casa/fuori casa**: il prezzo fuori casa è configurabile; se non indichi il costo di una ricarica pubblica viene usato quel prezzo, altrimenti quello di casa.
- La card mostra i nuovi riquadri solo per veicoli `PHEV`/`EV`; per le auto `ICE` la visualizzazione resta quella di sempre.

## Renewal reminders (0.2.3)
- Days-until insurance / road tax / service sensors, based on the start date and annual cost fields.
- A persistent notification is created at midnight when a renewal is within 14 days.
- Hybrid technical sensors are diagnostic and disabled by default to keep the entity list clean.
