# <img src='https://raw.githubusercontent.com/emkay-voice/ovos-skill-prospector/main/icon.png' card_color='#1E2735' width='50' height='50' style='vertical-align:bottom'/> Prospector

You can ask about the whole of OpenVoiceOS by voice:

- which skill would take a sentence
- which OVOS channel this device's packages belong to
- how a skill is doing
- what is new
- whether there is a skill for something
- what removing a skill would break

It answers from [OVOS Atlas](https://emkay.ai/atlas/) and [OVOS Klondike Mercantile](https://emkay.ai/klondike/), the same as the [ovos-prospector](https://github.com/emkay-voice/ovos-prospector) MCP server. Made for [Emkay](https://emkay.ai), works on any OpenVoiceOS.

> **Alpha** – it works and is tested, but what it says may still change.

## Examples

- "Which skill answers what time is it?" / "Hvilken skill svarer på hvad er klokken?"
- "Which channel are you on?" / "Hvilken kanal er du på?" – for example: *You are mostly on testing: 31 packages are from that channel. 2 are alpha: core and audio.*
- "How is the weather skill doing?" / "Hvordan har vejret skillen det?"
- "What's new in OpenVoiceOS?" / "Hvad er der nyt i OVOS?"
- "Is there a skill for fairy tales?" / "Findes der en skill til vittigheder?"
- "What breaks if I remove the weather skill?" / "Hvad går i stykker hvis jeg fjerner vejret?"

## How it knows

- **Which skill would take a sentence** comes from the atlas map's *Follow a sentence*. It compares your sentence with every skill's own sentences in your language and walks it through the pipeline of the channel this device mostly runs. It is a simulation, and it says so: what is installed here may decide otherwise.
- **Which channel** compares the versions installed on this device with the ranges OpenVoiceOS' stable, testing and alpha channels install. Only something running on the device can tell you this.
- **How a skill is doing, what is new, and what would break** come from the atlas' nightly reading of every repo's code. You can name a skill in your own language ("vejret"), and it is found by its sentences in that language.

## Network and local only

The atlas' files are kept on the device and renewed every six hours while the network may be used. With local only on ([ovos-PHAL-plugin-netpolicy](https://github.com/emkay-voice/ovos-PHAL-plugin-netpolicy)), nothing is fetched: the answers come from what is kept, and when that is more than a day old, it says how old it is. Nothing is sent anywhere, because it only reads emkay.ai's public files.

## Languages

ca-ES, da-DK, de-DE, en-US, es-ES, eu-ES, fr-FR, gl-ES, it-IT, nb-NO, nl-NL, pt-BR, pt-PT and sv-SE – everything it says and hears.

English and Danish are written by hand. Every other language is a machine translation and has only been read through loosely by a native Dane. Corrections are very welcome, via [OVOS Localize](https://openvoiceos.github.io/ovos-localize/) or a pull request.

Following a sentence works in each language the atlas has enough of the skills' own sentences for (19 at the moment). When it can't follow one in your language, it uses English.

## Category
**Information**

## Tags
#openvoiceos #atlas #klondike #developer #about

## Questions and ideas

Ask, share an idea or show what you made in [Store & Skills](https://github.com/orgs/emkay-voice/discussions/categories/store-skills) in Emkay's discussions – reading needs no account. Something that doesn't work goes in this repo's [issues](https://github.com/emkay-voice/ovos-skill-prospector/issues).

## License

Apache-2.0. Made by [emkay-voice](https://github.com/emkay-voice), maintained by Andreas Lorensen.
