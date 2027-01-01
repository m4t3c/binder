-- pg_partman divide "readings" in una partizione al mese e prepara quelle future.

create schema if not exists partman;
create extension if not exists pg_partman with schema partman;
create extension if not exists pg_cron;

select partman.create_parent(
    p_parent_table    => 'public.readings',
    p_control         => 'ts',
    p_interval        => '1 month',
    p_premake         => 3,               -- quanti mesi futuri tenere pronti
    p_start_partition => '2027-01-01'
);

-- Ogni notte pg_cron lancia la manutenzione (l'orario è in UTC).
select cron.schedule('partizioni-readings', '15 2 * * *', 'call partman.run_maintenance_proc()');
