# Product Definition

## Name

**Burnish** (chosen 2026-12-11). The fork needs its own name and visual identity, because the InfraRecorder logo and graphics derived from it can't be used in derivative software (see [Licensing constraints](#licensing-constraints)).

Why Burnish:

- It says "burn", the plain word the UI uses for writing a disc (see the product guidelines), and adds the sense of a polished finish.
- It's easy to say and spell, and doesn't sound like InfraRecorder, ImgBurn, Brasero, K3b, Xfburn, Nero or other burning tools.
- It had the cleanest conflict check of the shortlist: no Flathub, Homebrew, winget, Debian or Fedora package by that name, no live trademark (only a dead tobacco-goods filing), and only small, unrelated GitHub repositories. See the [name candidates](./tracks/asset-rebrand_20261211/name-candidates.md) for the full table.

Open items: the plain `burnish` GitHub handle and the `.org`, `.com` and `.app` domains are taken, so the organization and website need a variant. Run an official USPTO and EUIPO search for Classes 9 and 42 before the name is announced.

The legacy code keeps the InfraRecorder name; rebranding the old app is out of scope. New code and docs use "Burnish".

## Description

Burnish is a free, open-source CD/DVD/Blu-ray burning application for Linux, Windows and macOS. It's a modernized, cross-platform fork of InfraRecorder (2006–2012).

## Problem

Plenty of people still need to write optical discs: audio CDs for cars and stereos, archival data discs, ISO images, and copies of existing discs. Good free tools for this are scarce or tied to a single platform:

- InfraRecorder was a capable, approachable Windows burner, but development stopped in 2012. It only builds with VS2005/VS2010, depends on WTL/ATL, and ships Windows binaries of cdrtools.
- Linux has capable back ends (libburn, cdrdao, cdrtools) but few maintained desktop front ends with a comparable feature set.
- macOS has almost no free burning tools beyond Finder's basic support.

## Target users

- Desktop users on any of the three platforms who burn audio CDs, data discs or disc images and want a straightforward GUI.
- Archivists and hobbyists who need image creation and burning, disc copying, verification and erasing.
- Former InfraRecorder users moving to a maintained tool, including the community translators whose work lives in `etc/translations`.

## Key goals

1. **Portable core:** separate the burning, filesystem/ISO and audio-codec layers from the Windows GUI, and build them with CMake and modern C++ on Linux, Windows and macOS.
2. **Cross-platform GUI:** replace WTL/ATL with Qt 6. Linux comes first, then Windows, then macOS.
3. **License-clean distribution:** remove or replace every asset whose license doesn't allow it in a derivative program, and give Burnish its own visual identity. The name is chosen, the restricted assets are replaced with placeholders, and the logo and icon set are still to come.
4. **Feature parity:** keep InfraRecorder's main workflows: data, audio, mixed-mode and video DVD projects, image burning, disc copying, erasing and formatting, track ripping, and CD-Text.
5. **Keep translations:** migrate the existing community translations instead of discarding them.

## Non-goals (for now)

- Rewriting the burning stack from scratch when a maintained, license-compatible library will do.
- Explorer/Finder/file-manager shell integration (`src/shell` is Windows-only COM). This can come back later per platform.
- Supporting the legacy VS2005/VS2010 builds once the CMake build replaces them.

## Licensing constraints

The source code is GPLv3. The graphics are **not** GPL, as `readme.txt` explains:

| Asset class | License | Usable in Burnish? |
| --- | --- | --- |
| The official InfraRecorder logo and every graphic that uses it (splash, about, welcome backgrounds, main icon) | CC BY-NC-ND 3.0, plus a ban on use in derivative software | **No.** Replaced with CC0 placeholders. |
| Graphics not derived from Tango (for example the welcome-screen buttons in `src/app/resources/buttons`) | Same terms as the logo | **No.** Replaced with CC0 placeholders. |
| Graphics derived from Tango Desktop Project icons | CC BY-SA 2.5 | Yes, with attribution, and changes stay under BY-SA. |
| Help text in `doc/` and the translations | Not stated; treated as GPLv3 with the program | Yes. The screenshots count as non-Tango graphics and were replaced. |

`ASSETS.md` classifies every non-code file, and `uv run --project tools asset-check` keeps it in sync with the tree. The test audio in `src/tests/data/audio` has no recorded source and must be replaced before a release. Third-party dependencies have their own considerations: cdrtools (CDDL/GPL mix), LAME (MP3 patents expired in 2017), and the WMA codec (needs Microsoft's Windows Media Format SDK, so Windows only).
