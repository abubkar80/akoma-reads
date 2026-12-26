# AI Service — Sketch Schema (Draft for Supabase)

> Status: draft sketch for the team to review before writing the next SQL migration in `supabase/migrations/`.
> Follows [0001_init.sql](../supabase/migrations/0001_init.sql) conventions (`uuid` PKs, `en`/`tw`/`ga`, `day` 1–90, caregiver RLS) and [PRIVACY_AND_CONSENT.md](PRIVACY_AND_CONSENT.md).

## 1. `content_drafts` (AI-drafted practice words & activities for human review)

Nothing drafted by AI is shown to children directly. Drafts stay `pending_review` until a team member / native speaker approves them.

| Column | Type | Notes |
|---|---|---|
| `id` | `uuid` (PK) | `default gen_random_uuid()` |
| `day` | `int` | `check (day between 1 and 90)` |
| `language` | `text` | `check (language in ('en', 'tw', 'ga'))` |
| `sound` | `text` | Target letter sound (e.g. `s`, `a`, `m`, `n`, `f`, `t`) |
| `source` | `text` | `ai_draft` \| `team_sample` (never Akoma Global content without written permission) |
| `payload` | `jsonb` | Drafted practice words / activities matching [content/sample/day-001.json](../content/sample/day-001.json) |
| `status` | `text` | `pending_review` \| `approved` \| `rejected` (default `pending_review`) |
| `model_name` | `text` (nullable) | Which AI model generated the draft (e.g. Gemini model id) |
| `created_by` | `uuid` (nullable) | References `auth.users(id)` |
| `reviewed_by` | `uuid` (nullable) | References `auth.users(id)` |
| `review_notes` | `text` (nullable) | Native-speaker / pedagogy feedback |
| `created_at` | `timestamptz` | `default now()` |
| `reviewed_at` | `timestamptz` (nullable) | Set when approved or rejected |

**Access / RLS:** Admin/reviewer accounts only. Learners only consume approved content.

---

## 2. Optional speech-feedback opt-in (addition to `children`)

Speech feedback is **optional and off by default**. Add two minimal columns to `children` (or track in a dedicated consent table):

| Column | Type | Notes |
|---|---|---|
| `speech_feedback_enabled` | `boolean` | `not null default false` |
| `speech_consent_at` | `timestamptz` (nullable) | Set only after caregiver opts in (written pilot consent stays privately outside git) |

---

## 3. `speech_feedback_attempts` (privacy-safe speech evaluation log)

Used to test whether speech feedback is reliable and safe for ages 3–6 on the first 6 sounds (`s`, `a`, `m`, `n`, `f`, `t`).

| Column | Type | Notes |
|---|---|---|
| `id` | `uuid` (PK) | `default gen_random_uuid()` |
| `child_id` | `uuid` | References `children(id) on delete cascade` |
| `caregiver_id` | `uuid` | `default auth.uid()` references `auth.users(id) on delete cascade` |
| `day` | `int` (nullable) | `check (day between 1 and 90)` |
| `sound` | `text` | Target letter sound (initial test set: `s`, `a`, `m`, `n`, `f`, `t`) |
| `language` | `text` | `check (language in ('en', 'tw', 'ga'))` |
| `outcome` | `text` | `matched` \| `close` \| `try_again` \| `unclear` (encouraging UI only) |
| `confidence` | `real` (nullable) | Model confidence `0.0–1.0` for reliability evaluation |
| `model_version` | `text` (nullable) | Speech model / backend identifier for testing comparisons |
| `created_at` | `timestamptz` | `default now()` |

**Privacy & RLS rules:**
- Same caregiver RLS policy as `lesson_progress` in [0001_init.sql](../supabase/migrations/0001_init.sql) (`caregiver_id = auth.uid()` and child belongs to caregiver).
- **No raw child audio stored by default** — process audio transiently in memory. If encrypted pilot audio is ever collected with written parental consent, keep it in a private encrypted Supabase Storage bucket with scheduled deletion after the pilot.
- Core lessons never depend on this table or on `services/ai`.

---

## Open questions

1. **Admin/reviewer role check:** How should we identify reviewers in RLS for `content_drafts` (e.g., a `user_roles` / `profiles` table or JWT app metadata)?
2. **Approved lessons storage:** Should approved `content_drafts` be promoted into a separate `lessons` table, or read directly where `status = 'approved'`?
3. **Auth flow for `services/ai`:** Prefer forwarding the caregiver's Supabase JWT so RLS applies automatically, or writing via server-side service role only for admin/draft jobs?
