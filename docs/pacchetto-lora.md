# Formato dei messaggi: LoRa e MQTT

> **Stato**: approvato dal gruppo il 01/01/2027.

```
bidone ──LoRa, binario──► gateway ──MQTT, JSON──► broker ──► twin
bidone ◄─LoRa, binario─── gateway ◄─MQTT, JSON─── broker ◄── twin
```

Su LoRa si usa un formato binario perché è corto: il modulo trasmette per meno tempo, consuma meno e rispetta più facilmente i limiti della banda a 868 MHz. Su MQTT si usa JSON perché si legge a occhio.

## 1. Regole comuni ai pacchetti LoRa

- **Ordine dei byte**: little-endian, cioè prima il byte meno significativo. Il numero 7 su due byte diventa `07 00`.
- **`ver`**: i 7 bit bassi sono la versione (oggi 1), il bit più alto è la direzione. Quindi `0x01` = dal bidone, `0x81` = verso il bidone.
  Serve perché in modalità trasparente tutti i moduli sullo stesso canale si sentono: un bidone riceve anche i pacchetti degli altri e deve poterli ignorare.
- **`crc`**: CRC-8 con polinomio `0x07` e valore iniziale `0x00`, calcolato su tutti i byte precedenti. Se non torna, il pacchetto si scarta.

## 2. Uplink: bidone → gateway (12 byte)

| Byte | Campo | Tipo | Significato |
|---|---|---|---|
| 0 | `ver` | uint8 | `0x01` |
| 1-2 | `bin_id` | uint16 | Identificativo del bidone |
| 3-4 | `seq` | uint16 | Contatore degli invii; dopo 65535 riparte da 0 |
| 5 | `evt` | uint8 | Motivo dell'invio |
| 6 | `fill` | uint8 | Riempimento 0-100 %, 255 = non valido |
| 7 | `batt` | uint8 | Batteria 0-100 %, 255 = non misurata |
| 8 | `flags` | uint8 | Stati, un bit ciascuno |
| 9-10 | `tof_mm` | uint16 | Distanza grezza in mm, 65535 = non valida |
| 11 | `crc` | uint8 | Controllo |

| `evt` | Nome nel JSON | Quando |
|---|---|---|
| 0 | `avvio` | Accensione o riavvio |
| 1 | `periodica` | Lettura programmata |
| 2 | `imu` | Evento dell'IMU, compresa la seconda lettura dopo circa 2 minuti |
| 3 | `coperchio_chiuso` | Lettura alla chiusura del coperchio |
| 4 | `richiesta` | Risposta a "leggi adesso" |

| Bit di `flags` | Nome nel JSON |
|---|---|
| 0 | `ribaltato` |
| 1 | `coperchio_aperto` |
| 2 | `tof_guasto` |
| 3 | `urto` |
| 4 | `svuotamento` |
| 5-7 | Liberi, sempre 0 |

**Esempio** (valori inventati): bidone 7, invio 1234, lettura periodica, pieno al 74%, batteria 88%, nessun flag, 412 mm.

```
01 | 07 00 | d2 04 | 01 | 4a | 58 | 00 | 9c 01 | 6d
ver  bin_id   seq    evt  fill batt flags tof_mm  crc
```

## 3. Downlink: gateway → bidone

| Byte | Campo | Tipo | Significato |
|---|---|---|---|
| 0 | `ver` | uint8 | `0x81` |
| 1-2 | `bin_id` | uint16 | Destinatario: gli altri bidoni ignorano il pacchetto |
| 3 | `cmd` | uint8 | Comando |
| 4 | `len` | uint8 | Lunghezza del payload in byte |
| 5... | `payload` | | Dipende dal comando |
| ultimo | `crc` | uint8 | Controllo |

| `cmd` | Nome nel JSON | Payload |
|---|---|---|
| 1 | `intervallo` | 1 byte: minuti |
| 2 | `testo` | Testo UTF-8, al massimo **80 byte**. Vuoto = cancella il testo |
| 3 | `leggi` | Nessuno |

**Esempio**: bidone 7, intervallo di 5 minuti.

```
81 | 07 00 | 01 | 01 | 05 | 89
ver  bin_id  cmd  len  min  crc
```

Il limite è in byte e non in caratteri perché in UTF-8 `·`, `→` e le lettere accentate occupano più di un byte. `PIENO · Plastica → Via Roma 12 (150 m)` sono 38 caratteri ma 41 byte. Se l'indirizzo è troppo lungo, lo accorcia il twin.

Il bidone non conferma i comandi: il twin ripete il testo a ogni lettura finché il bidone è sopra il 70%, quindi un pacchetto perso si recupera al giro dopo.

## 4. Messaggi MQTT

| Topic | Chi pubblica | Chi ascolta |
|---|---|---|
| `binder/bins/<id>/reading` | Gateway o simulatore | Twin del bidone |
| `binder/bins/<id>/cmd` | Twin del bidone | Gateway o simulatore |
| `binder/twins/<id>/ask` | Twin che cerca un'alternativa | Twin `<id>` |
| `binder/twins/<id>/reply` | Twin interrogato | Twin `<id>`, che aveva chiesto |

Gli orari sono in ora italiana con lo scarto. `ts` è il momento in cui il gateway riceve il pacchetto, perché il bidone non ha un orologio affidabile. Nelle letture ha i millisecondi: nel database la chiave è bidone + orario, e due letture nello stesso secondo (es. una periodica e una su richiesta) altrimenti si scontrerebbero.

**Lettura**

```json
{
  "bin_id": 7,
  "ts": "2027-01-02T15:30:00.250+01:00",
  "seq": 1234,
  "evt": "periodica",
  "fill_pct": 74,
  "batt_pct": 88,
  "flags": [],
  "tof_mm": 412,
  "rssi": -87
}
```

`flags` contiene solo gli stati attivi, es. `["ribaltato"]`. I valori non validi o non misurati diventano `null`. Il simulatore usa gli stessi campi e mette un `rssi` verosimile.

**Comandi**

```json
{"cmd": "testo", "text": "PIENO · Plastica → Via Roma 12 (150 m)"}
{"cmd": "intervallo", "minutes": 5}
{"cmd": "leggi"}
```

**Dialogo tra twin**: il twin 7 chiede al twin 12 (`binder/twins/12/ask`), che risponde su `binder/twins/7/reply`.

```json
{"req_id": "7-1234", "from": 7, "ts": "2027-01-02T15:30:01+01:00"}
{"req_id": "7-1234", "from": 12, "available": true, "fill_pct": 35, "ts": "2027-01-02T15:30:01+01:00"}
```

`req_id` collega ogni risposta alla sua domanda, così una risposta in ritardo non viene confusa con una nuova.

## 5. Da verificare con l'hardware (M2)

- Che il downlink arrivi nei pochi secondi in cui il bidone resta in ascolto.
- Che l'E220 fornisca l'RSSI al gateway; altrimenti `rssi` sarà `null`.
- Che il font dello schermo contenga `·`, `→` e le lettere accentate; altrimenti il firmware li sostituisce.
- Come misurare la batteria: con il powerbank della demo probabilmente `batt` sarà 255.
