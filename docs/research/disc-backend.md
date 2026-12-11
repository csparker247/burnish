# Disc back-end research

Research notes for the [disc back-end evaluation](../../conductor/tracks/_archive/disc-backend-eval_20261211/spec.md). The decision itself will be recorded in `docs/adr/0001-disc-backend.md`.

## 1. What the old back end does

This section lists every disc operation InfraRecorder performs, which back end performs it, and the options it exposes. Paths are relative to `src/app/`.

### 1.1 The three libraries

- **`CCore`** (`core/core.cc`, `core/core.hh`) builds command lines for cdrtools, runs them as child processes through `ckcore::Process`, and parses their console output for progress and errors (`core/cdrtools_parse_strings.hh`). It runs `cdrecord`, `readcd` and `cdda2wav` (or `wodim`, `readom` and `icedax` when built with `CDRKIT`). Drives are passed as `dev=bus,target,lun`, taken from ckMMC.
- **`CCore2`** (`core/core2*.cc`) sends MMC commands through `ckmmc::Device`. It covers blanking, formatting, reading data tracks, disc and track information, media-change events, and building filesystem images with ckFileSystem.
- **ckMMC** (`ckmmc::DeviceManager`, `ckmmc::Device`) enumerates drives and reports their capabilities. It is used by both cores and by the dialogs.
- **ckFileSystem** builds ISO9660, Joliet, UDF and DVD-Video images and reads ISO9660 trees back (`ckfilesystem::IsoReader`).

### 1.2 Operations, by user-facing feature

| Feature | Entry point | Back end | What it runs |
| --- | --- | --- | --- |
| Enumerate drives, rescan | `infrarecorder.cc:111`, `dialog/devices_dlg.cc:212` | ckMMC | `ckmmc::DeviceManager::scan` |
| Drive properties | `dialog/device_general_page.cc`, `dialog/device_advanced_page.cc` | ckMMC | Buffer size, max read and write speed, about 40 `ckDEVICE_*` capability flags (read and write support per media type, BUP, test write, multisession, CD-Text, ISRC, UPC, C2 pointers, audio master, VariRec, force speed, lock, eject, changer) |
| Write speed lists | `dialog/burn_image_general_page.cc:226` and the copy and erase dialogs | ckMMC | `Device::write_speeds()` for the loaded media |
| Write mode lists | `dialog/burn_image_general_page.cc:240` | ckMMC | `ckWM_SAO`, `ckWM_TAO`, `ckWM_RAW96R`, `ckWM_RAW16`, `ckWM_RAW96P` |
| Disc information | `dialog/disc_general_page.cc` | `CCore2Info` | Media profile, `READ DISC INFORMATION` (status, sessions, erasable), physical format info (DVD book type, layers), DVD region, used and free capacity |
| Track list | `dialog/tracks_dlg.cc`, `core/core2_info.cc:204` | `CCore2Info` | `READ TOC`, `READ TRACK INFORMATION` |
| Media-change detection | `dialog/burn_image_general_page.cc` and the copy and erase dialogs | `CCore2::CheckMediaChange` | `GET EVENT STATUS NOTIFICATION` |
| Eject | `action_manager.cc`, `dialog/main_frm.cc` | `CCore2::StartStopUnit` and `CCore::EjectDisc` (`cdrecord -eject`) | Both paths are in use |
| Load (close tray) | `action_manager.cc` | `CCore2::StartStopUnit` | `START STOP UNIT` with LoEj |
| Erase CD-RW, DVD-RW | `action_manager.cc`, `core/core2.cc:474`, `core/core2_blank.cc` | `CCore2Blank` | `BLANK`: full, minimal, unclose last session, erase last session; with force, simulate, eject and speed options |
| Format DVD+RW, DVD-RAM, BD-RE | `core/core2.cc:474`, `core/core2_format.cc` | `CCore2Format` | `FORMAT UNIT`, quick or full, then waits for background formatting |
| Finalize (fixate) a disc | `dialog/fixate_dlg.cc`, `core/core.cc:1074` | `CCore` | `cdrecord -fix`, with eject and simulate |
| Build a data compilation image | `action_manager.cc:632`, `core/core2.cc:695` | `CCore2::CreateImage` | ckFileSystem; options in 1.4 |
| Estimate image size | `action_manager.cc` | `CCore2::EstimateImageSize` | ckFileSystem dry run |
| Burn a data compilation | `action_manager.cc:632`, `core/core.cc:2229` | `CCore` + `CCore2` | ckFileSystem writes the image into `cdrecord`'s stdin from a second thread (`-data -` or `-multi -`, with `tsize=` in SAO mode). Without on-the-fly, the image is written to a temp file and burned with `BurnTracks` |
| Burn an audio CD | `action_manager.cc`, `core/core.cc:1323` | `CCore` | Codec plug-ins decode every track to temp WAV (`project_manager.cc:1917`), then `cdrecord -audio file1.wav file2.wav ...`, with `textfile=` for CD-Text |
| Burn a mixed-mode CD | `action_manager.cc`, `core/core.cc:1323` | `CCore` | One data track (`-data` or `-multi`) followed by `-audio` tracks, in one `cdrecord` run |
| Write CD-Text | `project_manager.cc`, `core/cd_text.cc` | `CCdText` | Builds a CD-Text binary file (album, artist, per-track title and artist, CRC) for `cdrecord textfile=` |
| Multisession (append) | `dialog/import_session_dlg.cc`, `dialog/main_frm.cc`, `core/core2.cc` | `CCore2Info`, `CCore2InStream`, `IsoReader` | Reads the last session's start and next writable address, imports its ISO tree into the project, writes the new image at that sector offset, burns with `-multi` |
| Burn a disc image | `action_manager.cc:739`, `core/core.cc:1113` | `CCore` | `.iso`, `.img`, `.bin`, `.raw` as a single track; `.cue` through `cuefile=`; a `.toc` file beside the image switches to `-clone` raw mode |
| Burn multiple copies | `core/core.cc:2205` | `CCore` | Reruns the last `cdrecord` command between discs |
| Verify a burned compilation | `action_manager.cc:402`, `project_manager.cc:2092` | Windows filesystem | Reads each file back through the drive letter and compares it with the source file |
| Copy a disc, on the fly | `action_manager.cc:1001`, `core/core.cc:1867` | `CCore` | `readcd f=- | cdrecord`, through a batch file |
| Copy a disc through an image | `action_manager.cc:1001` | `CCore` | `readcd` to a temp image (with `-clone` when chosen), then `cdrecord` from it |
| Save a disc to an image | `action_manager.cc:1073`, `core/core.cc:2120` | `CCore` | `readcd f=image`, with ignore-errors (`-noerror -nocorr`) and clone (`-clone`, which also writes a `.toc`) |
| Save a data track | `dialog/tracks_dlg.cc`, `core/core2.cc:544`, `core/core2_read.cc` | `CCore2Read` | `READ CD` user data with retries and optional ignore-errors |
| Rip an audio track | `dialog/tracks_dlg.cc`, `core/core.cc:1721` | `CCore` + codecs | `cdda2wav -I generic_scsi -x -B -O wav -g -H -t N+N`, then an optional codec plug-in encodes the WAV (`CTracksDlg::EncodeTrack`) |
| Scan a track for errors | `dialog/tracks_dlg.cc`, `core/core.cc:1795` | `CCore` | `readcd -c2scan sectors=a-b` (C2 error count). `Core2ReadFunction::CReadC2` exists but is not used for this |
| Show cdrtools version | `dialog/about_window.cc:150` | none | Matches a CRC of the bundled cdrecord binary against a one-entry table (2.01.01a61). `CCore::CdrtoolsVersion` exists but is not called |

### 1.3 Burn options passed to cdrecord

These come from `CBurnImageSettings`, `CBurnAdvancedSettings` and `CGlobalSettings` in `settings.hh`, and are added in the same way by `BurnImage`, `BurnTracks`, `BurnCompilation` and `CopyDisc`.

| Option | cdrecord flag | Setting |
| --- | --- | --- |
| Write mode | `-sao` (+ `tsize=`), `-tao`, `-tao pregap=0`, `-raw96r`, `-raw16`, `-raw96p` | `m_iWriteMethod` (`WRITEMETHOD_*`) |
| Write speed | `speed=N` | `m_iWriteSpeed` (-1 means maximum) |
| Simulate (test write) | `-dummy` | `m_bSimulate`, only if the drive supports test writes |
| Eject when done | `-eject` | `m_bEject` |
| Finalize | `-nofix` when off | `m_bFixate` |
| Pad tracks | `-pad` | `m_bPadTracks` |
| Buffer underrun protection | `driveropts=burnfree` / `noburnfree` | `m_bBUP` |
| Overburn | `-overburn` | `m_bOverburn` |
| Swap audio byte order | `-swab` | `m_bSwab` |
| Ignore medium size | `-ignsize` | `m_bIgnoreSize` |
| SCSI IMMED flag | `-immed` | `m_bImmed` |
| Audio master (Yamaha) | `driveropts=audiomaster` | `m_bAudioMaster` |
| Force speed (Plextor) | `driveropts=noforcespeed` | `m_bForceSpeed` |
| VariRec (Plextor) | `driveropts=varirec=N` | `m_bVariRec`, `m_iVariRec` |
| Grace time | `gracetime=N` | `m_iGraceTime` |
| FIFO size | `fs=Nm` | `m_iFIFOSize` |
| Clone mode | `-clone` | an image with a `.toc` file, or `CCopyDiscSettings::m_bClone` |
| Number of copies | (reruns the command) | `m_lNumCopies` |
| Verify after burning | (filesystem compare) | `m_bVerify` |
| On the fly | (pipe instead of temp image) | `m_bOnFly` |

`CReadSettings` adds read speed, ignore read errors and clone mode for `readcd`. The read speed is never passed: `CCore::ReadDisc` formats `speed=N` into a buffer but does not append it (`core/core.cc:2165`).

### 1.4 Filesystem options passed to ckFileSystem

From `CProjectSettings` and `CProjectBootImage` in `settings.hh`, applied in `CCore2::CreateImage` (`core/core2.cc:695`).

