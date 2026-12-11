# Classification notes (Task 1.3)

Evidence for the non-icon assets. Icon and toolbar findings are in [tango-comparison.md](./tango-comparison.md). Per-file results are in `ASSETS.md`.

## Help sources (`doc/english`, `doc/french`)

- The HTML, CSS, JS and HTML Help project files (`.hhp`, `.hhc`, `.hhk`) state no license. `copyright.html` says "InfraRecorder copyright © 2006-2010 Christian Kindahl". `readme.txt` puts "this program" under GPLv3 and carves out only the graphics, so the help text is classed **GPLv3 (inferred)**, with disposition **keep** as source material for the planned Markdown help. The inference needs the user's sign-off.
- `acknowledgments.html` already credits the Tango Icon Project and CC BY-SA for the derived icons.
- `doc/french` is a translation of the same help. `fr.stp` is a French stop-word list for the HTML Help full-text index. Same class as the English help.
- `doc/french/Gpl-3.0-FR.txt` and `license_agreement_fr.html` are Philippe Verdy's unofficial French translation of the GPLv3 (2007). It allows verbatim copying only, so: **keep unchanged**.

## Help images

- `readme.txt` puts every graphic not derived from Tango under the restricted license. Screenshots of the old UI (`screenshot_*`, `menu_*`, `toolbar_*`, `spacemeter_*`) and `arrow.png` aren't Tango-derived, so they're classed **non-Tango** and **replaced**. They would be out of date in the new app anyway.
- `button_*.bmp` are 23×22 captures of single toolbar buttons. The ones showing Tango icons are **Tango-derived** (keep). `button_burnimage`, `button_copy`, `button_erase` and `button_recordcd` show the non-Tango disc icons, so they're **non-Tango** (replace).
- French and English button captures are byte-identical. The French screenshots are localized versions of the English ones.

## Compiled help (`.chm`)

`etc/translations/help/*.chm` (Czech, French, German, Russian, Thai, Turkish, Ukrainian) and `doc/french/French.chm` were committed by Kindahl on 2010-10-06 to 2010-10-14. Each one embeds the full `images/` folder, including the four non-Tango button captures and the screenshots. A placeholder can't be swapped into a compiled CHM without the HTML Help compiler, so the proposed disposition is **remove**. This drops the only copies of the Czech, German, Russian, Thai, Turkish and Ukrainian help text from the working tree (git history keeps them), and breaks lines 1034–1040 of the legacy NSIS script, which is out of scope for this track.

## Translations (`etc/translations/software/*.irl`)

49 community translations of the `TRSTR` string table. Headers credit translators by name and date (for example, German: Robert Riebisch, Wolfgang Stöggl, Stefan Martens, Thomas Bigler). None states a license. `etc/translations/readme.txt` asked translators to send their files to Kindahl for inclusion in the GPL program, so they're classed **GPLv3 (inferred)**, with disposition **keep** (product goal 5).

## Test audio (`src/tests/data/audio`)

`audio_test_1.wav` and `.aif` are 12 s of 44.1 kHz 16-bit stereo. The other ten files are LAME 3.98.4, libVorbis 1.3.1 and WMA encodings of the same clip, made with InfraRecorder's own codecs (`ENCODER=irVorbis.irc`). They were added by Kindahl on 2011-03-23 with no tags or stated source. Signal analysis shows about 8 s of varying, decorrelated stereo with changing energy and zero-crossing rate (it looks recorded, not synthesized), followed by about 4 s of near-silence. Provenance is **unknown**. Follow-up: when the codec tests are ported, replace the clip with a generated CC0 test signal and recompute the CRCs. Until then, keep it; the legacy `codec.hh` CRCs depend on it.

## License and readme files

- `license.txt` and `license.rtf`: GPLv3 text from the FSF (verbatim copying permitted). The RTF is used by the installers. **Keep.**
- `readme.txt`: Kindahl's original notice. **Keep unchanged** (spec).
- `dep/readme.txt`, `etc/codecs/readme.txt`, `etc/translations/readme.txt`, `etc/translations/install.txt`, `src/shell/readme.txt`: build and translator notes. **GPLv3 (inferred)**, keep.
