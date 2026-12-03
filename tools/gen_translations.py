"""Generate strings.json and translations/*.json for Car Costs."""

import json
import runpy
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "custom_components" / "car_costs"

CS = {
    "steps": {
        "user": ("Vaše nové auto", "Údaje o koupi. Investice ke splacení je kupní cena + vedlejší náklady − co dostanete za staré auto."),
        "energy": ("Elektřina a účtenky", "Volitelné: senzor energie zásuvky/wallboxu, kterým nabíjíte doma, a entita AI Task, která čte fotky účtenek."),
        "reference": ("Auto pro srovnání", "Staré auto: za každý ujetý km Car Costs spočítá, kolik by stálo palivo."),
        "fixed": ("Roční pevné náklady", "Daň, pojištění a údržba za rok pro obě auta. Nechte 0, pokud je nechcete srovnávat."),
    },
    "fields": {
        "name": "Název nového auta", "vehicle_type": "Typ nového auta", "currency": "Měna (jen jednotky a popisky: uložené částky se nepřepočítávají)",
        "purchase_price": "Kupní cena", "extra_investment": "Vedlejší náklady (wallbox, registrace…)",
        "start_date": "Datum začátku (převzetí)", "start_odometer": "Stav km při převzetí (0 = první hodnota senzoru)",
        "odometer_entity": "Senzor stavu kilometrů (např. MySkoda)", "show_panel": "Zobrazit Náklady na auto v bočním menu",
        "electricity_price": "Cena elektřiny doma", "electricity_price_entity": "Senzor ceny elektřiny (volitelný, nahrazuje cenu)",
        "home_energy_entity": "Senzor energie domácího nabíjení (kWh)", "ai_task_entity": "AI Task pro fotky účtenek",
        "away_price": "Cena veřejného nabíjení za kWh (volitelné, pro nabíjení bez částky)",
        "ev_consumption": "Spotřeba elektřiny (kWh/100 km) – pro odhad elektrických km, volitelné",
        "ev_km_entity": "Senzor elektrických km (volitelný, např. MySkoda)", "petrol_km_entity": "Senzor km na benzin/naftu (volitelný)",
        "ref_name": "Název starého auta", "ref_fuel": "Palivo", "ref_consumption": "Skutečná spotřeba",
        "ref_fuel_price": "Cena paliva", "ref_fuel_price_entity": "Senzor ceny paliva (volitelný)",
        "old_car_sale_price": "Prodejní cena starého auta",
        "new_tax": "Nové auto: daň / rok", "new_insurance": "Nové auto: pojištění / rok", "new_maintenance": "Nové auto: údržba / rok",
        "ref_tax": "Staré auto: daň / rok", "ref_insurance": "Staré auto: pojištění / rok", "ref_maintenance": "Staré auto: údržba / rok",
        "ref_repairs": "Očekávané opravy starého auta za rok (volitelné)", "new_depreciation": "Ztráta hodnoty nového auta za rok (volitelné)",
    },
    "fuel": {"diesel": "Nafta", "petrol": "Benzin", "lpg": "LPG", "cng": "CNG"},
    "vehicle_type": {"combustion": "Benzin / nafta", "phev": "Plug-in hybrid (PHEV)", "electric": "Elektromobil"},
    "location": {"home": "Doma", "public": "Veřejné / účtenka"},
    "sensors": {
        "km_driven": "Ujeté km", "fuel_liters": "Litry paliva", "electricity_kwh": "Elektřina kWh",
        "fuel_cost": "Náklady na palivo", "electricity_cost": "Náklady na elektřinu", "energy_cost": "Náklady na energii", "real_cost": "Skutečné náklady na ujeté km",
        "reference_cost": "Palivo starého auta (stejné km)", "energy_savings": "Úspora na energii",
        "fixed_cost_savings": "Úspora na pevných nákladech", "total_savings": "Celková úspora",
        "savings_per_month": "Úspora za měsíc", "investment": "Investice",
        "cost_per_100km": "Náklady na 100 km", "reference_cost_per_100km": "Staré auto na 100 km",
        "avg_fuel_consumption": "Průměrná spotřeba paliva", "amortization": "Splaceno",
        "break_even_date": "Datum návratnosti",
        "ev_km": "Elektrické km", "petrol_km": "Km na palivo", "petrol_consumption": "Spotřeba na km na palivo",
        "electric_consumption": "Spotřeba elektřiny", "ev_share": "Podíl elektřiny",
        "fuel_cost_per_100km": "Palivo na 100 km na palivo", "electricity_cost_per_100km": "Elektřina na 100 elektrických km",
    },
    "services": {
        "add_refuel": ("Přidat tankování", "Zaznamená tankování nového auta."),
        "add_charge": ("Přidat nabíjení", "Zaznamená nabíjení. Bez částky platí doma domácí cena a venku cena veřejného nabíjení, je-li nastavena."),
        "delete_entry": ("Smazat záznam", "Smaže záznam z deníku (i fotku účtenky)."),
        "update_entry": ("Upravit záznam", "Změní pole záznamu v deníku."),
        "scan_receipt": ("Načíst účtenku", "Přečte účtenku za palivo nebo nabíjení z fotky pomocí AI Task."),
    },
    "sfields": {
        "config_entry_id": ("Auto", "Potřeba jen při sledování více aut."),
        "liters": ("Litry", "Litry paliva."), "kwh": ("kWh", "Nabitá energie."),
        "total_cost": ("Celková cena", "Zaplacená částka v měně auta."), "odometer": ("Stav km", "Stav tachometru (volitelné)."),
        "date": ("Datum", "Datum (výchozí dnes)."), "station": ("Stanice", "Čerpací stanice nebo provozovatel."),
        "note": ("Poznámka", "Volný text."), "location": ("Místo", "Kde jste nabíjeli."),
        "entry_id": ("ID záznamu", "ID záznamu v deníku."), "image": ("Fotka", "Fotka účtenky."),
        "auto_add": ("Přidat automaticky", "Přidá záznam, pokud byla účtenka přečtena celá."),
    },
    "errors": {
        "entry_not_found": "Náklady na auto: auto nenalezeno.",
        "entry_required": "Náklady na auto: je nastaveno více aut, vyberte jedno.",
        "log_entry_not_found": "Náklady na auto: záznam nenalezen.",
    },
}


