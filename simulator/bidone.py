"""Un bidone simulato: si riempie, si svuota e prepara le letture.

Qui non c'è MQTT: questa parte si prova da sola, senza broker.
"""
import random
from datetime import datetime
from zoneinfo import ZoneInfo

ROMA = ZoneInfo("Europe/Rome")

QUASI_PIENO = 70
PIENO = 92

# Distanze inventate: quelle vere si misureranno con il sensore
VUOTO_MM = 1000
PIENO_MM = 100


class Bidone:
    def __init__(self, id, minuti_pieno=10, intervallo=10, attesa_svuotamento=120):
        self.id = id
        self.intervallo_base = intervallo  # secondi tra due letture
        self.intervallo = intervallo
        self.attesa_svuotamento = attesa_svuotamento  # secondi da pieno al 100%
        # Ogni bidone ha la sua velocità, altrimenti si riempirebbero tutti insieme
        self.velocita = 100 / (minuti_pieno * 60) * random.uniform(0.6, 1.4)
        self.livello = random.uniform(0, 60)
        self.batteria = random.randint(60, 100)
        self.guasto = False
        self.testo = ""
        self.seq = 0
        self.secondi_al_100 = 0
        # La prima lettura periodica è sfasata, così non arrivano tutte nello stesso istante
        self.alla_prossima = random.uniform(0, intervallo)

    def avanza(self, secondi):
        """Fa passare il tempo. Restituisce il motivo per inviare una lettura, oppure None."""
        self.livello = min(100, self.livello + self.velocita * secondi)
        if self.livello >= 100:
            self.secondi_al_100 += secondi
            if self.secondi_al_100 >= self.attesa_svuotamento:
                self.imposta_livello(0)
                return "svuotamento"

        self.alla_prossima -= secondi
        if self.alla_prossima <= 0:
            self.alla_prossima = self.intervallo
            return "periodica"
        return None

    def imposta_livello(self, livello):
        self.livello = max(0, min(100, livello))
        self.secondi_al_100 = 0

    def lettura(self, motivo):
        """Il JSON di una lettura, come in docs/pacchetto-lora.md."""
        flags = []
        evt = motivo
        if motivo == "svuotamento":  # lo riconosce l'IMU: è un evento con il suo flag
            evt = "imu"
            flags.append("svuotamento")
        if self.guasto:
            flags.append("tof_guasto")

        messaggio = {
            "bin_id": self.id,
            "ts": datetime.now(ROMA).isoformat(timespec="milliseconds"),
            "seq": self.seq,
            "evt": evt,
            "fill_pct": None if self.guasto else int(self.livello),
            "batt_pct": self.batteria,
            "flags": flags,
            "tof_mm": None if self.guasto else self.distanza_mm(),
            "rssi": random.randint(-110, -70),
        }
        self.seq = (self.seq + 1) % 65536  # sul pacchetto LoRa occupa 2 byte
        return messaggio

    def distanza_mm(self):
        return round(VUOTO_MM - (VUOTO_MM - PIENO_MM) * self.livello / 100)

    def comando(self, messaggio):
        """Esegue un comando del twin. Restituisce True se bisogna inviare subito una lettura."""
        cmd = messaggio.get("cmd")
        if cmd == "testo":
            self.testo = messaggio["text"]
        elif cmd == "intervallo":
            # Il tempo è accelerato: i 10 minuti normali valgono intervallo_base
            self.intervallo = self.intervallo_base * messaggio["minutes"] / 10
        elif cmd == "leggi":
            return True
        else:
            raise ValueError(f"comando sconosciuto: {cmd}")
        return False

    def led(self):
        if self.guasto:
            return "spento"
        if int(self.livello) >= PIENO:
            return "rosso"
        if int(self.livello) >= QUASI_PIENO:
            return "giallo"
        return "verde"

    def schermo(self):
        if self.guasto:
            return "Stato non disponibile"
        # Il testo arriva già a "quasi pieno", ma si mostra solo da pieno
        return self.testo if self.led() == "rosso" else ""
