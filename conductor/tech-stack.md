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
| Language | C++23 (moved from C++20 on 2026-12-11, for `std::expected` among others) | Decided |
| Build | CMake (3.25+) with presets; dependencies through the system package manager or vcpkg | Decided |
| Windows toolchain | MinGW-w64 (Qt's MinGW kit), because libburnia needs POSIX threads and other POSIX calls | Proposed in ADR 0001 |
| GUI | Qt 6 Widgets | Decided |
| Platform priority | Linux, then Windows, then macOS | Decided |
| Tests | GoogleTest, run through CTest | Proposed |
| CI | GitHub Actions matrix (ubuntu, windows, macos), using current action versions with no deprecated Node 20 actions | Proposed |
| Disc I/O back end | libburn, libisofs and libisoburn (GPLv2+), linked in-process behind Burnish's own `disc` interface on every platform. Linux: distribution packages. macOS: built from source, plus a new IOKit adapter. Windows: built from source with a MinGW portability patch set and a new SPTI adapter. DiscRecording (macOS) and IMAPI2 (Windows) are fallbacks only. See [ADR 0001](../docs/adr/0001-disc-backend.md). | Proposed in ADR 0001 |
| Disc images | libisofs for ISO 9660, Joliet, Rock Ridge and El Torito. UDF and DVD-Video from a port of ckFileSystem's UDF 1.02 writer, without ckCore | Proposed in ADR 0001 |
| Base library | The standard library (`std::filesystem`, `std::thread`) and Qt where a GUI is involved. ckCore is dropped: the disc back end doesn't use it, and the UDF port removes its dependency on it | Proposed in ADR 0001 |
| Audio codecs | Keep the plug-in design. libsndfile (WAV/FLAC/Ogg), libvorbis, LAME. Drop WMA or make it Windows-only. | Proposed |
| Translations | Convert `.irl` files to Qt Linguist `.ts` with a migration script that keeps the existing translations | Proposed |
| Help | Markdown/HTML docs instead of CHM | Proposed |
| Packaging | Linux: AppImage or Flatpak. Windows: an MSI or NSIS installer. macOS: a signed `.dmg` | Not decided |
| Shell integration | Out of scope for now | Deferred |

## External dependencies to evaluate

- **ckCore / ckFileSystem / ckMMC** (Christian Kindahl, kindahl.com). Evaluated in [ADR 0001](../docs/adr/0001-disc-backend.md): GPLv3, Windows-only for drive access, unmaintained since 2012. Only ckFileSystem's UDF and DVD-Video writer is kept, as a port.
- **cdrtools.** Its CDDL/GPL licensing has been disputed for years, and Linux distributions mostly ship the cdrkit fork or libburn instead. Not used: libburn replaces it ([ADR 0001](../docs/adr/0001-disc-backend.md)).
- **libburn / libisofs / libisoburn** (libburnia). Not in vcpkg or Homebrew (except libisofs). Windows and macOS builds build them from release tarballs, with our patches until upstream accepts them.
- **smoke** (`dep/smoke`). A cosmetic "smoke" visual effect during erasing. Candidate for removal.

## Repository tooling

Python scripts in `tools/`, run with `uv run --project tools <command>`. They are development tools only and are not shipped.

| Dependency | Use | License |
| --- | --- | --- |
| Pillow | Reading and writing images for the asset audit and placeholders | MIT-CMU (HPND) |
| pytest | Tests for `tools/` | MIT |
| hatchling | Build backend for the `tools/` package | MIT |
