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

"""Write the golden utterances: test/end2end/golden_utterances_<lang>.jsonl.

    python tools/golden.py

One row per line of every .intent file, with the intent it should hit: (a|b) becomes its first choice,
[maybe] is left out, and each {slot} gets the example below in that language. Read the result through.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_ID = "ovos-skill-prospector.emkay-voice"
FILL = {
    "en-US": {"sentence": "what time is it", "skill": "weather", "topic": "fairy tales"},
    "da-DK": {"sentence": "hvad er klokken", "skill": "vejret", "topic": "eventyr"},
    "nb-NO": {"sentence": "hva er klokka", "skill": "været", "topic": "vitser"},
    "sv-SE": {"sentence": "vad är klockan", "skill": "vädret", "topic": "skämt"},
    "ca-ES": {"sentence": "quina hora és", "skill": "temps", "topic": "acudits"},
    "de-DE": {"sentence": "wie spät ist es", "skill": "wetter", "topic": "witze"},
    "es-ES": {"sentence": "qué hora es", "skill": "tiempo", "topic": "chistes"},
    "eu-ES": {"sentence": "zer ordu da", "skill": "eguraldia", "topic": "txiste"},
    "fr-FR": {"sentence": "quelle heure est-il", "skill": "météo", "topic": "blagues"},
    "gl-ES": {"sentence": "que hora é", "skill": "tempo", "topic": "chistes"},
    "it-IT": {"sentence": "che ore sono", "skill": "meteo", "topic": "barzellette"},
    "nl-NL": {"sentence": "hoe laat is het", "skill": "weer", "topic": "grappen"},
    "pt-BR": {"sentence": "que horas são", "skill": "tempo", "topic": "piadas"},
    "pt-PT": {"sentence": "que horas são", "skill": "tempo", "topic": "anedotas"},
}


def first(line, fill):
    line = re.sub(r"\[[^\]]*\]", "", line)
    while "(" in line:
        line = re.sub(r"\(([^()|]*)(\|[^()]*)?\)", r"\1", line)
    line = re.sub(r"\{(\w+)\}", lambda m: fill.get(m.group(1), m.group(1)), line)
    return re.sub(r"\s+", " ", line).strip()


def main():
    out = ROOT / "test" / "end2end"
    out.mkdir(parents=True, exist_ok=True)
    for folder in sorted(p for p in (ROOT / "locale").iterdir() if p.is_dir()):
        fill = FILL.get(folder.name, FILL["en-US"])
        seen, lines = set(), []
        for f in sorted(folder.glob("*.intent")):
            for line in f.read_text(encoding="utf-8").splitlines():
                if not line.strip() or line.startswith("#"):
                    continue
                said = first(line, fill)
                if said not in seen:
                    seen.add(said)
                    lines.append(json.dumps({"utterance": said, "lang": folder.name, "skill_id": SKILL_ID,
                                             "intent_label": f.name, "machine_generated": True}, ensure_ascii=False))
        (out / f"golden_utterances_{folder.name}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(folder.name, len(lines))


if __name__ == "__main__":
    main()
