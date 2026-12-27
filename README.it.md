<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/dark_logo.png"><img src="docs/images/logo.png" alt="Car Costs" width="420"></picture></p>

<p align="center">
  <a href="https://github.com/EdisonACDC/car-costs/releases"><img alt="Download" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FEdisonACDC%2Fcar-costs%2Fbadges%2Fdownloads.json&cacheSeconds=3600&label=Download"></a>
  <a href="https://analytics.home-assistant.io/custom_integrations.json"><img alt="Installazioni attive" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FEdisonACDC%2Fcar-costs%2Fbadges%2Finstalls.json&cacheSeconds=3600&label=Installazioni%20attive"></a>
  <br>
  <sub>I download comprendono anche gli aggiornamenti; le installazioni attive vengono da Home Assistant Analytics (solo chi ha attivato le statistiche).</sub>
</p>

<p align="center">
  <a href="README.md">English</a> · <b>Italiano</b> · <a href="README.de.md">Deutsch</a> · <a href="README.cs.md">Čeština</a>
</p>

<p align="center">
  Quanto ti costa davvero la nuova auto (benzina + corrente) e quanto avresti speso con la vecchia per
  gli stessi km? Car Costs lo calcola ogni giorno e ti dice quando l'acquisto si ripaga.
</p>

<p align="center">
  <a href="https://github.com/EdisonACDC/car-costs/releases/latest"><img src="https://img.shields.io/github/v/release/EdisonACDC/car-costs" alt="Release"></a>
  <a href="https://hacs.xyz/"><img src="https://img.shields.io/badge/HACS-Custom-41BDF5.svg" alt="HACS custom"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/EdisonACDC/car-costs" alt="Licenza"></a>
  <a href="https://ko-fi.com/edisonacdc"><img src="https://img.shields.io/badge/Ko--fi-Support%20on%20Ko--fi-FF5E5B?logo=kofi&logoColor=white" alt="Sostienimi su Ko-fi"></a>
</p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=EdisonACDC&repository=car-costs&category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Apri Home Assistant e l'integrazione Car Costs in HACS"></a>
</p>

<p align="center">
  <img src="docs/images/demo.gif" width="300" alt="Car Costs: foto dello scontrino, modulo compilato, salvato, panoramica aggiornata">
</p>

<p align="center">
  <img src="docs/images/screenshots.png" alt="Schermate di Car Costs, chiaro e scuro: panoramica, registro, grafici, modulo scontrino, tablet">
</p>

<p align="center">
  <img src="docs/images/v053-tankerkoenig-bloccata.png" width="150" alt="Impostazioni: Tankerkönig ha bloccato la chiave, con il motivo e quando si riprova (demo)">
</p>

<p align="center"><sub>0.5.3: chiave bloccata da Tankerkönig, con quando si riprova. Dati demo.</sub></p>

<p align="center">
  <img src="docs/images/v052-estrazione.png" width="150" alt="Mappa: la data dell'estrazione MIMIT (demo)">
  <img src="docs/images/v0522-prezzi-vecchi.png" width="150" alt="Mappa: prezzi con più di due giorni in arancione (demo)">
</p>

<p align="center"><sub>0.5.2: la data dell'estrazione MIMIT · prezzi con più di due giorni in arancione. Dati demo.</sub></p>

<p align="center">
  <img src="docs/images/v051-km.png" width="150" alt="Scheda km (demo)">
  <img src="docs/images/v051-vercelli.png" width="150" alt="Mappa a Vercelli (demo)">
  <img src="docs/images/v051-chiavi-http.png" width="150" alt="Chiavi in http (demo)">
  <img src="docs/images/v051-auto-non-collegata.png" width="150" alt="Auto non collegata (demo)">
</p>

<p align="center"><sub>0.5.1 sul telefono (390×844): scheda km · mappa · chiavi in http · auto non collegata. Dati demo.</sub></p>

<p align="center">
  <img src="docs/images/v050-auto.png" width="150" alt="Scheda Auto">
  <img src="docs/images/v050-spese.png" width="150" alt="Spese">
  <img src="docs/images/v050-mappa.png" width="150" alt="Mappa con i punti di una colonnina">
  <img src="docs/images/v050-registro.png" width="150" alt="Registro">
  <img src="docs/images/v050-avvisi.png" width="150" alt="Impostazioni → Avvisi">
</p>

<p align="center"><sub>0.5.0 sul telefono (390×844): Auto · Spese · Mappa con una colonnina · Registro · Impostazioni → Avvisi. Dati demo.</sub></p>

## Cosa fa

- **Costi Auto nel menu laterale** di Home Assistant: un'app in stile "vetro" che si adatta a telefono,
  tablet e PC, con il tema chiaro o scuro di Home Assistant. Nessun secondo login, nessun add-on.
