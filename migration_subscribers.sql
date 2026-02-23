-- RefurbAlerts subscriber table
-- Run against Supabase project: tronhttwvrfhnjopwkwi

create table if not exists refurb_subscribers (
  id                      uuid primary key default gen_random_uuid(),
  email                   text not null unique,
  stripe_customer_id      text,
  stripe_subscription_id  text unique,
  products                text[] not null default array['macbook-pro','macbook-air','ipad-pro'],
  active                  boolean not null default true,
  created_at              timestamptz not null default now(),
  updated_at              timestamptz not null default now()
);

-- Index for fast active subscriber lookups
create index if not exists idx_refurb_subscribers_active
  on refurb_subscribers (active)
  where active = true;

-- Auto-update updated_at
create or replace function set_updated_at()
returns trigger language plpgsql as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

drop trigger if exists set_refurb_subscribers_updated_at on refurb_subscribers;
create trigger set_refurb_subscribers_updated_at
  before update on refurb_subscribers
  for each row execute function set_updated_at();

-- RLS: service role only (no public access)
alter table refurb_subscribers enable row level security;

-- No public policies — all access via service role key only
