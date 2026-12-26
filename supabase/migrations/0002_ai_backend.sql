-- 0002: AI/backend foundation. Draft for team review; do not apply to a
-- production Supabase project without RLS tests against that project.
-- Principles: core lessons never depend on AI; no raw child audio; no
-- Akoma Global content; AI drafts are never shown to children directly.

create extension if not exists pgcrypto;

-- ---------------------------------------------------------------- roles
create table if not exists profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  role text not null default 'caregiver'
    check (role in ('caregiver', 'reviewer', 'admin')),
  display_name text check (display_name is null or char_length(trim(display_name)) > 0),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create or replace function public.current_profile_role()
returns text language sql stable security definer set search_path = public
as $$ select role from public.profiles where id = auth.uid() $$;

create or replace function public.is_reviewer()
returns boolean language sql stable security definer set search_path = public
as $$ select coalesce(public.current_profile_role() in ('reviewer', 'admin'), false) $$;

create or replace function public.is_admin()
returns boolean language sql stable security definer set search_path = public
as $$ select coalesce(public.current_profile_role() = 'admin', false) $$;

create or replace function public.touch_updated_at()
returns trigger language plpgsql set search_path = public
as $$ begin new.updated_at = now(); return new; end $$;

drop trigger if exists profiles_touch on profiles;
create trigger profiles_touch before update on profiles
  for each row execute function public.touch_updated_at();

alter table profiles enable row level security;
drop policy if exists "own profile read" on profiles;
create policy "own profile read" on profiles for select
  using (id = auth.uid() or public.is_admin());
drop policy if exists "admin manages profiles" on profiles;
create policy "admin manages profiles" on profiles for all
  using (public.is_admin()) with check (public.is_admin());
-- Caregivers get a profile row from a server-side trigger/job, never by
-- self-assigning a role. Role changes are admin-only (policy above).

-- ------------------------------------------------------- children sync
alter table children
  add column if not exists client_id uuid,
  add column if not exists updated_at timestamptz not null default now(),
  add column if not exists deleted_at timestamptz,
  add column if not exists speech_feedback_enabled boolean not null default false,
  add column if not exists speech_consent_at timestamptz;
update children set client_id = gen_random_uuid() where client_id is null;
alter table children alter column client_id set not null;
create unique index if not exists children_caregiver_client_uidx
  on children (caregiver_id, client_id);
alter table children drop constraint if exists children_speech_consent_check;
alter table children add constraint children_speech_consent_check
  check (not speech_feedback_enabled or speech_consent_at is not null);
drop trigger if exists children_touch on children;
create trigger children_touch before update on children
  for each row execute function public.touch_updated_at();

alter table lesson_progress
  add column if not exists client_id uuid,
  add column if not exists version int not null default 1 check (version >= 1),
  add column if not exists attempts int not null default 0 check (attempts >= 0),
  add column if not exists last_attempt_at timestamptz,
  add column if not exists updated_at timestamptz not null default now();
update lesson_progress set client_id = gen_random_uuid() where client_id is null;
alter table lesson_progress alter column client_id set not null;
create unique index if not exists lesson_progress_caregiver_client_uidx
  on lesson_progress (caregiver_id, client_id);
create index if not exists lesson_progress_child_idx on lesson_progress (child_id, day);
drop trigger if exists lesson_progress_touch on lesson_progress;
create trigger lesson_progress_touch before update on lesson_progress
  for each row execute function public.touch_updated_at();

-- --------------------------------------------------------------- consent
create table if not exists consent_records (
  id uuid primary key default gen_random_uuid(),
  child_id uuid not null references children(id) on delete cascade,
  caregiver_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  consent_type text not null check (consent_type in ('speech_feedback', 'pilot_participation')),
  granted boolean not null,
  method text not null check (method in ('written_form', 'in_app_caregiver', 'verbal_witnessed')),
  recorded_at timestamptz not null default now(),
  revoked_at timestamptz,
  check (revoked_at is null or revoked_at >= recorded_at)
);
create index if not exists consent_child_idx on consent_records (child_id, consent_type, recorded_at desc);
alter table consent_records enable row level security;
drop policy if exists "own consent" on consent_records;
create policy "own consent" on consent_records for all
  using (caregiver_id = auth.uid())
  with check (caregiver_id = auth.uid() and exists (
    select 1 from children c where c.id = child_id and c.caregiver_id = auth.uid()));

