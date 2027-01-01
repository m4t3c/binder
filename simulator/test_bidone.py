import re

import pytest

from bidone import Bidone


@pytest.mark.parametrize("livello, colore", [(69.9, "verde"), (70, "giallo"), (91.9, "giallo"), (92, "rosso")])
def test_led(livello, colore):
    b = Bidone(1)
    b.imposta_livello(livello)
    assert b.led() == colore


def test_si_riempie_e_poi_viene_svuotato():
    b = Bidone(1, minuti_pieno=1, intervallo=10, attesa_svuotamento=20)
    motivi = [b.avanza(1) for _ in range(150)]
    assert "periodica" in motivi
    assert "svuotamento" in motivi


def test_lettura_ha_i_campi_concordati():
    b = Bidone(7)
    b.imposta_livello(50)
    m = b.lettura("periodica")
    assert list(m) == ["bin_id", "ts", "seq", "evt", "fill_pct", "batt_pct", "flags", "tof_mm", "rssi"]
    assert (m["bin_id"], m["fill_pct"], m["tof_mm"], m["flags"]) == (7, 50, 550, [])
    # Con i millisecondi: nel database due letture dello stesso bidone non possono avere lo stesso orario
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}\+0[12]:00", m["ts"])


def test_svuotamento_e_un_evento_imu():
    m = Bidone(1).lettura("svuotamento")
    assert m["evt"] == "imu"
    assert m["flags"] == ["svuotamento"]


def test_sensore_guasto():
    b = Bidone(1)
    b.guasto = True
    m = b.lettura("periodica")
    assert m["fill_pct"] is None and m["tof_mm"] is None
    assert m["flags"] == ["tof_guasto"]
    assert b.schermo() == "Stato non disponibile"


def test_seq_riparte_da_zero():
    b = Bidone(1)
    b.seq = 65535
    assert b.lettura("periodica")["seq"] == 65535
    assert b.lettura("periodica")["seq"] == 0


def test_il_testo_si_vede_solo_da_pieno():
    b = Bidone(1)
    b.comando({"cmd": "testo", "text": "PIENO"})
    b.imposta_livello(80)
    assert b.schermo() == ""
    b.imposta_livello(95)
    assert b.schermo() == "PIENO"


def test_altri_comandi():
    b = Bidone(1, intervallo=10)
    assert b.comando({"cmd": "leggi"}) is True
    b.comando({"cmd": "intervallo", "minutes": 5})
    assert b.intervallo == 5
    with pytest.raises(ValueError):
        b.comando({"cmd": "boh"})
