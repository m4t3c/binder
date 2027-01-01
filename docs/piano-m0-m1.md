# Piano Binder: struttura del repository, M0 e M1

## Context

Al 01/01/2027 il repository contiene solo `CLAUDE.md`, `README.md`, `LICENSE` e `.gitignore`. M0 (schema DB e pacchetto LoRa, previsto il 23/12) non è ancora fatto e M1 scade il 03/01. Si parte quindi da M0 oggi, poi M1 sul simulatore, perché l'hardware è in arrivo.

**Decisioni del gruppo (01/01)**: prima M0; dialogo tra twin con messaggi MQTT; Supabase cloud; in M1 broker, simulatore e twin girano in locale, la VM si prepara per M2.

**Confermato con l'approvazione del piano**: M1 contiene solo il flusso **Must**. Gli Should software vanno dal 04/01 al 20/01 (M3), in parallelo a M2. Oggi `CLAUDE.md` definisce M1 "software completo": in due giorni, partendo da M0, non è realistico.

## Struttura delle cartelle

Si crea una cartella solo quando serve, niente cartelle vuote.

```
binder/
├── docs/
│   ├── piano-m0-m1.md      # M0  questo piano, da rileggere
│   ├── decisioni.md        # M0  scelte, motivo, alternative scartate
│   ├── pacchetto-lora.md   # M0  byte LoRa, JSON e topic MQTT
│   ├── database.md         # M0  tabelle e chi legge/scrive cosa
│   ├── dialogo-twin.md     # M1  sequenza dei messaggi, utile all'orale
│   └── hardware.md         # M2  pin e collegamenti
├── db/
│   ├── migrations/         # M0  SQL numerati
│   └── seed.sql            # M0  bidoni di prova
├── infra/                  # M1  configurazione Mosquitto (OSRM più avanti)
├── simulator/              # M1
├── twin/                   # M1  con tests/
├── app/                    # M1  PWA React + TypeScript + Leaflet
├── firmware/{bin-node,gateway}/   # M2
├── ml/                     # dopo M1
├── services/{routing,reports}/    # dopo M1
└── .env.example            # M0  solo nomi delle variabili
```

È la struttura della sezione 10 di `CLAUDE.md`, con in più `docs/piano-m0-m1.md`, `docs/database.md` e `docs/dialogo-twin.md`.

**`.gitignore` da correggere in M0**: la regola `lib/` nasconderebbe `app/src/lib` e le `lib/` di PlatformIO; mancano `node_modules/`, `.pio/` e `.env.local`.

## M0: fissare i contratti (oggi)

Branch `feature/m0-contratti`, una PR. Ogni punto si discute insieme prima di scriverlo.

0. **Salvare questo piano** in `docs/piano-m0-m1.md`, come primo commit del branch.
1. **Decisioni**: `docs/decisioni.md` con le scelte qui sopra; aggiornare in `CLAUDE.md` la definizione di M1 e i punti aperti ora chiusi (sezioni 8 e 13).
2. **Pacchetto LoRa**: si parte dalla sezione 11 (uplink di 12 byte). Da fissare: ordine dei byte, valori di `evt` e `cmd`, posizione dei bit di `flags`, algoritmo del `crc`, lunghezza massima del testo. Includere un pacchetto di esempio byte per byte.
3. **JSON e topic MQTT**:
   - `binder/bins/<id>/reading`: letture, da gateway o simulatore
   - `binder/bins/<id>/cmd`: comandi verso il bidone
   - `binder/twins/<id>/ask` e `binder/twins/<id>/reply`: dialogo tra twin
   - `ts` in **ora italiana con lo scarto scritto dentro**, es. `2027-01-02T15:30:00+01:00`, messo da chi pubblica su MQTT (il nodo non ha un orologio affidabile)
   - Fuso `Europe/Rome` ovunque (app, log, report, fasce 7-24 e 0-7), non un "+1" fisso: d'estate l'Italia è a +2. Nel DB si usa `timestamptz`, che conserva l'istante esatto e lo mostra in ora italiana
4. **Schema DB**: si parte dalla sezione 12. In M0 solo `bins`, `readings` partizionata, `bin_state`, `downlink_queue` e una vista per la mappa con latitudine e longitudine. Le altre tabelle arrivano con le rispettive funzioni.
   - **Cos'è `pg_partman`**: un'estensione di Postgres. Una tabella "partizionata" è divisa in pezzi, per esempio uno al mese, ma si usa come una sola: cercare in un periodo o eliminare i dati vecchi è più veloce. `pg_partman` crea da solo i pezzi nuovi.
   - Controllare sul progetto che sia disponibile; altrimenti partizioni mensili create a mano, annotandolo.
   - Da sapere per l'orale: con 22 bidoni sono circa 2.500 letture al giorno (stima), quindi per la demo non è indispensabile. Serve a mostrare come si regge una rete grande.
   - RLS: la chiave anon legge solo la vista della mappa; scrive solo il twin.
5. **Dati iniziali**: proposta di 20 bidoni simulati + 2 fisici, almeno 3 tipi di rifiuto. Zona e indirizzi li sceglie il gruppo.

### Creazione del progetto Supabase (la fa Claude, con la vostra supervisione)

