"""Controlla che il computer sia pronto: broker MQTT e database.

Uso: python infra/prova_ambiente.py   (con Mosquitto già avviato)
"""
import os
import queue
import sys

import paho.mqtt.client as mqtt
import psycopg
from dotenv import load_dotenv

load_dotenv()  # carica le variabili dal file .env

TOPIC = "binder/prova"


def prova_broker():
    ricevuti = queue.Queue()
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    # Il messaggio si pubblica solo quando il broker conferma l'iscrizione,
    # altrimenti potrebbe partire prima che siamo in ascolto.
    client.on_connect = lambda c, *_: c.subscribe(TOPIC)
    client.on_subscribe = lambda c, *_: c.publish(TOPIC, "ciao")
    client.on_message = lambda c, _, msg: ricevuti.put(msg.payload.decode())
    client.connect(os.getenv("MQTT_HOST", "127.0.0.1"), 1883)
    client.loop_start()
    try:
        return f"messaggio ricevuto: {ricevuti.get(timeout=5)}"
    except queue.Empty:
        raise TimeoutError("collegato, ma il messaggio non è tornato indietro") from None
    finally:
        client.disconnect()
        client.loop_stop()


def prova_database():
    with psycopg.connect(
        host=os.environ["SUPABASE_DB_HOST"],
        user=os.environ["SUPABASE_DB_USER"],
        password=os.environ["SUPABASE_DB_PASSWORD"],
        dbname="postgres",
        sslmode="require",
        connect_timeout=10,
    ) as conn:
        # Il pooler ignora il fuso passato nel collegamento: si imposta qui
        conn.execute("set time zone 'Europe/Rome'")
        bidoni, ora = conn.execute("select count(*), now() from bins").fetchone()
    return f"{bidoni} bidoni, ora del database {ora:%d/%m/%Y %H:%M %z}"


tutto_ok = True
for nome, prova in [("Broker", prova_broker), ("Database", prova_database)]:
    try:
        print(f"OK      {nome}: {prova()}")
    except KeyError as errore:
        tutto_ok = False
        print(f"ERRORE  {nome}: manca {errore} nel file .env")
    except Exception as errore:
        tutto_ok = False
        print(f"ERRORE  {nome}: {errore}")

sys.exit(0 if tutto_ok else 1)