T = {
    "en": {
        "steps": {
            "user": ("Your new car", "Purchase data. The investment to pay back is purchase price + extra costs − what you get for the old car."),
            "energy": ("Electricity and receipts", "Optional: the energy sensor of the plug/wallbox you charge with at home, and the AI Task entity that reads receipt photos."),
            "reference": ("Car to compare with", "The old car: for every km you drive, Car Costs calculates what it would have cost in fuel."),
            "fixed": ("Yearly fixed costs", "Tax, insurance and maintenance per year, for both cars. Leave 0 if you do not want to compare them."),
        },
        "fields": {
            "vehicle_type": "Type of the new car", "currency": "Currency (units and labels only: saved amounts are not converted)", "away_price": "Public charging price per kWh (optional, for charges without an amount)", "ev_km_entity": "Electric km sensor (optional, e.g. MySkoda)", "petrol_km_entity": "Petrol/diesel km sensor (optional)", "ref_repairs": "Expected repairs of the old car per year (optional)", "new_depreciation": "Value loss of the new car per year (optional)",
            "name": "Name of the new car", "purchase_price": "Purchase price", "extra_investment": "Extra costs (wallbox, registration…)",
            "start_date": "Start date (delivery)", "start_odometer": "Odometer at delivery (0 = first reading of the sensor)",
            "odometer_entity": "Odometer sensor (e.g. MySkoda)", "show_panel": "Show Car Costs in the side menu", "electricity_price": "Electricity price at home",
            "electricity_price_entity": "Electricity price sensor (optional, overrides the price)",
            "home_energy_entity": "Home charging energy sensor (kWh)", "ai_task_entity": "AI Task for receipt photos",
            "ev_consumption": "Electric consumption (kWh/100 km) – for the estimate of electric km, optional",
            "ref_name": "Name of the old car", "ref_fuel": "Fuel", "ref_consumption": "Real consumption",
            "ref_fuel_price": "Fuel price", "ref_fuel_price_entity": "Fuel price sensor (e.g. Tankerkönig, optional)",
            "old_car_sale_price": "Sale price of the old car",
            "new_tax": "New car: road tax / year", "new_insurance": "New car: insurance / year", "new_maintenance": "New car: maintenance / year",
            "ref_tax": "Old car: road tax / year", "ref_insurance": "Old car: insurance / year", "ref_maintenance": "Old car: maintenance / year",
        },
        "fuel": {"diesel": "Diesel", "petrol": "Petrol", "lpg": "LPG", "cng": "CNG"},
        "vehicle_type": {"combustion": "Petrol / diesel", "phev": "Plug-in hybrid (PHEV)", "electric": "Electric"},
        "location": {"home": "Home", "public": "Public / receipt"},
        "sensors": {
            "ev_km": "Electric km", "petrol_km": "Petrol/diesel km", "petrol_consumption": "Consumption on petrol km", "electric_consumption": "Electric consumption", "ev_share": "Electric share", "fuel_cost_per_100km": "Fuel cost per 100 petrol km", "electricity_cost_per_100km": "Electricity cost per 100 electric km",
            "km_driven": "Km driven", "fuel_liters": "Fuel litres", "electricity_kwh": "Electricity kWh",
            "fuel_cost": "Fuel cost", "electricity_cost": "Electricity cost", "energy_cost": "Energy cost", "real_cost": "Real cost of the km driven",
            "reference_cost": "Old car fuel cost (same km)", "energy_savings": "Energy savings",
            "fixed_cost_savings": "Fixed cost savings", "total_savings": "Total savings",
            "savings_per_month": "Savings per month", "investment": "Investment",
            "cost_per_100km": "Cost per 100 km", "reference_cost_per_100km": "Old car cost per 100 km",
            "avg_fuel_consumption": "Average fuel consumption", "amortization": "Paid back",
            "break_even_date": "Break-even date",
        },
        "services": {
            "add_refuel": ("Add refuel", "Log a refuel of the new car."),
            "add_charge": ("Add charge", "Log a charge. Without a cost, home charges use the home electricity price and public ones the public charging price, if set."),
            "delete_entry": ("Delete entry", "Delete an entry from the log (and its receipt photo)."),
            "update_entry": ("Edit entry", "Change the fields of an entry in the log."),
            "scan_receipt": ("Scan receipt", "Read a fuel or charging receipt from a photo with AI Task."),
        },
        "sfields": {
            "config_entry_id": ("Car", "Needed only if you track more than one car."),
            "liters": ("Litres", "Litres of fuel."), "kwh": ("kWh", "Energy charged."),
            "total_cost": ("Total cost", "Amount paid, in the car's currency."), "odometer": ("Odometer", "Km on the odometer (optional)."),
            "date": ("Date", "Date of the refuel/charge (default today)."), "station": ("Station", "Station or operator."),
            "note": ("Note", "Free text."), "location": ("Location", "Where you charged."),
            "entry_id": ("Entry ID", "ID of the log entry."), "image": ("Photo", "Photo of the receipt."),
            "auto_add": ("Add automatically", "Add the entry if the receipt was read completely."),
        },
        "errors": {
            "entry_not_found": "Car Costs: car not found.",
            "entry_required": "Car Costs: more than one car is set up, choose which one.",
            "log_entry_not_found": "Car Costs: log entry not found.",
        },
    },
    "it": {
        "steps": {
            "user": ("La nuova auto", "Dati d'acquisto. L'investimento da recuperare è prezzo + spese extra − quanto ricavi dalla vecchia auto."),
            "energy": ("Corrente e scontrini", "Facoltativi: il sensore di energia della presa/wallbox con cui ricarichi a casa e l'entità AI Task che legge le foto degli scontrini."),
            "reference": ("Auto di confronto", "La vecchia auto: per ogni km che fai, Costi Auto calcola quanto avresti speso di carburante con lei."),
            "fixed": ("Costi fissi annuali", "Bollo, assicurazione e manutenzione all'anno per entrambe le auto. Lascia 0 se non vuoi confrontarli."),
        },
        "fields": {
            "vehicle_type": "Tipo della nuova auto", "currency": "Valuta (solo unità ed etichette: gli importi salvati non vengono convertiti)", "away_price": "Prezzo colonnina per kWh (facoltativo, per le ricariche senza importo)", "ev_km_entity": "Sensore km elettrici (facoltativo, es. MySkoda)", "petrol_km_entity": "Sensore km a benzina/diesel (facoltativo)", "ref_repairs": "Riparazioni previste della vecchia auto all'anno (facoltativo)", "new_depreciation": "Perdita di valore della nuova auto all'anno (facoltativo)",
            "name": "Nome della nuova auto", "purchase_price": "Prezzo d'acquisto", "extra_investment": "Spese extra (wallbox, immatricolazione…)",
            "start_date": "Data di inizio (consegna)", "start_odometer": "Km alla consegna (0 = prima lettura del sensore)",
            "odometer_entity": "Sensore contachilometri (es. MySkoda)", "show_panel": "Mostra \"Costi Auto\" nel menu laterale", "electricity_price": "Prezzo corrente di casa",
            "electricity_price_entity": "Sensore prezzo corrente (facoltativo, sostituisce il prezzo)",
            "home_energy_entity": "Sensore energia ricarica a casa (kWh)", "ai_task_entity": "AI Task per le foto degli scontrini",
            "ev_consumption": "Consumo elettrico (kWh/100 km) – per stimare i km in elettrico, facoltativo",
            "ref_name": "Nome della vecchia auto", "ref_fuel": "Carburante", "ref_consumption": "Consumo reale",
            "ref_fuel_price": "Prezzo carburante", "ref_fuel_price_entity": "Sensore prezzo carburante (es. Tankerkönig, facoltativo)",
            "old_car_sale_price": "Prezzo di vendita della vecchia auto",
            "new_tax": "Nuova auto: bollo / anno", "new_insurance": "Nuova auto: assicurazione / anno", "new_maintenance": "Nuova auto: manutenzione / anno",
            "ref_tax": "Vecchia auto: bollo / anno", "ref_insurance": "Vecchia auto: assicurazione / anno", "ref_maintenance": "Vecchia auto: manutenzione / anno",
        },
        "fuel": {"diesel": "Diesel", "petrol": "Benzina", "lpg": "GPL", "cng": "Metano"},
        "vehicle_type": {"combustion": "Benzina / diesel", "phev": "Ibrida plug-in (PHEV)", "electric": "Elettrica"},
        "location": {"home": "Casa", "public": "Colonnina / scontrino"},
        "sensors": {
            "ev_km": "Km elettrici", "petrol_km": "Km a benzina", "petrol_consumption": "Consumo sui km a benzina", "electric_consumption": "Consumo elettrico", "ev_share": "Quota elettrica", "fuel_cost_per_100km": "Costo benzina per 100 km a benzina", "electricity_cost_per_100km": "Costo corrente per 100 km elettrici",
            "km_driven": "Km percorsi", "fuel_liters": "Litri benzina", "electricity_kwh": "kWh corrente",
            "fuel_cost": "Spesa benzina", "electricity_cost": "Spesa corrente", "energy_cost": "Spesa energia", "real_cost": "Costo reale dei km fatti",
            "reference_cost": "Spesa vecchia auto (stessi km)", "energy_savings": "Risparmio carburante",
            "fixed_cost_savings": "Risparmio costi fissi", "total_savings": "Risparmio totale",
            "savings_per_month": "Risparmio al mese", "investment": "Investimento",
            "cost_per_100km": "Costo per 100 km", "reference_cost_per_100km": "Costo vecchia auto per 100 km",
            "avg_fuel_consumption": "Consumo medio benzina", "amortization": "Ammortizzato",
            "break_even_date": "Data di pareggio",
        },
        "services": {
            "add_refuel": ("Aggiungi rifornimento", "Registra un rifornimento della nuova auto."),
            "add_charge": ("Aggiungi ricarica", "Registra una ricarica. Senza costo, a casa usa il prezzo di casa e fuori casa il prezzo colonnina, se impostato."),
            "delete_entry": ("Elimina voce", "Elimina una voce dal registro (e la foto dello scontrino)."),
            "update_entry": ("Modifica voce", "Cambia i campi di una voce del registro."),
            "scan_receipt": ("Leggi scontrino", "Legge uno scontrino di carburante o ricarica da una foto con AI Task."),
        },
        "sfields": {
            "config_entry_id": ("Auto", "Serve solo se segui più di un'auto."),
            "liters": ("Litri", "Litri di carburante."), "kwh": ("kWh", "Energia caricata."),
            "total_cost": ("Costo totale", "Importo pagato, nella valuta dell'auto."), "odometer": ("Km", "Km del contachilometri (facoltativo)."),
            "date": ("Data", "Data del rifornimento/ricarica (predefinito oggi)."), "station": ("Distributore", "Distributore o gestore."),
            "note": ("Nota", "Testo libero."), "location": ("Luogo", "Dove hai ricaricato."),
            "entry_id": ("ID voce", "ID della voce del registro."), "image": ("Foto", "Foto dello scontrino."),
            "auto_add": ("Aggiungi in automatico", "Aggiunge la voce se lo scontrino è stato letto completamente."),
        },
        "errors": {
            "entry_not_found": "Costi Auto: auto non trovata.",
            "entry_required": "Costi Auto: ci sono più auto, scegli quale.",
            "log_entry_not_found": "Costi Auto: voce del registro non trovata.",
        },
    },
    "de": {
        "steps": {
            "user": ("Dein neues Auto", "Kaufdaten. Die Investition ist Kaufpreis + Nebenkosten − Verkaufserlös des alten Autos."),
            "energy": ("Strom und Belege", "Optional: der Energiesensor der Steckdose/Wallbox zum Laden zu Hause und die AI-Task-Entität, die Belegfotos liest."),
            "reference": ("Vergleichsauto", "Das alte Auto: für jeden gefahrenen km berechnet Car Costs, was es an Kraftstoff gekostet hätte."),
            "fixed": ("Jährliche Fixkosten", "Kfz-Steuer, Versicherung und Wartung pro Jahr für beide Autos. 0 lassen, wenn nicht verglichen werden soll."),
        },
        "fields": {
            "vehicle_type": "Art des neuen Autos", "currency": "Währung (nur Einheiten und Beschriftungen: gespeicherte Beträge werden nicht umgerechnet)", "away_price": "Ladesäulenpreis pro kWh (optional, für Ladungen ohne Betrag)", "ev_km_entity": "Sensor elektrische km (optional, z. B. MySkoda)", "petrol_km_entity": "Sensor Benzin-/Diesel-km (optional)", "ref_repairs": "Erwartete Reparaturen des alten Autos pro Jahr (optional)", "new_depreciation": "Wertverlust des neuen Autos pro Jahr (optional)",
            "name": "Name des neuen Autos", "purchase_price": "Kaufpreis", "extra_investment": "Nebenkosten (Wallbox, Zulassung…)",
            "start_date": "Startdatum (Übergabe)", "start_odometer": "Km-Stand bei Übergabe (0 = erster Sensorwert)",
            "odometer_entity": "Kilometerstand-Sensor (z. B. MySkoda)", "show_panel": "Autokosten im Seitenmenü anzeigen", "electricity_price": "Strompreis zu Hause",
            "electricity_price_entity": "Strompreis-Sensor (optional, ersetzt den Preis)",
            "home_energy_entity": "Energiesensor Laden zu Hause (kWh)", "ai_task_entity": "AI Task für Belegfotos",
            "ev_consumption": "Stromverbrauch (kWh/100 km) – für die Schätzung der elektrischen km, optional",
            "ref_name": "Name des alten Autos", "ref_fuel": "Kraftstoff", "ref_consumption": "Realer Verbrauch",
            "ref_fuel_price": "Kraftstoffpreis", "ref_fuel_price_entity": "Kraftstoffpreis-Sensor (z. B. Tankerkönig, optional)",
            "old_car_sale_price": "Verkaufspreis des alten Autos",
            "new_tax": "Neues Auto: Kfz-Steuer / Jahr", "new_insurance": "Neues Auto: Versicherung / Jahr", "new_maintenance": "Neues Auto: Wartung / Jahr",
            "ref_tax": "Altes Auto: Kfz-Steuer / Jahr", "ref_insurance": "Altes Auto: Versicherung / Jahr", "ref_maintenance": "Altes Auto: Wartung / Jahr",
        },
        "fuel": {"diesel": "Diesel", "petrol": "Benzin", "lpg": "Autogas", "cng": "Erdgas"},
        "vehicle_type": {"combustion": "Benzin / Diesel", "phev": "Plug-in-Hybrid (PHEV)", "electric": "Elektrisch"},
        "location": {"home": "Zu Hause", "public": "Öffentlich / Beleg"},
        "sensors": {
            "ev_km": "Elektrische km", "petrol_km": "Benzin-km", "petrol_consumption": "Verbrauch auf Benzin-km", "electric_consumption": "Stromverbrauch", "ev_share": "Elektrischer Anteil", "fuel_cost_per_100km": "Kraftstoffkosten pro 100 Benzin-km", "electricity_cost_per_100km": "Stromkosten pro 100 elektrische km",
            "km_driven": "Gefahrene km", "fuel_liters": "Liter Kraftstoff", "electricity_kwh": "Strom kWh",
            "fuel_cost": "Kraftstoffkosten", "electricity_cost": "Stromkosten", "energy_cost": "Energiekosten", "real_cost": "Echte Kosten der km",
            "reference_cost": "Kosten altes Auto (gleiche km)", "energy_savings": "Ersparnis Energie",
            "fixed_cost_savings": "Ersparnis Fixkosten", "total_savings": "Ersparnis gesamt",
            "savings_per_month": "Ersparnis pro Monat", "investment": "Investition",
            "cost_per_100km": "Kosten pro 100 km", "reference_cost_per_100km": "Altes Auto pro 100 km",
            "avg_fuel_consumption": "Durchschnittsverbrauch", "amortization": "Amortisiert",
            "break_even_date": "Break-even-Datum",
        },
        "services": {
            "add_refuel": ("Tankvorgang hinzufügen", "Einen Tankvorgang des neuen Autos erfassen."),
            "add_charge": ("Ladevorgang hinzufügen", "Einen Ladevorgang erfassen. Ohne Kosten gilt zu Hause der Strompreis, unterwegs der Ladesäulenpreis, falls gesetzt."),
            "delete_entry": ("Eintrag löschen", "Einen Eintrag aus dem Protokoll löschen (samt Belegfoto)."),
            "update_entry": ("Eintrag bearbeiten", "Felder eines Eintrags im Protokoll ändern."),
            "scan_receipt": ("Beleg scannen", "Einen Tank- oder Ladebeleg per Foto mit AI Task lesen."),
        },
        "sfields": {
            "config_entry_id": ("Auto", "Nur nötig, wenn mehrere Autos erfasst werden."),
            "liters": ("Liter", "Liter Kraftstoff."), "kwh": ("kWh", "Geladene Energie."),
            "total_cost": ("Gesamtkosten", "Bezahlter Betrag in der Währung des Autos."), "odometer": ("Km-Stand", "Kilometerstand (optional)."),
            "date": ("Datum", "Datum (Standard heute)."), "station": ("Tankstelle", "Tankstelle oder Anbieter."),
            "note": ("Notiz", "Freitext."), "location": ("Ort", "Wo geladen wurde."),
            "entry_id": ("Eintrags-ID", "ID des Eintrags."), "image": ("Foto", "Foto des Belegs."),
            "auto_add": ("Automatisch hinzufügen", "Eintrag hinzufügen, wenn der Beleg vollständig gelesen wurde."),
        },
        "errors": {
            "entry_not_found": "Car Costs: Auto nicht gefunden.",
            "entry_required": "Car Costs: mehrere Autos eingerichtet, bitte eines wählen.",
            "log_entry_not_found": "Car Costs: Eintrag nicht gefunden.",
        },
    },
}

