# ADR 0001: Disc back end

- **Status:** Proposed
- **Date:** 2026-12-11
- **Track:** [disc-backend-eval_20261211](../../conductor/tracks/disc-backend-eval_20261211/spec.md)
- **Evidence:** [disc back-end research](../research/disc-backend.md), sections 1–4, and the prototypes in [`prototypes/disc-backend/`](../../prototypes/disc-backend/)

## Context

InfraRecorder has two Windows-only back ends:

- **`CCore`** runs cdrtools and parses its console output.
- **`CCore2`** sends MMC commands through ckMMC.

ckFileSystem builds the images. Burnish must run on Linux, then Windows, then macOS, as a Qt 6 and C++20 app, without root or administrator rights.

The requirements matrix (research section 2) lists the operations the new back end must cover. The ones that decide this choice are:

- **Writing and erasing:** data discs, audio and mixed-mode CDs with CD-Text, multisession, and erasing and formatting rewritable media.
- **Filesystems:** ISO 9660 with Joliet and Rock Ridge, UDF and DVD-Video.
- **Cross-cutting:**
  - progress, cancel and structured errors (X-6 to X-8);
  - tests without hardware (X-9);
  - GPLv3 compatibility (X-1).

Six options were scored (research section 3.6). The prototypes (section 4) then tested the leading one without a drive, because none was available.

## Options considered

| Option | Verdict | Why |
| --- | --- | --- |
| (a) ckCore, ckFileSystem, ckMMC | Rejected as the back end | They never did the writing, run on Windows only, and have been unmaintained since 2012. ckFileSystem's UDF and DVD-Video writer is kept (see decision 3). |
| (b) libburn, libisofs, libisoburn on Linux | Accepted for Linux | Covers nearly every Must row in-process. The prototype confirmed progress, cancel, errors, on-the-fly writing and read-back. |
| (c) Native APIs: IMAPI2 on Windows, DiscRecording on macOS | Fallback only | Each has Must gaps (IMAPI2: no simulated write; DiscRecording: no El Torito or import). It would mean three writers, and two of them can't be tested without drives. |
| (d) CLI tools: cdrtools, cdrdao, xorriso | Rejected | No better than the libraries on Linux, CD-only elsewhere. Driving xorriso through its dialog protocol was measured: slower cancel that kills the process, text-only errors, a version-dependent progress format, and hangs on protocol mistakes (section 4.2). |
| (e) Our own MMC layer | Rejected | It needs the same transport work as (f), plus 17,000–32,000 lines of MMC logic that libburn already has. |
| (f) libburnia with new platform adapters | Accepted | libburn keeps all OS code behind about 16 `sg_*` functions, in one adapter file of 900–2,700 lines per platform. Above that layer everything is shared and tested. |

## Decision

1. **Link libburn, libisofs and libisoburn in-process on every platform, behind Burnish's own disc interface.** Link libisoburn as well, because it supplies multisession and blanking emulation on overwritable media (DVD+RW, DVD-RAM, BD-RE).
   - **Linux:** distribution packages, 1.5.6 or later (the prototypes used 1.5.6).
   - **macOS:** build from source. libburn and libisofs build natively and pass the `stdio:` tests (section 4.3). Write an IOKit adapter, `sg-iokit.c`, that claims the media through DiskArbitration and then uses the MMC user client with exclusive access.
   - **Windows:** build from source with MinGW-w64, using a portability patch set for libburn, libisofs and libisoburn, and write an SPTI adapter, `sg-spti.c`. As released, libburnia doesn't build for native Windows (section 4.4).
2. **Keep platform fallbacks possible, without building them now.** The interface must allow a different back end per platform.
   - If the macOS adapter can't get exclusive access as a standard user, or inside the App Sandbox if we sandbox, use DiscRecording there. X-4 already accepts a reduced feature set on macOS.
   - If the Windows port grows too large, use IMAPI2 there.
   - Both native APIs take a finished image stream (research section 3.3), so the shared image builders below serve them too.
3. **Build images in shared code, separately from the drive back end.**
   - **libisofs** builds ISO 9660, Joliet, Rock Ridge and El Torito images on every platform.
   - **UDF and DVD-Video (FS-5, FS-6):** port ckFileSystem's UDF 1.02 and DVD-Video writer into Burnish. Drop its ckCore dependency, fix its known bugs, and check its output with independent readers.
   - Both builders produce a stream that libburn writes through a `burn_source`.
4. **Offer the patches upstream.** Send the MinGW portability changes and both adapters to libburnia upstream. Until upstream accepts them, carry them as a patch queue on the release tarballs.

