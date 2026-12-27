<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/dark_logo.png"><img src="docs/images/logo.png" alt="Car Costs" width="420"></picture></p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.it.md">Italiano</a> · <a href="README.de.md">Deutsch</a> · <b>Čeština</b>
</p>

<p align="center">
  Kolik vaše nové auto opravdu stojí – benzín i elektřina – a kolik by za stejné kilometry stálo to staré?
  Car Costs to počítá každý den a řekne vám, kdy se nákup vrátí.
</p>

<p align="center">
  <a href="https://github.com/EdisonACDC/car-costs/releases/latest"><img src="https://img.shields.io/github/v/release/EdisonACDC/car-costs" alt="Release"></a>
  <a href="https://hacs.xyz/"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5.svg" alt="HACS custom"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/EdisonACDC/car-costs" alt="Licence"></a>
  <a href="https://ko-fi.com/edisonacdc"><img src="https://img.shields.io/badge/Ko--fi-Support%20on%20Ko--fi-FF5E5B?logo=kofi&logoColor=white" alt="Podpořte na Ko-fi"></a>
</p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=EdisonACDC&repository=car-costs&category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Otevřít integraci Car Costs v HACS"></a>
</p>

<p align="center">
  <img src="docs/images/screenshots.png" alt="Snímky Car Costs, světlý a tmavý motiv (ukázková data)">
</p>

<p align="center">
  <img src="docs/images/v053-tankerkoenig-bloccata.png" width="150" alt="Nastavení: Tankerkönig zablokoval klíč, s důvodem a dalším pokusem (ukázka)">
</p>

<p align="center"><sub>0.5.3: klíč zablokovaný Tankerkönigem, s dalším pokusem. Ukázková data.</sub></p>

<p align="center">
  <img src="docs/images/v052-estrazione.png" width="150" alt="Mapa: den výpisu MIMIT (ukázka)">
  <img src="docs/images/v0522-prezzi-vecchi.png" width="150" alt="Mapa: ceny starší než dva dny oranžově (ukázka)">
</p>

<p align="center"><sub>0.5.2: den výpisu MIMIT · ceny starší než dva dny oranžově. Ukázková data.</sub></p>

<p align="center">
  <img src="docs/images/v051-km.png" width="150" alt="Karta km (ukázková data)">
  <img src="docs/images/v051-vercelli.png" width="150" alt="Mapa (ukázková data)">
  <img src="docs/images/v051-chiavi-http.png" width="150" alt="Klíče přes http (ukázková data)">
  <img src="docs/images/v051-auto-non-collegata.png" width="150" alt="Auto nepřipojeno (ukázková data)">
</p>

<p align="center"><sub>0.5.1 na telefonu (390×844). Ukázková data.</sub></p>

Úplný popis je v [angličtině](README.md); zde je to nejdůležitější.

## Funkce

- **Car Costs v postranní nabídce** Home Assistantu: aplikace pro telefon, tablet i PC, ve světlém nebo tmavém motivu.
- **Kilometry** z tachometru (např. integrace **MySkoda**) nebo z tankování.
- **Elektřina doma** ze senzoru kWh zásuvky nebo wallboxu, za domácí cenu.
- **Tankování a nabíjení** ručně, službami nebo z **fotky účtenky** (čte ji AI, vy zkontrolujete a uložíte).
- **Srovnání se starým autem**, **roční fixní náklady**, **návratnost** nákupu a **splátky**.
- **Benzín/nafta, plug-in hybrid nebo elektromobil:** podíl elektrických km a spotřeba i cena na 100 km.
- **Karta km:** velce km změřené údaji z auta, zvlášť odhad před prvním údajem; tento týden / měsíc / od začátku a seznam jízd.
- **Mapa** nabíjecích a čerpacích stanic s cenami tam, kde je národní zdroj má (viz tabulka níže), a s **vašimi zaplacenými cenami**.
- **Aplikace v telefonu** (propojená QR kódem) a karta Lovelace `car-costs-card`.

## Instalace

1. V HACS vyhledejte **Car Costs**, otevřete ho, zvolte **Stáhnout** a restartujte Home Assistant.
   *Dokud není ve výchozím seznamu HACS, nebo pro vyzkoušení bety:* **⋮ → Vlastní repozitáře**, přidejte
   `https://github.com/EdisonACDC/car-costs` jako **Integraci** a nainstalujte **Car Costs** jako výše.
2. **Nastavení → Zařízení a služby → Přidat integraci → Car Costs**.
3. Otevřete **Car Costs** v postranní nabídce.

## Země a zdroje

