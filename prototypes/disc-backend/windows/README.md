# Windows probe (Task 3.4)

Two checks for option (f), libburnia with a new Windows adapter, from the [disc back-end evaluation](../../../conductor/tracks/_archive/disc-backend-eval_20261211/spec.md). The findings are in [`docs/research/disc-backend.md`](../../../docs/research/disc-backend.md), section 4.

```sh
docker build -t burnish-windows-probe prototypes/disc-backend/windows
docker run --rm -v /tmp/burnish-windows:/out burnish-windows-probe
```

[`mingw_build.sh`](mingw_build.sh) cross-compiles GNU libiconv 1.17, libisofs 1.5.8.pl02 and libburn 1.5.8 with MinGW-w64 on Debian trixie, and checks each tarball's SHA-256. It also builds `spti_probe.exe` into the output folder.

## 1. libburnia does not build for native Windows

Run on 2026-12-11.

| Library | Result |
| --- | --- |
| libisofs | `configure` stops at its iconv test, which includes `<langinfo.h>`. With `LIBISOFS_ASSUME_ICONV=yes` it configures, but 35 of 36 sources fail (508 errors). |
| libburn | `configure` succeeds, but no adapter is chosen: libcdio isn't available for MinGW, so it falls back to `os-dummy.h`. 7 of 30 sources fail (35 errors): `async.c`, `cleanup.c`, `drive.c`, `init.c`, `spc.c`, `util.c` and `write.c`, 11,740 lines in total. |

A missing header stops a file at the first error, so these counts are a lower bound. The causes are few:

- **POSIX types in libisofs's public header.** `libisofs.h` uses `uid_t` and `gid_t`, which MinGW lacks. This one cause produces 480 of the 508 errors, and it means our own code sees the same types.
- **Symlinks and special files** (`S_IFLNK`, `S_ISLNK`, `S_ISSOCK`, `lstat`, `readlink`), in both libraries.
- **Signals.** libburn's abort handler lists 14 POSIX signals that MinGW lacks (`os-dummy.h`), and uses `sigset_t`, `kill` and `alarm`.
- **File control:** `fcntl(F_GETFL)`, `fsync`, `sys/ioctl.h` and `st_blocks` in libburn.
- **libisofs helpers:** `nl_langinfo` for the local charset, `fnmatch`, `pwd.h` for owner names, and `sys/wait.h` in the gzip, zisofs and external-program filters, which fork processes.

Upstream's route to Windows is Cygwin: `configure.ac` turns libcdio on by default for `cygwin*|mingw*`, and `sg-libcdio.c` sends commands through libcdio's Windows driver. That brings `cygwin1.dll`, the Cygwin POSIX runtime, into the app. Linking it into a native Qt build is not practical, so this route only fits a separate helper process.

MSYS2 shows the same gap. It ships `xorriso` 1.5.8.2 only in its `msys` repository, which builds on its Cygwin-derived POSIX runtime, and has no `mingw-w64-*` build of xorriso, libburn or libisofs. That package's listed dependencies (libbz2, libiconv, libreadline, zlib) don't include libcdio, so it likely reaches only `stdio:` targets and not drives. This is an inference from the package page and was not tested.

Using option (f) natively therefore needs a portability layer, beyond the new `sg-*.c` adapter:

- a small compatibility header for the types and macros;
- `#ifdef _WIN32` branches in about seven libburn files;
- replacements for the libisofs helpers, or building without the filters.

Local file names are another issue. libisofs opens local files through narrow `char*` paths, which on Windows are in the ANSI code page unless the app opts in to UTF-8. libisofs lets the app supply its own file contents (`IsoStreamIface` with `iso_tree_add_new_file`), so the app can read files itself through wide-character paths.

## 2. Drive access: `spti_probe`

[`spti_probe.cpp`](spti_probe.cpp) works on each CD-ROM volume as an SPTI adapter would:

1. Report whether the process is elevated.
2. Open `\\.\X:` for read and write.
3. With `--lock`, call `FSCTL_LOCK_VOLUME` and `FSCTL_DISMOUNT_VOLUME`.
4. Send INQUIRY and GET CONFIGURATION through `IOCTL_SCSI_PASS_THROUGH_DIRECT`.
5. With `--blank`, send BLANK (minimal, IMMED).

It sends BLANK only when the current profile is write-once (CD-R, DVD±R, BD-R). The drive must reject it with ILLEGAL REQUEST there, so the probe never erases a disc. A SCSI status and sense code mean that Windows passed the command to the drive. A Win32 error means Windows refused it before it reached the drive.

**Status: hardware test deferred.** The binary was built with MinGW and run under Wine in an amd64 Debian container, where it reports "elevated: no" and 0 CD-ROM volumes. To finish Task 3.4, run it from a standard (non-admin) account with a drive attached and a mounted write-once disc:

```bat
spti_probe.exe --blank
spti_probe.exe --lock --blank
```
