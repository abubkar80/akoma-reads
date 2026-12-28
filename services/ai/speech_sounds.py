"""Initial letter sounds selected for testing optional speech feedback.

All entries are team-written development data (not Akoma Global content).
Speech feedback is optional, off by default, and requires written parental
consent before any testing with children aged 3-6.
"""

from typing import Literal

from pydantic import BaseModel, Field

LanguageCode = Literal["en", "tw", "ga"]
SoundCategory = Literal["vowel", "fricative", "nasal", "stop"]


class SpeechTestSound(BaseModel):
    id: str = Field(..., description="Short identifier for the letter sound.")
    letter: str = Field(..., description="Displayed grapheme/letter.")
    ipa: str = Field(..., description="Target phoneme in IPA (baseline reference).")
    category: SoundCategory = Field(
        ..., description="Acoustic/articulatory class used to evaluate recognition reliability."
    )
    languages: list[LanguageCode] = Field(
        ..., description="Target project languages where this sound is planned for testing."
    )
    sample_words: dict[LanguageCode, str | None] = Field(
        ...,
        description=(
            "Team-written sample words for development only. "
            "Null values are pending native-speaker confirmation."
        ),
    )
    rationale: str = Field(
        ..., description="Why this sound is included in the first speech-feedback test set."
    )
    needs_native_speaker_review: bool = Field(
        default=True,
        description="Whether Twi/Ga pronunciation variants and example words still need native-speaker sign-off.",
    )


class SpeechTestSoundsResponse(BaseModel):
    note: str
    optional: bool = True
    default_enabled: bool = False
    requires_parental_consent: bool = True
    deferred_sounds_note: str
    sounds: list[SpeechTestSound]


FIRST_TEST_SOUNDS: tuple[SpeechTestSound, ...] = (
    SpeechTestSound(
        id="s",
        letter="s",
        ipa="/s/",
        category="fricative",
        languages=["en", "tw", "ga"],
        sample_words={"en": "sun", "tw": None, "ga": None},
        rationale=(
            "Continuant fricative with distinct high-frequency energy; "
            "matches the team-written Day 1 sample lesson."
        ),
    ),
    SpeechTestSound(
        id="a",
        letter="a",
        ipa="/a/ (tw/ga), /æ/ (en)",
        category="vowel",
        languages=["en", "tw", "ga"],
        sample_words={"en": "ant", "tw": None, "ga": None},
        rationale=(
            "Open, sustained vowel acquired very early (ages 3-6) with strong "
            "acoustic signal; tests cross-language vowel handling."
        ),
    ),
    SpeechTestSound(
        id="m",
        letter="m",
        ipa="/m/",
        category="nasal",
        languages=["en", "tw", "ga"],
        sample_words={"en": "mat", "tw": None, "ga": None},
        rationale=(
            "One of the earliest consonants mastered by young children; "
            "sustained nasal hum is easier to detect reliably."
        ),
    ),
    SpeechTestSound(
        id="n",
        letter="n",
        ipa="/n/",
        category="nasal",
        languages=["en", "tw", "ga"],
        sample_words={"en": "net", "tw": None, "ga": None},
        rationale=(
            "Early-acquired sustained nasal consonant; useful alongside 'm' "
            "to test whether the model distinguishes similar nasals in child speech."
        ),
    ),
    SpeechTestSound(
        id="f",
        letter="f",
        ipa="/f/",
        category="fricative",
        languages=["en", "tw", "ga"],
        sample_words={"en": "fan", "tw": None, "ga": None},
        rationale=(
            "Stretchable voiceless fricative present across English, Twi and Ga; "
            "tests discrimination against 's' without relying on short bursts."
        ),
    ),
    SpeechTestSound(
        id="t",
        letter="t",
        ipa="/t/",
        category="stop",
        languages=["en", "tw", "ga"],
        sample_words={"en": "tap", "tw": None, "ga": None},
        rationale=(
            "Included intentionally as a benchmark stop consonant to measure "
            "whether short plosives are reliable enough for ages 3-6."
        ),
    ),
)

DEFERRED_SOUNDS_NOTE = (
    "Deferred until baseline accuracy and child-safety checks pass: "
    "late-developing sounds for ages 3-6 (r, l, th, consonant clusters), "
    "additional short stops (p, b, k, g, d), and language-specific Twi/Ga "
    "vowels, digraphs and tone contrasts (e.g. ɛ, ɔ, ky, gy, dw, ŋ) pending native-speaker review."
)


def get_speech_test_sounds(language: LanguageCode | None = None) -> SpeechTestSoundsResponse:
    """Return the first set of letter sounds for speech-feedback testing."""
    sounds = list(FIRST_TEST_SOUNDS)
    if language is not None:
        sounds = [sound for sound in sounds if language in sound.languages]

    return SpeechTestSoundsResponse(
        note=(
            "Team-written draft test set for speech feedback evaluation only. "
            "Not Akoma Global content. Lessons must continue to work if this service is offline."
        ),
        deferred_sounds_note=DEFERRED_SOUNDS_NOTE,
        sounds=sounds,
    )
