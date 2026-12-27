<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/dark_logo.png"><img src="docs/images/logo.png" alt="Car Costs" width="420"></picture></p>

<p align="center">
  <a href="https://github.com/EdisonACDC/car-costs/releases"><img alt="Downloads" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FEdisonACDC%2Fcar-costs%2Fbadges%2Fdownloads.json&cacheSeconds=3600&label=Downloads"></a>
  <a href="https://analytics.home-assistant.io/custom_integrations.json"><img alt="Aktive Installationen" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FEdisonACDC%2Fcar-costs%2Fbadges%2Finstalls.json&cacheSeconds=3600&label=Aktive%20Installationen"></a>
  <br>
  <sub>Die Downloads enthalten auch Updates; aktive Installationen stammen aus Home Assistant Analytics (nur wer die Statistik aktiviert hat).</sub>
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.it.md">Italiano</a> · <b>Deutsch</b> · <a href="README.cs.md">Čeština</a>
</p>

<p align="center">
  Was kostet dich das neue Auto wirklich – Benzin und Strom – und was hätte das alte für dieselben
  Kilometer gekostet? Car Costs rechnet das jeden Tag aus und sagt dir, wann sich der Kauf bezahlt macht.
</p>

<p align="center">
  <a href="https://github.com/EdisonACDC/car-costs/releases/latest"><img src="https://img.shields.io/github/v/release/EdisonACDC/car-costs" alt="Release"></a>
  <a href="https://hacs.xyz/"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5.svg" alt="HACS custom"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/EdisonACDC/car-costs" alt="Lizenz"></a>
  <a href="https://ko-fi.com/edisonacdc"><img src="https://img.shields.io/badge/Ko--fi-Support%20on%20Ko--fi-FF5E5B?logo=kofi&logoColor=white" alt="Auf Ko-fi unterstützen"></a>
</p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=EdisonACDC&repository=car-costs&category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Home Assistant öffnen und die Integration Car Costs in HACS ansehen"></a>
</p>

<p align="center">
  <img src="docs/images/demo.gif" width="300" alt="Car Costs: Foto des Kassenbons, ausgefülltes Formular, gespeichert, Übersicht aktualisiert">
</p>

<p align="center">
  <img src="docs/images/screenshots.png" alt="Car-Costs-Bildschirme, hell und dunkel: Übersicht, Verlauf, Diagramme, Bon-Formular, Tablet">
</p>

<p align="center">
  <img src="docs/images/v053-tankerkoenig-bloccata.png" width="150" alt="Einstellungen: Tankerkönig hat den Schlüssel gesperrt, mit Grund und neuem Versuch (Demo)">
</p>

<p align="center"><sub>0.5.3: ein von Tankerkönig gesperrter Schlüssel, mit dem nächsten Versuch. Demodaten.</sub></p>

<p align="center">
  <img src="docs/images/v052-estrazione.png" width="150" alt="Karte: der Tag des MIMIT-Auszugs (Demo)">
  <img src="docs/images/v0522-prezzi-vecchi.png" width="150" alt="Karte: Preise älter als zwei Tage in Orange (Demo)">
</p>

<p align="center"><sub>0.5.2: der Tag des MIMIT-Auszugs · Preise älter als zwei Tage in Orange. Demodaten.</sub></p>

<p align="center">
  <img src="docs/images/v051-km.png" width="150" alt="Km-Karte (demo)">
  <img src="docs/images/v051-vercelli.png" width="150" alt="Karte in Vercelli (demo)">
  <img src="docs/images/v051-chiavi-http.png" width="150" alt="Schlüssel über http (demo)">
  <img src="docs/images/v051-auto-non-collegata.png" width="150" alt="Auto nicht verbunden (demo)">
</p>

<p align="center"><sub>0.5.1 am Handy (390×844): Km-Karte · Karte · Schlüssel über http · Auto nicht verbunden. Demodaten.</sub></p>

<p align="center">
  <img src="docs/images/v050-auto.png" width="150" alt="Reiter Auto">
  <img src="docs/images/v050-spese.png" width="150" alt="Kosten">
  <img src="docs/images/v050-mappa.png" width="150" alt="Karte mit den Ladepunkten einer Säule">
  <img src="docs/images/v050-registro.png" width="150" alt="Protokoll">
  <img src="docs/images/v050-avvisi.png" width="150" alt="Einstellungen → Hinweise">
</p>

<p align="center"><sub>0.5.0 auf dem Handy (390×844): Auto · Kosten · Karte mit einer Säule · Protokoll · Einstellungen → Hinweise. Demodaten (Oberfläche auf Italienisch).</sub></p>

## Funktionen

- **Autokosten im Seitenmenü** von Home Assistant: eine App im „Glas"-Stil für Handy, Tablet und PC, im
  hellen oder dunklen Design von Home Assistant. Kein zweiter Login, kein Add-on.
- **Kilometer** aus dem Kilometerzähler (zum Beispiel die Integration **MySkoda**) oder aus den Tankungen.
- **Haushaltsstrom** vom kWh-Sensor deiner Steckdose oder Wallbox, zum Preis bei dir zu Hause.
- **Tankungen und Ladungen** von Hand, mit den Diensten oder per **Foto des Kassenbons**: eine KI liest
  ihn, du prüfst das ausgefüllte Formular und speicherst. Das Foto bleibt beim Eintrag.
- **Vergleich**: Für jeden Kilometer hätte das alte Auto `Verbrauch × Kraftstoffpreis` gebraucht (fest oder per Sensor).
- **Jährliche Fixkosten** (Steuer, Versicherung, Wartung) beider Autos, auf Tage verteilt.
- **Amortisation**: Investition = Preis + Zusatzkosten − Verkauf des alten Autos; zurückgeholter Anteil und voraussichtliches Datum des Break-even.
- **Diagramme**: Ausgaben pro Monat, kumulierte Ersparnis, €/100 km, Benzin und Strom.
- **Benzin/Diesel, Plug-in-Hybrid oder Elektro:** Anteil elektrisch gefahrener Kilometer (aus deinen
  km-Sensoren oder aus dem Stromverbrauch geschätzt), Verbrauch und Kosten pro 100 km.
- **Handy-App** (mit QR-Code verbunden, ohne Home-Assistant-Konto; installierbar, offline mit der letzten Übersicht) und die Lovelace-Karte `car-costs-card`.
- **Dein Auto:** Batterie, Laden, Klima, Schloss und Position aus deiner Auto-Integration, mit Befehlen, und
  automatisch erkannte Ladungen.
- Eine **Karte** mit Ladesäulen und Tankstellen in jedem Land, (OpenStreetMap, wenn seine öffentlichen Server antworten, Open Charge Map mit einem kostenlosen, freiwilligen Schlüssel), mit Preisen, wo es eine nationale Quelle gibt, dazu **deine bezahlten Preise**.
- **Echte Kosten der km**, **wie das Auto bezahlt wird** (Anzahlung, Raten, Schlussrate) und **Ladekarten**
  (auch eine Vorlage *ADAC e-Charge*), mit Hinweisen zum Abstecken und vor Beginn der Blockiergebühr.
- **Der QR-Code der Ladesäule und ⚡ Starten und bezahlen**, Ladepunkte nach Code (DC/AC) mit Stecker, Leistung,
  Status und Preis, **PDF-Belege** und drei Modi: nur die Ausgaben, das alte Auto oder ein Referenzauto.
- **Gemessene Elektro- und Benzin-km**, mit Klima und Verlusten im Stand getrennt, aus dem Verlauf neu berechnet.
- **Hinweis auf günstiges Tanken/Laden** (standardmäßig aus): der günstigste Ort nahe am Auto, wenn Akku oder
  Tank zur Neige gehen.
- Eine **untere Leiste** (Auto · Kosten · ＋ · Karte · Protokoll) und eine **Suche auf der Karte**.
- **EUR, CZK oder GBP.** Deutsch, Englisch, Italienisch und Tschechisch, nach der Sprache von Home Assistant.

## Voraussetzungen

