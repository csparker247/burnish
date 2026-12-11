# libburnia prototype (Task 3.1)

`burn_probe` links libburn and libisofs into one C++20 program and runs the disc-backend operations through their C APIs, in-process. It is a throwaway for the [disc back-end evaluation](../../../conductor/tracks/_archive/disc-backend-eval_20261211/spec.md), not part of the build. The findings are written up in [`docs/research/disc-backend.md`](../../../docs/research/disc-backend.md), section 4.

## Run it

No optical drive is needed. Everything writes to libburn `stdio:` pseudo-drives.

```sh
docker build -t burnish-libburn-probe prototypes/disc-backend/libburn
docker run --rm burnish-libburn-probe
```

The image is Debian trixie with its packaged libraries (libburn 1.5.6, libisofs 1.5.6.pl01, xorriso 1.5.6). `run.sh` builds a test tree (mixed-case and long names, Unicode, a symlink, an executable script, 64 MiB of random data) and runs each step.

To try a real drive on a Linux host, pass it in and use its device path. Blanking and multisession can only be tested this way.

```sh
docker run --rm --device /dev/sr0 burnish-libburn-probe burn_probe info /dev/sr0
```

## What it showed

Run on 2026-12-11 on Docker Desktop for macOS (linux/arm64).

| Step | Result |
| --- | --- |
| List drives | Works. 0 drives in a container, as expected. `burn_drive_scan` must be called until it returns non-zero. |
| Media info on a `stdio:` target | Role "stdio file, random access", profile `0xffff`, status blank, free space, simulate supported, TAO and SAO. Not erasable, no multisession. |
| Simulated write | Runs the whole job with progress and leaves a 0-byte file. |
| Write an ISO built on the fly | libisofs makes the image while libburn writes it, through a FIFO, with nothing staged on disk. 64 MiB in under 1 s, with sector progress and FIFO fill level. |
| Read the tree back | libisofs imports the written image (the multisession import path). Rock Ridge and Joliet are present. Long, mixed-case and Unicode names and the symlink survive. xorriso reads the same tree. |
| File modes | Write profile 2 ("distribution") sets every file to 0444 on purpose. Profile 1 ("backup") keeps them: `script.sh` stays 0755. The app needs to expose this as a setting. |
| Cancel | `burn_drive_cancel` at 30% stops the write in about 0.3 s and leaves a partial file. Writing to the same target again then succeeds. |
| Blank | Refused on `stdio:` targets ("Drive and media state unsuitable for blanking", 0x20130). Needs a real drive. |
| Sequential target | Writing to `stdio:/dev/null` works, so a pipe or socket can be a target. |
| Missing drive | Two FAILURE messages with numeric codes (0x2000b, 0x2000a) and the path. |

## API notes

- `libisofs.h` uses `uint32_t` without including `<stdint.h>`, so include `<cstdint>` first.
- In C++, `libburn.h` puts its declarations in `namespace burn`.
- libisofs declares its own global `struct burn_source` with libburn's layout. In C++ the two are distinct types, so the pointer from `iso_image_create_burn_source` has to be converted at that boundary.
- Errors come from a message queue (`burn_msgs_obtain`) with a severity, a numeric code, an errno and text. There is no SCSI sense data in a structured form.
- Progress is polled (`burn_drive_get_status`, `burn_fifo_inquire_status`). There are no callbacks.
