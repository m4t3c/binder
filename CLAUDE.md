# CLAUDE.md — Binder

Questo file dà a Claude Code il contesto per sviluppare **Binder**, il progetto d'esame di IoT di un gruppo di 3 studenti di ingegneria informatica. Leggilo per intero prima di toccare il repository. Quando una scelta qui è marcata **(indicativo)**, è una proposta di partenza: si può cambiare, ma va spiegato e annotato in `docs/decisioni.md`.

---

## 1. Chi siamo e come lavoriamo

- Gruppo di **3 studenti** che lavorano **sempre insieme, tutti e tre su tutto**: non ci sono ruoli o aree assegnate. Non chiedere "chi se ne occupa" e non dividere il lavoro per persona.
- Conoscenza di **React molto limitata**, Python e C/C++ meglio. Su React, TypeScript e Supabase vai a piccoli passi e spiega.
- Lingua: **italiano** per spiegazioni, commenti utili, messaggi di commit, descrizioni delle PR e documentazione. Nomi di variabili e funzioni possono restare in inglese.
- Il progetto sarà **discusso all'orale** e il gruppo deve saper spiegare ogni parte. Per questo conta più il capire che il consegnare in fretta (vedi sezione 9).

## 2. Contesto e vincoli d'esame

- Esame di **IoT** (corso di Artificial intelligence engineering): presentazione orale del progetto con **demo**, 30-45 minuti.
- **Requisito forte del prof**: i **digital twin devono dialogare tra loro** (non basta un twin isolato per dispositivo) e il sistema deve dare **valore sia all'utente sia all'azienda** che vende o gestisce il servizio.
- **Budget** dell'hardware del gruppo: tetto di 80 € totali. L'ordine AliExpress è stato fatto il 20/12 e l'importo reale è poco sopra il tetto (da confermare). Non proporre nuovi acquisti salvo necessità reale e dichiarata.
- **Scadenze**: consegna entro fine gennaio 2027. Appelli orali: 20/01, **04/02 (target realistico)**, 18/02 (riserva).
- Feedback del prof sull'idea (11/12): idea approvata, novità minore (esiste già altrove). Consigli recepiti: connettività LoRa (i cassonetti non hanno Wi-Fi), add-on avvitabile sotto il coperchio, niente servo né cella di carico, niente camera per i rifiuti, 1-2 sensori (ToF meglio degli ultrasuoni), valore per il comune = controllo dell'appalto.

## 3. Cos'è Binder

Rete di **bidoni smart** per la raccolta differenziata. Un add-on con sensore di riempimento si monta sotto il coperchio di bidoni/cassonetti esistenti. Ogni bidone ha un **digital twin** software.

- **Valore per l'utente (cittadino)**: l'app mostra la mappa dei bidoni con il loro stato. Se un bidone è pieno, indica l'**alternativa più vicina libera dello stesso tipo di rifiuto**, calcolata dal dialogo tra i twin dei bidoni. Lo stesso testo compare sullo schermo del bidone.
- **Valore per l'azienda**: il cliente è il **comune** (controllo dell'appalto di raccolta); **Hera** è un possibile cliente futuro. Binder dice quali bidoni svuotare a ogni passaggio, segnala i trabocchi, mostra dati per rivedere l'appalto e avvisa dei guasti.

**Nome**: Binder. Il progetto è una dimostrazione: la rete reale è piccola (2 bidoni fisici), il resto è simulato.

## 4. Architettura

