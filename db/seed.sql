-- 22 bidoni nel centro storico di Modena: 2 fisici (1 e 2) e 20 simulati.
-- Le posizioni sono punti delle vie presi da OpenStreetMap: NON sono bidoni reali del comune.
-- I due fisici sono dello stesso tipo, così nella demo possono proporsi a vicenda.
-- La calibrazione (empty_mm, full_mm) resta vuota: si misura con l'hardware.
-- st_point vuole prima la longitudine e poi la latitudine.

insert into public.bins (id, waste_type, address, geom, zone, is_physical, has_imu) values
    (1, 'plastica', 'Piazza Grande', extensions.st_point(10.9256171, 44.6459433)::extensions.geography, 'sud-ovest', true, true),
    (2, 'plastica', 'Piazza Mazzini', extensions.st_point(10.9271680, 44.6466307)::extensions.geography, 'nord-est', true, false),
    (3, 'plastica', 'Via Ganaceto', extensions.st_point(10.9250793, 44.6490397)::extensions.geography, 'nord-ovest', false, false),
    (4, 'plastica', 'Via Sant''Eufemia', extensions.st_point(10.9232187, 44.6471717)::extensions.geography, 'nord-ovest', false, false),
    (5, 'plastica', 'Via Fonteraso', extensions.st_point(10.9296596, 44.6472661)::extensions.geography, 'nord-est', false, false),
    (6, 'plastica', 'Via dei Servi', extensions.st_point(10.9237175, 44.6447164)::extensions.geography, 'sud-ovest', false, false),
    (7, 'plastica', 'Via Canalino', extensions.st_point(10.9268633, 44.6440695)::extensions.geography, 'sud-est', false, false),
    (8, 'plastica', 'Largo Sant''Agostino', extensions.st_point(10.9216474, 44.6483946)::extensions.geography, 'nord-ovest', false, false),
    (9, 'carta', 'Piazza Roma', extensions.st_point(10.9291184, 44.6481856)::extensions.geography, 'nord-est', false, false),
    (10, 'carta', 'Piazza Matteotti', extensions.st_point(10.9255365, 44.6477399)::extensions.geography, 'nord-ovest', false, false),
    (11, 'carta', 'Via Carteria', extensions.st_point(10.9229485, 44.6469777)::extensions.geography, 'nord-ovest', false, false),
    (12, 'carta', 'Via San Carlo', extensions.st_point(10.9272546, 44.6455412)::extensions.geography, 'sud-est', false, false),
    (13, 'carta', 'Via Selmi', extensions.st_point(10.9243984, 44.6441993)::extensions.geography, 'sud-ovest', false, false),
    (14, 'carta', 'Via Berengario', extensions.st_point(10.9232004, 44.6498927)::extensions.geography, 'nord-ovest', false, false),
    (15, 'carta', 'Via Gallucci', extensions.st_point(10.9286094, 44.6435747)::extensions.geography, 'sud-est', false, false),
    (16, 'vetro', 'Piazza XX Settembre', extensions.st_point(10.9260190, 44.6451785)::extensions.geography, 'sud-est', false, false),
    (17, 'vetro', 'Via Taglio', extensions.st_point(10.9246427, 44.6488558)::extensions.geography, 'nord-ovest', false, false),
    (18, 'vetro', 'Via Farini', extensions.st_point(10.9278468, 44.6466266)::extensions.geography, 'nord-est', false, false),
    (19, 'vetro', 'Via Cesare Battisti', extensions.st_point(10.9265686, 44.6473837)::extensions.geography, 'nord-est', false, false),
    (20, 'vetro', 'Via Albinelli', extensions.st_point(10.9252025, 44.6448859)::extensions.geography, 'sud-ovest', false, false),
    (21, 'vetro', 'Via Mondatora', extensions.st_point(10.9258531, 44.6445007)::extensions.geography, 'sud-est', false, false),
    (22, 'vetro', 'Via Saragozza', extensions.st_point(10.9260419, 44.6421930)::extensions.geography, 'sud-est', false, false)
on conflict (id) do nothing;
