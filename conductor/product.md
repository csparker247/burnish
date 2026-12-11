# Product Definition

## Name

**TBD.** The fork will be rebranded. The InfraRecorder logo and graphics derived from it can't be used in derivative software (see [Licensing constraints](#licensing-constraints)), so the fork needs its own name and visual identity. Until one is chosen, use "InfraRecorder" in code and "the fork" in docs.

## Description

A free, open-source CD/DVD/Blu-ray burning application for Linux, Windows and macOS. It's a modernized, cross-platform fork of InfraRecorder (2006–2012).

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
3. **License-clean distribution:** remove or replace every asset whose license doesn't allow it in a derivative program, and give the fork its own name and branding.
4. **Feature parity:** keep InfraRecorder's main workflows: data, audio, mixed-mode and video DVD projects, image burning, disc copying, erasing and formatting, track ripping, and CD-Text.
5. **Keep translations:** migrate the existing community translations instead of discarding them.

## Non-goals (for now)

- Rewriting the burning stack from scratch when a maintained, license-compatible library will do.
- Explorer/Finder/file-manager shell integration (`src/shell` is Windows-only COM). This can come back later per platform.
- Supporting the legacy VS2005/VS2010 builds once the CMake build replaces them.

## Licensing constraints

The source code is GPLv3. The graphics are **not** GPL, as `readme.txt` explains:

| Asset class | License | Usable in the fork? |
| --- | --- | --- |
| The official InfraRecorder logo and every graphic that uses it (splash, about, welcome backgrounds, main icon) | CC BY-NC-ND 3.0, plus a ban on use in derivative software | **No.** Must be replaced. |
| Graphics not derived from Tango (for example the welcome-screen buttons in `src/app/resources/buttons`) | Same terms as the logo | **No.** Must be replaced. |
| Graphics derived from Tango Desktop Project icons | CC BY-SA 2.5 | Yes, with attribution, and changes stay under BY-SA. |
| Help documentation and screenshots in `doc/` | Not stated | Unclear. Needs review, and screenshots will be out of date anyway. |

The repo doesn't record which images fall into which class, so an asset audit is required before release. Third-party dependencies have their own considerations: cdrtools (CDDL/GPL mix), LAME (MP3 patents expired in 2017), and the WMA codec (needs Microsoft's Windows Media Format SDK, so Windows only).
