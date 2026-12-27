<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/dark_logo.png"><img src="docs/images/logo.png" alt="Car Costs" width="420"></picture></p>

<p align="center">
  <a href="https://github.com/EdisonACDC/car-costs/releases"><img alt="Downloads" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FEdisonACDC%2Fcar-costs%2Fbadges%2Fdownloads.json&cacheSeconds=3600&label=Downloads"></a>
  <a href="https://analytics.home-assistant.io/custom_integrations.json"><img alt="Active installations" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FEdisonACDC%2Fcar-costs%2Fbadges%2Finstalls.json&cacheSeconds=3600&label=Active%20installations"></a>
  <br>
  <sub>Downloads also include updates; active installations come from Home Assistant Analytics (only people who turned on analytics).</sub>
</p>

<p align="center">
  <b>English</b> · <a href="README.it.md">Italiano</a> · <a href="README.de.md">Deutsch</a> · <a href="README.cs.md">Čeština</a>
</p>

<p align="center">
  What does your new car really cost – petrol and electricity – and what would the old one have cost
  for the same kilometres? Car Costs works it out every day and tells you when the purchase pays for itself.
</p>

<p align="center">
  <a href="https://github.com/EdisonACDC/car-costs/releases/latest"><img src="https://img.shields.io/github/v/release/EdisonACDC/car-costs" alt="Release"></a>
  <a href="https://hacs.xyz/"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5.svg" alt="HACS custom"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/EdisonACDC/car-costs" alt="License"></a>
  <a href="https://ko-fi.com/edisonacdc"><img src="https://img.shields.io/badge/Ko--fi-Support%20on%20Ko--fi-FF5E5B?logo=kofi&logoColor=white" alt="Support on Ko-fi"></a>
</p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=EdisonACDC&repository=car-costs&category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Open your Home Assistant and open the Car Costs integration in HACS"></a>
</p>

<p align="center">
  <img src="docs/images/demo.gif" width="300" alt="Car Costs: receipt photo, filled-in form, saved, overview updated">
</p>

<p align="center">
  <img src="docs/images/screenshots.png" alt="Car Costs screenshots, light and dark: overview, log, charts, receipt form, tablet">
</p>

<p align="center">
  <img src="docs/images/v053-tankerkoenig-bloccata.png" width="150" alt="Settings: Tankerkönig blocked the key, said why and when it is asked again (demo)">
</p>

<p align="center"><sub>0.5.3: a key blocked by Tankerkönig, with when it is asked again. Demo data.</sub></p>

<p align="center">
  <img src="docs/images/v052-estrazione.png" width="150" alt="Map: the day of the MIMIT extraction (demo)">
  <img src="docs/images/v0522-prezzi-vecchi.png" width="150" alt="Map: prices older than two days, in orange (demo)">
</p>

<p align="center"><sub>0.5.2: the day of the MIMIT extraction · prices older than two days in orange. Demo data.</sub></p>

<p align="center">
  <img src="docs/images/v051-km.png" width="150" alt="Km card (demo)">
  <img src="docs/images/v051-vercelli.png" width="150" alt="Map in Vercelli (demo)">
  <img src="docs/images/v051-chiavi-http.png" width="150" alt="Keys over http (demo)">
  <img src="docs/images/v051-auto-non-collegata.png" width="150" alt="Car not connected (demo)">
</p>

<p align="center"><sub>0.5.1 on a phone (390×844): km card · map · keys over http · car not connected. Demo data.</sub></p>

<p align="center">
  <img src="docs/images/v050-auto.png" width="150" alt="Car tab">
  <img src="docs/images/v050-spese.png" width="150" alt="Costs">
  <img src="docs/images/v050-mappa.png" width="150" alt="Map with a station's charge points">
  <img src="docs/images/v050-registro.png" width="150" alt="Log">
  <img src="docs/images/v050-avvisi.png" width="150" alt="Settings → Alerts">
</p>

<p align="center"><sub>0.5.0 on a phone (390×844): Car · Costs · Map with a station · Log · Settings → Alerts. Demo data.</sub></p>

## Features

- **Car Costs in the side menu** of Home Assistant: a "glass" app that fits phone, tablet and PC, in the
  light or dark theme of Home Assistant. No second login, no add-on.
- **Kilometres** from the odometer (for example the **MySkoda** integration) or from the refuels.
- **Home electricity** from the kWh sensor of your plug or wallbox, at the price of your home.
- **Refuels and charges** by hand, with the services, or from a **photo of the receipt**: an AI reads it,
  you check the filled-in form and save. The photo stays with the entry.
- **Comparison**: for each kilometre, the old car would have used `consumption × fuel price` (fixed, or from a sensor).
- **Yearly fixed costs** (tax, insurance, maintenance) of both cars, spread per day.
- **Payback**: investment = price + extra costs − sale of the old car; share recovered and expected break-even date.
- **Charts**: monthly spending, cumulative savings, €/100 km, petrol and electricity.
- **Petrol/diesel, plug-in hybrid or electric:** share of electric kilometres (from your km sensors, or
  estimated from the electric consumption) and consumption and cost per 100 km.
- **Phone app** (linked with a QR code, no Home Assistant account; installable, works offline with the last summary) and the Lovelace card `car-costs-card`.
- **Your car:** battery, charging, climate, lock and position from your car integration, with commands, and
  charges recognised by themselves.
- A **map** of chargers and petrol stations in every country (OpenStreetMap when its public servers answer, Open Charge Map with a free optional key), with prices where a national source has them, together with **your own paid prices**.
- **Real cost of the km**, **how the car is paid** (down payment, instalments, balloon) and **charging cards**
  (also an *ADAC e-Charge* preset), with notices to unplug and before a blocking fee starts.
- **The station's QR and ⚡ Start and pay**, charge points by code (DC/AC) with plug, power, state and price,
  **PDF receipts**, and three modes: only the spending, the old car, or a reference car.
- **Measured electric and petrol km**, with climate and standby losses apart, recounted from the history.
- **Cheap refuel alert** (off by default): the cheapest place near the car when battery or tank run low.
- A **bottom bar** (Car · Costs · ＋ · Map · Log) and a **search on the map**.
- **EUR, CZK or GBP.** English, Italian, German and Czech, following Home Assistant's language.

## Requirements

