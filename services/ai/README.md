# Akoma Reads AI Service

Optional FastAPI service for AI-assisted content drafting (for human review) and optional, encouraging speech feedback.

> Core phonics lessons must always work offline even if this service is down. Speech feedback is **optional**, **off by default**, and used only with written parental consent (see [PRIVACY_AND_CONSENT.md](../../docs/PRIVACY_AND_CONSENT.md)).

## Run locally

Requirements: Python 3.11+.

### Windows (PowerShell)

```powershell
cd services\ai
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload
```

### macOS / Linux

```bash
cd services/ai
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

### Quick check

- Health check: `GET http://127.0.0.1:8000/health`
- First speech-feedback test sounds: `GET http://127.0.0.1:8000/speech/test-sounds` (supports `?language=en`, `?language=tw`, or `?language=ga`)
- Interactive API docs: `http://127.0.0.1:8000/docs`
- Run tests: `pytest`

## First letter sounds for speech feedback testing

> All items below are **team-written draft selections** for testing only (not Akoma Global content). Twi and Ga sample words and target pronunciations require native-speaker sign-off before pilot use.

We start with **6 letter sounds** chosen for young children aged 3–6 across English (`en`), Twi (`tw`), and Ga (`ga`). Five are sustained/continuant sounds (easier for young voices and speech models to distinguish reliably), plus one stop consonant (`t`) as a benchmark to check whether short plosives are reliable enough before expanding further.

| Letter | IPA (baseline) | Category | Languages | Sample word (EN) | Twi / Ga sample words | Why included first |
|---|---|---|---|---|---|---|
| `s` | `/s/` | Fricative (continuant) | `en`, `tw`, `ga` | `sun` | Pending native-speaker review | Distinct sustained fricative; matches team-written `content/sample/day-001.json` |
| `a` | `/a/` (`tw`/`ga`), `/æ/` (`en`) | Vowel | `en`, `tw`, `ga` | `ant` | Pending native-speaker review | Open, sustained vowel acquired early; tests cross-language vowel handling |
| `m` | `/m/` | Nasal (continuant) | `en`, `tw`, `ga` | `mat` | Pending native-speaker review | One of the earliest sounds mastered by ages 3–6; steady nasal energy |
| `n` | `/n/` | Nasal (continuant) | `en`, `tw`, `ga` | `net` | Pending native-speaker review | Early-acquired nasal; paired with `m` to check nasal discrimination |
| `f` | `/f/` | Fricative (continuant) | `en`, `tw`, `ga` | `fan` | Pending native-speaker review | Stretchable fricative across all three languages; paired with `s` |
| `t` | `/t/` | Stop (plosive) | `en`, `tw`, `ga` | `tap` | Pending native-speaker review | Benchmark stop consonant to test whether short bursts work reliably for ages 3–6 |

### Deferred sounds (not in the first test batch)

- **Late-developing sounds for ages 3–6:** `r`, `l`, `th`, and consonant clusters (high natural articulation variance in young children).
- **Additional short stops:** `p`, `b`, `k`, `g`, `d` (evaluate `t` first before adding more plosives).
- **Language-specific Twi/Ga vowels, digraphs and tone contrasts:** e.g. `ɛ`, `ɔ`, `ky`, `gy`, `dw`, `ŋ` (require native-speaker review and targeted evaluation data first).

### Go / no-go criteria before enabling in pilot

- Encouraging, non-punitive feedback only (never penalize a child for background noise or developmental speech differences).
- Verified accuracy on children's voices (ages 3–6) with acceptable false-negative rate, tested only with written parental consent.
- No audio recordings or child identifiers committed to git or sent to unreviewed third-party APIs.
