# Binder

Rete di bidoni smart per la raccolta differenziata: un sensore misura il riempimento e ogni bidone ha un digital twin che dialoga con quelli vicini per proporre un'alternativa quando è pieno. Progetto d'esame di IoT.

## Preparare il computer

Istruzioni per **macOS** con [Homebrew](https://brew.sh), provate il 01/01/2027. Per Windows e Linux servono gli stessi programmi, ma i comandi di installazione sono diversi e non li abbiamo ancora provati.

1. Installare i programmi:
   ```bash
   brew install python@3.14 mosquitto node
   ```
2. Dalla cartella del progetto, creare l'ambiente Python con le librerie:
   ```bash
   python3.14 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. Creare il file `.env` partendo da `.env.example` e riempirlo con i valori condivisi nel gruppo. **Non va mai su git.**

Serve Python **3.14**, non una versione più recente: vedi [docs/decisioni.md](docs/decisioni.md).

## Controllare che funzioni

In un terminale si avvia il broker, che resta attivo finché non si preme `Ctrl+C`:
```bash
/opt/homebrew/sbin/mosquitto -c infra/mosquitto.conf
```
Sui Mac con processore Intel il percorso è `/usr/local/sbin/mosquitto`.

In un secondo terminale:
```bash
source .venv/bin/activate
python infra/prova_ambiente.py
```
Devono comparire due righe `OK`, una per il broker e una per il database.

Per vedere tutti i messaggi che passano sul broker:
```bash
mosquitto_sub -h 127.0.0.1 -t 'binder/#' -v
```

## Simulare i bidoni

Con il broker avviato, in un altro terminale:
```bash
source .venv/bin/activate
python simulator/main.py
```
Simula 22 bidoni che si riempiono in circa 10 minuti e poi vengono svuotati. Il terminale mostra LED e schermo quando cambiano; tutte le letture si vedono con `mosquitto_sub`, come sopra.

Mentre gira si possono scrivere dei comandi: `1 95` porta il bidone 1 al 95%, `1,2,3 95` fa lo stesso su più bidoni, poi ci sono `1 svuota`, `1 guasto` e `1 ripara`. Con `--escludi 1 2` non simula i bidoni veri; le altre opzioni si vedono con `--help`.

Per i test automatici, che non hanno bisogno del broker:
```bash
python -m pytest
```

## Documentazione

- [Piano di M0 e M1](docs/piano-m0-m1.md)
- [Decisioni](docs/decisioni.md)
- [Formato dei messaggi LoRa e MQTT](docs/pacchetto-lora.md)
- [Database](docs/database.md)
