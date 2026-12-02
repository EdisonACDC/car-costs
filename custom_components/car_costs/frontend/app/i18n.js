/* Languages (it, de, en, cs), currency and number/date formatting for the Car Costs web app.
 *
 * The language is Home Assistant's: the profile language of the user inside the panel, the system
 * language (sent by /api/car_costs/app/) on a linked phone. Never the phone's own. A language chosen
 * by hand in Settings is kept on this device only. Anything not translated is English. */

const LOCALES = { it: "it-IT", de: "de-DE", en: "en-GB", cs: "cs-CZ" };
export const LANGS = ["it", "de", "en", "cs"];
export const LANG_NAMES = { it: "Italiano", de: "Deutsch", en: "English", cs: "Čeština" };
const SYMBOLS = { EUR: "€", CZK: "Kč", GBP: "£" };
const LANG_KEY = "car_costs_lang";      // chosen by hand
const HA_KEY = "car_costs_ha_lang";     // Home Assistant's, as last told to this phone

const DICT = {
  it: {
    app_name: "Costi Auto",
    nav_overview: "Panoramica", nav_log: "Registro", nav_charts: "Grafici", nav_settings: "Impostazioni",
    login_title: "{app}", login_text: "Accedi con il tuo utente di Home Assistant per vedere i costi della tua auto.",
    login_btn: "Accedi a Home Assistant", retry: "Riprova",
    unreachable: "Home Assistant non raggiungibile", no_integration: "Car Costs non è configurato in Home Assistant",
    s_phone: "App sul telefono", ph_intro: "Il telefono chiede l'accesso e tu confermi qui o dalla notifica. Non serve nessun account di Home Assistant.", ph_connect: "Collega un telefono", ph_list: "Telefoni collegati", ph_none: "Nessun telefono collegato.",
    ph_name: "Nome del telefono", ph_name_ph: "iPhone Marius", ph_cars: "Auto visibili", ph_perm: "Permessi", ph_view: "Solo vedere", ph_add: "Vedere e aggiungere", ph_edit: "Vedere, aggiungere e modificare",
    ph_make: "Genera il link", ph_scan_title: "Inquadra il QR", ph_scan: "Apri la fotocamera del telefono e inquadra il codice. Il link vale 24 ore e si usa una volta sola.", ph_share: "Condividi", ph_done: "Fatto",
    ph_last: "ultimo accesso", ph_never: "mai", ph_new: "Nuovo telefono", ph_unlink: "Scollega", ph_unlink_q: "Scollegare {name}?", ph_unlink_text: "Smetterà di funzionare subito.", ph_unlinked: "Telefono scollegato",
    ph_pending: "In attesa del telefono", ph_cancel: "Annulla link", ph_show: "Mostra link", ph_need_name: "Scrivi un nome per il telefono", ph_need_car: "Scegli almeno un'auto", ph_no_url: "Home Assistant non ha un indirizzo da mettere nel link.",
    phone_local: "Funziona solo in casa: manca un indirizzo esterno (Nabu Casa o URL esterno di Home Assistant).", phone_copy: "Copia", phone_copied: "Link copiato",
    hello_title: "Prima auto aggiunta", hello_text: "Ecco la tua panoramica. Vuoi la stessa app sul telefono? Si collega con un QR, senza account.", hello_later: "Più tardi",
    no_cars: "A questo telefono non è stata data nessuna auto. Cambia i permessi dal pannello {app}.",
    req_title: "Richiedi l'accesso", req_text: "Premi «Richiedi l'accesso»: sul telefono di Home Assistant arriva una notifica da confermare.", req_name: "Nome del telefono", req_go: "Richiedi l'accesso", req_phone: "Telefono",
    req_wait_title: "Conferma su Home Assistant", req_wait: "Conferma sul telefono di Home Assistant – codice:", req_code: "Codice", req_cancel: "Annulla", req_retry: "Riprova", req_other: "Altri modi",
    req_rejected: "La richiesta è stata rifiutata.", req_expired: "La richiesta è scaduta: nessuno l'ha confermata.", req_off: "Questo telefono è stato scollegato. Chiedi di nuovo l'accesso.", req_many: "Troppe richieste: riprova fra poco.", req_error: "Non è stato possibile inviare la richiesta.",
    ph_qr_title: "Collega il telefono", ph_qr_text: "Inquadra il QR col telefono, aggiungi alla schermata Home, apri l'icona e conferma la notifica.", ph_req_title: "Richieste in attesa", ph_accept: "Accetta", ph_reject: "Rifiuta", ph_expires: "scade tra", ph_decide_title: "Accetta {name}",
    ph_notify: "Notifica le richieste a", ph_notify_none: "Nessuna app Companion trovata: restano la notifica persistente e questo pannello.", ph_other: "Altri modi", ph_other_text: "Un link con un codice monouso, per chi non ha l'app Companion.", ph_log: "Ultimi eventi", ph_accepted: "Telefono collegato", ph_rejected: "Richiesta rifiutata",
    ph_ev_created: "richiesta", ph_ev_approved: "accettata", ph_ev_rejected: "rifiutata", ph_ev_expired: "scaduta", ph_ev_cancelled: "annullata",
    link_title: "Serve un collegamento", link_text: "Copia il link dal pannello {app} di Home Assistant e premi «Incolla il link».", link_paste: "Incolla il link", link_go: "Collega",
    link_bad: "Il collegamento non è valido o è scaduto. Creane uno nuovo dal pannello.", link_off: "Questo telefono è stato scollegato. Serve un nuovo collegamento dal pannello {app}.", link_wait: "Ho collegato il telefono…",
    install_title: "Metti l'app sulla schermata Home", install_ios: "In Safari tocca Condividi ⬆︎, poi «Aggiungi alla schermata Home». Poi apri l'icona e conferma la richiesta sul telefono di Home Assistant.", install_android: "Apri il menu ⋮ di Chrome e scegli «Installa app».", install_btn: "Installa app", install_continue: "Continua nel browser",
    welcome_title: "Benvenuto in {app}", welcome_text: "Aggiungi la tua auto: in quattro passi scopri quanto costa davvero e quando si ripaga.", welcome_btn: "Aggiungi la prima auto",
    offline: "offline", loading: "Caricamento…",
    since: "dal {date}", days_one: "{n} giorno", days_other: "{n} giorni",
    repaid: "ripagato", saved: "Risparmiato", on_invested: "su {amount} investiti",
    breakeven: "pareggio ~ {when}", breakeven_reached: "pareggio raggiunto 🎉", breakeven_unknown: "pareggio non ancora prevedibile",
    same_km: "Stessi {km} km", per100: "{a} /100 km invece di {b}", ev_share: "~{pct}% dei km in elettrico (stima)",
    tile_fuel: "benzina", tile_power: "corrente", tile_fixed: "costi fissi", tile_month: "al mese",
    tile_fuel_sub: "{l} L · {c} L/100", tile_power_sub: "{kwh} kWh", of_home: "di cui casa {kwh} kWh",
    spend_month: "Spesa al mese", legend_new: "{name}", legend_old: "{name}",
    last_moves: "Ultimi movimenti", all: "Tutti", no_moves: "Ancora nessun movimento. Tocca ＋ per iniziare.",
    f_all: "Tutto", f_fuel: "Benzina", f_charges: "Ricariche", f_home: "Casa", search: "Cerca distributore", month_total: "Totale",
    refuel: "Rifornimento", charge: "Ricarica", charge_home: "Ricarica a casa", from_meter: "presa",
    today: "Oggi", yesterday: "Ieri", nothing_found: "Nessun risultato",
    detail_receipt: "Scontrino", detail_zoom: "Tocca per ingrandire",
    edit: "Modifica", delete: "Elimina", cancel: "Annulla", close: "Chiudi", save: "Salva",
    confirm_delete: "Eliminare questa voce?", confirm_delete_text: "Verrà eliminata anche la foto dello scontrino. L'azione non si può annullare.",
    deleted: "Voce eliminata", saved_toast: "Salvato ✓", save_error: "Non riesco a salvare: {msg}",
    add_title: "Aggiungi", add_scan: "Scontrino", add_scan_sub: "Scatta o scegli una foto, la leggo io",
    add_refuel: "Rifornimento", add_refuel_sub: "Benzina o diesel, a mano", add_charge: "Ricarica", add_charge_sub: "Casa o colonnina, a mano",
    scanning: "Sto leggendo lo scontrino…", scan_pick: "Scegli una foto", scan_check: "Controlla i dati letti",
    scan_missing: "Mancano alcuni dati: completali qui sotto.", scan_hint_read: "letto dallo scontrino",
    no_ai_title: "AI non configurata",
    no_ai_text: "Per leggere gli scontrini serve un'integrazione AI in Home Assistant (OpenAI, Google Gemini, Anthropic o Ollama con modello vision). Aggiungila, poi scegli l'entità AI Task nelle opzioni di Car Costs.",
    ai_failed: "Non sono riuscito a leggere lo scontrino", enter_manual: "Inserisci a mano",
    f_date: "Data", f_station: "Distributore", f_liters: "Litri", f_kwh: "kWh", f_total: "Totale {cur}", f_total_opt: "Costo {cur} (facoltativo)",
    f_km: "Km (facoltativo)", f_note: "Nota", f_place: "Dove", place_home: "Casa", place_public: "Colonnina",
    f_fuel_name: "Prodotto", price_l: "{p} {cur}/L", price_kwh: "{p} {cur}/kWh", home_cost_hint: "Vuoto = {price} {cur}/kWh di casa",
    err_required: "Controlla i campi in rosso",
    source_receipt: "da scontrino", source_manual: "a mano",
    range_3: "3 mesi", range_12: "12 mesi", range_all: "Tutto",
    ch_spend: "Spesa al mese", ch_cum: "Risparmio cumulato", ch_per100: "{cur}/100 km nel tempo", ch_split: "Benzina e corrente",
    ch_progress: "{x} di {y} ({p}%)", ch_goal: "investimento {amount}", ch_no_data: "Servono ancora alcuni giorni di dati",
    legend_fuel: "Benzina", legend_public: "Colonnina", legend_home: "Casa", total: "totale",
    s_car: "Auto seguita", s_prices: "Prezzi attuali", s_power: "Corrente ({cur}/kWh)", s_ref_fuel: "{fuel} vecchia auto ({cur}/L)",
    s_edit_ha: "Modifica in Home Assistant", s_language: "Lingua", s_auto: "Automatica", s_logout: "Esci", s_version: "Versione",
    s_prices_note: "I prezzi si cambiano nelle opzioni dell'integrazione.", s_about: "Informazioni",
    fuel_diesel: "Diesel", fuel_petrol: "Benzina", fuel_lpg: "GPL", fuel_cng: "Metano",
    s_auto_lang: "Automatica (lingua di Home Assistant)",
    ev_share_real: "{pct}% dei km in elettrico", petrol_real: "{c} L/100 sui km a benzina", electric_real: "{c} kWh/100 km elettrici",
    away_cost_hint: "Vuoto = {price} {cur}/kWh colonnina",
    incl_title: "Cosa è incluso", incl_energy: "Carburante e ricariche registrati, più la ricarica a casa letta dalla presa.",
    incl_ref: "Per gli stessi km: il carburante che avrebbe usato {ref}.",
    incl_fixed: "Bollo, assicurazione e manutenzione all'anno di entrambe le auto; se impostate, riparazioni previste della vecchia e perdita di valore della nuova.",
    incl_invest: "Investimento = prezzo d'acquisto + spese extra − vendita della vecchia auto.",
    incl_not: "Non incluso: interessi di un finanziamento, parcheggi, pedaggi, multe, gomme o guasti non inseriti nei costi annuali.",
    incl_with: "Nel calcolo adesso: {list}.", incl_repairs: "riparazioni previste", incl_depreciation: "perdita di valore",
    err_invalid: "Dati non validi", err_forbidden: "Non consentito a questo telefono", err_slow_down: "Troppe richieste: riprova fra poco", err_not_found: "Non trovato", err_too_many: "Troppi telefoni o richieste", err_too_large: "File troppo grande", err_unknown: "Telefono non collegato",
    ptr_pull: "Trascina per aggiornare",
  },
  de: {
    app_name: "Autokosten",
    nav_overview: "Übersicht", nav_log: "Protokoll", nav_charts: "Diagramme", nav_settings: "Einstellungen",
    login_title: "{app}", login_text: "Melde dich mit deinem Home-Assistant-Benutzer an, um die Kosten deines Autos zu sehen.",
    login_btn: "Bei Home Assistant anmelden", retry: "Erneut versuchen",
    unreachable: "Home Assistant nicht erreichbar", no_integration: "Car Costs ist in Home Assistant nicht eingerichtet",
    s_phone: "App auf dem Handy", ph_intro: "Das Handy fragt den Zugriff an und du bestätigst hier oder in der Benachrichtigung. Kein Home-Assistant-Konto nötig.", ph_connect: "Handy verbinden", ph_list: "Verbundene Handys", ph_none: "Kein Handy verbunden.",
    ph_name: "Name des Handys", ph_name_ph: "iPhone Marius", ph_cars: "Sichtbare Autos", ph_perm: "Rechte", ph_view: "Nur ansehen", ph_add: "Ansehen und hinzufügen", ph_edit: "Ansehen, hinzufügen und ändern",
    ph_make: "Link erzeugen", ph_scan_title: "QR-Code scannen", ph_scan: "Öffne die Kamera des Handys und scanne den Code. Der Link gilt 24 Stunden und nur einmal.", ph_share: "Teilen", ph_done: "Fertig",
    ph_last: "zuletzt", ph_never: "nie", ph_new: "Neues Handy", ph_unlink: "Trennen", ph_unlink_q: "{name} trennen?", ph_unlink_text: "Es funktioniert sofort nicht mehr.", ph_unlinked: "Handy getrennt",
    ph_pending: "Wartet auf das Handy", ph_cancel: "Link abbrechen", ph_show: "Link zeigen", ph_need_name: "Gib dem Handy einen Namen", ph_need_car: "Wähle mindestens ein Auto", ph_no_url: "Home Assistant hat keine Adresse für den Link.",
    phone_local: "Funktioniert nur zu Hause: Es gibt keine externe Adresse (Nabu Casa oder externe URL von Home Assistant).", phone_copy: "Kopieren", phone_copied: "Link kopiert",
    hello_title: "Erstes Auto hinzugefügt", hello_text: "Das ist deine Übersicht. Willst du dieselbe App auf dem Handy? Sie wird mit einem QR-Code verbunden, ohne Konto.", hello_later: "Später",
    no_cars: "Diesem Handy wurde kein Auto freigegeben. Ändere die Rechte im Panel {app}.",
    req_title: "Zugriff anfragen", req_text: "Tippe auf „Zugriff anfragen“: Auf dem Handy von Home Assistant kommt eine Benachrichtigung zur Bestätigung.", req_name: "Name des Handys", req_go: "Zugriff anfragen", req_phone: "Handy",
    req_wait_title: "In Home Assistant bestätigen", req_wait: "Bestätige auf dem Handy von Home Assistant – Code:", req_code: "Code", req_cancel: "Abbrechen", req_retry: "Nochmal", req_other: "Andere Wege",
    req_rejected: "Die Anfrage wurde abgelehnt.", req_expired: "Die Anfrage ist abgelaufen: Niemand hat sie bestätigt.", req_off: "Dieses Handy wurde getrennt. Frage den Zugriff erneut an.", req_many: "Zu viele Anfragen: Versuche es gleich noch einmal.", req_error: "Die Anfrage konnte nicht gesendet werden.",
    ph_qr_title: "Handy verbinden", ph_qr_text: "Scanne den QR-Code mit dem Handy, lege die App auf den Home-Bildschirm, öffne das Symbol und bestätige die Benachrichtigung.", ph_req_title: "Offene Anfragen", ph_accept: "Annehmen", ph_reject: "Ablehnen", ph_expires: "läuft ab in", ph_decide_title: "{name} annehmen",
    ph_notify: "Anfragen melden an", ph_notify_none: "Keine Companion-App gefunden: Es bleiben die dauerhafte Benachrichtigung und dieses Panel.", ph_other: "Andere Wege", ph_other_text: "Ein Link mit Einmal-Code, für alle ohne Companion-App.", ph_log: "Letzte Ereignisse", ph_accepted: "Handy verbunden", ph_rejected: "Anfrage abgelehnt",
    ph_ev_created: "Anfrage", ph_ev_approved: "angenommen", ph_ev_rejected: "abgelehnt", ph_ev_expired: "abgelaufen", ph_ev_cancelled: "abgebrochen",
    link_title: "Verbindung nötig", link_text: "Kopiere den Link aus dem Panel {app} von Home Assistant und tippe auf „Link einfügen“.", link_paste: "Link einfügen", link_go: "Verbinden",
    link_bad: "Der Link ist ungültig oder abgelaufen. Erzeuge im Panel einen neuen.", link_off: "Dieses Handy wurde getrennt. Du brauchst einen neuen Link aus dem Panel {app}.", link_wait: "Handy wird verbunden…",
    install_title: "App auf den Home-Bildschirm legen", install_ios: "Tippe in Safari auf Teilen ⬆︎, dann auf „Zum Home-Bildschirm“. Öffne danach das Symbol und bestätige die Anfrage auf dem Handy von Home Assistant.", install_android: "Öffne das Menü ⋮ von Chrome und wähle „App installieren“.", install_btn: "App installieren", install_continue: "Im Browser fortfahren",
    welcome_title: "Willkommen bei {app}", welcome_text: "Füge dein Auto hinzu: in vier Schritten siehst du, was es wirklich kostet und wann es sich bezahlt macht.", welcome_btn: "Erstes Auto hinzufügen",
    offline: "offline", loading: "Laden…",
    since: "seit {date}", days_one: "{n} Tag", days_other: "{n} Tage",
    repaid: "amortisiert", saved: "Gespart", on_invested: "bei {amount} Investition",
    breakeven: "Break-even ~ {when}", breakeven_reached: "Break-even erreicht 🎉", breakeven_unknown: "Break-even noch nicht absehbar",
    same_km: "Gleiche {km} km", per100: "{a} /100 km statt {b}", ev_share: "~{pct}% der km elektrisch (Schätzung)",
    tile_fuel: "Benzin", tile_power: "Strom", tile_fixed: "Fixkosten", tile_month: "pro Monat",
    tile_fuel_sub: "{l} L · {c} L/100", tile_power_sub: "{kwh} kWh", of_home: "davon zu Hause {kwh} kWh",
    spend_month: "Ausgaben pro Monat", legend_new: "{name}", legend_old: "{name}",
    last_moves: "Letzte Buchungen", all: "Alle", no_moves: "Noch keine Buchungen. Tippe auf ＋, um zu starten.",
    f_all: "Alle", f_fuel: "Benzin", f_charges: "Laden", f_home: "Zu Hause", search: "Tankstelle suchen", month_total: "Summe",
    refuel: "Tanken", charge: "Laden", charge_home: "Laden zu Hause", from_meter: "Steckdose",
    today: "Heute", yesterday: "Gestern", nothing_found: "Nichts gefunden",
    detail_receipt: "Beleg", detail_zoom: "Zum Vergrößern tippen",
    edit: "Bearbeiten", delete: "Löschen", cancel: "Abbrechen", close: "Schließen", save: "Speichern",
    confirm_delete: "Diesen Eintrag löschen?", confirm_delete_text: "Das Belegfoto wird ebenfalls gelöscht. Das kann nicht rückgängig gemacht werden.",
    deleted: "Eintrag gelöscht", saved_toast: "Gespeichert ✓", save_error: "Speichern nicht möglich: {msg}",
    add_title: "Hinzufügen", add_scan: "Beleg", add_scan_sub: "Foto aufnehmen oder wählen, ich lese es",
    add_refuel: "Tanken", add_refuel_sub: "Benzin oder Diesel, manuell", add_charge: "Laden", add_charge_sub: "Zu Hause oder Säule, manuell",
    scanning: "Ich lese den Beleg…", scan_pick: "Foto wählen", scan_check: "Gelesene Daten prüfen",
    scan_missing: "Einige Daten fehlen: bitte unten ergänzen.", scan_hint_read: "vom Beleg gelesen",
    no_ai_title: "KI nicht eingerichtet",
    no_ai_text: "Zum Lesen von Belegen braucht Home Assistant eine KI-Integration (OpenAI, Google Gemini, Anthropic oder Ollama mit Vision-Modell). Füge sie hinzu und wähle dann die AI-Task-Entität in den Car-Costs-Optionen.",
    ai_failed: "Der Beleg konnte nicht gelesen werden", enter_manual: "Manuell eingeben",
    f_date: "Datum", f_station: "Tankstelle", f_liters: "Liter", f_kwh: "kWh", f_total: "Gesamt {cur}", f_total_opt: "Kosten {cur} (optional)",
    f_km: "Km (optional)", f_note: "Notiz", f_place: "Wo", place_home: "Zu Hause", place_public: "Säule",
    f_fuel_name: "Produkt", price_l: "{p} {cur}/L", price_kwh: "{p} {cur}/kWh", home_cost_hint: "Leer = {price} {cur}/kWh Haushaltsstrom",
    err_required: "Rot markierte Felder prüfen",
    source_receipt: "vom Beleg", source_manual: "manuell",
    range_3: "3 Monate", range_12: "12 Monate", range_all: "Alles",
    ch_spend: "Ausgaben pro Monat", ch_cum: "Kumulierte Ersparnis", ch_per100: "{cur}/100 km im Zeitverlauf", ch_split: "Benzin und Strom",
    ch_progress: "{x} von {y} ({p}%)", ch_goal: "Investition {amount}", ch_no_data: "Es fehlen noch einige Tage an Daten",
    legend_fuel: "Benzin", legend_public: "Säule", legend_home: "Zu Hause", total: "gesamt",
    s_car: "Verfolgtes Auto", s_prices: "Aktuelle Preise", s_power: "Strom ({cur}/kWh)", s_ref_fuel: "{fuel} altes Auto ({cur}/L)",
    s_edit_ha: "In Home Assistant ändern", s_language: "Sprache", s_auto: "Automatisch", s_logout: "Abmelden", s_version: "Version",
    s_prices_note: "Preise ändert man in den Optionen der Integration.", s_about: "Info",
    fuel_diesel: "Diesel", fuel_petrol: "Benzin", fuel_lpg: "Autogas", fuel_cng: "Erdgas",
    s_auto_lang: "Automatisch (Sprache von Home Assistant)",
    ev_share_real: "{pct}% der km elektrisch", petrol_real: "{c} L/100 auf Benzin-km", electric_real: "{c} kWh/100 elektrische km",
    away_cost_hint: "Leer = {price} {cur}/kWh an der Ladesäule",
    incl_title: "Was ist enthalten", incl_energy: "Erfasste Tank- und Ladevorgänge, dazu das Laden zu Hause laut Steckdose.",
    incl_ref: "Für die gleichen km: der Kraftstoff, den {ref} verbraucht hätte.",
    incl_fixed: "Steuer, Versicherung und Wartung pro Jahr für beide Autos; falls gesetzt, erwartete Reparaturen des alten und Wertverlust des neuen Autos.",
    incl_invest: "Investition = Kaufpreis + Nebenkosten − Verkauf des alten Autos.",
    incl_not: "Nicht enthalten: Kreditzinsen, Parken, Maut, Bußgelder, Reifen oder Defekte, die nicht in den Jahreskosten stehen.",
    incl_with: "Aktuell in der Rechnung: {list}.", incl_repairs: "erwartete Reparaturen", incl_depreciation: "Wertverlust",
    err_invalid: "Ungültige Daten", err_forbidden: "Für dieses Handy nicht erlaubt", err_slow_down: "Zu viele Anfragen: gleich noch einmal versuchen", err_not_found: "Nicht gefunden", err_too_many: "Zu viele Handys oder Anfragen", err_too_large: "Datei zu groß", err_unknown: "Handy nicht verbunden",
    ptr_pull: "Zum Aktualisieren ziehen",
  },
  en: {
    app_name: "Car Costs",
    nav_overview: "Overview", nav_log: "Log", nav_charts: "Charts", nav_settings: "Settings",
    login_title: "{app}", login_text: "Log in with your Home Assistant user to see what your car costs.",
    login_btn: "Log in to Home Assistant", retry: "Retry",
    unreachable: "Home Assistant not reachable", no_integration: "Car Costs is not set up in Home Assistant",
    s_phone: "Phone app", ph_intro: "The phone asks for access and you confirm here or in the notification. No Home Assistant account is needed.", ph_connect: "Link a phone", ph_list: "Linked phones", ph_none: "No phone linked.",
    ph_name: "Name of the phone", ph_name_ph: "iPhone Marius", ph_cars: "Cars it can see", ph_perm: "Permissions", ph_view: "View only", ph_add: "View and add", ph_edit: "View, add and change",
    ph_make: "Make the link", ph_scan_title: "Scan the QR code", ph_scan: "Open the phone's camera and scan the code. The link is valid for 24 hours and works once.", ph_share: "Share", ph_done: "Done",
    ph_last: "last seen", ph_never: "never", ph_new: "New phone", ph_unlink: "Unlink", ph_unlink_q: "Unlink {name}?", ph_unlink_text: "It stops working at once.", ph_unlinked: "Phone unlinked",
    ph_pending: "Waiting for the phone", ph_cancel: "Cancel link", ph_show: "Show link", ph_need_name: "Give the phone a name", ph_need_car: "Pick at least one car", ph_no_url: "Home Assistant has no address to put in the link.",
    phone_local: "Works at home only: there is no external address (Nabu Casa or Home Assistant's external URL).", phone_copy: "Copy", phone_copied: "Link copied",
    hello_title: "First car added", hello_text: "This is your overview. Want the same app on your phone? It links with a QR code, no account.", hello_later: "Later",
    no_cars: "No car was shared with this phone. Change its permissions in the {app} panel.",
    req_title: "Request access", req_text: "Tap “Request access”: a notification to confirm arrives on the Home Assistant phone.", req_name: "Phone name", req_go: "Request access", req_phone: "Phone",
    req_wait_title: "Confirm in Home Assistant", req_wait: "Confirm on the Home Assistant phone – code:", req_code: "Code", req_cancel: "Cancel", req_retry: "Try again", req_other: "Other ways",
    req_rejected: "The request was rejected.", req_expired: "The request expired: nobody confirmed it.", req_off: "This phone was unlinked. Ask for access again.", req_many: "Too many requests: try again shortly.", req_error: "The request could not be sent.",
    ph_qr_title: "Link the phone", ph_qr_text: "Scan the QR code with the phone, add the app to the Home Screen, open the icon and confirm the notification.", ph_req_title: "Waiting requests", ph_accept: "Accept", ph_reject: "Reject", ph_expires: "expires in", ph_decide_title: "Accept {name}",
    ph_notify: "Notify requests to", ph_notify_none: "No Companion app found: the persistent notification and this panel remain.", ph_other: "Other ways", ph_other_text: "A link with a one-time code, for anyone without the Companion app.", ph_log: "Latest events", ph_accepted: "Phone linked", ph_rejected: "Request rejected",
    ph_ev_created: "requested", ph_ev_approved: "accepted", ph_ev_rejected: "rejected", ph_ev_expired: "expired", ph_ev_cancelled: "cancelled",
    link_title: "A link is needed", link_text: "Copy the link from the {app} panel in Home Assistant and tap “Paste the link”.", link_paste: "Paste the link", link_go: "Link",
    link_bad: "The link is not valid or has expired. Make a new one in the panel.", link_off: "This phone was unlinked. You need a new link from the {app} panel.", link_wait: "Linking the phone…",
    install_title: "Put the app on the Home screen", install_ios: "In Safari tap Share ⬆︎, then “Add to Home Screen”. Then open the icon and confirm the request on the Home Assistant phone.", install_android: "Open Chrome's ⋮ menu and choose “Install app”.", install_btn: "Install app", install_continue: "Continue in the browser",
    welcome_title: "Welcome to {app}", welcome_text: "Add your car: in four steps you see what it really costs and when it pays off.", welcome_btn: "Add your first car",
    offline: "offline", loading: "Loading…",
    since: "since {date}", days_one: "{n} day", days_other: "{n} days",
    repaid: "paid back", saved: "Saved", on_invested: "of {amount} invested",
    breakeven: "break-even ~ {when}", breakeven_reached: "break-even reached 🎉", breakeven_unknown: "break-even not predictable yet",
    same_km: "Same {km} km", per100: "{a} /100 km instead of {b}", ev_share: "~{pct}% of km electric (estimate)",
    tile_fuel: "fuel", tile_power: "electricity", tile_fixed: "fixed costs", tile_month: "per month",
    tile_fuel_sub: "{l} L · {c} L/100", tile_power_sub: "{kwh} kWh", of_home: "of which home {kwh} kWh",
    spend_month: "Spending per month", legend_new: "{name}", legend_old: "{name}",
    last_moves: "Latest entries", all: "All", no_moves: "No entries yet. Tap ＋ to start.",
    f_all: "All", f_fuel: "Fuel", f_charges: "Charges", f_home: "Home", search: "Search station", month_total: "Total",
    refuel: "Refuel", charge: "Charge", charge_home: "Home charge", from_meter: "plug",
    today: "Today", yesterday: "Yesterday", nothing_found: "Nothing found",
    detail_receipt: "Receipt", detail_zoom: "Tap to enlarge",
    edit: "Edit", delete: "Delete", cancel: "Cancel", close: "Close", save: "Save",
    confirm_delete: "Delete this entry?", confirm_delete_text: "The receipt photo is deleted too. This cannot be undone.",
    deleted: "Entry deleted", saved_toast: "Saved ✓", save_error: "Could not save: {msg}",
    add_title: "Add", add_scan: "Receipt", add_scan_sub: "Take or pick a photo, I read it",
    add_refuel: "Refuel", add_refuel_sub: "Petrol or diesel, by hand", add_charge: "Charge", add_charge_sub: "Home or public, by hand",
    scanning: "Reading the receipt…", scan_pick: "Pick a photo", scan_check: "Check what was read",
    scan_missing: "Some data is missing: fill it in below.", scan_hint_read: "read from the receipt",
    no_ai_title: "AI not set up",
    no_ai_text: "Reading receipts needs an AI integration in Home Assistant (OpenAI, Google Gemini, Anthropic or Ollama with a vision model). Add one, then choose the AI Task entity in the Car Costs options.",
    ai_failed: "Could not read the receipt", enter_manual: "Enter by hand",
    f_date: "Date", f_station: "Station", f_liters: "Litres", f_kwh: "kWh", f_total: "Total {cur}", f_total_opt: "Cost {cur} (optional)",
    f_km: "Km (optional)", f_note: "Note", f_place: "Where", place_home: "Home", place_public: "Public",
    f_fuel_name: "Product", price_l: "{p} {cur}/L", price_kwh: "{p} {cur}/kWh", home_cost_hint: "Empty = {price} {cur}/kWh home price",
    err_required: "Check the fields in red",
    source_receipt: "from receipt", source_manual: "manual",
    range_3: "3 months", range_12: "12 months", range_all: "All",
    ch_spend: "Spending per month", ch_cum: "Cumulative savings", ch_per100: "{cur}/100 km over time", ch_split: "Fuel and electricity",
    ch_progress: "{x} of {y} ({p}%)", ch_goal: "investment {amount}", ch_no_data: "A few more days of data are needed",
    legend_fuel: "Fuel", legend_public: "Public", legend_home: "Home", total: "total",
    s_car: "Followed car", s_prices: "Current prices", s_power: "Electricity ({cur}/kWh)", s_ref_fuel: "Old car {fuel} ({cur}/L)",
    s_edit_ha: "Edit in Home Assistant", s_language: "Language", s_auto: "Automatic", s_logout: "Log out", s_version: "Version",
    s_prices_note: "Prices are changed in the integration options.", s_about: "About",
    fuel_diesel: "diesel", fuel_petrol: "petrol", fuel_lpg: "LPG", fuel_cng: "CNG",
    s_auto_lang: "Automatic (Home Assistant's language)",
    ev_share_real: "{pct}% of km electric", petrol_real: "{c} L/100 on petrol km", electric_real: "{c} kWh/100 electric km",
    away_cost_hint: "Empty = {price} {cur}/kWh public price",
    incl_title: "What is included", incl_energy: "The refuels and charges you log, plus home charging read from the plug.",
    incl_ref: "For the same km: the fuel {ref} would have used.",
    incl_fixed: "Yearly tax, insurance and maintenance of both cars; if set, expected repairs of the old car and value loss of the new one.",
    incl_invest: "Investment = purchase price + extra costs − sale of the old car.",
    incl_not: "Not included: loan interest, parking, tolls, fines, tyres or breakdowns that are not in the yearly costs.",
    incl_with: "In the figures now: {list}.", incl_repairs: "expected repairs", incl_depreciation: "value loss",
    err_invalid: "Invalid data", err_forbidden: "Not allowed for this phone", err_slow_down: "Too many requests: try again shortly", err_not_found: "Not found", err_too_many: "Too many phones or requests", err_too_large: "File too large", err_unknown: "Phone not linked",
    ptr_pull: "Pull to refresh",
  },
  cs: {
    app_name: "Náklady na auto",
    nav_overview: "Přehled", nav_log: "Deník", nav_charts: "Grafy", nav_settings: "Nastavení",
    login_title: "{app}", login_text: "Přihlaste se svým uživatelem Home Assistant a uvidíte náklady na auto.",
    login_btn: "Přihlásit se do Home Assistant", retry: "Zkusit znovu",
    unreachable: "Home Assistant není dostupný", no_integration: "Car Costs není v Home Assistant nastaveno",
    s_phone: "Aplikace v telefonu", ph_intro: "Telefon požádá o přístup a vy ho potvrdíte tady nebo v oznámení. Účet v Home Assistant není potřeba.", ph_connect: "Připojit telefon", ph_list: "Připojené telefony", ph_none: "Žádný telefon není připojen.",
    ph_name: "Název telefonu", ph_name_ph: "iPhone Marius", ph_cars: "Viditelná auta", ph_perm: "Oprávnění", ph_view: "Jen prohlížet", ph_add: "Prohlížet a přidávat", ph_edit: "Prohlížet, přidávat a upravovat",
    ph_make: "Vytvořit odkaz", ph_scan_title: "Naskenujte QR kód", ph_scan: "Otevřete fotoaparát telefonu a naskenujte kód. Odkaz platí 24 hodin a jen jednou.", ph_share: "Sdílet", ph_done: "Hotovo",
    ph_last: "naposledy", ph_never: "nikdy", ph_new: "Nový telefon", ph_unlink: "Odpojit", ph_unlink_q: "Odpojit {name}?", ph_unlink_text: "Okamžitě přestane fungovat.", ph_unlinked: "Telefon odpojen",
    ph_pending: "Čeká se na telefon", ph_cancel: "Zrušit odkaz", ph_show: "Zobrazit odkaz", ph_need_name: "Zadejte název telefonu", ph_need_car: "Vyberte aspoň jedno auto", ph_no_url: "Home Assistant nemá adresu, kterou by šlo dát do odkazu.",
    phone_local: "Funguje jen doma: chybí vnější adresa (Nabu Casa nebo externí URL Home Assistant).", phone_copy: "Kopírovat", phone_copied: "Odkaz zkopírován",
    hello_title: "První auto přidáno", hello_text: "Tohle je váš přehled. Chcete stejnou aplikaci v telefonu? Připojí se QR kódem, bez účtu.", hello_later: "Později",
    no_cars: "Tomuto telefonu nebylo přiděleno žádné auto. Změňte oprávnění v panelu {app}.",
    req_title: "Požádat o přístup", req_text: "Klepněte na „Požádat o přístup“: na telefon s Home Assistant přijde oznámení k potvrzení.", req_name: "Název telefonu", req_go: "Požádat o přístup", req_phone: "Telefon",
    req_wait_title: "Potvrďte v Home Assistant", req_wait: "Potvrďte na telefonu s Home Assistant – kód:", req_code: "Kód", req_cancel: "Zrušit", req_retry: "Zkusit znovu", req_other: "Jiné způsoby",
    req_rejected: "Žádost byla odmítnuta.", req_expired: "Žádost vypršela: nikdo ji nepotvrdil.", req_off: "Tento telefon byl odpojen. Požádejte o přístup znovu.", req_many: "Příliš mnoho žádostí: zkuste to za chvíli.", req_error: "Žádost se nepodařilo odeslat.",
    ph_qr_title: "Připojit telefon", ph_qr_text: "Naskenujte QR kód telefonem, přidejte aplikaci na plochu, otevřete ikonu a potvrďte oznámení.", ph_req_title: "Čekající žádosti", ph_accept: "Přijmout", ph_reject: "Odmítnout", ph_expires: "vyprší za", ph_decide_title: "Přijmout {name}",
    ph_notify: "Žádosti oznamovat na", ph_notify_none: "Aplikace Companion nenalezena: zůstává trvalé oznámení a tento panel.", ph_other: "Jiné způsoby", ph_other_text: "Odkaz s jednorázovým kódem pro ty, kdo nemají aplikaci Companion.", ph_log: "Poslední události", ph_accepted: "Telefon připojen", ph_rejected: "Žádost odmítnuta",
    ph_ev_created: "žádost", ph_ev_approved: "přijata", ph_ev_rejected: "odmítnuta", ph_ev_expired: "vypršela", ph_ev_cancelled: "zrušena",
    link_title: "Je potřeba odkaz", link_text: "Zkopírujte odkaz z panelu {app} v Home Assistant a klepněte na „Vložit odkaz“.", link_paste: "Vložit odkaz", link_go: "Připojit",
    link_bad: "Odkaz není platný nebo vypršel. Vytvořte nový v panelu.", link_off: "Tento telefon byl odpojen. Potřebujete nový odkaz z panelu {app}.", link_wait: "Telefon se připojuje…",
    install_title: "Přidejte aplikaci na plochu", install_ios: "V Safari klepněte na Sdílet ⬆︎ a pak „Přidat na plochu“. Potom otevřete ikonu a potvrďte žádost na telefonu s Home Assistant.", install_android: "Otevřete nabídku ⋮ v Chrome a zvolte „Nainstalovat aplikaci“.", install_btn: "Nainstalovat aplikaci", install_continue: "Pokračovat v prohlížeči",
    welcome_title: "Vítejte v aplikaci {app}", welcome_text: "Přidejte své auto: ve čtyřech krocích zjistíte, kolik opravdu stojí a kdy se zaplatí.", welcome_btn: "Přidat první auto",
    offline: "offline", loading: "Načítání…",
    since: "od {date}", days_one: "{n} den", days_few: "{n} dny", days_other: "{n} dní",
    repaid: "splaceno", saved: "Ušetřeno", on_invested: "z {amount} investice",
    breakeven: "návratnost ~ {when}", breakeven_reached: "návratnosti dosaženo 🎉", breakeven_unknown: "návratnost zatím nelze odhadnout",
    same_km: "Stejných {km} km", per100: "{a} /100 km místo {b}", ev_share: "~{pct}% km na elektřinu (odhad)",
    tile_fuel: "palivo", tile_power: "elektřina", tile_fixed: "pevné náklady", tile_month: "měsíčně",
    tile_fuel_sub: "{l} L · {c} L/100", tile_power_sub: "{kwh} kWh", of_home: "z toho doma {kwh} kWh",
    spend_month: "Výdaje za měsíc", legend_new: "{name}", legend_old: "{name}",
    last_moves: "Poslední záznamy", all: "Vše", no_moves: "Zatím žádné záznamy. Začněte klepnutím na ＋.",
    f_all: "Vše", f_fuel: "Palivo", f_charges: "Nabíjení", f_home: "Doma", search: "Hledat stanici", month_total: "Celkem",
    refuel: "Tankování", charge: "Nabíjení", charge_home: "Nabíjení doma", from_meter: "zásuvka",
    today: "Dnes", yesterday: "Včera", nothing_found: "Nic nenalezeno",
    detail_receipt: "Účtenka", detail_zoom: "Klepnutím zvětšíte",
    edit: "Upravit", delete: "Smazat", cancel: "Zrušit", close: "Zavřít", save: "Uložit",
    confirm_delete: "Smazat tento záznam?", confirm_delete_text: "Smaže se i fotka účtenky. Akci nelze vrátit.",
    deleted: "Záznam smazán", saved_toast: "Uloženo ✓", save_error: "Nelze uložit: {msg}",
    add_title: "Přidat", add_scan: "Účtenka", add_scan_sub: "Vyfoťte nebo vyberte fotku, přečtu ji",
    add_refuel: "Tankování", add_refuel_sub: "Benzin nebo nafta, ručně", add_charge: "Nabíjení", add_charge_sub: "Doma nebo veřejné, ručně",
    scanning: "Čtu účtenku…", scan_pick: "Vybrat fotku", scan_check: "Zkontrolujte přečtené údaje",
    scan_missing: "Některé údaje chybí: doplňte je níže.", scan_hint_read: "přečteno z účtenky",
    no_ai_title: "AI není nastavena",
    no_ai_text: "Ke čtení účtenek potřebuje Home Assistant integraci AI (OpenAI, Google Gemini, Anthropic nebo Ollama s vision modelem). Přidejte ji a pak vyberte entitu AI Task v možnostech Car Costs.",
    ai_failed: "Účtenku se nepodařilo přečíst", enter_manual: "Zadat ručně",
    f_date: "Datum", f_station: "Čerpací stanice", f_liters: "Litry", f_kwh: "kWh", f_total: "Celkem {cur}", f_total_opt: "Cena {cur} (volitelné)",
    f_km: "Km (volitelné)", f_note: "Poznámka", f_place: "Kde", place_home: "Doma", place_public: "Veřejné",
    f_fuel_name: "Produkt", price_l: "{p} {cur}/L", price_kwh: "{p} {cur}/kWh", home_cost_hint: "Prázdné = domácí cena {price} {cur}/kWh",
    err_required: "Zkontrolujte červená pole",
    source_receipt: "z účtenky", source_manual: "ručně",
    range_3: "3 měsíce", range_12: "12 měsíců", range_all: "Vše",
    ch_spend: "Výdaje za měsíc", ch_cum: "Celková úspora", ch_per100: "{cur}/100 km v čase", ch_split: "Palivo a elektřina",
    ch_progress: "{x} z {y} ({p}%)", ch_goal: "investice {amount}", ch_no_data: "Chybí ještě několik dní dat",
    legend_fuel: "Palivo", legend_public: "Veřejné", legend_home: "Doma", total: "celkem",
    s_car: "Sledované auto", s_prices: "Aktuální ceny", s_power: "Elektřina ({cur}/kWh)", s_ref_fuel: "{fuel} staré auto ({cur}/L)",
    s_edit_ha: "Upravit v Home Assistant", s_language: "Jazyk", s_auto: "Automaticky", s_logout: "Odhlásit", s_version: "Verze",
    s_prices_note: "Ceny se mění v možnostech integrace.", s_about: "Informace",
    fuel_diesel: "Nafta", fuel_petrol: "Benzin", fuel_lpg: "LPG", fuel_cng: "CNG",
    s_auto_lang: "Automaticky (jazyk Home Assistant)",
    ev_share_real: "{pct}% km na elektřinu", petrol_real: "{c} L/100 na km na palivo", electric_real: "{c} kWh/100 elektrických km",
    away_cost_hint: "Prázdné = veřejná cena {price} {cur}/kWh",
    incl_title: "Co je zahrnuto", incl_energy: "Zaznamenaná tankování a nabíjení a domácí nabíjení ze zásuvky.",
    incl_ref: "Na stejné km: palivo, které by spotřebovalo {ref}.",
    incl_fixed: "Roční daň, pojištění a údržba obou aut; pokud jsou zadány, očekávané opravy starého a ztráta hodnoty nového auta.",
    incl_invest: "Investice = kupní cena + vedlejší náklady − prodej starého auta.",
    incl_not: "Nezahrnuto: úroky z půjčky, parkování, mýto, pokuty, pneumatiky nebo poruchy, které nejsou v ročních nákladech.",
    incl_with: "Nyní započítáno: {list}.", incl_repairs: "očekávané opravy", incl_depreciation: "ztráta hodnoty",
    err_invalid: "Neplatné údaje", err_forbidden: "Pro tento telefon nepovoleno", err_slow_down: "Příliš mnoho požadavků: zkuste to za chvíli", err_not_found: "Nenalezeno", err_too_many: "Příliš mnoho telefonů nebo žádostí", err_too_large: "Soubor je příliš velký", err_unknown: "Telefon není připojen",
    ptr_pull: "Tažením obnovíte",
  },
};

