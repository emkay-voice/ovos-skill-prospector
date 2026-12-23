"""The skill's answers, from a tiny atlas in files."""
import json
from pathlib import Path

from ovos_bus_client.message import Message

from conftest import names

ROOT = Path(__file__).resolve().parents[1]


def say(**data):
    return Message("x", data)


def test_which_skill_english(skill):
    skill.handle_which_skill(say(sentence="what's the weather like tomorrow"))
    name, data = skill.said[0]
    assert name == "goes_to_skill" and data["skill"] == "weather" and data["percent"] >= 85
    assert names(skill)[1] == "it_is_a_simulation"


def test_which_skill_danish_and_the_others(skill):
    skill.lang = "da-DK"
    skill.handle_which_skill(say(sentence="hvad er klokken"))
    assert skill.said[0][0] == "goes_to_skill" and skill.said[0][1]["skill"] == "date time"
    for sentence, kind in [("stop", "goes_to_stop"), ("spil noget jazz", "goes_to_ocp"),
                           ("hvem er albert einstein", "goes_to_query"), ("lav en sandwich", "goes_to_fallback")]:
        skill.said.clear()
        skill.handle_which_skill(say(sentence=sentence))
        assert names(skill)[0] == kind, sentence


def test_skill_status_by_its_danish_words(skill):
    skill.lang = "da-DK"
    skill.handle_skill_status(say(skill="vejret"))
    assert names(skill)[:4] == ["skill_status", "pypi_unreleased", "in_channels", "old_names"]
    assert skill.said[0][1] == {"skill": "weather", "version": "1.2.0", "to_fix": 2}
    assert skill.said[2][1]["channels"] == "stable og testing"


def test_skill_status_unknown(skill):
    skill.handle_skill_status(say(skill="nothing like it"))
    assert names(skill) == ["dont_know_skill"]


def test_my_channel(skill):
    skill.handle_my_channel(say())
    assert names(skill)[0] in ("channel_mostly", "channel_all")


def test_news(skill):
    skill.handle_news(say())
    assert names(skill) == ["news", "news_released", "news_new"]
    assert skill.said[0][1] == {"count": 2, "repos": 2}


def test_would_break(skill):
    skill.handle_would_break(say(skill="workshop"))
    assert names(skill)[0] in ("breaks", "breaks_nothing")


def test_local_only_with_nothing_kept(skill):
    skill.handle_local_only(Message("ovos.local_only.changed", {"enabled": True}))
    assert skill.p.data.offline
    skill.handle_news(say())
    assert names(skill) == ["nothing_kept_local_only"]


#: Emkay's languages (emkay-voice/design's languages.json) have every text. Other
#: languages come one file at a time from OVOS Localize, so they may be partial.
LANGS = ["ca-ES", "da-DK", "de-DE", "en-US", "es-ES", "eu-ES", "fr-FR", "gl-ES", "it-IT", "nb-NO", "nl-NL",
         "pt-BR", "pt-PT", "sv-SE"]


def test_every_language_has_every_file():
    want = {f.name for f in (ROOT / "locale" / "en-US").iterdir()}
    for lang in (ROOT / "locale" / name for name in LANGS):
        assert {f.name for f in lang.iterdir()} == want, lang.name
        assert json.loads((lang / "skill.json").read_text())["skill_id"] == "ovos-skill-prospector.emkay-voice"


def test_how_is_something_doing_needs_the_word_skill():
    """"how is grandma doing" and "como está o tempo" are not about a skill."""
    for f in (ROOT / "locale" / name / "skill_status.intent" for name in LANGS):
        for line in f.read_text(encoding="utf-8").splitlines():
            assert "skill" in line.replace("{skill}", ""), f"{f.parent.name}: {line}"
        assert "skill" in f.with_suffix(".required").read_text(encoding="utf-8").split()
