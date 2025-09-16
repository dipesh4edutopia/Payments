-- Migration: users.id to UUID and align references
-- Run in Supabase SQL editor. Review and adjust FK names as needed for your schema.

-- 0) Extensions
create extension if not exists "uuid-ossp";
create extension if not exists pgcrypto; -- for gen_random_uuid on some setups

-- 1) Add new UUID primary key column to users
alter table public.users add column if not exists id_uuid uuid not null default uuid_generate_v4();

-- 2) Backfill existing rows (default already sets for nulls)
update public.users set id_uuid = coalesce(id_uuid, uuid_generate_v4());

-- 3) Add unique index on id_uuid
create unique index if not exists users_id_uuid_key on public.users(id_uuid);

-- 4) Add temporary mapping view to help backfills from integer id -> uuid
create or replace view public.v_users_id_map as
select id::text as old_id_text, id as old_id_int, id_uuid as new_id_uuid, email, username from public.users;

-- 5) Psychologists.user_id -> UUID
-- If psychologists.user_id is integer, add a new uuid column, backfill, then swap.
-- Adjust table/column names if different in your schema.
alter table if exists public.psychologists add column if not exists user_id_uuid uuid;

update public.psychologists p
set user_id_uuid = u.id_uuid
from public.users u
where cast(p.user_id as text) = cast(u.id as text) -- handles int/text
  and p.user_id_uuid is null;

-- If there is a FK, drop it before swap (adjust constraint name accordingly)
-- alter table public.psychologists drop constraint if exists psychologists_user_id_fkey;

-- Swap columns: drop old, rename new
alter table if exists public.psychologists drop column if exists user_id;
alter table if exists public.psychologists rename column user_id_uuid to user_id;

-- Recreate FK (optional)
-- alter table public.psychologists add constraint psychologists_user_id_fkey foreign key (user_id) references public.users(id_uuid) on delete cascade;

-- 6) Align psychologist_codes.used_by_user_id to reference users UUIDs
-- If column exists and is uuid already, no type change needed; just add FK.
-- If it is not uuid, run an alter type. Here we assume it's already uuid from your schema.
-- Optionally backfill from prior app users: skip unless you had stored integers previously.
-- Add FK (optional):
-- alter table public.psychologist_codes drop constraint if exists psychologist_codes_used_by_user_id_fkey;
-- alter table public.psychologist_codes add constraint psychologist_codes_used_by_user_id_fkey foreign key (used_by_user_id) references public.users(id_uuid) on delete set null;

-- 7) Promote id_uuid to primary key
-- Drop old PK and related FKs first if needed
alter table public.users drop constraint if exists users_pkey;

-- Add new PK on id_uuid
alter table public.users add constraint users_pkey primary key (id_uuid);

-- 8) Drop old integer id and rename id_uuid to id (API compatibility)
alter table public.users drop column if exists id;
alter table public.users rename column id_uuid to id;

-- 9) Update unique indexes if necessary
-- (email/username uniques remain)

-- 10) Clean up helper view
drop view if exists public.v_users_id_map;

-- Note: Review RLS policies/FKs after this migration and re-create as needed.