T["cs"] = CS

# "My car" and the roles of its entities (labels shared with lang.py, which Python uses too)
_LANG = runpy.run_path(str(OUT / "lang.py"))["TEXTS"]
NEW = {
 "en": [
  [
   "My car",
   "Optional. Choose your car's device (from any car integration): Car Costs finds its entities, shows the “Car” tab and recognises charges. The battery capacity is the usable one, used to estimate the energy of a recognised charge. The keys and sources only concern the map: each source of prices can be switched off; its state is shown beside it."
  ],
  [
   "What was found on the car",
   "Found on the device:\n\n{found}\n\nCheck each role: change it, or empty it to switch it off. If no odometer sensor was set, the found one is proposed."
  ],
  [
   "Car device",
   "Usable battery capacity",
   "Fuel tank capacity (for the real cost of the km)",
   "Open Charge Map API key (optional, chargers where there is no national source)",
   "Tankerkönig API key (optional, fuel prices in Germany without the Tankerkönig integration)"
  ],
  [
   [
    "Latitude",
    "Where it happened (optional, for the map)."
   ],
   [
    "Longitude",
    "Where it happened (optional, for the map)."
   ]
  ]
 ],
 "it": [
  [
   "La mia auto",
   "Facoltativo. Scegli il dispositivo della tua auto (di qualsiasi integrazione auto): Costi Auto trova le sue entità, mostra la scheda «Auto» e riconosce le ricariche. La capacità è quella utile della batteria, serve a stimare l'energia di una ricarica riconosciuta. Chiavi e fonti riguardano solo la mappa: ogni fonte di prezzi si può spegnere; accanto c'è il suo stato."
  ],
  [
   "Cosa è stato trovato sull'auto",
   "Trovato sul dispositivo:\n\n{found}\n\nControlla ogni ruolo: puoi cambiarlo, o svuotarlo per spegnerlo. Se il contachilometri non era impostato, viene proposto quello trovato."
  ],
  [
   "Dispositivo dell'auto",
   "Capacità utile della batteria",
   "Capacità del serbatoio (per il costo reale dei km)",
   "Chiave API Open Charge Map (facoltativa, colonnine dove manca una fonte nazionale)",
   "Chiave API Tankerkönig (facoltativa, prezzi carburante in Germania senza l'integrazione Tankerkönig)"
  ],
  [
   [
    "Latitudine",
    "Dove è avvenuto (facoltativo, per la mappa)."
   ],
   [
    "Longitudine",
    "Dove è avvenuto (facoltativo, per la mappa)."
   ]
  ]
 ],
 "de": [
  [
   "Mein Auto",
   "Optional. Wähle das Gerät deines Autos (aus einer beliebigen Auto-Integration): Car Costs findet seine Entitäten, zeigt den Reiter „Auto“ und erkennt Ladevorgänge. Die Kapazität ist die nutzbare, damit wird die Energie eines erkannten Ladevorgangs geschätzt. Schlüssel und Quellen betreffen nur die Karte: Jede Preisquelle lässt sich abschalten; daneben steht ihr Zustand."
  ],
  [
   "Was am Auto gefunden wurde",
   "Am Gerät gefunden:\n\n{found}\n\nPrüfe jede Rolle: ändern, oder leeren zum Abschalten. War kein Kilometerzähler gesetzt, wird der gefundene vorgeschlagen."
  ],
  [
   "Gerät des Autos",
   "Nutzbare Batteriekapazität",
   "Tankinhalt (für die echten Kosten der km)",
   "API-Schlüssel Open Charge Map (optional, Ladesäulen ohne nationale Quelle)",
   "API-Schlüssel Tankerkönig (optional, Spritpreise in Deutschland ohne Tankerkönig-Integration)"
  ],
  [
   [
    "Breitengrad",
    "Wo es war (optional, für die Karte)."
   ],
   [
    "Längengrad",
    "Wo es war (optional, für die Karte)."
   ]
  ]
 ],
 "cs": [
  [
   "Moje auto",
   "Volitelné. Vyberte zařízení svého auta (z libovolné integrace): Car Costs najde jeho entity, zobrazí kartu „Auto“ a rozpozná nabíjení. Kapacita je využitelná kapacita baterie pro odhad energie rozpoznaného nabíjení. Klíče a zdroje se týkají jen mapy: každý zdroj cen lze vypnout; vedle je jeho stav."
  ],
  [
   "Co bylo na autě nalezeno",
   "Nalezeno na zařízení:\n\n{found}\n\nZkontrolujte každou roli: změňte ji, nebo ji vyprázdněte pro vypnutí. Pokud nebylo nastaveno počítadlo kilometrů, navrhne se nalezené."
  ],
  [
   "Zařízení auta",
   "Využitelná kapacita baterie",
   "Objem nádrže (pro skutečné náklady na km)",
   "Klíč API Open Charge Map (volitelný, nabíječky tam, kde není národní zdroj)",
   "Klíč API Tankerkönig (volitelný, ceny paliv v Německu bez integrace Tankerkönig)"
  ],
  [
   [
    "Zeměpisná šířka",
    "Kde to bylo (volitelné, pro mapu)."
   ],
   [
    "Zeměpisná délka",
    "Kde to bylo (volitelné, pro mapu)."
   ]
  ]
 ]
}
VEHICLE_FIELDS = ["car_device", "battery_capacity", "tank_capacity", "ocm_key", "tankerkoenig_key", "sources_on", "car_address"]
ROLE_FIELDS = [
    "odometer_entity", "image", "location", "battery", "charge_state", "charge_power", "charge_time", "motion", "last_trip",
    "range_electric", "range_fuel", "range_total", "fuel_level", "fuel_average", "trip_fuel_average", "electric_average", "outside_temperature", "climate",
    "charge_switch", "window_heating", "charge_limit", "lock", "honk_flash", "flash", "refresh",
    "plug", "locked", "last_update", "openings",
]
SOURCES_LABEL = {"en": "Sources of the map's prices", "it": "Fonti dei prezzi sulla mappa", "de": "Preisquellen der Karte", "cs": "Zdroje cen na mapě"}
ADDRESS_LABEL = {
    "en": "Show the approximate address of the parked car (sends its position to OpenStreetMap/Nominatim)",
    "it": "Mostra l'indirizzo approssimato dell'auto parcheggiata (invia la sua posizione a OpenStreetMap/Nominatim)",
    "de": "Ungefähre Adresse des geparkten Autos zeigen (sendet seine Position an OpenStreetMap/Nominatim)",
    "cs": "Zobrazit přibližnou adresu zaparkovaného auta (odešle jeho polohu do OpenStreetMap/Nominatim)",
}
BACKUP_LABEL = {
    "en": "Backup AI Task, asked while the first one is busy (optional)",
    "it": "AI Task di riserva, usato quando il primo è occupato (facoltativo)",
    "de": "Ersatz-AI-Task, wenn die erste ausgelastet ist (optional)",
    "cs": "Záložní AI Task, když je první vytížený (volitelné)",
}
for _code, (_vehicle, _roles, _fields, _places) in NEW.items():
    _fields.extend((SOURCES_LABEL[_code], ADDRESS_LABEL[_code]))
    T[_code]["fields"]["ai_task_backup"] = BACKUP_LABEL[_code]
    T[_code]["steps"]["vehicle"] = tuple(_vehicle)
    T[_code]["steps"]["roles"] = tuple(_roles)
    T[_code]["fields"].update(zip(VEHICLE_FIELDS, _fields))
    for _role in ROLE_FIELDS[1:]:
        T[_code]["fields"][_role] = _LANG[_code][f"role_{_role}"]
    T[_code]["sfields"]["latitude"] = tuple(_places[0])
    T[_code]["sfields"]["longitude"] = tuple(_places[1])