const params = new URLSearchParams(location.search);
const EMBEDDED = params.get("embed") === "1";
/** Home Assistant's language as far as it is known here. */
function firstHaLanguage() {
  if (!EMBEDDED) return localStorage.getItem(HA_KEY) || "";
  try {
    const hass = window.parent.__carCostsHass;
    return hass?.locale?.language || hass?.language || params.get("lang") || "";
  } catch { return params.get("lang") || ""; }
}
let haLanguage = firstHaLanguage();
export const knowsHaLanguage = () => !!haLanguage;

function detect() {
  const saved = localStorage.getItem(LANG_KEY);
  if (saved && LANGS.includes(saved)) return saved;
  const code = String(haLanguage || "").slice(0, 2).toLowerCase();
  return LANGS.includes(code) ? code : "en";
}

export let lang = detect();
let nf = {};
let currency = "EUR";

function apply() {
  lang = detect();
  nf = {};
  document.documentElement.lang = lang;
}
export function setLanguage(value) {
  if (value === "auto") localStorage.removeItem(LANG_KEY);
  else localStorage.setItem(LANG_KEY, value);
  apply();
}
/** Home Assistant told its language. True when what is shown has to be redrawn. */
export function setHaLanguage(value) {
  if (!value || value === haLanguage) return false;
  haLanguage = value;
  if (!EMBEDDED) localStorage.setItem(HA_KEY, value);
  const before = lang;
  apply();
  return lang !== before;
}
/** The car's currency: units and labels only, nothing is converted. */
export function setCurrency(code) {
  if (SYMBOLS[code]) currency = code;
}
export const symbol = () => SYMBOLS[currency];
export const languagePreference = () => localStorage.getItem(LANG_KEY) || "auto";
document.documentElement.lang = lang;

