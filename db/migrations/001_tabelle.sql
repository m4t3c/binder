-- Tabelle di base: anagrafica, letture, stato corrente, comandi.

create extension if not exists postgis with schema extensions;

-- Supabase dà alla chiave pubblica dell'app tutti i permessi sulle nuove tabelle.
-- Li togliamo PRIMA di creare le tabelle, così vale anche per le partizioni future.
alter default privileges for role postgres in schema public
    revoke all on tables from anon, authenticated;

-- Anagrafica dei bidoni
create table public.bins (
    id          integer primary key check (id between 1 and 65535),  -- nel pacchetto LoRa è un uint16
    waste_type  text not null check (waste_type in ('plastica', 'carta', 'vetro', 'organico', 'indifferenziato')),
    address     text not null,
    geom        extensions.geography(Point, 4326) not null,          -- "geography": le distanze sono in metri
    zone        text not null,
    is_physical boolean not null default false,
    has_imu     boolean not null default false,
    empty_mm    integer,                                             -- calibrazione: distanza a vuoto
    full_mm     integer                                              -- calibrazione: distanza a pieno
);

create index bins_geom_idx on public.bins using gist (geom);         -- rende veloce la ricerca dei vicini

-- Letture grezze, divise in pezzi per data (i pezzi li crea 002_partizioni.sql)
create table public.readings (
    bin_id   integer not null references public.bins (id),
    ts       timestamptz not null,
    seq      integer not null,
    evt      text not null check (evt in ('avvio', 'periodica', 'imu', 'coperchio_chiuso', 'richiesta')),
    fill_pct smallint check (fill_pct between 0 and 100),            -- null = non valido
    batt_pct smallint check (batt_pct between 0 and 100),            -- null = non misurata
    flags    text[] not null default '{}',
    tof_mm   integer,
    rssi     smallint,
    primary key (bin_id, ts)
) partition by range (ts);

-- Stato corrente: una riga per bidone, scritta dal suo twin
create table public.bin_state (
    bin_id            integer primary key references public.bins (id),
    fill_pct          smallint check (fill_pct between 0 and 100),
    status            text not null check (status in ('ok', 'quasi_pieno', 'pieno', 'non_disponibile')),
    predicted_full_at timestamptz,                                   -- previsione: si usa dopo M1
    predicted_low     timestamptz,
    predicted_high    timestamptz,
    alt_bin_id        integer references public.bins (id),
    alt_distance_m    integer,
    display_text      text,
    updated_at        timestamptz not null default now()
);

-- Comandi inviati ai bidoni
create table public.downlink_queue (
    id         bigint generated always as identity primary key,
    bin_id     integer not null references public.bins (id),
    cmd        text not null check (cmd in ('intervallo', 'testo', 'leggi')),
    payload    jsonb not null default '{}',
    created_at timestamptz not null default now(),
    sent_at    timestamptz                                           -- null = non ancora inviato
);

-- RLS attiva senza regole = nessun accesso diretto con la chiave pubblica.
-- Il twin si collega come proprietario delle tabelle, quindi può scrivere.
alter table public.bins           enable row level security;
alter table public.readings       enable row level security;
alter table public.bin_state      enable row level security;
alter table public.downlink_queue enable row level security;
