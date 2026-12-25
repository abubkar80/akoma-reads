-- Draft schema. Review with the team before applying.
create table if not exists children (
  id uuid primary key default gen_random_uuid(),
  caregiver_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  nickname text not null check (char_length(trim(nickname)) > 0),
  age_band text not null check (age_band in ('3','4','5','6')),
  language text not null check (language in ('en','tw','ga')),
  created_at timestamptz not null default now()
);

create table if not exists lesson_progress (
  id uuid primary key default gen_random_uuid(),
  child_id uuid not null references children(id) on delete cascade,
  caregiver_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
  day int not null check (day between 1 and 90),
  completed_at timestamptz,
  stars int not null default 0 check (stars between 0 and 3),
  unique (child_id, day)
);

alter table children enable row level security;
alter table lesson_progress enable row level security;

create policy "own children" on children for all
  using (caregiver_id = auth.uid()) with check (caregiver_id = auth.uid());

create policy "own progress" on lesson_progress for all
  using (caregiver_id = auth.uid())
  with check (caregiver_id = auth.uid() and exists (
    select 1 from children c where c.id = child_id and c.caregiver_id = auth.uid()));