## Consequences

- **One MMC engine everywhere.** Write modes, CD-Text, multisession and media handling behave the same on all three platforms, and bugs are fixed once.
- **Tests run without hardware on every platform.** `stdio:` pseudo-drives sit above the adapter, so CI covers the write path on Linux, macOS and Windows (X-9). Drive quirks still need hardware.
- **The Windows toolchain is MinGW-w64.** libburnia is C with pthreads and POSIX calls, so it suits MinGW (which has winpthreads) better than MSVC. Qt 6 ships MinGW builds. This is recorded in [tech-stack.md](../../conductor/tech-stack.md).
- **We maintain code in someone else's project.** The two adapters and the Windows portability changes live outside our tree until upstream takes them. libburnia has one maintainer with strict rules on contributions (research section 3.2).
- **The licenses combine to GPLv3.** libburnia is GPLv2-or-later, and Burnish is GPLv3-or-later.
- **No vcpkg port exists.** Windows and macOS builds build libburnia from source as part of our dependency setup (CMake `ExternalProject` or our own vcpkg overlay ports).
- **Inherited gaps stay with us:**
  - mixed-mode CDs only in TAO (WR-10);
  - BIN/CUE without 2352-byte raw tracks (WR-3);
  - blanking can't be cancelled (X-7);
  - SCSI sense data only as message text (X-8).
  The interface must show these as capabilities, not hide them.
- **Write profiles are a user setting.** libisofs profile 2 sets every file to mode 0444. The app must offer the choice (FS-13).
- **Local file names on Windows.** libisofs opens files through narrow paths, so on Windows the app feeds file contents through its own `IsoStream` implementation using wide-character paths.

## Risks

| Risk | Effect | Mitigation |
| --- | --- | --- |
| macOS refuses exclusive access to a standard or sandboxed app | No libburn writing on macOS | Run `iokit_probe` on hardware first (section 4.5). Fall back to DiscRecording. |
| SPTI needs elevation for write-class commands | No unprivileged burning on Windows | Run `spti_probe` on hardware first. IMAPI2 uses the same SPTI and exclusive-access path (research section 3.3), so it is no way around this. The remaining option would be a small elevated helper service, which needs its own design. |
| The Windows portability patch set is large, or upstream declines it | A long-lived fork to maintain | Measure it in a time-boxed spike before committing to it. Keep IMAPI2 as the alternative. libisofs is needed on Windows anyway, so that part of the port is not wasted. |
| ckFileSystem's UDF output is broken beyond repair | No UDF or DVD-Video | Check it with Linux `mount -t udf` and other independent readers. If it fails, write a new UDF writer, using the ported code as a reference. |
| Single upstream maintainer | Slow fixes, or the project stalls | Pin release tarballs and keep our patches small. The libraries are stable C with fixed sonames. |
| No drive was tested in this evaluation | Hidden drive or media quirks | The hardware tests in research section 4.5 come before the Linux back end is called done. |

## Follow-up work

1. Run the deferred hardware tests in research section 4.5. The macOS and Windows probes decide decision 2.
2. A Windows spike: make libburn, libisofs and libisoburn build with MinGW-w64 and pass the `stdio:` tests, and measure the size of the patch set.
3. The Linux disc library over libburnia, behind the interface sketched below, tested through `stdio:` targets.
4. Port and validate the UDF and DVD-Video writer.
5. The macOS and Windows adapters, after their probes pass.

## Interface sketch

This is the shape of the portable disc library (`burnish::disc`), not its final API. The rules behind it:

- **Polled progress, requested cancel.** That is how libburn works. Back ends that send events (IMAPI2, DiscRecording) store the latest event for the next poll. The UI polls from a timer, so no back-end thread ever calls into Qt.
- **Exclusive access belongs to `Drive`.** Opening a drive unmounts, claims and grabs it, and the destructor gives it back, so a failed job can't leave the drive held (X-7).
- **Images are built outside the back end.** libisofs and the UDF writer produce a `DataSource`, and the back end only writes bytes. The same images then work with IMAPI2 or DiscRecording if a fallback is ever needed.
- **Limits are reported, not hidden.** `Capabilities` reports what the back end can't do (mixed-mode SAO, cancelling a blank, sense data), so the UI can disable those choices.
- **Errors are values.** `Error` keeps a portable kind for the UI, plus whatever detail the back end has (sense data, its own code, the OS error) for the log. `Result<T>` is `std::expected<T, Error>`. The C++ style guide asks for `std::expected`, but that type is C++23 and the project targets C++20, so until the standard moves we use a small stand-in with the same interface, or `tl::expected`.
- **Virtual targets are ordinary drives.** `open("stdio:/tmp/a.iso")` returns a `Drive`, so tests use the same code path as real burns (X-9).