- **Home Assistant** 2025.8 oder neuer und [HACS](https://hacs.xyz/) zur Installation.
- **Eine Auto-Integration ist optional.** Mit **MySkoda** (oder einer anderen) bekommst du die km, den Reiter
  Auto und die echten Kosten der km; ohne kommen die km aus einem Sensor oder aus den Tankungen.
- **Für Fotos von Kassenbons (optional):** eine **AI-Task**-Entität, die Bilder liest, zum Beispiel Google
  Gemini mit kostenlosem Schlüssel.
- **Für Preise auf der Karte (optional):** in den meisten Ländern ist nichts nötig (siehe
  [Länder und Quellen](#länder-und-quellen)). Spritpreise in Deutschland brauchen einen kostenlosen
  [Tankerkönig-API-Schlüssel](https://creativecommons.tankerkoenig.de/) oder die Tankerkönig-Integration von Home
  Assistant. Die Karte selbst braucht keinen Schlüssel: Positionen von Ladesäulen und Tankstellen kommen überall
  von OpenStreetMap; ein kostenloser [Open-Charge-Map](https://openchargemap.org/)-Schlüssel ergänzt nur Details.
  Die Tankerkönig-Integration von Home Assistant wird nur über ihre Sensoren genutzt: Car Costs liest nie deren
  Schlüssel. Mit eigenem Schlüssel wird Tankerkönig höchstens alle 5 Minuten gefragt.
- **Optional:** Steckdose oder Wallbox mit kWh-Sensor; Nabu Casa oder eine externe Adresse, um die Handy-App
  unterwegs zu nutzen.

## Installation

1. **Integration installieren.** Suche in HACS nach **Car Costs**, öffne es, wähle **Herunterladen** und starte
   Home Assistant neu.
   *Solange es nicht in der Standardliste von HACS steht, oder für eine Beta:* öffne **⋮ → Benutzerdefinierte
   Repositories**, füge `https://github.com/EdisonACDC/car-costs` als **Integration** hinzu und installiere
   **Car Costs** wie oben.
2. **Hinzufügen.** Gehe zu **Einstellungen → Geräte & Dienste → Integration hinzufügen → Car Costs** und
   folge den Schritten.
3. **„Autokosten" öffnen**, im Seitenmenü. Das Panel erscheint von selbst.

> **Achte auf den Namen im Marketplace.** Wenn weitere Projekte namens „Car Costs" auftauchen, wähle das
> vom Typ **Integration**, von **EdisonACDC**.

## Konfiguration

Die erste Einrichtung fragt nur zwei Dinge: **🚗 Mein Auto** (Name, Art, Währung, das Gerät des Autos, falls vorhanden,
Kilometer-Sensor, Datum und Kilometerstand bei Lieferung, Seitenmenü) und **⚖️ Vergleich** (*Was möchtest du wissen?*,
siehe unten, mit den Daten des anderen Autos). Alles andere ergänzt du später unter **Einstellungen → Geräte & Dienste →
Car Costs → Konfigurieren**: die Optionen öffnen ein **Menü**, jeder Bereich öffnet sich allein und wird mit einem
einzigen *Senden* gespeichert, der Rest bleibt, wie er ist. Solange die Jahreskosten fehlen, zeigen die *Reparaturen*
von Home Assistant *Fixkosten ergänzen*.

<p align="center">
  <img src="docs/images/v0514-opzioni.png" width="300" alt="Das Menü der Optionen: acht Bereiche">
  <img src="docs/images/v0514-chiavi-app.png" width="300" alt="Einstellungen in der App: die Karte Schlüssel und Quellen, mit einem erfundenen Schlüssel">
</p>

1. **🚗 Mein Auto**: Name, Art (Benzin/Diesel, Plug-in-Hybrid, Elektro), das Gerät des Autos (MySkoda oder eine andere
   Auto-Integration; eine zweite Seite zeigt die gefundenen Entitäten zum Prüfen), Sensoren für Kilometerstand,
   elektrische km und Benzin-km, nutzbare Batterie, Ladewirkungsgrad, höchste AC/DC-Leistung, Tank, Stromverbrauch,
   Kilometerstand und Datum bei Lieferung.
2. **⚖️ Vergleich**: nur die Kosten, das alte Auto oder ein Vergleichsauto; dann Kraftstoff, Verbrauch, Kraftstoffpreis
   (oder ein Sensor, oder Tankerkönig) und Verkaufspreis, oder der Kaufpreis des Vergleichsautos.
3. **💶 Kauf und Raten**: Preis, Zusatzkosten (Wallbox, Zulassung …), Anzahlung, Raten, Schlussrate und was das alte
   Auto deckt, die Jahre, auf die der Kauf verteilt wird.
4. **📅 Fixkosten**: Steuer, Versicherung und Wartung mit Fälligkeit; die des anderen Autos nur beim Vergleich; die
   erwarteten Reparaturen des alten Autos und der Wertverlust des neuen.
5. **⚡ Strom zu Hause und Belege**: Strompreis zu Hause (oder ein Preis-Sensor), der kWh-Sensor der Steckdose oder
   Wallbox, der Ladesäulenpreis pro kWh, die **AI-Task**-Entitäten, die Belege lesen (und eine Reserve).
6. **🔑 Schlüssel und Quellen**: die freiwilligen Schlüssel für Tankerkönig und Open Charge Map (beim Tippen verborgen,
   mit dem Link zu einem kostenlosen; leer = kein Schlüssel) und jede Preisquelle, an oder aus, mit ihrem Zustand (*ok um
   06:10*, *OCM-Schlüssel ungültig*).
7. **🗺️ Karte und Hinweise**: die ungefähre Adresse des geparkten Autos. QR-Codes und Hinweise stellst du in der App ein.
8. **🖥️ App und Menü**: das Seitenmenü, die Währung, die **Gesamtkosten des Besitzes** in der Übersicht.

**Schlüssel aus der App.** Ein Administrator kann einen Schlüssel auch in der App einfügen: **Einstellungen →
Schlüssel und Quellen → Schlüssel (freiwillig)**: *Einfügen*, *Prüfen* (*✓ Schlüssel gültig* oder *✗ abgelehnt (403)*),
*Speichern* (in die Optionen geschrieben, die Quelle wird sofort genutzt, ohne Home Assistant neu zu starten) und
*Schlüssel entfernen*. Der Schlüssel erscheint nur als `e82f…3097`, nie im Log; als Gäste verbundene Handys sehen weder
die Schlüssel noch die Felder.

**Die Einstellungen der App** sind Karten, eine offen zur Zeit, mit einem Index aus Pillen oben: Auto · Preise · Karten ·
QR-Codes · Hinweise · Schlüssel und Quellen · Verbundene Handys · Erweitert. Das Handy merkt sich die zuletzt geöffnete;
*Was es in jedem Land gibt* steht in *Schlüssel und Quellen*, geschlossen, bis man es antippt.

Bei mehreren Autos fügst du die Integration einmal pro Auto hinzu; Panel und App bieten eine Auto-Auswahl.

### Was möchtest du wissen? Drei Modi

<p align="center">
  <img src="docs/images/modes.png" width="820" alt="Die Übersicht in den drei Modi: nur die Kosten, Vergleich mit dem alten Auto, Vergleich mit einem Vergleichsauto (erfundene Daten)">
</p>

- **Nur die Kosten** (links): was das Auto kostet, ohne ein anderes Auto. Ausgegeben (gesamt und diesen Monat),
  echte Kosten der gefahrenen km, €/100 km (Benzin, elektrisch, gemischt), gefahrene km und % elektrisch, Tank und
  Batterie, die **nächsten Fixkosten** (Steuer, Versicherung oder Wartung, ab dem Fälligkeitstag) und die Karte der
  Bezahlung. Die Diagramme zeigen die Ausgaben pro Monat nach Art, €/100 km im Zeitverlauf und die bezahlten Preise
  pro L und kWh. Optional die **Gesamtkosten des Besitzes**: Energie + Fixkosten + Kauf (die bezahlten Raten oder der
  Preis verteilt auf die Jahre, die du das Auto behalten willst), pro Monat und pro km. Kein *Gespart*, keine
  Amortisation, kein Break-even: die Sensoren für Vergleich und Amortisation werden nicht angelegt.
- **Vergleich mit meinem alten Auto** (Mitte): wie bisher. Installationen von vor 0.5.0b10 bleiben in diesem Modus.
- **Vergleich mit einem Vergleichsauto** (rechts): ein Auto, das du nicht hattest, z. B. ein durchschnittlicher Diesel.
  Die Übersicht sagt *Damit hättest du X € ausgegeben (±Y)*. Nichts zu amortisieren, außer du gibst einen Kaufpreis an.

Der Modus lässt sich jederzeit unter **Konfigurieren** ändern: nichts geht verloren, ausgeblendete Felder bleiben gespeichert.

**Startseite.** App und Panel öffnen sich auf dem Tab **Auto** (der erste in der unteren Leiste), ohne verbundenes
Auto auf der Übersicht. Unter **Einstellungen → Startseite** wählt jedes Handy Auto, Übersicht, Karte oder *Zuletzt
geöffnet*. Benachrichtigungen und direkte Links öffnen weiterhin ihre eigene Seite.

## Preis pro kWh und weitere Zuhause-Orte

**Im Formular einer Ladung** steht neben der Summe das Feld **€/kWh** (in deiner Währung). Preis eingeben, und die Summe wird berechnet (kWh × Preis); Summe eingeben, und du siehst den kWh-Preis. Gespeichert wird nur die Summe. Unter 0,10 pro kWh wird vor dem Speichern nachgefragt: Meist steht dann der Preis im Feld für die Summe.

**Weitere Orte, die als Zuhause gelten** (Bei Mama, Zweitwohnung), jeder mit eigenem Preis: *Einstellungen → Preise → Weitere Zuhause-Orte*. Wähle, wo er ist: wo das Auto jetzt ist, oder eine Home-Assistant-Zone. Wird das Auto im Umkreis von 150 m beim Laden erkannt, wird die Ladung als Zuhause-Ladung zu diesem Preis unter dem Namen des Ortes gespeichert. Die Position bleibt in Home Assistant: Die App erhält nur Namen und Preise.

**Symbole.** Beim Eintragen oder Ändern einer Ladung kannst du ihr ein Symbol geben (Mama, Freunde, Familie, Arbeit, Urlaub, zweites Zuhause, Favorit): Im Verlauf steht es statt 🏠 oder 🔌.

☕ Wenn dir das nützt: [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## Fahrzeugart, elektrische km, Währung

- **Gemessene km.** Bei einem Plug-in-Hybrid mit Akku- und Tankstand des Autos (MySkoda u. ä.) und einem
  km-Sensor wird jede Zunahme der km danach geteilt, was gesunken ist: nur Akku → elektrische km, nur Tank →
  Benzin-km, beides → nach Energie. Ein Tankverlust zählt ab 3 % und wenn die nächste Ablesung ihn bestätigt
  (1–2 % Sensorrauschen sind keine Liter). Ein Akkuverlust bei gleichen km wartet zwei Stunden: kommen die km
  verspätet, war es Fahren, sonst *Klima im Stand* oder *Verluste im Stand* (höchstens 1,5 kWh pro Tag plus
  Klima). Die km vor dem ersten Messwert sind eine Schätzung, getrennt gezeigt (*4,5 L geschätzt (Bordcomputer)
  vor dem 02.12. · 0 L danach gemessen*). Ändern sich die Regeln, wird alles aus dem von Home Assistant
  aufgezeichneten Verlauf neu berechnet; *Einstellungen → Erweitert → Aus dem Verlauf neu berechnen* tut es von Hand.

- **Elektrischer Anteil.** Mit den optionalen Sensoren *elektrische km* und/oder *Benzin-km* (zum Beispiel aus
  MySkoda) zählen echte Kilometer. Der erste gelesene Wert ist der Ausgangspunkt (nötig ist der
  Kilometer-Sensor oder km aus den Tankungen), und die Sensoren zählen ab 50 km. Ohne sie ist es eine Schätzung
  aus dem angegebenen Stromverbrauch; ein Elektroauto zählt als 100 %.
- **Sensoren:** elektrische km, Benzin-km, Verbrauch auf Benzin-km, Stromverbrauch, elektrischer Anteil,
  Kraftstoffkosten pro 100 Benzin-km, Stromkosten pro 100 elektrische km. Bei einem Benzin-/Dieselauto sind die
  elektrischen zunächst deaktiviert.
- **Ladesäulenpreis:** für eine öffentliche Ladung ohne Betrag (von Hand oder vom Beleg).
- **Währung** (EUR, CZK, GBP): ändert nur Einheiten und Beschriftungen. Gespeicherte Beträge werden **nicht
  umgerechnet**.

**Fahrten.** Eine Reise ist eine Fahrt: nach dem Fahrtzähler des Autos, sonst nach dem Bewegungssensor (Pausen unter einer Stunde ohne Laden gehören dazu), sonst nur nach den Messwerten, mit ≈ markierten Zeiten. Start- und Zielort erscheinen, wenn *ungefähre Adresse des Autos anzeigen* aktiv ist (die auf etwa 100 m gerundete Position geht an OpenStreetMap; das Zuhause nie).

☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## Dein Auto und die Karte

<p align="center">
  <img src="docs/images/car-map.png" alt="Reiter Auto und Karte, hell und dunkel (erfundene Daten auf einer gezeichneten Testkarte)">
</p>

<p align="center">
  <img src="docs/images/map-pc.png" width="820" alt="Die Karte am PC mit der Liste daneben (erfundene Daten)">
</p>

<p align="center">
  <img src="docs/images/payment.png" width="480" alt="Wie das Auto bezahlt wird, hell und dunkel (erfundene Daten)">
</p>

- **Auto verbinden.** Wähle im Bereich *🚗 Mein Auto* das Gerät des Autos, aus einer beliebigen Auto-Integration.
  Car Costs findet seine Entitäten nach Domäne und Geräteklasse (Batterie, Ladestatus, Leistung, Reichweiten,
  Tankfüllstand, Position, Klima, Ladeschalter, Ladelimit, Schloss, Hupe und Licht, Türen und Fenster, Bild). Der
  nächste Schritt zeigt, was gefunden wurde; jede Rolle lässt sich ändern oder leeren. Ohne Gerät erscheint nichts
  Neues.
- **Reiter Auto:** Bild, Batteriering mit Ladelimit, Laden starten/stoppen und Limit, Reichweiten, Klima und
  Scheibenheizung, Schloss und offene Türen oder Fenster, ver-/entriegeln, Hupe und Licht, Position. Im Panel
  live, auf dem Handy alle 30 Sekunden. Laden starten oder stoppen, Entriegeln und Hupen fragen nach. Verlangt
  das Schloss einen Code (S-PIN), gibt es ein Feld dafür: Der Code geht ans Auto und wird **nie gespeichert**.
- **Handys** können ihn nur lesen, außer du gibst ihnen **Auto steuern** (anfangs aus). Ein Handy kann nur die
  Befehle einer festen Liste senden, nie einen Home-Assistant-Dienst. Das Aktivitätsprotokoll sagt, wer was tat.
- **Ladungen automatisch erkannt** (nötig sind Ladestatus und Batteriestand): kWh ≈ (End-% − Start-%) × nutzbare
  Kapazität (Standard 19,7 kWh; trage deine ein). Zu Hause mit Zähler an der Steckdose wird nichts hinzugefügt,
  der Zähler hat sie schon. Zu Hause ohne Zähler ist es eine Ladung zu Hause. Anderswo eine öffentliche Ladung
  **zum Bestätigen**, zu deinem Ladesäulenpreis (0, wenn keiner angegeben ist). Eine Benachrichtigung bietet *Beleg
  hinzufügen* / *Passt so*, an die Handys unter *Anfragen melden an*. Erfasst du dieselbe Ladung von Hand oder vom
  Beleg (gleicher Tag, kWh auf 10 % genau), wird sie ergänzt statt doppelt angelegt. Es ist eine Schätzung ohne
  Ladeverluste.
- **Reiter Karte:** Ladesäulen und Tankstellen im Umkreis von 5, 10 oder 25 km um Auto oder Zuhause, die
  günstigste hervorgehoben, *Navigieren* (Apple oder Google Maps) und *Hier erfassen*.
  - **Ladesäulen und Tankstellen** kommen aus offiziellen offenen Quellen, gewählt nach dem Land von Auto oder
    Zuhause (nahe einer Grenze beide Seiten): siehe [Länder und Quellen](#länder-und-quellen). Jede Station
    zeigt Land, Quelle, Währung und Zeit des Preises. Ein Preis erscheint nur, wenn er veröffentlicht ist.
  - **Selbst gesehene Preise:** was du an einer Ladesäule bezahlt hast, mit Datum.
  - **Auf Tablet oder PC** nimmt die Karte die volle Höhe ein, die Liste steht daneben, beide folgen einander;
    auf dem Handy öffnet ⛶ das Vollbild. Nahe Punkte werden zu einem mit Anzahl; grün am günstigsten, rot am teuersten.
  - **Preise:** Uhrzeit der letzten Aktualisierung und ↻; bei offenem Reiter von selbst (Ladesäulen 15 Minuten,
    Kraftstoff 5). Sortierung nach Preis oder Entfernung, *nur freie*, *passend für mein Auto*. Ein bezahlter Preis ohne bekannte
    Position wird über den Stationsnamen zugeordnet, oder du setzt ihn mit einem Tipp auf die Karte. Kraftstoff:
    Daten: Tankerkönig / MTS-K, CC BY 4.0.
- **Belegfoto** in den Formularen für Tanken und Laden (füllt nur leere Felder); Foto eines gespeicherten Eintrags
  hinzufügen, ändern oder entfernen.
- **Ladungen zu Hause zurücksetzen** (Einstellungen im Panel, Administratoren): löscht die vom Hauszähler
  gezählten kWh und Kosten, alle oder ab einem Datum. Von Hand erfasste Einträge bleiben.
- **Wo das Auto ist:** Auto-Integrationen senden die Position meist erst nach dem Parken. Die Karte sagt
  *Hier geparkt um HH:MM*; innerhalb von 150 m ums Zuhause ist es *Zu Hause* (auch bei kleinerer Zone). Fährt das
  Auto (Bewegungssensor) oder endete später eine Fahrt, steht da *Unterwegs – letzte Parkposition um HH:MM*; steigen
  die km oder ändert sich das Schloss, die Position aber nicht, ist sie noch nicht aktualisiert. **↻ Position
  aktualisieren** ist derselbe Befehl (höchstens alle 10 Minuten); **In Karten öffnen** öffnet Apple oder Google
  Maps. Die **ungefähre Adresse** wird im Bereich *🗺️ Karte und Hinweise* eingeschaltet (anfangs aus).
- **Orte der Einträge:** Tanken oder Laden von heute unterwegs übernimmt die Position des Autos (sonst die des
  Handys, wenn du es erlaubst). Im Eintrag **📍 Auf der Karte setzen**: Stelle antippen, *Meinen Standort nehmen*
  oder eine Station der Liste wählen. Eine Station ohne Position wird über ihren Namen in OpenStreetMap
  (Nominatim) gesucht; der Eintrag fragt dann *Ist das der Ort?* In der Karte listet **Meine Preise**, was du
  bezahlt hast, mit oder ohne Position.
- **Was dein Zuhause verlässt**, wenn du diese Reiter öffnest: die auf etwa 1 km gerundeten Koordinaten des
  Gebiets und der Radius (an die Dienste für Ladesäulen und Kraftstoff, die nach Gebiet fragen; die meisten nationalen Quellen erhalten nichts, siehe Datenschutz) und die betrachteten Kartenkacheln (an
  OpenStreetMap, geholt von Home Assistant, nicht vom Handy). Bei einem Eintrag, dessen Station keine Position
  hat, gehen **Name und Ort der Station, wie dort geschrieben**, an Nominatim (einmal, höchstens eine Anfrage pro
  Sekunde). Keine Fahrzeugdaten, Positionen oder Beträge
  (außer der *ungefähren Adresse*, falls eingeschaltet). *Navigieren* öffnet Apple oder Google Maps.

- **Wie alt der Stand ist:** Die Karte Sicherheit nennt die Zeit der Fahrzeugdaten (Sensor *letzte
  Aktualisierung*). Älter als 15 Minuten warnt sie und bietet **↻ Status aktualisieren**, das das Auto höchstens
  einmal in 10 Minuten weckt. Offener Kofferraum, Motorhaube, Tür oder Fenster stehen rot da.

### Einen Ort suchen, bevor du losfährst

Über der Karte schlägt **Ort oder Adresse suchen** beim Tippen Orte vor. Wähle einen, und die Karte springt dorthin: eine 📍 *Ziel*-Markierung, Ladesäulen und Tankstellen im Umkreis von 5, 10 oder 25 km aus den Quellen **dieses** Landes
(OpenStreetMap überall, Preise wo es eine nationale Quelle gibt, siehe unten), Entfernungen vom Ziel, dieselbe Sortierung und dieselben Filter. 🚙 *Auto* · 🏠 *Zuhause* · 📍 *Ziel* wechseln dazwischen.
**Dorthin führen** öffnet Apple oder Google Maps mit Navigation; **Als Favorit speichern** merkt sich eine Station. Die letzten 5 Ziele und deine Favoriten bleiben nur auf diesem Handy oder Browser und lassen sich löschen.

### Der QR-Code der Ladesäule und ⚡ Starten und bezahlen

Viele Säulen zahlt man ohne Karte über den QR-Code an der Säule (Apple Pay, PayPal, Karte auf der Seite des Betreibers). Steht das Auto bis 50 m von einer Säule der Karte, oder ist das Handy dort, und ist kein QR-Code gespeichert, schlägt die App das Scannen vor: ein Tipp öffnet die Kamera in der App, der gelesene QR-Code wird bei dieser Säule gespeichert (je Ladepunkt einer). Danach öffnet **⚡ Starten und bezahlen** — auf der Karte, in der Karte *Auto* und im Ankunftshinweis — den Link im Browser des Handys. Car Costs bezahlt nie und sieht keine Kartendaten.
Gefälschte QR-Aufkleber sind eine bekannte Masche: nur https-Links, die Domain wird immer gezeigt, eine unbekannte Domain oder ein Link ohne die ID der Säule wird nur nach einer Warnung gespeichert, und ein QR-Code mit anderer Domain ersetzt den gespeicherten nie ohne Rückfrage. Die Links bleiben in deinem Home Assistant; *Einstellungen → QR-Codes der Ladesäulen* zeigt sie (Entfernen, Neu scannen) mit Optionen und Umkreis. Die Kamera braucht https (Nabu Casa oder externe Adresse); sonst ein Foto des QR-Codes wählen. Ein Foto aus der Galerie wird in mehreren Größen und in Teilen durchsucht (auch ein kleiner Aufkleber in einem 12-MP-Foto); findet sich kein QR-Code, nimmt *Link einfügen* den Link als Text, mit denselben Prüfungen. Was passiert ist (gelesen, kein QR, Bild nicht lesbar), steht im Protokoll von Home Assistant, nie das Bild.

### AC- und DC-Ladepunkte

**Daten von der Seite des QR-Codes (m8mit / has·to·be).** Für gescannte QR-Codes von Betreibern auf dieser Plattform liest Home Assistant aus derselben öffentlichen API wie die Seite des Betreibers Stecker, Leistung, AC/DC, Preis pro kWh und Status des Punkts. Nur beim Scannen, beim Öffnen der Ladesäule oder vor *Starten und bezahlen*, höchstens alle 5 Minuten pro Säule; gesendet wird nur die ID des Punkts. Das Blatt vergleicht AC und DC mit der Zeit bis 80 %, und bei einem freien Punkt, während das Auto an einem anderen Punkt der Säule steckt, fragt die App *Dein Auto scheint an Punkt CS0002 · 1 (CCS) angesteckt zu sein. Den öffnen?* Abschaltbar unter *Einstellungen → QR-Codes der Ladesäulen*.

Der Steckertyp kommt nur aus sicheren Daten: eine Quelle mit der ID des Punkts, deine Antwort oder eine Ladung dort, die schneller war, als dein Auto mit AC lädt. Die Nummer des Punkts (`*1`, `*2`) sagt ihn nicht: nach dem Scannen fragt die App einmal *Dieser Punkt ist: CCS (DC) · Typ 2 (AC)*, und das **⋯** jedes Punkts hat *Steckertyp ändern*. *Zahlungen öffnen mit* (Chrome, Safari, Firefox, Edge) und *In Karten öffnen mit* (Apple Maps, Google Maps, Waze) stehen unter *Einstellungen → QR-Codes der Ladesäulen* und gelten pro Handy.

Eine Säule hat meist mehrere Ladepunkte, jeder mit seinem Code (EVSE-ID, zum Beispiel `DE*ABC*E1234CS0002*01`) auf dem Aufkleber und im QR-Code: ein CCS-Kabel (DC) und eine Type-2-Dose (AC). Tippt man eine Säule auf der Karte an, zeigen Blase und Blatt die Punkte in zwei Gruppen, **⚡ DC schnell** und **🔌 AC**: kurzer Code wie auf dem Aufkleber (`CS0002 · 01`), Stecker, Leistung und wie viel davon dein Auto nimmt (*für dich 11 kW*), Zustand (frei, belegt, unbekannt), Preis (öffentlich, was du an diesem Punkt bezahlt hast, deine Karten), Zustand des QR-Codes und sein Knopf: **⚡ Starten und bezahlen** oder **📷 QR scannen**. Passende und freie Punkte zuerst, DC oben, wenn das Auto es kann, mit der Schätzung *≈ 25 Min. bis 80 %* (aktueller Stand, nutzbare Kapazität, tatsächliche Leistung). Die AC- und DC-Leistung des Autos stellst du unter *Mein Auto* ein (11 kW AC und 50 kW DC, wenn nicht geändert; 0 = kein DC). Ein Plug-in-Hybrid lädt nicht unbedingt nur AC: der Filter heißt *Passend für mein Auto* (Type 2 und CCS).

Ein QR-Code mit dem Code des Punktes kommt von selbst zu diesem Punkt; ein QR-Code für die ganze Säule, ohne Nummer des Punktes, bleibt bei der Säule und gilt für alle ihre Punkte: während du lädst, fragt die App *welcher Punkt?*. Der benutzte Punkt wird mit der Ladung gespeichert (auch aus der PDF des Belegs), und die Säule zeigt *Zuletzt: CS0002 · 01 am 14.11., 0,52 €/kWh*. Der Ankunftshinweis schlägt den Punkt vor, den du meist nimmst, und die anderen freien. Derselbe Code in verschiedenen Quellen (MobiData BW/AFIR, Ladesäulenregister, Belege) ist derselbe Punkt. Auf der Karte bietet das **⋯** eines Punktes mit **QR ✓** *📷 Neu scannen* und *QR-Code entfernen*; geht *Starten und bezahlen* nicht (sofort zurück oder 404), fragt die App *Hat sich der QR-Code geändert?*.

Nach dem Scannen bleibt ein Bildschirm offen, bis du OK tippst: **✓ QR-Code gespeichert – Station · CS0002 · 01 · CCS
50 kW**, mit **⚡ Jetzt starten und bezahlen**; danach öffnet sich das Blatt der Station mit diesem Punkt hervorgehoben
und seinem **QR ✓**. Ein schon gespeicherter QR-Code wird als solcher gemeldet (*Dieser QR-Code war schon gespeichert
(CS0002 · 01, seit 05/12)*). Oben im Blatt: *3 von 4 Ladepunkten mit QR-Code*. Kennt die Quelle die Punkte einer
Station, aber nicht ihre Codes, benennen die Codes deiner QR-Codes und Belege sie (und den fehlenden aus den
anderen); QR-Codes werden über den Code des Punktes (`*1` = `*01`), den Code der Station oder die Nähe gefunden
(30 m, mit demselben Betreiber 50 m).

### Erkannte Ladungen und Belege

Mit verknüpftem Auto erscheint eine Ladung unterwegs von selbst, **zu bestätigen**. Die kWh werden aus der Batterie geschätzt: (Ende − Anfang) × nutzbare Kapazität ÷ Ladewirkungsgrad (90 %, einstellbar). Ein Preis wird nur verwendet, wenn er bekannt ist; sonst hat der Eintrag keinen Betrag und zählt erst, wenn du ihn einträgst. Beim Speichern des Belegs am selben Tag wird angeboten, diesen Eintrag zu aktualisieren. Der Beleg kann ein Foto oder eine **PDF** sein; eine PDF wird vom AI Task gelesen und nicht aufbewahrt. Im **+**-Blatt nimmt *📄 PDF-Beleg hochladen* den Beleg aus der E-Mail (iPhone: E-Mail öffnen → PDF antippen → Teilen → In Dateien sichern, dann die Datei wählen); auf Android schickt *Teilen → Autokosten* ihn direkt an die App. Ein Eintrag hat *📄 PDF anhängen*; ein schon erfasster Beleg wird gemeldet, nie doppelt hinzugefügt.

### Die Karte auf dem Handy

Eine Zeile: die Suche, rechts darin die **Filter** (⚙︎, mit der Zahl der abweichenden Einstellungen), darunter eine schmale Zeile mit dem, was gezeigt wird. In den **Filtern**: Umkreis, Ladesäulen und Tankstellen, Kraftstoff, *Alle / Nur mit Preis / Nur freie / Passend für mein Auto*, Reihenfolge; *Anwenden* übernimmt sie, und sie bleiben auf diesem Handy gespeichert.
Die Karte hat den Bildschirm; Auto, Zuhause und Ziel sind runde Knöpfe darauf. Die Liste ist ein Blatt am unteren Rand: geschlossen zeigt sie die günstigste Station, halb hochgezogen einige, ganz hochgezogen alle. Nahe Preise werden zu einer Gruppe mit dem kleinsten Preis (*21 · ab 0,34 €*). Auf PC oder Tablet bleibt die Liste neben der Karte.

### Länder und Quellen

**Tankstellen mit Preisen** kommen aus den nationalen Quellen unten, **ohne Schlüssel** (Deutschland: der
kostenlose Tankerkönig-Schlüssel). **Ladesäulen** kommen von [OpenStreetMap](https://www.openstreetmap.org/)
über die öffentlichen Overpass-Server, wenn sie antworten (sie sind kostenlos und manchmal ausgefallen oder
überlastet), und von [Open Charge Map](https://openchargemap.org/) mit deinem **kostenlosen Schlüssel
(freiwillig, empfohlen, wo es keine nationale Ladesäulen-Quelle gibt, z. B. Italien, Spanien, Portugal)**. Wo
ein Land ein eigenes Ladesäulenregister veröffentlicht, wird es ebenfalls genutzt.

<p align="center">
  <img src="docs/images/v051-vercelli.png" width="200" alt="Die Karte in Vercelli: Ladesäulen von OpenStreetMap, Spritpreise von MIMIT (Demodaten)">
  <img src="docs/images/v051-fonti.png" width="200" alt="Einstellungen: was es in jedem Land gibt (Demodaten)">
</p>

| Land | Tankstellen | Ladesäulen | Schlüssel |
|---|---|---|---|
| Deutschland | Preis ✓ [Tankerkönig](https://creativecommons.tankerkoenig.de/) mit deinem kostenlosen Schlüssel oder der Home-Assistant-Integration; ohne: Position ✓ (OpenStreetMap), kein Preis | Position ✓ (OpenStreetMap, [MobiData BW](https://www.mobidata-bw.de/), [Ladesäulenregister](https://www.bundesnetzagentur.de/DE/Fachthemen/ElektrizitaetundGas/E-Mobilitaet/Ladesaeulenkarte/start.html) der Bundesnetzagentur) · Preis ✓ wo veröffentlicht · Status ✓ (MobiData BW) | kostenloser Tankerkönig-Schlüssel für Spritpreise · Open-Charge-Map-Schlüssel freiwillig |
| Italien | Preis ✓ [MIMIT Osservaprezzi](https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-prezzi-praticati-e-anagrafica-degli-impianti) (der Auszug vom Vortag, erscheint zwischen 8 und 10 Uhr: jeden Morgen gelesen, mit dem Datum angezeigt) | Position ✓ (OpenStreetMap) · Preis – · Status – | Tankstellen: keiner · Ladesäulen: Open-Charge-Map-Schlüssel (kostenlos, freiwillig) für mehr |
| Frankreich | Preis ✓ [Prix des carburants](https://www.data.gouv.fr/datasets/prix-des-carburants-en-france-flux-instantane-v2-amelioree) (etwa alle 10 Minuten) | Position ✓ (OpenStreetMap, [IRVE-Register](https://www.data.gouv.fr/datasets/beta-bases-nationales-des-points-de-recharge-pour-vehicules-electriques-en-france-irve)) · Preis nur als Text des Betreibers · Status – | Tankstellen: keiner · Ladesäulen: Open-Charge-Map-Schlüssel (kostenlos, freiwillig) für mehr |
| Spanien | Preis ✓ [Dienst des Ministeriums](https://datos.gob.es/es/catalogo/e05068001-precio-de-carburantes-en-las-gasolineras-espanolas) (alle 30 Minuten) | Position ✓ (OpenStreetMap) · Preis – · Status – | Tankstellen: keiner · Ladesäulen: Open-Charge-Map-Schlüssel (kostenlos, freiwillig) für mehr |
| Portugal (Festland) | Preis ✓ [DGEG](https://precoscombustiveis.dgeg.gov.pt/) | Position ✓ (OpenStreetMap) · Preis – · Status – | Tankstellen: keiner · Ladesäulen: Open-Charge-Map-Schlüssel (kostenlos, freiwillig) für mehr |
| Niederlande | Position ✓ (OpenStreetMap) · Preis – | Position ✓ (OpenStreetMap, [NDW](https://opendata.ndw.nu/)) · Preis ✓ · Status ✓ (NDW) | Tankstellen: keiner · Ladesäulen: Open-Charge-Map-Schlüssel (kostenlos, freiwillig) für mehr |
| Finnland | Position ✓ (OpenStreetMap) · Preis – | Position ✓ (OpenStreetMap, [Digitraffic](https://www.digitraffic.fi/en/road-traffic/afir/)) · Preis ✓ wo veröffentlicht · Status – | Tankstellen: keiner · Ladesäulen: Open-Charge-Map-Schlüssel (kostenlos, freiwillig) für mehr |
| Österreich, Belgien, Tschechien, Dänemark, Luxemburg, Polen, Slowenien, Schweiz und anderswo | Position ✓ (OpenStreetMap) · Preis – (deine bezahlten Preise) | Position ✓ (OpenStreetMap) · Preis – · Status – | Tankstellen: keiner · Ladesäulen: Open-Charge-Map-Schlüssel (kostenlos, freiwillig) für mehr |

- **Freiwillig, mehr Details:** [Open Charge Map](https://openchargemap.org/) mit deinem kostenlosen Schlüssel
  ergänzt überall Ladesäulen und Details. Lehnt es den Schlüssel ab, sagt die App das mit einem Link für einen
  neuen; die Karte funktioniert trotzdem.
- **Zuerst von car-costs-data (0.5.2):** einmal pro Woche nimmt das Repository
  [car-costs-data](https://github.com/EdisonACDC/car-costs-data) die Ladesäulen und Tankstellen Europas aus
  den OpenStreetMap-Auszügen von Geofabrik, mit den Open-Charge-Map-Punkten unter CC BY 4.0, und
  veröffentlicht Quadrate von 2° in seinem Release `data`. Die Integration lädt nur die Quadrate um die
  Karte, ohne Schlüssel: die Punkte von Open Charge Map erscheinen auch ohne eigenen Schlüssel. Overpass wird
  nur gefragt, wo diese Quadrate nichts haben.
- **Antwortet Overpass nicht** und ist nichts gespeichert, steht auf der Karte *OSM-Ladesäulen gerade nicht
  verfügbar, ich versuche es gleich wieder*, und sie fragt von selbst nach; Open Charge Map und die nationalen
  Quellen erscheinen trotzdem.
- **OpenStreetMap über Overpass** (ein kostenloser öffentlicher Dienst, rücksichtsvoll genutzt): eine Anfrage für
  den ganzen Kreis (höchstens 25 km, beide Arten zugleich), nur beim Öffnen der Karte oder wenn sich ihre Mitte
  ändert, nie beim Verschieben; die Antwort bleibt 7 Tage in Quadraten von 0,1° im Speicher von Home Assistant
  und dient allen Handys; höchstens etwa 30 Anfragen pro Stunde. Ist eine Instanz ausgelastet, wird die andere
  versucht (`overpass-api.de`, `overpass.private.coffee`), dann das Gespeicherte. Eine Ladesäule, die auch eine
  nationale Quelle hat (40 m, gleicher Betreiber), erscheint einmal, mit Preis und Status der nationalen Quelle
  und den Steckern von OpenStreetMap, wo die andere keine hat.
- **Lizenzen:** Tankerkönig CC BY 4.0; MIMIT IODL 2.0; Frankreich Licence Ouverte 2.0; Spanien Weiterverwendung
  mit Quellenangabe; DGEG freie Nutzung mit Quelle und Zeit; NDW CC0 1.0; Digitraffic CC BY 4.0; MobiData BW je
  Datensatz; OpenStreetMap ODbL; Open Charge Map je Datenanbieter.

- **Nicht genutzt:** der Spritpreisrechner der E-Control (Österreich): Laut Betreiber dürfen Apps Dritter ihn
  nicht verwenden. Zugangspunkte mit Registrierung werden nicht abgefragt (etwa
  [ladestellen.at](https://www.ladestellen.at/) und die Mobilithek).
- **Quellen abschalten** in den Optionen, Bereich *🔑 Schlüssel und Quellen*; daneben steht ihr Zustand. Die *Einstellungen*
  der App listen sie mit Quellenangaben.
- **Dateien eines ganzen Landes** (Italien, Niederlande, Finnland, französische Ladesäulen, Portugal, die
  spanische Provinzliste und das deutsche Ladesäulenregister: etwa 55 MB, einmal täglich geprüft und nur geladen, wenn neu) werden im Hintergrund in den Ordner `car_costs_cache` der Konfiguration geladen, nie
  öfter als nötig; beim ersten Mal kann es eine Minute dauern. Fällt eine Quelle aus, sieht man die letzten
  guten Daten mit ihrer Zeit. Die französischen und niederländischen Dateien brauchen je etwa 30 MB (beim Lesen
  bis 200 MB).
- Preise stehen in der Währung der Quelle; nichts wird umgerechnet.

### Ladekarten

- **Einstellungen → Ladekarten** (App und Panel): Name, Grundgebühr pro Monat, Preis je kWh AC und DC im eigenen
  Netz und bei anderen Betreibern, die Namen dieses Netzes und bei Bedarf eine Blockiergebühr pro Minute nach
  Freiminuten. Eine Vorlage (*ADAC e-Charge*: eigenes Netz Aral pulse / bp pulse 0,55, andere 0,75, keine Gebühr)
  ist nur ein Ausgangspunkt: Prüfe deinen Tarif. Kein Preis steckt in der Berechnung.
- **Ladung mit Karte:** Karte, eigenes Netz oder anderer Betreiber (aus der Ladesäule vorgeschlagen), AC oder DC,
  Minuten angesteckt. Kosten = kWh × dieser Preis, plus Blockiergebühr, falls gesetzt. Ein von Hand geänderter
  Betrag bleibt; der Betrag des Belegs gewinnt. Die Grundgebühr zählt zu den Monatskosten und mindert das
  Ersparte; die Diagramme zeigen je Karte kWh, Kosten, Preis je kWh und je 100 elektrische km.
- Jede Karte hat den Schalter **Aktiv** (aus: nicht auf der Karte, in Berechnungen und Hinweisen). Erkannte
  Ladungen beginnen mit *Keine Karte*, ein bezahlter Betrag wird nicht ersetzt, und die Ladung zeigt, was eine
  Karte gekostet hätte. Wo keine Quelle eine Säule kennt, wird die Ladung ein eigener Punkt, dessen Namen die
  App erfragt.
- **Auf der Karte** zeigt jede Säule den Preis jeder Ladekarte neben dem öffentlichen, die Liste ist nach dem
  günstigsten Weg sortiert. Ohne öffentlichen Preis erscheint dein bezahlter. Dort lässt sich auch die
  Blockiergebühr dieser Säule setzen.
- **Hinweise** (braucht ein verknüpftes Auto mit Ladestatus und Position): Endet eine Ladung unterwegs und das Auto
  hängt noch an der Säule, *bitte abstecken*; hat die meist genutzte Karte dort eine Blockiergebühr, ein Hinweis
  zehn Minuten vorher und einer zum Beginn.
- Antwortet eine Quelle für Ladesäulen nicht, wird erneut gefragt (dreimal, dann nach einer Minute) und die letzte
  gute Antwort mit Uhrzeit gezeigt.

### Hinweis auf günstiges Tanken/Laden

*Einstellungen → Hinweise* (im Panel von Home Assistant, für Administratoren; standardmäßig aus). Wähle die Art
(Akku, Benzin, Akku + Benzin, Diesel; die zum Auto passende wird vorgeschlagen), die Schwellen (Akku 20 %, Tank
25 %), den Umkreis vom Auto (1–10 km, standardmäßig 3) und die Handys (`notify.mobile_app_…`). Fällt ein Stand
unter seine Schwelle und liegt ein Ort im Umkreis, nennt **eine** Benachrichtigung den günstigsten: für Strom
den echten Preis für dein Auto (AC bis zu seiner AC-Leistung, DC bis zu seiner DC-Leistung, aktive Ladekarten und
Blockiergebühren inklusive, und zu Hause, wenn es günstiger ist), für Benzin oder Diesel den aktuellen Preis; bei
einem Plug-in-Hybrid beide Zeilen. Schaltflächen: *Hinführen*, *In Car Costs öffnen*, *Starten und bezahlen*,
wenn der Punkt einen gespeicherten QR-Code hat. Nie während des Ladens, höchstens alle 3 Stunden pro Art, erneut
erst 10 Punkte tiefer oder mehr als 5 km weiter, und optionale Ruhezeiten (22–7). Die Position des Autos kommt
von seiner Integration (MySkoda: nach dem Öffnen oder Schließen), der Hinweis kommt also im Stand, nicht während
der Fahrt.

## Was in die Amortisation eingeht

**Ausgegeben** ist das gezahlte Geld. Der Vergleich mit dem alten Auto und die Amortisation nutzen die **echten
Kosten der gefahrenen km**: die tatsächlich verbrauchte Energie zum bezahlten Durchschnittspreis. Was noch im Tank
oder Akku ist, steht getrennt.

- **Der Tank gilt nie als voll angenommen.** Ausgangspunkt ist der erste echte Wert des Füllstandsensors (auch
  der Verlauf von Home Assistant zählt) oder ein früherer Stand, den du bei einer Tankung eingetragen hast
  (*Tank danach (%)*).
- Ab da: verbraucht = danach gekauft + (Stand damals − Stand jetzt) × Tankinhalt (45 L, unter *Mein Auto*
  ändern). Volltanken ist nie nötig. Strom ebenso mit Ladestand und nutzbarer Kapazität.
- Die km davor sind eine Schätzung: Durchschnittsverbrauch des Bordcomputers (gesamt, sonst Mittel der letzten
  Fahrten), sonst der später gemessene Schnitt, sonst das vorher Gekaufte.
- Der Sprit-Durchschnitt eines Plug-in-Hybrids deckt schon alle km ab, daher kommt vor dem ersten Ladestand kein
  Strom dazu. Ein Elektroauto zählt dort nie mehr, als geladen wurde.
- Ohne km-Zähler folgt der elektrische Anteil der verbrauchten Energie (kWh gegen Liter) oder gilt als „nicht
  gemessen“.
- Benzin oder Diesel ohne Sensor: zwischen zwei Tankungen mit von Hand eingetragenem Stand. Sonst zählt das
  Gekaufte als verbraucht.
- Die Übersicht zeigt bei jeder Zahl die Herkunft: gemessen, Schätzung des Bordcomputers oder angenommen.

| Enthalten | Nicht enthalten |
|---|---|
| Erfasste Tank- und Ladevorgänge, dazu das Laden zu Hause laut Steckdose | Kreditzinsen |
| Für dieselben km: der Kraftstoff, den das alte Auto gebraucht hätte | Parken, Maut, Bußgelder |
| Steuer, Versicherung und Wartung pro Jahr für beide Autos, tageweise | Reifen oder Defekte, die nicht in den Jahreskosten stehen |
| Optional: erwartete Reparaturen des alten, Wertverlust des neuen Autos | Der Wertverlust des alten Autos nach dem Verkauf |
| Investition = Kaufpreis + Zusatzkosten − Verkauf des alten Autos | |

Die optionalen Felder sind anfangs leer und zählen als 0. Die Übersicht fasst das unter *Was ist enthalten*
zusammen.

### Wie das Auto bezahlt wird

Der optionale Schritt **Bezahlung** (und die Karte in Übersicht und Diagrammen): Anzahlung, der mit dem alten
Auto bezahlte Teil, Raten, erstes Datum (leer: ein Monat nach dem Startdatum), Schlussrate und der durch das
alte Auto gedeckte Teil. Raten gelten als bezahlt, wenn ihr Tag kommt. Die Karte zeigt dein bisher
ausgegebenes eigenes Geld neben der Ersparnis; die Amortisation bleibt auf der ganzen Investition. Du wirst
gewarnt, wenn die Beträge nicht Preis + Zusatzkosten (dort die Zinsen eintragen) oder den Verkaufspreis des
alten Autos ergeben. Keine Konto- oder Vertragsnummern. Die Aktion `car_costs.set_payment_plan` setzt dieselben
Felder auf einmal.

## Datenschutz

**Bleibt in deinem Home Assistant:** Einträge, Beträge, Fahrzeugdaten, Zahlungsplan, Ladekarten, Bonfotos
(`/media/car_costs`) und verbundene Handys (Tokens nur als Hash). Es gibt kein Car-Costs-Konto, keinen Server
und keine Statistik.

**Verlässt dein Zuhause, und nur wenn du die Funktion nutzt:**

| An | Was | Wann |
|---|---|---|
| [MobiData BW](https://www.mobidata-bw.de/) / [Open Charge Map](https://openchargemap.org/) | die auf etwa 1 km gerundeten Koordinaten der Gegend und der Umkreis (an Open Charge Map auch dein Schlüssel) | Reiter Karte, Ladesäulen in Deutschland / ohne nationale Quelle (Open Charge Map in beiden Fällen) |
| [Tankerkönig](https://creativecommons.tankerkoenig.de/) / [data.economie.gouv.fr](https://data.economie.gouv.fr/) | dieselbe gerundete Gegend und der Umkreis (an Tankerkönig auch dein Schlüssel) | Reiter Karte, Tankstellen in Deutschland mit deinem Schlüssel / in Frankreich |
| Spanisches Ministerium | die Nummern der umliegenden Provinzen, keine Koordinaten | Reiter Karte, Tankstellen in Spanien |
| MIMIT, DGEG, NDW, data.gouv.fr, Digitraffic, Bundesnetzagentur | nichts über dich oder deinen Standort: die Datei des ganzen Landes wird geladen | Reiter Karte, in oder nahe diesem Land |
| [OpenStreetMap](https://www.openstreetmap.org/)-Kacheln | die angesehenen Kartenausschnitte (von Home Assistant geholt, nicht vom Handy) | Reiter Auto und Karte |
| GitHub (Release `data` von [car-costs-data](https://github.com/EdisonACDC/car-costs-data)) | die Namen der Quadrate von 2° um die Karte (z. B. `n44_e008`), sonst nichts | Karte, höchstens einmal pro Woche je Quadrat, der Index alle 6 Stunden |
| [Overpass API](https://overpass-api.de/) (OpenStreetMap; `overpass.private.coffee`, wenn ausgelastet), nur wenn GitHub nichts hat | ein Rechteck um die Gegend, in Quadraten von 0,1° (etwa 11 km), und die Abfrage nach Ladesäulen und Tankstellen | Karte, höchstens einmal pro Woche je Gegend |
| [Nominatim](https://nominatim.openstreetmap.org/) | Name und Ort der Tankstelle, wie im Eintrag geschrieben | von selbst, für eine Station im Eintrag ohne Position; zuerst wird sie unter den Säulen oder Tankstellen um das Zuhause gesucht (Zeilen oben) |
| [Nominatim](https://nominatim.openstreetmap.org/) | die Position des geparkten Autos (etwa 10 m) und die Sprache | nur mit eingeschalteter *ungefährer Adresse* (anfangs aus), für einen Parkplatz fern von zu Hause; jeder Ort wird einmal gefragt |
| [Photon](https://photon.komoot.io/) (komoot) | was du ins Suchfeld tippst (mindestens 3 Buchstaben) und eine Sprache; keine Position und keine Adresse von zu Hause | nur während du dort tippst; höchstens eine Anfrage pro Sekunde, Antworten einen Tag im Speicher, nichts auf der Platte |
| Die Betreiberseite der Ladesäule (m8mit / has·to·be) | nur die ID des Punkts (z. B. `CS0002` und seine Nummer) aus einem gescannten QR-Code | beim Scannen, beim Öffnen dieser Säule, vor *Starten und bezahlen* und mit *Ladepunktdaten jetzt aktualisieren*; höchstens alle 5 Minuten |
| Die gewählte KI | das Bonfoto und die Anweisung, es zu lesen | beim Scannen eines Bons |

*Navigieren* öffnet Apple Karten oder Google Maps mit der Position der Station. IBAN, Vertragsnummern oder
Kennzeichen werden nicht abgefragt.

## Quellenangaben

- Karte: © [OpenStreetMap](https://www.openstreetmap.org/copyright)-Mitwirkende; Suche mit Nominatim; Vorschläge beim Tippen von [Photon](https://photon.komoot.io/) (komoot) über dieselben Daten (die [Nutzungsregeln von Nominatim](https://operations.osmfoundation.org/policies/nominatim/) verbieten Autovervollständigung).
- Ladesäulen und Tankstellen in jedem Land: © [OpenStreetMap](https://www.openstreetmap.org/copyright)-Mitwirkende, [ODbL](https://opendatacommons.org/licenses/odbl/), über die [Overpass API](https://overpass-api.de/).
- Ladesäulen und Kraftstoff: die Quellen unter [Länder und Quellen](#länder-und-quellen), genannt auf der Karte
  und in den Einstellungen der App. Spritpreise in Deutschland: Daten:
  [Tankerkönig](https://creativecommons.tankerkoenig.de/) / MTS-K,
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Italien: Fonte: MIMIT, IODL 2.0. Deutsches Ladesäulenregister: Bundesnetzagentur.de,
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Frankreich: Licence
  Ouverte 2.0. Finnland: Source: Fintraffic / digitraffic.fi, license CC 4.0 BY (bearbeitet).

## Sprache

Car Costs nutzt die Sprache von Home Assistant, ohne Auswahl. Panel und Karte folgen der Sprache im
Benutzerprofil und wechseln sofort. Die Handy-App (ohne Konto), Benachrichtigungen und Seitenmenü folgen
**Einstellungen → System → Allgemein → Sprache**; das Handy übernimmt eine Änderung beim nächsten Kontakt mit
Home Assistant. Datum, Zahlen und Währung folgen derselben Sprache. Andere Sprachen sehen Englisch. In den
Einstellungen der App kannst du auf einem Gerät trotzdem eine Sprache festlegen.

## KI für Kassenbons

Fotografiere den Bon mit **＋ → 📷 Beleg**: Das Foto geht an die **AI-Task**-Entität, die du gewählt hast,
und sie liefert Datum, Tankstelle, Liter oder kWh und Summe. Du siehst das ausgefüllte Formular, fehlende
Felder sind rot, und drückst **Speichern**.

- **Kostenlos**: Google Gemini, mit einem kostenlosen Schlüssel aus [Google AI Studio](https://aistudio.google.com/apikey),
  hinzugefügt über die Home-Assistant-Integration *Google Generative AI*.
- Auch **OpenAI**, **Anthropic** oder **Ollama** mit einem Vision-Modell.
- **Was gesendet wird**: nur das Foto des Bons und die Anweisung, ihn zu lesen. Sonst nichts aus deinem
  Zuhause. Das Foto bleibt in `/media/car_costs` und wird mit dem Eintrag gelöscht; Fotos, die in
  keinem Eintrag landen, werden nach 24 Stunden gelöscht (nicht die, die noch aufs Lesen warten).
- Ohne KI bittet dich die App, das Formular von Hand auszufüllen.
- **Ist der Dienst ausgelastet** (503, 429, Zeitüberschreitung), versucht es die App nach 2, 5 und 12 Sekunden
  erneut; du kannst eine **Ersatz-AI-Task** wählen. Klappt es nicht: **Erneut versuchen** mit demselben Foto oder
  **von Hand eingeben**. Ein noch nicht gelesenes Foto bleibt im Menü **＋**, bis du es speicherst oder verwirfst
  (die letzten 5).

## App auf dem Handy

Das Handy braucht **kein** Home-Assistant-Konto und sieht nie einen Home-Assistant-Login. Es fragt den Zugriff an und du bestätigst, wie die Bestätigung der Eltern in Family Hub:

1. In **Autokosten → Einstellungen → App auf dem Handy** steht ein **QR-Code** mit der Adresse der App (kein Geheimnis darin). Scanne ihn mit dem Handy.
2. **iPhone:** In Safari Teilen → *Zum Home-Bildschirm*, dann das Symbol öffnen. **Android / PC:** Die App kann sofort anfragen (und bietet *App installieren* an).
3. Die App zeigt **Zugriff anfragen** mit dem Namen des Handys. Tippe darauf: Das Handy zeigt „Bestätige auf dem Handy von Home Assistant – Code **4821**“.
4. Home Assistant sendet eine **Benachrichtigung** mit *Annehmen* / *Ablehnen* (an die Handys unter *Anfragen melden an*), eine dauerhafte Benachrichtigung und zeigt die Anfrage im Panel (**Offene Anfragen**) mit demselben Code. Prüfe, ob der Code der auf dem Handy ist, dann nimm an. Aus der Benachrichtigung: *Ansehen und hinzufügen*, alle Autos. Im Panel wählst du Rechte (*Nur ansehen*, *Ansehen und hinzufügen*, *Ansehen, hinzufügen und ändern*) und Autos.
5. Das Handy erhält sein Token (256 Bit, in Home Assistant nur als SHA-256-Hash, alle 30 Tage erneuert) und öffnet die App. Das Symbol fragt nie wieder nach einem Link.

- Eine Anfrage gilt 10 Minuten. Höchstens 3 warten gleichzeitig und 5 pro Stunde und Adresse; mehr ergibt `429`. Vor der Annahme werden keine Daten (Autos, Beträge, Namen) herausgegeben, und das Token wird nur einmal übergeben.
- **Verbundene Handys** stehen in der Liste im Panel (Name, letzter Zugriff, Rechte). Du kannst eines umbenennen, Rechte und Autos ändern, es trennen (es stoppt sofort) oder ein *neues Handy* an seiner Stelle verbinden. Die letzten Ereignisse stehen auch dort.
- *Andere Wege* (ohne Companion-App): ein Link mit Einmal-Code (24 Stunden, hinter dem `#` der Adresse), als QR-Code, und *Link einfügen* auf dem Handy.
- Ein Handy bekommt nur die Autos und Aktionen, die du ihm gegeben hast, unter `/api/car_costs/app/…`. Es erhält nie Entitäten, die Konfiguration oder sonst etwas aus Home Assistant. Anfragen sind pro Handy und pro Adresse begrenzt.
- Automationen: Das Ereignis `car_costs_phone_request` (`request_id`, `name`, `status`) wird bei Anfrage und Entscheidung ausgelöst.
- Ohne externe Adresse (Nabu Casa oder externe URL von Home Assistant) warnt das Panel, dass die App nur zu Hause funktioniert. Die letzte Übersicht bleibt offline verfügbar.

**Aktualisierungen.** Die App folgt der Integration von selbst: Nach dem Update in HACS und dem Neustart fragt
sie die Version ab (beim Öffnen, beim Zurückholen und alle 20 Sekunden, solange sie offen ist), meldet den
Neustart, lädt dann die neue Version und zeigt einmal die Neuerungen. Bei offenem Formular wartet sie. Von
0.4.0b1 oder älter die App einmal schließen und neu öffnen.

## Dienste

| Dienst | Felder |
|---|---|
| `car_costs.add_refuel` | `liters`, `total_cost`, `odometer`, `date`, `station`, `note`, `latitude` + `longitude` |
| `car_costs.add_charge` | `kwh`, `total_cost` (leer = Hauspreis, bei öffentlicher Ladung der Ladesäulenpreis), `location` home/public |
| `car_costs.scan_receipt` | `image` (Medien oder Dateipfad), `auto_add` |
| `car_costs.set_payment_plan` | wie das Auto bezahlt wird (`pay_down`, `pay_down_old`, `pay_count`, `pay_amount`, `pay_first`, `pay_balloon`, `pay_balloon_old`) |
| `car_costs.set_home_place` | ein weiterer Zuhause-Ort (`name`, `price` pro kWh, `from_car` oder `zone` oder `latitude` + `longitude`; `place_id` zum Ändern) |
| `car_costs.delete_home_place` | `place_id` |
| `car_costs.set_charge_card` | Ladekarte anlegen oder ändern (`card_id` zum Ändern, `name`, `network`, `monthly_fee`, `price_ac`, `price_dc`, `roaming_ac`, `roaming_dc`, `penalty_ac`, `grace_ac`, `penalty_dc`, `grace_dc`, `since`, `default`) |
| `car_costs.delete_charge_card` | `card_id` |
| `car_costs.set_station_penalty` | Blockiergebühr einer Säule: `station`, `penalty_per_min`, `grace_min` |
| `car_costs.update_entry` | `entry_id` + die zu ändernden Felder |
| `car_costs.delete_entry` | `entry_id` (löscht auch das Foto) |
| `car_costs.set_charge_point` | der benutzte Ladepunkt (`evse`, sein EVSE-Code), für die folgende Ladung |
| `car_costs.report_qr_read` | wie die App einen QR-Code gesucht hat (`result`: read, no_qr, unreadable, no_decoder; Größe, Versuche, Zeit), ins Protokoll |

`add_charge` und `update_entry` nehmen auch `card`, `card_network` (own/roaming), `current` (ac/dc), `duration_min`, `penalty_per_min`, `grace_min`.

Das Ereignis `car_costs_receipt_scanned` wird nach jedem Bon ausgelöst (praktisch für eine Benachrichtigung).

## Karte

Die Lovelace-Karte wird von der Integration geladen, es ist keine Ressource hinzuzufügen:

```yaml
type: custom:car-costs-card
# config_entry_id: ...   # nur wenn du mehrere Autos verfolgst
# limit: 15
```

## FAQ

**Brauche ich eine Wallbox oder eine smarte Steckdose?** Nein. Ohne sie trägst du die Ladungen zu Hause von
Hand ein. Mit einem kWh-Sensor werden sie automatisch gezählt, von Hand gibst du dann nur Ladungen
außer Haus ein.

**Brauche ich MySkoda?** Nein. Jeder Sensor mit dem Kilometerstand genügt; ohne ihn kommen die Kilometer aus den Tankungen.

**Brauche ich die KI?** Nein, sie liest nur Fotos von Bons. Alles lässt sich von Hand eingeben.

**Brauche ich ein Add-on?** Nein. Auch der Supervisor ist nicht nötig.

**Wo liegen meine Daten?** Im Speicher von Home Assistant (eine Datei pro Auto) und, für Fotos, in
`/media/car_costs`. Dein Zuhause verlassen: das Foto des Bons an die gewählte KI und, wenn du den Reiter Auto
oder Karte öffnest, was unter *Dein Auto und die Karte* steht.

**Und der Verlauf?** Jede Nacht wird eine Momentaufnahme der Summen gespeichert (bis zu 5 Jahre): Die Diagramme brauchen sie.

**Funktioniert es in anderen Sprachen?** Deutsch, Englisch, Italienisch und Tschechisch, nach der Sprache von
Home Assistant; andere sehen Englisch.

## Stand und Grenzen

- Abgedeckt durch automatische Tests (pytest auf einem Test-Home-Assistant) und, für Panel und App, in einem
  Browser gegen einen **simulierten** Home Assistant.
- Auf einer echten Installation mit einem Škoda über MySkoda geprüft: echte Kosten und Vergleich, Zahlungsplan,
  Reiter Auto mit Schließzustand und Uhrzeit der Daten, Karte mit MobiData BW und Tankerkönig, Zuordnung der
  Stationsnamen, Ladekarte, automatische Aktualisierung der Handy-App.
- 0.5.0 wurde an einem echten Plug-in-Hybrid geprüft: gemessene km aus dem Verlauf neu berechnet, Benzin vor den
  Ablesungen geschätzt und danach gemessen, Elektro- und Benzin-km des Monats, Punkte einer Säule mit Stecker,
  Leistung, Preis und Status von der Seite des QR-Codes, *Starten und bezahlen*, die untere Leiste.
- Im Alltag weniger erprobt: die neuen Quellen außerhalb Deutschlands (in der Entwicklung von den echten
  Diensten geladen und gelesen, noch nicht auf einer Installation im Ausland benutzt), Lade- und Blockiergebühr-Hinweise, Open Charge Map, andere Automarken. Bitte
  [melde](https://github.com/EdisonACDC/car-costs/issues), was nicht passt.
- Erkannte Ladungen sind Schätzungen (Ladeverluste fehlen).
- In den ersten Wochen schwanken die Zahlen: Das Benzin des neuen Autos wird beim Tanken gezählt, die
  Kosten des alten pro gefahrenem Kilometer.
- Autos, Tankstellen und Beträge in den Screenshots sind erfunden.

## Dank

Ideen zu Fahrzeugart, elektrischen/Benzin-km, Ladesäulenpreis, Währungen und Tschechisch von
[@ziat007](https://github.com/ziat007) ([PR #1](https://github.com/EdisonACDC/car-costs/pull/1)).

## ☕ Spendiere mir einen Kaffee

Wenn dir Car Costs hilft, kannst du mir einen Kaffee spendieren: **[ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)**

Und gib dem Repo gern einen ⭐ – das hilft anderen, es zu finden.

## Entwicklung

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements_test.txt
pytest
ruff check . && ruff format --check .
mypy
```

App und Panel im Browser, gegen einen simulierten Home Assistant (Node.js):

```bash
cd tools/e2e
npm install && npx playwright install chromium
node run.mjs          # Prüfungen und Screenshots
node make_docs.mjs    # Bilder für die README
```

## Lizenz

MIT, siehe [LICENSE](LICENSE). Änderungen: [CHANGELOG.md](CHANGELOG.md).