-- ------------------------------------------------- content review pipeline
create table if not exists content_drafts (
  id uuid primary key default gen_random_uuid(),
  day int not null check (day between 1 and 90),
  language text not null check (language in ('en', 'tw', 'ga')),
  sound text not null check (char_length(trim(sound)) between 1 and 8),
  source text not null check (source in ('ai_draft', 'team_sample')),
  payload jsonb not null check (jsonb_typeof(payload) = 'object'),
  status text not null default 'pending_review'
    check (status in ('pending_review', 'approved', 'rejected')),
  model_name text,
  prompt_version text,
  created_by uuid references auth.users(id) on delete set null,
  reviewed_by uuid references auth.users(id) on delete set null,
  review_notes text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  reviewed_at timestamptz,
  check ((status = 'pending_review' and reviewed_by is null and reviewed_at is null)
      or (status in ('approved', 'rejected') and reviewed_by is not null and reviewed_at is not null)),
  check (reviewed_by is null or created_by is null or reviewed_by <> created_by)
);
create index if not exists content_drafts_queue_idx
  on content_drafts (status, language, day, created_at);
drop trigger if exists content_drafts_touch on content_drafts;
create trigger content_drafts_touch before update on content_drafts
  for each row execute function public.touch_updated_at();
alter table content_drafts enable row level security;
drop policy if exists "reviewers manage drafts" on content_drafts;
create policy "reviewers manage drafts" on content_drafts for all
  using (public.is_reviewer()) with check (public.is_reviewer());

-- Approved drafts are promoted (copied) into versioned lessons; learners
-- only ever read published lessons, never drafts.
create table if not exists lessons (
  id uuid primary key default gen_random_uuid(),
  day int not null check (day between 1 and 90),
  language text not null check (language in ('en', 'tw', 'ga')),
  sound text not null check (char_length(trim(sound)) between 1 and 8),
  version int not null default 1 check (version >= 1),
  payload jsonb not null check (jsonb_typeof(payload) = 'object'),
  status text not null default 'published' check (status in ('published', 'archived')),
  source_draft_id uuid references content_drafts(id) on delete set null,
  published_by uuid references auth.users(id) on delete set null,
  published_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (day, language, version)
);
create index if not exists lessons_published_idx on lessons (status, language, day);
drop trigger if exists lessons_touch on lessons;
create trigger lessons_touch before update on lessons
  for each row execute function public.touch_updated_at();
alter table lessons enable row level security;
drop policy if exists "authenticated read published lessons" on lessons;
create policy "authenticated read published lessons" on lessons for select
  using (auth.uid() is not null and (status = 'published' or public.is_reviewer()));
drop policy if exists "reviewers manage lessons" on lessons;
create policy "reviewers manage lessons" on lessons for insert
  with check (public.is_reviewer());
drop policy if exists "reviewers update lessons" on lessons;
create policy "reviewers update lessons" on lessons for update
  using (public.is_reviewer()) with check (public.is_reviewer());
drop policy if exists "admin deletes lessons" on lessons;
create policy "admin deletes lessons" on lessons for delete
  using (public.is_admin());

-- ---------------------------------------------- attempts, mastery, speech
create table if not exists sound_attempts (
  id uuid primary key default gen_random_uuid(),
  client_event_id uuid not null,
  child_id uuid not null references children(id) on delete cascade,
  caregiver_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  day int check (day is null or day between 1 and 90),
  sound text not null check (char_length(trim(sound)) between 1 and 8),
  language text not null check (language in ('en', 'tw', 'ga')),
  activity text not null check (activity in ('listen', 'tap', 'trace', 'quiz', 'speech')),
  outcome text not null check (outcome in ('correct', 'close', 'try_again', 'unclear', 'skipped')),
  confidence real check (confidence is null or confidence between 0 and 1),
  model_version text,
  occurred_at timestamptz not null default now(),
  created_at timestamptz not null default now(),
  unique (caregiver_id, client_event_id)
);
create index if not exists sound_attempts_child_sound_idx
  on sound_attempts (child_id, sound, occurred_at desc);
alter table sound_attempts enable row level security;
drop policy if exists "own attempts read" on sound_attempts;
create policy "own attempts read" on sound_attempts for select
  using (caregiver_id = auth.uid());
drop policy if exists "own attempts insert" on sound_attempts;
create policy "own attempts insert" on sound_attempts for insert
  with check (caregiver_id = auth.uid() and exists (
    select 1 from children c where c.id = child_id and c.caregiver_id = auth.uid()
      and c.deleted_at is null));
-- No update/delete policy: attempts are append-only evidence.