**Čerpací stanice s cenami** pocházejí z národních zdrojů v tabulce, **bez klíče** (Německo: bezplatný klíč
Tankerkönig). **Nabíjecí stanice** pocházejí z [OpenStreetMap](https://www.openstreetmap.org/) přes veřejné
servery Overpass, když odpovídají (jsou zdarma a občas nefungují nebo jsou přetížené), a z
[Open Charge Map](https://openchargemap.org/) s vaším **bezplatným klíčem (nepovinný, doporučený tam, kde
není národní zdroj nabíječek, např. Itálie, Španělsko, Portugalsko)**. Kde země zveřejňuje vlastní registr
nabíječek, použije se i ten.

| Země | Čerpací stanice | Nabíjecí stanice | Klíč |
|---|---|---|---|
| Německo | cena ✓ Tankerkönig s bezplatným klíčem; bez něj jen poloha (OpenStreetMap) | poloha ✓ (OpenStreetMap, MobiData BW, Ladesäulenregister) · cena tam, kde je zveřejněna · stav ✓ (MobiData BW) | bezplatný klíč Tankerkönig pro ceny paliv · klíč Open Charge Map nepovinný |
| Itálie | cena ✓ MIMIT Osservaprezzi | poloha ✓ (OpenStreetMap; Open Charge Map s klíčem) | paliva: žádný · nabíječky: klíč Open Charge Map (zdarma, nepovinný) pro více stanic |
| Francie | cena ✓ Prix des carburants | poloha ✓ (OpenStreetMap, registr IRVE) | paliva: žádný · nabíječky: klíč Open Charge Map (zdarma, nepovinný) pro více stanic |
| Španělsko | cena ✓ služba ministerstva | poloha ✓ (OpenStreetMap; Open Charge Map s klíčem) | paliva: žádný · nabíječky: klíč Open Charge Map (zdarma, nepovinný) pro více stanic |
| Portugalsko (pevnina) | cena ✓ DGEG | poloha ✓ (OpenStreetMap; Open Charge Map s klíčem) | paliva: žádný · nabíječky: klíč Open Charge Map (zdarma, nepovinný) pro více stanic |
| Nizozemsko | poloha ✓ (OpenStreetMap) · cena – | poloha ✓ (OpenStreetMap, NDW) · cena ✓ · stav ✓ | paliva: žádný · nabíječky: klíč Open Charge Map (zdarma, nepovinný) pro více stanic |
| Finsko | poloha ✓ (OpenStreetMap) · cena – | poloha ✓ (OpenStreetMap, Digitraffic) · cena tam, kde je zveřejněna | paliva: žádný · nabíječky: klíč Open Charge Map (zdarma, nepovinný) pro více stanic |
| Česko, Rakousko, Belgie, Dánsko, Lucembursko, Polsko, Slovinsko, Švýcarsko a jinde | poloha ✓ (OpenStreetMap) · cena – (vaše zaplacené ceny) | poloha ✓ (OpenStreetMap; Open Charge Map s klíčem) | paliva: žádný · nabíječky: klíč Open Charge Map (zdarma, nepovinný) pro více stanic |

- Když Overpass neodpovídá a nic není uloženo, mapa napíše *nabíjecí stanice OSM teď nejsou k dispozici* a sama se zeptá znovu; Open Charge Map a národní zdroje se zobrazí i tak.
- Klíče se dají vložit, vyzkoušet a uložit v aplikaci: **Nastavení → Klíče a zdroje** (jen správci). Když je Home Assistant otevřen přes http, vložte klíč pomocí Ctrl+V nebo podržením prstu → Vložit.
- © OpenStreetMap contributors (ODbL) · Open Charge Map podle poskytovatelů dat · licence ostatních zdrojů v [README](README.md#attributions).

## Soukromí

Vše zůstává ve vašem Home Assistantu. Mapa posílá zdrojům jen oblast kolem mapy, nikdy vaše jméno ani auto. Podrobnosti v [README](README.md#privacy).

## Poděkování

Nápady na typ vozidla, elektrické/benzínové km, cenu veřejného nabíjení, měny a češtinu od
[@ziat007](https://github.com/ziat007) ([PR #1](https://github.com/EdisonACDC/car-costs/pull/1)).

## Cena za kWh a další domácí místa

**Ve formuláři nabíjení** je vedle celkové částky pole **cena za kWh**. Zadáte-li cenu, částka se spočítá (kWh × cena); zadáte-li částku, uvidíte cenu za kWh. Ukládá se jen částka. Pod 0,10 za kWh se aplikace před uložením zeptá.

**Další místa, která se počítají jako domov**, každé s vlastní cenou: *Nastavení → Ceny → Další domácí místa* (poloha auta nebo zóna Home Assistantu). Nabíjení zaznamenané do 150 m se uloží jako domácí za tuto cenu. Poloha zůstává v Home Assistantu.

**Ikony.** Při zadání nebo úpravě nabíjení mu můžete dát ikonu (máma, přátelé, rodina, práce, dovolená, druhý domov, oblíbené): v historii se ukáže místo 🏠 nebo 🔌.

## ☕ Kupte mi kávu

Pokud vám Car Costs pomáhá, můžete mi koupit kávu: **[ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)**

A prosím dejte repozitáři ⭐ – pomůže to ostatním ho najít.

**Jízdy.** Jedna cesta je jedna jízda: podle počítadla jízdy, jinak podle snímače pohybu (zastávky do hodiny bez nabíjení k ní patří), jinak jen podle údajů, s časy označenými ≈. Obce odjezdu a příjezdu se zobrazí, je-li zapnuto *zobrazit přibližnou adresu auta* (poloha zaokrouhlená asi na 100 m jde do OpenStreetMap; domov nikdy).

☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## Licence

MIT, viz [LICENSE](LICENSE). Změny: [CHANGELOG.md](CHANGELOG.md).
