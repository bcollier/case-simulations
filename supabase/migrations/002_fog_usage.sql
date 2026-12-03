-- Service-role-only journal. An uncertain outcome keeps its reservation charged for the day.
create table if not exists public.fog_usage (
  id text primary key,
  run_id text,
  started double precision not null,
  exposure numeric not null check (exposure >= 0),
  data jsonb not null
);
alter table public.fog_usage enable row level security;
revoke all on public.fog_usage from anon, authenticated;
grant select, insert, update on public.fog_usage to service_role;
create index if not exists fog_usage_started_idx on public.fog_usage(started);

create or replace function public.fog_spending(since_time double precision)
returns numeric
language sql stable
set search_path = ''
as $$
  select coalesce((select sum(exposure) from public.fog_usage where started >= since_time), 0)
       + coalesce((select sum((call->>'cost')::numeric)
                   from public.fog_runs, lateral jsonb_array_elements(coalesce(data->'api_log','[]'::jsonb)) call
                   where (call->>'t')::double precision >= since_time), 0)
$$;

create or replace function public.fog_reserve(
  event_id text, event_run text, event_start double precision, since_time double precision,
  amount numeric, default_limit numeric, event_data jsonb
)
returns boolean
language plpgsql
set search_path = ''
as $$
declare
  cap numeric;
begin
  perform pg_catalog.pg_advisory_xact_lock(642421291);
  select (data->'access'->>'daily_budget')::numeric into cap from public.fog_runs where id = 'settings';
  cap := coalesce(cap, default_limit);
  if cap > 0 and public.fog_spending(since_time) + amount > cap then
    return false;
  end if;
  insert into public.fog_usage(id, run_id, started, exposure, data)
  values (event_id, event_run, event_start, amount, event_data);
  return true;
end
$$;

revoke execute on function public.fog_spending(double precision) from public, anon, authenticated;
revoke execute on function public.fog_reserve(text, text, double precision, double precision, numeric, numeric, jsonb) from public, anon, authenticated;
grant execute on function public.fog_spending(double precision) to service_role;
grant execute on function public.fog_reserve(text, text, double precision, double precision, numeric, numeric, jsonb) to service_role;
