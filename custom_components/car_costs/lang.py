"""Texts Home Assistant shows or sends from Python, in Home Assistant's own language.

The languages are those of ``LANGS``; any other one gets English. (Entity names, services and the
setup screens are translated by Home Assistant itself, from ``translations/``.)
"""

from __future__ import annotations

from homeassistant.core import HomeAssistant

LANGS = ("en", "it", "de", "cs")

TEXTS: dict[str, dict[str, str]] = {
    "en": {
        "app_name": "Car Costs",
        "request": "New phone “{name}” wants access – code {code}",
        "accept": "Accept",
        "reject": "Reject",
        "open_panel": "Open the Car Costs panel",
        "phone_linked": "Phone linked: {name} ({label})",
        "phone": "Phone",
        "car_not_found": "Car Costs: car not found.",
        "missing_file": "Missing file",
        "file_too_large": "File too large",
        "file_not_allowed": "File not allowed or missing: {path}",
        "ai_missing": "AI Task is not set up. Add an AI integration (OpenAI, Google Gemini, "
        "Anthropic, Ollama with a vision model…) and choose it in the Car Costs options.",
        "ai_no_data": "The AI did not return structured data",
        "ai_busy": "The service that reads receipts is busy. Try again in a few minutes.",
        "ai_quota_maybe": "If it goes on, check the quota of your AI account.",
        "ai_quota": (
            "The quota of the AI service is used up. Check the plan and billing of your AI "
            "account (e.g. Google AI Studio), or choose another AI Task in the settings of "
            "Car Costs."
        ),
        "ai_key": (
            "The AI service refuses the key. In Home Assistant open Settings → Devices & "
            "services → your AI integration and enter a valid key."
        ),
        "ai_failed": (
            "The receipt could not be read. In Home Assistant check your AI integration "
            "(Settings → Devices & services) and the AI Task chosen in Car Costs; the details"
            " are in the log."
        ),
        "photo_gone": "This photo is no longer waiting.",
        "nothing_found": "Nothing recognised on this device: choose the entities by hand.",
        "charge_done_noprice": ("Charge finished: {kwh} kWh, price not known – add the receipt."),
        "charge_unseen": ("I saw a charge on {date} but not how much: enter the receipt."),
        "charge_waiting": ("The charge of {date} ({kwh} kWh) is still to be confirmed."),
        "pdf_not_kept": ("A PDF is read but not kept: attach a photo."),
        "pdf_hint": ("If your AI service cannot read PDFs, send a screenshot of the receipt."),
        "charge_done": "Charge finished: {kwh} kWh – add the receipt?",
        "add_receipt": "Add receipt",
        "charge_ok": "That's fine",
        "penalty_soon": (
            "{station}: the blocking fee starts in {min} minutes ({fee} per minute with "
            "{card}). Unplug the car."
        ),
        "penalty_started": (
            "{station}: the blocking fee has started ({fee} per minute with {card}). Unplug "
            "the car."
        ),
        "unplug_full": "{station}: the battery is at its charge limit ({level} %). Unplug the car.",
        "unplug_done": "{station}: charging has ended at {level} %. Unplug the car.",
        "unplug_ended": "{station}: charging has ended. Unplug the car.",
        "a_charger": "Charging station",
        "arrival_scan": "Are you at the {station} charging station? 📷 Scan the QR for next time",
        "arrival_start": "You are at the {station} charging station: start charging",
        "start_pay": "⚡ Start and pay",
        "scan_qr": "📷 Scan the QR",
        "arrival_point": "You are at the {station} charging station: {point} – ⚡ Start and pay",
        "arrival_free": "also free: {points}",
        "src_fuel": "fuel",
        "src_charger": "chargers",
        "src_everywhere": "everywhere",
        "src_ok": "ok at {time}",
        "src_error": "error at {time}",
        "src_needs_key": "needs a key",
        "src_bad_key": "invalid OCM key",
        "src_off": "off",
        "src_loading": "loading",
        "decimal": ".",
        "role_image": "Picture",
        "role_location": "Position",
        "role_odometer": "Odometer",
        "role_battery": "Battery",
        "role_charge_state": "Charging state",
        "role_charge_power": "Charging power",
        "role_charge_time": "Time left to charge",
        "role_range_electric": "Electric range",
        "role_range_fuel": "Fuel range",
        "role_range_total": "Total range",
        "role_fuel_level": "Fuel level",
        "role_fuel_average": "Average fuel consumption (board computer)",
        "role_trip_fuel_average": "Average fuel consumption of the last trip",
        "role_trip_km": "Distance of the last trip (car's counter)",
        "role_trip_time": "Driving time of the last trip",
        "role_electric_average": "Average electric consumption (board computer)",
        "role_outside_temperature": "Outside temperature",
        "role_climate": "Air conditioning",
        "role_charge_switch": "Charging switch",
        "role_window_heating": "Window heating",
        "role_charge_limit": "Charge limit",
        "role_lock": "Lock",
        "role_honk_flash": "Horn and lights",
        "role_flash": "Flash lights",
        "role_refresh": "Refresh data",
        "role_motion": "Car in motion (driving)",
        "role_last_trip": "End of the last trip (time)",
        "role_last_update": "Car's last update (time)",
        "role_plug": "Charging cable",
        "role_locked": "Locked",
        "role_openings": "Doors and windows",
    },
    "it": {
        "app_name": "Costi Auto",
        "request": "Nuovo telefono «{name}» vuole accedere – codice {code}",
        "accept": "Accetta",
        "reject": "Rifiuta",
        "open_panel": "Apri il pannello Costi Auto",
        "phone_linked": "Telefono collegato: {name} ({label})",
        "phone": "Telefono",
        "car_not_found": "Costi Auto: auto non trovata.",
        "missing_file": "Manca il file",
        "file_too_large": "File troppo grande",
        "file_not_allowed": "File non consentito o mancante: {path}",
        "ai_missing": "AI Task non è configurata. Aggiungi un'integrazione AI (OpenAI, Google "
        "Gemini, Anthropic, Ollama con un modello vision…) e scegliela nelle opzioni di Car Costs.",
        "ai_no_data": "L'AI non ha restituito dati strutturati",
        "ai_busy": "Il servizio che legge gli scontrini è occupato. Riprova tra qualche minuto.",
        "ai_quota_maybe": "Se continua, controlla la quota del tuo account AI.",
        "ai_quota": (
            "La quota del servizio AI è finita. Controlla piano e fatturazione del tuo "
            "account AI (per esempio Google AI Studio), oppure scegli un altro AI Task nelle "
            "impostazioni di Car Costs."
        ),
        "ai_key": (
            "Il servizio AI rifiuta la chiave. In Home Assistant apri Impostazioni → "
            "Dispositivi e servizi → la tua integrazione AI e inserisci una chiave valida."
        ),
        "ai_failed": (
            "Non è stato possibile leggere lo scontrino. In Home Assistant controlla "
            "l'integrazione AI (Impostazioni → Dispositivi e servizi) e l'AI Task scelto in "
            "Car Costs; i dettagli sono nel registro."
        ),
        "photo_gone": "Questa foto non è più in attesa.",
        "nothing_found": "Niente riconosciuto su questo dispositivo: scegli le entità a mano.",
        "charge_done_noprice": (
            "Ricarica finita: {kwh} kWh, prezzo non noto – aggiungi lo scontrino."
        ),
        "charge_unseen": (
            "Ho visto una ricarica il {date}, ma non di quanto: inserisci lo scontrino."
        ),
        "charge_waiting": ("La ricarica del {date} ({kwh} kWh) è ancora da confermare."),
        "pdf_not_kept": ("Un PDF viene letto ma non conservato: allega una foto."),
        "pdf_hint": ("Se il tuo servizio AI non legge i PDF, manda una schermata della ricevuta."),
        "charge_done": "Ricarica finita: {kwh} kWh – aggiungi lo scontrino?",
        "add_receipt": "Aggiungi scontrino",
        "charge_ok": "Va bene così",
        "penalty_soon": (
            "{station}: tra {min} minuti inizia la penale di sosta ({fee} al minuto con "
            "{card}). Stacca l'auto."
        ),
        "penalty_started": (
            "{station}: la penale di sosta è iniziata ({fee} al minuto con {card}). Stacca l'auto."
        ),
        "unplug_full": "{station}: batteria al limite di carica ({level} %). Stacca l'auto.",
        "unplug_done": "{station}: ricarica terminata al {level} %. Stacca l'auto.",
        "unplug_ended": "{station}: ricarica terminata. Stacca l'auto.",
        "a_charger": "Colonnina",
        "arrival_scan": "Sei alla colonnina {station}? 📷 Scansiona il QR per la prossima volta",
        "arrival_start": "Sei alla colonnina {station}: avvia la ricarica",
        "start_pay": "⚡ Avvia e paga",
        "scan_qr": "📷 Scansiona il QR",
        "arrival_point": "Sei alla colonnina {station}: {point} – ⚡ Avvia e paga",
        "arrival_free": "liberi anche: {points}",
        "src_fuel": "carburante",
        "src_charger": "colonnine",
        "src_everywhere": "ovunque",
        "src_ok": "ok alle {time}",
        "src_error": "errore alle {time}",
        "src_needs_key": "serve chiave",
        "src_bad_key": "chiave OCM non valida",
        "src_off": "spenta",
        "src_loading": "in scaricamento",
        "decimal": ",",
        "role_image": "Immagine",
        "role_location": "Posizione",
        "role_odometer": "Contachilometri",
        "role_battery": "Batteria",
        "role_charge_state": "Stato di carica",
        "role_charge_power": "Potenza di carica",
        "role_charge_time": "Tempo di ricarica rimanente",
        "role_range_electric": "Autonomia elettrica",
        "role_range_fuel": "Autonomia a carburante",
        "role_range_total": "Autonomia totale",
        "role_fuel_level": "Livello carburante",
        "role_fuel_average": "Consumo medio di carburante (computer di bordo)",
        "role_trip_fuel_average": "Consumo medio di carburante dell'ultimo viaggio",
        "role_trip_km": "Km dell'ultimo viaggio (contatore dell'auto)",
        "role_trip_time": "Tempo di guida dell'ultimo viaggio",
        "role_electric_average": "Consumo medio elettrico (computer di bordo)",
        "role_outside_temperature": "Temperatura esterna",
        "role_climate": "Climatizzatore",
        "role_charge_switch": "Interruttore ricarica",
        "role_window_heating": "Sbrinamento finestrini",
        "role_charge_limit": "Limite di carica",
        "role_lock": "Serratura",
        "role_honk_flash": "Clacson e luci",
        "role_flash": "Lampeggio",
        "role_refresh": "Aggiorna dati",
        "role_motion": "Auto in movimento",
        "role_last_trip": "Fine dell'ultimo viaggio (orario)",
        "role_last_update": "Ultimo aggiornamento dell'auto (orario)",
        "role_plug": "Cavo di ricarica",
        "role_locked": "Bloccata",
        "role_openings": "Porte e finestrini",
    },
    "de": {
        "app_name": "Autokosten",
        "request": "Neues Handy „{name}“ möchte zugreifen – Code {code}",
        "accept": "Annehmen",
        "reject": "Ablehnen",
        "open_panel": "Panel Autokosten öffnen",
        "phone_linked": "Handy verbunden: {name} ({label})",
        "phone": "Handy",
        "car_not_found": "Autokosten: Auto nicht gefunden.",
        "missing_file": "Datei fehlt",
        "file_too_large": "Datei zu groß",
        "file_not_allowed": "Datei nicht erlaubt oder nicht vorhanden: {path}",
        "ai_missing": "AI Task ist nicht eingerichtet. Füge eine KI-Integration hinzu (OpenAI, "
        "Google Gemini, Anthropic, Ollama mit Vision-Modell…) und wähle sie in den "
        "Car-Costs-Optionen.",
        "ai_no_data": "Die KI hat keine strukturierten Daten geliefert",
        "ai_busy": (
            "Der Dienst, der Belege liest, ist ausgelastet. Versuche es in ein paar Minuten erneut."
        ),
        "ai_quota_maybe": "Wenn es so bleibt, prüfe das Kontingent deines KI-Kontos.",
        "ai_quota": (
            "Das Kontingent des KI-Dienstes ist aufgebraucht. Prüfe Tarif und Abrechnung "
            "deines KI-Kontos (z. B. Google AI Studio) oder wähle in Car Costs eine andere AI"
            " Task."
        ),
        "ai_key": (
            "Der KI-Dienst lehnt den Schlüssel ab. Öffne in Home Assistant Einstellungen → "
            "Geräte & Dienste → deine KI-Integration und trage einen gültigen Schlüssel ein."
        ),
        "ai_failed": (
            "Der Beleg konnte nicht gelesen werden. Prüfe in Home Assistant deine "
            "KI-Integration (Einstellungen → Geräte & Dienste) und die in Car Costs gewählte "
            "AI Task; Details stehen im Protokoll."
        ),
        "photo_gone": "Dieses Foto wartet nicht mehr.",
        "nothing_found": "Auf diesem Gerät nichts erkannt: Wähle die Entitäten von Hand.",
        "charge_done_noprice": ("Laden beendet: {kwh} kWh, Preis unbekannt – Beleg hinzufügen."),
        "charge_unseen": ("Am {date} wurde geladen, aber wie viel ist unklar: Beleg eintragen."),
        "charge_waiting": ("Die Ladung vom {date} ({kwh} kWh) ist noch zu bestätigen."),
        "pdf_not_kept": ("Eine PDF wird gelesen, aber nicht aufbewahrt: bitte ein Foto anhängen."),
        "pdf_hint": ("Falls dein KI-Dienst keine PDFs liest, sende einen Screenshot des Belegs."),
        "charge_done": "Laden beendet: {kwh} kWh – Beleg hinzufügen?",
        "add_receipt": "Beleg hinzufügen",
        "charge_ok": "Passt so",
        "penalty_soon": (
            "{station}: In {min} Minuten beginnt die Blockiergebühr ({fee} pro Minute mit "
            "{card}). Bitte abstecken."
        ),
        "penalty_started": (
            "{station}: Die Blockiergebühr läuft ({fee} pro Minute mit {card}). Bitte abstecken."
        ),
        "unplug_full": "{station}: Akku an der Ladegrenze ({level} %). Bitte abstecken.",
        "unplug_done": "{station}: Laden bei {level} % beendet. Bitte abstecken.",
        "unplug_ended": "{station}: Laden beendet. Bitte abstecken.",
        "a_charger": "Ladesäule",
        "arrival_scan": (
            "Bist du an der Ladesäule {station}? 📷 Scanne den QR-Code für das nächste Mal"
        ),
        "arrival_start": "Du bist an der Ladesäule {station}: Laden starten",
        "start_pay": "⚡ Starten und bezahlen",
        "scan_qr": "📷 QR-Code scannen",
        "arrival_point": "Du bist an der Ladesäule {station}: {point} – ⚡ Starten und bezahlen",
        "arrival_free": "auch frei: {points}",
        "src_fuel": "Kraftstoff",
        "src_charger": "Ladesäulen",
        "src_everywhere": "überall",
        "src_ok": "ok um {time}",
        "src_error": "Fehler um {time}",
        "src_needs_key": "Schlüssel nötig",
        "src_bad_key": "OCM-Schlüssel ungültig",
        "src_off": "aus",
        "src_loading": "wird geladen",
        "decimal": ",",
        "role_image": "Bild",
        "role_location": "Position",
        "role_odometer": "Kilometerzähler",
        "role_battery": "Batterie",
        "role_charge_state": "Ladestatus",
        "role_charge_power": "Ladeleistung",
        "role_charge_time": "Restliche Ladezeit",
        "role_range_electric": "Elektrische Reichweite",
        "role_range_fuel": "Reichweite Kraftstoff",
        "role_range_total": "Gesamtreichweite",
        "role_fuel_level": "Tankstand",
        "role_fuel_average": "Durchschnittsverbrauch Kraftstoff (Bordcomputer)",
        "role_trip_fuel_average": "Durchschnittsverbrauch der letzten Fahrt",
        "role_trip_km": "Strecke der letzten Fahrt (Zähler des Autos)",
        "role_trip_time": "Fahrzeit der letzten Fahrt",
        "role_electric_average": "Durchschnittsverbrauch Strom (Bordcomputer)",
        "role_outside_temperature": "Außentemperatur",
        "role_climate": "Klimaanlage",
        "role_charge_switch": "Ladeschalter",
        "role_window_heating": "Scheibenheizung",
        "role_charge_limit": "Ladegrenze",
        "role_lock": "Schloss",
        "role_honk_flash": "Hupe und Licht",
        "role_flash": "Lichthupe",
        "role_refresh": "Daten aktualisieren",
        "role_motion": "Auto in Bewegung (Fahrt)",
        "role_last_trip": "Ende der letzten Fahrt (Zeit)",
        "role_last_update": "Letzte Aktualisierung des Autos (Zeit)",
        "role_plug": "Ladekabel",
        "role_locked": "Verriegelt",
        "role_openings": "Türen und Fenster",
    },
    "cs": {
        "app_name": "Náklady na auto",
        "request": "Nový telefon „{name}“ žádá o přístup – kód {code}",
        "accept": "Přijmout",
        "reject": "Odmítnout",
        "open_panel": "Otevřít panel Náklady na auto",
        "phone_linked": "Telefon připojen: {name} ({label})",
        "phone": "Telefon",
        "car_not_found": "Náklady na auto: auto nenalezeno.",
        "missing_file": "Chybí soubor",
        "file_too_large": "Soubor je příliš velký",
        "file_not_allowed": "Soubor není povolen nebo chybí: {path}",
        "ai_missing": "AI Task není nastaven. Přidejte integraci AI (OpenAI, Google Gemini, "
        "Anthropic, Ollama s vision modelem…) a vyberte ji v možnostech Car Costs.",
        "ai_no_data": "AI nevrátila strukturovaná data",
        "ai_busy": "Služba, která čte účtenky, je vytížená. Zkuste to znovu za pár minut.",
        "ai_quota_maybe": "Pokud to potrvá, zkontrolujte kvótu svého AI účtu.",
        "ai_quota": (
            "Kvóta AI služby je vyčerpaná. Zkontrolujte tarif a fakturaci svého AI účtu "
            "(např. Google AI Studio) nebo v Car Costs zvolte jiný AI Task."
        ),
        "ai_key": (
            "AI služba odmítá klíč. V Home Assistantu otevřete Nastavení → Zařízení a služby "
            "→ svou AI integraci a zadejte platný klíč."
        ),
        "ai_failed": (
            "Účtenku se nepodařilo přečíst. V Home Assistantu zkontrolujte AI integraci "
            "(Nastavení → Zařízení a služby) a AI Task zvolený v Car Costs; podrobnosti jsou "
            "v protokolu."
        ),
        "photo_gone": "Tato fotka už nečeká.",
        "nothing_found": "Na tomto zařízení nic nerozpoznáno: vyberte entity ručně.",
        "charge_done_noprice": ("Nabíjení dokončeno: {kwh} kWh, cena neznámá – přidejte účtenku."),
        "charge_unseen": ("Dne {date} proběhlo nabíjení, ale není jasné kolik: zadejte účtenku."),
        "charge_waiting": ("Nabíjení z {date} ({kwh} kWh) stále čeká na potvrzení."),
        "pdf_not_kept": ("PDF se přečte, ale neuchovává: přiložte fotku."),
        "pdf_hint": ("Pokud vaše AI služba neumí číst PDF, pošlete snímek obrazovky účtenky."),
        "charge_done": "Nabíjení dokončeno: {kwh} kWh – přidat účtenku?",
        "add_receipt": "Přidat účtenku",
        "charge_ok": "V pořádku",
        "penalty_soon": (
            "{station}: za {min} minut začne poplatek za blokování ({fee} za minutu s kartou "
            "{card}). Odpojte auto."
        ),
        "penalty_started": (
            "{station}: poplatek za blokování běží ({fee} za minutu s kartou {card}). Odpojte auto."
        ),
        "unplug_full": "{station}: baterie je na limitu nabíjení ({level} %). Odpojte auto.",
        "unplug_done": "{station}: nabíjení skončilo na {level} %. Odpojte auto.",
        "unplug_ended": "{station}: nabíjení skončilo. Odpojte auto.",
        "a_charger": "Nabíjecí stanice",
        "arrival_scan": "Jste u nabíječky {station}? 📷 Naskenujte QR kód pro příště",
        "arrival_start": "Jste u nabíječky {station}: spusťte nabíjení",
        "start_pay": "⚡ Spustit a zaplatit",
        "scan_qr": "📷 Naskenovat QR",
        "arrival_point": "Jste u nabíječky {station}: {point} – ⚡ Spustit a zaplatit",
        "arrival_free": "volné také: {points}",
        "src_fuel": "paliva",
        "src_charger": "nabíječky",
        "src_everywhere": "všude",
        "src_ok": "ok v {time}",
        "src_error": "chyba v {time}",
        "src_needs_key": "potřebuje klíč",
        "src_bad_key": "neplatný klíč OCM",
        "src_off": "vypnuto",
        "src_loading": "stahuje se",
        "decimal": ",",
        "role_image": "Obrázek",
        "role_location": "Poloha",
        "role_odometer": "Počítadlo kilometrů",
        "role_battery": "Baterie",
        "role_charge_state": "Stav nabíjení",
        "role_charge_power": "Nabíjecí výkon",
        "role_charge_time": "Zbývající čas nabíjení",
        "role_range_electric": "Elektrický dojezd",
        "role_range_fuel": "Dojezd na palivo",
        "role_range_total": "Celkový dojezd",
        "role_fuel_level": "Stav paliva",
        "role_fuel_average": "Průměrná spotřeba paliva (palubní počítač)",
        "role_trip_fuel_average": "Průměrná spotřeba poslední jízdy",
        "role_trip_km": "Vzdálenost poslední jízdy (počítadlo auta)",
        "role_trip_time": "Doba poslední jízdy",
        "role_electric_average": "Průměrná spotřeba elektřiny (palubní počítač)",
        "role_outside_temperature": "Venkovní teplota",
        "role_climate": "Klimatizace",
        "role_charge_switch": "Spínač nabíjení",
        "role_window_heating": "Vyhřívání oken",
        "role_charge_limit": "Limit nabití",
        "role_lock": "Zámek",
        "role_honk_flash": "Klakson a světla",
        "role_flash": "Bliknutí světly",
        "role_refresh": "Aktualizovat data",
        "role_motion": "Auto v pohybu (jízda)",
        "role_last_trip": "Konec poslední jízdy (čas)",
        "role_last_update": "Poslední aktualizace auta (čas)",
        "role_plug": "Nabíjecí kabel",
        "role_locked": "Zamčeno",
        "role_openings": "Dveře a okna",
    },
}