export function t(key, vars = {}) {
  const s = DICT[lang][key] ?? DICT.en[key] ?? key;
  const all = { cur: symbol(), app: DICT[lang].app_name, ...vars };
  return s.replace(/\{(\w+)\}/g, (_, k) => (all[k] ?? ""));
}
export function days(n) {
  const few = lang === "cs" && n >= 2 && n <= 4;
  return t(n === 1 ? "days_one" : few ? "days_few" : "days_other", { n });
}

const locale = () => LOCALES[lang];
function fmtr(name, opts) {
  const k = name + JSON.stringify(opts);
  return (nf[k] ||= new Intl.NumberFormat(locale(), opts));
}

/** Round first: a tiny negative number must show as 0, never as "-0". */
const clean = (n, d) => { const r = Math.round(n * 10 ** d) / 10 ** d; return r === 0 ? 0 : r; };
export const num = (n, d = 0) => (n == null || Number.isNaN(n) ? "–" : fmtr("n", { minimumFractionDigits: d, maximumFractionDigits: d, useGrouping: "always" }).format(clean(n, d)));
export function eur(n, d = 0) {
  if (n == null || Number.isNaN(n)) return "–";
  return fmtr(`c${currency}`, { style: "currency", currency, minimumFractionDigits: d, maximumFractionDigits: d, useGrouping: "always" }).format(clean(n, d));
}
export function signedEur(n, d = 0) {
  if (n == null || Number.isNaN(n)) return "–";
  const r = clean(n, d), s = eur(Math.abs(r), d);
  return r < 0 ? `−${s}` : `+${s}`;
}
export const pct = (n, d = 1) => (n == null ? "–" : `${num(n, d)}%`);

export function parseDay(iso) {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(y, m - 1, d);
}
export const isoDay = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
export const todayIso = () => isoDay(new Date());

export function dateLabel(iso, withYear = true) {
  if (!iso) return "";
  // With the year: the language's numeric date (01.12.2026, 01/12/2026). Without: "1 Dec".
  const opts = withYear ? { day: "2-digit", month: "2-digit", year: "numeric" } : { day: "numeric", month: "short" };
  return new Intl.DateTimeFormat(locale(), opts).format(parseDay(iso)).replace(/(\D)\.$/, "$1");
}
/** Today / Yesterday, else "2 Mar". */
export function relativeDay(iso) {
  const today = todayIso();
  if (iso === today) return t("today");
  const y = new Date(); y.setDate(y.getDate() - 1);
  if (iso === isoDay(y)) return t("yesterday");
  return dateLabel(iso, iso.slice(0, 4) !== today.slice(0, 4)).replace(/\.$/, "");
}
export function monthLabel(ym, long = true) {
  const [y, m] = ym.split("-").map(Number);
  return new Intl.DateTimeFormat(locale(), long ? { month: "long", year: "numeric" } : { month: "short" }).format(new Date(y, m - 1, 1));
}
