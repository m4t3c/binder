"""Simulatore: molti bidoni che pubblicano su MQTT come farebbe il gateway.

Uso: python simulator/main.py   (con Mosquitto già avviato)
"""
import argparse
import json
import os
import queue
import sys
import threading
import time

import paho.mqtt.client as mqtt
from dotenv import load_dotenv

from bidone import Bidone

AIUTO = """Comandi, da scrivere qui e confermare con Invio:
  1 95        porta il bidone 1 al 95%
  1,2,3 95    lo stesso per più bidoni
  1 svuota    svuota il bidone 1
  1 guasto    guasta il sensore del bidone 1
  1 ripara    lo ripara
Ctrl+C per uscire.
"""

# MQTT e tastiera lavorano in thread separati. Mettono qui quello che arriva
# e solo il ciclo principale tocca i bidoni, così non si pestano i piedi.
arrivi = queue.Queue()


def leggi_opzioni():
    p = argparse.ArgumentParser(description="Simulatore dei bidoni di Binder")
    p.add_argument("--bidoni", type=int, default=22, help="quanti bidoni, con id da 1 in su")
    p.add_argument("--escludi", type=int, nargs="*", default=[], help="id da non simulare, es. 1 2 quando ci sono quelli veri")
    p.add_argument("--minuti-pieno", type=float, default=10, help="minuti medi per riempirsi da 0 a 100")
    p.add_argument("--intervallo", type=float, default=10, help="secondi tra due letture")
    p.add_argument("--attesa-svuotamento", type=float, default=120, help="secondi al 100%% prima dello svuotamento")
    opzioni = p.parse_args()
    if min(opzioni.bidoni, opzioni.minuti_pieno, opzioni.intervallo) <= 0:
        p.error("bidoni, minuti e intervallo devono essere maggiori di zero")
    return opzioni


def quando_connesso(client, userdata, flags, motivo, proprieta):
    # Qui e non dopo connect(): così l'iscrizione si rifà anche dopo una riconnessione
    client.subscribe("binder/bins/+/cmd")


def leggi_tastiera():
    for riga in sys.stdin:
        if riga.strip():
            arrivi.put(("tastiera", riga.strip()))


def invia(client, bidone, motivo):
    client.publish(f"binder/bins/{bidone.id}/reading", json.dumps(bidone.lettura(motivo)))


def esegui_tastiera(client, bidoni, riga):
    ids, azione = riga.split()
    for id in ids.split(","):
        bidone = bidoni[int(id)]
        motivo = "periodica"
        if azione == "svuota":
            bidone.imposta_livello(0)
            motivo = "svuotamento"
        elif azione in ("guasto", "ripara"):
            bidone.guasto = azione == "guasto"
        else:
            bidone.imposta_livello(float(azione))
        invia(client, bidone, motivo)


def esegui_mqtt(client, bidoni, messaggio):
    bidone = bidoni.get(int(messaggio.topic.split("/")[2]))
    if bidone is None:  # un bidone vero o escluso: non è per noi
        return
    if bidone.comando(json.loads(messaggio.payload)):
        invia(client, bidone, "richiesta")


def mostra_cambiamenti(bidoni, visti):
    """Stampa LED e schermo solo quando cambiano, per non riempire il terminale."""
    for b in bidoni.values():
        adesso = (b.led(), b.schermo())
        if visti.get(b.id) != adesso:
            visti[b.id] = adesso
            livello = "  ?" if b.guasto else f"{int(b.livello):3d}%"
            print(f"{time.strftime('%H:%M:%S')}  bidone {b.id:2d}  {livello}  LED {b.led():6s}  {b.schermo()}", flush=True)


def main():
    load_dotenv()
    opzioni = leggi_opzioni()
    bidoni = {
        id: Bidone(id, opzioni.minuti_pieno, opzioni.intervallo, opzioni.attesa_svuotamento)
        for id in range(1, opzioni.bidoni + 1)
        if id not in opzioni.escludi
    }

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = quando_connesso
    client.on_message = lambda c, _, msg: arrivi.put(("mqtt", msg))
    try:
        client.connect(os.getenv("MQTT_HOST", "127.0.0.1"), 1883)
    except OSError as errore:
        sys.exit(f"Broker non raggiungibile ({errore}). Mosquitto è avviato?")
    client.loop_start()
    threading.Thread(target=leggi_tastiera, daemon=True).start()

    print(AIUTO)
    for bidone in bidoni.values():
        invia(client, bidone, "avvio")

    visti = {}
    prima = time.monotonic()
    try:
        while True:
            time.sleep(0.2)
            ora = time.monotonic()
            for bidone in bidoni.values():
                motivo = bidone.avanza(ora - prima)
                if motivo:
                    invia(client, bidone, motivo)
            prima = ora

            while not arrivi.empty():
                origine, dato = arrivi.get()
                try:
                    if origine == "tastiera":
                        esegui_tastiera(client, bidoni, dato)
                    else:
                        esegui_mqtt(client, bidoni, dato)
                except (ValueError, KeyError, TypeError, AttributeError) as errore:
                    # Un comando sbagliato non deve fermare tutti i bidoni
                    print(f"Comando non valido ({origine}): {errore!r}", flush=True)
            mostra_cambiamenti(bidoni, visti)
    except KeyboardInterrupt:
        print("\nSimulatore fermato.")
    finally:
        client.disconnect()
        client.loop_stop()


if __name__ == "__main__":
    main()