- **Home Assistant** 2025.8 or newer, and [HACS](https://hacs.xyz/) to install.
- **A car integration is optional.** With **MySkoda** (or another one) you get the km, the Car tab and the real
  cost of the km; without it, km come from a sensor or from your refuels.
- **For receipt photos (optional):** an **AI Task** entity that reads images, for example Google Gemini with a
  free key.
- **For prices on the map (optional):** most countries need nothing (see [Countries and sources](#countries-and-sources)).
  Germany's petrol prices need a free [Tankerkönig API key](https://creativecommons.tankerkoenig.de/) or Home
  Assistant's Tankerkönig integration. The map itself needs no key: positions of charging and petrol stations
  come from OpenStreetMap everywhere; a free [Open Charge Map](https://openchargemap.org/) key only adds details.
  Home Assistant's Tankerkönig integration is used through its sensors only: Car Costs never reads its key. With a key
  of its own, Tankerkönig is asked at most once every 5 minutes.
- **Optional:** a plug or wallbox with a kWh sensor; Nabu Casa or an external URL to use the phone app away from home.

## Installation

1. **Install the integration.** In HACS, search for **Car Costs**, open it, choose **Download**, then restart
   Home Assistant.
   *Until it is in HACS's default list, or to try a beta:* open **⋮ → Custom repositories**, add
   `https://github.com/EdisonACDC/car-costs` as an **Integration**, then install **Car Costs** as above.
2. **Add it.** Go to **Settings → Devices & services → Add integration → Car Costs** and follow the steps.
3. **Open "Car Costs"** from the side menu. The panel appears by itself.

> **Mind the name in the Marketplace.** If other projects called "Car Costs" show up, choose the one of
> type **Integration**, by **EdisonACDC**.

## Configuration

The first setup asks only two things: **🚗 My car** (name, type, currency, the car's device if any, odometer sensor, delivery
date and odometer, side menu) and **⚖️ Comparison** (*What do you want to know?*, see below, with the other car's data).
Everything else is completed later from **Settings → Devices & services → Car Costs → Configure**: the options open on
a **menu**, and each section opens alone and is saved with one *Submit*, the rest stays as it is. Until the yearly costs
are entered, Home Assistant's *Repairs* shows *complete the fixed costs*.

<p align="center">
  <img src="docs/images/v0514-opzioni.png" width="300" alt="The options' menu: eight sections">
  <img src="docs/images/v0514-chiavi-app.png" width="300" alt="Settings in the app: the Keys and sources card, with a made-up key">
</p>

1. **🚗 My car**: name, type (petrol/diesel, plug-in hybrid, electric), the car's device (MySkoda or any car integration;
   a second page shows the entities found, to check or correct), odometer, electric km and petrol km sensors, usable
   battery, charging efficiency, the most AC/DC power, tank, electric consumption, odometer and date at delivery.
2. **⚖️ Comparison**: only the spending, the old car or a reference car; then its fuel, consumption, fuel price (or a
   sensor, or Tankerkönig) and sale price, or the reference car's purchase price.
3. **💶 Purchase and instalments**: price, extra costs (wallbox, registration…), down payment, instalments, balloon
   payment and what the old car covers, the years to spread the purchase over.
4. **📅 Fixed costs**: tax, insurance and maintenance with the day each is due; those of the other car only when
   comparing; the expected repairs of the old car and the value loss of the new one.
5. **⚡ Electricity at home and receipts**: price at home (or a price sensor), the kWh sensor of the plug or wallbox, the
   public charging price per kWh, the **AI Task** entities that read receipts (and a backup one).
6. **🔑 Keys and sources**: the optional Tankerkönig and Open Charge Map keys (hidden while typed, with the link to get a
   free one; empty = no key) and every source of prices, on or off, with its state (*ok at 06:10*, *invalid OCM key*).
7. **🗺️ Map and alerts**: the parked car's approximate address. QR codes and alerts are set in the app.
8. **🖥️ App and menu**: the side menu, the currency, the **total cost of ownership** on the overview.

**Keys from the app.** An administrator can also paste a key in the app: **Settings → Keys and sources → Keys
(optional)**: *Paste*, *Test* (*✓ valid key* or *✗ refused (403)*), *Save* (written in the options, the source is used
at once, without restarting Home Assistant) and *Remove key*. The key is only ever shown as `e82f…3097`, never in the
log; phones linked as guests see neither the keys nor the fields.

**Settings in the app** are cards, one open at a time, with an index of pills at the top: Car · Prices · Cards ·
QR codes · Alerts · Keys and sources · Linked phones · Advanced. The phone remembers the last one opened; *What each
country has* is inside *Keys and sources*, closed until tapped.

With several cars, add the integration once per car; the panel and the app offer a car selector.

### What do you want to know? Three modes

<p align="center">
  <img src="docs/images/modes.png" width="820" alt="The overview in the three modes: only the spending, against the old car, against a reference car (invented data)">
</p>

- **Only the spending** (left): what the car costs, without another car. Spent (in all and this month), the real
  cost of the km driven, €/100 km (petrol, electric, mixed), km driven and % electric, what is in the tank and the
  battery, the **next fixed cost** (tax, insurance or service, from the day it is due) and the payment card. The
  charts show spending per month by kind, €/100 km over time and the prices paid per L and kWh. Optionally the
  **total cost of ownership**: energy + fixed costs + the purchase (the instalments paid, or the price spread over
  the years you mean to keep the car), per month and per km. No *Saved*, no payback, no break-even: the sensors
  for the comparison and the payback are not created.
- **Compare with my old car** (middle): as before. Installations from before 0.5.0b10 stay in this mode.
- **Compare with a reference car** (right): a car you did not own, for example an average diesel. The overview
  says *With it you would have spent X € (±Y)*. Nothing to pay back, unless you enter a purchase price for it.

The mode can be changed at any time under **Configure**: nothing entered is lost, the hidden fields stay saved.

**Start page.** The app and the panel open on the **Car** tab (the first in the bottom bar), or on the overview
without a linked car. Under **Settings → Start page** each phone can choose Car, Overview, Map or *Last opened*.
Notifications and direct links still open their own page.

## Price per kWh and other home places

**In a charge's form** there is a **€/kWh** field next to the total (your currency). Type the price and the total is worked out (kWh × price); type the total and you see the price per kWh. Only the total is saved. If it comes to less than 0.10 per kWh you are asked before saving: most likely a price was typed as the total.

**Other places that count as home** (a parent's house, a second home), each with its own price: *Settings → Prices → Other home places*. Choose where it is: where the car is now, or a Home Assistant zone. When the car is seen charging within 150 m, the charge is saved as a home charge at that price, under the place's name. The position stays in Home Assistant: the app gets names and prices only.

**Icons.** When you enter or change a charge you can give it an icon (mum, friends, family, work, holiday, other home, favourite): the history shows it instead of 🏠 or 🔌.

☕ If this is useful to you: [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## Car type, electric km, currency

- **Measured km.** For a plug-in hybrid with the car's battery and tank level (MySkoda and the like) and a km
  sensor, each change of the km is split by what went down: only the battery → electric km, only the tank →
  petrol km, both → by the energy. A tank drop counts from 3 % and once the next reading confirms it (the
  sensor's 1–2 % of noise is no litre). A battery drop with the km unchanged waits two hours: km arriving late
  make it driving, otherwise it is *Climate while parked* or *Standby losses* (at most 1.5 kWh a day plus the
  climate). The km before the first reading are an estimate, shown apart (*4.5 L estimated (on-board
  computer) before 02/12 · 0 L measured after*). When the rules change, everything is recounted from the
  history Home Assistant recorded; *Settings → Advanced → Recalculate from history* does it by hand.

- **Electric share.** With the optional *electric km* and/or *petrol km* sensors (for example from MySkoda) the
  share uses real kilometres. The first value Car Costs reads is the starting point (it needs the odometer
  sensor or km from refuels), and the sensors are used once they have covered 50 km. Without them it is an
  estimate from the electric consumption you give; an electric car counts as 100 %.
- **Sensors:** electric km, petrol/diesel km, consumption on petrol km, electric consumption, electric share,
  fuel cost per 100 petrol km, electricity cost per 100 electric km. The electric ones start disabled for a
  petrol/diesel car.
- **Public charging price:** used for a public charge entered (or read from a receipt) without an amount.
- **Currency** (EUR, CZK, GBP) changes units and labels only. Amounts already saved are **not converted**.

**Trips.** One journey is one trip: by the km the car's own trip counter started from, else its movement sensor (stops under an hour with no charge stay in it), else the readings, with the times marked ≈. Departure and arrival towns appear when *show the car's approximate address* is on (the position, rounded to about 100 m, goes to OpenStreetMap; home never does). Km wait until the tank and battery say what drove them. The climate on before leaving is not driving: it is in "Climate and stops", shown apart on the trip, and not in the kWh/100 km.

☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## Your car and the map

<p align="center">
  <img src="docs/images/car-map.png" alt="Car tab and Map tab, light and dark (invented data on a drawn test map)">
</p>

<p align="center">
  <img src="docs/images/map-pc.png" width="820" alt="The map on a PC with the list beside it (invented data)">
</p>

<p align="center">
  <img src="docs/images/payment.png" width="480" alt="How the car is paid, light and dark (invented data)">
</p>

- **Link your car.** In the section *🚗 My car* choose the car's device, from any car integration. Car Costs finds
  its entities by domain and device class (battery, charging state, power, ranges, fuel level, position,
  climate, charging switch, charge limit, lock, horn and lights, doors and windows, picture). The next step lists
  what it found; every role can be changed or emptied. Without a device nothing new appears.
- **Car tab:** picture, battery ring with the charge limit, charging start/stop and limit, ranges, climate and
  window defrosting, lock state and open doors or windows, lock/unlock, horn and lights, position. In the panel
  it updates live; on the phone every 30 seconds. Starting or stopping a charge, unlocking and the horn ask first.
  If the lock needs a code (S-PIN) there is a field for it: the code is passed to the car and **never saved**.
- **How old it is:** the Security card says the time of the car's data (its *last update* sensor). Older than 15
  minutes, it warns and offers **↻ Update status**, which wakes the car at most once every 10 minutes. An open
  boot, bonnet, door or window is named in red.
- **Phones** can only read it, unless you give them **Command the car** (off by default). A phone can only send
  the commands of a fixed list, never a Home Assistant service. The activity list says who did what.
- **Charges recognised by themselves** (needs charging state and battery level): kWh ≈ (end % − start %) ×
  usable battery capacity (default 19.7 kWh; set yours). At home with a meter on the home socket nothing is
  added, the meter already counts it. At home without a meter it is a home charge. Elsewhere it is a public
  charge **to confirm**, priced at your public price (0 if you gave none). A notification offers *Add receipt* /
  *That's fine*, to the phones chosen under *Notify requests to*. Entering the same charge by hand or from a
  receipt (same day, kWh within 10 %) completes it instead of adding a second one. It is an estimate: charging
  losses are not in it.
- **Map tab:** chargers and petrol stations within 5, 10 or 25 km of the car or home, cheapest highlighted,
  *Navigate* (Apple or Google Maps) and *Record here*.
  - **Chargers and petrol stations** come from official open sources, chosen by the country of the car or home
    (near a border, both sides): see [Countries and sources](#countries-and-sources). Each station shows its
    country, source, currency and the time of its price. A price is shown only when published.
  - **My prices:** what you paid away from home, with the date.
  - **On a tablet or PC** the map is full height with the list beside it, and the two follow each other; on a
    phone ⛶ opens it full screen. Near pins become one with their number; green is cheapest, red dearest.
  - **Prices:** the time of the last update and ↻; asked again by itself while open (chargers 15 minutes, petrol
    5). Order by price or distance, *only free*, *suitable for my car*. A price you paid at a station without a known position
    is matched by the station's name, or you put it on the map with one tap. Petrol prices: Daten: Tankerkönig /
    MTS-K, CC BY 4.0.
- **Receipt photo** in the refuel and charge forms (it fills only the empty fields); add, change or remove the
  photo of a saved entry.
- **Reset home charging** (Settings in the panel, administrators): forgets the kWh and cost counted by the home
  meter, all or from a date. Entries made by hand stay.
- **Where the car is:** car integrations usually send a position only once the car is parked. The card says
  *Parked here at HH:MM*; within 150 m of home it is *At home* (also with a smaller home zone). If the car moves
  (motion sensor) or a trip ended later, it reads *On the road – last parking position at HH:MM*; if the km rise or
  the lock changes but the position does not, it says the position is not updated yet. **↻ Update position** is the
  same refresh command (at most every 10 minutes); **Open in Maps** opens Apple or Google Maps. The
  **approximate address** is switched on in the section *🗺️ Map and alerts* (off by default).
- **Places of your entries:** a refuel or charge of today away from home takes the car's position (or, without
  it, the phone's, if you allow it). In an entry, **📍 Put on the map**: tap the spot, *Use my position* or pick a
  station of the list. A station without a position is searched by its name in OpenStreetMap (Nominatim); the
  entry then asks *Is this the place?* **My prices** in the map lists what you paid, placed or not.
- **What leaves your home** when you open these tabs: the area's coordinates rounded to about 1 km and the
  radius (to the charger and fuel services that ask by area; most national sources get nothing, see Privacy), and the map tiles being looked at (to OpenStreetMap, fetched by
  Home Assistant, not by the phone). For an entry whose station has no position, **the station's name and town as
  written in it** go to Nominatim (once, at most one request a second). No car data, positions or amounts
  (except for the *approximate address*, if you switch it on).
  Tapping *Navigate* opens Apple or Google Maps.

### Looking for a place before you leave

Above the map, **Search a place or an address** suggests places while you type. Choose one and the map goes there: a 📍 *Destination* pin, chargers and petrol stations within 5, 10 or 25 km of it from the sources of
**that** country (OpenStreetMap everywhere, prices where a national source has them, see below), distances from the destination, the same sorting and filters. 🚙 *Car* · 🏠 *Home* · 📍 *Destination* switch between them.
**Take me there** opens navigation in the app chosen in *Settings → QR codes of charging stations → Open in Maps with* (Apple Maps, Google Maps, Waze; default: Apple's on Apple devices, else Google's); **Save as favourite** keeps a station. The last 5 destinations and your favourites stay in that phone or browser only, and can be deleted.

### The station's QR and ⚡ Start and pay

Many stations are paid without a card, through the QR on the station (Apple Pay, PayPal, a card on the operator's page). When the car is parked within 50 m of a station on the map, or the phone is there, and no QR is saved for it, the app proposes to scan it: one tap opens the camera inside the app, and the QR read is saved on that station (one for each charge point). From then on **⚡ Start and pay** — on the map, in the *Car* card and in the arrival notice — opens that link in the phone's browser, or in the one chosen in *Open payments with* (Chrome, Safari, Firefox, Edge; kept on each phone). If that browser does not open, the app says so once and then uses the normal link. Car Costs never pays and never sees card data; the receipt is merged with the charge as usual.
Fake QR stickers are a known scam: only https links are kept, the domain is always shown, an unknown domain or a link without the station's ID is saved only after a warning, and a QR with another domain never replaces a saved one without asking. The links stay in your Home Assistant; *Settings → QR codes of charging stations* lists them (Remove, Scan again) and has the options and the radius. The camera needs https (Nabu Casa or an external address); otherwise choose a photo of the QR. A photo from the gallery is looked through at several sizes and in parts (a small sticker in a 12 MP photo too); if no QR is found, *Paste the link* takes the link as text, with the same checks. What happened (read, no QR, picture not readable) is written to Home Assistant's log, never the picture.

### AC and DC charge points

**Data from the QR's page (m8mit / has·to·be).** For the QR codes you scanned of operators on that platform, Home Assistant reads from the same public API the operator's page uses the point's plug, power, AC or DC, price per kWh and state (*🟢 free since 11:40*, *🔵 charging*, *🔴 in use*, *⚫ out of order*). Only at the scan, when you open the station or before *Start and pay*, at most every 5 minutes for a pillar (prices once a day), and only the point's ID is sent. If the page does not answer, what was kept is used. The sheet compares AC and DC (*AC 0.35 €/kWh · DC 0.49 €/kWh – with AC you save 29 %*) with the time to 80 %. Tapping *Start and pay* at a free point while the car is plugged in at another point of the pillar asks *Your car seems to be plugged in at point CS0002 · 1 (CCS). Open that one?* Turn it off in *Settings → QR codes of charging stations → Point data from the QR's page*.

The plug of a point only comes from what is certain: a source with the point's ID, your answer, or a charge there faster than your car charges with AC. The point's number (`*1`, `*2`) does not say it: after a scan the app asks once *This point is: CCS (DC) · Type 2 (AC)*, and the **⋯** of every point has *Change plug type*. Points not certain yet are in *Plug type to confirm*.

A station usually has several charge points, each with its own code (EVSE ID, for example `DE*ABC*E1234CS0002*01`) printed on its sticker and in its QR: a CCS cable (DC) and a Type 2 socket (AC). Tapping a station on the map, the bubble and the sheet show its points in two groups, **⚡ DC fast** and **🔌 AC**: the short code as on the sticker (`CS0002 · 01`), plug, power and how much of it your car takes (*11 kW for you*), state (free, busy, unknown), price (public, what you paid on that point, your cards), the QR state and its button: **⚡ Start and pay** or **📷 Scan QR**. Suitable and free points first, DC on top when the car takes it, with the estimate *≈ 25 min to reach 80 %* (current level, usable capacity, effective power). The car's AC and DC power is set in *My car* (11 kW AC and 50 kW DC unless changed; 0 = no DC). A plug-in hybrid does not necessarily charge on AC only: the filter is *Suitable for my car* (Type 2 and CCS).

A QR with the point's code goes to that point by itself; a QR for the whole station, without the point's number, stays on the station and serves all its points: while you charge the app asks *which point?*. The point used is saved with the charge (also from the receipt's PDF) and the station shows *Last time: CS0002 · 01 on 14/11, 0.52 €/kWh*. The arrival notice offers the point you usually use and the other free ones. The same code in different sources (MobiData BW/AFIR, Ladesäulenregister, receipts) is the same point. On the map, the **⋯** of a point with **QR ✓** offers *📷 Scan again* and *Remove QR*; if *Start and pay* does not work (back within seconds, or a 404), the app asks *Has the QR changed?*.

After a scan a screen stays until you tap OK: **✓ QR saved – station · CS0002 · 01 · CCS 50 kW**, with
**⚡ Start and pay now**; then the station's sheet opens with that point lit up and its **QR ✓**. Scanning a QR
already saved says so (*This QR was already saved (CS0002 · 01, since 05/12)*). On top of the sheet, *3 of 4 points
with a QR*. Where the source knows a station's points but not their codes, the codes of your QR codes and receipts
name them (and the one still missing, from the others), so every point shows its code and its QR; the QR codes
of a station are found by the point's code (`*1` = `*01`), by the station's code, or nearby (within 30 m, or 50 m with
the same operator).

### Recognised charges and receipts

With a linked car, a charge away from home appears by itself, **to be confirmed**. Its kWh are estimated from the battery (end − start) × usable capacity ÷ charging efficiency (90% unless set otherwise). A price is only used if it is known (what you paid there, or what the station publishes); otherwise the entry has no cost and counts nowhere until you enter it. Saving the receipt the same day offers to update that entry, so there is one. A receipt can be a photo or a **PDF**; a PDF is read by your AI Task and not kept. In the **+** sheet, *📄 Upload PDF receipt* takes the receipt that came by email (on iPhone: open the email → tap the PDF → Share → Save to Files, then pick the file); on Android, *Share → Car Costs* from the mail app sends it straight to the app. An entry has *📄 Attach PDF*; a receipt already registered is said, never added twice.

### The map on the phone

One row: the search, with **Filters** (⚙︎, with the number of choices that differ from the usual ones) at its right, and a thin line that says what is shown. In **Filters**: radius, chargers and petrol stations, fuel, *All / With a price only / Free only / Suitable for my car*, order; *Apply* takes them over and they are kept on that phone.
The map has the screen; car, home and destination are round buttons on it. The list is a sheet over its lower edge: closed it shows the cheapest station, pulled half up a few of them, pulled all the way up the whole list. Prices close to each other become one group that says from which price (*21 · from 0,34 €*). On a PC or tablet the list stays beside the map.

### Countries and sources

**Petrol stations with prices** come from the national sources below, **without any key** (Germany: the free
Tankerkönig key). **Charging stations** come from [OpenStreetMap](https://www.openstreetmap.org/) through the
public Overpass servers, when they answer (they are free and sometimes down or busy), and from
[Open Charge Map](https://openchargemap.org/) with your **free key (optional, recommended where there is no
national charger source, e.g. Italy, Spain, Portugal)**. Where a country publishes its own charger register,
that is used too.

<p align="center">
  <img src="docs/images/v051-vercelli.png" width="200" alt="The map in Vercelli: charging stations from OpenStreetMap, petrol prices from MIMIT (demo data)">
  <img src="docs/images/v051-fonti.png" width="200" alt="Settings: what each country has (demo data)">
</p>

| Country | Petrol stations | Charging stations | Key |
|---|---|---|---|
| Germany | price ✓ [Tankerkönig](https://creativecommons.tankerkoenig.de/) with your free key or Home Assistant's integration; without it: position ✓ (OpenStreetMap), no price | position ✓ (OpenStreetMap, [MobiData BW](https://www.mobidata-bw.de/), the Bundesnetzagentur's [Ladesäulenregister](https://www.bundesnetzagentur.de/DE/Fachthemen/ElektrizitaetundGas/E-Mobilitaet/Ladesaeulenkarte/start.html)) · price ✓ where published · status ✓ (MobiData BW) | free Tankerkönig key for petrol prices · Open Charge Map key optional |
| Italy | price ✓ [MIMIT Osservaprezzi](https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-prezzi-praticati-e-anagrafica-degli-impianti) (the extraction of the day before, out between 8 and 10: read every morning, the day shown) | position ✓ (OpenStreetMap) · price – · status – | petrol: none · chargers: Open Charge Map key (free, optional) for more |
| France | price ✓ [Prix des carburants](https://www.data.gouv.fr/datasets/prix-des-carburants-en-france-flux-instantane-v2-amelioree) (about every 10 minutes) | position ✓ (OpenStreetMap, [IRVE register](https://www.data.gouv.fr/datasets/beta-bases-nationales-des-points-de-recharge-pour-vehicules-electriques-en-france-irve)) · price only as the operator's text · status – | petrol: none · chargers: Open Charge Map key (free, optional) for more |
| Spain | price ✓ [Ministry's service](https://datos.gob.es/es/catalogo/e05068001-precio-de-carburantes-en-las-gasolineras-espanolas) (every 30 minutes) | position ✓ (OpenStreetMap) · price – · status – | petrol: none · chargers: Open Charge Map key (free, optional) for more |
| Portugal (mainland) | price ✓ [DGEG](https://precoscombustiveis.dgeg.gov.pt/) | position ✓ (OpenStreetMap) · price – · status – | petrol: none · chargers: Open Charge Map key (free, optional) for more |
| Netherlands | position ✓ (OpenStreetMap) · price – | position ✓ (OpenStreetMap, [NDW](https://opendata.ndw.nu/)) · price ✓ · status ✓ (NDW) | petrol: none · chargers: Open Charge Map key (free, optional) for more |
| Finland | position ✓ (OpenStreetMap) · price – | position ✓ (OpenStreetMap, [Digitraffic](https://www.digitraffic.fi/en/road-traffic/afir/)) · price ✓ where published · status – | petrol: none · chargers: Open Charge Map key (free, optional) for more |
| Austria, Belgium, Czechia, Denmark, Luxembourg, Poland, Slovenia, Switzerland and elsewhere | position ✓ (OpenStreetMap) · price – (your own paid prices) | position ✓ (OpenStreetMap) · price – · status – | petrol: none · chargers: Open Charge Map key (free, optional) for more |

- **Optional, more details:** [Open Charge Map](https://openchargemap.org/) with your free key adds stations and
  details everywhere. A key it refuses is said in the app with a link to make a new one; the map works anyway.
- **From car-costs-data first (0.5.2):** once a week the repository
  [car-costs-data](https://github.com/EdisonACDC/car-costs-data) takes the charging and petrol stations of
  Europe from Geofabrik's OpenStreetMap extracts, with the Open Charge Map points under CC BY 4.0, and
  publishes squares of 2° in its release `data`. The integration downloads only the squares around the map,
  without a key: Open Charge Map's points are on the map also without a key of your own. Overpass is asked
  only where those squares have nothing.
- **When Overpass does not answer** and nothing is kept, the map says *OSM charging stations not available right
  now, trying again shortly* and asks again by itself; Open Charge Map and the national sources are shown anyway.
- **OpenStreetMap through Overpass** (a free public service, asked politely): one query for the whole circle
  (at most 25 km, both kinds at once), only when the map is opened or its centre changes, never while you drag
  it; the answer is kept for 7 days in squares of 0.1° in Home Assistant's storage and used by every phone; at
  most about 30 queries an hour. When an instance is busy the other one is tried
  (`overpass-api.de`, `overpass.private.coffee`), then what is kept. A station that a national source also has
  (40 m, same operator) is shown once, with the national price and state and OpenStreetMap's plugs where the
  other has none.
- **Licences:** Tankerkönig CC BY 4.0; MIMIT IODL 2.0; France Licence Ouverte 2.0; Spain reuse with the
  source named; DGEG free use with source and time; NDW CC0 1.0; Digitraffic CC BY 4.0; MobiData BW per data
  set; OpenStreetMap ODbL; Open Charge Map per data provider.

- **Not used:** Austria's E-Control price calculator (its operator says third-party apps may not use it).
  Access points that need a registration are not queried (for example Austria's
  [ladestellen.at](https://www.ladestellen.at/) and Germany's Mobilithek).
- **Switch sources off** in the options, section *🔑 Keys and sources*; each shows its state. *Settings* in the app lists them
  with their credits.
- **Whole-country files** (Italy, Netherlands, Finland, French chargers, Portugal, and Spain's list of
  provinces, Germany's charger register: about 55 MB, looked at once a day and downloaded only when newer) are downloaded in the background to the folder `car_costs_cache` of your configuration, never more
  often than needed; the first time can take a minute. If a source fails, the last good data is shown with its
  time. The French and Dutch files need about 30 MB each on disk (up to 200 MB while being read).
- Prices are shown in the source's currency; nothing is converted.

### Charging cards

- **Settings → Charging cards** (app and panel): name, monthly fee, price per kWh AC and DC on the card's own
  network and at other operators, the names of that network, and optionally a blocking fee per minute after some
  free minutes. A preset (*ADAC e-Charge*: own network Aral pulse / bp pulse 0.55, others 0.75, no fee) gives a
  starting point to change: check your own tariff. No price is built into the calculation.
- **A charge with a card:** card, own network or other operator (proposed from the station), AC or DC, minutes
  plugged in. The cost is kWh × that price, plus the blocking fee if one is set. A total typed by hand stays; a
  receipt's total wins. Each card has an **Active** switch (off: not on the map, in calculations or notices);
  recognised charges start with *No card*, a paid charge says what a card would have cost, and a charge
  where no source has a station becomes a point of your own that the app asks you to name. The monthly fee counts in the month's costs and against the savings; Charts shows each
  card's kWh, cost, price per kWh and per 100 electric km.
- **On the map** each station shows what each card asks next to the public price, and the list is ordered by the
  cheapest way. Where there is no public price, yours is shown. A station's own blocking fee can be set there.
- **Notices** (needs a linked car with charging state and position): when a charge away from home ends and the
  car is still plugged in, *unplug*; if the card you usually use has a blocking fee there, one notice ten minutes
  before it starts and one when it starts.
- If a source of chargers does not answer, it is asked again (three times, then after a minute) and the last good
  answer is shown with its time.

### Cheap refuel alert

*Settings → Alerts* (in Home Assistant's panel, for administrators; off by default). Choose the kind (battery,
petrol, battery + petrol, diesel; the one that suits your car is proposed), the thresholds (battery 20 %, tank
25 %), the radius from the car (1–10 km, 3 by default) and the phones (`notify.mobile_app_…`). When a level goes
below its threshold and a place is within the radius, **one** notice names the cheapest one: for electricity the
real price for your car (AC up to its AC power, DC up to its DC power, active cards and blocking fees included,
and home when it costs less), for petrol or diesel the price now; both lines for a plug-in hybrid. Buttons:
*Take me there*, *Open in Car Costs*, *Start and pay* when the point has a saved QR. Never while charging, at
most once every 3 hours for each kind, again only 10 points lower or more than 5 km away, and optional quiet
hours (22–7). The car's position comes from its integration (MySkoda: after the car is opened or locked), so the
notice comes when the car is parked, not while driving.

## What goes into the payback

**Spent** is the money that went out. The comparison with the old car and the payback use the **real cost of the
km driven**: **Spent − In the tank − In the battery = Real cost**, to the cent. What is left in the car is valued at
the average price you paid. What the car came with was not paid: it is used first, shown apart and left out of the
cost. Electricity bought before the first reading of the battery counts as used, but what was in the battery then
(with the charging losses).

- **The tank is never assumed full.** The starting point is the first real reading of the car's level sensor
  (Home Assistant's history counts too), or an earlier level you wrote in a refuel (*Tank after (%)*).
- From there: used = bought since + (level then − level now) × tank capacity (45 L, set yours in *My car*). No
  full tank is ever needed. Electricity the same way with the battery level and usable capacity.
- The km before the starting point are an estimate: the board computer's average consumption (overall, else the
  mean of the last trips), else the average measured since, else what was bought before.
- A plug-in hybrid's average fuel consumption already covers all its km, so no electricity is added for the km
  before the first battery reading. An electric car never counts more there than was charged.
- Without km counters the electric share follows the energy used (kWh against litres), or reads "not measured".
- Petrol or diesel without a sensor: between two refuels with a level written by hand. Otherwise what was bought
  counts as used.
- The overview says for each number where it comes from: measured, board computer estimate or assumed.

| Included | Not included |
|---|---|
| Logged refuels and charges, plus home charging read from the plug | Loan interest |
| For the same km: the fuel the old car would have used | Parking, tolls, fines |
| Yearly tax, insurance and maintenance of both cars, per day | Tyres or breakdowns that are not in the yearly costs |
| Optional: expected repairs of the old car, value loss of the new car | The old car's own value loss after you sold it |
| Investment = purchase price + extra costs − sale of the old car | |

The optional fields are empty by default, which counts as 0. The overview shows the same in *What is included*.

### How the car was paid

The optional **Payment** step (and card in Overview and Charts): down payment, part of it paid with the old car,
instalments, first date (a month after the start date if empty), balloon payment and the part the old car covers.
Instalments count as paid when their day comes. The card shows your own money spent so far next to the savings;
the payback stays on the whole investment. You get a warning if the amounts do not add up to price + extra costs
(put loan interest there) or the old car's sale price. No account or contract numbers are asked or kept.
The action `car_costs.set_payment_plan` sets the same fields in one go.

If the receipts and the car's levels cannot both be right (more litres than the tank holds, far from the level
the car shows, under half the board computer's average), the levels are used, **account to be checked** is shown
and no break-even date is promised.

**Price for the old car.** Fixed (the price you write) or automatic: each refuel and charge saves the average
market price of the old car's fuel around that place, from the app's price sources. Old entries keep the fixed
price, each entry can be corrected by hand, and where there is no source your price is used.

## Privacy

**Stays in your Home Assistant:** every entry, amount, car figure, payment plan, charging card and receipt photo
(`/media/car_costs`), and the linked phones (tokens only as hashes). There is no Car Costs account, server or
analytics.

**Leaves your home, and only when you use that feature:**

| To | What | When |
|---|---|---|
| [MobiData BW](https://www.mobidata-bw.de/) / [Open Charge Map](https://openchargemap.org/) | the area's coordinates rounded to about 1 km and the radius (Open Charge Map also your key) | Map tab, chargers in Germany / where there is no national source (Open Charge Map in both) |
| [Tankerkönig](https://creativecommons.tankerkoenig.de/) / [data.economie.gouv.fr](https://data.economie.gouv.fr/) | the same rounded area and radius (Tankerkönig also your key) | Map tab, petrol stations in Germany with your key / in France |
| Spain's Ministry | the numbers of the provinces around, no coordinates | Map tab, petrol stations in Spain |
| MIMIT, DGEG, NDW, data.gouv.fr, Digitraffic, Bundesnetzagentur | nothing about you or your position: the country's whole file is downloaded | Map tab, in or near that country |
| [OpenStreetMap](https://www.openstreetmap.org/) tiles | the map squares being looked at (fetched by Home Assistant, not by the phone) | Car and Map tab |
| GitHub (release `data` of [car-costs-data](https://github.com/EdisonACDC/car-costs-data)) | the names of the squares of 2° around the map (e.g. `n44_e008`), nothing else | Map tab, at most once a week for each square, the index every 6 hours |
| [Overpass API](https://overpass-api.de/) (OpenStreetMap; `overpass.private.coffee` when it is busy), only when GitHub has nothing | a box around the area, in squares of 0.1° (about 11 km), and the query for charging and petrol stations | Map tab, at most once a week for each area |
| [Nominatim](https://nominatim.openstreetmap.org/) | the station's name and town as written in an entry | by itself, for a station written in an entry without a position; first it is looked for among the chargers or pumps around home (rows above) |
| [Nominatim](https://nominatim.openstreetmap.org/) | the parked car's position (about 10 m) and the language | only if you switch on *approximate address* (off by default), for a parking away from home; each place is asked once |
| [Photon](https://photon.komoot.io/) (komoot) | what you type in the search box (at least 3 letters) and a language; no position and no address of home | only while you type there; at most one request a second, answers kept in memory for a day, nothing written to disk |
| The charge point's operator page (m8mit / has·to·be) | only the point's ID (e.g. `CS0002`, its number) from a QR code you scanned | at the scan, when you open that station, before *Start and pay*, and with *Update charge point data now*; at most every 5 minutes |
| The AI you chose | the receipt photo and the instruction to read it | when you scan a receipt |

*Navigate* opens Apple or Google Maps with the station's position. No IBAN, contract number or number plate is
asked.

## Attributions

- Map: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors; search by Nominatim; suggestions while typing by [Photon](https://photon.komoot.io/) (komoot) over the same data (Nominatim's [usage policy](https://operations.osmfoundation.org/policies/nominatim/) does not allow autocomplete).
- Charging and petrol stations everywhere: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, [ODbL](https://opendatacommons.org/licenses/odbl/), through the [Overpass API](https://overpass-api.de/).
- Chargers and fuel prices: the sources of [Countries and sources](#countries-and-sources), each named on the
  map and in the app's settings. Germany's petrol prices: Daten:
  [Tankerkönig](https://creativecommons.tankerkoenig.de/) / MTS-K,
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Italy: Fonte: MIMIT, IODL 2.0. France: Licence
  Ouverte 2.0. Germany's charger register: Bundesnetzagentur.de, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Finland: Source: Fintraffic / digitraffic.fi, license CC 4.0 BY (adapted).

## Language

Car Costs uses Home Assistant's language; there is nothing to choose. The panel and the card follow the
language of the user's profile and change at once. The phone app (no account), notifications and the side menu
follow **Settings → System → General → Language**; the phone picks up a change the next time it talks to Home
Assistant. Dates, numbers and money follow the same language. Other languages show English. In the app's
settings you can still force a language on one device.

## AI for receipts

Photograph the receipt with **＋ → 📷 Receipt**: the photo goes to the **AI Task** entity you chose, which
returns the date, station, litres or kWh and total. You see the form already filled in, with red fields
for anything missing, and press **Save**.

- **Free option**: Google Gemini, with a free key from [Google AI Studio](https://aistudio.google.com/apikey),
  added through Home Assistant's *Google Generative AI* integration.
- Also **OpenAI**, **Anthropic**, or **Ollama** with a vision model.
- **What is sent**: only the photo of the receipt and the instruction to read it. Nothing else from your
  home. The photo stays in `/media/car_costs` and is deleted with the entry; photos that end up in no
  entry are deleted after 24 hours (not those still waiting to be read).
- Without an AI the app asks you to fill in the form by hand.
- **When the service is busy** (503, 429, timeout) the app tries again after 2, 5 and 12 seconds; you can choose a
  **backup AI Task**. If it still fails: **Try again** with the same photo or **enter by hand**. A photo not read
  yet stays in the **＋** menu until you save or discard it (the last 5).

## Phone app

The phone does **not** need a Home Assistant account and never sees a Home Assistant login. It asks for access and you confirm, like a parent's approval in Family Hub:

1. In **Car Costs → Settings → Phone app** a **QR code** shows the app address (no secret in it). Scan it with the phone.
2. **iPhone:** in Safari tap Share → *Add to Home Screen*, then open the icon. **Android / PC:** the app can ask straight away (and offers *Install app*).
3. The app shows **Request access** with the phone's name. Press it: the phone shows "Confirm on the Home Assistant phone – code **4821**".
4. Home Assistant sends a **notification** with *Accept* / *Reject* (to the phones chosen under *Notify requests to*), a persistent notification, and lists the request in the panel (**Waiting requests**) with the same code. Check that the code is the one on the phone, then accept. From the notification: *View and add*, all cars. From the panel you choose the permission (*View only*, *View and add*, *View, add and change*) and the cars.
5. The phone receives its token (256 bits, kept in Home Assistant only as a SHA-256 hash, renewed every 30 days) and opens the app. The icon never asks for a link again.

- A request lasts 10 minutes. At most 3 wait at the same time and 5 an hour per address; more get `429`. Nothing (cars, amounts, names) is given before you accept, and the token is handed over once.
- **Linked phones** are listed in the panel (name, last access, permissions). You can rename one, change its permissions or cars, unlink it (it stops at once) or link a *new phone* in its place. The latest events are listed too.
- *Other ways* (for people without the Companion app): a link with a one-time code (24 hours, in the `#` part of the address), shown as a QR, and *Paste the link* on the phone.
- A phone only gets the cars and actions it was given, at `/api/car_costs/app/…`. It never receives entities, the configuration or anything else from Home Assistant. Requests are rate-limited per phone and per address.
- Automations: the event `car_costs_phone_request` (`request_id`, `name`, `status`) fires when a request is made and decided.
- Without an external address (Nabu Casa or Home Assistant's external URL) the panel warns that the app works at home only. The last summary stays available offline.

**Updates.** The app follows the integration by itself: after an update in HACS and a restart it asks the
version (when opened, brought to the front, and every 20 seconds while open), says that Home Assistant is
restarting, then reloads with the new version and tells you once what is new. It waits while a form is open.
From 0.4.0b1 or older, close and reopen the app once.

## Services

| Service | Fields |
|---|---|
| `car_costs.add_refuel` | `liters`, `total_cost`, `odometer`, `date`, `station`, `note`, `latitude` + `longitude` |
| `car_costs.add_charge` | `kwh`, `total_cost` (empty = home price, or the public price for a public charge), `location` home/public |
| `car_costs.scan_receipt` | `image` (media or file path), `auto_add` |
| `car_costs.set_payment_plan` | how the car is paid (`pay_down`, `pay_down_old`, `pay_count`, `pay_amount`, `pay_first`, `pay_balloon`, `pay_balloon_old`) |
| `car_costs.set_home_place` | another home place (`name`, `price` per kWh, `from_car` or `zone` or `latitude` + `longitude`; `place_id` to change one) |
| `car_costs.delete_home_place` | `place_id` |
| `car_costs.set_charge_card` | add or change a card (`card_id` to change, `name`, `network`, `monthly_fee`, `price_ac`, `price_dc`, `roaming_ac`, `roaming_dc`, `penalty_ac`, `grace_ac`, `penalty_dc`, `grace_dc`, `since`, `default`) |
| `car_costs.delete_charge_card` | `card_id` |
| `car_costs.set_station_penalty` | blocking fee of one station: `station`, `penalty_per_min`, `grace_min` |
| `car_costs.update_entry` | `entry_id` + the fields to change |
| `car_costs.delete_entry` | `entry_id` (also deletes the photo) |
| `car_costs.set_charge_point` | the charge point used (`evse`, its EVSE code), for the charge that follows |
| `car_costs.report_qr_read` | how the app looked for a QR (`result`: read, no_qr, unreadable, no_decoder; size, tries, time), into the log |

`add_charge` and `update_entry` also take `card`, `card_network` (own/roaming), `current` (ac/dc), `duration_min`, `penalty_per_min`, `grace_min`.

The event `car_costs_receipt_scanned` fires after every receipt (handy for a notification).

## Card

The Lovelace card is loaded by the integration, nothing to add as a resource:

```yaml
type: custom:car-costs-card
# config_entry_id: ...   # only if you follow several cars
# limit: 15
```

## FAQ

**Do I need a wallbox or a smart plug?** No. Without it, enter the home charges by hand. With a kWh sensor
they are counted automatically, so by hand you only enter charges away from home.

**Do I need MySkoda?** No. Any sensor with the odometer works, and without one the kilometres come from the refuels.

**Do I need the AI?** No, it only reads receipt photos. Everything can be entered by hand.

**Do I need an add-on?** No. No Supervisor is needed either.

**Where is my data kept?** In Home Assistant's own storage (one file per car) and, for photos, in
`/media/car_costs`. What leaves your home: the receipt photo you send to the AI you chose and, if you open the
Car or Map tab, what is listed under *Your car and the map*.

**What happens to the history?** Every night a snapshot of the totals is saved (up to 5 years): the charts use it.

**Does it work in other languages?** English, Italian, German and Czech, following Home Assistant's language;
others see English.

## Status and limits

- Covered by automated tests (pytest on a test Home Assistant) and, for the panel and the app, in a browser
  against a **simulated** Home Assistant.
- Checked on a real installation with a Škoda through MySkoda: real cost and comparison, payment plan, Car tab
  with the lock state and the time of its data, map with MobiData BW and Tankerkönig, station name matching,
  charging card, automatic update of the phone app.
- 0.5.0 was checked on a real plug-in hybrid: measured km recounted from the history, petrol estimated before
  and measured after the readings, the month's electric and petrol km, a station's points with plug, power,
  price and state from the QR's page, *Start and pay*, the bottom bar.
- Less tried in real life: the new sources outside Germany (fetched and read from the real services during
  development, not yet used on an installation abroad), the charging and blocking-fee notices, Open Charge Map, other car brands. Please
  [report](https://github.com/EdisonACDC/car-costs/issues) what does not fit.
- Recognised charges are estimates (charging losses are not in them).
- In the first weeks the figures move a lot: the new car's petrol is counted when you fill up, the old
  car's cost per kilometre driven.
- The cars, stations and amounts in the screenshots are invented.

## Credits

Ideas for vehicle type, electric/petrol km, public charging price, currencies and Czech from
[@ziat007](https://github.com/ziat007) ([PR #1](https://github.com/EdisonACDC/car-costs/pull/1)).

## ☕ Buy me a coffee

If Car Costs helps you, you can buy me a coffee: **[ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)**

And please ⭐ the repo – it helps others find it.

## Development

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements_test.txt
pytest
ruff check . && ruff format --check .
mypy
```

App and panel in a browser, against a simulated Home Assistant (Node.js):

```bash
cd tools/e2e
npm install && npx playwright install chromium
node run.mjs          # checks and screenshots
node make_docs.mjs    # README pictures
```

## License

MIT, see [LICENSE](LICENSE). Changes: [CHANGELOG.md](CHANGELOG.md).