```
 Bidone fisico (x2)                                   VM cloud
 ESP32 + E220 + ToF (+IMU)                  ┌──────────────────────────────┐
        │ LoRa (E220, 868 MHz)              │ Mosquitto (MQTT)             │
        ▼                                   │   ▲            │             │
 Gateway: ESP32 + E220 ── Wi-Fi ── MQTT ───►│   │            ▼             │
                                            │ Simulatore   Twin dei bidoni │
 Bidoni simulati (Python) ── MQTT ─────────►│ (molti)      (Python + ML)   │
                                            └──────────────┬───────────────┘
                                                           ▼
                                            Supabase: Postgres + PostGIS
                                  (letture partizionate, viste materializzate)
                                                           ▲
              ┌────────────────────────────┬───────────────┴────────────┐
        App PWA cittadino            Servizio giro                Report e dashboard
        (React + Leaflet)         (OR-Tools + OSRM)               del comune (PDF/web)
```

### Principi fermi

1. **I digital twin sono SOLO i bidoni.** Giro, comune e app NON sono twin: sono servizi o viste che **leggono il database**. Non riproporli come twin in codice, documenti o slide.
2. **Il database è il punto di incontro**: i twin ci scrivono lo stato, app, giro e report lo leggono.
3. **La demo funziona con bidoni simulati identici a quelli veri**: il simulatore pubblica su MQTT nello stesso formato del gateway, così twin e app non distinguono reale e simulato.
4. **Il bidone è "stupido", il twin è "intelligente"**: il firmware misura, invia, mostra LED e testo ricevuto. Previsioni, alternative e decisioni stanno nel twin.

### Componenti

| Componente | Tecnologia | Note |
|---|---|---|
| Nodo bidone | ESP32 30 pin + modulo LoRa EBYTE E220-900T22D (UART) + ToF VL53L1X; IMU MPU6050 solo su un bidone | Un unico add-on sotto il coperchio. Schermo OLED 1,3" (SH1106, I2C) e LED di stato all'esterno |
| Gateway | ESP32 + E220 → Wi-Fi → MQTT | Fa da ponte LoRa↔MQTT, in entrambe le direzioni |
| Broker | **Mosquitto** (MQTT) | Scelto anche per poter mostrare MQTT al prof |
| Twin | Python, su VM cloud | Un twin per bidone, anche per quelli simulati |
| Database | **Supabase** (Postgres + PostGIS) | Letture partizionate con **pg_partman**, viste materializzate. **TimescaleDB non si usa** (deprecato su Supabase con PG17) |
| ML | Python (scikit-learn o simili) | Solo previsione dell'ora di pieno e anomaly detection (sezione 7) |
| Giro | OR-Tools (CVRP) + OSRM | Nella demo. OSRM va ospitato sulla VM con un estratto della zona |
| App | **PWA in React + Leaflet** | Senza account (sezione 6) |
| Report | PDF mensile + dashboard web | Per il comune |

### Hardware disponibile (stato 20/12)

- **Moduli LoRa**: 2 E220-900T22D prestati dal prof, 1 E220 acquistato (CDSENET, spedizione 31/12-13/01, è il collo di bottiglia). Con 3 E220: 2 bidoni fisici + 1 gateway.
- **ESP32** 30 pin CP2102 (4 ordinati, 1 di scorta), **2 ToF** VL53L1X, **1 MPU6050** (quindi IMU su un solo bidone), 2 OLED 1,3" SH1106, breadboard, resistenze e LED (6, 2 per colore) dal prof e da un'amica.
- **Heltec WiFi LoRa 32 V2** (SX1276 + OLED) prestato dal prof: di scorta. **Non è compatibile con gli E220** (chip diverso, LLCC68): non può dialogare con essi.
- **Alimentazione in demo**: powerbank. **18650 + deep sleep** si presentano come soluzione per il prodotto finito, non si realizzano.
- Non inventare i pin né i collegamenti: quando serve, chiedi al gruppo e annota lo schema in `docs/hardware.md`.

## 5. Comportamento del nodo bidone

### Letture periodiche

