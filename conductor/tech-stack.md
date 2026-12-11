# Tech Stack

## Current (inherited, 2012)

| Area | Technology |
| --- | --- |
| Language | C++ (MSVC 2005/2010 dialect, `TCHAR`/Win32 strings, `__int64`) |
| GUI | WTL + ATL (Windows only) |
| Build | Visual Studio solutions (`src/infrarecorder_vc10.sln`, `_vc08.sln`), plus `makelinks.bat` |
| Platforms | Windows x86/x64 |
| Disc I/O | `CCore`: runs cdrtools (`cdrecord`, `readcd`, `cdda2wav`) and parses their output. `CCore2`: direct MMC through ckMMC |
| Filesystem/ISO | ckFileSystem |
| Base library | ckCore (streams, processes, files) |
| Audio codecs | Plug-in `.irc` DLLs: wave, libsndfile, Vorbis (libogg/libvorbis), LAME, WMA (Windows Media Format SDK) |
| Images | libpng |
| Tests | CxxTest (one codec round-trip suite) |
| Translations | `.irl` UTF-16 INI files plus the `TRSTR` X-macro string table |
| Help | CHM (HTML Help Workshop) |
| Installer | NSIS and WiX |
| Shell integration | ATL COM Explorer extension |

## Target

| Area | Decision | Status |
| --- | --- | --- |
| Language | C++20 | Decided |
| Build | CMake (3.25+) with presets; dependencies through the system package manager or vcpkg | Decided |
| GUI | Qt 6 Widgets | Decided |
| Platform priority | Linux, then Windows, then macOS | Decided |
| Tests | GoogleTest, run through CTest | Proposed |
| CI | GitHub Actions matrix (ubuntu, windows, macos), using current action versions with no deprecated Node 20 actions | Proposed |
| Disc I/O back end | **Open.** Options: (a) port or extend ckMMC/ckFileSystem, (b) libburn + libisofs (strong on Linux, weaker elsewhere), (c) a back-end interface with a different implementation per platform. Evaluate each option's license, platform coverage and maintenance status. | To decide |
| Base library | Replace ckCore with the standard library (`std::filesystem`, `std::thread`) and Qt where a GUI is involved; keep it only where the chosen back end needs it | To decide |
| Audio codecs | Keep the plug-in design. libsndfile (WAV/FLAC/Ogg), libvorbis, LAME. Drop WMA or make it Windows-only. | Proposed |
| Translations | Convert `.irl` files to Qt Linguist `.ts` with a migration script that keeps the existing translations | Proposed |
| Help | Markdown/HTML docs instead of CHM | Proposed |
| Packaging | Linux: AppImage or Flatpak. Windows: an MSI or NSIS installer. macOS: a signed `.dmg` | Not decided |
| Shell integration | Out of scope for now | Deferred |

## External dependencies to evaluate

- **ckCore / ckFileSystem / ckMMC** (Christian Kindahl, kindahl.com). These aren't vendored; the build finds them through `CKROOTDIR`, `CKCOREDIR`, `CKFILESYSTEMDIR` and `CKMMCDIR`. Check their availability, license and non-Windows support before relying on them.
- **cdrtools.** Its CDDL/GPL licensing has been disputed for years, and Linux distributions mostly ship the cdrkit fork or libburn instead. The fork should not need bundled cdrtools binaries.
- **smoke** (`dep/smoke`). A cosmetic "smoke" visual effect during erasing. Candidate for removal.

## Repository tooling

Python scripts in `tools/`, run with `uv run --project tools <command>`. They are development tools only and are not shipped.

| Dependency | Use | License |
| --- | --- | --- |
| Pillow | Reading and writing images for the asset audit and placeholders | MIT-CMU (HPND) |
| pytest | Tests for `tools/` | MIT |
| hatchling | Build backend for the `tools/` package | MIT |