# how the car is paid (config_flow.py, payment.py)
PAYMENT = {
    "en": {
        "title": "Payment",
        "description": "Optional: how the car is paid. Instalments count as paid when their day comes. The first one defaults to a month after the start date. Down payment + instalments + balloon should equal price + extra costs (interest). No account or contract numbers.",
        "fields": ["Down payment", "Of it, paid with the old car", "Number of instalments", "Instalment", "Date of the first instalment", "Balloon payment at the end", "Of it, covered by the old car"],
        "payment_total": "Down payment + instalments + balloon = {paid}, but price + extra costs = {price}. Correct it, or send again to keep it.",
        "payment_old": "The old car covers {covered} here, but its sale price is {sale}. Correct it, or send again to keep it.",
        "service": ("Set the payment plan", "How the car is paid, the same as the options' Payment step."),
    },
    "it": {
        "title": "Pagamento",
        "description": "Facoltativo: come è stata pagata l'auto. Le rate risultano pagate quando arriva la loro data. La prima, se vuota, è un mese dopo la data di inizio. Anticipo + rate + maxi rata dovrebbero fare prezzo + spese extra (interessi). Nessun IBAN o numero di contratto.",
        "fields": ["Anticipo", "Di cui pagato con l'auto vecchia", "Numero di rate", "Importo della rata", "Data della prima rata", "Maxi rata finale", "Di cui già coperta dall'auto vecchia"],
        "payment_total": "Anticipo + rate + maxi rata = {paid}, ma prezzo + spese extra = {price}. Correggi, oppure invia di nuovo per lasciare così.",
        "payment_old": "Qui l'auto vecchia copre {covered}, ma il suo prezzo di vendita è {sale}. Correggi, oppure invia di nuovo per lasciare così.",
        "service": ("Imposta il piano di pagamento", "Come è pagata l'auto, come il passo Pagamento delle opzioni."),
    },
    "de": {
        "title": "Bezahlung",
        "description": "Optional: wie das Auto bezahlt wird. Raten gelten als bezahlt, wenn ihr Tag kommt. Ohne Datum liegt die erste einen Monat nach dem Startdatum. Anzahlung + Raten + Schlussrate sollten Preis + Zusatzkosten (Zinsen) ergeben. Keine Konto- oder Vertragsnummern.",
        "fields": ["Anzahlung", "Davon mit dem alten Auto bezahlt", "Anzahl der Raten", "Rate", "Datum der ersten Rate", "Schlussrate", "Davon durch das alte Auto gedeckt"],
        "payment_total": "Anzahlung + Raten + Schlussrate = {paid}, aber Preis + Zusatzkosten = {price}. Korrigiere es oder sende erneut, um es so zu lassen.",
        "payment_old": "Das alte Auto deckt hier {covered}, sein Verkaufspreis ist aber {sale}. Korrigiere es oder sende erneut, um es so zu lassen.",
        "service": ("Zahlungsplan setzen", "Wie das Auto bezahlt wird, wie der Schritt Bezahlung der Optionen."),
    },
    "cs": {
        "title": "Platba",
        "description": "Volitelné: jak se auto platí. Splátky se počítají jako zaplacené, když nastane jejich den. Bez data je první měsíc po datu začátku. Akontace + splátky + poslední splátka by měly dát cenu + další náklady (úroky). Žádná čísla účtů ani smluv.",
        "fields": ["Akontace", "Z toho zaplaceno starým autem", "Počet splátek", "Splátka", "Datum první splátky", "Závěrečná navýšená splátka", "Z toho kryto starým autem"],
        "payment_total": "Akontace + splátky + závěrečná splátka = {paid}, ale cena + další náklady = {price}. Opravte, nebo odešlete znovu a nechte tak.",
        "payment_old": "Staré auto zde kryje {covered}, ale jeho prodejní cena je {sale}. Opravte, nebo odešlete znovu a nechte tak.",
        "service": ("Nastavit splátkový plán", "Jak se auto platí, stejně jako krok Platba v možnostech."),
    },
}
PAY_FIELDS = ["pay_down", "pay_down_old", "pay_count", "pay_amount", "pay_first", "pay_balloon", "pay_balloon_old"]
for _code, _p in PAYMENT.items():
    T[_code]["steps"]["payment"] = (_p["title"], _p["description"])
    T[_code]["fields"].update(zip(PAY_FIELDS, _p["fields"]))
    T[_code]["sfields"].update({f: (label, label) for f, label in zip(PAY_FIELDS, _p["fields"])})
    T[_code]["services"]["set_payment_plan"] = _p["service"]
    T[_code]["flow_errors"] = {k: _p[k] for k in ("payment_total", "payment_old")}