| Option | ckFileSystem call | Values |
| --- | --- | --- |
| Filesystem type | `FileSystem(Type, Files)` | ISO9660, ISO9660 + Joliet, ISO9660 + UDF, ISO9660 + UDF + Joliet, UDF only, DVD-Video (ckFileSystem's DVD-Video layout; the `FileSet` is also built in DVD-Video mode, `action_manager.cc:83`) |
| ISO interchange level | `set_interchange_level` | Level 1, 2, 3, ISO9660:1999 |
| ISO character set | `set_char_set` | ISO, DOS, ASCII |
| Joliet long names | `set_long_joliet_names` | on or off (the limits are inside ckFileSystem, which isn't in the repo) |
| Omit `;1` version numbers | `set_include_file_ver_info` | on or off |
| Deep directories (more than 8 levels) | `set_relax_max_dir_level` | on or off |
| Volume descriptor text | `set_volume_label`, `set_text_fields`, `set_file_fields` | label, system, volume set, publisher, preparer, copyright file, abstract file, bibliographic file |
| El Torito boot images | `add_boot_image_no_emu`, `add_boot_image_floppy`, `add_boot_image_hard_disk` | several images; no-emulation load segment and sector count; bootable or not |
| Multisession offset | `FileSystemWriter::write(..., ulSectorOffset)` | next writable address of the disc |
| Imported previous session | `IsoReader`, `FileDescriptor::FLAG_IMPORTED` | files from the last session, kept in the new directory tree |
| Verify support | `FileSystemWriter::file_path_map` | maps disc paths to source paths for the verify step |

Rock Ridge is not supported; there is no setting for it.

### 1.5 Media profiles handled

The code checks these MMC profiles (`ckmmc::Device::ckPROFILE_*`): CD-ROM, CD-R, CD-RW; DVD-ROM, DVD-R, DVD-R DL (sequential and layer jump), DVD-RW (sequential and restricted overwrite), DVD-RAM, DVD+R, DVD+R DL, DVD+RW, DVD+RW DL; BD-ROM, BD-R (SRM and RRM), BD-RE; HD DVD-ROM, HD DVD-R, HD DVD-RAM.

### 1.6 Not supported by the old code

- Per-track pregap lengths. The only control is the "TAO without pregap" write mode.
- ISRC and UPC/EAN (MCN) codes, although ckMMC reports whether the drive can write them.
- Rock Ridge extensions.
- Writing DVDs or BDs with anything except cdrecord's generic modes, and no layer-break control for dual-layer discs.
- Reading CD-Text from a disc. `CCdText::ReadFile` reads a CD-Text binary file, not the disc.

### 1.7 Unused code

- `CCore::LoadDisc`, `CCore::EraseDisc` and `CCore::CdrtoolsVersion` are not called; loading and erasing go through `CCore2`.
- `CCore2::ReadFullTOC` (`core/core2.cc:652`) is not called.
- `Core2ReadFunction::CReadC2` and the `CReadRaw` stub are not used.

## 2. Requirements matrix

Each row is one capability the new back end has to provide, built from section 1. The IDs are used to score the candidates in section 3.

Priorities:

- **Must**: needed for parity with InfraRecorder, or for the app to work properly on its new platforms. A candidate that can't do it, or can't be extended to do it, is out.
- **Nice**: in the old app but rarely used, or new and worth having. Missing it lowers a candidate's score but doesn't rule it out.
- **Drop**: an old option that the new app won't offer, usually because it was a cdrtools flag or a quirk of a drive model that is no longer made.

Rows marked *(new)* were not in InfraRecorder.

### 2.1 Drives and media

| ID | Requirement | Priority | Notes |
| --- | --- | --- | --- |
| DRV-1 | List optical drives, with vendor, model and firmware revision | Must | |
| DRV-2 | Rescan drives without restarting | Must | Hot-plugged USB drives are now the common case |
| DRV-3 | Read and write support per media family (CD, DVD, BD) | Must | Drives the burn dialogs' choices |
| DRV-4 | Supported write modes (SAO/DAO, TAO, raw) | Must | |
| DRV-5 | Supported write speeds for the loaded media | Must | |
| DRV-6 | Buffer size, maximum read and write speed | Nice | Shown in the drive properties dialog |
| DRV-7 | The full capability list (about 40 flags: C2 pointers, ISRC, UPC, changer, and so on) | Nice | The UI shows them but nothing else depends on most of them |
| DRV-8 | Eject and load the tray | Must | |
| DRV-9 | Lock the tray during a burn | Must | Done inside the old erase path |
| DRV-10 | Detect media insertion, removal and change | Must | Polling is acceptable |
| MED-1 | Media profile (CD-R, DVD+RW, BD-RE, ...) | Must | |
| MED-2 | Disc status: blank, appendable or finalized; erasable; session count | Must | |
| MED-3 | Used and free capacity | Must | |
| MED-4 | Track list with start addresses, modes and lengths | Must | |
| MED-5 | Last session start and next writable address | Must | Needed for multisession |
| MED-6 | DVD physical format info (book type, layers) | Nice | |
| MED-7 | DVD region | Nice | |
| MED-8 | Read CD-Text from a disc | Nice | *(new)* Useful when ripping |
| MED-9 | HD DVD profiles | Drop | Format abandoned in 2008 |

### 2.2 Writing

| ID | Requirement | Priority | Notes |
| --- | --- | --- | --- |
| WR-1 | Write a single-track data disc from a stream (on the fly) or a file | Must | CD, DVD±R(W), DVD-RAM, BD-R, BD-RE |
| WR-2 | Write an ISO image | Must | |
| WR-3 | Write a BIN/CUE image | Must | Data and audio tracks |
| WR-4 | Write a raw clone image (`.toc` + raw sectors) | Nice | Needs raw write modes |
| WR-5 | Write an audio CD in DAO/SAO | Must | |
| WR-6 | Write an audio CD in TAO, with or without the 2-second pregap | Must | |
| WR-7 | Custom pregap length per track | Nice | *(new)* The spec lists pregaps; the old app only had "TAO without pregap" |
| WR-8 | CD-Text (album and per-track title and performer) | Must | |
| WR-9 | ISRC per track and MCN (UPC/EAN) per disc | Nice | *(new)* |
| WR-10 | Mixed-mode CD: one data track followed by audio tracks | Must | |
| WR-11 | Multisession: leave the disc open, append a session | Must | Mode 2 XA on CD |
| WR-12 | Finalize (close) an open disc without writing | Must | |
| WR-13 | Simulated write (test mode) | Must | Where the drive and media support it |
| WR-14 | Choose the write speed | Must | |
| WR-15 | Choose the write mode | Must | |
| WR-16 | Buffer underrun protection on by default | Must | |
| WR-17 | Turn buffer underrun protection off | Nice | |
| WR-18 | Overburn | Nice | |
| WR-19 | Write several copies in a row | Nice | Can be done above the back end |
| WR-20 | Eject when done | Must | Can be done above the back end with DRV-8 |
| WR-21 | Layer-break control for dual-layer DVD | Nice | *(new)* |
| WR-22 | Pad tracks, swap audio byte order, ignore medium size, IMMED flag | Drop | cdrtools flags; padding and byte order become the back end's job |
| WR-23 | Audio master, force speed, VariRec | Drop | Features of Yamaha and Plextor drive models that are no longer made |
| WR-24 | Grace time and FIFO size | Drop | cdrtools user-interface settings; the back end manages its own buffering |

### 2.3 Erasing and formatting

| ID | Requirement | Priority | Notes |
| --- | --- | --- | --- |
| ER-1 | Blank CD-RW and DVD-RW: full and minimal (fast) | Must | |
| ER-2 | Blank the last session; unclose the last session | Nice | |
| ER-3 | Format DVD+RW, DVD-RAM and BD-RE: quick and full | Must | |
| ER-4 | Format DVD-RW for restricted overwrite | Nice | |
| ER-5 | Erase options: force, simulate, speed | Nice | |
| ER-6 | Progress while blanking and background formatting | Must | |

### 2.4 Reading

| ID | Requirement | Priority | Notes |
| --- | --- | --- | --- |
| RD-1 | Save a data disc or data track to an ISO image | Must | |
| RD-2 | Ignore read errors and continue | Must | |
| RD-3 | Read a raw clone image (raw sectors + subchannel + `.toc`) | Nice | |
| RD-4 | Rip an audio track to WAV | Must | Encoding is the codecs' job |
| RD-5 | Secure ripping (overlap reads, C2-assisted retries) | Nice | *(new)* cdda2wav's paranoia options were not exposed |
| RD-6 | Scan a track for C2 errors | Nice | |
| RD-7 | Read the files of the last session (ISO9660 tree) for import | Must | |
| RD-8 | Choose the read speed | Nice | The old code never passed it (section 1.3) |

### 2.5 Copying and verifying

| ID | Requirement | Priority | Notes |
| --- | --- | --- | --- |
| CP-1 | Copy a disc through a temporary image | Must | Can be composed from RD-1 and WR-2 |
| CP-2 | Copy a disc on the fly between two drives | Nice | |
| VF-1 | Verify a burned data disc against the source files | Must | Needs the disc readable without the OS mounting it, or a mount path from the OS |
| VF-2 | Verify a burned image by comparing sectors | Nice | *(new)* |

### 2.6 Filesystems

| ID | Requirement | Priority | Notes |
| --- | --- | --- | --- |
| FS-1 | ISO9660 interchange levels 1, 2 and 3 | Must | |
| FS-2 | ISO9660:1999 | Nice | |
| FS-3 | Joliet, with optional long names | Must | |
| FS-4 | Rock Ridge | Must | *(new)* Without it, Linux and macOS lose permissions, symlinks and long names |
| FS-5 | UDF, alone or bridged with ISO9660 | Must | |
| FS-6 | DVD-Video layout (`VIDEO_TS` first, UDF bridge, sector-aligned IFO/VOB) | Must | |
| FS-7 | Volume label and the other volume descriptor fields | Must for the label, Nice for the rest | |
| FS-8 | DOS and ASCII character-set restrictions | Nice | |
| FS-9 | Omit `;1` version numbers; more than 8 directory levels | Nice | |
| FS-10 | El Torito boot image, no emulation | Must | |
| FS-11 | El Torito floppy and hard-disk emulation; several boot images | Nice | |
| FS-12 | UEFI boot (El Torito EFI platform entry) | Nice | *(new)* What bootable ISOs use now |
| FS-13 | Build an image at a sector offset and keep the imported files of the previous session | Must | Multisession, with WR-11 and RD-7 |
| FS-14 | Estimate the image size before writing | Must | Needed for SAO and capacity checks |
| FS-15 | Map each source file to its path on the disc | Must | For VF-1 |
| FS-16 | Files larger than 4 GiB | Must | *(new)* Needs ISO level 3 multi-extent or UDF |

### 2.7 Cross-cutting requirements

These apply to the back end as a whole, not to one operation.

| ID | Requirement | Priority | Notes |
| --- | --- | --- | --- |
| X-1 | License compatible with GPLv3 | Must | |
| X-2 | Works on Linux | Must | First platform |
| X-3 | Works on Windows | Must | Second platform |
| X-4 | Works on macOS | Must, but may be reduced | Third platform. If exclusive drive access isn't available (spec risks), a smaller feature set through DiscRecording is acceptable |
| X-5 | Runs without root or administrator rights | Must | Membership in the `cdrom`/`optical` group on Linux is acceptable |
| X-6 | Progress reporting: percentage, current phase, buffer fill, speed | Must | |
| X-7 | Cancel a running job and leave the drive usable | Must | |
| X-8 | Structured errors, including SCSI sense data, for the log | Must | |
| X-9 | Testable without hardware: a virtual drive or image target | Must | Needed for CI |
| X-10 | Actively maintained, or small enough to maintain ourselves | Must | |
| X-11 | Packaging: available from distributions and vcpkg, or easy to vendor | Nice | |
| X-12 | In-process library, not a child process | Nice | Removes output parsing; a CLI with a stable machine-readable mode is acceptable |

## 3. Candidates

One fact sheet per candidate, scored against the IDs in section 2. Sources were checked on 2026-12-11.

### 3.1 ckCore, ckFileSystem and ckMMC

#### Summary

These are the three libraries InfraRecorder was built on. All three are GPLv3-or-later C++ libraries by one author, and none has had a commit since December 2012. ckFileSystem is a usable in-process image builder: ISO9660 levels 1 to 3 and 9660:1999, Joliet, UDF 1.02, DVD-Video, El Torito and multisession import. It has no Rock Ridge and no UEFI boot entry. ckMMC is not a burning library. It is a Windows-only SCSI transport (SPTI and ASPI) with drive capability probing. It sends no write commands. InfraRecorder did all writing, ripping and disc copying through cdrecord, readcd and cdda2wav, and it built the blank, format and disc-info commands itself in `src/app/core/core2*.cc`. As a complete back end the candidate fails every writing requirement and X-2 and X-4. ckFileSystem could still be kept as the image builder if Rock Ridge and the Unix gaps are added.

#### Facts

| Field | Value |
| --- | --- |
| Source location | GitHub, owned by the author: [kindahl/ckcore](https://github.com/kindahl/ckcore), [kindahl/ckfilesystem](https://github.com/kindahl/ckfilesystem), [kindahl/ckmmc](https://github.com/kindahl/ckmmc). The upstream InfraRecorder readme points to `http://code.kindahl.com` for the libraries ([readme.txt](https://github.com/kindahl/infrarecorder/blob/master/readme.txt), line 12), and that address now redirects to [github.com/kindahl](https://github.com/kindahl) (checked with `curl -L` on 2026-12-11). The [SourceForge InfraRecorder files](https://sourceforge.net/projects/infrarecorder/files/) and [code](https://sourceforge.net/p/infrarecorder/code/) pages do not contain the libraries. |
| License | GPL version 3 or later. Each repository has the GPLv3 text in `COPYING` ([ckcore](https://github.com/kindahl/ckcore/blob/master/COPYING), [ckfilesystem](https://github.com/kindahl/ckfilesystem/blob/master/COPYING), [ckmmc](https://github.com/kindahl/ckmmc/blob/master/COPYING)), and the README of each says "either version 3 of the License, or (at your option) any later version" ([ckcore README](https://github.com/kindahl/ckcore/blob/master/README), [ckfilesystem README](https://github.com/kindahl/ckfilesystem/blob/master/README), [ckmmc README](https://github.com/kindahl/ckmmc/blob/master/README)). I checked every `.cc` and `.hh` file: all library sources carry the GPLv3-or-later header (for example [ckmmc src/mmcdevice.cc](https://github.com/kindahl/ckmmc/blob/51bef0d2bcd829e8b7d0c04c00dde590ae3048b3/src/mmcdevice.cc#L1-L17)). The only files without a header are test programs, the ckFileSystem sample, and the `verifier.cc` tool. Those are covered only by the repository's `COPYING`. |
| GPLv3 compatibility | Compatible. It is the same license as Burnish. |
| Platform support | **ckMMC: Windows only.** It has two transports, [`windows/sptidriver.cc`](https://github.com/kindahl/ckmmc/blob/51bef0d2bcd829e8b7d0c04c00dde590ae3048b3/src/windows/sptidriver.cc) (SPTI) and [`windows/aspidriver.cc`](https://github.com/kindahl/ckmmc/blob/51bef0d2bcd829e8b7d0c04c00dde590ae3048b3/src/windows/aspidriver.cc) (ASPI, for pre-2000 Windows). `ScsiDriverSelector::driver()` returns a driver only inside `#ifdef _WINDOWS`. Without that macro the function returns nothing ([scsidriverselector.cc L19-L65](https://github.com/kindahl/ckmmc/blob/51bef0d2bcd829e8b7d0c04c00dde590ae3048b3/src/scsidriverselector.cc#L19-L65)). There is no Linux SG_IO back end, no macOS back end and no Unix build script, only Visual Studio projects. **Non-Windows SCSI back ends: 0.** **ckCore: Windows and Unix.** It has `src/unix/` implementations of files, directories, processes and threads ([src/unix](https://github.com/kindahl/ckcore/tree/5712c4da47c15fbb37358be30ec7d87098f16497/src/unix)), an autotools build that defines `_UNIX` ([configure.ac L48](https://github.com/kindahl/ckcore/blob/5712c4da47c15fbb37358be30ec7d87098f16497/configure.ac#L48)), and a macOS i386/x86_64 configure wrapper ([configure.osx](https://github.com/kindahl/ckcore/blob/5712c4da47c15fbb37358be30ec7d87098f16497/configure.osx)). **ckFileSystem: mostly portable**, built on ckCore. It has an autotools build, but [src/Makefile.am L27-L37](https://github.com/kindahl/ckfilesystem/blob/c0e9228eb095629050f4fac05416bcef72de1def/src/Makefile.am#L27-L37) still lists `iso9660*.cc`, and those files were renamed to `iso*.cc` in commit [9bec169](https://github.com/kindahl/ckfilesystem/commit/9bec169) (2012-08-25). So the Unix build at HEAD does not match the tree. On Unix the ISO and UDF time-zone fields are left as zero, marked `FIXME` ([iso.cc L379-L385](https://github.com/kindahl/ckfilesystem/blob/c0e9228eb095629050f4fac05416bcef72de1def/src/iso.cc#L379-L385), [udf.cc L306-L311](https://github.com/kindahl/ckfilesystem/blob/c0e9228eb095629050f4fac05416bcef72de1def/src/udf.cc#L306-L311)). |
| Maintenance health | Unmaintained. The last commits are: ckCore 2012-08-27 (`5712c4d`), ckFileSystem 2012-12-08 (`c0e9228`), ckMMC 2011-12-11 (`51bef0d`), all from `git log` of the GitHub repositories. The history has 173, 94 and 15 commits, all by Christian Kindahl, the only author. There are no tags and no GitHub releases (the GitHub API returns 0 for `/releases` and `/tags` on all three). Three ckFileSystem bug reports are open and unanswered: [#2](https://github.com/kindahl/ckfilesystem/issues/2) (crash with long ISO9660 names, 2016), and [#3](https://github.com/kindahl/ckfilesystem/issues/3) and [#4](https://github.com/kindahl/ckfilesystem/issues/4) (broken UDF images, 2018). The forks are 4 of ckMMC, 8 of ckFileSystem and 8 of ckCore. None has commits beyond upstream: each fork's `pushed_at` equals the upstream last push (GitHub API, `repos/kindahl/<repo>/forks`). I found no maintained fork. The InfraRecorder application itself was last released as 0.53 on 2012-09-01 ([SourceForge files](https://sourceforge.net/projects/infrarecorder/files/)). |
| Library or CLI | In-process C++ libraries (static `.lib` on Windows, libtool `.la` on Unix). There is no CLI, and none is needed. The API uses C++ classes with `bool`/`int` result codes and `ckcore::Exception2`. Progress and cancellation go through the abstract `ckcore::Progress` (`set_progress`, `set_status`, `notify`, `cancelled`; [progress.hh L55-L83](https://github.com/kindahl/ckcore/blob/5712c4da47c15fbb37358be30ec7d87098f16497/include/ckcore/progress.hh#L55-L83)). |
| Testable without hardware | **ckFileSystem: yes.** `FileSystemWriter::write` writes to any `ckcore::OutStream`, including a file or a `NullStream` ([filesystemwriter.hh L98-L99](https://github.com/kindahl/ckfilesystem/blob/c0e9228eb095629050f4fac05416bcef72de1def/include/ckfilesystem/filesystemwriter.hh#L98-L99)). The repository has image tests with expected output ([tests/data/iso](https://github.com/kindahl/ckfilesystem/tree/c0e9228eb095629050f4fac05416bcef72de1def/tests/data/iso)). **ckMMC: no.** It has no virtual drive or image target. `ScsiDriver` is an abstract interface ([scsidriver.hh L63-L107](https://github.com/kindahl/ckmmc/blob/51bef0d2bcd829e8b7d0c04c00dde590ae3048b3/include/ckmmc/scsidriver.hh#L63-L107)), so a mock is possible. But every `ScsiDevice` and the `DeviceManager` take the driver from the static selector ([scsidevice.cc L29](https://github.com/kindahl/ckmmc/blob/51bef0d2bcd829e8b7d0c04c00dde590ae3048b3/src/scsidevice.cc#L29), [devicemanager.cc L30](https://github.com/kindahl/ckmmc/blob/51bef0d2bcd829e8b7d0c04c00dde590ae3048b3/src/devicemanager.cc#L30)), so injecting a mock would mean changing the library. |
| Packaging burden | Must be vendored. [Repology](https://repology.org/api/v1/project/ckcore) returns no packages for `ckcore`, `ckfilesystem` or `ckmmc` (queried 2026-12-11). There is no vcpkg port and no Homebrew formula (HTTP 404 for `microsoft/vcpkg/ports/<name>/vcpkg.json` and `formulae.brew.sh/api/formula/<name>.json`). The code is small: about 10.7k lines in ckCore, 11.8k in ckFileSystem and 4.0k in ckMMC (`src` and `include`, counted with `wc -l`). It needs porting to current compilers. There are 17 dynamic exception specifications `throw(std::exception)` in 3 files, which are ill-formed since C++17 (for example [ckcore file.hh L85](https://github.com/kindahl/ckcore/blob/5712c4da47c15fbb37358be30ec7d87098f16497/include/ckcore/file.hh#L85)). It also uses `std::auto_ptr`, removed in C++17 ([unix/thread.cc L139](https://github.com/kindahl/ckcore/blob/5712c4da47c15fbb37358be30ec7d87098f16497/src/unix/thread.cc#L139)). |
| Link vs CLI notes | These libraries never did the writing. The ckMMC command set is INQUIRY, READ CAPACITY, READ TOC, GET CONFIGURATION, READ DISC INFORMATION/STRUCTURE, READ FORMAT CAPACITIES, FORMAT UNIT, GESN, TEST UNIT READY, START STOP UNIT, CLOSE TRACK/SESSION, PREVENT ALLOW, GET PERFORMANCE, SET CD SPEED, BLANK, MODE SENSE/SELECT, REQUEST SENSE, READ CD and READ TRACK INFORMATION ([mmcdevice.hh L37-L60](https://github.com/kindahl/ckmmc/blob/51bef0d2bcd829e8b7d0c04c00dde590ae3048b3/include/ckmmc/mmcdevice.hh#L37-L60)). There is no WRITE(10), SEND CUE SHEET, RESERVE TRACK, SYNCHRONIZE CACHE or SEND OPC INFORMATION. Most of the opcodes above are issued from InfraRecorder's own code, not from ckMMC: [core2.cc](../../src/app/core/core2.cc) lines 62, 266 and 285, [core2_blank.cc](../../src/app/core/core2_blank.cc) line 86, [core2_format.cc](../../src/app/core/core2_format.cc) line 248, [core2_info.cc](../../src/app/core/core2_info.cc) lines 133 and 218, and [core2_read.cc](../../src/app/core/core2_read.cc) line 48. Linking these libraries would leave Burnish to write a full MMC writer (DAO cue sheets, TAO, CD-Text packs, multisession, DVD and BD write paths) or still drive a CLI for writing. ckMMC's SPTI driver has a "cdrtools compatibility mode" that numbers devices the way cdrecord does, so its addresses can be passed as `dev=` ([sptidriver.cc L38-L39](https://github.com/kindahl/ckmmc/blob/51bef0d2bcd829e8b7d0c04c00dde590ae3048b3/src/windows/sptidriver.cc#L38-L39)). That shows the library was designed to sit beside cdrecord, not replace it. |

#### Coverage

"Windows only" means the capability exists only through ckMMC's SPTI transport. "CCore2" means the MMC command is built and parsed in Burnish's existing `src/app/core/core2*.cc`, not in the library. In those rows ckMMC supplies only the transport and the opcode constant.

| IDs | Priority | Coverage | Note |
| --- | --- | --- | --- |
| DRV-1 | Must | Partial | Vendor, model and revision from INQUIRY ([mmcdevice.hh L262-L264](https://github.com/kindahl/ckmmc/blob/51bef0d2bcd829e8b7d0c04c00dde590ae3048b3/include/ckmmc/mmcdevice.hh#L262-L264)). Windows only. |
| DRV-2 | Must | Partial | `DeviceManager::scan` can be called again ([devicemanager.hh L88](https://github.com/kindahl/ckmmc/blob/51bef0d2bcd829e8b7d0c04c00dde590ae3048b3/include/ckmmc/devicemanager.hh#L88)). Windows only. No hot-plug notification. |
| DRV-3, DRV-4, DRV-5 | Must | Partial | Per-media read and write feature flags, the `WriteMode` enum (TAO, SAO, RAW16, RAW96P, RAW96R, layer jump) and `write_speeds()` ([mmcdevice.hh L106, L230-L241, L267](https://github.com/kindahl/ckmmc/blob/51bef0d2bcd829e8b7d0c04c00dde590ae3048b3/include/ckmmc/mmcdevice.hh#L230-L241)). Windows only. Write speed detection had a reported bug, closed in 2011 ([ckmmc #1](https://github.com/kindahl/ckmmc/issues/1)). |
| DRV-6, DRV-7 | Nice | Partial | Buffer size and max and current speeds as `Property` values, plus about 40 `Feature` flags ([mmcdevice.hh L175-L190](https://github.com/kindahl/ckmmc/blob/51bef0d2bcd829e8b7d0c04c00dde590ae3048b3/include/ckmmc/mmcdevice.hh#L175-L190)). Windows only. |
| DRV-8, DRV-9, DRV-10 | Must | Partial | Opcodes only ([mmcdevice.hh L47-L51](https://github.com/kindahl/ckmmc/blob/51bef0d2bcd829e8b7d0c04c00dde590ae3048b3/include/ckmmc/mmcdevice.hh#L47-L51)). Eject, lock and GESN are in CCore2 ([core2.cc](../../src/app/core/core2.cc) L62, L266, L285). Windows only. |
| MED-1 | Must | Partial | `MmcDevice::profile()` ([mmcdevice.hh L274](https://github.com/kindahl/ckmmc/blob/51bef0d2bcd829e8b7d0c04c00dde590ae3048b3/include/ckmmc/mmcdevice.hh#L274)). Windows only. |
| MED-2, MED-3, MED-4, MED-5 | Must | Partial | READ DISC INFORMATION, READ TOC and READ TRACK INFORMATION are parsed in CCore2 ([core2_info.cc](../../src/app/core/core2_info.cc) L133, L218). Windows only. |
| MED-6, MED-7 | Nice | Partial | READ DISC STRUCTURE opcode. Parsing is in CCore2. Windows only. |
| MED-8 | Nice | No | No CD-Text read in the library or in InfraRecorder (section 1.6). |
| MED-9 | Drop | n/a | HD DVD profiles are defined ([mmcdevice.hh L94-L96](https://github.com/kindahl/ckmmc/blob/51bef0d2bcd829e8b7d0c04c00dde590ae3048b3/include/ckmmc/mmcdevice.hh#L94-L96)). |
| WR-1 to WR-18, WR-21 | Must (most) | No | No write commands in ckMMC ([mmcdevice.hh L37-L60](https://github.com/kindahl/ckmmc/blob/51bef0d2bcd829e8b7d0c04c00dde590ae3048b3/include/ckmmc/mmcdevice.hh#L37-L60)). InfraRecorder wrote every disc with cdrecord (section 1.2). There is a CLOSE TRACK/SESSION opcode (WR-12) and a SET CD SPEED opcode (WR-14), but no code uses them for writing. CD-Text packs are built in InfraRecorder's [cd_text.cc](../../src/app/core/cd_text.cc), for cdrecord. |
| WR-19, WR-20 | Nice, Must | Partial | Can be done above the back end. Eject goes through START STOP UNIT in CCore2. Windows only. |
| WR-22, WR-23, WR-24 | Drop | n/a | |
| ER-1, ER-3, ER-6 | Must | Partial | BLANK and FORMAT UNIT opcodes. Blanking, formatting and progress polling are in CCore2 ([core2_blank.cc](../../src/app/core/core2_blank.cc) L86, [core2_format.cc](../../src/app/core/core2_format.cc) L248). Windows only. |
| ER-2, ER-4, ER-5 | Nice | Partial | Same as ER-1. CCore2 implements the session blank types and the force, simulate and speed options (section 1.2). Restricted-overwrite formatting not checked. |
| RD-1, RD-2 | Must | Partial | READ CD opcode. Reading with retries and ignore-errors is in CCore2 ([core2_read.cc](../../src/app/core/core2_read.cc) L48). InfraRecorder saved whole discs with `readcd` (section 1.2). Windows only. |
| RD-3, RD-5, RD-6 | Nice | No | Clone reading and C2 scans went through readcd. CCore2's `CReadC2` is unused and `CReadRaw` is a stub (section 1.7). |
| RD-4 | Must | No | No ripping code. READ CD could carry CD-DA, but InfraRecorder used cdda2wav (section 1.2). |
| RD-7 | Must | Partial | `IsoReader::read(in_stream, start_sec)` reads an ISO9660 or Joliet tree from any stream ([isoreader.hh L102](https://github.com/kindahl/ckfilesystem/blob/c0e9228eb095629050f4fac05416bcef72de1def/include/ckfilesystem/isoreader.hh#L102)). This part is portable. The device stream needs ckMMC, so it is Windows only. |
| RD-8 | Nice | Partial | SET CD SPEED opcode only. |
| CP-1 | Must | No | Depends on WR-2. |
| CP-2 | Nice | No | |
| VF-1 | Must | Partial | `FileSystemWriter::file_path_map` gives disc-to-source paths ([filesystemwriter.hh L104](https://github.com/kindahl/ckfilesystem/blob/c0e9228eb095629050f4fac05416bcef72de1def/include/ckfilesystem/filesystemwriter.hh#L104)). The comparison itself was done through the Windows drive letter (section 1.2). |
| VF-2 | Nice | No | |
| FS-1, FS-2 | Must, Nice | Yes | `LEVEL_1`, `LEVEL_2`, `LEVEL_3` and `ISO9660_1999` ([iso.hh L367-L373](https://github.com/kindahl/ckfilesystem/blob/c0e9228eb095629050f4fac05416bcef72de1def/include/ckfilesystem/iso.hh#L367-L373)). Open crash report with long names: [#2](https://github.com/kindahl/ckfilesystem/issues/2). |
| FS-3 | Must | Yes | 64-character names, or 101 with the relaxed setting ([joliet.hh L25-L26](https://github.com/kindahl/ckfilesystem/blob/c0e9228eb095629050f4fac05416bcef72de1def/include/ckfilesystem/joliet.hh#L25-L26)). |
| FS-4 | Must | No | No Rock Ridge or SUSP code. A case-insensitive search for "rock", "ridge", "RRIP" and "SUSP" in `src` and `include` finds nothing. |
| FS-5 | Must | Partial | UDF alone or bridged (`TYPE_ISO_UDF`, `TYPE_UDF`; [filesystem.hh L38-L46](https://github.com/kindahl/ckfilesystem/blob/c0e9228eb095629050f4fac05416bcef72de1def/include/ckfilesystem/filesystem.hh#L38-L46)). Only UDF 1.02 ([udf.cc L695-L697](https://github.com/kindahl/ckfilesystem/blob/c0e9228eb095629050f4fac05416bcef72de1def/src/udf.cc#L695-L697)). Two open reports of broken UDF images ([#3](https://github.com/kindahl/ckfilesystem/issues/3), [#4](https://github.com/kindahl/ckfilesystem/issues/4)). |
| FS-6 | Must | Yes | `TYPE_DVDVIDEO` and [dvdvideo.cc](https://github.com/kindahl/ckfilesystem/blob/c0e9228eb095629050f4fac05416bcef72de1def/src/dvdvideo.cc). |
| FS-7, FS-8, FS-9 | Must/Nice | Yes | `set_volume_label`, `set_text_fields`, `set_char_set` (ISO, DOS, ASCII), `set_include_file_ver_info`, `set_relax_max_dir_level` ([filesystem.hh L66-L79](https://github.com/kindahl/ckfilesystem/blob/c0e9228eb095629050f4fac05416bcef72de1def/include/ckfilesystem/filesystem.hh#L66-L79); [iso.hh L253-L258](https://github.com/kindahl/ckfilesystem/blob/c0e9228eb095629050f4fac05416bcef72de1def/include/ckfilesystem/iso.hh#L253-L258)). |
| FS-10, FS-11 | Must, Nice | Yes | `add_boot_image_no_emu`, `_floppy`, `_hard_disk` ([filesystem.hh L81-L84](https://github.com/kindahl/ckfilesystem/blob/c0e9228eb095629050f4fac05416bcef72de1def/include/ckfilesystem/filesystem.hh#L81-L84)). |
| FS-12 | Nice | No | The platform ID is hard-coded to 80x86 ([eltorito.cc L101](https://github.com/kindahl/ckfilesystem/blob/c0e9228eb095629050f4fac05416bcef72de1def/src/eltorito.cc#L101), [L183](https://github.com/kindahl/ckfilesystem/blob/c0e9228eb095629050f4fac05416bcef72de1def/src/eltorito.cc#L183)). There is no EFI (0xEF) constant ([eltorito.hh L36-L38](https://github.com/kindahl/ckfilesystem/blob/c0e9228eb095629050f4fac05416bcef72de1def/include/ckfilesystem/eltorito.hh#L36-L38)). |
| FS-13 | Must | Yes | `write(out_stream, progress, sec_offset)` ([filesystemwriter.hh L98-L99](https://github.com/kindahl/ckfilesystem/blob/c0e9228eb095629050f4fac05416bcef72de1def/include/ckfilesystem/filesystemwriter.hh#L98-L99)). Imported files keep their old extents ([filesystemwriter.cc L82-L97](https://github.com/kindahl/ckfilesystem/blob/c0e9228eb095629050f4fac05416bcef72de1def/src/filesystemwriter.cc#L82-L97)). |
| FS-14 | Must | Yes | Write to a `NullStream` and read the byte count. InfraRecorder does this ([core2.cc](../../src/app/core/core2.cc) L828-L836). |
| FS-15 | Must | Yes | `file_path_map` (see VF-1). |
| FS-16 | Must | Partial | ISO level 3 writes multi-extent files ([iso.cc L825-L828](https://github.com/kindahl/ckfilesystem/blob/c0e9228eb095629050f4fac05416bcef72de1def/src/iso.cc#L825-L828), [isowriter.cc L1131-L1132](https://github.com/kindahl/ckfilesystem/blob/c0e9228eb095629050f4fac05416bcef72de1def/src/isowriter.cc#L1131-L1132)). UDF splits large files over several allocation descriptors ([udf.cc L950, L1040](https://github.com/kindahl/ckfilesystem/blob/c0e9228eb095629050f4fac05416bcef72de1def/src/udf.cc#L946-L1060)). At levels 1 and 2, files over 4 GiB are skipped, or hidden from ISO9660 and Joliet when UDF is present ([filesystemwriter.cc L59-L80](https://github.com/kindahl/ckfilesystem/blob/c0e9228eb095629050f4fac05416bcef72de1def/src/filesystemwriter.cc#L59-L80)). On Unix, ckCore's `seek2` and `tell2` hold the `lseek` result in an `int` ([unix/file.cc L116-L151](https://github.com/kindahl/ckcore/blob/5712c4da47c15fbb37358be30ec7d87098f16497/src/unix/file.cc#L116-L151)), and `configure.ac` defines `_FILE_OFFSET_BIT` instead of `_FILE_OFFSET_BITS` ([L49](https://github.com/kindahl/ckcore/blob/5712c4da47c15fbb37358be30ec7d87098f16497/configure.ac#L49)). So file offsets above 2 GiB are not handled on Unix without fixes. |
| X-1 | Must | Yes | GPLv3 or later (see Facts). |
| X-2 | Must | No | ckMMC has no Linux transport. ckCore builds on Unix. ckFileSystem's autotools file is out of date. |
| X-3 | Must | Yes | SPTI transport ([sptidriver.cc](https://github.com/kindahl/ckmmc/blob/51bef0d2bcd829e8b7d0c04c00dde590ae3048b3/src/windows/sptidriver.cc)). Written for VS2005/2010. |
| X-4 | Must (reduced) | No | No macOS transport. ckCore and ckFileSystem have a macOS configure wrapper only. |
| X-5 | Must | Unknown | SPTI opens the drive with `GENERIC_READ \| GENERIC_WRITE` ([sptidriver.cc L84](https://github.com/kindahl/ckmmc/blob/51bef0d2bcd829e8b7d0c04c00dde590ae3048b3/src/windows/sptidriver.cc#L84)). The [Microsoft IOCTL_SCSI_PASS_THROUGH_DIRECT page](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ntddscsi/ni-ntddscsi-ioctl_scsi_pass_through_direct) does not state the privileges needed. I did not test it. Linux and macOS: no transport. |
| X-6 | Must | Partial | `ckcore::Progress` gives percent, status text and messages ([progress.hh L55-L83](https://github.com/kindahl/ckcore/blob/5712c4da47c15fbb37358be30ec7d87098f16497/include/ckcore/progress.hh#L55-L83)). Buffer fill and speed do not apply, because there is no write path. |
| X-7 | Must | Partial | `Progress::cancelled()` is checked by `FileSystemWriter` ([filesystemwriter.cc L196-L250](https://github.com/kindahl/ckfilesystem/blob/c0e9228eb095629050f4fac05416bcef72de1def/src/filesystemwriter.cc#L196-L250)). Leaving the drive in a usable state is the caller's job. |
| X-8 | Must | Partial | `transport_with_sense` returns the raw sense buffer and status byte ([scsidriver.hh L102-L106](https://github.com/kindahl/ckmmc/blob/51bef0d2bcd829e8b7d0c04c00dde590ae3048b3/include/ckmmc/scsidriver.hh#L102-L106)). Sense decoding is in InfraRecorder's [core2_util.cc](../../src/app/core/core2_util.cc) L30. Other calls return only `bool`. |
| X-9 | Must | Partial | ckFileSystem: yes. ckMMC: no virtual drive, and no injection point for a mock (see Facts). |
| X-10 | Must | Partial | No activity since 2012 and no maintainer. The code is small enough (about 26k lines in all) to take over, but it needs C++17 fixes and a Unix build repair before any new work. |
| X-11 | Nice | No | No distribution, vcpkg or Homebrew packages. It would have to be vendored. |
| X-12 | Nice | Yes | In-process C++ libraries. |

#### Risks and open questions

- **No write path.** Choosing this candidate means writing an MMC burning engine for CD (DAO cue sheets, TAO, CD-Text, ISRC/MCN, multisession), DVD±R/RW, DVD-RAM and BD from scratch. That is the hardest part of the back end, and nothing here helps with it.
- **No Linux or macOS transport.** Burnish would need an SG_IO back end for Linux and an IOKit SCSITask (or DiscRecording) back end for macOS behind ckMMC's `ScsiDriver` interface. The interface is small (scan, timeout, transport, transport with sense), so adding these is feasible. But it is new code with no upstream to review it.
- **ckFileSystem gaps.** Rock Ridge (FS-4, Must) is missing. UDF is only 1.02, and two open issues report broken UDF output. There is no UEFI El Torito entry. Unix time zones are written as UTC+0, and Unix large-file offsets are truncated. The two UDF reports ([#3](https://github.com/kindahl/ckfilesystem/issues/3), [#4](https://github.com/kindahl/ckfilesystem/issues/4)) were not reproduced here.
- **Toolchain rot.** Dynamic exception specifications and `std::auto_ptr` stop the code compiling as C++17 or later. ckFileSystem's `Makefile.am` lists files that no longer exist. ckMMC has no non-Visual-Studio build.
- **Single author, no activity since 2012.** No fork carries fixes. Burnish would own the code outright.
- **Possible partial use.** ckFileSystem (with ckCore) could stay as the image builder, with Rock Ridge added, behind a back end that does the writing. It should be compared feature by feature with the image builders of the other candidates before deciding.
- **Unknown:** whether SPTI works without administrator rights on current Windows (X-5). The Microsoft reference page does not say, and I did not test it.
- **Unknown:** whether ckCore's and ckFileSystem's Unix builds compiled at the last commit. I did not build anything, as instructed. The stale `Makefile.am` suggests the ckFileSystem build broke on 2012-08-25.

#### Sources

- ckCore repository, commit `5712c4d`: https://github.com/kindahl/ckcore/tree/5712c4da47c15fbb37358be30ec7d87098f16497
- ckFileSystem repository, commit `c0e9228`: https://github.com/kindahl/ckfilesystem/tree/c0e9228eb095629050f4fac05416bcef72de1def
- ckMMC repository, commit `51bef0d`: https://github.com/kindahl/ckmmc/tree/51bef0d2bcd829e8b7d0c04c00dde590ae3048b3
- ckFileSystem issues: https://github.com/kindahl/ckfilesystem/issues
- ckMMC issues: https://github.com/kindahl/ckmmc/issues
- Upstream InfraRecorder repository and readme: https://github.com/kindahl/infrarecorder/blob/master/readme.txt
- InfraRecorder on SourceForge (files and code): https://sourceforge.net/projects/infrarecorder/files/ and https://sourceforge.net/p/infrarecorder/code/
- Repology API (packaging): https://repology.org/api/v1/project/ckcore (also `ckfilesystem`, `ckmmc`)
- Microsoft, IOCTL_SCSI_PASS_THROUGH_DIRECT: https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ntddscsi/ni-ntddscsi-ioctl_scsi_pass_through_direct
- Burnish source, `src/app/core/core2*.cc`, `cd_text.cc`, `core2_util.cc` (this repository)
- Section 1 of this document, for how InfraRecorder used cdrtools

### 3.2 libburn, libisofs and libisoburn

Versions read: libburn 1.5.8 (tag `release-1.5.8`), libisofs 1.5.8.pl02 and libisoburn 1.5.8.pl02 (tags `release-1.5.8.pl02`). I downloaded the release tarballs and checked that the files cited below are byte-identical to the same files at those tags in the upstream Gitea repositories, so line links point at the tags. Nothing was built or run.

#### Summary

The libburnia libraries are a GPLv2-or-later C stack: libburn drives MMC burners, libisofs builds and reads ISO 9660 images, and libisoburn joins the two and adds multisession handling. libisoburn also contains xorriso's in-process C API. Coverage of the burning and ISO side is broad. That includes audio CD in SAO with CD-Text, ISRC, MCN and pregaps, DVD/BD formatting, Rock Ridge, Joliet, El Torito with EFI, files over 4 GiB, and multisession import. The two large gaps are platform and filesystem. Real drives work only on Linux, FreeBSD, Solaris, NetBSD and OpenBSD. Windows has only an untested libcdio path under Cygwin or MinGW, and macOS has no working path. libisofs has no UDF, so it cannot make UDF or DVD-Video discs. Thomas Schmitt does all the maintenance alone, so the bus factor is 1. The project is active: he made commits in December 2026.

#### Facts

| Field | Finding |
| --- | --- |
| License | All three libraries are **GPL version 2 or later**. libburn: [COPYING](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/COPYING) (GPLv2 text), [COPYRIGHT](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/COPYRIGHT), [README:843](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/README#L843), [libburn.h header](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1-L4). libisofs: [COPYRIGHT](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/COPYRIGHT), [libisofs.h:8-11](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h#L8-L11). libisoburn: [COPYRIGHT](https://dev.lovelyhq.com/libburnia/libisoburn/src/tag/release-1.5.8.pl02/COPYRIGHT), [libisoburn.h:8-9](https://dev.lovelyhq.com/libburnia/libisoburn/src/tag/release-1.5.8.pl02/libisoburn/libisoburn.h#L8-L9). The xorriso API inside libisoburn is also GPLv2+ ([xorriso.h:6](https://dev.lovelyhq.com/libburnia/libisoburn/src/tag/release-1.5.8.pl02/xorriso/xorriso.h#L6)). Only the separate "GNU xorriso" tarball is GPLv3+, and the README says that "the licenses of libburnia libraries and applications are not affected" ([libburn README:542-545](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/README#L542-L545)). Building libisoburn against libreadline makes its license GPLv3+ ([libisoburn README:108-109](https://dev.lovelyhq.com/libburnia/libisoburn/src/tag/release-1.5.8.pl02/README#L108-L109)). This doesn't matter for Burnish. I grepped every `.c`/`.h` file in the three library directories. No file has a GPLv2-only or other incompatible license. A few files carry extra permissive grants: `cleanup.c` (BSD outside GPL projects) and `make_isohybrid_mbr.c` (LGPL/MIT/BSD, from syslinux). Six small libburn headers have no license header at all (`debug.h`, `error.h`, `null.h`, `read.h`, `source.h`, `util.h`). They fall under the package COPYING. Optional dependency: libcdio is GPLv3+ ([libcdio COPYING](https://github.com/libcdio/libcdio/blob/2.4.0/COPYING)). |
| GPLv3 compatibility | **Yes.** GPLv2-or-later code can be combined into a GPLv3 program. The authors also state that they read dynamic linking as "use of" rather than "derivation from" their work ([libburn README:862-871](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/README#L862-L871)). Burnish doesn't need that clarification. |
| Platform support (real drives) | The OS adapter is chosen at compile time in [sg.c:14-83](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/sg.c#L14-L83). Adapters: `sg-linux.c` (Linux), `sg-freebsd.c` (FreeBSD and kFreeBSD, CAM), `sg-solaris.c` (Solaris uscsi), `sg-netbsd.c` (NetBSD and OpenBSD), `sg-libcdio.c` (any OS with GNU libcdio), and `sg-dummy.c` (all other systems: "no drives", stdio pseudo-drives only, [sg.c:62-67](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/sg.c#L62-L67)). Officially supported: Linux ≥ 2.4, FreeBSD with ATAPI/CAM, OpenSolaris, NetBSD. "On other X/Open compliant systems there will only be pseudo drives" ([README:137-142](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/README#L137-L142); same list in [libisoburn README:26-31](https://dev.lovelyhq.com/libburnia/libisoburn/src/tag/release-1.5.8.pl02/README#L26-L31)). |
| Windows | **No native adapter.** `configure` makes libcdio the default transport on `cygwin*` and `mingw*` hosts ([configure.ac:266-281](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/configure.ac#L266-L281)). That was added in 2012 ("Configuration for use of libcdio on cygwin", [cdrskin/changelog.txt:11454](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/cdrskin/changelog.txt#L11454)). libburn insists on libcdio's `MMC_RDWR` or `MMC_RDWR_EXCL` access mode ([sg-libcdio.c:559-584](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/sg-libcdio.c#L559-L584)). libcdio's Windows driver accepts those modes and sends them through its SPTI ioctl path ([win32.c:238-241, 339-344](https://github.com/libcdio/libcdio/blob/2.4.0/lib/driver/MSWindows/win32.c#L238-L344)). It treats `_EXCL` the same as the plain mode, so the drive is not locked exclusively. So a Cygwin or MinGW build *should* reach real drives on Windows. But libburnia does not list Windows as supported, and I found no test report. The only Windows package I found, MSYS2's `xorriso`, declares no libcdio dependency ([PKGBUILD](https://github.com/msys2/MSYS2-packages/blob/master/xorriso/PKGBUILD)), so it presumably builds with the dummy adapter (my inference). The code is POSIX C (`unistd.h`, pthreads, signals), so an MSVC build would need porting work (from reading the includes; not tried). |
| macOS | **No support, now or in the shipped tree's history** (I checked the 1.5.8 tree and changelogs, not the full git history). There is no Darwin adapter. The libcdio route fails: libcdio's macOS driver has only one access mode, it ignores the requested mode ([osx.c:2012-2019](https://github.com/libcdio/libcdio/blob/2.4.0/lib/driver/osx.c#L2012-L2019)), and it reports `"OS X"` ([osx.c:1568-1569](https://github.com/libcdio/libcdio/blob/2.4.0/lib/driver/osx.c#L1568-L1569)). libburn then refuses with "libcdio provides no MMC_RDWR access mode" ([sg-libcdio.c:573-584](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/sg-libcdio.c#L573-L584)). On macOS the libraries can only build images and write to files. |
| Maintenance health | Latest releases: libburn 1.5.8 on 2026-04-02 ([ChangeLog:1](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/ChangeLog#L1)). libisofs 1.5.8.pl02 on 2026-05-22 ([ChangeLog:1](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/ChangeLog#L1)). libisoburn 1.5.8.pl02 on 2026-05-22 ([ChangeLog:1](https://dev.lovelyhq.com/libburnia/libisoburn/src/tag/release-1.5.8.pl02/ChangeLog#L1)). The release before was 1.5.6 in June 2023, so feature releases come every two to three years, with patch releases between. Last commits: libburn 2026-12-08, libisofs 2026-11-04, libisoburn 2026-11-03 ([libburn commits](https://dev.lovelyhq.com/libburnia/libburn/commits/branch/master), [libisofs commits](https://dev.lovelyhq.com/libburnia/libisofs/commits/branch/master), [libisoburn commits](https://dev.lovelyhq.com/libburnia/libisoburn/commits/branch/master)). **Bus factor 1.** Thomas Schmitt wrote every one of the last 50 commits in each of the three repositories (Gitea API). For libburn those 50 commits span June 2023 to December 2026. The other copyright holders (Mario Danic, Vreixo Formoso) haven't committed in that window. The project releases tarballs and keeps old APIs: new calls get `_v2` names rather than changing existing ones (for example `burn_drive_get_status_v2`, [ChangeLog:3-17](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/ChangeLog#L3-L17)). |
| Contribution policy | Every change goes "through the hands of a current libburnia copyright holder". AI-generated contributions are accepted only as marked reports or proposals ([README_AI](https://dev.lovelyhq.com/libburnia/libburn/src/commit/1c9fce1d392f05eca51a0b82e97cad32832d0514/README_AI)). Fixes that Burnish needs upstream depend on one person accepting them. |
| API stability | The sonames have been stable for a long time: libburn.so.4, libisofs.so.6, libisoburn.so.1 ([libisoburn README:40-41, 58](https://dev.lovelyhq.com/libburnia/libisoburn/src/tag/release-1.5.8.pl02/README#L40-L58); libtool `CURRENT-AGE` = 4, 6, 1 in each `configure.ac`). Version scripts export only the public API ([libburn README:88-90](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/README#L88-L90)). Every call carries an `@since` tag. Runtime version checks are expected ([libburn.h:3953-3976](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L3953-L3976)). The last binary break the header records was in libburn 0.3.1 ([libburn.h:526](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L526)). |
| In-process library vs CLI | **In-process C libraries** with `extern "C"`-safe headers. There are three layers: libburn ([libburn.h](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h)), libisofs ([libisofs.h](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h)), and libisoburn ([libisoburn.h](https://dev.lovelyhq.com/libburnia/libisoburn/src/tag/release-1.5.8.pl02/libisoburn/libisoburn.h)), which "wraps" a few libburn and libisofs calls and handles multisession ([libisoburn.h:18-60](https://dev.lovelyhq.com/libburnia/libisoburn/src/tag/release-1.5.8.pl02/libisoburn/libisoburn.h#L18-L60)). libisoburn.so also contains **xorriso's command API** (`Xorriso_new`, `Xorriso_option_*`, about 220 calls) through `xorriso.h` ([xorriso.h:1-40](https://dev.lovelyhq.com/libburnia/libisoburn/src/tag/release-1.5.8.pl02/xorriso/xorriso.h#L1-L40), [Makefile.am:20-44](https://dev.lovelyhq.com/libburnia/libisoburn/src/tag/release-1.5.8.pl02/Makefile.am#L20-L44)). It is not thread-safe per object, and it must not be mixed with the lower-level calls ([xorriso.h:29-40](https://dev.lovelyhq.com/libburnia/libisoburn/src/tag/release-1.5.8.pl02/xorriso/xorriso.h#L29-L40)). libisoburn and xorriso handle **data only**: "libisoburn is not suitable for audio (CD-DA)" ([libisoburn README:18-20](https://dev.lovelyhq.com/libburnia/libisoburn/src/tag/release-1.5.8.pl02/README#L18-L20)). Audio CDs need direct libburn calls. The CLIs (cdrskin, xorriso) are built on the same libraries. |
| Testable without hardware | **Partly.** libburn's `stdio:` pseudo-drives ([libburn.h:972-1011](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L972-L1011)): role 2 is a regular file or block device that behaves "like DVD-RAM but it can simulate writing", role 3 is sequential write-only "like a blank DVD-R", and the profile is always reported as `0xffff`. Restrictions in the code: a stdio write accepts **one session with one track** ([write.c:2934-2947](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/write.c#L2934-L2947)). Blanking works only on real drives and on stdio role 5 ([async.c:429-441](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/async.c#L429-L441)). Formatting refuses stdio drives ("Drive is a virtual placeholder", [async.c:507-513](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/async.c#L507-L513)). Audio reading requires a real MMC drive ([libburn.h:4352-4353](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L4352-L4353)). Multisession *growing* works on stdio files, because libisoburn emulates it on overwritable media and files ([libisofs README:108-113](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/README#L108-L113)). The released versions can't emulate CD media, audio tracks, TAO/SAO, CD-Text, blanking or formatting. **Unreleased:** git master added `burn_drive_set_stdio_emul_outmost()` (marked `@since 1.6.0`). It lets stdio drives "coarsely emulate ... audio or multi-track", plus CD-Text and multiple sessions, "mainly for testing" ([libburn.h at 1c9fce1, L3244-3259](https://dev.lovelyhq.com/libburnia/libburn/src/commit/1c9fce1d392f05eca51a0b82e97cad32832d0514/libburn/libburn.h#L3244-L3259)). It records no track layout in the file. The libisofs and libisoburn side is fully testable against image files. |
| Packaging | Linux distributions package all three. Debian has libburn 1.5.8-1.3, libisofs 1.5.8.pl02-1.2 and libisoburn 1.5.8.pl02-2 in sid/forky, and 1.5.6 in trixie ([libburn](https://sources.debian.org/src/libburn/), [libisofs](https://sources.debian.org/src/libisofs/), [libisoburn](https://sources.debian.org/src/libisoburn/)). Fedora rawhide has 1.5.8 of all three ([libburn](https://src.fedoraproject.org/rpms/libburn), [libisofs](https://src.fedoraproject.org/rpms/libisofs), [libisoburn](https://src.fedoraproject.org/rpms/libisoburn)). Arch `extra` has libburn 1.5.8 and libisofs/libisoburn 1.5.8.2 ([libburn](https://archlinux.org/packages/?name=libburn)). **Homebrew:** `libisofs` 1.5.8.pl02 and `xorriso` 1.5.8.pl02 (the GNU standalone tarball, which bundles all three libraries) exist. There is no `libburn` or `libisoburn` formula ([libisofs](https://formulae.brew.sh/formula/libisofs), [xorriso](https://formulae.brew.sh/formula/xorriso); the API returned 404 for `libburn` and `libisoburn`). **vcpkg:** none of libburn, libisofs, libisoburn or libcdio is in [versions/baseline.json](https://github.com/microsoft/vcpkg/blob/master/versions/baseline.json) (checked 2026-12-11). **MSYS2:** only `xorriso`, in the Cygwin-like `msys` repository ([PKGBUILD](https://github.com/msys2/MSYS2-packages/blob/master/xorriso/PKGBUILD)), with no libcdio. The build uses autotools only. Outside Linux, Burnish would have to vendor and build the libraries itself. |

#### Coverage

Links: LB = [libburn.h @ release-1.5.8](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h), LI = [libisofs.h @ release-1.5.8.pl02](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h), LIB = [libisoburn.h @ release-1.5.8.pl02](https://dev.lovelyhq.com/libburnia/libisoburn/src/tag/release-1.5.8.pl02/libisoburn/libisoburn.h). Ratings assume Linux. See X-3 and X-4 for the other platforms.

| ID | Priority | Coverage | Note |
| --- | --- | --- | --- |
| DRV-1 | Must | Yes | `struct burn_drive_info` has `vendor`, `product` and `revision` ([LB:599-605](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L599-L605)). `burn_drive_scan` ([LB:1071](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1071)). |
| DRV-2 | Must | Yes | You can call `burn_drive_scan` again, but only after freeing every earlier drive-info array. "If there are drives left, then burn_drive_scan() will refuse to work" ([LB:1050-1055](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1050-L1055)). So rescanning needs all drives idle and released. |
| DRV-3 | Must | Yes | Profile list from `burn_drive_get_all_profiles` ([LB:3614](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L3614)), plus read/write bits for CD and DVD ([LB:615-641](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L615-L641)). |
| DRV-4 | Must | Yes | `burn_disc_get_multi_caps` returns `might_do_tao`, `might_do_sao` and `might_do_raw` for the loaded media ([LB:3850](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L3850)). CD write modes are not probed by default. `burn_drive_probe_cd_write_modes` does that ([LB:1222-1234](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1222-L1234)). |
| DRV-5 | Must | Yes | `burn_drive_get_speedlist` uses GET PERFORMANCE and mode page 2Ah for the loaded media ([LB:3717](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L3717)). |
| DRV-6 | Nice | Partial | Maximum speeds: `burn_drive_get_write_speed` and `burn_drive_get_read_speed` ([LB:3683](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L3683), [LB:3701](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L3701)). `buffer_size` is marked deprecated ([LB:646-647](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L646-L647)). Buffer capacity shows up in the progress struct during writes. |
| DRV-7 | Nice | Partial | No flag struct. `burn_drive_get_feature_codes` and `burn_drive_get_feature` return raw MMC feature codes ([LB:3639](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L3639), [LB:3670](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L3670)). |
| DRV-8 | Must | Yes | Eject: `burn_drive_release(d, 1)` ([LB:1264-1269](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1264-L1269)). Load: the `load` argument of `burn_drive_grab` ([LB:1212-1220](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1212-L1220)). |
| DRV-9 | Must | Yes | `burn_drive_grab` locks the tray ([drive.c:504](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/drive.c#L504)). `burn_drive_leave_locked` keeps it locked after release ([LB:1290-1299](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1290-L1299)). |
| DRV-10 | Must | Partial | There is no media-change event call (I searched libburn.h). The app has to poll with `burn_drive_re_assess` ([LB:1261](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1253-L1261)) or release and grab again. Holding a grab locks the tray and opens the device exclusively. That gets in the way of other programs and of polling while idle. |
| MED-1 | Must | Yes | `burn_disc_get_profile` ([LB:1672](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1672)). |
| MED-2 | Must | Yes | `burn_disc_get_status` returns blank, appendable or full ([LB:1309](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1309)). `burn_disc_erasable` ([LB:1731](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1731)). Sessions come from `burn_drive_get_disc` ([LB:2778](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L2778)). |
| MED-3 | Must | Yes | `burn_disc_available_space` ([LB:1637](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1637)). Used space from `burn_disc_get_sectors` ([LB:3903](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L3903)). |
| MED-4 | Must | Yes | `burn_track_get_entry` (TOC entry) and `burn_track_get_mode` ([LB:3866](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L3866), [LB:3938](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L3938)). |
| MED-5 | Must | Yes | `burn_disc_get_msc1` and `burn_disc_track_lba_nwa` ([LB:1617](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1617), [LB:1559](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1559)). |
| MED-6 | Nice | Partial | `burn_disc_get_phys_format_info` gives the book type and layer count, but "mainly ... DVD-R family" ([LB:1521-1539](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1521-L1539)). |
| MED-7 | Nice | No | No region or RPC call in libburn.h (I searched for "region" and "RPC"). |
| MED-8 | Nice | Yes | `burn_disc_get_leadin_text` reads CD-Text packs from the lead-in ([LB:1499](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1499)). The packs can be decoded with `burn_session_input_sheet_v07t` and related calls. |
| MED-9 | Drop | n/a | HD DVD-R appears among the profiles but isn't needed. |
| WR-1 | Must | Yes | `burn_disc_write` with any `burn_source`: file, fd/pipe, fifo, or libisofs stream ([LB:2815-2970](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L2815-L2970)). The write types cover CD, sequential DVD-R[W], DVD+R, BD-R, DVD-RAM, DVD+RW and BD-RE ([LB:139-165](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L139-L165)). |
| WR-2 | Must | Yes | Single data track from a file source. |
| WR-3 | Must | Partial | `burn_session_by_cue_file` supports only `TRACK` types `AUDIO` and `MODE1/2048`, and `FILE` types `BINARY`, `MOTOROLA` and `WAVE`. It rejects a mix of audio and data ([LB:2100-2146](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L2100-L2146)). Common `MODE1/2352` and `MODE2/2352` BIN images are not supported. |
| WR-4 | Nice | No | There is a raw CD write mode (`BURN_WRITE_RAW`, [LB:167-182](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L167-L182)), but no reader for clone `.toc` images. |
| WR-5 | Must | Yes | SAO audio with `BURN_AUDIO` tracks and gapless tracks ([cdrskin.1:811-812](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/cdrskin/cdrskin.1#L811-L812)). Audio input is raw 16-bit stereo, little-endian by default. Byte swapping is available ([LB:2765](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L2765)). |
| WR-6 | Must | Partial | TAO audio works, with "2s gaps between tracks" ([LB:146-147](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L146-L147)). Pregap control "affects only CD SAO write runs" ([LB:2718-2736](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L2718-L2736)), so there's no "TAO without pregap". Use SAO for gapless audio. |
| WR-7 | Nice | Yes | `burn_track_set_pregap_size`, `burn_track_set_postgap_size` and `burn_track_set_index` (SAO only, [LB:2686-2755](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L2686-L2755)). |
| WR-8 | Must | Yes | `burn_session_set_cdtext` and `burn_track_set_cdtext`, 8 language blocks ([LB:2362](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L2362), [LB:2597](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L2597)). CD-Text is written in the SAO lead-in ([LB:2567-2570](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L2567-L2570)). |
| WR-9 | Nice | Yes | `burn_track_set_isrc` / `_isrc_string` ([LB:2663-2677](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L2663-L2677)). MCN: `burn_write_opts_set_mediacatalog` ([LB:3344-3360](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L3344-L3360)). |
| WR-10 | Must | Yes | TAO only: "SAO is currently not capable of writing a mix of data and audio tracks. You must use BURN_WRITE_TAO" ([LB:1932-1933](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1932-L1933)). As a result, mixed-mode discs can't have CD-Text, which needs SAO. |
| WR-11 | Must | Yes | `burn_write_opts_set_multi` on CD, DVD-R[W] (not DAO), DVD+R and BD-R ([LB:3362-3374](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L3362-L3374)). libisoburn emulates multisession on DVD+RW, DVD-RAM and BD-RE. **CD sessions are Mode 1, not Mode 2 XA**: "cdrskin will not write CD-ROM XA" ([cdrskin.1:551-558](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/cdrskin/cdrskin.1#L551-L558)). Not possible on DVD-R DL. |
| WR-12 | Must | Yes | `burn_disc_close_damaged(o, 1)`, where bit0 means "force close, even if no damage was seen" (CD-R/RW, DVD-R/RW, DVD+R, DVD+R DL, BD-R; [LB:1584-1605](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1584-L1605)). This is documented as a recovery call. xorriso exposes it as `-close_damaged force` ([xorriso.1:3137-3148](https://dev.lovelyhq.com/libburnia/libisoburn/src/tag/release-1.5.8.pl02/xorriso/xorriso.1#L3137-L3148)). |
| WR-13 | Must | Yes | `burn_write_opts_set_simulate` ([LB:3283-3303](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L3283-L3303)). Not available on DVD+R or BD-R ([cdrskin.1:211-213](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/cdrskin/cdrskin.1#L211-L213)). |
| WR-14 | Must | Yes | `burn_drive_set_speed` and `burn_drive_set_speed_exact` ([LB:3109](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L3109), [LB:3128](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L3128)). |
| WR-15 | Must | Yes | `burn_write_opts_set_write_type`, or the automatic `burn_write_opts_auto_write_type` ([LB:3234-3265](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L3234-L3265)). |
| WR-16 | Must | Yes | On by default when the drive supports it ([options.c:47-48](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/options.c#L47-L48)). |
| WR-17 | Nice | Yes | `burn_write_opts_set_underrun_proof(o, 0)` ([LB:3314](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L3305-L3315)). |
| WR-18 | Nice | Yes | Overburn through `burn_write_opts_set_force`, since 1.5.6 ([LB:3457-3468](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L3457-L3468)). |
| WR-19 | Nice | Yes | Done above the back end. |
| WR-20 | Must | Yes | Through DRV-8. |
| WR-21 | Nice | No | No layer-break API. DVD-R DL is written in DAO only ([cdrskin.1:195-196](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/cdrskin/cdrskin.1#L195-L196)). The only "layer jump" text in the source is a feature-name string ([mmc.c:1957](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/mmc.c#L1957)). |
| WR-22–24 | Drop | n/a | Byte swapping and padding exist (`burn_track_set_byte_swap`, `burn_track_define_data`). The rest are not needed. |
| ER-1 | Must | Yes | `burn_disc_erase(d, fast)` for CD-RW and DVD-RW ([LB:1784-1796](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1784-L1796)). |
| ER-2 | Nice | No | Only full and fast blanking. There are no session-blank or unclose modes ([LB:1784-1796](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1784-L1796); the cdrskin `blank=` list has none). |
| ER-3 | Must | Yes | `burn_disc_format` formats DVD-RAM and BD-RE initially or again, with bit6 to "avoid lengthy media certification" (quick), and "de-ices" DVD+RW with bit4 (full) ([LB:1799-1841](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1799-L1841)). DVD+RW needs no quick format before writing. |
| ER-4 | Nice | Yes | DVD-RW to Restricted Overwrite is the main case of `burn_disc_format` ([LB:1799-1803](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1799-L1803)). |
| ER-5 | Nice | Partial | Force: `burn_disc_pretend_full` ([LB:1322-1338](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1322-L1338)). Speed: `burn_drive_set_speed`. I found no simulated erase. |
| ER-6 | Must | Yes | Progress from `burn_drive_get_status`: blanking counts 0–0x10000 ([LB:700-705](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L700-L705)), and formatting reports `BURN_DRIVE_FORMATTING` until idle ([LB:1804-1808](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1804-L1808)). |
| RD-1 | Must | Yes | `burn_read_data` reads 2048-byte data sectors ([LB:4296-4336](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L4296-L4336)). The app writes the copy loop. `burn_disc_read` "was and is defunct" ([LB:1895](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1895)). |
| RD-2 | Must | Yes | `burn_read_data` returns the bytes read before an error, with flags for retrying single blocks and keeping quiet ([LB:4310-4331](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L4310-L4331)). Skipping bad blocks is the app's loop. xorriso's `-check_media` already does this (in libisoburn). |
| RD-3 | Nice | No | No raw or subchannel reading API. The read options for C2 and subcodes only apply to the defunct `burn_disc_read` ([LB:3550-3597](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L3550-L3597)). |
| RD-4 | Must | Yes | `burn_read_audio` (2352-byte sectors) and `burn_drive_extract_audio_track`, which writes WAV ([LB:4339-4433](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L4339-L4433)). Expect leading and trailing zeros and slight truncation ([LB:4345-4349](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L4345-L4349)). |
| RD-5 | Nice | No | No paranoia or overlap reads. There is only the drive's DAP flag (bit3). libcdio-paranoia would be a separate dependency. |
| RD-6 | Nice | No | No C2 scan. See RD-3. |
| RD-7 | Must | Yes | `isoburn_read_image` loads the last session's tree, including Rock Ridge and Joliet ([LIB:2662](https://dev.lovelyhq.com/libburnia/libisoburn/src/tag/release-1.5.8.pl02/libisoburn/libisoburn.h#L2662)). It does not keep UDF or HFS+ from foreign images ([libisofs README:129-142](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/README#L129-L142)). |
| RD-8 | Nice | Yes | `burn_drive_set_speed(d, read, write)` ([LB:3109](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L3109)). |
| CP-1 | Must | Yes | RD-1 + WR-2 for data. RD-4 + WR-5 for audio, done by the app. |
| CP-2 | Nice | Partial | The app can feed `burn_read_data` output into an fd or custom `burn_source` that writes to a second drive. There's no ready-made call. |
| VF-1 | Must | Yes | libisofs reads file contents back from the disc without the OS mounting it ([libisofs README:95-100](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/README#L95-L100)). It can also record and check per-file MD5s ([libisofs README:86-97](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/README#L86-L97)). |
| VF-2 | Nice | Yes | Session MD5 tags (`iso_image_get_session_md5`, [LI:9098](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h#L9098)), or a sector compare with `burn_read_data`. |
| FS-1 | Must | Yes | `iso_write_opts_set_iso_level` 1, 2, 3 ([LI:1420-1435](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h#L1420-L1435)). |
| FS-2 | Nice | Yes | `iso_write_opts_set_iso1999` ([LI:1578](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h#L1578)). |
| FS-3 | Must | Yes | `iso_write_opts_set_joliet`, plus `_joliet_long_names` (103 characters) and `_joliet_longer_paths` ([LI:1476](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h#L1476), [LI:1874-1883](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h#L1874-L1883)). |
| FS-4 | Must | Yes | `iso_write_opts_set_rockridge` ([LI:1457](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h#L1457)). It is xorriso's default. |
| FS-5 | Must | **No** | libisofs has no UDF. The word "UDF" doesn't appear in libisofs.h. It is listed as unsupported in [README:129-135](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/README#L129-L135), and the only other mention is an old wish-list entry ([Roadmap:29-32](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/Roadmap#L29-L32)). HFS+ exists ([LI:1507](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h#L1507)). FAT32 is a placeholder ([LI:1510-1528](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h#L1510-L1528)). |
| FS-6 | Must | **No** | DVD-Video needs a UDF bridge, which FS-5 rules out. File sort weights exist (`iso_node_set_sort_weight`). |
| FS-7 | Must / Nice | Yes | Volume, volume set, publisher, data preparer, system, application, copyright, abstract and biblio IDs ([LI:3740-3920](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h#L3740-L3920)). |
| FS-8 | Nice | Partial | Strict d-characters by default. Relaxations: `allow_7bit_ascii`, `allow_full_ascii`, `allow_lowercase` ([LI:1798-1821](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h#L1798-L1821)), and `iso_write_opts_set_output_charset` through iconv ([LI:2160](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h#L2160)). There is no "DOS" mode with that name. |
| FS-9 | Nice | Yes | `iso_write_opts_set_omit_version_numbers` and `_allow_deep_paths` ([LI:1704-1712](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h#L1698-L1712)). |
| FS-10 | Must | Yes | `iso_image_set_boot_image` with `ELTORITO_NO_EMUL`, plus load segment and load size ([LI:4040](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h#L4040), [LI:4288-4318](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h#L4288-L4318)). |
| FS-11 | Nice | Yes | Floppy and hard-disk emulation ([LI:340-342](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h#L340-L342)). Several images with `iso_image_add_boot_image` ([LI:4071](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h#L4071)). |
| FS-12 | Nice | Yes | Platform ID `0xef` (EFI) ([LI:4242-4259](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h#L4242-L4259)). Also GPT/MBR hybrid images and an EFI system partition (`iso_write_opts_set_efi_bootp`, [LI:2741](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h#L2741)). "Tested are: PC-BIOS and EFI" ([README:81](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/README#L81)). |
| FS-13 | Must | Yes | `isoburn_prepare_disc` makes an add-on session from the loaded tree ([LIB:2854](https://dev.lovelyhq.com/libburnia/libisoburn/src/tag/release-1.5.8.pl02/libisoburn/libisoburn.h#L2854); model in [LIB:91-116](https://dev.lovelyhq.com/libburnia/libisoburn/src/tag/release-1.5.8.pl02/libisoburn/libisoburn.h#L91-L116)). At the lower level: `iso_write_opts_set_appendable` and `_ms_block` ([LI:2196-2213](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h#L2196-L2213)). |
| FS-14 | Must | Yes | `iso_write_opts_set_will_cancel` exists for "only the image size is desired" ([LI:1399-1418](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h#L1399-L1418)). The size comes from the burn_source's `get_size`. |
| FS-15 | Must | Yes | The app adds each node from a disk path (`iso_tree_add_new_node(..., path, ...)`, [LI:6683-6684](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h#L6683-L6684)), so it can keep the map. `iso_tree_get_node_path` gives the disc path ([LI:6920](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h#L6920)). |
| FS-16 | Must | Yes | Multi-extent files "up to 400 GB (level 3)" ([README:82](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/README#L82)). |
| X-1 | Must | Yes | GPLv2+. See Facts. |
| X-2 | Must | Yes | This is libburn's main platform. Linux uses the sg/sr adapter. |
| X-3 | Must | Partial | Not verified. There's only the libcdio adapter under Cygwin or MinGW, which isn't on the supported list. See Facts. |
| X-4 | Must (may be reduced) | No | Real drives can't be used. Images and files work. A DiscRecording path would have to be written separately. |
| X-5 | Must | Yes (Linux) | Needs read-write access to the device file ([LIB:71](https://dev.lovelyhq.com/libburnia/libisoburn/src/tag/release-1.5.8.pl02/libisoburn/libisoburn.h#L71)), which the `cdrom`/`optical` group gives. Windows: Unknown. I couldn't confirm whether libcdio's SPTI path works without administrator rights. |
| X-6 | Must | Yes | `struct burn_progress_v2`: session, track, sector/sectors, drive buffer capacity and free space, buffered bytes. The phase comes from the `burn_drive_status` enum ([LB:294-340](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L294-L340), [LB:726-770](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L726-L770)). FIFO fill: `burn_fifo_inquire_status` and `isoburn_get_fifo_status`. The app computes speed from bytes over time. |
| X-7 | Must | Partial | `burn_drive_cancel` works only while reading or writing ([LB:1996-2002](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1996-L2002)). "An erase operation is not cancellable" ([LB:1786-1788](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L1786-L1788)). Image generation is cancelled with `burn_src->cancel()` ([LI:3069-3071](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02/libisofs/libisofs.h#L3069-L3071)). By default libburn installs signal handlers that can call `exit(1)`. A GUI should pick mode `0x30` or install its own handler ([LB:4152-4216](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L4152-L4216)). |
| X-8 | Must | Partial | The message queue gives a numeric error code, severity, errno and text (`burn_msgs_obtain`, [LB:4056-4075](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/libburn.h#L4056-L4075); `iso_obtain_msgs`). The SCSI sense key, ASC and ASCQ appear only inside the text, as `[K AA QQ]` ([spc.c:1299](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8/libburn/spc.c#L1299)). The full SCSI log goes to a file or stderr (`burn_set_scsi_logging`). |
| X-9 | Must | Partial | Data, DVD-like and multisession-growing paths can be tested with `stdio:` files. CD audio, CD-Text, TAO/SAO, blanking and formatting can't in the released versions. Emulation is coming in 1.6.0 (see Facts). |
| X-10 | Must | Yes, with risk | Actively maintained, but by one person. |
| X-11 | Nice | Partial | Packaged by all the major distributions. On Homebrew, only libisofs and xorriso. Nothing on vcpkg. |
| X-12 | Nice | Yes | C libraries, plus the in-process xorriso API. |

#### Risks and open questions

- **Windows and macOS are the decisive gap.** Two of the three target platforms have no supported drive access. Windows might work through libcdio under Cygwin or MinGW, but no one upstream claims it does, and that build path would pull a POSIX runtime into the Windows app. macOS would need a new `sg-darwin.c` written by Burnish (IOKit SCSITaskDeviceInterface needs exclusive access, as the spec risks say), or a separate DiscRecording back end. If Burnish uses libburnia, it probably needs a second burning back end anyway.
- **No UDF and no DVD-Video.** FS-5 and FS-6 are Must rows. libisofs can't do them, so Burnish would need another UDF writer. libburn accepts any `burn_source`, so a different image builder can be paired with libburn. That keeps libburn usable on Linux even if libisofs isn't enough.
- **Bus factor 1.** One maintainer with strict rules on who may hold copyright in contributions. Patches for Windows, macOS or UDF would need his agreement or a long-lived fork.
- **BIN/CUE gaps.** There is no `MODE1/2352` or `MODE2/2352`, and no audio and data mixed in one cue sheet. Burnish would have to convert these itself or drop them.
- **No "TAO without pregap"** and no Mode 2 XA multisession. Behaviour differs a little from the old cdrecord path.
- **Cancel.** Blanking can't be cancelled. Libraries that handle signals themselves need careful setup in a GUI process.
- **Exclusive device access.** Holding a grab locks the tray and opens the device exclusively. Media-change polling has to release and grab again.
- **Unknown:** whether anyone has burned a disc with libburn plus libcdio on Windows. I searched the libburn and libisoburn trees and changelogs and found only the 2012 configure change. Whether SPTI needs administrator rights. Whether Mode 1 multisession CDs mount on every target OS (not tested). When 1.6.0, with the stdio CD emulation, will be released.

**Link the library or drive a CLI.** Linking is a real option here. The headers are stable C with `@since` tags and fixed sonames. Progress, cancel and errors come as structs and calls, not text to parse. libisoburn's `xorriso.h` gives xorriso's whole command set in-process too, which suits the data-disc path. A CLI (cdrskin or xorriso) only isolates crashes and signal handling in a child process. Both choices have the same platform limits, because the CLIs are built on the same libraries. Linking GPLv2+ code into a GPLv3 app is fine. Outside Linux, Burnish would vendor and build the libraries itself, since there are no vcpkg ports and Homebrew lacks libburn.

#### Sources

- libburn 1.5.8 source: [release tarball](https://files.libburnia-project.org/releases/libburn-1.5.8.tar.gz), [repository at tag release-1.5.8](https://dev.lovelyhq.com/libburnia/libburn/src/tag/release-1.5.8). Files: `README`, `COPYING`, `COPYRIGHT`, `ChangeLog`, `configure.ac`, `libburn/libburn.h`, `libburn/sg.c`, `libburn/sg-libcdio.c`, `libburn/drive.c`, `libburn/async.c`, `libburn/write.c`, `libburn/options.c`, `libburn/spc.c`, `libburn/mmc.c`, `cdrskin/cdrskin.1`, `cdrskin/changelog.txt`
- libburn git master at [1c9fce1](https://dev.lovelyhq.com/libburnia/libburn/src/commit/1c9fce1d392f05eca51a0b82e97cad32832d0514): `libburn/libburn.h` (`burn_drive_set_stdio_emul_outmost`) and `README_AI`. [Commit history](https://dev.lovelyhq.com/libburnia/libburn/commits/branch/master).
- libisofs 1.5.8.pl02 source: [release tarball](https://files.libburnia-project.org/releases/libisofs-1.5.8.pl02.tar.gz), [repository at tag](https://dev.lovelyhq.com/libburnia/libisofs/src/tag/release-1.5.8.pl02). Files: `README`, `COPYRIGHT`, `ChangeLog`, `Roadmap`, `configure.ac`, `libisofs/libisofs.h`. [Commit history](https://dev.lovelyhq.com/libburnia/libisofs/commits/branch/master).
- libisoburn 1.5.8.pl02 source: [release tarball](https://files.libburnia-project.org/releases/libisoburn-1.5.8.pl02.tar.gz), [repository at tag](https://dev.lovelyhq.com/libburnia/libisoburn/src/tag/release-1.5.8.pl02). Files: `README`, `COPYRIGHT`, `ChangeLog`, `Makefile.am`, `configure.ac`, `libisoburn/libisoburn.h`, `xorriso/xorriso.h`, `xorriso/xorriso.1`, `xorriso/README_gnu_xorriso`. [Commit history](https://dev.lovelyhq.com/libburnia/libisoburn/commits/branch/master).
- [Release directory](https://files.libburnia-project.org/releases/)
- GNU libcdio 2.4.0: [lib/driver/osx.c](https://github.com/libcdio/libcdio/blob/2.4.0/lib/driver/osx.c), [lib/driver/MSWindows/win32.c](https://github.com/libcdio/libcdio/blob/2.4.0/lib/driver/MSWindows/win32.c), [COPYING](https://github.com/libcdio/libcdio/blob/2.4.0/COPYING). I checked the same behaviour in [libcdio 2.1.0](https://ftp.gnu.org/gnu/libcdio/libcdio-2.1.0.tar.bz2).
- Debian: [libburn](https://sources.debian.org/src/libburn/), [libisofs](https://sources.debian.org/src/libisofs/), [libisoburn](https://sources.debian.org/src/libisoburn/)
- Fedora: [libburn](https://src.fedoraproject.org/rpms/libburn), [libisofs](https://src.fedoraproject.org/rpms/libisofs), [libisoburn](https://src.fedoraproject.org/rpms/libisoburn) (versions from the mdapi rawhide endpoint)
- Arch Linux: [package search](https://archlinux.org/packages/?name=libburn)
- Homebrew: [libisofs](https://formulae.brew.sh/formula/libisofs), [xorriso](https://formulae.brew.sh/formula/xorriso), [libcdio](https://formulae.brew.sh/formula/libcdio)
- vcpkg: [versions/baseline.json](https://github.com/microsoft/vcpkg/blob/master/versions/baseline.json)
- MSYS2: [xorriso PKGBUILD](https://github.com/msys2/MSYS2-packages/blob/master/xorriso/PKGBUILD)

### 3.3 Native APIs on each platform

#### Summary

This candidate uses each operating system's own burning stack behind one Burnish interface: libburn and libisofs on Linux (scored in depth in §3.2), IMAPI2 and IMAPI2FS on Windows, and DiscRecording on macOS. IMAPI2 and DiscRecording are in-process system libraries, so licensing and packaging cost nothing. Neither one reads discs, and neither covers the whole matrix. IMAPI2 has no test write, no finalize-only call, no Rock Ridge and no ISO level 3, and it can only write CD-Text or a mixed-mode CD if we generate the raw DAO-96 stream ourselves. DiscRecording covers most audio and write options, including SAO, CD-Text, ISRC, pregaps and test write, but it has no El Torito support and no documented way to import a previous session. It has had no new API since Mac OS X 10.5 and its reference documentation is gone from Apple's current site. Only Linux can be tested without a drive. The approach is workable, but it means three writers, three readers, a raw CD image generator for Windows and probably two filesystem builders. In practice it is the most expensive candidate to build and to test.

#### Facts

| Field | Linux: libburn + libisofs | Windows: IMAPI2 + IMAPI2FS | macOS: DiscRecording |
| --- | --- | --- | --- |
| License and GPLv3 compatibility | GPLv2 or later, so it can be used under GPLv3 ([libburn README][lb-readme], [libisofs README][li-readme]). | Part of Windows. GPLv3 leaves "System Libraries" of a "Major Component" out of Corresponding Source ([GPLv3 §1][gpl3]), so linking to them raises no license problem. | Part of macOS. The same GPLv3 §1 system-library rule applies ([GPLv3 §1][gpl3]). |
| Platform support | Real drives on Linux, FreeBSD, Solaris and NetBSD. Other systems get only `stdio:` pseudo-drives, so there is no real-drive support on Windows or macOS ([libburn README][lb-readme]). | Built into Windows since Vista and Server 2008. XP and 2003 needed an update package ([IMAPI portal][imapi-portal]). | Shipped in macOS 27.2.1 (`/System/Library/Frameworks/DiscRecording.framework`, checked locally). The SDK stub exports x86_64 and arm64e (`DiscRecording.tbd`). |
| Maintenance health | See §3.2. The README lists release 1.5.8 ([libburn README][lb-readme]). Homebrew ships libisofs 1.5.8.pl02 ([Homebrew libisofs][brew-libisofs]). | Not on Microsoft's list of deprecated Windows features, which was updated 2026-12-02 ([Deprecated features][win-deprecated]). The last feature additions listed are Windows 7 (gapless audio, less double stashing) and the Feature Pack for Storage (BD-R/BD-RE, raw CD DAO, burn verification) ([What's new in IMAPI][imapi-new]). The reference pages were last updated 2024-02-22 and the overview pages 2025-03-12 ([IMAPI portal][imapi-portal]). | The framework as a whole is not deprecated in the macOS 27.2 SDK. Only four FSRef-based functions carry `__OSX_DEPRECATED(10.2, 10.14, ...)` (`DRContentFile.h`). The newest availability macro in any header is 10.5: 422 declarations are marked 10.2, 111 are 10.3, 101 are 10.4, 72 are 10.5 and none are later (counted in the SDK headers). `developer.apple.com/documentation/discrecording` returned 404 on 2026-12-11. What is left is archive material: the 10.5 release notes, which say they are "no longer being updated" ([DR 10.5 release notes][dr-rn]), and sample code ([DataBurn][dr-databurn]). In short, it is legacy: still present, but frozen. |
| In-process library or CLI | In-process C libraries. | In-process COM (`CoCreateInstance`, for example [IDiscFormat2Data][idf2data]). | In-process framework with C and Objective-C APIs (`DRCoreBurn.h`). |
| Testable without hardware | Yes. `stdio:` pseudo-drives work as write targets ([libburn.h][lb-h], [libburn README][lb-readme]). | Partly. `IFileSystemImage` and `IRawCDImageCreator` build image streams without a drive ([IFileSystemImage][fsi], [IRawCDImageCreator][rawcreator]). Writing needs a real recorder: no virtual drive is documented, and all writers take an `IDiscRecorder2` ([IDiscFormat2Data][idf2data]). | No for burning. `DRBurn` is created for a `DRDevice` (`DRCoreBurn.h`), and no virtual device or write-to-file is documented. `hdiutil makehybrid` builds ISO, Joliet, UDF and El Torito images without a drive, but it is a separate CLI, not DiscRecording (`hdiutil makehybrid -help`, checked locally on macOS 27.2.1). |
| Packaging burden | Distribution packages (see §3.2). Not in vcpkg: the vcpkg port list has no libburn or libisofs ([vcpkg ports][vcpkg]). | None: a system component, with headers in the Windows SDK (`imapi2.h`, `imapi2fs.h`). | None: a system framework in the macOS SDK. |

#### Coverage

Values: **Yes** means the platform API does it. **Partial** means it is possible only with extra code of ours (raw MMC, OS ioctls or our own image generation), or only in part. **No** means there is no documented way. **Unknown** means it was not verifiable from primary sources. The Linux column summarizes §3.2; only rows checked against `libburn.h` or the libisofs README carry a value here.

Windows notes use these abbreviations: Rec2 is `IDiscRecorder2`, Rec2Ex is `IDiscRecorder2Ex`, DF2Data is `IDiscFormat2Data`, TAO is `IDiscFormat2TrackAtOnce`, RawCD is `IDiscFormat2RawCD`, FSI is `IFileSystemImage`. "Raw MMC" on Windows means `Rec2Ex::SendCommand*`, which takes any CDB and returns sense data ([Rec2Ex][rec2ex], [SendCommandGetDataFromDevice][rec2ex-get]).

**Drives and media**

| ID | Pri | Linux | Windows (IMAPI2) | macOS (DiscRecording) |
| --- | --- | --- | --- | --- |
| DRV-1 | Must | Yes: `burn_drive_scan`, with vendor, product and revision in `burn_drive_info` ([libburn.h][lb-h]) | Yes: Rec2 `VendorId`, `ProductId`, `ProductRevision` ([Rec2][rec2]) | Yes: `kDRDeviceVendorNameKey`, `ProductNameKey`, `FirmwareRevisionKey` (`DRCoreDevice.h`) |
| DRV-2 | Must | Yes: `burn_drive_info_forget` and rescan ([libburn.h][lb-h]) | Yes: `DDiscMaster2Events::NotifyDeviceAdded` and `NotifyDeviceRemoved` ([DDiscMaster2Events][dm2events]) | Yes: `kDRDeviceAppearedNotification` and `kDRDeviceDisappearedNotification` (`DRCoreDevice.h`) |
| DRV-3 | Must | Yes: `burn_drive_get_all_profiles` ([libburn.h][lb-h]) | Yes: `SupportedProfiles` and feature pages ([Rec2][rec2]) | Yes for writing: `kDRDeviceCanWrite{CD,CDR,…,BDR,BDRE}Key` (`DRCoreDevice.h`). Read support is available through `MMCDeviceInterface::GetConfiguration`, which needs no exclusive access (`SCSITaskLib.h`) |
| DRV-4 | Must | Yes: `BURN_WRITE_TAO`, `SAO`, `RAW` ([libburn.h][lb-h]) | Partial: the feature pages list them ([Rec2][rec2]), but you can't choose a write mode for data. You pick an interface instead: DF2Data, TAO, or RawCD for DAO-96 ([RawCD][rawcd]) | Yes: `kDRDeviceCanWriteCDTAOKey`, `CDSAOKey`, `CDRawKey`, `DVDDAOKey` (`DRCoreDevice.h`) |
| DRV-5 | Must | Yes: `burn_drive_get_speedlist` ([libburn.h][lb-h]) | Yes: `SupportedWriteSpeeds` and `SupportedWriteSpeedDescriptors` ([DF2Data][idf2data]) | Yes: `kDRDeviceBurnSpeedsKey` (`DRCoreDevice.h`) |
| DRV-8 | Must | Yes: `burn_drive_release(drive, eject)` ([libburn.h][lb-h]) | Yes: `EjectMedia`, `CloseTray` ([Rec2][rec2]) | Yes: `DRDeviceOpenTray`, `CloseTray`, `EjectMedia` (`DRCoreDevice.h`) |
| DRV-9 | Must | See §3.2 | Yes: `PrepareMedia` "locks the current media for exclusive access" ([TAO][tao], [RawCD][rawcd]), and writers take the exclusive lock themselves ([AcquireExclusiveAccess][rec2-acq]) | Partial: `DRDeviceAcquireExclusiveAccess` blocks other processes (`DRCoreDevice.h`). Tray locking during a burn is not documented |
| DRV-10 | Must | See §3.2 | Partial: no media-change event in IMAPI2. Poll `CurrentMediaStatus` ([DF2Data][idf2data]) or send GET EVENT STATUS NOTIFICATION through raw MMC | Yes: `kDRDeviceStatusChangedNotification` and `kDRDeviceMediaStateKey` (`DRCoreDevice.h`) |
| DRV-6, DRV-7 | Nice | See §3.2 | Partial: feature and mode pages ([Rec2Ex][rec2ex]) | Partial: `WriteBufferSizeKey`, `MaximumWriteSpeedKey`, and a subset of flags such as CD-Text, ISRC, index points, test write and BUP (`DRCoreDevice.h`) |
| MED-1 | Must | See §3.2 | Yes: `CurrentPhysicalMediaType`, which includes BD-ROM, BD-R and BD-RE ([IMAPI_MEDIA_PHYSICAL_TYPE][mediatype]) | Yes: `kDRDeviceMediaTypeKey`, which includes BD-R, BD-RE and BD-ROM (`DRCoreDevice.h`) |
| MED-2, MED-3 | Must | See §3.2 | Yes: `CurrentMediaStatus`, `TotalSectorsOnMedia`, `FreeSectorsOnMedia` ([DF2Data][idf2data]). Session count comes from `GetDiscInformation` ([Rec2Ex][rec2ex]) | Yes: `MediaIsBlank`, `IsAppendable`, `IsErasable`, `SessionCount`, `BlocksFree`, `BlocksUsed` (`DRCoreDevice.h`) |
| MED-4 | Must | See §3.2 | Partial: `GetTrackInformation` returns raw MMC data ([Rec2Ex][rec2ex]). `IOCTL_CDROM_READ_TOC_EX` gives the TOC ([READ_TOC_EX][toc-ex]) | Yes: `kDRDeviceTrackRefsKey` and `kDRDeviceTrackInfoKey` (`DRCoreDevice.h`), plus `DKIOCCDREADTOC` (`IOCDMediaBSDClient.h`) |
| MED-5 | Must | Yes: `burn_disc_get_msc1`, `burn_disc_track_lba_nwa` ([libburn.h][lb-h]) | Yes: `StartAddressOfPreviousSession`, `NextWritableAddress` ([DF2Data][idf2data]) | Yes: `kDRNextWritableAddressKey` and track session numbers (`DRCoreTrack.h`) |
| MED-8 | Nice | Yes: `burn_disc_get_leadin_text` ([libburn.h][lb-h]) | Yes, outside IMAPI: `IOCTL_CDROM_READ_TOC_EX` with `CDROM_READ_TOC_EX_FORMAT_CDTEXT` ([CDROM_READ_TOC_EX][toc-ex-struct]) | Yes: `DKIOCCDREADTOC` with format 5 (`IOCDTypes.h`), parsed by `DRCDTextBlockCreateArrayFromPackList` (`DRCoreCDText.h`) |

**Writing**

| ID | Pri | Linux | Windows (IMAPI2) | macOS (DiscRecording) |
| --- | --- | --- | --- | --- |
| WR-1 | Must | See §3.2 | Yes: `DF2Data::Write` takes any `IStream`, on CD, DVD±R(W), DVD-RAM, BD-R and BD-RE ([DF2Data][idf2data], [About IMAPI][imapi-about]) | Yes: a `DRTrack` with a data producer streams blocks (`DRTrack.h`). BD DAO is available as `kDRBurnStrategyBDDAO` (`DRCoreBurn.h`) |
| WR-2 | Must | See §3.2 | Yes: the ISO file is passed as an `IStream` to `DF2Data::Write` ([DF2Data][idf2data]) | Yes: `+[DRBurn layoutForImageFile:]` takes .dmg, .iso, .cue and .toc (`DRBurn_ContentSupport.h`) |
| WR-3 | Must | Yes: `burn_session_by_cue_file` ([libburn.h][lb-h]) | Partial: no CUE support. We must convert BIN/CUE into a DAO-96 raw stream for RawCD, which writes from MSF 95:00:00 on blank CD-R/RW only ([RawCD WriteMedia][rawcd-write]). `IRawCDImageCreator` takes audio tracks only ([AddTrack][rawcreator-addtrack]) | Yes: `.cue` through `layoutForImageFile:` (`DRBurn_ContentSupport.h`) |
| WR-4 | Nice | Partial: `BURN_WRITE_RAW` ([libburn.h][lb-h]) | Partial: RawCD with raw P-W subcode (`IMAPI_FORMAT2_RAW_CD_SUBCODE_IS_RAW`) ([sector types][rawsectortype]). Converting a clone `.toc` is our job | Unknown: `.toc` is accepted (`DRBurn_ContentSupport.h`), but the header doesn't say which `.toc` dialect |
| WR-5 | Must | Yes: `BURN_WRITE_SAO` ([libburn.h][lb-h]) | Yes: `IRawCDImageCreator` and RawCD ([IRawCDImageCreator][rawcreator]) | Yes: `kDRBurnStrategyCDSAO` (`DRCoreBurn.h`) |
| WR-6 | Must | Yes: `BURN_WRITE_TAO` ([libburn.h][lb-h]) | Partial: TAO audio works ([TAO][tao]), but the TAO interface has no pregap control. Gapless audio needs DAO (`DisableGaplessAudio`, [IRawCDImageCreator][rawcreator]) | Yes: `kDRBurnStrategyCDTAO` and `kDRPreGapLengthKey` (`DRCoreBurn.h`, `DRCoreTrack.h`) |
| WR-7 | Nice | Yes: `burn_track_set_pregap_size` ([libburn.h][lb-h]) | Partial: `AddSpecialPregap` covers track 1 only ([IRawCDImageCreator][rawcreator]). Other pregaps need our own raw stream | Yes: `kDRPreGapLengthKey` per track (`DRCoreTrack.h`) |
| WR-8 | Must | Yes: `burn_session_set_cdtext`, `burn_track_set_cdtext` ([libburn.h][lb-h]) | Partial: no CD-Text API. RawCD's docs say DAO-96 "supports … CD-Text" ([RawCD WriteMedia][rawcd-write]), so we would have to encode the lead-in R-W packs ourselves | Yes: `kDRCDTextKey` with `DRCDTextBlock` (`DRCoreBurn.h`, `DRCoreCDText.h`) |
| WR-9 | Nice | Yes: `burn_track_set_isrc`, `burn_write_opts_set_mediacatalog` ([libburn.h][lb-h]) | Yes in DAO: `IRawCDImageTrackInfo::put_ISRC` and `IRawCDImageCreator` MCN ([IRawCDImageTrackInfo][rawtrackinfo], [IRawCDImageCreator][rawcreator]) | Yes: `kDRTrackISRCKey`, `kDRMediaCatalogNumberKey` (`DRCoreTrack.h`, `DRCoreBurn.h`) |
| WR-10 | Must | Partial: TAO only, because SAO "is currently not capable of writing a mix of data and audio tracks" ([libburn.h][lb-h]) | Partial: `IRawCDImageCreator` takes audio only ([AddTrack][rawcreator-addtrack]), and TAO is audio only ([TAO][tao]). A mixed-mode CD means generating the raw data sectors (EDC/ECC) and subcode ourselves for RawCD | Yes: a layout is an array of `DRTrack` objects, and each track sets its own mode and block type (`DRCoreBurn.h`, `DRCoreTrack.h`) |
| WR-11 | Must | Yes: `burn_write_opts_set_multi` ([libburn.h][lb-h]) | Yes: `ForceMediaToBeClosed` off, `MultisessionInterfaces`, and `FSI::ImportFileSystem` ([DF2Data][idf2data], [FSI][fsi]). Mode 2 XA on CD is Unknown | Partial: `kDRBurnAppendableKey` leaves the disc open (`DRCoreBurn.h`). No API to import the previous session's tree was found in the headers (FS-13) |
| WR-12 | Must | See §3.2 | Partial: no IMAPI call. Send CLOSE TRACK/SESSION through raw MMC (`SendCommandNoData`) ([Rec2Ex][rec2ex]) | No: no close-only call in `DRCoreBurn.h` or `DRBurn.h` (`DRCoreBurn.h`) |
| WR-13 | Must | Yes: `burn_write_opts_set_simulate` ([libburn.h][lb-h]) | No in the format interfaces: DF2Data, TAO and RawCD have no test property ([DF2Data][idf2data], [TAO][tao], [RawCD][rawcd]). It might work by setting the Write Parameters mode page (`SetModePage`) and writing with `IWriteEngine2`, whose docs leave mode pages to the caller ([IWriteEngine2][we2]). Untested | Yes: `kDRBurnTestingKey` (`DRCoreBurn.h`) |
| WR-14 | Must | Yes: `burn_drive_set_speed` ([libburn.h][lb-h]) | Yes: `SetWriteSpeed` ([DF2Data][idf2data]) | Yes: `kDRBurnRequestedSpeedKey` (`DRCoreBurn.h`) |
| WR-15 | Must | Yes: `burn_write_opts_set_write_type` ([libburn.h][lb-h]) | Partial: chosen by interface (TAO or DAO-96). The mode for data is IMAPI's choice ([DF2Data][idf2data]) | Yes: `kDRBurnStrategyKey` and `kDRBurnStrategyIsRequiredKey` (`DRCoreBurn.h`) |
| WR-16, WR-17 | Must, Nice | Yes: `burn_write_opts_set_underrun_proof` ([libburn.h][lb-h]) | Yes: `BufferUnderrunFreeDisabled` ([DF2Data][idf2data]) | Yes: `kDRBurnUnderrunProtectionKey` (`DRCoreBurn.h`) |
| WR-18 | Nice | See §3.2 | No: no property found | No: no key found (`DRCoreBurn.h`) |
| WR-20 | Must | Yes: eject on release ([libburn.h][lb-h]) | Yes: `EjectMedia` ([Rec2][rec2]) | Yes: `kDRBurnCompletionActionEject` (`DRCoreBurn.h`) |
| WR-21 | Nice | See §3.2 | No: no layer-break property. `SendDvdStructure` exists, but its use for this is untested ([Rec2Ex][rec2ex]) | Yes: `kDRBurnDoubleLayerL0DataZoneBlocksKey` (`DRCoreBurn.h`) |
| WR-19 | Nice | Above the back end | Above the back end | Above the back end |

**Erasing and formatting**

| ID | Pri | Linux | Windows (IMAPI2) | macOS (DiscRecording) |
| --- | --- | --- | --- | --- |
| ER-1 | Must | Yes: `burn_disc_erase` ([libburn.h][lb-h]) | Yes: `EraseMedia` with `FullErase` ([IDiscFormat2Erase][erase]) | Yes: `kDREraseTypeQuick` and `kDREraseTypeComplete` (`DRCoreErase.h`) |
| ER-3 | Must | Yes: `burn_disc_format` ([libburn.h][lb-h]) | Partial: no format API. DF2Data formats "when required" during a write (`IMAPI_FORMAT2_DATA_WRITE_ACTION_FORMATTING_MEDIA`, [write actions][writeaction]). Quick or full FORMAT UNIT needs raw MMC | Unknown: the erase types are defined only as "make the disc appear blank" and "erase every byte" (`DRCoreErase.h`). Their effect on DVD+RW, DVD-RAM and BD-RE is not documented |
| ER-6 | Must | See §3.2 | Yes for erase: `DDiscFormat2EraseEvents` ([EraseMedia][erasemedia]). Background formatting shows up as write phases ([write actions][writeaction]) | Yes: erase status with percent complete and `kDREraseStatusChangedNotification` (`DRCoreErase.h`, `DRCoreStatus.h`) |
| ER-2, ER-4, ER-5 | Nice | See §3.2 | No: only `FullErase` ([IDiscFormat2Erase][erase]) | No: only quick and complete (`DRCoreErase.h`) |

**Reading.** IMAPI2 and DiscRecording have no read API. On Windows and macOS, every RD row means our own code on top of OS ioctls.

| ID | Pri | Linux | Windows (Win32 ioctls) | macOS (IOKit and BSD ioctls) |
| --- | --- | --- | --- | --- |
| RD-1, RD-2 | Must | Yes: `burn_read_data` ([libburn.h][lb-h]) | Partial: `ReadFile` on the volume, `IOCTL_CDROM_RAW_READ` ([raw read][rawread]), or READ CD through raw MMC. Error skipping is our code | Partial: read `/dev/rdiskN` (`kDRDeviceMediaBSDNameKey`, `DRCoreDevice.h`) or use `DKIOCCDREAD` (`IOCDMediaBSDClient.h`). Whether a user can open the node without root is **Unknown**: no Apple document found |
| RD-4 | Must | Yes: `burn_read_audio`, `burn_drive_extract_audio` ([libburn.h][lb-h]) | Partial: `IOCTL_CDROM_RAW_READ` in CDDA mode ([raw read][rawread]) | Partial: `DKIOCCDREAD` with `kCDSectorTypeCDDA` (`IOCDTypes.h`) |
| RD-7 | Must | Yes: libisofs loads an existing ISO 9660 tree ([libisofs README][li-readme]) | Yes: `FSI::ImportFileSystem` and `ImportSpecificFileSystem` ([FSI][fsi]) | Partial: no DiscRecording API. Read the mounted volume, or parse the tree with our own or a shared ISO reader |
| RD-3, RD-5, RD-6, RD-8 | Nice | Partial: C2 reporting through `burn_read_opts_set_c2errors` ([libburn.h][lb-h]); see §3.2 | Partial: C2 and subcode reads go through raw MMC (READ CD). Speed: `IOCTL_CDROM_SET_SPEED` ([CD-ROM IOCTLs][cdrom-ioctls]) | Partial: `kCDSectorAreaErrorFlags` (C2) and `kCDSectorAreaSubChannel` (`IOCDTypes.h`); `DKIOCCDSETSPEED` (`IOCDMediaBSDClient.h`) |

**Copying and verifying**

| ID | Pri | Linux | Windows | macOS |
| --- | --- | --- | --- | --- |
| CP-1 | Must | Composed from RD-1 and WR-2 | Partial: composed from our own reader and DF2Data or RawCD | Partial: composed from our own reader and `layoutForImageFile:` |
| VF-1 | Must | See §3.2 | Yes: compare through the OS mount. `VolumePathNames` gives the drive letter ([Rec2][rec2]) | Yes: compare through the OS mount. DiscRecording can also verify on its own with `kDRBurnVerifyDiscKey` (`DRCoreBurn.h`) |
| CP-2, VF-2 | Nice | See §3.2 | Partial: `IBurnVerification` ([What's new in IMAPI][imapi-new]) | Partial: `kDRVerificationTypeKey` per track (`DRCoreTrack.h`) |

**Filesystems.** IMAPI2FS and DiscRecording's content API each have their own gaps. Both writers also accept a finished image (an `IStream` on Windows, a `DRTrack` producer or an `.iso` on macOS), so one shared builder could replace them. See the next section.

| ID | Pri | Linux (libisofs) | Windows (IMAPI2FS) | macOS (DiscRecording content) |
| --- | --- | --- | --- | --- |
| FS-1 | Must | Yes, including level 3 ([libisofs README][li-readme]) | Partial: levels 1 and 2. Level 3 "is **not** supported by the Image Mastering API" ([Disc formats][imapi-formats]) | Partial: `kDRISOLevel` "should be 1 or 2" (`DRContentProperties.h`) |
| FS-3 | Must | Yes ([libisofs README][li-readme]) | Yes: `FsiFileSystemJoliet` ([FsiFileSystems][fsifs]). The long-name limit is not documented | Yes: `kDRJoliet`, up to 64 characters (`DRContentProperties.h`) |
| FS-4 | Must | Yes ([libisofs README][li-readme]) | No: only ISO 9660, Joliet and UDF ([FsiFileSystems][fsifs]) | Yes: `kDRISORockRidgeExtensions` (`DRContentProperties.h`) |
| FS-5 | Must | No: the README lists UDF only among unsupported foreign features ([libisofs README][li-readme]); see §3.2 | Yes: `FsiFileSystemUDF`, combinable with ISO and Joliet. Revisions are queried at run time ([FsiFileSystems][fsifs], [UDFRevisionsSupported][udfrev]) | Yes: `kDRUDF` with versions 1.02 and 1.50 (`DRContentProperties.h`). The 10.5 release notes add UDF 2.0 ([DR 10.5 release notes][dr-rn]), but the header defines no 2.0 constant |
| FS-6 | Must | No: no UDF | Unknown: no DVD-Video layout option among the FSI members ([FSI][fsi]) | No: no DVD-Video option in `DRContentProperties.h` |
| FS-7 | Must (label) | Yes; see §3.2 | Partial: `VolumeName` only. No publisher, preparer or abstract fields ([FSI][fsi]) | Yes: volume set, publisher, preparer, system and application IDs, and copyright, abstract and bibliographic files (`DRContentProperties.h`) |
| FS-10 | Must | Yes ([libisofs README][li-readme]) | Yes: `BootImageOptions` with `EmulationNone` ([FSI][fsi], [EmulationType][emutype]) | No: no El Torito property in the DiscRecording headers |
| FS-13 | Must | Yes: add-on sessions ([libisofs README][li-readme]) | Yes: `ImportFileSystem` and `SessionStartBlock` ([FSI][fsi]) | No: no import or sector-offset API in the content headers |
| FS-14 | Must | See §3.2 | Yes: `UsedBlocks` and `FreeMediaBlocks` ([FSI][fsi]) | Yes: `DRTrackEstimateLength` (`DRCoreTrack.h`) |
| FS-15 | Must | Yes: we add each file ourselves | Yes: we add each file ourselves ([FSI][fsi]) | Yes: `DRFile` objects are made from real paths and URLs (`DRContentFile.h`) |
| FS-16 | Must | Yes: multi-extent files up to about 8 TiB ([libisofs README][li-readme]) | Partial: only through UDF, which holds files up to 2 TB; ISO level 3 is not supported ([Disc formats][imapi-formats]) | Unknown: UDF 1.02/1.50 would allow it, but DiscRecording's limits are not documented |
| FS-2 | Nice | Yes ([libisofs README][li-readme]) | No: not among the file systems ([FsiFileSystems][fsifs]) | No |
| FS-8, FS-9 | Nice | See §3.2 | Partial: `UseRestrictedCharacterSet` ([FSI][fsi]) | Partial: level 1 character set and `kDRISO9660VersionNumber` (`DRContentProperties.h`) |
| FS-11, FS-12 | Nice | Yes, including EFI ([libisofs README][li-readme]) | Yes: floppy and hard-disk emulation ([EmulationType][emutype]), up to 32 boot entries ([IFileSystemImage2][fsi2]), and `PlatformEFI` ([PlatformId][platformid]) | No |

**Cross-cutting**

| ID | Pri | Linux | Windows | macOS |
| --- | --- | --- | --- | --- |
| X-1 | Must | Yes: GPLv2+ ([libburn README][lb-readme]) | Yes: system library ([GPLv3 §1][gpl3]) | Yes: system library ([GPLv3 §1][gpl3]) |
| X-2, X-3, X-4 | Must | Linux only | Windows only | macOS only, as a reduced set (see the gaps above) |
| X-5 | Must | See §3.2 | Probably yes, but not confirmed. SPTI needs no administrator rights, only read/write access to the device ([IOCTL_SCSI_PASS_THROUGH][spti]). Exclusive access needs "administrator privileges or permission to open the CD-ROM device in write access mode" ([Exclusive access mode][excl-mode]), and IMAPI2 uses both ([What's new in IMAPI][imapi-new]). No document found states the default device ACL for standard users | Unknown. No Apple document states a privilege requirement for DiscRecording or `ObtainExclusiveAccess`. Apple's authoring-device sample doesn't use root ([STUCAuthoringDeviceTool][stuc]). Sandboxed apps would need the `iokit-user-client-class` temporary exception ([sandbox exceptions][sandbox-temp]) |
| X-6 | Must | See §3.2 | Yes: phase ([write actions][writeaction]), plus buffer fill and LBA (`UsedSystemBuffer`, `LastWrittenLba`, [IWriteEngine2EventArgs][we2args]) | Partial: state, percent, speed and current track (`DRCoreStatus.h`). No buffer-fill key |
| X-7 | Must | See §3.2 | Yes: `CancelWrite`, `CancelAddTrack` ([DF2Data][idf2data], [TAO][tao]) | Yes: `DRBurnAbort` (`DRCoreBurn.h`) |
| X-8 | Must | See §3.2 | Partial: `E_IMAPI_*` HRESULTs from the writers. Sense data only through raw MMC ([SendCommandGetDataFromDevice][rec2ex-get]) | Yes: `kDRErrorStatusSenseKey` and `DRCopyLocalizedStringForAdditionalSense` (`DRCoreErrors.h`) |
| X-9 | Must | Yes: `stdio:` ([libburn.h][lb-h]) | No for writing; images only (see Facts) | No (see Facts) |
| X-10 | Must | See §3.2 | Yes: maintained as part of Windows, though not developed further | Partial: shipped, but frozen since 10.5 with no current docs |
| X-11, X-12 | Nice | See Facts | In-process, nothing to package | In-process, nothing to package |

#### How they'd sit behind one interface

A common interface would have these parts. Each platform implements every one of them.

- **DriveManager**: enumerate, hot-plug events, capabilities. On Linux this is `burn_drive_scan`, on Windows `IDiscMaster2` with `DDiscMaster2Events`, and on macOS `DRDeviceCopyDeviceArray` with notifications.
- **Media**: profile, status, capacity, tracks, NWA and CD-Text. On Windows and macOS part of this comes from OS ioctls (`IOCTL_CDROM_READ_TOC_EX`, `DKIOCCDREADTOC`), not from the burning API.
- **WriteJob**: a list of tracks (data stream, ISO, audio PCM, CUE) and options (speed, mode, simulate, BUP, leave open, eject), with progress and cancel.
- **EraseJob** and **FormatJob**.
- **Reader**: sectors, raw CDDA with C2, read speed. On Windows and macOS this is all our code: `IOCTL_CDROM_RAW_READ` or SPTI, and `DKIOCCDREAD`.
- **ImageBuilder**: the filesystem.

**Shared filesystem builder.** Both IMAPI2 and DiscRecording take an opaque data stream. IMAPI2 takes an `IStream` in `DF2Data::Write` ([DF2Data][idf2data]). DiscRecording takes a `DRTrack` producer (`DRTrack.h`) or an `.iso` file through `layoutForImageFile:` (`DRBurn_ContentSupport.h`). So one cross-platform image builder could serve all three writers, which would make the FS rows the same everywhere.

libisofs gives Rock Ridge, level 3, El Torito and EFI ([libisofs README][li-readme]). It builds on macOS (bottles exist for arm64 Sonoma through Golden Gate, [Homebrew libisofs][brew-libisofs]). Windows support is **Unknown**: it needs `iconv()` ([libisofs README][li-readme]) and there is no vcpkg port ([vcpkg ports][vcpkg]). libisofs has no UDF, so FS-5 and FS-6 would still need a UDF writer.

The alternative is to use IMAPI2FS and DiscRecording's content API natively. That gives three different feature sets: no Rock Ridge or level 3 on Windows, no El Torito or session import on macOS.

**Lowest common denominator if each native API is used as-is.** These work on all three platforms:

- Enumerate drives and detect hot-plug.
- Read the media profile, status and capacity.
- Write a data stream or ISO image.
- Write TAO and DAO audio.
- Leave the disc open for another session.
- Choose the speed and buffer underrun protection.
- Quick and full blanking of CD-RW and DVD-RW.
- Eject.
- Report percent progress and cancel.

These drop out on at least one platform:

| Feature | Missing on |
| --- | --- |
| Test write | Windows |
| Finalize without writing | Windows, which needs raw MMC; macOS |
| CD-Text, mixed-mode CD, BIN/CUE | Windows, which needs raw DAO-96 generation |
| Explicit DVD+RW and BD-RE formatting | Windows, which needs raw MMC; macOS, where it is Unknown |
| Overburn | Windows, macOS |
| Layer break | Windows |
| El Torito | macOS, if its native builder is used |
| Rock Ridge and ISO level 3 | Windows, if IMAPI2FS is used |
| Session import | macOS |
| Buffer-fill progress | macOS |
| Disc reading of any kind | Windows, macOS: no read API |

**Cost.** We would write and test three writers, three readers and three device layers, plus a raw CD image generator for Windows. That generator needs subcode P/Q, CD-Text R-W packs in the lead-in, and EDC/ECC for data sectors in mixed mode. Its scope is close to what libburn already does on Linux.

Each gap on Windows ends in "raw MMC through `IDiscRecorder2Ex`". Each read path on macOS ends in IOKit. That is most of candidate (e), our own MMC layer, built on top of two high-level APIs. CI coverage is uneven: only Linux has a virtual target, so the Windows and macOS writers can be checked only on real drives.

#### Risks and open questions

- **DiscRecording's future.** It still ships in macOS 27.2.1. But no API has been added since 10.5, its reference docs return 404 on the current site, and Apple's archive notes say the docs are "no longer being updated" ([DR 10.5 release notes][dr-rn]). Removal would come without a long deprecation period.
- **Exclusive SCSI access on macOS.** Apple documents the path. A third-party authoring app gets an `MMCDeviceInterface`, non-exclusive, on devices with `SCSITaskDeviceCategory = SCSITaskAuthoringDevice`. It then calls `GetSCSITaskDeviceInterface` and `ObtainExclusiveAccess`. The in-kernel driver "yields control" and the partition scheme is torn down ([SAM device guide][sam-guide], `SCSITaskLib.h`). `ObtainExclusiveAccess` returns `kIOReturnBusy` while media is mounted, so the app must unmount through Disk Arbitration first (`SCSITaskLib.h`, [SAM device guide][sam-guide]). `DRDeviceAcquireExclusiveAccess` does that unmount itself (`DRCoreDevice.h`). The interfaces are not deprecated in the 27.2 SDK, and Apple's current docs list them ([SCSITaskDeviceInterface][stdi-doc], [MMCDeviceInterface][mmcdi-doc]). **Not verified:** whether this works on Apple-silicon Macs with USB drives today, and whether it needs root. The guide is dated 2007-02-08 and the sample is from 2009. This needs the feasibility probe from the spec.
- **macOS sandbox.** IOKit user-client access from a sandboxed app needs a temporary-exception entitlement that App Review must approve ([sandbox exceptions][sandbox-temp]). Whether DiscRecording itself works in a sandbox is **Unknown**: no Apple document found. Shipping outside the Mac App Store avoids the question.
- **Raw device reads on macOS.** The device-node permissions for optical media are **Unknown**. Internal disks here are `root:operator 0640` (checked locally), and no optical drive was available to test.
- **Windows privileges.** The docs say SPTI needs read/write access, not administrator rights ([IOCTL_SCSI_PASS_THROUGH][spti]). The default ACL on CD-ROM device objects for standard users was not found in Microsoft's docs. Probe this on a standard account.
- **IMAPI2 raw CD.** `IDiscFormat2RawCD` writes only to blank CD-R/RW, starting at MSF 95:00:00 ([RawCD WriteMedia][rawcd-write]). `IRawCDImageCreator` takes audio only and needs tracks of at least 4 seconds ([AddTrack][rawcreator-addtrack]). CD-Text, mixed mode and BIN/CUE therefore rest on our own lead-in and subcode generator. It needs real hardware to test.
- **IMAPI2 hidden choices.** IMAPI picks the data write mode and formats media "when required" ([write actions][writeaction]). That fights with WR-15 and ER-3, and probably needs raw MMC around it.
- **Test write on Windows (WR-13, Must).** No supported API. The `IWriteEngine2` and mode-page route is unverified. If it fails, WR-13 is lost on Windows.
- **libisofs on Windows.** If libisofs can't be built on Windows, FS-4, FS-16 (ISO) and FS-1 level 3 are lost there, or we keep two filesystem builders.
- **UDF everywhere.** libisofs has no UDF ([libisofs README][li-readme]). FS-5 and FS-6 on Linux need another builder no matter which native APIs are used elsewhere.
- **Unverified:** IMAPI2 multisession on CD as Mode 2 XA; the IMAPI2FS Joliet long-name limit; DiscRecording's `.toc` dialect, large-file handling, and erase behavior on DVD+RW and BD-RE.

#### Sources

macOS SDK files are cited by name because Apple no longer hosts the DiscRecording reference. They are in the macOS 27.2 SDK (`xcrun --show-sdk-path`): DiscRecording headers in `System/Library/Frameworks/DiscRecording.framework/Headers/`, `DiscRecording.tbd` in `DiscRecording.framework/Versions/A/`, and the IOKit headers in `IOKit.framework/Headers/scsi/` and `IOKit.framework/Headers/storage/`.

Microsoft:

- [Image Mastering API portal][imapi-portal]
- [About IMAPI][imapi-about]
- [What's new in IMAPI][imapi-new]
- [IMAPI disc formats][imapi-formats]
- [Deprecated features in the Windows client][win-deprecated]
- IMAPI2 interfaces: [IDiscFormat2Data][idf2data], [IDiscFormat2TrackAtOnce][tao], [IDiscFormat2RawCD][rawcd], [IDiscFormat2RawCD::WriteMedia][rawcd-write], [IMAPI_FORMAT2_RAW_CD_DATA_SECTOR_TYPE][rawsectortype], [IRawCDImageCreator][rawcreator], [IRawCDImageCreator::AddTrack][rawcreator-addtrack], [IRawCDImageTrackInfo][rawtrackinfo], [IDiscFormat2Erase][erase], [IDiscFormat2Erase::EraseMedia][erasemedia], [IMAPI_FORMAT2_DATA_WRITE_ACTION][writeaction], [IWriteEngine2][we2], [IWriteEngine2EventArgs][we2args], [IDiscRecorder2][rec2], [IDiscRecorder2::AcquireExclusiveAccess][rec2-acq], [IDiscRecorder2Ex][rec2ex], [IDiscRecorder2Ex::SendCommandGetDataFromDevice][rec2ex-get], [IMAPI_MEDIA_PHYSICAL_TYPE][mediatype], [DDiscMaster2Events][dm2events]
- IMAPI2FS: [IFileSystemImage][fsi], [IFileSystemImage2][fsi2], [FsiFileSystems][fsifs], [PlatformId][platformid], [EmulationType][emutype], [get_UDFRevisionsSupported][udfrev]
- Windows drivers: [IOCTL_SCSI_PASS_THROUGH][spti], [CD-ROM I/O control codes][cdrom-ioctls], [IOCTL_CDROM_READ_TOC_EX][toc-ex], [CDROM_READ_TOC_EX][toc-ex-struct], [IOCTL_CDROM_RAW_READ][rawread], [IOCTL_CDROM_EXCLUSIVE_ACCESS][excl-ioctl], [CD-ROM exclusive access mode][excl-mode]

Apple:

- [Accessing SCSI Architecture Model Devices][sam-guide] (archive, 2007)
- [STUCAuthoringDeviceTool sample][stuc]
- [Disc Recording release notes for 10.5][dr-rn]
- [DataBurn sample][dr-databurn]
- [SCSITaskDeviceInterface][stdi-doc]
- [MMCDeviceInterface][mmcdi-doc]
- [App Sandbox temporary exception entitlements][sandbox-temp]
- `developer.apple.com/documentation/discrecording`, which returned HTTP 404 on 2026-12-11
- SDK headers, macOS 27.2 SDK (`/Library/Developer/CommandLineTools/SDKs/MacOSX27.2.sdk`):
  - DiscRecording: `DRCoreDevice.h`, `DRCoreBurn.h`, `DRBurn_ContentSupport.h`, `DRCoreTrack.h`, `DRTrack.h`, `DRCoreErase.h`, `DRCoreStatus.h`, `DRCoreErrors.h`, `DRCoreCDText.h`, `DRContentProperties.h`, `DRContentFile.h`, `DiscRecording.tbd`
  - IOKit: `SCSITaskLib.h`, `IOCDMediaBSDClient.h`, `IOCDTypes.h`
- Checked locally on macOS 27.2.1 (build 26B131): `hdiutil makehybrid -help`, `hdiutil burn -help`, `drutil list`, `ls -l /dev/disk*`, and the presence of `DiscRecording.framework`

libburnia and packaging:

- [libburn README][lb-readme]
- [libburn.h][lb-h]
- [libisofs README][li-readme]
- [Homebrew libisofs][brew-libisofs]
- [vcpkg port list][vcpkg] (`output.json`, checked 2026-12-11)

Licensing:

- [GNU GPLv3][gpl3]

[gpl3]: https://www.gnu.org/licenses/gpl-3.0.html
[lb-readme]: https://dev.lovelyhq.com/libburnia/libburn/raw/branch/master/README
[lb-h]: https://dev.lovelyhq.com/libburnia/libburn/raw/branch/master/libburn/libburn.h
[li-readme]: https://dev.lovelyhq.com/libburnia/libisofs/raw/branch/master/README
[brew-libisofs]: https://formulae.brew.sh/formula/libisofs
[vcpkg]: https://vcpkg.io/output.json
[imapi-portal]: https://learn.microsoft.com/en-us/windows/win32/imapi/portal
[imapi-about]: https://learn.microsoft.com/en-us/windows/win32/imapi/about-imapi
[imapi-new]: https://learn.microsoft.com/en-us/windows/win32/imapi/what-s-new
[imapi-formats]: https://learn.microsoft.com/en-us/windows/win32/imapi/disc-formats
[win-deprecated]: https://learn.microsoft.com/en-us/windows/whats-new/deprecated-features
[idf2data]: https://learn.microsoft.com/en-us/windows/win32/api/imapi2/nn-imapi2-idiscformat2data
[tao]: https://learn.microsoft.com/en-us/windows/win32/api/imapi2/nn-imapi2-idiscformat2trackatonce
[rawcd]: https://learn.microsoft.com/en-us/windows/win32/api/imapi2/nn-imapi2-idiscformat2rawcd
[rawcd-write]: https://learn.microsoft.com/en-us/windows/win32/api/imapi2/nf-imapi2-idiscformat2rawcd-writemedia
[rawsectortype]: https://learn.microsoft.com/en-us/windows/win32/api/imapi2/ne-imapi2-imapi_format2_raw_cd_data_sector_type
[rawcreator]: https://learn.microsoft.com/en-us/windows/win32/api/imapi2/nn-imapi2-irawcdimagecreator
[rawcreator-addtrack]: https://learn.microsoft.com/en-us/windows/win32/api/imapi2/nf-imapi2-irawcdimagecreator-addtrack
[rawtrackinfo]: https://learn.microsoft.com/en-us/windows/win32/api/imapi2/nn-imapi2-irawcdimagetrackinfo
[erase]: https://learn.microsoft.com/en-us/windows/win32/api/imapi2/nn-imapi2-idiscformat2erase
[erasemedia]: https://learn.microsoft.com/en-us/windows/win32/api/imapi2/nf-imapi2-idiscformat2erase-erasemedia
[writeaction]: https://learn.microsoft.com/en-us/windows/win32/api/imapi2/ne-imapi2-imapi_format2_data_write_action
[we2]: https://learn.microsoft.com/en-us/windows/win32/api/imapi2/nn-imapi2-iwriteengine2
[we2args]: https://learn.microsoft.com/en-us/windows/win32/api/imapi2/nn-imapi2-iwriteengine2eventargs
[rec2]: https://learn.microsoft.com/en-us/windows/win32/api/imapi2/nn-imapi2-idiscrecorder2
[rec2-acq]: https://learn.microsoft.com/en-us/windows/win32/api/imapi2/nf-imapi2-idiscrecorder2-acquireexclusiveaccess
[rec2ex]: https://learn.microsoft.com/en-us/windows/win32/api/imapi2/nn-imapi2-idiscrecorder2ex
[rec2ex-get]: https://learn.microsoft.com/en-us/windows/win32/api/imapi2/nf-imapi2-idiscrecorder2ex-sendcommandgetdatafromdevice
[mediatype]: https://learn.microsoft.com/en-us/windows/win32/api/imapi2/ne-imapi2-imapi_media_physical_type
[dm2events]: https://learn.microsoft.com/en-us/windows/win32/api/imapi2/nn-imapi2-ddiscmaster2events
[fsi]: https://learn.microsoft.com/en-us/windows/win32/api/imapi2fs/nn-imapi2fs-ifilesystemimage
[fsi2]: https://learn.microsoft.com/en-us/windows/win32/api/imapi2fs/nn-imapi2fs-ifilesystemimage2
[fsifs]: https://learn.microsoft.com/en-us/windows/win32/api/imapi2fs/ne-imapi2fs-fsifilesystems
[platformid]: https://learn.microsoft.com/en-us/windows/win32/api/imapi2fs/ne-imapi2fs-platformid
[emutype]: https://learn.microsoft.com/en-us/windows/win32/api/imapi2fs/ne-imapi2fs-emulationtype
[udfrev]: https://learn.microsoft.com/en-us/windows/win32/api/imapi2fs/nf-imapi2fs-ifilesystemimage-get_udfrevisionssupported
[spti]: https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ntddscsi/ni-ntddscsi-ioctl_scsi_pass_through
[cdrom-ioctls]: https://learn.microsoft.com/en-us/windows-hardware/drivers/storage/cd-rom-io-control-codes
[toc-ex]: https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ntddcdrm/ni-ntddcdrm-ioctl_cdrom_read_toc_ex
[toc-ex-struct]: https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ntddcdrm/ns-ntddcdrm-_cdrom_read_toc_ex
[rawread]: https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ntddcdrm/ni-ntddcdrm-ioctl_cdrom_raw_read
[excl-ioctl]: https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ntddcdrm/ni-ntddcdrm-ioctl_cdrom_exclusive_access
[excl-mode]: https://learn.microsoft.com/en-us/previous-versions/windows/drivers/storage/cd-rom-exclusive-access-mode
[sam-guide]: https://developer.apple.com/library/archive/documentation/DeviceDrivers/Conceptual/WorkingWithSAM/WWS_SAMDevInt/WWS_SAM_DevInt.html
[stuc]: https://developer.apple.com/library/archive/samplecode/STUCAuthoringDeviceTool/Listings/STUCAuthoringDeviceTool_c.html
[dr-rn]: https://developer.apple.com/library/archive/releasenotes/MusicAudio/RN-DiscRecording/index.html
[dr-databurn]: https://developer.apple.com/library/archive/samplecode/DataBurn/Introduction/Intro.html
[stdi-doc]: https://developer.apple.com/documentation/iokit/scsitaskdeviceinterface
[mmcdi-doc]: https://developer.apple.com/documentation/iokit/mmcdeviceinterface
[sandbox-temp]: https://developer.apple.com/library/archive/documentation/Miscellaneous/Reference/EntitlementKeyReference/Chapters/AppSandboxTemporaryExceptionEntitlements.html

### 3.4 CLI tools

Candidate: Burnish runs existing command-line tools as child processes, as InfraRecorder did. The tools: cdrtools from schilytools (`cdrecord`, `readcd`, `cdda2wav`, `mkisofs`), `cdrdao`, and the libburnia tools (`xorriso`, with its sibling `cdrskin` for audio). cdrkit and dvd+rw-tools are covered briefly because distributions still ship them.

#### Summary

No single tool covers the matrix, but three together nearly do. xorriso covers data discs on CD, DVD and BD, it has a documented front-end protocol, and it can be tested without a drive. cdrdao covers audio and mixed-mode CDs, with CD-Text, ISRC and per-track pregaps. Only mkisofs and genisoimage make UDF and DVD-Video images. The weak points are the platforms and the people. libburn, the drive layer under xorriso and cdrskin, drives burners only on Linux, FreeBSD, Solaris and NetBSD, so it can't burn on Windows or macOS. schilytools has made no release since March 2024. libburnia is maintained by one developer. On Linux the approach is workable, and xorriso is the strongest single piece. On Windows and macOS only cdrdao (CD only) and an unmaintained cdrtools build remain, so this candidate can't be the whole back end on those platforms.

#### Facts

| Field | cdrtools / schilytools | cdrdao | xorriso (libburnia; also cdrskin) | cdrkit (wodim, genisoimage, icedax) | dvd+rw-tools (growisofs) |
| --- | --- | --- | --- | --- | --- |
| License | Each directory has its own license. `cdrecord`, `readcd`, `cdda2wav`, `libscg` and `libschily` are CDDL. `mkisofs` is GPL ([COPYING][schily-copying]). | GPLv2 or later ([dao/main.cc header][cdrdao-lic]). | GNU xorriso as a whole is GPLv3 or later ([home page][xorriso-home]). The libburn, libisofs and libisoburn libraries are GPLv2 or later ([libisoburn README][libisoburn-readme], [libisofs README][libisofs-readme]). Building against libreadline-6 makes libisoburn GPLv3 or later ([libisoburn README][libisoburn-readme]). | GPL fork of cdrtools 2.01.01a08, from before the CDDL change ([FORK][cdrkit-fork]). | GPLv2 ([LICENSE][deb-dvdrw-lic]). |
| GPLv3: invoking | Allowed. The FSF says that pipes, sockets and command-line arguments are "normally" used between separate programs, unless the data exchanged is "intimate" ([GPL FAQ][fsf-aggregate]). Exchanging command lines and console text fits the normal case. | Allowed, and the license is compatible anyway. | Allowed, and the license is compatible anyway. | Allowed. | Allowed. |
| GPLv3: bundling | Allowed as an aggregate of separate works ([GPLv3 §5][gpl3-s5], [GPL FAQ][fsf-aggregate]). Linking is not allowed: the FSF says CDDL and GPL modules "cannot legally be linked together" ([license list][fsf-cddl]). CDDL §3.1 requires us to offer the source of any CDDL binary we ship ([CDDL.Schily.txt][schily-cddl]). Debian's view is that the CDDL is incompatible with the GPL ([FORK][cdrkit-fork]), and Debian has shipped no cdrtools since sarge (2005) ([sources.debian.org][deb-cdrtools]). | Allowed, with GPL source offer. | Allowed, with GPL source offer. Linking the libraries is also allowed (see "CLI vs library"). | Allowed. | Allowed. |
| Platforms (drive access) | Linux and most Unixes. macOS through IOKit, with exclusive access requested ([scsi-mac-iokit.c][libscg-mac]). Windows through ASPI or SPTI ([scsi-wnt.c][libscg-wnt]), built with Cygwin or MinGW ([README.win32][schily-win32], [README.mingw32][schily-mingw]). | Linux, the BSDs, macOS and Windows. Since 1.2.5 it uses only native interfaces, and `scanbus` works on Mac, Windows and Linux ([README][cdrdao-readme]). 1.2.6 added native Windows support ([ChangeLog][cdrdao-cl]). On macOS it takes exclusive access and asks the user to `diskutil unmountDisk` a mounted disc ([ScsiIf-osx.cc][cdrdao-osx]). Windows uses `IOCTL_SCSI_PASS_THROUGH_DIRECT` ([ScsiIf-nt.cc][cdrdao-nt]). **CD only**: its man page says it "reads and writes CDs" ([man][cdrdao-man]). | Drives work only on GNU/Linux, FreeBSD, Solaris and NetBSD. "On other X/Open compliant systems there will only be pseudo drives" ([libburn README][libburn-readme], [home page][xorriso-home]). The OS adapters in the source are Linux, FreeBSD, NetBSD, Solaris, libcdio and dummy ([libburn source][libburn-src]). There is an optional libcdio transport ([libburn README][libburn-readme]); its source mentions Cygwin once ([sg-libcdio.c][libburn-cdio]). Whether that drives a burner on Windows or macOS is **Unknown**: no documentation claims it. | Linux. Cygwin ships `wodim` ([Cygwin][cyg-wodim]). | Linux (Debian [tracker][deb-dvdrw]). Homebrew has a formula ([Homebrew][brew-dvdrw]). Whether it works on macOS was not verified. |
| Maintenance | After Schilling's death the code lives at [codeberg.org/schilytools][schily-repo]. Recent commits on master are by Robert Clausecker ([commits][schily-master]). Last release: **2024-03-21**, the last commit on master ([releases][schily-rel]). A staging branch had commits on 2026-04-05 ([staging][schily-staging]). Bug reports kept coming through 2026 ([issues][schily-issues]). Homebrew and Arch ship Schilling's older SourceForge alpha 3.02a09, not schilytools ([Homebrew][brew-cdrtools], [Arch][arch-cdrtools]). | Active. 1.2.6 was released on 2025-12-05 ([release][cdrdao-rel]). Commits continued into December 2026, mostly by Denis Leroy, with about ten other contributors since 2024 ([commits][cdrdao-commits]). A GTK 4 port and a version bump to 1.3.0 landed in November 2026 ([commits][cdrdao-commits]). | Active, with one developer. GNU xorriso 1.5.8.pl02 was released on 22 May 2026, and 1.5.9 is in development ([home page][xorriso-home]). libburn had commits on 2026-12-08 ([commits][libburn-commits]). The last 50 commits in each libburnia repo are all by Thomas Schmitt ([libburn][libburn-commits], [libisoburn][libisoburn-commits]). | Upstream is dead. The last upstream release, 1.1.11, was packaged by Debian on 2010-10-17 ([changelog][deb-cdrkit-cl]). The Debian package is orphaned and maintained by the QA Group, with an intent-to-adopt bug open ([tracker][deb-cdrkit]). Fedora Rawhide still builds genisoimage 1.1.11 ([Fedora][fedora-genisoimage]). | Upstream is dead. Debian packaged 7.1 in April 2008 ([changelog][deb-dvdrw-cl]). Its last upload was in 2018 ([tracker][deb-dvdrw]). The upstream site (fy.chalmers.se) returned 404 when checked. |
| Matrix coverage | Widest: CD, DVD and BD writing, every write mode, CD-Text, ISRC and MCN, clone mode, blanking, ripping, C2 scans, UDF and DVD-Video images (see Coverage). | Audio, mixed-mode and raw CDs, TOC and CUE files, CD-Text, ISRC and MCN, pregaps, paranoia ripping, CD copy. Nothing for DVD or BD. | Data discs on all CD, DVD and BD media, multisession, blank and format, Rock Ridge, Joliet, ISO 9660:1999, El Torito with EFI, reading discs without mounting them, verify. **No audio** and **no UDF** ([home page][xorriso-home]). cdrskin adds audio, CD-Text, ISRC, MCN and CUE ([cdrskin(1)][cdrskin-man]). | Like cdrtools 2.01.01a08 from 2006 ([FORK][cdrkit-fork]). | DVD and BD writing only. |
| Machine-readable mode | **None for front ends.** The output is human text. `cdda2wav -g` makes "simple line formatting ... needed to support gui frontends" ([cdda2wav(1)][cdda2wav-man]). `mkisofs -gui` only "makes the output more verbose" ([mkisofs(8)][mkisofs-man]). InfraRecorder matched 136 English strings to parse it ([cdrtools_parse_strings.hh][ir-parse]). | **Partly.** An undocumented `--remote <fd>` option writes binary `ProgressMsg` structs to a file descriptor: status, track, progress per mille, buffer fill and drive buffer fill ([cdrdao.cc][cdrdao-opts], [remote.h][cdrdao-remote]). gcdmaster uses it. Errors are still text. | **Yes, documented for front ends.** `-pkt_output on` tags each line `R:` (result), `I:` (info or error) or `M:` (mark). `-mark` synchronises requests and replies. `-msg_op` gives parse and "message sieve" operations, with named fields such as `Media status :`, `Media nwa    :` and `Drive type   :` (vendor, product, revision). `-launch_frontend` connects the pipes, and `-named_pipe_loop` is another option ([xorriso(1)][xorriso-man], [xorriso.h][xorriso-h]). The project ships a C pipe example ([frontend_pipes_xorriso.c][frontend-pipes]) and a Tcl/Tk front end ([frontend/][frontend-dir]). No explicit promise of output stability was found. | None (inherited from cdrtools). | **Unknown.** The manual was not reviewed for this. |
| Testing without hardware | Partial. `mkisofs` writes to files. `cdrecord` has `cdr_simul`, `dvd_simul` and `bd_simul` drivers for "timing tests" ([cdrecord(1)][cdrecord-man]); whether they need a real device is **Unknown**. `-dummy` needs a real drive. | Partial. `show-toc`, `toc-size` and `read-test` check TOC files and audio sources without writing ([man][cdrdao-man]). `simulate` needs a drive. | Yes, for data. `stdio:` pseudo-drives use files: a regular file acts as overwritable media with full multisession, a pipe acts as blank DVD-R ([xorriso(1)][xorriso-man], [cdrskin(1)][cdrskin-man]). cdrskin `--stdio_emul_outmost` allows audio runs to a file "mainly for testing", but it records no track layout ([cdrskin(1)][cdrskin-man]). | As cdrtools. | **Unknown.** |
| Packaging | Linux: Debian and Ubuntu don't ship it ([sources.debian.org][deb-cdrtools]). Arch ships 3.02a09 ([Arch][arch-cdrtools]). Windows: schilytools publishes only a source tarball ([releases][schily-rel]), so we would build with Cygwin or MinGW and ship `cygwin1.dll` ([README.win32][schily-win32]). macOS: Homebrew has 3.02a09 ([Homebrew][brew-cdrtools]). Not in vcpkg ([vcpkg ports][vcpkg-ports]). | Linux: Debian forky and sid have 1.2.6, trixie has 1.2.5 ([sources.debian.org][deb-cdrdao]). macOS: Homebrew has 1.2.6 ([Homebrew][brew-cdrdao]). Windows: the 1.2.6 release has a `cdrdao126.zip` asset (7 MB); its contents were not checked ([release][cdrdao-rel]). CI builds only on Ubuntu ([build.yml][cdrdao-ci]). Not in vcpkg. | Linux: Debian forky and sid have 1.5.8.pl02, trixie has 1.5.6 ([sources.debian.org][deb-libisoburn]). macOS: Homebrew has 1.5.8.pl02, but it can't drive burners there ([Homebrew][brew-xorriso]). Windows: MSYS2 packages xorriso in its `msys` (Cygwin-runtime) repo ([MSYS2][msys2-xorriso]), but it can't drive burners there either. Not in vcpkg. | Debian, Fedora and Cygwin ([tracker][deb-cdrkit], [Fedora][fedora-genisoimage], [Cygwin][cyg-wodim]). | Debian ([tracker][deb-dvdrw]) and Homebrew ([Homebrew][brew-dvdrw]). |

#### Coverage

Values: Yes, Partial, No, Unknown. "cdrtools" means schilytools `cdrecord`, `readcd`, `cdda2wav` and `mkisofs` (genisoimage and wodim from cdrkit match them for the rows that predate 2006). "libburnia" means xorriso, plus cdrskin where noted. The "Combined" column is the best result from any tool in the set. The Must rows are in bold.

| ID | cdrtools | cdrdao | libburnia | Combined | Note |
| --- | --- | --- | --- | --- | --- |
| **DRV-1** | Yes | Yes | Yes | Yes | `cdrecord -scanbus` prints inquiry strings ([cdrecord(1)][cdrecord-man]). `cdrdao scanbus` ([README][cdrdao-readme]). xorriso `-devices` lists only drives the user can open read-write and that no other process holds. Its `Drive type` field gives vendor, product and revision ([xorriso(1)][xorriso-man], [xorriso.h][xorriso-h]). |
| **DRV-2** | Yes | Yes | Yes | Yes | Each run scans again, so rescanning means running the command again. |
| **DRV-3** | Yes | Unknown | Partial | Yes | `cdrecord -prcap` prints mode page 2A ([cdrecord(1)][cdrecord-man]). xorriso `-list_profiles` lists the media types a drive supports, but doesn't split them into read and write ([xorriso(1)][xorriso-man]). |
| **DRV-4** | Partial | No | Partial | Partial | No tool has a documented query that lists the supported write modes. A front end would have to infer them from the capability and feature output (`-prcap`, cdrskin `--list_features` ([cdrskin(1)][cdrskin-man])). xorriso offers only `auto`, `tao` and `sao/dao` ([xorriso(1)][xorriso-man]). |
| **DRV-5** | Partial | Unknown | Yes | Yes | xorriso `-list_speeds` gives the write speeds for the loaded media, plus best guesses `Write speed L/H` ([xorriso(1)][xorriso-man]). |
| DRV-6, DRV-7 | Yes | Unknown | Partial | Yes | `-prcap` (buffer size, speeds, mode page 2A flags) ([cdrecord(1)][cdrecord-man]). cdrskin `--list_features` ([cdrskin(1)][cdrskin-man]). |
| **DRV-8** | Yes | Partial | Yes | Yes | `cdrecord -eject` and `-load` ([cdrecord(1)][cdrecord-man]). xorriso `-eject` ([xorriso(1)][xorriso-man]). cdrskin `-load` ([cdrskin(1)][cdrskin-man]). cdrdao has only `--eject` after a run ([man][cdrdao-man]). |
| **DRV-9** | Partial | Partial | Unknown | Partial | `cdrecord -lock` locks the tray and exits ([cdrecord(1)][cdrecord-man]). The man pages don't say whether any tool locks the tray *during* a burn. cdrdao's `unlock` command suggests that it does ([man][cdrdao-man]). |
| **DRV-10** | Partial | Partial | Partial | Partial | None of the tools sends events. We would poll `cdrecord -minfo`, `xorriso -toc_of out:short` or similar ([xorriso(1)][xorriso-man]). Each poll starts a process and acquires the drive. |
| **MED-1, MED-2, MED-3** | Yes | Partial | Yes | Yes | `cdrecord -minfo` ([cdrecord(1)][cdrecord-man]). xorriso `-toc` gives `Media current`, `Media status` and sessions; `-tell_media_space` gives free space ([xorriso(1)][xorriso-man], [xorriso.h][xorriso-h]). cdrdao `disk-info` covers CD only ([man][cdrdao-man]). |
| **MED-4** | Yes | Yes | Yes | Yes | `cdrecord -toc` ([cdrecord(1)][cdrecord-man]). `cdrdao read-toc` includes pregaps and indexes ([README][cdrdao-readme]). xorriso `-toc` lists sessions ([xorriso(1)][xorriso-man]). |
| **MED-5** | Yes | Yes | Yes | Yes | `cdrecord -msinfo` ([cdrecord(1)][cdrecord-man]). `cdrdao msinfo` "meant for processing by scripts" ([man][cdrdao-man]). xorriso `Media nwa` ([xorriso.h][xorriso-h]). |
| MED-6, MED-7 | Unknown | No | Unknown | Unknown | Not found in the man pages reviewed. dvd+rw-tools' `dvd+rw-mediainfo` may cover MED-6, but its documentation wasn't reachable. |
| MED-8 | Yes | Yes | Yes | Yes | `cdda2wav` writes `.cdtext` files ([cdda2wav(1)][cdda2wav-man]). cdrdao `read-toc` and its `cdtext` command ([README][cdrdao-readme], [ChangeLog][cdrdao-cl]). cdrskin `cdtext_to_textfile=` ([cdrskin(1)][cdrskin-man]). |
| **WR-1, WR-2** | Yes | Partial | Yes | Yes | `cdrecord` reads stdin, with `tsize=` for SAO, and writes CD, DVD and BD ([cdrecord(1)][cdrecord-man]). `cdrecord -multi` on DVD supports only DVD-R and DVD-RW. xorriso writes straight from its own image builder to CD, DVD±R/RW, DVD-RAM, BD-R and BD-RE ([home page][xorriso-home]). cdrdao is CD only. |
| **WR-3** | Yes | Yes | Partial | Yes | `cdrecord cuefile=` ([cdrecord(1)][cdrecord-man]). cdrdao accepts CUE files ([man][cdrdao-man]). cdrskin `cuefile=` takes AUDIO or MODE1/2048 tracks, which "may not be mixed" ([cdrskin(1)][cdrskin-man]). |
| WR-4 | Yes | Yes | No | Yes | `cdrecord -clone -raw96r` ([cdrecord(1)][cdrecord-man]). cdrdao's `generic-mmc-raw` driver ([README][cdrdao-readme]). cdrskin has only TAO and SAO ([cdrskin(1)][cdrskin-man]). |
| **WR-5, WR-6** | Yes | Partial | Yes (cdrskin) | Yes | `cdrecord -sao`/`-tao -audio`, `pregap=` ([cdrecord(1)][cdrecord-man]). cdrdao writes DAO only ([man][cdrdao-man]). cdrskin writes audio in TAO and SAO; xorriso writes no audio ([cdrskin(1)][cdrskin-man], [home page][xorriso-home]). |
| WR-7 | Yes | Yes | Yes (cdrskin) | Yes | cdrdao TOC files set any pregap length ([README][cdrdao-readme]). `cdrecord pregap=` and CUE `PREGAP` ([cdrecord(1)][cdrecord-man]). cdrskin `sao_pregap=` ([cdrskin(1)][cdrskin-man]). |
| **WR-8** | Yes | Yes | Yes (cdrskin) | Yes | `cdrecord -text`, `textfile=` and `.inf` files ([cdrecord(1)][cdrecord-man]). cdrdao TOC files, with UTF-8 conversion ([README][cdrdao-readme]). cdrskin `textfile=` and `input_sheet_v07t=` ([cdrskin(1)][cdrskin-man]). |
| WR-9 | Yes | Yes | Yes (cdrskin) | Yes | `isrc=` and `mcn=` in `cdrecord` and cdrskin; `ISRC` and `CATALOG` in TOC and CUE files ([cdrecord(1)][cdrecord-man], [cdrskin(1)][cdrskin-man], [README][cdrdao-readme]). |
| **WR-10** | Yes | Yes | Unknown | Yes | One `cdrecord` run with `-data` then `-audio` tracks, as InfraRecorder did ([cdrecord(1)][cdrecord-man]). cdrdao TOC files mix data and audio tracks ([README][cdrdao-readme]). cdrskin's docs don't say whether data and audio can share a session. |
| **WR-11** | Yes | Partial | Partial | Yes | `cdrecord -multi` defaults to CD-ROM XA mode 2 form 1, with `mkisofs -C/-M` ([cdrecord(1)][cdrecord-man], [mkisofs(8)][mkisofs-man]). xorriso does multisession natively on CD, DVD and BD, and emulates it on overwritable media ([home page][xorriso-home]). xorriso doesn't write XA: libburn strips XA headers and writes `-data` ([cdrskin(1)][cdrskin-man]). Whether that matters for the "Mode 2 XA on CD" note is an open question. |
| **WR-12** | Yes | Unknown | Partial | Yes | `cdrecord -fix` ([cdrecord(1)][cdrecord-man]). xorriso `-close_damaged force` "attempts the close operation even with media which appear undamaged", but it is meant for damaged media ([xorriso(1)][xorriso-man]). |
| **WR-13, WR-14, WR-15** | Yes | Yes | Yes | Yes | `-dummy`, `speed=`, write mode flags ([cdrecord(1)][cdrecord-man]). cdrdao `simulate` and `--speed` ([man][cdrdao-man]). xorriso `-dummy`, `-speed`, `-write_type` ([xorriso(1)][xorriso-man]). |
| **WR-16**, WR-17 | Yes | Yes | Partial | Yes | cdrecord turns BURN-Free off by default; `driveropts=burnfree` turns it on ([cdrecord(1)][cdrecord-man]). cdrdao uses BURN-Proof unless driver option `0x40` is set ([README][cdrdao-readme]). cdrskin `driveropts=noburnfree` turns it off ([cdrskin(1)][cdrskin-man]). xorriso has no documented switch. |
| WR-18 | Yes | Yes | Partial | Yes | `-overburn` and `--overburn`. cdrskin allows overburning under `-force` ([cdrskin(1)][cdrskin-man]). |
| WR-19, **WR-20** | Yes | Yes | Yes | Yes | Copies are made by running the command again; ejecting by the flags under DRV-8. |
| WR-21 | Yes | No | Unknown | Yes | `driveropts=layerbreak=` ([cdrecord(1)][cdrecord-man]). |
| **ER-1** | Partial | Partial | Yes | Yes | `cdrecord blank=all/fast`; the man page mentions only CD-RW ([cdrecord(1)][cdrecord-man]). `cdrdao blank` erases CD-RW only ([man][cdrdao-man]). xorriso `-blank fast/all` erases CD-RW and DVD-RW ([xorriso(1)][xorriso-man]). |
| ER-2 | Yes | No | No | Yes | `blank=session` and `blank=unclose` ([cdrecord(1)][cdrecord-man]). |
| **ER-3**, ER-4 | Partial | No | Yes | Yes | `cdrecord -format` supports DVD+RW and BD-RE only ([cdrecord(1)][cdrecord-man]). xorriso `-format full/fast/by_size_` formats DVD-RW, DVD+RW, DVD-RAM, BD-RE and BD-R ([xorriso(1)][xorriso-man]). |
| ER-5 | Partial | Partial | Partial | Partial | `-force` ([cdrecord(1)][cdrecord-man]), xorriso `force:` ([xorriso(1)][xorriso-man]), cdrdao `--speed` for blanking ([man][cdrdao-man]). xorriso `-dummy` skips blanking instead of simulating it. |
| **ER-6** | Unknown | Yes | Yes | Yes | cdrdao's remote protocol has a blanking status, `PGSMSG_BLK` ([remote.h][cdrdao-remote]). xorriso reports progress with `-use_immed_bit`, but warns that some drives' percentages are "quite unrealistic" ([xorriso(1)][xorriso-man]). |
| **RD-1, RD-2** | Yes | Partial | Yes | Yes | `readcd f=` with `-noerror`, `retries=` ([readcd(1)][readcd-man]). xorriso `-check_media ... data_to=` copies readable blocks and tracks bad ones ([xorriso(1)][xorriso-man]). |
| RD-3 | Yes | Yes | No | Yes | `readcd -clone` ([readcd(1)][readcd-man]). `cdrdao read-cd --read-raw --read-subchan` ([man][cdrdao-man]). |
| **RD-4**, RD-5 | Yes | Yes | Partial | Yes | `cdda2wav` with `-paranoia` and `-paraopts=` ([cdda2wav(1)][cdda2wav-man]). cdrdao reads with paranoia ([README][cdrdao-readme]). cdrskin `extract_audio_to=` has no paranoia ([cdrskin(1)][cdrskin-man]). |
| RD-6 | Yes | No | No | Yes | `readcd -c2scan` ([readcd(1)][readcd-man]). |
| **RD-7** | Partial | No | Yes | Yes | xorriso loads the session's ISO tree from the drive, with no mount, and lists or extracts it (`-indev`, `-find`, `-extract`) ([xorriso(1)][xorriso-man]). schilytools has `isoinfo`, but it wasn't reviewed. |
| RD-8 | Yes | Yes | Yes | Yes | `readcd speed=`, `cdda2wav -S`, xorriso `-read_speed` ([readcd(1)][readcd-man], [cdda2wav(1)][cdda2wav-man], [xorriso(1)][xorriso-man]). |
| **CP-1**, CP-2 | Yes | Yes | Partial | Yes | Read then write (`readcd` + `cdrecord`). `cdrdao copy --on-the-fly` ([README][cdrdao-readme]). xorriso copies ISO file trees between drives, not sectors ([home page][xorriso-home]). |
| **VF-1**, VF-2 | No | No | Yes | Yes | xorriso `-compare_r` compares disk files with the ISO tree read from the drive, with no mount. `-check_md5` and `-check_media` check recorded MD5 sums ([xorriso(1)][xorriso-man]). |
| **FS-1, FS-3, FS-7, FS-10** | Yes | n/a | Yes | Yes | mkisofs `-iso-level`, `-J`, `-joliet-long`, `-V`, `-b` ([mkisofs(8)][mkisofs-man]). xorriso `-compliance iso_9660_level=`, `joliet_long_names`, `-volid`, `-boot_image` ([xorriso(1)][xorriso-man]). |
| FS-2, FS-8, FS-9, FS-11, FS-12 | Yes | n/a | Yes | Yes | ISO 9660:1999: mkisofs `-iso-level 4`; xorriso `iso_9660_1999`. Omitting `;1` and deep directories: xorriso `omit_version`, `deep_paths`. Boot emulation: xorriso `emul_type=hard_disk/diskette`. EFI: mkisofs `-eltorito-platform efi`; xorriso `efi_path=` ([mkisofs(8)][mkisofs-man], [xorriso(1)][xorriso-man]). FS-8 is Partial: xorriso offers `7bit_ascii`, but no DOS 8.3 rule was found. |
| **FS-4** | Yes | n/a | Yes | Yes | mkisofs `-R` or `-r`. Rock Ridge is xorriso's native format ([home page][xorriso-home]). |
| **FS-5** | Partial | n/a | No | Partial | mkisofs makes UDF only as a bridge: "it is not possible to create UDF only images" ([mkisofs(8)][mkisofs-man]). xorriso doesn't produce UDF ([home page][xorriso-home]). |
| **FS-6** | Yes | n/a | No | Yes | Only `mkisofs -dvd-video` (or genisoimage) ([mkisofs(8)][mkisofs-man]). |
| **FS-13** | Yes | n/a | Yes | Yes | `mkisofs -C -M` ([mkisofs(8)][mkisofs-man]). xorriso does this natively when given the same `-dev` ([home page][xorriso-home]). |
| **FS-14** | Yes | Yes | Yes | Yes | `mkisofs -print-size`, xorriso `-print_size` ([mkisofs(8)][mkisofs-man], [xorriso(1)][xorriso-man]), `cdrdao toc-size` ([man][cdrdao-man]). |
| **FS-15** | Yes | n/a | Yes | Yes | The front end supplies every graft point (`-graft-points`, `-path-list`; xorriso `-map`), so the mapping is known in advance ([mkisofs(8)][mkisofs-man], [xorriso(1)][xorriso-man]). |
| **FS-16** | Yes | n/a | Yes | Yes | mkisofs multi-extent files from level 3 ([mkisofs(8)][mkisofs-man]). xorriso's default limit is 100 extents of 4 GiB less 2 KiB each ([xorriso(1)][xorriso-man]). |
| **X-1** | Yes | Yes | Yes | Yes | Invoking and bundling are allowed (see Facts). |
| **X-2** | Yes | Yes | Yes | Yes | |
| **X-3** | Partial | Yes (CD only) | No | Partial | No maintained Windows binary of cdrtools exists. We would build with Cygwin or MinGW ourselves ([README.win32][schily-win32]). cdrdao has been native on Windows since 1.2.6 ([ChangeLog][cdrdao-cl]). libburn has no Windows adapter ([libburn README][libburn-readme]). Without a maintained cdrtools build, there is no DVD or BD burning on Windows. |
| **X-4** | Partial | Yes (CD only) | No | Partial | libscg and cdrdao both use IOKit exclusive access ([scsi-mac-iokit.c][libscg-mac], [ScsiIf-osx.cc][cdrdao-osx]). libscg prints a workaround that stops `diskarbitrationd` as root ([scsi-mac-iokit.c][libscg-mac]). Not tested on current macOS. |
| **X-5** | No | Unknown | Yes | Yes | On Linux `cdrecord` needs root, setuid root or `setcap` ([cdrecord(1)][cdrecord-man]). cdrskin: "You do not need to be superuser for its daily usage" ([cdrskin(1)][cdrskin-man]). xorriso needs read-write access to the device file ([xorriso(1)][xorriso-man]). |
| **X-6** | Partial | Yes | Yes | Yes | cdrecord progress is human text. cdrdao `--remote` sends binary progress structs ([remote.h][cdrdao-remote]). xorriso `-pacifier` sends UPDATE messages with FIFO fill at a set interval; the `cdrecord` format adds the drive buffer ([xorriso(1)][xorriso-man]). |
| **X-7** | Partial | Partial | Yes | Partial | xorriso's default signal handler "puts much effort in releasing optical drives". `-check_media` has an `abort_file=` ([xorriso(1)][xorriso-man]). `cdrecord -abort` and `cdrdao unlock` exist to recover a drive left in a bad state ([cdrecord(1)][cdrecord-man], [man][cdrdao-man]). |
| **X-8** | Partial | Partial | Partial | Partial | All error output is text. libburn formats sense data as `[key asc ascq]` ([spc.c][libburn-spc]). libscg prints `Sense Key: 0x..` ([scsierrs.c][libscg-errs]). xorriso adds severities and exit codes (`-abort_on`, `-return_with`) ([xorriso(1)][xorriso-man]). |
| **X-9** | Partial | Partial | Yes (data) | Partial | See Facts. No tool emulates a CD drive for audio, blanking or drive errors. |
| **X-10** | Partial | Yes | Partial | Partial | schilytools: no release since 2024-03. libburnia: one maintainer. See Facts. |
| X-11 | Partial | Yes | Yes (Linux) | Partial | None of them are in vcpkg ([vcpkg ports][vcpkg-ports]). |
| X-12 | No | No | No | No | They are child processes. xorriso's front-end protocol meets the "stable machine-readable mode" fallback in part. |

#### CLI vs library: xorriso vs libisoburn

The same code can be used two ways. GNU xorriso is "feature-wise equivalent to the dynamic compilation of libburnia libraries" ([home page][xorriso-home]). libisoburn "provides the complete functionality of xorriso via a C language API" ([home page][xorriso-home]). That API is `xorriso.h`. It has 191 `Xorriso_option_*` functions, one per command, plus `Xorriso_parse_line`, the message sieve and the output-list functions ([xorriso.h][xorriso-h]). Below it are `libburn.h`, `libisofs.h` and `libisoburn.h`, and the header warns not to mix the two levels ([xorriso.h][xorriso-h]).

**For driving the CLI:**
- The child process is isolated. A hung SCSI command or a crash doesn't take down the GUI, and to cancel we kill the process. The signal handler is designed to release the drive ([xorriso(1)][xorriso-man]).
- On Linux the binary comes from the distribution, so we don't build libburnia ourselves.
- The protocol is designed for this use: `-pkt_output`, `-mark`, `-msg_op`, named sieve fields ([xorriso(1)][xorriso-man]). It is much less fragile than InfraRecorder's 136 matched strings ([cdrtools_parse_strings.hh][ir-parse]).

**Against driving the CLI:**
- Results are still text. The sieve covers a fixed list of fields ([xorriso.h][xorriso-h]); anything else has to be parsed by hand. No explicit stability guarantee for the output was found.
- Progress arrives as text pacifier lines. The library gives `struct burn_progress` / `burn_progress_v2`, with sector, total, drive buffer capacity and buffer free ([libburn.h][libburn-h]).
- Distributions ship different versions (Debian trixie has 1.5.6, sid has 1.5.8 ([sources.debian.org][deb-libisoburn])). A front end has to check `-version` and adapt.
- Audio needs a second CLI, cdrskin, with its own output format.

**For linking libisoburn or libburn and libisofs:**
- The license is fine. The libraries are GPLv2 or later, and the authors explicitly permit dynamic linking ([libisoburn README][libisoburn-readme], [libburn README][libburn-readme]).
- The data is typed (progress structs, drive and media info) and there's no text to parse. libburn's API also covers audio and CD-Text (`burn_session_set_cdtext`, `burn_track_set_isrc_string` in [libburn.h][libburn-h]), so one library could replace both xorriso and cdrskin.

**Against linking:**
- `struct XorrisO` is "not thread-safe in general" ([xorriso.h][xorriso-h]), so a GUI must serialise its calls on a worker thread.
- A SCSI hang or a library crash happens inside our process.
- We would have to build and package libburnia on every platform. There is no vcpkg port ([vcpkg ports][vcpkg-ports]).

**Platforms decide nothing here.** The CLI and the library share libburn, which drives burners only on Linux, FreeBSD, Solaris and NetBSD ([libburn README][libburn-readme]). On Linux, linking libburn and libisofs gives the cleanest result. Driving xorriso through `-pkt_output` is an acceptable fallback, and it is easier to package. Neither choice fixes Windows or macOS. A libburnia-based back end would need a new libburn OS adapter or the unproven libcdio transport ([sg-libcdio.c][libburn-cdio]). That is the subject of the library fact sheet, not this one.

#### Risks and open questions

- **Bus factor.** Every libburnia commit sampled is by Thomas Schmitt ([libburn][libburn-commits], [libisoburn][libisoburn-commits]). schilytools has made no release since 2024-03-21 ([releases][schily-rel]).
- **Windows and macOS DVD/BD burning** would rest on cdrtools alone, and no maintained Windows binary of it exists. Homebrew ships Schilling's 3.02a09, not schilytools ([Homebrew][brew-cdrtools]). Not verified: whether Windows SPTI works without administrator rights, and whether IOKit exclusive access works on current macOS with Disk Arbitration running ([scsi-mac-iokit.c][libscg-mac]).
- **Root on Linux for cdrecord** ([cdrecord(1)][cdrecord-man]) conflicts with X-5. cdrskin, xorriso and cdrdao can replace it on Linux.
- **UDF and DVD-Video** come only from mkisofs or the dead genisoimage ([mkisofs(8)][mkisofs-man], [FORK][cdrkit-fork]). Debian doesn't ship mkisofs ([sources.debian.org][deb-cdrtools]). UDF-only images can't be made at all.
- **Mode 2 XA multisession** (WR-11): xorriso writes Mode 1. Does that matter for Burnish users?
- **cdrskin mixed-mode** (WR-10) and **tray locking during a burn** (DRV-9): Unknown. Testing would need a drive.
- **Unknown:** cdrdao 1.2.6 Windows binary. The release has a 7 MB `cdrdao126.zip` asset, which was not opened ([release][cdrdao-rel]).
- **Unknown:** whether the cdrecord `*_simul` drivers run without a device. The man page doesn't say ([cdrecord(1)][cdrecord-man]).
- **Unknown:** growisofs's output format and its support for current media and operating systems. Its upstream site returns 404.
- **Three-tool complexity.** Parity needs three different output formats and three version-check paths: xorriso for data, cdrdao or cdrskin for audio, and mkisofs for UDF and DVD-Video.
- `xorriso-dd-target` copies bootable ISOs to USB disks on Linux with `lsblk`, and refuses to run on other kernels ([libisoburn README][libisoburn-readme]). It is not relevant to optical drives.

#### Sources

- schilytools repository: [codeberg.org/schilytools/schilytools][schily-repo]. Also its [releases][schily-rel], [master commits][schily-master], [staging branch][schily-staging], [issues][schily-issues], [COPYING][schily-copying] and [CDDL.Schily.txt][schily-cddl].
- schilytools man pages: [cdrecord.1][cdrecord-man], [readcd.1][readcd-man], [cdda2wav.1][cdda2wav-man], [mkisofs.8][mkisofs-man].
- schilytools platform notes and SCSI code: [README.win32][schily-win32], [README.mingw32][schily-mingw], [README.macosX][schily-macos], [scsi-mac-iokit.c][libscg-mac], [scsi-wnt.c][libscg-wnt], [scsierrs.c][libscg-errs].
- cdrdao: [repository][cdrdao-repo], [README.md][cdrdao-readme], [ChangeLog][cdrdao-cl], [1.2.6 release][cdrdao-rel], [commits][cdrdao-commits], [cdrdao.man][cdrdao-man], [remote.h][cdrdao-remote], [cdrdao.cc][cdrdao-opts], [ScsiIf-osx.cc][cdrdao-osx], [ScsiIf-nt.cc][cdrdao-nt], [main.cc license header][cdrdao-lic], [CI workflow][cdrdao-ci].
- GNU xorriso: [home page][xorriso-home], [xorriso(1)][xorriso-man].
- libburnia: [xorriso.h][xorriso-h], [frontend_pipes_xorriso.c][frontend-pipes], [frontend directory][frontend-dir], [libisoburn README][libisoburn-readme], [libburn README][libburn-readme], [libisofs README][libisofs-readme], [libburn.h][libburn-h], [libburn OS adapters][libburn-src], [sg-libcdio.c][libburn-cdio], [spc.c][libburn-spc], [cdrskin(1)][cdrskin-man], [libburn commits][libburn-commits], [libisoburn commits][libisoburn-commits].
- FSF: [license list, CDDL][fsf-cddl], [GPL FAQ, aggregation][fsf-aggregate], [GPLv3 §5][gpl3-s5].
- Debian: [cdrkit FORK file][cdrkit-fork], [cdrkit tracker][deb-cdrkit], [cdrkit changelog][deb-cdrkit-cl], [cdrtools sources][deb-cdrtools], [dvd+rw-tools tracker][deb-dvdrw], [dvd+rw-tools changelog][deb-dvdrw-cl], [dvd+rw-tools LICENSE][deb-dvdrw-lic], [libisoburn sources][deb-libisoburn], [cdrdao sources][deb-cdrdao].
- Other distributions and package managers: [Fedora genisoimage][fedora-genisoimage], [Arch cdrtools][arch-cdrtools], [Cygwin wodim][cyg-wodim], [MSYS2 xorriso][msys2-xorriso], Homebrew ([xorriso][brew-xorriso], [cdrtools][brew-cdrtools], [cdrdao][brew-cdrdao], [dvd+rw-tools][brew-dvdrw]), [vcpkg ports][vcpkg-ports].
- This repository: [cdrtools_parse_strings.hh][ir-parse].

[schily-repo]: https://codeberg.org/schilytools/schilytools
[schily-rel]: https://codeberg.org/schilytools/schilytools/releases
[schily-master]: https://codeberg.org/schilytools/schilytools/commits/branch/master
[schily-staging]: https://codeberg.org/schilytools/schilytools/commits/branch/nsonack/staging
[schily-issues]: https://codeberg.org/schilytools/schilytools/issues
[schily-copying]: https://codeberg.org/schilytools/schilytools/src/branch/master/COPYING
[schily-cddl]: https://codeberg.org/schilytools/schilytools/src/branch/master/CDDL.Schily.txt
[cdrecord-man]: https://codeberg.org/schilytools/schilytools/src/branch/master/cdrecord/cdrecord.1
[readcd-man]: https://codeberg.org/schilytools/schilytools/src/branch/master/readcd/readcd.1
[cdda2wav-man]: https://codeberg.org/schilytools/schilytools/src/branch/master/cdda2wav/cdda2wav.1
[mkisofs-man]: https://codeberg.org/schilytools/schilytools/src/branch/master/mkisofs/mkisofs.8
[schily-win32]: https://codeberg.org/schilytools/schilytools/src/branch/master/READMEs/README.win32
[schily-mingw]: https://codeberg.org/schilytools/schilytools/src/branch/master/READMEs/README.mingw32
[schily-macos]: https://codeberg.org/schilytools/schilytools/src/branch/master/READMEs/README.macosX
[libscg-mac]: https://codeberg.org/schilytools/schilytools/src/branch/master/libscg/scsi-mac-iokit.c
[libscg-wnt]: https://codeberg.org/schilytools/schilytools/src/branch/master/libscg/scsi-wnt.c
[libscg-errs]: https://codeberg.org/schilytools/schilytools/src/branch/master/libscg/scsierrs.c
[cdrdao-repo]: https://github.com/cdrdao/cdrdao
[cdrdao-readme]: https://github.com/cdrdao/cdrdao/blob/master/README.md
[cdrdao-cl]: https://github.com/cdrdao/cdrdao/blob/master/ChangeLog
[cdrdao-rel]: https://github.com/cdrdao/cdrdao/releases/tag/rel_1_2_6
[cdrdao-commits]: https://github.com/cdrdao/cdrdao/commits/master
[cdrdao-lic]: https://github.com/cdrdao/cdrdao/blob/master/dao/main.cc
[cdrdao-man]: https://github.com/cdrdao/cdrdao/blob/master/dao/cdrdao.man
[cdrdao-remote]: https://github.com/cdrdao/cdrdao/blob/master/dao/remote.h
[cdrdao-opts]: https://github.com/cdrdao/cdrdao/blob/master/dao/cdrdao.cc
[cdrdao-osx]: https://github.com/cdrdao/cdrdao/blob/master/dao/ScsiIf-osx.cc
[cdrdao-nt]: https://github.com/cdrdao/cdrdao/blob/master/dao/ScsiIf-nt.cc
[cdrdao-ci]: https://github.com/cdrdao/cdrdao/blob/master/.github/workflows/build.yml
[xorriso-home]: https://www.gnu.org/software/xorriso/
[xorriso-man]: https://www.gnu.org/software/xorriso/man_1_xorriso.html
[xorriso-h]: https://dev.lovelyhq.com/libburnia/libisoburn/src/branch/master/xorriso/xorriso.h
[frontend-pipes]: https://dev.lovelyhq.com/libburnia/libisoburn/src/branch/master/frontend/frontend_pipes_xorriso.c
[frontend-dir]: https://dev.lovelyhq.com/libburnia/libisoburn/src/branch/master/frontend
[libisoburn-readme]: https://dev.lovelyhq.com/libburnia/libisoburn/src/branch/master/README
[libburn-readme]: https://dev.lovelyhq.com/libburnia/libburn/src/branch/master/README
[libisofs-readme]: https://dev.lovelyhq.com/libburnia/libisofs/src/branch/master/README
[libburn-h]: https://dev.lovelyhq.com/libburnia/libburn/src/branch/master/libburn/libburn.h
[libburn-src]: https://dev.lovelyhq.com/libburnia/libburn/src/branch/master/libburn
[libburn-cdio]: https://dev.lovelyhq.com/libburnia/libburn/src/branch/master/libburn/sg-libcdio.c
[libburn-spc]: https://dev.lovelyhq.com/libburnia/libburn/src/branch/master/libburn/spc.c
[cdrskin-man]: https://dev.lovelyhq.com/libburnia/libburn/src/branch/master/cdrskin/cdrskin.1
[libburn-commits]: https://dev.lovelyhq.com/libburnia/libburn/commits/branch/master
[libisoburn-commits]: https://dev.lovelyhq.com/libburnia/libisoburn/commits/branch/master
[fsf-cddl]: https://www.gnu.org/licenses/license-list.html#CDDL
[fsf-aggregate]: https://www.gnu.org/licenses/gpl-faq.html#MereAggregation
[gpl3-s5]: https://www.gnu.org/licenses/gpl-3.0.html#section5
[cdrkit-fork]: https://sources.debian.org/src/cdrkit/9:1.1.11-3/FORK/
[deb-cdrkit]: https://tracker.debian.org/pkg/cdrkit
[deb-cdrkit-cl]: https://sources.debian.org/src/cdrkit/9:1.1.11-5/debian/changelog/
[deb-cdrtools]: https://sources.debian.org/src/cdrtools/
[deb-dvdrw]: https://tracker.debian.org/pkg/dvd+rw-tools
[deb-dvdrw-cl]: https://sources.debian.org/src/dvd+rw-tools/7.1-14/debian/changelog/
[deb-dvdrw-lic]: https://sources.debian.org/src/dvd+rw-tools/7.1-14/LICENSE/
[deb-libisoburn]: https://sources.debian.org/src/libisoburn/
[deb-cdrdao]: https://sources.debian.org/src/cdrdao/
[fedora-genisoimage]: https://packages.fedoraproject.org/pkgs/cdrkit/genisoimage/fedora-rawhide.html
[arch-cdrtools]: https://archlinux.org/packages/?name=cdrtools
[cyg-wodim]: https://cygwin.com/packages/summary/wodim.html
[msys2-xorriso]: https://packages.msys2.org/packages/xorriso
[brew-xorriso]: https://formulae.brew.sh/formula/xorriso
[brew-cdrtools]: https://formulae.brew.sh/formula/cdrtools
[brew-cdrdao]: https://formulae.brew.sh/formula/cdrdao
[brew-dvdrw]: https://formulae.brew.sh/formula/dvd+rw-tools
[vcpkg-ports]: https://github.com/microsoft/vcpkg/tree/master/ports
[ir-parse]: ../../src/app/core/cdrtools_parse_strings.hh

### 3.5 Our own MMC layer

#### Summary

We would write our own MMC command layer and send its commands through each OS's SCSI pass-through: SG_IO on Linux, SPTI on Windows and the IOKit SCSITask user client on macOS. All three interfaces exist and work without root or administrator rights on Linux and Windows. On macOS that is likely but not verified. Every Must row in sections 2.1 to 2.5 maps to known MMC commands, and the Linux kernel's command filter allows all of them for a user who can open the drive read-write. The option builds no filesystems. libisofs (GPLv2+) would fill most of that gap, but it has no UDF writer, so FS-5 and FS-6 would still need another source. The cost is a large, long-lived maintenance burden: about 17,000 to 32,000 lines of low-level code plus a fake drive for tests. The closest open model, libburn, has needed more than 20 years of drive-quirk work.

#### Facts

| Field | Value |
| --- | --- |
| License and GPLv3 compatibility | **Our code:** GPLv3, so X-1 is met. **Code we could copy from:** libburn ([`mmc.c` header](https://dev.lovelyhq.com/libburnia/libburn/src/branch/master/libburn/mmc.c): "Provided under GPL version 2 or later"), cdrdao ([`GenericMMC.cc`](https://github.com/cdrdao/cdrdao/blob/master/dao/GenericMMC.cc): GPLv2 or later), libcdio ([`osx.c`](https://github.com/libcdio/libcdio/blob/main/lib/driver/osx.c): GPLv3 or later) and ckMMC ([`src/mmc.cc`](https://github.com/kindahl/ckmmc/blob/master/src/mmc.cc): GPLv3 or later). GPLv2-or-later code can be used under GPLv3 ([GPL FAQ, compatibility matrix](https://www.gnu.org/licenses/gpl-faq.html#AllCompatibility)). We **cannot** copy cdrtools/schilytools libscg or cdrecord: [`scsi-linux-sg.c`](https://codeberg.org/schilytools/schilytools/src/branch/master/libscg/scsi-linux-sg.c), [`scsi-wnt.c`](https://codeberg.org/schilytools/schilytools/src/branch/master/libscg/scsi-wnt.c) and [`scsi-mac-iokit.c`](https://codeberg.org/schilytools/schilytools/src/branch/master/libscg/scsi-mac-iokit.c) are "CDDL, Version 1.0 only", and the FSF calls the CDDL [incompatible with the GNU GPL](https://www.gnu.org/licenses/license-list.html#CDDL). We can read them for reference only. **Pairing:** libisofs is "Released under GNU General Public License version 2 or later" ([README](https://dev.lovelyhq.com/libburnia/libisofs/src/branch/master/README)), so it is compatible. |
| Platform support: Linux (SG_IO) | Works. `SG_IO` on `/dev/sr*` and `/dev/sg*` goes through [`scsi_cmd_allowed()`](https://github.com/torvalds/linux/blob/master/drivers/scsi/scsi_ioctl.c) (for sg, see [`sg_allow_access()`](https://github.com/torvalds/linux/blob/master/drivers/scsi/sg.c)). A caller with `CAP_SYS_RAWIO` can send any command. Everyone else gets a compiled-in allow-list. Read-only commands work on any open handle, but writing commands need the device opened for writing. Since 2021 the filter has been a plain `switch` statement, with no separate filter table ([commit 7353dc06c9a8](https://github.com/torvalds/linux/commit/7353dc06c9a8e37c80da7ff986e6ef5123bec8ce)). Every Must command on this sheet is on the list: READ CD, READ DISC INFORMATION, READ TRACK INFORMATION, READ TOC/PMA/ATIP, GET CONFIGURATION, GET PERFORMANCE, GET EVENT STATUS NOTIFICATION and READ BUFFER CAPACITY as read commands; WRITE(10/12), MODE SELECT(10), BLANK, CLOSE TRACK, SYNCHRONIZE CACHE (`GPCMD_FLUSH_CACHE`), FORMAT UNIT, RESERVE TRACK (`GPCMD_RESERVE_RZONE_TRACK`), SEND CUE SHEET, SEND OPC, SET CD SPEED (`GPCMD_SET_SPEED`), SET STREAMING, PREVENT ALLOW MEDIUM REMOVAL, LOAD/UNLOAD and SEND DVD STRUCTURE as write commands. The opcodes are in [`include/uapi/linux/cdrom.h`](https://github.com/torvalds/linux/blob/master/include/uapi/linux/cdrom.h). Not on the list: MECHANISM STATUS (`0xbd`, used for changers) and vendor-specific commands. |
| Privileges: Linux | No root needed. systemd's udev rules give `sr*` block devices and type 4/5 `scsi_generic` devices group `cdrom` ([50-udev-default.rules.in](https://github.com/systemd/systemd/blob/main/rules.d/50-udev-default.rules.in), lines 96–97). They also tag them `uaccess`, which gives the local seat user an ACL ([70-uaccess.rules.in](https://github.com/systemd/systemd/blob/main/rules.d/70-uaccess.rules.in), lines 26–27). That meets X-5. To keep other programs off the drive during a burn, we can open the block device with `O_EXCL`. On a mounted device this fails with `EBUSY` ([open(2)](https://man7.org/linux/man-pages/man2/open.2.html)), so we must unmount through udisks first. |
| Platform support: Windows (SPTI) | Works. Send `IOCTL_SCSI_PASS_THROUGH(_DIRECT)` to `\\.\CdRomN`, the class driver. A user-mode request sent to the adapter for a logical unit claimed by a class driver fails with `STATUS_INVALID_DEVICE_REQUEST` ([Learn](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ntddscsi/ni-ntddscsi-ioctl_scsi_pass_through)). `IOCTL_CDROM_EXCLUSIVE_ACCESS` locks the drive to one handle. It returns `STATUS_INVALID_DEVICE_STATE` while a file system is mounted unless `Flags` is 1, and the driver releases the lock when the handle closes ([Learn](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ntddcdrm/ni-ntddcdrm-ioctl_cdrom_exclusive_access)). In Microsoft's archived cdrom class driver sample, other handles then get `STATUS_ACCESS_DENIED` for every IOCTL except a short allow-list ([`cdrom.c` at f20a013](https://github.com/microsoft/Windows-driver-samples/blob/f20a01318ddb570731de91f62e94b37550139b28/storage/class/cdrom/src/cdrom.c), `RequestIsIoctlBlockedByExclusiveAccess`). The sample was archived in 2023 ([commit e4fec23](https://github.com/microsoft/Windows-driver-samples/commit/e4fec231def3b751b0f717855737317a4a2edbac)), so the shipping `cdrom.sys` may differ. **Alternative transport:** IMAPI2's `IDiscRecorder2Ex::SendCommandNoData`, `SendCommandSendDataToDevice` and `SendCommandGetDataFromDevice` send raw MMC CDBs of 6 to 16 bytes, check the CDB length against the opcode group, and return sense data ([Learn](https://learn.microsoft.com/en-us/windows/win32/api/imapi2/nf-imapi2-idiscrecorder2ex-sendcommandsenddatatodevice)). `IDiscRecorder2::AcquireExclusiveAccess` wraps the same `cdrom.sys` lock ([Learn](https://learn.microsoft.com/en-us/windows/win32/api/imapi2/nf-imapi2-idiscrecorder2-acquireexclusiveaccess)). |
| Privileges: Windows | No administrator rights needed. "Applications do not require administrative privileges to send a pass-through request to a device, but they must have read/write access to the device" ([Learn](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ntddscsi/ni-ntddscsi-ioctl_scsi_pass_through)). Since Vista, administrators and users logged on at the machine get read/write access by default ([Learn: user permissions for media burning devices](https://learn.microsoft.com/en-us/windows/win32/imapi/providing-user-permissions-for-media-burning-devices)). Group policy can change this. Users connected over Remote Desktop: Unknown; that page only covers local users. |
| Platform support: macOS (IOKit) | The interface is present on current macOS and Apple Silicon. On this Mac (macOS 27.2.1, arm64), `SCSITaskUserClient.kext` version 565.40.3 attaches the authoring user client to `IOCompactDiscServices`, `IODVDServices` and `IOBDServices` with `SCSITaskDeviceCategory = SCSITaskAuthoringDevice`, and its `SCSITaskLib.plugin` is a universal binary with x86_64, arm64 and arm64e slices (checked locally with `plutil` and `file`). The SDK header `IOKit/scsi/SCSITaskLib.h` (Command Line Tools SDK for macOS 27.2; an older copy is in [Apple's open source](https://github.com/apple-oss-distributions/IOSCSIArchitectureModelFamily/blob/main/UserClientLib/SCSITaskLib.h)) says SCSITaskLib serves "authoring devices such as CD-R/W and DVD-R/W drives". After `ObtainExclusiveAccess` the client "becomes the Logical Unit Driver and all in-kernel Logical Unit Drivers are quiesced". If media is still mounted, the call returns `kIOReturnBusy`; if another client holds the drive, it returns `kIOReturnExclusiveAccess`. Without exclusive access, `MMCDeviceInterface` still offers fixed methods: GetConfiguration, ReadDiscInformation, ReadTrackInformation, ReadTableOfContents, GetPerformance, ReadFormatCapacities, ReadDVDStructure/ReadDiscStructure, SetCDSpeed, SetStreaming and GetTrayState/SetTrayState (header lines 609–1124). Apple's guide describes this flow: query through MMCDeviceInterface, then take exclusive access, after which "the Storage family tears down any partition schemes" and rebuilds them on release ([Working With SAM Devices](https://developer.apple.com/library/archive/documentation/DeviceDrivers/Conceptual/WorkingWithSAM/WWS_SAMDevInt/WWS_SAM_DevInt.html), last updated 2007). So we must unmount the disc through DiskArbitration first. libcdio does this ([`osx.c`](https://github.com/libcdio/libcdio/blob/main/lib/driver/osx.c), `DADiskUnmount` callbacks). cdrdao's IOKit layer, reworked in November 2026, also unmounts first ([`ScsiIf-osx.cc`](https://github.com/cdrdao/cdrdao/blob/master/dao/ScsiIf-osx.cc), lines 28–33 and 466–473). Older libscg advice to `kill -STOP diskarbitrationd` ([`scsi-mac-iokit.c`](https://codeberg.org/schilytools/schilytools/src/branch/master/libscg/scsi-mac-iokit.c), `iokit_warn`) looks obsolete. Audio CDs are mounted by `cddafs`, so ripping through READ CD needs an unmount too. The BSD ioctl `DKIOCCDREAD` on `/dev/rdiskN` is a non-exclusive alternative (SDK `IOKit/storage/IOCDMediaBSDClient.h`). Whether a DiscRecording or Finder burn blocks us: by the header, we would get `kIOReturnExclusiveAccess` while it holds the drive. Not tested. |
| Privileges: macOS | **Unknown.** No Apple document I found states the privilege needed. The open-source `SCSITaskUserClient::initWithTask` checks only the connection type, not privilege ([`SCSITaskUserClient.cpp`](https://github.com/apple-oss-distributions/IOSCSIArchitectureModelFamily/blob/main/UserClient/SCSITaskUserClient.cpp)). That source is version 139, far older than the 565.40.3 that ships now, so current behaviour is unconfirmed. cdrdao and libcdio make no root check. I could not test, because there is no optical drive on this machine. **App Sandbox:** a sandboxed app needs a temporary-exception entitlement to open further IOUserClient subclasses (`com.apple.security.temporary-exception.iokit-user-client-class`, [Apple](https://developer.apple.com/library/archive/documentation/Miscellaneous/Reference/EntitlementKeyReference/Chapters/AppSandboxTemporaryExceptionEntitlements.html)). Apple asks for a justification in App Store Connect. Whether `SCSITaskUserClient` is blocked by default inside the sandbox: Unknown, not tested. Mac App Store apps "must be appropriately sandboxed" ([App Review Guidelines 2.4.5(i)](https://developer.apple.com/app-store/review/guidelines/)). Developer ID builds outside the store don't need the sandbox. |
| Maintenance health (burden on us) | **All on us.** There is no upstream. We would own drive and firmware quirks, new media types and OS changes on three platforms. As a measure of that long tail: libburn's `mmc.c` carries copyrights from 2004 to 2026, and the repository's latest commit is from 8 Dec 2026. cdrdao rewrote its macOS layer in November 2026 ([commit history](https://github.com/cdrdao/cdrdao/commits/master/dao/ScsiIf-osx.cc)). ckMMC, the layer InfraRecorder used, is Windows-only (SPTI and ASPI) and its last commit was in December 2011 ([kindahl/ckmmc](https://github.com/kindahl/ckmmc)). **MMC spec access:** T10 drafts are "limited to T10 members". The last published MMC is MMC-6, INCITS 468 (rev 02g, 2009) plus Amendment 1 (2012); no MMC-7 is listed ([T10 drafts](https://www.t10.org/drafts.htm)). Approved standards are sold through ANSI and the INCITS store ([T10 pubs](https://www.t10.org/pubs.htm), [ANSI listing](https://webstore.ansi.org/standards/incits/incits4682010s2025)). Price: Unknown, because the ANSI web store returned HTTP 403. The SFF "Mt. Fuji Commands for Multimedia Devices" (INF-TA-1010 rev 1, 2018) is listed by [SNIA](https://www.snia.org/technology-communities/sff/specifications?page=8). Its link served a 6.2 MB PDF without a login when fetched, but I could not render it to confirm the contents. libburn's [`doc/cookbook.txt`](https://dev.lovelyhq.com/libburnia/libburn/src/branch/master/doc/cookbook.txt) (1,520 lines, GPL) walks through CD TAO/SAO, DVD and BD write sequences with MMC-5 section references. It is the best free guide. |
| Coverage | See the table below. All drive, media, write, erase, read and copy Must rows can be done with known commands. The filesystem rows are not covered by this option. libisofs covers them except UDF and DVD-Video. X-9 and X-10 are the weak points. |
| In-process | Yes. A C or C++ library linked into the app, with no child processes and no output parsing (X-12). |
| Testability without hardware | **Only with a fake drive we build.** No existing emulator covers MMC writing. QEMU's emulated CD reports only the DVD-ROM and CD-ROM profiles and answers writes with WRITE PROTECTED ([`hw/scsi/scsi-disk.c`](https://gitlab.com/qemu-project/qemu/-/blob/master/hw/scsi/scsi-disk.c), `scsi_get_configuration`). It can test the transport and read paths in a Linux or Windows guest. Linux `scsi_debug` can set peripheral type 5, but it has no MMC command handlers ([`scsi_debug.c`](https://github.com/torvalds/linux/blob/master/drivers/scsi/scsi_debug.c)). A fake device behind our transport interface would need: a profile and feature table per media type; disc and track state (blank, appendable, closed); next writable address; READ DISC/TRACK INFORMATION and READ TOC replies built from that state; cue-sheet and mode-page-5 checks; BLANK and FORMAT with progress through REQUEST SENSE; buffer-capacity reporting; and scripted errors (sense injection, underrun, cancel). Estimate: 2,000 to 4,000 lines. Hardware checks against a set of real drives would still be needed for quirks. |
| Packaging burden | Low for the MMC layer: it is our own code with no extra dependency. The filesystem pairing adds work. libisofs is packaged in Debian ([libisofs-dev 1.5.8](https://packages.debian.org/sid/libisofs-dev)) and Homebrew ([formula](https://github.com/Homebrew/homebrew-core/blob/master/Formula/lib/libisofs.rb)). GitHub code search found no vcpkg port or MSYS2 package. Its sources have Cygwin `O_BINARY` notes but no `_WIN32` or MSVC support, and it needs `iconv()` ([README](https://dev.lovelyhq.com/libburnia/libisofs/src/branch/master/README)). A native Windows build would need iconv and porting or MinGW. Not verified. |

#### Coverage

"Yes" means we would implement it with known, documented commands; it does not mean the code exists. FS rows are scored for this option alone ("No"), with what libisofs would add.

| IDs | Priority | Coverage | Note |
| --- | --- | --- | --- |
| DRV-1, DRV-2 | Must | Yes | INQUIRY. Enumeration and rescan are per-OS code: sysfs or udev on Linux, SetupAPI on Windows, IOKit matching on `SCSITaskAuthoringDevice` on macOS. Sizes in other projects: libburn [`sg-linux.c`](https://dev.lovelyhq.com/libburnia/libburn/src/branch/master/libburn/sg-linux.c) 2,659 lines; cdrdao `ScsiIf-linux.cc` 385, `ScsiIf-nt.cc` 292, `ScsiIf-osx.cc` 771. |
| DRV-3, DRV-4, DRV-5, MED-1 | Must | Yes | GET CONFIGURATION (profiles and features), MODE SENSE page 2Ah, GET PERFORMANCE (write speed descriptors). All allowed by the Linux filter, and on macOS available without exclusive access. |
| DRV-6 | Nice | Yes | Mode page 2Ah, READ BUFFER CAPACITY. |
| DRV-7 | Nice | Partial | Most flags come from GET CONFIGURATION and page 2Ah. MECHANISM STATUS, needed for changers, is not allowed for non-root users on Linux ([`scsi_cmd_allowed`](https://github.com/torvalds/linux/blob/master/drivers/scsi/scsi_ioctl.c)). |
| DRV-8, DRV-9 | Must | Yes | START STOP UNIT with LoEj; PREVENT ALLOW MEDIUM REMOVAL. On macOS, `SetTrayState` is available without exclusive access. |
| DRV-10 | Must | Yes | Poll GET EVENT STATUS NOTIFICATION (InfraRecorder already does this, section 1.2). OS notifications (udev, `WM_DEVICECHANGE`, DiskArbitration) are optional extras. |
| MED-2, MED-3, MED-4, MED-5 | Must | Yes | READ DISC INFORMATION, READ TRACK INFORMATION, READ TOC/PMA/ATIP formats 0 and 1, READ CAPACITY, READ FORMAT CAPACITIES. InfraRecorder's `CCore2Info` already does this over ckMMC (`src/app/core/core2_info.cc`, 438 lines). |
| MED-6, MED-7 | Nice | Yes | READ DVD STRUCTURE; REPORT KEY (RPC state). Both allowed on Linux. |
| MED-8 | Nice | Yes | READ TOC/PMA/ATIP format 5 (CD-Text). libburn sends it (`MMC_GET_LEADTEXT` in `mmc.c`). We would also parse the packs and check their CRCs. |
| MED-9 | Drop | n/a | |
| WR-1, WR-2 | Must | Yes | CD: MODE SELECT(10) page 5 (TAO), WRITE(10), SYNCHRONIZE CACHE, CLOSE TRACK/SESSION. DVD±R and BD-R: RESERVE TRACK for DAO or a known size, WRITE(10/12), CLOSE TRACK/SESSION. DVD+RW, DVD-RAM and BD-RE: FORMAT UNIT if unformatted, then WRITE(10/12). SET STREAMING or SET CD SPEED for speed. This needs separate code paths per media family; libburn's [`cookbook.txt`](https://dev.lovelyhq.com/libburnia/libburn/src/branch/master/doc/cookbook.txt) documents each one. |
| WR-3, WR-5, WR-10 | Must | Yes | SAO: build the cue sheet, then SEND CUE SHEET, then WRITE from LBA −150 (pregap) through the lead-in handling. We would parse CUE files ourselves. Mixed mode in SAO needs per-track data forms in the cue sheet. |
| WR-6 | Must | Yes | TAO with mode page 5 per track; "no pregap" by setting the track start. |
| WR-8 | Must | Yes | SAO: CD-Text packs sent with the lead-in. We would build the packs with CRC; InfraRecorder's `cd_text.cc` (431 lines) already builds them. TAO cannot write CD-Text, so the UI must force SAO. |
| WR-11, WR-12 | Must | Yes | Mode page 5 multisession field and CLOSE SESSION. Next writable address from READ TRACK INFORMATION. Finalizing an open disc is CLOSE TRACK/SESSION with the finalize bits. |
| WR-13 | Must | Yes | Test Write bit in mode page 5 (CD, DVD-R). Not available on DVD+R or BD; the feature list tells us. |
| WR-14, WR-15 | Must | Yes | SET CD SPEED or SET STREAMING; write type in mode page 5. |
| WR-16, WR-17 | Must / Nice | Yes | BUFE bit in mode page 5. |
| WR-18 | Nice | Partial | Writing past the reported capacity is drive-dependent. Behaviour: Unknown. |
| WR-4 | Nice | Partial | Raw write types (RAW96R and RAW16) in mode page 5. We must generate subchannel and, for data sectors, EDC/ECC and P/Q parity. libburn's `ecma130ab.c` (855 lines) shows the size of that job. |
| WR-7, WR-9 | Nice | Yes | Pregap lengths, ISRC and MCN through the SAO cue sheet, or mode page 5 in TAO. |
| WR-19, WR-20 | Nice / Must | Yes | Done above the back end, with DRV-8. |
| WR-21 | Nice | Partial | SEND DVD STRUCTURE is allowed on Linux. The exact format codes for the layer boundary come from MMC, which we could not read; not verified. |
| WR-22, WR-23, WR-24 | Drop | n/a | Padding, byte order and buffering become our own code. |
| ER-1, ER-2, ER-5 | Must / Nice | Yes | BLANK types: full, minimal, unclose session, erase session; IMMED; Test Write for simulate; SET CD SPEED. InfraRecorder's `core2_blank.cc` already does this (111 lines over ckMMC). |
| ER-3, ER-4 | Must / Nice | Yes | FORMAT UNIT with format descriptors chosen from READ FORMAT CAPACITIES. InfraRecorder's `core2_format.cc` (296 lines) handles the DVD+RW/DVD-RAM/BD-RE cases. |
| ER-6 | Must | Yes | Progress indication in REQUEST SENSE or TEST UNIT READY sense-key-specific bytes while IMMED operations run. |
| RD-1, RD-2, RD-8 | Must / Nice | Yes | READ(10/12) or READ CD; we choose the retry and skip policy; SET CD SPEED or SET STREAMING for read speed. InfraRecorder's `core2_read.cc` (376 lines) is a model. |
| RD-4 | Must | Yes | READ CD for CD-DA sectors, 2,352 bytes each. On macOS this needs exclusive access after unmounting `cddafs`, or the `DKIOCCDREAD` ioctl. |
| RD-5, RD-6 | Nice | Partial | READ CD with C2 error pointers. Overlap and retry logic could come from libcdio-paranoia ([repo](https://github.com/libcdio/libcdio-paranoia); GitHub reports GPL-3.0). We would need to adapt it to our transport. |
| RD-3 | Nice | Yes | READ CD raw with subchannel; full TOC (format 2). |
| RD-7 | Must | Yes, with libisofs | We read sectors; libisofs imports the ISO tree through a caller-supplied `IsoDataSource` (`read_block` callback, [`libisofs.h`](https://dev.lovelyhq.com/libburnia/libisofs/src/branch/master/libisofs/libisofs.h)). |
| CP-1, CP-2 | Must / Nice | Yes | Composed from RD-1 and WR-1, WR-2 and WR-3. On-the-fly copying is a matter of two drive handles and a buffer. |
| VF-1, VF-2 | Must / Nice | Yes | Read back with READ(10) and walk the tree with libisofs (as in RD-7), or use the OS mount after release. Compare sectors for VF-2. |
| FS-1, FS-3, FS-4, FS-7, FS-10, FS-13, FS-14, FS-16 | Must | No (this option) / Yes with libisofs | libisofs supports Rock Ridge, Joliet, ISO 9660:1999, El Torito (PC-BIOS and EFI tested), multisession growing and multi-extent files "up to nearly 8 TiB" ([README](https://dev.lovelyhq.com/libburnia/libisofs/src/branch/master/README)). Its API has setters for ISO level, Joliet long names, deep paths and omitting version numbers ([`libisofs.h`](https://dev.lovelyhq.com/libburnia/libisofs/src/branch/master/libisofs/libisofs.h)). FS-14: `iso_write_opts_set_will_cancel()` exists "when only the image size is desired", and the resulting `burn_source` has `get_size()` (`libisofs.h`). |
| FS-15 | Must | No (this option) / Yes | We build the libisofs tree from source paths, so we hold the mapping. |
| FS-5, FS-6 | Must | No | libisofs has no UDF writer: its README lists UDF only under "Know bugs" (foreign images it cannot grow). The fill would be ckFileSystem (GPLv3+, has `udf.cc` and `dvdvideo.cc`, last commit December 2012, [kindahl/ckfilesystem](https://github.com/kindahl/ckfilesystem)) or a UDF writer of our own. That makes it the same gap as candidate (b). |
| FS-2, FS-8, FS-9, FS-11, FS-12 | Nice | No (this option) / Yes with libisofs | FS-8 (DOS and ASCII character limits) maps to libisofs "relax" options and charset handling. The exact match is not verified. |
| X-1 | Must | Yes | Our code is GPLv3; libisofs is GPLv2+. |
| X-2, X-3 | Must | Yes | SG_IO and SPTI. |
| X-4 | Must, may be reduced | Partial | IOKit exclusive access works by design but needs an unmount first. Privilege needs and sandbox behaviour are Unknown (see Facts). |
| X-5 | Must | Yes (Linux, Windows), Unknown (macOS) | See Privileges rows. |
| X-6 | Must | Yes | We own the write loop: bytes written, READ BUFFER CAPACITY for drive buffer fill, phases. |
| X-7 | Must | Yes, our job | On cancel we must stop writing, SYNCHRONIZE CACHE, close or leave the track as the media allows, and release locks. On Windows and macOS the OS releases exclusive locks when the handle closes or the process dies ([Learn](https://learn.microsoft.com/en-us/windows/win32/api/imapi2/nf-imapi2-idiscrecorder2-acquireexclusiveaccess); [Apple guide](https://developer.apple.com/library/archive/documentation/DeviceDrivers/Conceptual/WorkingWithSAM/WWS_SAMDevInt/WWS_SAM_DevInt.html)). |
| X-8 | Must | Yes | Raw sense data on all three: `sg_io_hdr` sense buffer, SPTI `SenseInfoOffset`, `GetAutoSenseData`. |
| X-9 | Must | Partial | Only through a fake drive we write (see Facts). |
| X-10 | Must | Partial | Not maintained by anyone else. "Small enough to maintain ourselves" is doubtful at the sizes below. |
| X-11 | Nice | Yes | No package for the MMC layer; libisofs is packaged on Linux and Homebrew, not on Windows. |
| X-12 | Nice | Yes | In-process. |

#### Effort estimate

**Basis:** line counts of existing GPL-compatible implementations, taken from shallow clones made on 11 Dec 2026 (`wc -l`, comments included).

| Part | Reference sizes | Our estimate |
| --- | --- | --- |
| Transport, three OSes (open, enumerate, send CDB, sense, timeouts, exclusivity, unmount) | libburn `sg-linux.c` 2,659. cdrdao `ScsiIf-linux.cc` 385, `ScsiIf-nt.cc` 292, `ScsiIf-osx.cc` 771. ckMMC `sptidriver.cc` 523. libcdio `win32_ioctl.c` 1,466, `osx.c` 2,179. | 3,000–6,000 |
| MMC/SPC commands and reply parsing (profiles, features, mode pages, disc and track info, TOC/ATIP/CD-Text, performance) | libburn `mmc.c` 6,025 + `spc.c` 2,216 + `sbc.c` 186. cdrdao `GenericMMC.cc` 2,920. ckMMC 3,988 in all. libcdio `lib/driver/mmc/*.c` 2,490. | 4,000–8,000 |
| Write engine (CD TAO/SAO/cue sheet, CD-Text, DVD±R/RW, DVD-RAM, BD, multisession, close and finalize) | libburn `write.c` 3,537, `structure.c` 2,260, `cdtext.c` 1,737, `sector.c` 955, `async.c` 830, `crc.c` 642 | 5,000–9,000 (no raw modes) |
| Read, rip, verify | libburn `read.c` 778; InfraRecorder `core2_read.cc` 376 | 1,000–2,000 |
| Drive manager, job, progress, cancel, error model | libburn `drive.c` 3,874, `libdax_msgs.c` 449 | 2,000–3,000 |
| Fake MMC device for tests | none available | 2,000–4,000 |
| **Total** | libburn as a whole: 45,503 lines in `libburn/*.c,*.h` (with 5 OS adapters and raw modes). cdrdao core: about 10,300. | **17,000–32,000** |

At an assumed 1,500 to 2,500 lines of tested, debugged low-level code per person-month, that is roughly **7 to 21 person-months** for Must parity on Linux and Windows, plus the fake drive. The rate is my assumption, not a sourced figure. macOS adds about 1 to 3 person-months for the IOKit transport and DiskArbitration handling. Drive-quirk work on real hardware comes on top and never ends; I can't size it. Not included: libisofs integration, a UDF/DVD-Video writer (FS-5, FS-6) and the raw modes (WR-4). InfraRecorder's `core2*.cc` (2,339 lines) covers blank, format, read and info, but it is written against ckMMC's Windows API and `TCHAR`. It serves as a model, not as code we can reuse as-is.

#### Risks and open questions

- **macOS privileges and sandbox: Unknown.** We need a test on a Mac with a USB drive. Can a standard user, not root, get `ObtainExclusiveAccess`? Is it blocked in the App Sandbox without the IOKit temporary exception? What happens while Finder or DiscRecording holds the drive?
- **Drive quirks.** Every drive and media combination behaves a little differently: slow FORMAT completions, odd GET PERFORMANCE replies, DVD-R DL layer jump, BD-R spare areas. Without libburn's 20-year history we would rediscover these bugs one by one, on users' discs.
- **Spec access.** MMC-6 is paid, and T10 drafts are members-only. We would rely on libburn's cookbook, the SNIA Mt. Fuji document (contents not confirmed) and reading GPL code. Using cdrtools only as a reference keeps us clear of CDDL code, but we must not copy from it.
- **UDF and DVD-Video gap (FS-5, FS-6).** Not solved by this option or by libisofs.
- **Windows `cdrom.sys` behaviour.** We know it only from the archived sample (2022 tree). The pass-through size limit per adapter and behaviour with the volume mounted need a test on Windows 11.
- **Linux filter changes.** The allow-list is kernel code and could change. It hasn't lost an MMC write command since the 2021 rewrite, but we would depend on it.
- **Bus-level risk.** Bugs in a raw write path can leave coasters or wedge a drive until power cycle. The fake drive won't catch these.
- **Open:** Would the IMAPI2 `SendCommand*` route avoid any Windows policy that blocks SPTI? Not checked.


#### Prior art: OpenBurningSuite

[OpenBurningSuite](https://github.com/SvenGDK/OpenBurningSuite) (BSD-2-Clause, C#/.NET 8) is a recent cross-platform burner that takes this option's approach. It has its own MMC layer over SG_IO, SPTI and IOKit, and no external tools. We are not using its code or design. It is listed here for what it shows about the platforms. Its code was written in one week (four commits, 6–13 April 2026) and has no tests, so each point below is a lead to confirm, not a fact.

- **macOS exclusive access.** The sequence in [`MacOsScsiTransport.cs`](https://github.com/SvenGDK/OpenBurningSuite/blob/main/OpenBurningSuite/Native/Scsi/MacOsScsiTransport.cs) is:
  1. Unmount the media with `DADiskUnmount` and claim it with `DADiskClaim`.
  2. Open the MMC user client and get the SCSITask interface from it (not by querying it directly).
  3. Call `ObtainExclusiveAccess`.

  Its [macOS guide](https://github.com/SvenGDK/OpenBurningSuite/blob/main/macOS.md) still falls back to `sudo` and Full Disk Access when step 3 fails, and lists `kIOReturnExclusiveAccess` (`0xE00002C5`) when another process holds the drive. So unprivileged exclusive access is not shown to work. Task 3.3 tests this sequence.
- **Linux permissions.** Its packages give the binary `CAP_SYS_RAWIO` and install udev rules for `/dev/sr*` and `/dev/sg*` ([Linux guide](https://github.com/SvenGDK/OpenBurningSuite/blob/main/LINUX.md)). The kernel's command filter already allows every Must command to a user in the drive's group who opens it read-write (see the Facts table above). So group access should be enough, and `CAP_SYS_RAWIO`, which unlocks every SCSI command, is not needed. The guide also notes that the group is `cdrom` on most distributions but `optical` on Arch, and that some distributions don't load the `sg` module.
- **Windows privileges.** Its [README](https://github.com/SvenGDK/OpenBurningSuite/blob/main/README.md) says to run as Administrator. It locks and dismounts the volume before BLANK and FORMAT UNIT, saying the storage stack blocks pass-through to a mounted volume. That disagrees with Microsoft's documentation cited above, which requires read/write access but not admin rights. Task 3.4 tests a non-admin BLANK on a mounted disc.
- **Sandboxed packaging.** The Snap needs the `optical-drive`, `raw-usb`, `block-devices` and `hardware-observe` plugs, connected by hand. The Flatpak needs `devices=all`. This matters for the Linux packaging decision.
- **Where a from-scratch filesystem writer fails.** Its own ISO, Joliet, Rock Ridge and UDF writers have open bugs: UDF 2.50 images come out as ISO9660 ([#8](https://github.com/SvenGDK/OpenBurningSuite/issues/8)), and non-ASCII names become `_` ([#6](https://github.com/SvenGDK/OpenBurningSuite/issues/6)). UDF and Unicode are where a new filesystem writer needs the most testing (FS-5, FS-6).

#### Sources

- Linux: [`drivers/scsi/scsi_ioctl.c`](https://github.com/torvalds/linux/blob/master/drivers/scsi/scsi_ioctl.c) (`scsi_cmd_allowed`); [`drivers/scsi/sg.c`](https://github.com/torvalds/linux/blob/master/drivers/scsi/sg.c); [`include/uapi/linux/cdrom.h`](https://github.com/torvalds/linux/blob/master/include/uapi/linux/cdrom.h); [commit 7353dc06c9a8](https://github.com/torvalds/linux/commit/7353dc06c9a8e37c80da7ff986e6ef5123bec8ce); [`drivers/scsi/scsi_debug.c`](https://github.com/torvalds/linux/blob/master/drivers/scsi/scsi_debug.c); [open(2)](https://man7.org/linux/man-pages/man2/open.2.html)
- systemd: [50-udev-default.rules.in](https://github.com/systemd/systemd/blob/main/rules.d/50-udev-default.rules.in); [70-uaccess.rules.in](https://github.com/systemd/systemd/blob/main/rules.d/70-uaccess.rules.in)
- Microsoft Learn: [IOCTL_SCSI_PASS_THROUGH](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ntddscsi/ni-ntddscsi-ioctl_scsi_pass_through); [IOCTL_CDROM_EXCLUSIVE_ACCESS](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ntddcdrm/ni-ntddcdrm-ioctl_cdrom_exclusive_access); [IDiscRecorder2Ex](https://learn.microsoft.com/en-us/windows/win32/api/imapi2/nn-imapi2-idiscrecorder2ex); [SendCommandSendDataToDevice](https://learn.microsoft.com/en-us/windows/win32/api/imapi2/nf-imapi2-idiscrecorder2ex-sendcommandsenddatatodevice); [AcquireExclusiveAccess](https://learn.microsoft.com/en-us/windows/win32/api/imapi2/nf-imapi2-idiscrecorder2-acquireexclusiveaccess); [Providing User Permissions for Media Burning Devices](https://learn.microsoft.com/en-us/windows/win32/imapi/providing-user-permissions-for-media-burning-devices)
- Microsoft cdrom class driver sample (archived): [`cdrom.c` at f20a013](https://github.com/microsoft/Windows-driver-samples/blob/f20a01318ddb570731de91f62e94b37550139b28/storage/class/cdrom/src/cdrom.c); [archive commit](https://github.com/microsoft/Windows-driver-samples/commit/e4fec231def3b751b0f717855737317a4a2edbac)
- Apple: macOS SDK header `IOKit/scsi/SCSITaskLib.h` and `IOKit/storage/IOCDMediaBSDClient.h` (Command Line Tools SDK, macOS 27.2); [Working With SAM Device Interfaces](https://developer.apple.com/library/archive/documentation/DeviceDrivers/Conceptual/WorkingWithSAM/WWS_SAMDevInt/WWS_SAM_DevInt.html); [App Sandbox Temporary Exception Entitlements](https://developer.apple.com/library/archive/documentation/Miscellaneous/Reference/EntitlementKeyReference/Chapters/AppSandboxTemporaryExceptionEntitlements.html); [App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/); [IOSCSIArchitectureModelFamily open source](https://github.com/apple-oss-distributions/IOSCSIArchitectureModelFamily); local `SCSITaskUserClient.kext` Info.plist and `SCSITaskLib.plugin` binary on macOS 27.2.1 arm64
- Standards: [T10 drafts](https://www.t10.org/drafts.htm); [T10 publications](https://www.t10.org/pubs.htm); [ANSI INCITS 468 listing](https://webstore.ansi.org/standards/incits/incits4682010s2025); [SNIA SFF specifications (INF-TA-1010)](https://www.snia.org/technology-communities/sff/specifications?page=8)
- Licenses: [FSF license list, CDDL](https://www.gnu.org/licenses/license-list.html#CDDL); [GPL FAQ compatibility matrix](https://www.gnu.org/licenses/gpl-faq.html#AllCompatibility)
- Reference implementations: [libburn](https://dev.lovelyhq.com/libburnia/libburn) (incl. [`doc/cookbook.txt`](https://dev.lovelyhq.com/libburnia/libburn/src/branch/master/doc/cookbook.txt)); [libisofs](https://dev.lovelyhq.com/libburnia/libisofs); [cdrdao](https://github.com/cdrdao/cdrdao); [libcdio](https://github.com/libcdio/libcdio); [libcdio-paranoia](https://github.com/libcdio/libcdio-paranoia); [ckMMC](https://github.com/kindahl/ckmmc); [ckFileSystem](https://github.com/kindahl/ckfilesystem); [schilytools](https://codeberg.org/schilytools/schilytools) (read only, CDDL)
- Test targets: [QEMU `hw/scsi/scsi-disk.c`](https://gitlab.com/qemu-project/qemu/-/blob/master/hw/scsi/scsi-disk.c)
- Packaging: [Debian libisofs-dev](https://packages.debian.org/sid/libisofs-dev); [Homebrew libisofs](https://github.com/Homebrew/homebrew-core/blob/master/Formula/lib/libisofs.rb)

### 3.6 Scoring and choice

#### Option (f): libburnia with new Windows and macOS adapters

The fact sheets point to an option that isn't in the spec's list. libburn keeps all operating-system code in one adapter file per platform, behind about 16 `sg_*` functions (`sg_initialize`, `sg_give_next_adr`, `sg_grab`, `sg_issue_command`, `sg_release` and so on). The adapters in libburn 1.5.8 are small: `sg-netbsd.c` 916 lines, `sg-solaris.c` 1,018, `sg-libcdio.c` 1,019, `sg-freebsd.c` 1,181 and `sg-linux.c` 2,659 (`wc -l` on the release tarball). Above them, the MMC, SPC, drive and write code that we would otherwise write ourselves is about 15,600 lines (`mmc.c`, `spc.c`, `drive.c`, `write.c`).

So option (f) is libburnia everywhere, with two new adapters: SPTI on Windows and IOKit on macOS (with DiskArbitration unmount and claim). The transport work is the same as in option (e), but about 1,000–1,500 lines per platform instead of 17,000–32,000 lines in total. The core already compiles on both platforms, though only through other people's builds: GNU xorriso bundles libburn, libisofs and libisoburn, and it is packaged by Homebrew and MSYS2 (sections 3.2 and 3.4). Section 4.4 corrects this for Windows: the MSYS2 build runs on its POSIX runtime, and libburnia does not build for native Windows as it stands. The access questions for SPTI and IOKit are the same ones the Phase 3 probes have to answer for (e).

#### Scorecard

Must rows only, grouped. For (c), the cell gives Linux / Windows / macOS. "Build" means we would implement it ourselves with known commands.

| Requirement group | (a) ck libraries | (b) libburnia | (c) Native APIs | (d) CLI tools | (e) Own MMC + libisofs | (f) libburnia + new adapters |
| --- | --- | --- | --- | --- | --- | --- |
| Drives and media (DRV, MED) | Windows only | Yes | Yes / Mostly: no media-change event, raw track info / Yes | Yes | Build | Yes |
| Data writing on CD, DVD, BD (WR-1, 2, 11–16, 20) | No | Yes | Yes / No test write or finalize-only / No finalize-only | Yes | Build | Yes |
| BIN/CUE (WR-3) | No | Partial: no 2352-byte tracks | Partial / Partial: we generate raw DAO / Yes | Yes (cdrdao) | Build | Partial |
| Audio, CD-Text, mixed mode (WR-5, 6, 8, 10) | No | Yes; mixed mode in TAO only | as (b) / Partial: raw DAO generator / Yes | Yes (cdrdao) | Build | as (b) |
| Erase and format (ER-1, 3, 6) | Windows only | Yes | Yes / No explicit format / Format unknown | Yes | Build | Yes |
| Read, rip, import (RD-1, 2, 4, 7) | No ripping | Yes | Yes / Own reader / Own reader | Yes | Build | Yes |
| Filesystems except UDF (FS-1, 3, 4, 7, 10, 13–16) | No Rock Ridge | Yes | Yes / No Rock Ridge, ISO levels 1–2 / No El Torito, no import | Yes | Yes (libisofs) | Yes |
| UDF and DVD-Video (FS-5, FS-6) | Yes (UDF 1.02) | **No** | No / UDF only / UDF only | Yes (mkisofs) | **No** | **No** |
| License (X-1) | Yes | Yes | Yes | Yes, as separate programs | Yes | Yes |
| Linux (X-2) | **No** | Yes | Yes | Yes | Yes | Yes |
| Windows (X-3) | Yes | Unverified (libcdio) | Reduced | CD only (cdrdao) | Yes | Adapter to write |
| macOS (X-4) | **No** | **No** | Reduced | CD only (cdrdao) | Access unverified | Adapter to write; access unverified |
| Unprivileged (X-5) | Unknown | Linux yes | Yes / Probably / Unknown | No for cdrecord; yes for xorriso | Yes / Probably / Unknown | as (e) |
| Progress, cancel, errors (X-6–X-8) | Partial | Partial: blanking can't be cancelled; sense only in text | Partial / Partial: sense data only through raw commands / Partial: no buffer fill | Partial, parsed from output | Ours to build | as (b) |
| Testable without hardware (X-9) | Filesystem only | Partial: `stdio:` data only | Partial / No / No | Partial | Only with our own fake drive | Partial: `stdio:` sits above the adapter, so it works on every platform |
| Maintenance (X-10) | Dead since 2012 | Active; one maintainer | Active / Maintained, frozen / Frozen since 10.5 | Mixed: cdrdao active, schilytools volunteer, cdrkit dead | All on us | Active upstream, plus our adapters |
| Effort to Must parity | Write a whole writer and port everything | Low on Linux only | Three writers, three readers, a raw DAO generator | Glue and output parsing, Linux only | 17,000–32,000 lines | About 1,000–1,500 lines per adapter, plus native builds |

#### Verdicts

- **(a) ck libraries: out as a back end.** They never did the writing, they are Windows-only and they have been unmaintained since 2012. ckFileSystem stays on the list for UDF and DVD-Video only.
- **(b) libburnia: the best Linux back end.** It covers nearly every Must row in-process, but it can't be the whole answer without (f).
- **(c) Native APIs: fallback.** Each API has Must gaps (no test write in IMAPI2, no El Torito or import in DiscRecording), it means three different writers, and the Windows and macOS writers can't be tested without drives. Keep it as the fallback if (f) fails the probes.
- **(d) CLI tools: out as the primary back end.** On Linux they offer nothing libburnia doesn't, at the cost of parsing output. On Windows and macOS they burn CDs only. xorriso's front-end protocol is the one acceptable CLI route, and it shares libburn's platform limits.
- **(e) Own MMC layer: out.** Option (f) needs the same transport work and reuses libburn's tested MMC code, at a fraction of the size.
- **(f) libburnia with new adapters: the candidate to confirm.** It depends on two things the probes must settle: unprivileged access through SPTI and IOKit, and whether libburnia builds natively on Windows and macOS.

#### UDF and DVD-Video (FS-5, FS-6)

No leading option builds UDF or DVD-Video images. This is a separate decision for the ADR. The choices found so far are:

- port ckFileSystem's UDF 1.02 and DVD-Video writer (section 3.1), which has open UDF bug reports;
- run mkisofs from schilytools as a separate program for those projects (section 3.4);
- write our own UDF writer.

#### Proposed prototypes

- **Task 3.1: libburnia linked in-process on Linux.** List drives, print media info, build an image with libisofs and write it to a `stdio:` target, and blank where hardware is available.
- **Task 3.2: the same steps through `xorriso -pkt_output` on Linux.** This measures what driving the CLI costs compared with linking: progress, cancel and error handling through a pipe.
- **Tasks 3.3 and 3.4: aim the probes at option (f).** On Windows, check unprivileged SPTI and whether libburn and libisofs build natively. On macOS, check unprivileged exclusive access through IOKit. Test DiscRecording and IMAPI2 only as far as needed to judge the fallback.

## 4. Prototype findings

Phase 3 ran on 2026-12-11 with no optical drive available. Everything that needs only software ran: in Debian containers on Docker Desktop, natively on macOS 27.2.1 (arm64), and as a MinGW cross-build with Wine. Every test that needs a drive was written and built, and is listed in section 4.5 for a later run. Each prototype's README holds the commands and full results:

- [`libburn/`](../../prototypes/disc-backend/libburn/README.md): libburn and libisofs linked in-process (Task 3.1)
- [`xorriso/`](../../prototypes/disc-backend/xorriso/README.md): xorriso driven through its dialog protocol (Task 3.2)
- [`macos/`](../../prototypes/disc-backend/macos/README.md): native libburnia build and the IOKit probe (Task 3.3)
- [`windows/`](../../prototypes/disc-backend/windows/README.md): MinGW cross-build and the SPTI probe (Task 3.4)

### 4.1 libburnia linked in-process

`burn_probe` (436 lines of C++20) runs the whole data path against `stdio:` targets: list drives, media info, simulated write, an image built by libisofs while libburn writes it, read-back, cancel, blank and error reporting. Every step behaved as the API documentation says, with these findings for the design:

- **Progress is polled, not pushed.** `burn_drive_get_status` and `burn_fifo_inquire_status` give sector counts and FIFO fill. A worker thread can poll and send Qt signals.
- **Cancel works and is quick.** `burn_drive_cancel` stopped a write in about 0.3 s, and the same target could be written again afterwards.
- **Errors carry numbers.** The message queue gives severity, a numeric code, errno and text, but no structured SCSI sense data.
- **The default write profile resets file modes.** libisofs profile 2 ("distribution") makes every file 0444, which the app must expose as a setting (FS-13).
- **`stdio:` covers data writing only.** Blanking a `stdio:` target is refused, and plain libburn reports no multisession for it. libisoburn adds both by emulation (section 4.2), so the app should link libisoburn as well. It is also what gives multisession on overwritable media such as DVD+RW and BD-RE.
- **C++ friction is small.** It came down to an include order, `namespace burn`, and one pointer cast between libisofs's and libburn's `burn_source` declarations.

### 4.2 xorriso as a child process

`xorriso_probe.py` (210 lines of Python) runs the same steps through `-dialog on -pkt_output on`. It works, but it is weaker than linking on every point the spec cares about (X-6 to X-8):

| | Linked | xorriso dialog mode |
| --- | --- | --- |
| Progress | Polled structs, as often as wanted | Text every 0.1 s at best, in a format that differs from the man page |
| Cancel | About 0.3 s; the process and drive stay usable | SIGINT kills the process after about 1.2 s; start a new one |
| Errors | Severity, numeric code, errno, text | Severity and text only |
| Protocol mistakes | Compile errors | Hangs (a missing `--` swallows the mark) |
| Crash isolation | None | Yes |

xorriso's libisoburn layer emulated multisession and blanking on a `stdio:` file (2 sessions written, then "is blank"). The same layer is a linkable library, so this is no reason to choose the CLI. **Verdict: link the libraries.** xorriso stays useful as a reference implementation and for checking our images.

### 4.3 macOS

- **libburnia builds natively.** libburn 1.5.8 and libisofs 1.5.8.pl02 build from the release tarballs with Apple clang 21, with only minor warnings (13 of libburn's 15 are unused variables or functions). `burn_probe` gives the same `stdio:` results as on Linux. libburn selects `sg-dummy.c` and says so at build time and at run time (0x2016b).
- **The adapter is the only gap.** Everything above the transport, and the hardware-free tests, already work on macOS.
- **Drive access is unverified.** `iokit_probe` runs the DiskArbitration unmount and claim, then the MMC user client, `ObtainExclusiveAccess`, INQUIRY and GET CONFIGURATION. On this Mac it finds no authoring devices.
- **Safety lesson.** An early version of the probe matched every IOKit service and sent `DADiskUnmount` to internal disks. Nothing was unmounted. A real adapter must match under `IOPropertyMatch`, check the MMC peripheral class and check the media kind before unmounting.

### 4.4 Windows

- **libburnia does not build for native Windows.** With MinGW-w64, libisofs fails in 35 of 36 sources and libburn in 7 of 30.
  - The causes are few: POSIX types in `libisofs.h` (`uid_t`, `gid_t`), symlink calls, libburn's POSIX signal handling, `fcntl` and `fsync`, and libisofs helpers (`nl_langinfo`, `fnmatch`, `pwd.h`, and `fork` in its filters).
  - A native build therefore needs a portability layer as well as the SPTI adapter. That layer is a compatibility header, `_WIN32` branches in about seven libburn files, and replacements for the libisofs helpers, or a build without the filters.
- **Upstream's Windows route is Cygwin.** It uses libcdio through `sg-libcdio.c` and links `cygwin1.dll`, which only fits a separate helper process.
- **Correction to section 3.6.** MSYS2's xorriso is built only for its POSIX `msys` environment, and there is no `mingw-w64` build. Section 3.6 assumed MSYS2 already builds the core natively, and it doesn't. The package also doesn't depend on libcdio, so it probably can't reach drives at all (not tested).
- **Local file names need care.** libisofs opens local files through narrow paths. The app can supply file contents itself (`IsoStreamIface`) and read through wide-character paths.
- **Drive access is unverified.** `spti_probe.exe` opens each CD-ROM volume and sends INQUIRY and GET CONFIGURATION, optionally after locking and dismounting the volume. With `--blank` it sends BLANK only to write-once media, which the drive must reject. Under Wine it reports not elevated and finds no drives, as expected.

### 4.5 Deferred hardware tests

| Test | Platform | How | What it decides |
| --- | --- | --- | --- |
| Standard user gets exclusive access, with and without unmounting first | macOS | `iokit_probe`, then `iokit_probe --unmount`, with a mounted disc | Whether the IOKit adapter works without admin rights (X-5) |
| The same from a sandboxed, signed app | macOS | `iokit_probe` inside an App Sandbox build | Whether a sandboxed app is possible, or distribution must be outside the sandbox |
| Standard user's write-class command reaches the drive, with and without lock and dismount | Windows | `spti_probe --blank` and `spti_probe --lock --blank`, with a mounted write-once disc | Whether the SPTI adapter works without elevation (X-5) |
| Blank and write a real disc; erase, format, multisession and audio | Linux | `burn_probe` against `/dev/sr0`, with RW and write-once media | Confirms the Linux path end to end (WR, ER) |
| Cancel during blanking | Linux | `burn_probe blank` and cancel | Section 3.2 says blanking can't be cancelled (X-7) |

### 4.6 What this changes for the choice

- **Linux:** (b) is confirmed in practice. Link libburn, libisofs and libisoburn.
- **macOS:** (f) stands. The core builds and runs; what is missing is the IOKit adapter, plus the access test.
- **Windows:** (f) costs more than section 3.6 estimated, because it needs a portability layer in shared upstream code on top of the adapter. The options for the ADR are:
  - carry or upstream a MinGW portability patch set for libburn and libisofs;
  - run a Cygwin-built helper process that uses libcdio, and accept the protocol costs in section 4.2;
  - use the fallback, (c) IMAPI2, for Windows only.
- **The back-end interface must allow a different back end per platform.** It has to fit libburn's model (polled progress, a message queue with numeric codes, cancel by request) without depending on it, so that a Windows-only back end stays possible.
- **UDF and DVD-Video (FS-5, FS-6)** remain a separate decision for the ADR (section 3.6).
