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
