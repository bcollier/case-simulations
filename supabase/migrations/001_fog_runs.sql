-- One JSON document per run. Service-role access only (RLS on, no policies).
create table if not exists fog_runs (
  id text primary key,
  data jsonb not null,
  updated_at timestamptz not null default now()
);
alter table fog_runs enable row level security;
