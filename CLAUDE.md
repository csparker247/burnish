# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

This repository is **Burnish**, a cross-platform fork of InfraRecorder; plans and decisions live in `conductor/`. The code is still InfraRecorder's and keeps that name: a Windows CD/DVD burning application written in C++ (2006–2012), built with WTL/ATL. It is a Windows-only Visual Studio project, so nothing here builds or runs on macOS or Linux. On those hosts, limit work to reading and editing source; you cannot compile or test the changes.

## Building

- Solutions: `src/infrarecorder_vc10.sln` (VS2010) and `src/infrarecorder_vc08.sln` (VS2005/2008). Each project has a matching `_vc10.vcxproj` and `_vc08.vcproj`. When adding or removing a source file, update **both** project files (and the `.vcxproj.filters` file).
- Configurations: `Debug`, `Release`, and `ReleaseP` (the portable build, which defines `PORTABLE`; see `app/settings_manager.cc`), each for `Win32` and `x64`.
- Command line: `msbuild src\infrarecorder_vc10.sln /p:Configuration=Release /p:Platform=Win32`
- Output goes to `bin\<Platform>\<Configuration>\`, with codecs in `codecs\` under it. Intermediate files go to `obj\`.
- Required external libraries, located through environment variables used in the project files:
  - `CKROOTDIR`, `CKCOREDIR`, `CKFILESYSTEMDIR`, `CKMMCDIR`: ckCore, ckFileSystem and ckMMC (Kindahl's companion libraries)
  - WTL and libpng (on the include path)
- Third-party sources or binaries must be unpacked into `dep/` (cdrtools, lame, libogg, libvorbis, libsndfile, smoke). These folders are gitignored. See `dep/readme.txt`.
- Run `makelinks.bat` once, from an elevated prompt. It creates `mklink` symlinks so the `bin\` folders can find cdrtools, libsndfile, smoke.exe, the translations and the help file at runtime.
- VC7/VC8 builds may need `$(VCInstallDir)PlatformSDK\include` placed above `$(VCInstallDir)include` (see `src/shell/readme.txt`).

## Tests

- `src/tests` uses CxxTest. A pre-build step generates `test.cc` (gitignored) from the suite headers: `perl -w "c:\program files\cxxtest\cxxtestgen.pl" --error-printer -o test.cc codec.hh`. To add a suite, add its header to that command in both test project files.
- The only suite, `codec.hh`, round-trips the audio files in `src/tests/data/audio` through each codec and checks the CRCs.
- Build and run the `tests` project in the solution. There is no way to run a single test other than editing the suite.
- `tools/` holds the Python asset tools (inventory, Tango comparison, placeholder generator, manifest check). Their tests run on any OS: `uv run --project tools pytest`.

## Architecture

- **`src/app`**: the main WTL GUI application.
  - It is built around global singleton managers declared `extern` in their headers: `g_ProjectManager`, `g_TreeManager`, `g_ActionManager`, `g_SettingsManager`, `g_TempManager`, `g_ToolBarManager`, `g_CodecManager`, `g_DeviceManager`, `g_Core`, `g_Core2`, and others.
  - Settings classes live in `settings.hh/.cc`, one global per area (`g_GlobalSettings`, `g_BurnImageSettings`, and so on).
- **`src/app/core`**: the burning back end, which has two generations:
  - `CCore` (`core.cc`) runs the cdrtools executables (`cdrecord.exe`, `readcd.exe`, `cdda2wav.exe`) as child processes through `ckcore::Process` and parses their console output. The output patterns are in `cdrtools_parse_strings.hh`.
  - `CCore2` (`core2*.cc`) talks to drives directly through SCSI/MMC with `ckmmc::Device`, for blanking, formatting, reading, disc info and stream writing.
- **`src/base`**: a static library shared by the app, shell extension and tools. It holds string utilities, XML and `.irl` language-file processing (`lng_processor`), and `CCodecManager`.
- **`src/codecs`**: audio codecs (wave, sndfile, vorbis, lame, wma). Each is a DLL with the `.irc` extension, exports the C `irc_*` interface (`irc_capabilities`, `irc_decode_*`, `irc_encode_*`, and so on, listed in `.def` files), and is loaded at runtime by `CCodecManager` from the `codecs\` folder.
- **`src/shell`**: an ATL COM Explorer shell extension DLL (context-menu integration). It has its own settings and string tables.
- **`src/setup`**: NSIS (`setup_nsis.nsi`) and WiX (`setup_wix.wxs`) installers, plus `ir_plugin`, a custom NSIS plugin.
- **`src/tools`**: `codectester` (a codec debugging GUI) and `translationtool` (an `.irl` editor).

## Translations and strings

- The English UI strings are defined once in `app/translated_strings.hh` as `TRSTR(ID /* 0xNNNN */, _T("text"))`. This X-macro is expanded twice: into an enum in `string_table.hh` and into `g_szStringTable` in `string_table.cc`. Fetch strings with `lngGetString(ID)`.
- Translations are `.irl` INI-style files in `etc/translations/software/` that map hex IDs to text. They are **UTF-16 LE with BOM and CRLF**, so edit them with tools that keep that encoding. Many commits in this repo are community translation updates.
- The help is CHM, built from HTML in `doc/<language>/` by the `help_*` projects.

## Conventions

- Source files use `.cc`/`.hh`, CRLF line endings, 4-space indentation, `#pragma once`, and a GPLv3 header block. Classes are `C`-prefixed with Hungarian-notation members (`m_bFoo`, `szBar`).
- Each project has a precompiled header (`stdafx.hh`/`stdafx.cc`).
- Every non-code file has a row in `ASSETS.md` giving its license class. When you add, replace or remove one, update its row in the same commit and run `uv run --project tools asset-check`. New artwork needs a license that allows use in derivative software.
- When a commit changes inherited source code or moves it into another file, apply the copyright header rules in `conductor/code_styleguides/cpp.md` ("Modified by" and "Based on" lines, GPLv3 section 5(a)).
