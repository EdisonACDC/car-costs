Risposte di `/api/loadtariff/` della piattaforma m8mit, registrate il 06/12/2026, poi anonimizzate.

- `tariff_ac.json` e `tariff_dc.json`: **risposte reali, anonimizzate**. Struttura e prezzi sono
  quelli registrati (AC 35 ct/kWh, DC 49 ct/kWh, `tariffType` "PricePerKWH"); nomi, ID della
  tariffa, gruppo di punti, nome e indirizzo sono sostituiti con valori inventati.
- `connector_1.json`, `connector_2.json`: **ancora inventate**, nella forma della piattaforma.
  La risposta di stato del punto non è stata registrata: da sostituire con una registrazione vera.

Richiesta (POST, `Content-Type: application/json`, nessun cookie):

    {"connectorID": {"connectorID": 1, "chargingPointID": {"operatorID": "<operatore>", "chargingPointID": "<colonnina>*CS0002"}},
     "paymentType": "CreditCard", "identification": "None"}

- `connectorID` è il numero intero del connettore (`"02"` nel QR → 2; 1 = DC, 2 = AC nel punto di test).
- Un corpo di forma diversa riceve **HTTP 503** "Service temporarily unavailable": è il formato,
  non un guasto del server.
- Il prezzo è in `tariff.tariffType` (`["PricePerKWH", "0.49", "Euro"]`) e in `priceInfo` ("49 ct/kWh").