```cpp
#pragma once

#include <chrono>
#include <cstddef>
#include <cstdint>
#include <memory>
#include <optional>
#include <span>
#include <string>
#include <string_view>
#include <variant>
#include <vector>

#include "result.hpp" // Result<T> = expected<T, Error> (see the note above)

namespace burnish::disc {

// ---- Errors -------------------------------------------------------------

enum class ErrorKind {
    NoSuchDrive,
    PermissionDenied, // X-5: tell the user how to get access
    DriveBusy,        // mounted, or held by another program
    NoMedia,
    MediaUnsuitable,  // wrong profile, full, closed, not erasable
    Unsupported,      // the back end or drive can't do this (see Capabilities)
    SourceFailed,     // reading the files or image being written
    WriteFailed,
    ReadFailed,
    Cancelled,
    Internal,
};

struct SenseData {
    std::uint8_t key = 0, asc = 0, ascq = 0;
};

struct Error {
    ErrorKind kind = ErrorKind::Internal;
    std::string message;                      // UTF-8, for the log and details pane
    std::optional<SenseData> sense;           // when the back end exposes it
    std::optional<std::int64_t> backend_code; // e.g. libburn 0x20130, an HRESULT
    int os_error = 0;                         // errno or Win32 error
};

// ---- Drives and media ---------------------------------------------------

// MMC profile numbers, so values pass through from any back end unchanged.
enum class Profile : std::uint16_t {
    None = 0x0000,
    CdRom = 0x0008, CdR = 0x0009, CdRw = 0x000a,
    DvdRom = 0x0010, DvdMinusR = 0x0011, DvdRam = 0x0012,
    DvdMinusRwRestricted = 0x0013, DvdMinusRwSequential = 0x0014,
    DvdMinusRDualLayer = 0x0015, DvdPlusRw = 0x001a, DvdPlusR = 0x001b,
    DvdPlusRDualLayer = 0x002b,
    BdRom = 0x0040, BdR = 0x0041, BdRe = 0x0043,
    ImageFile = 0xffff, // a virtual target, such as libburn's stdio: drives
};

enum class WriteMode { Tao, Sao, Raw };

struct DriveInfo {
    std::string id; // opaque to callers: "/dev/sr0", "stdio:/tmp/a.iso", ...
    std::string vendor, product, revision;
    bool is_virtual = false;
};

struct Capabilities {
    std::vector<Profile> readable, writable;
    std::vector<WriteMode> write_modes;
    bool simulate = false;
    bool underrun_protection = false;
    bool cd_text = false;
    bool mixed_mode_sao = false; // false on libburn: mixed-mode CDs only in TAO
    bool cancel_blanking = false; // false on libburn
    bool sense_data = false;      // true only where Error::sense gets filled
};

enum class DiscState { Blank, Appendable, Closed };
enum class TrackType { Data, Audio };

struct TrackInfo {
    int number = 0, session = 0;
    TrackType type = TrackType::Data;
    std::int64_t start = 0, length = 0; // in 2048- or 2352-byte blocks
};

struct MediaInfo {
    Profile profile = Profile::None;
    DiscState state = DiscState::Blank;
    bool erasable = false;
    int sessions = 0;
    std::int64_t used_bytes = 0, free_bytes = 0;
    std::optional<std::int64_t> last_session_start, next_writable; // multisession
    std::vector<TrackInfo> tracks;
    std::vector<int> write_speeds_kbps;
};

// ---- What gets written --------------------------------------------------

// A byte stream to write. The image builders (libisofs, the ported UDF
// writer) produce one, so do image files and audio decoders.
class DataSource {
public:
    virtual ~DataSource() = default;
    virtual std::optional<std::int64_t> size() const = 0; // needed for SAO
    virtual Result<std::size_t> read(std::span<std::byte> buffer) = 0; // 0 at the end
};

struct CdText {
    std::string title, performer;
};

struct DataTrack {
    std::unique_ptr<DataSource> source;
};

struct AudioTrack {
    std::unique_ptr<DataSource> pcm; // 44.1 kHz, 16-bit stereo, little-endian
    std::chrono::milliseconds pregap{2000};
    CdText text;
    std::string isrc;
};

struct WriteJob {
    std::vector<std::variant<DataTrack, AudioTrack>> tracks;
    WriteMode mode = WriteMode::Sao;
    int speed_kbps = 0; // 0 = fastest
    bool simulate = false;
    bool close_disc = true; // false leaves it appendable (WR-11)
    bool underrun_protection = true;
    CdText disc_text;
    std::string mcn;
};

struct BlankJob { bool full = false; };
struct FormatJob { bool full = false; };

// Reads a data track or the whole disc into a sink, such as an ISO file.
class DataSink {
public:
    virtual ~DataSink() = default;
    virtual Result<void> write(std::span<const std::byte> data) = 0;
};

struct ReadJob {
    std::optional<int> track; // empty = the whole disc
    DataSink* sink = nullptr;
    bool ignore_errors = false; // RD-2
};

using Job = std::variant<WriteJob, BlankJob, FormatJob, ReadJob>;

// ---- Running a job ------------------------------------------------------

enum class Phase { Preparing, Writing, Closing, Blanking, Formatting, Reading };

struct Progress {
    Phase phase = Phase::Preparing;
    std::optional<double> fraction; // 0..1, empty when the drive can't tell
    std::int64_t bytes_done = 0, bytes_total = 0;
    std::optional<int> fifo_percent, drive_buffer_percent, speed_kbps;
};

enum class Severity { Debug, Note, Warning, Failure };

struct Message {
    Severity severity = Severity::Note;
    std::string text;
    std::optional<std::int64_t> backend_code;
};

// A running job. Progress is polled: libburn works that way, and back ends
// with events (IMAPI2, DiscRecording) store the latest event for the poll.
class Operation {
public:
    virtual ~Operation() = default;
    virtual Progress progress() const = 0;           // cheap, any thread
    virtual std::vector<Message> take_messages() = 0; // for the log
    virtual bool can_cancel() const = 0;              // false while blanking on libburn
    virtual void request_cancel() = 0;                // wait() then returns Cancelled
    virtual Result<void> wait() = 0;                  // blocks until the job ends
};

// An opened drive. Opening takes exclusive access (unmount, claim, grab)
// and the destructor gives it back.
class Drive {
public:
    virtual ~Drive() = default;
    virtual const DriveInfo& info() const = 0;
    virtual Result<Capabilities> capabilities() = 0;
    virtual Result<MediaInfo> media() = 0;
    virtual Result<void> eject() = 0;
    virtual Result<void> load() = 0;
    // One job at a time. The drive stays locked until the operation is gone.
    virtual Result<std::unique_ptr<Operation>> start(Job job) = 0;
};

class Backend {
public:
    virtual ~Backend() = default;
    virtual std::string_view name() const = 0;
    virtual Result<std::vector<DriveInfo>> list_drives() = 0; // rescans each time (DRV-2)
    // Also accepts virtual targets, such as "stdio:/path/to/file.iso" (X-9).
    virtual Result<std::unique_ptr<Drive>> open(std::string_view id) = 0;
};

// The libburnia back end on every platform; others can be added per platform.
Result<std::unique_ptr<Backend>> make_libburn_backend();

} // namespace burnish::disc
```