# charging cards (cards.py)
CARDS = {'en': {'card': 'Charging card (its id)', 'card_network': 'Own network or another operator', 'current': 'AC or DC', 'duration_min': 'Plugged in (minutes)', 'penalty_per_min': 'Blocking fee per minute', 'grace_min': 'Minutes before the blocking fee', 'card_id': 'Card id (empty: a new card)', 'name': 'Name', 'network': 'Own network (names, comma separated)', 'monthly_fee': 'Monthly fee', 'price_ac': 'AC per kWh, own network', 'price_dc': 'DC per kWh, own network', 'roaming_ac': 'AC per kWh, other operators', 'roaming_dc': 'DC per kWh, other operators', 'penalty_ac': 'AC blocking fee per minute', 'grace_ac': 'AC minutes before it', 'penalty_dc': 'DC blocking fee per minute', 'grace_dc': 'DC minutes before it', 'since': 'Since (the fee counts from here)', 'default': 'The card I usually use', 'station': 'Charging station (name)', 'svc': {'set_charge_card': ('Add or change a charging card', 'Prices and fees of a card; only what is given changes.'), 'delete_charge_card': ('Delete a charging card', 'Charges made with it and past fees stay.'), 'set_station_penalty': ('Blocking fee of a station', 'Where a station asks its own blocking fee. Both empty: forget it.')}, 'err': {'card_not_found': 'This charging card does not exist.', 'card_name': 'The card needs a name.', 'card_limit': 'Too many cards.'}}, 'it': {'card': 'Tessera di ricarica (id)', 'card_network': 'Rete propria o altro gestore', 'current': 'AC o DC', 'duration_min': 'Collegata (minuti)', 'penalty_per_min': 'Penale di sosta al minuto', 'grace_min': 'Minuti di tolleranza', 'card_id': 'Id tessera (vuoto: nuova)', 'name': 'Nome', 'network': 'Rete propria (nomi separati da virgola)', 'monthly_fee': 'Canone mensile', 'price_ac': 'AC al kWh, rete propria', 'price_dc': 'DC al kWh, rete propria', 'roaming_ac': 'AC al kWh, altri gestori', 'roaming_dc': 'DC al kWh, altri gestori', 'penalty_ac': 'Penale AC al minuto', 'grace_ac': 'Tolleranza AC (minuti)', 'penalty_dc': 'Penale DC al minuto', 'grace_dc': 'Tolleranza DC (minuti)', 'since': 'Dal (il canone conta da qui)', 'default': 'La tessera che uso di solito', 'station': 'Colonnina (nome)', 'svc': {'set_charge_card': ('Aggiungi o modifica una tessera', 'Prezzi e canone di una tessera; cambia solo ciò che indichi.'), 'delete_charge_card': ('Elimina una tessera', 'Le ricariche fatte e i canoni passati restano.'), 'set_station_penalty': ('Penale di una colonnina', 'Dove una colonnina ha la sua penale. Entrambi vuoti: dimenticala.')}, 'err': {'card_not_found': 'Questa tessera non esiste.', 'card_name': 'La tessera deve avere un nome.', 'card_limit': 'Troppe tessere.'}}, 'de': {'card': 'Ladekarte (ID)', 'card_network': 'Eigenes Netz oder anderer Betreiber', 'current': 'AC oder DC', 'duration_min': 'Angesteckt (Minuten)', 'penalty_per_min': 'Blockiergebühr pro Minute', 'grace_min': 'Minuten vor der Gebühr', 'card_id': 'Karten-ID (leer: neue Karte)', 'name': 'Name', 'network': 'Eigenes Netz (Namen, mit Komma)', 'monthly_fee': 'Grundgebühr pro Monat', 'price_ac': 'AC je kWh, eigenes Netz', 'price_dc': 'DC je kWh, eigenes Netz', 'roaming_ac': 'AC je kWh, andere Betreiber', 'roaming_dc': 'DC je kWh, andere Betreiber', 'penalty_ac': 'AC-Blockiergebühr pro Minute', 'grace_ac': 'AC Minuten davor', 'penalty_dc': 'DC-Blockiergebühr pro Minute', 'grace_dc': 'DC Minuten davor', 'since': 'Seit (ab hier zählt die Grundgebühr)', 'default': 'Meine übliche Karte', 'station': 'Ladestation (Name)', 'svc': {'set_charge_card': ('Ladekarte anlegen oder ändern', 'Preise und Gebühr einer Karte; nur Angegebenes ändert sich.'), 'delete_charge_card': ('Ladekarte löschen', 'Ladungen und frühere Gebühren bleiben.'), 'set_station_penalty': ('Blockiergebühr einer Station', 'Wo eine Station ihre eigene Gebühr hat. Beides leer: vergessen.')}, 'err': {'card_not_found': 'Diese Ladekarte gibt es nicht.', 'card_name': 'Die Karte braucht einen Namen.', 'card_limit': 'Zu viele Karten.'}}, 'cs': {'card': 'Nabíjecí karta (ID)', 'card_network': 'Vlastní síť nebo jiný provozovatel', 'current': 'AC nebo DC', 'duration_min': 'Připojeno (minuty)', 'penalty_per_min': 'Poplatek za blokování za minutu', 'grace_min': 'Minuty před poplatkem', 'card_id': 'ID karty (prázdné: nová)', 'name': 'Název', 'network': 'Vlastní síť (názvy oddělené čárkou)', 'monthly_fee': 'Měsíční poplatek', 'price_ac': 'AC za kWh, vlastní síť', 'price_dc': 'DC za kWh, vlastní síť', 'roaming_ac': 'AC za kWh, jiní provozovatelé', 'roaming_dc': 'DC za kWh, jiní provozovatelé', 'penalty_ac': 'AC poplatek za minutu', 'grace_ac': 'AC minuty před ním', 'penalty_dc': 'DC poplatek za minutu', 'grace_dc': 'DC minuty před ním', 'since': 'Od (od tohoto data běží poplatek)', 'default': 'Karta, kterou obvykle používám', 'station': 'Nabíjecí stanice (název)', 'svc': {'set_charge_card': ('Přidat nebo upravit kartu', 'Ceny a poplatek karty; mění se jen uvedené.'), 'delete_charge_card': ('Smazat kartu', 'Nabíjení a minulé poplatky zůstávají.'), 'set_station_penalty': ('Poplatek za blokování stanice', 'Pro stanici s vlastním poplatkem. Obojí prázdné: zapomenout.')}, 'err': {'card_not_found': 'Tato karta neexistuje.', 'card_name': 'Karta potřebuje název.', 'card_limit': 'Příliš mnoho karet.'}}}
CARD_FIELDS = ['card', 'card_network', 'current', 'duration_min', 'penalty_per_min', 'grace_min']
CARD_SERVICE_FIELDS = ['card_id', 'name', 'network', 'monthly_fee', 'price_ac', 'price_dc', 'roaming_ac', 'roaming_dc', 'penalty_ac', 'grace_ac', 'penalty_dc', 'grace_dc', 'since', 'default', 'active']
for _code, _c in CARDS.items():
    T[_code]["sfields"].update({k: (v, v) for k, v in _c.items() if k not in ("svc", "err")})
    T[_code]["services"].update(_c["svc"])
    T[_code]["errors"].update(_c["err"])

