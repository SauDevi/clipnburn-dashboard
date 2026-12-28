-- One row per installer download started. Holds no IP address and nothing about the visitor.
create table if not exists public.site_downloads (
  id bigint generated always as identity primary key,
  downloaded_at timestamptz not null default now(),
  version text not null check (version ~ '^\d{1,4}\.\d{1,4}\.\d{1,4}$')
);
create index if not exists site_downloads_at on public.site_downloads (downloaded_at desc);

alter table public.site_downloads enable row level security;
revoke all on public.site_downloads from anon, authenticated;
grant select on public.site_downloads to authenticated;
grant select, insert on public.site_downloads to service_role;

-- Only the dashboard administrator can read it; only the download function can write it.
drop policy if exists "dashboard admin reads downloads" on public.site_downloads;
create policy "dashboard admin reads downloads" on public.site_downloads for select to authenticated
  using ((select auth.uid()) = '62050dc9-582f-4646-b5ca-a82f9e09c33f'::uuid);

create or replace function public.download_stats(tz text default 'UTC') returns jsonb
language sql stable security invoker set search_path = '' as $$
  with d as (select id, version, downloaded_at, (downloaded_at at time zone tz)::date as day from public.site_downloads),
  t as (select (now() at time zone tz)::date as today)
  select jsonb_build_object(
    'total', (select count(*) from d),
    'today', (select count(*) from d, t where day = today),
    'last7', (select count(*) from d, t where day > today - 7),
    'prev7', (select count(*) from d, t where day > today - 14 and day <= today - 7),
    'days', (select jsonb_agg(jsonb_build_object('d', g::date, 'n', (select count(*) from d where day = g::date)) order by g)
             from t, generate_series((today - 29)::timestamp, today::timestamp, interval '1 day') g),
    'versions', coalesce((select jsonb_agg(jsonb_build_object('v', version, 'n', n) order by n desc)
                 from (select version, count(*) n from d group by version order by n desc limit 6) v), '[]'),
    'recent', coalesce((select jsonb_agg(jsonb_build_object('at', downloaded_at, 'v', version) order by id desc)
               from (select * from d order by id desc limit 6) r), '[]'));
$$;
revoke all on function public.download_stats(text) from public, anon;
grant execute on function public.download_stats(text) to authenticated;