- **Km** letti dal contachilometri (per esempio l'integrazione **MySkoda**) o dai rifornimenti.
- **Corrente di casa** dal sensore kWh della presa o della wallbox, al prezzo di casa.
- **Rifornimenti e ricariche** a mano, con i servizi, oppure da una **foto dello scontrino**: un'AI lo
  legge, controlli il modulo già compilato e salvi. La foto resta con la voce.
- **Confronto**: per ogni km la vecchia auto consumerebbe `consumo × prezzo carburante` (fisso o da sensore).
- **Costi fissi** annuali (bollo, assicurazione, manutenzione) di entrambe, ripartiti per giorno.
- **Ammortamento**: investimento = prezzo + spese extra − vendita della vecchia auto; % recuperata e data di pareggio prevista.
- **Grafici**: spesa al mese, risparmio cumulato, €/100 km, benzina e corrente.
- **Benzina/diesel, ibrida plug-in o elettrica:** quota di km in elettrico (dai tuoi sensori dei km, oppure
  stimata dal consumo elettrico), consumi e costi per 100 km.
- **Web app per il telefono** (installabile, funziona offline con l'ultimo riepilogo) e la card Lovelace `car-costs-card`.
- **La tua auto:** batteria, ricarica, clima, serratura e posizione dalla tua integrazione auto, con i
  comandi, e ricariche riconosciute da sole.
- Una **mappa** di colonnine e distributori in ogni paese (OpenStreetMap quando i suoi server pubblici rispondono, Open Charge Map con una chiave gratuita facoltativa), con i prezzi dove c'è una fonte nazionale, insieme ai **tuoi prezzi pagati**.
- **Costo reale dei km**, **come è pagata l'auto** (anticipo, rate, maxi rata) e **tessere di ricarica**
  (anche un preset *ADAC e-Charge*), con avvisi per staccare e prima che inizi la penale di sosta.
- **Il QR della colonnina e ⚡ Avvia e paga**, punti di ricarica per codice (DC/AC) con presa, potenza, stato e
  prezzo, **ricevute PDF** e tre modalità: solo le spese, l'auto vecchia o un'auto di riferimento.
- **Km elettrici e a benzina misurati**, con clima e perdite da fermo separati, ricalcolati dallo storico.
- **Avviso rifornimento conveniente** (spento di default): il posto più conveniente vicino all'auto quando
  batteria o serbatoio sono bassi.
- Una **barra in basso** (Auto · Spese · ＋ · Mappa · Registro) e la **ricerca sulla mappa**.
- **EUR, CZK o GBP.** Italiano, tedesco, inglese e ceco, secondo la lingua di Home Assistant.

## Requisiti

- **Home Assistant** 2025.8 o più recente, e [HACS](https://hacs.xyz/) per installare.
- **L'integrazione dell'auto è facoltativa.** Con **MySkoda** (o un'altra) hai i km, la scheda Auto e il costo
  reale dei km; senza, i km vengono da un sensore o dai rifornimenti.
- **Per le foto degli scontrini (facoltativo):** un'entità **AI Task** che legge immagini, per esempio Google
  Gemini con una chiave gratuita.
- **Per i prezzi sulla mappa (facoltativo):** nella maggior parte dei paesi non serve nulla (vedi
  [Paesi e fonti](#paesi-e-fonti)). Il carburante in Germania chiede una
  [chiave API Tankerkönig](https://creativecommons.tankerkoenig.de/) gratuita o l'integrazione Tankerkönig di Home
  Assistant. La mappa in sé non chiede chiavi: le posizioni di colonnine e distributori arrivano ovunque da
  OpenStreetMap; una chiave gratuita [Open Charge Map](https://openchargemap.org/) aggiunge solo dettagli.
  L'integrazione Tankerkönig di Home Assistant si usa solo tramite i suoi sensori: Car Costs non legge mai la sua
  chiave. Con una chiave propria Tankerkönig viene chiesto al massimo una volta ogni 5 minuti.
- **Facoltativi:** una presa o wallbox con sensore kWh; Nabu Casa o un indirizzo esterno per usare l'app del
  telefono fuori casa.

## Installazione

1. **Installa l'integrazione.** In HACS cerca **Car Costs**, aprilo, scegli **Scarica** e riavvia
   Home Assistant.
   *Finché non è nell'elenco predefinito di HACS, o per provare una beta:* apri **⋮ → Repository personalizzati**,
   aggiungi `https://github.com/EdisonACDC/car-costs` come **Integrazione**, poi installa **Car Costs** come sopra.
2. **Aggiungila.** Vai in **Impostazioni → Dispositivi e servizi → Aggiungi integrazione → Car Costs** e
   segui i passi.
3. **Apri "Costi Auto"** dal menu laterale. Il pannello compare da solo.

> **Occhio al nome nel Marketplace.** Se compaiono altri progetti chiamati "Car Costs", scegli quello di
> tipo **Integrazione**, di **EdisonACDC**.

## Configurazione

La prima installazione chiede solo due cose: **🚗 La mia auto** (nome, tipo, valuta, dispositivo dell'auto se c'è,
sensore dei km, data e km alla consegna, menu laterale) e **⚖️ Confronto** (*Cosa vuoi sapere?*, vedi sotto, con i dati
dell'altra auto). Il resto si completa dopo da **Impostazioni → Dispositivi e servizi → Car Costs → Configura**: le
opzioni si aprono su un **menu**, e ogni sezione si apre da sola e si salva con un solo *Invia*, il resto rimane com'è.
Finché mancano i costi annuali, le *Riparazioni* di Home Assistant mostrano *completa i costi fissi*.

<p align="center">
  <img src="docs/images/v0514-opzioni.png" width="300" alt="Il menu delle opzioni: otto sezioni">
  <img src="docs/images/v0514-chiavi-app.png" width="300" alt="Impostazioni nell'app: la scheda Chiavi e fonti, con una chiave inventata">
</p>

1. **🚗 La mia auto**: nome, tipo (benzina/diesel, ibrida plug-in, elettrica), dispositivo dell'auto (MySkoda o qualsiasi
   integrazione auto; una seconda pagina mostra le entità trovate, da controllare o correggere), sensori dei km, dei km
   elettrici e a benzina, batteria utile, efficienza di carica, potenza AC/DC massima, serbatoio, consumo elettrico, km
   e data alla consegna.
2. **⚖️ Confronto**: solo le spese, la vecchia auto o un'auto di riferimento; poi carburante, consumo, prezzo del
   carburante (o un sensore, o Tankerkönig) e prezzo di vendita, oppure il prezzo d'acquisto dell'auto di riferimento.
3. **💶 Acquisto e rate**: prezzo, spese extra (wallbox, immatricolazione…), anticipo, rate, maxi rata e quanto copre
   l'auto vecchia, gli anni su cui ripartire l'acquisto.
4. **📅 Costi fissi**: bollo, assicurazione e manutenzione con la scadenza di ciascuno; quelli dell'altra auto solo se
   confronti; le riparazioni previste della vecchia auto e la perdita di valore della nuova.
5. **⚡ Corrente di casa e scontrini**: prezzo di casa (o un sensore del prezzo), il sensore kWh della presa o della
   wallbox, il prezzo colonnina per kWh, le entità **AI Task** che leggono gli scontrini (e una di riserva).
6. **🔑 Chiavi e fonti**: le chiavi facoltative Tankerkönig e Open Charge Map (nascoste mentre si scrivono, con il link
   per averne una gratuita; vuoto = nessuna chiave) e ogni fonte di prezzi, accesa o spenta, con il suo stato (*ok alle
   06:10*, *chiave OCM non valida*).
7. **🗺️ Mappa e avvisi**: l'indirizzo approssimato dell'auto parcheggiata. QR e avvisi si impostano nell'app.
8. **🖥️ App e menu**: il menu laterale, la valuta, il **costo totale di possesso** in Panoramica.

**Chiavi dall'app.** Un amministratore può anche incollare una chiave nell'app: **Impostazioni → Chiavi e fonti →
Chiavi (facoltative)**: *Incolla*, *Prova* (*✓ chiave valida* o *✗ rifiutata (403)*), *Salva* (scritta nelle opzioni, la
fonte si usa subito, senza riavviare Home Assistant) e *Rimuovi chiave*. La chiave si vede solo come `e82f…3097`, mai
nei log; i telefoni collegati come ospiti non vedono né le chiavi né i campi.

**Le Impostazioni dell'app** sono schede, una aperta alla volta, con un indice di pillole in cima: Auto · Prezzi ·
Tessere · QR colonnine · Avvisi · Chiavi e fonti · Telefoni collegati · Avanzate. Il telefono ricorda l'ultima aperta;
*Cosa c'è in ogni paese* sta in *Chiavi e fonti*, chiuso finché non lo tocchi.

Con più auto aggiungi l'integrazione una volta per auto; il pannello e l'app offrono il selettore dell'auto.

### Cosa vuoi sapere? Tre modalità

<p align="center">
  <img src="docs/images/modes.png" width="820" alt="La panoramica nelle tre modalità: solo le spese, confronto con la vecchia auto, confronto con un'auto di riferimento (dati inventati)">
</p>

- **Solo le spese** (a sinistra): quanto costa l'auto, senza un'altra auto. Speso (in tutto e questo mese), costo
  reale dei km fatti, €/100 km (benzina, elettrico, misto), km fatti e % in elettrico, serbatoio e batteria, la
  **prossima spesa fissa** (bollo, assicurazione o tagliando, dal giorno di scadenza) e la card del pagamento. I
  grafici mostrano la spesa al mese per categoria, i €/100 km nel tempo e i prezzi pagati per L e kWh. Se vuoi, il
  **costo totale di possesso**: energia + costi fissi + acquisto (le rate pagate, oppure il prezzo diviso per gli
  anni in cui pensi di tenere l'auto), al mese e al km. Niente *Risparmiato*, ammortamento o pareggio: i sensori del
  confronto e dell'ammortamento non vengono creati.
- **Confronto con la vecchia auto** (al centro): come prima. Le installazioni precedenti alla 0.5.0b10 restano in
  questa modalità.
- **Confronto con un'auto di riferimento** (a destra): un'auto che non hai avuto, per esempio un diesel medio. La
  panoramica dice *Con quell'auto avresti speso X € (±Y)*. Niente da ripagare, a meno che tu non inserisca un
  prezzo d'acquisto.

La modalità si cambia quando vuoi da **Configura**: nessuna voce si perde, i campi nascosti restano salvati.

**Pagina iniziale.** L'app e il pannello si aprono sulla scheda **Auto** (la prima nella barra in basso), oppure
sulla Panoramica se non c'è un'auto collegata. In **Impostazioni → Pagina iniziale** ogni telefono può scegliere
Auto, Panoramica, Mappa o *Ultima aperta*. Notifiche e link diretti aprono sempre la loro pagina.

## Prezzo al kWh e altri luoghi casa

**Nel modulo di una ricarica** accanto al totale c'è il campo **€/kWh** (nella tua valuta). Scrivi il prezzo e il totale si calcola da solo (kWh × prezzo); scrivi il totale e vedi il prezzo al kWh. Si salva solo il totale. Se viene meno di 0,10 al kWh ti viene chiesta conferma: di solito è il prezzo scritto al posto del totale.

**Altri luoghi che valgono come casa** (Casa mamma, la seconda casa), ognuno con il suo prezzo: *Impostazioni → Prezzi → Altri luoghi casa*. Scegli dove si trova: dov'è l'auto ora, oppure una zona di Home Assistant. Quando l'auto viene vista in carica entro 150 m, la ricarica è salvata come ricarica di casa a quel prezzo, col nome del luogo. La posizione resta in Home Assistant: l'app riceve solo nomi e prezzi.

**Icone.** Quando inserisci o modifichi una ricarica puoi darle un'icona (mamma, amici, famiglia, lavoro, vacanze, altra casa, preferito): nello storico compare al posto di 🏠 o 🔌.

☕ Se ti è utile: [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## Tipo di auto, km elettrici, valuta

- **Km misurati.** Per un'ibrida plug-in con batteria e livello del serbatoio dell'auto (MySkoda e simili) e un
  sensore dei km, ogni aumento dei km viene diviso in base a cosa è sceso: solo la batteria → km elettrici, solo
  il serbatoio → km a benzina, entrambi → in proporzione all'energia. Un calo del serbatoio conta da 3 % e quando
  la lettura successiva lo conferma (l'1–2 % di rumore del sensore non sono litri). Un calo di batteria con i km
  fermi aspetta due ore: se i km arrivano in ritardo era guida, altrimenti è *Clima da fermo* o *Perdite da fermo*
  (al massimo 1,5 kWh al giorno più il clima). I km prima della prima lettura sono una stima, mostrata a parte
  (*4,5 L stimati (computer di bordo) prima del 02/12 · 0 L misurati dopo*). Quando cambiano le regole tutto viene
  ricalcolato dallo storico registrato da Home Assistant; *Impostazioni → Avanzate → Ricalcola dallo storico* lo fa
  a mano.

- **Quota elettrica.** Con i sensori facoltativi *km elettrici* e/o *km a benzina* (per esempio da MySkoda) la
  quota usa i km reali. Il primo valore letto è il punto di partenza (serve il sensore dei km o i km dai
  rifornimenti) e i sensori contano dopo 50 km. Senza, è una stima dal consumo elettrico indicato; un'auto
  elettrica conta come 100 %.
- **Sensori:** km elettrici, km a benzina/diesel, consumo sui km a benzina, consumo elettrico, quota elettrica,
  costo benzina per 100 km a benzina, costo corrente per 100 km elettrici. Per un'auto a benzina/diesel quelli
  elettrici nascono disattivati.
- **Prezzo colonnina:** usato per una ricarica pubblica inserita (o letta dallo scontrino) senza importo.
- **Valuta** (EUR, CZK, GBP): cambia solo unità ed etichette. Gli importi già salvati **non vengono convertiti**.

**Viaggi.** Un viaggio vero è un solo viaggio: col contatore del viaggio dell'auto, altrimenti col sensore di movimento (le soste sotto un'ora senza ricarica ci restano dentro), altrimenti con le sole letture, con gli orari segnati ≈. Le località di partenza e arrivo compaiono se è attivo *mostra l'indirizzo approssimato dell'auto* (la posizione, arrotondata a circa 100 m, va a OpenStreetMap; casa mai). I km aspettano che serbatoio e batteria dicano con cosa sono stati fatti.

☕ [ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)

## La tua auto e la mappa

<p align="center">
  <img src="docs/images/car-map.png" alt="Schede Auto e Mappa, chiaro e scuro (dati inventati su una mappa di prova disegnata)">
</p>

<p align="center">
  <img src="docs/images/map-pc.png" width="820" alt="La mappa su PC con l'elenco accanto (dati inventati)">
</p>

<p align="center">
  <img src="docs/images/payment.png" width="480" alt="Come è pagata l'auto, chiaro e scuro (dati inventati)">
</p>

- **Collega l'auto.** Nella sezione *🚗 La mia auto* scegli il dispositivo dell'auto, di qualsiasi integrazione auto.
  Costi Auto trova le sue entità per dominio e classe (batteria, stato di carica, potenza, autonomie, carburante,
  posizione, clima, interruttore di ricarica, limite di carica, serratura, clacson e luci, porte e finestrini,
  immagine). Il passo dopo elenca ciò che ha trovato; ogni ruolo si può cambiare o svuotare. Senza dispositivo non
  compare nulla di nuovo.
- **Scheda Auto:** immagine, anello della batteria con il limite, avvio/stop e limite di ricarica, autonomie,
  clima e sbrinamento finestrini, serratura e porte o finestrini aperti, blocca/sblocca, clacson e luci,
  posizione. Nel pannello si aggiorna in diretta; sul telefono ogni 30 secondi. Avviare o fermare la ricarica,
  sbloccare e suonare chiedono conferma. Se la serratura vuole un codice (S-PIN) c'è il campo: il codice va
  all'auto e **non viene mai salvato**.
- **I telefoni** la possono solo leggere, a meno che non dai il permesso **Comandare l'auto** (spento di
  partenza). Un telefono può mandare solo i comandi di una lista fissa, mai un servizio di Home Assistant. Il
  registro attività dice chi ha fatto cosa.
- **Ricariche riconosciute da sole** (servono stato di carica e % batteria): kWh ≈ (% finale − % iniziale) ×
  capacità utile (predefinita 19,7 kWh; metti la tua). A casa, con il sensore sulla presa, non si aggiunge nulla:
  la conta già il sensore. A casa senza sensore è una ricarica di casa. Altrove è una ricarica pubblica **da
  confermare**, al tuo prezzo colonnina (0 se non l'hai indicato). Una notifica propone *Aggiungi scontrino* /
  *Va bene così*, ai telefoni scelti in *Notifica le richieste a*. Se inserisci la stessa ricarica a mano o dallo
  scontrino (stesso giorno, kWh entro il 10 %) la completa invece di aggiungerne una seconda. È una stima: le
  perdite di ricarica non ci sono.
- **Scheda Mappa:** colonnine e distributori entro 5, 10 o 25 km dall'auto o da casa, il più economico
  evidenziato, *Naviga* (Apple o Google Maps) e *Registra qui*.
  - **Colonnine e distributori** arrivano da fonti ufficiali aperte, scelte in base al paese dell'auto o di
    casa (vicino a un confine, entrambi): vedi [Paesi e fonti](#paesi-e-fonti). Ogni stazione mostra paese,
    fonte, valuta e ora del prezzo. Il prezzo compare solo se pubblicato.
  - **Prezzi visti da me:** quanto hai pagato a una colonnina, con la data.
  - **Su tablet o PC** la mappa è a tutta altezza con l'elenco a fianco, e i due si seguono; sul telefono ⛶ la
    apre a schermo intero. I segnaposti vicini diventano uno con il numero; verde il più economico, rosso il più caro.
  - **Prezzi:** ora dell'ultimo aggiornamento e ↻; si aggiornano da soli mentre la scheda è aperta (colonnine
    15 minuti, carburante 5). Ordine per prezzo o distanza, *solo libere*, *compatibili con la mia auto*. Un prezzo pagato a una
    stazione senza posizione viene abbinato dal nome, oppure lo metti sulla mappa con un tocco. Carburante:
    Daten: Tankerkönig / MTS-K, CC BY 4.0.
- **Foto scontrino** nei moduli di rifornimento e ricarica (compila solo i campi vuoti); aggiungi, cambia o togli
  la foto di una voce salvata.
- **Azzera ricariche di casa** (Impostazioni nel pannello, amministratori): cancella kWh e costo contati dal
  sensore di casa, tutto o da una data. Le voci inserite a mano restano.
- **Dov'è l'auto:** le integrazioni auto di solito mandano la posizione solo a parcheggio avvenuto. La card dice
  *Parcheggiata qui alle HH:MM*; entro 150 m da casa è *A casa* (anche se la zona casa è più piccola). Se l'auto
  si muove (sensore di movimento) o un viaggio è finito dopo, scrive *In viaggio – ultima posizione di parcheggio
  alle HH:MM*; se i km salgono o la serratura cambia ma la posizione no, avvisa che non è ancora aggiornata.
  **↻ Aggiorna posizione** è lo stesso comando di aggiornamento (al massimo ogni 10 minuti); **Apri in Mappe** apre
  Apple o Google Maps. L'**indirizzo approssimato** si accende nella sezione *🗺️ Mappa e avvisi* (spento all'inizio).
- **Posti delle voci:** un rifornimento o una ricarica di oggi fuori casa prende la posizione dell'auto (o, se non
  c'è, quella del telefono, se la permetti). In una voce, **📍 Metti sulla mappa**: tocca il punto, *Usa la mia
  posizione* o scegli una stazione dell'elenco. Una stazione senza posizione viene cercata dal nome in
  OpenStreetMap (Nominatim); la voce poi chiede *È questo il posto?* In mappa, **I miei prezzi** elenca quello che
  hai pagato, con o senza posizione.
- **Cosa esce da casa** quando apri queste schede: le coordinate dell'area arrotondate a circa 1 km e il raggio
  (ai servizi di colonnine e carburante che chiedono per zona; la maggior parte delle fonti nazionali non riceve nulla, vedi Privacy) e le tessere di mappa guardate (a OpenStreetMap, scaricate da Home
  Assistant, non dal telefono). Per una voce la cui stazione non ha posizione, **il nome e la città della stazione
  come scritti nella voce** vanno a Nominatim (una volta, al massimo una richiesta al secondo). Nessun dato
  dell'auto, posizione o importo (a parte l'*indirizzo approssimato*, se lo accendi). *Naviga* apre Apple o Google Maps.

- **Quanto è vecchio lo stato:** la card Sicurezza dice l'ora dei dati dell'auto (il sensore *ultimo
  aggiornamento*). Oltre 15 minuti avvisa e offre **↻ Aggiorna stato**, che risveglia l'auto al massimo una volta
  ogni 10 minuti. Bagagliaio, cofano, porta o finestrino aperto sono scritti in rosso.

### Cercare un posto prima di partire

In alto nella mappa, **Cerca un luogo o un indirizzo** propone i posti mentre scrivi. Ne scegli uno e la mappa va lì: segnaposto 📍 *Destinazione*, colonnine e distributori entro 5, 10 o 25 km dalle fonti di **quel** paese
(OpenStreetMap ovunque, prezzi dove c'è una fonte nazionale, vedi sotto), distanze dalla destinazione, stessi ordinamenti e filtri. 🚙 *Auto* · 🏠 *Casa* · 📍 *Destinazione* passano dall'uno all'altro.
**Portami qui** apre con la navigazione l'app scelta in *Impostazioni → QR delle colonnine → Apri in Mappe con* (Apple Maps, Google Maps, Waze; predefinita: Apple sui dispositivi Apple, altrimenti Google); **Salva come preferita** tiene una colonnina. Le ultime 5 destinazioni e le preferite restano solo in quel telefono o browser, e si possono cancellare.

### Il QR della colonnina e ⚡ Avvia e paga

Molte colonnine si pagano senza tessera, dal QR sulla colonnina (Apple Pay, PayPal, carta sulla pagina dell'operatore). Quando l'auto è parcheggiata entro 50 m da una colonnina della mappa, o il telefono è lì, e non c'è un QR salvato, la app propone di scansionarlo: un tocco apre la fotocamera dentro la app e il QR letto viene salvato su quella colonnina (uno per punto di ricarica). Da lì **⚡ Avvia e paga** — sulla mappa, nella card *Auto* e nella notifica d'arrivo — apre quel link nel browser del telefono, oppure in quello scelto in *Apri i pagamenti con* (Chrome, Safari, Firefox, Edge; salvato per telefono). Se quel browser non si apre, la app lo dice una volta e poi usa il link normale. Car Costs non paga e non vede i dati della carta; la ricevuta si unisce alla ricarica come sempre.
I QR falsi sulle colonnine sono una truffa nota: si salvano solo link https, il dominio è sempre mostrato, un dominio sconosciuto o un link senza l'ID della colonnina si salva solo dopo un avviso, e un QR con un altro dominio non sostituisce mai quello salvato senza chiedere. I link restano nel tuo Home Assistant; *Impostazioni → QR delle colonnine* li elenca (Rimuovi, Scansiona di nuovo) e ha le opzioni e il raggio. La fotocamera vuole https (Nabu Casa o indirizzo esterno); altrimenti scegli una foto del QR. Una foto della galleria viene esaminata a più dimensioni e a pezzi (anche un adesivo piccolo in una foto da 12 MP); se non si trova il QR, *Incolla il link* accetta il link come testo, con gli stessi controlli. Com'è andata (letto, nessun QR, immagine non leggibile) viene scritto nel registro di Home Assistant, mai la foto.

### Punti di ricarica AC e DC

**Dati dalla pagina del QR (m8mit / has·to·be).** Per i QR che hai scansionato di operatori su quella piattaforma, Home Assistant legge dalla stessa API pubblica della pagina dell'operatore presa, potenza, AC o DC, prezzo al kWh e stato del punto (*🟢 libero dalle 11:40*, *🔵 in carica*, *🔴 occupato*, *⚫ fuori servizio*). Lo fa solo alla scansione, quando apri la colonnina o prima di *Avvia e paga*, al massimo ogni 5 minuti per colonnina (i prezzi una volta al giorno), e invia solo l'ID del punto. Se la pagina non risponde si usa quello che era salvato. La scheda confronta AC e DC (*AC 0,35 €/kWh · DC 0,49 €/kWh – in AC risparmi 29 %*) con il tempo fino all'80 %. Se tocchi *Avvia e paga* su un punto libero mentre l'auto è collegata a un altro punto della stessa colonnina, la app chiede *La tua auto sembra collegata al punto CS0002 · 1 (CCS). Aprire quello?* Si spegne in *Impostazioni → QR delle colonnine → Dati del punto dalla pagina del QR*.

Il tipo di presa viene solo da dati certi: una fonte con l'ID del punto, la tua risposta, o una ricarica lì più veloce di quanto l'auto carica in AC. Il numero del punto (`*1`, `*2`) non lo dice: dopo una scansione la app chiede una volta *Questo punto è: CCS (DC) · Type 2 (AC)*, e il **⋯** di ogni punto ha *Cambia tipo presa*. I punti non ancora certi stanno in *Tipo presa da confermare*.

Una colonnina ha di solito più punti, ognuno con il suo codice (EVSE ID, ad esempio `DE*ABC*E1234CS0002*01`) stampato sull'adesivo e nel QR: un cavo CCS (DC) e una presa Type 2 (AC). Toccando la colonnina sulla mappa, il fumetto e il foglio mostrano i punti in due gruppi, **⚡ DC veloce** e **🔌 AC**: codice corto come sull'adesivo (`CS0002 · 01`), presa, potenza e quanto ne prende la tua auto (*per te 11 kW*), stato (libero, occupato, non noto), prezzo (pubblico, quanto hai pagato tu su quel punto, le tue tessere), stato del QR e il suo pulsante: **⚡ Avvia e paga** o **📷 Scansiona QR**. Prima i punti compatibili e liberi, DC in alto se l'auto lo supporta, con la stima *≈ 25 min per arrivare all'80 %* (livello attuale, capacità utile, potenza effettiva). La potenza AC e DC dell'auto si imposta in *La mia auto* (11 kW AC e 50 kW DC se non cambiata; 0 = niente DC). Un'ibrida plug-in non carica per forza solo in AC: il filtro è *Compatibili con la mia auto* (Type 2 e CCS).

Un QR con il codice del punto viene assegnato da solo a quel punto; un QR di tutta la colonnina, senza numero del punto, resta sulla colonnina e serve tutti i suoi punti: mentre carichi la app chiede *quale punto?*. Il punto usato viene salvato con la ricarica (anche dal PDF della ricevuta) e la colonnina mostra *Ultima volta: CS0002 · 01 il 14/11, 0,52 €/kWh*. La notifica d'arrivo propone il punto che usi di solito e gli altri liberi. Lo stesso codice nelle diverse fonti (MobiData BW/AFIR, Ladesäulenregister, ricevute) è lo stesso punto. Sulla mappa, il **⋯** di un punto con **QR ✓** offre *📷 Scansiona di nuovo* e *Rimuovi QR*; se *Avvia e paga* non funziona (torni entro pochi secondi, o un 404), l'app chiede *Il QR è cambiato?*.

Dopo la scansione resta aperta una schermata fino a OK: **✓ QR salvato – stazione · CS0002 · 01 · CCS 50 kW**, con
**⚡ Avvia e paga ora**; poi si apre il foglio della stazione con quel punto evidenziato e il suo **QR ✓**. Se il QR
era già salvato lo dice (*Questo QR era già salvato (CS0002 · 01, dal 05/12)*). In cima al foglio, *3 di 4 punti con
QR*. Se la fonte conosce i punti di una stazione ma non i loro codici, i codici dei tuoi QR e delle tue ricevute li
nominano (e quello che manca, dagli altri), così ogni punto mostra il suo codice e il suo QR; i QR di una stazione si
trovano per codice del punto (`*1` = `*01`), per codice della stazione o per vicinanza (entro 30 m, o 50 m con lo
stesso gestore).

### Ricariche rilevate e scontrini

Con l'auto collegata, una ricarica fuori casa compare da sola, **da confermare**. I kWh sono stimati dalla batteria: (fine − inizio) × capacità utile ÷ efficienza di carica (90% se non impostata). Un prezzo è usato solo se è noto (quanto hai pagato lì, o quello pubblicato dalla colonnina); altrimenti la voce è senza costo e non conta finché non lo inserisci. Salvando lo scontrino lo stesso giorno viene proposto di aggiornare quella voce, così resta una sola. Lo scontrino può essere una foto o un **PDF**; il PDF viene letto dal tuo AI Task e non conservato. Nel foglio **+**, *📄 Carica ricevuta PDF* prende la ricevuta arrivata per email (su iPhone: apri l'email → tocca il PDF → Condividi → Salva su File, poi scegli il file); su Android, *Condividi → Costi Auto* dall'app di posta la manda direttamente all'app. Una voce ha *📄 Allega PDF*; una ricevuta già registrata viene segnalata, mai aggiunta due volte.

### La mappa sul telefono

Una sola riga: la ricerca, con a destra i **Filtri** (⚙︎, con il numero delle scelte diverse dal solito), e sotto una riga sottile che dice cosa è mostrato. Nei **Filtri**: raggio, colonnine e distributori, carburante, *Tutte / Solo con prezzo / Solo libere / Compatibili con la mia auto*, ordine; *Applica* li prende e restano salvati su quel telefono.
La mappa ha lo schermo; auto, casa e destinazione sono pulsanti rotondi sopra. L'elenco è un foglio sul bordo basso: chiuso mostra la stazione più economica, tirato a metà qualche riga, tirato tutto l'elenco completo. I prezzi vicini diventano un gruppo che dice da quale prezzo (*21 · da 0,34 €*). Su PC o tablet l'elenco resta a fianco della mappa.

### Paesi e fonti

I **distributori con i prezzi** arrivano dalle fonti nazionali qui sotto, **senza alcuna chiave** (Germania: la
chiave gratuita di Tankerkönig). Le **colonnine** arrivano da [OpenStreetMap](https://www.openstreetmap.org/)
tramite i server pubblici Overpass, quando rispondono (sono gratuiti e a volte fermi o occupati), e da
[Open Charge Map](https://openchargemap.org/) con la tua **chiave gratuita (facoltativa, consigliata dove non
c'è una fonte nazionale delle colonnine, es. Italia, Spagna, Portogallo)**. Dove un paese pubblica il proprio
registro delle colonnine, si usa anche quello.

<p align="center">
  <img src="docs/images/v051-vercelli.png" width="200" alt="La mappa a Vercelli: colonnine da OpenStreetMap, prezzi carburante MIMIT (dati demo)">
  <img src="docs/images/v051-fonti.png" width="200" alt="Impostazioni: cosa c'è in ogni paese (dati demo)">
</p>

| Paese | Distributori | Colonnine | Chiave |
|---|---|---|---|
| Germania | prezzo ✓ [Tankerkönig](https://creativecommons.tankerkoenig.de/) con la tua chiave gratuita o l'integrazione di Home Assistant; senza: posizione ✓ (OpenStreetMap), senza prezzo | posizione ✓ (OpenStreetMap, [MobiData BW](https://www.mobidata-bw.de/), [Ladesäulenregister](https://www.bundesnetzagentur.de/DE/Fachthemen/ElektrizitaetundGas/E-Mobilitaet/Ladesaeulenkarte/start.html) della Bundesnetzagentur) · prezzo ✓ dove pubblicato · stato ✓ (MobiData BW) | chiave gratuita Tankerkönig per i prezzi del carburante · chiave Open Charge Map facoltativa |
| Italia | prezzo ✓ [MIMIT Osservaprezzi](https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-prezzi-praticati-e-anagrafica-degli-impianti) (l'estrazione del giorno prima, esce tra le 8 e le 10: letta ogni mattina, con la data mostrata) | posizione ✓ (OpenStreetMap) · prezzo – · stato – | distributori: nessuna · colonnine: chiave Open Charge Map (gratuita, facoltativa) per averne di più |
| Francia | prezzo ✓ [Prix des carburants](https://www.data.gouv.fr/datasets/prix-des-carburants-en-france-flux-instantane-v2-amelioree) (circa ogni 10 minuti) | posizione ✓ (OpenStreetMap, [registro IRVE](https://www.data.gouv.fr/datasets/beta-bases-nationales-des-points-de-recharge-pour-vehicules-electriques-en-france-irve)) · prezzo solo come testo del gestore · stato – | distributori: nessuna · colonnine: chiave Open Charge Map (gratuita, facoltativa) per averne di più |
| Spagna | prezzo ✓ [servizio del Ministero](https://datos.gob.es/es/catalogo/e05068001-precio-de-carburantes-en-las-gasolineras-espanolas) (ogni 30 minuti) | posizione ✓ (OpenStreetMap) · prezzo – · stato – | distributori: nessuna · colonnine: chiave Open Charge Map (gratuita, facoltativa) per averne di più |
| Portogallo (continente) | prezzo ✓ [DGEG](https://precoscombustiveis.dgeg.gov.pt/) | posizione ✓ (OpenStreetMap) · prezzo – · stato – | distributori: nessuna · colonnine: chiave Open Charge Map (gratuita, facoltativa) per averne di più |
| Paesi Bassi | posizione ✓ (OpenStreetMap) · prezzo – | posizione ✓ (OpenStreetMap, [NDW](https://opendata.ndw.nu/)) · prezzo ✓ · stato ✓ (NDW) | distributori: nessuna · colonnine: chiave Open Charge Map (gratuita, facoltativa) per averne di più |
| Finlandia | posizione ✓ (OpenStreetMap) · prezzo – | posizione ✓ (OpenStreetMap, [Digitraffic](https://www.digitraffic.fi/en/road-traffic/afir/)) · prezzo ✓ dove pubblicato · stato – | distributori: nessuna · colonnine: chiave Open Charge Map (gratuita, facoltativa) per averne di più |
| Austria, Belgio, Cechia, Danimarca, Lussemburgo, Polonia, Slovenia, Svizzera e altrove | posizione ✓ (OpenStreetMap) · prezzo – (i tuoi prezzi pagati) | posizione ✓ (OpenStreetMap) · prezzo – · stato – | distributori: nessuna · colonnine: chiave Open Charge Map (gratuita, facoltativa) per averne di più |

- **Facoltativo, più dettagli:** [Open Charge Map](https://openchargemap.org/) con la tua chiave gratuita
  aggiunge colonnine e dettagli ovunque. Se rifiuta la chiave l'app lo dice con il link per crearne una nuova; la
  mappa funziona comunque.
- **Prima da car-costs-data (0.5.2):** una volta a settimana la repository
  [car-costs-data](https://github.com/EdisonACDC/car-costs-data) prende colonnine e distributori d'Europa
  dagli estratti OpenStreetMap di Geofabrik, con i punti di Open Charge Map in CC BY 4.0, e pubblica quadrati
  di 2° nella sua release `data`. L'integrazione scarica solo i quadrati attorno alla mappa, senza chiave: i
  punti di Open Charge Map si vedono anche senza una chiave propria. Overpass viene chiesto solo dove quei
  quadrati non hanno niente.
- **Se Overpass non risponde** e non c'è niente in memoria, la mappa scrive *Colonnine OSM non disponibili adesso,
  riprovo tra poco* e richiede da sola; Open Charge Map e le fonti nazionali si vedono comunque.
- **OpenStreetMap tramite Overpass** (servizio pubblico gratuito, usato con rispetto): una sola richiesta per
  tutto il cerchio (al massimo 25 km, colonnine e distributori insieme), solo quando si apre la mappa o ne
  cambia il centro, mai mentre la trascini; la risposta resta 7 giorni in quadrati di 0,1° nella memoria di Home
  Assistant e serve a tutti i telefoni; al massimo circa 30 richieste l'ora. Se un'istanza è occupata si prova
  l'altra (`overpass-api.de`, `overpass.private.coffee`), poi si usa quanto conservato. Una colonnina che ha
  anche una fonte nazionale (40 m, stesso gestore) compare una volta sola, con prezzo e stato della fonte
  nazionale e le prese di OpenStreetMap dove l'altra non le ha.
- **Licenze:** Tankerkönig CC BY 4.0; MIMIT IODL 2.0; Francia Licence Ouverte 2.0; Spagna riuso citando la
  fonte; DGEG uso libero citando fonte e ora; NDW CC0 1.0; Digitraffic CC BY 4.0; MobiData BW per insieme di
  dati; OpenStreetMap ODbL; Open Charge Map per fornitore.

- **Non usata:** la calcolatrice prezzi di E-Control (Austria): il gestore dice che le app di terzi non possono
  usarla. I punti di accesso che chiedono registrazione non sono interrogati (per esempio
  [ladestellen.at](https://www.ladestellen.at/) in Austria e la Mobilithek in Germania).
- **Le fonti si spengono** nelle opzioni, sezione *🔑 Chiavi e fonti*; accanto a ognuna c'è il suo stato. Nelle
  *Impostazioni* dell'app c'è l'elenco con le attribuzioni.
- **I file di un intero paese** (Italia, Paesi Bassi, Finlandia, colonnine francesi, Portogallo l'elenco delle
  province spagnole e il registro tedesco delle colonnine: circa 55 MB, controllato una volta al giorno e scaricato solo se è nuovo) sono scaricati in sottofondo nella cartella `car_costs_cache` della configurazione, mai più
  spesso del necessario; la prima volta può volerci un minuto. Se una fonte non risponde si vede l'ultimo dato
  buono con la sua ora. I file francesi e olandesi occupano circa 30 MB l'uno (fino a 200 MB durante la lettura).
- I prezzi sono nella valuta della fonte; nessuna conversione.

### Tessere di ricarica

- **Impostazioni → Tessere di ricarica** (app e pannello): nome, canone mensile, prezzo al kWh AC e DC sulla rete
  propria e presso altri gestori, nomi di quella rete e, se c'è, penale di sosta al minuto dopo alcuni minuti
  gratis. Un modello (*ADAC e-Charge*: rete propria Aral pulse / bp pulse 0,55, altri 0,75, nessuna penale) è solo
  un punto di partenza da cambiare: controlla la tua tariffa. Nessun prezzo è scritto nel calcolo.
- **Ricarica con tessera:** tessera, rete propria o altro gestore (proposto dalla colonnina), AC o DC, minuti
  collegato. Il costo è kWh × quel prezzo, più la penale se impostata. Un totale scritto a mano resta; il totale
  dello scontrino vince. Il canone entra nei costi del mese e scala il risparmio; nei Grafici vedi per tessera
  kWh, costo, prezzo al kWh e per 100 km elettrici.
- Ogni tessera ha l'interruttore **Attiva** (spenta: non compare in mappa, calcoli e avvisi). Le ricariche
  riconosciute partono da *Nessuna tessera*, un totale pagato non viene sostituito, e la ricarica dice quanto
  sarebbe costata con la tessera. Dove nessuna fonte ha una colonnina, la ricarica diventa un punto tuo a cui
  l'app chiede il nome.
- **Sulla mappa** ogni colonnina mostra quanto chiede ogni tessera accanto al prezzo pubblico e l'elenco è
  ordinato per il modo più economico. Dove non c'è un prezzo pubblico si vede il tuo. Lì puoi impostare la penale
  di quella colonnina.
- **Notifiche** (serve un'auto collegata con stato di ricarica e posizione): quando una ricarica fuori casa finisce
  e l'auto è ancora collegata, *stacca l'auto*; se la tessera che usi di solito lì ha una penale, un avviso dieci
  minuti prima e uno quando inizia.
- Se una fonte delle colonnine non risponde viene richiesta di nuovo (tre volte, poi dopo un minuto) e si mostra
  l'ultima risposta buona con la sua ora.

### Avviso rifornimento conveniente

*Impostazioni → Avvisi* (nel pannello di Home Assistant, per gli amministratori; spento di default). Scegli il
tipo (batteria, benzina, batteria + benzina, diesel; viene proposto quello adatto alla tua auto), le soglie
(batteria 20 %, serbatoio 25 %), il raggio dall'auto (1–10 km, 3 di default) e i telefoni
(`notify.mobile_app_…`). Quando un livello scende sotto la soglia e c'è un posto entro il raggio, **una sola**
notifica indica il più conveniente: per la corrente il prezzo reale per la tua auto (AC fino alla sua potenza AC,
DC fino alla sua potenza DC, tessere attive e penali comprese, e casa se costa meno), per benzina o diesel il
prezzo di adesso; per un'ibrida plug-in entrambe le righe. Pulsanti: *Portami qui*, *Apri in Car Costs*, *Avvia
e paga* se il punto ha un QR salvato. Mai durante la ricarica, al massimo una ogni 3 ore per tipo, di nuovo solo
10 punti più in basso o a più di 5 km, e ore di silenzio facoltative (22–7). La posizione dell'auto arriva dalla
sua integrazione (MySkoda: dopo l'apertura o la chiusura dell'auto), quindi l'avviso arriva da fermi, non durante
la guida.

## Cosa entra nell'ammortamento

**Speso** sono i soldi usciti. Il confronto con la vecchia auto e l'ammortamento usano il **costo reale dei km
fatti**: l'energia davvero consumata, al prezzo medio che hai pagato. Quella ancora in serbatoio o in batteria è
mostrata a parte.

- **Il serbatoio non è mai presunto pieno.** Il punto di partenza è la prima lettura reale del sensore di
  livello (vale anche lo storico di Home Assistant), oppure un livello precedente scritto da te in un
  rifornimento (*Serbatoio dopo (%)*).
- Da lì: consumato = comprato dopo + (livello di allora − livello ora) × capacità del serbatoio (45 L, cambiala
  in *La mia auto*). Non serve mai il pieno completo. Per la corrente lo stesso con livello e capacità utile
  della batteria.
- I km prima del punto di partenza sono una stima: consumo medio del computer di bordo (generale, altrimenti
  media degli ultimi viaggi), altrimenti la media misurata dopo, altrimenti quanto comprato prima.
- Il consumo medio benzina di un'ibrida plug-in copre già tutti i km, quindi per quelli prima della prima lettura
  della batteria non si aggiunge corrente. Un'elettrica lì non conta mai più di quanto ha caricato.
- Senza contatori dei km la quota elettrica segue l'energia consumata (kWh contro litri), oppure «non misurata».
- Benzina o diesel senza sensore: tra due rifornimenti con il livello scritto a mano. Altrimenti il comprato
  conta come consumato.
- La Panoramica dice per ogni numero da dove viene: misurato, stima computer di bordo o presunto.

| Incluso | Non incluso |
|---|---|
| Rifornimenti e ricariche registrati, più la ricarica a casa letta dalla presa | Interessi di un prestito |
| Per gli stessi km: il carburante che avrebbe usato la vecchia auto | Parcheggi, pedaggi, multe |
| Bollo, assicurazione e manutenzione annuali di entrambe, per giorno | Gomme o guasti che non sono nei costi annuali |
| Facoltativi: riparazioni previste della vecchia, perdita di valore della nuova | La svalutazione della vecchia dopo che l'hai venduta |
| Investimento = prezzo d'acquisto + spese extra − vendita della vecchia | |

I campi facoltativi sono vuoti di partenza e valgono 0. La Panoramica lo riassume in *Cosa è incluso*.

### Come è stata pagata l'auto

Il passo facoltativo **Pagamento** (e la card in Panoramica e Grafici): anticipo, quota pagata con l'auto
vecchia, rate, prima data (se vuota, un mese dopo la data di inizio), maxi rata e quota coperta dall'auto
vecchia. Le rate risultano pagate quando arriva la loro data. La card mostra i soldi tuoi usciti finora accanto
al risparmio; l'ammortamento resta sull'investimento totale. Ricevi un avviso se le cifre non fanno prezzo +
spese extra (metti lì gli interessi) o il prezzo di vendita dell'auto vecchia. Nessun IBAN o numero di
contratto viene chiesto o salvato. L'azione `car_costs.set_payment_plan` imposta gli stessi campi in un colpo.

## Privacy

**Resta nel tuo Home Assistant:** voci, importi, dati dell'auto, piano di pagamento, tessere di ricarica, foto
degli scontrini (`/media/car_costs`) e telefoni collegati (i token solo come hash). Non esiste un account, un
server o statistiche di Car Costs.

**Esce da casa tua, e solo quando usi quella funzione:**

| Verso | Cosa | Quando |
|---|---|---|
| [MobiData BW](https://www.mobidata-bw.de/) / [Open Charge Map](https://openchargemap.org/) | le coordinate della zona arrotondate a circa 1 km e il raggio (a Open Charge Map anche la tua chiave) | scheda Mappa, colonnine in Germania / dove manca una fonte nazionale (Open Charge Map in entrambi i casi) |
| [Tankerkönig](https://creativecommons.tankerkoenig.de/) / [data.economie.gouv.fr](https://data.economie.gouv.fr/) | la stessa zona arrotondata e il raggio (a Tankerkönig anche la tua chiave) | scheda Mappa, distributori in Germania con la tua chiave / in Francia |
| Ministero spagnolo | i numeri delle province vicine, nessuna coordinata | scheda Mappa, distributori in Spagna |
| MIMIT, DGEG, NDW, data.gouv.fr, Digitraffic, Bundesnetzagentur | nulla su di te o sulla posizione: si scarica il file dell'intero paese | scheda Mappa, in quel paese o vicino |
| Tasselli [OpenStreetMap](https://www.openstreetmap.org/) | i riquadri di mappa guardati (scaricati da Home Assistant, non dal telefono) | schede Auto e Mappa |
| GitHub (release `data` di [car-costs-data](https://github.com/EdisonACDC/car-costs-data)) | i nomi dei quadrati di 2° attorno alla mappa (ad esempio `n44_e008`), nient'altro | scheda Mappa, al massimo una volta a settimana per quadrato, l'indice ogni 6 ore |
| [Overpass API](https://overpass-api.de/) (OpenStreetMap; `overpass.private.coffee` se è occupato), solo se GitHub non ha niente | un riquadro attorno alla zona, in quadrati di 0,1° (circa 11 km), e la richiesta di colonnine e distributori | scheda Mappa, al massimo una volta alla settimana per zona |
| [Nominatim](https://nominatim.openstreetmap.org/) | nome e città del distributore come scritti in una voce | da solo, per un distributore scritto in una voce senza posizione; prima lo cerca tra le colonnine o pompe intorno a casa (righe sopra) |
| [Nominatim](https://nominatim.openstreetmap.org/) | la posizione dell'auto parcheggiata (circa 10 m) e la lingua | solo se accendi *indirizzo approssimato* (spento all'inizio), per un parcheggio lontano da casa; ogni posto è chiesto una volta |
| [Photon](https://photon.komoot.io/) (komoot) | quello che scrivi nella ricerca (almeno 3 lettere) e una lingua; nessuna posizione e nessun indirizzo di casa | solo mentre scrivi lì; al massimo una richiesta al secondo, risposte tenute in memoria un giorno, niente scritto su disco |
| La pagina del gestore della colonnina (m8mit / has·to·be) | solo l'ID del punto (ad es. `CS0002` e il suo numero) di un QR che hai scansionato | alla scansione, quando apri quella colonnina, prima di *Avvia e paga* e con *Aggiorna dati colonnine adesso*; al massimo ogni 5 minuti |
| L'AI che hai scelto | la foto dello scontrino e l'istruzione per leggerla | quando fai la foto di uno scontrino |

*Naviga* apre Mappe di Apple o Google Maps con la posizione del distributore. Non vengono chiesti IBAN, numeri
di contratto o targhe.

## Attribuzioni

- Mappa: © contributori [OpenStreetMap](https://www.openstreetmap.org/copyright); ricerca con Nominatim; suggerimenti mentre scrivi con [Photon](https://photon.komoot.io/) (komoot) sugli stessi dati (le [regole di Nominatim](https://operations.osmfoundation.org/policies/nominatim/) vietano il completamento automatico).
- Colonnine e distributori in ogni paese: © contributori [OpenStreetMap](https://www.openstreetmap.org/copyright), [ODbL](https://opendatacommons.org/licenses/odbl/), tramite l'[API Overpass](https://overpass-api.de/).
- Colonnine e carburante: le fonti di [Paesi e fonti](#paesi-e-fonti), citate sulla mappa e nelle impostazioni
  dell'app. Carburante in Germania: Daten: [Tankerkönig](https://creativecommons.tankerkoenig.de/) / MTS-K,
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Italia: Fonte: MIMIT, IODL 2.0. Francia: Licence
  Ouverte 2.0. Registro tedesco delle colonnine: Bundesnetzagentur.de, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Finlandia: Source: Fintraffic / digitraffic.fi, license CC 4.0 BY (adattato).

## Lingua

Car Costs usa la lingua di Home Assistant, senza scegliere nulla. Pannello e card seguono la lingua del profilo
dell'utente e cambiano subito. L'app sul telefono (senza account), le notifiche e il menu laterale seguono
**Impostazioni → Sistema → Generale → Lingua**; il telefono prende il cambio al successivo contatto con Home
Assistant. Date, numeri e valuta seguono la stessa lingua. Le altre lingue vedono l'inglese. Nelle impostazioni
dell'app puoi comunque forzare una lingua su un dispositivo.

## AI per gli scontrini

Fotografa lo scontrino con **＋ → 📷 Scontrino**: la foto va all'entità **AI Task** che hai scelto, che
restituisce data, distributore, litri o kWh e totale. Vedi il modulo già compilato, con i campi
mancanti in rosso, e premi **Salva**.

- **Gratis**: Google Gemini, con una chiave gratuita da [Google AI Studio](https://aistudio.google.com/apikey),
  aggiunta con l'integrazione *Google Generative AI* di Home Assistant.
- Anche **OpenAI**, **Anthropic** oppure **Ollama** con un modello vision.
- **Cosa si manda**: solo la foto dello scontrino e l'istruzione di leggerlo. Nient'altro della tua casa.
  La foto resta in `/media/car_costs` e si cancella con la voce; le foto che non finiscono in nessuna
  voce si cancellano dopo 24 ore (non quelle in attesa di essere lette).
- Senza AI l'app ti chiede di compilare il modulo a mano.
- **Se il servizio è occupato** (503, 429, timeout) l'app riprova dopo 2, 5 e 12 secondi; puoi scegliere un
  **AI Task di riserva**. Se non riesce ancora: **Riprova** con la stessa foto o **Inserisci a mano**. Una foto non
  ancora letta resta nel menu **＋** finché la salvi o la scarti (le ultime 5).

## App sul telefono

Il telefono **non** ha bisogno di un account di Home Assistant e non vede mai il login di Home Assistant. Chiede l'accesso e tu confermi, come la conferma del genitore in Family Hub:

1. In **Costi Auto → Impostazioni → App sul telefono** c'è un **QR code** con l'indirizzo dell'app (nessun segreto dentro). Inquadralo col telefono.
2. **iPhone:** in Safari tocca Condividi → *Aggiungi alla schermata Home*, poi apri l'icona. **Android / PC:** l'app può chiedere subito (e propone *Installa app*).
3. L'app mostra **Richiedi l'accesso** con il nome del telefono. Premilo: il telefono mostra "Conferma sul telefono di Home Assistant – codice **4821**".
4. Home Assistant manda una **notifica** con *Accetta* / *Rifiuta* (ai telefoni scelti in *Notifica le richieste a*), una notifica persistente, e mostra la richiesta nel pannello (**Richieste in attesa**) con lo stesso codice. Controlla che il codice sia quello del telefono, poi accetta. Dalla notifica: *Vedere e aggiungere*, tutte le auto. Dal pannello scegli permessi (*Solo vedere*, *Vedere e aggiungere*, *Vedere, aggiungere e modificare*) e auto.
5. Il telefono riceve il suo token (256 bit, in Home Assistant solo come hash SHA-256, rinnovato ogni 30 giorni) e apre l'app. L'icona non chiede più nessun link.

- Una richiesta dura 10 minuti. Al massimo 3 in attesa insieme e 5 all'ora per indirizzo; oltre c'è `429`. Prima dell'accettazione non esce nessun dato (auto, importi, nomi) e il token si consegna una volta sola.
- I **telefoni collegati** sono nell'elenco del pannello (nome, ultimo accesso, permessi). Puoi rinominarne uno, cambiare permessi e auto, scollegarlo (smette subito) o collegare un *nuovo telefono* al suo posto. Ci sono anche gli ultimi eventi.
- *Altri modi* (per chi non ha l'app Companion): un link con un codice monouso (24 ore, dopo il `#` dell'indirizzo), mostrato come QR, e *Incolla il link* sul telefono.
- Il telefono riceve solo le auto e le azioni che gli hai dato, da `/api/car_costs/app/…`. Non riceve mai entità, configurazione o altro di Home Assistant. Le richieste sono limitate per telefono e per indirizzo.
- Automazioni: l'evento `car_costs_phone_request` (`request_id`, `name`, `status`) parte quando una richiesta viene fatta e decisa.
- Senza un indirizzo esterno (Nabu Casa o URL esterno di Home Assistant) il pannello avvisa che l'app funziona solo in casa. L'ultimo riepilogo resta disponibile offline.

**Aggiornamenti.** L'app segue l'integrazione da sola: dopo l'aggiornamento da HACS e il riavvio chiede la
versione (all'apertura, quando torna in primo piano e ogni 20 secondi mentre è aperta), dice che Home Assistant
si sta riavviando, poi si ricarica con la nuova versione e ti mostra una volta le novità. Aspetta se stai
compilando un modulo. Venendo dalla 0.4.0b1 o precedenti, chiudi e riapri l'app una volta.

## Servizi

| Servizio | Campi |
|---|---|
| `car_costs.add_refuel` | `liters`, `total_cost`, `odometer`, `date`, `station`, `note`, `latitude` + `longitude` |
| `car_costs.add_charge` | `kwh`, `total_cost` (vuoto = prezzo di casa, o prezzo colonnina per una ricarica pubblica), `location` home/public |
| `car_costs.scan_receipt` | `image` (media o percorso file), `auto_add` |
| `car_costs.set_payment_plan` | come è pagata l'auto (`pay_down`, `pay_down_old`, `pay_count`, `pay_amount`, `pay_first`, `pay_balloon`, `pay_balloon_old`) |
| `car_costs.set_home_place` | un altro luogo casa (`name`, `price` al kWh, `from_car` oppure `zone` oppure `latitude` + `longitude`; `place_id` per modificarlo) |
| `car_costs.delete_home_place` | `place_id` |
| `car_costs.set_charge_card` | aggiunge o cambia una tessera (`card_id` per cambiarla, `name`, `network`, `monthly_fee`, `price_ac`, `price_dc`, `roaming_ac`, `roaming_dc`, `penalty_ac`, `grace_ac`, `penalty_dc`, `grace_dc`, `since`, `default`) |
| `car_costs.delete_charge_card` | `card_id` |
| `car_costs.set_station_penalty` | penale di una colonnina: `station`, `penalty_per_min`, `grace_min` |
| `car_costs.update_entry` | `entry_id` + i campi da cambiare |
| `car_costs.delete_entry` | `entry_id` (cancella anche la foto) |
| `car_costs.set_charge_point` | il punto di ricarica usato (`evse`, il codice EVSE), per la ricarica che segue |
| `car_costs.report_qr_read` | come la app ha cercato un QR (`result`: read, no_qr, unreadable, no_decoder; dimensione, tentativi, tempo), nel registro |

`add_charge` e `update_entry` accettano anche `card`, `card_network` (own/roaming), `current` (ac/dc), `duration_min`, `penalty_per_min`, `grace_min`.

L'evento `car_costs_receipt_scanned` parte dopo ogni scontrino (utile per una notifica).

## Card

La card Lovelace viene caricata dall'integrazione, non c'è nessuna risorsa da aggiungere:

```yaml
type: custom:car-costs-card
# config_entry_id: ...   # solo se segui più auto
# limit: 15
```

## FAQ

**Serve la wallbox o una presa smart?** No. Senza, inserisci a mano le ricariche di casa. Con un sensore
kWh sono contate da sole, quindi a mano inserisci solo quelle fuori casa.

**Serve MySkoda?** No. Va bene qualsiasi sensore con i km; senza, i km vengono dai rifornimenti.

**Serve l'AI?** No, serve solo a leggere le foto degli scontrini. Tutto si può inserire a mano.

**Serve un add-on?** No. Non serve nemmeno il Supervisor.

**Dove sono i miei dati?** Nell'archivio di Home Assistant (un file per auto) e, per le foto, in
`/media/car_costs`. Da casa tua escono: la foto dello scontrino che mandi all'AI scelta e, se apri la scheda
Auto o Mappa, quanto elencato in *La tua auto e la mappa*.

**E lo storico?** Ogni notte si salva uno snapshot dei totali (fino a 5 anni): servono ai grafici.

**Funziona in altre lingue?** Italiano, tedesco, inglese e ceco, secondo la lingua di Home Assistant; le
altre vedono l'inglese.

## Stato e limiti

- Coperto da test automatici (pytest su un Home Assistant di prova) e, per pannello e app, in un browser contro
  un Home Assistant **simulato**.
- Verificato su un'installazione vera con una Škoda tramite MySkoda: costo reale e confronto, piano di
  pagamento, scheda Auto con lo stato della serratura e l'ora dei dati, mappa con MobiData BW e Tankerkönig,
  abbinamento dei nomi dei distributori, tessera di ricarica, aggiornamento automatico dell'app del telefono.
- La 0.5.0 è stata verificata su un'ibrida plug-in vera: km misurati ricalcolati dallo storico, benzina stimata
  prima e misurata dopo le letture, km elettrici e a benzina del mese, punti di una colonnina con presa,
  potenza, prezzo e stato dalla pagina del QR, *Avvia e paga*, la barra in basso.
- Meno provati dal vivo: le nuove fonti fuori dalla Germania (scaricate e lette dai servizi veri durante lo
  sviluppo, non ancora usate su un'installazione all'estero), le notifiche di ricarica e penale, Open Charge Map, le altre marche d'auto.
  [Segnala](https://github.com/EdisonACDC/car-costs/issues) ciò che non torna.
- Le ricariche riconosciute sono stime (le perdite di ricarica non ci sono).
- Nelle prime settimane i numeri oscillano: la benzina della nuova auto è contata quando fai il pieno, il
  costo della vecchia per km percorso.
- Auto, distributori e importi negli screenshot sono inventati.

## Ringraziamenti

Idee di tipo auto, km elettrici/benzina, prezzo colonnina, valute e ceco da
[@ziat007](https://github.com/ziat007) ([PR #1](https://github.com/EdisonACDC/car-costs/pull/1)).

## ☕ Offrimi un caffè

Se Car Costs ti è utile, puoi offrirmi un caffè: **[ko-fi.com/edisonacdc](https://ko-fi.com/edisonacdc)**

E metti una ⭐ al repo: aiuta altri a trovarlo.

## Sviluppo

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements_test.txt
pytest
ruff check . && ruff format --check .
mypy
```

App e pannello in un browser, contro un Home Assistant simulato (Node.js):

```bash
cd tools/e2e
npm install && npx playwright install chromium
node run.mjs          # controlli e screenshot
node make_docs.mjs    # immagini del README
```

## Licenza

MIT, vedi [LICENSE](LICENSE). Modifiche: [CHANGELOG.md](CHANGELOG.md).
