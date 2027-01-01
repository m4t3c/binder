# Database

Postgres 17 su Supabase, regione Francoforte. L'SQL è in `db/migrations/` e si applica in ordine di numero; i bidoni di prova sono in `db/seed.sql`.

| Tabella | Contenuto | Chi scrive | Chi legge |
|---|---|---|---|
| `bins` | Anagrafica: tipo, via, posizione, calibrazione | Noi, con `seed.sql` | Twin, servizi |
| `readings` | Tutte le letture, divise per mese | Twin | Servizi, ML |
| `bin_state` | Ultimo stato e alternativa, una riga per bidone | Twin | Servizi |
| `downlink_queue` | Comandi per i bidoni | Twin | Twin |
| `map_bins` (vista) | Ciò che serve alla mappa | Nessuno | **App** |

## Partizioni
`readings` si usa come una tabella sola, ma è divisa in un pezzo al mese. `pg_partman` crea i pezzi e `pg_cron` lancia ogni notte la manutenzione che prepara i mesi futuri. Con 22 bidoni (circa 2.500 letture al giorno, stima) non è indispensabile: mostra come si regge una rete grande.

## Sicurezza
- L'app usa la chiave pubblica, che chiunque può vedere: per questo può **solo leggere `map_bins`**.
- Due protezioni: i permessi sulle tabelle sono tolti, e la RLS è attiva senza regole, quindi blocca tutto.
- I permessi si tolgono **prima** di creare le tabelle perché le partizioni nuove non ereditano la RLS: altrimenti le letture sarebbero raggiungibili da lì.
- Supabase può segnalare `map_bins` come vista "security definer". È voluto: è ciò che permette di mostrare quelle colonne senza aprire le tabelle.
- Il twin si collega direttamente a Postgres con la password in `.env`.

## Orari
Le colonne sono `timestamptz`: conservano l'istante esatto. Il server resta in UTC, quindi la dashboard di Supabase mostra un'ora in meno (due d'estate). Twin, app e report convertono in `Europe/Rome`.
