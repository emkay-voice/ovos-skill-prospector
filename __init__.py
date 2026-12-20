# Copyright 2026 emkay-voice
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Prospector – OpenVoiceOS' whole ecosystem, asked by voice.

The same answers as the ovos-prospector MCP server, from OVOS Atlas and OVOS
Klondike Mercantile: which skill would take a sentence, which OVOS channel
this device's packages belong to (only something running on the device can
tell), how a skill is doing, what is new in OpenVoiceOS, whether a skill for
something exists, and what removing one would break.

The atlas' files are kept on the device and renewed every six hours while the
network may be used. With local only on (ovos-PHAL-plugin-netpolicy) nothing is
fetched: the answers come from what is kept, and say how old it is.

Made for Emkay, works on any OpenVoiceOS. See README.md.
"""
import re
import threading

from ovos_bus_client.message import Message
from ovos_utils import classproperty
from ovos_utils.process_utils import RuntimeRequirements
from ovos_workshop.decorators import intent_handler
from ovos_workshop.skills import OVOSSkill

from ovos_prospector import Data, Prospector

#: renew the kept files this often, while the network may be used
REFRESH = 6 * 3600
#: answers from files older than this say how old they are
OLD_HOURS = 24
LOCAL_ONLY = "ovos.local_only"
#: OVOS channels by their spoken names in each language the skill speaks (the data's own names are English)
CHANNEL_WORDS = {"stable": "stable", "testing": "testing", "alpha": "alpha"}


def spoken_list(items, word_and):
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + f" {word_and} " + items[-1]


def pretty(name):
    """ovos-skill-date-time.openvoiceos → date time"""
    name = (name or "").split(".")[0].split("/")[-1]
    return re.sub(r"^(ovos|neon|skill)-(skill-)?|-(skill|plugin)$", "", name).replace("-", " ").strip() or name


class ProspectorSkill(OVOSSkill):

    @classproperty
    def runtime_requirements(self):
        # it answers from what is kept when there is no network
        return RuntimeRequirements(
            internet_before_load=False, network_before_load=False,
            requires_internet=False, requires_network=False,
            no_internet_fallback=True, no_network_fallback=True)

    def initialize(self):
        self.local_only = False
        self.p = Prospector(Data(offline=False))
        self.add_event(f"{LOCAL_ONLY}.changed", self.handle_local_only)
        self.add_event(f"{LOCAL_ONLY}.status.response", self.handle_local_only)
        self.bus.emit(Message(f"{LOCAL_ONLY}.status"))
        self.schedule_repeating_event(self.refresh, None, REFRESH, name="prospector-refresh")

    # -- the network: local only, and keeping the files ---------------------------------------------------

    def handle_local_only(self, message):
        self.local_only = bool((message.data or {}).get("enabled"))
        self.p.data.offline = self.local_only
        self.p.data._mem.clear()

    def refresh(self, _=None):
        """Fetch the files the answers need, so they are kept for when the network can't be used."""
        if self.local_only:
            return

        def fetch():
            for path in ("api/repos.json", "api/channels.json", "api/changes.json", "sim.json"):
                try:
                    self.p.data._mem.pop(self.p.data.atlas + path, None)
                    self.p.data.get(path)
                except Exception:  # noqa: BLE001 – the next time will do
                    pass
            try:
                self.p.data.sim(self.lang)
            except Exception:  # noqa: BLE001
                pass
        threading.Thread(target=fetch, daemon=True).start()

    def ask(self, fn, *args, **kw):
        """An answer, or None after saying why there is none (nothing kept, and no network or local only)."""
        try:
            return fn(*args, **kw)
        except LookupError:
            self.speak_dialog("nothing_kept_local_only" if self.local_only else "no_network")
            return None

    def age_note(self, answer):
        hours = (answer or {}).get("data_age_hours")
        if hours and hours > OLD_HOURS:
            self.speak_dialog("data_age", {"days": max(1, round(hours / 24))})

    # -- which skill would take a sentence ------------------------------------------------------------------

    def my_channel(self):
        """The channel most of this device's packages belong to – the pipeline it most likely has."""
        try:
            mostly = self.p.installed().get("mostly")
        except Exception:  # noqa: BLE001
            mostly = None
        return mostly if mostly in CHANNEL_WORDS else "testing"

    @intent_handler("which_skill.intent")
    def handle_which_skill(self, message):
        sentence = (message.data or {}).get("sentence", "").strip()
        if not sentence:
            sentence = self.get_response("which_sentence")
            if not sentence:
                return
        a = self.ask(self.p.follow, sentence, self.lang, self.my_channel())
        if not a:
            return
        if a["kind"] == "intent":
            self.speak_dialog("goes_to_skill", {"sentence": sentence, "skill": pretty(a["skill"]["skill"]),
                                                "stage": pretty(a["taken_by"]), "percent": round(a["skill"]["score"] * 100)})
        else:
            self.speak_dialog(f"goes_to_{a['kind'] or 'fallback'}", {"sentence": sentence})
        self.speak_dialog("it_is_a_simulation")
        self.age_note(a)

    # -- which channel this device is on ---------------------------------------------------------------------

    @intent_handler("my_channel.intent")
    def handle_my_channel(self, message):
        a = self.ask(self.p.installed)
        if not a:
            return
        per = a.get("by_channel") or {}
        if not per:
            self.speak_dialog("no_ovos_packages")
            return
        most = a["mostly"]
        others = {k: v for k, v in per.items() if k != most}
        self.speak_dialog("channel_mostly" if others else "channel_all",
                          {"channel": self.channel_word(most), "count": len(per[most])})
        for ch, pkgs in sorted(others.items(), key=lambda x: -len(x[1])):
            self.speak_dialog("channel_others", {"channel": self.channel_word(ch), "count": len(pkgs),
                                                 "packages": spoken_list([pretty(x) for x in pkgs[:3]], self.and_word())})
        self.age_note(a)

    def word(self, name, default):
        """A word from the skill's own dialog files ("and", "newer than every channel"), in its language."""
        try:
            return self.resources.render_dialog(name) or default
        except Exception:  # noqa: BLE001
            return default

    def and_word(self):
        return self.word("and", "and")

    def channel_word(self, ch):
        if ch in CHANNEL_WORDS:
            return ch
        return self.word("newer_than_all", "newer than every channel") if "newer" in str(ch) else \
            self.word("older_than_all", "older than every channel")

    # -- how a skill is doing -----------------------------------------------------------------------------------

    def resolve(self, spoken):
        """A repo's name in the atlas from what was said ("weather", "date and time")."""
        spoken = (spoken or "").strip().lower()
        if not spoken:
            return None
        for guess in (spoken, spoken.replace(" ", "-"), re.sub(r"\s+(and|og)\s+", "-", spoken).replace(" ", "-")):
            found = self.p.data.find(guess) or self.p.data.find("ovos-skill-" + guess)
            if found:
                return found
        # the names are English; in another language the skill is found by its own sentences there ("vejret")
        if not self.lang.lower().startswith("en"):
            g = self.p.follower(self.lang).guesses(spoken, 1)
            if g and g[0]["score"] >= 0.3:
                found = self.p.data.find(g[0]["skill"].split(".")[0])
                if found:
                    return found
        hits = self.p.search(spoken, limit=1)["results"]
        return hits[0]["name"] if hits and hits[0].get("in_atlas", True) else None

    @intent_handler("skill_status.intent")
    def handle_skill_status(self, message):
        spoken = (message.data or {}).get("skill", "")
        name = self.ask(self.resolve, spoken)
        if name is None:
            self.speak_dialog("dont_know_skill", {"skill": spoken})
            return
        r = self.ask(self.p.repo, name)
        if not r or r.get("error"):
            self.speak_dialog("dont_know_skill", {"skill": spoken})
            return
        chans = [c for c, v in (r.get("channels") or {}).items() if v.get("installs")]
        self.speak_dialog("skill_status", {"skill": pretty(name), "version": r.get("version") or "?",
                                           "to_fix": r["health"]["to_fix"]})
        state = (r.get("pypi") or {}).get("state")
        if state:
            self.speak_dialog(f"pypi_{state}", {"skill": pretty(name)})
        self.speak_dialog("in_channels" if chans else "in_no_channel", {"channels": spoken_list(chans, self.and_word())})
        if r.get("old_names"):
            self.speak_dialog("old_names", {"count": len(r["old_names"])})
        self.age_note(r)

    # -- what is new ----------------------------------------------------------------------------------------------

    @intent_handler("news.intent")
    def handle_news(self, message):
        a = self.ask(self.p.changes, None, 1)
        if not a:
            return
        nights = [n for n in a["nights"] if n["changes"]]
        if not nights:
            self.speak_dialog("nothing_new")
            return
        cs = nights[0]["changes"]
        repos = sorted({c["name"] for c in cs})
        released = [c for c in cs if c.get("kind") in ("pypi", "version")]
        self.speak_dialog("news", {"count": len(cs), "repos": len(repos)})
        if released:
            self.speak_dialog("news_released", {"skills": spoken_list(sorted({pretty(c["name"]) for c in released})[:4], self.and_word())})
        new = [c for c in cs if c.get("kind") == "new"]
        if new:
            self.speak_dialog("news_new", {"count": len(new), "skills": spoken_list([pretty(c["name"]) for c in new[:3]], self.and_word())})
        self.age_note(a)

    # -- is there a skill for … -------------------------------------------------------------------------------

    @intent_handler("find_skill.intent")
    def handle_find_skill(self, message):
        topic = (message.data or {}).get("topic", "").strip()
        if not topic:
            return
        a = self.ask(self.p.search, topic, None, 3)
        if not a:
            return
        if not a["results"] and not self.lang.lower().startswith("en"):
            # the descriptions are English; in another language a skill is found by its own sentences there
            seen = []
            for g in self.p.follower(self.lang).guesses(topic, 10):
                name = self.p.data.find(g["skill"].split(".")[0])
                if name and name not in seen and g["score"] >= 0.2:
                    seen.append(name)
            a["results"], a["found"] = [{"name": n} for n in seen[:3]], len(seen)
        if not a["results"]:
            self.speak_dialog("found_none", {"topic": topic})
            return
        self.speak_dialog("found", {"topic": topic, "count": a["found"],
                                    "skills": spoken_list([pretty(x["name"]) for x in a["results"]], self.and_word())})
        self.age_note(a)

    # -- what would break -----------------------------------------------------------------------------------------

    @intent_handler("would_break.intent")
    def handle_would_break(self, message):
        spoken = (message.data or {}).get("skill", "")
        name = self.ask(self.resolve, spoken)
        if name is None:
            self.speak_dialog("dont_know_skill", {"skill": spoken})
            return
        a = self.ask(self.p.would_break, name)
        if not a:
            return
        here = a.get("installed_here_built_on_it") or []
        if not here:
            self.speak_dialog("breaks_nothing", {"skill": pretty(name)})
        else:
                self.speak_dialog("breaks", {"skill": pretty(name), "count": len(here),
                                         "skills": spoken_list([pretty(x) for x in here[:4]], self.and_word())})
