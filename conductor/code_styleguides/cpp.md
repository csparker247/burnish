# C++ Style Guide

## Two styles during the transition

**Legacy code** (`src/app`, `src/base`, `src/codecs`, `src/shell`, `src/tools`) uses `.cc`/`.hh` files, CRLF line endings, 4-space indentation, `#pragma once`, `C`-prefixed classes, Hungarian-notation members (`m_bFoo`, `szBar`), `TCHAR`/`_T()` strings and global singletons (`g_ProjectManager`). When making a small edit in place, match the surrounding style.

**New and ported code** follows the rules below. Port a file into the new style as a whole, in its own commit, and never mix a reformat with behavior changes.

## New code

- **Standard:** C++20. No compiler extensions (`__int64`, `__declspec`) outside the platform-specific layers.
- **Formatting:** set by `.clang-format` (to be added) and applied automatically. 4-space indentation and a 100-column limit. LF line endings in new files.
- **Files:** `.cpp`/`.hpp`, with names in `snake_case`. Use `#pragma once`.
- **Naming:** `PascalCase` for types, `snake_case` for functions and variables, a trailing `_` for private members (`drive_`), `kPascalCase` for constants. No Hungarian notation.
- **Strings:** use `std::string` holding UTF-8 internally, and `QString` only in the Qt UI layer. Convert at the boundaries. Use `std::filesystem::path` for paths.
- **Ownership:** use RAII. Prefer `std::unique_ptr`, and never use bare `new`/`delete`. No new global singletons; pass dependencies in explicitly.
- **Errors:** handle expected failures, such as drive errors, a full disc or a bad file, with return types (`std::expected` or a result type). Reserve exceptions for programming errors and unrecoverable states. Don't let exceptions cross library or plug-in boundaries.
- **Layering:** core libraries must not include Qt Widgets or platform headers. Platform-specific code (SCSI pass-through, device enumeration) sits behind an interface, with one implementation per platform.
- **Plug-ins:** codec plug-ins keep a C ABI at the boundary.
- **Comments:** keep them minimal. Explain why, not what. Inline comment blocks are at most 2–3 lines. Doc comments are written for human readers and don't repeat what the signature already says.
- **License header:** every source file carries the GPLv3 header block. See [Marking modified files](#marking-modified-files) for the copyright lines.

## Marking modified files

GPLv3 section 5(a) says a modified work must carry "prominent notices stating that you modified it, and giving a relevant date". Burnish meets this in two places:

1. **The repository:** `README.md` says that Burnish is a modified version of InfraRecorder and when the changes began.
2. **Each changed file:** the first time a commit changes an inherited source file, add a "Modified by" line under the original copyright. Never change or remove Kindahl's lines:

   ```cpp
   /*
    * InfraRecorder - CD/DVD burning software
    * Copyright (C) 2006-2012 Christian Kindahl
    * Modified by the Burnish contributors, 2026. See the git history for changes.
    *
    * This program is free software: ...
   ```

   When a file is changed again in a later year, extend the year to a range (`2026-2028`). The git history holds the details of each change.

New files use the Burnish name. Any file that contains inherited code, whether ported, adapted or moved unchanged (for example when a file is split, merged or relocated), carries the original copyright as a "Based on" line:

```cpp
/*
 * Burnish - CD/DVD/Blu-ray burning software
 * Copyright (C) 2026 The Burnish contributors
 * Based on InfraRecorder, Copyright (C) 2006-2012 Christian Kindahl
 *
 * This program is free software: ...
```

When inherited code is moved into an existing Burnish file, add the "Based on" line to that file's header in the same commit. A file renamed or moved whole with `git mv` keeps its header and gets the "Modified by" line only if its content changes. Leave out the "Based on" line only for a file written from scratch. Don't add notices to files that haven't changed, and don't add notices in bulk. Files that can't hold a comment, such as images or UTF-16 translation files, rely on the repository notice and the git history.
