# Rhythia iOS port (patches only)

This folder does not contain Rhythia's code. The build workflow clones the open source
[Rhythia/Client](https://github.com/Rhythia/Client) (AGPL-3.0) at a pinned commit, applies
`patch.py` (iOS export preset, mobile renderer, touch settings) and builds an unsigned IPA on a
free GitHub macOS runner. Sideload the IPA with Sideloadly (free Apple ID, re-sign every 7 days).
Modified source stays AGPL-3.0: this patch plus the upstream commit is the complete source.
