# Changelog

## 0.5.7b1

### English
- New option "Price for the old car": **Fixed** (as before, and what you keep until you choose) or **Automatic**: each refuel and charge saves the average price of the old car's fuel then and there (median of the stations within 10 km, or 25 km, with data under 48 hours).
- The old car's cost is made from the entries and the km between them: correcting one entry changes only its km.
- Without a market price: the last one found in the same country (14 days), your price sensor, the price you wrote. Old entries never get today's price. Each entry's price can be corrected by hand and is then never replaced.
- Germany needs a Tankerkönig key; Switzerland, Austria and other countries without a source use your price.

### Italiano
- Nuova opzione "Prezzo auto vecchia": **Fisso** (come prima, e resta così finché non scegli) oppure **Automatico**: ogni rifornimento e ricarica salva il prezzo medio del carburante dell'auto vecchia in quel momento e in quel posto (mediana dei distributori entro 10 km, o 25, con dati di meno di 48 ore).
- Il costo dell'auto vecchia si calcola dalle voci e dai km fra una e l'altra: correggendo una voce cambiano solo i suoi km.
- Senza prezzo di mercato: l'ultimo trovato nello stesso paese (14 giorni), il tuo sensore, il prezzo scritto a mano. Le voci vecchie non prendono mai il prezzo di oggi. Il prezzo di ogni voce si corregge a mano e poi non viene più sostituito.
- In Germania serve una chiave Tankerkönig; Svizzera, Austria e gli altri paesi senza fonte usano il tuo prezzo.

### Deutsch
- Neue Option „Preis für das alte Auto“: **Fest** (wie bisher, und so bleibt es, bis du wählst) oder **Automatisch**: Jede Tankung und Ladung speichert den mittleren Preis des Kraftstoffs des alten Autos zu dieser Zeit an diesem Ort (Median der Tankstellen im Umkreis von 10 km, sonst 25, mit Daten unter 48 Stunden).
- Die Kosten des alten Autos ergeben sich aus den Einträgen und den km dazwischen: Eine Korrektur ändert nur die km dieses Eintrags.
- Ohne Marktpreis: der letzte im selben Land (14 Tage), dein Preissensor, dein fester Preis. Alte Einträge bekommen nie den heutigen Preis. Jeder Preis lässt sich von Hand ändern und wird dann nie ersetzt.
- In Deutschland ist ein Tankerkönig-Schlüssel nötig; Schweiz, Österreich und andere Länder ohne Quelle nutzen deinen Preis.

### Čeština
- Nová volba „Cena pro staré auto“: **Pevná** (jako dosud, a tak to zůstane, dokud nevybereš) nebo **Automatická**: každé tankování a nabíjení uloží průměrnou cenu paliva starého auta v tu chvíli a na tom místě (medián čerpacích stanic do 10 km, případně 25, s daty mladšími 48 hodin).
- Náklady starého auta se počítají ze záznamů a km mezi nimi: oprava jednoho záznamu změní jen jeho km.
- Bez tržní ceny: poslední ze stejné země (14 dní), tvůj senzor, tvoje pevná cena. Staré záznamy nikdy nedostanou dnešní cenu. Cenu každého záznamu lze ručně opravit a pak se už nepřepíše.
- V Německu je potřeba klíč Tankerkönig; Švýcarsko, Rakousko a další země bez zdroje používají tvoji cenu.

## 0.5.6b4

### English
- Fixed: after two fills on days in a row, the litres of one receipt were lost. The tank could show more than it holds, with a real cost too low and false savings. Each fill seen by the car now belongs to one receipt only.
- Litres with no drive are shown as not on any trip, never dropped.
- If the figures cannot be right (more than the tank holds, far from the car's level, under half the board computer's average), the car's levels are used, "account to be checked" is shown and no break-even date is promised.
- The account is made again from the saved data: nothing to change in the register or in the trips.