def language(hass: HomeAssistant) -> str:
    """Home Assistant's language (Settings → System → General), or English."""
    code = (hass.config.language or "en")[:2].lower()
    return code if code in LANGS else "en"


def text(hass: HomeAssistant, key: str, **values: str) -> str:
    return TEXTS[language(hass)][key].format(**values)


def number(hass: HomeAssistant, value: float) -> str:
    """A number as it is written in Home Assistant's language: 12,4 or 12.4."""
    return f"{value:.1f}".replace(".", text(hass, "decimal"))


# 0.5.0rc9: the notice of a cheap refuel or charge near the car (refuel_alert.py)
for _lang, _texts in {
    "en": {
        "alert_battery": "Battery {level} % · {place} {km} km · {prices}",
        "alert_tank": "Tank {level} % · {place} {km} km · {grade} {price} €",
        "alert_home": "at home: {price} €/kWh",
        "alert_go": "📍 Take me there",
        "alert_open": "Open in Car Costs",
        "grade_e10": "Super E10",
        "grade_e5": "Super E5",
        "grade_diesel": "Diesel",
    },
    "it": {
        "alert_battery": "Batteria {level} % · {place} {km} km · {prices}",
        "alert_tank": "Serbatoio {level} % · {place} {km} km · {grade} {price} €",
        "alert_home": "a casa: {price} €/kWh",
        "alert_go": "📍 Portami qui",
        "alert_open": "Apri in Costi Auto",
        "grade_e10": "Super E10",
        "grade_e5": "Super E5",
        "grade_diesel": "Diesel",
    },
    "de": {
        "alert_battery": "Akku {level} % · {place} {km} km · {prices}",
        "alert_tank": "Tank {level} % · {place} {km} km · {grade} {price} €",
        "alert_home": "zu Hause: {price} €/kWh",
        "alert_go": "📍 Dorthin navigieren",
        "alert_open": "In Autokosten öffnen",
        "grade_e10": "Super E10",
        "grade_e5": "Super E5",
        "grade_diesel": "Diesel",
    },
    "cs": {
        "alert_battery": "Baterie {level} % · {place} {km} km · {prices}",
        "alert_tank": "Nádrž {level} % · {place} {km} km · {grade} {price} €",
        "alert_home": "doma: {price} €/kWh",
        "alert_go": "📍 Navigovat sem",
        "alert_open": "Otevřít v Nákladech auta",
        "grade_e10": "Super E10",
        "grade_e5": "Super E5",
        "grade_diesel": "Nafta",
    },
}.items():
    TEXTS[_lang].update(_texts)
