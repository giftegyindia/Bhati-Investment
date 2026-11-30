-- Run this once in Supabase > SQL Editor
create table ipo_tracking (
  id bigint generated always as identity primary key,
  user_id uuid not null default auth.uid(),
  ipo_name text not null,
  registrar text,
  status text not null default 'applied',
  created_at timestamptz default now()
);
alter table ipo_tracking enable row level security;
create policy "own rows" on ipo_tracking for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- Watchlist (run this too)
create table watchlist (
  id bigint generated always as identity primary key,
  user_id uuid not null default auth.uid(),
  symbol text not null,
  name text,
  unique (user_id, symbol)
);
alter table watchlist enable row level security;
create policy "own rows" on watchlist for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- FII/DII history (backend writes with the service key; no public access)
create table fii_dii (
  date date not null,
  category text not null,
  buy numeric, sell numeric, net numeric,
  primary key (date, category)
);
alter table fii_dii enable row level security;

-- ===== Admin dashboard =====
create table admins (email text primary key);
-- apna Google email admin banane ke liye (ek baar chalayein, apna email likhein):
-- insert into admins values ('your-email@gmail.com');
create function is_admin() returns boolean language sql stable security definer set search_path = public as
  $$ select exists (select 1 from admins where email = auth.jwt() ->> 'email') $$;
alter table admins enable row level security;
create policy "admin reads admins" on admins for select using (is_admin());

create table leads (
  id bigint generated always as identity primary key,
  name text check (char_length(name) <= 80), phone text check (char_length(phone) <= 20), city text check (char_length(city) <= 60),
  status text not null default 'new', created_at timestamptz default now());
alter table leads enable row level security;
create policy "anyone can add lead" on leads for insert with check (true);
create policy "admin manages leads" on leads for all using (is_admin()) with check (is_admin());

create table manual_ipos (
  id bigint generated always as identity primary key,
  symbol text, name text not null, series text not null default 'EQ',
  price text, lot text, open_date date, close_date date, listing_date date, created_at timestamptz default now());
alter table manual_ipos enable row level security;
create policy "public reads ipos" on manual_ipos for select using (true);
create policy "admin manages ipos" on manual_ipos for all using (is_admin()) with check (is_admin());

create table announcements (
  id bigint generated always as identity primary key,
  text text not null check (char_length(text) <= 200), active boolean not null default true, created_at timestamptz default now());
alter table announcements enable row level security;
create policy "public reads announcements" on announcements for select using (true);
create policy "admin manages announcements" on announcements for all using (is_admin()) with check (is_admin());

create table settings (key text primary key, value jsonb not null);
alter table settings enable row level security;
create policy "public reads settings" on settings for select using (true);
create policy "admin manages settings" on settings for all using (is_admin()) with check (is_admin());

create policy "admin reads tracking" on ipo_tracking for select using (is_admin());
create policy "admin reads watchlist" on watchlist for select using (is_admin());