create table if not exists speech_feedback_attempts (
  id uuid primary key default gen_random_uuid(),
  client_event_id uuid not null,
  child_id uuid not null references children(id) on delete cascade,
  caregiver_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  day int check (day is null or day between 1 and 90),
  sound text not null check (sound in ('s', 'a', 'm', 'n', 'f', 't')),
  language text not null check (language in ('en', 'tw', 'ga')),
  outcome text not null check (outcome in ('matched', 'close', 'try_again', 'unclear')),
  confidence real check (confidence is null or confidence between 0 and 1),
  model_version text,
  created_at timestamptz not null default now(),
  unique (caregiver_id, client_event_id)
  -- Deliberately no audio column: raw child audio is never stored by default.
);
alter table speech_feedback_attempts enable row level security;
drop policy if exists "own speech attempts read" on speech_feedback_attempts;
create policy "own speech attempts read" on speech_feedback_attempts for select
  using (caregiver_id = auth.uid());
drop policy if exists "consented speech attempts insert" on speech_feedback_attempts;
create policy "consented speech attempts insert" on speech_feedback_attempts for insert
  with check (caregiver_id = auth.uid() and exists (
    select 1 from children c where c.id = child_id and c.caregiver_id = auth.uid()
      and c.speech_feedback_enabled and c.speech_consent_at is not null));

create table if not exists child_sound_mastery (
  child_id uuid not null references children(id) on delete cascade,
  caregiver_id uuid not null references auth.users(id) on delete cascade,
  sound text not null,
  language text not null check (language in ('en', 'tw', 'ga')),
  attempts int not null default 0 check (attempts >= 0),
  correct int not null default 0 check (correct >= 0),
  close_count int not null default 0 check (close_count >= 0),
  mastery_score real not null default 0 check (mastery_score between 0 and 1),
  last_attempt_at timestamptz,
  next_review_at timestamptz,
  updated_at timestamptz not null default now(),
  primary key (child_id, sound, language)
);
alter table child_sound_mastery enable row level security;
drop policy if exists "own mastery read" on child_sound_mastery;
create policy "own mastery read" on child_sound_mastery for select
  using (caregiver_id = auth.uid());
-- Writes happen only through refresh_child_sound_mastery() below.

create or replace function public.refresh_child_sound_mastery(p_child uuid, p_sound text, p_language text)
returns void language plpgsql security definer set search_path = public
as $$
declare v_caregiver uuid; v_attempts int; v_correct int; v_close int; v_last timestamptz; v_score real;
begin
  select caregiver_id into v_caregiver from children where id = p_child;
  if v_caregiver is null or v_caregiver <> auth.uid() then
    raise exception 'child not owned by caller';
  end if;
  select count(*), count(*) filter (where outcome = 'correct'),
         count(*) filter (where outcome = 'close'), max(occurred_at)
    into v_attempts, v_correct, v_close, v_last
    from sound_attempts
   where child_id = p_child and sound = p_sound and language = p_language
     and outcome <> 'skipped';
  v_score := case when v_attempts = 0 then 0
                  else least(1.0, (v_correct + 0.5 * v_close)::real / v_attempts) end;
  insert into child_sound_mastery as m
    (child_id, caregiver_id, sound, language, attempts, correct, close_count,
     mastery_score, last_attempt_at, next_review_at, updated_at)
  values (p_child, v_caregiver, p_sound, p_language, v_attempts, v_correct, v_close,
          v_score, v_last,
          case when v_last is null then null
               when v_score >= 0.85 and v_attempts >= 5 then v_last + interval '7 days'
               when v_score >= 0.6 then v_last + interval '3 days'
               else v_last + interval '1 day' end,
          now())
  on conflict (child_id, sound, language) do update set
    attempts = excluded.attempts, correct = excluded.correct,
    close_count = excluded.close_count, mastery_score = excluded.mastery_score,
    last_attempt_at = excluded.last_attempt_at,
    next_review_at = excluded.next_review_at, updated_at = now();
end $$;

-- ------------------------------------------------------- offline sync log
create table if not exists client_mutations (
  id uuid primary key default gen_random_uuid(),
  caregiver_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  client_mutation_id uuid not null,
  entity text not null check (entity in ('child', 'lesson_progress', 'sound_attempt', 'consent')),
  entity_client_id uuid not null,
  operation text not null check (operation in ('upsert', 'delete')),
  payload_hash text not null check (char_length(payload_hash) between 16 and 128),
  result jsonb not null default '{}'::jsonb check (jsonb_typeof(result) = 'object'),
  applied_at timestamptz not null default now(),
  unique (caregiver_id, client_mutation_id)
);
alter table client_mutations enable row level security;
drop policy if exists "own mutations" on client_mutations;
create policy "own mutations" on client_mutations for all
  using (caregiver_id = auth.uid()) with check (caregiver_id = auth.uid());

revoke all on profiles, consent_records, content_drafts, lessons,
  sound_attempts, speech_feedback_attempts, child_sound_mastery, client_mutations
  from anon;