FIELDS_BY_STEP = {
    "user": ["name", "vehicle_type", "currency", "purchase_price", "extra_investment", "start_date", "start_odometer", "odometer_entity", "show_panel"],
    "energy": ["electricity_price", "electricity_price_entity", "home_energy_entity", "away_price", "ev_consumption", "ev_km_entity", "petrol_km_entity", "ai_task_entity", "ai_task_backup"],
    "payment": PAY_FIELDS,
    "reference": ["ref_name", "ref_fuel", "ref_consumption", "ref_fuel_price", "ref_fuel_price_entity", "old_car_sale_price"],
    "fixed": ["new_tax", "new_insurance", "new_maintenance", "ref_tax", "ref_insurance", "ref_maintenance", "ref_repairs", "new_depreciation"],
    "vehicle": VEHICLE_FIELDS,
    "roles": ROLE_FIELDS,
}
EXTRA_SFIELDS = {
    "en": (("Tank level after", "Tank level right after this refuel, in % (optional)."),
           ("Phone latitude", "Used only if the car's position is unknown (today, away from home)."),
           ("Phone longitude", "Used only if the car's position is unknown (today, away from home).")),
    "it": (("Serbatoio dopo", "Livello del serbatoio subito dopo il rifornimento, in % (facoltativo)."),
           ("Latitudine del telefono", "Usata solo se la posizione dell'auto non è nota (oggi, fuori casa)."),
           ("Longitudine del telefono", "Usata solo se la posizione dell'auto non è nota (oggi, fuori casa).")),
    "de": (("Tankstand danach", "Tankstand direkt nach dem Tanken in % (optional)."),
           ("Breitengrad des Handys", "Nur verwendet, wenn die Position des Autos unbekannt ist (heute, unterwegs)."),
           ("Längengrad des Handys", "Nur verwendet, wenn die Position des Autos unbekannt ist (heute, unterwegs).")),
    "cs": (("Stav nádrže po", "Stav nádrže hned po tankování v % (volitelné)."),
           ("Šířka telefonu", "Použije se jen, když poloha auta není známa (dnes, mimo domov)."),
           ("Délka telefonu", "Použije se jen, když poloha auta není známa (dnes, mimo domov).")),
}
ACTIVE_CARD = {
    "en": ("Active", "A card switched off is left out of the map, the calculations and the notices."),
    "it": ("Attiva", "Una tessera spenta non compare nella mappa, nei calcoli e negli avvisi."),
    "de": ("Aktiv", "Eine ausgeschaltete Karte fehlt auf der Karte, in Berechnungen und Hinweisen."),
    "cs": ("Aktivní", "Vypnutá karta se nezobrazuje na mapě, ve výpočtech ani v upozorněních."),
}
for _code, _active in ACTIVE_CARD.items():
    T[_code]["sfields"]["active"] = _active
