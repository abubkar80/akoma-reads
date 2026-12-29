-- 0003: content packs pin exact published lesson versions for offline use.
-- A pilot/approved pack must contain only native-approved lessons; the
-- application manifest (services/ai/content_pack.py) enforces the same rule
-- before a pack is offered to devices. Sample packs expire.
create table if not exists content_packs (
  id uuid primary key default gen_random_uuid(),
  language text not null check (language in ('en','tw','ga')),
  version int not null check (version >= 1),
  status text not null check (status in ('sample','pilot','approved','archived')),
  min_schema_version int not null default 2 check (min_schema_version >= 1),
  manifest_sha256 text not null check (manifest_sha256 ~ '^[0-9a-f]{64}$'),
  expires_at timestamptz,
  created_by uuid references auth.users(id) on delete set null,
  created_at timestamptz not null default now(),
  unique (language, version),
  check (status <> 'sample' or expires_at is not null)
);
create table if not exists content_pack_lessons (
  pack_id uuid not null references content_packs(id) on delete cascade,
  lesson_id uuid not null references lessons(id) on delete restrict,
  day int not null check (day between 1 and 90),
  payload_sha256 text not null check (payload_sha256 ~ '^[0-9a-f]{64}$'),
  native_review_status text not null
    check (native_review_status in ('sample_not_approved','native_approved')),
  reviewer text,
  primary key (pack_id, day),
  check (native_review_status <> 'native_approved' or reviewer is not null)
);
alter table content_packs enable row level security;
alter table content_pack_lessons enable row level security;
drop policy if exists "authenticated read packs" on content_packs;
create policy "authenticated read packs" on content_packs for select
  using (auth.uid() is not null and (status in ('sample','pilot','approved') or public.is_reviewer()));
drop policy if exists "reviewers manage packs" on content_packs;
create policy "reviewers manage packs" on content_packs for insert
  with check (public.is_reviewer());
drop policy if exists "authenticated read pack lessons" on content_pack_lessons;
create policy "authenticated read pack lessons" on content_pack_lessons for select
  using (auth.uid() is not null);
drop policy if exists "reviewers manage pack lessons" on content_pack_lessons;
create policy "reviewers manage pack lessons" on content_pack_lessons for insert
  with check (public.is_reviewer());
-- Published packs are immutable except archiving: no update/delete policies
-- for pack lessons, and pack updates are reviewer-only status changes via RPC
-- in a later migration. Direct updates are denied by RLS default.
