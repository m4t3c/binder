-- L'unica cosa che l'app può leggere: bidoni, stato e alternativa consigliata.
-- La vista gira con i permessi del proprietario: l'app vede queste colonne,
-- ma non può leggere le tabelle che ci stanno sotto.

create view public.map_bins as
select
    b.id,
    b.waste_type,
    b.address,
    b.zone,
    extensions.st_y(b.geom::extensions.geometry) as lat,
    extensions.st_x(b.geom::extensions.geometry) as lng,
    s.fill_pct,
    coalesce(s.status, 'non_disponibile') as status,   -- nessuna lettura ancora: icona grigia
    s.alt_bin_id,
    a.address as alt_address,
    s.alt_distance_m,
    s.updated_at
from public.bins b
left join public.bin_state s on s.bin_id = b.id
left join public.bins a on a.id = s.alt_bin_id;

grant select on public.map_bins to anon, authenticated;