for _code, _extra in EXTRA_SFIELDS.items():
    T[_code]["sfields"].update(zip(("level_after", "phone_latitude", "phone_longitude"), _extra))

SERVICE_FIELDS = {
    "set_payment_plan": ["config_entry_id", *PAY_FIELDS],
    "add_refuel": ["config_entry_id", "liters", "total_cost", "odometer", "date", "station", "note", "image", "latitude", "longitude", "phone_latitude", "phone_longitude", "level_after"],
    "add_charge": ["config_entry_id", "kwh", "total_cost", "location", "odometer", "date", "station", "note", "image", "latitude", "longitude", "phone_latitude", "phone_longitude"],
    "delete_entry": ["config_entry_id", "entry_id"],
    "update_entry": ["config_entry_id", "entry_id", "liters", "kwh", "total_cost", "location", "odometer", "date", "station", "note", "image", "latitude", "longitude", "level_after"],
    "scan_receipt": ["config_entry_id", "image", "auto_add"],
}


for _service in ("add_charge", "update_entry"):
    SERVICE_FIELDS[_service] = [*SERVICE_FIELDS[_service], *CARD_FIELDS]
SERVICE_FIELDS["set_charge_card"] = ["config_entry_id", *CARD_SERVICE_FIELDS]
SERVICE_FIELDS["delete_charge_card"] = ["config_entry_id", "card_id"]
SERVICE_FIELDS["set_station_penalty"] = ["config_entry_id", "station", "penalty_per_min", "grace_min"]

