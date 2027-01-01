# Decisioni del progetto

Per ogni scelta: cosa abbiamo deciso, perché e cosa abbiamo scartato.

## 01/01/2027

### M0 prima di M1, e M1 limitata ai Must
- **Scelta**: prima fissiamo schema del database e formati dei messaggi, poi M1 con il solo flusso Must: simulatore → MQTT → twin → database → app. Gli Should software si fanno dal 04/01 al 20/01.
- **Perché**: simulatore, twin, gateway e app dipendono tutti da quei formati. Il software completo entro il 03/01 non era realistico.
- **Scartato**: tenere M1 "software completo" spostando la data, perché si sovrapporrebbe a M2.

### I twin dialogano con messaggi MQTT
- **Scelta**: il twin di un bidone quasi pieno chiede ai twin vicini dello stesso tipo se sono liberi, e loro rispondono. Domande e risposte passano dal broker.
- **Perché**: il dialogo si vede in diretta con un client MQTT, ed è il requisito forte del prof.
- **Scartato**: chiamate tra oggetti Python. Più semplici, ma il dialogo resterebbe nascosto nel programma.

### Un solo processo Python con un twin per bidone
- **Scelta**: ogni bidone ha il suo oggetto twin, tutti nello stesso programma. Tra loro parlano solo via MQTT.
- **Perché**: è facile da avviare. Poiché passano dal broker, in futuro si potrebbero separare senza cambiare i messaggi.
- **Scartato**: un processo per bidone, pesante da gestire con decine di bidoni.

### Supabase cloud
- **Scelta**: un unico progetto condiviso, lo stesso della demo.
- **Perché**: niente database da installare su ogni portatile.
- **Scartato**: Supabase in locale con Docker.

### In M1 gira tutto in locale
- **Scelta**: Mosquitto, simulatore e twin girano sui nostri portatili. La VM si prepara per M2.
- **Perché**: la VM serve quando il gateway reale deve raggiungere il broker.

### Ora italiana
- **Scelta**: fuso `Europe/Rome` in messaggi, log, app e report. Gli orari nei messaggi contengono lo scarto, es. `2027-01-02T15:30:00+01:00`.
- **Perché**: gli orari si leggono direttamente, e lo scarto evita ambiguità tra ora solare (+1) e legale (+2).
- **Scartato**: "+1" fisso, sbagliato d'estate.

### Simulatore con orologio reale e riempimento accelerato
- **Scelta**: i bidoni simulati si riempiono più in fretta, ma usano l'ora vera.
- **Perché**: bidoni veri e simulati possono stare insieme nella demo.
- **Scartato**: accelerare l'orologio, perché i due gruppi avrebbero orari diversi.

### Zona e bidoni di prova
- **Scelta**: centro storico di Modena, 2 bidoni fisici e 20 simulati, di tre tipi (plastica, carta, vetro). I due fisici sono entrambi di plastica.
- **Perché**: i bidoni sono vicini, quindi l'alternativa si raggiunge a piedi, e i due fisici possono proporsi a vicenda nella demo.
- **Da dire all'orale**: le posizioni sono punti di vie reali, non cassonetti veri.

### L'app legge solo una vista
- **Scelta**: la chiave pubblica può leggere `map_bins` e nient'altro.
- **Perché**: la chiave sta nell'app, quindi chiunque può vederla. Dettagli in `docs/database.md`.
- **Scartato**: dare all'app l'accesso in lettura alle tabelle, che mostrerebbe più del necessario.

### Python 3.14 uguale per tutti
- **Scelta**: Python 3.14, con le versioni delle librerie fissate in `requirements.txt`.
- **Perché**: OR-Tools, che servirà per il giro, ha una versione stabile per la 3.14. L'abbiamo provata su un piccolo esempio, insieme a scikit-learn.
- **Scartato**: Python 3.15, per cui OR-Tools è disponibile solo in versione preliminare e con i moduli organizzati diversamente.

### Collegamento al database tramite pooler
- **Scelta**: twin e servizi si collegano al "session pooler" di Supabase, un intermediario che gestisce le connessioni.
- **Perché**: l'indirizzo diretto del database non era raggiungibile dalla nostra rete.
- **Attenzione**: il pooler ignora il fuso orario indicato nel collegamento. Va impostato subito dopo con `set time zone 'Europe/Rome'`.

### Com'è fatto il simulatore
- **Scelta**: un solo programma con un oggetto per bidone. La logica (`bidone.py`) è separata da MQTT e tastiera (`main.py`). Valori iniziali: circa 10 minuti per riempirsi, una lettura ogni 10 secondi, svuotamento dopo 2 minuti al 100%.
- **Perché**: la logica si prova senza broker, e in una demo si vede tutto il ciclo.
- **Semplificazioni da dire all'orale**: velocità, batteria, rssi e distanze sono inventati; i bidoni simulati ricevono i comandi in ogni momento, mentre quelli veri solo subito dopo un invio. Mancano ancora giorno e notte, ribaltamento e coperchio aperto.
- **Scartato**: un processo per bidone, pesante da avviare.

### Millisecondi nell'orario delle letture
- **Scelta**: `ts` delle letture ha i millisecondi, es. `2027-01-02T15:30:00.250+01:00`.
- **Perché**: nel database la chiave è bidone + orario. Provando il simulatore, un bidone ha inviato due letture nello stesso secondo: una sarebbe andata persa.
- **Scartato**: cambiare la chiave della tabella, che è già online.
