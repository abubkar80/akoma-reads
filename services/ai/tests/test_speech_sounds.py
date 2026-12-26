import os
os.environ.setdefault("SUPABASE_JWT_SECRET", "test-secret")
from fastapi.testclient import TestClient
from test_auth_mastery import token
from main import app
client = TestClient(app)
HEADERS = {"Authorization": f"Bearer {token(['caregiver'])}"}


def test_list_speech_test_sounds_returns_initial_set():
    response = client.get("/speech/test-sounds", headers=HEADERS)
    assert response.status_code == 200

    data = response.json()
    assert data["optional"] is True
    assert data["default_enabled"] is False
    assert data["requires_parental_consent"] is True
    assert data["deferred_sounds_note"]

    sounds = data["sounds"]
    letters = [sound["letter"] for sound in sounds]
    assert letters == ["s", "a", "m", "n", "f", "t"]
    assert len(set(letters)) == len(letters)

    day_one_sound = next(sound for sound in sounds if sound["id"] == "s")
    assert day_one_sound["sample_words"]["en"] == "sun"
    assert day_one_sound["needs_native_speaker_review"] is True


def test_list_speech_test_sounds_filters_by_valid_language():
    for language in ("en", "tw", "ga"):
        response = client.get("/speech/test-sounds", params={"language": language}, headers=HEADERS)
        assert response.status_code == 200
        sounds = response.json()["sounds"]
        assert len(sounds) == 6
        assert all(language in sound["languages"] for sound in sounds)


def test_list_speech_test_sounds_rejects_unsupported_language():
    response = client.get("/speech/test-sounds", params={"language": "fr"}, headers=HEADERS)
    assert response.status_code == 422
