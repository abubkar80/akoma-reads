# Supabase scenario host hardening

The slim self-hosted Supabase scenario (Postgres, GoTrue, PostgREST, Kong,
AI service) keeps its real configuration on the server only. Two of those
files carry secrets and must never be committed to any repo:

- `kong.yml` — Kong declarative config; contains the anon and service-role
  key-auth credentials.
- `init.sql` — database role setup; contains role passwords.

Also secret-bearing on the host: `.env` and `.secrets`.

## Required permissions (fixed 29 Dec 2026)

`kong.yml` and `init.sql` were found world-readable (`644`) on the scenario
host. Both are now `600`, with dated backups (`*.bak-20261229`, also `600`)
kept beside them on the server.

- `kong.yml`: mode `600`, owned by the Kong container user (uid/gid 1001)
  so the container can still read its bind-mounted config after a restart.
  Owner-only permissions with the wrong owner would break Kong on restart.
- `init.sql`: mode `600`. The database entrypoint reads it as root during
  first initialisation only.
- `.env`, `.secrets`: mode `600` (already correct).
- `compose.yml`: mode `660`; it references secrets, it does not embed them.

## Verify after any change

1. `ls -l` on the scenario directory: no secret-bearing file world-readable.
2. Restart Kong and confirm it reports healthy.
3. AI health endpoint returns 200.
4. Anonymous REST access to `children` returns 401 (RLS/grant denial).
5. Scenario seed/RLS proof passes: cross-caregiver denial, anon 401,
   published lessons readable, drafts hidden from caregivers, visible to
   reviewers.

All five were verified on 29 Dec 2026 after the permission fix and a Kong
restart.

## Rules

- Never commit the real `kong.yml`, `init.sql`, `.env`, or `.secrets`.
  Templates with placeholders only.
- No child data and no Akoma Global content in any repo.
- This scenario is for sample-labelled testing only. It is not a pilot
  environment: no SMTP, single node, same-disk backups. Pilot still needs
  native-speaker content review, consent/privacy sign-off, and a production
  Supabase decision (Cloud or a larger VPS) before any real child uses it.
