# Backend / AI contract (draft for team review)

## Ownership
AI/backend only. UI is Benjamin's part. Core lessons work offline and never
depend on `services/ai`, Supabase availability, or any AI model.

## Roles (answers Jonathan's open questions)
- `profiles.role`: `caregiver | reviewer | admin`. Caregivers never
  self-assign; role changes are admin-only under RLS. JWT `app_metadata.roles`
  must mirror `profiles` (server-set only) for the AI service.
- Approved `content_drafts` are promoted by copy into versioned `lessons`
  (`unique(day, language, version)`); learners read published lessons only.
  A draft's creator cannot review it (`reviewed_by <> created_by`).
- `services/ai` auth: forward the caregiver/reviewer Supabase JWT so RLS
  applies; a separate service token exists only for server draft jobs and
  can only produce `pending_review` drafts. Fail closed when unconfigured.

## Offline sync contract
- Local-first. Every entity has a client-generated `client_id` (UUID);
  every queued change has `client_mutation_id` (UUID) + `payload_hash`.
- Replay is idempotent: `unique(caregiver_id, client_mutation_id)` in
  `client_mutations`; attempts dedupe on `unique(caregiver_id, client_event_id)`.
- Progress conflicts: server keeps max `stars`, latest `completed_at`,
  increments `version`; attempts are append-only and never conflict.
- Deletes are tombstones (`children.deleted_at`) until sync acknowledges.
- Content packs are versioned published lessons; a pack update never
  invalidates local progress keyed by `(child client_id, day)`.

## Mastery (phase 1, no vectors)
Rule-based per sound: `score = (correct + 0.5*close) / attempts`.
Weak (<0.6) gets short extra practice, building (<0.85 or <5 attempts)
repeats sooner, mastered reviews at 7 days. Explainable to caregivers,
works offline, no child data leaves the device for recommendations.

## Vectoring phase plan
- Phase 1: no vector database. Nothing to embed yet; approved content is
  small (90 days x 3 languages) and exact lookup wins.
- Phase 2 (only if draft volume makes dedup painful): `pgvector` inside the
  same Supabase Postgres for approved-content/draft similarity and
  sound-confusion neighbours. One system, RLS and backups already apply.
  Embed team-approved text/metadata only, server-side, behind review gate.
- Never embed child voice, nickname, or identity. No separate vector
  service (cost + child-data surface + offline mismatch).

## Speech safety
Optional, off by default, consent record required before any attempt row
(RLS enforces enabled + consent timestamp). No raw audio column exists;
process transiently. Outcomes are encouraging only
(`matched | close | try_again | unclear`). Evaluate false-negative rate on
consented pilot data before enabling for children; a wrong "try again"
must never block lesson progress or stars.

## Before applying 0002 anywhere real
1. Run migration + RLS cross-caregiver denial tests on throwaway Postgres
   with `auth.uid()` shim, then Supabase staging.
2. Backfill `profiles` for existing users; assign reviewer/admin manually.
3. Set `SUPABASE_JWT_SECRET`, `AI_SERVICE_TOKEN`, `ALLOWED_ORIGINS` in the
   host secret store only — never in git.
4. Privacy scan: no Akoma content, child data, or secrets in the diff.

## Content packs (0003, 2026-12-29)
- A pack pins exact lesson versions + payload SHA-256 per item
  (`services/ai/content_pack.py`, canonical NFC JSON, deterministic manifest hash).
- `sample` packs require `expires_at` and can never validate as `pilot`;
  `pilot`/`approved` packs contain only `native_approved` items with a named
  reviewer. Tampered payload, duplicate day, expired pack, and non-monotonic
  version are rejected. Rollback = republish a higher version.
- `POST /content/packs/validate` (reviewer/admin/service) returns the manifest;
  host signing of `manifest_sha256` is a deployment key operation, not in git.
- Migration `0003_content_packs.sql` mirrors the rules in Postgres/RLS.
  Not applied to scenario/production Supabase until RLS tests run there.
