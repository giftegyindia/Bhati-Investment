-- Bhati Investment database. Safe to run many times (existing tables are skipped).
-- Run it in Supabase > SQL Editor.

-- IPO tracking and watchlist (users)
create table if not exists ipo_tracking (
  id bigint generated always as identity primary key,
  user_id uuid not null default auth.uid(),
  ipo_name text not null, registrar text, status text not null default 'applied', created_at timestamptz default now());
alter table ipo_tracking enable row level security;
drop policy if exists "own rows" on ipo_tracking;
create policy "own rows" on ipo_tracking for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

create table if not exists watchlist (
  id bigint generated always as identity primary key,
  user_id uuid not null default auth.uid(),
  symbol text not null, name text, unique (user_id, symbol));
alter table watchlist enable row level security;
drop policy if exists "own rows" on watchlist;
create policy "own rows" on watchlist for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- FII/DII history (the backend writes with the secret key; no public access)
create table if not exists fii_dii (
  date date not null, category text not null, buy numeric, sell numeric, net numeric,
  primary key (date, category));
alter table fii_dii enable row level security;

-- Admin
create table if not exists admins (email text primary key);
create or replace function is_admin() returns boolean language sql stable security definer set search_path = public as
  $$ select exists (select 1 from admins where email = auth.jwt() ->> 'email') $$;
alter table admins enable row level security;
drop policy if exists "admin reads admins" on admins;
create policy "admin reads admins" on admins for select using (is_admin());

create table if not exists leads (
  id bigint generated always as identity primary key,
  name text check (char_length(name) <= 80), phone text check (char_length(phone) <= 20), city text check (char_length(city) <= 60),
  status text not null default 'new', created_at timestamptz default now());
alter table leads enable row level security;
drop policy if exists "anyone can add lead" on leads;
create policy "anyone can add lead" on leads for insert with check (true);
drop policy if exists "admin manages leads" on leads;
create policy "admin manages leads" on leads for all using (is_admin()) with check (is_admin());

create table if not exists manual_ipos (
  id bigint generated always as identity primary key,
  symbol text, name text not null, series text not null default 'EQ',
  price text, lot text, open_date date, close_date date, listing_date date, created_at timestamptz default now());
alter table manual_ipos enable row level security;
drop policy if exists "public reads ipos" on manual_ipos;
create policy "public reads ipos" on manual_ipos for select using (true);
drop policy if exists "admin manages ipos" on manual_ipos;
create policy "admin manages ipos" on manual_ipos for all using (is_admin()) with check (is_admin());

create table if not exists announcements (
  id bigint generated always as identity primary key,
  text text not null check (char_length(text) <= 200), active boolean not null default true, created_at timestamptz default now());
alter table announcements enable row level security;
drop policy if exists "public reads announcements" on announcements;
create policy "public reads announcements" on announcements for select using (true);
drop policy if exists "admin manages announcements" on announcements;
create policy "admin manages announcements" on announcements for all using (is_admin()) with check (is_admin());

create table if not exists settings (key text primary key, value jsonb not null);
alter table settings enable row level security;
drop policy if exists "public reads settings" on settings;
create policy "public reads settings" on settings for select using (true);
drop policy if exists "admin manages settings" on settings;
create policy "admin manages settings" on settings for all using (is_admin()) with check (is_admin());

drop policy if exists "admin reads tracking" on ipo_tracking;
create policy "admin reads tracking" on ipo_tracking for select using (is_admin());
drop policy if exists "admin reads watchlist" on watchlist;
create policy "admin reads watchlist" on watchlist for select using (is_admin());

-- Permissions: newer Supabase projects do not give the API roles access to new tables automatically.
grant usage on schema public to anon, authenticated, service_role;
grant all on all tables in schema public to service_role;
grant all on all sequences in schema public to service_role;
grant select on manual_ipos, announcements, settings to anon;
grant insert on leads to anon;
grant select, insert, update, delete on ipo_tracking, watchlist, leads, manual_ipos, announcements, settings to authenticated;

-- ===== Leads: interest column =====
alter table leads add column if not exists interest text check (char_length(interest) <= 60);

-- ===== FII/DII: admin can add past days by hand =====
drop policy if exists "admin manages fii" on fii_dii;
create policy "admin manages fii" on fii_dii for all using (is_admin()) with check (is_admin());
grant select, insert, update, delete on fii_dii to authenticated;

-- ===== IPO analysis reports (PDF) =====
create table if not exists ipo_reports (
  id bigint generated always as identity primary key,
  ipo_name text not null, title text not null check (char_length(title) <= 160), summary text check (char_length(summary) <= 600),
  file_path text not null, created_at timestamptz default now());
alter table ipo_reports enable row level security;
drop policy if exists "public reads reports" on ipo_reports;
create policy "public reads reports" on ipo_reports for select using (true);
drop policy if exists "admin manages reports" on ipo_reports;
create policy "admin manages reports" on ipo_reports for all using (is_admin()) with check (is_admin());
grant select on ipo_reports to anon;
grant select, insert, update, delete on ipo_reports to authenticated;
grant all on ipo_reports to service_role;

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('ipo-analysis', 'ipo-analysis', true, 20971520, array['application/pdf'])
on conflict (id) do update set public = true, file_size_limit = 20971520, allowed_mime_types = array['application/pdf'];
drop policy if exists "public reads ipo pdfs" on storage.objects;
create policy "public reads ipo pdfs" on storage.objects for select using (bucket_id = 'ipo-analysis');
drop policy if exists "admin uploads ipo pdfs" on storage.objects;
create policy "admin uploads ipo pdfs" on storage.objects for insert to authenticated with check (bucket_id = 'ipo-analysis' and public.is_admin());
drop policy if exists "admin updates ipo pdfs" on storage.objects;
create policy "admin updates ipo pdfs" on storage.objects for update to authenticated using (bucket_id = 'ipo-analysis' and public.is_admin());
drop policy if exists "admin deletes ipo pdfs" on storage.objects;
create policy "admin deletes ipo pdfs" on storage.objects for delete to authenticated using (bucket_id = 'ipo-analysis' and public.is_admin());

-- ===== Manual IPO: listing performance fields + hide =====
alter table manual_ipos add column if not exists issue_price numeric, add column if not exists listing_open numeric, add column if not exists listing_close numeric,
  add column if not exists latest_price numeric, add column if not exists hidden boolean not null default false;

-- ===== Corporate actions uploaded from NSE's CSV =====
create table if not exists corp_actions (
  id bigint generated always as identity primary key,
  symbol text not null, company text, purpose text not null, ex_date date, record_date date, face_value text, created_at timestamptz default now(),
  unique (symbol, ex_date, purpose));
alter table corp_actions enable row level security;
drop policy if exists "admin manages corp actions" on corp_actions;
create policy "admin manages corp actions" on corp_actions for all using (is_admin()) with check (is_admin());
grant select, insert, update, delete on corp_actions to authenticated;
grant all on corp_actions to service_role;

-- Apna Google email admin banane ke liye (email badal kar alag se chalayein):
-- insert into admins values ('aapka-email@gmail.com');