How the main calls map onto each back end:

| Interface | libburn | IMAPI2 (fallback) | DiscRecording (fallback) |
| --- | --- | --- | --- |
| `Backend::list_drives` | `burn_drive_scan` | `IDiscMaster2` | `DRCopyDeviceArray` |
| `Backend::open` | `burn_drive_grab`, after the adapter's unmount and claim | `IDiscRecorder2::AcquireExclusiveAccess` | `DRDeviceAcquireExclusiveAccess` |
| `Drive::media` | `burn_disc_get_status`, `burn_disc_get_profile` | `IDiscFormat2Data` properties | `DRDeviceCopyStatus` |
| `WriteJob` | `burn_disc_write` | `IDiscFormat2Data::Write` with an `IStream` | `DRBurnWriteLayout` with a `DRTrack` producer |
| `BlankJob`, `FormatJob` | `burn_disc_erase`, `burn_disc_format` | `IDiscFormat2Erase::EraseMedia` | `DREraseStart` |
| `Operation::progress` | `burn_drive_get_status`, `burn_fifo_inquire_status` | `DDiscFormat2DataEvents::Update` | `DRBurnCopyStatus`, `DREraseCopyStatus` |
| `Operation::request_cancel` | `burn_drive_cancel` | `IDiscFormat2Data::CancelWrite` | `DRBurnAbort` |
| `Operation::take_messages` | `burn_msgs_obtain` | HRESULTs and event data | `DRCoreErrors.h` status codes |
