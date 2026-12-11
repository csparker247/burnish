# xorriso dialog-mode prototype (Task 3.2)

`xorriso_probe.py` runs the same steps as the [libburn prototype](../libburn/README.md), but drives xorriso as a child process instead of linking the libraries. It uses the front-end protocol from the xorriso man page:

1. Start `xorriso -dialog on` with pipes.
2. Send `-pkt_output on -msg_op start_sieve - -reassure off -report_about UPDATE -abort_on NEVER ...` first.
3. End every command line with `-mark N`, and read until `M:` reports `N`.

Output lines are tagged `R:` (results), `I:` (messages) and `M:` (marks). A Qt front end would do the same with `QProcess`. It is a throwaway for the [disc back-end evaluation](../../../conductor/tracks/_archive/disc-backend-eval_20261211/spec.md). The findings are in [`docs/research/disc-backend.md`](../../../docs/research/disc-backend.md), section 4.

## Run it

```sh
docker build -t burnish-xorriso-probe prototypes/disc-backend/xorriso
docker run --rm burnish-xorriso-probe
```

Debian trixie, xorriso 1.5.6, Python 3.13. The test tree matches the libburn prototype's, with 512 MiB of random data so that progress messages arrive before the write ends.

## What it showed

Run on 2026-12-11 on Docker Desktop for macOS (linux/arm64).

| Step | Result |
| --- | --- |
| List drives | "No drives found" comes as a SORRY event, and the process exit value becomes 32. |
| Media info | `-toc` and `-tell_media_space` give readable report lines. The message sieve (`-msg_op read_sieve 'Media status :'`) returns single fields without scraping, but in its own framing (counts interleaved with words) that needs a second parser. |
| Simulated write | `-dummy on` runs the job and leaves a 0-byte file. |
| Write | Works, with progress every 0.1 s at best (`-pacifier interval=0.1`). File modes are kept by default (`script.sh` 0755). |
| Read the tree back | `-indev ... -find / -exec lsdl --` lists the tree with modes, the symlink and Unicode names. |
| Append a session | Works on a `stdio:` file: 2 sessions afterwards. libisoburn emulates multisession on overwritable media. Plain libburn reports no multisession for the same target. |
| Cancel | SIGINT is the only way. It kills the whole xorriso process (exit 1, `libburn ABORT: Urged drive worker threads to do emergency halt`) after about 1.2 s. Progress only arrives at intervals, so the cancel request landed at 38%, not 30%. A new xorriso process can then write to the same target. |
| Blank | `-blank as_needed` on a `stdio:` file invalidates the image, and the target reads as blank afterwards. Plain libburn refused this. Like append, it is libisoburn emulation. |
| Missing drive | Three FAILURE events and one SORRY event, as text only. The numeric libburn codes (0x2000b, 0x2000a) are lost. |

## Problems met while writing the driver

- **A swallowed mark hangs the front end.** `-find` takes all arguments up to `--`. Without `--`, it ate the `-mark`, and the driver waited forever. More than 60 commands take a variable-length list ending in `--` (`-find`, `-map_l`, `-ls`, `-rm` and others). A missing terminator fails as a hang, not as an error.
- **The progress line doesn't match its documentation.** The man page documents `Writing: sector X of Y [fifo active, nn% fill]`. xorriso 1.5.6 prints `Writing:  90112s  68.6%  fifo 100%  buf  50%`. Progress parsing depends on the exact version, and no machine-readable progress record exists.
- **Appending needs `-dev`, not `-outdev`.** With only `-outdev` on a target that holds data, xorriso refuses: "-indev differs from -outdev and -outdev media holds non-zero data".
- **Plain report lines bypass the event format.** Lines such as `Written to medium : 131264 sectors` come on the `I:` channel without a severity, so the front end has to know which of them matter.

## Linked library compared with the CLI

| | libburn + libisofs linked ([3.1](../libburn/README.md)) | xorriso dialog mode |
| --- | --- | --- |
| Code for these steps | 436 lines of C++ | 210 lines of Python, plus a quoting and packet parser |
| Progress | Polled structs: sector, total, FIFO and drive-buffer fill, as often as wanted | Text every 0.1 s or slower, in a version-dependent format |
| Cancel | `burn_drive_cancel`, about 0.3 s, process and drive stay usable | SIGINT kills the process, about 1.2 s; start a new process |
| Errors | Severity, numeric code, errno and text | Severity and text |
| Multisession and blank on `stdio:` | Not with libburn alone. libisoburn's API provides the same emulation in-process | Yes, through libisoburn |
| Crash isolation | None: a crash in the library takes down the app | Yes |
| Failure mode of a protocol mistake | Compile error | Hang |
