# Architecture (draft)

```
Browser (React PWA, offline cache) --> Supabase (Auth, Postgres + row level security)
            |
            +--> AI service (FastAPI, Python): optional speech feedback, content drafting for review
```

- Lessons and audio are cached in the browser after the first download, so a lesson can run offline.
- Progress is stored locally first and synchronised when the device is online.
- The AI service is optional. If it is unavailable, lessons still work.
- Each caregiver can only read and change their own children's records (row level security).
- Children are identified by a nickname chosen by the caregiver, never a full name.

Open decisions: speech model (open model or cloud API), audio format and compression, hosting for the AI service.
