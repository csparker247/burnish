# Burnish

Burnish is a free, open-source CD, DVD and Blu-ray burning application for Linux, Windows and macOS. It's a fork of [InfraRecorder](http://infrarecorder.org), the Windows disc burner Christian Kindahl developed from 2006 to 2012.

## Status

Burnish is at an early stage, and there's nothing to download yet. The repository still holds InfraRecorder's Windows code (C++ with WTL/ATL, built with Visual Studio 2005 or 2010), with its restricted artwork replaced by gray placeholders. The plan is to:

1. Build the core with CMake and modern C++ on all three platforms.
2. Replace the Windows-only interface with Qt 6, starting with Linux.
3. Keep InfraRecorder's features: data, audio, mixed-mode and video projects, image burning, copying, erasing, track ripping and CD-Text.
4. Carry over the community translations.

The plans, decisions and work in progress are in [`conductor/`](conductor/index.md).

## Building the legacy code

The inherited code builds only on Windows. See [`CLAUDE.md`](CLAUDE.md) for the solutions, required libraries and steps, and [`readme.txt`](readme.txt) for InfraRecorder's original notes.

## Credits

- **Christian Kindahl** wrote InfraRecorder, and its code is the base of this project.
- **The InfraRecorder translators** wrote the 49 translations in `etc/translations`. Each file credits its translators.
- **The Tango Desktop Project** made the icons that many of the toolbar images come from.

Burnish isn't affiliated with or endorsed by Christian Kindahl or the InfraRecorder project.

## License

- **Code:** GNU General Public License, version 3 or later ([`license.txt`](license.txt)). Burnish is a modified version of InfraRecorder, changed from December 2026 onward. Changed files say so in their headers, and the git history records every change.
- **Graphics:** not covered by the GPL. [`ASSETS.md`](ASSETS.md) lists every non-code file with its license:
  - Images based on Tango icons are CC BY-SA 2.5.
  - InfraRecorder's logo and its other original artwork may not be used in derivative software, so Burnish doesn't include them. They were replaced with generated placeholders released under CC0 1.0.
  - The help text and translations are treated as GPLv3, like the program.
- InfraRecorder's original [`readme.txt`](readme.txt), including its graphics license terms, is kept unchanged.

Check the asset list with `uv run --project tools asset-check`.