### Italiano
- Corretto: con due pieni in giorni consecutivi i litri di uno scontrino sparivano. Il serbatoio poteva risultare oltre la capacità, con costo reale troppo basso e risparmio falso. Ora ogni pieno visto dall'auto va a un solo scontrino.
- I litri senza viaggi sono mostrati come non assegnati ai viaggi, mai ignorati.
- Se i numeri non possono essere giusti (più di quanto sta nel serbatoio, lontani dal livello dell'auto, sotto la metà della media del computer di bordo) si usano i livelli dell'auto, compare "conto da verificare" e non si promette una data di pareggio.
- Il conto si rifà dai dati salvati: registro e viaggi non vanno toccati.

### Deutsch
- Behoben: Bei zwei Volltankungen an aufeinanderfolgenden Tagen gingen die Liter eines Belegs verloren. Der Tank konnte mehr zeigen, als er fasst, mit zu niedrigen Kosten und falscher Ersparnis. Jede vom Auto gesehene Tankung gehört nun zu genau einem Beleg.
- Liter ohne Fahrt werden als keiner Fahrt zugeordnet gezeigt, nie verworfen.
- Wenn die Zahlen nicht stimmen können (mehr als der Tank fasst, weit vom Füllstand, unter der Hälfte des Bordcomputer-Mittels), zählen die Füllstände des Autos, „Rechnung bitte prüfen“ erscheint und es wird kein Break-even-Datum versprochen.
- Die Rechnung entsteht neu aus den gespeicherten Daten: Verlauf und Fahrten bleiben, wie sie sind.

### Čeština
- Opraveno: po dvou tankováních ve dnech po sobě se ztratily litry jedné účtenky. Nádrž mohla ukazovat víc, než pojme, s příliš nízkými náklady a falešnou úsporou. Každé tankování viděné autem nyní patří právě jedné účtence.
- Litry bez jízdy se ukazují jako nepřiřazené jízdám, nikdy se nezahodí.
- Pokud čísla nemohou být správná (víc než nádrž pojme, daleko od hladiny v autě, pod polovinou průměru palubního počítače), použijí se hladiny z auta, zobrazí se „účet je třeba zkontrolovat“ a neslibuje se datum návratnosti.
- Účet se znovu sestaví z uložených dat: záznamy ani jízdy není třeba měnit.

## 0.5.6b3

### English
- One account for every page: cost box, periods, trips, charts and sensors now give the same litres, kWh and money. "Since always" is the real cost.
- Real cost is what you spent less what is left in the tank and battery, shown in that order. What the car came with was not paid and is shown apart.
- Litres: between two full tanks the receipts count; after the last one the car's own trip average; only without both the tank's per cent. The notice about a different tank size is gone, and litres left show ≈ when estimated.
- Electricity: a kWh of the battery now costs the charging losses too. The climate before leaving is apart and not in the kWh/100 km. Electricity bought before the first reading is no longer lost.
- A new price of the old car's fuel asks "from today" or "for the whole period"; saving other options no longer changes past km. The price used and its date are shown, and a note says when insurance and maintenance are not included.
- Charts use each day's true cost (7-day average, days under 10 km left out). Total cost of ownership spreads the purchase over the years, not over the days gone by.
- Home places can be added from a saved charge, then past charges there can be marked as home. Names that differ only in capitals or commas are one. A price unlike the usual at a place is flagged.
- The map shows the last price you paid; the same key saved twice asks first and says which service it works for; Prices has a button to the options.

### Italiano
- Un solo conto per tutte le pagine: riquadro dei costi, periodi, viaggi, grafici e sensori danno gli stessi litri, kWh ed euro. "Da sempre" è il costo reale.
- Il costo reale è lo speso meno ciò che resta in serbatoio e batteria, in quest'ordine. Quello che era già nell'auto alla consegna non è stato pagato ed è a parte.
- Litri: fra due pieni contano gli scontrini; dopo l'ultimo pieno la media del viaggio dell'auto; solo se mancano entrambi la percentuale. L'avviso sul serbatoio di altra misura non c'è più e i litri rimasti, se stimati, hanno ≈.
- Corrente: un kWh della batteria ora costa anche le perdite di ricarica. Il clima prima di partire è a parte e non entra nei kWh/100 km. La corrente comprata prima della prima lettura non si perde più.
- Cambiando il prezzo del carburante dell'auto vecchia si sceglie "da oggi" o "per tutto il periodo"; salvare altre opzioni non cambia i km passati. Si vedono il prezzo usato e da quando, e un avviso se assicurazione e manutenzione non sono incluse.
- I grafici usano il costo vero di ogni giorno (media di 7 giorni, senza i giorni sotto 10 km). Il costo totale distribuisce l'acquisto sugli anni, non sui giorni trascorsi.
- Un luogo di casa si può aggiungere da una ricarica salvata, poi le ricariche passate fatte lì si possono segnare di casa. I nomi che differiscono solo per maiuscole o virgole sono uno. Un prezzo diverso dal solito in un posto viene segnalato.
- La mappa mostra l'ultimo prezzo pagato; la stessa chiave salvata due volte chiede conferma e dice per quale servizio funziona; in Prezzi c'è il pulsante per le opzioni.

### Deutsch
- Eine Rechnung für alle Seiten: Kosten, Zeiträume, Fahrten, Diagramme und Sensoren zeigen dieselben Liter, kWh und Beträge. „Seit Beginn“ sind die echten Kosten.
- Echte Kosten: ausgegeben minus das, was noch in Tank und Batterie ist, in dieser Reihenfolge. Was bei Übergabe im Auto war, wurde nicht bezahlt und steht getrennt.
- Liter: zwischen zwei Volltankungen zählen die Belege; danach der Fahrtdurchschnitt des Autos; nur ohne beides der Tankstand in Prozent. Der Hinweis auf eine andere Tankgröße entfällt; geschätzte Restliter tragen ≈.
- Strom: Eine kWh der Batterie kostet nun auch die Ladeverluste. Die Klimaanlage vor der Abfahrt steht getrennt und zählt nicht zu den kWh/100 km. Vor dem ersten Messwert gekaufter Strom geht nicht mehr verloren.
- Bei neuem Kraftstoffpreis des alten Autos wählt man „ab heute“ oder „für den ganzen Zeitraum“; andere Optionen ändern die gefahrenen km nicht. Der verwendete Preis und sein Datum werden gezeigt, ebenso ein Hinweis, wenn Versicherung und Wartung fehlen.
- Die Diagramme nutzen die echten Kosten jedes Tages (7-Tage-Mittel, ohne Tage unter 10 km). Die Gesamtkosten verteilen den Kauf auf die Jahre, nicht auf die vergangenen Tage.
- Ein Zuhause-Ort kann aus einer gespeicherten Ladung angelegt werden, danach lassen sich frühere Ladungen dort als Zuhause markieren. Namen, die sich nur in Großschreibung oder Kommas unterscheiden, sind einer. Ein ungewöhnlicher Preis wird gemeldet.
- Die Karte zeigt den zuletzt bezahlten Preis; derselbe Schlüssel zweimal fragt nach und sagt, für welchen Dienst er funktioniert; bei den Preisen gibt es eine Taste zu den Optionen.

### Čeština
- Jeden účet pro všechny stránky: náklady, období, jízdy, grafy a senzory ukazují stejné litry, kWh i peníze. „Od začátku“ jsou skutečné náklady.
- Skutečné náklady jsou útrata minus to, co zbývá v nádrži a baterii, v tomto pořadí. Co v autě bylo při převzetí, se neplatilo a je zvlášť.
- Litry: mezi dvěma plnými nádržemi platí účtenky; po poslední průměr jízdy z auta; jen bez obojího procenta nádrže. Upozornění na jinou velikost nádrže zmizelo a odhadnutý zbytek má ≈.
- Elektřina: kWh z baterie nyní zahrnuje i ztráty nabíjení. Klimatizace před odjezdem je zvlášť a nepočítá se do kWh/100 km. Elektřina koupená před prvním čtením se už neztrácí.
- Při nové ceně paliva starého auta se volí „ode dneška“, nebo „za celé období“; jiné volby minulé km nemění. Zobrazuje se použitá cena a její datum a upozornění, když chybí pojištění a údržba.
- Grafy používají skutečné náklady každého dne (průměr za 7 dní, bez dnů pod 10 km). Celkové náklady rozkládají koupi na roky, ne na uplynulé dny.
- Domácí místo lze přidat z uloženého nabíjení a dřívější nabíjení tam označit jako domácí. Názvy lišící se jen velikostí písmen nebo čárkami jsou jeden. Neobvyklá cena se ohlásí.
- Mapa ukazuje naposledy zaplacenou cenu; stejný klíč dvakrát se ptá a řekne, pro kterou službu funguje; u cen je tlačítko na volby.

## 0.5.6b2

### English
- Trips: short drives on different days are no longer joined into one, and a long journey is no longer cut when the car's trip counter comes late. A trip is now recognised by the km its counter started from.
- Times: each leg starts where the one before ends or when the car left again, trips never overlap, and an arrival on another day shows its date.
- The warning about the litres appears only when the difference is over 15 % and over 3 % of the tank.
- A departure that is not known is no longer shown as "?", and a link leads to the option for town names.
- The trips of the days Home Assistant still remembers are worked out again by themselves; older days stay as they are.

### Italiano
- Viaggi: i giri corti di giorni diversi non vengono più uniti e un viaggio lungo non si divide più quando il contatore del viaggio arriva in ritardo. Ora il viaggio si riconosce dal km da cui è partito il contatore.
- Orari: ogni tratto comincia dove finisce il precedente o alla ripartenza, i viaggi non si sovrappongono e l'arrivo in un altro giorno mostra la data.
- L'avviso sui litri compare solo se la differenza supera il 15 % e il 3 % del serbatoio.
- Una partenza sconosciuta non è più un «?», e un collegamento porta all'opzione delle località.
- I viaggi dei giorni che Home Assistant ricorda ancora si ricalcolano da soli; i giorni più vecchi restano come sono.

### Deutsch
- Fahrten: Kurze Fahrten verschiedener Tage werden nicht mehr zusammengelegt, und eine lange Reise wird nicht mehr geteilt, wenn der Fahrtzähler spät kommt. Eine Fahrt wird nun an dem km erkannt, bei dem ihr Zähler begann.
- Zeiten: Jeder Abschnitt beginnt, wo der vorige endet oder beim Weiterfahren, Fahrten überschneiden sich nicht, und eine Ankunft an einem anderen Tag zeigt ihr Datum.
- Der Hinweis zu den Litern erscheint nur, wenn der Unterschied über 15 % und über 3 % des Tanks liegt.
- Ein unbekannter Startort erscheint nicht mehr als „?“, und ein Link führt zur Option für Ortsnamen.
- Die Fahrten der Tage, die Home Assistant noch kennt, werden von selbst neu berechnet; ältere Tage bleiben.

### Čeština
- Jízdy: krátké jízdy z různých dnů se už nespojují a dlouhá cesta se nerozdělí, když počítadlo jízdy dorazí pozdě. Jízda se nyní pozná podle km, na kterém její počítadlo začalo.
- Časy: každý úsek začíná tam, kde končí předchozí, nebo po přestávce, jízdy se nepřekrývají a příjezd v jiný den ukazuje datum.
- Upozornění na litry se objeví, jen když je rozdíl větší než 15 % a než 3 % nádrže.
- Neznámé místo odjezdu už není „?“ a odkaz vede k možnosti názvů obcí.
- Jízdy z dnů, které si Home Assistant ještě pamatuje, se přepočítají samy; starší dny zůstávají.

## 0.5.6b1

Beta: petrol and electric km of long journeys, and one journey as one trip. Nothing to set up; spending totals do not change.

### English

- **Litres are no longer lost** on a long journey: km wait for the tank and are shared out between petrol and electric. Impossible electric km and a false 0 % of the battery are ignored.
- **One journey is one trip**, by the car's trip counter or its movement sensor: departure and arrival, driving time, stops, litres, kWh and cost. Tap it to see the legs. Uncertain times are marked ≈.
- **Town names** appear only if *show the car's approximate address* is on in the options; home is never looked up.
- **Recalculating keeps the days** older than the recorder, and a copy of the old data is saved.
- **Tank size:** if your fills point to a different capacity, you are told; nothing changes by itself.

### Italiano

- **I litri non si perdono più** nei viaggi lunghi: i km aspettano il serbatoio e si dividono tra benzina ed elettrico. Km elettrici impossibili e falsi 0 % della batteria vengono ignorati.
- **Un viaggio è un solo viaggio**, col contatore del viaggio dell'auto o col sensore di movimento: partenza e arrivo, tempo di guida, soste, litri, kWh e costo. Toccalo per vedere i tratti. Gli orari incerti hanno ≈.
- **I nomi delle località** compaiono solo se nelle opzioni è attivo *mostra l'indirizzo approssimato dell'auto*; casa non viene mai cercata.
- **Il ricalcolo conserva i giorni** più vecchi del recorder e salva una copia dei dati precedenti.
- **Serbatoio:** se i pieni indicano una capacità diversa te lo dice; non cambia niente da solo.

### Deutsch

- **Liter gehen auf langen Fahrten nicht mehr verloren:** Die km warten auf den Tank und werden auf Benzin und Strom aufgeteilt. Unmögliche E-km und ein falsches 0 % der Batterie werden ignoriert.
- **Eine Reise ist eine Fahrt**, nach dem Fahrtzähler oder dem Bewegungssensor des Autos: Start und Ziel, Fahrzeit, Pausen, Liter, kWh und Kosten. Antippen zeigt die Abschnitte. Unsichere Zeiten haben ≈.
- **Ortsnamen** erscheinen nur, wenn in den Optionen *ungefähre Adresse des Autos anzeigen* aktiv ist; das Zuhause wird nie nachgeschlagen.
- **Neu berechnen behält die Tage**, die älter als der Recorder sind, und speichert eine Kopie der alten Daten.
- **Tankgröße:** Sprechen die Tankfüllungen für eine andere Größe, wird es angezeigt; nichts ändert sich von selbst.

### Čeština

- **Litry se na dlouhých cestách už neztrácejí:** km čekají na nádrž a dělí se mezi benzín a elektřinu. Nemožné elektrické km a falešná 0 % baterie se ignorují.
- **Jedna cesta je jedna jízda**, podle počítadla jízdy nebo snímače pohybu: odkud a kam, doba jízdy, zastávky, litry, kWh a cena. Klepnutím uvidíte úseky. Nejisté časy mají ≈.
- **Názvy obcí** se zobrazí, jen když je v možnostech zapnuto *zobrazit přibližnou adresu auta*; domov se nikdy nevyhledává.
- **Přepočet zachová dny** starší než recorder a uloží kopii starých dat.
- **Objem nádrže:** pokud plné nádrže ukazují jiný objem, upozorní vás; sám nic nemění.

## 0.5.5

Stable: the price per kWh in a charge's form, other places that count as home, and an icon for each charge. Nothing to set up; every setting and every entry stays.

### English

- **Price per kWh in a charge's form**, next to the total: type one and the other follows. Only the total is saved.
- **A price typed as the total is noticed:** one tap turns it into the price per kWh and works out the total. A very low total is asked about before saving.
- **Other home places, each with its own price** (*Settings → Prices*): a charge the car is seen doing there is a home charge at that price. The position stays in Home Assistant.
- **An icon for each charge** (mum, friends, family, work, holiday, other home, favourite), chosen when you enter or change it. It shows in the history.

### Italiano

- **Prezzo al kWh nel modulo di una ricarica**, accanto al totale: scrivi uno e l'altro segue. Si salva solo il totale.
- **Un prezzo scritto nel totale viene riconosciuto:** con un tocco diventa il prezzo al kWh e il totale si calcola. Un totale molto basso viene chiesto prima di salvare.
- **Altri luoghi casa, ognuno col suo prezzo** (*Impostazioni → Prezzi*): una ricarica vista dall'auto lì è di casa a quel prezzo. La posizione resta in Home Assistant.
- **Un'icona per ogni ricarica** (mamma, amici, famiglia, lavoro, vacanze, altra casa, preferito), scelta quando la inserisci o la modifichi. Compare nello storico.

### Deutsch

- **kWh-Preis im Formular einer Ladung**, neben der Summe: Eins eingeben, das andere folgt. Gespeichert wird nur die Summe.
- **Ein als Summe eingegebener Preis wird erkannt:** Ein Tipp macht daraus den kWh-Preis und berechnet die Summe. Eine sehr niedrige Summe wird vor dem Speichern nachgefragt.
- **Weitere Zuhause-Orte mit eigenem Preis** (*Einstellungen → Preise*): Eine vom Auto dort erkannte Ladung gilt als Zuhause-Ladung zu diesem Preis. Die Position bleibt in Home Assistant.
- **Ein Symbol für jede Ladung** (Mama, Freunde, Familie, Arbeit, Urlaub, zweites Zuhause, Favorit), beim Eintragen oder Ändern gewählt. Es erscheint im Verlauf.

### Čeština

- **Cena za kWh ve formuláři nabíjení** vedle částky: zadáte jedno, druhé se doplní. Ukládá se jen částka.
- **Cena zadaná jako částka se pozná:** jedním klepnutím se z ní stane cena za kWh a částka se spočítá. Velmi nízká částka se před uložením potvrzuje.
- **Další domácí místa s vlastní cenou** (*Nastavení → Ceny*): nabíjení, které tam auto zaznamená, je domácí za tuto cenu. Poloha zůstává v Home Assistantu.
- **Ikona pro každé nabíjení** (máma, přátelé, rodina, práce, dovolená, druhý domov, oblíbené), zvolená při zadání nebo úpravě. Zobrazí se v historii.

## 0.5.5b3

Beta: choose an icon for a charge.

### English

- **An icon for each charge**: when you enter or change a charge, pick mum, friends, family, work, holiday, other home or favourite. It shows in the history.
- **Charges recognised by the car** get one the same way: open the charge, tap *Edit*, choose and save.

### Italiano

- **Un'icona per ogni ricarica**: quando inserisci o modifichi una ricarica scegli mamma, amici, famiglia, lavoro, vacanze, altra casa o preferito. Compare nello storico.
- **Le ricariche riconosciute dall'auto** si segnano allo stesso modo: apri la ricarica, tocca *Modifica*, scegli e salva.

### Deutsch

- **Ein Symbol für jede Ladung**: Beim Eintragen oder Ändern einer Ladung wählst du Mama, Freunde, Familie, Arbeit, Urlaub, zweites Zuhause oder Favorit. Es erscheint im Verlauf.
- **Vom Auto erkannte Ladungen** bekommen es genauso: Ladung öffnen, *Bearbeiten*, wählen und speichern.

### Čeština

- **Ikona pro každé nabíjení**: při zadání nebo úpravě nabíjení vyberete mámu, přátele, rodinu, práci, dovolenou, druhý domov nebo oblíbené. Zobrazí se v historii.
- **Nabíjení rozpoznaná autem** ji dostanou stejně: otevřete nabíjení, *Upravit*, vyberte a uložte.

## 0.5.5b2

Beta: a price per kWh typed in the total's field is noticed and put right.

### English

- **"0.35" typed as the total** is noticed while you type: one tap turns it into the price per kWh and works out the total. Saving asks the same.
- **The field is now called *Total*.** Entries already saved this way can be opened, edited and saved to put them right.

### Italiano

- **«0,35» scritto nel totale** viene riconosciuto mentre scrivi: con un tocco diventa il prezzo al kWh e il totale si calcola. Lo chiede anche al salvataggio.
- **Il campo ora si chiama *Totale*.** Le voci già salvate così si correggono aprendole, Modifica e Salva.

### Deutsch

- **„0,35“ als Summe eingegeben** wird beim Tippen erkannt: Ein Tipp macht daraus den kWh-Preis und berechnet die Summe. Beim Speichern wird dasselbe gefragt.
- **Das Feld heißt jetzt *Gesamt*.** So gespeicherte Einträge lassen sich über Bearbeiten und Speichern korrigieren.

### Čeština

- **„0,35“ zadané jako částka** se pozná už při psaní: jedním klepnutím se z něj stane cena za kWh a částka se spočítá. Totéž se zeptá při ukládání.
- **Pole se nyní jmenuje *Celkem*.** Takto uložené záznamy opravíte přes Upravit a Uložit.

## 0.5.5b1

Beta: the price per kWh in a charge's form, and other places that count as home. Nothing to set up; every setting and every entry stays.

### English

- **Price per kWh in a charge's form**, next to the total: type one and the other follows. Only the total is saved.
- **A very low total is asked about:** under 0.10 per kWh on average, you confirm before it is saved.
- **Other home places, each with its own price** (*Settings → Prices*): where the car is now or a Home Assistant zone. A charge the car is seen doing there is a home charge at that price. The position stays in Home Assistant.

### Italiano

- **Prezzo al kWh nel modulo di una ricarica**, accanto al totale: scrivi uno e l'altro segue. Si salva solo il totale.
- **Un totale molto basso viene chiesto:** sotto 0,10 al kWh in media, confermi prima di salvare.
- **Altri luoghi casa, ognuno col suo prezzo** (*Impostazioni → Prezzi*): dov'è l'auto ora o una zona di Home Assistant. Una ricarica vista dall'auto lì è di casa a quel prezzo. La posizione resta in Home Assistant.

### Deutsch

- **kWh-Preis im Formular einer Ladung**, neben der Summe: Eins eingeben, das andere folgt. Gespeichert wird nur die Summe.
- **Eine sehr niedrige Summe wird nachgefragt:** unter 0,10 pro kWh im Schnitt bestätigst du vor dem Speichern.
- **Weitere Zuhause-Orte mit eigenem Preis** (*Einstellungen → Preise*): wo das Auto jetzt ist oder eine Home-Assistant-Zone. Eine dort erkannte Ladung gilt als Zuhause-Ladung zu diesem Preis. Die Position bleibt in Home Assistant.

### Čeština

- **Cena za kWh ve formuláři nabíjení** vedle částky: zadáte jedno, druhé se doplní. Ukládá se jen částka.
- **Velmi nízká částka se potvrzuje:** průměrně pod 0,10 za kWh.
- **Další domácí místa s vlastní cenou** (*Nastavení → Ceny*): poloha auta nebo zóna Home Assistantu. Nabíjení zaznamenané tam je domácí za tuto cenu. Poloha zůstává v Home Assistantu.

## 0.5.4

Stable: the fixes asked for by the HACS review (security first). Nothing to set up; every setting and every entry stays.

### English

- **Only an administrator answers an access request.** The Accept / Reject buttons of the notification now count only when pressed by an active administrator of Home Assistant (anyone else, and the phone that asked, is ignored), and carry an id of their own that the phone does not know.
- **No more addresses asked on a saved link's behalf.** A saved QR link is checked only when it is https, on the usual port, and under the domain of a known operator; redirects are followed by hand (4 at most), each one checked the same way. Any other link stays saved but is never contacted: *not verified*.
- **Names are text.** A car, station, note or card called `Passat "B8" <img …>` is shown as typed in the charts and everywhere else; nothing in it runs.
- **Nothing blocks Home Assistant any more:** receipt photos are looked up and read off the main loop, a downloaded map square is checked and read in one background job, and the time zones of the sources are built once.
- **Other integrations' keys are never read.** Home Assistant's Tankerkönig integration is used through its sensors only; with a key of its own, Car Costs asks Tankerkönig as before.
- **Settings services for administrators only:** `set_payment_plan` and `set_charge_qr_options`. Adding or changing costs and receipts stays open.
- **README:** installing by searching *Car Costs* in HACS comes first; the custom repository is the second way. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **Solo un amministratore risponde a una richiesta di accesso.** I pulsanti Accetta / Rifiuta della notifica valgono solo se premuti da un amministratore attivo di Home Assistant (chiunque altro, e il telefono che ha chiesto, è ignorato) e portano un id proprio che il telefono non conosce.
- **Niente più indirizzi chiesti per conto di un link salvato.** Un link QR salvato viene controllato solo se è https, sulla porta solita e sotto il dominio di un operatore noto; i reindirizzamenti si seguono a mano (al massimo 4), ognuno controllato allo stesso modo. Ogni altro link resta salvato ma non viene mai contattato: *non verificato*.
- **I nomi sono testo.** Un'auto, una stazione, una nota o una carta chiamata `Passat "B8" <img …>` si vede com'è scritta nei grafici e ovunque; niente di ciò che contiene viene eseguito.
- **Niente blocca più Home Assistant:** le foto degli scontrini si cercano e si leggono fuori dal ciclo principale, un quadrato di mappa scaricato si controlla e si legge in un solo lavoro in background, e i fusi orari delle fonti si creano una volta sola.
- **Le chiavi di altre integrazioni non si leggono mai.** L'integrazione Tankerkönig di Home Assistant si usa solo tramite i suoi sensori; con una chiave propria, Car Costs chiede a Tankerkönig come prima.
- **Servizi delle impostazioni solo per amministratori:** `set_payment_plan` e `set_charge_qr_options`. Aggiungere o modificare spese e scontrini resta aperto.
- **README:** per prima l'installazione cercando *Car Costs* in HACS; il repository personalizzato è la seconda strada. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Nur ein Administrator beantwortet eine Zugriffsanfrage.** Die Annehmen/Ablehnen-Knöpfe der Benachrichtigung zählen nur, wenn ein aktiver Administrator von Home Assistant sie drückt (jeder andere und das anfragende Handy werden ignoriert), und tragen eine eigene ID, die das Handy nicht kennt.
- **Keine Adressen mehr im Auftrag eines gespeicherten Links.** Ein gespeicherter QR-Link wird nur geprüft, wenn er https ist, den üblichen Port nutzt und unter der Domain eines bekannten Betreibers liegt; Weiterleitungen werden von Hand verfolgt (höchstens 4), jede gleich geprüft. Jeder andere Link bleibt gespeichert, wird aber nie angefragt: *nicht geprüft*.
- **Namen sind Text.** Ein Auto, eine Station, eine Notiz oder Karte namens `Passat "B8" <img …>` wird in den Diagrammen und überall so angezeigt, wie sie getippt wurde; nichts darin wird ausgeführt.
- **Nichts blockiert Home Assistant mehr:** Belegfotos werden außerhalb der Hauptschleife gesucht und gelesen, ein geladenes Kartenquadrat wird in einem Hintergrundjob geprüft und gelesen, und die Zeitzonen der Quellen werden einmal angelegt.
- **Schlüssel anderer Integrationen werden nie gelesen.** Die Tankerkönig-Integration von Home Assistant wird nur über ihre Sensoren genutzt; mit eigenem Schlüssel fragt Car Costs Tankerkönig wie bisher.
- **Einstellungsdienste nur für Administratoren:** `set_payment_plan` und `set_charge_qr_options`. Kosten und Belege hinzufügen oder ändern bleibt offen.
- **README:** Zuerst die Installation über die Suche nach *Car Costs* in HACS; das benutzerdefinierte Repository ist der zweite Weg. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Žádost o přístup vyřizuje jen správce.** Tlačítka Přijmout / Odmítnout v oznámení platí jen tehdy, když je stiskne aktivní správce Home Assistantu (kdokoli jiný i telefon, který žádal, se ignoruje), a nesou vlastní id, které telefon nezná.
- **Žádné adresy na objednávku uloženého odkazu.** Uložený QR odkaz se ověřuje jen tehdy, je-li https, na běžném portu a pod doménou známého provozovatele; přesměrování se následují ručně (nejvýše 4), každé se kontroluje stejně. Jiný odkaz zůstane uložen, ale nikdy se nekontaktuje: *neověřeno*.
- **Jména jsou text.** Auto, stanice, poznámka nebo karta s názvem `Passat "B8" <img …>` se v grafech i jinde zobrazí tak, jak je napsána; nic z toho se nespustí.
- **Nic už neblokuje Home Assistant:** fotografie účtenek se hledají a čtou mimo hlavní smyčku, stažený čtverec mapy se ověřuje a čte v jedné úloze na pozadí a časová pásma zdrojů se vytvářejí jednou.
- **Klíče jiných integrací se nikdy nečtou.** Integrace Tankerkönig z Home Assistantu se používá jen přes její senzory; s vlastním klíčem se Car Costs Tankerkönigu ptá jako dřív.
- **Služby nastavení jen pro správce:** `set_payment_plan` a `set_charge_qr_options`. Přidávání a úpravy nákladů a účtenek zůstává otevřené.
- **README:** na prvním místě instalace vyhledáním *Car Costs* v HACS; vlastní repozitář je druhá cesta. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.3

Stable: two fixes found on a real Home Assistant with 0.5.2. From 0.5.2 the update keeps every setting and every entry.

### English

- **Tankerkönig no longer blocks the key:** the map asked Tankerkönig at every move, and the key, also used by Home Assistant's own Tankerkönig integration, was blocked for too many requests. Now:
  - with the same key as Home Assistant's Tankerkönig integration only its sensors are used, and Tankerkönig is not asked;
  - with a key of its own, at most one request every 5 minutes, once for 25 km around (only `list.php`), kept;
  - after a refusal, not again for 15 minutes, then 30, then every hour.
- **Tankerkönig's own words:** the log writes what Tankerkönig answered (without the key), and *Settings → Sources* says *key blocked for too many requests, trying again in 25 min*, or the words of the refusal.
- **MIMIT, the day of the extraction:** after the update the map could still say *Prices of 10 Dec at 08:00* from the data kept by an older version. Now it always says *Extract of 11/12*, the day of the MIMIT file, and data kept by an older version is downloaded again at once.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **Tankerkönig non blocca più la chiave:** la mappa chiedeva a Tankerkönig a ogni spostamento, e la chiave, usata anche dall'integrazione Tankerkönig di Home Assistant, veniva bloccata per troppe richieste. Ora:
  - con la stessa chiave dell'integrazione Tankerkönig di Home Assistant si usano solo i suoi sensori, e Tankerkönig non viene chiesto;
  - con una chiave propria, al massimo una richiesta ogni 5 minuti, una volta per 25 km intorno (solo `list.php`), tenuta in memoria;
  - dopo un rifiuto, non prima di 15 minuti, poi 30, poi ogni ora.
- **Le parole di Tankerkönig:** il log scrive cosa ha risposto Tankerkönig (senza la chiave), e *Impostazioni → Fonti* dice *chiave bloccata per troppe richieste, riprovo tra 25 min*, oppure le parole del rifiuto.
- **MIMIT, la data dell'estrazione:** dopo l'aggiornamento la mappa poteva ancora dire *Prezzi di 10 dic alle 08:00* dai dati tenuti da una versione precedente. Ora dice sempre *Estrazione del 11/12*, il giorno del file MIMIT, e i dati di una versione precedente vengono riscaricati subito.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Tankerkönig sperrt den Schlüssel nicht mehr:** die Karte fragte Tankerkönig bei jeder Bewegung, und der Schlüssel, den auch die Tankerkönig-Integration von Home Assistant nutzt, wurde wegen zu vieler Anfragen gesperrt. Jetzt:
  - mit demselben Schlüssel wie die Tankerkönig-Integration von Home Assistant werden nur deren Sensoren genutzt, Tankerkönig wird nicht gefragt;
  - mit eigenem Schlüssel höchstens eine Anfrage alle 5 Minuten, einmal für 25 km ringsum (nur `list.php`), gespeichert;
  - nach einer Ablehnung erst wieder nach 15 Minuten, dann 30, dann stündlich.
- **Tankerkönigs eigene Worte:** das Log schreibt, was Tankerkönig geantwortet hat (ohne den Schlüssel), und *Einstellungen → Quellen* sagt *Schlüssel wegen zu vieler Anfragen gesperrt, neuer Versuch in 25 Min.* oder die Worte der Ablehnung.
- **MIMIT, der Tag des Auszugs:** nach dem Update konnte die Karte noch *Preise vom 10. Dez. um 08:00* aus den Daten einer früheren Version zeigen. Jetzt zeigt sie immer *Stand vom 11.12.*, den Tag der MIMIT-Datei, und Daten einer früheren Version werden sofort neu geladen.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Tankerkönig už klíč neblokuje:** mapa se ptala Tankerkönigu při každém posunu a klíč, který používá i integrace Tankerkönig v Home Assistantu, byl zablokován kvůli příliš mnoha dotazům. Nyní:
  - se stejným klíčem jako integrace Tankerkönig v Home Assistantu se používají jen její senzory a Tankerkönig se neptá;
  - s vlastním klíčem nejvýše jeden dotaz za 5 minut, jednou pro 25 km kolem (jen `list.php`), uložený;
  - po odmítnutí znovu až za 15 minut, pak za 30, pak každou hodinu.
- **Vlastní slova Tankerkönigu:** log zapíše, co Tankerkönig odpověděl (bez klíče), a *Nastavení → Zdroje* říká *klíč zablokován kvůli příliš mnoha dotazům, další pokus za 25 min*, nebo slova odmítnutí.
- **MIMIT, den výpisu:** po aktualizaci mohla mapa ještě ukazovat *Ceny z 10. pro. v 08:00* z dat starší verze. Nyní vždy říká *Výpis z 11. 12.*, den souboru MIMIT, a data starší verze se hned stáhnou znovu.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.2

Stable: everything of the betas 0.5.2b1 and b2, checked on a real Home Assistant, and the day of the MIMIT file. From 0.5.1 or from a 0.5.2 beta the update keeps every setting and every entry.

### English

- **The map's data from car-costs-data:** every week the charging and petrol stations of each European country are taken from Geofabrik's OpenStreetMap extracts and published as squares of 2° in the release *data* of [car-costs-data](https://github.com/EdisonACDC/car-costs-data). The map downloads only the squares around it, without waiting for Overpass; Overpass is asked only where the squares have nothing. In this repository there is no release of data, so HACS only ever sees versions.
- **Open Charge Map without a key:** the squares can carry the Open Charge Map points under CC BY 4.0, with their attribution; with a key of your own Open Charge Map itself is asked, as before.
- **MIMIT every morning:** the file of the Ministry comes out between 8 and 10 with the prices of the day before. It is read from 8; while it is older than yesterday's it is asked again every hour until noon, with *If-Modified-Since* (an unchanged file is not downloaded again); it is never kept longer than 24 hours. A download that does not end in 30 minutes is started again.
- **The day of the extraction:** the Italian prices say *Extract of 11/12*, the day of the MIMIT file, no longer an hour that the file does not have.
- **Old prices in orange:** prices older than two days say *prices from 6 days ago* in orange, in the bar of the map and in the list.
- **Portugal** is never kept longer than 24 hours; France and Spain are asked live, as before.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **I dati della mappa da car-costs-data:** ogni settimana colonnine e distributori di ogni paese europeo vengono presi dagli estratti OpenStreetMap di Geofabrik e pubblicati come quadrati di 2° nella release *data* di [car-costs-data](https://github.com/EdisonACDC/car-costs-data). La mappa scarica solo i quadrati intorno, senza aspettare Overpass; Overpass viene chiesto solo dove i quadrati non hanno niente. In questa repository non ci sono release di dati, quindi HACS vede solo versioni.
- **Open Charge Map senza chiave:** i quadrati possono contenere i punti di Open Charge Map in CC BY 4.0, con la loro attribuzione; con una chiave propria si chiede a Open Charge Map stesso, come prima.
- **MIMIT ogni mattina:** il file del Ministero esce tra le 8 e le 10 con i prezzi del giorno prima. Viene letto dalle 8; finché è più vecchio di quello di ieri viene richiesto ogni ora fino alle 12, con *If-Modified-Since* (un file non cambiato non viene riscaricato); non resta mai in memoria più di 24 ore. Un download che non finisce in 30 minuti riparte.
- **La data dell'estrazione:** i prezzi italiani dicono *Estrazione del 11/12*, il giorno del file MIMIT, non più un'ora che il file non ha.
- **Prezzi vecchi in arancione:** i prezzi con più di due giorni dicono *prezzi di 6 giorni fa* in arancione, nella barra della mappa e nella lista.
- **Il Portogallo** non resta mai in memoria più di 24 ore; Francia e Spagna vengono chieste in diretta, come prima.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Die Kartendaten von car-costs-data:** jede Woche werden die Ladesäulen und Tankstellen jedes europäischen Landes aus den OpenStreetMap-Auszügen von Geofabrik genommen und als Quadrate von 2° im Release *data* von [car-costs-data](https://github.com/EdisonACDC/car-costs-data) veröffentlicht. Die Karte lädt nur die Quadrate ringsum, ohne auf Overpass zu warten; Overpass wird nur gefragt, wo die Quadrate nichts haben. In diesem Repository gibt es kein Release mit Daten, HACS sieht also nur Versionen.
- **Open Charge Map ohne Schlüssel:** die Quadrate können die Punkte von Open Charge Map unter CC BY 4.0 enthalten, mit Namensnennung; mit eigenem Schlüssel wird wie bisher Open Charge Map selbst gefragt.
- **MIMIT jeden Morgen:** die Datei des Ministeriums erscheint zwischen 8 und 10 Uhr mit den Preisen des Vortags. Sie wird ab 8 Uhr gelesen; solange sie älter ist als die von gestern, wird sie bis 12 Uhr stündlich neu angefragt, mit *If-Modified-Since* (eine unveränderte Datei wird nicht erneut geladen); sie wird nie länger als 24 Stunden behalten. Ein Download, der nicht in 30 Minuten endet, startet neu.
- **Der Tag des Auszugs:** die italienischen Preise sagen *Stand vom 11.12.*, den Tag der MIMIT-Datei, nicht mehr eine Uhrzeit, die die Datei nicht hat.
- **Alte Preise in Orange:** Preise älter als zwei Tage sagen *Preise von vor 6 Tagen* in Orange, in der Leiste der Karte und in der Liste.
- **Portugal** wird nie länger als 24 Stunden behalten; Frankreich und Spanien werden wie bisher live gefragt.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Data mapy z car-costs-data:** každý týden se nabíjecí a čerpací stanice každé evropské země berou z výřezů OpenStreetMap od Geofabriku a zveřejňují jako čtverce 2° ve vydání *data* repozitáře [car-costs-data](https://github.com/EdisonACDC/car-costs-data). Mapa stahuje jen čtverce kolem sebe, bez čekání na Overpass; Overpass se ptá jen tam, kde čtverce nic nemají. V tomto repozitáři nejsou vydání s daty, takže HACS vidí jen verze.
- **Open Charge Map bez klíče:** čtverce mohou obsahovat body Open Charge Map pod CC BY 4.0, s uvedením autorů; s vlastním klíčem se jako dosud ptá přímo Open Charge Map.
- **MIMIT každé ráno:** soubor ministerstva vychází mezi 8. a 10. hodinou s cenami předchozího dne. Čte se od 8 hodin; dokud je starší než včerejší, stahuje se znovu každou hodinu do poledne, s *If-Modified-Since* (nezměněný soubor se znovu nestahuje); nikdy se neuchovává déle než 24 hodin. Stahování, které neskončí do 30 minut, se spustí znovu.
- **Den výpisu:** italské ceny říkají *Výpis z 11. 12.*, den souboru MIMIT, už ne hodinu, kterou soubor nemá.
- **Staré ceny oranžově:** ceny starší než dva dny říkají *ceny staré 6 dní* oranžově, v liště mapy i v seznamu.
- **Portugalsko** se nikdy neuchovává déle než 24 hodin; Francie a Španělsko se jako dosud ptají živě.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.2b2

Beta: the Italian prices stood still. In Vercelli on 12 December the map still said *Prezzi di 6 dic alle 08:00*: the MIMIT file had not been read again for six days, and nothing said how old the prices were.

### English

- **MIMIT once a day, for sure:** the file of the Ministry comes out at about 8:45 with the prices of the day before. It is read after 9:30 (it was 8:30, sometimes before the new file was out), never kept longer than 24 hours, and while the file is older than it should be it is asked again every two hours, without any cache on the way.
- **A download that never ends is started again:** after 30 minutes it is stopped and started anew, with a line in the log; meanwhile the map shows the prices it has.
- **Old prices are said, in orange:** prices older than two days show *prices from 6 days ago* in orange, in the bar of the map and in the list; the date is in the station's details. Yesterday's MIMIT prices (the usual) stay as before.
- **The other daily sources:** France and Spain are asked live (every 5 and 30 minutes), Portugal every 6 hours and now never kept longer than 24 hours.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **MIMIT una volta al giorno, davvero:** il file del Ministero esce verso le 8:45 con i prezzi del giorno prima. Viene letto dopo le 9:30 (prima alle 8:30, a volte prima che uscisse il file nuovo), non resta mai in memoria più di 24 ore, e finché il file è più vecchio del dovuto viene richiesto ogni due ore, senza cache intermedie.
- **Un download che non finisce riparte:** dopo 30 minuti viene fermato e ricominciato, con una riga nel log; intanto la mappa mostra i prezzi che ha.
- **I prezzi vecchi si vedono, in arancione:** i prezzi con più di due giorni mostrano *prezzi di 6 giorni fa* in arancione, nella barra della mappa e nella lista; la data è nei dettagli del distributore. I prezzi MIMIT di ieri (il caso normale) restano come prima.
- **Le altre fonti giornaliere:** Francia e Spagna vengono chieste in diretta (ogni 5 e 30 minuti), il Portogallo ogni 6 ore e ora mai tenuto oltre 24 ore.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **MIMIT einmal am Tag, sicher:** die Datei des Ministeriums erscheint gegen 8:45 mit den Preisen des Vortags. Sie wird nach 9:30 gelesen (vorher 8:30, manchmal bevor die neue Datei da war), nie länger als 24 Stunden behalten, und solange die Datei älter ist als sie sein sollte, wird sie alle zwei Stunden neu angefragt, ohne Zwischenspeicher.
- **Ein Download, der nicht endet, startet neu:** nach 30 Minuten wird er abgebrochen und neu begonnen, mit einer Zeile im Log; derweil zeigt die Karte die vorhandenen Preise.
- **Alte Preise werden gesagt, in Orange:** Preise älter als zwei Tage zeigen *Preise von vor 6 Tagen* in Orange, in der Leiste der Karte und in der Liste; das Datum steht in den Details der Tankstelle. Die MIMIT-Preise von gestern (der Normalfall) bleiben wie bisher.
- **Die anderen täglichen Quellen:** Frankreich und Spanien werden live gefragt (alle 5 und 30 Minuten), Portugal alle 6 Stunden und jetzt nie länger als 24 Stunden behalten.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **MIMIT jednou denně, spolehlivě:** soubor ministerstva vychází kolem 8:45 s cenami předchozího dne. Čte se po 9:30 (dříve v 8:30, někdy dřív, než nový soubor vyšel), nikdy se neuchovává déle než 24 hodin a dokud je soubor starší, než má být, stahuje se znovu každé dvě hodiny, bez mezipaměti po cestě.
- **Stahování, které neskončí, se spustí znovu:** po 30 minutách se zastaví a začne znovu, s řádkem v logu; mapa mezitím ukazuje ceny, které má.
- **Staré ceny se ohlásí oranžově:** ceny starší než dva dny ukazují *ceny staré 6 dní* oranžově, v liště mapy i v seznamu; datum je v podrobnostech stanice. Včerejší ceny MIMIT (běžný stav) zůstávají jako dosud.
- **Ostatní denní zdroje:** Francie a Španělsko se ptají živě (každých 5 a 30 minut), Portugalsko každých 6 hodin a nyní se nikdy neuchovává déle než 24 hodin.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.2b1

Beta: the map's data from Geofabrik, in a repository of its own. The weekly export of OpenStreetMap now runs in [car-costs-data](https://github.com/EdisonACDC/car-costs-data) and is published in its release *data*: in car-costs there is no release of data and no workflow of data, so HACS only ever sees the versions of the integration.

### English

- **The map's data from car-costs-data:** every week the charging and petrol stations of each European country are taken from Geofabrik's OpenStreetMap extracts with osmium (one job per country, four at a time) and published as squares of 2° with *index.json* in the release *data* of [car-costs-data](https://github.com/EdisonACDC/car-costs-data). The map downloads only the squares around it, without asking Overpass; a country that fails keeps last week's squares.
- **Open Charge Map without a key:** the squares also carry the Open Charge Map points released under CC BY 4.0, with their attribution. Whoever has no key of their own sees them on the map; with a key, Open Charge Map itself is asked, as before.
- **Overpass only where the squares have nothing,** with 8 seconds in all, as in 0.5.1.
- **Nothing for HACS to confuse:** car-costs publishes only versions of the integration; the data has its own repository.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **I dati della mappa da car-costs-data:** ogni settimana colonnine e distributori di ogni paese europeo vengono presi dagli estratti OpenStreetMap di Geofabrik con osmium (un job per paese, quattro alla volta) e pubblicati come quadrati di 2° con *index.json* nella release *data* di [car-costs-data](https://github.com/EdisonACDC/car-costs-data). La mappa scarica solo i quadrati intorno, senza chiedere a Overpass; un paese che non riesce tiene i quadrati della settimana prima.
- **Open Charge Map senza chiave:** i quadrati contengono anche i punti di Open Charge Map pubblicati con licenza CC BY 4.0, con la loro attribuzione. Chi non ha una chiave propria li vede sulla mappa; con una chiave si chiede a Open Charge Map stesso, come prima.
- **Overpass solo dove i quadrati non hanno niente,** con 8 secondi in tutto, come nella 0.5.1.
- **Niente che HACS possa confondere:** car-costs pubblica solo versioni dell'integrazione; i dati hanno una repository loro.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Die Kartendaten von car-costs-data:** jede Woche werden die Ladesäulen und Tankstellen jedes europäischen Landes mit osmium aus den OpenStreetMap-Auszügen von Geofabrik genommen (ein Job pro Land, vier gleichzeitig) und als Quadrate von 2° mit *index.json* im Release *data* von [car-costs-data](https://github.com/EdisonACDC/car-costs-data) veröffentlicht. Die Karte lädt nur die Quadrate ringsum, ohne Overpass zu fragen; ein Land, das scheitert, behält die Quadrate der Vorwoche.
- **Open Charge Map ohne Schlüssel:** die Quadrate enthalten auch die Punkte von Open Charge Map unter CC BY 4.0, mit Namensnennung. Wer keinen eigenen Schlüssel hat, sieht sie auf der Karte; mit Schlüssel wird wie bisher Open Charge Map selbst gefragt.
- **Overpass nur, wo die Quadrate nichts haben,** mit insgesamt 8 Sekunden, wie in 0.5.1.
- **Nichts, was HACS verwechseln kann:** car-costs veröffentlicht nur Versionen der Integration; die Daten haben ein eigenes Repository.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Data mapy z car-costs-data:** každý týden se nabíjecí a čerpací stanice každé evropské země berou nástrojem osmium z výřezů OpenStreetMap od Geofabriku (jedna úloha na zemi, čtyři najednou) a zveřejňují se jako čtverce 2° s *index.json* ve vydání *data* repozitáře [car-costs-data](https://github.com/EdisonACDC/car-costs-data). Mapa stahuje jen čtverce kolem sebe, bez dotazu na Overpass; země, která selže, si ponechá čtverce z minulého týdne.
- **Open Charge Map bez klíče:** čtverce obsahují i body Open Charge Map zveřejněné pod CC BY 4.0, s uvedením autorů. Kdo nemá vlastní klíč, uvidí je na mapě; s klíčem se jako dosud ptá přímo Open Charge Map.
- **Overpass jen tam, kde čtverce nic nemají,** celkem 8 sekund, jako v 0.5.1.
- **Nic, co by HACS mohl splést:** car-costs zveřejňuje jen verze integrace; data mají vlastní repozitář.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.1

Stable: everything of the betas 0.5.1b1 → b5, and a few fixes found on a real Home Assistant 2026.12. From 0.5.0 or from 0.5.1b5 the update keeps every setting and every entry.

### English

- **Charging stations from OpenStreetMap and Open Charge Map:** the map shows OpenStreetMap's charging and petrol stations in every European country (plugs, power, operator, hours), with © OpenStreetMap contributors, when the public Overpass servers answer; with a free Open Charge Map key (optional) also Open Charge Map's. No station twice: a station a national source also has is shown once, with the national price.
- **The sources at once:** Open Charge Map, the national price sources and OpenStreetMap are asked together; after at most 4 seconds the map shows what has arrived and says *still coming: OpenStreetMap* for the rest. Overpass gets 8 seconds in all.
- **Search:** a town comes before its province (*Vercelli* is the town); each suggestion says what it is.
- **Km card:** big, the km the car's readings measured; small and apart, the estimate before the first reading; the total on its own line. *This week · This month · Since always* with kWh, litres and cost, and the list of trips (electric, petrol, mixed).
- **Cheap refuel alert:** the kind as pills (*Battery · Petrol · Battery + petrol*), only the kinds that suit the car; lists open as a sheet from below.
- **Settings and options by sections:** *Configure* is a menu of sections, each saved alone; the first setup asks only the car and the comparison. In the app one card per section, one open at a time.
- **Keys from the app:** Tankerkönig and Open Charge Map can be pasted, tested and saved from *Settings → Keys and sources* (administrators only). Over http the *Paste* button is not shown (the browser does not allow it): paste with Ctrl+V or long-press → Paste. The masked key shown (*e82f…3097*) is never saved, and the same key for both services is pointed out.
- **The car not connected:** when the car's integration (e.g. MySkoda) could not sign in or does not answer, the *Car* tab says so (*MySkoda not connected (Škoda sign-in failed) – the car's data will come back by itself*) instead of losing battery and picture without a word.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **Colonnine da OpenStreetMap e Open Charge Map:** la mappa mostra colonnine e distributori di OpenStreetMap in tutti i paesi europei (prese, potenza, operatore, orari), con © OpenStreetMap contributors, quando i server pubblici Overpass rispondono; con una chiave gratuita di Open Charge Map (facoltativa) anche quelle di Open Charge Map. Nessuna stazione doppia: se una fonte nazionale ha la stessa stazione, compare una volta sola, con il prezzo nazionale.
- **Fonti in parallelo:** Open Charge Map, le fonti nazionali dei prezzi e OpenStreetMap vengono chieste insieme; dopo al massimo 4 secondi la mappa mostra ciò che è arrivato e per il resto dice *in arrivo: OpenStreetMap*. Overpass ha 8 secondi in tutto.
- **Ricerca:** la città prima della provincia (*Vercelli* è la città); ogni suggerimento dice che cos'è.
- **Scheda km:** in grande i km misurati dalle letture dell'auto; in piccolo e a parte la stima prima della prima lettura; il totale in una riga a sé. *Questa settimana · Questo mese · Da sempre* con kWh, litri e costo, e l'elenco dei viaggi (elettrico, benzina, misto).
- **Avviso rifornimento conveniente:** il tipo a pillole (*Batteria · Benzina · Batteria + benzina*), solo i tipi adatti all'auto; le liste si aprono come foglio dal basso.
- **Impostazioni e opzioni per sezioni:** *Configura* è un menu di sezioni, ognuna si salva da sola; la prima configurazione chiede solo auto e confronto. Nell'app una scheda per sezione, una aperta alla volta.
- **Chiavi dall'app:** Tankerkönig e Open Charge Map si incollano, si provano e si salvano da *Impostazioni → Chiavi e fonti* (solo amministratori). In http il pulsante *Incolla* non compare (il browser non lo permette): incolla con Ctrl+V o tieni premuto → Incolla. La chiave mascherata mostrata (*e82f…3097*) non viene mai salvata, e la stessa chiave per i due servizi viene segnalata.
- **Auto non collegata:** se l'integrazione dell'auto (es. MySkoda) non riesce ad accedere o non risponde, la scheda *Auto* lo dice (*MySkoda non collegata (accesso Škoda non riuscito) – i dati dell'auto torneranno da soli*) invece di perdere batteria e foto senza spiegazione.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Ladesäulen von OpenStreetMap und Open Charge Map:** die Karte zeigt Ladesäulen und Tankstellen von OpenStreetMap in allen europäischen Ländern (Stecker, Leistung, Betreiber, Öffnungszeiten), mit © OpenStreetMap contributors, wenn die öffentlichen Overpass-Server antworten; mit einem kostenlosen Open-Charge-Map-Schlüssel (optional) auch die von Open Charge Map. Keine Station doppelt: hat eine nationale Quelle dieselbe Station, erscheint sie einmal, mit dem nationalen Preis.
- **Quellen gleichzeitig:** Open Charge Map, die nationalen Preisquellen und OpenStreetMap werden zusammen gefragt; nach höchstens 4 Sekunden zeigt die Karte, was da ist, und sagt für den Rest *kommt noch: OpenStreetMap*. Overpass hat insgesamt 8 Sekunden.
- **Suche:** die Stadt vor der Provinz (*Vercelli* ist die Stadt); jeder Vorschlag sagt, was er ist.
- **Km-Karte:** groß die km, die die Daten des Autos gemessen haben; klein und getrennt die Schätzung vor den ersten Daten; die Summe in einer eigenen Zeile. *Diese Woche · Dieser Monat · Seit immer* mit kWh, Litern und Kosten, und die Liste der Fahrten (elektrisch, Benzin, gemischt).
- **Hinweis auf günstiges Tanken/Laden:** die Art als Pillen (*Batterie · Benzin · Batterie + Benzin*), nur die Arten, die zum Auto passen; Listen öffnen sich als Blatt von unten.
- **Einstellungen und Optionen nach Abschnitten:** *Konfigurieren* ist ein Menü von Abschnitten, jeder wird für sich gespeichert; die Ersteinrichtung fragt nur Auto und Vergleich. In der App eine Karte pro Abschnitt, eine offen.
- **Schlüssel aus der App:** Tankerkönig und Open Charge Map lassen sich unter *Einstellungen → Schlüssel und Quellen* einfügen, prüfen und speichern (nur Administratoren). Über http erscheint *Einfügen* nicht (der Browser erlaubt es nicht): mit Strg+V oder lange drücken → Einfügen. Der angezeigte verdeckte Schlüssel (*e82f…3097*) wird nie gespeichert, derselbe Schlüssel für beide Dienste wird gemeldet.
- **Auto nicht verbunden:** kann sich die Integration des Autos (z. B. MySkoda) nicht anmelden oder antwortet sie nicht, sagt es der Tab *Auto* (*MySkoda nicht verbunden (Škoda-Anmeldung fehlgeschlagen) – die Daten des Autos kommen von selbst zurück*), statt Batterie und Bild wortlos zu verlieren.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Nabíjecí stanice z OpenStreetMap a Open Charge Map:** mapa ukazuje nabíjecí a čerpací stanice z OpenStreetMap ve všech evropských zemích (konektory, výkon, provozovatel, otevírací doba), s © OpenStreetMap contributors, když veřejné servery Overpass odpovídají; s bezplatným klíčem Open Charge Map (nepovinným) i stanice z Open Charge Map. Žádná stanice dvakrát: má-li ji i národní zdroj, ukáže se jednou, s národní cenou.
- **Zdroje najednou:** Open Charge Map, národní zdroje cen a OpenStreetMap se ptají společně; nejpozději po 4 sekundách mapa ukáže, co dorazilo, a u zbytku říká *ještě se načítá: OpenStreetMap*. Overpass má celkem 8 sekund.
- **Hledání:** město před krajem (*Vercelli* je město); každý návrh říká, co je zač.
- **Karta km:** velce km změřené údaji z auta; malým písmem a zvlášť odhad před prvním údajem; součet na vlastním řádku. *Tento týden · Tento měsíc · Od začátku* s kWh, litry a cenou, a seznam jízd (elektřina, benzín, smíšené).
- **Upozornění na výhodné tankování/nabíjení:** druh jako tlačítka (*Baterie · Benzín · Baterie + benzín*), jen druhy, které se k autu hodí; seznamy se otevírají jako list zdola.
- **Nastavení a možnosti po oddílech:** *Konfigurovat* je nabídka oddílů, každý se ukládá zvlášť; první nastavení se ptá jen na auto a srovnání. V aplikaci jedna karta na oddíl, otevřená vždy jedna.
- **Klíče z aplikace:** Tankerkönig a Open Charge Map lze vložit, vyzkoušet a uložit v *Nastavení → Klíče a zdroje* (jen správci). Přes http se tlačítko *Vložit* nezobrazí (prohlížeč to nedovolí): vložte pomocí Ctrl+V nebo podržte prst → Vložit. Zobrazený zamaskovaný klíč (*e82f…3097*) se nikdy neuloží a stejný klíč pro obě služby se ohlásí.
- **Auto nepřipojeno:** když se integrace auta (např. MySkoda) nemůže přihlásit nebo neodpovídá, karta *Auto* to řekne (*MySkoda není připojena (přihlášení ke Škodě se nezdařilo) – údaje z auta se vrátí samy*), místo aby baterie a obrázek beze slova zmizely.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.1b5

Beta: the map no longer waits for a slow Overpass. With a valid Open Charge Map key the charging stations still came after about a minute where Overpass did not answer (502, "not JSON"): Open Charge Map was asked only after OpenStreetMap, and OpenStreetMap waited for three tries of 25 s each.

### English

- **The sources at once:** Open Charge Map, MIMIT, the GitHub data and Overpass are asked together, no longer one after the other.
- **What came is shown:** after at most 4 seconds the map shows what has arrived; the bar says *still coming: OpenStreetMap*, and the app asks again by itself every 2.5 s until it has come. The list no longer stays on *Loading…* when a source has already answered.
- **Overpass 8 s in all:** every try together (it was 25 s for each of three); the GitHub index 8 s. What comes later is kept and shown at the next ask.
- The alerts and the place of a charge still wait for every source, as before.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **Le fonti tutte insieme:** Open Charge Map, MIMIT, i dati su GitHub e Overpass vengono chiesti insieme, non più uno dopo l'altro.
- **Si vede ciò che è arrivato:** dopo al massimo 4 secondi la mappa mostra ciò che è arrivato; la barra dice *in arrivo: OpenStreetMap* e l'app richiede da sola ogni 2,5 s finché non arriva. La lista non resta più su *Caricamento…* se una fonte ha già risposto.
- **Overpass 8 s in tutto:** tutti i tentativi insieme (prima 25 s per ognuno dei tre); l'indice su GitHub 8 s. Ciò che arriva dopo viene tenuto e mostrato alla richiesta successiva.
- Gli avvisi e il luogo di una ricarica aspettano ancora tutte le fonti, come prima.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Die Quellen auf einmal:** Open Charge Map, MIMIT, die Daten auf GitHub und Overpass werden zusammen gefragt, nicht mehr nacheinander.
- **Was da ist, wird gezeigt:** nach höchstens 4 Sekunden zeigt die Karte, was angekommen ist; die Leiste sagt *kommt noch: OpenStreetMap*, und die App fragt alle 2,5 s von selbst nach, bis es da ist. Die Liste bleibt nicht mehr auf *Wird geladen…*, wenn eine Quelle schon geantwortet hat.
- **Overpass 8 s insgesamt:** alle Versuche zusammen (vorher 25 s für jeden der drei); der Index auf GitHub 8 s. Was später kommt, wird behalten und beim nächsten Fragen gezeigt.
- Die Hinweise und der Ort einer Ladung warten weiter auf alle Quellen, wie bisher.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Zdroje najednou:** Open Charge Map, MIMIT, data na GitHubu a Overpass se ptají společně, už ne jeden po druhém.
- **Ukáže se, co dorazilo:** nejpozději po 4 sekundách mapa ukáže, co dorazilo; lišta říká *ještě se načítá: OpenStreetMap* a aplikace se sama ptá znovu každých 2,5 s, dokud to nedorazí. Seznam už nezůstane na *Načítání…*, když nějaký zdroj už odpověděl.
- **Overpass celkem 8 s:** všechny pokusy dohromady (dříve 25 s pro každý ze tří); index na GitHubu 8 s. Co přijde později, se uchová a ukáže při dalším dotazu.
- Upozornění a místo nabíjení dál čekají na všechny zdroje, jako dosud.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.1b4

Beta: the settings by sections. To change one key (Open Charge Map) you had to press *Submit* on six steps in a row, and the key was at the bottom of the last one, among battery, AC/DC power and sources; in the app the keys could be seen but not entered. All the options keep their values: checked field by field on every section.

### English

- **The options are a menu:** *Configure* opens eight sections, each opens alone and is saved with one *Submit*, the rest stays as it is: 🚗 My car · ⚖️ Comparison · 💶 Purchase and instalments · 📅 Fixed costs · ⚡ Electricity at home and receipts · 🔑 Keys and sources · 🗺️ Map and alerts · 🖥️ App and menu (and 🔧 what was found on the car, with a car device). Changing the Open Charge Map key is one step.
- **🔑 Keys and sources apart and short:** Tankerkönig and Open Charge Map, hidden while typed, with the link to get a free key (empty = no key), and every source with its state (*ok at 06:10*, *invalid OCM key*).
- **A short first setup:** only 🚗 My car and ⚖️ Comparison; the rest from the menu. Until the yearly costs are entered, Home Assistant's *Repairs* shows *complete the fixed costs*.
- **Keys from the app:** *Settings → Keys and sources → Keys (optional)*: *Paste*, *Test* (*✓ valid key* or *✗ refused (403)*), *Save* (written in the options, the source is used at once, also after a refused key, without restarting Home Assistant) and *Remove key*. Administrators of Home Assistant only; a key is only ever shown as `e82f…3097`, never in the log.
- **Settings in the app by sections:** an index of pills at the top (Car · Prices · Cards · QR codes · Alerts · Keys and sources · Linked phones · Advanced) and one glass card per section, one open at a time; the phone remembers the last one. *What each country has* is inside *Keys and sources*, closed until tapped.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **Le opzioni sono un menu:** *Configura* apre otto sezioni, ognuna si apre da sola e si salva con un solo *Invia*, il resto rimane com'è: 🚗 La mia auto · ⚖️ Confronto · 💶 Acquisto e rate · 📅 Costi fissi · ⚡ Corrente di casa e scontrini · 🔑 Chiavi e fonti · 🗺️ Mappa e avvisi · 🖥️ App e menu (e 🔧 cosa è stato trovato sull'auto, con un dispositivo auto). Cambiare la chiave Open Charge Map è un passo solo.
- **🔑 Chiavi e fonti a parte e corta:** Tankerkönig e Open Charge Map, nascoste mentre si scrivono, con il link per ottenere una chiave gratuita (vuoto = nessuna chiave), e ogni fonte con il suo stato (*ok alle 06:10*, *chiave OCM non valida*).
- **Prima installazione corta:** solo 🚗 La mia auto e ⚖️ Confronto; il resto dal menu. Finché mancano i costi annuali, le *Riparazioni* di Home Assistant mostrano *completa i costi fissi*.
- **Chiavi dall'app:** *Impostazioni → Chiavi e fonti → Chiavi (facoltative)*: *Incolla*, *Prova* (*✓ chiave valida* o *✗ rifiutata (403)*), *Salva* (scritta nelle opzioni, la fonte si usa subito, anche dopo una chiave rifiutata, senza riavviare Home Assistant) e *Rimuovi chiave*. Solo per gli amministratori di Home Assistant; una chiave si vede solo come `e82f…3097`, mai nei log.
- **Impostazioni dell'app per settori:** un indice di pillole in cima (Auto · Prezzi · Tessere · QR colonnine · Avvisi · Chiavi e fonti · Telefoni collegati · Avanzate) e una scheda vetro per settore, una aperta alla volta; il telefono ricorda l'ultima. *Cosa c'è in ogni paese* sta in *Chiavi e fonti*, chiuso finché non lo tocchi.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Die Optionen sind ein Menü:** *Konfigurieren* öffnet acht Bereiche, jeder öffnet sich allein und wird mit einem einzigen *Senden* gespeichert, der Rest bleibt, wie er ist: 🚗 Mein Auto · ⚖️ Vergleich · 💶 Kauf und Raten · 📅 Fixkosten · ⚡ Strom zu Hause und Belege · 🔑 Schlüssel und Quellen · 🗺️ Karte und Hinweise · 🖥️ App und Menü (und 🔧 was am Auto gefunden wurde, mit einem Auto-Gerät). Den Open-Charge-Map-Schlüssel ändern ist ein einziger Schritt.
- **🔑 Schlüssel und Quellen für sich und kurz:** Tankerkönig und Open Charge Map, beim Tippen verborgen, mit dem Link zu einem kostenlosen Schlüssel (leer = kein Schlüssel), und jede Quelle mit ihrem Zustand (*ok um 06:10*, *OCM-Schlüssel ungültig*).
- **Kurze erste Einrichtung:** nur 🚗 Mein Auto und ⚖️ Vergleich; der Rest im Menü. Solange die Jahreskosten fehlen, zeigen die *Reparaturen* von Home Assistant *Fixkosten ergänzen*.
- **Schlüssel aus der App:** *Einstellungen → Schlüssel und Quellen → Schlüssel (freiwillig)*: *Einfügen*, *Prüfen* (*✓ Schlüssel gültig* oder *✗ abgelehnt (403)*), *Speichern* (in die Optionen geschrieben, die Quelle wird sofort genutzt, auch nach einem abgelehnten Schlüssel, ohne Home Assistant neu zu starten) und *Schlüssel entfernen*. Nur für Administratoren von Home Assistant; ein Schlüssel erscheint nur als `e82f…3097`, nie im Log.
- **Einstellungen der App nach Bereichen:** ein Index aus Pillen oben (Auto · Preise · Karten · QR-Codes · Hinweise · Schlüssel und Quellen · Verbundene Handys · Erweitert) und eine Glaskarte pro Bereich, eine offen zur Zeit; das Handy merkt sich die letzte. *Was es in jedem Land gibt* steht in *Schlüssel und Quellen*, geschlossen, bis man es antippt.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Možnosti jsou menu:** *Konfigurovat* otevře osm oddílů, každý se otevře samostatně a uloží se jedním *Odeslat*, zbytek zůstane, jak je: 🚗 Moje auto · ⚖️ Srovnání · 💶 Nákup a splátky · 📅 Pevné náklady · ⚡ Elektřina doma a účtenky · 🔑 Klíče a zdroje · 🗺️ Mapa a upozornění · 🖥️ Aplikace a menu (a 🔧 co bylo na autě nalezeno, se zařízením auta). Změna klíče Open Charge Map je jediný krok.
- **🔑 Klíče a zdroje zvlášť a krátce:** Tankerkönig a Open Charge Map, při psaní skryté, s odkazem na bezplatný klíč (prázdné = žádný klíč), a každý zdroj se svým stavem (*ok v 06:10*, *neplatný klíč OCM*).
- **Krátké první nastavení:** jen 🚗 Moje auto a ⚖️ Srovnání; zbytek z menu. Dokud chybí roční náklady, *Opravy* Home Assistantu ukazují *doplňte pevné náklady*.
- **Klíče z aplikace:** *Nastavení → Klíče a zdroje → Klíče (volitelné)*: *Vložit*, *Vyzkoušet* (*✓ platný klíč* nebo *✗ odmítnut (403)*), *Uložit* (zapíše se do možností, zdroj se použije hned, i po odmítnutém klíči, bez restartu Home Assistantu) a *Odebrat klíč*. Jen pro správce Home Assistantu; klíč se ukazuje jen jako `e82f…3097`, nikdy v logu.
- **Nastavení aplikace po oddílech:** nahoře rejstřík z pilulek (Auto · Ceny · Karty · QR kódy · Upozornění · Klíče a zdroje · Propojené telefony · Pokročilé) a pro každý oddíl jedna skleněná karta, otevřená vždy jen jedna; telefon si pamatuje poslední. *Co je v které zemi* je v *Klíče a zdroje*, zavřené, dokud na něj neklepnete.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.1b3

Beta: OpenStreetMap's charging stations without depending on Overpass at every opening. One evening every public Overpass instance was down at once (502, timeouts, "runtime error: open64"), and the map in Italy had no charging station. Checked with an exported square of Vercelli and made-up failures; the first export runs when this beta is merged and Overpass answers again.

### English

- **OpenStreetMap from GitHub:** once a week a workflow of this repository asks Overpass for all the charging and petrol stations of Europe, in turn on four public instances and again the next nights for what failed, and publishes them as squares of 2° (compressed GeoJSON with only the tags the app reads, an index with the date and checksums, ODbL attribution). A square that could not be asked keeps last week's file.
- **Only the squares around the map** are downloaded, kept 7 days in Home Assistant's storage for every phone, and checked in the background against the index: a newer square replaces the old one without waiting.
- **Overpass only as the last resort,** when GitHub has nothing for that square.
- **Petrol stations without a price** come the same way, for the countries without a price source; with a national source nothing is shown twice.
- **Nothing to show:** when neither GitHub nor Overpass answers and nothing is kept, the map says *OSM charging stations not available right now, trying again shortly*, and asks again by itself.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **OpenStreetMap da GitHub:** una volta a settimana un workflow di questa repository chiede a Overpass tutte le colonnine e i distributori d'Europa, a turno su quattro istanze pubbliche e di nuovo le notti successive per quello che non è riuscito, e li pubblica come quadrati di 2° (GeoJSON compresso con i soli tag che l'app legge, un indice con data e checksum, attribuzione ODbL). Un quadrato che non si è potuto chiedere resta quello della settimana prima.
- **Solo i quadrati attorno alla mappa** vengono scaricati, tenuti 7 giorni nella memoria di Home Assistant per tutti i telefoni e confrontati in background con l'indice: un quadrato più nuovo sostituisce il vecchio senza attese.
- **Overpass solo come ultimo ripiego,** quando GitHub non ha niente per quel quadrato.
- **Distributori senza prezzo** nello stesso modo, per i paesi senza fonte prezzi; con una fonte nazionale niente compare due volte.
- **Niente da mostrare:** se né GitHub né Overpass rispondono e non c'è niente in memoria, la mappa scrive *Colonnine OSM non disponibili adesso, riprovo tra poco* e riprova da sola.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **OpenStreetMap von GitHub:** einmal pro Woche fragt ein Workflow dieses Repositorys Overpass nach allen Ladesäulen und Tankstellen Europas, abwechselnd bei vier öffentlichen Instanzen und in den folgenden Nächten erneut für das, was fehlschlug, und veröffentlicht sie als Quadrate von 2° (komprimiertes GeoJSON nur mit den Tags, die die App liest, ein Index mit Datum und Prüfsummen, ODbL-Quellenangabe). Ein Quadrat, das nicht abgefragt werden konnte, behält die Datei der Vorwoche.
- **Nur die Quadrate um die Karte** werden geladen, 7 Tage im Speicher von Home Assistant für alle Handys behalten und im Hintergrund mit dem Index verglichen: ein neueres Quadrat ersetzt das alte ohne Wartezeit.
- **Overpass nur als letzter Ausweg,** wenn GitHub für dieses Quadrat nichts hat.
- **Tankstellen ohne Preis** kommen genauso, für die Länder ohne Preisquelle; mit einer nationalen Quelle erscheint nichts doppelt.
- **Nichts anzuzeigen:** antworten weder GitHub noch Overpass und ist nichts gespeichert, steht auf der Karte *OSM-Ladesäulen gerade nicht verfügbar, ich versuche es gleich wieder*, und es wird von selbst erneut gefragt.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **OpenStreetMap z GitHubu:** jednou týdně se workflow tohoto repozitáře zeptá Overpassu na všechny nabíječky a čerpací stanice Evropy, střídavě na čtyřech veřejných instancích a další noci znovu na to, co se nepovedlo, a zveřejní je jako čtverce 2° (komprimovaný GeoJSON jen se značkami, které aplikace čte, index s datem a kontrolními součty, uvedení zdroje ODbL). Čtverec, na který se nepodařilo zeptat, si ponechá soubor z minulého týdne.
- **Stahují se jen čtverce kolem mapy,** uchovávají se 7 dní v úložišti Home Assistant pro všechny telefony a na pozadí se porovnávají s indexem: novější čtverec nahradí starý bez čekání.
- **Overpass jen jako poslední možnost,** když GitHub pro daný čtverec nic nemá.
- **Čerpací stanice bez ceny** stejným způsobem, pro země bez zdroje cen; s národním zdrojem se nic nezobrazí dvakrát.
- **Nic k zobrazení:** když neodpoví GitHub ani Overpass a nic není uložené, mapa napíše *Nabíječky OSM teď nejsou k dispozici, za chvíli to zkusím znovu* a sama to zkusí znovu.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.1b2

Beta: a clearer km card in *Costs*, and three fixes from a real system (OpenStreetMap down at one instance, the search for a town, the alert's kind). Checked with demo data and recorded or made-up answers; to verify on real systems.

### English

- **Km card, measured apart from estimated:** on top and big, only what the car's readings measured, *Since 02/12 (measured): ⚡ 58 km · ⛽ 0 km → 100 % electric*, with a bar of those km only. Below, small: *Before the readings (estimate): ⛽ 132 km*. The total of all the km (*190 km · 31 % electric*) is on its own line, no longer the share shown in *Costs*.
- **This week · This month · Since always:** each with electric km, petrol km, % electric, kWh and litres used and their cost (at the average price you paid); the estimate before the readings apart.
- **Trips:** date, km, electric / petrol / *mixed*, kWh or L and cost, from the km and the car moving. A trip still waiting for the battery's data says so. The stacked chart by day (green electric, orange petrol) is in *Costs → Charts*.
- **Same km:** how many km were measured and how many estimated before the readings.
- **OpenStreetMap when an instance is down:** any failure (502, 503, 504, 429, 500, a timeout, an answer that is not data) now goes to the next instance, starting from the one that answered last, with a short wait; the log says which instance answered and what the other said. An answer cut short is kept for an hour.
- **Search:** *Vercelli* is the town first, not the middle of its province; a province or region gives its chief town of the same name when there is one; each suggestion says what it is (*city*, *province*, *street*…).
- **Settings → Alerts:** the kind as pills (*Battery · Petrol · Battery + petrol*), only the kinds that suit the car (an electric car has nothing to choose, a combustion car petrol or diesel), the sliders only for the kind chosen. The lists of Settings open as a sheet from below with a ✓ on the chosen entry. Sliders no longer jump when the page is scrolled over them.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **Scheda km, misurati separati dagli stimati:** in cima e in grande solo quanto misurato dalle letture dell'auto, *Dal 02/12 (misurato): ⚡ 58 km · ⛽ 0 km → 100 % elettrico*, con la barra solo di quei km. Sotto, in piccolo: *Prima delle letture (stima): ⛽ 132 km*. Il totale di tutti i km (*190 km · 31 % elettrico*) è in una riga a parte e non è più la percentuale mostrata in *Spese*.
- **Questa settimana · Questo mese · Da sempre:** ognuna con km elettrici, km a benzina, % elettrico, kWh e litri usati e il loro costo (al prezzo medio pagato); la stima prima delle letture a parte.
- **Viaggi:** data, km, elettrico / benzina / *misto*, kWh o L e costo, dai km e dall'auto in movimento. Un viaggio in attesa dei dati della batteria lo dice. Il grafico a barre impilate per giorno (verde elettrico, arancione benzina) è in *Spese → Grafici*.
- **Stessi km:** quanti km sono misurati e quanti stimati prima delle letture.
- **OpenStreetMap con un'istanza ferma:** qualsiasi errore (502, 503, 504, 429, 500, un timeout, una risposta che non sono dati) passa all'istanza successiva, partendo da quella che ha risposto l'ultima volta, con una breve attesa; il log dice quale istanza ha risposto e cosa ha detto l'altra. Una risposta interrotta si conserva per un'ora.
- **Ricerca:** *Vercelli* è prima di tutto la città, non il centro della provincia; una provincia o una regione porta al capoluogo con lo stesso nome se esiste; ogni suggerimento dice cos'è (*città*, *provincia*, *via*…).
- **Impostazioni → Avvisi:** il tipo a pillole (*Batteria · Benzina · Batteria + benzina*), solo i tipi adatti all'auto (un'auto elettrica non ha scelta, una termica benzina o diesel), i cursori solo per il tipo scelto. Le tendine di Impostazioni si aprono come foglio dal basso con ✓ sulla voce scelta. I cursori non saltano più quando si scorre la pagina sopra di loro.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Km-Karte, gemessen getrennt von geschätzt:** oben und groß nur, was die Daten des Autos gemessen haben, *Seit 02.12. (gemessen): ⚡ 58 km · ⛽ 0 km → 100 % elektrisch*, mit einem Balken nur dieser km. Darunter klein: *Vor den Daten (Schätzung): ⛽ 132 km*. Die Summe aller km (*190 km · 31 % elektrisch*) steht in einer eigenen Zeile und ist nicht mehr der Anteil in *Kosten*.
- **Diese Woche · Diesen Monat · Seit Beginn:** jeweils Elektro-km, Benzin-km, % elektrisch, verbrauchte kWh und Liter und ihre Kosten (zum gezahlten Durchschnittspreis); die Schätzung vor den Daten getrennt.
- **Fahrten:** Datum, km, elektrisch / Benzin / *gemischt*, kWh oder L und Kosten, aus den km und dem fahrenden Auto. Eine Fahrt, die noch auf die Akkudaten wartet, sagt das. Das gestapelte Diagramm pro Tag (grün elektrisch, orange Benzin) ist unter *Kosten → Diagramme*.
- **Gleiche km:** wie viele km gemessen und wie viele vor den Daten geschätzt sind.
- **OpenStreetMap, wenn eine Instanz ausfällt:** jeder Fehler (502, 503, 504, 429, 500, Zeitüberschreitung, eine Antwort ohne Daten) geht jetzt an die nächste Instanz, beginnend mit der, die zuletzt geantwortet hat, mit kurzer Wartezeit; das Log nennt die Instanz, die geantwortet hat, und was die andere sagte. Eine abgebrochene Antwort wird eine Stunde behalten.
- **Suche:** *Vercelli* ist zuerst die Stadt, nicht die Mitte ihrer Provinz; eine Provinz oder Region führt zur gleichnamigen Hauptstadt, wenn es eine gibt; jeder Vorschlag sagt, was er ist (*Stadt*, *Provinz*, *Straße*…).
- **Einstellungen → Hinweise:** die Art als Pillen (*Akku · Benzin · Akku + Benzin*), nur die Arten, die zum Auto passen (ein Elektroauto hat keine Wahl, ein Verbrenner Benzin oder Diesel), die Regler nur für die gewählte Art. Die Listen der Einstellungen öffnen sich als Blatt von unten mit ✓ am gewählten Eintrag. Regler springen nicht mehr, wenn man die Seite über sie scrollt.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Karta km, změřené odděleně od odhadnutých:** nahoře a velce jen to, co změřily údaje z auta, *Od 02.12. (změřeno): ⚡ 58 km · ⛽ 0 km → 100 % na elektřinu*, s pruhem jen těchto km. Pod tím malým písmem: *Před údaji z auta (odhad): ⛽ 132 km*. Součet všech km (*190 km · 31 % na elektřinu*) je na vlastním řádku a už to není podíl zobrazený v *Náklady*.
- **Tento týden · Tento měsíc · Od začátku:** každý s km na elektřinu, km na benzín, % na elektřinu, spotřebovanými kWh a litry a jejich cenou (za průměrnou zaplacenou cenu); odhad před údaji zvlášť.
- **Jízdy:** datum, km, na elektřinu / na benzín / *smíšená*, kWh nebo L a cena, z km a jedoucího auta. Jízda, která ještě čeká na údaje baterie, to řekne. Skládaný graf po dnech (zeleně elektřina, oranžově benzín) je v *Náklady → Grafy*.
- **Stejné km:** kolik km je změřeno a kolik odhadnuto před údaji.
- **OpenStreetMap, když instance nefunguje:** každá chyba (502, 503, 504, 429, 500, vypršení času, odpověď bez dat) teď přejde na další instanci, počínaje tou, která odpověděla naposledy, s krátkým čekáním; log uvádí, která instance odpověděla a co řekla druhá. Přerušená odpověď se uchová hodinu.
- **Hledání:** *Vercelli* je nejprve město, ne střed jeho provincie; provincie nebo kraj vede na stejnojmenné hlavní město, pokud existuje; každý návrh říká, co je (*město*, *provincie*, *ulice*…).
- **Nastavení → Upozornění:** druh jako tlačítka (*Baterie · Benzín · Baterie + benzín*), jen druhy vhodné pro auto (elektromobil nemá co volit, spalovací auto benzín nebo naftu), posuvníky jen pro zvolený druh. Seznamy v Nastavení se otevírají jako list zdola s ✓ u zvolené položky. Posuvníky už neposkočí, když se přes ně posouvá stránka.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.1b1

Beta: charging and petrol stations everywhere in Europe without registering anywhere. Prompted by a user in Vercelli (Italy), whose map showed the petrol stations but no charging station. Checked with recorded OpenStreetMap answers and the simulator; to verify on real systems.

### English

- **OpenStreetMap as the base of the map, always on, no key:** the charging stations (operator, network, plugs Type 2 / CCS / CHAdeMO with their power, number of points, opening hours, *customers only*) and the petrol stations (brand, fuels, hours) of every country come from OpenStreetMap through Overpass. Where there is no price it says *Position from OpenStreetMap · price not available (in this country)*. *Suitable for my car* uses OpenStreetMap's plugs.
- **No station twice:** a station that a national source also has (40 m, same operator or network) is shown once, with the national price and state and OpenStreetMap's plugs where the other has none. A petrol station only OpenStreetMap knows is added without a price.
- **Overpass, politely:** one query per area (at most 25 km, both kinds at once), kept 7 days in squares of 0.1° in Home Assistant's storage for every phone, at most about 30 queries an hour; when an instance is busy (429, 504, an error page) the other one is tried, then what is kept. Credit: © OpenStreetMap contributors, ODbL.
- **Settings → What each country has:** for each country, petrol stations (price yes/no) and charging stations (position, price, status) with their sources and *no sign-up needed* where that is so. The keys are in *Optional: more details*.
- **Keys stay optional:** Germany without a Tankerkönig key shows OpenStreetMap's petrol stations without prices and a line to add the free key. A refused Open Charge Map key is said with a link to make a new one; the map is full anyway.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **OpenStreetMap come base della mappa, sempre attivo, senza chiave:** colonnine (gestore, rete, prese Type 2 / CCS / CHAdeMO con la loro potenza, numero di punti, orari, *solo per clienti*) e distributori (marchio, carburanti, orari) di ogni paese arrivano da OpenStreetMap tramite Overpass. Dove non c'è un prezzo si legge *Posizione da OpenStreetMap · prezzo non disponibile (in questo paese)*. *Compatibili con la mia auto* usa le prese di OpenStreetMap.
- **Nessun doppione:** una colonnina che ha anche una fonte nazionale (40 m, stesso gestore o rete) compare una volta sola, con prezzo e stato della fonte nazionale e le prese di OpenStreetMap dove l'altra non le ha. Un distributore che conosce solo OpenStreetMap si aggiunge senza prezzo.
- **Overpass, con rispetto:** una richiesta per zona (al massimo 25 km, colonnine e distributori insieme), conservata 7 giorni in quadrati di 0,1° nella memoria di Home Assistant per tutti i telefoni, al massimo circa 30 richieste l'ora; se un'istanza è occupata (429, 504, una pagina d'errore) si prova l'altra, poi quanto conservato. Attribuzione: © OpenStreetMap contributors, ODbL.
- **Impostazioni → Cosa c'è in ogni paese:** per ogni paese distributori (prezzo sì/no) e colonnine (posizione, prezzo, stato) con le loro fonti e *nessuna registrazione necessaria* dove vale. Le chiavi sono in *Facoltativo: più dettagli*.
- **Le chiavi restano facoltative:** la Germania senza chiave Tankerkönig mostra i distributori di OpenStreetMap senza prezzo e una riga per aggiungere la chiave gratuita. Una chiave Open Charge Map rifiutata è segnalata con il link per crearne una nuova; la mappa è piena lo stesso.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **OpenStreetMap als Grundlage der Karte, immer an, ohne Schlüssel:** Ladesäulen (Betreiber, Netz, Stecker Typ 2 / CCS / CHAdeMO mit Leistung, Zahl der Punkte, Öffnungszeiten, *nur für Kunden*) und Tankstellen (Marke, Kraftstoffe, Zeiten) jedes Landes kommen von OpenStreetMap über Overpass. Ohne Preis steht dort *Position von OpenStreetMap · Preis (in diesem Land) nicht verfügbar*. *Passend für mein Auto* nutzt die Stecker von OpenStreetMap.
- **Nichts doppelt:** eine Ladesäule, die auch eine nationale Quelle hat (40 m, gleicher Betreiber oder gleiches Netz), erscheint einmal, mit Preis und Status der nationalen Quelle und den Steckern von OpenStreetMap, wo die andere keine hat. Eine Tankstelle, die nur OpenStreetMap kennt, kommt ohne Preis dazu.
- **Overpass, rücksichtsvoll:** eine Anfrage je Gegend (höchstens 25 km, beide Arten zugleich), 7 Tage in Quadraten von 0,1° im Speicher von Home Assistant für alle Handys, höchstens etwa 30 Anfragen pro Stunde; ist eine Instanz ausgelastet (429, 504, eine Fehlerseite), wird die andere versucht, dann das Gespeicherte. Quellenangabe: © OpenStreetMap contributors, ODbL.
- **Einstellungen → Was es in jedem Land gibt:** je Land Tankstellen (Preis ja/nein) und Ladesäulen (Position, Preis, Status) mit ihren Quellen und *keine Registrierung nötig*, wo das gilt. Die Schlüssel stehen unter *Freiwillig: mehr Details*.
- **Schlüssel bleiben freiwillig:** Deutschland ohne Tankerkönig-Schlüssel zeigt die Tankstellen von OpenStreetMap ohne Preis und eine Zeile, um den kostenlosen Schlüssel hinzuzufügen. Ein abgelehnter Open-Charge-Map-Schlüssel wird mit einem Link für einen neuen gemeldet; die Karte ist trotzdem voll.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **OpenStreetMap jako základ mapy, vždy zapnutý, bez klíče:** nabíječky (provozovatel, síť, konektory Type 2 / CCS / CHAdeMO s výkonem, počet bodů, otevírací doba, *jen pro zákazníky*) a čerpací stanice (značka, paliva, doba) každé země přicházejí z OpenStreetMap přes Overpass. Kde není cena, píše se *Poloha z OpenStreetMap · cena (v této zemi) není k dispozici*. *Vhodné pro moje auto* používá konektory z OpenStreetMap.
- **Nic dvakrát:** nabíječka, kterou má i národní zdroj (40 m, stejný provozovatel nebo síť), se zobrazí jednou, s cenou a stavem národního zdroje a konektory z OpenStreetMap, kde druhý žádné nemá. Čerpací stanice, kterou zná jen OpenStreetMap, se přidá bez ceny.
- **Overpass, ohleduplně:** jeden dotaz na oblast (nejvýše 25 km, oba druhy najednou), uložený 7 dní ve čtvercích 0,1° v úložišti Home Assistant pro všechny telefony, nejvýše asi 30 dotazů za hodinu; když je instance přetížená (429, 504, chybová stránka), zkusí se druhá, pak uložená data. Uvedení zdroje: © OpenStreetMap contributors, ODbL.
- **Nastavení → Co je v které zemi:** pro každou zemi čerpací stanice (cena ano/ne) a nabíječky (poloha, cena, stav) s jejich zdroji a *bez registrace*, kde to platí. Klíče jsou v *Volitelné: více podrobností*.
- **Klíče zůstávají volitelné:** Německo bez klíče Tankerkönig ukazuje čerpací stanice z OpenStreetMap bez cen a řádek pro přidání bezplatného klíče. Odmítnutý klíč Open Charge Map se oznámí s odkazem na vytvoření nového; mapa je i tak plná.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.0

The stable release of everything tried in the betas and release candidates 0.5.0b1 – 0.5.0rc9. Updating from 0.4.0 or from a release candidate: restart Home Assistant afterwards; your data stays.

### English

- **Prices across Europe:** chargers and fuel by country, each with its source and time: Germany (MobiData BW, Tankerkönig with your free key or Home Assistant's integration, the Bundesnetzagentur's Ladesäulenregister), Italy (MIMIT), France, Spain, mainland Portugal, the Netherlands (NDW) and Finland (Digitraffic); Open Charge Map with your key where there is no national source. Each source can be switched off.
- **Search on the map** (Photon, OpenStreetMap data): a place or address, with chargers and petrol stations around it, *Take me there*, favourites and last destinations on that phone. A bigger map with one row of filters, kept per phone.
- **Charge points by code:** a station's points in **⚡ DC fast** and **🔌 AC**, with the code on the sticker (*CS0002 · 01*), plug, power and what your car takes, state, price and the time to 80 %. The same point in every source and in your receipts is one point.
- **The station's QR:** scanned with the camera inside the app or read from a photo (or pasted as a link); **⚡ Start and pay** opens the operator's page in the browser you choose. Fake stickers: only https, the domain always shown, warnings for unknown links. For QR codes of the m8mit platform, the point's plug, power, state and price per kWh come from the QR's own page (only the point's ID is sent).
- **PDF receipts** read by your AI Task and never kept, with the charge point's ID; recognised charges by themselves, to confirm, never with a made-up cost.
- **Three modes:** *Only the spending*, *Compare with my old car* or *Compare with a reference car*.
- **Measured electric and petrol km** (plug-in hybrids with battery and tank levels): each km split by what went down, recounted from the whole history Home Assistant recorded when the rules change (button in *Settings → Advanced*). *Climate while parked* and *Standby losses* apart, with limits; a tank drop counts from 3 % once confirmed; the petrol estimated before the first readings shown apart from what was measured after.
- **Charging cards** with an *Active* switch: the map, the calculations and the notices use only the active ones, with their blocking fees.
- **Cheap refuel alert** (*Settings → Alerts*, off by default): when the battery or the tank goes below your threshold, one notice with the cheapest place near the car, the real price for your car, *Take me there* and *Start and pay*. Never while charging, at most every 3 hours.
- **New bottom bar:** Car · Costs · ＋ · Map · Log; the app opens on the *Car* tab; *Settings* behind the gear.
- **Receipts when the AI is busy** (e.g. Gemini 503/429): tried again by itself, then a plain message with *Try again*; an optional backup AI Task.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **Prezzi in Europa:** colonnine e carburanti per paese, ognuno con fonte e ora: Germania (MobiData BW, Tankerkönig con la tua chiave gratuita o l'integrazione di Home Assistant, Ladesäulenregister della Bundesnetzagentur), Italia (MIMIT), Francia, Spagna, Portogallo continentale, Paesi Bassi (NDW) e Finlandia (Digitraffic); Open Charge Map con la tua chiave dove non c'è una fonte nazionale. Ogni fonte si può spegnere.
- **Ricerca sulla mappa** (Photon, dati OpenStreetMap): un luogo o un indirizzo, con colonnine e distributori intorno, *Portami qui*, preferiti e ultime destinazioni su quel telefono. Mappa più grande con una sola riga di filtri, salvati per telefono.
- **Punti di ricarica per codice:** i punti di una colonnina in **⚡ DC veloce** e **🔌 AC**, con il codice dell'adesivo (*CS0002 · 01*), presa, potenza e quanta ne prende la tua auto, stato, prezzo e tempo fino all'80 %. Lo stesso punto in tutte le fonti e nelle tue ricevute è un punto solo.
- **Il QR della colonnina:** scansionato con la fotocamera nell'app o letto da una foto (o incollato come link); **⚡ Avvia e paga** apre la pagina del gestore nel browser che scegli. Adesivi falsi: solo https, dominio sempre visibile, avvisi per i link sconosciuti. Per i QR della piattaforma m8mit presa, potenza, stato e prezzo al kWh arrivano dalla pagina del QR (si invia solo l'ID del punto).
- **Ricevute PDF** lette dal tuo AI Task e mai conservate, con l'ID del punto di ricarica; ricariche riconosciute da sole, da confermare, mai con un costo inventato.
- **Tre modalità:** *Solo le spese*, *Confronto con la mia auto vecchia* o *Confronto con un'auto di riferimento*.
- **Km elettrici e a benzina misurati** (ibride plug-in con livello di batteria e serbatoio): ogni km diviso in base a cosa è sceso, ricalcolato da tutto lo storico registrato da Home Assistant quando cambiano le regole (pulsante in *Impostazioni → Avanzate*). *Clima da fermo* e *Perdite da fermo* separati, con dei limiti; un calo del serbatoio conta da 3 % e solo se confermato; la benzina stimata prima delle prime letture separata da quella misurata dopo.
- **Tessere di ricarica** con l'interruttore *Attiva*: mappa, calcoli e notifiche usano solo quelle attive, con le loro penali.
- **Avviso rifornimento conveniente** (*Impostazioni → Avvisi*, spento di default): quando la batteria o il serbatoio scende sotto la tua soglia, una notifica con il posto più conveniente vicino all'auto, il prezzo reale per la tua auto, *Portami qui* e *Avvia e paga*. Mai durante la ricarica, al massimo ogni 3 ore.
- **Nuova barra in basso:** Auto · Spese · ＋ · Mappa · Registro; l'app si apre su *Auto*; *Impostazioni* dietro l'ingranaggio.
- **Scontrini quando l'AI è occupata** (ad esempio Gemini 503/429): nuovo tentativo da solo, poi un messaggio chiaro con *Riprova*; un AI Task di riserva facoltativo.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Preise in Europa:** Ladesäulen und Kraftstoffe nach Land, jeweils mit Quelle und Uhrzeit: Deutschland (MobiData BW, Tankerkönig mit deinem kostenlosen Schlüssel oder der Home-Assistant-Integration, Ladesäulenregister der Bundesnetzagentur), Italien (MIMIT), Frankreich, Spanien, Festland-Portugal, Niederlande (NDW) und Finnland (Digitraffic); Open Charge Map mit deinem Schlüssel, wo es keine nationale Quelle gibt. Jede Quelle ist abschaltbar.
- **Suche auf der Karte** (Photon, OpenStreetMap-Daten): ein Ort oder eine Adresse mit Ladesäulen und Tankstellen drumherum, *Hinführen*, Favoriten und letzte Ziele auf diesem Handy. Größere Karte mit einer Filterzeile, pro Handy gespeichert.
- **Ladepunkte nach Code:** die Punkte einer Säule in **⚡ DC schnell** und **🔌 AC**, mit dem Code vom Aufkleber (*CS0002 · 01*), Stecker, Leistung und was dein Auto davon nimmt, Status, Preis und Zeit bis 80 %. Derselbe Punkt in allen Quellen und deinen Belegen ist ein Punkt.
- **Der QR-Code der Ladesäule:** mit der Kamera in der App gescannt oder aus einem Foto gelesen (oder als Link eingefügt); **⚡ Starten und bezahlen** öffnet die Seite des Betreibers im Browser deiner Wahl. Gefälschte Aufkleber: nur https, Domain immer sichtbar, Warnungen bei unbekannten Links. Bei QR-Codes der Plattform m8mit kommen Stecker, Leistung, Status und Preis pro kWh von der Seite des QR-Codes (gesendet wird nur die ID des Punkts).
- **PDF-Belege** von deinem AI Task gelesen und nie gespeichert, mit der ID des Ladepunkts; Ladungen von selbst erkannt, zu bestätigen, nie mit erfundenen Kosten.
- **Drei Modi:** *Nur die Ausgaben*, *Mit meinem alten Auto vergleichen* oder *Mit einem Referenzauto vergleichen*.
- **Gemessene Elektro- und Benzin-km** (Plug-in-Hybride mit Akku- und Tankstand): jeder km danach geteilt, was gesunken ist, aus dem ganzen von Home Assistant aufgezeichneten Verlauf neu berechnet, wenn sich die Regeln ändern (Schaltfläche unter *Einstellungen → Erweitert*). *Klima im Stand* und *Verluste im Stand* getrennt, mit Grenzen; ein Tankverlust zählt ab 3 % und erst bestätigt; das vor den ersten Ablesungen geschätzte Benzin getrennt vom danach gemessenen.
- **Ladekarten** mit dem Schalter *Aktiv*: Karte, Berechnungen und Hinweise nutzen nur die aktiven, mit ihren Blockiergebühren.
- **Hinweis auf günstiges Tanken/Laden** (*Einstellungen → Hinweise*, standardmäßig aus): fällt Akku oder Tank unter deine Schwelle, eine Benachrichtigung mit dem günstigsten Ort nahe am Auto, dem echten Preis für dein Auto, *Hinführen* und *Starten und bezahlen*. Nie während des Ladens, höchstens alle 3 Stunden.
- **Neue untere Leiste:** Auto · Kosten · ＋ · Karte · Protokoll; die App öffnet auf *Auto*; *Einstellungen* hinter dem Zahnrad.
- **Belege, wenn die KI ausgelastet ist** (z. B. Gemini 503/429): automatisch neuer Versuch, dann eine klare Meldung mit *Erneut versuchen*; ein optionaler Ersatz-AI-Task.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Ceny po Evropě:** nabíječky a paliva podle země, každé se zdrojem a časem: Německo (MobiData BW, Tankerkönig s tvým bezplatným klíčem nebo integrací Home Assistant, Ladesäulenregister Bundesnetzagentur), Itálie (MIMIT), Francie, Španělsko, pevninské Portugalsko, Nizozemsko (NDW) a Finsko (Digitraffic); Open Charge Map s tvým klíčem tam, kde není národní zdroj. Každý zdroj lze vypnout.
- **Hledání na mapě** (Photon, data OpenStreetMap): místo nebo adresa s nabíječkami a čerpacími stanicemi okolo, *Navést*, oblíbené a poslední cíle v tom telefonu. Větší mapa s jedním řádkem filtrů, uložených pro každý telefon.
- **Nabíjecí body podle kódu:** body stanice v **⚡ DC rychlé** a **🔌 AC**, s kódem z nálepky (*CS0002 · 01*), konektorem, výkonem a kolik z něj auto vezme, stavem, cenou a časem do 80 %. Stejný bod ve všech zdrojích a v tvých účtenkách je jeden bod.
- **QR kód stanice:** naskenovaný kamerou v aplikaci nebo přečtený z fotky (nebo vložený jako odkaz); **⚡ Spustit a zaplatit** otevře stránku provozovatele ve zvoleném prohlížeči. Falešné nálepky: jen https, doména vždy vidět, varování u neznámých odkazů. U QR kódů platformy m8mit přicházejí konektor, výkon, stav a cena za kWh ze stránky QR kódu (posílá se jen ID bodu).
- **PDF účtenky** čte tvůj AI Task a nikdy je neukládá, včetně ID nabíjecího bodu; nabíjení rozpoznaná sama, k potvrzení, nikdy s vymyšlenou cenou.
- **Tři režimy:** *Jen výdaje*, *Srovnání s mým starým autem* nebo *Srovnání s referenčním autem*.
- **Měřené elektrické a benzínové km** (plug-in hybridy se stavem baterie a nádrže): každý km rozdělen podle toho, co ubylo, přepočítán z celé historie zaznamenané Home Assistantem, když se pravidla změní (tlačítko v *Nastavení → Pokročilé*). *Klima při stání* a *Ztráty při stání* zvlášť, s limity; úbytek nádrže se počítá od 3 % a až po potvrzení; benzín odhadnutý před prvními odečty zvlášť od naměřeného potom.
- **Nabíjecí karty** s přepínačem *Aktivní*: mapa, výpočty a upozornění používají jen aktivní, s jejich blokovacími poplatky.
- **Upozornění na výhodné tankování/nabíjení** (*Nastavení → Upozornění*, ve výchozím stavu vypnuto): když baterie nebo nádrž klesne pod tvůj práh, jedno oznámení s nejvýhodnějším místem u auta, skutečnou cenou pro tvé auto, *Navést* a *Spustit a zaplatit*. Nikdy během nabíjení, nejvýše jednou za 3 hodiny.
- **Nová spodní lišta:** Auto · Náklady · ＋ · Mapa · Deník; aplikace se otevře na *Auto*; *Nastavení* za ozubeným kolem.
- **Účtenky, když je AI vytížená** (např. Gemini 503/429): sama to zkusí znovu, pak jasná zpráva se *Zkusit znovu*; volitelný záložní AI Task.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.0rc9

Last release candidate before the stable 0.5.0. The charger's price is asked again until it is read, the petrol before the readings is shown apart, the month counts the km before the readings, and a new notice, off unless turned on, says where to refuel or charge cheaply near the car.

### English

- **Charger price:** a price that was not read is no longer kept for a day. After the update it is asked at once, then every 5 minutes when the point's card is opened. The requests look like the operator's own page (its address as origin, the redirect from www.m8mit.de followed), and each one goes to the debug log with its address, HTTP status and the beginning of the answer.
- **Update charge point data now:** a new button in *Settings → Advanced* asks every saved QR point again, its state and its price.
- **Petrol:** the tank's 1 % up and down after the readings is no longer litres. The card says what is estimated for the km before the readings and what was measured after, e.g. *4.5 L estimated (on-board computer) before 02/12 · 0 L measured after*.
- **Electric-only month:** the km before the readings that fall in this month are counted too, so *This month only electric* is no longer shown when petrol was used.
- **Cheap refuel alert** (*Settings → Alerts*, off by default): when the battery or the tank goes below your threshold, one notice with the cheapest place within the radius from the car (1–10 km). For electricity, the real price for this car (AC and DC, with your cards and blocking fees) and home when it costs less; for petrol or diesel, the price now. Buttons *Take me there*, *Open in Car Costs* and *Start and pay* when the point has a saved QR. Never while charging, at most once every 3 hours, again only 10 points lower or 5 km away, quiet hours 22–7. The position comes from MySkoda after the car is opened or locked, so the notice comes when parked.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **Prezzo colonnina:** un prezzo non letto non resta più così per un giorno. Dopo l'aggiornamento viene chiesto subito, poi ogni 5 minuti quando si apre la scheda del punto. Le richieste sono come quelle della pagina del gestore (il suo indirizzo come origine, il reindirizzamento da www.m8mit.de seguito) e ognuna va nel log di debug con indirizzo, stato HTTP e inizio della risposta.
- **Aggiorna dati colonnine adesso:** un nuovo pulsante in *Impostazioni → Avanzate* chiede di nuovo stato e prezzo di tutti i punti dei QR salvati.
- **Benzina:** l'1 % su e giù del serbatoio dopo le letture non sono più litri. La scheda dice quanto è stimato per i km prima delle letture e quanto è misurato dopo, ad esempio *4,5 L stimati (computer di bordo) prima del 02/12 · 0 L misurati dopo*.
- **Mese solo elettrico:** i km prima delle letture che cadono in questo mese vengono contati, quindi *Questo mese solo in elettrico* non compare più se è stata usata benzina.
- **Avviso rifornimento conveniente** (*Impostazioni → Avvisi*, spento di default): quando la batteria o il serbatoio scende sotto la tua soglia, una sola notifica con il posto più conveniente entro il raggio dall'auto (1–10 km). Per la corrente il prezzo reale per questa auto (AC e DC, con le tue tessere e le penali) e casa se costa meno; per benzina o diesel il prezzo di adesso. Pulsanti *Portami qui*, *Apri in Car Costs* e *Avvia e paga* se il punto ha un QR salvato. Mai durante la ricarica, al massimo una ogni 3 ore, di nuovo solo 10 punti più in basso o a 5 km, ore di silenzio 22–7. La posizione arriva da MySkoda dopo l'apertura o la chiusura dell'auto, quindi l'avviso arriva da fermi.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Ladesäulenpreis:** ein nicht gelesener Preis bleibt nicht mehr einen Tag so. Nach dem Update wird er sofort abgefragt, dann alle 5 Minuten, wenn die Karte des Ladepunkts geöffnet wird. Die Anfragen sehen aus wie die der Betreiberseite (ihre Adresse als Herkunft, die Weiterleitung von www.m8mit.de wird gefolgt), und jede geht mit Adresse, HTTP-Status und Anfang der Antwort ins Debug-Protokoll.
- **Ladepunktdaten jetzt aktualisieren:** eine neue Schaltfläche unter *Einstellungen → Erweitert* fragt Status und Preis aller gespeicherten QR-Punkte neu ab.
- **Benzin:** 1 % auf und ab im Tank nach den Ablesungen sind keine Liter mehr. Die Karte zeigt, was für die km vor den Ablesungen geschätzt und was danach gemessen wurde, z. B. *4,5 L geschätzt (Bordcomputer) vor dem 02.12. · 0 L danach gemessen*.
- **Monat nur elektrisch:** die km vor den Ablesungen, die in diesen Monat fallen, werden mitgezählt; *Diesen Monat nur elektrisch* erscheint nicht mehr, wenn Benzin verbraucht wurde.
- **Hinweis auf günstiges Tanken/Laden** (*Einstellungen → Hinweise*, standardmäßig aus): fällt Akku oder Tank unter deine Schwelle, eine einzige Benachrichtigung mit dem günstigsten Ort im Umkreis vom Auto (1–10 km). Für Strom der echte Preis für dieses Auto (AC und DC, mit deinen Ladekarten und Blockiergebühren) und zu Hause, wenn es günstiger ist; für Benzin oder Diesel der aktuelle Preis. Schaltflächen *Hinführen*, *In Car Costs öffnen* und *Starten und bezahlen*, wenn der Punkt einen gespeicherten QR hat. Nie während des Ladens, höchstens alle 3 Stunden, erneut erst 10 Punkte tiefer oder 5 km weiter, Ruhezeiten 22–7. Die Position kommt von MySkoda nach dem Öffnen oder Schließen des Autos, der Hinweis kommt also im Stand.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Cena nabíječky:** nenačtená cena už nezůstává takto celý den. Po aktualizaci se zjistí hned, pak každých 5 minut, když se otevře karta bodu. Požadavky vypadají jako ze stránky provozovatele (jeho adresa jako původ, přesměrování z www.m8mit.de se následuje) a každý jde do ladicího logu s adresou, stavem HTTP a začátkem odpovědi.
- **Aktualizovat data nabíječek teď:** nové tlačítko v *Nastavení → Pokročilé* znovu zjistí stav a cenu všech uložených QR bodů.
- **Benzín:** 1 % nahoru a dolů v nádrži po odečtech už nejsou litry. Karta uvádí, co je odhadnuto pro km před odečty a co naměřeno po nich, např. *4,5 L odhadnuto (palubní počítač) před 02.12. · 0 L naměřeno po*.
- **Měsíc jen na elektřinu:** km před odečty, které připadají na tento měsíc, se započítají; *Tento měsíc jen na elektřinu* se už nezobrazí, když se jelo na benzín.
- **Upozornění na výhodné tankování/nabíjení** (*Nastavení → Upozornění*, ve výchozím stavu vypnuto): když baterie nebo nádrž klesne pod tvůj práh, jedno oznámení s nejvýhodnějším místem v okruhu od auta (1–10 km). Pro elektřinu skutečná cena pro toto auto (AC i DC, s tvými kartami a blokovacími poplatky) a domov, když je levnější; pro benzín nebo naftu aktuální cena. Tlačítka *Navést*, *Otevřít v Car Costs* a *Spustit a zaplatit*, když má bod uložený QR. Nikdy během nabíjení, nejvýše jednou za 3 hodiny, znovu až o 10 bodů níž nebo o 5 km dál, tiché hodiny 22–7. Poloha přichází z MySkoda po otevření nebo zamčení auta, takže upozornění přijde při stání.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.0rc8

Release candidate: the price of the charging point is read from the platform's own answer, and the measured km, petrol and standby losses are counted again from the whole history Home Assistant recorded, with the rules of rc7. The tests use the platform's recorded answers (AC 0.35 €/kWh, DC 0.49 €/kWh).

### English

- **Charge point price:** the platform answered *Service temporarily unavailable* to our request, so the price was never read and the sheet said *charger price not read*. The request now has the platform's own shape.
- **Measured km again:** the numbers of rc5 were kept although the rules changed. The first start of this version rebuilds them from the recorder's history (from the first reading it has, and says *measured from* that day). *Advanced → Recalculate from history* does it on demand.
- **Standby losses per day:** at most 1.5 kWh a day of standby, plus the climate at 5 kW while parked; what is over the day's cap was driving.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **Prezzo della colonnina:** la piattaforma rispondeva *Service temporarily unavailable* alla nostra richiesta, quindi il prezzo non veniva letto e la scheda diceva *prezzo colonnina non letto*. Ora la richiesta ha la forma della piattaforma.
- **Km misurati di nuovo:** i numeri della rc5 erano rimasti anche se le regole erano cambiate. Al primo avvio di questa versione vengono ricalcolati dallo storico registrato da Home Assistant (dalla prima lettura che ha, e la scheda dice *misurato dal* quel giorno). *Avanzate → Ricalcola dallo storico* lo fa quando vuoi.
- **Perdite da fermo al giorno:** al massimo 1,5 kWh al giorno di standby, più il clima a 5 kW da fermo; quello che supera il tetto del giorno era guida.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Ladesäulenpreis:** Die Plattform antwortete auf unsere Anfrage mit *Service temporarily unavailable*, der Preis wurde also nie gelesen und dort stand *Ladesäulenpreis nicht gelesen*. Die Anfrage hat jetzt die Form der Plattform.
- **Gemessene km neu:** Die Werte von rc5 blieben erhalten, obwohl sich die Regeln geändert hatten. Beim ersten Start dieser Version werden sie aus dem Verlauf neu berechnet, den Home Assistant aufgezeichnet hat (ab der ersten Ablesung, mit *gemessen ab* dem Tag). *Erweitert → Aus dem Verlauf neu berechnen* macht es auf Wunsch.
- **Verluste im Stand pro Tag:** höchstens 1,5 kWh am Tag Standby, dazu Klima mit 5 kW im Stand; was über die Tagesgrenze geht, war Fahrt.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Cena nabíječky:** platforma na náš dotaz odpovídala *Service temporarily unavailable*, cena se tedy nikdy nenačetla a v kartě stálo *cena nabíječky nenačtena*. Dotaz má nyní tvar platformy.
- **Měřené km znovu:** hodnoty z rc5 zůstaly, i když se pravidla změnila. Při prvním spuštění této verze se přepočítají z historie, kterou zaznamenal Home Assistant (od první odečtené hodnoty, a karta říká *měřeno od* ten den). *Pokročilé → Přepočítat z historie* to udělá na přání.
- **Ztráty při stání za den:** nejvýše 1,5 kWh za den stání, plus klimatizace 5 kW při stání; co přesáhne denní limit, bylo jízdou.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.0rc7

Release candidate: the new bottom bar (from rc6), the corrected measurement of the electric and petrol km, and Open Charge Map with an invalid key. Checked with the simulator and the tests; the car readings and the charge points are still to verify on the real system.

### English

- **Bottom bar:** Car · Costs · ＋ · Map · Log, with one set of icons and a word under each. *Charts* are the second tab of *Costs*, *Settings* is the gear in the header (on a computer: the side bar). The ＋ opens *Refuel · Charge · Receipt photo · Receipt PDF*.
- **Electric km, driving or standing:** a battery drop with the km unchanged is held for two hours. If the km arrive in that time (the car reports them late), the drop was driving; otherwise it is standing: *Climate while parked* and *Standby losses* are shown apart, each only from 0.5 kWh, with a limit of 1.5 kWh a day plus 5 kW of climate.
- **One electric consumption:** kWh of driving divided by the electric km. Below 30 km, or out of 12–60 kWh/100 km, the app says *not enough data yet* instead of a number.
- **Petrol:** a tank drop counts only from 3 % and once the next reading confirms it. The sensor's 1–2 % of noise is no longer litres.
- **Open Charge Map:** spaces around the key are ignored; an empty key sends no request. A key that the service refuses is written in the log once, and the source stays off until the restart, with *invalid OCM key* in the settings.
- **Charge point prices:** when the price cannot be read it says *charger price not read* (not *not published*); the reason goes to the debug log once.
- **Marketplace update:** after updating, restart Home Assistant.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **Barra in basso:** Auto · Spese · ＋ · Mappa · Registro, con un solo set di icone e una parola sotto ognuna. *Grafici* sono la seconda scheda di *Spese*, *Impostazioni* è l'ingranaggio in alto (su computer: la barra laterale). Il ＋ apre *Rifornimento · Ricarica · Foto scontrino · Ricevuta PDF*.
- **Km elettrici, guida o fermo:** un calo di batteria con i km invariati resta in sospeso per due ore. Se i km arrivano in quel tempo (l'auto li segnala in ritardo) il calo era guida; altrimenti è fermo: *Clima da fermo* e *Perdite da fermo* sono separati, ognuno solo da 0,5 kWh, con un limite di 1,5 kWh al giorno più 5 kW di clima.
- **Un solo consumo elettrico:** kWh di guida diviso per i km elettrici. Sotto 30 km, o fuori da 12–60 kWh/100 km, l'app dice *dati ancora pochi* invece di un numero.
- **Benzina:** un calo del serbatoio conta solo da 3 % e quando la lettura successiva lo conferma. L'1–2 % di rumore del sensore non sono più litri.
- **Open Charge Map:** gli spazi attorno alla chiave vengono ignorati; con la chiave vuota non parte nessuna richiesta. Una chiave rifiutata dal servizio è scritta nel log una volta sola, e la fonte resta spenta fino al riavvio, con *chiave OCM non valida* nelle impostazioni.
- **Prezzi dei punti di ricarica:** se il prezzo non si legge scrive *prezzo colonnina non letto* (non *non pubblicato*); il motivo va nel log di debug una volta sola.
- **Aggiornamento dal Marketplace:** dopo l'aggiornamento serve un riavvio di Home Assistant.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Untere Leiste:** Auto · Kosten · ＋ · Karte · Protokoll, mit einem Satz Symbole und einem Wort darunter. *Diagramme* sind der zweite Reiter von *Kosten*, *Einstellungen* ist das Zahnrad oben (am Computer: die Seitenleiste). Das ＋ öffnet *Tanken · Laden · Belegfoto · Beleg-PDF*.
- **Elektro-km, Fahren oder Stand:** ein Akkuverlust bei gleichen km wird zwei Stunden zurückgehalten. Kommen die km in dieser Zeit (das Auto meldet sie verspätet), war es Fahren; sonst Stand: *Klima im Stand* und *Verluste im Stand* getrennt, jeweils erst ab 0,5 kWh, mit Grenze 1,5 kWh pro Tag plus 5 kW Klima.
- **Ein Stromverbrauch:** kWh der Fahrt geteilt durch die Elektro-km. Unter 30 km oder außerhalb 12–60 kWh/100 km zeigt die App *noch zu wenige Daten* statt einer Zahl.
- **Benzin:** ein Tankverlust zählt erst ab 3 % und wenn die nächste Ablesung ihn bestätigt. 1–2 % Sensorrauschen sind keine Liter mehr.
- **Open Charge Map:** Leerzeichen um den Schlüssel werden ignoriert; ohne Schlüssel wird nichts angefragt. Ein vom Dienst abgelehnter Schlüssel wird einmal im Protokoll vermerkt, die Quelle bleibt bis zum Neustart aus, mit *OCM-Schlüssel ungültig* in den Einstellungen.
- **Preise der Ladepunkte:** ist der Preis nicht lesbar, steht dort *Ladesäulenpreis nicht gelesen*; der Grund geht einmal ins Debug-Protokoll.
- **Update aus dem Marketplace:** danach Home Assistant neu starten.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Spodní lišta:** Auto · Náklady · ＋ · Mapa · Deník, jedna sada ikon a jedno slovo pod každou. *Grafy* jsou druhá záložka *Nákladů*, *Nastavení* je ozubené kolo v záhlaví (na počítači: postranní panel). ＋ otevře *Tankování · Nabíjení · Foto účtenky · PDF účtenky*.
- **Elektrické km, jízda nebo stání:** úbytek baterie při stejných km se drží dvě hodiny. Přijdou-li km v této době (auto je hlásí pozdě), šlo o jízdu; jinak o stání: *Klima při stání* a *Ztráty při stání* jsou odděleně, každé až od 0,5 kWh, s limitem 1,5 kWh za den plus 5 kW klimatizace.
- **Jedna spotřeba elektřiny:** kWh jízdy dělené elektrickými km. Pod 30 km nebo mimo 12–60 kWh/100 km aplikace místo čísla píše *zatím málo dat*.
- **Benzín:** úbytek nádrže se počítá až od 3 % a když ji potvrdí další odečet. 1–2 % šumu čidla už nejsou litry.
- **Open Charge Map:** mezery kolem klíče se ignorují; bez klíče se nic nedotazuje. Klíč, který služba odmítne, se zapíše do logu jednou a zdroj zůstane vypnutý do restartu, v nastavení s *neplatný klíč OCM*.
- **Ceny nabíjecích bodů:** když se cena nedá načíst, píše se *cena nabíječky nenačtena*; důvod jde jednou do ladicího logu.
- **Aktualizace z Marketplace:** po aktualizaci restartujte Home Assistant.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.0rc5

Release candidate: plug, power, price and state of a point from its QR's own page, and *Start and pay* at the point the car is plugged in.

### English

- **The point's data from its QR's page:** for the QR codes you scanned of operators on the m8mit / has·to·be platform, Home Assistant asks the same public API the operator's page uses: the plug (CCS, Type 2), the power, AC or DC, the price per kWh and the state since when. Only for those QR codes, only when you act (the scan, opening the station, before *Start and pay*), at most once every 5 minutes for a pillar (the prices once a day); only the point's ID is sent. The page does not answer or answers otherwise: nothing is said, what was kept is used. *Settings → QR codes of charging stations → Point data from the QR's page* turns it off.
- **At the scan:** the plug, power, address and price are kept on the right point, so the plug question is not asked where the page says it.
- **The station's sheet:** *🟢 free since 11:40*, *🔵 charging*, *🔴 in use*, *⚫ out of order*, with the time it was asked.
- **AC against DC:** *AC 0.35 €/kWh · DC 0.49 €/kWh – with AC you save 29 % (your car takes up to 11 kW)*, and the time to 80 % with each.
- **The right point:** *Start and pay* at a free point while the car is plugged in and another point of the pillar has a car just plugged in: *Your car seems to be plugged in at point CS0002 · 1 (CCS). Open that one?*
- The QR codes saved before get their point's plug and price once after the update.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **I dati del punto dalla pagina del suo QR:** per i QR che hai scansionato di operatori sulla piattaforma m8mit / has·to·be, Home Assistant chiede la stessa API pubblica che usa la pagina dell'operatore: la presa (CCS, Type 2), la potenza, AC o DC, il prezzo al kWh e lo stato da quando. Solo per quei QR, solo quando fai qualcosa (la scansione, l'apertura della colonnina, prima di *Avvia e paga*), al massimo una volta ogni 5 minuti per colonnina (i prezzi una volta al giorno); viene inviato solo l'ID del punto. Se la pagina non risponde o risponde in un altro modo: nessun errore, si usa quello che era salvato. Si spegne in *Impostazioni → QR delle colonnine → Dati del punto dalla pagina del QR*.
- **Alla scansione:** presa, potenza, indirizzo e prezzo restano sul punto giusto, quindi dove la pagina li dice la domanda sul tipo di presa non viene fatta.
- **La scheda della colonnina:** *🟢 libero dalle 11:40*, *🔵 in carica*, *🔴 occupato*, *⚫ fuori servizio*, con l'ora in cui è stato chiesto.
- **AC contro DC:** *AC 0,35 €/kWh · DC 0,49 €/kWh – in AC risparmi 29 % (per la tua auto max 11 kW)*, con il tempo fino all'80 % per ognuno.
- **Il punto giusto:** *Avvia e paga* su un punto libero mentre l'auto è collegata e un altro punto della colonnina ha un'auto appena collegata: *La tua auto sembra collegata al punto CS0002 · 1 (CCS). Aprire quello?*
- I QR già salvati ricevono tipo di presa e prezzo del loro punto una volta dopo l'aggiornamento.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Daten des Punkts von der Seite seines QR-Codes:** für gescannte QR-Codes von Betreibern auf der Plattform m8mit / has·to·be fragt Home Assistant dieselbe öffentliche API wie die Seite des Betreibers: Stecker, Leistung, AC/DC, Preis pro kWh und Status seit wann. Nur beim Scannen, beim Öffnen der Ladesäule und vor *Starten und bezahlen*, höchstens alle 5 Minuten pro Säule; gesendet wird nur die ID des Punkts. Antwortet die Seite nicht, bleibt das Gespeicherte. Abschaltbar unter *Einstellungen → QR-Codes der Ladesäulen*.
- **AC gegen DC** mit Preis und Zeit bis 80 %, und *Dein Auto scheint an Punkt CS0002 · 1 (CCS) angesteckt zu sein. Den öffnen?*, wenn ein freier Punkt gewählt wurde. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Údaje bodu ze stránky jeho QR kódu:** u naskenovaných QR kódů provozovatelů na platformě m8mit / has·to·be se Home Assistant ptá stejného veřejného API jako stránka provozovatele: konektor, výkon, AC/DC, cena za kWh a stav od kdy. Jen při skenování, otevření stanice a před *Spustit a zaplatit*, nejvýše každých 5 minut pro stojan; odesílá se jen ID bodu. Když stránka neodpoví, použije se uložené. Lze vypnout v *Nastavení → QR kódy nabíjecích stanic*.
- **AC proti DC** s cenou a časem do 80 %, a *Vaše auto se zdá být připojené k bodu CS0002 · 1 (CCS). Otevřít ten?*, když byl zvolen volný bod. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.0rc4

Release candidate: *Start and pay* in the browser you choose, and the plug of a point only from what is certain.

### English

- **Open payments with:** *Settings → QR codes of charging stations* has *Default browser · Chrome · Safari · Firefox · Edge*, kept on each phone, so the operator's page opens where your saved cards, Google Pay and logins are. On an iPhone Chrome opens with `googlechromes://`, Firefox with `firefox://open-url?url=`, Edge with `microsoft-edge-https://`; on Android Chrome (and Firefox, Edge) by an intent. If the browser chosen does not open within 1.5 s, the app says it once with a button for the normal link, and this phone then opens the normal link at once. The link is always the one saved from the QR (https only, the same checks).
- **Open in Maps with:** *Default · Apple Maps · Google Maps · Waze*, for *Take me there* and the car's position.
- **The plug of a point only from what is certain:** operators number their points as they like, so a QR's `*1` no longer means CCS. The plug comes from a source with the point's ID, from you, or from a charge there faster than your car charges with AC (for example 18 kW for a car taking 11 kW AC = DC). A point that only got its ID in order is *Plug type to confirm*.
- **Asked once after a scan:** *This point is: ⚡ CCS (DC) · 🔌 Type 2 (AC)*, the likely one chosen already; the answer is saved on the point.
- **⋯ on every point:** *Change plug type* (CCS / Type 2 / CHAdeMO) moves it to the right group, next to *Scan again* and *Remove QR*.
- **A charge that does not fit:** *You charged at 18 kW at a point marked AC: is it CCS?*
- Points saved before whose plug was only guessed are now *to confirm*.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **Apri i pagamenti con:** *Impostazioni → QR delle colonnine* ha *Browser predefinito · Chrome · Safari · Firefox · Edge*, salvato su ogni telefono, così la pagina dell'operatore si apre dove hai carte salvate, Google Pay e login. Su iPhone Chrome si apre con `googlechromes://`, Firefox con `firefox://open-url?url=`, Edge con `microsoft-edge-https://`; su Android Chrome (e Firefox, Edge) con un intent. Se il browser scelto non si apre entro 1,5 s, la app lo dice una volta con un pulsante per il link normale, e quel telefono da lì apre subito il link normale. Il link è sempre quello salvato dal QR (solo https, stessi controlli).
- **Apri in Mappe con:** *Predefinita · Apple Maps · Google Maps · Waze*, per *Portami qui* e la posizione dell'auto.
- **Il tipo di presa solo da dati certi:** i gestori numerano i punti come vogliono, quindi il `*1` di un QR non vuol più dire CCS. La presa viene da una fonte con l'ID del punto, da te, o da una ricarica lì più veloce di quanto l'auto carica in AC (es. 18 kW con un'auto che in AC prende 11 kW = DC). Un punto che ha avuto il suo ID solo in ordine è *Tipo presa da confermare*.
- **Chiesto una volta dopo la scansione:** *Questo punto è: ⚡ CCS (DC) · 🔌 Type 2 (AC)*, con la proposta già scelta; la risposta resta sul punto.
- **⋯ su ogni punto:** *Cambia tipo presa* (CCS / Type 2 / CHAdeMO) lo sposta nel gruppo giusto, accanto a *Scansiona di nuovo* e *Rimuovi QR*.
- **Una ricarica che non torna:** *Hai caricato a 18 kW su un punto segnato AC: è un CCS?*
- I punti già salvati con il tipo solo dedotto tornano *da confermare*.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Zahlungen öffnen mit:** *Standardbrowser · Chrome · Safari · Firefox · Edge* (pro Handy) unter *Einstellungen → QR-Codes der Ladesäulen*; auf dem iPhone über `googlechromes://`, `firefox://open-url?url=`, `microsoft-edge-https://`, auf Android per Intent. Öffnet sich der Browser nicht, wird es einmal gesagt und danach der normale Link geöffnet. **In Karten öffnen mit:** Apple Maps, Google Maps, Waze.
- **Steckertyp nur aus sicheren Daten:** die Nummer eines Punkts sagt nicht CCS; nach dem Scannen wird einmal gefragt (*Dieser Punkt ist: CCS (DC) · Typ 2 (AC)*), **⋯** hat *Steckertyp ändern*, und eine Ladung mit 18 kW an einem AC-Punkt wird hinterfragt. Nur geratene Punkte sind wieder *zu bestätigen*. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Platby otevírat v:** *Výchozí prohlížeč · Chrome · Safari · Firefox · Edge* (pro každý telefon); na iPhonu přes `googlechromes://`, `firefox://open-url?url=`, `microsoft-edge-https://`, na Androidu přes intent. Když se prohlížeč neotevře, řekne se to jednou a pak se otevírá běžný odkaz. **Otevírat v mapách:** Apple Maps, Google Maps, Waze.
- **Typ konektoru jen z jistých údajů:** číslo bodu neříká CCS; po naskenování se jednou zeptá (*Tento bod je: CCS (DC) · Type 2 (AC)*), **⋯** má *Změnit typ konektoru* a nabíjení 18 kW na bodě AC se ověří. Jen odhadnuté body jsou znovu *k potvrzení*. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.0rc3

Release candidate: electric and petrol km **measured** from the car's readings, the estimate before them made once, *Climate and stops*.

### English

- **Measured km (plug-in hybrids):** between two readings of the car (MySkoda and the like) in which the km went up, only the battery going down gives electric km, only the tank petrol km, both are divided by the energy (kWh against litres). Small drops of the tank (64 ↔ 65 %) add up until they are more than 1 %. Every step is kept by day, so what was measured never changes again. The share of electric km is now *measured*.
- **Overview:** a ⚡/⛽ bar with the percentages, *measured since 02/12*, the real kWh/100 km and L/100 km, and *before the car's readings: ~X km petrol / ~Y km electric (estimate)*, made **once** and kept. The card **This month**: *This month electric only 🎉* when no petrol was used. The real cost and the comparison use the measured split.
- **The estimate before the first reading no longer moves:** the litres before were recomputed every day with the board computer's average of that day (4.65 L one day, 10.2 L another). The consumption is now taken once and kept.
- **Climate and stops:** the battery that goes down while the km stay the same (climate from the app, the car standing) is not counted in the km: *Climate and stops while parked: 3.2 kWh · 1.57 € this week*, and its own chart.
- **Charts:** electric and petrol km by day, week or month, the real consumption, the kWh of climate and stops.
- **Charges below 1 kWh** are marked *to check* (a wrong reading or just a top-up).
- The measured km are rebuilt once from Home Assistant's history, so they start from the first reading kept there.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **Km misurati (ibride plug-in):** tra due letture dell'auto (MySkoda e simili) in cui i km sono saliti, se è scesa solo la batteria i km sono elettrici, se è sceso solo il serbatoio sono a benzina, se sono scesi entrambi si dividono in proporzione all'energia (kWh contro litri). I piccoli cali del serbatoio (64 ↔ 65 %) si sommano finché superano l'1 %. Ogni passo viene salvato per giorno, così quanto misurato non cambia più. La quota elettrica ora è *misurata*.
- **Panoramica:** barra ⚡/⛽ con le percentuali, *misurato dal 02/12*, i kWh/100 km e L/100 km reali e *prima delle letture dell'auto: ~X km benzina / ~Y km elettrici (stima)*, calcolata **una volta sola** e conservata. Card **Questo mese**: *Questo mese solo in elettrico 🎉* quando non è stata usata benzina. Costo reale e confronto con l'auto di riferimento usano la divisione misurata.
- **La stima prima della prima lettura non cambia più:** i litri di prima venivano ricalcolati ogni giorno con la media del computer di bordo di quel giorno (4,65 L un giorno, 10,2 L un altro). Ora il consumo viene preso una volta e conservato.
- **Clima e soste:** la batteria che scende mentre i km restano fermi (clima dall'app, auto in sosta) non finisce nei km: *Clima e soste da fermo: 3,2 kWh · 1,57 € questa settimana*, con un grafico suo.
- **Grafici:** km elettrici e a benzina per giorno, settimana o mese, consumo reale, kWh di clima e soste.
- **Ricariche sotto 1 kWh** segnate *da controllare* (una lettura sbagliata o solo un rabbocco).
- I km misurati vengono ricostruiti una volta dallo storico di Home Assistant, così partono dalla prima lettura conservata lì.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Gemessene km (Plug-in-Hybride):** zwischen zwei Messwerten des Autos mit mehr km gilt: nur Akku gesunken → elektrische km, nur Tank → Benzin-km, beides → nach Energie geteilt. Kleine Tankschwankungen (64 ↔ 65 %) zählen erst ab mehr als 1 %. Jeder Schritt wird pro Tag gespeichert und ändert sich nicht mehr.
- **Übersicht:** ⚡/⛽-Balken mit Prozent, *gemessen seit 02/12*, echter Verbrauch und *vor den Daten des Autos: ~X km Benzin / ~Y km elektrisch (Schätzung)*, einmal berechnet und behalten; Karte **Diesen Monat** (*nur elektrisch 🎉*). Die Schätzung davor ändert sich nicht mehr mit dem Bordcomputer-Durchschnitt des Tages.
- **Klima und Standzeit:** Akku, der im Stand sinkt, zählt nicht zu den km (*Klima und Standzeit: 3,2 kWh · 1,57 € diese Woche*). Diagramme pro Tag, Woche, Monat. Ladungen unter 1 kWh: *prüfen*. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Změřené km (plug-in hybridy):** mezi dvěma údaji z auta s více km: klesla jen baterie → km na elektřinu, jen nádrž → km na benzín, obojí → podle energie. Malé výkyvy nádrže (64 ↔ 65 %) se počítají až nad 1 %. Každý krok se ukládá po dnech a už se nemění.
- **Přehled:** pruh ⚡/⛽ s procenty, *měřeno od 02/12*, skutečná spotřeba a *před údaji z auta: ~X km na benzín / ~Y km na elektřinu (odhad)*, spočítaný jednou; karta **Tento měsíc** (*jen na elektřinu 🎉*). Odhad předtím se už nemění s průměrem palubního počítače.
- **Klimatizace a stání:** baterie, která klesá v klidu, se nepočítá do km. Grafy po dnech, týdnech, měsících. Nabíjení pod 1 kWh: *zkontrolovat*. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.0rc2

Release candidate: PDF receipts uploaded by hand or shared from the mail app, and the QR of a point managed on the map.

### English

- **📄 Upload PDF receipt:** the **+** sheet has two big buttons, *📷 Photo of the receipt* and *📄 Upload PDF receipt* (PDF files only), with how to do it on an iPhone: *open the email → tap the PDF → Share → Save to Files, then pick the file here*. The PDF is read (session time, charge point, kWh, €/kWh, total, receipt number) and **never kept**: no preview, only a summary of what was read. Card numbers, expiry dates and payment data in the PDF are never saved or shown.
- **One entry per charge:** a receipt completes the charge recognised from the car, or a charge already entered at the same time (*Update the charge of 16:42?*). A receipt whose number (or time and amounts) is already there: *This receipt is already registered*, with *Open the entry*.
- **📄 Attach PDF** on an entry (also in *Change photo*): the entry is updated with what the PDF says.
- **Android:** *Share → Car Costs* from Gmail, Yahoo Mail or Files sends the PDF straight to the app (installed on the home screen). On iPhone, the file choice.
- **QR on the map:** every point with **QR ✓** has a small **⋯** menu with *📷 Scan again* and *Remove QR*, not only in Settings. If *Start and pay* does not work (you are back in the app within seconds, or the operator's page answers 404): *Has the QR changed? 📷 Scan again*. A new QR in place of the old one: *QR updated – CS0002 · 1*.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **📄 Carica ricevuta PDF:** il foglio **+** ha due pulsanti grandi, *📷 Foto dello scontrino* e *📄 Carica ricevuta PDF* (solo file PDF), con come fare su iPhone: *apri l'email → tocca il PDF → Condividi → Salva su File, poi qui scegli il file*. Il PDF viene letto (orario della sessione, punto di ricarica, kWh, €/kWh, totale, numero della ricevuta) e **mai conservato**: niente anteprima, solo una ricevuta riassuntiva con i dati letti. Numero della carta, scadenza e dati di pagamento presenti nel PDF non vengono mai salvati né mostrati.
- **Una voce per ricarica:** la ricevuta completa la ricarica rilevata dall'auto, o una ricarica già inserita alla stessa ora (*Aggiorno la ricarica delle 16:42?*). Una ricevuta con un numero (o orario e importi) già presente: *Questa ricevuta è già registrata*, con *Apri la voce*.
- **📄 Allega PDF** in una voce (anche in *Cambia foto*): la voce si aggiorna con i dati del PDF.
- **Android:** *Condividi → Costi Auto* da Gmail, Yahoo Mail o File manda il PDF direttamente all'app (installata nella schermata Home). Su iPhone, la scelta del file.
- **QR sulla mappa:** ogni punto con **QR ✓** ha un piccolo menu **⋯** con *📷 Scansiona di nuovo* e *Rimuovi QR*, non solo in Impostazioni. Se *Avvia e paga* non funziona (torni nell'app entro pochi secondi, o la pagina dell'operatore risponde 404): *Il QR è cambiato? 📷 Scansiona di nuovo*. Un QR nuovo al posto del vecchio: *QR aggiornato – CS0002 · 1*.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **📄 PDF-Beleg hochladen:** das **+**-Blatt hat zwei große Schaltflächen, *📷 Foto vom Beleg* und *📄 PDF-Beleg hochladen*, mit der Anleitung fürs iPhone (*E-Mail öffnen → PDF antippen → Teilen → In Dateien sichern, dann hier die Datei wählen*). Die PDF wird gelesen (Uhrzeit, Ladepunkt, kWh, €/kWh, Gesamt, Belegnummer) und **nie aufbewahrt**; Kartendaten werden nie gespeichert oder gezeigt.
- **Ein Eintrag pro Ladung:** der Beleg ergänzt die vom Auto erkannte oder eine schon eingetragene Ladung zur selben Zeit (*Die Ladung um 16:42 aktualisieren?*); ein bekannter Beleg: *Dieser Beleg ist schon erfasst*. **📄 PDF anhängen** in einem Eintrag. **Android:** *Teilen → Autokosten* aus der Mail-App.
- **QR-Codes auf der Karte:** jeder Punkt mit **QR ✓** hat ein Menü **⋯** (*📷 Neu scannen*, *QR-Code entfernen*); geht *Starten und bezahlen* nicht (sofort zurück oder 404): *Hat sich der QR-Code geändert?*; ein neuer QR-Code: *QR-Code aktualisiert – CS0002 · 1*. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **📄 Nahrát účtenku PDF:** list **+** má dvě velká tlačítka, *📷 Fotka účtenky* a *📄 Nahrát účtenku PDF*, s návodem pro iPhone (*otevřete e-mail → klepněte na PDF → Sdílet → Uložit do Souborů, pak zde vyberte soubor*). PDF se přečte (čas, nabíjecí bod, kWh, €/kWh, celkem, číslo účtenky) a **nikdy se neuchovává**; údaje o kartě se nikdy neukládají ani nezobrazují.
- **Jeden záznam na nabíjení:** účtenka doplní nabíjení rozpoznané autem nebo už zadané ve stejný čas (*Aktualizovat nabíjení v 16:42?*); známá účtenka: *Tato účtenka už je zaznamenaná*. **📄 Přiložit PDF** u záznamu. **Android:** *Sdílet → Náklady na auto* z pošty.
- **QR na mapě:** každý bod s **QR ✓** má menu **⋯** (*📷 Naskenovat znovu*, *Odebrat QR*); když *Spustit a zaplatit* nefunguje (hned zpět nebo 404): *Změnil se QR?*; nový QR: *QR aktualizován – CS0002 · 1*. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.0rc1

Release candidate: the saved QR codes on their charge points, a screen after each scan, and version numbers Home Assistant orders right.

### English

- **Version numbers:** Home Assistant compares versions as text, so `0.5.0b10` looked older than `0.5.0b9` and was not offered as an update. This is `0.5.0rc1` (after every beta); the next stable is `0.5.0`. From now on at most nine betas per version (b1…b9, then rc1…rc9).
- **The saved QR codes are on their points:** when a source knows a station's points but not their codes, the codes of your QR codes and receipts name them (and the one still missing, from the others): every point shows its code (`CS0002 · 1`), **QR ✓** and **⚡ Start and pay**; *Scan QR* only where no QR is saved. QR codes are found by the point's code (`*1` = `*01`), by the station's code, or nearby (30 m, 50 m with the same operator). On top of the sheet: *3 of 4 points with a QR*, and the price you paid there.
- **QR codes saved before** get their code (`CS0001 · 2` instead of *point 2*).
- **After a scan** a screen stays: *✓ QR saved – station · CS0002 · 1 · CCS 50 kW*, with *⚡ Start and pay now* and *OK*, then the station's sheet with that point lit up. The same QR again: *This QR was already saved (CS0002 · 1, since 05/12)*.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **Numeri di versione:** Home Assistant confronta le versioni come testo, quindi `0.5.0b10` risultava più vecchia di `0.5.0b9` e non veniva proposta come aggiornamento. Questa è la `0.5.0rc1` (dopo tutte le beta); la prossima stabile sarà la `0.5.0`. D'ora in poi al massimo nove beta per versione (b1…b9, poi rc1…rc9).
- **I QR salvati sono sui loro punti:** se una fonte conosce i punti di una stazione ma non i loro codici, i codici dei tuoi QR e delle tue ricevute li nominano (e quello che manca, dagli altri): ogni punto mostra il suo codice (`CS0002 · 1`), **QR ✓** e **⚡ Avvia e paga**; *Scansiona QR* solo dove non c'è un QR. I QR si trovano per codice del punto (`*1` = `*01`), per codice della stazione o per vicinanza (30 m, 50 m con lo stesso gestore). In cima al foglio: *3 di 4 punti con QR* e il prezzo che hai pagato lì.
- **I QR salvati prima** ricevono il loro codice (`CS0001 · 2` invece di *punto 2*).
- **Dopo la scansione** resta una schermata: *✓ QR salvato – stazione · CS0002 · 1 · CCS 50 kW*, con *⚡ Avvia e paga ora* e *OK*, poi il foglio della stazione con quel punto evidenziato. Lo stesso QR di nuovo: *Questo QR era già salvato (CS0002 · 1, dal 05/12)*.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Versionsnummern:** Home Assistant vergleicht Versionen als Text, daher wirkte `0.5.0b10` älter als `0.5.0b9`. Dies ist `0.5.0rc1`; die nächste stabile ist `0.5.0`. Künftig höchstens neun Betas pro Version (b1…b9, dann rc1…rc9).
- **Gespeicherte QR-Codes an ihren Ladepunkten:** kennt eine Quelle die Punkte, aber nicht ihre Codes, benennen deine QR-Codes und Belege sie; jeder Punkt zeigt seinen Code, **QR ✓** und **⚡ Starten und bezahlen**; oben *3 von 4 Ladepunkten mit QR-Code* und dein bezahlter Preis. Ältere QR-Codes erhalten ihren Code.
- **Nach dem Scannen** bleibt ein Bildschirm (*✓ QR-Code gespeichert – Station · CS0002 · 1 · CCS 50 kW*), danach das Blatt der Station mit dem Punkt hervorgehoben; ein schon gespeicherter QR-Code wird gemeldet. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Čísla verzí:** Home Assistant porovnává verze jako text, takže `0.5.0b10` vypadala starší než `0.5.0b9`. Toto je `0.5.0rc1`; další stabilní bude `0.5.0`. Nadále nejvýš devět bet na verzi (b1…b9, pak rc1…rc9).
- **Uložené QR jsou u svých bodů:** když zdroj zná body stanice, ale ne jejich kódy, pojmenují je kódy vašich QR a účtenek; každý bod ukazuje svůj kód, **QR ✓** a **⚡ Spustit a zaplatit**; nahoře *3 z 4 bodů s QR* a vaše zaplacená cena. Starší QR dostanou svůj kód.
- **Po naskenování** zůstane obrazovka (*✓ QR uložen – stanice · CS0002 · 1 · CCS 50 kW*), pak list stanice se zvýrazněným bodem; už uložený QR se ohlásí. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.0b10

Beta: only my car, without a car to compare with; the car is the first page.

### English

- **What do you want to know?** The first step of the setup (and of *Configure*) offers three modes: **Only the spending**, **Compare with my old car** (as before; existing installations stay here) and **Compare with a reference car**. The mode can be changed at any time: nothing entered is lost.
- **Only the spending:** spent in all and this month, the real cost of the km, €/100 km, km and % electric, tank and battery, the **next fixed cost** from the day it is due and the payment card. Charts: spending per month by kind, €/100 km over time, prices paid per L and kWh. Optional **total cost of ownership**, per month and per km. No *Saved*, payback or break-even, and their sensors are not created.
- **A reference car:** *With it you would have spent X € (±Y)*; nothing to pay back unless you enter a purchase price.
- **The car first:** the app and the panel open on the **Car** tab, now the first in the bottom bar (the overview without a linked car). **Settings → Start page**: Car, Overview, Map or Last opened, for each phone.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **Cosa vuoi sapere?** Il primo passo della configurazione (e di *Configura*) offre tre modalità: **Solo le spese**, **Confronto con la vecchia auto** (come prima; le installazioni esistenti restano qui) e **Confronto con un'auto di riferimento**. La modalità si cambia quando vuoi: nessuna voce si perde.
- **Solo le spese:** speso in tutto e questo mese, costo reale dei km, €/100 km, km e % in elettrico, serbatoio e batteria, la **prossima spesa fissa** dal giorno di scadenza e la card del pagamento. Grafici: spesa al mese per categoria, €/100 km nel tempo, prezzi pagati per L e kWh. Se vuoi, il **costo totale di possesso**, al mese e al km. Niente *Risparmiato*, ammortamento o pareggio, e i loro sensori non vengono creati.
- **Un'auto di riferimento:** *Con quell'auto avresti speso X € (±Y)*; niente da ripagare, a meno che tu non inserisca un prezzo d'acquisto.
- **Prima l'auto:** l'app e il pannello si aprono sulla scheda **Auto**, ora la prima nella barra in basso (la Panoramica se non c'è un'auto collegata). **Impostazioni → Pagina iniziale**: Auto, Panoramica, Mappa o Ultima aperta, per ogni telefono.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Was möchtest du wissen?** Der erste Schritt der Einrichtung (und von *Konfigurieren*) bietet drei Modi: **Nur die Kosten**, **Vergleich mit dem alten Auto** (wie bisher; bestehende Installationen bleiben hier) und **Vergleich mit einem Vergleichsauto**. Der Modus lässt sich jederzeit ändern, ohne Verlust.
- **Nur die Kosten:** Ausgaben gesamt und diesen Monat, echte km-Kosten, €/100 km, km und % elektrisch, Tank und Batterie, die **nächsten Fixkosten** und die Bezahlung. Diagramme nach Art, €/100 km und bezahlte Preise. Optional die **Gesamtkosten des Besitzes**. Kein *Gespart*, keine Amortisation; deren Sensoren werden nicht angelegt.
- **Vergleichsauto:** *Damit hättest du X € ausgegeben (±Y)*. **Zuerst das Auto:** App und Panel öffnen sich auf dem Tab **Auto**; **Einstellungen → Startseite** pro Handy. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Co chcete vědět?** První krok nastavení (i *Konfigurovat*) nabízí tři režimy: **Jen výdaje**, **Srovnání se starým autem** (jako dosud; stávající instalace zůstávají zde) a **Srovnání se srovnávacím autem**. Režim lze kdykoli změnit bez ztráty dat.
- **Jen výdaje:** utraceno celkem a tento měsíc, skutečná cena km, €/100 km, km a % elektricky, nádrž a baterie, **nejbližší pevný náklad** a platba. Grafy podle druhu, €/100 km a zaplacené ceny. Volitelně **celkové náklady na vlastnictví**. Žádné *Ušetřeno* ani návratnost; jejich senzory se nevytvářejí.
- **Srovnávací auto:** *S ním byste utratili X € (±Y)*. **Nejdřív auto:** aplikace a panel se otevírají na kartě **Auto**; **Nastavení → Úvodní stránka** pro každý telefon. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.0b9

Beta: *Choose a photo of the QR* reads real phone photos.

### English

- **Photos from the gallery:** a 12 MP photo with the station's sticker small in it is now read. The photo is opened like Safari shows it (HEIC, turned as the camera held it) and looked through at 800 and 1600 px, in the middle, in a 3×3 grid of parts and at full size, also in grey with more contrast, for at most about 3 s, with *Looking for the QR…*.
- **When it does not work, it says why:** *Can't find the QR: take the photo closer to the QR or crop it*, or *This picture can't be opened*, and **Paste the link**: the link of the QR as text, with the same checks against fake stickers.
- **The camera:** if nothing is found for 5 s, it also looks at the whole frame bigger and in parts (a small or far sticker).
- **In Home Assistant's log:** read, no QR or picture not readable, with size, tries and time; never the picture or the link. New service `car_costs.report_qr_read`.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **Foto dalla galleria:** una foto da 12 MP con l'adesivo della colonnina piccolo ora viene letta. La foto si apre come la mostra Safari (HEIC, girata come la teneva la fotocamera) e viene esaminata a 800 e 1600 px, al centro, in una griglia 3×3 di pezzi e a piena dimensione, anche in grigio con più contrasto, per circa 3 s al massimo, con *Cerco il QR…*.
- **Quando non funziona, dice perché:** *Non trovo il QR: avvicina la foto al QR o ritagliala*, oppure *Non riesco ad aprire questa immagine*, e **Incolla il link**: il link del QR come testo, con gli stessi controlli contro gli adesivi falsi.
- **Fotocamera:** se per 5 s non trova niente, guarda anche l'intera inquadratura più grande e a pezzi (adesivo piccolo o lontano).
- **Nel registro di Home Assistant:** letto, nessun QR o immagine non leggibile, con dimensione, tentativi e tempo; mai la foto né il link. Nuovo servizio `car_costs.report_qr_read`.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Fotos aus der Galerie:** ein 12-MP-Foto mit kleinem Aufkleber der Säule wird jetzt gelesen. Das Foto wird geöffnet, wie Safari es zeigt (HEIC, richtig gedreht), und in 800 und 1600 px, in der Mitte, in einem 3×3-Raster und in voller Größe durchsucht, auch in Grau mit mehr Kontrast, höchstens etwa 3 s, mit *Suche den QR-Code…*.
- **Wenn es nicht klappt, sagt es warum:** *QR-Code nicht gefunden: nimm das Foto näher auf oder schneide es zu* oder *Dieses Bild lässt sich nicht öffnen*, und **Link einfügen** mit denselben Prüfungen.
- **Kamera:** nach 5 s ohne Treffer auch größer und in Teilen. **Im Protokoll von Home Assistant:** gelesen, kein QR oder Bild nicht lesbar, nie das Bild. Neuer Dienst `car_costs.report_qr_read`. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Fotky z galerie:** fotka 12 MP s malou nálepkou nabíječky se nyní přečte: otevře se jako v Safari (HEIC, správně otočená) a prohledá se v 800 a 1600 px, uprostřed, v mřížce 3×3 a v plné velikosti, i v šedé s vyšším kontrastem, nejvýš asi 3 s, s *Hledám QR…*.
- **Když to nejde, řekne proč:** *QR nenalezen: vyfoťte QR zblízka nebo fotku ořízněte* nebo *Tento obrázek nejde otevřít*, a **Vložit odkaz** se stejnými kontrolami.
- **Fotoaparát:** po 5 s bez výsledku hledá i ve větším a po částech. **V protokolu Home Assistantu:** přečteno, žádný QR nebo nečitelný obrázek, nikdy obrázek. Nová služba `car_costs.report_qr_read`. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.0b8

Beta: the charge points of a station, AC and DC, each by its code.

### English

- **Points by code:** the bubble and the sheet of a station on the map show its charge points in two groups, **⚡ DC fast** and **🔌 AC**. Each with the short code on its sticker (*CS0002 · 01*), plug, power and what your car takes of it (*11 kW for you*), free / busy / unknown, price (public, what you last paid on that point, your cards), QR state and **⚡ Start and pay** or **📷 Scan QR**. Suitable and free points first, DC on top when the car takes it, with *≈ 25 min to reach 80 %*.
- **Your car's power:** *My car* has the car's AC power (11 kW) and DC power (50 kW; 0 = no DC). The effective power is the lower of the point's and the car's. A plug-in hybrid can charge on DC too: the map filter *AC only* is now **Suitable for my car** (Type 2 and CCS).
- **QR per point:** a QR with the point's code is saved on that point by itself (*QR saved for CS0002 · 01*). A QR for the whole station, without the point's number, stays on the station; after *Start and pay* the app asks which point you used. Fixed: two points with the same number on different pillars no longer overwrite each other's QR.
- **Arrival notice:** offers the point you usually use (*⚡ CS0002 · 01 CCS*) and the other free ones.
- **One point, all sources:** MobiData BW/AFIR, the Ladesäulenregister and your receipts (EVSE from the PDF) are merged by code. Charges keep the point used, and the station shows *Last time: CS0002 · 01 on …, … €/kWh*. New service `car_costs.set_charge_point`.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **Punti per codice:** il fumetto e il foglio di una colonnina sulla mappa mostrano i punti di ricarica in due gruppi, **⚡ DC veloce** e **🔌 AC**. Ognuno con il codice corto dell'adesivo (*CS0002 · 01*), presa, potenza e quanto ne prende la tua auto (*per te 11 kW*), libero / occupato / non noto, prezzo (pubblico, il tuo ultimo pagato su quel punto, le tessere), stato del QR e **⚡ Avvia e paga** oppure **📷 Scansiona QR**. Prima i punti compatibili e liberi, DC in alto se l'auto lo supporta, con *≈ 25 min per arrivare all'80 %*.
- **La potenza della tua auto:** in *La mia auto* ci sono la potenza AC (11 kW) e DC (50 kW; 0 = niente DC). La potenza effettiva è la minore tra quella del punto e quella dell'auto. Un'ibrida plug-in può caricare anche in DC: il filtro *Solo AC* della mappa diventa **Compatibili con la mia auto** (Type 2 e CCS).
- **QR per punto:** un QR con il codice del punto si salva da solo su quel punto (*QR salvato su CS0002 · 01*). Un QR di tutta la colonnina, senza numero del punto, resta sulla colonnina; dopo *Avvia e paga* la app chiede quale punto hai usato. Corretto: due punti con lo stesso numero su colonnine diverse non si sovrascrivono più il QR.
- **Notifica d'arrivo:** propone il punto che usi di solito (*⚡ CS0002 · 01 CCS*) e gli altri liberi.
- **Un punto, tutte le fonti:** MobiData BW/AFIR, il Ladesäulenregister e le tue ricevute (EVSE dal PDF) vengono uniti per codice. Le ricariche tengono il punto usato e la colonnina mostra *Ultima volta: CS0002 · 01 il …, … €/kWh*. Nuovo servizio `car_costs.set_charge_point`.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Punkte nach Code:** Blase und Blatt einer Säule auf der Karte zeigen ihre Ladepunkte in zwei Gruppen, **⚡ DC schnell** und **🔌 AC**: kurzer Code vom Aufkleber (*CS0002 · 01*), Stecker, Leistung und was dein Auto davon nimmt (*für dich 11 kW*), frei / belegt / unbekannt, Preis (öffentlich, zuletzt dort bezahlt, deine Karten), QR-Zustand und **⚡ Starten und bezahlen** oder **📷 QR scannen**. Passende und freie zuerst, DC oben, wenn das Auto es kann, mit *≈ 25 Min. bis 80 %*.
- **Leistung deines Autos:** unter *Mein Auto* AC-Leistung (11 kW) und DC-Leistung (50 kW; 0 = kein DC); wirksam ist die kleinere von Punkt und Auto. Der Kartenfilter *Nur AC* heißt jetzt **Passend für mein Auto** (Type 2 und CCS).
- **QR je Punkt:** ein QR-Code mit dem Code des Punktes wird von selbst dort gespeichert; einer für die ganze Säule bleibt bei der Säule, und nach *Starten und bezahlen* fragt die App, welchen Punkt du benutzt hast. Behoben: gleiche Punktnummern an verschiedenen Säulen überschreiben ihren QR-Code nicht mehr.
- **Ankunftshinweis** mit dem Punkt, den du meist nimmst, und den anderen freien. MobiData BW/AFIR, Ladesäulenregister und Belege werden nach Code zusammengeführt; Ladungen merken sich den Punkt. Neuer Dienst `car_costs.set_charge_point`. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Body podle kódu:** bublina a list nabíječky na mapě ukazují nabíjecí body ve dvou skupinách, **⚡ DC rychlé** a **🔌 AC**: krátký kód z nálepky (*CS0002 · 01*), konektor, výkon a kolik z něj vezme vaše auto (*pro vás 11 kW*), volné / obsazené / neznámé, cena, stav QR a **⚡ Spustit a zaplatit** nebo **📷 Naskenovat QR**. Vhodné a volné nejdřív, DC nahoře, s *≈ 25 min do 80 %*.
- **Výkon auta:** v *Moje auto* výkon AC (11 kW) a DC (50 kW; 0 = bez DC); platí menší z bodu a auta. Filtr mapy *Jen AC* je nyní **Vhodné pro moje auto** (Type 2 a CCS).
- **QR pro bod:** QR s kódem bodu se uloží k tomu bodu sám; QR celé nabíječky zůstane u nabíječky a po *Spustit a zaplatit* se aplikace zeptá, který bod jste použili. Upozornění při příjezdu nabídne obvyklý bod a další volné. Nová služba `car_costs.set_charge_point`. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.0b7

Beta: the QR of the charging station, and **⚡ Start and pay**.

### English

- **On arrival:** with the car parked within 50 m of a charging station on the map (or the phone there, if its position is allowed), and no QR saved for it, a banner at the top of the app asks *Are you at the … charging station? 📷 Scan the QR for next time*, and the same notice reaches the phone.
- **One tap, the camera:** the camera opens inside the app and reads the QR (also on iPhone), with the torch where there is one, or *Choose a photo of the QR*. Read means saved on that station: *QR saved ✓* with the domain, no form. With several charge points (*01, *02) each one keeps its own.
- **⚡ Start and pay:** in the station's bubble on the map, in the *Car* card while parked there and in the arrival notice. It opens the saved link in the phone's browser: the operator's own page. Car Costs handles no payment and never sees card data. The receipt is merged with the charge afterwards, as in 0.5.0b6.
- **Against fake QR stickers:** only https links; the domain is shown; a domain no operator is known for, or a link without the station's ID, gets *Check that the QR is not a sticker stuck over the real one*. A QR with another domain for a station already saved is never replaced without asking.
- **Settings → QR codes of charging stations:** the saved ones with domain and date, *Remove* and *Scan again*; *Propose scanning the QR on arrival*, *Arrival notice with Start and pay* (both on) and the radius (50 m). The links stay in your Home Assistant.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **All'arrivo:** con l'auto parcheggiata entro 50 m da una colonnina della mappa (o il telefono lì, se la sua posizione è permessa) e nessun QR salvato, un banner in alto nella app chiede *Sei alla colonnina …? 📷 Scansiona il QR per la prossima volta*, e la stessa notifica arriva al telefono.
- **Un tocco, la fotocamera:** si apre dentro la app e legge il QR (anche su iPhone), con la torcia dove c'è, oppure *Scegli foto del QR*. Letto vuol dire salvato su quella colonnina: *QR salvato ✓* con il dominio, nessun modulo. Con più punti di ricarica (*01, *02) ognuno tiene il suo.
- **⚡ Avvia e paga:** nel fumetto della colonnina sulla mappa, nella card *Auto* quando è parcheggiata lì e nella notifica d'arrivo. Apre il link salvato nel browser del telefono: la pagina ufficiale dell'operatore. Car Costs non gestisce pagamenti e non vede i dati della carta. La ricevuta viene poi unita alla ricarica, come nella 0.5.0b6.
- **Contro i QR falsi:** solo link https; il dominio viene mostrato; un dominio che non è di un operatore noto, o un link senza l'ID della colonnina, dà *Controlla che il QR non sia un adesivo sovrapposto*. Un QR con un altro dominio su una colonnina già salvata non sostituisce mai quello vecchio senza chiedere.
- **Impostazioni → QR delle colonnine:** quelli salvati con dominio e data, *Rimuovi* e *Scansiona di nuovo*; *Proponi la scansione del QR all'arrivo*, *Notifica d'arrivo con Avvia e paga* (entrambe attive) e il raggio (50 m). I link restano nel tuo Home Assistant.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Bei Ankunft:** steht das Auto bis 50 m von einer Ladesäule der Karte (oder das Handy dort, wenn sein Standort erlaubt ist) und ist kein QR-Code gespeichert, fragt ein Banner oben in der App *Bist du an der Ladesäule …? 📷 Scanne den QR-Code für das nächste Mal*, und derselbe Hinweis kommt aufs Handy.
- **Ein Tipp, die Kamera:** sie öffnet sich in der App und liest den QR-Code (auch auf dem iPhone), mit Taschenlampe, wo es eine gibt, oder *Foto des QR wählen*. Gelesen heißt gespeichert: *QR-Code gespeichert ✓* mit der Domain, kein Formular. Mehrere Ladepunkte (*01, *02) haben je ihren eigenen.
- **⚡ Starten und bezahlen:** in der Blase der Säule auf der Karte, in der Karte *Auto*, wenn es dort steht, und im Ankunftshinweis. Öffnet den gespeicherten Link im Browser: die Seite des Betreibers. Car Costs wickelt keine Zahlung ab und sieht keine Kartendaten.
- **Gegen gefälschte QR-Aufkleber:** nur https; die Domain wird gezeigt; unbekannte Domain oder Link ohne die ID der Säule: Warnung. Ein QR-Code mit anderer Domain ersetzt den gespeicherten nie ohne Rückfrage.
- **Einstellungen → QR-Codes der Ladesäulen:** gespeicherte mit Domain und Datum, *Entfernen*, *Neu scannen*; die beiden Optionen und der Umkreis (50 m). Die Links bleiben in deinem Home Assistant. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Při příjezdu:** když auto parkuje do 50 m od nabíječky z mapy (nebo je tam telefon, pokud je poloha povolena) a není uložen žádný QR, banner nahoře v aplikaci se zeptá *Jste u nabíječky …? 📷 Naskenujte QR kód pro příště* a stejné upozornění přijde do telefonu.
- **Jedno klepnutí, fotoaparát:** otevře se v aplikaci a přečte QR (i na iPhonu), se svítilnou, kde je, nebo *Vybrat fotku QR*. Přečteno znamená uloženo: *QR uložen ✓* s doménou, žádný formulář. Více nabíjecích bodů (*01, *02) má každý svůj.
- **⚡ Spustit a zaplatit:** v bublině nabíječky na mapě, v kartě *Auto*, když tam parkuje, a v upozornění při příjezdu. Otevře uložený odkaz v prohlížeči: stránku provozovatele. Car Costs nezpracovává platby a nevidí údaje karty.
- **Proti falešným QR nálepkám:** jen https; doména se zobrazí; neznámá doména nebo odkaz bez ID nabíječky: varování. QR s jinou doménou nikdy nenahradí uložený bez dotazu.
- **Nastavení → QR kódy nabíječek:** uložené s doménou a datem, *Odebrat*, *Naskenovat znovu*; obě volby a okruh (50 m). Odkazy zůstávají ve vašem Home Assistantu. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.0b6

Beta: recognised charges that were wrong or counted twice. **Please look at the log after updating.**

### English

- **The estimate:** (battery at the end − at the start) × usable capacity ÷ charging efficiency (90%, can be set under *My car*), from the battery's own readings and Home Assistant's history. A charge the car fell silent in is no longer continued by the next one (its old start made far too many kWh). Without a reading at the start or the end there is no entry, only the notice *I saw a charge: enter the receipt*.
- **No made-up cost:** the price is what you paid at that place last, or what the station publishes, and the entry says which. Otherwise it has **no cost** and counts nowhere until you enter the amount.
- **No old position:** taken only if the car reported it for this charge.
- **One entry:** saving a receipt or a charge by hand on the same day asks *Update the charge recognised at HH:MM?*
- **To confirm:** a yellow badge in the log with *Confirm / Edit / Delete*, and a reminder the next day.
- **Already saved twice?** A notice offers *Merge* or *Keep both*. Nothing is removed by itself.
- **PDF receipts:** the PDF is passed to your AI Task and **never kept**; card and payment data are not asked for and are removed from what is read. Time of the session and the charge point's ID (EVSE ID) are read too; with the ID the price goes to exactly that station. Your AI service must be able to read PDFs; otherwise send a screenshot.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **La stima:** (batteria alla fine − all'inizio) × capacità utile ÷ efficienza di carica (90%, si imposta in *La mia auto*), dalle letture della batteria e dallo storico di Home Assistant. Una ricarica durante la quale l'auto è rimasta muta non viene più continuata da quella dopo (il vecchio inizio dava molti kWh in più). Senza una lettura all'inizio o alla fine non nasce nessuna voce, solo l'avviso *Ho visto una ricarica: inserisci lo scontrino*.
- **Nessun costo inventato:** il prezzo è quanto hai pagato lì l'ultima volta, o quello pubblicato dalla colonnina, e la voce dice quale. Altrimenti è **senza costo** e non conta da nessuna parte finché non inserisci l'importo.
- **Nessuna posizione vecchia:** presa solo se l'auto l'ha comunicata per quella ricarica.
- **Una voce sola:** salvando lo scontrino o una ricarica a mano nello stesso giorno viene chiesto *Aggiorno la ricarica rilevata alle HH:MM?*
- **Da confermare:** badge giallo nel Registro con *Conferma / Modifica / Elimina*, e un promemoria il giorno dopo.
- **Già salvate doppie?** Un avviso propone *Unisci* o *Tieni entrambe*. Niente viene cancellato da solo.
- **Ricevute PDF:** il PDF viene passato al tuo AI Task e **non viene conservato**; i dati della carta e del pagamento non vengono chiesti e sono tolti da ciò che si legge. Sono letti anche l'orario della sessione e l'ID della colonnina (EVSE ID); con l'ID il prezzo va esattamente a quella stazione. Il tuo servizio AI deve saper leggere i PDF; altrimenti manda una schermata.
- ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Die Schätzung:** (Batterie am Ende − am Anfang) × nutzbare Kapazität ÷ Ladewirkungsgrad (90 %, einstellbar unter *Mein Auto*), aus den Werten der Batterie und dem Verlauf von Home Assistant. Eine Ladung, bei der das Auto verstummte, wird nicht mehr von der nächsten fortgesetzt. Ohne Wert am Anfang oder Ende gibt es keinen Eintrag, nur den Hinweis, den Beleg einzutragen.
- **Keine erfundenen Kosten:** der Preis ist der dort zuletzt bezahlte oder der von der Ladesäule veröffentlichte; sonst bleibt der Eintrag **ohne Betrag** und zählt erst, wenn du ihn einträgst.
- **Keine alte Position.**
- **Ein Eintrag:** beim Speichern eines Belegs am selben Tag wird gefragt, ob die erkannte Ladung aktualisiert werden soll.
- **Zu bestätigen:** gelbes Zeichen im Protokoll mit *Bestätigen / Bearbeiten / Löschen*, und eine Erinnerung am nächsten Tag.
- **Schon doppelt gespeichert?** Ein Hinweis bietet *Zusammenführen* oder *Beide behalten*. Nichts wird von selbst gelöscht.
- **PDF-Belege:** werden an deinen AI Task gegeben und **nie aufbewahrt**; Zahlungsdaten werden entfernt. Auch Uhrzeit und Ladepunkt-ID (EVSE-ID) werden gelesen. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Odhad:** (baterie na konci − na začátku) × využitelná kapacita ÷ účinnost nabíjení (90 %, lze nastavit). Bez údaje na začátku nebo na konci záznam nevznikne, jen upozornění na zadání účtenky.
- **Žádná vymyšlená cena:** buď naposledy zaplacená tam, nebo zveřejněná stanicí; jinak je záznam **bez ceny** a nepočítá se, dokud ji nezadáte.
- **Žádná stará poloha.**
- **Jeden záznam:** při uložení účtenky ze stejného dne se aplikace zeptá, zda aktualizovat rozpoznané nabíjení.
- **K potvrzení:** žlutý štítek v záznamech s tlačítky a připomínka další den.
- **Už dvakrát uloženo?** Upozornění nabídne sloučit, nebo ponechat obě. Nic se nemaže samo.
- **Účtenky PDF:** předají se AI Task a **neuchovávají se**; platební údaje se odstraní. Čte se i čas a ID nabíjecího bodu. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.0b5

Beta: the map's controls made for the phone.

### English

- **One row instead of four:** the search with **Filters** (⚙︎) inside, and one thin line that says what is shown. Radius, chargers and petrol stations, fuel, *All / With a price only / Free only / AC only* and order are in a sheet with *Reset* and *Apply*, kept on the phone. The same on PC and tablet.
- **A bigger map:** at least 70% of the screen; car, home and destination are round buttons on it. The bar at the bottom is flat there and covers neither the map nor its attribution.
- **The list is a sheet** you pull up: closed the cheapest station, half a few of them, open the whole list. On the phone *My prices* now follow the stations.
- **No more labels on top of each other:** nearby prices go into a group that says from which price (*21 · from 0,34 €*), and no price lies on the car or the house.
- Buttons at least 44 px, texts of the map 15 px or more. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **Una riga invece di quattro:** la ricerca con dentro i **Filtri** (⚙︎) e una riga sottile che dice cosa è mostrato. Raggio, colonnine e distributori, carburante, *Tutte / Solo con prezzo / Solo libere / Solo AC* e ordine sono in un foglio con *Ripristina* e *Applica*, salvati sul telefono. Uguale su PC e tablet.
- **Mappa più grande:** almeno il 70% dello schermo; auto, casa e destinazione sono pulsanti rotondi sopra. Lì la barra in basso è piatta e non copre né la mappa né l'attribuzione.
- **L'elenco è un foglio** da tirare su: chiuso la stazione più economica, a metà qualche riga, aperto l'elenco completo. Sul telefono *I miei prezzi* ora vengono dopo le stazioni.
- **Niente più fumetti sovrapposti:** i prezzi vicini entrano in un gruppo che dice da quale prezzo (*21 · da 0,34 €*), e nessun prezzo finisce sull'auto o sulla casa.
- Pulsanti di almeno 44 px, testi della mappa da 15 px in su. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Eine Zeile statt vier:** die Suche mit den **Filtern** (⚙︎) darin und eine schmale Zeile mit dem, was gezeigt wird. Umkreis, Ladesäulen und Tankstellen, Kraftstoff, *Alle / Nur mit Preis / Nur freie / Nur AC* und Reihenfolge stehen in einem Blatt mit *Zurücksetzen* und *Anwenden*, auf dem Handy gespeichert. Ebenso auf PC und Tablet.
- **Größere Karte:** mindestens 70 % des Bildschirms; Auto, Zuhause und Ziel sind runde Knöpfe darauf. Die Leiste unten ist dort flach und verdeckt weder Karte noch Quellenangabe.
- **Die Liste ist ein Blatt** zum Hochziehen: geschlossen die günstigste Station, halb einige, offen alle. *Meine Preise* stehen auf dem Handy jetzt hinter den Stationen.
- **Keine übereinanderliegenden Preise mehr:** nahe Preise werden zu einer Gruppe (*21 · ab 0,34 €*). ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Jeden řádek místo čtyř:** hledání s **Filtry** (⚙︎) uvnitř a úzký řádek s tím, co je zobrazeno. Okruh, nabíječky a čerpací stanice, palivo, *Všechny / Jen s cenou / Jen volné / Jen AC* a řazení jsou v listu s tlačítky *Obnovit* a *Použít*, uložené v telefonu. Stejně na PC a tabletu.
- **Větší mapa:** alespoň 70 % obrazovky; auto, domov a cíl jsou kulatá tlačítka na mapě. Spodní lišta nezakrývá mapu ani uvedení zdrojů.
- **Seznam je list**, který se vytahuje: zavřený ukazuje nejlevnější stanici, napůl několik, otevřený všechny. *Moje ceny* jsou v telefonu až za stanicemi.
- **Ceny se už nepřekrývají:** blízké se spojí do skupiny (*21 · od 0,34 €*). ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.0b4

Beta: look for a place on the map before you leave.

### English

- **Search above the map:** *Search a place or an address* with suggestions while you type. The map goes there with a 📍 *Destination* pin and shows chargers and petrol stations within 5, 10 or 25 km from the sources of that country; distances from the destination, same sorting and filters. 🚙 *Car* · 🏠 *Home* · 📍 *Destination*. Outside Germany most chargers need the free Open Charge Map key.
- **Take me there** (Apple or Google Maps) and **Save as favourite** from a station; the last 5 destinations and the favourites are kept on that phone or browser only.
- **Privacy:** suggestions come from Photon (komoot, OpenStreetMap data), because Nominatim does not allow autocomplete. Only what you type and a language are sent, only while you type; nothing is written to disk.
- *Along the route* is not there yet: it needs a routing service and many more questions to the sources. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **Ricerca sopra la mappa:** *Cerca un luogo o un indirizzo* con suggerimenti mentre scrivi. La mappa va lì con il segnaposto 📍 *Destinazione* e mostra colonnine e distributori entro 5, 10 o 25 km dalle fonti di quel paese; distanze dalla destinazione, stessi ordinamenti e filtri. 🚙 *Auto* · 🏠 *Casa* · 📍 *Destinazione*. Fuori dalla Germania per la maggior parte delle colonnine serve la chiave gratuita di Open Charge Map.
- **Portami qui** (Apple o Google Maps) e **Salva come preferita** da una colonnina; le ultime 5 destinazioni e le preferite restano solo su quel telefono o browser.
- **Privacy:** i suggerimenti vengono da Photon (komoot, dati OpenStreetMap), perché Nominatim vieta il completamento automatico. Partono solo quello che scrivi e una lingua, solo mentre scrivi; niente è scritto su disco.
- *Lungo il percorso* non c'è ancora: richiede un servizio di percorsi e molte più richieste alle fonti. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Suche über der Karte:** *Ort oder Adresse suchen* mit Vorschlägen beim Tippen. Die Karte springt mit einer 📍 *Ziel*-Markierung dorthin und zeigt Ladesäulen und Tankstellen im Umkreis von 5, 10 oder 25 km aus den Quellen dieses Landes; Entfernungen vom Ziel, dieselbe Sortierung und dieselben Filter. Außerhalb Deutschlands braucht es für die meisten Ladesäulen den kostenlosen Open-Charge-Map-Schlüssel.
- **Dorthin führen** (Apple oder Google Maps) und **Als Favorit speichern**; die letzten 5 Ziele und die Favoriten bleiben nur auf diesem Handy oder Browser.
- **Datenschutz:** Die Vorschläge kommen von Photon (komoot, OpenStreetMap-Daten), weil Nominatim Autovervollständigung verbietet. Gesendet werden nur das Getippte und eine Sprache, nur beim Tippen; nichts wird auf die Platte geschrieben.
- *Entlang der Route* gibt es noch nicht. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Hledání nad mapou:** *Hledat místo nebo adresu* s návrhy během psaní. Mapa se tam přesune se značkou 📍 *Cíl* a ukáže nabíječky a čerpací stanice do 5, 10 nebo 25 km ze zdrojů dané země; vzdálenosti od cíle, stejné řazení a filtry. Mimo Německo je pro většinu nabíječek potřeba bezplatný klíč Open Charge Map.
- **Navigovat sem** (Apple nebo Google Maps) a **Uložit mezi oblíbená**; posledních 5 cílů a oblíbená zůstávají jen v tomto telefonu nebo prohlížeči.
- **Soukromí:** návrhy dává Photon (komoot, data OpenStreetMap), protože Nominatim automatické doplňování zakazuje. Odesílá se jen napsaný text a jazyk, jen během psaní; nic se neukládá na disk.
- *Podél trasy* zatím chybí. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.0b3

Beta: charging stations that were missing, and charging cards you can switch off.

### English

- **Germany:** the official *Ladesäulenregister* of the Bundesnetzagentur (CC BY 4.0) adds the public chargers MobiData BW does not have, without price or availability. The same station appears once (30 m, or the same operator at the same address); live data and prices win. With a key, Open Charge Map is asked in Germany too.
- **A charge where no source has a station** becomes a point of your own with what you paid; the app asks *Where did you charge?* and knows it the next time. Map filter *All / With a price only*.
- **Cards** have an **Active** switch: switched off they are left out of the map, the calculations and the notices. *No card (app/bank card at the charger)* is the default of recognised charges, and an amount really paid is never replaced by a card's price.
- **Compare:** the map takes the best of public price, active cards and what you paid there and says *cheaper without a card*; a paid charge says what a card would have cost. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **Germania:** il *Ladesäulenregister* ufficiale della Bundesnetzagentur (CC BY 4.0) aggiunge le colonnine pubbliche che MobiData BW non ha, senza prezzo né disponibilità. La stessa colonnina compare una volta (30 m, o stesso gestore allo stesso indirizzo); vincono i dati dal vivo e i prezzi. Con la chiave, Open Charge Map è chiesta anche in Germania.
- **Una ricarica dove nessuna fonte ha una colonnina** diventa un punto tuo con quello che hai pagato; l'app chiede *Dove hai caricato?* e la volta dopo lo sa. Filtro in mappa *Tutte / Solo con prezzo*.
- **Le tessere** hanno l'interruttore **Attiva**: spente non compaiono in mappa, nei calcoli e negli avvisi. *Nessuna tessera (app/carta alla colonnina)* è il default delle ricariche riconosciute, e un totale davvero pagato non viene mai sostituito dal prezzo di una tessera.
- **Confronto:** la mappa prende il migliore tra prezzo pubblico, tessere attive e quello che hai pagato lì e dice *più conveniente senza tessera*; una ricarica pagata dice quanto sarebbe costata con la tessera. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Deutschland:** das amtliche *Ladesäulenregister* der Bundesnetzagentur (CC BY 4.0) ergänzt die öffentlichen Ladesäulen, die MobiData BW fehlen, ohne Preis und Verfügbarkeit. Dieselbe Säule erscheint einmal (30 m, oder derselbe Betreiber an derselben Adresse); Live-Daten und Preise gewinnen. Mit Schlüssel wird Open Charge Map auch in Deutschland gefragt.
- **Eine Ladung, wo keine Quelle eine Säule kennt,** wird ein eigener Punkt mit deinem bezahlten Preis; die App fragt *Wo haben Sie geladen?* und weiß es beim nächsten Mal. Kartenfilter *Alle / Nur mit Preis*.
- **Karten** haben den Schalter **Aktiv**: Ausgeschaltet fehlen sie auf der Karte, in Berechnungen und Hinweisen. *Keine Karte* ist die Vorgabe erkannter Ladungen, und ein wirklich bezahlter Betrag wird nie durch einen Kartenpreis ersetzt.
- **Vergleich:** Die Karte nimmt das Beste aus öffentlichem Preis, aktiven Karten und deinem bezahlten Preis und sagt *ohne Karte günstiger*; eine bezahlte Ladung zeigt, was eine Karte gekostet hätte. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Německo:** úřední *Ladesäulenregister* agentury Bundesnetzagentur (CC BY 4.0) doplňuje veřejné nabíječky, které MobiData BW nemá, bez ceny a dostupnosti. Stejná stanice se zobrazí jednou (30 m, nebo stejný provozovatel na stejné adrese); živá data a ceny mají přednost. S klíčem se Open Charge Map ptá i v Německu.
- **Nabití tam, kde žádný zdroj nemá nabíječku,** se stane vaším bodem se zaplacenou cenou; aplikace se zeptá *Kde jste nabíjeli?* a příště to ví. Filtr mapy *Všechny / Jen s cenou*.
- **Karty** mají přepínač **Aktivní**: vypnuté se nezobrazují na mapě, ve výpočtech ani v upozorněních. *Bez karty* je výchozí u rozpoznaných nabití a skutečně zaplacenou částku cena karty nikdy nenahradí.
- **Srovnání:** mapa bere nejlepší z veřejné ceny, aktivních karet a vámi zaplacené ceny a řekne *bez karty levnější*; zaplacené nabití ukáže, kolik by stála karta. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.0b2

Beta: reading receipts when the AI is busy, and where the car was parked.

### English

- **Receipts:** when the AI service is busy (503, 429, timeout) the app tries again by itself after 2, 5 and 12 seconds and says so. If it still fails: a plain message in Home Assistant's language, **Try again** with the same photo (also after closing the sheet) or **enter by hand** with the photo attached. A wrong key or a used-up quota says what to check.
- **Backup AI Task** (optional, step *Electricity and receipts*): asked while the first one is busy.
- **Position:** *Parked here at …* instead of a distance without a time; within 150 m it is *At home*. *On the road* with the last parking when the car moves or a trip ended later; a note when km or lock changed but the position did not.
- **Update position** (at most once every 10 minutes) and **Open in Maps**; the car on the map carries the time. Optional approximate address (off by default; it sends the car's position to OpenStreetMap). ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **Scontrini:** quando il servizio AI è occupato (503, 429, timeout) l'app riprova da sola dopo 2, 5 e 12 secondi e lo dice. Se non riesce: un messaggio chiaro nella lingua di Home Assistant, **Riprova** con la stessa foto (anche dopo aver chiuso il foglio) o **Inserisci a mano** con la foto allegata. Chiave sbagliata o quota finita: dice cosa controllare.
- **AI Task di riserva** (facoltativo, passo *Corrente e scontrini*): usato quando il primo è occupato.
- **Posizione:** *Parcheggiata qui alle …* invece di una distanza senza ora; entro 150 m è *A casa*. *In viaggio* con l'ultimo parcheggio se l'auto si muove o un viaggio è finito dopo; un avviso se km o serratura cambiano ma la posizione no.
- **Aggiorna posizione** (al massimo una volta ogni 10 minuti) e **Apri in Mappe**; l'auto sulla mappa porta l'ora. Indirizzo approssimato facoltativo (spento all'inizio; manda la posizione dell'auto a OpenStreetMap). ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Belege:** Ist der KI-Dienst ausgelastet (503, 429, Zeitüberschreitung), versucht es die App nach 2, 5 und 12 Sekunden selbst erneut und sagt das. Klappt es nicht: eine klare Meldung in der Sprache von Home Assistant, **Erneut versuchen** mit demselben Foto (auch nach dem Schließen) oder **von Hand eingeben** mit angehängtem Foto. Falscher Schlüssel oder aufgebrauchtes Kontingent: Es steht da, was zu prüfen ist.
- **Ersatz-AI-Task** (optional, Schritt *Strom und Belege*): gefragt, wenn die erste ausgelastet ist.
- **Position:** *Hier geparkt um …* statt einer Entfernung ohne Zeit; innerhalb von 150 m heißt es *Zu Hause*. *Unterwegs* mit der letzten Parkposition, wenn das Auto fährt oder später eine Fahrt endete; ein Hinweis, wenn sich km oder Schloss ändern, die Position aber nicht.
- **Position aktualisieren** (höchstens alle 10 Minuten) und **In Karten öffnen**; das Auto auf der Karte trägt die Zeit. Ungefähre Adresse optional (anfangs aus; sendet die Position des Autos an OpenStreetMap). ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Účtenky:** když je AI služba vytížená (503, 429, vypršení času), aplikace to po 2, 5 a 12 sekundách zkusí sama znovu a řekne to. Když se to nepovede: srozumitelná zpráva v jazyce Home Assistantu, **Zkusit znovu** se stejnou fotkou (i po zavření) nebo **zadat ručně** s přiloženou fotkou. Špatný klíč nebo vyčerpaná kvóta: řekne, co zkontrolovat.
- **Záložní AI Task** (volitelný, krok *Elektřina a účtenky*): použije se, když je první vytížený.
- **Poloha:** *Zaparkováno zde v …* místo vzdálenosti bez času; do 150 m je to *Doma*. *Na cestě* s posledním parkováním, když auto jede nebo později skončila jízda; upozornění, když se změní km nebo zámek, ale poloha ne.
- **Aktualizovat polohu** (nejvýše jednou za 10 minut) a **Otevřít v Mapách**; auto na mapě nese čas. Přibližná adresa volitelně (zpočátku vypnutá; posílá polohu auta do OpenStreetMap). ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.5.0b1

Beta: prices on the map beyond Germany.

### English

- **More countries:** fuel prices in Italy (MIMIT), France, Spain and mainland Portugal (DGEG); charging stations in the Netherlands (NDW, with availability and prices), France (IRVE) and Finland (Digitraffic). Open Charge Map stands in where there is no national source. Near a border both sides are asked.
- **Every price says where it is from:** country and source on each station, currency and time of the price ("yesterday at 08:00" in Italy), nothing converted; Super 98, LPG and CNG where they exist.
- **Sources in your hands:** switch each one off in the options (*My car*), see its state, and find all credits in the app's settings. Where a country publishes no prices, the map says so.
- Austria's fuel prices are not included: E-Control does not allow third-party apps. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Italiano

- **Più paesi:** prezzi del carburante in Italia (MIMIT), Francia, Spagna e Portogallo continentale (DGEG); colonnine nei Paesi Bassi (NDW, con disponibilità e prezzi), Francia (IRVE) e Finlandia (Digitraffic). Open Charge Map fa da ripiego dove manca una fonte nazionale. Vicino a un confine si chiede a entrambi i paesi.
- **Ogni prezzo dice da dove viene:** paese e fonte su ogni stazione, valuta e ora del dato («ieri alle 08:00» in Italia), nessuna conversione; Super 98, GPL e metano dove ci sono.
- **Fonti sotto controllo:** ognuna si spegne nelle opzioni (*La mia auto*), con il suo stato; le attribuzioni sono nelle impostazioni dell'app. Dove un paese non pubblica prezzi, la mappa lo dice.
- Il carburante in Austria non c'è: E-Control non permette l'uso ad app di terzi. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Deutsch

- **Mehr Länder:** Spritpreise in Italien (MIMIT), Frankreich, Spanien und Festland-Portugal (DGEG); Ladesäulen in den Niederlanden (NDW, mit Belegung und Preisen), Frankreich (IRVE) und Finnland (Digitraffic). Open Charge Map springt ein, wo es keine nationale Quelle gibt. Nahe einer Grenze werden beide Seiten gefragt.
- **Jeder Preis nennt seine Herkunft:** Land und Quelle an jeder Station, Währung und Zeit des Preises (in Italien „gestern um 08:00“), ohne Umrechnung; Super 98, Autogas und Erdgas, wo es sie gibt.
- **Quellen im Griff:** jede lässt sich in den Optionen (*Mein Auto*) abschalten, mit ihrem Zustand; alle Quellenangaben stehen in den Einstellungen der App. Wo ein Land keine Preise veröffentlicht, sagt es die Karte.
- Spritpreise in Österreich fehlen: Die E-Control erlaubt Apps Dritter die Nutzung nicht. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

### Čeština

- **Více zemí:** ceny paliv v Itálii (MIMIT), Francii, Španělsku a pevninském Portugalsku (DGEG); nabíječky v Nizozemsku (NDW, s obsazeností a cenami), ve Francii (IRVE) a Finsku (Digitraffic). Open Charge Map zaskočí tam, kde není národní zdroj. U hranic se ptá obou zemí.
- **Každá cena říká, odkud je:** země a zdroj u každé stanice, měna a čas ceny (v Itálii „včera v 08:00“), bez přepočtu; Natural 98, LPG a CNG tam, kde jsou.
- **Zdroje pod kontrolou:** každý lze vypnout v možnostech (*Moje auto*), s jeho stavem; uvedení zdrojů je v nastavení aplikace. Kde země ceny nezveřejňuje, mapa to řekne.
- Ceny paliv v Rakousku chybí: E-Control nedovoluje použití aplikacím třetích stran. ☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## 0.4.0

The stable release of everything tried in the betas 0.3.0b1 – 0.4.0b6.

### English

- **Phone web app:** linked with a QR code and confirmed on the phone, no Home Assistant account; permissions per phone, works offline with the last summary and **updates itself** with the integration.
- **Car tab** for your car's device (MySkoda or any other car integration): battery, charging, climate, lock and position, with commands behind their own phone permission; it says how old the data is and names what is open. Charges are recognised by themselves.
- **Map** of chargers and petrol stations with prices, on phone, tablet and PC, together with **your own paid prices**.
- **Real cost of the km:** worked out from the fuel and energy actually used (tank and battery level); the tank is never assumed full.
- **How the car is paid:** down payment, instalments and balloon, what the old car covers and what is still to pay.
- **Charging cards** with monthly fee, AC/DC prices and blocking fee, with a changeable *ADAC e-Charge* preset; notifications to unplug and before a blocking fee starts.
- **Also:** vehicle types (petrol/diesel, plug-in hybrid, electric), real electric km, EUR/CZK/GBP, Czech, receipt photos.

### Italiano

- **Web app sul telefono:** collegata con un QR e confermata dal telefono, senza account di Home Assistant; permessi per telefono, funziona offline con l'ultimo riepilogo e **si aggiorna da sola** con l'integrazione.
- **Scheda Auto** per il dispositivo della tua auto (MySkoda o un'altra integrazione): batteria, ricarica, clima, serratura e posizione, con comandi dietro un permesso del telefono; dice quanto sono vecchi i dati e nomina ciò che è aperto. Le ricariche sono riconosciute da sole.
- **Mappa** di colonnine e distributori con prezzi, su telefono, tablet e PC, insieme ai **tuoi prezzi pagati**.
- **Costo reale dei km:** calcolato sul carburante e sull'energia davvero consumati (livello di serbatoio e batteria); il serbatoio non è mai presunto pieno.
- **Come è pagata l'auto:** anticipo, rate e maxi rata, quanto copre l'auto vecchia e quanto resta.
- **Tessere di ricarica** con canone, prezzi AC/DC e penale di sosta, con un preset *ADAC e-Charge* modificabile; notifiche per staccare e prima che inizi la penale.
- **Inoltre:** tipi di auto (benzina/diesel, ibrida plug-in, elettrica), km elettrici reali, EUR/CZK/GBP, ceco, foto degli scontrini.

### Deutsch

- **Web-App fürs Handy:** per QR-Code verbunden und am Handy bestätigt, ohne Home-Assistant-Konto; Rechte je Handy, offline mit der letzten Übersicht, **aktualisiert sich selbst** mit der Integration.
- **Reiter Auto** für das Gerät deines Autos (MySkoda oder eine andere Auto-Integration): Batterie, Laden, Klima, Verriegelung und Standort, Befehle nur mit eigenem Handy-Recht; zeigt das Alter der Daten und nennt, was offen ist. Ladevorgänge werden selbst erkannt.
- **Karte** mit Ladesäulen und Tankstellen samt Preisen, auf Handy, Tablet und PC, dazu **deine bezahlten Preise**.
- **Echte Kosten der km:** aus dem wirklich verbrauchten Kraftstoff und Strom (Tank- und Batteriestand); der Tank gilt nie einfach als voll.
- **Wie das Auto bezahlt wird:** Anzahlung, Raten und Schlussrate, was das alte Auto deckt und was offen ist.
- **Ladekarten** mit Grundgebühr, AC/DC-Preisen und Blockiergebühr, mit änderbarer Vorlage *ADAC e-Charge*; Hinweise zum Abstecken und vor Beginn der Blockiergebühr.
- **Außerdem:** Fahrzeugarten (Benzin/Diesel, Plug-in-Hybrid, Elektro), echte elektrische km, EUR/CZK/GBP, Tschechisch, Belegfotos.

### Čeština

- **Webová aplikace v telefonu:** propojená QR kódem a potvrzená v telefonu, bez účtu Home Assistant; oprávnění pro každý telefon, funguje offline s posledním přehledem a **sama se aktualizuje**.
- **Karta Auto** pro zařízení vašeho auta (MySkoda nebo jiná integrace): baterie, nabíjení, klimatizace, zámek a poloha, příkazy jen se zvláštním oprávněním; ukazuje stáří dat a jmenuje, co je otevřené. Nabíjení rozpozná sama.
- **Mapa** nabíječek a čerpacích stanic s cenami na telefonu, tabletu i PC, spolu s **vašimi zaplacenými cenami**.
- **Skutečné náklady na km:** z opravdu spotřebovaného paliva a energie (stav nádrže a baterie); nádrž se nikdy nepovažuje za plnou.
- **Jak je auto placené:** akontace, splátky a poslední splátka, co pokryje staré auto a co zbývá.
- **Nabíjecí karty** s měsíčním poplatkem, cenami AC/DC a poplatkem za stání, s upravitelnou předvolbou *ADAC e-Charge*; upozornění na odpojení a před začátkem poplatku.
- **Také:** typy vozidel (benzín/nafta, plug-in hybrid, elektro), skutečné elektrické km, EUR/CZK/GBP, čeština, fotky účtenek.

## 0.4.0b6 (pre-release)

### English

- **The car's lock state says how old it is:** the Security card shows *data of HH:MM*; older than 15 minutes it warns that it may be out of date, with **↻ Update status** (at most one wake-up every 10 minutes, to spare the 12 V battery).
- **An open boot, bonnet, door or window is named in red.**

### Italiano

- **Lo stato della serratura dice quanto è vecchio:** la card Sicurezza mostra *dati delle HH:MM*; oltre 15 minuti avvisa che potrebbe non essere aggiornato, con **↻ Aggiorna stato** (al massimo un risveglio ogni 10 minuti, per non scaricare la batteria 12 V).
- **Bagagliaio, cofano, porta o finestrino aperto sono scritti in rosso con il nome.**

### Deutsch

- **Der Schließzustand zeigt sein Alter:** Die Karte Sicherheit zeigt *Daten von HH:MM*; älter als 15 Minuten warnt sie, mit **↻ Status aktualisieren** (höchstens ein Wecken alle 10 Minuten, um die 12-V-Batterie zu schonen).
- **Offener Kofferraum, Motorhaube, Tür oder Fenster werden rot benannt.**

### Čeština

- **Stav zámku ukazuje své stáří:** karta Zabezpečení ukazuje *data z HH:MM*; po 15 minutách upozorní, s tlačítkem **↻ Aktualizovat stav** (nejvýše jedno probuzení za 10 minut kvůli 12V baterii).
- **Otevřený kufr, kapota, dveře nebo okno jsou jmenovány červeně.**

## 0.4.0b5 (pre-release)

### English

- **Charging cards (new):** your cards with monthly fee, AC/DC prices on their own network and elsewhere, optional blocking fee; a changeable *ADAC e-Charge* preset. Charges are priced by the card (a typed or receipt total wins), statistics per card, fees counted against the savings.
- **Map and cards:** each station shows every card's price next to the public one and the list is ordered by the cheapest; where there is no public price, yours is shown.
- **Notices:** *unplug* when a charge away from home has ended; ten minutes before and at the start of your card's blocking fee.
- **Chargers not answering** are asked again by themselves, the last good answer is shown with its time, and a smaller radius needs no new download.
- **Your paid price goes to the right station:** matched by its name before searching the town.
- **No more double count before the first reading** (plug-in hybrid): the car's average fuel consumption already covers all those km, so no electricity is added for them; electricity is measured from the first battery reading. An electric car never "uses" more before it than was charged.
- **Electric km follow the energy used** (kWh against litres) and read "not measured" when something needed is unknown. The Overview shows which average the estimate used.
- **☕ Buy me a coffee** in the app's settings: [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc).

### Italiano

- **Tessere di ricarica (novità):** le tue tessere con canone, prezzi AC/DC sulla rete propria e altrove, penale di sosta facoltativa; modello *ADAC e-Charge* modificabile. Le ricariche si calcolano con la tessera (vince il totale scritto o dello scontrino), statistiche per tessera, canoni scalati dal risparmio.
- **Mappa e tessere:** ogni colonnina mostra il prezzo di ogni tessera accanto a quello pubblico e l'elenco è ordinato per il più economico; dove non c'è un prezzo pubblico si vede il tuo.
- **Notifiche:** *stacca l'auto* quando una ricarica fuori casa è finita; dieci minuti prima e all'inizio della penale della tua tessera.
- **Colonnine che non rispondono** vengono richieste di nuovo da sole, si mostra l'ultima risposta buona con la sua ora, e un raggio più piccolo non scarica di nuovo.
- **Il tuo prezzo va sulla colonnina giusta:** abbinata per nome prima di cercare la località.
- **Niente più doppio conteggio prima della prima lettura** (ibrida plug-in): il consumo medio benzina dell'auto copre già tutti quei km, quindi non si aggiunge corrente; la corrente è misurata dalla prima lettura della batteria. Un'auto elettrica non «consuma» mai, prima di allora, più di quanto ha caricato.
- **I km elettrici seguono l'energia consumata** (kWh contro litri) e risultano «non misurati» se manca un dato. La Panoramica mostra quale media ha usato la stima.
- **☕ Offrimi un caffè** nelle impostazioni dell'app: [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc).

### Deutsch

- **Ladekarten (neu):** deine Karten mit Grundgebühr, AC/DC-Preisen im eigenen Netz und anderswo, freiwilliger Blockiergebühr; änderbare Vorlage *ADAC e-Charge*. Ladungen werden mit der Karte berechnet (eingetragener Betrag oder Beleg gewinnt), Statistik je Karte, Gebühren vom Ersparten abgezogen.
- **Karte und Ladekarten:** jede Säule zeigt den Preis jeder Karte neben dem öffentlichen, sortiert nach dem günstigsten; ohne öffentlichen Preis erscheint deiner.
- **Hinweise:** *bitte abstecken*, wenn eine Ladung unterwegs beendet ist; zehn Minuten vor und zum Beginn der Blockiergebühr deiner Karte.
- **Antworten die Ladesäulendaten nicht**, wird von selbst erneut gefragt, die letzte gute Antwort mit Uhrzeit gezeigt, und ein kleinerer Umkreis lädt nicht neu.
- **Dein bezahlter Preis landet an der richtigen Säule:** erst nach Namen, dann über den Ort.
- **Keine doppelte Zählung mehr vor dem ersten Messwert** (Plug-in-Hybrid): Der Durchschnittsverbrauch Sprit deckt diese km schon ganz ab, Strom kommt nicht dazu; er wird ab dem ersten Ladestand gemessen. Ein Elektroauto „verbraucht“ davor nie mehr, als geladen wurde.
- **Elektrische km richten sich nach der verbrauchten Energie** (kWh gegen Liter) und heißen „nicht gemessen“, wenn etwas fehlt. Die Übersicht zeigt, welcher Schnitt verwendet wurde.
- **☕ Spendier mir einen Kaffee** in den Einstellungen der App: [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc).

### Čeština

- **Nabíjecí karty (novinka):** vaše karty s měsíčním poplatkem, cenami AC/DC ve vlastní síti i jinde a nepovinným poplatkem za blokování; upravitelný vzor *ADAC e-Charge*. Nabití se počítají podle karty (zadaná částka nebo účtenka vyhrává), statistiky po kartách.
- **Mapa a karty:** každá stanice ukazuje cenu každé karty vedle veřejné a seznam je řazen od nejlevnější; bez veřejné ceny se ukáže vaše.
- **Upozornění:** *odpojte auto*, když nabíjení mimo domov skončí; deset minut před a na začátku poplatku za blokování.
- **Když data o nabíječkách neodpovídají**, ptá se znovu sama, ukáže poslední dobrou odpověď s časem a menší okruh se nestahuje znovu.
- **Vaše cena se přiřadí ke správné stanici:** nejdřív podle názvu.
- **Konec dvojího započítání před prvním údajem** (plug-in hybrid): průměrná spotřeba paliva už tyto km celé pokrývá, elektřina se nepřičítá; měří se od prvního stavu baterie. Elektromobil předtím nikdy „nespotřebuje“ víc, než bylo nabito.
- **Elektrické km se řídí spotřebovanou energií** (kWh proti litrům) a jsou „neměřeny“, když něco chybí. Přehled ukazuje, který průměr odhad použil.
- **☕ Pozvěte mě na kávu** v nastavení aplikace: [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc).

## 0.4.0b4 (pre-release)

### English

- **The tank is never assumed full.** The starting point is the first real reading of the level sensor (Home Assistant's history is read too); from there consumption is measured, without ever needing a full tank. Same for the battery.
- **The km before that first reading** are estimated with the car's own average consumption, else the average measured since; the Overview says where each number comes from.
- **New "Payment" step and card:** down payment, instalments and balloon, what the old car covers, what has left your own pocket so far and what is still to pay. Instalments advance by date. Also as action `car_costs.set_payment_plan`.

### Italiano

- **Il serbatoio non è mai presunto pieno.** Il punto di partenza è la prima lettura reale del sensore di livello (viene letto anche lo storico di Home Assistant); da lì il consumo è misurato, senza mai bisogno del pieno completo. Lo stesso per la batteria.
- **I km prima di quella lettura** sono stimati con il consumo medio del computer di bordo, altrimenti con la media misurata dopo; la Panoramica dice da dove viene ogni numero.
- **Nuovo passo e card «Pagamento»:** anticipo, rate e maxi rata, quanto copre l'auto vecchia, quanto è uscito di tasca tua finora e quanto resta. Le rate avanzano da sole con la data. Anche come azione `car_costs.set_payment_plan`.

### Deutsch

- **Der Tank gilt nie als voll angenommen.** Ausgangspunkt ist der erste echte Wert des Füllstandsensors (auch der Verlauf von Home Assistant wird gelesen); ab da wird der Verbrauch gemessen, ganz ohne Volltanken. Ebenso bei der Batterie.
- **Die km davor** werden mit dem Durchschnittsverbrauch des Bordcomputers geschätzt, sonst mit dem später gemessenen Schnitt; die Übersicht zeigt, woher jede Zahl kommt.
- **Neuer Schritt und Karte „Bezahlung“:** Anzahlung, Raten und Schlussrate, was das alte Auto deckt, was bisher aus eigener Tasche floss und was offen ist. Raten laufen nach Datum weiter. Auch als Aktion `car_costs.set_payment_plan`.

### Čeština

- **Nádrž se nikdy nepovažuje za plnou.** Výchozím bodem je první skutečná hodnota senzoru hladiny (čte se i historie Home Assistantu); od té chvíle se spotřeba měří, aniž by bylo nutné tankovat do plna. Totéž u baterie.
- **Kilometry před ní** se odhadují z průměrné spotřeby palubního počítače, jinak z později naměřeného průměru; Přehled ukazuje, odkud každé číslo je.
- **Nový krok a karta „Platba“:** akontace, splátky a závěrečná splátka, co kryje staré auto, co už šlo z vlastní kapsy a co zbývá. Splátky postupují podle data. Také jako akce `car_costs.set_payment_plan`.

## 0.4.0b3 (pre-release)

### English

- **Real cost of the km:** the comparison, consumption and payback use the energy actually used (first fill as reference, tank and battery level); "Spent", "In the tank" and "In the battery" are shown apart. New tank capacity option and "real cost" sensor.
- **Your paid prices show on the map**, also those entered before 0.4.0b1; new list "My prices", also without a position.
- **📍 Put on the map** in every refuel and charge: tap the spot, use your position or pick a station.
- Stations without a position are searched by name in OpenStreetMap (Nominatim) and the app asks "Is this the place?". New entries of today take the car's or the phone's position.

### Italiano

- **Costo reale dei km:** confronto, consumo e ammortamento usano l'energia davvero consumata (primo pieno come riferimento, livello di serbatoio e batteria); «Speso», «In serbatoio» e «In batteria» sono mostrati a parte. Nuova opzione per la capacità del serbatoio e sensore «costo reale».
- **I prezzi pagati da te compaiono sulla mappa**, anche quelli inseriti prima della 0.4.0b1; nuovo elenco «I miei prezzi», anche senza posizione.
- **📍 Metti sulla mappa** in ogni rifornimento e ricarica: tocca il punto, usa la tua posizione o scegli una stazione.
- Le stazioni senza posizione vengono cercate per nome in OpenStreetMap (Nominatim) e l'app chiede «È questo il posto?». Le nuove voci di oggi prendono la posizione dell'auto o del telefono.

### Deutsch

- **Echte Kosten der km:** Vergleich, Verbrauch und Amortisation nutzen die tatsächlich verbrauchte Energie (erste Tankung als Bezug, Tank- und Ladestand); „Ausgegeben“, „Im Tank“ und „In der Batterie“ stehen getrennt. Neue Option für den Tankinhalt und Sensor „echte Kosten“.
- **Deine bezahlten Preise erscheinen auf der Karte**, auch die von vor 0.4.0b1; neue Liste „Meine Preise“, auch ohne Position.
- **📍 Auf der Karte setzen** in jedem Tank- und Ladeeintrag: Stelle antippen, eigenen Standort nehmen oder Station wählen.
- Stationen ohne Position werden über den Namen in OpenStreetMap (Nominatim) gesucht, die App fragt „Ist das der Ort?“. Neue Einträge von heute übernehmen die Position des Autos oder Handys.

### Čeština

- **Skutečné náklady na km:** porovnání, spotřeba i návratnost počítají se skutečně spotřebovanou energií (první tankování jako výchozí bod, stav nádrže a baterie); „Utraceno“, „V nádrži“ a „V baterii“ jsou zvlášť. Nová volba objemu nádrže a senzor skutečných nákladů.
- **Vaše zaplacené ceny se zobrazují na mapě**, i ty zadané před 0.4.0b1; nový seznam „Moje ceny“, i bez polohy.
- **📍 Umístit na mapu** u každého tankování i nabíjení: klepněte na místo, použijte svou polohu nebo vyberte stanici.
- Stanice bez polohy se hledají podle názvu v OpenStreetMap (Nominatim) a aplikace se zeptá „Je to to místo?“. Nové dnešní záznamy převezmou polohu auta nebo telefonu.

## 0.4.0b2 (pre-release)

### English

- **The phone app updates itself** with the integration, also while open; during a Home Assistant restart it waits and retries.
- **Bigger map:** full height with the list beside it on tablet and PC, full-screen button, clusters, colours by price.
- **Clearer prices:** update time and refresh button, sort by price or distance, "only free" and "AC only", the prices you paid on the map.
- A car that was created again is followed by itself; the car's "locked" and open doors are read better.

### Italiano

- **La web app si aggiorna da sola** insieme all'integrazione, anche mentre è aperta; durante il riavvio di Home Assistant aspetta e riprova.
- **Mappa più grande:** a tutta altezza con l'elenco a fianco su tablet e PC, schermo intero, segnaposti raggruppati, colori per prezzo.
- **Prezzi più chiari:** ora dell'aggiornamento e pulsante ↻, ordine per prezzo o distanza, «solo libere» e «solo AC», i prezzi pagati da te sulla mappa.
- Un'auto ricreata viene seguita da sola; «bloccata» e porte aperte vengono letti meglio.

### Deutsch

- **Die Handy-App aktualisiert sich selbst** mit der Integration, auch während sie offen ist; beim Neustart von Home Assistant wartet sie und versucht es erneut.
- **Größere Karte:** volle Höhe mit Liste daneben auf Tablet und PC, Vollbild, gruppierte Punkte, Farben nach Preis.
- **Klarere Preise:** Uhrzeit und Aktualisieren-Knopf, Sortierung nach Preis oder Entfernung, „nur freie“ und „nur AC“, deine bezahlten Preise auf der Karte.
- Ein neu angelegtes Auto wird von selbst übernommen; „verriegelt“ und offene Türen werden besser gelesen.

### Čeština

- **Aplikace v telefonu se aktualizuje sama** spolu s integrací, i když je otevřená; při restartu Home Assistantu počká a zkusí to znovu.
- **Větší mapa:** na tabletu a PC na celou výšku se seznamem vedle, celá obrazovka, shlukování bodů, barvy podle ceny.
- **Přehlednější ceny:** čas aktualizace a tlačítko ↻, řazení podle ceny nebo vzdálenosti, „jen volné“ a „jen AC“, vaše zaplacené ceny na mapě.
- Znovu vytvořené auto se převezme samo; „zamčeno“ a otevřené dveře se čtou lépe.

## 0.4.0b1 (pre-release)

### English

- **Link your car's device** (any car integration): its entities are found by domain and device class, each role
  can be corrected. No entity name is built in.
- **Car tab** (panel and phone app): picture, battery and charging with limit, ranges, climate and window
  defrosting, lock, doors and windows, horn and lights, position, activity list. Live in the panel, every 30 s on
  the phone. The lock's code is never saved.
- **Phone permission "Command the car"** (off by default); only a fixed list of commands.
- **Map tab:** chargers (MobiData BW / AFIR in Germany, Open Charge Map with a key), petrol stations
  (Tankerkönig integration or key), the prices you paid, navigate, record here. The Mobilithek is not queried
  directly (it needs a machine certificate).
- **Receipt photo** in the forms and on saved entries; the charge form starts on "public charger".
- **Reset home charging** (administrators).
- **Charges recognised from the car**, to confirm with a receipt; entering the same one again completes it.
- Services `add_refuel` and `add_charge` accept `latitude` and `longitude`.

### Italiano

- **Collega il dispositivo dell'auto** (qualsiasi integrazione auto): le entità si trovano per dominio e classe,
  ogni ruolo si può correggere. Nessun nome di entità è scritto nel codice.
- **Scheda Auto** (pannello e app): immagine, batteria e ricarica con limite, autonomie, clima e sbrinamento,
  serratura, porte e finestrini, clacson e luci, posizione, registro attività. In diretta nel pannello, ogni 30 s
  sul telefono. Il codice della serratura non viene mai salvato.
- **Permesso "Comandare l'auto"** per i telefoni (spento di partenza); solo una lista fissa di comandi.
- **Scheda Mappa:** colonnine (MobiData BW / AFIR in Germania, Open Charge Map con chiave), distributori
  (integrazione Tankerkönig o chiave), i prezzi pagati, naviga, registra qui. La Mobilithek non è interrogata
  direttamente (richiede un certificato macchina).
- **Foto scontrino** nei moduli e sulle voci salvate; il modulo ricarica parte da "colonnina".
- **Azzera ricariche di casa** (amministratori).
- **Ricariche riconosciute dall'auto**, da confermare con lo scontrino; reinserire la stessa la completa.
- I servizi `add_refuel` e `add_charge` accettano `latitude` e `longitude`.

## 0.3.0b10 (pre-release)

Vehicle type, currency and Czech ideas from @ziat007 ([PR #1](https://github.com/EdisonACDC/car-costs/pull/1)),
rewritten on the 0.3 code. Existing installations do not change: plug-in hybrid, euro, same figures.

### English

- **Vehicle type** (petrol/diesel, plug-in hybrid, electric) and optional **electric km** and **petrol km**
  sensors (for example from MySkoda): with them the electric share uses real km instead of the estimate.
  Their first reading is the starting point; they are trusted after 50 km.
- **New sensors:** electric km, petrol/diesel km, consumption on petrol km (L/100), electric consumption
  (kWh/100), electric share, fuel and electricity cost per 100 km.
- **Public charging price per kWh**, used for a public charge without an amount.
- **Currency** EUR (default), CZK or GBP: units and labels only, saved amounts are not converted.
- **Czech** translation of the integration, panel, phone app and card.
- **The language is Home Assistant's:** panel and card follow the user's profile (a change applies at once),
  the phone app, notifications and the sidebar follow Home Assistant's language. Dates, numbers and money are
  written accordingly. A language that is not translated shows English. A choice made by hand stays on that
  device. In English the side menu entry is now called "Car Costs".
- **Payback:** optional "expected repairs of the old car per year" and "value loss of the new car per year";
  the overview has a note "What is included".

### Italiano

- **Tipo di auto** (benzina/diesel, ibrida plug-in, elettrica) e sensori facoltativi **km elettrici** e
  **km a benzina** (per esempio da MySkoda): se ci sono, la quota elettrica usa i km reali invece della stima.
  La prima lettura è il punto di partenza; contano dopo 50 km.
- **Nuovi sensori:** km elettrici, km a benzina/diesel, consumo sui km a benzina (L/100), consumo elettrico
  (kWh/100), quota elettrica, costo benzina e costo corrente per 100 km.
- **Prezzo colonnina per kWh**, usato per una ricarica pubblica senza importo.
- **Valuta** EUR (predefinita), CZK o GBP: solo unità ed etichette, gli importi salvati non vengono convertiti.
- Traduzione **ceca** di integrazione, pannello, app sul telefono e card.
- **La lingua è quella di Home Assistant:** pannello e card seguono il profilo dell'utente (il cambio si vede
  subito), app sul telefono, notifiche e menu laterale seguono la lingua di Home Assistant, con date, numeri e
  valuta nello stesso formato. Per una lingua non tradotta si usa l'inglese. Una scelta fatta a mano resta su
  quel dispositivo. In inglese la voce del menu laterale ora si chiama "Car Costs".
- **Ammortamento:** campi facoltativi "riparazioni previste della vecchia auto all'anno" e "perdita di valore
  della nuova auto all'anno"; nella Panoramica c'è la nota "Cosa è incluso".

### Deutsch

- **Fahrzeugart** (Benzin/Diesel, Plug-in-Hybrid, Elektro) und optionale Sensoren für **elektrische km** und
  **Benzin-km** (zum Beispiel aus MySkoda): Damit nutzt der elektrische Anteil echte km statt der Schätzung.
  Der erste Wert ist der Ausgangspunkt; gezählt wird ab 50 km.
- **Neue Sensoren:** elektrische km, Benzin-/Diesel-km, Verbrauch auf Benzin-km (L/100), Stromverbrauch
  (kWh/100), elektrischer Anteil, Kraftstoff- und Stromkosten pro 100 km.
- **Ladesäulenpreis pro kWh** für öffentliche Ladungen ohne Betrag.
- **Währung** EUR (Standard), CZK oder GBP: nur Einheiten und Beschriftungen, gespeicherte Beträge werden
  nicht umgerechnet.
- **Tschechische** Übersetzung von Integration, Panel, Handy-App und Karte.
- **Es gilt die Sprache von Home Assistant:** Panel und Karte folgen dem Benutzerprofil (eine Änderung wirkt
  sofort), Handy-App, Benachrichtigungen und Seitenmenü der Sprache von Home Assistant, mit passenden Formaten
  für Datum, Zahlen und Währung. Nicht übersetzte Sprachen zeigen Englisch. Eine Wahl von Hand bleibt auf
  diesem Gerät. Auf Englisch heißt der Eintrag im Seitenmenü jetzt „Car Costs“.
- **Amortisation:** optional „erwartete Reparaturen des alten Autos pro Jahr“ und „Wertverlust des neuen
  Autos pro Jahr“; die Übersicht hat den Hinweis „Was ist enthalten“.

## 0.3.0b9 (pre-release)

- **Fix (panel flicker in Home Assistant):** Home Assistant gives the panel `hass` at every state change in the
  house (dozens of times a minute) and the panel rewrote the iframe's theme every time, even with the same value.
  Each write restyled the page and redrew the glass (`backdrop-filter`) panels, so the card shook. Now the theme
  is written only when it really changes, and `set hass` does nothing else but keep the reference. The app in
  the iframe reads `hass` only when it makes a request, so it never redraws on a `hass` change.
- Test: 50 `set hass` with the same theme cause 0 mutations in the iframe; a real theme change still applies.

## 0.3.0b8 (pre-release)

- **Fix (iPhone):** the second opening from the Home Screen icon showed "A link is needed – The link is not
  valid or has expired". The icon keeps for ever the address it was made from, with `?c=<code>`; the code was
  already used, activation failed and the phone's own token was ignored. Now:
  - a phone **with a token ignores any code** in the address (and takes it out of the bar); the code is only
    used by a phone that has none;
  - if the activation fails but the phone has a valid token, it enters anyway; "not valid or expired" is
    shown only to a phone with no token;
  - a used link opened again by **the same phone** (its token proves it) is answered `already_linked`, not an
    error; any other phone still gets the refusal;
  - no code is ever kept in an address an icon can be made from: on iPhone in Safari the code is removed from
    the address instead of being moved to `?c=` (the icon asks for access or takes the pasted link), and the
    `/car-costs` redirect drops a `c` parameter. The panel's QR, *Copy* and *Share* are the plain address.
- Tests: the used link and the same phone (server); in the browser the icon opened 6 times with
  `index.html?c=<used code>` and a token enters every time, never showing "not valid".

## 0.3.0b7 (pre-release)

- **Fix: after an update the phone could keep running the old app** (it still showed "Paste the link").
  Home Assistant serves the files with a past `Last-Modified` and no `Cache-Control`, so a browser keeps
  them for days, even the service worker's `fetch`. Now:
  - the service worker asks the network first for every file of the app, bypassing the browser's HTTP
    cache; the cache is only the offline reserve, named after the version; `skipWaiting()` and
    `clients.claim()`, and the open pages reload once into a newer version;
  - every file has a versioned address (`app.js?v=…`, each `import`, the style sheet), and `index.html`
    is served with `Cache-Control: no-cache` (and the `/car-costs` redirect with `no-store`);
  - at start the app asks `GET /api/car_costs/app/version`; if Home Assistant has another version, it
    drops its caches and the service worker and reloads once (never in a loop).
- Tests: the files' `?v=` must equal the version; in the browser, 0.3.0b6 is installed with the real files
  of that release and Home Assistant then serves 0.3.0b7: the reopened app runs 0.3.0b7 with nothing cleared
  by hand.

## 0.3.0b6 (pre-release)

- **The phone asks, you confirm** (like a parent's approval in Family Hub). The Home Screen icon no longer
  needs a link or a QR: with no token the app shows **Request access** (name pre-filled: iPhone, Android or
  Phone) and calls `POST /api/car_costs/app/request`. Home Assistant creates a pending request (128-bit id,
  4-digit check code, 10 minutes) and the phone shows "Confirm on the Home Assistant phone – code 4821",
  checking `GET /api/car_costs/app/request/{id}` every 3 s. `DELETE` cancels it. The app keeps the request
  if it is closed and reopened.
- **Confirmation in Home Assistant:** an actionable notification (*Accept* / *Reject*, tag = request id,
  closed once decided) to the `notify.mobile_app_*` services chosen in the panel (*Notify requests to*), a
  persistent notification, and **Waiting requests** in the panel (Settings → Phone app) with the code.
  From the notification: *View and add*, all cars; from the panel: permission and cars. The token is handed
  to the phone once. Websocket commands `car_costs/requests`, `car_costs/request_decide`,
  `car_costs/request_notify` (administrators only) and the event `car_costs_phone_request`.
- **Security:** at most 3 waiting requests and 5 an hour per address (`429`); nothing but the status is given
  before the approval; a used or unknown id answers `404`; expired requests are cleaned automatically;
  the last 200 events (requested, accepted, rejected, expired, cancelled, from where) are logged.
- **The panel's QR is now only the address of the app** (no token). The old link with a one-time code and
  *Paste the link* stay under *Other ways*.
- **iPhone:** `index.html` has no static manifest any more (Safari reads it while loading, so taking it out
  with JavaScript did not work); other browsers get it from JavaScript. In Safari the app explains *Share →
  Add to Home Screen*; the request is made by the icon.
- Tests: the request flow (panel, notification action, one-time token, rejection, expiry, cancel, limits,
  unknown action, non-administrators) and in the browser the iPhone icon (emulated standalone) asking,
  being approved, rejected or expired.

## 0.3.0b5 (pre-release)

- **Fix (iPhone):** the Home Screen icon opened `index.html` without the link and asked for it again,
  because iOS takes the icon's address from the manifest's `start_url`. On iPhone the app now removes
  the manifest, so the icon opens the address of the page, which keeps `?c=` (the way Family Hub does it).
  A used code is taken out of the address.
- The panel's waiting links have **Show link**: only a hash is kept, so it makes an identical new link and
  cancels the old one.
- The phone's "A link is needed" screen says to copy the link from the panel and tap *Paste the link*.
- Browser test: a simulated install on iPhone (new storage, the page's address as start address) links
  without asking for the link.

## 0.3.0b4 (pre-release)

- **The phone no longer needs a Home Assistant account.** In the panel, **Settings → Phone app → Link a
  phone**: a name, the cars it can see and what it may do (*View only*, *View and add*, *View, add and
  change*). The result is a link with a one-time token after the `#` (24 hours, never in a log), shown as
  a QR code with Copy and Share. The phone trades it for a device token (256 bits, stored in Home
  Assistant only as a SHA-256 hash, renewed every 30 days) and keeps it in `localStorage`. The model is
  Family Hub's guest invites.
- New API for phones under `/api/car_costs/app/` (`requires_auth=False`, device token only): `activate`,
  `me`, `cars`, `overview`, `history`, `image`, `receipt`, `service/{add_refuel,add_charge,update_entry,
  delete_entry}`. A phone only gets its own cars, and only what its permission allows; never entities or
  configuration. Rate limits per device and per address; an address is blocked after 10 wrong activations.
- The panel lists the linked phones (name, last access, permissions) with rename, change of permissions and
  cars, unlink (it stops at once) and *new phone* (the new link replaces the old device). Websocket
  commands `car_costs/phones`, `phone_link`, `phone_update`, `phone_remove` (administrators only).
- The web app has **no Home Assistant login** any more (OAuth removed). Without a link it shows "A link is
  needed" with *Paste the link*. A phone that was unlinked is told so.
- iPhone: a link opened in Safari is kept in the address (`?c=`) and the app explains *Share → Add to Home
  Screen*; the Home Screen icon then opens the app with the link. Other phones are offered to install the
  app.
- "View only" phones have no **＋** and no edit/delete; "View and add" cannot edit or delete.
- The welcome sheet after the first car now offers to link a phone.
- Without an external address the panel warns that the link works at home only.
- `/car-costs` keeps the query string when it redirects.

## 0.3.0b3 (pre-release)

- **Fix:** the panel was only about 150 px tall inside Home Assistant; it now fills the screen
  (`100vh`/`100dvh`). The simulated Home Assistant used for the browser tests no longer gives the panel a
  fixed height, so the test catches this.
- **Settings → Phone app:** link of the web app (external address from Nabu Casa or Home Assistant's
  external URL; with only a local address it warns that it works at home only), **QR code** (bundled
  library, no CDN), **Copy** and **Open** buttons, and the iPhone/Android install steps. The same box
  appears once after the first car is added. The overview now returns `app` (`url`, `external`).
- No more "−0": numbers are rounded before they are formatted (ring, chart label, axis).
- The log always opens on "All" (it could stay on "Home").
- Sheets and forms have a **✕** button at the top right (for PC and tablet), besides Esc and a tap outside.

## 0.3.0b2 (pre-release)

- **"Costi Auto" in Home Assistant's side menu** (icon `mdi:car-electric`, address `/costi-auto`): the same
  glass app, mounted by the integration as a custom panel. It uses Home Assistant's own session (no second
  login) and follows its light/dark theme and language. No add-on, no Supervisor.
- The panel adapts: bottom bar on the phone (with the button that opens Home Assistant's menu), navigation
  rail on the left and two columns on tablet and PC. The same layout applies to the web app on a wide screen.
- New option **Show "Costi Auto" in the side menu** (on by default; in the setup and in *Configure*).
- Welcome screen with a button to the Car Costs setup when no car is configured.
- Repository: README in English, Italian and German, `CHANGELOG.md`, ruff and mypy (strict) configuration,
  GitHub Actions for pytest, ruff, mypy, hassfest and HACS validation, release asset `car_costs.zip`,
  badges, logo and brand images.
- Code formatted with ruff and typed for mypy; `scan_receipt` no longer checks the file on the event loop.

## 0.3.0b1 (pre-release)

- New phone web app in the "glass" style (installable PWA): overview, log, charts, settings and the **＋**
  sheet (receipt photo, refuel, charge). Italian, German and English; light and dark.
- `GET /api/car_costs/history`, a snapshot of the totals every midnight (up to 5 years) and the home
  charges from the plug meter saved per day.
- Service `car_costs.update_entry`.
- The receipt photo stays with the entry and can be shown in the log (authenticated image endpoint, only
  from `/media/car_costs`); it is deleted with the entry. Photos that end up in no entry are deleted
  after 24 hours. Photo file names get a random suffix.
- Option *electric consumption* (kWh/100 km) to estimate the share of electric kilometres.
- Deleting the integration deletes its storage file.
- Toast messages are solid, at the top, one at a time.
- The savings chart scales on the savings, with the break-even line only from 25 % of the investment.

## 0.2.0

- Integration "Car Costs": fuel and electricity costs of the new car, comparison with the old car for the
  same kilometres, fixed yearly costs, payback and break-even date.
- Refuels and charges by hand (services), home charging from a kWh sensor, receipt photo read by **AI Task**.
- Lovelace card `car-costs-card`, loaded by the integration, and the first web app at `/car-costs`.

## 0.1.0

- First version, before the repository was published. Not recorded in detail.
