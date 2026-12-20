"""Shared fixtures: the skill on a fake bus, answering from a tiny atlas in files (no network). The package is
installed (pip install -e .), so it is imported as ovos_skill_prospector."""
import itertools
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

_TMP = tempfile.mkdtemp(prefix="prospector-tests-")
os.environ["XDG_CONFIG_HOME"] = os.path.join(_TMP, "config")
os.environ["XDG_DATA_HOME"] = os.path.join(_TMP, "data")

import pytest  # noqa: E402

PIPE = ["ovos-stop-pipeline-plugin-high", "ovos-ocp-pipeline-plugin-high", "ovos-padatious-pipeline-plugin-high",
        "ovos-padatious-pipeline-plugin-medium", "ovos-common-query-pipeline-plugin", "ovos-fallback-pipeline-plugin-low"]
_ids = itertools.count(1)


def repo(name, built_on=(), **kw):
    return {"name": name, "full": f"OpenVoiceOS/{name}", "kind": "skill" if "skill" in name else "library",
            "summary": kw.get("summary", ""), "package": name, "version": "1.2.0", "built_on": list(built_on),
            "channels": {"stable": {"installs": ">=1.0,<2.0"}, "testing": {"installs": ">=1.1"}},
            "health": {"to_fix": 2, "to_look_at": 0, "findings": []}, "pypi": {"state": "unreleased"},
            "old_names": [{"old": "speak", "new": "ovos.utterance.speak"}]}


@pytest.fixture()
def atlas(tmp_path):
    root = tmp_path / "atlas"
    (root / "api" / "repos").mkdir(parents=True)
    repos = {"ovos-workshop": repo("ovos-workshop"),
             "ovos-skill-weather": repo("ovos-skill-weather", ["ovos-workshop"], summary="the weather forecast"),
             "ovos-skill-date-time": repo("ovos-skill-date-time", ["ovos-workshop"])}
    for n, r in repos.items():
        (root / "api" / "repos" / f"{n}.json").write_text(json.dumps(r))
    (root / "api" / "repos.json").write_text(json.dumps({"repos": repos}))
    (root / "api" / "channels.json").write_text(json.dumps({"channels": {
        "stable": {"pipeline": PIPE, "pins": {"pytest": ">=1,<99", "ovos-workshop": ">=1,<2"}},
        "alpha": {"pipeline": PIPE, "pins": {"pluggy": ">=0.1"}}}}))
    (root / "api" / "changes.json").write_text(json.dumps({"nights": [{"date": "2026-12-21", "changes": [
        {"name": "ovos-skill-weather", "kind": "pypi", "what": "released on PyPI: 1.2.0"},
        {"name": "ovos-skill-hello", "kind": "new", "what": "joined the atlas"}]}]}))
    en = [[1, "ovos-skill-date-time.openvoiceos", {"what_time_is_it": ["what time is it"]}],
          [2, "ovos-skill-weather.openvoiceos", {"weather": ["(what's|what is) the weather [like] [today|tomorrow]"]}]]
    (root / "sim.json").write_text(json.dumps({"pipelines": {"": PIPE, "stable": PIPE, "testing": PIPE}, "skills": en,
                                               "light": ["the", "is"], "stop": ["stop"], "ocp": ["play {query}"], "q": ["who"],
                                               "langs": [{"code": "en-US", "cover": 1}, {"code": "da-DK", "cover": 1}]}))
    (root / "sim-da-DK.json").write_text(json.dumps({"skills": [
        [1, "ovos-skill-date-time.openvoiceos", {"what_time_is_it": ["hvad er klokken"]}],
        [2, "ovos-skill-weather.openvoiceos", {"weather": ["hvordan er vejret [i dag|i morgen]"]}]],
        "light": ["er", "i"], "stop": ["stop"], "ocp": ["spil {query}"], "q": ["hvem"]}))
    kl = tmp_path / "skills.json"
    kl.write_text("[]")
    return root, kl


@pytest.fixture
def skill(atlas, tmp_path):
    from ovos_utils.fakebus import FakeBus
    from ovos_prospector import Data, Prospector
    from ovos_skill_prospector import ProspectorSkill
    ProspectorSkill.__del__ = lambda self: None
    ProspectorSkill.lang = property(lambda self: getattr(self, "_test_lang", "en-US"),
                                    lambda self, value: setattr(self, "_test_lang", value))
    bus = FakeBus()
    s = ProspectorSkill(bus=bus, skill_id=f"ovos-skill-prospector.test{next(_ids)}")
    root, kl = atlas
    s.p = Prospector(Data(atlas=root.as_uri() + "/", klondike=kl.as_uri(), cache=str(tmp_path / "cache")))
    s.said = []
    s.speak_dialog = lambda name, data=None, *a, **k: s.said.append((name, dict(data or {})))
    s.get_response = lambda *a, **k: None
    yield s
    s.shutdown()


def names(skill):
    return [n for n, _ in skill.said]