- **Ogni 10 minuti dalle 7 alle 24**, **ogni 30 minuti dalle 0 alle 7**. Il firmware usa deep sleep tra una lettura e l'altra.
- Il riempimento si ricava dal ToF (distanza → %), con calibrazione per bidone (distanza a vuoto, distanza a pieno), mediana di più campioni e scarto degli outlier.
- **Soglie**: **70% = quasi pieno**, **92% = pieno**.
- **Downlink adattivo**: se il twin prevede il pieno entro un'ora, può portare l'intervallo a **5 minuti** (Could).

### Eventi dall'IMU (solo il bidone con MPU6050)

- L'interrupt dell'IMU sveglia l'ESP32. Se **l'ultima lettura era sopra il 70%**, si fa **subito** una lettura ToF e, se supera il **92%**, si invia **subito**.
- **Seconda lettura dopo circa 2 minuti** per distinguere:
  - dritto e riempimento sceso → **svuotamento**;
  - ancora inclinato → **ribaltato** (avviso al comune);
  - invariato → **urto**, nessuna azione.
- **Coperchio aperto** (rilevato dall'IMU): il ToF viene scartato (misurerebbe l'aria), si fa la lettura alla chiusura; se resta aperto oltre **circa 15 minuti** parte un avviso.
- I bidoni senza IMU non hanno questi eventi: nel simulatore si generano per verosimiglianza.

### Interfaccia del bidone

- **LED di stato**: verde, giallo (quasi pieno), rosso (pieno).
- **Schermo**, quando il bidone è pieno: `PIENO · Plastica → Via Roma 12 (150 m)` oppure `PIENO · Nessun bidone libero vicino`. Il testo arriva **dal twin via downlink**.
- Con **guasto o batteria scarica**: schermo `Stato non disponibile`, LED spento, icona grigia nell'app.

### Downlink (indicativo)

Comandi: **imposta intervallo**, **imposta testo schermo**, **leggi adesso**. Poiché il nodo dorme, il downlink è possibile solo subito dopo un invio: il nodo resta in ascolto per qualche secondo dopo ogni uplink e il gateway risponde con i comandi in coda. Per questo l'alternativa si concorda **già a "quasi pieno"** (bilanciamento predittivo): quando il bidone diventa pieno il testo è già a bordo. **Da validare nella milestone M2** con l'hardware reale.

## 6. Funzioni dell'app e dei servizi

### App cittadino (PWA React + Leaflet)

- **Nessun account.** Al primo avvio l'app genera un **id anonimo** (UUID salvato sul telefono). L'id e il token delle notifiche push identificano il dispositivo. Non raccogliere dati personali.
- Mappa con i bidoni e il loro stato (verde/giallo/rosso/grigio), filtro per tipo di rifiuto, alternativa consigliata per i bidoni pieni.
- **Segnalazioni anonime** (es. rifiuti fuori dal bidone, bidone danneggiato).
- **Notifiche "bidoni preferiti"**: l'utente segna i bidoni che usa; arriva una notifica quando uno è **pieno con alternativa indicata**, quando è **di nuovo libero**, con **fascia oraria facoltativa**.
- **Prenotazione di capacità** (Could): anonima, circa 3% per 10 minuti, per non mandare tutti allo stesso bidone.
- Attenzione push su iOS: funzionano solo con la PWA aggiunta alla schermata Home (iOS 16.4 o successivo).

### Twin dei bidoni (il cuore del progetto)

Ogni twin: riceve le letture, mantiene lo stato, calcola la **previsione dell'ora di pieno**, e **interroga i twin vicini** per trovare l'**alternativa**: il bidone libero più vicino **dello stesso tipo**. Il risultato è scritto nel DB come "alternativa consigliata" e inviato al bidone come testo. Il dialogo tra twin è il punto che il prof vuole vedere: tienilo visibile e spiegabile (ad esempio come messaggi MQTT tra twin, oppure come chiamate tra oggetti con log leggibile). **Deciso (01/01)**: messaggi MQTT tra twin, vedi `docs/decisioni.md`.