Si usa la CLI ufficiale di Supabase: ogni comando resta visibile e si può rispiegare. Prima di ogni passo Claude dice cosa fa; ai passi segnati con **STOP** aspetta il vostro ok.

1. Installare la CLI con Homebrew.
2. **Accesso: lo fate voi** nel browser (`supabase login`), registrandovi se serve. Claude non chiede né vede la password dell'account.
3. Elencare organizzazioni e progetti esistenti, per non creare doppioni.
4. **STOP**: conferma di organizzazione, nome `binder`, regione europea e piano gratuito. Se risultasse un costo, ci si ferma.
5. Creare il progetto. La password del DB viene generata e salvata solo in `.env` (ignorato da git), senza mostrarla in chat.
6. Scrivere `.env.example` con i soli nomi delle variabili e controllare che `.env` non finisca in git.
7. **STOP**: rileggere insieme l'SQL di `db/migrations/` prima di applicarlo.
8. Applicare migrazioni e dati iniziali, poi verificare tabelle, partizioni e RLS. Voi controllate dalla dashboard web.

**Serve da voi**: l'accesso a Supabase, la zona della mappa, condividere le chiavi tra voi fuori da git.

**M0 è finito quando**: le migrazioni girano su Supabase, i dati iniziali ci sono e i due formati sono scritti in `docs/`.

## M1: flusso completo simulato (dal 02/01, obiettivo 03/01)

Una PR per passo, in quest'ordine: ogni passo si prova da solo.

| # | Branch | Contenuto | Fatto quando |
|---|---|---|---|
| 0 | `feature/ambiente` | Mosquitto, Node.js, ambiente Python, istruzioni nel README | un messaggio di prova passa sul broker |
| 1 | `feature/simulatore` | bidoni che si riempiono, si svuotano e pubblicano il JSON di M0; mostra il testo ricevuto su `cmd` | le letture si vedono su MQTT |
| 2 | `feature/twin-stato` | un twin per bidone: riceve, applica le soglie 70/92, scrive `readings` e `bin_state` | lo stato nel DB segue il simulatore |
| 3 | `feature/twin-alternativa` | dialogo, scelta dell'alternativa, testo inviato al bidone | vedi sotto |
| 4 | `feature/app-mappa` | mappa Leaflet, colori di stato, filtro per tipo, alternativa | la mappa cambia da sola |

**Scelte tecniche**
- **Un solo processo Python con un oggetto twin per bidone**: un processo per bidone sarebbe pesante da avviare. I twin comunicano comunque solo via MQTT.
- **Simulatore con orologio reale e riempimento accelerato**: così bidoni veri e simulati convivono nella demo. La generazione di dati storici per il ML arriva dopo M1.
- **L'app rilegge la vista ogni pochi secondi**: più semplice da spiegare del Realtime di Supabase.
- **Python**: sul Mac c'è la 3.15, molto recente. Al passo 0 si verifica che le librerie la supportino, incluse scikit-learn e OR-Tools che servono dopo; altrimenti si usa una versione precedente, uguale per tutti.

**Dialogo tra twin**
1. Il bidone A arriva al 70%: il suo twin prende dall'anagrafica i vicini dello stesso tipo.
2. Pubblica una domanda sul topic `ask` di ciascuno, con un identificativo della richiesta.
3. Ogni vicino risponde su `reply` di A con riempimento e disponibilità (proposta: libero = sotto il 70% e con stato valido).
4. A aspetta al massimo circa 2 secondi (valore iniziale), poi sceglie il più vicino tra i liberi. Chi non risponde è escluso.
5. A scrive l'alternativa in `bin_state` e manda il testo al bidone, che lo mostra quando è pieno.
6. Finché A resta sopra il 70% ripete la domanda a ogni lettura, perché l'alternativa può riempirsi.

**Fuori da M1**: firmware, previsione e anomalie, health check, notifiche, segnalazioni, giro, report, zone. LED e schermo sono Must, ma si realizzano in M2: in M1 li rappresenta il simulatore.

**Se il tempo non basta**: si riduce l'app (prima il filtro, poi la grafica), mai il dialogo tra twin.

## Verifica di M1

- **Test automatici** sulla logica pura: soglie (69, 70, 91, 92), scelta dell'alternativa, nessun vicino libero, vicino che non risponde.
- **Prova completa**:
  1. avviare broker, simulatore, twin e app;
  2. portare un bidone al 70% e vedere `ask` e `reply` con un client MQTT;
  3. portarlo al 92%: marker rosso, alternativa nell'app, stesso testo nel simulatore;
  4. riempire anche l'alternativa: il twin ne sceglie un'altra;
  5. riempire tutti i bidoni di quel tipo: compare "Nessun bidone libero vicino";
  6. svuotare il bidone: torna verde.
- **Sicurezza**: con la chiave anon la scrittura su `bin_state` deve fallire.

## Primi passi dopo l'approvazione

M0 in ordine, una parte per volta. Il progetto Supabase si può creare subito; le migrazioni si applicano solo dopo aver concordato lo schema (punto 4). Si comincia dai punti 0, 1 e 2: branch, `docs/piano-m0-m1.md`, `docs/decisioni.md` e bozza di `docs/pacchetto-lora.md` da rivedere insieme.