def build(t: dict) -> dict:
    def step(sid: str, flow_sid: str) -> dict:
        title, desc = t["steps"][sid]
        return {"title": title, "description": desc, "data": {f: t["fields"][f] for f in FIELDS_BY_STEP[sid]}}

    config_steps = {s: step(s, s) for s in FIELDS_BY_STEP}
    options_steps = {("init" if s == "user" else s): step(s, s) for s in FIELDS_BY_STEP}
    return {
        "config": {"step": config_steps, "error": t["flow_errors"]},
        "options": {"step": options_steps, "error": t["flow_errors"]},
        "selector": {
            "fuel": {"options": t["fuel"]},
            "vehicle_type": {"options": t["vehicle_type"]},
            "location": {"options": t["location"]},
        },
        "entity": {"sensor": {k: {"name": v} for k, v in t["sensors"].items()}},
        "services": {
            sid: {
                "name": t["services"][sid][0],
                "description": t["services"][sid][1],
                "fields": {f: {"name": t["sfields"][f][0], "description": t["sfields"][f][1]} for f in fields},
            }
            for sid, fields in SERVICE_FIELDS.items()
        },
        "exceptions": {k: {"message": v} for k, v in t["errors"].items()},
    }


(OUT / "translations").mkdir(exist_ok=True)
for lang, t in T.items():
    (OUT / "translations" / f"{lang}.json").write_text(json.dumps(build(t), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
(OUT / "strings.json").write_text(json.dumps(build(T["en"]), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("ok")
