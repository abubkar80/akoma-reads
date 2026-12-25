# Akoma Reads

An affordable, offline-ready digital version of **Akoma 90**, a 90-day phonics reading programme for children aged 3–6, in English, Twi and Ga.

Built by team **Afrivance AI** for the [ATF AI Challenge](https://www.atfchallenge.org/) (brief: Akoma Global Inc, Education).

> Status: early development. The MVP deadline is 24 March 2027.

## What we are building

- Short daily lessons from a 90-day phonics sequence, with recorded native-speaker audio
- Works on phones, tablets and computers, and offline once lessons are downloaded
- A caregiver view with progress and tips for practising at home
- An admin page so approved lessons and audio can be added without code
- Optional, encouraging speech feedback for a small set of letter sounds, only if testing shows it is reliable and safe for young children's voices

The core lessons never depend on AI. AI is used to draft practice words for human review and for optional pronunciation feedback.

## Stack

| Part | Technology |
|---|---|
| App | React (Vite), progressive web app with offline caching |
| Accounts and data | Supabase (Auth, Postgres with row level security) |
| AI and voice | Python service (FastAPI), used for AI and voice functions only |
| Hosting | To be confirmed (web on Vercel or Netlify) |

## Repository layout

```
web/        React progressive web app
services/ai Python service for AI and speech functions
supabase/   Database migrations and security policies
content/    Sample lessons written by the team (see content/README.md)
docs/       Architecture, privacy and consent, pilot plan
```

## Run locally

Requirements: Node.js 20+, Python 3.11+.

```bash
# Web app
cd web
cp ../.env.example .env.local   # then fill in your own values
npm install
npm run dev

# AI service
cd services/ai
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
pytest
```

## Important rules for this repository

- **No Akoma Global materials** (lessons, text, audio) are committed until Akoma gives written permission. Use the team-written samples in `content/sample`.
- **No child data**: no names, recordings, photos or test results in the repository. See `docs/PRIVACY_AND_CONSENT.md`.
- **No secrets**: keys live in `.env` files that are git-ignored.

## Team

Afrivance AI: Abubakar Usman (lead), Benjamin Ghunney, Peter Gwadenya, Jonathan Ajiji, Nneka Obasun.

## Known issues

None yet.

## Licence

Apache License 2.0. See [LICENSE](LICENSE).