**Bilanciamento predittivo**: il bidone resta sempre usabile; il twin concorda in anticipo l'alternativa e la rende nota prima che serva.

### Giro di raccolta (servizio che legge il DB)

- **Al massimo 3 passaggi a settimana.** Per ogni passaggio Binder indica **quali bidoni svuotare e quali possono aspettare** (in base a livello e previsione dell'ora di pieno).
- **Allerta di trabocco**: se un bidone rischia di traboccare prima del passaggio successivo, Binder propone passaggi extra **mirati**, cioè uno **svuotamento collettivo per zona**.
- **Dati al comune** per rivedere l'appalto (frequenze, passaggi inutili, bidoni sempre in anticipo o in ritardo).
- Agli autisti basta una **lista ordinata** dei bidoni: niente app di navigazione.
- Ordinamento con **CVRP (OR-Tools) + OSRM** nella demo.
- **Km e CO2**: si stima circa **1 kg di CO2 per km** (valore stimato) e lo si dice con onestà. Non presentare mai questi numeri come misure.

### Mappa a zone

Zone rosse, gialle e verdi con **soglie semplici sulla velocità di riempimento**, con suggerimenti "aggiungi o sposta bidoni". **Niente clustering.**

### Health check (avvisi al comune)

Batteria sotto il **20%**, ToF guasto o fermo da più di **6 ore**, bidone **ribaltato**, **coperchio aperto** oltre la soglia. Il cittadino vede solo "Stato non disponibile" sullo schermo e l'icona grigia.

### Report e dashboard

- **Report dell'appalto**: **PDF mensile** e **dashboard** web per il comune.
- **Simulatore what-if**: es. "e se spostiamo o aggiungiamo un bidone?" (Could).

## 7. Machine learning

**Solo due usi**, entrambi in Python sul server:

1. **Previsione dell'ora di pieno**, con **intervallo di confidenza**.
2. **Anomaly detection** sulle letture (metodo da scegliere, es. Isolation Forest o scarto dalla previsione).

I dati reali sono pochi: l'addestramento si fa su dati del **simulatore**. Dillo apertamente nei documenti e alla presentazione.

**Scartati**, non riproporli: TinyML sull'IMU (bastano regole), clustering, rilevamento degli svuotamenti non dichiarati, affidabilità delle segnalazioni, gamification, riconoscimento rifiuti con la camera, filtro accessibilità, calendario della raccolta, sensore di temperatura.

## 8. Priorità e milestone

Priorità **proposte** da Claude in base alle note del progetto; il gruppo le conferma o le cambia. Si tagliano i **Could** per primi.

| Priorità | Funzioni |
|---|---|
| **Must** | Nodo con ToF e invio LoRa, gateway LoRa→MQTT, Mosquitto, DB con letture e stato, twin con dialogo e alternativa consigliata, simulatore di molti bidoni, app con mappa e stato, LED e schermo, soglie 70%/92%, downlink del testo |
| **Should** | Previsione ora di pieno, anomaly detection, health check e avvisi, segnalazioni, notifica "bidoni preferiti", interrupt IMU con seconda lettura e coperchio aperto, giro con CVRP e lista ordinata, allerta di trabocco e svuotamento collettivo per zona, report dell'appalto (PDF e dashboard), mappa a zone, bilanciamento predittivo |
| **Could** | Prenotazione di capacità, simulatore what-if, km/CO2, downlink adattivo a 5 min, suggerimenti "sposta bidoni" |

| Milestone | Data | Obiettivo |
|---|---|---|
| M0 | 23/12 | Schema DB e formato del pacchetto LoRa fissati |
| M1 | 03/01 | Flusso Must completo con bidoni simulati (gli Should software entro M3) |
| M2 | 10/01 | Un bidone reale comunica via LoRa fino al DB |
| M3 | 20/01 | Congelamento delle funzioni |
| M4 | 25/01 | Demo completa |
| M5 | 31/01 | Prova generale |
| — | 01-03/02 | Cuscinetto. Esame target **04/02**, riserva 18/02 |

Ritardi noti: ToF e MPU in arrivo 24-31/12, ESP32 28/12-05/01, E220 31/12-13/01. Fino ad allora si sviluppa tutto sul simulatore.

## 9. Regole per Claude Code

### Come lavorare con noi

- **Spiega le scelte**: prima di scrivere codice non banale dì in due righe cosa farai e perché, e quali alternative hai scartato. Dopo, riassumi cosa hai fatto. Il gruppo deve poterlo rispiegare all'orale.
- **React**: usa strutture semplici (componenti funzionali, pochi hook, pochi file), evita librerie in più e astrazioni sofisticate. Spiega i concetti nuovi (stato, effetti, props) la prima volta che compaiono.
- **Una funzione per volta**, piccola e testabile, senza riscrivere parti che non c'entrano.
- Se una richiesta è ambigua o va contro una decisione di questo file, **chiedi** invece di scegliere da solo. Se una decisione qui ti sembra sbagliata, dillo e proponi la modifica.
- **Non inventare**: pin, valori di calibrazione, dati reali, risultati di test. Se non sai una cosa, dillo e indica come misurarla. Marca come "stimato" ciò che è stimato.
- Non aggiungere dipendenze, servizi o costi senza dirlo. Il budget è finito.
- **Non introdurre convenzioni di codice particolari** (linter, formattatori, schemi di naming imposti, strutture rigide). Il gruppo non le vuole: segui lo stile già presente nel file che modifichi.

### Git

- **Monorepo, un branch per funzione**, con nome descrittivo (es. `feature/twin-alternativa`). **Mai commit diretti su `main`.**
- Ogni funzione arriva su `main` con una **Pull Request**. La descrizione, in italiano, dice cosa cambia, perché e come provarlo. Il merge lo decide il gruppo dopo averla guardata insieme.
- Commit piccoli, con messaggi chiari in italiano.
- **Mai committare segreti** (chiavi Supabase di servizio, password, token). Usa variabili d'ambiente e un file `.env.example` senza valori reali. La chiave "anon" di Supabase può stare nell'app, quella di servizio no.

### Verifica

- Prova il codice prima di dire che funziona; se non puoi (manca l'hardware), dillo.
- Per il firmware, separa la logica (soglie, calcolo del %, decisioni IMU) dall'accesso all'hardware, così si prova anche senza scheda.

## 10. Struttura del repository (indicativa)

```
binder/
├── CLAUDE.md
├── README.md              # come far partire tutto, in breve
├── docs/                  # architettura, hardware.md, pacchetto-lora.md, decisioni.md
├── firmware/
│   ├── bin-node/          # nodo bidone (ESP32 + E220 + ToF + IMU + OLED + LED)
│   └── gateway/           # gateway LoRa → Wi-Fi → MQTT
├── twin/                  # twin dei bidoni (Python)
├── ml/                    # previsione ora di pieno, anomaly detection, addestramento
├── simulator/             # bidoni simulati che pubblicano su MQTT
├── services/
│   ├── routing/           # giro: CVRP con OR-Tools + OSRM
│   └── reports/           # report PDF mensile
├── db/                    # migrazioni SQL, dati iniziali
├── app/                   # PWA React + Leaflet (cittadino e vista comune)
└── infra/                 # docker-compose: Mosquitto, OSRM, ...
```

Il firmware può usare PlatformIO o Arduino IDE (da decidere insieme, PlatformIO è più comodo da versionare).

## 11. Pacchetto LoRa (indicativo)

Binario, piccolo (la banda 868 MHz ha limiti di duty cycle e il bidone deve restare poco tempo acceso). Il modulo E220 funziona in modalità trasparente su UART; l'identità del bidone sta nel payload.

**Uplink bidone → gateway**

| Campo | Tipo | Significato |
|---|---|---|
| `ver` | uint8 | Versione del formato |
| `bin_id` | uint16 | Identificativo del bidone |
| `seq` | uint16 | Contatore, per accorgersi dei pacchetti persi |
| `evt` | uint8 | Motivo: periodica, evento IMU, coperchio chiuso, lettura su richiesta, avvio |
| `fill` | uint8 | Riempimento 0-100 %, 255 = non valido |
| `batt` | uint8 | Batteria in % |
| `flags` | uint8 | Bit: ribaltato, coperchio aperto, ToF guasto, urto, svuotamento rilevato |
| `tof_mm` | uint16 | Distanza grezza (opzionale, utile per calibrare) |
| `crc` | uint8 | Controllo (se il modulo non lo dà già) |

**Downlink gateway → bidone**: `ver`, `bin_id`, `cmd` (imposta intervallo / imposta testo / leggi adesso), poi il payload del comando: minuti (uint8), oppure lunghezza + testo UTF-8 breve (il display è piccolo, indicativamente 40-50 caratteri).

**Gateway → MQTT**: il gateway decodifica e pubblica JSON, aggiungendo `rssi` e orario di ricezione. Topic ad esempio `binder/bins/<bin_id>/reading` (letture), `binder/bins/<bin_id>/cmd` (comandi verso il bidone). Il simulatore usa gli stessi topic e lo stesso JSON. Il formato definitivo si fissa in M0 e si scrive in `docs/pacchetto-lora.md`.

## 12. Schema minimo del database (indicativo)

Postgres su Supabase con PostGIS. È uno schema di partenza da rifinire in M0, non una convenzione.

```sql
-- anagrafica dei bidoni
bins(id, waste_type, address, geom geography(Point), zone, is_physical,
     has_imu, empty_mm, full_mm)

-- letture grezze, partizionate nel tempo con pg_partman
readings(bin_id, ts, fill_pct, batt_pct, evt, flags, rssi, seq,
         PRIMARY KEY (bin_id, ts))

-- stato corrente, scritto dal twin
bin_state(bin_id PRIMARY KEY, fill_pct, status,          -- ok / quasi_pieno / pieno / non_disponibile
          predicted_full_at, predicted_low, predicted_high,
          alt_bin_id, alt_distance_m, display_text, updated_at)

-- avvisi per il comune
alerts(id, bin_id, type, opened_at, closed_at)           -- batteria, tof, ribaltato, coperchio, trabocco, anomalia

-- parte cittadino (anonima)
reports(id, anon_id, bin_id, geom, kind, note, created_at)
favorites(anon_id, bin_id, from_hour, to_hour)
push_subscriptions(anon_id, token, created_at)
reservations(bin_id, anon_id, pct, expires_at)           -- Could

-- coda dei comandi verso i bidoni
downlink_queue(id, bin_id, cmd, payload, created_at, sent_at)

-- giro e svuotamenti
pickups(id, run_date, bin_id, position, planned, done_at)

-- viste materializzate, aggiornate a intervalli
mv_fill_rate_zone      -- velocità di riempimento per zona (zone rosse/gialle/verdi)
mv_monthly_report      -- dati del report dell'appalto
```

Note: l'`anon_id` non è un segreto, serve solo a distinguere i dispositivi; usa le regole di accesso (RLS) di Supabase perché l'app possa solo leggere le viste e inserire i propri dati.

## 13. Aperto, da decidere con il gruppo

- Quale VM usare da M2 per broker, twin e OSRM (in M1 gira tutto in locale).
- Come proteggere la vista del comune (anche solo una password semplice per la demo).
- Metodo di anomaly detection e modello di previsione.
- Quanti bidoni simulati e che profili di utilizzo (giorno/notte, feriale/festivo, zona).
- Toolchain del firmware (PlatformIO o Arduino IDE).
- Data esatta dell'esame.
